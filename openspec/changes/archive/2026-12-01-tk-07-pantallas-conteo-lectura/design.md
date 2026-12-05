# Design

## Context

TK-06 dejó, en `apps/conteos`, el servicio (`services.py`), los selectores `renglones_del_conteo` y `listar_conteos` (punto de integración 12) y los permisos de los grupos (`conteos/0006_permisos_grupos`, punto 18). No hay pantallas. TK-04 dejó lo que estas pantallas reutilizan:
- Los *mixins* de `app/apps/vistas.py` (punto 16).
- El selector `historial_movimientos` (punto 17).
- `FormularioBootstrap` y los campos de `apps/inventario/forms.py`, y la plantilla `inventario/_detalle_movimiento.html`.

La guía de TK-07 (`docs/tickets/TK-07-pantallas-conteo.md`) tiene el código de referencia de las 2 partes. Este cambio es la parte 1 (sección 0.6), y su línea es no escribir en los conteos.

## Goals / Non-Goals

**Goals:**
- La lista, el detalle de solo lectura y los Movimientos del período, para los 2 grupos, sin reglas de negocio en las vistas.
- `historial_movimientos` con `desde` y `hasta`, sin cambiar lo que devuelve sin ellos, y con los índices de la consulta c.
- Las piezas que la parte 2 reutiliza:
  - `FormularioHtmxMixin` y `url_segura` en `apps/vistas.py`.
  - `Fila`, `ConteoMixin` y `_renglon.html` completo.
  - Los filtros de presentación.
- 3 pendientes de TK-04: el foco del error general, el menú medido y las pantallas nuevas en `test_views_sin_cache.py`.

**Non-Goals:**
- Todo lo que escribe en un conteo (iniciar, capturar, agregar y cerrar) y lo que solo sirve a esas acciones, que es la parte 2 (`tk-07-pantallas-conteo-captura`):
  - "Registrar baja/entrada" y "Ya registrado".
  - El aviso de conexión.
  - `test_views_csrf.py` y el escenario 9.
- El conteo impreso (TK-11) y la API de conteos (V2).

## Decisions

Son las 7 decisiones de la guía, sección 0.4 (la 1 y la 2, confirmadas por el dueño del producto el 30 de noviembre de 2026; la 3 y la 5, en ADR-0028). Esta parte aplica la 3, la 4, la 6 y la 7. La 1, la 2 y la 5 son de la parte 2, y se anotan para que el diseño quede completo.

1. **Guardar una baja o una entrada desde el conteo lleva al historial de la Entidad** (parte 2), como desde cualquier otra pantalla: el punto 15 no cambia y TK-04 no se toca. Volver al conteo al guardar queda como mejora.
2. **Un Medicamento dado de baja con saldo 0 sigue como pendiente** (parte 2), con la marca "Dado de baja": HU-03 lista los agotados para confirmar que no queda nada. `renglones_del_conteo` no cambia. La marca ya la dibuja `_renglon.html` desde esta parte.
3. **El detalle es una lista con cuadrícula, no tabla y tarjetas** (ADR-0028, que supersede en parte a ADR-0002). En la parte 2 cada campo de captura debe existir una sola vez. Por eso `_renglon.html` se escribe completo desde ahora: tiene la rama `{% if fila.form %}`, y como `Fila` todavía no tiene `form`, se dibuja la de solo lectura. La lista de conteos y los Movimientos del período solo se leen, así que sí usan tabla en escritorio y tarjetas en el celular, como el historial.
   - Alternativa descartada: tabla y tarjetas también en el detalle. En la parte 2 duplicaría los campos (2 `id` iguales, 2 `<label>`).
4. **El detalle acepta que las 2 consultas de `renglones_del_conteo` no sean una lectura consistente** (pendiente 12). Si otro usuario confirma una captura entre las 2, ese Medicamento sale como pendiente en esa respuesta, sin duplicarse ni mostrar lo registrado, y la siguiente petición lo corrige. Lo dice el *docstring* de `DetalleConteoView`.
   - Alternativa descartada: `REPEATABLE READ`. Pediría una transacción en una vista de solo lectura, sin beneficio visible con 1 a 3 usuarios.
