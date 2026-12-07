## ADDED Requirements

### Requirement: Avisos de las bibliotecas sin datos

Los `WARNING` y `ERROR` de los loggers que no son de `apps` ni de `django` DEBEN (MUST) salir una sola vez en la salida de errores, por un manejador de la raíz con el mismo formato que los errores de `django.request`: sin el mensaje de sus excepciones ni los datos de `extra`. Ese manejador NO DEBE (MUST NOT) escribir los registros de `apps` ni de `django`.

#### Scenario: Un aviso con su excepción sale sin el mensaje (revisión acotada de 9dbf793, m4)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** el logger `otra.biblioteca` registra un `WARNING` con `exc_info` de una excepción cuyo mensaje dice `DATO_DE_LA_BIBLIOTECA`, y con `extra` `{"usuario": "DATO_DEL_EXTRA"}`
- **THEN** la salida de errores muestra una sola vez el aviso, el tipo de la excepción seguido de `(mensaje omitido)` y su pila
- **AND** ninguna salida contiene `DATO_DE_LA_BIBLIOTECA` ni `DATO_DEL_EXTRA`

#### Scenario: El manejador de la raíz no repite los registros de Django (revisión acotada de 9dbf793, m4)

- **GIVEN** la configuración de producción
- **WHEN** `django.request` registra un `ERROR` y `django.security` un `ERROR`
- **THEN** el de `django.request` aparece una sola vez y el de `django.security` no aparece

### Requirement: Formato de los errores sin datos

El formato de los errores sin datos DEBE (MUST) escribir, por cada excepción de la cadena, su tipo seguido de `(mensaje omitido)` y su pila (`archivo:línea in función`), sin repetir una excepción, y NO DEBE (MUST NOT) escribir el mensaje de ninguna excepción, el texto de las líneas ni la traza que otro manejador haya guardado en el registro.

#### Scenario: La pila de cada excepción de la cadena (revisión acotada de 9dbf793, nit)

- **GIVEN** una excepción lanzada en la función `de_la_causa` y otra lanzada en `de_la_principal` con `raise … from` la primera
- **WHEN** se formatea un registro con esa cadena
- **THEN** aparecen los 2 tipos con `(mensaje omitido)`, un cuadro `in de_la_principal` y otro `in de_la_causa`

#### Scenario: Una cadena con un ciclo termina (revisión acotada de 9dbf793, m2)

- **GIVEN** 2 excepciones que se tienen una a la otra como `__context__`
- **WHEN** se formatea un registro con la primera
- **THEN** el formato termina y cada tipo aparece una sola vez

#### Scenario: raise from None no muestra el contexto (revisión acotada de 9dbf793, m2)

- **GIVEN** una excepción lanzada con `raise … from None` mientras se manejaba otra
- **WHEN** se formatea un registro con ella
- **THEN** solo aparece su tipo, no el de la que se manejaba

#### Scenario: Sin excepción no se agrega nada (revisión acotada de 9dbf793, m2)

- **GIVEN** un registro con `exc_info` en `(None, None, None)`
- **WHEN** se formatea
- **THEN** la salida es solo la línea del mensaje

#### Scenario: La pila del registro sin el texto de las líneas (revisión acotada de 9dbf793, m2)

- **GIVEN** un registro con `stack_info` cuyo texto de línea dice `DATO_DE_LA_LINEA`
- **WHEN** se formatea
- **THEN** aparecen los cuadros como `archivo:línea in función` y no aparece `DATO_DE_LA_LINEA`

#### Scenario: No usa la traza que guardó otro manejador (revisión acotada de 9dbf793, m2)

- **GIVEN** un registro con una excepción cuyo mensaje dice `DATO_DE_LA_FILA`, ya formateado por un `logging.Formatter` estándar, que guardó la traza en `exc_text`
- **WHEN** se formatea con el formato sin datos
- **THEN** la salida no contiene `DATO_DE_LA_FILA`
- **AND** el formato sin datos no cambia `exc_text`

