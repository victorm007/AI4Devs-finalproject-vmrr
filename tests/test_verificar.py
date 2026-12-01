"""scripts/verificar.py: qué archivos revisa y cuáles excluye.

HB-10, parte A (paso 4; ADR-0024): ShellCheck dentro de --herramientas, con SCRIPTS_SHELL,
scripts_de_shell(), comando_shellcheck() y revisar_shellcheck(). Rojo esperado de los tests de
ShellCheck: AttributeError, porque todavía no existen en verificar.py.
"""

import pytest
import verificar
import verificar_antes_commit as hook


@pytest.fixture(autouse=True)
def _sin_exigir_shellcheck(monkeypatch):
    # Revisión acotada de ec236f0, B1: los tests no dependen de que el entorno (el CI) exija
    # ShellCheck; el que lo necesita lo define
    monkeypatch.delenv(verificar.EXIGIR_SHELLCHECK, raising=False)


@pytest.mark.parametrize(
    ("ruta", "excluido"),
    [
        ("templates/base.html", False),
        ("apps/inventario/templates/inventario/existencias.html", False),
        ("staticfiles/admin/x.html", True),
        ("static/vendor/htmx.min.js", True),
        ("apps/x/static/vendor/y.html", True),
        ("htmlcov/index.html", True),
    ],
)
def test_excluye_lo_generado_y_lo_de_terceros(ruta, excluido):
    assert verificar._excluido(ruta) is excluido


def test_solo_revisa_py_y_html_dentro_de_app():
    py, html = verificar._relativas(
        [
            str(verificar.APP / "apps" / "x" / "services.py"),
            str(verificar.APP / "templates" / "base.html"),
            str(verificar.RAIZ / "scripts" / "verificar.py"),
            str(verificar.APP / "static" / "vendor" / "a.html"),
            str(verificar.APP / "docs.md"),
        ]
    )
    assert py == ["apps/x/services.py"]
    assert html == ["templates/base.html"]


# --- ShellCheck (HB-10, paso 4) -------------------------------------------------------------------

SCRIPTS_DEL_REPOSITORIO = (
    "scripts/migrate.sh",
    "scripts/leer_env.sh",
    "scripts/backup_db.sh",
    "scripts/restore_db.sh",
    "db/init/01_roles.sh",
)


def test_revisa_los_scripts_de_shell_del_repositorio():
    # Scenario: Los scripts del repositorio sin avisos (qué revisa)
    assert verificar.SCRIPTS_SHELL == ("scripts/*.sh", "db/init/*.sh")
    rutas = verificar.scripts_de_shell(verificar.RAIZ)
    for ruta in SCRIPTS_DEL_REPOSITORIO:
        assert ruta in rutas, rutas
    assert rutas == sorted(rutas)
    assert not [ruta for ruta in rutas if "\\" in ruta], rutas  # en forma posix


def test_scripts_de_shell_solo_toma_los_de_sus_globs(tmp_path):
    # Las rutas son relativas a la raíz que recibe, y solo las de los 2 globs (sin subcarpetas)
    for ruta in ("scripts/b.sh", "scripts/a.sh", "db/init/01_x.sh", "scripts/sub/c.sh", "otros/d.sh", "scripts/e.py"):
        archivo = tmp_path / ruta
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text("#!/bin/sh\n", encoding="utf-8", newline="\n")
    assert verificar.scripts_de_shell(tmp_path) == ["db/init/01_x.sh", "scripts/a.sh", "scripts/b.sh"]


def _shellcheck_o_saltar():
    if verificar.comando_shellcheck() is None:
        pytest.skip("sin shellcheck en el equipo ni Docker para su imagen")


def test_shellcheck_detecta_un_aviso(tmp_path):
    # Scenario: ShellCheck detecta un aviso (HB-10, paso 4; ADR-0024)
    _shellcheck_o_saltar()
    (tmp_path / "malo.sh").write_text("#!/bin/sh\necho $1\n", encoding="utf-8", newline="\n")
    codigo, salida = verificar.revisar_shellcheck(tmp_path, ["malo.sh"])
    assert codigo != 0, salida
    assert "SC2086" in salida, salida


