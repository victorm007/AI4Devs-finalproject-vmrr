"""El conteo impreso en Chromium (TK-11, HU-05): el botón, la hoja del conteo cerrado, lo que
nadie contó y el aviso del conteo en proceso.

Extremo a extremo con Playwright, contra live_server y como app_user (e2e/conftest.py). Usa las
ayudas de test_conteos.py (pagina_operador, demo_e2e, abrir y entrar) y de test_reporte.py (el PDF
leído con pypdf, contar_impresiones y el ancho útil de la hoja). Lo que va en cada hoja no se ve
con emulate_media: se genera el PDF. Los renglones se comprueban en el DOM con emulate_media,
porque pypdf puede leer las celdas de una fila en otro orden.

Los "después del cierre" cierran el conteo 2 con ejecutar_sql el 15 de octubre de 2026 a las
19:00, como cargar_mock.sql: no comparan con la hora del servicio, y solo suponen que hoy es
posterior a ese cierre.

Rojo esperado: sin botón "Imprimir" ni hoja; el PDF del conteo 2 trae la pantalla (los
renglones y los botones) en lugar del aviso, y el del conteo 1 no tiene "Conteo físico #1".

Revisión de 54fc045 (menor 2): test_el_texto_de_la_hoja mide también el conteo 2 cerrado sin
contar Losartán ni Tempra (caso "conteo-2-cerrado"): la celda "No se realizó el conteo" a 12 pt
y la aclaración del pie ("registrado al cerrar el conteo") a 10.5 pt o más, con controles de que
las 2 se midieron. test_la_aclaracion_va_en_cada_hoja copia los renglones del conteo 2 cerrado
hasta unos 60 y exige, en un solo PDF de 2 hojas o más, la aclaración y el aviso de
confidencialidad una sola vez en cada hoja. Nacen en verde: son de regresión (la implementación
ya existe). Se validan rompiendo a propósito, en static/css/impresion.css, el tamaño de la
aclaración y el de la celda "No se realizó el conteo", y moviendo la aclaración fuera del pie (al tbody).
"""

from datetime import date

import pytest
from playwright.sync_api import expect

from apps.catalogo.models import Medicamento
from apps.conteos import services as conteos
from apps.entidades.models import Entidad
from apps.inventario import services
from pruebas import ejecutar_sql

from .test_conteos import abrir, demo_e2e, entrar, pagina_operador  # noqa: F401
from .test_reporte import ANCHO_UTIL, CONFIDENCIAL, contar_impresiones, desborda, hojas, impresas

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]

AVISO = "Este conteo no está cerrado: no se puede imprimir."
NO_CONTADO = "No se realizó el conteo"
FIRMA = "Contó (nombre y firma)"
NOTA_1 = "Corte mensual de María. Falta 1 tableta de atorvastatina; se informó a la familia."
RENGLON = '[data-test="hoja"] [data-test="renglon-impreso"]'
CIERRE_2 = "2026-10-15T19:00:00-06:00"


@pytest.fixture
def pagina_consulta(page, live_server, datos_demo):
    """consulta.demo (Solo lectura), con la misma vigilancia de errores que pagina_operador."""
    errores = []

    def en_consola(mensaje):
        if "Content Security Policy" in mensaje.text:
            errores.append(mensaje.text)

    page.on("pageerror", lambda error: errores.append(str(error)))
    page.on("console", en_consola)
    entrar(page, live_server, "consulta.demo", "DemoLectura2026!")
    yield page
    assert errores == []


def hoja(pagina):
    return pagina.locator('[data-test="hoja"]')


def a_la_hoja(pagina):
    """La página como la ve la impresora: medios de impresión y el ancho útil de la carta. Al
    imprimir, el navegador acomoda la página a la hoja, también desde un celular (TK-09)."""
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})


def cerrar_el_conteo_2(cerrado_en=CIERRE_2):
    ejecutar_sql(
        "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = %s WHERE id = 2",
        [cerrado_en],
        rol="app_owner",
    )


def entrada(demo, entidad_id: int, nombre: str, cantidad: str):
    services.registrar_entrada(
        usuario=demo.operador,
        destino=Entidad.objects.get(pk=entidad_id),
        medicamento=Medicamento.objects.get(pk=demo.med[nombre]),
        cantidad=cantidad,
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar",
    )


