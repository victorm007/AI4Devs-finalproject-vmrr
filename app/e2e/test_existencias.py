"""Flujo real en Chromium: búsqueda en vivo, aviso, celular, teclado y CSP (TK-03).

Extremo a extremo con Playwright, contra live_server (sin nginx: Django envía la misma CSP,
HB-04, así que la consola detecta un <script> o un estilo en línea). Las conexiones del servidor
de pruebas corren como app_user (e2e/conftest.py); el hilo de la prueba carga el mock como
app_owner. transaction=True porque el servidor usa otras conexiones, que no verían la
transacción del test, y serialized_rollback=True para que el vaciado final no borre el Hogar,
los grupos ni los motivos que crean las migraciones.

El fixture pagina recoge las excepciones de JavaScript y los mensajes de consola con
"Content Security Policy", y exige que no haya ninguno al terminar cada test.

Los renglones se cuentan con [data-test="existencia"]:visible: la tabla (escritorio) y las
tarjetas (celular) están las 2 en el HTML, y solo una se ve en cada ancho.

Rojo esperado: el login no lleva a /existencias/ (no existe la ruta), así que el fixture pagina
falla en to_have_url y ningún test de navegador llega a su cuerpo. test_el_servidor_corre_como_
app_user nace en verde con este conftest.py: es la prueba de que el conftest hace lo que dice.

Se comprueban fuera de pytest: "Los e2e corren en el contenedor de desarrollo" y "Producción
sin navegador" (comandos de docker), "El job e2e del CI prepara la base" (CI) y la revisión
manual en Firefox, a 390 px y con Lighthouse.

Ajustes de la revisión de TK-03 (tk-03-ajustes-revision):
- m1: test_celular_sin_desplazamiento_horizontal mide la etiqueta de "Incluir sin saldo"
  (label[for=id_incluir_sin_saldo]) en lugar del contenedor .form-check. Rojo esperado: la
  etiqueta mide unos 24 px.
- m10: test_el_contenedor_del_aviso_permanece. Rojo esperado: hx-swap-oob="true" reemplaza el
  nodo #aviso, así que el elemento tomado al principio queda desconectado.
- Nit: test_enter_busca_sin_recargar. Rojo esperado: Enter envía el formulario de forma nativa
  y recarga la página (la marca window.__sin_recarga desaparece).
- M2: test_cambiar_de_pagina_en_vivo (25 Existencias con saldo, registradas en el test con
  registrar_entrada desde el hilo de la prueba). Rojo esperado: sin "show:#resultados:top", la
  vista se queda abajo y el inicio de #resultados queda fuera de la pantalla.
- m2: test_atras_despues_de_cerrar_sesion nace en verde: cerrar sesión desde la barra hace
  navegaciones completas, y Atrás vuelve a pedir la página al servidor; lo protege de una
  regresión.
- m2: test_atras_con_la_sesion_cerrada_fuera_de_la_pagina reproduce el riesgo real: 2 búsquedas
  en vivo (2 entradas de historial que HTMX puso en el mismo documento), la sesión se borra sin
  navegar y "Atrás". Rojo esperado: HTMX restaura desde sessionStorage la instantánea de
  "losartan", con sus 3 renglones, sin pasar por el servidor. Verde esperado (corregido en la
  segunda revisión: historyCacheSize en 0 y refreshOnHistoryMiss en true): "Atrás" recarga la
  página completa, la vista sin sesión responde el 302 al login con la búsqueda en next y no
  queda ningún renglón (design de tk-03-ajustes-revision-2, decisión 1).

Ajustes de la segunda revisión de TK-03 (tk-03-ajustes-revision-2):
- Mayor: test_atras_con_la_sesion_cerrada_fuera_de_la_pagina exige llegar al login, con un next
  a /existencias/ con q=losartan, y el campo de usuario visible. Rojo esperado: HTMX pide la
  página con HX-History-Restore-Request, la vista responde un HX-Redirect que HTMX no sigue al
  restaurar, la URL se queda en ?q=losartan y la página en blanco (sin #id_username).
- Menor 1: test_atras_con_la_sesion_activa. Rojo esperado: HTMX restaura la búsqueda de
  "losartan" cambiando el body sin recargar la página, así que la marca window.__sin_recarga
  sigue en true.
"""

