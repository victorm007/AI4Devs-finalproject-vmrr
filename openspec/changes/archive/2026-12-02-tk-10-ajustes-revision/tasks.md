# Tasks

## 1. Tests (mock-first)

- [x] 1.1 Con `test-writer`: M2 y el comentario en `apps/api/tests/test_errores.py`, M4 en `apps/api/tests/test_views_medicamentos.py` y M3 en `apps/catalogo/tests/test_selectors.py`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.2 Comprobar el rojo archivo por archivo (`dtest <archivo> -q`): en `test_errores.py` falla solo el test de los 2 errores sin campo; los otros 2 archivos nacen en verde. Congelar por la huella.

## 2. M2: los errores sin campo

- [x] 2.1 `_errores_de_campo` (`apps/api/errores.py`). Verificar con `dtest apps/api -q`.

## 3. Verde, huella y cierre

- [x] 3.1 Huella intacta, y roturas a propósito: quitar un `sin_acentos()` con `activo=False`, ignorar el resultado de la búsqueda en las 2 consultas, una tercera comparación en el catálogo, y las listas viejas del detector. Cada una hace fallar un test nuevo.
- [x] 3.2 Suite y cobertura: `python scripts/verificar.py`, `dtest -q -m "not e2e"`, `dtest apps/api -q --cov=apps.api --cov-branch --cov-fail-under=95` (sola, por D6), `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, `dj makemigrations --check --dry-run` y `make openapi`.
- [x] 3.3 Documentos: M1, M5, D1, D3, D5 y D6, y los anexos de `05` y `06` con el transcript. Verificar que los anexos coinciden con el readme.
- [x] 3.4 `python .claude/hooks/bloquear_secretos.py --escanear-repo` y `/openspec-verify-change tk-10-ajustes-revision`.

## Workflow follow-up

- `/openspec-archive-change tk-10-ajustes-revision`, sincronizando las specs. Después, `openspec validate --specs --strict` pasa las 8.
- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión acotada en el PR #3.
