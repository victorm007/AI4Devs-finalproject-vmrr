"""Lecturas del conteo (TK-06, punto de integración 12) sobre el mock, como app_user.

Capa de servicio y base de datos, contra PostgreSQL real y como app_user (como_app_user), igual
que la pantalla de TK-07. Un test por Scenario de los requisitos "Renglones del conteo a ciegas"
y "Lista de conteos" del delta
openspec/changes/archive/2026-11-30-tk-06-servicio-conteos/specs/conteos/spec.md.

Datos del mock (sección 3.4): el conteo 1 es de María (101), CERRADO, de septiembre de 2026, con
Metformina 2/2 y Atorvastatina 0/1 (aunque hoy María tiene 62 Metformina); el conteo 2 es del
Hogar, EN_PROCESO, del 1 al 15 de octubre, con Paracetamol 80/80, Omeprazol 58/59 y Aspirina
Protect 58/58, y le faltan Losartán (20) y Tempra (0, agotado). Carmen (103) tiene Eutirox,
Exelon y Paracetamol; José Luis (102), Cozaar, Donepezilo y Losartán.

Los 2 EXPLAIN (marcados lento) prueban que el índice sirve para la consulta, no que el
planificador lo elija con estas pocas filas: es la misma limitación aceptada en TK-03 y TK-04.

Rojo esperado: apps.conteos.selectors (y apps.conteos.services) no existen, así que falla la
importación del módulo (ModuleNotFoundError) y ningún test llega a correr.

Ajustes de la revisión de TK-06 (410c1cb):
- test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes (menor 3; design, decisión
  4): una instancia leída EN_PROCESO antes de que otra instancia cierre el conteo 2 no muestra
  pendientes, porque el estado lo decide la base. Rojo real: renglones_del_conteo confía en el
  estado de la instancia, así que la lista incluye Losartán y Tempra como pendientes.
- test_los_renglones_usan_uq_detalle_conteo (menor 2; design, decisión 3): explica la consulta
  de detalle_conteo que de verdad hace renglones_del_conteo (capturada con
  CaptureQueriesContext), no una copia escrita en el test. Nace en verde: es la regresión de un
  test de plan (la consulta del selector ya puede usar uq_detalle_conteo).
- test_los_renglones_sin_n_mas_1 no cambia: siguen siendo 2 consultas.

TK-07, parte 2 (al final del archivo; Scenario "Ya registrado" del delta
openspec/changes/tk-07-pantallas-conteo-captura/specs/conteos): movimientos_del_conteo(conteo=)
devuelve {medicamento_id: [ids]} con los Movimientos de la Entidad del conteo que llevan su nota
("Diferencia del conteo #N") y no están corregidos, en una sola consulta. Las bajas se registran
con apps.inventario.services (TK-02), como app_user. Rojo esperado: AttributeError (module
'apps.conteos.selectors' has no attribute 'movimientos_del_conteo') solo en esos 2 tests; los
demás siguen en verde.
"""

import dataclasses
from datetime import date
from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.conteos import selectors, services
from apps.conteos.models import ConteoFisico
from apps.entidades.models import Entidad
from apps.inventario import services as inventario
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql

pytestmark = pytest.mark.usefixtures("como_app_user")

OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}


def resumen(renglones):
    """(nombre, contadas, registradas, diferencia) de cada renglón; None si está pendiente."""
    return [
        (r.medicamento.nombre_comercial, r.cantidad_fisica, r.cantidad_sistema, r.diferencia)
        for r in renglones
    ]


# ---------------------------------------------------------------------------------------------
# Renglones del conteo a ciegas
# ---------------------------------------------------------------------------------------------


def test_al_iniciar_los_pendientes_no_muestran_lo_registrado(demo):
    # Scenario: Al iniciar, los pendientes no muestran lo registrado (HU-03; TK-06, criterio 1)
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    renglones = selectors.renglones_del_conteo(conteo=conteo)
    assert isinstance(renglones, list)
    assert resumen(renglones) == [
        ("Eutirox", None, None, None),
        ("Exelon", None, None, None),
        ("Paracetamol", None, None, None),
    ]
    assert all(r.pendiente for r in renglones)
    # Renglon es un dataclass congelado: la pantalla no puede rellenar lo registrado
    assert all(isinstance(r, selectors.Renglon) for r in renglones)
    assert dataclasses.is_dataclass(selectors.Renglon)
    with pytest.raises(dataclasses.FrozenInstanceError):
        renglones[0].cantidad_sistema = Decimal("33")


