"""La lista de conteos por HTTP: orden, filtros en vivo, N+1 y permisos (TK-07, parte 1).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (los fixtures operador y consulta de conftest.py usan como_app_user). Al terminar
cada test, v_conciliacion_existencia queda vacía (todo_cuadra_al_terminar, leída como
app_owner, como en test_views_sin_cache.py): la lista no escribe en el inventario.

Cubre los Scenarios del delta openspec/changes/tk-07-pantallas-conteo-lectura/specs/conteos:
"Lista de conteos", "Filtros de la lista", "Filtros en vivo", "La lista sin N+1", "Usuario de
solo lectura" (la lista), "Sin sesión" y "Conteos en el menú". Lo de iniciar un conteo
(test_iniciar_*, test_permisos_de_iniciar) es de la parte 2.

Conteos del mock (sección 3.4): el 2 es del Hogar, EN_PROCESO, del 1 al 15 de octubre de 2026;
el 1 es de María (101), CERRADO, del 1 al 30 de septiembre de 2026. Los 2 los hizo
operador.demo (Jorge Salinas Pérez).

Cada conteo de la lista lleva data-test="conteo" y data-conteo="<id>", y sale 2 veces (la fila
de la tabla de escritorio y la tarjeta del celular): los nodos se agrupan por id y el orden se
toma de la primera aparición de cada uno, como en el historial de TK-04. El HTML se lee con un
árbol mínimo de html.parser (copiado de apps/inventario/tests/test_views_historial.py) y con
texto(), que reduce los espacios a uno (djLint parte las líneas largas).

Rojo esperado: NoReverseMatch ('conteos' is not a registered namespace) en cada test, porque
las rutas se resuelven dentro de los tests.

Ajustes de la revisión de db36a5b (tk-07-ajustes-revision, m2): al final del archivo.
- test_lista_capturados_y_con_diferencia: las columnas "Capturados" y "Con diferencia", con
  data-test="capturados" y data-test="con-diferencia" dentro de cada data-conteo, en la tabla y
  en la tarjeta (el conteo 2, 3 y 1; el conteo 1, 2 y 1). Rojo esperado: AssertionError de
  uno_solo (0 elementos), porque todavía no existe data-test="capturados".
- test_lista_paginada_de_20: con 21 conteos (los 2 del mock y 19 cerrados de Carmen, uno por mes
  de agosto de 2026 a febrero de 2025), la primera página tiene 20 y ?page=2, el más antiguo.
  Nace en verde: es de regresión (la vista ya pagina de 20).
"""

import calendar
from datetime import date
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.conteos import services
from apps.conteos.models import ConteoFisico
from pruebas import ejecutar_sql

pytestmark = [pytest.mark.django_db, pytest.mark.http]

HTMX = {"HX-Request": "true"}
RESTAURAR_HISTORIAL = {"HX-Request": "true", "HX-History-Restore-Request": "true"}
HOGAR = settings.HOGAR_NOMBRE
MARIA = "María Guadalupe Hernández López"
OCTUBRE_2 = "del 1 al 15 de octubre de 2026"
SEPTIEMBRE = "del 1 al 30 de septiembre de 2026"
SIN_RESULTADOS = "No hay conteos con estos filtros."
OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


# ---------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------


def url_lista() -> str:
    return reverse("conteos:lista")


def texto(respuesta) -> str:
    """El HTML con los espacios reducidos a uno (djLint parte las líneas largas)."""
    return " ".join(respuesta.content.decode().split())


def plantillas(respuesta) -> set[str]:
    return {plantilla.name for plantilla in respuesta.templates}


def siguiente(direccion):
    """La ruta y el next (decodificado) de una URL de login."""
    partes = urlsplit(direccion)
    return partes.path, parse_qs(partes.query).get("next", [None])[0]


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


def arbol(respuesta):
    analizador = _Arbol()
    analizador.feed(respuesta.content.decode())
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


def enlaces(nodo) -> dict[str, list[dict]]:
    """Los atributos de los <a> del nodo, agrupados por su texto."""
    resultado: dict[str, list[dict]] = {}
    for a in buscar(nodo, "a"):
        resultado.setdefault(texto_de(a), []).append(a["attrs"])
    return resultado


