# infraestructura Specification

## Purpose

Define los contenedores, la red, la configuración por entorno y los roles de base de datos sobre los que corre la aplicación, en cualquier entorno.

## Requirements

### Requirement: Servicio de base de datos disponible

El servicio `db` DEBE (MUST) correr PostgreSQL 17 con la imagen `postgres:17-alpine`, en la red `backend`, y reportarse sano solo cuando ya acepta conexiones por TCP.

#### Scenario: Arranque sano en menos de 30 segundos (HB-01, criterio 1)

- **GIVEN** un archivo `.env` con las variables requeridas
- **WHEN** se ejecuta `docker compose up -d db`
- **THEN** el servicio `db` queda en estado `healthy` en menos de 30 segundos

#### Scenario: Sano significa que ya responde por TCP (readme 2.4.1, orden de arranque)

- **GIVEN** un volumen `pgdata` nuevo
- **WHEN** el servicio `db` se reporta `healthy`
- **THEN** `app_user` se conecta por TCP de inmediato

#### Scenario: Definición del servicio (HB-01, descripción técnica)

- **GIVEN** el servicio `db` en ejecución
- **WHEN** se inspecciona el contenedor
- **THEN** usa la imagen `postgres:17-alpine`
- **AND** guarda sus datos en el volumen `pgdata`
- **AND** está conectado a la red `backend`
- **AND** monta `db/init/` en `/docker-entrypoint-initdb.d/` en solo lectura

### Requirement: Usuarios de base de datos

Al crear el volumen `pgdata`, el servicio `db` DEBE (MUST) crear los usuarios `app_owner` y `app_user`. `app_owner` DEBE (MUST) tener `CREATEDB` solo si `DB_OWNER_CREATEDB=true`.

#### Scenario: Usuarios en desarrollo (HB-01, criterio 2)

- **GIVEN** un volumen nuevo y `DB_OWNER_CREATEDB=true`
- **WHEN** se consultan los usuarios con `\du`
- **THEN** `app_owner` aparece con `Create DB`
- **AND** `app_user` aparece sin atributos

#### Scenario: Sin CREATEDB fuera de desarrollo (HB-01, descripción técnica)

- **GIVEN** un volumen nuevo y `DB_OWNER_CREATEDB=false`
- **WHEN** se consultan los atributos de `app_owner`
- **THEN** `app_owner` no tiene `CREATEDB`

### Requirement: Dueño de la base y del esquema

`app_owner` DEBE (MUST) ser dueño de la base `hogar` y del esquema `public`.

#### Scenario: Dueños de la base y del esquema (HB-01, criterio 3)

- **GIVEN** el servicio `db` recién inicializado
- **WHEN** se consultan los dueños de la base `hogar` y del esquema `public`
- **THEN** el dueño de los 2 es `app_owner`

### Requirement: Autenticación de la aplicación por contraseña

`app_user` DEBE (MUST) autenticarse por TCP con la contraseña definida en `.env`, y una contraseña distinta DEBE (MUST) ser rechazada.

#### Scenario: Contraseña correcta por TCP (HB-01, criterio 4)

- **GIVEN** el servicio `db` sano
- **WHEN** `app_user` se conecta por TCP desde una dirección que no es de loopback, con la contraseña de `.env`
- **THEN** `SELECT current_user` devuelve `app_user`

#### Scenario: Contraseña incorrecta por TCP (HB-01, criterio 4)

- **GIVEN** el servicio `db` sano
- **WHEN** `app_user` se conecta por TCP desde una dirección que no es de loopback, con otra contraseña
- **THEN** la conexión se rechaza con `password authentication failed`

### Requirement: La aplicación no crea tablas

`app_user` NO DEBE (MUST NOT) poder crear tablas en el esquema `public`.

#### Scenario: Creación de tabla rechazada (HB-01, criterio 4)

- **GIVEN** una sesión conectada como `app_user`
- **WHEN** ejecuta `CREATE TABLE prueba (id int)`
- **THEN** PostgreSQL responde `permission denied for schema public`

### Requirement: Inicialización idempotente

El script `01_roles.sh` DEBE (MUST) poder ejecutarse de nuevo sobre una base ya inicializada sin dar error.

#### Scenario: Segunda ejecución del script (HB-01, criterio 5)

- **GIVEN** una base donde `01_roles.sh` ya se ejecutó
- **WHEN** se ejecuta `01_roles.sh` por segunda vez
- **THEN** termina sin error

### Requirement: PostgreSQL sin puertos publicados

El servicio `db` NO DEBE (MUST NOT) publicar ningún puerto al host.

#### Scenario: Puerto 5432 sin publicar (HB-01, criterio 6)

- **GIVEN** el servicio `db` en ejecución
- **WHEN** se ejecuta `docker compose port db 5432`
- **THEN** no se muestra ningún puerto publicado

### Requirement: Persistencia de los datos

Los datos DEBEN (MUST) conservarse cuando el servicio `db` se reinicia.

#### Scenario: Datos después de un reinicio (HB-01, criterio 6)

- **GIVEN** una tabla creada por `app_owner`
- **WHEN** se ejecuta `docker compose restart db`
- **AND** el servicio vuelve a estar `healthy`
- **THEN** la tabla sigue existiendo

### Requirement: Contraseñas obligatorias

Docker Compose DEBE (MUST) detenerse con un mensaje claro si falta una contraseña, en lugar de arrancar con una contraseña vacía.

#### Scenario: Falta una contraseña (HB-01, descripción técnica)

