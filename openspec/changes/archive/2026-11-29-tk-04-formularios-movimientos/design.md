# Design

## Context

Ver `proposal.md` (Why). Lo que ya existe y condiciona el diseño:

- `apps/inventario/services.py` (TK-02) tiene `registrar_entrada`, `transferir`, `dar_de_baja(motivo=...)` y `corregir`, con argumentos solo por nombre. Sus excepciones (`exceptions.py`) traen `mensaje` listo para mostrarse, `code` de la sección 4.4 y, en `DatoInvalido` (y su hija `CantidadInvalida`), `campo` con el nombre del campo a marcar: `cantidad`, `origen_entrada`, `entregado_por` o `motivo_baja` (punto de integración 10). `LARGO_ENTREGADO_POR` (150) y `CLAVE_CORRECCION` viven ahí.
- `ExistenciasView` (TK-03) tiene en su propio código `never_cache`, el `Vary` de HTMX, la paginación tolerante y el `HX-Redirect` al login. Sus tests de `test_views_existencias.py` fijan ese comportamiento y no se cambian.
- `base.html` ya pide `perms.inventario.view_existencia`: la caché de permisos del usuario ya está cargada al dibujar los renglones, así que las acciones por renglón no agregan consultas (`test_sin_n_mas_1` de TK-03).
- La CSP es `script-src 'self'; style-src 'self'` (HB-04): nada en línea.
- `Entidad.__str__` da el nombre completo del Residente o el del Hogar; `Medicamento.__str__`, "Eutirox 100 mcg". Los textos de los mensajes salen de ahí.
- El mock (sección 3.4) tiene 28 Movimientos; #22 es la entrada errónea de María, #23 su corrección y #24 la captura correcta.

## Goals / Non-Goals

**Goals:**
- Que TK-07 abra los formularios prellenados por la URL y reutilice `historial_movimientos` sin cambiarlos.
- Que TK-07, TK-09 y TK-11 hereden de los mixins comunes en vez de copiar el código de `ExistenciasView`.

**Non-Goals:**
- Cambiar `services.py`, `exceptions.py`, los *fixtures* compartidos o las migraciones (son de TK-01 y TK-02; cambiarlos es una disputa).
- Mover a `services.py` las reglas de formato de la cantidad: esperan a la API V2 (pendiente que pasa a TK-05).

## Decisions

