# conteos Specification

## Purpose
Guarda los conteos físicos de una Entidad por período, con la foto del saldo registrado en cada renglón y la diferencia calculada por la base; un conteo cerrado no se modifica y el conteo nunca ajusta Existencias.

## Requirements

### Requirement: Esquema de los conteos con los nombres del readme

Las tablas `conteo_fisico` y `detalle_conteo` DEBEN (MUST) tener las columnas, tipos, restricciones, índices y *triggers* de las secciones 3.1, 3.2 y 3.3 con sus nombres exactos: cantidades `numeric(10,2)` y `diferencia` generada y guardada (`cantidad_fisica − cantidad_sistema`).

#### Scenario: Restricciones, índices y triggers con sus nombres exactos (TK-01, criterio 5)

- **GIVEN** la base migrada
- **WHEN** se consulta la definición de `detalle_conteo` (`\d detalle_conteo`) y de `conteo_fisico`
- **THEN** `detalle_conteo` tiene `uq_detalle_conteo`, `ck_detalle_fisica`, `ck_detalle_sistema`, `ix_detalle_medicamento_conteo` (con `INCLUDE (cantidad_fisica, cantidad_sistema, diferencia)`), `ix_detalle_con_diferencia` (parcial, `diferencia <> 0`) y `tg_detalle_conteo_cerrado`
- **AND** `conteo_fisico` tiene `ck_conteo_periodo`, `ck_conteo_cierre`, `ix_conteo_entidad_periodo` (`entidad_id, periodo_fin DESC`), `uq_conteo_en_proceso` (único, `entidad_id`, parcial `estado = 'EN_PROCESO'`; TK-06) y `tg_conteo_cerrado`
- **AND** `diferencia` es `numeric(10,2)` generada y guardada

#### Scenario: Sin índices duplicados sobre las FK (TK-01, criterio 6)

- **GIVEN** la base migrada
- **WHEN** se listan los índices cuya primera columna es `detalle_conteo.conteo_id`, `detalle_conteo.medicamento_id` o `conteo_fisico.entidad_id`
- **THEN** son solo `uq_detalle_conteo`, los 2 índices `ix_detalle_*`, e `ix_conteo_entidad_periodo` con `uq_conteo_en_proceso` (TK-06), respectivamente

### Requirement: Período y cierre coherentes

Un conteo DEBE (MUST) tener `periodo_fin` mayor o igual que `periodo_inicio` (`ck_conteo_periodo`), y `cerrado_en` DEBE (MUST) estar presente si y solo si el conteo está `CERRADO` (`ck_conteo_cierre`).

#### Scenario: Período al revés (TK-01, prueba 3.3)

- **GIVEN** el dataset mock cargado
- **WHEN** se inserta un conteo con `periodo_fin` anterior a `periodo_inicio`
- **THEN** la base lo rechaza por `ck_conteo_periodo`

#### Scenario: Cerrar sin fecha de cierre (TK-01, prueba 3.3)

- **GIVEN** el conteo 2 del Hogar, `EN_PROCESO`
- **WHEN** se ejecuta `UPDATE conteo_fisico SET estado = 'CERRADO' WHERE id = 2` sin `cerrado_en`
- **THEN** la base lo rechaza por `ck_conteo_cierre`

### Requirement: Conteo cerrado inmutable

La base DEBE (MUST) rechazar cualquier cambio al encabezado de un conteo `CERRADO` y cualquier alta, cambio o baja de sus renglones, también si el cambio saca un renglón del conteo cerrado o lo mete en él (`tg_conteo_cerrado` y `tg_detalle_conteo_cerrado`).

#### Scenario: Cambiar el encabezado de un conteo cerrado (TK-01, prueba 3.3)

- **GIVEN** el conteo 1 de María, `CERRADO`
- **WHEN** se ejecuta `UPDATE conteo_fisico SET nota = 'x' WHERE id = 1`
- **THEN** la base lo rechaza con "está cerrado y no se puede modificar"

#### Scenario: Agregar un renglón a un conteo cerrado (TK-01, criterio 8)

- **GIVEN** el conteo 1 de María, `CERRADO`
- **WHEN** se inserta un renglón de Paracetamol en el conteo 1
- **THEN** la base lo rechaza con "El conteo 1 está cerrado"

#### Scenario: Borrar el encabezado de un conteo cerrado (revisión de TK-01, hallazgo 2)

- **GIVEN** el conteo 1 de María, `CERRADO`
- **WHEN** se ejecuta `DELETE FROM conteo_fisico WHERE id = 1`
- **THEN** la base lo rechaza con "está cerrado y no se puede modificar"

#### Scenario: Cambiar o borrar un renglón de un conteo cerrado (revisión de TK-01, hallazgo 2)

- **GIVEN** el conteo 1 de María, `CERRADO`, con su renglón de Metformina
- **WHEN** se cambia su `cantidad_fisica` o se borra el renglón
- **THEN** la base lo rechaza con "El conteo 1 está cerrado"

#### Scenario: Sacar un renglón de un conteo cerrado (revisión de TK-01, hallazgo 2)

