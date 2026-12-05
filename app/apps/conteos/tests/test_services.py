"""Reglas de HU-03 en el servicio de conteos físicos, sobre el dataset mock (TK-06).

Capa de servicio y base de datos, contra PostgreSQL real y como app_user (como_app_user), igual
que la aplicación. Un test por Scenario de los requisitos "Iniciar un conteo", "Un solo conteo en
proceso por Entidad", "Capturar un renglón con la foto del saldo", "Cerrar un conteo", "El conteo
no ajusta Existencias" y "Eventos del conteo solo con identificadores" del delta
openspec/changes/tk-06-servicio-conteos/specs/conteos/spec.md. Las carreras con hilos viven en
test_concurrencia.py, y las lecturas, en test_selectors.py.

Datos del mock (sección 3.4): el conteo 1 es de María (101) y está CERRADO (Metformina 2/2 y
Atorvastatina 0/1); el conteo 2 es del Hogar, EN_PROCESO, del 1 al 15 de octubre de 2026, con
Paracetamol 80/80, Omeprazol 58/59 y Aspirina Protect 58/58, y le faltan Losartán (20
registradas) y Tempra (agotado, 0). Carmen (103) tiene Eutirox 33, Exelon 3 y Paracetamol 14, y
ningún conteo. José Luis (102) tiene Cozaar 32, Donepezilo 2 y Losartán 10. Ventolin y Hyzaar no
tienen Existencias.

La preparación de los datos (egresar a José Luis, dar de baja a Hyzaar, cerrar el conteo 2 "por
otro usuario") va con ejecutar_sql(..., rol="app_owner"): es preparación, no la aplicación
(design de TK-02, decisión 8).

Rojo esperado: apps.conteos.services y apps.conteos.exceptions no existen, así que falla la
importación del módulo (ModuleNotFoundError) y ningún test llega a correr. Con exceptions.py y
sin services.py, sigue fallando la importación (paso 5.1 de tasks.md).

Tests que, una vez importable el módulo, prueban lo que ya garantiza el esquema de TK-01 (no
dependen de la lógica del servicio): test_resolver_una_diferencia_no_cambia_el_renglon (la foto
del renglón no se sincroniza con el saldo). Se dejan porque son un Scenario de la spec.

Ajustes de la revisión de TK-06 (410c1cb):
- test_cerrar_el_conteo (menor 1; design, decisión 2): captura las consultas del cierre con
  CaptureQueriesContext y exige un solo UPDATE de conteo_fisico, con
  "cerrado_en" = STATEMENT_TIMESTAMP(), porque ningún valor distingue datetime.now(UTC) de
  Now(). Nace en verde (regresión): el servicio ya usa Now(). Se valida cambiando
  temporalmente Now() por timezone.now() en cerrar_conteo: el test debe fallar en la aserción
  de STATEMENT_TIMESTAMP().
"""

import logging
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext

from apps.conteos import services
from apps.conteos.exceptions import (
    CantidadInvalida,
    ConteoCerrado,
    ConteoEnProceso,
    ConteoSinRenglones,
    DatoInvalido,
    ErrorConteo,
)
from apps.conteos.models import ConteoFisico, DetalleConteo
from apps.entidades.models import Entidad
from apps.inventario import services as inventario
from apps.inventario.models import Existencia, Movimiento
from pruebas import ejecutar_sql, saldo

pytestmark = pytest.mark.usefixtures("como_app_user")

OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}
CONTEO_2_CERRADO = "El conteo #2 está cerrado y ya no se puede modificar."


def foto_del_inventario() -> tuple[list, int]:
    """Los saldos, su fecha y el número de Movimientos: el conteo no cambia ninguno (ADR-0015)."""
    saldos = list(Existencia.objects.order_by("pk").values_list("pk", "saldo", "actualizado_en"))
    return saldos, Movimiento.objects.count()


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    """Después de cada test, todos los saldos cuadran con sus Movimientos (punto 8).

    Se lee como app_owner, como en TK-02: es una comprobación, no la aplicación.
    """
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


@pytest.fixture
def conteo_2(demo):
    conteo = ConteoFisico.objects.get(pk=2)
    # Control: el conteo 2 del mock es del Hogar y sigue EN_PROCESO
    assert (conteo.entidad_id, conteo.estado) == (demo.hogar.pk, ConteoFisico.Estado.EN_PROCESO)
    return conteo


def renglon(conteo, medicamento) -> DetalleConteo:
    return DetalleConteo.objects.get(conteo=conteo, medicamento=medicamento)


def conteos_de(entidad) -> int:
    return ConteoFisico.objects.filter(entidad=entidad).count()


