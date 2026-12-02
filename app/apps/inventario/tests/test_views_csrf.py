"""Los POST de las pantallas comprueban el token CSRF (TK-07; revisión de TK-04, nit 6).

Capa HTTP: URL + vista + plantilla, sobre el dataset mock y como app_user (como_app_user). El
cliente de pruebas de Django omite la comprobación de CSRF, así que un {% csrf_token %} olvidado
no lo detectaba ningún test de vista. Aquí, con Client(enforce_csrf_checks=True) y la sesión de
operador.demo: sin token, 403 y nada cambia; con el token que trae el <form> de la página, la
respuesta normal de esos datos válidos (302, PRG) y el cambio hecho. El token se lee del HTML
del <form> cuyo action es la ruta del POST, no de context["csrf_token"]: el procesador de
contexto lo pone aunque la plantilla no dibuje {% csrf_token %}, y entonces el test no
detectaría el olvido (revisión de f064942, M3). Al terminar cada test,
v_conciliacion_existencia queda vacía.

Cubre el Scenario "CSRF real en los 8 POST" del delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-captura/specs/inventario: los 3
formularios de
Movimientos y la corrección de #24 (TK-04), e iniciar, la captura, agregar y el cierre del
conteo (TK-07, parte 2). El action de cada formulario del conteo es exactamente su ruta, sin
query (design, decisión 8); los de TK-04 se envían a su propia URL, que aquí no lleva query.
Cuando TK-09 o TK-11 agreguen un POST, lo agregan a POSTS.

Datos (ids del mock, sección 3.4): Carmen 103, el Hogar 1, Eutirox 8, Paracetamol 6, Losartán
2, Ventolin 13; la corrección de la entrada #24 (60 Metformina de María, que tiene 62); el
conteo 2 del Hogar, EN_PROCESO, con 3 renglones capturados (se puede cerrar).

Diferencias con la guía (sección 3.7): con el token se exige 302 (no "200 o 302"), porque los
datos son válidos y cada pantalla sigue PRG sin HTMX, y se comprueba el cambio; sin token se
comprueba además que la página del formulario existe (200), para que un 404 no pase por 403, y
que nada cambió.

Rojo esperado: los 4 casos del conteo (iniciar, captura, agregar y cierre) de los 2 tests. Las
páginas de iniciar, agregar y el cierre no existen (el GET de control responde 404); la de la
captura (/conteos/2/) sí, pero sin el <form action="/conteos/2/renglones/">, y el POST a esa
ruta responde 404 en vez de 403. Los 4 casos de TK-04 nacen en verde: son de regresión (sus plantillas ya
tienen {% csrf_token %} y el middleware ya lo exige). Para comprobar el rojo de verdad, quitar
un {% csrf_token %} de una plantilla: test_con_el_token_del_formulario_responde_normal falla con
"no tiene {% csrf_token %}" (anotarlo en el PR).
"""

import re

import pytest
from django.test import Client

from apps.conteos.models import ConteoFisico, DetalleConteo
from apps.inventario.models import MotivoBaja, Movimiento
from pruebas import ejecutar_sql

pytestmark = [pytest.mark.django_db, pytest.mark.http]

