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

Parte 1 (los 3 primeros tests), Scenarios del delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-lectura:
- test_movimientos_del_periodo_sin_recargar: conteos, "Sin recargar la página" (y "Revisar los
  movimientos del período").
- test_el_foco_va_al_error_general_de_la_correccion: inventario, "El error general recibe el
  foco" (pendiente 3).
- test_menu_en_una_linea_o_colapsado: inventario, "El menú en una línea o colapsado"
  (pendiente 5, decisión 6).

Rojo esperado (parte 1):
- test_movimientos_del_periodo_sin_recargar: /conteos/2/ responde 404, así que no aparece
  "Movimientos del período" en el renglón de Omeprazol.
- test_el_foco_va_al_error_general_de_la_correccion: el aviso aparece pero el foco no está en
  él (sin autofocus ni tabindex, se queda en <body>).
- test_menu_en_una_linea_o_colapsado: falla a 768 px en la primera comprobación del menú
  nuevo: el botón sin aria-label "Abrir el menú" o sin aria-controls="menu", o, tras abrirlo,
  sin la entrada "Conteos" ni el desplegable "Registrar". (Si la barra se expande antes de
  1200 px, a 991 o 1199 px tampoco se vería el botón del menú.)

Parte 2 (después de la línea "TK-07, parte 2"), Scenarios del delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-captura/specs (conteos, salvo los 2
del menú, que son de inventario):
- test_guion_de_demo_paso_6: "Paso 6 del guion de demo".
- test_captura_al_salir_del_campo_sin_recargar: "Sin recargar y sin perder el foco".
- test_dos_cambios_rapidos_guardan_el_ultimo: "2 cambios rápidos guardan el último".
- test_el_error_vuelve_al_campo: "Cantidad contada inválida", en el navegador.
- test_tras_un_error_la_pantalla_coincide_con_la_base: "La captura correcta después de un
  error" (el límite de la cola de HTMX).
- test_cerrar_sin_salir_del_campo: "Cerrar sin salir del campo".
- test_aviso_si_la_captura_falla: "Aviso de conexión".
- test_lo_capturado_no_se_pierde: "Lo capturado no se pierde".
- test_resolver_una_diferencia_desde_el_renglon: "Resolver una diferencia" y "Ya registrado".
- test_agregar_un_medicamento: "Agregar un medicamento que no está registrado" y "Agregar con
  HTMX recarga el detalle" (iniciar, desde su pantalla).
- test_el_foco_va_al_error_general: "Cerrar sin renglones" (el foco en el aviso, pendiente 3).
- test_conteo_en_el_celular: "El conteo en el celular".
- test_menu_en_el_celular: inventario, "El menú en el celular" (design, decisiones 6 y 11).
- test_menu_con_un_nombre_largo: inventario, "Un nombre de usuario largo" (ídem). Crea en el hilo
  de la prueba un usuario de Lectura y escritura con un nombre completo de 40 caracteres y una
  contraseña inventada, y entra con él en un contexto nuevo del navegador.

Para retrasar una respuesta de la captura, la ruta interceptada (pagina.route) se queda con la
primera petición sin responderla y la deja seguir (route.continue_) cuando el test ya escribió
la cifra siguiente: es la respuesta retrasada de la guía (500 ms), sin depender de un tiempo.

Rojo esperado (parte 2):
- Los 8 que capturan en el conteo 2 (test_guion_de_demo_paso_6,
  test_captura_al_salir_del_campo_sin_recargar, test_dos_cambios_rapidos_guardan_el_ultimo,
  test_el_error_vuelve_al_campo, test_tras_un_error_la_pantalla_coincide_con_la_base,
  test_cerrar_sin_salir_del_campo, test_aviso_si_la_captura_falla y
  test_lo_capturado_no_se_pierde): el renglón no tiene campo (#renglon-N-cantidad_fisica, ni el
  de etiqueta "Contadas de ...") y el test falla al llenarlo (Timeout de Playwright);
  test_aviso_si_la_captura_falla, antes, porque la página no tiene #aviso-conexion.
- test_resolver_una_diferencia_desde_el_renglon: el renglón de Omeprazol no tiene "Registrar
  baja" (Timeout al pulsarlo).
- test_agregar_un_medicamento: /conteos/nuevo/ responde 404, sin #formulario-conteo.
- test_el_foco_va_al_error_general: /conteos/<n>/cierre/ responde 404, sin #cierre.
- test_conteo_en_el_celular: /conteos/2/cierre/ responde 404 y no hay ningún control con los
  rótulos "Cerrar conteo", "Iniciar conteo" ni "Volver a la lista" (o alguno mide menos de 44 px).
- test_menu_en_el_celular: los 3 .dropdown-item de "Registrar" miden unos 32 px (y quizá el
  botón "Cerrar sesión").
- test_menu_con_un_nombre_largo: puede nacer en verde. Si el nombre largo ya cabe en la barra a
  1200 px, es de regresión (fija la decisión 6); si la parte la barra en 2 líneas, falla en la
  altura a 1200 px (y se corrige en app.css con text-truncate y un ancho máximo).

Ajustes de la revisión de d54807e y revisión manual de TK-07 (tk-07-ajustes-revision-2; delta
openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-2/specs/conteos, Scenarios "Volver al
conteo al guardar", "Ya registrado" y "Registrado completo"):
test_resolver_una_diferencia_desde_el_renglon
ya no termina en el historial. Tras "Guardar" la baja, la página es /conteos/2/, con el mensaje
de éxito ("Baja registrada: ...") y, en el renglón de Omeprazol, "Ya registrado: #29 (1 dosis)"
y "Registrado: 1 de 1 dosis · completo", con la diferencia "−1 · Faltante" sin cambiar. Rojo
esperado: después de guardar, la página es el historial del Hogar
(/inventario/movimientos/?entidad=1), así que falla la espera de la URL /conteos/2/.

Ajustes de la revisión acotada de 587f388 (tk-07-ajustes-revision-3, menor 6; delta
openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-3/specs/conteos, Scenario "Volver al
conteo al guardar"): en test_resolver_una_diferencia_desde_el_renglon, la línea
data-test="registrado" de Omeprazol dice "Movimientos registrados: 1 de 1 dosis · completo", no
contiene "Registrado: ", y la foto (data-test="registradas") sigue en 59. Rojo esperado: la
espera de to_have_text vence (AssertionError de expect), porque la línea todavía dice
"Registrado: 1 de 1 dosis · completo".

Revisión de 54fc045 (TK-11, menor 2; requisito MODIFIED "Pantallas del conteo accesibles y sin
JavaScript en línea" del delta
openspec/changes/archive/2026-12-04-tk-11-conteo-impreso/specs/conteos, Scenario "El
conteo en el celular"): test_conteo_en_el_celular recorre también el detalle del conteo 1
(/conteos/1/, cerrado) y exige el botón "Imprimir" a 44 px. Nace en verde: es de regresión.
"""

import contextlib
import re
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest
from django.contrib.auth.models import Group
from playwright.sync_api import Error as ErrorDePlaywright
from playwright.sync_api import expect

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.conteos import services as conteos
from apps.conteos.models import ConteoFisico, DetalleConteo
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


# ---------------------------------------------------------------------------------------------
# TK-07, parte 2: capturar, agregar, resolver, cerrar, el celular y el menú
# ---------------------------------------------------------------------------------------------

CAPTURA_2 = "**/conteos/2/renglones/"
MENOS = "−"  # el signo menos de la tipografía, no el guion
CUADRA = "0 · Cuadra"
MENSAJE_NEGATIVA = "La cantidad debe ser 0 o mayor."
CONTRASENA_OPERADOR = "DemoEscritura2026!"


def campo_de(pagina, medicamento_id):
    """El campo "Contadas" de ese renglón."""
    return pagina.locator(f"#renglon-{medicamento_id}-cantidad_fisica")


def resultado_de(pagina, medicamento_id):
    return pagina.locator(f"#resultado-{medicamento_id}")


def diferencia_de(pagina, medicamento_id):
    return resultado_de(pagina, medicamento_id).locator('[data-test="diferencia"]')


def capturar(pagina, medicamento_id, cifra: str) -> None:
    """Escribe la cifra en el campo del renglón y sale de él con Tab."""
    campo = campo_de(pagina, medicamento_id)
    campo.fill(cifra)
    campo.press("Tab")


def control(pagina, rotulo: str):
    """Los enlaces y botones visibles con ese texto exacto."""
    return (
        pagina.locator("a, button")
        .filter(has_text=re.compile(rf"^\s*{re.escape(rotulo)}\s*$"))
        .filter(visible=True)
    )


def nombre_de(medicamento_id) -> str:
    """El nombre con el que la pantalla muestra el Medicamento (Losartán 50 mg)."""
    return str(Medicamento.objects.get(pk=medicamento_id))


def guardado(conteo_id, medicamento_id):
    """Lo contado de ese renglón en la base, o None si no existe."""
    renglon = DetalleConteo.objects.filter(conteo_id=conteo_id, medicamento_id=medicamento_id)
    return renglon.values_list("cantidad_fisica", flat=True).first()


def esperar(pagina, condicion, motivo: str, tope_ms: int = 5000) -> None:
    """Espera a que la condición se cumpla, dejando que Playwright atienda sus eventos."""
    for _ in range(tope_ms // 50):
        if condicion():
            return
        pagina.wait_for_timeout(50)
    raise AssertionError(motivo)


def retener_la_primera(retenidas: list):
    """Un manejador de pagina.route que se queda con la primera petición sin responderla."""

    def manejar(route):
        if not retenidas:
            retenidas.append(route)  # en vuelo hasta que el test la deje seguir
        else:
            route.continue_()

    return manejar


def soltar(retenidas: list) -> None:
    """Deja seguir la petición retenida (si HTMX ya la abortó, no hay nada que soltar)."""
    with contextlib.suppress(ErrorDePlaywright):
        retenidas[0].continue_()


def textos(pagina, data_test: str) -> str:
    """El texto visible de todos los elementos con ese data-test, con los espacios reducidos."""
    partes = pagina.locator(f'[data-test="{data_test}"]').all_inner_texts()
    return " ".join(" ".join(parte.split()) for parte in partes)


def sin_desplazamiento_horizontal(pagina) -> bool:
    return pagina.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )


def controles_bajos(controles) -> list:
    """Los controles visibles que miden menos de 44 px de alto (de una casilla o un botón de
    opción se mide su etiqueta, que es lo que se toca, como en TK-03)."""
    bajos = []
    for indice in range(controles.count()):
        un_control = controles.nth(indice)
        tipo = (un_control.get_attribute("type") or "").lower()
        medido = un_control
        if tipo in ("checkbox", "radio"):
            medido = un_control.page.locator(f'label[for="{un_control.get_attribute("id")}"]')
        caja = medido.bounding_box()
        nombre = un_control.get_attribute("name") or un_control.inner_text() or str(indice)
        if caja is None or caja["height"] < 44:
            bajos.append((nombre, caja))
    return bajos


def entrar(pagina, live_server, usuario: str, contrasena: str) -> None:
    """Inicia sesión con el formulario de login y espera la página de inicio."""
    pagina.goto(f"{live_server.url}/accounts/login/")
    pagina.fill("#id_username", usuario)
    pagina.fill("#id_password", contrasena)
    pagina.click("button[type=submit]")
    expect(pagina).to_have_url(re.compile(r"/existencias/"))
    pagina.wait_for_load_state("load")


def test_guion_de_demo_paso_6(pagina_operador, live_server, demo_e2e):
    # Scenario: Paso 6 del guion de demo (HU-03, definición de terminado)
    pagina = pagina_operador
    losartan, tempra = demo_e2e.med["Losartán"], demo_e2e.med["Tempra"]
    # "Conteos" en el menú y, en la lista, el conteo 2
    pagina.locator("nav.navbar").first.get_by_role("link", name="Conteos", exact=True).click()
    expect(pagina).to_have_url(re.compile(r"/conteos/$"))
    pagina.wait_for_load_state("load")
    pagina.locator('a[href="/conteos/2/"]').filter(visible=True).first.click()
    expect(pagina).to_have_url(re.compile(r"/conteos/2/$"))
    pagina.wait_for_load_state("load")
    # Captura 20 Losartán y 0 Tempra
    for medicamento_id, cifra in ((losartan, "20"), (tempra, "0")):
        capturar(pagina, medicamento_id, cifra)
        expect(diferencia_de(pagina, medicamento_id)).to_have_text(CUADRA)
    # Cierra con la confirmación
    control(pagina, "Cerrar conteo").first.click()
    expect(pagina).to_have_url(re.compile(r"/conteos/2/cierre/$"))
    pagina.wait_for_load_state("load")
    pagina.locator("#cierre").get_by_role("button", name="Cerrar conteo").click()
    expect(pagina).to_have_url(re.compile(r"/conteos/2/$"))
    pagina.wait_for_load_state("load")
    # El detalle queda "Cerrado" y sin campos
    expect(pagina.get_by_text("Cerrado", exact=True).filter(visible=True).first).to_be_visible()
    expect(pagina.locator('[name="cantidad_fisica"]')).to_have_count(0)
    expect(control(pagina, "Cerrar conteo")).to_have_count(0)
    conteo = ConteoFisico.objects.get(pk=2)
    assert conteo.estado == ConteoFisico.Estado.CERRADO
    assert conteo.cerrado_en is not None
    assert guardado(2, losartan) == Decimal("20")
    assert guardado(2, tempra) == Decimal("0")


def test_captura_al_salir_del_campo_sin_recargar(pagina_operador, live_server, demo_e2e):
    # Scenario: Sin recargar y sin perder el foco (HU-03, requisito no funcional)
    pagina = pagina_operador
    losartan = demo_e2e.med["Losartán"]
    abrir(pagina, live_server, "/conteos/2/")
    pagina.evaluate("window.__sin_recarga = true")
    campo = pagina.get_by_label(f"Contadas de {nombre_de(losartan)}")
    campo.fill("18")
    campo.press("Tab")
    resultado = resultado_de(pagina, losartan)
    expect(resultado.locator('[data-test="diferencia"]')).to_have_text(f"{MENOS}2 · Faltante")
    expect(resultado.locator('[data-test="registradas"]')).to_have_text("20")
    # El <form> no se reemplazó: el foco sigue en su "Guardar", no en <body> (M1)
    expect(pagina.locator(f"#renglon-{losartan}-guardar")).to_be_focused()
    # El siguiente Tab sigue en el renglón: "Registrar baja" va antes del renglón siguiente
    pagina.keyboard.press("Tab")
    registrar_baja = resultado.get_by_role("link", name="Registrar baja")
    expect(registrar_baja).to_be_focused()
    expect(registrar_baja).to_have_attribute("href", re.compile(r"cantidad=2(&|$)"))
    assert pagina.evaluate("window.__sin_recarga === true")  # sin recargar la página
    assert DetalleConteo.objects.filter(conteo_id=2, medicamento_id=losartan).count() == 1
    assert guardado(2, losartan) == Decimal("18")


def test_dos_cambios_rapidos_guardan_el_ultimo(pagina_operador, live_server, demo_e2e):
    # Scenario: 2 cambios rápidos guardan el último (TK-07, criterio de aceptación 5)
    pagina = pagina_operador
    losartan = demo_e2e.med["Losartán"]
    abrir(pagina, live_server, "/conteos/2/")
    retenidas = []
    pagina.route(CAPTURA_2, retener_la_primera(retenidas))
    campo = campo_de(pagina, losartan)
    campo.fill("18")
    campo.press("Tab")
    esperar(pagina, lambda: retenidas, "la captura de 18 no salió")
    # Antes de que llegue la primera respuesta, vuelve al campo y escribe 19
    campo.click()
    campo.fill("19")
    campo.press("Tab")
    expect(campo).to_have_value("19")
    soltar(retenidas)
    expect(diferencia_de(pagina, losartan)).to_have_text(f"{MENOS}1 · Faltante")
    pagina.wait_for_load_state("networkidle")
    pagina.unroute(CAPTURA_2)
    expect(campo).to_have_value("19")
    expect(diferencia_de(pagina, losartan)).to_have_text(f"{MENOS}1 · Faltante")
    assert guardado(2, losartan) == Decimal("19")


def test_el_error_vuelve_al_campo(pagina_operador, live_server, demo_e2e):
    # Scenario: Cantidad contada inválida (HU-03), en el navegador
    pagina = pagina_operador
    losartan = demo_e2e.med["Losartán"]
    abrir(pagina, live_server, "/conteos/2/")
    pagina.evaluate("window.__sin_recarga = true")
    capturar(pagina, losartan, "-1")
    error = pagina.locator(f"#error-renglon-{losartan}-cantidad_fisica")
    expect(error).to_have_text(MENSAJE_NEGATIVA)
    # El foco vuelve al campo, marcado como inválido
    expect(campo_de(pagina, losartan)).to_be_focused()
    expect(campo_de(pagina, losartan)).to_have_attribute("aria-invalid", "true")
    assert guardado(2, losartan) is None
    # 20 y Tab: el error desaparece y el renglón cuadra
    capturar(pagina, losartan, "20")
    expect(error).to_have_count(0)
    expect(diferencia_de(pagina, losartan)).to_have_text(CUADRA)
    expect(campo_de(pagina, losartan)).not_to_have_attribute("aria-invalid", "true")
    assert pagina.evaluate("window.__sin_recarga === true")
    assert guardado(2, losartan) == Decimal("20")


def test_tras_un_error_la_pantalla_coincide_con_la_base(pagina_operador, live_server, demo_e2e):
    # Scenario: La captura correcta después de un error (TK-07, guía 0.3): el límite de la cola
    pagina = pagina_operador
    losartan = demo_e2e.med["Losartán"]
    abrir(pagina, live_server, "/conteos/2/")
    capturar(pagina, losartan, "-1")
    expect(pagina.locator(f"#error-renglon-{losartan}-cantidad_fisica")).to_have_text(
        MENSAJE_NEGATIVA
    )
    # El texto llega antes de que HTMX prepare el <form> nuevo; el foco vuelve después
    expect(campo_de(pagina, losartan)).to_be_focused()
    retenidas = []
    pagina.route(CAPTURA_2, retener_la_primera(retenidas))
    capturar(pagina, losartan, "20")
    esperar(pagina, lambda: retenidas, "la captura de 20 no salió")
    # Antes de la respuesta, 21 y Tab
    campo = campo_de(pagina, losartan)
    campo.click()
    campo.fill("21")
    campo.press("Tab")
    soltar(retenidas)
    expect(pagina.locator(f"#error-renglon-{losartan}-cantidad_fisica")).to_have_count(0)
    pagina.wait_for_load_state("networkidle")
    pagina.unroute(CAPTURA_2)
    # Lo que muestra el campo es lo que tiene la base, y el resultado corresponde a esa cifra
    en_la_base = guardado(2, losartan)
    assert en_la_base == Decimal("20")
    expect(campo_de(pagina, losartan)).to_have_value("20")
    expect(resultado_de(pagina, losartan).locator('[data-test="registradas"]')).to_have_text("20")
    expect(diferencia_de(pagina, losartan)).to_have_text(CUADRA)


def test_cerrar_sin_salir_del_campo(pagina_operador, live_server, demo_e2e):
    # Scenario: Cerrar sin salir del campo (revisión de f064942, m5)
    pagina = pagina_operador
    losartan = demo_e2e.med["Losartán"]
    nombre = nombre_de(losartan)
    abrir(pagina, live_server, "/conteos/2/")
    campo_de(pagina, losartan).fill("20")  # sin salir del campo
    control(pagina, "Cerrar conteo").first.click()
    expect(pagina).to_have_url(re.compile(r"/conteos/2/cierre/$"))
    pagina.wait_for_load_state("load")
    expect(pagina.locator("#cierre")).to_be_visible()
    contados, sin_contar = textos(pagina, "contados"), textos(pagina, "sin-contar")
    # Control: la confirmación lista lo contado del mock
    assert f"{nombre_de(demo_e2e.med['Omeprazol'])}: 58" in contados, contados
    # Losartán, en una de las 2 listas y nunca en ninguna (ni en las 2)
    en_contados, en_sin_contar = nombre in contados, nombre in sin_contar
    assert en_contados != en_sin_contar, (contados, sin_contar)
    if en_contados:
        assert f"{nombre}: 20" in contados, contados
    pagina.wait_for_load_state("networkidle")
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.EN_PROCESO


def test_aviso_si_la_captura_falla(pagina_operador, live_server, demo_e2e):
    # Scenario: Aviso de conexión (TK-07, criterio de aceptación 7)
    pagina = pagina_operador
    med = demo_e2e.med
    losartan, tempra = med["Losartán"], med["Tempra"]
    aspirina, paracetamol = med["Aspirina Protect"], med["Paracetamol"]
    abrir(pagina, live_server, "/conteos/2/")
    aviso = pagina.locator("#aviso-conexion")
    expect(aviso).to_have_count(1)
    expect(aviso).to_be_hidden()

    # La captura de Losartán responde 500: el aviso lo nombra y el foco no se mueve
    pagina.route(CAPTURA_2, lambda route: route.fulfill(status=500, body="Error"))
    capturar(pagina, losartan, "20")
    expect(aviso).to_be_visible()
    expect(aviso).to_have_attribute("role", "alert")
    expect(aviso).to_contain_text(f"No se guardó: {nombre_de(losartan)}")
    expect(pagina.locator(f"#renglon-{losartan}-guardar")).to_be_focused()
    pagina.unroute(CAPTURA_2)

    # Con la red cortada, la de Tempra suma su nombre
    pagina.route(CAPTURA_2, lambda route: route.abort())
    capturar(pagina, tempra, "0")
    expect(aviso).to_contain_text(
        f"No se guardó: {nombre_de(losartan)}, {nombre_de(tempra)}. Revisa la conexión a la red "
        "del hogar y pulsa «Guardar» en cada uno."
    )
    expect(pagina.locator(f"#renglon-{tempra}-guardar")).to_be_focused()
    pagina.unroute(CAPTURA_2)
    assert guardado(2, losartan) is None and guardado(2, tempra) is None

    # Otra captura que sí se guarda no oculta el aviso (57 contra 58: el resultado cambia, así
    # que la respuesta ya llegó)
    capturar(pagina, aspirina, "57")
    expect(diferencia_de(pagina, aspirina)).to_have_text(f"{MENOS}1 · Faltante")
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text(nombre_de(losartan))
    expect(aviso).to_contain_text(nombre_de(tempra))

    # Guardar Losartán y Tempra de nuevo lo oculta
    pagina.locator(f"#renglon-{losartan}-guardar").click()
    expect(diferencia_de(pagina, losartan)).to_have_text(CUADRA)
    expect(aviso).to_be_visible()
    expect(aviso).not_to_contain_text(nombre_de(losartan))
    pagina.locator(f"#renglon-{tempra}-guardar").click()
    expect(diferencia_de(pagina, tempra)).to_have_text(CUADRA)
    expect(aviso).to_be_hidden()
    assert guardado(2, losartan) == Decimal("20") and guardado(2, tempra) == Decimal("0")

    # También después de un error: −1 en Paracetamol, la red cortada al capturar 20 y, con la red
    # de vuelta, "Guardar" responde el <form> limpio y el aviso se va (revisión de 77be9b3)
    error = pagina.locator(f"#error-renglon-{paracetamol}-cantidad_fisica")
    capturar(pagina, paracetamol, "-1")
    expect(error).to_have_text(MENSAJE_NEGATIVA)
    expect(campo_de(pagina, paracetamol)).to_be_focused()
    pagina.route(CAPTURA_2, lambda route: route.abort())
    capturar(pagina, paracetamol, "20")
    expect(aviso).to_contain_text(nombre_de(paracetamol))
    pagina.unroute(CAPTURA_2)
    pagina.locator(f"#renglon-{paracetamol}-guardar").click()
    expect(diferencia_de(pagina, paracetamol)).to_have_text(f"{MENOS}60 · Faltante")
    expect(error).to_have_count(0)
    expect(aviso).to_be_hidden()
    assert guardado(2, paracetamol) == Decimal("20")

    # Un filtro en vivo de la lista de conteos que responde 500 no lo muestra
    abrir(pagina, live_server, "/conteos/")
    expect(aviso).to_have_count(1)
    pedidos = []

    def es_el_filtro(url: str) -> bool:
        partes = urlsplit(url)
        return partes.path == "/conteos/" and bool(partes.query)

    def falla(route):
        pedidos.append(route.request.url)
        route.fulfill(status=500, body="Error")

    pagina.route(es_el_filtro, falla)
    pagina.locator('#filtro-conteos [name="estado"]').select_option("CERRADO")
    esperar(pagina, lambda: pedidos, "el filtro en vivo no pidió los resultados")
    pagina.wait_for_load_state("networkidle")
    expect(aviso).to_be_hidden()
    pagina.unroute(es_el_filtro)


def test_lo_capturado_no_se_pierde(pagina_operador, live_server, demo_e2e, browser):
    # Scenario: Lo capturado no se pierde (HU-03, requisito no funcional)
    pagina = pagina_operador
    losartan = demo_e2e.med["Losartán"]
    abrir(pagina, live_server, "/conteos/2/")
    capturar(pagina, losartan, "18")
    expect(diferencia_de(pagina, losartan)).to_have_text(f"{MENOS}2 · Faltante")
    pagina.close()
    # Otra página, en un contexto nuevo del navegador, con sesión
    contexto = browser.new_context()
    try:
        otra = contexto.new_page()
        entrar(otra, live_server, "operador.demo", CONTRASENA_OPERADOR)
        abrir(otra, live_server, "/conteos/2/")
        expect(otra.get_by_text("En proceso").filter(visible=True).first).to_be_visible()
        expect(campo_de(otra, losartan)).to_have_value("18")
        expect(diferencia_de(otra, losartan)).to_have_text(f"{MENOS}2 · Faltante")
    finally:
        contexto.close()
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.EN_PROCESO
    assert guardado(2, losartan) == Decimal("18")


def test_resolver_una_diferencia_desde_el_renglon(pagina_operador, live_server, demo_e2e):
    # Scenario: Resolver una diferencia (HU-03) y Ya registrado, en el navegador
    # Scenario: Volver al conteo al guardar (revisión manual de TK-07, 1.2)
    pagina = pagina_operador
    hogar, omeprazol = demo_e2e.hogar, demo_e2e.med["Omeprazol"]
    abrir(pagina, live_server, "/conteos/2/")
    resultado_de(pagina, omeprazol).get_by_role("link", name="Registrar baja").click()
    expect(pagina).to_have_url(re.compile(r"/inventario/bajas/\?"))
    pagina.wait_for_load_state("load")
    # El formulario trae el Hogar, Omeprazol, 1 y la nota
    expect(pagina.get_by_label("De (residente u Hogar)")).to_have_value(str(hogar))
    expect(pagina.get_by_label("Medicamento", exact=True)).to_have_value(str(omeprazol))
    expect(pagina.get_by_label("Cantidad (dosis)")).to_have_value("1")
    expect(pagina.get_by_label("Nota")).to_have_value("Diferencia del conteo #2")
    # "Cancelar" vuelve al conteo
    pagina.get_by_role("link", name="Cancelar", exact=True).click()
    expect(pagina).to_have_url(re.compile(r"/conteos/2/$"))
    pagina.wait_for_load_state("load")
    # Con "Merma" y "Guardar", el historial del Hogar con el mensaje de éxito
    resultado_de(pagina, omeprazol).get_by_role("link", name="Registrar baja").click()
    expect(pagina).to_have_url(re.compile(r"/inventario/bajas/\?"))
    pagina.wait_for_load_state("load")
    merma = MotivoBaja.objects.get(clave="MERMA")
    pagina.get_by_label("Motivo").select_option(str(merma.pk))
    pagina.get_by_role("button", name="Guardar").click()
    # Guardar vuelve al conteo, no al historial (revisión manual de TK-07, 1.2)
    expect(pagina).to_have_url(re.compile(r"/conteos/2/$"))
    pagina.wait_for_load_state("load")
    assert urlsplit(pagina.url).path == "/conteos/2/"
    # Con el mensaje de éxito
    expect(
        pagina.locator('[role="status"]').filter(has_text=re.compile(r"^\s*Baja registrada:")).first
    ).to_be_visible()
    baja = Movimiento.objects.get(pk=29)
    assert (baja.nota, baja.motivo_baja_id) == ("Diferencia del conteo #2", merma.pk)
    assert Existencia.objects.get(entidad_id=hogar, medicamento_id=omeprazol).saldo == Decimal("58")
    # Y, en el renglón de Omeprazol, lo registrado con su cantidad y contra la diferencia
    expect(pagina.locator(f'#renglon-{omeprazol} [data-test="resuelto-con"]')).to_have_text(
        "Ya registrado: #29 (1 dosis)"
    )
    # "Movimientos registrados", no "Registrado" (revisión acotada de 587f388, menor 6)
    linea = pagina.locator(f'#resultado-{omeprazol} [data-test="registrado"]')
    expect(linea).to_have_text("Movimientos registrados: 1 de 1 dosis · completo")
    expect(linea).not_to_contain_text("Registrado: ")
    # La foto no cambia, y conserva su propia palabra ("Registradas": 59)
    expect(pagina.locator(f'#resultado-{omeprazol} [data-test="registradas"]')).to_have_text("59")
    expect(diferencia_de(pagina, omeprazol)).to_have_text(f"{MENOS}1 · Faltante")


def test_agregar_un_medicamento(pagina_operador, live_server, demo_e2e):
    # Scenario: Agregar un medicamento que no está registrado (HU-03) y Agregar con HTMX recarga
    # el detalle (revisión de 5e7d800, M-A)
    pagina = pagina_operador
    carmen, ventolin = demo_e2e.carmen, demo_e2e.med["Ventolin"]
    # Inicia un conteo de Carmen desde su pantalla (el período, del 1 del mes a hoy)
    abrir(pagina, live_server, "/conteos/nuevo/")
    iniciar = pagina.locator("#formulario-conteo")
    iniciar.locator('[name="entidad"]').select_option(str(carmen))
    iniciar.get_by_role("button", name="Iniciar conteo").click()
    expect(pagina).to_have_url(re.compile(r"/conteos/\d+/$"))
    pagina.wait_for_load_state("load")
    conteo = ConteoFisico.objects.get(entidad_id=carmen, estado=ConteoFisico.Estado.EN_PROCESO)
    n = conteo.pk
    assert urlsplit(pagina.url).path == f"/conteos/{n}/"

    # Elige Ventolin, escribe 2 y pulsa "Agregar": la página se recarga
    pagina.evaluate("window.__sin_recarga = true")
    agregar = pagina.locator("#formulario-agregar")
    agregar.locator('[name="medicamento"]').select_option(str(ventolin))
    agregar.locator('[name="cantidad_fisica"]').fill("2")
    agregar.get_by_role("button", name="Agregar", exact=True).click()
    # Forma de función: una expresión suelta usa eval, y la CSP (sin 'unsafe-eval') la bloquea.
    pagina.wait_for_function("() => window.__sin_recarga === undefined")
    pagina.wait_for_load_state("load")
    expect(pagina).to_have_url(re.compile(rf"/conteos/{n}/$"))
    expect(
        pagina.get_by_text(
            f"{nombre_de(ventolin)} agregado al conteo #{n}: 2 contadas, 0 registradas."
        )
    ).to_be_visible()
    expect(resultado_de(pagina, ventolin).locator('[data-test="registradas"]')).to_have_text("0")
    expect(diferencia_de(pagina, ventolin)).to_have_text("+2 · Sobrante")
    # El formulario de agregar vuelve habilitado y ya no ofrece Ventolin
    agregar = pagina.locator("#formulario-agregar")
    expect(agregar.get_by_role("button", name="Agregar", exact=True)).to_be_enabled()
    expect(agregar.locator(f'[name="medicamento"] option[value="{ventolin}"]')).to_have_count(0)
    assert guardado(n, ventolin) == Decimal("2")


def test_el_foco_va_al_error_general(pagina_operador, live_server, demo_e2e):
    # Scenario: Cerrar sin renglones (HU-03): el foco, en el aviso general (pendiente 3)
    pagina = pagina_operador
    conteo = conteos.iniciar_conteo(
        usuario=demo_e2e.operador,
        entidad=Entidad.objects.get(pk=demo_e2e.carmen),
        periodo_inicio=date(2026, 10, 1),
        periodo_fin=date(2026, 10, 31),
    )
    abrir(pagina, live_server, f"/conteos/{conteo.pk}/cierre/")
    pagina.locator("#cierre").get_by_role("button", name="Cerrar conteo").click()
    aviso = pagina.locator('[data-test="error-formulario"]')
    expect(aviso).to_contain_text("Captura al menos un medicamento antes de cerrar el conteo.")
    expect(aviso).to_have_attribute("role", "alert")
    expect(aviso).to_be_focused()
    assert pagina.evaluate("document.activeElement.dataset.test") == "error-formulario"
    assert ConteoFisico.objects.get(pk=conteo.pk).estado == ConteoFisico.Estado.EN_PROCESO


# Fuera de la barra de navegación (el menú tiene su propio test)
CONTROLES_DE_LA_PAGINA = ", ".join(
    f"{selector}:not(nav *)" for selector in ("input", "select", "textarea", "button", "a.btn")
)
CONTROLES_NOMBRADOS = (
    "Cerrar conteo",
    "Volver a la lista",
    "Iniciar conteo",
    "Volver al conteo",
    "Imprimir",
)


def test_conteo_en_el_celular(pagina_operador, live_server, demo_e2e):
    # Scenario: El conteo en el celular (HU-03, requisito no funcional)
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 390, "height": 844})
    omeprazol = demo_e2e.med["Omeprazol"]
    vistos = dict.fromkeys(CONTROLES_NOMBRADOS, 0)
    for ruta in (
        "/conteos/",
        "/conteos/2/",
        "/conteos/2/cierre/",
        f"/conteos/2/movimientos/{omeprazol}/",
        # El conteo 1, cerrado, trae "Imprimir" (TK-11; revisión de 54fc045, menor 2)
        "/conteos/1/",
    ):
        abrir(pagina, live_server, ruta)
        assert sin_desplazamiento_horizontal(pagina), ruta
        controles = pagina.locator(CONTROLES_DE_LA_PAGINA).filter(visible=True)
        expect(controles.first).to_be_visible()
        assert controles_bajos(controles) == [], ruta
        for rotulo in CONTROLES_NOMBRADOS:
            nombrados = control(pagina, rotulo)
            vistos[rotulo] += nombrados.count()
            assert controles_bajos(nombrados) == [], (ruta, rotulo)
        if ruta == "/conteos/2/":
            # Los campos de captura, también
            assert campo_de(pagina, demo_e2e.med["Losartán"]).is_visible()
            expect(pagina.get_by_text("Registradas:").filter(visible=True).first).to_be_visible()
    # Cada rótulo apareció en alguna de las 5 pantallas
    assert all(vistos.values()), vistos


def test_menu_en_el_celular(pagina_operador, live_server):
    # Scenario: El menú en el celular (revisión de db36a5b, nit 3)
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 390, "height": 844})
    abrir(pagina, live_server, "/existencias/")
    barra = pagina.locator("nav.navbar").first
    boton = pagina.locator(".navbar-toggler")
    expect(boton).to_be_visible()
    expect(boton).to_have_attribute("aria-label", "Abrir el menú")
    assert controles_bajos(boton) == []
    # Abierto el menú, cada entrada
    boton.click()
    menu = pagina.locator("#menu")
    expect(menu).to_have_class(re.compile(r"(^|\s)show(\s|$)"))
    entradas = menu.locator(".nav-link").filter(visible=True)
    expect(entradas.first).to_be_visible()
    assert entradas.count() >= 4  # Existencias, Historial, Conteos y Administración, al menos
    assert controles_bajos(entradas) == []
    # "Registrar" y, abierto el desplegable, sus 3 opciones
    registrar = barra.get_by_role("button", name="Registrar", exact=True)
    expect(registrar).to_be_visible()
    assert controles_bajos(registrar) == []
    registrar.click()
    expect(registrar).to_have_attribute("aria-expanded", "true")
    for rotulo in ("Registrar entrada", "Transferencia", "Baja"):
        expect(barra.get_by_role("link", name=rotulo, exact=True)).to_be_visible()
    opciones = menu.locator(".dropdown-item").filter(visible=True)
    expect(opciones).to_have_count(3)
    assert controles_bajos(opciones) == []
    # "Cerrar sesión"
    cerrar = barra.get_by_role("button", name="Cerrar sesión", exact=True)
    expect(cerrar).to_be_visible()
    assert controles_bajos(cerrar) == []


NOMBRE_LARGO = ("Maximiliano Alejandro", "Fernández Villegas")  # 40 caracteres con el espacio
CONTRASENA_NOMBRE_LARGO = "Prueba-demo-menu-2026"  # secreto-ok (inventada, solo para este test)


def test_menu_con_un_nombre_largo(live_server, datos_demo, browser):
    # Scenario: Un nombre de usuario largo (revisión de db36a5b, nit 4)
    nombre, apellidos = NOMBRE_LARGO
    completo = f"{nombre} {apellidos}"
    assert len(completo) == 40  # control
    usuario = Usuario.objects.create_user(
        "prueba.nombre.largo",
        password=CONTRASENA_NOMBRE_LARGO,  # secreto-ok (constante inventada, línea 810)
        first_name=nombre,
        last_name=apellidos,
        is_staff=True,
    )
    usuario.groups.add(Group.objects.get(name="Lectura y escritura"))
    errores = []

    def en_consola(mensaje):
        if "Content Security Policy" in mensaje.text:  # violaciones de CSP
            errores.append(mensaje.text)

    contexto = browser.new_context()
    try:
        pagina = contexto.new_page()
        pagina.on("pageerror", lambda error: errores.append(str(error)))
        pagina.on("console", en_consola)
        entrar(pagina, live_server, "prueba.nombre.largo", CONTRASENA_NOMBRE_LARGO)
        barra = pagina.locator("nav.navbar").first
        for ancho in ANCHO_EN_UNA_LINEA:
            pagina.set_viewport_size({"width": ancho, "height": 900})
            abrir(pagina, live_server, "/existencias/")
            # Control: es el menú completo de Lectura y escritura, con Administración
            expect(barra.get_by_role("button", name="Registrar", exact=True)).to_be_visible()
            expect(barra.get_by_role("link", name="Conteos", exact=True)).to_be_visible()
            expect(barra.get_by_role("link", name="Administración", exact=True)).to_be_visible()
            expect(barra.get_by_role("button", name="Cerrar sesión", exact=True)).to_be_visible()
            # El nombre completo sigue en la página, aunque se vea recortado
            assert completo in " ".join((barra.text_content() or "").split()), ancho
            # Y la barra, en una sola línea
            caja = barra.bounding_box()
            assert caja is not None
            assert abs(caja["height"] - ALTO_DE_UNA_LINEA) < 1, (ancho, caja)
    finally:
        contexto.close()
    assert errores == []
