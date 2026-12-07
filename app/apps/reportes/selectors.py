"""Reporte mensual de Movimientos y saldos (TK-08, HU-04; punto de integración 13).

Lo usan la API (TK-08) y la pantalla (TK-09). Solo lee: no escribe ni bloquea (ADR-0011).
"""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db import connection
from django.utils import timezone

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.expresiones import sin_acentos
from apps.inventario.selectors import inicio_del_dia

from .exceptions import EntidadNoExiste, MesNoComienza

# Una sola consulta, para que todas las cifras salgan del mismo instante: con 2, un Movimiento
# confirmado entre ellas descuadraría el reporte (READ COMMITTED da una foto por sentencia).
#
# El saldo se calcula hacia atrás: la Existencia de hoy menos lo que pasó después. Así el reporte
# del mes anterior lee 1 o 2 meses de Movimientos, no toda la historia (guía, decisión 1).
#
# - lado: los Movimientos desde el inicio del mes hasta hoy, una fila por Entidad que tocan (una
#   Transferencia da 2). efecto es lo que suma (+) o resta (-) a esa Entidad.
# - corregidos: los originales corregidos después del mes; vacío si el mes es el de hoy. Busca solo
#   por fecha, así que encuentra cada corrección por un índice (el planificador elige cuál).
# - Toda Existencia con Movimientos tiene su fila (_bloquear_saldos la crea), así que basta partir
#   de existencia. Se omite lo que no tuvo saldo ni Movimientos en el mes.
CONSULTA = """
WITH lado AS (
    SELECT id, entidad_destino_id AS entidad_id, medicamento_id, tipo, motivo_baja_id,
           corrige_a_id, cantidad, cantidad AS efecto, fecha_hora < %(fin)s AS del_mes
      FROM movimiento
     WHERE fecha_hora >= %(inicio)s AND entidad_destino_id IS NOT NULL
       AND (%(entidad)s::bigint IS NULL OR entidad_destino_id = %(entidad)s)
    UNION ALL
    SELECT id, entidad_origen_id, medicamento_id, tipo, motivo_baja_id,
           corrige_a_id, cantidad, -cantidad, fecha_hora < %(fin)s
      FROM movimiento
     WHERE fecha_hora >= %(inicio)s AND entidad_origen_id IS NOT NULL
       AND (%(entidad)s::bigint IS NULL OR entidad_origen_id = %(entidad)s)
),
corregidos AS (
    SELECT corrige_a_id FROM movimiento correccion
     WHERE %(cerrado)s AND fecha_hora >= %(fin)s AND corrige_a_id IS NOT NULL
),
suma AS (
    SELECT entidad_id, medicamento_id,
           sum(efecto) AS desde_inicio,
           sum(efecto) FILTER (WHERE NOT del_mes) AS despues,
           bool_or(del_mes) AS con_movimientos,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'ENTRADA') AS entradas,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'TRANSFERENCIA' AND efecto > 0)
               AS recibidas,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'TRANSFERENCIA' AND efecto < 0)
               AS enviadas,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'BAJA') AS bajas,
           bool_or(del_mes AND corrige_a_id IS NOT NULL) AS incluye,
           bool_or(del_mes AND id IN (SELECT corrige_a_id FROM corregidos)) AS posteriores
      FROM lado
     GROUP BY entidad_id, medicamento_id
),
motivo AS (
    SELECT entidad_id, medicamento_id, array_agg(clave ORDER BY clave) AS claves,
           array_agg(total ORDER BY clave) AS totales
      FROM (SELECT lado.entidad_id, lado.medicamento_id, mb.clave, sum(lado.cantidad) AS total
              FROM lado JOIN motivo_baja mb ON mb.id = lado.motivo_baja_id
             WHERE lado.del_mes
             GROUP BY lado.entidad_id, lado.medicamento_id, mb.clave) por_clave
     GROUP BY entidad_id, medicamento_id
)
SELECT e.entidad_id, e.medicamento_id,
       e.saldo - coalesce(s.desde_inicio, 0),
       coalesce(s.entradas, 0), coalesce(s.recibidas, 0), coalesce(s.enviadas, 0),
       coalesce(s.bajas, 0), m.claves, m.totales,
       e.saldo - coalesce(s.despues, 0),
       coalesce(s.incluye, false), coalesce(s.posteriores, false)
  FROM existencia e
  LEFT JOIN suma s ON s.entidad_id = e.entidad_id AND s.medicamento_id = e.medicamento_id
  LEFT JOIN motivo m ON m.entidad_id = e.entidad_id AND m.medicamento_id = e.medicamento_id
 WHERE (%(entidad)s::bigint IS NULL OR e.entidad_id = %(entidad)s)
   AND (coalesce(s.con_movimientos, false) OR e.saldo <> coalesce(s.desde_inicio, 0))
"""


@dataclass(frozen=True)
class RenglonDelReporte:
    """LineaReporte de openapi.yaml. Siempre: saldo_inicial + entradas + transferencias_recibidas
    - transferencias_enviadas - bajas = saldo_final."""

    medicamento: Medicamento
    saldo_inicial: Decimal
    entradas: Decimal
    transferencias_recibidas: Decimal
    transferencias_enviadas: Decimal
    bajas: Decimal
    bajas_por_motivo: dict[str, Decimal]
    saldo_final: Decimal
    incluye_correcciones: bool
    correcciones_posteriores: bool


