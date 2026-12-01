# Tasks

## 1. Piezas comunes en verde (guía, paso 1)

- [x] 1.1 Con `implementer`, mover `url_segura` y `FormularioHtmxMixin` de `apps/inventario/views.py` al final de `app/apps/vistas.py` sin cambiar su código, importarlos desde `apps.vistas` en `inventario/views.py`, quitar los imports que sobren y ampliar el *docstring* de `apps/vistas.py`. Verificar con `python scripts/verificar.py --corregir` y `dtest apps/inventario -q -m "not e2e"`, con los mismos tests de TK-04 en verde.

## 2. Tests en rojo (mock-first; guía, paso 2 y sección 3)

- [x] 2.1 Escribir con `test-writer` los casos de `desde` y `hasta` en `apps/inventario/tests/test_selectors.py`, con su `EXPLAIN` `lento` (requisito "Movimientos de un período en la hora del hogar"; sección 3.1), y `test_solo_errores_generales` en `apps/inventario/tests/test_formularios.py`.
- [x] 2.2 Escribir `apps/conteos/tests/conftest.py` (los *fixtures* `operador` y `consulta`) y `apps/conteos/tests/test_templatetags.py`, con los 3 filtros de presentación de la sección 3.2.
- [x] 2.3 Escribir `apps/conteos/tests/test_views_lista.py` (los 4 de la lista y `test_permisos_de_la_lista`) y `apps/conteos/tests/test_views_conteo.py` (los 7 marcados **(1)** en la sección 3.4), como `app_user` y con `todo_cuadra_al_terminar`.
- [x] 2.4 Ampliar `apps/inventario/tests/test_views_historial.py` (los 2 del aviso con foco, sección 3.5) y `apps/inventario/tests/test_views_sin_cache.py` (la lista, el detalle y los Movimientos del período en `PANTALLAS` y en la prueba de los 2 grupos, y el *docstring*), y escribir `app/e2e/test_conteos.py` con los 3 e2e de la parte 1 (sección 3.9). Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.5 Comprobar el rojo archivo por archivo, con los motivos de la tabla del plan:
  - `TypeError` por `desde` en el selector.
  - `AttributeError` por `solo_errores_generales`.
  - `ModuleNotFoundError` de `apps.conteos.templatetags`.
  - `NoReverseMatch` del espacio `conteos` en las vistas y en `test_views_sin_cache.py`.
  - El aviso todavía con `role="status"` en el historial.
  - `404` en `/conteos/` en los e2e.

  Los tests anteriores siguen en verde. Congelar los tests por su huella (`git add` y `sha256sum`).

## 3. Movimientos del período (guía, paso 3)

- [x] 3.1 Agregar `_inicio_del_dia()` y los argumentos `desde` y `hasta` a `historial_movimientos` (design, decisión 8), con el *docstring* ampliado. Verificar con `dtest apps/inventario/tests/test_selectors.py -q` y `dtest -m lento apps/inventario/tests/test_selectors.py -q`.

## 4. Formularios y filtros de plantilla (guía, paso 4, solo lo de la parte 1)

- [x] 4.1 Agregar `FormularioBootstrap.solo_errores_generales` en `apps/inventario/forms.py`.
- [x] 4.2 Crear `apps/conteos/forms.py` solo con `FiltroConteosForm`.
- [x] 4.3 Crear `apps/conteos/templatetags/__init__.py` y `conteos_extras.py`, con `periodo`, `fecha_hora_larga`, `con_signo`, `resultado` y `clase_diferencia`. Verificar con `dtest apps/conteos/tests/test_templatetags.py apps/inventario/tests/test_formularios.py -q`.

## 5. Vistas y URLs (guía, paso 5, versión de la parte 1)

