"""Paginación de la API: ?pagina=&por_pagina= (readme, sección 4.1; punto de integración 20)."""

from rest_framework import serializers
from rest_framework.pagination import BasePagination
from rest_framework.response import Response

POR_PAGINA = 20
POR_PAGINA_MAXIMO = 100
MENSAJE_PAGINA = "La página debe ser un número entero mayor que 0."
MENSAJE_POR_PAGINA = f"por_pagina debe ser un número entero de 1 a {POR_PAGINA_MAXIMO}."


class ConsultaPaginada(serializers.Serializer):
    """Los parámetros de la página. Las consultas de la API heredan de ella (TK-05, TK-10).

    Un parámetro vacío (?pagina=) toma el valor por omisión, como si no viniera.
    """

    pagina = serializers.IntegerField(
        default=1,
        min_value=1,
        error_messages={c: MENSAJE_PAGINA for c in ("invalid", "min_value", "max_string_length")},
    )
    por_pagina = serializers.IntegerField(
        default=POR_PAGINA,
        min_value=1,
        max_value=POR_PAGINA_MAXIMO,
        error_messages={
            c: MENSAJE_POR_PAGINA
            for c in ("invalid", "min_value", "max_value", "max_string_length")
        },
    )


class PaginacionHogar(BasePagination):
    """{total, pagina, por_pagina, resultados}, como Pagina de openapi.yaml.

    Lee pagina y por_pagina ya validados de view.consulta (ConsultaApiMixin), así que un
    parámetro inválido responde 400 junto con los de los filtros. Una página después de la
    última da resultados vacíos con el total, sin consultarla: el contrato no tiene 404 aquí, y
    una pagina enorme no desborda el OFFSET de PostgreSQL.

    Ejemplo: 12 Existencias, ?por_pagina=5&pagina=3 -> total 12 y los renglones 11 y 12.
    """

    def paginate_queryset(self, queryset, request, view=None):
        self.pagina = view.consulta["pagina"]
        self.por_pagina = view.consulta["por_pagina"]
        self.total = queryset.count()
        inicio = (self.pagina - 1) * self.por_pagina
        if inicio >= self.total:
            return []
        return list(queryset[inicio : inicio + self.por_pagina])

    def get_paginated_response(self, data):
        return Response(
            {
                "total": self.total,
                "pagina": self.pagina,
                "por_pagina": self.por_pagina,
                "resultados": data,
            }
        )
