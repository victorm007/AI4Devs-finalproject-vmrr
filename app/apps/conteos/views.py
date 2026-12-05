"""Pantallas del conteo físico (HU-03; readme, sección 6, TK-07).

Sin lógica de negocio: leen con conteos/selectors.py e inventario/selectors.py y escriben solo
con conteos/services.py (ADR-0011). Cada petición llama al servicio una sola vez: una
transacción por operación, así el bloqueo de la fila del conteo nunca se combina con otro
(pendiente de TK-06, nit 3). El conteo no ajusta Existencias (ADR-0015): cada diferencia se
resuelve con un formulario de TK-04 prellenado por la URL (punto de integración 15).

- Parte 1: la lista, el detalle y los Movimientos del período, que solo leen.
- Parte 2: iniciar, capturar un renglón, agregar un Medicamento y cerrar, y en el detalle los
  campos de captura, "Agregar", "Cerrar conteo" y "Registrar baja/entrada".
"""

from dataclasses import dataclass, field
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.functional import cached_property
from django.views.generic import FormView, ListView, TemplateView
from django_htmx.http import reswap, retarget

from apps.catalogo.models import Medicamento
from apps.entidades.selectors import hogar
from apps.inventario.models import Movimiento
from apps.inventario.selectors import historial_movimientos
from apps.inventario.templatetags.inventario_extras import dosis
from apps.vistas import FormularioHtmxMixin, HtmxLoginMixin, PaginaToleranteMixin, SinCacheMixin

from . import services
from .exceptions import ConteoCerrado, ConteoEnProceso, DatoInvalido, ErrorConteo
from .forms import (
    AgregarMedicamentoForm,
    CapturaForm,
    CierreForm,
    FiltroConteosForm,
    IniciarConteoForm,
)
from .models import ConteoFisico
from .selectors import (
    Renglon,
    Resolucion,
    listar_conteos,
    movimientos_del_conteo,
    renglones_del_conteo,
)
from .templatetags.conteos_extras import periodo, resumen_de_lo_registrado, url_para_resolver

# La captura crea el renglón o lo recaptura: pide los 2 permisos (punto de integración 18)
PERMISOS_CAPTURA = ("conteos.add_detalleconteo", "conteos.change_detalleconteo")
MOVIMIENTOS_DEL_RENGLON = 50  # el resto, en el historial completo


