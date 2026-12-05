# Ajustes de la revisión acotada de `587f388` (TK-07)

**Historia:** HU-03 · **Ticket:** TK-07 · **Épica:** EP-04

## Why

La revisión acotada de `587f388` (PR #3) fue aprobable, con 7 menores y 5 *nits*. El texto "Registrado: 33 de 32.5 dosis" se confunde con "Registradas: 33", que es la foto del saldo (menor 6). Hay 3 casos sin test que dejarían pasar una regresión (*nits* de tests), y la spec viva de `inventario`, la guía, el readme y `pendientes.md` todavía describen el destino anterior al guardar (menores 2 a 5). El dueño del producto, además, decidió 2 cosas para el backlog.

## What Changes

- **Menor 6:** la línea pasa a "Movimientos registrados: 33 de 32.5 dosis · 0.5 de más", en el renglón y en la confirmación del cierre. `resumen_de_lo_registrado` no cambia de nombre.
- ***Nits* de tests:**
  - un test de N6: la respuesta de la captura no construye un `CapturaForm`;
  - un sobrante no cuenta una baja con la nota;
  - el escenario 9 vuelve al conteo con `siguiente` y muestra "Movimientos registrados: 2 de 2 dosis · completo".
- **Menor 1:** los *docstrings* de los tests citan las rutas archivadas (`openspec/changes/archive/…`).
- **Menor 2:** "Formulario de Entrada", "Formulario de Baja" y "Post/Redirect/Get…" de la spec de `inventario` incluyen `siguiente`.
- **Menores 3, 4, 5 y 7, y los *nits* de documentación:**
  - `pendientes.md` sin la decisión 1 vigente, con el límite de la recaptura después de una baja como aceptado;
  - la guía de TK-07, con lo anterior marcado como superado;
  - el readme: el criterio de "Registrar baja", la ficha de TK-07 y el cierre;
  - `CLAUDE.md`;
  - y se corrige la justificación de N2.
- **Backlog, por decisión del dueño del producto (1 de diciembre de 2026):**
  - **TK-12, cancelar un conteo en proceso:** un estado lógico `CANCELADO`, con quién, cuándo y por qué, que libera la Entidad. Va al final de la planeación, si queda tiempo, o a la siguiente iteración. Se anota en el readme (sección 6) y en `pendientes.md`, sin guía todavía y sin sumar a los 66 puntos del MVP.
  - **El conteo a ciegas se mantiene.** El modo "con referencia", opcional y elegido al iniciar el conteo, queda como historia para la V2.

- **El menú en el CI:** `test_menu_con_un_nombre_largo` falla en el runner de Ubuntu desde `d54807e`, porque sus fuentes son más anchas. El nombre se recorta a `10rem` y "Cerrar sesión" no se parte (design, decisión 8).

**Fuera de alcance:** implementar TK-12 y el modo con referencia.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: el texto "Movimientos registrados", el sobrante que no cuenta bajas y el escenario 9 con `siguiente`.
- `inventario`: los 3 requisitos que decían "al historial" mencionan `siguiente`.

## Impact

- **Código:** `apps/conteos/templatetags/conteos_extras.py` (el texto de `resumen_de_lo_registrado`).
- **Tests:**
  - `apps/conteos/tests/test_templatetags.py`, `test_views_conteo.py`, `test_selectors.py` y `test_views_lista.py`;
  - `apps/inventario/tests/test_views_movimientos.py` y `test_integracion.py`;
  - `app/e2e/test_conteos.py`.
- **Documentación:** `readme.md`, `CLAUDE.md`, `docs/tickets/pendientes.md` y la guía de TK-07.
- **Puntos de integración:** el 19 conserva el nombre de la función; solo cambia el texto que devuelve.
- **ADR:** ADR-0002 y ADR-0028. Ninguno cambia.
