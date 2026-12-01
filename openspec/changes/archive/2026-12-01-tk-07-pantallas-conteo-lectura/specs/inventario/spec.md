# Spec Delta

## ADDED Requirements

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
- **WHEN** se explica el historial del Hogar con Omeprazol del 1 al 15 de octubre de 2026
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`
- **AND** no convierte la fecha y hora a fecha (`::date` ni `AT TIME ZONE`)

#### Scenario: El período sin N+1 (TK-07, criterios de calidad)

- **WHEN** el período tiene 1 Movimiento y después 2
- **THEN** las 2 consultas hacen el mismo número de consultas a la base

## MODIFIED Requirements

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

### Requirement: Menú de Movimientos según el permiso

El menú de la barra DEBE (MUST) mostrar "Historial" con `inventario.view_movimiento`, y el desplegable "Registrar", con "Registrar entrada", "Transferencia" y "Baja", solo con `inventario.add_movimiento`. El desplegable DEBE (MUST) funcionar sin JavaScript en línea. La barra DEBE (MUST) quedar colapsada por debajo de 1200 px y caber en una sola línea desde ahí (decisión 6 de TK-07, medida con Chromium).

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
