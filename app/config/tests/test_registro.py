"""La configuración deja pasar los eventos del servicio de Movimientos (TK-02).

Con la configuración de desarrollo y la de producción, un INFO del logger
apps.inventario.services llega a la salida estándar del proceso, que es la salida del
contenedor (LOGGING en base.py, heredado por local.py y prod.py).

Va en config/tests/ porque prueba la configuración del proyecto, no una app: lleva el marcador
infra y se corre sola con -m infra. No usa la base de datos.

Como en test_configuracion.py, cada caso carga la configuración en un subproceso, con una copia
del entorno del test en la que solo cambian DJANGO_SETTINGS_MODULE y HOGAR_NOMBRE (obligatoria
en producción). Configurar el registro dentro de pytest dejaría los loggers cambiados para los
demás tests, y pytest captura la salida con sus propios manejadores.

Rondas:
- Revisión adversarial de TK-02, m2 (openspec/changes/archive/2026-11-28-tk-02-ajustes-
  revision/): test_la_configuracion_deja_pasar_los_eventos. Rojo comprobado: sin LOGGING, el
  logger heredaba el nivel WARNING de la raíz y el INFO no se escribía.
- Revisión de fc747a9, menor 3 y riesgo de propagate (openspec/changes/tk-02-ajustes-revision-2/
  specs/inventario/spec.md; design, decisión 4): test_la_salida_muestra_los_identificadores_del_
  evento y test_los_loggers_de_apps_propagan_a_la_raiz. Fallan antes de la implementación: el
  formateador no muestra los atributos del registro, y el manejador cuelga del logger "apps",
  que no propaga, en lugar de la raíz.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.infra

# app/, la carpeta de manage.py: desde ahí se importa el paquete config
CARPETA_APP = Path(__file__).resolve().parents[2]
MODULOS = ["config.settings.local", "config.settings.prod"]
MARCA = "prueba_registro_tk02"
EMITIR_UN_INFO = (
    "import django; django.setup(); import logging; "
    f'logging.getLogger("apps.inventario.services").info("{MARCA}")'
)
EMITIR_EL_EVENTO = (
    "import django; django.setup(); import logging; "
    'logging.getLogger("apps.inventario.services").info("movimiento_registrado", '
    'extra={"movimiento_id": 7, "tipo": "ENTRADA", "usuario_id": 2})'
)
# Imprime si "apps" propaga y si la raíz tiene un StreamHandler que escribe en la salida
# estándar; después, un INFO y un WARNING de un logger que no es de apps
REVISAR_LA_PROPAGACION = "\n".join(
    [
        "import logging, sys",
        "import django",
        "django.setup()",
        'print("propaga=" + str(logging.getLogger("apps").propagate))',
        "consola = any(",
        "    isinstance(m, logging.StreamHandler) and getattr(m, 'stream', None) is sys.stdout",
        "    for m in logging.getLogger().handlers",
        ")",
        'print("raiz_con_consola=" + str(consola))',
        "sys.stdout.flush()",
        'logging.getLogger("otra.biblioteca").info("no_debe_salir")',
        'logging.getLogger("otra.biblioteca").warning("si_debe_salir")',
    ]
)


def emitir_con_la_configuracion(modulo, codigo=EMITIR_UN_INFO):
    """Carga `modulo` en un subproceso y ejecuta `codigo` (por omisión, un INFO del servicio)."""
    # Control: el subproceso corre desde la carpeta de manage.py, o no encontraría config
    assert (CARPETA_APP / "manage.py").exists()
    entorno = os.environ.copy()
    entorno["DJANGO_SETTINGS_MODULE"] = modulo
    entorno["PYTHONIOENCODING"] = "utf-8"
    entorno["HOGAR_NOMBRE"] = "Hogar de prueba"
    return subprocess.run(
        [sys.executable, "-c", codigo],
        env=entorno,
        cwd=CARPETA_APP,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


@pytest.mark.parametrize("modulo", MODULOS)
def test_la_configuracion_deja_pasar_los_eventos(modulo):
    # Scenario: La configuración deja pasar los eventos (revisión de TK-02, m2)
    resultado = emitir_con_la_configuracion(modulo)
    # Control: la configuración cargó y django.setup() terminó, así que si falta la marca no es
    # por un error al arrancar
    assert resultado.returncode == 0, resultado.stderr
    assert MARCA in resultado.stdout, (resultado.stdout, resultado.stderr)


@pytest.mark.parametrize("modulo", MODULOS)
def test_la_salida_muestra_los_identificadores_del_evento(modulo):
    # Scenario: La salida muestra los identificadores del evento (revisión de fc747a9, menor 3)
    resultado = emitir_con_la_configuracion(modulo, EMITIR_EL_EVENTO)
    assert resultado.returncode == 0, resultado.stderr
    lineas = [linea for linea in resultado.stdout.splitlines() if "movimiento_registrado" in linea]
    # Control: el evento sí llegó a la salida estándar, así que si faltan los identificadores
    # es por el formato
    assert lineas, (resultado.stdout, resultado.stderr)
    # Los 3 identificadores, en la misma línea del mensaje
    identificadores = ["movimiento_id=7", "tipo=ENTRADA", "usuario_id=2"]
    assert any(all(dato in linea for dato in identificadores) for linea in lineas), lineas


@pytest.mark.parametrize("modulo", MODULOS)
def test_los_loggers_de_apps_propagan_a_la_raiz(modulo):
    # Scenario: Los loggers de apps propagan a la raíz (revisión de fc747a9, riesgo de
    # propagate)
    resultado = emitir_con_la_configuracion(modulo, REVISAR_LA_PROPAGACION)
    assert resultado.returncode == 0, resultado.stderr
    lineas = resultado.stdout.splitlines()
    assert "propaga=True" in lineas, (resultado.stdout, resultado.stderr)
    assert "raiz_con_consola=True" in lineas, (resultado.stdout, resultado.stderr)
    # La raíz queda en WARNING: el INFO de otra biblioteca no sale...
    assert "no_debe_salir" not in resultado.stdout, resultado.stdout
    # ...y el WARNING sí, por el manejador de la raíz, así que la ausencia de arriba se debe al
    # nivel y no a que la salida no funcione
    assert "si_debe_salir" in resultado.stdout, (resultado.stdout, resultado.stderr)
