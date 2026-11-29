# Design

## Context

Ver `proposal.md` (Why). El cambio archivado `2026-11-28-tk-03-pantalla-existencias` dejó la pantalla en verde. Lo que condiciona estos ajustes:

- El mock tiene 13 Existencias (12 con saldo) y ningún homónimo. La paginación y el desempate solo se ven con datos agregados en el test, registrados con `services` como `app_user` (*fixture* `como_app_user`). No se modifican `demo.json` ni `conftest.py`.
- `ListView.paginate_queryset` lanza `Http404` con una página inválida, y HTMX no muestra el cuerpo de un `404`.
- HTMX 2.0.11 guarda instantáneas del DOM en `sessionStorage` (`htmx-history-cache`) y, con "Atrás", las restaura sin pedir nada al servidor.
- `_aviso.html` y el borrado del aviso en `_resultados.html` usan `hx-swap-oob="true"` (`outerHTML`).
- `testpaths` de `app/pyproject.toml` incluye `e2e`. `make test` ya excluye los e2e con `-m "not e2e"`, pero `tests/test_makefile.py:63` solo busca `pytest -q`.

## Goals / Non-Goals

**Goals:**
- Que cada hallazgo aceptado tenga su test, con el rojo comprobado antes de corregirlo.
- No cambiar la firma de `buscar_existencias` (punto de integración 9).

**Non-Goals:**
- La huella de los estáticos (m9): va a HB-10, con el despliegue.
- Cambiar el mock compartido.

## Decisions

1. **Desempate del orden (M1).** Después de `sin_acentos(primer_apellido)` y `sin_acentos(primer_nombre)`, se agregan `sin_acentos(segundo_apellido)`, `sin_acentos(segundo_nombre)` y `entidad_id`. Después siguen el nombre comercial, la concentración y el `id`. El `entidad_id` asegura que los renglones de una misma Entidad vayan juntos aunque los 4 nombres coincidan. `FiltroExistenciasForm` usa el mismo desempate en la lista de entidades. *Alternativa descartada:* solo `entidad_id` tras el primer nombre, que dejaría a "Ana Ruiz Mora" antes que "Ana Ruiz López" si se registró primero.
2. **Página fuera de rango (M2).** `ExistenciasView` sobrescribe `paginate_queryset` con `Paginator.get_page()`, que devuelve la última página si el número es mayor y la primera si no es un número (spec: `?page=99` da la última y `?page=abc` la primera). *Alternativa descartada:* responder el `404` con `HX-Reswap`; para el usuario, ver la última página es más útil y funciona igual sin HTMX.
3. **Volver al inicio al paginar (M2).** Los enlaces de paginación llevan `hx-swap="innerHTML show:#resultados:top"`.
4. **Historial y caché (m2).**
   - La vista se decora con `never_cache`, que pone `Cache-Control: max-age=0, no-cache, no-store, must-revalidate, private`.
   - `patch_vary_headers` agrega `HX-History-Restore-Request`.
   - En `base.html`, `htmx-config` suma `"historyCacheSize": 0`. Así, con "Atrás", HTMX pide la página al servidor (`HX-History-Restore-Request`) y la sesión cerrada termina en el login.
   - El `403` y el `404` siguen sin `Vary`: con `get_page()` ya no hay `404`, y un `403` no se guarda en caché por heurística.
5. **Filtro de Medicamento visible (m3).** `_resultados.html` muestra, si `form.cleaned_data.medicamento`, la línea "Medicamento: {{ medicamento }} {{ presentación }} {{ concentración }}" con el enlace "Quitar" a `{% url %}{% querystring medicamento=None page=None %}`. Al estar en el fragmento, se actualiza con cada búsqueda.
6. **Aviso con `innerHTML` (m10).** `_aviso.html` (con `oob`) y el borrado en `_resultados.html` usan `hx-swap-oob="innerHTML:#aviso"`. En la página completa, `#aviso` se dibuja una vez con `role="status"`.
7. **Enter sin recarga (nit).** `hx-trigger` del formulario: `input changed delay:300ms from:#id_q, change, submit`. HTMX cancela el envío nativo cuando atiende `submit`.
8. **44 px en la etiqueta (m1).** `app.css` da `min-height: 44px` y `display: inline-flex; align-items: center` a `#filtros .form-check-label`. El e2e mide `label[for=id_incluir_sin_saldo]`.
9. **Pruebas (m5, m6, m8).**
   - `test_sin_n_mas_1` mide con `django_assert_num_queries` el número de la búsqueda de 1 renglón y lo exige en la de 13.
   - `tests/test_makefile.py` espera `pytest -q -m "not e2e"`.
   - `testpaths = ["apps", "config"]` y la descripción del marcador `e2e` se actualiza.
   - El test de la fecha fija `actualizado_en` con `ejecutar_sql` como `app_owner` (dato de partida, no regla de negocio).
10. **Documentación (m4, m7).**
    - ADR-0002 recibe una línea de "Actualización" (2026-11-28, revisión de TK-03), como la de HB-08: la restauración del historial también recibe la página completa. No cambia la decisión.
    - La ficha de TK-03, punto 3 de la descripción técnica, dice lo mismo; el anexo de `06` se regenera.
    - Los artefactos archivados y las respuestas ya registradas del transcript son historia y no se reescriben.

## Risks / Trade-offs

- [El e2e de "Atrás tras cerrar sesión" depende del *back-forward cache* de Chromium] → con `no-store`, Chromium no usa el bfcache para esa página, y con `historyCacheSize: 0` HTMX pide la página al servidor. Si el navegador aún restaura la página desde memoria, se reporta como disputa y no se cambia el test.
- [`historyCacheSize: 0` hace que "Atrás" siempre pida la página al servidor] → con el mock, el fragmento tarda menos de 300 ms. Es el costo de no dejar Existencias en el navegador de un equipo compartido.
- [Quitar `e2e` de `testpaths` cambia lo que corre un `pytest` sin rutas] → es justo el objetivo. El CI ya usa `pytest -m e2e e2e/` y `make e2e` nombra la carpeta.
