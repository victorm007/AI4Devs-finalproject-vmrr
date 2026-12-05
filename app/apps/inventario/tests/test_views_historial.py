"""Historial de Movimientos por Entidad y corrección desde el historial, por HTTP (TK-04).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (como_app_user), porque la corrección escribe en movimiento. Los usuarios entran
con client.force_login(). Al terminar cada test, v_conciliacion_existencia queda vacía
(todo_cuadra_al_terminar, leída como app_owner, como test_integracion.py).

Movimientos del mock (sección 3.4): María (101) tiene #24, #23, #22, #16, #15, #6 y #5, del más
reciente al más antiguo; #5 es la entrada de 60 Metformina, #15 la baja de 58 por consumo, #22
la entrada errónea de 600, #23 su corrección y #24 la captura correcta. Carmen (103) tiene
Eutirox 33. El mock tiene 28 Movimientos.

Cada renglón lleva data-test="movimiento" y data-movimiento="<id>". La tabla (escritorio) y las
tarjetas (celular) están las 2 en el HTML, así que los renglones se agrupan por id y el orden se
toma de la primera aparición de cada uno.

El HTML se lee con un árbol mínimo de html.parser (arbol, buscar, texto_de), como en
test_views_movimientos.py.

Rojo esperado: NoReverseMatch ('historial' o 'correccion' is not a valid view function or
pattern name) en cada test, porque las rutas se resuelven dentro de los tests.

TK-07, parte 1 (al final del archivo): el aviso que impide corregir y el error general de la
corrección reciben el foco (pendiente 3 de TK-04; Scenarios "El aviso de 'ya corregido' recibe
el foco" y "El error general recibe el foco"). Rojo esperado: los avisos de _correccion.html
llevan role="status" y no tienen tabindex ni autofocus, y el aviso general de
_correccion_form.html no tiene role="alert", tabindex ni autofocus.
"""

from datetime import date
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.models import Q
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.entidades.models import Residente
from apps.entidades.services import registrar_residente
from apps.inventario import services
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql, saldo

pytestmark = [pytest.mark.django_db, pytest.mark.http]

HTMX = {"HX-Request": "true"}
RESTAURAR_HISTORIAL = {"HX-Request": "true", "HX-History-Restore-Request": "true"}
MOVIMIENTOS_DEL_MOCK = 28
MARIA = "María Guadalupe Hernández López"
ELIGE = "Elige un residente o el Hogar para ver sus movimientos."
YA_CORREGIDO = "Este movimiento ya fue corregido."
ES_CORRECCION = "Una corrección no se puede corregir."
CONFIRMAR = "Confirmar corrección"


@pytest.fixture
def operador(client, como_app_user):
    """operador.demo (Lectura y escritura) con sesión, y la base como app_user."""
    client.force_login(como_app_user.operador)
    return client


@pytest.fixture
def consulta(client, como_app_user):
    """consulta.demo (Solo lectura) con sesión, y la base como app_user."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    """Punto de integración 8: después de cualquier corrección, los saldos cuadran."""
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


# ---------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------


def url_historial() -> str:
    return reverse("inventario:historial")


def historial_de(entidad_id: int) -> str:
    return f"{url_historial()}?entidad={entidad_id}"


def url_correccion(pk: int) -> str:
    return reverse("inventario:correccion", kwargs={"pk": pk})


def siguiente(direccion):
    """La ruta y el next (decodificado) de una URL de login."""
    partes = urlsplit(direccion)
    return partes.path, parse_qs(partes.query).get("next", [None])[0]


def parametros(direccion):
    """La ruta y los parámetros (decodificados) de una URL."""
    partes = urlsplit(direccion)
    return partes.path, parse_qs(partes.query)


def plantillas(respuesta):
    return {plantilla.name for plantilla in respuesta.templates}


VACIAS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "source",
    "track",
    "wbr",
}


class _Arbol(HTMLParser):
    """Un árbol mínimo del HTML: cada nodo es {"tag", "attrs", "hijos"}."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = {"tag": None, "attrs": {}, "hijos": []}
        self._pila = [self.raiz]

    def handle_starttag(self, tag, attrs):
        nodo = {"tag": tag, "attrs": dict(attrs), "hijos": []}
        self._pila[-1]["hijos"].append(nodo)
        if tag not in VACIAS:
            self._pila.append(nodo)

    def handle_startendtag(self, tag, attrs):
        self._pila[-1]["hijos"].append({"tag": tag, "attrs": dict(attrs), "hijos": []})

    def handle_endtag(self, tag):
        # Cierra hasta la etiqueta abierta del mismo nombre; un cierre suelto se ignora
        for posicion in range(len(self._pila) - 1, 0, -1):
            if self._pila[posicion]["tag"] == tag:
                del self._pila[posicion:]
                return

    def handle_data(self, data):
        self._pila[-1]["hijos"].append(data)


def arbol(respuesta_o_html):
    html = (
        respuesta_o_html if isinstance(respuesta_o_html, str) else respuesta_o_html.content.decode()
    )
    analizador = _Arbol()
    analizador.feed(html)
    analizador.close()
    return analizador.raiz


def nodos(nodo):
    """Los elementos descendientes, en el orden del documento."""
    for hijo in nodo["hijos"]:
        if isinstance(hijo, dict):
            yield hijo
            yield from nodos(hijo)


def buscar(nodo, tag=None, **atributos):
    """Los descendientes con esa etiqueta y esos atributos (data_test es data-test)."""
    buscados = {nombre.replace("_", "-"): valor for nombre, valor in atributos.items()}
    return [
        n
        for n in nodos(nodo)
        if (tag is None or n["tag"] == tag)
        and all(n["attrs"].get(nombre) == valor for nombre, valor in buscados.items())
    ]


def texto_de(nodo) -> str:
    """El texto del nodo, con los espacios reducidos a uno (como textContent)."""
    partes = []

    def recorrer(actual):
        for hijo in actual["hijos"]:
            if isinstance(hijo, str):
                partes.append(hijo)
            else:
                recorrer(hijo)

    recorrer(nodo)
    return " ".join("".join(partes).split())


def visible(respuesta) -> str:
    return texto_de(arbol(respuesta))


def enlaces(nodo) -> dict[str, list[dict]]:
    """Los atributos de los <a> del nodo, agrupados por su texto."""
    resultado: dict[str, list[dict]] = {}
    for a in buscar(nodo, "a"):
        resultado.setdefault(texto_de(a), []).append(a["attrs"])
    return resultado


