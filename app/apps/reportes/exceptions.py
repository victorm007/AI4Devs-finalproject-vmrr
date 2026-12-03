"""Errores del reporte mensual (TK-08). Los traducen la API (TK-08) y la pantalla (TK-09)."""


class ErrorReporte(Exception):
    """Base: code es el de la sección 4.4; campo, el parámetro que lo causa."""

    code: str
    campo: str

    def __init__(self, mensaje: str):
        self.mensaje = mensaje
        super().__init__(mensaje)


class MesNoComienza(ErrorReporte):
    """El mes pedido es posterior al de hoy (HU-04, "Mes que aún no comienza")."""

    code = "VALOR_FUERA_DE_RANGO"
    campo = "mes"

    def __init__(self):
        super().__init__("El mes aún no comienza.")


class EntidadNoExiste(ErrorReporte):
    code = "NO_ENCONTRADO"
    campo = "entidad_id"

    def __init__(self, entidad_id: int):
        super().__init__(f"No existe la entidad {entidad_id}.")
