"""El detalle de un conteo y los Movimientos del período por HTTP (TK-07, parte 1).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (los fixtures operador y consulta de conftest.py usan como_app_user). Al terminar
cada test, v_conciliacion_existencia queda vacía (todo_cuadra_al_terminar, leída como
app_owner): las pantallas no escriben en el inventario (ADR-0011, ADR-0015).

Cubre los Scenarios del delta openspec/changes/tk-07-pantallas-conteo-lectura/specs/conteos:
"Continuar un conteo en proceso y ver diferencias", "Consultar un conteo cerrado", "Revisar los
movimientos del período", "El detalle sin N+1", "Usuario de solo lectura" (el detalle), "Conteo
o Medicamento inexistente" y "Sin JavaScript en línea y con etiquetas". La captura, agregar, el
cierre y "Registrar baja" son de la parte 2 (sus tests llegan con ella).

Lo que se mira es igual en las 2 partes: #resultado-N, el contexto y la vista de solo lectura
(consulta.demo, o un conteo cerrado). Por eso test_continuar_el_conteo_2 no afirma nada del
campo de captura de operador.demo, y "Registrar baja" solo se busca como consulta.demo: en la
parte 2, operador.demo lo verá en los renglones con diferencia (revisiones de 77be9b3, mayor 1,
y de d63a608, menor 1).

Datos del mock (sección 3.4):
- Conteo 2: el Hogar, del 1 al 15 de octubre de 2026, EN_PROCESO. Renglones: Paracetamol (6)
  80/80, Omeprazol (5) 58/59 y Aspirina Protect (10) 58/58; pendientes: Losartán (2) y Tempra
  (7). La nota es "Conteo quincenal del botiquín del hogar. Faltan por contar Losartán y
  Tempra.".
- Conteo 1: María (101), del 1 al 30 de septiembre de 2026, CERRADO el 2026-09-30 a las 21:30
  (-06:00). Renglones: Metformina (1) 2/2 y Atorvastatina (9) 0/1.
- Movimientos de Omeprazol del Hogar: la entrada #2 (1 de septiembre) y la rotura #28 (5 de
  octubre, 1 dosis).

Cada renglón es un <li id="renglon-<med>" data-test="renglon" data-medicamento="<med>"> con
<div id="resultado-<med>">: "Pendiente de contar" (data-test="pendiente") o lo registrado
(data-test="registradas") y la diferencia (data-test="diferencia", "−1 · Faltante" con su clase
text-bg-*). Lo contado de la vista de solo lectura va en data-test="contadas", dentro de la
<li> y fuera de #resultado-N. El HTML se lee con un árbol mínimo de html.parser (copiado de
apps/inventario/tests/test_views_historial.py) y con texto(), que reduce los espacios a uno.

Rojo esperado: NoReverseMatch ('conteos' is not a registered namespace) en cada test, porque
las rutas se resuelven dentro de los tests. apps.conteos.views se importa dentro del test que
la usa, para que su ausencia no cambie ese rojo.
"""

from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import urlsplit

import pytest
from django.conf import settings
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.conteos import services
from apps.conteos.models import ConteoFisico
from apps.conteos.selectors import Renglon
from pruebas import ejecutar_sql

pytestmark = [pytest.mark.django_db, pytest.mark.http]

HTMX = {"HX-Request": "true"}
HOGAR = settings.HOGAR_NOMBRE
MARIA = "María Guadalupe Hernández López"
MENOS = "−"  # el signo menos de la tipografía, no el guion
FALTANTE_1 = f"{MENOS}1 · Faltante"
CUADRA = "0 · Cuadra"
PENDIENTE = "Pendiente de contar"
NOTA_CONTEO_1 = "Corte mensual de María. Falta 1 tableta de atorvastatina; se informó a la familia."
NOTA_CONTEO_2 = "Conteo quincenal del botiquín del hogar. Faltan por contar Losartán y Tempra."
SIN_MOVIMIENTOS = "No hubo movimientos de este medicamento en el período."
# Las marcas de la captura, de agregar y del cierre (parte 2), que la vista de solo lectura no
# tiene ("Agregar" no se busca sola: la palabra puede salir en otro texto)
SIN_EDICION = ('name="cantidad_fisica"', 'id="formulario-agregar"')
TEXTOS_DE_EDICION = ("¿Encontraste un medicamento", "Cerrar conteo")


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


