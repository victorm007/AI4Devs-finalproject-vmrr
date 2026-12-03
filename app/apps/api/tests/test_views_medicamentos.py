"""GET /api/v1/medicamentos (TK-10): los casos 7 a 11 de la sección 4.6, contra openapi.yaml.

Capa HTTP, como test_views_existencias.py: cada respuesta se valida con validar_contrato o
validar_problema (pruebas.py, punto de integración 20), y los tests con datos corren como app_user.
Los ids de los principios activos no son fijos entre tests: se buscan por nombre.

Rojo esperado: ImportError al recolectar (no existe apps.catalogo.selectors). Con el selector y
sin la ruta, URL = reverse("api:medicamentos") da NoReverseMatch. En los 2 casos no corre ningún test.
"""

import logging
import re
from datetime import datetime, timedelta

import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.catalogo import selectors
from apps.catalogo.models import PrincipioActivo
from pruebas import ejecutar_sql, validar_contrato, validar_problema

pytestmark = [pytest.mark.django_db, pytest.mark.http]
URL = reverse("api:medicamentos")
RUTA = "/medicamentos"
TODOS = [
    "Aspirina Protect",
    "Atorvastatina",
    "Cozaar",
    "Donepezilo",
    "Eutirox",
    "Exelon",
    "Hipromelosa",
    "Hyzaar",
    "Losartán",
    "Metformina",
    "Omeprazol",
    "Paracetamol",
    "Quetiapina",
    "Tempra",
    "Ventolin",
]


