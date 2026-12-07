"""Pantalla del reporte mensual (TK-09, HU-04). Solo lee: las cifras son las de
reporte_mensual (punto de integración 13), las mismas de GET /api/v1/reportes/mensual."""

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import TemplateView

from apps.entidades.selectors import hogar
from apps.inventario.models import MotivoBaja
from apps.vistas import HtmxLoginMixin, SinCacheMixin

from .exceptions import MesNoComienza
from .forms import FiltroReporteForm, mes_anterior
from .selectors import reporte_mensual


class ReporteMensualView(
    SinCacheMixin, HtmxLoginMixin, LoginRequiredMixin, PermissionRequiredMixin, TemplateView
):
    """El reporte de un mes: la página completa o, por HTMX, solo el reporte.

    Sin anio ni mes en la URL abre el mes anterior, el del corte. Un filtro inválido no se
    ignora, como en el historial: se avisa y no hay reporte, para que nadie imprima y firme uno
    distinto del que pidió.
    """

    permission_required = "inventario.view_movimiento"  # lo tienen los 2 grupos

    def get_template_names(self):
        return ["reportes/_reporte.html"] if self.es_fragmento() else ["reportes/mensual.html"]

    def datos_del_filtro(self):
        datos = self.request.GET.copy()
        if "anio" not in datos and "mes" not in datos:
            datos["anio"], datos["mes"] = mes_anterior()
        return datos

    def get_context_data(self, **kwargs):
        form = FiltroReporteForm(self.datos_del_filtro())
        contexto = super().get_context_data(form=form, **kwargs)
        if not form.is_valid():
            return contexto
        entidad = form.cleaned_data["entidad"]  # el formulario ya comprobó que existe
        try:
            reporte = reporte_mensual(
                anio=form.cleaned_data["anio"],
                mes=form.cleaned_data["mes"],
                entidad_id=entidad.pk if entidad else None,
            )
        except MesNoComienza as error:
            form.add_error(error.campo, error.mensaje)
            return contexto
        return contexto | {
            "reporte": reporte,
            "entidad": entidad,
            "hogar": hogar(),
            # bajas_por_motivo trae las claves; la pantalla dice la descripción, como el historial
            "motivos": dict(MotivoBaja.objects.values_list("clave", "descripcion")),
        }
