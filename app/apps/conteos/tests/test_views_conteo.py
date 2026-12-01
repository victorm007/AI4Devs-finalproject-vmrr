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

Ajustes de la revisión de db36a5b (tk-07-ajustes-revision): al final del archivo, salvo
test_detalle_sin_n_mas_1, que cambia en su sitio.
- test_permisos_parciales (m1): un usuario sin grupo, con solo el Permission
  conteos.view_conteofisico, ve el detalle (200) sin "Movimientos del período", y esa pantalla
  le responde 403; operador.demo sí ve el enlace. Verde: regresión.
- test_sin_grupo_403 (m1): sin grupo ni permisos, el detalle, los Movimientos del período y
  /conteos/999/ responden 403 (el permiso, antes de buscar el conteo). Verde: regresión.
- test_detalle_marca_dado_de_baja (m2): Tempra (saldo 0) dado de baja del catálogo sigue
  pendiente en el conteo 2 y lleva data-test="dado-de-baja" ("Dado de baja"), y ningún otro
  renglón. Rojo esperado: AssertionError de uno_solo (0 elementos), porque todavía no existe
  data-test="dado-de-baja".
- test_sin_renglones_sin_encabezados (n1 y n2): el conteo de una residente nueva, sin
  Existencias, dice "No hay medicamentos registrados de esta entidad." y no tiene
  data-test="encabezados"; el conteo 2 sí, una vez. Al final, el contexto trae cerrado (bool).
  Rojo esperado: el control del conteo 2 (0 elementos con data-test="encabezados"), o, si la
  plantilla aún no tiene el texto de la lista vacía, ese assert.
- test_movimientos_con_fecha_tipo_y_cantidad (m2): la rotura 28 muestra "05/10/2026 13:00",
  "Baja" y "−1". Verde: regresión.
- test_aviso_del_tope_de_movimientos (m5): con monkeypatch sobre
  apps.conteos.views.MOVIMIENTOS_DEL_RENGLON (que vale 50), Metformina de María en el conteo 1
  (los Movimientos 15 y 5): con tope 2, los 2 y sin aviso; con tope 1, solo el 15, hay_mas,
  tope y el aviso data-test="tope-movimientos", también con HTMX. Rojo esperado: KeyError
  ('hay_mas') del contexto.
- test_detalle_sin_n_mas_1 (m3): el sexto renglón ahora es un pendiente (una entrada de
  Ventolin al Hogar con apps.inventario.services.registrar_entrada, como app_user), no un
  capturado. Verde: regresión.
