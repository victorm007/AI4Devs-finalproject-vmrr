# Tasks

## 1. Tests en rojo (mock-first; los escribe `test-writer`)

- [x] 1.1 `apps/inventario/tests/test_formularios.py` (se agregan): origen de la Entrada sin preselección y obligatorio (M1); nota de 1000 caracteres con `\r\n` válida y guardada con `\n` (M3); `aria-describedby` y `autofocus` solo en el primer campo con error (M7). Rojo esperado: "Familiar" elegido de antemano, la nota con saltos pasa de 1000 y no hay `aria-describedby`. Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.
- [x] 1.2 `apps/inventario/tests/test_views_movimientos.py` (se agregan): saldo máximo en "Cantidad" y los 3 errores de carrera con `monkeypatch` (M2), entrada sin origen por HTTP (M1), `role="alert"` y `aria-describedby` en el HTML (M7), sin cookie `messages` (M8), "Entrada" oculta para una Entidad egresada en Existencias (N5). Rojo esperado: la entrada sin origen se guarda, no hay `role="alert"` en el campo, la cookie `messages` existe y "Entrada" aparece para José Luis egresado; los de M2 nacen en verde (regresión de la vista). Verificar con `dtest apps/inventario/tests/test_views_movimientos.py -q`.
- [x] 1.3 `apps/inventario/tests/test_views_historial.py` (se agregan): error de la corrección por HTMX con el estado actual y `HX-Redirect` al confirmar (M6), filtro de Medicamento inválido (N1). Rojo esperado: el fragmento de error no trae el aviso ni el `div#correccion`, y con `medicamento=abc` se pide elegir una Entidad. Verificar con `dtest apps/inventario/tests/test_views_historial.py -q`.
- [x] 1.4 `apps/inventario/tests/test_integracion.py`: el *docstring* incluye TK-04 (N4), sin tocar los tests. Verificar con `dtest -m integracion -q`.
- [x] 1.5 `app/e2e/test_movimientos.py` (se agregan): doble clic en una Entrada (N3), el foco en "Cantidad" tras el error (M7), y a 390 × 844 la paginación del historial con más de 20 movimientos y los botones de la corrección de 44 px (M5). Rojo esperado: el foco no está en "Cantidad" y los `.page-link` miden unos 38 px; el doble clic de la Entrada nace en verde. Verificar con `pytest -m e2e e2e/test_movimientos.py -q` en `web`.
- [x] 1.6 Rojo comprobado archivo por archivo, los demás tests en verde y la huella actualizada (`sha256sum`).

## 2. Formularios (M1, M3, M7)

- [x] 2.1 `forms.py`: opción vacía en `origen_entrada`, `NotaField` y `aria-describedby`/`autofocus` en `add_error`; el docstring aclara que filtrar las listas es ayuda de interfaz (M4; design, decisiones 1, 3 y 6). Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.

## 3. Vistas, plantillas, estilos y configuración (M5, M6, M7, M8, N1, N5)

- [x] 3.1 `views.py` (corrección con el estado actual y fragmento `_correccion.html`; filtro del historial), `_correccion.html` nuevo, `correccion.html`, `_correccion_form.html`, `_movimiento_form.html` (contenedor del error con `id` y `role="alert"`), `_resultados.html` ("Entrada" solo activa), `app.css` (44 px) y `config/settings/base.py` (`MESSAGE_STORAGE`) (design, decisiones 4 a 9). Verificar con `dtest apps/inventario apps/accounts -q -m "not e2e"` y `make e2e`.

## 4. Cierre

- [x] 4.1 Huella intacta, `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`, la cobertura de `views.py` y `forms.py` ≥ 90 % (`--cov-branch`), `dtest -m lento`, `make e2e`, `python scripts/verificar.py`, `dj makemigrations --check --dry-run` y `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.
- [x] 4.2 Documentación: la guía de TK-04 ("Lo implementado difiere…"), `CLAUDE.md` (N4) y `pendientes.md` (se quita el pendiente de la rama `except DatoInvalido`). El readme y los pendientes de los *nits* 2 y 6 ya se actualizaron. Verificar con `git diff --stat`.

## Workflow follow-up

- El usuario revisa en el navegador el foco tras un error, la corrección con otro usuario y la paginación a 390 px.
- Commit y push solo cuando el usuario los pida (`/commit` y `/push`).
- Ejecutar `/openspec-verify-change tk-04-ajustes-revision` y `/openspec-archive-change tk-04-ajustes-revision`, sincronizando las specs.
