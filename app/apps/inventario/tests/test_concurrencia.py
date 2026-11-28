"""Carreras, deadlocks y atomicidad del servicio de Movimientos (TK-02).

Capa de servicio y base de datos, contra PostgreSQL real, nunca SQLite. Estos tests usan
transacciones reales (transaction=True): cada hilo tiene su propia conexión y ve lo que los otros
confirman. serialized_rollback=True repone al terminar los datos semilla (el Hogar, los motivos
de baja y los grupos) que el vaciado borra. El mock lo carga el fixture demo como app_owner, en
autocommit, así que queda confirmado antes de que arranquen los hilos.

Todo corre como app_user (design, decisión 8):
- cada hilo hace SET ROLE app_user al abrir su conexión y la cierra al terminar
  (en_hilo_como_app_user);
- los tests sin hilos, y el hilo principal cuando llama al servicio, usan el fixture local
  principal_como_app_user, que hace SET ROLE app_user y, al terminar, RESET ROLE antes del
  vaciado. como_app_user no sirve aquí: sin transacción envolvente, falla a propósito.

Un hilo que sigue vivo después de TIEMPO_LIMITE hace fallar el test (design, decisión 10). Cada
conexión de hilo lleva además un lock_timeout menor que ese límite: si una implementación se
queda esperando un bloqueo, el hilo termina con error en lugar de dejar colgado el vaciado.

Rojo esperado: apps.inventario.services y apps.inventario.exceptions no existen, así que falla la
importación del módulo y ninguno de estos tests llega a correr.

Ronda de la revisión adversarial de TK-02 (openspec/changes/tk-02-ajustes-revision/specs/
inventario/spec.md). Rojo esperado: las 2 correcciones simultáneas sobre un saldo que no alcanza
para las 2 pueden fallar con "insuficiente", según cómo se crucen los hilos (la prueba
determinista de la segunda comprobación está en test_services.py). Las 2 entradas simultáneas,
la corrección con la baja, las 2 transferencias hacia una fila nueva y las transferencias
cruzadas con Barrier(20) nacen en verde: son de regresión, y se validan quitando
select_for_update del servicio (tasks, 3.1).
"""

import functools
import threading
from decimal import Decimal

import pytest
from django.db import connection
from django.db.transaction import TransactionManagementError

from apps.inventario import services
from apps.inventario.exceptions import ExistenciaInsuficiente, MovimientoYaCorregido
from apps.inventario.models import Existencia, Movimiento
from pruebas import ejecutar_sql, saldo

pytestmark = pytest.mark.django_db(transaction=True, serialized_rollback=True)

TIEMPO_LIMITE = 20  # segundos: si un hilo se bloquea, el test falla en lugar de colgarse
MOVIMIENTOS_DEL_MOCK = 28


@pytest.fixture(autouse=True)
def conciliacion_al_terminar(datos_demo):
    """Al terminar cada test, en el hilo principal, todos los saldos cuadran (criterio 12).

    Depende de datos_demo, así que corre después de cargar el mock y su comprobación va antes
    del vaciado de serialized_rollback. Los hilos ya terminaron: cada test los espera.
    """
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


@pytest.fixture
def principal_como_app_user(demo):
    """La conexión del hilo principal corre como app_user hasta el final del test."""
    with connection.cursor() as cursor:
        cursor.execute("SET ROLE app_user")
        cursor.execute("SELECT current_user")
        assert cursor.fetchone()[0] == "app_user"
    yield demo
    # Antes del vaciado de serialized_rollback, que necesita al dueño de las tablas
    with connection.cursor() as cursor:
        cursor.execute("RESET ROLE")


def en_hilo_como_app_user(funcion):
    """Ejecuta la función en la conexión del hilo, como app_user, y la cierra al final."""

    @functools.wraps(funcion)
    def envoltura(*args, **kwargs):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SET ROLE app_user")
                cursor.execute("SET lock_timeout = '10s'")
                cursor.execute("SELECT current_user")
                assert cursor.fetchone()[0] == "app_user"
            return funcion(*args, **kwargs)
        finally:
            connection.close()

    return envoltura


def correr_en_hilos(funcion, cuantos: int) -> None:
    """Lanza la función en varios hilos y exige que todos terminen a tiempo y sin errores."""
    correr_a_la_vez([funcion] * cuantos)


def correr_a_la_vez(funciones) -> None:
    """Lanza cada función en su propio hilo y exige que todos terminen a tiempo y sin errores."""
    errores = []

    def objetivo(funcion):
        try:
            funcion()
        except BaseException as error:  # noqa: BLE001 - el hilo no debe tragarse el error
            errores.append(error)

    hilos = [threading.Thread(target=objetivo, args=(funcion,)) for funcion in funciones]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(TIEMPO_LIMITE)
    vivos = [hilo.name for hilo in hilos if hilo.is_alive()]
    assert not vivos, f"Hilos colgados después de {TIEMPO_LIMITE} s: {vivos}"
    assert not errores, errores


