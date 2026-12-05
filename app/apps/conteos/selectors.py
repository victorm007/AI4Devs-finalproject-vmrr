"""Lecturas del conteo físico para las pantallas (TK-07) y la API V2 (readme, sección 3.3).

renglones_del_conteo es la consulta 2a más los pendientes; listar_conteos usa
ix_conteo_entidad_periodo; movimientos_del_conteo (TK-07, parte 2) da los Movimientos que ya
resolvieron una diferencia ("Ya registrado"), cada uno como una Resolucion con su tipo y su
cantidad (revisión de d54807e, M3). Ninguna escribe.

Desde TK-11, un conteo CERRADO lista también lo que nadie contó, con lo registrado al cerrar
(consulta 2d).
"""

from dataclasses import dataclass
from decimal import Decimal

from django.db.models import (
    Case,
    Count,
    DecimalField,
    Exists,
    F,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Sum,
    When,
)

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.expresiones import normalizar
from apps.inventario.models import Movimiento

from .models import ConteoFisico, DetalleConteo


@dataclass(frozen=True)
class Renglon:
    """Un renglón del conteo. Hay 3 clases:

    - Capturado: lo contado, lo registrado (la foto, al contar) y la diferencia.
    - Pendiente (conteo EN_PROCESO, aún sin contar): sin cantidades (conteo a ciegas, HU-03).
    - No contado (conteo CERRADO, nadie lo contó; TK-11): sin lo contado ni la diferencia, y con
      lo registrado al cerrar en cantidad_sistema (HU-05). No es una foto: se calcula con los
      Movimientos, que son inmutables (decisión 1 de la guía de TK-11).
    """

    medicamento: Medicamento
    cantidad_fisica: Decimal | None = None
    cantidad_sistema: Decimal | None = None
    diferencia: Decimal | None = None
    no_contado: bool = False

    @property
    def pendiente(self) -> bool:
        return self.cantidad_fisica is None and not self.no_contado


def _orden(renglon: Renglon) -> tuple:
    m = renglon.medicamento
    return (normalizar(m.nombre_comercial), m.concentracion, m.pk)