- **GIVEN** el conteo 1 de María, `CERRADO`, y el conteo 2 del Hogar, `EN_PROCESO`
- **WHEN** se cambia el `conteo_id` del renglón de Metformina del conteo 1 al 2
- **THEN** la base lo rechaza con "El conteo 1 está cerrado"
- **AND** el renglón sigue en el conteo 1

#### Scenario: Meter un renglón en un conteo cerrado (revisión de TK-01, hallazgo 2)

- **GIVEN** el conteo 2 del Hogar, `EN_PROCESO`, con su renglón de Omeprazol, y el conteo 1, `CERRADO`
- **WHEN** se cambia el `conteo_id` de ese renglón al 1
- **THEN** la base lo rechaza con "El conteo 1 está cerrado"

### Requirement: Un renglón por Medicamento y diferencia calculada

Cada conteo DEBE (MUST) tener un solo renglón por Medicamento (`uq_detalle_conteo`), y `diferencia` DEBE (MUST) calcularla la base, sin que nadie la escriba.

#### Scenario: Segundo renglón del mismo Medicamento (TK-01, prueba 3.3)

- **GIVEN** el conteo 2 del Hogar con su renglón de Omeprazol
- **WHEN** se inserta otro renglón de Omeprazol en el conteo 2
- **THEN** la base lo rechaza por `uq_detalle_conteo`

#### Scenario: Diferencia del mock (TK-01, prueba 3.3)

- **GIVEN** el dataset mock cargado
- **WHEN** se consulta la diferencia de Omeprazol en el conteo 2
- **THEN** es -1.00 (58 contadas contra 59 registradas)

#### Scenario: Capturar un renglón pendiente (TK-01, prueba 3.3; readme, sección 2.6)

- **GIVEN** el conteo 2 del Hogar, con Losartán pendiente
- **WHEN** se captura Losartán con 18 dosis físicas y 20 registradas
- **THEN** la diferencia es -2

#### Scenario: Escribir la diferencia a mano (TK-01, criterio 8)

- **GIVEN** el dataset mock cargado
- **WHEN** se ejecuta `UPDATE detalle_conteo SET diferencia = 0`
- **THEN** la base lo rechaza porque `diferencia` es una columna generada

### Requirement: Conteos fuera del panel

`ConteoFisico` y `DetalleConteo` no DEBEN (MUST) estar registrados en `/admin/`.

#### Scenario: Los conteos no están en el panel (TK-01, descripción técnica 8)

- **GIVEN** el panel `/admin/` configurado
- **WHEN** se consulta si `ConteoFisico` o `DetalleConteo` están registrados
- **THEN** ninguno lo está

### Requirement: Migraciones reversibles de conteos

Las migraciones de `conteos` DEBEN (MUST) revertirse hasta `zero` sin errores y volver a aplicarse. Al revertir cada migración de `fn_detalle_conteo_cerrado`, la función DEBE (MUST) volver a la versión anterior.

#### Scenario: Revertir y volver a aplicar (TK-01, criterio 1)

- **GIVEN** la base migrada
- **WHEN** se ejecuta `migrate conteos zero` y después `migrate`
- **THEN** ambas terminan sin errores, y `conteo_fisico` y `detalle_conteo` desaparecen al revertir y vuelven al aplicar

#### Scenario: La función del conteo cerrado vuelve a su versión anterior (segunda revisión de TK-01, menor 1)

- **GIVEN** la base migrada
- **WHEN** se revierte `conteos` hasta `0004_fk_sin_indice`, después hasta `0002_triggers`, y se vuelve a migrar
- **THEN** con `0004`, `fn_detalle_conteo_cerrado` es la de `0003`: mira por separado el conteo de `OLD` y el de `NEW`, sin `FOR SHARE` ni `v_conteo`
- **AND** con `0002`, mira un solo conteo (la variable `v_conteo`), sin `FOR SHARE`
- **AND** al volver a migrar, mira por separado el conteo de `OLD` y el de `NEW`, con `FOR SHARE` en las 2 lecturas y sin `v_conteo`

#### Scenario: Revertir los permisos y el índice del conteo en proceso (TK-06, criterio 19)

- **GIVEN** la base migrada
- **WHEN** se ejecuta `migrate conteos 0005` y después `migrate`
- **THEN** al revertir desaparecen `uq_conteo_en_proceso` y los permisos de los grupos sobre los conteos, y al aplicar vuelven
- **AND** `makemigrations --check` no detecta cambios

### Requirement: Sin índice sobre el usuario del conteo

La FK `conteo_fisico.usuario_id` NO DEBE (MUST NOT) tener índice: ninguna consulta de la sección 3.3 filtra por ella (ADR-0018).

#### Scenario: La FK de usuario de conteo_fisico sin índice (segunda revisión de TK-01, bloqueante 1)

- **GIVEN** la base migrada
- **WHEN** se listan los índices cuya primera columna es `conteo_fisico.usuario_id`
- **THEN** no hay ninguno

### Requirement: Cierre y captura en paralelo

Un renglón capturado o borrado mientras otra transacción cierra el mismo conteo NO DEBE (MUST NOT) dejar un conteo cerrado con un renglón de más o de menos: el cierre espera al cambio del renglón, o el cambio espera al cierre y entonces la base lo rechaza. Las 2 transacciones corren como `app_user`.

#### Scenario: Cerrar un conteo mientras se captura un renglón (segunda revisión de TK-01, menor 5)