5. **La captura no sigue PRG ni bloquea el doble envío** (parte 2; ADR-0028).
6. **El menú agrupa los 3 registros en el desplegable "Registrar" y se expande desde 1200 px** (`navbar-expand-xl`). Se midió con Chromium y Bootstrap 5.3.9: con 7 entradas, la barra solo cabe en una línea desde 1400 px, y con 5 cabe desde 1200 px. Los 3 enlaces conservan su texto y su permiso, así que los tests del menú de TK-04 no cambian. El desplegable usa el `bootstrap.bundle.min.js` que ya carga `base.html` (`data-bs-toggle="dropdown"`), sin JavaScript en línea.
7. **TK-07 se entrega en 2 partes**, porque su código de referencia ronda las 700 líneas de Python. La parte 1 no escribe en los conteos: si iniciar estuviera aquí, el conteo nuevo quedaría `EN_PROCESO` sin forma de capturarlo ni cerrarlo, y `uq_conteo_en_proceso` impediría iniciar otro de esa Entidad.

Decisiones de esta parte:

8. **El período compara `fecha_hora` con 2 instantes de la hora del hogar**, no con `fecha_hora__date__range`. `_inicio_del_dia(dia)` da las 00:00 de ese día en `TIME_ZONE`: `desde` se filtra con `>=` sobre su inicio, y `hasta` con `<` sobre el inicio del día siguiente. Django traduce `__date` a `(fecha_hora AT TIME ZONE ...)::date`, una expresión que ningún índice de `movimiento` cubre (ADR-0018). Con `hasta = date.max` no hay día siguiente, y no se pone tope. Lo fija un `EXPLAIN` propio por el ORM (`lento`).
9. **Los mensajes de error en rojo de `base.html` pasan a la parte 2.** La tabla 0.6 de la guía los pone en la parte 1, pero hoy ninguna vista emite `messages.error`. El primero que lo hace es la captura en un conteo que otro cerró (parte 2), y su test (`test_capturar_en_un_conteo_que_otro_cerro`) es de la parte 2. En la parte 1 sería una rama sin uso ni test.
10. **`Fila` y `ConteoMixin` sin nada de la parte 2.** `views.py` no usa `from __future__ import annotations`, así que la anotación `CapturaForm | None` daría `NameError` sin su import (revisión de `77be9b3`, menor 3). La parte 1 usa la `Fila` sin `form` y un `fila()` que solo envuelve el renglón. `_resultado.html` lee `fila.url_resolver` y `fila.resuelto_con`, que aquí valen `""` y `[]`.
11. **Los permisos.**
    - La lista y el detalle piden `conteos.view_conteofisico`.
    - Los Movimientos del período piden además `inventario.view_movimiento`.
    - Los 2 grupos tienen los 3 permisos (punto 18), y el enlace "Movimientos del período" solo se dibuja con `perms.inventario.view_movimiento`.
    - El conteo se busca en una `cached_property`, que se evalúa después de `PermissionRequiredMixin.dispatch`: sin permiso, `403` aunque el conteo no exista.
12. **La redacción de "Errores del servicio junto a su campo"** (pendiente "Al tocar el archivo", revisión acotada de `e9fe4eb`, *nit* 1): "NO DEBEN decidir las reglas de negocio", y el filtro de las listas queda como ayuda de interfaz. Es solo texto, y va en este cambio porque ya modifica la spec de `inventario`.

## Risks / Trade-offs

- **Las 3 plantillas de TK-04 cambian su aviso** (`role="status"` a `role="alert"`; `tabindex` y `autofocus` en el error general). Solo cambia el atributo, y los tests de TK-04 buscan el aviso por `data-test`. Si alguno compara `role="status"`, es un cambio a propósito (guía, sección 4) y se anota.
- **El menú desplegable esconde 3 enlaces** detrás de un clic. Los e2e de TK-04 que navegan por los enlaces de Existencias no pasan por el menú, y los tests HTTP del menú buscan el texto y el `href`, que no cambian.
- **La parte 1 no se despliega sola** en el servidor del hogar (HB-10, parte B): sin la parte 2 no hay forma de crear conteos. Se revisa con los conteos 1 y 2 del mock.
- **Un pendiente deja vacía la columna del campo** del detalle, y en el celular eso suma el espacio de `g-2`. Se acepta, porque la parte 2 la llena (revisión de `d63a608`, *nit*).