- **GIVEN** una configuración sin `POSTGRES_PASSWORD`, sin `DB_OWNER_PASSWORD` o sin `DB_APP_PASSWORD`
- **WHEN** se ejecuta `docker compose config`
- **THEN** el comando falla
- **AND** el mensaje nombra la variable que falta

### Requirement: Secretos fuera del repositorio

El archivo `.env` NO DEBE (MUST NOT) versionarse, y `.env.example` DEBE (MUST) contener solo valores de ejemplo.

#### Scenario: Archivos de entorno (HB-01, definición de hecho)

- **GIVEN** el repositorio con los archivos del ticket
- **WHEN** se revisan `.env` y `.env.example`
- **THEN** Git ignora `.env`
- **AND** las 3 contraseñas de `.env.example` son valores de ejemplo `cambia-esto`

### Requirement: Script de inicio ejecutable en Linux

`db/init/01_roles.sh` DEBE (MUST) versionarse con fin de línea LF y permiso de ejecución.

#### Scenario: Fin de línea LF (HB-01, definición de hecho)

- **GIVEN** el archivo `db/init/01_roles.sh`
- **WHEN** se revisa su contenido y `.gitattributes`
- **THEN** el archivo no contiene CRLF
- **AND** `.gitattributes` fuerza LF en los `.sh`

#### Scenario: Permiso de ejecución en Git (HB-01, definición de hecho)

- **GIVEN** `db/init/01_roles.sh` agregado al índice de Git
- **WHEN** se ejecuta `git ls-files -s db/init/01_roles.sh`
- **THEN** el modo del archivo es `100755`

### Requirement: Servicio web disponible

El servicio `web` DEBE (MUST) arrancar después de que `db` esté sana y atender peticiones con Gunicorn en el puerto 8000.

#### Scenario: Arranque de los servicios (HB-02, criterio 1)

- **GIVEN** un archivo `.env` con las variables requeridas
- **WHEN** se ejecuta `docker compose up -d`
- **THEN** `db` queda `healthy`
- **AND** `web` queda corriendo sin reinicios

#### Scenario: Configuración de Django válida (HB-02, criterio 1)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se ejecuta `python manage.py check` en `web`
- **THEN** la salida es `System check identified no issues (1 silenced).`

#### Scenario: Gunicorn atiende peticiones (HB-02, criterio 2)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se hace una petición a `http://localhost:8000/` desde el contenedor
- **THEN** la respuesta es `404`
- **AND** la cabecera `Server` indica `gunicorn`

#### Scenario: Definición del servicio web (HB-02, descripción técnica)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se inspecciona su configuración
- **THEN** está en las redes `frontend` y `backend`
- **AND** monta `./app` en `/app`, el volumen `static` en `/app/staticfiles` y `./docs/api` en `/docs/api`, de solo lectura (TK-05)
- **AND** espera a que `db` esté `healthy`

#### Scenario: El contrato de la API dentro del contenedor (TK-05, descripción técnica)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se lee `/docs/api/openapi.yaml` y se intenta crear un archivo en `/docs/api`
- **THEN** la primera línea es `openapi: 3.2.0`
- **AND** la escritura falla, porque el montaje es de solo lectura

### Requirement: Proceso web sin privilegios

El proceso del servicio `web` DEBE (MUST) correr con el usuario sin privilegios `django`.

#### Scenario: Usuario del proceso (HB-02, criterio 3)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se ejecuta `whoami` en `web` y se revisa el usuario del proceso principal
- **THEN** `whoami` responde `django`
- **AND** el proceso principal no corre como `root`

### Requirement: Servicio web sin puertos publicados

El servicio `web` NO DEBE (MUST NOT) publicar ningún puerto al host.

#### Scenario: Puerto 8000 sin publicar (HB-02, criterio 3)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se ejecuta `docker compose port web 8000`
- **THEN** no se muestra ningún puerto publicado

### Requirement: Acceso de web a la base de datos

El servicio `web` DEBE (MUST) alcanzar `db` por la red `backend` y NO DEBE (MUST NOT) recibir las contraseñas de PostgreSQL.

#### Scenario: web alcanza db (HB-02, criterio 4)

- **GIVEN** los servicios `web` y `db` corriendo
- **WHEN** `web` abre una conexión a `db:5432`
- **THEN** la conexión se establece

#### Scenario: web no recibe contraseñas de PostgreSQL (HB-02, criterio 4)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se revisan los nombres de sus variables de entorno
- **THEN** no existen `POSTGRES_PASSWORD`, `DB_OWNER_PASSWORD` ni `DB_APP_PASSWORD`

### Requirement: Clave secreta obligatoria

La aplicación NO DEBE (MUST NOT) arrancar sin `SECRET_KEY`.

#### Scenario: Compose sin SECRET_KEY (HB-02, criterio 5)

- **GIVEN** una configuración sin `SECRET_KEY`
- **WHEN** se ejecuta `docker compose config`
- **THEN** el comando falla con el mensaje `Falta SECRET_KEY en .env`

#### Scenario: Django sin SECRET_KEY (HB-02, descripción técnica)

- **GIVEN** un proceso de Django sin la variable `SECRET_KEY`
- **WHEN** se ejecuta `python manage.py check`
- **THEN** el comando falla con `KeyError: 'SECRET_KEY'`

### Requirement: Configuración de Django por entorno

La configuración de Django DEBE (MUST) separarse en `base`, `local` y `prod`, y tomar del entorno los valores que cambian entre entornos.

