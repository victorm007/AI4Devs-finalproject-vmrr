"""ExistenciasView: página completa, fragmento HTMX, avisos, permisos, CSP y consultas (TK-03).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django. Los tests con datos del
mock corren como app_user (como_app_user): el cliente de pruebas usa la misma conexión, dentro
de la transacción del test. Los de visitantes sin sesión no necesitan el mock y usan db.

Los usuarios entran con client.force_login() o con un POST al login, nunca con client.login(),
que no pasa por el backend de django-axes y falla (HB-08).

Los textos visibles se comparan con los espacios reducidos a uno, porque djLint parte las
líneas largas de las plantillas (design, riesgos).

Una consulta "toca existencia" si su SQL contiene "existencia" entre comillas dobles, como lo
escribe el ORM ("existencia"."saldo"); "v_conciliacion_existencia" u otras tablas no cuentan.

Rojo esperado: URL = reverse("inventario:existencias") falla al recolectar el módulo
(NoReverseMatch: 'inventario' is not a registered namespace) y ningún test llega a correr.

Fuera de pytest (se comprueban en el cierre): "El fragmento responde rápido" (curl, menos de
300 ms) y la paginación con más de 20 renglones (el mock tiene 13; aquí solo per_page == 20).
"Volver con el botón Atrás" se cubre con la petición de restauración del historial y Vary.
"""

import html as html_lib
import json
import re
from urllib.parse import parse_qs, urlsplit

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario

pytestmark = [pytest.mark.django_db, pytest.mark.http]
URL = reverse("inventario:existencias")
HTMX = {"HX-Request": "true"}
RESTAURAR_HISTORIAL = {"HX-Request": "true", "HX-History-Restore-Request": "true"}
MENSAJE_CORTO = "Escribe al menos 3 caracteres."
RENGLON = 'data-test="existencia"'