def test_los_renglones_del_conteo_2(demo):
    # Scenario: Continuar un conteo en proceso y ver diferencias (HU-03; TK-06, criterio 6)
    renglones = selectors.renglones_del_conteo(conteo=ConteoFisico.objects.get(pk=2))
    # Por nombre sin acentos: Losartán va entre Aspirina Protect y Omeprazol
    assert resumen(renglones) == [
        ("Aspirina Protect", Decimal("58"), Decimal("58"), Decimal("0")),
        ("Losartán", None, None, None),  # pendiente: sin lo registrado (a ciegas)
        ("Omeprazol", Decimal("58"), Decimal("59"), Decimal("-1")),
        ("Paracetamol", Decimal("80"), Decimal("80"), Decimal("0")),
        ("Tempra", None, None, None),  # agotado (saldo 0): también se cuenta
    ]
    assert [r.pendiente for r in renglones] == [False, True, False, False, True]


def test_los_pendientes_de_un_residente_egresado(demo):
    # Scenario: Los pendientes de un residente egresado (HU-03; TK-06, criterio 5)
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 102",
        rol="app_owner",
    )
    jose = Entidad.objects.get(pk=102)
    assert not jose.activa  # control: de verdad egresó
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=jose, **OCTUBRE)
    renglones = selectors.renglones_del_conteo(conteo=conteo)
    assert resumen(renglones) == [
        ("Cozaar", None, None, None),
        ("Donepezilo", None, None, None),
        ("Losartán", None, None, None),
    ]


def test_los_renglones_de_un_conteo_cerrado(demo):
    # Scenario: Consultar un conteo cerrado (HU-03; TK-06, criterio 13)
    # El conteo 1 de María: solo lo capturado, aunque después haya cambiado su saldo
    renglones = selectors.renglones_del_conteo(conteo=ConteoFisico.objects.get(pk=1))
    assert resumen(renglones) == [
        ("Atorvastatina", Decimal("0"), Decimal("1"), Decimal("-1")),
        ("Metformina", Decimal("2"), Decimal("2"), Decimal("0")),
    ]
    assert not any(r.pendiente for r in renglones)


def test_un_conteo_cerrado_no_muestra_pendientes(demo):
    # Scenario: Un conteo cerrado no muestra pendientes (TK-06, criterio 13)
    # El conteo 2 se cierra con Losartán y Tempra sin capturar: ya no son pendientes, porque el
    # conteo cerrado solo muestra lo que se encontró (sin la regla, saldrían los 5)
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO  # control
    assert resumen(selectors.renglones_del_conteo(conteo=conteo)) == [
        ("Aspirina Protect", Decimal("58"), Decimal("58"), Decimal("0")),
        ("Omeprazol", Decimal("58"), Decimal("59"), Decimal("-1")),
        ("Paracetamol", Decimal("80"), Decimal("80"), Decimal("0")),
    ]


def test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes(demo):
    # Scenario: Una instancia leída antes del cierre no muestra pendientes (revisión de TK-06,
    # menor 3)
    # La pantalla leyó el conteo 2 EN_PROCESO
    vieja = ConteoFisico.objects.get(pk=2)
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    # Otro usuario lo cierra después, con otra instancia, con Losartán y Tempra sin capturar
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    # Control: la base lo tiene CERRADO y la instancia vieja no se enteró del cierre
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    # Los mismos renglones que test_un_conteo_cerrado_no_muestra_pendientes: sin pendientes
    assert resumen(selectors.renglones_del_conteo(conteo=vieja)) == [
        ("Aspirina Protect", Decimal("58"), Decimal("58"), Decimal("0")),
        ("Omeprazol", Decimal("58"), Decimal("59"), Decimal("-1")),
        ("Paracetamol", Decimal("80"), Decimal("80"), Decimal("0")),
    ]


def test_los_renglones_sin_n_mas_1(demo, django_assert_num_queries):
    # Scenario: Los renglones sin N+1 (TK-06, pruebas): capturados + pendientes
    conteo = ConteoFisico.objects.get(pk=2)
    with django_assert_num_queries(2):
        renglones = selectors.renglones_del_conteo(conteo=conteo)
        presentaciones = [str(r.medicamento.presentacion) for r in renglones]
    # Control: los 5 renglones, cada uno con su presentación
    assert len(presentaciones) == 5
    assert all(presentaciones)


# ---------------------------------------------------------------------------------------------
# Lista de conteos
# ---------------------------------------------------------------------------------------------


