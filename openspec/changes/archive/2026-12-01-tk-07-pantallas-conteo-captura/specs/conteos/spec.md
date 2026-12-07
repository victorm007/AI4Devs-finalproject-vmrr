## ADDED Requirements

### Requirement: Pantalla para iniciar un conteo

La pantalla DEBE (MUST) iniciar un conteo `EN_PROCESO` de una Entidad (el Hogar o cualquier residente, los egresados marcados) para un período, con una nota opcional de hasta 1000 caracteres, y llevar a su detalle (*Post/Redirect/Get*; con HTMX, `HX-Redirect`). Por omisión, el período va del 1 del mes a hoy, y `?entidad=` elige la Entidad. Cada error del servicio DEBE (MUST) ir a su campo o, si no tiene, al aviso general.

#### Scenario: Iniciar un conteo (HU-03)

- **GIVEN** que inicié sesión como "operador.demo"
- **WHEN** inicio un conteo de Carmen Torres Vega del 1 al 31 de octubre de 2026
- **THEN** el conteo queda EN_PROCESO
- **AND** veo Eutirox, Exelon y Paracetamol como pendientes de contar, sin lo registrado
- **AND** veo el mensaje "Conteo #3 iniciado: Carmen Torres Vega, del 1 al 31 de octubre de 2026."

#### Scenario: Un segundo conteo de la misma entidad (HU-03)

- **GIVEN** que el conteo 2 del Hogar está EN_PROCESO
- **WHEN** intento iniciar otro conteo del Hogar
- **THEN** veo el mensaje "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro." en el aviso general, con el foco
- **AND** el aviso ofrece abrir el conteo 2
- **AND** no se crea el conteo

#### Scenario: Período inválido (HU-03)

- **WHEN** intento iniciar un conteo del 31 al 1 de octubre de 2026
- **THEN** veo el mensaje "La fecha de fin no puede ser anterior a la de inicio." en "Hasta" y no se crea el conteo

#### Scenario: Contar a un residente egresado (HU-03)

- **GIVEN** que José Luis Ramírez Ortega egresó y conserva 32 dosis de Cozaar
- **WHEN** inicio un conteo de José Luis
- **THEN** el conteo se crea y lista Cozaar, Donepezilo y Losartán como pendientes
- **AND** en la lista de Entidades aparece como "José Luis Ramírez Ortega (egresado)"

#### Scenario: Iniciar prellenado (TK-07, descripción técnica 3)

- **WHEN** abro iniciar con `?entidad=101`
- **THEN** María está elegida
- **AND** sin parámetros, el período va del 1 del mes en curso a hoy

#### Scenario: Iniciar con HTMX (TK-07, criterios de calidad)

- **WHEN** inicio un conteo con la cabecera `HX-Request` y un error
- **THEN** la respuesta es solo el formulario de iniciar
- **AND** si se guarda, la respuesta es `HX-Redirect` al detalle del conteo nuevo

#### Scenario: Fechas y nota del conteo (TK-07, pendiente 11 de la guía)

- **WHEN** inicio un conteo sin fechas, con "2026-02-30", con una nota de 1001 caracteres o con un carácter nulo en la nota
- **THEN** el formulario lo rechaza y no se crea el conteo
- **AND** una nota de 1000 caracteres sí se acepta

### Requirement: Captura a ciegas al salir del campo

Con el conteo `EN_PROCESO` y los permisos de captura, cada renglón DEBE (MUST) tener un campo "Contadas" que se guarda al salir de él, sin recargar la página y sin perder el foco ni la última cifra escrita (ADR-0028: sin PRG). La cantidad DEBE (MUST) ser 0 o mayor, con dígitos ASCII y hasta 2 decimales. Al guardar, el renglón muestra lo registrado y la diferencia; un error queda en el campo, con el foco, y no guarda nada.

#### Scenario: Capturar un renglón que cuadra (HU-03)

