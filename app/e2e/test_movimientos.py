"""Formularios de Movimientos, historial y corrección en Chromium, como operador.demo (TK-04).

Extremo a extremo con Playwright, contra live_server (sin nginx: Django envía la misma CSP,
HB-04, así que la consola detecta un <script> o un estilo en línea). Las conexiones del servidor
de pruebas corren como app_user (e2e/conftest.py); el hilo de la prueba carga el mock y registra
los datos de partida con services.py como app_owner, sin transacción envolvente, así que el
servidor los ve. transaction=True porque el servidor usa otras conexiones, y
serialized_rollback=True para que el vaciado final no borre el Hogar, los grupos ni los motivos
que crean las migraciones.

El fixture pagina_operador entra como operador.demo, recoge las excepciones de JavaScript y los
mensajes de consola con "Content Security Policy", y exige que no haya ninguno al terminar cada
test. demo_e2e trae los ids que usan los tests (demo no está pensado para transaction=True).

Los renglones del historial se cuentan con [data-test="movimiento"]:visible: la tabla
(escritorio) y las tarjetas (celular) están las 2 en el HTML, y solo una se ve en cada ancho. Una
marca en la ventana (window.__sin_recarga) prueba que la página no se recargó.

Rojo esperado: 404 en /inventario/entradas/, /inventario/bajas/ y /inventario/movimientos/ (no
existen las rutas), así que cada test falla al buscar su primer control o renglón; el de las
acciones de Existencias falla porque el renglón no tiene el enlace "Baja".
"""

import re
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.db.models import Q
from playwright.sync_api import expect

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario import services
from apps.inventario.models import Existencia, Movimiento

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]

RENGLONES = '[data-test="movimiento"]:visible'
MOVIMIENTOS_DEL_MOCK = 28
MENSAJE_INSUFICIENTE = "Existencia insuficiente: hay 1 dosis disponible."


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


def elegir(pagina, campo, valor):
    """Elige el valor de un campo, sea una lista (<select>) o botones de opción."""
    control = pagina.locator(f'[name="{campo}"]')
    if control.first.evaluate("e => e.tagName") == "SELECT":
        control.select_option(str(valor))
    else:
        pagina.locator(f'[name="{campo}"][value="{valor}"]').check()


def sin_desplazamiento_horizontal(pagina) -> bool:
    return pagina.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )


def controles_bajos(controles) -> list:
    """Los controles visibles que miden menos de 44 px de alto (de una casilla o un botón de
    opción se mide su etiqueta, que es lo que se toca, como en TK-03)."""
    bajos = []
    for indice in range(controles.count()):
        control = controles.nth(indice)
        tipo = (control.get_attribute("type") or "").lower()
        medido = control
        if tipo in ("checkbox", "radio"):
            medido = control.page.locator(f'label[for="{control.get_attribute("id")}"]')
        caja = medido.bounding_box()
        nombre = control.get_attribute("name") or control.inner_text() or str(indice)
        if caja is None or caja["height"] < 44:
            bajos.append((nombre, caja))
    return bajos


def test_registrar_una_entrada(pagina_operador, live_server, demo_e2e):
    # Scenario: Entrada entregada por un familiar (HU-01; TK-04, criterio 1), en el navegador
    pagina = pagina_operador
    abrir(pagina, live_server, "/inventario/entradas/")
    pagina.get_by_label("Para (residente u Hogar)").select_option(str(demo_e2e.carmen))
    pagina.get_by_label("Medicamento", exact=True).select_option(str(demo_e2e.med["Eutirox"]))
    pagina.get_by_label("Cantidad (dosis)").fill("30")
    elegir(pagina, "origen_entrada", "FAMILIAR")
    pagina.get_by_label("Nombre de quien lo entregó").fill("Rosa Torres")
    pagina.get_by_role("button", name="Guardar").click()
    expect(pagina).to_have_url(re.compile(r"/inventario/movimientos/\?entidad=103$"))
    expect(
        pagina.get_by_text(
            "Entrada registrada: 30 dosis de Eutirox 100 mcg para Carmen Torres Vega."
        )
    ).to_be_visible()
    expect(pagina.locator(RENGLONES).first).to_contain_text("+30")
    existencia = Existencia.objects.get(
        entidad_id=demo_e2e.carmen, medicamento_id=demo_e2e.med["Eutirox"]
    )
    assert existencia.saldo == Decimal("63")


