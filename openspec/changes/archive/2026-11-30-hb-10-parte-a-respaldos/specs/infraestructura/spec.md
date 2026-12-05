## MODIFIED Requirements

### Requirement: Makefile de desarrollo local

El `Makefile` de la raíz DEBE (MUST) listar con `make help` sus 22 comandos (los 18 de TK-01 y `backup`, `restore`, `restore-ensayo` y `candado`), y cada *target* DEBE (MUST) ejecutar los comandos directos de la guía: `make test` corre `pytest` en `web` como `app_owner` sin los e2e (van con `make e2e`). La contraseña de `app_owner` sigue el requisito "Contraseña de app_owner en el Makefile".

#### Scenario: make help lista los comandos (TK-01, criterio 3)

- **GIVEN** el repositorio con su `Makefile` y un `.env`
- **WHEN** se ejecuta `make help`
- **THEN** lista 22 comandos con su descripción, incluidos `e2e`, `actualizar`, `backup`, `restore`, `restore-ensayo` y `candado` (HB-10, paso 4)

#### Scenario: make test no muestra la contraseña (revisión de TK-01, hallazgo 4)

- **GIVEN** el repositorio con su `Makefile` y un `.env`
- **WHEN** se ejecuta `make test T=apps/conteos`
- **THEN** la salida no contiene el valor de `DB_OWNER_PASSWORD`

#### Scenario: make -n no muestra la contraseña (segunda revisión de TK-01, mayor 1)

- **GIVEN** un directorio con el `Makefile` y un `.env` temporal con un `DB_OWNER_PASSWORD` de ejemplo
- **WHEN** se ejecutan `make -n test`, `make -n test-ci` y `make -n e2e`
- **THEN** ninguna salida contiene el valor de `DB_OWNER_PASSWORD`
- **AND** cada una muestra `docker compose exec -e DB_USER=app_owner` y el `pytest` de su receta

#### Scenario: docker compose recibe la contraseña completa (tercera revisión de TK-01, menores 3 y 4)

- **GIVEN** un `docker` falso en el `PATH` que anota sus argumentos y el `DB_PASSWORD` que recibe
- **WHEN** se ejecuta `make test` con un `.env` cuyo `DB_OWNER_PASSWORD` tiene espacios y fin de línea CRLF, con un `.env` que la define 2 veces, sin `.env` y con `DB_OWNER_PASSWORD` en el entorno, o con valores distintos en `.env` y en el entorno
- **THEN** el `DB_PASSWORD` recibido es el valor completo: el de la última línea en el segundo caso, como `docker compose` (revisión de `2b43a6e`, M1), y el del entorno en el tercero y el cuarto (HB-10: el entorno manda)
- **AND** ni los argumentos de `docker` ni la salida de `make` contienen el valor
- **AND** fuera de Windows, la receta termina con código 0: un fallo antes de llegar a `docker` es un fallo, no una omisión

#### Scenario: Los atajos hacen lo mismo que sus comandos directos (TK-01, criterio 3)

- **GIVEN** el repositorio con su `Makefile`
- **WHEN** se ejecutan `make -n migrate`, `make -n test T=apps/inventario` y `make -n mock`
- **THEN** muestran `./scripts/migrate.sh`, `docker compose exec -e DB_USER=app_owner … web pytest -q -m "not e2e" apps/inventario` y la copia del mock seguida de `psql -U app_owner … -v ON_ERROR_STOP=1 -f /tmp/mock/cargar_mock.sql`

#### Scenario: Poner al día imagen, migraciones y estáticos (TK-01, guía, paso 1)

- **GIVEN** los contenedores levantados
- **WHEN** se ejecuta `make actualizar`
- **THEN** termina sin errores y `https://localhost/static/css/vendor/bootstrap.min.css` responde `200`

#### Scenario: make test no incluye los e2e (TK-03, cierre)

- **GIVEN** el repositorio con su `Makefile`
- **WHEN** se ejecuta `make -n test`
- **THEN** la receta corre `pytest -q -m "not e2e"`, y los e2e solo corren con `make e2e`

#### Scenario: make format no oculta un fallo de djLint (revisión de TK-01, nit)

- **GIVEN** el repositorio con su `Makefile`
- **WHEN** se ejecuta `make -n format`
- **THEN** la receta de djLint no termina en `|| true`: si el reformateo falla, la comprobación de djLint que le sigue hace fallar `make format`

## ADDED Requirements

### Requirement: Contraseña de app_owner en el Makefile

