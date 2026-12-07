# Design

## Context

- `hb-10-registro-y-estaticos` dejó:
  - `consola` (salida estándar, `FormatoConDatos`) en el logger `apps`;
  - la raíz en `WARNING` y sin manejadores;
  - `errores_sin_datos` (salida de errores, `ERROR`, `RequireDebugFalse`, `FormatoSinDatos`) en `django.request`;
  - los accesos de Gunicorn y nginx sin la *query string*.
- **PostgreSQL (`postgres:17-alpine`, sin `command`)** usa `log_error_verbosity=default` y `log_min_error_statement=error`. Lo comprobé en `db`: un `INSERT` duplicado deja `DETAIL: Key (nombre)=(ZZNOMBRE_RESIDENTE) already exists.` y `STATEMENT: … VALUES ('ZZNOMBRE_RESIDENTE')`. Con `terse` y `panic`, en la misma prueba, solo queda `ERROR: duplicate key value violates unique constraint "…"`.
- **nginx:** el `nginx.conf` de la imagen define `error_log /var/log/nginx/error.log notice;` en `main` (enlazado a la salida de errores). Las líneas de nivel `error` de una petición llevan `request: "GET /ruta?q=…"` y `referrer: "…"`.
- **`FormatoConDatos`** hereda `logging.Formatter.format`, que imprime la traza completa y la guarda en `exc_text`.
- **Gunicorn:** sus loggers (`gunicorn.error`, `gunicorn.access`) tienen manejadores propios y `propagate=False`, así que la raíz de Django no los ve.

## Goals / Non-Goals

**Goals:**
- Que ninguna salida de los contenedores lleve los valores de una fila ni el texto de una búsqueda, salvo los riesgos aceptados.
- Que los formateadores tengan tests de sus casos borde.

**Non-Goals:**
- `gunicorn.error` ("Error handling request" con `req.uri`). Solo aparece cuando la excepción sale de la aplicación WSGI, y Django las atrapa todas. Cambiarlo exigiría una clase de *logger* propia de Gunicorn.
- Escapar los caracteres de control de las rutas (m5).
- Los nombres de usuario que `axes` pone en el mensaje de sus avisos. Son operadores del Hogar, no Residentes, y sirven para auditar los bloqueos.

## Decisions

1. **`command` de `db`:** `["postgres", "-c", "log_error_verbosity=terse", "-c", "log_min_error_statement=panic"]`.
   - `terse` quita `DETAIL`, `HINT`, `QUERY` y `CONTEXT`, y `panic` quita `STATEMENT` de los errores. La línea `ERROR` conserva el nombre de la restricción (por ejemplo, `uq_existencia`), y con eso se ubica el fallo.
   - Lo que recibe la aplicación no cambia: psycopg sigue teniendo el `DETAIL` en la excepción, y `FormatoSinDatos` no lo imprime.
   - El entrypoint de la imagen pasa ese `command` a `postgres`, y la inicialización (`db/init/`) sigue igual.
   - El CI usa un contenedor de servicio con su propia configuración: no se ve afectado, y su registro no se publica.
   - *Alternativa descartada:* `ALTER SYSTEM` en `db/init/01_roles.sh`. Solo aplica a un volumen nuevo, y el servidor del hogar y los volúmenes de desarrollo ya existen.
2. **`error_log /var/log/nginx/error.log crit;` en cada `server`.**
   - Para los errores de una petición, el `error_log` del `server` reemplaza al de `main`. El arranque y la configuración (contexto `main`) siguen en `notice`.
   - Se pierde el motivo de un `502` o un `504` ("upstream timed out"), pero el código queda en el registro de acceso, y la causa se ve en `docker compose logs web`.
   - *Alternativa descartada:* aceptar el riesgo. Un `404` de `/static/` o un `413` bastan para dejar la *query string* y el `Referer`.
3. **El formato de las excepciones en un solo lugar.**
   - `FormatoSinDatos.format` y `formatException` pasan a una clase base común (por ejemplo, `_ExcepcionSinMensaje`).
   - `FormatoConDatos` la usa y sigue agregando los datos de `extra` en `formatMessage`, porque `apps` solo manda identificadores.
   - `formatException` escribe, para cada excepción de la cadena (en el orden principal, causa, contexto…), su tipo, `(mensaje omitido)` y sus cuadros.
4. **El manejador `avisos_sin_datos` en la raíz.**
   - Va a la salida de errores, en `WARNING`, con `FormatoSinDatos` y el filtro nuevo `config.registro.SinAppsNiDjango`. El filtro descarta los registros cuyo `name` es `apps`, `django`, o empieza por `apps.` o `django.`.
   - `apps` y `django.request` ya tienen sus manejadores y propagan; sin el filtro saldrían 2 veces.
   - Los demás registros de Django no deben salir en producción: lo decidió la revisión acotada de `80a0702` (menor 1), y m3 de `9dbf793` lo dejó explícito en la spec. Con `DEBUG`, los escribe el `console` propio de Django.
   - `caplog` sigue viendo todo, porque cuelga de la raíz con su propio manejador.
   - *Alternativa descartada:* `propagate=False` en `apps` y `django`. Rompería `caplog` en los tests de `apps`.
5. **Tests.**
   - Los casos borde de los formateadores van en proceso, en `test_registro.py`, con un `logging.LogRecord` y `format()`, sin Django.
   - La raíz, `apps` con excepción y los avisos de las bibliotecas van en subproceso, como los demás.
   - `tests/test_nginx.py` cambia a lista blanca y agrega el `error_log`.
   - `tests/test_compose.py` lee el `command` de `db` en `docker compose config`.
   - Lo vivo (`db` y el `404` de nginx) se comprueba con `docker compose logs`.

## Risks / Trade-offs

- [El registro de `db` ya no dice qué valor chocó] → El nombre de la restricción y la hora bastan para ubicar el error. El valor se consulta en el propio servidor si hace falta (`make restore-ensayo`).
- [nginx deja de escribir los errores de las peticiones] → El código de estado queda en el registro de acceso, y la causa de un `5xx` está en el de `web`.
- [Cambiar los tests congelados de `hb-10-registro-y-estaticos`] → Es un cambio nuevo, con su propia huella. Los Scenarios modificados lo explican.

## Migration Plan

- En desarrollo: `docker compose up -d` recrea `db` con el nuevo `command`, sin tocar el volumen. Después, `docker compose restart nginx`.
- En el servidor del hogar llega con el primer despliegue (parte B).
- Para volver atrás, se revierte el commit y se recrea `db`.
