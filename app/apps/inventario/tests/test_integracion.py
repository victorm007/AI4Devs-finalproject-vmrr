"""Integración de TK-01 a TK-11.

Escenarios de la sección 6 del readme y de integracion.md.

Cada escenario registra Movimientos con services.py (TK-02), sobre el esquema y los permisos de
app_user (TK-01), y comprueba lo que muestra la pantalla de Existencias (TK-03): Vista →
Servicio → Base de datos → v_conciliacion_existencia. Los escenarios 6 y 7 registran desde los
formularios de TK-04 (Entrada, Baja y corrección por HTTP). Toda la base se usa como app_user
(como_app_user, punto de integración 4), y al terminar cada test la conciliación queda vacía
(punto de integración 8).

Los escenarios usan entidad_id en lugar del nombre mostrado, para no depender del formato de
Entidad.__str__.

Diferencias con integracion.md: el fixture de la conciliación depende de datos_demo, para que su
comprobación final corra antes de que pytest-django revierta la transacción del test, y lee la
vista como app_owner (como test_services.py), porque lo que se comprueba es el dato, no el
privilegio.

Rojo esperado: URL = reverse("inventario:existencias") falla al recolectar el módulo
(NoReverseMatch) y ningún test llega a correr.

Ajustes de la revisión adversarial de TK-04 (tk-04-ajustes-revision, N4): solo cambia este
docstring, que ahora incluye TK-04; ningún test cambia, así que no hay rojo esperado y todos
siguen en verde (regresión).

TK-06, escenario 8 (test_una_diferencia_del_conteo_se_resuelve_con_una_baja): un conteo del
Hogar se captura y se cierra con el servicio de conteos (TK-06), la pantalla de Existencias
(TK-03) sigue igual porque el conteo no ajusta (ADR-0015), y la diferencia se resuelve con una
baja de TK-02. El servicio y los modelos de conteos se importan dentro del test, para que los
otros 7 escenarios sigan en verde durante el rojo. Rojo esperado: ModuleNotFoundError (No module
named 'apps.conteos.services') solo en ese test.

TK-07, escenario 9 (test_el_conteo_se_resuelve_desde_sus_pantallas): operador.demo captura 18
Losartán en el conteo 2 y lo cierra desde las pantallas del conteo (TK-07), que llaman a
conteos/services.py (TK-06); Existencias (TK-03) sigue mostrando 20, porque el conteo no ajusta
(ADR-0015). Después guarda la baja de 2 que ofrece el renglón: el formulario de baja de TK-04,
ya llenado, que llama a inventario/services.py (TK-02); Existencias muestra 18, el renglón
conserva 20 registradas y −2, y v_conciliacion_existencia queda vacía. El fixture cliente es
consulta.demo, así que el escenario cambia de usuario con force_login(demo.operador), como los
de TK-04; la base sigue como app_user. Las rutas del conteo se resuelven y sus modelos se
importan dentro del test. Rojo esperado: NoReverseMatch ('captura' is not a valid view function
or pattern name) solo en ese test; los 8 escenarios anteriores siguen en verde.

Ajustes de la revisión acotada de 587f388 (tk-07-ajustes-revision-3, nit de tests; design,
decisión 4; Scenario "El conteo se resuelve desde sus pantallas" del delta
openspec/changes/archive/2026-12-01-tk-07-ajustes-revision-3/specs/conteos): en el escenario 9,
la baja se guarda por fila.url_resolver, que ya trae siguiente=/conteos/2/, así que vuelve al
conteo (302 con Location exactamente /conteos/2/, no al historial); Existencias muestra 18, y el
detalle del conteo 2 tiene una sola línea data-test="registrado", la del renglón de Losartán:
"Movimientos registrados: 2 de 2 dosis · completo" (también Fila.resumen). El HTML se lee con
_LoRegistrado, un html.parser mínimo. Rojo esperado: solo la comparación del texto (hoy la
línea dice "Registrado: 2 de 2 dosis · completo"); el 302 a /conteos/2/ ya pasa (lo implementó
tk-07-ajustes-revision-2), y los otros 8 escenarios siguen en verde.

TK-05, escenario 10 (test_la_api_y_la_pantalla_coinciden_despues_de_una_entrada): después de una
entrada de 30 Eutirox a Carmen con el servicio de TK-02, GET /api/v1/existencias?entidad_id=103
(TK-05) y la pantalla de Existencias filtrada por Carmen (TK-03) dan lo mismo: Eutirox 63, Exelon
3 y Paracetamol 14, y v_conciliacion_existencia queda vacía. La ruta de la API se resuelve dentro
del test. Rojo esperado: NoReverseMatch ('api' is not a registered namespace) solo en ese test;
los 9 escenarios anteriores siguen en verde.

TK-10, escenario 11 (test_el_catalogo_y_las_existencias_encuentran_lo_mismo): "LOSARTÁN" encuentra
Hyzaar en GET /api/v1/medicamentos, pero no en la pantalla de Existencias, porque no tiene. Después
de una entrada de 30 Hyzaar a Carmen con el servicio de TK-02, las 2 consultas de la API y la
pantalla encuentran Cozaar, Hyzaar y Losartán, y v_conciliacion_existencia queda vacía. La ruta se
resuelve dentro del test. Rojo esperado: NoReverseMatch ('medicamentos' is not a valid view function
or pattern name) solo en ese test; los 10 escenarios anteriores siguen en verde.

TK-08, escenario 12 (test_el_reporte_coincide_con_las_existencias): después de una entrada, una
baja y una transferencia corregida con los servicios de TK-02, GET /api/v1/reportes/mensual del
mes real termina en las mismas Existencias que dan la pantalla (TK-03) y GET /api/v1/existencias
(TK-05), y v_conciliacion_existencia queda vacía. Las rutas de la API se resuelven dentro del
test. Rojo esperado: NoReverseMatch ('reporte-mensual' is not a valid view function or pattern
name) solo en ese test; los escenarios anteriores siguen en verde.

TK-09, escenario 13 (test_lo_registrado_en_los_formularios_sale_en_el_reporte): operador.demo
registra una entrada, una baja y su corrección desde los formularios (TK-04), y consulta.demo las
ve en la pantalla del reporte del mes real (TK-09): el saldo final es la Existencia, con la leyenda
"Incluye correcciones", y v_conciliacion_existencia queda vacía. Rojo esperado: NoReverseMatch
('reportes' is not a registered namespace) solo en ese test.

TK-11, escenario 14 (test_el_conteo_cerrado_se_imprime_con_lo_que_nadie_conto): operador.demo
cierra el conteo 2 desde su pantalla sin contar Losartán ni Tempra (TK-07 → TK-06) y después
registra una entrada de 2 Ventolin al Hogar desde el formulario de TK-04 (→ TK-02). consulta.demo
abre el detalle: lo no contado (Losartán 20 y Tempra 0) sale en la pantalla y en la hoja con "No
se realizó el conteo", Ventolin no, aunque la pantalla de Existencias ya lo muestra, y
v_conciliacion_existencia queda vacía. Rojo esperado: la lista sin lo no contado (o
AttributeError de no_contado) solo en ese test; los 13 anteriores siguen en verde.
"""

