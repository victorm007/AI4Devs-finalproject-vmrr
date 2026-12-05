# Tasks

## 1. Tests en rojo (mock-first; guía, paso 0 y sección 3)

- [x] 1.1 Con `test-writer`: `apps/catalogo/tests/test_selectors.py`, `apps/api/tests/test_views_medicamentos.py`, los 2 tests de `test_errores.py`, el de `test_contrato.py` y el escenario 11 de `test_integracion.py`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.2 Comprobar el rojo archivo por archivo (`dtest <archivo> -q`): `ImportError` en los 2 nuevos, 2 fallos en `test_errores.py`, 1 fallo en `test_integracion.py` (`NoReverseMatch`), y `test_contrato.py` en verde. Congelar por la huella (`git add` y `sha256sum`).

## 2. Mover la búsqueda, sin cambiar nada más (guía, paso 1)

- [x] 2.1 `normalizar` en `apps/expresiones.py`, `medicamentos_por_texto` en `apps/catalogo/selectors.py` y su uso en `apps/inventario/selectors.py`. Verificar con `dj check` (`1 silenced`) y `dtest apps/inventario apps/conteos apps/api/tests/test_views_existencias.py -q --deselect apps/inventario/tests/test_integracion.py::test_el_catalogo_y_las_existencias_encuentran_lo_mismo`, en verde y con los `lento`.

## 3. El selector (guía, paso 2)

- [x] 3.1 `buscar_medicamentos` en `apps/catalogo/selectors.py`. Verificar con `dtest apps/catalogo/tests/test_selectors.py -q` (21 en verde, con los 2 `lento`).

## 4. La API (guía, paso 3)

- [x] 4.1 `ConsultaConTexto`, `ConsultaMedicamentos` y `MedicamentoSerializer`; `MedicamentosApi` y su ruta; un error por parámetro en `_errores_de_campo`. Verificar con `dtest apps/api apps/catalogo -q` (239 en verde) y `dtest -m integracion -q`.

## 5. Verde, huella y cierre (guía, paso 4 y sección 5)

- [x] 5.1 Huella intacta: `sha256sum -c`, `git diff --stat` vacío sobre los congelados y `git status` sin tests fuera del plan.
- [x] 5.2 Suite y cobertura: `python scripts/verificar.py`, `dtest -q -m "not e2e"`, `dtest apps -q -m lento` (13), `make e2e`, `dtest apps/api apps/catalogo/tests/test_selectors.py --cov=apps.api --cov=apps.catalogo.selectors --cov-branch --cov-fail-under=95`, 100 % de `catalogo/selectors.py`, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80` y `dj makemigrations --check --dry-run`.
- [x] 5.3 Solo lectura, búsqueda única y archivos sin cambios: los comandos 4 y 5 de la sección 5 de la guía, y `make openapi` (0 errores y 2 advertencias).
- [x] 5.4 Roturas a propósito: las 3 primeras de la sección 0.4 de la guía y las 3 del contrato (sección 3.5) hacen fallar los tests. Al final, `git diff --stat HEAD -- docs/api` queda vacío y la huella sigue intacta.
- [x] 5.5 Prueba de humo con `curl` a través de nginx (guía, sección 5).
- [x] 5.6 Documentación: la tabla del paso 4 de la guía (`readme.md`, `CLAUDE.md`, `integracion.md`, `pendientes.md`, la guía, y los anexos de `05` y `06` con el transcript). Verificar que los anexos coinciden con el readme.
- [x] 5.7 `python .claude/hooks/bloquear_secretos.py --escanear-repo` y `/openspec-verify-change tk-10-api-medicamentos`.

## Workflow follow-up

- `/openspec-archive-change tk-10-api-medicamentos`, sincronizando las specs. Después, `openspec validate --specs --strict` pasa las 8.
- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión adversarial en el PR #3.
