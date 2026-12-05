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
300 ms). "Volver con el botón Atrás" se cubre con la petición de restauración del historial y
Vary.

Ajustes de la revisión de TK-03 (tk-03-ajustes-revision):
- M2: la paginación con 25 Existencias con saldo (las que faltan se registran en el test con
  registrar_entrada, como app_user), los enlaces que conservan los filtros y vuelven al inicio
  de #resultados, y la página fuera de rango. Rojo esperado: ?page=99 y ?page=abc responden 404
  y los enlaces no llevan hx-swap="innerHTML show:#resultados:top". El reparto 20 + 5 ya lo hace
  la paginación de TK-03: test_paginacion_de_20_con_25_existencias es de regresión (nunca se
  había ejecutado con más de 20 renglones).
- m2: Cache-Control con no-store, Vary con HX-History-Restore-Request y historyCacheSize en 0.
  Rojo esperado: la respuesta no trae Cache-Control, Vary solo dice HX-Request y htmx-config no
  tiene historyCacheSize.
- m3: "Medicamento: Losartán tableta 50 mg" con el enlace "Quitar". Rojo esperado: no se
  muestra. test_sin_medicamento_no_se_muestra_el_filtro nace en verde: es la guarda de que la
  línea no aparece siempre.
- m10: el aviso con hx-swap-oob="innerHTML:#aviso". Rojo esperado: hoy es hx-swap-oob="true".
  Por eso cambian aviso_oob y 2 aserciones de TK-03 (test_peticion_htmx_devuelve_solo_el_
  fragmento y test_busqueda_corta_no_cambia_la_lista), que exigían hx-swap-oob="true".
- Nit: submit en el hx-trigger del formulario. Rojo esperado: hoy no está.
- m8 (fecha en hora de Ciudad de México) y m5 (django_assert_num_queries) nacen en verde: son
  de regresión, porque TK-03 ya da ese comportamiento sin un test que lo fije.

Ajustes de la segunda revisión de TK-03 (tk-03-ajustes-revision-2):
- Mayor: test_sin_sesion_la_restauracion_del_historial_va_al_login. Rojo esperado: la vista
  responde a la restauración del historial sin sesión un 200 con HX-Redirect, que HTMX no sigue
  al restaurar y deja la página en blanco; se exige el 302 al login, sin HX-Redirect.
- Mayor: test_htmx_recarga_la_pagina_al_volver_atras. Rojo esperado: htmx-config no tiene
  refreshOnHistoryMiss.
"""

import html as html_lib
import json
import re
from datetime import UTC, datetime
from decimal import Decimal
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
from apps.catalogo.models import Medicamento
from apps.inventario import services
from apps.inventario.models import Existencia
from apps.inventario.selectors import buscar_existencias
from pruebas import ejecutar_sql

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


AVISO_OOB = 'hx-swap-oob="innerHTML:#aviso"'


def aviso_oob(html):
    """La etiqueta que cambia el contenido de #aviso fuera de banda y su contenido, o None.

    Es el elemento con hx-swap-oob="innerHTML:#aviso" (revisión de TK-03, m10), de cualquier
    etiqueta; el contenido llega hasta el primer cierre de esa etiqueta.
    """
    encontrado = re.search(
        r'(<(?P<tag>[a-z]+)\b[^>]*\bhx-swap-oob="innerHTML:#aviso"[^>]*>)(?P<contenido>.*?)'
        r"</(?P=tag)>",
        html,
        re.S,
    )
    return (encontrado.group(1), encontrado.group("contenido")) if encontrado else None


def visible(respuesta):
    """El texto de la respuesta, sin etiquetas, con las entidades decodificadas y los espacios
    reducidos a uno."""
    sin_etiquetas = re.sub(r"<[^>]+>", " ", respuesta.content.decode())
    return " ".join(html_lib.unescape(sin_etiquetas).split())


def enlace(documento, rotulo):
    """La etiqueta de apertura del primer <a> cuyo texto visible es rotulo, o None."""
    for etiqueta, contenido in re.findall(r"(<a\b[^>]*>)(.*?)</a>", documento, re.S):
        if " ".join(re.sub(r"<[^>]+>", " ", contenido).split()) == rotulo:
            return etiqueta
    return None


def atributo(etiqueta, nombre):
    """El valor decodificado de un atributo de una etiqueta, o None si no lo tiene."""
    encontrado = re.search(rf'(?<![\w-]){re.escape(nombre)}="([^"]*)"', etiqueta)
    return html_lib.unescape(encontrado.group(1)) if encontrado else None


def parametros(url):
    """La ruta y los parámetros (decodificados) de una URL."""
    partes = urlsplit(url)
    return partes.path, parse_qs(partes.query)


def configuracion_htmx(documento):
    """El JSON del <meta name="htmx-config"> de la página."""
    meta = re.search(r'<meta\b[^>]*\bname="htmx-config"[^>]*>', documento)
    assert meta, documento
    contenido = re.search(r"""\bcontent=(?:'([^']*)'|"([^"]*)")""", meta.group(0))
    assert contenido, meta.group(0)
    return json.loads(html_lib.unescape(contenido.group(1) or contenido.group(2)))