from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Usuario
from apps.inventario import services
from apps.inventario.exceptions import ExistenciaInsuficiente
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql, saldo

pytestmark = pytest.mark.integracion
URL = reverse("inventario:existencias")
HTMX = {"HX-Request": "true"}


@pytest.fixture
def cliente(client, como_app_user):
    """Navegador de consulta.demo. Toda la base se usa como app_user (punto de integración 4)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    """Punto de integración 8: los saldos siempre son la suma de los Movimientos."""
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


def texto(respuesta):
    """El HTML con los espacios reducidos a uno (djLint parte las líneas largas)."""
    return " ".join(respuesta.content.decode().split())


# Las etiquetas que no se cierran (como en apps/conteos/tests/test_views_conteo.py)
VACIAS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "source",
    "track",
    "wbr",
}


class _LoRegistrado(HTMLParser):
    """El texto de cada elemento data-test="registrado", con el data-medicamento de su renglón.

    lineas es [(data-medicamento, texto con los espacios reducidos a uno)], en el orden de la
    página. El renglón es el último elemento data-test="renglon" abierto antes de la línea.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lineas: list[tuple[str | None, str]] = []
        self._medicamento: str | None = None
        self._profundidad = 0
        self._partes: list[str] = []

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if atributos.get("data-test") == "renglon":
            self._medicamento = atributos.get("data-medicamento")
        if self._profundidad:
            if tag not in VACIAS:
                self._profundidad += 1
        elif atributos.get("data-test") == "registrado" and tag not in VACIAS:
            self._profundidad = 1
            self._partes = []

    def handle_endtag(self, tag):
        if self._profundidad:
            self._profundidad -= 1
            if not self._profundidad:
                linea = " ".join("".join(self._partes).split())
                self.lineas.append((self._medicamento, linea))

    def handle_data(self, data):
        if self._profundidad:
            self._partes.append(data)


