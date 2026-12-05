# Spec Delta

## MODIFIED Requirements

### Requirement: Movimientos de un período en la hora del hogar

El historial de una Entidad DEBE (MUST) aceptar `desde` y `hasta` opcionales, fechas de calendario incluidas en la hora del hogar: desde las 00:00 de `desde` hasta antes de las 00:00 del día siguiente a `hasta`. Cada límite DEBE (MUST) funcionar solo, y sin ninguno el historial DEBE (MUST) quedar igual (punto 17). El filtro DEBE (MUST) comparar la fecha y hora con 2 instantes, para usar los índices de la consulta c (ADR-0018), sin N+1.

#### Scenario: Sin período, el historial no cambia (TK-07, punto de integración 17)

- **WHEN** pido el historial de María con Metformina sin `desde` ni `hasta`
- **THEN** son los Movimientos 24, 23, 22, 15 y 5

#### Scenario: Los Movimientos del período del conteo 2 (HU-03, "Revisar los movimientos del período")

- **WHEN** pido el historial del Hogar con Omeprazol del 1 al 15 de octubre de 2026
- **THEN** solo sale el 28 (la rotura del 5 de octubre)
- **AND** la entrada 2, del 1 de septiembre, queda fuera

#### Scenario: El período se mide en la hora del hogar (TK-07, descripción técnica 5)

- **GIVEN** la baja 15 de María, de las 20:00 del 30 de septiembre de 2026 (las 02:00 del 1 de octubre en UTC)
- **WHEN** pido el historial de María con Metformina del 1 al 30 de septiembre
- **THEN** son los Movimientos 15 y 5
- **AND** desde el 1 de octubre son el 24, el 23 y el 22

#### Scenario: Un solo límite o el último día posible (TK-07, pruebas)

- **WHEN** pido el historial solo con `desde`, solo con `hasta`, o con `hasta` en el último día que admite la fecha
- **THEN** cada límite filtra sin el otro
- **AND** el último día posible no da error y no pone tope

#### Scenario: El período usa los índices de la consulta c (revisión adversarial de `f064942`, M4)

- **GIVEN** los recorridos secuenciales y los `Index Scan` desalentados
- **AND** sin `ix_movimiento_med_fecha` ni `brin_movimiento_fecha`, que también sirven para Medicamento y fecha (con un solo Medicamento, PostgreSQL los prefiere)
- **WHEN** se explica el historial del Hogar con Omeprazol del 1 al 15 de octubre de 2026
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`
- **AND** no convierte la fecha y hora a fecha (`::date` ni `AT TIME ZONE`)

#### Scenario: El período sin N+1 (TK-07, criterios de calidad)

- **WHEN** el período tiene 1 Movimiento y después 2
- **THEN** las 2 consultas hacen el mismo número de consultas a la base
