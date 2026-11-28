"""La configuración deja pasar los eventos del servicio de Movimientos (revisión de TK-02, m2).

Scenario "La configuración deja pasar los eventos": con la configuración de desarrollo y la de
producción, un INFO del logger apps.inventario.services llega a la salida estándar del proceso,
que es la salida del contenedor (design, decisión 4: LOGGING en base.py, heredado por local.py y
prod.py).

Va en config/tests/ porque prueba la configuración del proyecto, no una app: lleva el marcador
infra y se corre sola con -m infra. No usa la base de datos.

Como en test_configuracion.py, cada caso carga la configuración en un subproceso, con una copia
del entorno del test en la que solo cambian DJANGO_SETTINGS_MODULE y HOGAR_NOMBRE (obligatoria
en producción). Configurar el registro dentro de pytest dejaría los loggers cambiados para los
demás tests, y pytest captura la salida con sus propios manejadores.

Rojo esperado: sin LOGGING, el logger hereda el nivel WARNING de la raíz y el INFO no se
escribe; el último recurso de Python, además, escribe en la salida de errores, no en la estándar.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.infra

# app/, la carpeta de manage.py: desde ahí se importa el paquete config
CARPETA_APP = Path(__file__).resolve().parents[2]
MARCA = "prueba_registro_tk02"
EMITIR_UN_INFO = (
    "import django; django.setup(); import logging; "
    f'logging.getLogger("apps.inventario.services").info("{MARCA}")'
)


def emitir_con_la_configuracion(modulo):
    """Carga `modulo` en un subproceso y emite un INFO en el logger del servicio."""
    # Control: el subproceso corre desde la carpeta de manage.py, o no encontraría config
    assert (CARPETA_APP / "manage.py").exists()
    entorno = os.environ.copy()
    entorno["DJANGO_SETTINGS_MODULE"] = modulo
    entorno["PYTHONIOENCODING"] = "utf-8"
    entorno["HOGAR_NOMBRE"] = "Hogar de prueba"
    return subprocess.run(
        [sys.executable, "-c", EMITIR_UN_INFO],
        env=entorno,
        cwd=CARPETA_APP,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


@pytest.mark.parametrize("modulo", ["config.settings.local", "config.settings.prod"])
def test_la_configuracion_deja_pasar_los_eventos(modulo):
    # Scenario: La configuración deja pasar los eventos (revisión de TK-02, m2)
    resultado = emitir_con_la_configuracion(modulo)
    # Control: la configuración cargó y django.setup() terminó, así que si falta la marca no es
    # por un error al arrancar
    assert resultado.returncode == 0, resultado.stderr
    assert MARCA in resultado.stdout, (resultado.stdout, resultado.stderr)
