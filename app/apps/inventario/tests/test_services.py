"""Reglas de HU-01 en el servicio de Movimientos, sobre el dataset mock (TK-02).

Capa de servicio y base de datos, contra PostgreSQL real y como app_user (como_app_user), igual
que la aplicación. Un test por Scenario de openspec/changes/tk-02-servicio-movimientos/specs/
inventario/spec.md, salvo los de concurrencia y atomicidad, que viven en test_concurrencia.py.

Saldos iniciales del mock que usan estos tests: Carmen (103) tiene Eutirox 33, Paracetamol 14 y
Exelon 3; el Hogar, Paracetamol 80 y Omeprazol 59; María (101), Atorvastatina 1 y Metformina 62,
sin fila de Omeprazol. Ventolin no tiene Existencias. El Movimiento 22 es la entrada errónea de
600 Metformina a María, y el 23, su baja CORRECCION.

La preparación de los datos (egresar a Carmen, dar de baja un Medicamento o un motivo) va con
ejecutar_sql(..., rol="app_owner"), porque es preparación y no la aplicación (design, decisión
8). Después se vuelven a leer las instancias para no usar las que el fixture demo dejó en caché.

Rojo esperado: apps.inventario.services y apps.inventario.exceptions no existen, así que falla la
importación del módulo y ninguno de estos tests llega a correr.
"""

import logging
from decimal import Decimal

import pytest

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario import services
from apps.inventario.exceptions import (
    CantidadInvalida,
    DatoInvalido,
    EntidadInactiva,
    ErrorInventario,
    ExistenciaInsuficiente,
    MedicamentoInactivo,
    MismaEntidad,
    MotivoReservado,
    MovimientoEsCorreccion,
    MovimientoYaCorregido,
)
from apps.inventario.models import Existencia, MotivoBaja, Movimiento
from pruebas import ejecutar_sql, saldo

pytestmark = pytest.mark.usefixtures("como_app_user")

MOVIMIENTOS_DEL_MOCK = 28


@pytest.fixture(autouse=True)
def conciliacion_al_terminar(datos_demo):
    """Después de cada test, todos los saldos cuadran con sus Movimientos (criterio 12).

    Se lee como app_owner para no depender de los permisos de lectura de app_user sobre la
    vista: lo que se comprueba es el dato, no el privilegio.
    """
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


# ---------------------------------------------------------------------------------------------
# Preparación de los datos (como app_owner)
# ---------------------------------------------------------------------------------------------


def egresar_a_carmen() -> Entidad:
    """Carmen egresa; devuelve su Entidad leída de nuevo, sin el Residente en caché."""
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 103",
        rol="app_owner",
    )
    # Control: la preparación sí egresó a Carmen
    assert ejecutar_sql("SELECT estado FROM residente WHERE entidad_id = 103") == [("EGRESADO",)]
    return Entidad.objects.get(pk=103)


def dar_de_baja_del_catalogo(nombre_comercial: str) -> Medicamento:
    """El Medicamento queda inactivo; tg_medicamento_baja exige que no tenga saldo."""
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = %s",
        [nombre_comercial],
        rol="app_owner",
    )
    medicamento = Medicamento.objects.get(nombre_comercial=nombre_comercial)
    assert medicamento.activo is False
    return medicamento


def desactivar_motivo(clave: str) -> MotivoBaja:
    ejecutar_sql("UPDATE motivo_baja SET activo = false WHERE clave = %s", [clave], rol="app_owner")
    motivo = MotivoBaja.objects.get(clave=clave)
    assert motivo.activo is False
    return motivo


def correcciones_de(movimiento) -> int:
    return Movimiento.objects.filter(corrige_a_id=movimiento.pk).count()