#### Scenario: Valores comunes (HB-02, descripción técnica)

- **GIVEN** la configuración activa de Django
- **WHEN** se consultan sus valores
- **THEN** `LANGUAGE_CODE` es `es-mx`, `TIME_ZONE` es `America/Mexico_City` y `USE_TZ` es verdadero
- **AND** la conexión `default` usa PostgreSQL (desde HB-03; antes, el backend `dummy`)

#### Scenario: DEBUG y ALLOWED_HOSTS desde el entorno (HB-02, descripción técnica)

- **GIVEN** las variables `DEBUG=True` y `ALLOWED_HOSTS=a.example,b.example`
- **WHEN** se carga la configuración `config.settings.local`
- **THEN** `DEBUG` es verdadero
- **AND** `ALLOWED_HOSTS` contiene `a.example` y `b.example`

#### Scenario: Producción sin DEBUG (readme 2.5)

- **GIVEN** la variable `DEBUG=True`
- **WHEN** se carga la configuración `config.settings.prod`
- **THEN** `DEBUG` es falso

### Requirement: Imagen de producción

La imagen construida con `INSTALAR_DEV=false` NO DEBE (MUST NOT) contener las herramientas de desarrollo, y un cambio de código NO DEBE (MUST NOT) reinstalar las dependencias.

#### Scenario: Imagen sin herramientas de desarrollo (HB-02, criterio 6)

- **GIVEN** la imagen construida con `INSTALAR_DEV=false`
- **WHEN** se buscan `pytest`, `ruff` y `djlint` en la imagen
- **THEN** ninguno está instalado
- **AND** la imagen corre con el usuario `django`

#### Scenario: Cambiar código no reinstala dependencias (HB-02, descripción técnica)

- **GIVEN** una imagen ya construida
- **WHEN** se reconstruye después de cambiar el contenido de un archivo `.py`
- **THEN** el paso que instala las dependencias sale de la caché
- **AND** el paso que copia el código se vuelve a ejecutar

### Requirement: Dependencias con versión fija

Todas las dependencias DEBEN (MUST) fijarse con `==`, con Django en la serie 5.2 y djLint en 1.50.4.

#### Scenario: Versiones fijas (HB-02, descripción técnica)

- **GIVEN** los archivos `requirements.txt` y `requirements-dev.txt`
- **WHEN** se revisan sus dependencias
- **THEN** cada una usa `==`
- **AND** Django pertenece a la serie 5.2 y djLint es 1.50.4

### Requirement: Calidad estática del proyecto

El código DEBE (MUST) pasar ruff, y djLint DEBE (MUST) leer su configuración de `pyproject.toml`.

#### Scenario: ruff sin errores (HB-02, definición de hecho)

- **GIVEN** el código de `app/`
- **WHEN** se ejecutan `ruff check .` y `ruff format --check .` en `web`
- **THEN** ninguno reporta errores

#### Scenario: djLint lee su configuración (HB-02, criterio 8)

- **GIVEN** `app/` sin plantillas
- **WHEN** se ejecuta `djlint . --check` en `web`
- **THEN** responde `No files to check!`
- **AND** las reglas ignoradas en `[tool.djlint]` no se reportan

#### Scenario: El verificador omite djLint sin plantillas (HB-02, criterio 8)

- **GIVEN** `app/` sin plantillas y el servicio `web` corriendo
- **WHEN** se ejecuta `python scripts/verificar.py`
- **THEN** termina sin errores
- **AND** informa que omite djLint

### Requirement: Variables de entorno de la aplicación

`.env.example` DEBE (MUST) documentar las variables del servicio `web`, y el `.env` local DEBE (MUST) poder cargarse en el shell.

#### Scenario: Archivos de entorno del servicio web (HB-02, descripción técnica)

- **GIVEN** los archivos `.env.example` y `.env`
- **WHEN** se revisan sus variables
- **THEN** `.env.example` define `SECRET_KEY` con un valor de ejemplo, `DEBUG`, `ALLOWED_HOSTS`, `DJANGO_SETTINGS_MODULE`, `INSTALAR_DEV` y `GUNICORN_CMD_ARGS`
- **AND** `.env` se carga sin errores con la lectura línea por línea de `scripts/migrate.sh` y de los atajos (TK-01), también con valores con espacios

### Requirement: Activación de los jobs del CI

El CI DEBE (MUST) correr `lint` y `build de la imagen` desde este ticket, y mantener saltados `tests` y `e2e` hasta que exista lo que necesitan.

#### Scenario: Condiciones de activación (HB-02, criterio 7)

- **GIVEN** el repositorio con los archivos del ticket
- **WHEN** se revisan las rutas que activan cada *job*
- **THEN** existe `app/manage.py`
- **AND** no existen `app/conftest.py` ni `app/e2e/`

#### Scenario: Resultado en el pull request (HB-02, criterio 7)

- **GIVEN** el pull request que incluye este ticket
- **WHEN** termina el CI
- **THEN** `lint` y `build de la imagen` están en verde
- **AND** `tests` y `e2e` aparecen saltados

### Requirement: Conexión a PostgreSQL desde el entorno

Django DEBE (MUST) conectarse a PostgreSQL 17 con `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` y `DB_PASSWORD`. La aplicación DEBE (MUST) conectarse como `app_user`, y los tests como `app_owner`.

#### Scenario: La base es PostgreSQL 17 (HB-03, descripción técnica)

- **GIVEN** la conexión de los tests
- **WHEN** se consulta su motor y su versión
- **THEN** el motor es `postgresql` y la versión es 17 o mayor

