"""Reglas de negocio del conteo físico (HU-03; readme, sección 6, TK-06).

Es el ÚNICO módulo que escribe en conteo_fisico y detalle_conteo (ADR-0011). Cada función
pública:
- recibe argumentos solo por nombre (después del *);
- corre en una transacción atómica;
- valida antes de tocar la base, para dar mensajes claros (ADR-0005), con el estado actual de
  la base y no con el de la instancia que recibe (una pantalla abierta antes de un cierre);
- devuelve el conteo o el renglón, o lanza una excepción de conteos.exceptions.

El conteo NO ajusta Existencias (ADR-0015): nunca escribe en existencia ni en movimiento, ni
llama al servicio de inventario. La foto del saldo se lee de existencia sin bloquearla.

Bloqueo: capturar_renglon y cerrar_conteo bloquean la fila del conteo con FOR NO KEY UPDATE
antes de mirar su estado. Es el único bloqueo de este módulo, así que no hay orden que cuidar
ni deadlocks posibles. Nunca se bloquea movimiento: app_user no tiene UPDATE (ADR-0006).
"""

import logging
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.db.models.functions import Now

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario.models import Existencia

from .exceptions import (
    CantidadInvalida,
    ConteoCerrado,
    ConteoEnProceso,
    ConteoSinRenglones,
    DatoInvalido,
)
from .models import ConteoFisico, DetalleConteo

logger = logging.getLogger(__name__)

CENTESIMO = Decimal("0.01")
CANTIDAD_MAXIMA = Decimal("99999999.99")  # numeric(10,2)
RESTRICCION_UN_CONTEO_EN_PROCESO = "uq_conteo_en_proceso"

CANTIDAD_NO_ES_NUMERO = "La cantidad debe ser un número."
CANTIDAD_CON_DECIMALES = "La cantidad debe tener máximo 2 decimales."
CANTIDAD_DEMASIADO_GRANDE = f"La cantidad no puede pasar de {CANTIDAD_MAXIMA} dosis."


def _validar_periodo(periodo_inicio, periodo_fin) -> None:
    """Las 2 fechas son de calendario (date, no datetime) y el fin no es anterior al inicio."""
    for campo, valor, nombre in (
        ("periodo_inicio", periodo_inicio, "inicio"),
        ("periodo_fin", periodo_fin, "fin"),
    ):
        # datetime es una subclase de date: se rechaza aparte (ADR-0010, fechas de calendario)
        if not isinstance(valor, date) or isinstance(valor, datetime):
            raise DatoInvalido(campo, f"Indica la fecha de {nombre} del período.")
    if periodo_fin < periodo_inicio:
        raise DatoInvalido("periodo_fin", "La fecha de fin no puede ser anterior a la de inicio.")


def _validar_cantidad_fisica(cantidad) -> Decimal:
    """Como _validar_cantidad de TK-02, pero el 0 sí vale: confirma que no queda nada.

    Acepta texto, int y Decimal; rechaza float y bool. Cada causa tiene su mensaje.
    """
    if isinstance(cantidad, (bool, float)):
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO)
    try:
        valor = Decimal(str(cantidad))
    except InvalidOperation as exc:
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO) from exc
    if not valor.is_finite():
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO)
    if valor < 0:
        raise CantidadInvalida()
    if valor > CANTIDAD_MAXIMA:  # antes de quantize, que fallaría con un valor enorme
        raise CantidadInvalida(CANTIDAD_DEMASIADO_GRANDE)
    if valor != valor.quantize(CENTESIMO):
        raise CantidadInvalida(CANTIDAD_CON_DECIMALES)
    return valor


def _limpiar_nota(nota: str | None) -> str | None:
    """Recorta la nota; vacía o solo con espacios se guarda como NULL."""
    return (nota or "").strip() or None


def _primero(consulta: QuerySet):
    """El primer resultado de la consulta, o None, sin agregarle ORDER BY.

    .first() agregaría ORDER BY id a una consulta sin orden, y el planificador podría preferir
    la llave primaria al índice único que la atiende (design, decisión 4). Cada consulta de
    aquí filtra por una llave única, así que trae a lo sumo una fila.
    """
    return next(iter(consulta[:1]), None)


