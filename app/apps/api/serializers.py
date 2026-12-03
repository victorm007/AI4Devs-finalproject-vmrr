"""Consultas y respuestas de la API (readme, sección 4.5; esquemas de openapi.yaml)."""

from rest_framework import serializers

from apps.catalogo.models import Medicamento
from apps.expresiones import normalizar

from .paginacion import ConsultaPaginada

ID_MAXIMO = 2**63 - 1  # bigint de PostgreSQL: un id mayor daría un DataError (un 500)
MENSAJE_ID = f"Debe ser un número entero de 1 a {ID_MAXIMO}."
LARGO_MINIMO_Q = 3  # trigram (ADR-0017)
MENSAJE_Q_CORTA = "La búsqueda requiere al menos 3 caracteres."  # sección 4.4
MENSAJE_Q_LARGA = "La búsqueda admite hasta 100 caracteres."
ORDENES = ["nombre_comercial", "-nombre_comercial", "creado_en", "-creado_en"]
MENSAJE_ORDEN = f"Debe ser uno de: {', '.join(ORDENES)}."


def campo_id() -> serializers.IntegerField:
    """Un id opcional (Id de openapi.yaml): entero de 1 a 2^63 - 1."""
    return serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=ID_MAXIMO,
        error_messages={
            c: MENSAJE_ID for c in ("invalid", "min_value", "max_value", "max_string_length")
        },
    )


class ConsultaConTexto(ConsultaPaginada):
    """q, la búsqueda por texto (Busqueda de openapi.yaml): la comparten GET /existencias (TK-05)
    y GET /medicamentos (TK-10)."""

    q = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        error_messages={"max_length": MENSAJE_Q_LARGA},
    )

    def validate_q(self, valor: str) -> str | None:
        """Al menos 3 caracteres después de quitar mayúsculas y acentos, como los compara el
        selector (pendiente de TK-03: 3 marcas diacríticas sueltas quedan vacías).

        Ejemplo: "lo" y 3 acentos sueltos (U+0301) -> LONGITUD_INVALIDA; "Losartán" ->
        "Losartán".
        """
        if not valor:
            return None
        if len(normalizar(valor)) < LARGO_MINIMO_Q:
            raise serializers.ValidationError(MENSAJE_Q_CORTA, code="min_length")
        return valor


class ConsultaExistencias(ConsultaConTexto):
    """Los parámetros de GET /existencias. Cada filtro es un argumento de buscar_existencias
    (punto de integración 9) con _id cuando es un id.

    - Un parámetro vacío (?q=, ?entidad_id=) equivale a omitirlo, como en la pantalla.
    - Un id que no existe no es un error: el filtro da una lista vacía (guía, decisión 6).
    - Los parámetros desconocidos se ignoran (decisión 8).
    """

    entidad_id = campo_id()
    medicamento_id = campo_id()
    principio_activo_id = campo_id()
    incluir_sin_saldo = serializers.BooleanField(
        default=False, error_messages={"invalid": "Debe ser true o false."}
    )

    def argumentos_del_selector(self) -> dict:
        """Los argumentos por nombre de buscar_existencias; el selector acepta ids."""
        datos = self.validated_data
        return {
            "entidad": datos.get("entidad_id"),
            "medicamento": datos.get("medicamento_id"),
            "principio_activo": datos.get("principio_activo_id"),
            "q": datos.get("q"),
            "incluir_sin_saldo": datos["incluir_sin_saldo"],
        }


class ConsultaMedicamentos(ConsultaConTexto):
    """Los parámetros de GET /medicamentos: los argumentos de buscar_medicamentos, con _id cuando
    es un id. Un parámetro vacío, uno que no existe y uno desconocido, como en ConsultaExistencias.
    """

    principio_activo_id = campo_id()
    tipo = serializers.ChoiceField(
        choices=Medicamento.Tipo.values,
        required=False,
        error_messages={"invalid_choice": "Debe ser GENERICO u ORIGINAL."},
    )
    presentacion_id = campo_id()
    activo = serializers.BooleanField(
        default=True, error_messages={"invalid": "Debe ser true o false."}
    )
    orden = serializers.ChoiceField(
        choices=ORDENES,
        default="nombre_comercial",
        error_messages={"invalid_choice": MENSAJE_ORDEN},
    )

    def argumentos_del_selector(self) -> dict:
        """Los argumentos por nombre de buscar_medicamentos; el selector acepta ids."""
        datos = self.validated_data
        return {
            "q": datos.get("q"),
            "principio_activo": datos.get("principio_activo_id"),
            "tipo": datos.get("tipo"),
            "presentacion": datos.get("presentacion_id"),
            "activo": datos["activo"],
            "orden": datos["orden"],
        }


