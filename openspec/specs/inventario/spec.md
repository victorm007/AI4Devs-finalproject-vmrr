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

- **GIVEN** el dataset mock cargado, sin `ix_movimiento_med_fecha` ni `brin_movimiento_fecha`, que también sirven para un Medicamento y un período (con pocas filas el planificador puede preferirlos; cierre de TK-06)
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

### Requirement: Búsqueda de Existencias sin mayúsculas ni acentos

La consulta de Existencias DEBE (MUST) buscar el texto libre en el nombre comercial **y** en los principios activos del Medicamento, sin distinguir mayúsculas ni acentos, y mostrar solo los saldos mayores a 0, salvo con "Incluir sin saldo". Solo DEBE (MUST) incluir Medicamentos del catálogo vigente.

#### Scenario: Buscar sin acentos encuentra por nombre y por principio activo (HU-02)

- **GIVEN** que inicié sesión como "consulta.demo"
- **WHEN** busco "losartan"
- **THEN** veo 3 renglones, en este orden: Hogar · Losartán 20, José Luis · Cozaar 32 y José Luis · Losartán 10
- **AND** Hyzaar no aparece porque no tiene existencias

#### Scenario: Medicamento con otro nombre comercial (HU-02; TK-03, criterio 3)

- **WHEN** busco "paracetamol" y marco "Incluir sin saldo"
- **THEN** veo Paracetamol del Hogar 80, Tempra del Hogar 0 con la etiqueta "Agotado" y Paracetamol de Carmen 14, en ese orden
- **AND** Tempra aparece aunque su nombre no coincida, porque su principio activo es paracetamol

#### Scenario: Sin mayúsculas ni acentos (TK-03, criterio 4)

- **WHEN** busco "ACIDO"
- **THEN** veo un solo renglón: Aspirina Protect del Hogar, 58, cuyo principio activo es "Ácido acetilsalicílico"

#### Scenario: Lo agotado no aparece por defecto (HU-02, reglas de negocio)

- **WHEN** busco "paracetamol" sin marcar "Incluir sin saldo"
- **THEN** Tempra del Hogar, con saldo 0, no aparece

#### Scenario: Normalización del texto buscado (TK-03, descripción técnica 1)

- **GIVEN** los textos "Losartán", "ÁCIDO", "Ñandú" y "eutirox"
- **WHEN** se normalizan para buscar
- **THEN** quedan como "losartan", "acido", "nandu" y "eutirox"

### Requirement: Filtros combinados de Existencias

Los filtros de residente u Hogar, Medicamento, principio activo y texto libre DEBEN (MUST) combinarse entre sí: cada filtro presente reduce el resultado.

#### Scenario: Existencias de un residente (HU-02; TK-03, criterio 2)

- **WHEN** filtro por la residente Carmen Torres Vega
- **THEN** veo Eutirox 33, Exelon 3 y Paracetamol 14, en ese orden

#### Scenario: Filtro por principio activo (TK-03, descripción técnica 2)

- **WHEN** filtro por el principio activo Losartán
- **THEN** veo 3 renglones: Hogar · Losartán, José Luis · Cozaar y José Luis · Losartán

#### Scenario: Filtro por Medicamento (TK-03, descripción técnica 2)

- **WHEN** toco el nombre de Losartán en los resultados
- **THEN** la consulta se filtra por ese Medicamento y veo Hogar · Losartán 20 y José Luis · Losartán 10

#### Scenario: Residente y texto libre a la vez (HU-02, reglas de negocio)

- **WHEN** filtro por Carmen Torres Vega y busco "paracetamol"
- **THEN** veo solo Paracetamol de Carmen, 14

### Requirement: Orden de las Existencias

Las Existencias DEBEN (MUST) mostrarse con el Hogar primero, después los residentes por primer apellido, primer nombre, segundo apellido y segundo nombre, y dentro de cada uno por nombre comercial, sin distinguir mayúsculas ni acentos. Los renglones de un residente DEBEN (MUST) ir juntos, aunque otro residente comparta su nombre.

#### Scenario: El Hogar primero y los residentes por apellido (HU-02, reglas de negocio)

- **WHEN** marco "Incluir sin saldo" sin otros filtros
- **THEN** veo primero las 5 Existencias del Hogar, después las de María Guadalupe Hernández López, las de José Luis Ramírez Ortega y las de Carmen Torres Vega

#### Scenario: Un apellido con acento se ordena como sin acento (HU-02, reglas de negocio)

- **GIVEN** una residente nueva de primer apellido "Álvarez" con una Existencia de Paracetamol
- **WHEN** busco "paracetamol"
- **THEN** sus Existencias aparecen después de las del Hogar y antes de las de Carmen Torres Vega

#### Scenario: Residentes homónimos no se mezclan (revisión de TK-03, M1)

- **GIVEN** 2 residentes nuevas, "Ana Ruiz López" y "Ana Ruiz Mora", cada una con Existencias de Paracetamol y de Omeprazol
- **WHEN** busco sin filtros
- **THEN** veo juntas las 2 Existencias de Ana Ruiz López y después las 2 de Ana Ruiz Mora, cada grupo por nombre comercial

### Requirement: Búsqueda demasiado corta

Un texto libre de 1 o 2 caracteres DEBE (MUST) mostrar el aviso "Escribe al menos 3 caracteres." sin cambiar la lista que ya se veía y sin consultar las Existencias en la base de datos. Un texto de más de 100 caracteres DEBE (MUST) rechazarse igual, sin consultar. El aviso DEBE (MUST) cambiar solo el contenido de su contenedor `role="status"`, que permanece en la página.

#### Scenario: Búsqueda demasiado corta (HU-02; TK-03, criterio 5)

- **WHEN** busco "lo"
- **THEN** veo el mensaje "Escribe al menos 3 caracteres."
- **AND** la lista no cambia: la respuesta trae `HX-Reswap: none` y no cambia la URL del navegador
- **AND** no se hace la consulta de Existencias a la base de datos

#### Scenario: Una búsqueda válida borra el aviso (TK-03, descripción técnica 3)

- **GIVEN** que se ve el aviso de búsqueda corta
- **WHEN** busco "losartan"
- **THEN** el aviso desaparece y veo los 3 renglones

#### Scenario: El contenedor del aviso permanece (revisión de TK-03, m10)

- **WHEN** la pantalla recibe el aviso o lo borra por HTMX
- **THEN** la respuesta reemplaza solo el contenido de `#aviso` (`hx-swap-oob="innerHTML"`)
- **AND** en el navegador sigue el mismo elemento `#aviso` con `role="status"`

### Requirement: Estado vacío de la consulta

Cuando ningún renglón coincide, la pantalla DEBE (MUST) decir "No hay existencias que coincidan con la búsqueda." y ofrecer el botón "Limpiar filtros", que lleva a la consulta sin filtros.

#### Scenario: Sin resultados (HU-02; TK-03, criterio 6)

- **WHEN** busco "ibuprofeno"
- **THEN** veo "No hay existencias que coincidan con la búsqueda."
- **AND** veo el botón "Limpiar filtros", que lleva a `/existencias/`

### Requirement: Resultados en vivo con la URL de los filtros

