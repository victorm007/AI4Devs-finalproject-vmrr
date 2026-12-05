# Tasks

## 1. Tests en rojo

- [x] 1.1 `app/config/tests/test_registro.py`, con `test-writer`:
  - el Scenario modificado de la propagación: ningún manejador de la raíz escribe los registros de `apps`, y un `INFO` y un `WARNING` de `apps` aparecen una sola vez;
  - "Una excepción registrada en apps sale sin su mensaje", en subproceso;
  - los 2 Scenarios de "Avisos de las bibliotecas sin datos", en subproceso;
  - los 6 de "Formato de los errores sin datos", en proceso con `logging.LogRecord`, para `FormatoSinDatos` y, donde aplique, `FormatoConDatos`.

  Se verifica con `dtest config/tests/test_registro.py`.
- [x] 1.2 `tests/test_nginx.py`, con `test-writer`: la lista blanca del `log_format` y el `error_log ... crit` en cada `server`, sin ninguno fuera. Se verifica con `python -m pytest tests/test_nginx.py`.
- [x] 1.3 `tests/test_compose.py`, con `test-writer`: el `command` de `db` en `docker compose config`. Se verifica con `python -m pytest tests/test_compose.py`.
- [x] 1.4 Comprobar el rojo de cada archivo por separado, con el motivo esperado. Los casos que ya existían siguen en verde.
- [x] 1.5 Congelar con `git add` y `sha256sum` los 3 archivos.

## 2. Implementación

- [x] 2.1 `app/config/registro.py`: la clase base común, la pila de cada excepción de la cadena, `FormatoConDatos` sobre ella y el filtro `SinAppsNiDjango`. Se verifica con `dtest config/tests/test_registro.py`.
- [x] 2.2 `app/config/settings/base.py`: el manejador `avisos_sin_datos` en la raíz, con el filtro. Se verifica con `dtest config/tests/test_registro.py`.
- [x] 2.3 `nginx/default.conf`: `error_log /var/log/nginx/error.log crit;` en cada `server`. Se verifica con `python -m pytest tests/test_nginx.py` y con `nginx -t`.
- [x] 2.4 `docker-compose.yml`: el `command` de `db`. Se verifica con `python -m pytest tests/test_compose.py`.
- [x] 2.5 Regresión de `caplog`: `dtest apps/inventario/tests/test_services.py apps/conteos/tests/test_services.py`.

## 3. Verificación y cierre

- [x] 3.1 La huella intacta: `sha256sum -c`, y `git status` sin cambios fuera del plan en los tests.
- [x] 3.2 La suite:
  - `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`;
  - `python -m pytest tests -q`;
  - `python scripts/verificar.py` y `--herramientas`;
  - `dj makemigrations --check --dry-run`.
- [x] 3.3 En vivo, después de `docker compose up -d` (que recrea `db` sin tocar el volumen) y `docker compose restart nginx`:
  - `SHOW log_error_verbosity` da `terse`;
  - un `INSERT` duplicado con `ZZNOMBRE_RESIDENTE` en una tabla temporal no deja el valor en `docker compose logs db`;
  - `curl -sk -e 'https://localhost/existencias/?q=ZZORIGEN2' 'https://localhost/static/no-existe.css?q=ZZERROR'` da `404`, sin `ZZERROR` ni `ZZORIGEN2` en `docker compose logs nginx`;
  - la búsqueda del cambio anterior sigue sin dejar rastro.
- [x] 3.4 Documentación:
  - la fila de privacidad de `readme.md` y su anexo en `02-arquitectura.md`, y `CLAUDE.md`;
  - en `docs/tickets/pendientes.md`, quitar las filas atendidas (PostgreSQL, el registro de errores de nginx, m1, m4, m2 y m6, y la de TK-05), dejar `gunicorn.error` y m5 como riesgos aceptados;
  - la fila de la sección 0.5 de la guía de HB-10;
  - `python .claude/hooks/bloquear_secretos.py --escanear-repo` da `0 hallazgo(s)`.
- [x] 3.5 `openspec validate hb-10-registro-db-y-errores --strict` y `/openspec-verify-change hb-10-registro-db-y-errores`.

## Workflow follow-up

- `/openspec-archive-change hb-10-registro-db-y-errores`, con la sincronización de las specs.
- `/commit` y `/push`, cuando el usuario los pida.