def conteos_de(respuesta) -> dict[int, list[dict]]:
    """Los nodos de cada conteo (fila de la tabla y tarjeta), por id, en orden."""
    por_id: dict[int, list[dict]] = {}
    for nodo in buscar(arbol(respuesta), data_test="conteo"):
        por_id.setdefault(int(nodo["attrs"]["data-conteo"]), []).append(nodo)
    return por_id


def ids(respuesta) -> list[int]:
    return list(conteos_de(respuesta))


def del_contexto(respuesta) -> list[int]:
    return [conteo.pk for conteo in respuesta.context["conteos"]]


def rutas_del_menu(respuesta, rotulo) -> list[str]:
    """Las rutas de los enlaces con ese texto exacto."""
    return [urlsplit(a.get("href") or "").path for a in enlaces(arbol(respuesta)).get(rotulo, [])]


# ---------------------------------------------------------------------------------------------
# Lista
# ---------------------------------------------------------------------------------------------


def test_lista_de_conteos(operador):
    # Scenario: Lista de conteos (HU-03)
    respuesta = operador.get(url_lista())
    assert respuesta.status_code == 200
    assert "conteos/lista.html" in plantillas(respuesta)
    # Del período más reciente al más antiguo: el conteo 2 antes que el 1
    assert del_contexto(respuesta) == [2, 1]
    por_id = conteos_de(respuesta)
    assert list(por_id) == [2, 1], texto(respuesta)
    esperados = {2: ("#2", HOGAR, "En proceso", OCTUBRE_2), 1: ("#1", MARIA, "Cerrado", SEPTIEMBRE)}
    for pk, (numero, entidad, estado, periodo) in esperados.items():
        for nodo in por_id[pk]:
            visible = texto_de(nodo)
            assert entidad in visible, (pk, visible)
            assert estado in visible, (pk, visible)
            assert periodo in visible, (pk, visible)
        # Quién contó (en la primera representación, como el historial de TK-04)
        primera = texto_de(por_id[pk][0])
        assert "Jorge Salinas Pérez" in primera or "operador.demo" in primera, (pk, primera)
        # El número es el enlace al detalle (al menos en una de las 2 representaciones)
        destinos = [
            urlsplit(a.get("href") or "").path
            for nodo in por_id[pk]
            for a in enlaces(nodo).get(numero, [])
        ]
        assert f"/conteos/{pk}/" in destinos, (pk, destinos)
    # El conteo cerrado no dice "En proceso", ni el abierto "Cerrado"
    assert all("En proceso" not in texto_de(nodo) for nodo in por_id[1])
    assert all("Cerrado" not in texto_de(nodo) for nodo in por_id[2])
    # Se puede filtrar por Entidad y por estado
    raiz = arbol(respuesta)
    filtros = buscar(raiz, "form", id="filtro-conteos")
    assert len(filtros) == 1, texto(respuesta)
    for campo in ("entidad", "estado"):
        assert buscar(filtros[0], name=campo), campo
    assert set(respuesta.context["form"].fields) >= {"entidad", "estado"}
    assert len(buscar(raiz, id="resultados-conteos")) == 1
    assert SIN_RESULTADOS not in texto(respuesta)


def test_lista_filtrada_por_entidad_y_estado(operador, demo):
    # Scenario: Filtros de la lista (HU-03, "Lista de conteos")
    por_maria = operador.get(url_lista(), {"entidad": demo.maria.pk})
    assert por_maria.status_code == 200
    assert del_contexto(por_maria) == [1]
    assert ids(por_maria) == [1]
    en_proceso = operador.get(url_lista(), {"estado": "EN_PROCESO"})
    assert en_proceso.status_code == 200
    assert del_contexto(en_proceso) == [2]
    assert ids(en_proceso) == [2]
    cerrados = operador.get(url_lista(), {"estado": "CERRADO"})
    assert del_contexto(cerrados) == [1]
    # Un filtro inválido se ignora: salen los 2
    for invalido in ({"entidad": "abc"}, {"entidad": "999999"}, {"estado": "BORRADOR"}):
        respuesta = operador.get(url_lista(), invalido)
        assert respuesta.status_code == 200, invalido
        assert del_contexto(respuesta) == [2, 1], invalido
        assert ids(respuesta) == [2, 1], invalido
    # Los 2 filtros a la vez, sin resultados: el aviso y ningún conteo
    vacia = operador.get(url_lista(), {"entidad": demo.hogar.pk, "estado": "CERRADO"})
    assert vacia.status_code == 200
    assert del_contexto(vacia) == []
    assert ids(vacia) == []
    assert SIN_RESULTADOS in texto(vacia)


