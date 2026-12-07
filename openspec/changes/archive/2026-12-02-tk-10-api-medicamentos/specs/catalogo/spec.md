# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Principios activos en la pantalla del medicamento

El alta y el cambio de un medicamento DEBEN (MUST) incluir sus principios activos en la misma pantalla, al menos uno, elegidos con un buscador (*autocomplete*) que ignora mayúsculas y acentos. Sin ninguno, el formulario no guarda y muestra el mensaje "Un medicamento debe tener al menos un principio activo.", tanto en el alta como en el cambio.

#### Scenario: Alta con su principio activo (HB-09, criterio 2)

- **GIVEN** un usuario de *Lectura y escritura* y el principio activo "Losartán"
- **WHEN** da de alta "Losartán", genérico, 50 mg, tableta, con el principio activo "Losartán"
- **THEN** el panel redirige (`302`)
- **AND** el medicamento queda registrado con "Losartán" como su único principio activo

#### Scenario: Sin principio activo, el formulario avisa (HB-09, criterio 2)

- **GIVEN** un usuario de *Lectura y escritura*
- **WHEN** da de alta un medicamento sin ningún principio activo
- **THEN** el formulario se vuelve a mostrar (`200`) con el mensaje "Un medicamento debe tener al menos un principio activo."
- **AND** no se registra ningún medicamento

#### Scenario: Cambio sin principio activo (revisión de HB-09, hallazgo 4)

- **GIVEN** un medicamento registrado sin principios activos (por ejemplo, cargado fuera del panel)
- **WHEN** un usuario de *Lectura y escritura* lo guarda desde el panel sin elegir ninguno, con el renglón vacío o sin renglones
- **THEN** el formulario se vuelve a mostrar (`200`) con el mensaje "Un medicamento debe tener al menos un principio activo."
- **AND** el medicamento queda igual
- **AND** al elegir un principio activo, el mismo cambio se guarda (`302`)

#### Scenario: La regla se puede reutilizar fuera del panel (revisión de HB-09, hallazgo 4)

- **GIVEN** la regla de al menos un principio activo
- **WHEN** se valida una lista vacía de principios activos fuera del panel, por ejemplo desde código que guarda sin pasar por un formulario
- **THEN** se rechaza con el mensaje "Un medicamento debe tener al menos un principio activo." y el código `sin_principio_activo`
- **AND** una lista con un principio activo se acepta
- **AND** sin colección (`None`) se rechaza con el mismo mensaje y código, como caso defensivo
- **AND** un texto o una secuencia de bytes (`str`, `bytes`, `bytearray`, `memoryview`) en lugar de una colección es un error de programación (`TypeError`), no una regla de negocio

#### Scenario: El buscador de principios activos ignora los acentos (HB-09, descripción técnica)

- **GIVEN** un usuario de *Lectura y escritura* y el principio activo "Losartán"
- **WHEN** el buscador del campo principio activo pide "losartan"
- **THEN** la respuesta incluye "Losartán"

#### Scenario: La API de la V2 exige lo mismo (TK-10, pendiente 3)

- **GIVEN** el contrato de `POST` y `PATCH /medicamentos`, que son de la V2
- **WHEN** se valida una lista vacía contra el esquema de `principios_activos_ids`
- **THEN** la rechaza
- **AND** el contrato dice que el error es `errores[].codigo = CAMPO_VACIO`, con el mismo mensaje del panel
