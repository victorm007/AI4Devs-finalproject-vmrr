# Tasks

## 1. Mixins comunes, en verde (guía, paso 1; la hace `implementer` como preparación)

- [x] 1.1 Crear `app/apps/vistas.py` con `SinCacheMixin`, `PaginaToleranteMixin` y `HtmxLoginMixin` (design, decisión 1) y hacer que `ExistenciasView` herede `SinCacheMixin, HtmxLoginMixin, PaginaToleranteMixin, LoginRequiredMixin, PermissionRequiredMixin, ListView`, sin su `never_cache`, `dispatch`, `paginate_queryset`, `_es_fragmento` ni `handle_no_permission`. Es un *refactor* protegido por los tests de TK-03, que no cambian. Verificar con `dtest apps/inventario apps/accounts -q -m "not e2e"` en verde.

## 2. Tests en rojo (mock-first; guía, paso 2 y sección 3; los escribe `test-writer`)

- [x] 2.1 `apps/inventario/tests/test_selectors.py` (se agregan): orden y filtro de `historial_movimientos`, origen y destino, marcas de corrección, N+1 y el `EXPLAIN` `lento` con `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`. Rojo esperado: `ImportError: cannot import name 'historial_movimientos'`. Verificar con `dtest apps/inventario/tests/test_selectors.py -q`.
- [x] 2.2 `apps/inventario/tests/test_formularios.py` (se agregan): `CantidadField` (formatos rechazados y aceptados), motivo obligatorio con `aria-invalid`, sin `CORRECCION`, destinos activos y origen con egresados. Rojo esperado: `ImportError: cannot import name 'CantidadField'`. Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.
- [x] 2.3 `apps/inventario/tests/test_views_movimientos.py` (nuevo): los Scenarios de HU-01 por HTTP como `app_user`, el `403` de *Solo lectura*, el login sin sesión y con HTMX, el fragmento, el `HX-Redirect`, el prellenado, las acciones por renglón, el menú y las etiquetas sin JavaScript en línea. Rojo esperado: `NoReverseMatch: Reverse for 'entrada' not found`. Verificar con `dtest apps/inventario/tests/test_views_movimientos.py -q`.
- [x] 2.4 `apps/inventario/tests/test_views_historial.py` (nuevo): historial, marcas, filtros en vivo (fragmento, página completa al restaurar el historial, `HX-Redirect` sin sesión y paginación con `hx-get`), corrección con su confirmación y sus 3 errores, permisos y `404`. Rojo esperado: `NoReverseMatch: Reverse for 'historial' not found`. Verificar con `dtest apps/inventario/tests/test_views_historial.py -q`.
- [x] 2.5 `apps/inventario/tests/test_views_sin_cache.py` (nuevo): `no-store` y `Vary` en las 6 pantallas, también en la redirección al login. Rojo esperado: `NoReverseMatch` en las 5 rutas nuevas; los casos de `inventario:existencias` nacen en verde desde la tarea 1.1. Verificar con `dtest apps/inventario/tests/test_views_sin_cache.py -q`.
- [x] 2.6 `apps/inventario/tests/test_integracion.py` (se agregan): formulario → servicio → base → Existencias → conciliación. Rojo esperado: `NoReverseMatch` en los tests nuevos; los de TK-03 siguen en verde. Verificar con `dtest apps/inventario/tests/test_integracion.py -q`.
- [x] 2.7 `app/e2e/test_movimientos.py` (nuevo), como `operador.demo`, sin errores de JavaScript ni violaciones de CSP: entrada, doble clic, error sin recargar, corrección, filtros del historial en vivo, acciones de Existencias y celular a 390 px. Rojo esperado: `404` en `/inventario/entradas/`. Verificar con `docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e e2e/test_movimientos.py -q`.
- [x] 2.8 Rojo comprobado archivo por archivo, el resto de la suite en verde y los tests congelados por su huella (`sha256sum`).

## 3. Selector del historial (guía, paso 3)

- [x] 3.1 `apps/inventario/selectors.py`: `movimientos_con_detalle()` e `historial_movimientos(*, entidad, medicamento=None)` (design, decisión 8). Verificar con `dtest apps/inventario/tests/test_selectors.py -q` y `dtest apps/inventario/tests/test_selectors.py -m lento -q`.

## 4. Formularios (guía, paso 4)