#### Scenario: La aplicación corre como app_user (HB-03, criterio 2)

- **GIVEN** el servicio `web` corriendo
- **WHEN** Django ejecuta `SELECT current_user`
- **THEN** el resultado es `app_user`

#### Scenario: Los tests corren como app_owner (HB-03, descripción técnica)

- **GIVEN** la conexión de los tests
- **WHEN** se ejecuta `SELECT current_user`
- **THEN** el resultado es `app_owner`

#### Scenario: Los tests pueden actuar como app_user (HB-03, descripción técnica)

- **GIVEN** la conexión de los tests
- **WHEN** se ejecuta `SELECT current_user` con `SET LOCAL ROLE app_user`
- **THEN** el resultado es `app_user`

#### Scenario: app_user sin atributos especiales (HB-03, descripción técnica)

- **GIVEN** el rol `app_user`
- **WHEN** se consultan sus atributos
- **THEN** no es superusuario, no crea bases y no crea roles

### Requirement: Migraciones como app_owner

Las migraciones DEBEN (MUST) ejecutarse con `scripts/migrate.sh`, como `app_owner`. Con migraciones pendientes, `migrate` como `app_user` DEBE (MUST) fallar por falta de permisos.

#### Scenario: Instalación desde cero (HB-03, criterio 1)

- **GIVEN** una base nueva
- **WHEN** se ejecuta `./scripts/migrate.sh`
- **THEN** se aplican `accounts.0001_initial` y `accounts.0002_privilegios` sin errores

#### Scenario: migrate como app_user (HB-03, criterio 2)

- **GIVEN** una base nueva
- **WHEN** se ejecuta `python manage.py migrate` en `web`, como `app_user`
- **THEN** falla con `permission denied for schema public`

### Requirement: Privilegios de app_user sobre las tablas

Todas las tablas DEBEN (MUST) pertenecer a `app_owner`. `app_user` DEBE (MUST) tener `SELECT`, `INSERT`, `UPDATE` y `DELETE` sobre todas, también las que creen migraciones futuras, y NO DEBE (MUST NOT) poder crear tablas.

#### Scenario: Dueño de todas las tablas (HB-03, criterio 3)

- **GIVEN** la base migrada
- **WHEN** se buscan tablas de `public` cuyo dueño no sea `app_owner`
- **THEN** no hay ninguna

#### Scenario: Los 4 permisos de app_user (HB-03, criterio 3)

- **GIVEN** la base migrada
- **WHEN** se revisan los permisos de `app_user` en cada tabla de `public`
- **THEN** tiene `SELECT`, `INSERT`, `UPDATE` y `DELETE` en todas

#### Scenario: app_user no crea tablas (HB-03, criterio 3)

- **GIVEN** una sesión que actúa como `app_user`
- **WHEN** ejecuta `CREATE TABLE`
- **THEN** PostgreSQL responde `permission denied for schema public`

#### Scenario: Las tablas nuevas heredan los permisos (HB-03, criterio 4)

- **GIVEN** la base con `accounts.0002_privilegios` aplicada
- **WHEN** `app_owner` crea una tabla nueva
- **THEN** `app_user` tiene `INSERT` sobre ella

#### Scenario: La migración de privilegios se revierte (HB-03, criterio 6)

- **GIVEN** la base migrada
- **WHEN** se ejecuta `./scripts/migrate.sh accounts 0001`
- **THEN** `app_user` recibe `permission denied for table usuario` al leer `usuario`
- **AND** `./scripts/migrate.sh` vuelve a darle acceso

### Requirement: Contraseñas fuera del código

El código NO DEBE (MUST NOT) contener contraseñas: solo las lee del entorno.

#### Scenario: Ninguna contraseña en la configuración (HB-03, definición de hecho)

- **GIVEN** el código de `app/config`
- **WHEN** se buscan las menciones de `password`
- **THEN** cada una lee su valor con `os.environ`

### Requirement: Pruebas en el CI

El *job* `tests` del CI DEBE (MUST) correr desde este ticket contra PostgreSQL 17 y exigir cobertura de al menos 80 % en `apps/`.

#### Scenario: Suite local igual que el CI (HB-03, criterio 7)

- **GIVEN** la base de pruebas de PostgreSQL
- **WHEN** se ejecuta `pytest -m "not e2e and not lento" --cov=apps --cov-fail-under=80` como `app_owner`
- **THEN** todos los tests pasan y la cobertura alcanza el 80 %

#### Scenario: Job tests en el pull request (HB-03, criterio 7)

- **GIVEN** el pull request que incluye este ticket
- **WHEN** termina el CI
- **THEN** el *job* `tests` corre y pasa

### Requirement: Proxy inverso como único punto de entrada

El servicio `nginx` (`nginx:1.30.7-alpine`, versión fija; red `frontend`) DEBE (MUST) ser el único contenedor que publica puertos (80 y 443), redirigir HTTP a HTTPS y reenviar a `web:8000` lo que no sea estático. NO DEBE (MUST NOT) tener ruta a `db`.

#### Scenario: Redirección de HTTP a HTTPS (HB-04, criterio 1)

- **GIVEN** el servicio `nginx` corriendo
- **WHEN** se pide `http://localhost/`
- **THEN** la respuesta es `301` con `Location: https://localhost/`

#### Scenario: Solo nginx publica puertos (HB-04, criterio 4)

