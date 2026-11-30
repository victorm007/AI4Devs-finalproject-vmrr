# Respaldos cifrados, restauración probada y candado de make (HB-10, parte A)

**Historia:** — (habilitador de EP-01) · **Ticket:** HB-10 · **Épica:** EP-01

## Why

El servidor del hogar no puede recibir datos reales sin respaldos cifrados cuya restauración esté probada, y `make reset` y `make mock` no deben poder borrar la base ni cargar el mock allí (readme, sección 6, HB-10; ADR-0026). La parte A deja esto escrito y probado en el repositorio antes de TK-07, para que la parte B (el servidor) no espere al final del calendario (readme, sección 6, "Orden de ejecución", paso 5).

## What Changes

- **`scripts/leer_env.sh`** (nuevo): lee `.env` línea por línea sin pisar lo que ya trae el entorno, y quita el `\r` de un `.env` en CRLF.
- **`scripts/backup_db.sh`** (nuevo): `pg_dump -Fc` como `app_owner` sin los datos de `axes` ni de `django_session` (ADR-0022), cifrado con la llave pública GPG del Administrador, retención de 14 días, copia a un disco externo montado y la marca `.ultimo-ok`. Sin llave, sin disco o con un fallo de la copia, sale con error y no deja un respaldo legible ni a medias.
- **`scripts/restore_db.sh`** (nuevo): restaura solo en una base vacía, desde un archivo o la entrada estándar (`-`), y repone los permisos de base de `db/init/01_roles.sh`; con `--ensayo`, restaura en `hogar_ensayo`, exige `v_conciliacion_existencia` vacía, compara las tablas de negocio con la base en uso y borra la base de ensayo.
- **`scripts/hogar.cron`** (nuevo): respaldo diario a las 02:30, `clearsessions` diario y limpieza semanal de `axes`.
- **`Makefile`**: *targets* `backup`, `restore`, `restore-ensayo` y `candado` (22 comandos en `make help`), y el candado al inicio de `reset` y `mock`. Deja de incluir `.env` completo: lee solo las 4 variables que usa, con el entorno por encima de `.env` (una sola regla para el `Makefile` y los scripts). `make format` ya no oculta un fallo real de djLint.
- **`scripts/migrate.sh`**: usa `leer_env` (la misma regla de precedencia y sin el `\r` de CRLF).
- **`scripts/verificar.py --herramientas`**: corre ShellCheck (`-x`) sobre `scripts/*.sh` y `db/init/*.sh`, con el del equipo o por Docker; sin ninguno, solo avisa.
- **`docker-compose.yml`**: los puertos de `nginx` toman la IP de `NGINX_IP` si está definida (la demo la pone en `127.0.0.1`); sin ella, como hoy. El comentario de la imagen pasa a ADR-0026.
- **CI**: el *job* `respaldos`, no obligatorio, con los contenedores levantados y `RESPALDOS_EXIGIR=1`.
- **Sin VPS**: `prod.py`, `.env.example` (con las variables `RESPALDO_*` y `NGINX_IP` comentadas) y las copias de las guías de HB-02 y HB-04.
- **Tests**: `tests/test_respaldos.py`, `tests/test_candado.py` y `tests/test_compose.py` nuevos; `tests/test_makefile.py` y `tests/test_verificar.py` ampliados (pendientes de HB-10 de `docs/tickets/pendientes.md`).

**Fuera de alcance:** las partes B (servidor del hogar: LUKS, red, certificado, usuarios reales, cron instalado, aviso de SSH, disco de fuera) y C (la demo), que se verifican con los comandos de la sección 5 de la guía; la señal `/etc/cron.d/hogar` del candado probada con `root`; el *job* `respaldos` en un *runner* real (se comprueba en el PR); el manejador de `LOGGING` en la raíz y la caché de los estáticos (pendientes de HB-10 que cambian la aplicación y nginx: van en un cambio propio antes de la parte B).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `infraestructura`: respaldo cifrado y restauración de la base, candado de `reset` y `mock`, precedencia única entre el entorno y `.env`, puertos de `nginx` por `NGINX_IP`, ShellCheck en el verificador de herramientas, *job* `respaldos` y el requisito del `Makefile` partido en 2 (la contraseña de `app_owner` aparte).

## Impact

- **Archivos:** `scripts/` (4 nuevos, `migrate.sh` y `verificar.py`), `Makefile`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`, `app/config/settings/prod.py` (solo el *docstring*), `tests/`, y las guías de HB-02, HB-04 y HB-10.
- **ADR:** ADR-0026 (despliegue en el hogar, usos de `app_owner` y del superusuario), ADR-0006 (2 usuarios de BD), ADR-0012 (inmutabilidad de `movimiento`, que sobrevive a la restauración), ADR-0022 (datos de `axes` y sesiones fuera de los respaldos), ADR-0024 (verificador único).
- **Puntos de integración:** ninguno de la tabla de la sección 6 cambia. Los scripts leen `v_conciliacion_existencia` (TK-01) y el `Makefile` de TK-01 conserva sus 18 *targets* y sus recetas.
- **Dependencias:** ShellCheck (el del equipo o la imagen `koalaman/shellcheck`, versión fija); `gpg`, `bash` y `make` en el equipo para `tests/`.
