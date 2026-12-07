## MODIFIED Requirements

### Requirement: Orden de las Existencias

Las Existencias DEBEN (MUST) mostrarse con el Hogar primero, después los residentes por primer apellido, primer nombre, segundo apellido y segundo nombre, y dentro de cada uno por nombre comercial, sin distinguir mayúsculas ni acentos. Los renglones de un residente DEBEN (MUST) ir juntos, aunque otro residente comparta su nombre.

#### Scenario: El Hogar primero y los residentes por apellido (HU-02, reglas de negocio)

- **WHEN** marco "Incluir sin saldo" sin otros filtros
- **THEN** veo primero las 5 Existencias del Hogar, después las de María Guadalupe Hernández López, las de José Luis Ramírez Ortega y las de Carmen Torres Vega

#### Scenario: Un apellido con acento se ordena como sin acento (HU-02, reglas de negocio)

- **GIVEN** una residente nueva de primer apellido "Álvarez" con una Existencia de Paracetamol
- **WHEN** busco "paracetamol"
- **THEN** sus Existencias aparecen después de las del Hogar y antes de las de Carmen Torres Vega

#### Scenario: Residentes homónimos no se mezclan (revisión de TK-03, M1)

- **GIVEN** 2 residentes nuevas, "Ana Ruiz López" y "Ana Ruiz Mora", cada una con Existencias de Paracetamol y de Omeprazol
- **WHEN** busco sin filtros
- **THEN** veo juntas las 2 Existencias de Ana Ruiz López y después las 2 de Ana Ruiz Mora, cada grupo por nombre comercial

### Requirement: Búsqueda demasiado corta

Un texto libre de 1 o 2 caracteres DEBE (MUST) mostrar el aviso "Escribe al menos 3 caracteres." sin cambiar la lista que ya se veía y sin consultar las Existencias en la base de datos. Un texto de más de 100 caracteres DEBE (MUST) rechazarse igual, sin consultar. El aviso DEBE (MUST) cambiar solo el contenido de su contenedor `role="status"`, que permanece en la página.

#### Scenario: Búsqueda demasiado corta (HU-02; TK-03, criterio 5)

- **WHEN** busco "lo"
- **THEN** veo el mensaje "Escribe al menos 3 caracteres."
- **AND** la lista no cambia: la respuesta trae `HX-Reswap: none` y no cambia la URL del navegador
- **AND** no se hace la consulta de Existencias a la base de datos

#### Scenario: Una búsqueda válida borra el aviso (TK-03, descripción técnica 3)

- **GIVEN** que se ve el aviso de búsqueda corta
- **WHEN** busco "losartan"
- **THEN** el aviso desaparece y veo los 3 renglones

#### Scenario: El contenedor del aviso permanece (revisión de TK-03, m10)

- **WHEN** la pantalla recibe el aviso o lo borra por HTMX
- **THEN** la respuesta reemplaza solo el contenido de `#aviso` (`hx-swap-oob="innerHTML"`)
- **AND** en el navegador sigue el mismo elemento `#aviso` con `role="status"`

### Requirement: Resultados en vivo con la URL de los filtros

La pantalla DEBE (MUST) actualizar los resultados sin recargar la página y reflejar los filtros en la URL. La misma URL abierta sola DEBE (MUST) mostrar la página completa con el mismo resultado, también al volver con el botón "Atrás". Una página fuera de rango DEBE (MUST) mostrar la última, y una que no es un número, la primera.

#### Scenario: Página completa y fragmento (TK-03, criterio 7)

- **GIVEN** que inicié sesión como "consulta.demo"
- **WHEN** abro `/existencias/?q=losartan` en otra pestaña
- **THEN** veo la página completa con los 3 renglones
- **AND** la misma búsqueda pedida por HTMX devuelve solo el fragmento de resultados, sin la página completa

#### Scenario: Búsqueda en vivo en el navegador (TK-03, criterio 7)