def test_imprimir_un_conteo_cerrado(pagina_consulta, live_server):
    # Scenario: Imprimir un conteo cerrado (HU-05): el botón abre el diálogo una vez
    pagina = pagina_consulta
    abrir(pagina, live_server, "/conteos/1/")
    contar_impresiones(pagina)
    pagina.get_by_role("button", name="Imprimir").click()
    assert impresas(pagina) == 1


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_la_hoja_del_conteo_1(pagina_consulta, live_server, demo_e2e, ancho):  # noqa: F811
    # Scenario: Imprimir un conteo cerrado (HU-05); La hoja desde el celular
    pagina = pagina_consulta
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, "/conteos/1/")
    # Control: en pantalla se ven la cuadrícula y el botón, y la hoja no
    expect(pagina.locator("#renglones")).to_be_visible()
    expect(hoja(pagina)).to_be_hidden()
    a_la_hoja(pagina)
    expect(hoja(pagina)).to_be_visible()
    for oculto in ("nav.navbar", "#renglones", "#imprimir"):
        expect(pagina.locator(oculto)).to_be_hidden()
    for nombre, registradas, contadas, diferencia in (
        ("Atorvastatina", "1", "0", "−1 · Faltante"),
        ("Metformina", "2", "2", "0 · Cuadra"),
    ):
        fila = hoja(pagina).locator(f'[data-medicamento="{demo_e2e.med[nombre]}"]')
        expect(fila.locator('[data-test="registradas"]')).to_have_text(registradas)
        expect(fila.locator('[data-test="contadas"]')).to_have_text(contadas)
        expect(fila.locator('[data-test="diferencia"]')).to_have_text(diferencia)
    assert desborda(pagina) <= 0
    # El PDF: una hoja carta con todo lo de HU-05 y nada de la pantalla
    textos = hojas(pagina)
    assert len(textos) == 1, textos
    texto = textos[0]
    for esperado in (
        Entidad.objects.get(tipo="HOGAR").nombre,
        "Conteo físico #1",
        "María Guadalupe Hernández López",
        "del 1 al 30 de septiembre de 2026",
        "30 de septiembre de 2026 a las 21:30",
        "Contó: Jorge Salinas Pérez",
        NOTA_1,
        "Faltante",
        "Cuadra",
        FIRMA,
        "Dirección (nombre y firma)",
        CONFIDENCIAL,
    ):
        assert esperado in texto, (esperado, texto)
    for ausente in ("Imprimir", "Volver a la lista", "Registradas al cerrar"):
        assert ausente not in texto, (ausente, texto)


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_lo_que_nadie_conto_se_dice(pagina_consulta, live_server, demo_e2e, ancho):  # noqa: F811
    # Scenario: Lo que nadie contó se dice (HU-05), con lo que llega después del cierre, en el
    # escritorio y en el celular (revisión de a7523cc, m4 y m9)
    cerrar_el_conteo_2()
    entrada(demo_e2e, demo_e2e.hogar, "Ventolin", "2")
    entrada(demo_e2e, demo_e2e.hogar, "Losartán", "5")
    pagina = pagina_consulta
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, "/conteos/2/")
    ventolin = demo_e2e.med["Ventolin"]
    # En la pantalla: "Registradas al cerrar" se lee en los 2 anchos, sin desplazamiento
    for nombre, registradas in (("Losartán", "20"), ("Tempra", "0")):
        renglon = pagina.locator(f"#renglon-{demo_e2e.med[nombre]}")
        expect(renglon.locator('[data-test="no-contado"]')).to_have_text(NO_CONTADO)
        expect(renglon.locator('[data-test="registradas"]')).to_have_text(registradas)
        expect(renglon.get_by_text("Registradas al cerrar")).to_be_visible()
    expect(pagina.locator(f"#renglon-{ventolin}")).to_have_count(0)
    assert desborda(pagina) <= 0
    # En la hoja
    a_la_hoja(pagina)
    for nombre, registradas in (("Losartán", "20"), ("Tempra", "0")):
        fila = hoja(pagina).locator(f'[data-medicamento="{demo_e2e.med[nombre]}"]')
        expect(fila.locator('[data-test="no-contado"]')).to_have_text(NO_CONTADO)
        expect(fila.locator('[data-test="registradas"]')).to_have_text(registradas)
    expect(hoja(pagina).locator(f'[data-medicamento="{ventolin}"]')).to_have_count(0)
    expect(hoja(pagina).locator('[data-test="aclaracion-no-contado"]')).to_be_visible()
    # Scenario: La hoja aclara lo registrado al cerrar (TK-11, decisión 8): va en el pie, una vez
    # en cada hoja, como el aviso de confidencialidad
    textos = hojas(pagina)
    assert [t.count("registrado al cerrar el conteo") for t in textos] == [1] * len(textos)
    texto = " ".join(textos)
    assert texto.count(NO_CONTADO) == 2, texto
    assert "Ventolin" not in texto
    assert "15 de octubre de 2026 a las 19:00" in texto


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_un_conteo_en_proceso_no_se_imprime(pagina_operador, live_server, ancho):  # noqa: F811
    # Scenario: Un conteo en proceso no se imprime (HU-05)
    pagina = pagina_operador
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, "/conteos/2/")
    expect(pagina.locator("#renglones")).to_be_visible()  # control: es el conteo 2
    expect(pagina.get_by_role("button", name="Imprimir")).to_have_count(0)
    expect(pagina.locator('[data-test="no-se-imprime"]')).to_be_hidden()
    # El PDF: una sola hoja, con el aviso y nada más
    assert hojas(pagina) == [AVISO]


