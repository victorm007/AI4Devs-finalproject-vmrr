# Segunda ronda de ajustes de la revisión adversarial de TK-02

**Historia:** HU-01 · **Ticket:** TK-02 · **Épica:** EP-02

## Why

La revisión adversarial de `fc747a9` (PR #3) no encontró bloqueantes ni mayores, pero dejó 6 menores. La mayoría son pruebas que no protegen las garantías de TK-02:
- la falta de bloqueo se detecta solo por azar;
- ningún test comprueba el orden de `entidad_id` que pide ADR-0014;
- el log de producción no muestra los identificadores;
- faltan pruebas de `transferir` y `corregir`;
- el test de la hora no fija `STATEMENT_TIMESTAMP()`;
- la documentación quedó a medias.

Además, `propagate: False` en el logger `apps` deja ciego a `caplog`.

Según la decisión del usuario, esta es la última ronda: si la revisión acotada de este cambio no encuentra bloqueantes ni mayores, TK-02 se cierra, y lo que encuentre va a `docs/tickets/pendientes.md`.

## What Changes

**Tests:**
- **Menor 1:** cada una de las 4 operaciones espera el bloqueo en el `SELECT ... FOR UPDATE` mientras otra conexión tiene la fila. Se comprueba con `pg_stat_activity` y es determinista.
- **Menor 2:** el SQL capturado lleva `FOR UPDATE` y `ORDER BY entidad_id`, y el `INSERT` crea las filas en ese orden.
- **Menor 4:**
  - la relectura en `transferir`;
  - el recorte de la nota en `transferir` y en `corregir`;
  - la nota por defecto de una corrección con la nota en blanco.
- **Menor 5:** la hora del Movimiento y la del saldo son estrictamente posteriores al inicio de la transacción.
- **Nit:** los *docstrings* de los tests ya no citan la ruta del cambio sin archivar ni dicen "Rojo esperado".

**`services.py` (menor 1):** el motivo `CORRECCION` se vuelve a leer antes del bloqueo, su sitio natural. Ya no hace falta mantenerlo después solo para que una prueba que depende del azar vea la carrera.

**Configuración (menor 3 y riesgo de `propagate`):** `config/settings/base.py` cambia así:
- el manejador pasa a la raíz;
- `apps` propaga;
- un formateador (`config/registro.py`) muestra los `extra` del registro, sin nombres de Residentes.

**Spec (*nit* 1):** los Scenarios de los mensajes de HU-01 dicen que el mensaje completo termina en punto.

**Documentación (menor 6):**
- **Ficha de TK-02 del readme:**
  - el límite de 150 caracteres y el saldo máximo;
  - la relectura;
  - la carrera de la corrección, que ahora frena la segunda comprobación y no la restricción;
  - `on_commit`.
- **Tabla "Archivos que tocan varios tickets":** `config/settings/base.py` para TK-02.
- **Anexo de `06-tickets-trabajo.md`.**
- **`docs/tickets/pendientes.md`:**
  - sale el pendiente de HB-10 sobre el formateador, porque se resuelve aquí;
  - se corrigen las líneas de `openapi.yaml` del pendiente de TK-05;
  - se agregan para TK-04 los residuos de `_validar_cantidad` y `\x00`.
- **Guía de TK-02.**

**Fuera de alcance:** el `tasks.md` archivado de `tk-02-ajustes-revision` mencionaba `exceptions.py`. Es historia, y su propuesta ya lo aclara.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`:
  - transferencias y bajas: el punto final de los mensajes;
  - saldos sin carreras: el bloqueo al leer y el orden de `entidad_id`;
  - registro de eventos: los identificadores visibles y la propagación;
  - validación contra el estado actual de la base, también en `transferir`;
  - notas: también en `transferir` y `corregir`;
  - fecha y hora: `STATEMENT_TIMESTAMP()`.

## Impact

**Archivos:**
- `app/apps/inventario/services.py`;
- `app/apps/inventario/tests/test_services.py` y `test_concurrencia.py`;
- `app/config/settings/base.py` y `app/config/registro.py` (nuevo);
- `app/config/tests/test_registro.py`;
- `readme.md` y `06-tickets-trabajo.md`;
- la guía de TK-02 y `docs/tickets/pendientes.md`.

**Puntos de integración:**
- provee el 2 y el 10;
- consume el 3, el 8 y el 11;
- no cambia ningún contrato.

**ADR:** 0005, 0006, 0011, 0012, 0013, 0014 y 0023.
