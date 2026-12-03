# Spec Delta

## MODIFIED Requirements

### Requirement: Una sola búsqueda por texto del catálogo

La búsqueda por texto de Medicamentos DEBE (MUST) vivir en `catalogo/selectors.py` y usarse desde la pantalla de Existencias y las 2 consultas de la API. El panel `/admin/` tiene la suya, por palabras (ADR-0017, precisión de HB-09). Cada rama DEBE (MUST) filtrar `activo` y comparar con `f_unaccent(lower(...))`, unidas con `UNION`, para que PostgreSQL use los índices trigram (ADR-0017).

#### Scenario: Existencias da lo mismo que antes (TK-10, criterio 10)

- **GIVEN** el mock cargado y los tests de Existencias anteriores a este ticket, sin editar
- **WHEN** se consultan la pantalla y `GET /api/v1/existencias` con la búsqueda ya movida
- **THEN** dan los mismos renglones, saldos y orden que antes

#### Scenario: La búsqueda conserva la forma que usan los índices (TK-10, criterio 11)

- **GIVEN** la búsqueda de "Losartán" en el catálogo, en la API de medicamentos y en Existencias
- **WHEN** se revisa el SQL de las 3
- **THEN** cada rama filtra `activo` y compara con `f_unaccent(lower(...))`
- **AND** las 2 ramas se unen con un solo `UNION`, sin `OR`
- **AND** si una rama pierde `activo` o `f_unaccent(lower(...))`, falla un test que corre en cada PR

#### Scenario: Ninguna otra app copia la búsqueda (TK-10, criterio 11)

- **GIVEN** el código de todas las apps, sin tests ni migraciones
- **WHEN** se buscan las comparaciones por "contiene"
- **THEN** solo las tienen la búsqueda del catálogo y la del panel `/admin/`
- **AND** Existencias usa la del catálogo
- **AND** la del catálogo no depende de `inventario`

#### Scenario: Los índices con un catálogo grande (TK-10, criterio 13)

- **GIVEN** 5000 Medicamentos vigentes más, cada uno con su principio activo
- **WHEN** se obtiene el plan de la búsqueda de "losartan" en el catálogo y en Existencias
- **THEN** los 2 usan `ix_medicamento_nombre_trgm` e `ix_principio_activo_trgm`

#### Scenario: Las 3 consultas encuentran lo mismo (TK-10, criterio 15; escenario 11)

- **GIVEN** el mock cargado, una sesión de `consulta.demo` y la base usada como `app_user`
- **WHEN** se registra una entrada de 30 Hyzaar a Carmen y se busca "LOSARTÁN" en las 2 consultas de la API y en la pantalla de Existencias
- **THEN** las 3 encuentran Cozaar, Hyzaar y Losartán
- **AND** `v_conciliacion_existencia` queda vacía

#### Scenario: La forma del SQL también con los dados de baja (TK-10, revisión de 2a78ed1, M3)

- **GIVEN** la búsqueda de "Losartán" entre los Medicamentos dados de baja
- **WHEN** se revisa su SQL
- **THEN** las 2 ramas filtran los que no están vigentes, comparan con `f_unaccent(lower(...))` y se unen con un solo `UNION`

#### Scenario: Una copia escrita de otra forma también se detecta (TK-10, revisión de 2a78ed1, M3)

- **GIVEN** código que busca texto con "empieza con", "termina con", expresiones regulares, semejanza de trigramas o SQL directo
- **WHEN** lo revisa el test de la búsqueda única
- **THEN** lo detecta
- **AND** también detecta una tercera comparación por "contiene" dentro de la búsqueda del catálogo

#### Scenario: Las consultas usan el resultado de la búsqueda (TK-10, revisión de 2a78ed1, M3)

- **GIVEN** una búsqueda por texto que no encuentra ningún Medicamento
- **WHEN** se busca "losartan" en el catálogo y en Existencias
- **THEN** las 2 consultas quedan vacías
