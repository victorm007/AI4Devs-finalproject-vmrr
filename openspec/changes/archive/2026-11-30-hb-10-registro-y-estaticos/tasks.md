# Tasks

## 1. Tests en rojo

- [x] 1.1 `app/config/tests/test_registro.py`, con `test-writer`:
  - `test_los_loggers_de_apps_propagan_a_la_raiz` pasa a su Scenario modificado: `apps` con un `StreamHandler` a la salida estándar y `propagate` en `True`, la raíz sin manejadores y la marca una sola vez en la salida estándar, con `local` y `prod`;
  - agrega los 4 Scenarios de "Registro del contenedor sin trazas de Django";
  - el error de `django.request` se emite con `log_response` y un `RequestFactory` a `/inventario/entradas/?q=TEXTO_BUSCADO`, con una excepción encadenada;
  - los otros 2 casos que ya existen quedan sin cambios.

  Se verifica con `dtest config/tests/test_registro.py`.
- [x] 1.2 `tests/test_nginx.py` (nuevo), con `test-writer`:
  - "Los estáticos se revalidan": la `location /static/` tiene `alias /static/` y `expires -1`, y no tiene `add_header` ni `expires 7d`;
  - "El formato de acceso de nginx sin la query string": `log_format` usa `$request_method` y `$uri` y no las variables prohibidas, y `access_log` lo usa.

  Se verifica con `python -m pytest tests/test_nginx.py`.
- [x] 1.3 `tests/test_dockerfile.py` (nuevo), con `test-writer`: "El formato de acceso de Gunicorn sin la query string" sobre el `CMD` de `app/Dockerfile`, leído como JSON. Se verifica con `python -m pytest tests/test_dockerfile.py`.
- [x] 1.4 Comprobar el rojo de cada archivo por separado, con el motivo esperado:
  - `apps` sin manejadores y la raíz con `consola`;
  - en producción, el error de Django completo en la salida estándar;
  - 2 apariciones con `DEBUG`;
  - el `WARNING` de otra biblioteca en la salida estándar;
  - `expires 7d` y sin `log_format`;
  - el `CMD` sin `--access-logformat`.

  Los casos que ya existían siguen en verde.
- [x] 1.5 Congelar con `git add` y `sha256sum` los 3 archivos de tests.

## 2. Implementación

- [x] 2.1 `app/config/registro.py`: `FormatoSinDatos`, sin `extra` y con el tipo de cada excepción de la cadena y la pila `archivo:línea in función`, sin mensajes. Se verifica con `dtest config/tests/test_registro.py`.
- [x] 2.2 `app/config/settings/base.py`, `LOGGING`:
  - la raíz sin manejadores;
  - `consola` en `apps`;
  - el manejador `errores_sin_datos` (salida de errores, `ERROR`, `RequireDebugFalse`, `FormatoSinDatos`) en `django.request`.

  Se verifica con `dtest config/tests/test_registro.py`.
- [x] 2.3 `app/Dockerfile`: `--access-logformat` en el `CMD`. Se verifica con `python -m pytest tests/test_dockerfile.py`.
- [x] 2.4 `nginx/default.conf`: `log_format sin_consulta`, `access_log` y `expires -1` en `/static/`. Se verifica con `python -m pytest tests/test_nginx.py`.
- [x] 2.5 Regresión de `caplog`: `dtest apps/inventario/tests/test_services.py apps/conteos/tests/test_services.py`.

## 3. Verificación y cierre

- [x] 3.1 La huella intacta: `sha256sum -c`, y `git status` sin cambios fuera del plan en los tests.
- [x] 3.2 La suite:
  - `dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80`;
  - `python -m pytest tests -q`;
  - `python scripts/verificar.py` y `python scripts/verificar.py --herramientas`;
  - `dj makemigrations --check --dry-run`.
- [x] 3.3 En vivo, después de `docker compose up -d --build` y `docker compose restart nginx`:
  - `curl -skI https://localhost/static/css/app.css` responde `200` con `Cache-Control: no-cache`, `Strict-Transport-Security` y `Content-Security-Policy`, y con su `ETag` en `If-None-Match`, `304`;
  - `https://localhost/static/admin/css/base.css` sigue con `Expires`;
  - `curl -sk -e 'https://localhost/existencias/?q=ZZORIGEN' 'https://localhost/existencias/?q=ZZMARCA'`, y `docker compose logs --since 2m nginx web` registra `/existencias/` y no contiene `ZZMARCA` ni `ZZORIGEN`;
  - `docker compose exec web python manage.py check --deploy` no introduce avisos nuevos.
- [x] 3.4 Documentación:
  - `readme.md` (TK-02, punto 6, y la tabla de `config/settings/base.py`) y la línea de `LOGGING` de `CLAUDE.md`;
  - en `docs/tickets/pendientes.md`, quitar las 2 filas y anotar el registro de errores de nginx (los `502`);
  - en la sección 0.5 de la guía de HB-10, pasar las 2 filas a "Cerrados", con su evidencia;
  - `python .claude/hooks/bloquear_secretos.py --escanear-repo` da `0 hallazgo(s)`.
- [x] 3.5 `openspec validate hb-10-registro-y-estaticos --strict` y `/openspec-verify-change hb-10-registro-y-estaticos`.

## Workflow follow-up

- `/openspec-archive-change hb-10-registro-y-estaticos`, con la sincronización de las specs.
- `/commit` y `/push`, cuando el usuario los pida.
