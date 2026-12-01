#!/bin/sh
# Ejecuta las migraciones como app_owner, el dueño de las tablas (readme, sección 2.4).
# La aplicación (contenedor web) se conecta como app_user, que no puede crear tablas.
# Uso: ./scripts/migrate.sh                 (todas)
#      ./scripts/migrate.sh accounts 0001   (hasta una migración concreta)
set -eu
# Lee el .env del directorio actual con leer_env (HB-10), la misma regla que el Makefile y los
# scripts de respaldo: el entorno manda; lo que no trae sale de la última línea de .env que lo
# define, como en docker compose, completa (HOGAR_NOMBRE=Hogar Gerontológico Demo, con espacios y
# sin comillas) y sin el \r de un .env en CRLF.
# shellcheck source=scripts/leer_env.sh
. "$(dirname "$0")/leer_env.sh"
leer_env
# La contraseña de app_owner va en el entorno de docker compose, y -e DB_PASSWORD sin valor la
# copia de ahí al contenedor: no va en los argumentos, así que no aparece en ps.
DB_PASSWORD="$DB_OWNER_PASSWORD" docker compose run --rm -e DB_USER=app_owner -e DB_PASSWORD \
    web python manage.py migrate "$@"
