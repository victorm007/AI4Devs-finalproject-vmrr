# Design · TK-09

## Context

Ver proposal.md (Why). Las cifras salen de `reporte_mensual` (TK-08, punto 13). El código de referencia está en `docs/tickets/TK-09-pantalla-reporte.md`, secciones 2 y 3, y ya se ejecutó en una copia del repositorio.

## Goals / Non-Goals

**Goals:** las mismas cifras que la API; una hoja completa y lista para firmar; piezas de impresión que TK-11 pueda reutilizar.

**Non-Goals:** el conteo impreso (TK-11) y cualquier cambio al selector o a la API.

## Decisions

Las 17 decisiones de la guía (sección 0.6) siguen vigentes. Las que fijan la forma del código:

1. **Todo lo impreso va en una sola tabla:** el encabezado en `thead`, el aviso en `tfoot` y las firmas en el último renglón. Los navegadores repiten `thead` y `tfoot` en cada hoja. Alternativa descartada: `position: fixed`, que tapa renglones.
2. **Un filtro inválido da un aviso y ningún reporte.** Por eso el formulario lleva `novalidate`: sin él, HTMX no envía un año inválido y queda a la vista el reporte anterior.
3. **El mes anterior se usa solo si faltan el mes y el año.** Si llega uno solo, falta el otro.
4. **La vista no pasa `hoy` al selector.** Los tests usan meses que ya terminaron.
5. **El motivo se muestra con su descripción,** como en el historial.
6. **El botón usa JavaScript propio** (ADR-0029): HTMX no puede abrir el diálogo de impresión.
7. **La tabla lleva `d-print-table` y las tarjetas `d-print-none`.** La hoja carta mide 725 px útiles: con solo `d-md-table` (desde 768 px) saldría vacía.
8. **El nombre del usuario en el menú no tiene ancho fijo.** Se recorta solo si no cabe. Alternativa descartada: recortarlo entre 1200 y 1399 px, como proponía el pendiente, porque dependía de la fuente.
9. **`pypdf` 7.2.0, solo para pruebas.** `emulate_media` no muestra hojas: solo el PDF prueba lo que se repite en cada una.
10. **El Hogar se lee con `hogar()`,** en `apps/entidades/selectors.py`, porque TK-11 también lo necesita.
11. **El texto de los renglones impresos mide 12 pt, y ninguno, menos de 10.5 pt** (decisión 17, pedida por el usuario). Septiembre de todas las Entidades ocupa 2 hojas en lugar de 1.

## Risks / Trade-offs

- [Una hoja sale sin encabezado o sin aviso] → el PDF se lee en 40 largos distintos.
- [Otro navegador imprime distinto] → los tests solo usan Chromium; Firefox, un celular y el papel se revisan a mano.
- [El menú no cabe con la fuente del CI] → se mide con DejaVu Sans.
- [Falla la petición de un filtro] → queda el reporte anterior, y el encabezado dice siempre el mes que se ve.

## Migration Plan

No hay migraciones. Se reconstruye la imagen, por `pypdf`, y se corre `collectstatic`. Para volver atrás, basta con revertir el commit.