# ---------------------------------------------------------------------------------------------
# Excepciones
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("excepcion", "codigo"),
    [
        (ErrorConteo, "ERROR_CONTEO"),
        (DatoInvalido, "VALIDACION"),
        (CantidadInvalida, "VALIDACION"),
        (ConteoEnProceso, "CONTEO_EN_PROCESO"),
        (ConteoCerrado, "CONTEO_CERRADO"),
        (ConteoSinRenglones, "CONTEO_SIN_RENGLONES"),
    ],
    ids=lambda valor: valor.__name__ if isinstance(valor, type) else valor,
)
def test_cada_excepcion_lleva_su_codigo(excepcion, codigo):
    # Requirement: excepciones del servicio de conteos (readme, ficha de TK-06, descripción
    # técnica 1): todas bajo ErrorConteo, con su code de la sección 4.4
    assert excepcion.code == codigo
    assert issubclass(excepcion, ErrorConteo)
    assert issubclass(ErrorConteo, Exception)


def test_cantidad_invalida_es_un_dato_invalido_de_cantidad_fisica():
    # Requirement: excepciones del servicio de conteos: CantidadInvalida hereda de DatoInvalido,
    # con campo "cantidad_fisica" y su mensaje por defecto
    assert issubclass(CantidadInvalida, DatoInvalido)
    assert not issubclass(DatoInvalido, CantidadInvalida)
    error = CantidadInvalida()
    assert error.campo == "cantidad_fisica"
    assert str(error) == "La cantidad debe ser 0 o mayor."


# ---------------------------------------------------------------------------------------------
# Iniciar
# ---------------------------------------------------------------------------------------------


def test_iniciar_un_conteo(demo):
    # Scenario: Iniciar un conteo (HU-03; TK-06, criterio 1)
    # Control: Carmen no tiene conteos en el mock
    assert conteos_de(demo.carmen) == 0
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    assert isinstance(conteo, ConteoFisico)
    # Lo guardado en la base, no solo el objeto devuelto
    guardado = ConteoFisico.objects.get(pk=conteo.pk)
    assert guardado.entidad_id == demo.carmen.pk
    assert guardado.estado == ConteoFisico.Estado.EN_PROCESO
    assert (guardado.periodo_inicio, guardado.periodo_fin) == (
        date(2026, 10, 1),
        date(2026, 10, 31),
    )
    assert guardado.usuario_id == demo.operador.pk
    assert guardado.cerrado_en is None
    # Los pendientes no se guardan: sin renglones
    assert not DetalleConteo.objects.filter(conteo_id=conteo.pk).exists()
    assert conteos_de(demo.carmen) == 1


def test_un_segundo_conteo_de_la_misma_entidad(demo):
    # Scenario: Un segundo conteo de la misma Entidad (HU-03; TK-06, criterio 2)
    antes = ConteoFisico.objects.count()
    with pytest.raises(ConteoEnProceso) as error:
        services.iniciar_conteo(usuario=demo.operador, entidad=demo.hogar, **OCTUBRE)
    assert str(error.value) == (
        "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro."
    )
    assert error.value.conteo_id == 2
    assert error.value.code == "CONTEO_EN_PROCESO"
    assert ConteoFisico.objects.count() == antes


def test_el_mensaje_de_conteo_en_proceso(demo):
    # Scenario: El mensaje lleva el nombre del Residente (TK-06, criterio 2)
    abierto = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    with pytest.raises(ConteoEnProceso) as error:
        services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    assert str(error.value) == (
        f"Ya hay un conteo en proceso de Carmen Torres Vega (conteo #{abierto.pk}). "
        "Ciérralo antes de iniciar otro."
    )
    assert error.value.conteo_id == abierto.pk
    assert conteos_de(demo.carmen) == 1
    # Si el abierto ya no se encuentra, el mensaje sale sin el número
    assert str(ConteoEnProceso(conteo_id=None, entidad=demo.hogar)) == (
        "Ya hay un conteo en proceso del Hogar. Ciérralo antes de iniciar otro."
    )


def test_se_puede_iniciar_otro_conteo_tras_cerrar_el_anterior(demo, conteo_2):
    # Scenario: Se puede iniciar otro tras cerrar el anterior (HU-03, reglas; TK-06, criterio 3)
    # María solo tiene el conteo 1, CERRADO: un conteo cerrado no impide iniciar otro
    assert list(ConteoFisico.objects.filter(entidad=demo.maria).values_list("pk", "estado")) == [
        (1, "CERRADO")
    ]
    nuevo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.maria, **OCTUBRE)
    assert ConteoFisico.objects.get(pk=nuevo.pk).estado == ConteoFisico.Estado.EN_PROCESO
    # El Hogar, después de cerrar el conteo 2, también
    for nombre, contadas in (("Losartán", Decimal("20")), ("Tempra", Decimal("0"))):
        services.capturar_renglon(
            conteo=conteo_2, medicamento=demo.med[nombre], cantidad_fisica=contadas
        )
    services.cerrar_conteo(conteo=conteo_2)
    otro = services.iniciar_conteo(usuario=demo.operador, entidad=demo.hogar, **OCTUBRE)
    assert otro.pk != 2
    assert ConteoFisico.objects.get(pk=otro.pk).estado == ConteoFisico.Estado.EN_PROCESO
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO


