# Ajustes de la revisión manual de TK-04

**Historia:** HU-01 · **Ticket:** TK-04 · **Épica:** EP-02

## Why

La revisión manual de TK-04 en el navegador (escritorio y celular) pasó todos los casos y dejó 2 observaciones del usuario:

1. **La nota no tiene límite** en ningún formulario (Entrada, Transferencia, Baja y Corrección), aunque el contrato de la API fija `maxLength: 1000` en el esquema `Nota` (`docs/api/openapi.yaml`): la pantalla acepta notas que la API V2 rechazaría. 1000 caracteres alcanzan para un par de párrafos de una nota operativa (decisión del usuario).
2. **"Cancelar" pierde los filtros:** desde la acción de un renglón de Existencias, "Cancelar" lleva a `/existencias/` sin la búsqueda; "Atrás" del navegador sí la conserva. Pasa igual en la Corrección abierta desde el historial con un filtro.

La ficha de TK-04 (readme, sección 6, descripción técnica 2, 3 y 5) y el punto de integración 15 ya recogen las 2 decisiones.

## What Changes

- **Nota de hasta 1000 caracteres** en los 4 formularios: el navegador no deja escribir más (`maxlength`) y el servidor rechaza un `POST` más largo con el error en "Nota", sin guardar nada. La columna `movimiento.nota` sigue siendo `text` y `services.py` no cambia (la regla para la API V2 queda en el pendiente de TK-05).
- **Parámetro `volver`:** las acciones de cada renglón de Existencias ("Entrada", "Transferir" y "Baja") y "Corregir" del historial llevan la URL de la pantalla actual, con sus filtros y su página. "Cancelar" vuelve ahí si es una ruta del mismo sitio; si no, o sin `volver`, va a Existencias (formularios) o al historial de la Entidad del movimiento (corrección). Guardar no cambia: sigue yendo al historial de la Entidad (*Post/Redirect/Get*).
- **Pruebas:** tests de formulario (nota de 1000 y de 1001 caracteres), de vista (`volver` con filtros, sin `volver`, con una URL de otro sitio, conservado tras un error, en las acciones por renglón y en "Corregir") y un e2e de "Cancelar" que regresa a la búsqueda.

**Fuera de alcance:** la validación del largo de la nota en `services.py` y en la base (pendiente de TK-05/V2), y volver al conteo después de guardar (TK-07, que usará `volver` para "Cancelar").

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: se agregan el largo máximo de la nota en los formularios de Movimientos y el regreso de "Cancelar" a la pantalla de origen.

## Impact

- **Código:** `apps/inventario/forms.py` (`campo_nota`), `apps/inventario/views.py` (la URL de "Cancelar" en `RegistrarMovimientoView` y `CorreccionView`), `_movimiento_form.html`, `_correccion_form.html`, `_resultados.html` y `_historial_resultados.html`. Sin migraciones ni dependencias.
- **Puntos de integración:** el 15 suma `volver` (TK-07 lo usará para volver al conteo).
- **ADR:** ADR-0002 (PRG, sin JavaScript propio), ADR-0011 (las reglas de negocio siguen en `services.py`; el largo de la nota es formato) y ADR-0019 (el contrato `openapi.yaml` manda en el límite de 1000).
