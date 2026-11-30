"""Rutas del inventario (TK-03 y TK-04).

La app se incluye en la raíz del proyecto, así que las de Movimientos llevan inventario/, como
dice HU-01 (readme, sección 6, Ticket 4).
"""

from django.urls import path

from .views import (
    BajaView,
    CorreccionView,
    EntradaView,
    ExistenciasView,
    HistorialView,
    TransferenciaView,
)

app_name = "inventario"
urlpatterns = [
    path("existencias/", ExistenciasView.as_view(), name="existencias"),
    path("inventario/entradas/", EntradaView.as_view(), name="entrada"),
    path("inventario/transferencias/", TransferenciaView.as_view(), name="transferencia"),
    path("inventario/bajas/", BajaView.as_view(), name="baja"),
    path("inventario/movimientos/", HistorialView.as_view(), name="historial"),
    path(
        "inventario/movimientos/<int:pk>/correccion/",
        CorreccionView.as_view(),
        name="correccion",
    ),
]
