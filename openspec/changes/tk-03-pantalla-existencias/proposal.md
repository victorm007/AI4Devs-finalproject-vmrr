# Pantalla de consulta de existencias con filtros en vivo y diseño para celular

**Historia:** HU-02 · **Ticket:** TK-03 · **Épica:** EP-03

## Why

HU-02 responde la pregunta más frecuente del hogar: "¿cuánto le queda a este residente?". Se consulta desde la computadora de la dirección y desde el celular, a pie de anaquel, y es la **página de inicio** después del login (readme.md, sección 6, TK-03). TK-01 dejó las tablas, los permisos de los grupos y el mock, y TK-02 el servicio que escribe los saldos: falta la pantalla que los lee.

TK-03 es además el último de los 3 tickets que se integran (TK-01 → TK-02 → TK-03), así que deja en el repositorio la prueba de integración de la sección 6 (`docs/tickets/integracion.md`).

## What Changes

- **Consulta reutilizable** (`apps/inventario/selectors.py`): `buscar_existencias(*, entidad=None, medicamento=None, principio_activo=None, q=None, incluir_sin_saldo=False) -> QuerySet[Existencia]`.
  - Con `select_related` de la Entidad, su Residente, el Medicamento y su Presentación, sin N+1.
  - `q` busca en el nombre comercial **y** en los principios activos con `f_unaccent(lower(...))`, uniendo las 2 ramas con `UNION`, para que se usen los índices trigram (sección 3.3, consulta 1).
  - Por defecto, solo saldos mayores a 0. Orden: el Hogar primero, después los residentes por apellido y nombre, y dentro de cada uno por nombre comercial.
  - TK-05 (`GET /api/v1/existencias`) la reutilizará.
- **Formulario de filtros** (`apps/inventario/forms.py`, `FiltroExistenciasForm`, por `GET`): `q` (de 3 a 100 caracteres, recortado), `entidad` (con los egresados o fallecidos marcados), `principio_activo`, `incluir_sin_saldo` y `medicamento` (oculto).
- **Vista** (`apps/inventario/views.py`, `ExistenciasView`, en `/existencias/`):
  - `LoginRequiredMixin` y `PermissionRequiredMixin("inventario.view_existencia")`, paginación de 20.
  - Página completa o, si la pide HTMX, solo el fragmento de resultados.
  - Con `q` de 1 o 2 caracteres responde `HX-Reswap: none` y el aviso "Escribe al menos 3 caracteres." por `hx-swap-oob`, sin consultar la base.
  - Sin sesión, redirige al login y vuelve a la consulta al iniciarla; en una petición HTMX, redirige la página entera.
- **Plantillas** con Bootstrap 5 y HTMX 2.0.x servido desde `static/`: búsqueda 300 ms después de dejar de escribir, filtros en la URL (`hx-push-url`), `aria-live` en los resultados, tabla en escritorio y tarjetas `list-group` en el celular sin desplazamiento horizontal, filtro `dosis` sin ceros sobrantes, "Agotado" para el saldo 0 y el estado vacío con "Limpiar filtros". Sin JavaScript ni estilos en línea (CSP).
- **Navegación:** la entrada "Existencias" en el menú de `base.html`, la raíz `/` y `LOGIN_REDIRECT_URL` apuntando a esta pantalla.
- **Dependencias nuevas:** `django-htmx` (producción) y `pytest-playwright` con Chromium (desarrollo y CI), con versión fija. Chromium solo en la imagen de desarrollo.
- **Pruebas:** `test_selectors.py` (con un test `lento` de `EXPLAIN`), `test_formularios.py`, `test_views_existencias.py`, `test_templatetags.py`, `test_integracion.py` (TK-01 + TK-02 + TK-03), los e2e de Playwright (`app/e2e/`, con el servidor de pruebas como `app_user`) y el ajuste de `apps/accounts/tests/test_login.py` a la nueva página de inicio.

