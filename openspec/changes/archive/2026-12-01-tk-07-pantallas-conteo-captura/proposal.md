# Pantallas del conteo físico, parte 2: iniciar, capturar, agregar, resolver y cerrar

**Historia:** HU-03 · **Ticket:** TK-07 · **Épica:** EP-04

## Why

La parte 1 de TK-07 (`tk-07-pantallas-conteo-lectura`, archivada) dejó la lista, el detalle de solo lectura y los Movimientos del período, pero ninguna pantalla escribe todavía en los conteos: solo el mock y los tests usan el servicio de TK-06 (readme.md, sección 6, Ticket 7). Esta **parte 2** le pone al operador lo que necesita frente al anaquel: iniciar un conteo, capturar cada renglón a ciegas al salir del campo, agregar lo que no estaba registrado, resolver cada diferencia con un formulario de TK-04 ya llenado y cerrar el conteo. Es una sola parte (≈ 440 líneas de Python, decisión del dueño del producto del 1 de diciembre de 2026: no se parte en 2a y 2b).

## What Changes

- **Formularios** (`apps/conteos/forms.py`), que validan solo el formato y se llaman como los argumentos del servicio (punto de integración 12):
  - `CantidadContadaField`: dígitos ASCII y un punto con hasta 2 decimales, **incluido el 0**; −1 da "La cantidad debe ser 0 o mayor." y rechaza `"1_0"`, `"1e2"` y los dígitos de otros alfabetos.
  - `IniciarConteoForm` (la Entidad entre el Hogar y todos los residentes, los egresados marcados; las fechas; la nota con `campo_nota()`, hasta 1000 caracteres y sin `\x00`), `CapturaForm` (un formulario por renglón, con `id` propios), `AgregarMedicamentoForm` (los activos que no están en el conteo) y `CierreForm`.
- **Filtros y selector** del punto 19 y el punto 12: `url_para_resolver` y `nota_de_resolucion` en `conteos_extras`, y `movimientos_del_conteo` al final de `conteos/selectors.py` (los Movimientos con la nota del conteo y sin corregir, en una consulta).
- **Pantallas que escriben** (`apps/conteos/views.py`, `urls.py` y plantillas), cada una con una sola llamada al servicio por petición:
  - `conteos:iniciar` (`/conteos/nuevo/?entidad=`): del 1 del mes a hoy por omisión; `ConteoEnProceso` en el aviso general con "Abrir el conteo #N"; PRG al detalle.
  - `conteos:captura` (`/conteos/<id>/renglones/`, POST): con HTMX responde solo `#resultado-N` y no reemplaza el campo; un error responde el `<form>` en su lugar (`HX-Retarget`), y la captura correcta siguiente lo limpia; sin HTMX, `302` al renglón; un `GET` va al detalle (ADR-0028).
  - `conteos:agregar` (`/conteos/<id>/renglones/nuevo/`): registrado 0; PRG al detalle (con HTMX, sin el ancla, para que recargue).
  - `conteos:cierre` (`/conteos/<id>/cierre/`): la confirmación lista lo contado con su cifra, lo que tiene diferencia y lo que queda sin contar; `ConteoSinRenglones` y `ConteoCerrado` en el aviso general.
  - En el detalle: el campo de cada renglón, la ayuda, "Agregar" y "Cerrar conteo" con el permiso y el conteo `EN_PROCESO`; "Registrar baja/entrada" con `add_movimiento` (también en un conteo cerrado) y "Ya registrado: #N". En la lista, "Iniciar conteo" con `add_conteofisico`.