- [x] 4.1 `apps/inventario/forms.py`: `CantidadField`, `FormularioBootstrap`, `EntradaForm`, `TransferenciaForm`, `BajaForm`, `CorreccionForm` y `FiltroHistorialForm`; `FiltroExistenciasForm` usa `entidades_ordenadas()` sin cambiar su orden (design, decisiones 2 y 3). Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.

## 5. Vistas y URLs (guía, paso 5)

- [x] 5.1 `apps/inventario/views.py`: `RegistrarMovimientoView` con `EntradaView`, `TransferenciaView` y `BajaView`, `HistorialView` y `CorreccionView` (design, decisiones 4, 5, 7, 9 y 10); `apps/inventario/urls.py` con las 5 rutas. Verificar con `dtest apps/inventario/tests/test_views_movimientos.py apps/inventario/tests/test_views_historial.py -q`: pasan los de permisos y redirección.

## 6. Plantillas y estilos (guía, paso 6)

- [x] 6.1 `movimiento_form.html`, `_movimiento_form.html`, `historial.html` (filtros en vivo) y `_historial_resultados.html` (tabla, tarjetas y paginación con `hx-get`), `_detalle_movimiento.html`, `correccion.html` y `_correccion_form.html`; los controles de 44 px en `static/css/app.css` (design, decisiones 6 y 12). Verificar con `dtest apps/inventario/tests/test_views_movimientos.py apps/inventario/tests/test_views_historial.py apps/inventario/tests/test_views_sin_cache.py -q` (todos, salvo las acciones por renglón y el menú) y `python scripts/verificar.py`.

## 7. Acciones en Existencias y menú (guía, paso 7)

- [x] 7.1 Las acciones en la tabla y las tarjetas de `_resultados.html` y el menú de `base.html` (design, decisión 11). Verificar con `dtest apps/inventario apps/accounts -q -m "not e2e"` en verde, también `test_sin_n_mas_1` de TK-03.
- [x] 7.2 e2e en verde. Verificar con `make e2e` (los de TK-03 y los de `test_movimientos.py`).

## 8. Integración (guía, paso 8; `integracion.md`)

- [x] 8.1 `test_integracion.py` en verde y `docs/tickets/integracion.md` con la ampliación de TK-04 (sección 2) y la prueba de humo con `curl` (sección 3). Verificar con `dtest -m integracion -q`.

## 9. Cierre (guía, secciones 5 y 6; definición de hecho)

- [x] 9.1 Huella intacta y suite completa: `sha256sum -c`, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, `dtest -m lento apps/inventario/tests/test_selectors.py -q` y `make e2e`.
- [x] 9.2 Cobertura del ticket ≥ 90 %: `dtest apps/inventario -m "not e2e" --cov=apps.inventario.views --cov=apps.inventario.forms --cov-branch --cov-fail-under=90 -q`.
- [x] 9.3 Sección 5 de la guía con el mock cargado: el `curl` de la baja de 5 Atorvastatina ("Existencia insuficiente: hay 1 dosis disponible."), el `403` de `consulta.demo`, el `Cache-Control` del historial y `v_conciliacion_existencia` con 0 filas.
- [x] 9.4 Definición de hecho: `python scripts/verificar.py` sin errores, `dj makemigrations --check --dry-run` sin cambios, `git grep -n "\.save()\|objects.create" apps/inventario/views.py apps/inventario/forms.py` sin resultados y `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.
- [x] 9.5 Documentación: la ficha de TK-04 en `readme.md` al día (sus casillas se marcan en el PR, como las de TK-02 y TK-03), `CLAUDE.md` (estado del repositorio), `docs/tickets/pendientes.md` (se quitan los 4 de TK-04; la parte de la cantidad para la V2 pasa a TK-05) y las diferencias con la guía. Verificar con `git diff --stat`.

## Workflow follow-up

- Revisión manual en Chrome y Firefox, a 390 px, Lighthouse ≥ 90 en un formulario con errores y en el historial, consola sin avisos de CSP y capturas para el PR: la hace el usuario.
- Commit y push solo cuando el usuario los pida (`/commit` y `/push`).
- Ejecutar `/openspec-verify-change tk-04-formularios-movimientos` y `/openspec-archive-change tk-04-formularios-movimientos`, sincronizando las specs.