def renglones(respuesta) -> dict[int, list[dict]]:
    """Los nodos de cada Movimiento (fila de la tabla y tarjeta), por id, en orden."""
    por_id: dict[int, list[dict]] = {}
    for nodo in buscar(arbol(respuesta), data_test="movimiento"):
        por_id.setdefault(int(nodo["attrs"]["data-movimiento"]), []).append(nodo)
    return por_id


def ids(respuesta) -> list[int]:
    return list(renglones(respuesta))


def boton_confirmar(respuesta) -> bool:
    """Si la página ofrece el botón "Confirmar corrección" (un <button> o un submit)."""
    raiz = arbol(respuesta)
    botones = [texto_de(b) for b in buscar(raiz, "button")]
    botones += [i["attrs"].get("value") for i in buscar(raiz, "input", type="submit")]
    return CONFIRMAR in botones


def movimientos_de(entidad) -> int:
    return Movimiento.objects.filter(Q(entidad_origen=entidad) | Q(entidad_destino=entidad)).count()


def entrada_de(demo, entidad, medicamento, cantidad):
    """Una Entrada registrada con el servicio de TK-02 (como app_user)."""
    return services.registrar_entrada(
        usuario=demo.operador,
        destino=entidad,
        medicamento=medicamento,
        cantidad=Decimal(cantidad),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )


# ---------------------------------------------------------------------------------------------
# Historial
# ---------------------------------------------------------------------------------------------


def test_historial_de_maria(operador, demo):
    # Scenario: Historial de María (TK-04, descripción técnica 4)
    respuesta = operador.get(url_historial(), {"entidad": demo.maria.pk})
    assert respuesta.status_code == 200
    assert "inventario/historial.html" in plantillas(respuesta)
    por_id = renglones(respuesta)
    assert list(por_id) == [24, 23, 22, 16, 15, 6, 5]
    # La cantidad con signo: + entra, − sale (signo menos U+2212)
    for nodo in por_id[5]:
        assert "+60 dosis" in texto_de(nodo), texto_de(nodo)
    for nodo in por_id[15]:
        assert "−58 dosis" in texto_de(nodo), texto_de(nodo)
        assert "-58" not in texto_de(nodo), texto_de(nodo)
    # El detalle: quién entregó, el motivo y la nota; y quién lo registró
    entrada = texto_de(por_id[5][0])
    assert "Rosa Hernández López (hija)" in entrada, entrada
    baja = texto_de(por_id[15][0])
    assert "Consumo / administración" in baja, baja
    assert "Consumo de septiembre: 2 dosis al día del 2 al 30" in baja, baja
    assert "operador.demo" in baja or "Jorge Salinas Pérez" in baja, baja


def test_historial_filtrado_por_medicamento(operador, demo):
    # Scenario: Historial filtrado por Medicamento (TK-04, punto de integración 17)
    respuesta = operador.get(
        url_historial(), {"entidad": demo.maria.pk, "medicamento": demo.med["Metformina"].pk}
    )
    assert respuesta.status_code == 200
    assert ids(respuesta) == [24, 23, 22, 15, 5]


def test_historial_incluye_origen_y_destino(consulta, demo):
    # Scenario: Origen y destino en el historial (TK-04, punto de integración 17)
    respuesta = consulta.get(url_historial(), {"entidad": demo.carmen.pk})
    assert respuesta.status_code == 200
    carmen = ids(respuesta)
    assert 12 in carmen and 21 in carmen, carmen


def test_historial_sin_entidad_pide_elegir(operador, demo):
    # Scenario: Sin Entidad se pide elegir una (TK-04, descripción técnica 4)
    def toca_movimiento(captura):
        return any('"movimiento"' in consulta["sql"] for consulta in captura.captured_queries)

    with CaptureQueriesContext(connection) as sin_entidad:
        respuesta = operador.get(url_historial())
    assert respuesta.status_code == 200
    assert ELIGE in visible(respuesta)
    assert ids(respuesta) == []
    assert not toca_movimiento(sin_entidad), [c["sql"] for c in sin_entidad.captured_queries]
    # Control: con una Entidad sí se consulta movimiento, así que la captura lo detectaría
    with CaptureQueriesContext(connection) as con_entidad:
        assert operador.get(url_historial(), {"entidad": demo.maria.pk}).status_code == 200
    assert toca_movimiento(con_entidad)


def test_historial_con_htmx_devuelve_solo_los_resultados(operador, demo):
    # Scenario: Con HTMX, solo los resultados (TK-04, descripción técnica 4)
    respuesta = operador.get(url_historial(), {"entidad": demo.maria.pk}, headers=HTMX)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert "inventario/_historial_resultados.html" in plantillas(respuesta)
    assert "inventario/historial.html" not in plantillas(respuesta)
    assert "<html" not in html
    assert 'id="filtro-historial"' not in html
    assert ids(respuesta) == [24, 23, 22, 16, 15, 6, 5]
    titulos = buscar(arbol(respuesta), "h2", data_test="entidad-historial")
    assert [texto_de(t) for t in titulos] == [MARIA], html


def test_historial_restaurar_devuelve_la_pagina_completa(operador, demo):
    # Scenario: Restauración del historial con la página completa (TK-04, descripción técnica 4)
    respuesta = operador.get(
        url_historial(), {"entidad": demo.maria.pk}, headers=RESTAURAR_HISTORIAL
    )
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert "inventario/historial.html" in plantillas(respuesta)
    assert "<html" in html
    assert 'id="filtro-historial"' in html
    assert ids(respuesta) == [24, 23, 22, 16, 15, 6, 5]


def test_historial_sin_sesion_en_htmx_redirige_la_pagina_entera(client, datos_demo):
    # Scenario: Sesión vencida al cambiar un filtro (TK-04, descripción técnica 4)
    ruta = f"{url_historial()}?entidad=101&medicamento=1"
    respuesta = client.get(ruta, headers=HTMX)
    assert "HX-Redirect" in respuesta.headers, respuesta.headers
    # La consulta completa en next, también lo que va después del primer "&"
    assert siguiente(respuesta["HX-Redirect"]) == ("/accounts/login/", ruta)
    assert 'data-test="movimiento"' not in respuesta.content.decode()
    # Sin HTMX, la redirección normal
    respuesta = client.get(ruta)
    assert respuesta.status_code == 302
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", ruta)
    # Al restaurar el historial, también la redirección normal (HTMX no sigue un HX-Redirect
    # al restaurar; design, decisión 1)
    respuesta = client.get(ruta, headers=RESTAURAR_HISTORIAL)
    assert respuesta.status_code == 302
    assert "HX-Redirect" not in respuesta.headers
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", ruta)