- **WHEN** capturo 20 dosis de Losartán
- **THEN** el renglón muestra 20 registradas y diferencia 0 ("0 · Cuadra")
- **AND** con HTMX, la respuesta es solo el resultado del renglón, sin el campo, y lleva `no-store`

#### Scenario: 18 contra 20 (sección 2.6)

- **WHEN** capturo 18 dosis de Losartán, con 20 registradas
- **THEN** el renglón muestra "−2 · Faltante"

#### Scenario: Recapturar un renglón (HU-03)

- **GIVEN** que en el conteo 2 Omeprazol tiene 58 contadas contra 59 registradas
- **WHEN** lo recapturo con 59
- **THEN** el renglón muestra 59 registradas y diferencia 0
- **AND** la foto del saldo es la del momento de la recaptura, en el mismo renglón

#### Scenario: El campo trae lo contado (revisión de `d63a608`, menor 1)

- **WHEN** "operador.demo" abre el conteo 2
- **THEN** el campo de Omeprazol trae 58, y los de Losartán y Tempra están vacíos

#### Scenario: Cantidad contada inválida (HU-03)

- **WHEN** capturo −1 dosis de Losartán
- **THEN** el campo muestra "La cantidad debe ser 0 o mayor." con el foco, y el renglón no se guarda
- **AND** una cantidad de 0.5 dosis sí se acepta, y también 0

#### Scenario: Formato estricto de la cantidad contada (TK-07, pendiente 8 de la guía)

- **WHEN** capturo "1_0", "1e2", "١٠", "1.234", "abc", "5 5" o "123456789"
- **THEN** el campo dice "Escribe la cantidad con números y máximo 2 decimales (por ejemplo, 0.5)." y no se guarda nada

#### Scenario: Sin recargar y sin perder el foco (HU-03, requisito no funcional)

- **GIVEN** el conteo 2 abierto en el navegador
- **WHEN** escribo 18 en Losartán y salgo del campo con Tab
- **THEN** el renglón muestra 20 registradas y "−2 · Faltante" sin recargar la página
- **AND** el foco queda en "Guardar" de ese renglón, y el siguiente Tab lleva a "Registrar baja" del mismo renglón

#### Scenario: 2 cambios rápidos guardan el último (TK-07, criterio de aceptación 5)

- **WHEN** escribo 18, salgo del campo y escribo 19 antes de que llegue la respuesta
- **THEN** la base guarda 19, el campo muestra 19 y el renglón "−1 · Faltante"

#### Scenario: La captura correcta después de un error (TK-07, guía 0.3)

- **GIVEN** que capturé −1 en Losartán y el campo muestra el error
- **WHEN** capturo 20
- **THEN** el campo vuelve sin el error y el renglón muestra "0 · Cuadra"
- **AND** lo que muestra el campo coincide con lo que guardó la base, aunque cambie la cifra mientras viaja la respuesta

#### Scenario: Lo capturado no se pierde (HU-03, requisito no funcional)

- **GIVEN** que capturé 18 Losartán
- **WHEN** cierro la página y abro el conteo de nuevo
- **THEN** el conteo sigue "En proceso", el campo de Losartán muestra 18 y el renglón "−2 · Faltante"

#### Scenario: Captura sin JavaScript (TK-07, descripción técnica 3)

- **WHEN** capturo 20 Losartán sin la cabecera `HX-Request`
- **THEN** la respuesta es `302` a `/conteos/2/#renglon-2`
- **AND** con un error, es la página completa con el renglón y el error

#### Scenario: Un GET a la captura (TK-07, descripción técnica 3)

- **WHEN** abro `/conteos/2/renglones/` con `GET`
- **THEN** la respuesta es `302` a `/conteos/2/`

#### Scenario: Capturar en un conteo que otro cerró (TK-07, descripción técnica 3)

- **GIVEN** que otro usuario cerró el conteo 2
- **WHEN** capturo un renglón con HTMX
- **THEN** la respuesta es `HX-Redirect` al detalle, que muestra en rojo "El conteo #2 está cerrado y ya no se puede modificar." y ningún campo
- **AND** un formato inválido en el conteo cerrado tampoco dibuja el campo

