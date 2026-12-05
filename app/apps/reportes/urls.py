"""Rutas del reporte mensual (TK-09). La app se incluye en la raíz del proyecto."""

from django.urls import path

from .views import ReporteMensualView

app_name = "reportes"
urlpatterns = [
    path("reportes/mensual/", ReporteMensualView.as_view(), name="mensual"),
]