# ---------------------------------------------------------------------------------------------
# Excepciones
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("excepcion", "codigo"),
    [
        (DatoInvalido, "VALIDACION"),
        (CantidadInvalida, "VALIDACION"),
        (ExistenciaInsuficiente, "EXISTENCIA_INSUFICIENTE"),
        (MismaEntidad, "MISMA_ENTIDAD"),
        (EntidadInactiva, "ENTIDAD_INACTIVA"),
        (MedicamentoInactivo, "MEDICAMENTO_INACTIVO"),
        (MotivoReservado, "MOTIVO_RESERVADO"),
        (MovimientoYaCorregido, "MOVIMIENTO_YA_CORREGIDO"),
        (MovimientoEsCorreccion, "MOVIMIENTO_ES_CORRECCION"),
    ],
    ids=lambda valor: valor.__name__ if isinstance(valor, type) else valor,
)
def test_cada_excepcion_lleva_su_codigo(excepcion, codigo):
    # Scenario: Cada excepción lleva el código del contrato (TK-02, descripción técnica 1)
    assert excepcion.code == codigo
    assert issubclass(excepcion, ErrorInventario)
    assert issubclass(ErrorInventario, Exception)


def test_cantidad_invalida_es_un_dato_invalido():
    # Scenario: Cada excepción lleva el código del contrato (TK-02, descripción técnica 1):
    # CantidadInvalida hereda de DatoInvalido (su campo "cantidad" se comprueba en
    # test_cantidades_invalidas, con la excepción que lanza el servicio)
    assert issubclass(CantidadInvalida, DatoInvalido)
    # Control: la herencia no es al revés ni es la misma clase
    assert CantidadInvalida is not DatoInvalido
    assert not issubclass(DatoInvalido, CantidadInvalida)


# ---------------------------------------------------------------------------------------------
# Entrada
# ---------------------------------------------------------------------------------------------


def test_entrada_suma_al_destino_y_guarda_quien_entrego(demo):
    # Scenario: Entrada entregada por un familiar (HU-01; TK-02, criterio 1)
    mov = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="  Rosa Torres ",
    )
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("63")
    assert mov.tipo == Movimiento.Tipo.ENTRADA
    assert mov.usuario == demo.operador
    assert mov.fecha_hora is not None
    assert mov.entregado_por == "Rosa Torres"  # sin espacios sobrantes
    # Lo guardado en la base, no solo el objeto devuelto
    guardado = Movimiento.objects.get(pk=mov.pk)
    assert guardado.tipo == Movimiento.Tipo.ENTRADA
    assert guardado.usuario_id == demo.operador.pk
    assert guardado.fecha_hora is not None
    assert guardado.medicamento_id == demo.med["Eutirox"].pk
    assert guardado.cantidad == Decimal("30")
    assert guardado.entidad_destino_id == demo.carmen.pk
    assert guardado.entidad_origen_id is None
    assert guardado.origen_entrada == "FAMILIAR"
    assert guardado.entregado_por == "Rosa Torres"
    # nota="" se guarda como NULL (design, decisión 1)
    assert guardado.nota is None
    assert guardado.corrige_a_id is None
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1


