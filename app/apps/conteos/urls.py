"""Rutas del conteo físico (TK-07). La app se incluye en la raíz del proyecto."""

from django.urls import path

from .views import DetalleConteoView, ListaConteosView, MovimientosDelPeriodoView

app_name = "conteos"
urlpatterns = [
    path("conteos/", ListaConteosView.as_view(), name="lista"),
    path("conteos/<int:pk>/", DetalleConteoView.as_view(), name="detalle"),
    path(
        "conteos/<int:pk>/movimientos/<int:medicamento_id>/",
        MovimientosDelPeriodoView.as_view(),
        name="movimientos",
    ),
]
