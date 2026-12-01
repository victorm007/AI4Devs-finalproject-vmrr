"""Formularios del conteo físico (TK-07).

Por ahora, solo el filtro de la lista (parte 1, que no escribe en los conteos). La parte 2
agrega los de escritura (iniciar, capturar, agregar y cerrar), que validan solo el formato: las
reglas las aplica conteos/services.py (ADR-0011). Los nombres de los campos son los argumentos
del selector o del servicio que los recibe.
"""

from django import forms

from apps.entidades.models import Entidad
from apps.inventario.forms import EntidadChoiceField, entidades_ordenadas

from .models import ConteoFisico


class FiltroConteosForm(forms.Form):
    """Filtros de la lista, por GET. Los nombres son los argumentos de listar_conteos."""

    entidad = EntidadChoiceField(
        label="Residente u Hogar",
        required=False,
        empty_label="Todos",
        queryset=Entidad.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    estado = forms.ChoiceField(
        label="Estado",
        required=False,
        choices=[("", "Todos"), *ConteoFisico.Estado.choices],
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["entidad"].queryset = entidades_ordenadas()