@dataclass(frozen=True)
class Fila:
    """Lo que dibujan _renglon.html, _captura_form.html, _resultado.html y _cierre.html: el
    renglón del selector, su campo de captura (None si no se puede capturar), el enlace que
    resuelve su diferencia ("" si no hay o no se puede), los Movimientos que ya la resolvieron
    (con su tipo y su cantidad) y lo registrado contra la diferencia ("" si no hay nada)."""

    renglon: Renglon
    form: CapturaForm | None = None
    url_resolver: str = ""
    resuelto_con: list[Resolucion] = field(default_factory=list)
    resumen: str = ""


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

    @cached_property
    def resueltos(self) -> dict[int, list[Resolucion]]:
        # Sin permiso de ver Movimientos, ni se consulta ni se muestra (revisión de d54807e, M3)
        if not self.request.user.has_perm("inventario.view_movimiento"):
            return {}
        return movimientos_del_conteo(conteo=self.conteo)  # una consulta por petición

    def url_detalle(self) -> str:
        return reverse("conteos:detalle", args=[self.conteo.pk])

    def cerrado(self) -> bool:
        return self.conteo.estado == ConteoFisico.Estado.CERRADO  # presentación

    def puede_capturar(self) -> bool:
        # Ayuda de interfaz: el servicio vuelve a validar que el conteo siga EN_PROCESO
        return not self.cerrado() and self.request.user.has_perms(PERMISOS_CAPTURA)

    def conteo_cerrado(self, mensaje: str):
        """Otro usuario lo cerró: esta pantalla ya no sirve; al detalle, de solo lectura."""
        messages.error(self.request, mensaje)
        return self.redirigir(self.url_detalle())

    def resuelto_con(self, renglon: Renglon) -> list[Resolucion]:
        """Lo que resuelve la diferencia del renglón: las Bajas de un faltante o las Entradas de
        un sobrante (revisión de d54807e, M3). Un pendiente o uno que cuadra, nada."""
        diferencia = renglon.diferencia
        if not diferencia:  # None (pendiente) o 0 (cuadra)
            return []
        tipo = Movimiento.Tipo.BAJA if diferencia < 0 else Movimiento.Tipo.ENTRADA
        return [r for r in self.resueltos.get(renglon.medicamento.pk, []) if r.tipo == tipo]

    def fila(
        self, renglon: Renglon, form: CapturaForm | None = None, *, con_campo: bool = True
    ) -> Fila:
        """La Fila del renglón. con_campo=False no arma el CapturaForm: la respuesta de la
        captura con HTMX solo dibuja _resultado.html, que no lo usa (revisión de d54807e, N6)."""
        if form is None and con_campo and not renglon.no_contado and self.puede_capturar():
            form = CapturaForm(
                auto_id=CapturaForm.id_del_renglon(renglon.medicamento.pk),
                initial={
                    "medicamento": renglon.medicamento.pk,
                    "cantidad_fisica": dosis(renglon.cantidad_fisica),  # "" si es pendiente
                },
            )
        url = ""
        if self.request.user.has_perm("inventario.add_movimiento"):
            url = url_para_resolver(renglon=renglon, conteo=self.conteo, volver=self.url_detalle())
        resuelto_con = self.resuelto_con(renglon)
        return Fila(
            renglon=renglon,
            form=form,
            url_resolver=url,
            resuelto_con=resuelto_con,
            resumen=resumen_de_lo_registrado(
                diferencia=renglon.diferencia, resoluciones=resuelto_con
            ),
        )

    def contexto_del_detalle(self, form: CapturaForm | None = None) -> dict:
        """Lo que dibuja detalle.html. Con form (una captura sin HTMX con un error), el renglón
        de su Medicamento lleva ese formulario, con lo escrito y el error."""
        renglones = renglones_del_conteo(conteo=self.conteo)
        con_error = form.cleaned_data["medicamento"] if form is not None else None
        if con_error is not None and con_error.pk not in {r.medicamento.pk for r in renglones}:
            renglones.append(Renglon(medicamento=con_error))  # un POST de otro Medicamento
        filas = [
            self.fila(r, form if con_error and r.medicamento.pk == con_error.pk else None)
            for r in renglones
        ]
        puede_capturar = self.puede_capturar()
        contexto = {
            "conteo": self.conteo,
            "cerrado": self.cerrado(),
            "filas": filas,
            "url_detalle": self.url_detalle(),
            "puede_capturar": puede_capturar,
            "form_agregar": AgregarMedicamentoForm(conteo=self.conteo) if puede_capturar else None,
        }
        if contexto["cerrado"]:  # la hoja impresa (TK-11, HU-05): su encabezado y su aclaración
            contexto["hogar"] = hogar()
            contexto["generado_en"] = timezone.now()
            contexto["con_no_contados"] = any(r.no_contado for r in renglones)
        return contexto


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


class IniciarConteoView(
    SinCacheMixin, FormularioHtmxMixin, LoginRequiredMixin, PermissionRequiredMixin, FormView
):
    """Iniciar un conteo (HU-03, paso 1). Al guardar, al detalle del conteo nuevo (PRG)."""

    permission_required = "conteos.add_conteofisico"
    form_class = IniciarConteoForm
    template_name = "conteos/iniciar.html"
    fragmento = "conteos/_iniciar_form.html"
    conteo_abierto = None  # el id de ConteoEnProceso, para el enlace "Abrir el conteo #2"

    def get_initial(self):
        # Por omisión, del 1 del mes a hoy; la lista prellena la Entidad (?entidad=101)
        hoy = timezone.localdate()
        inicial = {"periodo_inicio": hoy.replace(day=1), "periodo_fin": hoy}
        campos = self.get_form_class().base_fields
        inicial.update({nombre: v for nombre, v in self.request.GET.items() if nombre in campos})
        return inicial

    def get_context_data(self, **kwargs):
        return super().get_context_data(conteo_abierto=self.conteo_abierto, **kwargs)

    def form_valid(self, form):
        try:
            conteo = services.iniciar_conteo(usuario=self.request.user, **form.cleaned_data)
        except ConteoEnProceso as error:
            self.conteo_abierto = error.conteo_id
            form.add_error(None, error.mensaje)
            return self.form_invalid(form)
        except DatoInvalido as error:
            form.add_error(error.campo if error.campo in form.fields else None, error.mensaje)
            return self.form_invalid(form)
        messages.success(
            self.request, f"Conteo #{conteo.pk} iniciado: {conteo.entidad}, {periodo(conteo)}."
        )
        return self.redirigir(reverse("conteos:detalle", args=[conteo.pk]))


