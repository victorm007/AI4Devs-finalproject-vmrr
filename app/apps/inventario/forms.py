"""Formularios del inventario (TK-03): los filtros de la consulta de Existencias, por GET."""

from django import forms

from apps.catalogo.models import Medicamento, PrincipioActivo
from apps.entidades.models import Entidad
from apps.expresiones import sin_acentos

MENSAJE_CORTO = "Escribe al menos 3 caracteres."


class EntidadChoiceField(forms.ModelChoiceField):
    """Lista de entidades: los residentes egresados o fallecidos aparecen marcados."""

    def label_from_instance(self, entidad) -> str:
        # Siguen en la lista porque pueden tener sobrantes: "María ... (egresado)"
        if entidad.activa:
            return str(entidad)
        return f"{entidad} ({entidad.residente.get_estado_display().lower()})"


class FiltroExistenciasForm(forms.Form):
    """Filtros de la pantalla de Existencias (HU-02).

    Los nombres de los campos son los argumentos de buscar_existencias (selectors.py): la
    vista y la API (TK-05) llaman a buscar_existencias(**form.cleaned_data). Ninguno es
    obligatorio: sin filtros, la consulta trae todo lo que tiene saldo.
    """

    q = forms.CharField(
        label="Buscar",
        required=False,
        min_length=3,  # trigram necesita al menos 3 caracteres (ADR-0017)
        max_length=100,
        strip=True,
        error_messages={"min_length": MENSAJE_CORTO},
        # Django agrega minlength y maxlength al <input>. El formulario de la pantalla lleva
        # novalidate: HTMX 2 lo valida en el navegador antes de pedir (checkValidity) y no
        # enviaría "lo", así que el aviso del servidor nunca llegaría
        widget=forms.TextInput(
            attrs={
                "type": "search",
                "class": "form-control",
                "autocomplete": "off",
                "placeholder": "Nombre o principio activo",
            }
        ),
    )
    entidad = EntidadChoiceField(
        label="Residente u Hogar",
        required=False,
        empty_label="Todos",
        queryset=Entidad.objects.none(),  # se arma en __init__, en cada formulario
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    principio_activo = forms.ModelChoiceField(
        label="Principio activo",
        required=False,
        empty_label="Todos",
        queryset=PrincipioActivo.objects.order_by(sin_acentos("nombre"), "id"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    incluir_sin_saldo = forms.BooleanField(
        label="Incluir sin saldo",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    # Llega del enlace del nombre de cada renglón, no de una lista. Con su presentación, que
    # muestra la línea "Medicamento: ..." de los resultados sin otra consulta (revisión de
    # TK-03, m3)
    medicamento = forms.ModelChoiceField(
        required=False,
        queryset=Medicamento.objects.select_related("presentacion"),
        widget=forms.HiddenInput,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # El Hogar primero ("HOGAR" < "RESIDENTE") y después los residentes por apellido y
        # nombre, sin acentos (design, decisión 3), con el mismo desempate por segundo apellido
        # y segundo nombre que buscar_existencias (revisión de TK-03, M1); select_related evita
        # una consulta por opción en __str__ y activa
        self.fields["entidad"].queryset = Entidad.objects.select_related("residente").order_by(
            "tipo",
            sin_acentos("residente__primer_apellido"),
            sin_acentos("residente__primer_nombre"),
            sin_acentos("residente__segundo_apellido"),
            sin_acentos("residente__segundo_nombre"),
            "id",
        )