def test_historial_filtro_en_vivo_y_paginacion(operador, demo):
    # Scenario: Paginación en vivo (TK-04, descripción técnica 4)
    # Requirement: Filtros del historial en vivo (hx-get, hx-target, hx-push-url y "Ver" sin
    # JavaScript)
    pagina = operador.get(url_historial(), {"entidad": demo.maria.pk})
    assert pagina.status_code == 200
    raiz = arbol(pagina)
    formularios = buscar(raiz, "form", id="filtro-historial")
    assert len(formularios) == 1, pagina.content.decode()
    filtro = formularios[0]
    assert parametros(filtro["attrs"].get("hx-get") or "")[0] == url_historial(), filtro["attrs"]
    assert filtro["attrs"].get("hx-target") == "#resultados-historial", filtro["attrs"]
    assert filtro["attrs"].get("hx-push-url") == "true", filtro["attrs"]
    ver = [
        nodo
        for noscript in buscar(filtro, "noscript")
        for nodo in buscar(noscript)
        if (nodo["tag"] == "button" and texto_de(nodo) == "Ver")
        or (nodo["tag"] == "input" and nodo["attrs"].get("value") == "Ver")
    ]
    assert ver, "Sin el botón Ver dentro de <noscript>"
    assert len(buscar(raiz, id="resultados-historial")) == 1

    # 25 Movimientos de María: las Entradas que faltan, con el servicio (como app_user)
    for _ in range(25 - movimientos_de(demo.maria)):
        entrada_de(demo, demo.maria, demo.med["Metformina"], "1")
    assert movimientos_de(demo.maria) == 25
    primera = operador.get(url_historial(), {"entidad": demo.maria.pk})
    assert primera.status_code == 200
    assert len(ids(primera)) == 20
    a_la_segunda = [
        a["attrs"]
        for a in buscar(arbol(primera), "a")
        if parametros(a["attrs"].get("hx-get") or "")[1].get("page") == ["2"]
    ]
    assert a_la_segunda, primera.content.decode()
    for atributos in a_la_segunda:
        for nombre in ("hx-get", "href"):
            ruta, valores = parametros(atributos.get(nombre) or "")
            assert ruta == url_historial(), (nombre, atributos)
            assert valores.get("entidad") == [str(demo.maria.pk)], (nombre, atributos)
            assert valores.get("page") == ["2"], (nombre, atributos)
    # La página 2, como la pide HTMX: los 5 más antiguos
    segunda = operador.get(url_historial(), {"entidad": demo.maria.pk, "page": "2"}, headers=HTMX)
    assert segunda.status_code == 200
    assert "<html" not in segunda.content.decode()
    assert ids(segunda) == [22, 16, 15, 6, 5]


def test_historial_pagina_fuera_de_rango(operador, demo):
    # Requirement: Historial de Movimientos por Entidad (paginado de 20; PaginaToleranteMixin,
    # design, decisión 9): una página fuera de rango da la última, no un 404 que HTMX no muestra
    respuesta = operador.get(url_historial(), {"entidad": demo.maria.pk, "page": "99"})
    assert respuesta.status_code == 200
    assert ids(respuesta) == [24, 23, 22, 16, 15, 6, 5]


def test_historial_sin_n_mas_1(operador, demo, django_assert_num_queries):
    # Scenario: Historial sin N+1 (TK-04, criterio 14), en la pantalla: la plantilla tampoco
    # agrega consultas por renglón. Las 2 peticiones llevan los mismos filtros (solo la
    # Entidad), para que el formulario haga las mismas consultas: la de 1 Movimiento es la de
    # una residente nueva con una sola Entrada (en el mock ninguna Entidad tiene solo 1)
    ana = registrar_residente(
        Residente(
            primer_nombre="Ana",
            primer_apellido="Ruiz",
            fecha_nacimiento=date(1940, 1, 1),
            fecha_ingreso=date(2026, 1, 1),
        )
    )
    entrada_de(demo, ana.entidad, demo.med["Paracetamol"], "5")
    # Una petición previa, para que ninguna caché de la primera petición cuente en una sola
    assert operador.get(url_historial(), {"entidad": demo.hogar.pk}).status_code == 200
    with CaptureQueriesContext(connection) as uno:
        respuesta_uno = operador.get(url_historial(), {"entidad": ana.pk})
    # Control: 1 Movimiento, y la captura sí contó las consultas
    assert len(ids(respuesta_uno)) == 1
    assert len(uno) > 0
    with django_assert_num_queries(len(uno)):
        respuesta_siete = operador.get(url_historial(), {"entidad": demo.maria.pk})
    # Control: los 7 de María, con entradas, bajas, el motivo y la corrección
    assert len(ids(respuesta_siete)) == 7


def test_historial_con_etiquetas_en_los_filtros(consulta, demo):
    # Requirement: Pantallas de Movimientos accesibles y para el celular (cada campo del
    # historial tiene su <label>)
    respuesta = consulta.get(url_historial(), {"entidad": demo.maria.pk})
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    for campo in ("entidad", "medicamento"):
        assert len(buscar(raiz, id=f"id_{campo}")) == 1, campo
        assert len(buscar(raiz, "label", **{"for": f"id_{campo}"})) == 1, campo
    # Ningún <script> sin src ni atributos on...= (ADR-0002, CSP)
    for nodo in nodos(raiz):
        if nodo["tag"] == "script":
            assert nodo["attrs"].get("src"), nodo["attrs"]
        assert not [a for a in nodo["attrs"] if a.startswith("on")], (nodo["tag"], nodo["attrs"])


def test_historial_sin_permiso_recibe_403(client, como_app_user):
    # Requirement: Historial de Movimientos por Entidad (a los 2 grupos, con view_movimiento):
    # con sesión y sin el permiso, 403
    sin_grupo = get_user_model().objects.create_user(
        "prueba.sin.grupo", password="Prueba-sin-grupo-2026"
    )
    client.force_login(sin_grupo)
    assert client.get(url_historial(), {"entidad": 101}).status_code == 403
    # Control: consulta.demo, del grupo Solo lectura, sí lo ve
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    assert client.get(url_historial(), {"entidad": 101}).status_code == 200


# ---------------------------------------------------------------------------------------------
# Marcas de corrección y "Corregir"
# ---------------------------------------------------------------------------------------------


def ofrece_corregir(nodos_del_renglon, pk) -> bool:
    """Si alguno de los nodos del renglón tiene el enlace "Corregir" a la corrección de pk (con
    o sin query: el enlace lleva volver desde tk-04-ajustes-revision-manual)."""
    destino = url_correccion(pk)
    return any(
        any(
            parametros(a.get("href") or "")[0] == destino for a in enlaces(nodo).get("Corregir", [])
        )
        for nodo in nodos_del_renglon
    )


