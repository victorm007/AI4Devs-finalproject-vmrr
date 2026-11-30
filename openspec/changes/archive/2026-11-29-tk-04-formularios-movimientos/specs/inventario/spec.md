# Spec Delta

## ADDED Requirements

### Requirement: Formulario de Entrada

El formulario `/inventario/entradas/` DEBE (MUST) pedir "Para (residente u Hogar)" (solo el Hogar y los residentes activos), "Medicamento" (solo los activos), "Cantidad (dosis)", "Quién lo entregó" (Familiar, Hogar u Otro), "Nombre de quien lo entregó" (obligatorio, de hasta 150 caracteres) y "Nota" (opcional). Al guardar DEBE (MUST) registrar la Entrada con el servicio y llevar al historial de la Entidad de destino con el mensaje de éxito.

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

El formulario `/inventario/transferencias/` DEBE (MUST) pedir "De" (todas las entidades, también los residentes egresados o fallecidos, que ceden sus sobrantes), "Para" (solo entidades activas), "Medicamento" (solo los activos), "Cantidad (dosis)" y "Nota". Al guardar DEBE (MUST) registrar un solo Movimiento `TRANSFERENCIA` con el servicio y llevar al historial de la Entidad de origen.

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

El formulario `/inventario/bajas/` DEBE (MUST) pedir "De (residente u Hogar)" (todas las entidades), "Medicamento" (también los dados de baja del catálogo, para retirar sus sobrantes), "Cantidad (dosis)", "Motivo" (obligatorio, de los motivos activos y sin `CORRECCION`, reservado a las correcciones) y "Nota". Al guardar DEBE (MUST) registrar la Baja con el servicio y llevar al historial de la Entidad de origen.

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

Los formularios NO DEBEN (MUST NOT) repetir las reglas de negocio (saldo suficiente, destino activo, origen distinto del destino): DEBEN (MUST) llamar al servicio de Movimientos y mostrar su excepción en el campo que la causó (`ExistenciaInsuficiente` en "Cantidad", `MismaEntidad` y `EntidadInactiva` en el destino, `DatoInvalido` en su `campo`), o arriba del formulario si no tiene campo, respondiendo `200`.

#### Scenario: El error responde 200 con el campo marcado (TK-04, descripción técnica 3)

- **WHEN** el servicio rechaza una Baja por existencia insuficiente
- **THEN** la respuesta es `200`
- **AND** el campo "Cantidad" lleva `aria-invalid="true"` y el texto del error

### Requirement: Post/Redirect/Get y fragmento HTMX en los formularios

Al guardar, el formulario DEBE (MUST) redirigir al historial de la Entidad afectada: con HTMX, con la cabecera `HX-Redirect`; sin HTMX, con `302`. Con HTMX, un formulario con errores DEBE (MUST) responder solo el `<form>`, sin la página completa. Sin HTMX, el mismo formulario DEBE (MUST) funcionar con un envío normal.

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

`GET /inventario/entradas/`, `/inventario/transferencias/` y `/inventario/bajas/` DEBEN (MUST) aceptar como parámetros los nombres de sus campos (`origen`, `destino`, `medicamento`, `cantidad`, `origen_entrada`, `entregado_por`, `motivo_baja`, `nota`) y abrir el formulario con esos valores (punto de integración 15). Al guardar, el `POST` lleva los valores del formulario.

#### Scenario: Prellenado por la URL (punto de integración 15)

- **WHEN** abro `/inventario/bajas/?origen=1&medicamento=5&cantidad=1&nota=Diferencia%20del%20conteo%20%232`
- **THEN** el formulario trae elegidos el Hogar y Omeprazol, la cantidad 1 y la nota "Diferencia del conteo #2"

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

El menú de la barra DEBE (MUST) mostrar "Historial" con `inventario.view_movimiento`, y "Registrar entrada", "Transferencia" y "Baja" solo con `inventario.add_movimiento`.

#### Scenario: Menú de cada grupo (TK-04, descripción técnica 7)

- **WHEN** "operador.demo" abre una pantalla
- **THEN** el menú muestra "Historial", "Registrar entrada", "Transferencia" y "Baja"
- **AND** para "consulta.demo" muestra "Historial" y ninguno de los otros 3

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