def lo_registrado(respuesta) -> list[tuple[str | None, str]]:
    analizador = _LoRegistrado()
    analizador.feed(respuesta.content.decode())
    analizador.close()
    return analizador.lineas


def pantalla(cliente, **filtros) -> list[tuple[int, str, Decimal]]:
    """Lo que la pantalla de Existencias (TK-03) muestra con esos filtros."""
    respuesta = cliente.get(URL, filtros, headers=HTMX)
    assert respuesta.status_code == 200
    return [
        (e.entidad_id, e.medicamento.nombre_comercial, e.saldo)
        for e in respuesta.context["existencias"]
    ]


def test_lo_que_registra_el_servicio_aparece_en_la_pantalla(cliente, demo):
    # Scenario: Lo que registra el servicio aparece en la pantalla (integración)
    carmen = demo.carmen.pk
    assert pantalla(cliente, entidad=carmen) == [
        (carmen, "Eutirox", 33),
        (carmen, "Exelon", 3),
        (carmen, "Paracetamol", 14),
    ]

    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=demo.med["Omeprazol"],
        cantidad="0.5",
    )

    assert pantalla(cliente, entidad=carmen) == [
        (carmen, "Eutirox", 63),
        (carmen, "Exelon", 3),
        (carmen, "Omeprazol", Decimal("0.5")),
        (carmen, "Paracetamol", 14),
    ]
    respuesta = cliente.get(URL, {"entidad": carmen}, headers=HTMX)
    assert "0.5 dosis" in texto(respuesta)  # filtro dosis de TK-03


def test_una_baja_rechazada_no_cambia_la_pantalla(cliente, demo):
    # Scenario: Una baja rechazada no cambia la pantalla (integración)
    with pytest.raises(ExistenciaInsuficiente):
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.maria,
            medicamento=demo.med["Atorvastatina"],
            cantidad=5,
            motivo=demo.motivo["CONSUMO"],
        )
    assert pantalla(cliente, q="atorvastatina") == [(demo.maria.pk, "Atorvastatina", 1)]


def test_lo_agotado_solo_aparece_con_incluir_sin_saldo(cliente, demo):
    # Scenario: Lo agotado solo aparece con "Incluir sin saldo" (integración)
    # Control: antes de la baja, la búsqueda sí muestra la Atorvastatina de María
    assert pantalla(cliente, q="atorvastatina") == [(demo.maria.pk, "Atorvastatina", 1)]
    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.maria,
        medicamento=demo.med["Atorvastatina"],
        cantidad=1,
        motivo=demo.motivo["CONSUMO"],
    )
    assert pantalla(cliente, q="atorvastatina") == []
    assert pantalla(cliente, q="atorvastatina", incluir_sin_saldo="on") == [
        (demo.maria.pk, "Atorvastatina", 0),
    ]
    respuesta = cliente.get(URL, {"q": "atorvastatina", "incluir_sin_saldo": "on"}, headers=HTMX)
    assert "Agotado" in texto(respuesta)


