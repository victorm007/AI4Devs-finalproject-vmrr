# api Specification

## Purpose
Da a otros programas, con la sesión de la aplicación y en JSON, las mismas consultas de solo lectura que las pantallas, según el contrato de `docs/api/openapi.yaml`.

## Requirements

### Requirement: Sesión para consultar la API

La API DEBE (MUST) pedir una sesión de Django y responder `401 NO_AUTENTICADO` sin ella. Cualquier usuario con sesión DEBE (MUST) poder consultar.

#### Scenario: Sin sesión (TK-05, criterio 1; HU-02)

- **GIVEN** un programa sin sesión
- **WHEN** consulta `GET /api/v1/existencias`
- **THEN** recibe `401` en `application/problem+json`, con `code` `NO_AUTENTICADO`
- **AND** la respuesta lleva la cabecera `WWW-Authenticate`

#### Scenario: Los 2 grupos consultan (TK-05, criterio 2)

- **GIVEN** el mock cargado
- **WHEN** `consulta.demo` (Solo lectura) u `operador.demo` (Lectura y escritura) consultan `GET /api/v1/existencias`
- **THEN** reciben `200`

#### Scenario: Usuario con sesión y sin grupo (TK-05, criterio 11)

- **GIVEN** un usuario con sesión y sin grupo
- **WHEN** consulta `GET /api/v1/existencias` y la pantalla de Existencias
- **THEN** la API le responde `200`
- **AND** la pantalla le responde `403`

### Requirement: Consulta de Existencias con los filtros de la pantalla

`GET /api/v1/existencias` DEBE (MUST) devolver las Existencias del catálogo vigente con los mismos filtros y en el mismo orden que la pantalla. Un filtro que no existe, un parámetro vacío y uno desconocido NO DEBEN (MUST NOT) ser un error.

#### Scenario: Todas las Existencias con saldo (TK-05, criterio 2)

- **GIVEN** el mock cargado y una sesión de `consulta.demo`
- **WHEN** consulta `GET /api/v1/existencias`
- **THEN** recibe `200` con las 12 Existencias con saldo, en el orden de la pantalla
- **AND** `total` es 12, `pagina` es 1 y `por_pagina` es 20

#### Scenario: Por principio activo (TK-05, criterio 3)

- **GIVEN** el mock recién cargado, en el que Losartán es el principio activo 2
- **WHEN** consulta `GET /api/v1/existencias?principio_activo_id=2`
- **THEN** recibe `total` 3: Hogar · Losartán 20, José Luis · Cozaar 32 y José Luis · Losartán 10
- **AND** cada renglón tiene exactamente `entidad` (`id`, `tipo`, `nombre`, `activa`), `medicamento` (`id`, `nombre_comercial`, `presentacion`, `concentracion`), `saldo` y `actualizado_en`

#### Scenario: Por Entidad y con lo agotado (TK-05, criterio 4)

- **GIVEN** el mock cargado
- **WHEN** consulta `?entidad_id=103` y `?entidad_id=1&incluir_sin_saldo=true`
- **THEN** la primera da Eutirox 33, Exelon 3 y Paracetamol 14
- **AND** la segunda da `total` 5, con Tempra 0

#### Scenario: Búsqueda sin mayúsculas ni acentos (TK-05, criterio 5)

- **GIVEN** el mock cargado
- **WHEN** consulta `?q=losartan` y `?q=ACIDO`
- **THEN** la primera da los 3 renglones de Losartán y Cozaar, sin Hyzaar, que no tiene Existencias
- **AND** la segunda da Aspirina Protect

#### Scenario: Un filtro que no existe o vacío (TK-05, criterio 8)

- **GIVEN** el mock cargado
- **WHEN** consulta `?entidad_id=999` y `?q=&entidad_id=&incluir_sin_saldo=&pagina=`
- **THEN** la primera da `200` con `total` 0 y `resultados` vacíos
- **AND** la segunda da las 12 Existencias, como si los parámetros no vinieran

#### Scenario: El saldo y la fecha (TK-05, criterio 3)

- **GIVEN** una transferencia de 0.5 Omeprazol del Hogar a Carmen
- **WHEN** consulta `?entidad_id=103`
- **THEN** el saldo de Omeprazol es el número JSON `0.5`, no un texto
- **AND** `actualizado_en` va en la hora del hogar, con `-06:00`

### Requirement: Parámetros validados en un solo 400

