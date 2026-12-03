"""Configuración común a todos los entornos (readme, secciones 2.3 y 2.5).

Los valores sensibles o que cambian por entorno vienen de variables de entorno
(metodología 12-factor). Nunca escribas aquí una contraseña ni la SECRET_KEY.
"""

import os
from datetime import timedelta
from pathlib import Path

import django
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # la carpeta app/


def lista_del_entorno(nombre: str, por_defecto: str = "") -> list[str]:
    """Lee una variable con valores separados por comas: "a, b" -> ["a", "b"]."""
    return [v.strip() for v in os.environ.get(nombre, por_defecto).split(",") if v.strip()]


SECRET_KEY = os.environ["SECRET_KEY"]  # sin valor por defecto: si falta, Django no arranca
DEBUG = os.environ.get("DEBUG", "False") == "True"
ALLOWED_HOSTS = lista_del_entorno("ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # índices GIN/BRIN y restricciones de exclusión (HB-05 y HB-07)
    "axes",  # bloqueo por intentos fallidos (readme, sección 2.5; HB-08)
    "django_htmx",  # request.htmx y respuestas HTMX (TK-03)
    "rest_framework",  # API REST de solo lectura (TK-05, ADR-0019)
    # Apps del proyecto (readme, sección 2.3)
    "apps.accounts",
    "apps.catalogo",
    "apps.entidades",
    "apps.pautas",
    "apps.inventario",
    "apps.conteos",
    "apps.reportes",
    "apps.api",
]

AUTH_USER_MODEL = "accounts.Usuario"

# Nombre del Hogar que crea la migración entidades/0003_hogar (readme, sección 3.2, D3).
# En desarrollo, el CI y los tests basta el por defecto, que es el que esperan los tests de
# TK-03 con el dataset mock; una variable vacía (docker-compose.yml la pasa así si .env no la
# define) también lo toma. En producción es obligatoria: prod.py no arranca sin ella.
HOGAR_NOMBRE = os.environ.get("HOGAR_NOMBRE", "").strip() or "Hogar Gerontológico Demo"
# 150 es el largo de entidad.nombre: un nombre más largo falla aquí, con un mensaje claro, y no
# como DataError en la migración. Como local.py y prod.py importan este módulo, y prod.py lee
# la misma variable, aplica en todos los entornos.
if len(HOGAR_NOMBRE) > 150:
    raise ImproperlyConfigured(
        f"HOGAR_NOMBRE tiene {len(HOGAR_NOMBRE)} caracteres; el máximo es 150 (entidad.nombre)."
    )

# Contraseñas (readme, sección 2.5): Argon2 para las nuevas. PBKDF2 se conserva para
# validar los hash del dataset mock y los de usuarios creados antes del cambio.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # primero: cuenta los intentos fallidos
    "django.contrib.auth.backends.ModelBackend",
]

# Fuerza bruta (readme, sección 2.5): 5 intentos fallidos bloquean la cuenta 15 minutos, por
# usuario y no por IP (detrás de nginx, la IP sería la del proxy). El bloqueo responde 429.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = ["username"]
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = "registration/bloqueado.html"
# axes.W006 pide agregar ip_address. El bloqueo es por usuario (ADR-0022, design.md de HB-08,
# decisión 2): detrás de nginx y sin el extra ipware, todos llegarían con la IP del proxy, y
# 5 fallos de cualquiera bloquearían a todos. prod.py repite este valor.
SILENCED_SYSTEM_CHECKS = ["axes.W006"]

# Sesiones: expiran tras 30 min sin actividad y al cerrar el navegador (sección 2.5)
SESSION_COOKIE_AGE = 1800
SESSION_SAVE_EVERY_REQUEST = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# Mensajes de éxito en la sesión, no en una cookie: llevan el nombre del Residente y del
# Medicamento, que no deben viajar en el navegador (revisión adversarial de TK-04, M8)
MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "inventario:existencias"  # la página de inicio tras el login (TK-03)
LOGOUT_REDIRECT_URL = "login"

# API REST (readme, sección 4.7; ADR-0019; TK-05). La misma sesión que las pantallas; solo JSON;
# errores en Problem Details. Las 5 trampas que evita están en la guía de TK-05, sección 0.3.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.api.drf.SesionDjango"],  # 401, no 403
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],  # sin API navegable
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_CONTENT_NEGOTIATION_CLASS": "apps.api.drf.SoloJson",
    "EXCEPTION_HANDLER": "apps.api.errores.manejador_de_errores",
    "URL_FORMAT_OVERRIDE": None,  # ?format= no cambia nada
    "COERCE_DECIMAL_TO_STRING": False,  # las cantidades, números JSON (Saldo de openapi.yaml)
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # request.htmx (TK-03): después de los de Django y antes de los de CSP y axes, que se
    # agregan al final más abajo
    "django_htmx.middleware.HtmxMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Conexión a PostgreSQL (readme, secciones 2.4 y 2.5). Los valores vienen del entorno:
