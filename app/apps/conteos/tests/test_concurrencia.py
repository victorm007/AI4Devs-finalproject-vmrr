"""Carreras del conteo (TK-06): inicios, cierres, y una captura o un cierre que esperan.

Capa de servicio y base de datos, contra PostgreSQL real. Transacciones reales
(transaction=True): cada hilo tiene su conexión y ve lo que los otros confirman.
serialized_rollback=True repone al terminar el Hogar, los grupos y los motivos que borra el
vaciado. El mock lo carga el fixture demo como app_owner, en autocommit, así que queda confirmado
antes de que arranquen los hilos.

Todo lo que llama al servicio corre como app_user: cada hilo hace SET ROLE app_user al abrir su
conexión y la cierra al terminar (en_hilo_como_app_user), y las conexiones propias de psycopg
(conectar_como_app_user) también. El hilo principal solo prepara y comprueba, como app_owner.

Las 2 pruebas "espera" son deterministas: otra conexión (psycopg, como app_user) tiene el bloqueo
y pg_stat_activity confirma que el servicio espera en el FOR NO KEY UPDATE del conteo (design,
decisión 9). Sin el bloqueo de _bloquear_conteo, fallan: la captura esperaría en el INSERT del
renglón y el cierre no esperaría (tasks, 9.2). Las de 2 hilos con Barrier fijan el resultado (uno
bien y uno con la excepción), no el bloqueo: pasan casi siempre aunque falte (design, riesgos).

Rojo esperado: apps.conteos.services y apps.conteos.exceptions no existen, así que falla la
importación del módulo (ModuleNotFoundError) y ningún test llega a correr.
"""

import threading
import time
from datetime import date

import psycopg
import pytest
from django.db import connection

from apps.conteos import services
from apps.conteos.exceptions import ConteoCerrado, ConteoEnProceso
from apps.conteos.models import ConteoFisico, DetalleConteo
from pruebas import ejecutar_sql

pytestmark = pytest.mark.django_db(transaction=True, serialized_rollback=True)

TIEMPO_LIMITE = 20  # segundos: si un hilo se bloquea, el test falla en lugar de colgarse
OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}


def conectar_como_app_user() -> psycopg.Connection:
    """Una conexión propia de psycopg a la base de pruebas, como app_user.

    Copia de la de test_esquema.py (TK-01): un archivo de tests no importa de otro. Sin
    lock_timeout, porque aquí esta conexión es la que tiene el bloqueo, no la que espera. Si
    algo falla después de abrirla, se cierra antes de propagar el error: una conexión abierta
    impediría el vaciado de la base.
    """
    ajustes = connection.settings_dict
    conexion = psycopg.connect(
        dbname=ajustes["NAME"],
        user=ajustes["USER"],
        password=ajustes["PASSWORD"],
        host=ajustes["HOST"] or None,
        port=ajustes["PORT"] or None,
        autocommit=False,
    )
    try:
        conexion.execute("SET ROLE app_user")
        conexion.commit()  # el SET se confirma: un rollback posterior no lo deshace
        assert conexion.execute("SELECT current_user").fetchone() == ("app_user",)
        conexion.rollback()
    except BaseException:
        conexion.close()
        raise
    return conexion


def en_hilo_como_app_user(funcion):
    """Ejecuta la función en la conexión del hilo, como app_user, y la cierra al final.

    El lock_timeout, menor que TIEMPO_LIMITE, hace que un hilo que se queda esperando un
    bloqueo termine con error en lugar de dejar colgado el vaciado.
    """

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


def en_paralelo(funcion, veces=2) -> list:
    """Lanza la función en varios hilos a la vez y devuelve lo que devolvió o lanzó cada uno."""
    barrera = threading.Barrier(veces)
    resultados = []

    @en_hilo_como_app_user
    def tarea():
        barrera.wait(timeout=TIEMPO_LIMITE)
        try:
            resultados.append(funcion())
        except Exception as exc:  # noqa: BLE001 — se compara el tipo en el test
            resultados.append(exc)

    hilos = [threading.Thread(target=tarea) for _ in range(veces)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(TIEMPO_LIMITE)
    vivos = [hilo.name for hilo in hilos if hilo.is_alive()]
    assert not vivos, f"Hilos colgados después de {TIEMPO_LIMITE} s: {vivos}"
    assert len(resultados) == veces, f"un hilo no terminó: {resultados}"
    return resultados


def esperar_a_que_espere(texto_de_la_consulta: str) -> None:
    """Espera hasta que una sesión esté bloqueada en una consulta que contiene ese texto.

    Sondea desde el hilo principal (app_owner, el usuario con que se abren todas las sesiones de
    prueba, así que ve su sentencia en pg_stat_activity). Cada ejecutar_sql es una transacción
    nueva, con una foto nueva de pg_stat_activity.
    """
    limite = time.monotonic() + 5
    while time.monotonic() < limite:
        ((esperando,),) = ejecutar_sql(
            "SELECT count(*) FROM pg_stat_activity "
            "WHERE wait_event_type = 'Lock' AND query ILIKE %s",
            [f"%{texto_de_la_consulta}%"],
        )
        if esperando:
            return
        time.sleep(0.05)
    pytest.fail(f"nadie esperó en {texto_de_la_consulta!r}")


def test_dos_inicios_simultaneos_de_la_misma_entidad(demo):
    # Scenario: 2 inicios simultáneos de la misma Entidad (TK-06, criterio 2)
    # Control: Carmen no tiene conteos
    assert not ConteoFisico.objects.filter(entidad=demo.carmen).exists()
    resultados = en_paralelo(
        lambda: services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    )
    assert sorted(type(r).__name__ for r in resultados) == ["ConteoEnProceso", "ConteoFisico"]
    (creado,) = [r for r in resultados if isinstance(r, ConteoFisico)]
    (rechazo,) = [r for r in resultados if isinstance(r, ConteoEnProceso)]
    # El que pierde recibe el número del conteo del que gana
    assert rechazo.conteo_id == creado.pk
    assert list(ConteoFisico.objects.filter(entidad=demo.carmen).values_list("pk", "estado")) == [
        (creado.pk, "EN_PROCESO")
    ]


def test_dos_cierres_simultaneos(demo):
    # Scenario: 2 cierres simultáneos (TK-06, criterio 17)
    # Control: el conteo 2 sigue EN_PROCESO y tiene renglones
    assert ConteoFisico.objects.get(pk=2).estado == "EN_PROCESO"
    assert DetalleConteo.objects.filter(conteo_id=2).count() == 3
    # Cada hilo lee su propia instancia, como 2 pantallas
    resultados = en_paralelo(lambda: services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2)))
    assert sorted(type(r).__name__ for r in resultados) == ["ConteoCerrado", "ConteoFisico"]
    guardado = ConteoFisico.objects.get(pk=2)
    assert guardado.estado == "CERRADO"
    (cerrado,) = [r for r in resultados if isinstance(r, ConteoFisico)]
    # La hora de cierre es la del que ganó: el segundo no la volvió a escribir
    assert guardado.cerrado_en == cerrado.cerrado_en


