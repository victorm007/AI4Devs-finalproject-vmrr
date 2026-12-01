"""Makefile: la contraseña de app_owner no se ve y llega completa a docker compose (TK-01).

Corre el GNU Make del equipo sobre el Makefile de la raíz, desde un directorio temporal con un
.env de ejemplo (design, decisión 6 de la segunda revisión). Sin make en el equipo, se omite; el
job "herramientas" del CI (Ubuntu) sí lo tiene.

Segunda revisión de TK-01 (PR #3, mayor 1): test_make_n_no_muestra_la_contrasena. Rojo
comprobado: el Makefile expandía la contraseña al leer .env, así que make -n imprimía el valor
de DB_OWNER_PASSWORD en cada receta que corre pytest como app_owner.

Ajustes de la tercera revisión de TK-01 (PR #3):
- test_docker_compose_recibe_la_contrasena_completa (menores 3 y 4, y nit 1; design,
  decisiones 1 y 2): make test de verdad, sin -n, con un docker falso al principio del PATH
  que anota sus argumentos y el DB_PASSWORD de su entorno. 3 casos: .env con espacios y CRLF,
  .env con la clave 2 veces y sin .env con la clave en el entorno. Se omite si make no
  encuentra el docker falso (make sin /bin/bash, por ejemplo lanzado desde PowerShell en
  Windows). Rojo comprobado (en TK-01): la contraseña iba en los argumentos
  (DB_PASSWORD=<valor>), así que faltaba la línea DB_PASSWORD sin "=" en args.txt en los 3
  casos, y clave.txt quedaba vacío, porque docker no recibía DB_PASSWORD en su entorno.

Ajuste de la revisión de TK-03 (tk-03-ajustes-revision, m6): el pytest de la receta test es
'pytest -q -m "not e2e"', y no solo "pytest -q", que también aceptaba una receta con los e2e
(Scenario "make test no incluye los e2e"). Nace en verde: el Makefile ya lo tiene desde TK-03;
se valida quitando a propósito -m "not e2e" de la receta.

HB-10, parte A (cambio hb-10-parte-a-respaldos; decisión 2: el entorno, y la línea de comandos
de make, mandan sobre .env, que se lee completa y sin el \\r de CRLF; el Makefile ya no hace
-include .env. La decisión 2 leía la primera línea de una clave repetida; desde la revisión de
2b43a6e, la última):
- test_make_help_lista_22_comandos: los 18 de TK-01 más backup, restore, restore-ensayo y
  candado. Rojo esperado: hoy son 18.
- test_env_example_trae_el_hogar_de_la_demo: nace en verde (regresión de TK-01, criterio 4); se
  valida comentando la línea en .env.example.
- test_make_p_no_muestra_las_contrasenas (segunda revisión de TK-01, mayor 1). Rojo esperado:
  hoy -include .env hace que make -p imprima los 4 valores.
- test_make_n_format_no_oculta_fallos_de_djlint (revisión de TK-01, nit). Rojo esperado: hoy la
  receta lleva "|| true".
- Caso entorno-y-env del docker falso (revisión acotada de TK-01, menor 1). Rojo esperado: hoy
  gana el valor de .env.
- test_docker_compose_recibe_la_contrasena_completa (revisión acotada de TK-01, menor 2): fuera
  de Windows exige el código 0 antes de mirar clave.txt, y solo se omite en Windows o sin
  /bin/bash.
- test_migrate_sh_lee_espacios_y_crlf (revisión de TK-01, hallazgo 5 y nit). Rojo esperado: hoy
  migrate.sh arrastra el \\r de un .env en CRLF.
- test_migrate_sh_respeta_el_entorno (revisión acotada de TK-01, menor 1). Rojo esperado: hoy
  migrate.sh pisa el entorno con el valor de .env.
- test_docker_exec_reenvia_db_password (revisión acotada de TK-01, menor 3): nace en verde
  (regresión), con el servicio web corriendo; se valida quitando -e DB_PASSWORD del comando.

Ajustes de la revisión de 2b43a6e (HB-10, parte A; design, decisiones 10 y 11):
- Caso clave-duplicada de test_docker_compose_recibe_la_contrasena_completa (M1): gana la última
  línea de .env, como en docker compose, así que el esperado pasa de "demo-primera" a
  "demo-segunda". Rojo esperado: hoy el Makefile toma la primera (head -n 1).
- test_migrate_sh_lee_espacios_y_crlf y test_migrate_sh_respeta_el_entorno (m1): el docker falso
  anota también el DB_PASSWORD de su entorno en la llamada de migrate. La contraseña debe llegar
  ahí, y en los argumentos solo la línea DB_PASSWORD, sin "=" ni el valor. Rojo esperado: hoy
  migrate.sh pasa DB_PASSWORD=<valor> en los argumentos y docker no la recibe en su entorno.
- test_migrate_sh_con_clave_repetida_usa_la_ultima (M1): un .env con HOGAR_NOMBRE y
  DB_OWNER_PASSWORD repetidos. Rojo esperado: hoy migrate.sh toma la primera línea de cada una
  (y la contraseña no llega al entorno de docker).

Revisión acotada de e2f89f1 (HB-10, parte A; design, decisión 19; menor 3):
- test_migrate_sh_el_entorno_manda_con_claves_repetidas, con bash y con sh (en Ubuntu, dash, el
  del shebang de migrate.sh; en Windows, el sh de Git Bash). HOGAR_NOMBRE y DB_OWNER_PASSWORD
  en el entorno y repetidos en .env con otros valores: docker recibe los del entorno. Nace en
  verde (regresión); se valida con una mutación de leer_env que deja a la segunda línea de una
  clave repetida pisar el entorno. correr_migrate recibe ahora el intérprete (por omisión, bash,
  como hasta ahora).
"""

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
DEMO_HOGAR = "Hogar Gerontológico Demo"

