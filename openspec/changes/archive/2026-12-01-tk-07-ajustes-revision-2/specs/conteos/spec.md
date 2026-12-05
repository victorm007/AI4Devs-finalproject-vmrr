## ADDED Requirements

### Requirement: Lo registrado contra la diferencia

Con `inventario.view_movimiento`, un renglón con diferencia y con Movimientos que la resuelven DEBE (MUST) mostrar la suma de sus cantidades contra la diferencia y cuánto falta o sobra ("Registrado: 33 de 32.5 dosis · 0.5 de más"), también en la confirmación del cierre. Se calcula al mostrar: la foto del renglón no cambia, y el renglón no se marca como resuelto (HU-03).

#### Scenario: Registrado de más (revisión manual de TK-07, 1.2 y 1.5)

- **GIVEN** un conteo de Carmen con Eutirox 0.5 contadas contra 33 registradas
- **WHEN** registro desde el renglón bajas de 32.5 y de 0.5 dosis
- **THEN** el renglón sigue diciendo "−32.5 · Faltante"
- **AND** dice "Registrado: 33 de 32.5 dosis · 0.5 de más"

#### Scenario: Registrado completo (revisión manual de TK-07)

- **GIVEN** el conteo 2, con Omeprazol −1, y una baja de 1 Omeprazol del Hogar con la nota del conteo
- **WHEN** abro el conteo 2
- **THEN** el renglón dice "Registrado: 1 de 1 dosis · completo"

#### Scenario: Falta por registrar (revisión manual de TK-07)

- **GIVEN** un renglón de Ventolin con +5 en un conteo de Carmen y una entrada de 2 Ventolin a Carmen con la nota del conteo
- **WHEN** abro el conteo
- **THEN** el renglón dice "Registrado: 2 de 5 dosis · faltan 3 por registrar"
- **AND** sin Movimientos que la resuelvan, el renglón no muestra esa línea

### Requirement: Guardar la resolución vuelve al conteo

"Registrar baja" y "Registrar entrada" del renglón DEBEN (MUST) llevar la ruta del conteo en `siguiente`, y al guardar, el formulario DEBE (MUST) volver al conteo con el mensaje de éxito (con HTMX, `HX-Redirect`). Supersede la decisión 1 de TK-07: lo pidió la revisión manual del 1 de diciembre de 2026.

#### Scenario: Volver al conteo al guardar (revisión manual de TK-07, 1.2)

- **GIVEN** el conteo 2, con Omeprazol −1
- **WHEN** elijo "Registrar baja" en ese renglón y la guardo con motivo MERMA
- **THEN** la respuesta es `302` a `/conteos/2/`
- **AND** el conteo muestra el mensaje "Baja registrada: …" y "Registrado: 1 de 1 dosis · completo"

## MODIFIED Requirements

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

#### Scenario: El servicio rechaza la captura en plena petición (revisión de `d54807e`, M1)

- **GIVEN** el conteo 2 en proceso cuando empieza la captura
- **WHEN** otro usuario lo cierra antes de que el servicio guarde el renglón
- **THEN** con HTMX, la respuesta es `HX-Redirect` al detalle, que muestra en rojo "El conteo #2 está cerrado y ya no se puede modificar."
- **AND** si el servicio rechaza la cantidad, el campo muestra su mensaje, con el foco, y no se guarda nada

#### Scenario: Una captura alterada (revisión de `d54807e`, M1)

- **WHEN** llega una captura con el Medicamento "abc", 999 o uno dado de baja del catálogo sin existencia de la Entidad
- **THEN** la respuesta es `400` y no se guarda ningún renglón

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

#### Scenario: El servicio rechaza el Medicamento (revisión de `d54807e`, M1)

- **WHEN** el Medicamento elegido se da de baja del catálogo entre el formulario y el guardado
- **THEN** el campo "Medicamento que no está en la lista" muestra "El medicamento está dado de baja del catálogo." y no se agrega nada

### Requirement: Resolver una diferencia desde el renglón

Con `inventario.add_movimiento`, un renglón con faltante DEBE (MUST) ofrecer "Registrar baja", y uno con sobrante, "Registrar entrada" si la Entidad y el Medicamento están activos, llenados con la Entidad, el Medicamento, la cantidad y la nota "Diferencia del conteo #N"; "Cancelar" vuelve al conteo. Con `inventario.view_movimiento`, "Ya registrado" DEBE (MUST) listar con su cantidad las bajas (faltante) o entradas (sobrante) de la Entidad con esa nota, desde el inicio del conteo y sin corregir.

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
- **THEN** el renglón dice "Ya registrado: #29 (1 dosis)" y sigue ofreciendo "Registrar baja"
- **AND** después de corregir la 29, ya no dice "Ya registrado"

#### Scenario: Sin permiso de registrar (HU-03, "Usuario de solo lectura")

- **WHEN** "consulta.demo" abre el conteo 2
- **THEN** no ve "Registrar baja"

#### Scenario: Ya registrado solo con lo que resuelve (revisión de `d54807e`, M3)

- **GIVEN** una transferencia de Omeprazol del Hogar a Carmen y una entrada de Omeprazol al Hogar, las 2 con la nota "Diferencia del conteo #2"
- **WHEN** abro el conteo 2, con Omeprazol −1
- **THEN** el renglón no dice "Ya registrado"
- **AND** una baja de 1 Omeprazol del Hogar con esa nota sí lo marca, con su cantidad

#### Scenario: Ya registrado sin permiso de ver Movimientos (revisión de `d54807e`, M3)

- **GIVEN** una baja de 1 Omeprazol del Hogar con la nota "Diferencia del conteo #2"
- **WHEN** abre el conteo 2 un usuario con `conteos.view_conteofisico` y sin `inventario.view_movimiento`
- **THEN** el renglón no dice "Ya registrado"

#### Scenario: Un Movimiento anterior al conteo no cuenta (revisión de `d54807e`, N3)

- **GIVEN** una baja del Hogar con la nota "Diferencia del conteo #3", registrada antes de iniciar el conteo 3
- **WHEN** abro el conteo 3
- **THEN** ningún renglón dice "Ya registrado"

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

#### Scenario: Permisos parciales de escritura (revisión de `d54807e`, M2)

- **GIVEN** un usuario con `conteos.view_conteofisico` y solo uno de `conteos.add_detalleconteo` o `conteos.change_detalleconteo`
- **WHEN** captura o agrega en el conteo 2
- **THEN** la respuesta es `403` sin cambios, y su detalle no tiene campos ni "Agregar"
- **AND** con `conteos.add_conteofisico` y sin `conteos.change_conteofisico`, inicia un conteo pero el cierre responde `403` y el detalle no ofrece "Cerrar conteo"
- **AND** con `conteos.change_conteofisico` y sin `conteos.add_conteofisico`, abre el cierre pero iniciar responde `403` y la lista no ofrece "Iniciar conteo"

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

#### Scenario: Lo registrado en la confirmación (revisión manual de TK-07, 1.5)

- **GIVEN** un conteo con Eutirox −32.5 y bajas de 32.5 y 0.5 dosis con la nota del conteo
- **WHEN** abro la confirmación del cierre
- **THEN** el renglón de Eutirox muestra también "Registrado: 33 de 32.5 dosis · 0.5 de más"
