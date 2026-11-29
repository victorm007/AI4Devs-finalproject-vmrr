# Ajustes de la revisión adversarial de TK-03

**Historia:** HU-02 · **Ticket:** TK-03 · **Épica:** EP-03

## Why

La revisión adversarial de `19ac6cb` (PR #3) no encontró bloqueantes ni contradicciones con un ADR aceptado. Encontró 2 hallazgos mayores:

- **M1:** 2 residentes con el mismo primer nombre y primer apellido intercalan sus renglones, porque el orden no tiene más desempates que esos 2 campos. Eso contradice la regla de HU-02: "dentro de cada uno, por nombre comercial".
- **M2:** la paginación de 20 nunca se ejecuta en un test. Además, una página fuera de rango responde `404`, que HTMX no muestra, y después de "Siguiente" la vista se queda abajo.

Los menores son de 3 tipos:

- **Comportamiento:**
  - m1: el control táctil de "Incluir sin saldo" mide menos de 44 px.
  - m2: después de cerrar sesión, "Atrás" puede mostrar existencias guardadas en el navegador.
  - m3: el filtro de Medicamento está activo sin que se vea.
  - m10: el aviso reemplaza el nodo `role="status"` entero.
  - Nit: Enter en "Buscar" recarga la página completa.
- **Pruebas:**
  - m5: el N+1 no usa `django_assert_num_queries`.
  - m6: `tests/test_makefile.py` no detecta que `make test` incluya los e2e, y `testpaths` los recoge.
  - m8: el formato y la zona horaria de la fecha no tienen test.
- **Documentación:**
  - m4: ADR-0002 y la ficha de TK-03 no mencionan la restauración del historial.
  - m7: el estado del CI no coincide entre documentos.

## What Changes

- **Orden (M1):** después de primer apellido y primer nombre, el selector y la lista "Residente u Hogar" ordenan por segundo apellido, segundo nombre y la Entidad, todo sin acentos.
- **Paginación (M2):**
  - Una página fuera de rango muestra la última, no un `404`.
  - "Anterior" y "Siguiente" llevan la vista al inicio de los resultados.
  - Tests con más de 20 renglones, registrados con el servicio de Movimientos.
- **Controles táctiles (m1):** la etiqueta de "Incluir sin saldo" mide al menos 44 px de alto, y el e2e mide la etiqueta.
- **Historial y caché (m2):**
  - La vista responde con `Cache-Control: no-store` (`never_cache`).
  - Varía también por `HX-History-Restore-Request`.
  - HTMX no guarda instantáneas en el navegador (`historyCacheSize: 0`).
  - Después de cerrar sesión, "Atrás" no muestra existencias.
- **Filtro visible (m3):** con un Medicamento elegido, los resultados muestran "Medicamento: <nombre, presentación y concentración>" con el enlace "Quitar", que conserva los demás filtros.
- **Aviso accesible (m10):** el aviso cambia solo el contenido de `#aviso` (`hx-swap-oob="innerHTML"`). El nodo `role="status"` permanece.
- **Enter (nit):** HTMX atiende también el `submit` del formulario, así que Enter no recarga la página.
- **Fecha (m8):** un test fija `actualizado_en` en UTC y comprueba `d/m/Y H:i` en hora de Ciudad de México.
- **Pruebas (m5, m6):**
  - `test_sin_n_mas_1` usa `django_assert_num_queries`.
  - `tests/test_makefile.py` exige `pytest -q -m "not e2e"`.
  - `app/pyproject.toml` quita `e2e` de `testpaths` y actualiza la descripción del marcador.
- **Documentación (m4, m7):**
  - ADR-0002 y la ficha de TK-03 recogen la restauración del historial, con una línea de "Actualización" que no cambia la decisión.
  - Se sincroniza el anexo de `06-tickets-trabajo.md`.
  - Se registra el CI verde en `pendientes.md` y en las guías de HB-03 y TK-03.
  - La guía de TK-03 suma estas diferencias.
  - La guía de HB-10 dice que la imagen de producción tampoco lleva Playwright ni Chromium.
  - El requisito "Makefile de desarrollo local" vuelve al texto previo a TK-03: su Scenario ya dice que `make test` excluye los e2e.
- **A `pendientes.md`:**
  - m9 (estáticos sin huella y `expires 7d`) a HB-10, con la nota también en su guía.
  - El nit de `normalizar` (NFKD contra `unaccent`) a TK-05.
  - Los demás nits a "Al tocar el archivo": el `change` sin `changed`, el test del servidor como `app_user` y el `403` sin barra.
  - Sale el pendiente de la paginación.

**Fuera de alcance:** la huella de los estáticos (m9, HB-10), la API (TK-05) y los botones de Movimientos (TK-04).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: el orden con desempates, la página fuera de rango, el filtro de Medicamento visible, el historial sin caché, el aviso accesible, Enter sin recarga, los 44 px de la etiqueta y la fecha con su formato.
- `infraestructura`: el requisito "Makefile de desarrollo local" recupera su texto anterior (el Scenario de TK-03 ya cubre los e2e), y los e2e quedan fuera de `testpaths`.

## Impact

- **Código:**
  - `app/apps/inventario/selectors.py`, `forms.py` y `views.py`;
  - las plantillas `inventario/existencias.html`, `_resultados.html` y `_aviso.html`;
  - `app/templates/base.html`, `app/static/css/app.css` y `app/pyproject.toml`.
- **Tests:**
  - `app/apps/inventario/tests/test_selectors.py`, `test_formularios.py` y `test_views_existencias.py`;
  - `app/e2e/test_existencias.py`;
  - `tests/test_makefile.py` (herramienta del repositorio).
- **Documentación:**
  - `docs/adr/0002-renderizado-en-servidor-con-htmx.md`;
  - `readme.md` (ficha de TK-03) y el anexo de `06-tickets-trabajo.md`, con su transcript;
  - las guías de TK-03, HB-03 y HB-10, y `docs/tickets/pendientes.md`.
- **Puntos de integración** (readme.md, sección 6): el 9 (`buscar_existencias`) conserva su firma y solo afina el orden; TK-05 lo hereda. Consume el 7 (*fixtures*) y el 11 (`Entidad.__str__`). No cambia ningún contrato.
- **ADR aplicables:**
  - [ADR-0002](../../../docs/adr/0002-renderizado-en-servidor-con-htmx.md): HTMX, el historial y *responsive*; se le agrega una actualización sin cambiar la decisión.
  - [ADR-0017](../../../docs/adr/0017-busqueda-sin-acentos-con-trigram.md): el orden con `sin_acentos()`.
  - [ADR-0021](../../../docs/adr/0021-autorizacion-por-grupos-en-el-servidor.md): sin existencias visibles tras cerrar sesión.
  - [ADR-0023](../../../docs/adr/0023-pruebas-contra-postgresql-real.md): pruebas contra PostgreSQL real.
