## MODIFIED Requirements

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