La pantalla DEBE (MUST) actualizar los resultados sin recargar la página y reflejar los filtros en la URL. La misma URL abierta sola DEBE (MUST) mostrar la página completa con el mismo resultado, también al volver con el botón "Atrás". Una página fuera de rango DEBE (MUST) mostrar la última, y una que no es un número, la primera.

#### Scenario: Página completa y fragmento (TK-03, criterio 7)

- **GIVEN** que inicié sesión como "consulta.demo"
- **WHEN** abro `/existencias/?q=losartan` en otra pestaña
- **THEN** veo la página completa con los 3 renglones
- **AND** la misma búsqueda pedida por HTMX devuelve solo el fragmento de resultados, sin la página completa

#### Scenario: Búsqueda en vivo en el navegador (TK-03, criterio 7)

- **GIVEN** que inicié sesión como "consulta.demo" en el navegador
- **WHEN** escribo "losartan" en "Buscar"
- **THEN** sin recargar la página veo 3 renglones
- **AND** la URL del navegador contiene `q=losartan`

#### Scenario: Volver con el botón Atrás (TK-03, criterio 7)

- **GIVEN** una búsqueda hecha en vivo
- **WHEN** el navegador pide la URL anterior para restaurar el historial
- **THEN** recibe la página completa, no solo el fragmento
- **AND** las respuestas de la pantalla varían según las cabeceras `HX-Request` y `HX-History-Restore-Request`, para que el navegador no confunda la página con el fragmento

#### Scenario: Paginación de 20 (TK-03, descripción técnica 3)

- **GIVEN** 25 Existencias con saldo, sin filtros
- **WHEN** abro la consulta
- **THEN** la primera página muestra 20 renglones y el enlace "Siguiente", sin "Anterior"
- **AND** la segunda muestra los 5 restantes y el enlace "Anterior", sin "Siguiente"
- **AND** los 2 enlaces conservan los filtros de la URL

#### Scenario: Página fuera de rango (revisión de TK-03, M2)

- **GIVEN** una consulta de 2 páginas
- **WHEN** se pide `?page=99`, con o sin HTMX
- **THEN** la respuesta es `200` con la última página, no un `404`
- **AND** `?page=abc` responde `200` con la primera página

#### Scenario: Cambiar de página en vivo (revisión de TK-03, M2)

- **GIVEN** una consulta de 2 páginas en el navegador
- **WHEN** pulso "Siguiente"
- **THEN** sin recargar la página veo la segunda página, la URL contiene `page=2` y la vista vuelve al inicio de los resultados

### Requirement: Acceso a la consulta de Existencias

La consulta DEBE (MUST) exigir sesión y el permiso `inventario.view_existencia`, que tienen los 2 grupos. Sin sesión, DEBE (MUST) llevar al login y volver a la consulta al iniciarla: en una búsqueda en vivo, con `HX-Redirect`; en una página completa o en una restauración del historial, con la redirección normal al login.

#### Scenario: Sin sesión, al login y de vuelta (TK-03, criterio 8)

- **GIVEN** un visitante sin sesión
- **WHEN** abre `/existencias/?q=losartan`
- **THEN** es redirigido a `/accounts/login/` con la consulta en `next`
- **AND** después de iniciar sesión como "consulta.demo" vuelve a `/existencias/?q=losartan`

#### Scenario: Sesión vencida durante una búsqueda en vivo (TK-03, descripción técnica 3)

- **GIVEN** un visitante sin sesión
- **WHEN** la pantalla pide por HTMX `/existencias/?q=losartan&entidad=103`
- **THEN** la respuesta trae `HX-Redirect` al login, con la consulta completa en `next`, para que se redirija la página entera y no el fragmento

#### Scenario: Restauración del historial sin sesión (segunda revisión de TK-03, mayor)

- **GIVEN** un visitante sin sesión
- **WHEN** HTMX pide `/existencias/?q=losartan` para restaurar el historial (`HX-Request` y `HX-History-Restore-Request`)
- **THEN** la respuesta es `302` a `/accounts/login/`, con la consulta en `next`
- **AND** no trae `HX-Redirect`, porque HTMX no lo sigue al restaurar el historial y dejaría la página en blanco

#### Scenario: Los 2 grupos pueden consultar (TK-03, descripción técnica 3)

- **WHEN** "consulta.demo" (*Solo lectura*) u "operador.demo" (*Lectura y escritura*) abre `/existencias/`
- **THEN** la respuesta es `200`

#### Scenario: Sin permiso no se consulta (TK-03, descripción técnica 3)

- **GIVEN** un usuario con sesión y sin grupo
- **WHEN** abre `/existencias/`
- **THEN** la respuesta es `403`

### Requirement: Formulario de filtros de Existencias

El formulario DEBE (MUST) ofrecer "Buscar", "Residente u Hogar" (con "Todos", el Hogar primero y los residentes por apellido y nombre completos, marcando a los egresados o fallecidos), "Principio activo" e "Incluir sin saldo", cada uno con su `<label>`, y DEBE (MUST) recorrerse con el teclado en ese orden. Enter en "Buscar" DEBE (MUST) buscar sin recargar la página.

#### Scenario: Residentes egresados o fallecidos marcados (TK-03, descripción técnica 2)

- **GIVEN** que María Guadalupe Hernández López egresó
- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** aparece como "María Guadalupe Hernández López (egresado)", porque puede tener sobrantes
- **AND** los residentes activos aparecen solo con su nombre

#### Scenario: Orden de la lista de entidades (TK-03, descripción técnica 2)

- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** las opciones son "Todos", el Hogar y los residentes María, José Luis y Carmen, en ese orden

#### Scenario: Homónimos en la lista de entidades (revisión de TK-03, M1)

- **GIVEN** las residentes "Ana Ruiz Mora" y "Ana Ruiz López"
- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** "Ana Ruiz López" aparece antes que "Ana Ruiz Mora"

#### Scenario: Filtros inválidos no consultan (TK-03, descripción técnica 2)

- **WHEN** se pide un residente, un principio activo o un Medicamento que no existe
- **THEN** la pantalla no muestra Existencias y no responde con un error `500`

#### Scenario: Navegación con teclado (TK-03, pruebas)

- **GIVEN** el foco en "Buscar"
- **WHEN** pulso Tab 3 veces
- **THEN** el foco pasa por "Residente u Hogar", "Principio activo" e "Incluir sin saldo", en ese orden

#### Scenario: Enter busca sin recargar (revisión de TK-03, nit)

- **GIVEN** "losartan" escrito en "Buscar"
- **WHEN** pulso Enter
- **THEN** veo los 3 renglones sin que la página se recargue

### Requirement: Renglones de Existencias en escritorio y celular

Cada renglón DEBE (MUST) mostrar Entidad, Medicamento (nombre, presentación y concentración), saldo en dosis sin ceros sobrantes y fecha del último movimiento (`d/m/Y H:i`, hora de Ciudad de México). Desde 768 px es una tabla, y debajo una tarjeta `list-group`, sin desplazamiento horizontal.

#### Scenario: Celular sin desplazamiento horizontal (TK-03, criterio 9)

- **GIVEN** un viewport de 390 × 844
- **WHEN** busco "paracetamol"
- **THEN** veo las tarjetas en lugar de la tabla
- **AND** no hay desplazamiento horizontal
- **AND** "Buscar", "Residente u Hogar" y "Principio activo" miden al menos 44 px de alto, y la etiqueta de "Incluir sin saldo", que marca la casilla al tocarla, también (revisión de TK-03, m1)

