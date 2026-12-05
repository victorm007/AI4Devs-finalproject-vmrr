#!/usr/bin/env bash
# Respaldo cifrado de la base (readme, sección 2.4, punto 4; HB-10).
# Lo ejecutan el cron cada noche (scripts/hogar.cron) y "make backup" antes de cada actualización.
# Variables, del entorno o de .env (el entorno manda):
#   RESPALDO_DESTINATARIO  correo o huella de la llave pública GPG del Administrador (obligatoria)
#   RESPALDO_DIR           carpeta local de respaldos (por defecto /var/backups/hogar)
#   RESPALDO_DISCO         punto de montaje del disco externo (por defecto, y si está vacía, /mnt/respaldos)
#   RESPALDO_SIN_DISCO     1 = sin copia al disco: solo en desarrollo y en los tests, nunca en el servidor
#                          (si existe el cron del hogar, $RESPALDO_CRON, el script se niega)
#   RESPALDO_DIAS          días que se conservan: un entero mayor que 0 (por defecto 14)
#   RESPALDO_CRON          ruta del cron del hogar, la señal del servidor (por defecto
#                          /etc/cron.d/hogar; los tests la cambian, porque crearla exige root)
# Al terminar bien, deja la hora en $RESPALDO_DIR/.ultimo-ok: el aviso de SSH la revisa (paso 12).
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=scripts/leer_env.sh
. scripts/leer_env.sh
leer_env

: "${RESPALDO_DESTINATARIO:?Falta RESPALDO_DESTINATARIO: la llave pública GPG del Administrador}"
dir=${RESPALDO_DIR:-/var/backups/hogar}
disco=${RESPALDO_DISCO:-/mnt/respaldos}   # vacía no salta la copia: un .env mal editado no la apaga
cron=${RESPALDO_CRON:-/etc/cron.d/hogar}
dias=${RESPALDO_DIAS:-14}

# Antes de respaldar nada: una configuración que no vale no deja ni respaldo ni marca de éxito.
# Con case y no con aritmética: con set -u, $((abc - 1)) falla con "unbound variable". Sin ceros
# a la izquierda: $((08 - 1)) lo leería en octal y fallaría. No hace falta la rama '': vacía,
# ${RESPALDO_DIAS:-14} ya la convierte en 14.
case $dias in
    *[!0-9]* | 0*)
        echo "backup_db: RESPALDO_DIAS='$dias' no vale: debe ser un entero mayor que 0, sin ceros a la izquierda (los días que se conservan)" >&2
        exit 1
        ;;
esac
if [ "${RESPALDO_SIN_DISCO:-}" = "1" ]; then
    if [ -e "$cron" ]; then
        echo "backup_db: RESPALDO_SIN_DISCO=1 no vale en el servidor del hogar ($cron existe): el respaldo necesita el disco externo" >&2
        exit 1
    fi
    disco=""
fi

# Nunca un respaldo sin cifrar: sin la llave pública, no se respalda
if ! gpg --batch --list-keys "$RESPALDO_DESTINATARIO" >/dev/null 2>&1; then
    echo "backup_db: no está la llave pública '$RESPALDO_DESTINATARIO' (impórtala con gpg --import)" >&2
    exit 1
fi

umask 077                                   # solo el dueño lee los respaldos
mkdir -p "$dir"
archivo="$dir/hogar-$(date +%Y%m%d-%H%M%S).dump.gpg"
destino=""                                  # la copia en el disco externo, si la hay
# Si algo falla, no queda un archivo a medias, ni aquí ni en el disco
trap 'rm -f "$archivo.parcial"; [ -z "$destino" ] || rm -f "$destino.parcial"' EXIT

# Como app_owner, dueño de todas las tablas (ADR-0026). Formato custom: ya va comprimido.
# Sin los datos de axes ni de las sesiones, que no salen del servidor (ADR-0022); su esquema sí va.
docker compose exec -T db pg_dump -U app_owner -d "$POSTGRES_DB" --format=custom \
    --exclude-table-data='axes_*' --exclude-table-data=django_session \
    | gpg --batch --yes --trust-model always --encrypt \
        --recipient "$RESPALDO_DESTINATARIO" --output "$archivo.parcial"
mv "$archivo.parcial" "$archivo"
echo "$(date -Iseconds) respaldo: $archivo ($(du -h "$archivo" | cut -f1))"

# Retención: los últimos $dias días
find "$dir" -maxdepth 1 -name 'hogar-*.dump.gpg' -mtime +"$((dias - 1))" -delete

# Copia al disco externo. Si no está montado, el respaldo local queda, el cron registra el error
# y la marca de éxito no se actualiza, así que el aviso de SSH lo muestra.
if [ -n "$disco" ]; then
    if ! mountpoint -q "$disco" 2>/dev/null; then
        echo "backup_db: el disco externo no está montado en $disco; el respaldo quedó solo en $dir" >&2
        exit 2
    fi
    mkdir -p "$disco/hogar"
    destino="$disco/hogar/$(basename "$archivo")"
    # Sin "&&": con set -e, un fallo dentro de "a && b" no detiene el script, y la marca se escribiría igual
    if ! cp "$archivo" "$destino.parcial"; then
        echo "backup_db: no se pudo copiar al disco externo ($disco): ¿lleno o en solo lectura?; el respaldo quedó solo en $dir" >&2
        exit 3
    fi
    mv "$destino.parcial" "$destino"         # un disco lleno no deja un respaldo truncado
    find "$disco/hogar" -maxdepth 1 -name 'hogar-*.dump.gpg' -mtime +"$((dias - 1))" -delete
fi
date -Iseconds > "$dir/.ultimo-ok"
