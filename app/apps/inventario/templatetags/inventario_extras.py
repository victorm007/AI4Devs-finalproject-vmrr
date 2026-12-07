"""Filtros de plantilla del inventario (TK-03)."""

from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def dosis(valor) -> str:
    """El saldo en dosis sin ceros sobrantes: 10.00 -> "10", 0.50 -> "0.5", 62.25 -> "62.25".

    normalize() solo daría "1E+2" para 100.00: el formato "f" lo escribe sin exponente.
    floatformat no sirve: 0.50|floatformat:"-2" muestra "0.50". None da "".
    """
    if valor is None:
        return ""
    return f"{Decimal(str(valor)).normalize():f}"
