# Exporta las variables de .env que el entorno no trae ya (HB-10). Una sola regla para el Makefile,
# migrate.sh y los scripts: el entorno manda; lo que no trae sale de la primera línea de .env que lo
# define, completa (los valores pueden llevar espacios y no llevan comillas) y sin el \r de un CRLF.
# Lectura línea por línea, sin pasar por el shell: con ". ./.env", un valor con espacios
# (HOGAR_NOMBRE=Hogar Gerontológico Demo) se leería como una asignación seguida de un comando.
# Lee el .env del directorio actual. Uso: . scripts/leer_env.sh && leer_env
# shellcheck shell=sh
leer_env() {
    cr=$(printf '\r')
    while IFS= read -r linea || [ -n "$linea" ]; do
        linea=${linea%"$cr"}                                  # un .env en CRLF
        case $linea in '' | '#'*) continue ;; esac
        clave=${linea%%=*}
        case $clave in '' | *[!A-Za-z0-9_]*) continue ;; esac
        # ${linea?}: se exporta la asignación CLAVE=valor que contiene la variable (ShellCheck SC2163).
        # Como lo ya exportado cuenta como entorno, gana la primera línea de .env que la define.
        printenv "$clave" >/dev/null || export "${linea?}"   # el entorno manda
    done < .env
}