def test_dos_bajas_simultaneas_de_la_ultima_dosis(demo):
    # Scenario: Dos bajas simultáneas de la última dosis (HU-01; TK-02, criterio 9)
    atorvastatina = demo.med["Atorvastatina"]
    assert saldo(demo.maria, atorvastatina) == Decimal("1")
    barrera = threading.Barrier(2)  # los 2 hilos arrancan a la vez
    resultados = []

    @en_hilo_como_app_user
    def baja():
        barrera.wait(timeout=TIEMPO_LIMITE)
        try:
            services.dar_de_baja(
                usuario=demo.operador,
                origen=demo.maria,
                medicamento=atorvastatina,
                cantidad=1,
                motivo=demo.motivo["CONSUMO"],
            )
            resultados.append("ok")
        except ExistenciaInsuficiente:
            resultados.append("insuficiente")

    correr_en_hilos(baja, 2)

    assert sorted(resultados) == ["insuficiente", "ok"]
    assert saldo(demo.maria, atorvastatina) == Decimal("0")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1


def test_transferencias_cruzadas_no_provocan_deadlock(demo):
    """Scenario: Transferencias cruzadas sin deadlock (TK-02, criterio 10).

    Los 20 hilos, uno por transferencia, arrancan juntos con Barrier(20) (revisión de TK-02,
    m1): con un grupo de 10 hilos la barrera de 20 nunca se completaría.

    Límite aceptado (design, decisión 8): este test no detecta que falte
    order_by("entidad_id") en _bloquear_saldos, porque FOR UPDATE ya recorre
    ix_existencia_med_entidad en ese orden. Lo cubre la revisión de código (ADR-0014).
    """
    paracetamol = demo.med["Paracetamol"]
    assert saldo(demo.hogar, paracetamol) == Decimal("80")
    assert saldo(demo.carmen, paracetamol) == Decimal("14")
    pares = [(demo.hogar, demo.carmen), (demo.carmen, demo.hogar)] * 10
    barrera = threading.Barrier(len(pares))  # las 20 arrancan a la vez

    @en_hilo_como_app_user
    def transferir(origen, destino):
        barrera.wait(timeout=TIEMPO_LIMITE)
        services.transferir(
            usuario=demo.operador,
            origen=origen,
            destino=destino,
            medicamento=paracetamol,
            cantidad=1,
        )

    # Falla si un hilo se cuelga o termina con error (un deadlock, el lock_timeout o la barrera)
    correr_a_la_vez([functools.partial(transferir, origen, destino) for origen, destino in pares])

    assert saldo(demo.hogar, paracetamol) == Decimal("80")  # 10 de ida y 10 de vuelta
    assert saldo(demo.carmen, paracetamol) == Decimal("14")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 20


def test_dos_correcciones_simultaneas_del_mismo_movimiento(principal_como_app_user):
    # Scenario: Dos correcciones simultáneas del mismo movimiento (TK-02, descripción técnica 4)
    demo = principal_como_app_user
    eutirox = demo.med["Eutirox"]
    # La entrada se confirma (autocommit) antes de lanzar los hilos
    entrada = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=eutirox,
        cantidad=10,
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    assert saldo(demo.carmen, eutirox) == Decimal("43")
    barrera = threading.Barrier(2)
    resultados = []

    @en_hilo_como_app_user
    def corregir():
        barrera.wait(timeout=TIEMPO_LIMITE)
        try:
            services.corregir(usuario=demo.operador, movimiento=entrada)
            resultados.append("ok")
        except MovimientoYaCorregido:
            resultados.append("ya_corregido")

    correr_en_hilos(corregir, 2)

    assert sorted(resultados) == ["ok", "ya_corregido"]
    # El cambio de saldo del segundo se revirtió con su transacción
    assert saldo(demo.carmen, eutirox) == Decimal("33")
    assert Movimiento.objects.filter(corrige_a_id=entrada.pk).count() == 1


def test_dos_correcciones_simultaneas_cuando_el_saldo_no_alcanza_para_las_2(
    principal_como_app_user,
):
    # Scenario: Dos correcciones simultáneas cuando el saldo no alcanza para las 2 (revisión de
    # TK-02, M2)
    # El segundo hilo espera el bloqueo del saldo; cuando entra, el saldo ya es 0: solo la
    # segunda comprobación, con el saldo bloqueado, le da MovimientoYaCorregido.
    demo = principal_como_app_user
    ventolin = demo.med["Ventolin"]
    # Control: Carmen no tenía Ventolin, así que después de corregir una vez no queda nada
    assert not Existencia.objects.filter(entidad=demo.carmen, medicamento=ventolin).exists()
    # La entrada se confirma (autocommit) antes de lanzar los hilos
    entrada = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=ventolin,
        cantidad=10,
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    assert saldo(demo.carmen, ventolin) == Decimal("10")
    barrera = threading.Barrier(2)
    resultados = []

    @en_hilo_como_app_user
    def corregir():
        barrera.wait(timeout=TIEMPO_LIMITE)
        try:
            services.corregir(usuario=demo.operador, movimiento=entrada)
            resultados.append("ok")
        except MovimientoYaCorregido:
            resultados.append("ya_corregido")
        except ExistenciaInsuficiente:
            # Se registra aparte para que el test falle con un mensaje claro
            resultados.append("insuficiente")

    correr_en_hilos(corregir, 2)

    assert sorted(resultados) == ["ok", "ya_corregido"], resultados
    assert saldo(demo.carmen, ventolin) == Decimal("0")
    assert Movimiento.objects.filter(corrige_a_id=entrada.pk).count() == 1
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 2


