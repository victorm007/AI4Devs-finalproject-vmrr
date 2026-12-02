"""El detalle, la captura, agregar, el cierre y los Movimientos del período por HTTP (TK-07).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (los fixtures operador y consulta de conftest.py usan como_app_user). Al terminar
cada test, v_conciliacion_existencia queda vacía (todo_cuadra_al_terminar, leída como
app_owner): las pantallas no escriben en el inventario (ADR-0011, ADR-0015).

Cubre los Scenarios del delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-lectura/specs/conteos:
"Continuar un conteo en proceso y ver diferencias", "Consultar un conteo cerrado", "Revisar los
movimientos del período", "El detalle sin N+1", "Usuario de solo lectura" (el detalle), "Conteo
o Medicamento inexistente" y "Sin JavaScript en línea y con etiquetas". La captura, agregar, el
cierre y "Registrar baja" son de la parte 2 (al final del archivo).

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
  "#28 Baja" y "−1 dosis" (corregido en la parte 2). Verde: regresión.
- test_aviso_del_tope_de_movimientos (m5): con monkeypatch sobre
  apps.conteos.views.MOVIMIENTOS_DEL_RENGLON (que vale 50), Metformina de María en el conteo 1
  (los Movimientos 15 y 5): con tope 2, los 2 y sin aviso; con tope 1, solo el 15, hay_mas,
  tope y el aviso data-test="tope-movimientos", también con HTMX. Rojo esperado: KeyError
  ('hay_mas') del contexto.
- test_detalle_sin_n_mas_1 (m3): el sexto renglón ahora es un pendiente (una entrada de
  Ventolin al Hogar con apps.inventario.services.registrar_entrada, como app_user), no un
  capturado. Verde: regresión.

TK-07, parte 2 (delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-captura/specs/conteos):
capturar (conteos:captura, /conteos/<id>/renglones/, solo POST), agregar (conteos:agregar,
/conteos/<id>/renglones/nuevo/), cerrar (conteos:cierre, /conteos/<id>/cierre/) y resolver una
diferencia desde el renglón (Fila.url_resolver, Fila.resuelto_con). Los tests nuevos están al
final del archivo, uno por Scenario: "Iniciar muestra los pendientes a ciegas", "El campo trae
lo contado", "Capturar un renglón que cuadra", "18 contra 20", "Recapturar un renglón",
"Cantidad contada inválida", "Formato estricto de la cantidad contada", "La captura correcta
después de un error", "Capturar en un conteo que otro cerró" (y "El mensaje del conteo
cerrado", en rojo), "Un GET a la captura", "Sesión vencida durante la captura", "Captura sin
JavaScript", "Agregar un medicamento que no está registrado", "Agregar con HTMX recarga el
detalle", "Agregar en un conteo cerrado", "Cerrar el conteo", "Cerrar sin renglones", "Cerrar 2
veces", "Resolver una diferencia", "Resolver un sobrante", "Ya registrado", "Dado de baja con
saldo 0", "Usuario de solo lectura" (cada POST, 403) y "Permiso antes que el conteo". Las rutas
se resuelven dentro de cada test (url_captura, url_agregar, url_cierre), y los datos de partida
se registran con los servicios (conteos/services.py y inventario/services.py), como app_user.

Rojo esperado (parte 2): cada test nuevo falla. Los que usan una ruta nueva antes de mirar el
detalle, con NoReverseMatch ('captura', 'agregar' o 'cierre' is not a valid view function or
pattern name); los que primero abren el detalle (test_iniciar_muestra_pendientes_a_ciegas,
test_el_campo_trae_lo_contado, test_agregar_un_medicamento_no_registrado,
test_resolver_una_diferencia, test_resolver_un_sobrante, test_ya_registrado_despues_de_resolver
y test_dado_de_baja_con_saldo_0_sigue_pendiente), con KeyError del contexto (puede_capturar,
form_agregar) o en sus aserciones: el renglón no tiene campo ni "Registrar baja", y Fila no trae
form, url_resolver ni resuelto_con con valor. test_sin_javascript_en_linea_y_con_labels[iniciar]
y [cierre] fallan con NoReverseMatch; sus otros 3 casos siguen en verde.

Correcciones de 2 tests de la parte 1 (design de la parte 2, decisión 10; revisión acotada de
0606cc1), que nacen en verde (regresión: la parte 1 ya cumple lo que piden):
- test_detalle_sin_n_mas_1 conserva su sexto renglón pendiente (Ventolin) y agrega una tercera
  respuesta con un séptimo renglón capturado (Hyzaar, sin Existencias, agregado con 1 contada
  por conteos.services.capturar_renglon): las 3 respuestas, el mismo número de consultas.
- test_movimientos_con_fecha_tipo_y_cantidad compara "#28 Baja" y "−1 dosis" en vez de "Baja"
  y "−1" sueltos, que también coincidían con otro número o con "−10".

Ajustes de la revisión de d54807e y revisión manual de TK-07 (tk-07-ajustes-revision-2; delta
openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-2/specs/conteos). Los tests nuevos
van al final del archivo; los que cambian, en su sitio:
- Cambian en su sitio: BAJA_DE_OMEPRAZOL lleva siguiente (design, decisión 9);
  test_resolver_una_diferencia exige que guardar vuelva a /conteos/2/ (la decisión 1 de TK-07
  queda supersedida); test_resolver_un_sobrante exige siguiente en la entrada;
  test_ya_registrado_despues_de_resolver exige "Ya registrado: #29 (1 dosis)" y
  Fila.resuelto_con como lista de Resolucion; test_cerrar_2_veces ya no usa follow=True (N6): el
  POST al cierre de un conteo cerrado responde 200 con el aviso y sin el formulario.
- M3: test_ya_registrado_solo_con_lo_que_resuelve (una Transferencia y una Entrada con la nota no
  resuelven un faltante; una Baja sí, con su cantidad) y
  test_ya_registrado_sin_permiso_de_ver_movimientos (sin inventario.view_movimiento, ni "Ya
  registrado" ni "Registrado").
- Revisión manual, R2: test_lo_registrado_contra_la_diferencia (data-test="registrado", dentro de
  #resultado-N: "Registrado: 1 de 1 dosis · completo", "Registrado: 33 de 32.5 dosis · 0.5 de
  más" y "Registrado: 2 de 5 dosis · faltan 3 por registrar"; la foto y la diferencia no cambian)
  y test_lo_registrado_en_la_confirmacion_del_cierre (filas_capturadas, una Fila con resumen por
  renglón capturado, y el texto en data-test="contados").
- Revisión manual, R1: test_guardar_la_resolucion_vuelve_al_conteo (302 exactamente a
  /conteos/2/, con HTMX HX-Redirect, y el detalle con "Baja registrada: ..." y "Registrado: 1 de
  1 dosis · completo").
Rojo esperado: todos los de esta lista fallan. Los de "Ya registrado" y "Registrado", porque hoy
cuenta la Transferencia y la Entrada, lo ve un usuario sin view_movimiento, el texto no lleva la
cantidad y no existe data-test="registrado" (ImportError de Resolucion en los que la importan);
los de guardar, porque hoy la URL no lleva siguiente y guardar va al historial; el del cierre,
con KeyError de filas_capturadas. test_cerrar_2_veces ya pasa sin follow=True si la vista
responde 200 (si respondía con una redirección, falla en el 200).

Nacen en verde (regresión: fijan ramas que ningún test ejercitaba, M1 y M2):
- test_el_servicio_rechaza_la_captura_en_plena_peticion: con monkeypatch sobre
  apps.conteos.services.capturar_renglon (la vista lo llama por ese módulo), ConteoCerrado da
  HX-Redirect al detalle con el mensaje en rojo (302 sin HTMX), y CantidadInvalida deja el
  mensaje en el campo, con HX-Retarget al <form> y nada guardado. Su control positivo: el
  servicio falso sí se llamó (el control previo de la vista lo dejó pasar).
- test_una_captura_alterada_responde_400: medicamento "abc", 999 y Ventolin dado de baja del
  catálogo (sin Existencia del Hogar), con y sin HTMX: 400 sin guardar nada. Control: la misma
  captura con Losartán responde 200.
- test_el_servicio_rechaza_el_medicamento_al_agregar: DatoInvalido("medicamento", ...) del
  servicio, en el campo del formulario de agregar.
- test_permisos_parciales_de_escritura: usuarios sin grupo con permisos sueltos (captura y
  agregar con solo uno de add/change_detalleconteo; iniciar sin cerrar, y cerrar sin iniciar).
  Control: operador.demo ve los campos, "Agregar" y "Cerrar conteo".

Los conteos que se inician dentro de un test fijan creado_en en now() (el inicio de la
transacción del test, con desde_el_inicio_del_test): así los Movimientos registrados después
cuentan aunque la base ponga la hora de la transacción en fecha_hora (test_esquema de inventario
acepta now() y statement_timestamp()).

Ajustes de la revisión acotada de 587f388 (tk-07-ajustes-revision-3; delta
openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-3/specs/conteos):
- Menor 6 (design, decisión 1): REGISTRADO_1_DE_1, REGISTRADO_DE_MAS y REGISTRADO_FALTAN_3 dicen
  "Movimientos registrados: ..." en vez de "Registrado: ...", que se confundía con "Registradas:
  59" (la foto del saldo, data-test="registradas", que no cambia).
  test_lo_registrado_contra_la_diferencia exige además que ningún data-test="registrado" empiece
  por "Registrado: ", y los que buscaban la ausencia de la línea buscan también "Movimientos
  registrados". Rojo esperado: AssertionError en test_lo_registrado_contra_la_diferencia,
  test_lo_registrado_en_la_confirmacion_del_cierre, test_guardar_la_resolucion_vuelve_al_conteo y
  test_ya_registrado_sin_permiso_de_ver_movimientos (en su control con operador.demo), porque la
  línea todavía dice "Registrado: ...".
- Nit de N6 (design, decisión 2): test_la_captura_no_arma_un_formulario_de_mas. Con monkeypatch
  sobre CapturaForm.__init__ (la clase que exporta apps.conteos.views; así se cuenta cada
  instancia, la construya la vista por el nombre del módulo o por su form_class), una captura
  correcta con HTMX de 20 Losartán en el conteo 2 responde solo #resultado-2 y construye 1
  CapturaForm como máximo: el que valida el POST, ninguno más para dibujar. Control: con
  habia_error=1 sí construye el del <form> limpio (más de 1). Nace en verde (regresión).
- Nit 2 (Scenario "Un sobrante no cuenta las bajas"): test_un_sobrante_no_cuenta_las_bajas. Un
  conteo de Carmen con Ventolin agregado con 2 (+2), una entrada de 3 Ventolin a Carmen con otra
  nota (para tener saldo) y una baja de 1 con la nota del conteo: el renglón no tiene
  data-test="resuelto-con" ni data-test="registrado". Control: una entrada a Carmen con la nota
  sí lo marca. Nace en verde (regresión: resuelto_con ya filtra por tipo).
"""