# (nombre, ruta del POST, página con su <form>, datos); los ids son los del mock
POSTS = [
    (
        "entrada",
        "/inventario/entradas/",
        "/inventario/entradas/",
        {
            "destino": 103,
            "medicamento": 8,
            "cantidad": "30",
            "origen_entrada": "FAMILIAR",
            "entregado_por": "Rosa Torres",
        },
    ),
    (
        "transferencia",
        "/inventario/transferencias/",
        "/inventario/transferencias/",
        {"origen": 1, "destino": 103, "medicamento": 6, "cantidad": "10"},
    ),
    (
        "baja",
        "/inventario/bajas/",
        "/inventario/bajas/",
        {"origen": 1, "medicamento": 6, "cantidad": "1", "motivo_baja": "CONSUMO"},
    ),
    (
        "correccion",
        "/inventario/movimientos/24/correccion/",
        "/inventario/movimientos/24/correccion/",
        {},
    ),
    (
        "iniciar",
        "/conteos/nuevo/",
        "/conteos/nuevo/",
        {"entidad": 103, "periodo_inicio": "2026-10-01", "periodo_fin": "2026-10-31"},
    ),
    (
        "captura",
        "/conteos/2/renglones/",
        "/conteos/2/",
        {"medicamento": 2, "cantidad_fisica": "20"},
    ),
    (
        "agregar",
        "/conteos/2/renglones/nuevo/",
        "/conteos/2/renglones/nuevo/",
        {"medicamento": 13, "cantidad_fisica": "2"},
    ),
    ("cierre", "/conteos/2/cierre/", "/conteos/2/cierre/", {}),
]
IDS = [p[0] for p in POSTS]


@pytest.fixture
def operador_csrf(como_app_user):
    """operador.demo con un cliente que sí comprueba el CSRF, y la base como app_user."""
    cliente = Client(enforce_csrf_checks=True)
    cliente.force_login(como_app_user.operador)
    return cliente


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


def token_del_formulario(html: str, accion: str) -> str:
    """El csrfmiddlewaretoken del <form> cuyo action es accion; falla si no lo tiene."""
    formulario = re.search(rf'<form[^>]*action="{re.escape(accion)}"[^>]*>(.*?)</form>', html, re.S)
    assert formulario, f'la página no tiene <form action="{accion}">'
    token = re.search(r'name="csrfmiddlewaretoken"\s+value="([^"]+)"', formulario.group(1))
    assert token, f'el <form action="{accion}"> no tiene {{% csrf_token %}}'
    return token.group(1)


def con_motivo(datos: dict) -> dict:
    """El motivo de la baja va por su pk, que en POSTS todavía no se conoce."""
    if "motivo_baja" in datos:
        return {**datos, "motivo_baja": MotivoBaja.objects.get(clave=datos["motivo_baja"]).pk}
    return datos


def foto() -> tuple:
    """Lo que un POST de estas pantallas puede cambiar: Movimientos, conteos y sus renglones."""
    return (
        Movimiento.objects.count(),
        list(ConteoFisico.objects.order_by("pk").values_list("pk", "estado")),
        list(
            DetalleConteo.objects.order_by("pk").values_list(
                "pk", "medicamento_id", "cantidad_fisica"
            )
        ),
    )


@pytest.mark.parametrize(("nombre", "ruta", "pagina", "datos"), POSTS, ids=IDS)
def test_sin_token_responde_403(operador_csrf, nombre, ruta, pagina, datos):
    # Scenario: CSRF real en los 8 POST (sin token, 403 y sin cambios)
    # Control: la página del formulario existe para este usuario
    assert operador_csrf.get(pagina).status_code == 200, pagina
    antes = foto()
    respuesta = operador_csrf.post(ruta, con_motivo(datos))
    assert respuesta.status_code == 403, (nombre, respuesta.status_code)
    assert foto() == antes


@pytest.mark.parametrize(("nombre", "ruta", "pagina", "datos"), POSTS, ids=IDS)
def test_con_el_token_del_formulario_responde_normal(operador_csrf, nombre, ruta, pagina, datos):
    # Scenario: CSRF real en los 8 POST (con el token leído del <form> de su página)
    pantalla = operador_csrf.get(pagina)
    assert pantalla.status_code == 200, pagina
    token = token_del_formulario(pantalla.content.decode(), ruta)
    antes = foto()
    respuesta = operador_csrf.post(ruta, {**con_motivo(datos), "csrfmiddlewaretoken": token})
    # Datos válidos sin HTMX: Post/Redirect/Get, y el cambio hecho
    assert respuesta.status_code == 302, (nombre, respuesta.status_code)
    assert foto() != antes, nombre
