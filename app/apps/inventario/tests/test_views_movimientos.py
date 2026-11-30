"""Formularios de Entrada, Transferencia y Baja por HTTP; acciones por renglón y menú (TK-04).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (como_app_user), porque las vistas escriben en movimiento. Los usuarios entran con
client.force_login() (no con client.login(), que no pasa por django-axes). Al terminar cada
test, v_conciliacion_existencia queda vacía (todo_cuadra_al_terminar, leída como app_owner,
como test_integracion.py: lo que se comprueba es el dato, no el privilegio).

Los cambios de estado de los datos de partida (egresar a José Luis) se hacen como app_owner con
ejecutar_sql, para que no dependan del privilegio.

El HTML se lee con un árbol mínimo de html.parser (arbol, buscar, texto_de): así los renglones,
las acciones y los campos se buscan por sus atributos (data-test, id, for) sin depender de cómo
djLint parta las líneas.

Saldos del mock (sección 3.4): Carmen (103), Eutirox 33 y Paracetamol 14; el Hogar (1),
Paracetamol 80 y Omeprazol 59; María (101), Atorvastatina 1; José Luis (102), Cozaar 32 y
Donepezilo 2. El mock tiene 28 Movimientos.

Rojo esperado: NoReverseMatch ('entrada', 'transferencia', 'baja' o 'historial' is not a valid
view function or pattern name) en cada test, porque las rutas se resuelven dentro de los tests.
Los de acciones por renglón y del menú fallan en sus aserciones: /existencias/ responde 200 sin
data-test="acciones" ni los enlaces nuevos del menú.
"""

from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from django.contrib.auth import get_user_model
from django.db import connection
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql, saldo

pytestmark = [pytest.mark.django_db, pytest.mark.http]

HTMX = {"HX-Request": "true"}
MOVIMIENTOS_DEL_MOCK = 28
FORMULARIOS = ["entrada", "transferencia", "baja"]
MENSAJE_INSUFICIENTE = "Existencia insuficiente: hay 1 dosis disponible."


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
    """Punto de integración 8: después de cualquier formulario, los saldos cuadran."""
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


# ---------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------


def url(nombre: str) -> str:
    return reverse(f"inventario:{nombre}")


def historial_de(entidad_id: int) -> str:
    return f"{reverse('inventario:historial')}?entidad={entidad_id}"


def siguiente(direccion):
    """La ruta y el next (decodificado) de una URL de login."""
    partes = urlsplit(direccion)
    return partes.path, parse_qs(partes.query).get("next", [None])[0]


def parametros(direccion):
    """La ruta y los parámetros (decodificados) de una URL."""
    partes = urlsplit(direccion)
    return partes.path, parse_qs(partes.query)


def egresar_a_jose_luis():
    """José Luis (102) egresa: fecha_baja es obligatoria fuera de ACTIVO (ck_residente_*)."""
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-20' "
        "WHERE entidad_id = 102",
        rol="app_owner",
    )
    # Control: la preparación sí egresó a José Luis
    assert ejecutar_sql("SELECT estado FROM residente WHERE entidad_id = 102") == [("EGRESADO",)]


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


def uno(nodo, tag=None, **atributos):
    encontrados = buscar(nodo, tag, **atributos)
    assert len(encontrados) == 1, (tag, atributos, len(encontrados))
    return encontrados[0]


def elegida(raiz, campo):
    """El value de la opción elegida del <select> id_<campo>, o None."""
    lista = uno(raiz, "select", id=f"id_{campo}")
    for opcion in buscar(lista, "option"):
        if "selected" in opcion["attrs"]:
            return opcion["attrs"].get("value")
    return None


def textos_de_opciones(raiz, campo) -> list[str]:
    return [texto_de(o) for o in buscar(uno(raiz, "select", id=f"id_{campo}"), "option")]


def valores_de_opciones(raiz, campo) -> list[str]:
    lista = uno(raiz, "select", id=f"id_{campo}")
    return [o["attrs"].get("value") for o in buscar(lista, "option")]


# ---------------------------------------------------------------------------------------------
# Entrada
# ---------------------------------------------------------------------------------------------


def test_entrada_entregada_por_un_familiar(operador, demo):
    # Scenario: Entrada entregada por un familiar (HU-01; TK-04, criterio 1)
    eutirox = demo.med["Eutirox"]
    ultimo_del_mock = Movimiento.objects.get(pk=MOVIMIENTOS_DEL_MOCK)
    respuesta = operador.post(
        url("entrada"),
        {
            "destino": demo.carmen.pk,
            "medicamento": eutirox.pk,
            "cantidad": "30",
            "origen_entrada": "FAMILIAR",
            "entregado_por": "Rosa Torres",
        },
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.carmen.pk)
    assert respuesta["Location"] == "/inventario/movimientos/?entidad=103"
    assert saldo(demo.carmen, eutirox) == Decimal("63")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
    entrada = Movimiento.objects.latest("id")
    assert entrada.tipo == Movimiento.Tipo.ENTRADA
    assert entrada.entidad_destino_id == demo.carmen.pk
    assert entrada.cantidad == Decimal("30")
    assert (entrada.usuario, entrada.entregado_por) == (demo.operador, "Rosa Torres")
    assert entrada.origen_entrada == "FAMILIAR"
    # La fecha y hora de la operación: posterior al último Movimiento del mock
    assert entrada.fecha_hora is not None
    assert entrada.fecha_hora > ultimo_del_mock.fecha_hora
    # El mensaje de éxito, en la página del historial
    historial = operador.get(respuesta["Location"])
    assert historial.status_code == 200
    assert "Entrada registrada: 30 dosis de Eutirox 100 mcg para Carmen Torres Vega." in visible(
        historial
    )


