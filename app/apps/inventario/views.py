"""Pantallas del inventario (TK-03). Sin lógica de negocio: las lecturas están en selectors.py."""

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import QueryDict
from django.shortcuts import render, resolve_url
from django.utils.cache import patch_vary_headers
from django.views.generic import ListView
from django_htmx.http import HttpResponseClientRedirect, push_url, reswap

from .forms import FiltroExistenciasForm
from .models import Existencia
from .selectors import buscar_existencias


class ExistenciasView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Consulta de Existencias (HU-02): la página completa o, por HTMX, el fragmento.

    La misma URL sirve las 2 respuestas, así la URL con filtros funciona sola (recargar,
    compartir, botón Atrás). Todas varían según HX-Request (design, decisión 5).
    """

    permission_required = "inventario.view_existencia"  # lo tienen los 2 grupos
    paginate_by = 20
    context_object_name = "existencias"

    def dispatch(self, request, *args, **kwargs):
        respuesta = super().dispatch(request, *args, **kwargs)
        # Que ni el navegador ni un proxy sirvan el fragmento como si fuera la página
        patch_vary_headers(respuesta, ("HX-Request",))
        return respuesta

    def _es_fragmento(self) -> bool:
        """Petición HTMX que no restaura el historial (esa pide la página completa)."""
        return bool(self.request.htmx) and not self.request.htmx.history_restore_request

    def get(self, request, *args, **kwargs):
        self.form = FiltroExistenciasForm(request.GET)
        if self._es_fragmento() and not self.form.is_valid():
            # Filtros inválidos (q demasiado corto): solo el aviso, fuera de banda; la lista y
            # la URL no cambian, y no se consulta existencia (design, decisión 4)
            respuesta = render(request, "inventario/_aviso.html", {"form": self.form, "oob": True})
            reswap(respuesta, "none")
            push_url(respuesta, False)
            return respuesta
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        if not self.form.is_valid():
            # En la página completa, el aviso y ningún renglón
            return Existencia.objects.none()
        return buscar_existencias(**self.form.cleaned_data)

    def get_template_names(self):
        if self._es_fragmento():
            return ["inventario/_resultados.html"]
        return ["inventario/existencias.html"]

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.form, **kwargs)

    def handle_no_permission(self):
        # Sesión vencida durante una búsqueda HTMX: redirige la página entera al login (en vez
        # de meter el login dentro de #resultados), con la consulta completa en next. Con
        # sesión y sin permiso, el 403 de siempre (design, decisión 6)
        if self.request.htmx and not self.request.user.is_authenticated:
            consulta = QueryDict(mutable=True)
            consulta[self.get_redirect_field_name()] = self.request.get_full_path()
            login = resolve_url(self.get_login_url() or settings.LOGIN_URL)
            return HttpResponseClientRedirect(f"{login}?{consulta.urlencode(safe='/')}")
        return super().handle_no_permission()
