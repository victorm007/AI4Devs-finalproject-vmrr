"""Reglas de HU-01 en el servicio de Movimientos, sobre el dataset mock (TK-02).

Capa de servicio y base de datos, contra PostgreSQL real y como app_user (como_app_user), igual
que la aplicación. Un test por Scenario de los requisitos de inventario (openspec/specs/
inventario/spec.md, y para la última ronda, su delta en openspec/changes/
tk-02-ajustes-revision-2/specs/inventario/spec.md), salvo los de concurrencia y atomicidad, que
viven en test_concurrencia.py.

Saldos iniciales del mock que usan estos tests: Carmen (103) tiene Eutirox 33, Paracetamol 14 y
Exelon 3; el Hogar (1), Paracetamol 80 y Omeprazol 59, sin fila de Exelon; María (101),
Atorvastatina 1 y Metformina 62, sin fila de Omeprazol. Ventolin no tiene Existencias. El
Movimiento 22 es la entrada errónea de 600 Metformina a María, y el 23, su baja CORRECCION.

La preparación de los datos (egresar a Carmen, dar de baja un Medicamento o un motivo) va con
ejecutar_sql(..., rol="app_owner"), porque es preparación y no la aplicación (design de TK-02,
decisión 8). Después se vuelven a leer las instancias para no usar las que el fixture demo dejó
en caché.

Rondas (las 2 primeras, archivadas en openspec/changes/archive/):
- TK-02 (2026-11-28-tk-02-servicio-movimientos). Rojo comprobado: sin apps.inventario.services
  ni apps.inventario.exceptions fallaba la importación del módulo.
- Revisión adversarial de TK-02 (2026-11-28-tk-02-ajustes-revision). Rojo comprobado:
  - quién entregó de 151 caracteres y el saldo fuera de rango: DataError de la base;
  - un mensaje por cantidad: "abc", "NaN", "Infinity" y "100000000" daban el mensaje
    anterior, y 0.5 (float) y True se aceptaban;
  - la segunda comprobación y la restricción única: AttributeError, porque services no tenía
    _tiene_correccion;
  - destino y Medicamento cambiados después de leerlos: error de
    tg_movimiento_validar_destino; el motivo desactivado después de leerlo: la baja se
    guardaba;
  - notas: la nota no se recortaba;
  - Movimiento revertido: el evento se registraba antes del commit.
  El de las fechas y el del evento con identificadores eran de regresión.
- Revisión de fc747a9 (openspec/changes/tk-02-ajustes-revision-2/; design, decisiones 2, 4, 5
  y 6):
  - nacen en verde, de regresión: el SQL del bloqueo y el orden del INSERT (menor 2; se
    validan rompiendo el orden en services.py), las transferencias con la instancia vieja
    del destino y del Medicamento, las notas de la transferencia y de la corrección, la nota
    por defecto (menor 4) y la hora con ">" estricto (menor 5);
  - fallan antes de la implementación: el evento con identificadores y el Movimiento
    revertido, que ahora leen caplog, porque el logger "apps" no propaga a la raíz.
"""

import logging
import re
from decimal import Decimal

import pytest
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext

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
    # now() es la hora de inicio de la transacción del test
    inicio = ejecutar_sql("SELECT now()")[0][0]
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
    assert mov.entregado_por == "Rosa Torres"  # sin espacios sobrantes
    # Lo guardado en la base, no solo el objeto devuelto
    guardado = Movimiento.objects.get(pk=mov.pk)
    assert guardado.tipo == Movimiento.Tipo.ENTRADA
    assert guardado.usuario_id == demo.operador.pk
    # La hora de la operación, no una cualquiera (revisión de TK-02, m4)
    assert guardado.fecha_hora >= inicio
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


