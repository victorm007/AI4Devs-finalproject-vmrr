## MODIFIED Requirements

### Requirement: Registro de eventos sin datos personales

Cada Movimiento registrado DEBE (MUST) emitir `logger.info("movimiento_registrado")` en el logger `apps.inventario.services`, con `movimiento_id`, `tipo` y `usuario_id` y sin nombres de Residentes (LFPDPPP), solo cuando la transacción se confirma (`transaction.on_commit`). La configuración del proyecto DEBE (MUST) escribir los `INFO` de `apps` en la salida de los contenedores con esos identificadores visibles, una sola vez, por el manejador del logger `apps`, que DEBE (MUST) seguir propagando.

#### Scenario: El evento lleva solo identificadores (TK-02, descripción técnica 6)

- **GIVEN** el mock cargado
- **WHEN** registro una entrada de Eutirox para Carmen y la transacción se confirma
- **THEN** se emite un registro "movimiento_registrado" con el `movimiento_id`, el `tipo` "ENTRADA" y el `usuario_id` de operador.demo
- **AND** el registro no contiene "Carmen" ni "Torres"

#### Scenario: Un Movimiento revertido no deja evento (revisión de TK-02, m2)

- **GIVEN** el mock cargado
- **WHEN** registro una entrada dentro de una transacción que después se revierte
- **THEN** no se emite ningún "movimiento_registrado"

#### Scenario: La configuración deja pasar los eventos (revisión de TK-02, m2)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** se carga
- **THEN** el logger `apps.inventario.services` tiene habilitado el nivel `INFO`, y sus registros llegan a un manejador que escribe en la salida estándar

#### Scenario: La salida muestra los identificadores del evento (revisión de fc747a9, menor 3)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** el logger `apps.inventario.services` emite "movimiento_registrado" con `movimiento_id` 7, `tipo` "ENTRADA" y `usuario_id` 2
- **THEN** la salida estándar muestra el mensaje con `movimiento_id=7`, `tipo=ENTRADA` y `usuario_id=2`

#### Scenario: Los loggers de apps propagan a la raíz (revisión de fc747a9, riesgo de propagate)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** se carga y `apps.inventario.services` emite un `INFO` y un `WARNING`
- **THEN** el logger `apps` propaga a la raíz y tiene él mismo el manejador de la salida estándar, y ningún manejador de la raíz escribe los registros de `apps` (revisión acotada de `9dbf793`, m4)
- **AND** cada mensaje aparece una sola vez entre la salida estándar y la de errores
- **AND** en los tests, `caplog` captura el "movimiento_registrado" sin manejadores propios

#### Scenario: Una excepción registrada en apps sale sin su mensaje (revisión acotada de 9dbf793, m1)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** `apps.api` registra un `ERROR` con `exc_info` de una excepción cuyo mensaje dice `DATO_DE_LA_FILA`, con `extra` `{"movimiento_id": 7}`
- **THEN** la salida estándar muestra una sola vez el mensaje con `movimiento_id=7`, el tipo de la excepción seguido de `(mensaje omitido)` y su pila
- **AND** ninguna salida contiene `DATO_DE_LA_FILA`
