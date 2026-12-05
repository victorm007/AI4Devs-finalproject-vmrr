# Ajustes de la revisión adversarial de `d54807e` (TK-07, parte 2)

**Historia:** HU-03 · **Ticket:** TK-07 · **Épica:** EP-04

## Why

La revisión adversarial de `d54807e` (PR #3) fue aprobable, sin bloqueantes ni mayores, pero dejó 5 menores y 6 *nits*. Hay 2 huecos de tests que dejarían pasar una regresión real: la carrera con el servicio y un `POST` alterado (M1), y los permisos exactos de escritura (M2). Además, "Ya registrado" puede engañar al resolver un faltante (M3), y hay 2 documentos que no reflejan lo hecho (M4 y M5).

## What Changes

- **Revisión manual (1 de diciembre de 2026, decisiones del dueño del producto):**
  - **Guardar la resolución vuelve al conteo (1.2).** "Registrar baja/entrada" del renglón lleva `siguiente` con la ruta del conteo, y los 3 formularios de TK-04, al guardar, vuelven a esa ruta si es del mismo sitio. Sin `siguiente`, nada cambia. Supersede la decisión 1 de TK-07 y amplía el punto de integración 15.
  - **Lo registrado contra la diferencia (1.2 y 1.5).** El renglón y la confirmación del cierre muestran la suma de lo registrado contra la diferencia ("Registrado: 33 de 32.5 dosis · 0.5 de más"). Se calcula al mostrar: la foto no cambia, y el renglón no se marca como resuelto.
- **M1:** tests de las ramas que ningún test ejercitaba:
  - el servicio rechaza la captura durante la petición, porque otro usuario cerró el conteo o por la cantidad;
  - un `POST` alterado de la captura (`400` sin guardar nada);
  - el servicio rechaza el Medicamento al agregar.
- **M2:** tests con permisos parciales: captura, agregar, cierre e iniciar, cada uno con su permiso exacto, y lo que el detalle y la lista ofrecen según el permiso.
- **M3:** "Ya registrado" cuenta solo lo que resuelve la diferencia: una Baja de la Entidad para un faltante y una Entrada a la Entidad para un sobrante, con la nota del conteo, registrada desde su inicio y sin corregir. Muestra la cantidad de cada uno ("Ya registrado: #29 (1 dosis)") y solo lo ve, y solo se consulta, con `inventario.view_movimiento`. `movimientos_del_conteo` devuelve el tipo y la cantidad.
- **N3:** un test de que un Movimiento con la nota, registrado antes de iniciar el conteo, no cuenta.
- **N6:** la respuesta de la captura con HTMX deja de armar un `CapturaForm` que `_resultado.html` no usa, y `test_cerrar_2_veces` pierde un `follow=True` que no hacía falta.
- **N1:** los *docstrings* de los tests nuevos citan la ruta archivada del cambio de la parte 2.
- **Documentación:**
  - **M4:** la fila del punto de integración 19 del readme nombra `clase_diferencia`, `url_para_resolver` y `nota_de_resolucion`.
  - **M5:** `pendientes.md` ya no dice "pendiente de TK-07" para la cantidad contada y la nota.
  - Las descripciones de "Ya registrado" en el readme, `CLAUDE.md` y la guía.

**Fuera de alcance:**
- **N2:** los 2 escenarios "Usuario de solo lectura (HU-03)" viven en requisitos distintos y conservan su nombre, porque un escenario MODIFIED no se renombra.
- **N4:** el `proposal.md` archivado de la parte 2 es historia y no se reescribe.
- **N5:** ya lo acepta ADR-0028.
- Los hallazgos de la revisión manual, si llegan, se suman a este cambio.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: "Ya registrado" con el tipo, la cantidad y el permiso de ver Movimientos; lo registrado contra la diferencia; guardar la resolución vuelve al conteo; y escenarios nuevos de la captura, de agregar, del cierre y de los permisos de escritura.
- `inventario`: los formularios prellenados por la URL aceptan `siguiente` (punto de integración 15).

## Impact

- **Código:**
  - Cambian `apps/conteos/selectors.py` (`movimientos_del_conteo` y la *dataclass* `Resolucion`), `views.py` (`ConteoMixin.resueltos` y `fila()`, `CapturarRenglonView.capturado` y el contexto del cierre), `templatetags/conteos_extras.py` (`url_para_resolver` con `siguiente`, y `resumen_de_lo_registrado`), `_resultado.html` y `_cierre.html`, y en `inventario`, `RegistrarMovimientoView.form_valid` (`siguiente`).
  - Tests: `apps/conteos/tests/test_selectors.py`, `test_views_conteo.py`, `test_views_lista.py` y `test_templatetags.py`, `apps/inventario/tests/test_views_movimientos.py` (`siguiente`) y `app/e2e/test_conteos.py` (resolver vuelve al conteo), y los *docstrings* de `test_formularios.py` y `apps/inventario/tests/test_views_csrf.py`.
- **Documentación:** `readme.md` (punto 19 y la ficha de TK-07), `CLAUDE.md`, `docs/tickets/pendientes.md` y la guía de TK-07.
- **Puntos de integración:** se amplía el 15 (`siguiente`) y se completa la fila del 19 (con `resumen_de_lo_registrado`). El 12 y el 18 no cambian.
- **ADR:** ADR-0011 (las pantallas no escriben fuera del servicio), ADR-0021 (autorización en el servidor), ADR-0028 y ADR-0023.