def test_quien_entrego_con_mas_de_150_caracteres_se_rechaza(demo):
    # Scenario: Quién entregó con más de 150 caracteres (revisión de TK-02, M1)
    eutirox = demo.med["Eutirox"]
    with pytest.raises(DatoInvalido) as error:
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=eutirox,
            cantidad="30",
            origen_entrada="FAMILIAR",
            entregado_por="R" * 151,
        )
    assert error.value.campo == "entregado_por"
    assert str(error.value) == "Quién entregó no puede pasar de 150 caracteres."
    assert saldo(demo.carmen, eutirox) == Decimal("33")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK
    # Control: el límite admite exactamente 150, así que arriba falla solo por el carácter de más
    mov = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=eutirox,
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="R" * 150,
    )
    assert Movimiento.objects.get(pk=mov.pk).entregado_por == "R" * 150
    assert saldo(demo.carmen, eutirox) == Decimal("63")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1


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
# Validación contra el estado actual de la base (revisión de TK-02, m3; en transferir,
# revisión de fc747a9, menor 4)
#
# Cada test lee la instancia mientras está activa, fuerza su caché, cambia la base como
# app_owner y llama al servicio con la instancia vieja, como una pantalla abierta antes del
# cambio. Los helpers de preparación devuelven una instancia nueva, que aquí no se usa.
# ---------------------------------------------------------------------------------------------


def test_destino_que_egreso_despues_de_cargar_la_pantalla(demo):
    # Scenario: Destino que egresó después de cargar la pantalla (revisión de TK-02, m3)
    carmen = Entidad.objects.get(pk=103)
    assert carmen.residente.estado == "ACTIVO"  # el Residente queda en la caché de la instancia
    assert carmen.activa is True
    egresar_a_carmen()
    # Control: la instancia vieja no se enteró del egreso
    assert carmen.residente.estado == "ACTIVO"
    with pytest.raises(EntidadInactiva):
        services.registrar_entrada(
            usuario=demo.operador,
            destino=carmen,
            medicamento=demo.med["Eutirox"],
            cantidad="30",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("33")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_medicamento_dado_de_baja_despues_de_cargar_la_pantalla(demo):
    # Scenario: Medicamento dado de baja después de cargar la pantalla (revisión de TK-02, m3)
    # Control: Ventolin no tiene Existencias, por eso tg_medicamento_baja deja darlo de baja
    assert not Existencia.objects.filter(medicamento__nombre_comercial="Ventolin").exists()
    ventolin = Medicamento.objects.get(nombre_comercial="Ventolin")
    assert ventolin.activo is True
    dar_de_baja_del_catalogo("Ventolin")
    # Control: la instancia vieja no se enteró de la baja
    assert ventolin.activo is True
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
    assert not Existencia.objects.filter(medicamento=ventolin).exists()


def test_motivo_desactivado_despues_de_cargar_la_pantalla(demo):
    # Scenario: Motivo desactivado después de cargar la pantalla (revisión de TK-02, m3)
    merma = MotivoBaja.objects.get(clave="MERMA")
    assert merma.activo is True
    desactivar_motivo("MERMA")
    # Control: la instancia vieja no se enteró de la desactivación
    assert merma.activo is True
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


def test_transferencia_a_destino_que_egreso_despues_de_cargar_la_pantalla(demo):
    # Scenario: Transferencia a un destino que egresó después de cargar la pantalla (revisión de
    # fc747a9, menor 4)
    # Regresión: nace en verde, porque fc747a9 ya vuelve a leer el destino en transferir
    paracetamol = demo.med["Paracetamol"]
    carmen = Entidad.objects.get(pk=103)
    assert carmen.residente.estado == "ACTIVO"  # el Residente queda en la caché de la instancia
    assert carmen.activa is True
    egresar_a_carmen()
    # Control: la instancia vieja no se enteró del egreso
    assert carmen.residente.estado == "ACTIVO"
    with pytest.raises(EntidadInactiva):
        services.transferir(
            usuario=demo.operador,
            origen=demo.hogar,
            destino=carmen,
            medicamento=paracetamol,
            cantidad=Decimal("1"),
        )
    assert saldo(demo.hogar, paracetamol) == Decimal("80")
    assert saldo(demo.carmen, paracetamol) == Decimal("14")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_transferencia_de_medicamento_dado_de_baja_despues_de_cargar_la_pantalla(demo):
    # Scenario: Transferencia de un medicamento dado de baja después de cargar la pantalla
    # (revisión de fc747a9, menor 4)
    # Regresión: nace en verde, porque fc747a9 ya vuelve a leer el Medicamento en transferir
    exelon = Medicamento.objects.get(nombre_comercial="Exelon")
    assert exelon.activo is True  # queda en la instancia, como en una pantalla ya cargada
    # Carmen da de baja sus 3 dosis: sin saldo, tg_medicamento_baja deja dar de baja a Exelon
    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=exelon,
        cantidad=Decimal("3"),
        motivo=demo.motivo["CONSUMO"],
    )
    assert saldo(demo.carmen, exelon) == Decimal("0")
    dar_de_baja_del_catalogo("Exelon")
    # Control: la instancia vieja no se enteró de la baja del catálogo
    assert exelon.activo is True
    with pytest.raises(MedicamentoInactivo):
        services.transferir(
            usuario=demo.operador,
            origen=demo.hogar,
            destino=demo.carmen,
            medicamento=exelon,
            cantidad=Decimal("1"),
        )
    # Solo la baja de la preparación: ninguna transferencia nueva
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
    assert not Movimiento.objects.filter(
        tipo=Movimiento.Tipo.TRANSFERENCIA, medicamento=exelon
    ).exists()
    assert saldo(demo.carmen, exelon) == Decimal("0")
    # El Hogar no tenía Exelon y sigue sin fila de saldo
    assert not Existencia.objects.filter(entidad=demo.hogar, medicamento=exelon).exists()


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


