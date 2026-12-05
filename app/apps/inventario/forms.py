"""Formularios del inventario.

- TK-03: los filtros de la consulta de Existencias, por GET.
- TK-04: Entrada, Transferencia, Baja y Corrección, y los filtros del historial.

Validan solo el formato (obligatoriedad, opciones válidas y CantidadField). Las reglas de
negocio (saldo suficiente, destino activo, origen distinto del destino) las aplica services.py
(ADR-0011, ADR-0005): la vista solo traduce sus excepciones a un mensaje en el campo.

Filtrar las listas (el destino solo con entidades activas, la Baja sin el motivo CORRECCION) es
ayuda de interfaz, no la regla: el servicio la vuelve a validar, y si el estado cambió entre el
formulario y el registro, su excepción llega al campo (revisión adversarial de TK-04, M4).
"""

import re
from decimal import Decimal

from django import forms
from django.db.models import Q
from django.forms.forms import NON_FIELD_ERRORS

from apps.catalogo.models import Medicamento, PrincipioActivo
from apps.entidades.models import Entidad
from apps.expresiones import sin_acentos
from apps.inventario.models import MotivoBaja, Movimiento
from apps.inventario.services import CLAVE_CORRECCION, LARGO_ENTREGADO_POR

MENSAJE_CORTO = "Escribe al menos 3 caracteres."
MENSAJE_CANTIDAD = "La cantidad debe ser mayor a 0 y tener máximo 2 decimales."
# Solo dígitos ASCII: \d también aceptaría dígitos de otros alfabetos (pendiente de TK-02). Con
# 8 enteros y 2 decimales cabe en numeric(10,2)
FORMATO_CANTIDAD = re.compile(r"[0-9]{1,8}(\.[0-9]{1,2})?")
# El maxLength del esquema Nota de docs/api/openapi.yaml: la pantalla no acepta una nota que la
# API V2 rechazaría (ajustes de la revisión manual de TK-04, decisión 1)
LARGO_NOTA = 1000


def entidades_ordenadas():
    """El Hogar primero y después los residentes por apellidos y nombres, sin acentos.

    "HOGAR" < "RESIDENTE" pone primero al Hogar; los segundos apellido y nombre y el id
    desempatan a los homónimos, como buscar_existencias (revisión de TK-03, M1). select_related
    evita una consulta por opción en __str__ y activa.
    """
    return Entidad.objects.select_related("residente").order_by(
        "tipo",
        sin_acentos("residente__primer_apellido"),
        sin_acentos("residente__primer_nombre"),
        sin_acentos("residente__segundo_apellido"),
        sin_acentos("residente__segundo_nombre"),
        "id",
    )


def entidades_activas():
    """Las que pueden recibir medicamento: el Hogar y los residentes activos (HU-01).

    Es ayuda de interfaz: services.py vuelve a validar que el destino esté activo
    (EntidadInactiva).
    """
    return entidades_ordenadas().filter(Q(tipo=Entidad.Tipo.HOGAR) | Q(residente__estado="ACTIVO"))


def medicamentos_ordenados():
    """Por nombre comercial sin acentos; con su presentación, que muestra cada opción."""
    return Medicamento.objects.select_related("presentacion").order_by(
        sin_acentos("nombre_comercial"), "concentracion", "id"
    )


class EntidadChoiceField(forms.ModelChoiceField):
    """Lista de entidades: los residentes egresados o fallecidos aparecen marcados."""

    def label_from_instance(self, entidad) -> str:
        # Siguen en la lista porque pueden tener sobrantes: "María ... (egresado)"
        if entidad.activa:
            return str(entidad)
        return f"{entidad} ({entidad.residente.get_estado_display().lower()})"


class MedicamentoChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, medicamento) -> str:
        texto = f"{medicamento} · {medicamento.presentacion}"  # "Losartán 50 mg · tableta"
        return texto if medicamento.activo else f"{texto} (dado de baja)"


class MotivoChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, motivo) -> str:
        return motivo.descripcion