### Requirement: Registro de PostgreSQL sin valores de las filas

El servicio `db` DEBE (MUST) arrancar con `log_error_verbosity=terse` y `log_min_error_statement=panic`, para que su registro de un error no lleve el `DETAIL` (los valores de la fila) ni la consulta, que con psycopg 3 lleva los valores literales.

#### Scenario: Los parámetros de db en docker compose (revisión acotada de 9dbf793, M1)

- **GIVEN** `docker-compose.yml`
- **WHEN** se ejecuta `docker compose config`
- **THEN** el `command` de `db` es `postgres` con `-c log_error_verbosity=terse` y `-c log_min_error_statement=panic`

#### Scenario: Un error de restricción no deja el valor en el registro de db (revisión acotada de 9dbf793, M1)

- **GIVEN** el servicio `db` corriendo con esos parámetros
- **WHEN** se inserta 2 veces `ZZNOMBRE_RESIDENTE` en una columna única
- **THEN** `docker compose logs db` registra el `ERROR` de la restricción y no contiene `ZZNOMBRE_RESIDENTE` ni la consulta

## MODIFIED Requirements

### Requirement: Registros de acceso sin la query string

Los registros de acceso de Gunicorn y de nginx DEBEN (MUST) anotar el método, la ruta y el código de cada petición, y NO DEBEN (MUST NOT) anotar la *query string* ni el `Referer`: una búsqueda puede llevar el nombre de un Residente (LFPDPPP). El registro de errores de nginx NO DEBE (MUST NOT) escribir las líneas de las peticiones (nivel `crit` en cada `server`).

#### Scenario: El formato de acceso de Gunicorn sin la query string (HB-10, antes de la parte B)

- **GIVEN** el `CMD` de `app/Dockerfile`
- **WHEN** se lee su `--access-logformat`
- **THEN** usa el método y la ruta sin la *query string* (`%(m)s` y `%(U)s`), y no usa la línea completa (`%(r)s`), la *query string* (`%(q)s`) ni el `Referer` (`%(f)s`)

#### Scenario: El formato de acceso de nginx sin la query string (HB-10, antes de la parte B)

- **GIVEN** `nginx/default.conf`
- **WHEN** se lee el formato de su `access_log`
- **THEN** usa `$request_method` y `$uri`, y solo variables de la lista blanca: `$remote_addr`, `$remote_user`, `$time_local`, `$request_method`, `$uri`, `$server_protocol`, `$status`, `$body_bytes_sent` y `$http_user_agent` (revisión acotada de `9dbf793`, m6)

#### Scenario: Una búsqueda no deja su texto en los registros (HB-10, antes de la parte B)

- **GIVEN** los servicios `web` y `nginx` corriendo
- **WHEN** se pide `https://localhost/existencias/?q=ZZMARCA` con el `Referer` `https://localhost/existencias/?q=ZZORIGEN`
- **THEN** `docker compose logs nginx web` registra la petición a `/existencias/` y no contiene `ZZMARCA` ni `ZZORIGEN`

#### Scenario: El registro de errores de nginx en cada server (revisión acotada de 9dbf793, M1)

- **GIVEN** `nginx/default.conf`
- **WHEN** se lee cada bloque `server`
- **THEN** cada uno tiene su propio `error_log` en nivel `crit`, y no hay ninguno fuera de los `server`

#### Scenario: Un error de nginx no deja la búsqueda (revisión acotada de 9dbf793, M1)

- **GIVEN** el servicio `nginx` corriendo
- **WHEN** se pide `https://localhost/static/no-existe.css?q=ZZERROR` con el `Referer` `https://localhost/existencias/?q=ZZORIGEN2`
- **THEN** la respuesta es `404` y `docker compose logs nginx` no contiene `ZZERROR` ni `ZZORIGEN2`
