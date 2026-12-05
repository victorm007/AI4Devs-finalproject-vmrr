## MODIFIED Requirements

### Requirement: Transferencias entre entidades

`services.transferir(*, usuario, origen, destino, medicamento, cantidad, nota="")` DEBE (MUST) descontar del origen y sumar al destino en un solo Movimiento `TRANSFERENCIA`. Si el destino no tenía fila en `existencia`, DEBE (MUST) crearla con el saldo transferido. DEBE (MUST) rechazar:
- un origen igual al destino (`MismaEntidad`, "El origen y el destino deben ser distintos.");
- un destino inactivo (`EntidadInactiva`).

Un origen egresado o fallecido sí DEBE (MUST) poder ceder sus sobrantes.

#### Scenario: Transferencia del Hogar a un residente (HU-01; TK-02, criterio 2)

- **GIVEN** que el Hogar tiene 80 dosis de Paracetamol 500 mg y Carmen tiene 14
- **WHEN** transfiero 10 dosis de Paracetamol del Hogar a Carmen
- **THEN** el saldo del Hogar es 70 y el de Carmen es 24
- **AND** se registra un solo movimiento de tipo TRANSFERENCIA

#### Scenario: Transferencia a una entidad sin fila de saldo (TK-02, criterio 3)

- **GIVEN** que María no tiene fila de `existencia` de Omeprazol
- **WHEN** transfiero 5 dosis de Omeprazol del Hogar a María
- **THEN** María tiene una fila de `existencia` de Omeprazol con saldo 5

#### Scenario: Transferencia a la misma entidad (HU-01; TK-02, criterio 6)

- **WHEN** intento transferir del Hogar al Hogar
- **THEN** se lanza `MismaEntidad` con el mensaje "El origen y el destino deben ser distintos"
- **AND** el mensaje completo termina en punto, como los demás mensajes del sistema (revisión de TK-02, *nit* 1)

#### Scenario: Transferencia a un residente egresado (HU-01, reglas de negocio)

- **GIVEN** que Carmen está egresada
- **WHEN** transfiero 1 dosis de Paracetamol del Hogar a Carmen
- **THEN** se lanza `EntidadInactiva` y los saldos no cambian

#### Scenario: Un residente egresado cede sus sobrantes (HU-01, reglas de negocio)

- **GIVEN** que Carmen está egresada y tiene 14 dosis de Paracetamol
- **WHEN** transfiero 14 dosis de Paracetamol de Carmen al Hogar
- **THEN** el saldo de Carmen es 0 y el del Hogar es 94

### Requirement: Bajas con motivo del catálogo

`services.dar_de_baja(*, usuario, origen, medicamento, cantidad, motivo, nota="")` DEBE (MUST) descontar la cantidad del origen y crear un Movimiento `BAJA` con su motivo. Una cantidad mayor que la Existencia, el motivo `CORRECCION`, un motivo inactivo o la falta de motivo DEBEN (MUST) rechazarse sin crear nada. Un residente egresado sí puede dar de baja sus sobrantes.

#### Scenario: Baja mayor que la existencia (HU-01; TK-02, criterio 4)

- **GIVEN** que María Guadalupe Hernández López tiene 1 dosis de Atorvastatina 20 mg
- **WHEN** intento dar de baja 5 dosis por consumo
- **THEN** se lanza `ExistenciaInsuficiente` con `disponible = 1` y el mensaje "Existencia insuficiente: hay 1 dosis disponible"
- **AND** el mensaje completo termina en punto, como los demás mensajes del sistema (revisión de TK-02, *nit* 1)
- **AND** no se crea el movimiento y el saldo sigue en 1

#### Scenario: El mensaje de existencia insuficiente en plural (TK-02, descripción técnica 1)

- **GIVEN** que el Hogar tiene 59 dosis de Omeprazol
- **WHEN** intento dar de baja 100 dosis por merma
- **THEN** se lanza `ExistenciaInsuficiente` con el mensaje "Existencia insuficiente: hay 59 dosis disponibles."

#### Scenario: Baja con el motivo reservado (TK-02, criterio 5)

- **WHEN** intento dar de baja 1 dosis de Omeprazol del Hogar con el motivo `CORRECCION`
- **THEN** se lanza `MotivoReservado`

#### Scenario: Baja con un motivo inactivo (TK-02, descripción técnica 1)