La API DEBE (MUST) validar todos los parámetros antes de consultar la base y responder un solo `400 VALIDACION` con un error por parámetro en `errores[]` (`campo`, `codigo`, `mensaje`) y todos los errores sin campo (`non_field_errors`). `q` DEBE (MUST) tener de 3 a 100 caracteres, con el mínimo medido después de quitar mayúsculas y acentos.

#### Scenario: Búsqueda corta (TK-05, criterio 6)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `?q=lo`
- **THEN** recibe `400 VALIDACION` con el error `q`, `LONGITUD_INVALIDA`, "La búsqueda requiere al menos 3 caracteres."
- **AND** no se consulta `existencia`

#### Scenario: Búsqueda de solo acentos o muy larga (TK-05, criterio 6)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta con un `q` de 3 marcas diacríticas sueltas y con uno de 101 caracteres
- **THEN** las 2 reciben `400` con `LONGITUD_INVALIDA`
- **AND** no se consulta `existencia`

#### Scenario: Tipos y rangos (TK-05, criterio 7)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta con `entidad_id=abc`, `entidad_id=0`, un id mayor que 2^63 − 1, `por_pagina=500` o `incluir_sin_saldo=quizas`
- **THEN** recibe `400` con `TIPO_INVALIDO`, `VALOR_FUERA_DE_RANGO`, `VALOR_FUERA_DE_RANGO`, `VALOR_FUERA_DE_RANGO` y `TIPO_INVALIDO`, respectivamente

#### Scenario: Varios errores a la vez (TK-05, criterio 7)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `?entidad_id=abc&q=lo&por_pagina=0`
- **THEN** recibe un solo `400` con 3 errores, uno por parámetro
- **AND** el `detail` dice "La petición tiene 3 errores de validación."

#### Scenario: Parámetros repetidos y enteros con otra escritura (TK-05, revisión de f734e86)

- **GIVEN** el mock cargado y una sesión de `consulta.demo`
- **WHEN** consulta `?pagina=abc&pagina=1`, `?pagina=1&pagina=abc`, `?por_pagina=1_0`, `?por_pagina=5.0`, `?por_pagina=%2B5` y `?entidad_id=%20`
- **THEN** de un parámetro repetido vale el último: la primera da `200` y la segunda, `400` con `TIPO_INVALIDO`
- **AND** las 3 siguientes dan `200` con `por_pagina` 10, 5 y 5
- **AND** un id de solo espacios da `400` con `TIPO_INVALIDO`

#### Scenario: Un parámetro que falla por 2 motivos (TK-10, criterio 6)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta con un `q` de más de 100 caracteres que además lleva un carácter nulo
- **THEN** recibe `400` con un solo error de `q`, `LONGITUD_INVALIDA`

#### Scenario: Un error de campo sin lista (TK-10, criterio 12)

- **GIVEN** un error de validación de un campo que llega como un solo texto y no como una lista
- **WHEN** lo recibe el manejador de errores
- **THEN** responde `400 VALIDACION` con ese error en `errores[]`, y no `500`

#### Scenario: 2 errores sin campo (TK-10, revisión de 2a78ed1, M2)

- **GIVEN** 2 errores de validación que no son de ningún parámetro
- **WHEN** los recibe el manejador de errores
- **THEN** responde un solo `400 VALIDACION` con los 2 en `errores[]`, con `campo` `non_field_errors`
- **AND** el `detail` dice "La petición tiene 2 errores de validación."

#### Scenario: Casos límite de la consulta de Medicamentos (TK-10, revisión de 2a78ed1, M4)

- **GIVEN** el mock cargado y una sesión de `consulta.demo`
- **WHEN** consulta `/api/v1/medicamentos` con un solo espacio en `tipo`, `orden` o `activo`, con un solo espacio en `q`, con `tipo`, `activo` u `orden` repetidos, con `activo=yes`, y con `por_pagina` 100 y 101
- **THEN** el espacio en `tipo`, `orden` y `activo` da `400`, y en `q` equivale a omitirlo
- **AND** de un parámetro repetido vale el último
- **AND** `activo=yes` equivale a `true`
- **AND** `por_pagina=100` se acepta y `101` da `400` con `VALOR_FUERA_DE_RANGO`

### Requirement: Paginación de la API

La API DEBE (MUST) paginar con `pagina` (desde 1) y `por_pagina` (de 1 a 100; 20 por omisión). Una página después de la última DEBE (MUST) dar `200` con `resultados` vacíos y el `total`.

#### Scenario: Última página y una de más (TK-05, criterio 8)

