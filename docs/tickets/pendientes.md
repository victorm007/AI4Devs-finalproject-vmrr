# Pendientes por ticket

Hallazgos de las revisiones y comprobaciones que un ticket dejó para otro. Ninguno contradice al readme. Se agrupan por el ticket o la historia que los retoma.

**Cómo se usa** (skill `implementar-ticket`):
- **Al explorar un ticket,** lee su sección de este archivo. Cada pendiente entra en el plan: se atiende, o se explica por qué sigue esperando.
- **Al cerrarlo,** quita los pendientes que atendió y agrega los que deja, con su destino. Si el destino tiene guía, copia también ahí la nota.
- **Si un pendiente no tiene destino claro,** va en "Al tocar el archivo".

## TK-03 · Pantalla de existencias

| Pendiente | Origen | Qué hacer |
|---|---|---|
| EXPLAIN de la consulta 1 de la sección 3.3: que la búsqueda por medicamento use `ix_existencia_med_entidad`, además de los índices trigram | Revisión de TK-01 (PR #3), hallazgo 8 | Un test `lento` con el selector `buscar_existencias` |
| En el *job* `e2e`, el paso `Crear app_owner y app_user` debe terminar sin `connection refused` | HB-03, "Comprobaciones pendientes" | Revisarlo en el primer PR de TK-03 (guía de HB-03, sección 7.1) |

Las 2 están también en la guía de TK-03, sección 0.4.

## TK-04 · Formularios de movimientos (sin guía todavía)

| Pendiente | Origen | Qué hacer |
|---|---|---|
| `DatoInvalido.campo` dice qué campo marcar: `cantidad`, `origen_entrada`, `entregado_por` o `motivo_baja`. `motivo=None` ya lanza `DatoInvalido("motivo_baja")` en el servicio, y el formulario debe marcar "Motivo" como obligatorio antes de llamarlo (Scenario "Baja sin motivo" de HU-01). El servicio ya rechaza un `entregado_por` de más de 150 caracteres: el formulario usa el mismo largo | Cierre de TK-02 (punto de integración 10) | Usar esos nombres de campo en los formularios, o traducirlos en la vista |
| `services._validar_cantidad` acepta `" 5 "`, `"1_0"` (se lee como 10) y dígitos Unicode, porque `Decimal` los admite; y un `\x00` en `entregado_por` o en `nota` llega a la base y da un error sin traducir | Revisión de TK-02 (`fc747a9`, PR #3), *nits* | El `CharField` de Django ya rechaza `\x00` (`ProhibitNullCharactersValidator`), pero su `DecimalField` también acepta `"1_0"` y los dígitos Unicode (hace `Decimal(str(valor).strip())`; revisión acotada de `80a0702`, *nit* 2): comprobarlo en TK-04 y, si hace falta, validar que la cantidad solo tenga dígitos y un punto, en el formulario o en `services.py`. Si la API V2 llama al servicio sin formulario, mover las 2 reglas a `services.py` con su test |

TK-04 todavía no tiene guía, y en el readme es solo una fila del backlog (sección 6). Cuando se escriba `docs/tickets/TK-04-*.md`, estos 2 pendientes van también en su sección 0, como en la guía de TK-03.

## TK-05 · API de existencias y V2

| Pendiente | Origen | Qué hacer |
|---|---|---|
| El `detail` de los errores de las operaciones V2 de `openapi.yaml` lleva el nombre del Residente y del Medicamento (líneas 1925, 1935 y 1943) y los ids del Movimiento corregido (líneas 1242 y 1251), y las excepciones de `apps/inventario/exceptions.py` no los traen. Además, las excepciones con argumentos propios (`DatoInvalido`, `ExistenciaInsuficiente`) no se pueden copiar ni serializar con `pickle` | Revisión de TK-02 (`aa2dcee`, PR #3), *nits* 3 y 4 | Al escribir el manejador de Problem Details de V2: decidir si el `detail` se arma en la vista con los datos de la petición o si las excepciones llevan los ids, y agregar `__reduce__` si alguna se va a serializar |

## TK-06 · Servicio de conteos (sin guía todavía)

| Pendiente | Origen | Qué hacer |
|---|---|---|
| Si `conteos/services.py` resuelve diferencias llamando varias veces a `inventario.services` dentro de una sola `atomic`, cada llamada bloquea sus filas de `existencia` y los bloqueos se acumulan hasta el final: el orden de `entidad_id` se cumple dentro de cada llamada, pero no entre llamadas, y 2 sesiones pueden interbloquearse | Revisión de TK-02 (`aa2dcee`, PR #3), fuera de alcance | Una transacción por movimiento (lo que hace la pantalla de TK-07, "Registrar baja/entrada" desde el renglón), o bloquear todas las filas al principio en orden de `entidad_id` |
| EXPLAIN de la consulta 2b de la sección 3.3: que el historial de diferencias use `ix_detalle_con_diferencia`. Django lo declara como `NOT diferencia = 0`, y no está comprobado que el planificador lo empareje con `diferencia <> 0` | Revisión de TK-01 (PR #3), hallazgo 8 | Un test `lento` con la consulta del servicio |
| Los permisos de los grupos sobre `conteos` (`view_conteofisico`, `add_conteofisico`…) cambian los conjuntos exactos que fijan `apps/accounts/tests/test_grupos.py` y `test_admin_usuarios.py`, y la spec de `accounts` | Lección de TK-01 (disputa 1) | Sumarlos a esos tests y a la spec en el mismo cambio, como hizo TK-01 con inventario |
| La próxima migración de `conteos` es `0006`: TK-01 tomó de `0003` a `0005`, y el ejemplo de PR de TK-06 (readme, sección 7) ya dice `0006_permisos_grupos.py` | Segunda revisión de TK-01 (PR #3), menor 4 | Crear los permisos de los grupos en `conteos/migrations/0006_permisos_grupos.py`, que depende de `0005_detalle_conteo_bloqueo` |
| El cierre del conteo ya espera a las capturas en curso: `fn_detalle_conteo_cerrado` lee el estado con `FOR SHARE` (`conteos/0005_detalle_conteo_bloqueo`) | Segunda revisión de TK-01 (PR #3), menor 5 | El servicio no necesita bloquear el conteo para eso. Sí valida antes el estado, para que el usuario vea el mensaje y no el error de la base. Quedan 2 riesgos de bloqueo (tercera revisión, menor 2): (a) si una misma transacción captura renglones y después cierra el mismo conteo, 2 sesiones haciéndolo a la vez se interbloquean, porque las 2 tienen el `FOR SHARE` y piden `FOR NO KEY UPDATE`: capturar y cerrar van en transacciones separadas; (b) si `capturar_renglon` bloquea `existencia` (`select_for_update`) y `cerrar_conteo` bloquea el conteo y después `existencia`, el orden debe ser único: primero el conteo, después `existencia` por `entidad_id` (ADR-0014) |

## HB-10 · Despliegue en el hogar

| Pendiente | Origen | Qué hacer |
|---|---|---|
| Los Scenarios del `Makefile` y de `.env` tienen tests solo en parte: `tests/test_makefile.py` cubre ya `make -n` y la contraseña de `app_owner` (que no se vea y que llegue completa a `docker compose`). Falta probar los 18 comandos de `make help`, `HOGAR_NOMBRE` sin comentar en `.env.example` y `scripts/migrate.sh` con valores con espacios | Revisión de TK-01 (PR #3), hallazgo 5; tercera revisión, menor 5 | Sumarlos a `tests/test_makefile.py` (con un `.env` temporal) o junto a `tests/test_candado.py` |
| `scripts/migrate.sh` no quita el `\r` de un `.env` con fin de línea CRLF, y `make format` con `\|\| true` oculta también un fallo real de djLint | Revisión de TK-01 (PR #3), *nits* | Al escribir la lectura de `.env` de los scripts de respaldo y al completar el `Makefile` |
| `make -p` imprime la base de variables de `make`, incluidos los valores de `.env` (contraseñas), porque el `Makefile` hace `-include .env` para el candado | Segunda revisión de TK-01 (PR #3), mayor 1 (límite aceptado) | Decidir al completar el `Makefile` si se filtran, por ejemplo incluyendo solo las variables que necesita |
| Precedencia de la contraseña de `app_owner` en el `Makefile`: con `-include .env`, si `DB_OWNER_PASSWORD` viene del entorno y también está en `.env`, `make` exporta a la receta el valor de `.env` tal como lo lee `make` (última línea si está duplicada, con el `` de un CRLF), y el `${DB_OWNER_PASSWORD-…}` nunca llega al `sed`. El comentario del `Makefile` y la spec dicen que manda el entorno, "como en HB-10", pero `migrate.sh` pisa el entorno | Revisión acotada de TK-01 (`1e55324`, PR #3), menor 1 y *nit* 2 | Fijar una sola regla para todo el `Makefile` y los scripts (lo coherente con `migrate.sh`: gana `.env`; el entorno, solo sin `.env`), escribirla una vez en el comentario, la spec de `infraestructura` y esta guía, y sumar a `tests/test_makefile.py` un caso con `.env` y entorno distintos |
| `tests/test_makefile.py::test_docker_compose_recibe_la_contrasena_completa` se omite (`skip`) si no existe `clave.txt`, antes de mirar el código de salida: un fallo de la receta que impida llegar a `docker` se vuelve un *skip*, también en el CI de Ubuntu | Revisión acotada de TK-01 (`1e55324`, PR #3), menor 2 | Omitirlo solo en Windows o si `make` no encuentra `/bin/bash`; en el resto, exigir `returncode == 0` antes de mirar `clave.txt` |
| Ningún test comprueba que `docker compose exec -e DB_PASSWORD` (sin valor) reenvíe la variable al contenedor: el `docker` falso la lee de su propio entorno. Solo se comprobó a mano con `make test T=apps/conteos` | Revisión acotada de TK-01 (`1e55324`, PR #3), menor 3 | Un test `infra` que corra `printenv DB_PASSWORD` dentro de `web` con esa forma, o anotarlo como límite aceptado en el *docstring* |
| El *docstring* de `tests/test_makefile.py` (línea 17) todavía dice "Rojo esperado" para los 3 casos del `docker` falso, que ya se comprobaron. Es el último que queda de los tests de TK-01 | Revisión acotada de TK-01 (`1e55324`, PR #3), *nit* 1 | Pasarlo a "Rojo comprobado" al tocar el archivo por los pendientes de arriba |
| El manejador `consola` de `LOGGING` está en la raíz (`config/settings/base.py`, TK-02), así que también saca a la salida estándar los registros de Django y de las bibliotecas que propagan: en producción, `django.request` escribe los 4xx y 5xx con su traza, que puede llevar el `DETAIL` de psycopg con valores de la fila (por ejemplo, el nombre de un Residente); con `DEBUG`, salen 2 veces. Nada de esto corre en producción antes de HB-10 | Revisión acotada de TK-02 (`80a0702`, PR #3), menor 1 | Al preparar los logs del servidor: poner `"handlers": ["consola"]` en el logger `apps` (con `propagate: True`) y dejar la raíz sin manejadores; ajustar `test_los_loggers_de_apps_propagan_a_la_raiz` y el Scenario "Los loggers de apps propagan a la raíz". Comprobar que `caplog` sigue viendo `apps.*` |

Están también en la guía de HB-10, sección 0.5, que tiene además los pendientes propios de su ejecución.

## Historia de Pautas (EP-05, sin ticket)

Los 8 pendientes de las 2 revisiones de HB-07 están en la guía de HB-07, en la tabla "Pendientes para la historia de Pautas": índices sobre `medicamento_id` y `registrado_por_id`, `tg_pauta_validar` solo en `INSERT`, `Pauta.__str__`, `Pauta.clean()` y la vía de formulario, entre otros.

## Pantallas de Residentes (sin ticket)

| Pendiente | Origen | Qué hacer |
|---|---|---|
| No hay reglas de transición de estado del Residente (de `FALLECIDO` a `ACTIVO`, `fecha_baja` futura) ni protección contra Residentes duplicados | Primera revisión adversarial de HB-09, hallazgo 5 | Decidirlo en la historia que lleve los Residentes fuera de `/admin/` |
| Los títulos del panel no tienen test, y `accounts` no usa `SinBorrarMixin` | Primera revisión adversarial de HB-09, hallazgo 10 | Al volver a tocar el panel |

## Al tocar el archivo

| Pendiente | Origen | Qué hacer |
|---|---|---|
| `openspec validate --specs --strict` falla en `catalogo`: un requisito pasa de 500 caracteres (aviso que `--strict` vuelve error). Ya fallaba antes de TK-01 | Cierre de la segunda revisión de TK-01 (PR #3) | Al volver a tocar la spec de `catalogo`, partir ese requisito o pasar sus ejemplos a escenarios |
| `apps/inventario/tests/test_esquema.py::test_los_valores_por_omision_los_pone_la_base` (TK-01) falló una vez, en una corrida con cobertura durante TK-02, y después pasó en todas las demás. No se guardó el detalle. La hipótesis, sin confirmar, es que un ajuste del reloj de la máquina virtual de Docker Desktop deja `clock_timestamp()` por debajo de `now()` | Cierre de TK-02 | Si vuelve a fallar en local o en el CI, guardar la salida y revisar la comparación de fechas del test |
| `MOVIMIENTOS_DEL_MOCK = 28` está fijo en `apps/inventario/tests/test_services.py` y `test_concurrencia.py`: si el mock crece, fallan todos los tests que cuentan Movimientos a la vez | Revisión de TK-02 (`aa2dcee`, PR #3), *nit* 2 | Al ampliar el mock, contar los Movimientos al empezar cada test (o leer el total de `demo.json`) en lugar de la constante |
| Carrera entre `tg_medicamento_baja`, que solo ve saldos confirmados, y una entrada en curso: si el panel da de baja un Medicamento mientras otra transacción registra su entrada, el Medicamento puede quedar inactivo con saldo mayor que 0 | Revisión de TK-02 (`aa2dcee`, PR #3), fuera de alcance (TK-01 y HB-09) | Al volver a tocar `tg_medicamento_baja` o el panel del catálogo: bloquear la fila de `medicamento` (`FOR UPDATE`) en el *trigger* o en `MedicamentoAdmin`, o aceptarlo como límite con 1 a 3 usuarios |
| El *docstring* de `apps/inventario/tests/test_concurrencia.py` (líneas 28 a 30) dice que los tests probabilísticos (2 entradas simultáneas, la corrección con la baja) se validan quitando `select_for_update`, pero no se comprobó después de leer el motivo `CORRECCION` antes del bloqueo, y eso puede volver casi invisible la carrera. La garantía la da la prueba determinista de la espera | Revisión acotada de TK-02 (`80a0702`, PR #3), menor 4 | Correrlos una vez sin `select_for_update`: si ya no fallan, cambiar el *docstring* a "los cubre la prueba determinista" |
| `config/registro.py` (`FormatoConDatos`) no tiene prueba unitaria con `exc_info`, con un `extra` no serializable ni con saltos de línea, y `f"{clave}={valor}"` no escapa `\n` (hoy solo recibe enteros y `str(tipo)`). Tampoco hay test de que el evento salga una sola vez | Revisión acotada de TK-02 (`80a0702`, PR #3), *nit* 1 | Al tocar el registro (HB-10 o un formateador JSON): tests del formateador y escapar los saltos de línea |
| El `finally` de `test_cada_operacion_espera_el_bloqueo_al_leer_el_saldo` (`test_concurrencia.py`) no cierra las conexiones si falla el `rollback()` de la de bloqueo; los tests del SQL (`entidades_del_insert` y el `ORDER BY "existencia"."entidad_id"` literal) dependen de cómo Django 5.2 escribe `bulk_create` y el `ORDER BY`; y 2 *docstrings* no dicen que la sesión se abre con el usuario de la configuración antes del `SET ROLE` (el sondeo de `pg_stat_activity` necesita `RESET ROLE`) | Revisión acotada de TK-02 (`80a0702`, PR #3), *nits* 3 a 5 | Un `try/finally` por paso; revisar los tests del SQL al actualizar Django; corregir los *docstrings* |