def _conteo_en_proceso(entidad: Entidad) -> int | None:
    """Id del conteo EN_PROCESO de la Entidad, o None. Consulta nueva cada vez.

    Sin ORDER BY, para que la atienda uq_conteo_en_proceso (entidad_id WHERE EN_PROCESO).
    """
    return _primero(
        ConteoFisico.objects.filter(
            entidad=entidad, estado=ConteoFisico.Estado.EN_PROCESO
        ).values_list("pk", flat=True)
    )


def _bloquear_conteo(conteo: ConteoFisico) -> ConteoFisico:
    """Relee el conteo y bloquea su fila (FOR NO KEY UPDATE) hasta el fin de la transacción.

    Si otra transacción lo está cerrando o capturando, espera; al seguir, lee su estado ya
    confirmado. Debe llamarse dentro de una transacción (la abren las funciones públicas).
    """
    return ConteoFisico.objects.select_for_update(no_key=True).get(pk=conteo.pk)


def _saldo_registrado(entidad_id: int, medicamento: Medicamento) -> Decimal | None:
    """La foto: el saldo confirmado de la Entidad en este instante, o None si no hay fila."""
    return _primero(
        Existencia.objects.filter(entidad_id=entidad_id, medicamento=medicamento).values_list(
            "saldo", flat=True
        )
    )


def _restriccion_violada(exc: IntegrityError) -> str | None:
    """Nombre de la restricción que violó el INSERT, según el diagnóstico de psycopg."""
    return getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None)


def _registrar_evento(evento: str, **datos) -> None:
    """Registra el evento al confirmar la transacción, solo con identificadores (LFPDPPP)."""
    transaction.on_commit(lambda: logger.info(evento, extra=datos))


@transaction.atomic
def iniciar_conteo(
    *,
    usuario: Usuario,
    entidad: Entidad,
    periodo_inicio: date,
    periodo_fin: date,
    nota: str = "",
) -> ConteoFisico:
    """Inicia un conteo EN_PROCESO de una Entidad (un residente o el Hogar) para un período.

    Reglas: las 2 fechas son de calendario (date, no datetime) y el fin no puede ser anterior
    al inicio (un período de un día sí vale). La Entidad puede estar inactiva: se cuenta a un
    egresado para cuadrar sus sobrantes antes de cederlos o darlos de baja. Solo puede haber un
    conteo EN_PROCESO por Entidad: lo valida el servicio, y uq_conteo_en_proceso es la última
    barrera ante 2 inicios simultáneos (su IntegrityError se traduce también a
    ConteoEnProceso; cualquier otro se relanza). No crea renglones: los pendientes los calcula
    selectors.renglones_del_conteo. La nota se recorta; vacía, se guarda como NULL.

    Lanza: DatoInvalido (campo "periodo_inicio" o "periodo_fin"); ConteoEnProceso.

    Ejemplo:
        iniciar_conteo(usuario=operador, entidad=carmen, periodo_inicio=date(2026, 10, 1),
                       periodo_fin=date(2026, 10, 31))
    """
    _validar_periodo(periodo_inicio, periodo_fin)
    abierto = _conteo_en_proceso(entidad)
    if abierto is not None:
        raise ConteoEnProceso(conteo_id=abierto, entidad=entidad)
    try:
        with transaction.atomic():  # savepoint: aísla el posible IntegrityError
            conteo = ConteoFisico.objects.create(
                entidad=entidad,
                usuario=usuario,
                periodo_inicio=periodo_inicio,
                periodo_fin=periodo_fin,
                nota=_limpiar_nota(nota),
            )
    except IntegrityError as exc:
        # Otro usuario inició un conteo de la misma Entidad entre la validación y el INSERT
        if _restriccion_violada(exc) == RESTRICCION_UN_CONTEO_EN_PROCESO:
            raise ConteoEnProceso(conteo_id=_conteo_en_proceso(entidad), entidad=entidad) from exc
        raise
    _registrar_evento(
        "conteo_iniciado", conteo_id=conteo.pk, entidad_id=entidad.pk, usuario_id=usuario.pk
    )
    return conteo


