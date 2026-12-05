# Design

## Context

Ver `proposal.md` (Why). Lo que ya existe y condiciona el diseño:

- `apps/expresiones.sin_acentos()` (HB-05) genera exactamente `f_unaccent(lower(campo))`, la expresión de `ix_medicamento_nombre_trgm`, `ix_principio_activo_trgm` e `ix_residente_nombre`. El panel (`apps/panel.py`) ya la usa.
- La CSP de Django y de nginx es `script-src 'self'; style-src 'self'` (HB-04): ni `<script>` ni `<style>` en línea, tampoco los que inyecte una biblioteca.
- `LOGIN_URL` es el **nombre** de ruta `"login"`, no una ruta: cualquier URL armada a mano debe pasar por `resolve_url`.
- PostgreSQL corre en `postgres:17-alpine`: la intercalación de musl ordena por bytes, así que `ORDER BY primer_apellido` pone "Álvarez" después de "Torres".
- El mock tiene 13 Existencias (12 con saldo mayor a 0): no alcanza para ver la paginación de 20.
- La imagen de `web` es una sola etapa con `ARG INSTALAR_DEV` (HB-02); la de producción no debe llevar herramientas de desarrollo.

## Goals / Non-Goals

**Goals:**
- Que TK-05 reutilice el selector tal cual: sus argumentos son los campos del formulario.
- Que la misma URL sirva la página completa y el fragmento, y que ninguna respuesta HTMX quede guardada como si fuera la página.

**Non-Goals:**
- Pantallas de registro de Movimientos (TK-04) y la API (TK-05).
- JavaScript propio: toda la interactividad es HTMX declarativo.

## Decisions

1. **Selector con `UNION` de las 2 ramas** (ADR-0017). `q` se resuelve como `medicamento_id IN (rama por nombre UNION rama por principio activo)`, cada rama con `sin_acentos()` de `apps/expresiones.py` (no una copia local, como propone la guía). *Alternativa descartada:* el `Q(...) | Q(...)` de la guía, que es un `OR` entre 2 subconsultas y contradice ADR-0017. Si el ORM no admite `__in` sobre un `union()`, se arma la subconsulta con `RawSQL` o `Subquery` sin cambiar la expresión de cada rama; el test `lento` de `EXPLAIN` decide.
2. **El término se normaliza en Python con `normalizar()`** (minúsculas y sin marcas diacríticas, NFKD), como la guía. Para el español da lo mismo que `f_unaccent(lower(:q))` y deja un literal constante en el `LIKE`, que el planificador empareja con el índice trigram. *Alternativa:* `sin_acentos(Value(q))` como el panel; se descarta para conservar `normalizar`, que la guía y sus tests ya fijan.
3. **Orden por expresión sin acentos.** `entidad__tipo` (`HOGAR` < `RESIDENTE`), después `sin_acentos` de `primer_apellido` y `primer_nombre` (la expresión de `ix_residente_nombre`), `sin_acentos` del nombre comercial, la concentración y, al final, el `id` de la Existencia para que la paginación sea estable. *Alternativa descartada:* el orden por la columna cruda de la guía, que en Alpine pone los apellidos con acento al final.
4. **Validación sin consulta.** Si el formulario no es válido en una petición HTMX, la vista responde solo `_aviso.html` con `hx-swap-oob`, `HX-Reswap: none` y `HX-Push-Url: false`, antes de construir el `QuerySet`: la lista y la URL no cambian y no se consulta `existencia`. En la página completa, un formulario inválido muestra el aviso y ningún renglón.
5. **Fragmento solo para HTMX que no restaura historial.** `get_template_names` devuelve `_resultados.html` si `request.htmx` y no `request.htmx.history_restore_request`; si no, la página completa. Todas las respuestas llevan `Vary: HX-Request` (`django.utils.cache.patch_vary_headers`), para que ni el navegador ni un proxy sirvan el fragmento como página.
6. **Sesión vencida en HTMX.** `handle_no_permission` responde `HttpResponseClientRedirect` (`HX-Redirect`) a `resolve_url(settings.LOGIN_URL)` con `next` codificado (`QueryDict`/`urlencode`), así `next=/existencias/?q=losartan&entidad=103` llega completo. *Alternativa descartada:* el f-string de la guía, que daría `login?next=...` y partiría `next` en el primer `&`. Un usuario con sesión y sin permiso recibe `403`, como hace `PermissionRequiredMixin`.
7. **HTMX sin estilos en línea.** HTMX 2 inserta un `<style>` para `.htmx-indicator`, que la CSP bloquea y que el e2e detectaría. `base.html` declara `<meta name="htmx-config" content='{"includeIndicatorStyles": false}'>` y `static/css/app.css` define el indicador y la altura mínima de 44 px de los controles. HTMX se fija en la última 2.0.x (2.0.11 al explorar) en `static/js/vendor/htmx.min.js`, sin modificar.
8. **Menú condicionado al permiso.** La entrada "Existencias" de `base.html` se muestra con `perms.inventario.view_existencia`: quien no puede consultar no ve el enlace (la autorización real sigue en la vista).
9. **Playwright solo en desarrollo.** En el `Dockerfile`, con `INSTALAR_DEV=true` y como `root`, `playwright install --with-deps chromium` con `PLAYWRIGHT_BROWSERS_PATH=/ms-playwright`, para que el usuario `django` encuentre el navegador. Con `INSTALAR_DEV=false` no se instala nada.
10. **e2e como `app_user`.** `app/e2e/conftest.py` conecta `connection_created` y hace `SET ROLE app_user` en las conexiones que no son del hilo principal (las del `live_server`), como propone la guía. Los e2e usan `transaction=True, serialized_rollback=True` y `datos_demo`.
11. **Prueba de integración en este ticket.** TK-03 es el último de los 3 en integrarse y la rama ya trae TK-01 y TK-02: `test_integracion.py` es el de `docs/tickets/integracion.md`, como `app_user` (`como_app_user`) y con la conciliación vacía al final de cada test.

## Risks / Trade-offs

- [El planificador no elige `ix_existencia_med_entidad` con 13 filas aunque `enable_seqscan` esté apagado] → el test `lento` hace `ANALYZE` antes, como los de TK-01. Si aun así elige `uq_existencia`, se reporta como disputa y no se cambia el test.
- [Los textos visibles los parte djLint en varias líneas] → los tests de vista comparan el HTML con los espacios reducidos, como `test_login.py`.
- [Lighthouse, Firefox y la revisión manual a 390 px no se automatizan] → quedan como comprobación manual del cierre, anotada en el PR.
- [El paso "Crear app_owner y app_user" del *job* `e2e` solo se ve en el CI] → se revisa cuando el usuario suba la rama; hasta entonces sigue en `pendientes.md`.
- [Chromium aumenta la imagen de desarrollo en cientos de MB] → solo en desarrollo; la de producción no cambia.

## Migration Plan

Sin migraciones de base de datos (regla de la sección 6: TK-03 no crea migraciones). Desplegar es reconstruir la imagen (`make actualizar`) y ejecutar `collectstatic` para servir `htmx.min.js` y `app.css`.