def test_entrada_sin_quien_entrego_se_rechaza(demo):
    # Scenario: Entrada sin quien entregó (TK-02, descripción técnica 1)
    with pytest.raises(DatoInvalido) as error:
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=demo.med["Eutirox"],
            cantidad="30",
            origen_entrada="FAMILIAR",
            entregado_por="   ",
        )
    assert error.value.campo == "entregado_por"
    assert error.value.code == "VALIDACION"
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("33")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_entrada_con_origen_no_permitido_se_rechaza(demo):
    # Scenario: Entrada con un origen no permitido (TK-02, descripción técnica 1)
    with pytest.raises(DatoInvalido) as error:
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=demo.med["Eutirox"],
            cantidad="30",
            origen_entrada="DONACION",
            entregado_por="Rosa Torres",
        )
    assert error.value.campo == "origen_entrada"
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("33")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_entrada_para_residente_egresado(demo):
    # Scenario: Entrada para un residente egresado (HU-01, reglas de negocio)
    carmen = egresar_a_carmen()
    with pytest.raises(EntidadInactiva):
        services.registrar_entrada(
            usuario=demo.operador,
            destino=carmen,
            medicamento=demo.med["Eutirox"],
            cantidad="30",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
    assert saldo(carmen, demo.med["Eutirox"]) == Decimal("33")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_entrada_de_medicamento_dado_de_baja(demo):
    # Scenario: Entrada de un medicamento dado de baja (HU-01, reglas de negocio)
    # Control: Ventolin no tiene Existencias, por eso tg_medicamento_baja deja darlo de baja
    assert not Existencia.objects.filter(medicamento=demo.med["Ventolin"]).exists()
    ventolin = dar_de_baja_del_catalogo("Ventolin")
    with pytest.raises(MedicamentoInactivo):
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=ventolin,
            cantidad="2",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    # Sin escribir nada: tampoco queda una fila de saldo vacía
    assert not Existencia.objects.filter(medicamento=ventolin).exists()


# ---------------------------------------------------------------------------------------------
# Transferencia
# ---------------------------------------------------------------------------------------------


def test_transferencia_mueve_el_saldo_en_un_solo_movimiento(demo):
    # Scenario: Transferencia del Hogar a un residente (HU-01; TK-02, criterio 2)
    paracetamol = demo.med["Paracetamol"]
    mov = services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=paracetamol,
        cantidad=10,
        nota="Para la pauta en caso necesario",
    )
    assert saldo(demo.hogar, paracetamol) == Decimal("70")
    assert saldo(demo.carmen, paracetamol) == Decimal("24")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
    guardado = Movimiento.objects.get(pk=mov.pk)
    assert guardado.tipo == Movimiento.Tipo.TRANSFERENCIA
    assert guardado.entidad_origen_id == demo.hogar.pk
    assert guardado.entidad_destino_id == demo.carmen.pk
    assert guardado.cantidad == Decimal("10")
    assert guardado.usuario_id == demo.operador.pk
    assert guardado.nota == "Para la pauta en caso necesario"


def test_transferencia_crea_la_fila_de_saldo_si_no_existia(demo):
    # Scenario: Transferencia a una entidad sin fila de saldo (TK-02, criterio 3)
    omeprazol = demo.med["Omeprazol"]
    assert not Existencia.objects.filter(entidad=demo.maria, medicamento=omeprazol).exists()
    services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.maria,
        medicamento=omeprazol,
        cantidad=5,
    )
    assert saldo(demo.maria, omeprazol) == Decimal("5")
    assert saldo(demo.hogar, omeprazol) == Decimal("54")


def test_transferencia_a_la_misma_entidad(demo):
    # Scenario: Transferencia a la misma entidad (HU-01; TK-02, criterio 6)
    with pytest.raises(MismaEntidad, match="distintos") as error:
        services.transferir(
            usuario=demo.operador,
            origen=demo.hogar,
            destino=demo.hogar,
            medicamento=demo.med["Paracetamol"],
            cantidad=1,
        )
    assert str(error.value) == "El origen y el destino deben ser distintos."
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("80")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_transferencia_a_residente_egresado(demo):
    # Scenario: Transferencia a un residente egresado (HU-01, reglas de negocio)
    carmen = egresar_a_carmen()
    with pytest.raises(EntidadInactiva):
        services.transferir(
            usuario=demo.operador,
            origen=demo.hogar,
            destino=carmen,
            medicamento=demo.med["Paracetamol"],
            cantidad=1,
        )
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("80")
    assert saldo(carmen, demo.med["Paracetamol"]) == Decimal("14")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_transferencia_de_residente_egresado_cede_sus_sobrantes(demo):
    # Scenario: Un residente egresado cede sus sobrantes (HU-01, reglas de negocio)
    carmen = egresar_a_carmen()
    services.transferir(
        usuario=demo.operador,
        origen=carmen,
        destino=demo.hogar,
        medicamento=demo.med["Paracetamol"],
        cantidad=14,
    )
    assert saldo(carmen, demo.med["Paracetamol"]) == Decimal("0")
    assert saldo(demo.hogar, demo.med["Paracetamol"]) == Decimal("94")