- **GIVEN** el conteo 2 del Hogar, `EN_PROCESO`, y una transacción que insertó en él un renglón sin confirmarlo
- **WHEN** otra transacción intenta cerrar el conteo 2
- **THEN** el cierre espera a que la primera termine: con `lock_timeout`, falla por tiempo de espera del bloqueo

#### Scenario: Capturar un renglón mientras se cierra el conteo (segunda revisión de TK-01, menor 5)

- **GIVEN** el conteo 2 del Hogar y una transacción que lo cerró sin confirmarlo
- **WHEN** otra transacción inserta un renglón en el conteo 2
- **THEN** la captura espera a que termine el cierre
- **AND** cuando el cierre se confirma, la base rechaza el renglón con "El conteo 2 está cerrado"

#### Scenario: Borrar un renglón mientras se cierra el conteo (tercera revisión de TK-01, menor 1)

- **GIVEN** el conteo 2 del Hogar, con su renglón de Omeprazol, y una transacción que lo cerró sin confirmarlo
- **WHEN** otra transacción borra ese renglón
- **THEN** el borrado espera a que termine el cierre
- **AND** cuando el cierre se confirma, la base rechaza el borrado con "El conteo 2 está cerrado" y el renglón sigue en el conteo

### Requirement: Iniciar un conteo

El servicio DEBE (MUST) iniciar un conteo `EN_PROCESO` de una Entidad para un período, sin crear renglones. La fecha de fin no DEBE (MUST) ser anterior a la de inicio (un período de un día vale), y las 2 fechas DEBEN (MUST) ser de calendario. Una Entidad inactiva (un residente egresado) sí se puede contar. La nota se guarda recortada, y vacía como `NULL`.

#### Scenario: Iniciar un conteo (HU-03; TK-06, criterio 1)

- **GIVEN** que inicié sesión como "operador.demo"
- **WHEN** inicio un conteo de Carmen Torres Vega del 1 al 31 de octubre de 2026
- **THEN** el conteo queda `EN_PROCESO`, con ese período, sin fecha de cierre y sin renglones guardados

#### Scenario: Período inválido (HU-03; TK-06, criterio 4)

- **GIVEN** el dataset mock cargado
- **WHEN** intento iniciar un conteo de Carmen del 31 al 1 de octubre de 2026
- **THEN** recibo el error de validación en `periodo_fin` con "La fecha de fin no puede ser anterior a la de inicio."
- **AND** no se crea el conteo

#### Scenario: Un período de un solo día (TK-06, criterio 4)

- **GIVEN** el dataset mock cargado
- **WHEN** inicio un conteo de Carmen del 15 al 15 de octubre de 2026
- **THEN** el conteo se crea

#### Scenario: Fechas que no son de calendario (TK-06, pruebas)

- **GIVEN** el dataset mock cargado
- **WHEN** inicio un conteo con una fecha vacía, escrita como texto o con hora
- **THEN** recibo el error de validación en el campo de esa fecha y no se crea el conteo

#### Scenario: Contar a un residente egresado (HU-03; TK-06, criterio 5)

- **GIVEN** que José Luis Ramírez Ortega egresó y conserva 32 dosis de Cozaar
- **WHEN** inicio un conteo de José Luis
- **THEN** el conteo se crea `EN_PROCESO`

#### Scenario: La nota se recorta (TK-06, pruebas)

- **GIVEN** el dataset mock cargado
- **WHEN** inicio un conteo con la nota "  Corte quincenal  ", y otro con una nota solo de espacios
- **THEN** la primera se guarda como "Corte quincenal" y la segunda como `NULL`

### Requirement: Un solo conteo en proceso por Entidad

Una Entidad NO DEBE (MUST NOT) tener 2 conteos `EN_PROCESO`. El servicio lo valida antes y responde `CONTEO_EN_PROCESO` con el número del conteo abierto; la base lo impide con `uq_conteo_en_proceso`, también ante 2 inicios simultáneos, y ese rechazo DEBE (MUST) llegar al usuario como el mismo error. Un conteo cerrado no impide iniciar otro.

#### Scenario: Un segundo conteo de la misma Entidad (HU-03; TK-06, criterio 2)

- **GIVEN** que el conteo 2 del Hogar está `EN_PROCESO`
- **WHEN** intento iniciar otro conteo del Hogar
- **THEN** recibo `CONTEO_EN_PROCESO` con "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro." y el número del conteo abierto, 2
- **AND** no se crea el conteo

#### Scenario: El mensaje lleva el nombre del Residente (TK-06, criterio 2)

- **GIVEN** un conteo de Carmen `EN_PROCESO`
- **WHEN** intento iniciar otro conteo de Carmen
- **THEN** el mensaje es "Ya hay un conteo en proceso de Carmen Torres Vega (conteo #N). Ciérralo antes de iniciar otro.", con el número del abierto
- **AND** si el abierto ya no se encuentra, el mensaje sale sin el número

#### Scenario: Se puede iniciar otro tras cerrar el anterior (HU-03, reglas; TK-06, criterio 3)

- **GIVEN** que María solo tiene el conteo 1, `CERRADO`
- **WHEN** inicio un conteo de María, y otro del Hogar después de cerrar el conteo 2
- **THEN** los 2 se crean `EN_PROCESO`

