## ADDED Requirements

### Requirement: Excepciones de dominio con código estable

Cada error de negocio del inventario DEBE (MUST) lanzarse como una subclase de `apps.inventario.exceptions.ErrorInventario`, con un `code` igual al de la sección 4.4 y un mensaje en español listo para el usuario. `DatoInvalido` DEBE (MUST) indicar en `campo` qué campo del formulario se marca (punto de integración 10).

#### Scenario: Cada excepción lleva el código del contrato (TK-02, descripción técnica 1)

- **GIVEN** las excepciones de `apps/inventario/exceptions.py`
- **WHEN** se lee el `code` de cada una
- **THEN** `DatoInvalido` y `CantidadInvalida` dan `VALIDACION`, `ExistenciaInsuficiente` da `EXISTENCIA_INSUFICIENTE`, `MismaEntidad` da `MISMA_ENTIDAD`, `EntidadInactiva` da `ENTIDAD_INACTIVA`, `MedicamentoInactivo` da `MEDICAMENTO_INACTIVO`, `MotivoReservado` da `MOTIVO_RESERVADO`, `MovimientoYaCorregido` da `MOVIMIENTO_YA_CORREGIDO` y `MovimientoEsCorreccion` da `MOVIMIENTO_ES_CORRECCION`
- **AND** todas heredan de `ErrorInventario`, y `CantidadInvalida` hereda de `DatoInvalido` con `campo = "cantidad"`

### Requirement: Registro de Entradas

`services.registrar_entrada(*, usuario, destino, medicamento, cantidad, origen_entrada, entregado_por, nota="")` DEBE (MUST) sumar la cantidad al destino y crear un Movimiento `ENTRADA` con el usuario, la fecha y hora, el origen y quién entregó, sin espacios sobrantes. Un origen o quién entregó inválidos, un destino inactivo o un Medicamento dado de baja DEBEN (MUST) rechazarse sin escribir nada.

#### Scenario: Entrada entregada por un familiar (HU-01; TK-02, criterio 1)

- **GIVEN** que inicié sesión como "operador.demo"
- **AND** que Carmen Torres Vega tiene 33 dosis de Eutirox 100 mcg
- **WHEN** registro una entrada de 30 dosis de Eutirox para Carmen, origen "FAMILIAR", entregado por "Rosa Torres"
- **THEN** el saldo de Eutirox de Carmen es 63
- **AND** el movimiento guarda mi usuario, la fecha y hora, el origen "FAMILIAR" y "Rosa Torres" como quien entregó

#### Scenario: Entrada sin quien entregó (TK-02, descripción técnica 1)

- **GIVEN** el mock cargado
- **WHEN** registro una entrada de Eutirox para Carmen con `entregado_por` igual a "   "
- **THEN** se lanza `DatoInvalido` con `campo = "entregado_por"`
- **AND** el saldo de Eutirox de Carmen sigue en 33

#### Scenario: Entrada con un origen no permitido (TK-02, descripción técnica 1)

- **GIVEN** el mock cargado
- **WHEN** registro una entrada de Eutirox para Carmen con origen "DONACION"
- **THEN** se lanza `DatoInvalido` con `campo = "origen_entrada"`

#### Scenario: Entrada para un residente egresado (HU-01, reglas de negocio)

- **GIVEN** que Carmen está egresada
- **WHEN** registro una entrada de Eutirox para Carmen
- **THEN** se lanza `EntidadInactiva` y no se crea el movimiento

#### Scenario: Entrada de un medicamento dado de baja (HU-01, reglas de negocio)

- **GIVEN** que Ventolin, sin Existencias, está dado de baja del catálogo
- **WHEN** registro una entrada de Ventolin para Carmen
- **THEN** se lanza `MedicamentoInactivo` y no se crea el movimiento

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
- **AND** no se crea el movimiento y el saldo sigue en 1

#### Scenario: El mensaje de existencia insuficiente en plural (TK-02, descripción técnica 1)

- **GIVEN** que el Hogar tiene 59 dosis de Omeprazol
- **WHEN** intento dar de baja 100 dosis por merma
- **THEN** se lanza `ExistenciaInsuficiente` con el mensaje "Existencia insuficiente: hay 59 dosis disponibles"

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

### Requirement: Cantidades en dosis con 2 decimales