# ---------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------


def url_detalle(pk: int) -> str:
    return reverse("conteos:detalle", kwargs={"pk": pk})


def url_movimientos(pk: int, medicamento_id: int) -> str:
    return reverse("conteos:movimientos", kwargs={"pk": pk, "medicamento_id": medicamento_id})


def texto(respuesta) -> str:
    """El HTML con los espacios reducidos a uno (djLint parte las líneas largas)."""
    return " ".join(respuesta.content.decode().split())


def plantillas(respuesta) -> set[str]:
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


def uno_solo(encontrados: list[dict]) -> dict:
    assert len(encontrados) == 1, len(encontrados)
    return encontrados[0]


def renglones(raiz) -> list[int]:
    """Los ids de Medicamento de los renglones, en el orden de la página."""
    return [int(li["attrs"]["data-medicamento"]) for li in buscar(raiz, "li", data_test="renglon")]


def renglon(raiz, medicamento_id: int) -> dict:
    """La <li> del renglón de ese Medicamento."""
    return uno_solo(
        buscar(
            raiz,
            "li",
            id=f"renglon-{medicamento_id}",
            data_test="renglon",
            data_medicamento=str(medicamento_id),
        )
    )


def resultado(raiz, medicamento_id: int) -> dict:
    """El <div id="resultado-N"> dentro de su renglón."""
    return uno_solo(buscar(renglon(raiz, medicamento_id), "div", id=f"resultado-{medicamento_id}"))


def dato(nodo, data_test: str) -> str:
    """El texto del único elemento con ese data-test dentro del nodo."""
    return texto_de(uno_solo(buscar(nodo, data_test=data_test)))


def clases(nodo) -> set[str]:
    return set((nodo["attrs"].get("class") or "").split())


def capturado(raiz, medicamento_id: int, registradas: str, diferencia: str, clase: str) -> None:
    """#resultado-N muestra lo registrado y la diferencia con su color, y no es pendiente."""
    nodo = resultado(raiz, medicamento_id)
    assert dato(nodo, "registradas") == registradas, texto_de(nodo)
    marca = uno_solo(buscar(nodo, data_test="diferencia"))
    assert texto_de(marca) == diferencia, texto_de(nodo)
    assert clase in clases(marca), marca["attrs"]
    assert not buscar(nodo, data_test="pendiente"), texto_de(nodo)


def pendiente(raiz, medicamento_id: int) -> None:
    """El renglón es un pendiente a ciegas: ni lo registrado ni la diferencia, en ningún lado."""
    nodo = resultado(raiz, medicamento_id)
    assert dato(nodo, "pendiente") == PENDIENTE, texto_de(nodo)
    li = renglon(raiz, medicamento_id)
    for marca in ("registradas", "diferencia", "contadas"):
        assert not buscar(li, data_test=marca), (medicamento_id, marca, texto_de(li))
    for palabra in ("Faltante", "Sobrante", "Cuadra"):
        assert palabra not in texto_de(li), (medicamento_id, palabra)
    colores = {"text-bg-danger", "text-bg-warning", "text-bg-success"}
    for n in nodos(li):
        assert not clases(n) & colores, (medicamento_id, n["attrs"])


def sin_edicion(respuesta) -> None:
    """Ni campos de captura, ni "Agregar", ni "Cerrar conteo"."""
    html = respuesta.content.decode()
    for marca in SIN_EDICION:
        assert marca not in html, marca
    visible = texto_de(arbol(respuesta))
    for frase in TEXTOS_DE_EDICION:
        assert frase not in visible, frase


