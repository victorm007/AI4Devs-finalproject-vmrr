"""Vistas de la API REST del MVP: solo GET y sin lógica (readme, sección 4.7; ADR-0019).

Cada vista valida sus parámetros con un serializer de consulta y llama a un selector. No decide
reglas de negocio, no arma SQL y no escribe (ADR-0011).
"""

from django.utils.cache import add_never_cache_headers
from rest_framework import exceptions
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalogo import selectors as selectores_del_catalogo
from apps.inventario import selectors
from apps.reportes import selectors as selectores_de_reportes
from apps.reportes.exceptions import EntidadNoExiste, MesNoComienza

from .paginacion import PaginacionHogar
from .serializers import (
    ConsultaExistencias,
    ConsultaMedicamentos,
    ConsultaReporteMensual,
    ExistenciaSerializer,
    MedicamentoSerializer,
    ReporteMensualSerializer,
)


class ConsultaApiMixin:
    """Lo común a las consultas del MVP (punto de integración 20: lo reutilizan TK-10 y TK-08).

    - Solo GET y HEAD. Cualquier otro método responde 405 antes de autenticar: con o sin
      sesión, y sin pedir el token CSRF (DRF autentica antes de mirar el método).
    - Ninguna respuesta se guarda en el navegador ni en un proxy (no-store): llevan nombres de
      Residentes, como las pantallas (ADR-0021).
    - validar_consulta valida los parámetros con consulta_class, en un solo 400 con todos los
      errores, y deja el resultado en self.consulta, que lee PaginacionHogar.
    """

    http_method_names = ["get", "head"]
    pagination_class = PaginacionHogar
    consulta_class = None

    def perform_authentication(self, request):
        if request.method.lower() not in self.http_method_names:
            raise exceptions.MethodNotAllowed(request.method)
        super().perform_authentication(request)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        add_never_cache_headers(response)
        return response

    def validar_consulta(self):
        consulta = self.consulta_class(data=self.request.query_params)
        consulta.is_valid(raise_exception=True)
        self.consulta = consulta.validated_data
        return consulta


class ExistenciasApi(ConsultaApiMixin, ListAPIView):
    """GET /api/v1/existencias (sección 4.5; casos 1 a 6 y 16 de la sección 4.6).

    Ejemplo, con el mock recién cargado (Losartán es el principio activo 2):
    ?principio_activo_id=2 -> total 3: Hogar · Losartán 20, José Luis · Cozaar 32 y
    José Luis · Losartán 10, en el orden de la pantalla (buscar_existencias, punto 9).
    """

    consulta_class = ConsultaExistencias
    serializer_class = ExistenciaSerializer

    def get_queryset(self):
        consulta = self.validar_consulta()
        return selectors.buscar_existencias(**consulta.argumentos_del_selector())


class MedicamentosApi(ConsultaApiMixin, ListAPIView):
    """GET /api/v1/medicamentos (sección 4.5; casos 7 a 11 de la sección 4.6).

    Ejemplo, con el mock: ?q=paracetamol -> total 2: Paracetamol, y Tempra por su principio activo.
    """

    consulta_class = ConsultaMedicamentos
    serializer_class = MedicamentoSerializer

    def get_queryset(self):
        consulta = self.validar_consulta()
        return selectores_del_catalogo.buscar_medicamentos(**consulta.argumentos_del_selector())


class ReporteMensualApi(ConsultaApiMixin, APIView):
    """GET /api/v1/reportes/mensual (sección 4.5; casos 12 a 15 y 17 de la sección 4.6).

    No pagina: devuelve el mes completo. Las cifras son las de reporte_mensual (punto 13), las
    mismas que mostrará la pantalla (TK-09).
    """

    consulta_class = ConsultaReporteMensual

    def get(self, request):
        consulta = self.validar_consulta()
        try:
            reporte = selectores_de_reportes.reporte_mensual(**consulta.validated_data)
        except MesNoComienza as exc:
            # max_value sale como VALOR_FUERA_DE_RANGO (errores.py)
            error = exceptions.ErrorDetail(exc.mensaje, code="max_value")
            raise exceptions.ValidationError({exc.campo: [error]}) from exc
        except EntidadNoExiste as exc:
            raise exceptions.NotFound(exc.mensaje) from exc
        return Response(ReporteMensualSerializer(reporte).data)