- **GIVEN** los servicios `db`, `web` y `nginx` corriendo
- **WHEN** se listan sus puertos con `docker compose ps`
- **THEN** `nginx` publica 80 y 443
- **AND** `web` y `db` no publican ninguno

#### Scenario: nginx no alcanza a db (HB-04, criterio 4)

- **GIVEN** el servicio `nginx` corriendo
- **WHEN** intenta abrir una conexión a `db:5432`
- **THEN** no hay ruta a `db`

#### Scenario: Configuración válida (HB-04, definición de hecho)

- **GIVEN** `nginx/default.conf` montado en el contenedor
- **WHEN** se ejecuta `nginx -t`
- **THEN** la sintaxis es correcta y la prueba termina con éxito

### Requirement: HTTPS con certificado local de confianza

`nginx` DEBE (MUST) terminar TLS 1.2 o superior con el certificado de `mkcert`. Los certificados NO DEBEN (MUST NOT) versionarse.

#### Scenario: Certificado de confianza en desarrollo (HB-04, criterio 2)

- **GIVEN** la CA de `mkcert` instalada en el equipo de desarrollo
- **WHEN** se pide `https://localhost/admin/login/` validando el certificado
- **THEN** la respuesta es `200` sin error de certificado

#### Scenario: Certificados fuera del repositorio (HB-04, definición de hecho)

- **GIVEN** los certificados en `nginx/certs/`
- **WHEN** se ejecuta `git status`
- **THEN** no aparece ningún archivo `*.pem`
- **AND** solo se versiona `nginx/certs/.gitkeep`

### Requirement: Cabeceras de seguridad

Toda respuesta HTTPS DEBE (MUST) llevar `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy` y `Content-Security-Policy`, también en las respuestas de error. Cada una DEBE (MUST) llegar una sola vez.

#### Scenario: Las 5 cabeceras en el panel (HB-04, criterio 2)

- **GIVEN** el servicio `nginx` corriendo
- **WHEN** se pide `https://localhost/admin/login/`
- **THEN** la respuesta es `200`
- **AND** incluye `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy` y `Content-Security-Policy`

#### Scenario: Una sola cabecera CSP (HB-04, criterio 7)

- **GIVEN** que Django y nginx envían la política CSP
- **WHEN** se pide `https://localhost/admin/login/`
- **THEN** la respuesta trae exactamente una cabecera `Content-Security-Policy`

#### Scenario: Cabeceras también en errores (HB-04, guía, criterios de calidad)

- **GIVEN** el servicio `nginx` corriendo
- **WHEN** se pide una ruta que no existe por HTTPS
- **THEN** la respuesta `404` incluye `Strict-Transport-Security` y `Content-Security-Policy`
- **AND** la cabecera `Server` dice `nginx`, sin versión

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

### Requirement: Django detrás del proxy

Django DEBE (MUST) reconocer HTTPS por `X-Forwarded-Proto`, enviar sus *cookies* solo por HTTPS y aceptar formularios solo desde los orígenes de `CSRF_TRUSTED_ORIGINS`, que se leen del entorno.

#### Scenario: HTTPS por la cabecera de nginx (HB-04, criterio 6)

- **GIVEN** una petición con `X-Forwarded-Proto: https`
- **WHEN** Django evalúa si es segura
- **THEN** la considera HTTPS

#### Scenario: Sin la cabecera no es HTTPS (HB-04, criterio 6)

- **GIVEN** una petición sin `X-Forwarded-Proto`
- **WHEN** Django evalúa si es segura
- **THEN** no la considera HTTPS

#### Scenario: Cookies solo por HTTPS (HB-04, descripción técnica)

- **GIVEN** la configuración de Django
- **WHEN** se consultan las *cookies* de sesión y de CSRF
- **THEN** ambas están marcadas `Secure`

#### Scenario: Formulario desde el origen de nginx (HB-04, criterio 5)

- **GIVEN** el formulario de `/admin/login/` pedido por HTTPS
- **WHEN** se envía con `Origin: https://localhost` y un token CSRF válido
- **THEN** Django no responde `403`

#### Scenario: Formulario desde otro origen (HB-04, criterio 6)

- **GIVEN** el formulario de `/admin/login/` pedido por HTTPS
- **WHEN** se envía con `Origin: https://sitio-malicioso.example`
- **THEN** Django responde `403`

#### Scenario: El Administrador entra al panel por HTTPS (HB-04, criterio 5)

- **GIVEN** el Administrador creado con `createsuperuser` y la CA de `mkcert` instalada
- **WHEN** entra a `https://localhost/admin/` desde el navegador
- **THEN** inicia sesión sin error de CSRF
- **AND** la consola del navegador no muestra violaciones de CSP

### Requirement: Política CSP compartida por Django y nginx

Django DEBE (MUST) enviar en sus respuestas la misma política CSP que nginx, para que las pruebas que no pasan por nginx la apliquen.

#### Scenario: Django envía la política CSP (HB-04, criterio 7)

- **GIVEN** la configuración de Django
- **WHEN** se pide `/admin/login/` sin pasar por nginx
- **THEN** la respuesta trae `Content-Security-Policy` con el valor de `CONTENT_SECURITY_POLICY`

#### Scenario: La misma política en Django y en nginx (HB-04, criterio 7)

- **GIVEN** `nginx/default.conf` y la configuración de Django
- **WHEN** se compara la política de `add_header Content-Security-Policy` con `CONTENT_SECURITY_POLICY`
- **THEN** son idénticas

### Requirement: Producción detrás de nginx

