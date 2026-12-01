# Registros sin datos personales en PostgreSQL, en los errores y en los avisos (HB-10, antes de la parte B)

**Historia:** — (habilitador de EP-01) · **Ticket:** HB-10 · **Épica:** EP-01

## Why

`hb-10-registro-y-estaticos` quitó los datos personales de los registros de la aplicación y de los de acceso, pero su revisión acotada (`9dbf793`, PR #3) encontró fugas que ese cambio no cubría (`docs/tickets/pendientes.md`, sección HB-10). La parte B de HB-10 pone datos reales en el servidor del hogar (ADR-0026), así que antes hay que cerrarlas:

- **M1:** PostgreSQL escribe el `DETAIL` (`Key (nombre)=(…)`) y la consulta de cada error, con los valores literales. Además, el registro de errores de nginx anota la petición con la *query string* y el `Referer` en cualquier error.
- **m1:** `FormatoConDatos` (logger `apps`) imprime la traza estándar, con el mensaje de la excepción. TK-05 prevé `logger.error(..., exc_info=exc)` en `apps.api`.
- **m4:** los avisos de las bibliotecas salen por `logging.lastResort`, y con `exc_info` su traza saldría completa.
- **m2 y m6:** faltan tests de `FormatoSinDatos`, y el de nginx es una lista negra.
- ***nit*:** `FormatoSinDatos` no muestra la pila de las excepciones encadenadas.

## What Changes

- **`docker-compose.yml`:** `db` arranca con `postgres -c log_error_verbosity=terse -c log_min_error_statement=panic`. Así su registro solo conserva la línea `ERROR` (con el nombre de la restricción), sin el `DETAIL` ni la consulta.
- **`nginx/default.conf`:** cada `server` lleva `error_log /var/log/nginx/error.log crit;`. Las líneas de nivel `error` (un `404` de `/static/`, un `502`, un `413`) dejan de escribirse con la petición. Los mensajes de arranque de nginx (contexto `main`) siguen en `notice`.
- **`app/config/registro.py`:**
  - `FormatoConDatos` formatea las excepciones como `FormatoSinDatos`: tipo, `(mensaje omitido)` y pila, y conserva los datos de `extra`;
  - `FormatoSinDatos` muestra la pila de cada excepción de la cadena, no solo la de la principal.
- **`LOGGING` (`app/config/settings/base.py`):** la raíz tiene el manejador `avisos_sin_datos` (salida de errores, `WARNING`, `FormatoSinDatos`), con un filtro que deja fuera los registros de `apps` y de `django`, que ya tienen los suyos. Así los avisos de las bibliotecas ya no dependen de `logging.lastResort`.
- **Tests:**
  - `app/config/tests/test_registro.py`: la raíz, las excepciones en `apps`, los avisos con excepción y los casos borde de los formateadores, en proceso;
  - `tests/test_nginx.py`: lista blanca de variables del `log_format` y `error_log` en cada `server`;
  - `tests/test_compose.py`: el `command` de `db`.
- **Fuera de alcance:**
  - el registro de errores de Gunicorn (`gunicorn.error`, "Error handling request" con `req.uri`): riesgo aceptado, porque solo aparece con un error fuera de Django;
  - las rutas con caracteres de control (`%0a`, m5): riesgo aceptado;
  - el resto de la parte B.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: en el requisito "Registro de eventos sin datos personales", el Scenario de la propagación ya no exige que la raíz no tenga manejadores, sino que ninguno escriba 2 veces los eventos de `apps`. Se agrega el de una excepción registrada en `apps`.
- `infraestructura`:
  - "Registros de acceso sin la query string" agrega el registro de errores de nginx y la lista blanca;
  - requisitos nuevos "Avisos de las bibliotecas sin datos", "Formato de los errores sin datos" y "Registro de PostgreSQL sin valores de las filas".

## Impact

- **Código:**
  - `docker-compose.yml` (`db`);
  - `nginx/default.conf`;
  - `app/config/registro.py`;
  - `app/config/settings/base.py`.
- **Tests:**
  - `app/config/tests/test_registro.py`;
  - `tests/test_nginx.py`;
  - `tests/test_compose.py`;
  - los de `caplog` de `inventario` y `conteos`, como regresión.
- **Documentación:**
  - las specs de `inventario` e `infraestructura`;
  - `readme.md` (la fila de privacidad y su anexo en `02-arquitectura.md`) y `CLAUDE.md`;
  - `docs/tickets/pendientes.md` (las filas de HB-10 y la de TK-05) y la sección 0.5 de la guía de HB-10.
- **Puntos de integración:** ninguno cambia de contrato.
- **ADR:**
  - ADR-0026 (el despliegue en el servidor del hogar);
  - ADR-0005: PostgreSQL sigue siendo la última barrera; sus mensajes de error a la aplicación no cambian, solo lo que escribe en su registro;
  - ninguno se contradice.
