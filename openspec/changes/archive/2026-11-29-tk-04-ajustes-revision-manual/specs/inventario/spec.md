# Spec Delta

## ADDED Requirements

### Requirement: Nota de los Movimientos de hasta 1000 caracteres

La "Nota" de los formularios de Entrada, Transferencia, Baja y Corrección DEBE (MUST) ser opcional y de hasta 1000 caracteres, el `maxLength` del esquema `Nota` de `docs/api/openapi.yaml`. El navegador NO DEBE (MUST NOT) dejar escribir más, y una nota más larga que llegue al servidor DEBE (MUST) marcar el campo "Nota" sin registrar el Movimiento.

#### Scenario: Una nota de 1000 caracteres se acepta (ajustes de la revisión manual de TK-04)

- **WHEN** registro una Baja de 1 Paracetamol del Hogar con una nota de 1000 caracteres
- **THEN** el Movimiento se registra con esa nota completa

#### Scenario: Una nota de 1001 caracteres se rechaza (ajustes de la revisión manual de TK-04)

- **WHEN** se envía directamente una Baja de 1 Paracetamol del Hogar con una nota de 1001 caracteres
- **THEN** la respuesta es `200` con el campo "Nota" marcado
- **AND** no se crea ningún Movimiento

#### Scenario: El campo no deja escribir más de 1000 caracteres (ajustes de la revisión manual de TK-04)

- **WHEN** se abre cualquiera de los 4 formularios
- **THEN** el campo "Nota" lleva `maxlength="1000"`

### Requirement: Cancelar vuelve a la pantalla de origen

"Cancelar" en los formularios de Movimientos y en la Corrección DEBE (MUST) llevar a la URL del parámetro `volver` si es una ruta del mismo sitio, con sus filtros y su página. Sin `volver`, o con una URL de otro sitio, DEBE (MUST) llevar a Existencias (formularios) o al historial de la Entidad del Movimiento (Corrección). Las acciones de cada renglón de Existencias y "Corregir" del historial DEBEN (MUST) agregar `volver` con la URL actual.

#### Scenario: Cancelar conserva la búsqueda de Existencias (ajustes de la revisión manual de TK-04)

- **GIVEN** que inicié sesión como "operador.demo" y busqué "eutirox"
- **WHEN** pulso "Baja" en el renglón de Carmen Torres Vega y después "Cancelar"
- **THEN** vuelvo a Existencias con "eutirox" en "Buscar" y sus renglones, en el celular y en la computadora

#### Scenario: Las acciones del renglón llevan volver (ajustes de la revisión manual de TK-04)

- **WHEN** "operador.demo" ve las Existencias de `/existencias/?q=eutirox`
- **THEN** los enlaces "Entrada", "Transferir" y "Baja" de cada renglón llevan `volver` con `/existencias/?q=eutirox`

#### Scenario: Corregir lleva volver con el filtro del historial (ajustes de la revisión manual de TK-04)

- **GIVEN** el historial de María filtrado por Metformina
- **WHEN** pulso "Corregir" en #24 y después "Cancelar"
- **THEN** vuelvo al historial de María filtrado por Metformina

#### Scenario: Sin volver, Cancelar va al destino de siempre (ajustes de la revisión manual de TK-04)

- **WHEN** abro un formulario desde el menú, sin `volver`
- **THEN** "Cancelar" lleva a `/existencias/`
- **AND** la Corrección de #24 sin `volver` lleva "Cancelar" al historial de María

#### Scenario: Una URL de otro sitio se ignora (ajustes de la revisión manual de TK-04)

- **WHEN** abro un formulario con `volver=https://ejemplo.invalid/` o `volver=//ejemplo.invalid/`
- **THEN** "Cancelar" lleva a `/existencias/`

#### Scenario: Volver se conserva tras un error (ajustes de la revisión manual de TK-04)

- **GIVEN** el formulario de Baja abierto desde un renglón de Existencias con `volver`
- **WHEN** el servicio rechaza la Baja por existencia insuficiente
- **THEN** el formulario con el error sigue llevando "Cancelar" a la búsqueda de origen

#### Scenario: Guardar sigue yendo al historial (ajustes de la revisión manual de TK-04; punto de integración 15)

- **GIVEN** el formulario de Baja abierto con `volver`
- **WHEN** guardo una Baja válida
- **THEN** la pantalla lleva al historial de la Entidad de origen, no a `volver`