def test_periodo_invalido(demo):
    # Scenario: Período inválido (HU-03; TK-06, criterio 4)
    with pytest.raises(DatoInvalido) as error:
        services.iniciar_conteo(
            usuario=demo.operador,
            entidad=demo.carmen,
            periodo_inicio=date(2026, 10, 31),
            periodo_fin=date(2026, 10, 1),
        )
    assert error.value.campo == "periodo_fin"
    assert error.value.code == "VALIDACION"
    assert str(error.value) == "La fecha de fin no puede ser anterior a la de inicio."
    assert conteos_de(demo.carmen) == 0


def test_un_periodo_de_un_dia_es_valido(demo):
    # Scenario: Un período de un solo día (TK-06, criterio 4)
    dia = date(2026, 10, 15)
    conteo = services.iniciar_conteo(
        usuario=demo.operador, entidad=demo.carmen, periodo_inicio=dia, periodo_fin=dia
    )
    guardado = ConteoFisico.objects.get(pk=conteo.pk)
    assert (guardado.periodo_inicio, guardado.periodo_fin) == (dia, dia)


INICIO_SIN_FECHA = "Indica la fecha de inicio del período."
FIN_SIN_FECHA = "Indica la fecha de fin del período."
CON_HORA = datetime(2026, 10, 1, 8, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("fechas", "campo", "mensaje"),
    [
        ({"periodo_inicio": None}, "periodo_inicio", INICIO_SIN_FECHA),
        ({"periodo_inicio": "2026-10-01"}, "periodo_inicio", INICIO_SIN_FECHA),
        # datetime hereda de date: el servicio tiene que rechazarlo a propósito
        ({"periodo_inicio": CON_HORA}, "periodo_inicio", INICIO_SIN_FECHA),
        ({"periodo_fin": None}, "periodo_fin", FIN_SIN_FECHA),
        ({"periodo_fin": "2026-10-31"}, "periodo_fin", FIN_SIN_FECHA),
        ({"periodo_fin": datetime(2026, 10, 31, 8, 0, tzinfo=UTC)}, "periodo_fin", FIN_SIN_FECHA),
    ],
    ids=[
        "inicio-vacio",
        "inicio-texto",
        "inicio-con-hora",
        "fin-vacio",
        "fin-texto",
        "fin-con-hora",
    ],
)
def test_fechas_que_no_son_de_calendario(demo, fechas, campo, mensaje):
    # Scenario: Fechas que no son de calendario (TK-06, pruebas)
    with pytest.raises(DatoInvalido) as error:
        services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **(OCTUBRE | fechas))
    assert error.value.campo == campo
    assert str(error.value) == mensaje
    assert conteos_de(demo.carmen) == 0


def test_contar_a_un_residente_egresado(demo):
    # Scenario: Contar a un residente egresado (HU-03; TK-06, criterio 5)
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 102",
        rol="app_owner",
    )
    jose = Entidad.objects.select_related("residente").get(pk=102)
    # Control: de verdad egresó y conserva sus 32 dosis de Cozaar
    assert not jose.activa
    assert saldo(jose, demo.med["Cozaar"]) == Decimal("32")
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=jose, **OCTUBRE)
    assert ConteoFisico.objects.get(pk=conteo.pk).estado == ConteoFisico.Estado.EN_PROCESO
    # Los pendientes (Cozaar, Donepezilo y Losartán) los prueba test_selectors.py


def test_la_nota_se_recorta(demo):
    # Scenario: La nota se recorta (TK-06, pruebas)
    recortada = services.iniciar_conteo(
        usuario=demo.operador, entidad=demo.carmen, nota="  Corte quincenal  ", **OCTUBRE
    )
    en_blanco = services.iniciar_conteo(
        usuario=demo.operador, entidad=demo.maria, nota="   ", **OCTUBRE
    )
    # Sin nota (el valor por defecto, ""): también NULL
    sin_nota = services.iniciar_conteo(usuario=demo.operador, entidad=demo.jose, **OCTUBRE)
    # Lo guardado en la base, no solo el objeto devuelto
    assert ConteoFisico.objects.get(pk=recortada.pk).nota == "Corte quincenal"
    assert ConteoFisico.objects.get(pk=en_blanco.pk).nota is None
    assert ConteoFisico.objects.get(pk=sin_nota.pk).nota is None


# ---------------------------------------------------------------------------------------------
# La última barrera: uq_conteo_en_proceso (design, decisión 3)
# ---------------------------------------------------------------------------------------------


