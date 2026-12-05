"""manejador_de_errores: cada excepción sale como Problem Details (readme, sección 4.4).

Sin HTTP ni base de datos: se llama al manejador con una petición armada, como lo hace DRF
(APIView.handle_exception). Las respuestas reales las prueba test_views_existencias.py.

Rojo esperado: ModuleNotFoundError: No module named 'apps.api.errores'.

Cambio tk-05-ajustes-revision (revisión de f734e86), M1:
test_una_peticion_mal_hecha_responde_400 (SuspiciousOperation, su subclase TooManyFieldsSent y
BadRequest). Rojo esperado en los 3 casos: llega 500 ERROR_INTERNO.

Cambio tk-10-ajustes-revision (revisión de 2a78ed1), M2: test_2_errores_sin_campo_salen_los_2.
Rojo esperado: sale 1 solo error.
"""

import logging
import re

import pytest
from django.core.exceptions import BadRequest, SuspiciousOperation, TooManyFieldsSent
from django.core.exceptions import PermissionDenied as PermisoDenegadoDjango
from django.http import Http404
from django.test import RequestFactory
from rest_framework import exceptions
from rest_framework.exceptions import ErrorDetail

from apps.api.errores import manejador_de_errores
from pruebas import validar_esquema

RUTA = "/api/v1/existencias"


def manejar(exc, metodo="get"):
    """La respuesta del manejador, validada contra Problema de openapi.yaml."""
    request = getattr(RequestFactory(), metodo)(RUTA)
    respuesta = manejador_de_errores(exc, {"request": request, "view": None})
    assert respuesta.content_type == "application/problem+json"
    validar_esquema(respuesta.data, "/components/schemas/Problema")
    assert respuesta.data["instance"] == RUTA
    return respuesta


@pytest.mark.parametrize(
    ("exc", "status", "code", "final_del_tipo", "titulo"),
    [
        (exceptions.NotAuthenticated(), 401, "NO_AUTENTICADO", "no-autenticado", "No autenticado"),
        (exceptions.PermissionDenied(), 403, "SIN_PERMISO", "sin-permiso", "Sin permiso"),
        (PermisoDenegadoDjango(), 403, "SIN_PERMISO", "sin-permiso", "Sin permiso"),
        (exceptions.NotFound(), 404, "NO_ENCONTRADO", "no-encontrado", "No encontrado"),
        (Http404(), 404, "NO_ENCONTRADO", "no-encontrado", "No encontrado"),
        (
            exceptions.MethodNotAllowed("POST"),
            405,
            "METODO_NO_PERMITIDO",
            "metodo-no-permitido",
            "Método no permitido",
        ),
        (
            exceptions.Throttled(wait=60),
            429,
            "DEMASIADOS_INTENTOS",
            "demasiados-intentos",
            "Demasiados intentos",
        ),
    ],
    ids=["401", "403", "403-de-django", "404", "http404", "405", "429"],
)
def test_cada_excepcion_con_su_problema(exc, status, code, final_del_tipo, titulo):
    # Scenario: Cada error con su code (TK-05, criterio 11)
    r = manejar(exc)
    assert r.status_code == status
    assert r.data["type"] == f"https://hogar.example/errores/{final_del_tipo}"
    assert (r.data["title"], r.data["status"], r.data["code"]) == (titulo, status, code)


def test_los_textos_del_detail():
    assert manejar(exceptions.NotAuthenticated()).data["detail"] == "Inicie sesión para continuar."
    no_existe = exceptions.NotFound("No existe la entidad 999.")  # así lo lanzará TK-08
    assert manejar(no_existe).data["detail"] == "No existe la entidad 999."
    assert manejar(exceptions.MethodNotAllowed("POST"), metodo="post").data["detail"] == (
        "La API del MVP es de solo lectura: el método POST no está permitido."
    )