#### Scenario: Saldo en dosis sin ceros sobrantes (TK-03, descripción técnica 5)

- **GIVEN** los saldos 10.00, 0.50, 62.25, 0, 100.00 y ninguno
- **WHEN** se muestran
- **THEN** se ven como "10", "0.5", "62.25", "0", "100" y vacío

#### Scenario: Saldo 0 como agotado (TK-03, descripción técnica 5)

- **WHEN** se muestra una Existencia con saldo 0
- **THEN** se ve la etiqueta "Agotado" en lugar del saldo

#### Scenario: Página compatible con la CSP (TK-03, definición de hecho)

- **WHEN** se abre `/existencias/`
- **THEN** HTMX se carga desde `static/`, sin CDN
- **AND** no hay `<script>` sin `src`, ni atributos `style`, ni elementos `<style>`
- **AND** en el navegador no hay errores de JavaScript ni violaciones de la CSP

#### Scenario: Fecha en hora de Ciudad de México (revisión de TK-03, m8)

- **GIVEN** el Losartán del Hogar con último movimiento el 2026-10-02 a las 15:00 UTC
- **WHEN** busco "losartan"
- **THEN** su renglón muestra "02/10/2026 09:00"

### Requirement: Consulta de Existencias sin N+1

La pantalla DEBE (MUST) hacer el mismo número de consultas a la base de datos sin importar cuántos renglones muestre.

#### Scenario: Mismo número de consultas con 1 y con 13 renglones (TK-03, criterio 10)

- **WHEN** se consulta "ACIDO" (1 renglón) y después "Incluir sin saldo" sin otros filtros (las 13 Existencias del mock)
- **THEN** las 2 páginas hacen el mismo número de consultas

### Requirement: Consulta 1 con sus índices

La búsqueda de Existencias DEBE (MUST) poder usar los índices de la consulta 1 de la sección 3.3: los trigram del nombre comercial y del principio activo, y `ix_existencia_med_entidad` para ir del Medicamento a sus Existencias.

#### Scenario: El texto libre usa los índices trigram (TK-03, riesgos; revisión de TK-01, hallazgo 8)

- **GIVEN** el mock cargado, con estadísticas y sin lectura secuencial
- **WHEN** se pide el plan de ejecución de la búsqueda "losartan"
- **THEN** el plan usa `ix_medicamento_nombre_trgm` e `ix_principio_activo_trgm`

#### Scenario: Del Medicamento a sus Existencias con su índice (revisión de TK-01, hallazgo 8)

- **GIVEN** el mock cargado, con estadísticas y sin lectura secuencial
- **WHEN** se pide el plan de ejecución de la consulta filtrada por Losartán
- **THEN** el plan usa `ix_existencia_med_entidad`

#### Scenario: El fragmento responde rápido (TK-03, criterio 11)

- **GIVEN** el mock cargado en el servidor local
- **WHEN** se pide el fragmento de `/existencias/?q=losartan`
- **THEN** la respuesta tarda menos de 300 ms

### Requirement: Integración del servicio, la base y la pantalla

Lo que registra el servicio de Movimientos DEBE (MUST) verse en la consulta de Existencias, con los permisos de `app_user`, y la conciliación DEBE (MUST) quedar vacía al terminar cada escenario (readme.md, sección 6, prueba de integración).

#### Scenario: Lo que registra el servicio aparece en la pantalla (integración)

- **GIVEN** "consulta.demo" viendo las Existencias de Carmen: Eutirox 33, Exelon 3 y Paracetamol 14
- **WHEN** "operador.demo" registra la Entrada de 30 Eutirox para Carmen y le transfiere 0.5 de Omeprazol del Hogar
- **THEN** la pantalla muestra Eutirox 63, Exelon 3, Omeprazol 0.5 y Paracetamol 14
- **AND** el saldo de Omeprazol se ve como "0.5 dosis"

#### Scenario: Una baja rechazada no cambia la pantalla (integración)

- **WHEN** se intenta dar de baja 5 Atorvastatina de María, que solo tiene 1
- **THEN** el servicio la rechaza por existencia insuficiente
- **AND** la búsqueda "atorvastatina" sigue mostrando María · Atorvastatina 1

#### Scenario: Lo agotado solo aparece con "Incluir sin saldo" (integración)

- **WHEN** se da de baja la última Atorvastatina de María
- **THEN** la búsqueda "atorvastatina" no muestra renglones
- **AND** con "Incluir sin saldo" muestra María · Atorvastatina 0, con la etiqueta "Agotado"

#### Scenario: Una corrección se refleja en la pantalla (integración)

- **WHEN** se registra una Entrada de 30 Eutirox para Carmen y después se corrige
- **THEN** la pantalla vuelve a mostrar Eutirox 33 para Carmen
- **AND** la Entrada tiene exactamente 1 corrección

#### Scenario: El último movimiento actualiza la fecha de la pantalla (integración)

- **WHEN** se registra una Entrada de 7 Exelon para Carmen
- **THEN** la pantalla muestra Exelon 10 con una fecha de último movimiento posterior a la anterior

### Requirement: Filtro de Medicamento visible

Con un Medicamento elegido, los resultados DEBEN (MUST) mostrar "Medicamento:" con su nombre, presentación y concentración, y el enlace "Quitar", que vuelve a la consulta con los demás filtros y sin el Medicamento.

#### Scenario: El filtro de Medicamento se ve y se quita (revisión de TK-03, m3)

- **GIVEN** que toqué el nombre de Losartán en los resultados de "losartan"
- **WHEN** veo los resultados
- **THEN** veo "Medicamento: Losartán tableta 50 mg" con el enlace "Quitar"
- **AND** "Quitar" lleva a la consulta con `q=losartan` y sin `medicamento`

#### Scenario: Sin Medicamento elegido no se muestra (revisión de TK-03, m3)

- **WHEN** busco "losartan" sin elegir un Medicamento
- **THEN** no veo "Medicamento:" en los resultados

### Requirement: Sin Existencias guardadas en el navegador

Las respuestas de la consulta NO DEBEN (MUST NOT) guardarse en la caché del navegador ni en el historial de HTMX, para que, después de cerrar sesión, el botón "Atrás" no muestre Existencias. Como HTMX no guarda instantáneas, "Atrás" DEBE (MUST) recargar la página completa desde el servidor: con sesión muestra la búsqueda anterior, y sin sesión lleva al login.

#### Scenario: Respuestas sin caché (revisión de TK-03, m2)

- **WHEN** se pide `/existencias/`, como página completa o como fragmento
- **THEN** la respuesta trae `Cache-Control` con `no-store`
- **AND** la configuración de HTMX de la página tiene `historyCacheSize` en 0 y `refreshOnHistoryMiss` en `true`

#### Scenario: Atrás después de cerrar sesión (revisión de TK-03, m2; ADR-0021)

- **GIVEN** una búsqueda de "losartan" en el navegador
- **WHEN** cierro sesión y pulso "Atrás"
- **THEN** no veo ningún renglón de Existencias