def test_el_indice_unico_se_traduce_a_conteo_en_proceso(demo, monkeypatch):
    # Scenario: El rechazo de la base llega como CONTEO_EN_PROCESO (TK-06, criterio 2)
    # La validación previa no ve el conteo 2 (simula otro usuario que lo inició entre la
    # validación y el alta): el INSERT llega a la base y choca con uq_conteo_en_proceso. Las
    # llamadas siguientes usan el helper real, por si el servicio lo usa para el número del
    # conteo abierto. Es la prueba determinista de la última barrera.
    original = services._conteo_en_proceso
    llamadas = []

    def no_lo_ve_la_primera_vez(*args, **kwargs):
        llamadas.append(args or kwargs)
        if len(llamadas) == 1:
            return None
        return original(*args, **kwargs)

    monkeypatch.setattr(services, "_conteo_en_proceso", no_lo_ve_la_primera_vez)
    with pytest.raises(ConteoEnProceso) as error:
        services.iniciar_conteo(usuario=demo.operador, entidad=demo.hogar, **OCTUBRE)
    # Control: la validación previa pasó por el helper sustituido
    assert llamadas, "iniciar_conteo no llamó a _conteo_en_proceso"
    assert error.value.conteo_id == 2
    assert str(error.value) == (
        "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro."
    )
    # El alta se revirtió con el savepoint del servicio, y la transacción del test sigue
    # utilizable
    assert list(ConteoFisico.objects.filter(entidad=demo.hogar).values_list("pk", flat=True)) == [2]


def test_otro_integrity_error_no_se_traduce(demo, monkeypatch):
    # Scenario: El rechazo de la base llega como CONTEO_EN_PROCESO (TK-06, criterio 2): un error
    # de otra restricción no se disfraza de CONTEO_EN_PROCESO
    # El guardado del conteo se sustituye por un INSERT real que viola ck_conteo_periodo: el
    # IntegrityError es el de la base, con su constraint_name, pero no el de
    # uq_conteo_en_proceso. Se sustituye save(), que usan tanto objects.create como .save().
    llamadas = []

    def guardar_con_otra_restriccion(self, *args, **kwargs):
        llamadas.append(self.entidad_id)
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO conteo_fisico (entidad_id, periodo_inicio, periodo_fin, estado, "
                "usuario_id, creado_en) "
                "VALUES (%s, '2026-10-31', '2026-10-01', 'EN_PROCESO', %s, now())",
                [self.entidad_id, self.usuario_id],
            )

    monkeypatch.setattr(ConteoFisico, "save", guardar_con_otra_restriccion)
    with pytest.raises(IntegrityError, match="ck_conteo_periodo") as error:
        services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    assert not isinstance(error.value, ConteoEnProceso)
    # Control: el error vino del alta sustituida, no de una validación previa
    assert llamadas == [demo.carmen.pk]
    monkeypatch.undo()
    assert conteos_de(demo.carmen) == 0


# ---------------------------------------------------------------------------------------------
# Capturar y recapturar
# ---------------------------------------------------------------------------------------------


def test_capturar_un_renglon_que_cuadra(demo, conteo_2):
    # Scenario: Capturar un renglón que cuadra (HU-03; TK-06, criterio 7)
    losartan = demo.med["Losartán"]
    # Control: Losartán está pendiente en el conteo 2 y el Hogar tiene 20 registradas
    assert not DetalleConteo.objects.filter(conteo=conteo_2, medicamento=losartan).exists()
    assert saldo(demo.hogar, losartan) == Decimal("20")
    r = services.capturar_renglon(conteo=conteo_2, medicamento=losartan, cantidad_fisica="20")
    assert isinstance(r, DetalleConteo)
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (20, 20, 0)
    guardado = renglon(conteo_2, losartan)
    assert (guardado.cantidad_fisica, guardado.cantidad_sistema, guardado.diferencia) == (
        Decimal("20"),
        Decimal("20"),
        Decimal("0"),
    )


def test_capturar_un_faltante(demo, conteo_2):
    # Scenario: Capturar un faltante (readme, sección 2.6; TK-06, criterio 7): 18 contadas
    # contra 20 registradas = −2
    losartan = demo.med["Losartán"]
    r = services.capturar_renglon(conteo=conteo_2, medicamento=losartan, cantidad_fisica="18")
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (
        Decimal("18"),
        Decimal("20"),
        Decimal("-2"),
    )
    assert renglon(conteo_2, losartan).diferencia == Decimal("-2")
    # El conteo no ajusta: el Hogar sigue con 20
    assert saldo(demo.hogar, losartan) == Decimal("20")


def test_recapturar_un_renglon(demo, conteo_2):
    # Scenario: Recapturar un renglón (HU-03; TK-06, criterio 8)
    omeprazol = demo.med["Omeprazol"]
    # Control: 58 contadas contra 59 registradas
    assert renglon(conteo_2, omeprazol).diferencia == Decimal("-1")
    r = services.capturar_renglon(
        conteo=conteo_2, medicamento=omeprazol, cantidad_fisica=Decimal("59")
    )
    # La diferencia devuelta está al día (la base la recalcula en el UPDATE)
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (59, 59, 0)
    guardado = renglon(conteo_2, omeprazol)
    assert (guardado.cantidad_fisica, guardado.cantidad_sistema, guardado.diferencia) == (
        59,
        59,
        0,
    )
    assert DetalleConteo.objects.filter(conteo=conteo_2, medicamento=omeprazol).count() == 1
    # Los demás renglones del conteo 2 no cambian
    assert DetalleConteo.objects.filter(conteo=conteo_2).count() == 3


