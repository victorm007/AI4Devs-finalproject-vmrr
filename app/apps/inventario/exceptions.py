"""Errores de negocio del inventario (readme, sección 6, TK-02, descripción técnica 1).

Cada excepción lleva un `code` igual al del contrato de la API (readme, sección 4.4) y un
mensaje en español listo para mostrarse al usuario: str(excepción) es ese mensaje.
DatoInvalido indica además en `campo` qué campo del formulario se marca (punto de
integración 10).
"""

from decimal import Decimal


class ErrorInventario(Exception):
    """Base de todos los errores de negocio del inventario."""

    code = "ERROR_INVENTARIO"
    mensaje = "No se pudo registrar el movimiento."

    def __init__(self, mensaje: str | None = None):
        self.mensaje = mensaje or self.mensaje
        super().__init__(self.mensaje)


class DatoInvalido(ErrorInventario):
    """Falta un dato obligatorio o tiene un valor no permitido; `campo` dice cuál."""

    code = "VALIDACION"

    def __init__(self, campo: str, mensaje: str):
        self.campo = campo
        super().__init__(mensaje)


class CantidadInvalida(DatoInvalido):
    """Cantidad no numérica, no finita, ≤ 0, con más de 2 decimales o fuera de rango."""

    def __init__(self, mensaje: str = "La cantidad debe ser mayor a 0 y tener máximo 2 decimales."):
        super().__init__("cantidad", mensaje)


class ExistenciaInsuficiente(ErrorInventario):
    """El origen no tiene saldo suficiente; lleva lo disponible y lo solicitado."""

    code = "EXISTENCIA_INSUFICIENTE"

    def __init__(self, *, disponible: Decimal, solicitado: Decimal):
        self.disponible = disponible
        self.solicitado = solicitado
        # normalize() quita los ceros de numeric(10,2) y :f evita la notación 1E+2
        plural = "" if disponible == 1 else "s"
        super().__init__(
            f"Existencia insuficiente: hay {disponible.normalize():f} dosis disponible{plural}."
        )


class MismaEntidad(ErrorInventario):
    code = "MISMA_ENTIDAD"
    mensaje = "El origen y el destino deben ser distintos."


class EntidadInactiva(ErrorInventario):
    code = "ENTIDAD_INACTIVA"
    mensaje = "El destino no está activo: no puede recibir medicamentos."


class MedicamentoInactivo(ErrorInventario):
    code = "MEDICAMENTO_INACTIVO"
    mensaje = "El medicamento está dado de baja del catálogo."


class MotivoReservado(ErrorInventario):
    code = "MOTIVO_RESERVADO"
    mensaje = "El motivo CORRECCION solo se usa al corregir un movimiento."


class MovimientoYaCorregido(ErrorInventario):
    code = "MOVIMIENTO_YA_CORREGIDO"
    mensaje = "Este movimiento ya fue corregido."


class MovimientoEsCorreccion(ErrorInventario):
    code = "MOVIMIENTO_ES_CORRECCION"
    mensaje = "Una corrección no se puede corregir."