@pytest.fixture
def cliente_consulta(client, como_app_user):
    """consulta.demo (Solo lectura) con sesión, y la base como app_user."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture
def sin_grupo(db):
    return get_user_model().objects.create_user(
        "prueba.sin.grupo", password="Prueba-sin-grupo-2026"
    )


def texto(respuesta):
    """El HTML con los espacios y saltos de línea reducidos a uno."""
    return " ".join(respuesta.content.decode().split())


def plantillas(respuesta):
    return {plantilla.name for plantilla in respuesta.templates}


def toca_existencia(captura):
    return any('"existencia"' in consulta["sql"] for consulta in captura.captured_queries)


def vary(respuesta):
    return [valor.strip().lower() for valor in respuesta.get("Vary", "").split(",")]


def siguiente(url):
    """La ruta y el next (decodificado) de una URL de login."""
    partes = urlsplit(url)
    return partes.path, parse_qs(partes.query).get("next", [None])[0]


def aviso_oob(html):
    """La etiqueta <div id="aviso" ...> y su contenido, o None si no está."""
    encontrado = re.search(r'(<div\b[^>]*\bid="aviso"[^>]*>)(.*?)</div>', html, re.S)
    return (encontrado.group(1), encontrado.group(2)) if encontrado else None


# ---------------------------------------------------------------------------------------------
# Página completa y fragmento
# ---------------------------------------------------------------------------------------------


def test_la_url_de_la_consulta():
    # Scenario: Página completa y fragmento (TK-03, criterio 7): la ruta de la pantalla
    assert URL == "/existencias/"


def test_pagina_completa_para_solo_lectura(cliente_consulta):
    # Scenario: Página completa y fragmento (TK-03, criterio 7)
    # Scenario: Buscar sin acentos encuentra por nombre y por principio activo (HU-02)
    respuesta = cliente_consulta.get(URL, {"q": "losartan"})
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert {"base.html", "inventario/existencias.html"} <= plantillas(respuesta)
    assert "<html" in html
    assert html.count(RENGLON) == 6  # 3 filas de la tabla + 3 tarjetas
    renglones = [
        (e.entidad_id, e.medicamento.nombre_comercial, e.saldo)
        for e in respuesta.context["existencias"]
    ]
    assert renglones == [(1, "Losartán", 20), (102, "Cozaar", 32), (102, "Losartán", 10)]
    # El contexto del contrato: el formulario, la página y el paginador
    assert respuesta.context["form"].cleaned_data["q"] == "losartan"
    assert respuesta.context["page_obj"].number == 1
    assert respuesta.context["paginator"].count == 3


def test_peticion_htmx_devuelve_solo_el_fragmento(cliente_consulta):
    # Scenario: Página completa y fragmento (TK-03, criterio 7): por HTMX, solo el fragmento
    respuesta = cliente_consulta.get(URL, {"q": "losartan"}, headers=HTMX)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert "inventario/_resultados.html" in plantillas(respuesta)
    assert "inventario/existencias.html" not in plantillas(respuesta)
    assert "base.html" not in plantillas(respuesta)
    assert "<html" not in html
    assert html.count(RENGLON) == 6
    assert len(respuesta.context["existencias"]) == 3
    # Borra el aviso anterior: <div id="aviso" hx-swap-oob="true"> vacío
    aviso = aviso_oob(html)
    assert aviso is not None, html
    etiqueta, contenido = aviso
    assert 'hx-swap-oob="true"' in etiqueta
    assert contenido.strip() == ""
    # El fragmento tampoco trae JavaScript ni estilos en línea
    for script in re.findall(r"<script\b[^>]*>", html):
        assert "src=" in script, script
    assert " style=" not in html


def test_restaurar_el_historial_devuelve_la_pagina_completa(cliente_consulta):
    # Scenario: Volver con el botón Atrás (TK-03, criterio 7)
    respuesta = cliente_consulta.get(URL, {"q": "losartan"}, headers=RESTAURAR_HISTORIAL)
    assert respuesta.status_code == 200
    assert "inventario/existencias.html" in plantillas(respuesta)
    assert "<html" in respuesta.content.decode()
    assert "hx-request" in vary(respuesta)


@pytest.mark.parametrize(
    ("cabeceras", "q"),
    [({}, "losartan"), (HTMX, "losartan"), (HTMX, "lo"), (RESTAURAR_HISTORIAL, "losartan")],
    ids=["pagina", "fragmento", "aviso", "historial"],
)
def test_toda_respuesta_varia_segun_hx_request(cliente_consulta, cabeceras, q):
    # Scenario: Volver con el botón Atrás (TK-03, criterio 7): las respuestas varían según
    # HX-Request, para que el navegador no confunda la página con el fragmento
    respuesta = cliente_consulta.get(URL, {"q": q}, headers=cabeceras)
    assert respuesta.status_code == 200
    assert "hx-request" in vary(respuesta), respuesta.get("Vary")


def test_paginacion_de_20(cliente_consulta):
    # Scenario: Paginación de 20 (TK-03, descripción técnica 3): el tamaño de página. El mock
    # tiene 13 Existencias, así que los enlaces "Anterior" y "Siguiente" se revisan a mano
    respuesta = cliente_consulta.get(URL, {"incluir_sin_saldo": "on"})
    assert respuesta.status_code == 200
    assert respuesta.context["paginator"].per_page == 20
    assert respuesta.context["paginator"].count == 13
    assert len(respuesta.context["existencias"]) == 13


# ---------------------------------------------------------------------------------------------
# Búsqueda demasiado corta, estado vacío y filtros
# ---------------------------------------------------------------------------------------------


def test_busqueda_corta_no_cambia_la_lista(cliente_consulta):
    # Scenario: Búsqueda demasiado corta (HU-02; TK-03, criterio 5)
    with CaptureQueriesContext(connection) as corta:
        respuesta = cliente_consulta.get(URL, {"q": "lo"}, headers=HTMX)
    assert respuesta.status_code == 200
    assert respuesta["HX-Reswap"] == "none"
    assert respuesta["HX-Push-Url"] == "false"
    assert MENSAJE_CORTO in texto(respuesta)
    assert "inventario/_aviso.html" in plantillas(respuesta)
    assert "inventario/_resultados.html" not in plantillas(respuesta)
    # El aviso llega fuera de banda, al contenedor del aviso
    aviso = aviso_oob(respuesta.content.decode())
    assert aviso is not None and 'hx-swap-oob="true"' in aviso[0]
    # No se consultan las Existencias
    assert not toca_existencia(corta), [c["sql"] for c in corta.captured_queries]
    # Control: una búsqueda válida sí las consulta, así que la captura las detectaría
    with CaptureQueriesContext(connection) as valida:
        assert cliente_consulta.get(URL, {"q": "losartan"}, headers=HTMX).status_code == 200
    assert toca_existencia(valida)


def test_busqueda_de_mas_de_100_caracteres_no_consulta(cliente_consulta):
    # Requirement: Búsqueda demasiado corta (más de 100 caracteres se rechaza igual, sin
    # consultar)
    with CaptureQueriesContext(connection) as captura:
        respuesta = cliente_consulta.get(URL, {"q": "a" * 101}, headers=HTMX)
    assert respuesta.status_code == 200
    assert respuesta["HX-Reswap"] == "none"
    assert not toca_existencia(captura), [c["sql"] for c in captura.captured_queries]


def test_busqueda_corta_en_la_pagina_completa(cliente_consulta):
    # Scenario: Búsqueda demasiado corta (HU-02; TK-03, criterio 5): abierta sin HTMX
    respuesta = cliente_consulta.get(URL, {"q": "lo"})
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert "<html" in html
    assert MENSAJE_CORTO in texto(respuesta)
    assert RENGLON not in html


def test_estado_vacio(cliente_consulta):
    # Scenario: Sin resultados (HU-02; TK-03, criterio 6)
    respuesta = cliente_consulta.get(URL, {"q": "ibuprofeno"})
    html = texto(respuesta)
    assert respuesta.status_code == 200
    assert 'data-test="sin-resultados"' in html
    assert "No hay existencias que coincidan con la búsqueda." in html
    assert RENGLON not in html
    # El botón "Limpiar filtros" lleva a la consulta sin filtros
    assert re.search(r'<a\b[^>]*href="/existencias/"[^>]*>(?:(?!</a>).)*Limpiar filtros', html), (
        html
    )


def test_tempra_se_ve_agotado_con_incluir_sin_saldo(cliente_consulta):
    # Scenario: Medicamento con otro nombre comercial (HU-02; TK-03, criterio 3)
    # Scenario: Saldo 0 como agotado (TK-03, descripción técnica 5)
    respuesta = cliente_consulta.get(URL, {"q": "paracetamol", "incluir_sin_saldo": "on"})
    html = texto(respuesta)
    assert respuesta.status_code == 200
    nombres = [e.medicamento.nombre_comercial for e in respuesta.context["existencias"]]
    assert nombres == ["Paracetamol", "Tempra", "Paracetamol"]
    assert "Agotado" in html
    # El saldo en dosis, sin ceros sobrantes
    assert "80 dosis" in html
    assert "80.00" not in html


def test_lo_agotado_no_aparece_por_defecto(cliente_consulta):
    # Scenario: Lo agotado no aparece por defecto (HU-02, reglas de negocio)
    respuesta = cliente_consulta.get(URL, {"q": "paracetamol"})
    assert respuesta.status_code == 200
    # Control: la búsqueda sí trae los 2 Paracetamol con saldo
    assert len(respuesta.context["existencias"]) == 2
    assert "Tempra" not in texto(respuesta)
    assert "Agotado" not in texto(respuesta)


def test_existencias_de_un_residente_y_texto_libre(cliente_consulta, como_app_user):
    # Scenario: Residente y texto libre a la vez (HU-02, reglas de negocio)
    carmen = como_app_user.carmen.pk
    respuesta = cliente_consulta.get(URL, {"entidad": carmen, "q": "paracetamol"}, headers=HTMX)
    assert respuesta.status_code == 200
    renglones = [
        (e.entidad_id, e.medicamento.nombre_comercial, e.saldo)
        for e in respuesta.context["existencias"]
    ]
    assert renglones == [(carmen, "Paracetamol", 14)]


def test_filtro_por_medicamento(cliente_consulta, como_app_user):
    # Scenario: Filtro por Medicamento (TK-03, descripción técnica 2)
    losartan = como_app_user.med["Losartán"].pk
    # Cada renglón ofrece filtrar por su Medicamento: el enlace lleva medicamento=<id>
    html = cliente_consulta.get(URL, {"q": "losartan"}).content.decode()
    assert re.search(rf"[?&;]medicamento={losartan}(?!\d)", html), html
    respuesta = cliente_consulta.get(URL, {"medicamento": losartan}, headers=HTMX)
    assert respuesta.status_code == 200
    renglones = [(e.entidad_id, e.saldo) for e in respuesta.context["existencias"]]
    assert renglones == [(1, 20), (102, 10)]


@pytest.mark.parametrize("campo", ["entidad", "principio_activo", "medicamento"])
def test_filtros_invalidos_no_consultan(cliente_consulta, campo):
    # Scenario: Filtros inválidos no consultan (TK-03, descripción técnica 2)
    respuesta = cliente_consulta.get(URL, {campo: "999999"})
    html = respuesta.content.decode()
    assert respuesta.status_code == 200  # no un 500
    assert "<html" in html
    assert RENGLON not in html
    # Control: con un filtro que sí existe, la misma página muestra renglones
    assert RENGLON in cliente_consulta.get(URL, {"entidad": "103"}).content.decode()


# ---------------------------------------------------------------------------------------------
# Acceso
# ---------------------------------------------------------------------------------------------


def test_sin_sesion_al_login_y_de_vuelta(client, como_app_user):
    # Scenario: Sin sesión, al login y de vuelta (TK-03, criterio 8)
    respuesta = client.get(URL, {"q": "losartan"})
    assert respuesta.status_code == 302
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", "/existencias/?q=losartan")
    # Con un POST al login (no client.login(), por django-axes), vuelve a la consulta
    respuesta = client.post(
        reverse("login"),
        {
            "username": "consulta.demo",
            "password": "DemoLectura2026!",
            "next": "/existencias/?q=losartan",
        },
    )
    assert respuesta.status_code == 302
    assert respuesta.url == "/existencias/?q=losartan"
    # Y la consulta abre con la sesión iniciada
    pagina = client.get(respuesta.url)
    assert pagina.status_code == 200
    assert len(pagina.context["existencias"]) == 3


def test_sin_sesion_en_htmx_redirige_la_pagina_entera(client, db):
    # Scenario: Sesión vencida durante una búsqueda en vivo (TK-03, descripción técnica 3)
    respuesta = client.get("/existencias/?q=losartan&entidad=103", headers=HTMX)
    assert "HX-Redirect" in respuesta.headers, respuesta.headers
    assert respuesta["HX-Redirect"].startswith("/accounts/login/?next=")
    # La consulta completa en next, también lo que va después del primer "&"
    assert siguiente(respuesta["HX-Redirect"]) == (
        "/accounts/login/",
        "/existencias/?q=losartan&entidad=103",
    )
    assert RENGLON not in respuesta.content.decode()


@pytest.mark.parametrize("usuario", ["consulta.demo", "operador.demo"])
def test_los_2_grupos_pueden_consultar(client, como_app_user, usuario):
    # Scenario: Los 2 grupos pueden consultar (TK-03, descripción técnica 3)
    client.force_login(Usuario.objects.get(username=usuario))
    respuesta = client.get(URL)
    assert respuesta.status_code == 200
    # Control: la respuesta es la consulta, con las 12 Existencias con saldo
    assert len(respuesta.context["existencias"]) == 12


def test_sin_permiso_no_se_consulta(client, sin_grupo):
    # Scenario: Sin permiso no se consulta (TK-03, descripción técnica 3)
    client.force_login(sin_grupo)
    assert client.get(URL).status_code == 403
    # También por HTMX: tiene sesión, así que no se le manda al login
    respuesta = client.get(URL, {"q": "losartan"}, headers=HTMX)
    assert respuesta.status_code == 403
    assert "HX-Redirect" not in respuesta.headers


def test_la_raiz_con_sesion_lleva_a_existencias(cliente_consulta):
    # Scenario: La raíz lleva a la consulta de Existencias (TK-03, descripción técnica 6)
    respuesta = cliente_consulta.get("/")
    assert respuesta.status_code == 302
    assert respuesta.url == "/existencias/"


# ---------------------------------------------------------------------------------------------
# CSP, accesibilidad y menú
# ---------------------------------------------------------------------------------------------


def test_pagina_compatible_con_la_csp(cliente_consulta):
    # Scenario: Página compatible con la CSP (TK-03, definición de hecho)
    respuesta = cliente_consulta.get(URL)
    assert respuesta.status_code == 200
    # Sin el valor del token CSRF: es aleatorio y podría contener "cdn" (como test_login.py)
    html = re.sub(
        r'name="csrfmiddlewaretoken" value="[^"]*"',
        'name="csrfmiddlewaretoken"',
        respuesta.content.decode(),
    )
    # HTMX y la hoja propia, desde static/
    assert re.search(r'<script\b[^>]*\bsrc="[^"]*js/vendor/htmx\.min\.js"', html), html
    assert re.search(r'<link\b[^>]*\bhref="[^"]*css/app\.css"', html), html
    assert "cdn" not in html.lower()
    # Ningún <script> sin src, ni atributos style, ni elementos <style>
    for etiqueta in re.findall(r"<script\b[^>]*>", html):
        assert "src=" in etiqueta, etiqueta
    assert " style=" not in html
    assert "<style" not in html.lower()
    # HTMX no inserta su <style> del indicador (design, decisión 7)
    meta = re.search(r'<meta\b[^>]*\bname="htmx-config"[^>]*>', html)
    assert meta, html
    contenido = re.search(r"""\bcontent=(?:'([^']*)'|"([^"]*)")""", meta.group(0))
    assert contenido, meta.group(0)
    configuracion = json.loads(html_lib.unescape(contenido.group(1) or contenido.group(2)))
    assert configuracion["includeIndicatorStyles"] is False
    # La misma política CSP que nginx (HB-04)
    assert respuesta.headers["Content-Security-Policy"] == settings.CONTENT_SECURITY_POLICY