- **GIVEN** que el motivo `MERMA` está inactivo
- **WHEN** intento dar de baja 1 dosis de Omeprazol del Hogar con ese motivo
- **THEN** se lanza `DatoInvalido` con `campo = "motivo_baja"`

#### Scenario: Baja sin motivo (HU-01)

- **WHEN** intento registrar una baja con `motivo=None`
- **THEN** se lanza `DatoInvalido` con `campo = "motivo_baja"` y no se guarda nada

#### Scenario: Un residente egresado da de baja sus sobrantes (HU-01, reglas de negocio)

- **GIVEN** que Carmen está egresada y tiene 3 dosis de Exelon
- **WHEN** doy de baja las 3 dosis por egreso
- **THEN** el saldo de Exelon de Carmen es 0

### Requirement: Saldos sin carreras ni deadlocks

Las 4 operaciones DEBEN (MUST) bloquear las filas de `existencia` con `SELECT ... FOR UPDATE` en orden de `entidad_id`, dentro de la transacción, y nunca bloquear `movimiento` (ADR-0014). La corrección DEBE (MUST) comprobar otra vez, ya con el saldo bloqueado, que el Movimiento no tenga corrección: si 2 usuarios corrigen a la vez, el segundo recibe `MovimientoYaCorregido` aunque el saldo ya no alcance, y su cambio de saldo se revierte. El bloqueo DEBE (MUST) ocurrir al leer el saldo, antes de calcular el nuevo, y las filas nuevas se insertan también en orden de `entidad_id`. Los tests con hilos corren como `app_user`.

#### Scenario: Dos bajas simultáneas de la última dosis (HU-01; TK-02, criterio 9)

- **GIVEN** que María tiene 1 dosis de Atorvastatina
- **WHEN** 2 hilos con conexiones separadas dan de baja 1 dosis a la vez
- **THEN** una baja se aplica y la otra lanza `ExistenciaInsuficiente`
- **AND** el saldo final es 0

#### Scenario: Transferencias cruzadas sin deadlock (TK-02, criterio 10)

- **GIVEN** que el Hogar tiene 80 dosis de Paracetamol y Carmen tiene 14
- **WHEN** 20 transferencias simultáneas de 1 dosis, que arrancan juntas, van del Hogar a Carmen y de Carmen al Hogar, 10 en cada sentido
- **THEN** todas terminan dentro del tiempo límite
- **AND** el Hogar sigue con 80 y Carmen con 14

#### Scenario: Dos correcciones simultáneas del mismo movimiento (TK-02, descripción técnica 4)

- **GIVEN** una entrada de 10 dosis de Eutirox para Carmen
- **WHEN** 2 hilos la corrigen a la vez
- **THEN** una corrección se aplica y la otra lanza `MovimientoYaCorregido`
- **AND** el saldo de Eutirox de Carmen es 33 y la entrada tiene una sola corrección

#### Scenario: Dos correcciones simultáneas cuando el saldo no alcanza para las 2 (revisión de TK-02, M2)

- **GIVEN** una entrada de 10 dosis de Ventolin para Carmen, que no tenía Ventolin
- **WHEN** 2 hilos la corrigen a la vez
- **THEN** una corrección se aplica y la otra lanza `MovimientoYaCorregido`, no `ExistenciaInsuficiente`
- **AND** el saldo de Ventolin de Carmen es 0 y la entrada tiene una sola corrección

#### Scenario: La segunda comprobación ve la corrección confirmada (revisión de TK-02, M2)

- **GIVEN** la entrada de 600 dosis de Metformina del mock, ya corregida, y María con 62
- **AND** que la comprobación previa al bloqueo no ve esa corrección
- **WHEN** intento corregirla
- **THEN** se lanza `MovimientoYaCorregido`, no `ExistenciaInsuficiente`, y el saldo sigue en 62

#### Scenario: La restricción única frena una corrección que pasó las 2 comprobaciones (revisión de TK-02, m1)

- **GIVEN** la entrada de 600 dosis de Metformina del mock, ya corregida
- **AND** que ninguna de las 2 comprobaciones ve esa corrección, y María tiene saldo suficiente
- **WHEN** intento corregirla
- **THEN** el `IntegrityError` de `uq_movimiento_corrige` se traduce a `MovimientoYaCorregido`
- **AND** el saldo de María no cambia y la entrada sigue con una sola corrección