import re
import threading
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

import pytest
from django.db import connection
from playwright.sync_api import expect

from apps.catalogo.models import Medicamento
from apps.inventario import services
from apps.inventario.models import Existencia
from apps.inventario.selectors import buscar_existencias

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]

RENGLONES = '[data-test="existencia"]:visible'
MENSAJE_CORTO = "Escribe al menos 3 caracteres."


@pytest.fixture
def pagina(page, live_server, datos_demo):
    errores = []

    def en_consola(mensaje):
        if "Content Security Policy" in mensaje.text:  # violaciones de CSP
            errores.append(mensaje.text)

    page.on("pageerror", lambda error: errores.append(str(error)))  # excepciones de JavaScript
    page.on("console", en_consola)
    page.goto(f"{live_server.url}/accounts/login/")
    page.fill("#id_username", "consulta.demo")
    page.fill("#id_password", "DemoLectura2026!")
    page.click("button[type=submit]")
    expect(page).to_have_url(re.compile(r"/existencias/"))  # la página de inicio
    # Los scripts defer (HTMX) ya se ejecutaron y procesaron el formulario; sin esto, escribir o
    # pulsar Enter enseguida puede ganarle a HTMX
    page.wait_for_load_state("load")
    yield page
    assert errores == []


def buscar(pagina):
    return pagina.get_by_label("Buscar", exact=True)


def test_busqueda_en_vivo(pagina):
    # Scenario: Búsqueda en vivo en el navegador (TK-03, criterio 7)
    # Una marca en la ventana: si la página se recargara, desaparecería
    pagina.evaluate("window.marcaDeLaPrueba = 1")
    buscar(pagina).fill("losartan")
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))
    assert pagina.evaluate("window.marcaDeLaPrueba") == 1  # sin recargar la página


def test_busqueda_corta_muestra_aviso(pagina):
    # Scenario: Búsqueda demasiado corta (HU-02; TK-03, criterio 5)
    buscar(pagina).fill("losartan")
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))
    buscar(pagina).fill("lo")
    expect(pagina.get_by_text(MENSAJE_CORTO)).to_be_visible()
    # La lista y la URL no cambian
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))


def test_una_busqueda_valida_borra_el_aviso(pagina):
    # Scenario: Una búsqueda válida borra el aviso (TK-03, descripción técnica 3)
    buscar(pagina).fill("lo")
    expect(pagina.get_by_text(MENSAJE_CORTO)).to_be_visible()
    buscar(pagina).fill("losartan")
    # Primero los renglones: prueban que la respuesta ya llegó y se aplicó
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina.get_by_text(MENSAJE_CORTO)).to_be_hidden()


def test_la_url_de_los_filtros_funciona_sola(pagina, live_server):
    # Scenario: Página completa y fragmento (TK-03, criterio 7): la URL abierta en otra pestaña
    pagina.goto(f"{live_server.url}/existencias/?q=losartan")
    pagina.wait_for_load_state("load")  # HTMX ya procesó el formulario
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina.locator("#id_q")).to_have_value("losartan")