def llevar_a_25_existencias(demo):
    """Registra Entradas hasta tener 25 Existencias con saldo (el mock tiene 12).

    Con registrar_entrada, el servicio real (no se modifica el mock): primero a Carmen, de los
    Medicamentos activos que no tiene, y después a María y a José Luis si hiciera falta.
    """
    faltan = 25 - buscar_existencias().count()
    for entidad in (demo.carmen, demo.maria, demo.jose):
        tiene = set(
            Existencia.objects.filter(entidad=entidad).values_list("medicamento_id", flat=True)
        )
        for medicamento in Medicamento.objects.filter(activo=True).order_by("pk"):
            if faltan == 0:
                return
            if medicamento.pk in tiene:
                continue
            services.registrar_entrada(
                usuario=demo.operador,
                destino=entidad,
                medicamento=medicamento,
                cantidad=Decimal("5"),
                origen_entrada="FAMILIAR",
                entregado_por="Familiar de prueba",
            )
            faltan -= 1


@pytest.fixture
def cliente_con_25(cliente_consulta, como_app_user):
    """consulta.demo con sesión y 25 Existencias con saldo (26 con "Incluir sin saldo")."""
    llevar_a_25_existencias(como_app_user)
    # Control: la consulta sin filtros da 2 páginas, de 20 y de 5
    assert buscar_existencias().count() == 25
    assert buscar_existencias(incluir_sin_saldo=True).count() == 26
    return cliente_consulta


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
    # Borra el aviso anterior: vacía el contenido de #aviso fuera de banda (revisión de TK-03,
    # m10: antes era hx-swap-oob="true", que reemplazaba el nodo role="status" entero)
    aviso = aviso_oob(html)
    assert aviso is not None, html
    etiqueta, contenido = aviso
    assert AVISO_OOB in etiqueta
    assert contenido.strip() == ""
    assert 'hx-swap-oob="true"' not in html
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
# Paginación con más de 20 renglones (revisión de TK-03, M2)
# ---------------------------------------------------------------------------------------------


def test_paginacion_de_20_con_25_existencias(cliente_con_25):
    # Scenario: Paginación de 20 (TK-03, descripción técnica 3)
    # De regresión: la paginación de 20 existe desde TK-03, pero nunca se había ejecutado con
    # más de 20 renglones (se valida bajando a mano paginate_by)
    primera = cliente_con_25.get(URL)
    html = primera.content.decode()
    assert primera.status_code == 200
    assert primera.context["paginator"].count == 25
    assert primera.context["page_obj"].number == 1
    assert len(primera.context["existencias"]) == 20
    assert html.count(RENGLON) == 40  # 20 filas de la tabla + 20 tarjetas
    assert enlace(html, "Siguiente") is not None, html
    assert enlace(html, "Anterior") is None, html

    segunda = cliente_con_25.get(URL, {"page": "2"})
    html = segunda.content.decode()
    assert segunda.status_code == 200
    assert segunda.context["page_obj"].number == 2
    assert len(segunda.context["existencias"]) == 5
    assert html.count(RENGLON) == 10
    assert enlace(html, "Anterior") is not None, html
    assert enlace(html, "Siguiente") is None, html