#### Scenario: Dado de baja con saldo 0 (TK-07, decisión 2)

- **GIVEN** Tempra dado de baja del catálogo, con saldo 0 del Hogar
- **WHEN** abro el conteo 2
- **THEN** Tempra sigue como pendiente, con "Dado de baja"
- **AND** se captura con 0

### Requirement: Agregar un Medicamento al conteo

Con el conteo `EN_PROCESO` y los permisos de captura, el detalle DEBE (MUST) permitir agregar un Medicamento activo que no está en el conteo, con su cantidad contada y registrado 0, y volver al detalle (*Post/Redirect/Get*). Con HTMX, `HX-Redirect` DEBE (MUST) ir al detalle sin ancla, para que la página se recargue con el renglón nuevo y el mensaje. En un conteo cerrado no se ofrece.

#### Scenario: Agregar un medicamento que no está registrado (HU-03)

- **GIVEN** un conteo de Carmen en proceso
- **WHEN** agrego Ventolin con 2 dosis contadas
- **THEN** el renglón muestra 0 registradas y diferencia +2, resaltada como sobrante ("+2 · Sobrante")
- **AND** sin HTMX, la respuesta es `302` al detalle con `#renglon-13`

#### Scenario: Agregar con HTMX recarga el detalle (revisión de `5e7d800`, M-A)

- **WHEN** agrego Ventolin con la cabecera `HX-Request`
- **THEN** la respuesta es `HX-Redirect` exactamente a `/conteos/N/`, sin `#`
- **AND** un error responde solo el formulario de agregar

#### Scenario: Solo se ofrece lo que no está en el conteo (TK-07, descripción técnica 2)

- **WHEN** abro el conteo 2
- **THEN** agregar no ofrece Paracetamol, Omeprazol, Aspirina Protect, Losartán, Tempra ni los dados de baja
- **AND** sí ofrece Ventolin

#### Scenario: Agregar en un conteo cerrado (revisión de `f064942`, m10)

- **WHEN** abro agregar del conteo 1, cerrado
- **THEN** la respuesta es `302` al detalle, con el mensaje del conteo cerrado

### Requirement: Resolver una diferencia desde el renglón

Con `inventario.add_movimiento`, un renglón con faltante DEBE (MUST) ofrecer "Registrar baja", y uno con sobrante, "Registrar entrada" si la Entidad y el Medicamento están activos. Abren el formulario de TK-04 llenado con la Entidad, el Medicamento, la cantidad y la nota "Diferencia del conteo #N" (la entrada, con origen `OTRO` y "Conteo físico #N"), y "Cancelar" vuelve al conteo. Si ya hay un Movimiento sin corregir con esa nota, el renglón dice "Ya registrado".

#### Scenario: Resolver una diferencia (HU-03)

- **GIVEN** un conteo con Omeprazol −1
- **WHEN** elijo "Registrar baja" en ese renglón
- **THEN** se abre el formulario de baja de HU-01 con el Hogar, Omeprazol y 1 dosis ya llenados
- **AND** "Cancelar" vuelve a `/conteos/2/`
- **AND** al guardarlo con motivo MERMA el saldo de Omeprazol del Hogar queda en 58
- **AND** la nota del movimiento dice "Diferencia del conteo #2"
- **AND** el renglón del conteo conserva 59 registradas y diferencia −1

#### Scenario: Resolver un sobrante (HU-03, mecánica, paso 4)

- **GIVEN** un renglón de Ventolin con +2 en un conteo de Carmen
- **THEN** ofrece "Registrar entrada" con origen `OTRO` y "Conteo físico #N" como quien la entregó
- **AND** para un residente egresado, o un Medicamento dado de baja, no la ofrece

#### Scenario: Ya registrado (revisiones de `f064942`, m7, y de `5e7d800`, m4)

