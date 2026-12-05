# Tasks

## 1. Tests en rojo (mock-first; los escribe `test-writer`)

- [x] 1.1 `apps/inventario/tests/test_formularios.py` (se agregan): la nota de 1000 caracteres se acepta y la de 1001 se rechaza en los 4 formularios, con `maxlength="1000"` en el *widget*. Rojo esperado: la nota de 1001 es válida y no hay `maxlength`. Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.
- [x] 1.2 `apps/inventario/tests/test_views_movimientos.py` (se agregan): `POST` con nota de 1001 (`200`, error en `nota`, sin Movimiento); "Cancelar" con `volver` de Existencias, sin `volver`, con `volver` externo (`https://…` y `//…`) y conservado tras un error del servicio; guardar con `volver` sigue yendo al historial; las acciones por renglón llevan `volver`. Rojo esperado: "Cancelar" siempre a `/existencias/` y las acciones sin `volver`. Verificar con `dtest apps/inventario/tests/test_views_movimientos.py -q`.
- [x] 1.3 `apps/inventario/tests/test_views_historial.py` (se agregan): "Corregir" lleva `volver` con el filtro del historial, "Cancelar" de la corrección con y sin `volver` y con uno externo. Rojo esperado: "Corregir" sin `volver` y "Cancelar" siempre al historial sin filtro. Verificar con `dtest apps/inventario/tests/test_views_historial.py -q`.
- [x] 1.4 `app/e2e/test_movimientos.py` (se agrega): busca "eutirox", "Baja" en el renglón de Carmen, "Cancelar" vuelve con "eutirox" en "Buscar" y sus renglones, en escritorio y a 390 px. Rojo esperado: vuelve a `/existencias/` sin búsqueda. Verificar con `pytest -m e2e e2e/test_movimientos.py -q` en `web`.
- [x] 1.5 Rojo comprobado archivo por archivo, los demás tests en verde y la huella actualizada (`sha256sum`).

## 2. Nota de hasta 1000 caracteres

- [x] 2.1 `LARGO_NOTA = 1000` y `max_length` en `campo_nota()` (`apps/inventario/forms.py`; design, decisión 1). Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.

## 3. Cancelar con `volver`

- [x] 3.1 La URL de "Cancelar" validada en `RegistrarMovimientoView` y `CorreccionView` (`url_cancelar`; design, decisiones 2 y 4), y `volver` en `_resultados.html`, `_historial_resultados.html`, `_movimiento_form.html` y `_correccion_form.html` (decisión 3). Verificar con `dtest apps/inventario -q -m "not e2e"` y `make e2e`.

## 4. Cierre

- [x] 4.1 Huella intacta, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, la cobertura de `views.py` y `forms.py` ≥ 90 % (`--cov-branch`), `make e2e`, `python scripts/verificar.py` sin errores y `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.
- [x] 4.2 La guía de TK-04 al día con los 2 ajustes ("Lo implementado difiere…" y el código de los pasos 4, 6 y 7) y `CLAUDE.md` (estado del repositorio). El readme y los pendientes de TK-05 y TK-07 ya se actualizaron. Verificar con `git diff --stat`.

## Workflow follow-up

- El usuario repite en el navegador los casos 13 y 16 de la revisión manual.
- Commit y push solo cuando el usuario los pida (`/commit` y `/push`).
- Ejecutar `/openspec-verify-change tk-04-ajustes-revision-manual` y `/openspec-archive-change tk-04-ajustes-revision-manual`, sincronizando las specs.
