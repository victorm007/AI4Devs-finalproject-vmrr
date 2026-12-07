# Ajustes de la revisión adversarial de TK-07, parte 1

**Historia:** HU-03 · **Ticket:** TK-07 · **Épica:** EP-04

## Why

La revisión adversarial de `db36a5b` (PR #3), la parte 1 de TK-07, es aprobable: no tiene *blockers* ni *majors*, ni contradice ningún ADR. Dejó 6 menores y 6 *nits*, casi todos de tests que no fallarían si se rompe un requisito. El usuario decidió atenderlos antes de empezar la parte 2. Los *nits* del menú (n3 y n4) van a la parte 2, que ya mide el celular y el menú, y el n5 a "Al tocar el archivo".

## What Changes

- **m1 · Permisos parciales con test.**
  - Con `view_conteofisico` y sin `inventario.view_movimiento`, el detalle no muestra "Movimientos del período" y esa pantalla responde `403`.
  - Sin grupo, el detalle, los movimientos y un conteo inexistente responden `403`.
- **m2 · Requisitos con un test que falla si se rompen.**
  - La lista: las columnas "Capturados" y "Con diferencia" (con `data-test`) y la paginación de 20.
  - El detalle: la marca "Dado de baja" (con `data-test`).
  - Los Movimientos del período: la fecha, el tipo y la cantidad de cada Movimiento.
- **m3 · El N+1 del detalle cuenta un pendiente.** El renglón que se agrega es un pendiente, no un capturado.
- **m5 · Aviso al llegar al tope de 50 Movimientos.** Los Movimientos del período avisan que solo se muestran los más recientes y que el resto está en el historial completo. Para saber si hay más, se pide uno extra.
- **n1 · Sin renglones, sin encabezados.** La fila de encabezados del detalle solo se dibuja si hay renglones.
- **n2 · El estado sin comparar con una cadena.** El detalle recibe `cerrado` de la vista, en vez de comparar `conteo.estado` con `"CERRADO"` en la plantilla.
- **m4 · El escenario dice lo que prueba su test.** "El período usa los índices de la consulta c" dice que se quitan `ix_movimiento_med_fecha` y `brin_movimiento_fecha`.
- **Documentación:**
  - **m6:** la guía anota la desviación de las 3 columnas.
  - **n6:** `CLAUDE.md` deja de decir que `conteos` no tiene pantallas y nombra las 9 de `test_views_sin_cache.py`.
  - **`pendientes.md`:** su cabecera de TK-07 se corrige; n3 y n4 van a TK-07, y n5 a "Al tocar el archivo".
  - El transcript.

**Fuera de alcance:** la parte 2 de TK-07. La tarea 9.4 del cambio archivado (`tk-07-pantallas-conteo-lectura`) no se reescribe, porque es historia; la aclaración va en el transcript.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: la lista, el detalle, los Movimientos del período y el acceso ganan escenarios (columnas, paginación, "Dado de baja", sin encabezados, el tope, los permisos parciales). Los Movimientos del período, además, avisan al llegar al tope.
- `inventario`: el escenario del `EXPLAIN` del período dice que se quitan los 2 índices rivales.

## Impact

- **Código:** `apps/conteos/views.py` y las plantillas `detalle.html`, `_lista_resultados.html`, `_renglon.html` y `_movimientos.html`.
- **Tests:** `apps/conteos/tests/test_views_conteo.py` y `test_views_lista.py`.
- **No se tocan:** `services.py`, `selectors.py`, los modelos, las migraciones, `app/conftest.py` ni `pruebas.py`.
- **Puntos de integración:** el 19 (el detalle) no cambia de contrato. Solo agrega `data-test` y la variable `cerrado`.
- **ADR:** ADR-0021 (autorización en el servidor), ADR-0002 y ADR-0028 (plantillas) y ADR-0018 (el escenario del `EXPLAIN`).
