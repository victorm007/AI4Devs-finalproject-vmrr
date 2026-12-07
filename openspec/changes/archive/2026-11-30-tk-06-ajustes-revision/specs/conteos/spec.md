# Spec Delta

## MODIFIED Requirements

### Requirement: Renglones del conteo a ciegas

Los renglones de un conteo DEBEN (MUST) ser los capturados (contadas, registradas y diferencia) y, solo si sigue `EN_PROCESO` según la base (no según la instancia que se consulta), los pendientes: los medicamentos con fila de saldo de la Entidad, incluidos los agotados, sin renglón. Un pendiente NO DEBE (MUST NOT) traer lo registrado. Van ordenados por nombre sin acentos, en 2 consultas sin N+1.

#### Scenario: Al iniciar, los pendientes no muestran lo registrado (HU-03; TK-06, criterio 1)

- **GIVEN** un conteo nuevo de Carmen
- **WHEN** consulto sus renglones
- **THEN** son Eutirox, Exelon y Paracetamol, pendientes y sin contadas, registradas ni diferencia

#### Scenario: Continuar un conteo en proceso y ver diferencias (HU-03; TK-06, criterio 6)

- **GIVEN** que el conteo 2 del Hogar (1 al 15 de octubre de 2026) está `EN_PROCESO`
- **WHEN** consulto sus renglones
- **THEN** son, en orden, Aspirina Protect 58/58/0, Losartán pendiente, Omeprazol 58/59/−1, Paracetamol 80/80/0 y Tempra pendiente (agotado)
- **AND** los pendientes no traen lo registrado

#### Scenario: Los pendientes de un residente egresado (HU-03; TK-06, criterio 5)

- **GIVEN** que José Luis egresó
- **WHEN** inicio un conteo suyo y consulto sus renglones
- **THEN** son Cozaar, Donepezilo y Losartán, pendientes

#### Scenario: Consultar un conteo cerrado (HU-03; TK-06, criterio 13)

- **WHEN** consulto los renglones del conteo 1 de María (septiembre de 2026)
- **THEN** son Atorvastatina con 0 contadas contra 1 registrada (−1) y Metformina con diferencia 0

#### Scenario: Un conteo cerrado no muestra pendientes (TK-06, criterio 13)

- **GIVEN** el conteo 2 cerrado con Losartán y Tempra sin capturar
- **WHEN** consulto sus renglones
- **THEN** son solo Aspirina Protect, Omeprazol y Paracetamol

#### Scenario: Una instancia leída antes del cierre no muestra pendientes (revisión de TK-06, menor 3)

- **GIVEN** una pantalla que leyó el conteo 2 `EN_PROCESO`, y otro usuario que lo cerró después con Losartán y Tempra sin capturar
- **WHEN** consulto los renglones con lo que leyó la pantalla
- **THEN** son solo Aspirina Protect, Omeprazol y Paracetamol, sin pendientes

#### Scenario: Los renglones sin N+1 (TK-06, pruebas)

- **GIVEN** el conteo 2 del Hogar
- **WHEN** consulto sus renglones y la presentación de cada medicamento
- **THEN** se hacen 2 consultas

#### Scenario: Los renglones capturados usan uq_detalle_conteo (TK-06, pruebas; consulta 2a)

- **GIVEN** los recorridos secuenciales desalentados
- **WHEN** se explica la consulta de los renglones capturados del conteo 2 tal como la hace el selector
- **THEN** el plan usa `uq_detalle_conteo`