def test_corregir_no_aparece_en_lo_ya_corregido(operador, demo):
    # Scenario: Corregir no aparece en lo ya corregido (HU-01; TK-04, criterio 7)
    respuesta = operador.get(url_historial(), {"entidad": demo.maria.pk})
    assert respuesta.status_code == 200
    por_id = renglones(respuesta)
    assert set(por_id) == {24, 23, 22, 16, 15, 6, 5}
    for nodo in por_id[23]:
        assert "Corrige #22" in texto_de(nodo), texto_de(nodo)
    for nodo in por_id[22]:
        assert "Corregido" in texto_de(nodo), texto_de(nodo)
    # Los demás no llevan marca
    for pk in (24, 16, 15, 6, 5):
        for nodo in por_id[pk]:
            assert "Corregido" not in texto_de(nodo) and "Corrige #" not in texto_de(nodo), pk
    # "Corregir" solo en los que no son una corrección ni tienen una
    assert ofrece_corregir(por_id[24], 24)
    for pk in (16, 15, 6, 5):
        assert ofrece_corregir(por_id[pk], pk), pk
    for pk in (22, 23):
        assert not ofrece_corregir(por_id[pk], pk), pk
        for nodo in por_id[pk]:
            assert "Corregir" not in enlaces(nodo), pk


def test_historial_para_solo_lectura_sin_corregir(consulta, demo):
    # Scenario: Corrección para solo lectura (HU-01; TK-04, criterio 8)
    respuesta = consulta.get(url_historial(), {"entidad": demo.maria.pk})
    assert respuesta.status_code == 200
    # Control: ve los 7 Movimientos de María
    assert ids(respuesta) == [24, 23, 22, 16, 15, 6, 5]
    assert "Corregir" not in enlaces(arbol(respuesta))
    assert "/correccion/" not in respuesta.content.decode()
    # Ni la confirmación ni el POST de la corrección
    assert consulta.get(url_correccion(24)).status_code == 403
    assert consulta.post(url_correccion(24)).status_code == 403
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


# ---------------------------------------------------------------------------------------------
# Corrección
# ---------------------------------------------------------------------------------------------


def test_correccion_de_una_captura_erronea(operador, demo):
    # Scenario: Corrección de una captura errónea (HU-01; TK-04, criterio 7)
    eutirox = demo.med["Eutirox"]
    entrada = entrada_de(demo, demo.carmen, eutirox, "300")
    assert saldo(demo.carmen, eutirox) == Decimal("333")
    confirmacion = operador.get(url_correccion(entrada.pk))
    assert confirmacion.status_code == 200
    assert (
        "Se registrará una baja de 300 dosis de Eutirox 100 mcg de Carmen Torres Vega, "
        "con motivo Corrección de un movimiento."
    ) in visible(confirmacion)
    assert boton_confirmar(confirmacion), confirmacion.content.decode()

    respuesta = operador.post(url_correccion(entrada.pk))
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.carmen.pk)
    assert saldo(demo.carmen, eutirox) == Decimal("33")
    correccion = Movimiento.objects.get(corrige_a=entrada)
    assert correccion.tipo == Movimiento.Tipo.BAJA
    assert correccion.motivo_baja.clave == "CORRECCION"
    assert correccion.cantidad == Decimal("300")
    assert correccion.entidad_origen_id == demo.carmen.pk
    assert correccion.usuario == demo.operador
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 2

    historial = operador.get(respuesta["Location"])
    assert historial.status_code == 200
    por_id = renglones(historial)
    assert {entrada.pk, correccion.pk} <= set(por_id)
    for pk in (entrada.pk, correccion.pk):
        assert not ofrece_corregir(por_id[pk], pk), pk
        for nodo in por_id[pk]:
            assert "Corregir" not in enlaces(nodo), pk
    assert f"Corrige #{entrada.pk}" in texto_de(por_id[correccion.pk][0])
    assert "Corregido" in texto_de(por_id[entrada.pk][0])


@pytest.mark.parametrize("tipo", ["baja", "transferencia"])
def test_correccion_vuelve_al_historial_del_origen(operador, demo, tipo):
    # Requirement: Corrección de un Movimiento desde el historial (al guardar vuelve al
    # historial de la Entidad del original: el origen de una Baja o de una Transferencia;
    # design, decisión 10)
    paracetamol = demo.med["Paracetamol"]
    if tipo == "baja":
        original = services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=paracetamol,
            cantidad=Decimal("1"),
            motivo=demo.motivo["CONSUMO"],
        )
    else:
        original = services.transferir(
            usuario=demo.operador,
            origen=demo.hogar,
            destino=demo.carmen,
            medicamento=paracetamol,
            cantidad=Decimal("2"),
        )
    assert operador.get(url_correccion(original.pk)).status_code == 200
    respuesta = operador.post(url_correccion(original.pk))
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.hogar.pk)
    assert Movimiento.objects.filter(corrige_a=original).count() == 1
    assert saldo(demo.hogar, paracetamol) == Decimal("80")
    assert saldo(demo.carmen, paracetamol) == Decimal("14")


def test_corregir_2_veces(operador):
    # Scenario: Corregir 2 veces (TK-04, descripción técnica 5)
    confirmacion = operador.get(url_correccion(22))
    assert confirmacion.status_code == 200
    assert YA_CORREGIDO in visible(confirmacion)
    assert not boton_confirmar(confirmacion)
    assert CONFIRMAR not in visible(confirmacion)
    respuesta = operador.post(url_correccion(22))
    assert respuesta.status_code == 200
    assert YA_CORREGIDO in visible(respuesta)
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert Movimiento.objects.filter(corrige_a_id=22).count() == 1


def test_corregir_una_correccion(operador):
    # Scenario: Corregir una corrección (TK-04, descripción técnica 5)
    confirmacion = operador.get(url_correccion(23))
    assert confirmacion.status_code == 200
    assert ES_CORRECCION in visible(confirmacion)
    assert not boton_confirmar(confirmacion)
    assert CONFIRMAR not in visible(confirmacion)
    respuesta = operador.post(url_correccion(23))
    assert respuesta.status_code == 200
    assert ES_CORRECCION in visible(respuesta)
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_corregir_una_entrada_ya_consumida(operador, demo):
    # Scenario: Corregir una entrada ya consumida (TK-04, descripción técnica 5)
    # Carmen no tiene Omeprazol: después de la Entrada de 10 y la Baja de 10 queda en 0, y la
    # baja inversa de la corrección no alcanza
    omeprazol = demo.med["Omeprazol"]
    entrada = entrada_de(demo, demo.carmen, omeprazol, "10")
    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=omeprazol,
        cantidad=Decimal("10"),
        motivo=demo.motivo["CONSUMO"],
    )
    assert saldo(demo.carmen, omeprazol) == Decimal("0")
    antes = Movimiento.objects.count()
    # Control: la confirmación sí ofrece el botón (no es una corrección ni tiene una)
    confirmacion = operador.get(url_correccion(entrada.pk))
    assert confirmacion.status_code == 200
    assert boton_confirmar(confirmacion)
    respuesta = operador.post(url_correccion(entrada.pk))
    assert respuesta.status_code == 200
    # El mensaje del servicio, arriba del formulario
    generales = respuesta.context["form"].non_field_errors()
    assert any("Existencia insuficiente" in error for error in generales), generales
    arriba = buscar(arbol(respuesta), data_test="error-formulario")
    assert arriba and "Existencia insuficiente" in texto_de(arriba[0]), respuesta.content.decode()
    assert Movimiento.objects.count() == antes
    assert saldo(demo.carmen, omeprazol) == Decimal("0")