La contraseña de `app_owner` NO DEBE (MUST NOT) aparecer en lo que `make` imprime (incluido `make -p`) ni en los argumentos de `docker compose`, tampoco en los de `scripts/migrate.sh`, que usan `make migrate`, `make actualizar` y `make reset`. La lee el shell al ejecutar la receta, con la regla del requisito "El entorno manda sobre .env", y `docker compose exec -e DB_PASSWORD` (o `run -e DB_PASSWORD`) la copia de su entorno al contenedor.

#### Scenario: make -p no muestra las contraseñas de .env (segunda revisión de TK-01, mayor 1)

- **GIVEN** un `.env` temporal con valores de ejemplo en `DB_OWNER_PASSWORD`, `DB_APP_PASSWORD`, `POSTGRES_PASSWORD` y `SECRET_KEY`
- **WHEN** se ejecuta `make -p help`
- **THEN** la salida no contiene ninguno de esos valores

#### Scenario: El contenedor recibe la contraseña sin que vaya en los argumentos (revisión acotada de TK-01, menor 3)

- **GIVEN** el servicio `web` corriendo y `DB_PASSWORD` con un valor de ejemplo en el entorno de `docker compose`
- **WHEN** se ejecuta `docker compose exec -e DB_PASSWORD web printenv DB_PASSWORD`
- **THEN** imprime el valor de ejemplo

### Requirement: El entorno manda sobre .env

El `Makefile`, `scripts/migrate.sh` y los scripts de respaldo DEBEN (MUST) leer `.env` con la misma regla que `docker compose`: una variable que ya trae el entorno (o la línea de comandos de `make`) no se pisa con la de `.env`; la que no trae, se toma de la última línea de `.env` que la define, completa aunque lleve espacios y sin el `\r` de un `.env` en CRLF.

#### Scenario: migrate.sh con espacios y CRLF (revisión de TK-01, hallazgo 5 y nit)

- **GIVEN** un `docker` falso en el `PATH` y un `.env` en CRLF con `HOGAR_NOMBRE=Hogar Gerontológico Demo` y un `DB_OWNER_PASSWORD` de ejemplo
- **WHEN** se ejecuta `scripts/migrate.sh`
- **THEN** no falla con "command not found", y `docker` recibe `HOGAR_NOMBRE` y la contraseña de `app_owner` completos y sin `\r`, la contraseña en su entorno (`DB_PASSWORD`) y no en sus argumentos (revisión de `2b43a6e`, m1)

#### Scenario: Una clave repetida vale lo mismo que en docker compose (revisión de 2b43a6e, M1)

- **GIVEN** un `.env` que define `HOGAR_NOMBRE` y `DB_OWNER_PASSWORD` 2 veces, con valores distintos
- **WHEN** se ejecutan `docker compose config`, `scripts/migrate.sh` con un `docker` falso y `make candado`
- **THEN** los 3 usan el valor de la última línea: `docker compose` y `migrate.sh` reciben el mismo `HOGAR_NOMBRE`, y `migrate.sh` la última contraseña
- **AND** con el Hogar de la demo arriba y otro nombre abajo, `make candado` se niega

#### Scenario: El entorno manda aunque la clave se repita en .env (revisión acotada de e2f89f1, menor 3)

- **GIVEN** `DB_OWNER_PASSWORD` y `HOGAR_NOMBRE` en el entorno, y las 2 claves repetidas en `.env` con otros valores
- **WHEN** se ejecuta `scripts/migrate.sh` con un `docker` falso, con bash y, donde exista, con `sh` (dash en Ubuntu)
- **THEN** `docker` recibe los valores del entorno, nunca los de `.env`

#### Scenario: migrate.sh respeta el entorno (revisión acotada de TK-01, menor 1)

- **GIVEN** un `.env` con un `DB_OWNER_PASSWORD` y otro valor en el entorno
- **WHEN** se ejecuta `scripts/migrate.sh` con un `docker` falso
- **THEN** `docker` recibe el valor del entorno

#### Scenario: .env.example trae el Hogar de la demo sin comentar (TK-01, criterio 4)

- **GIVEN** el repositorio
- **WHEN** se busca `HOGAR_NOMBRE` en `.env.example`
- **THEN** la línea `HOGAR_NOMBRE=Hogar Gerontológico Demo` está sin comentar

### Requirement: Respaldo cifrado de la base