from collections import Counter
from datetime import date
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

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
from apps.conteos.models import ConteoFisico, DetalleConteo
from apps.conteos.selectors import Renglon
from apps.entidades.models import Residente
from apps.entidades.services import registrar_residente
from apps.inventario import services as servicios_inventario
from apps.inventario.models import Existencia, Movimiento
from pruebas import ejecutar_sql, saldo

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
    # Scenario: El detalle sin N+1 (TK-07, criterios de calidad): 5 renglones, después 6, con
    # un pendiente más (revisión de db36a5b, m3), y después 7, con un capturado más (revisión
    # acotada de 0606cc1; design de la parte 2, decisión 10)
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

    # Un séptimo renglón, capturado: Hyzaar (activo, sin Existencias en ninguna Entidad) se
    # agrega al conteo 2 con 1 contada, con el servicio de TK-06 (como app_user). El conteo no
    # escribe en el inventario, así que la conciliación sigue vacía
    hyzaar = demo.med["Hyzaar"]
    h = hyzaar.pk
    assert hyzaar.activo
    assert not Existencia.objects.filter(medicamento=hyzaar).exists()
    services.capturar_renglon(
        conteo=ConteoFisico.objects.get(pk=2), medicamento=hyzaar, cantidad_fisica=Decimal("1")
    )
    with django_assert_num_queries(len(con_5)):
        respuesta_7 = operador.get(url_detalle(2))
    # Control: los 7, Ventolin sigue pendiente y Hyzaar es un capturado (0 registradas, +1)
    filas = respuesta_7.context["filas"]
    assert len(filas) == 7
    por_pk = {fila.renglon.medicamento.pk: fila.renglon for fila in filas}
    assert por_pk[v].pendiente
    assert not por_pk[h].pendiente
    assert (por_pk[h].cantidad_sistema, por_pk[h].diferencia) == (Decimal("0"), Decimal("1"))
    assert sum(not fila.renglon.pendiente for fila in filas) == 4  # uno más que los 3 del mock
    raiz = arbol(respuesta_7)
    assert len(renglones(raiz)) == 7
    pendiente(raiz, v)
    capturado(raiz, h, "0", "+1 · Sobrante", "text-bg-warning")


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


# Las 3 de la parte 1, e iniciar y la confirmación del cierre del conteo 2 (parte 2)
PANTALLAS_SIN_SCRIPTS = [
    ("conteos:lista", {}),
    ("conteos:detalle", {"pk": 2}),
    ("conteos:movimientos", {"pk": 2, "medicamento_id": 5}),
    ("conteos:iniciar", {}),
    ("conteos:cierre", {"pk": 2}),
]
IDS_SIN_SCRIPTS = ["lista", "detalle", "movimientos-del-periodo", "iniciar", "cierre"]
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
    # en UTC), el número con el tipo ("#28 Baja") y la cantidad con el signo menos de la
    # tipografía (U+2212) y la unidad: "Baja" y "−1" sueltos también coincidían con otro número o
    # con "−10" (revisión acotada de 0606cc1)
    encontrados = buscar(arbol(respuesta), data_movimiento="28")
    assert encontrados, texto(respuesta)
    for nodo in encontrados:
        visible = texto_de(nodo)
        for esperado in ("05/10/2026 13:00", "#28 Baja", f"{MENOS}1 dosis"):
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


# ---------------------------------------------------------------------------------------------
# TK-07, parte 2: capturar, agregar, resolver y cerrar
# ---------------------------------------------------------------------------------------------

MENSAJE_NEGATIVA = "La cantidad debe ser 0 o mayor."
MENSAJE_FORMATO = "Escribe la cantidad con números y máximo 2 decimales (por ejemplo, 0.5)."
CONTEO_2_CERRADO = "El conteo #2 está cerrado y ya no se puede modificar."
CONTEO_1_CERRADO = "El conteo #1 está cerrado y ya no se puede modificar."
CERRADO_2 = (
    "Conteo #2 cerrado. Las Existencias no cambiaron: resuelve cada diferencia con una baja o una "
    "entrada."
)
SIN_RENGLONES_AL_CERRAR = "Captura al menos un medicamento antes de cerrar el conteo."
YA_CERRADO_2 = "El conteo #2 ya está cerrado."
NOTA_CONTEO_2_RESOLUCION = "Diferencia del conteo #2"
BAJA_DE_OMEPRAZOL = (
    "/inventario/bajas/?origen=1&medicamento=5&cantidad=1"
    "&nota=Diferencia+del+conteo+%232&volver=%2Fconteos%2F2%2F&siguiente=%2Fconteos%2F2%2F"
)
HISTORIAL_DEL_HOGAR = "/inventario/movimientos/?entidad=1"
OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}


def url_captura(pk: int) -> str:
    return reverse("conteos:captura", kwargs={"pk": pk})


def url_agregar(pk: int) -> str:
    return reverse("conteos:agregar", kwargs={"pk": pk})


def url_cierre(pk: int) -> str:
    return reverse("conteos:cierre", kwargs={"pk": pk})


def capturar(cliente, medicamento_id: int, cantidad: str, *, conteo: int = 2, htmx=True, **extra):
    """El POST de la captura de un renglón, con HTMX salvo que se pida lo contrario."""
    return cliente.post(
        url_captura(conteo),
        {"medicamento": medicamento_id, "cantidad_fisica": cantidad, **extra},
        headers=HTMX if htmx else {},
    )


def elementos(respuesta) -> list[dict]:
    """Los elementos de primer nivel de la respuesta (un fragmento de HTMX)."""
    return [hijo for hijo in arbol(respuesta)["hijos"] if isinstance(hijo, dict)]


def forma(respuesta) -> list[tuple]:
    """La etiqueta y el id de cada elemento de primer nivel."""
    return [(e["tag"], e["attrs"].get("id")) for e in elementos(respuesta)]


def comprobar_resultado(nodo, registradas: str, diferencia: str, clase: str) -> None:
    """Un #resultado-N suelto (de un fragmento): lo registrado y la diferencia con su color."""
    assert dato(nodo, "registradas") == registradas, texto_de(nodo)
    marca = uno_solo(buscar(nodo, data_test="diferencia"))
    assert texto_de(marca) == diferencia, texto_de(nodo)
    assert clase in clases(marca), marca["attrs"]
    assert not buscar(nodo, data_test="pendiente"), texto_de(nodo)


def campo(nodo, medicamento_id: int) -> dict:
    """El <input> de la cantidad contada de ese renglón."""
    return uno_solo(buscar(nodo, "input", id=f"renglon-{medicamento_id}-cantidad_fisica"))


def describe(nodo) -> list[str]:
    return (nodo["attrs"].get("aria-describedby") or "").split()


def fila_de(respuesta, medicamento_id: int):
    """La Fila del contexto de ese Medicamento."""
    filas = [f for f in respuesta.context["filas"] if f.renglon.medicamento.pk == medicamento_id]
    assert len(filas) == 1, [f.renglon.medicamento.pk for f in respuesta.context["filas"]]
    return filas[0]


def mensaje_de_error(raiz) -> dict:
    """El único mensaje de error de base.html (en rojo y anunciado)."""
    mensaje = uno_solo(buscar(raiz, data_test="mensaje-error"))
    assert "alert-danger" in clases(mensaje), mensaje["attrs"]
    assert mensaje["attrs"].get("role") == "alert", mensaje["attrs"]
    return mensaje


def aviso_con_foco(nodo) -> None:
    """El nodo es un aviso que se anuncia y recibe el foco (como en test_views_historial.py)."""
    atributos = nodo["attrs"]
    assert atributos.get("role") == "alert", atributos
    assert atributos.get("tabindex") == "-1", atributos
    assert "autofocus" in atributos, atributos


def siguiente(direccion):
    """La ruta y el next (decodificado) de una URL de login."""
    partes = urlsplit(direccion)
    return partes.path, parse_qs(partes.query).get("next", [None])[0]


def elegida(raiz, campo_id: str):
    """El value de la opción elegida del <select id=campo_id> de un formulario de TK-04."""
    lista = uno_solo(buscar(raiz, "select", id=campo_id))
    for opcion in buscar(lista, "option"):
        if "selected" in opcion["attrs"]:
            return opcion["attrs"].get("value")
    return None


def valor_de(raiz, campo_id: str):
    """El valor de un <input> o el texto de un <textarea>."""
    control = uno_solo(buscar(raiz, id=campo_id))
    return control["attrs"].get("value") if control["tag"] == "input" else texto_de(control)


def href_de_cancelar(respuesta) -> str:
    cancelar = [a for a in buscar(arbol(respuesta), "a") if texto_de(a) == "Cancelar"]
    assert len(cancelar) == 1, texto(respuesta)
    return cancelar[0]["attrs"].get("href")


def textos(raiz, data_test: str) -> str:
    """El texto de todos los elementos con ese data-test, juntos."""
    return " ".join(texto_de(n) for n in buscar(raiz, data_test=data_test))


def nombre_de(elemento) -> str:
    """El nombre comercial de un renglón (Renglon o DetalleConteo) o de un Medicamento."""
    return getattr(elemento, "medicamento", elemento).nombre_comercial


def conteo_de_carmen(demo):
    """Un conteo nuevo de Carmen (el #3), EN_PROCESO, con el servicio de TK-06."""
    return services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)


def renglon_guardado(conteo_id: int, medicamento) -> tuple | None:
    """(contadas, registradas, diferencia) del DetalleConteo, o None si no existe."""
    fila = DetalleConteo.objects.filter(conteo_id=conteo_id, medicamento=medicamento).first()
    if fila is None:
        return None
    return fila.cantidad_fisica, fila.cantidad_sistema, fila.diferencia


def foto_de_los_conteos() -> tuple:
    """Los renglones y el estado de los conteos: lo que una petición rechazada no cambia."""
    renglones_ = list(
        DetalleConteo.objects.order_by("pk").values_list(
            "pk", "conteo_id", "medicamento_id", "cantidad_fisica", "cantidad_sistema"
        )
    )
    conteos = list(ConteoFisico.objects.order_by("pk").values_list("pk", "estado", "cerrado_en"))
    return renglones_, conteos


# Detalle con campos ---------------------------------------------------------------------------