NO_ES_NUMERO = "La cantidad debe ser un número."
FUERA_DE_RANGO = "La cantidad debe ser mayor a 0 y tener máximo 2 decimales."
DEMASIADO_GRANDE = "La cantidad no puede pasar de 99999999.99 dosis."


# 0.5 y True van como objetos de Python, no como texto: son los únicos float y bool de estos
# tests, a propósito (design, decisión 5)
@pytest.mark.parametrize(
    ("cantidad", "mensaje"),
    [
        ("abc", NO_ES_NUMERO),
        ("NaN", NO_ES_NUMERO),
        ("Infinity", NO_ES_NUMERO),
        (0.5, NO_ES_NUMERO),
        (True, NO_ES_NUMERO),
        ("0", FUERA_DE_RANGO),
        ("-1", FUERA_DE_RANGO),
        ("0.555", FUERA_DE_RANGO),
        ("100000000", DEMASIADO_GRANDE),
    ],
    ids=["abc", "NaN", "Infinity", "float-0.5", "bool-True", "0", "-1", "0.555", "100000000"],
)
def test_cada_cantidad_no_valida_tiene_su_mensaje(demo, cantidad, mensaje):
    # Scenario: Cada cantidad no válida tiene su mensaje (revisión de TK-02, m5)
    with pytest.raises(CantidadInvalida) as error:
        services.dar_de_baja(
            usuario=demo.operador,
            origen=demo.hogar,
            medicamento=demo.med["Omeprazol"],
            cantidad=cantidad,
            motivo=demo.motivo["MERMA"],
        )
    assert str(error.value) == mensaje
    assert error.value.campo == "cantidad"
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("59")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_una_entrada_que_deja_el_saldo_fuera_de_rango(demo):
    # Scenario: Una entrada que deja el saldo fuera de rango (revisión de TK-02, M1)
    eutirox = demo.med["Eutirox"]
    assert saldo(demo.carmen, eutirox) == Decimal("33")
    with pytest.raises(CantidadInvalida) as error:
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=eutirox,
            cantidad="99999999.99",  # cabe en numeric(10,2); el saldo de 33 + esto, no
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
    assert str(error.value) == "La cantidad deja el saldo por encima de 99999999.99 dosis."
    assert error.value.campo == "cantidad"
    assert saldo(demo.carmen, eutirox) == Decimal("33")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


# ---------------------------------------------------------------------------------------------
# Notas, fecha y hora
# ---------------------------------------------------------------------------------------------


def test_nota_con_espacios_en_una_entrada_y_en_una_baja(demo):
    # Scenario: Nota con espacios en una entrada y en una baja (revisión de TK-02, m4 y nit 6)
    entrada = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
        nota="  Caja nueva  ",
    )
    baja = services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.hogar,
        medicamento=demo.med["Omeprazol"],
        cantidad=1,
        motivo=demo.motivo["MERMA"],
        nota="   ",
    )
    # Lo guardado en la base, no solo el objeto devuelto
    assert Movimiento.objects.get(pk=entrada.pk).nota == "Caja nueva"
    assert Movimiento.objects.get(pk=baja.pk).nota is None
    # Control: las 2 operaciones sí se registraron
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("63")
    assert saldo(demo.hogar, demo.med["Omeprazol"]) == Decimal("58")


