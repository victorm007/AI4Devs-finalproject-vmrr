# Design

## Context

Ver `proposal.md`. Parte de `fc747a9`. Los hallazgos están en el comentario de revisión de `fc747a9` del PR #3.

## Decisions

1. **Prueba determinista del bloqueo (menor 1).**
   - **Bloqueo:** una conexión psycopg aparte, como `app_user`, abre una transacción y bloquea la fila de saldo con `SELECT ... FOR UPDATE`. El patrón es el de `conectar_como_app_user` de `conteos/tests/test_esquema.py`.
   - **Operación:** corre en un hilo, como `app_user`, y guarda su `pg_backend_pid()`.
   - **Espera:** el hilo principal consulta `pg_stat_activity` con ese pid hasta ver `wait_event_type = 'Lock'`, con un tiempo límite, y comprueba que la sentencia en espera contiene `FOR UPDATE`. Sin `select_for_update()`, la operación también esperaría, pero en el `UPDATE` del saldo, y el test fallaría por la sentencia.
   - **Resultado:** la conexión de bloqueo revierte (`ROLLBACK`), sin tocar el saldo. La operación debe terminar con su cambio aplicado, y la conciliación queda vacía.

   La prueba se parametriza para entrada, transferencia, baja y corrección. Las pruebas probabilísticas de `fc747a9` se mantienen como pruebas de regresión.
2. **SQL del bloqueo (menor 2).** `CaptureQueriesContext(connection)` captura las sentencias:
   - Se exige `FOR UPDATE` y `ORDER BY "existencia"."entidad_id"` en el `SELECT` que bloquea.
   - Para el `INSERT ... ON CONFLICT DO NOTHING` se llama a `_bloquear_saldos` dentro de la transacción del test, con Ventolin, que no tiene filas, y las entidades en orden inverso. Se comprueba que el Hogar (1) va antes que Carmen (103) en los parámetros.

   Esto cierra el límite aceptado de la decisión 8 de `tk-02-ajustes-revision`.
3. **Lectura del motivo `CORRECCION`.** Vuelve al principio de `corregir`, antes del bloqueo. La prueba de la decisión 1 ya no depende de cuánto tarda `corregir` en llegar al bloqueo.
4. **Registro (menor 3 y riesgo de `propagate`).**
   - `config/registro.py` define `FormatoConDatos(logging.Formatter)`. Agrega al mensaje los atributos del registro que no son estándar de `LogRecord`, como `clave=valor` ordenados.
   - `LOGGING` en `base.py`:
     - el manejador `consola` (`StreamHandler` a `ext://sys.stdout`) con ese formateador va en la raíz, en nivel `WARNING`;
     - el logger `apps` queda en `INFO` y propaga.

     Python pasa los registros propagados a los manejadores de la raíz sin mirar el nivel de la raíz, así que los `INFO` de `apps` salen y los de otras bibliotecas no.
   - `caplog`, que cuelga de la raíz, vuelve a ver `apps.*`.
   - El test del evento de `test_services.py` usa `caplog` en lugar de su manejador propio.
5. **Relectura en `transferir` (menor 4).** Ya la hace `fc747a9` (`services.py:256-257`). Solo faltaban los tests: el destino egresado y el Medicamento dado de baja después de leerlos.
6. **Hora (menor 5).** Dentro de la transacción del test, `STATEMENT_TIMESTAMP()` de una sentencia posterior es estrictamente mayor que `now()`. El test compara con `>` y corrige el comentario sobre el mock: `cargar_mock.sql` pone `max(fecha_hora)`.
7. **Punto final (*nit* 1).** Los Scenarios de HU-01 conservan su texto literal y agregan que el mensaje completo termina en punto. Así coinciden con los tests, que comparan la igualdad exacta.
8. **Rama `IntegrityError`.** Se mantiene como última barrera (ADR-0012), pero su *docstring* ya no dice que se alcance cuando 2 correcciones simultáneas pasan las 2 comprobaciones. Las 2 bloquean las mismas filas, así que la segunda comprobación siempre ve la corrección. Solo se alcanza con una escritura fuera del servicio, y la prueba determinista de `fc747a9` la ejercita.

## Risks / Trade-offs

- **Sondeo de `pg_stat_activity`:** se hace con un tiempo límite (`TIEMPO_LIMITE`). Si la operación no llega a esperar, el test falla en lugar de colgarse.
- **Visibilidad de `pg_stat_activity`:** el rol que la consulta debe ver la sesión del hilo. La sesión es de `app_user`, y `app_owner` o el mismo `app_user` ven sus propias sesiones.

## Migration Plan

Sin migraciones.
