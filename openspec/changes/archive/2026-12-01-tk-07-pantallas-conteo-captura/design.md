# Design · TK-07, parte 2

## Context

Ver proposal.md (Why). La parte 1 dejó `apps/conteos/views.py` con `Fila` (sin `form`), `ConteoMixin` (`conteo`, `url_detalle`, `fila()` que solo envuelve el renglón) y 3 vistas de lectura; `_renglon.html` ya tiene la rama `{% if fila.form %}` y `_resultado.html` ya dibuja `fila.url_resolver` y `fila.resuelto_con`. El servicio (`conteos/services.py`), sus excepciones y los 2 selectores de TK-06 no cambian (punto de integración 12). Los permisos de escritura ya existen (`conteos/0006_permisos_grupos`, punto 18). El código de referencia es el de los pasos 4 a 8 de `docs/tickets/TK-07-pantallas-conteo.md`; esta parte escribe lo que la tabla de la sección 0.6 le asigna.

## Goals / Non-Goals

**Goals:** cada vista llama al servicio una sola vez por petición (una transacción por operación, pendiente 10); la captura con HTMX nunca reemplaza el `<form>` al guardar; los 8 `POST` de las pantallas, con CSRF probado desde el HTML.

**Non-Goals:** cambiar `services.py` (su *docstring* sobre los *deadlocks* pasa a "Al tocar el archivo"), mover las reglas de formato al servicio (V2) y unificar el *parser* HTML de los tests (pendiente "Al tocar el archivo").

## Decisions

Las 7 decisiones de la guía (sección 0.4) siguen vigentes; la 1 y la 2 las confirmó el dueño del producto el 30 de noviembre de 2026, y la 3 y la 5 están en ADR-0028:

1. **Guardar una baja o una entrada desde el conteo lleva al historial de la Entidad** (el punto 15 no cambia). "Cancelar" sí vuelve al conteo (`volver`). Alternativa descartada: un parámetro `siguiente` en los 3 formularios de TK-04.
2. **Un Medicamento dado de baja con saldo 0 sigue como pendiente**, con "Dado de baja", y se captura con 0. `renglones_del_conteo` no cambia.
3. **Cuadrícula por renglón** (ADR-0028), ya hecha en la parte 1.
4. **Las 2 consultas de los renglones no son una lectura consistente** (docstring de `DetalleConteoView`, parte 1).
5. **La captura no sigue PRG ni bloquea el doble envío** (ADR-0028): es idempotente. Con HTMX responde solo `#resultado-N`; un error responde el `<form>` con `HX-Retarget: #captura-N` y `HX-Reswap: outerHTML`; la primera captura correcta después de un error (campo oculto `habia_error`) responde `_captura_corregida.html` (el `<form>` limpio y el resultado con `hx-swap-oob`). Sin HTMX, `302` a `/conteos/<id>/#renglon-<med>`. Alternativa descartada: reemplazar el `<li>`, que pierde el foco y la petición en cola de HTMX 2.
6. **El menú** (parte 1). En esta parte se mide a 390 px y con un nombre de 40 caracteres: si una entrada no llega a 44 px o la barra se parte, se corrige en `app.css` (`min-height` en `.navbar .nav-link`, `.dropdown-item` y el botón de cerrar sesión por debajo de `xl`; el nombre con `text-truncate` y un ancho máximo, conservando el texto completo en el DOM).
7. **Una sola parte 2** (≈ 440 líneas de Python; decisión del dueño del producto del 1 de diciembre de 2026). No se parte en 2a y 2b.

Decisiones propias de esta parte:

8. **`action` de cada formulario con `{% url %}`**, no con `request.get_full_path`: el `<form>` de agregar vive en el detalle (`/conteos/2/`) y debe enviar a `conteos:agregar`; igual la captura (`conteos:captura`), el cierre (`conteos:cierre`) e iniciar (`conteos:iniciar`, sin la *query*: `?entidad=` solo prellena el `GET`). `test_views_csrf.py` busca el `<form>` por ese `action` exacto.
9. **El escenario 9 se documenta con una "Ampliación de TK-07"** en `docs/tickets/integracion.md` (como TK-04 y TK-06), y el conteo de escenarios pasa de 8 a 9. El ancla del paso 7 de la guía de TK-05 pasa a "después de 'Ampliación de TK-07'". El *docstring* de `test_integracion.py` lleva el párrafo del escenario 9 con su rojo (decisiones del dueño del producto del 1 de diciembre de 2026).
10. **2 tests de la parte 1 se corrigen al volver a congelar `test_views_conteo.py`** (revisión acotada de `0606cc1`): `test_detalle_sin_n_mas_1` conserva su pendiente y agrega un capturado (con `conteos.services.capturar_renglon`), con el mismo número de consultas en las 3 respuestas; `test_movimientos_con_fecha_tipo_y_cantidad` compara "−1 dosis" y "#28 Baja". Los 2 nacen en verde (regresión). Los demás tests de la parte 1 no cambian, salvo que se agregan iniciar y el cierre a `PANTALLAS_SIN_SCRIPTS`.
11. **Los e2e nuevos del menú van en tests nuevos** (`test_menu_en_el_celular`, `test_menu_con_un_nombre_largo`), sin tocar `test_menu_en_una_linea_o_colapsado`. El usuario de nombre largo se crea en el test con una contraseña inventada y el grupo *Lectura y escritura*.

## Risks / Trade-offs

- [El límite de la cola de HTMX: tras un error, una cifra escrita mientras viaja la respuesta se descarta] → la pantalla nunca contradice a la base (el `<form>` nuevo trae la cifra de la respuesta); lo fija `test_tras_un_error_la_pantalla_coincide_con_la_base`.
- [Escribir y pulsar "Cerrar conteo" sin salir del campo puede cortar la captura] → la confirmación lista lo contado con su cifra y lo que queda sin contar (`test_cerrar_sin_salir_del_campo`).
- ["Ya registrado" depende de que la nota no se cambie en el formulario] → es una ayuda; el historial sigue mostrando el Movimiento.
- [Los e2e con `page.route` y retrasos de 500 ms pueden ser lentos o inestables en Docker Desktop] → esperas con `expect(...)` y no con `sleep`.

## Migration Plan

Sin migraciones ni dependencias nuevas. Se despliega con `make actualizar` (imagen, migraciones y `collectstatic`, por `avisos.js` y `app.css`). Vuelta atrás: revertir el commit.
