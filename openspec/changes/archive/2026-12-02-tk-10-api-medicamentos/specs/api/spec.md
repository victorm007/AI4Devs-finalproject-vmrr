# Spec Delta

## ADDED Requirements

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
