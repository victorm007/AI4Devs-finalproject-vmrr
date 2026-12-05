"""GET /api/v1/reportes/mensual (TK-08): los casos 12 a 15 y 17 de la sección 4.6, contra
openapi.yaml.

Capa HTTP, como test_views_existencias.py (TK-05): cada respuesta se valida con validar_contrato o
validar_problema (punto de integración 20) y los tests con datos del mock corren como app_user. Las
cifras de cada renglón se prueban en apps/reportes/tests/test_selectors.py: aquí, que la respuesta
lleve esas mismas.

El mes en curso es el real y el mes futuro es el del caso 17 (año 2100): la API no recibe hoy.

Rojo esperado: ImportError (cannot import name 'selectors' from 'apps.reportes') al recolectar el
módulo. Con el selector ya escrito y sin la ruta, NoReverseMatch ('reporte-mensual').
"""

import copy
import logging
import re
from datetime import datetime, timedelta
from decimal import Decimal

import jsonschema
import pytest
from django.conf import settings
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Usuario
from apps.inventario import services
from apps.inventario.models import Existencia, Movimiento
from apps.reportes import selectors
from pruebas import ejecutar_sql, validar_contrato, validar_esquema, validar_problema

pytestmark = [pytest.mark.django_db, pytest.mark.http]
URL = reverse("api:reporte-mensual")
RUTA = "/reportes/mensual"
SEPTIEMBRE = {"anio": 2026, "mes": 9}
MENSAJE_ANIO = "El año debe ser un número entero de 2020 a 2100."
MENSAJE_MES = "El mes debe ser un número entero de 1 a 12."
MENSAJE_ID = "Debe ser un número entero de 1 a 9223372036854775807."