def test_recapturar_vuelve_a_tomar_la_foto(demo, conteo_2):
    # Scenario: La recaptura vuelve a tomar la foto (HU-03; TK-06, criterio 8)
    # Entre la captura y la recaptura se registra una baja: la foto nueva es 58, no 59
    omeprazol = demo.med["Omeprazol"]
    inventario.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=omeprazol,
        cantidad=Decimal("1"),
        motivo=demo.motivo["MERMA"],
    )
    assert saldo(demo.hogar, omeprazol) == Decimal("58")
    # Control: antes de recapturar, el renglón conserva la foto vieja
    assert renglon(conteo_2, omeprazol).cantidad_sistema == Decimal("59")
    r = services.capturar_renglon(
        conteo=conteo_2, medicamento=omeprazol, cantidad_fisica=Decimal("58")
    )
    assert (r.cantidad_sistema, r.diferencia) == (Decimal("58"), Decimal("0"))
    assert renglon(conteo_2, omeprazol).cantidad_sistema == Decimal("58")


def test_agregar_un_medicamento_que_no_esta_registrado(demo):
    # Scenario: Agregar un medicamento que no está registrado (HU-03; TK-06, criterio 9)
    ventolin = demo.med["Ventolin"]
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    r = services.capturar_renglon(conteo=conteo, medicamento=ventolin, cantidad_fisica=2)
    # Sobrante: 0 registradas y +2
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (2, 0, 2)
    assert renglon(conteo, ventolin).diferencia == Decimal("2")
    # El conteo no ajusta: Carmen sigue sin fila de saldo de Ventolin
    assert not Existencia.objects.filter(entidad=demo.carmen, medicamento=ventolin).exists()


def test_no_se_agrega_un_medicamento_dado_de_baja(demo):
    # Scenario: No se agrega un medicamento dado de baja (TK-06, descripción técnica 1)
    hyzaar = demo.med["Hyzaar"]
    # Control: Hyzaar no tiene Existencias, así que tg_medicamento_baja deja darlo de baja
    assert not Existencia.objects.filter(medicamento=hyzaar).exists()
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Hyzaar'", rol="app_owner"
    )
    # Control: la instancia del fixture demo no se enteró de la baja; el servicio lee la base
    assert hyzaar.activo is True
    with pytest.raises(DatoInvalido) as error:
        services.capturar_renglon(conteo=conteo, medicamento=hyzaar, cantidad_fisica=1)
    assert error.value.campo == "medicamento"
    assert str(error.value) == "El medicamento está dado de baja del catálogo."
    assert not DetalleConteo.objects.filter(conteo=conteo).exists()


@pytest.mark.parametrize(
    ("cantidad", "mensaje"),
    [
        ("-1", "La cantidad debe ser 0 o mayor."),
        ("0.555", "La cantidad debe tener máximo 2 decimales."),
        ("abc", "La cantidad debe ser un número."),
        ("NaN", "La cantidad debe ser un número."),
        # 1.5 y True van como objetos de Python: son los únicos float y bool de estos tests, a
        # propósito (nunca float para cantidades)
        (1.5, "La cantidad debe ser un número."),
        (True, "La cantidad debe ser un número."),
        ("100000000", "La cantidad no puede pasar de 99999999.99 dosis."),
    ],
    ids=["-1", "0.555", "abc", "NaN", "float-1.5", "bool-True", "100000000"],
)
def test_cantidades_invalidas(demo, conteo_2, cantidad, mensaje):
    # Scenario: Cantidad contada inválida (HU-03; TK-06, criterio 10)
    losartan = demo.med["Losartán"]
    with pytest.raises(CantidadInvalida) as error:
        services.capturar_renglon(conteo=conteo_2, medicamento=losartan, cantidad_fisica=cantidad)
    assert error.value.campo == "cantidad_fisica"
    assert error.value.code == "VALIDACION"
    assert str(error.value) == mensaje
    assert not DetalleConteo.objects.filter(conteo=conteo_2, medicamento=losartan).exists()


@pytest.mark.parametrize(
    ("cantidad", "esperada"),
    [
        ("0.5", Decimal("0.5")),
        ("0", Decimal("0")),
        (0, Decimal("0")),
        (Decimal("12.25"), Decimal("12.25")),
    ],
    ids=["texto-0.5", "texto-0", "entero-0", "decimal-12.25"],
)
def test_cantidades_validas(demo, conteo_2, cantidad, esperada):
    # Scenario: Cantidades válidas (HU-03; TK-06, criterio 10)
    losartan = demo.med["Losartán"]
    r = services.capturar_renglon(conteo=conteo_2, medicamento=losartan, cantidad_fisica=cantidad)
    assert r.cantidad_fisica == esperada
    guardado = renglon(conteo_2, losartan)
    assert guardado.cantidad_fisica == esperada
    assert guardado.diferencia == esperada - Decimal("20")