def test_la_captura_espera_al_cierre_y_recibe_conteo_cerrado(demo):
    # Scenario: La captura espera al cierre (TK-06, criterio 17)
    losartan = demo.med["Losartán"]
    resultado = []

    @en_hilo_como_app_user
    def capturar():
        try:
            resultado.append(
                services.capturar_renglon(
                    conteo=ConteoFisico.objects.get(pk=2),
                    medicamento=losartan,
                    cantidad_fisica=18,
                )
            )
        except Exception as exc:  # noqa: BLE001 — se compara el tipo abajo
            resultado.append(exc)

    hilo = threading.Thread(target=capturar)
    cierre = conectar_como_app_user()
    try:
        # Cerrado por otra transacción, sin confirmar
        cierre.execute(
            "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = now() WHERE id = 2"
        )
        hilo.start()
        # La captura espera en el bloqueo de la fila del conteo, no en el INSERT del renglón
        esperar_a_que_espere("FOR NO KEY UPDATE")
        assert hilo.is_alive()  # control: sigue esperando
        cierre.commit()
        hilo.join(TIEMPO_LIMITE)
        assert not hilo.is_alive(), f"El hilo sigue vivo después de {TIEMPO_LIMITE} s"
    finally:
        # Siempre, aunque el test falle: primero se libera el bloqueo para que el hilo termine
        cierre.rollback()
        cierre.close()
        if hilo.ident is not None:
            hilo.join(TIEMPO_LIMITE)
    assert len(resultado) == 1 and isinstance(resultado[0], ConteoCerrado), resultado
    assert str(resultado[0]) == "El conteo #2 está cerrado y ya no se puede modificar."
    assert not DetalleConteo.objects.filter(conteo_id=2, medicamento=losartan).exists()


def test_el_cierre_de_un_conteo_vacio_espera_a_su_primer_renglon(demo):
    # Scenario: El cierre espera al primer renglón (TK-06, criterio 17)
    # Sin el bloqueo del servicio, exists() no vería el renglón sin confirmar y el cierre
    # lanzaría ConteoSinRenglones sin esperar
    (conteo,) = en_paralelo(
        lambda: services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE),
        veces=1,
    )
    assert isinstance(conteo, ConteoFisico), conteo
    # Control: el conteo nuevo de Carmen está confirmado, EN_PROCESO y sin renglones
    assert ConteoFisico.objects.get(pk=conteo.pk).estado == "EN_PROCESO"
    assert not DetalleConteo.objects.filter(conteo_id=conteo.pk).exists()
    resultado = []

    @en_hilo_como_app_user
    def cerrar():
        try:
            resultado.append(services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=conteo.pk)))
        except Exception as exc:  # noqa: BLE001 — se compara el tipo abajo
            resultado.append(exc)

    hilo = threading.Thread(target=cerrar)
    captura = conectar_como_app_user()
    try:
        # El primer renglón (33 Eutirox), sin confirmar: tg_detalle_conteo_cerrado toma el FOR
        # SHARE de la fila del conteo
        captura.execute(
            "INSERT INTO detalle_conteo (conteo_id, medicamento_id, cantidad_fisica, "
            "cantidad_sistema) VALUES (%s, %s, 33, 33)",
            [conteo.pk, demo.med["Eutirox"].pk],
        )
        hilo.start()
        # El cierre espera en el bloqueo de la fila del conteo
        esperar_a_que_espere("FOR NO KEY UPDATE")
        assert hilo.is_alive()  # control: sigue esperando
        captura.commit()
        hilo.join(TIEMPO_LIMITE)
        assert not hilo.is_alive(), f"El hilo sigue vivo después de {TIEMPO_LIMITE} s"
    finally:
        captura.rollback()
        captura.close()
        if hilo.ident is not None:
            hilo.join(TIEMPO_LIMITE)
    assert len(resultado) == 1 and isinstance(resultado[0], ConteoFisico), resultado
    guardado = ConteoFisico.objects.get(pk=conteo.pk)
    assert guardado.estado == "CERRADO"
    assert guardado.cerrado_en is not None
    assert list(
        DetalleConteo.objects.filter(conteo_id=conteo.pk).values_list("medicamento_id", flat=True)
    ) == [demo.med["Eutirox"].pk]
