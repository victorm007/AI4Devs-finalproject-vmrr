"""Filtros de plantilla del conteo: período, cierre y diferencia en palabras (TK-07, parte 1).

Capa de servicio, sin HTTP: los filtros de apps.conteos.templatetags.conteos_extras (punto de
integración 19, que también usará el conteo impreso de TK-11) solo dan formato. Los que leen el
conteo del mock usan la base (datos_demo); los demás no la tocan.

Cubre los Scenarios del delta openspec/changes/tk-07-pantallas-conteo-lectura/specs/conteos:
- "Diferencia con signo, palabra y color": con_signo, resultado y clase_diferencia (el menos es
  U+2212, y un pendiente, None, no muestra ninguna de las 3 cosas).
- "Período y cierre en palabras": periodo (del mismo mes, entre meses, entre años y de un solo
  día) y fecha_hora_larga en la hora del hogar, sin depender del idioma activo.

periodo(conteo) lee solo periodo_inicio y periodo_fin, así que los casos sin base usan un
SimpleNamespace con esos 2 atributos.

Rojo esperado: apps.conteos.templatetags no existe, así que falla la importación del módulo
(ModuleNotFoundError) y ningún test llega a correr.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.template import Context, Template
from django.utils import translation

from apps.conteos.models import ConteoFisico
from apps.conteos.templatetags.conteos_extras import (
    clase_diferencia,
    con_signo,
    fecha_hora_larga,
    periodo,
    resultado,
)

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
