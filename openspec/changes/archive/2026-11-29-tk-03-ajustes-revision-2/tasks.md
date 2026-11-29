# Tasks

## 1. Tests en rojo (mock-first; los escribe `test-writer`)

- [x] 1.1 `apps/inventario/tests/test_views_existencias.py`:
  - la restauración del historial sin sesión responde `302` al login con `next=/existencias/?q=losartan` y sin `HX-Redirect` (mayor);
  - `htmx-config` con `refreshOnHistoryMiss: true` (mayor).

  Rojo esperado: hoy la restauración sin sesión responde `200` con `HX-Redirect`, y `htmx-config` no tiene `refreshOnHistoryMiss`. Verificar con `dtest apps/inventario/tests/test_views_existencias.py -q`.
- [x] 1.2 `app/e2e/test_existencias.py`:
  - "Atrás con la sesión cerrada fuera de la página" exige el login con la búsqueda en `next` (mayor);
  - "Atrás con la sesión activa": "losartan" en el campo, 3 renglones, `q=losartan` y la página recargada (menor 1).

  Rojo esperado: con la sesión cerrada, la URL se queda en `?q=losartan` y la página en blanco; con la sesión activa, la marca de `window` sigue porque HTMX cambia el `body` sin recargar. Verificar con `make e2e`.
- [x] 1.3 Rojo comprobado archivo por archivo, el resto de la suite en verde y los tests congelados por su huella.

## 2. Implementación (`implementer`)

- [x] 2.1 `app/templates/base.html`: `"refreshOnHistoryMiss": true` en `htmx-config`, con su comentario (design, decisión 1). Verificar con `dtest apps/inventario/tests/test_views_existencias.py -q` y `make e2e`.
- [x] 2.2 `app/apps/inventario/views.py`: `handle_no_permission` usa `HX-Redirect` solo en el fragmento (`_es_fragmento()`), y una restauración del historial sin sesión cae en el `302` (decisión 2). Verificar con `dtest apps/inventario/tests/test_views_existencias.py -q`.

## 3. Verde, documentación y cierre

- [x] 3.1 Huella intacta y suite completa: `sha256sum -c`, `make test-ci`, `dtest -m lento -q`, `make e2e` y `python -m pytest tests -q -p no:cacheprovider`. (`tests/` no se tocó y el equipo no tiene pytest: lo cubre el *job* `herramientas` del CI.)
- [x] 3.2 Documentación (decisión 4):
  - la ficha de TK-03 en el readme, con el anexo de `06` regenerado;
  - ADR-0002, con `refreshOnHistoryMiss` en su línea de actualización;
  - la guía de TK-03 (código de las plantillas, del `hx-trigger` y del test del fragmento, "Si te bloqueas" y la tabla de estos ajustes) y la de HB-03 (`testpaths`);
  - `docs/tickets/pendientes.md`: el menor 4 a TK-04 y TK-07, y el menor 2 y el nit 1 a "Al tocar el archivo", con el largo actualizado del requisito del `Makefile`;
  - el transcript `06`.

  Verificar con `git diff --stat` y `openspec validate tk-03-ajustes-revision-2 --strict`.
- [x] 3.3 Definición de hecho: `python scripts/verificar.py` sin errores, `dj makemigrations --check --dry-run` sin cambios, cobertura ≥ 80 % en `apps/` y `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.

## Workflow follow-up

- `/openspec-verify-change tk-03-ajustes-revision-2` y `/openspec-archive-change tk-03-ajustes-revision-2`, sincronizando las specs.
- Commit y push solo cuando el usuario los pida (`/commit` y `/push`). Después basta con el CI en verde, sin otra ronda de revisión adversarial (decisión del usuario).
