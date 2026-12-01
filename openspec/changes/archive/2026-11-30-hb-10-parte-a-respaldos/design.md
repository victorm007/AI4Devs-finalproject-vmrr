# Design

## Context

- TK-01 dejó el `Makefile` (18 *targets*, `-include .env` y la contraseña de `app_owner` leída por el shell), `scripts/migrate.sh` (lee `.env` línea por línea y **pisa** el entorno) y `v_conciliacion_existencia`. TK-06 cerró el esquema de los conteos.
- La guía de HB-10 trae el código de referencia de los pasos 2 a 4 y los tests de las secciones 3.1 y 3.2, verificados en papel el 2026-11-26 con 10 de 13 en verde por falta del esquema de TK-01, que ya existe.
- `docs/tickets/pendientes.md` (sección HB-10) y la sección 0.5 de la guía piden decidir varias cosas en este plan.
- El equipo es Windows con Git Bash, GNU Make 3.81 de GnuWin32, `gpg` 2.4 de Git Bash y Docker Desktop; no tiene `shellcheck`, `ruff` ni `pytest` instalados (se usan desde un entorno virtual fuera del repositorio). El CI usa `ubuntu-latest` (GNU Make 4.3, `shellcheck`).

## Goals / Non-Goals

**Goals:**
- Los scripts de respaldo, restauración y ensayo con los 13 tests de la guía en verde contra el contenedor `db` de desarrollo.
- El candado de `reset` y `mock` probado con `make candado`, nunca con `make reset` ni `make mock`.
- Una sola regla de lectura de `.env` para el `Makefile` y los scripts, y los pendientes de HB-10 del `Makefile` cerrados con tests.
- ShellCheck dentro del verificador de herramientas y el *job* `respaldos` en el CI.

**Non-Goals:**
- Las partes B y C de la guía, y la señal `/etc/cron.d/hogar` (necesita `root` en Linux).
- El manejador de `LOGGING` en la raíz y la caché de los estáticos: cambian `config/settings/base.py`, sus tests de `app/` y `nginx/default.conf`, y no son de los scripts. Se quedan en `pendientes.md` para un cambio propio antes de la parte B.

## Decisions

1. **Hora del respaldo y retención (guía, decisiones 4 y 5):** 02:30, 14 días en el servidor y en el disco conectado, y 12 copias mensuales en el disco de fuera. Es la propuesta de la guía; se anota en su sección 0.4.
2. **Una sola regla: el entorno manda sobre `.env`.** Los tests de la guía (`POSTGRES_DB=no_existe`, `RESPALDO_DESTINATARIO=""`) y el cron necesitan cambiar un valor sin editar `.env`, así que `leer_env` no pisa el entorno. Para que la regla sea una sola:
   - `scripts/migrate.sh` usa `leer_env` (antes pisaba el entorno). El CI ya copia el entorno del *workflow* en `.env`, y `DB_HOST` de `web` es fijo (`db`), así que nada cambia allí.
   - `leer_env` quita el `\r` final de cada línea: un `.env` en CRLF deja de romper los valores (nit de TK-01).
   - **El `Makefile` deja de hacer `-include .env`.** Lee solo las 4 variables que usa (`HOGAR_NOMBRE`, `DJANGO_SETTINGS_MODULE`, `RESPALDO_DESTINATARIO`, `POSTGRES_DB`), con `sed -n 's/^CLAVE=//p' .env | head -n 1 | tr -d '\r'` y solo si el entorno o la línea de comandos no las definen (`origin` igual a `undefined`). Así `make -p` ya no imprime contraseñas (mayor 1 de la segunda revisión de TK-01), la contraseña del entorno ya no la pisa `.env` (menor 1 de la revisión acotada) y un `.env` en CRLF no hace negarse al candado.
   - Alternativa descartada: "gana `.env`", como recomendaba el pendiente: obligaría a los tests y al cron a editar `.env`, y no es lo que el código de referencia de la guía hace.