# ---------------------------------------------------------------------------------------------
# Baja
# ---------------------------------------------------------------------------------------------


def test_baja_mayor_que_la_existencia_no_cambia_nada(demo):
    # Scenario: Baja mayor que la existencia (HU-01; TK-02, criterio 4)
    with pytest.raises(ExistenciaInsuficiente, match="hay 1 dosis disponible") as error:
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.maria,
            medicamento=demo.med["Atorvastatina"],
            cantidad=5,
            motivo=demo.motivo["CONSUMO"],
        )
    # Singular, sin ceros de numeric(10,2): "1", no "1.00"
    assert str(error.value) == "Existencia insuficiente: hay 1 dosis disponible."
    assert error.value.disponible == Decimal("1")
    assert error.value.solicitado == Decimal("5")
    assert error.value.code == "EXISTENCIA_INSUFICIENTE"
    assert saldo(demo.maria, demo.med["Atorvastatina"]) == Decimal("1")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_baja_mayor_que_la_existencia_mensaje_en_plural(demo):
    # Scenario: El mensaje de existencia insuficiente en plural (TK-02, descripción técnica 1)
    with pytest.raises(ExistenciaInsuficiente) as error:
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=demo.med["Omeprazol"],
            cantidad=100,
            motivo=demo.motivo["MERMA"],
        )
    assert str(error.value) == "Existencia insuficiente: hay 59 dosis disponibles."
    assert error.value.disponible == Decimal("59")
    assert error.value.solicitado == Decimal("100")
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("59")


def test_baja_con_motivo_correccion_esta_reservada(demo):
    # Scenario: Baja con el motivo reservado (TK-02, criterio 5)
    with pytest.raises(MotivoReservado):
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=demo.med["Omeprazol"],
            cantidad=1,
            motivo=demo.motivo["CORRECCION"],
        )
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("59")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_baja_con_motivo_inactivo(demo):
    # Scenario: Baja con un motivo inactivo (TK-02, descripción técnica 1)
    merma = desactivar_motivo("MERMA")
    with pytest.raises(DatoInvalido) as error:
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=demo.med["Omeprazol"],
            cantidad=1,
            motivo=merma,
        )
    assert error.value.campo == "motivo_baja"
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("59")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_baja_sin_motivo(demo):
    # Scenario: Baja sin motivo (HU-01)
    with pytest.raises(DatoInvalido) as error:
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=demo.med["Omeprazol"],
            cantidad=1,
            motivo=None,
        )
    assert error.value.campo == "motivo_baja"
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("59")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_baja_de_residente_egresado_da_de_baja_sus_sobrantes(demo):
    # Scenario: Un residente egresado da de baja sus sobrantes (HU-01, reglas de negocio)
    carmen = egresar_a_carmen()
    mov = services.dar_de_baja(
        usuario=demo.operador,
        origen=carmen,
        medicamento=demo.med["Exelon"],
        cantidad=3,
        motivo=demo.motivo["EGRESO"],
    )
    assert saldo(carmen, demo.med["Exelon"]) == Decimal("0")
    guardado = Movimiento.objects.get(pk=mov.pk)
    assert guardado.tipo == Movimiento.Tipo.BAJA
    assert guardado.entidad_origen_id == carmen.pk
    assert guardado.entidad_destino_id is None
    assert guardado.motivo_baja.clave == "EGRESO"


# ---------------------------------------------------------------------------------------------
# Cantidades
# ---------------------------------------------------------------------------------------------


