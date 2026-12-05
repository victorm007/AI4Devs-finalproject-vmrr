# Tasks

## 1. Tests en rojo (mock-first; guía, paso 0 y sección 3)

- [x] 1.1 Requisitos previos: suite de `conteos`, `reportes` e `inventario` en verde, los lentos de `conteos` en verde, `make e2e` en verde y DejaVu Sans en `web`. Verificar con `dtest apps/conteos apps/reportes apps/inventario -q -m "not lento"`, `dtest apps/conteos -q -m lento` y `docker compose exec web fc-match system-ui` (DejaVuSans.ttf).
- [x] 1.2 Con `test-writer`, los 4 archivos de la sección 3 con los datos del mock (`datos_demo`): `apps/conteos/tests/test_selectors.py` (3 cambian y 6 nuevos), `apps/conteos/tests/test_views_impresion.py`, `e2e/test_conteo_impreso.py` y el escenario 14 en `apps/inventario/tests/test_integracion.py`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.3 Comprobar el rojo archivo por archivo (guía, paso 0): `test_selectors.py` 9 fallan sin los lentos y 1 lento; `test_views_impresion.py` 11 fallan y 1 pasa (regresión de la CSP); `test_integracion.py` 1 falla y 13 pasan; `e2e/test_conteo_impreso.py` 10 fallan. Congelar por la huella (`git add` y `sha256sum`).

## 2. Lo que nadie contó, en el selector (guía, paso 1)

- [x] 2.1 `apps/conteos/selectors.py`: importaciones (`normalizar` de `apps.expresiones`), *docstring*, `Renglon.no_contado`, `_registrado_al_cerrar` y `renglones_del_conteo`. Verificar con `dtest apps/conteos/tests/test_selectors.py -q -m "not lento"` y `-m lento`, en verde.

## 3. Lo no contado en la pantalla (guía, paso 2)

- [x] 3.1 `apps/conteos/views.py` (`ConteoMixin.fila`, `contexto_del_detalle`, `CierreConteoView`), `_renglon.html` y `_resultado.html`. Verificar con `dtest apps/conteos -q -m "not lento" --ignore=apps/conteos/tests/test_views_impresion.py`, en verde.

## 4. La hoja impresa y el botón (guía, paso 3)

- [x] 4.1 `templates/impresion/_firmas.html` (`primera_firma`), `static/css/reporte.css`, `impresion.css` sin `.fila-entidad`, `reportes/mensual.html`, `conteos/_hoja.html` y `conteos/detalle.html`, con `dj collectstatic --noinput`. Verificar con `dtest apps/conteos/tests/test_views_impresion.py -q` y `e2e e2e/test_conteo_impreso.py e2e/test_reporte.py`, en verde.

## 5. Verde, huella y cierre (guía, paso 4 y sección 5)

- [x] 5.1 El escenario 14 pasa sin tocar nada más: `dtest apps/inventario/tests/test_integracion.py -v` (14 en PASSED).
- [x] 5.2 Huella intacta: `sha256sum -c`, `git diff --stat` vacío sobre los congelados y `git status` sin tests fuera del plan.
- [x] 5.3 Suite y cobertura (sección 5): `python scripts/verificar.py`, `dtest -q -m "not e2e"`, `dtest apps/conteos -q -m lento`, `conteos/selectors.py` 100 % y `conteos/views.py` ≥ 95 % con ramas, `make test-ci` (≥ 80 % en `apps/`), `make e2e`, `dj check` y `dj makemigrations --check --dry-run`.
- [x] 5.4 Solo lee y nada en línea: `git status --short -- app/apps/conteos/services.py app/apps/conteos/migrations` vacío y `git grep -n "style=\|onclick\|<script>" -- app/apps/conteos/templates app/templates/impresion` sin resultados.
- [x] 5.5 Roturas a propósito de la sección 3.5 de la guía: cada una hace fallar su test, y la huella sigue intacta.
- [x] 5.6 Documentos (guía, paso 4): la ficha (readme, Ticket 11), el estado de `CLAUDE.md`, `integracion.md` (escenario 14), `pendientes.md` (sin la sección TK-11) y el transcript con su anexo.
- [x] 5.7 `python .claude/hooks/bloquear_secretos.py --escanear-repo` (0 hallazgos) y `/openspec-verify-change tk-11-conteo-impreso`.
- [x] 5.8 Revisión a mano (guía, paso 4.3), hecha por el usuario el 4 de diciembre de 2026: Chromium por HTTPS, un celular real por la red local, Firefox y una hoja en blanco y negro, en verde. Con la impresora apagada, Chrome en Windows a veces no abre el diálogo (`window.print()` sí se llama, y `Ctrl+P` se comporta igual). El resultado se anota en el PR.
- [ ] 5.9 Revisión adversarial del PR (`adversarial-reviewer`) y sus correcciones, sin hallazgos abiertos.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión adversarial en el PR #3 (tarea 5.9).
- `/openspec-archive-change tk-11-conteo-impreso`, sincronizando las specs, solo con la 5.9 hecha.