3. **El candado** es el de la guía (`define solo_demo`), con las 3 señales, como primera línea de `reset` y `mock` y en el *target* `candado`. `make help` pasa a 22 comandos. Como el entorno manda (decisión 2), un `HOGAR_NOMBRE` de la sesión taparía el de `.env`: el candado evalúa las señales **en las 2 fuentes** (el valor efectivo de `make` y el que trae `.env`, leído aparte) y se niega si cualquiera muestra una. Es más estricto que el `-include` de TK-01, donde `.env` tapaba lo que traía la sesión. Aprobado por el usuario al revisar el plan.
4. **`make format`:** `djlint . --reformat --quiet || djlint . --check`. El reformateo termina con 1 cuando cambia archivos; la comprobación que le sigue distingue eso de un fallo real.
5. **`NGINX_IP` (sección 0.5 de la guía):** se adopta `"${NGINX_IP:+${NGINX_IP}:}80:80"` y `"${NGINX_IP:+${NGINX_IP}:}443:443"`. Sin la variable, la publicación queda igual (IPv4 e IPv6); la demo pone `NGINX_IP=127.0.0.1` en su `.env` (paso 15). Lo prueba `tests/test_compose.py` con `docker compose --env-file <temporal> config --format json`.
6. **ShellCheck:** `verificar.py` gana `SCRIPTS_SHELL` (los *globs* `scripts/*.sh` y `db/init/*.sh`), `comando_shellcheck()` (el del equipo, o `docker run --rm -v <raíz>:/mnt -w /mnt koalaman/shellcheck:v0.11.0`; `None` sin ninguno) y `revisar_shellcheck(raiz, rutas) -> (codigo, salida)`, con rutas relativas a `raiz`. `verificar_herramientas` lo llama después de ruff; sin ShellCheck, avisa y no cambia el código de salida. La versión de la imagen es la última estable al implementar (la guía dice v0.10.0; se comprueba y se anota en la guía).
7. **Los scripts** son los de la guía (pasos 2 a 4). Si al ejecutarlos cambia algo, se actualiza la guía en el mismo cambio.
8. **Pendientes de `tests/test_makefile.py`:** se suman `make help` (22), `.env.example` con el Hogar sin comentar, `migrate.sh` con espacios, CRLF y entorno, la precedencia del entorno en `make test`, `make -p`, `make -n format` y el reenvío de `-e DB_PASSWORD` dentro de `web` (se omite si `web` no corre); `test_docker_compose_recibe_la_contrasena_completa` solo se omite en Windows o sin `/bin/bash`, y exige antes el código 0; el *docstring* pasa a "Rojo comprobado".
9. **El requisito del `Makefile` se parte en 2** (más de 500 caracteres desde TK-01): la regla de la contraseña de `app_owner` pasa a su propio requisito, con los escenarios nuevos (`make -p` y el reenvío). Los 3 escenarios de la contraseña de TK-01 se quedan en el del `Makefile`, porque OpenSpec no deja quitar escenarios de un requisito modificado.

ADR que aplican: ADR-0026 (despliegue, usos de `app_owner` y del superusuario), ADR-0006, ADR-0012 (la inmutabilidad sobrevive a la restauración), ADR-0022 (sin datos de `axes` ni sesiones), ADR-0024 (verificador único). Ninguno se contradice.

## Risks / Trade-offs

- **`$(shell ...)` con el GNU Make 3.81 de GnuWin32:** si no encuentra `sed` o `/bin/bash`, el candado leería vacío. Se comprueba con `tests/test_candado.py` en este equipo; si falla, se vuelve a `-include .env` y el pendiente de `make -p` se queda como límite aceptado. **Resultado:** sin `-n` funciona (los casos `demo` y `otro-nombre` solo pasan si `sed` leyó `.env`). Con `make -n`, ese `make` no ejecuta el `$(shell ...)`, y el eco muestra vacías las 4 variables (`-d ""` en `make -n psql`). Como `-n` no ejecuta nada, el candado no se abre: queda como límite aceptado (guía, sección 0.5), y se comprueba con GNU Make 4.3 en el *job* `respaldos`.
- **Windows y `GNUPGHOME`:** el `make` de GnuWin32 es nativo, y Git Bash le convierte `GNUPGHOME=/tmp/...` a `C:/...`, que el `gpg` de Git Bash no entiende. Se documenta `MSYS2_ENV_CONV_EXCL=GNUPGHOME` en el paso 6 de la guía; no cambia el código.
- **El entorno manda también en `migrate.sh`:** un desarrollador con un `.env` exportado y viejo en su sesión migraría con esos valores. Con los atajos de `CLAUDE.md`, el entorno sale del mismo `.env`.
- **Los tests de respaldos tocan el clúster de desarrollo** como superusuario: crean y borran `hogar_ensayo`, `hogar_prueba_llena` y `hogar_prueba_vacia`, y se omiten con cualquier señal del servidor.
- **El ensayo completo del paso 6 es destructivo en local:** `make reset` (borra el volumen) y la vuelta atrás (`DROP DATABASE hogar`). Se declara en el plan.
- **El *job* `respaldos`** no se puede probar sin un *runner*: queda pendiente hasta el PR.

## Ajustes de la revisión adversarial de `2b43a6e`

