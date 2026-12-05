# Ajustes de la revisión adversarial de `2a78ed1` (TK-10)

**Historia:** HU-02 · **Ticket:** TK-10 · **Épica:** EP-03

## Why

La revisión adversarial de `2a78ed1` (PR #3) es aprobable con ajustes: no tiene bloqueantes ni mayores, ni contradice ningún ADR. Dejó 5 menores y 6 detalles. Uno pierde un error: si llegan 2 errores que no son de ningún parámetro, sale solo el primero.

## What Changes

- **M2 · Los errores sin campo salen todos.** El recorte a un error por parámetro se aplica solo a los parámetros. Es el único cambio de comportamiento.
- **M3 · Las salvaguardas de la búsqueda única ven más casos:** otras formas de buscar texto, una tercera comparación en el catálogo, la forma del SQL con los dados de baja, y que las 2 consultas usen el resultado de la búsqueda.
- **M4 · Casos límite de los parámetros, con test:** un solo espacio, repetidos, `activo=yes`, `por_pagina` 100 y 101, y todos los filtros a la vez.
- **M1 y M5 · Documentos:** la casilla marcada antes de tiempo, el conteo del avance y el orden de `errores[]` en el punto de integración 20.
- **Detalles D1, D3 y D6:** 2 notas en `pendientes.md`, `normalizar()` en `CLAUDE.md` y la cobertura de `apps/api` sola.
- **El comentario impreciso de `test_errores.py`:** se corrige.

**Fuera de alcance:**

- **Los errores anidados (parte de M2):** siguen en `pendientes.md`, "API V2 (sin ticket)". Ninguna consulta del MVP los produce.
- **D2:** la API rechaza un `orden` inválido antes de llegar al selector. Un error de programación puede fallar con `KeyError`.
- **D4:** la guía acepta usar `_nodo`, para no cambiar `pruebas.py`.
- **D5:** las letras como `ß` u `ø` pasan a `pendientes.md`; el caso es anterior a TK-10.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `api`: "Parámetros validados en un solo 400" suma los errores sin campo y los casos límite.
- `catalogo`: "Una sola búsqueda por texto del catálogo" suma los 3 *Scenarios* de las salvaguardas.

## Impact

- **Código:** solo `apps/api/errores.py` (`_errores_de_campo`).
- **Tests:** se amplían `apps/api/tests/test_errores.py`, `apps/api/tests/test_views_medicamentos.py` y `apps/catalogo/tests/test_selectors.py`.
- **No se tocan:** `openapi.yaml`, `pruebas.py`, `conftest.py`, `inventario`, `conteos` ni las migraciones.
- **Puntos de integración:** el 20 (los errores sin campo salen todos; el orden de `errores[]` no es parte del contrato) y el 21, sin cambio de código.
- **ADR:** ADR-0017 (búsqueda sin acentos), ADR-0018 (índices) y ADR-0019 (API de solo lectura).