def test_dos_entradas_simultaneas_al_mismo_saldo(demo):
    # Scenario: Dos entradas simultáneas al mismo saldo (revisión de TK-02, m1)
    # Regresión: nace en verde. Sin select_for_update, una de las 2 sumas se pierde.
    eutirox = demo.med["Eutirox"]
    assert saldo(demo.carmen, eutirox) == Decimal("33")
    barrera = threading.Barrier(2)

    @en_hilo_como_app_user
    def entrada():
        barrera.wait(timeout=TIEMPO_LIMITE)
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=eutirox,
            cantidad=1,
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )

    correr_en_hilos(entrada, 2)

    assert saldo(demo.carmen, eutirox) == Decimal("35")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 2


def test_una_correccion_y_una_baja_simultaneas_sobre_el_mismo_saldo(principal_como_app_user):
    # Scenario: Una corrección y una baja simultáneas sobre el mismo saldo (revisión de TK-02,
    # m1)
    # Regresión: nace en verde. Sin select_for_update, la corrección o la baja se pierde.
    demo = principal_como_app_user
    eutirox = demo.med["Eutirox"]
    # La entrada se confirma (autocommit) antes de lanzar los hilos
    entrada = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=eutirox,
        cantidad=10,
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    assert saldo(demo.carmen, eutirox) == Decimal("43")
    barrera = threading.Barrier(2)

    @en_hilo_como_app_user
    def corregir():
        barrera.wait(timeout=TIEMPO_LIMITE)
        services.corregir(usuario=demo.operador, movimiento=entrada)

    @en_hilo_como_app_user
    def baja():
        barrera.wait(timeout=TIEMPO_LIMITE)
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.carmen,
            medicamento=eutirox,
            cantidad=1,
            motivo=demo.motivo["CONSUMO"],
        )

    correr_a_la_vez([corregir, baja])

    assert saldo(demo.carmen, eutirox) == Decimal("32")  # 43 - 10 - 1
    assert Movimiento.objects.filter(corrige_a_id=entrada.pk).count() == 1
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 3


def test_dos_transferencias_simultaneas_hacia_una_fila_de_saldo_que_no_existia(demo):
    # Scenario: Dos transferencias simultáneas hacia una fila de saldo que no existía (revisión
    # de TK-02, m1)
    # Regresión: nace en verde. Con un get_or_create sin bloqueo, el segundo choca con
    # uq_existencia y su hilo termina con error.
    omeprazol = demo.med["Omeprazol"]
    assert not Existencia.objects.filter(entidad=demo.maria, medicamento=omeprazol).exists()
    assert saldo(demo.hogar, omeprazol) == Decimal("59")
    barrera = threading.Barrier(2)

    @en_hilo_como_app_user
    def transferir():
        barrera.wait(timeout=TIEMPO_LIMITE)
        services.transferir(
            usuario=demo.operador,
            origen=demo.hogar,
            destino=demo.maria,
            medicamento=omeprazol,
            cantidad=1,
        )

    correr_en_hilos(transferir, 2)

    assert saldo(demo.maria, omeprazol) == Decimal("2")
    assert saldo(demo.hogar, omeprazol) == Decimal("57")
    assert Existencia.objects.filter(entidad=demo.maria, medicamento=omeprazol).count() == 1
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 2


def test_bloquear_fuera_de_una_transaccion_falla(principal_como_app_user):
    # Scenario: Bloquear fuera de una transacción falla (TK-02, riesgos)
    demo = principal_como_app_user
    # Control: la conexión de verdad no tiene una transacción abierta
    assert not connection.in_atomic_block
    assert connection.get_autocommit()
    with pytest.raises(TransactionManagementError):
        services._bloquear_saldos(demo.med["Paracetamol"], demo.hogar)
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("80")


def test_si_falla_el_insert_el_saldo_no_cambia(principal_como_app_user, monkeypatch):
    # Scenario: Si falla el insert, el saldo no cambia (TK-02, criterio 11)
    demo = principal_como_app_user
    llamadas = []

    def insert_que_falla(**campos):
        llamadas.append(campos)
        raise RuntimeError("falla simulada después de descontar el saldo")

    monkeypatch.setattr(services, "_crear_movimiento", insert_que_falla)
    with pytest.raises(RuntimeError, match="falla simulada"):
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=demo.med["Omeprazol"],
            cantidad=1,
            motivo=demo.motivo["MERMA"],
        )
    # Control: el error vino del INSERT del Movimiento, no de una validación previa
    assert len(llamadas) == 1
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("59")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