def test_iniciar_muestra_pendientes_a_ciegas(operador, demo):
    # Scenario: Iniciar muestra los pendientes a ciegas (HU-03, "Iniciar un conteo")
    conteo = conteo_de_carmen(demo)
    respuesta = operador.get(url_detalle(conteo.pk))
    assert respuesta.status_code == 200
    assert respuesta.context["puede_capturar"] is True
    filas = respuesta.context["filas"]
    assert [nombre_de(f.renglon) for f in filas] == ["Eutirox", "Exelon", "Paracetamol"]
    for fila in filas:
        assert fila.renglon.pendiente, nombre_de(fila.renglon)
        assert fila.renglon.cantidad_sistema is None, nombre_de(fila.renglon)
        assert fila.renglon.diferencia is None, nombre_de(fila.renglon)
        assert fila.form is not None, nombre_de(fila.renglon)
    raiz = arbol(respuesta)
    for nombre in ("Eutirox", "Exelon", "Paracetamol"):
        medicamento = demo.med[nombre]
        pk = medicamento.pk
        # A ciegas: ni lo registrado ni la diferencia
        pendiente(raiz, pk)
        # Y su campo de captura, vacío, en su propio <form>
        formulario = uno_solo(buscar(renglon(raiz, pk), "form", id=f"captura-{pk}"))
        assert "captura" in clases(formulario), formulario["attrs"]
        assert formulario["attrs"].get("data-medicamento") == str(medicamento)
        assert formulario["attrs"].get("action") == f"/conteos/{conteo.pk}/renglones/"
        assert not campo(formulario, pk)["attrs"].get("value"), nombre
        oculto = uno_solo(buscar(formulario, "input", name="medicamento"))
        assert oculto["attrs"].get("value") == str(pk), oculto["attrs"]
        guardar = uno_solo(buscar(formulario, "button", id=f"renglon-{pk}-guardar"))
        assert texto_de(guardar) == "Guardar"


def test_el_campo_trae_lo_contado(operador, demo):
    # Scenario: El campo trae lo contado (revisión de d63a608, menor 1)
    respuesta = operador.get(url_detalle(2))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    med = {nombre: demo.med[nombre].pk for nombre in demo.med}
    assert campo(renglon(raiz, med["Omeprazol"]), med["Omeprazol"])["attrs"].get("value") == "58"
    for nombre in ("Losartán", "Tempra"):
        assert not campo(renglon(raiz, med[nombre]), med[nombre])["attrs"].get("value"), nombre
    # Control: cada renglón tiene su Fila con formulario
    assert all(fila.form is not None for fila in respuesta.context["filas"])


# Captura --------------------------------------------------------------------------------------


def test_capturar_un_renglon_que_cuadra(operador, demo):
    # Scenario: Capturar un renglón que cuadra (HU-03)
    losartan = demo.med["Losartán"]
    l_ = losartan.pk
    respuesta = capturar(operador, l_, "20")
    assert respuesta.status_code == 200
    assert "no-store" in respuesta.get("Cache-Control", ""), respuesta.get("Cache-Control")
    html = respuesta.content.decode()
    # Solo el resultado: el <form> del campo no se reemplaza (revisión de f064942, M1 y M2)
    assert "<form" not in html and "<li" not in html and "<html" not in html, html[:300]
    assert "HX-Retarget" not in respuesta.headers
    assert forma(respuesta) == [("div", f"resultado-{l_}")], html[:300]
    comprobar_resultado(elementos(respuesta)[0], "20", CUADRA, "text-bg-success")
    assert renglon_guardado(2, losartan) == (Decimal("20"), Decimal("20"), Decimal("0"))


def test_capturar_18_da_menos_2(operador, demo):
    # Scenario: 18 contra 20 (sección 2.6)
    losartan = demo.med["Losartán"]
    respuesta = capturar(operador, losartan.pk, "18")
    assert respuesta.status_code == 200
    assert forma(respuesta) == [("div", f"resultado-{losartan.pk}")], texto(respuesta)[:300]
    comprobar_resultado(elementos(respuesta)[0], "20", f"{MENOS}2 · Faltante", "text-bg-danger")
    assert renglon_guardado(2, losartan) == (Decimal("18"), Decimal("20"), Decimal("-2"))


def test_recapturar_un_renglon(operador, demo):
    # Scenario: Recapturar un renglón (HU-03)
    omeprazol = demo.med["Omeprazol"]
    antes = DetalleConteo.objects.get(conteo_id=2, medicamento=omeprazol)
    assert (antes.cantidad_fisica, antes.cantidad_sistema) == (Decimal("58"), Decimal("59"))
    respuesta = capturar(operador, omeprazol.pk, "59")
    assert respuesta.status_code == 200
    assert forma(respuesta) == [("div", f"resultado-{omeprazol.pk}")], texto(respuesta)[:300]
    comprobar_resultado(elementos(respuesta)[0], "59", CUADRA, "text-bg-success")
    # El mismo renglón, con la foto del saldo de ahora (59)
    renglones_ = DetalleConteo.objects.filter(conteo_id=2, medicamento=omeprazol)
    assert [r.pk for r in renglones_] == [antes.pk]
    assert renglon_guardado(2, omeprazol) == (Decimal("59"), Decimal("59"), Decimal("0"))


def test_cantidad_contada_invalida(operador, demo):
    # Scenario: Cantidad contada inválida (HU-03)
    losartan = demo.med["Losartán"]
    l_ = losartan.pk
    antes = DetalleConteo.objects.count()
    respuesta = capturar(operador, l_, "-1")
    assert respuesta.status_code == 200
    assert respuesta["HX-Retarget"] == f"#captura-{l_}"
    assert respuesta["HX-Reswap"] == "outerHTML"
    assert "<html" not in respuesta.content.decode()
    # Solo el <form> del renglón, con el error en el campo y el foco
    assert forma(respuesta) == [("form", f"captura-{l_}")], texto(respuesta)[:300]
    formulario = elementos(respuesta)[0]
    assert "captura" in clases(formulario), formulario["attrs"]
    assert formulario["attrs"].get("data-medicamento") == str(losartan)
    entrada = campo(formulario, l_)
    assert entrada["attrs"].get("value") == "-1", entrada["attrs"]
    assert entrada["attrs"].get("aria-invalid") == "true", entrada["attrs"]
    assert "autofocus" in entrada["attrs"], entrada["attrs"]
    assert f"error-renglon-{l_}-cantidad_fisica" in describe(entrada), entrada["attrs"]
    error = uno_solo(buscar(formulario, id=f"error-renglon-{l_}-cantidad_fisica"))
    assert texto_de(error) == MENSAJE_NEGATIVA
    assert MENSAJE_NEGATIVA in textos(formulario, "error-cantidad_fisica")
    assert len(buscar(formulario, "input", name="habia_error")) == 1
    # Ningún renglón nuevo
    assert DetalleConteo.objects.count() == antes
    assert renglon_guardado(2, losartan) is None

    # 0.5 sí se guarda
    media = capturar(operador, l_, "0.5")
    assert media.status_code == 200
    assert renglon_guardado(2, losartan) == (Decimal("0.5"), Decimal("20"), Decimal("-19.5"))


def test_formato_estricto_en_la_captura(operador, demo):
    # Scenario: Formato estricto de la cantidad contada (TK-07, pendiente 8 de la guía), por HTTP
    losartan = demo.med["Losartán"]
    for escrito in ("1_0", "1e2", "١٠"):
        respuesta = capturar(operador, losartan.pk, escrito)
        assert respuesta.status_code == 200, escrito
        assert respuesta["HX-Retarget"] == f"#captura-{losartan.pk}", escrito
        error = uno_solo(
            buscar(arbol(respuesta), id=f"error-renglon-{losartan.pk}-cantidad_fisica")
        )
        assert texto_de(error) == MENSAJE_FORMATO, escrito
    assert renglon_guardado(2, losartan) is None


def test_la_captura_correcta_despues_de_un_error(operador, demo):
    # Scenario: La captura correcta después de un error (TK-07, guía 0.3)
    losartan = demo.med["Losartán"]
    l_ = losartan.pk
    respuesta = capturar(operador, l_, "20", habia_error="1")
    assert respuesta.status_code == 200
    assert respuesta["HX-Retarget"] == f"#captura-{l_}"
    assert respuesta["HX-Reswap"] == "outerHTML"
    # El <form> limpio, con la cifra guardada, y el resultado fuera de banda
    esperada = [("form", f"captura-{l_}"), ("div", f"resultado-{l_}")]
    assert forma(respuesta) == esperada, texto(respuesta)[:300]
    formulario, resultado_ = elementos(respuesta)
    entrada = campo(formulario, l_)
    assert entrada["attrs"].get("value") == "20", entrada["attrs"]
    assert "aria-invalid" not in entrada["attrs"], entrada["attrs"]
    assert not buscar(formulario, id=f"error-renglon-{l_}-cantidad_fisica")
    assert MENSAJE_NEGATIVA not in texto_de(formulario)
    con_error = [
        i for i in buscar(formulario, "input", name="habia_error") if i["attrs"].get("value")
    ]
    assert con_error == [], con_error
    assert resultado_["attrs"].get("hx-swap-oob") == "true", resultado_["attrs"]
    comprobar_resultado(resultado_, "20", CUADRA, "text-bg-success")
    assert renglon_guardado(2, losartan) == (Decimal("20"), Decimal("20"), Decimal("0"))


def test_capturar_en_un_conteo_que_otro_cerro(operador, demo):
    # Scenario: Capturar en un conteo que otro cerró (TK-07, descripción técnica 3)
    # Scenario: El mensaje del conteo cerrado (inventario: mensajes de error en rojo)
    losartan = demo.med["Losartán"]
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    antes = foto_de_los_conteos()
    respuesta = capturar(operador, losartan.pk, "20")
    assert respuesta.status_code == 200
    assert urlsplit(respuesta["HX-Redirect"]).path == "/conteos/2/", respuesta.headers
    assert "HX-Retarget" not in respuesta.headers
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    assert texto_de(mensaje_de_error(raiz)) == CONTEO_2_CERRADO
    assert 'name="cantidad_fisica"' not in detalle.content.decode()
    # Un formato inválido en el conteo cerrado tampoco dibuja el campo (m10)
    invalido = capturar(operador, losartan.pk, "abc")
    assert invalido.status_code == 200
    assert 'name="cantidad_fisica"' not in invalido.content.decode()
    assert "HX-Retarget" not in invalido.headers
    assert foto_de_los_conteos() == antes
    assert renglon_guardado(2, losartan) is None


def test_un_get_a_la_captura_va_al_detalle(operador):
    # Scenario: Un GET a la captura (TK-07, descripción técnica 3)
    antes = foto_de_los_conteos()
    respuesta = operador.get(url_captura(2))
    assert url_captura(2) == "/conteos/2/renglones/"
    assert respuesta.status_code == 302
    assert respuesta["Location"] == "/conteos/2/"
    assert foto_de_los_conteos() == antes


def test_sesion_vencida_durante_la_captura(client, como_app_user):
    # Scenario: Sesión vencida durante la captura (ADR-0021; punto de integración 16)
    demo = como_app_user
    losartan = demo.med["Losartán"]
    respuesta = capturar(client, losartan.pk, "20")
    assert "HX-Redirect" in respuesta.headers, respuesta.headers
    assert siguiente(respuesta["HX-Redirect"]) == ("/accounts/login/", "/conteos/2/renglones/")
    assert "no-store" in respuesta.get("Cache-Control", ""), respuesta.get("Cache-Control")
    assert renglon_guardado(2, losartan) is None
    # Después del login, ese GET lleva al detalle del conteo
    client.force_login(demo.operador)
    despues = client.get("/conteos/2/renglones/")
    assert despues.status_code == 302
    assert despues["Location"] == "/conteos/2/"


