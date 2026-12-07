# El conteo cerrado impreso, con lo que nadie contó

**Historia:** HU-05 · **Ticket:** TK-11 · **Épica:** EP-04

## Why

El hogar archiva firmado cada conteo cerrado como evidencia de lo que se encontró en el anaquel, junto al reporte mensual. Hoy el detalle del conteo no se imprime, y un conteo cerrado no dice qué quedó sin contar. Con este ticket, HU-05 y la épica EP-04 quedan completas.

## What Changes

- **"Imprimir" en el detalle de un conteo cerrado,** para los 2 grupos, con `impresion.js` (ADR-0029).
- **La hoja impresa:** carta vertical, también desde el celular. En cada hoja, el encabezado (Hogar, número, Entidad, período, cierre y quien inició el conteo) y el aviso de confidencialidad; la nota, una vez; un renglón por Medicamento con registradas, contadas y la diferencia con palabra; y al final las firmas de quien contó y de la dirección.
- **Lo que nadie contó se dice,** en la hoja y en la pantalla: "No se realizó el conteo", con lo registrado al cerrar. Lo calcula `renglones_del_conteo` con los Movimientos de la Entidad hasta `cerrado_en` (consulta 2d); lo que llegó después del cierre no sale.
- **Un conteo en proceso no se imprime:** sin botón, y la hoja impresa desde el navegador solo dice "Este conteo no está cerrado: no se puede imprimir.". El HTML no trae la hoja.
- **Las piezas de TK-09:** `_firmas.html` recibe `primera_firma` ("Elaboró" por omisión, "Contó" en el conteo), y `.fila-entidad` pasa a `static/css/reporte.css`. El reporte no cambia de comportamiento.
- **El escenario 14** de la prueba de integración.
- No hay modelos, migraciones, servicios ni URL nuevas.

**Fuera de alcance:** generar PDF en el servidor; guardar lo no contado en la base (se calcula); saber quién capturó cada renglón ("Contó:" es quien inició el conteo; pendiente "Sin ticket"); cancelar un conteo (TK-12); la API de conteos (V2).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: la hoja impresa del conteo cerrado, el aviso del conteo en proceso, lo no contado en los renglones y en la pantalla del detalle, y el escenario 14 de integración. Desde la revisión de `54fc045` (menor 2), también "El conteo en el celular": el conteo 1 cerrado y su botón "Imprimir", a 44 px.

## Impact

- **Código que cambia:** `apps/conteos/selectors.py` (`Renglon.no_contado`, `_registrado_al_cerrar`, `renglones_del_conteo`), `apps/conteos/views.py` (`ConteoMixin.fila`, `contexto_del_detalle`, `CierreConteoView`), `conteos/detalle.html`, `_renglon.html`, `_resultado.html`, `templates/impresion/_firmas.html`, `static/css/impresion.css` y `reportes/mensual.html`.
- **Código nuevo:** `conteos/_hoja.html` y `static/css/reporte.css`.
- **Tests:** `conteos/tests/test_selectors.py` (3 cambian, 6 nuevos), `conteos/tests/test_views_impresion.py` y `e2e/test_conteo_impreso.py` (nuevos), y el escenario 14 en `inventario/tests/test_integracion.py`. Desde la revisión de `54fc045`, también `e2e/test_conteos.py` (`test_conteo_en_el_celular`, con el conteo 1 cerrado e "Imprimir").
- **No se tocan:** `services.py`, `exceptions.py`, `forms.py`, `urls.py` y migraciones de `conteos`; `apps/api`, `openapi.yaml`, `conftest.py`, `pruebas.py` e `impresion.js`.
- **Puntos de integración:** cambia el 12 (los renglones de un conteo cerrado) y el 14 (`primera_firma` y la hoja de estilos del reporte); consume el 4, 7, 8, 11, 16 y 19.
- **ADR:** ADR-0015 (el conteo no ajusta), ADR-0012 (Movimientos inmutables), ADR-0028 (cuadrícula del conteo), ADR-0029 (botón "Imprimir"), ADR-0002 (sin JavaScript en línea), ADR-0010 (cantidades), ADR-0018 (índices), ADR-0011 (solo lee) y ADR-0023 (pruebas con PostgreSQL real). No hace falta un ADR nuevo.
- **Pendientes que atiende:** los 10 de la sección TK-11 de `docs/tickets/pendientes.md` y el de `normalizar` en "Al tocar el archivo".
