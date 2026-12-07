"""Filtros de plantilla del reporte mensual (TK-09).

Rojo esperado: ModuleNotFoundError (No module named 'apps.reportes.templatetags').
"""

from datetime import date
from decimal import Decimal

import pytest
from django.utils import translation

from apps.entidades.models import Entidad, Residente
from apps.reportes.templatetags.reportes_extras import con_estado, mes_y_anio, por_descripcion

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("fecha", "texto"),
    [
        (date(2026, 1, 1), "enero de 2026"),
        (date(2026, 9, 1), "septiembre de 2026"),
        (date(2027, 12, 31), "diciembre de 2027"),
    ],
)
def test_mes_y_anio(fecha, texto):
    with translation.override("en"):  # no depende del idioma activo
        assert mes_y_anio(fecha) == texto


def test_con_estado(demo):
    assert con_estado(None) == "Todas las entidades"
    assert con_estado(demo.hogar) == demo.hogar.nombre
    assert con_estado(demo.maria) == "María Guadalupe Hernández López"
    for estado, texto in (("EGRESADO", "egresado"), ("FALLECIDO", "fallecido")):
        Residente.objects.filter(pk=101).update(estado=estado, fecha_baja=date(2026, 11, 1))
        maria = Entidad.objects.get(pk=101)
        assert con_estado(maria) == f"María Guadalupe Hernández López ({texto})"


def test_por_descripcion():
    motivos = {"MERMA": "Merma", "CONSUMO": "Consumo / administración"}
    bajas = {"CONSUMO": Decimal("2"), "MERMA": Decimal("1.5")}
    assert por_descripcion(bajas, motivos) == [
        ("Consumo / administración", Decimal("2")),
        ("Merma", Decimal("1.5")),
    ]
    assert por_descripcion({}, motivos) == []
