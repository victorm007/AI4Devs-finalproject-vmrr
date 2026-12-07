# Ajustes de la revisión acotada de `d987654` (TK-03)

**Historia:** HU-02 · **Ticket:** TK-03 · **Épica:** EP-03

## Why

La revisión acotada de `d987654` (PR #3), el commit que atendió la primera revisión de TK-03, no encontró bloqueantes ni contradicciones con un ADR aceptado. Encontró 1 hallazgo mayor que ese mismo commit introdujo:

- **Mayor:** con la sesión vencida o cerrada en otra pestaña, "Atrás" deja la página en blanco. Con `historyCacheSize: 0`, HTMX 2.0.11 pide la página al servidor con `HX-History-Restore-Request`. Sin sesión, la vista responde `HX-Redirect`, un `200` vacío, y `loadHistoryFromServer` no mira esa cabecera: pone el cuerpo vacío en `body`. Ya no se ven Existencias, pero el usuario tampoco llega al login. El e2e pasa igual con la página en blanco.

Además encontró 5 menores y 2 *nits*. Este cambio atiende 3 de los menores:

- **Menor 1:** ningún e2e cubre "Atrás" con la sesión activa, que ahora siempre pasa por el servidor.
- **Menor 3:** la ficha de TK-03 en el readme no recoge los desempates del orden, el `submit` del `hx-trigger` ni Enter, y el código de las guías de TK-03 (`hx-swap-oob="true"`) y de HB-03 (`testpaths` con `e2e`) quedó desactualizado.
- **Menor 5:** el requisito "Makefile de desarrollo local" de `infraestructura` perdió la cláusula "sin los e2e", aunque su Scenario sigue vigente.

## What Changes

- **"Atrás" recarga la página (mayor):**
  - `htmx-config` suma `"refreshOnHistoryMiss": true`. Como HTMX no guarda instantáneas, cada "Atrás" sobre una entrada de HTMX recarga la página completa. Sin sesión, esa navegación pasa por el `302` al login, con la consulta en `next`.
  - Segunda barrera: si llega una restauración del historial (`HX-History-Restore-Request`) sin sesión, la vista responde el `302` al login, no `HX-Redirect`. `HX-Redirect` queda solo para las búsquedas en vivo.
  - El e2e de "Atrás con la sesión cerrada fuera de la página" exige llegar al login.
- **"Atrás" con la sesión activa (menor 1):** un e2e hace 2 búsquedas en vivo, pulsa "Atrás" y comprueba que la página se recargó con "losartan" en "Buscar", sus 3 renglones y `q=losartan` en la URL.
- **Documentación (menores 3 y 5):**
  - La ficha de TK-03 en el readme recoge los desempates, el `submit`, Enter y `refreshOnHistoryMiss`. ADR-0002 suma `refreshOnHistoryMiss` a su línea de actualización, sin cambiar la decisión.
  - Se actualiza el código de las guías: `hx-swap-oob="innerHTML:#aviso"` y el `hx-trigger` con `submit` en la de TK-03, y `testpaths = ["apps", "config"]` en la de HB-03.
  - El requisito "Makefile de desarrollo local" recupera la cláusula "sin los e2e".
  - Se sincroniza el anexo de `06-tickets-trabajo.md`.
- **Pasan a `pendientes.md`:**
  - **Menor 4, a TK-04 y TK-07:** un *mixin* común con `never_cache` para todas las pantallas con datos (ADR-0002).
  - **Menor 2, a "Al tocar el archivo":** `?page=0` y `?page=-1` muestran la última página y `?page=last` la primera, sin test.
  - **Nit 1, a "Al tocar el archivo":** `llevar_a_25_existencias` está repetida en 2 archivos de tests.
- **Se deja como está el nit 2:** la respuesta 61 del transcript ya está registrada.

**Fuera de alcance:** partir el requisito del `Makefile` en 2 (sigue en "Al tocar el archivo"), la API (TK-05) y las demás pantallas (TK-04 y TK-07).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: "Atrás" recarga la página completa (`refreshOnHistoryMiss`), con sesión y sin ella. Una restauración del historial sin sesión lleva al login con un `302`.
- `infraestructura`: el requisito "Makefile de desarrollo local" recupera la cláusula "sin los e2e".

## Impact

- **Código:** `app/templates/base.html` (`htmx-config`) y `app/apps/inventario/views.py` (`handle_no_permission`).
- **Tests:** `app/apps/inventario/tests/test_views_existencias.py` y `app/e2e/test_existencias.py`.
- **Documentación:**
  - `readme.md` (ficha de TK-03) y el anexo de `06-tickets-trabajo.md`, con su transcript;
  - `docs/adr/0002-renderizado-en-servidor-con-htmx.md`;
  - las guías de TK-03 y HB-03, y `docs/tickets/pendientes.md`.
- **Puntos de integración** (readme.md, sección 6): ninguno cambia. `buscar_existencias` (9) no se toca.
- **ADR aplicables:**
  - [ADR-0002](../../../docs/adr/0002-renderizado-en-servidor-con-htmx.md): HTMX y el historial; la actualización suma `refreshOnHistoryMiss`.
  - [ADR-0021](../../../docs/adr/0021-autorizacion-por-grupos-en-el-servidor.md): sin sesión no se ven Existencias, y se llega al login.
  - [ADR-0023](../../../docs/adr/0023-pruebas-contra-postgresql-real.md): pruebas contra PostgreSQL real.