# ---------------------------------------------------------------------------------------------
# Cerrar
# ---------------------------------------------------------------------------------------------


def _hora_de_python_falsa():
    """La hora de Python durante el cierre: si el servicio la usara, cerrado_en sería del 2000."""
    return datetime(2000, 1, 1, tzinfo=UTC)


def test_cerrar_el_conteo(demo, conteo_2, monkeypatch):
    # Scenario: Cerrar el conteo (HU-03; TK-06, criterio 11)
    antes = foto_del_inventario()
    ((inicio,),) = ejecutar_sql("SELECT now()")  # inicio de la transacción del test
    for nombre, contadas in (("Losartán", Decimal("20")), ("Tempra", Decimal("0"))):
        services.capturar_renglon(
            conteo=conteo_2, medicamento=demo.med[nombre], cantidad_fisica=contadas
        )
    # La instancia que leyó la pantalla antes del cierre
    vieja = ConteoFisico.objects.get(pk=2)
    # La hora de cierre la pone la base (Now(); design, decisión 5): durante el cierre, la hora
    # de Python es la del año 2000, así que cerrado_en >= inicio solo se cumple con la de la base
    with monkeypatch.context() as parche:
        parche.setattr("django.utils.timezone.now", _hora_de_python_falsa)
        with CaptureQueriesContext(connection) as capturadas:
            cerrado = services.cerrar_conteo(conteo=conteo_2)
    # El parche solo atrapa timezone.now(), no datetime.now(UTC): la hora de Python y la de
    # PostgreSQL salen del mismo reloj, así que ningún valor de cerrado_en distingue una hora
    # calculada en Python de Now(). El SQL sí (menor 1 de la revisión de TK-06): Django 5.2
    # escribe Now() en PostgreSQL como STATEMENT_TIMESTAMP(), y un valor de Python llegaría
    # como una fecha literal
    actualizaciones = [
        sql
        for sql in (consulta["sql"] or "" for consulta in capturadas.captured_queries)
        if 'UPDATE "conteo_fisico"' in sql
    ]
    assert len(actualizaciones) == 1, [c["sql"] for c in capturadas.captured_queries]
    assert '"cerrado_en" = STATEMENT_TIMESTAMP()' in actualizaciones[0], actualizaciones[0]
    assert isinstance(cerrado, ConteoFisico)
    assert cerrado.estado == ConteoFisico.Estado.CERRADO
    # cerrado_en ya leído de la base (no una expresión Now() sin evaluar), durante el test
    assert isinstance(cerrado.cerrado_en, datetime)
    assert cerrado.cerrado_en >= inicio
    guardado = ConteoFisico.objects.get(pk=2)
    assert guardado.estado == ConteoFisico.Estado.CERRADO
    assert guardado.cerrado_en == cerrado.cerrado_en
    # No exige que las diferencias estén resueltas: el Omeprazol −1 se cierra así
    assert renglon(guardado, demo.med["Omeprazol"]).diferencia == Decimal("-1")
    # Las Existencias del Hogar no cambian
    assert foto_del_inventario() == antes
    # Capturar o volver a cerrar responde CONTEO_CERRADO, también con la instancia vieja
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO  # control: no se enteró del cierre
    for conteo in (conteo_2, vieja):
        with pytest.raises(ConteoCerrado) as error:
            services.capturar_renglon(
                conteo=conteo, medicamento=demo.med["Losartán"], cantidad_fisica=Decimal("19")
            )
        assert str(error.value) == CONTEO_2_CERRADO
        assert error.value.code == "CONTEO_CERRADO"
        with pytest.raises(ConteoCerrado) as error:
            services.cerrar_conteo(conteo=conteo)
        assert str(error.value) == CONTEO_2_CERRADO
    # El renglón de Losartán sigue con la captura de antes del cierre
    assert renglon(guardado, demo.med["Losartán"]).cantidad_fisica == Decimal("20")
    assert ConteoFisico.objects.get(pk=2).cerrado_en == cerrado.cerrado_en


def test_cerrar_sin_renglones(demo):
    # Scenario: Cerrar sin renglones (HU-03; TK-06, criterio 12)
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    with pytest.raises(ConteoSinRenglones) as error:
        services.cerrar_conteo(conteo=conteo)
    assert str(error.value) == "Captura al menos un medicamento antes de cerrar el conteo."
    assert error.value.code == "CONTEO_SIN_RENGLONES"
    guardado = ConteoFisico.objects.get(pk=conteo.pk)
    assert guardado.estado == ConteoFisico.Estado.EN_PROCESO
    assert guardado.cerrado_en is None


