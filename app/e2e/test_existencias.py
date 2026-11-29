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
"""

import re
import threading

import pytest
from django.db import connection
from playwright.sync_api import expect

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
    # Controles de al menos 44 px de alto, para tocarlos con el dedo
    casilla = pagina.locator(".form-check", has=pagina.locator("#id_incluir_sin_saldo"))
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