def test_correccion_de_un_movimiento_inexistente(client, como_app_user):
    # Scenario: Corrección de un Movimiento inexistente (TK-04, descripción técnica 5)
    inexistente = 999999
    assert not Movimiento.objects.filter(pk=inexistente).exists()
    # El permiso se revisa antes de buscar el Movimiento: consulta.demo recibe 403
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    assert client.get(url_correccion(inexistente)).status_code == 403
    assert client.post(url_correccion(inexistente)).status_code == 403
    # operador.demo, que sí tiene el permiso, recibe 404
    client.force_login(como_app_user.operador)
    assert client.get(url_correccion(inexistente)).status_code == 404
    assert client.post(url_correccion(inexistente)).status_code == 404
    # Control: la ruta existe y con un Movimiento del mock responde
    assert client.get(url_correccion(24)).status_code == 200


def test_correccion_sin_sesion_va_al_login(client, datos_demo):
    # Scenario: Sin sesión, al login (TK-04, criterio 10): la corrección
    respuesta = client.get(url_correccion(24))
    assert respuesta.status_code == 302
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", url_correccion(24))
    respuesta = client.post(url_correccion(24))
    assert respuesta.status_code == 302
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    # Con HTMX, HX-Redirect al login
    respuesta = client.post(url_correccion(24), headers=HTMX)
    assert "HX-Redirect" in respuesta.headers, respuesta.headers
    assert siguiente(respuesta["HX-Redirect"]) == ("/accounts/login/", url_correccion(24))
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión manual de TK-04 (tk-04-ajustes-revision-manual)
#
# "Corregir" del historial agrega volver con la URL de la petición (con el filtro de Medicamento
# y la página), y "Cancelar" de la corrección lleva ahí si es una ruta del mismo sitio (contexto
# url_cancelar); si no, o sin volver, al historial de la Entidad del Movimiento (#24: María,
# /inventario/movimientos/?entidad=101). Confirmar no cambia: sigue yendo al historial de la
# Entidad. La nota de la corrección lleva maxlength="1000" y una de 1001 no registra nada. El
# href de "Cancelar" se lee del árbol de html.parser, que ya des-escapa los &amp;.
#
# Rojo esperado:
# - test_corregir_lleva_volver_con_el_filtro_del_historial (2 casos): el enlace "Corregir" no
#   tiene volver.
# - test_corregir_y_cancelar_vuelve_al_historial_filtrado: "Cancelar" lleva al historial de María
#   sin el filtro de Medicamento.
# - test_cancelar_de_la_correccion_con_volver: ídem.
# - test_la_nota_de_la_correccion_lleva_maxlength: el <textarea> no tiene maxlength.
# - test_correccion_con_nota_de_1001_caracteres: 302 en vez de 200 (la nota no tiene límite).
#
# Regresión (nacen en verde; su control positivo es test_cancelar_de_la_correccion_con_volver,
# que hoy falla):
# - test_correccion_sin_volver_cancelar_va_al_historial_de_maria: hoy "Cancelar" ya va ahí.
# - test_correccion_con_volver_de_otro_sitio_se_ignora: ídem (hoy volver se ignora del todo).
# - test_confirmar_la_correccion_con_volver_sigue_yendo_al_historial: ya va al historial.
#
# Ajuste de un helper anterior de TK-04 (autorizado por el usuario): ofrece_corregir comparaba el
# href de "Corregir" con la URL exacta de la corrección; ahora compara solo la ruta (con o sin
# query). Así test_corregir_no_aparece_en_lo_ya_corregido sigue exigiendo "Corregir" en #24
# (y en #16, #15, #6 y #5) y no en #22 ni #23, y "not ofrece_corregir(...)" (también en
# test_correccion_de_una_captura_erronea) vuelve a probar que falta el enlace, no que cambió el
# href. Los tests no cambian.
# ---------------------------------------------------------------------------------------------

HISTORIAL_DE_MARIA = "/inventario/movimientos/?entidad=101"
OTROS_SITIOS = [
    "https://ejemplo.invalid/",
    "//ejemplo.invalid/",
    "/\\ejemplo.invalid/",  # el navegador lo trata como //ejemplo.invalid/
    "javascript:alert(1)",
]


def href_de_cancelar(respuesta) -> str:
    """El href del único enlace "Cancelar" de la respuesta (html.parser ya des-escapa &amp;)."""
    cancelar = [a for a in buscar(arbol(respuesta), "a") if texto_de(a) == "Cancelar"]
    assert len(cancelar) == 1, respuesta.content.decode()
    return cancelar[0]["attrs"].get("href")


def con_volver(ruta: str, volver: str) -> str:
    return f"{ruta}?{urlencode({'volver': volver})}"


def historial_de_maria_con_metformina(demo) -> str:
    metformina = demo.med["Metformina"].pk
    return f"{url_historial()}?{urlencode({'entidad': demo.maria.pk, 'medicamento': metformina})}"


def enlaces_corregir(respuesta, pk) -> list[dict]:
    """Los atributos de los enlaces "Corregir" del renglón pk (tabla y tarjeta)."""
    return [a for nodo in renglones(respuesta)[pk] for a in enlaces(nodo).get("Corregir", [])]


