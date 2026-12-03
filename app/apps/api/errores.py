"""Errores de la API en Problem Details (RFC 9457; readme, sección 4.4; ADR-0019).

Cada error lleva application/problem+json, un code estable de la sección 4.4 y, en VALIDACION,
errores[] con el detalle por campo. Lo configura REST_FRAMEWORK["EXCEPTION_HANDLER"]; las
vistas solo lanzan las excepciones de DRF (punto de integración 20).
"""

import logging
import secrets

from django.core.exceptions import BadRequest, SuspiciousOperation
from django.core.exceptions import PermissionDenied as PermisoDenegadoDjango
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import set_rollback

logger = logging.getLogger(__name__)

TIPO_PROBLEMA = "application/problem+json"
BASE_TIPO = "https://hogar.example/errores/"

# status -> (code de la sección 4.4, final del type, title), como los ejemplos de openapi.yaml.
# El 405 no tiene ejemplo en el contrato: su type y su title siguen el mismo patrón.
PROBLEMAS = {
    400: ("VALIDACION", "validacion", "Datos inválidos"),
    401: ("NO_AUTENTICADO", "no-autenticado", "No autenticado"),
    403: ("SIN_PERMISO", "sin-permiso", "Sin permiso"),
    404: ("NO_ENCONTRADO", "no-encontrado", "No encontrado"),
    405: ("METODO_NO_PERMITIDO", "metodo-no-permitido", "Método no permitido"),
    429: ("DEMASIADOS_INTENTOS", "demasiados-intentos", "Demasiados intentos"),
}
ERROR_INTERNO = ("ERROR_INTERNO", "error-interno", "Error interno")

# ErrorDetail.code de DRF -> ErrorCampo.codigo de openapi.yaml. Cualquier otro (por ejemplo,
# null_characters_not_allowed) es FORMATO_INVALIDO.
CODIGOS_DE_CAMPO = {
    "required": "CAMPO_REQUERIDO",
    "null": "CAMPO_REQUERIDO",
    "blank": "CAMPO_VACIO",
    "invalid": "TIPO_INVALIDO",
    "max_string_length": "TIPO_INVALIDO",
    "min_value": "VALOR_FUERA_DE_RANGO",
    "max_value": "VALOR_FUERA_DE_RANGO",
    "min_length": "LONGITUD_INVALIDA",
    "max_length": "LONGITUD_INVALIDA",
    "invalid_choice": "OPCION_INVALIDA",
}

SIN_CAMPO = "non_field_errors"  # el campo de los errores que no son de ningún parámetro

MENSAJE_SIN_SESION = "Inicie sesión para continuar."  # el ejemplo sinSesion de openapi.yaml
MENSAJE_PETICION_INVALIDA = "La petición no es válida."