def test_lista_con_htmx_devuelve_solo_los_resultados(operador, demo):
    # Scenario: Filtros en vivo (TK-07, descripción técnica 3)
    pagina = operador.get(url_lista())
    assert pagina.status_code == 200
    filtro = buscar(arbol(pagina), "form", id="filtro-conteos")
    assert len(filtro) == 1, texto(pagina)
    atributos = filtro[0]["attrs"]
    assert urlsplit(atributos.get("hx-get") or "").path == url_lista(), atributos
    assert atributos.get("hx-target") == "#resultados-conteos", atributos

    respuesta = operador.get(url_lista(), {"entidad": demo.maria.pk}, headers=HTMX)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert "conteos/_lista_resultados.html" in plantillas(respuesta)
    assert "conteos/lista.html" not in plantillas(respuesta)
    assert "<html" not in html
    assert 'id="filtro-conteos"' not in html
    assert ids(respuesta) == [1]

    # Al restaurar el historial del navegador, la página completa
    restaurada = operador.get(url_lista(), {"entidad": demo.maria.pk}, headers=RESTAURAR_HISTORIAL)
    html = restaurada.content.decode()
    assert restaurada.status_code == 200
    assert "conteos/lista.html" in plantillas(restaurada)
    assert "<html" in html
    assert 'id="filtro-conteos"' in html
    assert ids(restaurada) == [1]


def test_lista_sin_n_mas_1(operador, demo, django_assert_num_queries):
    # Scenario: La lista sin N+1 (TK-07, criterios de calidad)
    # Una petición previa, para que ninguna caché de la primera petición cuente en una sola
    assert operador.get(url_lista()).status_code == 200
    with CaptureQueriesContext(connection) as con_2:
        respuesta_2 = operador.get(url_lista())
    # Control: los 2 conteos del mock, y la captura sí contó las consultas
    assert del_contexto(respuesta_2) == [2, 1]
    assert len(con_2) > 0
    # 2 conteos más, de otras Entidades (uq_conteo_en_proceso: uno en proceso por Entidad)
    for entidad in (demo.carmen, demo.jose):
        services.iniciar_conteo(usuario=demo.operador, entidad=entidad, **OCTUBRE)
    with django_assert_num_queries(len(con_2)):
        respuesta_4 = operador.get(url_lista())
    # Control: los 4, cada uno en la página
    assert len(del_contexto(respuesta_4)) == 4
    assert len(ids(respuesta_4)) == 4


def test_permisos_de_la_lista(client, como_app_user):
    # Scenario: Usuario de solo lectura (HU-03): consulta.demo ve la lista, sin "Iniciar conteo"
    # Scenario: Sin sesión (ADR-0021)
    # Scenario: Conteos en el menú (TK-07, descripción técnica 6)
    consulta = Usuario.objects.get(username="consulta.demo")
    client.force_login(consulta)
    respuesta = client.get(url_lista())
    assert respuesta.status_code == 200
    assert ids(respuesta) == [2, 1]
    assert "Iniciar conteo" not in texto(respuesta)

    # "Conteos" en el menú, también en otra pantalla, para los 2 grupos
    for usuario in (consulta, como_app_user.operador):
        client.force_login(usuario)
        for pagina in (url_lista(), reverse("inventario:existencias")):
            respuesta = client.get(pagina)
            assert respuesta.status_code == 200, (usuario.username, pagina)
            assert "/conteos/" in rutas_del_menu(respuesta, "Conteos"), (usuario.username, pagina)
            assert 'href="/conteos/"' in respuesta.content.decode(), (usuario.username, pagina)

    # Con sesión y sin el permiso conteos.view_conteofisico, 403
    sin_grupo = get_user_model().objects.create_user(
        "prueba.sin.grupo", password="Prueba-sin-grupo-2026"
    )
    client.force_login(sin_grupo)
    assert client.get(url_lista()).status_code == 403

    # Sin sesión, al login con next; con HTMX, HX-Redirect
    client.logout()
    respuesta = client.get(url_lista())
    assert respuesta.status_code == 302
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", url_lista())
    respuesta = client.get(url_lista(), {"estado": "CERRADO"}, headers=HTMX)
    assert "HX-Redirect" in respuesta.headers, respuesta.headers
    assert siguiente(respuesta["HX-Redirect"]) == (
        "/accounts/login/",
        f"{url_lista()}?estado=CERRADO",
    )
    assert 'data-test="conteo"' not in respuesta.content.decode()


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión de db36a5b (tk-07-ajustes-revision)
# ---------------------------------------------------------------------------------------------


