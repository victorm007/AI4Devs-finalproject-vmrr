# Spec Delta

## MODIFIED Requirements

### Requirement: Parámetros validados en un solo 400

La API DEBE (MUST) validar todos los parámetros antes de consultar la base y responder un solo `400 VALIDACION` con un error por parámetro en `errores[]` (`campo`, `codigo`, `mensaje`). `q` DEBE (MUST) tener de 3 a 100 caracteres, con el mínimo medido después de quitar mayúsculas y acentos.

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