def test_una_correccion_se_refleja_en_la_pantalla(cliente, demo):
    # Scenario: Una corrección se refleja en la pantalla (integración)
    entrada = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    # Control: la Entrada se ve antes de corregirla
    assert (demo.carmen.pk, "Eutirox", 63) in pantalla(cliente, entidad=demo.carmen.pk)
    services.corregir(usuario=demo.operador, movimiento=entrada)

    assert (demo.carmen.pk, "Eutirox", 33) in pantalla(cliente, entidad=demo.carmen.pk)
    assert Movimiento.objects.filter(corrige_a=entrada).count() == 1


def test_el_ultimo_movimiento_actualiza_la_fecha_de_la_pantalla(cliente, demo):
    # Scenario: El último movimiento actualiza la fecha de la pantalla (integración)
    antes = cliente.get(URL, {"entidad": demo.carmen.pk}, headers=HTMX).context["existencias"]
    fecha_antes = next(
        e.actualizado_en for e in antes if e.medicamento.nombre_comercial == "Exelon"
    )

    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Exelon"],
        cantidad="7",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    despues = cliente.get(URL, {"entidad": demo.carmen.pk}, headers=HTMX).context["existencias"]
    exelon = next(e for e in despues if e.medicamento.nombre_comercial == "Exelon")
    assert exelon.saldo == 10
    assert exelon.actualizado_en > fecha_antes


# ---------------------------------------------------------------------------------------------
# Integración de TK-04: formulario → services.py (TK-02) → base (TK-01) → Existencias (TK-03)
# → v_conciliacion_existencia (readme, sección 6, prueba de integración, escenarios 6 y 7).
#
# operador.demo registra desde los formularios de TK-04 con el cliente de pruebas; la pantalla
# de Existencias se lee con pantalla(), y todo_cuadra_al_terminar exige la conciliación vacía.
#
# Rojo esperado: NoReverseMatch ('entrada', 'baja' o 'correccion' is not a valid view function
# or pattern name) en los 2 tests nuevos; las rutas se resuelven dentro de los tests, así que
# los de TK-03 siguen en verde.
# ---------------------------------------------------------------------------------------------


