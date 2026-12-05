# Tasks

## 1. Requisitos previos (guía, pasos 0.2 y 1)

- [x] 1.1 Comprobar que TK-01 está en la rama y que los *fixtures* existen. Verificar con `dtest apps/inventario/tests/test_esquema.py -q` en verde y con `dtest --fixtures apps/inventario | grep -E "datos_demo|demo|como_app_user"`, que debe mostrar los 3.

## 2. Tests en rojo (mock-first; guía, pasos 2 y 3)

- [x] 2.1 Escribir con `test-writer` `apps/inventario/tests/test_services.py`, un test por Scenario de `specs/inventario/spec.md`, como `app_user` y con el mock. Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.2 Escribir con `test-writer` `apps/inventario/tests/test_concurrencia.py`, con hilos y `transaction=True, serialized_rollback=True`, como `app_user`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.3 Rojo. Ejecutar `dtest apps/inventario/tests/test_services.py -q` y `dtest apps/inventario/tests/test_concurrencia.py -q`, archivo por archivo: deben fallar con `ImportError` de `apps.inventario.services`/`exceptions`. `test_esquema.py` sigue en verde. Congelar los tests por su huella.

## 3. Excepciones y funciones privadas (guía, pasos 4 y 5)

- [x] 3.1 Crear `apps/inventario/exceptions.py`, con las 10 excepciones y su `code`. Verificar con `dtest apps/inventario/tests/test_services.py -k codigo -q`.
- [x] 3.2 Crear `apps/inventario/services.py`, con `_validar_cantidad`, `_validar_destino`, `_bloquear_saldos`, `_aplicar` y `_crear_movimiento`. Verificar con `dtest apps/inventario/tests/test_concurrencia.py -k fuera_de_una_transaccion -q`.

## 4. Funciones públicas (guía, paso 6)

- [x] 4.1 `registrar_entrada`. Verificar con `dtest apps/inventario/tests/test_services.py -k entrada -q`.
- [x] 4.2 `transferir`. Verificar con `dtest apps/inventario/tests/test_services.py -k transferencia -q`.
- [x] 4.3 `dar_de_baja`. Verificar con `dtest apps/inventario/tests/test_services.py -k "baja or cantidad or media_tableta" -q`.
- [x] 4.4 `corregir`, con el inverso exacto y la traducción de `uq_movimiento_corrige`. Verificar con `dtest apps/inventario/tests/test_services.py apps/inventario/tests/test_concurrencia.py -q`.

## 5. Verde (guía, paso 7)

- [x] 5.1 Verde completo con la huella intacta. Verificar con `sha256sum -c <tmp>/TK-02/congelados.sha256`, `dtest apps/inventario -q` y `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`.
- [x] 5.2 Comprobar que el test de carrera detecta el fallo. Quitar temporalmente `.select_for_update()` y ejecutar `dtest apps/inventario/tests/test_concurrencia.py -k dos_bajas -q`: debe fallar. Volver a ponerlo y confirmar el verde.

## 6. Cierre (guía, sección 5)

- [x] 6.1 Ejecutar la sección 5 de la guía:
  - ruff;
  - `dtest apps/inventario -q`;
  - cobertura ≥ 90 % en `services.py` y 100 % de ramas en `exceptions.py`, con `dtest apps/inventario --cov=apps.inventario.services --cov=apps.inventario.exceptions --cov-branch --cov-report=term-missing --cov-fail-under=90`;
  - el `git grep` del comando 4, solo con líneas de `services.py`;
  - 20 ejecuciones seguidas de `test_concurrencia.py`;
  - la prueba manual con `dj shell`.
- [x] 6.2 Actualizar `readme.md` (casillas de la ficha de TK-02), `CLAUDE.md` (estado del repositorio), la guía de TK-02 (diferencias con lo implementado) y `docs/tickets/pendientes.md` (quitar el hallazgo 9). Verificar con `git diff --stat`.
- [x] 6.3 Definición de hecho:
  - `python scripts/verificar.py` sin errores;
  - `dj makemigrations --check --dry-run` sin cambios;
  - cobertura ≥ 80 % en `apps/`;
  - `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.

## Workflow follow-up

- Commit y push solo cuando el usuario los pida (`/commit` y `/push`). En el PR van la salida de la cobertura y 2 líneas sobre cómo se evitan las carreras y los *deadlocks*.
- Ejecutar `/openspec-verify-change tk-02-servicio-movimientos` y `/openspec-archive-change tk-02-servicio-movimientos`, sincronizando las specs.
