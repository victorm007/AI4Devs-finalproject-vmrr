# Tasks

## 1. Tests en rojo (mock-first; los escribe `test-writer`)

- [x] 1.1 `apps/inventario/tests/test_selectors.py`: homónimos que no se mezclan (M1). Rojo esperado: los renglones de las 2 "Ana Ruiz" intercalados. Verificar con `dtest apps/inventario/tests/test_selectors.py -q`.
- [x] 1.2 `apps/inventario/tests/test_formularios.py`: homónimos en la lista de entidades (M1). Rojo esperado: "Ana Ruiz Mora" antes que "Ana Ruiz López" si se registró primero. Verificar con `dtest apps/inventario/tests/test_formularios.py -q`.
- [x] 1.3 `apps/inventario/tests/test_views_existencias.py`:
  - paginación con 25 renglones (M2) y página fuera de rango (`200` con la última);
  - `Cache-Control: no-store`, `Vary` con `HX-History-Restore-Request` y `historyCacheSize: 0` (m2);
  - filtro de Medicamento visible y "Quitar" (m3);
  - `hx-swap-oob="innerHTML"` (m10) y `submit` en `hx-trigger` (nit);
  - fecha en hora de Ciudad de México (m8);
  - el N+1 con `django_assert_num_queries` (m5).

  Rojo esperado: `Http404`, falta `no-store` y faltan los textos y atributos nuevos. Verificar con `dtest apps/inventario/tests/test_views_existencias.py -q`.
- [x] 1.4 `app/e2e/test_existencias.py`:
  - la etiqueta de "Incluir sin saldo" de 44 px (m1);
  - Enter sin recarga (nit);
  - "Siguiente" en vivo (M2);
  - "Atrás" tras cerrar sesión (m2);
  - el contenedor `#aviso` que permanece (m10).

  Rojo esperado: la etiqueta mide menos de 44 px, Enter recarga, "Atrás" muestra renglones y `#aviso` se reemplaza. Verificar con `make e2e`.
- [x] 1.5 `tests/test_makefile.py`: la receta `test` con `pytest -q -m "not e2e"` (m6). Nace en verde: el `Makefile` ya lo tiene, así que se valida quitando `-m "not e2e"` a propósito. Verificar con `python -m pytest tests/test_makefile.py -q -p no:cacheprovider`.
- [x] 1.6 Rojo comprobado archivo por archivo, el resto de la suite en verde y los tests congelados por su huella.

## 2. Implementación (`implementer`)

- [x] 2.1 Orden con desempates en `selectors.py` y en `forms.py` (design, decisión 1). Verificar con `dtest apps/inventario/tests/test_selectors.py apps/inventario/tests/test_formularios.py -q`.
- [x] 2.2 `paginate_queryset` con `get_page()`, `never_cache` y `Vary` en `views.py` (decisiones 2 y 4). Verificar con `dtest apps/inventario/tests/test_views_existencias.py -q`.
- [x] 2.3 Plantillas y estáticos (decisiones 3 y 5 a 8): `_resultados.html` (filtro visible, `show:`, `innerHTML`), `_aviso.html`, `existencias.html` (`submit`), `base.html` (`historyCacheSize: 0`) y `app.css` (etiqueta de 44 px). Verificar con `dtest apps/inventario -q -m "not e2e"`, `make e2e` y `python scripts/verificar.py`.
- [x] 2.4 `app/pyproject.toml`: `testpaths` sin `e2e` y la descripción del marcador (decisión 9). Verificar con `docker compose exec web pytest --collect-only -q | grep -c "^e2e/"`, que debe dar 0, y con `make e2e`.

## 3. Verde y cierre

- [x] 3.1 Huella intacta y suite completa: `sha256sum -c`, `make test-ci`, `dtest -m lento -q`, `make e2e` y `python -m pytest tests -q -p no:cacheprovider`.
- [x] 3.2 Documentación (decisión 10):
  - ADR-0002 con su línea de "Actualización";
  - la ficha de TK-03 en el readme, con el anexo de `06` regenerado;
  - la guía de TK-03 (tabla "Lo implementado difiere");
  - la guía de HB-10 (imagen sin Playwright ni Chromium, y la nota de m9 en su sección 0.5);
  - `docs/tickets/pendientes.md`: m9 a HB-10, el nit de `normalizar` a TK-05, los demás nits a "Al tocar el archivo", y sale la paginación;
  - los registros del CI ya hechos en `pendientes.md` y en las guías de HB-03 y TK-03;
  - el transcript `06`.

  Verificar con `git diff --stat`.
- [x] 3.3 Definición de hecho: `python scripts/verificar.py` sin errores, `dj makemigrations --check --dry-run` sin cambios, cobertura ≥ 80 % en `apps/`, `openspec validate tk-03-ajustes-revision --strict` y `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.

## Workflow follow-up

- Commit y push solo cuando el usuario los pida (`/commit` y `/push`). Después, la revisión acotada de `adversarial-reviewer` sobre el commit.
- `/openspec-verify-change tk-03-ajustes-revision` y `/openspec-archive-change tk-03-ajustes-revision`, sincronizando las specs.
