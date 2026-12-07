"""Reporte mensual en Chromium: filtros en vivo, celular, hoja impresa y menú (TK-09, HU-04).

Extremo a extremo con Playwright, contra live_server y como app_user (e2e/conftest.py), igual que
test_conteos.py, del que usa pagina_operador, demo_e2e, abrir y entrar. Al terminar cada test no
puede haber errores de JavaScript ni de CSP.

Lo que se repite en cada hoja no se puede ver con emulate_media: se genera el PDF de verdad y se
lee su texto con pypdf (solo para pruebas).

Rojo esperado: 404 en /reportes/mensual/ (no hay tabla, filtros ni "Imprimir"), y en los del menú,
que falta la entrada "Reporte".
"""

import io
import re
from collections import Counter
from decimal import Decimal

import pytest
from django.contrib.auth.models import Group
from django.utils import timezone
from playwright.sync_api import expect
from pypdf import PdfReader

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario import services

from .test_conteos import abrir, controles_bajos, demo_e2e, entrar, pagina_operador  # noqa: F401

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]

SEPTIEMBRE = "/reportes/mensual/?anio=2026&mes=9"
CONFIDENCIAL = "Documento confidencial: contiene datos personales y de salud (LFPDPPP)"
RENGLON = '[data-test="tabla"] [data-test="renglon"]'
CARTA = (612, 792)  # puntos: 8.5 × 11 pulgadas, en vertical
ANCHO_UTIL = 725  # píxeles de CSS: 8.5 pulgadas menos 2 márgenes de 12 mm
NOMBRE_LARGO = ("Maximiliano Alejandro", "Fernández Villegas")  # 40 caracteres con el espacio
CONTRASENA = "Prueba-demo-reporte-2026"  # secreto-ok (inventada, solo para este test)


def tabla(pagina):
    return pagina.locator('[data-test="tabla"]')


def tarjetas(pagina):
    return pagina.locator('[data-test="tarjetas"]')


def desborda(pagina):
    """Píxeles de desplazamiento horizontal de la página."""
    return pagina.evaluate("document.documentElement.scrollWidth - window.innerWidth")


def contar_impresiones(pagina):
    """Cambia window.print por un contador: el diálogo del navegador no se puede probar."""
    pagina.evaluate(
        "() => { window.__impresas = 0; window.print = () => { window.__impresas += 1 } }"
    )


def impresas(pagina):
    return pagina.evaluate("window.__impresas")


def hojas(pagina):
    """El texto de cada hoja del PDF, sin el color de fondo, como lo imprime un navegador."""
    # Pide A4 a propósito: la hoja solo sale en carta si lo manda el @page del CSS
    contenido = pagina.pdf(format="A4", prefer_css_page_size=True, print_background=False)
    pdf = PdfReader(io.BytesIO(contenido))
    for hoja in pdf.pages:
        assert (round(hoja.mediabox.width), round(hoja.mediabox.height)) == CARTA
    return [" ".join(hoja.extract_text().split()) for hoja in pdf.pages]


def llenar_el_mes(demo, cantidad="1.5"):
    """Una entrada de cada Medicamento vigente en cada Entidad: 60 renglones en el mes real."""
    for entidad in Entidad.objects.order_by("id"):
        for medicamento in Medicamento.objects.filter(activo=True):
            services.registrar_entrada(
                usuario=demo.operador,
                destino=entidad,
                medicamento=medicamento,
                cantidad=Decimal(cantidad),
                origen_entrada="FAMILIAR",
                entregado_por="Rosa Torres",
            )


def mes_real():
    hoy = timezone.localdate()
    return f"/reportes/mensual/?anio={hoy.year}&mes={hoy.month}"


# ---------------------------------------------------------------------------------------------
# En pantalla
# ---------------------------------------------------------------------------------------------


def test_filtros_en_vivo(pagina_operador, live_server, demo_e2e):  # noqa: F811
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    pagina.evaluate("window.__sin_recarga = true")
    titulo = pagina.locator('[data-test="encabezado-pantalla"] [data-test="titulo"]')
    pagina.get_by_label("Residente u Hogar").select_option("101")
    expect(tabla(pagina).locator('[data-test="entidad"]')).to_have_count(1)
    pagina.get_by_label("Mes").select_option("10")
    expect(titulo).to_have_text("Reporte mensual · octubre de 2026")
    expect(pagina).to_have_url(re.compile(r"mes=10&anio=2026&entidad=101$"))
    expect(tabla(pagina).get_by_text("Incluye correcciones")).to_have_count(2)  # thead y renglón
    # Un mes que aún no comienza: el aviso y ningún reporte
    pagina.get_by_label("Año").fill("2100")
    pagina.get_by_label("Año").press("Tab")
    expect(pagina.locator('[data-test="error-mes"]')).to_have_text("El mes aún no comienza.")
    expect(tabla(pagina)).to_have_count(0)
    assert pagina.evaluate("window.__sin_recarga === true")  # todo, sin recargar la página
    # "Atrás" vuelve al reporte anterior, con sus filtros
    pagina.go_back()
    expect(titulo).to_have_text("Reporte mensual · octubre de 2026")
    expect(pagina.get_by_label("Año")).to_have_value("2026")


