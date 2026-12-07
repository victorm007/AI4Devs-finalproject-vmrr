# Design

## Context

Ver `proposal.md` (Why) y el comentario de la revisión en el PR #3. Lo que condiciona el diseño:

- `FormularioBootstrap.add_error` (`forms.py`) ya marca `aria-invalid` e `is-invalid` en cada campo con error, también con los errores del servicio.
- La CSP no permite JavaScript en línea (ADR-0002): el foco no se puede mover con `hx-on`. HTMX 2 enfoca, después de un intercambio, el elemento con `autofocus` del contenido nuevo.
- `CorreccionView.movimiento` es una `cached_property` que se lee antes de llamar al servicio: tras un `MovimientoYaCorregido`, su `tiene_correccion` está desactualizado.
- `buscar_existencias` ya hace `select_related` de la Entidad y su Residente: `e.entidad.activa` no agrega consultas.

## Goals / Non-Goals

**Goals:** atender los 8 menores y los *nits* 1, 3, 4 y 5 sin tocar `services.py`, el esquema ni los puntos de integración.

**Non-Goals:** los *nits* 2 y 6 (en `pendientes.md`).

## Decisions

1. **M1:** `origen_entrada` con `choices=[("", "---------"), *Movimiento.OrigenEntrada.choices]` (sigue `required=True`). *Alternativa descartada:* botones de opción, que cambian el diseño de la pantalla.
2. **M2:** solo tests: la vista ya traduce `DatoInvalido` y `CAMPO_DEL_ERROR`. El saldo máximo se prueba con el servicio real; los 3 errores de carrera, con `monkeypatch` del servicio que llama la vista (`services.registrar_entrada`, `transferir` y `dar_de_baja`).
3. **M3:** `NotaField(forms.CharField)` con `to_python` que cambia `\r\n` (y `\r` suelto) por `\n` antes de validar el largo; `campo_nota()` lo usa.
4. **M5:** en `app.css`, `min-height: 44px` (con `display: inline-flex; align-items: center`) para `.pagination .page-link` y los botones de `#correccion`.
5. **M6:** la parte que cambia de `correccion.html` (el aviso, el efecto y el formulario) pasa a `_correccion.html`, dentro de `<div id="correccion">`. El `<form>` apunta `hx-target="#correccion"` y `hx-swap="outerHTML"`, y el fragmento de la vista es `_correccion.html`. Con un error del servicio, la vista borra la `cached_property` (`self.__dict__.pop("movimiento", None)`) antes de responder, para leer el estado actual. *Alternativa descartada:* responder la página completa a HTMX, que metería `<html>` dentro del formulario.
6. **M7:** el texto de los errores de cada campo va en un contenedor `id="error-<campo>"` con `role="alert"` (se conserva `data-test="error-<campo>"` en cada error). `FormularioBootstrap.add_error` pone `aria-describedby="error-<campo>"` en el control con error y `autofocus` solo en el primero, en el orden de los campos.
7. **M8:** `MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"` en `config/settings/base.py`.
8. **N1:** `HistorialView` toma `entidad` y `medicamento` de `form.cleaned_data.get(...)` después de `is_valid()`: un campo inválido no está en `cleaned_data` y se ignora.
9. **N5:** en `_resultados.html`, "Entrada" dentro de `{% if e.entidad.activa %}`.

## Risks / Trade-offs

- [El `autofocus` no lo aplica HTMX en algún navegador] → El e2e comprueba el foco en Chromium; Firefox, en la revisión manual. Sin el foco, el error sigue anunciado (`role="alert"`).
- [Mover el bloque a `_correccion.html` rompe un test de TK-04 que busque el fragmento `#formulario-correccion`] → Se conserva el `id` del `<form>`; si un test congelado depende del fragmento anterior, es una disputa.