def test_lo_que_se_registra_en_los_formularios_aparece_en_la_pantalla(cliente, demo):
    # Scenario: Entrada y corrección desde las pantallas (integración; TK-04, criterio 15)
    cliente.force_login(demo.operador)
    eutirox = demo.med["Eutirox"]
    # Control: antes de la Entrada, la pantalla muestra Eutirox 33 para Carmen
    assert ("Eutirox", Decimal("33")) in [
        (m, s) for _, m, s in pantalla(cliente, entidad=demo.carmen.pk)
    ]
    respuesta = cliente.post(
        reverse("inventario:entrada"),
        {
            "destino": demo.carmen.pk,
            "medicamento": eutirox.pk,
            "cantidad": "30",
            "origen_entrada": "FAMILIAR",
            "entregado_por": "Rosa Torres",
        },
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == f"{reverse('inventario:historial')}?entidad={demo.carmen.pk}"
    assert ("Eutirox", Decimal("63")) in [
        (m, s) for _, m, s in pantalla(cliente, entidad=demo.carmen.pk)
    ]
    entrada = Movimiento.objects.latest("id")
    assert entrada.tipo == Movimiento.Tipo.ENTRADA and entrada.entregado_por == "Rosa Torres"
    # La corrección desde el historial: la confirmación y el POST
    correccion = reverse("inventario:correccion", kwargs={"pk": entrada.pk})
    assert cliente.get(correccion).status_code == 200
    assert cliente.post(correccion).status_code == 302
    assert ("Eutirox", Decimal("33")) in [
        (m, s) for _, m, s in pantalla(cliente, entidad=demo.carmen.pk)
    ]
    assert Movimiento.objects.filter(corrige_a=entrada).count() == 1
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía


def test_una_baja_rechazada_en_el_formulario_no_cambia_nada(cliente, demo):
    # Scenario: Una baja rechazada en el formulario no cambia nada (integración)
    cliente.force_login(demo.operador)
    antes = Movimiento.objects.count()
    respuesta = cliente.post(
        reverse("inventario:baja"),
        {
            "origen": demo.maria.pk,
            "medicamento": demo.med["Atorvastatina"].pk,
            "cantidad": "5",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.context["form"].errors["cantidad"] == [
        "Existencia insuficiente: hay 1 dosis disponible."
    ]
    assert Movimiento.objects.count() == antes
    assert ("Atorvastatina", Decimal("1")) in [
        (m, s) for _, m, s in pantalla(cliente, entidad=demo.maria.pk)
    ]


# ---------------------------------------------------------------------------------------------
# Integración de TK-06: servicio de conteos → base (TK-01) → Existencias (TK-03) → baja de
# TK-02 → v_conciliacion_existencia (readme, sección 6, prueba de integración, escenario 8).
# ---------------------------------------------------------------------------------------------


def test_una_diferencia_del_conteo_se_resuelve_con_una_baja(cliente, demo):
    # Scenario: Del conteo a la baja que resuelve su diferencia (integración, escenario 8)
    # Dentro del test: así, sin apps.conteos.services, solo falla este escenario
    from apps.conteos import services as conteos
    from apps.conteos.models import ConteoFisico, DetalleConteo

    hogar, losartan = demo.hogar.pk, demo.med["Losartán"]
    # Control: antes del conteo, la pantalla muestra 20 Losartán en el Hogar
    assert (hogar, "Losartán", Decimal("20")) in pantalla(cliente, entidad=hogar)
    conteo = ConteoFisico.objects.get(pk=2)
    conteos.capturar_renglon(conteo=conteo, medicamento=losartan, cantidad_fisica=Decimal("18"))
    conteos.cerrar_conteo(conteo=conteo)
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO
    # El conteo no ajusta: la pantalla sigue mostrando 20
    assert (hogar, "Losartán", Decimal("20")) in pantalla(cliente, entidad=hogar)

    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=losartan,
        cantidad=Decimal("2"),
        motivo=demo.motivo["MERMA"],
        nota="Diferencia del conteo #2",
    )
    assert (hogar, "Losartán", Decimal("18")) in pantalla(cliente, entidad=hogar)
    # La evidencia queda: el renglón conserva su foto y su diferencia
    r = DetalleConteo.objects.get(conteo_id=2, medicamento=losartan)
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (
        Decimal("18"),
        Decimal("20"),
        Decimal("-2"),
    )
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)


# ---------------------------------------------------------------------------------------------
# Integración de TK-07: pantallas del conteo → conteos/services.py (TK-06) → formulario de baja
# de TK-04 → services.py (TK-02) → Existencias (TK-03) → v_conciliacion_existencia (readme,
# sección 6, prueba de integración, escenario 9).
# ---------------------------------------------------------------------------------------------


def test_el_conteo_se_resuelve_desde_sus_pantallas(cliente, demo):
    # Scenario: El conteo se resuelve desde sus pantallas (integración, escenario 9)
    # Dentro del test: así, sin las pantallas del conteo, solo falla este escenario
    from apps.conteos.models import ConteoFisico, DetalleConteo

    cliente.force_login(demo.operador)  # el fixture es consulta.demo; aquí se registra
    hogar, losartan = demo.hogar.pk, demo.med["Losartán"]
    # Control: antes del conteo, la pantalla muestra 20 Losartán en el Hogar
    assert (hogar, "Losartán", Decimal("20")) in pantalla(cliente, entidad=hogar)

    # La captura de 18 y el cierre, desde las pantallas del conteo (sin HTMX: PRG)
    captura = cliente.post(
        reverse("conteos:captura", args=[2]), {"medicamento": losartan.pk, "cantidad_fisica": "18"}
    )
    assert captura.status_code == 302
    assert cliente.get(reverse("conteos:cierre", args=[2])).status_code == 200
    assert cliente.post(reverse("conteos:cierre", args=[2])).status_code == 302
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO
    # El conteo no ajusta (ADR-0015): la pantalla sigue en 20
    assert (hogar, "Losartán", Decimal("20")) in pantalla(cliente, entidad=hogar)

    # La baja que ofrece el renglón (formulario de TK-04, ya llenado), con motivo MERMA
    detalle = cliente.get(reverse("conteos:detalle", args=[2]))
    assert detalle.status_code == 200
    fila = next(f for f in detalle.context["filas"] if f.renglon.medicamento == losartan)
    assert fila.url_resolver.startswith("/inventario/bajas/?"), fila.url_resolver
    # La URL del renglón ya trae siguiente: guardar vuelve al conteo (revisión acotada de 587f388)
    assert parse_qs(urlsplit(fila.url_resolver).query)["siguiente"] == ["/conteos/2/"]
    # Control: antes de la baja, ningún renglón tiene lo registrado
    assert lo_registrado(detalle) == [], lo_registrado(detalle)
    assert cliente.get(fila.url_resolver).status_code == 200
    baja = cliente.post(
        fila.url_resolver,
        {
            "origen": hogar,
            "medicamento": losartan.pk,
            "cantidad": "2",
            "motivo_baja": demo.motivo["MERMA"].pk,
            "nota": "Diferencia del conteo #2",
        },
    )
    # Vuelve al conteo, no al historial del Hogar
    assert baja.status_code == 302
    assert baja["Location"] == "/conteos/2/"
    assert (hogar, "Losartán", Decimal("18")) in pantalla(cliente, entidad=hogar)
    assert Movimiento.objects.latest("id").nota == "Diferencia del conteo #2"
    # La evidencia queda: el renglón conserva su foto y su diferencia
    renglon = DetalleConteo.objects.get(conteo_id=2, medicamento=losartan)
    assert (renglon.cantidad_fisica, renglon.cantidad_sistema, renglon.diferencia) == (
        Decimal("18"),
        Decimal("20"),
        Decimal("-2"),
    )
    # El conteo dice lo registrado en el renglón de Losartán, y solo ahí
    vuelta = cliente.get(baja["Location"])
    assert vuelta.status_code == 200
    resumen = "Movimientos registrados: 2 de 2 dosis · completo"
    fila = next(f for f in vuelta.context["filas"] if f.renglon.medicamento == losartan)
    assert fila.resumen == resumen
    assert lo_registrado(vuelta) == [(str(losartan.pk), resumen)], lo_registrado(vuelta)
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)