def test_cada_hoja_lleva_el_encabezado_y_el_aviso(pagina_consulta, live_server):
    # Scenario: Cada hoja lleva el encabezado y el aviso (HU-05). Con 60 renglones (copias de los 2
    # del conteo 1) y quitando de uno en uno, el corte cae en todos los lugares: también donde las
    # firmas quedan solas en la última hoja
    pagina = pagina_consulta
    abrir(pagina, live_server, "/conteos/1/")
    pagina.evaluate(
        """(selector) => {
            const renglones = [...document.querySelectorAll(selector)];
            const firmas = document.querySelector('[data-test="hoja"] [data-test="firmas"]');
            const antes = firmas.closest("tr");
            for (let i = 0; i < 29; i += 1) {
                renglones.forEach((renglon) => antes.before(renglon.cloneNode(true)));
            }
        }""",
        RENGLON,
    )
    total = pagina.locator(RENGLON).count()
    assert total == 60
    firmas_solas = 0
    for cuantos in range(total, 20, -1):
        pagina.evaluate(
            """([selector, n]) => [...document.querySelectorAll(selector)].slice(n)
                                  .forEach((renglon) => renglon.remove())""",
            [RENGLON, cuantos],
        )
        textos = hojas(pagina)
        for marca in (
            "Conteo físico #1",
            "Contó: Jorge Salinas Pérez",
            "Registradas",
            CONFIDENCIAL,
        ):
            assert [t.count(marca) for t in textos] == [1] * len(textos), (marca, cuantos)
        assert [t.count(FIRMA) for t in textos] == [0] * (len(textos) - 1) + [1], cuantos
        firmas_solas += not any(m in textos[-1] for m in ("Atorvastatina", "Metformina"))
        if cuantos == total:
            assert len(textos) >= 2  # control
    assert firmas_solas, "ningún corte dejó las firmas solas: cambia el número de renglones"


def test_la_hoja_no_corta_columnas(pagina_consulta, live_server, demo_e2e):  # noqa: F811
    # Scenario: La hoja desde el celular, con cantidades de 8 cifras: un conteo de Carmen con
    # Eutirox registrado 99999033.25 y contado 0, y Exelon registrado 3 y contado 99999999.99
    entrada(demo_e2e, demo_e2e.carmen, "Eutirox", "99999000.25")
    conteo = conteos.iniciar_conteo(
        usuario=demo_e2e.operador,
        entidad=Entidad.objects.get(pk=demo_e2e.carmen),
        periodo_inicio=date(2026, 10, 1),
        periodo_fin=date(2026, 10, 31),
    )
    for nombre, contadas in (("Eutirox", "0"), ("Exelon", "99999999.99")):
        conteos.capturar_renglon(
            conteo=conteo,
            medicamento=Medicamento.objects.get(pk=demo_e2e.med[nombre]),
            cantidad_fisica=contadas,
        )
    conteos.cerrar_conteo(conteo=conteo)
    pagina = pagina_consulta
    pagina.set_viewport_size({"width": 390, "height": 844})
    abrir(pagina, live_server, f"/conteos/{conteo.pk}/")
    a_la_hoja(pagina)
    expect(hoja(pagina)).to_contain_text("99999033.25")
    expect(hoja(pagina)).to_contain_text("+99999996.99 · Sobrante")
    assert desborda(pagina) <= 0
    assert hoja(pagina).evaluate("t => t.scrollWidth - t.parentElement.clientWidth") <= 0


