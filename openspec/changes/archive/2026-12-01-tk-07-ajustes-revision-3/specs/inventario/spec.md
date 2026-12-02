## MODIFIED Requirements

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