# ---------------------------------------------------------------------------------------------
# Integración de TK-05: services.py (TK-02) → base (TK-01) → API de Existencias (TK-05) y
# pantalla de Existencias (TK-03) → v_conciliacion_existencia (readme, sección 6, prueba de
# integración, escenario 10).
# ---------------------------------------------------------------------------------------------


def test_la_api_y_la_pantalla_coinciden_despues_de_una_entrada(cliente, demo):
    # Scenario: Después de una entrada (TK-05, criterio 10; escenario 10); Scenario de HU-02: La
    # API devuelve lo mismo que la pantalla
    api = reverse("api:existencias")  # dentro del test: en el rojo solo falla este escenario
    carmen = demo.carmen.pk
    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )

    respuesta = cliente.get(api, {"entidad_id": carmen})
    assert respuesta.status_code == 200
    en_api = [
        (r["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo"])))
        for r in respuesta.json()["resultados"]
    ]
    esperado = [(carmen, "Eutirox", 63), (carmen, "Exelon", 3), (carmen, "Paracetamol", 14)]
    assert en_api == esperado
    assert pantalla(cliente, entidad=carmen) == esperado
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)


def test_el_catalogo_y_las_existencias_encuentran_lo_mismo(cliente, demo):
    # TK-10, escenario 11: las 3 consultas usan la misma búsqueda por texto
    catalogo = reverse("api:medicamentos")  # dentro del test: en el rojo solo falla este escenario
    existencias = reverse("api:existencias")

    def por_api(url):
        respuesta = cliente.get(url, {"q": "LOSARTÁN"})
        assert respuesta.status_code == 200
        return respuesta.json()["resultados"]

    def en_pantalla():
        return {nombre for _, nombre, _ in pantalla(cliente, q="LOSARTÁN")}

    del_catalogo = {m["nombre_comercial"] for m in por_api(catalogo)}
    assert del_catalogo == {"Cozaar", "Hyzaar", "Losartán"}
    assert en_pantalla() == {"Cozaar", "Losartán"}  # Hyzaar no tiene Existencias

    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Hyzaar"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )

    assert {m["nombre_comercial"] for m in por_api(catalogo)} == del_catalogo
    assert {e["medicamento"]["nombre_comercial"] for e in por_api(existencias)} == del_catalogo
    assert en_pantalla() == del_catalogo
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)


