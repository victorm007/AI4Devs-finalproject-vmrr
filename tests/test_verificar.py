"""scripts/verificar.py: qué archivos revisa y cuáles excluye.

HB-10, parte A (paso 4; ADR-0024): ShellCheck dentro de --herramientas, con SCRIPTS_SHELL,
scripts_de_shell(), comando_shellcheck() y revisar_shellcheck(). Rojo esperado de los tests de
ShellCheck: AttributeError, porque todavía no existen en verificar.py.
"""

import pytest
import verificar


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
