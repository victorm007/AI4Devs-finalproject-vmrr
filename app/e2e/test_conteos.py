"""Pantallas del conteo, foco del error general y menú en Chromium, como operador.demo (TK-07).

Extremo a extremo con Playwright, contra live_server (sin nginx: Django envía la misma CSP,
HB-04, así que la consola detecta un <script> o un estilo en línea). Las conexiones del servidor
de pruebas corren como app_user (e2e/conftest.py); el hilo de la prueba carga el mock y registra
los datos de partida con services.py como app_owner, sin transacción envolvente, así que el
servidor los ve. transaction=True porque el servidor usa otras conexiones, y
serialized_rollback=True para que el vaciado final no borre el Hogar, los grupos ni los motivos
que crean las migraciones.

El fixture pagina_operador (igual al de test_movimientos.py) entra como operador.demo, recoge
las excepciones de JavaScript y los mensajes de consola con "Content Security Policy", y exige
que no haya ninguno al terminar cada test. demo_e2e trae los ids que usan los tests (demo no
está pensado para transaction=True). Una marca en la ventana (window.__sin_recarga) prueba que
la página no se recargó.

Parte 1 (estos 3 tests), Scenarios del delta openspec/changes/tk-07-pantallas-conteo-lectura:
- test_movimientos_del_periodo_sin_recargar: conteos, "Sin recargar la página" (y "Revisar los
  movimientos del período").
- test_el_foco_va_al_error_general_de_la_correccion: inventario, "El error general recibe el
  foco" (pendiente 3).
- test_menu_en_una_linea_o_colapsado: inventario, "El menú en una línea o colapsado"
  (pendiente 5, decisión 6).
La parte 2 agrega aquí los e2e de la captura, agregar, el cierre y el celular.

Rojo esperado:
- test_movimientos_del_periodo_sin_recargar: /conteos/2/ responde 404, así que no aparece
  "Movimientos del período" en el renglón de Omeprazol.
- test_el_foco_va_al_error_general_de_la_correccion: el aviso aparece pero el foco no está en
  él (sin autofocus ni tabindex, se queda en <body>).
- test_menu_en_una_linea_o_colapsado: falla a 768 px en la primera comprobación del menú
  nuevo: el botón sin aria-label "Abrir el menú" o sin aria-controls="menu", o, tras abrirlo,
  sin la entrada "Conteos" ni el desplegable "Registrar". (Si la barra se expande antes de
  1200 px, a 991 o 1199 px tampoco se vería el botón del menú.)
"""

import re
from decimal import Decimal
from types import SimpleNamespace

import pytest
from playwright.sync_api import expect

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario import services
from apps.inventario.models import Existencia, MotivoBaja, Movimiento

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]

ANCHO_COLAPSADO = [768, 991, 1199]
ANCHO_EN_UNA_LINEA = [1200, 1280, 1400]
ALTO_DE_UNA_LINEA = 56  # la barra de Bootstrap con una sola línea (decisión 6, con Chromium)


@pytest.fixture
def pagina_operador(page, live_server, datos_demo):
    errores = []

    def en_consola(mensaje):
        if "Content Security Policy" in mensaje.text:  # violaciones de CSP
            errores.append(mensaje.text)

    page.on("pageerror", lambda error: errores.append(str(error)))  # excepciones de JavaScript
    page.on("console", en_consola)
    page.goto(f"{live_server.url}/accounts/login/")
    page.fill("#id_username", "operador.demo")
    page.fill("#id_password", "DemoEscritura2026!")
    page.click("button[type=submit]")
    expect(page).to_have_url(re.compile(r"/existencias/"))  # la página de inicio
    # Los scripts defer (HTMX) ya se ejecutaron y procesaron la página
    page.wait_for_load_state("load")
    yield page
    assert errores == []


@pytest.fixture
def demo_e2e(datos_demo):
    """Los ids del mock que usan los tests, y operador.demo para registrar con el servicio."""
    return SimpleNamespace(
        hogar=Entidad.objects.get(tipo="HOGAR").pk,
        maria=101,
        jose=102,
        carmen=103,
        med={m.nombre_comercial: m.pk for m in Medicamento.objects.all()},
        operador=Usuario.objects.get(username="operador.demo"),
    )


def abrir(pagina, live_server, ruta):
    pagina.goto(f"{live_server.url}{ruta}")
    pagina.wait_for_load_state("load")  # HTMX ya procesó la página


def test_movimientos_del_periodo_sin_recargar(pagina_operador, live_server, demo_e2e):
    # Scenario: Sin recargar la página (HU-03, requisito no funcional)
    pagina = pagina_operador
    omeprazol = demo_e2e.med["Omeprazol"]
    abrir(pagina, live_server, "/conteos/2/")
    url_del_detalle = pagina.url
    pagina.evaluate("window.__sin_recarga = true")
    renglon = pagina.locator(f"#renglon-{omeprazol}")
    lista = renglon.locator(f"#movimientos-{omeprazol}")
    # Control: antes de pedirla, la lista está vacía
    expect(lista).to_have_count(1)
    expect(lista.locator('[data-test="movimiento"]')).to_have_count(0)
    renglon.locator('[data-test="ver-movimientos"]').click()
    # La rotura #28 del 5 de octubre aparece debajo del renglón; la entrada #2 no
    expect(lista.locator('[data-test="movimiento"][data-movimiento="28"]:visible')).to_have_count(1)
    expect(lista.locator('[data-test="movimiento"][data-movimiento="2"]')).to_have_count(0)
    assert pagina.evaluate("window.__sin_recarga === true")  # sin recargar la página
    assert pagina.url == url_del_detalle


