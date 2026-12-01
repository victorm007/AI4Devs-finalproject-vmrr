# Design

## Context

- **`LOGGING`** (`app/config/settings/base.py`, TK-02) pone el manejador `consola` (salida estándar, formateador `config.registro.FormatoConDatos`) en la raíz, en `WARNING`. El logger `apps` está en `INFO` y propaga.
- **Django** aplica antes su `DEFAULT_LOGGING`, con `disable_existing_loggers: False`. El logger `django` tiene `console` (salida de errores, solo con `DEBUG`) y `mail_admins` (solo sin `DEBUG`; sin `ADMINS` no envía nada).
  - Con el `LOGGING` de hoy, un error de `django.request` sale por la raíz en producción, con su traza completa, y sale 2 veces con `DEBUG`.
  - Django lo registra con `log_response`: el mensaje lleva `request.path`, sin la *query string*, y en `extra` van `status_code` y `request`. El `repr` de `request` sí incluye la *query string*, y `FormatoConDatos` imprimiría ese `extra`.
- **Gunicorn** (`CMD` de `app/Dockerfile`; `docker-compose.yml` no lo cambia, así que vale para desarrollo, el CI y producción) registra los accesos en la salida estándar con su formato por omisión. Ese formato incluye la línea completa de la petición (`%(r)s`, con la *query string*) y el `Referer` (`%(f)s`).
- **nginx** usa el formato `main` de su imagen (`$request` y `$http_referer`) y lo escribe en la salida estándar. `conf.d/default.conf` se incluye dentro del bloque `http`, así que puede definir su propio `log_format`.
- **`nginx/default.conf`** sirve `/static/` con `expires 7d` y sin `add_header`, y hereda las 5 cabeceras de seguridad del `server`.
- **Tests:** `app/config/tests/test_proxy.py` lee `nginx/default.conf`, pero se omite dentro de `web`. `tests/test_compose.py` prueba `docker-compose.yml` desde el equipo.

## Goals / Non-Goals

**Goals:**
- Que en producción el registro de los contenedores no contenga datos personales: ni los valores de una fila que vengan en una excepción, ni el texto de una búsqueda.
- Que un `500` en producción se pueda ubicar: la ruta, el tipo de cada excepción y la línea de código donde falló.
- Que una corrección de un estático propio llegue en la siguiente carga, sin renombrar archivos.

**Non-Goals:**
- Un destino aparte para los errores (correo, archivo o servicio externo).
- Nombres con huella para los estáticos.
- El registro de errores de nginx: cuando `web` no responde (`502`), su línea incluye la petición con la *query string*. Queda como riesgo aceptado.

## Decisions

1. **La raíz sin manejadores, y `consola` en `apps` (con `propagate: True`).**
   - Así cada registro de `apps` sale una sola vez, y `caplog`, que cuelga de la raíz, lo sigue capturando.
   - Lo comprobé en `web`: con la raíz sin manejadores, el `WARNING` de una biblioteca va a la salida de errores (el `logging.lastResort` de Python), y un error de Django sale una sola vez con `DEBUG`.
   - *Alternativas descartadas:*
     - `NullHandler` en la raíz: silenciaría los avisos de las bibliotecas.
     - `propagate: False` en `apps`: `caplog` dejaría de verlo.
2. **`django.request` en producción, con tipo y pila pero sin mensaje.** El logger `django.request` tiene el manejador `errores_sin_datos`:
   - va a la salida de errores, en nivel `ERROR`;
   - lleva el filtro `django.utils.log.RequireDebugFalse`: con `DEBUG` lo escribe completo, una vez, el manejador propio de Django;
   - usa el formateador nuevo `config.registro.FormatoSinDatos`.

   El formateador escribe `%(levelname)s %(name)s %(message)s`, sin los datos de `extra` (`request` trae la *query string*). En lugar de la traza escribe, para cada excepción de la cadena (`__cause__` y `__context__`), su tipo con el módulo y `(mensaje omitido)`, y los cuadros de la pila de la primera como `archivo:línea in función`, sin el texto de la línea ni las variables.

   Los `WARNING` de `django.request` (los `4xx`) no llegan a ese manejador porque está en `ERROR`, y `django.security` no tiene manejador en producción.

   *Alternativas descartadas:*
   - Un filtro que borre patrones del mensaje: el dato puede venir con cualquier forma.
   - Que en producción no salga nada: no se podría ubicar un `500` que no se reproduce con el mock.
3. **Formato de acceso sin la *query string* ni el `Referer`.**
   - **Gunicorn:** `--access-logformat '%(h)s %(l)s %(u)s %(t)s "%(m)s %(U)s %(H)s" %(s)s %(b)s "%(a)s"'` en el `CMD`.
   - **nginx:** `log_format sin_consulta '$remote_addr - $remote_user [$time_local] "$request_method $uri $server_protocol" $status $body_bytes_sent "$http_user_agent"'` y `access_log /var/log/nginx/access.log sin_consulta;` en `default.conf`.

   La *query string* sí lleva nombres de Residentes. El buscador de Residentes del panel (`/admin/entidades/residente/?q=…`) busca por apellido y nombre, y el de Existencias (`?q=`), aunque solo busca medicamentos, registra lo que se escriba. Además, cualquier parámetro futuro podría llevar un dato personal, y para depurar basta con la ruta.
4. **`expires -1` en `/static/`, sin `ManifestStaticFilesStorage`.**
   - `expires -1` envía `Cache-Control: no-cache`, y el navegador revalida con `ETag` o `Last-Modified` (`304`).
   - `expires` no es `add_header`, así que la `location` sigue heredando las cabeceras de seguridad.
   - *Descartada:* `ManifestStaticFilesStorage`. La comprobé y `collectstatic` falla con `ValueError: The file 'css/vendor/bootstrap.min.css.map' could not be found`, porque los archivos de `vendor/` apuntan a mapas que no están en el repositorio y no se reformatean.
5. **Tests.**
   - Los del registro siguen en subprocesos (`app/config/tests/test_registro.py`), y el error de `django.request` se emite con `django.utils.log.log_response` y un `RequestFactory`, como lo hace Django.
   - `tests/test_nginx.py` (los estáticos y el formato de acceso) y `tests/test_dockerfile.py` (el `CMD` de Gunicorn) leen los archivos como texto, sin Django, y corren en el equipo y en el *job* `herramientas`.
   - Lo vivo (`304` y los registros sin la búsqueda) se comprueba con `curl` y `docker compose logs`.

## Risks / Trade-offs

- [Sin el mensaje de la excepción, algunos errores son más difíciles de entender] → El tipo, la ruta y la línea ubican el fallo. Después se reproduce con el mock y `DEBUG`, o, si depende de los datos reales, se consulta en el propio servidor con `make restore-ensayo` (`hogar_ensayo`), sin sacar los datos.
- [Los `WARNING` de las bibliotecas dependen de `logging.lastResort`] → Un test fija que salen por la salida de errores.
- [El registro de errores de nginx conserva la *query string* en sus líneas de `502`] → Solo pasa cuando `web` no responde. Queda en `docs/tickets/pendientes.md`.
- [`no-cache` agrega una petición condicional por estático en cada carga] → Es aceptable en la red del hogar.

## Migration Plan

- En desarrollo: `docker compose up -d --build` (el `CMD` de la imagen cambia) y `docker compose restart nginx`.
- En el servidor del hogar (parte B), llega con el primer despliegue.
- Para volver atrás, se revierte el commit y se reconstruye.