def test_nota_con_espacios_en_una_transferencia_y_en_una_correccion(demo):
    # Scenario: Nota con espacios en una transferencia y en una corrección (revisión de
    # fc747a9, menor 4)
    # Regresión: nace en verde, porque fc747a9 ya recorta la nota en las 4 operaciones
    transferencia = services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=demo.med["Paracetamol"],
        cantidad=Decimal("1"),
        nota="  Préstamo  ",
    )
    original = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad=Decimal("5"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    correccion = services.corregir(
        usuario=demo.operador, movimiento=original, nota="  Captura errónea  "
    )
    # Lo guardado en la base, no solo el objeto devuelto
    assert Movimiento.objects.get(pk=transferencia.pk).nota == "Préstamo"
    assert Movimiento.objects.get(pk=correccion.pk).nota == "Captura errónea"
    # Control: las 3 operaciones sí se registraron
    assert saldo(demo.carmen, demo.med["Paracetamol"]) == Decimal("15")
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("33")
    assert correcciones_de(original) == 1


def test_una_correccion_con_nota_en_blanco_lleva_la_nota_por_defecto(demo):
    # Scenario: Una corrección con nota en blanco lleva la nota por defecto (revisión de
    # fc747a9, menor 4)
    # Regresión: nace en verde. Una nota solo con espacios no se guarda como NULL en la
    # corrección: lleva la nota por defecto, como el Movimiento 23 del mock
    original = services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad=Decimal("5"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    correccion = services.corregir(usuario=demo.operador, movimiento=original, nota="   ")
    assert Movimiento.objects.get(pk=correccion.pk).nota == f"Corrige el movimiento {original.pk}"
    assert saldo(demo.carmen, demo.med["Eutirox"]) == Decimal("33")


def test_el_movimiento_y_el_saldo_llevan_la_hora_de_la_operacion(demo):
    # Scenario: El movimiento y el saldo llevan la hora de la operación (revisión de TK-02, m4;
    # revisión de fc747a9, menor 5)
    # Regresión: nace en verde. Fija que fecha_hora y actualizado_en salen de la hora de la
    # sentencia (Now() es STATEMENT_TIMESTAMP(); design de tk-02-ajustes-revision, decisión 9).
    # inicio es el now() de la transacción del test, que empezó antes de cargar el mock: una
    # sentencia posterior tiene una hora estrictamente mayor (design, decisión 6). Si el
    # servicio usara now(), fecha_hora y actualizado_en serían iguales a inicio y el ">"
    # fallaría. El "!=" contra el valor anterior no basta: cargar_mock.sql pone en
    # actualizado_en el max(fecha_hora) de los Movimientos de cada saldo (de 2026-09 y
    # 2026-10), no now(), así que cualquier hora nueva lo cumple.
    paracetamol = demo.med["Paracetamol"]
    inicio = ejecutar_sql("SELECT now()")[0][0]  # inicio de la transacción del test

    def actualizados():
        filas = Existencia.objects.filter(
            medicamento=paracetamol, entidad__in=[demo.hogar, demo.carmen]
        ).values_list("entidad_id", "actualizado_en")
        return dict(filas)

    antes = actualizados()
    # Control: los 2 saldos existen antes de la operación
    assert set(antes) == {demo.hogar.pk, demo.carmen.pk}
    mov = services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=paracetamol,
        cantidad=10,
    )
    assert Movimiento.objects.get(pk=mov.pk).fecha_hora > inicio
    despues = actualizados()
    assert set(despues) == set(antes)
    for entidad_id, actualizado_en in despues.items():
        assert actualizado_en != antes[entidad_id], entidad_id
        assert actualizado_en > inicio, entidad_id
    assert saldo(demo.hogar, paracetamol) == Decimal("70")
    assert saldo(demo.carmen, paracetamol) == Decimal("24")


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


def test_la_segunda_comprobacion_ve_la_correccion_confirmada(demo, entrada_erronea, monkeypatch):
    # Scenario: La segunda comprobación ve la corrección confirmada (revisión de TK-02, M2)
    # La comprobación previa al bloqueo no ve la corrección del mock (Movimiento 23); la
    # segunda, después de _bloquear_saldos, es la real.
    original = services._tiene_correccion
    llamadas = []

    def no_la_ve_la_primera_vez(movimiento):
        llamadas.append(movimiento.pk)
        if len(llamadas) == 1:
            return False
        return original(movimiento)

    monkeypatch.setattr(services, "_tiene_correccion", no_la_ve_la_primera_vez)
    metformina = demo.med["Metformina"]
    # Control: el saldo no alcanza para devolver las 600 dosis, así que sin la segunda
    # comprobación el error sería ExistenciaInsuficiente
    assert saldo(demo.maria, metformina) == Decimal("62")
    with pytest.raises(MovimientoYaCorregido):
        services.corregir(usuario=demo.operador, movimiento=entrada_erronea)
    # Control: corregir pasó por las 2 comprobaciones del helper
    assert len(llamadas) >= 2, llamadas
    assert saldo(demo.maria, metformina) == Decimal("62")
    assert correcciones_de(entrada_erronea) == 1
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


def test_la_restriccion_unica_frena_una_correccion_que_paso_las_2_comprobaciones(
    demo, entrada_erronea, monkeypatch
):
    # Scenario: La restricción única frena una corrección que pasó las 2 comprobaciones
    # (revisión de TK-02, m1)
    metformina = demo.med["Metformina"]
    # Con otras 600 dosis, el saldo de María alcanza para devolver las del Movimiento 22
    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.maria,
        medicamento=metformina,
        cantidad="600",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Hernández López",
    )
    assert saldo(demo.maria, metformina) == Decimal("662")
    llamadas = []

    def nunca_la_ve(movimiento):
        llamadas.append(movimiento.pk)
        return False

    monkeypatch.setattr(services, "_tiene_correccion", nunca_la_ve)
    # Solo queda uq_movimiento_corrige: su IntegrityError se traduce a MovimientoYaCorregido
    with pytest.raises(MovimientoYaCorregido):
        services.corregir(usuario=demo.operador, movimiento=entrada_erronea)
    # Control: las 2 comprobaciones pasaron por el helper sustituido, que nunca ve la corrección
    assert len(llamadas) >= 2, llamadas
    # El cambio de saldo se revirtió con el savepoint del servicio, y la transacción del test
    # sigue utilizable
    assert saldo(demo.maria, metformina) == Decimal("662")
    assert correcciones_de(entrada_erronea) == 1
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1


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
# SQL del bloqueo (revisión de fc747a9, menor 2; design, decisión 2)
#
# CaptureQueriesContext guarda cada sentencia ya compuesta, con sus valores. Cierra el límite
# aceptado de la decisión 8 de tk-02-ajustes-revision: las transferencias cruzadas de
# test_concurrencia.py no distinguen si falta el orden por entidad_id.
# ---------------------------------------------------------------------------------------------