@pytest.fixture
def cliente(client, como_app_user):
    """consulta.demo (Solo lectura): los 2 grupos consultan la API (sección 4.2)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


def consultar(cliente, **parametros):
    respuesta = cliente.get(URL, parametros)
    return respuesta, validar_contrato(respuesta, ruta=RUTA)


def nombres(datos):
    return [m["nombre_comercial"] for m in datos["resultados"]]


def toca_medicamento(captura):
    return any('"medicamento"' in consulta["sql"] for consulta in captura.captured_queries)


# ---------- Sesión y solo lectura ----------


def test_sin_sesion_responde_401(client):
    respuesta = client.get(URL)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 401
    assert (datos["code"], datos["instance"]) == ("NO_AUTENTICADO", "/api/v1/medicamentos")


def test_los_2_grupos_consultan(client, como_app_user):
    for usuario in ("consulta.demo", "operador.demo"):
        client.force_login(Usuario.objects.get(username=usuario))
        _, datos = consultar(client)
        assert nombres(datos) == TODOS


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete", "options"])
def test_cualquier_metodo_distinto_de_get_responde_405(metodo, como_app_user):
    for usuario in (None, como_app_user.operador):
        navegador = Client(enforce_csrf_checks=True)
        if usuario:
            navegador.force_login(usuario)
        respuesta = getattr(navegador, metodo)(URL, "{}", content_type="application/json")
        validar_problema(respuesta, status=405, code="METODO_NO_PERMITIDO")
        assert respuesta["Allow"] == "GET, HEAD"


def test_ninguna_respuesta_se_guarda_en_el_navegador(cliente):
    casos = [
        (cliente.get(URL), 200),
        (cliente.get(URL, {"q": "lo"}), 400),
        (Client().get(URL), 401),
        (cliente.head(URL), 200),
        (Client().post(URL), 405),
    ]
    for respuesta, status in casos:
        assert respuesta.status_code == status
        assert "no-store" in respuesta["Cache-Control"]


# ---------- Filtros (casos 7 a 10) ----------


def test_todo_el_catalogo_vigente(cliente):
    _, datos = consultar(cliente)
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (15, 1, 20)
    assert nombres(datos) == TODOS


@pytest.mark.parametrize(
    ("q", "esperado"),
    [
        ("losartan", ["Cozaar", "Hyzaar", "Losartán"]),  # caso 7
        ("paracetamol", ["Paracetamol", "Tempra"]),  # caso 8
        ("ACIDO", ["Aspirina Protect"]),  # caso 9
        ("ibuprofeno", []),
    ],
)
def test_busqueda_por_texto(cliente, q, esperado):
    _, datos = consultar(cliente, q=q)
    assert datos["total"] == len(esperado)
    assert nombres(datos) == esperado


def test_por_tipo(cliente):
    # Caso 10
    _, datos = consultar(cliente, tipo="ORIGINAL")
    assert datos["total"] == 7
    assert {m["tipo"] for m in datos["resultados"]} == {"ORIGINAL"}
    _, datos = consultar(cliente, tipo="GENERICO")
    assert datos["total"] == 8


def test_por_principio_activo_y_por_presentacion(cliente, como_app_user):
    losartan = PrincipioActivo.objects.get(nombre="Losartán").pk
    _, datos = consultar(cliente, principio_activo_id=losartan)
    assert nombres(datos) == ["Cozaar", "Hyzaar", "Losartán"]
    jarabe = como_app_user.med["Tempra"].presentacion_id
    _, datos = consultar(cliente, presentacion_id=jarabe)
    assert nombres(datos) == ["Tempra"]


def test_activo_da_los_vigentes_o_los_dados_de_baja(cliente):
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Tempra'", rol="app_owner"
    )
    vigentes = [n for n in TODOS if n != "Tempra"]
    # Omitido, vacío, true o 1: los vigentes. Un BooleanField sin default se leería como false
    for parametros in ({}, {"activo": ""}, {"activo": "true"}, {"activo": "1"}):
        _, datos = consultar(cliente, **parametros)
        assert nombres(datos) == vigentes
    _, datos = consultar(cliente, activo="0")
    assert nombres(datos) == ["Tempra"]
    _, datos = consultar(cliente, activo="false")
    assert nombres(datos) == ["Tempra"]
    assert datos["resultados"][0]["activo"] is False
    _, datos = consultar(cliente, activo="false", q="paracetamol")
    assert nombres(datos) == ["Tempra"]


def test_orden(cliente):
    _, datos = consultar(cliente, orden="-nombre_comercial")
    assert nombres(datos) == TODOS[::-1]
    _, datos = consultar(cliente, orden="creado_en")
    ids = [m["id"] for m in datos["resultados"]]
    assert ids == sorted(ids)  # en el mock, todos tienen la misma fecha: manda el id
    _, datos = consultar(cliente, orden="-creado_en")
    assert [m["id"] for m in datos["resultados"]] == ids[::-1]


def test_un_filtro_inexistente_da_una_lista_vacia_y_uno_vacio_no_filtra(cliente):
    for parametros in (
        {"principio_activo_id": 2**63 - 1},
        {"presentacion_id": 999},
        {"presentacion_id": 2**63 - 1},  # la columna es smallint: no da un 500
    ):
        respuesta, datos = consultar(cliente, **parametros)
        assert respuesta.status_code == 200
        assert (datos["total"], datos["resultados"]) == (0, [])
    _, datos = consultar(
        cliente, q="", tipo="", orden="", principio_activo_id="", presentacion_id="", otro="1"
    )
    assert nombres(datos) == TODOS


def test_q_acepta_hasta_100_caracteres(cliente):
    respuesta, datos = consultar(cliente, q="x" * 100)
    assert respuesta.status_code == 200
    assert datos["total"] == 0


# Scenario: Casos límite de la consulta de Medicamentos (TK-10, revisión de 2a78ed1, M4). Son de
# regresión: nacen en verde. Los que dan 400 están en test_parametros_invalidos


def test_q_de_un_espacio_equivale_a_omitirlo(cliente):
    respuesta, datos = consultar(cliente, q=" ")
    assert respuesta.status_code == 200
    assert nombres(datos) == TODOS


@pytest.mark.parametrize(
    ("consulta", "total"),
    [
        ("?tipo=GENERICO&tipo=ORIGINAL", 7),
        ("?tipo=ORIGINAL&tipo=GENERICO", 8),
        ("?activo=false&activo=true", 15),
        ("?activo=true&activo=false", 0),
    ],
)
def test_de_un_filtro_repetido_vale_el_ultimo(cliente, consulta, total):
    respuesta = cliente.get(URL + consulta)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 200
    assert (datos["total"], len(datos["resultados"])) == (total, total)


@pytest.mark.parametrize(
    ("consulta", "esperado"),
    [
        ("?orden=-nombre_comercial&orden=nombre_comercial", TODOS),
        ("?orden=nombre_comercial&orden=-nombre_comercial", TODOS[::-1]),
    ],
    ids=["ascendente", "descendente"],
)
def test_de_un_orden_repetido_vale_el_ultimo(cliente, consulta, esperado):
    respuesta = cliente.get(URL + consulta)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 200
    assert nombres(datos) == esperado


def test_activo_acepta_yes_y_no(cliente):
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Tempra'", rol="app_owner"
    )
    _, datos = consultar(cliente, activo="yes")
    assert nombres(datos) == [n for n in TODOS if n != "Tempra"]
    _, datos = consultar(cliente, activo="no")
    assert nombres(datos) == ["Tempra"]


def test_por_pagina_acepta_hasta_100(cliente):
    respuesta, datos = consultar(cliente, por_pagina=100)
    assert respuesta.status_code == 200
    assert (datos["total"], datos["por_pagina"]) == (15, 100)
    assert nombres(datos) == TODOS


def test_todos_los_filtros_a_la_vez(cliente, como_app_user):
    parametros = {
        "q": "losartan",
        "principio_activo_id": PrincipioActivo.objects.get(nombre="Losartán").pk,
        "tipo": "ORIGINAL",
        "presentacion_id": como_app_user.med["Cozaar"].presentacion_id,
        "activo": "true",
        "orden": "-nombre_comercial",
        "por_pagina": 1,
    }
    for pagina, esperado in ((1, "Hyzaar"), (2, "Cozaar")):
        respuesta, datos = consultar(cliente, **parametros, pagina=pagina)
        assert respuesta.status_code == 200
        assert datos["total"] == 2
        assert nombres(datos) == [esperado]


# ---------- La respuesta ----------


def test_la_forma_de_cada_medicamento(cliente, como_app_user):
    _, datos = consultar(cliente, q="hyzaar")
    (hyzaar,) = datos["resultados"]
    esperados = PrincipioActivo.objects.filter(nombre__in=["Losartán", "Hidroclorotiazida"])
    for campo in ("creado_en", "actualizado_en"):
        # El validador no comprueba format: date-time (guía de TK-05, decisión 14)
        assert datetime.fromisoformat(hyzaar.pop(campo)).utcoffset() == timedelta(hours=-6)
    assert hyzaar == {
        "id": como_app_user.med["Hyzaar"].pk,
        "nombre_comercial": "Hyzaar",
        "tipo": "ORIGINAL",
        "presentacion": {
            "id": como_app_user.med["Hyzaar"].presentacion_id,
            "nombre": "tableta",
        },
        "concentracion": "50 mg / 12.5 mg",
        "principios_activos": [{"id": p.pk, "nombre": p.nombre} for p in esperados.order_by("id")],
        "activo": True,
    }


def test_un_medicamento_sin_principios_activos_da_la_lista_vacia(cliente):
    # Límite aceptado (guía, decisión 9): el contrato pide al menos 1 y la base no lo impide, pero el
    # panel sí, y es la única vía de alta. Sin validar_contrato, que lo rechazaría
    ejecutar_sql(
        "DELETE FROM medicamento_principio_activo WHERE medicamento_id = "
        "(SELECT id FROM medicamento WHERE nombre_comercial = 'Tempra')",
        rol="app_owner",
    )
    respuesta = cliente.get(URL, {"q": "tempra"})
    assert respuesta.status_code == 200
    (tempra,) = respuesta.json()["resultados"]
    assert tempra["principios_activos"] == []


def test_paginacion(cliente):
    _, datos = consultar(cliente, por_pagina=10, pagina=2)
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (15, 2, 10)
    assert nombres(datos) == TODOS[10:]
    _, datos = consultar(cliente, por_pagina=10, pagina=3)
    assert (datos["total"], datos["resultados"]) == (15, [])


def test_sin_n_mas_1(cliente):
    def contar(total, **parametros):
        with CaptureQueriesContext(connection) as consultas:
            respuesta = cliente.get(URL, parametros)
        assert len(respuesta.json()["resultados"]) == total
        return len(consultas)

    contar(15)  # una petición previa, para que ninguna caché de la primera cuente en una sola
    assert contar(1, q="tempra") == contar(15)


# ---------- Validación (caso 11 y los de la guía) ----------


@pytest.mark.parametrize(
    ("parametros", "esperado"),
    [
        ({"por_pagina": "500"}, {("por_pagina", "VALOR_FUERA_DE_RANGO")}),  # caso 11
        ({"q": "lo"}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "\N{COMBINING ACUTE ACCENT}" * 3}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "x" * 101}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "x" * 101 + "\x00"}, {("q", "LONGITUD_INVALIDA")}),  # 2 fallas, 1 solo error
        ({"q": "los\x00"}, {("q", "FORMATO_INVALIDO")}),
        ({"tipo": "generico"}, {("tipo", "OPCION_INVALIDA")}),
        ({"orden": "tipo"}, {("orden", "OPCION_INVALIDA")}),
        ({"activo": "quizas"}, {("activo", "TIPO_INVALIDO")}),
        ({"principio_activo_id": "0"}, {("principio_activo_id", "VALOR_FUERA_DE_RANGO")}),
        ({"presentacion_id": "abc"}, {("presentacion_id", "TIPO_INVALIDO")}),
        # Revisión de 2a78ed1, M4: un espacio no equivale a omitirlos, y el tope de por_pagina
        ({"tipo": " "}, {("tipo", "OPCION_INVALIDA")}),
        ({"orden": " "}, {("orden", "OPCION_INVALIDA")}),
        ({"activo": " "}, {("activo", "TIPO_INVALIDO")}),
        ({"por_pagina": "101"}, {("por_pagina", "VALOR_FUERA_DE_RANGO")}),
        (
            {"q": "lo", "tipo": "X", "pagina": "0"},
            {
                ("q", "LONGITUD_INVALIDA"),
                ("tipo", "OPCION_INVALIDA"),
                ("pagina", "VALOR_FUERA_DE_RANGO"),
            },
        ),
    ],
    ids=[
        "por-pagina-de-mas",
        "q-corta",
        "q-solo-acentos",
        "q-larga",
        "q-larga-y-con-nulo",
        "q-con-nulo",
        "tipo-en-minusculas",
        "orden-por-otro-campo",
        "booleano-invalido",
        "id-cero",
        "id-texto",
        "tipo-un-espacio",
        "orden-un-espacio",
        "activo-un-espacio",
        "por-pagina-101",
        "varios-a-la-vez",
    ],
)
def test_parametros_invalidos(cliente, parametros, esperado):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **parametros)
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert {(e["campo"], e["codigo"]) for e in datos["errores"]} == esperado
    assert len(datos["errores"]) == len(esperado)
    assert not toca_medicamento(consultas), [c["sql"] for c in consultas.captured_queries]


def test_una_consulta_valida_si_toca_medicamento(cliente):
    # Control de test_parametros_invalidos: la captura lo detectaría
    with CaptureQueriesContext(connection) as consultas:
        assert consultar(cliente)[0].status_code == 200
    assert toca_medicamento(consultas)


def test_un_error_inesperado_responde_500_sin_detalles(cliente, monkeypatch, caplog):
    def fallar(**argumentos):
        raise RuntimeError("detalle interno: Carmen Torres Vega")

    monkeypatch.setattr(selectors, "buscar_medicamentos", fallar)
    with caplog.at_level(logging.ERROR, logger="apps.api"):
        respuesta = cliente.get(URL)
    datos = validar_problema(respuesta, status=500, code="ERROR_INTERNO")
    assert "Carmen" not in respuesta.content.decode()
    assert "no-store" in respuesta["Cache-Control"]
    # El registro lleva la misma referencia que la respuesta
    (registro,) = [x for x in caplog.records if x.getMessage() == "error_interno_api"]
    coincidencia = re.search(r"Referencia ([0-9a-f]{6})\.", datos["detail"])
    assert coincidencia, datos["detail"]
    assert registro.referencia == coincidencia.group(1)