def test_celular_sin_desplazamiento_horizontal(pagina):
    # Scenario: Celular sin desplazamiento horizontal (TK-03, criterio 9)
    pagina.set_viewport_size({"width": 390, "height": 844})
    buscar(pagina).fill("paracetamol")
    expect(pagina.locator("ul.list-group [data-test=existencia]").first).to_be_visible()
    # Las tarjetas en lugar de la tabla: Paracetamol del Hogar y de Carmen
    expect(pagina.locator(RENGLONES)).to_have_count(2)
    expect(pagina.locator("table")).to_be_hidden()
    assert pagina.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    # Controles de al menos 44 px de alto, para tocarlos con el dedo. De "Incluir sin saldo" se
    # mide la etiqueta, que marca la casilla al tocarla (revisión de TK-03, m1): el contenedor
    # .form-check podía medir 44 px sin que la zona que se toca los midiera
    casilla = pagina.locator("label[for=id_incluir_sin_saldo]")
    for nombre, control in (
        ("Buscar", pagina.locator("#id_q")),
        ("Residente u Hogar", pagina.locator("#id_entidad")),
        ("Principio activo", pagina.locator("#id_principio_activo")),
        ("Incluir sin saldo", casilla),
    ):
        caja = control.bounding_box()
        assert caja is not None, nombre
        assert caja["height"] >= 44, (nombre, caja)


def test_navegacion_con_teclado(pagina):
    # Scenario: Navegación con teclado (TK-03, pruebas)
    buscar(pagina).focus()
    for campo in ("#id_entidad", "#id_principio_activo", "#id_incluir_sin_saldo"):
        pagina.keyboard.press("Tab")
        expect(pagina.locator(campo)).to_be_focused()


def test_pagina_compatible_con_la_csp(pagina):
    # Scenario: Página compatible con la CSP (TK-03, definición de hecho): en el navegador
    # HTMX se cargó desde static/ (la CSP no lo bloqueó)
    assert pagina.evaluate("typeof window.htmx") == "object"
    # Ni HTMX ni nadie insertó un <style>, que la CSP bloquearía
    assert pagina.evaluate("document.querySelectorAll('style').length") == 0
    # Una búsqueda en vivo, para que HTMX trabaje; el fixture comprueba que no hubo errores de
    # JavaScript ni violaciones de la CSP
    buscar(pagina).fill("losartan")
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    assert pagina.evaluate("document.querySelectorAll('style').length") == 0


def test_el_contenedor_del_aviso_permanece(pagina):
    # Scenario: El contenedor del aviso permanece (revisión de TK-03, m10)
    aviso = pagina.locator("#aviso").element_handle()
    assert aviso.get_attribute("role") == "status"
    buscar(pagina).fill("lo")
    expect(pagina.get_by_text(MENSAJE_CORTO)).to_be_visible()
    expect(pagina.locator("#aviso")).to_contain_text(MENSAJE_CORTO)
    # El mismo elemento: HTMX cambió su contenido, no lo reemplazó
    assert aviso.evaluate("e => e.isConnected")
    assert aviso.evaluate("e => e === document.querySelector('#aviso')")
    assert aviso.get_attribute("role") == "status"
    buscar(pagina).fill("losartan")
    # Primero los renglones: prueban que la respuesta ya llegó y se aplicó
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina.get_by_text(MENSAJE_CORTO)).to_have_count(0)
    expect(pagina.locator("#aviso")).to_have_text(re.compile(r"^\s*$"))
    assert aviso.evaluate("e => e.isConnected")
    assert aviso.evaluate("e => e === document.querySelector('#aviso')")
    assert aviso.get_attribute("role") == "status"


def test_enter_busca_sin_recargar(pagina):
    # Scenario: Enter busca sin recargar (revisión de TK-03, nit)
    # Una marca en la ventana: si Enter enviara el formulario de forma nativa, desaparecería
    pagina.evaluate("window.__sin_recarga = true")
    campo = buscar(pagina)
    campo.fill("losartan")
    campo.press("Enter")
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))
    assert pagina.evaluate("window.__sin_recarga === true")