**Fuera de alcance** (ficha de TK-03): el endpoint `GET /api/v1/existencias` (TK-05, que reutiliza el selector), la exportación y los botones de registrar movimientos en cada renglón (TK-04).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: se agrega la consulta de Existencias (selector, formulario, vista, plantillas y filtro `dosis`), la prueba de integración de los 3 tickets y el plan de ejecución de la consulta 1.
- `accounts`: la raíz y el login llevan ahora a la pantalla de Existencias, no al panel, y la barra de `base.html` muestra la entrada "Existencias".
- `infraestructura`: la imagen de desarrollo trae Chromium para Playwright, y la de producción no.

## Impact

- **Archivos nuevos:** `app/apps/inventario/{selectors,forms,views,urls}.py`, `app/apps/inventario/templatetags/`, `app/apps/inventario/templates/inventario/{existencias,_resultados,_aviso}.html`, `app/static/js/vendor/htmx.min.js`, `app/static/css/app.css`, los tests de `app/apps/inventario/tests/` (`test_selectors.py`, `test_formularios.py`, `test_views_existencias.py`, `test_templatetags.py`, `test_integracion.py`) y `app/e2e/` (`conftest.py`, `test_existencias.py`).
- **Archivos modificados:** `app/requirements.txt`, `app/requirements-dev.txt`, `app/Dockerfile`, `app/config/settings/base.py`, `app/config/urls.py`, `app/templates/base.html`, `app/apps/accounts/tests/test_login.py`; en la documentación, `readme.md` (ficha de TK-03, secciones 1.3 y 1.4), `CLAUDE.md` (estado del repositorio), la guía de TK-03 (diferencias con lo implementado), `docs/tickets/pendientes.md` y el transcript `06-tickets-trabajo.md`.
- **Puntos de integración** (readme.md, sección 6): **provee** el 9 (selector `buscar_existencias`, con argumentos por nombre iguales a los campos de `FiltroExistenciasForm`). **Consume** el 1 (modelos), el 2 (escritura de saldos: TK-03 solo lee), el 4 (privilegios de `app_user`), el 5 (`view_existencia` en los 2 grupos), el 6 (búsqueda sin acentos), el 7 (*fixtures*), el 8 (conciliación, en la prueba de integración) y el 11 (`Entidad.activa` y `Entidad.__str__`). No cambia ningún contrato.
- **ADR aplicables:** [ADR-0002](../../../docs/adr/0002-renderizado-en-servidor-con-htmx.md) (SSR con HTMX, sin JavaScript en línea, *responsive*), [ADR-0006](../../../docs/adr/0006-dos-usuarios-de-base-de-datos.md) (la pantalla y los e2e corren como `app_user`), [ADR-0010](../../../docs/adr/0010-cantidades-en-dosis-y-tipos-de-fecha.md) (saldos `Decimal` en dosis), [ADR-0011](../../../docs/adr/0011-capa-de-servicios-unica-via-de-escritura.md) (la vista no escribe ni contiene lógica: las lecturas van en `selectors.py`), [ADR-0017](../../../docs/adr/0017-busqueda-sin-acentos-con-trigram.md) (`f_unaccent(lower(...))`, mínimo de 3 caracteres y `UNION`), [ADR-0018](../../../docs/adr/0018-indices-guiados-por-consultas.md) (la consulta 1 usa sus índices), [ADR-0021](../../../docs/adr/0021-autorizacion-por-grupos-en-el-servidor.md) (permiso validado en el servidor) y [ADR-0023](../../../docs/adr/0023-pruebas-contra-postgresql-real.md) (pruebas contra PostgreSQL real).
- **Pendientes que retoma** (`docs/tickets/pendientes.md`, TK-03): el `EXPLAIN` de la consulta 1 con `ix_existencia_med_entidad` (test `lento` del selector) y el paso "Crear app_owner y app_user" del *job* `e2e`, que se revisa en el CI del PR.
