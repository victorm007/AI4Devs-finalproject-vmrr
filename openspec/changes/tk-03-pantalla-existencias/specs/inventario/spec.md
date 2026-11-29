## ADDED Requirements

### Requirement: Búsqueda de Existencias sin mayúsculas ni acentos

La consulta de Existencias DEBE (MUST) buscar el texto libre en el nombre comercial **y** en los principios activos del Medicamento, sin distinguir mayúsculas ni acentos, y mostrar solo los saldos mayores a 0, salvo con "Incluir sin saldo". Solo DEBE (MUST) incluir Medicamentos del catálogo vigente.

#### Scenario: Buscar sin acentos encuentra por nombre y por principio activo (HU-02)

- **GIVEN** que inicié sesión como "consulta.demo"
- **WHEN** busco "losartan"
- **THEN** veo 3 renglones, en este orden: Hogar · Losartán 20, José Luis · Cozaar 32 y José Luis · Losartán 10
- **AND** Hyzaar no aparece porque no tiene existencias

#### Scenario: Medicamento con otro nombre comercial (HU-02; TK-03, criterio 3)

- **WHEN** busco "paracetamol" y marco "Incluir sin saldo"
- **THEN** veo Paracetamol del Hogar 80, Tempra del Hogar 0 con la etiqueta "Agotado" y Paracetamol de Carmen 14, en ese orden
- **AND** Tempra aparece aunque su nombre no coincida, porque su principio activo es paracetamol

#### Scenario: Sin mayúsculas ni acentos (TK-03, criterio 4)

- **WHEN** busco "ACIDO"
- **THEN** veo un solo renglón: Aspirina Protect del Hogar, 58, cuyo principio activo es "Ácido acetilsalicílico"

#### Scenario: Lo agotado no aparece por defecto (HU-02, reglas de negocio)

- **WHEN** busco "paracetamol" sin marcar "Incluir sin saldo"
- **THEN** Tempra del Hogar, con saldo 0, no aparece

#### Scenario: Normalización del texto buscado (TK-03, descripción técnica 1)

- **GIVEN** los textos "Losartán", "ÁCIDO", "Ñandú" y "eutirox"
- **WHEN** se normalizan para buscar
- **THEN** quedan como "losartan", "acido", "nandu" y "eutirox"

### Requirement: Filtros combinados de Existencias

Los filtros de residente u Hogar, Medicamento, principio activo y texto libre DEBEN (MUST) combinarse entre sí: cada filtro presente reduce el resultado.

#### Scenario: Existencias de un residente (HU-02; TK-03, criterio 2)

- **WHEN** filtro por la residente Carmen Torres Vega
- **THEN** veo Eutirox 33, Exelon 3 y Paracetamol 14, en ese orden

#### Scenario: Filtro por principio activo (TK-03, descripción técnica 2)

- **WHEN** filtro por el principio activo Losartán
- **THEN** veo 3 renglones: Hogar · Losartán, José Luis · Cozaar y José Luis · Losartán

#### Scenario: Filtro por Medicamento (TK-03, descripción técnica 2)

- **WHEN** toco el nombre de Losartán en los resultados
- **THEN** la consulta se filtra por ese Medicamento y veo Hogar · Losartán 20 y José Luis · Losartán 10

#### Scenario: Residente y texto libre a la vez (HU-02, reglas de negocio)

- **WHEN** filtro por Carmen Torres Vega y busco "paracetamol"
- **THEN** veo solo Paracetamol de Carmen, 14

### Requirement: Orden de las Existencias

Las Existencias DEBEN (MUST) mostrarse con el Hogar primero, después los residentes por primer apellido y primer nombre, y dentro de cada uno por nombre comercial, sin distinguir mayúsculas ni acentos.

#### Scenario: El Hogar primero y los residentes por apellido (HU-02, reglas de negocio)

- **WHEN** marco "Incluir sin saldo" sin otros filtros
- **THEN** veo primero las 5 Existencias del Hogar, después las de María Guadalupe Hernández López, las de José Luis Ramírez Ortega y las de Carmen Torres Vega

#### Scenario: Un apellido con acento se ordena como sin acento (HU-02, reglas de negocio)

- **GIVEN** una residente nueva de primer apellido "Álvarez" con una Existencia de Paracetamol
- **WHEN** busco "paracetamol"
- **THEN** sus Existencias aparecen después de las del Hogar y antes de las de Carmen Torres Vega

### Requirement: Búsqueda demasiado corta

Un texto libre de 1 o 2 caracteres DEBE (MUST) mostrar el aviso "Escribe al menos 3 caracteres." sin cambiar la lista que ya se veía y sin consultar las Existencias en la base de datos. Un texto de más de 100 caracteres DEBE (MUST) rechazarse igual, sin consultar.

