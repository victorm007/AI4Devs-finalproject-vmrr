# API de existencias: `GET /api/v1/existencias`

**Historia:** HU-02 · **Ticket:** TK-05 · **Épica:** EP-03

## Why

La pantalla de Existencias (TK-03) responde "¿cuánto le queda a este residente?" a las personas. Falta que responda lo mismo a otro programa, con el contrato de `docs/api/openapi.yaml` (ADR-0019). Es la primera de las 3 consultas del MVP, así que también deja lista la base común (sesión, errores, paginación y tests de contrato) que usarán TK-10 y TK-08.

## What Changes

- **App `api`** (`app/apps/api/`) y bloque `REST_FRAMEWORK` en `config/settings/base.py`: la misma sesión de Django que las pantallas (`401` y no `403` sin sesión), permiso `IsAuthenticated`, solo JSON (sin API navegable, sin `?format=` y sin `406`) y las cantidades como números JSON.
- **Errores en Problem Details** (`manejador_de_errores`): `400 VALIDACION` con `errores[]`, `401`, `403`, `404`, `405`, `429` y `500 ERROR_INTERNO` sin detalles internos, con una referencia que también está en el registro.
- **Consulta y paginación:** `ConsultaExistencias` valida todos los parámetros en un solo `400`; el mínimo de `q` se mide después de quitar mayúsculas y acentos. `PaginacionHogar` responde `{total, pagina, por_pagina, resultados}`.
- **Vista** `ExistenciasApi` en `/api/v1/existencias` (`api:existencias`): solo `GET` y `HEAD`, `405` antes de autenticar, `no-store` en todas las respuestas, y el selector `buscar_existencias` de TK-03 sin cambios de código.
- **Tests de contrato:** `app/pruebas.py` suma `validar_contrato`, `validar_problema` y `validar_esquema`. `web` monta `./docs/api` en `/docs/api`, de solo lectura.
- **Dependencias nuevas:** `djangorestframework` (producción); `jsonschema` y `PyYAML` (desarrollo).
- **Documentación:** "Ampliación de TK-05" en `docs/tickets/integracion.md` (escenario 10) y los *docstrings* de `buscar_existencias` y `FiltroExistenciasForm`.
- No hay modelos, migraciones, plantillas ni estáticos propios.

**Fuera de alcance** (ficha de TK-05):
- `GET /api/v1/medicamentos` (TK-10) y `GET /api/v1/reportes/mensual` (TK-08).
- Swagger UI y el esquema de drf-spectacular (pendiente de TK-10).
- Las operaciones V2: autenticación por API, escrituras, `Idempotency-Key` y la traducción de las excepciones de dominio a `409` y `422`.
- Cambiar `openapi.yaml` o la pantalla de Existencias.

## Capabilities

### New Capabilities

- `api`: la consulta de Existencias por API (filtros, validación, paginación, errores en Problem Details, sesión, solo lectura y contrato).

### Modified Capabilities

- `infraestructura`: el requisito "Servicio web disponible" suma el montaje de solo lectura de `./docs/api`, y corrige la salida de `check`, que desde HB-08 es `(1 silenced)`.

## Impact

- **Código:** se crea `app/apps/api/` (8 archivos y sus tests). Se modifican `docker-compose.yml`, `app/requirements.txt`, `app/requirements-dev.txt`, `app/config/settings/base.py`, `app/config/urls.py`, `app/pruebas.py` y, solo en *docstrings*, `apps/inventario/selectors.py` y `forms.py`. Se amplían `apps/inventario/tests/test_selectors.py` y `test_integracion.py`.
- **No se tocan:** `docs/api/openapi.yaml`, `app/conftest.py`, `apps/inventario/views.py`, los servicios ni las migraciones.
- **Puntos de integración:** provee el 20 (base de la API y *helper* de contrato, para TK-10 y TK-08) y consume el 4, el 7, el 8, el 9 y el 11.
- **ADR:** ADR-0019 (API de solo lectura), ADR-0021 y ADR-0022 (autorización en el servidor y sesión de Django), ADR-0017 (búsqueda sin acentos), ADR-0010 (cantidades en dosis), ADR-0011 (la API no escribe), ADR-0003 y ADR-0025 (contenedores) y ADR-0023 (pruebas contra PostgreSQL real).
- **Pendientes que atiende** (`docs/tickets/pendientes.md`, TK-05): la validación de `q`. Los 3 de la V2 siguen esperando y pasan a "API V2 (sin ticket)".