def test_la_lista_de_conteos(demo):
    # Scenario: Lista de conteos (HU-03; TK-06, criterio 14)
    assert [c.pk for c in selectors.listar_conteos()] == [2, 1]
    assert [c.pk for c in selectors.listar_conteos(entidad=demo.maria)] == [1]
    assert [c.pk for c in selectors.listar_conteos(estado="CERRADO")] == [1]
    assert [c.pk for c in selectors.listar_conteos(entidad=demo.hogar, estado="CERRADO")] == []
    # Control del filtro vacío de arriba: el Hogar sí tiene un conteo, EN_PROCESO
    assert [c.pk for c in selectors.listar_conteos(entidad=demo.hogar, estado="EN_PROCESO")] == [2]
    conteo_2, conteo_1 = selectors.listar_conteos()
    assert (conteo_2.renglones, conteo_2.con_diferencia) == (3, 1)
    assert (conteo_1.renglones, conteo_1.con_diferencia) == (2, 1)


def test_la_lista_desempata_por_id(demo):
    # Scenario: La lista desempata por id (TK-06, pruebas)
    carmen = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    jose = services.iniciar_conteo(usuario=demo.operador, entidad=demo.jose, **OCTUBRE)
    # Control: mismo fin de período, y el de José Luis es el más nuevo
    assert carmen.pk < jose.pk
    # El 31 de octubre va antes que el 15 (conteo 2) y que el 30 de septiembre (conteo 1); a
    # igual fin, el más nuevo primero
    assert [c.pk for c in selectors.listar_conteos()] == [jose.pk, carmen.pk, 2, 1]
    # Un conteo nuevo, sin renglones, cuenta 0 y 0
    nuevos = {c.pk: c for c in selectors.listar_conteos()}
    assert (nuevos[jose.pk].renglones, nuevos[jose.pk].con_diferencia) == (0, 0)


def test_la_lista_sin_n_mas_1(demo, django_assert_num_queries):
    # Scenario: La lista sin N+1 (TK-06, pruebas)
    leidos = []
    with django_assert_num_queries(1):
        for conteo in selectors.listar_conteos():
            leidos.append((str(conteo.entidad), conteo.usuario.username))
    # Control: los 2 conteos del mock, con la Entidad y el usuario leídos
    assert [usuario for _, usuario in leidos] == ["operador.demo", "operador.demo"]
    assert all(entidad for entidad, _ in leidos)


# ---------------------------------------------------------------------------------------------
# Plan de ejecución (consulta 2a y lista por Entidad de la sección 3.3)
# ---------------------------------------------------------------------------------------------


def _preparar_plan():
    """Estadísticas al día y sin lectura secuencial, como en apps/inventario/tests/test_selectors.

    ANALYZE exige ser el dueño de las tablas: va como app_owner. El SET LOCAL dura hasta el fin
    de la transacción del test.
    """
    ejecutar_sql("ANALYZE conteo_fisico, detalle_conteo", rol="app_owner")
    ejecutar_sql("SET LOCAL enable_seqscan = off")


@pytest.mark.lento
def test_listar_por_entidad_usa_su_indice(demo):
    # Scenario: Listar por Entidad usa su índice (TK-06, pruebas)
    _preparar_plan()
    # Además, sin Index Scan, como test_historial_usa_los_indices_de_movimiento (TK-04): con 2
    # conteos, el planificador puede preferir recorrer entera la clave primaria, que ya da el
    # orden del GROUP BY de las anotaciones. Sin Index Scan solo queda leer conteo_fisico por un
    # índice con la condición entidad_id, así que el test sigue probando que el índice sirve
    ejecutar_sql("SET LOCAL enable_indexscan = off")
    consulta = selectors.listar_conteos(entidad=demo.maria)
    # Control: la consulta sí encuentra el conteo 1 de María
    assert [c.pk for c in consulta] == [1]
    plan = consulta.explain()
    assert "ix_conteo_entidad_periodo" in plan, plan


def _desde_detalle_conteo(sql: str) -> bool:
    """Si la consulta principal (su primer FROM) lee detalle_conteo.

    No basta con que el SQL contenga FROM "detalle_conteo": la consulta de los pendientes puede
    llevarlo en una subconsulta (los medicamentos sin renglón), y esa no es la consulta 2a.
    """
    partes = sql.split(" FROM ", 1)
    return len(partes) == 2 and partes[1].startswith('"detalle_conteo"')