def test_entrada_a_un_residente_egresado(operador, demo):
    # Scenario: El destino solo ofrece entidades activas (TK-04, criterio 6)
    egresar_a_jose_luis()
    pagina = operador.get(url("entrada"))
    assert pagina.status_code == 200
    destinos = valores_de_opciones(arbol(pagina), "destino")
    assert str(demo.jose.pk) not in destinos
    assert str(demo.hogar.pk) in destinos
    respuesta = operador.post(
        url("entrada"),
        {
            "destino": demo.jose.pk,
            "medicamento": demo.med["Cozaar"].pk,
            "cantidad": "5",
            "origen_entrada": "FAMILIAR",
            "entregado_por": "Miguel Ramírez Soto",
        },
    )
    assert respuesta.status_code == 200
    assert "destino" in respuesta.context["form"].errors
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert saldo(demo.jose, demo.med["Cozaar"]) == Decimal("32")


# ---------------------------------------------------------------------------------------------
# Transferencia
# ---------------------------------------------------------------------------------------------


def test_transferencia_del_hogar_a_un_residente(operador, demo):
    # Scenario: Transferencia del Hogar a un residente (HU-01; TK-04, criterio 2)
    paracetamol = demo.med["Paracetamol"]
    respuesta = operador.post(
        url("transferencia"),
        {
            "origen": demo.hogar.pk,
            "destino": demo.carmen.pk,
            "medicamento": paracetamol.pk,
            "cantidad": "10",
        },
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.hogar.pk)
    assert saldo(demo.hogar, paracetamol) == Decimal("70")
    assert saldo(demo.carmen, paracetamol) == Decimal("24")
    # Un solo Movimiento, de tipo TRANSFERENCIA
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
    transferencia = Movimiento.objects.latest("id")
    assert transferencia.tipo == Movimiento.Tipo.TRANSFERENCIA
    assert transferencia.entidad_origen_id == demo.hogar.pk
    assert transferencia.entidad_destino_id == demo.carmen.pk
    assert transferencia.cantidad == Decimal("10")


