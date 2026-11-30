"""Pantallas del inventario (TK-03 y TK-04).

Sin lógica de negocio: las lecturas están en selectors.py y las escrituras en services.py
(ADR-0011). Las vistas de Movimientos solo llaman al servicio y traducen su excepción a un
mensaje en el campo que la causó (punto de integración 10).
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.functional import cached_property
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import FormView, ListView
from django_htmx.http import HttpResponseClientRedirect, push_url, reswap

from apps.vistas import HtmxLoginMixin, PaginaToleranteMixin, SinCacheMixin

from . import services
from .exceptions import (
    DatoInvalido,
    EntidadInactiva,
    ErrorInventario,
    ExistenciaInsuficiente,
    MedicamentoInactivo,
    MismaEntidad,
    MotivoReservado,
)
from .forms import (
    BajaForm,
    CorreccionForm,
    EntradaForm,
    FiltroExistenciasForm,
    FiltroHistorialForm,
    TransferenciaForm,
)
from .models import Existencia, Movimiento
from .selectors import buscar_existencias, historial_movimientos, movimientos_con_detalle
from .templatetags.inventario_extras import dosis

# Campo del formulario donde se muestra cada error del servicio. DatoInvalido trae el suyo en
# .campo (punto de integración 10); los que no están aquí van arriba del formulario
CAMPO_DEL_ERROR = {
    MismaEntidad: "destino",
    EntidadInactiva: "destino",
    MedicamentoInactivo: "medicamento",
    ExistenciaInsuficiente: "cantidad",
    MotivoReservado: "motivo_baja",
}


def url_historial(entidad) -> str:
    """El historial de una Entidad: a donde vuelve cada formulario al guardar (PRG)."""
    return f"{reverse('inventario:historial')}?entidad={entidad.pk}"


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


class ExistenciasView(
    SinCacheMixin,
    HtmxLoginMixin,
    PaginaToleranteMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    ListView,
):
    """Consulta de Existencias (HU-02): la página completa o, por HTMX, el fragmento.

    La misma URL sirve las 2 respuestas, así la URL con filtros funciona sola (recargar,
    compartir, botón Atrás). Sin caché del navegador y con Vary según HX-Request y
    HX-History-Restore-Request (SinCacheMixin; design de TK-03, decisión 5); sin sesión, una
    búsqueda HTMX recibe HX-Redirect al login (HtmxLoginMixin; design de TK-03, decisión 6), y
    una página fuera de rango da la última (PaginaToleranteMixin).
    """

    permission_required = "inventario.view_existencia"  # lo tienen los 2 grupos
    paginate_by = 20
    context_object_name = "existencias"

    def get(self, request, *args, **kwargs):
        self.form = FiltroExistenciasForm(request.GET)
        if self.es_fragmento() and not self.form.is_valid():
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
        if self.es_fragmento():
            return ["inventario/_resultados.html"]
        return ["inventario/existencias.html"]

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.form, **kwargs)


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


class RegistrarMovimientoView(
    SinCacheMixin, FormularioHtmxMixin, LoginRequiredMixin, PermissionRequiredMixin, FormView
):
    """Base de los 3 formularios de HU-01. Cada hija dice qué servicio llama y a dónde vuelve.

    Un error responde 200 (HTMX 2 no reemplaza el contenido con un 4xx), con el mensaje en su
    campo; guardar redirige al historial de la Entidad afectada (design, decisiones 4 y 5).
    """

    permission_required = "inventario.add_movimiento"  # solo Lectura y escritura
    template_name = "inventario/movimiento_form.html"
    fragmento = "inventario/_movimiento_form.html"
    titulo = ""

    def get_initial(self):
        # Prellenado por la URL (punto de integración 15): ?origen=1&medicamento=5&cantidad=1
        campos = self.get_form_class().base_fields
        return {nombre: valor for nombre, valor in self.request.GET.items() if nombre in campos}

    def get_context_data(self, **kwargs):
        # volver viene en la query también en el POST: el formulario se envía a su propia URL
        url_cancelar = url_segura(self.request, self.request.GET.get("volver"))
        return super().get_context_data(
            titulo=self.titulo,
            url_cancelar=url_cancelar or reverse("inventario:existencias"),
            **kwargs,
        )

    def form_valid(self, form):
        try:
            movimiento = self.registrar(usuario=self.request.user, **form.cleaned_data)
        except DatoInvalido as error:
            form.add_error(error.campo if error.campo in form.fields else None, error.mensaje)
            return self.form_invalid(form)
        except ErrorInventario as error:
            form.add_error(CAMPO_DEL_ERROR.get(type(error)), error.mensaje)
            return self.form_invalid(form)
        messages.success(self.request, self.mensaje_exito(movimiento))
        return self.redirigir(url_historial(self.entidad_afectada(movimiento)))


class EntradaView(RegistrarMovimientoView):
    form_class = EntradaForm
    titulo = "Registrar entrada"

    def registrar(self, **datos):
        return services.registrar_entrada(**datos)

    def entidad_afectada(self, movimiento):
        return movimiento.entidad_destino

    def mensaje_exito(self, m) -> str:
        return (
            f"Entrada registrada: {dosis(m.cantidad)} dosis de {m.medicamento} "
            f"para {m.entidad_destino}."
        )


class TransferenciaView(RegistrarMovimientoView):
    form_class = TransferenciaForm
    titulo = "Registrar transferencia"

    def registrar(self, **datos):
        return services.transferir(**datos)

    def entidad_afectada(self, movimiento):
        return movimiento.entidad_origen

    def mensaje_exito(self, m) -> str:
        return (
            f"Transferencia registrada: {dosis(m.cantidad)} dosis de {m.medicamento} "
            f"de {m.entidad_origen} a {m.entidad_destino}."
        )


class BajaView(RegistrarMovimientoView):
    form_class = BajaForm
    titulo = "Registrar baja"

    def registrar(self, *, motivo_baja, **datos):
        # motivo_baja es el campo de DatoInvalido; el servicio lo recibe como motivo
        return services.dar_de_baja(motivo=motivo_baja, **datos)

    def entidad_afectada(self, movimiento):
        return movimiento.entidad_origen

    def mensaje_exito(self, m) -> str:
        return (
            f"Baja registrada: {dosis(m.cantidad)} dosis de {m.medicamento} "
            f"de {m.entidad_origen} ({m.motivo_baja.descripcion})."
        )


class HistorialView(
    SinCacheMixin,
    HtmxLoginMixin,
    PaginaToleranteMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    ListView,
):
    """Historial de Movimientos de una Entidad (HU-01): lo ven los 2 grupos.

    Los filtros son en vivo, como en Existencias: a HTMX le responde solo los resultados, y a la
    restauración del historial o sin HTMX, la página completa (design, decisión 9).
    """

    permission_required = "inventario.view_movimiento"
    context_object_name = "movimientos"
    paginate_by = 20

    def get(self, request, *args, **kwargs):
        self.form = FiltroHistorialForm(request.GET)
        # Un filtro inválido no está en cleaned_data y se ignora: con ?medicamento=abc se
        # conserva la Entidad (revisión adversarial de TK-04, N1)
        self.form.is_valid()
        self.entidad = self.form.cleaned_data.get("entidad")
        self.medicamento = self.form.cleaned_data.get("medicamento")
        return super().get(request, *args, **kwargs)

    def get_template_names(self):
        if self.es_fragmento():
            return ["inventario/_historial_resultados.html"]
        return ["inventario/historial.html"]

    def get_queryset(self):
        if self.entidad is None:
            return Movimiento.objects.none()  # la pantalla pide elegir una entidad
        return historial_movimientos(entidad=self.entidad, medicamento=self.medicamento)

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.form, entidad=self.entidad, **kwargs)


class CorreccionView(
    SinCacheMixin, FormularioHtmxMixin, LoginRequiredMixin, PermissionRequiredMixin, FormView
):
    """Confirmación (GET) y registro (POST) de la corrección de un Movimiento (HU-01).

    El Movimiento se busca en una cached_property, que se evalúa después de
    PermissionRequiredMixin.dispatch: sin permiso, 403 aunque el id no exista (design,
    decisión 10). El servicio vuelve a validar que se pueda corregir. Con HTMX, un error
    responde #correccion (_correccion.html) con el estado actual del Movimiento (revisión
    adversarial de TK-04, M6).
    """

    permission_required = "inventario.add_movimiento"
    form_class = CorreccionForm
    template_name = "inventario/correccion.html"
    fragmento = "inventario/_correccion.html"

    @cached_property
    def movimiento(self):
        return get_object_or_404(movimientos_con_detalle(), pk=self.kwargs["pk"])

    def url_volver(self) -> str:
        """El historial de la Entidad del original: el destino de una Entrada, el origen de una
        Baja o de una Transferencia. A él vuelve la corrección al guardar, y "Cancelar" si no
        hay un volver del mismo sitio."""
        original = self.movimiento
        if original.tipo == Movimiento.Tipo.ENTRADA:
            return url_historial(original.entidad_destino)
        return url_historial(original.entidad_origen)

    def get_context_data(self, **kwargs):
        url_volver = self.url_volver()
        return super().get_context_data(
            movimiento=self.movimiento,
            url_volver=url_volver,
            # "Cancelar" vuelve al historial filtrado de donde vino; guardar, a url_volver()
            url_cancelar=url_segura(self.request, self.request.GET.get("volver")) or url_volver,
            **kwargs,
        )

    def form_valid(self, form):
        original = self.movimiento
        try:
            correccion = services.corregir(
                usuario=self.request.user, movimiento=original, nota=form.cleaned_data["nota"]
            )
        except ErrorInventario as error:
            form.add_error(None, error.mensaje)
            # El Movimiento leído antes de llamar al servicio puede estar desactualizado (otro
            # usuario lo corrigió): se vuelve a leer para dibujar el estado actual
            self.__dict__.pop("movimiento", None)
            return self.form_invalid(form)
        messages.success(
            self.request,
            f"Corrección registrada: el movimiento #{original.pk} quedó corregido "
            f"con el #{correccion.pk}.",
        )
        return self.redirigir(self.url_volver())
