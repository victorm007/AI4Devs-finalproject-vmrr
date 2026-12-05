# Formularios de entrada, transferencia y baja, e historial de movimientos con corrección

**Historia:** HU-01 · **Ticket:** TK-04 · **Épica:** EP-02

## Why

Es la primera pantalla que **escribe**: hasta ahora los Movimientos solo se registraban desde el servicio de TK-02 o desde el mock (readme.md, sección 6, Ticket 4). El operador la usa a diario, muchas veces desde el celular, al recibir el medicamento que trae una familia o al dar de baja lo consumido. Cada error debe explicarse junto al campo que lo causó, y un doble clic nunca debe duplicar un Movimiento. Con esto se cierran los criterios de aceptación de HU-01 que dependen de las pantallas.

## What Changes

- **Mixins comunes** (`app/apps/vistas.py`, punto de integración 16): `SinCacheMixin` (`no-store` y `Vary` con `HX-Request` y `HX-History-Restore-Request`), `PaginaToleranteMixin` (una página fuera de rango da la última) y `HtmxLoginMixin` (`HX-Redirect` al login si la sesión vence en una petición HTMX). `ExistenciasView` los usa sin cambiar su comportamiento.
- **Formularios** (`apps/inventario/forms.py`): `EntradaForm`, `TransferenciaForm`, `BajaForm` y `CorreccionForm`, con los campos llamados como los argumentos del servicio (y `motivo_baja`, el `campo` de `DatoInvalido`). `CantidadField` acepta solo dígitos ASCII y un punto con hasta 2 decimales, mayor que 0. El destino solo ofrece entidades activas; el origen, también residentes egresados; la baja exige motivo y no ofrece `CORRECCION`. Las reglas de negocio no se repiten: las aplica `services.py`.
- **Vistas** (`apps/inventario/views.py`) sin reglas de negocio: `EntradaView`, `TransferenciaView` y `BajaView` (permiso `inventario.add_movimiento`) llaman al servicio de TK-02 y siguen *Post/Redirect/Get* al historial de la entidad (`HX-Redirect` con HTMX, `302` sin HTMX); cada excepción del servicio aparece en su campo y el formulario responde `200`; con HTMX, un error responde solo el formulario; se pueden prellenar por la URL (punto de integración 15).
- **Historial** (`HistorialView`, `/inventario/movimientos/?entidad=&medicamento=`, permiso `inventario.view_movimiento`, los 2 grupos) sobre el selector `historial_movimientos` (punto de integración 17): del más reciente al más antiguo, cantidad con signo, detalle, quién lo registró, marcas "Corrige #N" y "Corregido", botón "Corregir" solo cuando procede, paginación de 20, sin N+1 y filtros en vivo con HTMX, como en Existencias.
- **Corrección** (`CorreccionView`, `/inventario/movimientos/<id>/correccion/`): el `GET` confirma qué se va a registrar y el `POST` llama a `services.corregir`; si el Movimiento ya se corrigió o es una corrección, la pantalla lo dice y no ofrece el botón.
- **Acciones en Existencias y menú:** cada renglón (tabla y tarjetas) tiene "Historial" y, con `add_movimiento`, "Entrada", "Transferir" y "Baja" prellenados; el menú de `base.html` agrega "Historial", "Registrar entrada", "Transferencia" y "Baja", según el permiso.
- **Diseño:** controles de al menos 44 px, sin desplazamiento horizontal a 390 px, `<label>` en cada campo, `aria-invalid` y el texto del error en los campos con error, y el doble envío resuelto con `hx-sync` y `hx-disabled-elt`, sin JavaScript propio ni en línea.
- **Pruebas:** `test_selectors.py` y `test_formularios.py` (se agregan), `test_views_movimientos.py`, `test_views_historial.py` y `test_views_sin_cache.py` (nuevos), `test_integracion.py` (se agregan) y `app/e2e/test_movimientos.py` (Playwright como `operador.demo`).
- No hay dependencias nuevas ni migraciones: los grupos ya tienen `add_movimiento` y `view_movimiento` (TK-01).

**Fuera de alcance** (ficha de TK-04): las pantallas del conteo y su botón "Registrar baja/entrada" (TK-07, que usa el prellenado de este ticket), la API de escritura (V2), la idempotencia por `Idempotency-Key` (V2) y una búsqueda de Medicamentos con autocompletado en los formularios (con 15 Medicamentos basta un `<select>`).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: se agregan los formularios de Entrada, Transferencia y Baja, el historial de Movimientos por Entidad con la corrección, las acciones por renglón en la consulta de Existencias, el menú de Movimientos, la política sin caché en todas las pantallas del inventario y la ampliación de la prueba de integración por HTTP.

## Impact

- **Código:** `app/apps/vistas.py` (nuevo); `apps/inventario/selectors.py`, `forms.py`, `views.py` y `urls.py`; plantillas nuevas `movimiento_form.html`, `_movimiento_form.html`, `historial.html`, `_detalle_movimiento.html`, `correccion.html` y `_correccion_form.html`, y `_resultados.html` modificada; `templates/base.html` y `static/css/app.css`; `docs/tickets/integracion.md`.
- **No se tocan:** `services.py`, `exceptions.py`, `conftest.py`, `pruebas.py` ni las migraciones.
- **Puntos de integración:** provee el 15 (formularios prellenados por la URL), el 16 (mixins comunes) y el 17 (selector `historial_movimientos`); consume el 1, 2, 4, 5, 7, 8, 10 (excepciones con `code` y `campo`) y 11.
- **ADR:** ADR-0002 (HTMX, sin JavaScript en línea, PRG, doble envío y sin caché), ADR-0011 (una sola vía de escritura), ADR-0012 (Movimientos inmutables y corrección), ADR-0013 (conciliación), ADR-0018 (índices guiados por consultas: consulta c del historial), ADR-0021 (autorización en el servidor) y ADR-0023 (pruebas contra PostgreSQL real, como `app_user`).
- **Pendientes que atiende** (`docs/tickets/pendientes.md`, sección TK-04): los 4; la parte de la cantidad que espera a la API V2 (las 2 reglas en `services.py`) pasa a TK-05.
