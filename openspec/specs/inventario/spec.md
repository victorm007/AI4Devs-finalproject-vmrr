# inventario Specification

## Purpose
Guarda las Existencias de cada Entidad y los Movimientos inmutables que las explican (Entrada, Transferencia y Baja), con sus reglas en PostgreSQL como última barrera, la conciliación del saldo y los *fixtures* de prueba con el dataset mock.

## Requirements

### Requirement: Esquema de Existencias y Movimientos con los nombres del readme

Las tablas `motivo_baja`, `existencia` y `movimiento` DEBEN (MUST) tener las columnas, tipos, restricciones, índices y *triggers* de las secciones 3.1, 3.2 y 3.3 con sus nombres exactos: cantidades y saldos `numeric(10,2)`, fechas con hora `timestamptz` y `existencia` con `fillfactor = 90`.

#### Scenario: Restricciones, índices y triggers con sus nombres exactos (TK-01, criterio 5)

- **GIVEN** la base migrada
- **WHEN** se consulta la definición de `movimiento` (`\d movimiento`)
- **THEN** aparecen `ck_movimiento_por_tipo`, `ck_movimiento_cantidad`, `ck_movimiento_entregado`, `ck_movimiento_no_autocorrige` y `uq_movimiento_corrige`
- **AND** los índices `ix_movimiento_origen_med_fecha` y `ix_movimiento_dest_med_fecha` (parciales), `ix_movimiento_med_fecha` y `brin_movimiento_fecha` (BRIN)
- **AND** los *triggers* `tg_movimiento_inmutable` y `tg_movimiento_validar_destino`
- **AND** `existencia` tiene `uq_existencia`, `ck_existencia_saldo` e `ix_existencia_med_entidad`, y `medicamento` tiene `tg_medicamento_baja`

#### Scenario: Tipos de las cantidades y de las fechas (TK-01, descripción técnica 1)

- **GIVEN** la base migrada
- **WHEN** se consultan los tipos de `existencia.saldo` y `movimiento.cantidad`
- **THEN** ambos son `numeric(10,2)`
- **AND** `existencia.actualizado_en` y `movimiento.fecha_hora` son `timestamptz` con la hora actual como valor por omisión (`now()` en el DDL; `Now()` de Django genera `statement_timestamp()`), y `existencia.saldo` tiene valor por omisión 0

#### Scenario: Espacio para actualizar el saldo en la misma página (TK-01, descripción técnica 4)

- **GIVEN** la base migrada
- **WHEN** se consultan las opciones de almacenamiento de `existencia`
- **THEN** incluyen `fillfactor=90`

### Requirement: Sin índices duplicados sobre las FK

Ninguna FK de la tabla "Índices de FK que Django no debe crear" (sección 3.3) DEBE (MUST) tener un índice propio además del compuesto que la cubre.

#### Scenario: Cada FK cubierta solo por su índice compuesto (TK-01, criterio 6)

- **GIVEN** la base migrada
- **WHEN** se listan los índices cuya primera columna es `existencia.entidad_id`, `existencia.medicamento_id`, `movimiento.entidad_origen_id`, `movimiento.entidad_destino_id` o `movimiento.medicamento_id`
- **THEN** son solo `uq_existencia`, `ix_existencia_med_entidad`, `ix_movimiento_origen_med_fecha`, `ix_movimiento_dest_med_fecha` e `ix_movimiento_med_fecha`, respectivamente

### Requirement: Movimientos inmutables

La base DEBE (MUST) rechazar cualquier `UPDATE` o `DELETE` sobre `movimiento`, también del dueño de la tabla, con el mensaje "Los movimientos son inmutables: registre un movimiento de corrección".

#### Scenario: Modificar un Movimiento (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se ejecuta `UPDATE movimiento SET cantidad = 1 WHERE id = 1`
- **THEN** la base lo rechaza con "Los movimientos son inmutables…"

#### Scenario: Borrar un Movimiento (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se ejecuta `DELETE FROM movimiento WHERE id = 1`
- **THEN** la base lo rechaza con "Los movimientos son inmutables…"

### Requirement: Columnas por tipo de Movimiento