def test_transferencia_a_la_misma_entidad(operador, demo):
    # Scenario: Transferencia a la misma entidad (HU-01; TK-04, criterio 5)
    respuesta = operador.post(
        url("transferencia"),
        {
            "origen": demo.hogar.pk,
            "destino": demo.hogar.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "1",
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.context["form"].errors["destino"] == [
        "El origen y el destino deben ser distintos."
    ]
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("80")


def test_transferencia_desde_un_residente_egresado(operador, demo):
    # Scenario: Un residente egresado cede sus sobrantes (TK-04, criterio 6)
    egresar_a_jose_luis()
    cozaar = demo.med["Cozaar"]
    respuesta = operador.post(
        url("transferencia"),
        {
            "origen": demo.jose.pk,
            "destino": demo.hogar.pk,
            "medicamento": cozaar.pk,
            "cantidad": "10",
        },
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.jose.pk)
    assert saldo(demo.jose, cozaar) == Decimal("22")
    assert saldo(demo.hogar, cozaar) == Decimal("10")


# ---------------------------------------------------------------------------------------------
# Baja
# ---------------------------------------------------------------------------------------------


def test_baja_mayor_que_la_existencia(operador, demo):
    # Scenario: Baja mayor que la existencia (HU-01; TK-04, criterio 3)
    atorvastatina = demo.med["Atorvastatina"]
    respuesta = operador.post(
        url("baja"),
        {
            "origen": demo.maria.pk,
            "medicamento": atorvastatina.pk,
            "cantidad": "5",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.context["form"].errors["cantidad"] == [MENSAJE_INSUFICIENTE]
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert saldo(demo.maria, atorvastatina) == Decimal("1")
    # Sin HTMX, el mismo formulario funciona con un envío normal: la página completa
    assert "<html" in respuesta.content.decode()


def test_el_error_del_servicio_marca_el_campo(operador, demo):
    # Scenario: El error responde 200 con el campo marcado (TK-04, descripción técnica 3)
    respuesta = operador.post(
        url("baja"),
        {
            "origen": demo.maria.pk,
            "medicamento": demo.med["Atorvastatina"].pk,
            "cantidad": "5",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
    )
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    cantidad = uno(raiz, "input", id="id_cantidad")
    assert cantidad["attrs"].get("aria-invalid") == "true", cantidad["attrs"]
    assert "is-invalid" in (cantidad["attrs"].get("class") or "").split(), cantidad["attrs"]
    errores = buscar(raiz, data_test="error-cantidad")
    assert errores, respuesta.content.decode()
    assert MENSAJE_INSUFICIENTE in texto_de(errores[0])
    # Control: los campos sin error no se marcan
    origen = uno(raiz, "select", id="id_origen")
    assert origen["attrs"].get("aria-invalid") != "true", origen["attrs"]


def test_baja_sin_motivo(operador, demo):
    # Scenario: Baja sin motivo (HU-01; TK-04, criterio 4)
    respuesta = operador.post(
        url("baja"),
        {"origen": demo.hogar.pk, "medicamento": demo.med["Paracetamol"].pk, "cantidad": "1"},
    )
    assert respuesta.status_code == 200
    assert respuesta.context["form"].errors["motivo_baja"] == ["Este campo es obligatorio."]
    errores = buscar(arbol(respuesta), data_test="error-motivo_baja")
    assert errores and "Este campo es obligatorio." in texto_de(errores[0])
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("80")


def test_la_baja_no_ofrece_el_motivo_de_correccion(operador):
    # Scenario: La baja no ofrece el motivo de corrección (TK-04, descripción técnica 2)
    pagina = operador.get(url("baja"))
    assert pagina.status_code == 200
    motivos = textos_de_opciones(arbol(pagina), "motivo_baja")
    assert "Consumo / administración" in motivos
    assert "Corrección de un movimiento" not in motivos


def test_baja_de_un_residente_egresado(operador, demo):
    # Scenario: Un residente egresado da de baja sus sobrantes (TK-04, criterio 6)
    egresar_a_jose_luis()
    pagina = operador.get(url("baja"))
    assert pagina.status_code == 200
    assert str(demo.jose.pk) in valores_de_opciones(arbol(pagina), "origen")
    respuesta = operador.post(
        url("baja"),
        {
            "origen": demo.jose.pk,
            "medicamento": demo.med["Donepezilo"].pk,
            "cantidad": "2",
            "motivo_baja": demo.motivo["EGRESO"].pk,
        },
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.jose.pk)
    assert saldo(demo.jose, demo.med["Donepezilo"]) == Decimal("0")


# ---------------------------------------------------------------------------------------------
# HTMX: fragmento con errores y HX-Redirect al guardar
# ---------------------------------------------------------------------------------------------


def test_con_htmx_el_error_responde_solo_el_formulario(operador, demo):
    # Scenario: Con HTMX, un error responde solo el formulario (TK-04, descripción técnica 3)
    respuesta = operador.post(
        url("baja"),
        {
            "origen": demo.maria.pk,
            "medicamento": demo.med["Atorvastatina"].pk,
            "cantidad": "5",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
        headers=HTMX,
    )
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert html.strip().startswith('<form id="formulario-movimiento"'), html[:200]
    assert "<html" not in html
    assert MENSAJE_INSUFICIENTE in visible(respuesta)
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_con_htmx_guardar_responde_hx_redirect(operador, demo):
    # Scenario: Guardar con HTMX responde HX-Redirect (TK-04, descripción técnica 3)
    respuesta = operador.post(
        url("baja"),
        {
            "origen": demo.hogar.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "2",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
        headers=HTMX,
    )
    assert respuesta.status_code == 200  # sin 302: HTMX lo seguiría dentro del <form>
    assert respuesta["HX-Redirect"] == historial_de(demo.hogar.pk)
    assert respuesta["HX-Redirect"] == "/inventario/movimientos/?entidad=1"
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("78")


@pytest.mark.parametrize("nombre", FORMULARIOS)
def test_doble_clic_el_formulario_descarta_el_segundo_envio(operador, nombre):
    # Scenario: Doble clic al guardar (HU-01; TK-04, criterio 9): el formulario lleva lo que
    # usa HTMX para descartar el segundo envío y desactivar el botón (design, decisión 6); el
    # doble clic real lo prueba test_doble_clic_registra_un_solo_movimiento (e2e)
    pagina = operador.get(url(nombre))
    assert pagina.status_code == 200
    formulario = uno(arbol(pagina), "form", id="formulario-movimiento")["attrs"]
    assert (formulario.get("method") or "").lower() == "post", formulario
    assert "hx-post" in formulario, formulario
    assert "drop" in (formulario.get("hx-sync") or ""), formulario
    assert formulario.get("hx-disabled-elt"), formulario


# ---------------------------------------------------------------------------------------------
# Prellenado por la URL
# ---------------------------------------------------------------------------------------------


def test_prellenado_por_la_url(operador, demo):
    # Scenario: Prellenado por la URL (punto de integración 15)
    respuesta = operador.get(
        f"{url('baja')}?origen=1&medicamento=5&cantidad=1&nota=Diferencia%20del%20conteo%20%232"
    )
    assert respuesta.status_code == 200
    # Control: los ids del mock son los de la URL
    assert demo.hogar.pk == 1 and demo.med["Omeprazol"].pk == 5
    raiz = arbol(respuesta)
    assert elegida(raiz, "origen") == "1"
    assert elegida(raiz, "medicamento") == "5"
    assert uno(raiz, "input", id="id_cantidad")["attrs"].get("value") == "1"
    nota = uno(raiz, id="id_nota")
    valor = nota["attrs"].get("value") if nota["tag"] == "input" else texto_de(nota)
    assert valor == "Diferencia del conteo #2"
    # Abre el formulario, no lo valida: sin errores aunque falte el motivo
    assert 'data-test="error-' not in respuesta.content.decode()


# ---------------------------------------------------------------------------------------------
# Accesibilidad y CSP
# ---------------------------------------------------------------------------------------------

ETIQUETAS = {
    "entrada": {
        "destino": "Para (residente u Hogar)",
        "medicamento": "Medicamento",
        "cantidad": "Cantidad (dosis)",
        "origen_entrada": "Quién lo entregó",
        "entregado_por": "Nombre de quien lo entregó",
        "nota": "Nota",
    },
    "transferencia": {
        "origen": "De",
        "destino": "Para",
        "medicamento": "Medicamento",
        "cantidad": "Cantidad (dosis)",
        "nota": "Nota",
    },
    "baja": {
        "origen": "De (residente u Hogar)",
        "medicamento": "Medicamento",
        "cantidad": "Cantidad (dosis)",
        "motivo_baja": "Motivo",
        "nota": "Nota",
    },
}


@pytest.mark.parametrize("nombre", FORMULARIOS)
def test_formularios_con_label_y_sin_javascript_en_linea(operador, nombre):
    # Scenario: Etiquetas y sin JavaScript en línea (TK-04, descripción técnica 8)
    respuesta = operador.get(url(nombre))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    for campo, etiqueta in ETIQUETAS[nombre].items():
        control = buscar(raiz, id=f"id_{campo}")
        assert len(control) == 1, (campo, len(control))
        etiquetas = buscar(raiz, "label", **{"for": f"id_{campo}"})
        assert len(etiquetas) == 1, (campo, len(etiquetas))
        assert texto_de(etiquetas[0]).startswith(etiqueta), (campo, texto_de(etiquetas[0]))
    # El botón "Guardar" envía el formulario
    botones = [
        b
        for b in buscar(uno(raiz, "form", id="formulario-movimiento"), "button")
        if texto_de(b) == "Guardar"
    ]
    assert botones, respuesta.content.decode()
    # Ningún <script> sin src, ni atributos on...=, ni estilos en línea (ADR-0002, CSP)
    for nodo in nodos(raiz):
        if nodo["tag"] == "script":
            assert nodo["attrs"].get("src"), nodo["attrs"]
        assert nodo["tag"] != "style"
        assert not [a for a in nodo["attrs"] if a.startswith("on")], (nodo["tag"], nodo["attrs"])
        assert "style" not in nodo["attrs"], (nodo["tag"], nodo["attrs"])


# ---------------------------------------------------------------------------------------------
# Acceso
# ---------------------------------------------------------------------------------------------


def test_solo_lectura_recibe_403(consulta, demo):
    # Scenario: Usuario de solo lectura (HU-01; TK-04, criterio 8)
    assert consulta.get(url("baja")).status_code == 403
    respuesta = consulta.post(
        url("baja"),
        {
            "origen": demo.hogar.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "1",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
    )
    assert respuesta.status_code == 403
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("80")
    # Tampoco abre los otros 2 formularios
    assert consulta.get(url("entrada")).status_code == 403
    assert consulta.get(url("transferencia")).status_code == 403
    # Control: con sesión, la consulta de Existencias sí responde (no es un 403 general)
    assert consulta.get(reverse("inventario:existencias")).status_code == 200


def test_sin_permiso_tambien_por_htmx_recibe_403(consulta, demo):
    # Requirement: Acceso a los formularios de Movimientos (con sesión y sin permiso, 403; no se
    # le manda al login)
    respuesta = consulta.post(
        url("baja"),
        {
            "origen": demo.hogar.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "1",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
        headers=HTMX,
    )
    assert respuesta.status_code == 403
    assert "HX-Redirect" not in respuesta.headers
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


@pytest.mark.parametrize("nombre", FORMULARIOS)
def test_sin_sesion_va_al_login(client, datos_demo, nombre):
    # Scenario: Sin sesión, al login (TK-04, criterio 10)
    ruta = f"{url(nombre)}?medicamento=5&nota=Diferencia"
    respuesta = client.get(ruta)
    assert respuesta.status_code == 302
    # La URL completa en next, también lo que va después del primer "&"
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", ruta)
    # Un POST directo tampoco registra nada
    respuesta = client.post(url(nombre), {"cantidad": "1"})
    assert respuesta.status_code == 302
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", url(nombre))
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_sesion_vencida_en_un_envio_htmx(client, demo):
    # Scenario: La sesión vence durante un envío con HTMX (TK-04, criterio 10)
    respuesta = client.post(
        url("baja"),
        {
            "origen": demo.hogar.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "1",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
        headers=HTMX,
    )
    assert "HX-Redirect" in respuesta.headers, respuesta.headers
    assert siguiente(respuesta["HX-Redirect"]) == ("/accounts/login/", url("baja"))
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


# ---------------------------------------------------------------------------------------------
# Acciones por renglón en Existencias (TK-04, descripción técnica 7)
# ---------------------------------------------------------------------------------------------

ACCIONES = {
    "Historial": ("historial", "entidad"),
    "Entrada": ("entrada", "destino"),
    "Transferir": ("transferencia", "origen"),
    "Baja": ("baja", "origen"),
}


def bloques_de_acciones(respuesta):
    return buscar(arbol(respuesta), data_test="acciones")


def sin_volver(valores: dict) -> dict:
    """Los parámetros de un enlace sin volver (tk-04-ajustes-revision-manual), que se prueba
    aparte en test_acciones_por_renglon_llevan_volver."""
    return {nombre: valor for nombre, valor in valores.items() if nombre != "volver"}


def test_acciones_por_renglon_para_lectura_y_escritura(operador, demo):
    # Requirement: Acciones en cada renglón de Existencias (operador.demo: "Historial",
    # "Entrada", "Transferir" y "Baja", prellenados con la Entidad y el Medicamento del renglón)
    paracetamol = demo.med["Paracetamol"].pk
    respuesta = operador.get(reverse("inventario:existencias"), {"q": "paracetamol"})
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    # Control: 2 renglones (el Paracetamol del Hogar y el de Carmen), en la tabla y en las tarjetas
    assert len(respuesta.context["existencias"]) == 2
    bloques = bloques_de_acciones(respuesta)
    assert len(bloques) == 4, html
    pares = []
    for bloque in bloques:
        de_bloque = enlaces(bloque)
        assert set(ACCIONES) <= set(de_bloque), de_bloque
        _, historial = parametros(de_bloque["Historial"][0]["href"])
        par = (int(historial["entidad"][0]), int(historial["medicamento"][0]))
        pares.append(par)
        for rotulo, (nombre, entidad) in ACCIONES.items():
            ruta, valores = parametros(de_bloque[rotulo][0]["href"])
            assert ruta == url(nombre), (rotulo, ruta)
            esperado = {entidad: [str(par[0])], "medicamento": [str(par[1])]}
            assert sin_volver(valores) == esperado, (rotulo, valores)
    assert sorted(pares) == sorted(
        [(demo.hogar.pk, paracetamol), (demo.carmen.pk, paracetamol)] * 2
    )
    # En el HTML, los "&" de los enlaces van escapados: se leen los href tal como vienen, sin
    # des-escapar (volver, si está, se ignora; va codificado, así que no lleva "&" propio)
    crudos = [trozo.split('"', 1)[0] for trozo in html.split('href="')[1:]]
    for entidad_id in (demo.hogar.pk, demo.carmen.pk):
        for rotulo, (nombre, entidad) in ACCIONES.items():
            de_la_accion = [crudo for crudo in crudos if crudo.startswith(f"{url(nombre)}?")]
            assert de_la_accion, rotulo
            for crudo in de_la_accion:
                assert "&" not in crudo.replace("&amp;", ""), (rotulo, crudo)
            esperado = {entidad: [str(entidad_id)], "medicamento": [str(paracetamol)]}
            del_renglon = [
                crudo
                for crudo in de_la_accion
                if sin_volver(parametros(crudo.replace("&amp;", "&"))[1]) == esperado
            ]
            assert del_renglon, (rotulo, entidad_id, de_la_accion)


def test_acciones_por_renglon_para_solo_lectura(consulta, demo):
    # Scenario: Solo lectura ve el historial sin registrar (TK-04, criterio 8)
    respuesta = consulta.get(reverse("inventario:existencias"), {"q": "paracetamol"})
    assert respuesta.status_code == 200
    bloques = bloques_de_acciones(respuesta)
    # Control: los 2 renglones, en la tabla y en las tarjetas, sí tienen sus acciones
    assert len(bloques) == 4, respuesta.content.decode()
    for bloque in bloques:
        de_bloque = enlaces(bloque)
        assert "Historial" in de_bloque, de_bloque
        ruta, _ = parametros(de_bloque["Historial"][0]["href"])
        assert ruta == url("historial")
        assert not {"Entrada", "Transferir", "Baja"} & set(de_bloque), de_bloque
    html = respuesta.content.decode()
    for nombre in ("entrada", "transferencia", "baja"):
        assert f'href="{url(nombre)}' not in html, nombre


def test_acciones_por_renglon_prellenan_el_formulario(operador, demo):
    # Scenario: Las acciones prellenan el formulario (TK-04, criterio 11)
    eutirox = demo.med["Eutirox"].pk
    respuesta = operador.get(reverse("inventario:existencias"), {"q": "eutirox"})
    assert respuesta.status_code == 200
    bloques = bloques_de_acciones(respuesta)
    assert bloques, respuesta.content.decode()
    baja = enlaces(bloques[0])["Baja"][0]["href"]
    formulario = operador.get(baja)
    assert formulario.status_code == 200
    raiz = arbol(formulario)
    assert elegida(raiz, "origen") == str(demo.carmen.pk)
    assert elegida(raiz, "medicamento") == str(eutirox)
    entrada = operador.get(enlaces(bloques[0])["Entrada"][0]["href"])
    assert entrada.status_code == 200
    raiz = arbol(entrada)
    assert elegida(raiz, "destino") == str(demo.carmen.pk)
    assert elegida(raiz, "medicamento") == str(eutirox)


def test_acciones_por_renglon_sin_consultas_extra(operador, django_assert_num_queries):
    # Requirement: Acciones en cada renglón de Existencias (design, decisión 11: con entidad_id y
    # medicamento_id, sin consultas extra; riesgo: test_sin_n_mas_1 de TK-03 como operador.demo)
    existencias = reverse("inventario:existencias")
    # Una petición previa, para que ninguna caché de la primera petición cuente en una sola
    assert operador.get(existencias).status_code == 200
    with CaptureQueriesContext(connection) as una:
        respuesta_una = operador.get(existencias, {"q": "ACIDO"})
    # Control: 1 renglón, con sus acciones, y la captura sí contó las consultas
    assert len(respuesta_una.context["existencias"]) == 1
    assert len(bloques_de_acciones(respuesta_una)) == 2
    assert len(una) > 0
    with django_assert_num_queries(len(una)):
        respuesta_todas = operador.get(existencias, {"incluir_sin_saldo": "on"})
    assert len(respuesta_todas.context["existencias"]) == 13
    assert len(bloques_de_acciones(respuesta_todas)) == 26


# ---------------------------------------------------------------------------------------------
# Menú (base.html)
# ---------------------------------------------------------------------------------------------

MENU = {
    "Historial": "historial",
    "Registrar entrada": "entrada",
    "Transferencia": "transferencia",
    "Baja": "baja",
}


def menu_de(cliente):
    """Los enlaces de una página sin renglones (sin acciones), agrupados por su texto."""
    respuesta = cliente.get(reverse("inventario:existencias"), {"q": "ibuprofeno"})
    assert respuesta.status_code == 200
    # Control: la búsqueda no trae renglones, así que no hay acciones que se confundan
    assert len(respuesta.context["existencias"]) == 0
    assert 'data-test="acciones"' not in respuesta.content.decode()
    return enlaces(arbol(respuesta))


def test_menu_lectura_y_escritura(operador):
    # Scenario: Menú de cada grupo (TK-04, descripción técnica 7): operador.demo
    de_pagina = menu_de(operador)
    for rotulo, nombre in MENU.items():
        assert rotulo in de_pagina, (rotulo, sorted(de_pagina))
        rutas = [parametros(a.get("href") or "")[0] for a in de_pagina[rotulo]]
        assert url(nombre) in rutas, (rotulo, rutas)


def test_menu_solo_lectura(consulta):
    # Scenario: Menú de cada grupo (TK-04, descripción técnica 7): consulta.demo
    de_pagina = menu_de(consulta)
    # Control: el menú está en la página
    assert "Existencias" in de_pagina, sorted(de_pagina)
    assert "Historial" in de_pagina, sorted(de_pagina)
    assert url("historial") in [parametros(a.get("href") or "")[0] for a in de_pagina["Historial"]]
    for rotulo in ("Registrar entrada", "Transferencia", "Baja"):
        assert rotulo not in de_pagina, rotulo


def test_menu_sin_permiso_no_muestra_el_historial(como_app_user):
    # Requirement: Menú de Movimientos según el permiso ("Historial" solo con view_movimiento),
    # con la barra de base.html dibujada para cada usuario, como test_el_menu_oculta_existencias_
    # sin_permiso de TK-03
    def barra(usuario):
        peticion = RequestFactory().get("/")
        peticion.user = usuario
        return render_to_string("base.html", request=peticion)

    sin_grupo = get_user_model().objects.create_user(
        "prueba.sin.grupo", password="Prueba-sin-grupo-2026"
    )
    # Control: operador.demo, que tiene los 2 permisos, ve los 4 enlaces
    con_permiso = barra(como_app_user.operador)
    for nombre in MENU.values():
        assert f'href="{url(nombre)}' in con_permiso, nombre
    sin_permiso = barra(sin_grupo)
    for nombre in MENU.values():
        assert f'href="{url(nombre)}' not in sin_permiso, nombre


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión manual de TK-04 (tk-04-ajustes-revision-manual)
#
# La nota es de hasta 1000 caracteres: el <textarea> lleva maxlength="1000" y una nota más
# larga que llega al servidor marca "nota" sin registrar nada. "Cancelar" lleva a la URL del
# parámetro volver si es una ruta del mismo sitio (contexto url_cancelar); si no, o sin volver, a
# /existencias/. Las acciones "Entrada", "Transferir" y "Baja" de cada renglón de Existencias
# agregan volver con la URL de la petición (con sus filtros). Guardar no cambia: sigue yendo al
# historial de la Entidad (PRG, punto de integración 15). El href de "Cancelar" se lee del árbol
# de html.parser, que ya des-escapa los &amp;.
#
# Rojo esperado:
# - test_nota_de_1001_caracteres_se_rechaza: 302 en vez de 200 (la nota no tiene límite).
# - test_el_campo_nota_lleva_maxlength (3 casos): el <textarea> no tiene maxlength.
# - test_cancelar_vuelve_a_la_busqueda_de_existencias (6 casos): "Cancelar" lleva siempre a
#   /existencias/.
# - test_volver_se_conserva_tras_un_error_del_servicio (2 casos): ídem, tras el error.
# - test_acciones_por_renglon_llevan_volver (4 casos): los enlaces del renglón no tienen volver.
#
# Regresión (nacen en verde; su control positivo es test_cancelar_vuelve_a_la_busqueda_de_
# existencias, que hoy falla):
# - test_nota_de_1000_caracteres_se_acepta: hoy la nota no tiene límite; fija que el límite no
#   quede por debajo de 1000 ni se recorte la nota.
# - test_sin_volver_cancelar_va_a_existencias: hoy "Cancelar" va siempre a /existencias/.
# - test_volver_de_otro_sitio_se_ignora: ídem (hoy volver se ignora del todo).
# - test_guardar_con_volver_sigue_yendo_al_historial: guardar ya va al historial de la Entidad.
#
# Ajuste de un test anterior de TK-04 (autorizado por el usuario):
# test_acciones_por_renglon_para_lectura_y_escritura exigía el conjunto exacto de parámetros y
# el href literal de cada acción, sin volver. Ahora compara con parse_qs sin volver (sin_volver)
# y lee los href crudos del HTML para seguir exigiendo los "&" escapados; sigue exigiendo la
# misma Entidad (destino/origen/entidad) y el mismo Medicamento en cada acción.
# ---------------------------------------------------------------------------------------------

NOTA_1000 = "n" * 1000
NOTA_1001 = "n" * 1001
EXISTENCIAS = "/existencias/"
OTROS_SITIOS = [
    "https://ejemplo.invalid/",
    "//ejemplo.invalid/",
    "/\\ejemplo.invalid/",  # el navegador lo trata como //ejemplo.invalid/
    "javascript:alert(1)",
]
VOLVER_A_EXISTENCIAS = [
    "/existencias/?q=eutirox",
    "/existencias/?q=paracetamol&incluir_sin_saldo=on&page=2",
]


def href_de_cancelar(respuesta) -> str:
    """El href del único enlace "Cancelar" de la respuesta (html.parser ya des-escapa &amp;)."""
    cancelar = [a for a in buscar(arbol(respuesta), "a") if texto_de(a) == "Cancelar"]
    assert len(cancelar) == 1, respuesta.content.decode()
    return cancelar[0]["attrs"].get("href")


def con_volver(ruta: str, volver: str) -> str:
    return f"{ruta}?{urlencode({'volver': volver})}"


def baja_de_paracetamol_del_hogar(demo, **extra) -> dict:
    return {
        "origen": demo.hogar.pk,
        "medicamento": demo.med["Paracetamol"].pk,
        "cantidad": "1",
        "motivo_baja": demo.motivo["CONSUMO"].pk,
        **extra,
    }


def baja_de_5_atorvastatina_de_maria(demo) -> dict:
    return {
        "origen": demo.maria.pk,
        "medicamento": demo.med["Atorvastatina"].pk,
        "cantidad": "5",
        "motivo_baja": demo.motivo["CONSUMO"].pk,
    }


def test_nota_de_1000_caracteres_se_acepta(operador, demo):
    # Scenario: Una nota de 1000 caracteres se acepta (ajustes de la revisión manual de TK-04)
    respuesta = operador.post(url("baja"), baja_de_paracetamol_del_hogar(demo, nota=NOTA_1000))
    assert respuesta.status_code == 302
    assert respuesta["Location"] == historial_de(demo.hogar.pk)
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
    baja = Movimiento.objects.latest("id")
    assert baja.tipo == Movimiento.Tipo.BAJA
    assert baja.nota == NOTA_1000
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("79")


def test_nota_de_1001_caracteres_se_rechaza(operador, demo):
    # Scenario: Una nota de 1001 caracteres se rechaza (ajustes de la revisión manual de TK-04)
    respuesta = operador.post(url("baja"), baja_de_paracetamol_del_hogar(demo, nota=NOTA_1001))
    assert respuesta.status_code == 200
    errores = respuesta.context["form"].errors
    assert "nota" in errores, errores
    # Solo la nota: los demás campos son los de la baja válida
    assert set(errores) == {"nota"}, errores
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("80")


@pytest.mark.parametrize("nombre", FORMULARIOS)
def test_el_campo_nota_lleva_maxlength(operador, nombre):
    # Scenario: El campo no deja escribir más de 1000 caracteres (ajustes de la revisión manual
    # de TK-04): Entrada, Transferencia y Baja (la Corrección, en test_views_historial.py)
    respuesta = operador.get(url(nombre))
    assert respuesta.status_code == 200
    nota = uno(arbol(respuesta), name="nota")
    assert nota["attrs"].get("maxlength") == "1000", (nombre, nota["attrs"])


@pytest.mark.parametrize("volver", VOLVER_A_EXISTENCIAS)
@pytest.mark.parametrize("nombre", FORMULARIOS)
def test_cancelar_vuelve_a_la_busqueda_de_existencias(operador, nombre, volver):
    # Requirement: Cancelar vuelve a la pantalla de origen (con sus filtros y su página)
    respuesta = operador.get(url(nombre), {"volver": volver})
    assert respuesta.status_code == 200
    assert href_de_cancelar(respuesta) == volver
    assert respuesta.context["url_cancelar"] == volver


@pytest.mark.parametrize("nombre", FORMULARIOS)
def test_sin_volver_cancelar_va_a_existencias(operador, nombre):
    # Scenario: Sin volver, Cancelar va al destino de siempre (ajustes de la revisión manual de
    # TK-04): los formularios abiertos desde el menú
    respuesta = operador.get(url(nombre))
    assert respuesta.status_code == 200
    assert href_de_cancelar(respuesta) == EXISTENCIAS


@pytest.mark.parametrize("volver", OTROS_SITIOS)
@pytest.mark.parametrize("nombre", FORMULARIOS)
def test_volver_de_otro_sitio_se_ignora(operador, nombre, volver):
    # Scenario: Una URL de otro sitio se ignora (ajustes de la revisión manual de TK-04)
    respuesta = operador.get(url(nombre), {"volver": volver})
    assert respuesta.status_code == 200
    assert href_de_cancelar(respuesta) == EXISTENCIAS
    # Ningún enlace de la página lleva a la URL de volver
    for a in buscar(arbol(respuesta), "a"):
        href = a["attrs"].get("href") or ""
        assert "ejemplo.invalid" not in href and not href.startswith("javascript:"), href


@pytest.mark.parametrize("cabeceras", [{}, HTMX], ids=["pagina", "htmx"])
def test_volver_se_conserva_tras_un_error_del_servicio(operador, demo, cabeceras):
    # Scenario: Volver se conserva tras un error (ajustes de la revisión manual de TK-04)
    volver = "/existencias/?q=atorvastatina"
    ruta = con_volver(url("baja"), volver)
    # El formulario se envía a su propia URL, así que el POST lleva volver (design, Context)
    pagina = operador.get(ruta)
    assert pagina.status_code == 200
    formulario = uno(arbol(pagina), "form", id="formulario-movimiento")["attrs"]
    for atributo in ("action", "hx-post"):
        valores = parametros(formulario.get(atributo) or "")[1]
        assert valores.get("volver") == [volver], (atributo, formulario)
    respuesta = operador.post(ruta, baja_de_5_atorvastatina_de_maria(demo), headers=cabeceras)
    assert respuesta.status_code == 200
    assert respuesta.context["form"].errors["cantidad"] == [MENSAJE_INSUFICIENTE]
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    assert href_de_cancelar(respuesta) == volver
    assert respuesta.context["url_cancelar"] == volver


@pytest.mark.parametrize(
    ("cabeceras", "codigo", "cabecera"),
    [({}, 302, "Location"), (HTMX, 200, "HX-Redirect")],
    ids=["pagina", "htmx"],
)
def test_guardar_con_volver_sigue_yendo_al_historial(operador, demo, cabeceras, codigo, cabecera):
    # Scenario: Guardar sigue yendo al historial (ajustes de la revisión manual de TK-04; punto
    # de integración 15)
    ruta = con_volver(url("baja"), "/existencias/?q=paracetamol")
    respuesta = operador.post(ruta, baja_de_paracetamol_del_hogar(demo), headers=cabeceras)
    assert respuesta.status_code == codigo
    assert respuesta[cabecera] == "/inventario/movimientos/?entidad=1"
    assert respuesta[cabecera] == historial_de(demo.hogar.pk)
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("79")


@pytest.mark.parametrize(
    "filtros", [{"q": "eutirox"}, {"q": "eutirox", "entidad": "103"}], ids=["q", "q-y-entidad"]
)
@pytest.mark.parametrize("cabeceras", [{}, HTMX], ids=["pagina", "htmx"])
def test_acciones_por_renglon_llevan_volver(operador, demo, cabeceras, filtros):
    # Scenario: Las acciones del renglón llevan volver (ajustes de la revisión manual de TK-04),
    # en la página completa y en el fragmento de la búsqueda en vivo. Con 2 filtros, volver los
    # conserva los 2 (el "&" de la URL de origen va codificado dentro de volver)
    respuesta = operador.get(reverse("inventario:existencias"), filtros, headers=cabeceras)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    # Control: con HTMX es el fragmento; sin HTMX, la página completa
    assert ("<html" in html) == (not cabeceras), html[:200]
    # Control: el renglón de Carmen (Eutirox), en la tabla y en las tarjetas
    bloques = bloques_de_acciones(respuesta)
    assert len(bloques) == 2, html
    for bloque in bloques:
        de_bloque = enlaces(bloque)
        for rotulo in ("Entrada", "Transferir", "Baja"):
            assert rotulo in de_bloque, (rotulo, sorted(de_bloque))
            nombre, entidad = ACCIONES[rotulo]
            ruta, valores = parametros(de_bloque[rotulo][0]["href"])
            assert ruta == url(nombre), (rotulo, ruta)
            # Sigue prellenado con la Entidad y el Medicamento del renglón
            assert valores.get(entidad) == [str(demo.carmen.pk)], (rotulo, valores)
            assert valores.get("medicamento") == [str(demo.med["Eutirox"].pk)], (rotulo, valores)
            assert len(valores.get("volver", [])) == 1, (rotulo, valores)
            volver = valores["volver"][0]
            assert volver.startswith(EXISTENCIAS), (rotulo, volver)
            ruta_volver, de_volver = parametros(volver)
            assert ruta_volver == EXISTENCIAS, (rotulo, volver)
            assert de_volver == {campo: [valor] for campo, valor in filtros.items()}, volver
