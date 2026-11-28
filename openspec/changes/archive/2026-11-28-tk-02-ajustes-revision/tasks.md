# Tasks

## 1. Tests en rojo

- [x] 1.1 Con `test-writer`, actualizar `app/apps/inventario/tests/test_services.py` con los Scenarios nuevos y modificados:
  - M1: el largo de `entregado_por` y el saldo fuera de rango;
  - m3: validar contra el estado actual de la base;
  - m4 y nit 6: fecha y hora, `actualizado_en` y notas;
  - m5: un mensaje por cada cantidad no válida;
  - M2: la segunda comprobación;
  - m1: la restricción única;
  - m2: el evento con `on_commit`.

  Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.2 Con `test-writer`, actualizar `app/apps/inventario/tests/test_concurrencia.py`:
  - M2: las correcciones simultáneas sobre saldo 0;
  - las entradas simultáneas;
  - la corrección y la baja simultáneas;
  - las transferencias hacia una fila nueva;
  - `Barrier` en el test de *deadlocks*.
- [x] 1.3 Con `test-writer`, crear `app/config/tests/test_registro.py` (`infra`).
- [x] 1.4 Rojo: ejecutar `dtest apps/inventario/tests/test_services.py -q`, `dtest apps/inventario/tests/test_concurrencia.py -q` y `dtest config/tests/test_registro.py -q`, archivo por archivo. Los tests nuevos deben fallar por el motivo esperado, y los que ya existían seguir en verde. Después, congelar los tests por su huella.

## 2. Implementación

- [x] 2.1 `services.py` y `exceptions.py`: M1, M2, m3, m2 (`on_commit`), m5 y nit 6. Verificar con `dtest apps/inventario -q`.
- [x] 2.2 `config/settings/base.py`: `LOGGING`. Verificar con `dtest config/tests/test_registro.py -q`.

## 3. Cierre

- [x] 3.1 Verde con la huella intacta. Verificar con:
  - `sha256sum -c`;
  - `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`;
  - `dtest apps/inventario --cov=apps.inventario.services --cov=apps.inventario.exceptions --cov-branch --cov-fail-under=90`;
  - 20 corridas seguidas de `test_concurrencia.py`;
  - sin `select_for_update`, que deben fallar el test de las bajas simultáneas, el de las entradas simultáneas y el de la corrección con la baja.
- [x] 3.2 Documentación (m6):
  - `CLAUDE.md`;
  - el criterio 7 del readme, con su anexo en `06-tickets-trabajo.md`;
  - la guía de TK-02;
  - `docs/tickets/pendientes.md`: quitar el largo de `entregado_por` y agregar TK-05/V2, TK-06 y "Al tocar el archivo".

  Verificar con `git diff --stat`.
- [x] 3.3 Definición de hecho:
  - `python scripts/verificar.py`;
  - `dj makemigrations --check --dry-run`;
  - `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.

## Workflow follow-up

- Commit y push solo cuando el usuario los pida.
- Ejecutar `/openspec-verify-change tk-02-ajustes-revision` y `/openspec-archive-change tk-02-ajustes-revision`, sincronizando las specs.
