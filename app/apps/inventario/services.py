"""Reglas de negocio del inventario (HU-01; readme, sección 6, TK-02).

Este es el ÚNICO módulo que escribe en Movimiento y Existencia (ADR-0011). Cada función
pública:
- recibe argumentos solo por nombre (después del *);
- corre en una transacción atómica;
- valida antes de tocar la base, para dar mensajes claros (ADR-0005);
- devuelve el Movimiento creado o lanza una excepción de inventario.exceptions.

Los saldos se bloquean con SELECT ... FOR UPDATE sobre existencia, siempre en orden de
entidad_id (ADR-0014). Nunca sobre movimiento: app_user no tiene UPDATE (ADR-0006).
"""

import logging
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.db.models.functions import Now
from django.db.transaction import TransactionManagementError

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad

from .exceptions import (
    CantidadInvalida,
    DatoInvalido,
    EntidadInactiva,
    ExistenciaInsuficiente,
    MedicamentoInactivo,
    MismaEntidad,
    MotivoReservado,
    MovimientoEsCorreccion,
    MovimientoYaCorregido,
)
from .models import Existencia, MotivoBaja, Movimiento

logger = logging.getLogger(__name__)

CENTESIMO = Decimal("0.01")
CANTIDAD_MAXIMA = Decimal("99999999.99")  # numeric(10,2)
CLAVE_CORRECCION = "CORRECCION"  # motivo reservado a las correcciones
RESTRICCION_UNA_CORRECCION = "uq_movimiento_corrige"  # un Movimiento se corrige una vez


def _validar_cantidad(cantidad) -> Decimal:
    """Convierte a Decimal y valida: finita, > 0, máximo 2 decimales y cabe en numeric(10,2).

    Acepta texto, int y Decimal; nunca se convierte a float (0.1 + 0.2 != 0.3 en float).
    """
    try:
        valor = Decimal(str(cantidad))
    except InvalidOperation as exc:
        raise CantidadInvalida() from exc
    if not valor.is_finite() or valor <= 0 or valor > CANTIDAD_MAXIMA:
        raise CantidadInvalida()
    if valor != valor.quantize(CENTESIMO):
        raise CantidadInvalida()
    return valor


def _validar_destino(destino: Entidad, medicamento: Medicamento) -> None:
    """Un destino solo recibe medicamento si está activo y el medicamento también."""
    if not medicamento.activo:
        raise MedicamentoInactivo()
    if not destino.activa:
        raise EntidadInactiva()


def _bloquear_saldos(medicamento: Medicamento, *entidades: Entidad) -> dict[int, Existencia]:
    """Garantiza que exista la fila de saldo de cada entidad y la bloquea.

    1. INSERT ... ON CONFLICT DO NOTHING: crea las filas que falten sin carreras.
    2. SELECT ... FOR UPDATE ordenado por entidad_id: orden fijo, sin deadlocks.

    Las filas nuevas también se insertan en orden de entidad_id, para que 2 transacciones
    que crean las mismas filas no se esperen en el índice único en orden cruzado.
    Debe llamarse dentro de una transacción (lo garantizan las funciones públicas): fuera de
    ella lanza TransactionManagementError antes de escribir nada.
    """
    if not transaction.get_connection().in_atomic_block:
        raise TransactionManagementError("_bloquear_saldos exige una transacción abierta.")
    ordenadas = sorted(entidades, key=lambda entidad: entidad.pk)
    Existencia.objects.bulk_create(
        [Existencia(entidad=entidad, medicamento=medicamento) for entidad in ordenadas],
        ignore_conflicts=True,
    )
    filas = (
        Existencia.objects.select_for_update()
        .filter(medicamento=medicamento, entidad__in=ordenadas)
        .order_by("entidad_id")
    )
    return {fila.entidad_id: fila for fila in filas}


def _aplicar(fila: Existencia, delta: Decimal) -> None:
    """Suma (o resta, si delta < 0) al saldo ya bloqueado; nunca lo deja negativo."""
    if fila.saldo + delta < 0:
        raise ExistenciaInsuficiente(disponible=fila.saldo, solicitado=-delta)
    fila.saldo += delta
    fila.actualizado_en = Now()
    fila.save(update_fields=["saldo", "actualizado_en"])


def _crear_movimiento(**campos) -> Movimiento:
    """Inserta el Movimiento y registra el evento, solo con identificadores (LFPDPPP).

    fecha_hora la asigna PostgreSQL (db_default), y Django la lee del RETURNING del INSERT.
    """
    movimiento = Movimiento.objects.create(**campos)
    logger.info(
        "movimiento_registrado",
        extra={
            "movimiento_id": movimiento.pk,
            "tipo": str(movimiento.tipo),
            "usuario_id": movimiento.usuario_id,
        },
    )
    return movimiento