def test_media_tableta_es_valida(demo):
    # Scenario: Media tableta (TK-02, criterio 8)
    mov = services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=demo.med["Omeprazol"],
        cantidad="0.5",
        motivo=demo.motivo["CONSUMO"],
    )
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("58.5")
    assert Movimiento.objects.get(pk=mov.pk).cantidad == Decimal("0.5")


# "NaN" e "Infinity" se agregan a los 5 del Scenario: el design (decisión 3) rechaza lo que no
# sea finito
@pytest.mark.parametrize("cantidad", ["0", "-1", "0.555", "abc", "100000000", "NaN", "Infinity"])
def test_cantidades_invalidas(demo, cantidad):
    # Scenario: Cantidades no válidas (TK-02, criterio 8)
    with pytest.raises(CantidadInvalida) as error:
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=demo.med["Omeprazol"],
            cantidad=cantidad,
            motivo=demo.motivo["MERMA"],
        )
    assert error.value.campo == "cantidad"
    assert error.value.code == "VALIDACION"
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("59")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


# ---------------------------------------------------------------------------------------------
# Corrección
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def entrada_erronea(demo):
    """La entrada de 600 Metformina de María (Movimiento 22), que el mock ya corrigió."""
    mov = Movimiento.objects.get(pk=22)
    # Control: es la entrada errónea y su corrección es el Movimiento 23
    assert mov.tipo == Movimiento.Tipo.ENTRADA
    assert mov.cantidad == Decimal("600")
    assert list(Movimiento.objects.filter(corrige_a_id=22).values_list("pk", flat=True)) == [23]
    return mov


def test_corregir_una_entrada_erronea_genera_una_baja_correccion(demo):
    # Scenario: Corrección de una captura errónea (HU-01; TK-02, criterio 7)
    metformina = demo.med["Metformina"]
    mov = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.maria,
        medicamento=metformina,
        cantidad="600",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Hernández López",
    )
    assert saldo(demo.maria, metformina) == Decimal("662")
    correccion = services.corregir(usuario=demo.operador, movimiento=mov)
    assert saldo(demo.maria, metformina) == Decimal("62")
    guardada = Movimiento.objects.get(pk=correccion.pk)
    assert guardada.tipo == Movimiento.Tipo.BAJA
    assert guardada.motivo_baja.clave == "CORRECCION"
    assert guardada.cantidad == Decimal("600")
    assert guardada.corrige_a_id == mov.pk
    assert guardada.entidad_origen_id == demo.maria.pk
    assert guardada.usuario_id == demo.operador.pk
    # La nota por defecto, como la del Movimiento 23 del mock (design, decisión 1)
    assert guardada.nota == f"Corrige el movimiento {mov.pk}"


def test_no_se_corrige_dos_veces(demo, entrada_erronea):
    # Scenario: No se corrige dos veces (TK-02, criterio 7)
    with pytest.raises(MovimientoYaCorregido):
        services.corregir(usuario=demo.operador, movimiento=entrada_erronea)
    assert correcciones_de(entrada_erronea) == 1
    assert saldo(demo.maria, demo.med["Metformina"]) == Decimal("62")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_una_correccion_no_se_corrige(demo, entrada_erronea):
    # Scenario: Una corrección no se corrige (TK-02, criterio 7)
    correccion = Movimiento.objects.get(pk=23)
    assert correccion.corrige_a_id == entrada_erronea.pk
    with pytest.raises(MovimientoEsCorreccion):
        services.corregir(usuario=demo.operador, movimiento=correccion)
    assert correcciones_de(correccion) == 0
    assert saldo(demo.maria, demo.med["Metformina"]) == Decimal("62")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def _entrada_de_eutirox_a_carmen(demo):
    original = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="5",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    esperado = {
        "tipo": Movimiento.Tipo.BAJA,
        "entidad_origen_id": demo.carmen.pk,
        "entidad_destino_id": None,
        "motivo": "CORRECCION",
        "origen_entrada": None,
        "entregado_por": None,
    }
    return original, esperado, [(demo.carmen, demo.med["Eutirox"], Decimal("33"))]