def _grupos(texto: str) -> list[list[str]]:
    """Los grupos entre paréntesis o corchetes de primer nivel, cada uno partido por sus comas.

    Respeta las cadenas entre comillas simples y los paréntesis anidados (por ejemplo, el
    numeric(10, 2) de un cast). "(1, 13, DEFAULT), (103, 13, DEFAULT)" da
    [["1", "13", "DEFAULT"], ["103", "13", "DEFAULT"]].
    """
    grupos, elementos, actual = [], [], ""
    profundidad, en_cadena = 0, False
    for caracter in texto:
        if en_cadena:
            actual += caracter
            en_cadena = caracter != "'"
            continue
        if caracter == "'":
            en_cadena = True
        elif caracter in "([":
            profundidad += 1
            if profundidad == 1:
                continue
        elif caracter in ")]":
            profundidad -= 1
            if profundidad == 0:
                elementos.append(actual.strip())
                grupos.append(elementos)
                elementos, actual = [], ""
                continue
        elif caracter == "," and profundidad == 1:
            elementos.append(actual.strip())
            actual = ""
            continue
        if profundidad >= 1:
            actual += caracter
    return grupos


def _entero(literal: str) -> int:
    """Un entero escrito como 1, '1' o '1'::int8."""
    encontrado = re.fullmatch(r"'?(-?\d+)'?(::\w+)?", literal.strip())
    assert encontrado, f"No es un entero: {literal!r}"
    return int(encontrado.group(1))