Aprobados por el usuario: se corrigen el mayor M1, los menores m1, m4, m5, m6 y m7 y el *nit* de `RESPALDOS_EXIGIR` en `test_candado.py`. m8 va solo en la documentación; m2 (el hook de commit) y m3 (ShellCheck obligatorio en el CI) van en commits aparte de herramientas; m9 y los demás *nits* pasan a `pendientes.md`.

10. **M1, gana la última línea de `.env`, como `docker compose`** (comprobado: `docker compose --env-file … config` toma la última). `leer_env` recuerda qué claves traía el entorno antes de leer, solo esas las respeta, y deja que cada línea de `.env` pise a la anterior. El `Makefile` cambia `head -n 1` por `tail -n 1` en `leer_env` y en `CLAVE_OWNER`. Esto cambia el caso `clave-duplicada` de TK-01 (de "demo-primera" a "demo-segunda") y su Scenario.
11. **m1, `migrate.sh` sin la contraseña en los argumentos:** `DB_PASSWORD="$DB_OWNER_PASSWORD" docker compose run --rm -e DB_USER=app_owner -e DB_PASSWORD web …`. La asignación delante del comando solo la pone en el entorno de `docker`.
12. **m5, `RESPALDO_SIN_DISCO=1` no vale con el cron del hogar instalado:** `backup_db.sh` sale con error antes de respaldar si existe `${RESPALDO_CRON:-/etc/cron.d/hogar}`. `RESPALDO_CRON` existe para que los tests lo prueben sin `root`, y queda documentada.
13. **m6, `RESPALDO_DIAS`** debe ser un entero mayor que 0; si no, `backup_db.sh` sale con error antes de respaldar.
14. **m7, un `.env` que existe y no se puede leer** es una señal más del candado. El test se omite donde `chmod` no quita la lectura (Windows).
15. **m4:** `tests/test_cron.py` prueba `scripts/hogar.cron` (nace en verde; se valida rompiéndolo).
16. ***Nit*:** `test_candado.py` falla en la recolección con `RESPALDOS_EXIGIR=1` si no hay `make` o `Makefile`.
17. **m8:** `CLAUDE.md` y la sección 1.4 del readme advierten que el atajo que exporta `.env` hace que una edición posterior de `.env` no llegue a `make` ni a los scripts.

## Ajustes de la revisión acotada de `e2f89f1`

Aprobable sin bloqueantes ni mayores. El usuario aprobó corregir los menores 1, 2 y 4 y agregar el test del menor 3; los *nits* van a `pendientes.md` (la parte de la skill `implementar-ticket`, en un commit aparte de herramientas).

18. **Menor 2:** en `backup_db.sh`, `${RESPALDO_DIAS:-14}` ya convierte el valor vacío en 14, así que se quita la rama `''` del `case`, que nunca se ejecutaba. El mensaje nombra los ceros a la izquierda.
19. **Menor 3:** un test de `migrate.sh` con las claves en el entorno y repetidas en `.env`, con bash y con `sh` (dash en el CI). Nace en verde: se valida con una mutación de `leer_env` que deja a la segunda línea pisar el entorno.
20. **Menores 1 y 4 (documentación):** el bloque del candado de la guía lleva el comentario de `ENV_ILEGIBLE` en su propia línea, como el `Makefile`. La 4.ª señal (un `.env` ilegible) se agrega a las viñetas del paso 4 de la guía, a la ficha de HB-10 y al punto 5 de la sección 2.4 del readme, y a ADR-0026 con una línea de **Actualización** (no cambia la decisión).

## Revisión acotada de `f89c0c2`

Aprobable, sin bloqueantes ni mayores. El usuario aprobó atender sus 2 menores solo en la documentación, sin otra ronda de revisión:

21. **La guarda de los tests y la 4.ª señal:** `_parece_el_servidor` de `tests/test_respaldos.py` solo mira 3 señales. Con un `.env` ilegible, la recolección falla con `PermissionError`: falla cerrado, así que no se toca el test congelado. La guía lo explica (sección 3.1), su tabla de problemas lista el `.env` ilegible, y `pendientes.md` guarda el ajuste para cuando se toque ese test.
22. **Las cuentas:** 161 tests en `tests/` (160 y 1 omitido en Windows), 18 en `test_respaldos.py` y 12 en `test_candado.py`. El *job* `respaldos` pasó en el CI de `e2f89f1` (28 passed en Ubuntu), así que sale de los pendientes.
23. **ADR-0026:** la línea de Actualización sigue el formato de las otras (sin punto final). La viñeta de la decisión que se reescribió en su cuerpo se deja, con el límite anotado en `pendientes.md`: a un ADR aceptado se le agrega Actualización, no se le reescribe el cuerpo.
