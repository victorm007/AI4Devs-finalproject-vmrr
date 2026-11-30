"""Ninguna pantalla del inventario se guarda en el navegador (TK-04, criterio 13).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (como_app_user). Cada pantalla (Existencias, los 3 formularios, el historial y la
corrección de #24) responde con Cache-Control no-store y Vary con HX-Request y
HX-History-Restore-Request (SinCacheMixin, punto de integración 16; revisión acotada de TK-03,
menor 4; ADR-0002 y ADR-0021), también en su redirección al login. Al terminar cada test,
v_conciliacion_existencia queda vacía.

Cuando TK-07, TK-09 y TK-11 agreguen pantallas, agregan su URL a PANTALLAS.

Rojo esperado: NoReverseMatch en los casos de las 5 rutas nuevas (entrada, transferencia,
baja, historial y correccion). Los 3 casos de inventario:existencias (uno por test) nacen en
verde: son de regresión, porque TK-03 ya responde así y la tarea 1.1 (los mixins) lo conserva.
"""

import pytest
from django.urls import reverse

from apps.accounts.models import Usuario
from pruebas import ejecutar_sql

pytestmark = [pytest.mark.django_db, pytest.mark.http]

PANTALLAS = [
    ("inventario:existencias", {}),
    ("inventario:entrada", {}),
    ("inventario:transferencia", {}),
    ("inventario:baja", {}),
    ("inventario:historial", {}),
    ("inventario:correccion", {"pk": 24}),
]
IDS = ["existencias", "entrada", "transferencia", "baja", "historial", "correccion"]


@pytest.fixture
def operador(client, como_app_user):
    """operador.demo (Lectura y escritura) con sesión, y la base como app_user."""
    client.force_login(como_app_user.operador)
    return client


@pytest.fixture
def consulta(client, como_app_user):
    """consulta.demo (Solo lectura) con sesión, y la base como app_user."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


def vary(respuesta) -> set[str]:
    return {valor.strip().lower() for valor in respuesta.get("Vary", "").split(",")}


@pytest.mark.parametrize(("nombre", "kwargs"), PANTALLAS, ids=IDS)
def test_ninguna_pantalla_se_guarda_en_el_navegador(operador, nombre, kwargs):
    # Scenario: Sin caché en las 6 pantallas (TK-04, criterio 13)
    respuesta = operador.get(reverse(nombre, kwargs=kwargs))
    assert respuesta.status_code == 200
    assert "no-store" in respuesta.get("Cache-Control", ""), respuesta.get("Cache-Control")
    assert {"hx-request", "hx-history-restore-request"} <= vary(respuesta), respuesta.get("Vary")


@pytest.mark.parametrize(("nombre", "kwargs"), PANTALLAS, ids=IDS)
def test_tampoco_la_redireccion_al_login(client, datos_demo, nombre, kwargs):
    # Scenario: Tampoco la redirección al login (TK-04, criterio 13)
    respuesta = client.get(reverse(nombre, kwargs=kwargs))
    assert respuesta.status_code == 302
    assert respuesta["Location"].startswith("/accounts/login/?next="), respuesta["Location"]
    assert "no-store" in respuesta.get("Cache-Control", ""), respuesta.get("Cache-Control")


@pytest.mark.parametrize(
    ("nombre", "kwargs"),
    [("inventario:existencias", {}), ("inventario:historial", {})],
    ids=["existencias", "historial"],
)
def test_las_pantallas_de_los_2_grupos_tampoco_para_solo_lectura(consulta, nombre, kwargs):
    # Scenario: Sin caché en las 6 pantallas (TK-04, criterio 13): las que también ve
    # consulta.demo responden igual con su sesión
    respuesta = consulta.get(reverse(nombre, kwargs=kwargs))
    assert respuesta.status_code == 200
    assert "no-store" in respuesta.get("Cache-Control", ""), respuesta.get("Cache-Control")
    assert {"hx-request", "hx-history-restore-request"} <= vary(respuesta), respuesta.get("Vary")