Toda cantidad DEBE (MUST) convertirse a `Decimal`, nunca a `float`. DEBE (MUST) ser mayor que 0, tener máximo 2 decimales y caber en `numeric(10,2)`. Si no, se lanza `CantidadInvalida` antes de tocar la base.

#### Scenario: Media tableta (TK-02, criterio 8)

- **GIVEN** que el Hogar tiene 59 dosis de Omeprazol
- **WHEN** doy de baja "0.5" dosis por consumo
- **THEN** el saldo del Hogar es 58.5

#### Scenario: Cantidades no válidas (TK-02, criterio 8)

- **WHEN** intento dar de baja Omeprazol del Hogar con una cantidad de "0", "-1", "0.555", "abc" o "100000000"
- **THEN** se lanza `CantidadInvalida` en cada caso

### Requirement: Corrección con el Movimiento inverso exacto

`services.corregir(*, usuario, movimiento, nota="")` DEBE (MUST) crear el inverso del original, con `corrige_a`, el mismo Medicamento y la misma cantidad: una `ENTRADA` a X se corrige con una `BAJA` `CORRECCION` desde X, una `BAJA` desde X con una `ENTRADA` a X, y una `TRANSFERENCIA` X → Y con otra Y → X. Queda exenta de destino y Medicamento activos. Un Movimiento ya corregido, una corrección o un saldo que ya no alcanza DEBEN (MUST) rechazarse.

#### Scenario: Corrección de una captura errónea (HU-01; TK-02, criterio 7)

- **GIVEN** que se registra por error una entrada de 600 dosis de Metformina para María, que tenía 62
- **WHEN** elijo "Corregir" sobre ese movimiento
- **THEN** se crea una baja de 600 dosis con motivo CORRECCION que referencia la entrada original
- **AND** el saldo de Metformina de María vuelve a 62

#### Scenario: No se corrige dos veces (TK-02, criterio 7)

- **GIVEN** la entrada de 600 dosis de Metformina del 1 de octubre, que el mock ya corrigió
- **WHEN** intento corregirla de nuevo
- **THEN** se lanza `MovimientoYaCorregido`

#### Scenario: Una corrección no se corrige (TK-02, criterio 7)

- **GIVEN** la baja `CORRECCION` del mock que corrige esa entrada
- **WHEN** intento corregirla
- **THEN** se lanza `MovimientoEsCorreccion`

#### Scenario: La corrección es el inverso exacto (revisión de TK-01, hallazgo 9)

- **GIVEN** una entrada, una baja y una transferencia nuevas
- **WHEN** corrijo cada una
- **THEN** cada corrección tiene el mismo Medicamento y la misma cantidad que su original, `corrige_a` apunta a él, y sus entidades son las de la tabla del requisito
- **AND** la corrección de la baja no tiene origen de entrada ni quién entregó

#### Scenario: Corregir una transferencia la invierte (TK-02, descripción técnica 4)

- **GIVEN** que transferí 10 dosis de Paracetamol del Hogar a Carmen
- **WHEN** corrijo esa transferencia
- **THEN** el Hogar vuelve a 80 y Carmen a 14

#### Scenario: Corregir una baja devuelve las dosis (TK-02, descripción técnica 4)

- **GIVEN** que di de baja 2 dosis de Omeprazol del Hogar por merma
- **WHEN** corrijo esa baja
- **THEN** se crea una entrada de 2 dosis al Hogar y el saldo vuelve a 59

#### Scenario: No se corrige una entrada ya consumida (TK-02, descripción técnica 4)

- **GIVEN** que María recibió 10 dosis de Atorvastatina y después se dieron de baja 11 por consumo
- **WHEN** intento corregir esa entrada
- **THEN** se lanza `ExistenciaInsuficiente` y el saldo sigue en 0

#### Scenario: Las correcciones quedan exentas de destino y medicamento activos (HU-01, reglas de negocio)

- **GIVEN** que di de baja las 3 dosis de Exelon de Carmen, que después Exelon se dio de baja del catálogo y que Carmen egresó
- **WHEN** corrijo esa baja
- **THEN** se crea la entrada de 3 dosis de Exelon a Carmen y su saldo vuelve a 3

### Requirement: Saldos sin carreras ni deadlocks

Las 4 operaciones DEBEN (MUST) bloquear las filas de `existencia` con `SELECT ... FOR UPDATE` en orden de `entidad_id`, dentro de la transacción, y nunca bloquear `movimiento` (ADR-0014). Si 2 usuarios corrigen a la vez el mismo Movimiento, el que llega segundo DEBE (MUST) recibir `MovimientoYaCorregido`, y su cambio de saldo se revierte. Los tests con hilos corren como `app_user`.