#### Scenario: Atrás con la sesión cerrada fuera de la página (revisión de TK-03, m2; ADR-0021)

- **GIVEN** las búsquedas en vivo de "losartan" y después de "paracetamol", en la misma página
- **WHEN** la sesión se cierra sin salir de la página (en otra pestaña, o porque venció) y pulso "Atrás"
- **THEN** llego al formulario de acceso, con la búsqueda de "losartan" en `next`
- **AND** no veo ningún renglón de Existencias: el navegador no tiene guardada la búsqueda de "losartan" y la pide al servidor, que ya no la entrega

#### Scenario: Atrás con la sesión activa (segunda revisión de TK-03, menor 1)

- **GIVEN** que inicié sesión como "consulta.demo" e hice las búsquedas en vivo de "losartan" y después de "paracetamol"
- **WHEN** pulso "Atrás"
- **THEN** la página se recarga desde el servidor
- **AND** veo "losartan" en "Buscar", sus 3 renglones y `q=losartan` en la URL

### Requirement: Formulario de Entrada

El formulario `/inventario/entradas/` DEBE (MUST) pedir "Para (residente u Hogar)" (solo el Hogar y los residentes activos), "Medicamento" (solo los activos), "Cantidad (dosis)", "Quién lo entregó" (Familiar, Hogar u Otro), "Nombre de quien lo entregó" (obligatorio, de hasta 150 caracteres) y "Nota" (opcional). Al guardar DEBE (MUST) registrar la Entrada con el servicio y llevar al historial de la Entidad de destino con el mensaje de éxito, o a `siguiente` (punto de integración 15).

#### Scenario: Entrada entregada por un familiar (HU-01; TK-04, criterio 1)

- **GIVEN** que inicié sesión como "operador.demo"
- **AND** que Carmen Torres Vega tiene 33 dosis de Eutirox 100 mcg
- **WHEN** registro desde el formulario una entrada de 30 dosis de Eutirox para Carmen, origen "FAMILIAR", entregado por "Rosa Torres"
- **THEN** el saldo de Eutirox de Carmen es 63
- **AND** el movimiento guarda mi usuario, la fecha y hora, y "Rosa Torres" como quien entregó
- **AND** la pantalla lleva a `/inventario/movimientos/?entidad=103` con el mensaje "Entrada registrada: 30 dosis de Eutirox 100 mcg para Carmen Torres Vega."

#### Scenario: El destino solo ofrece entidades activas (TK-04, criterio 6)

- **GIVEN** que José Luis Ramírez Ortega egresó
- **WHEN** abro el formulario de Entrada
- **THEN** José Luis no aparece en "Para (residente u Hogar)" y el Hogar sí
- **AND** un `POST` con José Luis como destino marca el campo "Para (residente u Hogar)" y no crea ningún Movimiento

### Requirement: Formulario de Transferencia

El formulario `/inventario/transferencias/` DEBE (MUST) pedir "De" (todas las entidades, también los residentes egresados o fallecidos, que ceden sus sobrantes), "Para" (solo entidades activas), "Medicamento" (solo los activos), "Cantidad (dosis)" y "Nota". Al guardar DEBE (MUST) registrar un solo Movimiento `TRANSFERENCIA` con el servicio y llevar al historial de la Entidad de origen, o a `siguiente` (punto de integración 15).

#### Scenario: Transferencia del Hogar a un residente (HU-01; TK-04, criterio 2)

- **GIVEN** que el Hogar tiene 80 dosis de Paracetamol 500 mg y Carmen tiene 14
- **WHEN** transfiero desde el formulario 10 dosis de Paracetamol del Hogar a Carmen
- **THEN** el saldo del Hogar es 70 y el de Carmen es 24
- **AND** se registra un solo movimiento de tipo TRANSFERENCIA

#### Scenario: Transferencia a la misma entidad (HU-01; TK-04, criterio 5)

- **WHEN** intento transferir del Hogar al Hogar
- **THEN** veo el mensaje "El origen y el destino deben ser distintos." en el campo "Para"
- **AND** no se crea ningún Movimiento

#### Scenario: Un residente egresado cede sus sobrantes (TK-04, criterio 6)

- **GIVEN** que José Luis Ramírez Ortega egresó y tiene 32 dosis de Cozaar
- **WHEN** transfiero desde el formulario 10 dosis de Cozaar de José Luis al Hogar
- **THEN** el Movimiento se registra y la pantalla lleva al historial de José Luis

### Requirement: Formulario de Baja

El formulario `/inventario/bajas/` DEBE (MUST) pedir "De (residente u Hogar)" (todas las entidades), "Medicamento" (también los dados de baja del catálogo, para retirar sus sobrantes), "Cantidad (dosis)", "Motivo" (obligatorio, de los motivos activos y sin `CORRECCION`, reservado a las correcciones) y "Nota". Al guardar DEBE (MUST) registrar la Baja con el servicio y llevar al historial de la Entidad de origen, o a `siguiente` (punto de integración 15).

#### Scenario: Baja mayor que la existencia (HU-01; TK-04, criterio 3)

- **GIVEN** que María Guadalupe Hernández López tiene 1 dosis de Atorvastatina 20 mg
- **WHEN** intento dar de baja desde el formulario 5 dosis por consumo
- **THEN** veo el mensaje "Existencia insuficiente: hay 1 dosis disponible." en el campo "Cantidad"
- **AND** no se crea el movimiento y el saldo sigue en 1

#### Scenario: Baja sin motivo (HU-01; TK-04, criterio 4)

- **WHEN** intento registrar una baja sin seleccionar motivo
- **THEN** el formulario marca el campo "Motivo" como obligatorio ("Este campo es obligatorio.") y no se guarda nada

#### Scenario: La baja no ofrece el motivo de corrección (TK-04, descripción técnica 2)

- **WHEN** abro el formulario de Baja
- **THEN** "Motivo" ofrece "Consumo / administración" y no ofrece "Corrección de un movimiento"

#### Scenario: Un residente egresado da de baja sus sobrantes (TK-04, criterio 6)

- **GIVEN** que José Luis Ramírez Ortega egresó
- **WHEN** abro el formulario de Baja
- **THEN** José Luis aparece en "De (residente u Hogar)"

### Requirement: Cantidad en dosis con formato estricto

"Cantidad (dosis)" DEBE (MUST) aceptar solo dígitos ASCII con, si acaso, un punto y 1 o 2 decimales, mayor que 0, sin espacios sobrantes. Cualquier otro texto DEBE (MUST) rechazarse con "La cantidad debe ser mayor a 0 y tener máximo 2 decimales." antes de llamar al servicio.

#### Scenario: Formatos que se rechazan (TK-04, descripción técnica 2; pendiente de TK-02)

- **WHEN** la cantidad es "1_0", "١٠", "-3", "0", "0.00", "1.234", "abc", "1e3" o "NaN"
- **THEN** el campo "Cantidad (dosis)" muestra "La cantidad debe ser mayor a 0 y tener máximo 2 decimales."

#### Scenario: Formatos que se aceptan (TK-04, descripción técnica 2)

- **WHEN** la cantidad es "0.5", " 30 " o "12.25"
- **THEN** se lee como 0.5, 30 y 12.25 dosis

### Requirement: Errores del servicio junto a su campo

