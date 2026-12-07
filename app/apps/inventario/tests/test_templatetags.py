"""Filtro dosis: el saldo en dosis sin ceros sobrantes (TK-03, descripción técnica 5).

Capa de servicio, sin base de datos: el filtro solo da formato a un Decimal.

Rojo esperado: apps.inventario.templatetags no existe, así que falla la importación del módulo
(ModuleNotFoundError) y ningún test llega a correr.
"""

from decimal import Decimal

import pytest
from django.template import Context, Template

from apps.inventario.templatetags.inventario_extras import dosis

CASOS = [
    (Decimal("10.00"), "10"),
    (Decimal("0.50"), "0.5"),
    (Decimal("62.25"), "62.25"),
    (Decimal("0"), "0"),
    # 100.00 sin ceros no es "1E+2": Decimal.normalize() solo no basta
    (Decimal("100.00"), "100"),
    (None, ""),
]


@pytest.mark.parametrize(("valor", "texto"), CASOS)
def test_dosis_sin_ceros_sobrantes(valor, texto):
    # Scenario: Saldo en dosis sin ceros sobrantes (TK-03, descripción técnica 5)
    assert dosis(valor) == texto


@pytest.mark.parametrize(("valor", "texto"), CASOS)
def test_dosis_se_usa_desde_la_plantilla(valor, texto):
    # Scenario: Saldo en dosis sin ceros sobrantes (TK-03, descripción técnica 5): el filtro
    # está registrado en la biblioteca inventario_extras
    plantilla = Template("{% load inventario_extras %}[{{ valor|dosis }}]")
    assert plantilla.render(Context({"valor": valor})) == f"[{texto}]"