def test_un_conteo_cerrado_no_se_captura(demo):
    # Scenario: Un conteo cerrado no se captura (HU-03; TK-06, criterio 13)
    # El conteo 1 de María: el servicio responde antes que el trigger (sin 500)
    conteo_1 = ConteoFisico.objects.get(pk=1)
    assert conteo_1.estado == ConteoFisico.Estado.CERRADO  # control
    antes = list(DetalleConteo.objects.filter(conteo_id=1).values_list("medicamento_id", "pk"))
    with pytest.raises(ConteoCerrado) as error:
        services.capturar_renglon(
            conteo=conteo_1, medicamento=demo.med["Metformina"], cantidad_fisica=Decimal("2")
        )
    assert str(error.value) == "El conteo #1 está cerrado y ya no se puede modificar."
    assert list(DetalleConteo.objects.filter(conteo_id=1).values_list("medicamento_id", "pk")) == (
        antes
    )


def test_capturar_con_una_instancia_vieja(demo):
    # Scenario: Capturar con una instancia vieja (TK-06, criterio 11)
    vieja = ConteoFisico.objects.get(pk=2)  # la pantalla lo leyó EN_PROCESO
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    # Otro usuario lo cierra después (preparación como app_owner)
    ejecutar_sql(
        "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = now() WHERE id = 2",
        rol="app_owner",
    )
    # Control: la instancia vieja no se enteró del cierre
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    with pytest.raises(ConteoCerrado) as error:
        services.capturar_renglon(
            conteo=vieja, medicamento=demo.med["Losartán"], cantidad_fisica=Decimal("18")
        )
    assert str(error.value) == CONTEO_2_CERRADO
    assert not DetalleConteo.objects.filter(conteo_id=2, medicamento=demo.med["Losartán"]).exists()


# ---------------------------------------------------------------------------------------------
# El conteo no ajusta Existencias (ADR-0015)
# ---------------------------------------------------------------------------------------------


def test_el_conteo_no_escribe_en_el_inventario(demo, monkeypatch):
    # Scenario: El conteo no escribe en el inventario (TK-06, criterio 18)
    llamadas = []

    def no_debe_llamarse(*args, **kwargs):
        llamadas.append((args, kwargs))
        raise AssertionError("el conteo llamó al servicio de Movimientos")

    for nombre in ("registrar_entrada", "transferir", "dar_de_baja", "corregir"):
        # Control: la función existe en el servicio de TK-02 (raising=True por defecto)
        monkeypatch.setattr(inventario, nombre, no_debe_llamarse)
    antes = foto_del_inventario()
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    # Un faltante, un renglón que cuadra y un sobrante sin fila de saldo
    for nombre, contadas in (
        ("Eutirox", Decimal("30")),
        ("Exelon", Decimal("3")),
        ("Ventolin", Decimal("2")),
    ):
        services.capturar_renglon(
            conteo=conteo, medicamento=demo.med[nombre], cantidad_fisica=contadas
        )
    services.cerrar_conteo(conteo=conteo)
    # Control: el flujo terminó, con sus 3 renglones y 2 diferencias
    guardado = ConteoFisico.objects.get(pk=conteo.pk)
    assert guardado.estado == ConteoFisico.Estado.CERRADO
    assert sorted(
        DetalleConteo.objects.filter(conteo=guardado).values_list("diferencia", flat=True)
    ) == [Decimal("-3"), Decimal("0"), Decimal("2")]
    assert llamadas == []
    # Los saldos, su fecha de actualización y el número de Movimientos no cambian
    assert foto_del_inventario() == antes
    assert not Existencia.objects.filter(
        entidad=demo.carmen, medicamento=demo.med["Ventolin"]
    ).exists()
    # todo_cuadra_al_terminar exige v_conciliacion_existencia vacía


def test_resolver_una_diferencia_no_cambia_el_renglon(demo, conteo_2):
    # Scenario: Resolver una diferencia (HU-03; TK-06, criterio 15)
    # Ver el docstring del módulo: prueba lo que garantiza el esquema de TK-01
    omeprazol = demo.med["Omeprazol"]
    # Control: el conteo 2 tiene Omeprazol −1 y el Hogar, 59 registradas
    assert renglon(conteo_2, omeprazol).diferencia == Decimal("-1")
    assert saldo(demo.hogar, omeprazol) == Decimal("59")
    inventario.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=omeprazol,
        cantidad=Decimal("1"),
        motivo=demo.motivo["MERMA"],
        nota="Diferencia del conteo #2",
    )
    assert saldo(demo.hogar, omeprazol) == Decimal("58")
    # El renglón conserva su foto como evidencia
    r = renglon(conteo_2, omeprazol)
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (
        Decimal("58"),
        Decimal("59"),
        Decimal("-1"),
    )
    # todo_cuadra_al_terminar exige v_conciliacion_existencia vacía


# ---------------------------------------------------------------------------------------------
# La búsqueda del conteo abierto usa uq_conteo_en_proceso (design, decisión 4)
# ---------------------------------------------------------------------------------------------


