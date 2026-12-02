# Ajustes de la revisión adversarial de `f734e86` (TK-05)

**Historia:** HU-02 · **Ticket:** TK-05 · **Épica:** EP-03

## Why

La revisión adversarial de `f734e86` (PR #3) es aprobable: no tiene bloqueantes ni mayores, ni contradice ningún ADR. Dejó 7 menores y 5 *nits*. Uno es una falla real: con más de 1000 parámetros, la API responde `500` en vez de `400`. Los demás son tests que faltan y textos que no coinciden.

## What Changes

- **M1 · Una petición mal hecha da `400`, no `500`.** El manejador traduce `SuspiciousOperation` y `BadRequest` a `400 VALIDACION`. Es el único cambio de comportamiento.
- **M3 · `LOCALE_PATHS` con su propio test.**
- **M5 · El montaje de `./docs/api` con su test**, incluido el solo lectura.
- **M6 · Parámetros repetidos y enteros con otra escritura.** Se deja como está, con la decisión escrita y un test.
- **M7 · El error inesperado, probado de punta a punta:** la respuesta y el registro en el mismo test.
- **N1 · `no-store` también en el `405` y en `HEAD`.**
- **N4 · Textos:** la tabla de códigos del readme, "`no-store` en todas las respuestas" y el criterio de las respuestas contra el contrato.
- **M2 y M4 a `pendientes.md`**, en "API V2 (sin ticket)": ninguna consulta del MVP los alcanza.

**Fuera de alcance:**

- **N2:** no existe. DRF ya redondea `wait` hacia arriba.
- **N3:** el contrato no da un máximo a `pagina`.
- **N5:** la guía de TK-05 ya acepta los estáticos de `rest_framework` (sección 0.5).
- **La guía de HB-02 con `0 silenced`:** era lo correcto en ese ticket; `axes` llegó en HB-08.
- **El `q` largo con un carácter nulo:** sigue en `pendientes.md`, para TK-10.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `api`: una petición mal hecha da `400`; escenarios de parámetros repetidos y de `no-store` en 6 respuestas.
- `infraestructura`: los textos de Django no cambian por una dependencia.

## Impact

- **Código:** `app/apps/api/errores.py`.
- **Tests:** `test_errores.py` y `test_views_existencias.py` de `api`, `config/tests/test_configuracion.py` y `tests/test_compose.py`.
- **Puntos de integración:** el 20 (el manejador gana una traducción; no cambia su firma).
- **ADR:** 0019 (API de solo lectura) y 0021 (autorización y datos de Residentes). Ninguno se contradice.
- **Contrato:** `openapi.yaml` no cambia.
