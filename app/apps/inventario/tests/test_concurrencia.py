"""Carreras, deadlocks y atomicidad del servicio de Movimientos (TK-02).

Capa de servicio y base de datos, contra PostgreSQL real, nunca SQLite. Estos tests usan
transacciones reales (transaction=True): cada hilo tiene su propia conexión y ve lo que los otros
confirman. serialized_rollback=True repone al terminar los datos semilla (el Hogar, los motivos
de baja y los grupos) que el vaciado borra. El mock lo carga el fixture demo como app_owner, en
autocommit, así que queda confirmado antes de que arranquen los hilos.

Todo corre como app_user (design de TK-02, decisión 8):
- cada hilo hace SET ROLE app_user al abrir su conexión y la cierra al terminar
  (en_hilo_como_app_user);
- los tests sin hilos, y el hilo principal cuando llama al servicio, usan el fixture local
  principal_como_app_user, que hace SET ROLE app_user y, al terminar, RESET ROLE antes del
  vaciado. como_app_user no sirve aquí: sin transacción envolvente, falla a propósito;
- las conexiones propias de psycopg (conectar_como_app_user) también hacen SET ROLE app_user.

Un hilo que sigue vivo después de TIEMPO_LIMITE hace fallar el test (design de TK-02, decisión
10). Cada conexión de hilo lleva además un lock_timeout menor que ese límite: si una
implementación se queda esperando un bloqueo, el hilo termina con error en lugar de dejar
colgado el vaciado.

Rondas (las 2 primeras, archivadas en openspec/changes/archive/):
- TK-02 (2026-11-28-tk-02-servicio-movimientos). Rojo comprobado: sin apps.inventario.services
  ni apps.inventario.exceptions fallaba la importación del módulo.
- Revisión adversarial de TK-02 (2026-11-28-tk-02-ajustes-revision). Rojo comprobado: las 2
  correcciones simultáneas sobre un saldo que no alcanza para las 2 fallaban con "insuficiente"
  según cómo se cruzaran los hilos (la prueba determinista de la segunda comprobación está en
  test_services.py). Las 2 entradas simultáneas, la corrección con la baja, las 2
  transferencias hacia una fila nueva y las transferencias cruzadas con Barrier(20) son de
  regresión, y se validan quitando select_for_update del servicio.
- Revisión de fc747a9 (openspec/changes/tk-02-ajustes-revision-2/specs/inventario/spec.md;
  design, decisión 1): test_cada_operacion_espera_el_bloqueo_al_leer_el_saldo, la prueba
  determinista de que cada operación espera el bloqueo en su SELECT ... FOR UPDATE. Regresión:
  nace en verde, porque fc747a9 ya bloquea con select_for_update; se valida quitándolo (tasks,
  3.1), y entonces la espera cae en el UPDATE del saldo y el test falla en las 4 operaciones.
"""

import functools
import threading
import time
from decimal import Decimal

import psycopg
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

    Este test no distingue si falta order_by("entidad_id") en _bloquear_saldos, porque FOR
    UPDATE ya recorre ix_existencia_med_entidad en ese orden. El orden de los bloqueos y de las
    filas nuevas lo prueban, con el SQL capturado, test_el_bloqueo_lleva_for_update_y_orden_de_
    entidad y test_las_filas_nuevas_se_insertan_en_orden_de_entidad, de test_services.py
    (revisión de fc747a9, menor 2).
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


# ---------------------------------------------------------------------------------------------
# Cada operación espera el bloqueo al leer el saldo (revisión de fc747a9, menor 1; design,
# decisión 1)
#
# Una conexión propia de psycopg bloquea con FOR UPDATE la fila de saldo que va a tocar la
# operación; la operación corre en un hilo, y una tercera conexión, en autocommit, sondea
# pg_stat_activity hasta ver que la sesión del hilo espera un bloqueo. El sondeo no puede ir en
# la conexión que bloquea: pg_stat_activity se toma como una foto por transacción, y esa
# transacción sigue abierta. Sin select_for_update la operación también esperaría, pero en el
# UPDATE del saldo: por eso se exige que la sentencia en espera lleve FOR UPDATE.
# ---------------------------------------------------------------------------------------------

SIN_PRIVILEGIO = "<insufficient privilege>"