def titulos(raiz) -> list[str]:
    return [texto_de(n) for n in nodos(raiz) if n["tag"] in ("h1", "h2")]


def movimientos_de(respuesta) -> list[int]:
    """Los ids de los Movimientos (fila de la tabla y tarjeta), sin repetir, en orden."""
    vistos: list[int] = []
    for nodo in buscar(arbol(respuesta), data_test="movimiento"):
        pk = int(nodo["attrs"]["data-movimiento"])
        if pk not in vistos:
            vistos.append(pk)
    return vistos


# ---------------------------------------------------------------------------------------------
# Detalle
# ---------------------------------------------------------------------------------------------


def test_continuar_el_conteo_2(operador, demo):
    # Scenario: Continuar un conteo en proceso y ver diferencias (HU-03)
    med = {nombre: demo.med[nombre].pk for nombre in demo.med}
    respuesta = operador.get(url_detalle(2))
    assert respuesta.status_code == 200
    assert "conteos/detalle.html" in plantillas(respuesta)
    assert respuesta.context["conteo"].pk == 2
    assert respuesta.context["url_detalle"] == "/conteos/2/"

    # El contexto: una Fila por renglón de renglones_del_conteo, en su orden. La vista se
    # importa aquí, después de la petición, para que el rojo sea el NoReverseMatch de la ruta
    from apps.conteos.views import Fila

    filas = respuesta.context["filas"]
    assert all(isinstance(fila, Fila) for fila in filas)
    assert all(isinstance(fila.renglon, Renglon) for fila in filas)
    por_nombre = {fila.renglon.medicamento.nombre_comercial: fila.renglon for fila in filas}
    assert [fila.renglon.medicamento.nombre_comercial for fila in filas] == [
        "Aspirina Protect",
        "Losartán",
        "Omeprazol",
        "Paracetamol",
        "Tempra",
    ]
    omeprazol = por_nombre["Omeprazol"]
    assert (omeprazol.cantidad_fisica, omeprazol.cantidad_sistema, omeprazol.diferencia) == (
        Decimal("58"),
        Decimal("59"),
        Decimal("-1"),
    )
    for nombre in ("Losartán", "Tempra"):
        assert por_nombre[nombre].pendiente, nombre
        assert por_nombre[nombre].cantidad_sistema is None, nombre

    # La página: un renglón por Medicamento, en el mismo orden
    raiz = arbol(respuesta)
    assert renglones(raiz) == [
        med["Aspirina Protect"],
        med["Losartán"],
        med["Omeprazol"],
        med["Paracetamol"],
        med["Tempra"],
    ]
    capturado(raiz, med["Aspirina Protect"], "58", CUADRA, "text-bg-success")
    capturado(raiz, med["Paracetamol"], "80", CUADRA, "text-bg-success")
    capturado(raiz, med["Omeprazol"], "59", FALTANTE_1, "text-bg-danger")
    pendiente(raiz, med["Losartán"])
    pendiente(raiz, med["Tempra"])

    # consulta.demo, que nunca tiene campo, ve las 58 contadas de Omeprazol en la <li>
    operador.force_login(Usuario.objects.get(username="consulta.demo"))
    solo_lectura = operador.get(url_detalle(2))
    assert solo_lectura.status_code == 200
    raiz = arbol(solo_lectura)
    li = renglon(raiz, med["Omeprazol"])
    assert dato(li, "contadas") == "58", texto_de(li)
    # Fuera de #resultado-N
    assert not buscar(resultado(raiz, med["Omeprazol"]), data_test="contadas")
    capturado(raiz, med["Omeprazol"], "59", FALTANTE_1, "text-bg-danger")