def test_doble_clic_registra_un_solo_movimiento(pagina_operador, live_server, demo_e2e):
    # Scenario: Doble clic al guardar (HU-01; TK-04, criterio 9)
    pagina = pagina_operador
    paracetamol = demo_e2e.med["Paracetamol"]
    abrir(
        pagina, live_server, f"/inventario/bajas/?origen={demo_e2e.hogar}&medicamento={paracetamol}"
    )
    pagina.get_by_label("Cantidad (dosis)").fill("1")
    pagina.get_by_label("Motivo").select_option(label="Consumo / administración")
    pagina.get_by_label("Nota").fill("doble clic")
    pagina.get_by_role("button", name="Guardar").dblclick()
    expect(pagina).to_have_url(re.compile(rf"/inventario/movimientos/\?entidad={demo_e2e.hogar}$"))
    # Sin peticiones pendientes: un segundo envío, si lo hubiera, ya habría llegado
    pagina.wait_for_load_state("networkidle")
    assert Movimiento.objects.filter(nota="doble clic").count() == 1
    existencia = Existencia.objects.get(entidad_id=demo_e2e.hogar, medicamento_id=paracetamol)
    assert existencia.saldo == Decimal("79")


def test_el_error_del_servicio_aparece_sin_recargar(pagina_operador, live_server, demo_e2e):
    # Scenario: El error del servicio aparece sin recargar (TK-04, pruebas e2e)
    pagina = pagina_operador
    atorvastatina = demo_e2e.med["Atorvastatina"]
    abrir(
        pagina,
        live_server,
        f"/inventario/bajas/?origen={demo_e2e.maria}&medicamento={atorvastatina}",
    )
    url_del_formulario = pagina.url
    pagina.evaluate("window.__sin_recarga = true")
    pagina.get_by_label("Cantidad (dosis)").fill("5")
    pagina.get_by_label("Motivo").select_option(label="Consumo / administración")
    pagina.get_by_role("button", name="Guardar").click()
    expect(pagina.locator('[data-test="error-cantidad"]')).to_contain_text(MENSAJE_INSUFICIENTE)
    expect(pagina.locator("#id_cantidad")).to_have_attribute("aria-invalid", "true")
    assert pagina.evaluate("window.__sin_recarga === true")  # sin recargar la página
    assert pagina.url == url_del_formulario
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    existencia = Existencia.objects.get(entidad_id=demo_e2e.maria, medicamento_id=atorvastatina)
    assert existencia.saldo == Decimal("1")


