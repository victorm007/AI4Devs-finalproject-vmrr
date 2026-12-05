"""Filtros de plantilla del reporte mensual (TK-09). Solo dan formato."""

from django import template

from apps.conteos.templatetags.conteos_extras import MESES

register = template.Library()


@register.filter
def mes_y_anio(fecha) -> str:
    """ "septiembre de 2026", sin depender del idioma activo."""
    return f"{MESES[fecha.month - 1]} de {fecha.year}"


@register.filter
def con_estado(entidad) -> str:
    """El nombre y, si el Residente ya no está, su estado: "María ... (egresado)". Sin Entidad,
    "Todas las entidades"."""
    if entidad is None:
        return "Todas las entidades"
    if entidad.activa:
        return str(entidad)
    return f"{entidad} ({entidad.residente.get_estado_display().lower()})"


@register.filter
def por_descripcion(bajas_por_motivo, motivos) -> list[tuple]:
    """Los motivos de un renglón con su descripción: {"MERMA": 2} -> [("Merma", 2)]."""
    return [(motivos[clave], total) for clave, total in bajas_por_motivo.items()]