def test_captura_sin_htmx(operador, demo):
    # Scenario: Captura sin JavaScript (TK-07, descripción técnica 3)
    losartan, tempra = demo.med["Losartán"], demo.med["Tempra"]
    respuesta = capturar(operador, losartan.pk, "20", htmx=False)
    assert respuesta.status_code == 302
    assert respuesta["Location"] == f"/conteos/2/#renglon-{losartan.pk}"
    assert respuesta["Location"] == "/conteos/2/#renglon-2"
    assert renglon_guardado(2, losartan) == (Decimal("20"), Decimal("20"), Decimal("0"))
    # Con un error, la página completa con el renglón y el error
    t = tempra.pk
    con_error = capturar(operador, t, "-1", htmx=False)
    assert con_error.status_code == 200
    assert "<html" in con_error.content.decode()
    assert "conteos/detalle.html" in plantillas(con_error)
    raiz = arbol(con_error)
    li = renglon(raiz, t)
    error = uno_solo(buscar(li, id=f"error-renglon-{t}-cantidad_fisica"))
    assert texto_de(error) == MENSAJE_NEGATIVA
    assert campo(li, t)["attrs"].get("value") == "-1"
    # Los demás renglones siguen en la página
    assert len(renglones(raiz)) == 5
    assert renglon_guardado(2, tempra) is None


# Agregar --------------------------------------------------------------------------------------


def test_agregar_un_medicamento_no_registrado(operador, demo):
    # Scenario: Agregar un medicamento que no está registrado (HU-03)
    conteo = conteo_de_carmen(demo)
    n = conteo.pk
    ventolin = demo.med["Ventolin"]
    v = ventolin.pk
    # El detalle ofrece agregar, con el action de la ruta (design, decisión 8)
    detalle = operador.get(url_detalle(n))
    assert detalle.status_code == 200
    assert detalle.context["form_agregar"] is not None
    agregar = uno_solo(buscar(arbol(detalle), "form", id="formulario-agregar"))
    assert agregar["attrs"].get("action") == f"/conteos/{n}/renglones/nuevo/", agregar["attrs"]
    # Y tiene su propia página
    assert operador.get(url_agregar(n)).status_code == 200

    respuesta = operador.post(url_agregar(n), {"medicamento": v, "cantidad_fisica": "2"})
    assert respuesta.status_code == 302
    assert respuesta["Location"] == f"/conteos/{n}/#renglon-{v}"
    assert renglon_guardado(n, ventolin) == (Decimal("2"), Decimal("0"), Decimal("2"))
    despues = operador.get(url_detalle(n))
    assert despues.status_code == 200
    raiz = arbol(despues)
    capturado(raiz, v, "0", "+2 · Sobrante", "text-bg-warning")
    assert f"{ventolin} agregado al conteo #{n}: 2 contadas, 0 registradas." in texto_de(raiz)


def test_agregar_con_htmx_recarga_el_detalle(operador, demo):
    # Scenario: Agregar con HTMX recarga el detalle (revisión de 5e7d800, M-A)
    conteo = conteo_de_carmen(demo)
    n = conteo.pk
    ventolin = demo.med["Ventolin"]
    # Un error responde solo el formulario de agregar
    con_error = operador.post(
        url_agregar(n), {"medicamento": ventolin.pk, "cantidad_fisica": "-1"}, headers=HTMX
    )
    assert con_error.status_code == 200
    assert "<html" not in con_error.content.decode()
    assert forma(con_error) == [("form", "formulario-agregar")], texto(con_error)[:300]
    assert MENSAJE_NEGATIVA in texto_de(elementos(con_error)[0])
    assert renglon_guardado(n, ventolin) is None
    # Guardar: HX-Redirect exactamente al detalle, sin ancla, para que la página se recargue
    respuesta = operador.post(
        url_agregar(n), {"medicamento": ventolin.pk, "cantidad_fisica": "2"}, headers=HTMX
    )
    assert respuesta.status_code == 200  # sin 302: HTMX lo seguiría dentro del <form>
    assert respuesta["HX-Redirect"] == f"/conteos/{n}/"
    assert "#" not in respuesta["HX-Redirect"]
    assert renglon_guardado(n, ventolin) == (Decimal("2"), Decimal("0"), Decimal("2"))


def test_agregar_en_un_conteo_cerrado(operador, demo):
    # Scenario: Agregar en un conteo cerrado (revisión de f064942, m10)
    antes = foto_de_los_conteos()
    respuesta = operador.get(url_agregar(1))
    assert url_agregar(1) == "/conteos/1/renglones/nuevo/"
    assert respuesta.status_code == 302
    assert respuesta["Location"] == "/conteos/1/"
    detalle = operador.get(url_detalle(1))
    assert detalle.status_code == 200
    assert texto_de(mensaje_de_error(arbol(detalle))) == CONTEO_1_CERRADO
    assert foto_de_los_conteos() == antes


# Cierre ---------------------------------------------------------------------------------------


def test_cerrar_el_conteo(operador, demo):
    # Scenario: Cerrar el conteo (HU-03)
    existencias_del_hogar = list(
        Existencia.objects.filter(entidad=demo.hogar).order_by("pk").values_list("pk", "saldo")
    )
    movimientos = Movimiento.objects.count()
    confirmacion = operador.get(url_cierre(2))
    assert confirmacion.status_code == 200
    contexto = confirmacion.context
    assert contexto["url_detalle"] == "/conteos/2/"
    assert sorted(nombre_de(r) for r in contexto["capturados"]) == [
        "Aspirina Protect",
        "Omeprazol",
        "Paracetamol",
    ]
    assert [nombre_de(r) for r in contexto["con_diferencia"]] == ["Omeprazol"]
    assert [nombre_de(r) for r in contexto["pendientes"]] == ["Losartán", "Tempra"]
    raiz = arbol(confirmacion)
    cierre = uno_solo(buscar(raiz, "div", id="cierre"))
    uno_solo(buscar(cierre, "form", action="/conteos/2/cierre/"))
    # Lo contado con su cifra, y lo que queda sin contar
    contados = textos(raiz, "contados")
    assert "Omeprazol 20 mg: 58" in contados, contados
    assert f"{demo.med['Paracetamol']}: 80" in contados, contados
    assert f"{demo.med['Aspirina Protect']}: 58" in contados, contados
    sin_contar = textos(raiz, "sin-contar")
    for nombre in ("Losartán", "Tempra"):
        assert str(demo.med[nombre]) in sin_contar, (nombre, sin_contar)
        assert nombre not in contados, (nombre, contados)

    respuesta = operador.post(url_cierre(2))
    assert respuesta.status_code == 302
    assert respuesta["Location"] == "/conteos/2/"
    conteo = ConteoFisico.objects.get(pk=2)
    assert conteo.estado == ConteoFisico.Estado.CERRADO
    assert conteo.cerrado_en is not None
    # Ya no se puede capturar ni modificar
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    assert detalle.context["cerrado"] is True
    assert detalle.context["puede_capturar"] is False
    visible = texto_de(arbol(detalle))
    assert CERRADO_2 in visible
    assert "Cerrado" in visible
    sin_edicion(detalle)
    # Las Existencias del Hogar no cambian (ADR-0015)
    assert (
        list(
            Existencia.objects.filter(entidad=demo.hogar).order_by("pk").values_list("pk", "saldo")
        )
        == existencias_del_hogar
    )
    assert Movimiento.objects.count() == movimientos


def test_cerrar_sin_renglones(operador, demo):
    # Scenario: Cerrar sin renglones (HU-03)
    conteo = conteo_de_carmen(demo)
    respuesta = operador.post(url_cierre(conteo.pk))
    assert respuesta.status_code == 200
    aviso = uno_solo(buscar(arbol(respuesta), data_test="error-formulario"))
    assert SIN_RENGLONES_AL_CERRAR in texto_de(aviso), texto_de(aviso)
    aviso_con_foco(aviso)
    assert ConteoFisico.objects.get(pk=conteo.pk).estado == ConteoFisico.Estado.EN_PROCESO


def test_cerrar_2_veces(operador):
    # Scenario: Cerrar 2 veces (TK-07, descripción técnica 3)
    # Sin follow=True (revisión de d54807e, N6): la respuesta misma del POST, sin redirección
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    cerrado_en = ConteoFisico.objects.get(pk=2).cerrado_en
    respuesta = operador.post(url_cierre(2))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    assert YA_CERRADO_2 in texto_de(raiz), texto(respuesta)
    # Sin formulario: la confirmación (#cierre) no tiene ningún <form>, y la página no tiene el
    # del cierre (la barra de base.html sí tiene el de "Cerrar sesión")
    cierre = uno_solo(buscar(raiz, "div", id="cierre"))
    assert YA_CERRADO_2 in texto_de(cierre), texto_de(cierre)
    assert not buscar(cierre, "form"), texto_de(cierre)
    assert not buscar(raiz, "form", action="/conteos/2/cierre/")
    assert ConteoFisico.objects.get(pk=2).cerrado_en == cerrado_en


# Resolver una diferencia ----------------------------------------------------------------------


def test_resolver_una_diferencia(operador, demo):
    # Scenario: Resolver una diferencia (HU-03)
    omeprazol = demo.med["Omeprazol"]
    o = omeprazol.pk
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    fila = fila_de(detalle, o)
    assert fila.url_resolver == BAJA_DE_OMEPRAZOL
    enlace = uno_solo(buscar(renglon(arbol(detalle), o), "a", data_test="resolver"))
    assert texto_de(enlace) == "Registrar baja"
    assert enlace["attrs"].get("href") == BAJA_DE_OMEPRAZOL
    # Los que cuadran y los pendientes no ofrecen nada
    for nombre in ("Aspirina Protect", "Paracetamol", "Losartán", "Tempra"):
        assert fila_de(detalle, demo.med[nombre].pk).url_resolver == "", nombre
        assert not buscar(renglon(arbol(detalle), demo.med[nombre].pk), data_test="resolver")

    # El formulario de baja de HU-01, ya llenado, y "Cancelar" vuelve al conteo
    formulario = operador.get(fila.url_resolver)
    assert formulario.status_code == 200
    raiz = arbol(formulario)
    assert elegida(raiz, "id_origen") == str(demo.hogar.pk)
    assert elegida(raiz, "id_medicamento") == str(o)
    assert valor_de(raiz, "id_cantidad") == "1"
    assert valor_de(raiz, "id_nota") == NOTA_CONTEO_2_RESOLUCION
    assert formulario.context["url_cancelar"] == "/conteos/2/"
    assert href_de_cancelar(formulario) == "/conteos/2/"

    respuesta = operador.post(
        fila.url_resolver,
        {
            "origen": demo.hogar.pk,
            "medicamento": o,
            "cantidad": "1",
            "motivo_baja": demo.motivo["MERMA"].pk,
            "nota": NOTA_CONTEO_2_RESOLUCION,
        },
    )
    # Guardar vuelve al conteo (revisión manual de TK-07, 1.2: supersede la decisión 1, que
    # llevaba al historial de la Entidad)
    assert respuesta.status_code == 302
    assert respuesta["Location"] == "/conteos/2/"
    assert respuesta["Location"] != HISTORIAL_DEL_HOGAR
    assert saldo(demo.hogar, omeprazol) == Decimal("58")
    baja = Movimiento.objects.latest("id")
    assert (baja.pk, baja.tipo, baja.nota) == (29, Movimiento.Tipo.BAJA, NOTA_CONTEO_2_RESOLUCION)
    assert baja.motivo_baja.clave == "MERMA"
    # El renglón conserva su foto y su diferencia
    assert renglon_guardado(2, omeprazol) == (Decimal("58"), Decimal("59"), Decimal("-1"))