#### Scenario: Búsqueda demasiado corta (HU-02; TK-03, criterio 5)

- **WHEN** busco "lo"
- **THEN** veo el mensaje "Escribe al menos 3 caracteres."
- **AND** la lista no cambia: la respuesta trae `HX-Reswap: none` y no cambia la URL del navegador
- **AND** no se hace la consulta de Existencias a la base de datos

#### Scenario: Una búsqueda válida borra el aviso (TK-03, descripción técnica 3)

- **GIVEN** que se ve el aviso de búsqueda corta
- **WHEN** busco "losartan"
- **THEN** el aviso desaparece y veo los 3 renglones

### Requirement: Estado vacío de la consulta

Cuando ningún renglón coincide, la pantalla DEBE (MUST) decir "No hay existencias que coincidan con la búsqueda." y ofrecer el botón "Limpiar filtros", que lleva a la consulta sin filtros.

#### Scenario: Sin resultados (HU-02; TK-03, criterio 6)

- **WHEN** busco "ibuprofeno"
- **THEN** veo "No hay existencias que coincidan con la búsqueda."
- **AND** veo el botón "Limpiar filtros", que lleva a `/existencias/`

### Requirement: Resultados en vivo con la URL de los filtros

La pantalla DEBE (MUST) actualizar los resultados sin recargar la página y reflejar los filtros en la URL. La misma URL abierta sola DEBE (MUST) mostrar la página completa con el mismo resultado, también al volver con el botón "Atrás".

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
- **AND** las respuestas de la pantalla varían según la cabecera `HX-Request`, para que el navegador no confunda la página con el fragmento

#### Scenario: Paginación de 20 (TK-03, descripción técnica 3)

- **WHEN** la consulta tiene más de 20 renglones
- **THEN** se muestran de 20 en 20, con los enlaces "Anterior" y "Siguiente" que conservan los filtros

### Requirement: Acceso a la consulta de Existencias

La consulta DEBE (MUST) exigir sesión y el permiso `inventario.view_existencia`, que tienen los 2 grupos. Sin sesión, DEBE (MUST) llevar al login y volver a la consulta al iniciarla.

#### Scenario: Sin sesión, al login y de vuelta (TK-03, criterio 8)

- **GIVEN** un visitante sin sesión
- **WHEN** abre `/existencias/?q=losartan`
- **THEN** es redirigido a `/accounts/login/` con la consulta en `next`
- **AND** después de iniciar sesión como "consulta.demo" vuelve a `/existencias/?q=losartan`

#### Scenario: Sesión vencida durante una búsqueda en vivo (TK-03, descripción técnica 3)

- **GIVEN** un visitante sin sesión
- **WHEN** la pantalla pide por HTMX `/existencias/?q=losartan&entidad=103`
- **THEN** la respuesta trae `HX-Redirect` al login, con la consulta completa en `next`, para que se redirija la página entera y no el fragmento

#### Scenario: Los 2 grupos pueden consultar (TK-03, descripción técnica 3)

- **WHEN** "consulta.demo" (*Solo lectura*) u "operador.demo" (*Lectura y escritura*) abre `/existencias/`
- **THEN** la respuesta es `200`

#### Scenario: Sin permiso no se consulta (TK-03, descripción técnica 3)

- **GIVEN** un usuario con sesión y sin grupo
- **WHEN** abre `/existencias/`
- **THEN** la respuesta es `403`

### Requirement: Formulario de filtros de Existencias

El formulario DEBE (MUST) ofrecer "Buscar", "Residente u Hogar" (con "Todos", el Hogar primero y los residentes por apellido, marcando a los egresados o fallecidos), "Principio activo" e "Incluir sin saldo", cada uno con su `<label>`, y DEBE (MUST) recorrerse con el teclado en ese orden.

#### Scenario: Residentes egresados o fallecidos marcados (TK-03, descripción técnica 2)

- **GIVEN** que María Guadalupe Hernández López egresó
- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** aparece como "María Guadalupe Hernández López (egresado)", porque puede tener sobrantes
- **AND** los residentes activos aparecen solo con su nombre

#### Scenario: Orden de la lista de entidades (TK-03, descripción técnica 2)

- **WHEN** se abre la lista "Residente u Hogar"
- **THEN** las opciones son "Todos", el Hogar y los residentes María, José Luis y Carmen, en ese orden

#### Scenario: Filtros inválidos no consultan (TK-03, descripción técnica 2)

- **WHEN** se pide un residente, un principio activo o un Medicamento que no existe
- **THEN** la pantalla no muestra Existencias y no responde con un error `500`

#### Scenario: Navegación con teclado (TK-03, pruebas)

- **GIVEN** el foco en "Buscar"
- **WHEN** pulso Tab 3 veces
- **THEN** el foco pasa por "Residente u Hogar", "Principio activo" e "Incluir sin saldo", en ese orden