- **GIVEN** una baja de 1 Omeprazol del Hogar con la nota "Diferencia del conteo #2"
- **WHEN** abro el conteo 2
- **THEN** el renglón dice "Ya registrado: #29" y sigue ofreciendo "Registrar baja"
- **AND** después de corregir la 29, ya no dice "Ya registrado"

#### Scenario: Sin permiso de registrar (HU-03, "Usuario de solo lectura")

- **WHEN** "consulta.demo" abre el conteo 2
- **THEN** no ve "Registrar baja"

### Requirement: Confirmación del cierre

Cerrar un conteo DEBE (MUST) pedir confirmación, que lista lo contado con su cifra y su diferencia, lo que queda sin contar y que las Existencias no cambian. Al confirmar, el conteo queda `CERRADO` con su fecha y hora y sin campos, "Agregar" ni "Cerrar conteo" (*Post/Redirect/Get*). Los errores del servicio DEBEN (MUST) ir al aviso general, con el foco; un conteo ya cerrado lo dice, sin formulario.

#### Scenario: Cerrar el conteo (HU-03)

- **GIVEN** que ya capturé los renglones del conteo 2
- **WHEN** lo cierro
- **THEN** la confirmación lista lo contado con su cifra ("Omeprazol 20 mg: 58") y lo que queda sin contar
- **AND** el conteo queda CERRADO con la fecha y hora de cierre
- **AND** ya no puedo capturar ni modificar renglones
- **AND** las existencias del Hogar no cambian

#### Scenario: Cerrar sin renglones (HU-03)

- **GIVEN** un conteo nuevo sin renglones capturados
- **WHEN** intento cerrarlo
- **THEN** veo el mensaje "Captura al menos un medicamento antes de cerrar el conteo." en el aviso general, con el foco
- **AND** el conteo sigue EN_PROCESO

#### Scenario: Cerrar 2 veces (TK-07, descripción técnica 3)

- **WHEN** envío el cierre de un conteo que ya está cerrado
- **THEN** veo "El conteo #2 ya está cerrado." sin formulario

#### Scenario: Cerrar sin salir del campo (revisión de `f064942`, m5)

- **WHEN** escribo 20 en Losartán y pulso "Cerrar conteo" sin salir del campo
- **THEN** la confirmación muestra Losartán entre lo contado (con 20) o entre lo que queda sin contar, nunca en ninguna

### Requirement: Acceso a las pantallas de escritura del conteo

Iniciar DEBE (MUST) exigir `conteos.add_conteofisico`; capturar y agregar, `conteos.add_detalleconteo` y `conteos.change_detalleconteo`; cerrar, `conteos.change_conteofisico`. Sin permiso, `403` sin cambios, comprobado antes de buscar el conteo; con permiso, un conteo inexistente da `404`. Sin sesión, redirigen al login, y con HTMX, `HX-Redirect`. Las pantallas solo escriben con el servicio del conteo, una vez por petición (ADR-0011).

#### Scenario: Usuario de solo lectura (HU-03)

- **GIVEN** que inicié sesión como "consulta.demo"
- **THEN** puedo ver los conteos y sus diferencias, pero no iniciar, capturar ni cerrar
- **AND** un `POST` directo a iniciar, capturar, agregar o cerrar responde `403` y no cambia nada
- **AND** la lista no le ofrece "Iniciar conteo", y a "operador.demo" sí

#### Scenario: Sesión vencida durante la captura (ADR-0021)

- **WHEN** la sesión vence y capturo un renglón con HTMX
- **THEN** la respuesta es `HX-Redirect` al login con `next=/conteos/2/renglones/`
- **AND** después del login, ese `GET` lleva al detalle del conteo

#### Scenario: Permiso antes que el conteo (ADR-0021)

- **WHEN** "consulta.demo" abre el cierre de `/conteos/999/`
- **THEN** la respuesta es `403`
- **AND** para "operador.demo", la captura, agregar y el cierre de `/conteos/999/` responden `404`

### Requirement: Aviso cuando una captura no se guarda

