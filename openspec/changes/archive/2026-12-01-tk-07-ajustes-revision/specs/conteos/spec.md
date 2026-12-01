# Spec Delta

## MODIFIED Requirements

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