@pytest.mark.parametrize("cabeceras", [{}, HTMX], ids=["pagina", "htmx"])
def test_corregir_lleva_volver_con_el_filtro_del_historial(operador, demo, cabeceras):
    # Scenario: Corregir lleva volver con el filtro del historial (ajustes de la revisión manual
    # de TK-04), en la página completa y en el fragmento del filtro en vivo
    metformina = demo.med["Metformina"].pk
    respuesta = operador.get(
        url_historial(), {"entidad": demo.maria.pk, "medicamento": metformina}, headers=cabeceras
    )
    assert respuesta.status_code == 200
    # Control: el historial de María filtrado por Metformina, con #24 corregible
    assert ids(respuesta) == [24, 23, 22, 15, 5]
    corregir = enlaces_corregir(respuesta, 24)
    assert corregir, respuesta.content.decode()
    for atributos in corregir:
        ruta, valores = parametros(atributos.get("href") or "")
        assert ruta == url_correccion(24), atributos
        assert len(valores.get("volver", [])) == 1, atributos
        ruta_volver, de_volver = parametros(valores["volver"][0])
        assert ruta_volver == url_historial(), valores
        assert de_volver == {"entidad": [str(demo.maria.pk)], "medicamento": [str(metformina)]}


def test_corregir_y_cancelar_vuelve_al_historial_filtrado(operador, demo):
    # Scenario: Corregir lleva volver con el filtro del historial (ajustes de la revisión manual
    # de TK-04): pulso "Corregir" en #24 y después "Cancelar"
    metformina = demo.med["Metformina"].pk
    historial = operador.get(url_historial(), {"entidad": demo.maria.pk, "medicamento": metformina})
    assert historial.status_code == 200
    corregir = enlaces_corregir(historial, 24)
    assert corregir, historial.content.decode()
    confirmacion = operador.get(corregir[0]["href"])
    assert confirmacion.status_code == 200
    # Control: es la confirmación de #24
    assert boton_confirmar(confirmacion), confirmacion.content.decode()
    ruta, valores = parametros(href_de_cancelar(confirmacion))
    assert ruta == url_historial()
    assert valores == {"entidad": [str(demo.maria.pk)], "medicamento": [str(metformina)]}


def test_cancelar_de_la_correccion_con_volver(operador, demo):
    # Requirement: Cancelar vuelve a la pantalla de origen (la Corrección, con volver)
    volver = historial_de_maria_con_metformina(demo)
    assert volver == "/inventario/movimientos/?entidad=101&medicamento=1"  # los ids del mock
    respuesta = operador.get(con_volver(url_correccion(24), volver))
    assert respuesta.status_code == 200
    assert href_de_cancelar(respuesta) == volver
    assert respuesta.context["url_cancelar"] == volver


def test_correccion_sin_volver_cancelar_va_al_historial_de_maria(operador):
    # Scenario: Sin volver, Cancelar va al destino de siempre (ajustes de la revisión manual de
    # TK-04): la Corrección de #24 lleva "Cancelar" al historial de María
    respuesta = operador.get(url_correccion(24))
    assert respuesta.status_code == 200
    assert href_de_cancelar(respuesta) == HISTORIAL_DE_MARIA


@pytest.mark.parametrize("volver", OTROS_SITIOS)
def test_correccion_con_volver_de_otro_sitio_se_ignora(operador, volver):
    # Scenario: Una URL de otro sitio se ignora (ajustes de la revisión manual de TK-04): en la
    # Corrección, "Cancelar" va al historial de la Entidad del Movimiento
    respuesta = operador.get(url_correccion(24), {"volver": volver})
    assert respuesta.status_code == 200
    assert href_de_cancelar(respuesta) == HISTORIAL_DE_MARIA
    # Ningún enlace de la página lleva a la URL de volver
    for a in buscar(arbol(respuesta), "a"):
        href = a["attrs"].get("href") or ""
        assert "ejemplo.invalid" not in href and not href.startswith("javascript:"), href


def test_confirmar_la_correccion_con_volver_sigue_yendo_al_historial(operador, demo):
    # Requirement: Cancelar vuelve a la pantalla de origen (guardar no mira volver; design,
    # decisión 4): confirmar la corrección sigue yendo al historial de la Entidad
    eutirox = demo.med["Eutirox"]
    entrada = entrada_de(demo, demo.carmen, eutirox, "300")
    volver = (
        f"{url_historial()}?{urlencode({'entidad': demo.carmen.pk, 'medicamento': eutirox.pk})}"
    )
    respuesta = operador.post(con_volver(url_correccion(entrada.pk), volver))
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.carmen.pk)
    assert Movimiento.objects.filter(corrige_a=entrada).count() == 1
    assert saldo(demo.carmen, eutirox) == Decimal("33")


def test_la_nota_de_la_correccion_lleva_maxlength(operador):
    # Scenario: El campo no deja escribir más de 1000 caracteres (ajustes de la revisión manual
    # de TK-04): la Corrección
    respuesta = operador.get(url_correccion(24))
    assert respuesta.status_code == 200
    # Control: #24 se puede corregir, así que el formulario con la nota está en la página
    assert boton_confirmar(respuesta), respuesta.content.decode()
    notas = buscar(arbol(respuesta), name="nota")
    assert len(notas) == 1, respuesta.content.decode()
    assert notas[0]["attrs"].get("maxlength") == "1000", notas[0]["attrs"]


def test_correccion_con_nota_de_1001_caracteres(operador, demo):
    # Requirement: Nota de los Movimientos de hasta 1000 caracteres (la Corrección: una nota más
    # larga marca "nota" sin registrar el Movimiento)
    eutirox = demo.med["Eutirox"]
    entrada = entrada_de(demo, demo.carmen, eutirox, "300")
    antes = Movimiento.objects.count()
    respuesta = operador.post(url_correccion(entrada.pk), {"nota": "n" * 1001})
    assert respuesta.status_code == 200
    assert "nota" in respuesta.context["form"].errors, respuesta.context["form"].errors
    assert Movimiento.objects.count() == antes
    assert not Movimiento.objects.filter(corrige_a=entrada).exists()
    assert saldo(demo.carmen, eutirox) == Decimal("333")
    # Control: con 1000 caracteres sí se registra la corrección, con la nota completa
    respuesta = operador.post(url_correccion(entrada.pk), {"nota": "n" * 1000})
    assert respuesta.status_code == 302
    assert Movimiento.objects.get(corrige_a=entrada).nota == "n" * 1000


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión adversarial de TK-04 (tk-04-ajustes-revision)
#
# M6: el aviso, el efecto y el formulario de la corrección van dentro de <div id="correccion">
# (_correccion.html), y el <form id="formulario-correccion"> apunta hx-target="#correccion" con
# hx-swap="outerHTML" (design, decisión 5). Con HTMX, un error del servicio responde ese
# fragmento con el estado actual del Movimiento: si ya tiene una corrección, "Este movimiento ya
# fue corregido." sin "Se registrará…" ni "Confirmar corrección"; guardar responde HX-Redirect.
# La carrera (otro usuario corrige entre la lectura del Movimiento y services.corregir) se
# provoca con monkeypatch de apps.inventario.services.corregir: el falso registra primero la
# corrección "del otro usuario" con el servicio real y después llama otra vez al real, que lanza
# MovimientoYaCorregido. N1: un Medicamento inválido en el filtro del historial se ignora y se
# conserva la Entidad.
#
# Rojo esperado:
# - test_la_correccion_va_dentro_de_su_contenedor: no hay <div id="correccion"> y el formulario
#   no apunta a #correccion.
# - test_correccion_ya_hecha_por_htmx_responde_el_estado_actual: el fragmento no trae el
#   div#correccion.
# - test_otro_usuario_corrigio_antes_por_htmx: el fragmento no trae el div#correccion y, con la
#   cached_property desactualizada, sigue diciendo "Se registrará…" y ofreciendo el botón.
# - test_historial_con_medicamento_invalido (2 casos): se pide elegir una Entidad, sin
#   renglones.
#
# Regresión (puede nacer en verde):
# - test_correccion_por_htmx_responde_hx_redirect: si CorreccionView ya responde HX-Redirect
#   con HTMX (como RegistrarMovimientoView), nace en verde; fija que el cambio a
#   _correccion.html no lo rompa. Su control positivo es
#   test_otro_usuario_corrigio_antes_por_htmx, que hoy falla.
# ---------------------------------------------------------------------------------------------