Cada Movimiento DEBE (MUST) cumplir `ck_movimiento_por_tipo`: una Entrada tiene destino y no origen ni motivo, una Transferencia tiene origen y destino distintos, y una Baja tiene origen y motivo; la cantidad es mayor que 0 (`ck_movimiento_cantidad`) y cada Movimiento se corrige una sola vez (`uq_movimiento_corrige`).

#### Scenario: Entrada sin destino (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se inserta una Entrada sin `entidad_destino_id`
- **THEN** la base la rechaza por `ck_movimiento_por_tipo`

#### Scenario: Baja sin motivo (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se inserta una Baja de María sin `motivo_baja_id`
- **THEN** la base la rechaza por `ck_movimiento_por_tipo`

#### Scenario: Transferencia a la misma Entidad (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se inserta una Transferencia del Hogar al Hogar
- **THEN** la base la rechaza por `ck_movimiento_por_tipo`

#### Scenario: Cantidad cero (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se inserta un Movimiento con `cantidad = 0`
- **THEN** la base lo rechaza por `ck_movimiento_cantidad`

#### Scenario: Segunda corrección del mismo Movimiento (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado, donde la entrada errónea de 600 Metformina de María ya tiene su corrección
- **WHEN** se inserta otra Baja `CORRECCION` que corrige el mismo Movimiento
- **THEN** la base la rechaza por `uq_movimiento_corrige`

### Requirement: Saldo nunca negativo

`existencia.saldo` DEBE (MUST) ser mayor o igual que 0 (`ck_existencia_saldo`), y cada Entidad DEBE (MUST) tener una sola Existencia por Medicamento (`uq_existencia`).

#### Scenario: Saldo negativo (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se ejecuta `UPDATE existencia SET saldo = -1` sobre una Existencia
- **THEN** la base lo rechaza por `ck_existencia_saldo`

### Requirement: Destino activo en las Entradas y Transferencias

La base DEBE (MUST) rechazar un Movimiento con destino si el Medicamento está dado de baja o el Residente destino no está `ACTIVO`, salvo que sea una corrección (`tg_movimiento_validar_destino`).

#### Scenario: Entrada a un Residente egresado (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado y Carmen Torres Vega egresada
- **WHEN** se inserta una Entrada de Metformina para Carmen
- **THEN** la base la rechaza con "La entidad destino 103 no está activa"

#### Scenario: Transferencia a un Residente egresado (revisión de TK-01, hallazgo 9)

- **GIVEN** el dataset mock cargado y Carmen Torres Vega egresada
- **WHEN** se inserta una Transferencia de Paracetamol del Hogar a Carmen
- **THEN** la base la rechaza con "La entidad destino 103 no está activa"

#### Scenario: Entrada a un Residente fallecido (revisión de TK-01, hallazgo 9)

- **GIVEN** el dataset mock cargado y José Luis Ramírez Ortega fallecido
- **WHEN** se inserta una Entrada de Cozaar para José Luis
- **THEN** la base la rechaza con "La entidad destino 102 no está activa"

### Requirement: Conciliación de las Existencias

La vista `v_conciliacion_existencia` DEBE (MUST) listar las Existencias cuyo saldo no coincide con la suma de sus Movimientos; vacía significa que todo cuadra.

#### Scenario: El mock cuadra (TK-01, criterio 7)

- **GIVEN** el dataset mock cargado con `cargar_mock.sql`, sin errores
- **WHEN** se ejecuta `SELECT count(*) FROM v_conciliacion_existencia`
- **THEN** devuelve 0

#### Scenario: Un saldo que no cuadra aparece en la conciliación (TK-01, descripción técnica 4)

- **GIVEN** el dataset mock cargado
- **WHEN** se suma 1 al saldo de una Existencia sin registrar su Movimiento
- **THEN** `v_conciliacion_existencia` devuelve 1 renglón

### Requirement: Privilegios de app_user sobre los Movimientos

`app_user` DEBE (MUST) tener solo `SELECT` e `INSERT` sobre `movimiento`, sin `UPDATE`, `DELETE` ni `TRUNCATE`, y no DEBE (MUST) poder desactivar sus *triggers*; sobre las demás tablas conserva los 4 permisos, y el dueño de todas es `app_owner`.

#### Scenario: app_user solo lee e inserta Movimientos (TK-01, criterio 9)