- **GIVEN** que inicié sesión como "consulta.demo" en el navegador
- **WHEN** escribo "losartan" en "Buscar"
- **THEN** sin recargar la página veo 3 renglones
- **AND** la URL del navegador contiene `q=losartan`

#### Scenario: Volver con el botón Atrás (TK-03, criterio 7)

- **GIVEN** una búsqueda hecha en vivo
- **WHEN** el navegador pide la URL anterior para restaurar el historial
- **THEN** recibe la página completa, no solo el fragmento
- **AND** las respuestas de la pantalla varían según las cabeceras `HX-Request` y `HX-History-Restore-Request`, para que el navegador no confunda la página con el fragmento

#### Scenario: Paginación de 20 (TK-03, descripción técnica 3)

- **GIVEN** 25 Existencias con saldo, sin filtros
- **WHEN** abro la consulta
- **THEN** la primera página muestra 20 renglones y el enlace "Siguiente", sin "Anterior"
- **AND** la segunda muestra los 5 restantes y el enlace "Anterior", sin "Siguiente"
- **AND** los 2 enlaces conservan los filtros de la URL

#### Scenario: Página fuera de rango (revisión de TK-03, M2)

- **GIVEN** una consulta de 2 páginas
- **WHEN** se pide `?page=99`, con o sin HTMX
- **THEN** la respuesta es `200` con la última página, no un `404`
- **AND** `?page=abc` responde `200` con la primera página

#### Scenario: Cambiar de página en vivo (revisión de TK-03, M2)

- **GIVEN** una consulta de 2 páginas en el navegador
- **WHEN** pulso "Siguiente"
- **THEN** sin recargar la página veo la segunda página, la URL contiene `page=2` y la vista vuelve al inicio de los resultados

### Requirement: Formulario de filtros de Existencias

El formulario DEBE (MUST) ofrecer "Buscar", "Residente u Hogar" (con "Todos", el Hogar primero y los residentes por apellido y nombre completos, marcando a los egresados o fallecidos), "Principio activo" e "Incluir sin saldo", cada uno con su `<label>`, y DEBE (MUST) recorrerse con el teclado en ese orden. Enter en "Buscar" DEBE (MUST) buscar sin recargar la página.

#### Scenario: Residentes egresados o fallecidos marcados (TK-03, descripción técnica 2)

- **GIVEN** que María Guadalupe Hernández López egresó
- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** aparece como "María Guadalupe Hernández López (egresado)", porque puede tener sobrantes
- **AND** los residentes activos aparecen solo con su nombre

#### Scenario: Orden de la lista de entidades (TK-03, descripción técnica 2)

- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** las opciones son "Todos", el Hogar y los residentes María, José Luis y Carmen, en ese orden

#### Scenario: Homónimos en la lista de entidades (revisión de TK-03, M1)

- **GIVEN** las residentes "Ana Ruiz Mora" y "Ana Ruiz López"
- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** "Ana Ruiz López" aparece antes que "Ana Ruiz Mora"

#### Scenario: Filtros inválidos no consultan (TK-03, descripción técnica 2)

- **WHEN** se pide un residente, un principio activo o un Medicamento que no existe
- **THEN** la pantalla no muestra Existencias y no responde con un error `500`

#### Scenario: Navegación con teclado (TK-03, pruebas)

- **GIVEN** el foco en "Buscar"
- **WHEN** pulso Tab 3 veces
- **THEN** el foco pasa por "Residente u Hogar", "Principio activo" e "Incluir sin saldo", en ese orden

#### Scenario: Enter busca sin recargar (revisión de TK-03, nit)

- **GIVEN** "losartan" escrito en "Buscar"
- **WHEN** pulso Enter
- **THEN** veo los 3 renglones sin que la página se recargue

### Requirement: Renglones de Existencias en escritorio y celular

Cada renglón DEBE (MUST) mostrar Entidad, Medicamento (nombre, presentación y concentración), saldo en dosis sin ceros sobrantes y fecha del último movimiento (`d/m/Y H:i`, hora de Ciudad de México). Desde 768 px es una tabla, y debajo una tarjeta `list-group`, sin desplazamiento horizontal.

