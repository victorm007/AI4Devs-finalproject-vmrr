"""Consultas y respuestas de la API (readme, sección 4.5; esquemas de openapi.yaml)."""

from rest_framework import serializers

from apps.inventario.selectors import normalizar

from .paginacion import ConsultaPaginada

ID_MAXIMO = 2**63 - 1  # bigint de PostgreSQL: un id mayor daría un DataError (un 500)
MENSAJE_ID = f"Debe ser un número entero de 1 a {ID_MAXIMO}."
LARGO_MINIMO_Q = 3  # trigram (ADR-0017)
MENSAJE_Q_CORTA = "La búsqueda requiere al menos 3 caracteres."  # sección 4.4
MENSAJE_Q_LARGA = "La búsqueda admite hasta 100 caracteres."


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


class ConsultaExistencias(ConsultaPaginada):
    """Los parámetros de GET /existencias. Cada filtro es un argumento de buscar_existencias
    (punto de integración 9) con _id cuando es un id.

    - Un parámetro vacío (?q=, ?entidad_id=) equivale a omitirlo, como en la pantalla.
    - Un id que no existe no es un error: el filtro da una lista vacía (guía, decisión 6).
    - Los parámetros desconocidos se ignoran (decisión 8).
    """

    entidad_id = campo_id()
    medicamento_id = campo_id()
    principio_activo_id = campo_id()
    q = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        error_messages={"max_length": MENSAJE_Q_LARGA},
    )
    incluir_sin_saldo = serializers.BooleanField(
        default=False, error_messages={"invalid": "Debe ser true o false."}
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