def test_las_cabeceras_del_401_y_del_429():
    sin_sesion = exceptions.NotAuthenticated()
    sin_sesion.auth_header = 'Session realm="api"'  # lo pone DRF con SesionDjango
    assert manejar(sin_sesion).headers["WWW-Authenticate"] == 'Session realm="api"'
    assert manejar(exceptions.Throttled(wait=60)).headers["Retry-After"] == "60"


@pytest.mark.parametrize(
    ("codigo_drf", "codigo"),
    [
        ("required", "CAMPO_REQUERIDO"),
        ("null", "CAMPO_REQUERIDO"),
        ("blank", "CAMPO_VACIO"),
        ("invalid", "TIPO_INVALIDO"),
        ("max_string_length", "TIPO_INVALIDO"),
        ("min_value", "VALOR_FUERA_DE_RANGO"),
        ("max_value", "VALOR_FUERA_DE_RANGO"),
        ("min_length", "LONGITUD_INVALIDA"),
        ("max_length", "LONGITUD_INVALIDA"),
        ("invalid_choice", "OPCION_INVALIDA"),
        ("null_characters_not_allowed", "FORMATO_INVALIDO"),
    ],
)
def test_codigos_de_campo(codigo_drf, codigo):
    exc = exceptions.ValidationError({"q": [ErrorDetail("Mensaje.", code=codigo_drf)]})
    r = manejar(exc)
    assert r.status_code == 400
    assert r.data["code"] == "VALIDACION"
    assert r.data["errores"] == [{"campo": "q", "codigo": codigo, "mensaje": "Mensaje."}]
    assert r.data["detail"] == "La petición tiene 1 error de validación."


def test_varios_errores_y_un_error_sin_campo():
    varios = exceptions.ValidationError(
        {
            "entidad_id": [ErrorDetail("A.", code="invalid")],
            "q": [ErrorDetail("B.", code="min_length")],
        }
    )
    assert manejar(varios).data["detail"] == "La petición tiene 2 errores de validación."
    sin_campo = manejar(exceptions.ValidationError("C."))
    assert sin_campo.data["errores"] == [
        {"campo": "non_field_errors", "codigo": "TIPO_INVALIDO", "mensaje": "C."}
    ]


def test_de_cada_parametro_sale_un_solo_error():
    # Scenario: Un parámetro que falla por 2 motivos (TK-10). Ejemplo: un q de más de 100 caracteres
    # que además lleva un carácter nulo
    exc = exceptions.ValidationError(
        {
            "q": [
                ErrorDetail("A.", code="max_length"),
                ErrorDetail("B.", code="null_characters_not_allowed"),
            ],
            "pagina": [ErrorDetail("C.", code="min_value")],
        }
    )
    r = manejar(exc)
    assert r.data["errores"] == [
        {"campo": "q", "codigo": "LONGITUD_INVALIDA", "mensaje": "A."},
        {"campo": "pagina", "codigo": "VALOR_FUERA_DE_RANGO", "mensaje": "C."},
    ]
    assert r.data["detail"] == "La petición tiene 2 errores de validación."


def test_un_error_de_campo_sin_lista():
    # ValidationError({"mes": "texto"}): DRF no lo pone en una lista. Así podría lanzarlo TK-08
    exc = exceptions.ValidationError({"mes": "El mes aún no comienza."}, code="max_value")
    r = manejar(exc)
    assert r.status_code == 400
    assert r.data["errores"] == [
        {"campo": "mes", "codigo": "VALOR_FUERA_DE_RANGO", "mensaje": "El mes aún no comienza."}
    ]