class EntidadResumenSerializer(serializers.Serializer):
    """EntidadResumen: nombre y activa vienen de Entidad (punto de integración 11), que
    necesita select_related("entidad__residente"): ya lo hace buscar_existencias."""

    id = serializers.IntegerField()
    tipo = serializers.CharField()
    nombre = serializers.CharField(source="__str__")
    activa = serializers.BooleanField()


class MedicamentoResumenSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nombre_comercial = serializers.CharField()
    presentacion = serializers.CharField(source="presentacion.nombre")
    concentracion = serializers.CharField()


class ExistenciaSerializer(serializers.Serializer):
    """Existencia de openapi.yaml. saldo sale como número JSON (COERCE_DECIMAL_TO_STRING) y
    actualizado_en, en la hora del hogar (TIME_ZONE): "2026-10-02T09:00:00-06:00"."""

    entidad = EntidadResumenSerializer()
    medicamento = MedicamentoResumenSerializer()
    saldo = serializers.DecimalField(max_digits=10, decimal_places=2)
    actualizado_en = serializers.DateTimeField()


class ReferenciaSerializer(serializers.Serializer):
    """{id, nombre}: Presentacion y PrincipioActivo de openapi.yaml."""

    id = serializers.IntegerField()
    nombre = serializers.CharField()


class MedicamentoSerializer(serializers.Serializer):
    """Medicamento de openapi.yaml. Las fechas van en la hora del hogar (TIME_ZONE)."""

    id = serializers.IntegerField()
    nombre_comercial = serializers.CharField()
    tipo = serializers.CharField()
    presentacion = ReferenciaSerializer()
    concentracion = serializers.CharField()
    principios_activos = ReferenciaSerializer(many=True)
    activo = serializers.BooleanField()
    creado_en = serializers.DateTimeField()
    actualizado_en = serializers.DateTimeField()


ANIO_MINIMO, ANIO_MAXIMO = 2020, 2100  # openapi.yaml
MENSAJE_ANIO = f"El año debe ser un número entero de {ANIO_MINIMO} a {ANIO_MAXIMO}."
MENSAJE_MES = "El mes debe ser un número entero de 1 a 12."
ERRORES_DE_ENTERO = ("invalid", "min_value", "max_value", "max_string_length")


class EnteroObligatorio(serializers.IntegerField):
    """Un entero obligatorio: vacío equivale a omitido (CAMPO_REQUERIDO), como en los filtros.

    Sin esto, DRF toma ?anio= como un texto que no es un número (TIPO_INVALIDO).
    """

    def get_value(self, dictionary):
        valor = super().get_value(dictionary)
        return serializers.empty if valor == "" else valor


class ConsultaReporteMensual(serializers.Serializer):
    """Los parámetros de GET /reportes/mensual, que no es paginada.

    anio y mes son obligatorios: omitidos o vacíos dan CAMPO_REQUERIDO. Que el mes no haya
    comenzado lo decide el selector, porque depende de la fecha de hoy.
    """

    anio = EnteroObligatorio(
        min_value=ANIO_MINIMO,
        max_value=ANIO_MAXIMO,
        error_messages={
            "required": "El año es obligatorio.",
            **dict.fromkeys(ERRORES_DE_ENTERO, MENSAJE_ANIO),
        },
    )
    mes = EnteroObligatorio(
        min_value=1,
        max_value=12,
        error_messages={
            "required": "El mes es obligatorio.",
            **dict.fromkeys(ERRORES_DE_ENTERO, MENSAJE_MES),
        },
    )
    entidad_id = campo_id()


def campo_dosis() -> serializers.DecimalField:
    """Dosis del reporte. 14 dígitos y no 10: una suma del mes puede pasar de numeric(10,2), y
    DRF fallaría (un 500) al redondearla a 10."""
    return serializers.DecimalField(max_digits=14, decimal_places=2)


class RenglonDelReporteSerializer(serializers.Serializer):
    """LineaReporte de openapi.yaml."""

    medicamento = MedicamentoResumenSerializer()
    saldo_inicial = campo_dosis()
    entradas = campo_dosis()
    transferencias_recibidas = campo_dosis()
    transferencias_enviadas = campo_dosis()
    bajas = campo_dosis()
    bajas_por_motivo = serializers.DictField(child=campo_dosis())
    saldo_final = campo_dosis()
    incluye_correcciones = serializers.BooleanField()
    correcciones_posteriores = serializers.BooleanField()


class EntidadDelReporteSerializer(serializers.Serializer):
    entidad = EntidadResumenSerializer()
    medicamentos = RenglonDelReporteSerializer(many=True)


class ReporteMensualSerializer(serializers.Serializer):
    """ReporteMensual de openapi.yaml. en_curso y las leyendas del encabezado son de la pantalla."""

    anio = serializers.IntegerField()
    mes = serializers.IntegerField()
    desde = serializers.DateField()
    hasta = serializers.DateField()
    generado_en = serializers.DateTimeField()
    entidades = EntidadDelReporteSerializer(many=True)
