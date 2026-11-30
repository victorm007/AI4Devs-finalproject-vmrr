# Spec Delta

## MODIFIED Requirements

### Requirement: Errores del servicio junto a su campo

Los formularios NO DEBEN (MUST NOT) repetir las reglas de negocio (saldo suficiente, destino activo, origen distinto del destino): DEBEN (MUST) llamar al servicio de Movimientos y mostrar su excepción en el campo que la causó (`ExistenciaInsuficiente` en "Cantidad", `MismaEntidad` y `EntidadInactiva` en el destino, `DatoInvalido` en su `campo`), o arriba del formulario si no tiene campo, respondiendo `200`. Filtrar las listas (el destino solo con entidades activas) es ayuda de interfaz: el servicio lo vuelve a validar.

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

## ADDED Requirements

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

Cada campo con error DEBE (MUST) llevar `aria-describedby` hacia el texto de su error, que DEBE (MUST) tener `role="alert"`, y el primer campo con error DEBE (MUST) recibir el foco, también cuando el formulario llega por HTMX, sin JavaScript propio.

#### Scenario: El error se anuncia y el foco va al campo (revisión adversarial de TK-04, M7)

- **WHEN** el servicio rechaza una Baja de 5 Atorvastatina de María
- **THEN** "Cantidad" lleva `aria-describedby` con el `id` del texto "Existencia insuficiente: hay 1 dosis disponible.", que tiene `role="alert"`
- **AND** en el navegador, el foco queda en "Cantidad"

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