- **GIVEN** la base migrada
- **WHEN** se consulta `has_table_privilege('app_user', 'movimiento', ...)`
- **THEN** `SELECT` e `INSERT` son verdaderos, y `UPDATE`, `DELETE` y `TRUNCATE` son falsos
- **AND** el dueño de todas las tablas es `app_owner`, y `app_user` tiene los 4 permisos sobre las demás

#### Scenario: app_user no reescribe el historial (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado y una conexión como `app_user`
- **WHEN** ejecuta `UPDATE`, `DELETE` o `TRUNCATE` sobre `movimiento`
- **THEN** la base responde `permission denied for table movimiento`

#### Scenario: app_user no desactiva los triggers (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado y una conexión como `app_user`
- **WHEN** ejecuta `ALTER TABLE movimiento DISABLE TRIGGER ALL`
- **THEN** la base responde `must be owner of table movimiento`

#### Scenario: app_user registra un Movimiento y lee la conciliación (TK-01, descripción técnica 5)

- **GIVEN** el dataset mock cargado y una conexión como `app_user`
- **WHEN** inserta una Entrada de 30 Eutirox para Carmen, origen `FAMILIAR`, entregada por "Rosa Torres", y consulta `v_conciliacion_existencia`
- **THEN** la inserción se guarda y la consulta responde sin error de permisos

### Requirement: Motivos de baja semilla

Las migraciones DEBEN (MUST) crear los 8 motivos de baja (`CONSUMO`, `CADUCIDAD`, `MERMA`, `ROTURA`, `DEVOLUCION_FAMILIA`, `DEFUNCION`, `EGRESO` y `CORRECCION`), activos y de forma idempotente.

#### Scenario: Los 8 motivos tras migrar (TK-01, descripción técnica 6)

- **GIVEN** la base migrada
- **WHEN** se consultan las claves de `motivo_baja`
- **THEN** son exactamente las 8 claves, todas activas

### Requirement: Permisos de los grupos sobre Existencias y Movimientos

Los grupos *Solo lectura* y *Lectura y escritura* DEBEN (MUST) tener `view_existencia`, `view_movimiento` y `view_motivobaja`, y *Lectura y escritura* además `add_movimiento`; nadie recibe `change_movimiento` ni `delete_movimiento`.

#### Scenario: Permisos de cada grupo (TK-01, descripción técnica 7)

- **GIVEN** la base migrada
- **WHEN** se listan los permisos de `inventario` de cada grupo
- **THEN** *Solo lectura* tiene `view_existencia`, `view_movimiento` y `view_motivobaja`
- **AND** *Lectura y escritura* tiene esos 3 y `add_movimiento`, sin `change_movimiento` ni `delete_movimiento`

### Requirement: Existencias y Movimientos fuera del panel

`Movimiento` y `Existencia` no DEBEN (MUST) estar registrados en `/admin/`: solo se escriben con el servicio de inventario.

#### Scenario: Movimiento y Existencia no están en el panel (TK-01, descripción técnica 8)

- **GIVEN** el panel `/admin/` configurado
- **WHEN** se consulta si `Movimiento` o `Existencia` están registrados
- **THEN** ninguno lo está

### Requirement: Migraciones reversibles de inventario

Las migraciones de `inventario` DEBEN (MUST) aplicarse en una base vacía y revertirse hasta `zero` sin errores, y volver a aplicarse.

#### Scenario: Revertir y volver a aplicar (TK-01, criterio 1)

- **GIVEN** la base migrada
- **WHEN** se ejecuta `migrate conteos zero`, `migrate inventario zero` y después `migrate`
- **THEN** las 3 terminan sin errores, las tablas desaparecen al revertir y vuelven al aplicar

#### Scenario: Sin migraciones pendientes (TK-01, criterio 2)

- **GIVEN** los modelos de `inventario` y `conteos`
- **WHEN** se ejecuta `makemigrations --check --dry-run`
- **THEN** no detecta cambios

### Requirement: Fixtures de prueba con el dataset mock

Los tests DEBEN (MUST) disponer de `datos_demo` (carga el mock con sus validaciones), `demo` (accesos a Entidades, Medicamentos, motivos y al usuario `operador.demo`), `como_app_user` (el test corre como `app_user` y falla sin transacción envolvente), `ejecutar_sql` y `saldo`.

#### Scenario: El mock se carga en el test (TK-01, descripción técnica 9)