def test_los_enlaces_de_pagina_conservan_los_filtros(cliente_con_25):
    # Scenario: Paginación de 20 (TK-03, descripción técnica 3): los 2 enlaces conservan los
    # filtros de la URL
    primera = cliente_con_25.get(URL, {"incluir_sin_saldo": "on"})
    assert primera.status_code == 200
    # Control: con "Incluir sin saldo" son 26 (Tempra del Hogar tiene saldo 0)
    assert primera.context["paginator"].count == 26
    siguiente_pagina = enlace(primera.content.decode(), "Siguiente")
    assert siguiente_pagina is not None, primera.content.decode()
    for nombre in ("href", "hx-get"):
        valor = atributo(siguiente_pagina, nombre)
        assert valor is not None, (nombre, siguiente_pagina)
        ruta, valores = parametros(valor)
        assert ruta == URL, valor
        assert valores.get("incluir_sin_saldo") == ["on"], valor
        assert valores.get("page") == ["2"], valor

    segunda = cliente_con_25.get(URL, {"incluir_sin_saldo": "on", "page": "2"})
    assert segunda.status_code == 200
    assert len(segunda.context["existencias"]) == 6
    anterior = enlace(segunda.content.decode(), "Anterior")
    assert anterior is not None, segunda.content.decode()
    for nombre in ("href", "hx-get"):
        valor = atributo(anterior, nombre)
        assert valor is not None, (nombre, anterior)
        ruta, valores = parametros(valor)
        assert ruta == URL, valor
        assert valores.get("incluir_sin_saldo") == ["on"], valor
        assert valores.get("page", ["1"]) == ["1"], valor


def test_los_enlaces_de_pagina_vuelven_al_inicio_de_los_resultados(cliente_con_25):
    # Scenario: Cambiar de página en vivo (revisión de TK-03, M2): la vista vuelve al inicio de
    # los resultados (design, decisión 3)
    primera = cliente_con_25.get(URL, headers=HTMX)
    segunda = cliente_con_25.get(URL, {"page": "2"}, headers=HTMX)
    assert primera.status_code == 200 and segunda.status_code == 200
    for respuesta, rotulo in ((primera, "Siguiente"), (segunda, "Anterior")):
        etiqueta = enlace(respuesta.content.decode(), rotulo)
        assert etiqueta is not None, (rotulo, respuesta.content.decode())
        assert atributo(etiqueta, "hx-target") == "#resultados", etiqueta
        assert atributo(etiqueta, "hx-swap") == "innerHTML show:#resultados:top", etiqueta


@pytest.mark.parametrize("cabeceras", [{}, HTMX], ids=["pagina", "fragmento"])
def test_pagina_fuera_de_rango(cliente_con_25, cabeceras):
    # Scenario: Página fuera de rango (revisión de TK-03, M2)
    respuesta = cliente_con_25.get(URL, {"page": "99"}, headers=cabeceras)
    assert respuesta.status_code == 200  # no un 404, que HTMX no muestra
    assert respuesta.context["page_obj"].number == 2  # la última
    assert len(respuesta.context["existencias"]) == 5
    respuesta = cliente_con_25.get(URL, {"page": "abc"}, headers=cabeceras)
    assert respuesta.status_code == 200
    assert respuesta.context["page_obj"].number == 1  # la primera
    assert len(respuesta.context["existencias"]) == 20


# ---------------------------------------------------------------------------------------------
# Historial y caché del navegador (revisión de TK-03, m2)
# ---------------------------------------------------------------------------------------------

RESPUESTAS = pytest.mark.parametrize(
    ("cabeceras", "q"),
    [({}, "losartan"), (HTMX, "losartan"), (HTMX, "lo"), (RESTAURAR_HISTORIAL, "losartan")],
    ids=["pagina", "fragmento", "aviso", "historial"],
)


@RESPUESTAS
def test_respuestas_sin_cache(cliente_consulta, cabeceras, q):
    # Scenario: Respuestas sin caché (revisión de TK-03, m2)
    respuesta = cliente_consulta.get(URL, {"q": q}, headers=cabeceras)
    assert respuesta.status_code == 200
    assert "no-store" in respuesta.get("Cache-Control", ""), respuesta.get("Cache-Control")


@RESPUESTAS
def test_toda_respuesta_varia_tambien_segun_la_restauracion_del_historial(
    cliente_consulta, cabeceras, q
):
    # Scenario: Volver con el botón Atrás (TK-03, criterio 7): las respuestas varían según
    # HX-Request y HX-History-Restore-Request
    respuesta = cliente_consulta.get(URL, {"q": q}, headers=cabeceras)
    assert respuesta.status_code == 200
    assert "hx-request" in vary(respuesta), respuesta.get("Vary")
    assert "hx-history-restore-request" in vary(respuesta), respuesta.get("Vary")


def test_htmx_no_guarda_instantaneas_del_historial(cliente_consulta):
    # Scenario: Respuestas sin caché (revisión de TK-03, m2): historyCacheSize en 0
    respuesta = cliente_consulta.get(URL)
    assert respuesta.status_code == 200
    configuracion = configuracion_htmx(respuesta.content.decode())
    assert configuracion.get("historyCacheSize") == 0, configuracion
    # Sigue sin el <style> del indicador (TK-03, design, decisión 7)
    assert configuracion.get("includeIndicatorStyles") is False, configuracion