Si la captura de un renglón falla por la red o responde `4xx` o `5xx`, la página DEBE (MUST) mostrar un aviso con `role="alert"` que nombra los renglones que no se guardaron, sin mover el foco, y que se queda hasta que cada uno se guarda. Los filtros en vivo y los formularios con *Post/Redirect/Get* no lo muestran. Sin JavaScript en línea (ADR-0002).

#### Scenario: Aviso de conexión (TK-07, criterio de aceptación 7)

- **WHEN** la captura de Losartán responde `500` y la de Tempra falla por la red
- **THEN** el aviso dice "No se guardó: Losartán 50 mg, Tempra 160 mg / 5 ml…" y el foco sigue donde estaba
- **AND** capturar otro renglón que sí se guarda no lo oculta
- **AND** guardar Losartán y Tempra de nuevo lo oculta, también si el `<form>` había vuelto con un error
- **AND** un filtro en vivo de la lista que responde `500` no lo muestra

### Requirement: Integración de las pantallas del conteo con el inventario

La captura y el cierre desde las pantallas del conteo, y la baja que resuelve su diferencia desde el renglón, DEBEN (MUST) dejar Existencias y `v_conciliacion_existencia` en orden: el conteo no ajusta (ADR-0015) y la baja sí (escenario 9 de la prueba de integración).

#### Scenario: El conteo se resuelve desde sus pantallas (readme, sección 6, prueba de integración, escenario 9)

- **GIVEN** la sesión de "operador.demo" y la base como `app_user`
- **WHEN** capturo 18 Losartán en el conteo 2 y lo cierro desde sus pantallas
- **THEN** Existencias sigue mostrando 20 Losartán del Hogar
- **AND** al guardar la baja de 2 que ofrece el renglón, con motivo MERMA, muestra 18
- **AND** el renglón conserva 20 registradas y −2, y `v_conciliacion_existencia` queda vacía

#### Scenario: Paso 6 del guion de demo (HU-03, definición de terminado)

- **GIVEN** el navegador con la sesión de "operador.demo"
- **WHEN** abro "Conteos" en el menú y el conteo 2, capturo 20 Losartán y 0 Tempra y lo cierro con la confirmación
- **THEN** el detalle queda "Cerrado" y sin campos

## MODIFIED Requirements

### Requirement: Pantalla de la lista de conteos

La lista de conteos DEBE (MUST) ir del período más reciente al más antiguo, con el número (enlace al detalle), la Entidad, el período en palabras, el estado, los renglones capturados, los que tienen diferencia y quién contó. DEBE (MUST) filtrarse en vivo por Entidad y estado (un filtro inválido se ignora), paginar de 20 y ser tabla en escritorio y tarjetas en el celular, sin N+1. Con `conteos.add_conteofisico`, DEBE (MUST) ofrecer "Iniciar conteo".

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

#### Scenario: Iniciar conteo desde la lista (TK-07, descripción técnica 3)

- **WHEN** "operador.demo" abre la lista
- **THEN** ve "Iniciar conteo", que lleva a iniciar
- **AND** con la lista filtrada por una Entidad, el enlace la lleva (`?entidad=101`)

### Requirement: Pantalla del detalle del conteo

El detalle DEBE (MUST) mostrar el número, la Entidad, el período, el estado, quién contó, la nota y, si está cerrado, su cierre. Cada renglón DEBE (MUST) tener una sola representación, una cuadrícula (ADR-0028); un pendiente NO DEBE (MUST NOT) mostrar lo registrado (conteo a ciegas), y un Medicamento inactivo lleva "Dado de baja". Los campos, "Agregar" y "Cerrar conteo" DEBEN (MUST) aparecer solo con el conteo `EN_PROCESO` y su permiso. Sin N+1.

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

- **WHEN** el conteo 2 tiene 5 renglones, después 6, con un pendiente más, y después 7, con un capturado más
- **THEN** las 3 respuestas hacen el mismo número de consultas

#### Scenario: Un Medicamento dado de baja (revisión de `db36a5b`, m2)