@dataclass(frozen=True)
class EntidadDelReporte:
    entidad: Entidad
    medicamentos: list[RenglonDelReporte]


@dataclass(frozen=True)
class ReporteMensual:
    """ReporteMensual de openapi.yaml, más en_curso y las 2 leyendas del encabezado (TK-09)."""

    anio: int
    mes: int
    desde: date
    hasta: date
    generado_en: datetime
    en_curso: bool
    entidades: list[EntidadDelReporte]

    @property
    def incluye_correcciones(self) -> bool:
        return any(r.incluye_correcciones for e in self.entidades for r in e.medicamentos)

    @property
    def correcciones_posteriores(self) -> bool:
        return any(r.correcciones_posteriores for e in self.entidades for r in e.medicamentos)


def reporte_mensual(
    *, anio: int, mes: int, entidad_id: int | None = None, hoy: date | None = None
) -> ReporteMensual:
    """Saldos y Movimientos de un mes, por Entidad y Medicamento (HU-04).

    - El mes se mide en la hora del hogar: una baja de las 23:30 del 30 de septiembre es de
      septiembre, aunque en UTC ya sea 1 de octubre.
    - Aparecen las Existencias con saldo o Movimientos en el mes, también las de Residentes
      egresados y las de Medicamentos dados de baja. Orden de HU-02: el Hogar, los Residentes por
      apellido, y sus Medicamentos por nombre.
    - hoy (por omisión, la fecha actual en la hora del hogar) solo decide qué mes está en curso y
      cuál no comienza. En el mes de hoy no se buscan correcciones posteriores. generado_en es
      siempre la hora real.
    - anio y mes llegan ya validados (mes de 1 a 12): los valida la API o el formulario.

    Lanza: MesNoComienza; EntidadNoExiste.

    Ejemplo, con el mock: reporte_mensual(anio=2026, mes=9, entidad_id=101) -> María,
    Atorvastatina 0 + 30 - 29 = 1 y Metformina 0 + 60 - 58 = 2.
    """
    if hoy is None:
        hoy = timezone.localdate(timezone=timezone.get_default_timezone())
    desde = date(anio, mes, 1)
    hasta = date(anio, mes, monthrange(anio, mes)[1])
    if desde > hoy:
        raise MesNoComienza()
    if entidad_id is not None and not Entidad.objects.filter(pk=entidad_id).exists():
        raise EntidadNoExiste(entidad_id)

    en_curso = hoy <= hasta
    generado_en = timezone.now()
    with connection.cursor() as cursor:
        cursor.execute(
            CONSULTA,
            {
                "inicio": inicio_del_dia(desde),
                "fin": inicio_del_dia(hasta + timedelta(days=1)),
                "entidad": entidad_id,
                "cerrado": not en_curso,
            },
        )
        filas = cursor.fetchall()
    return ReporteMensual(
        anio=anio,
        mes=mes,
        desde=desde,
        hasta=hasta,
        generado_en=generado_en,
        en_curso=en_curso,
        entidades=_por_entidad(filas),
    )


def _por_entidad(filas: list[tuple]) -> list[EntidadDelReporte]:
    """Agrupa y ordena las filas de CONSULTA con 2 consultas más, sean cuantas sean."""
    cifras = {(fila[0], fila[1]): fila[2:] for fila in filas}
    entidades = (
        Entidad.objects.filter(pk__in={entidad for entidad, _ in cifras})
        .select_related("residente")
        .order_by(
            "tipo",  # "HOGAR" < "RESIDENTE": el mismo orden que buscar_existencias
            sin_acentos("residente__primer_apellido"),
            sin_acentos("residente__primer_nombre"),
            sin_acentos("residente__segundo_apellido"),
            sin_acentos("residente__segundo_nombre"),
            "id",
        )
    )
    medicamentos = list(
        Medicamento.objects.filter(pk__in={medicamento for _, medicamento in cifras})
        .select_related("presentacion")
        .order_by(sin_acentos("nombre_comercial"), "concentracion", "id")
    )
    return [
        EntidadDelReporte(
            entidad=entidad,
            medicamentos=[
                _renglon(medicamento, cifras[entidad.pk, medicamento.pk])
                for medicamento in medicamentos
                if (entidad.pk, medicamento.pk) in cifras
            ],
        )
        for entidad in entidades
    ]


def _renglon(medicamento: Medicamento, cifras: tuple) -> RenglonDelReporte:
    inicial, entradas, recibidas, enviadas, bajas, claves, totales, final, incluye, post = cifras
    return RenglonDelReporte(
        medicamento=medicamento,
        saldo_inicial=inicial,
        entradas=entradas,
        transferencias_recibidas=recibidas,
        transferencias_enviadas=enviadas,
        bajas=bajas,
        bajas_por_motivo=dict(zip(claves or [], totales or [], strict=True)),
        saldo_final=final,
        incluye_correcciones=incluye,
        correcciones_posteriores=post,
    )