def test_htmx_recarga_la_pagina_al_volver_atras(cliente_consulta):
    # Scenario: Respuestas sin caché (revisión de TK-03, m2): refreshOnHistoryMiss en true, para
    # que "Atrás" recargue la página completa desde el servidor (segunda revisión de TK-03,
    # mayor; design, decisión 1)
    respuesta = cliente_consulta.get(URL)
    assert respuesta.status_code == 200
    configuracion = configuracion_htmx(respuesta.content.decode())
    assert configuracion.get("refreshOnHistoryMiss") is True, configuracion
    # Control: es la configuración de la página, con historyCacheSize en 0
    assert configuracion.get("historyCacheSize") == 0, configuracion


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
    # El aviso llega fuera de banda, al contenido del contenedor del aviso (revisión de TK-03,
    # m10: antes era hx-swap-oob="true")
    aviso = aviso_oob(respuesta.content.decode())
    assert aviso is not None, respuesta.content.decode()
    assert MENSAJE_CORTO in " ".join(aviso[1].split())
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


@pytest.mark.parametrize("cabeceras", [{}, HTMX], ids=["pagina", "fragmento"])
def test_el_filtro_de_medicamento_se_ve_y_se_quita(cliente_consulta, como_app_user, cabeceras):
    # Scenario: El filtro de Medicamento se ve y se quita (revisión de TK-03, m3)
    losartan = como_app_user.med["Losartán"].pk
    respuesta = cliente_consulta.get(
        URL, {"q": "losartan", "medicamento": losartan}, headers=cabeceras
    )
    assert respuesta.status_code == 200
    # Control: el filtro sí se aplicó (2 renglones de Losartán, sin Cozaar)
    assert len(respuesta.context["existencias"]) == 2
    assert "Medicamento: Losartán tableta 50 mg" in visible(respuesta), visible(respuesta)
    quitar = enlace(respuesta.content.decode(), "Quitar")
    assert quitar is not None, respuesta.content.decode()
    ruta, valores = parametros(atributo(quitar, "href") or "")
    assert ruta == URL, quitar
    assert valores.get("q") == ["losartan"], quitar
    assert "medicamento" not in valores, quitar


@pytest.mark.parametrize("cabeceras", [{}, HTMX], ids=["pagina", "fragmento"])
def test_sin_medicamento_no_se_muestra_el_filtro(cliente_consulta, cabeceras):
    # Scenario: Sin Medicamento elegido no se muestra (revisión de TK-03, m3)
    # Nace en verde: es la guarda de que la línea no aparece siempre. La cabecera de la tabla
    # dice "Medicamento", sin dos puntos
    respuesta = cliente_consulta.get(URL, {"q": "losartan"}, headers=cabeceras)
    assert respuesta.status_code == 200
    # Control: la búsqueda trae sus 3 renglones
    assert len(respuesta.context["existencias"]) == 3
    assert "Medicamento:" not in visible(respuesta)
    assert enlace(respuesta.content.decode(), "Quitar") is None


def test_el_aviso_cambia_solo_su_contenido(cliente_consulta):
    # Scenario: El contenedor del aviso permanece (revisión de TK-03, m10)
    # En la página completa, un solo #aviso, con role="status"
    pagina = cliente_consulta.get(URL)
    assert pagina.status_code == 200
    contenedores = re.findall(r'<[a-z]+\b[^>]*\bid="aviso"[^>]*>', pagina.content.decode())
    assert len(contenedores) == 1, contenedores
    assert 'role="status"' in contenedores[0], contenedores[0]
    # El aviso (q=lo) y su borrado (q=losartan) cambian solo el contenido de #aviso
    for q, con_mensaje in (("lo", True), ("losartan", False)):
        respuesta = cliente_consulta.get(URL, {"q": q}, headers=HTMX)
        html = respuesta.content.decode()
        assert respuesta.status_code == 200
        assert AVISO_OOB in html, (q, html)
        assert 'hx-swap-oob="true"' not in html, (q, html)
        aviso = aviso_oob(html)
        assert aviso is not None, (q, html)
        contenido = " ".join(aviso[1].split())
        if con_mensaje:
            assert MENSAJE_CORTO in contenido, (q, contenido)
        else:
            assert contenido == "", (q, contenido)


