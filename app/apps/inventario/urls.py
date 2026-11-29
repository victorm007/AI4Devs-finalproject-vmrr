"""Rutas del inventario (TK-03)."""

from django.urls import path

from .views import ExistenciasView

app_name = "inventario"
urlpatterns = [
    path("existencias/", ExistenciasView.as_view(), name="existencias"),
]
