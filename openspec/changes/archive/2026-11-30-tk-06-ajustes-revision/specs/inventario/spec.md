# Spec Delta

## MODIFIED Requirements

### Requirement: Consultas de Movimientos por período con índice

Las consultas de Movimientos de una Entidad y un Medicamento en un período (consulta 2c de la sección 3.3) DEBEN (MUST) poder usar `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`, sin *Seq Scan* sobre `movimiento` con un año de datos.

#### Scenario: Salidas y entradas de un período usan su índice (TK-01, criterio 11)

- **GIVEN** el dataset mock cargado, sin `ix_movimiento_med_fecha` ni `brin_movimiento_fecha`, que también sirven para un Medicamento y un período (con pocas filas el planificador puede preferirlos; cierre de TK-06)
- **WHEN** se ejecuta `EXPLAIN` de las salidas y de las entradas de una Entidad y un Medicamento en un mes
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` y `ix_movimiento_dest_med_fecha`, respectivamente

#### Scenario: Un año de datos sintéticos (TK-01, criterio 11)

- **GIVEN** la base de desarrollo con 175,000 Movimientos sintéticos y `ANALYZE`
- **WHEN** se ejecuta `EXPLAIN (ANALYZE, BUFFERS)` de las salidas del Hogar de Paracetamol en marzo de 2025
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` (o un *Bitmap* sobre él), nunca *Seq Scan on movimiento*