#### Scenario: Dos entradas simultáneas al mismo saldo (revisión de TK-02, m1)

- **GIVEN** que Carmen tiene 33 dosis de Eutirox
- **WHEN** 2 hilos registran a la vez una entrada de 1 dosis de Eutirox para Carmen
- **THEN** el saldo final es 35 y la conciliación queda vacía

#### Scenario: Una corrección y una baja simultáneas sobre el mismo saldo (revisión de TK-02, m1)

- **GIVEN** una entrada de 10 dosis de Eutirox para Carmen, que queda con 43
- **WHEN** un hilo corrige esa entrada y otro da de baja 1 dosis de Eutirox de Carmen, a la vez
- **THEN** el saldo final es 32 y la conciliación queda vacía

#### Scenario: Dos transferencias simultáneas hacia una fila de saldo que no existía (revisión de TK-02, m1)

- **GIVEN** que María no tiene fila de `existencia` de Omeprazol
- **WHEN** 2 hilos transfieren a la vez 1 dosis de Omeprazol del Hogar a María
- **THEN** las 2 se aplican: María tiene 2 y el Hogar 57, en una sola fila de saldo

#### Scenario: Bloquear fuera de una transacción falla (TK-02, riesgos)

- **GIVEN** una conexión sin transacción abierta
- **WHEN** se llama a `_bloquear_saldos` directamente
- **THEN** se lanza `TransactionManagementError`

#### Scenario: Cada operación espera el bloqueo al leer el saldo (revisión de fc747a9, menor 1)

- **GIVEN** otra conexión que tiene bloqueada con `FOR UPDATE` la fila de saldo que va a tocar una entrada, una transferencia, una baja o una corrección
- **WHEN** la operación corre en otro hilo como `app_user`
- **THEN** su sesión queda esperando un bloqueo (`pg_stat_activity.wait_event_type = 'Lock'`) en una sentencia `SELECT ... FOR UPDATE`, no en el `UPDATE` del saldo
- **AND** al liberar el bloqueo (la otra conexión revierte), la operación termina con su cambio aplicado y la conciliación vacía

#### Scenario: El bloqueo y la inserción van en orden de entidad_id (revisión de fc747a9, menor 2)

- **GIVEN** una transferencia de Carmen (103) al Hogar (1) y un llamado a `_bloquear_saldos` con Carmen y el Hogar, en ese orden, para un Medicamento sin filas de saldo
- **WHEN** se capturan sus sentencias SQL
- **THEN** la sentencia `SELECT` que bloquea lleva `FOR UPDATE` y `ORDER BY` por `entidad_id`
- **AND** el `INSERT ... ON CONFLICT DO NOTHING` crea primero la fila del Hogar y después la de Carmen

### Requirement: Registro de eventos sin datos personales

Cada Movimiento registrado DEBE (MUST) emitir `logger.info("movimiento_registrado")` en el logger `apps.inventario.services`, con `movimiento_id`, `tipo` y `usuario_id` y sin nombres de Residentes (LFPDPPP), solo cuando la transacción se confirma (`transaction.on_commit`). La configuración del proyecto DEBE (MUST) escribir los `INFO` de `apps` en la salida de los contenedores con esos identificadores visibles, y los loggers de `apps` DEBEN (MUST) propagar a la raíz.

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
- **THEN** el logger `apps.inventario.services` tiene habilitado el nivel `INFO` y un manejador que escribe en la salida estándar

#### Scenario: La salida muestra los identificadores del evento (revisión de fc747a9, menor 3)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** el logger `apps.inventario.services` emite "movimiento_registrado" con `movimiento_id` 7, `tipo` "ENTRADA" y `usuario_id` 2
- **THEN** la salida estándar muestra el mensaje con `movimiento_id=7`, `tipo=ENTRADA` y `usuario_id=2`

#### Scenario: Los loggers de apps propagan a la raíz (revisión de fc747a9, riesgo de propagate)

- **GIVEN** la configuración del proyecto
- **WHEN** se carga
- **THEN** el logger `apps` propaga a la raíz, que tiene el manejador de la salida estándar
- **AND** en los tests, `caplog` captura el "movimiento_registrado" sin manejadores propios

### Requirement: Validación contra el estado actual de la base

