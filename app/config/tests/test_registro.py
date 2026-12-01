"""La configuración del registro: los eventos de apps y los registros de Django (TK-02; HB-10).

Con la configuración de desarrollo y la de producción, un INFO del logger
apps.inventario.services llega a la salida estándar del proceso, que es la salida del
contenedor (LOGGING en base.py, heredado por local.py y prod.py).

Va en config/tests/ porque prueba la configuración del proyecto, no una app: lleva el marcador
infra y se corre sola con -m infra. No usa la base de datos.

Como en test_configuracion.py, cada caso carga la configuración en un subproceso, con una copia
del entorno del test en la que solo cambian DJANGO_SETTINGS_MODULE y HOGAR_NOMBRE (obligatoria
en producción), más las variables que pida el caso (DEBUG). Configurar el registro dentro de
pytest dejaría los loggers cambiados para los demás tests, y pytest captura la salida con sus
propios manejadores.

Rondas:
- Revisión adversarial de TK-02, m2 (openspec/changes/archive/2026-11-28-tk-02-ajustes-
  revision/): test_la_configuracion_deja_pasar_los_eventos. Rojo comprobado: sin LOGGING, el
  logger heredaba el nivel WARNING de la raíz y el INFO no se escribía.
- Revisión de fc747a9, menor 3 y riesgo de propagate (openspec/changes/tk-02-ajustes-revision-2/
  specs/inventario/spec.md; design, decisión 4): test_la_salida_muestra_los_identificadores_del_
  evento y test_los_loggers_de_apps_propagan_a_la_raiz. Fallan antes de la implementación: el
  formateador no muestra los atributos del registro, y el manejador cuelga del logger "apps",
  que no propaga, en lugar de la raíz.
- HB-10, antes de la parte B (openspec/changes/hb-10-registro-y-estaticos/; revisión acotada de
  80a0702, menor 1): el manejador de la salida estándar pasa de la raíz al logger "apps", la raíz
  queda en WARNING y sin manejadores, y django.request escribe sus errores en la salida de errores
  sin el mensaje de las excepciones. test_los_loggers_de_apps_propagan_a_la_raiz se reescribe y se
  suman 4 tests. Rojo esperado:
  - test_los_loggers_de_apps_propagan_a_la_raiz: "apps" no tiene manejador propio y la raíz tiene
    el manejador consola;
  - test_en_produccion_un_error_de_django_deja_su_tipo_y_su_pila_sin_el_mensaje: el error sale en
    la salida estándar, por la raíz, con DATO_DE_LA_FILA;
  - test_los_demas_registros_de_django_no_salen_en_produccion: MARCA_SECURITY y el 404 salen por
    la raíz en la salida estándar;
  - test_con_debug_un_error_de_django_sale_una_sola_vez: sale 2 veces (el manejador de Django y
    el de la raíz);
  - test_las_demas_bibliotecas_avisan_por_la_salida_de_errores: el WARNING sale en la salida
    estándar.
  test_la_configuracion_deja_pasar_los_eventos y test_la_salida_muestra_los_identificadores_del_
  evento no cambian: son regresión. El "AND" de caplog del Scenario de propagación lo cubren, sin
  tocarlos, los tests de caplog de inventario y conteos (regresión).
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.infra

# app/, la carpeta de manage.py: desde ahí se importa el paquete config
CARPETA_APP = Path(__file__).resolve().parents[2]
MODULOS = ["config.settings.local", "config.settings.prod"]
MARCA = "prueba_registro_tk02"
MARCA_PROPAGACION = "prueba_propagacion_hb10"
EMITIR_UN_INFO = (
    "import django; django.setup(); import logging; "
    f'logging.getLogger("apps.inventario.services").info("{MARCA}")'
)
EMITIR_EL_EVENTO = (
    "import django; django.setup(); import logging; "
    'logging.getLogger("apps.inventario.services").info("movimiento_registrado", '
    'extra={"movimiento_id": 7, "tipo": "ENTRADA", "usuario_id": 2})'
)
# Imprime cómo quedaron los loggers "apps" y la raíz; después, un INFO del servicio
REVISAR_LOS_MANEJADORES = "\n".join(
    [
        "import logging, sys",
        "import django",
        "django.setup()",
        'apps = logging.getLogger("apps")',
        "raiz = logging.getLogger()",
        'print("propaga=" + str(apps.propagate))',
        'print("nivel_apps=" + logging.getLevelName(apps.level))',
        "consola = any(",
        "    isinstance(m, logging.StreamHandler) and getattr(m, 'stream', None) is sys.stdout",
        "    for m in apps.handlers",
        ")",
        'print("apps_con_consola=" + str(consola))',
        'print("manejadores_raiz=" + str(len(raiz.handlers)))',
        'print("nivel_raiz=" + logging.getLevelName(raiz.level))',
        "sys.stdout.flush()",
        f'logging.getLogger("apps.inventario.services").info("{MARCA_PROPAGACION}")',
        "sys.stdout.flush()",
        "sys.stderr.flush()",
    ]
)
# Un error de django.request como lo registra Django ante un 500: un POST con query string y una
# excepción encadenada lanzada en una función con nombre reconocible. Los mensajes se arman con
# una concatenación para que el texto completo no esté en el código fuente: si una versión de
# Python mostrara las líneas de -c en la pila, no aparecerían por eso.
EMITIR_UN_ERROR_DE_DJANGO = "\n".join(
    [
        "import sys",
        "import django",
        "django.setup()",
        "from django.conf import settings",
        "from django.http import HttpResponse",
        "from django.test import RequestFactory",
        "from django.utils.log import log_response",
        'print("debug=" + str(settings.DEBUG))',
        "def registrar_entrada_de_prueba():",
        "    try:",
        '        raise ValueError("DATO_DE_" + "LA_CAUSA")',
        "    except ValueError as causa:",
        '        raise RuntimeError("DATO_DE_" + "LA_FILA") from causa',
        'request = RequestFactory().post("/inventario/entradas/?q=TEXTO_" + "BUSCADO")',
        "try:",
        "    registrar_entrada_de_prueba()",
        "except RuntimeError as exc:",
        "    log_response(",
        '        "Internal Server Error: %s",',
        "        request.path,",
        "        response=HttpResponse(status=500),",
        "        request=request,",
        "        exception=exc,",
        "    )",
        "sys.stdout.flush()",
        "sys.stderr.flush()",
    ]
)
# Un 404 de django.request (WARNING) y un ERROR de django.security; al final, un INFO de apps
# como control de que la salida funciona
EMITIR_OTROS_REGISTROS_DE_DJANGO = "\n".join(
    [
        "import logging, sys",
        "import django",
        "django.setup()",
        "from django.conf import settings",
        "from django.http import HttpResponse",
        "from django.test import RequestFactory",
        "from django.utils.log import log_response",
        'print("debug=" + str(settings.DEBUG))',
        "log_response(",
        '    "Not Found: %s",',
        '    "/no-existe/",',
        "    response=HttpResponse(status=404),",
        '    request=RequestFactory().get("/no-existe/?q=TEXTO_" + "404"),',
        ")",
        'logging.getLogger("django.security.DisallowedHost").error("MARCA_" + "SECURITY")',
        'logging.getLogger("apps.inventario.services").info("CONTROL_" + "APPS")',
        "sys.stdout.flush()",
        "sys.stderr.flush()",
    ]
)
# Un INFO y un WARNING de un logger que no es de apps ni de Django
EMITIR_DESDE_OTRA_BIBLIOTECA = "\n".join(
    [
        "import logging, sys",
        "import django",
        "django.setup()",
        'logging.getLogger("otra.biblioteca").info("no_debe_" + "salir")',
        'logging.getLogger("otra.biblioteca").warning("si_debe_" + "salir")',
        "sys.stdout.flush()",
        "sys.stderr.flush()",
    ]
)


def emitir_con_la_configuracion(modulo, codigo=EMITIR_UN_INFO, entorno_extra=None):
    """Carga `modulo` en un subproceso y ejecuta `codigo` (por omisión, un INFO del servicio).

    `entorno_extra` agrega o cambia variables del entorno del subproceso (por ejemplo, DEBUG).
    """
    # Control: el subproceso corre desde la carpeta de manage.py, o no encontraría config
    assert (CARPETA_APP / "manage.py").exists()
    entorno = os.environ.copy()
    entorno["DJANGO_SETTINGS_MODULE"] = modulo
    entorno["PYTHONIOENCODING"] = "utf-8"
    entorno["HOGAR_NOMBRE"] = "Hogar de prueba"
    entorno.update(entorno_extra or {})
    return subprocess.run(
        [sys.executable, "-c", codigo],
        env=entorno,
        cwd=CARPETA_APP,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


def ambas_salidas(resultado):
    return resultado.stdout + resultado.stderr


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
    # propagate; revisión acotada de 80a0702, menor 1)
    resultado = emitir_con_la_configuracion(modulo, REVISAR_LOS_MANEJADORES)
    # Control: la configuración cargó y el código terminó, así que una línea que falte no se debe
    # a un error al arrancar
    assert resultado.returncode == 0, resultado.stderr
    lineas = resultado.stdout.splitlines()
    salidas = (resultado.stdout, resultado.stderr)
    # "apps" sigue propagando, en INFO, y tiene él mismo el manejador de la salida estándar
    assert "propaga=True" in lineas, salidas
    assert "nivel_apps=INFO" in lineas, salidas
    assert "apps_con_consola=True" in lineas, salidas
    # La raíz queda en WARNING y sin manejadores
    assert "manejadores_raiz=0" in lineas, salidas
    assert "nivel_raiz=WARNING" in lineas, salidas
    # El INFO del servicio sale una sola vez, en la salida estándar (la cuenta exige que salga)
    assert resultado.stdout.count(MARCA_PROPAGACION) == 1, salidas
    assert MARCA_PROPAGACION not in resultado.stderr, salidas


def test_en_produccion_un_error_de_django_deja_su_tipo_y_su_pila_sin_el_mensaje():
    # Scenario: En producción, un error de Django deja su tipo y su pila sin el mensaje
    # (revisión acotada de 80a0702, menor 1)
    resultado = emitir_con_la_configuracion(
        "config.settings.prod", EMITIR_UN_ERROR_DE_DJANGO, entorno_extra={"DEBUG": "False"}
    )
    salidas = (resultado.stdout, resultado.stderr)
    # Control: la configuración cargó y el código terminó, y es la de producción (sin DEBUG)
    assert resultado.returncode == 0, resultado.stderr
    assert "debug=False" in resultado.stdout.splitlines(), salidas
    # Una sola vez, en la salida de errores (la cuenta de 1 exige que el error sí salga)
    assert resultado.stderr.count("Internal Server Error") == 1, salidas
    assert resultado.stdout.count("Internal Server Error") == 0, salidas
    errores = resultado.stderr
    # La línea del registro: nivel, logger y mensaje de Django, que lleva la ruta sin la query
    assert "ERROR django.request Internal Server Error: /inventario/entradas/" in errores, salidas
    lineas = errores.splitlines()
    # El tipo de cada excepción de la cadena, seguido de "(mensaje omitido)"
    for tipo in ("RuntimeError", "ValueError"):
        patron = re.compile(r"\b" + tipo + r"\b.*\(mensaje omitido\)")
        assert any(patron.search(linea) for linea in lineas), (tipo, salidas)
    # La pila: el cuadro de la función donde se lanzó, como archivo:línea in función
    assert re.search(r":\d+ in registrar_entrada_de_prueba\b", errores), salidas
    # Ni el mensaje de las excepciones ni la query string, en ninguna salida
    for dato in ("DATO_DE_LA_FILA", "DATO_DE_LA_CAUSA", "TEXTO_BUSCADO"):
        assert dato not in ambas_salidas(resultado), (dato, salidas)


def test_los_demas_registros_de_django_no_salen_en_produccion():
    # Scenario: Los demás registros de Django no salen en producción (revisión acotada de
    # 80a0702, menor 1)
    resultado = emitir_con_la_configuracion(
        "config.settings.prod", EMITIR_OTROS_REGISTROS_DE_DJANGO, entorno_extra={"DEBUG": "False"}
    )
    salidas = (resultado.stdout, resultado.stderr)
    # Control: la configuración cargó, sin DEBUG, y la salida funciona (el INFO de apps sí sale),
    # así que las ausencias de abajo no se deben a una salida rota
    assert resultado.returncode == 0, resultado.stderr
    assert "debug=False" in resultado.stdout.splitlines(), salidas
    assert "CONTROL_APPS" in resultado.stdout, salidas
    # Ni el ERROR de django.security ni el WARNING (404) de django.request, en ninguna salida
    for dato in ("MARCA_SECURITY", "Not Found", "/no-existe/", "TEXTO_404"):
        assert dato not in ambas_salidas(resultado), (dato, salidas)


def test_con_debug_un_error_de_django_sale_una_sola_vez():
    # Scenario: Con DEBUG, un error de Django sale una sola vez (revisión acotada de 80a0702,
    # menor 1)
    resultado = emitir_con_la_configuracion(
        "config.settings.local", EMITIR_UN_ERROR_DE_DJANGO, entorno_extra={"DEBUG": "True"}
    )
    salidas = (resultado.stdout, resultado.stderr)
    # Control: la configuración cargó, con DEBUG encendido
    assert resultado.returncode == 0, resultado.stderr
    assert "debug=True" in resultado.stdout.splitlines(), salidas
    # Exactamente una vez sumando las 2 salidas (la cuenta de 1 exige que sí salga)
    apariciones = resultado.stdout.count("Internal Server Error") + resultado.stderr.count(
        "Internal Server Error"
    )
    assert apariciones == 1, salidas


@pytest.mark.parametrize("modulo", MODULOS)
def test_las_demas_bibliotecas_avisan_por_la_salida_de_errores(modulo):
    # Scenario: Las demás bibliotecas avisan por la salida de errores (HB-10, antes de la parte B)
    resultado = emitir_con_la_configuracion(modulo, EMITIR_DESDE_OTRA_BIBLIOTECA)
    salidas = (resultado.stdout, resultado.stderr)
    assert resultado.returncode == 0, resultado.stderr
    # El WARNING sale en la salida de errores: también es el control de que la ausencia del INFO
    # se debe al nivel y no a una salida rota
    assert "si_debe_salir" in resultado.stderr, salidas
    assert "si_debe_salir" not in resultado.stdout, salidas
    # El INFO no sale en ninguna salida
    assert "no_debe_salir" not in ambas_salidas(resultado), salidas