#### Scenario: La base rechaza un segundo conteo en proceso (HU-03, definición de terminado; TK-06, criterio 2)

- **GIVEN** el conteo 2 del Hogar `EN_PROCESO`
- **WHEN** se inserta directamente otro conteo `EN_PROCESO` del Hogar
- **THEN** la base lo rechaza por `uq_conteo_en_proceso`
- **AND** un conteo del Hogar insertado ya `CERRADO` sí se guarda

#### Scenario: 2 inserciones en paralelo en la base (TK-06, pruebas)

- **GIVEN** una transacción que insertó un conteo `EN_PROCESO` de José Luis sin confirmarlo
- **WHEN** otra transacción inserta otro conteo `EN_PROCESO` de José Luis
- **THEN** la segunda espera a la primera y, cuando la primera se confirma, la base la rechaza por `uq_conteo_en_proceso`

#### Scenario: El rechazo de la base llega como CONTEO_EN_PROCESO (TK-06, criterio 2)

- **GIVEN** que otro usuario inició un conteo del Hogar entre la validación del servicio y el alta
- **WHEN** el alta choca con `uq_conteo_en_proceso`
- **THEN** recibo `CONTEO_EN_PROCESO` con el número del conteo abierto, no un `500`
- **AND** un error de otra restricción no se disfraza de `CONTEO_EN_PROCESO`

#### Scenario: 2 inicios simultáneos de la misma Entidad (TK-06, criterio 2)

- **GIVEN** Carmen sin conteos
- **WHEN** 2 usuarios inician a la vez un conteo de Carmen
- **THEN** uno se crea y el otro recibe `CONTEO_EN_PROCESO`
- **AND** Carmen queda con un solo conteo `EN_PROCESO`

#### Scenario: La búsqueda del conteo abierto usa uq_conteo_en_proceso (TK-06, pendiente de la guía)

- **GIVEN** el dataset mock cargado y los recorridos secuenciales desalentados
- **WHEN** se explica la consulta con la que el servicio busca el conteo abierto del Hogar
- **THEN** el plan usa `uq_conteo_en_proceso`

### Requirement: Capturar un renglón con la foto del saldo

Capturar DEBE (MUST) guardar la cantidad contada (0 o mayor, hasta 2 decimales) y la foto del saldo registrado de la Entidad en ese instante (0 si no tiene fila de ese medicamento); la base calcula la diferencia. Recapturar sobrescribe el mismo renglón y vuelve a tomar la foto. Un medicamento sin existencia de la Entidad solo se agrega si está activo. Capturar no cambia Existencias.

#### Scenario: Capturar un renglón que cuadra (HU-03; TK-06, criterio 7)

- **GIVEN** el conteo 2 del Hogar, con Losartán pendiente y 20 dosis registradas
- **WHEN** capturo 20 dosis de Losartán
- **THEN** el renglón muestra 20 registradas y diferencia 0

#### Scenario: Capturar un faltante (readme, sección 2.6; TK-06, criterio 7)

- **GIVEN** el conteo 2 del Hogar, con Losartán pendiente y 20 dosis registradas
- **WHEN** capturo 18 dosis de Losartán
- **THEN** la diferencia es −2

#### Scenario: Recapturar un renglón (HU-03; TK-06, criterio 8)

- **GIVEN** que en el conteo 2 Omeprazol tiene 58 contadas contra 59 registradas
- **WHEN** lo recapturo con 59
- **THEN** el renglón muestra 59 registradas y diferencia 0
- **AND** sigue siendo un solo renglón de Omeprazol en el conteo 2

#### Scenario: La recaptura vuelve a tomar la foto (HU-03; TK-06, criterio 8)

- **GIVEN** el conteo 2 con Omeprazol 58 contra 59, y una baja de 1 Omeprazol del Hogar registrada después
- **WHEN** recapturo Omeprazol con 58
- **THEN** el renglón muestra 58 registradas y diferencia 0: la foto es la del momento de la recaptura

#### Scenario: Agregar un medicamento que no está registrado (HU-03; TK-06, criterio 9)

- **GIVEN** un conteo de Carmen en proceso
- **WHEN** agrego Ventolin con 2 dosis contadas
- **THEN** el renglón muestra 0 registradas y diferencia +2
- **AND** Carmen sigue sin fila de saldo de Ventolin

#### Scenario: No se agrega un medicamento dado de baja (TK-06, descripción técnica 1)

- **GIVEN** un conteo de Carmen en proceso y Hyzaar dado de baja del catálogo, sin existencias
- **WHEN** intento agregar Hyzaar
- **THEN** recibo el error de validación en `medicamento` y no se guarda el renglón

#### Scenario: Cantidad contada inválida (HU-03; TK-06, criterio 10)

- **GIVEN** el conteo 2 del Hogar
- **WHEN** capturo −1, 0.555, un texto, `NaN`, un número de punto flotante, un booleano o 100000000 dosis de Losartán
- **THEN** recibo el error de validación en `cantidad_fisica` con su mensaje: "La cantidad debe ser 0 o mayor.", "La cantidad debe tener máximo 2 decimales.", "La cantidad debe ser un número." o "La cantidad no puede pasar de 99999999.99 dosis."
- **AND** el renglón no se guarda