@transaction.atomic
def registrar_entrada(
    *,
    usuario: Usuario,
    destino: Entidad,
    medicamento: Medicamento,
    cantidad: Decimal | int | str,
    origen_entrada: str,
    entregado_por: str,
    nota: str = "",
) -> Movimiento:
    """Registra medicamento que llega a una entidad (de un familiar, del Hogar u otro).

    Reglas: suma la cantidad al saldo del destino (crea la fila si no existía) y guarda un
    Movimiento ENTRADA con el usuario, el origen y quién entregó, sin espacios sobrantes.
    El destino y el medicamento deben estar activos. Una nota vacía se guarda como NULL.

    Lanza: CantidadInvalida; DatoInvalido (campo "origen_entrada" si no es FAMILIAR, HOGAR u
    OTRO, o "entregado_por" si está en blanco); EntidadInactiva; MedicamentoInactivo.

    Ejemplo:
        registrar_entrada(usuario=operador, destino=carmen, medicamento=eutirox,
                          cantidad="30", origen_entrada="FAMILIAR", entregado_por="Rosa Torres")
    """
    cantidad = _validar_cantidad(cantidad)
    if origen_entrada not in Movimiento.OrigenEntrada.values:
        raise DatoInvalido("origen_entrada", "Selecciona de dónde viene el medicamento.")
    entregado_por = (entregado_por or "").strip()
    if not entregado_por:
        raise DatoInvalido("entregado_por", "Indica quién entregó el medicamento.")
    _validar_destino(destino, medicamento)

    saldos = _bloquear_saldos(medicamento, destino)
    _aplicar(saldos[destino.pk], cantidad)
    return _crear_movimiento(
        tipo=Movimiento.Tipo.ENTRADA,
        usuario=usuario,
        medicamento=medicamento,
        cantidad=cantidad,
        entidad_destino=destino,
        origen_entrada=origen_entrada,
        entregado_por=entregado_por,
        nota=nota or None,
    )


@transaction.atomic
def transferir(
    *,
    usuario: Usuario,
    origen: Entidad,
    destino: Entidad,
    medicamento: Medicamento,
    cantidad: Decimal | int | str,
    nota: str = "",
) -> Movimiento:
    """Pasa dosis de una entidad a otra (préstamos, sobrantes tras un egreso).

    Reglas: descuenta del origen y suma al destino en un solo Movimiento TRANSFERENCIA; si el
    destino no tenía fila de saldo, la crea. El origen puede estar inactivo (un residente
    egresado cede sus sobrantes); el destino y el medicamento, no. Las 2 filas se bloquean
    en orden de entidad_id, así que 2 transferencias cruzadas no provocan un deadlock. Una
    nota vacía se guarda como NULL.

    Lanza: CantidadInvalida; MismaEntidad; MedicamentoInactivo; EntidadInactiva;
    ExistenciaInsuficiente.

    Ejemplo:
        transferir(usuario=operador, origen=hogar, destino=carmen, medicamento=paracetamol,
                   cantidad=10, nota="Para la pauta en caso necesario")
    """
    cantidad = _validar_cantidad(cantidad)
    if origen.pk == destino.pk:
        raise MismaEntidad()
    _validar_destino(destino, medicamento)

    saldos = _bloquear_saldos(medicamento, origen, destino)
    _aplicar(saldos[origen.pk], -cantidad)
    _aplicar(saldos[destino.pk], cantidad)
    return _crear_movimiento(
        tipo=Movimiento.Tipo.TRANSFERENCIA,
        usuario=usuario,
        medicamento=medicamento,
        cantidad=cantidad,
        entidad_origen=origen,
        entidad_destino=destino,
        nota=nota or None,
    )