- **GIVEN** un test con `demo`
- **WHEN** consulta el Hogar, María (101), José Luis (102), Carmen (103), `operador.demo`, `demo.med["Eutirox"]` y `demo.motivo["CORRECCION"]`
- **THEN** existen, y `saldo(demo.carmen, demo.med["Eutirox"])` es 33

#### Scenario: El test corre como app_user (TK-01, descripción técnica 9)

- **GIVEN** un test con `como_app_user`
- **WHEN** consulta `current_user`
- **THEN** es `app_user`

#### Scenario: Sin transacción envolvente, como_app_user falla (TK-01, descripción técnica 9)

- **GIVEN** un test con `transaction=True`, sin transacción envolvente
- **WHEN** pide `como_app_user`
- **THEN** el test falla con "como_app_user necesita la transacción del test", en lugar de correr como `app_owner`

#### Scenario: ejecutar_sql con otro rol no deshace como_app_user (revisión de TK-01, hallazgo 11)

- **GIVEN** un test con `como_app_user`
- **WHEN** llama a `ejecutar_sql("SELECT 1", rol="app_user")` y después consulta `current_user`
- **THEN** sigue siendo `app_user`, no `app_owner`

### Requirement: Consultas de Movimientos por período con índice

Las consultas de Movimientos de una Entidad y un Medicamento en un período (consulta 2c de la sección 3.3) DEBEN (MUST) poder usar `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`, sin *Seq Scan* sobre `movimiento` con un año de datos.

#### Scenario: Salidas y entradas de un período usan su índice (TK-01, criterio 11)

- **GIVEN** el dataset mock cargado
- **WHEN** se ejecuta `EXPLAIN` de las salidas y de las entradas de una Entidad y un Medicamento en un mes
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` y `ix_movimiento_dest_med_fecha`, respectivamente

#### Scenario: Un año de datos sintéticos (TK-01, criterio 11)

- **GIVEN** la base de desarrollo con 175,000 Movimientos sintéticos y `ANALYZE`
- **WHEN** se ejecuta `EXPLAIN (ANALYZE, BUFFERS)` de las salidas del Hogar de Paracetamol en marzo de 2025
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` (o un *Bitmap* sobre él), nunca *Seq Scan on movimiento*

### Requirement: Las claves foráneas impiden borrar lo que tiene historial

Ningún Medicamento, Entidad, usuario ni motivo de baja con Movimientos, Existencias o conteos DEBE (MUST) poder borrarse: Django lo impide con `PROTECT` y la base lo rechaza con sus claves foráneas, que se comprueban al confirmar la transacción (ADR-0027). La causa del rechazo DEBE (MUST) ser el historial, no otra referencia como los principios activos o las Pautas.

#### Scenario: Django impide borrar un Medicamento con historial (revisión de TK-01, hallazgo 3)

- **GIVEN** el dataset mock cargado
- **WHEN** se borra Eutirox con el ORM
- **THEN** Django lanza `ProtectedError` y Eutirox sigue registrado
- **AND** entre los objetos protegidos están sus Movimientos y su Existencia

#### Scenario: Django impide borrar la Entidad, el usuario o el motivo de baja con historial (segunda revisión de TK-01, mayor 2)

- **GIVEN** el dataset mock cargado
- **WHEN** se borran con el ORM el Hogar, `operador.demo` o el motivo `CONSUMO`
- **THEN** Django lanza `ProtectedError` y el registro sigue en la base
- **AND** entre los objetos protegidos hay Movimientos

#### Scenario: La base rechaza el borrado aunque se salte Django (revisión de TK-01, hallazgo 3)

- **GIVEN** el dataset mock cargado, sin las referencias que no son historial (principios activos, Pautas y grupo del usuario), y las restricciones comprobadas al momento (`SET CONSTRAINTS ALL IMMEDIATE`)
- **WHEN** se borra con SQL Eutirox, el Hogar, `operador.demo` o el motivo `CONSUMO`
- **THEN** la base lo rechaza por la clave foránea de una tabla del historial: `movimiento`, `existencia`, `conteo_fisico` o `detalle_conteo`
- **AND** el registro sigue en la base

### Requirement: Sin índices sobre las FK que ninguna consulta usa