#### Scenario: Cantidades válidas (HU-03; TK-06, criterio 10)

- **GIVEN** el conteo 2 del Hogar
- **WHEN** capturo 0.5, 0 o 12.25 dosis de Losartán, como texto, entero o decimal
- **THEN** el renglón se guarda con esa cantidad

### Requirement: Cerrar un conteo

Cerrar DEBE (MUST) dejar el conteo `CERRADO` con la fecha y hora de cierre que pone la base, si sigue `EN_PROCESO` y tiene al menos un renglón; no exige que las diferencias estén resueltas. Un conteo cerrado NO DEBE (MUST NOT) recibir capturas ni otro cierre: el servicio responde `CONTEO_CERRADO`, según el estado actual de la base, antes que el *trigger*.

#### Scenario: Cerrar el conteo (HU-03; TK-06, criterio 11)

- **GIVEN** que ya capturé todos los renglones del conteo 2
- **WHEN** lo cierro
- **THEN** el conteo queda `CERRADO` con la fecha y hora de cierre de la base
- **AND** las Existencias del Hogar no cambian
- **AND** capturar o volver a cerrarlo, también con la instancia leída antes del cierre, responde `CONTEO_CERRADO` con "El conteo #2 está cerrado y ya no se puede modificar."

#### Scenario: Cerrar sin renglones (HU-03; TK-06, criterio 12)

- **GIVEN** un conteo nuevo de Carmen sin renglones capturados
- **WHEN** intento cerrarlo
- **THEN** recibo `CONTEO_SIN_RENGLONES` con "Captura al menos un medicamento antes de cerrar el conteo."
- **AND** el conteo sigue `EN_PROCESO`

#### Scenario: Un conteo cerrado no se captura (HU-03; TK-06, criterio 13)

- **GIVEN** el conteo 1 de María, `CERRADO`
- **WHEN** intento capturar Metformina en él
- **THEN** recibo `CONTEO_CERRADO`, no el error del *trigger*

#### Scenario: Capturar con una instancia vieja (TK-06, criterio 11)

- **GIVEN** una pantalla que leyó el conteo 2 `EN_PROCESO`, y otro usuario que lo cerró después
- **WHEN** capturo un renglón con lo que leyó la pantalla
- **THEN** recibo `CONTEO_CERRADO`, no el error del *trigger*

### Requirement: Cierre y captura simultáneos del servicio

Una captura y un cierre del mismo conteo NO DEBEN (MUST NOT) cruzarse: el segundo espera al primero y decide con el estado ya confirmado. 2 cierres simultáneos dan uno bien y un `CONTEO_CERRADO`; una captura durante un cierre espera y recibe `CONTEO_CERRADO`; un cierre durante la captura del primer renglón espera y cierra con ese renglón. Corren como `app_user`.

#### Scenario: 2 cierres simultáneos (TK-06, criterio 17)

- **GIVEN** el conteo 2 del Hogar, `EN_PROCESO`
- **WHEN** 2 usuarios lo cierran a la vez
- **THEN** uno lo cierra y el otro recibe `CONTEO_CERRADO`

#### Scenario: La captura espera al cierre (TK-06, criterio 17)

- **GIVEN** el conteo 2 y otra transacción que lo cerró sin confirmarlo
- **WHEN** capturo Losartán en el conteo 2
- **THEN** la captura espera en el bloqueo de la fila del conteo
- **AND** cuando el cierre se confirma, recibo `CONTEO_CERRADO`

#### Scenario: El cierre espera al primer renglón (TK-06, criterio 17)

- **GIVEN** un conteo nuevo de Carmen y otra transacción que insertó su primer renglón sin confirmarlo
- **WHEN** cierro el conteo
- **THEN** el cierre espera en el bloqueo de la fila del conteo
- **AND** cuando el renglón se confirma, el conteo queda `CERRADO` con ese renglón

### Requirement: El conteo no ajusta Existencias

Ninguna operación del conteo DEBE (MUST) escribir en `existencia` ni en `movimiento`, ni registrar Movimientos (ADR-0015). Una diferencia se resuelve con un Movimiento de HU-01, y el renglón conserva su foto como evidencia.

#### Scenario: El conteo no escribe en el inventario (TK-06, criterio 18)

- **GIVEN** el dataset mock cargado
- **WHEN** inicio un conteo de Carmen, capturo 3 renglones y lo cierro
- **THEN** los saldos, su fecha de actualización y el número de Movimientos no cambian, y no se registró ningún Movimiento
- **AND** `v_conciliacion_existencia` queda vacía

#### Scenario: Resolver una diferencia (HU-03; TK-06, criterio 15)

- **GIVEN** el conteo 2 con Omeprazol −1
- **WHEN** registro una baja de 1 Omeprazol del Hogar con motivo `MERMA` y la nota "Diferencia del conteo #2"
- **THEN** el saldo de Omeprazol del Hogar queda en 58
- **AND** el renglón del conteo conserva 59 registradas y diferencia −1

#### Scenario: Del conteo a la baja que resuelve su diferencia (integración, escenario 8)