Las operaciones DEBEN (MUST) validar el destino, el Medicamento y el motivo de baja con su estado en la base dentro de la transacción, no con el de las instancias que reciben, para que una pantalla abierta antes de un egreso, de una baja del catálogo o de la desactivación de un motivo reciba la excepción de dominio y no un error de la base.

#### Scenario: Destino que egresó después de cargar la pantalla (revisión de TK-02, m3)

- **GIVEN** la Entidad de Carmen leída mientras estaba activa
- **AND** que después Carmen egresa
- **WHEN** registro con esa instancia una entrada de Eutirox para Carmen
- **THEN** se lanza `EntidadInactiva` y no se crea el movimiento

#### Scenario: Medicamento dado de baja después de cargar la pantalla (revisión de TK-02, m3)

- **GIVEN** el Medicamento Ventolin leído mientras estaba activo
- **AND** que después Ventolin se da de baja del catálogo
- **WHEN** registro con esa instancia una entrada de Ventolin para Carmen
- **THEN** se lanza `MedicamentoInactivo` y no se crea el movimiento

#### Scenario: Motivo desactivado después de cargar la pantalla (revisión de TK-02, m3)

- **GIVEN** el motivo `MERMA` leído mientras estaba activo
- **AND** que después se desactiva
- **WHEN** doy de baja con esa instancia 1 dosis de Omeprazol del Hogar
- **THEN** se lanza `DatoInvalido` con `campo = "motivo_baja"` y no se crea el movimiento

#### Scenario: Transferencia a un destino que egresó después de cargar la pantalla (revisión de fc747a9, menor 4)

- **GIVEN** la Entidad de Carmen leída mientras estaba activa
- **AND** que después Carmen egresa
- **WHEN** transfiero con esa instancia 1 dosis de Paracetamol del Hogar a Carmen
- **THEN** se lanza `EntidadInactiva` y los saldos no cambian

#### Scenario: Transferencia de un medicamento dado de baja después de cargar la pantalla (revisión de fc747a9, menor 4)

- **GIVEN** el Medicamento Exelon leído mientras estaba activo, y Carmen con sus 3 dosis
- **AND** que después Carmen da de baja sus 3 dosis y Exelon se da de baja del catálogo
- **WHEN** transfiero con esa instancia 1 dosis de Exelon del Hogar a Carmen
- **THEN** se lanza `MedicamentoInactivo` y no se crea el movimiento

### Requirement: Notas sin espacios sobrantes

La nota de cualquier Movimiento DEBE (MUST) guardarse sin espacios al principio ni al final, y una nota vacía o solo con espacios DEBE (MUST) guardarse como `NULL`.

#### Scenario: Nota con espacios en una entrada y en una baja (revisión de TK-02, m4 y nit 6)

- **WHEN** registro una entrada con la nota "  Caja nueva  " y una baja con la nota "   "
- **THEN** la entrada guarda "Caja nueva" y la baja guarda `NULL`

#### Scenario: Nota con espacios en una transferencia y en una corrección (revisión de fc747a9, menor 4)

- **WHEN** registro una transferencia con la nota "  Préstamo  " y corrijo un movimiento con la nota "  Captura errónea  "
- **THEN** la transferencia guarda "Préstamo" y la corrección guarda "Captura errónea"

#### Scenario: Una corrección con nota en blanco lleva la nota por defecto (revisión de fc747a9, menor 4)

- **WHEN** corrijo un movimiento con la nota "   "
- **THEN** la corrección guarda "Corrige el movimiento N", con N el id del original

### Requirement: Fecha y hora de cada Movimiento y de cada saldo

Cada Movimiento DEBE (MUST) guardar la fecha y hora que asigna PostgreSQL al insertarlo (`STATEMENT_TIMESTAMP()`, no la hora de inicio de la transacción), y cada saldo que cambia DEBE (MUST) actualizar `actualizado_en` en la misma operación (punto de integración 2).

#### Scenario: El movimiento y el saldo llevan la hora de la operación (revisión de TK-02, m4)

- **GIVEN** la hora en que empieza la transacción del test
- **WHEN** transfiero 10 dosis de Paracetamol del Hogar a Carmen
- **THEN** la `fecha_hora` del movimiento es posterior a esa hora
- **AND** el `actualizado_en` de los 2 saldos cambió y es posterior a esa hora
