"""Formularios del conteo físico (TK-07).

Validan solo el formato. Las reglas (el fin no anterior al inicio, un solo conteo en proceso
por Entidad, el conteo sigue EN_PROCESO, el Medicamento nuevo está activo) las aplica
conteos/services.py (ADR-0011, ADR-0005), y la vista pone su excepción en el campo que dice
DatoInvalido.campo (punto de integración 12). Los nombres de los campos son los argumentos del
servicio (iniciar, capturar, agregar y cerrar) o del selector (FiltroConteosForm, la lista).
"""

from decimal import Decimal

from django import forms

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario.forms import (
    FORMATO_CANTIDAD,
    EntidadChoiceField,
    FormularioBootstrap,
    MedicamentoChoiceField,
    campo_nota,
    entidades_ordenadas,
    medicamentos_ordenados,
)

from .models import ConteoFisico

MENSAJE_NEGATIVA = "La cantidad debe ser 0 o mayor."  # el mismo texto que CantidadInvalida
MENSAJE_FORMATO = "Escribe la cantidad con números y máximo 2 decimales (por ejemplo, 0.5)."
FECHA = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class CantidadContadaField(forms.CharField):
    """Dosis contadas en el anaquel: como CantidadField de TK-04, pero el 0 sí vale.

    Ejemplo: "0" -> Decimal("0"), "0.5" -> Decimal("0.5"). "-1" -> "La cantidad debe ser 0 o
    mayor." (HU-03); "1_0", "١٠", "1e2", "5 5", "1.234", "123456789" y "abc" -> MENSAJE_FORMATO,
    aunque Decimal los aceptaría (pendiente de TK-06, menor 11). El largo máximo va en el widget.
    No hereda de CantidadField a propósito: esa rechaza el 0 con su propio mensaje. Las 2
    comparten FORMATO_CANTIDAD, la misma expresión de dígitos ASCII.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("label", "Contadas (dosis)")
        kwargs.setdefault(
            "widget",
            forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off", "maxlength": 11}),
        )
        super().__init__(**kwargs)

    def to_python(self, value):
        texto = super().to_python(value)  # CharField recorta los espacios de los extremos
        if texto in self.empty_values:
            return None
        if texto.startswith("-") and FORMATO_CANTIDAD.fullmatch(texto[1:]):
            raise forms.ValidationError(MENSAJE_NEGATIVA, code="negativa")
        if not FORMATO_CANTIDAD.fullmatch(texto):
            raise forms.ValidationError(MENSAJE_FORMATO, code="formato")
        return Decimal(texto)


class IniciarConteoForm(FormularioBootstrap):
    """Iniciar un conteo (HU-03). Los campos son los argumentos de services.iniciar_conteo."""

    entidad = EntidadChoiceField(label="Residente u Hogar", queryset=Entidad.objects.none())
    periodo_inicio = forms.DateField(label="Desde", widget=FECHA, input_formats=["%Y-%m-%d"])
    periodo_fin = forms.DateField(label="Hasta", widget=FECHA, input_formats=["%Y-%m-%d"])
    nota = campo_nota()  # hasta LARGO_NOTA; CharField rechaza "\x00" (pendiente de TK-06, nit 4)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # También los egresados y fallecidos, marcados: se cuentan sus sobrantes (HU-03)
        self.fields["entidad"].queryset = entidades_ordenadas()


class CapturaForm(FormularioBootstrap):
    """Un renglón del conteo: el Medicamento va oculto. Los campos son los argumentos de
    services.capturar_renglon.

    La página tiene un formulario por renglón: cada uno recibe auto_id=id_del_renglon(pk), así
    los id de sus campos y de su contenedor de error no se repiten.
    """

    medicamento = forms.ModelChoiceField(
        queryset=Medicamento.objects.select_related("presentacion"), widget=forms.HiddenInput
    )
    cantidad_fisica = CantidadContadaField()

    @staticmethod
    def id_del_renglon(medicamento_id) -> str:
        """El auto_id del formulario de un renglón: "renglon-5-%s" da "renglon-5-cantidad_fisica"."""
        return f"renglon-{medicamento_id}-%s"

    def add_error(self, field, error):
        super().add_error(field, error)
        # FormularioBootstrap apunta a "error-<campo>", que se repetiría en cada renglón
        for nombre in self.errors:
            if nombre in self.fields:
                self.fields[nombre].widget.attrs["aria-describedby"] = (
                    f"error-{self[nombre].auto_id}"
                )


def medicamentos_para_agregar(conteo: ConteoFisico):
    """Los activos que no están en el conteo: sin renglón y sin saldo de la Entidad (esos ya
    son renglones pendientes). Es ayuda de interfaz: el servicio rechaza un Medicamento dado de
    baja sin existencia (DatoInvalido en "medicamento")."""
    return (
        medicamentos_ordenados()
        .filter(activo=True)
        .exclude(detalles_conteo__conteo=conteo)
        .exclude(existencias__entidad_id=conteo.entidad_id)
    )


class AgregarMedicamentoForm(FormularioBootstrap):
    """Un Medicamento que está en el anaquel sin estar registrado (HU-03): registrado 0."""

    medicamento = MedicamentoChoiceField(
        label="Medicamento que no está en la lista", queryset=Medicamento.objects.none()
    )
    cantidad_fisica = CantidadContadaField()

    def __init__(self, *args, conteo: ConteoFisico, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["medicamento"].queryset = medicamentos_para_agregar(conteo)


class CierreForm(FormularioBootstrap):
    """Confirmación del cierre: sin campos (solo el token CSRF y los errores generales)."""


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