@pytest.mark.parametrize("conteo", [1, 2], ids=["conteo-1", "conteo-2-cerrado"])
def test_el_texto_de_la_hoja(pagina_consulta, live_server, conteo):
    # Scenario: El tamaño del texto de la hoja (pendiente de TK-09): los renglones a 12 pt (16 px
    # de CSS) y nada por debajo de 10.5 pt (14 px). También el conteo 2 cerrado sin contar
    # Losartán ni Tempra: "No se realizó el conteo" a 12 pt y la aclaración del pie a 10.5 pt o
    # más (revisión de 54fc045, menor 2)
    if conteo == 2:
        cerrar_el_conteo_2()
    pagina = pagina_consulta
    abrir(pagina, live_server, f"/conteos/{conteo}/")
    a_la_hoja(pagina)
    expect(hoja(pagina)).to_be_visible()
    tamanos = pagina.locator(f"{RENGLON} td").evaluate_all(
        "celdas => celdas.map((celda) => getComputedStyle(celda).fontSize)"
    )
    assert tamanos  # control: hay celdas que medir
    assert set(tamanos) == {"16px"}
    if conteo == 2:
        # Control: las 2 celdas de lo no contado (Losartán y Tempra) están en los renglones
        # medidos, y el elemento marcado mide 12 pt también por sí mismo
        no_contados = pagina.locator(f'{RENGLON} [data-test="no-contado"]')
        expect(no_contados).to_have_count(2)
        assert set(
            no_contados.evaluate_all("celdas => celdas.map((c) => getComputedStyle(c).fontSize)")
        ) == {"16px"}
    medidos = hoja(pagina).evaluate(
        """tabla => [...tabla.querySelectorAll("*")]
            .filter((e) => e.checkVisibility({ visibilityProperty: true }))
            .map((e) => ({
                texto: [...e.childNodes]
                    .filter((n) => n.nodeType === Node.TEXT_NODE)
                    .map((n) => n.textContent.trim().replace(/\\s+/g, " "))
                    .filter(Boolean)
                    .join(" "),
                px: parseFloat(getComputedStyle(e).fontSize),
            }))
            .filter((medido) => medido.texto)"""
    )
    textos = [m["texto"] for m in medidos]
    for esperado in ("Generado el", CONFIDENCIAL, FIRMA):  # control: lo chico sí se midió
        assert any(esperado in texto for texto in textos), textos
    if conteo == 2:
        # Control: lo nuevo de TK-11 también se midió (la celda y la aclaración del pie)
        for esperado in (NO_CONTADO, "registrado al cerrar el conteo"):
            assert any(esperado in texto for texto in textos), (esperado, textos)
    chicos = sorted({(m["px"], m["texto"]) for m in medidos if m["px"] < 14})
    assert chicos == [], f"textos de menos de 14 px (10.5 pt): {chicos}"


def test_la_aclaracion_va_en_cada_hoja(pagina_consulta, live_server):
    # Scenario: La hoja aclara lo registrado al cerrar (TK-11, decisión 8), con 2 o más hojas
    # (revisión de 54fc045, menor 2). Copias de los renglones del conteo 2 cerrado hasta tener
    # unos 60: la aclaración sale una sola vez en cada hoja, como el aviso de confidencialidad.
    # Un solo PDF: los cortes los recorre test_cada_hoja_lleva_el_encabezado_y_el_aviso
    cerrar_el_conteo_2()
    pagina = pagina_consulta
    abrir(pagina, live_server, "/conteos/2/")
    originales = pagina.locator(RENGLON).count()
    assert originales >= 2  # control: el conteo 2 cerrado tiene renglones impresos
    pagina.evaluate(
        """(selector) => {
            const renglones = [...document.querySelectorAll(selector)];
            const firmas = document.querySelector('[data-test="hoja"] [data-test="firmas"]');
            const antes = firmas.closest("tr");
            while (document.querySelectorAll(selector).length < 60) {
                renglones.forEach((renglon) => antes.before(renglon.cloneNode(true)));
            }
        }""",
        RENGLON,
    )
    assert pagina.locator(RENGLON).count() >= 60
    textos = hojas(pagina)
    assert len(textos) >= 2, textos  # control: el conteo ocupa 2 hojas o más
    for marca in ("registrado al cerrar el conteo", CONFIDENCIAL):
        assert [t.count(marca) for t in textos] == [1] * len(textos), (marca, textos)
