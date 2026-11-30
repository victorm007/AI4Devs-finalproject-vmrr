#!/usr/bin/env bash
# Restaura un respaldo de backup_db.sh (readme, sección 2.4, punto 4; HB-10).
# Uso: ./scripts/restore_db.sh ARCHIVO.dump.gpg            en la base de la aplicación, que debe estar vacía
#      ./scripts/restore_db.sh --ensayo ARCHIVO.dump.gpg   en hogar_ensayo: compara con la base en uso y la borra
# ARCHIVO puede ser "-": el respaldo ya descifrado llega por la entrada estándar. Así la llave
# privada no tiene que estar en el servidor (guía de HB-10, sección 8.3).
# RESTAURAR_BASE cambia la base de destino de la restauración normal (por defecto, POSTGRES_DB).
set -euo pipefail

ensayo=false
if [ "${1:-}" = "--ensayo" ]; then ensayo=true; shift; fi
archivo=${1:?Uso: restore_db.sh [--ensayo] ARCHIVO.dump.gpg o -}
# Antes del cd: así sirve una ruta relativa a la carpeta desde la que se llama
if [ "$archivo" != "-" ]; then
    [ -f "$archivo" ] || { echo "restore_db: no existe el respaldo $archivo" >&2; exit 1; }
    archivo="$(cd "$(dirname "$archivo")" && pwd)/$(basename "$archivo")"
fi

cd "$(dirname "$0")/.."
# shellcheck source=scripts/leer_env.sh
. scripts/leer_env.sh
leer_env
base=${RESTAURAR_BASE:-$POSTGRES_DB}
if $ensayo; then base=hogar_ensayo; fi

# </dev/null: "docker compose exec -T" lee la entrada estándar aunque no la necesite. Sin esto, con
# ARCHIVO "-", el primer psql se comería el respaldo antes de que llegue a pg_restore.
psql_su() { docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -AtX -v ON_ERROR_STOP=1 "$@" </dev/null; }
psql_en() { local b=$1; shift; docker compose exec -T db psql -U app_owner -d "$b" -AtX -v ON_ERROR_STOP=1 "$@"; }
respaldo() { if [ "$archivo" = "-" ]; then cat; else gpg --batch --decrypt "$archivo"; fi; }
# Tablas de negocio: sin las de sesiones y registros de acceso, que cambian con cada inicio de sesión
negocio="tablename NOT IN ('django_session', 'django_admin_log') AND tablename NOT LIKE 'axes\\_%'"
conteos() {  # "tabla|filas" de cada tabla de negocio, en orden
    echo "SELECT format('SELECT %L, count(*) FROM %I', tablename, tablename) FROM pg_tables WHERE schemaname = 'public' AND $negocio ORDER BY tablename \gexec" \
        | psql_en "$1"
}

if $ensayo; then
    psql_su -c "DROP DATABASE IF EXISTS hogar_ensayo WITH (FORCE)"
    psql_su -c "CREATE DATABASE hogar_ensayo OWNER app_owner"
    trap 'psql_su -c "DROP DATABASE IF EXISTS hogar_ensayo WITH (FORCE)" >/dev/null' EXIT
else
    tablas=$(psql_en "$base" -c "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'" </dev/null)
    if [ "$tablas" != "0" ]; then
        echo "restore_db: la base $base no está vacía ($tablas tablas); no se restaura encima" >&2
        exit 1
    fi
fi

respaldo | docker compose exec -T db pg_restore -U app_owner -d "$base" --exit-on-error --single-transaction
if ! $ensayo; then
    # Los permisos de la base no van en el respaldo: los mismos que da db/init/01_roles.sh
    psql_su -c "REVOKE ALL ON DATABASE \"$base\" FROM PUBLIC" -c "GRANT CONNECT ON DATABASE \"$base\" TO app_user"
fi
echo "$(date -Iseconds) restaurado en $base"

if $ensayo; then
    pendientes=$(psql_en hogar_ensayo -c "SELECT count(*) FROM v_conciliacion_existencia" </dev/null)
    if [ "$pendientes" != "0" ]; then
        echo "ensayo: v_conciliacion_existencia tiene $pendientes filas en el respaldo" >&2
        exit 1
    fi
    # En variables: con set -e, si una consulta falla, el script se detiene aquí
    en_uso=$(conteos "$POSTGRES_DB")
    restaurada=$(conteos hogar_ensayo)
    if [ -z "$en_uso" ] || [ -z "$restaurada" ]; then
        echo "ensayo: no se pudieron contar las tablas; no se puede decir que cuadra" >&2
        exit 1
    fi
    if [ "$en_uso" = "$restaurada" ]; then
        echo "ensayo: cuadra. $(printf '%s\n' "$restaurada" | wc -l) tablas de negocio con las mismas filas que $POSTGRES_DB, y la conciliación vacía"
    else
        diff <(printf '%s\n' "$en_uso") <(printf '%s\n' "$restaurada") >&2 || true
        echo "ensayo: NO cuadra (arriba las diferencias; < en uso, > restaurada)." >&2
        echo "Si alguien registró algo después del respaldo, repite el ensayo con un respaldo nuevo." >&2
        exit 1
    fi
fi
