# Reporte mensual por API: `GET /api/v1/reportes/mensual`

**Historia:** HU-04 · **Ticket:** TK-08 · **Épica:** EP-04

## Why

Cada mes, la dirección necesita saber cuánto había, qué entró, qué salió y por qué. Este ticket calcula esas cifras y las da por API. La pantalla y la impresión (TK-09) usarán el mismo cálculo.

## What Changes

- **La app `reportes`** (nueva, sin modelos): el selector `reporte_mensual` y las excepciones `MesNoComienza` y `EntidadNoExiste`.
- **El saldo se calcula hacia atrás,** desde la Existencia de hoy. Todas las cifras salen de una sola consulta SQL.
- **Las correcciones a la vista:** cada renglón lleva `incluye_correcciones` y `correcciones_posteriores`, y el reporte lleva las mismas 2 leyendas para el encabezado de TK-09.
- **La API:** `ConsultaReporteMensual`, los serializers de la respuesta y `ReporteMensualApi` en `/api/v1/reportes/mensual` (`api:reporte-mensual`), sobre la base de TK-05 y sin paginar.
- **Un cambio de nombre:** `_inicio_del_dia` pasa a `inicio_del_dia` (`inventario/selectors.py`), porque ya la usan 2 apps.
- **El contrato:** `openapi.yaml` suma el esquema `TotalDelMes`, sin máximo, para las sumas de `LineaReporte`.
- No hay modelos, migraciones, plantillas ni dependencias nuevas.

**Fuera de alcance** (ficha de TK-08):
- La pantalla, el celular y la impresión (TK-09).
- Medir la velocidad del historial y de los conteos: no tienen requisito de tiempo.
- Cambiar `openapi.yaml`, salvo `TotalDelMes`, o crear índices.

## Capabilities

### New Capabilities

- `reportes`: las cifras del mes por Entidad y Medicamento, su orden, el mes en curso y el futuro, las correcciones y la velocidad.

### Modified Capabilities

- `api`: suma la consulta del reporte mensual, sus parámetros y sus errores.

## Impact

- **Código:** se crea `apps/reportes/`. Se modifican `apps/api/` (`serializers.py`, `views.py` y `urls.py`), `apps/inventario/selectors.py` (solo el nombre) y `config/settings/base.py` (`apps.reportes`).
- **Tests:** se crean `apps/reportes/tests/test_selectors.py` y `apps/api/tests/test_views_reporte_mensual.py`. Se amplían `apps/inventario/tests/test_integracion.py` (escenario 12) y la lista de `test_una_sola_busqueda_por_texto` (`apps/catalogo/tests/test_selectors.py`).
- **No se tocan:** `app/pruebas.py`, `app/conftest.py`, `apps/api/errores.py`, `apps/conteos/` ni las pantallas.
- **Puntos de integración:** provee el 13 y consume el 4, el 7, el 8, el 11 y el 20.
- **ADR:** ADR-0010 (cantidades), ADR-0011 (el reporte solo lee), ADR-0012 (Movimientos inmutables), ADR-0008 (Entidad), ADR-0013 (la Existencia se deriva de los Movimientos), ADR-0018 (índices), ADR-0019 (API de solo lectura), ADR-0021 y ADR-0022 (autorización y sesión) y ADR-0023 (PostgreSQL real).
- **Pendientes que atiende** (guía, sección 0.3): el plan y el tiempo con un año de datos, las correcciones con los servicios reales y la lista de `test_una_sola_busqueda_por_texto`.