#### Scenario: Celular sin desplazamiento horizontal (TK-03, criterio 9)

- **GIVEN** un viewport de 390 × 844
- **WHEN** busco "paracetamol"
- **THEN** veo las tarjetas en lugar de la tabla
- **AND** no hay desplazamiento horizontal
- **AND** "Buscar", "Residente u Hogar" y "Principio activo" miden al menos 44 px de alto, y la etiqueta de "Incluir sin saldo", que marca la casilla al tocarla, también (revisión de TK-03, m1)

#### Scenario: Saldo en dosis sin ceros sobrantes (TK-03, descripción técnica 5)

- **GIVEN** los saldos 10.00, 0.50, 62.25, 0, 100.00 y ninguno
- **WHEN** se muestran
- **THEN** se ven como "10", "0.5", "62.25", "0", "100" y vacío

#### Scenario: Saldo 0 como agotado (TK-03, descripción técnica 5)

- **WHEN** se muestra una Existencia con saldo 0
- **THEN** se ve la etiqueta "Agotado" en lugar del saldo

#### Scenario: Página compatible con la CSP (TK-03, definición de hecho)

- **WHEN** se abre `/existencias/`
- **THEN** HTMX se carga desde `static/`, sin CDN
- **AND** no hay `<script>` sin `src`, ni atributos `style`, ni elementos `<style>`
- **AND** en el navegador no hay errores de JavaScript ni violaciones de la CSP

#### Scenario: Fecha en hora de Ciudad de México (revisión de TK-03, m8)

- **GIVEN** el Losartán del Hogar con último movimiento el 2026-10-02 a las 15:00 UTC
- **WHEN** busco "losartan"
- **THEN** su renglón muestra "02/10/2026 09:00"

## ADDED Requirements

### Requirement: Filtro de Medicamento visible

Con un Medicamento elegido, los resultados DEBEN (MUST) mostrar "Medicamento:" con su nombre, presentación y concentración, y el enlace "Quitar", que vuelve a la consulta con los demás filtros y sin el Medicamento.

#### Scenario: El filtro de Medicamento se ve y se quita (revisión de TK-03, m3)

- **GIVEN** que toqué el nombre de Losartán en los resultados de "losartan"
- **WHEN** veo los resultados
- **THEN** veo "Medicamento: Losartán tableta 50 mg" con el enlace "Quitar"
- **AND** "Quitar" lleva a la consulta con `q=losartan` y sin `medicamento`

#### Scenario: Sin Medicamento elegido no se muestra (revisión de TK-03, m3)

- **WHEN** busco "losartan" sin elegir un Medicamento
- **THEN** no veo "Medicamento:" en los resultados

### Requirement: Sin Existencias guardadas en el navegador

Las respuestas de la consulta NO DEBEN (MUST NOT) guardarse en la caché del navegador ni en el historial de HTMX, para que, después de cerrar sesión, el botón "Atrás" no muestre Existencias.

#### Scenario: Respuestas sin caché (revisión de TK-03, m2)

- **WHEN** se pide `/existencias/`, como página completa o como fragmento
- **THEN** la respuesta trae `Cache-Control` con `no-store`
- **AND** la configuración de HTMX de la página tiene `historyCacheSize` en 0

#### Scenario: Atrás después de cerrar sesión (revisión de TK-03, m2; ADR-0021)

- **GIVEN** una búsqueda de "losartan" en el navegador
- **WHEN** cierro sesión y pulso "Atrás"
- **THEN** no veo ningún renglón de Existencias

#### Scenario: Atrás con la sesión cerrada fuera de la página (revisión de TK-03, m2; ADR-0021)

- **GIVEN** las búsquedas en vivo de "losartan" y después de "paracetamol", en la misma página
- **WHEN** la sesión se cierra sin salir de la página (en otra pestaña, o porque venció) y pulso "Atrás"
- **THEN** no veo ningún renglón de Existencias: el navegador no tiene guardada la búsqueda de "losartan" y la pide al servidor, que ya no la entrega
