"""Filtros del reporte mensual (TK-09): el mes por omisión y los errores de cada campo.

Rojo esperado: ModuleNotFoundError (No module named 'apps.reportes.forms') al recolectar.
"""

from datetime import UTC, date, datetime

import pytest
from django.utils import timezone

from apps.reportes.forms import FiltroReporteForm, mes_anterior

pytestmark = pytest.mark.django_db

ANIO = "Escribe un año de 2020 a 2100."
MES = "Elige un mes de la lista."
ENTIDAD = "Esa entidad no existe."


@pytest.mark.parametrize(
    ("hoy", "esperado"),
    [
        (date(2026, 12, 3), (2026, 11)),
        (date(2027, 1, 1), (2026, 12)),  # cambia de año
        (date(2027, 1, 31), (2026, 12)),
        (date(2026, 3, 31), (2026, 2)),  # febrero no tiene día 31
        (date(2026, 2, 1), (2026, 1)),
    ],
)
def test_el_mes_anterior(hoy, esperado):
    assert mes_anterior(hoy) == esperado


@pytest.mark.parametrize(
    ("ahora", "esperado"),
    [
        # 05:59 UTC del 1 de enero son las 23:59 del 31 de diciembre en el hogar
        (datetime(2027, 1, 1, 5, 59, tzinfo=UTC), (2026, 11)),
        (datetime(2027, 1, 1, 6, 0, tzinfo=UTC), (2026, 12)),
    ],
)
def test_el_mes_anterior_se_mide_en_la_hora_del_hogar(monkeypatch, ahora, esperado):
    monkeypatch.setattr(timezone, "now", lambda: ahora)
    with timezone.override("UTC"):  # la zona activa no cambia el resultado
        assert mes_anterior() == esperado


def test_un_filtro_valido(datos_demo):
    form = FiltroReporteForm({"mes": "9", "anio": "2026", "entidad": "101"})
    assert form.is_valid(), form.errors
    assert (form.cleaned_data["mes"], form.cleaned_data["anio"]) == (9, 2026)
    assert form.cleaned_data["entidad"].pk == 101


def test_sin_entidad_son_todas(datos_demo):
    form = FiltroReporteForm({"mes": "9", "anio": "2026", "entidad": ""})
    assert form.is_valid(), form.errors
    assert form.cleaned_data["entidad"] is None


def test_los_limites_del_anio(datos_demo):
    for anio in ("2020", "2100"):
        assert FiltroReporteForm({"mes": "1", "anio": anio}).is_valid()


@pytest.mark.parametrize(
    ("campo", "valor", "mensaje"),
    [
        ("mes", "", MES),
        ("mes", "0", MES),
        ("mes", "13", MES),
        ("mes", "abc", MES),
        ("anio", "", ANIO),
        ("anio", "2019", ANIO),
        ("anio", "2101", ANIO),
        ("anio", "abc", ANIO),
        ("anio", "2026.5", ANIO),
        ("entidad", "999", ENTIDAD),
        ("entidad", "abc", ENTIDAD),
        ("entidad", "99999999999999999999", ENTIDAD),  # no cabe en un bigint
    ],
)
def test_un_valor_invalido_da_su_mensaje(datos_demo, campo, valor, mensaje):
    form = FiltroReporteForm({"mes": "9", "anio": "2026"} | {campo: valor})
    assert form.errors == {campo: [mensaje]}


def test_las_opciones_de_la_entidad(datos_demo):
    from apps.entidades.models import Residente

    Residente.objects.filter(pk=102).update(estado="EGRESADO", fecha_baja=date(2026, 11, 1))
    opciones = [texto for _, texto in FiltroReporteForm().fields["entidad"].choices]
    assert opciones[0] == "Todas las entidades"
    assert any(texto.endswith("(egresado)") for texto in opciones), opciones
    # El Hogar primero y después los Residentes: con el mock, 4 Entidades
    assert len(opciones) == 5