def test_el_encabezado_del_conteo_2(operador):
    # Requirement: Pantalla del detalle del conteo (el número, la Entidad, el período, el estado
    # y la nota; sin cierre mientras está en proceso)
    respuesta = operador.get(url_detalle(2))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    assert any("Conteo #2" in t and HOGAR in t for t in titulos(raiz)), titulos(raiz)
    visible = texto_de(raiz)
    assert "En proceso" in visible
    assert "del 1 al 15 de octubre de 2026" in visible
    assert dato(raiz, "nota") == NOTA_CONTEO_2
    assert "cerrado el" not in visible


def test_consultar_un_conteo_cerrado(client, como_app_user):
    # Scenario: Consultar un conteo cerrado (HU-03), con los 2 grupos
    demo = como_app_user
    metformina, atorvastatina = demo.med["Metformina"].pk, demo.med["Atorvastatina"].pk
    for usuario in (demo.operador, Usuario.objects.get(username="consulta.demo")):
        client.force_login(usuario)
        respuesta = client.get(url_detalle(1))
        assert respuesta.status_code == 200, usuario.username
        raiz = arbol(respuesta)
        # Solo lo que se encontró, por nombre: Atorvastatina y Metformina
        assert renglones(raiz) == [atorvastatina, metformina], usuario.username
        capturado(raiz, metformina, "2", CUADRA, "text-bg-success")
        capturado(raiz, atorvastatina, "1", FALTANTE_1, "text-bg-danger")
        # Lo contado, en la vista de solo lectura (un conteo cerrado lo es para todos)
        assert dato(renglon(raiz, atorvastatina), "contadas") == "0"
        assert dato(renglon(raiz, metformina), "contadas") == "2"
        assert not buscar(raiz, data_test="pendiente")
        # No hay opciones para editarlo
        sin_edicion(respuesta)
        # El encabezado: la nota y el cierre en palabras, en la hora del hogar
        assert any("Conteo #1" in t and MARIA in t for t in titulos(raiz)), titulos(raiz)
        visible = texto_de(raiz)
        assert "Cerrado" in visible
        assert "del 1 al 30 de septiembre de 2026" in visible
        assert dato(raiz, "nota") == NOTA_CONTEO_1
        assert "cerrado el 30 de septiembre de 2026 a las 21:30" in visible
    # Como consulta.demo (el último), tampoco "Registrar baja": en la parte 2, operador.demo sí
    # podrá resolver la diferencia de un conteo cerrado
    assert "Registrar baja" not in texto_de(arbol(respuesta))