@transaction.atomic
def dar_de_baja(
    *,
    usuario: Usuario,
    origen: Entidad,
    medicamento: Medicamento,
    cantidad: Decimal | int | str,
    motivo: MotivoBaja | None,
    nota: str = "",
) -> Movimiento:
    """Saca dosis del inventario por un motivo del catálogo (consumo, caducidad, merma...).

    Reglas: descuenta la cantidad del origen y guarda un Movimiento BAJA con su motivo, que
    debe existir, estar activo y no ser CORRECCION (reservado a corregir). El origen puede
    estar inactivo: un residente egresado da de baja sus sobrantes. Una nota vacía se guarda
    como NULL.

    Lanza: CantidadInvalida; DatoInvalido (campo "motivo_baja", sin motivo o con uno
    inactivo); MotivoReservado; ExistenciaInsuficiente.

    Ejemplo:
        dar_de_baja(usuario=operador, origen=hogar, medicamento=omeprazol, cantidad="0.5",
                    motivo=MotivoBaja.objects.get(clave="CONSUMO"))
    """
    cantidad = _validar_cantidad(cantidad)
    if motivo is None:
        raise DatoInvalido("motivo_baja", "Selecciona el motivo de la baja.")
    if motivo.clave == CLAVE_CORRECCION:
        raise MotivoReservado()
    if not motivo.activo:
        raise DatoInvalido("motivo_baja", "El motivo seleccionado ya no está disponible.")

    saldos = _bloquear_saldos(medicamento, origen)
    _aplicar(saldos[origen.pk], -cantidad)
    return _crear_movimiento(
        tipo=Movimiento.Tipo.BAJA,
        usuario=usuario,
        medicamento=medicamento,
        cantidad=cantidad,
        entidad_origen=origen,
        motivo_baja=motivo,
        nota=nota or None,
    )


@transaction.atomic
def corregir(*, usuario: Usuario, movimiento: Movimiento, nota: str = "") -> Movimiento:
    """Registra el Movimiento inverso de un error. Cada Movimiento se corrige una sola vez.

    Reglas: la corrección se arma solo a partir del original, con su medicamento, su
    cantidad y corrige_a apuntando a él (inverso exacto):

        ENTRADA a X         -> BAJA desde X, motivo CORRECCION
        BAJA desde X        -> ENTRADA a X, sin origen de entrada ni quién entregó
        TRANSFERENCIA X->Y  -> TRANSFERENCIA Y->X

    Queda exenta de "destino y medicamento activos": devuelve lo que salió aunque el residente
    haya egresado o el medicamento esté dado de baja. No bloquea el original (FOR UPDATE
    sobre movimiento exige UPDATE, que app_user no tiene): si 2 usuarios corrigen a la vez,
    uq_movimiento_corrige deja pasar solo a uno, y el otro recibe MovimientoYaCorregido y su
    cambio de saldo se revierte. Sin nota, se guarda "Corrige el movimiento N".

    Lanza: MovimientoEsCorreccion; MovimientoYaCorregido; ExistenciaInsuficiente (por
    ejemplo, la entrada errónea ya se consumió).

    Ejemplo:
        corregir(usuario=operador, movimiento=entrada_erronea)
    """
    if movimiento.corrige_a_id is not None:
        raise MovimientoEsCorreccion()
    if movimiento.correcciones.exists():
        raise MovimientoYaCorregido()

    Tipo = Movimiento.Tipo
    cantidad = movimiento.cantidad
    medicamento = movimiento.medicamento
    datos = {
        "usuario": usuario,
        "medicamento": medicamento,
        "cantidad": cantidad,
        "corrige_a": movimiento,
        "nota": nota or f"Corrige el movimiento {movimiento.pk}",
    }
    if movimiento.tipo == Tipo.ENTRADA:
        entidad = movimiento.entidad_destino
        saldos = _bloquear_saldos(medicamento, entidad)
        _aplicar(saldos[entidad.pk], -cantidad)
        motivo = MotivoBaja.objects.get(clave=CLAVE_CORRECCION)
        datos |= {"tipo": Tipo.BAJA, "entidad_origen": entidad, "motivo_baja": motivo}
    elif movimiento.tipo == Tipo.BAJA:
        entidad = movimiento.entidad_origen
        saldos = _bloquear_saldos(medicamento, entidad)
        _aplicar(saldos[entidad.pk], cantidad)
        datos |= {"tipo": Tipo.ENTRADA, "entidad_destino": entidad}
    else:
        nuevo_origen, nuevo_destino = movimiento.entidad_destino, movimiento.entidad_origen
        saldos = _bloquear_saldos(medicamento, nuevo_origen, nuevo_destino)
        _aplicar(saldos[nuevo_origen.pk], -cantidad)
        _aplicar(saldos[nuevo_destino.pk], cantidad)
        datos |= {
            "tipo": Tipo.TRANSFERENCIA,
            "entidad_origen": nuevo_origen,
            "entidad_destino": nuevo_destino,
        }

    try:
        with transaction.atomic():  # savepoint: aísla el posible IntegrityError
            return _crear_movimiento(**datos)
    except IntegrityError as exc:
        # Otro usuario corrigió el mismo Movimiento entre la comprobación y el INSERT
        if _restriccion_violada(exc) == RESTRICCION_UNA_CORRECCION:
            raise MovimientoYaCorregido() from exc
        raise


def _restriccion_violada(exc: IntegrityError) -> str | None:
    """Nombre de la restricción que violó el INSERT, según el diagnóstico de psycopg."""
    return getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None)