- **GIVEN** el conteo 2 del Hogar
- **WHEN** capturo 18 Losartán (20 registradas) y lo cierro, y después registro una baja de 2 con motivo `MERMA` y la nota "Diferencia del conteo #2"
- **THEN** al cerrar, la pantalla de Existencias sigue mostrando 20 en el Hogar, y tras la baja, 18
- **AND** el renglón conserva 20 registradas y diferencia −2, y `v_conciliacion_existencia` queda vacía

### Requirement: Eventos del conteo solo con identificadores

El servicio DEBE (MUST) registrar `conteo_iniciado`, `renglon_capturado` y `conteo_cerrado` al confirmarse la transacción, solo con identificadores, sin nombres de Residentes (LFPDPPP). Una transacción revertida no deja evento.

#### Scenario: Los eventos llevan solo identificadores (TK-06, descripción técnica 2)

- **GIVEN** el dataset mock cargado
- **WHEN** inicio, capturo y cierro un conteo de Carmen y las transacciones se confirman
- **THEN** salen `conteo_iniciado`, `renglon_capturado` y `conteo_cerrado` con sus ids
- **AND** ningún registro contiene "Carmen" ni "Torres"
- **AND** un inicio revertido no deja evento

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

### Requirement: Lista de conteos

La lista de conteos DEBE (MUST) ir del período más reciente al más antiguo (a igual fin, el más nuevo primero), filtrarse por Entidad y por estado, y traer en una consulta la Entidad, el usuario y cuántos renglones se capturaron y cuántos no cuadran.

#### Scenario: Lista de conteos (HU-03; TK-06, criterio 14)

- **WHEN** consulto la lista de conteos
- **THEN** sale primero el conteo 2 del Hogar y después el conteo 1 de María
- **AND** filtrada por María sale el 1, por `CERRADO` sale el 1, y del Hogar `CERRADO` no sale ninguno
- **AND** el conteo 2 trae 3 renglones y 1 con diferencia, y el conteo 1, 2 renglones y 1 con diferencia

#### Scenario: La lista desempata por id (TK-06, pruebas)

- **GIVEN** un conteo de Carmen y después uno de José Luis, con el mismo fin de período
- **WHEN** consulto la lista
- **THEN** el de José Luis sale antes que el de Carmen

#### Scenario: La lista sin N+1 (TK-06, pruebas)

- **WHEN** recorro la lista y leo la Entidad y el usuario de cada conteo
- **THEN** se hace una sola consulta

#### Scenario: Listar por Entidad usa su índice (TK-06, pruebas)

- **GIVEN** los recorridos secuenciales desalentados
- **WHEN** se explica la lista de conteos de María
- **THEN** el plan usa `ix_conteo_entidad_periodo`

### Requirement: La consulta 2b puede usar ix_detalle_con_diferencia

El predicado parcial de `ix_detalle_con_diferencia` DEBE (MUST) emparejarse con la consulta 2b de la sección 3.3 escrita de las 2 formas: `NOT (diferencia = 0)`, como la escribe Django, y `diferencia <> 0`, como la sección 3.3.

#### Scenario: La consulta 2b usa ix_detalle_con_diferencia (revisión de TK-01, hallazgo 8)

- **GIVEN** la base de pruebas sin `ix_detalle_medicamento_conteo`, con los recorridos secuenciales y los *nested loops* desalentados
- **WHEN** se explica la consulta 2b completa (con el `JOIN` a `conteo_fisico` y el `ORDER BY`) del Omeprazol (`medicamento_id = 5`), escrita como Django y como la sección 3.3
- **THEN** los 2 planes usan `ix_detalle_con_diferencia`

### Requirement: Pantalla de la lista de conteos

La lista de conteos DEBE (MUST) ir del período más reciente al más antiguo, con el número (enlace al detalle), la Entidad, el período en palabras, el estado, los renglones capturados, los que tienen diferencia y quién contó. DEBE (MUST) filtrarse en vivo por Entidad y estado (un filtro inválido se ignora), paginar de 20 y ser tabla en escritorio y tarjetas en el celular, sin N+1.

#### Scenario: Lista de conteos (HU-03)

- **WHEN** abro la lista de conteos
- **THEN** veo primero el conteo 2 del Hogar ("En proceso", "del 1 al 15 de octubre de 2026") y después el conteo 1 de María ("Cerrado", "del 1 al 30 de septiembre de 2026")
- **AND** puedo filtrarla por entidad y por estado

#### Scenario: Filtros de la lista (HU-03, "Lista de conteos")

- **WHEN** filtro la lista por María (`?entidad=101`)
- **THEN** solo sale el conteo 1
- **AND** con `?estado=EN_PROCESO` solo sale el conteo 2
- **AND** con `?entidad=abc` el filtro se ignora y salen los 2

#### Scenario: Filtros en vivo (TK-07, descripción técnica 3)

- **WHEN** la lista se pide con la cabecera `HX-Request`
- **THEN** la respuesta trae solo los resultados, sin `<html` ni el formulario de filtros
- **AND** con `HX-History-Restore-Request` responde la página completa

#### Scenario: La lista sin N+1 (TK-07, criterios de calidad)

- **WHEN** la lista muestra 2 conteos y después 4
- **THEN** las 2 respuestas hacen el mismo número de consultas

#### Scenario: Capturados y con diferencia (revisión de `db36a5b`, m2)

