"""El helper de los tests de contrato (pruebas.py) rechaza lo que no cumple openapi.yaml.

Sin base de datos ni HTTP: respuestas armadas a mano. Si validar_contrato aceptara cualquier
cosa, todos los tests de contrato pasarían sin probar nada (riesgo del ticket).

Nacen en verde: el helper es parte de los tests (guía de TK-05, paso 2).
"""

import jsonschema
import pytest
from django.http import JsonResponse

from pruebas import validar_contrato, validar_esquema

RUTA = "/existencias"
PAGINA_VACIA = {"total": 0, "pagina": 1, "por_pagina": 20, "resultados": []}
EXISTENCIA = {
    "entidad": {"id": 1, "tipo": "HOGAR", "nombre": "Hogar Gerontológico Demo", "activa": True},
    "medicamento": {
        "id": 2,
        "nombre_comercial": "Losartán",
        "presentacion": "tableta",
        "concentracion": "50 mg",
    },
    "saldo": 20.0,
    "actualizado_en": "2026-10-02T09:00:00-06:00",
}


def test_acepta_una_respuesta_que_cumple():
    # Scenario: El validador rechaza lo que no cumple (TK-05, criterio 13): control positivo
    pagina = {**PAGINA_VACIA, "total": 1, "resultados": [EXISTENCIA]}
    assert validar_contrato(JsonResponse(pagina), ruta=RUTA) == pagina


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"pagina": 1, "por_pagina": 20, "resultados": []},
        {**PAGINA_VACIA, "por_pagina": 500},
        {**PAGINA_VACIA, "total": 1, "resultados": [{"saldo": 20.0}]},
        {**PAGINA_VACIA, "total": 1, "resultados": [{**EXISTENCIA, "saldo": "20.00"}]},
        {**PAGINA_VACIA, "total": 1, "resultados": [{**EXISTENCIA, "saldo": -1}]},
    ],
    ids=[
        "sin-total",
        "por-pagina-de-mas",
        "existencia-incompleta",
        "saldo-texto",
        "saldo-negativo",
    ],
)
def test_rechaza_un_cuerpo_que_no_cumple(cuerpo):
    with pytest.raises(jsonschema.ValidationError):
        validar_contrato(JsonResponse(cuerpo), ruta=RUTA)


def test_rechaza_un_codigo_no_declarado():
    with pytest.raises(AssertionError, match="no declara la respuesta 404"):
        validar_contrato(JsonResponse({}, status=404), ruta=RUTA)


def test_rechaza_un_content_type_no_declarado():
    # Un 400 en application/json, no en application/problem+json
    with pytest.raises(AssertionError, match="no declara application/json"):
        validar_contrato(JsonResponse({"code": "VALIDACION"}, status=400), ruta=RUTA)


def test_el_problema_exige_su_code():
    problema = {"type": "https://hogar.example/errores/x", "title": "X", "status": 400}
    with pytest.raises(jsonschema.ValidationError):
        validar_esquema(problema, "/components/schemas/Problema")  # faltan code y detail
    # Control: con los 2 que faltaban, el mismo problema cumple
    completo = {**problema, "code": "VALIDACION", "detail": "X."}
    validar_esquema(completo, "/components/schemas/Problema")
