# API de medicamentos: `GET /api/v1/medicamentos`

**Historia:** HU-02 · **Ticket:** TK-10 · **Épica:** EP-03

## Why

Falta la segunda de las 3 consultas de la API: buscar en el catálogo. La búsqueda por texto ya existe (TK-03), pero vive en `inventario` aunque busca Medicamentos. Este ticket la mueve a `catalogo`, para que las 3 consultas que la usan compartan el mismo código, y completa HU-02.

## What Changes

- **Una sola búsqueda por texto** (`apps/catalogo/selectors.py`, nuevo): `medicamentos_por_texto`. `normalizar` pasa a `apps/expresiones.py`, e `inventario/selectors.py` la sigue exportando. Existencias da los mismos resultados con el mismo SQL.
- **El selector `buscar_medicamentos`:** filtra por `q`, `principio_activo`, `tipo`, `presentacion` y `activo`, y ordena por nombre (sin acentos) o por fecha de alta, en los 2 sentidos.
- **La API:** `ConsultaMedicamentos`, `MedicamentoSerializer` y `MedicamentosApi` en `/api/v1/medicamentos` (`api:medicamentos`), sobre la base de TK-05.
- **Un error por parámetro:** si un parámetro falla por 2 motivos, sale solo el primer error. Un error de campo sin lista responde `400` y no `500`.
- **Salvaguardas de velocidad:** tests que corren en cada PR y fallan si la búsqueda deja de usar sus índices o si otra app la copia, y un plan de ejecución con 5000 Medicamentos (`lento`).
- **Spec de `catalogo`:** un requisito de 665 caracteres se acorta, sin cambiar el comportamiento, para que `openspec validate --specs --strict` pase.
- No hay modelos, migraciones, plantillas ni dependencias nuevas.

**Fuera de alcance** (ficha de TK-10):
- Swagger UI y el esquema de drf-spectacular (TK-13).
- `GET /api/v1/reportes/mensual` (TK-08) y las operaciones V2 del catálogo.
- Cambiar `openapi.yaml`, la pantalla de Existencias o la búsqueda del panel `/admin/`.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `api`: suma la consulta de Medicamentos, y precisa "Parámetros validados en un solo 400" (un error por parámetro, llegue en lista o no).
- `catalogo`: suma "Una sola búsqueda por texto del catálogo", y acorta "Principios activos en la pantalla del medicamento".

## Impact

- **Código:** se crea `apps/catalogo/selectors.py`. Se modifican `apps/expresiones.py`, `apps/inventario/selectors.py` y, en `apps/api/`, `serializers.py`, `errores.py`, `views.py` y `urls.py`.
- **Tests:** se crean `apps/catalogo/tests/test_selectors.py` y `apps/api/tests/test_views_medicamentos.py`. Se amplían `apps/api/tests/test_errores.py`, `apps/api/tests/test_contrato.py` y `apps/inventario/tests/test_integracion.py`.
- **No se tocan:** `docs/api/openapi.yaml`, `app/pruebas.py`, `app/conftest.py`, `apps/conteos/`, la pantalla de Existencias ni los demás tests que ya existen.
- **Puntos de integración:** provee el 21 y consume el 4, el 6, el 7 y el 20 (y el 2 y el 8 en el escenario 11). Cambia el 20 (un solo error por parámetro) y, por dentro y sin cambiar resultados, el 9.
- **ADR:** ADR-0017 (búsqueda sin acentos), ADR-0018 (índices), ADR-0019 (API de solo lectura), ADR-0011 (la API no escribe), ADR-0021 y ADR-0022 (autorización en el servidor y sesión de Django) y ADR-0023 (pruebas contra PostgreSQL real).
- **Pendientes que atiende** (`docs/tickets/pendientes.md`, TK-10): los 3. El `404` HTML de una ruta desconocida se queda igual ("API V2").
