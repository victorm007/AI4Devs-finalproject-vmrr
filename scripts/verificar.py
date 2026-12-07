"""Verificador de calidad estática: ruff (Python) y djLint (plantillas de Django).

Es el mismo en los 3 lugares donde se usa (readme, secciones 2.4 y 7.3):
- El job `lint` del CI:             python scripts/verificar.py --modo local
- El hook PreToolUse de Claude Code, antes de cada `git commit`
  (.claude/hooks/verificar_antes_commit.py).
- A mano, desde la raíz:            python scripts/verificar.py [--corregir]

Corre desde app/ y con la configuración de app/pyproject.toml:
  1. ruff check .
  2. ruff format --check .
  3. djlint . --check   (solo si hay plantillas .html)
  4. djlint . --lint

Con --corregir, primero formatea (ruff format, ruff check --fix, djlint --reformat)
y después verifica. Con rutas de archivos (dentro de app/), revisa solo esos
archivos: así lo usa el hook PostToolUse (.claude/hooks/formatear_codigo.py).

Dónde busca ruff y djLint (--modo):
  auto    (por defecto) el contenedor `web` si está corriendo, que tiene las
          versiones fijadas en requirements-dev.txt; si no, las del equipo.
  docker  solo el contenedor `web`.
  local   solo las del equipo (el CI las instala desde requirements-dev.txt).

Con --herramientas revisa, en lugar de app/, las herramientas del repositorio
(scripts/, .claude/hooks/ y tests/) con ruff y la configuración de ruff.toml de la
raíz. Usa siempre el ruff del equipo, porque el contenedor `web` solo ve app/. Lo
corre el job `herramientas` del CI, junto con `pytest tests`. Después de ruff corre
`shellcheck -x` sobre los scripts de shell (SCRIPTS_SHELL: scripts/*.sh y
db/init/*.sh; HB-10, ADR-0024), con el shellcheck del equipo o, si no lo hay, con la
imagen de Docker de versión fija (IMAGEN_SHELLCHECK). Sin ninguno de los 2 (o si la imagen
no corre o no termina en SEGUNDOS_SHELLCHECK), solo lo avisa y no cambia el código de salida,
salvo con VERIFICAR_EXIGIR_SHELLCHECK=1, que lo convierte en error: así lo corre el job
`herramientas` del CI, con el shellcheck de la misma versión que la imagen. Si el shellcheck
del equipo no termina a tiempo, falla. Sin ruff, ShellCheck corre igual: sale con 1 si
encuentra avisos y con 3 si no.

Códigos de salida:
  0  sin errores, o nada que verificar (todavía no existe app/manage.py)
  1  hay errores de lint o de formato, o avisos de ShellCheck (--herramientas)
  3  no hay ruff/djLint disponibles (ni el contenedor ni en el equipo); con --herramientas,
     no hay ruff y ShellCheck no encontró avisos

Solo usa la biblioteca estándar de Python 3.10 o posterior.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "app"
# Lo mismo que extend_exclude de [tool.djlint] en app/pyproject.toml (HB-02)
EXCLUIDOS = ("staticfiles", "static/vendor", "htmlcov", "test-results", ".venv", "venv", "node_modules")

SIN_HERRAMIENTAS = 3
# Herramientas del repositorio (fuera de app/), con la configuración de ruff.toml
RUTAS_HERRAMIENTAS = ("scripts", ".claude/hooks", "tests")
# Scripts de shell que revisa ShellCheck (HB-10, paso 4), relativos a la raíz y sin subcarpetas
SCRIPTS_SHELL = ("scripts/*.sh", "db/init/*.sh")
# Versión fija: la última estable al escribirlo (HB-10). El job herramientas del CI instala el
# binario de la misma versión (lo comprueba tests/test_verificar.py)
IMAGEN_SHELLCHECK = "koalaman/shellcheck:v0.11.0"
AVISO_SIN_SHELLCHECK = (
    "No encuentro ShellCheck en el equipo ni Docker para correr su imagen "
    f"({IMAGEN_SHELLCHECK}): no reviso los scripts de shell. Lo revisa el job herramientas del CI."
)
# Con esta variable en 1 (el job herramientas del CI), no tener ShellCheck es un error
EXIGIR_SHELLCHECK = "VERIFICAR_EXIGIR_SHELLCHECK"
FALTA_SHELLCHECK = (
    f"{EXIGIR_SHELLCHECK}=1 y no encuentro ShellCheck en el equipo ni Docker para correr su imagen "
    f"({IMAGEN_SHELLCHECK}): no puedo revisar los scripts de shell."
)
# docker run sale con 125 cuando el propio Docker falla (por ejemplo, sin red para bajar la imagen)
DOCKER_RUN_FALLA = 125
# Lo que devuelve correr() si el comando no termina a tiempo (el mismo código que timeout(1))
TIEMPO_AGOTADO = 124
SEGUNDOS_MAXIMOS = 300
# ShellCheck (binario o imagen, con su docker pull) y docker info se cortan antes: el hook de
# commit le da 120 s a todo --herramientas (lo comprueba tests/test_verificar.py). Con la imagen,
# un docker pull lento solo avisa; el binario que no termina falla
SEGUNDOS_SHELLCHECK = 90
SEGUNDOS_DOCKER_INFO = 10


def _excluido(relativa: str) -> bool:
    return any(f"/{e}/" in f"/{relativa}/" for e in EXCLUIDOS)


def hay_plantillas() -> bool:
    return any(not _excluido(p.relative_to(APP).as_posix()) for p in APP.rglob("*.html"))


def _web_corriendo() -> bool:
    if not shutil.which("docker") or not (RAIZ / "docker-compose.yml").exists():
        return False
    try:
        r = subprocess.run(
            ["docker", "compose", "ps", "--status", "running", "--services"],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0 and "web" in r.stdout.split()


def elegir_ejecutor(modo: str) -> tuple[list[str], Path, str] | None:
    """Prefijo del comando, carpeta desde la que se corre y descripción."""
    if modo in ("auto", "docker") and _web_corriendo():
        # Dentro del contenedor el directorio de trabajo es /app (= ./app)
        return ["docker", "compose", "exec", "-T", "web"], RAIZ, "contenedor web"
    if modo in ("auto", "local") and shutil.which("ruff") and shutil.which("djlint"):
        return [], APP, "herramientas del equipo"
    return None


def correr(prefijo: list[str], cwd: Path, args: list[str], timeout: int = SEGUNDOS_MAXIMOS) -> tuple[int, str]:
    """Código de salida y salida del comando. Si no termina a tiempo (por ejemplo, un docker pull
    lento), (TIEMPO_AGOTADO, motivo) en lugar de la traza de TimeoutExpired."""
    comando = [*prefijo, *args]
    try:
        r = subprocess.run(comando, cwd=cwd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return TIEMPO_AGOTADO, f"{' '.join(comando)} no terminó en {timeout} s."
    salida = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip()
    return r.returncode, salida


def _relativas(archivos: list[str]) -> tuple[list[str], list[str]]:
    """Separa en .py y .html las rutas que están dentro de app/ (relativas a app/)."""
    py: list[str] = []
    html: list[str] = []
    for a in archivos:
        p = Path(a)
        p = (p if p.is_absolute() else Path.cwd() / p).resolve()
        try:
            rel = p.relative_to(APP).as_posix()
        except ValueError:
            continue  # fuera de app/: ni ruff ni djLint tienen su configuración ahí
        if _excluido(rel):
            continue
        if p.suffix == ".py":
            py.append(rel)
        elif p.suffix == ".html":
            html.append(rel)
    return py, html


def scripts_de_shell(raiz: Path) -> list[str]:
    """Los scripts de los globs de SCRIPTS_SHELL bajo raiz, relativos a ella, en forma posix y en orden."""
    return sorted(
        {p.relative_to(raiz).as_posix() for patron in SCRIPTS_SHELL for p in raiz.glob(patron) if p.is_file()}
    )


def _docker_disponible() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        r = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, timeout=SEGUNDOS_DOCKER_INFO
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0  # el cliente sin el servicio de Docker no sirve


def comando_shellcheck() -> list[str] | None:
    """El shellcheck del equipo; si no, docker run con su imagen de versión fija; None sin ninguno."""
    local = shutil.which("shellcheck")
    if local:
        return [local]
    if _docker_disponible():
        return ["docker", "run", "--rm", IMAGEN_SHELLCHECK]
    return None


def _sin_shellcheck(detalle: str = "") -> tuple[int, str]:
    """Sin ShellCheck: (0, aviso), o (1, error) con VERIFICAR_EXIGIR_SHELLCHECK=1."""
    exigido = os.environ.get(EXIGIR_SHELLCHECK) == "1"
    codigo, motivo = (1, FALTA_SHELLCHECK) if exigido else (0, AVISO_SIN_SHELLCHECK)
    return codigo, f"{motivo}\n{detalle}" if detalle else motivo


def revisar_shellcheck(raiz: Path, rutas: list[str]) -> tuple[int, str]:
    """shellcheck -x sobre rutas (relativas a raiz), desde raiz. Sin ShellCheck, (0, aviso), salvo
    que se exija (VERIFICAR_EXIGIR_SHELLCHECK=1)."""
    comando = comando_shellcheck()
    if comando is None:
        return _sin_shellcheck()
    if not rutas:
        return 0, "No hay scripts de shell que revisar."
    docker = comando[-1] == IMAGEN_SHELLCHECK
    if not docker:
        # El binario del equipo: si se agota el tiempo, es un error (TIEMPO_AGOTADO), no un aviso
        return correr(comando, raiz, ["-x", *rutas], timeout=SEGUNDOS_SHELLCHECK)
    # La raíz montada en /mnt, de solo lectura: así valen las rutas relativas y los source de -x
    comando = [*comando[:-1], "-v", f"{raiz}:/mnt:ro", "-w", "/mnt", IMAGEN_SHELLCHECK]
    codigo, salida = correr(comando, raiz, ["-x", *rutas], timeout=SEGUNDOS_SHELLCHECK)
    if codigo in (DOCKER_RUN_FALLA, TIEMPO_AGOTADO):
        return _sin_shellcheck(salida)
    return codigo, salida


def verificar_herramientas(corregir: bool) -> int:
    """ruff sobre scripts/, .claude/hooks/ y tests/, con el ruff del equipo y ruff.toml, y
    ShellCheck sobre los scripts de shell. Sin ruff, ShellCheck corre igual: si encuentra avisos
    sale con 1, y si no, con SIN_HERRAMIENTAS."""
    hay_ruff = bool(shutil.which("ruff"))
    if not hay_ruff:
        print(
            "No encuentro ruff en el equipo para revisar las herramientas del repositorio "
            "(el contenedor web solo ve app/). Lo revisa el job herramientas del CI.",
            file=sys.stderr,
        )
    rutas = [r for r in RUTAS_HERRAMIENTAS if (RAIZ / r).exists()]
    if corregir and hay_ruff:
        correr([], RAIZ, ["ruff", "format", *rutas])
        correr([], RAIZ, ["ruff", "check", "--fix", *rutas])
    fallidos = []
    revisiones = (
        (("ruff check", ["ruff", "check", *rutas]), ("ruff format --check", ["ruff", "format", "--check", *rutas]))
        if hay_ruff
        else ()
    )
    for nombre, comando in revisiones:
        codigo, salida = correr([], RAIZ, comando)
        print(f"- {nombre} ({', '.join(rutas)}): {'bien' if codigo == 0 else 'FALLA'}")
        if codigo != 0:
            fallidos.append(nombre)
            print(salida)
    scripts = scripts_de_shell(RAIZ)
    codigo, salida = revisar_shellcheck(RAIZ, scripts)
    if codigo == 0 and salida.startswith(AVISO_SIN_SHELLCHECK):
        print(f"- shellcheck: {salida}", file=sys.stderr)  # solo avisa: no cambia el código de salida
    else:
        print(
            f"- shellcheck -x ({len(scripts)} scripts de {', '.join(SCRIPTS_SHELL)}): {'bien' if codigo == 0 else 'FALLA'}"
        )
        if codigo != 0:
            fallidos.append("shellcheck")
            print(salida)
    if fallidos:
        print(
            f"\nLas herramientas tienen errores ({', '.join(fallidos)}). El formato de Python se corrige con: "
            "python scripts/verificar.py --herramientas --corregir; los avisos de ShellCheck, a mano."
        )
        return 1
    if not hay_ruff:
        return SIN_HERRAMIENTAS
    print("\nHerramientas del repositorio sin errores de lint, de formato ni de ShellCheck.")
    return 0


def main() -> int:
    for flujo in (sys.stdout, sys.stderr):  # djLint imprime emojis; la consola de Windows no es UTF-8
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="ruff y djLint, igual que el job lint del CI.")
    parser.add_argument("archivos", nargs="*", help="solo estos archivos (dentro de app/)")
    parser.add_argument("--corregir", action="store_true", help="formatea antes de verificar")
    parser.add_argument("--modo", choices=("auto", "docker", "local"), default="auto")
    parser.add_argument(
        "--herramientas", action="store_true", help="revisa scripts/, .claude/hooks/ y tests/ en lugar de app/"
    )
    opciones = parser.parse_args()

    if opciones.herramientas:
        return verificar_herramientas(opciones.corregir)

    if not (APP / "manage.py").exists():
        print("Todavía no existe app/manage.py (HB-02): nada que verificar.")
        return 0

    if opciones.archivos:
        py, html = _relativas(opciones.archivos)
        if not py and not html:
            print("Ningún archivo .py o .html de app/ que verificar.")
            return 0
    else:
        py, html = ["."], (["."] if hay_plantillas() else [])

    ejecutor = elegir_ejecutor(opciones.modo)
    if ejecutor is None:
        print(
            "No encuentro ruff ni djLint: levanta los contenedores (docker compose up -d) "
            "o instálalos con pip install -r app/requirements-dev.txt.",
            file=sys.stderr,
        )
        return SIN_HERRAMIENTAS
    prefijo, cwd, donde = ejecutor
    print(f"Verificando con las {donde}.")

    if opciones.corregir:
        if py:
            correr(prefijo, cwd, ["ruff", "format", "--force-exclude", *py])
            correr(prefijo, cwd, ["ruff", "check", "--fix", "--force-exclude", *py])
        if html:
            # --reformat termina con 1 cuando cambia algún archivo: no es un error
            correr(prefijo, cwd, ["djlint", *html, "--reformat", "--quiet"])

    pasos: list[tuple[str, list[str]]] = []
    if py:
        pasos += [
            ("ruff check", ["ruff", "check", "--force-exclude", *py]),
            ("ruff format --check", ["ruff", "format", "--check", "--force-exclude", *py]),
        ]
    if html:
        pasos += [
            ("djlint --check", ["djlint", *html, "--check"]),
            ("djlint --lint", ["djlint", *html, "--lint"]),
        ]
    else:
        print("- djLint: no hay plantillas .html todavía, se omite.")

    fallidos = []
    for nombre, comando in pasos:
        codigo, salida = correr(prefijo, cwd, comando)
        print(f"- {nombre}: {'bien' if codigo == 0 else 'FALLA'}")
        if codigo != 0:
            fallidos.append(nombre)
            print(salida)

    if fallidos:
        print(
            f"\n{len(fallidos)} paso(s) con errores: {', '.join(fallidos)}. "
            "El formato se corrige con: python scripts/verificar.py --corregir"
        )
        return 1
    print("\nSin errores de lint ni de formato.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
