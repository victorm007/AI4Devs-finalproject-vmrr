"""Rutas del conteo físico (TK-07). La app se incluye en la raíz del proyecto.

Son rutas de pantalla, no de la API: openapi.yaml describe /api/v1/conteos (V2).
"""

from django.urls import path

from .views import (
    AgregarMedicamentoView,
    CapturarRenglonView,
    CierreConteoView,
    DetalleConteoView,
    IniciarConteoView,
    ListaConteosView,
    MovimientosDelPeriodoView,
)

app_name = "conteos"
urlpatterns = [
    path("conteos/", ListaConteosView.as_view(), name="lista"),
    path("conteos/nuevo/", IniciarConteoView.as_view(), name="iniciar"),
    path("conteos/<int:pk>/", DetalleConteoView.as_view(), name="detalle"),
    path("conteos/<int:pk>/renglones/", CapturarRenglonView.as_view(), name="captura"),
    path("conteos/<int:pk>/renglones/nuevo/", AgregarMedicamentoView.as_view(), name="agregar"),
    path("conteos/<int:pk>/cierre/", CierreConteoView.as_view(), name="cierre"),
    path(
        "conteos/<int:pk>/movimientos/<int:medicamento_id>/",
        MovimientosDelPeriodoView.as_view(),
        name="movimientos",
    ),
]
