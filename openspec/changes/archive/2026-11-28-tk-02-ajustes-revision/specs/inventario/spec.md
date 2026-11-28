## MODIFIED Requirements

### Requirement: Registro de Entradas

`services.registrar_entrada(*, usuario, destino, medicamento, cantidad, origen_entrada, entregado_por, nota="")` DEBE (MUST) sumar la cantidad al destino y crear un Movimiento `ENTRADA` con el usuario, la fecha y hora, el origen y quién entregó, sin espacios sobrantes. Un origen o quién entregó inválidos (vacío o de más de 150 caracteres), un destino inactivo o un Medicamento dado de baja DEBEN (MUST) rechazarse sin escribir nada.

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

#### Scenario: Quién entregó con más de 150 caracteres (revisión de TK-02, M1)

- **GIVEN** el mock cargado
- **WHEN** registro una entrada de Eutirox para Carmen con un `entregado_por` de 151 caracteres
- **THEN** se lanza `DatoInvalido` con `campo = "entregado_por"` y el mensaje "Quién entregó no puede pasar de 150 caracteres."
- **AND** con 150 caracteres la entrada sí se registra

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

### Requirement: Cantidades en dosis con 2 decimales

Toda cantidad DEBE (MUST) llegar como texto, entero o `Decimal`, nunca como `float` ni `bool`, y convertirse a `Decimal`. DEBE (MUST) ser un número finito mayor que 0, con máximo 2 decimales, que quepa en `numeric(10,2)` y que no deje el saldo fuera de ese rango. Si no, se lanza `CantidadInvalida` antes de escribir, con un mensaje para cada caso.

#### Scenario: Media tableta (TK-02, criterio 8)

- **GIVEN** que el Hogar tiene 59 dosis de Omeprazol
- **WHEN** doy de baja "0.5" dosis por consumo
- **THEN** el saldo del Hogar es 58.5

#### Scenario: Cantidades no válidas (TK-02, criterio 8)

- **WHEN** intento dar de baja Omeprazol del Hogar con una cantidad de "0", "-1", "0.555", "abc" o "100000000"
- **THEN** se lanza `CantidadInvalida` en cada caso

#### Scenario: Cada cantidad no válida tiene su mensaje (revisión de TK-02, m5)

- **WHEN** intento dar de baja Omeprazol del Hogar con "abc", "NaN", "Infinity", `0.5` (float) o `True`
- **THEN** el mensaje es "La cantidad debe ser un número."
- **AND** con "0", "-1" o "0.555" el mensaje es "La cantidad debe ser mayor a 0 y tener máximo 2 decimales."
- **AND** con "100000000" el mensaje es "La cantidad no puede pasar de 99999999.99 dosis."

#### Scenario: Una entrada que deja el saldo fuera de rango (revisión de TK-02, M1)

- **GIVEN** que Carmen tiene 33 dosis de Eutirox
- **WHEN** registro una entrada de "99999999.99" dosis de Eutirox para Carmen
- **THEN** se lanza `CantidadInvalida` con el mensaje "La cantidad deja el saldo por encima de 99999999.99 dosis."
- **AND** el saldo sigue en 33 y no se crea el movimiento

### Requirement: Saldos sin carreras ni deadlocks

Las 4 operaciones DEBEN (MUST) bloquear las filas de `existencia` con `SELECT ... FOR UPDATE` en orden de `entidad_id`, dentro de la transacción, y nunca bloquear `movimiento` (ADR-0014). La corrección DEBE (MUST) comprobar otra vez, ya con el saldo bloqueado, que el Movimiento no tenga corrección: si 2 usuarios corrigen a la vez, el segundo recibe `MovimientoYaCorregido` aunque el saldo ya no alcance, y su cambio de saldo se revierte. Los tests con hilos corren como `app_user`.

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

### Requirement: Registro de eventos sin datos personales

Cada Movimiento registrado DEBE (MUST) emitir `logger.info("movimiento_registrado")` en el logger `apps.inventario.services`, con `movimiento_id`, `tipo` y `usuario_id` y sin nombres de Residentes (LFPDPPP), solo cuando la transacción se confirma (`transaction.on_commit`). La configuración del proyecto DEBE (MUST) dejar pasar los `INFO` de `apps` a la salida de los contenedores.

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

## ADDED Requirements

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

### Requirement: Notas sin espacios sobrantes

La nota de cualquier Movimiento DEBE (MUST) guardarse sin espacios al principio ni al final, y una nota vacía o solo con espacios DEBE (MUST) guardarse como `NULL`.

#### Scenario: Nota con espacios en una entrada y en una baja (revisión de TK-02, m4 y nit 6)

- **WHEN** registro una entrada con la nota "  Caja nueva  " y una baja con la nota "   "
- **THEN** la entrada guarda "Caja nueva" y la baja guarda `NULL`

### Requirement: Fecha y hora de cada Movimiento y de cada saldo

Cada Movimiento DEBE (MUST) guardar la fecha y hora que asigna PostgreSQL al insertarlo, y cada saldo que cambia DEBE (MUST) actualizar `actualizado_en` en la misma operación (punto de integración 2).

#### Scenario: El movimiento y el saldo llevan la hora de la operación (revisión de TK-02, m4)

- **GIVEN** la hora en que empieza la transacción del test
- **WHEN** transfiero 10 dosis de Paracetamol del Hogar a Carmen
- **THEN** la `fecha_hora` del movimiento no es anterior a esa hora
- **AND** el `actualizado_en` de los 2 saldos cambió y no es anterior a esa hora