La configuración `config.settings.prod` NO DEBE (MUST NOT) repetir la redirección a HTTPS ni HSTS, que hace nginx, y DEBE (MUST) pasar `check --deploy` sin advertencias de seguridad.

#### Scenario: check --deploy en producción (HB-04, descripción técnica)

- **GIVEN** la configuración `config.settings.prod` con una `SECRET_KEY` larga y `HOGAR_NOMBRE` definida
- **WHEN** se ejecuta `python manage.py check --deploy`
- **THEN** no hay advertencias
- **AND** `security.W004` y `security.W008` aparecen silenciados

### Requirement: Nombre del Hogar obligatorio en producción

`config.settings.prod` NO DEBE (MUST NOT) cargarse si `HOGAR_NOMBRE` falta o está vacía, y ninguna configuración NO DEBE (MUST NOT) cargarse con más de 150 caracteres, el largo de `entidad.nombre`. `docker-compose.yml` DEBE (MUST) pasar el valor de `.env` sin agregar uno por defecto. En desarrollo, en el CI y en los tests, sin la variable, el Hogar DEBE (MUST) llamarse "Hogar Gerontológico Demo".

#### Scenario: Producción sin HOGAR_NOMBRE (revisión de HB-06, sugerencia 4)

- **GIVEN** un proceso de Django con `config.settings.prod` y sin `HOGAR_NOMBRE`, o con la variable vacía
- **WHEN** se carga la configuración
- **THEN** falla con un error de configuración que pide definir `HOGAR_NOMBRE` en `.env`

#### Scenario: Producción con HOGAR_NOMBRE (revisión de HB-06, sugerencia 4)

- **GIVEN** un proceso de Django con `config.settings.prod` y `HOGAR_NOMBRE` definida
- **WHEN** se carga la configuración
- **THEN** el nombre del Hogar es el de la variable

#### Scenario: Desarrollo sin HOGAR_NOMBRE (revisión de HB-06, sugerencia 4)

- **GIVEN** un proceso de Django con `config.settings.local` y `HOGAR_NOMBRE` vacía o ausente
- **WHEN** se carga la configuración
- **THEN** el nombre del Hogar es "Hogar Gerontológico Demo"

#### Scenario: Compose no inventa el nombre del Hogar (revisión de HB-06, sugerencia 4)

- **GIVEN** un `.env` sin `HOGAR_NOMBRE`
- **WHEN** se ejecuta `docker compose config`
- **THEN** `HOGAR_NOMBRE` del servicio `web` está vacía, no "Hogar Gerontológico Demo"

#### Scenario: HOGAR_NOMBRE demasiado largo (segunda revisión de HB-06, nit 6)

- **GIVEN** un proceso de Django con `config.settings.local` o `config.settings.prod` y un `HOGAR_NOMBRE` de 151 caracteres
- **WHEN** se carga la configuración
- **THEN** falla con un error de configuración que menciona `HOGAR_NOMBRE` y el máximo de 150 caracteres

#### Scenario: HOGAR_NOMBRE de 150 caracteres (segunda revisión de HB-06, nit 6)

- **GIVEN** un proceso de Django con `config.settings.prod` y un `HOGAR_NOMBRE` de exactamente 150 caracteres
- **WHEN** se carga la configuración
- **THEN** el nombre del Hogar es el de la variable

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

### Requirement: Valores con espacios en .env

Un valor con espacios y sin comillas en `.env`, como `HOGAR_NOMBRE=Hogar Gerontológico Demo`, DEBE (MUST) leerse completo con `make`, con `scripts/migrate.sh` y los atajos de la documentación, y con `docker compose`. `.env.example` DEBE (MUST) traer esa línea sin comentar.

#### Scenario: migrate.sh con un valor con espacios (TK-01, criterio 4)

- **GIVEN** un `.env` con `HOGAR_NOMBRE=Hogar Gerontológico Demo` sin comentar
- **WHEN** se ejecutan `./scripts/migrate.sh`, `make help` y `docker compose config`
- **THEN** ninguno falla con "command not found", y `docker compose config` muestra `HOGAR_NOMBRE: Hogar Gerontológico Demo`

#### Scenario: El Hogar de una base nueva lleva el nombre de .env (TK-01, criterio 4)

- **GIVEN** ese `.env` y una base nueva (`docker compose down -v`, `up` y `./scripts/migrate.sh`)
- **WHEN** se consulta el nombre de la Entidad `HOGAR`
- **THEN** es "Hogar Gerontológico Demo", el de `.env`

#### Scenario: .env.example sin comentar (TK-01, criterio 4)

- **GIVEN** el repositorio
- **WHEN** se busca `HOGAR_NOMBRE` en `.env.example`
- **THEN** la línea `HOGAR_NOMBRE=Hogar Gerontológico Demo` está sin comentar

### Requirement: Instalación nueva lista para la aplicación

En una instalación nueva, los 2 usuarios de base de datos DEBEN (MUST) crearse solos y `scripts/migrate.sh` DEBE (MUST) dejar la base lista para que `web` arranque como `app_user`, sin poder borrar Movimientos.

#### Scenario: Instalación desde cero con el mock (TK-01, criterios 7 y 10)

- **GIVEN** `docker compose down -v` y `docker compose up -d`
- **WHEN** se ejecutan `./scripts/migrate.sh` y la carga del mock con `cargar_mock.sql`
- **THEN** el resumen dice 2 usuarios, 13 principios activos, 15 medicamentos, 3 residentes, 3 pautas, 28 movimientos, 13 existencias, 2 conteos y 5 detalles de conteo
- **AND** `web` se conecta como `app_user`, y `DELETE FROM movimiento WHERE id = 1` como `app_user` responde `permission denied for table movimiento`

