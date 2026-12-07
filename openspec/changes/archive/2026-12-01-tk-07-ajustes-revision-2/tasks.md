# Tasks

## 1. Tests en rojo (mock-first)

- [x] 1.1 Con `test-writer`, en `apps/conteos/tests/test_selectors.py`: reescribir `test_movimientos_del_conteo` y `test_movimientos_del_conteo_en_una_consulta` con `Resolucion` (tipo y cantidad, sin las Transferencias) y agregar el caso de un Movimiento anterior al conteo (N3).
- [x] 1.2 En `apps/conteos/tests/test_views_conteo.py`:
  - **M1:** la carrera de la captura (`ConteoCerrado` y `CantidadInvalida` por `monkeypatch`), la captura alterada (`400`) y el rechazo del Medicamento al agregar.
  - **M2:** los permisos parciales.
  - **M3:** "Ya registrado" con tipo, cantidad y permiso; y `test_ya_registrado_despues_de_resolver`, con "#29 (1 dosis)".
  - **N6:** quitar `follow=True` de `test_cerrar_2_veces`.
  - **N1:** la ruta archivada en el *docstring*.
- [x] 1.2b Revisión manual: `test_templatetags.py` (`url_para_resolver` con `siguiente` y `resumen_de_lo_registrado`: completo, faltan y de más), en `test_views_conteo.py` el resumen en el renglón y en el cierre, y que guardar desde el renglón vuelve al conteo; `apps/inventario/tests/test_views_movimientos.py` (`siguiente` válido, de otro sitio y ausente, también con HTMX); y en `e2e/test_conteos.py`, `test_resolver_una_diferencia_desde_el_renglon` vuelve al conteo con el mensaje y el resumen.
- [x] 1.3 En `test_views_lista.py`, el caso de la lista con permisos parciales (M2). Y **N1**: la ruta archivada en los *docstrings* de `test_views_lista.py`, `test_formularios.py`, `test_selectors.py`, `apps/inventario/tests/test_views_csrf.py` y `app/e2e/test_conteos.py`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.4 Comprobar el rojo archivo por archivo (los de M3 y N3 fallan, y los de M1 y M2 nacen en verde, como se declaró), y congelar por la huella.

## 2. Implementación

- [x] 2.0 `siguiente` en `RegistrarMovimientoView.form_valid` (`inventario/views.py`) y en `url_para_resolver`; `resumen_de_lo_registrado` en `conteos_extras.py`, en `Fila` y en la confirmación del cierre (`_cierre.html`). Verificar con `dtest apps/inventario apps/conteos -q -m "not e2e"`.
- [x] 2.1 `Resolucion` y `movimientos_del_conteo` en `conteos/selectors.py`; `resueltos` y `fila()` en `views.py` (signo y permiso), N6 en `capturado`, y "Ya registrado: #N (x dosis)" en `_resultado.html`. Verificar con `dtest apps/conteos -q -m "not e2e"`.

## 3. Documentación

- [x] 3.1 Las filas 15 y 19 de `readme.md` (M4 y `siguiente`), y, en la ficha de TK-07, la decisión 1 supersedida, "Fuera de alcance" y "Ya registrado"; `CLAUDE.md` y la guía de TK-07, y `pendientes.md` (M5). Verificar con `grep` de los nombres nuevos.

## 4. Verde, huella y cierre

- [x] 4.1 Huella intacta, `python scripts/verificar.py`, `make test-ci`, la cobertura del ticket (≥ 90 %), `make e2e` y `dj makemigrations --check --dry-run`.
- [x] 4.2 El transcript `06` con su anexo, `python .claude/hooks/bloquear_secretos.py --escanear-repo`, `/openspec-verify-change` y `/openspec-archive-change`.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida, y después la revisión acotada en el PR #3.
