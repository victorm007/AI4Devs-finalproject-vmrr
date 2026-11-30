"""Consultas de lectura del inventario. Las reutilizan las pantallas (TK-03 y TK-04) y la API
(TK-05).

Solo leen: la única vía de escritura de existencia y movimiento es services.py (ADR-0011).
Nunca bloquean movimiento con select_for_update: app_user no tiene UPDATE (ADR-0006).
"""

import unicodedata

from django.db.models import Exists, OuterRef, Q, QuerySet

from apps.catalogo.models import Medicamento, MedicamentoPrincipioActivo
from apps.entidades.models import Entidad
from apps.expresiones import sin_acentos

from .models import Existencia, Movimiento


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, igual que f_unaccent(lower(...)) en PostgreSQL.

    Ejemplo: normalizar("Losartán") -> "losartan". El término queda como un literal constante
    en el LIKE, que el planificador empareja con los índices trigram (design, decisión 2).
    """
    descompuesto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def _medicamentos_por_nombre(texto: str) -> QuerySet:
    """Ids de los Medicamentos vigentes cuyo nombre comercial contiene el texto.

    filter(activo=True) es necesario para que se use ix_medicamento_nombre_trgm, que es parcial
    (WHERE activo).
    """
    return (
        Medicamento.objects.filter(activo=True)
        .annotate(nombre_sin_acentos=sin_acentos("nombre_comercial"))
        .filter(nombre_sin_acentos__contains=texto)
        .values("id")
    )


def _medicamentos_por_principio_activo(texto: str) -> QuerySet:
    """Ids de los Medicamentos vigentes con un principio activo cuyo nombre contiene el texto.

    La búsqueda en principio_activo usa ix_principio_activo_trgm.
    """
    return (
        MedicamentoPrincipioActivo.objects.filter(medicamento__activo=True)
        .annotate(nombre_sin_acentos=sin_acentos("principio_activo__nombre"))
        .filter(nombre_sin_acentos__contains=texto)
        .values("medicamento_id")
    )


def buscar_existencias(
    *,
    entidad=None,
    medicamento=None,
    principio_activo=None,
    q: str | None = None,
    incluir_sin_saldo: bool = False,
) -> QuerySet[Existencia]:
    """Existencias filtradas: el Hogar primero y después los residentes por apellido y nombre.

    Ejemplo: buscar_existencias(q="losartan") -> Hogar · Losartán 20, José Luis · Cozaar 32,
    José Luis · Losartán 10. Los argumentos son los campos de FiltroExistenciasForm, así que
    la vista llama a buscar_existencias(**form.cleaned_data).

    - q busca en el nombre comercial y en los principios activos, sin mayúsculas ni acentos:
      medicamento_id IN (rama por nombre UNION rama por principio activo), cada rama con
      f_unaccent(lower(...)) para que use su índice trigram (ADR-0017, sección 3.3).
    - Solo Medicamentos del catálogo vigente y, salvo incluir_sin_saldo, saldos mayores a 0.
    - Un filtro en None (o q vacío) no filtra.
    """
    existencias = Existencia.objects.select_related(
        "entidad", "entidad__residente", "medicamento", "medicamento__presentacion"
    ).filter(medicamento__activo=True)

    if not incluir_sin_saldo:
        existencias = existencias.filter(saldo__gt=0)
    if entidad is not None:
        existencias = existencias.filter(entidad=entidad)
    if medicamento is not None:
        existencias = existencias.filter(medicamento=medicamento)
    if principio_activo is not None:
        # uq_mpa_medicamento_principio: un solo renglón por Medicamento, sin duplicados
        existencias = existencias.filter(medicamento__principios_activos=principio_activo)
    if q:
        texto = normalizar(q)
        coincidencias = _medicamentos_por_nombre(texto).union(
            _medicamentos_por_principio_activo(texto)
        )
        existencias = existencias.filter(medicamento_id__in=coincidencias)

    # Orden por la expresión sin acentos (design, decisión 3): con la intercalación por bytes
    # de postgres:17-alpine, la columna cruda pondría "Álvarez" después de "Torres". Los
    # segundos apellido y nombre y la entidad_id desempatan a los homónimos, para que los
    # renglones de cada Entidad vayan juntos (revisión de TK-03, M1; un segundo nombre o
    # apellido NULL va al final). El id al final hace estable la paginación.
    return existencias.order_by(
        "entidad__tipo",  # "HOGAR" < "RESIDENTE": el Hogar va primero
        sin_acentos("entidad__residente__primer_apellido"),
        sin_acentos("entidad__residente__primer_nombre"),
        sin_acentos("entidad__residente__segundo_apellido"),
        sin_acentos("entidad__residente__segundo_nombre"),
        "entidad_id",
        sin_acentos("medicamento__nombre_comercial"),
        "medicamento__concentracion",
        "id",
    )


def movimientos_con_detalle() -> QuerySet[Movimiento]:
    """Movimientos con todo lo que muestra el historial, sin N+1, y la marca tiene_correccion.

    tiene_correccion es True si otro Movimiento lo corrige (su corrige_a apunta a él). Lo usan
    el historial y la confirmación de la corrección (TK-04).
    """
    return Movimiento.objects.select_related(
        "medicamento__presentacion",
        "entidad_origen__residente",
        "entidad_destino__residente",
        "motivo_baja",
        "usuario",
    ).annotate(tiene_correccion=Exists(Movimiento.objects.filter(corrige_a=OuterRef("pk"))))


def historial_movimientos(
    *, entidad: Entidad, medicamento: Medicamento | None = None
) -> QuerySet[Movimiento]:
    """Movimientos en los que la Entidad es origen o destino, del más reciente al más antiguo.

    Punto de integración 17 (TK-07 lo reutiliza para los movimientos del período de un renglón
    del conteo). El OR de origen y destino lo resuelve PostgreSQL con
    ix_movimiento_origen_med_fecha e ix_movimiento_dest_med_fecha (BitmapOr; consulta c de la
    sección 3.3, ADR-0018). El -id desempata 2 Movimientos con la misma hora, para que la
    paginación sea estable.

    Ejemplo, con el mock:
        historial_movimientos(entidad=maria)  # 24, 23, 22, 16, 15, 6, 5 (ids)
        historial_movimientos(entidad=maria, medicamento=metformina)  # 24, 23, 22, 15, 5
    """
    movimientos = movimientos_con_detalle().filter(
        Q(entidad_origen=entidad) | Q(entidad_destino=entidad)
    )
    if medicamento is not None:
        movimientos = movimientos.filter(medicamento=medicamento)
    return movimientos.order_by("-fecha_hora", "-id")