- **GIVEN** las 12 Existencias con saldo del mock
- **WHEN** consulta `?por_pagina=5&pagina=3`, `?por_pagina=5&pagina=4` y una `pagina` enorme
- **THEN** la primera da Exelon y Paracetamol de Carmen con `total` 12
- **AND** las otras 2 dan `200` con `resultados` vacíos y `total` 12

### Requirement: API de solo lectura

La API DEBE (MUST) aceptar solo `GET` y `HEAD`. Cualquier otro método DEBE (MUST) responder `405 METODO_NO_PERMITIDO` antes de revisar la sesión y el token CSRF, sin registrar nada.

#### Scenario: Métodos no permitidos (TK-05, criterio 9)

- **GIVEN** el mock cargado
- **WHEN** se envía `POST`, `PUT`, `PATCH`, `DELETE` u `OPTIONS` a `/api/v1/existencias`, con o sin sesión y sin token CSRF
- **THEN** la respuesta es `405 METODO_NO_PERMITIDO` con `Allow: GET, HEAD`
- **AND** no se registra ningún Movimiento

#### Scenario: HEAD (TK-05, criterio 9)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** envía `HEAD /api/v1/existencias`
- **THEN** la respuesta es `200`, como la de `GET`

### Requirement: La API y la pantalla dan lo mismo

Con los mismos filtros, la API DEBE (MUST) devolver los mismos renglones, saldos y orden que la pantalla de Existencias.

#### Scenario: La API devuelve lo mismo que la pantalla (HU-02)

- **GIVEN** una sesión válida y el mock cargado
- **WHEN** consulto `GET /api/v1/existencias?principio_activo_id=2`, por Residente, y por texto con lo agotado
- **THEN** recibo `200` con los mismos saldos que la pantalla, y `total` 3 en la primera
- **AND** sin sesión recibo `401`

#### Scenario: Después de una entrada (TK-05, criterio 10; escenario 10)

- **GIVEN** una entrada de 30 Eutirox a Carmen
- **WHEN** se consulta `GET /api/v1/existencias?entidad_id=103` y la pantalla filtrada por Carmen
- **THEN** las 2 muestran Eutirox 63, Exelon 3 y Paracetamol 14
- **AND** `v_conciliacion_existencia` queda vacía

### Requirement: Errores en Problem Details

Todo error de la vista DEBE (MUST) salir en `application/problem+json` con el `type`, el `title`, el `status`, el `code` de la sección 4.4 del readme y el `detail`. Una petición que Django rechaza por mal hecha (`SuspiciousOperation` o `BadRequest`) DEBE (MUST) responder `400 VALIDACION`, y un error inesperado, `500 ERROR_INTERNO` sin detalles internos.

#### Scenario: Cada error con su code (TK-05, criterio 11)

- **GIVEN** una petición a la API
- **WHEN** ocurre un error de sesión, de permiso (de DRF o de Django), de recurso que no existe o de demasiados intentos
- **THEN** sale como `401 NO_AUTENTICADO`, `403 SIN_PERMISO`, `404 NO_ENCONTRADO` o `429 DEMASIADOS_INTENTOS`
- **AND** el cuerpo cumple el esquema `Problema` de `openapi.yaml`

#### Scenario: Error inesperado (TK-05, criterio 12)

- **GIVEN** una falla interna cuyo mensaje lleva el nombre de un Residente
- **WHEN** se consulta `GET /api/v1/existencias`
- **THEN** la respuesta es `500 ERROR_INTERNO`, con el `detail` "Ocurrió un error inesperado. Referencia <6 caracteres hexadecimales>."
- **AND** ni la respuesta ni la salida del registro llevan el nombre
- **AND** el registro lleva la misma referencia y el tipo de la excepción

#### Scenario: Demasiados parámetros (TK-05, revisión de f734e86)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `GET /api/v1/existencias` con 1001 parámetros, uno más de los que Django admite
- **THEN** recibe `400 VALIDACION` con el `detail` "La petición no es válida." y sin `errores`
- **AND** no se consulta `existencia` ni se registra un error

### Requirement: Siempre JSON y sin caché

La API DEBE (MUST) responder JSON aunque `Accept` o `?format=` pidan otra cosa. Todas las respuestas de sus vistas, también los errores, DEBEN (MUST) llevar `Cache-Control: no-store`.

#### Scenario: Otro formato pedido (TK-05, criterio 12)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta con `Accept: text/html`, `application/xml` o `application/problem+json`, o con `?format=api`
- **THEN** recibe `200` en `application/json`

#### Scenario: Ninguna respuesta se guarda (TK-05, criterio 12)

