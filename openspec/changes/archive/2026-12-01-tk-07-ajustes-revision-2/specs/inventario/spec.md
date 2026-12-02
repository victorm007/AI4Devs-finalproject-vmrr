## MODIFIED Requirements

### Requirement: Formularios prellenados por la URL

`GET /inventario/entradas/`, `/inventario/transferencias/` y `/inventario/bajas/` DEBEN (MUST) aceptar como parámetros los nombres de sus campos (`origen`, `destino`, `medicamento`, `cantidad`, `origen_entrada`, `entregado_por`, `motivo_baja`, `nota`) y abrir el formulario con esos valores (punto de integración 15). Con `siguiente`, una ruta del mismo sitio, al guardar DEBEN (MUST) volver a ella y no al historial.

#### Scenario: Prellenado por la URL (punto de integración 15)

- **WHEN** abro `/inventario/bajas/?origen=1&medicamento=5&cantidad=1&nota=Diferencia%20del%20conteo%20%232`
- **THEN** el formulario trae elegidos el Hogar y Omeprazol, la cantidad 1 y la nota "Diferencia del conteo #2"

#### Scenario: Volver a siguiente al guardar (TK-07, revisión manual)

- **WHEN** guardo una baja abierta con `?siguiente=/conteos/2/`
- **THEN** la respuesta es `302` a `/conteos/2/`, con el mensaje de éxito
- **AND** con `siguiente=https://otro.example/`, o sin `siguiente`, vuelve al historial de la Entidad, como antes