@pytest.mark.parametrize("anio", ["1999", ""], ids=["1999", "vacio"])
def test_un_anio_invalido_avisa_y_quita_el_reporte(pagina_operador, live_server, demo_e2e, anio):  # noqa: F811
    # El formulario lleva novalidate: sin él, HTMX no envía un año inválido y se quedan a la vista
    # el reporte anterior y su botón, sin ningún aviso
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    expect(pagina.locator("#imprimir")).to_be_visible()
    pagina.get_by_label("Año").fill(anio)
    pagina.get_by_label("Año").press("Tab")
    aviso = pagina.locator('[data-test="error-anio"]')
    expect(aviso).to_have_text("Escribe un año de 2020 a 2100.")
    expect(tabla(pagina)).to_have_count(0)
    expect(pagina.locator("#imprimir")).to_have_count(0)
    # Al corregir el año, vuelve el reporte
    pagina.get_by_label("Año").fill("2026")
    pagina.get_by_label("Año").press("Tab")
    expect(tabla(pagina)).to_be_visible()


def test_el_reporte_en_el_celular(pagina_operador, live_server, demo_e2e):  # noqa: F811
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 390, "height": 844})
    for ruta in (SEPTIEMBRE, "/reportes/mensual/?anio=2026&mes=10"):
        abrir(pagina, live_server, ruta)
        expect(tarjetas(pagina)).to_be_visible()
        expect(tabla(pagina)).to_be_hidden()
        assert desborda(pagina) == 0
    controles = pagina.locator("#filtro-reporte select, #filtro-reporte input, #imprimir")
    assert controles.count() == 4
    assert controles_bajos(controles) == []


# ---------------------------------------------------------------------------------------------
# La hoja impresa
# ---------------------------------------------------------------------------------------------


def test_imprimir(pagina_operador, live_server, demo_e2e):  # noqa: F811
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    contar_impresiones(pagina)
    pagina.get_by_role("button", name="Imprimir").click()
    assert impresas(pagina) == 1
    # También con el botón que llega por HTMX al cambiar un filtro
    pagina.get_by_label("Mes").select_option("10")
    expect(pagina).to_have_url(re.compile("mes=10"))
    expect(tabla(pagina)).to_contain_text("octubre de 2026")
    pagina.get_by_role("button", name="Imprimir").click()
    assert impresas(pagina) == 2


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_la_hoja_usa_la_tabla_y_no_muestra_los_controles(
    pagina_operador,  # noqa: F811
    live_server,
    demo_e2e,  # noqa: F811
    ancho,
):
    pagina = pagina_operador
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, SEPTIEMBRE)
    # Control: en pantalla, los controles se ven y lo de la hoja, no
    controles = [pagina.locator(s) for s in ("nav.navbar", "#filtro-reporte", "#imprimir")]
    de_la_hoja = [
        tabla(pagina).locator(f'[data-test="{nombre}"]')
        for nombre in ("encabezado-impreso", "confidencial", "firmas")
    ]
    for elemento in controles:
        expect(elemento).to_be_visible()
    for elemento in de_la_hoja:
        expect(elemento).to_be_hidden()
    pagina.emulate_media(media="print")
    # El ancho útil de una hoja carta: menos de 768 px, donde d-md-table no mostraría la tabla
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_be_visible()
    expect(tarjetas(pagina)).to_be_hidden()
    for elemento in controles:
        expect(elemento).to_be_hidden()
    for elemento in de_la_hoja:
        expect(elemento).to_be_visible()
    encabezado = de_la_hoja[0]
    hogar = Entidad.objects.get(tipo="HOGAR")
    for texto in (
        hogar.nombre,
        "septiembre de 2026",
        "Todas las entidades",
        "Generado el",
        "Jorge Salinas Pérez",
    ):
        expect(encabezado).to_contain_text(texto)


