"""Ninguna pantalla del inventario ni del conteo se guarda en el navegador (TK-04 y TK-07).

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (como_app_user). Cada una de las 13 pantallas responde con Cache-Control no-store y
Vary con HX-Request y HX-History-Restore-Request (SinCacheMixin, punto de integración 16;
revisión acotada de TK-03, menor 4; ADR-0002 y ADR-0021), también en su redirección al login:
- Las 6 de TK-04 (criterio 13): Existencias, los 3 formularios, el historial y la corrección de
  #24.
- Las 3 de lectura del conteo de TK-07, parte 1 (pendiente 1; Scenario "Sin caché en las
  pantallas del conteo"): la lista, el detalle del conteo 2 y los Movimientos del período de
  Omeprazol (id 5) en el conteo 2.
- Las 3 del conteo que escriben, de TK-07, parte 2 (Scenario "Sin caché en las pantallas que
  escriben"): iniciar, agregar al conteo 2 y la confirmación del cierre del conteo 2. Solo
  operador.demo las abre, así que no van en DE_LOS_2_GRUPOS.
- El reporte mensual, de TK-09. Lo ven los 2 grupos.
Al terminar cada test, v_conciliacion_existencia queda vacía.

Cuando TK-11 agregue pantallas, agrega su URL a PANTALLAS (y, si también las ve
consulta.demo, a DE_LOS_2_GRUPOS).

Rojo esperado (TK-04): NoReverseMatch en los casos de las 5 rutas nuevas (entrada,
transferencia, baja, historial y correccion). Los 3 casos de inventario:existencias (uno por
test) nacen en verde: son de regresión, porque TK-03 ya responde así y la tarea 1.1 (los mixins)
lo conserva.

Rojo esperado (TK-07, parte 1): NoReverseMatch ('conteos' is not a registered namespace) en los
casos del conteo (conteos, conteo y movimientos-del-periodo de cada test). Los casos de las 6
pantallas de TK-04 siguen en verde: son de regresión.

Rojo esperado (TK-07, parte 2): NoReverseMatch ('iniciar', 'agregar' o 'cierre' is not a valid
view function or pattern name) en los casos iniciar-conteo, agregar y cierre de los 2 primeros
tests (6 casos). Los otros 9 casos de cada test y los 5 de
test_las_pantallas_de_los_2_grupos_tampoco_para_solo_lectura siguen en verde: son de regresión.

Rojo esperado (TK-09): NoReverseMatch ('reportes' is not a registered namespace) en los 3 casos
reporte-mensual. Los otros 29 siguen en verde.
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
    # TK-07, parte 1: las 3 pantallas de lectura del conteo (Scenario "Sin caché en las
    # pantallas del conteo"); los ids son los del mock (conteo 2 del Hogar, Omeprazol 5)
    ("conteos:lista", {}),
    ("conteos:detalle", {"pk": 2}),
    ("conteos:movimientos", {"pk": 2, "medicamento_id": 5}),
    # TK-07, parte 2: las 3 pantallas del conteo que escriben y tienen GET (Scenario "Sin caché
    # en las pantallas que escriben"): iniciar, agregar y la confirmación del cierre del conteo 2.
    # La captura no entra: su GET redirige al detalle, y su respuesta HTMX con no-store la
    # comprueba test_capturar_un_renglon_que_cuadra (apps/conteos/tests/test_views_conteo.py)
    ("conteos:iniciar", {}),
    ("conteos:agregar", {"pk": 2}),
    ("conteos:cierre", {"pk": 2}),
    # TK-09: el reporte mensual, que abre el mes anterior
    ("reportes:mensual", {}),
]
IDS = [
    "existencias",
    "entrada",
    "transferencia",
    "baja",
    "historial",
    "correccion",
    "conteos",
    "conteo",
    "movimientos-del-periodo",
    "iniciar-conteo",
    "agregar",
    "cierre",
    "reporte-mensual",
]

# Las que también ve consulta.demo (Solo lectura)
DE_LOS_2_GRUPOS = [
    ("inventario:existencias", {}),
    ("inventario:historial", {}),
    ("conteos:lista", {}),
    ("conteos:detalle", {"pk": 2}),
    ("conteos:movimientos", {"pk": 2, "medicamento_id": 5}),
    ("reportes:mensual", {}),
]
IDS_DE_LOS_2_GRUPOS = [
    "existencias",
    "historial",
    "conteos",
    "conteo",
    "movimientos-del-periodo",
    "reporte-mensual",
]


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


@pytest.mark.parametrize(("nombre", "kwargs"), DE_LOS_2_GRUPOS, ids=IDS_DE_LOS_2_GRUPOS)
def test_las_pantallas_de_los_2_grupos_tampoco_para_solo_lectura(consulta, nombre, kwargs):
    # Scenario: Sin caché en las 6 pantallas (TK-04, criterio 13): las que también ve
    # consulta.demo responden igual con su sesión
    respuesta = consulta.get(reverse(nombre, kwargs=kwargs))
    assert respuesta.status_code == 200
    assert "no-store" in respuesta.get("Cache-Control", ""), respuesta.get("Cache-Control")
    assert {"hx-request", "hx-history-restore-request"} <= vary(respuesta), respuesta.get("Vary")