def test_resolver_un_sobrante(operador, demo):
    # Scenario: Resolver un sobrante (HU-03, mecánica, paso 4)
    conteo = conteo_de_carmen(demo)
    n = conteo.pk
    ventolin = demo.med["Ventolin"]
    v = ventolin.pk
    services.capturar_renglon(conteo=conteo, medicamento=ventolin, cantidad_fisica=Decimal("2"))
    detalle = operador.get(url_detalle(n))
    assert detalle.status_code == 200
    fila = fila_de(detalle, v)
    partes = urlsplit(fila.url_resolver)
    assert partes.path == "/inventario/entradas/", fila.url_resolver
    parametros = parse_qs(partes.query)
    assert parametros["destino"] == [str(demo.carmen.pk)]
    assert parametros["medicamento"] == [str(v)]
    assert parametros["cantidad"] == ["2"]
    assert parametros["origen_entrada"] == ["OTRO"]
    assert parametros["entregado_por"] == [f"Conteo físico #{n}"]
    assert parametros["volver"] == [f"/conteos/{n}/"]
    # Guardar la entrada también vuelve al conteo (revisión manual de TK-07, 1.2)
    assert parametros["siguiente"] == [f"/conteos/{n}/"]
    li = renglon(arbol(detalle), v)
    capturado(arbol(detalle), v, "0", "+2 · Sobrante", "text-bg-warning")
    enlace = uno_solo(buscar(li, "a", data_test="resolver"))
    assert texto_de(enlace) == "Registrar entrada"
    assert enlace["attrs"].get("href") == fila.url_resolver
    # El formulario de Entrada, ya llenado
    formulario = operador.get(fila.url_resolver)
    assert formulario.status_code == 200
    raiz = arbol(formulario)
    assert elegida(raiz, "id_destino") == str(demo.carmen.pk)
    assert valor_de(raiz, "id_entregado_por") == f"Conteo físico #{n}"
    assert formulario.context["url_cancelar"] == f"/conteos/{n}/"

    # Para una residente egresada, no se ofrece
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 103",
        rol="app_owner",
    )
    egresada = operador.get(url_detalle(n))
    assert egresada.status_code == 200
    assert fila_de(egresada, v).url_resolver == ""
    raiz = arbol(egresada)
    # Control: el renglón sigue con su sobrante
    capturado(raiz, v, "0", "+2 · Sobrante", "text-bg-warning")
    assert not buscar(renglon(raiz, v), data_test="resolver")
    assert "Registrar entrada" not in texto_de(renglon(raiz, v))


def test_ya_registrado_despues_de_resolver(operador, demo):
    # Scenario: Ya registrado (revisiones de f064942, m7, y de 5e7d800, m4), con la cantidad
    # (revisión de d54807e, M3)
    omeprazol = demo.med["Omeprazol"]
    o = omeprazol.pk
    baja = servicios_inventario.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=omeprazol,
        cantidad=Decimal("1"),
        motivo=demo.motivo["MERMA"],
        nota=NOTA_CONTEO_2_RESOLUCION,
    )
    assert baja.pk == 29  # control: el siguiente Movimiento del mock
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    from apps.conteos.selectors import Resolucion

    assert list(fila_de(detalle, o).resuelto_con) == [
        Resolucion(movimiento_id=29, tipo=Movimiento.Tipo.BAJA, cantidad=Decimal("1"))
    ]
    li = renglon(arbol(detalle), o)
    assert dato(li, "resuelto-con") == "Ya registrado: #29 (1 dosis)", texto_de(li)
    # Dentro de #resultado-N, que es lo que reemplaza la captura
    assert dato(resultado(arbol(detalle), o), "resuelto-con") == "Ya registrado: #29 (1 dosis)"
    # Sigue ofreciendo "Registrar baja" (podría faltar más)
    assert texto_de(uno_solo(buscar(li, "a", data_test="resolver"))) == "Registrar baja"
    # Solo en Omeprazol
    assert len(buscar(arbol(detalle), data_test="resuelto-con")) == 1

    # Después de corregir la 29, ya no
    servicios_inventario.corregir(usuario=demo.operador, movimiento=baja)
    corregido = operador.get(url_detalle(2))
    assert corregido.status_code == 200
    assert not fila_de(corregido, o).resuelto_con
    li = renglon(arbol(corregido), o)
    assert not buscar(li, data_test="resuelto-con"), texto_de(li)
    assert not buscar(li, data_test="registrado"), texto_de(li)
    assert "Ya registrado" not in texto_de(li)
    assert texto_de(uno_solo(buscar(li, "a", data_test="resolver"))) == "Registrar baja"


def test_dado_de_baja_con_saldo_0_sigue_pendiente(operador, demo):
    # Scenario: Dado de baja con saldo 0 (TK-07, decisión 2)
    tempra = demo.med["Tempra"]
    t = tempra.pk
    assert saldo(demo.hogar, tempra) == Decimal("0")
    ejecutar_sql("UPDATE medicamento SET activo = false WHERE id = %s", [t], rol="app_owner")
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    assert dato(resultado(raiz, t), "pendiente") == PENDIENTE
    li = renglon(raiz, t)
    assert texto_de(uno_solo(buscar(li, data_test="dado-de-baja"))) == "Dado de baja"
    assert not campo(li, t)["attrs"].get("value")
    # Se captura con 0
    respuesta = capturar(operador, t, "0")
    assert respuesta.status_code == 200
    assert forma(respuesta) == [("div", f"resultado-{t}")], texto(respuesta)[:300]
    comprobar_resultado(elementos(respuesta)[0], "0", CUADRA, "text-bg-success")
    assert renglon_guardado(2, tempra) == (Decimal("0"), Decimal("0"), Decimal("0"))


# Permisos -------------------------------------------------------------------------------------


def test_solo_lectura_no_cambia(consulta, demo):
    # Scenario: Usuario de solo lectura (HU-03), parte 2: cada POST, 403 y sin cambios
    # Control: con sesión, el detalle sí responde
    assert consulta.get(url_detalle(2)).status_code == 200
    antes = foto_de_los_conteos()
    losartan, ventolin = demo.med["Losartán"].pk, demo.med["Ventolin"].pk
    assert capturar(consulta, losartan, "20", htmx=False).status_code == 403
    con_htmx = capturar(consulta, losartan, "20")
    assert con_htmx.status_code == 403
    assert "HX-Redirect" not in con_htmx.headers
    assert consulta.get(url_agregar(2)).status_code == 403
    agregar = {"medicamento": ventolin, "cantidad_fisica": "2"}
    assert consulta.post(url_agregar(2), agregar).status_code == 403
    assert consulta.get(url_cierre(2)).status_code == 403
    assert consulta.post(url_cierre(2)).status_code == 403
    assert foto_de_los_conteos() == antes
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.EN_PROCESO


def test_permisos_y_404(client, como_app_user):
    # Scenario: Permiso antes que el conteo (ADR-0021)
    demo = como_app_user
    assert not ConteoFisico.objects.filter(pk=999).exists()
    # consulta.demo: el permiso se comprueba antes de buscar el conteo
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    assert client.get(url_cierre(999)).status_code == 403
    assert client.post(url_cierre(999)).status_code == 403
    # operador.demo: con permiso, el conteo inexistente da 404
    client.force_login(demo.operador)
    assert client.get(url_cierre(2)).status_code == 200  # control: la ruta existe
    agregar = {"medicamento": demo.med["Ventolin"].pk, "cantidad_fisica": "2"}
    assert capturar(client, demo.med["Losartán"].pk, "20", conteo=999).status_code == 404
    assert client.get(url_agregar(999)).status_code == 404
    assert client.post(url_agregar(999), agregar).status_code == 404
    assert client.get(url_cierre(999)).status_code == 404
    assert client.post(url_cierre(999)).status_code == 404


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión de d54807e y revisión manual de TK-07 (tk-07-ajustes-revision-2)
# ---------------------------------------------------------------------------------------------

MENSAJE_MAXIMO = "La cantidad no puede pasar de 99999999.99 dosis."
DADO_DE_BAJA_DEL_CATALOGO = "El medicamento está dado de baja del catálogo."
YA_REGISTRADO_29 = "Ya registrado: #29 (1 dosis)"
# "Movimientos registrados", no "Registrado" (revisión acotada de 587f388, menor 6): no se
# confunde con "Registradas: 59", la foto del saldo
REGISTRADO_1_DE_1 = "Movimientos registrados: 1 de 1 dosis · completo"
REGISTRADO_DE_MAS = "Movimientos registrados: 33 de 32.5 dosis · 0.5 de más"
REGISTRADO_FALTAN_3 = "Movimientos registrados: 2 de 5 dosis · faltan 3 por registrar"
TEXTO_VIEJO = "Registrado: "
MOVIMIENTOS_REGISTRADOS = "Movimientos registrados"
CARMEN_OCTUBRE = {"entidad": "103", "periodo_inicio": "2026-10-01", "periodo_fin": "2026-10-31"}
JOSE_OCTUBRE = {"entidad": "102", "periodo_inicio": "2026-10-01", "periodo_fin": "2026-10-31"}


def url_iniciar() -> str:
    return reverse("conteos:iniciar")


def desde_el_inicio_del_test(conteo_id: int) -> None:
    """creado_en del conteo en now(), la hora de inicio de la transacción del test (app_owner).

    Así cualquier Movimiento registrado en el test queda desde el inicio del conteo, ponga la
    base en fecha_hora la hora de la transacción o la de la sentencia.
    """
    ejecutar_sql(
        "UPDATE conteo_fisico SET creado_en = now() WHERE id = %s", [conteo_id], rol="app_owner"
    )


def nota_del_conteo(conteo_id: int) -> str:
    return f"Diferencia del conteo #{conteo_id}"


