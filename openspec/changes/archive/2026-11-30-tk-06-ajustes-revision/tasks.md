# Tasks

## 1. Tests (mock-first; revisión de 410c1cb)

- [x] 1.1 Escribir con `test-writer` los tests de M1 (`inventario/tests/test_esquema.py`, paso `conteos 0005` en `test_revertir_y_volver_a_aplicar_las_migraciones`), m1 (`conteos/tests/test_services.py::test_cerrar_el_conteo`, `STATEMENT_TIMESTAMP()` en el `UPDATE` capturado), m2 (`conteos/tests/test_selectors.py::test_los_renglones_usan_uq_detalle_conteo`, con la consulta capturada del selector) y m3 (`conteos/tests/test_selectors.py`, test nuevo de la instancia leída antes del cierre). Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.2 Rojo: `dtest apps/conteos/tests/test_selectors.py -q` falla solo en el test de m3 (muestra Losartán y Tempra como pendientes); los de M1, m1 y m2 nacen en verde. Congelar los 3 archivos por su huella.

## 2. Selector (decisión 4)

- [x] 2.1 `renglones_del_conteo` decide los pendientes con `Exists` sobre el conteo `EN_PROCESO` en la base, en la misma consulta. Verificar con `dtest apps/conteos -q`.

## 3. Validación de los tests que nacen en verde (decisiones 1 a 3)

- [x] 3.1 Sin efecto la reversa de `0006` → falla el test de M1; `timezone.now()` en lugar de `Now()` → falla el de m1; después, todo restaurado y en verde. Verificar con `dtest apps/inventario/tests/test_esquema.py::test_revertir_y_volver_a_aplicar_las_migraciones apps/conteos/tests/test_services.py::test_cerrar_el_conteo -q`.

## 4. Cierre

- [x] 4.1 Verde con la huella intacta: `sha256sum -c`, `dtest -q -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, `dtest -q -m lento` y la cobertura de `apps.conteos.selectors` ≥ 90 %.
- [x] 4.2 Documentación: `CLAUDE.md` (n5: el escenario 8 y el párrafo de conteos en su lugar), la guía de TK-06 (ajuste 4 de la sección 0.4 y el *docstring* citado del selector), la casilla "El PR avisa a TK-07" de la ficha, `pendientes.md` (m4 a TK-07; los *nits* a sus destinos; la redundancia de `ix_movimiento_med_fecha` al pendiente de TK-08), el transcript `06` (entrada 77) y los anexos. `python scripts/verificar.py` sin errores y `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.

## Workflow follow-up

- `/openspec-verify-change tk-06-ajustes-revision` y `/openspec-archive-change tk-06-ajustes-revision`, sincronizando las specs.
- Commit y push solo cuando el usuario los pida.
