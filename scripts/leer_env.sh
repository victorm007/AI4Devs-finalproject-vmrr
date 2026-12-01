# Exporta las variables de .env que el entorno no trae ya (HB-10). Una sola regla para el Makefile,
# migrate.sh y los scripts: el entorno manda; lo que no trae sale de la última línea de .env que lo
# define, como en docker compose, completa (los valores pueden llevar espacios y no llevan
# comillas) y sin el \r de un CRLF.
# Lectura línea por línea, sin pasar por el shell: con ". ./.env", un valor con espacios
# (HOGAR_NOMBRE=Hogar Gerontológico Demo) se leería como una asignación seguida de un comando.
# Lee el .env del directorio actual. Uso: . scripts/leer_env.sh && leer_env
# shellcheck shell=sh
leer_env() {
    cr=$(printf '\r')
    _leer_env_vistas=' '        # claves de .env ya vistas, entre espacios
    _leer_env_del_entorno=' '   # las que el entorno traía antes de leer .env: esas no se pisan
    while IFS= read -r linea || [ -n "$linea" ]; do
        linea=${linea%"$cr"}                                  # un .env en CRLF
        case $linea in '' | '#'*) continue ;; esac
        clave=${linea%%=*}
        case $clave in '' | *[!A-Za-z0-9_]*) continue ;; esac
        # La primera vez que aparece una clave se mira si el entorno ya la trae. Después ya no:
        # lo que exporta esta función cuenta como entorno, y la primera línea taparía a la última.
        case $_leer_env_vistas in
            *" $clave "*) ;;
            *)
                _leer_env_vistas="$_leer_env_vistas$clave "
                if printenv "$clave" >/dev/null; then
                    _leer_env_del_entorno="$_leer_env_del_entorno$clave "
                fi
                ;;
        esac
        # ${linea?}: se exporta la asignación CLAVE=valor que contiene la variable (ShellCheck
        # SC2163). Cada línea pisa la anterior, así que gana la última, como en docker compose.
        case $_leer_env_del_entorno in
            *" $clave "*) ;;                                  # el entorno manda
            *) export "${linea?}" ;;
        esac
    done < .env
}
