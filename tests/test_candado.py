"""El candado de make reset y make mock (HB-10, paso 4), con el make del equipo o del CI.

Prueba el target candado, que evalúa el candado y no hace nada más: nunca make reset ni make mock.
Cada caso usa un .env propio en una carpeta temporal (make -C), con el Makefile del repositorio.
Sin make o sin Makefile, se omite. /etc/cron.d/hogar no se puede simular sin root: no se prueba.

Casos del plan de HB-10 (cambio hb-10-parte-a-respaldos, decisión 2: el entorno manda sobre .env,
y el candado mira las 2 fuentes), sumados a los 6 de la guía:
- demo-crlf: el .env de la demo en CRLF deja pasar (el \\r no cambia el nombre del Hogar).
- sesion-no-tapa-env: el Hogar de la demo en la sesión no tapa otro nombre en .env.
- test_reset_y_mock_empiezan_por_el_candado: make -n muestra el candado antes de docker compose
  down -v (reset) y de la copia del mock (mock), sin ejecutar nada.

Rojo esperado: el target candado no existe (make sale con "No rule to make target"), así que los
casos que pasan fallan por el código de salida y los que se niegan, por el mensaje; en make -n
reset y make -n mock, el candado no aparece en la receta.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MAKE = shutil.which("make")
DEMO = "Hogar Gerontológico Demo"
SENALES = ("HOGAR_NOMBRE", "RESPALDO_DESTINATARIO", "DJANGO_SETTINGS_MODULE")
# Lo que dejaría un make que llama a pytest (make -n se heredaría por MAKEFLAGS)
DE_OTRO_MAKE = ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")
MENSAJE = "esto parece el servidor del hogar"
LF, CRLF = "\n", "\r\n"

pytestmark = pytest.mark.skipif(
    not (MAKE and (RAIZ / "Makefile").exists()), reason="sin make o sin el Makefile de TK-01"
)


def escribir_env(carpeta, valores, fin=LF):
    # newline="" deja el fin de línea tal cual (sin él, Python cambiaría los \n en Windows)
    (carpeta / ".env").write_text("".join(f"{k}={v}{fin}" for k, v in valores.items()), encoding="utf-8", newline="")


def entorno_limpio():
    return {k: v for k, v in os.environ.items() if k not in SENALES + DE_OTRO_MAKE}


@pytest.mark.parametrize(
    ("archivo_env", "sesion", "pasa", "fin"),
    [
        pytest.param({"DJANGO_SETTINGS_MODULE": "config.settings.local"}, {}, True, LF, id="desarrollo"),
        pytest.param({"HOGAR_NOMBRE": DEMO, "DJANGO_SETTINGS_MODULE": "config.settings.prod"}, {}, True, LF, id="demo"),
        pytest.param({"DJANGO_SETTINGS_MODULE": "config.settings.prod"}, {}, False, LF, id="prod-sin-nombre"),
        pytest.param(
            {"HOGAR_NOMBRE": "Hogar San José", "DJANGO_SETTINGS_MODULE": "config.settings.local"},
            {},
            False,
            LF,
            id="otro-nombre",
        ),
        pytest.param(
            {
                "HOGAR_NOMBRE": DEMO,
                "RESPALDO_DESTINATARIO": "pendiente",
                "DJANGO_SETTINGS_MODULE": "config.settings.prod",
            },
            {},
            False,
            LF,
            id="con-respaldos",
        ),
        pytest.param(
            {"HOGAR_NOMBRE": DEMO, "DJANGO_SETTINGS_MODULE": "config.settings.local"},
            {"RESPALDO_DESTINATARIO": "ensayo@respaldos.test"},
            False,
            LF,
            id="respaldos-en-la-sesion",
        ),
        # Plan de HB-10: el .env de la demo en CRLF; el \r no debe hacer "otro nombre"
        pytest.param(
            {"HOGAR_NOMBRE": DEMO, "DJANGO_SETTINGS_MODULE": "config.settings.prod"},
            {},
            True,
            CRLF,
            id="demo-crlf",
        ),
        # Plan de HB-10 (decisión 2): el entorno manda, pero no tapa una señal de .env
        pytest.param(
            {"HOGAR_NOMBRE": "Hogar San José", "DJANGO_SETTINGS_MODULE": "config.settings.local"},
            {"HOGAR_NOMBRE": DEMO},
            False,
            LF,
            id="sesion-no-tapa-env",
        ),
    ],
)
def test_el_candado(tmp_path, archivo_env, sesion, pasa, fin):
    # Scenarios: El candado deja pasar desarrollo y demo y se niega en el servidor; El entorno no
    # tapa una señal de .env
    escribir_env(tmp_path, archivo_env, fin)
    r = subprocess.run(
        [MAKE, "-s", "-C", str(tmp_path), "-f", str(RAIZ / "Makefile"), "candado"],
        env={**entorno_limpio(), **sesion},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    salida = r.stdout + r.stderr
    assert (r.returncode == 0) is pasa, salida
    if not pasa:
        assert MENSAJE in salida


@pytest.mark.parametrize(
    ("target", "lo_que_protege"),
    [
        ("reset", ("down -v",)),
        # La copia del mock y su carga: el candado va antes de las 2
        ("mock", ("docker compose cp", "cargar_mock.sql")),
    ],
)
def test_reset_y_mock_empiezan_por_el_candado(tmp_path, target, lo_que_protege):
    # Scenario: reset y mock empiezan por el candado. make -n muestra la receta sin ejecutarla
    # (también las líneas con @), así que aquí no se borra ni se carga nada.
    escribir_env(tmp_path, {"DJANGO_SETTINGS_MODULE": "config.settings.local"})
    r = subprocess.run(
        [MAKE, "-n", "-C", str(tmp_path), "-f", str(RAIZ / "Makefile"), target],
        env=entorno_limpio(),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    # make -n escribe las recetas en stdout, en orden
    receta = r.stdout
    assert r.returncode == 0, receta + r.stderr
    # Control: la receta sí muestra lo que el candado protege (la última, cargar_mock.sql o down -v,
    # siempre debe estar)
    assert lo_que_protege[-1] in receta, receta
    assert MENSAJE in receta, receta
    inicio_candado = receta.index(MENSAJE)
    for comando in lo_que_protege:
        if comando in receta:
            assert inicio_candado < receta.index(comando), receta
