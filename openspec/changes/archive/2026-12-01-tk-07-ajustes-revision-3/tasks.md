# Tasks

## 1. Tests en rojo

- [x] 1.1 Con `test-writer`:
  - el texto "Movimientos registrados: …" en `test_templatetags.py`, `test_views_conteo.py` y `e2e/test_conteos.py`;
  - el test de N6, con `monkeypatch` que cuenta los `CapturaForm`;
  - `test_un_sobrante_no_cuenta_las_bajas`;
  - el escenario 9 con `siguiente` y el resumen, en `test_integracion.py` y su *docstring*;
  - las rutas archivadas en los *docstrings* de `test_selectors.py`, `test_templatetags.py`, `test_views_conteo.py`, `test_views_lista.py`, `test_views_movimientos.py` y `e2e/test_conteos.py`, y la línea larga del *docstring* de `test_views_conteo.py`.

  Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.2 Comprobar el rojo: los del texto fallan. El de N6 y el del sobrante nacen en verde y se validan con mutación; el escenario 9 falla por el texto del resumen. Congelar por la huella.

## 2. Implementación

- [x] 2.1 El texto de `resumen_de_lo_registrado` en `conteos_extras.py`, con su *docstring*. Verificar con `dtest apps/conteos apps/inventario -q -m "not e2e"`.

- [x] 2.2 El menú con un nombre largo (design, decisión 8): con DejaVu instalado en caliente en `web`, comprobar el rojo de `test_menu_con_un_nombre_largo` (68 px); después, el nombre a `10rem` en `app.css` y `text-nowrap` en "Cerrar sesión" de `base.html`. Verificar con los e2e del menú con DejaVu, y después en el CI.

## 3. Documentación

- [x] 3.1 `pendientes.md` (menores 3 y 7, N2, TK-12 y el modo con referencia), la guía de TK-07 (menor 4), el readme (menor 5, el punto 19, el texto, TK-12 en la tabla y en el orden de ejecución) y `CLAUDE.md`. Verificar con `grep`.

## 4. Verde y cierre

- [x] 4.1 Huella intacta, `python scripts/verificar.py`, `make test-ci`, la cobertura del ticket (≥ 90 %), `make e2e` y `dj makemigrations --check --dry-run`.
- [x] 4.2 El transcript `06` con su anexo, `python .claude/hooks/bloquear_secretos.py --escanear-repo`, `/openspec-verify-change` y `/openspec-archive-change`.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida, y después la revisión acotada en el PR #3.
