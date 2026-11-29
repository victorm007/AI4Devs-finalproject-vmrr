"""Pantallas del inventario (TK-03). Sin lógica de negocio: las lecturas están en selectors.py."""

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import QueryDict
from django.shortcuts import render, resolve_url
from django.utils.cache import patch_vary_headers
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import ListView
from django_htmx.http import HttpResponseClientRedirect, push_url, reswap

from .forms import FiltroExistenciasForm
from .models import Existencia
from .selectors import buscar_existencias


# Sin caché del navegador (Cache-Control: no-store), en todas las respuestas, también la del
# aviso y la redirección al login: tras cerrar sesión, "Atrás" no debe mostrar Existencias
# guardadas (revisión de TK-03, m2; ADR-0021)
@method_decorator(never_cache, name="dispatch")
class ExistenciasView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Consulta de Existencias (HU-02): la página completa o, por HTMX, el fragmento.

    La misma URL sirve las 2 respuestas, así la URL con filtros funciona sola (recargar,
    compartir, botón Atrás). Todas varían según HX-Request y HX-History-Restore-Request
    (design, decisión 5; revisión de TK-03, m2).
    """

    permission_required = "inventario.view_existencia"  # lo tienen los 2 grupos
    paginate_by = 20
    context_object_name = "existencias"

    def dispatch(self, request, *args, **kwargs):
        respuesta = super().dispatch(request, *args, **kwargs)
        # Que ni el navegador ni un proxy sirvan el fragmento como si fuera la página, ni la
        # página de una restauración del historial como si fuera el fragmento
        patch_vary_headers(respuesta, ("HX-Request", "HX-History-Restore-Request"))
        return respuesta

    def paginate_queryset(self, queryset, page_size):
        """Como ListView, pero una página fuera de rango da la última y una que no es un
        número, la primera, en vez de un 404 que HTMX no muestra (revisión de TK-03, M2).

        Ejemplo: con 25 renglones, ?page=99 da la página 2 y ?page=abc, la 1.
        """
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return (paginator, page, page.object_list, page.has_other_pages())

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
        # sesión y sin permiso, el 403 de siempre (design, decisión 6). Una restauración del
        # historial sin sesión recibe el 302 normal al login: HTMX no sigue HX-Redirect al
        # restaurar y dejaría la página en blanco (segunda revisión de TK-03, decisión 2)
        if self._es_fragmento() and not self.request.user.is_authenticated:
            consulta = QueryDict(mutable=True)
            consulta[self.get_redirect_field_name()] = self.request.get_full_path()
            login = resolve_url(self.get_login_url() or settings.LOGIN_URL)
            return HttpResponseClientRedirect(f"{login}?{consulta.urlencode(safe='/')}")
        return super().handle_no_permission()
