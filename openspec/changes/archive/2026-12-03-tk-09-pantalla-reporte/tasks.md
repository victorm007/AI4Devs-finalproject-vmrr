# Tasks

## 1. Preparación y tests en rojo (mock-first; guía, paso 0 y sección 3)

- [x] 1.1 `pypdf==7.2.0` en `app/requirements-dev.txt`, imagen reconstruida y DejaVu Sans en `web`. Verificar con `docker compose exec web pip show pypdf` (7.2.0) y `docker compose exec web fc-match system-ui` (DejaVuSans.ttf).
- [x] 1.2 Con `test-writer`, los 7 archivos de tests de la guía: `apps/reportes/tests/` (`test_formularios.py`, `test_templatetags.py` y `test_views_mensual.py`), `apps/entidades/tests/test_selectors.py`, `e2e/test_reporte.py`, `test_views_sin_cache.py` y `test_integracion.py`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.3 Comprobar el rojo archivo por archivo, como dice la tabla del paso 0: 4 errores de importación, 3 fallos en `test_views_sin_cache.py`, 1 en `test_integracion.py` y 18 de 20 en `e2e/test_reporte.py` (los tests de 6.8 y 6.9 llegaron después, y no cuentan en 1.3, 3.1, 4.1 ni 5.1). Congelar por la huella (`git add` y `sha256sum`).

## 2. Los filtros y el formato (guía, paso 1)

- [x] 2.1 `apps/reportes/forms.py` y `templatetags/`. Verificar con `dtest apps/reportes/tests/test_formularios.py apps/reportes/tests/test_templatetags.py -q` (28 en verde).

## 3. La vista y las plantillas (guía, paso 2)

- [x] 3.1 `hogar()`, la vista, la ruta y las plantillas. Verificar con `dtest apps/entidades/tests/test_selectors.py -q` (1 en verde), `dtest apps/reportes/tests/test_views_mensual.py -q` (55 en verde y 3 por el menú), `test_views_sin_cache.py` (32) y `test_integracion.py` (13).

## 4. La hoja impresa y el botón (guía, paso 3)

- [x] 4.1 `impresion.css` e `impresion.js`, con `dj collectstatic --noinput`. Verificar con `e2e e2e/test_reporte.py` (12 en verde y 8 por el menú).

## 5. El menú (guía, paso 4)

- [x] 5.1 "Reporte" en `base.html` y el nombre sin ancho fijo en `app.css`. Verificar con `dtest apps/reportes/tests/test_views_mensual.py -q` (58) y `e2e e2e/test_reporte.py` (20), en verde.

## 6. Verde, huella y cierre (guía, paso 5 y sección 5)

- [x] 6.1 Huella intacta: `sha256sum -c`, `git diff --stat` vacío sobre los congelados y `git status` sin tests fuera del plan.
- [x] 6.2 Suite y cobertura: `python scripts/verificar.py`, `dtest -q -m "not e2e"`, `make e2e`, 100 % de `apps.reportes` con ramas, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, `dj check` y `dj makemigrations --check --dry-run`.
- [x] 6.3 Solo lee, nada en línea y archivos sin cambios: los comandos 5 y 6 de la sección 5 de la guía.
- [x] 6.4 Roturas a propósito: 4 de la sección 3.7 de la guía, más las 2 que validan los e2e que nacen en verde. Los tests fallan y la huella sigue intacta.
- [x] 6.5 Documentos: la tabla del paso 5 de la guía. Verificar que los anexos coinciden con el readme.
- [x] 6.6 `python .claude/hooks/bloquear_secretos.py --escanear-repo` (0 hallazgos) y `/openspec-verify-change tk-09-pantalla-reporte`.
- [x] 6.7 Revisión a mano (guía, sección 5): la pantalla y la impresión en un celular real, Firefox, Chrome y una hoja en blanco y negro, hechas por el usuario el 3 de diciembre (con texto de 9 pt; después, en papel con 12 pt). El resultado se anota en el PR.
- [x] 6.8 El texto de la hoja, a 12 pt (pedido del usuario): `test_el_texto_de_la_hoja_mide_12_pt` en rojo (12 px contra 16 px), congelado de nuevo, y `impresion.css`. Verificar con `e2e e2e/test_reporte.py` (21) y `make e2e` (65), en verde.
- [x] 6.9 Revisión adversarial de `4e4fb29`: la leyenda del renglón a 10.5 pt (`test_ningun_texto_de_la_hoja_mide_menos_de_10_5_pt`, en rojo con 9 pt), `test_cada_titulo_corresponde_a_su_cifra` y `hojas()` en A4, que nacen en verde y se validaron con los títulos cruzados y sin `@page`. Verificar con `dtest apps/reportes/tests/test_views_mensual.py -q` (59), `e2e e2e/test_reporte.py` (22) y `make e2e` (66), en verde.

## Workflow follow-up

- `/openspec-archive-change tk-09-pantalla-reporte`, sincronizando las specs, después de la revisión adversarial y cuando el usuario lo apruebe.
- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión adversarial en el PR #3.
