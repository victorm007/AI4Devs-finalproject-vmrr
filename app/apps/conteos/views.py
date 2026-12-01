"""Pantallas del conteo físico (HU-03; readme, sección 6, TK-07).

Sin lógica de negocio. Estas solo leen, con conteos/selectors.py e inventario/selectors.py: la
lista, el detalle y los Movimientos del período (parte 1). La parte 2 agrega las que escriben,
solo con conteos/services.py (ADR-0011). El conteo no ajusta Existencias (ADR-0015).
"""

from dataclasses import dataclass, field
from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.functional import cached_property
from django.views.generic import ListView, TemplateView

from apps.catalogo.models import Medicamento
from apps.inventario.selectors import historial_movimientos
from apps.vistas import HtmxLoginMixin, PaginaToleranteMixin, SinCacheMixin

from .forms import FiltroConteosForm
from .models import ConteoFisico
from .selectors import Renglon, listar_conteos, renglones_del_conteo

MOVIMIENTOS_DEL_RENGLON = 50  # el resto, en el historial completo


@dataclass(frozen=True)
class Fila:
    """Lo que dibujan _renglon.html y _resultado.html: el renglón del selector, el enlace que
    resuelve su diferencia ("" si no hay o no se puede) y los Movimientos que ya la
    resolvieron. La parte 2 agrega el campo form."""

    renglon: Renglon
    url_resolver: str = ""
    resuelto_con: list[int] = field(default_factory=list)


class ConteoMixin:
    """El conteo de la URL, leído de la base en cada petición, y cómo se dibuja un renglón."""

    @cached_property
    def conteo(self) -> ConteoFisico:
        # Se evalúa después de PermissionRequiredMixin.dispatch: sin permiso, 403 aunque el
        # conteo no exista (como la corrección de TK-04)
        return get_object_or_404(
            ConteoFisico.objects.select_related("entidad__residente", "usuario"),
            pk=self.kwargs["pk"],
        )

    def url_detalle(self) -> str:
        return reverse("conteos:detalle", args=[self.conteo.pk])

    def fila(self, renglon: Renglon) -> Fila:
        return Fila(renglon=renglon)  # parte 2: el campo, url_resolver y resuelto_con


class ListaConteosView(
    SinCacheMixin,
    HtmxLoginMixin,
    PaginaToleranteMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    ListView,
):
    """Conteos del período más reciente al más antiguo, con filtros en vivo (los 2 grupos)."""

    permission_required = "conteos.view_conteofisico"
    paginate_by = 20
    context_object_name = "conteos"

    def get(self, request, *args, **kwargs):
        self.form = FiltroConteosForm(request.GET)
        self.form.is_valid()  # un filtro inválido se ignora, como en el historial de TK-04
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        datos = self.form.cleaned_data
        return listar_conteos(entidad=datos.get("entidad"), estado=datos.get("estado") or None)

    def get_template_names(self):
        if self.es_fragmento():
            return ["conteos/_lista_resultados.html"]
        return ["conteos/lista.html"]

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.form, **kwargs)


class DetalleConteoView(
    SinCacheMixin,
    HtmxLoginMixin,
    ConteoMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    """El conteo: encabezado y renglones (a ciegas los pendientes), de solo lectura.

    Las 2 consultas de renglones_del_conteo no van en una lectura consistente: si otro usuario
    confirma una captura entre las 2, ese Medicamento sale como pendiente en esta respuesta (no
    se duplica ni muestra lo registrado) y la siguiente petición lo corrige. Se acepta (design,
    decisión 4; revisión acotada de 24c6695, nit 4).
    """

    permission_required = "conteos.view_conteofisico"
    template_name = "conteos/detalle.html"

    def get_context_data(self, **kwargs):
        filas = [self.fila(r) for r in renglones_del_conteo(conteo=self.conteo)]
        return super().get_context_data(
            conteo=self.conteo,
            cerrado=self.conteo.estado == ConteoFisico.Estado.CERRADO,  # presentación
            filas=filas,
            url_detalle=self.url_detalle(),
            **kwargs,
        )


class MovimientosDelPeriodoView(
    SinCacheMixin,
    HtmxLoginMixin,
    ConteoMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    """Los Movimientos de la Entidad y el Medicamento de un renglón dentro del período del
    conteo (HU-03, paso 3; consulta c de la sección 3.3). Con HTMX, solo la lista."""

    permission_required = ("conteos.view_conteofisico", "inventario.view_movimiento")

    def get_template_names(self):
        if self.es_fragmento():
            return ["conteos/_movimientos.html"]
        return ["conteos/movimientos.html"]

    def get_context_data(self, **kwargs):
        medicamento = get_object_or_404(
            Medicamento.objects.select_related("presentacion"), pk=self.kwargs["medicamento_id"]
        )
        entidad = self.conteo.entidad
        # El global del módulo, leído en cada petición. Se pide uno de más para saber si hay más
        # sin un count() aparte: sigue siendo una sola consulta (revisión de db36a5b, m5)
        tope = MOVIMIENTOS_DEL_RENGLON
        movimientos = list(
            historial_movimientos(
                entidad=entidad,
                medicamento=medicamento,
                desde=self.conteo.periodo_inicio,
                hasta=self.conteo.periodo_fin,
            )[: tope + 1]
        )
        return super().get_context_data(
            conteo=self.conteo,
            entidad=entidad,  # _detalle_movimiento.html lo usa para "De" o "Para"
            medicamento=medicamento,
            movimientos=movimientos[:tope],
            hay_mas=len(movimientos) > tope,
            tope=tope,
            url_historial=f"{reverse('inventario:historial')}?"
            f"{urlencode({'entidad': entidad.pk, 'medicamento': medicamento.pk})}",
            url_detalle=self.url_detalle(),
            **kwargs,
        )