def test_shellcheck_sin_avisos_en_un_script_limpio(tmp_path):
    # Control del anterior: el mismo script con la variable entre comillas no da avisos
    _shellcheck_o_saltar()
    (tmp_path / "limpio.sh").write_text('#!/bin/sh\necho "$1"\n', encoding="utf-8", newline="\n")
    codigo, salida = verificar.revisar_shellcheck(tmp_path, ["limpio.sh"])
    assert codigo == 0, salida


def test_sin_shellcheck_solo_avisa(tmp_path, monkeypatch):
    # Requisito ShellCheck en las herramientas: sin shellcheck ni Docker, avisa sin fallar. El
    # script tiene un aviso: si se corriera ShellCheck de todos modos, el código no sería 0
    monkeypatch.setattr(verificar, "comando_shellcheck", lambda: None)
    (tmp_path / "malo.sh").write_text("#!/bin/sh\necho $1\n", encoding="utf-8", newline="\n")
    codigo, salida = verificar.revisar_shellcheck(tmp_path, ["malo.sh"])
    assert codigo == 0, salida
    assert "ShellCheck" in salida, salida


# --- ShellCheck exigido y tiempo agotado (revisión de 2b43a6e, PR #3, menor 3) ---------------------
# Rojo esperado: AttributeError (TIEMPO_AGOTADO todavía no existe), TimeoutExpired sin atrapar y
# código 0 con VERIFICAR_EXIGIR_SHELLCHECK=1.

DOCKER = ["docker", "run", "--rm", verificar.IMAGEN_SHELLCHECK]


def _malo(tmp_path):
    (tmp_path / "malo.sh").write_text("#!/bin/sh\necho $1\n", encoding="utf-8", newline="\n")


def test_correr_atrapa_el_tiempo_agotado(monkeypatch):
    def agotado(*args, **kwargs):
        raise verificar.subprocess.TimeoutExpired(cmd=args[0], timeout=kwargs.get("timeout"))

    monkeypatch.setattr(verificar.subprocess, "run", agotado)
    codigo, salida = verificar.correr([], verificar.RAIZ, ["ruff", "check", "."])
    assert codigo == verificar.TIEMPO_AGOTADO != 0
    assert "ruff" in salida and "no terminó" in salida, salida


@pytest.mark.parametrize("codigo_docker", [verificar.DOCKER_RUN_FALLA, "tiempo"])
def test_docker_que_falla_o_se_agota_solo_avisa(tmp_path, monkeypatch, codigo_docker):
    # Un docker pull sin red (125) o lento (tiempo agotado) cuenta como no tener ShellCheck
    codigo_docker = verificar.TIEMPO_AGOTADO if codigo_docker == "tiempo" else codigo_docker
    monkeypatch.delenv("VERIFICAR_EXIGIR_SHELLCHECK", raising=False)
    monkeypatch.setattr(verificar, "comando_shellcheck", lambda: list(DOCKER))
    monkeypatch.setattr(verificar, "correr", lambda *a, **k: (codigo_docker, "docker: sin respuesta"))
    _malo(tmp_path)
    codigo, salida = verificar.revisar_shellcheck(tmp_path, ["malo.sh"])
    assert codigo == 0, salida
    assert salida.startswith(verificar.AVISO_SIN_SHELLCHECK), salida