- [x] 5.1 Crear `apps/conteos/views.py` con:
  - `Fila`, sin `form`.
  - `ConteoMixin`, con `conteo`, `url_detalle` y `fila()`.
  - `ListaConteosView`.
  - `DetalleConteoView`, con `conteo`, `filas` y `url_detalle`, y la decisión 4 en su *docstring*.
  - `MovimientosDelPeriodoView`.

  Crear también `apps/conteos/urls.py` con sus 3 rutas, y agregar `path("", include("apps.conteos.urls"))` a `config/urls.py`. Verificar con `dtest apps/conteos -q -m "not e2e"`: los de permisos pasan, y los que leen HTML fallan con `TemplateDoesNotExist`.

## 6. Plantillas (guía, paso 6, versión de la parte 1)

- [x] 6.1 Crear `conteos/_renglon.html` completo y `conteos/_resultado.html` (6.1); `detalle.html` sin la ayuda, "Agregar" ni "Cerrar conteo" (6.2); `lista.html` y `_lista_resultados.html` sin "Iniciar conteo" (6.5); y `movimientos.html` y `_movimientos.html` (6.7). Verificar con `python scripts/verificar.py --corregir` y `dtest apps/conteos apps/inventario/tests/test_views_sin_cache.py -q`.

## 7. El foco del error general (guía, paso 7, solo las plantillas de TK-04)

- [x] 7.1 Poner el aviso general con `role="alert"`, `tabindex="-1"` y `autofocus` (si `solo_errores_generales`) en `_movimiento_form.html` y `_correccion_form.html`. Pasar los 2 avisos de `_correccion.html` a `role="alert"` con `tabindex="-1"` y `autofocus`. Los mensajes de error en rojo de `base.html` van en la parte 2 (design, decisión 9). Verificar con `dtest apps/inventario apps/conteos -q -m "not e2e"`.

## 8. Menú y estilos (guía, paso 8, sin el aviso de conexión)

- [x] 8.1 En `templates/base.html`, el desplegable "Registrar", "Conteos" con `perms.conteos.view_conteofisico` y `navbar-expand-xl`. En `static/css/app.css`, los estilos del conteo: 44 px y etiquetas de la cuadrícula. Verificar con `make e2e`.

## 9. Verde, huella y cierre (guía, paso 10 y sección 5, lo que aplica a la parte 1)

- [x] 9.1 Huella intacta: `sha256sum -c`, `git diff --stat` vacío sobre los congelados y `git status` sin tests fuera del plan.
- [x] 9.2 Correr la suite y la cobertura:
  - `python scripts/verificar.py`, `dtest -q -m "not e2e"`, `dtest -m lento -q` y `make e2e`, todos en verde.
  - `dtest apps/conteos apps/inventario -m "not e2e" --cov=apps.conteos.views --cov=apps.conteos.forms --cov=apps.conteos.templatetags --cov-branch --cov-fail-under=90 -q`.
  - `make test-ci`, con cobertura de `apps/` de al menos 80 %.
  - `dj makemigrations --check --dry-run` sin cambios.
- [x] 9.3 Sección 5 de la guía, comandos 5 y 6: `Cache-Control` de `/conteos/2/` y la conciliación en 0.
- [x] 9.4 Documentación:
  - `docs/tickets/pendientes.md`: quitar los pendientes atendidos (1 parcial, 3 parcial, 5, 6, 7 parcial y 12) y la *nit* 1 de "Al tocar el archivo".
  - `readme.md`: los puntos 16, 17 y 19 y la ficha de TK-07, con la parte 1 hecha.
  - `CLAUDE.md`: el estado del repositorio.
  - El transcript `06-tickets-trabajo.md` y su anexo.
- [x] 9.5 Correr `python .claude/hooks/bloquear_secretos.py --escanear-repo`, `/openspec-verify-change tk-07-pantallas-conteo-lectura` y `/openspec-archive-change tk-07-pantallas-conteo-lectura`, sincronizando las specs.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida. Después, la revisión adversarial de la parte 1 en el PR #3. La parte 2 empieza cuando esa revisión cierre.
