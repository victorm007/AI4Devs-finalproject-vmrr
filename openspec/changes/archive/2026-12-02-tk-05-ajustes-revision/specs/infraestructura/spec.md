## ADDED Requirements

### Requirement: Los textos de Django no cambian por una dependencia

Los textos que Django traduce al español DEBEN (MUST) ser los de Django, aunque una app instalada traiga otra traducción del mismo texto.

#### Scenario: Los textos en español son los de Django (TK-05, revisión de f734e86)

- **GIVEN** `rest_framework` instalado, que traduce de otra forma 5 textos de Django
- **WHEN** se traduce cada texto del catálogo de Django con `es-mx`
- **THEN** el resultado es el del catálogo de Django
- **AND** "This field is required." da "Este campo es obligatorio."
