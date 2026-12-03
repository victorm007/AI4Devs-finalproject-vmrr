"""Rutas del proyecto. Cada app agrega las suyas en su ticket."""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

# Títulos del panel /admin/ (HB-09)
admin.site.site_header = "Medicamentos del Hogar · Administración"
admin.site.site_title = "Medicamentos del Hogar"
admin.site.index_title = "Catálogo, residentes y usuarios"

urlpatterns = [
    # La raíz es la consulta de Existencias (TK-03); sin sesión, esa pantalla pide el login
    path("", RedirectView.as_view(pattern_name="inventario:existencias")),
    path("", include("apps.inventario.urls")),
    path("", include("apps.conteos.urls")),
    path("", include("apps.reportes.urls")),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(redirect_authenticated_user=True),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),  # solo POST
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.api.urls")),  # API REST de solo lectura (TK-05, ADR-0019)
]
