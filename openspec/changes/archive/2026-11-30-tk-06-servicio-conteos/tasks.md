# Tasks

## 1. Requisitos previos (guía, pasos 0.2 y 1)

- [x] 1.1 Comprobar que TK-01 a TK-04 están en la rama y que los *fixtures* existen. Verificar con `dj showmigrations conteos` (hasta `0005_detalle_conteo_bloqueo`) y `dtest apps/conteos apps/accounts -q` en verde.

## 2. Tests en rojo (mock-first; guía, pasos 2 y 3)

- [x] 2.1 Escribir con `test-writer` `apps/conteos/tests/test_services.py`, un test por Scenario de los requisitos "Iniciar un conteo", "Un solo conteo en proceso por Entidad", "Capturar un renglón con la foto del saldo", "Cerrar un conteo", "El conteo no ajusta Existencias" y "Eventos del conteo solo con identificadores" de `specs/conteos/spec.md`, como `app_user` y con el mock; incluido el `EXPLAIN` `lento` de la búsqueda del conteo abierto (design, decisión 4) y la hora de cierre con `timezone.now` sustituido (decisión 5). Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.2 Escribir `apps/conteos/tests/test_selectors.py` (requisitos "Renglones del conteo a ciegas" y "Lista de conteos", con sus 2 `EXPLAIN` `lento`) y `apps/conteos/tests/test_concurrencia.py` (requisitos "Cierre y captura simultáneos del servicio" y los 2 inicios simultáneos), con `transaction=True, serialized_rollback=True` y hilos como `app_user`. Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.3 Ampliar `apps/conteos/tests/test_esquema.py` (`segundo-en-proceso`, su control, la definición de `uq_conteo_en_proceso`, la lista de índices sobre `entidad_id`, las 2 inserciones en paralelo y el `EXPLAIN` `lento` de la 2b con `enable_nestloop = off`), `apps/accounts/tests/test_grupos.py` y `test_admin_usuarios.py` (10 y 25 permisos, la app `conteos`) y `apps/inventario/tests/test_integracion.py` (escenario 8, con el import dentro del test). Verificar con `python scripts/verificar.py --corregir`.
- [x] 2.4 Rojo, archivo por archivo: `test_services.py`, `test_selectors.py` y `test_concurrencia.py` fallan con `ImportError` de `apps.conteos.services`/`selectors`/`exceptions`; en `test_esquema.py` fallan solo los nuevos de `uq_conteo_en_proceso` y `[conteo-entidad]`; en `accounts`, los 3 de los conjuntos de permisos; en la integración, solo el escenario 8. Nacen en verde `test_un_conteo_cerrado_no_cuenta_para_uq_conteo_en_proceso` y `test_la_consulta_2b_usa_ix_detalle_con_diferencia`. Congelar los tests por su huella (`sha256sum`).

## 3. Permisos de los grupos (guía, paso 3)

- [x] 3.1 Crear `apps/conteos/migrations/0006_permisos_grupos.py` (`RunPython` reversible; depende de `conteos/0005` y `accounts/0003_grupos`). Verificar con `./scripts/migrate.sh && dtest apps/accounts -q` en verde.

## 4. Índice único parcial (guía, paso 4)

- [x] 4.1 Agregar `uq_conteo_en_proceso` a `ConteoFisico.Meta.constraints` y generar `0007_conteo_en_proceso.py`. Verificar con `dj sqlmigrate conteos 0007` (`CREATE UNIQUE INDEX "uq_conteo_en_proceso" ON "conteo_fisico" ("entidad_id") WHERE "estado" = 'EN_PROCESO'`), `./scripts/migrate.sh` y `dtest apps/conteos/tests/test_esquema.py -q` en verde.

## 5. Excepciones (guía, paso 5)

- [x] 5.1 Crear `apps/conteos/exceptions.py` con `ErrorConteo`, `DatoInvalido`, `CantidadInvalida`, `ConteoEnProceso`, `ConteoCerrado` y `ConteoSinRenglones`. Verificar con `dtest apps/conteos/tests/test_services.py -q`: falla solo por `services`.

## 6. Servicio (guía, paso 6)

- [x] 6.1 Crear `apps/conteos/services.py` completo de una vez (design, decisión 10), con `iniciar_conteo`, `capturar_renglon` y `cerrar_conteo`. Verificar por filas de la tabla del paso 2 de la guía y al final con `dtest apps/conteos/tests/test_services.py apps/conteos/tests/test_concurrencia.py -q` en verde.

## 7. Selectores (guía, paso 7)

- [x] 7.1 Crear `apps/conteos/selectors.py` con `Renglon`, `renglones_del_conteo` y `listar_conteos`. Verificar con `dtest apps/conteos/tests/test_selectors.py -q` en verde.

## 8. Prueba de integración (guía, paso 8)

- [x] 8.1 Comprobar que el escenario 8 de `docs/tickets/integracion.md` coincide con el test. Verificar con `dtest -m integracion -q`: los 8 escenarios en verde.

## 9. Verde y cierre (guía, paso 9 y sección 5)

- [x] 9.1 Verde completo con la huella intacta: `sha256sum -c`, `dtest -q -m "not e2e"`, `dtest -m lento apps/conteos -q` y `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`.
- [x] 9.2 Las pruebas de espera detectan el fallo: sin `select_for_update(no_key=True)` en `_bloquear_conteo`, `dtest apps/conteos/tests/test_concurrencia.py -k espera -q` falla con "nadie esperó en 'FOR NO KEY UPDATE'"; con el bloqueo, pasa.
- [x] 9.3 Sección 5 de la guía: `python scripts/verificar.py`; cobertura ≥ 90 % en `services.py` y en `selectors.py` y 100 % de ramas en `exceptions.py` (un comando por archivo); los 2 `git grep` del comando 4; `dj makemigrations --check --dry-run`; `./scripts/migrate.sh conteos 0005 && ./scripts/migrate.sh`; `\d conteo_fisico` y los permisos de los grupos (25 y 10); 20 corridas seguidas de `test_concurrencia.py`; la prueba manual con `dj shell`.
- [x] 9.4 Documentación: casillas de la ficha de TK-06 en `readme.md`, `CLAUDE.md` (estado del repositorio), la guía de TK-06 (diferencias con lo implementado y los 6 ajustes resueltos) y `docs/tickets/pendientes.md` (quitar los de TK-06; los que deje, con su destino). `python .claude/hooks/bloquear_secretos.py --escanear-repo` con 0 hallazgos.
- [x] 9.5 Ajuste fuera del plan, aprobado por el usuario (design, decisión 11): `test_los_movimientos_de_un_periodo_usan_indice` (TK-01) quita dentro de su transacción `ix_movimiento_med_fecha` y `brin_movimiento_fecha`. Verificar con `dtest -q -m lento` (antes, `entradas-de-maria` fallaba siempre) y con el test solo y después de un test que carga el mock.

## Workflow follow-up

- Ejecutar `/openspec-verify-change tk-06-servicio-conteos` y `/openspec-archive-change tk-06-servicio-conteos`, sincronizando las specs.
- Commit y push solo cuando el usuario los pida (`/commit` y `/push`). El PR lleva la salida de la cobertura, 2 líneas sobre por qué el conteo no provoca *deadlocks* ni ajusta Existencias, y el aviso a TK-07 de los puntos de integración 12 y 18.
