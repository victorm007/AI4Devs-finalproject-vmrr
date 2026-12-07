## ADDED Requirements

### Requirement: Consulta del reporte mensual

`GET /api/v1/reportes/mensual` DEBE (MUST) devolver el reporte con la forma de `ReporteMensual`, sin paginar, a cualquier usuario con sesión. `anio` (2020 a 2100) y `mes` (1 a 12) son obligatorios, y `entidad_id`, opcional. Una Entidad que no existe DEBE (MUST) dar `404 NO_ENCONTRADO`.

#### Scenario: Con y sin sesión (HU-04; TK-08, criterio 1)
- **WHEN** se consulta el reporte sin sesión
- **THEN** se recibe `401 NO_AUTENTICADO`
- **AND** con sesión, `consulta.demo` y `operador.demo` reciben `200`

#### Scenario: Parámetros inválidos (TK-08, criterio 12; caso 14)
- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta con `mes=13`, un año fuera de 2020 a 2100, un texto o sin un parámetro obligatorio
- **THEN** recibe un solo `400 VALIDACION` con todos esos errores y su código, uno por parámetro
- **AND** no se calcula el reporte
- **AND** el aviso de un mes que aún no comienza no va en esa lista: se da cuando los demás parámetros son válidos

#### Scenario: Un mes que aún no comienza, por API (TK-08, criterio 12; caso 17)
- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `anio=2100&mes=1`
- **THEN** recibe `400 VALIDACION` con `VALOR_FUERA_DE_RANGO` en `mes` y "El mes aún no comienza."

#### Scenario: Una suma mayor que el máximo de un Movimiento (contrato, `TotalDelMes`)
- **GIVEN** 2 entradas de 99999999.99 Omeprazol para Carmen, cada una corregida en el mismo mes
- **WHEN** se consulta el reporte de ese mes
- **THEN** responde `200`, con 199999999.98 en entradas y en bajas, y cumple el contrato

#### Scenario: Una Entidad que no existe (HU-04; TK-08, criterio 13; caso 15)
- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `anio=2026&mes=9&entidad_id=999`
- **THEN** recibe `404 NO_ENCONTRADO` con "No existe la entidad 999."

#### Scenario: Solo lectura y sin caché (TK-08, criterio 14)
- **WHEN** se usa cualquier método distinto de `GET` y `HEAD`
- **THEN** responde `405`
- **AND** todas las respuestas llevan `no-store`

#### Scenario: El reporte coincide con las Existencias (TK-08, criterio 17; escenario 12)
- **GIVEN** el mock, una sesión de `consulta.demo` y la base usada como `app_user`
- **WHEN** se registran una entrada, una baja y una transferencia corregida, y se pide el reporte del mes real
- **THEN** sus renglones con saldo son los mismos, y en el mismo orden, que dan la API de existencias y la pantalla
- **AND** `v_conciliacion_existencia` queda vacía