# - web corre como app_user (docker-compose.yml);
# - migrate.sh, los tests y el CI cambian solo DB_USER y DB_PASSWORD para usar app_owner.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ.get("DB_HOST", "db"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "CONN_MAX_AGE": 60,
    }
}

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
# Las traducciones de Django, por encima de las de las apps instaladas. Sin esto, rest_framework
# (TK-05) cambia 5 textos de Django en todas las pantallas: "Este campo es obligatorio." pasaría a
# "Este campo es requerido.". Los textos propios de rest_framework siguen en español.
LOCALE_PATHS = [Path(django.__file__).parent / "conf" / "locale"]
USE_TZ = True  # fechas con hora en timestamptz (readme, sección 3)

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"  # collectstatic escribe aquí; nginx (HB-04) lo sirve
STATICFILES_DIRS = [BASE_DIR / "static"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Registro (revisión de TK-02, m2; de fc747a9, menor 3, y revisión acotada de 80a0702, menor 1,
# en HB-10): la salida de los contenedores no debe llevar datos de Residentes (LFPDPPP).
# - Los INFO de las apps del proyecto (por ejemplo, "movimiento_registrado" de
#   apps.inventario.services) van a la salida estándar, que es la salida del contenedor (docker
#   compose logs web), por el manejador "consola" del logger "apps". FormatoConDatos
#   (config/registro.py) agrega los extra del registro como clave=valor: los identificadores del
#   evento, nunca nombres de Residentes.
# - "apps" sigue propagando: caplog, que cuelga de la raíz, ve sus registros en los tests.
#   FormatoConDatos escribe las excepciones sin su mensaje, como FormatoSinDatos (revisión
#   acotada de 9dbf793, m1).
# - La raíz, en WARNING, tiene el manejador "avisos_sin_datos": los avisos de las bibliotecas
#   sin configuración propia salen en la salida de errores con FormatoSinDatos, sin el mensaje de
#   sus excepciones ni los datos de extra (revisión acotada de 9dbf793, m4; antes salían por
#   logging.lastResort de Python, con la traza completa). Su filtro SinAppsNiDjango deja fuera
#   los registros de apps y de django: apps y django.request ya tienen sus manejadores y
#   propagan (sin el filtro saldrían 2 veces), y los demás de Django no deben salir en
#   producción. Antes de HB-10, "consola" colgaba de la raíz, y por ahí salían en producción los
#   errores de Django con su traza completa (con DEBUG, 2 veces).
# - En producción, django.request escribe sus errores (los 500) en la salida de errores con
#   FormatoSinDatos: la ruta, el tipo de cada excepción y su pila, sin el mensaje de las
#   excepciones (el DETAIL de psycopg trae los valores de la fila) ni el objeto request de extra
#   (su repr lleva la query string). Sus WARNING (los 4xx) no llegan a ese manejador, en ERROR.
# - Con DEBUG, el filtro sin_debug apaga ese manejador: django.request propaga al logger
#   "django", cuyo manejador "console" (solo con DEBUG) escribe el error completo una sola vez.
#   Sin DEBUG, los demás registros de Django (django.security, por ejemplo) no salen: "django"
#   solo tiene "console" y mail_admins, que sin ADMINS no envía nada.
# Los loggers de Django conservan su configuración (disable_existing_loggers=False). local.py
# y prod.py lo heredan.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "sin_debug": {"()": "django.utils.log.RequireDebugFalse"},
        "sin_apps_ni_django": {"()": "config.registro.SinAppsNiDjango"},
    },
    "formatters": {
        "con_datos": {
            "()": "config.registro.FormatoConDatos",
            "format": "%(levelname)s %(name)s %(message)s",
        },
        "sin_datos": {
            "()": "config.registro.FormatoSinDatos",
            "format": "%(levelname)s %(name)s %(message)s",
        },
    },
    "handlers": {
        "consola": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "con_datos",
        },
        "errores_sin_datos": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
            "level": "ERROR",
            "filters": ["sin_debug"],
            "formatter": "sin_datos",
        },
        "avisos_sin_datos": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
            "level": "WARNING",
            "filters": ["sin_apps_ni_django"],
            "formatter": "sin_datos",
        },
    },
    "root": {"handlers": ["avisos_sin_datos"], "level": "WARNING"},
    "loggers": {
        "apps": {"handlers": ["consola"], "level": "INFO", "propagate": True},
        "django.request": {"handlers": ["errores_sin_datos"]},
    },
}

# Detrás de nginx (readme, sección 2.4.1). web no publica puertos: solo nginx puede
# poner X-Forwarded-Proto, así que es seguro confiar en esa cabecera.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = lista_del_entorno("CSRF_TRUSTED_ORIGINS", "https://localhost")
# Todos los entornos usan HTTPS (mkcert en local): las cookies solo viajan cifradas
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Política CSP: la misma cadena que add_header Content-Security-Policy de nginx/default.conf
# (un test lo comprueba). Django la envía siempre para que las pruebas que no pasan por nginx
# (live_server de Playwright, TK-03) la apliquen igual que el navegador real.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
)
MIDDLEWARE += ["config.middleware.ContentSecurityPolicyMiddleware"]

# django-axes (HB-08) va el último, como pide su documentación, y después del de CSP: así la
# respuesta 429 de una cuenta bloqueada, que la arma AxesMiddleware, también lleva la CSP.
MIDDLEWARE += ["axes.middleware.AxesMiddleware"]
