"""app/Dockerfile: el registro de acceso de Gunicorn sin la query string.

HB-10, antes de la parte B (openspec/changes/hb-10-registro-y-estaticos/). Lee el CMD del
Dockerfile, sin construir la imagen: su última instrucción CMD, en forma JSON, sigue arrancando
gunicorn config.wsgi:application con --access-logfile - (la salida del contenedor), y su
--access-logformat anota el método (%(m)s), la ruta sin la query string (%(U)s) y el código
(%(s)s), sin la línea completa (%(r)s), la query string (%(q)s) ni el Referer (%(f)s o
%({referer}i)s): una búsqueda puede llevar el nombre de un Residente (LFPDPPP).

Rojo esperado: test_el_formato_de_acceso_de_gunicorn_no_lleva_la_query_string falla porque el
CMD no tiene --access-logformat (Gunicorn usa su formato por omisión, con %(r)s y %(f)s).
"""

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DOCKERFILE = RAIZ / "app" / "Dockerfile"


def instrucciones():
    """Las instrucciones del Dockerfile, con las líneas continuadas (\\) unidas y sin comentarios."""
    # Control: el archivo existe
    assert DOCKERFILE.is_file(), DOCKERFILE
    resultado = []
    actual = ""
    for linea in DOCKERFILE.read_text(encoding="utf-8").splitlines():
        if not actual and (not linea.strip() or linea.lstrip().startswith("#")):
            continue
        if actual and linea.lstrip().startswith("#"):
            continue  # un comentario dentro de una instrucción continuada
        if linea.rstrip().endswith("\\"):
            actual += linea.rstrip()[:-1] + " "
            continue
        resultado.append((actual + linea).strip())
        actual = ""
    if actual.strip():
        resultado.append(actual.strip())
    return resultado


def argumentos_del_cmd():
    """Los argumentos de la última instrucción CMD, que debe estar en forma JSON."""
    cmds = [i for i in instrucciones() if re.match(r"CMD\s", i, re.IGNORECASE)]
    # Control: hay un CMD
    assert cmds, instrucciones()
    argumentos = json.loads(cmds[-1][3:].strip())
    assert isinstance(argumentos, list) and all(isinstance(a, str) for a in argumentos), argumentos
    return argumentos


def valor_de(argumentos, opcion):
    """El valor de `opcion`, escrito como `--opcion valor` o `--opcion=valor` (None si no está)."""
    for indice, argumento in enumerate(argumentos):
        if argumento == opcion and indice + 1 < len(argumentos):
            return argumentos[indice + 1]
        if argumento.startswith(opcion + "="):
            return argumento[len(opcion) + 1 :]
    return None


def test_el_formato_de_acceso_de_gunicorn_no_lleva_la_query_string():
    # Scenario: El formato de acceso de Gunicorn sin la query string (HB-10, antes de la parte B)
    argumentos = argumentos_del_cmd()
    # Regresión: sigue arrancando la aplicación y escribiendo el acceso en la salida del contenedor
    assert argumentos[:2] == ["gunicorn", "config.wsgi:application"], argumentos
    assert valor_de(argumentos, "--access-logfile") == "-", argumentos
    formato = valor_de(argumentos, "--access-logformat")
    assert formato, argumentos
    # El método, la ruta sin la query string y el código
    for variable in ("%(m)s", "%(U)s", "%(s)s"):
        assert variable in formato, (variable, formato)
    # Ni la línea completa, ni la query string, ni el Referer
    for variable in ("%(r)s", "%(q)s", "%(f)s"):
        assert variable not in formato, (variable, formato)
    assert "{referer}i" not in formato.lower(), formato
