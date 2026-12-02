"""GET /api/v1/existencias (TK-05): los casos 1 a 6 y 16 de la sección 4.6, contra openapi.yaml.

Capa HTTP: URL + vista + serializer con el cliente de pruebas de Django. Cada respuesta se valida
con validar_contrato o validar_problema (pruebas.py, punto de integración 20). Los tests con datos
del mock corren como app_user (como_app_user): el cliente usa la conexión del test.

Los usuarios entran con client.force_login(), nunca con client.login() (django-axes, HB-08).

Los ids de los principios activos no son fijos entre tests (cargar_mock.sql no reajusta su
secuencia): Losartán se busca por nombre (losartan_id). Los saldos se comparan como Decimal.

Una consulta "toca existencia" si su SQL contiene "existencia" entre comillas dobles, como lo
escribe el ORM (igual que en los tests de la pantalla, TK-03).

Rojo esperado: URL = reverse("api:existencias") falla al recolectar el módulo
(NoReverseMatch: 'api' is not a registered namespace) y ningún test llega a correr.

Agregados a la guía (design, decisión 10): todos los parámetros inválidos comprueban que no se
consulta existencia y el code y el detail con el número de errores, y un q de solo espacios
equivale a omitirlo.

Cambio tk-05-ajustes-revision (revisión de f734e86):
- M1, test_demasiados_parametros_responde_400. Rojo esperado: llega 500 ERROR_INTERNO.
- M6, test_parametros_repetidos_y_enteros_con_otra_escritura y
  test_parametros_repetidos_y_enteros_invalidos. Nacen en verde: la decisión 7 de la guía se
  documenta, no cambia. Se validan con una mutación.
- M7, test_un_error_inesperado_responde_500_sin_detalles también revisa el registro. Nace en verde.
- N1, test_ninguna_respuesta_se_guarda_en_el_navegador suma un HEAD y un 405. Nace en verde.
"""

import logging
import re
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from django.conf import settings
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.catalogo.models import PrincipioActivo
from apps.inventario import selectors, services
from apps.inventario.models import Movimiento
from pruebas import validar_contrato, validar_problema

pytestmark = [pytest.mark.django_db, pytest.mark.http]
URL = reverse("api:existencias")
RUTA = "/existencias"
PANTALLA = reverse("inventario:existencias")
HTMX = {"HX-Request": "true"}
# Las 12 Existencias con saldo del mock, en el orden de la pantalla (guía, sección 3)
TODAS = [
    (1, "Aspirina Protect", 58),
    (1, "Losartán", 20),
    (1, "Omeprazol", 59),
    (1, "Paracetamol", 80),
    (101, "Atorvastatina", 1),
    (101, "Metformina", 62),
    (102, "Cozaar", 32),
    (102, "Donepezilo", 2),
    (102, "Losartán", 10),
    (103, "Eutirox", 33),
    (103, "Exelon", 3),
    (103, "Paracetamol", 14),
]


