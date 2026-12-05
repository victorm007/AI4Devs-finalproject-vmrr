"""Filtros de plantilla del conteo: período, cierre y diferencia en palabras (TK-07, parte 1).

Capa de servicio, sin HTTP: los filtros de apps.conteos.templatetags.conteos_extras (punto de
integración 19, que también usará el conteo impreso de TK-11) solo dan formato. Los que leen el
conteo del mock usan la base (datos_demo); los demás no la tocan.

Cubre los Scenarios del delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-lectura/specs/conteos:
- "Diferencia con signo, palabra y color": con_signo, resultado y clase_diferencia (el menos es
  U+2212, y un pendiente, None, no muestra ninguna de las 3 cosas).
- "Período y cierre en palabras": periodo (del mismo mes, entre meses, entre años y de un solo
  día) y fecha_hora_larga en la hora del hogar, sin depender del idioma activo.

periodo(conteo) lee solo periodo_inicio y periodo_fin, así que los casos sin base usan un
SimpleNamespace con esos 2 atributos.

Rojo esperado: apps.conteos.templatetags no existe, así que falla la importación del módulo
(ModuleNotFoundError) y ningún test llega a correr.

TK-07, parte 2 (al final del archivo): url_para_resolver(*, renglon, conteo, volver) y
nota_de_resolucion(conteo), que amplían el punto de integración 19. Cubren el Scenario "Resolver
una diferencia" y "Resolver un sobrante" del delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-captura/specs/conteos:
- test_url_para_resolver_un_faltante: Omeprazol del conteo 2 (−1) da exactamente la baja
  prellenada de TK-04 (punto de integración 15), con la nota y volver.
- test_url_para_resolver_un_sobrante: Ventolin agregado con 2 a un conteo de Carmen (+2) da la
  entrada con origen OTRO y "Conteo físico #N"; nada si Carmen egresó o Ventolin se dio de baja.
- test_url_para_resolver_sin_diferencia: un pendiente (None) y un 0, nada.
Los nombres nuevos se importan dentro de cada test, para que los de la parte 1 sigan en verde.
Rojo esperado: ImportError (cannot import name 'url_para_resolver') en esos 3 tests.

Ajustes de la revisión de d54807e y revisión manual de TK-07 (tk-07-ajustes-revision-2; design,
decisiones 9 y 10; delta openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-2/specs):
- test_url_para_resolver_un_faltante y test_url_para_resolver_un_sobrante: la URL lleva además
  siguiente, con la misma ruta que volver y después de él ("...&volver=%2Fconteos%2F2%2F
  &siguiente=%2Fconteos%2F2%2F"), para que guardar vuelva al conteo (Scenario "Volver al conteo
  al guardar"). La firma no cambia. Rojo esperado: la URL de hoy no tiene siguiente.
- test_resumen_de_lo_registrado: resumen_de_lo_registrado(*, diferencia, resoluciones) -> str
  (Scenarios "Registrado de más", "Registrado completo" y "Falta por registrar"): "" sin
  diferencia o sin resoluciones; si no, "Registrado: {suma} de {|diferencia|} dosis · " y
  "completo", "faltan {x} por registrar" o "{x} de más", con el formato del filtro dosis (sin
  ceros sobrantes). Las resoluciones son Resolucion de apps.conteos.selectors, importada dentro
  del test. Rojo esperado: ImportError (cannot import name 'resumen_de_lo_registrado').

Ajustes de la revisión acotada de 587f388 (tk-07-ajustes-revision-3, menor 6; design, decisión 1;
delta openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-3/specs/conteos, Requirement
"Lo registrado contra la diferencia"): test_resumen_de_lo_registrado espera "Movimientos
registrados: {suma} de {|diferencia|} dosis · ..." en vez de "Registrado: ...", para que no se
confunda con "Registradas: 33" (la foto del saldo), y que el texto no empiece por "Registrado: ".
El nombre de la función no cambia (punto de integración 19). Rojo esperado: AssertionError en
los 9 casos con resumen (la función todavía devuelve "Registrado: ..."); los 5 sin resumen ("")
siguen en verde.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from django.template import Context, Template
from django.utils import translation

from apps.conteos import selectors
from apps.conteos import services as conteos
from apps.conteos.models import ConteoFisico
from apps.conteos.templatetags.conteos_extras import (
    clase_diferencia,
    con_signo,
    fecha_hora_larga,
    periodo,
    resultado,
)
from pruebas import ejecutar_sql

MENOS = "−"  # el signo menos de la tipografía, no el guion


def conteo_de(inicio: date, fin: date) -> SimpleNamespace:
    return SimpleNamespace(periodo_inicio=inicio, periodo_fin=fin)


PERIODOS = [
    (date(2026, 10, 1), date(2026, 10, 15), "del 1 al 15 de octubre de 2026"),
    (date(2026, 9, 1), date(2026, 9, 30), "del 1 al 30 de septiembre de 2026"),
    (date(2026, 9, 25), date(2026, 10, 5), "del 25 de septiembre al 5 de octubre de 2026"),
    (date(2026, 12, 15), date(2027, 1, 15), "del 15 de diciembre de 2026 al 15 de enero de 2027"),
    (date(2026, 10, 5), date(2026, 10, 5), "el 5 de octubre de 2026"),
]


@pytest.mark.parametrize(
    ("inicio", "fin", "esperado"),
    PERIODOS,
    ids=["conteo-2", "conteo-1", "entre-meses", "entre-anios", "un-solo-dia"],
)
def test_periodo_en_palabras(inicio, fin, esperado):
    # Scenario: Período y cierre en palabras (punto de integración 19)
    assert periodo(conteo_de(inicio, fin)) == esperado
    # Sin depender del idioma activo: los meses no salen de la traducción
    with translation.override("en"):
        assert periodo(conteo_de(inicio, fin)) == esperado


def test_periodo_de_los_conteos_del_mock(datos_demo):
    # Scenario: Período y cierre en palabras (punto de integración 19): con los conteos reales
    assert periodo(ConteoFisico.objects.get(pk=2)) == "del 1 al 15 de octubre de 2026"
    assert periodo(ConteoFisico.objects.get(pk=1)) == "del 1 al 30 de septiembre de 2026"


def test_fecha_hora_larga_en_la_hora_del_hogar(datos_demo):
    # Scenario: Período y cierre en palabras (punto de integración 19): el cierre del conteo 1
    # es 2026-09-30 21:30-06:00, que en UTC ya es el 1 de octubre a las 03:30
    cerrado_en = ConteoFisico.objects.get(pk=1).cerrado_en
    # Control: la base lo devuelve con zona, y en UTC es otro día
    assert cerrado_en.astimezone(UTC) == datetime(2026, 10, 1, 3, 30, tzinfo=UTC)
    assert fecha_hora_larga(cerrado_en) == "30 de septiembre de 2026 a las 21:30"
    # El mismo instante escrito en UTC da la misma hora del hogar
    assert (
        fecha_hora_larga(datetime(2026, 10, 1, 3, 30, tzinfo=UTC))
        == "30 de septiembre de 2026 a las 21:30"
    )
    with translation.override("en"):
        assert fecha_hora_larga(cerrado_en) == "30 de septiembre de 2026 a las 21:30"
    # Un conteo en proceso no tiene cierre
    assert fecha_hora_larga(None) == ""


@pytest.mark.parametrize(
    ("diferencia", "signo", "palabra", "clase"),
    [
        (Decimal("-1"), f"{MENOS}1", "Faltante", "text-bg-danger"),
        # Así llega de la base (numeric(10,2)): sin ceros sobrantes, como el filtro dosis
        (Decimal("-1.00"), f"{MENOS}1", "Faltante", "text-bg-danger"),
        (Decimal("2"), "+2", "Sobrante", "text-bg-warning"),
        (Decimal("2.00"), "+2", "Sobrante", "text-bg-warning"),
        (Decimal("0"), "0", "Cuadra", "text-bg-success"),
        (Decimal("0.00"), "0", "Cuadra", "text-bg-success"),
        # Un pendiente no muestra ninguna de las 3 cosas
        (None, "", "", ""),
    ],
    ids=["-1", "-1.00", "+2", "+2.00", "0", "0.00", "pendiente"],
)
def test_diferencia_con_signo_palabra_y_clase(diferencia, signo, palabra, clase):
    # Scenario: Diferencia con signo, palabra y color (TK-07, descripción técnica 4)
    assert con_signo(diferencia) == signo
    assert resultado(diferencia) == palabra
    assert clase_diferencia(diferencia) == clase
    if diferencia is not None and diferencia < 0:
        assert "-" not in con_signo(diferencia)  # el menos es U+2212, no el guion


def test_los_filtros_se_usan_desde_la_plantilla():
    # Scenario: Diferencia con signo, palabra y color (TK-07, descripción técnica 4): los filtros
    # están registrados en la biblioteca conteos_extras
    plantilla = Template(
        "{% load conteos_extras %}"
        "[{{ diferencia|con_signo }} · {{ diferencia|resultado }}"
        "|{{ diferencia|clase_diferencia }}]"
        "[{{ conteo|periodo }}][{{ cierre|fecha_hora_larga }}]"
    )
    html = plantilla.render(
        Context(
            {
                "diferencia": Decimal("-1.00"),
                "conteo": conteo_de(date(2026, 10, 1), date(2026, 10, 15)),
                "cierre": datetime(2026, 10, 1, 3, 30, tzinfo=UTC),
            }
        )
    )
    assert html == (
        f"[{MENOS}1 · Faltante|text-bg-danger]"
        "[del 1 al 15 de octubre de 2026][30 de septiembre de 2026 a las 21:30]"
    )


# ---------------------------------------------------------------------------------------------
# TK-07, parte 2: el enlace que resuelve una diferencia (punto de integración 19)
# ---------------------------------------------------------------------------------------------


def renglon_de(conteo_id: int, nombre: str):
    """El Renglon de ese Medicamento, leído de nuevo (con la Entidad y el Medicamento al día)."""
    conteo = ConteoFisico.objects.select_related("entidad").get(pk=conteo_id)
    renglones = selectors.renglones_del_conteo(conteo=conteo)
    encontrados = [r for r in renglones if r.medicamento.nombre_comercial == nombre]
    assert len(encontrados) == 1, [r.medicamento.nombre_comercial for r in renglones]
    return conteo, encontrados[0]


def test_url_para_resolver_un_faltante(como_app_user):
    # Scenario: Resolver una diferencia (HU-03): la baja de TK-04 ya llenada
    from apps.conteos.templatetags.conteos_extras import nota_de_resolucion, url_para_resolver

    conteo, omeprazol = renglon_de(2, "Omeprazol")
    # Control: el renglón del mock, con −1
    assert omeprazol.diferencia == Decimal("-1")
    assert nota_de_resolucion(conteo) == "Diferencia del conteo #2"
    # siguiente, después de volver y con la misma ruta: guardar vuelve al conteo (revisión
    # manual de TK-07, 1.2)
    assert url_para_resolver(renglon=omeprazol, conteo=conteo, volver="/conteos/2/") == (
        "/inventario/bajas/?origen=1&medicamento=5&cantidad=1"
        "&nota=Diferencia+del+conteo+%232&volver=%2Fconteos%2F2%2F&siguiente=%2Fconteos%2F2%2F"
    )


def test_url_para_resolver_un_sobrante(como_app_user):
    # Scenario: Resolver un sobrante (HU-03, mecánica, paso 4)
    from apps.conteos.templatetags.conteos_extras import nota_de_resolucion, url_para_resolver

    demo = como_app_user
    ventolin = demo.med["Ventolin"]
    nuevo = conteos.iniciar_conteo(
        usuario=demo.operador,
        entidad=demo.carmen,
        periodo_inicio=date(2026, 10, 1),
        periodo_fin=date(2026, 10, 31),
    )
    n = nuevo.pk
    conteos.capturar_renglon(conteo=nuevo, medicamento=ventolin, cantidad_fisica=Decimal("2"))
    volver = f"/conteos/{n}/"
    conteo, renglon = renglon_de(n, "Ventolin")
    # Control: Carmen no tenía Ventolin, así que lo registrado es 0 y sobran 2
    assert (renglon.cantidad_sistema, renglon.diferencia) == (Decimal("0"), Decimal("2"))
    assert nota_de_resolucion(conteo) == f"Diferencia del conteo #{n}"

    url = url_para_resolver(renglon=renglon, conteo=conteo, volver=volver)
    partes = urlsplit(url)
    assert partes.path == "/inventario/entradas/", url
    assert parse_qs(partes.query) == {
        "destino": [str(demo.carmen.pk)],
        "medicamento": [str(ventolin.pk)],
        "cantidad": ["2"],
        "origen_entrada": ["OTRO"],
        "entregado_por": [f"Conteo físico #{n}"],
        "nota": [f"Diferencia del conteo #{n}"],
        "volver": [volver],
        "siguiente": [volver],
    }, url
    assert f"entregado_por=Conteo+f%C3%ADsico+%23{n}" in partes.query, url
    # siguiente va al final, después de volver (revisión manual de TK-07, 1.2)
    assert partes.query.endswith(f"&volver=%2Fconteos%2F{n}%2F&siguiente=%2Fconteos%2F{n}%2F"), url

    # Carmen egresa: una entrada para ella no se puede registrar, así que no se ofrece
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 103",
        rol="app_owner",
    )
    conteo, renglon = renglon_de(n, "Ventolin")
    assert not conteo.entidad.activa  # control
    assert url_para_resolver(renglon=renglon, conteo=conteo, volver=volver) == ""

    # De vuelta activa, se ofrece otra vez; con Ventolin dado de baja del catálogo, no
    ejecutar_sql(
        "UPDATE residente SET estado = 'ACTIVO', fecha_baja = NULL WHERE entidad_id = 103",
        rol="app_owner",
    )
    conteo, renglon = renglon_de(n, "Ventolin")
    assert url_para_resolver(renglon=renglon, conteo=conteo, volver=volver) == url
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE id = %s", [ventolin.pk], rol="app_owner"
    )
    conteo, renglon = renglon_de(n, "Ventolin")
    assert not renglon.medicamento.activo  # control
    assert url_para_resolver(renglon=renglon, conteo=conteo, volver=volver) == ""


def test_url_para_resolver_sin_diferencia(como_app_user):
    # Requirement: Resolver una diferencia desde el renglón (solo un faltante o un sobrante)
    from apps.conteos.templatetags.conteos_extras import url_para_resolver

    conteo, losartan = renglon_de(2, "Losartán")
    assert losartan.diferencia is None  # pendiente
    assert url_para_resolver(renglon=losartan, conteo=conteo, volver="/conteos/2/") == ""
    conteo, paracetamol = renglon_de(2, "Paracetamol")
    assert paracetamol.diferencia == Decimal("0")  # cuadra
    assert url_para_resolver(renglon=paracetamol, conteo=conteo, volver="/conteos/2/") == ""
    # Control: en el mismo conteo, el faltante sí tiene enlace
    conteo, omeprazol = renglon_de(2, "Omeprazol")
    assert url_para_resolver(renglon=omeprazol, conteo=conteo, volver="/conteos/2/")


# ---------------------------------------------------------------------------------------------
# Revisión manual de TK-07 (tk-07-ajustes-revision-2): lo registrado contra la diferencia
# ---------------------------------------------------------------------------------------------

# (diferencia, [(tipo, cantidad)], esperado). Las cantidades, también como llegan de la base
# (numeric(10,2)), para que el formato sea el del filtro dosis, sin ceros sobrantes. El texto
# empieza por "Movimientos registrados: " (revisión acotada de 587f388, menor 6)
RESUMENES = [
    # Registrado de más: Eutirox de Carmen, 0.5 contadas contra 33 registradas
    (
        Decimal("-32.5"),
        [("BAJA", "32.5"), ("BAJA", "0.5")],
        "Movimientos registrados: 33 de 32.5 dosis · 0.5 de más",
    ),
    (
        Decimal("-32.50"),
        [("BAJA", "32.50"), ("BAJA", "0.50")],
        "Movimientos registrados: 33 de 32.5 dosis · 0.5 de más",
    ),
    # Registrado completo: Omeprazol del conteo 2
    (Decimal("-1"), [("BAJA", "1")], "Movimientos registrados: 1 de 1 dosis · completo"),
    (Decimal("-1.00"), [("BAJA", "1.00")], "Movimientos registrados: 1 de 1 dosis · completo"),
    # Falta por registrar: un faltante y un sobrante
    (
        Decimal("-32.5"),
        [("BAJA", "0.5")],
        "Movimientos registrados: 0.5 de 32.5 dosis · faltan 32 por registrar",
    ),
    (
        Decimal("5"),
        [("ENTRADA", "2")],
        "Movimientos registrados: 2 de 5 dosis · faltan 3 por registrar",
    ),
    (
        Decimal("5.00"),
        [("ENTRADA", "2.00")],
        "Movimientos registrados: 2 de 5 dosis · faltan 3 por registrar",
    ),
    # Un sobrante completo y uno de más
    (Decimal("2"), [("ENTRADA", "2")], "Movimientos registrados: 2 de 2 dosis · completo"),
    (
        Decimal("2"),
        [("ENTRADA", "1.5"), ("ENTRADA", "1")],
        "Movimientos registrados: 2.5 de 2 dosis · 0.5 de más",
    ),
    # Sin resoluciones, sin diferencia (cuadra) o pendiente: nada
    (Decimal("-1"), [], ""),
    (Decimal("0"), [("BAJA", "1")], ""),
    (Decimal("0.00"), [], ""),
    (None, [("BAJA", "1")], ""),
    (None, [], ""),
]


@pytest.mark.parametrize(
    ("diferencia", "resoluciones", "esperado"),
    RESUMENES,
    ids=[
        "de-mas",
        "de-mas-de-la-base",
        "completo",
        "completo-de-la-base",
        "faltan-en-un-faltante",
        "faltan-en-un-sobrante",
        "faltan-de-la-base",
        "sobrante-completo",
        "sobrante-de-mas",
        "sin-resoluciones",
        "cuadra",
        "cuadra-sin-resoluciones",
        "pendiente",
        "pendiente-sin-resoluciones",
    ],
)
def test_resumen_de_lo_registrado(diferencia, resoluciones, esperado):
    # Scenario: Registrado de más (revisión manual de TK-07, 1.2 y 1.5)
    # Scenario: Registrado completo (revisión manual de TK-07)
    # Scenario: Falta por registrar (revisión manual de TK-07)
    from apps.conteos.selectors import Resolucion
    from apps.conteos.templatetags.conteos_extras import resumen_de_lo_registrado
    from apps.inventario.models import Movimiento

    lista = [
        Resolucion(movimiento_id=29 + i, tipo=Movimiento.Tipo[tipo], cantidad=Decimal(cantidad))
        for i, (tipo, cantidad) in enumerate(resoluciones)
    ]
    obtenido = resumen_de_lo_registrado(diferencia=diferencia, resoluciones=lista)
    assert obtenido == esperado
    # El texto viejo, que se confundía con "Registradas: 33" (la foto del saldo), ya no sale
    assert not obtenido.startswith("Registrado: "), obtenido
    if esperado:
        assert obtenido.startswith("Movimientos registrados: "), obtenido
    # Las cantidades no cambian el texto si llegan en otro orden
    assert (
        resumen_de_lo_registrado(diferencia=diferencia, resoluciones=list(reversed(lista)))
        == esperado
    )
