## ADDED Requirements

### Requirement: Registro del contenedor sin trazas de Django

En producción, un error de `django.request` DEBE (MUST) salir una sola vez en la salida de errores de `web`, con la ruta, el tipo de cada excepción de la cadena y su pila (archivo, línea y función), y NO DEBE (MUST NOT) llevar el mensaje de las excepciones (el `DETAIL` de psycopg trae valores de la fila) ni los datos de la petición. Con `DEBUG`, DEBE (MUST) salir completo una sola vez. Los demás registros de Django NO DEBEN (MUST NOT) salir en producción.

#### Scenario: En producción, un error de Django deja su tipo y su pila sin el mensaje (revisión acotada de 80a0702, menor 1)

- **GIVEN** la configuración de producción
- **WHEN** `django.request` registra un `ERROR` para un `POST` a `/inventario/entradas/?q=TEXTO_BUSCADO`, con una excepción cuyo mensaje dice `DATO_DE_LA_FILA`, causada por otra cuyo mensaje dice `DATO_DE_LA_CAUSA`
- **THEN** la salida de errores muestra una sola vez la ruta `/inventario/entradas/`, los tipos de las 2 excepciones y la función donde se lanzó la primera
- **AND** ninguna salida contiene `DATO_DE_LA_FILA`, `DATO_DE_LA_CAUSA` ni `TEXTO_BUSCADO`

#### Scenario: Los demás registros de Django no salen en producción (revisión acotada de 80a0702, menor 1)

- **GIVEN** la configuración de producción
- **WHEN** `django.security` registra un `ERROR` y `django.request` un `WARNING` (un `404`)
- **THEN** ninguno de los 2 mensajes aparece en la salida estándar ni en la de errores

#### Scenario: Con DEBUG, un error de Django sale una sola vez (revisión acotada de 80a0702, menor 1)

- **GIVEN** la configuración de desarrollo con `DEBUG=True`
- **WHEN** `django.request` registra un `ERROR`
- **THEN** el mensaje aparece exactamente una vez entre la salida estándar y la de errores

#### Scenario: Las demás bibliotecas avisan por la salida de errores (HB-10, antes de la parte B)

- **GIVEN** la configuración de desarrollo y la de producción
- **WHEN** un logger que no es de `apps` ni de Django registra un `INFO` y un `WARNING`
- **THEN** el `INFO` no aparece en ninguna salida
- **AND** el `WARNING` aparece en la salida de errores y no en la estándar

### Requirement: Registros de acceso sin la query string

Los registros de acceso de Gunicorn y de nginx DEBEN (MUST) anotar el método, la ruta y el código de cada petición, y NO DEBEN (MUST NOT) anotar la *query string* ni el `Referer`: una búsqueda puede llevar el nombre de un Residente (LFPDPPP).

#### Scenario: El formato de acceso de Gunicorn sin la query string (HB-10, antes de la parte B)

- **GIVEN** el `CMD` de `app/Dockerfile`
- **WHEN** se lee su `--access-logformat`
- **THEN** usa el método y la ruta sin la *query string* (`%(m)s` y `%(U)s`), y no usa la línea completa (`%(r)s`), la *query string* (`%(q)s`) ni el `Referer` (`%(f)s`)

#### Scenario: El formato de acceso de nginx sin la query string (HB-10, antes de la parte B)

- **GIVEN** `nginx/default.conf`
- **WHEN** se lee el formato de su `access_log`
- **THEN** usa `$request_method` y `$uri`, y no usa `$request`, `$request_uri`, `$args`, `$query_string` ni `$http_referer`

#### Scenario: Una búsqueda no deja su texto en los registros (HB-10, antes de la parte B)

- **GIVEN** los servicios `web` y `nginx` corriendo
- **WHEN** se pide `https://localhost/existencias/?q=ZZMARCA` con el `Referer` `https://localhost/existencias/?q=ZZORIGEN`
- **THEN** `docker compose logs nginx web` registra la petición a `/existencias/` y no contiene `ZZMARCA` ni `ZZORIGEN`

## MODIFIED Requirements

### Requirement: Estáticos servidos por nginx

`nginx` DEBE (MUST) servir `/static/` desde el volumen `static`, sin pasar por Django, con `Cache-Control: no-cache`, para que el navegador revalide cada archivo y una corrección llegue en la siguiente carga. Esa `location` NO DEBE (MUST NOT) tener `add_header`, para heredar las cabeceras de seguridad del `server`.

#### Scenario: CSS del panel servido por nginx (HB-04, criterio 3)

- **GIVEN** `collectstatic` ejecutado en `web`
- **WHEN** se pide `https://localhost/static/admin/css/base.css`
- **THEN** la respuesta es `200` y trae la cabecera `Expires` que agrega nginx

#### Scenario: Los estáticos se revalidan (revisión de TK-03, menor 9)

- **GIVEN** `nginx/default.conf`
- **WHEN** se lee su `location /static/`
- **THEN** tiene `expires -1` y no tiene `add_header`

#### Scenario: Una corrección de app.css llega en la siguiente carga (revisión de TK-03, menor 9)

- **GIVEN** el servicio `nginx` corriendo y `collectstatic` ejecutado
- **WHEN** se pide `https://localhost/static/css/app.css` y después otra vez con su `ETag` en `If-None-Match`
- **THEN** la primera respuesta es `200` con `Cache-Control: no-cache`, `Strict-Transport-Security` y `Content-Security-Policy`
- **AND** la segunda es `304`
