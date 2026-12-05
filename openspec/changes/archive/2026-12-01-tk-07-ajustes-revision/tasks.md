# Tasks

## 1. Tests en rojo (mock-first)

- [x] 1.1 Con `test-writer`, en `apps/conteos/tests/test_views_lista.py`:
  - `test_lista_capturados_y_con_diferencia` (rojo: no existe `data-test="capturados"`).
  - `test_lista_paginada_de_20` (verde: regresión).
- [x] 1.2 En `apps/conteos/tests/test_views_conteo.py`:
  - `test_permisos_parciales` y `test_sin_grupo_403` (verde: regresión).
  - `test_detalle_marca_dado_de_baja` (rojo: no existe `data-test="dado-de-baja"`).
  - `test_sin_renglones_sin_encabezados` (rojo: no existe `data-test="encabezados"`).
  - `test_movimientos_con_fecha_tipo_y_cantidad` (verde: regresión).
  - `test_aviso_del_tope_de_movimientos` (rojo: ni `hay_mas` ni el aviso existen).
  - `test_detalle_sin_n_mas_1` agrega un pendiente en vez de un capturado (verde: regresión).

  Verificar con `python scripts/verificar.py --corregir <archivo>`.
- [x] 1.3 Rojo archivo por archivo, con los motivos de la tarea 1.2 y de la 1.1. Congelar los 2 archivos por su huella.

## 2. Implementación

- [x] 2.1 `apps/conteos/views.py`: `cerrado` en el contexto del detalle; en los Movimientos del período, el corte en tope + 1 y `hay_mas`, y `tope`.
- [x] 2.2 Plantillas:
  - `detalle.html`: `cerrado` y `data-test="encabezados"`, con la fila solo si hay `filas`.
  - `_lista_resultados.html`: `data-test="capturados"` y `"con-diferencia"`, en la tabla y en las tarjetas.
  - `_renglon.html`: `data-test="dado-de-baja"`.
  - `_movimientos.html`: el aviso del tope.

  Verificar con `dtest apps/conteos -q -m "not e2e"`.

## 3. Verde, huella y cierre

- [x] 3.1 Huella intacta. `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, `dtest -m lento -q` y los e2e en verde; `python scripts/verificar.py` sin errores.
- [x] 3.2 Documentación:
  - La guía de TK-07 (m6).
  - `CLAUDE.md` (n6).
  - `pendientes.md`: la cabecera de TK-07; n3 y n4 a TK-07; n5 a "Al tocar el archivo".
  - El transcript `06` con su anexo.
- [x] 3.3 `python .claude/hooks/bloquear_secretos.py --escanear-repo`, `/openspec-verify-change tk-07-ajustes-revision` y `/openspec-archive-change tk-07-ajustes-revision`, sincronizando las specs.

## Workflow follow-up

- `/commit` y `/push` solo cuando el usuario los pida, con una revisión acotada en el PR #3.