def test_2_errores_sin_campo_salen_los_2():
    # Scenario: 2 errores sin campo (TK-10, revisión de 2a78ed1, M2)
    sin_campo = [ErrorDetail("A.", code="invalid"), ErrorDetail("B.", code="max_value")]
    esperados = [
        {"campo": "non_field_errors", "codigo": "TIPO_INVALIDO", "mensaje": "A."},
        {"campo": "non_field_errors", "codigo": "VALOR_FUERA_DE_RANGO", "mensaje": "B."},
    ]
    r = manejar(exceptions.ValidationError(sin_campo))
    assert r.status_code == 400
    assert r.data["code"] == "VALIDACION"
    assert r.data["errores"] == esperados
    assert r.data["detail"] == "La petición tiene 2 errores de validación."

    # Así los da un serializer: junto a los de un parámetro, que sí se recortan a uno
    r = manejar(
        exceptions.ValidationError(
            {
                "q": [
                    ErrorDetail("C.", code="max_length"),
                    ErrorDetail("D.", code="null_characters_not_allowed"),
                ],
                "non_field_errors": sin_campo,
            }
        )
    )
    assert r.status_code == 400
    # El orden entre campos no es parte del contrato; sorted conserva el de los 2 sin campo
    assert sorted(r.data["errores"], key=lambda e: e["campo"]) == [
        *esperados,
        {"campo": "q", "codigo": "LONGITUD_INVALIDA", "mensaje": "C."},
    ]
    assert r.data["detail"] == "La petición tiene 3 errores de validación."


@pytest.mark.parametrize(
    "exc",
    [
        SuspiciousOperation("dato interno de Carmen Torres Vega"),
        TooManyFieldsSent("dato interno de Carmen Torres Vega"),
        BadRequest("dato interno de Carmen Torres Vega"),
    ],
    ids=["suspicious-operation", "too-many-fields-sent", "bad-request"],
)
def test_una_peticion_mal_hecha_responde_400(exc, caplog):
    # Scenario: Demasiados parámetros (TK-05, revisión de f734e86)
    with caplog.at_level(logging.DEBUG, logger="apps.api"):
        r = manejar(exc)
    assert (r.status_code, r.data["code"]) == (400, "VALIDACION")
    assert r.data["type"] == "https://hogar.example/errores/validacion"
    assert (r.data["title"], r.data["status"]) == ("Datos inválidos", 400)
    assert r.data["detail"] == "La petición no es válida."
    assert "errores" not in r.data  # no hay un campo culpable
    assert "Carmen" not in str(r.data)  # el mensaje de la excepción no sale
    # La falla es de la petición: ningún registro de error. El control de que caplog sí lo vería
    # está en test_un_error_inesperado_no_expone_detalles
    assert [x for x in caplog.records if x.levelno >= logging.ERROR] == []


@pytest.mark.parametrize(
    "exc",
    [
        ValueError("dato interno de Carmen Torres Vega"),
        exceptions.APIException(),  # status 500 de DRF
        exceptions.NotAcceptable(),  # 406: el contrato no lo tiene (decisión 11)
    ],
    ids=["excepcion-de-python", "apiexception-500", "status-no-previsto"],
)
def test_un_error_inesperado_no_expone_detalles(exc, caplog):
    # Scenario: Error inesperado (TK-05, criterio 12)
    with caplog.at_level(logging.ERROR, logger="apps.api"):
        r = manejar(exc)
    assert (r.status_code, r.data["code"]) == (500, "ERROR_INTERNO")
    coincidencia = re.fullmatch(
        r"Ocurrió un error inesperado\. Referencia ([0-9a-f]{6})\.", r.data["detail"]
    )
    assert coincidencia
    assert "Carmen" not in str(r.data)
    (registro,) = [x for x in caplog.records if x.getMessage() == "error_interno_api"]
    assert registro.name == "apps.api.errores"
    assert registro.referencia == coincidencia.group(1)  # la misma referencia en el registro
    assert registro.exc_info[1] is exc  # con su traza
    # Lo que de verdad sale por el manejador consola de apps (FormatoConDatos, HB-10): la
    # referencia y el tipo de la excepción, sin su mensaje
    (consola,) = logging.getLogger("apps").handlers
    salida = consola.format(registro)
    assert f"referencia={coincidencia.group(1)}" in salida
    assert type(exc).__name__ in salida and "Carmen" not in salida
