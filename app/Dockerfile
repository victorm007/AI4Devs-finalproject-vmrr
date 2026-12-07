# Imagen de la aplicación (readme, sección 2.4.1): Python 3.12 + Django 5.2 + Gunicorn.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Primero las dependencias, para aprovechar la caché de Docker
COPY requirements.txt requirements-dev.txt ./
# INSTALAR_DEV=true en desarrollo (pytest, ruff y djLint dentro del contenedor); false en producción
ARG INSTALAR_DEV=false
RUN pip install -r requirements.txt \
 && if [ "$INSTALAR_DEV" = "true" ]; then pip install -r requirements-dev.txt; fi

# Chromium para las pruebas de extremo a extremo (Playwright), solo en desarrollo. Se instala
# como root (--with-deps instala las bibliotecas del sistema) en una carpeta compartida, para
# que el usuario django encuentre el navegador. Con INSTALAR_DEV=false no se instala nada.
# libatomic1 va antes porque el Node que trae Playwright lo necesita y la imagen slim no lo tiene.
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN if [ "$INSTALAR_DEV" = "true" ]; then \
      apt-get update \
      && apt-get install -y --no-install-recommends libatomic1 \
      && python -m playwright install --with-deps chromium \
      && rm -rf /var/lib/apt/lists/*; \
    fi

# Usuario sin privilegios: el proceso nunca corre como root
ARG APP_UID=1000
RUN useradd --create-home --uid "$APP_UID" django \
 && mkdir -p /app/staticfiles && chown django /app/staticfiles

COPY --chown=django . .
USER django

EXPOSE 8000
# El registro de acceso va a la salida del contenedor con el método y la ruta (%(U)s), sin la
# query string ni el Referer, que el formato por omisión sí anota (%(r)s y %(f)s): el buscador
# de Residentes del panel lleva el nombre en ?q= (LFPDPPP; HB-10, antes de la parte B)
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-", "--access-logformat", "%(h)s %(l)s %(u)s %(t)s \"%(m)s %(U)s %(H)s\" %(s)s %(b)s \"%(a)s\""]