def _baja_de_omeprazol_del_hogar(demo):
    original = services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=demo.med["Omeprazol"],
        cantidad="2",
        motivo=demo.motivo["MERMA"],
    )
    esperado = {
        "tipo": Movimiento.Tipo.ENTRADA,
        "entidad_origen_id": None,
        "entidad_destino_id": demo.hogar.pk,
        "motivo": None,
        "origen_entrada": None,
        "entregado_por": None,
    }
    return original, esperado, [(demo.hogar, demo.med["Omeprazol"], Decimal("59"))]


def _transferencia_de_paracetamol(demo):
    original = services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=demo.med["Paracetamol"],
        cantidad="4",
    )
    esperado = {
        "tipo": Movimiento.Tipo.TRANSFERENCIA,
        "entidad_origen_id": demo.carmen.pk,
        "entidad_destino_id": demo.hogar.pk,
        "motivo": None,
        "origen_entrada": None,
        "entregado_por": None,
    }
    saldos = [
        (demo.hogar, demo.med["Paracetamol"], Decimal("80")),
        (demo.carmen, demo.med["Paracetamol"], Decimal("14")),
    ]
    return original, esperado, saldos


@pytest.mark.parametrize(
    "registrar_original",
    [_entrada_de_eutirox_a_carmen, _baja_de_omeprazol_del_hogar, _transferencia_de_paracetamol],
    ids=["entrada", "baja", "transferencia"],
)
def test_la_correccion_es_el_inverso_exacto(demo, registrar_original):
    # Scenario: La corrección es el inverso exacto (revisión de TK-01, hallazgo 9)
    original, esperado, saldos_iniciales = registrar_original(demo)
    correccion = services.corregir(usuario=demo.operador, movimiento=original)
    guardada = Movimiento.objects.get(pk=correccion.pk)
    assert guardada.corrige_a_id == original.pk
    assert guardada.medicamento_id == original.medicamento_id
    assert guardada.cantidad == original.cantidad
    assert guardada.usuario_id == demo.operador.pk
    obtenido = {
        "tipo": guardada.tipo,
        "entidad_origen_id": guardada.entidad_origen_id,
        "entidad_destino_id": guardada.entidad_destino_id,
        "motivo": guardada.motivo_baja.clave if guardada.motivo_baja_id else None,
        "origen_entrada": guardada.origen_entrada,
        "entregado_por": guardada.entregado_por,
    }
    assert obtenido == esperado
    assert correcciones_de(original) == 1
    # Cada saldo vuelve al del mock
    for entidad, medicamento, esperado_saldo in saldos_iniciales:
        assert saldo(entidad, medicamento) == esperado_saldo


def test_corregir_una_transferencia_la_invierte(demo):
    # Scenario: Corregir una transferencia la invierte (TK-02, descripción técnica 4)
    paracetamol = demo.med["Paracetamol"]
    mov = services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=paracetamol,
        cantidad=10,
    )
    assert saldo(demo.hogar, paracetamol) == Decimal("70")
    correccion = services.corregir(
        usuario=demo.operador, movimiento=mov, nota="Se transfirió a la residente equivocada"
    )
    assert saldo(demo.hogar, paracetamol) == Decimal("80")
    assert saldo(demo.carmen, paracetamol) == Decimal("14")
    # Una nota explícita sustituye a la de por defecto
    assert Movimiento.objects.get(pk=correccion.pk).nota == (
        "Se transfirió a la residente equivocada"
    )


def test_corregir_una_baja_devuelve_las_dosis(demo):
    # Scenario: Corregir una baja devuelve las dosis (TK-02, descripción técnica 4)
    omeprazol = demo.med["Omeprazol"]
    mov = services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=omeprazol,
        cantidad=2,
        motivo=demo.motivo["MERMA"],
    )
    assert saldo(demo.hogar, omeprazol) == Decimal("57")
    correccion = services.corregir(usuario=demo.operador, movimiento=mov)
    guardada = Movimiento.objects.get(pk=correccion.pk)
    assert guardada.tipo == Movimiento.Tipo.ENTRADA
    assert guardada.cantidad == Decimal("2")
    assert guardada.entidad_destino_id == demo.hogar.pk
    assert saldo(demo.hogar, omeprazol) == Decimal("59")