def test_corregir_desde_el_historial(pagina_operador, live_server, demo_e2e):
    # Scenario: Corrección de una captura errónea (HU-01; TK-04, criterio 7), en el navegador
    pagina = pagina_operador
    eutirox = demo_e2e.med["Eutirox"]
    # La entrada errónea, con el servicio desde el hilo de la prueba (se confirma sola)
    entrada = services.registrar_entrada(
        usuario=demo_e2e.operador,
        destino=Entidad.objects.get(pk=demo_e2e.carmen),
        medicamento=Medicamento.objects.get(pk=eutirox),
        cantidad=Decimal("300"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    abrir(pagina, live_server, f"/inventario/movimientos/?entidad={demo_e2e.carmen}")
    renglon = pagina.locator(f'[data-test="movimiento"][data-movimiento="{entrada.pk}"]:visible')
    renglon.get_by_role("link", name="Corregir").click()
    expect(
        pagina.get_by_text(
            "Se registrará una baja de 300 dosis de Eutirox 100 mcg de Carmen Torres Vega, "
            "con motivo Corrección de un movimiento."
        )
    ).to_be_visible()
    pagina.get_by_role("button", name="Confirmar corrección").click()
    expect(pagina).to_have_url(re.compile(rf"/inventario/movimientos/\?entidad={demo_e2e.carmen}$"))
    correccion = Movimiento.objects.get(corrige_a_id=entrada.pk)
    for pk in (entrada.pk, correccion.pk):
        renglon = pagina.locator(f'[data-test="movimiento"][data-movimiento="{pk}"]:visible')
        expect(renglon).to_have_count(1)
        expect(renglon.get_by_role("link", name="Corregir")).to_have_count(0)
    expect(
        pagina.locator(f'[data-test="movimiento"][data-movimiento="{correccion.pk}"]:visible')
    ).to_contain_text(f"Corrige #{entrada.pk}")
    existencia = Existencia.objects.get(entidad_id=demo_e2e.carmen, medicamento_id=eutirox)
    assert existencia.saldo == Decimal("33")


def test_filtros_del_historial_en_vivo(pagina_operador, live_server, demo_e2e):
    # Scenario: Cambiar el Medicamento sin recargar (TK-04, descripción técnica 4)
    pagina = pagina_operador
    abrir(pagina, live_server, f"/inventario/movimientos/?entidad={demo_e2e.maria}")
    expect(pagina.locator(RENGLONES)).to_have_count(7)
    pagina.evaluate("window.__sin_recarga = true")
    metformina = demo_e2e.med["Metformina"]
    pagina.get_by_label("Medicamento", exact=True).select_option(str(metformina))
    expect(pagina.locator(RENGLONES)).to_have_count(5)
    expect(pagina).to_have_url(re.compile(rf"[?&]medicamento={metformina}(&|$)"))
    expect(pagina).to_have_url(re.compile(rf"[?&]entidad={demo_e2e.maria}(&|$)"))
    visibles = pagina.locator(RENGLONES).evaluate_all("els => els.map(e => e.dataset.movimiento)")
    assert visibles == ["24", "23", "22", "15", "5"]
    assert pagina.evaluate("window.__sin_recarga === true")  # sin recargar la página


def test_acciones_de_existencias_prellenan_el_formulario(pagina_operador, demo_e2e):
    # Scenario: Las acciones prellenan el formulario (TK-04, criterio 11)
    pagina = pagina_operador
    pagina.get_by_label("Buscar", exact=True).fill("eutirox")
    existencias = pagina.locator('[data-test="existencia"]:visible')
    expect(existencias).to_have_count(1)
    existencias.filter(has_text="Carmen Torres Vega").get_by_role(
        "link", name="Baja", exact=True
    ).click()
    expect(pagina).to_have_url(re.compile(r"/inventario/bajas/\?"))
    pagina.wait_for_load_state("load")
    expect(pagina.get_by_label("De (residente u Hogar)")).to_have_value(str(demo_e2e.carmen))
    expect(pagina.get_by_label("Medicamento", exact=True)).to_have_value(
        str(demo_e2e.med["Eutirox"])
    )


def test_formulario_en_el_celular(pagina_operador, live_server, demo_e2e):
    # Scenario: Celular sin desplazamiento horizontal (TK-04, criterio 12)
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 390, "height": 844})

    # El formulario de Entrada
    abrir(pagina, live_server, "/inventario/entradas/")
    expect(pagina.locator("#formulario-movimiento")).to_be_visible()
    assert sin_desplazamiento_horizontal(pagina)
    controles = (
        pagina.locator("#formulario-movimiento")
        .locator("input, select, textarea, button")
        .filter(visible=True)
    )
    # Control: están los 6 campos y "Guardar"
    assert controles.count() >= 7
    assert controles_bajos(controles) == []

    # El historial de María, con sus tarjetas y los filtros
    abrir(pagina, live_server, f"/inventario/movimientos/?entidad={demo_e2e.maria}")
    expect(pagina.locator(RENGLONES)).to_have_count(7)
    expect(pagina.locator("table")).to_be_hidden()
    assert sin_desplazamiento_horizontal(pagina)
    filtros = (
        pagina.locator("#filtro-historial")
        .locator("input, select, textarea, button")
        .filter(visible=True)
    )
    assert filtros.count() >= 2  # la Entidad y el Medicamento
    assert controles_bajos(filtros) == []

    # Existencias con las acciones visibles
    abrir(pagina, live_server, "/existencias/")
    acciones = pagina.locator(".acciones-existencia a, .acciones-existencia .btn").filter(
        visible=True
    )
    expect(acciones.first).to_be_visible()
    assert sin_desplazamiento_horizontal(pagina)
    # Control: las acciones de los 12 renglones con saldo (Historial, Entrada, Transferir y Baja)
    assert acciones.count() >= 12 * 4
    assert controles_bajos(acciones) == []


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión manual de TK-04 (tk-04-ajustes-revision-manual)
#
# "Baja" en un renglón de Existencias lleva volver con la URL de la búsqueda en vivo, y
# "Cancelar" del formulario regresa ahí: con "eutirox" en "Buscar" y sus renglones, en la
# computadora y en el celular (390 x 844). Sin JavaScript propio (pagina_operador exige 0
# errores de JavaScript y de CSP).
#
# Rojo esperado: test_cancelar_vuelve_a_la_busqueda (2 casos) falla al esperar la URL con
# q=eutirox, porque "Cancelar" lleva a /existencias/ sin la búsqueda.
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "pantalla", [None, {"width": 390, "height": 844}], ids=["escritorio", "celular"]
)
def test_cancelar_vuelve_a_la_busqueda(pagina_operador, demo_e2e, pantalla):
    # Scenario: Cancelar conserva la búsqueda de Existencias (ajustes de la revisión manual de
    # TK-04)
    pagina = pagina_operador
    if pantalla:
        pagina.set_viewport_size(pantalla)
    pagina.get_by_label("Buscar", exact=True).fill("eutirox")
    existencias = pagina.locator('[data-test="existencia"]:visible')
    expect(existencias).to_have_count(1)
    carmen = existencias.filter(has_text="Carmen Torres Vega")
    expect(carmen).to_have_count(1)
    carmen.get_by_role("link", name="Baja", exact=True).click()
    expect(pagina).to_have_url(re.compile(r"/inventario/bajas/\?"))
    pagina.wait_for_load_state("load")
    # Control: es el formulario de Baja del renglón de Carmen
    expect(pagina.get_by_label("De (residente u Hogar)")).to_have_value(str(demo_e2e.carmen))

    pagina.get_by_role("link", name="Cancelar", exact=True).click()
    expect(pagina).to_have_url(re.compile(r"/existencias/\?(.*&)?q=eutirox(&|$)"))
    pagina.wait_for_load_state("load")
    expect(pagina.get_by_label("Buscar", exact=True)).to_have_value("eutirox")
    vuelta = pagina.locator('[data-test="existencia"]:visible')
    expect(vuelta).to_have_count(1)
    expect(vuelta.filter(has_text="Carmen Torres Vega")).to_have_count(1)
    # Sin nada que registrar: Cancelar no envía el formulario
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión adversarial de TK-04 (tk-04-ajustes-revision)
#
# N3: doble clic en "Guardar" de una Entrada, con "Quién lo entregó" elegido a mano (ya no
# llega elegido, M1). M7: tras el error del servicio por HTMX, el foco queda en "Cantidad"
# (autofocus del contenido nuevo; sin JavaScript propio, ADR-0002) y el texto del error tiene
# role="alert". M5: a 390 x 844, los enlaces de la paginación del historial (María con más de
# 20 movimientos, registrados con services.py desde el hilo de la prueba) y los botones de la
# corrección ("Confirmar corrección", "Cancelar" y, en #22, "Volver al historial") miden al
# menos 44 px de alto.
#
# Rojo esperado:
# - test_el_foco_queda_en_cantidad_tras_el_error: el foco no está en #id_cantidad (el botón
#   reemplazado lo deja en <body>) y #error-cantidad no existe.
# - test_paginacion_y_correccion_de_44_px_en_el_celular: los .page-link miden unos 38 px (y,
#   según la hoja de estilos, también los botones de la corrección).
#
# Regresión (nace en verde): test_doble_clic_en_una_entrada_registra_un_solo_movimiento, porque
# el formulario de Entrada ya lleva hx-sync="this:drop" y hx-disabled-elt; su control positivo
# es test_doble_clic_registra_un_solo_movimiento (la Baja), que nació en rojo en TK-04.
# ---------------------------------------------------------------------------------------------