- **Comunes:** los mensajes de error de `base.html` en rojo y con `role="alert"`; el aviso de conexión `#aviso-conexion` con `static/js/avisos.js` (solo la captura); los controles del menú de al menos 44 px a 390 px y la barra en una línea con un nombre de usuario largo; 44 px en los formularios del conteo.
- **Pruebas:** `test_views_csrf.py` (los 8 `POST` de TK-04 y TK-07 con CSRF real), el escenario 9 de `test_integracion.py` (con su párrafo en el *docstring*), las 3 pantallas nuevas en `test_views_sin_cache.py`, y los casos de la parte 2 en los archivos de `apps/conteos/tests/` y `app/e2e/test_conteos.py`. Se corrigen 2 tests de la parte 1 (`test_detalle_sin_n_mas_1` agrega un capturado; `test_movimientos_con_fecha_tipo_y_cantidad` compara "−1 dosis" y "#28 Baja").
- **Documentación:** "Ampliación de TK-07" en `docs/tickets/integracion.md` (9 escenarios) y el ancla del paso 7 de la guía de TK-05, que pasa a "después de 'Ampliación de TK-07'".
- No hay dependencias nuevas ni migraciones.

**Fuera de alcance** (ficha de TK-07):
- El conteo impreso (TK-11), que reutiliza el detalle y sus filtros (punto 19).
- La API de conteos (`/api/v1/conteos`, V2) y quitar un renglón capturado (V2): en el MVP se recaptura.
- Marcar una diferencia como "resuelta" y volver al conteo después de guardar la baja o la entrada (decisión 1).
- Las reglas de formato de la cantidad dentro de `conteos/services.py`, que esperan a la API V2 (pendiente de TK-05).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: iniciar, capturar a ciegas, agregar, resolver desde el renglón y cerrar, con sus permisos de escritura, el formato de la cantidad contada, el aviso de conexión, sin caché y la integración con el inventario (escenario 9); el detalle deja de ser solo de lectura para *Lectura y escritura*.
- `inventario`: los `POST` comprueban el token CSRF, los mensajes de error en rojo y los controles del menú de 44 px y en una línea con un nombre largo.

## Impact

- **Código:** se modifican `apps/conteos/forms.py`, `views.py`, `urls.py`, `selectors.py` (solo se agrega `movimientos_del_conteo`), `templatetags/conteos_extras.py`, `detalle.html`, `lista.html` y `_lista_resultados.html`, `templates/base.html` y `static/css/app.css`. Se crean `static/js/avisos.js` y las plantillas `_captura_form.html`, `_captura_corregida.html`, `_agregar_form.html`, `formulario.html`, `iniciar.html`, `_iniciar_form.html`, `cierre.html` y `_cierre.html`.
- **No se tocan:** `conteos/services.py`, `exceptions.py`, `models.py`, `renglones_del_conteo`, `listar_conteos`, `app/conftest.py`, `pruebas.py`, las migraciones ni los formularios de TK-04.
- **Puntos de integración:** consume el 12 (servicio, `DatoInvalido.campo`, `ConteoEnProceso.conteo_id`), el 15 (formularios prellenados y `volver`), el 16 (*mixins*), el 17 y el 18 (permisos de escritura); amplía el 19 (`url_para_resolver` y `nota_de_resolucion`, para TK-11). El 15 no cambia (decisión 1).
- **ADR:** ADR-0002 y ADR-0028 (captura en una cuadrícula y sin PRG), ADR-0005 y ADR-0011 (el formulario valida el formato y el servicio las reglas), ADR-0015 (el conteo no ajusta Existencias), ADR-0021 (autorización en el servidor) y ADR-0023 (pruebas como `app_user`).
- **Pendientes que atiende** (`docs/tickets/pendientes.md`, sección TK-07): las 4 pantallas que escriben con los *mixins*, `url_para_resolver`, el foco del error general en las plantillas del conteo, los `POST` con CSRF, los permisos de escritura, `CantidadContadaField`, "Dado de baja" con saldo 0, la nota del conteo, las 2 decisiones del escenario 9, las 2 del menú y los 2 tests de la parte 1. El *docstring* de `services.py` pasa a "Al tocar el archivo".
