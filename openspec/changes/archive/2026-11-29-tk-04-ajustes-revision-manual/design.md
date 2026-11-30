# Design

## Context

Ver `proposal.md` (Why). Lo que ya existe:

- `campo_nota()` (`apps/inventario/forms.py`) arma la nota de los 4 formularios, sin `max_length`. `movimiento.nota` es `text` y `services._limpiar_nota` solo recorta.
- `_movimiento_form.html` lleva "Cancelar" fijo a `inventario:existencias`; `_correccion_form.html`, a `url_volver` (el historial de la Entidad del original, `CorreccionView.url_volver()`).
- El `<form>` usa `action` y `hx-post` con `request.get_full_path`: la consulta de la URL (prellenado y, ahora, `volver`) se conserva al responder con errores.
- En el fragmento de Existencias y en el del historial, `request.get_full_path` es la URL con los filtros que pidió HTMX (la misma que publica `hx-push-url`).

## Goals / Non-Goals

**Goals:**
- Igualar el límite de la nota al contrato de la API sin tocar `services.py` ni el esquema.
- Que "Cancelar" regrese a donde estaba el usuario sin JavaScript (no `history.back()`, que violaría la CSP en línea y no sirve si se entró por un enlace).

**Non-Goals:**
- Cambiar el destino de guardar (PRG al historial, punto de integración 15).

## Decisions

1. **`LARGO_NOTA = 1000`** en `forms.py`, con `max_length=LARGO_NOTA` en `campo_nota()`. Django agrega `maxlength` al `<textarea>` y su `MaxLengthValidator` da el mensaje en español. *Alternativa descartada:* un `CHECK (length(nota) <= 1000)` en la base, que pide una migración del esquema de TK-01 y no lo justifica una regla de formato con 1 a 3 usuarios; tampoco se valida en `services.py` (pendiente de TK-05 para la V2), como la cantidad.
2. **`volver` se valida en la vista** con `url_has_allowed_host_and_scheme(volver, allowed_hosts={request.get_host()}, require_https=request.is_secure())` y además debe empezar con `/` y no con `//` (solo rutas relativas del sitio). Se expone en el contexto como `url_cancelar`. *Alternativa descartada:* la cabecera `Referer`, que el navegador puede omitir y que ya cambió tras un envío con errores.
3. **Quién agrega `volver`:** `_resultados.html` (acciones "Entrada", "Transferir" y "Baja"; "Historial" no tiene "Cancelar") y `_historial_resultados.html` ("Corregir"), con `&amp;volver={{ request.get_full_path|urlencode }}`. Sin consultas extra (`test_sin_n_mas_1` de TK-03).
4. **Destino por omisión:** formularios → `inventario:existencias`; Corrección → `url_volver()` (el historial de la Entidad del original). Guardar sigue usando `url_historial()` / `url_volver()`, sin mirar `volver`.
5. **`volver` no es un campo:** `get_initial` solo toma las claves que son campos del formulario, así que no se prellena nada con él.

## Risks / Trade-offs

- [Redirección abierta con un `volver` externo] → Solo es un `href` de "Cancelar", y aun así se valida (decisión 2) con un test de `https://…` y de `//…`.
- [Una URL de `volver` muy larga] → Viene de la propia pantalla (`get_full_path` de Existencias o del historial, con filtros acotados), y Django ya limita la petición.
