"""Filtros de plantilla del conteo físico (TK-07; los reutiliza TK-11, punto 19).

Solo dan formato. Las palabras "Faltante", "Sobrante" y "Cuadra" las reutiliza el conteo
impreso de TK-11: en blanco y negro el color no se ve.
"""

from django import template
from django.utils import timezone

from apps.inventario.templatetags.inventario_extras import dosis

register = template.Library()

MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _dia_y_mes(fecha) -> str:
    return f"{fecha.day} de {MESES[fecha.month - 1]}"


@register.filter
def periodo(conteo) -> str:
    """El período del conteo en palabras, sin depender del idioma activo.

    Ejemplos: "del 1 al 15 de octubre de 2026", "del 25 de septiembre al 5 de octubre de 2026",
    "del 15 de diciembre de 2026 al 15 de enero de 2027" y, de un solo día, "el 5 de octubre de
    2026".
    """
    inicio, fin = conteo.periodo_inicio, conteo.periodo_fin
    if inicio == fin:
        return f"el {_dia_y_mes(fin)} de {fin.year}"
    if (inicio.year, inicio.month) == (fin.year, fin.month):
        return f"del {inicio.day} al {_dia_y_mes(fin)} de {fin.year}"
    if inicio.year == fin.year:
        return f"del {_dia_y_mes(inicio)} al {_dia_y_mes(fin)} de {fin.year}"
    return f"del {_dia_y_mes(inicio)} de {inicio.year} al {_dia_y_mes(fin)} de {fin.year}"


@register.filter
def fecha_hora_larga(valor) -> str:
    """ "30 de septiembre de 2026 a las 21:30", en la hora del hogar. None da ""."""
    if valor is None:
        return ""
    local = timezone.localtime(valor)
    return f"{_dia_y_mes(local)} de {local.year} a las {local:%H:%M}"


@register.filter
def con_signo(diferencia) -> str:
    """ "+2", "−1" (signo menos U+2212, como el historial) o "0". None da ""."""
    if diferencia is None:
        return ""
    if diferencia > 0:
        return f"+{dosis(diferencia)}"
    if diferencia < 0:
        return f"−{dosis(-diferencia)}"
    return "0"


@register.filter
def resultado(diferencia) -> str:
    """La diferencia en palabras: "Faltante", "Sobrante" o "Cuadra". None da ""."""
    if diferencia is None:
        return ""
    if diferencia < 0:
        return "Faltante"
    return "Sobrante" if diferencia > 0 else "Cuadra"


@register.filter
def clase_diferencia(diferencia) -> str:
    """Clase de Bootstrap del resaltado: faltante en rojo, sobrante en amarillo, cuadra en verde."""
    if diferencia is None:
        return ""
    if diferencia < 0:
        return "text-bg-danger"
    return "text-bg-warning" if diferencia > 0 else "text-bg-success"