def llevar_a_25_existencias(demo):
    """Registra Entradas hasta tener 25 Existencias con saldo (el mock tiene 12).

    Desde el hilo de la prueba (app_owner) y sin transacción envolvente: cada Entrada se
    confirma y el servidor de pruebas la ve. Primero a Carmen, de los Medicamentos activos que
    no tiene, y después a María y a José Luis si hiciera falta.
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


# El inicio de #resultados está dentro de la pantalla (con 1 px de tolerancia por los decimales)
INICIO_DE_RESULTADOS_VISIBLE = """() => {
    const arriba = document.querySelector('#resultados').getBoundingClientRect().top;
    return arriba >= -1 && arriba < window.innerHeight;
}"""


def test_cambiar_de_pagina_en_vivo(pagina, live_server, demo):
    # Scenario: Cambiar de página en vivo (revisión de TK-03, M2)
    llevar_a_25_existencias(demo)
    # Control: la consulta sin filtros tiene 2 páginas (20 y 5)
    assert buscar_existencias().count() == 25
    # 250 px de alto y no 600: la segunda página (5 renglones y la paginación) debe medir más
    # que la pantalla; si no, sin "show:" la página se acorta, el navegador sube hasta el final
    # y el inicio de #resultados queda a la vista igual
    pagina.set_viewport_size({"width": 1280, "height": 250})
    pagina.goto(f"{live_server.url}/existencias/")
    pagina.wait_for_load_state("load")  # HTMX ya procesó los enlaces de paginación
    expect(pagina.locator(RENGLONES)).to_have_count(20)
    pagina.evaluate("window.__sin_recarga = true")
    pagina.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    # Control: al final de la primera página, el inicio de los resultados quedó arriba, fuera
    # de la pantalla
    assert pagina.evaluate("document.querySelector('#resultados').getBoundingClientRect().top < 0")
    pagina.get_by_role("link", name="Siguiente").click()
    expect(pagina).to_have_url(re.compile(r"[?&]page=2(&|$)"))
    expect(pagina.locator(RENGLONES)).to_have_count(5)
    assert pagina.evaluate("window.__sin_recarga === true")  # sin recargar la página
    # HTMX desplaza después de asentar el contenido: se espera, no se mide una sola vez
    pagina.wait_for_function(INICIO_DE_RESULTADOS_VISIBLE, timeout=5000)


@pytest.mark.parametrize("forma", ["en_vivo", "por_url"])
def test_atras_despues_de_cerrar_sesion(pagina, live_server, forma):
    # Scenario: Atrás después de cerrar sesión (revisión de TK-03, m2; ADR-0021)
    # De regresión: nace en verde: cerrar sesión desde la barra hace navegaciones completas, y
    # Atrás vuelve a pedir la página al servidor; lo protege de una regresión
    # en_vivo: la búsqueda escrita, como en el Scenario; por_url: la misma búsqueda abierta como
    # página completa, que sin no-store el navegador podría guardar y mostrar con "Atrás"
    if forma == "en_vivo":
        buscar(pagina).fill("losartan")
    else:
        pagina.goto(f"{live_server.url}/existencias/?q=losartan")
        pagina.wait_for_load_state("load")  # HTMX ya procesó la página
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))
    pagina.get_by_role("button", name="Cerrar sesión").click()
    expect(pagina).to_have_url(re.compile(r"/accounts/login/"))
    pagina.go_back(wait_until="load")
    # Sin sesión, la consulta lleva al login: el formulario de acceso a la vista y ningún
    # renglón de Existencias
    expect(pagina.locator("#id_username")).to_be_visible()
    expect(pagina.locator(RENGLONES)).to_have_count(0)
    expect(pagina.locator('[data-test="existencia"]')).to_have_count(0)


def test_atras_con_la_sesion_cerrada_fuera_de_la_pagina(pagina):
    # Scenario: Atrás con la sesión cerrada fuera de la página (revisión de TK-03, m2; ADR-0021)
    # 2 búsquedas en vivo: HTMX pone 2 entradas de historial en el mismo documento, y sin
    # historyCacheSize en 0 guarda en sessionStorage la instantánea de la primera
    buscar(pagina).fill("losartan")
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))
    buscar(pagina).fill("paracetamol")
    # Paracetamol del Hogar y de Carmen (Tempra, con saldo 0, solo sale con "Incluir sin saldo")
    expect(pagina.locator(RENGLONES)).to_have_count(2)
    expect(pagina).to_have_url(re.compile(r"[?&]q=paracetamol(&|$)"))
    # La sesión desaparece sin navegar, como si se hubiera cerrado en otra pestaña o hubiera
    # vencido; sessionStorage sigue intacto
    pagina.context.clear_cookies()
    pagina.go_back()
    # "Atrás" recarga la búsqueda de "losartan" (refreshOnHistoryMiss), y sin sesión el servidor
    # lleva al login con esa búsqueda en next (segunda revisión de TK-03, mayor). to_have_url
    # reintenta mientras la página se recarga
    expect(pagina).to_have_url(re.compile(r"/accounts/login/\?"))
    partes = urlsplit(pagina.url)
    assert partes.path == "/accounts/login/", pagina.url
    # next es la URL que puso HTMX con hx-push-url, que lleva también los filtros vacíos
    # (entidad=&principio_activo=&medicamento=): se compara la búsqueda, no la cadena
    proxima = parse_qs(partes.query).get("next")
    assert proxima is not None and len(proxima) == 1, pagina.url
    destino = urlsplit(proxima[0])
    assert destino.path == "/existencias/", proxima
    assert parse_qs(destino.query).get("q") == ["losartan"], proxima
    # El formulario de acceso a la vista: no una página en blanco
    expect(pagina.locator("#id_username")).to_be_visible()
    # Ningún renglón de Existencias
    expect(pagina.locator(RENGLONES)).to_have_count(0)
    expect(pagina.locator('[data-test="existencia"]')).to_have_count(0)


def test_atras_con_la_sesion_activa(pagina):
    # Scenario: Atrás con la sesión activa (segunda revisión de TK-03, menor 1)
    # Una marca en la ventana: si "Atrás" recarga la página desde el servidor, desaparece
    pagina.evaluate("window.__sin_recarga = true")
    buscar(pagina).fill("losartan")
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))
    buscar(pagina).fill("paracetamol")
    # Paracetamol del Hogar y de Carmen (Tempra, con saldo 0, solo sale con "Incluir sin saldo")
    expect(pagina.locator(RENGLONES)).to_have_count(2)
    expect(pagina).to_have_url(re.compile(r"[?&]q=paracetamol(&|$)"))
    # Control: las búsquedas en vivo no recargan la página, así que la marca sigue
    assert pagina.evaluate("window.__sin_recarga === true")
    pagina.go_back()
    # Primero las aserciones que reintentan: solo se cumplen con la búsqueda de "losartan" ya
    # puesta (antes de la recarga, "Buscar" dice "paracetamol" y hay 2 renglones)
    expect(pagina.locator("#id_q")).to_have_value("losartan")
    expect(pagina.locator(RENGLONES)).to_have_count(3)
    expect(pagina).to_have_url(re.compile(r"[?&]q=losartan(&|$)"))
    # Con la página ya cargada, la marca desapareció: se recargó desde el servidor, no se
    # restauró cambiando el body
    pagina.wait_for_load_state("load")
    assert pagina.evaluate("window.__sin_recarga !== true")


def test_el_servidor_corre_como_app_user():
    # Scenario: El servidor de pruebas corre como app_user (TK-03, pruebas)
    # De regresión: nace en verde con e2e/conftest.py. Una conexión abierta en otro hilo, como
    # las de live_server, corre como app_user; la del hilo de la prueba, no
    resultado = {}

    def en_otro_hilo():
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_user")
                resultado["usuario"] = cursor.fetchone()[0]
        except Exception as error:  # se informa en el hilo principal
            resultado["error"] = repr(error)
        finally:
            connection.close()

    hilo = threading.Thread(target=en_otro_hilo)
    hilo.start()
    hilo.join(timeout=30)
    assert not hilo.is_alive()
    assert "error" not in resultado, resultado
    assert resultado["usuario"] == "app_user"
    # El hilo de la prueba sigue con el usuario de la sesión (app_owner), para cargar el mock y
    # vaciar las tablas
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user, session_user")
        actual, sesion = cursor.fetchone()
    assert actual != "app_user"
    assert actual == sesion