@pytest.mark.lento
def test_los_renglones_usan_uq_detalle_conteo(demo):
    # Scenario: Los renglones capturados usan uq_detalle_conteo (TK-06, pruebas; consulta 2a)
    # Se explica la consulta que de verdad hace renglones_del_conteo, no una copia (menor 2 de
    # la revisión de TK-06). CaptureQueriesContext guarda cada sentencia ya compuesta, con sus
    # valores, así que se explica tal cual, como el EXPLAIN de la búsqueda del conteo abierto
    # en test_services.py. El conteo se lee antes, para no capturar su SELECT
    conteo = ConteoFisico.objects.get(pk=2)
    with CaptureQueriesContext(connection) as capturadas:
        renglones = selectors.renglones_del_conteo(conteo=conteo)
    # Control: el selector sí devolvió los 5 renglones del conteo 2, 3 de ellos capturados
    assert len(renglones) == 5
    assert sum(not r.pendiente for r in renglones) == 3
    capturados = [
        sql
        for sql in (consulta["sql"] or "" for consulta in capturadas.captured_queries)
        if sql.lstrip().upper().startswith("SELECT") and _desde_detalle_conteo(sql)
    ]
    assert len(capturados) == 1, [c["sql"] for c in capturadas.captured_queries]
    # Control: la consulta capturada, ejecutada tal cual, encuentra los 3 renglones capturados
    assert len(ejecutar_sql(capturados[0])) == 3
    _preparar_plan()
    plan = "\n".join(fila[0] for fila in ejecutar_sql("EXPLAIN " + capturados[0]))
    assert "uq_detalle_conteo" in plan, (capturados[0], plan)


# ---------------------------------------------------------------------------------------------
# TK-07, parte 2: los Movimientos que ya resolvieron una diferencia ("Ya registrado")
# ---------------------------------------------------------------------------------------------

NOTA_CONTEO_2 = "Diferencia del conteo #2"


def baja(demo, origen, nombre: str, nota: str):
    """Una baja de 1 dosis por merma, con el servicio de TK-02 (como app_user)."""
    return inventario.dar_de_baja(
        usuario=demo.operador,
        origen=origen,
        medicamento=demo.med[nombre],
        cantidad=Decimal("1"),
        motivo=demo.motivo["MERMA"],
        nota=nota,
    )


def test_movimientos_del_conteo(demo):
    # Scenario: Ya registrado (revisiones de f064942, m7, y de 5e7d800, m4)
    conteo = ConteoFisico.objects.get(pk=2)
    # Sin Movimientos con la nota del conteo: nada (la rotura 28 tiene otra nota)
    assert selectors.movimientos_del_conteo(conteo=conteo) == {}

    # La baja que resuelve el −1 de Omeprazol del Hogar, con la nota del conteo: la 29
    resuelve = baja(demo, demo.hogar, "Omeprazol", NOTA_CONTEO_2)
    assert resuelve.pk == 29  # control: el siguiente Movimiento del mock
    assert selectors.movimientos_del_conteo(conteo=conteo) == {demo.med["Omeprazol"].pk: [29]}

    # No cuentan: la misma nota en otra Entidad, la nota de otro conteo (#20 empieza como #2) ni
    # una nota distinta
    baja(demo, demo.maria, "Metformina", NOTA_CONTEO_2)
    baja(demo, demo.hogar, "Paracetamol", "Diferencia del conteo #20")
    baja(demo, demo.hogar, "Aspirina Protect", "Diferencia del conteo #1")
    baja(demo, demo.hogar, "Omeprazol", "Cápsula rota")
    assert Movimiento.objects.count() == 33  # control: las 5 bajas se registraron
    assert selectors.movimientos_del_conteo(conteo=conteo) == {demo.med["Omeprazol"].pk: [29]}

    # Corregir la 29 la anula: su corrección no lleva la nota del conteo y ya no cuenta
    inventario.corregir(usuario=demo.operador, movimiento=Movimiento.objects.get(pk=29))
    assert Movimiento.objects.filter(corrige_a_id=29).count() == 1  # control
    assert selectors.movimientos_del_conteo(conteo=conteo) == {}


def test_movimientos_del_conteo_en_una_consulta(demo, django_assert_num_queries):
    # Scenario: Ya registrado (sin N+1: una consulta para todos los renglones del conteo)
    conteo = ConteoFisico.objects.get(pk=2)
    baja(demo, demo.hogar, "Omeprazol", NOTA_CONTEO_2)
    baja(demo, demo.hogar, "Paracetamol", NOTA_CONTEO_2)
    with django_assert_num_queries(1):
        resueltos = selectors.movimientos_del_conteo(conteo=conteo)
    # Control: los 2 Movimientos, cada uno en su Medicamento
    assert resueltos == {demo.med["Omeprazol"].pk: [29], demo.med["Paracetamol"].pk: [30]}