- **WHEN** abro la lista de conteos
- **THEN** el conteo 2 muestra 3 capturados y 1 con diferencia
- **AND** el conteo 1 muestra 2 capturados y 1 con diferencia

#### Scenario: Paginación de 20 (revisión de `db36a5b`, m2)

- **GIVEN** 21 conteos
- **WHEN** abro la lista
- **THEN** la primera página muestra 20 y la segunda, 1

### Requirement: Pantalla del detalle del conteo

El detalle DEBE (MUST) mostrar el número, la Entidad, el período, el estado, quién contó, la nota y, si está cerrado, su cierre. Cada renglón DEBE (MUST) tener una sola representación, una cuadrícula (ADR-0028); un pendiente NO DEBE (MUST NOT) mostrar lo registrado (conteo a ciegas), y un Medicamento inactivo lleva "Dado de baja". Hasta la parte 2 de TK-07, NO DEBE (MUST NOT) ofrecer campos, "Agregar" ni "Cerrar conteo". Sin N+1.

#### Scenario: Continuar un conteo en proceso y ver diferencias (HU-03)

- **GIVEN** que inicié sesión como "operador.demo"
- **AND** que el conteo 2 del Hogar (1 al 15 de octubre de 2026) está `EN_PROCESO`
- **WHEN** lo abro
- **THEN** veo Paracetamol y Aspirina Protect con diferencia 0 ("0 · Cuadra")
- **AND** Omeprazol con 58 contadas contra 59 registradas, diferencia −1, resaltada en rojo ("−1 · Faltante")
- **AND** Losartán y Tempra aparecen como pendientes de contar, sin lo registrado

#### Scenario: Consultar un conteo cerrado (HU-03)

- **WHEN** abro el conteo 1 de María (septiembre de 2026)
- **THEN** veo Metformina con diferencia 0 y Atorvastatina con 0 contadas contra 1 registrada, diferencia −1
- **AND** no hay opciones para editarlo: ni campos, ni "Agregar", ni "Cerrar conteo"
- **AND** veo la nota del conteo y "cerrado el 30 de septiembre de 2026 a las 21:30"

#### Scenario: El detalle sin N+1 (TK-07, criterios de calidad)

- **WHEN** el conteo 2 tiene 5 renglones y después 6, con un pendiente más
- **THEN** las 2 respuestas hacen el mismo número de consultas

#### Scenario: Un Medicamento dado de baja (revisión de `db36a5b`, m2)

- **GIVEN** Tempra 160 mg / 5 ml dado de baja del catálogo, con saldo 0 del Hogar
- **WHEN** abro el conteo 2
- **THEN** su renglón sigue como pendiente y lleva la marca "Dado de baja"
- **AND** los demás renglones no la llevan

#### Scenario: Sin renglones, sin encabezados (revisión de `db36a5b`, n1)

- **GIVEN** un conteo sin renglones capturados ni pendientes
- **WHEN** lo abro
- **THEN** veo "No hay medicamentos registrados de esta entidad." y no la fila de encabezados

### Requirement: Diferencias resaltadas con color y palabra

Cada renglón capturado DEBE (MUST) mostrar la diferencia con su signo (el menos es U+2212), una palabra ("Sobrante", "Faltante" o "Cuadra") y un color (amarillo, rojo o verde): la palabra sirve a quien no distingue el color y al conteo impreso (punto de integración 19). El período y el cierre DEBEN (MUST) escribirse en palabras, en la hora del hogar y sin depender del idioma activo.

#### Scenario: Diferencia con signo, palabra y color (TK-07, descripción técnica 4)

- **WHEN** un renglón tiene diferencia −1, +2 o 0
- **THEN** muestra "−1 · Faltante" en rojo, "+2 · Sobrante" en amarillo o "0 · Cuadra" en verde
- **AND** un pendiente no muestra ninguna de las 3 cosas

#### Scenario: Período y cierre en palabras (punto de integración 19)

- **WHEN** se muestra el conteo 2 y el conteo 1
- **THEN** sus períodos son "del 1 al 15 de octubre de 2026" y "del 1 al 30 de septiembre de 2026"
- **AND** el cierre del conteo 1 es "30 de septiembre de 2026 a las 21:30", en la hora del hogar
- **AND** un período entre meses es "del 25 de septiembre al 5 de octubre de 2026", entre años "del 15 de diciembre de 2026 al 15 de enero de 2027", y de un solo día "el 5 de octubre de 2026"

### Requirement: Movimientos del período de un renglón

Un renglón con diferencia DEBE (MUST) ofrecer "Movimientos del período" a quien tenga `inventario.view_movimiento`. La pantalla DEBE (MUST) listar, del más reciente al más antiguo y hasta 50, los Movimientos de la Entidad y el Medicamento dentro del período (hora del hogar), con la fecha, el número, el tipo, la cantidad con signo y el enlace al historial completo, y avisar si hay más de 50. Con HTMX DEBE (MUST) responder solo la lista.

#### Scenario: Revisar los movimientos del período (HU-03)

- **GIVEN** el conteo 2, con Omeprazol −1
- **WHEN** abro el detalle del renglón
- **THEN** veo los movimientos de Omeprazol del Hogar entre el 1 y el 15 de octubre de 2026: solo el 28, la rotura de 1 del 5 de octubre
- **AND** la entrada 2, del 1 de septiembre, no aparece
- **AND** con `HX-Request` la respuesta es solo la lista