- **GIVEN** una consulta correcta, una con `HEAD`, una inválida, una sin sesión, una con un método no permitido y una que falla por dentro
- **WHEN** se revisan sus cabeceras
- **THEN** las 6 llevan `no-store` en `Cache-Control`

### Requirement: Respuestas comprobadas contra el contrato

Cada respuesta de los tests DEBE (MUST) validarse contra `docs/api/openapi.yaml`: el código declarado, el `Content-Type` y el esquema. El validador DEBE (MUST) rechazar lo que no cumple.

#### Scenario: El validador rechaza lo que no cumple (TK-05, criterio 13)

- **GIVEN** respuestas armadas a mano con un cuerpo, un código o un `Content-Type` que el contrato no declara
- **WHEN** se validan contra la operación `GET /existencias`
- **THEN** las rechaza todas
- **AND** acepta una página correcta

### Requirement: Sin consultas por renglón

La consulta de Existencias por API DEBE (MUST) hacer el mismo número de consultas a la base sin importar cuántos renglones devuelve.

#### Scenario: Sin N+1 (TK-05, criterio 14)

- **GIVEN** el mock cargado
- **WHEN** se consulta un filtro con 1 renglón y la lista de 12
- **THEN** las 2 hacen el mismo número de consultas

### Requirement: Consulta de Medicamentos

`GET /api/v1/medicamentos` DEBE (MUST) devolver los Medicamentos del catálogo, paginados y con la forma de `PaginaMedicamentos`, a cualquier usuario con sesión. Filtra por `q`, `principio_activo_id`, `tipo`, `presentacion_id` y `activo` (`true` si se omite), y ordena por `nombre_comercial` o `creado_en`, en los 2 sentidos.

#### Scenario: Sin sesión (TK-10, criterio 1)

- **GIVEN** un programa sin sesión
- **WHEN** consulta `GET /api/v1/medicamentos`
- **THEN** recibe `401` con `code` `NO_AUTENTICADO`

#### Scenario: Los 2 grupos ven el catálogo vigente (TK-10, criterio 1)

- **GIVEN** el mock cargado
- **WHEN** `consulta.demo` (Solo lectura) u `operador.demo` (Lectura y escritura) consultan `GET /api/v1/medicamentos`
- **THEN** reciben `200` con los 15 Medicamentos vigentes en orden alfabético
- **AND** `total` es 15, `pagina` es 1 y `por_pagina` es 20

#### Scenario: Por nombre o principio activo (TK-10, criterio 2; casos 7 a 9)

- **GIVEN** el mock cargado y una sesión de `consulta.demo`
- **WHEN** consulta `?q=losartan`, `?q=paracetamol` y `?q=ACIDO`
- **THEN** la primera da Cozaar, Hyzaar y Losartán, una sola vez cada uno
- **AND** la segunda, Paracetamol y Tempra
- **AND** la tercera, Aspirina Protect

#### Scenario: Por tipo, principio activo y presentación (TK-10, criterio 3; caso 10)

- **GIVEN** el mock cargado y una sesión de `consulta.demo`
- **WHEN** consulta `?tipo=ORIGINAL`, por el principio activo Losartán y por la presentación jarabe
- **THEN** la primera da `total` 7
- **AND** la segunda, Cozaar, Hyzaar y Losartán
- **AND** la tercera, Tempra

#### Scenario: Vigentes o dados de baja (TK-10, criterio 4)

- **GIVEN** el mock cargado y Tempra dado de baja
- **WHEN** consulta sin `activo`, con `?activo=`, con `activo=true`, con `activo=false` y con `activo=false&q=paracetamol`
- **THEN** en las 3 primeras no aparece Tempra
- **AND** en las 2 últimas sale solo Tempra

#### Scenario: Orden (TK-10, criterio 5)

- **GIVEN** el mock cargado, en el que todos los Medicamentos tienen la misma fecha de alta
- **WHEN** consulta con `orden=-nombre_comercial`, `orden=creado_en` y `orden=-creado_en`
- **THEN** la primera da el orden alfabético invertido
- **AND** la segunda, el orden por `id`, y la tercera, el inverso
- **AND** el orden por nombre no distingue acentos

#### Scenario: Parámetros inválidos (TK-10, criterio 6; caso 11)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `?por_pagina=500`, un `q` de 2 o de 101 caracteres, o un `tipo`, un `orden`, un `activo` o un id inválidos
- **THEN** recibe un solo `400 VALIDACION` con el código de cada parámetro: `VALOR_FUERA_DE_RANGO`, `LONGITUD_INVALIDA`, `OPCION_INVALIDA` o `TIPO_INVALIDO`
- **AND** no se consulta `medicamento`
- **AND** un `q` de 100 caracteres se acepta

