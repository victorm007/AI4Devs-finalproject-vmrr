"""Expresiones SQL y normalización de texto compartidas (readme, sección 3.3)."""

import unicodedata

from django.db import models
from django.db.models import Func
from django.db.models.functions import Length, Lower, Trim
from django.db.models.lookups import GreaterThan


def sin_acentos(campo) -> Func:
    """f_unaccent(lower(campo)): la misma expresión de los índices trigram (sección 3.3).

    Si la consulta no usa exactamente esta expresión, PostgreSQL no usa el índice.
    Ejemplo: Medicamento.objects.annotate(n=sin_acentos("nombre_comercial"))
                                .filter(n__contains="losartan")
    """
    return Func(Lower(campo), function="f_unaccent", output_field=models.CharField())


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, igual que f_unaccent(lower(...)) en PostgreSQL.

    Ejemplo: normalizar("Losartán") -> "losartan". El término queda como un literal constante
    en el LIKE, que el planificador empareja con los índices trigram (TK-03, design, decisión 2).
    Vive aquí desde TK-10, junto a sin_acentos(): es su par en Python.
    """
    descompuesto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def no_vacio(campo: str) -> GreaterThan:
    """Equivale a btrim(campo) <> '': el texto no puede ser solo espacios (sección 3.3)."""
    return GreaterThan(Length(Trim(campo)), 0)
