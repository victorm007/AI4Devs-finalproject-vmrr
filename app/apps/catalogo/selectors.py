"""Consultas de lectura del catálogo. Las reutilizan inventario (TK-03) y la API (TK-10).

Solo leen. Este módulo no importa de apps.inventario: inventario.selectors importa de aquí, y los
2 se importarían uno al otro.
"""

from django.db.models import Prefetch, QuerySet

from apps.expresiones import normalizar, sin_acentos

from .models import Medicamento, MedicamentoPrincipioActivo, PrincipioActivo


def _por_nombre(texto: str, *, activo: bool) -> QuerySet:
    """Ids de los Medicamentos cuyo nombre comercial contiene el texto.

    El filtro por activo no es redundante: ix_medicamento_nombre_trgm es parcial (WHERE activo), y
    sin él PostgreSQL no puede usarlo. Los resultados no cambian, así que un test de resultados no
    lo detecta (guía de TK-10, sección 0.4).
    """
    return (
        Medicamento.objects.filter(activo=activo)
        .annotate(nombre_sin_acentos=sin_acentos("nombre_comercial"))
        .filter(nombre_sin_acentos__contains=texto)
        .values("id")
    )


def _por_principio_activo(texto: str, *, activo: bool) -> QuerySet:
    """Ids de los Medicamentos con un principio activo cuyo nombre contiene el texto.

    La búsqueda en principio_activo usa ix_principio_activo_trgm.
    """
    return (
        MedicamentoPrincipioActivo.objects.filter(medicamento__activo=activo)
        .annotate(nombre_sin_acentos=sin_acentos("principio_activo__nombre"))
        .filter(nombre_sin_acentos__contains=texto)
        .values("medicamento_id")
    )


def medicamentos_por_texto(q: str, *, activo: bool = True) -> QuerySet:
    """Ids de los Medicamentos cuyo nombre comercial o principio activo contiene q, sin mayúsculas
    ni acentos: UNION de 2 ramas, para que cada una use su índice trigram (ADR-0017).

    La única búsqueda por texto del catálogo: la usan buscar_existencias (punto de integración 9)
    y buscar_medicamentos.
    Ejemplo: medicamentos_por_texto("losartan") -> los ids de Losartán, Cozaar y Hyzaar.
    """
    texto = normalizar(q)
    return _por_nombre(texto, activo=activo).union(_por_principio_activo(texto, activo=activo))


def buscar_medicamentos(
    *,
    q: str | None = None,
    principio_activo=None,
    tipo: str | None = None,
    presentacion=None,
    activo: bool = True,
    orden: str = "nombre_comercial",
) -> QuerySet[Medicamento]:
    """Medicamentos del catálogo, con su presentación y sus principios activos.

    Ejemplo: buscar_medicamentos(q="paracetamol") -> Paracetamol y Tempra (su principio activo).

    - activo=True da los vigentes y activo=False, solo los dados de baja.
    - principio_activo y presentacion aceptan una instancia o su id.
    - orden: nombre_comercial (sin acentos) o creado_en; con "-" delante, al revés. El id al final
      hace estable la paginación: en el mock, todos tienen la misma fecha de alta.
    - Los principios activos de cada Medicamento van por id, como el ejemplo de openapi.yaml.
    - Un filtro en None (o q vacío) no filtra.
    """
    medicamentos = (
        Medicamento.objects.filter(activo=activo)
        .select_related("presentacion")
        .prefetch_related(
            Prefetch("principios_activos", queryset=PrincipioActivo.objects.order_by("id"))
        )
    )
    if tipo is not None:
        medicamentos = medicamentos.filter(tipo=tipo)
    if presentacion is not None:
        medicamentos = medicamentos.filter(presentacion=presentacion)
    if principio_activo is not None:
        # uq_mpa_medicamento_principio: un solo renglón por Medicamento, sin duplicados
        medicamentos = medicamentos.filter(principios_activos=principio_activo)
    if q:
        medicamentos = medicamentos.filter(id__in=medicamentos_por_texto(q, activo=activo))

    campos = {
        "nombre_comercial": (sin_acentos("nombre_comercial"), "concentracion", "id"),
        "creado_en": ("creado_en", "id"),
    }[orden.removeprefix("-")]
    medicamentos = medicamentos.order_by(*campos)
    return medicamentos.reverse() if orden.startswith("-") else medicamentos
