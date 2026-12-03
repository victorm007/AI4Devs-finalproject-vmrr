"""Filtros del reporte mensual, por GET (TK-09, HU-04).

Validan solo el formato. Que el mes ya haya comenzado lo decide el selector (MesNoComienza).
"""

from datetime import date

from django import forms
from django.utils import timezone

from apps.conteos.templatetags.conteos_extras import MESES
from apps.entidades.models import Entidad
from apps.inventario.forms import EntidadChoiceField, entidades_ordenadas

# Los de GET /api/v1/reportes/mensual (openapi.yaml)
ANIO_MINIMO, ANIO_MAXIMO = 2020, 2100
MENSAJE_ANIO = f"Escribe un año de {ANIO_MINIMO} a {ANIO_MAXIMO}."
MENSAJE_MES = "Elige un mes de la lista."
MENSAJE_ENTIDAD = "Esa entidad no existe."


def mes_anterior(hoy: date | None = None) -> tuple[int, int]:
    """(año, mes) del mes anterior al de hoy: el del corte, con el que abre la pantalla.

    Ejemplo: mes_anterior(date(2027, 1, 15)) -> (2026, 12). Sin hoy, la fecha actual en la hora
    del hogar, como reporte_mensual.
    """
    if hoy is None:
        hoy = timezone.localdate(timezone=timezone.get_default_timezone())
    return (hoy.year - 1, 12) if hoy.month == 1 else (hoy.year, hoy.month - 1)


class FiltroReporteForm(forms.Form):
    mes = forms.TypedChoiceField(
        label="Mes",
        coerce=int,
        choices=[(numero, nombre.capitalize()) for numero, nombre in enumerate(MESES, start=1)],
        widget=forms.Select(attrs={"class": "form-select"}),
        error_messages={"required": MENSAJE_MES, "invalid_choice": MENSAJE_MES},
    )
    anio = forms.IntegerField(
        label="Año",
        min_value=ANIO_MINIMO,
        max_value=ANIO_MAXIMO,
        widget=forms.NumberInput(attrs={"class": "form-control", "inputmode": "numeric"}),
        error_messages={
            clave: MENSAJE_ANIO for clave in ("required", "invalid", "min_value", "max_value")
        },
    )
    entidad = EntidadChoiceField(
        label="Residente u Hogar",
        queryset=Entidad.objects.none(),
        required=False,
        empty_label="Todas las entidades",
        widget=forms.Select(attrs={"class": "form-select"}),
        error_messages={"invalid_choice": MENSAJE_ENTIDAD},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # También los egresados y fallecidos: pudieron tener Movimientos en el mes (HU-04)
        self.fields["entidad"].queryset = entidades_ordenadas()
