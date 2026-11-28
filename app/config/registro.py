"""Formato del registro de eventos del proyecto (revisión de fc747a9, menor 3).

El formateador estándar solo imprime el mensaje, así que los identificadores que el servicio
manda en extra (por ejemplo, movimiento_id, tipo y usuario_id de "movimiento_registrado") no
se verían en la salida del contenedor. FormatoConDatos los agrega en la misma línea.

No agrega datos por su cuenta: solo imprime lo que venga en extra, y el servicio solo manda
identificadores, nunca nombres de Residentes (LFPDPPP).
"""

import logging

# Los atributos que tiene todo LogRecord; lo demás llegó en extra. "message" y "asctime" los
# pone format(), y "taskName" existe desde Python 3.12 (se incluye por si el registro viene de
# otra versión).
ATRIBUTOS_ESTANDAR = frozenset(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {
    "message",
    "asctime",
    "taskName",
}


class FormatoConDatos(logging.Formatter):
    """Formatea el mensaje base y le agrega los datos de extra como clave=valor.

    Los datos van ordenados por clave y separados por un espacio, en la misma línea que el
    mensaje. Por ejemplo, con el formato "%(levelname)s %(name)s %(message)s":

        INFO apps.inventario.services movimiento_registrado movimiento_id=7 tipo=ENTRADA
        usuario_id=2

    (en una sola línea). Un registro sin extra sale igual que con logging.Formatter. Los
    datos se agregan en formatMessage, antes de la traza de una excepción, para que queden en
    la línea del mensaje y no después de la traza.
    """

    def formatMessage(self, record: logging.LogRecord) -> str:
        base = super().formatMessage(record)
        datos = sorted(
            (clave, valor)
            for clave, valor in vars(record).items()
            if clave not in ATRIBUTOS_ESTANDAR
        )
        if not datos:
            return base
        return base + " " + " ".join(f"{clave}={valor}" for clave, valor in datos)