@pytest.mark.lento
def test_buscar_el_conteo_abierto_usa_uq_conteo_en_proceso(demo):
    # Scenario: La búsqueda del conteo abierto usa uq_conteo_en_proceso (TK-06, pendiente de la
    # guía)
    # Prueba que el índice sirve para la consulta real del servicio, no que el planificador lo
    # elija con estas pocas filas: con enable_seqscan apagado, como los EXPLAIN de TK-03 y
    # TK-04. CaptureQueriesContext guarda cada sentencia ya compuesta, con sus valores, así que
    # se explica tal cual.
    with CaptureQueriesContext(connection) as capturadas:
        with pytest.raises(ConteoEnProceso):
            services.iniciar_conteo(usuario=demo.operador, entidad=demo.hogar, **OCTUBRE)
    busquedas = [
        sql
        for sql in (consulta["sql"] or "" for consulta in capturadas.captured_queries)
        if sql.lstrip().upper().startswith("SELECT")
        and "conteo_fisico" in sql
        and "EN_PROCESO" in sql
    ]
    assert busquedas, [consulta["sql"] for consulta in capturadas.captured_queries]
    # ANALYZE exige ser el dueño de la tabla: como app_owner
    ejecutar_sql("ANALYZE conteo_fisico", rol="app_owner")
    ejecutar_sql("SET LOCAL enable_seqscan = off")
    plan = "\n".join(fila[0] for fila in ejecutar_sql("EXPLAIN " + busquedas[0]))
    assert "uq_conteo_en_proceso" in plan, (busquedas[0], plan)


# ---------------------------------------------------------------------------------------------
# Registro de eventos
# ---------------------------------------------------------------------------------------------


LOGGER_DEL_SERVICIO = "apps.conteos.services"
EVENTOS = ("conteo_iniciado", "renglon_capturado", "conteo_cerrado")


def eventos_registrados(caplog) -> list[logging.LogRecord]:
    """Los eventos del conteo del logger del servicio que capturó caplog."""
    return [
        registro
        for registro in caplog.records
        if registro.name == LOGGER_DEL_SERVICIO and registro.getMessage() in EVENTOS
    ]


class _Revertir(Exception):
    """Revierte a propósito la transacción del bloque que la lanza."""


def test_los_eventos_llevan_solo_identificadores(demo, caplog, django_capture_on_commit_callbacks):
    # Scenario: Los eventos llevan solo identificadores (TK-06, descripción técnica 2)
    # Los eventos salen con transaction.on_commit y la transacción del test nunca se confirma:
    # django_capture_on_commit_callbacks los ejecuta al salir del bloque, como el commit. Sin
    # caplog.set_level: caplog cuelga de la raíz, y el logger "apps" (INFO) propaga (TK-02).
    eutirox = demo.med["Eutirox"]
    with django_capture_on_commit_callbacks(execute=True):
        conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
        services.capturar_renglon(conteo=conteo, medicamento=eutirox, cantidad_fisica=33)
        services.cerrar_conteo(conteo=conteo)
    eventos = eventos_registrados(caplog)
    assert [r.getMessage() for r in eventos] == list(EVENTOS), [
        (r.name, r.getMessage()) for r in caplog.records
    ]
    iniciado, capturado, cerrado = eventos
    assert all(r.levelno == logging.INFO for r in eventos)
    assert (iniciado.conteo_id, iniciado.entidad_id, iniciado.usuario_id) == (
        conteo.pk,
        demo.carmen.pk,
        demo.operador.pk,
    )
    assert (capturado.conteo_id, capturado.medicamento_id) == (conteo.pk, eutirox.pk)
    assert cerrado.conteo_id == conteo.pk
    # Ni el mensaje ni los atributos de ningún registro llevan nombres (LFPDPPP)
    for registro in caplog.records:
        texto = registro.getMessage() + " " + " ".join(repr(v) for v in vars(registro).values())
        assert "Carmen" not in texto, registro
        assert "Torres" not in texto, registro


def test_un_inicio_revertido_no_deja_evento(demo, caplog, django_capture_on_commit_callbacks):
    # Scenario: Los eventos llevan solo identificadores (TK-06, descripción técnica 2): un
    # inicio revertido no deja evento
    with django_capture_on_commit_callbacks(execute=True):
        with pytest.raises(_Revertir), transaction.atomic():
            revertido = services.iniciar_conteo(
                usuario=demo.operador, entidad=demo.carmen, **OCTUBRE
            )
            raise _Revertir
        # Control: un inicio que sí se confirma deja su evento
        confirmado = services.iniciar_conteo(usuario=demo.operador, entidad=demo.jose, **OCTUBRE)
    iniciados = [r for r in eventos_registrados(caplog) if r.getMessage() == "conteo_iniciado"]
    assert [r.conteo_id for r in iniciados] == [confirmado.pk]
    # Control: el revertido sí llegó a crearse antes de que su savepoint se revirtiera
    assert revertido.pk is not None
    assert not ConteoFisico.objects.filter(pk=revertido.pk).exists()