### Requirement: Renglones de Existencias en escritorio y celular

Cada renglón DEBE (MUST) mostrar Entidad, Medicamento (nombre, presentación y concentración), saldo en dosis sin ceros sobrantes y fecha del último movimiento (`d/m/Y H:i`, hora de Ciudad de México). Desde 768 px es una tabla, y debajo una tarjeta `list-group`, sin desplazamiento horizontal.

#### Scenario: Celular sin desplazamiento horizontal (TK-03, criterio 9)

- **GIVEN** un viewport de 390 × 844
- **WHEN** busco "paracetamol"
- **THEN** veo las tarjetas en lugar de la tabla
- **AND** no hay desplazamiento horizontal
- **AND** "Buscar", "Residente u Hogar", "Principio activo" e "Incluir sin saldo" miden al menos 44 px de alto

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

### Requirement: Consulta de Existencias sin N+1

La pantalla DEBE (MUST) hacer el mismo número de consultas a la base de datos sin importar cuántos renglones muestre.

#### Scenario: Mismo número de consultas con 1 y con 13 renglones (TK-03, criterio 10)

- **WHEN** se consulta "ACIDO" (1 renglón) y después "Incluir sin saldo" sin otros filtros (las 13 Existencias del mock)
- **THEN** las 2 páginas hacen el mismo número de consultas

### Requirement: Consulta 1 con sus índices

La búsqueda de Existencias DEBE (MUST) poder usar los índices de la consulta 1 de la sección 3.3: los trigram del nombre comercial y del principio activo, y `ix_existencia_med_entidad` para ir del Medicamento a sus Existencias.

#### Scenario: El texto libre usa los índices trigram (TK-03, riesgos; revisión de TK-01, hallazgo 8)

- **GIVEN** el mock cargado, con estadísticas y sin lectura secuencial
- **WHEN** se pide el plan de ejecución de la búsqueda "losartan"
- **THEN** el plan usa `ix_medicamento_nombre_trgm` e `ix_principio_activo_trgm`

#### Scenario: Del Medicamento a sus Existencias con su índice (revisión de TK-01, hallazgo 8)

- **GIVEN** el mock cargado, con estadísticas y sin lectura secuencial
- **WHEN** se pide el plan de ejecución de la consulta filtrada por Losartán
- **THEN** el plan usa `ix_existencia_med_entidad`

#### Scenario: El fragmento responde rápido (TK-03, criterio 11)

- **GIVEN** el mock cargado en el servidor local
- **WHEN** se pide el fragmento de `/existencias/?q=losartan`
- **THEN** la respuesta tarda menos de 300 ms

### Requirement: Integración del servicio, la base y la pantalla

Lo que registra el servicio de Movimientos DEBE (MUST) verse en la consulta de Existencias, con los permisos de `app_user`, y la conciliación DEBE (MUST) quedar vacía al terminar cada escenario (readme.md, sección 6, prueba de integración).

#### Scenario: Lo que registra el servicio aparece en la pantalla (integración)

- **GIVEN** "consulta.demo" viendo las Existencias de Carmen: Eutirox 33, Exelon 3 y Paracetamol 14
- **WHEN** "operador.demo" registra la Entrada de 30 Eutirox para Carmen y le transfiere 0.5 de Omeprazol del Hogar
- **THEN** la pantalla muestra Eutirox 63, Exelon 3, Omeprazol 0.5 y Paracetamol 14
- **AND** el saldo de Omeprazol se ve como "0.5 dosis"

#### Scenario: Una baja rechazada no cambia la pantalla (integración)

- **WHEN** se intenta dar de baja 5 Atorvastatina de María, que solo tiene 1
- **THEN** el servicio la rechaza por existencia insuficiente
- **AND** la búsqueda "atorvastatina" sigue mostrando María · Atorvastatina 1

#### Scenario: Lo agotado solo aparece con "Incluir sin saldo" (integración)

- **WHEN** se da de baja la última Atorvastatina de María
- **THEN** la búsqueda "atorvastatina" no muestra renglones
- **AND** con "Incluir sin saldo" muestra María · Atorvastatina 0, con la etiqueta "Agotado"

#### Scenario: Una corrección se refleja en la pantalla (integración)

- **WHEN** se registra una Entrada de 30 Eutirox para Carmen y después se corrige
- **THEN** la pantalla vuelve a mostrar Eutirox 33 para Carmen
- **AND** la Entrada tiene exactamente 1 corrección

#### Scenario: El último movimiento actualiza la fecha de la pantalla (integración)

- **WHEN** se registra una Entrada de 7 Exelon para Carmen
- **THEN** la pantalla muestra Exelon 10 con una fecha de último movimiento posterior a la anterior