def uno_solo(encontrados: list[dict]) -> dict:
    assert len(encontrados) == 1, len(encontrados)
    return encontrados[0]


def dato(nodo, data_test: str) -> str:
    """El texto del único elemento con ese data-test dentro del nodo."""
    return texto_de(uno_solo(buscar(nodo, data_test=data_test)))


def test_lista_capturados_y_con_diferencia(operador):
    # Scenario: Capturados y con diferencia (revisión de db36a5b, m2)
    respuesta = operador.get(url_lista())
    assert respuesta.status_code == 200
    # Control: las anotaciones de listar_conteos que la plantilla debe mostrar
    anotaciones = {c.pk: (c.renglones, c.con_diferencia) for c in respuesta.context["conteos"]}
    assert anotaciones == {2: (3, 1), 1: (2, 1)}
    por_id = conteos_de(respuesta)
    assert list(por_id) == [2, 1], texto(respuesta)
    # El conteo 2: Paracetamol, Omeprazol (-1) y Aspirina Protect; el conteo 1: Metformina y
    # Atorvastatina (-1)
    esperados = {2: ("3", "1"), 1: ("2", "1")}
    for pk, (capturados, con_diferencia) in esperados.items():
        # La fila de la tabla y la tarjeta, y en las 2 dice lo mismo
        assert len(por_id[pk]) == 2, (pk, len(por_id[pk]))
        for nodo in por_id[pk]:
            assert dato(nodo, "capturados") == capturados, (pk, texto_de(nodo))
            assert dato(nodo, "con-diferencia") == con_diferencia, (pk, texto_de(nodo))


def test_lista_paginada_de_20(operador, demo):
    # Scenario: Paginación de 20 (revisión de db36a5b, m2)
    # Regresión: la vista ya pagina de 20; el test fija el requisito
    # 19 conteos más, todos de Carmen (uq_conteo_en_proceso: se cierra cada uno antes del
    # siguiente), uno por mes de agosto de 2026 hacia atrás, hasta febrero de 2025. Cada uno
    # cuenta su Eutirox (33, lo registrado: cuadra), porque un conteo sin renglones no se cierra
    eutirox = demo.med["Eutirox"]
    creados = []
    for atras in range(19):
        anio, mes = divmod(2026 * 12 + 7 - atras, 12)
        mes += 1
        conteo = services.iniciar_conteo(
            usuario=demo.operador,
            entidad=demo.carmen,
            periodo_inicio=date(anio, mes, 1),
            periodo_fin=date(anio, mes, calendar.monthrange(anio, mes)[1]),
        )
        services.capturar_renglon(conteo=conteo, medicamento=eutirox, cantidad_fisica=Decimal("33"))
        services.cerrar_conteo(conteo=conteo)
        creados.append(conteo.pk)
    # Control: 21 conteos, y el último creado es el de febrero de 2025 (el más antiguo)
    assert ConteoFisico.objects.count() == 21
    assert ConteoFisico.objects.get(pk=creados[-1]).periodo_inicio == date(2025, 2, 1)

    # La primera página: 20, del período más reciente al más antiguo
    primera = operador.get(url_lista())
    assert primera.status_code == 200
    assert del_contexto(primera) == [2, 1, *creados[:18]]
    assert ids(primera) == [2, 1, *creados[:18]]
    # La segunda: el que sobra, el más antiguo
    segunda = operador.get(url_lista(), {"page": 2})
    assert segunda.status_code == 200
    assert del_contexto(segunda) == [creados[18]]
    assert ids(segunda) == [creados[18]]