#### Scenario: Dos bajas simultáneas de la última dosis (HU-01; TK-02, criterio 9)

- **GIVEN** que María tiene 1 dosis de Atorvastatina
- **WHEN** 2 hilos con conexiones separadas dan de baja 1 dosis a la vez
- **THEN** una baja se aplica y la otra lanza `ExistenciaInsuficiente`
- **AND** el saldo final es 0

#### Scenario: Transferencias cruzadas sin deadlock (TK-02, criterio 10)

- **GIVEN** que el Hogar tiene 80 dosis de Paracetamol y Carmen tiene 14
- **WHEN** 20 transferencias simultáneas de 1 dosis van del Hogar a Carmen y de Carmen al Hogar, 10 en cada sentido
- **THEN** todas terminan dentro del tiempo límite
- **AND** el Hogar sigue con 80 y Carmen con 14

#### Scenario: Dos correcciones simultáneas del mismo movimiento (TK-02, descripción técnica 4)

- **GIVEN** una entrada de 10 dosis de Eutirox para Carmen
- **WHEN** 2 hilos la corrigen a la vez
- **THEN** una corrección se aplica y la otra lanza `MovimientoYaCorregido`
- **AND** el saldo de Eutirox de Carmen es 33 y la entrada tiene una sola corrección

#### Scenario: Bloquear fuera de una transacción falla (TK-02, riesgos)

- **GIVEN** una conexión sin transacción abierta
- **WHEN** se llama a `_bloquear_saldos` directamente
- **THEN** se lanza `TransactionManagementError`

### Requirement: Movimiento y saldo en la misma transacción

Si cualquier paso de una operación falla después de cambiar un saldo, la transacción completa DEBE (MUST) revertirse: ni el saldo cambia ni queda el Movimiento.

#### Scenario: Si falla el insert, el saldo no cambia (TK-02, criterio 11)

- **GIVEN** que el Hogar tiene 59 dosis de Omeprazol y la inserción del movimiento falla después de descontar el saldo
- **WHEN** doy de baja 1 dosis de Omeprazol por merma
- **THEN** se propaga el error
- **AND** el saldo del Hogar sigue en 59

### Requirement: Existencias conciliadas tras cada operación

Después de cualquier operación del servicio, `v_conciliacion_existencia` DEBE (MUST) estar vacía: cada saldo es la suma de sus Movimientos (ADR-0013).

#### Scenario: La conciliación queda vacía al terminar cada test (TK-02, criterio 12)

- **GIVEN** cualquier test de `test_services.py` o `test_concurrencia.py`
- **WHEN** termina
- **THEN** `SELECT count(*) FROM v_conciliacion_existencia` da 0

### Requirement: Registro de eventos sin datos personales

Cada Movimiento registrado DEBE (MUST) emitir `logger.info("movimiento_registrado")` en el logger `apps.inventario.services`, con `movimiento_id`, `tipo` y `usuario_id`, y sin nombres de Residentes (LFPDPPP).

#### Scenario: El evento lleva solo identificadores (TK-02, descripción técnica 6)

- **GIVEN** el mock cargado
- **WHEN** registro una entrada de Eutirox para Carmen
- **THEN** se emite un registro "movimiento_registrado" con el `movimiento_id`, el `tipo` "ENTRADA" y el `usuario_id` de operador.demo
- **AND** el registro no contiene "Carmen" ni "Torres"

### Requirement: Única vía de escritura de Existencias y Movimientos

Ningún módulo de `app/apps/` fuera de `apps/inventario/services.py`, de los tests y de las migraciones DEBE (MUST) crear ni actualizar `Movimiento` o `Existencia`, ni usar `select_for_update` sobre `Movimiento` (ADR-0011, punto de integración 2).

#### Scenario: Solo services.py escribe (TK-02, definición de hecho)

- **GIVEN** el código de `app/apps/` sin tests ni migraciones
- **WHEN** se ejecuta el comando 4 de la sección 5 de la guía (`git grep` de `create`, `bulk_create`, `update`, `get_or_create`, `update_or_create` y `select_for_update` sobre `Movimiento` y `Existencia`)
- **THEN** solo aparecen líneas de `app/apps/inventario/services.py`