class CantidadField(forms.CharField):
    """Cantidad en dosis: dígitos ASCII y, si acaso, un punto con 1 o 2 decimales.

    Ejemplo: "0.5" -> Decimal("0.5"). Rechaza "1_0", "١٠", "-3", "0", "1.234" y "abc", que
    Decimal (y el DecimalField de Django) aceptan o convierten sin avisar. El largo máximo va en
    el widget (maxlength) y no en max_length: su validador correría sobre el Decimal.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("label", "Cantidad (dosis)")
        kwargs.setdefault(
            "widget",
            forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off", "maxlength": 11}),
        )
        super().__init__(**kwargs)

    def to_python(self, value):
        texto = super().to_python(value)  # CharField recorta los espacios
        if texto in self.empty_values:
            return None
        if not FORMATO_CANTIDAD.fullmatch(texto) or Decimal(texto) <= 0:
            raise forms.ValidationError(MENSAJE_CANTIDAD, code="cantidad")
        return Decimal(texto)


class FormularioBootstrap(forms.Form):
    """Clases de Bootstrap en cada control, y los atributos de los campos con error.

    Cada campo con error lleva aria-invalid, is-invalid y aria-describedby="error-<campo>" (el
    contenedor de su texto en la plantilla, con role="alert"); el primero, en el orden de los
    campos, lleva además autofocus, que HTMX 2 aplica al contenido nuevo sin JavaScript propio
    (ADR-0002; revisión adversarial de TK-04, M7).
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            clase = "form-select" if isinstance(campo.widget, forms.Select) else "form-control"
            campo.widget.attrs.setdefault("class", clase)

    def add_error(self, field, error):
        # Lo llama la validación de Django y también la vista con el error del servicio: así el
        # campo queda marcado en los 2 casos (design, decisión 4)
        super().add_error(field, error)
        primero = True
        for nombre, campo in self.fields.items():  # en el orden de los campos
            attrs = campo.widget.attrs
            if nombre not in self.errors:
                attrs.pop("autofocus", None)
                continue
            attrs["aria-invalid"] = "true"
            attrs["aria-describedby"] = f"error-{nombre}"
            if "is-invalid" not in attrs["class"].split():
                attrs["class"] += " is-invalid"
            if primero:
                attrs["autofocus"] = True
                primero = False
            else:
                attrs.pop("autofocus", None)

    @property
    def solo_errores_generales(self) -> bool:
        """Hay errores y ninguno es de un campo: el aviso general recibe el foco (TK-07).

        Ejemplo: "Existencia insuficiente: hay 0 dosis disponibles." al corregir una entrada ya
        consumida no tiene campo; sin esto, el foco quedaba en <body> y el lector de pantalla
        podía no anunciarlo (revisión acotada de e9fe4eb, m2). Con un error de campo, el foco va
        a ese campo (add_error) y el aviso general no lo pide.
        """
        return bool(self.errors) and set(self.errors) == {NON_FIELD_ERRORS}


class NotaField(forms.CharField):
    """Nota de un Movimiento: cada salto de línea cuenta como 1 carácter.

    El navegador envía los saltos de un <textarea> como "\\r\\n", pero su maxlength los cuenta
    como 1. Se cambian "\\r\\n" y "\\r" suelto por "\\n" antes de validar el largo, así una nota
    que el navegador deja escribir no se rechaza, y se guarda con "\\n" (revisión adversarial de
    TK-04, M3). Los espacios y saltos de los extremos se recortan, como en cualquier CharField.
    """

    def to_python(self, value):
        texto = super().to_python(value)  # CharField recorta los extremos
        return texto.replace("\r\n", "\n").replace("\r", "\n")


def campo_nota(etiqueta: str = "Nota") -> NotaField:
    # Con max_length, Django agrega maxlength al <textarea> y rechaza una nota más larga en "nota"
    return NotaField(
        label=etiqueta,
        required=False,
        max_length=LARGO_NOTA,
        widget=forms.Textarea(attrs={"rows": 2}),
    )