### Requirement: Pruebas de extremo a extremo en la imagen de desarrollo

La imagen construida con `INSTALAR_DEV=true` DEBE (MUST) traer Playwright con Chromium, para correr los e2e dentro de `web`, y la construida con `INSTALAR_DEV=false` NO DEBE (MUST NOT) traerlos. El servidor de pruebas de los e2e DEBE (MUST) atender las peticiones como `app_user`.

#### Scenario: Los e2e corren en el contenedor de desarrollo (TK-03, pruebas)

- **GIVEN** la imagen de `web` construida con `INSTALAR_DEV=true`
- **WHEN** se ejecuta `pytest -m e2e e2e/` en `web`, como `app_owner` y con `DJANGO_ALLOW_ASYNC_UNSAFE=true`
- **THEN** las pruebas abren Chromium sin interfaz y terminan en verde

#### Scenario: Producción sin navegador (TK-03, pruebas; HB-02, criterio 6)

- **GIVEN** la imagen construida con `INSTALAR_DEV=false`
- **WHEN** se buscan `playwright` y Chromium en la imagen
- **THEN** ninguno está instalado

#### Scenario: El servidor de pruebas corre como app_user (TK-03, pruebas)

- **GIVEN** una prueba e2e en curso
- **WHEN** el servidor de pruebas atiende una petición del navegador
- **THEN** su conexión a la base corre como `app_user`
- **AND** el hilo de la prueba sigue como `app_owner`, para cargar el mock y vaciar las tablas al terminar

#### Scenario: El job e2e del CI prepara la base (HB-03, comprobación pendiente)

- **GIVEN** el *job* `e2e` del CI en un PR que toca el frontend
- **WHEN** corre el paso "Crear app_owner y app_user"
- **THEN** termina sin `connection refused` y las pruebas e2e corren

### Requirement: Los e2e fuera de la recolección por omisión

`pytest` sin rutas NO DEBE (MUST NOT) recoger los e2e de `app/e2e/`: se corren solo nombrando esa carpeta (`make e2e` o `pytest -m e2e e2e/`), porque piden `DJANGO_ALLOW_ASYNC_UNSAFE` y no pueden compartir la sesión de pytest con los demás tests de base de datos.

#### Scenario: pytest sin rutas no recoge los e2e (revisión de TK-03, m6)

- **GIVEN** el contenedor `web` de desarrollo
- **WHEN** se ejecuta `pytest --collect-only -q` sin rutas
- **THEN** ningún test recogido es de `e2e/`
- **AND** `pytest -m e2e e2e/ --collect-only -q` sí recoge los e2e

#### Scenario: El marcador e2e describe dónde viven (revisión de TK-03, m6)

- **WHEN** se lee la descripción del marcador `e2e` en `app/pyproject.toml`
- **THEN** dice que son las pruebas de Playwright de `app/e2e/` y que corren aparte, sin "(llegan en TK-03)"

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

`python scripts/verificar.py --herramientas` DEBE (MUST) correr ShellCheck con `-x` sobre `scripts/*.sh` y `db/init/*.sh`, con el `shellcheck` del equipo o, si no lo hay, con su imagen de Docker de versión fija, y fallar si reporta avisos. Sin ninguno de los 2, o si la imagen no corre o no termina en 90 s, DEBE (MUST) avisarlo sin fallar, salvo que se exija (requisito siguiente); si el `shellcheck` del equipo no termina a tiempo, falla. Sin ruff, ShellCheck DEBE (MUST) correr igual.

#### Scenario: ShellCheck detecta un aviso (HB-10, paso 4; ADR-0024)

- **GIVEN** un script con una variable sin comillas
- **WHEN** el verificador le pasa ShellCheck
- **THEN** falla y la salida nombra el aviso (`SC2086`)

#### Scenario: Los scripts del repositorio sin avisos (HB-10, guía, sección 4)

- **GIVEN** el repositorio
- **WHEN** se ejecuta `python scripts/verificar.py --herramientas`
- **THEN** revisa `scripts/migrate.sh`, `leer_env.sh`, `backup_db.sh`, `restore_db.sh` y `db/init/01_roles.sh`, y no reporta avisos

### Requirement: ShellCheck exigido en el CI

Con `VERIFICAR_EXIGIR_SHELLCHECK=1`, no tener ShellCheck DEBE (MUST) ser un error de `verificar.py --herramientas`. El *job* `herramientas` del CI DEBE (MUST) definir esa variable solo en el paso de `verificar.py`, no en el de `pytest`, e instalar el `shellcheck` de la misma versión que `IMAGEN_SHELLCHECK`, comprobado con su `sha256`, antes del del *runner*.

#### Scenario: Sin ShellCheck y exigido (revisión de `2b43a6e`, menor 3)

- **GIVEN** `VERIFICAR_EXIGIR_SHELLCHECK=1`, sin `shellcheck` en el equipo ni Docker
- **WHEN** se ejecuta `python scripts/verificar.py --herramientas`
- **THEN** sale con 1 y la salida nombra `VERIFICAR_EXIGIR_SHELLCHECK`

#### Scenario: Versión fija en el job herramientas (revisión de `2b43a6e`, menor 3)