`scripts/backup_db.sh` DEBE (MUST) respaldar la base como `app_owner` con `pg_dump` en formato *custom*, cifrado con la llave pública GPG de `RESPALDO_DESTINATARIO`, sin las filas de las tablas de `axes` ni de `django_session` (ADR-0022), conservar los respaldos de los últimos 14 días, copiarlo al disco externo montado y escribir la marca `.ultimo-ok` solo si todo salió bien. NUNCA DEBE (MUST NOT) dejar un respaldo sin cifrar ni a medias.

#### Scenario: El respaldo queda cifrado (HB-10, criterio 1)

- **GIVEN** una llave GPG de prueba y la base de desarrollo
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** el archivo no empieza con `PGDMP`, y descifrado con la llave privada sí
- **AND** sin la llave privada no se descifra, y queda la marca `.ultimo-ok`

#### Scenario: Sin los datos de axes ni de sesiones (HB-10, criterio 1; ADR-0022)

- **GIVEN** un respaldo
- **WHEN** se lista su índice con `pg_restore -l`
- **THEN** `axes_accessattempt`, `axes_accesslog` y `django_session` tienen su tabla pero no sus datos, y `medicamento` sí lleva sus datos

#### Scenario: Retención de 14 días (HB-10, criterio 1; decisión 5)

- **GIVEN** un respaldo de hace 15 días y otro de hace 13 en la carpeta
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** se borra el de 15 días y quedan el de 13 y el nuevo

#### Scenario: Sin llave pública no respalda (HB-10, criterio 1)

- **GIVEN** `RESPALDO_DESTINATARIO` vacía, o una llave que no está importada
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** sale con error y su mensaje nombra `RESPALDO_DESTINATARIO` o la "llave pública"
- **AND** la carpeta de respaldos queda vacía

#### Scenario: RESPALDO_DIAS inválida no respalda (revisión de 2b43a6e, m6)

- **GIVEN** `RESPALDO_DIAS` igual a `0`, a un texto que no es un número entero o a un número con ceros a la izquierda (`07`)
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** sale con error antes de respaldar, su mensaje nombra `RESPALDO_DIAS` (y, con `07`, los ceros a la izquierda) y la carpeta de respaldos queda vacía
- **AND** con `RESPALDO_DIAS` vacía usa el valor por omisión, 14 días, y respalda (revisión acotada de `e2f89f1`, menor 2)

#### Scenario: Sin disco no vale en el servidor del hogar (revisión de 2b43a6e, m5)

- **GIVEN** `RESPALDO_SIN_DISCO=1` y el cron del hogar instalado (`RESPALDO_CRON`, por omisión `/etc/cron.d/hogar`)
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** sale con error antes de respaldar, su mensaje nombra `RESPALDO_SIN_DISCO` y la carpeta de respaldos queda vacía, sin la marca `.ultimo-ok`

#### Scenario: Si pg_dump falla no queda ningún archivo (HB-10, guía, sección 4)

- **GIVEN** `POSTGRES_DB=no_existe`
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** sale con el error de `pg_dump`, que nombra `no_existe`, y la carpeta de respaldos queda vacía

#### Scenario: Sin disco montado avisa y conserva la copia local (HB-10, criterio 1)

- **GIVEN** `RESPALDO_DISCO` vacía y sin `RESPALDO_SIN_DISCO`
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** sale con error y su mensaje nombra el "disco externo"
- **AND** el respaldo local queda y la marca `.ultimo-ok` no se escribe

#### Scenario: Si falla la copia al disco no da por bueno el respaldo (HB-10, criterio 1)

- **GIVEN** un disco que figura montado y una copia que falla (lleno o en solo lectura)
- **WHEN** se ejecuta `backup_db.sh`
- **THEN** sale con error y el mensaje dice "no se pudo copiar al disco externo"
- **AND** el respaldo local queda y la marca `.ultimo-ok` no se escribe

### Requirement: Restauración solo en una base vacía

`scripts/restore_db.sh` DEBE (MUST) restaurar un respaldo, desde un archivo o desde la entrada estándar (`-`), en una sola transacción y solo sobre una base sin tablas (`RESTAURAR_BASE`, por omisión `POSTGRES_DB`), y reponer los permisos de base de `db/init/01_roles.sh` que `pg_dump` no respalda.

#### Scenario: No restaura sobre una base con tablas (HB-10, criterio 2)

- **GIVEN** una base con una tabla
- **WHEN** se restaura un respaldo en ella
- **THEN** sale con error y el mensaje dice "no está vacía"

