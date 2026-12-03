"""Rutas de la API REST bajo /api/v1/ (readme, sección 4.1). Sin barra final, como el contrato."""

from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("existencias", views.ExistenciasApi.as_view(), name="existencias"),
    path("medicamentos", views.MedicamentosApi.as_view(), name="medicamentos"),
    path("reportes/mensual", views.ReporteMensualApi.as_view(), name="reporte-mensual"),
]