class DetalleConteoView(
    SinCacheMixin,
    HtmxLoginMixin,
    ConteoMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    """El conteo: encabezado, renglones (a ciegas los pendientes) y, con el permiso y el conteo
    EN_PROCESO, los campos de captura, agregar y cerrar.

    Las consultas de renglones_del_conteo (3, y 4 con algo no contado desde TK-11) no van en
    una lectura consistente: si otro usuario confirma una captura entre ellas, ese Medicamento
    sale como pendiente en esta respuesta (no se duplica ni muestra lo registrado) y la siguiente
    petición lo corrige. Se acepta (design, decisión 4; revisión acotada de 24c6695, nit 4;
    revisión de 54fc045, detalle 1).
    """

    permission_required = "conteos.view_conteofisico"
    template_name = "conteos/detalle.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(**self.contexto_del_detalle(), **kwargs)


class CapturaBaseView(
    SinCacheMixin,
    FormularioHtmxMixin,
    ConteoMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    FormView,
):
    """Base de la captura de un renglón y de agregar un Medicamento: las 2 llaman a
    services.capturar_renglon una sola vez."""

    permission_required = PERMISOS_CAPTURA
    template_name = "conteos/formulario.html"  # la página sin HTMX incluye self.fragmento

    def get(self, request, *args, **kwargs):
        # En un conteo cerrado no se dibuja un campo que ya no sirve (revisión de f064942, m10)
        if self.cerrado():
            return self.conteo_cerrado(ConteoCerrado(conteo_id=self.conteo.pk).mensaje)
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        # Ayuda de interfaz, como en get(): el servicio lo vuelve a validar con el bloqueo
        if self.cerrado():
            return self.conteo_cerrado(ConteoCerrado(conteo_id=self.conteo.pk).mensaje)
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            conteo=self.conteo, url_detalle=self.url_detalle(), fragmento=self.fragmento, **kwargs
        )

    def form_valid(self, form):
        try:
            detalle = services.capturar_renglon(conteo=self.conteo, **form.cleaned_data)
        except ConteoCerrado as error:  # otro usuario lo cerró entre la lectura y el bloqueo
            return self.conteo_cerrado(error.mensaje)
        except DatoInvalido as error:
            form.add_error(error.campo if error.campo in form.fields else None, error.mensaje)
            return self.form_invalid(form)
        return self.capturado(detalle)  # cada vista hija responde a su manera


class CapturarRenglonView(CapturaBaseView):
    """Captura o recaptura un renglón (HU-03, paso 2).

    Con HTMX, guardar responde solo <div id="resultado-N">: el <form> no se toca, así el foco
    y la petición que espera en la cola (hx-sync) siguen ahí (revisión de f064942, M1 y M2). Un
    error responde el <form> con el error, en lugar del de la página (HX-Retarget), y el foco
    vuelve al campo. La primera captura correcta después de un error (campo habia_error)
    responde el <form> limpio y el resultado fuera de banda. Sin HTMX, PRG al renglón, y un
    error, el detalle completo con ese renglón marcado.
    """

    form_class = CapturaForm
    fragmento = "conteos/_captura_form.html"

    def get(self, request, *args, **kwargs):
        # Ruta de solo POST: un GET (el "next" del login tras vencer la sesión) va al detalle
        return redirect("conteos:detalle", pk=self.kwargs["pk"])

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        medicamento = self.request.POST.get("medicamento", "")
        if medicamento.isascii() and medicamento.isdigit():  # "²" o "١" no llegan a un id
            kwargs["auto_id"] = CapturaForm.id_del_renglon(medicamento)
        return kwargs

    def renglon_actual(self, medicamento: Medicamento) -> Renglon:
        """El renglón como está en la base, para volver a dibujarlo con el error."""
        renglones = renglones_del_conteo(conteo=self.conteo)
        return next(
            (r for r in renglones if r.medicamento.pk == medicamento.pk),
            Renglon(medicamento=medicamento),
        )

    def responder_formulario(self, contexto, medicamento_id: int, plantilla: str):
        """La plantilla en lugar del <form id="captura-N"> de la página (HX-Retarget)."""
        respuesta = render(self.request, plantilla, contexto)
        retarget(respuesta, f"#captura-{medicamento_id}")
        reswap(respuesta, "outerHTML")
        return respuesta

    def form_invalid(self, form):
        if "medicamento" in form.errors:  # solo con un POST alterado: no hay renglón que dibujar
            return HttpResponseBadRequest("Medicamento inválido.")
        if not self.es_fragmento():
            # Sin HTMX, el detalle completo: el renglón con el error y lo escrito, y los demás
            return render(
                self.request,
                "conteos/detalle.html",
                {"view": self, **self.contexto_del_detalle(form)},
            )
        renglon = self.renglon_actual(form.cleaned_data["medicamento"])
        contexto = self.get_context_data(form=form, fila=self.fila(renglon, form))
        return self.responder_formulario(contexto, renglon.medicamento.pk, self.fragmento)

    def capturado(self, detalle):
        if not self.es_fragmento():
            return redirect(f"{self.url_detalle()}#renglon-{detalle.medicamento_id}")
        renglon = Renglon(
            medicamento=detalle.medicamento,
            cantidad_fisica=detalle.cantidad_fisica,
            cantidad_sistema=detalle.cantidad_sistema,
            diferencia=detalle.diferencia,
        )
        if "habia_error" not in self.request.POST:
            # Lo normal: solo el resultado (hx-target="#resultado-N" del <form>), que no usa el
            # campo: ni la Fila ni el contexto (form=None evita el get_form() de FormMixin)
            # arman un CapturaForm (revisión de d54807e, N6)
            return render(
                self.request,
                "conteos/_resultado.html",
                self.get_context_data(form=None, fila=self.fila(renglon, con_campo=False)),
            )
        contexto = self.get_context_data(fila=self.fila(renglon), oob=True)
        return self.responder_formulario(
            contexto, detalle.medicamento_id, "conteos/_captura_corregida.html"
        )


