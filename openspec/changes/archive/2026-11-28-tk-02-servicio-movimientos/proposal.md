# Servicio de movimientos de inventario: entradas, transferencias, bajas y correcciones

**Historia:** HU-01 · **Ticket:** TK-02 · **Épica:** EP-02

## Why

HU-01 exige 3 cosas (readme.md, sección 6, TK-02):
- cada Movimiento actualiza el saldo de forma atómica;
- ningún saldo queda negativo, ni con usuarios concurrentes;
- los errores se corrigen con el Movimiento inverso.

TK-01 dejó las tablas y las reglas de la base como última barrera. Falta la capa `services.py`, que es **el único punto del sistema que escribe en `movimiento` y `existencia`**. La reutilizarán las pantallas de HU-01 (TK-04), el conteo de HU-03 (TK-06) y la API V2.

## What Changes

- **Excepciones de dominio** (`apps/inventario/exceptions.py`):
  - `ErrorInventario` es la base, con `code` y mensaje en español.
  - `DatoInvalido` (`VALIDACION`, con `campo`) y su subclase `CantidadInvalida`.
  - `ExistenciaInsuficiente` (`EXISTENCIA_INSUFICIENTE`), que lleva el disponible.
  - `MismaEntidad`, `EntidadInactiva`, `MedicamentoInactivo` y `MotivoReservado`.
  - `MovimientoYaCorregido` y `MovimientoEsCorreccion`.
  - Cada `code` es el de la sección 4.4.
- **Servicios** (`apps/inventario/services.py`):
  - Son 4: `registrar_entrada`, `transferir`, `dar_de_baja` y `corregir`.
  - Reciben los argumentos solo por nombre y corren en `transaction.atomic()`.
  - Validan antes de tocar la base.
  - Devuelven el Movimiento creado.
- **Bloqueo de saldos sin carreras ni *deadlocks*.** `_bloquear_saldos` hace 2 cosas:
  - crea las filas de `existencia` que falten, con `INSERT ... ON CONFLICT DO NOTHING`;
  - las bloquea con `SELECT ... FOR UPDATE` en orden de `entidad_id`.

  Nunca bloquea `movimiento`.
- **Corrección:**
  - Genera el Movimiento inverso exacto: el mismo Medicamento, la misma cantidad y las entidades intercambiadas.
  - Queda exenta de la regla de destino y Medicamento activos.
  - Si 2 usuarios corrigen a la vez, el `IntegrityError` de `uq_movimiento_corrige` se traduce a `MovimientoYaCorregido`.
- **Registro de eventos:** `logger.info("movimiento_registrado")` solo con `movimiento_id`, `tipo` y `usuario_id`, sin nombres de Residentes (LFPDPPP).
- **Tests:**
  - `test_services.py`: un test por criterio, como `app_user`, con el mock.
  - `test_concurrencia.py`: con hilos y `transaction=True`.
  - Al terminar cada test, la conciliación debe estar vacía.

**Fuera de alcance** (ficha de TK-02):
- los formularios, las vistas y las plantillas de HU-01 (TK-04);
- la API V2;
- la idempotencia por `Idempotency-Key`. En el MVP, el doble envío se resuelve en la pantalla (sección 4.1).

El servicio no decide permisos: eso lo hacen las vistas, con `inventario.add_movimiento`.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: se agregan las reglas de negocio de los Movimientos:
  - la entrada, la transferencia, la baja y la corrección, con sus excepciones de dominio;
  - el bloqueo de saldos contra carreras y *deadlocks*;
  - la atomicidad;
  - el registro de eventos sin datos personales.

## Impact

- **Archivos nuevos:**
  - `app/apps/inventario/exceptions.py` y `app/apps/inventario/services.py`;
  - `app/apps/inventario/tests/test_services.py` y `app/apps/inventario/tests/test_concurrencia.py`.
- **Archivos modificados:**
  - `readme.md`: la ficha de TK-02 y el estado del repositorio, con los anexos sincronizados;
  - `CLAUDE.md`: el estado del repositorio;
  - `docs/tickets/pendientes.md`;
  - la guía de TK-02, con las diferencias respecto a lo implementado.

  `pytest-cov` ya está en `app/requirements-dev.txt` (7.1.0).
- **Puntos de integración** (readme.md, sección 6):
  - **Provee** el 2 (escritura de saldos) y el 10 (excepciones con `code` y `campo`).
  - **Consume** el 1 (modelos), el 3 (restricciones ↔ excepciones), el 4 (privilegios de `app_user`), el 7 (*fixtures*), el 8 (vista de conciliación) y el 11 (`Entidad.activa`).
  - No cambia ningún contrato.
- **ADR aplicables:**
  - [ADR-0005](../../../docs/adr/0005-postgresql-ultima-barrera-de-integridad.md): PostgreSQL es la última barrera, y el servicio valida antes;
  - [ADR-0006](../../../docs/adr/0006-dos-usuarios-de-base-de-datos.md): los tests corren como `app_user`, sin `FOR UPDATE` sobre `movimiento`;
  - [ADR-0010](../../../docs/adr/0010-cantidades-en-dosis-y-tipos-de-fecha.md): las cantidades son `Decimal`, en dosis y con 2 decimales;
  - [ADR-0011](../../../docs/adr/0011-capa-de-servicios-unica-via-de-escritura.md): `services.py` es la única vía de escritura;
  - [ADR-0012](../../../docs/adr/0012-movimientos-inmutables-y-correccion.md): los Movimientos son inmutables y se corrigen una sola vez;
  - [ADR-0013](../../../docs/adr/0013-existencia-materializada-y-conciliable.md): la Existencia está materializada y es conciliable;
  - [ADR-0014](../../../docs/adr/0014-concurrencia-bloqueo-de-existencias.md): las Existencias se bloquean en orden fijo;
  - [ADR-0023](../../../docs/adr/0023-pruebas-contra-postgresql-real.md): las pruebas corren contra PostgreSQL real.