def entidades_del_insert(sql: str) -> list[int]:
    """Los entidad_id de un INSERT INTO existencia ... ON CONFLICT, en el orden en que entran.

    Lee la lista de columnas y, según la forma de la sentencia, los valores:
    - VALUES (...), (...): una fila por grupo;
    - SELECT * FROM UNNEST(arreglo, ...): un arreglo por columna, la forma que Django 5.2 usa
      en PostgreSQL para bulk_create cuando todos los valores son literales.
    """
    encabezado = re.search(r'INSERT INTO "?existencia"?\s*\(([^)]*)\)', sql, re.IGNORECASE)
    assert encabezado, f"No es un INSERT en existencia: {sql}"
    columnas = [columna.strip().strip('"') for columna in encabezado.group(1).split(",")]
    assert "entidad_id" in columnas, columnas
    posicion = columnas.index("entidad_id")
    cuerpo = sql[encabezado.end() : sql.upper().index("ON CONFLICT")].strip()
    if cuerpo.upper().startswith("VALUES"):
        filas = _grupos(cuerpo)
        assert filas and all(len(fila) == len(columnas) for fila in filas), (columnas, filas)
        return [_entero(fila[posicion]) for fila in filas]
    unnest = re.search(r"UNNEST\s*\(", cuerpo, re.IGNORECASE)
    assert unnest, f"Forma de INSERT no reconocida: {sql}"
    argumentos = _grupos(cuerpo[unnest.end() - 1 :])[0]
    assert len(argumentos) == len(columnas), (columnas, argumentos)
    arreglo = re.search(r"\{([^}]*)\}|ARRAY\[([^\]]*)\]", argumentos[posicion], re.IGNORECASE)
    assert arreglo, f"No es un arreglo: {argumentos[posicion]!r}"
    valores = arreglo.group(1) if arreglo.group(1) is not None else arreglo.group(2)
    return [_entero(valor) for valor in valores.split(",")]


def test_el_bloqueo_lleva_for_update_y_orden_de_entidad(demo):
    # Scenario: El bloqueo y la inserción van en orden de entidad_id (revisión de fc747a9,
    # menor 2): la sentencia que bloquea
    # Regresión: nace en verde. Se valida quitando order_by("entidad_id") de _bloquear_saldos
    paracetamol = demo.med["Paracetamol"]
    # De Carmen (103) al Hogar (1): el orden de los argumentos es el inverso del de entidad_id
    with CaptureQueriesContext(connection) as capturadas:
        services.transferir(
            usuario=demo.operador,
            origen=demo.carmen,
            destino=demo.hogar,
            medicamento=paracetamol,
            cantidad=Decimal("1"),
        )
    sentencias = [consulta["sql"] or "" for consulta in capturadas.captured_queries]
    con_for_update = [sql for sql in sentencias if "FOR UPDATE" in sql]
    bloqueos = [sql for sql in con_for_update if 'FROM "existencia"' in sql]
    assert bloqueos, sentencias
    for sql in bloqueos:
        assert sql.lstrip().upper().startswith("SELECT"), sql
        assert 'ORDER BY "existencia"."entidad_id"' in sql, sql
    # Nunca FOR UPDATE sobre movimiento: app_user no tiene UPDATE ahí (ADR-0014)
    assert not [sql for sql in con_for_update if 'FROM "movimiento"' in sql]
    # Control: la transferencia se aplicó
    assert saldo(demo.carmen, paracetamol) == Decimal("13")
    assert saldo(demo.hogar, paracetamol) == Decimal("81")


def test_las_filas_nuevas_se_insertan_en_orden_de_entidad(demo):
    # Scenario: El bloqueo y la inserción van en orden de entidad_id (revisión de fc747a9,
    # menor 2): el INSERT ... ON CONFLICT DO NOTHING
    # Regresión: nace en verde. Se valida quitando el orden de las filas nuevas
    ventolin = demo.med["Ventolin"]
    # Control: Ventolin no tiene filas de saldo, así que las 2 son nuevas; y el Hogar va antes
    # que Carmen por entidad_id
    assert not Existencia.objects.filter(medicamento=ventolin).exists()
    assert (demo.hogar.pk, demo.carmen.pk) == (1, 103)
    # Dentro de la transacción del test; las entidades, en orden inverso
    with CaptureQueriesContext(connection) as capturadas:
        services._bloquear_saldos(ventolin, demo.carmen, demo.hogar)
    sentencias = [consulta["sql"] or "" for consulta in capturadas.captured_queries]
    inserciones = [
        sql
        for sql in sentencias
        if sql.lstrip().upper().startswith("INSERT") and "ON CONFLICT" in sql.upper()
    ]
    assert inserciones, sentencias
    # Si las filas fueran en varias sentencias, cuenta también el orden entre ellas
    entidades = [entidad for sql in inserciones for entidad in entidades_del_insert(sql)]
    assert entidades == [demo.hogar.pk, demo.carmen.pk], inserciones
    # Las filas quedan con saldo 0 y sin Movimientos, así que la conciliación sigue vacía
    assert list(
        Existencia.objects.filter(medicamento=ventolin)
        .order_by("entidad_id")
        .values_list("entidad_id", "saldo")
    ) == [(demo.hogar.pk, Decimal("0")), (demo.carmen.pk, Decimal("0"))]
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK


