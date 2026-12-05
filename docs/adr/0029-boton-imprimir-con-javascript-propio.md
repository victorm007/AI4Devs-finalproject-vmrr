# ADR-0029 · Botón "Imprimir" con JavaScript propio

- **Estado:** Aceptado
- **Fecha:** 2026-12-03
- **Actualización:** 2026-12-03, revisión de `4d6fd97`: "el conteo cerrado" pasa a "el detalle del conteo", que es la pantalla que carga el archivo. No cambia la decisión. Se hizo antes del *merge*, en el mismo PR #3 que creó este ADR; desde el *merge*, el texto ya no se reescribe.
- **Supersede a:** en parte [ADR-0002](0002-renderizado-en-servidor-con-htmx.md), solo en el botón "Imprimir" y en una de sus **Consecuencias negativas**: "Toda interactividad nueva tiene que resolverse con HTMX y sin JavaScript en línea". El botón usa JavaScript propio, servido desde `static/`. La segunda mitad, "sin JavaScript en línea", sigue vigente.
- **Capabilities afectadas:** `reportes`, `conteos`
- **Fuentes:** `readme.md` §5 (HU-04 y HU-05, "Impresión") y §6 (TK-09, TK-11 y punto de integración 14); ADR-0028, que hizo una excepción parecida para el conteo

## Contexto

HU-04 pide un botón "Imprimir" que abra el diálogo de impresión del navegador. HU-05 pedirá lo mismo para el conteo cerrado.

HTMX no puede abrir ese diálogo: solo pide datos al servidor y cambia partes de la página. La única forma es llamar a `window.print()`, que es JavaScript. ADR-0002 dice que toda interactividad nueva se resuelve con HTMX, y la excepción de ADR-0028 vale solo para el conteo.

## Decisión

- **Un solo archivo propio,** `static/js/impresion.js`. Al pulsar un elemento con el atributo `data-imprimir`, llama a `window.print()`. No hace nada más.
- **Sin JavaScript en línea:** ni `<script>` con código ni `onclick`. La CSP no cambia.
- **Solo lo cargan las pantallas que se imprimen:** el reporte mensual (TK-09) y el detalle del conteo (TK-11).
- **Lo que se imprime es la misma página HTML.** La hoja de estilos `static/css/impresion.css` decide qué se ve en el papel. El servidor no genera PDF.

El resto de ADR-0002 sigue vigente: páginas renderizadas en el servidor, filtros con HTMX, cero SPA, tabla en el escritorio y tarjetas en el celular.

## Alternativas consideradas

- **Solo `Ctrl+P` o el menú del navegador, sin botón.** Descartada: HU-04 pide el botón, y en un celular imprimir desde el menú no es fácil de encontrar.
- **`onclick` o `hx-on`.** Descartada: es JavaScript en línea, y la CSP lo bloquea.
- **Generar un PDF en el servidor.** Descartada por el readme (§1.2): HU-04 imprime la misma página.

## Consecuencias

**Positivas:**
- El botón funciona con la CSP actual y también cuando HTMX reemplaza el reporte.
- TK-11 reutiliza el mismo archivo.

**Negativas:**
- Es el segundo JavaScript propio del proyecto, después de `avisos.js`.
- Sin JavaScript, el botón no hace nada. Se puede imprimir desde el menú del navegador, y la hoja sale igual.
