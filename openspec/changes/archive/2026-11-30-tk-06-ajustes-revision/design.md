# Design

## Context

Revisión adversarial de `410c1cb` (PR #3, comentario del 30 de noviembre). El código de TK-06 es correcto; los hallazgos atendidos son tests que no prueban del todo lo que su Scenario promete (M1, m1, m2, m5) y un selector que confía en el estado de la instancia que recibe (m3). Motivación: ver proposal.md.

## Goals / Non-Goals

**Goals:**
- Que cada test atendido falle si se rompe lo que su Scenario promete.
- Que `renglones_del_conteo` no muestre pendientes de un conteo que la base ya tiene cerrado.

**Non-Goals:**
- Decidir si un Medicamento inactivo con saldo 0 debe salir de los pendientes (m4): pasa a `pendientes.md` (TK-07, que dibuja la pantalla y puede decidirlo con el dueño del producto).
- Los *nits* 1, 2, 3, 4 y 6 (rutas en los *docstrings*, `pickle` de las excepciones, el alcance de "sin *deadlocks*", la nota sin tope, la validación duplicada de la cantidad): a `pendientes.md`. El *nit* 5 (`CLAUDE.md`) sí se corrige aquí, por decisión del usuario.

## Decisions

1. **M1 en el test de migraciones que ya existe** (`inventario/tests/test_esquema.py::test_revertir_y_volver_a_aplicar_las_migraciones`), con un paso nuevo al principio: `migrate conteos 0005`, sin `uq_conteo_en_proceso` en `pg_indexes` y sin permisos de la app `conteos` en los 2 grupos; al final, tras `migrate`, el índice y 2 y 6 permisos de `conteos`. Es el único test que ya revierte `conteos` con `transaction=True`; uno aparte repetiría todo el andamiaje. Nace en verde (regresión): se valida dejando sin efecto, temporalmente, la reversa de `0006` (`retirar_permisos`), con lo que el test debe fallar.
2. **m1 por el SQL, no por el valor.** La hora de Python y la de PostgreSQL salen del mismo reloj, así que ninguna comparación de valores distingue `datetime.now(UTC)` de `Now()`. El test captura las consultas del cierre (`CaptureQueriesContext`) y exige que el `UPDATE "conteo_fisico"` asigne `"cerrado_en" = STATEMENT_TIMESTAMP()`, que es como Django 5.2 escribe `Now()` en PostgreSQL. Se conserva el parche de `timezone.now`. Nace en verde: se valida cambiando temporalmente `Now()` por `timezone.now()` en `cerrar_conteo`.
3. **m2 con la consulta capturada:** `CaptureQueriesContext` alrededor de `renglones_del_conteo(conteo=conteo_2)`; se explica la consulta de `detalle_conteo` (la de los capturados), como ya hace el `EXPLAIN` de la búsqueda del conteo abierto en `test_services.py`. Nace en verde (regresión de un test de plan).
4. **m3 con `Exists` en la consulta de los pendientes:** `Medicamento.objects.filter(existencias__entidad_id=..., Exists(ConteoFisico en proceso con ese pk))`. Siguen siendo 2 consultas (los capturados y los pendientes) y el estado lo decide la base, no la instancia. Alternativa descartada: releer el conteo (una tercera consulta, rompe "2 consultas sin N+1"); actualizar la instancia que recibe `cerrar_conteo` (no cubre el cierre de otro usuario). Un conteo cerrado pasa de 1 a 2 consultas (la de pendientes devuelve vacío): aceptable. Rojo real: hoy la instancia vieja muestra Losartán y Tempra como pendientes.
5. **m5 solo en la spec de `inventario`:** el test ya hace lo que la precondición nueva dice (`design` de `tk-06-servicio-conteos`, decisión 11). La redundancia posible de `ix_movimiento_med_fecha` se decide con el año de datos sintéticos de TK-08.

## Risks / Trade-offs

- [m1 fija la forma del SQL de Django 5.2 (`STATEMENT_TIMESTAMP()`)] → Si Django cambia cómo escribe `Now()`, el test falla con un mensaje claro y se ajusta al actualizar Django (como los tests de SQL de TK-02 en `pendientes.md`).
- [Los tests de M1, m1 y m2 nacen en verde] → Cada uno se valida con su sabotaje temporal (decisiones 1 a 3), anotado en el cierre.