@pytest.fixture
def cliente(client, como_app_user):
    """consulta.demo (Solo lectura): los 2 grupos consultan la API (sección 4.2)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


def consultar(cliente, **parametros):
    respuesta = cliente.get(URL, parametros)
    return respuesta, validar_contrato(respuesta, ruta=RUTA)


def de_la_entidad(datos, entidad_id):
    """{nombre del Medicamento: renglón} de una Entidad del reporte."""
    (grupo,) = [e for e in datos["entidades"] if e["entidad"]["id"] == entidad_id]
    return {r["medicamento"]["nombre_comercial"]: r for r in grupo["medicamentos"]}


def cifras(renglon):
    """Como Decimal: el JSON las trae como float (ADR-0010)."""
    return tuple(
        Decimal(str(renglon[campo]))
        for campo in (
            "saldo_inicial",
            "entradas",
            "transferencias_recibidas",
            "transferencias_enviadas",
            "bajas",
            "saldo_final",
        )
    )


def mes_de(movimiento):
    """El año y el mes de un Movimiento, en la hora del hogar: no cambian aunque cambie el mes
    mientras corre el test."""
    dia = timezone.localdate(movimiento.fecha_hora, timezone.get_default_timezone())
    return {"anio": dia.year, "mes": dia.month}


def calcula_el_reporte(captura):
    return any("movimiento" in consulta["sql"] for consulta in captura.captured_queries)


# ---------- Sesión y permisos ----------


def test_sin_sesion_responde_401(client):
    # Caso 1, en este recurso; HU-04: "sin sesión, 401"
    respuesta = client.get(URL, SEPTIEMBRE)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 401
    assert (datos["code"], datos["instance"]) == ("NO_AUTENTICADO", "/api/v1/reportes/mensual")
    assert respuesta["WWW-Authenticate"] == 'Session realm="api"'


@pytest.mark.parametrize("usuario", ["consulta.demo", "operador.demo", "sin.grupo"])
def test_con_sesion_responde_200(client, como_app_user, usuario):
    # Los 2 grupos, y también un usuario sin grupo: la API pide solo sesión (sección 4.2)
    if usuario == "sin.grupo":
        Usuario.objects.create(username=usuario)
    client.force_login(Usuario.objects.get(username=usuario))
    respuesta, datos = consultar(client, **SEPTIEMBRE)
    assert respuesta.status_code == 200
    assert len(datos["entidades"]) == 4


# ---------- Las cifras (casos 12 y 13) ----------


def test_septiembre_de_maria(cliente):
    # Caso 12; HU-04: "La API devuelve lo mismo que la pantalla"
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=101)
    maria = de_la_entidad(datos, 101)
    assert list(maria) == ["Atorvastatina", "Metformina"]
    assert cifras(maria["Atorvastatina"]) == (0, 30, 0, 0, 29, 1)
    assert cifras(maria["Metformina"]) == (0, 60, 0, 0, 58, 2)
    for r in maria.values():
        assert (r["incluye_correcciones"], r["correcciones_posteriores"]) == (False, False)


def test_octubre_de_maria_con_la_correccion(cliente):
    # Caso 13
    _, datos = consultar(cliente, anio=2026, mes=10, entidad_id=101)
    maria = de_la_entidad(datos, 101)
    metformina = maria["Metformina"]
    assert cifras(metformina) == (2, 660, 0, 0, 600, 62)
    assert metformina["bajas_por_motivo"] == {"CORRECCION": 600}
    assert metformina["incluye_correcciones"] is True
    # Con el reloj real octubre ya terminó o no, pero nadie corrigió el 24 después
    assert metformina["correcciones_posteriores"] is False
    atorvastatina = maria["Atorvastatina"]
    assert cifras(atorvastatina) == (1, 0, 0, 0, 0, 1)
    assert atorvastatina["bajas_por_motivo"] == {}
    assert atorvastatina["incluye_correcciones"] is False
    assert atorvastatina["correcciones_posteriores"] is False


def test_la_forma_exacta_de_la_respuesta(cliente):
    # ReporteMensual de openapi.yaml, campo por campo: ninguno de más (no declara
    # additionalProperties: false en todos sus objetos, así que el validador no lo vería)
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=101)
    assert set(datos) == {"anio", "mes", "desde", "hasta", "generado_en", "entidades"}
    assert (datos["anio"], datos["mes"]) == (2026, 9)
    assert (datos["desde"], datos["hasta"]) == ("2026-09-01", "2026-09-30")
    (maria,) = datos["entidades"]
    assert set(maria) == {"entidad", "medicamentos"}
    assert maria["entidad"] == {
        "id": 101,
        "tipo": "RESIDENTE",
        "nombre": "María Guadalupe Hernández López",
        "activa": True,
    }
    assert maria["medicamentos"][1] == {
        "medicamento": {
            "id": 1,
            "nombre_comercial": "Metformina",
            "presentacion": "tableta",
            "concentracion": "850 mg",
        },
        "saldo_inicial": 0,
        "entradas": 60,
        "transferencias_recibidas": 0,
        "transferencias_enviadas": 0,
        "bajas": 58,
        "bajas_por_motivo": {"CONSUMO": 58},
        "saldo_final": 2,
        "incluye_correcciones": False,
        "correcciones_posteriores": False,
    }


def test_sin_entidad_incluye_todas_en_su_orden(cliente, como_app_user):
    # HU-04: el Hogar primero y después María, José Luis y Carmen
    _, datos = consultar(cliente, **SEPTIEMBRE)
    ids = [e["entidad"]["id"] for e in datos["entidades"]]
    assert ids == [como_app_user.hogar.pk, 101, 102, 103]
    assert datos["entidades"][0]["entidad"]["nombre"] == settings.HOGAR_NOMBRE
    hogar = de_la_entidad(datos, como_app_user.hogar.pk)
    assert cifras(hogar["Paracetamol"]) == (0, 100, 0, 20, 0, 80)
    assert cifras(de_la_entidad(datos, 103)["Paracetamol"]) == (0, 0, 20, 0, 6, 14)


def test_es_el_mismo_resultado_del_selector(cliente):
    # Punto de integración 13: la pantalla (TK-09) usará este mismo selector
    _, datos = consultar(cliente, anio=2026, mes=10)
    reporte = selectors.reporte_mensual(anio=2026, mes=10)
    en_api = [
        (e["entidad"]["id"], r["medicamento"]["id"], *cifras(r))
        for e in datos["entidades"]
        for r in e["medicamentos"]
    ]
    assert en_api == [
        (
            e.entidad.pk,
            r.medicamento.pk,
            r.saldo_inicial,
            r.entradas,
            r.transferencias_recibidas,
            r.transferencias_enviadas,
            r.bajas,
            r.saldo_final,
        )
        for e in reporte.entidades
        for r in e.medicamentos
    ]
    assert len(en_api) == 12  # control


def test_el_mes_en_curso_es_el_real(cliente):
    # HU-04: "en los tests de vista, el mes en curso es el real"; su saldo final es la Existencia
    hoy = timezone.localdate()
    _, datos = consultar(cliente, anio=hoy.year, mes=hoy.month)
    en_api = {
        (e["entidad"]["id"], r["medicamento"]["id"]): Decimal(str(r["saldo_final"]))
        for e in datos["entidades"]
        for r in e["medicamentos"]
    }
    con_saldo = Existencia.objects.filter(saldo__gt=0)
    assert en_api == {(x.entidad_id, x.medicamento_id): x.saldo for x in con_saldo}
    assert len(en_api) == 12  # control


def test_un_residente_egresado(cliente):
    # HU-04: su estado va junto al nombre (activa)
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 102",
        rol="app_owner",
    )
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=102)
    assert datos["entidades"][0]["entidad"]["activa"] is False
    assert list(de_la_entidad(datos, 102)) == ["Cozaar", "Donepezilo"]


@pytest.mark.parametrize("entidad_id", [None, 101], ids=["todas", "una"])
def test_un_mes_sin_nada_da_una_lista_vacia(cliente, entidad_id):
    parametros = {"entidad_id": entidad_id} if entidad_id else {}
    respuesta, datos = consultar(cliente, anio=2026, mes=8, **parametros)
    assert (respuesta.status_code, datos["entidades"]) == (200, [])


# ---------- Formato ----------


def test_las_fechas(cliente):
    # El validador no comprueba format: las fechas, sin hora; generado_en, en la hora del hogar
    antes = timezone.now().replace(microsecond=0)
    _, datos = consultar(cliente, **SEPTIEMBRE)
    generado_en = datetime.fromisoformat(datos["generado_en"])
    assert generado_en.utcoffset() == timedelta(hours=-6)
    assert antes <= generado_en <= timezone.now()


def test_las_cantidades_son_numeros(cliente, como_app_user):
    # Un número JSON, no "0.50" (COERCE_DECIMAL_TO_STRING), también dentro de bajas_por_motivo
    demo = como_app_user
    baja = services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="0.5",
        motivo=demo.motivo["ROTURA"],
    )
    respuesta, _ = consultar(cliente, **mes_de(baja), entidad_id=103)
    assert b'"bajas":0.5' in respuesta.content
    assert b'"bajas_por_motivo":{"ROTURA":0.5}' in respuesta.content


def test_una_suma_mayor_que_el_maximo_de_una_cantidad(cliente, como_app_user):
    # Cada Movimiento admite 99999999.99, pero la suma del mes puede pasar de ahí: el contrato no le
    # pone máximo, y DRF daría un 500 si la redondeara a 10 dígitos
    demo = como_app_user
    for _ in range(2):
        entrada = services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=demo.med["Omeprazol"],
            cantidad="99999999.99",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
        ultima = services.corregir(usuario=demo.operador, movimiento=entrada)
    respuesta, datos = consultar(cliente, **mes_de(ultima), entidad_id=103)
    assert respuesta.status_code == 200, respuesta.content.decode()
    omeprazol = de_la_entidad(datos, 103)["Omeprazol"]
    assert cifras(omeprazol) == (
        0,
        Decimal("199999999.98"),
        0,
        0,
        Decimal("199999999.98"),
        0,
    )
    por_motivo = {m: Decimal(str(v)) for m, v in omeprazol["bajas_por_motivo"].items()}
    assert por_motivo == {"CORRECCION": Decimal("199999999.98")}
    # El saldo sí conserva su máximo en el contrato: es el de una Existencia
    con_saldo_enorme = copy.deepcopy(datos)
    de_la_entidad(con_saldo_enorme, 103)["Omeprazol"]["saldo_final"] = 199999999.98
    with pytest.raises(jsonschema.ValidationError) as error:
        validar_esquema(con_saldo_enorme, "/components/schemas/ReporteMensual")
    assert (error.value.absolute_path[-1], error.value.validator) == ("saldo_final", "maximum")


@pytest.mark.parametrize("accept", ["text/html", "application/problem+json"])
def test_siempre_responde_json(cliente, accept):
    respuesta = cliente.get(URL, {**SEPTIEMBRE, "format": "api"}, headers={"Accept": accept})
    assert (respuesta.status_code, respuesta["Content-Type"]) == (200, "application/json")


def test_no_pagina(cliente):
    # El reporte es completo: pagina y por_pagina son parámetros desconocidos y se ignoran
    _, completo = consultar(cliente, **SEPTIEMBRE)
    _, datos = consultar(cliente, **SEPTIEMBRE, pagina=2, por_pagina=1)
    assert datos["entidades"] == completo["entidades"]


# ---------- Validación (casos 14, 15 y 17) ----------


def test_una_entidad_que_no_existe_responde_404(cliente):
    # Caso 15. En /existencias da una lista vacía; el contrato de este recurso declara el 404
    respuesta, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=999)
    assert respuesta.status_code == 404
    assert (datos["code"], datos["detail"]) == ("NO_ENCONTRADO", "No existe la entidad 999.")


@pytest.mark.parametrize(
    "parametros",
    [{"anio": 2100, "mes": 1}, {"anio": 2100, "mes": 1, "entidad_id": 999}],
    ids=["caso-17", "gana-al-404"],
)
def test_un_mes_que_aun_no_comienza(cliente, parametros):
    # Caso 17; HU-04: el mensaje, y no se calcula el reporte
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **parametros)
    assert respuesta.status_code == 400
    assert (datos["code"], datos["detail"]) == (
        "VALIDACION",
        "La petición tiene 1 error de validación.",
    )
    assert datos["errores"] == [
        {
            "campo": "mes",
            "codigo": "VALOR_FUERA_DE_RANGO",
            "mensaje": "El mes aún no comienza.",
        }
    ]
    assert not calcula_el_reporte(consultas)
    # Control: un mes que ya comenzó sí lo calcula
    with CaptureQueriesContext(connection) as valida:
        consultar(cliente, **SEPTIEMBRE)
    assert calcula_el_reporte(valida)


def test_el_mes_que_aun_no_comienza_se_avisa_al_final(cliente):
    # El mes depende de la fecha de hoy y lo decide el selector: no va con los demás errores
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, anio=2100, mes=1, entidad_id="abc")
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert datos["errores"] == [
        {
            "campo": "entidad_id",
            "codigo": "TIPO_INVALIDO",
            "mensaje": MENSAJE_ID,
        }
    ]
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17


@pytest.mark.parametrize(
    ("parametros", "esperado"),
    [
        ({"anio": 2026, "mes": 13}, {("mes", "VALOR_FUERA_DE_RANGO", MENSAJE_MES)}),  # caso 14
        ({"anio": 2026, "mes": 0}, {("mes", "VALOR_FUERA_DE_RANGO", MENSAJE_MES)}),
        ({"anio": 2026, "mes": "nueve"}, {("mes", "TIPO_INVALIDO", MENSAJE_MES)}),
        ({"anio": 2026, "mes": "9.5"}, {("mes", "TIPO_INVALIDO", MENSAJE_MES)}),
        ({"anio": 2026}, {("mes", "CAMPO_REQUERIDO", "El mes es obligatorio.")}),
        ({"anio": 2026, "mes": ""}, {("mes", "CAMPO_REQUERIDO", "El mes es obligatorio.")}),
        ({"mes": 9}, {("anio", "CAMPO_REQUERIDO", "El año es obligatorio.")}),
        ({"anio": 2019, "mes": 9}, {("anio", "VALOR_FUERA_DE_RANGO", MENSAJE_ANIO)}),
        ({"anio": 2101, "mes": 9}, {("anio", "VALOR_FUERA_DE_RANGO", MENSAJE_ANIO)}),
        ({"anio": "9" * 1001, "mes": 9}, {("anio", "TIPO_INVALIDO", MENSAJE_ANIO)}),
        (
            {},
            {
                ("anio", "CAMPO_REQUERIDO", "El año es obligatorio."),
                ("mes", "CAMPO_REQUERIDO", "El mes es obligatorio."),
            },
        ),
    ],
    ids=[
        "mes-13",
        "mes-0",
        "mes-texto",
        "mes-decimal",
        "sin-mes",
        "mes-vacio",
        "sin-anio",
        "anio-2019",
        "anio-2101",
        "anio-muy-largo",
        "sin-nada",
    ],
)
def test_anio_y_mes_invalidos(cliente, parametros, esperado):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **parametros)
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert {(e["campo"], e["codigo"], e["mensaje"]) for e in datos["errores"]} == esperado
    assert len(datos["errores"]) == len(esperado)
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17


@pytest.mark.parametrize(
    ("entidad_id", "codigo"),
    [
        ("abc", "TIPO_INVALIDO"),
        ("0", "VALOR_FUERA_DE_RANGO"),
        (str(2**63), "VALOR_FUERA_DE_RANGO"),  # no cabe en bigint: daría un 500
    ],
)
def test_entidad_invalida(cliente, entidad_id, codigo):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=entidad_id)
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert [(e["campo"], e["codigo"], e["mensaje"]) for e in datos["errores"]] == [
        ("entidad_id", codigo, MENSAJE_ID)
    ]
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17


def test_todos_los_errores_en_una_respuesta(cliente):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, anio="abc", mes=13, entidad_id=0)
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17
    assert respuesta.status_code == 400
    assert datos["detail"] == "La petición tiene 3 errores de validación."
    # El orden de errores[] no es parte del contrato (TK-10)
    assert sorted((e["campo"], e["codigo"]) for e in datos["errores"]) == [
        ("anio", "TIPO_INVALIDO"),
        ("entidad_id", "VALOR_FUERA_DE_RANGO"),
        ("mes", "VALOR_FUERA_DE_RANGO"),
    ]


def test_entidad_vacia_o_un_parametro_desconocido_se_ignoran(cliente):
    _, todas = consultar(cliente, **SEPTIEMBRE)
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id="", hoy="2026-10-19")
    assert datos["entidades"] == todas["entidades"]
    assert len(datos["entidades"]) == 4  # control


def test_hoy_no_se_puede_pedir_por_la_api(cliente):
    # hoy es un argumento para los tests del selector, no un parámetro del contrato
    respuesta, _ = consultar(cliente, anio=2100, mes=1, hoy="2100-02-01")
    assert respuesta.status_code == 400


# ---------- Solo lectura y errores inesperados ----------


@pytest.mark.parametrize(
    "metodo", ["POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "PROPFIND"]
)
def test_cualquier_metodo_distinto_de_get_responde_405(metodo, como_app_user):
    antes = Movimiento.objects.count()
    for usuario in (None, como_app_user.operador):
        navegador = Client(enforce_csrf_checks=True)
        if usuario:
            navegador.force_login(usuario)
        respuesta = navegador.generic(metodo, URL, "{}", content_type="application/json")
        validar_problema(respuesta, status=405, code="METODO_NO_PERMITIDO")
        assert respuesta["Allow"] == "GET, HEAD"
    assert Movimiento.objects.count() == antes


def test_ninguna_respuesta_se_guarda_en_el_navegador(cliente):
    casos = [
        (cliente.get(URL, SEPTIEMBRE), 200),
        (cliente.head(URL, SEPTIEMBRE), 200),
        (cliente.get(URL), 400),
        (Client().get(URL), 401),
        (cliente.get(URL, {**SEPTIEMBRE, "entidad_id": 999}), 404),
        (Client().post(URL), 405),
    ]
    for respuesta, status in casos:
        assert respuesta.status_code == status
        assert "no-store" in respuesta["Cache-Control"]


def test_sin_n_mas_1(cliente):
    def contar(renglones, **parametros):
        with CaptureQueriesContext(connection) as consultas:
            respuesta = cliente.get(URL, {**SEPTIEMBRE, **parametros})
        assert sum(len(e["medicamentos"]) for e in respuesta.json()["entidades"]) == renglones
        return len(consultas)

    contar(12)  # una previa, para que ninguna caché de la primera cuente en una sola
    # Con una Entidad hay 1 consulta más: si existe
    assert contar(2, entidad_id=101) == contar(12) + 1


def test_un_error_inesperado_responde_500_sin_detalles(cliente, monkeypatch, caplog):
    def fallar(**argumentos):
        raise RuntimeError("detalle interno: Carmen Torres Vega")

    monkeypatch.setattr(selectors, "reporte_mensual", fallar)
    with caplog.at_level(logging.ERROR, logger="apps.api"):
        respuesta = cliente.get(URL, SEPTIEMBRE)
    datos = validar_problema(respuesta, status=500, code="ERROR_INTERNO")
    assert "Carmen" not in respuesta.content.decode()
    assert "no-store" in respuesta["Cache-Control"]
    referencia = re.search(r"Referencia ([0-9a-f]{6})\.", datos["detail"]).group(1)
    (registro,) = [x for x in caplog.records if x.getMessage() == "error_interno_api"]
    assert registro.referencia == referencia