# Valor de ejemplo: lleva "demo" para que el hook de secretos lo tome como ejemplo
CLAVE_DE_EJEMPLO = "demo-clave-make-7f3a"

# Variables que no deben llegar a make: una contraseña exportada en la terminal (los atajos de
# CLAUDE.md exportan .env) o los MAKEFLAGS de un make que llame a pytest
SIN_HEREDAR = ("DB_OWNER_PASSWORD", "DB_PASSWORD", "MAKEFLAGS", "MFLAGS", "MAKELEVEL")


def hay_make():
    if shutil.which("make") is None:
        pytest.skip("GNU Make no está instalado en este equipo")


def entorno_sin_heredar() -> dict[str, str]:
    return {clave: valor for clave, valor in os.environ.items() if clave not in SIN_HEREDAR}


@pytest.fixture
def directorio_con_env(tmp_path):
    hay_make()
    (tmp_path / ".env").write_text(
        f"DB_OWNER_PASSWORD={CLAVE_DE_EJEMPLO}\nPOSTGRES_DB=hogar_demo\n",
        encoding="utf-8",
        newline="\n",
    )
    return tmp_path


@pytest.mark.parametrize(
    ("target", "pytest_de_la_receta"),
    [
        # Scenario: make test no incluye los e2e (TK-03, cierre; revisión de TK-03, m6): los e2e
        # solo corren con make e2e
        ("test", 'pytest -q -m "not e2e"'),
        ("test-ci", 'pytest -m "not e2e and not lento"'),
        ("e2e", "pytest -m e2e e2e/"),
    ],
)
def test_make_n_no_muestra_la_contrasena(directorio_con_env, target, pytest_de_la_receta):
    # Scenario: make -n no muestra la contraseña (segunda revisión de TK-01, mayor 1)
    resultado = subprocess.run(
        [
            "make",
            "-n",
            "-C",
            str(directorio_con_env),
            "-f",
            str(RAIZ / "Makefile"),
            target,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno_sin_heredar(),
        check=False,
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    assert CLAVE_DE_EJEMPLO not in salida, salida
    # Control: la receta sí corre pytest como app_owner y le pasa la contraseña; lo que no
    # aparece es su valor, no el comando
    assert "docker compose exec -e DB_USER=app_owner" in salida, salida
    assert "DB_PASSWORD=" in salida, salida
    assert pytest_de_la_receta in salida, salida


# docker falso: anota el DB_PASSWORD de su entorno (sin salto de línea) y un argumento por línea
DOCKER_FALSO = """#!/bin/sh
printf '%s' "$DB_PASSWORD" > "$(dirname "$0")/clave.txt"
printf '%s\\n' "$@" > "$(dirname "$0")/args.txt"
"""

# (contenido del .env o None si no hay, DB_OWNER_PASSWORD del entorno de make o None, esperado,
# valores que no deben aparecer en los argumentos ni en la salida)
CASOS_DE_CLAVE = [
    pytest.param(
        "DB_OWNER_PASSWORD=demo clave con espacios\r\nPOSTGRES_DB=hogar_demo\r\n",
        None,
        "demo clave con espacios",
        ("demo clave con espacios",),
        id="espacios-crlf",
    ),
    # Revisión de 2b43a6e (M1): una clave repetida vale su última línea, como en docker compose
    pytest.param(
        "DB_OWNER_PASSWORD=demo-primera\nDB_OWNER_PASSWORD=demo-segunda\n",
        None,
        "demo-segunda",
        ("demo-primera", "demo-segunda"),
        id="clave-duplicada",
    ),
    pytest.param(
        None,
        "demo-del-entorno",
        "demo-del-entorno",
        ("demo-del-entorno",),
        id="entorno-sin-env",
    ),
    # HB-10 (decisión 2): el entorno manda sobre .env
    pytest.param(
        "DB_OWNER_PASSWORD=demo-del-archivo\n",
        "demo-del-entorno",
        "demo-del-entorno",
        ("demo-del-entorno", "demo-del-archivo"),
        id="entorno-y-env",
    ),
]


@pytest.mark.parametrize(("env", "del_entorno", "esperado", "ocultos"), CASOS_DE_CLAVE)
def test_docker_compose_recibe_la_contrasena_completa(tmp_path, env, del_entorno, esperado, ocultos):
    # Scenario: docker compose recibe la contraseña completa (tercera revisión de TK-01,
    # menores 3 y 4)
    hay_make()
    binarios = tmp_path / "bin"
    binarios.mkdir()
    docker = binarios / "docker"
    docker.write_text(DOCKER_FALSO, encoding="utf-8", newline="\n")
    docker.chmod(docker.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    if env is not None:
        # newline="" respeta los \r\n del caso: sin él, Python escribiría los \n tal cual
        (tmp_path / ".env").write_text(env, encoding="utf-8", newline="")

    entorno = entorno_sin_heredar()
    if del_entorno is not None:
        entorno["DB_OWNER_PASSWORD"] = del_entorno
    entorno["PATH"] = str(binarios) + os.pathsep + entorno.get("PATH", "")

    resultado = subprocess.run(
        ["make", "-C", str(tmp_path), "-f", str(RAIZ / "Makefile"), "test"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno,
        check=False,
        timeout=120,
    )
    salida = resultado.stdout + resultado.stderr
    clave = binarios / "clave.txt"
    # Fuera de Windows, un fallo antes de llegar a docker es un fallo del Makefile, no una omisión
    # (revisión acotada de TK-01, menor 2): el código de salida va antes de mirar clave.txt
    if os.name != "nt":
        assert resultado.returncode == 0, salida
    # Solo en Windows (o sin /bin/bash) puede que make no encuentre el docker falso: la receta
    # falla con "docker: not found" (o corre el docker real), y eso no es un fallo del Makefile
    if not clave.exists():
        if os.name == "nt" or not Path("/bin/bash").exists():
            pytest.skip(
                "make no encontró el docker falso (¿make sin /bin/bash, p. ej. lanzado desde PowerShell en Windows?)"
            )
        pytest.fail(f"docker falso sin llamar: make no llegó a docker\n{salida}")
    assert resultado.returncode == 0, salida
    argumentos = (binarios / "args.txt").read_text(encoding="utf-8")
    lineas = argumentos.splitlines()

    # El valor completo: con sus espacios, sin el \r del CRLF y de la fuente que manda
    assert clave.read_text(encoding="utf-8") == esperado
    # Ni en los argumentos de docker ni en lo que imprime make
    for valor in ocultos:
        assert valor not in argumentos, argumentos
        assert valor not in resultado.stdout, resultado.stdout
        assert valor not in resultado.stderr, resultado.stderr
    # Control: docker sí recibió el exec como app_owner, y DB_PASSWORD como nombre sin valor
    # (-e DB_PASSWORD copia el valor del entorno del proceso)
    for esperada in ("compose", "exec", "-e", "DB_USER=app_owner", "DB_PASSWORD"):
        assert esperada in lineas, lineas
    assert not [linea for linea in lineas if linea.startswith("DB_PASSWORD=")], lineas


# --- HB-10, parte A -----------------------------------------------------------------------------

COMANDOS_QUE_DEBE_LISTAR = ("e2e", "actualizar", "backup", "restore", "restore-ensayo", "candado")


def test_make_help_lista_22_comandos(directorio_con_env):
    # Scenario: make help lista los comandos (TK-01, criterio 3; HB-10, paso 4)
    resultado = subprocess.run(
        ["make", "-s", "-C", str(directorio_con_env), "-f", str(RAIZ / "Makefile"), "help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno_sin_heredar(),
        check=False,
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    comandos = [linea.split()[1] for linea in resultado.stdout.splitlines() if linea.startswith("  make ")]
    assert len(comandos) == 22, comandos
    for comando in COMANDOS_QUE_DEBE_LISTAR:
        assert comando in comandos, comandos


def test_env_example_trae_el_hogar_de_la_demo():
    # Scenario: .env.example trae el Hogar de la demo sin comentar (TK-01, criterio 4). Regresión
    lineas = (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines()
    assert f"HOGAR_NOMBRE={DEMO_HOGAR}" in lineas


# Valores de ejemplo: llevan "demo" para que el hook de secretos los tome como ejemplo
CONTRASENAS_DE_EJEMPLO = {
    "DB_OWNER_PASSWORD": "demo-owner-make-p-41b2",
    "DB_APP_PASSWORD": "demo-app-make-p-41b2",
    "POSTGRES_PASSWORD": "demo-postgres-make-p-41b2",
    "SECRET_KEY": "demo-secret-key-make-p-41b2",
}


def test_make_p_no_muestra_las_contrasenas(tmp_path):
    # Scenario: make -p no muestra las contraseñas de .env (segunda revisión de TK-01, mayor 1)
    hay_make()
    (tmp_path / ".env").write_text(
        "".join(f"{clave}={valor}\n" for clave, valor in CONTRASENAS_DE_EJEMPLO.items()) + "POSTGRES_DB=hogar_demo\n",
        encoding="utf-8",
        newline="\n",
    )
    entorno = {clave: valor for clave, valor in entorno_sin_heredar().items() if clave not in CONTRASENAS_DE_EJEMPLO}
    resultado = subprocess.run(
        ["make", "-p", "-C", str(tmp_path), "-f", str(RAIZ / "Makefile"), "help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno,
        check=False,
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    # Control: make -p sí imprimió su base de datos (las reglas, entre ellas la de help)
    assert "help:" in resultado.stdout, salida
    for clave, valor in CONTRASENAS_DE_EJEMPLO.items():
        assert valor not in salida, f"{clave} aparece en la salida de make -p"


def test_make_n_format_no_oculta_fallos_de_djlint(directorio_con_env):
    # Scenario: make format no oculta un fallo de djLint (revisión de TK-01, nit)
    resultado = subprocess.run(
        ["make", "-n", "-C", str(directorio_con_env), "-f", str(RAIZ / "Makefile"), "format"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno_sin_heredar(),
        check=False,
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    assert "djlint . --check" in salida, salida  # control: la receta sí comprueba con djLint
    assert "|| true" not in salida, salida


def _de_git_bash(programa):
    """La ruta completa del programa. En Windows, solo el de Git Bash: "bash" a secas ejecuta el
    de WSL (System32 va antes que el PATH), que no hereda las variables de entorno (como en
    tests/test_respaldos.py)."""
    ruta = shutil.which(programa)
    if ruta and os.name == "nt" and "\\git\\" not in ruta.lower():
        return None
    return ruta


BASH = _de_git_bash("bash")
# El sh del shebang de migrate.sh: dash en Ubuntu (el CI); en Windows, el de Git Bash
SH = _de_git_bash("sh")
INTERPRETES = {"bash": BASH, "sh": SH}


def posix(ruta):
    """La ruta como la entiende el bash de Git Bash en Windows (/c/...); en Linux, tal cual."""
    texto = Path(ruta).as_posix()
    if os.name == "nt" and texto[1:2] == ":":
        texto = "/" + texto[0].lower() + texto[2:]
    return texto


# docker falso para migrate.sh: agrega sus argumentos (uno por línea) en cada llamada y anota el
# HOGAR_NOMBRE de su entorno, sin salto de línea. En la llamada que migra (un argumento
# "migrate"), anota también el DB_PASSWORD de su entorno (revisión de 2b43a6e, m1)
DOCKER_FALSO_MIGRATE = """#!/bin/sh
printf '%s' "$HOGAR_NOMBRE" > "$(dirname "$0")/hogar.txt"
for argumento in "$@"; do
    if [ "$argumento" = migrate ]; then
        printf '%s' "$DB_PASSWORD" > "$(dirname "$0")/clave.txt"
    fi
done
printf '%s\\n' "$@" >> "$(dirname "$0")/args.txt"
"""

# Lo que migrate.sh no debe heredar de la sesión: la prueba decide qué trae el entorno
SIN_HEREDAR_MIGRATE = SIN_HEREDAR + ("HOGAR_NOMBRE",)


def correr_migrate(tmp_path, contenido_env, del_entorno=None, shell="bash"):
    """Corre scripts/migrate.sh con cwd=tmp_path (su .env) y un docker falso delante en el PATH.

    shell elige el intérprete ("bash", por omisión, o "sh"); sin él en el equipo, se omite.
    Devuelve el resultado, los argumentos que recibió docker (un renglón por argumento, sin
    normalizar los fines de línea), el HOGAR_NOMBRE de su entorno y el DB_PASSWORD del entorno de
    la llamada que migra (None si ninguna llamada llevaba el argumento migrate).
    """
    interprete = INTERPRETES[shell]
    if interprete is None:
        pytest.skip(f"sin el {shell} de Git Bash (o de Linux)")
    binarios = tmp_path / "bin"
    binarios.mkdir()
    docker = binarios / "docker"
    docker.write_text(DOCKER_FALSO_MIGRATE, encoding="utf-8", newline="\n")
    docker.chmod(docker.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    # newline="" respeta los \r\n del caso
    (tmp_path / ".env").write_text(contenido_env, encoding="utf-8", newline="")

    entorno = {clave: valor for clave, valor in os.environ.items() if clave not in SIN_HEREDAR_MIGRATE}
    entorno.update(del_entorno or {})
    entorno["PATH"] = str(binarios) + os.pathsep + entorno.get("PATH", "")

    resultado = subprocess.run(
        [interprete, posix(RAIZ / "scripts" / "migrate.sh")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno,
        check=False,
        timeout=120,
    )
    salida = resultado.stdout + resultado.stderr
    argumentos = binarios / "args.txt"
    assert argumentos.exists(), f"migrate.sh no llamó a docker\n{salida}"
    # En bytes: leer en modo texto convertiría un \r suelto en salto de línea y lo escondería
    lineas = argumentos.read_bytes().decode("utf-8").split("\n")
    hogar = (binarios / "hogar.txt").read_bytes().decode("utf-8")
    ruta_clave = binarios / "clave.txt"
    clave = ruta_clave.read_bytes().decode("utf-8") if ruta_clave.exists() else None
    return resultado, lineas, hogar, clave


def comprobar_clave_fuera_de_los_argumentos(lineas, clave, *valores):
    """La contraseña llega en el entorno de docker, no en sus argumentos (revisión de 2b43a6e, m1).

    -e DB_PASSWORD, sin "=", hace que docker la copie de su entorno al contenedor; ningún
    argumento lleva DB_PASSWORD=<valor> ni ninguno de los valores de ejemplo.
    """
    assert "DB_PASSWORD" in lineas, lineas
    assert not [linea for linea in lineas if linea.startswith("DB_PASSWORD=")], lineas
    argumentos = "\n".join(lineas)
    for valor in valores:
        assert valor not in argumentos, lineas
    # Control: es la migración como app_owner
    assert "DB_USER=app_owner" in lineas, lineas
    assert "migrate" in lineas, lineas
    # El docker falso anota la clave solo en la llamada que migra: None, si no la hubo
    assert clave is not None, "docker no recibió la llamada de migrate"


def test_migrate_sh_lee_espacios_y_crlf(tmp_path):
    # Scenario: migrate.sh con espacios y CRLF (revisión de TK-01, hallazgo 5 y nit; revisión de
    # 2b43a6e, m1: la contraseña en el entorno de docker, no en sus argumentos)
    resultado, lineas, hogar, clave = correr_migrate(
        tmp_path,
        f"HOGAR_NOMBRE={DEMO_HOGAR}\r\nDB_OWNER_PASSWORD=demo clave owner\r\n",
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    assert "command not found" not in salida, salida
    comprobar_clave_fuera_de_los_argumentos(lineas, clave, "demo clave owner")
    # Completos y sin el \r del CRLF
    assert hogar == DEMO_HOGAR, repr(hogar)
    assert clave == "demo clave owner", repr(clave)


def test_migrate_sh_respeta_el_entorno(tmp_path):
    # Scenario: migrate.sh respeta el entorno (revisión acotada de TK-01, menor 1; revisión de
    # 2b43a6e, m1)
    resultado, lineas, _, clave = correr_migrate(
        tmp_path,
        "DB_OWNER_PASSWORD=demo-del-archivo\n",
        {"DB_OWNER_PASSWORD": "demo-del-entorno"},
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    comprobar_clave_fuera_de_los_argumentos(lineas, clave, "demo-del-entorno", "demo-del-archivo")
    assert clave == "demo-del-entorno", repr(clave)


def test_migrate_sh_con_clave_repetida_usa_la_ultima(tmp_path):
    # Scenario: Una clave repetida vale lo mismo que en docker compose (revisión de 2b43a6e, M1).
    # Sin HOGAR_NOMBRE ni DB_OWNER_PASSWORD en el entorno (SIN_HEREDAR_MIGRATE): manda .env
    resultado, lineas, hogar, clave = correr_migrate(
        tmp_path,
        f"HOGAR_NOMBRE={DEMO_HOGAR}\n"
        "HOGAR_NOMBRE=Hogar San José\n"
        "DB_OWNER_PASSWORD=demo-primera\n"
        "DB_OWNER_PASSWORD=demo-segunda\n",
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    comprobar_clave_fuera_de_los_argumentos(lineas, clave, "demo-primera", "demo-segunda")
    assert hogar == "Hogar San José", repr(hogar)
    assert clave == "demo-segunda", repr(clave)


@pytest.mark.parametrize("shell", ["bash", "sh"])
def test_migrate_sh_el_entorno_manda_con_claves_repetidas(tmp_path, shell):
    """Scenario: El entorno manda aunque la clave se repita en .env (revisión acotada de e2f89f1,
    menor 3).

    Con bash y con sh: en Ubuntu, sh es dash, el intérprete del shebang de migrate.sh
    (#!/bin/sh), así que el caso "sh" es el de ./scripts/migrate.sh en el CI y en el servidor
    del hogar; en Windows, el sh de Git Bash. Regresión: nace en verde; se valida con una
    mutación de leer_env que deja a la segunda línea de una clave repetida pisar el entorno.
    """
    del_entorno = {"HOGAR_NOMBRE": "Hogar del Entorno Demo", "DB_OWNER_PASSWORD": "demo-del-entorno"}
    resultado, lineas, hogar, clave = correr_migrate(
        tmp_path,
        f"HOGAR_NOMBRE={DEMO_HOGAR}\n"
        "HOGAR_NOMBRE=Hogar San José\n"
        "DB_OWNER_PASSWORD=demo-archivo-1\n"
        "DB_OWNER_PASSWORD=demo-archivo-2\n",
        del_entorno,
        shell=shell,
    )
    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, salida
    # Ningún valor de .env llega a los argumentos de docker (ni los del entorno)
    comprobar_clave_fuera_de_los_argumentos(
        lineas, clave, "demo-del-entorno", "demo-archivo-1", "demo-archivo-2", DEMO_HOGAR, "Hogar San José"
    )
    # docker recibe en su entorno los valores del entorno, ni la primera ni la última línea de .env
    assert hogar == "Hogar del Entorno Demo", repr(hogar)
    assert clave == "demo-del-entorno", repr(clave)


def _servicio_corriendo(servicio):
    if shutil.which("docker") is None:
        return False
    r = subprocess.run(
        ["docker", "compose", "ps", "--status", "running", "--services"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    )
    return r.returncode == 0 and servicio in r.stdout.split()


def test_docker_exec_reenvia_db_password():
    # Scenario: El contenedor recibe la contraseña sin que vaya en los argumentos (revisión
    # acotada de TK-01, menor 3). Regresión: nace en verde; se valida quitando -e DB_PASSWORD
    if not _servicio_corriendo("web"):
        pytest.skip("sin el servicio web corriendo (make up)")
    valor = "demo-reenvio-7c1d"
    resultado = subprocess.run(
        ["docker", "compose", "exec", "-T", "-e", "DB_PASSWORD", "web", "printenv", "DB_PASSWORD"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "DB_PASSWORD": valor},
        check=False,
        timeout=60,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert resultado.stdout.strip() == valor