SE_REGISTRARA = "Se registrará"
CORRECCION_DE_CARMEN = (
    "Se registrará una baja de 300 dosis de Eutirox 100 mcg de Carmen Torres Vega, "
    "con motivo Corrección de un movimiento."
)


def elementos_de_primer_nivel(raiz) -> list[dict]:
    return [hijo for hijo in raiz["hijos"] if isinstance(hijo, dict)]


def es_fragmento_de_correccion(respuesta) -> dict:
    """El fragmento de HTMX es un solo <div id="correccion">, sin la página completa."""
    html = respuesta.content.decode()
    assert "<html" not in html, html[:200]
    primer_nivel = elementos_de_primer_nivel(arbol(respuesta))
    assert len(primer_nivel) == 1, [n["tag"] for n in primer_nivel]
    contenedor = primer_nivel[0]
    assert contenedor["tag"] == "div", contenedor["tag"]
    assert contenedor["attrs"].get("id") == "correccion", contenedor["attrs"]
    return contenedor


def uno_solo(encontrados: list[dict]) -> dict:
    assert len(encontrados) == 1, len(encontrados)
    return encontrados[0]


def test_la_correccion_va_dentro_de_su_contenedor(operador, demo):
    # Requirement: Error de la corrección con el estado actual (design, decisión 5: el aviso, el
    # efecto y el formulario dentro de <div id="correccion">, que el formulario reemplaza)
    entrada = entrada_de(demo, demo.carmen, demo.med["Eutirox"], "300")
    respuesta = operador.get(url_correccion(entrada.pk))
    assert respuesta.status_code == 200
    assert '<div id="correccion"' in respuesta.content.decode()
    raiz = arbol(respuesta)
    contenedor = uno_solo(buscar(raiz, "div", id="correccion"))
    formulario = uno_solo(buscar(contenedor, "form", id="formulario-correccion"))
    assert formulario["attrs"].get("hx-target") == "#correccion", formulario["attrs"]
    assert formulario["attrs"].get("hx-swap") == "outerHTML", formulario["attrs"]
    assert "hx-post" in formulario["attrs"], formulario["attrs"]
    # El efecto y el botón, dentro del contenedor
    assert CORRECCION_DE_CARMEN in texto_de(contenedor), texto_de(contenedor)
    assert CONFIRMAR in [texto_de(b) for b in buscar(formulario, "button")] + [
        i["attrs"].get("value") for i in buscar(formulario, "input", type="submit")
    ]


def test_correccion_ya_hecha_por_htmx_responde_el_estado_actual(operador, demo):
    # Scenario: Otro usuario corrigió antes (revisión adversarial de TK-04, M6): con la
    # Entrada ya corregida por el servicio, el envío con HTMX responde el fragmento con el aviso
    entrada = entrada_de(demo, demo.carmen, demo.med["Eutirox"], "300")
    services.corregir(usuario=demo.operador, movimiento=entrada)  # el otro usuario
    antes = Movimiento.objects.count()
    respuesta = operador.post(url_correccion(entrada.pk), headers=HTMX)
    assert respuesta.status_code == 200
    contenedor = es_fragmento_de_correccion(respuesta)
    assert YA_CORREGIDO in texto_de(contenedor), texto_de(contenedor)
    assert SE_REGISTRARA not in texto_de(contenedor), texto_de(contenedor)
    assert not boton_confirmar(respuesta), respuesta.content.decode()
    assert CONFIRMAR not in visible(respuesta)
    assert Movimiento.objects.count() == antes
    assert Movimiento.objects.filter(corrige_a=entrada).count() == 1
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("33")


def test_otro_usuario_corrigio_antes_por_htmx(operador, demo, monkeypatch):
    # Scenario: Otro usuario corrigió antes (revisión adversarial de TK-04, M6): la vista ya
    # leyó el Movimiento sin corrección cuando el otro usuario lo corrige, justo antes de que
    # ella llame a services.corregir
    eutirox = demo.med["Eutirox"]
    entrada = entrada_de(demo, demo.carmen, eutirox, "300")
    # Control: la confirmación abierta en el navegador sí ofrece el botón
    confirmacion = operador.get(url_correccion(entrada.pk))
    assert confirmacion.status_code == 200
    assert boton_confirmar(confirmacion)
    corregir_de_verdad = services.corregir
    llamadas = []

    def corregir_tras_el_otro_usuario(*args, **kwargs):
        llamadas.append(kwargs)
        corregir_de_verdad(usuario=demo.operador, movimiento=entrada)  # el otro usuario
        return corregir_de_verdad(*args, **kwargs)  # lanza MovimientoYaCorregido

    monkeypatch.setattr(services, "corregir", corregir_tras_el_otro_usuario)
    antes = Movimiento.objects.count()
    respuesta = operador.post(url_correccion(entrada.pk), headers=HTMX)
    assert respuesta.status_code == 200
    # Control: la vista sí llamó al servicio (no se quedó en su propia comprobación)
    assert len(llamadas) == 1, llamadas
    contenedor = es_fragmento_de_correccion(respuesta)
    assert YA_CORREGIDO in texto_de(contenedor), texto_de(contenedor)
    assert SE_REGISTRARA not in texto_de(contenedor), texto_de(contenedor)
    assert not boton_confirmar(respuesta), respuesta.content.decode()
    # Solo la corrección del otro usuario: la mía no se registró
    assert Movimiento.objects.count() == antes + 1
    assert Movimiento.objects.filter(corrige_a=entrada).count() == 1
    assert saldo(demo.carmen, eutirox) == Decimal("33")