def manejador_de_errores(exc, context) -> Response:
    """EXCEPTION_HANDLER de DRF: toda excepción sale como Problem Details.

    - ValidationError -> 400 VALIDACION, con errores[] (campo, codigo, mensaje).
    - SuspiciousOperation (por ejemplo, demasiados parámetros) y BadRequest, de Django -> 400
      VALIDACION sin errores[], con un detail fijo: el mensaje de la excepción no sale.
    - NotAuthenticated -> 401 NO_AUTENTICADO, con WWW-Authenticate (lo pone SesionDjango).
    - PermissionDenied (de DRF o de Django) -> 403; NotFound y Http404 -> 404;
      MethodNotAllowed -> 405; Throttled -> 429, con Retry-After.
    - Cualquier otra -> 500 ERROR_INTERNO sin detalles internos (_error_interno).

    Ejemplo: GET /api/v1/existencias?q=lo -> 400, code VALIDACION y errores =
    [{"campo": "q", "codigo": "LONGITUD_INVALIDA", "mensaje": "La búsqueda requiere ..."}].
    """
    request = context["request"]
    # Las excepciones de Django, como sus equivalentes de DRF. El manejador de DRF solo traduce las
    # 2 primeras; sin la tercera, una petición mal hecha daría 500 (revisión de f734e86)
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, PermisoDenegadoDjango):
        exc = exceptions.PermissionDenied()
    elif isinstance(exc, SuspiciousOperation | BadRequest):
        exc = exceptions.ParseError(MENSAJE_PETICION_INVALIDA)
    if not isinstance(exc, exceptions.APIException) or exc.status_code not in PROBLEMAS:
        return _error_interno(exc, request)

    set_rollback()
    cuerpo = _problema(PROBLEMAS[exc.status_code], exc.status_code, _detail(exc, request), request)
    if isinstance(exc, exceptions.ValidationError):
        cuerpo["errores"] = _errores_de_campo(exc.detail)
        cuerpo["detail"] = _resumen(len(cuerpo["errores"]))
    cabeceras = {}
    if getattr(exc, "auth_header", None):
        cabeceras["WWW-Authenticate"] = exc.auth_header
    if getattr(exc, "wait", None):
        cabeceras["Retry-After"] = str(int(exc.wait))
    return Response(cuerpo, status=exc.status_code, headers=cabeceras, content_type=TIPO_PROBLEMA)


def _problema(definicion: tuple, status: int, detail: str, request) -> dict:
    code, final_del_tipo, titulo = definicion
    return {
        "type": BASE_TIPO + final_del_tipo,
        "title": titulo,
        "status": status,
        "code": code,
        "detail": detail,
        "instance": request.path,  # sin la query: puede llevar el texto buscado
    }


def _detail(exc, request) -> str:
    if isinstance(exc, exceptions.NotAuthenticated | exceptions.AuthenticationFailed):
        return MENSAJE_SIN_SESION
    if isinstance(exc, exceptions.MethodNotAllowed):
        return f"La API del MVP es de solo lectura: el método {request.method} no está permitido."
    return str(exc.detail)


def _errores_de_campo(detalle) -> list[dict]:
    """errores[] desde el detail de un ValidationError: {campo: [ErrorDetail, ...]} si viene de
    un serializer, o [ErrorDetail, ...] (campo non_field_errors) si no tiene campo.
    De cada parámetro sale solo el primer error: el contrato pide uno por parámetro (TK-10).
    Los errores sin campo salen todos, en su orden.

    Los serializers anidados de la V2 (principios_activos_ids[0]) se agregarán cuando existan.
    """
    if not isinstance(detalle, dict):
        detalle = {SIN_CAMPO: detalle}
    return [
        {
            "campo": campo,
            "codigo": CODIGOS_DE_CAMPO.get(error.code, "FORMATO_INVALIDO"),
            "mensaje": str(error),
        }
        for campo, errores in detalle.items()
        for error in (errores if isinstance(errores, list) else [errores])[
            : None if campo == SIN_CAMPO else 1
        ]
    ]


def _resumen(cuantos: int) -> str:
    if cuantos == 1:
        return "La petición tiene 1 error de validación."
    return f"La petición tiene {cuantos} errores de validación."


def _error_interno(exc, request) -> Response:
    """500 sin detalles internos: el detail solo lleva la referencia que se busca en el registro.

    El registro (logger apps.api.errores -> manejador consola de apps, a la salida del
    contenedor) lleva la misma referencia y el tipo y la pila de la excepción. FormatoConDatos
    omite el mensaje de la excepción (HB-10), que podría traer valores de la fila; el mensaje
    del registro es fijo y nunca lleva datos de Residentes, el cuerpo ni la query.
    """
    set_rollback()
    referencia = secrets.token_hex(3)
    logger.error("error_interno_api", exc_info=exc, extra={"referencia": referencia})
    detail = f"Ocurrió un error inesperado. Referencia {referencia}."
    cuerpo = _problema(ERROR_INTERNO, 500, detail, request)
    return Response(cuerpo, status=500, content_type=TIPO_PROBLEMA)