# ---------------------------------------------------------------------------------------------
# Integración de TK-08: services.py (TK-02) → base (TK-01) → reporte mensual (TK-08), API de
# Existencias (TK-05) y pantalla (TK-03) → v_conciliacion_existencia (readme, sección 6, prueba de
# integración, escenario 12).
# ---------------------------------------------------------------------------------------------


def test_el_reporte_coincide_con_las_existencias(cliente, demo):
    # HU-04: el saldo final del mes en curso es la Existencia de HU-02
    api, reporte = reverse("api:existencias"), reverse("api:reporte-mensual")
    eutirox, omeprazol = demo.med["Eutirox"], demo.med["Omeprazol"]
    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=eutirox,
        cantidad=Decimal("30"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=eutirox,
        cantidad=Decimal("1.5"),
        motivo=demo.motivo["ROTURA"],
    )
    transferencia = services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=omeprazol,
        cantidad=Decimal("9"),
    )
    correccion = services.corregir(usuario=demo.operador, movimiento=transferencia)

    dia = timezone.localdate(correccion.fecha_hora, timezone.get_default_timezone())
    respuesta = cliente.get(reporte, {"anio": dia.year, "mes": dia.month})
    assert respuesta.status_code == 200
    finales = [
        (e["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo_final"])))
        for e in respuesta.json()["entidades"]
        for r in e["medicamentos"]
    ]
    # La transferencia corregida deja a Carmen en 0 Omeprazol: el reporte lo muestra, porque tuvo
    # Movimientos en el mes; Existencias, no
    assert (demo.carmen.pk, "Omeprazol", Decimal("0")) in finales
    assert (demo.carmen.pk, "Eutirox", Decimal("61.5")) in finales
    con_saldo = [renglon for renglon in finales if renglon[2] > 0]
    en_api = [
        (r["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo"])))
        for r in cliente.get(api).json()["resultados"]
    ]
    assert con_saldo == en_api == pantalla(cliente)  # también en el mismo orden
    assert len(con_saldo) == 12  # control
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)