def baja_con_nota(demo, entidad, nombre: str, cantidad: str, nota: str):
    """Una baja por merma, con el servicio de TK-02 (como app_user)."""
    return servicios_inventario.dar_de_baja(
        usuario=demo.operador,
        origen=entidad,
        medicamento=demo.med[nombre],
        cantidad=Decimal(cantidad),
        motivo=demo.motivo["MERMA"],
        nota=nota,
    )


def usuario_con_permisos(username: str, *permisos: str):
    """Un usuario sin grupo con esos permisos sueltos ("app.codename"), releído sin caché."""
    usuario = usuario_nuevo(username)
    for permiso in permisos:
        app, codename = permiso.split(".")
        usuario.user_permissions.add(
            Permission.objects.get(content_type__app_label=app, codename=codename)
        )
    # Releído: el objeto anterior guarda en caché los permisos que tenía al consultarlos
    usuario = get_user_model().objects.get(pk=usuario.pk)
    assert not usuario.groups.exists()
    assert {f"{p.content_type.app_label}.{p.codename}" for p in usuario.user_permissions.all()} == (
        set(permisos)
    )
    return usuario


def falso_que_lanza(error, llamadas: list):
    """Un servicio falso que anota la llamada y lanza el error (la carrera, simulada)."""

    def falso(*args, **kwargs):
        llamadas.append((args, kwargs))
        raise error

    return falso


def mensajes_de_exito(raiz) -> list[str]:
    """El texto de los mensajes que no son de error (base.html: role="status")."""
    return [texto_de(n) for n in buscar(raiz, role="status")]


def conteo_de_carmen_con_eutirox_de_mas(demo):
    """Un conteo de Carmen con Eutirox 0.5 contadas contra 33 registradas (−32.5), y las bajas de
    32.5 y 0.5 con la nota del conteo: lo registrado pasa por 0.5 la diferencia."""
    eutirox = demo.med["Eutirox"]
    conteo = conteo_de_carmen(demo)
    n = conteo.pk
    desde_el_inicio_del_test(n)
    services.capturar_renglon(conteo=conteo, medicamento=eutirox, cantidad_fisica=Decimal("0.5"))
    # Control: la foto del saldo de Carmen (33) y la diferencia
    assert renglon_guardado(n, eutirox) == (Decimal("0.5"), Decimal("33"), Decimal("-32.5"))
    bajas = [
        baja_con_nota(demo, demo.carmen, "Eutirox", cantidad, nota_del_conteo(n))
        for cantidad in ("32.5", "0.5")
    ]
    assert saldo(demo.carmen, eutirox) == Decimal("0")  # control: las 2 bajas se registraron
    return conteo, bajas


# M1: el servicio rechaza en plena petición, y un POST alterado --------------------------------


def test_el_servicio_rechaza_la_captura_en_plena_peticion(operador, demo, monkeypatch):
    # Scenario: El servicio rechaza la captura en plena petición (revisión de d54807e, M1)
    # Regresión: la vista ya traduce las excepciones del servicio; el test fija esas ramas
    from apps.conteos.exceptions import CantidadInvalida, ConteoCerrado

    losartan = demo.med["Losartán"]
    l_ = losartan.pk
    assert l_ == 2  # control: #captura-2 es el <form> de Losartán
    # El conteo 2 está en proceso: el control previo de la vista deja pasar la captura
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.EN_PROCESO
    antes = foto_de_los_conteos()

    # Otro usuario cierra el conteo antes de que el servicio guarde el renglón
    cerrado = ConteoCerrado(conteo_id=2)
    assert str(cerrado) == CONTEO_2_CERRADO  # control: el mensaje del servicio
    llamadas: list = []
    monkeypatch.setattr(services, "capturar_renglon", falso_que_lanza(cerrado, llamadas))
    respuesta = capturar(operador, l_, "20")
    assert len(llamadas) == 1, llamadas  # control: la vista sí llamó al servicio
    assert respuesta.status_code == 200
    assert urlsplit(respuesta["HX-Redirect"]).path == "/conteos/2/", respuesta.headers
    assert "HX-Retarget" not in respuesta.headers
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    assert texto_de(mensaje_de_error(arbol(detalle))) == CONTEO_2_CERRADO
    # Sin HTMX, 302 al detalle
    sin_htmx = capturar(operador, l_, "20", htmx=False)
    assert len(llamadas) == 2, llamadas
    assert sin_htmx.status_code == 302
    assert urlsplit(sin_htmx["Location"]).path == "/conteos/2/", sin_htmx["Location"]
    assert foto_de_los_conteos() == antes

    # El servicio rechaza la cantidad: el mensaje, en el campo y con el foco
    excedida = CantidadInvalida(MENSAJE_MAXIMO)
    assert str(excedida) == MENSAJE_MAXIMO  # control
    assert excedida.campo == "cantidad_fisica"
    llamadas = []
    monkeypatch.setattr(services, "capturar_renglon", falso_que_lanza(excedida, llamadas))
    respuesta = capturar(operador, l_, "20")
    assert len(llamadas) == 1, llamadas
    assert respuesta.status_code == 200
    assert respuesta["HX-Retarget"] == "#captura-2"
    assert "HX-Redirect" not in respuesta.headers
    assert forma(respuesta) == [("form", "captura-2")], texto(respuesta)[:300]
    formulario = elementos(respuesta)[0]
    entrada = campo(formulario, l_)
    assert entrada["attrs"].get("value") == "20", entrada["attrs"]
    assert entrada["attrs"].get("aria-invalid") == "true", entrada["attrs"]
    assert "autofocus" in entrada["attrs"], entrada["attrs"]
    error = uno_solo(buscar(formulario, id=f"error-renglon-{l_}-cantidad_fisica"))
    assert texto_de(error) == MENSAJE_MAXIMO
    # Nada guardado
    assert foto_de_los_conteos() == antes
    assert renglon_guardado(2, losartan) is None


def test_una_captura_alterada_responde_400(operador, demo):
    # Scenario: Una captura alterada (revisión de d54807e, M1)
    # Regresión: la vista ya responde 400; el test fija esa rama
    ventolin = demo.med["Ventolin"]
    assert not Medicamento.objects.filter(pk=999).exists()
    # Ventolin no tiene Existencias (tampoco del Hogar), así que tg_medicamento_baja deja darlo
    # de baja del catálogo
    assert not Existencia.objects.filter(medicamento=ventolin).exists()
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE id = %s", [ventolin.pk], rol="app_owner"
    )
    assert not Medicamento.objects.get(pk=ventolin.pk).activo  # control
    antes = foto_de_los_conteos()
    for medicamento in ("abc", "999", str(ventolin.pk)):
        for htmx in (True, False):
            respuesta = capturar(operador, medicamento, "2", htmx=htmx)
            assert respuesta.status_code == 400, (medicamento, htmx, respuesta.status_code)
    assert foto_de_los_conteos() == antes
    assert renglon_guardado(2, ventolin) is None
    # Control: la misma captura con un renglón del conteo sí se guarda
    losartan = demo.med["Losartán"]
    assert capturar(operador, losartan.pk, "2").status_code == 200
    assert renglon_guardado(2, losartan) == (Decimal("2"), Decimal("20"), Decimal("-18"))


def test_el_servicio_rechaza_el_medicamento_al_agregar(operador, demo, monkeypatch):
    # Scenario: El servicio rechaza el Medicamento (revisión de d54807e, M1)
    # Regresión: la vista ya pone el DatoInvalido del servicio en su campo
    from apps.conteos.exceptions import DatoInvalido

    conteo = conteo_de_carmen(demo)
    n = conteo.pk
    ventolin = demo.med["Ventolin"]
    # Se da de baja entre el formulario y el guardado: el formulario lo acepta, el servicio no
    error = DatoInvalido("medicamento", DADO_DE_BAJA_DEL_CATALOGO)
    assert error.campo == "medicamento"  # control
    assert str(error) == DADO_DE_BAJA_DEL_CATALOGO
    llamadas: list = []
    monkeypatch.setattr(services, "capturar_renglon", falso_que_lanza(error, llamadas))
    respuesta = operador.post(
        url_agregar(n), {"medicamento": ventolin.pk, "cantidad_fisica": "2"}, headers=HTMX
    )
    assert len(llamadas) == 1, llamadas  # control: el formulario era válido
    assert respuesta.status_code == 200
    assert "HX-Redirect" not in respuesta.headers
    assert forma(respuesta) == [("form", "formulario-agregar")], texto(respuesta)[:300]
    formulario = elementos(respuesta)[0]
    assert dato(formulario, "error-medicamento") == DADO_DE_BAJA_DEL_CATALOGO
    # Nada agregado
    assert renglon_guardado(n, ventolin) is None
    assert not DetalleConteo.objects.filter(conteo_id=n).exists()


# M2: permisos parciales de escritura ----------------------------------------------------------