def conectar_como_app_user(*, autocommit: bool) -> psycopg.Connection:
    """Una conexión propia de psycopg a la base de pruebas, como app_user.

    Mismo patrón que conectar_como_app_user de apps/conteos/tests/test_esquema.py: el SET ROLE
    se confirma, para que no lo deshaga un ROLLBACK posterior, y si algo falla después de abrir
    la conexión, se cierra antes de propagar el error (una conexión abierta impediría el
    vaciado de la base).
    """
    ajustes = connection.settings_dict
    conexion = psycopg.connect(
        dbname=ajustes["NAME"],
        user=ajustes["USER"],
        password=ajustes["PASSWORD"],
        host=ajustes["HOST"] or None,
        port=ajustes["PORT"] or None,
        autocommit=autocommit,
    )
    try:
        conexion.execute("SET ROLE app_user")
        if not autocommit:
            conexion.commit()
        assert conexion.execute("SELECT current_user").fetchone() == ("app_user",)
        if not autocommit:
            conexion.rollback()
    except BaseException:
        conexion.close()
        raise
    return conexion


def sesion_de(sondeo: psycopg.Connection, pid: int) -> tuple[str | None, str | None]:
    """El tipo de espera y la sentencia actual de la sesión pid, en una foto nueva."""
    fila = sondeo.execute(
        "SELECT wait_event_type, query FROM pg_stat_activity WHERE pid = %s", [pid]
    ).fetchone()
    assert fila is not None, f"pg_stat_activity no tiene la sesión {pid}"
    return fila


def asegurar_que_ve_la_sesion(sondeo: psycopg.Connection, pid: int) -> None:
    """Exige que el sondeo vea la sentencia y la espera de la sesión del hilo.

    pg_stat_activity solo muestra esas columnas a quien tenga los privilegios del usuario con
    que se abrió la sesión. El hilo abre la suya con el usuario de la configuración de pruebas
    y después hace SET ROLE app_user. El sondeo empieza como app_user (encargo de la ronda); si
    así ve "<insufficient privilege>", vuelve al usuario con que se abrió, el mismo de la sesión
    del hilo, que siempre ve sus propias sesiones (design, riesgos). Es solo el instrumento de
    medida: la operación sigue corriendo como app_user.
    """
    _, sentencia = sesion_de(sondeo, pid)
    if sentencia == SIN_PRIVILEGIO:
        sondeo.execute("RESET ROLE")
        _, sentencia = sesion_de(sondeo, pid)
    assert sentencia != SIN_PRIVILEGIO, "El sondeo no ve la sesión del hilo en pg_stat_activity"


def esperar_el_bloqueo(sondeo: psycopg.Connection, pid: int, hilo: threading.Thread):
    """Sondea cada 50 ms hasta que la sesión espera un bloqueo; devuelve la sentencia en espera.

    Devuelve None si se agota TIEMPO_LIMITE o si el hilo termina sin haber esperado.
    """
    limite = time.monotonic() + TIEMPO_LIMITE
    while time.monotonic() < limite and hilo.is_alive():
        tipo_de_espera, sentencia = sesion_de(sondeo, pid)
        if tipo_de_espera == "Lock":
            return sentencia
        time.sleep(0.05)
    return None


def _espera_de_entrada(demo):
    """Entrada de 1 Eutirox para Carmen, que tiene 33."""
    eutirox = demo.med["Eutirox"]

    def operar():
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=eutirox,
            cantidad=Decimal("1"),
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )

    return (demo.carmen, eutirox), operar, [(demo.carmen, eutirox, Decimal("34"))], 1


def _espera_de_transferencia(demo):
    """Transferencia de 1 Paracetamol del Hogar (80) a Carmen (14), con la fila de Carmen
    bloqueada: el servicio bloquea primero la del Hogar (entidad 1) y espera en la de Carmen.
    """
    paracetamol = demo.med["Paracetamol"]

    def operar():
        services.transferir(
            usuario=demo.operador,
            origen=demo.hogar,
            destino=demo.carmen,
            medicamento=paracetamol,
            cantidad=Decimal("1"),
        )

    saldos = [
        (demo.carmen, paracetamol, Decimal("15")),
        (demo.hogar, paracetamol, Decimal("79")),
    ]
    return (demo.carmen, paracetamol), operar, saldos, 1