- **GIVEN** el *job* `herramientas` de `.github/workflows/ci.yml`
- **WHEN** se lee
- **THEN** instala ShellCheck 0.11.0 (la versión de `IMAGEN_SHELLCHECK`) con `sha256sum -c`, lo agrega al `GITHUB_PATH`, comprueba `shellcheck --version` y define `VERIFICAR_EXIGIR_SHELLCHECK: "1"` solo en el paso de `verificar.py --herramientas`

#### Scenario: Un commit de solo .sh sin ruff (revisión acotada de `ec236f0`, m2)

- **GIVEN** un equipo sin ruff y con ShellCheck
- **WHEN** se ejecuta `python scripts/verificar.py --herramientas`
- **THEN** corre ShellCheck: sale con 1 si encuentra avisos y con 3 si no

### Requirement: Pruebas de los respaldos en el CI

El CI DEBE (MUST) tener el *job* no obligatorio `respaldos (scripts de HB-10)`, activo cuando existe `tests/test_respaldos.py`, que levante `db` y `web`, migre como `app_owner` y corra `tests/test_respaldos.py` y `tests/test_candado.py` con `RESPALDOS_EXIGIR=1`: si algo omitiría cualquiera de los 2, la recolección falla.

#### Scenario: Los respaldos en el PR (HB-10, criterio 6)

- **GIVEN** el PR de HB-10
- **WHEN** termina el CI
- **THEN** el *job* `respaldos` corre los 18 tests de los respaldos y los 12 casos del candado, y queda en verde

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
- **THEN** solo quedan la guía de HB-10, las 4 líneas del readme y la de `CLAUDE.md` que la guía enumera (el comando excluye `openspec/specs`, donde este requisito nombra el VPS)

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
- **AND** en producción no queda rastro de los `403` de CSRF ni de los intentos con un `Host` falso: es una decisión aceptada (revisión acotada de `9dbf793`, m3)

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

Los registros de acceso de Gunicorn y de nginx DEBEN (MUST) anotar el método, la ruta y el código de cada petición, y NO DEBEN (MUST NOT) anotar la *query string* ni el `Referer`: una búsqueda puede llevar el nombre de un Residente (LFPDPPP). El registro de errores de nginx NO DEBE (MUST NOT) escribir las líneas de nivel `error` de las peticiones (queda en nivel `crit` en cada `server`).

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

### Requirement: Los textos de Django no cambian por una dependencia

Los textos simples (sin plural ni contexto) que Django traduce al español DEBEN (MUST) ser los de Django, aunque una app instalada traiga otra traducción del mismo texto.

#### Scenario: Los textos en español son los de Django (TK-05, revisión de f734e86)

- **GIVEN** `rest_framework` instalado, que traduce de otra forma algunos textos de Django
- **WHEN** se traduce cada texto simple del catálogo de Django con `es-mx`
- **THEN** el resultado es el del catálogo de Django
- **AND** "This field is required." da "Este campo es obligatorio."

### Requirement: Demo en una máquina local

La máquina de la demo DEBE (MUST) ser la instalación de desarrollo de la sección 1.4 del readme (`config.settings.local`, la imagen con las herramientas de desarrollo y `DB_OWNER_CREATEDB=true`), con el Hogar de la demo y el mock, sin respaldos ni cron, con nginx publicado solo en `127.0.0.1` y sin compartir volúmenes con otra copia del proyecto en el mismo equipo. Así, quien revisa sigue el guion y corre las pruebas en la misma instalación (readme, sección 2.4, punto 5; ADR-0026 y ADR-0030).

#### Scenario: make reset y make mock dejan lista la demo (HB-10, criterio de la máquina de demo)

- **GIVEN** la máquina de la demo, con `HOGAR_NOMBRE=Hogar Gerontológico Demo`, `config.settings.local`, `INSTALAR_DEV=true` y `DB_OWNER_CREATEDB=true` en su `.env`, sin `RESPALDO_*`
- **WHEN** se ejecutan `make candado` y después `make reset && make mock`
- **THEN** el candado deja pasar, y el resumen del mock muestra 28 movimientos y 13 existencias
- **AND** `consulta.demo` y `operador.demo` entran por <https://localhost> y el guion de la sección 3.4 del readme se puede seguir
- **AND** `docker compose ps` muestra nginx solo en `127.0.0.1:80` y `127.0.0.1:443`, y `web` y `db` sin puertos publicados
- **AND** la negativa del candado con otro `HOGAR_NOMBRE` o con `RESPALDO_DESTINATARIO` es la del Scenario "El candado deja pasar desarrollo y demo y se niega en el servidor (HB-10, criterios 6 y 10)"

#### Scenario: Las pruebas opcionales corren en la demo sin tocar el mock (HB-10, paso 15.5; ADR-0030)

- **GIVEN** la máquina de la demo recién preparada con `make reset && make mock`
- **WHEN** quien revisa el proyecto decide ejecutar `make test` y `make e2e`, que la demo no necesita
- **THEN** las 2 terminan sin fallas, con la base de tests que crea pytest
- **AND** la base de la demo sigue con los datos del mock

#### Scenario: La demo no comparte la base con la copia de desarrollo del mismo equipo (HB-10, pasos 15.5 y 15.6)

- **GIVEN** la máquina de la demo en el mismo equipo que una copia de desarrollo, con su propio Docker Engine (una WSL, paso 15.5) o en el mismo Docker con otro `COMPOSE_PROJECT_NAME` (paso 15.6)
- **WHEN** se ejecuta `make reset` en la demo
- **THEN** los volúmenes de la copia de desarrollo siguen ahí
- **AND** la demo del 5 de diciembre de 2026 usó la primera vía