def test_cada_filtro_tiene_su_etiqueta_y_los_resultados_se_anuncian(cliente_consulta):
    # Requirement: Formulario de filtros de Existencias (cada uno con su <label>)
    respuesta = cliente_consulta.get(URL)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    for campo in ("id_q", "id_entidad", "id_principio_activo", "id_incluir_sin_saldo"):
        assert f'for="{campo}"' in html, campo
        assert f'id="{campo}"' in html, campo
    # El contenedor de resultados avisa a los lectores de pantalla cuando cambia
    resultados = re.search(r'<[a-z]+\b[^>]*\bid="resultados"[^>]*>', html)
    assert resultados, html
    assert 'aria-live="polite"' in resultados.group(0)


def test_el_menu_lleva_a_existencias(cliente_consulta):
    # Scenario: Barra con sesión iniciada (revisión de HB-08, hallazgo 1): la entrada
    # "Existencias" lleva a /existencias/
    html = texto(cliente_consulta.get(URL))
    assert re.search(r'<a\b[^>]*href="/existencias/"[^>]*>(?:(?!</a>).)*Existencias', html), html


def test_el_menu_oculta_existencias_sin_permiso(sin_grupo, como_app_user):
    # Requirement: Inicio y cierre de sesión (design, decisión 8): la entrada "Existencias" solo
    # se muestra con inventario.view_existencia
    def barra(usuario):
        peticion = RequestFactory().get("/")
        peticion.user = usuario
        return render_to_string("base.html", request=peticion)

    # Control: consulta.demo, que tiene el permiso, sí la ve
    assert 'href="/existencias/"' in barra(Usuario.objects.get(username="consulta.demo"))
    assert 'href="/existencias/"' not in barra(sin_grupo)


# ---------------------------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------------------------


def test_sin_n_mas_1(cliente_consulta):
    # Scenario: Mismo número de consultas con 1 y con 13 renglones (TK-03, criterio 10)
    # Una petición previa, para que ninguna caché de la primera petición cuente en una sola
    assert cliente_consulta.get(URL).status_code == 200
    with CaptureQueriesContext(connection) as uno:
        respuesta_uno = cliente_consulta.get(URL, {"q": "ACIDO"})
    with CaptureQueriesContext(connection) as todos:
        respuesta_todos = cliente_consulta.get(URL, {"incluir_sin_saldo": "on"})
    # Control: 1 y 13 renglones
    assert len(respuesta_uno.context["existencias"]) == 1
    assert len(respuesta_todos.context["existencias"]) == 13
    assert len(uno) == len(todos), (
        [c["sql"] for c in uno.captured_queries],
        [c["sql"] for c in todos.captured_queries],
    )