def test_correccion_por_htmx_responde_hx_redirect(operador, demo):
    # Scenario: Corrección por HTMX (revisión adversarial de TK-04, M6)
    eutirox = demo.med["Eutirox"]
    entrada = entrada_de(demo, demo.carmen, eutirox, "300")
    respuesta = operador.post(url_correccion(entrada.pk), headers=HTMX)
    assert respuesta.status_code == 200  # sin 302: HTMX lo seguiría dentro del contenedor
    assert respuesta["HX-Redirect"] == historial_de(demo.carmen.pk)
    assert respuesta["HX-Redirect"] == "/inventario/movimientos/?entidad=103"
    assert Movimiento.objects.filter(corrige_a=entrada).count() == 1
    assert saldo(demo.carmen, eutirox) == Decimal("33")


@pytest.mark.parametrize("medicamento", ["abc", "99999"])
def test_historial_con_medicamento_invalido(consulta, demo, medicamento):
    # Scenario: Medicamento inválido (revisión adversarial de TK-04, N1)
    # Control: 99999 no es un Medicamento del mock (demo.med los tiene todos)
    assert 99999 not in {m.pk for m in demo.med.values()}
    respuesta = consulta.get(
        url_historial(), {"entidad": demo.maria.pk, "medicamento": medicamento}
    )
    assert respuesta.status_code == 200
    assert ELIGE not in visible(respuesta)
    assert ids(respuesta) == [24, 23, 22, 16, 15, 6, 5]
    # Se conserva la Entidad: el título es el de María
    titulos = [texto_de(t) for t in buscar(arbol(respuesta), "h2", data_test="entidad-historial")]
    assert titulos and set(titulos) == {MARIA}, respuesta.content.decode()


# ---------------------------------------------------------------------------------------------
# El foco del aviso y del error general (TK-07, parte 1; pendiente 3 de TK-04)
#
# Los 2 avisos de _correccion.html que impiden corregir (data-test="no-se-puede-corregir": "Este
# movimiento ya fue corregido." y "Una corrección no se puede corregir.") pasan de role="status"
# a role="alert", con tabindex="-1" y autofocus, para que HTMX les dé el foco tras el
# intercambio. El aviso general de _correccion_form.html (data-test="error-formulario") lleva
# role="alert", tabindex="-1" y autofocus solo si el formulario tiene únicamente errores
# generales (form.solo_errores_generales); entonces ningún campo lleva autofocus. html.parser
# deja un atributo sin valor (autofocus) con el valor None: se comprueba que la clave esté.
#
# Rojo esperado: role es "status" (o falta) y faltan tabindex y autofocus.
# ---------------------------------------------------------------------------------------------


def aviso_con_foco(nodo) -> None:
    """El nodo es un aviso que se anuncia y recibe el foco."""
    atributos = nodo["attrs"]
    assert atributos.get("role") == "alert", atributos
    assert atributos.get("tabindex") == "-1", atributos
    assert "autofocus" in atributos, atributos


@pytest.mark.parametrize(
    ("pk", "mensaje"), [(22, YA_CORREGIDO), (23, ES_CORRECCION)], ids=["ya-corregido", "correccion"]
)
def test_el_aviso_de_ya_corregido_recibe_el_foco(operador, pk, mensaje):
    # Scenario: El aviso de "ya corregido" recibe el foco (revisión acotada de e9fe4eb, menor 2);
    # el mismo trato para "Una corrección no se puede corregir."
    confirmacion = operador.get(url_correccion(pk))
    assert confirmacion.status_code == 200
    avisos = buscar(arbol(confirmacion), data_test="no-se-puede-corregir")
    assert len(avisos) == 1, confirmacion.content.decode()
    assert texto_de(avisos[0]) == mensaje, texto_de(avisos[0])
    aviso_con_foco(avisos[0])
    # Control: sin botón de confirmar, así que el aviso es lo único que se puede enfocar
    assert not boton_confirmar(confirmacion)
    # También en el fragmento que responde HTMX al intentar corregir
    respuesta = operador.post(url_correccion(pk), headers=HTMX)
    assert respuesta.status_code == 200
    contenedor = es_fragmento_de_correccion(respuesta)
    avisos = buscar(contenedor, data_test="no-se-puede-corregir")
    assert len(avisos) == 1, respuesta.content.decode()
    assert texto_de(avisos[0]) == mensaje
    aviso_con_foco(avisos[0])
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


@pytest.mark.parametrize("cabeceras", [{}, HTMX], ids=["pagina", "htmx"])
def test_el_error_general_de_la_correccion_recibe_el_foco(operador, demo, cabeceras):
    # Scenario: El error general recibe el foco (revisión acotada de e9fe4eb, menor 2): corregir
    # una entrada ya consumida (como test_corregir_una_entrada_ya_consumida)
    omeprazol = demo.med["Omeprazol"]
    entrada = entrada_de(demo, demo.carmen, omeprazol, "10")
    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=omeprazol,
        cantidad=Decimal("10"),
        motivo=demo.motivo["CONSUMO"],
    )
    antes = Movimiento.objects.count()
    respuesta = operador.post(url_correccion(entrada.pk), headers=cabeceras)
    assert respuesta.status_code == 200
    # Control: el error es general (sin campo), como en TK-04
    formulario = respuesta.context["form"]
    assert any("Existencia insuficiente" in error for error in formulario.non_field_errors())
    assert not [campo for campo in formulario.errors if campo != "__all__"], formulario.errors
    raiz = arbol(respuesta)
    arriba = buscar(raiz, data_test="error-formulario")
    assert len(arriba) == 1, respuesta.content.decode()
    assert "Existencia insuficiente" in texto_de(arriba[0]), texto_de(arriba[0])
    assert {"alert", "alert-danger"} <= set(arriba[0]["attrs"].get("class", "").split())
    aviso_con_foco(arriba[0])
    # El campo "Nota" no se lleva el foco: el aviso es el único con autofocus
    notas = buscar(raiz, name="nota")
    assert len(notas) == 1, respuesta.content.decode()
    assert "autofocus" not in notas[0]["attrs"], notas[0]["attrs"]
    con_autofocus = [n for n in nodos(raiz) if "autofocus" in n["attrs"]]
    assert con_autofocus == [arriba[0]], [n["attrs"] for n in con_autofocus]
    assert Movimiento.objects.count() == antes
    assert saldo(demo.carmen, omeprazol) == Decimal("0")