@pytest.fixture
def cliente(client, como_app_user):
    """consulta.demo (Solo lectura): los 2 grupos consultan la API (sección 4.2)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture
def losartan_id(como_app_user):
    """El id del principio activo Losartán. No es fijo: depende de qué test cargó el mock antes."""
    return PrincipioActivo.objects.get(nombre="Losartán").pk


def consultar(cliente, **parametros):
    respuesta = cliente.get(URL, parametros)
    return respuesta, validar_contrato(respuesta, ruta=RUTA)


def consultar_query(cliente, query):
    """Como consultar, con la query string ya armada (parámetros repetidos, %2B, %20)."""
    respuesta = cliente.get(f"{URL}?{query}")
    return respuesta, validar_contrato(respuesta, ruta=RUTA)


def errores_internos(caplog):
    return [x for x in caplog.records if x.getMessage() == "error_interno_api"]


def renglones(datos):
    """(entidad_id, nombre comercial, saldo) de cada renglón, con el saldo como Decimal: el JSON
    lo trae como float, y Decimal("0.30") == 0.3 es False (ADR-0010)."""
    return [
        (r["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo"])))
        for r in datos["resultados"]
    ]


def toca_existencia(captura):
    return any('"existencia"' in consulta["sql"] for consulta in captura.captured_queries)


# ---------- Sesión y permisos ----------


def test_sin_sesion_responde_401(client):
    # Caso 1; Scenario: Sin sesión (TK-05, criterio 1; HU-02) y Scenario de HU-02 "La API devuelve
    # lo mismo que la pantalla" (sin sesión, 401)
    respuesta = client.get(URL)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 401
    assert (datos["code"], datos["instance"]) == ("NO_AUTENTICADO", "/api/v1/existencias")
    assert respuesta["WWW-Authenticate"] == 'Session realm="api"'


def test_solo_lectura_consulta_todas_las_existencias_con_saldo(cliente):
    # Caso 2: el nivel de solo lectura puede consultar la API
    # Scenarios: Los 2 grupos consultan y Todas las Existencias con saldo (TK-05, criterio 2)
    respuesta, datos = consultar(cliente)
    assert respuesta.status_code == 200
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (12, 1, 20)
    assert renglones(datos) == TODAS


def test_lectura_y_escritura_tambien_consulta(client, como_app_user):
    # Scenario: Los 2 grupos consultan (TK-05, criterio 2)
    client.force_login(como_app_user.operador)
    assert client.get(URL).status_code == 200


def test_un_usuario_sin_grupo_tambien_consulta(client, como_app_user):
    # Scenario: Usuario con sesión y sin grupo (TK-05, criterio 11)
    # Decisión 16: la API pide solo sesión (IsAuthenticated); la pantalla, view_existencia
    sin_grupo = Usuario.objects.create(username="sin.grupo")
    client.force_login(sin_grupo)
    assert client.get(URL).status_code == 200
    assert client.get(PANTALLA).status_code == 403


# ---------- Filtros (casos 3 a 5) ----------


def test_por_principio_activo(cliente, losartan_id):
    # Scenario: Por principio activo (TK-05, criterio 3)
    # Caso 3 y el ejemplo "losartan" de openapi.yaml (allí, con el id 2 del mock recién cargado)
    _, datos = consultar(cliente, principio_activo_id=losartan_id)
    assert datos["total"] == 3
    assert renglones(datos) == [(1, "Losartán", 20), (102, "Cozaar", 32), (102, "Losartán", 10)]
    hogar, jose = datos["resultados"][0], datos["resultados"][1]
    assert set(hogar) == {"entidad", "medicamento", "saldo", "actualizado_en"}
    assert hogar["entidad"] == {
        "id": 1,
        "tipo": "HOGAR",
        "nombre": settings.HOGAR_NOMBRE,
        "activa": True,
    }
    assert hogar["medicamento"] == {
        "id": 2,
        "nombre_comercial": "Losartán",
        "presentacion": "tableta",
        "concentracion": "50 mg",
    }
    assert jose["entidad"] == {
        "id": 102,
        "tipo": "RESIDENTE",
        "nombre": "José Luis Ramírez Ortega",
        "activa": True,
    }


def test_la_fecha_va_en_la_hora_del_hogar(cliente, losartan_id):
    # Scenario: El saldo y la fecha (TK-05, criterio 3)
    # Decisión 14: el validador no comprueba format: date-time
    _, datos = consultar(cliente, principio_activo_id=losartan_id)
    # Control: sin renglones, el ciclo no comprobaría ninguna fecha
    assert len(datos["resultados"]) == 3
    for r in datos["resultados"]:
        assert datetime.fromisoformat(r["actualizado_en"]).utcoffset() == timedelta(hours=-6)


def test_por_entidad(cliente):
    # Caso 4; Scenario: Por Entidad y con lo agotado (TK-05, criterio 4)
    _, datos = consultar(cliente, entidad_id=103)
    assert renglones(datos) == [(103, "Eutirox", 33), (103, "Exelon", 3), (103, "Paracetamol", 14)]


def test_por_medicamento(cliente, como_app_user):
    # Requirement: Consulta de Existencias con los filtros de la pantalla (medicamento_id)
    losartan = como_app_user.med["Losartán"].pk
    _, datos = consultar(cliente, medicamento_id=losartan)
    assert renglones(datos) == [(1, "Losartán", 20), (102, "Losartán", 10)]


def test_incluir_sin_saldo(cliente):
    # Caso 5; Scenario: Por Entidad y con lo agotado (TK-05, criterio 4)
    _, datos = consultar(cliente, entidad_id=1, incluir_sin_saldo="true")
    assert datos["total"] == 5
    assert (1, "Tempra", 0) in renglones(datos)


@pytest.mark.parametrize(
    ("q", "esperado"),
    [
        # Hyzaar no aparece: no tiene Existencias
        ("losartan", [(1, "Losartán", 20), (102, "Cozaar", 32), (102, "Losartán", 10)]),
        ("ACIDO", [(1, "Aspirina Protect", 58)]),  # por "Ácido acetilsalicílico"
    ],
)
def test_busqueda_sin_mayusculas_ni_acentos(cliente, q, esperado):
    # Scenario: Búsqueda sin mayúsculas ni acentos (TK-05, criterio 5)
    _, datos = consultar(cliente, q=q)
    assert renglones(datos) == esperado


def test_un_filtro_que_no_existe_da_una_lista_vacia(cliente):
    # Scenario: Un filtro que no existe o vacío (TK-05, criterio 8); decisión 6
    respuesta, datos = consultar(cliente, entidad_id=999)
    assert respuesta.status_code == 200
    assert (datos["total"], datos["resultados"]) == (0, [])


def test_un_parametro_vacio_equivale_a_omitirlo(cliente):
    # Scenario: Un filtro que no existe o vacío (TK-05, criterio 8); decisión 7
    _, datos = consultar(cliente, q="", entidad_id="", incluir_sin_saldo="", pagina="")
    assert renglones(datos) == TODAS
    # Un q de solo espacios tampoco es una búsqueda
    _, datos = consultar(cliente, q="   ")
    assert renglones(datos) == TODAS


def test_un_parametro_desconocido_se_ignora(cliente):
    # Requirement: Consulta de Existencias con los filtros de la pantalla (uno desconocido no es
    # un error)
    _, datos = consultar(cliente, desconocido="1")
    assert renglones(datos) == TODAS


# ---------- Validación (caso 6 y los de la guía) ----------


def test_busqueda_corta_no_consulta_existencias(cliente):
    # Caso 6; Scenario: Búsqueda corta (TK-05, criterio 6)
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, q="lo")
    assert respuesta.status_code == 400
    assert (datos["code"], datos["detail"]) == (
        "VALIDACION",
        "La petición tiene 1 error de validación.",
    )
    assert datos["errores"] == [
        {
            "campo": "q",
            "codigo": "LONGITUD_INVALIDA",
            "mensaje": "La búsqueda requiere al menos 3 caracteres.",
        }
    ]
    assert not toca_existencia(consultas), [c["sql"] for c in consultas.captured_queries]
    # Control: una búsqueda válida sí la consulta, así que la captura lo detectaría
    with CaptureQueriesContext(connection) as valida:
        assert consultar(cliente, q="losartan")[0].status_code == 200
    assert toca_existencia(valida)


@pytest.mark.parametrize(
    ("parametros", "esperado"),
    [
        # 3 acentos sueltos
        ({"q": "\N{COMBINING ACUTE ACCENT}" * 3}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "x" * 101}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "abc\x00"}, {("q", "FORMATO_INVALIDO")}),
        ({"entidad_id": "abc"}, {("entidad_id", "TIPO_INVALIDO")}),
        ({"entidad_id": "0"}, {("entidad_id", "VALOR_FUERA_DE_RANGO")}),
        ({"medicamento_id": str(2**63)}, {("medicamento_id", "VALOR_FUERA_DE_RANGO")}),
        ({"principio_activo_id": "1.5"}, {("principio_activo_id", "TIPO_INVALIDO")}),
        ({"incluir_sin_saldo": "quizas"}, {("incluir_sin_saldo", "TIPO_INVALIDO")}),
        ({"pagina": "0"}, {("pagina", "VALOR_FUERA_DE_RANGO")}),
        ({"pagina": "abc"}, {("pagina", "TIPO_INVALIDO")}),
        ({"por_pagina": "500"}, {("por_pagina", "VALOR_FUERA_DE_RANGO")}),
        (
            {"entidad_id": "abc", "q": "lo", "por_pagina": "0"},
            {
                ("entidad_id", "TIPO_INVALIDO"),
                ("q", "LONGITUD_INVALIDA"),
                ("por_pagina", "VALOR_FUERA_DE_RANGO"),
            },
        ),
    ],
    ids=[
        "q-solo-acentos",
        "q-larga",
        "q-con-nulo",
        "id-texto",
        "id-cero",
        "id-mayor-que-bigint",
        "id-decimal",
        "booleano-invalido",
        "pagina-cero",
        "pagina-texto",
        "por-pagina-de-mas",
        "varios-a-la-vez",
    ],
)
def test_parametros_invalidos(cliente, parametros, esperado):
    # Scenarios: Búsqueda de solo acentos o muy larga (TK-05, criterio 6), Tipos y rangos y Varios
    # errores a la vez (TK-05, criterio 7)
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **parametros)
    assert respuesta.status_code == 400
    assert {(e["campo"], e["codigo"]) for e in datos["errores"]} == esperado
    assert len(datos["errores"]) == len(esperado)
    errores = "1 error" if len(esperado) == 1 else f"{len(esperado)} errores"
    assert (datos["code"], datos["detail"]) == (
        "VALIDACION",
        f"La petición tiene {errores} de validación.",
    )
    # El control positivo está en test_busqueda_corta_no_consulta_existencias
    assert not toca_existencia(consultas), [c["sql"] for c in consultas.captured_queries]


@pytest.mark.parametrize(
    ("query", "por_pagina"),
    [
        ("pagina=abc&pagina=1", 20),  # de un parámetro repetido vale el último
        ("por_pagina=1_0", 10),
        ("por_pagina=5.0", 5),
        ("por_pagina=%2B5", 5),  # +5
    ],
    ids=["repetido-ultimo-valido", "guion-bajo", "decimal-entero", "signo-mas"],
)
def test_parametros_repetidos_y_enteros_con_otra_escritura(cliente, query, por_pagina):
    # Scenario: Parámetros repetidos y enteros con otra escritura (TK-05, revisión de f734e86);
    # decisión 7. Nace en verde
    respuesta, datos = consultar_query(cliente, query)
    assert respuesta.status_code == 200
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (12, 1, por_pagina)
    assert renglones(datos) == TODAS[:por_pagina]


@pytest.mark.parametrize(
    ("query", "campo"),
    [
        ("pagina=1&pagina=abc", "pagina"),  # de un parámetro repetido vale el último
        ("entidad_id=%20", "entidad_id"),  # un id de solo espacios
    ],
    ids=["repetido-ultimo-invalido", "id-de-solo-espacios"],
)
def test_parametros_repetidos_y_enteros_invalidos(cliente, query, campo):
    # Scenario: Parámetros repetidos y enteros con otra escritura (TK-05, revisión de f734e86);
    # decisión 7. Nace en verde
    respuesta, datos = consultar_query(cliente, query)
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert [(e["campo"], e["codigo"]) for e in datos["errores"]] == [(campo, "TIPO_INVALIDO")]


def test_demasiados_parametros_responde_400(cliente, caplog):
    # Scenario: Demasiados parámetros (TK-05, revisión de f734e86)
    limite = settings.DATA_UPLOAD_MAX_NUMBER_FIELDS
    assert limite == 1000  # el valor por omisión de Django: los 1001 parámetros del Scenario
    de_mas = "&".join(["a=1"] * (limite + 1))
    with (
        caplog.at_level(logging.DEBUG, logger="apps.api"),
        CaptureQueriesContext(connection) as consultas,
    ):
        respuesta = cliente.get(f"{URL}?{de_mas}")
    assert respuesta.status_code == 400, respuesta.content.decode()
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert (datos["code"], datos["detail"]) == ("VALIDACION", "La petición no es válida.")
    assert "errores" not in datos
    assert "no-store" in respuesta["Cache-Control"]
    assert not toca_existencia(consultas), [c["sql"] for c in consultas.captured_queries]
    # Ningún registro de error, de ningún logger. El control de que caplog sí lo vería está en
    # test_un_error_inesperado_responde_500_sin_detalles
    assert [x for x in caplog.records if x.levelno >= logging.ERROR] == []
    # Control: con los 1000 que Django admite responde 200 y consulta existencia, así que arriba
    # falla solo por el parámetro de más
    with CaptureQueriesContext(connection) as admitida:
        respuesta, datos = consultar_query(cliente, "&".join(["a=1"] * limite))
    assert respuesta.status_code == 200
    assert renglones(datos) == TODAS
    assert toca_existencia(admitida)


# ---------- Paginación y formato ----------


def test_paginacion(cliente):
    # Scenario: Última página y una de más (TK-05, criterio 8); decisión 5
    _, datos = consultar(cliente, por_pagina=5, pagina=3)
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (12, 3, 5)
    assert renglones(datos) == TODAS[10:]
    _, datos = consultar(cliente, por_pagina=5, pagina=4)
    assert (datos["total"], datos["resultados"]) == (12, [])
    _, datos = consultar(cliente, pagina=10**20)  # no desborda el OFFSET de PostgreSQL
    assert (datos["total"], datos["resultados"]) == (12, [])


def test_los_saldos_son_numeros(cliente, como_app_user):
    # Scenario: El saldo y la fecha (TK-05, criterio 3); trampa 3: COERCE_DECIMAL_TO_STRING
    demo = como_app_user
    services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=demo.med["Omeprazol"],
        cantidad="0.5",
    )
    respuesta, datos = consultar(cliente, entidad_id=103)
    assert b'"saldo":0.5' in respuesta.content  # un número JSON, no "0.50"
    assert (103, "Omeprazol", Decimal("0.5")) in renglones(datos)


@pytest.mark.parametrize("accept", ["text/html", "application/xml", "application/problem+json"])
def test_siempre_responde_json(cliente, accept):
    # Scenario: Otro formato pedido (TK-05, criterio 12); trampa 5: ningún 406
    respuesta = cliente.get(URL, {"entidad_id": 103}, headers={"Accept": accept})
    assert (respuesta.status_code, respuesta["Content-Type"]) == (200, "application/json")


def test_format_no_cambia_el_formato(cliente):
    # Scenario: Otro formato pedido (TK-05, criterio 12)
    # Trampa 5: sin API navegable (URL_FORMAT_OVERRIDE = None)
    respuesta = cliente.get(URL, {"format": "api"})
    assert (respuesta.status_code, respuesta["Content-Type"]) == (200, "application/json")


def test_ninguna_respuesta_se_guarda_en_el_navegador(cliente):
    # Scenario: Ninguna respuesta se guarda (TK-05, criterio 12); decisión 10: también los errores
    # (la que falla por dentro está en test_un_error_inesperado_responde_500_sin_detalles)
    casos = [
        (cliente.get(URL), 200),
        (cliente.get(URL, {"q": "lo"}), 400),
        (Client().get(URL), 401),
        # Revisión de f734e86, N1
        (cliente.head(URL), 200),
        (Client().post(URL), 405),
    ]
    for respuesta, status in casos:
        assert respuesta.status_code == status
        assert "no-store" in respuesta["Cache-Control"]


def test_sin_n_mas_1(cliente):
    # Scenario: Sin N+1 (TK-05, criterio 14)
    def contar(total, **parametros):
        with CaptureQueriesContext(connection) as consultas:
            respuesta = cliente.get(URL, parametros)
        assert respuesta.status_code == 200
        assert len(respuesta.json()["resultados"]) == total
        return len(consultas)

    # Una petición previa, para que ninguna caché de la primera cuente en una sola
    contar(12)
    assert contar(1, q="atorvastatina") == contar(12)  # 1 renglón contra 12


# ---------- Solo lectura (caso 16) ----------


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete", "options"])
def test_cualquier_metodo_distinto_de_get_responde_405(metodo, como_app_user):
    # Scenario: Métodos no permitidos (TK-05, criterio 9)
    # Caso 16 y trampa 2: el 405 va antes de la sesión y del token CSRF
    antes = Movimiento.objects.count()
    for usuario in (None, como_app_user.operador):
        navegador = Client(enforce_csrf_checks=True)
        if usuario:
            navegador.force_login(usuario)
        respuesta = getattr(navegador, metodo)(URL, "{}", content_type="application/json")
        validar_problema(respuesta, status=405, code="METODO_NO_PERMITIDO")
        assert respuesta["Allow"] == "GET, HEAD"
    assert Movimiento.objects.count() == antes


def test_head_responde_como_get(cliente):
    # Scenario: HEAD (TK-05, criterio 9)
    assert cliente.head(URL).status_code == 200


# ---------- La pantalla y los errores inesperados ----------


@pytest.mark.parametrize("caso", ["residente", "principio-activo", "texto-con-agotados"])
def test_la_api_devuelve_lo_mismo_que_la_pantalla(cliente, losartan_id, caso):
    # Scenario de HU-02: La API devuelve lo mismo que la pantalla
    en_pantalla, en_api = {
        "residente": ({"entidad": 103}, {"entidad_id": 103}),
        "principio-activo": (
            {"principio_activo": losartan_id},
            {"principio_activo_id": losartan_id},
        ),
        "texto-con-agotados": (
            {"q": "paracetamol", "incluir_sin_saldo": "on"},
            {"q": "paracetamol", "incluir_sin_saldo": "true"},
        ),
    }[caso]
    vista = cliente.get(PANTALLA, en_pantalla, headers=HTMX)
    assert vista.status_code == 200
    pantalla = [
        (e.entidad_id, e.medicamento.nombre_comercial, e.saldo)
        for e in vista.context["existencias"]
    ]
    assert len(pantalla) == 3  # control: los 3 casos tienen 3 renglones en el mock
    _, datos = consultar(cliente, **en_api)
    assert renglones(datos) == pantalla  # Decimal == Decimal


def test_un_error_inesperado_responde_500_sin_detalles(cliente, monkeypatch, caplog):
    # Scenarios: Error inesperado y Ninguna respuesta se guarda (TK-05, criterio 12)
    def fallar(**argumentos):
        raise RuntimeError("detalle interno: Carmen Torres Vega")

    monkeypatch.setattr(selectors, "buscar_existencias", fallar)
    with caplog.at_level(logging.ERROR, logger="apps.api"):
        respuesta = cliente.get(URL)
    datos = validar_problema(respuesta, status=500, code="ERROR_INTERNO")
    assert "Carmen" not in respuesta.content.decode()
    assert "no-store" in respuesta["Cache-Control"]
    # Revisión de f734e86, M7: lo que sale por el manejador de apps lleva la misma referencia, el
    # tipo y la pila real, sin el mensaje
    coincidencia = re.search(r"Referencia ([0-9a-f]{6})\.", datos["detail"])
    assert coincidencia, datos["detail"]
    referencia = coincidencia.group(1)
    (registro,) = errores_internos(caplog)
    assert registro.referencia == referencia
    (consola,) = logging.getLogger("apps").handlers
    salida = consola.format(registro)
    assert f"referencia={referencia}" in salida, salida
    assert "RuntimeError" in salida, salida
    assert "apps/api/views.py" in salida, salida  # un cuadro de la vista
    assert "Carmen" not in salida, salida