#### Scenario: Restaura en una base vacía con sus permisos (HB-10, criterio 2)

- **GIVEN** una base vacía de `app_owner`
- **WHEN** se restaura un respaldo en ella
- **THEN** tiene las mismas tablas que la base de desarrollo
- **AND** `app_user` puede conectarse y `PUBLIC` no

#### Scenario: La restauración conserva la inmutabilidad de movimiento (HB-10, criterio 1; ADR-0006 y ADR-0012)

- **GIVEN** un respaldo restaurado en una base vacía
- **WHEN** se revisan los privilegios de `app_user` sobre `movimiento`
- **THEN** no tiene `UPDATE`, `DELETE` ni `TRUNCATE`, sí `INSERT`, existe `tg_movimiento_inmutable` y los privilegios por defecto son los de la base de desarrollo

### Requirement: Ensayo de restauración

`restore_db.sh --ensayo` DEBE (MUST) restaurar el respaldo en `hogar_ensayo`, exigir `v_conciliacion_existencia` vacía, comparar tabla por tabla el número de filas de las tablas de negocio con la base en uso, decir "cuadra" solo si coinciden y borrar `hogar_ensayo` al terminar, sin detener la aplicación.

#### Scenario: El ensayo cuadra y borra su base (HB-10, criterio 1)

- **GIVEN** un respaldo recién hecho
- **WHEN** se ejecuta `restore_db.sh --ensayo` con el archivo
- **THEN** termina bien y dice "cuadra"
- **AND** la base `hogar_ensayo` ya no existe

#### Scenario: El ensayo por la entrada estándar (HB-10, criterio 1)

- **GIVEN** un respaldo descifrado
- **WHEN** se pasa a `restore_db.sh --ensayo -` por la entrada estándar
- **THEN** termina bien y dice "cuadra"

### Requirement: Tareas programadas del servidor del hogar

`scripts/hogar.cron` DEBE (MUST) programar, para el usuario `hogar` en `/opt/hogar`, el respaldo cada día a las 02:30, `clearsessions` cada día y la limpieza de `axes` cada semana (registros de más de 30 días e intentos fallidos), con su salida en `/var/log/hogar/`, en LF y con salto de línea final.

#### Scenario: El cron del hogar (HB-10, descripción técnica; decisión 4)

- **GIVEN** `scripts/hogar.cron`
- **WHEN** se revisan sus líneas
- **THEN** ejecuta `backup_db.sh` a las `30 2 * * *`, `clearsessions` cada día y `axes_reset_logs --age 30`, `axes_reset_failure_logs --age 30` y `axes_reset` los domingos
- **AND** el archivo está en LF y termina en un salto de línea (lo prueba `tests/test_cron.py`; revisión de `2b43a6e`, m4)

### Requirement: Candado de reset y mock

`make reset` y `make mock` DEBEN (MUST) negarse, antes de hacer nada, si ven una señal del servidor del hogar: `RESPALDO_DESTINATARIO` definida, `/etc/cron.d/hogar`, un `HOGAR_NOMBRE` distinto del de la demo, o vacío con `config.settings.prod`, o un `.env` que existe y no se puede leer. Las señales se buscan en `.env` y también en el entorno y la línea de comandos: basta una en cualquiera para negarse. `make candado` DEBE (MUST) evaluar el mismo candado sin hacer nada más.

#### Scenario: El candado deja pasar desarrollo y demo y se niega en el servidor (HB-10, criterios 6 y 10)

- **GIVEN** un `.env` temporal y, en algunos casos, `RESPALDO_DESTINATARIO` en el entorno de la sesión
- **WHEN** se ejecuta `make candado`
- **THEN** deja pasar sin nombre con `config.settings.local` y con el Hogar de la demo con `config.settings.prod`, también con el `.env` en CRLF
- **AND** se niega, con "esto parece el servidor del hogar", sin nombre con `config.settings.prod`, con otro nombre, con `RESPALDO_DESTINATARIO` en `.env` o en la sesión

#### Scenario: Un .env ilegible no abre el candado (revisión de 2b43a6e, m7)

- **GIVEN** un `.env` que existe pero no se puede leer
- **WHEN** se ejecuta `make candado`
- **THEN** se niega con "esto parece el servidor del hogar"

#### Scenario: El entorno no tapa una señal de .env (HB-10, plan: decisión 2)