def test_doble_clic_en_una_entrada_registra_un_solo_movimiento(
    pagina_operador, live_server, demo_e2e
):
    # Scenario: Doble clic al guardar una Entrada (HU-01; revisión adversarial de TK-04, N3)
    pagina = pagina_operador
    eutirox = demo_e2e.med["Eutirox"]
    abrir(
        pagina,
        live_server,
        f"/inventario/entradas/?destino={demo_e2e.carmen}&medicamento={eutirox}",
    )
    # Control: el formulario llega prellenado con Carmen y Eutirox
    expect(pagina.get_by_label("Para (residente u Hogar)")).to_have_value(str(demo_e2e.carmen))
    expect(pagina.get_by_label("Medicamento", exact=True)).to_have_value(str(eutirox))
    pagina.get_by_label("Cantidad (dosis)").fill("1")
    elegir(pagina, "origen_entrada", "FAMILIAR")
    pagina.get_by_label("Nombre de quien lo entregó").fill("Rosa Torres")
    pagina.get_by_label("Nota").fill("doble clic entrada")
    pagina.get_by_role("button", name="Guardar").dblclick()
    expect(pagina).to_have_url(re.compile(rf"/inventario/movimientos/\?entidad={demo_e2e.carmen}$"))
    # Sin peticiones pendientes: un segundo envío, si lo hubiera, ya habría llegado
    pagina.wait_for_load_state("networkidle")
    assert Movimiento.objects.filter(nota="doble clic entrada").count() == 1
    existencia = Existencia.objects.get(entidad_id=demo_e2e.carmen, medicamento_id=eutirox)
    assert existencia.saldo == Decimal("34")


