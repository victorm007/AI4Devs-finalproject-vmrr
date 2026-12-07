# Design

## Context

Ver `proposal.md` (Why). TK-01 ya dejó:
- los modelos `Existencia`, `Movimiento` y `MotivoBaja`;
- `ck_existencia_saldo`, `ck_movimiento_por_tipo`, `uq_movimiento_corrige`, `tg_movimiento_inmutable`, `tg_movimiento_validar_destino` (exime a los Movimientos con `corrige_a`) y `v_conciliacion_existencia`;
- el `REVOKE UPDATE, DELETE, TRUNCATE` de `movimiento` a `app_user`;
- los *fixtures* `datos_demo`, `demo`, `como_app_user`, `ejecutar_sql` y `saldo`, que este ticket no modifica (punto de integración 7).

`Entidad.activa` es de HB-06 (punto 11).

La guía `docs/tickets/TK-02-servicio-movimientos.md` trae el código de referencia, que nunca se ha ejecutado. Donde contradice al readme, manda el readme.

## Goals / Non-Goals

**Goals:**

- Una sola vía de escritura (ADR-0011).
- Saldos sin carreras ni *deadlocks* (ADR-0014).
- Excepciones con `code` y `campo` para TK-04 y la API V2 (punto 10).
- La corrección es el inverso exacto del original (pendiente de la revisión de TK-01, hallazgo 9).

**Non-Goals:**

- Formularios, vistas, plantillas y permisos (TK-04).
- La API V2 e `Idempotency-Key`.
- Selectores de lectura (TK-03).
- Cambios a los modelos o a las migraciones de TK-01.

## Decisions

1. **Firmas del readme.** Las 4 funciones reciben argumentos solo por nombre y `nota: str = ""` (ficha de TK-02, descripción técnica 2). La guía decía `str | None = None`, pero manda el readme.
   - Una nota vacía se guarda como `NULL`: `movimiento.nota` es `null=True`, y en sus textos NULL significa "no aplica".
   - La nota por defecto de una corrección es "Corrige el movimiento N", como la del mock (Movimiento 23).
2. **Validación previa (ADR-0005).** El servicio valida antes de tocar la base, para que el usuario nunca vea un error de PostgreSQL. Valida:
   - la cantidad;
   - el origen de la entrada y quién entregó;
   - origen ≠ destino;
   - que el Medicamento y el destino estén activos, salvo en las correcciones;
   - que haya motivo, que esté activo y que no sea `CORRECCION`.

   `motivo=None` lanza `DatoInvalido("motivo_baja", …)`: es "falta un dato obligatorio", de la tabla de excepciones de la ficha. Sin esta regla, el servicio fallaría con un `AttributeError`.
3. **Cantidades.** `Decimal(str(valor))`. Se aceptan el texto, `int` y `Decimal`; `float` nunca llega del formulario. Se rechaza lo que no sea finito, lo que sea ≤ 0 o mayor que `99999999.99` (`numeric(10,2)`) y lo que tenga más de 2 decimales (ADR-0010).
4. **Bloqueo (ADR-0014).** `_bloquear_saldos(medicamento, *entidades)` hace 2 pasos:
   - `bulk_create(ignore_conflicts=True)`, que es `INSERT ... ON CONFLICT DO NOTHING`;
   - `select_for_update().order_by("entidad_id")`.

   Después se valida el saldo con la fila bloqueada, se guarda con `save(update_fields=["saldo", "actualizado_en"])` y se inserta el Movimiento, todo en la misma transacción.

   `FOR UPDATE` no se usa nunca sobre `movimiento`: `app_user` no tiene `UPDATE` (ADR-0006). Fuera de una transacción, `select_for_update` lanza `TransactionManagementError`, y un test lo fija.
5. **La corrección no bloquea el original.** Si 2 usuarios corrigen a la vez, `uq_movimiento_corrige` deja pasar solo a uno (ADR-0012). El `INSERT` va en un *savepoint* (`transaction.atomic()` anidado). El `IntegrityError` de esa restricción se reconoce por su nombre en el diagnóstico de psycopg (`diag.constraint_name`) y se traduce a `MovimientoYaCorregido`; cualquier otro `IntegrityError` se relanza. La transacción externa revierte el cambio de saldo.
6. **Inverso exacto.** `corregir` arma la corrección solo a partir del original: su Medicamento, su cantidad y sus entidades intercambiadas según la tabla del requisito. No acepta otros datos que `usuario` y `nota`. Así compensa que `tg_movimiento_validar_destino` exima a cualquier Movimiento con `corrige_a` sin comprobar que sea el inverso.
7. **`fecha_hora` la asigna PostgreSQL** (`db_default=Now()`). Django 5.2 la lee del `RETURNING` del `INSERT`, así que el objeto devuelto ya la trae, sin el `refresh_from_db` de la guía.
8. **Tests como `app_user`:**
   - En `test_services.py`, con `como_app_user` (`SET LOCAL ROLE`).
   - En `test_concurrencia.py` (`transaction=True, serialized_rollback=True`), cada hilo hace `SET ROLE app_user` y cierra su conexión al terminar. Los tests sin hilos de ese archivo usan un *fixture* local que hace `SET ROLE app_user` en la conexión principal y `RESET ROLE` al terminar, antes del vaciado de `serialized_rollback`.
   - La preparación de los datos (egresar a Carmen, dar de baja un Medicamento o un motivo) va con `ejecutar_sql(..., rol="app_owner")`: es preparación, no la aplicación.
9. **Conciliación en los 2 archivos.** Un *fixture* `autouse` comprueba al final de cada test que `v_conciliacion_existencia` está vacía (criterio 12). En `test_concurrencia.py` corre en el hilo principal, después de que terminan los hilos.
10. **Tiempo límite y barreras.** `threading.Barrier` hace que los hilos arranquen a la vez, y `TIEMPO_LIMITE = 20` s evita que un *deadlock* cuelgue la suite. Un hilo que sigue vivo después del `join` hace fallar el test.
11. **Registro de eventos.** `logger = logging.getLogger(__name__)` y `logger.info("movimiento_registrado", extra={"movimiento_id", "tipo", "usuario_id"})`, sin nombres.
12. **Rama.** La guía dice `feature/TK-02-servicio-movimientos`, pero `CLAUDE.md` manda seguir en la rama de trabajo actual (`final-project-vmrr`, PR #3).

## Risks / Trade-offs

- [El código de la guía nunca se ejecutó] → los tests congelados mandan.
- [Los tests de concurrencia pueden ser intermitentes] → se usan barreras, un tiempo límite y 20 ejecuciones seguidas (sección 5, comando 5). La guía pide además comprobar que el test de las bajas simultáneas falla sin `select_for_update`.
- [`serialized_rollback` vacía la base al terminar] → repone el Hogar, los grupos y los motivos. El rol de la conexión principal se restablece antes.
- [Docker debe estar corriendo para el rojo y el verde] → `docker compose up -d` antes del paso 4 de la skill.

## Migration Plan

No hay migraciones: el ticket no cambia el esquema. `dj makemigrations --check --dry-run` debe seguir sin cambios.
