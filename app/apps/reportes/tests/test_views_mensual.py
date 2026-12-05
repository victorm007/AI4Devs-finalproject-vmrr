"""Pantalla del reporte mensual (TK-09, HU-04), por HTTP, con el mock y como app_user.

La vista usa la fecha real: no pasa hoy al selector. Los meses del mock (septiembre y octubre de
2026) ya terminaron, así que sus cifras no dependen del día en que corre la suite; las fechas
fijas se prueban en el selector (TK-08). El historial con fecha se arma con registrar(), de
test_selectors.py, que también deja la Existencia al día.

La tabla y las tarjetas están las 2 en el HTML (una se ve en escritorio, la otra en el celular):
cada cifra se comprueba en las 2.

Rojo esperado: ImportError al cargar el archivo (cannot import name 'views' from 'apps.reportes').
"""

import re
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise

import pytest
from django.db import connection
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Usuario
from apps.conteos.templatetags.conteos_extras import fecha_hora_larga
from apps.conteos.tests.test_views_lista import arbol, buscar, texto_de
from apps.entidades.models import Residente
from apps.inventario import services
from apps.reportes import views
from apps.reportes.forms import mes_anterior
from apps.reportes.tests.test_selectors import hora, registrar
from pruebas import ejecutar_sql

pytestmark = [pytest.mark.django_db, pytest.mark.http]

MARIA, JOSE, CARMEN = 101, 102, 103
CIFRAS = ("inicial", "entradas", "recibidas", "enviadas", "bajas", "final")
TITULOS = ("Saldo inicial", "Entradas", "Recibidas", "Enviadas", "Bajas", "Saldo final")
INCLUYE, POSTERIORES = "Incluye correcciones", "Corregido en un mes posterior"