Las FK `movimiento.motivo_baja_id` y `movimiento.usuario_id` NO DEBEN (MUST NOT) tener índice: ninguna consulta de la sección 3.3 filtra por ellas, y cada índice encarece las escrituras de `movimiento` (ADR-0018). La FK sigue protegiendo el historial (ADR-0027).

#### Scenario: Las FK de motivo y usuario de movimiento sin índice (segunda revisión de TK-01, bloqueante 1)

- **GIVEN** la base migrada
- **WHEN** se listan los índices cuya primera columna es `movimiento.motivo_baja_id` o `movimiento.usuario_id`
- **THEN** no hay ninguno

### Requirement: Excepciones de dominio con código estable

Cada error de negocio del inventario DEBE (MUST) lanzarse como una subclase de `apps.inventario.exceptions.ErrorInventario`, con un `code` igual al de la sección 4.4 y un mensaje en español listo para el usuario. `DatoInvalido` DEBE (MUST) indicar en `campo` qué campo del formulario se marca (punto de integración 10).

#### Scenario: Cada excepción lleva el código del contrato (TK-02, descripción técnica 1)

- **GIVEN** las excepciones de `apps/inventario/exceptions.py`
- **WHEN** se lee el `code` de cada una
- **THEN** `DatoInvalido` y `CantidadInvalida` dan `VALIDACION`, `ExistenciaInsuficiente` da `EXISTENCIA_INSUFICIENTE`, `MismaEntidad` da `MISMA_ENTIDAD`, `EntidadInactiva` da `ENTIDAD_INACTIVA`, `MedicamentoInactivo` da `MEDICAMENTO_INACTIVO`, `MotivoReservado` da `MOTIVO_RESERVADO`, `MovimientoYaCorregido` da `MOVIMIENTO_YA_CORREGIDO` y `MovimientoEsCorreccion` da `MOVIMIENTO_ES_CORRECCION`
- **AND** todas heredan de `ErrorInventario`, y `CantidadInvalida` hereda de `DatoInvalido` con `campo = "cantidad"`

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

Las 4 operaciones DEBEN (MUST) bloquear las filas de `existencia` con `SELECT ... FOR UPDATE` al leer el saldo, en orden de `entidad_id` (también al crear filas), y nunca bloquear `movimiento` (ADR-0014). Con el saldo bloqueado, la corrección DEBE (MUST) comprobar otra vez que el Movimiento no tenga corrección: el segundo de 2 usuarios recibe `MovimientoYaCorregido` aunque el saldo ya no alcance, y su cambio se revierte. Los tests con hilos corren como `app_user`.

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
- **THEN** el logger `apps.inventario.services` tiene habilitado el nivel `INFO`, y sus registros llegan, por propagación, a un manejador que escribe en la salida estándar

#### Scenario: La salida muestra los identificadores del evento (revisión de fc747a9, menor 3)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** el logger `apps.inventario.services` emite "movimiento_registrado" con `movimiento_id` 7, `tipo` "ENTRADA" y `usuario_id` 2
- **THEN** la salida estándar muestra el mensaje con `movimiento_id=7`, `tipo=ENTRADA` y `usuario_id=2`

#### Scenario: Los loggers de apps propagan a la raíz (revisión de fc747a9, riesgo de propagate)

- **GIVEN** la configuración del proyecto
- **WHEN** se carga
- **THEN** el logger `apps` propaga a la raíz, que tiene el manejador de la salida estándar
- **AND** en los tests, `caplog` captura el "movimiento_registrado" sin manejadores propios

### Requirement: Única vía de escritura de Existencias y Movimientos

Ningún módulo de `app/apps/` fuera de `apps/inventario/services.py`, de los tests y de las migraciones DEBE (MUST) crear ni actualizar `Movimiento` o `Existencia`, ni usar `select_for_update` sobre `Movimiento` (ADR-0011, punto de integración 2).

#### Scenario: Solo services.py escribe (TK-02, definición de hecho)

- **GIVEN** el código de `app/apps/` sin tests ni migraciones
- **WHEN** se ejecuta el comando 4 de la sección 5 de la guía (`git grep` de `create`, `bulk_create`, `update`, `get_or_create`, `update_or_create` y `select_for_update` sobre `Movimiento` y `Existencia`)
- **THEN** solo aparecen líneas de `app/apps/inventario/services.py`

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