def _registrado_al_cerrar(*, conteo: ConteoFisico, sin: list[int]) -> dict[int, Decimal]:
    """Lo registrado de cada Medicamento de la Entidad al cerrar el conteo (consulta 2d).

    Es la suma de los Movimientos de la Entidad con fecha_hora hasta cerrado_en, incluido: lo que
    llega (Entradas y Transferencias recibidas) suma, y lo que sale (Bajas y Transferencias
    enviadas) resta. Solo salen los Medicamentos con algún Movimiento hasta entonces, también si
    suman 0, sin los que tienen renglón en el conteo y sin los de sin (los pendientes ya
    listados). Un Medicamento que llegó después del cierre no sale (HU-05).

    El cierre y lo capturado se leen en la misma consulta y con el estado de la base: si el
    conteo no está CERRADO, la subconsulta no da fila, fecha_hora <= NULL no es verdadero y el
    resultado es {}. Así, la captura a ciegas no puede recibir lo registrado, y un renglón
    capturado nunca sale como no contado, aunque se haya guardado después de leer los capturados
    (revisión de a7523cc, M2). Una consulta. Los índices de Entidad de la consulta 2c (sección
    3.3 del readme) le sirven, pero con el año sintético de los tests lentos de TK-08 (y
    ANALYZE) el plan medido usa brin_movimiento_fecha: en proceso no lee ningún Movimiento
    (fecha_hora <= NULL, 0.1 ms) y cerrado al final del año tarda 19 ms. Es el plan medido, no
    una garantía: con otros datos el planificador puede elegir un índice de Entidad, que también
    es barato (medido el 4 de diciembre de 2026; revisión de 54fc045, detalle 2).

    Ejemplo, con el mock y el conteo 2 cerrado sin contar Losartán ni Tempra:
        _registrado_al_cerrar(conteo=conteo_2, sin=[])
        # {2: Decimal("20.00"), 7: Decimal("0.00")}
    """
    entidad = conteo.entidad_id
    cierre = ConteoFisico.objects.filter(pk=conteo.pk, estado=ConteoFisico.Estado.CERRADO).values(
        "cerrado_en"
    )
    contado = DetalleConteo.objects.filter(
        conteo_id=conteo.pk, medicamento_id=OuterRef("medicamento_id")
    )
    filas = (
        Movimiento.objects.filter(
            ~Exists(contado),
            Q(entidad_origen_id=entidad) | Q(entidad_destino_id=entidad),
            fecha_hora__lte=Subquery(cierre),
        )
        .exclude(medicamento_id__in=sin)
        .order_by()
        .values("medicamento_id")
        .annotate(
            registrado=Sum(
                Case(
                    When(entidad_destino_id=entidad, then=F("cantidad")),
                    default=-F("cantidad"),
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            )
        )
        .values_list("medicamento_id", "registrado")
    )
    return dict(filas)


def renglones_del_conteo(*, conteo: ConteoFisico) -> list[Renglon]:
    """Los renglones capturados y, según el estado del conteo en la base, los pendientes o los
    no contados.

    - EN_PROCESO: los pendientes, los medicamentos con fila de saldo de la Entidad (incluidos los
      agotados, saldo 0) que aún no tienen renglón. No llevan lo registrado: ni siquiera se lee
      (conteo a ciegas).
    - CERRADO (TK-11, HU-05): los no contados, los medicamentos sin renglón con Movimientos de la
      Entidad hasta cerrado_en, con lo registrado al cerrar (_registrado_al_cerrar). Lo que llegó
      después del cierre no sale.

    El estado lo decide la base, no la instancia que recibe (revisión de TK-06, menor 3): la
    consulta de los pendientes lleva un Exists del conteo EN_PROCESO, y la de lo no contado, una
    subconsulta del cierre del conteo CERRADO. Una instancia leída antes de un cierre muestra lo
    no contado, y nunca pendientes con lo registrado. Usa solo conteo.pk y conteo.entidad_id, sin
    releer el conteo. Ordenados por nombre sin acentos, concentración e id. 3 consultas, y 4 si
    hay algo no contado: sin N+1.

    Si otro usuario captura o cierra entre una consulta y otra, la respuesta puede quedarse corta,
    pero nunca miente: un Medicamento ya listado como pendiente no se repite como no contado, y
    uno capturado después de leer los capturados no sale como no contado (la consulta de lo no
    contado excluye lo capturado en la base), aunque falte en esta respuesta. La siguiente
    petición lo corrige (como la decisión 4 de TK-07).

    Ejemplo, con el mock:
        renglones_del_conteo(conteo=conteo_2)
        # Aspirina Protect 58/58/0, Losartán (pendiente), Omeprazol 58/59/-1,
        # Paracetamol 80/80/0, Tempra (pendiente)
        # Cerrado sin contar Losartán ni Tempra: Losartán (no contado, 20 registradas) y Tempra
        # (no contado, 0)
    """
    capturados = [
        Renglon(
            medicamento=d.medicamento,
            cantidad_fisica=d.cantidad_fisica,
            cantidad_sistema=d.cantidad_sistema,
            diferencia=d.diferencia,
        )
        for d in DetalleConteo.objects.filter(conteo=conteo).select_related(
            "medicamento__presentacion"
        )
    ]
    en_proceso = Exists(
        ConteoFisico.objects.filter(pk=conteo.pk, estado=ConteoFisico.Estado.EN_PROCESO)
    )
    pendientes = [
        Renglon(medicamento=m)
        for m in Medicamento.objects.filter(en_proceso, existencias__entidad_id=conteo.entidad_id)
        .exclude(pk__in=[r.medicamento.pk for r in capturados])
        .select_related("presentacion")
    ]
    registrado = _registrado_al_cerrar(conteo=conteo, sin=[r.medicamento.pk for r in pendientes])
    no_contados = []
    if registrado:  # solo con el conteo CERRADO y algo sin contar: no hay consulta de más
        no_contados = [
            Renglon(medicamento=m, cantidad_sistema=registrado[m.pk], no_contado=True)
            for m in Medicamento.objects.filter(pk__in=registrado).select_related("presentacion")
        ]
    return sorted(capturados + pendientes + no_contados, key=_orden)


def listar_conteos(
    *, entidad: Entidad | None = None, estado: str | None = None
) -> QuerySet[ConteoFisico]:
    """Conteos del período más reciente al más antiguo, filtrados por Entidad y estado.

    Cada conteo trae su Entidad con su Residente y su usuario (sin N+1), y 2 anotaciones:
    renglones (cuántos se capturaron) y con_diferencia (cuántos no cuadran). El -id desempata
    2 conteos con el mismo fin de período. Con entidad, PostgreSQL usa
    ix_conteo_entidad_periodo (entidad_id, periodo_fin DESC).

    Ejemplo, con el mock:
        listar_conteos()                        # conteo 2 (Hogar), conteo 1 (María)
        listar_conteos(estado="CERRADO")        # conteo 1
    """
    conteos = ConteoFisico.objects.select_related("entidad__residente", "usuario").annotate(
        renglones=Count("detalles"),
        con_diferencia=Count("detalles", filter=~Q(detalles__diferencia=0)),
    )
    if entidad is not None:
        conteos = conteos.filter(entidad=entidad)
    if estado:
        conteos = conteos.filter(estado=estado)
    return conteos.order_by("-periodo_fin", "-id")


@dataclass(frozen=True)
class Resolucion:
    """Un Movimiento que resuelve una diferencia del conteo: su id, su tipo y su cantidad."""

    movimiento_id: int
    tipo: str  # Movimiento.Tipo: BAJA (resuelve un faltante) o ENTRADA (un sobrante)
    cantidad: Decimal


def movimientos_del_conteo(*, conteo: ConteoFisico) -> dict[int, list[Resolucion]]:
    """Los Movimientos que resuelven diferencias del conteo, por Medicamento.

    Solo los que pueden resolver una diferencia de la Entidad: las Bajas con origen en ella (un
    faltante) y las Entradas con destino en ella (un sobrante). Una Transferencia no cuenta,
    aunque lleve la nota (revisión de d54807e, M3). Llevan la nota que pone url_para_resolver
    ("Diferencia del conteo #2"), registrados desde que se inició el conteo y sin corregir. Uno
    corregido no cuenta: su corrección (con la nota "Corrige el movimiento N" de
    services.corregir) lo anula, y la diferencia vuelve a estar sin resolver (revisión de
    5e7d800, m4). Es una ayuda: si el usuario cambió la nota en el formulario, el Movimiento no
    aparece aquí, pero sí en el historial. Cuál de los 2 tipos resuelve cada renglón lo elige la
    pantalla por el signo de la diferencia (views.ConteoMixin.fila). Una consulta, por los
    índices de Entidad de la consulta c (sin N+1), ordenada por id. El texto de la nota es el de
    nota_de_resolucion (templatetags/conteos_extras.py).

    Ejemplo, con el mock y una baja de 1 Omeprazol del Hogar con esa nota:
        movimientos_del_conteo(conteo=conteo_2)
        # {5: [Resolucion(movimiento_id=29, tipo="BAJA", cantidad=Decimal("1.00"))]}
        # tras corregir la 29: {}
    """
    filas = (
        Movimiento.objects.filter(
            Q(tipo=Movimiento.Tipo.BAJA, entidad_origen_id=conteo.entidad_id)
            | Q(tipo=Movimiento.Tipo.ENTRADA, entidad_destino_id=conteo.entidad_id),
            nota=f"Diferencia del conteo #{conteo.pk}",
            fecha_hora__gte=conteo.creado_en,
            correcciones__isnull=True,  # corrige_a, related_name="correcciones" (TK-01)
        )
        .order_by("id")
        .values_list("medicamento_id", "id", "tipo", "cantidad")
    )
    resueltos: dict[int, list[Resolucion]] = {}
    for medicamento_id, movimiento_id, tipo, cantidad in filas:
        resueltos.setdefault(medicamento_id, []).append(
            Resolucion(movimiento_id=movimiento_id, tipo=tipo, cantidad=cantidad)
        )
    return resueltos