def test_lo_registrado_en_los_formularios_sale_en_el_reporte(cliente, como_app_user):
    # Escenario 13: formularios (TK-04) → services.py (TK-02) → base → pantalla del reporte (TK-09)
    demo = como_app_user
    eutirox = demo.med["Eutirox"]
    hoy = timezone.localdate()
    cliente.force_login(demo.operador)
    entrada = cliente.post(
        reverse("inventario:entrada"),
        {
            "destino": demo.carmen.pk,
            "medicamento": eutirox.pk,
            "cantidad": "7.5",
            "origen_entrada": "FAMILIAR",
            "entregado_por": "Rosa Torres",
        },
    )
    baja = cliente.post(
        reverse("inventario:baja"),
        {
            "origen": demo.carmen.pk,
            "medicamento": eutirox.pk,
            "cantidad": "2",
            "motivo_baja": demo.motivo["ROTURA"].pk,
        },
    )
    assert (entrada.status_code, baja.status_code) == (302, 302)
    registrada = Movimiento.objects.filter(tipo="BAJA").latest("pk")
    correccion = cliente.post(reverse("inventario:correccion", args=[registrada.pk]), {"nota": ""})
    assert correccion.status_code == 302

    # consulta.demo, que no puede registrar, sí ve el reporte del mes real
    cliente.force_login(Usuario.objects.get(username="consulta.demo"))
    respuesta = cliente.get(
        reverse("reportes:mensual"),
        {"anio": hoy.year, "mes": hoy.month, "entidad": demo.carmen.pk},
    )
    assert respuesta.status_code == 200
    (de_carmen,) = respuesta.context["reporte"].entidades
    renglon = next(r for r in de_carmen.medicamentos if r.medicamento == eutirox)
    # 33 + 7.5 + 2 (la corrección es una entrada) − 2 = 40.5
    assert (renglon.saldo_inicial, renglon.entradas) == (Decimal("33"), Decimal("9.5"))
    assert renglon.bajas_por_motivo == {"ROTURA": Decimal("2")}
    html = texto(respuesta)
    assert "Rotura: 2" in html
    assert "Incluye correcciones" in html
    assert "Saldo a la fecha" in html
    # Y el saldo final es la Existencia, la misma que muestra su pantalla
    assert renglon.saldo_final == saldo(demo.carmen, eutirox) == Decimal("40.5")
    assert (demo.carmen.pk, "Eutirox", Decimal("40.5")) in pantalla(cliente, entidad=demo.carmen.pk)


def test_el_conteo_cerrado_se_imprime_con_lo_que_nadie_conto(cliente, demo):
    # Scenario: Del cierre a la hoja impresa (integración, escenario 14)
    from apps.conteos.models import ConteoFisico

    cliente.force_login(demo.operador)  # el fixture es consulta.demo; aquí se cierra y se registra
    hogar, ventolin = demo.hogar.pk, demo.med["Ventolin"]
    # El cierre, desde la pantalla, sin contar Losartán ni Tempra
    assert cliente.post(reverse("conteos:cierre", args=[2])).status_code == 302
    cerrado_en = ConteoFisico.objects.get(pk=2).cerrado_en
    assert cerrado_en is not None
    # Después del cierre, una entrada de 2 Ventolin al Hogar, desde el formulario de TK-04
    respuesta = cliente.post(
        reverse("inventario:entrada"),
        {
            "destino": hogar,
            "medicamento": ventolin.pk,
            "cantidad": "2",
            "origen_entrada": "HOGAR",
            "entregado_por": "Compra del hogar",
            "nota": "",
        },
    )
    assert respuesta.status_code == 302
    llegada = Movimiento.objects.filter(medicamento=ventolin).latest("id")
    assert llegada.fecha_hora > cerrado_en  # control: de verdad llegó después del cierre
    assert (hogar, "Ventolin", Decimal("2")) in pantalla(cliente, entidad=hogar)
    # consulta.demo abre el conteo cerrado: la pantalla y la hoja dicen lo que nadie contó
    cliente.force_login(Usuario.objects.get(username="consulta.demo"))
    detalle = cliente.get(reverse("conteos:detalle", args=[2]))
    assert detalle.status_code == 200
    filas = [
        (f.renglon.medicamento.nombre_comercial, f.renglon.cantidad_sistema, f.renglon.no_contado)
        for f in detalle.context["filas"]
    ]
    assert filas == [
        ("Aspirina Protect", Decimal("58"), False),
        ("Losartán", Decimal("20"), True),
        ("Omeprazol", Decimal("59"), False),
        ("Paracetamol", Decimal("80"), False),
        ("Tempra", Decimal("0"), True),
    ]
    contenido = detalle.content.decode()
    assert contenido.count("No se realizó el conteo") == 4  # 2 en la pantalla y 2 en la hoja
    assert "Ventolin" not in contenido
    assert "data-imprimir" in contenido
