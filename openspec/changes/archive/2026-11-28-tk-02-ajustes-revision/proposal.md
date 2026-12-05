# Ajustes de la revisión adversarial de TK-02

**Historia:** HU-01 · **Ticket:** TK-02 · **Épica:** EP-02

## Why

La revisión adversarial de `aa2dcee` (PR #3) no encontró bloqueantes, pero sí 2 hallazgos mayores:

- **M1:** un `entregado_por` de más de 150 caracteres, o una entrada que deja el saldo por encima de `numeric(10,2)`, llega a la base y produce un error 500.
- **M2:** en 2 correcciones simultáneas, si el saldo no alcanza para las 2, el segundo usuario recibe `ExistenciaInsuficiente` en lugar de `MovimientoYaCorregido`.

Los menores m1 a m6 son de 3 tipos:
- pruebas de concurrencia que no distinguen una implementación incorrecta;
- un evento de registro que no se emite en producción y se emite antes del commit;
- validaciones contra instancias en memoria, mensajes de cantidad y documentación.

La ficha de TK-02 (readme, sección 6) y el criterio de revisión de backend piden que el usuario nunca vea un 500 por una regla de negocio.

## What Changes

**`services.py`:**
- **M1:**
  - `registrar_entrada` rechaza un `entregado_por` de más de 150 caracteres.
  - `_aplicar` rechaza un saldo que pasaría de 99999999.99.
- **M2:** `corregir` vuelve a comprobar si ya hay corrección después de bloquear los saldos, con un *helper* privado `_tiene_correccion`.
- **m3:** el destino, el Medicamento y el motivo se vuelven a leer dentro de la transacción antes de validarlos.
- **m2:** el evento `movimiento_registrado` se emite con `transaction.on_commit`.
- **m5:** las cantidades `float` y `bool` se rechazan, y cada causa de `CantidadInvalida` tiene su mensaje.
- **Nit 6:** las notas se recortan, y una nota en blanco se guarda como `NULL`.

**Configuración (m2):** `config/settings/base.py` define `LOGGING`, con los `INFO` de `apps` a la salida estándar.

**Tests:**
- **m1:** pruebas de concurrencia que fallan sin bloqueo en la entrada y en la corrección, y otra con 2 transferencias hacia una fila nueva.
- **m1:** una prueba determinista de la traducción de `uq_movimiento_corrige`.
- **m1:** el test de *deadlocks* arranca los hilos con `Barrier`.
- **m4:** pruebas reales de `fecha_hora`, `actualizado_en` y `nota`.

**Documentación (m6):**
- `CLAUDE.md`: el estado del repositorio.
- El criterio 7 de la ficha de TK-02 en el readme, con su anexo.
- La guía de TK-02 y `docs/tickets/pendientes.md`: se quita el pendiente del largo de `entregado_por` y se agregan los *nits* que no se atienden.

**Fuera de alcance:** se anotan en `docs/tickets/pendientes.md`.
- **TK-05 y V2:** el `detail` y `pickle`.
- **TK-06:** varias llamadas dentro de una sola `atomic`.
- **Al tocar el archivo:** `MOVIMIENTOS_DEL_MOCK` y la carrera de `tg_medicamento_baja`.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`:
  - registro de entradas;
  - cantidades;
  - saldos sin carreras;
  - registro de eventos;
  - validación contra el estado actual de la base;
  - notas;
  - fecha y hora de Movimientos y saldos.

## Impact

**Archivos:**
- `app/apps/inventario/services.py`: los mensajes nuevos viven ahí como constantes, así que `exceptions.py` no cambia;
- `app/apps/inventario/tests/test_services.py` y `test_concurrencia.py`;
- `app/config/settings/base.py` y `app/config/tests/test_registro.py`, que es nuevo;
- `readme.md`, `06-tickets-trabajo.md` y `CLAUDE.md`;
- la guía de TK-02 y `docs/tickets/pendientes.md`.

El cambio archivado `2026-11-28-tk-02-servicio-movimientos` no se reescribe. Su `tasks.md` (6.2) y su `proposal.md` decían que se marcarían casillas del readme: no se marcan, como en TK-01, y la diferencia queda anotada aquí.

**Puntos de integración:**
- Provee el 2: `actualizado_en`, ahora probado.
- Provee el 10: `DatoInvalido("entregado_por")` también por el largo.
- Consume el 3 (`uq_movimiento_corrige`), el 8 y el 11.
- No cambia ningún contrato.

**ADR:** 0005, 0006, 0010, 0011, 0012, 0013, 0014 y 0023.