def test_no_se_corrige_una_entrada_ya_consumida(demo):
    # Scenario: No se corrige una entrada ya consumida (TK-02, descripción técnica 4)
    atorvastatina = demo.med["Atorvastatina"]
    mov = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.maria,
        medicamento=atorvastatina,
        cantidad="10",
        origen_entrada="HOGAR",
        entregado_por="Dirección",
    )
    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.maria,
        medicamento=atorvastatina,
        cantidad=11,
        motivo=demo.motivo["CONSUMO"],
    )
    assert saldo(demo.maria, atorvastatina) == Decimal("0")
    with pytest.raises(ExistenciaInsuficiente):
        services.corregir(usuario=demo.operador, movimiento=mov)
    assert saldo(demo.maria, atorvastatina) == Decimal("0")
    assert correcciones_de(mov) == 0


def test_las_correcciones_quedan_exentas_de_destino_y_medicamento_activos(demo):
    # Scenario: Las correcciones quedan exentas de destino y medicamento activos (HU-01,
    # reglas de negocio)
    baja = services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=demo.med["Exelon"],
        cantidad=3,
        motivo=demo.motivo["CONSUMO"],
    )
    # Sin saldo, tg_medicamento_baja ya deja dar de baja a Exelon del catálogo
    exelon = dar_de_baja_del_catalogo("Exelon")
    carmen = egresar_a_carmen()
    baja = Movimiento.objects.get(pk=baja.pk)  # sin el Medicamento ni la Entidad en caché
    correccion = services.corregir(usuario=demo.operador, movimiento=baja)
    guardada = Movimiento.objects.get(pk=correccion.pk)
    assert guardada.tipo == Movimiento.Tipo.ENTRADA
    assert guardada.medicamento_id == exelon.pk
    assert guardada.cantidad == Decimal("3")
    assert guardada.entidad_destino_id == carmen.pk
    assert guardada.corrige_a_id == baja.pk
    assert saldo(carmen, exelon) == Decimal("3")


# ---------------------------------------------------------------------------------------------
# Registro de eventos
# ---------------------------------------------------------------------------------------------


class _Registros(logging.Handler):
    """Guarda los registros del logger del servicio, aunque no se propaguen a la raíz."""

    def __init__(self):
        super().__init__(level=logging.INFO)
        self.registros: list[logging.LogRecord] = []

    def emit(self, record):
        self.registros.append(record)


def test_el_evento_lleva_solo_identificadores(demo, caplog):
    # Scenario: El evento lleva solo identificadores (TK-02, descripción técnica 6)
    caplog.set_level(logging.INFO, logger="apps.inventario.services")
    logger = logging.getLogger("apps.inventario.services")
    manejador = _Registros()
    logger.addHandler(manejador)
    try:
        mov = services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=demo.med["Eutirox"],
            cantidad="30",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
    finally:
        logger.removeHandler(manejador)
    eventos = [r for r in manejador.registros if r.getMessage() == "movimiento_registrado"]
    assert len(eventos) == 1, [r.getMessage() for r in manejador.registros]
    (evento,) = eventos
    assert evento.levelno == logging.INFO
    assert evento.movimiento_id == mov.pk
    assert evento.tipo == "ENTRADA"
    assert evento.usuario_id == demo.operador.pk
    # Ni el mensaje ni los atributos del registro llevan nombres (LFPDPPP)
    texto = evento.getMessage() + " " + " ".join(repr(v) for v in vars(evento).values())
    assert "Carmen" not in texto
    assert "Torres" not in texto
