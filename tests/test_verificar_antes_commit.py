"""verificar_antes_commit.py: qué archivos de un commit hacen correr el verificador.

Revisión de `2b43a6e` (PR #3), menor 2: un commit que solo toca scripts de shell también corre
`verificar.py --herramientas`, que incluye ShellCheck. Los globs son los de SCRIPTS_SHELL de
verificar.py. Rojo esperado: los casos de `.sh` no coinciden con RE_HERRAMIENTAS.
"""

import pytest
import verificar
import verificar_antes_commit as hook


@pytest.mark.parametrize(
    ("ruta", "herramienta"),
    [
        ("scripts/verificar.py", True),
        (".claude/hooks/bloquear_secretos.py", True),
        ("tests/test_verificar.py", True),
        ("ruff.toml", True),
        ("scripts/backup_db.sh", True),
        ("scripts/leer_env.sh", True),
        ("db/init/01_roles.sh", True),
        # Fuera de los globs de SCRIPTS_SHELL: ShellCheck no los revisa
        ("scripts/sub/x.sh", False),
        ("db/otro.sh", False),
        ("app/entrypoint.sh", False),
        ("docs/ejemplo.sh", False),
        ("scripts/hogar.cron", False),
        ("app/apps/inventario/services.py", False),
    ],
)
def test_reconoce_las_herramientas_del_repositorio(ruta, herramienta):
    assert bool(hook.RE_HERRAMIENTAS.match(ruta)) is herramienta


def test_los_sh_que_reconoce_son_los_de_shellcheck():
    # Los 2 lados se mantienen juntos: si SCRIPTS_SHELL cambia, este test lo avisa
    assert verificar.SCRIPTS_SHELL == ("scripts/*.sh", "db/init/*.sh")
    for ruta in verificar.scripts_de_shell(verificar.RAIZ):
        assert hook.RE_HERRAMIENTAS.match(ruta), ruta
