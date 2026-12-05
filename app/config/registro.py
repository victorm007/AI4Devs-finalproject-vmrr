"""Formatos y filtros del registro del proyecto (revisión de fc747a9, menor 3; HB-10).

- FormatoConDatos (los eventos de apps): el formateador estándar solo imprime el mensaje, así
  que los identificadores que el servicio manda en extra (por ejemplo, movimiento_id, tipo y
  usuario_id de "movimiento_registrado") no se verían en la salida del contenedor. Los agrega
  en la misma línea. No agrega datos por su cuenta: solo imprime lo que venga en extra, y el
  servicio solo manda identificadores, nunca nombres de Residentes (LFPDPPP).
- FormatoSinDatos (los errores de django.request en producción, revisión acotada de 80a0702,
  menor 1; y los avisos de las bibliotecas, revisión acotada de 9dbf793, m4): deja el tipo y la
  pila de cada error, sin el mensaje de las excepciones ni los datos de extra.
- Los 2 formatean las excepciones con la misma clase base (_ExcepcionSinMensaje): el mensaje de
  una excepción puede llevar los valores de una fila (el DETAIL de psycopg), así que ninguno lo
  escribe (revisión acotada de 9dbf793, m1).
- SinAppsNiDjango: el filtro del manejador de avisos de la raíz, para que no repita los
  registros de apps ni de django, que ya tienen sus manejadores (revisión acotada de 9dbf793,
  m4).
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

# Un cuadro de la pila como lo escribe traceback.format_stack (el stack_info del registro)
CUADRO_DE_LA_PILA = re.compile(
    r'^\s*File "(?P<archivo>.*)", line (?P<linea>\d+), in (?P<funcion>.+)$'
)


def nombre_del_tipo(tipo: type) -> str:
    """El tipo de una excepción como módulo.Clase, o solo Clase para las de builtins."""
    if tipo.__module__ == "builtins":
        return tipo.__qualname__
    return f"{tipo.__module__}.{tipo.__qualname__}"


def cuadros(pila) -> list[str]:
    """Los cuadros de una traza como "  archivo:línea in función", sin el texto de la línea."""
    return [
        f"  {cuadro.filename}:{cuadro.lineno} in {cuadro.name}"
        for cuadro in traceback.extract_tb(pila)
    ]


class _ExcepcionSinMensaje(logging.Formatter):
    """Escribe las excepciones y la pila del registro sin mensajes ni texto de las líneas.

    El mensaje de una excepción puede llevar datos personales (LFPDPPP): el de una excepción de
    psycopg trae en su DETAIL los valores de la fila (por ejemplo, el nombre de un Residente).
    Por eso, después de la línea del formato (formatMessage), escribe:

    - por cada excepción de la cadena, en orden (la principal; después su __cause__, o su
      __context__ si no hay causa y no se suprimió con "raise ... from None"), su tipo seguido
      de "(mensaje omitido)", con el prefijo "causada por: " o "durante el manejo de: " en las
      encadenadas, y debajo los cuadros de SU pila como "  archivo:línea in función" (revisión
      acotada de 9dbf793, nit: antes solo salía la pila de la principal). Una excepción no se
      repite: una cadena puede tener un ciclo, y sin esa regla el formato no terminaría;
    - el stack_info (stack_info=True), reducido a sus cuadros, sin el texto de las líneas.

    Por ejemplo:

        ERROR django.request Internal Server Error: /inventario/entradas/
        RuntimeError (mensaje omitido)
          /app/apps/inventario/services.py:120 in registrar_entrada
        causada por: psycopg.errors.CheckViolation (mensaje omitido)
          /usr/local/lib/python3.12/site-packages/psycopg/cursor.py:97 in execute

    No lee ni escribe record.exc_text: logging.Formatter.format guarda ahí la traza completa
    para reutilizarla, así que leerla imprimiría la de otro manejador, y escribirla cambiaría
    lo que imprimen los demás manejadores del mismo registro (revisión acotada de 9dbf793, m2).
    Un exc_info sin excepción, (None, None, None), no agrega nada.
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
        _tipo, actual, _pila = ei
        if actual is None:
            return ""
        lineas = []
        relacion = None
        vistas = set()
        while actual is not None and id(actual) not in vistas:
            vistas.add(id(actual))
            prefijo = f"{relacion}: " if relacion else ""
            lineas.append(f"{prefijo}{nombre_del_tipo(type(actual))} (mensaje omitido)")
            lineas.extend(cuadros(actual.__traceback__))
            if actual.__cause__ is not None:
                actual, relacion = actual.__cause__, "causada por"
            elif actual.__context__ is not None and not actual.__suppress_context__:
                actual, relacion = actual.__context__, "durante el manejo de"
            else:
                actual = None
        return "\n".join(lineas)

    def formatStack(self, stack_info: str) -> str:
        lineas = ["Pila del registro:"]
        for linea in stack_info.splitlines():
            if cuadro := CUADRO_DE_LA_PILA.match(linea):
                lineas.append(f"  {cuadro['archivo']}:{cuadro['linea']} in {cuadro['funcion']}")
        return "\n".join(lineas)