#### Scenario: Sin recargar la página (HU-03, requisito no funcional)

- **GIVEN** el conteo 2 abierto en el navegador
- **WHEN** pulso "Movimientos del período" en Omeprazol
- **THEN** la rotura del 5 de octubre aparece debajo del renglón, sin recargar la página

#### Scenario: Fecha, tipo y cantidad de cada Movimiento (revisión de `db36a5b`, m2)

- **WHEN** abro los Movimientos del período de Omeprazol en el conteo 2
- **THEN** el 28 muestra "05/10/2026 13:00", "Baja" y "−1"

#### Scenario: Más Movimientos que el tope (revisión de `db36a5b`, m5)

- **GIVEN** un período con más Movimientos que el tope
- **WHEN** abro sus Movimientos del período
- **THEN** salen solo los más recientes, hasta el tope
- **AND** un aviso dice que se muestran los más recientes y que el resto está en el historial completo
- **AND** sin pasar del tope, el aviso no aparece

### Requirement: Acceso a las pantallas de consulta del conteo

La lista y el detalle DEBEN (MUST) exigir sesión y `conteos.view_conteofisico`, que tienen los 2 grupos. Los Movimientos del período DEBEN (MUST) exigir además `inventario.view_movimiento`. Sin sesión, DEBEN (MUST) redirigir al login, y con HTMX responder `HX-Redirect` al login. Un conteo o un Medicamento que no existe DEBE (MUST) responder `404`. Las pantallas NO DEBEN (MUST NOT) escribir en los conteos (ADR-0011).

#### Scenario: Usuario de solo lectura (HU-03)

- **GIVEN** que inicié sesión como "consulta.demo"
- **THEN** puedo ver la lista de conteos y el conteo 2 con sus diferencias ("−1 · Faltante")
- **AND** no veo campos de captura, "Iniciar conteo", "Cerrar conteo" ni "Registrar baja"

#### Scenario: Sin sesión (ADR-0021)

- **WHEN** un visitante sin sesión abre la lista de conteos
- **THEN** la respuesta es `302` al login
- **AND** con `HX-Request` es `HX-Redirect` al login

#### Scenario: Conteo o Medicamento inexistente (ADR-0021)

- **WHEN** "operador.demo" o "consulta.demo" abren `/conteos/999/` o `/conteos/999/movimientos/5/`
- **THEN** la respuesta es `404`
- **AND** `/conteos/2/movimientos/999/` también es `404`

#### Scenario: Permisos parciales (revisión de `db36a5b`, m1)

- **GIVEN** un usuario con `conteos.view_conteofisico` y sin `inventario.view_movimiento`
- **WHEN** abre el detalle del conteo 2 y los Movimientos del período de Omeprazol
- **THEN** el detalle responde `200` sin el enlace "Movimientos del período"
- **AND** los Movimientos del período responden `403`

#### Scenario: Sin grupo (revisión de `db36a5b`, m1; ADR-0021)

- **GIVEN** un usuario con sesión y sin grupo
- **WHEN** abre el detalle del conteo 2, sus Movimientos del período o `/conteos/999/`
- **THEN** cada respuesta es `403`: el permiso se comprueba antes de buscar el conteo

### Requirement: Ninguna pantalla del conteo se guarda en el navegador

Toda respuesta de la lista, el detalle y los Movimientos del período, también su redirección al login, DEBE (MUST) llevar `Cache-Control` con `no-store` y `Vary` con `HX-Request` y `HX-History-Restore-Request` (punto de integración 16).

#### Scenario: Sin caché en las pantallas del conteo (TK-07, pendiente 1)

- **WHEN** "operador.demo" abre la lista, el detalle del conteo 2 y los Movimientos del período de Omeprazol
- **THEN** cada respuesta es `200` y trae `no-store` y `Vary` con `HX-Request` y `HX-History-Restore-Request`
- **AND** también para "consulta.demo"
- **AND** sin sesión, cada una es `302` al login con `no-store`

### Requirement: Pantallas del conteo accesibles y sin JavaScript en línea

La lista, el detalle y los Movimientos del período NO DEBEN (MUST NOT) tener `<script>` sin `src`, atributos `on...=` ni `style=` (ADR-0002). Cada campo visible DEBE (MUST) tener su `<label for>`, y NO DEBE (MUST NOT) haber `id` repetidos en la página.

#### Scenario: Sin JavaScript en línea y con etiquetas (ADR-0002)

- **WHEN** se abren la lista, el detalle del conteo 2 y los Movimientos del período
- **THEN** no hay `<script>` sin `src` ni atributos `on...=` ni `style=`
- **AND** cada campo visible tiene su `<label for>` y ningún `id` se repite

### Requirement: Conteos en el menú

El menú DEBE (MUST) mostrar "Conteos", que lleva a la lista, a quien tenga `conteos.view_conteofisico`.

#### Scenario: Conteos en el menú (TK-07, descripción técnica 6)

- **WHEN** "operador.demo" o "consulta.demo" abren una pantalla
- **THEN** el menú muestra "Conteos", con el enlace a `/conteos/`
