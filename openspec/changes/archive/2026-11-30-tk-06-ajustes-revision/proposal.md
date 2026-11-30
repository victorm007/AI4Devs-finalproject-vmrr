# Ajustes de la revisión adversarial de TK-06

**Historia:** HU-03 · **Ticket:** TK-06 · **Épica:** EP-04

## Why

La revisión adversarial de `410c1cb` (PR #3) no encontró bloqueantes ni contradicciones con los ADR, pero dejó 1 mayor, 5 menores y 6 *nits*. El usuario decidió atender el mayor y los menores 1, 2, 3 y 5, y llevar el menor 4 y los *nits* a `docs/tickets/pendientes.md`.

## What Changes

- **M1 · La vuelta atrás de `conteos/0006` y `0007` con test:** el test de las migraciones revierte `conteos` hasta `0005` y comprueba que desaparecen `uq_conteo_en_proceso` y los permisos de los grupos sobre los conteos, y que regresan al volver a migrar.
- **m1 · La hora de cierre la pone la base, comprobado:** el test del cierre exige que el `UPDATE` de `conteo_fisico` asigne `cerrado_en` con la hora de PostgreSQL (`STATEMENT_TIMESTAMP()`), no con un valor de Python. La guía deja de afirmar más de lo que el test garantiza.
- **m2 · El `EXPLAIN` de la consulta 2a usa la consulta real del selector:** captura las consultas de `renglones_del_conteo` en lugar de reescribir una copia.
- **m3 · Los renglones de un conteo cerrado no dependen de la instancia:** `renglones_del_conteo` decide si hay pendientes según el estado del conteo en la base, en la misma consulta de los pendientes (siguen siendo 2 consultas). Una instancia leída antes de un cierre ya no muestra pendientes.
- **m5 · El Scenario de `inventario` dice lo que prueba su test:** "Salidas y entradas de un período usan su índice" quita antes los índices que también sirven para medicamento y fecha (`ix_movimiento_med_fecha` y `brin_movimiento_fecha`). La posible redundancia de `ix_movimiento_med_fecha` (ADR-0018) pasa al pendiente de TK-08.
- **n5 · `CLAUDE.md`:** el estado del repositorio menciona el escenario 8 de la prueba de integración, y el párrafo de conteos sale de en medio del de Existencias.
- **A `pendientes.md`:** m4 (un Medicamento inactivo con saldo 0 queda como pendiente del conteo, a TK-07) y los *nits* 1, 2, 3, 4 y 6 (al tocar el archivo, TK-05 y TK-07).
- **Documentación:** la casilla "El PR avisa a TK-07" de la ficha (el aviso ya está en el PR #3) y la entrada del transcript.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: el requisito "Renglones del conteo a ciegas" suma que el estado del conteo se lee de la base (Scenario de la instancia vieja).
- `inventario`: el Scenario "Salidas y entradas de un período usan su índice" agrega su precondición.

## Impact

- **Código:** `app/apps/conteos/selectors.py` (`renglones_del_conteo`). Tests: `app/apps/conteos/tests/test_services.py`, `test_selectors.py` y `app/apps/inventario/tests/test_esquema.py`. Sin migraciones ni dependencias nuevas.
- **Puntos de integración:** el 12 (selector de los renglones): la firma no cambia, y deja de exigir que se le pase una instancia recién leída.
- **ADR:** 0015 (el conteo no ajusta), 0018 (índices guiados por consultas) y 0027 (sin cambios en las FK).