class FormatoConDatos(_ExcepcionSinMensaje):
    """Formatea el mensaje base y le agrega los datos de extra como clave=valor.

    Los datos van ordenados por clave y separados por un espacio, en la misma línea que el
    mensaje. Por ejemplo, con el formato "%(levelname)s %(name)s %(message)s":

        INFO apps.inventario.services movimiento_registrado movimiento_id=7 tipo=ENTRADA
        usuario_id=2

    (en una sola línea). Los datos se agregan en formatMessage, antes de la excepción, para que
    queden en la línea del mensaje y no después de la pila. Las excepciones salen como en
    FormatoSinDatos, sin su mensaje (revisión acotada de 9dbf793, m1): la API (TK-05) registra
    sus errores en apps.api con exc_info, y el mensaje de una excepción de la base lleva los
    valores de la fila. Los datos de extra sí salen, porque apps solo manda identificadores.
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


class FormatoSinDatos(_ExcepcionSinMensaje):
    """Formatea un error sin el mensaje de sus excepciones ni los datos de extra.

    En producción, la traza completa de un error de django.request puede llevar datos
    personales (LFPDPPP): el mensaje de una excepción de psycopg trae en su DETAIL los valores
    de la fila, y Django manda en extra el objeto request, cuyo repr lleva la query string, donde
    va el texto de una búsqueda. Lo mismo vale para los avisos de las bibliotecas, que pueden
    mandar cualquier cosa en extra (revisión acotada de 9dbf793, m4). Este formato deja la línea
    del formato (por omisión, "%(levelname)s %(name)s %(message)s") sin agregar los datos de
    extra, como logging.Formatter, y las excepciones y la pila como _ExcepcionSinMensaje.
    """


class SinAppsNiDjango(logging.Filter):
    """Deja fuera los registros de los loggers apps y django (y de sus hijos).

    Es el filtro del manejador de avisos de la raíz (revisión acotada de 9dbf793, m4), que
    escribe los avisos de las bibliotecas con FormatoSinDatos en lugar de logging.lastResort,
    que imprimía su traza completa, con el mensaje de la excepción (LFPDPPP):

    - apps y django.request tienen sus propios manejadores y propagan (caplog, que cuelga de la
      raíz, debe seguir viéndolos en los tests), así que sin el filtro saldrían 2 veces;
    - los demás registros de Django (django.security, los 404 de django.request) no deben salir
      en producción (revisión acotada de 80a0702, menor 1); con DEBUG los escribe el manejador
      "console" del propio Django.

    Compara por nombre completo o por prefijo con punto: "apps.inventario" queda fuera, pero
    "appsx" o "djangorestframework" no.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        nombre = record.name
        return not any(
            nombre == raiz or nombre.startswith(raiz + ".") for raiz in ("apps", "django")
        )
