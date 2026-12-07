"""Comportamiento común de las pantallas (TK-04 y TK-07; revisión acotada de TK-03, menor 4).

- SinCacheMixin: ninguna respuesta se guarda en el navegador (Cache-Control: no-store) y todas
  varían según las cabeceras de HTMX (ADR-0002, ADR-0021).
- PaginaToleranteMixin: una página fuera de rango da la última, y una que no es un número, la
  primera, en vez de un 404 que HTMX no muestra.
- HtmxLoginMixin: sin sesión, una petición HTMX recibe HX-Redirect al login, en vez del login
  metido dentro del fragmento.
- FormularioHtmxMixin: con HTMX, un error responde solo el formulario y guardar responde
  HX-Redirect; sin HTMX, la página completa y un 302.
- url_segura: el parámetro volver ("Cancelar") solo se acepta si es una ruta del mismo sitio.

Los mixins van antes de LoginRequiredMixin en la lista de clases, para envolver también su
redirección. FormularioHtmxMixin y url_segura se movieron aquí desde inventario/views.py en TK-07
(punto de integración 16), para que las pantallas del conteo no importen de las vistas de otra
app.
"""

from django.conf import settings
from django.http import QueryDict
from django.shortcuts import redirect, resolve_url
from django.utils.cache import patch_vary_headers
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django_htmx.http import HttpResponseClientRedirect


class SinCacheMixin:
    """Sin caché del navegador (Cache-Control: no-store) en todas las respuestas, también en
    la del aviso y en la redirección al login: tras cerrar sesión, "Atrás" no debe mostrar
    datos guardados (revisión de TK-03, m2; ADR-0021).
    """

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        respuesta = super().dispatch(request, *args, **kwargs)
        # Que ni el navegador ni un proxy sirvan el fragmento como si fuera la página, ni la
        # página de una restauración del historial como si fuera el fragmento
        patch_vary_headers(respuesta, ("HX-Request", "HX-History-Restore-Request"))
        return respuesta


class PaginaToleranteMixin:
    def paginate_queryset(self, queryset, page_size):
        """Como ListView, pero una página fuera de rango da la última y una que no es un
        número, la primera, en vez de un 404 que HTMX no muestra (revisión de TK-03, M2).

        Ejemplo: con 25 renglones y 20 por página, ?page=99 da la página 2 y ?page=abc, la 1.
        """
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return (paginator, page, page.object_list, page.has_other_pages())


class HtmxLoginMixin:
    def es_fragmento(self) -> bool:
        """Petición HTMX que no restaura el historial (esa pide la página completa)."""
        return bool(self.request.htmx) and not self.request.htmx.history_restore_request

    def handle_no_permission(self):
        # Sesión vencida en una petición HTMX: redirige la página entera al login (en vez de
        # meter el login dentro del fragmento), con la URL completa en next. Una restauración
        # del historial sin sesión recibe el 302 normal: HTMX no sigue HX-Redirect al restaurar
        # y dejaría la página en blanco (segunda revisión de TK-03, decisión 2). Con sesión y
        # sin permiso, el 403 de siempre
        if self.es_fragmento() and not self.request.user.is_authenticated:
            consulta = QueryDict(mutable=True)
            consulta[self.get_redirect_field_name()] = self.request.get_full_path()
            login = resolve_url(self.get_login_url() or settings.LOGIN_URL)
            return HttpResponseClientRedirect(f"{login}?{consulta.urlencode(safe='/')}")
        return super().handle_no_permission()


def url_segura(request, url):
    """La URL si es una ruta del mismo sitio ("/existencias/?q=eutirox"); si no, None.

    Para el parámetro volver, al que lleva "Cancelar" (ajustes de la revisión manual de TK-04,
    decisión 2). Rechaza otro sitio ("https://...", "//...", "/\\..."), "javascript:..." y lo
    que no empiece con "/".
    """
    if not url or not url.startswith("/") or url.startswith(("//", "/\\")):
        return None
    if not url_has_allowed_host_and_scheme(
        url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return None
    return url


class FormularioHtmxMixin(HtmxLoginMixin):
    """Con HTMX, un error responde solo el formulario, y guardar responde HX-Redirect (PRG).

    Sin HTMX, la página completa y un 302: el mismo formulario funciona con un envío normal.
    """

    fragmento: str

    def get_template_names(self):
        return [self.fragmento] if self.es_fragmento() else [self.template_name]

    def redirigir(self, url):
        # Un 302 lo seguiría HTMX por dentro y metería el historial en el formulario
        return HttpResponseClientRedirect(url) if self.es_fragmento() else redirect(url)
