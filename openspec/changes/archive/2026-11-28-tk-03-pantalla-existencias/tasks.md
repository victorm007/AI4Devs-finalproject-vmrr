# Tasks

## 1. Preparación (guía, paso 1 y sección 3.4; la hace `implementer`)

- [x] 1.1 Fijar `django-htmx==1.29.0` en `app/requirements.txt` y `pytest-playwright==0.10.0` en `app/requirements-dev.txt` (las últimas estables al explorar; se vuelven a comprobar con `pip index versions`). Verificar con `docker compose exec web pip show django-htmx pytest-playwright`.
- [x] 1.2 Descargar HTMX 2.0.11 a `app/static/js/vendor/htmx.min.js`, sin modificar. Verificar que empieza con JavaScript y contiene `2.0.11`.
- [x] 1.3 En `app/Dockerfile`, Chromium solo con `INSTALAR_DEV=true` (`PLAYWRIGHT_BROWSERS_PATH=/ms-playwright`). Reconstruir con `docker compose up -d --build web` y verificar `docker compose exec web python -m playwright --version`.

## 2. Tests en rojo (mock-first; guía, paso 2; los escribe `test-writer`)

- [x] 2.1 `apps/inventario/tests/test_selectors.py`, con los Scenarios de búsqueda, filtros, orden y los 2 `EXPLAIN` (`lento`). Rojo esperado: `ModuleNotFoundError: apps.inventario.selectors`. Verificar con `dtest apps/inventario/tests/test_selectors.py -q`.
- [x] 2.2 `apps/inventario/tests/test_formularios.py` (etiquetas, egresados marcados y orden de la lista de entidades). Rojo esperado: `ModuleNotFoundError: apps.inventario.forms`. Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.
- [x] 2.3 `apps/inventario/tests/test_templatetags.py` (filtro `dosis`). Rojo esperado: `ModuleNotFoundError: apps.inventario.templatetags`. Verificar con `dtest apps/inventario/tests/test_templatetags.py -q`.
- [x] 2.4 `apps/inventario/tests/test_views_existencias.py` (página y fragmento, aviso, estado vacío, permisos, `next`, `HX-Redirect`, historial, `Vary`, CSP, menú y N+1). Rojo esperado: `NoReverseMatch: 'inventario' is not a registered namespace`. Verificar con `dtest apps/inventario/tests/test_views_existencias.py -q`.
- [x] 2.5 `apps/inventario/tests/test_integracion.py` (`docs/tickets/integracion.md`). Rojo esperado: `NoReverseMatch`. Verificar con `dtest apps/inventario/tests/test_integracion.py -q`.
- [x] 2.6 Ajustar `apps/accounts/tests/test_login.py` a la nueva página de inicio. Rojo esperado: fallan los tests que esperan `/existencias/`. Verificar con `dtest apps/accounts/tests/test_login.py -q`.
- [x] 2.7 `app/e2e/conftest.py` y `app/e2e/test_existencias.py` (búsqueda en vivo, aviso, celular con 44 px, teclado, sin errores de JavaScript ni de CSP). Rojo esperado: el login no lleva a `/existencias/`. Verificar con `pytest -m e2e e2e/ -q` en `web` como `app_owner` y con `DJANGO_ALLOW_ASYNC_UNSAFE=true`.
- [x] 2.8 Rojo comprobado archivo por archivo, el resto de la suite en verde y los tests congelados por su huella (`sha256sum`).

## 3. Selector (guía, paso 3)

- [x] 3.1 `apps/inventario/selectors.py`: `normalizar` y `buscar_existencias`, con `sin_acentos()` de `apps/expresiones.py`, `UNION` de las 2 ramas y el orden sin acentos (design, decisiones 1 a 3). Verificar con `dtest apps/inventario/tests/test_selectors.py -q` y `dtest apps/inventario/tests/test_selectors.py -m lento -q`.

## 4. Formulario (guía, paso 4)

- [x] 4.1 `apps/inventario/forms.py`: `FiltroExistenciasForm`, con los campos iguales a los argumentos del selector. Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.

## 5. Vista, URLs y configuración (guía, pasos 1 y 5)

- [x] 5.1 `django_htmx` y su *middleware* en `config/settings/base.py`; `LOGIN_REDIRECT_URL = "inventario:existencias"`.
- [x] 5.2 `apps/inventario/views.py` (`ExistenciasView`, design, decisiones 4 a 6) y `apps/inventario/urls.py`; en `config/urls.py`, la raíz a `inventario:existencias`. Verificar con `dtest apps/accounts/tests/test_login.py -q` y con los tests de redirección de `test_views_existencias.py`.

## 6. Filtro `dosis` (guía, paso 6)

- [x] 6.1 `apps/inventario/templatetags/inventario_extras.py`. Verificar con `dtest apps/inventario/tests/test_templatetags.py -q`.

## 7. Plantillas y estáticos (guía, paso 7)

- [x] 7.1 `existencias.html`, `_resultados.html` y `_aviso.html`; en `base.html`, HTMX, `htmx-config`, `css/app.css` y la entrada "Existencias"; `static/css/app.css` (design, decisiones 7 y 8). Verificar con `dtest apps/inventario apps/accounts -q` y `python scripts/verificar.py`.
- [x] 7.2 e2e en verde. Verificar con `pytest -m e2e e2e/ -q` en `web`.

## 8. Verde e integración (guía, paso 8; `integracion.md`)

- [x] 8.1 Huella intacta y suite completa. Verificar con `sha256sum -c`, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, `dtest -m lento -q` y los e2e.
- [x] 8.2 Comprobaciones de `integracion.md`, sección 1 (*fixtures*, `git grep` de escrituras, migraciones y permisos), y sección 3 completa: instalación limpia con `docker compose down -v` (autorizado; borra la base local), migraciones, mock, suite, e2e, prueba de humo con `curl` y `DELETE` rechazado a `app_user`.

## 9. Cierre (guía, secciones 5 y 6)

- [x] 9.1 Sección 5 de la guía: ruff y djLint, `dtest apps/inventario -q`, e2e, `curl` con `consulta.demo` (6 renglones y `HX-Reswap: none`), `EXPLAIN` con `ix_medicamento_nombre_trgm` y tiempo del fragmento menor a 0.3 s.
- [x] 9.2 Capturas de escritorio y de celular (Playwright, en `web`) para la sección 1.3 del readme.
- [x] 9.3 Documentación: `readme.md` (casillas de la ficha de TK-03, secciones 1.3 y 1.4), `CLAUDE.md` (estado del repositorio), la guía de TK-03 (diferencias con lo implementado), `docs/tickets/pendientes.md` y el transcript `06-tickets-trabajo.md`. Verificar con `git diff --stat`.
- [x] 9.4 Definición de hecho: `python scripts/verificar.py` sin errores, `dj makemigrations --check --dry-run` sin cambios, cobertura ≥ 80 % en `apps/` y `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.

## Workflow follow-up

- Revisión manual en Chrome y Firefox, a 390 px, Lighthouse ≥ 90 y consola sin avisos de CSP: la hace el usuario y la anota en el PR.
- El paso "Crear app_owner y app_user" del *job* `e2e` se revisa en el CI cuando el usuario suba la rama (`/push`).
- Commit y push solo cuando el usuario los pida (`/commit` y `/push`).
- Ejecutar `/openspec-verify-change tk-03-pantalla-existencias` y `/openspec-archive-change tk-03-pantalla-existencias`, sincronizando las specs.