def test_enter_en_buscar_lo_atiende_htmx(cliente_consulta):
    # Scenario: Enter busca sin recargar (revisión de TK-03, nit): HTMX atiende el submit del
    # formulario y cancela el envío nativo (design, decisión 7)
    respuesta = cliente_consulta.get(URL)
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    formulario = re.search(r'<form\b[^>]*\bid="filtros"[^>]*>', html, re.S)
    assert formulario, html
    disparo = atributo(formulario.group(0), "hx-trigger")
    assert disparo, formulario.group(0)
    eventos = [parte.split()[0] for parte in disparo.split(",") if parte.strip()]
    assert "submit" in eventos, disparo
    # Control: siguen los disparadores de TK-03 (escribir en "Buscar" y cambiar un filtro)
    assert "input" in eventos and "change" in eventos, disparo


def test_fecha_en_hora_de_ciudad_de_mexico(cliente_consulta, como_app_user):
    # Scenario: Fecha en hora de Ciudad de México (revisión de TK-03, m8)
    # De regresión: nace en verde, porque TK-03 ya formatea d/m/Y H:i en la zona del proyecto;
    # se valida cambiando a mano el formato de la plantilla o TIME_ZONE. La spec usa 15:00 UTC;
    # aquí 15:30, para comprobar también los minutos
    demo = como_app_user
    losartan = demo.med["Losartán"]
    # Dato de partida como app_owner: la fecha del último movimiento, en UTC
    ejecutar_sql(
        "UPDATE existencia SET actualizado_en = '2026-10-02 15:30:00+00' "
        "WHERE entidad_id = %s AND medicamento_id = %s",
        [demo.hogar.pk, losartan.pk],
        rol="app_owner",
    )
    # Control: la fecha quedó como se fijó
    existencia = Existencia.objects.get(entidad=demo.hogar, medicamento=losartan)
    assert existencia.actualizado_en == datetime(2026, 10, 2, 15, 30, tzinfo=UTC)
    respuesta = cliente_consulta.get(URL, {"q": "losartan"})
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    # El primer renglón de la tabla es el Losartán del Hogar (el Hogar va primero)
    filas_tabla = re.findall(r'<tr\b[^>]*data-test="existencia"[^>]*>(.*?)</tr>', html, re.S)
    assert len(filas_tabla) == 3, html
    primera = " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", filas_tabla[0])).split())
    assert settings.HOGAR_NOMBRE in primera and "Losartán" in primera, primera
    # 15:30 UTC son las 09:30 en Ciudad de México (UTC−6, sin horario de verano)
    assert "02/10/2026 09:30" in primera, primera
    assert "02/10/2026 15:30" not in visible(respuesta)  # no en UTC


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


def test_sin_sesion_la_restauracion_del_historial_va_al_login(client, db):
    # Scenario: Restauración del historial sin sesión (segunda revisión de TK-03, mayor)
    respuesta = client.get(URL, {"q": "losartan"}, headers=RESTAURAR_HISTORIAL)
    # La redirección normal al login, con la consulta en next: el XHR de HTMX la sigue
    assert respuesta.status_code == 302, (respuesta.status_code, respuesta.headers)
    assert siguiente(respuesta["Location"]) == ("/accounts/login/", "/existencias/?q=losartan")
    # Sin HX-Redirect: HTMX no lo sigue al restaurar el historial y dejaría la página en blanco
    assert "HX-Redirect" not in respuesta.headers, respuesta.headers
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


def test_sin_n_mas_1(cliente_consulta, django_assert_num_queries):
    # Scenario: Mismo número de consultas con 1 y con 13 renglones (TK-03, criterio 10)
    # Revisión de TK-03, m5: el número de la búsqueda de 1 renglón se exige con
    # django_assert_num_queries en la de 13. De regresión: TK-03 ya no tiene N+1 (se valida
    # quitando a mano el select_related del selector)
    # Una petición previa, para que ninguna caché de la primera petición cuente en una sola
    assert cliente_consulta.get(URL).status_code == 200
    with CaptureQueriesContext(connection) as uno:
        respuesta_uno = cliente_consulta.get(URL, {"q": "ACIDO"})
    # Control: 1 renglón, y la captura sí contó las consultas
    assert len(respuesta_uno.context["existencias"]) == 1
    assert len(uno) > 0
    with django_assert_num_queries(len(uno)):
        respuesta_todos = cliente_consulta.get(URL, {"incluir_sin_saldo": "on"})
    # Control: 13 renglones
    assert len(respuesta_todos.context["existencias"]) == 13