#### Scenario: Un filtro que no existe o vacío (TK-10, criterio 7)

- **GIVEN** el mock cargado
- **WHEN** consulta `?presentacion_id=999`, un `presentacion_id` de 2^63 − 1 y `?q=&tipo=&orden=&principio_activo_id=&presentacion_id=`
- **THEN** las 2 primeras dan `200` con `total` 0
- **AND** la tercera da los 15 Medicamentos

#### Scenario: La forma de cada Medicamento (TK-10, criterio 8)

- **GIVEN** el mock cargado
- **WHEN** consulta `?q=hyzaar`
- **THEN** el renglón tiene exactamente `id`, `nombre_comercial`, `tipo`, `presentacion` (`id`, `nombre`), `concentracion`, `principios_activos` (`id`, `nombre`), `activo`, `creado_en` y `actualizado_en`
- **AND** los principios activos van por `id`, y las fechas, con `-06:00`

#### Scenario: Solo lectura y sin caché (TK-10, criterio 9)

- **GIVEN** una petición con o sin sesión
- **WHEN** se envía `POST`, `PUT`, `PATCH`, `DELETE` u `OPTIONS` a `/api/v1/medicamentos`
- **THEN** la respuesta es `405 METODO_NO_PERMITIDO` con `Allow: GET, HEAD`
- **AND** todas las respuestas de la consulta llevan `no-store`

#### Scenario: Sin N+1 en el catálogo (TK-10, criterio 14)

- **GIVEN** el mock cargado
- **WHEN** se consulta un filtro con 1 Medicamento y la lista de 15
- **THEN** las 2 hacen el mismo número de consultas a la base

### Requirement: Consulta del reporte mensual

`GET /api/v1/reportes/mensual` DEBE (MUST) devolver el reporte con la forma de `ReporteMensual`, sin paginar, a cualquier usuario con sesión. `anio` (2020 a 2100) y `mes` (1 a 12) son obligatorios, y `entidad_id`, opcional. Una Entidad que no existe DEBE (MUST) dar `404 NO_ENCONTRADO`.

#### Scenario: Con y sin sesión (HU-04; TK-08, criterio 1)
- **WHEN** se consulta el reporte sin sesión
- **THEN** se recibe `401 NO_AUTENTICADO`
- **AND** con sesión, `consulta.demo` y `operador.demo` reciben `200`

#### Scenario: Parámetros inválidos (TK-08, criterio 12; caso 14)
- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta con `mes=13`, un año fuera de 2020 a 2100, un texto o sin un parámetro obligatorio
- **THEN** recibe un solo `400 VALIDACION` con todos esos errores y su código, uno por parámetro
- **AND** no se calcula el reporte
- **AND** el aviso de un mes que aún no comienza no va en esa lista: se da cuando los demás parámetros son válidos

#### Scenario: Un mes que aún no comienza, por API (TK-08, criterio 12; caso 17)
- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `anio=2100&mes=1`
- **THEN** recibe `400 VALIDACION` con `VALOR_FUERA_DE_RANGO` en `mes` y "El mes aún no comienza."

#### Scenario: Una suma mayor que el máximo de un Movimiento (contrato, `TotalDelMes`)
- **GIVEN** 2 entradas de 99999999.99 Omeprazol para Carmen, cada una corregida en el mismo mes
- **WHEN** se consulta el reporte de ese mes
- **THEN** responde `200`, con 199999999.98 en entradas y en bajas, y cumple el contrato

#### Scenario: Una Entidad que no existe (HU-04; TK-08, criterio 13; caso 15)
- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `anio=2026&mes=9&entidad_id=999`
- **THEN** recibe `404 NO_ENCONTRADO` con "No existe la entidad 999."

#### Scenario: Solo lectura y sin caché (TK-08, criterio 14)
- **WHEN** se usa cualquier método distinto de `GET` y `HEAD`
- **THEN** responde `405`
- **AND** todas las respuestas llevan `no-store`

#### Scenario: El reporte coincide con las Existencias (TK-08, criterio 17; escenario 12)
- **GIVEN** el mock, una sesión de `consulta.demo` y la base usada como `app_user`
- **WHEN** se registran una entrada, una baja y una transferencia corregida, y se pide el reporte del mes real
- **THEN** sus renglones con saldo son los mismos, y en el mismo orden, que dan la API de existencias y la pantalla
- **AND** `v_conciliacion_existencia` queda vacía
