# Tasks

`<venv>` es un entorno virtual fuera del repositorio con `pytest==9.2.0` y `ruff==0.17.5` (las versiones de `app/requirements-dev.txt`). Los comandos corren desde Git Bash, en la raíz, con los contenedores levantados.

## 1. Tests en rojo (paso 1 de la guía)

- [x] 1.1 `tests/test_respaldos.py`: los 13 tests de la sección 3.1 de la guía. Verifica: `<venv>/python -m pytest tests/test_respaldos.py -v -rs -p no:cacheprovider` → 13 failed, cada uno porque el script no existe
- [x] 1.2 `tests/test_candado.py`: los 6 casos de la sección 3.2, más el `.env` en CRLF con el Hogar de la demo y `make -n reset` / `make -n mock` con el candado primero. Verifica: `... tests/test_candado.py` → failed (no existe el *target* `candado`)
- [x] 1.3 `tests/test_makefile.py`: `make help` con 22 comandos, `.env.example`, `migrate.sh` (espacios, CRLF y entorno), precedencia del entorno en `make test`, `make -p`, `make -n format`, reenvío de `-e DB_PASSWORD` en `web`, la omisión solo en Windows y el *docstring*. Verifica: `... tests/test_makefile.py` → los nuevos en rojo por su motivo; los de `.env.example` y el reenvío, en verde (regresión)
- [x] 1.4 `tests/test_verificar.py`: ShellCheck detecta `SC2086`, un script limpio pasa y `SCRIPTS_SHELL` cubre los 5 scripts. Verifica: `... tests/test_verificar.py` → rojo por `AttributeError`
- [x] 1.5 `tests/test_compose.py`: `NGINX_IP` con y sin valor. Verifica: `... tests/test_compose.py` → con valor, rojo (sin `host_ip`); sin valor, verde (regresión)
- [x] 1.6 `python scripts/verificar.py --herramientas --corregir` sobre los tests, y huella `sha256sum` de los 5 archivos

## 2. El respaldo (paso 2)

- [x] 2.1 `scripts/leer_env.sh` (el entorno manda, sin `\r`) y `scripts/backup_db.sh`, con permiso de ejecución en Git. Verifica: `... tests/test_respaldos.py -k "not ensayo and not restaura"` → 8 passed

## 3. La restauración (paso 3)

- [x] 3.1 `scripts/restore_db.sh`, con permiso de ejecución en Git. Verifica: `... tests/test_respaldos.py` → 13 passed

## 4. Cron, Makefile, migrate.sh, ShellCheck, compose y CI (paso 4)

- [x] 4.1 `scripts/hogar.cron` (02:30, LF, salto de línea final)
- [x] 4.2 `Makefile`: lectura de las 4 variables sin `-include .env`, candado, `backup`, `restore`, `restore-ensayo`, `candado`, `make format` sin `|| true` y comentario de la regla única. Verifica: `... tests/test_candado.py tests/test_makefile.py` → passed
- [x] 4.3 `scripts/migrate.sh` con `leer_env`. Verifica: `... tests/test_makefile.py -k migrate` → passed
- [x] 4.4 ShellCheck en `scripts/verificar.py --herramientas`. Verifica: `... tests/test_verificar.py` → passed y `python scripts/verificar.py --herramientas` sin avisos
- [x] 4.5 `docker-compose.yml` con `NGINX_IP`. Verifica: `... tests/test_compose.py` → passed
- [x] 4.6 El *job* `respaldos` en `.github/workflows/ci.yml` (salida `hay_respaldos` en `detectar`)

## 5. Sin VPS (paso 5)

- [x] 5.1 `prod.py`, `.env.example` (con `RESPALDO_*` y `NGINX_IP` comentadas), `docker-compose.yml` y las guías de HB-02 y HB-04. Verifica: el `git grep` del paso 5 de la guía

## 6. Cierre: ensayo completo y definición de hecho (paso 6 y sección 5)

- [x] 6.1 Huella intacta: `sha256sum -c` de los tests congelados
- [x] 6.2 `<venv>/python -m pytest tests -q -p no:cacheprovider` → todos pasan; `python scripts/verificar.py --herramientas` y `python scripts/verificar.py` sin errores
- [x] 6.3 `RESPALDOS_EXIGIR=1` con `db` detenido → la recolección falla con su mensaje, sin omitidos
- [x] 6.4 Los 5 puntos del paso 6 de la guía (incluye `make reset` y la vuelta atrás, que borran la base local), con su salida para el PR
- [x] 6.5 `make candado` con los casos del paso 4, y `docker compose config` / `ps` con y sin `NGINX_IP`
- [x] 6.6 La suite de la aplicación: `make test-ci` (no cambia `app/` salvo el *docstring* de `prod.py`)
- [x] 6.7 Documentación: guía de HB-10 (decisiones 4 y 5, sección 0.5, código de referencia si cambió, paso 15 con `NGINX_IP`), readme (22 comandos, `NGINX_IP`), `CLAUDE.md` (estado y 22 comandos), `pendientes.md`, y `python .claude/hooks/bloquear_secretos.py --escanear-repo`

## 7. Ajustes de la revisión adversarial de `2b43a6e`

- [x] 7.1 Tests en rojo: `test_makefile.py` (`clave-duplicada` → la última, `migrate.sh` con la contraseña en su entorno y una clave repetida), `test_candado.py` (nombre repetido, `.env` ilegible, `RESPALDOS_EXIGIR`), `test_respaldos.py` (`RESPALDO_DIAS` inválida, `RESPALDO_SIN_DISCO` con el cron), `test_compose.py` (la última línea gana en `docker compose`) y `test_cron.py` nuevo. Verifica: cada archivo por separado; huella nueva
- [x] 7.2 `leer_env.sh`, `Makefile` (`tail -n 1`, `.env` ilegible), `migrate.sh` y `backup_db.sh`. Verifica: `python -m pytest tests -q` en verde
- [x] 7.3 Documentación: `.env.example`, la guía de HB-10, `CLAUDE.md` y el readme (m8), `pendientes.md` (m9 y los *nits*). Verifica: `make migrate` real, `make test-ci` y el escaneo de secretos

## 8. Ajustes de la revisión acotada de `e2f89f1`

- [x] 8.1 Tests: `test_respaldos.py` (`07` rechazado con su mensaje; `RESPALDO_DIAS` vacía respalda) y `test_makefile.py` (el entorno manda con claves repetidas, con bash y `sh`). Verifica: el de `07` en rojo por el mensaje; los demás en verde, validados con una mutación; huella nueva
- [x] 8.2 `backup_db.sh` sin la rama `''` y con el mensaje de los ceros a la izquierda. Verifica: `python -m pytest tests -q` en verde
- [x] 8.3 Documentación: el candado y las señales en la guía, el readme (ficha de HB-10 y 2.4) y ADR-0026; los *nits* en `pendientes.md`; el transcript 88. Verifica: el escaneo de secretos y `openspec validate --strict`

## 9. Revisión acotada de `f89c0c2` (solo documentación)

- [x] 9.1 La guía (sección 3.1, tabla de problemas, cuentas y sección 0.5), `pendientes.md` (el *job* `respaldos` cerrado; la guarda de los tests y el límite de ADR-0026) y la Actualización de ADR-0026 sin punto final. Verifica: `openspec validate --strict` y el escaneo de secretos

## Workflow follow-up

- `/commit` y `/push pr` cuando el usuario los pida; el *job* `respaldos` se comprueba en el PR.
