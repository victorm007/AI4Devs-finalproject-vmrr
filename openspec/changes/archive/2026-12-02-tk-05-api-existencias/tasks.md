# Tasks

## 1. Preparación: dependencias y montaje del contrato (guía, paso 1)

- [x] 1.1 Fijar `djangorestframework==3.18.3`, `jsonschema==4.26.0` y `PyYAML==6.0.4`, montar `./docs/api` en `/docs/api:ro` y correr `make actualizar`. Verificar con `docker compose exec web python -c "import rest_framework, jsonschema, yaml"`, `MSYS_NO_PATHCONV=1 docker compose exec web head -1 /docs/api/openapi.yaml` (`openapi: 3.2.0`) y un `touch` en `/docs/api`, que falla con `Read-only file system`.

## 2. Tests en rojo (mock-first; guía, paso 2 y sección 3)

- [x] 2.1 Con `test-writer`: el *helper* de `app/pruebas.py`, `apps/api/__init__.py` y `apps/api/tests/` (`__init__.py`, `test_contrato.py`, `test_errores.py` y `test_views_existencias.py`), con las 3 comprobaciones de la decisión 10. Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.2 Con `test-writer`: `test_buscar_existencias_acepta_ids` en `apps/inventario/tests/test_selectors.py`, y el escenario 10 con su párrafo en `test_integracion.py`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.3 Comprobar el rojo archivo por archivo (`dtest <archivo> -q`): `NoReverseMatch` en las vistas, `ModuleNotFoundError` en los errores, y en integración solo el escenario 10; `test_contrato.py` y `-k ids` nacen en verde. Congelar por la huella (`git add` y `sha256sum`).

## 3. App y configuración de DRF (guía, paso 3)

- [x] 3.1 `apps/api/apps.py`, `apps/api/drf.py`, `INSTALLED_APPS` y `REST_FRAMEWORK`. Verificar con `dj check` (`1 silenced`).

## 4. Errores (guía, paso 4)

- [x] 4.1 `apps/api/errores.py`. Verificar con `dtest apps/api/tests/test_errores.py -q`.

## 5. Consulta, paginación, respuesta, vista y URL (guía, pasos 5 y 6)

- [x] 5.1 `apps/api/paginacion.py`, `serializers.py`, `views.py` y `urls.py`, y la ruta `api/v1/` en `config/urls.py`. Verificar con `dtest apps/api -q`.

## 6. Integración (guía, paso 7)

- [x] 6.1 "Ampliación de TK-05" en `docs/tickets/integracion.md` (10 escenarios) y los *docstrings* de `buscar_existencias` y `FiltroExistenciasForm`. Verificar con `dtest -m integracion -q`.

## 7. Verde, huella y cierre (guía, paso 8 y sección 5)

- [x] 7.1 Huella intacta: `sha256sum -c`, `git diff --stat` vacío sobre los congelados y `git status` sin tests fuera del plan.
- [x] 7.2 Suite y cobertura: `python scripts/verificar.py`, `dtest -q -m "not e2e"`, `make e2e`, `dtest apps/api --cov=apps.api --cov-branch --cov-fail-under=95`, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80` y `dj makemigrations --check --dry-run`.
- [x] 7.3 Contrato y solo lectura: `make openapi` (0 errores y 2 advertencias), `git diff --stat -- docs/api` vacío y los 2 comandos 4 de la sección 5 de la guía (sin resultados, y 8 archivos).
- [x] 7.4 Prueba de humo con `curl` a través de nginx (guía, sección 5).
- [x] 7.5 Documentación: `pendientes.md` (quitar el de `q` y mover los 3 de la V2), `readme.md` (ficha de TK-05), `CLAUDE.md` y el transcript `06-tickets-trabajo.md` con su anexo.
- [x] 7.6 `python .claude/hooks/bloquear_secretos.py --escanear-repo`, `/openspec-verify-change tk-05-api-existencias` y `/openspec-archive-change tk-05-api-existencias`, sincronizando las specs.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión adversarial de TK-05 en el PR #3.
