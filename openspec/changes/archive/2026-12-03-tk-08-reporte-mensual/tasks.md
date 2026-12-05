# Tasks

## 1. Tests en rojo (mock-first; guía, paso 0 y sección 3)

- [x] 1.1 Con `test-writer`: `apps/reportes/tests/test_selectors.py`, `apps/api/tests/test_views_reporte_mensual.py`, el escenario 12 de `test_integracion.py` y la lista de `test_una_sola_busqueda_por_texto` en `apps/catalogo/tests/test_selectors.py`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.2 Comprobar el rojo archivo por archivo (`dtest <archivo> -q`): error de importación en los 2 nuevos, 1 fallo en `test_integracion.py` (`NoReverseMatch`) y 1 en `apps/catalogo/tests/test_selectors.py`. Congelar por la huella (`git add` y `sha256sum`).

## 2. La app y el cambio de nombre (guía, paso 1)

- [x] 2.1 `apps/reportes/apps.py`, `INSTALLED_APPS` e `inicio_del_dia`. Verificar con `dj check` y `dtest apps/inventario apps/conteos -q -m "not lento" --deselect apps/inventario/tests/test_integracion.py::test_el_reporte_coincide_con_las_existencias`, en verde.

## 3. El selector (guía, pasos 2 y 3)

- [x] 3.1 `apps/reportes/exceptions.py` y `apps/reportes/selectors.py`. Verificar con `dtest apps/reportes -q` (64 en verde, con los 9 `lento`) y `dtest apps/catalogo/tests/test_selectors.py -q`.

## 4. La API (guía, paso 4)

- [x] 4.1 Los serializers, `ReporteMensualApi` y su ruta. Verificar con `dtest apps/api -q` y `dtest -m integracion -q` (12 en verde).

## 5. Verde, huella y cierre (guía, paso 5 y sección 5)

- [x] 5.1 Huella intacta: `sha256sum -c`, `git diff --stat` vacío sobre los congelados y `git status` sin tests fuera del plan.
- [x] 5.2 Suite y cobertura: `python scripts/verificar.py`, `dtest -q -m "not e2e"` (1334 y 1 omitido), `dtest apps/reportes -q -m lento` (9), `make e2e`, 100 % de `apps.reportes`, ≥ 95 % de `apps.api`, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80` y `dj makemigrations --check --dry-run`.
- [x] 5.3 Solo lectura y archivos sin cambios: los comandos 4 y 5 de la sección 5 de la guía, y `make openapi` (0 errores y 2 advertencias).
- [x] 5.4 Roturas a propósito: 3 de la sección 3.5 de la guía hacen fallar los tests, y la huella sigue intacta.
- [x] 5.5 Prueba de humo con `curl` a través de nginx (guía, sección 5).
- [x] 5.6 Documentación: la tabla del paso 5 de la guía. Verificar que los anexos coinciden con el readme.
- [x] 5.7 `python .claude/hooks/bloquear_secretos.py --escanear-repo` y `/openspec-verify-change tk-08-reporte-mensual`.

## 6. Correcciones de la revisión adversarial

- [x] 6.1 Con `test-writer`: los tests corregidos y los nuevos (guía, secciones 3.1 a 3.4). En rojo, `test_una_suma_mayor_que_el_maximo_de_una_cantidad` por el máximo del contrato; los demás, comprobados con 17 roturas a propósito. Congelados otra vez.
- [x] 6.2 `TotalDelMes` en `docs/api/openapi.yaml`. Verificar con `dtest apps/api -q` (194 en verde) y `make openapi` (0 errores y 2 advertencias).
- [x] 6.3 Los planes con `EXPLAIN (ANALYZE, BUFFERS)` (guía, sección 5): menos de 0.21 s.

## Workflow follow-up

- `/openspec-archive-change tk-08-reporte-mensual`, sincronizando las specs. Después, `openspec validate --specs --strict` pasa las 9.
- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión adversarial en el PR #3.
