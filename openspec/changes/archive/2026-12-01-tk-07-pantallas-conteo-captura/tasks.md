# Tasks

Los pasos 1 y 3 de la guía son de la parte 1 (hechos). Los tests de la parte 1 son de regresión: siguen en verde desde el principio.

## 1. Tests en rojo (mock-first; guía, paso 2 y sección 3, lo de la parte 2)

- [x] 1.1 Con `test-writer`, escribir los casos de la parte 2 de `apps/conteos/tests/test_formularios.py` (nuevo; sección 3.2, sin `test_solo_errores_generales`), `test_templatetags.py` (los 3 de `url_para_resolver`) y `test_selectors.py` (`test_movimientos_del_conteo` y su consulta única).
- [x] 1.2 Agregar a `apps/conteos/tests/test_views_lista.py` los 7 de iniciar (sección 3.3) y a `test_views_conteo.py` los 23 sin **(1)** de la sección 3.4; corregir allí `test_detalle_sin_n_mas_1` (un capturado más) y `test_movimientos_con_fecha_tipo_y_cantidad` ("−1 dosis" y "#28 Baja"), y agregar iniciar y el cierre a `PANTALLAS_SIN_SCRIPTS` (design, decisión 10).
- [x] 1.3 Agregar iniciar, agregar y el cierre a `PANTALLAS` de `apps/inventario/tests/test_views_sin_cache.py` (con su *docstring*), escribir `apps/inventario/tests/test_views_csrf.py` (los 8 `POST`, sección 3.7) y el escenario 9 al final de `test_integracion.py`, con su párrafo en el *docstring* (design, decisión 9).
- [x] 1.4 Agregar a `app/e2e/test_conteos.py` los 12 e2e de la parte 2 (sección 3.9) más `test_menu_en_el_celular` y `test_menu_con_un_nombre_largo` (design, decisiones 6 y 11). Verificar con `python scripts/verificar.py --corregir`.
- [x] 1.5 Comprobar el rojo archivo por archivo con los motivos del plan (`ModuleNotFoundError`/`ImportError` de formularios, filtros y selector; `NoReverseMatch` de las rutas nuevas; `404` de `/conteos/nuevo/` en los e2e; `AssertionError` del menú a 390 px si no llega a 44 px), con los tests anteriores en verde, y congelar por la huella (`git add` y `sha256sum`).

## 2. Formularios, filtros y selector (guía, paso 4, lo de la parte 2)

- [x] 2.1 En `apps/conteos/forms.py`: `CantidadContadaField`, `IniciarConteoForm`, `CapturaForm`, `medicamentos_para_agregar`, `AgregarMedicamentoForm` y `CierreForm`. En `conteos_extras.py`: `url_para_resolver` y `nota_de_resolucion`. En `conteos/selectors.py`: `movimientos_del_conteo`. Verificar con `dtest apps/conteos/tests/test_formularios.py apps/conteos/tests/test_templatetags.py apps/conteos/tests/test_selectors.py -q`.

## 3. Vistas y URLs (guía, paso 5, lo de la parte 2)

- [x] 3.1 En `apps/conteos/views.py`: `PERMISOS_CAPTURA`, `form` en `Fila`, `resueltos`, `puede_capturar`, `conteo_cerrado` y el `fila()` completo en `ConteoMixin`, `puede_capturar` y `form_agregar` en el detalle, e `IniciarConteoView`, `CapturaBaseView`, `CapturarRenglonView`, `AgregarMedicamentoView` y `CierreConteoView`; sus 4 rutas en `urls.py`. Verificar con `dtest apps/conteos -q -m "not e2e"`: pasan los de permisos y redirección, y los que leen HTML nuevo fallan con `TemplateDoesNotExist`.

## 4. Plantillas (guía, paso 6, lo de la parte 2)

- [x] 4.1 Crear `_captura_form.html`, `_captura_corregida.html`, `_agregar_form.html`, `formulario.html`, `iniciar.html`, `_iniciar_form.html`, `cierre.html` y `_cierre.html`, con `action` por `{% url %}` (design, decisión 8); completar `detalle.html` (ayuda, agregar y "Cerrar conteo") y la lista ("Iniciar conteo"). Verificar con `python scripts/verificar.py --corregir` y `dtest apps/conteos apps/inventario/tests/test_views_sin_cache.py apps/inventario/tests/test_views_csrf.py -q`.

## 5. Foco del error general y mensajes en rojo (guía, paso 7, lo de la parte 2)

- [x] 5.1 El aviso general con `role="alert"`, `tabindex="-1"` y `autofocus` en `_iniciar_form.html`, `_agregar_form.html` y `_cierre.html`, y los mensajes de error en rojo con `role="alert"` en `base.html`. Verificar con `dtest apps/inventario apps/conteos -q -m "not e2e"`.

## 6. Aviso de conexión, estilos y menú (guía, paso 8, lo de la parte 2)

- [x] 6.1 `#aviso-conexion` y `static/js/avisos.js` en `base.html`; los 44 px de la captura, los formularios del conteo y el cierre en `app.css`; los controles del menú y el nombre largo (design, decisión 6). Verificar con `make e2e`.

## 7. Integración (guía, paso 9)

- [x] 7.1 "Ampliación de TK-07" en `docs/tickets/integracion.md` (9 escenarios) y el ancla del paso 7 de `docs/tickets/TK-05-api-existencias.md`. Verificar con `dtest -m integracion -q`: los 9 escenarios en verde.

## 8. Verde, huella y cierre (guía, paso 10 y sección 5)

- [x] 8.1 Huella intacta: `sha256sum -c`, `git diff --stat` vacío sobre los congelados y `git status` sin tests fuera del plan.
- [x] 8.2 Suite y cobertura: `python scripts/verificar.py`, `dtest -q -m "not e2e"`, `dtest -m lento -q`, `make e2e`, `dtest apps/conteos apps/inventario -m "not e2e" --cov=apps.conteos.views --cov=apps.conteos.forms --cov=apps.conteos.templatetags --cov-branch --cov-fail-under=90 -q`, `make test-ci` (≥ 80 % en `apps/`) y `dj makemigrations --check --dry-run`.
- [x] 8.3 Sección 5 de la guía, comandos 4 a 6 (`curl` de la captura, `Cache-Control` y la conciliación en 0), con el mock recién cargado.
- [x] 8.4 Documentación: `pendientes.md` (quitar los de TK-07; el *docstring* de `services.py` a "Al tocar el archivo"), `readme.md` (ficha de TK-07, puntos 16, 17 y 19), `CLAUDE.md` y el transcript `06-tickets-trabajo.md` con su anexo.
- [x] 8.5 `python .claude/hooks/bloquear_secretos.py --escanear-repo`, `/openspec-verify-change tk-07-pantallas-conteo-captura` y `/openspec-archive-change tk-07-pantallas-conteo-captura`, sincronizando las specs.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión adversarial de la parte 2 en el PR #3, y la revisión manual de las 2 partes (sección 5 de la guía).