class AgregarMedicamentoView(CapturaBaseView):
    """Agrega un Medicamento que está en el anaquel sin estar registrado (registrado 0)."""

    form_class = AgregarMedicamentoForm
    fragmento = "conteos/_agregar_form.html"

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "conteo": self.conteo}

    def capturado(self, detalle):
        messages.success(
            self.request,
            f"{detalle.medicamento} agregado al conteo #{self.conteo.pk}: "
            f"{dosis(detalle.cantidad_fisica)} contadas, {dosis(detalle.cantidad_sistema)} registradas.",
        )
        if self.es_fragmento():
            # El <form> de agregar está en el detalle: HX-Redirect a /conteos/2/#renglon-13 solo
            # movería la página al ancla, sin recargarla, y el renglón nuevo no aparecería
            # (revisión de 5e7d800, M-A). Sin el ancla, el navegador sí recarga el detalle
            return self.redirigir(self.url_detalle())
        return self.redirigir(f"{self.url_detalle()}#renglon-{detalle.medicamento_id}")


class CierreConteoView(
    SinCacheMixin,
    FormularioHtmxMixin,
    ConteoMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    FormView,
):
    """Confirmación (GET) y cierre (POST) del conteo (HU-03, paso 5).

    La confirmación lista lo contado con su cifra y lo que queda sin contar: si el operador
    pulsó "Cerrar conteo" sin salir del último campo, ve si esa captura llegó (m5). Cada
    renglón contado lleva además lo registrado contra su diferencia (filas_capturadas, una Fila
    por renglón capturado, sin campo; revisión manual de TK-07, 1.5).
    """

    permission_required = "conteos.change_conteofisico"
    form_class = CierreForm
    template_name = "conteos/cierre.html"
    fragmento = "conteos/_cierre.html"

    def get_context_data(self, **kwargs):
        renglones = renglones_del_conteo(conteo=self.conteo)
        capturados = [r for r in renglones if r.cantidad_fisica is not None]
        return super().get_context_data(
            conteo=self.conteo,
            cerrado=self.cerrado(),
            capturados=capturados,
            filas_capturadas=[self.fila(r, con_campo=False) for r in capturados],
            pendientes=[r for r in renglones if r.pendiente],
            con_diferencia=[r for r in capturados if r.diferencia],
            url_detalle=self.url_detalle(),
            **kwargs,
        )

    def form_valid(self, form):
        try:
            services.cerrar_conteo(conteo=self.conteo)
        except ErrorConteo as error:  # ConteoSinRenglones o ConteoCerrado
            form.add_error(None, error.mensaje)
            self.__dict__.pop("conteo", None)  # dibuja el estado actual (otro pudo cerrarlo)
            return self.form_invalid(form)
        messages.success(
            self.request,
            f"Conteo #{self.conteo.pk} cerrado. Las Existencias no cambiaron: "
            "resuelve cada diferencia con una baja o una entrada.",
        )
        return self.redirigir(self.url_detalle())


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
