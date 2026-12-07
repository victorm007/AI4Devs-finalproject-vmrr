# Design

## Context

Ver `proposal.md` (Why). Lo que condiciona el arreglo, comprobado en `app/static/js/vendor/htmx.min.js` (HTMX 2.0.11):

- Con `historyCacheSize <= 0`, HTMX borra `htmx-history-cache` de `sessionStorage` y nunca guarda instantáneas. Así, cada "Atrás" sobre una entrada que HTMX puso con `hx-push-url` es un fallo de caché.
- Ante un fallo de caché, `restoreHistory` hace `location.reload(true)` si `refreshOnHistoryMiss` es `true`; si no, `loadHistoryFromServer`, que pide la URL con `HX-History-Restore-Request` y pone en `body` lo que reciba, sin mirar `HX-Redirect`.
- `ExistenciasView.handle_no_permission` responde `HX-Redirect` a toda petición con `HX-Request` sin sesión, también a la restauración del historial.
- `_es_fragmento()` ya distingue la búsqueda en vivo (`HX-Request` sin `HX-History-Restore-Request`) de la restauración.

## Goals / Non-Goals

**Goals:**
- Que "Atrás" sin sesión termine en el login, y con sesión, en la búsqueda anterior.
- Que los tests fallen hoy por el motivo del hallazgo, no por otro.

**Non-Goals:**
- Volver a guardar instantáneas de HTMX: ADR-0021 y la revisión de TK-03 (m2) piden que no queden Existencias en el navegador.
- Cambiar la paginación fuera de rango (menor 2) o el *mixin* de caché (menor 4): van a `pendientes.md`.

## Decisions

1. **`refreshOnHistoryMiss: true` en `htmx-config` (`base.html`).**
   - Con "Atrás", el navegador recarga la URL anterior como una navegación normal, sin cabeceras de HTMX.
   - Con sesión llega la página completa. Sin sesión, `LoginRequiredMixin` responde el `302` al login con `next`.
   - Vale para todas las pantallas que hereden `base.html`, como `historyCacheSize`.
   - *Alternativa descartada:* dejar `loadHistoryFromServer` y responder a la restauración sin sesión con el login dentro de la página. La URL seguiría siendo la de Existencias, y el `next` del formulario dependería de la plantilla.
2. **La restauración del historial sin sesión responde el `302` al login (segunda barrera).**
   - `handle_no_permission` usa `HX-Redirect` solo si `_es_fragmento()`. Una restauración del historial cae en el `302` de Django.
   - Hoy HTMX ya no pide la restauración (decisión 1). Pero si alguien quita `refreshOnHistoryMiss`, el XHR sigue el `302` y HTMX muestra el login en lugar de una página en blanco.
   - *Alternativa descartada:* solo la decisión 1. Un cambio de configuración volvería a dejar la página en blanco sin que falle ningún test `http`.
3. **Pruebas.**
   - `http`: la restauración sin sesión da `302` con `next=/existencias/?q=losartan` y sin `HX-Redirect`; `htmx-config` trae `refreshOnHistoryMiss: true`.
   - e2e: "Atrás con la sesión cerrada fuera de la página" exige la URL del login con la búsqueda en `next` y el campo de usuario visible.
   - e2e nuevo, "Atrás con la sesión activa": pone una marca en `window`, hace 2 búsquedas y pulsa "Atrás". Exige "losartan" en el campo, 3 renglones, `q=losartan` en la URL y que la marca haya desaparecido (la página se recargó). Hoy `loadHistoryFromServer` cambia el `body` sin recargar, así que la marca sigue y el test falla.
4. **Documentación.**
   - La ficha de TK-03 en el readme: el orden con los desempates del selector, el `hx-trigger` con `submit`, Enter y `refreshOnHistoryMiss`.
   - ADR-0002: se suma `refreshOnHistoryMiss: true` a la línea de actualización del 2026-11-28; no cambia la decisión.
   - Guías: en la de TK-03, el código de `_aviso.html`, `_resultados.html`, el `hx-trigger` del formulario, el test del fragmento y la tabla "Si te bloqueas"; en la de HB-03, `testpaths`. Se suma a la guía de TK-03 una tabla de estos ajustes.
   - El requisito del `Makefile` recupera la cláusula "sin los e2e" con el texto de TK-03. Sigue pasando de 500 caracteres: el pendiente de partirlo se queda en "Al tocar el archivo", con su largo actualizado.
   - Los artefactos archivados y las respuestas ya registradas del transcript son historia y no se reescriben.

## Risks / Trade-offs

- [Con `refreshOnHistoryMiss`, "Atrás" siempre hace una navegación completa] → es una página de servidor: con el mock tarda poco, y ya pasaba por el servidor con `historyCacheSize: 0`. Se pierde la posición del desplazamiento dentro de la página.
- [`location.reload` vuelve a pedir los estáticos] → con `expires 7d` en nginx, el navegador los toma de su caché.
- [El e2e de la marca en `window` mide cómo se restaura, no solo qué se ve] → es justo la decisión 1: sin la recarga, la página en blanco vuelve con la sesión cerrada.
