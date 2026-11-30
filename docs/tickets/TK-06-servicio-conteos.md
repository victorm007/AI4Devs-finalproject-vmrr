# TK-06 · Guía paso a paso: servicio de conteos físicos

> **Ticket:** [readme, sección 6, TK-06](../../readme.md#6-tickets-de-trabajo) · **Tipo:** backend (servicio, selectores y 2 migraciones) · **Estimación:** 5 puntos · **Rama:** la rama de trabajo en curso (hoy `final-project-vmrr`, con el PR #3 abierto); solo si empiezas desde `main`, `feature/TK-06-servicio-conteos`
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en el ticket, en HU-03 (sección 5), en la sección 3.2 ("Conteos físicos") y en ADR-0015. Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **provee** los puntos 12 (servicio y selectores del conteo) y 18 (permisos de los grupos sobre `conteos`), **amplía** el 3 con `uq_conteo_en_proceso` → `ConteoEnProceso`, y **consume** los puntos 1, 2, 3, 4, 7, 8 y 11. No cambies un punto que provees sin avisar en el PR. Amplía la prueba de integración de [`integracion.md`](integracion.md) con el escenario 8: del conteo a la baja que resuelve su diferencia.

**Resultado al terminar:**
- **El conteo, de punta a punta, sin pantallas.** `apps/conteos/services.py` inicia un conteo por Entidad y período, captura o recaptura cada renglón con la **foto** del saldo registrado en ese momento, y lo cierra. Cada regla de HU-03 tiene su excepción con un `code` estable, para que la pantalla de TK-07 muestre un mensaje y nunca un `500`.
- **Lo que necesita la pantalla, ya calculado.** `apps/conteos/selectors.py` devuelve los renglones de un conteo, capturados y pendientes, sin exponer lo registrado de un pendiente (conteo a ciegas), y la lista de conteos filtrada por Entidad y estado.
- **La base como última barrera.** `uq_conteo_en_proceso` impide 2 conteos en proceso de la misma Entidad, aunque 2 usuarios lo intenten a la vez. Los 2 grupos tienen sus permisos sobre los conteos.
- **El conteo nunca ajusta Existencias** (ADR-0015): no escribe en `existencia` ni en `movimiento`. Cada diferencia la resuelve TK-07 con el servicio de TK-02.

---

## 0. Antes de empezar

### 0.1 Lee primero (40 min)

| Qué | Dónde |
|---|---|
| HU-03: reglas, mecánica del conteo y criterios de aceptación | readme, sección 5 |
| TK-06 | readme, sección 6 (Ticket 6) |
| Tablas `conteo_fisico` y `detalle_conteo` | readme, sección 3.2, "Conteos físicos" |
| Consulta 2 (a, b y c) y sus índices, incluido `uq_conteo_en_proceso` | readme, sección 3.3 |
| Los conteos del mock: el 1 de María (cerrado) y el 2 del Hogar (en proceso) | readme, sección 3.4 |
| Códigos `CONTEO_CERRADO`, `CONTEO_EN_PROCESO` y `CONTEO_SIN_RENGLONES` | readme, sección 4.4 |
| El servicio que tomas de modelo: firmas por nombre, validación antes de escribir, `on_commit` del registro | `app/apps/inventario/services.py` y `exceptions.py` (TK-02) |
| Los *triggers* del conteo cerrado, con `FOR SHARE` | `app/apps/conteos/migrations/0005_detalle_conteo_bloqueo.py` (TK-01) |
| ADR-0005 (la base es la última barrera), ADR-0006 (2 usuarios de BD), ADR-0011 (una sola vía de escritura), ADR-0014 (bloqueo en orden fijo), ADR-0015 (el conteo no ajusta) y ADR-0018 (índices guiados por consultas) | `docs/adr/` |
| Bloqueos de fila de PostgreSQL: `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE` y qué choca con qué | <https://www.postgresql.org/docs/17/explicit-locking.html#LOCKING-ROWS> (15 min) |

### 0.2 Requisitos previos

- TK-01 y TK-02 integrados: las tablas, restricciones y *triggers* de conteos (`conteos/0001` a `0005`), los *fixtures* `datos_demo`, `demo` y `como_app_user`, y `inventario/services.py`.
- TK-03 integrado: el escenario 8 de la prueba de integración consulta la pantalla de Existencias (`pantalla()` y el *fixture* `cliente` de `test_integracion.py`).
- **El código de este ticket no necesita TK-04** (formularios), pero va después de él en el camino crítico, y su escenario de integración se suma a los 7 de TK-03 y TK-04. TK-07 necesita los 2.
- El mock cargado en tu base de desarrollo (`make mock`), para la prueba manual de la sección 5.
- **La rama** (`CLAUDE.md`, sección Git): si ya estás en una rama de trabajo que no es `main` (hoy `final-project-vmrr`, con el PR #3 abierto), sigue en ella. Solo desde `main` se crea `feature/TK-06-servicio-conteos`.

```bash
git branch --show-current     # si dice main: git pull y git switch -c feature/TK-06-servicio-conteos
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }
dpsql() { docker compose exec db psql -U app_owner -d "$POSTGRES_DB" "$@"; }

dj showmigrations conteos
# [X] 0001_initial ... [X] 0005_detalle_conteo_bloqueo   (la siguiente es la 0006)
dj shell -c "from apps.conteos.models import ConteoFisico; print(ConteoFisico.Estado.values)"
# ['EN_PROCESO', 'CERRADO']
dtest apps/conteos apps/accounts -q     # todo en verde antes de empezar
```

### 0.3 Cómo funciona el conteo (lee esto antes de programar)

```
iniciar_conteo(entidad, período)              capturar_renglon(conteo, medicamento, contadas)
   │ valida el período                           │ valida la cantidad (0 o más, 2 decimales)
   │ ¿ya hay uno EN_PROCESO? → ConteoEnProceso   │ BLOQUEA la fila del conteo (FOR NO KEY UPDATE)
   │ INSERT conteo_fisico (EN_PROCESO)           │ ¿CERRADO? → ConteoCerrado
   │   └─ uq_conteo_en_proceso: última barrera   │ foto = existencia.saldo de ese momento (0 si no hay fila)
   ▼                                             │ INSERT o UPDATE detalle_conteo
 conteo #N EN_PROCESO                            │   └─ la base calcula diferencia = contadas − foto
                                                 ▼
cerrar_conteo(conteo)                          renglón con su foto y su diferencia
   │ BLOQUEA la fila del conteo (FOR NO KEY UPDATE)
   │ ¿CERRADO? → ConteoCerrado
   │ ¿sin renglones? → ConteoSinRenglones
   │ UPDATE estado = CERRADO, cerrado_en = now()
   ▼
 conteo #N CERRADO: tg_conteo_cerrado y tg_detalle_conteo_cerrado ya no dejan tocarlo
```

Cuatro ideas que debes tener claras:

1. **El conteo no ajusta nada** (ADR-0015). Ninguna función de este ticket escribe en `existencia` ni en `movimiento`, ni llama a `inventario.services`. La diferencia se queda en el renglón como evidencia, y TK-07 la resuelve con una baja o una entrada de TK-02, **cada una en su propia transacción** (así se cumple el pendiente de TK-02 sobre los bloqueos acumulados).
2. **La foto es el saldo confirmado en ese instante.** Se lee `existencia.saldo` **sin bloquearlo**: el conteo no lo cambia, y bloquearlo crearía un segundo orden de bloqueo (fila del conteo y después `existencia`) que habría que cuidar contra *deadlocks* (pendiente de TK-01). Si otro usuario registra una baja mientras tanto, la foto toma el saldo de antes o el de después, nunca uno a medias.
3. **Un solo bloqueo, siempre el mismo: la fila del conteo.** `capturar_renglon` y `cerrar_conteo` la bloquean **antes** de mirar el estado. Así:
   - un cierre y una captura del mismo conteo nunca se cruzan: el segundo espera al primero, vuelve a leer el estado y recibe `ConteoCerrado` (o encuentra el renglón nuevo), en lugar del error del *trigger* (un `500`);
   - 2 cierres simultáneos dan uno bien y un `ConteoCerrado`;
   - como cada transacción toma un solo bloqueo, no puede haber *deadlock*, ni siquiera si alguien captura y cierra en la misma transacción (pendiente de TK-01, riesgo a).
4. **`FOR NO KEY UPDATE`, no `FOR UPDATE`.** Es `select_for_update(no_key=True)` en Django. Choca con el `FOR SHARE` de `tg_detalle_conteo_cerrado` (una captura en curso) y con otro `FOR NO KEY UPDATE` (otro cierre o captura), pero no con el `FOR KEY SHARE` que toma la FK diferida de un renglón al confirmarse. Lo exige `app_user` con su permiso de `UPDATE` sobre `conteo_fisico`, que sí tiene (HB-03). Nunca se bloquea `movimiento` (ADR-0006).

> **Conteo a ciegas, desde el backend.** Un renglón pendiente no lleva lo registrado: `renglones_del_conteo` ni siquiera lo lee. Así la pantalla de TK-07 no puede mostrarlo por error, aunque una plantilla se equivoque. Y los pendientes solo salen si el conteo sigue `EN_PROCESO` **según la base**, no según la instancia que recibe el selector: una pantalla abierta antes de un cierre ya no los muestra.

### 0.4 Pendientes que retoma este ticket

Vienen de tickets anteriores ([`pendientes.md`](pendientes.md), sección TK-06). Cada uno entra en el plan: se atiende, o se explica por qué sigue esperando.

| Pendiente | Origen | Qué hace este ticket |
|---|---|---|
| Varios `inventario.services` en una sola `atomic` acumulan bloqueos de `existencia` fuera del orden de `entidad_id` | Revisión de TK-02 (`aa2dcee`), fuera de alcance | `conteos/services.py` no llama a `inventario.services` (idea 1 de la sección 0.3). Cada diferencia se resuelve desde TK-07 con un formulario de TK-04, que es una transacción por movimiento. Un test lo fija (`test_el_conteo_no_escribe_en_el_inventario`) |
| `EXPLAIN` de la consulta 2b: que `ix_detalle_con_diferencia`, declarado por Django como `NOT (diferencia = 0)`, sirva para `diferencia <> 0` | Revisión de TK-01, hallazgo 8 | Un test `lento` en `test_esquema.py` con la consulta 2b completa (con el `JOIN` a `conteo_fisico` y el `ORDER BY`), escrita de las 2 formas: como el ORM (`NOT (diferencia = 0)`) y como la sección 3.3 (`diferencia <> 0`). Prueba lo que pide el pendiente, que el predicado del índice parcial se empareja con las 2 formas; **no** prueba que el planificador lo elija en producción, donde `ix_detalle_medicamento_conteo` también cubre la consulta (por eso el test lo quita dentro de su transacción). Ninguna pantalla del MVP usa la consulta 2b, así que no se crea un selector sin uso (criterio "sin código muerto") |
| Los permisos de los grupos sobre `conteos` cambian los conjuntos exactos de `test_grupos.py`, `test_admin_usuarios.py` y la spec de `accounts` | Lección de TK-01 (disputa 1) | Se suman en el mismo cambio: 10 permisos para *Solo lectura* y 25 para *Lectura y escritura* (paso 3) |
| La próxima migración de `conteos` es la `0006` | Segunda revisión de TK-01, menor 4 | `0006_permisos_grupos.py`, que depende de `0005_detalle_conteo_bloqueo` y de `accounts/0003_grupos` (paso 3) |
| Un solo conteo `EN_PROCESO` por Entidad: `ConteoEnProceso` en el servicio y `uq_conteo_en_proceso` en la base; hoy la spec y `test_esquema.py` fijan la lista exacta de índices de `conteo_fisico` | Decisión del dueño del producto al completar HU-03 | `0007_conteo_en_proceso.py` (paso 4); se suma a la lista exacta del test y de la spec (requisito MODIFIED); se prueban los 2 lados: el mensaje del servicio y el rechazo de la base con 2 inserciones simultáneas |
| El cierre ya espera a las capturas en curso (`FOR SHARE` de `0005`); quedan 2 riesgos de bloqueo: (a) capturar y cerrar en la misma transacción, y (b) un orden distinto entre el conteo y `existencia` | Segunda y tercera revisión de TK-01, menores 5 y 2 | Los 2 desaparecen por diseño (ideas 2 y 3 de la sección 0.3): un solo bloqueo, la fila del conteo, y `existencia` nunca se bloquea. Los fijan 2 tests deterministas de `test_concurrencia.py` |

**Ajustes a esta guía** (revisión acotada de `f1b5c6e`, PR #3, *nits*). Se resolvieron al implementar el ticket (cambio de OpenSpec `tk-06-servicio-conteos`, `design.md`, decisiones 4 a 6 y 10), y el código de esta guía ya está al día:

1. **El `git grep` del paso 3:** el patrón suma `exactamente (los )?(8|19)` y `entidades e inventario`, y la tabla, el comentario de `test_grupos.py:102-103`.
2. **Que `uq_conteo_en_proceso` atienda la búsqueda del conteo abierto:** `_conteo_en_proceso` ya no usa `.first()`, que agregaba `ORDER BY id`. Lee con `_primero()` (`consulta[:1]`, sin orden), y `test_buscar_el_conteo_abierto_usa_uq_conteo_en_proceso` (`lento`, `test_services.py`) captura la consulta real del servicio y comprueba su plan.
3. **El `EXPLAIN` de la 2b** agrega `SET LOCAL enable_nestloop = off` (sección 3.4, punto 6).
4. **`test_cerrar_el_conteo`** sustituye `django.utils.timezone.now` por una fecha de 2000 durante el cierre: detecta `timezone.now()`, pero no `datetime.now(UTC)`, porque la hora de Python y la de PostgreSQL salen del mismo reloj. Por eso, desde la revisión de `410c1cb` (menor 1), el test exige además que el `UPDATE` capturado asigne `"cerrado_en" = STATEMENT_TIMESTAMP()`, que es como Django 5.2 escribe `Now()`.
5. **Paso 6:** `services.py` se escribió completo de una vez.
6. **`integracion.md`** ya documentaba el escenario 8: en el paso 8 solo se comprobó que el test coincide.

**Ajuste fuera de la guía, al cerrar:** `test_los_movimientos_de_un_periodo_usan_indice` (TK-01, `inventario/tests/test_esquema.py`, `lento`) solo pasaba si era el primero de la sesión en cargar el mock. Con los `lento` de `conteos` delante, `dtest -m lento` fallaba siempre en `entradas-de-maria` (el planificador elegía `ix_movimiento_med_fecha`, un plan válido). El test quita ahora en su transacción `ix_movimiento_med_fecha` y `brin_movimiento_fecha`, como el `EXPLAIN` de la 2b (design del cambio de OpenSpec, decisión 11).

---

## 1. Archivos que vas a crear o modificar

```
app/apps/conteos/
├── models.py                                 # MODIFICAR: uq_conteo_en_proceso en Meta.constraints
├── exceptions.py                             # NUEVO: ErrorConteo y sus 5 subclases, con su code
├── services.py                               # NUEVO: iniciar_conteo, capturar_renglon y cerrar_conteo
├── selectors.py                              # NUEVO: Renglon, renglones_del_conteo y listar_conteos
├── migrations/0006_permisos_grupos.py        # NUEVO: permisos de los 2 grupos sobre los conteos
├── migrations/0007_conteo_en_proceso.py      # NUEVO (generada): uq_conteo_en_proceso
└── tests/
    ├── test_services.py                      # NUEVO: los escenarios de HU-03, como app_user
    ├── test_selectors.py                     # NUEVO: renglones (a ciegas) y lista de conteos
    ├── test_concurrencia.py                  # NUEVO: carreras de inicio, cierre y captura
    └── test_esquema.py                       # MODIFICAR: uq_conteo_en_proceso y el EXPLAIN de la 2b
app/apps/accounts/tests/
├── test_grupos.py                            # MODIFICAR: los permisos de conteos (10 y 25)
└── test_admin_usuarios.py                    # MODIFICAR: Solo lectura con 10 permisos
app/apps/inventario/tests/test_integracion.py # MODIFICAR: escenario 8, del conteo a la baja
```

`docs/tickets/integracion.md` ya documenta el escenario 8: el paso 8 solo comprueba que coincide con el test.

No se tocan `conftest.py`, `pruebas.py`, `inventario/services.py`, `inventario/exceptions.py` ni las migraciones `0001` a `0005`: son de TK-01 y TK-02. No hay pantallas, URLs ni plantillas: son de TK-07. Si necesitas cambiar algo de eso, es una disputa: avisa en el PR.

---

## 2. Tareas paso a paso

El orden sigue TDD (`CLAUDE.md`): primero los tests en rojo, después la implementación. Dentro de la skill `implementar-ticket` no se hace un commit por paso (ancla de `CLAUDE.md`).

### Paso 1. Comprueba los fixtures y el mock (≈ 10 min)

No crees fixtures nuevos: TK-01 ya dejó los que necesitas.

| Fixture o helper | Dónde | Para qué en este ticket |
|---|---|---|
| `datos_demo`, `demo` | `app/conftest.py` | `demo.hogar`, `demo.maria`, `demo.jose`, `demo.carmen`, `demo.operador`, `demo.med["Losartán"]`, `demo.motivo["MERMA"]` |
| `como_app_user` | `app/conftest.py` | Los tests del servicio y de los selectores corren con los permisos de la aplicación |
| `ejecutar_sql`, `saldo` | `app/pruebas.py` | SQL directo y el saldo de una Entidad. La preparación de datos (egresar a José Luis, dar de baja Hyzaar, cerrar un conteo a mano) y la lectura de `v_conciliacion_existencia` van con `rol="app_owner"`, como en TK-02: son preparación y comprobación, no la aplicación |
| `conectar_como_app_user`, `dos_conexiones` | `app/apps/conteos/tests/test_esquema.py` (TK-01) | Conexiones propias de psycopg para las pruebas de bloqueo de la base. `test_concurrencia.py` tiene su propia copia de `conectar_como_app_user` (no importa de otro archivo de tests), como `inventario/tests/test_concurrencia.py` |

Los datos del mock que usan los tests (sección 3.4):

| Conteo | Entidad | Período | Estado | Renglones | Existencias de la Entidad |
|---|---|---|---|---|---|
| 1 | María (101) | 2026-09-01 a 2026-09-30 | `CERRADO` | Metformina 2 contra 2; Atorvastatina 0 contra 1 | Metformina 62, Atorvastatina 1 |
| 2 | Hogar (1) | 2026-10-01 a 2026-10-15 | `EN_PROCESO` | Paracetamol 80 contra 80; Omeprazol 58 contra 59; Aspirina Protect 58 contra 58 | Paracetamol 80, Omeprazol 59, Aspirina Protect 58, Tempra 0, Losartán 20 |
| — | José Luis (102) | — | — | — | Cozaar 32, Donepezilo 2, Losartán 10 |
| — | Carmen (103) | — | — | — | Eutirox 33, Exelon 3, Paracetamol 14 |

> Todos los residentes del mock están **activos**. El escenario "Contar a un residente egresado" egresa a José Luis dentro del test, con `ejecutar_sql` (como en TK-02).

### Paso 2. Tests en rojo (≈ 2 h 30 min)

Escribe los tests de la sección 3 y ejecútalos **antes** de implementar, cada archivo por separado (un error de recolección oculta los demás):

```bash
dtest apps/conteos/tests/test_services.py -q
# ImportError: cannot import name 'services' from 'apps.conteos'
dtest apps/conteos/tests/test_selectors.py -q
# ImportError: cannot import name 'selectors' from 'apps.conteos'
dtest apps/conteos/tests/test_concurrencia.py -q
# ImportError: cannot import name 'services' from 'apps.conteos'
dtest apps/conteos/tests/test_esquema.py -q
# Fallan los nuevos de uq_conteo_en_proceso (DID NOT RAISE / "no existe el índice") y
# test_sin_indices_duplicados_sobre_las_fk[conteo-entidad]
dtest apps/accounts/tests/test_grupos.py apps/accounts/tests/test_admin_usuarios.py -q
# Fallan los 3 que fijan los conjuntos de permisos (faltan los de conteos)
dtest apps/inventario/tests/test_integracion.py -q
# Falla solo el escenario nuevo (ImportError dentro del test); los 7 anteriores siguen en verde
```

**Tests que nacen en verde** (decláralos en el plan de `implementar-ticket`, con su motivo):

| Test | Por qué pasa antes de implementar | Cómo se valida |
|---|---|---|
| `test_un_conteo_cerrado_no_cuenta_para_uq_conteo_en_proceso` (`test_esquema.py`) | Es el control del rechazo nuevo: un conteo del Hogar insertado ya `CERRADO` se guarda con o sin el índice | Junto con `test_la_base_rechaza[segundo-en-proceso]`, que sí está en rojo: los 2 juntos prueban que el rechazo se debe al estado |
| `test_la_consulta_2b_usa_ix_detalle_con_diferencia` (`test_esquema.py`, `lento`) | Comprueba un índice que existe desde TK-01; es el pendiente de la revisión de TK-01 | Se valida al revés: si el predicado no emparejara, el plan mostraría otro índice o un *Seq Scan*. Corre también sin `-m lento` (con `dtest` sin filtro, y en `make test`) |

Los tests `lento` no se excluyen solos: los quita el `-m "not e2e and not lento"` del CI. Con `dtest <archivo>` corren todos.

> **Ojo con el escenario de integración:** importa `apps.conteos.services` **dentro** de la función de test, no arriba del archivo. Si lo importas arriba, el error de importación tumba los 7 escenarios de TK-03 y TK-04, que deben seguir en verde mientras dura el rojo.

Así avanza el rojo con cada paso:

| Al terminar | Comando | Resultado esperado |
|---|---|---|
| Paso 3 (permisos) | `dtest apps/accounts -q` | Todos pasan |
| Paso 4 (índice) | `dtest apps/conteos/tests/test_esquema.py -q` | Todos pasan |
| Paso 5 (excepciones) | `dtest apps/conteos/tests/test_services.py -q` | Fallan con `ImportError` de `services` (las excepciones ya importan) |
| Paso 6, `iniciar_conteo` | `dtest apps/conteos/tests/test_services.py -k "(iniciar or periodo or egresado or segundo or mensaje) and not otro" -q` | Todos pasan (`test_se_puede_iniciar_otro_*` también captura y cierra: pasa con `cerrar_conteo`) |
| Paso 6, `capturar_renglon` | `dtest apps/conteos/tests/test_services.py -k "capturar or recapturar or cantidad or agregar" -q` | Todos pasan |
| Paso 6, `cerrar_conteo` | `dtest apps/conteos/tests/test_services.py apps/conteos/tests/test_concurrencia.py -q` | Todos pasan |
| Paso 7 (selectores) | `dtest apps/conteos/tests/test_selectors.py -q` | Todos pasan |
| Paso 8 (integración) | `dtest -m integracion -q` | Todos pasan |

### Paso 3. Los permisos de los grupos (≈ 20 min)

```bash
dj makemigrations conteos --empty --name permisos_grupos
```

Copia el patrón de `inventario/migrations/0003_permisos_grupos.py` (TK-01), con los permisos de los 2 modelos de conteos:

```python
"""Permisos de los grupos sobre los conteos físicos (readme, sección 5, HU-03; TK-06).

Los grupos nacen en accounts/0003_grupos (HB-08), antes que estos modelos. Los 2 grupos ven los
conteos y sus diferencias; solo Lectura y escritura los inicia, captura y cierra (add_ y
change_). Nadie recibe delete_: un conteo cerrado es inmutable y uno en proceso no se borra.
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

SOLO_LECTURA = ["view_conteofisico", "view_detalleconteo"]
LECTURA_ESCRITURA = [
    *SOLO_LECTURA,
    "add_conteofisico",
    "change_conteofisico",
    "add_detalleconteo",
    "change_detalleconteo",
]
GRUPOS = {"Solo lectura": SOLO_LECTURA, "Lectura y escritura": LECTURA_ESCRITURA}


def asignar_permisos(apps, schema_editor):
    # Django crea los permisos al final de migrate; aquí se fuerzan para poder asignarlos
    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, apps=apps, verbosity=0)
        app_config.models_module = None

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for grupo, codigos in GRUPOS.items():
        permisos = Permission.objects.filter(
            content_type__app_label="conteos", codename__in=codigos
        )
        Group.objects.get(name=grupo).permissions.add(*permisos)


def retirar_permisos(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    permisos = Permission.objects.filter(content_type__app_label="conteos")
    for grupo in apps.get_model("auth", "Group").objects.filter(name__in=GRUPOS):
        grupo.permissions.remove(*permisos)


class Migration(migrations.Migration):
    dependencies = [("conteos", "0005_detalle_conteo_bloqueo"), ("accounts", "0003_grupos")]
    operations = [migrations.RunPython(asignar_permisos, retirar_permisos)]
```

Cuántos quedan (punto de integración 18): *Solo lectura*, 8 + 2 = **10**; *Lectura y escritura*, 19 + 6 = **25**. Ningún `delete_`.

Busca todos los tests que fijan esos conjuntos, para no olvidar ninguno. Hay 2 clases de aserciones: las de los permisos (códigos y cuentas) y la de **las apps** de los permisos:

```bash
git grep -nE "view_motivobaja|== 8|== 19|8 permisos|19 \(igualdad|app_label|\"inventario\"\}|exactamente (los )?(8|19)|entidades e inventario" \
    -- app/apps/accounts openspec/specs/accounts
```

Lo que debe cambiar:

| Archivo | Aserción | Pasa a |
|---|---|---|
| `test_grupos.py`, `test_solo_lectura_solo_puede_ver` | Los 8 `view_` y su unión por app | Los 10, con `CONTEOS_SOLO_LECTURA` (sección 3.5) |
| `test_grupos.py`, `test_lectura_y_escritura_ve_agrega_y_cambia_pero_no_borra` | `len(permisos) == 19` y su unión por app | 25, con `CONTEOS_LECTURA_Y_ESCRITURA` |
| `test_grupos.py`, el mismo test (líneas 121-127) | `apps_de_los_permisos == {"catalogo", "entidades", "inventario"}` y su comentario | `{"catalogo", "conteos", "entidades", "inventario"}` |
| `test_grupos.py`, `test_solo_lectura_solo_puede_ver` (líneas 102-103) | El comentario "de los modelos de catalogo, entidades e inventario" | Con `conteos` |
| `test_admin_usuarios.py`, `test_los_grupos_no_se_cambian_a_mano` | `len(permisos) == 8` y los comentarios "sus 8 permisos" (líneas 225 y 241) | 10: "los 5 de HB-08, los 3 de TK-01 y los 2 de TK-06" |
| `openspec/specs/accounts/spec.md` | El requisito de los grupos y sus Scenarios de 8 y 19 permisos | 10 y 25, con los de conteos (requisito MODIFIED en el cambio de OpenSpec) |

```bash
./scripts/migrate.sh && dtest apps/accounts -q     # verde
```

### Paso 4. El índice único parcial `uq_conteo_en_proceso` (≈ 20 min)

En `apps/conteos/models.py`, agrega la restricción al final de `ConteoFisico.Meta.constraints`. Es el mismo patrón que `uq_entidad_un_hogar` (HB-06): un `UniqueConstraint` con `condition`, que Django crea como índice único parcial.

```python
            # Un solo conteo EN_PROCESO por Entidad (HU-03; sección 3.3). El servicio lo valida
            # antes con ConteoEnProceso; este índice es la última barrera (ADR-0005)
            models.UniqueConstraint(
                fields=["entidad"],
                condition=Q(estado="EN_PROCESO"),
                name="uq_conteo_en_proceso",
            ),
```

```bash
dj makemigrations conteos --name conteo_en_proceso     # crea 0007_conteo_en_proceso.py
dj sqlmigrate conteos 0007
# CREATE UNIQUE INDEX "uq_conteo_en_proceso" ON "conteo_fisico" ("entidad_id")
#     WHERE "estado" = 'EN_PROCESO';
./scripts/migrate.sh && dtest apps/conteos/tests/test_esquema.py -q     # verde
./scripts/migrate.sh conteos 0005 && ./scripts/migrate.sh              # se revierte y se vuelve a aplicar
```

> **Por qué no es un índice duplicado de la FK** (sección 3.3): es parcial y solo cubre los conteos en proceso. Tiene 2 usos: es la última barrera de la regla (ADR-0005) y atiende la consulta con la que el servicio busca el conteo abierto de una Entidad (`_conteo_en_proceso`, `entidad_id = ... AND estado = 'EN_PROCESO'`), como pide ADR-0018. `test_sin_indices_duplicados_sobre_las_fk[conteo-entidad]` pasa a esperar `{"ix_conteo_entidad_periodo", "uq_conteo_en_proceso"}`, y el Scenario de la spec, igual.

### Paso 5. Excepciones de dominio (≈ 20 min)

`app/apps/conteos/exceptions.py`. Mismo diseño que `inventario/exceptions.py`, con su propia base: así la pantalla de TK-07 atrapa `ErrorConteo` en un solo `except`.

```python
"""Errores de negocio del conteo físico (HU-03; readme, sección 6, TK-06).

Cada excepción lleva un `code` igual al del contrato de la API (readme, sección 4.4) y un
mensaje en español listo para mostrarse al usuario: str(excepción) es ese mensaje. DatoInvalido
indica además en `campo` qué campo del formulario se marca (punto de integración 12):
periodo_inicio, periodo_fin, cantidad_fisica o medicamento.
"""

from apps.entidades.models import Entidad


class ErrorConteo(Exception):
    """Base de todos los errores de negocio del conteo."""

    code = "ERROR_CONTEO"
    mensaje = "No se pudo registrar el conteo."

    def __init__(self, mensaje: str | None = None):
        self.mensaje = mensaje or self.mensaje
        super().__init__(self.mensaje)


class DatoInvalido(ErrorConteo):
    """Falta un dato obligatorio o tiene un valor no permitido; `campo` dice cuál."""

    code = "VALIDACION"

    def __init__(self, campo: str, mensaje: str):
        self.campo = campo
        super().__init__(mensaje)


class CantidadInvalida(DatoInvalido):
    """Cantidad contada no numérica, negativa, con más de 2 decimales o fuera de rango."""

    def __init__(self, mensaje: str = "La cantidad debe ser 0 o mayor."):
        super().__init__("cantidad_fisica", mensaje)


class ConteoEnProceso(ErrorConteo):
    """La Entidad ya tiene un conteo EN_PROCESO; `conteo_id` es el abierto (para ofrecerlo)."""

    code = "CONTEO_EN_PROCESO"

    def __init__(self, *, conteo_id: int | None, entidad: Entidad):
        self.conteo_id = conteo_id
        de_quien = "del Hogar" if entidad.tipo == Entidad.Tipo.HOGAR else f"de {entidad}"
        numero = f" (conteo #{conteo_id})" if conteo_id else ""
        super().__init__(
            f"Ya hay un conteo en proceso {de_quien}{numero}. Ciérralo antes de iniciar otro."
        )


class ConteoCerrado(ErrorConteo):
    code = "CONTEO_CERRADO"

    def __init__(self, *, conteo_id: int):
        self.conteo_id = conteo_id
        super().__init__(f"El conteo #{conteo_id} está cerrado y ya no se puede modificar.")


class ConteoSinRenglones(ErrorConteo):
    code = "CONTEO_SIN_RENGLONES"
    mensaje = "Captura al menos un medicamento antes de cerrar el conteo."
```

> **Los mensajes son los de HU-03, con el punto final** de los mensajes de TK-02 (sus Gherkin a veces lo omiten). El de `ConteoEnProceso` lleva el nombre del Residente: es para la pantalla, **nunca para el registro de eventos** (LFPDPPP).
>
> `conteo_id` puede ser `None` solo en una carrera rarísima: el conteo que chocó con `uq_conteo_en_proceso` se cerró antes de que el servicio lo buscara. Entonces el mensaje sale sin el número.

### Paso 6. `services.py`: las funciones privadas y las 3 públicas (≈ 2 h)

Crea `app/apps/conteos/services.py`. Agrega las funciones públicas **una por una**, en el orden de la tabla del paso 2, y ejecuta su fila antes de pasar a la siguiente.

```python
"""Reglas de negocio del conteo físico (HU-03; readme, sección 6, TK-06).

Es el ÚNICO módulo que escribe en conteo_fisico y detalle_conteo (ADR-0011). Cada función
pública:
- recibe argumentos solo por nombre (después del *);
- corre en una transacción atómica;
- valida antes de tocar la base, para dar mensajes claros (ADR-0005), con el estado actual de
  la base y no con el de la instancia que recibe (una pantalla abierta antes de un cierre);
- devuelve el conteo o el renglón, o lanza una excepción de conteos.exceptions.

El conteo NO ajusta Existencias (ADR-0015): nunca escribe en existencia ni en movimiento, ni
llama al servicio de inventario. La foto del saldo se lee de existencia sin bloquearla.

Bloqueo: capturar_renglon y cerrar_conteo bloquean la fila del conteo con FOR NO KEY UPDATE
antes de mirar su estado. Es el único bloqueo de este módulo, así que no hay orden que cuidar
ni deadlocks posibles. Nunca se bloquea movimiento: app_user no tiene UPDATE (ADR-0006).
"""

import logging
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.db.models.functions import Now

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario.models import Existencia

from .exceptions import (
    CantidadInvalida,
    ConteoCerrado,
    ConteoEnProceso,
    ConteoSinRenglones,
    DatoInvalido,
)
from .models import ConteoFisico, DetalleConteo

logger = logging.getLogger(__name__)

CENTESIMO = Decimal("0.01")
CANTIDAD_MAXIMA = Decimal("99999999.99")  # numeric(10,2)
RESTRICCION_UN_CONTEO_EN_PROCESO = "uq_conteo_en_proceso"

CANTIDAD_NO_ES_NUMERO = "La cantidad debe ser un número."
CANTIDAD_CON_DECIMALES = "La cantidad debe tener máximo 2 decimales."
CANTIDAD_DEMASIADO_GRANDE = f"La cantidad no puede pasar de {CANTIDAD_MAXIMA} dosis."


def _validar_periodo(periodo_inicio, periodo_fin) -> None:
    """Las 2 fechas son de calendario (date, no datetime) y el fin no es anterior al inicio."""
    for campo, valor, nombre in (
        ("periodo_inicio", periodo_inicio, "inicio"),
        ("periodo_fin", periodo_fin, "fin"),
    ):
        # datetime es una subclase de date: se rechaza aparte (ADR-0010, fechas de calendario)
        if not isinstance(valor, date) or isinstance(valor, datetime):
            raise DatoInvalido(campo, f"Indica la fecha de {nombre} del período.")
    if periodo_fin < periodo_inicio:
        raise DatoInvalido("periodo_fin", "La fecha de fin no puede ser anterior a la de inicio.")


def _validar_cantidad_fisica(cantidad) -> Decimal:
    """Como _validar_cantidad de TK-02, pero el 0 sí vale: confirma que no queda nada.

    Acepta texto, int y Decimal; rechaza float y bool. Cada causa tiene su mensaje.
    """
    if isinstance(cantidad, (bool, float)):
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO)
    try:
        valor = Decimal(str(cantidad))
    except InvalidOperation as exc:
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO) from exc
    if not valor.is_finite():
        raise CantidadInvalida(CANTIDAD_NO_ES_NUMERO)
    if valor < 0:
        raise CantidadInvalida()
    if valor > CANTIDAD_MAXIMA:  # antes de quantize, que fallaría con un valor enorme
        raise CantidadInvalida(CANTIDAD_DEMASIADO_GRANDE)
    if valor != valor.quantize(CENTESIMO):
        raise CantidadInvalida(CANTIDAD_CON_DECIMALES)
    return valor


def _limpiar_nota(nota: str | None) -> str | None:
    """Recorta la nota; vacía o solo con espacios se guarda como NULL."""
    return (nota or "").strip() or None


def _primero(consulta: QuerySet):
    """El primer resultado de la consulta, o None, sin agregarle ORDER BY.

    .first() agregaría ORDER BY id a una consulta sin orden, y el planificador podría preferir
    la llave primaria al índice único que la atiende. Cada consulta de aquí filtra por una
    llave única, así que trae a lo sumo una fila.
    """
    return next(iter(consulta[:1]), None)


def _conteo_en_proceso(entidad: Entidad) -> int | None:
    """Id del conteo EN_PROCESO de la Entidad, o None. Consulta nueva cada vez.

    Sin ORDER BY, para que la atienda uq_conteo_en_proceso (entidad_id WHERE EN_PROCESO).
    """
    return _primero(
        ConteoFisico.objects.filter(
            entidad=entidad, estado=ConteoFisico.Estado.EN_PROCESO
        ).values_list("pk", flat=True)
    )


def _bloquear_conteo(conteo: ConteoFisico) -> ConteoFisico:
    """Relee el conteo y bloquea su fila (FOR NO KEY UPDATE) hasta el fin de la transacción.

    Si otra transacción lo está cerrando o capturando, espera; al seguir, lee su estado ya
    confirmado. Debe llamarse dentro de una transacción (la abren las funciones públicas).
    """
    return ConteoFisico.objects.select_for_update(no_key=True).get(pk=conteo.pk)


def _saldo_registrado(entidad_id: int, medicamento: Medicamento) -> Decimal | None:
    """La foto: el saldo confirmado de la Entidad en este instante, o None si no hay fila."""
    return _primero(
        Existencia.objects.filter(entidad_id=entidad_id, medicamento=medicamento).values_list(
            "saldo", flat=True
        )
    )


def _restriccion_violada(exc: IntegrityError) -> str | None:
    """Nombre de la restricción que violó el INSERT, según el diagnóstico de psycopg."""
    return getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None)


def _registrar_evento(evento: str, **datos) -> None:
    """Registra el evento al confirmar la transacción, solo con identificadores (LFPDPPP)."""
    transaction.on_commit(lambda: logger.info(evento, extra=datos))
```

Las 3 funciones públicas, al final del archivo:

```python
@transaction.atomic
def iniciar_conteo(
    *,
    usuario: Usuario,
    entidad: Entidad,
    periodo_inicio: date,
    periodo_fin: date,
    nota: str = "",
) -> ConteoFisico:
    """Inicia un conteo EN_PROCESO de una Entidad (un residente o el Hogar) para un período.

    Reglas: el fin no puede ser anterior al inicio (un período de un día sí vale). La Entidad
    puede estar inactiva: se cuenta a un egresado para cuadrar sus sobrantes antes de cederlos
    o darlos de baja. Solo puede haber un conteo EN_PROCESO por Entidad: lo valida el servicio,
    y uq_conteo_en_proceso es la última barrera ante 2 inicios simultáneos (su IntegrityError
    se traduce también a ConteoEnProceso). No crea renglones: los pendientes los calcula
    selectors.renglones_del_conteo. La nota se recorta; vacía, se guarda como NULL.

    Lanza: DatoInvalido (campo "periodo_inicio" o "periodo_fin"); ConteoEnProceso.

    Ejemplo:
        iniciar_conteo(usuario=operador, entidad=carmen, periodo_inicio=date(2026, 10, 1),
                       periodo_fin=date(2026, 10, 31))
    """
    _validar_periodo(periodo_inicio, periodo_fin)
    abierto = _conteo_en_proceso(entidad)
    if abierto is not None:
        raise ConteoEnProceso(conteo_id=abierto, entidad=entidad)
    try:
        with transaction.atomic():  # savepoint: aísla el posible IntegrityError
            conteo = ConteoFisico.objects.create(
                entidad=entidad,
                usuario=usuario,
                periodo_inicio=periodo_inicio,
                periodo_fin=periodo_fin,
                nota=_limpiar_nota(nota),
            )
    except IntegrityError as exc:
        # Otro usuario inició un conteo de la misma Entidad entre la validación y el INSERT
        if _restriccion_violada(exc) == RESTRICCION_UN_CONTEO_EN_PROCESO:
            raise ConteoEnProceso(conteo_id=_conteo_en_proceso(entidad), entidad=entidad) from exc
        raise
    _registrar_evento(
        "conteo_iniciado", conteo_id=conteo.pk, entidad_id=entidad.pk, usuario_id=usuario.pk
    )
    return conteo


@transaction.atomic
def capturar_renglon(
    *,
    conteo: ConteoFisico,
    medicamento: Medicamento,
    cantidad_fisica: Decimal | int | str,
) -> DetalleConteo:
    """Captura (o recaptura) cuántas dosis hay físicamente de un medicamento en el conteo.

    Reglas: la cantidad es 0 o mayor, con hasta 2 decimales. El conteo debe seguir EN_PROCESO
    según la base, no según la instancia recibida. Guarda la foto del saldo registrado en este
    momento (cantidad_sistema; 0 si la Entidad no tiene fila de saldo de ese medicamento), y la
    base calcula la diferencia. Recapturar sobrescribe el renglón y vuelve a tomar la foto. Un
    medicamento sin existencia registrada de la Entidad (encontrado en el anaquel sin estar
    registrado) solo se agrega si está activo en el catálogo. No toca Existencias.

    Lanza: CantidadInvalida (campo "cantidad_fisica"); ConteoCerrado; DatoInvalido (campo
    "medicamento", si es nuevo en el conteo, no tiene existencia y está dado de baja).

    Ejemplo:
        capturar_renglon(conteo=conteo_2, medicamento=losartan, cantidad_fisica="18")
        # renglón con 18 contadas, 20 registradas y diferencia -2
    """
    cantidad = _validar_cantidad_fisica(cantidad_fisica)
    conteo = _bloquear_conteo(conteo)
    if conteo.estado == ConteoFisico.Estado.CERRADO:
        raise ConteoCerrado(conteo_id=conteo.pk)

    renglon = _primero(DetalleConteo.objects.filter(conteo=conteo, medicamento=medicamento))
    foto = _saldo_registrado(conteo.entidad_id, medicamento)
    if renglon is None and foto is None:
        if not Medicamento.objects.filter(pk=medicamento.pk, activo=True).exists():
            raise DatoInvalido("medicamento", "El medicamento está dado de baja del catálogo.")
    foto = Decimal("0") if foto is None else foto

    if renglon is None:
        renglon = DetalleConteo.objects.create(
            conteo=conteo, medicamento=medicamento, cantidad_fisica=cantidad, cantidad_sistema=foto
        )
    else:
        renglon.cantidad_fisica = cantidad
        renglon.cantidad_sistema = foto
        renglon.save(update_fields=["cantidad_fisica", "cantidad_sistema"])
    # diferencia la calcula PostgreSQL (GeneratedField): se relee para devolverla al día
    renglon.refresh_from_db(fields=["diferencia"])
    _registrar_evento("renglon_capturado", conteo_id=conteo.pk, medicamento_id=medicamento.pk)
    return renglon


@transaction.atomic
def cerrar_conteo(*, conteo: ConteoFisico) -> ConteoFisico:
    """Cierra un conteo EN_PROCESO con la fecha y hora de cierre. Después ya no se modifica.

    Reglas: el conteo debe seguir EN_PROCESO según la base y tener al menos un renglón. No
    exige que las diferencias estén resueltas: el conteo es la evidencia de lo que se encontró,
    y los movimientos de TK-02, de cómo se resolvió (ADR-0015). No toca Existencias. Bloquea la
    fila del conteo antes de validar: 2 cierres simultáneos dan uno bien y un ConteoCerrado, y
    un cierre que llega durante una captura la espera y cuenta su renglón.

    Lanza: ConteoCerrado; ConteoSinRenglones.

    Ejemplo:
        cerrar_conteo(conteo=conteo_2)   # estado CERRADO y cerrado_en con la hora de la base
    """
    conteo = _bloquear_conteo(conteo)
    if conteo.estado == ConteoFisico.Estado.CERRADO:
        raise ConteoCerrado(conteo_id=conteo.pk)
    if not conteo.detalles.exists():
        raise ConteoSinRenglones()
    conteo.estado = ConteoFisico.Estado.CERRADO
    conteo.cerrado_en = Now()
    conteo.save(update_fields=["estado", "cerrado_en"])
    conteo.refresh_from_db(fields=["cerrado_en"])  # Now() es una expresión: se lee el valor
    _registrar_evento("conteo_cerrado", conteo_id=conteo.pk)
    return conteo
```

> **Por qué `iniciar_conteo` no bloquea nada:** no hay una fila que bloquear antes de que exista el conteo. La carrera de 2 inicios simultáneos la resuelve el índice único: el segundo `INSERT` espera a que el primero se confirme y entonces falla con `uq_conteo_en_proceso`, que el servicio traduce a `ConteoEnProceso`. Es el mismo patrón que `uq_movimiento_corrige` en `corregir` (TK-02).

> **Por qué se relee `diferencia`.** Es un `GeneratedField`: la calcula PostgreSQL. Al crear el renglón, Django la lee del `RETURNING` del `INSERT`, pero al actualizarlo no. `refresh_from_db(fields=["diferencia"])` cuesta una consulta y deja el renglón al día en los 2 casos. **Compruébalo** con `test_recapturar_*`: el código de esta guía nunca se ha ejecutado.

> **El formato de la cantidad lo cuida el formulario, no el servicio** (como en TK-02). `_validar_cantidad_fisica` acepta lo que acepta `Decimal`: `" 5 "`, `"1_0"` (lo lee como 10), `"1e2"` y dígitos de otros alfabetos. El campo de la captura de TK-07 debe aceptar solo dígitos ASCII y un punto con hasta 2 decimales, incluido el 0, como `CantidadField` de TK-04 (que exige más de 0). Está anotado en `pendientes.md`, sección TK-07, junto al pendiente de TK-05 que movería esas reglas al servicio para la V2.

### Paso 7. `selectors.py`: los renglones y la lista de conteos (≈ 45 min)

Las lecturas que usará la pantalla de TK-07 (punto de integración 12) viven aquí, fuera de las vistas (`CLAUDE.md`, "Una sola vía de escritura").

```python
"""Lecturas del conteo físico para las pantallas (TK-07) y la API V2 (readme, sección 3.3).

renglones_del_conteo es la consulta 2a más los pendientes; listar_conteos usa
ix_conteo_entidad_periodo. Ninguna escribe.
"""

from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Count, Exists, Q, QuerySet

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario.selectors import normalizar

from .models import ConteoFisico, DetalleConteo


@dataclass(frozen=True)
class Renglon:
    """Un renglón del conteo. Pendiente: sin cantidades (conteo a ciegas, HU-03)."""

    medicamento: Medicamento
    cantidad_fisica: Decimal | None = None
    cantidad_sistema: Decimal | None = None
    diferencia: Decimal | None = None

    @property
    def pendiente(self) -> bool:
        return self.cantidad_fisica is None


def _orden(renglon: Renglon) -> tuple:
    m = renglon.medicamento
    return (normalizar(m.nombre_comercial), m.concentracion, m.pk)


def renglones_del_conteo(*, conteo: ConteoFisico) -> list[Renglon]:
    """Los renglones capturados y, si el conteo sigue EN_PROCESO, los pendientes.

    Pendientes: los medicamentos con fila de saldo de la Entidad (incluidos los agotados, saldo
    0) que aún no tienen renglón. No llevan lo registrado: ni siquiera se lee (conteo a ciegas).
    Un conteo CERRADO muestra solo lo que se capturó: es la evidencia de lo que se encontró.
    Ordenados por nombre sin acentos, concentración e id. 2 consultas, sin N+1.

    El estado lo decide la base, no la instancia que recibe (revisión de TK-06, menor 3): la
    consulta de los pendientes lleva un Exists del conteo EN_PROCESO, así que una instancia leída
    antes de un cierre (el de otro usuario, por ejemplo) tampoco muestra pendientes. Usa solo
    conteo.pk y conteo.entidad_id, sin releer el conteo. Un conteo cerrado también hace 2
    consultas: la de los pendientes devuelve vacío.

    Ejemplo, con el mock:
        renglones_del_conteo(conteo=conteo_2)
        # Aspirina Protect 58/58/0, Losartán (pendiente), Omeprazol 58/59/-1,
        # Paracetamol 80/80/0, Tempra (pendiente)
    """
    capturados = [
        Renglon(
            medicamento=d.medicamento,
            cantidad_fisica=d.cantidad_fisica,
            cantidad_sistema=d.cantidad_sistema,
            diferencia=d.diferencia,
        )
        for d in DetalleConteo.objects.filter(conteo=conteo).select_related(
            "medicamento__presentacion"
        )
    ]
    en_proceso = Exists(
        ConteoFisico.objects.filter(pk=conteo.pk, estado=ConteoFisico.Estado.EN_PROCESO)
    )
    pendientes = [
        Renglon(medicamento=m)
        for m in Medicamento.objects.filter(en_proceso, existencias__entidad_id=conteo.entidad_id)
        .exclude(pk__in=[r.medicamento.pk for r in capturados])
        .select_related("presentacion")
    ]
    return sorted(capturados + pendientes, key=_orden)


def listar_conteos(
    *, entidad: Entidad | None = None, estado: str | None = None
) -> QuerySet[ConteoFisico]:
    """Conteos del período más reciente al más antiguo, filtrados por Entidad y estado.

    Cada conteo trae su Entidad con su Residente y su usuario (sin N+1), y 2 anotaciones:
    renglones (cuántos se capturaron) y con_diferencia (cuántos no cuadran). El -id desempata
    2 conteos con el mismo fin de período. Con entidad, PostgreSQL usa
    ix_conteo_entidad_periodo (entidad_id, periodo_fin DESC).

    Ejemplo, con el mock:
        listar_conteos()                        # conteo 2 (Hogar), conteo 1 (María)
        listar_conteos(estado="CERRADO")        # conteo 1
    """
    conteos = ConteoFisico.objects.select_related("entidad__residente", "usuario").annotate(
        renglones=Count("detalles"),
        con_diferencia=Count("detalles", filter=~Q(detalles__diferencia=0)),
    )
    if entidad is not None:
        conteos = conteos.filter(entidad=entidad)
    if estado:
        conteos = conteos.filter(estado=estado)
    return conteos.order_by("-periodo_fin", "-id")
```

> **El orden es el de la pantalla de Existencias:** `normalizar` (TK-03) quita acentos y mayúsculas, así "Losartán" queda entre "Aspirina" y "Omeprazol". Ordenar en Python está bien aquí: un conteo tiene a lo sumo unas decenas de renglones (~8 medicamentos por residente, sección 3.3).

### Paso 8. La prueba de integración (≈ 30 min)

Agrega el escenario 8 a `apps/inventario/tests/test_integracion.py` (sección 3.5) y descríbelo en [`integracion.md`](integracion.md). Cruza las capas que este ticket toca: servicio del conteo → base (*triggers* y columna generada) → servicio de TK-02 → pantalla de Existencias (TK-03) → conciliación.

```bash
dtest -m integracion -q     # los 8 escenarios en verde
```

### Paso 9. Verde, verificación y *pull request* (≈ 1 h)

```bash
dtest apps/conteos apps/accounts apps/inventario -q -m "not e2e"     # todo en verde
dtest -m lento apps/conteos -q                                       # los EXPLAIN
```

El rojo del paso 2 solo prueba que las funciones no existían. Comprueba además que las pruebas de bloqueo detectan el fallo: quita temporalmente el `select_for_update(no_key=True)` de `_bloquear_conteo` (deja `ConteoFisico.objects.get(pk=conteo.pk)`) y ejecuta:

```bash
dtest apps/conteos/tests/test_concurrencia.py -k "espera" -q
# Deben fallar los 2: Failed: nadie esperó en 'FOR NO KEY UPDATE'
```

Los 2 fallan en `esperar_a_que_espere("FOR NO KEY UPDATE")` con "nadie esperó": sin el bloqueo, el servicio no espera en esa sentencia sino en el `INSERT` del renglón (el `FOR SHARE` del *trigger*) o en ninguna. Vuelve a poner el bloqueo y confirma que pasan. Después ejecuta los comandos de la sección 5 y completa la lista de la sección 6.

---

## 3. Tests requeridos

Todos corren contra PostgreSQL real y **como `app_user`** (`como_app_user`, o `SET ROLE app_user` en cada hilo). Los datos son los del mock (sección 3.4): no inventes datos con Faker.

| Scenario de HU-03 o criterio de TK-06 | Test | Archivo |
|---|---|---|
| Iniciar un conteo | `test_iniciar_un_conteo` y `test_al_iniciar_los_pendientes_no_muestran_lo_registrado` | `test_services.py`, `test_selectors.py` |
| Un segundo conteo de la misma Entidad | `test_un_segundo_conteo_de_la_misma_entidad` y `test_el_mensaje_de_conteo_en_proceso` | `test_services.py` |
| Para iniciar otro hay que cerrar el abierto (regla de HU-03): un conteo cerrado no lo impide | `test_se_puede_iniciar_otro_conteo_tras_cerrar_el_anterior` | `test_services.py` |
| Período inválido | `test_periodo_invalido` y `test_un_periodo_de_un_dia_es_valido` | `test_services.py` |
| Contar a un residente egresado | `test_contar_a_un_residente_egresado` | `test_services.py` |
| Continuar un conteo en proceso y ver diferencias | `test_los_renglones_del_conteo_2` | `test_selectors.py` |
| Capturar un renglón que cuadra (y 18 contra 20 = −2, sección 2.6) | `test_capturar_un_renglon_que_cuadra` y `test_capturar_un_faltante` | `test_services.py` |
| Recapturar un renglón | `test_recapturar_un_renglon` y `test_recapturar_vuelve_a_tomar_la_foto` | `test_services.py` |
| Agregar un medicamento que no está registrado | `test_agregar_un_medicamento_que_no_esta_registrado` | `test_services.py` |
| Cantidad contada inválida | `test_cantidades_invalidas` y `test_cantidades_validas` | `test_services.py` |
| Cerrar el conteo (y las Existencias no cambian) | `test_cerrar_el_conteo` | `test_services.py` |
| Cerrar sin renglones | `test_cerrar_sin_renglones` | `test_services.py` |
| Consultar un conteo cerrado | `test_los_renglones_de_un_conteo_cerrado`, `test_un_conteo_cerrado_no_muestra_pendientes`, `test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes` y `test_un_conteo_cerrado_no_se_captura` | `test_selectors.py`, `test_services.py` |
| Lista de conteos | `test_la_lista_de_conteos` | `test_selectors.py` |
| Resolver una diferencia (el renglón conserva su foto) | `test_resolver_una_diferencia_no_cambia_el_renglon` y el escenario 8 de integración | `test_services.py`, `test_integracion.py` |
| Usuario de solo lectura (sus permisos) | `test_solo_lectura_solo_puede_ver` y `test_lectura_y_escritura_ve_agrega_y_cambia_pero_no_borra` | `accounts/tests/test_grupos.py` |
| `CONTEO_EN_PROCESO` en la base (Definición de terminado de HU-03) | `test_la_base_rechaza[segundo-en-proceso]` y `test_dos_inicios_en_paralelo_en_la_base` | `test_esquema.py` |
| 2 inicios, 2 cierres, captura y cierre simultáneos | `test_concurrencia.py` (sección 3.3) | `test_concurrencia.py` |
| El conteo nunca escribe en el inventario | `test_el_conteo_no_escribe_en_el_inventario` | `test_services.py` |
| `ix_detalle_con_diferencia` sirve para la consulta 2b | `test_la_consulta_2b_usa_ix_detalle_con_diferencia` (`lento`) | `test_esquema.py` |
| Los selectores usan sus índices (consulta 2a y lista por Entidad) | `test_los_renglones_usan_uq_detalle_conteo` y `test_listar_por_entidad_usa_su_indice` (`lento`) | `test_selectors.py` |
| La búsqueda del conteo abierto usa `uq_conteo_en_proceso` (ajuste 2 de la sección 0.4) | `test_buscar_el_conteo_abierto_usa_uq_conteo_en_proceso` (`lento`) | `test_services.py` |

Los escenarios que dependen de la pantalla (resaltar en rojo, los botones, "no hay opciones para editarlo", el `403` de *Solo lectura*) son de TK-07.

### 3.1 `apps/conteos/tests/test_services.py` (nuevo)

```python
"""Reglas de HU-03 sobre el dataset mock (readme, secciones 3.4 y 5), como app_user."""

from datetime import date
from decimal import Decimal

import pytest

from apps.conteos import services
from apps.conteos.exceptions import (
    CantidadInvalida,
    ConteoCerrado,
    ConteoEnProceso,
    ConteoSinRenglones,
    DatoInvalido,
)
from apps.conteos.models import ConteoFisico, DetalleConteo
from apps.entidades.models import Entidad
from apps.inventario import services as inventario
from apps.inventario.models import Existencia, Movimiento
from pruebas import ejecutar_sql

pytestmark = pytest.mark.usefixtures("como_app_user")

OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}


def foto_del_inventario() -> tuple[list, int]:
    """Los saldos y el número de Movimientos: el conteo no debe cambiar ninguno (ADR-0015)."""
    saldos = list(Existencia.objects.order_by("pk").values_list("pk", "saldo", "actualizado_en"))
    return saldos, Movimiento.objects.count()


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    """Después de cada test, todos los saldos cuadran con sus Movimientos (punto 8).

    Se lee como app_owner, como en TK-02: es una comprobación, no la aplicación.
    """
    yield
    filas = ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia", rol="app_owner")
    assert filas == [(0,)]


@pytest.fixture
def conteo_2():
    return ConteoFisico.objects.get(pk=2)


def renglon(conteo, medicamento) -> DetalleConteo:
    return DetalleConteo.objects.get(conteo=conteo, medicamento=medicamento)


# ---------- Iniciar ----------

def test_iniciar_un_conteo(demo):
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    conteo.refresh_from_db()
    assert conteo.estado == ConteoFisico.Estado.EN_PROCESO
    assert (conteo.periodo_inicio, conteo.periodo_fin) == (date(2026, 10, 1), date(2026, 10, 31))
    assert conteo.usuario == demo.operador
    assert conteo.cerrado_en is None
    assert not conteo.detalles.exists()          # los pendientes no se guardan


def test_un_segundo_conteo_de_la_misma_entidad(demo):
    antes = ConteoFisico.objects.count()
    with pytest.raises(ConteoEnProceso) as error:
        services.iniciar_conteo(usuario=demo.operador, entidad=demo.hogar, **OCTUBRE)
    assert str(error.value) == (
        "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro."
    )
    assert error.value.conteo_id == 2
    assert error.value.code == "CONTEO_EN_PROCESO"
    assert ConteoFisico.objects.count() == antes


def test_el_mensaje_de_conteo_en_proceso(demo):
    # De un Residente, con su nombre completo; y sin número, si el abierto ya no se encontró
    abierto = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    with pytest.raises(ConteoEnProceso) as error:
        services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    assert str(error.value) == (
        f"Ya hay un conteo en proceso de Carmen Torres Vega (conteo #{abierto.pk}). "
        "Ciérralo antes de iniciar otro."
    )
    assert str(ConteoEnProceso(conteo_id=None, entidad=demo.hogar)) == (
        "Ya hay un conteo en proceso del Hogar. Ciérralo antes de iniciar otro."
    )


def test_se_puede_iniciar_otro_conteo_tras_cerrar_el_anterior(demo):
    # María solo tiene el conteo 1, CERRADO: un conteo cerrado no impide iniciar otro
    nuevo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.maria, **OCTUBRE)
    assert nuevo.estado == ConteoFisico.Estado.EN_PROCESO
    # El Hogar, después de cerrar el conteo 2, también
    conteo_2 = ConteoFisico.objects.get(pk=2)
    for nombre, contadas in (("Losartán", 20), ("Tempra", 0)):
        services.capturar_renglon(conteo=conteo_2, medicamento=demo.med[nombre],
                                  cantidad_fisica=contadas)
    services.cerrar_conteo(conteo=conteo_2)
    otro = services.iniciar_conteo(usuario=demo.operador, entidad=demo.hogar, **OCTUBRE)
    assert otro.pk != 2


def test_periodo_invalido(demo):
    with pytest.raises(DatoInvalido) as error:
        services.iniciar_conteo(
            usuario=demo.operador, entidad=demo.carmen,
            periodo_inicio=date(2026, 10, 31), periodo_fin=date(2026, 10, 1),
        )
    assert error.value.campo == "periodo_fin"
    assert str(error.value) == "La fecha de fin no puede ser anterior a la de inicio."
    assert not ConteoFisico.objects.filter(entidad=demo.carmen).exists()


def test_un_periodo_de_un_dia_es_valido(demo):
    dia = date(2026, 10, 15)
    conteo = services.iniciar_conteo(
        usuario=demo.operador, entidad=demo.carmen, periodo_inicio=dia, periodo_fin=dia
    )
    assert conteo.pk is not None


def test_contar_a_un_residente_egresado(demo):
    ejecutar_sql("UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
                 "WHERE entidad_id = 102", rol="app_owner")   # preparación, como en TK-02
    jose = Entidad.objects.select_related("residente").get(pk=102)
    assert not jose.activa                       # control: de verdad egresó
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=jose, **OCTUBRE)
    assert conteo.estado == ConteoFisico.Estado.EN_PROCESO
    # Los pendientes (Cozaar, Donepezilo y Losartán) los prueba test_selectors.py


# ---------- Capturar y recapturar ----------

def test_capturar_un_renglon_que_cuadra(demo, conteo_2):
    r = services.capturar_renglon(
        conteo=conteo_2, medicamento=demo.med["Losartán"], cantidad_fisica="20"
    )
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (20, 20, 0)


def test_capturar_un_faltante(demo, conteo_2):
    # Sección 2.6: 18 contadas contra 20 registradas = −2
    r = services.capturar_renglon(
        conteo=conteo_2, medicamento=demo.med["Losartán"], cantidad_fisica="18"
    )
    assert r.diferencia == Decimal("-2")


def test_recapturar_un_renglon(demo, conteo_2):
    omeprazol = demo.med["Omeprazol"]
    assert renglon(conteo_2, omeprazol).diferencia == -1        # control: 58 contra 59
    r = services.capturar_renglon(conteo=conteo_2, medicamento=omeprazol, cantidad_fisica=59)
    assert (r.cantidad_fisica, r.cantidad_sistema, r.diferencia) == (59, 59, 0)
    assert DetalleConteo.objects.filter(conteo=conteo_2, medicamento=omeprazol).count() == 1


def test_recapturar_vuelve_a_tomar_la_foto(demo, conteo_2):
    # Entre la captura y la recaptura se registra una baja: la foto nueva es 58, no 59
    omeprazol = demo.med["Omeprazol"]
    inventario.dar_de_baja(usuario=demo.operador, origen=demo.hogar, medicamento=omeprazol,
                           cantidad=1, motivo=demo.motivo["MERMA"])
    r = services.capturar_renglon(conteo=conteo_2, medicamento=omeprazol, cantidad_fisica=58)
    assert (r.cantidad_sistema, r.diferencia) == (58, 0)


def test_agregar_un_medicamento_que_no_esta_registrado(demo):
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    r = services.capturar_renglon(
        conteo=conteo, medicamento=demo.med["Ventolin"], cantidad_fisica=2
    )
    assert (r.cantidad_sistema, r.diferencia) == (0, 2)        # sobrante
    # El conteo no ajusta: Carmen sigue sin fila de saldo de Ventolin
    assert not Existencia.objects.filter(entidad=demo.carmen,
                                         medicamento=demo.med["Ventolin"]).exists()


def test_no_se_agrega_un_medicamento_dado_de_baja(demo):
    # Hyzaar no tiene existencias en ninguna Entidad: tg_medicamento_baja deja darlo de baja
    ejecutar_sql("UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Hyzaar'",
                 rol="app_owner")
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    with pytest.raises(DatoInvalido) as error:
        services.capturar_renglon(conteo=conteo, medicamento=demo.med["Hyzaar"],
                                  cantidad_fisica=1)
    assert error.value.campo == "medicamento"


@pytest.mark.parametrize(
    ("cantidad", "mensaje"),
    [
        ("-1", "La cantidad debe ser 0 o mayor."),
        ("0.555", "La cantidad debe tener máximo 2 decimales."),
        ("abc", "La cantidad debe ser un número."),
        ("NaN", "La cantidad debe ser un número."),
        (1.5, "La cantidad debe ser un número."),        # float: nunca para cantidades
        (True, "La cantidad debe ser un número."),
        ("100000000", "La cantidad no puede pasar de 99999999.99 dosis."),
    ],
)
def test_cantidades_invalidas(demo, conteo_2, cantidad, mensaje):
    with pytest.raises(CantidadInvalida) as error:
        services.capturar_renglon(conteo=conteo_2, medicamento=demo.med["Losartán"],
                                  cantidad_fisica=cantidad)
    assert error.value.campo == "cantidad_fisica"
    assert str(error.value) == mensaje
    assert not DetalleConteo.objects.filter(conteo=conteo_2,
                                            medicamento=demo.med["Losartán"]).exists()


@pytest.mark.parametrize("cantidad", ["0.5", "0", 0, Decimal("12.25")])
def test_cantidades_validas(demo, conteo_2, cantidad):
    r = services.capturar_renglon(conteo=conteo_2, medicamento=demo.med["Losartán"],
                                  cantidad_fisica=cantidad)
    assert r.cantidad_fisica == Decimal(str(cantidad))


# ---------- Cerrar ----------

def test_cerrar_el_conteo(demo, conteo_2):
    antes = foto_del_inventario()
    ((inicio,),) = ejecutar_sql("SELECT now()")   # inicio de la transacción del test
    for nombre, contadas in (("Losartán", 20), ("Tempra", 0)):
        services.capturar_renglon(conteo=conteo_2, medicamento=demo.med[nombre],
                                  cantidad_fisica=contadas)
    cerrado = services.cerrar_conteo(conteo=conteo_2)
    assert cerrado.estado == ConteoFisico.Estado.CERRADO
    # La hora de cierre la pone la base, durante el test (no depende de la fecha del mock)
    assert cerrado.cerrado_en is not None and cerrado.cerrado_en >= inicio
    assert foto_del_inventario() == antes                # las Existencias del Hogar no cambian
    with pytest.raises(ConteoCerrado, match="El conteo #2 está cerrado"):
        services.capturar_renglon(conteo=conteo_2, medicamento=demo.med["Losartán"],
                                  cantidad_fisica=19)
    with pytest.raises(ConteoCerrado):
        services.cerrar_conteo(conteo=conteo_2)          # una instancia vieja: se relee


def test_cerrar_sin_renglones(demo):
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    with pytest.raises(ConteoSinRenglones) as error:
        services.cerrar_conteo(conteo=conteo)
    assert str(error.value) == "Captura al menos un medicamento antes de cerrar el conteo."
    conteo.refresh_from_db()
    assert conteo.estado == ConteoFisico.Estado.EN_PROCESO


def test_un_conteo_cerrado_no_se_captura(demo):
    # El conteo 1 de María: el servicio responde antes que el trigger (sin 500)
    with pytest.raises(ConteoCerrado):
        services.capturar_renglon(conteo=ConteoFisico.objects.get(pk=1),
                                  medicamento=demo.med["Metformina"], cantidad_fisica=2)
```

> **Implementado:** `test_cerrar_el_conteo` sustituye además `django.utils.timezone.now` por una fecha de 2000 durante el cierre (ajuste 4 de la sección 0.4), exige `"cerrado_en" = STATEMENT_TIMESTAMP()` en el `UPDATE` capturado (revisión de `410c1cb`, menor 1), y compara con una instancia leída antes del cierre, distinta de la que cambia el servicio.

Completa con los casos que faltan para cubrir cada rama de `services.py` y cumplir los criterios del ticket (la cobertura te dice cuáles). Cada uno, con su nombre de la tabla de la sección 3:

- **`test_resolver_una_diferencia_no_cambia_el_renglon`:** una baja de 1 Omeprazol del Hogar (`MERMA`, nota "Diferencia del conteo #2") deja el saldo en 58, y el renglón del conteo 2 sigue con 59 registradas y diferencia −1. Es el único test, junto con `test_recapturar_vuelve_a_tomar_la_foto`, que mueve Existencias: en los 2 la conciliación debe seguir vacía.
- **`test_el_conteo_no_escribe_en_el_inventario`:** inicia, captura 3 renglones y cierra un conteo de Carmen, y `foto_del_inventario()` es la misma antes y después. Además, con `monkeypatch` sobre `apps.inventario.services` (las 4 funciones públicas reemplazadas por una que falla), el mismo flujo termina sin llamarlas.
- **`test_capturar_con_una_instancia_vieja`:** una instancia de `ConteoFisico` leída antes de que otro cierre el conteo (`ejecutar_sql("UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = now() WHERE id = 2", rol="app_owner")`) recibe `ConteoCerrado`, no el error del *trigger*.
- **`test_fechas_que_no_son_de_calendario`:** `periodo_inicio=None`, `"2026-10-01"` o un `datetime` dan `DatoInvalido` con su campo.
- **`test_la_nota_se_recorta`:** `"  Corte quincenal  "` se guarda recortada, y `"   "`, como `NULL`.
- **`test_el_indice_unico_se_traduce_a_conteo_en_proceso`:** con `monkeypatch.setattr(services, "_conteo_en_proceso", ...)` que devuelve `None` la primera vez (simula la carrera), `iniciar_conteo` del Hogar llega al `INSERT`, choca con `uq_conteo_en_proceso` y lanza `ConteoEnProceso` con `conteo_id == 2`. Es la prueba determinista de la última barrera.
- **`test_otro_integrity_error_no_se_traduce`:** un `IntegrityError` de otra restricción se relanza tal cual (por ejemplo, con `monkeypatch` sobre `ConteoFisico.objects.create`).
- **`test_los_eventos_llevan_solo_identificadores`:** con `caplog` y `django_capture_on_commit_callbacks(execute=True)`, salen `conteo_iniciado`, `renglon_capturado` y `conteo_cerrado` con sus ids, y ningún registro contiene "Carmen" ni "Torres" (copia la forma de `eventos_registrados` de `inventario/tests/test_services.py`). Un conteo revertido no deja evento.

> El *fixture* `todo_cuadra_al_terminar` solo comprueba la conciliación, porque 2 tests mueven saldos a propósito (con el servicio de TK-02). Que el conteo no ajuste nada lo comparan explícitamente, con `foto_del_inventario()`, `test_cerrar_el_conteo` y `test_el_conteo_no_escribe_en_el_inventario`.

### 3.2 `apps/conteos/tests/test_selectors.py` (nuevo)

```python
"""Lecturas del conteo (TK-06) sobre el mock, como app_user."""

from datetime import date
from decimal import Decimal

import pytest

from apps.conteos import selectors, services
from apps.conteos.models import ConteoFisico
from apps.entidades.models import Entidad
from pruebas import ejecutar_sql

pytestmark = pytest.mark.usefixtures("como_app_user")


def resumen(renglones):
    """(nombre, contadas, registradas, diferencia) de cada renglón; None si está pendiente."""
    return [
        (r.medicamento.nombre_comercial, r.cantidad_fisica, r.cantidad_sistema, r.diferencia)
        for r in renglones
    ]


def test_al_iniciar_los_pendientes_no_muestran_lo_registrado(demo):
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen,
                                     periodo_inicio=date(2026, 10, 1),
                                     periodo_fin=date(2026, 10, 31))
    assert resumen(selectors.renglones_del_conteo(conteo=conteo)) == [
        ("Eutirox", None, None, None),
        ("Exelon", None, None, None),
        ("Paracetamol", None, None, None),
    ]
    assert all(r.pendiente for r in selectors.renglones_del_conteo(conteo=conteo))


def test_los_renglones_del_conteo_2(demo):
    renglones = selectors.renglones_del_conteo(conteo=ConteoFisico.objects.get(pk=2))
    assert resumen(renglones) == [
        ("Aspirina Protect", 58, 58, 0),
        ("Losartán", None, None, None),      # pendiente: sin lo registrado (a ciegas)
        ("Omeprazol", 58, 59, Decimal("-1")),
        ("Paracetamol", 80, 80, 0),
        ("Tempra", None, None, None),        # agotado (saldo 0): también se cuenta
    ]


def test_los_renglones_de_un_conteo_cerrado(demo):
    # El conteo 1 de María: solo lo capturado, aunque después haya cambiado su saldo
    assert resumen(selectors.renglones_del_conteo(conteo=ConteoFisico.objects.get(pk=1))) == [
        ("Atorvastatina", 0, 1, Decimal("-1")),
        ("Metformina", 2, 2, 0),
    ]


def test_un_conteo_cerrado_no_muestra_pendientes(demo):
    # El conteo 2 se cierra con Losartán y Tempra sin capturar: ya no son pendientes, porque
    # el conteo cerrado solo muestra lo que se encontró (sin la regla, saldrían los 5)
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    assert resumen(selectors.renglones_del_conteo(conteo=conteo)) == [
        ("Aspirina Protect", 58, 58, 0),
        ("Omeprazol", 58, 59, Decimal("-1")),
        ("Paracetamol", 80, 80, 0),
    ]


def test_los_pendientes_de_un_residente_egresado(demo):
    ejecutar_sql("UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
                 "WHERE entidad_id = 102", rol="app_owner")
    conteo = services.iniciar_conteo(usuario=demo.operador,
                                     entidad=Entidad.objects.get(pk=102),
                                     periodo_inicio=date(2026, 10, 1),
                                     periodo_fin=date(2026, 10, 31))
    nombres = [r.medicamento.nombre_comercial for r in selectors.renglones_del_conteo(conteo=conteo)]
    assert nombres == ["Cozaar", "Donepezilo", "Losartán"]


def test_los_renglones_sin_n_mas_1(demo, django_assert_num_queries):
    conteo = ConteoFisico.objects.get(pk=2)
    with django_assert_num_queries(2):       # capturados + pendientes
        renglones = selectors.renglones_del_conteo(conteo=conteo)
        [str(r.medicamento.presentacion) for r in renglones]


def test_la_lista_de_conteos(demo):
    assert [c.pk for c in selectors.listar_conteos()] == [2, 1]
    assert [c.pk for c in selectors.listar_conteos(entidad=demo.maria)] == [1]
    assert [c.pk for c in selectors.listar_conteos(estado="CERRADO")] == [1]
    assert [c.pk for c in selectors.listar_conteos(entidad=demo.hogar, estado="CERRADO")] == []
    conteo_2, conteo_1 = selectors.listar_conteos()
    assert (conteo_2.renglones, conteo_2.con_diferencia) == (3, 1)
    assert (conteo_1.renglones, conteo_1.con_diferencia) == (2, 1)
```

Completa con:
- **`test_la_lista_sin_n_mas_1`:** `django_assert_num_queries(1)` al recorrer la lista y leer `str(c.entidad)` y `c.usuario.username` de cada conteo.
- **`test_la_lista_desempata_por_id`:** 2 conteos con el mismo `periodo_fin` (uno de Carmen y uno de José Luis) salen del más nuevo al más viejo.
- **`test_listar_por_entidad_usa_su_indice`** (`@pytest.mark.lento`): con `SET LOCAL enable_seqscan = off`, `selectors.listar_conteos(entidad=demo.maria).explain()` contiene `ix_conteo_entidad_periodo`.
- **`test_los_renglones_usan_uq_detalle_conteo`** (`@pytest.mark.lento`, consulta 2a): captura con `CaptureQueriesContext` las consultas de `renglones_del_conteo` sobre el conteo 2, toma la de los capturados (la única cuyo primer `FROM` es `"detalle_conteo"`) y, con `SET LOCAL enable_seqscan = off`, su `EXPLAIN` contiene `uq_detalle_conteo`. Explica la consulta real del selector, no una copia (revisión de `410c1cb`, menor 2).
- **`test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes`:** una instancia del conteo 2 leída antes de que otro usuario lo cierre (con Losartán y Tempra sin capturar) da solo los 3 capturados: el estado lo decide la base (revisión de `410c1cb`, menor 3).

Los 2 de `EXPLAIN` (`test_listar_por_entidad_usa_su_indice` y `test_los_renglones_usan_uq_detalle_conteo`) usan la técnica de `inventario/tests/test_selectors.py` (TK-03), con su misma limitación: prueban que el índice sirve, no que el planificador lo elija con estas pocas filas.

### 3.3 `apps/conteos/tests/test_concurrencia.py` (nuevo)

Transacciones **reales** (`transaction=True`): cada hilo tiene su conexión y ve lo que los otros confirman. `serialized_rollback=True` repone el Hogar, los grupos y los motivos al terminar.

```python
"""Carreras del conteo (TK-06): inicios, cierres y una captura durante un cierre.

Las 2 pruebas "espera" son deterministas: otra conexión (psycopg, como app_user) tiene el
bloqueo y pg_stat_activity confirma que el servicio espera en el FOR NO KEY UPDATE del conteo.
Sin el bloqueo de _bloquear_conteo, fallan (guía, paso 9).
"""

import threading
import time
from datetime import date

import psycopg
import pytest
from django.db import connection

from apps.conteos import services
from apps.conteos.exceptions import ConteoCerrado
from apps.conteos.models import ConteoFisico
from pruebas import ejecutar_sql

pytestmark = pytest.mark.django_db(transaction=True, serialized_rollback=True)
TIEMPO_LIMITE = 20  # segundos: si un hilo se bloquea, el test falla en lugar de colgarse
OCTUBRE = {"periodo_inicio": date(2026, 10, 1), "periodo_fin": date(2026, 10, 31)}


def conectar_como_app_user() -> psycopg.Connection:
    """Una conexión propia de psycopg a la base de pruebas, como app_user.

    Copia de la de test_esquema.py (TK-01): un archivo de tests no importa de otro. Sin
    lock_timeout, porque aquí esta conexión es la que tiene el bloqueo, no la que espera.
    """
    ajustes = connection.settings_dict
    conexion = psycopg.connect(
        dbname=ajustes["NAME"],
        user=ajustes["USER"],
        password=ajustes["PASSWORD"],
        host=ajustes["HOST"] or None,
        port=ajustes["PORT"] or None,
        autocommit=False,
    )
    try:
        conexion.execute("SET ROLE app_user")
        conexion.commit()  # el SET se confirma: un rollback posterior no lo deshace
    except BaseException:
        conexion.close()
        raise
    return conexion


def en_hilo_como_app_user(funcion):
    """Ejecuta la función en la conexión del hilo, como app_user, y la cierra al final."""
    def envoltura(*args, **kwargs):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SET ROLE app_user")
            return funcion(*args, **kwargs)
        finally:
            connection.close()
    return envoltura


def en_paralelo(funcion, veces=2) -> list:
    """Lanza la función en varios hilos a la vez y devuelve lo que devolvió o lanzó cada uno."""
    barrera = threading.Barrier(veces)
    resultados = []

    @en_hilo_como_app_user
    def tarea():
        barrera.wait()
        try:
            resultados.append(funcion())
        except Exception as exc:  # noqa: BLE001 — se compara el tipo en el test
            resultados.append(exc)

    hilos = [threading.Thread(target=tarea) for _ in range(veces)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(TIEMPO_LIMITE)
    assert len(resultados) == veces, "un hilo no terminó"
    return resultados


def esperar_a_que_espere(texto_de_la_consulta: str) -> None:
    """Espera hasta que una sesión esté bloqueada en una consulta que contiene ese texto."""
    limite = time.monotonic() + 5
    while time.monotonic() < limite:
        ((esperando,),) = ejecutar_sql(
            "SELECT count(*) FROM pg_stat_activity "
            "WHERE wait_event_type = 'Lock' AND query ILIKE %s",
            [f"%{texto_de_la_consulta}%"],
        )
        if esperando:
            return
        time.sleep(0.05)
    pytest.fail(f"nadie esperó en {texto_de_la_consulta!r}")


def test_dos_inicios_simultaneos_de_la_misma_entidad(demo):
    resultados = en_paralelo(
        lambda: services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    )
    assert sorted(type(r).__name__ for r in resultados) == ["ConteoEnProceso", "ConteoFisico"]
    assert ConteoFisico.objects.filter(entidad=demo.carmen, estado="EN_PROCESO").count() == 1


def test_dos_cierres_simultaneos(demo):
    conteo = ConteoFisico.objects.get(pk=2)
    resultados = en_paralelo(lambda: services.cerrar_conteo(conteo=conteo))
    assert sorted(type(r).__name__ for r in resultados) == ["ConteoCerrado", "ConteoFisico"]


def test_la_captura_espera_al_cierre_y_recibe_conteo_cerrado(demo):
    cierre = conectar_como_app_user()
    resultado = []
    try:
        cierre.execute("UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = now() "
                       "WHERE id = 2")                       # cerrado, sin confirmar

        @en_hilo_como_app_user
        def capturar():
            try:
                resultado.append(services.capturar_renglon(
                    conteo=ConteoFisico.objects.get(pk=2),
                    medicamento=demo.med["Losartán"], cantidad_fisica=18))
            except Exception as exc:  # noqa: BLE001
                resultado.append(exc)

        hilo = threading.Thread(target=capturar)
        hilo.start()
        esperar_a_que_espere("FOR NO KEY UPDATE")
        cierre.commit()
        hilo.join(TIEMPO_LIMITE)
    finally:
        cierre.rollback()
        cierre.close()
    assert len(resultado) == 1 and isinstance(resultado[0], ConteoCerrado), resultado
```

Completa con **`test_el_cierre_de_un_conteo_vacio_espera_a_su_primer_renglon`**: un conteo nuevo de Carmen, sin renglones; otra conexión inserta su primer renglón sin confirmar (`INSERT INTO detalle_conteo ...`, que toma el `FOR SHARE` del *trigger*); en un hilo, `cerrar_conteo` espera (`esperar_a_que_espere("FOR NO KEY UPDATE")`); al confirmar el renglón, el cierre termina bien y el conteo queda `CERRADO` con 1 renglón. Sin el bloqueo del servicio, `exists()` no vería el renglón sin confirmar y lanzaría `ConteoSinRenglones`.

> **Por qué estas 2 pruebas y no solo las de hilos:** las de 2 hilos con `Barrier` pasan casi siempre aunque falte el bloqueo, porque dependen de quién llega primero. Las de "espera" fijan el orden con una conexión que tiene el bloqueo, y `pg_stat_activity` confirma dónde espera el servicio. Es la lección de las revisiones de TK-02.

### 3.4 `apps/conteos/tests/test_esquema.py` (se agregan)

1. **Un caso más en `CASOS`** (`test_la_base_rechaza`): un segundo conteo `EN_PROCESO` del Hogar (id 1).

   ```python
       # Un solo conteo EN_PROCESO por Entidad (TK-06): el Hogar ya tiene el conteo 2
       pytest.param(
           *insertar_conteo(entidad_id=1), "uq_conteo_en_proceso", id="segundo-en-proceso"
       ),
   ```

2. **Su control,** `test_un_conteo_cerrado_no_cuenta_para_uq_conteo_en_proceso`: un conteo del Hogar insertado ya `CERRADO` (`insertar_conteo(entidad_id=1, estado="CERRADO", cerrado_en=...)`) sí se guarda. Así, el rechazo de arriba se debe al estado, no a la Entidad.
3. **El índice con su definición,** en `test_los_indices_de_los_conteos`:

   ```python
       metodo, columnas, incluye, predicado = partes_del_indice(
           "conteo_fisico", "uq_conteo_en_proceso"
       )
       assert (metodo, columnas, incluye) == ("btree", "entidad_id", None)
       # PostgreSQL lo escribe ((estado)::text = 'EN_PROCESO'::text); sin paréntesis ni casts:
       assert predicado.replace("::text", "") == "estado = 'EN_PROCESO'", predicado
       assert ejecutar_sql(
           "SELECT indisunique FROM pg_index WHERE indexrelid = 'uq_conteo_en_proceso'::regclass"
       ) == [(True,)]
   ```

4. **`test_sin_indices_duplicados_sobre_las_fk[conteo-entidad]`** pasa a esperar `{"ix_conteo_entidad_periodo", "uq_conteo_en_proceso"}` (paso 4).
5. **`test_dos_inicios_en_paralelo_en_la_base`** (`transaction=True, serialized_rollback=True`, con `dos_conexiones`): la primera inserta un conteo `EN_PROCESO` de José Luis sin confirmar; la segunda inserta otro y espera (`LockNotAvailable` por el `lock_timeout`); al confirmar la primera, el mismo `INSERT` de la segunda falla con `UniqueViolation` (`uq_conteo_en_proceso`). Es el lado de la base que pide el pendiente.
6. **`test_la_consulta_2b_usa_ix_detalle_con_diferencia`** (`@pytest.mark.lento`): dentro de la transacción del test, como `app_owner`, `DROP INDEX ix_detalle_medicamento_conteo` (se revierte solo al terminar el test: el DDL de PostgreSQL es transaccional), `SET LOCAL enable_seqscan = off`, `SET LOCAL enable_nestloop = off` (sin él, el planificador podría llegar a `detalle_conteo` por `uq_detalle_conteo` desde cada conteo) y `EXPLAIN` de la consulta 2b **completa** (el `JOIN` a `conteo_fisico` y el `ORDER BY c.periodo_fin DESC`), escrita de 2 formas. Las 2 deben mostrar `ix_detalle_con_diferencia`:
   - la del ORM: `DetalleConteo.objects.filter(medicamento_id=5).exclude(diferencia=0).select_related("conteo").order_by("-conteo__periodo_fin").explain()`, que Django escribe `NOT ("detalle_conteo"."diferencia" = 0)`; `explain()` corre en la misma conexión y transacción, así que ve el `DROP` y el `SET LOCAL`;
   - la de la sección 3.3, literal (`d.diferencia <> 0`), con `ejecutar_sql("EXPLAIN SELECT c.id, ... ORDER BY c.periodo_fin DESC", [5])`.

   > **Qué prueba y qué no.** Prueba lo que pide el pendiente: que el predicado del índice parcial se empareja con las 2 formas de escribir la condición, así que el índice **sirve** para la consulta 2b. **No** prueba que el planificador lo elija en producción: `ix_detalle_medicamento_conteo` también cubre la consulta (empieza por `medicamento_id` e incluye `diferencia`), y con él presente el planificador puede preferirlo. Por eso el test lo quita. Elegir entre los 2 con datos reales queda para quien use la consulta (V2, `GET /conteos`).

### 3.5 Otros archivos (se modifican)

**`apps/accounts/tests/test_grupos.py`:**

```python
# TK-06 (conteos/0006_permisos_grupos) suma los permisos de conteos
CONTEOS_SOLO_LECTURA = {("conteos", "view_conteofisico"), ("conteos", "view_detalleconteo")}
CONTEOS_LECTURA_Y_ESCRITURA = CONTEOS_SOLO_LECTURA | {
    ("conteos", "add_conteofisico"),
    ("conteos", "change_conteofisico"),
    ("conteos", "add_detalleconteo"),
    ("conteos", "change_detalleconteo"),
}
```

- `test_solo_lectura_solo_puede_ver`: los 10 `view_` (se suman `view_conteofisico` y `view_detalleconteo`), y `permisos_con_app("Solo lectura") == esperados(["view"]) | INVENTARIO_SOLO_LECTURA | CONTEOS_SOLO_LECTURA`.
- `test_lectura_y_escritura_ve_agrega_y_cambia_pero_no_borra`: `len(permisos) == 25` y la unión con `CONTEOS_LECTURA_Y_ESCRITURA`. Sigue sin ningún `delete_`. Su última aserción, la de las apps de los permisos (líneas 121-127), pasa a `{"catalogo", "conteos", "entidades", "inventario"}`, con su comentario.
- El *docstring* del archivo dice desde cuándo y por qué cambian las cuentas.

**`apps/accounts/tests/test_admin_usuarios.py`:** el control de la línea 227 pasa de 8 a 10 permisos, y los comentarios de las líneas 225 y 241 ("sus 8 permisos") dicen "sus 10 permisos: los 5 de HB-08, los 3 de TK-01 y los 2 de TK-06".

**`apps/inventario/tests/test_integracion.py`:** el escenario 8.

```python
def test_una_diferencia_del_conteo_se_resuelve_con_una_baja(cliente, demo):
    # Scenario: Del conteo a la baja que resuelve su diferencia (integración, TK-06)
    from apps.conteos import services as conteos   # dentro del test: ver el paso 2
    from apps.conteos.models import ConteoFisico, DetalleConteo

    hogar, losartan = demo.hogar.pk, demo.med["Losartán"]
    conteo = ConteoFisico.objects.get(pk=2)
    conteos.capturar_renglon(conteo=conteo, medicamento=losartan, cantidad_fisica=18)
    conteos.cerrar_conteo(conteo=conteo)
    assert (hogar, "Losartán", 20) in pantalla(cliente, entidad=hogar)   # el conteo no ajusta

    services.dar_de_baja(usuario=demo.operador, origen=demo.hogar, medicamento=losartan,
                         cantidad=2, motivo=demo.motivo["MERMA"],
                         nota="Diferencia del conteo #2")
    assert (hogar, "Losartán", 18) in pantalla(cliente, entidad=hogar)
    r = DetalleConteo.objects.get(conteo_id=2, medicamento=losartan)
    assert (r.cantidad_sistema, r.diferencia) == (20, -2)               # la evidencia queda
    # todo_cuadra_al_terminar comprueba la conciliación (punto de integración 8)
```

---

## 4. Criterios de calidad

| Criterio | Cómo se comprueba |
|---|---|
| Solo `conteos/services.py` escribe en `conteo_fisico` y `detalle_conteo`, y nunca en `existencia` ni `movimiento` | Comando 4 de la sección 5 y `test_el_conteo_no_escribe_en_el_inventario` |
| El servicio valida antes que la base: ningún escenario de HU-03 llega al *trigger* ni a `uq_conteo_en_proceso` (sin `500`) | Cada excepción tiene su test; las de carrera, el suyo determinista |
| Un solo bloqueo (la fila del conteo, `select_for_update(no_key=True)`), antes de leer el estado; ningún `select_for_update` sobre `Movimiento` ni sobre `Existencia` en `conteos` | Comando 4; pruebas "espera" de `test_concurrencia.py`, que fallan sin el bloqueo (paso 9) |
| La foto sale de `existencia.saldo` (0 sin fila), no de sumar Movimientos | Revisión del PR; `test_recapturar_vuelve_a_tomar_la_foto` |
| Conteo a ciegas: un pendiente no lleva lo registrado | `test_los_renglones_del_conteo_2` (los `None`) |
| Cantidades siempre `Decimal`, nunca `float` | `test_cantidades_invalidas` (`1.5`); revisión del PR |
| Funciones públicas con argumentos solo por nombre (`*`), *type hints* y *docstring* con reglas, excepciones y ejemplo | Revisión del PR (criterio de backend, sección 6) |
| Cada excepción con su `code` de la sección 4.4 y su mensaje literal de HU-03 | `test_services.py` compara `str(error.value)` completo |
| Registro de eventos solo con identificadores y al confirmar la transacción | `test_los_eventos_llevan_solo_identificadores` |
| Migraciones reversibles; `sqlmigrate` revisado; nombres exactos de la sección 3.3 | Comandos 5 y 6 de la sección 5 |
| Sin N+1 en los selectores | `test_los_renglones_sin_n_mas_1` y `test_la_lista_sin_n_mas_1` |
| Cobertura ≥ 90 % en `services.py` y en `selectors.py` de `conteos`, cada uno por separado, y 100 % de ramas en `exceptions.py` | Comando 3 de la sección 5 (un umbral por archivo) |
| Tests de concurrencia deterministas: pasan 20 veces seguidas | Comando 7 de la sección 5 |

---

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad del código (lo mismo que el job lint del CI)
python scripts/verificar.py

# 2. Todos los tests sin los e2e, y los lento del ticket
dtest -q -m "not e2e"
dtest -m lento apps/conteos -q

# 3. Cobertura del ticket, un umbral por archivo (--cov-fail-under mide el total de lo que se
#    pide en --cov, así que se pide un módulo a la vez), y la del CI (≥ 80 % en apps/)
dtest apps/conteos --cov=apps.conteos.services --cov-branch --cov-report=term-missing --cov-fail-under=90
dtest apps/conteos --cov=apps.conteos.selectors --cov-branch --cov-report=term-missing --cov-fail-under=90
dtest apps/conteos --cov=apps.conteos.exceptions --cov-branch --cov-report=term-missing --cov-fail-under=100
dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80

# 4. Una sola vía de escritura y ningún bloqueo de más
git grep -nE "(ConteoFisico|DetalleConteo)\.objects\.(create|bulk_create|update|get_or_create|update_or_create)" \
    -- 'app/apps' ':!*/tests/*' ':!*/migrations/*'
# Solo app/apps/conteos/services.py
git grep -nE "Existencia\.objects\.(create|bulk_create|update)|select_for_update|inventario import services|inventario\.services" \
    -- app/apps/conteos ':!*/tests/*'
# Solo la línea de _bloquear_conteo (select_for_update(no_key=True))

# 5. Migraciones: sin pendientes, el SQL del índice y la vuelta atrás
dj makemigrations --check --dry-run          # No changes detected
dj sqlmigrate conteos 0007                   # CREATE UNIQUE INDEX "uq_conteo_en_proceso" ...
./scripts/migrate.sh conteos 0005 && ./scripts/migrate.sh

# 6. El índice y los permisos en la base de desarrollo
dpsql -c "\d conteo_fisico"                  # "uq_conteo_en_proceso" UNIQUE, btree (entidad_id) WHERE ...
dj shell -c "
from django.contrib.auth.models import Group
for g in Group.objects.order_by('name'):
    print(g.name, g.permissions.count(), sorted(p.codename for p in g.permissions.filter(content_type__app_label='conteos')))
"
# Lectura y escritura 25 ['add_conteofisico', 'add_detalleconteo', 'change_conteofisico', 'change_detalleconteo', 'view_conteofisico', 'view_detalleconteo']
# Solo lectura 10 ['view_conteofisico', 'view_detalleconteo']

# 7. Los tests de concurrencia no son intermitentes
for i in $(seq 1 20); do dtest apps/conteos/tests/test_concurrencia.py -q -p no:randomly || break; done

# 8. La prueba de integración
dtest -m integracion -q                      # 8 escenarios en verde
```

**Prueba manual** (paso 6 del guion de demo, sección 3.4, sin pantallas todavía). Corre dentro de una transacción que se revierte, como en TK-02, así no hace falta borrar tu base local:

```bash
dj shell
```

```python
>>> from django.db import connection, transaction
>>> from apps.conteos import services, selectors
>>> from apps.conteos.models import ConteoFisico
>>> from apps.catalogo.models import Medicamento
>>> with transaction.atomic():
...     connection.cursor().execute("SET LOCAL ROLE app_user")
...     c2 = ConteoFisico.objects.get(pk=2)
...     for m, n in (("Losartán", 18), ("Tempra", 0)):
...         r = services.capturar_renglon(conteo=c2, medicamento=Medicamento.objects.get(nombre_comercial=m), cantidad_fisica=n)
...         print(m, r.cantidad_fisica, r.cantidad_sistema, r.diferencia)
...     c2 = services.cerrar_conteo(conteo=c2)   # la instancia al día, para el selector
...     print(c2.estado)
...     print([(x.medicamento.nombre_comercial, x.diferencia) for x in selectors.renglones_del_conteo(conteo=c2)])
...     transaction.set_rollback(True)
...
Losartán 18 20.00 -2.00
Tempra 0 0.00 0.00
CERRADO
[('Aspirina Protect', Decimal('0.00')), ('Losartán', Decimal('-2.00')), ('Omeprazol', Decimal('-1.00')), ('Paracetamol', Decimal('0.00')), ('Tempra', Decimal('0.00'))]
```

---

## 6. Lista para el *pull request*

- [ ] Todos los comandos de la sección 5 dan el resultado esperado.
- [ ] Todos los criterios de aceptación del ticket (readme, sección 6, Ticket 6) están marcados.
- [ ] La definición de hecho común y la del ticket se cumplen.
- [ ] La descripción del PR incluye la salida de la cobertura y explica en 2 líneas por qué el conteo no puede provocar un *deadlock* (un solo bloqueo, la fila del conteo) ni ajustar Existencias.
- [ ] El PR avisa a TK-07 de los puntos de integración 12 y 18 (firmas, excepciones, `Renglon` y permisos, incluido `change_detalleconteo` para recapturar).
- [ ] Los pendientes de TK-06 de `pendientes.md` atendidos y quitados; los que deja, con su destino.

## 7. Si te bloqueas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `InternalError: El conteo 2 está cerrado` en un test del servicio | El servicio no bloqueó ni releyó el conteo antes de mirar su estado | `_bloquear_conteo` al principio de `capturar_renglon` y `cerrar_conteo`, y usa la instancia que devuelve |
| `permission denied for table conteo_fisico` con `select_for_update` | El test corre con un rol sin `UPDATE` sobre la tabla | `app_user` sí lo tiene (HB-03): revisa que no hayas revocado nada y que el test use `como_app_user` |
| `TransactionManagementError: select_for_update cannot be used outside of a transaction` | Llamaste a `_bloquear_conteo` desde una función sin `@transaction.atomic` | Agrega el decorador a la función pública |
| `r.diferencia` no cambia al recapturar | `GeneratedField`: Django no la relee al actualizar | `renglon.refresh_from_db(fields=["diferencia"])` (paso 6) |
| `cerrado_en` es un objeto `Now` | Asignaste una expresión y no releíste | `conteo.refresh_from_db(fields=["cerrado_en"])` |
| `IntegrityError ... uq_conteo_en_proceso` sale del servicio | El `create` no está en un *savepoint*, o el nombre de la restricción no coincide | `with transaction.atomic():` alrededor del `create`, y compara con `exc.__cause__.diag.constraint_name` |
| `test_sin_indices_duplicados_sobre_las_fk[conteo-entidad]` falla después del paso 4 | El test esperaba solo `ix_conteo_entidad_periodo` | Es parte del cambio: el test y la spec pasan a esperar también `uq_conteo_en_proceso` |
| Los tests de `accounts` fallan con 10/25, o con `{"catalogo", "entidades", "inventario"}` | No actualizaste los conjuntos exactos o la aserción de las apps de los permisos | Paso 3: la tabla de lo que cambia, el `git grep` y la spec de `accounts` |
| `renglones_del_conteo` muestra pendientes en un conteo ya cerrado | La consulta de los pendientes no filtra por el estado del conteo en la base | El `Exists` del conteo `EN_PROCESO` en esa consulta (paso 7; revisión de `410c1cb`, menor 3) |
| Un test de concurrencia se queda colgado | Un hilo espera un bloqueo que nadie suelta (la conexión de psycopg no se confirmó ni se revirtió) | El `finally` con `rollback()` y `close()`; `TIEMPO_LIMITE` hace que falle en vez de colgarse |
| `esperar_a_que_espere` falla con "nadie esperó" | El servicio no esperó en el `FOR NO KEY UPDATE`: falta el bloqueo, o espera en otra sentencia (el `INSERT` del *trigger*) | Revisa `_bloquear_conteo`; con `SELECT query, wait_event_type FROM pg_stat_activity` ves dónde espera |
| Después de un test de concurrencia, otros fallan con "Falta la entidad HOGAR" | Falta `serialized_rollback=True` | Usa el `pytestmark` de la sección 3.3 |
| El escenario de integración tumba los otros 7 en el rojo | Importaste `apps.conteos.services` arriba del archivo | Impórtalo dentro de la función de test (paso 2) |
