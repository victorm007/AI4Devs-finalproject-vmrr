## MODIFIED Requirements

### Requirement: Parámetros validados en un solo 400

La API DEBE (MUST) validar todos los parámetros antes de consultar Existencias y responder un solo `400 VALIDACION` con un error por parámetro en `errores[]` (`campo`, `codigo`, `mensaje`). `q` DEBE (MUST) tener de 3 a 100 caracteres, con el mínimo medido después de quitar mayúsculas y acentos.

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
- **WHEN** consulta `?pagina=abc&pagina=1`, `?pagina=1&pagina=abc`, `?por_pagina=1_0` y `?por_pagina=5.0`
- **THEN** de un parámetro repetido vale el último: la primera da `200` y la segunda, `400` con `TIPO_INVALIDO`
- **AND** las otras 2 dan `200` con `por_pagina` 10 y 5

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
