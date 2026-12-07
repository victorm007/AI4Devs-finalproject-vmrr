# Pantalla del reporte mensual, con su hoja para imprimir y firmar

**Historia:** HU-04 · **Ticket:** TK-09 · **Épica:** EP-04

## Why

TK-08 ya calcula el reporte del mes. Falta que la dirección lo vea, lo imprima y lo firme. Con este ticket, HU-04 queda completa.

## What Changes

- **La pantalla** `/reportes/mensual/`: mes, año y Entidad como filtros, con tabla en el escritorio y tarjetas en el celular. Sin mes ni año, abre el mes anterior.
- **Un filtro inválido no se ignora:** sale un aviso y ningún reporte. Lo que se firma debe ser lo que se pidió.
- **Las leyendas de correcciones,** en el renglón y en el encabezado.
- **La hoja impresa,** en carta vertical. Cada hoja lleva el encabezado y el aviso de confidencialidad. Las firmas van una sola vez, al final.
- **El botón "Imprimir",** en un archivo propio y sin JavaScript en línea (ADR-0029).
- **El menú:** la entrada "Reporte". El nombre del usuario deja de tener un ancho fijo y usa el espacio libre.
- **Una dependencia solo para pruebas:** `pypdf` 7.2.0, que lee el texto de cada hoja del PDF.
- No hay modelos ni migraciones.

**Fuera de alcance** (ficha de TK-09):
- Imprimir el conteo y el aviso de un conteo sin cerrar (TK-11).
- Generar PDF o Excel en el servidor.
- Cambiar el selector, la API u `openapi.yaml`.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `reportes`: suma la pantalla, sus permisos, las leyendas y la hoja impresa.
- `inventario`: el menú suma "Reporte", y el nombre del usuario usa el espacio libre.

## Impact

- **Código nuevo:** en `apps/reportes/`, `forms.py`, `views.py`, `urls.py`, `templatetags/` y `templates/`; `apps/entidades/selectors.py` (`hogar()`); `templates/impresion/`; `static/css/impresion.css` y `static/js/impresion.js`.
- **Código que cambia:** `static/css/app.css`, `templates/base.html`, `config/urls.py` y `requirements-dev.txt`.
- **Tests:** 5 archivos nuevos, más `test_views_sin_cache.py` (1 pantalla más) y `test_integracion.py` (escenario 13).
- **No se tocan:** `selectors.py` y `exceptions.py` de `reportes`, `apps/api`, `openapi.yaml`, los `services.py`, `conftest.py` y `pruebas.py`.
- **Puntos de integración:** provee el 14 (impresión, para TK-11). Consume el 4, 7, 8, 11, 13, 16 y 19.
- **ADR:** ADR-0002 (pantallas), ADR-0029 (botón "Imprimir"), ADR-0010 (cantidades), ADR-0011 (solo lee), ADR-0021 (permisos) y ADR-0023 (PostgreSQL real).
- **Pendientes que atiende:** los 3 de la sección TK-09 de `docs/tickets/pendientes.md`.
