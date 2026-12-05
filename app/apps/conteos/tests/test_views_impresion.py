"""El conteo impreso por HTTP (TK-11, HU-05): el botón, la hoja y lo que nadie contó.

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (operador y consulta de conftest.py). Usa las ayudas de test_views_conteo.py (el
árbol de html.parser, url_detalle, renglon y resultado) y su fixture todo_cuadra_al_terminar:
al terminar cada test, v_conciliacion_existencia queda vacía.

La hoja es <table data-test="hoja" class="... d-none d-print-table">, con el encabezado en thead
(data-test="encabezado-impreso"), un <tr data-test="renglon-impreso" data-medicamento="N"> por
renglón (registradas, contadas y diferencia, o no-contado) y las firmas y el aviso al final. Un
conteo en proceso no la trae: solo <p data-test="no-se-imprime" class="d-none d-print-block">.

Cubre los Scenarios del delta
openspec/changes/archive/2026-12-04-tk-11-conteo-impreso/specs/conteos: "Imprimir un
conteo cerrado" (lo que se ve sin navegador), "Un conteo en proceso no se imprime", "Lo que nadie
contó se dice", "La hoja aclara lo registrado al cerrar", "Lo que llega después del cierre no
sale" (en la pantalla), "La hoja de un conteo cerrado sin N+1", "Un cierre a media petición",
"Lo registrado al cerrar sin permiso de ver Movimientos", "Las firmas del reporte siguen igual"
y "La hoja sin JavaScript ni estilos en línea".

Rojo esperado (comprobado en una copia: 11 fallan y 1 pasa): no hay botón ni hoja (uno_solo de
0 elementos), el aviso no existe, y lo no contado no sale en la pantalla.
Los 2 del cierre a media petición fallan porque lo no contado no sale (AttributeError de
no_contado o la lista sin Losartán).
test_las_firmas_del_reporte_siguen_igual falla solo porque falta reporte.css: su parte de
"Elaboró" es una regresión de la decisión 10, que ya pasa.
test_la_hoja_sin_javascript_ni_estilos_en_linea nace en verde: es la regresión de la CSP sobre
el conteo cerrado (sin hoja aún, mira la pantalla), y vigila que la hoja y el botón no la rompan.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.conteos import selectors, services, views
from apps.conteos.models import ConteoFisico
from apps.entidades.models import Entidad
from apps.inventario import services as inventario
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql, saldo

from .test_views_conteo import (  # noqa: F401  (todo_cuadra_al_terminar es un fixture autouse)
    HOGAR,
    MARIA,
    NOTA_CONTEO_1,
    arbol,
    buscar,
    clases,
    dato,
    renglon,
    renglones,
    resultado,
    texto_de,
    todo_cuadra_al_terminar,
    uno_solo,
    url_detalle,
    usuario_nuevo,
)

pytestmark = [pytest.mark.django_db, pytest.mark.http]

AVISO = "Este conteo no está cerrado: no se puede imprimir."
NO_CONTADO = "No se realizó el conteo"
FIRMA = "Contó (nombre y firma)"
ACLARACION = 'En lo que no se contó, "Registradas" es lo registrado al cerrar el conteo.'
CIERRE_2 = "2026-10-15T19:00:00-06:00"


def hoja(raiz) -> dict:
    return uno_solo(buscar(raiz, "table", data_test="hoja"))


def impresos(nodo) -> list[int]:
    """Los ids de Medicamento de los renglones de la hoja, en su orden."""
    return [
        int(tr["attrs"]["data-medicamento"])
        for tr in buscar(nodo, "tr", data_test="renglon-impreso")
    ]


def impreso(nodo, medicamento_id: int) -> dict:
    return uno_solo(
        buscar(nodo, "tr", data_test="renglon-impreso", data_medicamento=str(medicamento_id))
    )


def botones_imprimir(raiz) -> list[dict]:
    return [n for n in buscar(raiz, "button") if "data-imprimir" in n["attrs"]]


def cerrar_el_conteo_2(cerrado_en=CIERRE_2) -> None:
    ejecutar_sql(
        "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = %s WHERE id = 2",
        [cerrado_en],
        rol="app_owner",
    )


def entrada_al_hogar(demo, nombre: str, cantidad: str) -> None:
    inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.hogar,
        medicamento=demo.med[nombre],
        cantidad=cantidad,
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar",
    )


@pytest.mark.parametrize("grupo", ["operador", "consulta"])
def test_imprimir_solo_en_un_conteo_cerrado(request, grupo):
    # Scenario: Imprimir un conteo cerrado (HU-05), el botón; Un conteo en proceso no se imprime.
    # Los 2 grupos (decisión 13): los fixtures operador y consulta de conteos/tests/conftest.py
    cliente = request.getfixturevalue(grupo)
    cerrado = arbol(cliente.get(url_detalle(1)))
    boton = uno_solo(botones_imprimir(cerrado))
    assert texto_de(boton) == "Imprimir" and boton["attrs"].get("type") == "button"
    en_proceso = arbol(cliente.get(url_detalle(2)))
    assert botones_imprimir(en_proceso) == []
    # Las 2 páginas cargan la hoja de estilos y el script de impresión (decisión 6)
    for raiz in (cerrado, en_proceso):
        scripts = [n["attrs"].get("src", "") for n in buscar(raiz, "script")]
        hojas_de_estilo = [n["attrs"].get("href", "") for n in buscar(raiz, "link")]
        assert any(s.endswith("js/impresion.js") for s in scripts), scripts
        assert any(h.endswith("css/impresion.css") for h in hojas_de_estilo), hojas_de_estilo


def test_la_hoja_del_conteo_1(consulta, demo):
    # Scenario: Imprimir un conteo cerrado (HU-05)
    respuesta = consulta.get(url_detalle(1))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    tabla = hoja(raiz)
    assert {"tabla-impresa", "d-none", "d-print-table"} <= clases(tabla)
    encabezado = texto_de(uno_solo(buscar(tabla, data_test="encabezado-impreso")))
    for esperado in (
        HOGAR,
        "Conteo físico #1",
        MARIA,
        "Período: del 1 al 30 de septiembre de 2026",
        "Cerrado el 30 de septiembre de 2026 a las 21:30",
        "Contó: Jorge Salinas Pérez",
        "por Laura Méndez Castro",  # quien imprime
    ):
        assert esperado in encabezado, (esperado, encabezado)
    assert dato(tabla, "nota-impresa") == f"Nota: {NOTA_CONTEO_1}"
    atorvastatina, metformina = demo.med["Atorvastatina"].pk, demo.med["Metformina"].pk
    assert impresos(tabla) == [atorvastatina, metformina]
    for medicamento_id, registradas, contadas, diferencia in (
        (atorvastatina, "1", "0", "−1 · Faltante"),
        (metformina, "2", "2", "0 · Cuadra"),
    ):
        tr = impreso(tabla, medicamento_id)
        assert dato(tr, "registradas") == registradas
        assert dato(tr, "contadas") == contadas
        assert dato(tr, "diferencia") == diferencia
        assert not [n for n in buscar(tr) if "badge" in clases(n)]  # sin color: la palabra basta
    firmas = dato(tabla, "firmas")
    assert FIRMA in firmas and "Dirección (nombre y firma)" in firmas
    assert "Elaboró" not in firmas
    # Scenario: La hoja aclara lo registrado al cerrar: nada sin contar, sin aclaración
    assert not buscar(tabla, data_test="aclaracion-no-contado")
    pie = uno_solo(buscar(tabla, "tfoot"))
    assert "Documento confidencial" in texto_de(pie)
    # La pantalla no se imprime, y la hoja no está dentro de ella
    pantalla = uno_solo(
        [
            n
            for n in buscar(raiz, "div")
            if "d-print-none" in clases(n) and buscar(n, "ul", id="renglones")
        ]
    )
    assert not buscar(pantalla, "table", data_test="hoja")
    assert not buscar(raiz, data_test="no-se-imprime")
    assert respuesta.context["hogar"] == Entidad.objects.get(tipo="HOGAR")
    assert respuesta.context["generado_en"] is not None


def test_un_conteo_en_proceso_no_trae_la_hoja(operador):
    # Scenario: Un conteo en proceso no se imprime (HU-05)
    respuesta = operador.get(url_detalle(2))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    assert buscar(raiz, "table", data_test="hoja") == []
    aviso = uno_solo(buscar(raiz, "p", data_test="no-se-imprime"))
    assert texto_de(aviso) == AVISO
    assert {"d-none", "d-print-block"} <= clases(aviso)
    html = respuesta.content.decode()
    for ausente in ("Generado el", FIRMA, "Documento confidencial"):
        assert ausente not in html, ausente
    assert "hogar" not in respuesta.context
    # Control: la pantalla sí está, dentro del <div> que no se imprime
    pantalla = [n for n in buscar(raiz, "div") if "d-print-none" in clases(n)]
    assert any(buscar(n, "ul", id="renglones") for n in pantalla)


def test_lo_que_nadie_conto_se_dice(operador, demo):
    # Scenario: Lo que nadie contó se dice (HU-05), en la pantalla y en la hoja
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    respuesta = operador.get(url_detalle(2))
    raiz = arbol(respuesta)
    ids = {
        nombre: demo.med[nombre].pk
        for nombre in ("Aspirina Protect", "Losartán", "Omeprazol", "Paracetamol", "Tempra")
    }
    assert renglones(raiz) == list(ids.values())  # por nombre, como siempre
    for nombre, registradas in (("Losartán", "20"), ("Tempra", "0")):
        nodo = resultado(raiz, ids[nombre])
        assert dato(nodo, "no-contado") == NO_CONTADO
        assert dato(nodo, "registradas") == registradas
        li = renglon(raiz, ids[nombre])
        for marca in ("pendiente", "contadas", "diferencia", "resolver"):
            assert not buscar(li, data_test=marca), (nombre, marca)
        assert not buscar(li, "input"), nombre
        assert "Registradas al cerrar" in texto_de(li)
        tr = impreso(hoja(raiz), ids[nombre])
        assert dato(tr, "registradas") == registradas
        assert dato(tr, "no-contado") == NO_CONTADO
        assert not buscar(tr, data_test="contadas")
    # Scenario: La hoja aclara lo registrado al cerrar (TK-11, decisión 8)
    # La hoja aclara que esa cifra es la del cierre, no una foto (revisión de a7523cc, m5), en el
    # pie, que se repite en cada hoja (revisión de 1c1e742, menor 2)
    pie = uno_solo(buscar(hoja(raiz), "tfoot"))
    assert dato(pie, "aclaracion-no-contado") == ACLARACION
    filas = {f.renglon.medicamento.nombre_comercial: f for f in respuesta.context["filas"]}
    for nombre in ("Losartán", "Tempra"):
        assert filas[nombre].renglon.no_contado
        assert filas[nombre].form is None and filas[nombre].url_resolver == ""


def test_lo_que_entra_despues_del_cierre_no_sale(operador, demo):
    # Scenario: Lo que llega después del cierre no sale (HU-05), en la pantalla y en la hoja
    cerrar_el_conteo_2()
    entrada_al_hogar(demo, "Ventolin", "2")
    entrada_al_hogar(demo, "Losartán", "5")
    assert saldo(demo.hogar, demo.med["Losartán"]) == 25  # control: sí entraron
    raiz = arbol(operador.get(url_detalle(2)))
    assert demo.med["Ventolin"].pk not in renglones(raiz)
    assert demo.med["Ventolin"].pk not in impresos(hoja(raiz))
    assert dato(resultado(raiz, demo.med["Losartán"].pk), "registradas") == "20"
    assert "Cerrado el 15 de octubre de 2026 a las 19:00" in texto_de(hoja(raiz))


def test_la_hoja_sin_n_mas_1(operador, demo):
    # Scenario: La hoja de un conteo cerrado sin N+1 (TK-11). Carmen: Eutirox contado, Exelon y
    # Paracetamol sin contar (3 renglones); el Hogar: 3 contados, Losartán, Tempra y Ventolin (6).
    # Los 2 tienen una diferencia (Eutirox 32 de 33; Omeprazol 58 de 59): sin ella, la vista se
    # ahorra la consulta de "Ya registrado" (movimientos_del_conteo), y la cuenta no compararía
    # lo mismo
    carmen = services.iniciar_conteo(
        usuario=demo.operador,
        entidad=Entidad.objects.get(pk=103),
        periodo_inicio=ConteoFisico.objects.get(pk=2).periodo_inicio,
        periodo_fin=ConteoFisico.objects.get(pk=2).periodo_fin,
    )
    services.capturar_renglon(conteo=carmen, medicamento=demo.med["Eutirox"], cantidad_fisica=32)
    services.cerrar_conteo(conteo=carmen)
    entrada_al_hogar(demo, "Ventolin", "2")
    ultimo = Movimiento.objects.order_by("-fecha_hora").first().fecha_hora
    cerrar_el_conteo_2(ultimo)  # Ventolin, en el instante del cierre: sale como no contado
    cuentas = []
    for pk, cuantos in ((carmen.pk, 3), (2, 6)):
        with CaptureQueriesContext(connection) as consultas:
            respuesta = operador.get(url_detalle(pk))
        assert len(impresos(hoja(arbol(respuesta)))) == cuantos  # control
        cuentas.append(len(consultas.captured_queries))
    assert cuentas[0] == cuentas[1], cuentas


@pytest.fixture
def cierre_a_media_peticion(monkeypatch):
    """Otro usuario cierra el conteo 2 después de que la vista lo leyó EN_PROCESO y antes de que
    lea sus renglones: la vista tiene una instancia vieja, que aún deja capturar, y los renglones
    ya traen lo no contado (la base manda). Depende a propósito de que la vista lea el conteo
    antes que sus renglones: si un día lo releyera, este fixture se ajusta con ella."""
    original = views.renglones_del_conteo

    def cerrar_y_leer(*, conteo):
        assert conteo.estado == ConteoFisico.Estado.EN_PROCESO  # control: la instancia vieja
        cerrar_el_conteo_2()
        return original(conteo=conteo)

    monkeypatch.setattr(views, "renglones_del_conteo", cerrar_y_leer)


def test_lo_no_contado_no_lleva_campo_aunque_la_vista_llegue_tarde(
    operador, demo, cierre_a_media_peticion
):
    # Scenario: Un cierre a media petición (TK-11; revisión de a7523cc, m2): ConteoMixin.fila
    raiz = arbol(operador.get(url_detalle(2)))
    for nombre in ("Losartán", "Tempra"):
        li = renglon(raiz, demo.med[nombre].pk)
        assert dato(li, "no-contado") == NO_CONTADO  # control: el cierre sí ocurrió a la mitad
        assert not buscar(li, "input"), nombre
    # Control: la vista aún cree que se puede capturar, y lo contado conserva su campo
    assert buscar(renglon(raiz, demo.med["Omeprazol"].pk), "input")


def test_la_confirmacion_del_cierre_no_cuenta_lo_no_contado(
    operador, demo, cierre_a_media_peticion
):
    # Scenario: Un cierre a media petición (TK-11; revisión de a7523cc, m2): capturado es lo que
    # tiene lo contado, no lo que no es pendiente
    respuesta = operador.get(reverse("conteos:cierre", args=[2]))
    assert respuesta.status_code == 200

    def nombres(clave):
        return [r.medicamento.nombre_comercial for r in respuesta.context[clave]]

    # Control: la carrera sí dejó lo no contado entre los renglones (sin TK-11 no existe, y el
    # test pasaría sin probar nada)
    cerrado = ConteoFisico.objects.get(pk=2)
    no_contados = [r for r in selectors.renglones_del_conteo(conteo=cerrado) if r.no_contado]
    assert [r.medicamento.nombre_comercial for r in no_contados] == ["Losartán", "Tempra"]

    assert nombres("capturados") == ["Aspirina Protect", "Omeprazol", "Paracetamol"]
    assert nombres("pendientes") == []
    assert nombres("con_diferencia") == ["Omeprazol"]


def test_lo_registrado_al_cerrar_sin_permiso_de_ver_movimientos(client, como_app_user):
    # Scenario: Lo registrado al cerrar sin permiso de ver Movimientos (TK-11, decisión 13): la
    # cifra se firma, así que se ve con solo view_conteofisico, aunque salga de los Movimientos
    demo = como_app_user
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    permiso = Permission.objects.get(
        content_type__app_label="conteos", codename="view_conteofisico"
    )
    usuario = usuario_nuevo("prueba.solo.conteos")
    usuario.user_permissions.add(permiso)
    usuario = get_user_model().objects.get(pk=usuario.pk)  # sin la caché de permisos
    assert not usuario.has_perm("inventario.view_movimiento")  # control
    client.force_login(usuario)
    raiz = arbol(client.get(url_detalle(2)))
    losartan = demo.med["Losartán"].pk
    assert dato(resultado(raiz, losartan), "registradas") == "20"
    assert dato(impreso(hoja(raiz), losartan), "registradas") == "20"
    assert uno_solo(botones_imprimir(raiz))
    assert not buscar(raiz, data_test="ver-movimientos")  # control: lo demás sigue oculto


def test_las_firmas_del_reporte_siguen_igual(consulta):
    # Scenario: Las firmas del reporte siguen igual (TK-11, decisión 10)
    # Regresión de la decisión 10: el reporte no pasa primera_firma, y sigue diciendo "Elaboró";
    # su hoja de estilos propia (decisión 11) se carga junto a la común
    respuesta = consulta.get(reverse("reportes:mensual") + "?anio=2026&mes=9")
    raiz = arbol(respuesta)
    firmas = dato(raiz, "firmas")
    assert "Elaboró (nombre y firma)" in firmas and FIRMA not in firmas
    hojas_de_estilo = [n["attrs"].get("href", "") for n in buscar(raiz, "link")]
    assert any(h.endswith("css/reporte.css") for h in hojas_de_estilo), hojas_de_estilo
    assert any(h.endswith("css/impresion.css") for h in hojas_de_estilo), hojas_de_estilo


def test_la_hoja_sin_javascript_ni_estilos_en_linea(consulta):
    # Scenario: La hoja sin JavaScript ni estilos en línea (TK-11)
    # Como test_sin_javascript_en_linea_y_con_labels de TK-07, que solo mira el conteo 2: aquí,
    # el conteo cerrado con su hoja y su botón (CSP, ADR-0002 y ADR-0029)
    respuesta = consulta.get(url_detalle(1))
    assert respuesta.status_code == 200  # control: la página del conteo, no una de error
    raiz = arbol(respuesta)
    todos = list(buscar(raiz))
    for nodo in todos:
        if nodo["tag"] == "script":
            assert nodo["attrs"].get("src"), nodo["attrs"]
        assert nodo["tag"] != "style"
        assert "style" not in nodo["attrs"], (nodo["tag"], nodo["attrs"])
        assert not [a for a in nodo["attrs"] if a.startswith("on")], nodo["attrs"]
    ids = [n["attrs"]["id"] for n in todos if n["attrs"].get("id")]
    assert len(ids) == len(set(ids)), ids