def _espera_de_baja(demo):
    """Baja de 1 Omeprazol del Hogar, que tiene 59, por merma."""
    omeprazol = demo.med["Omeprazol"]

    def operar():
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=omeprazol,
            cantidad=Decimal("1"),
            motivo=demo.motivo["MERMA"],
        )

    return (demo.hogar, omeprazol), operar, [(demo.hogar, omeprazol, Decimal("58"))], 1


def _espera_de_correccion(demo):
    """Corrección de una entrada de 10 Eutirox para Carmen (33 + 10), ya confirmada."""
    eutirox = demo.med["Eutirox"]
    # Se confirma (autocommit, en el hilo principal) antes de bloquear la fila
    entrada = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=eutirox,
        cantidad=Decimal("10"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    assert saldo(demo.carmen, eutirox) == Decimal("43")

    def operar():
        services.corregir(usuario=demo.operador, movimiento=entrada)

    # 2 Movimientos nuevos: la entrada de la preparación y su corrección
    return (demo.carmen, eutirox), operar, [(demo.carmen, eutirox, Decimal("33"))], 2


@pytest.mark.parametrize(
    "preparar",
    [_espera_de_entrada, _espera_de_transferencia, _espera_de_baja, _espera_de_correccion],
    ids=["entrada", "transferencia", "baja", "correccion"],
)
def test_cada_operacion_espera_el_bloqueo_al_leer_el_saldo(principal_como_app_user, preparar):
    # Scenario: Cada operación espera el bloqueo al leer el saldo (revisión de fc747a9, menor 1)
    # Regresión: nace en verde (ver el docstring del módulo)
    demo = principal_como_app_user
    (entidad, medicamento), operar, saldos_esperados, movimientos_nuevos = preparar(demo)
    pid = {}
    listo = threading.Event()
    errores = []

    @en_hilo_como_app_user
    def operar_en_hilo():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            pid["valor"] = cursor.fetchone()[0]
        listo.set()
        operar()

    def objetivo():
        try:
            operar_en_hilo()
        except BaseException as error:  # noqa: BLE001 - el hilo no debe tragarse el error
            errores.append(error)
        finally:
            listo.set()

    hilo = threading.Thread(target=objetivo)
    bloqueo = sondeo = None
    try:
        bloqueo = conectar_como_app_user(autocommit=False)
        bloqueadas = bloqueo.execute(
            "SELECT saldo FROM existencia WHERE entidad_id = %s AND medicamento_id = %s FOR UPDATE",
            [entidad.pk, medicamento.pk],
        ).fetchall()
        # Control: la fila existe y queda bloqueada por esta transacción, que sigue abierta
        assert len(bloqueadas) == 1, bloqueadas
        sondeo = conectar_como_app_user(autocommit=True)

        hilo.start()
        assert listo.wait(TIEMPO_LIMITE), "El hilo no llegó a registrar su pid"
        assert "valor" in pid, errores
        asegurar_que_ve_la_sesion(sondeo, pid["valor"])

        en_espera = esperar_el_bloqueo(sondeo, pid["valor"], hilo)
        assert en_espera is not None, (
            f"La sesión {pid['valor']} no llegó a esperar un bloqueo en {TIEMPO_LIMITE} s: "
            f"{errores}"
        )
        # La espera es en la lectura del saldo, no en su UPDATE
        assert "FOR UPDATE" in en_espera, en_espera
        # Control: la operación sigue esperando hasta que se libere el bloqueo
        assert hilo.is_alive()

        bloqueo.rollback()  # libera la fila sin tocar el saldo
        hilo.join(TIEMPO_LIMITE)
        assert not hilo.is_alive(), f"El hilo sigue vivo después de {TIEMPO_LIMITE} s"
        assert not errores, errores
    finally:
        # Siempre, aunque el test falle: primero se libera el bloqueo para que el hilo termine
        if bloqueo is not None:
            bloqueo.rollback()
            bloqueo.close()
        if hilo.ident is not None:
            hilo.join(TIEMPO_LIMITE)
        if sondeo is not None:
            sondeo.close()

    for entidad_esperada, medicamento_esperado, saldo_esperado in saldos_esperados:
        assert saldo(entidad_esperada, medicamento_esperado) == saldo_esperado
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + movimientos_nuevos
