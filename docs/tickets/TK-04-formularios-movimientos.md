# TK-04 · Guía paso a paso: formularios de movimientos e historial con corrección

> **Ticket:** [readme, sección 6, TK-04](../../readme.md#6-tickets-de-trabajo) · **Tipo:** frontend (vistas, formularios y plantillas Django + Bootstrap 5 + HTMX) · **Estimación:** 5 puntos · **Rama:** `feature/TK-04-formularios-movimientos`
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en el ticket y en HU-01 (sección 5). Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **provee** los puntos 15, 16 y 17 y **consume** los puntos 1, 2, 4, 5, 7, 8, 10 y 11. No cambies un punto que provees sin avisar en el PR. Amplía la prueba de integración de [`integracion.md`](integracion.md) con el flujo por HTTP.

**Resultado al terminar:**
- **Registro desde las pantallas.** El usuario de *Lectura y escritura* registra entradas, transferencias y bajas desde formularios que funcionan en el celular. Un error del servicio (saldo insuficiente, destino inactivo...) aparece junto al campo que lo causó, y el doble clic no duplica nada.
- **Historial y corrección.** Después de guardar, la pantalla lleva al historial de la entidad, donde cada movimiento se puede corregir una sola vez.
- **Acciones en Existencias.** Cada renglón de la consulta de Existencias ofrece las acciones con la entidad y el medicamento ya llenados.

---

## 0. Antes de empezar

### 0.1 Lee primero (40 min)

| Qué | Dónde |
|---|---|
| HU-01: reglas y criterios de aceptación | readme, sección 5 |
| TK-04 | readme, sección 6 |
| El servicio que vas a llamar: firmas, excepciones y sus `code` | `app/apps/inventario/services.py` y `exceptions.py` (TK-02), readme sección 4.4 |
| Cómo responde una vista a HTMX (página completa o fragmento) | Guía de TK-03, secciones 0.3 y paso 5 ([`TK-03-pantalla-existencias.md`](TK-03-pantalla-existencias.md)) |
| ADR-0002 (HTMX, sin JavaScript en línea, PRG y doble envío), ADR-0011 (una sola vía de escritura), ADR-0021 (autorización en el servidor) | `docs/adr/` |
| HTMX: `hx-post`, `hx-target`, `hx-swap`, `hx-sync`, `hx-disabled-elt` y la cabecera `HX-Redirect` | <https://htmx.org/docs/> (20 min) |

### 0.2 Requisitos previos

- TK-02 y TK-03 integrados: `services.py` con `registrar_entrada`, `transferir`, `dar_de_baja` y `corregir`, y la pantalla `/existencias/` con HTMX 2.0.11 y `django-htmx` 1.29.0.
- Los 2 grupos tienen `view_movimiento`, y *Lectura y escritura* además `add_movimiento` (`inventario/0003_permisos_grupos`, TK-01): **este ticket no crea migraciones**.
- El mock cargado en tu base de desarrollo (`make mock`), para la revisión manual.

```bash
git switch main && git pull
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }

dj shell -c "
from django.contrib.auth.models import Group
for g in Group.objects.order_by('name'):
    print(g.name, sorted(p.codename for p in g.permissions.filter(content_type__app_label='inventario')))
"
# Lectura y escritura ['add_movimiento', 'view_existencia', 'view_motivobaja', 'view_movimiento']
# Solo lectura ['view_existencia', 'view_motivobaja', 'view_movimiento']
dtest -q -m "not e2e"     # todo en verde antes de empezar
git switch -c feature/TK-04-formularios-movimientos
```

### 0.3 Cómo funciona un formulario de movimiento (lee esto antes de programar)

```
El operador llena "Registrar baja" y pulsa Guardar
   │  hx-post (HTMX): el botón se desactiva mientras viaja la petición (hx-disabled-elt),
   │  y un segundo envío se descarta (hx-sync="this:drop")
   ▼
POST /inventario/bajas/  (con HX-Request: true)
   │
   ▼
BajaView ── valida BajaForm (formato: cantidad, campos obligatorios)
   │          │
   │          └─ inválido → responde solo el formulario con los errores (200) → HTMX lo reemplaza
   ▼
services.dar_de_baja(...)  (TK-02: la regla de negocio y la transacción viven ahí)
   │
   ├─ ErrorInventario (p. ej. ExistenciaInsuficiente) → el mensaje va al campo "cantidad" (200)
   └─ Movimiento creado → mensaje de éxito y HX-Redirect al historial de la entidad (PRG)
```

- **La vista no tiene reglas de negocio.** El formulario valida el **formato** (la cantidad es un número con máximo 2 decimales, el motivo es obligatorio). Las **reglas** (saldo suficiente, destino activo, origen distinto del destino) las aplica `services.py`, y la vista solo traduce su excepción a un mensaje en el campo correcto (punto de integración 10).
- ***Post/Redirect/Get* (ADR-0002).** Después de guardar, la respuesta es una redirección: con HTMX, la cabecera `HX-Redirect`; sin HTMX, un `302`. Recargar la página del historial no vuelve a enviar el formulario.
- **El mismo formulario funciona sin HTMX.** Lleva `method="post"` y `action`: si HTMX no cargara, el envío normal da el mismo resultado.
- **Prellenado por la URL** (punto de integración 15). `GET /inventario/bajas/?origen=1&medicamento=5&cantidad=1` abre el formulario con esos valores. Lo usan las acciones de cada renglón de Existencias (este ticket) y el botón "Registrar baja/entrada" del conteo (TK-07).

### 0.4 Pendientes que retoma este ticket

Vienen de tickets anteriores ([`pendientes.md`](pendientes.md), sección TK-04). Cada uno entra en el plan: se atiende, o se explica por qué sigue esperando.

| Pendiente | Origen | Qué hacer en este ticket |
|---|---|---|
| `DatoInvalido.campo` dice qué campo marcar: `cantidad`, `origen_entrada`, `entregado_por` o `motivo_baja`. El formulario marca "Motivo" como obligatorio antes de llamar al servicio, y `entregado_por` tiene el mismo largo que el modelo (150) | Cierre de TK-02 (punto de integración 10) | Los campos de los formularios se llaman igual que esos valores (paso 4), y la vista pone el mensaje en `form.add_error(error.campo, ...)` (paso 5) |
| Los botones de registrar Movimientos en cada renglón de Existencias (tabla y tarjetas), solo con `inventario.add_movimiento`, sin desplazamiento horizontal a 390 px | Cierre de TK-03 | Paso 7, con `test_acciones_por_renglon_*` y el e2e a 390 px como `operador.demo` |
| `services._validar_cantidad` acepta `" 5 "`, `"1_0"` (lo lee como 10) y dígitos Unicode, y el `DecimalField` de Django también. Un `\x00` en `entregado_por` o en `nota` lo rechaza el `CharField` de Django | Revisión de TK-02 (`fc747a9` y `80a0702`), *nits* | `CantidadField` (paso 4) solo acepta dígitos ASCII y un punto con 1 o 2 decimales. Las 2 reglas siguen fuera de `services.py` hasta la API V2, que llama al servicio sin formulario (el pendiente sigue abierto para V2) |
| Solo `ExistenciasView` lleva `never_cache` y `Vary` con `HX-Request` y `HX-History-Restore-Request` | Revisión acotada de TK-03 (`d987654`), menor 4 | `SinCacheMixin` en `app/apps/vistas.py` (paso 1), que usan `ExistenciasView` y las 5 pantallas nuevas, con `test_views_sin_cache.py`, que recorre sus URL y exige `no-store`. Lo reutilizan TK-07, TK-09 y TK-11 (punto de integración 16) |

---

## 1. Archivos que vas a crear o modificar

```
app/
├── apps/vistas.py                                     # NUEVO: SinCacheMixin, PaginaToleranteMixin, HtmxLoginMixin
├── static/css/app.css                                 # MODIFICAR: controles de 44 px en los formularios
├── templates/base.html                                # MODIFICAR: menú "Historial" y "Registrar..."
└── apps/inventario/
    ├── selectors.py                                   # MODIFICAR: movimientos_con_detalle e historial_movimientos
    ├── forms.py                                       # MODIFICAR: CantidadField, 3 formularios, CorreccionForm y FiltroHistorialForm
    ├── views.py                                       # MODIFICAR: ExistenciasView usa los mixins; 5 vistas nuevas
    ├── urls.py                                        # MODIFICAR: 5 rutas nuevas
    ├── templates/inventario/movimiento_form.html      # NUEVO: página de los 3 formularios
    ├── templates/inventario/_movimiento_form.html     # NUEVO: el <form> (también es el fragmento HTMX)
    ├── templates/inventario/historial.html            # NUEVO: historial por entidad, con los filtros en vivo
    ├── templates/inventario/_historial_resultados.html # NUEVO: tabla, tarjetas y paginación (fragmento HTMX)
    ├── templates/inventario/_detalle_movimiento.html  # NUEVO: el detalle de un movimiento (historial y corrección)
    ├── templates/inventario/correccion.html           # NUEVO: confirmación de la corrección
    ├── templates/inventario/_correccion_form.html     # NUEVO: el <form> de la corrección (fragmento HTMX)
    ├── templates/inventario/_resultados.html          # MODIFICAR: acciones por renglón
    └── tests/
        ├── test_selectors.py                          # MODIFICAR: tests de historial_movimientos
        ├── test_formularios.py                        # MODIFICAR: tests de CantidadField y los formularios
        ├── test_views_movimientos.py                  # NUEVO: los 3 formularios
        ├── test_views_historial.py                    # NUEVO: historial y corrección
        ├── test_views_sin_cache.py                    # NUEVO: no-store en todas las pantallas
        └── test_integracion.py                        # MODIFICAR: flujo completo por HTTP (se agregan tests)
app/e2e/
└── test_movimientos.py                                # NUEVO: Playwright como operador.demo
docs/tickets/integracion.md                            # MODIFICAR: la ampliación de TK-04
```

No se tocan `conftest.py`, `pruebas.py`, `services.py`, `exceptions.py` ni las migraciones: son de TK-01 y TK-02. Si necesitas cambiarlos, es una disputa: avisa en el PR.

---

## 2. Tareas paso a paso

El orden sigue TDD (`CLAUDE.md`): el paso 1 es un *refactor* en verde, protegido por los tests de TK-03; después, los tests en rojo y la implementación. Dentro de la skill `implementar-ticket` no se hace un commit por paso (ancla de `CLAUDE.md`).

### Paso 1. Los mixins comunes, en verde (≈ 45 min)

Mueve a `app/apps/vistas.py` lo que hoy vive solo en `ExistenciasView`, para que lo usen todas las pantallas (pendiente 4):

```python
"""Comportamiento común de las pantallas (TK-04; revisión acotada de TK-03, menor 4).

- SinCacheMixin: ninguna respuesta se guarda en el navegador (Cache-Control: no-store) y todas
  varían según las cabeceras de HTMX (ADR-0002, ADR-0021).
- PaginaToleranteMixin: una página fuera de rango da la última, y una que no es un número, la
  primera, en vez de un 404 que HTMX no muestra.
- HtmxLoginMixin: sin sesión, una petición HTMX recibe HX-Redirect al login, en vez del login
  metido dentro del fragmento.

Van antes de LoginRequiredMixin en la lista de clases, para envolver también su redirección.
"""

from django.conf import settings
from django.http import QueryDict
from django.shortcuts import resolve_url
from django.utils.cache import patch_vary_headers
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django_htmx.http import HttpResponseClientRedirect


class SinCacheMixin:
    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        respuesta = super().dispatch(request, *args, **kwargs)
        # Que ni el navegador ni un proxy sirvan el fragmento como si fuera la página
        patch_vary_headers(respuesta, ("HX-Request", "HX-History-Restore-Request"))
        return respuesta


class PaginaToleranteMixin:
    def paginate_queryset(self, queryset, page_size):
        """Como ListView, pero ?page=99 da la última página y ?page=abc, la primera."""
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
        # Sesión vencida en una petición HTMX: redirige la página entera al login, con la URL en
        # next. Una restauración del historial recibe el 302 normal: HTMX no sigue HX-Redirect
        # al restaurar (segunda revisión de TK-03). Con sesión y sin permiso, el 403 de siempre
        if self.es_fragmento() and not self.request.user.is_authenticated:
            consulta = QueryDict(mutable=True)
            consulta[self.get_redirect_field_name()] = self.request.get_full_path()
            login = resolve_url(self.get_login_url() or settings.LOGIN_URL)
            return HttpResponseClientRedirect(f"{login}?{consulta.urlencode(safe='/')}")
        return super().handle_no_permission()
```

En `apps/inventario/views.py`, `ExistenciasView` queda así:
- Hereda `SinCacheMixin, HtmxLoginMixin, PaginaToleranteMixin, LoginRequiredMixin, PermissionRequiredMixin, ListView`, en ese orden.
- Ya no lleva `@method_decorator(never_cache, ...)`, su `dispatch`, su `paginate_queryset`, `_es_fragmento` ni `handle_no_permission`.
- Donde decía `self._es_fragmento()`, ahora dice `self.es_fragmento()`.

```bash
dtest apps/inventario apps/accounts -q -m "not e2e"     # los mismos tests de TK-03 siguen en verde
```

> Si un test de TK-03 falla aquí, el *refactor* cambió el comportamiento: deshazlo y compáralo con el original, no toques el test.

### Paso 2. Tests en rojo (≈ 2 h)

Escribe los tests de la sección 3 y ejecútalos **antes** de implementar, cada archivo por separado (un error de recolección oculta los demás):

```bash
dtest apps/inventario/tests/test_selectors.py -q
# ImportError: cannot import name 'historial_movimientos' from 'apps.inventario.selectors'
dtest apps/inventario/tests/test_formularios.py -q
# ImportError: cannot import name 'CantidadField' from 'apps.inventario.forms'
dtest apps/inventario/tests/test_views_movimientos.py -q
# NoReverseMatch: Reverse for 'entrada' not found
dtest apps/inventario/tests/test_views_historial.py -q
# NoReverseMatch: Reverse for 'historial' not found
dtest apps/inventario/tests/test_views_sin_cache.py -q
# NoReverseMatch (las rutas nuevas); el caso de inventario:existencias pasa desde el paso 1
dtest apps/inventario/tests/test_integracion.py -q
# los tests nuevos: NoReverseMatch; los de TK-03 siguen en verde
docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" \
    -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e e2e/test_movimientos.py -q
# 404 en /inventario/entradas/
```

Así avanza el rojo con cada paso:

| Al terminar | Comando | Resultado esperado |
|---|---|---|
| Paso 3 (selector) | `dtest apps/inventario/tests/test_selectors.py -q` | Todos pasan |
| Paso 4 (formularios) | `dtest apps/inventario/tests/test_formularios.py -q` | Todos pasan |
| Paso 5 (vistas y URLs) | `dtest apps/inventario/tests/test_views_movimientos.py apps/inventario/tests/test_views_historial.py -q` | Pasan los de permisos y redirección; los que leen HTML fallan con `TemplateDoesNotExist` |
| Paso 6 (plantillas) | El mismo comando, más `test_views_sin_cache.py` | Todos pasan, salvo `test_acciones_por_renglon_*` |
| Paso 7 (acciones y menú) | `dtest apps/inventario -q -m "not e2e"` | Todos pasan |
| Paso 8 (integración) | `dtest -m integracion -q` | Todos pasan |

### Paso 3. El selector del historial (≈ 30 min)

En `app/apps/inventario/selectors.py`, junto a `buscar_existencias`:

```python
from django.db.models import Exists, OuterRef, Q

from .models import Movimiento


def movimientos_con_detalle() -> QuerySet[Movimiento]:
    """Movimientos con todo lo que muestra el historial, sin N+1, y tiene_correccion.

    tiene_correccion es True si otro Movimiento lo corrige (corrige_a apunta a él). Lo usan el
    historial y la confirmación de la corrección.
    """
    return Movimiento.objects.select_related(
        "medicamento__presentacion",
        "entidad_origen__residente",
        "entidad_destino__residente",
        "motivo_baja",
        "usuario",
    ).annotate(tiene_correccion=Exists(Movimiento.objects.filter(corrige_a=OuterRef("pk"))))


def historial_movimientos(
    *, entidad: Entidad, medicamento: Medicamento | None = None
) -> QuerySet[Movimiento]:
    """Movimientos en los que la Entidad es origen o destino, del más reciente al más antiguo.

    Ejemplo, con el mock:
        historial_movimientos(entidad=maria)  # 24, 23, 22, 16, 15, 6, 5 (ids)
        historial_movimientos(entidad=maria, medicamento=metformina)  # 24, 23, 22, 15, 5
    """
    movimientos = movimientos_con_detalle().filter(
        Q(entidad_origen=entidad) | Q(entidad_destino=entidad)
    )
    if medicamento is not None:
        movimientos = movimientos.filter(medicamento=medicamento)
    return movimientos.order_by("-fecha_hora", "-id")
```

- El `OR` sobre origen y destino lo resuelve PostgreSQL con `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha` (consulta c de la sección 3.3), combinados con un *BitmapOr*. Lo fija un test `lento` (sección 3.1).
- El `-id` desempata 2 movimientos con la misma hora, para que la paginación sea estable.
- TK-07 lo reutilizará para "los movimientos del período" de un renglón del conteo (punto de integración 17). Si necesita fechas, agrega `desde` y `hasta` opcionales en su ticket, sin cambiar lo que ya devuelve.

### Paso 4. Los formularios (≈ 1 h)

En `app/apps/inventario/forms.py`. Los campos se llaman como los argumentos del servicio, salvo `motivo_baja` (el servicio lo recibe como `motivo`), que es el `campo` que dan las excepciones de TK-02 (pendiente 1):

```python
import re
from decimal import Decimal

from apps.inventario.models import MotivoBaja, Movimiento
from apps.inventario.services import CLAVE_CORRECCION, LARGO_ENTREGADO_POR

MENSAJE_CANTIDAD = "La cantidad debe ser mayor a 0 y tener máximo 2 decimales."
# Solo dígitos ASCII: \d también aceptaría dígitos de otros alfabetos (pendiente de TK-02)
FORMATO_CANTIDAD = re.compile(r"[0-9]{1,8}(\.[0-9]{1,2})?")


def entidades_ordenadas():
    """El Hogar primero y después los residentes por apellidos y nombres, sin acentos (TK-03)."""
    return Entidad.objects.select_related("residente").order_by(
        "tipo",
        sin_acentos("residente__primer_apellido"),
        sin_acentos("residente__primer_nombre"),
        sin_acentos("residente__segundo_apellido"),
        sin_acentos("residente__segundo_nombre"),
        "id",
    )


def entidades_activas():
    """Las que pueden recibir medicamento: el Hogar y los residentes activos (HU-01)."""
    return entidades_ordenadas().filter(Q(tipo="HOGAR") | Q(residente__estado="ACTIVO"))


def medicamentos_ordenados():
    return Medicamento.objects.select_related("presentacion").order_by(
        sin_acentos("nombre_comercial"), "concentracion", "id"
    )


class MedicamentoChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, medicamento) -> str:
        texto = f"{medicamento} · {medicamento.presentacion}"  # "Losartán 50 mg · tableta"
        return texto if medicamento.activo else f"{texto} (dado de baja)"


class MotivoChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, motivo) -> str:
        return motivo.descripcion


class CantidadField(forms.CharField):
    """Cantidad en dosis: dígitos ASCII y, si acaso, un punto con 1 o 2 decimales.

    Ejemplo: "0.5" -> Decimal("0.5"). Rechaza "1_0", "١٠", "-3", "0", "1.234" y "abc", que
    Decimal (y el DecimalField de Django) aceptan o convierten sin avisar.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("label", "Cantidad (dosis)")
        kwargs.setdefault(
            "widget",
            forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off", "maxlength": 11}),
        )
        super().__init__(**kwargs)

    def to_python(self, value):
        texto = super().to_python(value)  # CharField recorta los espacios
        if texto in self.empty_values:
            return None
        if not FORMATO_CANTIDAD.fullmatch(texto) or Decimal(texto) <= 0:
            raise forms.ValidationError(MENSAJE_CANTIDAD, code="cantidad")
        return Decimal(texto)


class FormularioBootstrap(forms.Form):
    """Clases de Bootstrap en cada control, y aria-invalid e is-invalid en los campos con error."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            clase = "form-select" if isinstance(campo.widget, forms.Select) else "form-control"
            campo.widget.attrs.setdefault("class", clase)

    def add_error(self, field, error):
        # También lo llama la vista con el error del servicio: así el campo queda marcado
        super().add_error(field, error)
        for nombre in self.errors:
            if nombre in self.fields:
                attrs = self.fields[nombre].widget.attrs
                attrs["aria-invalid"] = "true"
                if "is-invalid" not in attrs["class"]:
                    attrs["class"] += " is-invalid"


class EntradaForm(FormularioBootstrap):
    destino = EntidadChoiceField(label="Para (residente u Hogar)", queryset=Entidad.objects.none())
    medicamento = MedicamentoChoiceField(label="Medicamento", queryset=Medicamento.objects.none())
    cantidad = CantidadField()
    origen_entrada = forms.ChoiceField(label="Quién lo entregó", choices=Movimiento.OrigenEntrada.choices)
    entregado_por = forms.CharField(label="Nombre de quien lo entregó", max_length=LARGO_ENTREGADO_POR)
    nota = forms.CharField(label="Nota", required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["destino"].queryset = entidades_activas()
        self.fields["medicamento"].queryset = medicamentos_ordenados().filter(activo=True)


class TransferenciaForm(FormularioBootstrap):
    origen = EntidadChoiceField(label="De", queryset=Entidad.objects.none())
    destino = EntidadChoiceField(label="Para", queryset=Entidad.objects.none())
    medicamento = MedicamentoChoiceField(label="Medicamento", queryset=Medicamento.objects.none())
    cantidad = CantidadField()
    nota = forms.CharField(label="Nota", required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # El origen puede ser un residente egresado, que cede sus sobrantes (HU-01)
        self.fields["origen"].queryset = entidades_ordenadas()
        self.fields["destino"].queryset = entidades_activas()
        self.fields["medicamento"].queryset = medicamentos_ordenados().filter(activo=True)


class BajaForm(FormularioBootstrap):
    origen = EntidadChoiceField(label="De (residente u Hogar)", queryset=Entidad.objects.none())
    medicamento = MedicamentoChoiceField(label="Medicamento", queryset=Medicamento.objects.none())
    cantidad = CantidadField()
    motivo_baja = MotivoChoiceField(label="Motivo", queryset=MotivoBaja.objects.none())
    nota = forms.CharField(label="Nota", required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["origen"].queryset = entidades_ordenadas()
        # También un medicamento dado de baja del catálogo: sus sobrantes se pueden retirar
        self.fields["medicamento"].queryset = medicamentos_ordenados()
        # CORRECCION es solo de las correcciones (MotivoReservado, TK-02)
        self.fields["motivo_baja"].queryset = (
            MotivoBaja.objects.filter(activo=True).exclude(clave=CLAVE_CORRECCION).order_by("descripcion")
        )


class CorreccionForm(FormularioBootstrap):
    nota = forms.CharField(label="Nota (opcional)", required=False, widget=forms.Textarea(attrs={"rows": 2}))


class FiltroHistorialForm(forms.Form):
    """Filtros del historial, por GET. Sin entidad, la pantalla pide elegir una."""

    entidad = EntidadChoiceField(
        label="Residente u Hogar", required=False, empty_label="Elige…", queryset=Entidad.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    medicamento = MedicamentoChoiceField(
        label="Medicamento", required=False, empty_label="Todos", queryset=Medicamento.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["entidad"].queryset = entidades_ordenadas()
        self.fields["medicamento"].queryset = medicamentos_ordenados()
```

- **Por qué no se valida en el formulario que origen y destino sean distintos:** es una regla de negocio, y la aplica el servicio (`MismaEntidad`). La vista pone su mensaje en el campo "Para". Así la regla vive en un solo lugar, también para la API V2.
- **El destino no ofrece residentes egresados ni fallecidos:** si uno llega igual en el `POST`, Django responde "Escoja una opción válida", y el servicio lo rechazaría de todos modos (`EntidadInactiva`).
- `FiltroExistenciasForm` (TK-03) pasa a usar `entidades_ordenadas()` en su `__init__`, sin cambiar su orden. Sus tests lo protegen.

### Paso 5. Las vistas y las URLs (≈ 1.5 h)

En `app/apps/inventario/views.py`:

```python
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.functional import cached_property
from django.views.generic import FormView

from apps.vistas import HtmxLoginMixin, PaginaToleranteMixin, SinCacheMixin

from . import services
from .exceptions import (
    DatoInvalido, EntidadInactiva, ErrorInventario, ExistenciaInsuficiente,
    MedicamentoInactivo, MismaEntidad, MotivoReservado,
)
from .forms import BajaForm, CorreccionForm, EntradaForm, FiltroHistorialForm, TransferenciaForm
from .selectors import historial_movimientos, movimientos_con_detalle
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
    return f"{reverse('inventario:historial')}?entidad={entidad.pk}"


class FormularioHtmxMixin(HtmxLoginMixin):
    """Con HTMX, un error responde solo el formulario, y guardar responde HX-Redirect (PRG)."""

    fragmento: str

    def get_template_names(self):
        return [self.fragmento] if self.es_fragmento() else [self.template_name]

    def redirigir(self, url):
        return HttpResponseClientRedirect(url) if self.es_fragmento() else redirect(url)


class RegistrarMovimientoView(
    SinCacheMixin, FormularioHtmxMixin, LoginRequiredMixin, PermissionRequiredMixin, FormView
):
    """Base de los 3 formularios de HU-01. Cada hija dice qué servicio llama y a dónde vuelve."""

    permission_required = "inventario.add_movimiento"  # solo Lectura y escritura
    template_name = "inventario/movimiento_form.html"
    fragmento = "inventario/_movimiento_form.html"
    titulo = ""

    def get_initial(self):
        # Prellenado por la URL (punto de integración 15): ?origen=1&medicamento=5&cantidad=1
        campos = self.get_form_class().base_fields
        return {nombre: valor for nombre, valor in self.request.GET.items() if nombre in campos}

    def get_context_data(self, **kwargs):
        return super().get_context_data(titulo=self.titulo, **kwargs)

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
        return f"Entrada registrada: {dosis(m.cantidad)} dosis de {m.medicamento} para {m.entidad_destino}."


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
        return services.dar_de_baja(motivo=motivo_baja, **datos)

    def entidad_afectada(self, movimiento):
        return movimiento.entidad_origen

    def mensaje_exito(self, m) -> str:
        return (
            f"Baja registrada: {dosis(m.cantidad)} dosis de {m.medicamento} "
            f"de {m.entidad_origen} ({m.motivo_baja.descripcion})."
        )


class HistorialView(
    SinCacheMixin, HtmxLoginMixin, PaginaToleranteMixin, LoginRequiredMixin, PermissionRequiredMixin, ListView
):
    """Historial de movimientos de una Entidad (HU-01): lo ven los 2 grupos.

    Los filtros son en vivo, como en Existencias: a HTMX le responde solo los resultados, y a la
    restauración del historial, la página completa.
    """

    permission_required = "inventario.view_movimiento"
    context_object_name = "movimientos"
    paginate_by = 20

    def get(self, request, *args, **kwargs):
        self.form = FiltroHistorialForm(request.GET)
        return super().get(request, *args, **kwargs)

    def get_template_names(self):
        if self.es_fragmento():
            return ["inventario/_historial_resultados.html"]
        return ["inventario/historial.html"]

    def get_queryset(self):
        if not self.form.is_valid() or self.form.cleaned_data["entidad"] is None:
            return Movimiento.objects.none()  # la pantalla pide elegir una entidad
        return historial_movimientos(**self.form.cleaned_data)

    def get_context_data(self, **kwargs):
        entidad = self.form.cleaned_data.get("entidad") if self.form.is_valid() else None
        return super().get_context_data(form=self.form, entidad=entidad, **kwargs)


class CorreccionView(SinCacheMixin, FormularioHtmxMixin, LoginRequiredMixin, PermissionRequiredMixin, FormView):
    """Confirmación (GET) y registro (POST) de la corrección de un Movimiento (HU-01)."""

    permission_required = "inventario.add_movimiento"
    form_class = CorreccionForm
    template_name = "inventario/correccion.html"
    fragmento = "inventario/_correccion_form.html"

    @cached_property
    def movimiento(self):
        return get_object_or_404(movimientos_con_detalle(), pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        return super().get_context_data(movimiento=self.movimiento, **kwargs)

    def form_valid(self, form):
        original = self.movimiento
        try:
            correccion = services.corregir(
                usuario=self.request.user, movimiento=original, nota=form.cleaned_data["nota"]
            )
        except ErrorInventario as error:
            form.add_error(None, error.mensaje)
            return self.form_invalid(form)
        messages.success(
            self.request,
            f"Corrección registrada: el movimiento #{original.pk} quedó corregido con el #{correccion.pk}.",
        )
        entidad = original.entidad_destino if original.tipo == Movimiento.Tipo.ENTRADA else original.entidad_origen
        return self.redirigir(url_historial(entidad))
```

En `app/apps/inventario/urls.py` (la app se incluye en la raíz, así que las rutas llevan `inventario/`, como dice HU-01):

```python
urlpatterns = [
    path("existencias/", ExistenciasView.as_view(), name="existencias"),
    path("inventario/entradas/", EntradaView.as_view(), name="entrada"),
    path("inventario/transferencias/", TransferenciaView.as_view(), name="transferencia"),
    path("inventario/bajas/", BajaView.as_view(), name="baja"),
    path("inventario/movimientos/", HistorialView.as_view(), name="historial"),
    path("inventario/movimientos/<int:pk>/correccion/", CorreccionView.as_view(), name="correccion"),
]
```

- **Permisos.** Sin sesión, la vista redirige al login (`302`, o `HX-Redirect` si es HTMX). Con sesión y sin permiso (`consulta.demo` en un formulario), responde `403`, también a un `POST` directo: la autorización está en la vista, no solo en los botones (ADR-0021).
- **El permiso se revisa antes de buscar el Movimiento:** `consulta.demo` recibe `403` también con un `pk` inexistente, y `operador.demo`, `404`.
- **Errores con `200`:** HTMX 2 no reemplaza el contenido con una respuesta `4xx`. Por eso un formulario con errores responde `200`, como en Django sin HTMX.

### Paso 6. Las plantillas (≈ 2 h)

`templates/inventario/_movimiento_form.html`: el formulario completo, que también es el fragmento que responde la vista con errores:

```django
{% load inventario_extras %}
<form id="formulario-movimiento"
      class="formulario-movimiento"
      method="post"
      action="{{ request.get_full_path }}"
      hx-post="{{ request.get_full_path }}"
      hx-target="this"
      hx-swap="outerHTML"
      hx-sync="this:drop"
      hx-disabled-elt="find button[type='submit']"
      novalidate>
  {% csrf_token %}
  {% if form.non_field_errors %}
    <div class="alert alert-danger" role="alert" data-test="error-formulario">
      {% for error in form.non_field_errors %}{{ error }}{% endfor %}
    </div>
  {% endif %}
  {% for campo in form %}
    <div class="mb-3">
      <label for="{{ campo.id_for_label }}" class="form-label">{{ campo.label }}</label>
      {{ campo }}
      {% for error in campo.errors %}
        <div class="invalid-feedback d-block" data-test="error-{{ campo.name }}">{{ error }}</div>
      {% endfor %}
    </div>
  {% endfor %}
  <div class="d-flex flex-wrap gap-2">
    <button type="submit" class="btn btn-primary">Guardar</button>
    <a class="btn btn-outline-secondary" href="{{ url_cancelar }}">Cancelar</a>
  </div>
</form>
```

- **`hx-sync="this:drop"`** descarta un segundo envío mientras el primero viaja, y **`hx-disabled-elt`** desactiva "Guardar" mientras tanto. Juntos cumplen el escenario "Doble clic al guardar" sin JavaScript propio (ADR-0002). El e2e lo prueba con un doble clic real.
- **`novalidate`:** los errores los da el servidor, con los textos de HU-01, igual que en TK-03.
- **El `action`** conserva la consulta del prellenado. Al guardar, el `POST` lleva los valores del formulario, no los de la URL.

`templates/inventario/movimiento_form.html`:

```django
{% extends "base.html" %}
{% block title %}{{ titulo }}{% endblock %}
{% block content %}
  <h1 class="h3 mb-3">{{ titulo }}</h1>
  <div class="row">
    <div class="col-lg-7">{% include "inventario/_movimiento_form.html" %}</div>
  </div>
{% endblock %}
```

`templates/inventario/historial.html`: el filtro en vivo y el contenedor de los resultados, como `existencias.html` de TK-03:

```django
{% extends "base.html" %}
{% block title %}Historial de movimientos{% endblock %}
{% block content %}
  <h1 class="h3 mb-3">Historial de movimientos</h1>
  {# Al cambiar un filtro, HTMX pide solo los resultados y pone los filtros en la URL; sin #}
  {# JavaScript, el botón de noscript envía el formulario y llega la página completa #}
  <form id="filtro-historial"
        method="get"
        action="{% url 'inventario:historial' %}"
        class="row g-2 align-items-end mb-3"
        hx-get="{% url 'inventario:historial' %}"
        hx-target="#resultados-historial"
        hx-push-url="true"
        hx-sync="this:replace"
        hx-trigger="change, submit">
    <div class="col-12 col-md-5">
      <label for="{{ form.entidad.id_for_label }}" class="form-label">{{ form.entidad.label }}</label>
      {{ form.entidad }}
    </div>
    <div class="col-12 col-md-5">
      <label for="{{ form.medicamento.id_for_label }}" class="form-label">{{ form.medicamento.label }}</label>
      {{ form.medicamento }}
    </div>
    <noscript>
      <div class="col-12 col-md-2"><button type="submit" class="btn btn-primary w-100">Ver</button></div>
    </noscript>
  </form>
  <div id="resultados-historial" aria-live="polite">{% include "inventario/_historial_resultados.html" %}</div>
{% endblock %}
```

`templates/inventario/_historial_resultados.html`: lo que reemplaza HTMX (también lo incluye la página completa). Lleva el nombre de la Entidad, la tabla en escritorio, las tarjetas en el celular y la paginación, como `_resultados.html` de TK-03. Lo esencial:

```django
{% load inventario_extras %}
{% if entidad %}<h2 class="h5 mb-3" data-test="entidad-historial">{{ entidad }}</h2>{% endif %}
{% if not entidad %}
    <p class="text-body-secondary" data-test="sin-entidad">Elige un residente o el Hogar para ver sus movimientos.</p>
  {% elif not movimientos %}
    <p class="text-body-secondary" data-test="sin-movimientos">No hay movimientos con estos filtros.</p>
  {% else %}
    <table class="table table-sm align-middle d-none d-md-table">
      <thead>
        <tr>
          <th scope="col">Fecha</th>
          <th scope="col">Movimiento</th>
          <th scope="col">Medicamento</th>
          <th scope="col" class="text-end">Cantidad</th>
          <th scope="col">Detalle</th>
          <th scope="col">Registró</th>
          <th scope="col"><span class="visually-hidden">Acciones</span></th>
        </tr>
      </thead>
      <tbody>
        {% for m in movimientos %}
          <tr data-test="movimiento" data-movimiento="{{ m.pk }}">
            <td class="text-nowrap">{{ m.fecha_hora|date:"d/m/Y H:i" }}</td>
            <td>
              #{{ m.pk }} {{ m.get_tipo_display }}
              {% if m.corrige_a_id %}<span class="badge text-bg-warning">Corrige #{{ m.corrige_a_id }}</span>{% endif %}
              {% if m.tiene_correccion %}<span class="badge text-bg-secondary">Corregido</span>{% endif %}
            </td>
            <td>{{ m.medicamento }}</td>
            <td class="text-end text-nowrap">
              {% if m.entidad_destino_id == entidad.pk %}+{% else %}−{% endif %}{{ m.cantidad|dosis }} dosis
            </td>
            <td>{% include "inventario/_detalle_movimiento.html" %}</td>
            <td>{{ m.usuario.get_full_name|default:m.usuario.username }}</td>
            <td>
              {% if perms.inventario.add_movimiento and not m.corrige_a_id and not m.tiene_correccion %}
                <a class="btn btn-sm btn-outline-danger" href="{% url 'inventario:correccion' m.pk %}?volver={{ request.get_full_path|urlencode }}">Corregir</a>
              {% endif %}
            </td>
          </tr>
        {% endfor %}
      </tbody>
    </table>
    {# Celular: una tarjeta por movimiento, con el mismo contenido y sin desplazamiento horizontal #}
    {# Paginación: como _resultados.html, con href y hx-get a {% querystring page=... %}, #}
    {# hx-target="#resultados-historial", hx-swap="innerHTML show:#resultados-historial:top" y hx-push-url #}
  {% endif %}
```

- **Por qué en vivo:** el historial solo tiene 2 listas, así que basta `change` (sin la espera de 300 ms ni el aviso de búsqueda corta de Existencias). Es el mismo comportamiento que el usuario ya conoce de Existencias, y en el celular ahorra pulsar "Ver".
- **El `<h1>` no lleva la Entidad,** porque HTMX solo reemplaza `#resultados-historial`: el nombre va en el `<h2>` del fragmento.
- `HtmxLoginMixin` responde `HX-Redirect` al login si la sesión venció al cambiar un filtro, y `SinCacheMixin` pone el `Vary` que evita servir el fragmento como página.

`templates/inventario/_detalle_movimiento.html` (lo usan la tabla, las tarjetas y la confirmación):

```django
{% if m.tipo == "ENTRADA" and m.entregado_por %}
  Entregó {{ m.entregado_por }} ({{ m.get_origen_entrada_display }})
{% elif m.tipo == "TRANSFERENCIA" %}
  {% if m.entidad_destino_id == entidad.pk %}De {{ m.entidad_origen }}{% else %}Para {{ m.entidad_destino }}{% endif %}
{% elif m.tipo == "BAJA" %}
  Motivo: {{ m.motivo_baja.descripcion }}
{% endif %}
{% if m.nota %}<div class="small text-body-secondary text-break">{{ m.nota }}</div>{% endif %}
```

> En la confirmación de la corrección no hay una entidad elegida: pasa la del movimiento con `{% include "inventario/_detalle_movimiento.html" with m=movimiento entidad=movimiento.entidad_origen %}`.

`templates/inventario/correccion.html` muestra el movimiento original con `_detalle_movimiento.html`, el efecto de la corrección y el formulario:

| Original | Texto del efecto |
|---|---|
| Entrada a X | "Se registrará una baja de N dosis de {medicamento} de X, con motivo Corrección de un movimiento." |
| Baja desde X | "Se registrará una entrada de N dosis de {medicamento} a X." |
| Transferencia de X a Y | "Se registrará una transferencia de N dosis de {medicamento} de Y a X." |

- Si `movimiento.corrige_a_id`, en lugar del formulario muestra "Una corrección no se puede corregir.".
- Si `movimiento.tiene_correccion`, muestra "Este movimiento ya fue corregido.".
- Son los mismos textos de `MovimientoEsCorreccion` y `MovimientoYaCorregido`. El servicio los vuelve a validar en el `POST`.

`_correccion_form.html` tiene los mismos atributos HTMX que `_movimiento_form.html`, el campo `nota` y el botón "Confirmar corrección".

En `static/css/app.css` (sin estilos en línea: la CSP solo permite `style-src 'self'`):

```css
/* Formularios de movimientos e historial: controles de al menos 44 px para el dedo (TK-04). */
.formulario-movimiento .form-control,
.formulario-movimiento .form-select,
.formulario-movimiento .btn,
#filtro-historial .form-select,
#filtro-historial .btn,
.acciones-existencia .btn {
  min-height: 44px;
}
```

### Paso 7. Acciones en Existencias y menú (≈ 30 min)

En `templates/inventario/_resultados.html` (TK-03), en la tabla y en las tarjetas, agrega a cada renglón:
- **"Historial":** para los 2 grupos, con `perms.inventario.view_movimiento`.
- **"Entrada", "Transferir" y "Baja":** solo con `perms.inventario.add_movimiento`, y con la entidad y el medicamento ya llenados:

```django
<div class="acciones-existencia d-flex flex-wrap gap-1" data-test="acciones">
  {% if perms.inventario.view_movimiento %}
    <a class="btn btn-sm btn-outline-secondary"
       href="{% url 'inventario:historial' %}?entidad={{ e.entidad_id }}&amp;medicamento={{ e.medicamento_id }}">Historial</a>
  {% endif %}
  {% if perms.inventario.add_movimiento %}
    <a class="btn btn-sm btn-outline-primary"
       href="{% url 'inventario:entrada' %}?destino={{ e.entidad_id }}&amp;medicamento={{ e.medicamento_id }}&amp;volver={{ request.get_full_path|urlencode }}">Entrada</a>
    <a class="btn btn-sm btn-outline-primary"
       href="{% url 'inventario:transferencia' %}?origen={{ e.entidad_id }}&amp;medicamento={{ e.medicamento_id }}&amp;volver={{ request.get_full_path|urlencode }}">Transferir</a>
    <a class="btn btn-sm btn-outline-primary"
       href="{% url 'inventario:baja' %}?origen={{ e.entidad_id }}&amp;medicamento={{ e.medicamento_id }}&amp;volver={{ request.get_full_path|urlencode }}">Baja</a>
  {% endif %}
</div>
```

- **En la tabla,** las acciones van en una columna nueva al final, con el encabezado oculto `<span class="visually-hidden">Acciones</span>`.
- **En la tarjeta,** van debajo de la entidad. `flex-wrap` evita el desplazamiento horizontal a 390 px, y `app.css` les da `min-height: 44px` (`.acciones-existencia .btn`).
- **Una entrada de un residente egresado:** el enlace "Entrada" lo prellena, pero el residente no está entre los destinos activos, así que el formulario pide elegir otro. Es lo esperado (HU-01).

En `templates/base.html`, dentro de `navbar-nav`, después de "Existencias":

```django
{% if perms.inventario.view_movimiento %}
  <li class="nav-item"><a class="nav-link" href="{% url 'inventario:historial' %}">Historial</a></li>
{% endif %}
{% if perms.inventario.add_movimiento %}
  <li class="nav-item"><a class="nav-link" href="{% url 'inventario:entrada' %}">Registrar entrada</a></li>
  <li class="nav-item"><a class="nav-link" href="{% url 'inventario:transferencia' %}">Transferencia</a></li>
  <li class="nav-item"><a class="nav-link" href="{% url 'inventario:baja' %}">Baja</a></li>
{% endif %}
```

### Paso 8. La prueba de integración por HTTP (≈ 30 min)

TK-04 es el primer ticket en el que una **pantalla escribe**. Agrega a `apps/inventario/tests/test_integracion.py` los tests de la sección 3.6, sin tocar los que ya existen. Recorren la ruta completa: formulario → `services.py` → base de datos → pantalla de Existencias → `v_conciliacion_existencia` (el *fixture* `todo_cuadra_al_terminar` ya lo comprueba). En [`integracion.md`](integracion.md), sección 2, agrega una línea que diga que TK-04 amplió la prueba con el flujo por HTTP, y en la sección 3, la prueba de humo con curl (comando 4 de la sección 5 de esta guía).

### Paso 9. Verde, verificación y *pull request* (≈ 1 h)

Ejecuta la sección 5 completa, revisa la lista de la sección 6, actualiza el readme si algo del diseño cambió y abre el PR con la plantilla.

> **Lo implementado difiere de esta guía en estos puntos** (cambio de OpenSpec `tk-04-formularios-movimientos`). Mandan el readme, los ADR y los tests:
> - **Filtros del historial en vivo** (decisión del usuario al aprobar el plan; ya están en la ficha y en los pasos 5 y 6 de esta guía): `historial.html` y `_historial_resultados.html`, con `HtmxLoginMixin` en `HistorialView`.
> - **Etiquetas del filtro del historial** escritas con `<label for>` y `{{ campo.label }}`, no con `label_tag`, que agrega ":" al final (el e2e busca la etiqueta exacta "Medicamento").
> - **El signo de la cantidad** va pegado al número dentro de cada rama del `{% if %}` (`+{{ m.cantidad|dosis }}` y `−{{ m.cantidad|dosis }}`), para que djLint no lo separe en "+ 60".
> - **`CorreccionView.url_volver()`** da el mismo destino a "Cancelar" y al guardado (el historial de la Entidad del original), así la plantilla no calcula la Entidad.
> - **Agregados:** el contador "N movimientos" del historial, el botón "Corregir" de las tarjetas en `.acciones-movimiento` (44 px en `app.css`), `inline-flex` en los botones de las acciones para centrar el texto, y la tarjeta del movimiento original en la confirmación de la corrección.
> - **`integracion.md`:** la prueba de humo de TK-04 va como comando "4b" de su sección 3, porque reutiliza `login()` del comando 4.
> - **Ajustes de la revisión manual** (cambio de OpenSpec `tk-04-ajustes-revision-manual`, decisiones del usuario):
>   - **Nota de hasta 1000 caracteres** en los 4 formularios: `LARGO_NOTA = 1000` (el `maxLength` de `Nota` en `openapi.yaml`) y `max_length=LARGO_NOTA` en `campo_nota()`, que arma la nota de todos. El navegador no deja escribir más (`maxlength`) y el servidor marca "Nota" si llega más larga. `services.py` y la columna `text` no cambian (pendiente de TK-05 para la V2).
>   - **"Cancelar" vuelve a la pantalla de origen** con el parámetro `volver`: las acciones de cada renglón de Existencias (paso 7) y "Corregir" del historial (paso 6) lo agregan con `{{ request.get_full_path|urlencode }}`. `url_segura()` de `views.py` solo lo acepta si es una ruta del mismo sitio (empieza con `/`, no con `//` ni `/\`, y pasa `url_has_allowed_host_and_scheme`), y las vistas lo dan como `url_cancelar`: si no vale, los formularios llevan a Existencias y la corrección al historial de la Entidad. Guardar sigue yendo al historial (punto de integración 15).
> - **Ajustes de la revisión adversarial de `73e8b1d`** (cambio de OpenSpec `tk-04-ajustes-revision`; los *nits* 2 y 6 pasaron a `pendientes.md`):
>   - **"Quién lo entregó"** empieza con la opción vacía ("---------") y es obligatorio: ya no llega "Familiar" elegido de antemano.
>   - **`NotaField`** cambia `\r\n` y `\r` por `\n` antes de validar los 1000 caracteres, como cuenta el `maxlength` del navegador.
>   - **Errores accesibles:** el texto de los errores de cada campo va en `<div id="error-<campo>" role="alert">` (solo si hay errores, con `data-test="error-<campo>"` en cada uno), y `FormularioBootstrap.add_error` pone `aria-describedby="error-<campo>"` en el control y `autofocus` solo en el primero con error, que HTMX enfoca tras el intercambio (sin JavaScript propio).
>   - **Corrección:** el aviso, el efecto y el formulario van en `_correccion.html`, dentro de `<div id="correccion">`; el `<form>` apunta `hx-target="#correccion"` y, ante un error del servicio, la vista relee el Movimiento (borra la `cached_property`) para mostrar su estado actual.
>   - **Historial:** toma la Entidad y el Medicamento de `form.cleaned_data.get(...)`, así un Medicamento inválido se ignora.
>   - **Existencias:** "Entrada" solo con `{% if e.entidad.activa %}`.
>   - **44 px** también en `.pagination .page-link` y en los botones de `#correccion`, y `MESSAGE_STORAGE` con `SessionStorage` (el mensaje lleva el nombre del Residente).
>   - **Tests** de los errores del servicio en su campo: el saldo que pasaría de 99999999.99 y, con `monkeypatch`, los que llegan por una carrera (`EntidadInactiva`, `MedicamentoInactivo` y `MotivoReservado`).

---

## 3. Tests requeridos

Todos usan el mock (`datos_demo`, `demo`) y corren como `app_user` (`como_app_user`), porque las vistas escriben en `movimiento` (`CLAUDE.md`, "Permisos reales en tests"). Los usuarios entran con `client.force_login()`. `demo` no trae a `consulta.demo`: búscalo con `Usuario.objects.get(username="consulta.demo")`. Los archivos de vista llevan `pytestmark = [pytest.mark.django_db, pytest.mark.http]` y un *fixture* `autouse` que, al terminar, exige `v_conciliacion_existencia` vacía.

```python
@pytest.fixture
def operador(client, como_app_user):
    client.force_login(como_app_user.operador)
    return client


@pytest.fixture
def consulta(client, como_app_user):
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    yield
    assert ejecutar_sql("SELECT * FROM v_conciliacion_existencia") == []
```

### 3.1 `test_selectors.py`: el historial (se agregan)

| Test | Qué comprueba |
|---|---|
| `test_historial_del_mas_reciente_al_mas_antiguo` | María: ids `[24, 23, 22, 16, 15, 6, 5]` |
| `test_historial_filtrado_por_medicamento` | María y Metformina: `[24, 23, 22, 15, 5]` |
| `test_historial_incluye_origen_y_destino` | Carmen tiene la transferencia del Hogar (#12, destino) y su consumo de Paracetamol (#21, origen) |
| `test_historial_marca_lo_corregido` | #22 `tiene_correccion=True`, #23 `corrige_a_id=22` y #24 sin ninguna de las 2 |
| `test_historial_sin_n_mas_1` | El mismo número de consultas al recorrer 1 y 7 movimientos, leyendo los campos que muestra la plantilla |
| `test_historial_usa_los_indices_de_movimiento` (`lento`) | `EXPLAIN` con `enable_seqscan = off`: aparecen `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha` |

```python
def test_historial_del_mas_reciente_al_mas_antiguo(como_app_user):
    demo = como_app_user
    ids = list(historial_movimientos(entidad=demo.maria).values_list("id", flat=True))
    assert ids == [24, 23, 22, 16, 15, 6, 5]


def test_historial_marca_lo_corregido(como_app_user):
    por_id = {m.pk: m for m in historial_movimientos(entidad=como_app_user.maria)}
    assert por_id[22].tiene_correccion and por_id[22].corrige_a_id is None
    assert por_id[23].corrige_a_id == 22 and not por_id[23].tiene_correccion
    assert not por_id[24].tiene_correccion and por_id[24].corrige_a_id is None
```

### 3.2 `test_formularios.py`: cantidad y formularios (se agregan)

```python
@pytest.mark.parametrize("texto", ["1_0", "١٠", "-3", "0", "0.00", "1.234", "abc", "1e3", "NaN"])
def test_cantidad_rechaza_lo_que_no_es_una_cantidad(texto):
    # Pendiente de TK-02: Decimal acepta "1_0" (10) y dígitos de otros alfabetos
    campo = CantidadField()
    with pytest.raises(ValidationError) as error:
        campo.clean(texto)
    assert error.value.messages == [MENSAJE_CANTIDAD]


@pytest.mark.parametrize(("texto", "esperado"), [("0.5", "0.5"), (" 30 ", "30"), ("12.25", "12.25")])
def test_cantidad_acepta_dosis_con_hasta_2_decimales(texto, esperado):
    assert CantidadField().clean(texto) == Decimal(esperado)


def test_baja_sin_motivo_marca_el_campo(como_app_user):
    # Scenario: Baja sin motivo (HU-01)
    demo = como_app_user
    form = BajaForm(data={"origen": demo.hogar.pk, "medicamento": demo.med["Paracetamol"].pk, "cantidad": "1"})
    assert not form.is_valid()
    assert form.errors["motivo_baja"] == ["Este campo es obligatorio."]
    assert form.fields["motivo_baja"].widget.attrs["aria-invalid"] == "true"


def test_baja_no_ofrece_el_motivo_correccion(como_app_user):
    claves = {m.clave for m in BajaForm().fields["motivo_baja"].queryset}
    assert "CORRECCION" not in claves and "CONSUMO" in claves


def test_destino_solo_entidades_activas(como_app_user):
    demo = como_app_user
    Residente.objects.filter(pk=demo.jose.pk).update(estado="EGRESADO", fecha_baja=date(2026, 10, 20))
    destinos = set(EntradaForm().fields["destino"].queryset.values_list("pk", flat=True))
    assert demo.jose.pk not in destinos and demo.hogar.pk in destinos
    # Como origen sí aparece: puede ceder sus sobrantes
    assert demo.jose.pk in set(TransferenciaForm().fields["origen"].queryset.values_list("pk", flat=True))
```

> El `update()` corre como `app_user`, que tiene `UPDATE` sobre `residente` (HB-03): así egresa un residente la aplicación. `fecha_baja` es obligatoria fuera de `ACTIVO` (`ck_residente_*`, HB-06).

### 3.3 `test_views_movimientos.py`: los 3 formularios (nuevo)

| Test | Scenario o criterio | Qué comprueba |
|---|---|---|
| `test_entrada_entregada_por_un_familiar` | HU-01, "Entrada entregada por un familiar" | `POST` → `302` a `historial?entidad=103`; Eutirox de Carmen 63; el movimiento guarda a `operador.demo`, la hora y "Rosa Torres"; el mensaje de éxito |
| `test_transferencia_del_hogar_a_un_residente` | HU-01, "Transferencia del Hogar a un residente" | Hogar 70 y Carmen 24; un solo movimiento `TRANSFERENCIA` |
| `test_baja_mayor_que_la_existencia` | HU-01, "Baja mayor que la existencia" | `200`; en el campo `cantidad`, "Existencia insuficiente: hay 1 dosis disponible."; no se crea el movimiento y el saldo sigue en 1 |
| `test_baja_sin_motivo` | HU-01, "Baja sin motivo" | `200`, "Este campo es obligatorio." en `motivo_baja`, sin movimiento |
| `test_transferencia_a_la_misma_entidad` | HU-01, "Transferencia a la misma entidad" | En el campo `destino`, "El origen y el destino deben ser distintos." |
| `test_entrada_a_un_residente_egresado` | HU-01, regla de destino activo | José Luis egresado: el `POST` con `destino=102` marca `destino` y no crea nada |
| `test_transferencia_desde_un_residente_egresado` | HU-01, regla de sobrantes | José Luis egresado cede 10 Cozaar al Hogar: `302` |
| `test_solo_lectura_recibe_403` | HU-01, "Usuario de solo lectura" | `consulta.demo`: `GET` y `POST` a `/inventario/bajas/` → `403`, sin movimiento |
| `test_sin_sesion_va_al_login` | ADR-0021 | `302` al login con `next`; con `HX-Request`, `HX-Redirect` |
| `test_con_htmx_el_error_responde_solo_el_formulario` | Descripción técnica 3 | Con `HX-Request`: `200`, el HTML empieza con `<form id="formulario-movimiento"` y no trae `<html` |
| `test_con_htmx_guardar_responde_hx_redirect` | PRG con HTMX | `HX-Redirect` al historial y ningún `302` |
| `test_prellenado_por_la_url` | Punto de integración 15 | `GET /inventario/bajas/?origen=1&medicamento=5&cantidad=1&nota=Diferencia%20del%20conteo%20%232` → el `<select>` con el Hogar y Omeprazol elegidos, `value="1"` y la nota |
| `test_formularios_con_label_y_sin_javascript_en_linea` | ADR-0002 | Cada campo tiene su `<label for>`; ningún `<script>` sin `src` ni atributo `on...=` |

```python
URL_BAJA = reverse("inventario:baja")


def test_baja_mayor_que_la_existencia(operador, demo):
    # Scenario: Baja mayor que la existencia (HU-01)
    atorvastatina = demo.med["Atorvastatina"]
    antes = Movimiento.objects.count()
    respuesta = operador.post(URL_BAJA, {
        "origen": demo.maria.pk, "medicamento": atorvastatina.pk, "cantidad": "5",
        "motivo_baja": demo.motivo["CONSUMO"].pk,
    })
    assert respuesta.status_code == 200
    assert respuesta.context["form"].errors["cantidad"] == ["Existencia insuficiente: hay 1 dosis disponible."]
    assert Movimiento.objects.count() == antes
    assert saldo(demo.maria, atorvastatina) == Decimal("1")


def test_entrada_entregada_por_un_familiar(operador, demo):
    # Scenario: Entrada entregada por un familiar (HU-01)
    eutirox = demo.med["Eutirox"]
    respuesta = operador.post(reverse("inventario:entrada"), {
        "destino": demo.carmen.pk, "medicamento": eutirox.pk, "cantidad": "30",
        "origen_entrada": "FAMILIAR", "entregado_por": "Rosa Torres",
    })
    assert respuesta.status_code == 302
    assert respuesta["Location"] == f"{reverse('inventario:historial')}?entidad={demo.carmen.pk}"
    assert saldo(demo.carmen, eutirox) == Decimal("63")
    entrada = Movimiento.objects.latest("id")
    assert (entrada.usuario, entrada.entregado_por) == (demo.operador, "Rosa Torres")
    historial = operador.get(respuesta["Location"])
    assert "Entrada registrada: 30 dosis de Eutirox 100 mcg para Carmen Torres Vega." in historial.content.decode()


def test_solo_lectura_recibe_403(consulta, demo):
    # Scenario: Usuario de solo lectura (HU-01)
    antes = Movimiento.objects.count()
    assert consulta.get(URL_BAJA).status_code == 403
    respuesta = consulta.post(URL_BAJA, {
        "origen": demo.hogar.pk, "medicamento": demo.med["Paracetamol"].pk, "cantidad": "1",
        "motivo_baja": demo.motivo["CONSUMO"].pk,
    })
    assert respuesta.status_code == 403
    assert Movimiento.objects.count() == antes


def test_con_htmx_guardar_responde_hx_redirect(operador, demo):
    respuesta = operador.post(URL_BAJA, {
        "origen": demo.hogar.pk, "medicamento": demo.med["Paracetamol"].pk, "cantidad": "2",
        "motivo_baja": demo.motivo["CONSUMO"].pk,
    }, headers={"HX-Request": "true"})
    assert respuesta.status_code == 200
    assert respuesta["HX-Redirect"] == f"{reverse('inventario:historial')}?entidad={demo.hogar.pk}"
```

> El texto exacto de `str(Entidad)` y de `str(Medicamento)` viene de HB-06 y HB-05 ("Carmen Torres Vega", "Eutirox 100 mcg"). Si no coincide, ajusta el test al `__str__` real, no al revés.

### 3.4 `test_views_historial.py`: historial y corrección (nuevo)

| Test | Scenario o criterio | Qué comprueba |
|---|---|---|
| `test_historial_de_maria` | Descripción técnica 4 | Los 7 movimientos en orden, con "+60" en la entrada #5 y "−58" en la baja #15 |
| `test_historial_sin_entidad_pide_elegir` | Descripción técnica 4 | "Elige un residente o el Hogar para ver sus movimientos." y ninguna consulta a `movimiento` |
| `test_historial_con_htmx_devuelve_solo_los_resultados` | Descripción técnica 4, filtros en vivo | Con `HX-Request`: `200`, los renglones de María, el `<h2>` con su nombre y sin `<html` ni el formulario `#filtro-historial` |
| `test_historial_restaurar_devuelve_la_pagina_completa` | Descripción técnica 4, filtros en vivo | Con `HX-Request` y `HX-History-Restore-Request`: la página completa, con `<html` y `#filtro-historial` |
| `test_historial_sin_sesion_en_htmx_redirige_la_pagina_entera` | Descripción técnica 4, filtros en vivo | Sin sesión y con `HX-Request`: `HX-Redirect` al login con la consulta en `next`; sin `HX-Request`, `302` |
| `test_historial_filtro_en_vivo_y_paginacion` | Descripción técnica 4, filtros en vivo | El formulario lleva `hx-get`, `hx-target="#resultados-historial"`, `hx-push-url` y el botón "Ver" dentro de `<noscript>`; con 25 movimientos, los enlaces de página llevan `hx-get` y conservan la Entidad |
| `test_corregir_no_aparece_en_lo_ya_corregido` | HU-01, "Corrección de una captura errónea" | En el historial de María, el enlace "Corregir" aparece en #24 y no en #22 ni en #23; #23 dice "Corrige #22" |
| `test_correccion_de_una_captura_erronea` | HU-01, "Corrección de una captura errónea" | Una entrada errónea de 300 Eutirox a Carmen; la confirmación dice "Se registrará una baja de 300 dosis de Eutirox 100 mcg de Carmen Torres Vega, con motivo Corrección de un movimiento."; el `POST` → `302`, Eutirox vuelve a 33, el historial tiene los 2 y ninguno ofrece "Corregir" |
| `test_corregir_2_veces` | `MovimientoYaCorregido` | La confirmación de #22 dice "Este movimiento ya fue corregido." sin botón; un `POST` directo responde `200` con ese mensaje, sin movimiento nuevo |
| `test_corregir_una_correccion` | `MovimientoEsCorreccion` | #23: "Una corrección no se puede corregir." |
| `test_corregir_una_entrada_ya_consumida` | `ExistenciaInsuficiente` | Entrada de 10, baja de 10 y corregir la entrada: el mensaje del servicio arriba del formulario |
| `test_historial_para_solo_lectura_sin_corregir` | HU-01, "Usuario de solo lectura" | `consulta.demo` ve el historial (`200`) sin ningún "Corregir"; la confirmación y el `POST` de la corrección → `403` |
| `test_correccion_de_un_movimiento_inexistente` | Descripción técnica 5 | `operador.demo`: `404`; `consulta.demo`: `403` |

### 3.5 `test_views_sin_cache.py`: ninguna pantalla se guarda en el navegador (nuevo)

```python
PANTALLAS = [
    ("inventario:existencias", {}),
    ("inventario:entrada", {}),
    ("inventario:transferencia", {}),
    ("inventario:baja", {}),
    ("inventario:historial", {}),
    ("inventario:correccion", {"pk": 24}),
]


@pytest.mark.parametrize(("nombre", "kwargs"), PANTALLAS)
def test_ninguna_pantalla_se_guarda_en_el_navegador(operador, nombre, kwargs):
    # Revisión acotada de TK-03, menor 4 (ADR-0002, ADR-0021)
    respuesta = operador.get(reverse(nombre, kwargs=kwargs))
    assert respuesta.status_code == 200
    assert "no-store" in respuesta["Cache-Control"]
    assert {"HX-Request", "HX-History-Restore-Request"} <= {
        v.strip() for v in respuesta["Vary"].split(",")
    }


@pytest.mark.parametrize(("nombre", "kwargs"), PANTALLAS)
def test_tampoco_la_redireccion_al_login(client, datos_demo, nombre, kwargs):
    respuesta = client.get(reverse(nombre, kwargs=kwargs))
    assert respuesta.status_code == 302
    assert "no-store" in respuesta["Cache-Control"]
```

> Cuando TK-07, TK-09 y TK-11 agreguen pantallas, agregan su URL a `PANTALLAS`.

### 3.6 `test_integracion.py`: el flujo completo por HTTP (se agregan)

```python
def test_lo_que_se_registra_en_los_formularios_aparece_en_la_pantalla(cliente, demo):
    # Integración de TK-04: formulario → services.py (TK-02) → base (TK-01) → Existencias (TK-03)
    cliente.force_login(demo.operador)
    eutirox = demo.med["Eutirox"]
    respuesta = cliente.post(reverse("inventario:entrada"), {
        "destino": demo.carmen.pk, "medicamento": eutirox.pk, "cantidad": "30",
        "origen_entrada": "FAMILIAR", "entregado_por": "Rosa Torres",
    })
    assert respuesta.status_code == 302
    assert ("Eutirox", Decimal("63")) in [(m, s) for _, m, s in pantalla(cliente, entidad=demo.carmen.pk)]
    entrada = Movimiento.objects.latest("id")
    assert cliente.post(reverse("inventario:correccion", args=[entrada.pk])).status_code == 302
    assert ("Eutirox", Decimal("33")) in [(m, s) for _, m, s in pantalla(cliente, entidad=demo.carmen.pk)]
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía


def test_una_baja_rechazada_en_el_formulario_no_cambia_nada(cliente, demo):
    cliente.force_login(demo.operador)
    respuesta = cliente.post(reverse("inventario:baja"), {
        "origen": demo.maria.pk, "medicamento": demo.med["Atorvastatina"].pk, "cantidad": "5",
        "motivo_baja": demo.motivo["CONSUMO"].pk,
    })
    assert respuesta.status_code == 200
    assert ("Atorvastatina", Decimal("1")) in [(m, s) for _, m, s in pantalla(cliente, entidad=demo.maria.pk)]
```

### 3.7 `app/e2e/test_movimientos.py`: Playwright como `operador.demo` (nuevo)

Con `pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]` y un *fixture* `pagina_operador` igual al `pagina` de `test_existencias.py`, pero con `operador.demo` / `DemoEscritura2026!`. Recoge las excepciones de JavaScript y las violaciones de CSP y exige que no haya ninguna.

| Test | Scenario o criterio | Qué hace |
|---|---|---|
| `test_registrar_una_entrada` | HU-01, entrada | Llena el formulario, pulsa "Guardar", llega a `historial?entidad=103` con el mensaje de éxito y "+30" en el primer renglón |
| `test_doble_clic_registra_un_solo_movimiento` | HU-01, "Doble clic al guardar" | `dblclick()` en "Guardar" de una baja de 1 Paracetamol del Hogar; al llegar al historial, `Movimiento.objects.filter(nota="doble clic").count() == 1` |
| `test_el_error_del_servicio_aparece_sin_recargar` | Descripción técnica 3 | Baja de 5 Atorvastatina de María: el mensaje aparece en `[data-test=error-cantidad]`, la marca `window.__sin_recarga` sigue y la URL no cambia |
| `test_corregir_desde_el_historial` | HU-01, corrección | Entrada de 300 Eutirox a Carmen (por el servicio, desde el hilo de la prueba); en su historial pulsa "Corregir" y "Confirmar corrección"; el mensaje de éxito y ningún "Corregir" en esos 2 renglones |
| `test_filtros_del_historial_en_vivo` | Descripción técnica 4, filtros en vivo | En el historial de María, elige Metformina: quedan 5 renglones, la URL lleva `medicamento=1` y la marca `window.__sin_recarga` sigue (no se recargó la página) |
| `test_acciones_de_existencias_prellenan_el_formulario` | Pendiente de TK-03 | Busca "eutirox", pulsa "Baja" en el renglón de Carmen: el formulario trae a Carmen y Eutirox elegidos |
| `test_formulario_en_el_celular` | HU-01, requisito no funcional | A 390 × 844: sin desplazamiento horizontal en el formulario de entrada ni en Existencias con las acciones visibles, y cada control mide ≥ 44 px |

```python
def test_doble_clic_registra_un_solo_movimiento(pagina_operador, live_server, demo_e2e):
    pagina = pagina_operador
    pagina.goto(f"{live_server.url}/inventario/bajas/?origen=1&medicamento={demo_e2e.paracetamol}")
    pagina.get_by_label("Cantidad (dosis)").fill("1")
    pagina.get_by_label("Motivo").select_option(label="Consumo / administración")
    pagina.get_by_label("Nota").fill("doble clic")
    pagina.get_by_role("button", name="Guardar").dblclick()
    expect(pagina).to_have_url(re.compile(r"/inventario/movimientos/\?entidad=1$"))
    assert Movimiento.objects.filter(nota="doble clic").count() == 1
```

> `demo_e2e` es un *fixture* local del archivo con los ids que el test necesita (`Medicamento.objects.get(nombre_comercial="Paracetamol").pk`), porque `demo` no está pensado para `transaction=True`. Las etiquetas de los motivos son la `descripcion` de los motivos semilla (`inventario/0002_motivos_baja`): "Consumo / administración", "Merma", "Corrección de un movimiento"...

---

## 4. Criterios de calidad

| Criterio | Cómo se comprueba |
|---|---|
| La vista no tiene reglas de negocio: solo llama a `services.py` y traduce sus excepciones | Revisión del PR: ninguna vista ni formulario compara saldos ni estados; `git grep -n "\.save()\|objects.create" apps/inventario/views.py apps/inventario/forms.py` sin resultados |
| Cada error del servicio aparece en su campo, con el texto de HU-01 | Tests de la sección 3.3 |
| PRG: guardar siempre redirige; recargar el historial no repite el movimiento | `test_entrada_entregada_por_un_familiar` y `test_con_htmx_guardar_responde_hx_redirect` |
| El doble clic no duplica | `test_doble_clic_registra_un_solo_movimiento` |
| Autorización en el servidor: `403` a un `POST` directo de *Solo lectura* | `test_solo_lectura_recibe_403` |
| Sin JavaScript propio ni en línea; sin estilos en línea | `test_formularios_con_label_y_sin_javascript_en_linea` y consola sin violaciones de CSP en los e2e |
| Ninguna pantalla se guarda en el navegador | `test_views_sin_cache.py` |
| Sin N+1 en el historial | `test_historial_sin_n_mas_1` |
| *Responsive* a 390 px y controles ≥ 44 px | `test_formulario_en_el_celular` |
| Accesible: `<label>` en cada campo, `aria-invalid` en los campos con error, errores con texto (no solo color) | Tests de formulario y Lighthouse ≥ 90 |
| Los tests de TK-03 siguen en verde sin cambiarlos | Sección 5, comando 1 |
| Cobertura ≥ 90 % de `views.py` y `forms.py` de `inventario` | Sección 5, comando 2 |
| Plantillas con el formato y el lint de djLint | Sección 5, comando 1 |

---

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad y tests (sin los e2e)
python scripts/verificar.py                              # 0 errores
dtest -q -m "not e2e"                                     # todo en verde, también los tests de TK-03
dtest -m lento apps/inventario/tests/test_selectors.py -q # los EXPLAIN, también el del historial

# 2. Cobertura del ticket (≥ 90 %) y la del CI (≥ 80 % en apps/)
dtest apps/inventario -m "not e2e" --cov=apps.inventario.views --cov=apps.inventario.forms \
    --cov-branch --cov-fail-under=90 -q
make test-ci

# 3. Pruebas de extremo a extremo
make e2e                                                  # las de TK-03 y las de test_movimientos.py

# 4. Con el mock cargado: el formulario por curl (04-api.md, sección 2: función login)
BASE=https://localhost; JAR=/tmp/hogar.cookies; CURL="curl -s -k"
login operador.demo 'DemoEscritura2026!'                  # login: 302
csrf=$(awk '$6 == "csrftoken" { print $7 }' "$JAR")
consumo=$(docker compose exec -T db psql -U app_owner -d "$POSTGRES_DB" -tAc \
    "SELECT id FROM motivo_baja WHERE clave = 'CONSUMO'")
# 5 Atorvastatina (id 9) de María (101), que tiene 1
$CURL -b "$JAR" -X POST "$BASE/inventario/bajas/" \
    -H "Referer: $BASE/inventario/bajas/" --data-urlencode "csrfmiddlewaretoken=$csrf" \
    -d origen=101 -d medicamento=9 -d cantidad=5 -d motivo_baja="$consumo" \
    | grep -o 'Existencia insuficiente: hay 1 dosis disponible.'
# Existencia insuficiente: hay 1 dosis disponible.   (y ningún movimiento nuevo)
login consulta.demo 'DemoLectura2026!'
$CURL -b "$JAR" -o /dev/null -w "%{http_code}\n" "$BASE/inventario/bajas/"
# 403

# 5. Cache-Control en una pantalla nueva
$CURL -b "$JAR" -D - -o /dev/null "$BASE/inventario/movimientos/?entidad=101" | grep -i '^cache-control'
# Cache-Control: max-age=0, no-cache, no-store, must-revalidate, private

# 6. Todo cuadra después de la revisión manual
docker compose exec db psql -U app_owner -d "$POSTGRES_DB" -c "SELECT count(*) FROM v_conciliacion_existencia;"
# 0
```

**Revisión manual** (anota el resultado en el PR):
1. Chrome y Firefox de escritorio, como `operador.demo`:
   1. Registra una entrada, una transferencia y una baja desde el menú.
   2. Provoca cada error de HU-01.
   3. Corrige un movimiento desde el historial.
   4. Usa "Atrás" después de guardar: no repite el envío.
2. Celular (o el modo dispositivo de Chrome a 390 × 844): la misma secuencia, desde las acciones de un renglón de Existencias, sin desplazamiento horizontal.
3. Como `consulta.demo`: ve el historial y las Existencias sin ningún botón de registrar ni "Corregir".
4. Lighthouse (*Accessibility*) en un formulario con errores y en el historial: ≥ 90.
5. Consola del navegador: sin errores ni avisos de CSP.

---

## 6. Lista para el *pull request*

- [ ] Todos los comandos de la sección 5 dan el resultado esperado.
- [ ] Todos los criterios de aceptación del ticket (readme, sección 6) están marcados.
- [ ] La definición de hecho común y la del ticket se cumplen.
- [ ] Los 4 pendientes de la sección 0.4 están atendidos y quitados de `pendientes.md`; el de la API V2 (las 2 reglas de la cantidad en `services.py`) sigue ahí, en TK-05/V2.
- [ ] Los puntos de integración 15, 16 y 17 están descritos en el PR para TK-07.
- [ ] Capturas de un formulario con errores, del historial y de las acciones en Existencias, en escritorio y celular.

## 7. Si te bloqueas

| Síntoma | Causa probable | Solución |
|---|---|---|
| Al guardar con errores, la página entera aparece dentro del formulario | La vista no responde el fragmento a HTMX | `get_template_names` de `FormularioHtmxMixin` y la cabecera `HX-Request` |
| Con errores no pasa nada en la pantalla | La vista respondió `4xx`: HTMX 2 no reemplaza el contenido | Los errores responden `200` (paso 5) |
| Al guardar con HTMX se queda en el formulario | Falta `HX-Redirect`; un `302` lo sigue HTMX por dentro y mete el historial en el formulario | `redirigir()` con `HttpResponseClientRedirect` cuando `es_fragmento()` |
| `403 CSRF verification failed` en el `POST` | Falta `{% csrf_token %}` en el `<form>` | Paso 6 |
| El doble clic crea 2 movimientos | Falta `hx-sync="this:drop"`, o el formulario se envía sin HTMX (HTMX no cargó) | Paso 6; consola del navegador |
| "Existencia insuficiente" aparece arriba y no en "Cantidad" | Falta la excepción en `CAMPO_DEL_ERROR` | Paso 5 |
| `TypeError: object of type 'decimal.Decimal' has no len()` | `CantidadField` con `max_length`: el validador corre sobre el `Decimal` | Usa `maxlength` en el *widget*, no `max_length` en el campo (paso 4) |
| `permission denied for table residente` en un test | El `update()` de la prueba corre como `app_user` sin permiso | Revisa `test_destino_solo_entidades_activas`: haz el cambio antes de `como_app_user` o con `ejecutar_sql(..., rol="app_owner")` |
| Un test de TK-03 falla después del paso 1 | El *refactor* cambió el comportamiento de `ExistenciasView` | El orden de los mixins: `SinCacheMixin, HtmxLoginMixin, PaginaToleranteMixin, LoginRequiredMixin, PermissionRequiredMixin, ListView` |
| `test_sin_n_mas_1` de TK-03 falla después del paso 7 | Las acciones agregan consultas por renglón | Usa `e.entidad_id` y `e.medicamento_id`, no `e.entidad.pk`; `perms` solo consulta una vez por petición |
