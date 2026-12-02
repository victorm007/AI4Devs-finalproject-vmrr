"""Utilidades compartidas por los tests."""

import json
from functools import cache
from pathlib import Path

from django.conf import settings
from django.db import connection, transaction
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

# El contrato de la API (readme, sección 4.7). En el contenedor web, docker-compose.yml monta
# docs/api en /docs/api (TK-05); en el CI, el checkout completo lo deja junto a app/.
RUTA_CONTRATO = Path(settings.BASE_DIR).parent / "docs" / "api" / "openapi.yaml"
# Una URI jerárquica: con urn: no se resolverían los $ref relativos ("#/components/...")
URI_CONTRATO = "https://hogar.example/openapi.yaml"


def ejecutar_sql(sql: str, params=None, *, rol: str | None = None) -> list[tuple]:
    """Ejecuta SQL dentro de un savepoint, opcionalmente como otro rol.

    Si la sentencia falla, solo se revierte el savepoint (también su SET LOCAL ROLE) y el
    test puede seguir. Con rol=, al terminar vuelve al rol que había antes, y no hace
    RESET ROLE: eso dejaba el usuario de la sesión (app_owner) y deshacía en silencio el
    SET LOCAL ROLE de como_app_user para el resto del test.
    El rol se cita con quote_name, así que distingue mayúsculas: rol="APP_USER" no es
    app_user, sino un rol "APP_USER" que no existe, y la sentencia falla.
    Ejemplo: ejecutar_sql("SELECT current_user", rol="app_user") -> [("app_user",)]
    """
    with transaction.atomic(), connection.cursor() as cursor:
        if rol:
            cursor.execute("SELECT current_user")
            (previo,) = cursor.fetchone()
            cursor.execute(f"SET LOCAL ROLE {connection.ops.quote_name(rol)}")
        cursor.execute(sql, params)
        filas = cursor.fetchall() if cursor.description else []
        if rol:
            cursor.execute(f"SET LOCAL ROLE {connection.ops.quote_name(previo)}")
        return filas


def saldo(entidad, medicamento):
    """Saldo actual de una entidad y un medicamento (lo usan los tests de TK-02 y TK-03)."""
    from apps.inventario.models import Existencia

    return Existencia.objects.get(entidad=entidad, medicamento=medicamento).saldo


@cache
def _contrato() -> dict:
    import yaml

    if not RUTA_CONTRATO.exists():
        raise FileNotFoundError(
            f"No existe {RUTA_CONTRATO}. En el contenedor web, docker-compose.yml monta docs/api "
            "en /docs/api (TK-05): recrea el contenedor con docker compose up -d."
        )
    return yaml.safe_load(RUTA_CONTRATO.read_text(encoding="utf-8"))


@cache
def _registro() -> Registry:
    recurso = Resource.from_contents(_contrato(), default_specification=DRAFT202012)
    return Registry().with_resource(URI_CONTRATO, recurso)


def _escapar(parte: str) -> str:
    """Un segmento de JSON Pointer (RFC 6901): "/existencias" -> "~1existencias"."""
    return parte.replace("~", "~0").replace("/", "~1")


def _nodo(puntero: str):
    nodo = _contrato()
    for parte in puntero.split("/")[1:]:
        nodo = nodo[parte.replace("~1", "/").replace("~0", "~")]
    return nodo


def _ubicar(puntero: str) -> tuple[str, dict]:
    """Sigue los $ref de un objeto del contrato (una respuesta) hasta su definición."""
    nodo = _nodo(puntero)
    while "$ref" in nodo:
        puntero = nodo["$ref"].removeprefix("#")
        nodo = _nodo(puntero)
    return puntero, nodo


def validar_esquema(datos, puntero: str) -> None:
    """Valida datos contra el esquema de openapi.yaml en ese puntero (JSON Schema 2020-12).

    No comprueba format (date-time, uri): los tests lo hacen a mano (guía de TK-05,
    decisión 14).
    Ejemplo: validar_esquema({"total": 0}, "/components/schemas/Pagina") lanza
    jsonschema.ValidationError: faltan pagina, por_pagina y resultados.
    """
    esquema = {"$ref": f"{URI_CONTRATO}#{puntero}"}
    Draft202012Validator(esquema, registry=_registro()).validate(datos)


def validar_contrato(respuesta, *, ruta: str, metodo: str = "get"):
    """Comprueba una respuesta del cliente de pruebas contra la operación de openapi.yaml y
    devuelve su JSON (readme, sección 4.7; punto de integración 20):

    1. el código HTTP está declarado en la operación;
    2. el Content-Type, sin parámetros, es uno de los de esa respuesta;
    3. el cuerpo cumple su esquema, con los $ref resueltos.

    Ejemplo: datos = validar_contrato(client.get("/api/v1/existencias"), ruta="/existencias")
    """
    operacion = f"/paths/{_escapar(ruta)}/{metodo}"
    codigo = str(respuesta.status_code)
    assert codigo in _nodo(operacion)["responses"], (
        f"{metodo.upper()} {ruta} no declara la respuesta {codigo} en openapi.yaml"
    )
    puntero, declarada = _ubicar(f"{operacion}/responses/{codigo}")
    tipo = respuesta["Content-Type"].split(";")[0].strip()
    assert tipo in declarada["content"], f"{codigo} de {ruta} no declara {tipo}"
    datos = json.loads(respuesta.content)
    validar_esquema(datos, f"{puntero}/content/{_escapar(tipo)}/schema")
    return datos


def validar_problema(respuesta, *, status: int, code: str) -> dict:
    """Un error que ninguna operación declara (el 405 de POST /existencias, un 500): lo valida
    contra components/schemas/Problema y devuelve su JSON."""
    assert respuesta.status_code == status
    assert respuesta["Content-Type"] == "application/problem+json"
    datos = json.loads(respuesta.content)
    validar_esquema(datos, "/components/schemas/Problema")
    assert (datos["status"], datos["code"]) == (status, code)
    return datos