@pytest.mark.parametrize("comando", [None, DOCKER])
def test_sin_shellcheck_falla_si_se_exige(tmp_path, monkeypatch, comando):
    # Con VERIFICAR_EXIGIR_SHELLCHECK=1 (el job herramientas del CI), no tener ShellCheck, o que
    # su imagen no corra, es un error y no un aviso
    monkeypatch.setenv("VERIFICAR_EXIGIR_SHELLCHECK", "1")
    monkeypatch.setattr(verificar, "comando_shellcheck", lambda: None if comando is None else list(comando))
    monkeypatch.setattr(verificar, "correr", lambda *a, **k: (verificar.DOCKER_RUN_FALLA, "docker: sin red"))
    _malo(tmp_path)
    codigo, salida = verificar.revisar_shellcheck(tmp_path, ["malo.sh"])
    assert codigo != 0, salida
    assert "VERIFICAR_EXIGIR_SHELLCHECK" in salida, salida


@pytest.mark.parametrize(("exigir", "esperado"), [(None, 0), ("1", 1)])
def test_herramientas_sin_shellcheck_segun_se_exija(monkeypatch, capsys, exigir, esperado):
    # Lo que ve el job herramientas: ruff en verde y sin ShellCheck sale con 0 solo si no se exige
    if exigir is None:
        monkeypatch.delenv("VERIFICAR_EXIGIR_SHELLCHECK", raising=False)
    else:
        monkeypatch.setenv("VERIFICAR_EXIGIR_SHELLCHECK", exigir)
    monkeypatch.setattr(verificar.shutil, "which", lambda nombre: f"/usr/bin/{nombre}" if nombre == "ruff" else None)
    monkeypatch.setattr(verificar, "comando_shellcheck", lambda: None)
    monkeypatch.setattr(verificar, "correr", lambda prefijo, cwd, args: (0, ""))
    assert verificar.verificar_herramientas(corregir=False) == esperado
    salida = capsys.readouterr()
    assert "ShellCheck" in salida.out + salida.err


def _job(ci: str, nombre: str) -> str:
    inicio = ci.index(f"\n  {nombre}:\n")
    fin = ci.find("\n  # ---", inicio + 1)
    return ci[inicio : fin if fin != -1 else None]


