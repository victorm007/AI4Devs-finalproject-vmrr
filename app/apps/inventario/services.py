"""Reglas de negocio del inventario (HU-01; readme, sección 6, TK-02).

Este es el ÚNICO módulo que escribe en Movimiento y Existencia (ADR-0011). Cada función
pública:
- recibe argumentos solo por nombre (después del *);
- corre en una transacción atómica;
- valida antes de tocar la base, para dar mensajes claros (ADR-0005), con el estado actual de
  la base y no con el de las instancias que recibe (una pantalla abierta antes de un egreso);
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
LARGO_ENTREGADO_POR = Movimiento._meta.get_field("entregado_por").max_length  # 150

# Mensajes de CantidadInvalida: uno por causa (revisión de TK-02, m5)
CANTIDAD_NO_ES_NUMERO = "La cantidad debe ser un número."
CANTIDAD_DEMASIADO_GRANDE = f"La cantidad no puede pasar de {CANTIDAD_MAXIMA} dosis."
SALDO_DEMASIADO_GRANDE = f"La cantidad deja el saldo por encima de {CANTIDAD_MAXIMA} dosis."


def _validar_cantidad(cantidad) -> Decimal:
    """Convierte a Decimal y valida: finita, > 0, máximo 2 decimales y cabe en numeric(10,2).

    Acepta texto, int y Decimal. Rechaza float (0.1 + 0.2 != 0.3 en float) y bool (True es
    un int en Python, pero no es una cantidad). Cada causa tiene su mensaje:
    - no numérica, no finita (NaN, Infinity), float o bool: "La cantidad debe ser un número.";
    - ≤ 0 o con más de 2 decimales: el mensaje por defecto de CantidadInvalida;
    - mayor que 99999999.99: "La cantidad no puede pasar de 99999999.99 dosis.".
    """
    if isinstance(cantidad, (bool, float)):
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO)
    try:
        valor = Decimal(str(cantidad))
    except InvalidOperation as exc:
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO) from exc
    if not valor.is_finite():
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO)
    if valor <= 0:
        raise CantidadInvalida()
    # Antes de quantize: con un valor enorme, quantize excede la precisión y lanza
    # InvalidOperation
    if valor > CANTIDAD_MAXIMA:
        raise CantidadInvalida(CANTIDAD_DEMASIADO_GRANDE)
    if valor != valor.quantize(CENTESIMO):
        raise CantidadInvalida()
    return valor


def _limpiar_nota(nota: str | None) -> str | None:
    """Recorta la nota; vacía o solo con espacios se guarda como NULL."""
    return (nota or "").strip() or None


def _entidad_actual(entidad: Entidad) -> Entidad:
    """La Entidad como está ahora en la base, con su Residente (para Entidad.activa)."""
    return Entidad.objects.select_related("residente").get(pk=entidad.pk)


def _validar_destino(destino: Entidad, medicamento: Medicamento) -> None:
    """Un destino solo recibe medicamento si está activo y el medicamento también.

    Recibe las instancias ya releídas dentro de la transacción (_entidad_actual y
    Medicamento.objects.get).
    """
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
    """Suma (o resta, si delta < 0) al saldo ya bloqueado, sin salir de numeric(10,2).

    Lanza ExistenciaInsuficiente si el saldo quedaría negativo, y CantidadInvalida si pasaría
    de 99999999.99 (revisión de TK-02, M1): sin esta regla, el UPDATE fallaría con DataError.
    """
    nuevo = fila.saldo + delta
    if nuevo < 0:
        raise ExistenciaInsuficiente(disponible=fila.saldo, solicitado=-delta)
    if nuevo > CANTIDAD_MAXIMA:
        raise CantidadInvalida(SALDO_DEMASIADO_GRANDE)
    fila.saldo = nuevo
    fila.actualizado_en = Now()
    fila.save(update_fields=["saldo", "actualizado_en"])


def _crear_movimiento(**campos) -> Movimiento:
    """Inserta el Movimiento y registra el evento, solo con identificadores (LFPDPPP).

    fecha_hora la asigna PostgreSQL (db_default), y Django la lee del RETURNING del INSERT.
    El evento "movimiento_registrado" se emite con transaction.on_commit: solo si la
    transacción más externa se confirma; un Movimiento revertido no deja evento.
    """
    movimiento = Movimiento.objects.create(**campos)
    datos = {
        "movimiento_id": movimiento.pk,
        "tipo": str(movimiento.tipo),
        "usuario_id": movimiento.usuario_id,
    }
    transaction.on_commit(lambda: logger.info("movimiento_registrado", extra=datos))
    return movimiento


def _tiene_correccion(movimiento: Movimiento) -> bool:
    """El Movimiento ya tiene una corrección confirmada (o de esta misma transacción).

    Es una consulta nueva cada vez: en read committed ve lo que otra transacción confirmó
    mientras esta esperaba el bloqueo del saldo.
    """
    return Movimiento.objects.filter(corrige_a=movimiento).exists()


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
    Quién entregó no puede quedar en blanco ni pasar de 150 caracteres. El destino y el
    medicamento deben estar activos según su estado actual en la base, y el saldo final no
    puede pasar de 99999999.99. La nota se recorta; vacía, se guarda como NULL.

    Lanza: CantidadInvalida (también si el saldo quedaría por encima de 99999999.99);
    DatoInvalido (campo "origen_entrada" si no es FAMILIAR, HOGAR u OTRO, o "entregado_por"
    si está en blanco o pasa de 150 caracteres); EntidadInactiva; MedicamentoInactivo.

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
    if len(entregado_por) > LARGO_ENTREGADO_POR:
        raise DatoInvalido(
            "entregado_por",
            f"Quién entregó no puede pasar de {LARGO_ENTREGADO_POR} caracteres.",
        )
    destino = _entidad_actual(destino)
    medicamento = Medicamento.objects.get(pk=medicamento.pk)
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
        nota=_limpiar_nota(nota),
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
    egresado cede sus sobrantes); el destino y el medicamento, según su estado actual en la
    base, no. Las 2 filas se bloquean en orden de entidad_id, así que 2 transferencias
    cruzadas no provocan un deadlock. El saldo del destino no puede pasar de 99999999.99. La
    nota se recorta; vacía, se guarda como NULL.

    Lanza: CantidadInvalida; MismaEntidad; MedicamentoInactivo; EntidadInactiva;
    ExistenciaInsuficiente.

    Ejemplo:
        transferir(usuario=operador, origen=hogar, destino=carmen, medicamento=paracetamol,
                   cantidad=10, nota="Para la pauta en caso necesario")
    """
    cantidad = _validar_cantidad(cantidad)
    if origen.pk == destino.pk:
        raise MismaEntidad()
    destino = _entidad_actual(destino)
    medicamento = Medicamento.objects.get(pk=medicamento.pk)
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
        nota=_limpiar_nota(nota),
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
    debe existir, estar activo según su estado actual en la base y no ser CORRECCION
    (reservado a corregir). El origen puede estar inactivo: un residente egresado da de baja
    sus sobrantes. La nota se recorta; vacía, se guarda como NULL.

    Lanza: CantidadInvalida; DatoInvalido (campo "motivo_baja", sin motivo o con uno
    inactivo); MotivoReservado; ExistenciaInsuficiente.

    Ejemplo:
        dar_de_baja(usuario=operador, origen=hogar, medicamento=omeprazol, cantidad="0.5",
                    motivo=MotivoBaja.objects.get(clave="CONSUMO"))
    """
    cantidad = _validar_cantidad(cantidad)
    if motivo is None:
        raise DatoInvalido("motivo_baja", "Selecciona el motivo de la baja.")
    motivo = MotivoBaja.objects.get(pk=motivo.pk)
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
        nota=_limpiar_nota(nota),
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
    sobre movimiento exige UPDATE, que app_user no tiene). Comprueba 2 veces que no tenga
    corrección (_tiene_correccion): antes de bloquear los saldos y otra vez con los saldos
    ya bloqueados, antes de cambiarlos. Así, si 2 usuarios corrigen a la vez, el segundo,
    que esperó el bloqueo, recibe MovimientoYaCorregido aunque el saldo ya no alcance
    (revisión de TK-02, M2): las 2 correcciones bloquean las mismas filas de saldo, así que la
    segunda comprobación siempre ve la del otro. uq_movimiento_corrige queda como última
    barrera (ADR-0012) para una corrección escrita fuera de este servicio: su IntegrityError
    se traduce también a MovimientoYaCorregido y el cambio de saldo se revierte. La nota se
    recorta; sin nota (o solo con espacios), se guarda "Corrige el movimiento N".

    Lanza: MovimientoEsCorreccion; MovimientoYaCorregido; ExistenciaInsuficiente (por
    ejemplo, la entrada errónea ya se consumió); CantidadInvalida (si devolver una baja deja
    el saldo por encima de 99999999.99).

    Ejemplo:
        corregir(usuario=operador, movimiento=entrada_erronea)
    """
    if movimiento.corrige_a_id is not None:
        raise MovimientoEsCorreccion()
    if _tiene_correccion(movimiento):
        raise MovimientoYaCorregido()

    Tipo = Movimiento.Tipo
    cantidad = movimiento.cantidad
    medicamento = movimiento.medicamento
    datos = {
        "usuario": usuario,
        "medicamento": medicamento,
        "cantidad": cantidad,
        "corrige_a": movimiento,
        "nota": _limpiar_nota(nota) or f"Corrige el movimiento {movimiento.pk}",
    }
    if movimiento.tipo == Tipo.ENTRADA:
        entidad = movimiento.entidad_destino
        cambios = [(entidad, -cantidad)]
        datos |= {
            "tipo": Tipo.BAJA,
            "entidad_origen": entidad,
            "motivo_baja": MotivoBaja.objects.get(clave=CLAVE_CORRECCION),
        }
    elif movimiento.tipo == Tipo.BAJA:
        entidad = movimiento.entidad_origen
        cambios = [(entidad, cantidad)]
        datos |= {"tipo": Tipo.ENTRADA, "entidad_destino": entidad}
    else:
        nuevo_origen, nuevo_destino = movimiento.entidad_destino, movimiento.entidad_origen
        cambios = [(nuevo_origen, -cantidad), (nuevo_destino, cantidad)]
        datos |= {
            "tipo": Tipo.TRANSFERENCIA,
            "entidad_origen": nuevo_origen,
            "entidad_destino": nuevo_destino,
        }

    saldos = _bloquear_saldos(medicamento, *(entidad for entidad, _ in cambios))
    # Segunda comprobación, con los saldos bloqueados: ve la corrección que otro usuario
    # confirmó mientras esta transacción esperaba el bloqueo
    if _tiene_correccion(movimiento):
        raise MovimientoYaCorregido()
    for entidad, delta in cambios:
        _aplicar(saldos[entidad.pk], delta)

    try:
        with transaction.atomic():  # savepoint: aísla el posible IntegrityError
            return _crear_movimiento(**datos)
    except IntegrityError as exc:
        # Última barrera (ADR-0012): una corrección escrita fuera de este servicio entre la
        # segunda comprobación y el INSERT. 2 correcciones simultáneas por el servicio no
        # llegan aquí: bloquean las mismas filas, y la segunda comprobación ve la corrección
        if _restriccion_violada(exc) == RESTRICCION_UNA_CORRECCION:
            raise MovimientoYaCorregido() from exc
        raise


def _restriccion_violada(exc: IntegrityError) -> str | None:
    """Nombre de la restricción que violó el INSERT, según el diagnóstico de psycopg."""
    return getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None)
