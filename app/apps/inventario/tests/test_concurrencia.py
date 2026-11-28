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
"""

import functools
import threading
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from django.db import connection
from django.db.transaction import TransactionManagementError

from apps.inventario import services
from apps.inventario.exceptions import ExistenciaInsuficiente, MovimientoYaCorregido
from apps.inventario.models import Movimiento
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
    errores = []

    def objetivo():
        try:
            funcion()
        except BaseException as error:  # noqa: BLE001 - el hilo no debe tragarse el error
            errores.append(error)

    hilos = [threading.Thread(target=objetivo) for _ in range(cuantos)]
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
    # Scenario: Transferencias cruzadas sin deadlock (TK-02, criterio 10)
    paracetamol = demo.med["Paracetamol"]
    assert saldo(demo.hogar, paracetamol) == Decimal("80")
    assert saldo(demo.carmen, paracetamol) == Decimal("14")

    @en_hilo_como_app_user
    def transferir(origen, destino):
        services.transferir(
            usuario=demo.operador,
            origen=origen,
            destino=destino,
            medicamento=paracetamol,
            cantidad=1,
        )

    pares = [(demo.hogar, demo.carmen), (demo.carmen, demo.hogar)] * 10
    pool = ThreadPoolExecutor(max_workers=10)
    try:
        futuros = [pool.submit(transferir, origen, destino) for origen, destino in pares]
        for futuro in futuros:
            futuro.result(timeout=TIEMPO_LIMITE)  # relanza cualquier error del hilo
    finally:
        # Sin esperar: si un hilo se colgó, el test ya falló con el TimeoutError de arriba
        pool.shutdown(wait=False, cancel_futures=True)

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