Los formularios NO DEBEN (MUST NOT) decidir las reglas de negocio (saldo suficiente, destino activo, origen distinto del destino): DEBEN (MUST) llamar al servicio de Movimientos y mostrar su excepción en el campo que la causó (`DatoInvalido`, en su `campo`), o arriba del formulario si no tiene campo, respondiendo `200`. Filtrar las listas (el destino solo con entidades activas) es ayuda de interfaz y no reemplaza la regla: el servicio la vuelve a validar.

#### Scenario: El error responde 200 con el campo marcado (TK-04, descripción técnica 3)

- **WHEN** el servicio rechaza una Baja por existencia insuficiente
- **THEN** la respuesta es `200`
- **AND** el campo "Cantidad" lleva `aria-invalid="true"` y el texto del error

#### Scenario: Saldo que pasaría del máximo (revisión adversarial de TK-04, M2)

- **GIVEN** que Carmen Torres Vega tiene 33 dosis de Eutirox 100 mcg
- **WHEN** registro una Entrada de 99999999 dosis de Eutirox para Carmen
- **THEN** el campo "Cantidad" muestra "La cantidad deja el saldo por encima de 99999999.99 dosis."
- **AND** no se crea ningún Movimiento y el saldo sigue en 33

#### Scenario: Errores que llegan por una carrera (revisión adversarial de TK-04, M2)

- **WHEN** el servicio lanza `EntidadInactiva`, `MedicamentoInactivo` o `MotivoReservado` (el destino egresó, el Medicamento se dio de baja o el motivo cambió entre la validación del formulario y el registro)
- **THEN** el mensaje aparece en "Para", "Medicamento" o "Motivo", respectivamente, con `200` y sin Movimiento

### Requirement: Post/Redirect/Get y fragmento HTMX en los formularios

Al guardar, el formulario DEBE (MUST) redirigir al historial de la Entidad afectada, o a `siguiente` si es una ruta del mismo sitio (punto de integración 15): con HTMX, con la cabecera `HX-Redirect`; sin HTMX, con `302`. Con HTMX, un formulario con errores DEBE (MUST) responder solo el `<form>`, sin la página completa. Sin HTMX, el mismo formulario DEBE (MUST) funcionar con un envío normal.

#### Scenario: Guardar con HTMX responde HX-Redirect (TK-04, descripción técnica 3)

- **WHEN** "operador.demo" registra por HTMX una Baja de 2 Paracetamol del Hogar
- **THEN** la respuesta es `200` con `HX-Redirect` a `/inventario/movimientos/?entidad=1` y sin `302`

#### Scenario: Con HTMX, un error responde solo el formulario (TK-04, descripción técnica 3)

- **WHEN** se envía por HTMX una Baja de 5 Atorvastatina de María
- **THEN** la respuesta es `200`, empieza con `<form id="formulario-movimiento"` y no trae `<html`

#### Scenario: El error del servicio aparece sin recargar (TK-04, pruebas e2e)

- **GIVEN** el formulario de Baja abierto en el navegador
- **WHEN** intento dar de baja 5 Atorvastatina de María
- **THEN** el mensaje aparece en el campo "Cantidad" sin que la página se recargue ni cambie la URL

### Requirement: Un solo Movimiento por doble clic

Un doble clic en "Guardar" DEBE (MUST) registrar un solo Movimiento: mientras viaja la primera petición, el botón se desactiva y un segundo envío se descarta, sin JavaScript propio ni en línea.

#### Scenario: Doble clic al guardar (HU-01; TK-04, criterio 9)

- **WHEN** pulso "Guardar" dos veces seguidas en una baja de 1 Paracetamol del Hogar
- **THEN** solo se registra un movimiento
- **AND** la pantalla llega al historial del Hogar

### Requirement: Formularios prellenados por la URL

`GET /inventario/entradas/`, `/inventario/transferencias/` y `/inventario/bajas/` DEBEN (MUST) aceptar como parámetros los nombres de sus campos (`origen`, `destino`, `medicamento`, `cantidad`, `origen_entrada`, `entregado_por`, `motivo_baja`, `nota`) y abrir el formulario con esos valores (punto de integración 15). Con `siguiente`, una ruta del mismo sitio, al guardar DEBEN (MUST) volver a ella y no al historial.

#### Scenario: Prellenado por la URL (punto de integración 15)

- **WHEN** abro `/inventario/bajas/?origen=1&medicamento=5&cantidad=1&nota=Diferencia%20del%20conteo%20%232`
- **THEN** el formulario trae elegidos el Hogar y Omeprazol, la cantidad 1 y la nota "Diferencia del conteo #2"

#### Scenario: Volver a siguiente al guardar (TK-07, revisión manual)

- **WHEN** guardo una baja abierta con `?siguiente=/conteos/2/`
- **THEN** la respuesta es `302` a `/conteos/2/`, con el mensaje de éxito
- **AND** con `siguiente=https://otro.example/`, o sin `siguiente`, vuelve al historial de la Entidad, como antes

### Requirement: Acceso a los formularios de Movimientos

Los formularios y la corrección DEBEN (MUST) exigir sesión y el permiso `inventario.add_movimiento`, que solo tiene *Lectura y escritura*. Sin sesión, DEBEN (MUST) llevar al login con la URL en `next` (con `HX-Redirect` en una petición HTMX). Con sesión y sin permiso, DEBEN (MUST) responder `403`, también a un `POST` directo, sin crear el Movimiento.

#### Scenario: Usuario de solo lectura (HU-01; TK-04, criterio 8)

- **GIVEN** que inicié sesión como "consulta.demo"
- **THEN** no veo los botones para registrar movimientos ni "Corregir" en las Existencias ni en el historial
- **AND** si envío directamente un POST a /inventario/bajas/ recibo 403 y no se crea el movimiento

#### Scenario: Sin sesión, al login (TK-04, criterio 10)

- **GIVEN** un visitante sin sesión
- **WHEN** abre cualquiera de las pantallas del ticket
- **THEN** es redirigido a `/accounts/login/` con la URL en `next`

#### Scenario: La sesión vence durante un envío con HTMX (TK-04, criterio 10)

- **GIVEN** un visitante sin sesión
- **WHEN** envía por HTMX un formulario de Movimiento
- **THEN** la respuesta trae `HX-Redirect` al login, con la URL en `next`, para que vaya al login la página entera

### Requirement: Historial de Movimientos por Entidad

`/inventario/movimientos/?entidad=&medicamento=` DEBE (MUST) mostrar, a los 2 grupos (permiso `inventario.view_movimiento`), los Movimientos en los que la Entidad es origen o destino, filtrables por Medicamento, del más reciente al más antiguo y paginados de 20: fecha, tipo, Medicamento, cantidad con signo (+ entra, − sale), detalle (quién entregó, de o para quién, el motivo y la nota) y quién lo registró. Sin Entidad DEBE (MUST) pedir que se elija una.

#### Scenario: Historial de María (TK-04, descripción técnica 4)

- **WHEN** abro el historial de María Guadalupe Hernández López
- **THEN** veo los movimientos #24, #23, #22, #16, #15, #6 y #5, en ese orden
- **AND** la entrada #5 muestra "+60" y la baja #15 muestra "−58"