- **GIVEN** Tempra 160 mg / 5 ml dado de baja del catálogo, con saldo 0 del Hogar
- **WHEN** abro el conteo 2
- **THEN** su renglón sigue como pendiente y lleva la marca "Dado de baja"
- **AND** los demás renglones no la llevan

#### Scenario: Sin renglones, sin encabezados (revisión de `db36a5b`, n1)

- **GIVEN** un conteo sin renglones capturados ni pendientes
- **WHEN** lo abro
- **THEN** veo "No hay medicamentos registrados de esta entidad." y no la fila de encabezados

#### Scenario: Iniciar muestra los pendientes a ciegas (HU-03, "Iniciar un conteo")

- **GIVEN** un conteo nuevo de Carmen
- **WHEN** "operador.demo" lo abre
- **THEN** Eutirox, Exelon y Paracetamol están pendientes, cada uno con su campo y sin lo registrado ni la diferencia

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
- **THEN** el 28 muestra "05/10/2026 13:00", "#28 Baja" y "−1 dosis"

#### Scenario: Más Movimientos que el tope (revisión de `db36a5b`, m5)

- **GIVEN** un período con más Movimientos que el tope
- **WHEN** abro sus Movimientos del período
- **THEN** salen solo los más recientes, hasta el tope
- **AND** un aviso dice que se muestran los más recientes y que el resto está en el historial completo
- **AND** sin pasar del tope, el aviso no aparece

### Requirement: Ninguna pantalla del conteo se guarda en el navegador

Toda respuesta de la lista, el detalle, los Movimientos del período, iniciar, agregar, el cierre y la captura, también su redirección al login, DEBE (MUST) llevar `Cache-Control` con `no-store` y `Vary` con `HX-Request` y `HX-History-Restore-Request` (punto de integración 16).

#### Scenario: Sin caché en las pantallas del conteo (TK-07, pendiente 1)

- **WHEN** "operador.demo" abre la lista, el detalle del conteo 2 y los Movimientos del período de Omeprazol
- **THEN** cada respuesta es `200` y trae `no-store` y `Vary` con `HX-Request` y `HX-History-Restore-Request`
- **AND** también para "consulta.demo"
- **AND** sin sesión, cada una es `302` al login con `no-store`

#### Scenario: Sin caché en las pantallas que escriben (TK-07, pendiente 1)

- **WHEN** "operador.demo" abre iniciar, agregar y el cierre del conteo 2
- **THEN** cada respuesta es `200` y trae `no-store` y el mismo `Vary`
- **AND** sin sesión, cada una es `302` al login con `no-store`
- **AND** la respuesta HTMX de la captura también trae `no-store`

### Requirement: Pantallas del conteo accesibles y sin JavaScript en línea

Las pantallas del conteo NO DEBEN (MUST NOT) tener `<script>` sin `src`, atributos `on...=` ni `style=` (ADR-0002). Cada campo visible DEBE (MUST) tener su `<label for>`, y NO DEBE (MUST NOT) haber `id` repetidos. A 390 × 844 NO DEBE (MUST NOT) haber desplazamiento horizontal, y cada control DEBE (MUST) medir al menos 44 px de alto.

#### Scenario: Sin JavaScript en línea y con etiquetas (ADR-0002)

- **WHEN** se abren la lista, el detalle del conteo 2, los Movimientos del período, iniciar y el cierre
- **THEN** no hay `<script>` sin `src` ni atributos `on...=` ni `style=`
- **AND** cada campo visible tiene su `<label for>` y ningún `id` se repite

#### Scenario: El conteo en el celular (HU-03, requisito no funcional)

- **GIVEN** un viewport de 390 × 844 y la sesión de "operador.demo"
- **WHEN** abro la lista, el detalle del conteo 2, el cierre y los Movimientos del período
- **THEN** no hay desplazamiento horizontal
- **AND** cada campo y botón visible mide al menos 44 px, también "Cerrar conteo", "Volver a la lista", "Iniciar conteo" y "Volver al conteo"
- **AND** se ve "Registradas:"