def test_permisos_parciales_de_escritura(client, como_app_user):
    # Scenario: Permisos parciales de escritura (revisión de d54807e, M2)
    # Regresión: cada vista ya exige su permiso exacto; el test fija cada uno por separado
    demo = como_app_user
    losartan, omeprazol = demo.med["Losartán"].pk, demo.med["Omeprazol"].pk
    agregar = {"medicamento": demo.med["Ventolin"].pk, "cantidad_fisica": "2"}
    # Control: operador.demo, con todos los permisos, ve los campos, "Agregar" y "Cerrar conteo"
    client.force_login(demo.operador)
    detalle = client.get(url_detalle(2))
    assert detalle.status_code == 200
    html = detalle.content.decode()
    for marca in SIN_EDICION:
        assert marca in html, marca
    assert "Cerrar conteo" in texto_de(arbol(detalle))
    antes = foto_de_los_conteos()

    # Solo uno de los 2 permisos de la captura: ni captura ni agrega, y el detalle no lo ofrece
    for permiso in ("conteos.add_detalleconteo", "conteos.change_detalleconteo"):
        usuario = usuario_con_permisos(
            f"prueba.{permiso.split('.')[1]}", "conteos.view_conteofisico", permiso
        )
        client.force_login(usuario)
        assert capturar(client, losartan, "20").status_code == 403, permiso
        assert capturar(client, losartan, "20", htmx=False).status_code == 403, permiso
        assert client.get(url_agregar(2)).status_code == 403, permiso
        assert client.post(url_agregar(2), agregar).status_code == 403, permiso
        assert client.post(url_agregar(2), agregar, headers=HTMX).status_code == 403, permiso
        detalle = client.get(url_detalle(2))
        assert detalle.status_code == 200, permiso
        # Control: es el detalle real, con la diferencia de Omeprazol
        capturado(arbol(detalle), omeprazol, "59", FALTANTE_1, "text-bg-danger")
        html = detalle.content.decode()
        for marca in SIN_EDICION:
            assert marca not in html, (permiso, marca)
    assert foto_de_los_conteos() == antes

    # Iniciar sin cerrar: el cierre responde 403 y el detalle no ofrece "Cerrar conteo"
    iniciador = usuario_con_permisos(
        "prueba.solo.iniciar", "conteos.view_conteofisico", "conteos.add_conteofisico"
    )
    client.force_login(iniciador)
    assert client.get(url_cierre(2)).status_code == 403
    assert client.post(url_cierre(2)).status_code == 403
    assert client.post(url_cierre(2), headers=HTMX).status_code == 403
    detalle = client.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    capturado(raiz, omeprazol, "59", FALTANTE_1, "text-bg-danger")  # control
    assert "Cerrar conteo" not in texto_de(raiz)
    rutas = [urlsplit(a["attrs"].get("href") or "").path for a in buscar(raiz, "a")]
    assert rutas  # control: la página tiene enlaces (el menú, al menos)
    assert "/conteos/2/cierre/" not in rutas, rutas
    assert foto_de_los_conteos() == antes
    # Y sí inicia un conteo
    assert client.get(url_iniciar()).status_code == 200
    iniciado = client.post(url_iniciar(), CARMEN_OCTUBRE)
    assert iniciado.status_code == 302
    assert iniciado["Location"] == "/conteos/3/"
    nuevo = ConteoFisico.objects.get(pk=3)
    assert (nuevo.entidad_id, nuevo.usuario_id) == (demo.carmen.pk, iniciador.pk)

    # Cerrar sin iniciar: abre el cierre, pero iniciar responde 403
    cerrador = usuario_con_permisos(
        "prueba.solo.cerrar", "conteos.view_conteofisico", "conteos.change_conteofisico"
    )
    client.force_login(cerrador)
    cierre = client.get(url_cierre(2))
    assert cierre.status_code == 200
    uno_solo(buscar(arbol(cierre), "form", action="/conteos/2/cierre/"))
    cuantos = ConteoFisico.objects.count()
    assert client.get(url_iniciar()).status_code == 403
    # José Luis no tiene conteo en proceso: con el permiso, este POST sí iniciaría uno
    assert client.post(url_iniciar(), JOSE_OCTUBRE).status_code == 403
    assert client.post(url_iniciar(), JOSE_OCTUBRE, headers=HTMX).status_code == 403
    assert ConteoFisico.objects.count() == cuantos
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.EN_PROCESO


# M3: "Ya registrado" solo con lo que resuelve, y con el permiso de ver Movimientos ------------


def test_ya_registrado_solo_con_lo_que_resuelve(operador, demo):
    # Scenario: Ya registrado solo con lo que resuelve (revisión de d54807e, M3)
    omeprazol = demo.med["Omeprazol"]
    o = omeprazol.pk
    # Con la nota del conteo 2: una transferencia del Hogar a Carmen y una entrada al Hogar
    transferida = servicios_inventario.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=omeprazol,
        cantidad=Decimal("1"),
        nota=NOTA_CONTEO_2_RESOLUCION,
    )
    recibida = servicios_inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.hogar,
        medicamento=omeprazol,
        cantidad=Decimal("1"),
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar - farmacia local",
        nota=NOTA_CONTEO_2_RESOLUCION,
    )
    # Control: los 2 se registraron con la nota exacta, y el saldo del Hogar volvió a 59
    assert (transferida.tipo, recibida.tipo) == (
        Movimiento.Tipo.TRANSFERENCIA,
        Movimiento.Tipo.ENTRADA,
    )
    assert Movimiento.objects.filter(nota=NOTA_CONTEO_2_RESOLUCION).count() == 2
    assert saldo(demo.hogar, omeprazol) == Decimal("59")

    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    # Control: el renglón es el faltante de siempre, y sigue ofreciendo "Registrar baja"
    capturado(raiz, o, "59", FALTANTE_1, "text-bg-danger")
    li = renglon(raiz, o)
    assert texto_de(uno_solo(buscar(li, "a", data_test="resolver"))) == "Registrar baja"
    # Ni la transferencia ni la entrada resuelven un faltante
    assert not fila_de(detalle, o).resuelto_con
    assert not buscar(li, data_test="resuelto-con"), texto_de(li)
    assert not buscar(li, data_test="registrado"), texto_de(li)
    assert "Ya registrado" not in texto_de(li)

    # Una baja de 1 Omeprazol del Hogar con la nota sí, con su cantidad
    from apps.conteos.selectors import Resolucion

    baja = baja_con_nota(demo, demo.hogar, "Omeprazol", "1", NOTA_CONTEO_2_RESOLUCION)
    assert baja.pk not in (transferida.pk, recibida.pk)  # control
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    assert list(fila_de(detalle, o).resuelto_con) == [
        Resolucion(movimiento_id=baja.pk, tipo=Movimiento.Tipo.BAJA, cantidad=Decimal("1"))
    ]
    li = renglon(arbol(detalle), o)
    assert dato(li, "resuelto-con") == f"Ya registrado: #{baja.pk} (1 dosis)", texto_de(li)
    for otro in (transferida.pk, recibida.pk):
        assert f"#{otro}" not in dato(li, "resuelto-con"), otro


def test_ya_registrado_sin_permiso_de_ver_movimientos(client, como_app_user):
    # Scenario: Ya registrado sin permiso de ver Movimientos (revisión de d54807e, M3)
    demo = como_app_user
    o = demo.med["Omeprazol"].pk
    baja = baja_con_nota(demo, demo.hogar, "Omeprazol", "1", NOTA_CONTEO_2_RESOLUCION)
    assert baja.pk == 29  # control

    # Control: operador.demo, con inventario.view_movimiento, sí lo ve
    client.force_login(demo.operador)
    detalle = client.get(url_detalle(2))
    assert detalle.status_code == 200
    li = renglon(arbol(detalle), o)
    assert dato(li, "resuelto-con") == YA_REGISTRADO_29, texto_de(li)
    assert dato(li, "registrado") == REGISTRADO_1_DE_1, texto_de(li)

    usuario = usuario_con_permisos("prueba.sin.movimientos", "conteos.view_conteofisico")
    assert not usuario.has_perm("inventario.view_movimiento")  # control
    client.force_login(usuario)
    detalle = client.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    # Control: es el detalle real, con la diferencia de Omeprazol
    capturado(raiz, o, "59", FALTANTE_1, "text-bg-danger")
    fila = fila_de(detalle, o)
    assert not fila.resuelto_con
    assert not fila.resumen
    for marca in ("resuelto-con", "registrado"):
        assert not buscar(raiz, data_test=marca), (marca, texto(detalle))
    visible = texto_de(raiz)
    assert "Ya registrado" not in visible
    assert "Registrado:" not in visible
    assert MOVIMIENTOS_REGISTRADOS not in texto_de(renglon(raiz, o))


# Revisión manual, R2: lo registrado contra la diferencia --------------------------------------


def test_lo_registrado_contra_la_diferencia(operador, demo):
    # Scenario: Registrado completo (revisión manual de TK-07)
    # Scenario: Registrado de más (revisión manual de TK-07, 1.2 y 1.5)
    # Scenario: Falta por registrar (revisión manual de TK-07)
    o = demo.med["Omeprazol"].pk
    # Sin Movimientos que la resuelvan, ningún renglón muestra la línea
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    capturado(raiz, o, "59", FALTANTE_1, "text-bg-danger")  # control
    assert not buscar(raiz, data_test="registrado"), texto(detalle)
    assert not fila_de(detalle, o).resumen

    # Una baja de 1 Omeprazol del Hogar con la nota: completo
    baja_con_nota(demo, demo.hogar, "Omeprazol", "1", NOTA_CONTEO_2_RESOLUCION)
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    # Dentro de #resultado-N, que es lo que reemplaza la captura
    assert dato(resultado(raiz, o), "registrado") == REGISTRADO_1_DE_1
    assert fila_de(detalle, o).resumen == REGISTRADO_1_DE_1
    # La foto no cambia: sigue 59 registradas y "−1 · Faltante", y no se marca como resuelto
    capturado(raiz, o, "59", FALTANTE_1, "text-bg-danger")
    assert texto_de(uno_solo(buscar(renglon(raiz, o), "a", data_test="resolver"))) == (
        "Registrar baja"
    )
    # Solo en Omeprazol
    assert len(buscar(raiz, data_test="registrado")) == 1
    # El texto viejo ya no sale (revisión acotada de 587f388, menor 6), y la foto del saldo
    # conserva su propia palabra
    linea = dato(resultado(raiz, o), "registrado")
    assert linea.startswith(f"{MOVIMIENTOS_REGISTRADOS}: "), linea
    assert TEXTO_VIEJO not in linea, linea
    assert dato(resultado(raiz, o), "registradas") == "59"

    # Un conteo de Carmen: Eutirox de más y Ventolin con +5 al que le faltan 3
    eutirox, ventolin = demo.med["Eutirox"], demo.med["Ventolin"]
    e, v = eutirox.pk, ventolin.pk
    conteo, bajas = conteo_de_carmen_con_eutirox_de_mas(demo)
    n = conteo.pk
    services.capturar_renglon(conteo=conteo, medicamento=ventolin, cantidad_fisica=Decimal("5"))
    assert renglon_guardado(n, ventolin) == (Decimal("5"), Decimal("0"), Decimal("5"))  # control
    # Antes de la entrada, Ventolin no muestra la línea; Eutirox sí
    detalle = operador.get(url_detalle(n))
    assert detalle.status_code == 200
    assert not buscar(resultado(arbol(detalle), v), data_test="registrado")
    assert dato(resultado(arbol(detalle), e), "registrado") == REGISTRADO_DE_MAS

    entrada = servicios_inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=ventolin,
        cantidad=Decimal("2"),
        origen_entrada="OTRO",
        entregado_por=f"Conteo físico #{n}",
        nota=nota_del_conteo(n),
    )
    detalle = operador.get(url_detalle(n))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    # Eutirox: la foto y la diferencia no cambian, y lo registrado pasa por 0.5
    capturado(raiz, e, "33", f"{MENOS}32.5 · Faltante", "text-bg-danger")
    assert dato(resultado(raiz, e), "registrado") == REGISTRADO_DE_MAS
    assert fila_de(detalle, e).resumen == REGISTRADO_DE_MAS
    ya_registrado = dato(resultado(raiz, e), "resuelto-con")
    assert ya_registrado.startswith("Ya registrado: "), ya_registrado
    for baja, cantidad in zip(bajas, ("32.5", "0.5"), strict=True):
        assert f"#{baja.pk} ({cantidad} dosis)" in ya_registrado, ya_registrado
    # Ventolin: +5 con una entrada de 2
    capturado(raiz, v, "0", "+5 · Sobrante", "text-bg-warning")
    assert dato(resultado(raiz, v), "registrado") == REGISTRADO_FALTAN_3
    assert fila_de(detalle, v).resumen == REGISTRADO_FALTAN_3
    assert dato(resultado(raiz, v), "resuelto-con") == f"Ya registrado: #{entrada.pk} (2 dosis)"
    # Los pendientes de Carmen (Exelon y Paracetamol) no la muestran
    for nombre in ("Exelon", "Paracetamol"):
        pendiente(raiz, demo.med[nombre].pk)
        assert not buscar(renglon(raiz, demo.med[nombre].pk), data_test="registrado"), nombre
    # Ninguna línea de lo registrado de la página dice el texto viejo (menor 6)
    lineas = [texto_de(n) for n in buscar(raiz, data_test="registrado")]
    assert len(lineas) == 2, lineas  # control: Eutirox y Ventolin
    assert not [t for t in lineas if TEXTO_VIEJO in t], lineas


