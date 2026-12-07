# Design

## Context

TK-01 dejó `conteo_fisico` y `detalle_conteo` con sus restricciones, la columna generada `diferencia` y los *triggers* del conteo cerrado (`conteos/0001` a `0005`; `fn_detalle_conteo_cerrado` lee el estado del conteo con `FOR SHARE`). TK-02 dejó el patrón del servicio (`apps/inventario/services.py` y `exceptions.py`): argumentos por nombre, validación antes de escribir con el estado de la base, `IntegrityError` traducido por el nombre de la restricción y eventos con `transaction.on_commit`. La guía de TK-06 trae el código propuesto (nunca ejecutado) y 6 ajustes pendientes de su revisión acotada. Motivación: ver proposal.md.

## Goals / Non-Goals

**Goals:**
- Que ninguna regla de HU-03 ni ninguna carrera entre 2 usuarios llegue al usuario como el error de un *trigger* o de un índice.
- Que el diseño de bloqueos no pueda producir *deadlocks* y que lo prueben tests deterministas.
- Resolver en el plan los 6 ajustes de la guía (sección 0.4).

**Non-Goals:**
- Validar el formato de texto de la cantidad (ASCII, sin `_`): lo hará el campo de TK-07, como `CantidadField` en TK-04.
- Elegir con datos reales entre `ix_detalle_con_diferencia` e `ix_detalle_medicamento_conteo` para la consulta 2b (V2).

## Decisions

1. **Un solo bloqueo: la fila del conteo, con `select_for_update(no_key=True)`, antes de leer su estado** (ADR-0014). `capturar_renglon` y `cerrar_conteo` lo toman al principio. `FOR NO KEY UPDATE` choca con el `FOR SHARE` del *trigger* (una captura en curso) y con otra captura o cierre, pero no con el `FOR KEY SHARE` de la FK diferida del renglón. Alternativa descartada: confiar solo en el *trigger* (la captura que pierde la carrera recibiría un `500`). `app_user` tiene `UPDATE` sobre `conteo_fisico`, así que puede tomarlo (ADR-0006); nunca se bloquea `movimiento` ni `existencia`.
2. **La foto se lee sin bloquear `existencia`.** El conteo no la cambia; bloquearla crearía un segundo orden de bloqueo (conteo y después `existencia`). La foto es un saldo confirmado, el de antes o el de después de un Movimiento concurrente.
3. **`iniciar_conteo` no bloquea nada:** la carrera de 2 inicios la resuelve `uq_conteo_en_proceso`. El `create` va en un *savepoint*, y el `IntegrityError` se traduce a `ConteoEnProceso` solo si `exc.__cause__.diag.constraint_name == "uq_conteo_en_proceso"` (el patrón de `uq_movimiento_corrige` en TK-02); cualquier otro se relanza.
4. **La búsqueda del conteo abierto no lleva `ORDER BY`** (ajuste 2 de la guía). `.first()` agregaría `ORDER BY id`, y el planificador podría preferir la llave primaria. Como el índice es único, basta `filter(entidad=..., estado=EN_PROCESO).values_list("pk", flat=True)[:1]` sin orden (helper `_primero`, que el servicio usa también para leer la foto y el renglón existente, 2 consultas por llave única). Un test `lento` captura la consulta real que hace el servicio (`CaptureQueriesContext` alrededor de un `iniciar_conteo` del Hogar que lanza `ConteoEnProceso`) y comprueba con `EXPLAIN` y `enable_seqscan = off` que usa `uq_conteo_en_proceso`.
5. **`cerrado_en = Now()`, la hora de la base** (ajuste 4). En Django 5.2, `Now()` es `STATEMENT_TIMESTAMP()` en PostgreSQL; se relee con `refresh_from_db`. Para que el test distinga la hora de la base de la de Python, `test_cerrar_el_conteo` sustituye `django.utils.timezone.now` por una fecha fija de 2000 durante el cierre: si el servicio usara la hora de Python, `cerrado_en >= now()` del test fallaría.
6. **El `EXPLAIN` de la consulta 2b desalienta también los *nested loops*** (ajuste 3): dentro de la transacción del test, como `app_owner`, `DROP INDEX ix_detalle_medicamento_conteo` (el DDL se revierte con el test), `SET LOCAL enable_seqscan = off` y `SET LOCAL enable_nestloop = off`. Así el planificador no puede llegar a `detalle_conteo` por `uq_detalle_conteo` desde cada conteo, y el test prueba lo que pide el pendiente: que el predicado parcial se empareja con `NOT (diferencia = 0)` y con `diferencia <> 0`.
7. **Conteo a ciegas desde el backend:** `Renglon` es un `dataclass` congelado; un pendiente se construye solo con el medicamento, y `renglones_del_conteo` ni siquiera lee el saldo de los pendientes. Orden en Python con `normalizar` de TK-03 (a lo sumo unas decenas de renglones).
8. **`diferencia` se relee tras guardar el renglón** (`refresh_from_db(fields=["diferencia"])`): es un `GeneratedField`, y Django solo la trae en el `RETURNING` del `INSERT`, no del `UPDATE`.
9. **Pruebas de espera deterministas:** una conexión propia de psycopg (como `app_user`) tiene el bloqueo, y `pg_stat_activity` confirma que el servicio espera en una consulta con `FOR NO KEY UPDATE`. Sin el bloqueo, el servicio esperaría en el `INSERT` del renglón o en ninguna parte, y la prueba falla (se comprueba quitándolo, guía paso 9).
10. **Ajustes de la guía que no cambian código:** el `git grep` del paso 3 se reemplaza por la lista explícita de archivos del plan (incluidos el comentario de `test_grupos.py:102-103` y los Scenarios de 8 y 19 permisos de la spec); `services.py` se escribe completo de una vez (ajuste 5, por el F401 del hook de formato); `integracion.md` ya documenta el escenario 8, así que solo se comprueba que coincide con el test (ajuste 6). La guía se corrige al cerrar el ticket.

