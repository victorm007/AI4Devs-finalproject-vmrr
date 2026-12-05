# Design

## Context

TK-07 dejó el detalle del conteo como una cuadrícula por renglón (ADR-0028), y TK-09, las piezas de impresión (punto de integración 14): `templates/impresion/` (`_encabezado.html`, `_confidencial.html`, `_firmas.html`), `static/css/impresion.css` y `static/js/impresion.js`, más una tabla única `tabla-impresa` con `d-print-table` que repite `thead` y `tfoot` en cada hoja. `renglones_del_conteo` (punto 12) da hoy, de un conteo `CERRADO`, solo lo capturado: lo que nadie contó desaparece. HU-05 (reglas del 3 de diciembre de 2026) pide decirlo, con lo registrado al cerrar, y que un conteo en proceso no se imprima. La guía de TK-11 (`docs/tickets/TK-11-conteo-impreso.md`) ya se ejecutó en una copia; este diseño resume sus decisiones (sección 0.6).

## Goals / Non-Goals

**Goals:**
- La hoja impresa de un conteo cerrado, en el detalle y sin URL nueva.
- Lo no contado en la pantalla y en la hoja, sin romper la captura a ciegas (HU-03).
- Un conteo en proceso no se imprime y su HTML no trae la hoja.
- `_firmas.html` y la hoja de estilos sirven a las 2 hojas (reporte y conteo) sin cambiar el reporte.

**Non-Goals:**
- Guardar lo no contado en la base, generar PDF en el servidor, saber quién capturó cada renglón, cancelar conteos (TK-12) y la API de conteos (V2).

## Decisions

1. **Lo no contado se calcula al leer, no se guarda.** `_registrado_al_cerrar` (consulta 2d de la sección 3.3 del readme) suma los Movimientos de la Entidad con `fecha_hora <= cerrado_en`: lo que llega (destino = Entidad) suma, lo demás resta. Los Movimientos son inmutables (ADR-0012), así que el resultado no cambia. Alternativa descartada: guardarlo al cerrar (migración de `detalle_conteo`, cambio de `cerrar_conteo`, de `tg_detalle_conteo_cerrado`, de `listar_conteos` y migración de datos). No contradice ADR-0015: la foto es la de lo contado; lo no contado no tiene foto, y el conteo sigue sin ajustar existencias.
2. **La lista de lo no contado sale de los Movimientos hasta el cierre,** no de las filas de `existencia` de hoy: un Medicamento que llegó después no sale. Incluye los que suman 0 (Tempra).
3. **El instante del cierre cuenta** (`<=`), como la foto de `cargar_mock.sql`.
4. **El estado y el cierre los lee la base, en la misma consulta** (`Subquery` del conteo `CERRADO`), y lo capturado se excluye con `~Exists(detalle_conteo)`: una instancia vieja o una captura a media petición no producen un no contado falso. Con el conteo `EN_PROCESO` la subconsulta es `NULL` y no hay no contados.
5. **`Renglon.no_contado` es un concepto nuevo;** `pendiente` pasa a ser `cantidad_fisica is None and not no_contado`. Un no contado nunca lleva campo (`ConteoMixin.fila`), y la confirmación del cierre cuenta como capturado solo lo que tiene `cantidad_fisica`.
6. **Consultas:** 3 en proceso (capturados, pendientes y la 2d, vacía) y 4 cerrado con algo no contado; sin N+1. La 2d usa `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha` (ADR-0018); sin índices nuevos.
7. **La hoja es una tabla solo para imprimir** (`d-none d-print-table`), dibujada solo con el conteo cerrado; la pantalla va en `d-print-none`. Un conteo en proceso imprime solo el aviso (`d-none d-print-block`): las clases de Bootstrap ya son de `@media print`. Sin `.badge` ni color en la hoja: la diferencia con signo y palabra.
8. **La nota va una vez,** en el primer renglón del cuerpo. La aclaración de lo no contado va en `tfoot`, que se repite en cada hoja.
9. **`_firmas.html` recibe `primera_firma`** ("Elaboró (nombre y firma)" por omisión; el conteo pasa "Contó (nombre y firma)"). `.fila-entidad` pasa a `static/css/reporte.css`, que solo carga el reporte.
10. **Permisos:** sin cambios (`view_conteofisico`, punto 18). Lo registrado al cerrar se ve sin `inventario.view_movimiento`: es una cifra del conteo que se firma, y HU-05 pide no ocultar ninguna cantidad.
11. **CSP (ADR-0002, ADR-0029):** ningún script ni estilo en línea; el botón usa `data-imprimir` e `impresion.js` sin cambios.

## Risks / Trade-offs

- **La ventana de un Movimiento que confirma después del cierre con `fecha_hora` anterior** (milisegundos): una pantalla abierta no lo ve; la siguiente sí. Aceptado (decisión 3 de la guía).
- **La 2d suma todo el historial de la Entidad** en cada lectura de un conteo cerrado; su `EXPLAIN` prueba que los índices sirven, no que el planificador los elija con un año de datos (pendiente "Sin ticket").
- **"Contó:" es quien inició el conteo,** no quien capturó (limitación aceptada por el usuario el 4 de diciembre de 2026).
- **Los tests de "después del cierre"** cierran el conteo 2 con `ejecutar_sql` en una hora fija, para no depender del reloj de Docker en Windows.
