# Ajustes de la revisión adversarial de TK-04

**Historia:** HU-01 · **Ticket:** TK-04 · **Épica:** EP-02

## Why

La revisión adversarial de `73e8b1d` (PR #3) no encontró bloqueantes ni mayores ni contradicciones con los ADR, pero dejó 8 menores y 6 *nits*. El usuario decidió atender los 8 menores y los *nits* 1, 3, 4 y 5. Los *nits* 2 y 6 pasaron a `docs/tickets/pendientes.md` (TK-07, TK-08 y "Al tocar el archivo"). La ficha de TK-04 (readme, sección 6, descripción técnica 2 a 8) ya recoge las decisiones.

## What Changes

- **M1 · "Quién lo entregó" obligatorio de verdad:** sin opción elegida de antemano; vacío, "Este campo es obligatorio." y no se guarda nada.
- **M2 · Errores del servicio en su campo, con test:**
  - Una Entrada que dejaría el saldo por encima de 99999999.99 muestra el mensaje de `CantidadInvalida` en "Cantidad", sin crear el Movimiento.
  - `EntidadInactiva`, `MedicamentoInactivo` y `MotivoReservado` (que solo aparecen por una carrera entre el formulario y el servicio) van a su campo.
- **M3 · Nota con saltos de línea:** cada salto cuenta como 1 carácter, igual que el `maxlength` del navegador, y `\r\n` se guarda como `\n`.
- **M4 · Texto:** el docstring de `forms.py` y el requisito "Errores del servicio junto a su campo" aclaran que filtrar las listas es ayuda de interfaz y que el servicio vuelve a validar.
- **M5 · 44 px** también en la paginación (historial y Existencias) y en los botones de la corrección.
- **M6 · Corrección por HTMX:** un error del servicio vuelve a dibujar el efecto y el formulario juntos, con el estado actual del Movimiento: si otro usuario ya lo corrigió, la pantalla lo dice y no ofrece el botón.
- **M7 · Errores accesibles:** el campo con error lleva `aria-describedby` hacia su texto, que tiene `role="alert"`, y el primero recibe el foco (`autofocus`), también después de un envío con HTMX.
- **M8 · Mensajes en la sesión:** `MESSAGE_STORAGE` con `SessionStorage`, para que el nombre del Residente no viaje en una cookie.
- **N1 · Historial:** un filtro de Medicamento inválido se ignora y se conserva la Entidad.
- **N3 · e2e:** doble clic en "Guardar" de una Entrada.
- **N4 · Textos:** el docstring de `test_integracion.py` y `CLAUDE.md` incluyen TK-04 en la prueba de integración.
- **N5 · Existencias:** "Entrada" solo aparece en los renglones de una Entidad activa.
- **Pendientes:** se quita el de la rama `except DatoInvalido` (queda cubierta por M2).

**Fuera de alcance:** los *nits* 2 y 6 (en `pendientes.md`), los cambios en `services.py` y en el esquema.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: el origen de la Entrada obligatorio, la nota con saltos de línea, los errores del servicio en su campo (también el saldo máximo y los que llegan por carrera), los controles de 44 px de la paginación y la corrección, el error de la corrección por HTMX, los errores accesibles con foco, los mensajes en la sesión, el filtro inválido del historial, el doble clic en una Entrada y "Entrada" solo para entidades activas.

## Impact

- **Código:** `apps/inventario/forms.py`, `views.py`, las plantillas `_movimiento_form.html`, `_correccion_form.html`, `correccion.html`, `_resultados.html` y `_historial_resultados.html`, `static/css/app.css` y `config/settings/base.py` (`MESSAGE_STORAGE`). Sin migraciones ni dependencias.
- **Puntos de integración:** ninguno cambia (15, 16 y 17 siguen igual).
- **ADR:** ADR-0002 (HTMX, sin JavaScript propio: el foco con `autofocus`), ADR-0011 (las reglas siguen en `services.py`), ADR-0021 (autorización) y ADR-0023 (tests contra PostgreSQL, como `app_user`).
