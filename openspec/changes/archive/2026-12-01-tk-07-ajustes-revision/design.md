# Design

## Context

Es la revisión adversarial de `db36a5b`, comentada en el PR #3. El código de la parte 1 se comporta bien: la mayoría de los hallazgos son tests que pasarían con una implementación rota. Este cambio agrega esos tests, y solo hay 3 cambios de comportamiento: el aviso del tope, los encabezados sin renglones y la variable `cerrado`.

## Goals / Non-Goals

**Goals:** que cada requisito de la parte 1 tenga un test que falle si se rompe (m1, m2, m3); el aviso del tope (m5); 2 limpiezas de plantilla (n1, n2); y la documentación (m4, m6, n6).

**Non-Goals:**
- El menú: los 44 px del desplegable (n3) y los nombres largos (n4). Van a la parte 2, que mide el celular y el menú.
- El *parser* HTML repetido en los tests (n5): va a "Al tocar el archivo".

## Decisions

1. **Los tests de permisos (m1) usan usuarios creados en el test.**
   - Uno tiene solo `conteos.view_conteofisico`, con un `Permission` suelto.
   - El otro no tiene grupo.
   - Nacen en verde: el código ya se comporta así, y son de regresión, como los declara el plan.
2. **`data-test` para las columnas y la marca** (m2): `capturados`, `con-diferencia` y `dado-de-baja`.
   - Sin ellos, un test de la columna dependería de su posición en la tabla.
   - Los tests de las columnas nacen en rojo porque esos atributos todavía no existen.
   - La paginación de 20 y la fecha, el tipo y la cantidad de los Movimientos nacen en verde: son de regresión.
3. **El tope pide uno de más** (m5).
   - La vista corta en `MOVIMIENTOS_DEL_RENGLON + 1` y calcula `hay_mas`, sin un `count()` aparte, así que sigue siendo una sola consulta.
   - La plantilla recibe `movimientos` (hasta el tope), `hay_mas` y `tope`.
   - El aviso, con `data-test="tope-movimientos"`, dice: "Se muestran los {{ tope }} movimientos más recientes del período; los demás están en el historial completo."
   - Para no crear 51 Movimientos, el test baja el tope con `monkeypatch` sobre `apps.conteos.views.MOVIMIENTOS_DEL_RENGLON`.
4. **Los encabezados, con `data-test="encabezados"`, solo si hay `filas`** (n1).
5. **`cerrado` en el contexto del detalle** (n2): `self.conteo.estado == ConteoFisico.Estado.CERRADO`, calculado en la vista. Es presentación, no una regla. Es un *refactor*: lo cubren los tests del estado que ya existen.
6. **El N+1 del detalle (m3) agrega un pendiente con el servicio de inventario.** Una entrada del Hogar de un Medicamento que no está en el conteo 2 crea la existencia y su Movimiento: la conciliación sigue cuadrando, y el Medicamento aparece como pendiente.

## Risks / Trade-offs

- El `monkeypatch` del tope prueba el mecanismo, no el número 50. Por eso el test también comprueba que la constante vale 50.
- La tarea 9.4 del cambio archivado sigue citando los puntos 16, 17 y 19 del readme. El archivo se deja como está (es historia), y la aclaración va en el transcript.
