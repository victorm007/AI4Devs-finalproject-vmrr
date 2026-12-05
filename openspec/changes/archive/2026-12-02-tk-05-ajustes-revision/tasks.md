# Tasks

## 1. Tests en rojo

- [x] 1.1 Con `test-writer`:
  - M1 en `apps/api/tests/test_errores.py` (3 excepciones) y `test_views_existencias.py` (1001 parámetros);
  - M6, M7 y N1 en `test_views_existencias.py`;
  - M3 en `config/tests/test_configuracion.py`;
  - M5 en `tests/test_compose.py`.

  Verificar con `python scripts/verificar.py --corregir` y `python scripts/verificar.py --herramientas`.
- [x] 1.2 Comprobar el rojo: los 2 tests de M1 fallan porque llega `500 ERROR_INTERNO`. Verificar con `dtest apps/api/tests/test_errores.py -q` y `dtest apps/api/tests/test_views_existencias.py -q`.
- [x] 1.3 Validar con una mutación los que nacen en verde (M3, M5, M6, M7 y N1), y deshacerla. Congelar por la huella.

## 2. Implementación

- [x] 2.1 M1 en `apps/api/errores.py`, con su *docstring*. Verificar con `dtest apps/api -q`.

## 3. Documentación

- [x] 3.1 El readme (ficha de TK-05), la guía de TK-05 (decisiones 7, 10 y 11), `pendientes.md` (M2 y M4) y `CLAUDE.md`. Verificar con `grep`.

## 4. Verde y cierre

- [x] 4.1 Huella intacta, `python scripts/verificar.py`, `make test-ci`, `dtest apps/api --cov=apps.api --cov-branch --cov-fail-under=95`, `dtest -m lento -q`, `make e2e`, `python -m pytest tests -q`, `dj makemigrations --check --dry-run` y `make openapi`.
- [x] 4.2 Prueba con curl: 1101 parámetros dan `400` a través de nginx.
- [x] 4.3 El transcript `06` con su anexo, `python .claude/hooks/bloquear_secretos.py --escanear-repo`, `/openspec-verify-change` y `/openspec-archive-change`.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida, y después la revisión acotada en el PR #3.