class EntradaForm(FormularioBootstrap):
    """Entrada (HU-01). Los campos son los argumentos de services.registrar_entrada."""

    destino = EntidadChoiceField(label="Para (residente u Hogar)", queryset=Entidad.objects.none())
    medicamento = MedicamentoChoiceField(label="Medicamento", queryset=Medicamento.objects.none())
    cantidad = CantidadField()
    # Sin opción elegida de antemano: la vacía primero, y sigue siendo obligatorio (revisión
    # adversarial de TK-04, M1)
    origen_entrada = forms.ChoiceField(
        label="Quién lo entregó",
        choices=[("", "---------"), *Movimiento.OrigenEntrada.choices],
    )
    entregado_por = forms.CharField(
        label="Nombre de quien lo entregó", max_length=LARGO_ENTREGADO_POR
    )
    nota = campo_nota()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Un residente egresado o fallecido no recibe medicamento (HU-01): si llega igual en el
        # POST, Django responde "Escoja una opción válida". Es ayuda de interfaz: si egresa
        # después de validar el formulario, el servicio lo rechaza (EntidadInactiva)
        self.fields["destino"].queryset = entidades_activas()
        self.fields["medicamento"].queryset = medicamentos_ordenados().filter(activo=True)


class TransferenciaForm(FormularioBootstrap):
    """Transferencia (HU-01). Los campos son los argumentos de services.transferir.

    Que origen y destino sean distintos es una regla de negocio: la aplica el servicio
    (MismaEntidad) y la vista pone su mensaje en "Para".
    """

    origen = EntidadChoiceField(label="De", queryset=Entidad.objects.none())
    destino = EntidadChoiceField(label="Para", queryset=Entidad.objects.none())
    medicamento = MedicamentoChoiceField(label="Medicamento", queryset=Medicamento.objects.none())
    cantidad = CantidadField()
    nota = campo_nota()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # El origen puede ser un residente egresado, que cede sus sobrantes (HU-01)
        self.fields["origen"].queryset = entidades_ordenadas()
        self.fields["destino"].queryset = entidades_activas()
        self.fields["medicamento"].queryset = medicamentos_ordenados().filter(activo=True)


class BajaForm(FormularioBootstrap):
    """Baja (HU-01). Los campos son los argumentos de services.dar_de_baja, salvo motivo_baja
    (el campo de DatoInvalido), que la vista pasa como motivo."""

    origen = EntidadChoiceField(label="De (residente u Hogar)", queryset=Entidad.objects.none())
    medicamento = MedicamentoChoiceField(label="Medicamento", queryset=Medicamento.objects.none())
    cantidad = CantidadField()
    motivo_baja = MotivoChoiceField(label="Motivo", queryset=MotivoBaja.objects.none())
    nota = campo_nota()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["origen"].queryset = entidades_ordenadas()
        # También un medicamento dado de baja del catálogo: sus sobrantes se pueden retirar
        self.fields["medicamento"].queryset = medicamentos_ordenados()
        # CORRECCION es solo de las correcciones: quitarlo de la lista es ayuda de interfaz, y el
        # servicio lo vuelve a rechazar (MotivoReservado, TK-02)
        self.fields["motivo_baja"].queryset = (
            MotivoBaja.objects.filter(activo=True)
            .exclude(clave=CLAVE_CORRECCION)
            .order_by("descripcion")
        )


class CorreccionForm(FormularioBootstrap):
    """Confirmación de la corrección: solo la nota, opcional (services.corregir pone una)."""

    nota = campo_nota("Nota (opcional)")


class FiltroHistorialForm(forms.Form):
    """Filtros del historial, por GET. Sin entidad, la pantalla pide elegir una.

    Los nombres de los campos son los argumentos de historial_movimientos (selectors.py).
    """

    entidad = EntidadChoiceField(
        label="Residente u Hogar",
        required=False,
        empty_label="Elige…",
        queryset=Entidad.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    medicamento = MedicamentoChoiceField(
        label="Medicamento",
        required=False,
        empty_label="Todos",
        queryset=Medicamento.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["entidad"].queryset = entidades_ordenadas()
        self.fields["medicamento"].queryset = medicamentos_ordenados()


class FiltroExistenciasForm(forms.Form):
    """Filtros de la pantalla de Existencias (HU-02).

    Los nombres de los campos son los argumentos de buscar_existencias (selectors.py): la
    vista llama a buscar_existencias(**form.cleaned_data); la API (TK-05) usa los mismos
    nombres desde ConsultaExistencias, con ids. Ninguno es obligatorio: sin filtros, la
    consulta trae todo lo que tiene saldo.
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
        # El Hogar primero y después los residentes por apellido y nombre, sin acentos (design
        # de TK-03, decisión 3); la misma lista que los formularios de Movimientos (TK-04)
        self.fields["entidad"].queryset = entidades_ordenadas()