def test_el_foco_va_al_error_general_de_la_correccion(pagina_operador, live_server, demo_e2e):
    # Scenario: El error general recibe el foco (revisión acotada de e9fe4eb, menor 2): en el
    # navegador, el foco queda en el aviso
    pagina = pagina_operador
    carmen = Entidad.objects.get(pk=demo_e2e.carmen)
    omeprazol = Medicamento.objects.get(pk=demo_e2e.med["Omeprazol"])
    # Una entrada ya consumida, con el servicio desde el hilo de la prueba (se confirman solas):
    # Carmen no tenía Omeprazol, así que la baja inversa de la corrección no alcanza
    entrada = services.registrar_entrada(
        usuario=demo_e2e.operador,
        destino=carmen,
        medicamento=omeprazol,
        cantidad=Decimal("10"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    services.dar_de_baja(
        usuario=demo_e2e.operador,
        origen=carmen,
        medicamento=omeprazol,
        cantidad=Decimal("10"),
        motivo=MotivoBaja.objects.get(clave="CONSUMO"),
    )
    antes = Movimiento.objects.count()
    abrir(pagina, live_server, f"/inventario/movimientos/{entrada.pk}/correccion/")
    pagina.evaluate("window.__sin_recarga = true")
    pagina.get_by_role("button", name="Confirmar corrección").click()
    aviso = pagina.locator('[data-test="error-formulario"]')
    expect(aviso).to_contain_text("Existencia insuficiente")
    expect(aviso).to_have_attribute("role", "alert")
    expect(aviso).to_be_focused()
    assert pagina.evaluate("document.activeElement.dataset.test") == "error-formulario"
    # El campo "Nota" no se llevó el foco
    expect(pagina.get_by_label("Nota (opcional)")).not_to_be_focused()
    # Control: llegó por HTMX, sin recargar la página, y no se registró nada
    assert pagina.evaluate("window.__sin_recarga === true")
    assert Movimiento.objects.count() == antes
    existencia = Existencia.objects.get(entidad=carmen, medicamento=omeprazol)
    assert existencia.saldo == Decimal("0")


def test_menu_en_una_linea_o_colapsado(pagina_operador, live_server):
    # Scenario: El menú en una línea o colapsado (TK-04, nit 6; TK-07, decisión 6)
    pagina = pagina_operador
    barra = pagina.locator("nav.navbar").first
    boton = pagina.locator(".navbar-toggler")
    conteos = barra.get_by_role("link", name="Conteos", exact=True)
    registrar = barra.get_by_role("button", name="Registrar", exact=True)

    for ancho in ANCHO_COLAPSADO:
        pagina.set_viewport_size({"width": ancho, "height": 900})
        abrir(pagina, live_server, "/existencias/")
        # Se ve el botón del menú y no sus entradas
        expect(boton).to_be_visible()
        expect(boton).to_have_attribute("aria-label", "Abrir el menú")
        expect(boton).to_have_attribute("aria-controls", "menu")
        expect(pagina.locator("#menu")).to_be_hidden()
        expect(conteos).to_be_hidden()
        expect(registrar).to_be_hidden()
        # Control: las entradas existen, colapsadas; el botón las muestra
        boton.click()
        expect(conteos).to_be_visible()
        expect(registrar).to_be_visible()

    for ancho in ANCHO_EN_UNA_LINEA:
        pagina.set_viewport_size({"width": ancho, "height": 900})
        abrir(pagina, live_server, "/existencias/")
        expect(boton).to_be_hidden()
        # Todas las entradas, a la vista
        expect(registrar).to_be_visible()
        expect(conteos).to_be_visible()
        expect(conteos).to_have_attribute("href", "/conteos/")
        expect(barra.get_by_role("link", name="Administración", exact=True)).to_be_visible()
        nombre = barra.get_by_text(re.compile(r"Jorge Salinas Pérez|operador\.demo")).first
        expect(nombre).to_be_visible()
        expect(barra.get_by_role("button", name="Cerrar sesión", exact=True)).to_be_visible()
        # En una sola línea: la barra mide lo mismo que con una
        caja = barra.bounding_box()
        assert caja is not None
        assert abs(caja["height"] - ALTO_DE_UNA_LINEA) < 1, (ancho, caja)
        # El desplegable "Registrar" abre los 3 registros
        expect(registrar).to_have_attribute("aria-expanded", "false")
        registrar.click()
        expect(registrar).to_have_attribute("aria-expanded", "true")
        for rotulo in ("Registrar entrada", "Transferencia", "Baja"):
            expect(barra.get_by_role("link", name=rotulo, exact=True)).to_be_visible()