# ---------------------------------------------------------------------------------------------
# Registro de eventos
# ---------------------------------------------------------------------------------------------


LOGGER_DEL_SERVICIO = "apps.inventario.services"


def eventos_registrados(caplog) -> list[logging.LogRecord]:
    """Los "movimiento_registrado" del logger del servicio que capturó caplog."""
    return [
        registro
        for registro in caplog.records
        if registro.name == LOGGER_DEL_SERVICIO and registro.getMessage() == "movimiento_registrado"
    ]


def test_el_evento_lleva_solo_identificadores(demo, caplog, django_capture_on_commit_callbacks):
    # Scenario: El evento lleva solo identificadores (TK-02, descripción técnica 6) y Los
    # loggers de apps propagan a la raíz (revisión de fc747a9, riesgo de propagate)
    # El evento sale con transaction.on_commit y la transacción del test nunca se confirma:
    # django_capture_on_commit_callbacks ejecuta los callbacks al salir del bloque, como lo
    # haría el commit. Sin caplog.set_level ni manejadores propios: caplog cuelga de la raíz,
    # así que solo ve el evento si el logger "apps" (en INFO) propaga (design, decisión 4).
    with django_capture_on_commit_callbacks(execute=True):
        mov = services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=demo.med["Eutirox"],
            cantidad="30",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
    eventos = eventos_registrados(caplog)
    assert len(eventos) == 1, [(r.name, r.getMessage()) for r in caplog.records]
    (evento,) = eventos
    assert evento.levelno == logging.INFO
    assert evento.movimiento_id == mov.pk
    assert evento.tipo == "ENTRADA"
    assert evento.usuario_id == demo.operador.pk
    # Ni el mensaje ni los atributos del registro llevan nombres (LFPDPPP)
    texto = evento.getMessage() + " " + " ".join(repr(v) for v in vars(evento).values())
    assert "Carmen" not in texto
    assert "Torres" not in texto


class _Revertir(Exception):
    """Revierte a propósito la transacción del bloque que la lanza."""


def test_un_movimiento_revertido_no_deja_evento(demo, caplog, django_capture_on_commit_callbacks):
    # Scenario: Un Movimiento revertido no deja evento (revisión de TK-02, m2)
    # Con caplog, sin caplog.set_level ni manejadores propios (revisión de fc747a9, riesgo de
    # propagate)
    eutirox = demo.med["Eutirox"]
    with django_capture_on_commit_callbacks(execute=True):
        with pytest.raises(_Revertir), transaction.atomic():
            revertido = services.registrar_entrada(
                usuario=demo.operador,
                destino=demo.carmen,
                medicamento=eutirox,
                cantidad="30",
                origen_entrada="FAMILIAR",
                entregado_por="Rosa Torres",
            )
            raise _Revertir
        # Control: una entrada que sí se confirma deja su evento, así que la propagación y el
        # nivel INFO funcionan
        confirmado = services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=eutirox,
            cantidad="2",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
    eventos = eventos_registrados(caplog)
    # Solo el confirmado: el revertido no deja ningún "movimiento_registrado"
    assert [r.movimiento_id for r in eventos] == [confirmado.pk]
    # Control: el revertido sí llegó a registrarse antes de que su savepoint se revirtiera
    assert revertido.pk is not None
    assert not Movimiento.objects.filter(pk=revertido.pk).exists()
    assert saldo(demo.carmen, eutirox) == Decimal("35")
    assert Movimiento.objects.count() == MOVIMIENTOS_DEL_MOCK + 1