"""

from collections import Counter
from datetime import date
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import urlsplit

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.conteos import services
from apps.conteos.models import ConteoFisico
from apps.conteos.selectors import Renglon
from apps.entidades.models import Residente
from apps.entidades.services import registrar_residente
from apps.inventario import services as servicios_inventario
from apps.inventario.models import Existencia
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
    # Scenario: El detalle sin N+1 (TK-07, criterios de calidad): 5 renglones y después 6, con
    # un pendiente más (revisión de db36a5b, m3)
    ventolin = demo.med["Ventolin"]
    v = ventolin.pk
    # Ventolin: activo, fuera del conteo 2 y sin Existencia del Hogar
    assert ventolin.activo
    assert not Existencia.objects.filter(entidad=demo.hogar, medicamento=ventolin).exists()
    # Una petición previa, para que ninguna caché de la primera petición cuente en una sola
    assert operador.get(url_detalle(2)).status_code == 200
    with CaptureQueriesContext(connection) as con_5:
        respuesta_5 = operador.get(url_detalle(2))
    # Control: los 5 renglones del conteo 2, sin Ventolin, y la captura sí contó las consultas
    assert len(respuesta_5.context["filas"]) == 5
    assert v not in [fila.renglon.medicamento.pk for fila in respuesta_5.context["filas"]]
    assert len(con_5) > 0
    # Un sexto renglón, pendiente: una entrada del Hogar con el servicio de TK-02 (como
    # app_user) crea la Existencia de Ventolin y su Movimiento, así que la conciliación sigue
    # vacía, y Ventolin aparece como pendiente de contar (renglones_del_conteo)
    servicios_inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.hogar,
        medicamento=ventolin,
        cantidad=Decimal("2"),
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar - farmacia local",
    )
    with django_assert_num_queries(len(con_5)):
        respuesta_6 = operador.get(url_detalle(2))
    # Control: los 6, cada uno en la página, y el nuevo es un pendiente (sin lo registrado)
    filas = respuesta_6.context["filas"]
    assert len(filas) == 6
    nuevos = [fila.renglon for fila in filas if fila.renglon.medicamento.pk == v]
    assert len(nuevos) == 1 and nuevos[0].pendiente, nuevos
    raiz = arbol(respuesta_6)
    assert len(renglones(raiz)) == 6
    pendiente(raiz, v)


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


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión de db36a5b (tk-07-ajustes-revision)
# ---------------------------------------------------------------------------------------------

SIN_RENGLONES = "No hay medicamentos registrados de esta entidad."


def aviso_del_tope(tope: int) -> str:
    return (
        f"Se muestran los {tope} movimientos más recientes del período; los demás están en el "
        "historial completo."
    )


def usuario_nuevo(username: str):
    """Un usuario con sesión posible, sin grupo ni permisos (contraseña inventada)."""
    return get_user_model().objects.create_user(username, password="Prueba-demo-conteos-2026")


def test_permisos_parciales(client, como_app_user):
    # Scenario: Permisos parciales (revisión de db36a5b, m1)
    # Regresión: la vista ya exige inventario.view_movimiento para los Movimientos del período
    demo = como_app_user
    omeprazol = demo.med["Omeprazol"].pk
    # La base corre como app_user: debe poder dar un permiso suelto a un usuario
    tabla = get_user_model().user_permissions.through._meta.db_table
    assert ejecutar_sql(
        "SELECT has_table_privilege('app_user', %s, 'INSERT')", [tabla], rol="app_owner"
    ) == [(True,)]
    permiso = Permission.objects.get(
        content_type__app_label="conteos", codename="view_conteofisico"
    )
    usuario = usuario_nuevo("prueba.solo.conteos")
    usuario.user_permissions.add(permiso)
    # Control: tiene solo ese permiso y ningún grupo (releído, sin la caché de permisos)
    usuario = get_user_model().objects.get(pk=usuario.pk)
    assert not usuario.groups.exists()
    assert usuario.has_perm("conteos.view_conteofisico")
    assert not usuario.has_perm("inventario.view_movimiento")

    client.force_login(usuario)
    detalle = client.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    # Control: es el detalle real, con la diferencia de Omeprazol
    capturado(raiz, omeprazol, "59", FALTANTE_1, "text-bg-danger")
    # Sin el enlace "Movimientos del período", ni por data-test ni por su ruta
    assert not buscar(raiz, data_test="ver-movimientos"), texto(detalle)
    rutas = [urlsplit(a["attrs"].get("href") or "").path for a in buscar(raiz, "a")]
    # Control: la página sí tiene enlaces (el menú, al menos)
    assert rutas
    assert not [r for r in rutas if r.startswith("/conteos/2/movimientos/")], rutas
    # Y la pantalla, 403
    assert client.get(url_movimientos(2, omeprazol)).status_code == 403
    assert client.get(url_movimientos(2, omeprazol), headers=HTMX).status_code == 403

    # Control: operador.demo, que tiene inventario.view_movimiento, sí ve el enlace en Omeprazol
    client.force_login(demo.operador)
    detalle = client.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    assert uno_solo(buscar(renglon(raiz, omeprazol), data_test="ver-movimientos"))
    assert client.get(url_movimientos(2, omeprazol)).status_code == 200


def test_sin_grupo_403(client, como_app_user):
    # Scenario: Sin grupo (revisión de db36a5b, m1; ADR-0021)
    # Regresión: el permiso ya se comprueba antes de buscar el conteo
    demo = como_app_user
    omeprazol = demo.med["Omeprazol"].pk
    assert not ConteoFisico.objects.filter(pk=999).exists()
    rutas = (url_detalle(2), url_movimientos(2, omeprazol), url_detalle(999))
    # Control: con operador.demo las rutas existen (200, 200 y 404)
    client.force_login(demo.operador)
    assert [client.get(ruta).status_code for ruta in rutas] == [200, 200, 404]

    sin_grupo = usuario_nuevo("prueba.sin.grupo")
    assert not sin_grupo.groups.exists()
    assert not sin_grupo.user_permissions.exists()
    client.force_login(sin_grupo)
    # El conteo 999 tampoco es 404: sin permiso, ni siquiera se busca
    assert [client.get(ruta).status_code for ruta in rutas] == [403, 403, 403]


def test_detalle_marca_dado_de_baja(operador, demo):
    # Scenario: Un Medicamento dado de baja (revisión de db36a5b, m2)
    tempra = demo.med["Tempra"]
    t = tempra.pk
    assert tempra.activo
    # Saldo 0 en todas las Entidades (solo el Hogar lo tiene), o tg_medicamento_baja rechaza la
    # baja del catálogo
    saldos = list(Existencia.objects.filter(medicamento=tempra).values_list("entidad_id", "saldo"))
    assert saldos == [(demo.hogar.pk, Decimal("0"))], saldos
    ejecutar_sql("UPDATE medicamento SET activo = false WHERE id = %s", [t], rol="app_owner")
    assert not Medicamento.objects.get(pk=t).activo

    respuesta = operador.get(url_detalle(2))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    # Los 5 renglones de siempre
    assert len(renglones(raiz)) == 5, renglones(raiz)
    # Tempra sigue como pendiente, a ciegas
    assert dato(resultado(raiz, t), "pendiente") == PENDIENTE
    li = renglon(raiz, t)
    for marca in ("registradas", "diferencia", "contadas"):
        assert not buscar(li, data_test=marca), (marca, texto_de(li))
    # Y lleva la marca
    assert texto_de(uno_solo(buscar(li, data_test="dado-de-baja"))) == "Dado de baja"
    # Ningún otro renglón la lleva: la única de la página es la de Tempra
    assert len(buscar(raiz, data_test="dado-de-baja")) == 1
    for otro in renglones(raiz):
        if otro != t:
            assert not buscar(renglon(raiz, otro), data_test="dado-de-baja"), otro


def test_sin_renglones_sin_encabezados(operador, demo):
    # Scenario: Sin renglones, sin encabezados (revisión de db36a5b, n1)
    # Ninguna Entidad del mock está sin Existencias: una residente nueva, sin entradas
    elena = registrar_residente(
        Residente(
            primer_nombre="Elena",
            primer_apellido="Robles",
            fecha_nacimiento=date(1940, 5, 6),
            fecha_ingreso=date(2026, 1, 1),
        )
    )
    assert not Existencia.objects.filter(entidad=elena.entidad).exists()
    conteo = services.iniciar_conteo(
        usuario=demo.operador,
        entidad=elena.entidad,
        periodo_inicio=date(2026, 10, 1),
        periodo_fin=date(2026, 10, 31),
    )
    respuesta = operador.get(url_detalle(conteo.pk))
    assert respuesta.status_code == 200
    assert respuesta.context["conteo"].pk == conteo.pk
    assert list(respuesta.context["filas"]) == []
    raiz = arbol(respuesta)
    assert renglones(raiz) == []
    assert SIN_RENGLONES in texto_de(raiz)
    assert not buscar(raiz, data_test="encabezados"), texto(respuesta)

    # Control: el conteo 2, con renglones, sí tiene la fila de encabezados, una sola vez
    con_renglones = operador.get(url_detalle(2))
    assert con_renglones.status_code == 200
    raiz = arbol(con_renglones)
    assert len(buscar(raiz, data_test="encabezados")) == 1
    assert SIN_RENGLONES not in texto_de(raiz)

    # n2: el estado llega de la vista como cerrado (bool)
    assert respuesta.context["cerrado"] is False
    assert con_renglones.context["cerrado"] is False
    assert operador.get(url_detalle(1)).context["cerrado"] is True


def test_movimientos_con_fecha_tipo_y_cantidad(operador, demo):
    # Scenario: Fecha, tipo y cantidad de cada Movimiento (revisión de db36a5b, m2)
    # Regresión: la pantalla ya muestra los 3 datos
    respuesta = operador.get(url_movimientos(2, demo.med["Omeprazol"].pk))
    assert respuesta.status_code == 200
    assert movimientos_de(respuesta) == [28]
    # La rotura 28, en la fila de la tabla y en la tarjeta: las 13:00 en la hora del hogar (19:00
    # en UTC), "Baja" y la cantidad con el signo menos de la tipografía (U+2212)
    encontrados = buscar(arbol(respuesta), data_movimiento="28")
    assert encontrados, texto(respuesta)
    for nodo in encontrados:
        visible = texto_de(nodo)
        for esperado in ("05/10/2026 13:00", "Baja", f"{MENOS}1"):
            assert esperado in visible, (esperado, visible)


def test_aviso_del_tope_de_movimientos(operador, demo, monkeypatch):
    # Scenario: Más Movimientos que el tope (revisión de db36a5b, m5)
    # El conteo 1 de María, del 1 al 30 de septiembre: Metformina tiene la baja 15 (30 de
    # septiembre, 20:00) y la entrada 5 (2 de septiembre). La 22, la 23 y la 24 son de octubre
    destino = url_movimientos(1, demo.med["Metformina"].pk)

    # Con el tope real, los 2 y sin aviso
    real = operador.get(destino)
    assert real.status_code == 200
    from apps.conteos import views

    # El monkeypatch prueba el mecanismo; el número del requisito es 50
    assert views.MOVIMIENTOS_DEL_RENGLON == 50
    assert [m.pk for m in real.context["movimientos"]] == [15, 5]
    assert movimientos_de(real) == [15, 5]
    assert real.context["hay_mas"] is False
    assert real.context["tope"] == 50
    assert not buscar(arbol(real), data_test="tope-movimientos")
    assert "movimientos más recientes del período" not in texto(real)

    # Justo en el tope (2 Movimientos, tope 2): tampoco hay aviso
    monkeypatch.setattr(views, "MOVIMIENTOS_DEL_RENGLON", 2)
    justo = operador.get(destino)
    assert justo.status_code == 200
    assert [m.pk for m in justo.context["movimientos"]] == [15, 5]
    assert justo.context["hay_mas"] is False
    assert justo.context["tope"] == 2
    assert not buscar(arbol(justo), data_test="tope-movimientos")

    # Por encima del tope (tope 1): el más reciente y el aviso, en la página y con HTMX
    monkeypatch.setattr(views, "MOVIMIENTOS_DEL_RENGLON", 1)
    for cabeceras in ({}, HTMX):
        respuesta = operador.get(destino, headers=cabeceras)
        assert respuesta.status_code == 200, cabeceras
        assert [m.pk for m in respuesta.context["movimientos"]] == [15], cabeceras
        assert movimientos_de(respuesta) == [15], cabeceras
        assert respuesta.context["hay_mas"] is True, cabeceras
        assert respuesta.context["tope"] == 1, cabeceras
        assert aviso_del_tope(1) in dato(arbol(respuesta), "tope-movimientos"), cabeceras
    # La última, con HTMX, es el fragmento
    assert "<html" not in respuesta.content.decode()
    assert "conteos/_movimientos.html" in plantillas(respuesta)