def test_cada_hoja_lleva_el_encabezado_y_el_aviso(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # Con 60 renglones y quitando de uno en uno, el corte entre hojas cae en todos los lugares:
    # también donde las firmas quedan solas en la última hoja
    pagina = pagina_operador
    llenar_el_mes(demo_e2e)
    nombres = [m.nombre_comercial for m in Medicamento.objects.all()]
    abrir(pagina, live_server, mes_real())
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
        assert [t.count("Reporte mensual ·") for t in textos] == [1] * len(textos), cuantos
        assert [t.count("Todas las entidades") for t in textos] == [1] * len(textos), cuantos
        assert [t.count("Generado el") for t in textos] == [1] * len(textos), cuantos
        assert [t.count("Saldo inicial") for t in textos] == [1] * len(textos), cuantos
        assert [t.count(CONFIDENCIAL) for t in textos] == [1] * len(textos), cuantos
        firmas = [t.count("Elaboró") for t in textos]
        assert firmas == [0] * (len(textos) - 1) + [1], cuantos
        firmas_solas += not any(nombre in textos[-1] for nombre in nombres)
        if cuantos == total:
            assert len(textos) >= 2  # control
    assert firmas_solas, "ningún corte dejó las firmas solas: cambia el número de renglones"


def test_ningun_renglon_se_parte_entre_2_hojas(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # A cada renglón se le agregan líneas numeradas: todas deben salir en la misma hoja. Con
    # renglones de distinto alto, el corte cae en lugares distintos
    pagina = pagina_operador
    llenar_el_mes(demo_e2e)
    abrir(pagina, live_server, mes_real())
    for lineas in range(3, 8):
        pagina.evaluate(
            """([selector, lineas]) => {
                document.querySelectorAll(".linea-de-prueba").forEach((linea) => linea.remove());
                document.querySelectorAll(selector).forEach((renglon, n) => {
                    for (let i = 0; i < lineas; i += 1) {
                        const linea = document.createElement("div");
                        linea.className = "linea-de-prueba";
                        linea.textContent = `renglon${n}linea${i}.`;
                        renglon.cells[0].append(linea);
                    }
                });
            }""",
            [RENGLON, lineas],
        )
        vistos = []
        for texto in hojas(pagina):
            en_la_hoja = Counter(re.findall(r"renglon(\d+)linea\d+\.", texto))
            assert set(en_la_hoja.values()) <= {lineas}, (lineas, en_la_hoja)
            vistos += en_la_hoja
        assert sorted(vistos, key=int) == [str(n) for n in range(60)]  # ninguno se pierde


def test_el_nombre_de_la_entidad_no_queda_solo_al_final_de_una_hoja(
    pagina_operador,  # noqa: F811
    live_server,
    demo_e2e,  # noqa: F811
):
    pagina = pagina_operador
    llenar_el_mes(demo_e2e)
    residentes = [str(e) for e in Entidad.objects.select_related("residente").exclude(tipo="HOGAR")]
    abrir(pagina, live_server, mes_real())
    # Quita de uno en uno los renglones del Hogar: los demás nombres pasan por el final de la hoja
    for _ in range(15):
        for texto in hojas(pagina):
            cuerpo = texto.split(CONFIDENCIAL)[0].rstrip()
            assert not any(cuerpo.endswith(nombre) for nombre in residentes), cuerpo[-80:]
        pagina.evaluate("selector => document.querySelector(selector).remove()", RENGLON)


def test_la_hoja_no_corta_columnas(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # Con las cantidades más largas que se aceptan
    pagina = pagina_operador
    llenar_el_mes(demo_e2e, cantidad="99999000.25")
    abrir(pagina, live_server, mes_real())
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_contain_text("99999000.25")
    assert desborda(pagina) <= 0
    assert tabla(pagina).evaluate("t => t.scrollWidth - t.parentElement.clientWidth") <= 0


def test_el_texto_de_la_hoja_mide_12_pt(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # getComputedStyle responde en píxeles de CSS: 12 pt son 16 px (96 px y 72 pt por pulgada)
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_be_visible()
    tamanos = pagina.locator(f"{RENGLON} td").evaluate_all(
        "celdas => celdas.map((celda) => getComputedStyle(celda).fontSize)"
    )
    assert tamanos  # control: hay celdas que medir
    assert set(tamanos) == {"16px"}


def test_ningun_texto_de_la_hoja_mide_menos_de_10_5_pt(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # 10.5 pt son 14 px. Mide cada elemento visible con texto propio: un tamaño relativo, como el
    # de una leyenda, puede quedar más chico que el de su celda
    pagina = pagina_operador
    abrir(pagina, live_server, "/reportes/mensual/?anio=2026&mes=10")
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_be_visible()
    medidos = tabla(pagina).evaluate(
        """tabla => [...tabla.querySelectorAll("*")]
            .filter((e) => e.checkVisibility({ visibilityProperty: true }))
            .map((e) => ({
                texto: [...e.childNodes]
                    .filter((n) => n.nodeType === Node.TEXT_NODE)
                    .map((n) => n.textContent.trim().replace(/\\s+/g, " "))
                    .filter(Boolean)
                    .join(" "),
                px: parseFloat(getComputedStyle(e).fontSize),
                lugar: e.closest("[data-test]").dataset.test,
                enRenglon: e.closest('[data-test="renglon"]') !== null,
            }))
            .filter((medido) => medido.texto)"""
    )
    # Controles: entre lo medido están la leyenda del renglón (no la del encabezado), un motivo de
    # baja, "Generado el" y el aviso
    lugares = {(m["lugar"], m["enRenglon"]) for m in medidos}
    assert {("incluye", True), ("motivo", True)} <= lugares
    assert {("generado", False), ("confidencial", False)} <= lugares
    textos = [m["texto"] for m in medidos]
    for esperado in ("Generado el", CONFIDENCIAL):
        assert any(esperado in texto for texto in textos), textos
    chicos = sorted({(m["px"], m["texto"]) for m in medidos if m["px"] < 14})
    assert chicos == [], f"textos de menos de 14 px (10.5 pt): {chicos}"


# ---------------------------------------------------------------------------------------------
# El menú, con la entrada "Reporte" (pendiente de TK-07)
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def pagina_nombre_largo(page, live_server, datos_demo):
    nombre, apellidos = NOMBRE_LARGO
    usuario = Usuario.objects.create_user(
        "prueba.reporte",
        password=CONTRASENA,  # secreto-ok (constante inventada)
        first_name=nombre,
        last_name=apellidos,
        is_staff=True,
    )
    usuario.groups.add(Group.objects.get(name="Lectura y escritura"))
    errores = []
    page.on("pageerror", lambda error: errores.append(str(error)))
    page.on(
        "console",
        lambda m: errores.append(m.text) if "Content Security Policy" in m.text else None,
    )
    entrar(page, live_server, "prueba.reporte", CONTRASENA)
    yield page
    assert errores == []


@pytest.mark.parametrize("ancho", [1200, 1280, 1399, 1400, 1600])
def test_el_menu_cabe_en_una_linea(pagina_nombre_largo, live_server, ancho):
    pagina = pagina_nombre_largo
    pagina.set_viewport_size({"width": ancho, "height": 900})
    abrir(pagina, live_server, "/existencias/")
    barra = pagina.locator("nav.navbar").first
    expect(barra.get_by_role("link", name="Reporte", exact=True)).to_be_visible()
    expect(barra.get_by_role("link", name="Administración", exact=True)).to_be_visible()
    assert abs(barra.bounding_box()["height"] - 56) < 1
    # Nada se sale ni se encima: "Cerrar sesión" termina dentro del contenedor, y el nombre
    # empieza después de "Administración"
    assert desborda(pagina) <= 0
    caja = barra.locator(".container").bounding_box()
    cerrar = barra.get_by_role("button", name="Cerrar sesión").bounding_box()
    assert cerrar["x"] + cerrar["width"] <= caja["x"] + caja["width"] + 0.5
    administracion = barra.get_by_role("link", name="Administración").bounding_box()
    nombre = barra.locator(".nombre-usuario").bounding_box()
    assert nombre["x"] >= administracion["x"] + administracion["width"] - 0.5
    assert nombre["width"] >= 100  # se recorta, pero se lee quién es


@pytest.mark.parametrize("ancho", [390, 768, 1199])
def test_el_nombre_largo_en_el_menu_colapsado(pagina_nombre_largo, live_server, ancho):
    pagina = pagina_nombre_largo
    pagina.set_viewport_size({"width": ancho, "height": 900})
    abrir(pagina, live_server, "/existencias/")
    pagina.locator(".navbar-toggler").click()
    expect(pagina.locator("#menu")).to_have_class(re.compile(r"(^|\s)show(\s|$)"))
    cerrar = pagina.get_by_role("button", name="Cerrar sesión")
    expect(cerrar).to_be_visible()
    assert desborda(pagina) <= 0
    nombre = pagina.locator(".nombre-usuario")
    if ancho >= 768:  # donde sobra espacio, el nombre sale completo
        assert nombre.evaluate("n => n.scrollWidth - n.clientWidth") <= 0


def test_un_nombre_normal_sale_completo_desde_1400(pagina_operador, live_server):  # noqa: F811
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 1400, "height": 900})
    abrir(pagina, live_server, "/existencias/")
    nombre = pagina.locator(".nombre-usuario")
    expect(nombre).to_have_text("Jorge Salinas Pérez")
    assert nombre.evaluate("n => n.scrollWidth - n.clientWidth") <= 0