# ---------------------------------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def consulta(client, como_app_user):
    """consulta.demo (Solo lectura) con sesión, y la base como app_user."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    yield
    assert ejecutar_sql("SELECT * FROM v_conciliacion_existencia", rol="app_owner") == []


def pedir(cliente, anio=None, mes=None, entidad=None, **cabeceras):
    filtros = {"anio": anio, "mes": mes, "entidad": entidad}
    filtros = {nombre: valor for nombre, valor in filtros.items() if valor is not None}
    return cliente.get(reverse("reportes:mensual"), filtros, headers=cabeceras)


def uno(nodo, **atributos):
    (encontrado,) = buscar(nodo, **atributos)
    return encontrado


def partes(respuesta):
    """La tabla y las tarjetas."""
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    return uno(raiz, data_test="tabla"), uno(raiz, data_test="tarjetas")


def renglones(parte):
    """{(id de la Entidad, id del Medicamento): nodo del renglón}, en el orden de la página."""
    return {
        (int(e["attrs"]["data-entidad"]), int(r["attrs"]["data-medicamento"])): r
        for e in buscar(parte, data_test="entidad")
        for r in buscar(e, data_test="renglon")
    }


def cifras(renglon):
    return tuple(texto_de(uno(renglon, data_test=nombre)) for nombre in CIFRAS)


def motivos(renglon):
    return [texto_de(nodo) for nodo in buscar(renglon, data_test="motivo")]


def leyendas(renglon):
    return [
        texto_de(nodo)
        for nombre in ("incluye", "posteriores")
        for nodo in buscar(renglon, data_test=nombre)
    ]


def del_encabezado(respuesta):
    """Las leyendas del encabezado, iguales en la pantalla y en la hoja impresa."""
    raiz = arbol(respuesta)
    por_lugar = []
    for lugar in ("encabezado-pantalla", "encabezado-impreso"):
        texto = texto_de(uno(raiz, data_test=lugar))
        por_lugar.append([leyenda for leyenda in (INCLUYE, POSTERIORES) if leyenda in texto])
    assert por_lugar[0] == por_lugar[1]
    return por_lugar[0]


def comprobar(respuesta, entidad_id, medicamento, esperado, *, por=(), con=()):
    """Las cifras, los motivos y las leyendas de un renglón, en la tabla y en las tarjetas."""
    for parte in partes(respuesta):
        renglon = renglones(parte)[entidad_id, medicamento.pk]
        assert cifras(renglon) == tuple(str(numero) for numero in esperado)
        assert motivos(renglon) == list(por)
        assert leyendas(renglon) == list(con)


# ---------------------------------------------------------------------------------------------
# Quién la ve
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("usuario", ["consulta.demo", "operador.demo"])
def test_la_ven_los_2_grupos(client, como_app_user, usuario):
    client.force_login(Usuario.objects.get(username=usuario))
    assert pedir(client, 2026, 9).status_code == 200
    # Y su entrada en el menú
    menu = arbol(client.get("/existencias/"))
    assert "Reporte" in [texto_de(a) for a in buscar(menu, "a", href="/reportes/mensual/")]


def test_sin_grupo_responde_403(client, como_app_user):
    ejecutar_sql(
        "DELETE FROM usuario_groups WHERE usuario_id = "
        "(SELECT id FROM usuario WHERE username = 'consulta.demo')",
        rol="app_owner",
    )
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    assert pedir(client, 2026, 9).status_code == 403


def test_el_menu_no_muestra_el_reporte_sin_permiso(como_app_user):
    def barra(usuario):
        peticion = RequestFactory().get("/")
        peticion.user = usuario
        return render_to_string("base.html", request=peticion)

    sin_grupo = Usuario.objects.create_user("prueba.sin.grupo", password="Prueba-sin-grupo-2026")
    enlace = f'href="{reverse("reportes:mensual")}"'
    assert enlace in barra(como_app_user.operador)  # control
    assert enlace not in barra(sin_grupo)


def test_sin_sesion_va_al_login_y_vuelve_al_reporte(client, como_app_user):
    respuesta = pedir(client, 2026, 9, MARIA)
    assert respuesta.status_code == 302
    respuesta = client.post(
        respuesta["Location"], {"username": "consulta.demo", "password": "DemoLectura2026!"}
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == "/reportes/mensual/?anio=2026&mes=9&entidad=101"


def test_sin_sesion_por_htmx_redirige_la_pagina_entera(client, como_app_user):
    respuesta = pedir(client, 2026, 9, **{"HX-Request": "true"})
    assert respuesta["HX-Redirect"].startswith("/accounts/login/?next=/reportes/mensual/")


def test_es_de_solo_lectura(consulta):
    assert consulta.post(reverse("reportes:mensual")).status_code == 405


# ---------------------------------------------------------------------------------------------
# Las cifras de HU-04
# ---------------------------------------------------------------------------------------------


def test_septiembre_de_una_residente(consulta, como_app_user):
    med = como_app_user.med
    respuesta = pedir(consulta, 2026, 9, MARIA)
    consumo = "Consumo / administración"
    comprobar(respuesta, MARIA, med["Atorvastatina"], (0, 30, 0, 0, 29, 1), por=[f"{consumo}: 29"])
    comprobar(respuesta, MARIA, med["Metformina"], (0, 60, 0, 0, 58, 2), por=[f"{consumo}: 58"])
    for parte in partes(respuesta):
        assert {entidad for entidad, _ in renglones(parte)} == {MARIA}
    assert del_encabezado(respuesta) == []


def test_septiembre_de_todas_con_las_perdidas(consulta, como_app_user):
    med, hogar = como_app_user.med, como_app_user.hogar.pk
    respuesta = pedir(consulta, 2026, 9)
    for parte in partes(respuesta):
        orden = [int(e["attrs"]["data-entidad"]) for e in buscar(parte, data_test="entidad")]
        assert orden == [hogar, MARIA, JOSE, CARMEN]
    comprobar(respuesta, hogar, med["Aspirina Protect"], (0, 60, 0, 0, 2, 58), por=["Merma: 2"])
    comprobar(respuesta, hogar, med["Tempra"], (0, 24, 0, 0, 24, 0), por=["Caducidad: 24"])
    comprobar(respuesta, hogar, med["Paracetamol"], (0, 100, 0, 20, 0, 80))
    comprobar(
        respuesta,
        CARMEN,
        med["Paracetamol"],
        (0, 0, 20, 0, 6, 14),
        por=["Consumo / administración: 6"],
    )


def test_octubre_de_todas_con_transferencia_y_rotura(consulta, como_app_user):
    med, hogar = como_app_user.med, como_app_user.hogar.pk
    respuesta = pedir(consulta, 2026, 10)
    comprobar(respuesta, hogar, med["Losartán"], (30, 0, 0, 10, 0, 20))
    comprobar(respuesta, JOSE, med["Losartán"], (0, 0, 10, 0, 0, 10))
    comprobar(respuesta, hogar, med["Omeprazol"], (60, 0, 0, 0, 1, 59), por=["Rotura: 1"])
    for parte in partes(respuesta):
        assert (hogar, med["Tempra"].pk) not in renglones(parte)


@pytest.mark.parametrize("entidad", [None, MARIA], ids=["todas", "una"])
@pytest.mark.parametrize("mes", [9, 10])
def test_da_lo_mismo_que_la_api(consulta, como_app_user, mes, entidad):
    parametros = {"anio": 2026, "mes": mes} | ({"entidad_id": entidad} if entidad else {})
    datos = consulta.get("/api/v1/reportes/mensual", parametros).json()
    de_la_api = {
        (e["entidad"]["id"], r["medicamento"]["id"]): tuple(
            Decimal(str(r[campo]))
            for campo in (
                "saldo_inicial",
                "entradas",
                "transferencias_recibidas",
                "transferencias_enviadas",
                "bajas",
                "saldo_final",
            )
        )
        for e in datos["entidades"]
        for r in e["medicamentos"]
    }
    for parte in partes(pedir(consulta, 2026, mes, entidad)):
        de_la_pantalla = {
            clave: tuple(Decimal(numero) for numero in cifras(renglon))
            for clave, renglon in renglones(parte).items()
        }
        assert list(de_la_pantalla.items()) == list(de_la_api.items())  # y en el mismo orden


def test_las_dosis_sin_ceros_de_mas(consulta, como_app_user):
    demo = como_app_user
    registrar("BAJA", demo.med["Eutirox"], Decimal("0.5"), hora(2026, 11, 3), origen=demo.carmen,
              motivo="MERMA")  # fmt: skip
    respuesta = pedir(consulta, 2026, 11, CARMEN)
    comprobar(
        respuesta, CARMEN, demo.med["Eutirox"], (33, 0, 0, 0, "0.5", "32.5"), por=["Merma: 0.5"]
    )


def elementos(nodo):
    """Los hijos directos que son elementos, sin el texto suelto."""
    return [hijo for hijo in nodo["hijos"] if isinstance(hijo, dict)]


def titulos_por_cifra(pares):
    """{cifra: títulos de las celdas que la llevan}: en la celda misma o en algo de adentro."""
    return {
        nombre: [
            titulo
            for titulo, celda in pares
            if celda["attrs"].get("data-test") == nombre or buscar(celda, data_test=nombre)
        ]
        for nombre in CIFRAS
    }


def test_cada_titulo_corresponde_a_su_cifra(consulta):
    # Los demás tests buscan cada cifra por su data-test: no ven un título puesto en otra columna
    esperado = {nombre: [titulo] for nombre, titulo in zip(CIFRAS, TITULOS, strict=True)}
    tabla, tarjetas = partes(pedir(consulta, 2026, 9))
    assert renglones(tabla)  # control
    assert list(renglones(tabla)) == list(renglones(tarjetas))
    # En la tabla, el título es el de la columna de la celda
    thead = uno(tabla, tag="thead")
    (fila,) = [tr for tr in buscar(thead, "tr") if buscar(tr, "th", scope="col")]
    columnas = buscar(fila, "th", scope="col")
    assert columnas == elementos(fila)  # la fila no lleva otras celdas, que moverían las columnas
    titulos = [texto_de(columna) for columna in columnas]
    assert titulos == ["Medicamento", *TITULOS]
    for clave, renglon in renglones(tabla).items():
        pares = list(zip(titulos, elementos(renglon), strict=True))
        assert titulos_por_cifra(pares) == esperado, clave
    # En las tarjetas, es el dt que va justo antes del dd
    for clave, renglon in renglones(tarjetas).items():
        pares = [
            (texto_de(dt), dd)
            for dt, dd in pairwise(elementos(uno(renglon, tag="dl")))
            if (dt["tag"], dd["tag"]) == ("dt", "dd")
        ]
        assert [titulo for titulo, _ in pares] == list(TITULOS), clave
        assert titulos_por_cifra(pares) == esperado, clave


@pytest.mark.parametrize("entidad", [None, MARIA], ids=["todas", "una"])
def test_un_mes_sin_nada(consulta, entidad):
    respuesta = pedir(consulta, 2026, 1, entidad)
    for parte in partes(respuesta):
        texto = texto_de(uno(parte, data_test="sin-datos"))
        assert texto == "No hay saldo ni movimientos registrados en el mes."
    # También se puede imprimir y firmar
    assert len(buscar(arbol(respuesta), "button", id="imprimir")) == 1
    assert len(buscar(arbol(respuesta), data_test="firmas")) == 1


@pytest.mark.parametrize("estado", ["EGRESADO", "FALLECIDO"])
def test_un_residente_que_ya_no_esta_lleva_su_estado(consulta, estado):
    ejecutar_sql(
        "UPDATE residente SET estado = %s, fecha_baja = '2026-11-01' WHERE entidad_id = 101",
        [estado],
        rol="app_owner",
    )
    texto = f"María Guadalupe Hernández López ({estado.lower()})"
    for parte in partes(pedir(consulta, 2026, 9)):
        assert texto in texto_de(parte)
    # Elegida en el filtro, también en el encabezado
    raiz = arbol(pedir(consulta, 2026, 9, MARIA))
    assert [texto_de(n) for n in buscar(raiz, data_test="subtitulo")] == [texto, texto]


# ---------------------------------------------------------------------------------------------
# Las leyendas de correcciones: en el renglón y en el encabezado, una sin la otra y las 2
# ---------------------------------------------------------------------------------------------


def test_incluye_correcciones(consulta, como_app_user):
    med = como_app_user.med
    respuesta = pedir(consulta, 2026, 10, MARIA)
    comprobar(
        respuesta,
        MARIA,
        med["Metformina"],
        (2, 660, 0, 0, 600, 62),
        por=["Corrección de un movimiento: 600"],
        con=[INCLUYE],
    )
    comprobar(respuesta, MARIA, med["Atorvastatina"], (1, 0, 0, 0, 0, 1))
    assert del_encabezado(respuesta) == [INCLUYE]


def test_una_baja_corregida(consulta, como_app_user):
    demo, eutirox = como_app_user, como_app_user.med["Eutirox"]
    cuando = hora(2026, 11, 10)
    baja = registrar("BAJA", eutirox, 5, cuando, origen=demo.carmen, motivo="CONSUMO")
    registrar("ENTRADA", eutirox, 5, cuando, destino=demo.carmen, corrige=baja)
    respuesta = pedir(consulta, 2026, 11, CARMEN)
    comprobar(
        respuesta,
        CARMEN,
        eutirox,
        (33, 5, 0, 0, 5, 33),
        por=["Consumo / administración: 5"],
        con=[INCLUYE],
    )


def entrada_de_octubre(demo):
    """El id de la entrada de 30 Eutirox de Carmen del 3 de octubre, del mock."""
    ((pk,),) = ejecutar_sql(
        "SELECT id FROM movimiento WHERE tipo = 'ENTRADA' AND entidad_destino_id = %s "
        "AND medicamento_id = %s AND fecha_hora >= '2026-10-01'",
        [demo.carmen.pk, demo.med["Eutirox"].pk],
    )
    return pk


def test_corregido_en_un_mes_posterior(consulta, como_app_user):
    demo, eutirox = como_app_user, como_app_user.med["Eutirox"]
    registrar(
        "BAJA",
        eutirox,
        30,
        hora(2026, 11, 10),
        origen=demo.carmen,
        motivo="CORRECCION",
        corrige=entrada_de_octubre(demo),
    )
    octubre = pedir(consulta, 2026, 10, CARMEN)
    comprobar(octubre, CARMEN, eutirox, (3, 30, 0, 0, 0, 33), con=[POSTERIORES])
    assert del_encabezado(octubre) == [POSTERIORES]
    noviembre = pedir(consulta, 2026, 11, CARMEN)
    comprobar(
        noviembre,
        CARMEN,
        eutirox,
        (33, 0, 0, 0, 30, 3),
        por=["Corrección de un movimiento: 30"],
        con=[INCLUYE],
    )
    assert del_encabezado(noviembre) == [INCLUYE]


def test_las_2_leyendas_en_un_renglon(consulta, como_app_user):
    # Metformina de María en octubre (22 y 23), y el 24, corregido en noviembre
    demo, metformina = como_app_user, como_app_user.med["Metformina"]
    ((cantidad,),) = ejecutar_sql("SELECT cantidad FROM movimiento WHERE id = 24")
    registrar(
        "BAJA",
        metformina,
        cantidad,
        hora(2026, 11, 10),
        origen=demo.maria,
        motivo="CORRECCION",
        corrige=24,
    )
    respuesta = pedir(consulta, 2026, 10, MARIA)
    comprobar(
        respuesta,
        MARIA,
        metformina,
        (2, 660, 0, 0, 600, 62),
        por=["Corrección de un movimiento: 600"],
        con=[INCLUYE, POSTERIORES],
    )
    assert del_encabezado(respuesta) == [INCLUYE, POSTERIORES]


def test_las_2_leyendas_en_renglones_distintos(consulta, como_app_user):
    # Cada leyenda sale por su lado: María lleva una, y Carmen, la otra
    demo = como_app_user
    registrar(
        "BAJA",
        demo.med["Eutirox"],
        30,
        hora(2026, 11, 10),
        origen=demo.carmen,
        motivo="CORRECCION",
        corrige=entrada_de_octubre(demo),
    )
    respuesta = pedir(consulta, 2026, 10)
    for parte in partes(respuesta):
        por_renglon = {c: leyendas(r) for c, r in renglones(parte).items() if leyendas(r)}
        assert por_renglon == {
            (MARIA, demo.med["Metformina"].pk): [INCLUYE],
            (CARMEN, demo.med["Eutirox"].pk): [POSTERIORES],
        }
    assert del_encabezado(respuesta) == [INCLUYE, POSTERIORES]


# ---------------------------------------------------------------------------------------------
# El mes: por omisión, en curso y futuro
# ---------------------------------------------------------------------------------------------


def elegido(raiz, nombre):
    (opcion,) = [o for o in buscar(uno(raiz, name=nombre), "option") if "selected" in o["attrs"]]
    return opcion["attrs"]["value"]


def test_abre_el_mes_anterior_de_todas_las_entidades(consulta, monkeypatch):
    monkeypatch.setattr(views, "mes_anterior", lambda: (2026, 9))
    respuesta = pedir(consulta)
    raiz = arbol(respuesta)
    titulos = {texto_de(n) for n in buscar(raiz, data_test="titulo")}
    assert titulos == {"Reporte mensual · septiembre de 2026"}
    assert {texto_de(n) for n in buscar(raiz, data_test="subtitulo")} == {"Todas las entidades"}
    # Los filtros dicen lo mismo que el reporte
    assert (elegido(raiz, "mes"), uno(raiz, name="anio")["attrs"]["value"]) == ("9", "2026")
    assert elegido(raiz, "entidad") == ""


def test_sin_mes_usa_el_anterior_al_de_hoy(consulta):
    antes = mes_anterior()
    raiz = arbol(pedir(consulta))
    assert antes == mes_anterior(), "cambió el mes durante el test: repítelo"
    assert (uno(raiz, name="anio")["attrs"]["value"], elegido(raiz, "mes")) == tuple(
        str(numero) for numero in antes
    )


def test_con_solo_la_entidad_abre_el_mes_anterior(consulta, monkeypatch):
    monkeypatch.setattr(views, "mes_anterior", lambda: (2026, 9))
    for parte in partes(pedir(consulta, entidad=MARIA)):
        assert {entidad for entidad, _ in renglones(parte)} == {MARIA}


def test_el_mes_en_curso(consulta):
    antes = timezone.now()
    hoy = timezone.localdate()
    raiz = arbol(pedir(consulta, hoy.year, hoy.month))
    despues = timezone.now()
    marcas = [texto_de(n) for n in buscar(raiz, data_test="en-curso")]
    assert len(marcas) == 2  # en la pantalla y en la hoja impresa
    posibles = {fecha_hora_larga(antes), fecha_hora_larga(despues)}
    for marca in marcas:
        assert marca.startswith("Saldo a la fecha:")
        assert any(texto in marca for texto in posibles), marca


def test_un_mes_cerrado_no_lleva_la_marca(consulta):
    ayer = timezone.localdate().replace(day=1) - timedelta(days=1)
    respuesta = pedir(consulta, ayer.year, ayer.month)
    assert respuesta.status_code == 200
    assert buscar(arbol(respuesta), data_test="tabla")  # control
    assert "Saldo a la fecha" not in respuesta.content.decode()


# ---------------------------------------------------------------------------------------------
# Filtros inválidos: el aviso y ningún reporte
# ---------------------------------------------------------------------------------------------

ANIO, MES = "Escribe un año de 2020 a 2100.", "Elige un mes de la lista."
INVALIDOS = [
    ({"anio": 2026, "mes": 13}, "error-mes", MES),
    ({"anio": 2026, "mes": "abc"}, "error-mes", MES),
    ({"anio": 2026}, "error-mes", MES),  # uno solo no se completa con el mes anterior
    ({"mes": 9}, "error-anio", ANIO),
    ({"anio": "", "mes": 9}, "error-anio", ANIO),
    ({"anio": 2019, "mes": 9}, "error-anio", ANIO),
    ({"anio": 2026, "mes": 9, "entidad": 999}, "error-entidad", "Esa entidad no existe."),
    ({"anio": 2026, "mes": 9, "entidad": "abc"}, "error-entidad", "Esa entidad no existe."),
]


@pytest.mark.parametrize("htmx", [False, True], ids=["pagina", "htmx"])
@pytest.mark.parametrize(("filtros", "lugar", "mensaje"), INVALIDOS)
def test_un_filtro_invalido(consulta, monkeypatch, filtros, lugar, mensaje, htmx):
    def no_se_calcula(**_):
        raise AssertionError("no debe calcular el reporte")

    monkeypatch.setattr(views, "reporte_mensual", no_se_calcula)
    respuesta = pedir(consulta, **filtros, **({"HX-Request": "true"} if htmx else {}))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    assert texto_de(uno(raiz, data_test=lugar)) == mensaje
    assert uno(raiz, data_test="errores")["attrs"]["role"] == "alert"
    # Nada que imprimir
    assert buscar(raiz, data_test="tabla") == []
    assert buscar(raiz, id="imprimir") == []


def test_los_errores_salen_juntos(consulta):
    raiz = arbol(pedir(consulta, 1999, 13, 999))
    textos = [texto_de(n) for n in uno(raiz, data_test="errores")["hijos"] if isinstance(n, dict)]
    assert textos == [MES, ANIO, "Esa entidad no existe."]


@pytest.mark.parametrize("entidad", [None, MARIA], ids=["todas", "una"])
def test_un_mes_que_aun_no_comienza(consulta, entidad):
    raiz = arbol(pedir(consulta, 2100, 1, entidad))
    assert texto_de(uno(raiz, data_test="error-mes")) == "El mes aún no comienza."
    assert buscar(raiz, data_test="tabla") == []


# ---------------------------------------------------------------------------------------------
# La página, el fragmento de HTMX y la hoja impresa
# ---------------------------------------------------------------------------------------------


def test_htmx_recibe_solo_el_reporte(consulta):
    respuesta = pedir(consulta, 2026, 9, **{"HX-Request": "true"})
    texto = respuesta.content.decode()
    assert "<html" not in texto and 'id="filtro-reporte"' not in texto
    assert buscar(arbol(respuesta), data_test="tabla")


def test_al_restaurar_el_historial_llega_la_pagina(consulta):
    respuesta = pedir(
        consulta, 2026, 9, **{"HX-Request": "true", "HX-History-Restore-Request": "true"}
    )
    assert "<html" in respuesta.content.decode()


def test_los_filtros_se_envian_por_get_y_por_htmx(consulta):
    form = uno(arbol(pedir(consulta, 2026, 9)), tag="form", id="filtro-reporte")
    atributos = form["attrs"]
    assert (atributos["method"], atributos["action"]) == ("get", "/reportes/mensual/")
    assert atributos["hx-get"] == "/reportes/mensual/"
    assert atributos["hx-target"] == "#reporte"
    assert atributos["hx-push-url"] == "true"
    assert len(buscar(form, "noscript")) == 1  # sin JavaScript, hay un botón


def test_el_encabezado(consulta, como_app_user):
    antes = timezone.now()
    raiz = arbol(pedir(consulta, 2026, 9, MARIA))
    despues = timezone.now()
    usuario = Usuario.objects.get(username="consulta.demo")
    quien = usuario.get_full_name() or usuario.username
    posibles = {f"Generado el {fecha_hora_larga(h)} por {quien}" for h in (antes, despues)}
    for lugar in ("encabezado-pantalla", "encabezado-impreso"):
        encabezado = uno(raiz, data_test=lugar)
        assert como_app_user.hogar.nombre in texto_de(encabezado)
        titulo = texto_de(uno(encabezado, data_test="titulo"))
        assert titulo == "Reporte mensual · septiembre de 2026"
        subtitulo = texto_de(uno(encabezado, data_test="subtitulo"))
        assert subtitulo == "María Guadalupe Hernández López"
        assert texto_de(uno(encabezado, data_test="generado")) in posibles


def test_sin_nombre_completo_el_encabezado_lleva_el_usuario(consulta):
    ejecutar_sql(
        "UPDATE usuario SET first_name = '', last_name = '' WHERE username = 'consulta.demo'",
        rol="app_owner",
    )
    raiz = arbol(pedir(consulta, 2026, 9))
    for nodo in buscar(raiz, data_test="generado"):
        assert texto_de(nodo).endswith("por consulta.demo")


def test_lo_que_se_repite_en_cada_hoja_va_en_thead_y_tfoot(consulta):
    tabla, _ = partes(pedir(consulta, 2026, 9))
    assert buscar(uno(tabla, tag="thead"), data_test="encabezado-impreso")
    aviso = texto_de(uno(uno(tabla, tag="tfoot"), data_test="confidencial"))
    assert aviso == "Documento confidencial: contiene datos personales y de salud (LFPDPPP)"
    # Las firmas, en el último renglón: si fueran después de la tabla, podrían quedar solas en una
    # hoja sin encabezado ni aviso
    cuerpos = buscar(tabla, "tbody")
    assert [bool(buscar(c, data_test="firmas")) for c in cuerpos] == [False] * (
        len(cuerpos) - 1
    ) + [True]


def test_el_boton_imprimir_sin_javascript_en_linea(consulta):
    respuesta = pedir(consulta, 2026, 9)
    raiz = arbol(respuesta)
    boton = uno(raiz, tag="button", id="imprimir")
    assert texto_de(boton) == "Imprimir"
    assert "data-imprimir" in boton["attrs"]
    assert boton["attrs"]["type"] == "button"
    fuentes = [s["attrs"].get("src", "") for s in buscar(raiz, "script")]
    assert any("js/impresion" in fuente for fuente in fuentes), fuentes
    hojas = [h["attrs"].get("href", "") for h in buscar(raiz, "link", rel="stylesheet")]
    assert any("css/impresion" in hoja for hoja in hojas), hojas
    # ADR-0002: nada en línea
    assert all(fuentes)
    texto = respuesta.content.decode()
    assert not re.search(r"<style|\sstyle=|\son[a-z]+=", texto)


def test_los_datos_no_se_escapan_de_la_pagina(consulta):
    # Un nombre con HTML sale como texto
    ejecutar_sql(
        "UPDATE residente SET primer_nombre = '<b>x</b>' WHERE entidad_id = 101", rol="app_owner"
    )
    texto = pedir(consulta, 2026, 9, MARIA).content.decode()
    assert "<b>x</b>" not in texto
    assert "&lt;b&gt;x&lt;/b&gt;" in texto


def test_sin_n_mas_1(consulta, como_app_user):
    demo = como_app_user
    with CaptureQueriesContext(connection) as antes:
        pedir(consulta, 2026, 11)
    nuevos = {"Cozaar", "Donepezilo", "Exelon", "Quetiapina", "Tempra"}
    for nombre in nuevos:
        registrar("ENTRADA", demo.med[nombre], 3, hora(2026, 11, 5), destino=demo.maria)
    Residente.objects.filter(pk=JOSE).update(estado="EGRESADO", fecha_baja=date(2026, 11, 1))
    with CaptureQueriesContext(connection) as despues:
        respuesta = pedir(consulta, 2026, 11)
    tabla, _ = partes(respuesta)
    assert len([c for c in renglones(tabla) if c[0] == MARIA]) == 2 + len(nuevos)  # control
    assert len(despues) == len(antes)


def test_el_reporte_sigue_a_los_movimientos(consulta, como_app_user):
    # Sin caché: un Movimiento nuevo sale en la siguiente carga
    demo = como_app_user
    hoy = timezone.localdate()
    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad=Decimal("7.5"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    respuesta = pedir(consulta, hoy.year, hoy.month, CARMEN)
    comprobar(respuesta, CARMEN, demo.med["Eutirox"], (33, "7.5", 0, 0, 0, "40.5"))
