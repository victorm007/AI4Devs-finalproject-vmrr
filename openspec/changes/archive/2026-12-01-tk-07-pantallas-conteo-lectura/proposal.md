# Pantallas del conteo físico, parte 1: lista, detalle de solo lectura y movimientos del período

**Historia:** HU-03 · **Ticket:** TK-07 · **Épica:** EP-04

## Why

TK-06 dejó el servicio y los selectores del conteo físico, pero hasta ahora solo el mock y los tests los usan (readme.md, sección 6, Ticket 7). TK-07 les pone pantallas y se entrega en 2 partes, porque su código de referencia ronda las 700 líneas de Python (decisión 7; guía de TK-07, sección 0.6). Esta es la **parte 1**, que no escribe en los conteos: los 2 grupos consultan la lista, el detalle de un conteo con sus diferencias y los Movimientos del período de un renglón. Además, deja listas las piezas comunes que la parte 2 necesita para iniciar, capturar y cerrar.

## What Changes

- **Piezas comunes** (punto de integración 16, *refactor* en verde): `FormularioHtmxMixin` y `url_segura` pasan de `apps/inventario/views.py` a `app/apps/vistas.py`, sin cambios.
- **Movimientos de un período** (punto de integración 17): `historial_movimientos` recibe `desde` y `hasta` opcionales. Son fechas de calendario incluidas, medidas en la hora del hogar, y el filtro compara `fecha_hora` con 2 instantes para que sirvan los índices de la consulta c. Sin ellas, devuelve lo mismo que antes.
- **Pantallas del conteo, solo lectura** (`apps/conteos/views.py`, `urls.py` y plantillas):
  - `conteos:lista` (`/conteos/`): filtros en vivo por Residente u Hogar y por estado, tabla en escritorio y tarjetas en el celular, y paginación de 20. Sin "Iniciar conteo".
  - `conteos:detalle` (`/conteos/<id>/`): encabezado con el período en palabras, el estado, quién contó, el cierre y la nota. Los renglones de `renglones_del_conteo` van en una cuadrícula (ADR-0028), y un pendiente nunca muestra lo registrado. Un capturado muestra la diferencia con signo, color y palabra ("−1 · Faltante"). No hay campos, "Agregar" ni "Cerrar conteo", para ningún grupo.
  - `conteos:movimientos` (`/conteos/<id>/movimientos/<medicamento_id>/`): los Movimientos de la Entidad y el Medicamento dentro del período (hasta 50, con el enlace al historial completo). Con HTMX, solo la lista, debajo del renglón.
- **Formulario y filtros de plantilla:**
  - `FiltroConteosForm` (`apps/conteos/forms.py`).
  - En `conteos_extras`: `periodo`, `fecha_hora_larga`, `con_signo`, `resultado` y `clase_diferencia` (punto de integración 19, nuevo).
- **El foco del error general** (pendiente de TK-04): `FormularioBootstrap.solo_errores_generales`. El aviso general lleva `role="alert"`, `tabindex="-1"` y `autofocus` en `_movimiento_form.html` y `_correccion_form.html`, y los 2 avisos de `_correccion.html` pasan de `role="status"` a `role="alert"`.
- **El menú** (pendiente de TK-04, decisión 6):
  - "Registrar entrada", "Transferencia" y "Baja" se agrupan en el desplegable "Registrar", con el mismo permiso y los mismos textos.
  - Se agrega "Conteos", con `view_conteofisico`.
  - La barra pasa a `navbar-expand-xl`.
- **Estilos:** controles de al menos 44 px en el filtro de conteos y en las acciones del conteo, y las etiquetas de la cuadrícula visibles solo en el celular.
- **Pruebas:**
  - Se agregan casos a `apps/inventario/tests/test_selectors.py`, `test_formularios.py`, `test_views_historial.py` y `test_views_sin_cache.py`.
  - Nuevos: `apps/conteos/tests/conftest.py`, `test_templatetags.py`, `test_views_lista.py` y `test_views_conteo.py` (solo los casos de la parte 1).
  - En `app/e2e/test_conteos.py`, los 3 e2e de la parte 1.
- No hay dependencias nuevas ni migraciones: los permisos los dio TK-06 (`conteos/0006_permisos_grupos`, punto 18).

**Fuera de alcance:**
- **La parte 2** (`tk-07-pantallas-conteo-captura`): iniciar, capturar, agregar y cerrar un conteo; "Registrar baja/entrada" y "Ya registrado" en el renglón (`url_para_resolver`, `nota_de_resolucion` y `movimientos_del_conteo`); `CantidadContadaField` y los formularios de escritura; el aviso de conexión (`static/js/avisos.js`); los mensajes de error en rojo de `base.html`; `test_views_csrf.py` y el escenario 9 de la prueba de integración.
- **Fuera de la ficha:** el conteo impreso (TK-11), la API de conteos (`/api/v1/conteos`, V2) y quitar un renglón capturado (V2).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: se agregan las pantallas de solo lectura (lista con filtros, detalle con las diferencias resaltadas y Movimientos del período), con sus permisos, su política sin caché y "Conteos" en el menú.
- `inventario`: `historial_movimientos` con `desde` y `hasta`; el aviso general recibe el foco; el menú agrupa los registros en "Registrar"; y se corrige la redacción de "Errores del servicio junto a su campo" (pendiente "Al tocar el archivo", revisión acotada de `e9fe4eb`, *nit* 1).

## Impact

- **Código:**
  - Se modifican `app/apps/vistas.py`, `apps/inventario/views.py`, `selectors.py` y `forms.py`, `_movimiento_form.html`, `_correccion_form.html` y `_correccion.html`, `config/urls.py`, `templates/base.html` y `static/css/app.css`.
  - Se crean `apps/conteos/forms.py`, `views.py` y `urls.py`, `templatetags/conteos_extras.py` y las plantillas `lista.html`, `_lista_resultados.html`, `detalle.html`, `_renglon.html`, `_resultado.html`, `movimientos.html` y `_movimientos.html`.
- **No se tocan:** `conteos/services.py`, `exceptions.py`, `models.py`, las 2 funciones de `conteos/selectors.py`, `app/conftest.py`, `pruebas.py` ni las migraciones.
- **Puntos de integración:**
  - Amplía el 16 (`FormularioHtmxMixin` y `url_segura`) y el 17 (`desde` y `hasta`).
  - Provee el 19 (el detalle y los filtros `periodo`, `fecha_hora_larga`, `con_signo` y `resultado`, para TK-11).
  - Consume el 12 (`renglones_del_conteo`, `listar_conteos`) y el 18 (permisos).
- **ADR:**
  - ADR-0002 (HTMX, sin JavaScript en línea, sin caché) y ADR-0028 (cuadrícula por renglón, que supersede en parte a ADR-0002).
  - ADR-0011 (las pantallas no escriben), ADR-0015 (el conteo no ajusta Existencias) y ADR-0018 (índices de la consulta c).
  - ADR-0021 (autorización en el servidor) y ADR-0023 (pruebas como `app_user`).
- **Pendientes que atiende** (`docs/tickets/pendientes.md`, sección TK-07, tabla 0.4 de la guía):
  - El 1, con las 3 pantallas de lectura.
  - El 3, en las plantillas de TK-04.
  - El 5, el 6 y el 12.
  - El 7, en la parte de lectura.
  - Los demás son de la parte 2.
