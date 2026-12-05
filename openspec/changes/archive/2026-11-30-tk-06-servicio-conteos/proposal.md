# Servicio de conteos físicos: iniciar, capturar con foto del saldo y cerrar

**Historia:** HU-03 · **Ticket:** TK-06 · **Épica:** EP-04

## Why

El esquema del conteo existe desde TK-01, con sus *triggers* de conteo cerrado, pero nadie lo escribe todavía: solo el mock ha creado conteos (readme.md, sección 6, Ticket 6). Falta la capa que lo hará, para que TK-07 solo dibuje pantallas. Cada regla de HU-03 debe tener su mensaje claro, y ninguna carrera entre 2 usuarios puede acabar en un `500` ni en un conteo cerrado con un renglón de más.

## What Changes

- **Excepciones** (`apps/conteos/exceptions.py`), bajo `ErrorConteo`, con su `code` de la sección 4.4 y el mensaje de HU-03: `ConteoEnProceso` (`CONTEO_EN_PROCESO`, lleva `conteo_id`), `ConteoCerrado` (`CONTEO_CERRADO`), `ConteoSinRenglones` (`CONTEO_SIN_RENGLONES`), `DatoInvalido` (`VALIDACION`, con `campo`) y su subclase `CantidadInvalida` (`campo="cantidad_fisica"`).
- **Servicio** (`apps/conteos/services.py`), el único que escribe en `conteo_fisico` y `detalle_conteo`:
  - `iniciar_conteo`: valida el período y que no haya otro conteo `EN_PROCESO` de la Entidad; un residente egresado se puede contar; no crea renglones. El `IntegrityError` de `uq_conteo_en_proceso` se traduce a `ConteoEnProceso`.
  - `capturar_renglon`: toma la foto de `existencia.saldo` (0 sin fila) y crea o sobrescribe el renglón; la base calcula la diferencia.
  - `cerrar_conteo`: exige al menos un renglón y deja el conteo `CERRADO` con la hora de la base.
  - Un solo bloqueo, la fila del conteo (`FOR NO KEY UPDATE`), antes de leer su estado. No ajusta Existencias (ADR-0015) y registra sus eventos solo con identificadores.
- **Selectores** (`apps/conteos/selectors.py`): `renglones_del_conteo` (capturados y, si sigue en proceso, pendientes sin lo registrado: conteo a ciegas) y `listar_conteos` (por Entidad y estado, del período más reciente al más antiguo, con `renglones` y `con_diferencia`).
- **Migraciones:** `conteos/0006_permisos_grupos` (`view_` para los 2 grupos; `add_` y `change_` para *Lectura y escritura*; ningún `delete_`: 10 y 25 permisos) y `conteos/0007_conteo_en_proceso` (índice único parcial `uq_conteo_en_proceso`).
- **Tests:** `test_services.py`, `test_selectors.py` y `test_concurrencia.py` nuevos en `conteos`; se amplían `conteos/tests/test_esquema.py`, `accounts/tests/test_grupos.py`, `accounts/tests/test_admin_usuarios.py` y `inventario/tests/test_integracion.py` (escenario 8).
- **Pendientes de TK-06** (`docs/tickets/pendientes.md`): los 6 y los 6 ajustes de la guía, incluido el `EXPLAIN` de la consulta 2b.

**Fuera de alcance:** las pantallas del conteo, el resaltado, los movimientos del período y "Registrar baja/entrada" (TK-07); el conteo impreso (TK-11); la API de conteos (V2) y los `detail` de ejemplo de `openapi.yaml` (pendiente de TK-05); quitar un renglón (V2: en el MVP se recaptura); un selector para la consulta 2b (ninguna pantalla del MVP la usa); el formato estricto de la cantidad contada (lo pone el campo de TK-07).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `conteos`: se agregan los requisitos del servicio (iniciar, capturar, cerrar, un conteo en proceso por Entidad, carreras, sin ajuste de Existencias, eventos) y de los selectores; cambia la lista exacta de índices de `conteo_fisico` (suma `uq_conteo_en_proceso`) y la reversibilidad de las migraciones (hasta `0005`).
- `accounts`: los grupos suman los permisos de `conteos` (10 y 25), y el grupo que no se cambia a mano conserva sus 10 permisos.

## Impact

- **Código:** `app/apps/conteos/` (`models.py`, `exceptions.py`, `services.py`, `selectors.py`, migraciones `0006` y `0007`, tests), tests de `accounts` y la prueba de integración de `inventario`. No cambian `conftest.py`, `pruebas.py`, `inventario/services.py` ni las migraciones `0001` a `0005`. Sin dependencias nuevas.
- **Puntos de integración** (readme.md, sección 6): provee el 12 (servicio y selectores del conteo) y el 18 (permisos sobre `conteos`); amplía el 3 (`uq_conteo_en_proceso` → `ConteoEnProceso`); consume el 1, 2, 3, 4, 7, 8 y 11.
- **ADR:** 0005 (la base es la última barrera), 0006 (2 usuarios de BD; nada de `FOR UPDATE` sobre `movimiento`), 0011 (una sola vía de escritura), 0014 (bloqueo en orden fijo), 0015 (el conteo no ajusta) y 0018 (índices guiados por consultas).
