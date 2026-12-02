"""Lecturas del conteo físico para las pantallas (TK-07) y la API V2 (readme, sección 3.3).

renglones_del_conteo es la consulta 2a más los pendientes; listar_conteos usa
ix_conteo_entidad_periodo; movimientos_del_conteo (TK-07, parte 2) da los Movimientos que ya
resolvieron una diferencia ("Ya registrado"), cada uno como una Resolucion con su tipo y su
cantidad (revisión de d54807e, M3). Ninguna escribe.
"""

from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Count, Exists, Q, QuerySet

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario.models import Movimiento
from apps.inventario.selectors import normalizar

from .models import ConteoFisico, DetalleConteo


@dataclass(frozen=True)
class Renglon:
    """Un renglón del conteo. Pendiente: sin cantidades (conteo a ciegas, HU-03)."""

    medicamento: Medicamento
    cantidad_fisica: Decimal | None = None
    cantidad_sistema: Decimal | None = None
    diferencia: Decimal | None = None

    @property
    def pendiente(self) -> bool:
        return self.cantidad_fisica is None


def _orden(renglon: Renglon) -> tuple:
    m = renglon.medicamento
    return (normalizar(m.nombre_comercial), m.concentracion, m.pk)


def renglones_del_conteo(*, conteo: ConteoFisico) -> list[Renglon]:
    """Los renglones capturados y, si el conteo sigue EN_PROCESO, los pendientes.

    Pendientes: los medicamentos con fila de saldo de la Entidad (incluidos los agotados, saldo
    0) que aún no tienen renglón. No llevan lo registrado: ni siquiera se lee (conteo a ciegas).
    Un conteo CERRADO muestra solo lo que se capturó: es la evidencia de lo que se encontró.
    Ordenados por nombre sin acentos, concentración e id. 2 consultas, sin N+1.

    El estado lo decide la base, no la instancia que recibe (revisión de TK-06, menor 3): la
    consulta de los pendientes lleva un Exists del conteo EN_PROCESO, así que una instancia leída
    antes de un cierre (el de otro usuario, por ejemplo) tampoco muestra pendientes. Usa solo
    conteo.pk y conteo.entidad_id, sin releer el conteo. Un conteo cerrado también hace 2
    consultas: la de los pendientes devuelve vacío.

    Ejemplo, con el mock:
        renglones_del_conteo(conteo=conteo_2)
        # Aspirina Protect 58/58/0, Losartán (pendiente), Omeprazol 58/59/-1,
        # Paracetamol 80/80/0, Tempra (pendiente)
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
    return sorted(capturados + pendientes, key=_orden)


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