- **GIVEN** un `.env` con `HOGAR_NOMBRE=Hogar San José` y el Hogar de la demo en `HOGAR_NOMBRE` del entorno de la sesión
- **WHEN** se ejecuta `make candado`
- **THEN** se niega con "esto parece el servidor del hogar"

#### Scenario: reset y mock empiezan por el candado (HB-10, paso 4)

- **GIVEN** el repositorio con su `Makefile`
- **WHEN** se ejecutan `make -n reset` y `make -n mock`, que muestran la receta sin ejecutarla
- **THEN** el primer comando de cada una es el candado ("esto parece el servidor del hogar"), antes de `docker compose down -v` y de la copia del mock

### Requirement: Puertos de nginx según NGINX_IP

`nginx` DEBE (MUST) publicar los puertos 80 y 443 solo en la IP de `NGINX_IP` cuando está definida, y en todas las interfaces, IPv4 e IPv6, cuando no lo está.

#### Scenario: La demo publica solo en 127.0.0.1 (HB-10, sección 0.5)

- **GIVEN** un `.env` con `NGINX_IP=127.0.0.1`
- **WHEN** se ejecuta `docker compose config`
- **THEN** los puertos 80 y 443 de `nginx` tienen `host_ip` `127.0.0.1`

#### Scenario: Sin NGINX_IP, como hasta ahora (HB-04; HB-10, sección 0.5)

- **GIVEN** un `.env` sin `NGINX_IP`
- **WHEN** se ejecuta `docker compose config`
- **THEN** los puertos 80 y 443 de `nginx` no tienen `host_ip`, y `web` y `db` no publican ninguno

### Requirement: ShellCheck en las herramientas del repositorio

`python scripts/verificar.py --herramientas` DEBE (MUST) correr ShellCheck con `-x` sobre `scripts/*.sh` y `db/init/*.sh`, con el `shellcheck` del equipo o, si no lo hay, con su imagen de Docker de versión fija, y fallar si reporta avisos. Sin ninguno de los 2, DEBE (MUST) avisarlo sin fallar.

#### Scenario: ShellCheck detecta un aviso (HB-10, paso 4; ADR-0024)

- **GIVEN** un script con una variable sin comillas
- **WHEN** el verificador le pasa ShellCheck
- **THEN** falla y la salida nombra el aviso (`SC2086`)

#### Scenario: Los scripts del repositorio sin avisos (HB-10, guía, sección 4)

- **GIVEN** el repositorio
- **WHEN** se ejecuta `python scripts/verificar.py --herramientas`
- **THEN** revisa `scripts/migrate.sh`, `leer_env.sh`, `backup_db.sh`, `restore_db.sh` y `db/init/01_roles.sh`, y no reporta avisos

### Requirement: Pruebas de los respaldos en el CI

El CI DEBE (MUST) tener el *job* no obligatorio `respaldos (scripts de HB-10)`, activo cuando existe `tests/test_respaldos.py`, que levante `db` y `web`, migre como `app_owner` y corra `tests/test_respaldos.py` y `tests/test_candado.py` con `RESPALDOS_EXIGIR=1`: si algo omitiría cualquiera de los 2, la recolección falla.

#### Scenario: Los respaldos en el PR (HB-10, criterio 6)

- **GIVEN** el PR de HB-10
- **WHEN** termina el CI
- **THEN** el *job* `respaldos` corre los 16 tests de los respaldos y los 12 casos del candado, y queda en verde

#### Scenario: Con RESPALDOS_EXIGIR nunca se omiten (HB-10, sección 0.5)

- **GIVEN** el contenedor `db` detenido
- **WHEN** se ejecuta `RESPALDOS_EXIGIR=1 python -m pytest tests/test_respaldos.py`
- **THEN** la recolección falla con "RESPALDOS_EXIGIR=1, pero no pueden correr", sin ningún test omitido
- **AND** sin `make`, `RESPALDOS_EXIGIR=1 python -m pytest tests/test_candado.py` también falla en la recolección (revisión de `2b43a6e`, *nit*)

### Requirement: Configuración sin VPS

El código y la configuración NO DEBEN (MUST NOT) mencionar un VPS, Let's Encrypt ni certbot: solo existen el servidor del hogar y la demo local (ADR-0026).

#### Scenario: Sin menciones del VPS (HB-10, descripción técnica)

- **GIVEN** el repositorio
- **WHEN** se ejecuta el `git grep` del paso 5 de la guía
- **THEN** solo quedan la guía de HB-10, las 4 líneas del readme y la de `CLAUDE.md` que la guía enumera