def test_lo_registrado_en_la_confirmacion_del_cierre(operador, demo):
    # Scenario: Lo registrado en la confirmación (revisión manual de TK-07, 1.5)
    eutirox = demo.med["Eutirox"]
    conteo, _ = conteo_de_carmen_con_eutirox_de_mas(demo)
    n = conteo.pk
    confirmacion = operador.get(url_cierre(n))
    assert confirmacion.status_code == 200
    from apps.conteos.views import Fila

    # El contexto: una Fila por renglón capturado, con su resumen
    filas = confirmacion.context["filas_capturadas"]
    assert all(isinstance(fila, Fila) for fila in filas), filas
    assert [nombre_de(fila.renglon) for fila in filas] == ["Eutirox"]
    assert [nombre_de(r) for r in confirmacion.context["capturados"]] == ["Eutirox"]  # control
    assert filas[0].resumen == REGISTRADO_DE_MAS
    # La página: el renglón contado de Eutirox, con su cifra y lo registrado
    raiz = arbol(confirmacion)
    contados = uno_solo(buscar(raiz, data_test="contados"))
    de_eutirox = uno_solo([li for li in buscar(contados, "li") if str(eutirox) in texto_de(li)])
    assert f"{eutirox}: 0.5" in texto_de(de_eutirox), texto_de(de_eutirox)
    assert REGISTRADO_DE_MAS in texto_de(de_eutirox), texto_de(de_eutirox)

    # Control: el conteo 2, sin Movimientos que resuelvan su diferencia, no lo muestra
    sin_resolver = operador.get(url_cierre(2))
    assert sin_resolver.status_code == 200
    assert "Omeprazol 20 mg: 58" in textos(arbol(sin_resolver), "contados")  # control
    assert "Registrado:" not in textos(arbol(sin_resolver), "contados")
    assert MOVIMIENTOS_REGISTRADOS not in textos(arbol(sin_resolver), "contados")
    assert all(not fila.resumen for fila in sin_resolver.context["filas_capturadas"])
    assert len(sin_resolver.context["filas_capturadas"]) == 3


# Revisión manual, R1: guardar la resolución vuelve al conteo ----------------------------------


def test_guardar_la_resolucion_vuelve_al_conteo(operador, demo):
    # Scenario: Volver al conteo al guardar (revisión manual de TK-07, 1.2)
    omeprazol = demo.med["Omeprazol"]
    o = omeprazol.pk
    detalle = operador.get(url_detalle(2))
    assert detalle.status_code == 200
    url_resolver = fila_de(detalle, o).url_resolver
    assert "siguiente=%2Fconteos%2F2%2F" in url_resolver, url_resolver
    assert parse_qs(urlsplit(url_resolver).query)["siguiente"] == ["/conteos/2/"]
    # El formulario se envía a su propia URL: action y hx-post llevan siguiente (design, 9)
    formulario = operador.get(url_resolver)
    assert formulario.status_code == 200
    atributos = uno_solo(buscar(arbol(formulario), "form", id="formulario-movimiento"))["attrs"]
    for atributo in ("action", "hx-post"):
        consulta_ = parse_qs(urlsplit(atributos.get(atributo) or "").query)
        assert consulta_.get("siguiente") == ["/conteos/2/"], (atributo, atributos)

    datos = {
        "origen": demo.hogar.pk,
        "medicamento": o,
        "cantidad": "1",
        "motivo_baja": demo.motivo["MERMA"].pk,
        "nota": NOTA_CONTEO_2_RESOLUCION,
    }
    respuesta = operador.post(url_resolver, datos)
    assert respuesta.status_code == 302
    assert respuesta["Location"] == "/conteos/2/"
    assert saldo(demo.hogar, omeprazol) == Decimal("58")
    # El conteo, con el mensaje de éxito y lo registrado
    vuelta = operador.get(respuesta["Location"])
    assert vuelta.status_code == 200
    raiz = arbol(vuelta)
    exitos = mensajes_de_exito(raiz)
    assert any(m.startswith("Baja registrada:") for m in exitos), exitos
    assert dato(resultado(raiz, o), "registrado") == REGISTRADO_1_DE_1
    assert dato(resultado(raiz, o), "resuelto-con") == YA_REGISTRADO_29
    capturado(raiz, o, "59", FALTANTE_1, "text-bg-danger")

    # Con HTMX, HX-Redirect al conteo
    con_htmx = operador.post(url_resolver, datos, headers=HTMX)
    assert con_htmx.status_code == 200  # sin 302: HTMX lo seguiría dentro del <form>
    assert con_htmx["HX-Redirect"] == "/conteos/2/"
    assert saldo(demo.hogar, omeprazol) == Decimal("57")


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión acotada de 587f388 (tk-07-ajustes-revision-3)
# ---------------------------------------------------------------------------------------------


def contar_capturas(monkeypatch) -> list:
    """Cuenta cada CapturaForm que se construye y delega en el __init__ original.

    Se parcha el __init__ de la clase (la que exporta apps.conteos.views), no el nombre del
    módulo: así cuenta también la que la vista construya por su form_class, que guarda la clase
    desde que se define y no vería un nombre del módulo reemplazado.
    """
    from apps.conteos.views import CapturaForm

    original = CapturaForm.__init__
    construidas: list = []

    def contando(self, *args, **kwargs):
        construidas.append(type(self).__name__)
        original(self, *args, **kwargs)

    monkeypatch.setattr(CapturaForm, "__init__", contando)
    return construidas


def test_la_captura_no_arma_un_formulario_de_mas(operador, demo, monkeypatch):
    # Nit de N6 (revisión acotada de 587f388; design, decisión 2): detalle interno, sin Scenario
    # Regresión: la captura correcta con HTMX ya responde sin dibujar otro formulario
    losartan = demo.med["Losartán"]
    l_ = losartan.pk
    assert l_ == 2  # control: #resultado-2 es el de Losartán
    construidas = contar_capturas(monkeypatch)

    respuesta = capturar(operador, l_, "20")
    assert respuesta.status_code == 200
    assert "HX-Retarget" not in respuesta.headers
    assert forma(respuesta) == [("div", "resultado-2")], texto(respuesta)[:300]
    comprobar_resultado(elementos(respuesta)[0], "20", CUADRA, "text-bg-success")
    assert renglon_guardado(2, losartan) == (Decimal("20"), Decimal("20"), Decimal("0"))
    # Como máximo el que valida el POST: ninguno más para dibujar
    normal = len(construidas)
    assert normal <= 1, construidas

    # Control: después de un error (habia_error=1) sí se dibuja el <form> limpio, así que el
    # contador ve al menos un CapturaForm más que en la respuesta normal
    construidas.clear()
    despues_de_error = capturar(operador, l_, "20", habia_error="1")
    assert despues_de_error.status_code == 200
    esperada = [("form", "captura-2"), ("div", "resultado-2")]
    assert forma(despues_de_error) == esperada, texto(despues_de_error)[:300]
    assert len(construidas) > normal, construidas


def test_un_sobrante_no_cuenta_las_bajas(operador, demo):
    # Scenario: Un sobrante no cuenta las bajas (revisión acotada de 587f388, nit 2)
    # Regresión: resuelto_con ya filtra por tipo también en el sobrante
    from apps.conteos.selectors import Resolucion

    ventolin = demo.med["Ventolin"]
    v = ventolin.pk
    conteo = conteo_de_carmen(demo)
    n = conteo.pk
    desde_el_inicio_del_test(n)
    services.capturar_renglon(conteo=conteo, medicamento=ventolin, cantidad_fisica=Decimal("2"))
    # Control: Carmen no tenía Ventolin, así que lo registrado es 0 y sobran 2
    assert renglon_guardado(n, ventolin) == (Decimal("2"), Decimal("0"), Decimal("2"))

    # Saldo para la baja: una entrada de 3 con otra nota, que no es del conteo
    compra = servicios_inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=ventolin,
        cantidad=Decimal("3"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
        nota="Inhalador nuevo que trajo la familia.",
    )
    assert compra.nota != nota_del_conteo(n)  # control
    baja = baja_con_nota(demo, demo.carmen, "Ventolin", "1", nota_del_conteo(n))
    # Control: la baja quedó con la nota exacta y es de Carmen
    assert (baja.tipo, baja.nota, baja.entidad_origen_id) == (
        Movimiento.Tipo.BAJA,
        nota_del_conteo(n),
        demo.carmen.pk,
    )
    assert saldo(demo.carmen, ventolin) == Decimal("2")

    detalle = operador.get(url_detalle(n))
    assert detalle.status_code == 200
    raiz = arbol(detalle)
    # Control: el renglón es el sobrante, con su foto (0) sin cambiar
    capturado(raiz, v, "0", "+2 · Sobrante", "text-bg-warning")
    fila = fila_de(detalle, v)
    assert not fila.resuelto_con, fila.resuelto_con
    assert not fila.resumen, fila.resumen
    li = renglon(raiz, v)
    for marca in ("resuelto-con", "registrado"):
        assert not buscar(li, data_test=marca), (marca, texto_de(li))
    assert "Ya registrado" not in texto_de(li)
    assert MOVIMIENTOS_REGISTRADOS not in texto_de(li)
    assert TEXTO_VIEJO not in texto_de(li)

    # Control: una entrada a Carmen con la nota del conteo sí lo marca
    entrada = servicios_inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=ventolin,
        cantidad=Decimal("2"),
        origen_entrada="OTRO",
        entregado_por=f"Conteo físico #{n}",
        nota=nota_del_conteo(n),
    )
    marcado = operador.get(url_detalle(n))
    assert marcado.status_code == 200
    assert list(fila_de(marcado, v).resuelto_con) == [
        Resolucion(movimiento_id=entrada.pk, tipo=Movimiento.Tipo.ENTRADA, cantidad=Decimal("2"))
    ]
    li = renglon(arbol(marcado), v)
    assert dato(li, "resuelto-con") == f"Ya registrado: #{entrada.pk} (2 dosis)", texto_de(li)
    # La baja no se suma: 2 de 2, completo (sin fijar la primera palabra, que es del menor 6)
    assert dato(li, "registrado").endswith(" 2 de 2 dosis · completo"), texto_de(li)
    assert f"#{baja.pk}" not in dato(li, "resuelto-con")