@transaction.atomic
def capturar_renglon(
    *,
    conteo: ConteoFisico,
    medicamento: Medicamento,
    cantidad_fisica: Decimal | int | str,
) -> DetalleConteo:
    """Captura (o recaptura) cuántas dosis hay físicamente de un medicamento en el conteo.

    Reglas: la cantidad es 0 o mayor, con hasta 2 decimales. El conteo debe seguir EN_PROCESO
    según la base, no según la instancia recibida. Guarda la foto del saldo registrado en este
    momento (cantidad_sistema; 0 si la Entidad no tiene fila de saldo de ese medicamento), y la
    base calcula la diferencia. Recapturar sobrescribe el renglón y vuelve a tomar la foto. Un
    medicamento sin existencia registrada de la Entidad (encontrado en el anaquel sin estar
    registrado) solo se agrega si está activo en el catálogo. No toca Existencias.

    Lanza: CantidadInvalida (campo "cantidad_fisica"); ConteoCerrado; DatoInvalido (campo
    "medicamento", si es nuevo en el conteo, no tiene existencia y está dado de baja).

    Ejemplo:
        capturar_renglon(conteo=conteo_2, medicamento=losartan, cantidad_fisica="18")
        # renglón con 18 contadas, 20 registradas y diferencia -2
    """
    cantidad = _validar_cantidad_fisica(cantidad_fisica)
    conteo = _bloquear_conteo(conteo)
    if conteo.estado == ConteoFisico.Estado.CERRADO:
        raise ConteoCerrado(conteo_id=conteo.pk)

    renglon = _primero(DetalleConteo.objects.filter(conteo=conteo, medicamento=medicamento))
    foto = _saldo_registrado(conteo.entidad_id, medicamento)
    if renglon is None and foto is None:
        if not Medicamento.objects.filter(pk=medicamento.pk, activo=True).exists():
            raise DatoInvalido("medicamento", "El medicamento está dado de baja del catálogo.")
    foto = Decimal("0") if foto is None else foto

    if renglon is None:
        renglon = DetalleConteo.objects.create(
            conteo=conteo, medicamento=medicamento, cantidad_fisica=cantidad, cantidad_sistema=foto
        )
    else:
        renglon.cantidad_fisica = cantidad
        renglon.cantidad_sistema = foto
        renglon.save(update_fields=["cantidad_fisica", "cantidad_sistema"])
    # diferencia la calcula PostgreSQL (GeneratedField): se relee para devolverla al día
    renglon.refresh_from_db(fields=["diferencia"])
    _registrar_evento("renglon_capturado", conteo_id=conteo.pk, medicamento_id=medicamento.pk)
    return renglon


@transaction.atomic
def cerrar_conteo(*, conteo: ConteoFisico) -> ConteoFisico:
    """Cierra un conteo EN_PROCESO con la fecha y hora de cierre. Después ya no se modifica.

    Reglas: el conteo debe seguir EN_PROCESO según la base y tener al menos un renglón. No
    exige que las diferencias estén resueltas: el conteo es la evidencia de lo que se encontró,
    y los movimientos de TK-02, de cómo se resolvió (ADR-0015). No toca Existencias. Bloquea la
    fila del conteo antes de validar: 2 cierres simultáneos dan uno bien y un ConteoCerrado, y
    un cierre que llega durante una captura la espera y cuenta su renglón. La hora de cierre es
    la de la base (Now()), no la de Python.

    Lanza: ConteoCerrado; ConteoSinRenglones.

    Ejemplo:
        cerrar_conteo(conteo=conteo_2)   # estado CERRADO y cerrado_en con la hora de la base
    """
    conteo = _bloquear_conteo(conteo)
    if conteo.estado == ConteoFisico.Estado.CERRADO:
        raise ConteoCerrado(conteo_id=conteo.pk)
    if not conteo.detalles.exists():
        raise ConteoSinRenglones()
    conteo.estado = ConteoFisico.Estado.CERRADO
    conteo.cerrado_en = Now()
    conteo.save(update_fields=["estado", "cerrado_en"])
    conteo.refresh_from_db(fields=["cerrado_en"])  # Now() es una expresión: se lee el valor
    _registrar_evento("conteo_cerrado", conteo_id=conteo.pk)
    return conteo