#### Scenario: Historial filtrado por Medicamento (TK-04, punto de integración 17)

- **WHEN** abro el historial de María filtrado por Metformina
- **THEN** veo los movimientos #24, #23, #22, #15 y #5

#### Scenario: Origen y destino en el historial (TK-04, punto de integración 17)

- **WHEN** abro el historial de Carmen Torres Vega
- **THEN** aparecen la transferencia #12 del Hogar (Carmen es el destino) y la baja #21 de Paracetamol (Carmen es el origen)

#### Scenario: Sin Entidad se pide elegir una (TK-04, descripción técnica 4)

- **WHEN** abro `/inventario/movimientos/` sin elegir Entidad
- **THEN** veo "Elige un residente o el Hogar para ver sus movimientos."
- **AND** no se consulta la tabla `movimiento`

#### Scenario: Historial sin N+1 (TK-04, criterio 14)

- **WHEN** se recorre un historial de 1 Movimiento y otro de 7 Movimientos, con los datos que muestra la pantalla
- **THEN** los 2 hacen el mismo número de consultas

#### Scenario: El historial usa los índices de Movimiento (TK-04, pruebas; consulta c)

- **GIVEN** el mock cargado y sin lectura secuencial
- **WHEN** se pide el plan de ejecución del historial de una Entidad
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`

### Requirement: Filtros del historial en vivo

Al cambiar la Entidad o el Medicamento, el historial DEBE (MUST) actualizar solo sus resultados, sin recargar la página, y poner los filtros en la URL. A HTMX DEBE (MUST) responderle solo los resultados; a una restauración del historial o a una petición sin HTMX, la página completa. Sin JavaScript, el botón "Ver" DEBE (MUST) enviar los filtros. Sin sesión, una petición HTMX DEBE (MUST) recibir `HX-Redirect` al login.

#### Scenario: Cambiar el Medicamento sin recargar (TK-04, descripción técnica 4)

- **GIVEN** el historial de María Guadalupe Hernández López abierto en el navegador
- **WHEN** elijo Metformina en "Medicamento"
- **THEN** veo los movimientos #24, #23, #22, #15 y #5 sin que la página se recargue
- **AND** la URL lleva `entidad=101` y `medicamento=1`

#### Scenario: Con HTMX, solo los resultados (TK-04, descripción técnica 4)

- **WHEN** HTMX pide el historial de María
- **THEN** la respuesta trae sus movimientos y su nombre, sin la página completa ni el formulario de filtros

#### Scenario: Restauración del historial con la página completa (TK-04, descripción técnica 4)

- **WHEN** HTMX pide el historial de María para restaurar el historial (`HX-Request` y `HX-History-Restore-Request`)
- **THEN** la respuesta es la página completa, con el formulario de filtros

#### Scenario: Sesión vencida al cambiar un filtro (TK-04, descripción técnica 4)

- **GIVEN** un visitante sin sesión
- **WHEN** HTMX pide `/inventario/movimientos/?entidad=101`
- **THEN** la respuesta trae `HX-Redirect` al login, con la consulta en `next`

#### Scenario: Paginación en vivo (TK-04, descripción técnica 4)

- **GIVEN** una Entidad con 25 movimientos
- **WHEN** se abre su historial
- **THEN** se ven 20 movimientos y el enlace a la página 2, que HTMX pide sin recargar y conserva la Entidad

### Requirement: Marcas de corrección y botón Corregir

Cada renglón del historial DEBE (MUST) mostrar "Corrige #N" si el Movimiento es la corrección de #N, y "Corregido" si ya tiene una corrección. El botón "Corregir" DEBE (MUST) aparecer solo si el usuario tiene `inventario.add_movimiento`, el Movimiento no es una corrección y no tiene una.

#### Scenario: Corregir no aparece en lo ya corregido (HU-01; TK-04, criterio 7)

- **WHEN** "operador.demo" abre el historial de María
- **THEN** #23 dice "Corrige #22" y #22 dice "Corregido"
- **AND** "Corregir" aparece en #24 y no aparece en #22 ni en #23

### Requirement: Corrección de un Movimiento desde el historial

`/inventario/movimientos/<id>/correccion/` DEBE (MUST) confirmar en el `GET` qué Movimiento inverso se registrará y, en el `POST`, registrarlo con el servicio y volver al historial. Si el Movimiento ya se corrigió o es una corrección, DEBE (MUST) decirlo y no ofrecer el botón; el `POST` DEBE (MUST) mostrar el error del servicio arriba del formulario, sin crear nada. Con un `id` inexistente, `404`.

#### Scenario: Corrección de una captura errónea (HU-01; TK-04, criterio 7)

- **GIVEN** una entrada errónea de 300 dosis de Eutirox para Carmen Torres Vega
- **WHEN** elijo "Corregir" sobre ese movimiento
- **THEN** la confirmación dice "Se registrará una baja de 300 dosis de Eutirox 100 mcg de Carmen Torres Vega, con motivo Corrección de un movimiento."
- **AND** al confirmar se crea la baja `CORRECCION` que referencia la entrada original y el saldo de Eutirox de Carmen vuelve a 33
- **AND** el historial de Carmen muestra los dos movimientos y la opción "Corregir" ya no aparece en ninguno de los dos

#### Scenario: Corregir 2 veces (TK-04, descripción técnica 5)

- **WHEN** abro la corrección de #22, que ya fue corregido
- **THEN** veo "Este movimiento ya fue corregido." sin el botón "Confirmar corrección"
- **AND** un `POST` directo responde `200` con ese mensaje y no crea ningún Movimiento

#### Scenario: Corregir una corrección (TK-04, descripción técnica 5)

- **WHEN** abro la corrección de #23
- **THEN** veo "Una corrección no se puede corregir." sin el botón "Confirmar corrección"

#### Scenario: Corregir una entrada ya consumida (TK-04, descripción técnica 5)

- **GIVEN** una entrada de 10 dosis y una baja de esas 10 dosis
- **WHEN** confirmo la corrección de la entrada
- **THEN** veo arriba del formulario el mensaje de existencia insuficiente del servicio y no se crea ningún Movimiento

#### Scenario: Corrección para solo lectura (HU-01; TK-04, criterio 8)

- **WHEN** "consulta.demo" abre el historial de María
- **THEN** la respuesta es `200` sin ningún "Corregir"
- **AND** el `GET` y el `POST` de la corrección responden `403`

#### Scenario: Corrección de un Movimiento inexistente (TK-04, descripción técnica 5)

- **WHEN** se pide la corrección de un Movimiento que no existe
- **THEN** "operador.demo" recibe `404` y "consulta.demo" recibe `403`

### Requirement: Acciones en cada renglón de Existencias

Cada renglón de la consulta de Existencias (tabla y tarjetas) DEBE (MUST) ofrecer "Historial" a los 2 grupos y, solo con `inventario.add_movimiento`, "Entrada", "Transferir" y "Baja", que abren el formulario con la Entidad y el Medicamento del renglón ya elegidos.

#### Scenario: Las acciones prellenan el formulario (TK-04, criterio 11)

- **GIVEN** que inicié sesión como "operador.demo" y busqué "eutirox"
- **WHEN** pulso "Baja" en el renglón de Carmen Torres Vega
- **THEN** el formulario de Baja trae a Carmen y Eutirox elegidos

#### Scenario: Solo lectura ve el historial sin registrar (TK-04, criterio 8)

- **WHEN** "consulta.demo" abre las Existencias
- **THEN** cada renglón ofrece "Historial" y no ofrece "Entrada", "Transferir" ni "Baja"

### Requirement: Menú de Movimientos según el permiso

El menú DEBE (MUST) mostrar "Historial" y "Reporte" con `inventario.view_movimiento` y el desplegable "Registrar" solo con `inventario.add_movimiento`, sin JavaScript en línea. La barra DEBE (MUST) quedar colapsada por debajo de 1200 px y caber en una línea desde ahí; un nombre de usuario largo DEBE (MUST) usar el espacio libre y recortarse solo si no cabe. A 390 px, cada entrada del menú abierto DEBE (MUST) medir al menos 44 px.

#### Scenario: Menú de cada grupo (TK-04, descripción técnica 7)

- **WHEN** "operador.demo" abre una pantalla
- **THEN** el menú muestra "Historial", "Registrar entrada", "Transferencia" y "Baja"
- **AND** para "consulta.demo" muestra "Historial" y ninguno de los otros 3

#### Scenario: El menú en una línea o colapsado (TK-04, *nit* 6; TK-07, decisión 6)

- **GIVEN** la sesión de "operador.demo"
- **WHEN** la ventana mide 768, 991 o 1199 px de ancho
- **THEN** se ve el botón del menú y no sus entradas
- **AND** a 1200, 1280 y 1400 px la barra mide lo mismo que con una sola línea, con "Registrar", "Conteos", "Administración", el nombre y "Cerrar sesión"
- **AND** el desplegable "Registrar" abre "Registrar entrada", "Transferencia" y "Baja"

#### Scenario: El menú en el celular (revisión de `db36a5b`, *nit* 3)

- **GIVEN** un viewport de 390 × 844 y la sesión de "operador.demo"
- **WHEN** abro el menú y el desplegable "Registrar"
- **THEN** el botón del menú, cada entrada, "Registrar", sus 3 opciones y "Cerrar sesión" miden al menos 44 px de alto

#### Scenario: Un nombre de usuario largo (revisión de `db36a5b`, *nit* 4)

- **GIVEN** la sesión de un usuario de *Lectura y escritura* con un nombre completo de 40 caracteres
- **WHEN** la ventana mide 1200, 1280 o 1400 px
- **THEN** la barra mide lo mismo que con una sola línea
- **AND** el nombre completo sigue en la página, aunque se vea recortado

#### Scenario: La entrada "Reporte" (TK-09, criterio 18)

- **WHEN** "operador.demo" o "consulta.demo" abre una pantalla
- **THEN** el menú muestra "Reporte"
- **AND** un usuario sin grupo no la ve

#### Scenario: El nombre usa el espacio libre (TK-09, criterio 18)

- **GIVEN** la fuente DejaVu Sans y la sesión de "operador.demo"
- **WHEN** la ventana mide 1400 px
- **THEN** el nombre se ve completo
- **AND** con un nombre de 40 caracteres, la barra sigue en una línea a 1200 px

### Requirement: Pantallas de Movimientos accesibles y para el celular

Cada campo de los formularios y del historial DEBE (MUST) tener su `<label>`; los campos con error, `aria-invalid` y el texto del error. A 390 × 844 NO DEBE (MUST NOT) haber desplazamiento horizontal en los formularios, el historial ni Existencias con las acciones, y cada control DEBE (MUST) medir al menos 44 px. NO DEBE (MUST NOT) haber JavaScript ni estilos en línea.

#### Scenario: Celular sin desplazamiento horizontal (TK-04, criterio 12)

- **GIVEN** un viewport de 390 × 844 y la sesión de "operador.demo"
- **WHEN** abro el formulario de Entrada, el historial y Existencias con las acciones visibles
- **THEN** no hay desplazamiento horizontal
- **AND** cada control mide al menos 44 px de alto

#### Scenario: Etiquetas y sin JavaScript en línea (TK-04, descripción técnica 8)

- **WHEN** se abren los 3 formularios
- **THEN** cada campo tiene su `<label for>`
- **AND** no hay `<script>` sin `src` ni atributos `on...=`
- **AND** en el navegador no hay errores de JavaScript ni violaciones de la CSP

### Requirement: Ninguna pantalla del inventario se guarda en el navegador

Toda respuesta de las pantallas del inventario (Existencias, los 3 formularios, el historial y la corrección), también su redirección al login, DEBE (MUST) llevar `Cache-Control` con `no-store` y `Vary` con `HX-Request` y `HX-History-Restore-Request` (punto de integración 16).

#### Scenario: Sin caché en las 6 pantallas (TK-04, criterio 13)

- **WHEN** "operador.demo" abre Existencias, Entrada, Transferencia, Baja, el historial y la corrección de #24
- **THEN** cada respuesta es `200` y trae `no-store` y `Vary` con `HX-Request` y `HX-History-Restore-Request`

#### Scenario: Tampoco la redirección al login (TK-04, criterio 13)

- **WHEN** un visitante sin sesión abre cualquiera de esas 6 pantallas
- **THEN** la respuesta es `302` al login y trae `no-store`

### Requirement: Integración del formulario, el servicio, la base y la pantalla

Lo que se registra en los formularios DEBE (MUST) verse en la consulta de Existencias, con los permisos de `app_user`, y la conciliación DEBE (MUST) quedar vacía después de cualquier secuencia de formularios (readme.md, sección 6, prueba de integración, escenarios 6 y 7).

#### Scenario: Entrada y corrección desde las pantallas (integración; TK-04, criterio 15)

- **WHEN** "operador.demo" registra desde el formulario una entrada de 30 Eutirox para Carmen y después la corrige desde el historial
- **THEN** la pantalla de Existencias muestra Eutirox 63 y después 33 para Carmen
- **AND** `v_conciliacion_existencia` queda vacía

#### Scenario: Una baja rechazada en el formulario no cambia nada (integración)

- **WHEN** "operador.demo" intenta dar de baja desde el formulario 5 Atorvastatina de María
- **THEN** el formulario responde con el error
- **AND** la pantalla de Existencias sigue mostrando Atorvastatina 1 para María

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

### Requirement: Origen de la Entrada obligatorio

"Quién lo entregó" DEBE (MUST) llegar sin opción elegida de antemano y ser obligatorio: sin elegir Familiar, Hogar u Otro, el formulario DEBE (MUST) marcarlo con "Este campo es obligatorio." y no registrar nada.

#### Scenario: Entrada sin origen (revisión adversarial de TK-04, M1)

- **WHEN** abro el formulario de Entrada
- **THEN** "Quién lo entregó" no tiene ninguna opción elegida
- **AND** si guardo sin elegirla, el campo muestra "Este campo es obligatorio." y no se crea ningún Movimiento

### Requirement: Saltos de línea en la nota

Cada salto de línea de la "Nota" DEBE (MUST) contar como 1 carácter, igual que el límite del navegador, y guardarse como `\n`.

#### Scenario: Nota de 1000 caracteres con saltos de línea (revisión adversarial de TK-04, M3)

- **WHEN** se envía una nota de 1000 caracteres que incluye saltos de línea enviados como `\r\n`
- **THEN** el Movimiento se registra y su nota guarda cada salto como `\n`, con 1000 caracteres

### Requirement: Controles de 44 px en la paginación y la corrección

Los enlaces de la paginación del historial y de Existencias, y los botones de la pantalla de corrección ("Confirmar corrección", "Cancelar" y "Volver al historial"), DEBEN (MUST) medir al menos 44 px de alto.

#### Scenario: Paginación y corrección en el celular (revisión adversarial de TK-04, M5)

- **GIVEN** un viewport de 390 × 844 y una Entidad con más de 20 movimientos
- **WHEN** abro su historial y la corrección de uno de sus movimientos
- **THEN** los enlaces de la paginación y los botones de la corrección miden al menos 44 px de alto

### Requirement: Error de la corrección con el estado actual

Si el servicio rechaza una corrección enviada con HTMX, la pantalla DEBE (MUST) volver a dibujar el efecto y el formulario con el estado actual del Movimiento: si ya tiene una corrección, DEBE (MUST) decir "Este movimiento ya fue corregido." sin "Se registrará…" ni el botón "Confirmar corrección". Con HTMX, guardar DEBE (MUST) responder `HX-Redirect`.

#### Scenario: Otro usuario corrigió antes (revisión adversarial de TK-04, M6)

- **GIVEN** la confirmación de la corrección de una Entrada abierta en el navegador
- **WHEN** otro usuario la corrige primero y yo pulso "Confirmar corrección" (por HTMX)
- **THEN** la pantalla muestra "Este movimiento ya fue corregido." sin el texto "Se registrará…" ni el botón "Confirmar corrección"
- **AND** no se crea ningún Movimiento

#### Scenario: Corrección por HTMX (revisión adversarial de TK-04, M6)

- **WHEN** confirmo por HTMX la corrección de una Entrada que se puede corregir
- **THEN** la respuesta es `200` con `HX-Redirect` al historial de la Entidad

### Requirement: Errores anunciados y con el foco

Cada campo con error DEBE (MUST) llevar `aria-describedby` hacia el texto de su error, con `role="alert"`, y el primero con error DEBE (MUST) recibir el foco, también por HTMX, sin JavaScript propio. Un error general (sin campo) DEBE (MUST) ir arriba del formulario con `role="alert"` y `tabindex="-1"`, y recibir el foco si no hay error de campo; lo mismo los 2 avisos de la corrección que impiden corregir.

#### Scenario: El error se anuncia y el foco va al campo (revisión adversarial de TK-04, M7)

- **WHEN** el servicio rechaza una Baja de 5 Atorvastatina de María
- **THEN** "Cantidad" lleva `aria-describedby` con el `id` del texto "Existencia insuficiente: hay 1 dosis disponible.", que tiene `role="alert"`
- **AND** en el navegador, el foco queda en "Cantidad"

#### Scenario: El error general recibe el foco (revisión acotada de `e9fe4eb`, menor 2)

- **WHEN** corrijo una entrada que ya se consumió y el servicio la rechaza
- **THEN** su mensaje aparece arriba del formulario con `role="alert"`, `tabindex="-1"` y `autofocus`
- **AND** el campo "Nota" no lleva `autofocus`
- **AND** en el navegador, el foco queda en el aviso

#### Scenario: El aviso de "ya corregido" recibe el foco (revisión acotada de `e9fe4eb`, menor 2)

- **WHEN** abro la confirmación de la corrección del Movimiento 22, que ya fue corregido
- **THEN** el aviso "Este movimiento ya fue corregido." lleva `role="alert"`, `tabindex="-1"` y `autofocus`

#### Scenario: Errores generales y de campo (TK-07, descripción técnica 6)

- **WHEN** un formulario tiene solo un error general
- **THEN** el aviso general recibe el foco
- **AND** si además hay un error de campo, el foco va al primer campo con error, y el aviso no lleva `autofocus`

### Requirement: Mensajes de éxito fuera de las cookies

Los mensajes de éxito, que llevan el nombre del Residente y del Medicamento, DEBEN (MUST) guardarse en la sesión y NO DEBEN (MUST NOT) viajar en una cookie.

#### Scenario: Sin cookie de mensajes (revisión adversarial de TK-04, M8)

- **WHEN** registro una Entrada
- **THEN** la respuesta no pone la cookie `messages`
- **AND** el historial muestra el mensaje de éxito

### Requirement: Filtro de Medicamento inválido en el historial

Un Medicamento inválido en el filtro del historial DEBE (MUST) ignorarse, conservando la Entidad elegida.

#### Scenario: Medicamento inválido (revisión adversarial de TK-04, N1)

- **WHEN** abro `/inventario/movimientos/?entidad=101&medicamento=abc`
- **THEN** veo los 7 movimientos de María, sin "Elige un residente o el Hogar para ver sus movimientos."

### Requirement: Doble clic en una Entrada

Un doble clic en "Guardar" de una Entrada DEBE (MUST) registrar un solo Movimiento, como en la Baja.

#### Scenario: Doble clic al guardar una Entrada (HU-01; revisión adversarial de TK-04, N3)

- **WHEN** pulso "Guardar" dos veces seguidas en una entrada de 1 Eutirox para Carmen
- **THEN** solo se registra un movimiento

### Requirement: Entrada solo para entidades activas en Existencias

En la consulta de Existencias, la acción "Entrada" DEBE (MUST) aparecer solo en los renglones de una Entidad activa; "Historial", "Transferir" y "Baja" siguen en todos.

#### Scenario: Residente egresado sin Entrada (revisión adversarial de TK-04, N5)

- **GIVEN** que José Luis Ramírez Ortega egresó
- **WHEN** "operador.demo" abre las Existencias de José Luis
- **THEN** sus renglones ofrecen "Historial", "Transferir" y "Baja", y no "Entrada"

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

### Requirement: Los POST comprueban el token CSRF

Cada `POST` de las pantallas (los 3 formularios de Movimientos, la corrección, iniciar un conteo, la captura, agregar y el cierre) DEBE (MUST) rechazar con `403` una petición sin el token CSRF, y aceptar la que trae el token que dibuja su propio formulario.

#### Scenario: CSRF real en los 8 POST (TK-04, *nit* 6; TK-07, criterio de aceptación 16)

- **GIVEN** un cliente que sí comprueba el CSRF, con la sesión de "operador.demo"
- **WHEN** envía cada uno de los 8 `POST` sin token
- **THEN** la respuesta es `403`
- **AND** con el token leído del `<form>` de su página, la respuesta es la normal (`200` o `302`)

### Requirement: Mensajes de error en rojo

Los mensajes de error que una pantalla deja para la siguiente (por ejemplo, el de un conteo que otro usuario cerró) DEBEN (MUST) mostrarse en rojo y con `role="alert"`; los demás mensajes siguen con `role="status"`.

#### Scenario: El mensaje del conteo cerrado (TK-07, revisión de `f064942`, m9)

- **GIVEN** que otro usuario cerró el conteo 2
- **WHEN** capturo un renglón y la pantalla me lleva al detalle
- **THEN** el mensaje "El conteo #2 está cerrado y ya no se puede modificar." va en rojo (`alert-danger`) y con `role="alert"`