def test_revisar_los_movimientos_del_periodo(operador, demo):
    # Scenario: Revisar los movimientos del período (HU-03)
    omeprazol = demo.med["Omeprazol"]
    o = omeprazol.pk
    destino = f"/conteos/2/movimientos/{o}/"
    assert url_movimientos(2, o) == destino

    # En el detalle, el renglón con diferencia lo ofrece, con HTMX, debajo del renglón
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    li = renglon(raiz, o)
    enlace = uno_solo(buscar(li, "a", data_test="ver-movimientos"))
    assert texto_de(enlace) == "Movimientos del período"
    assert enlace["attrs"].get("href") == destino, enlace["attrs"]
    assert enlace["attrs"].get("hx-get") == destino, enlace["attrs"]
    assert enlace["attrs"].get("hx-target") == f"#movimientos-{o}", enlace["attrs"]
    contenedor = uno_solo(buscar(li, "div", id=f"movimientos-{o}"))
    assert contenedor["attrs"].get("aria-live") == "polite", contenedor["attrs"]
    # Los que cuadran y los pendientes no lo ofrecen
    for nombre in ("Aspirina Protect", "Paracetamol", "Losartán", "Tempra"):
        otro = renglon(raiz, demo.med[nombre].pk)
        assert not buscar(otro, data_test="ver-movimientos"), nombre

    # La página completa
    respuesta = operador.get(destino)
    assert respuesta.status_code == 200
    assert "conteos/movimientos.html" in plantillas(respuesta)
    contexto = respuesta.context
    assert contexto["conteo"].pk == 2
    assert contexto["entidad"].pk == demo.hogar.pk
    assert contexto["medicamento"] == omeprazol
    # Solo la rotura #28; la entrada #2, del 1 de septiembre, no
    assert [m.pk for m in contexto["movimientos"]] == [28]
    assert movimientos_de(respuesta) == [28]
    assert contexto["url_historial"] == "/inventario/movimientos/?entidad=1&medicamento=5"
    assert contexto["url_historial"] == (
        f"/inventario/movimientos/?entidad={demo.hogar.pk}&medicamento={o}"
    )
    assert contexto["url_detalle"] == "/conteos/2/"
    raiz = arbol(respuesta)
    visible = texto_de(raiz)
    assert (
        f"Movimientos de {omeprazol} de {demo.hogar}, del 1 al 15 de octubre de 2026" in visible
    ), titulos(raiz)
    # La cantidad con signo: la rotura sale (U+2212)
    for nodo in buscar(raiz, data_test="movimiento", data_movimiento="28"):
        assert f"{MENOS}1" in texto_de(nodo), texto_de(nodo)
    todos = enlaces(raiz)
    historial = [urlsplit(a.get("href") or "") for a in todos.get("Ver el historial completo", [])]
    assert historial, sorted(todos)
    assert all(f"{h.path}?{h.query}" == contexto["url_historial"] for h in historial), historial
    assert "/conteos/2/" in [a.get("href") for a in todos.get("Volver al conteo", [])], sorted(
        todos
    )
    assert SIN_MOVIMIENTOS not in visible

    # Con HTMX, solo la lista
    fragmento = operador.get(destino, headers=HTMX)
    assert fragmento.status_code == 200
    assert "conteos/_movimientos.html" in plantillas(fragmento)
    assert "conteos/movimientos.html" not in plantillas(fragmento)
    assert "<html" not in fragmento.content.decode()
    assert movimientos_de(fragmento) == [28]

    # Un renglón sin Movimientos en el período: Aspirina Protect del Hogar (solo septiembre)
    sin_nada = operador.get(url_movimientos(2, demo.med["Aspirina Protect"].pk))
    assert sin_nada.status_code == 200
    assert movimientos_de(sin_nada) == []
    assert SIN_MOVIMIENTOS in texto_de(arbol(sin_nada))


def test_detalle_sin_n_mas_1(operador, demo, django_assert_num_queries):
    # Scenario: El detalle sin N+1 (TK-07, criterios de calidad)
    # Una petición previa, para que ninguna caché de la primera petición cuente en una sola
    assert operador.get(url_detalle(2)).status_code == 200
    with CaptureQueriesContext(connection) as con_5:
        respuesta_5 = operador.get(url_detalle(2))
    # Control: los 5 renglones del conteo 2, y la captura sí contó las consultas
    assert len(respuesta_5.context["filas"]) == 5
    assert len(con_5) > 0
    # Un sexto renglón, con el servicio de TK-06: Ventolin, que el Hogar no tiene (un sobrante,
    # con diferencia, así que también ofrece "Movimientos del período"). El conteo no escribe en
    # existencia ni en movimiento, así que la conciliación sigue vacía
    services.capturar_renglon(
        conteo=ConteoFisico.objects.get(pk=2),
        medicamento=demo.med["Ventolin"],
        cantidad_fisica=Decimal("2"),
    )
    with django_assert_num_queries(len(con_5)):
        respuesta_6 = operador.get(url_detalle(2))
    # Control: los 6, cada uno en la página
    assert len(respuesta_6.context["filas"]) == 6
    assert len(renglones(arbol(respuesta_6))) == 6