def test_el_job_herramientas_exige_shellcheck_de_version_fija():
    # El CI instala la misma versión que la imagen de IMAGEN_SHELLCHECK, comprueba su sha256 y la
    # exige solo en el paso de verificar.py: si llegara a pytest, test_sin_shellcheck_solo_avisa
    # fallaría (revisión acotada de ec236f0, B1 y m3)
    version = verificar.IMAGEN_SHELLCHECK.rsplit(":v", 1)[1]
    job = _job((verificar.RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"), "herramientas")
    instalar = job.index(f"shellcheck-v{version}.linux.x86_64.tar.xz")
    assert "sha256sum -c" in job[instalar:], job
    ruta = job.index(f'echo "$RUNNER_TEMP/shellcheck-v{version}" >> "$GITHUB_PATH"')  # antes de /usr/bin
    comprobar = job.index(f"shellcheck --version | grep -Fx 'version: {version}'")
    verificar_paso = job.index("run: python scripts/verificar.py --herramientas")
    exigir = job.index('VERIFICAR_EXIGIR_SHELLCHECK: "1"')
    pruebas = job.index("python -m pytest tests")
    assert instalar < ruta < comprobar < verificar_paso < exigir < pruebas, job
    assert job.count("VERIFICAR_EXIGIR_SHELLCHECK") == 1, job
    # Revisión acotada de c5a1068, nit: --retry solo reintenta errores transitorios de HTTP
    assert "curl -fsSL --retry 3 --retry-all-errors" in job, job


# --- Revisión acotada de ec236f0, m1 y m2, y de c5a1068, menores 1 y 2 ---------------------------

# Lo que tardan ruff check y ruff format sobre scripts/, .claude/hooks/ y tests/ (segundos, de sobra)
MARGEN_RUFF = 15


def _correr_que_se_agota(tiempos):
    def correr(prefijo, cwd, args, timeout=verificar.SEGUNDOS_MAXIMOS):
        tiempos.append(timeout)
        return verificar.TIEMPO_AGOTADO, f"{args[0]} no terminó"

    return correr


def test_la_imagen_de_shellcheck_cabe_en_el_tiempo_del_hook(tmp_path, monkeypatch):
    # Un docker pull lento se corta antes que el hook (que lo convertiría en "Bloqueado") y solo avisa
    tiempos = []
    monkeypatch.setattr(verificar, "comando_shellcheck", lambda: list(DOCKER))
    monkeypatch.setattr(verificar, "correr", _correr_que_se_agota(tiempos))
    _malo(tmp_path)
    codigo, salida = verificar.revisar_shellcheck(tmp_path, ["malo.sh"])
    assert (codigo, tiempos) == (0, [verificar.SEGUNDOS_SHELLCHECK]), salida


def test_shellcheck_local_que_se_agota_falla(tmp_path, monkeypatch):
    # El binario del equipo no tiene que bajar nada: si no termina, es un error y no un aviso
    tiempos = []
    monkeypatch.setattr(verificar, "comando_shellcheck", lambda: ["/usr/bin/shellcheck"])
    monkeypatch.setattr(verificar, "correr", _correr_que_se_agota(tiempos))
    _malo(tmp_path)
    codigo, salida = verificar.revisar_shellcheck(tmp_path, ["malo.sh"])
    assert (codigo, tiempos) == (verificar.TIEMPO_AGOTADO, [verificar.SEGUNDOS_SHELLCHECK]), salida
    assert not salida.startswith(verificar.AVISO_SIN_SHELLCHECK), salida


def test_docker_info_usa_su_tiempo(monkeypatch):
    tiempos = []

    def run(*args, **kwargs):
        tiempos.append(kwargs.get("timeout"))
        raise verificar.subprocess.TimeoutExpired(cmd=args[0], timeout=kwargs.get("timeout"))

    monkeypatch.setattr(verificar.shutil, "which", lambda nombre: f"/usr/bin/{nombre}")
    monkeypatch.setattr(verificar.subprocess, "run", run)
    assert verificar._docker_disponible() is False
    assert tiempos == [verificar.SEGUNDOS_DOCKER_INFO]


def test_el_peor_caso_cabe_en_el_tiempo_del_hook():
    # docker info, después ShellCheck (binario o imagen) y ruff: si se pasa, el hook niega el commit
    # por TimeoutExpired en lugar de avisar
    peor = verificar.SEGUNDOS_DOCKER_INFO + verificar.SEGUNDOS_SHELLCHECK + MARGEN_RUFF
    assert peor <= hook.SEGUNDOS_HERRAMIENTAS, (peor, hook.SEGUNDOS_HERRAMIENTAS)


def test_corregir_sin_ruff_no_formatea(monkeypatch, capsys):
    llamadas = []
    monkeypatch.setattr(verificar.shutil, "which", lambda nombre: None)
    monkeypatch.setattr(verificar, "correr", lambda prefijo, cwd, args, **k: llamadas.append(args) or (0, ""))
    monkeypatch.setattr(verificar, "revisar_shellcheck", lambda raiz, rutas: (0, ""))
    assert verificar.verificar_herramientas(corregir=True) == verificar.SIN_HERRAMIENTAS
    assert llamadas == []
    capsys.readouterr()


@pytest.mark.parametrize(("shellcheck", "esperado"), [((1, "SC2086"), 1), ((0, ""), verificar.SIN_HERRAMIENTAS)])
def test_sin_ruff_shellcheck_corre_igual(monkeypatch, capsys, shellcheck, esperado):
    # Un commit de solo .sh en un equipo sin ruff: ShellCheck no depende de ruff
    monkeypatch.setattr(verificar.shutil, "which", lambda nombre: None)
    monkeypatch.setattr(verificar, "revisar_shellcheck", lambda raiz, rutas: shellcheck)
    assert verificar.verificar_herramientas(corregir=False) == esperado
    salida = capsys.readouterr()
    assert "ruff" in salida.err, salida
