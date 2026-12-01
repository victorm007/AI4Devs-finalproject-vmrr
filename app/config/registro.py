"""Formatos del registro del proyecto (revisión de fc747a9, menor 3; HB-10, antes de la parte B).

- FormatoConDatos (los eventos de apps): el formateador estándar solo imprime el mensaje, así
  que los identificadores que el servicio manda en extra (por ejemplo, movimiento_id, tipo y
  usuario_id de "movimiento_registrado") no se verían en la salida del contenedor. Los agrega
  en la misma línea. No agrega datos por su cuenta: solo imprime lo que venga en extra, y el
  servicio solo manda identificadores, nunca nombres de Residentes (LFPDPPP).
- FormatoSinDatos (los errores de django.request en producción; revisión acotada de 80a0702,
  menor 1): deja el tipo y la pila de cada error, sin el mensaje de las excepciones ni los
  datos de la petición.
"""

import logging
import re
import traceback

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


# Un cuadro de la pila como lo escribe traceback.format_stack (el stack_info del registro)
CUADRO_DE_LA_PILA = re.compile(
    r'^\s*File "(?P<archivo>.*)", line (?P<linea>\d+), in (?P<funcion>.+)$'
)


def nombre_del_tipo(tipo: type) -> str:
    """El tipo de una excepción como módulo.Clase, o solo Clase para las de builtins."""
    if tipo.__module__ == "builtins":
        return tipo.__qualname__
    return f"{tipo.__module__}.{tipo.__qualname__}"


class FormatoSinDatos(logging.Formatter):
    """Formatea un error sin el mensaje de sus excepciones ni los datos de extra.

    En producción, la traza completa de un error de django.request puede llevar datos
    personales (LFPDPPP): el mensaje de una excepción de psycopg trae en su DETAIL los valores
    de la fila (por ejemplo, el nombre de un Residente), y Django manda en extra el objeto
    request, cuyo repr lleva la query string, donde va el texto de una búsqueda. Este formato
    deja lo necesario para ubicar el fallo:

    - la línea del formato (por omisión, "%(levelname)s %(name)s %(message)s"), sin agregar
      los datos de extra, como logging.Formatter;
    - por cada excepción de la cadena (__cause__, o __context__ si no hay causa y no se
      suprimió), su tipo seguido de "(mensaje omitido)";
    - los cuadros de la pila de la excepción principal como "  archivo:línea in función", sin
      el texto de la línea ni las variables.

    Por ejemplo:

        ERROR django.request Internal Server Error: /inventario/entradas/
        RuntimeError (mensaje omitido)
          /app/apps/inventario/services.py:120 in registrar_entrada
        causada por: psycopg.errors.CheckViolation (mensaje omitido)

    No lee ni escribe record.exc_text: logging.Formatter.format guarda ahí la traza completa
    para reutilizarla, así que leerla imprimiría la de otro manejador, y escribirla cambiaría
    lo que imprimen los demás manejadores del mismo registro. El stack_info (stack_info=True)
    se reduce a sus cuadros, sin el texto de las líneas.
    """

    def format(self, record: logging.LogRecord) -> str:
        record.message = record.getMessage()
        if self.usesTime():
            record.asctime = self.formatTime(record, self.datefmt)
        partes = [self.formatMessage(record)]
        if record.exc_info:
            texto = self.formatException(record.exc_info)
            if texto:
                partes.append(texto)
        if record.stack_info:
            partes.append(self.formatStack(record.stack_info))
        return "\n".join(partes)

    def formatException(self, ei) -> str:
        _tipo, excepcion, pila = ei
        if excepcion is None:
            return ""
        lineas = [f"{nombre_del_tipo(type(excepcion))} (mensaje omitido)"]
        lineas.extend(
            f"  {cuadro.filename}:{cuadro.lineno} in {cuadro.name}"
            for cuadro in traceback.extract_tb(pila)
        )
        # La cadena, sin repetir una excepción (una cadena puede tener un ciclo)
        vistas = {id(excepcion)}
        actual = excepcion
        while True:
            if actual.__cause__ is not None:
                siguiente, relacion = actual.__cause__, "causada por"
            elif actual.__context__ is not None and not actual.__suppress_context__:
                siguiente, relacion = actual.__context__, "durante el manejo de"
            else:
                break
            if id(siguiente) in vistas:
                break
            vistas.add(id(siguiente))
            lineas.append(f"{relacion}: {nombre_del_tipo(type(siguiente))} (mensaje omitido)")
            actual = siguiente
        return "\n".join(lineas)

    def formatStack(self, stack_info: str) -> str:
        lineas = ["Pila del registro:"]
        for linea in stack_info.splitlines():
            if cuadro := CUADRO_DE_LA_PILA.match(linea):
                lineas.append(f"  {cuadro['archivo']}:{cuadro['linea']} in {cuadro['funcion']}")
        return "\n".join(lineas)
