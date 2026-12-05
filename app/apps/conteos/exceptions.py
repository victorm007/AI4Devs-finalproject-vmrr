"""Errores de negocio del conteo físico (HU-03; readme, sección 6, TK-06).

Cada excepción lleva un `code` igual al del contrato de la API (readme, sección 4.4) y un
mensaje en español listo para mostrarse al usuario: str(excepción) es ese mensaje. DatoInvalido
indica además en `campo` qué campo del formulario se marca (punto de integración 12):
periodo_inicio, periodo_fin, cantidad_fisica o medicamento.
"""

from apps.entidades.models import Entidad


class ErrorConteo(Exception):
    """Base de todos los errores de negocio del conteo."""

    code = "ERROR_CONTEO"
    mensaje = "No se pudo registrar el conteo."

    def __init__(self, mensaje: str | None = None):
        self.mensaje = mensaje or self.mensaje
        super().__init__(self.mensaje)


class DatoInvalido(ErrorConteo):
    """Falta un dato obligatorio o tiene un valor no permitido; `campo` dice cuál."""

    code = "VALIDACION"

    def __init__(self, campo: str, mensaje: str):
        self.campo = campo
        super().__init__(mensaje)


class CantidadInvalida(DatoInvalido):
    """Cantidad contada no numérica, negativa, con más de 2 decimales o fuera de rango."""

    def __init__(self, mensaje: str = "La cantidad debe ser 0 o mayor."):
        super().__init__("cantidad_fisica", mensaje)


class ConteoEnProceso(ErrorConteo):
    """La Entidad ya tiene un conteo EN_PROCESO; `conteo_id` es el abierto (para ofrecerlo)."""

    code = "CONTEO_EN_PROCESO"

    def __init__(self, *, conteo_id: int | None, entidad: Entidad):
        self.conteo_id = conteo_id
        de_quien = "del Hogar" if entidad.tipo == Entidad.Tipo.HOGAR else f"de {entidad}"
        numero = f" (conteo #{conteo_id})" if conteo_id else ""
        super().__init__(
            f"Ya hay un conteo en proceso {de_quien}{numero}. Ciérralo antes de iniciar otro."
        )


class ConteoCerrado(ErrorConteo):
    """El conteo ya está CERRADO según la base: no se captura ni se vuelve a cerrar."""

    code = "CONTEO_CERRADO"

    def __init__(self, *, conteo_id: int):
        self.conteo_id = conteo_id
        super().__init__(f"El conteo #{conteo_id} está cerrado y ya no se puede modificar.")


class ConteoSinRenglones(ErrorConteo):
    """El conteo no tiene ningún renglón capturado: no se puede cerrar."""

    code = "CONTEO_SIN_RENGLONES"
    mensaje = "Captura al menos un medicamento antes de cerrar el conteo."