def test_el_foco_queda_en_cantidad_tras_el_error(pagina_operador, live_server, demo_e2e):
    # Scenario: El error se anuncia y el foco va al campo (revisión adversarial de TK-04, M7)
    pagina = pagina_operador
    atorvastatina = demo_e2e.med["Atorvastatina"]
    abrir(
        pagina,
        live_server,
        f"/inventario/bajas/?origen={demo_e2e.maria}&medicamento={atorvastatina}",
    )
    pagina.evaluate("window.__sin_recarga = true")
    pagina.get_by_label("Cantidad (dosis)").fill("5")
    pagina.get_by_label("Motivo").select_option(label="Consumo / administración")
    pagina.get_by_role("button", name="Guardar").click()
    error = pagina.locator("#error-cantidad")
    expect(error).to_contain_text(MENSAJE_INSUFICIENTE)
    expect(error).to_have_attribute("role", "alert")
    expect(pagina.locator("#id_cantidad")).to_have_attribute("aria-describedby", "error-cantidad")
    # El foco, en "Cantidad (dosis)"
    expect(pagina.get_by_label("Cantidad (dosis)")).to_be_focused()
    assert pagina.evaluate("document.activeElement && document.activeElement.id") == "id_cantidad"
    # Control: llegó por HTMX, sin recargar la página
    assert pagina.evaluate("window.__sin_recarga === true")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_paginacion_y_correccion_de_44_px_en_el_celular(pagina_operador, live_server, demo_e2e):
    # Scenario: Paginación y corrección en el celular (revisión adversarial de TK-04, M5)
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 390, "height": 844})
    maria = Entidad.objects.get(pk=demo_e2e.maria)
    metformina = Medicamento.objects.get(pk=demo_e2e.med["Metformina"])

    def movimientos_de_maria() -> int:
        return Movimiento.objects.filter(
            Q(entidad_origen_id=demo_e2e.maria) | Q(entidad_destino_id=demo_e2e.maria)
        ).count()

    # 25 Movimientos de María: las Entradas que faltan, con el servicio (se confirman solas)
    entradas = [
        services.registrar_entrada(
            usuario=demo_e2e.operador,
            destino=maria,
            medicamento=metformina,
            cantidad=Decimal("1"),
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
        for _ in range(25 - movimientos_de_maria())
    ]
    assert movimientos_de_maria() == 25

    # El historial, con la paginación
    abrir(pagina, live_server, f"/inventario/movimientos/?entidad={demo_e2e.maria}")
    expect(pagina.locator(RENGLONES)).to_have_count(20)
    enlaces = pagina.locator(".page-link").filter(visible=True)
    expect(enlaces.first).to_be_visible()
    # Control: al menos la página actual y la siguiente
    assert enlaces.count() >= 2
    assert controles_bajos(enlaces) == []

    # La corrección de una Entrada que se puede corregir
    abrir(pagina, live_server, f"/inventario/movimientos/{entradas[-1].pk}/correccion/")
    confirmar = pagina.get_by_role("button", name="Confirmar corrección").filter(visible=True)
    cancelar = pagina.get_by_role("link", name="Cancelar", exact=True).filter(visible=True)
    expect(confirmar).to_have_count(1)
    expect(cancelar).to_have_count(1)
    assert controles_bajos(confirmar) == []
    assert controles_bajos(cancelar) == []

    # La corrección de #22, ya corregido: solo "Volver al historial"
    abrir(pagina, live_server, "/inventario/movimientos/22/correccion/")
    volver = (
        pagina.locator("a, button")
        .filter(has_text=re.compile(r"^\s*Volver al historial\s*$"))
        .filter(visible=True)
    )
    expect(volver).to_have_count(1)
    expect(pagina.get_by_role("button", name="Confirmar corrección")).to_have_count(0)
    assert controles_bajos(volver) == []
    # Nada se registró desde las pantallas
    assert movimientos_de_maria() == 25
