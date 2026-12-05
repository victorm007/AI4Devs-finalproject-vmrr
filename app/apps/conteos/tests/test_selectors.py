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

Los EXPLAIN (marcados lento) prueban que el índice sirve para la consulta, no que el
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
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-captura/specs/conteos):
movimientos_del_conteo(conteo=) devolvía {medicamento_id: [ids]} con los Movimientos de la
Entidad del conteo que llevan su nota ("Diferencia del conteo #N") y no están corregidos, en una
sola consulta. Las bajas se registran con apps.inventario.services (TK-02), como app_user. Rojo
esperado (entonces): AttributeError (module 'apps.conteos.selectors' has no attribute
'movimientos_del_conteo') solo en esos 2 tests; los demás siguieron en verde.

Ajustes de la revisión de d54807e (tk-07-ajustes-revision-2; design, decisiones 1 y 8; Scenarios
"Ya registrado", "Ya registrado solo con lo que resuelve" y "Un Movimiento anterior al conteo no
cuenta" del delta openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-2/specs/conteos):
- test_movimientos_del_conteo y test_movimientos_del_conteo_en_una_consulta se reescriben con la
  forma nueva: movimientos_del_conteo(*, conteo) -> dict[int, list[Resolucion]], donde
  Resolucion(movimiento_id, tipo, cantidad) es una dataclass congelada de
  apps.conteos.selectors. Cuentan solo las Bajas con origen en la Entidad y las Entradas con
  destino en la Entidad, con la nota exacta, desde creado_en (>=) y sin corregir; una
  Transferencia con la nota, desde o hacia la Entidad, no cuenta. Sigue siendo una consulta.
  Rojo esperado: ImportError (cannot import name 'Resolucion'), dentro de cada test.
- test_un_movimiento_anterior_al_conteo_no_cuenta (N3): una baja de Carmen con la nota
  "Diferencia del conteo #3", registrada antes de iniciar el conteo 3. creado_en se fija con
  ejecutar_sql (como app_owner) un segundo después de la baja, y después en su mismo instante:
  así el test no depende de si la base pone la hora de la transacción o la de la sentencia
  (dentro de la transacción del test, las 2 pueden coincidir). Con el conteo posterior, {}; en
  el mismo instante, sí cuenta (control positivo del límite >=). El filtro por creado_en ya
  existe: la primera parte (el {}) pasa hoy, y el rojo es solo el ImportError de Resolucion en
  el control positivo, que va después.

Ajustes de la revisión acotada de 587f388 (tk-07-ajustes-revision-3, menor 1; delta
openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-3/specs/conteos): solo cambia la
ruta del delta anterior, que ahora es la archivada. Ningún test cambia: todos siguen en verde.

TK-11 (delta
openspec/changes/archive/2026-12-04-tk-11-conteo-impreso/specs/conteos; HU-05): un
conteo CERRADO lista también lo que nadie contó (Renglon.no_contado), con lo registrado al
cerrar: la suma de los Movimientos de la Entidad hasta cerrado_en, incluido, sin lo capturado
(que se excluye en la misma consulta). Cambian 3 tests de TK-06, con su nombre y su Scenario,
que siguen siendo ciertos: test_un_conteo_cerrado_no_muestra_pendientes y
test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes esperan ahora también Losartán y
Tempra como no contados, y test_los_renglones_sin_n_mas_1 cuenta 3 consultas (y 4 cerrado). Los
"después del cierre" cierran el conteo 2 con ejecutar_sql el 15 de octubre de 2026 a las 19:00
(como cargar_mock.sql): no comparan con la hora del servicio, y solo suponen que hoy es
posterior a ese cierre. Rojo esperado (comprobado en una copia: 9 sin los lentos, y 1 lento):
AttributeError ('Renglon' object has no attribute 'no_contado', o el módulo sin
_registrado_al_cerrar) en los que lo leen, y AssertionError en los demás: la lista sin Losartán
ni Tempra, o 2 consultas en vez de 3. El EXPLAIN de la consulta 2d (lento) también falla.
test_los_renglones_de_un_conteo_cerrado (el conteo 1) no cambia y sigue en verde: María no
tenía otros Medicamentos al cerrar.

Revisión de 54fc045 (detalle 1): el párrafo de los EXPLAIN ya no dice "Los 2", porque desde TK-11
son 3 (test_listar_por_entidad_usa_su_indice, test_los_renglones_usan_uq_detalle_conteo y
test_lo_no_contado_usa_los_indices_de_la_entidad). Ningún test cambia. Detalle 2, medido el 4 de
diciembre de 2026 con el año de datos de los tests lentos de TK-08 (175,200 Movimientos, en una
transacción revertida): en proceso, la consulta 2d no lee ningún Movimiento, porque el
planificador usa brin_movimiento_fecha con fecha_hora <= NULL (0.1 ms); cerrado al final del año
tarda 19 ms, también por brin_movimiento_fecha más un filtro, no por los índices de la Entidad.
test_lo_no_contado_usa_los_indices_de_la_entidad sigue probando que esos índices sirven para la
consulta, no que el planificador los elija.
"""

import dataclasses
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.conteos import selectors, services
from apps.conteos.models import ConteoFisico
from apps.entidades.models import Entidad
from apps.inventario import services as inventario
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql, saldo

pytestmark = pytest.mark.usefixtures("como_app_user")

OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}


def resumen(renglones):
    """(nombre, contadas, registradas, diferencia) de cada renglón; None si está pendiente."""
    return [
        (r.medicamento.nombre_comercial, r.cantidad_fisica, r.cantidad_sistema, r.diferencia)
        for r in renglones
    ]


CIERRE_2 = "2026-10-15T19:00:00-06:00"  # después de su inicio (18:00) y del mock (5 de octubre)


def no_contados(renglones):
    """(nombre, registradas) de cada renglón no contado."""
    return [(r.medicamento.nombre_comercial, r.cantidad_sistema) for r in renglones if r.no_contado]


def cerrar_el_conteo_2(cerrado_en=CIERRE_2) -> ConteoFisico:
    """Cierra el conteo 2 en ese instante, como cargar_mock.sql (como app_owner), y lo relee."""
    ejecutar_sql(
        "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = %s WHERE id = 2",
        [cerrado_en],
        rol="app_owner",
    )
    return ConteoFisico.objects.get(pk=2)


def entrada_al_hogar(demo, nombre: str, cantidad: str):
    return inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.hogar,
        medicamento=demo.med[nombre],
        cantidad=Decimal(cantidad),
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar",
    )


def uno(elementos):
    lista = list(elementos)
    assert len(lista) == 1, lista
    return lista[0]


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


LOS_5_DEL_CONTEO_2_CERRADO = [
    ("Aspirina Protect", Decimal("58"), Decimal("58"), Decimal("0")),
    ("Losartán", None, Decimal("20"), None),  # no contado: lo registrado al cerrar
    ("Omeprazol", Decimal("58"), Decimal("59"), Decimal("-1")),
    ("Paracetamol", Decimal("80"), Decimal("80"), Decimal("0")),
    ("Tempra", None, Decimal("0"), None),  # no contado, agotado: también sale
]


def test_un_conteo_cerrado_no_muestra_pendientes(demo):
    # Scenario: Un conteo cerrado no muestra pendientes (TK-06, criterio 13)
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO  # control
    renglones = selectors.renglones_del_conteo(conteo=conteo)
    assert resumen(renglones) == LOS_5_DEL_CONTEO_2_CERRADO
    assert [r.no_contado for r in renglones] == [False, True, False, False, True]
    assert not any(r.pendiente for r in renglones)


def test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes(demo):
    # Scenario: Una instancia leída antes del cierre no muestra pendientes (revisión de TK-06,
    # menor 3)
    vieja = ConteoFisico.objects.get(pk=2)
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    # Control: la base lo tiene CERRADO y la instancia vieja no se enteró del cierre
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    assert vieja.cerrado_en is None
    renglones = selectors.renglones_del_conteo(conteo=vieja)
    assert resumen(renglones) == LOS_5_DEL_CONTEO_2_CERRADO
    assert not any(r.pendiente for r in renglones)


def test_los_renglones_sin_n_mas_1(demo, django_assert_num_queries):
    # Scenario: Los renglones sin N+1 (TK-06, pruebas)
    # EN_PROCESO: capturados, pendientes y lo registrado al cerrar (vacío): 3
    conteo = ConteoFisico.objects.get(pk=2)
    with django_assert_num_queries(3):
        renglones = selectors.renglones_del_conteo(conteo=conteo)
        presentaciones = [str(r.medicamento.presentacion) for r in renglones]
    assert len(presentaciones) == 5  # control: los 5 renglones, cada uno con su presentación
    assert all(presentaciones)
    # CERRADO, con 2 no contados (Carmen) y con 3 (el Hogar, con Ventolin): 4 en los 2. Son 2
    # conteos porque uno cerrado no se vuelve a cerrar (tg_conteo_cerrado)
    carmen = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    services.capturar_renglon(conteo=carmen, medicamento=demo.med["Eutirox"], cantidad_fisica=33)
    carmen = services.cerrar_conteo(conteo=carmen)
    entrada_al_hogar(demo, "Ventolin", "2")
    hogar = cerrar_el_conteo_2(Movimiento.objects.order_by("-fecha_hora").first().fecha_hora)
    for conteo, cuantos in ((carmen, 2), (hogar, 3)):
        with django_assert_num_queries(4):
            renglones = selectors.renglones_del_conteo(conteo=conteo)
            presentaciones = [str(r.medicamento.presentacion) for r in renglones]
        assert sum(r.no_contado for r in renglones) == cuantos  # control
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
MOVIMIENTOS_DEL_MOCK = 28
BAJA = Movimiento.Tipo.BAJA
ENTRADA = Movimiento.Tipo.ENTRADA


def baja(demo, origen, nombre: str, nota: str, cantidad: Decimal = Decimal("1")):
    """Una baja por merma (1 dosis si no se dice otra cosa), con el servicio de TK-02."""
    return inventario.dar_de_baja(
        usuario=demo.operador,
        origen=origen,
        medicamento=demo.med[nombre],
        cantidad=cantidad,
        motivo=demo.motivo["MERMA"],
        nota=nota,
    )


def entrada(demo, destino, nombre: str, nota: str, cantidad: Decimal):
    """Una entrada comprada por el hogar, con el servicio de TK-02 (como app_user)."""
    return inventario.registrar_entrada(
        usuario=demo.operador,
        destino=destino,
        medicamento=demo.med[nombre],
        cantidad=cantidad,
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar - farmacia local",
        nota=nota,
    )


def transferencia(demo, origen, destino, nombre: str, nota: str):
    """Una transferencia de 1 dosis, con el servicio de TK-02 (como app_user)."""
    return inventario.transferir(
        usuario=demo.operador,
        origen=origen,
        destino=destino,
        medicamento=demo.med[nombre],
        cantidad=Decimal("1"),
        nota=nota,
    )


def fijar_inicio_del_conteo(conteo_id: int, instante) -> ConteoFisico:
    """Pone creado_en del conteo en ese instante (como app_owner) y lo devuelve releído."""
    ejecutar_sql(
        "UPDATE conteo_fisico SET creado_en = %s WHERE id = %s",
        [instante, conteo_id],
        rol="app_owner",
    )
    return ConteoFisico.objects.get(pk=conteo_id)


def test_movimientos_del_conteo(demo):
    # Scenario: Ya registrado (revisiones de f064942, m7, y de 5e7d800, m4)
    # Scenario: Ya registrado solo con lo que resuelve (revisión de d54807e, M3)
    from apps.conteos.selectors import Resolucion

    conteo = ConteoFisico.objects.get(pk=2)
    omeprazol, aspirina = demo.med["Omeprazol"], demo.med["Aspirina Protect"]
    # Sin Movimientos con la nota del conteo: nada (la rotura 28 tiene otra nota)
    assert selectors.movimientos_del_conteo(conteo=conteo) == {}

    # La baja que resuelve el −1 de Omeprazol del Hogar, con la nota del conteo: la 29
    resuelve = baja(demo, demo.hogar, "Omeprazol", NOTA_CONTEO_2)
    assert resuelve.pk == MOVIMIENTOS_DEL_MOCK + 1  # control: el siguiente Movimiento del mock
    resultado = selectors.movimientos_del_conteo(conteo=conteo)
    assert resultado == {
        omeprazol.pk: [Resolucion(movimiento_id=resuelve.pk, tipo=BAJA, cantidad=Decimal("1"))]
    }
    # Resolucion es una dataclass congelada, con el tipo de Movimiento y la cantidad en Decimal
    (unica,) = resultado[omeprazol.pk]
    assert isinstance(unica, Resolucion)
    assert dataclasses.is_dataclass(Resolucion)
    with pytest.raises(dataclasses.FrozenInstanceError):
        unica.cantidad = Decimal("2")
    assert unica.tipo == Movimiento.Tipo.BAJA
    assert isinstance(unica.cantidad, Decimal)

    # Una Entrada al Hogar con la nota también cuenta (resolvería un sobrante), con su cantidad
    a_favor = entrada(demo, demo.hogar, "Aspirina Protect", NOTA_CONTEO_2, Decimal("2"))
    esperado = {
        omeprazol.pk: [Resolucion(movimiento_id=resuelve.pk, tipo=BAJA, cantidad=Decimal("1"))],
        aspirina.pk: [Resolucion(movimiento_id=a_favor.pk, tipo=ENTRADA, cantidad=Decimal("2"))],
    }
    assert selectors.movimientos_del_conteo(conteo=conteo) == esperado

    # No cuentan: la misma nota en otra Entidad (una baja de María y una entrada a Carmen), la
    # nota de otro conteo (#20 empieza como #2), una nota distinta, ni las Transferencias con la
    # nota, desde el Hogar o hacia él (con Paracetamol, que no tiene ninguna baja ni entrada con
    # la nota: si una Transferencia contara, aparecería su clave)
    baja(demo, demo.maria, "Metformina", NOTA_CONTEO_2)
    entrada(demo, demo.carmen, "Eutirox", NOTA_CONTEO_2, Decimal("1"))
    baja(demo, demo.hogar, "Paracetamol", "Diferencia del conteo #20")
    baja(demo, demo.hogar, "Aspirina Protect", "Diferencia del conteo #1")
    baja(demo, demo.hogar, "Omeprazol", "Cápsula rota")
    transferencia(demo, demo.hogar, demo.carmen, "Paracetamol", NOTA_CONTEO_2)
    transferencia(demo, demo.carmen, demo.hogar, "Paracetamol", NOTA_CONTEO_2)
    # Control: los 9 Movimientos se registraron, y las 2 Transferencias llevan la nota exacta
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 9
    con_la_nota = Movimiento.objects.filter(nota=NOTA_CONTEO_2, tipo=Movimiento.Tipo.TRANSFERENCIA)
    assert con_la_nota.count() == 2
    assert selectors.movimientos_del_conteo(conteo=conteo) == esperado

    # Corregir la 29 la anula: su corrección no lleva la nota del conteo y ya no cuenta
    inventario.corregir(usuario=demo.operador, movimiento=Movimiento.objects.get(pk=resuelve.pk))
    assert Movimiento.objects.filter(corrige_a_id=resuelve.pk).count() == 1  # control
    assert selectors.movimientos_del_conteo(conteo=conteo) == {
        aspirina.pk: [Resolucion(movimiento_id=a_favor.pk, tipo=ENTRADA, cantidad=Decimal("2"))]
    }


def test_movimientos_del_conteo_en_una_consulta(demo, django_assert_num_queries):
    # Scenario: Ya registrado (sin N+1: una consulta para todos los renglones del conteo)
    from apps.conteos.selectors import Resolucion

    conteo = ConteoFisico.objects.get(pk=2)
    de_omeprazol = baja(demo, demo.hogar, "Omeprazol", NOTA_CONTEO_2)
    de_paracetamol = baja(demo, demo.hogar, "Paracetamol", NOTA_CONTEO_2, Decimal("0.5"))
    a_aspirina = entrada(demo, demo.hogar, "Aspirina Protect", NOTA_CONTEO_2, Decimal("2"))
    # Una Transferencia con la nota, que no cuenta
    transferencia(demo, demo.hogar, demo.carmen, "Omeprazol", NOTA_CONTEO_2)
    with django_assert_num_queries(1):
        resueltos = selectors.movimientos_del_conteo(conteo=conteo)
    # Control: los 3 Movimientos que resuelven, cada uno en su Medicamento, con su tipo y cantidad
    assert resueltos == {
        demo.med["Omeprazol"].pk: [
            Resolucion(movimiento_id=de_omeprazol.pk, tipo=BAJA, cantidad=Decimal("1"))
        ],
        demo.med["Paracetamol"].pk: [
            Resolucion(movimiento_id=de_paracetamol.pk, tipo=BAJA, cantidad=Decimal("0.5"))
        ],
        demo.med["Aspirina Protect"].pk: [
            Resolucion(movimiento_id=a_aspirina.pk, tipo=ENTRADA, cantidad=Decimal("2"))
        ],
    }


def test_un_movimiento_anterior_al_conteo_no_cuenta(demo):
    # Scenario: Un Movimiento anterior al conteo no cuenta (revisión de d54807e, N3)
    # El Hogar ya tiene el conteo 2 en proceso: el conteo 3 es de Carmen (103), que tiene 33
    # Eutirox
    eutirox = demo.med["Eutirox"]
    anterior = baja(demo, demo.carmen, "Eutirox", "Diferencia del conteo #3")
    services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    # Control: el conteo nuevo es el 3, el de la nota
    assert ConteoFisico.objects.filter(entidad=demo.carmen, estado="EN_PROCESO").get().pk == 3
    registrada_en = Movimiento.objects.get(pk=anterior.pk).fecha_hora

    # El conteo empezó un segundo después de la baja: no cuenta
    conteo = fijar_inicio_del_conteo(3, registrada_en + timedelta(seconds=1))
    assert registrada_en < conteo.creado_en  # control
    assert selectors.movimientos_del_conteo(conteo=conteo) == {}

    # Control positivo: con el conteo iniciado en el mismo instante (>=), la misma baja sí cuenta
    from apps.conteos.selectors import Resolucion

    conteo = fijar_inicio_del_conteo(3, registrada_en)
    assert conteo.creado_en == registrada_en  # control
    assert selectors.movimientos_del_conteo(conteo=conteo) == {
        eutirox.pk: [Resolucion(movimiento_id=anterior.pk, tipo=BAJA, cantidad=Decimal("1"))]
    }


# ---------------------------------------------------------------------------------------------
# TK-11: lo que nadie contó, en un conteo cerrado
# ---------------------------------------------------------------------------------------------


def test_un_pendiente_no_es_un_no_contado(demo):
    # La captura a ciegas no cambia: con el conteo EN_PROCESO en la base no hay no contados, y un
    # pendiente sigue sin lo registrado, aunque la instancia diga CERRADO (la base manda)
    falsa = ConteoFisico.objects.get(pk=2)
    falsa.estado = ConteoFisico.Estado.CERRADO  # solo en memoria: no se guarda
    falsa.cerrado_en = timezone.now()
    renglones = selectors.renglones_del_conteo(conteo=falsa)
    assert no_contados(renglones) == []
    pendientes = [r for r in renglones if r.pendiente]
    assert [r.medicamento.nombre_comercial for r in pendientes] == ["Losartán", "Tempra"]
    assert all(r.cantidad_sistema is None for r in pendientes)
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.EN_PROCESO  # control


def test_lo_que_llega_despues_del_cierre_no_cuenta(demo):
    # Scenario: Lo que llega después del cierre no sale (HU-05)
    conteo = cerrar_el_conteo_2()
    entrada_al_hogar(demo, "Ventolin", "2")
    entrada_al_hogar(demo, "Losartán", "5")
    assert saldo(demo.hogar, demo.med["Losartán"]) == Decimal("25")  # control: sí entraron
    assert no_contados(selectors.renglones_del_conteo(conteo=conteo)) == [
        ("Losartán", Decimal("20")),
        ("Tempra", Decimal("0")),
    ]


@pytest.mark.parametrize(
    ("desfase", "sale"),
    [(timedelta(0), True), (timedelta(microseconds=-1), False)],
    ids=["en-el-instante", "un-microsegundo-antes"],
)
def test_el_instante_del_cierre(demo, desfase, sale):
    # Scenario: El instante del cierre (TK-11, decisión 3): fecha_hora <= cerrado_en
    entrada = entrada_al_hogar(demo, "Ventolin", "2")
    entrada.refresh_from_db(fields=["fecha_hora"])  # la pone la base (db_default)
    conteo = cerrar_el_conteo_2(entrada.fecha_hora + desfase)
    esperado = [("Losartán", Decimal("20")), ("Tempra", Decimal("0"))]
    if sale:
        esperado.append(("Ventolin", Decimal("2")))
    assert no_contados(selectors.renglones_del_conteo(conteo=conteo)) == esperado


def test_lo_que_llega_y_sale_por_transferencia(demo):
    # Scenario: Lo que llega y sale por transferencia (TK-11): Paracetamol de Carmen llegó por una
    # Transferencia del Hogar (+20) y salió por una Baja (−6); Exelon, por una Entrada y una Baja
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    services.capturar_renglon(conteo=conteo, medicamento=demo.med["Eutirox"], cantidad_fisica=33)
    conteo = services.cerrar_conteo(conteo=conteo)
    assert resumen(selectors.renglones_del_conteo(conteo=conteo)) == [
        ("Eutirox", Decimal("33"), Decimal("33"), Decimal("0")),
        ("Exelon", None, Decimal("3"), None),
        ("Paracetamol", None, Decimal("14"), None),
    ]


def test_lo_capturado_nunca_sale_como_no_contado(demo):
    # Scenario: Lo capturado nunca sale como no contado (TK-11; revisión de a7523cc, M2). La
    # consulta de lo no contado excluye lo capturado en la base, no con la lista que se leyó
    # antes: un renglón guardado entre la consulta de los capturados y la de lo no contado
    # (mientras otro usuario cierra) no sale como no contado. Se prueba sin esa lista (sin=[]),
    # llamando a la función privada a propósito: la carrera no se puede provocar desde fuera
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    registrado = selectors._registrado_al_cerrar(conteo=conteo, sin=[])
    nombres = {demo.med[n].pk: n for n in ("Losartán", "Tempra")}
    assert {nombres.get(pk, pk): cifra for pk, cifra in registrado.items()} == {
        "Losartán": Decimal("20"),
        "Tempra": Decimal("0"),
    }


@pytest.mark.lento
def test_lo_no_contado_usa_los_indices_de_la_entidad(demo):
    # Scenario: Lo no contado usa los índices de la Entidad (consulta 2d; TK-11). Como
    # test_historial_usa_los_indices_de_movimiento (TK-04): estadísticas al día (ANALYZE, como
    # app_owner, el dueño de la tabla), sin lectura secuencial y sin Index Scan. Sin esto último,
    # con 28 filas el planificador puede preferir ix_movimiento_med_fecha, que ya da el orden del
    # GROUP BY, y filtrar la Entidad (pasó en la copia de verificación). Sin Index Scan, con el
    # mock, el OR de origen y destino se resuelve con los 2 índices (BitmapOr), y lo contado se
    # excluye con un Anti Join sobre uq_detalle_conteo. Prueba que los índices sirven a la
    # consulta, no que el planificador los elija con un año de datos (pendientes.md, "Sin ticket")
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    with CaptureQueriesContext(connection) as consultas:
        selectors.renglones_del_conteo(conteo=conteo)
    sql = uno(c["sql"] for c in consultas.captured_queries if 'FROM "movimiento"' in c["sql"])
    ejecutar_sql("ANALYZE movimiento", rol="app_owner")
    ejecutar_sql("SET LOCAL enable_seqscan = off")
    ejecutar_sql("SET LOCAL enable_indexscan = off")
    with connection.cursor() as cursor:
        cursor.execute(f"EXPLAIN {sql}")
        plan = "\n".join(fila[0] for fila in cursor.fetchall())
    assert "ix_movimiento_origen_med_fecha" in plan, plan
    assert "ix_movimiento_dest_med_fecha" in plan, plan
    assert "Seq Scan on movimiento" not in plan, plan