1. **Mixins en `app/apps/vistas.py`** (punto de integración 16; ADR-0002, ADR-0021). `SinCacheMixin` envuelve `dispatch` con `never_cache` y agrega el `Vary`; `PaginaToleranteMixin` reescribe `paginate_queryset` con `Paginator.get_page`; `HtmxLoginMixin` da `es_fragmento()` y, sin sesión en una petición HTMX que no restaura el historial, `HX-Redirect` al login con la URL en `next`. Van **antes** de `LoginRequiredMixin` en la lista de clases, para envolver también la redirección al login. `ExistenciasView` hereda `SinCacheMixin, HtmxLoginMixin, PaginaToleranteMixin, LoginRequiredMixin, PermissionRequiredMixin, ListView`. *Alternativa descartada:* decorar cada vista con `never_cache`, que es lo que dejó el pendiente de TK-03.
2. **Formularios sin reglas de negocio** (ADR-0011, ADR-0005). Validan solo el formato: obligatoriedad, opciones válidas y `CantidadField` (expresión `[0-9]{1,8}(\.[0-9]{1,2})?` con `fullmatch` y mayor que 0, así cabe en `numeric(10,2)` y rechaza `1_0` y los dígitos de otros alfabetos que `Decimal` y el `DecimalField` de Django aceptan). Los `queryset` de las listas se arman en `__init__` (el Hogar primero y los residentes por apellido y nombre con `sin_acentos()`, como `FiltroExistenciasForm`, que pasa a usar la misma función sin cambiar su orden). El destino solo ofrece entidades activas y la baja no ofrece `CORRECCION`: si llegan en el `POST`, Django responde "Escoja una opción válida", y el servicio los rechazaría de todos modos. *Alternativa descartada:* validar en el formulario que origen y destino sean distintos; la regla vive en `MismaEntidad`, también para la V2.
3. **Nombres de campo iguales a los argumentos del servicio**, salvo `motivo_baja` (el `campo` de `DatoInvalido`), que `BajaView` traduce a `motivo=`. La vista llama `servicio(usuario=request.user, **form.cleaned_data)`.
4. **Traducción de excepciones en la vista** (punto de integración 10): `DatoInvalido` → su `campo` (si el formulario lo tiene; si no, arriba); las demás `ErrorInventario`, por una tabla `{MismaEntidad: "destino", EntidadInactiva: "destino", MedicamentoInactivo: "medicamento", ExistenciaInsuficiente: "cantidad", MotivoReservado: "motivo_baja"}`, y las que no están, arriba del formulario. Responde `200`, porque HTMX 2 no reemplaza el contenido con un `4xx`. `FormularioBootstrap.add_error` pone `is-invalid` y `aria-invalid="true"` también cuando el error viene del servicio.
5. **PRG con HTMX** (ADR-0002). Con `es_fragmento()`, éxito → `HttpResponseClientRedirect` (`HX-Redirect`) y error → solo `_movimiento_form.html`; sin HTMX, `302` y la página completa. El mensaje de éxito va con `messages` y lo muestra `base.html` en la página del historial.
6. **Doble envío sin JavaScript propio** (ADR-0002): el `<form>` lleva `hx-post`, `hx-target="this"`, `hx-swap="outerHTML"`, `hx-sync="this:drop"` y `hx-disabled-elt="find button[type='submit']"`, además de `method="post"` y `action`, para funcionar sin HTMX. `novalidate`: los errores los da el servidor.
7. **Prellenado por la URL** (punto de integración 15): `get_initial` toma de `request.GET` solo las claves que son campos del formulario. El `action` conserva la consulta, y el `POST` lleva los valores del formulario.
8. **Selector del historial** (punto de integración 17; ADR-0018, consulta c): `historial_movimientos(*, entidad, medicamento=None)` filtra `Q(entidad_origen=entidad) | Q(entidad_destino=entidad)`, ordena por `-fecha_hora, -id` (paginación estable) y se apoya en `movimientos_con_detalle()`, con `select_related` del Medicamento y su Presentación, las 2 Entidades con su Residente, el motivo y el usuario, y la anotación `tiene_correccion = Exists(Movimiento con corrige_a = pk)`. El `OR` lo resuelve PostgreSQL con `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha` (*BitmapOr*), que fija un test `lento`. Solo lee: nunca `select_for_update` sobre `movimiento` (ADR-0006).
9. **Historial con filtros en vivo, como Existencias** (ADR-0002; decisión del usuario al aprobar el plan, ya en la ficha de TK-04). `HistorialView` hereda `SinCacheMixin, HtmxLoginMixin, PaginaToleranteMixin, LoginRequiredMixin, PermissionRequiredMixin, ListView`, paginación de 20. Con `es_fragmento()` responde `_historial_resultados.html` (nombre de la Entidad, tabla, tarjetas y paginación); si no, o al restaurar el historial, `historial.html`. El filtro (`#filtro-historial`) lleva `method="get"`, `action`, `hx-get`, `hx-target="#resultados-historial"`, `hx-push-url="true"`, `hx-sync="this:replace"` y `hx-trigger="change, submit"`, con el botón "Ver" en `<noscript>`. Solo hay 2 listas: sin la espera de 300 ms ni el aviso de búsqueda corta de Existencias. Sin Entidad no se consulta `movimiento`: `get_queryset` devuelve `Movimiento.objects.none()`. *Alternativa descartada:* el `<form method="get">` normal de la primera versión de la guía, que obliga a pulsar "Ver" y se comporta distinto de Existencias.
10. **Corrección** (ADR-0012): `CorreccionView` busca el Movimiento con `get_object_or_404(movimientos_con_detalle(), pk=...)` dentro de una `cached_property`, que se evalúa después de `PermissionRequiredMixin.dispatch`: sin permiso, `403` aunque el `id` no exista. El texto del efecto depende del tipo del original (Entrada → baja "con motivo Corrección de un movimiento"; Baja → entrada; Transferencia X→Y → transferencia de Y a X). Si `corrige_a_id` o `tiene_correccion`, la plantilla muestra el texto de `MovimientoEsCorreccion` o `MovimientoYaCorregido` sin el botón; el `POST` lo vuelve a validar el servicio y su error va arriba del formulario. Al guardar vuelve al historial de la Entidad del original (destino de una Entrada, origen de una Baja o Transferencia).
11. **Acciones por renglón** con `e.entidad_id` y `e.medicamento_id` (no `e.entidad.pk`), dentro de `.acciones-existencia` con `flex-wrap`: sin consultas extra ni desplazamiento horizontal. Entrada prellena `destino`; Transferir y Baja, `origen`.
12. **Estilos** solo en `static/css/app.css`: `min-height: 44px` para los controles de `.formulario-movimiento`, `#filtro-historial` y `.acciones-existencia`. El historial usa tabla desde 768 px y tarjetas `list-group` debajo, como `_resultados.html`.

## Risks / Trade-offs

- [Que la vista termine con reglas de negocio, como comparar el saldo antes de llamar al servicio] → Revisión del PR y `git grep -n "\.save()\|objects.create" apps/inventario/views.py apps/inventario/forms.py` sin resultados.
- [Que el *refactor* de `ExistenciasView` cambie su comportamiento] → Se hace primero, en verde, con los tests de TK-03 sin cambiar (guía, paso 1).
- [Que el doble envío pase si HTMX no carga] → e2e del doble clic y consola sin errores. Sin HTMX el formulario funciona, pero sin esa protección.
- [Que las acciones por renglón rompan la consulta de TK-03 en el celular o agreguen consultas] → e2e a 390 px como `operador.demo` y `test_sin_n_mas_1` de TK-03.
- [Que un Residente egresado prellenado como destino de una Entrada confunda] → El formulario no lo ofrece y pide elegir otro destino: es lo que pide HU-01.

## Migration Plan

Sin migraciones ni dependencias nuevas. Para volver atrás basta revertir el código: no cambia el esquema.