def test_solo_lectura_ve_el_conteo(consulta, demo):
    # Scenario: Usuario de solo lectura (HU-03), parte 1: ve las diferencias, sin cambiar nada
    respuesta = consulta.get(url_detalle(2))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    omeprazol = demo.med["Omeprazol"].pk
    capturado(raiz, omeprazol, "59", FALTANTE_1, "text-bg-danger")
    assert dato(renglon(raiz, omeprazol), "contadas") == "58"
    sin_edicion(respuesta)
    visible = texto_de(raiz)
    assert "Registrar baja" not in visible
    assert "Iniciar conteo" not in visible
    # Ve los Movimientos del período: tiene inventario.view_movimiento
    assert buscar(renglon(raiz, omeprazol), data_test="ver-movimientos")
    assert consulta.get(url_movimientos(2, omeprazol)).status_code == 200


def test_conteo_inexistente(client, como_app_user):
    # Scenario: Conteo o Medicamento inexistente (ADR-0021)
    demo = como_app_user
    omeprazol = demo.med["Omeprazol"].pk
    assert not ConteoFisico.objects.filter(pk=999).exists()
    assert 999 not in {m.pk for m in demo.med.values()}
    for usuario in (demo.operador, Usuario.objects.get(username="consulta.demo")):
        client.force_login(usuario)
        # Control: las rutas existen y con los datos del mock responden
        assert client.get(url_detalle(2)).status_code == 200, usuario.username
        assert client.get(url_movimientos(2, omeprazol)).status_code == 200, usuario.username
        assert client.get(url_detalle(999)).status_code == 404, usuario.username
        assert client.get(url_movimientos(999, omeprazol)).status_code == 404, usuario.username
        assert client.get(url_movimientos(2, 999)).status_code == 404, usuario.username


# La parte 2 agrega aquí iniciar y la confirmación del cierre
PANTALLAS_SIN_SCRIPTS = [
    ("conteos:lista", {}),
    ("conteos:detalle", {"pk": 2}),
    ("conteos:movimientos", {"pk": 2, "medicamento_id": 5}),
]
IDS_SIN_SCRIPTS = ["lista", "detalle", "movimientos-del-periodo"]
NO_SON_CAMPOS = {"hidden", "submit", "button", "reset", "image"}


@pytest.mark.parametrize(("nombre", "kwargs"), PANTALLAS_SIN_SCRIPTS, ids=IDS_SIN_SCRIPTS)
def test_sin_javascript_en_linea_y_con_labels(operador, nombre, kwargs):
    # Scenario: Sin JavaScript en línea y con etiquetas (ADR-0002)
    respuesta = operador.get(reverse(nombre, kwargs=kwargs))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    todos = list(nodos(raiz))
    # Control: es la página completa, con la barra de base.html
    assert any(n["tag"] == "html" for n in todos)
    for nodo in todos:
        if nodo["tag"] == "script":
            assert nodo["attrs"].get("src"), nodo["attrs"]
        assert nodo["tag"] != "style", "un <style> en línea"
        assert "style" not in nodo["attrs"], (nodo["tag"], nodo["attrs"])
        assert not [a for a in nodo["attrs"] if a.startswith("on")], (nodo["tag"], nodo["attrs"])
    # Ningún id repetido
    con_id = Counter(n["attrs"]["id"] for n in todos if n["attrs"].get("id"))
    assert [i for i, veces in con_id.items() if veces > 1] == [], con_id
    # Cada campo visible con su <label for>
    etiquetas = {n["attrs"].get("for") for n in todos if n["tag"] == "label"}
    campos = [
        n
        for n in todos
        if n["tag"] in ("select", "textarea")
        or (n["tag"] == "input" and (n["attrs"].get("type") or "text") not in NO_SON_CAMPOS)
    ]
    for campo in campos:
        identificador = campo["attrs"].get("id")
        assert identificador, campo["attrs"]
        assert identificador in etiquetas, (identificador, campo["attrs"])
    # Control de la lista: sus 2 filtros son campos con etiqueta
    if nombre == "conteos:lista":
        assert {c["attrs"].get("name") for c in campos} >= {"entidad", "estado"}
