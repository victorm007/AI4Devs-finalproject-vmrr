# Spec Delta

## ADDED Requirements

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

- **WHEN** el conteo 2 tiene 5 renglones y después 6
- **THEN** las 2 respuestas hacen el mismo número de consultas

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

Un renglón con diferencia DEBE (MUST) ofrecer "Movimientos del período" a quien tenga `inventario.view_movimiento`. La pantalla DEBE (MUST) listar, del más reciente al más antiguo y hasta 50, los Movimientos de la Entidad y el Medicamento dentro del período (hora del hogar), con la fecha, el número, el tipo, la cantidad con signo y el enlace al historial completo. Con HTMX DEBE (MUST) responder solo la lista.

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
