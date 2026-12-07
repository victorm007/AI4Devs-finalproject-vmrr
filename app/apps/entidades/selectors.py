"""Lecturas de las Entidades que usan varias pantallas (solo leen)."""

from .models import Entidad


def hogar() -> Entidad:
    """El Hogar: existe siempre y es uno solo (lo crea una migración, HB-06)."""
    return Entidad.objects.get(tipo=Entidad.Tipo.HOGAR)