11. **Ajuste fuera del plan original, aprobado por el usuario al cerrar:** `test_los_movimientos_de_un_periodo_usan_indice` (TK-01, `inventario/tests/test_esquema.py`, `lento`) solo pasaba si era el primero de la sesión en cargar el mock. Los `lento` de `conteos` corren antes, y las filas muertas de las cargas revertidas cambian los costos: con 2 filas, el planificador elegía `ix_movimiento_med_fecha` para `entradas-de-maria`. El test quita dentro de su transacción los 2 rivales (`ix_movimiento_med_fecha` y `brin_movimiento_fecha`), como el `EXPLAIN` de la 2b. Rojo comprobado con `dtest -m lento`; verde solo, después de cargar el mock y en la tanda `lento`.

## Risks / Trade-offs

- [Las pruebas de hilos con `Barrier` pasan casi siempre aunque falte el bloqueo] → Las 2 pruebas de espera son las que fijan el bloqueo; las de hilos fijan el resultado (uno bien y uno con la excepción). Se corren 20 veces seguidas.
- [Los `EXPLAIN` con pocas filas prueban que el índice sirve, no que el planificador lo elija] → Es la misma limitación aceptada en TK-03 y TK-04 (pendientes de TK-08); se dice en cada test.
- [`_validar_cantidad_fisica` acepta `" 5 "` o `"1_0"` porque `Decimal` los admite] → Pendiente de TK-07 (el campo) y de TK-05 (moverlo al servicio si la V2 lo llama sin formulario).
- [El mensaje de `ConteoEnProceso` lleva el nombre del Residente] → Es para la pantalla; los eventos solo llevan ids, y un test lo comprueba.

## Migration Plan

- `0006_permisos_grupos` (`RunPython` reversible, patrón de `inventario/0003`) y `0007_conteo_en_proceso` (generada, `AddConstraint`). Se aplican con `./scripts/migrate.sh` y se revierten con `./scripts/migrate.sh conteos 0005`. No tocan datos de inventario. Si el mock tuviera 2 conteos en proceso de la misma Entidad, la `0007` fallaría: el mock tiene uno solo (el conteo 2 del Hogar).
