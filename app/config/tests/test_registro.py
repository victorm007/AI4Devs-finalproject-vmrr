"""La configuración del registro: los eventos de apps y los registros de Django (TK-02; HB-10).

Con la configuración de desarrollo y la de producción, un INFO del logger
apps.inventario.services llega a la salida estándar del proceso, que es la salida del
contenedor (LOGGING en base.py, heredado por local.py y prod.py).

Va en config/tests/ porque prueba la configuración del proyecto, no una app: lleva el marcador
infra y se corre sola con -m infra. No usa la base de datos.

Como en test_configuracion.py, cada caso que carga la configuración lo hace en un subproceso, con
una copia del entorno del test en la que solo cambian DJANGO_SETTINGS_MODULE y HOGAR_NOMBRE
(obligatoria en producción), más las variables que pida el caso (DEBUG). Configurar el registro
dentro de pytest dejaría los loggers cambiados para los demás tests, y pytest captura la salida
con sus propios manejadores. Los casos borde de los formateadores (FormatoSinDatos y
FormatoConDatos) corren en proceso: no configuran el registro, solo formatean un LogRecord armado
en el test, con excepciones lanzadas de verdad en funciones con nombre (tienen su __traceback__).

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
- Revisión acotada de 9dbf793, cambio hb-10-registro-db-y-errores (openspec/changes/hb-10-
  registro-db-y-errores/): la raíz tiene un manejador de avisos en la salida de errores (WARNING,
  FormatoSinDatos) que no escribe los registros de apps ni de django, FormatoConDatos formatea las
  excepciones sin su mensaje y los 2 formateadores muestran la pila de cada excepción de la cadena.
  test_los_loggers_de_apps_propagan_a_la_raiz se reescribe: ya no exige que la raíz no tenga
  manejadores, sino que un INFO y un WARNING de apps salgan una sola vez. Rojo esperado:
  - test_los_loggers_de_apps_propagan_a_la_raiz: ninguno, nace en verde (hoy la raíz no tiene
    manejadores, así que nadie repite los registros de apps). Protege la nueva raíz: un manejador
    sin el filtro escribiría el WARNING 2 veces;
  - test_una_excepcion_registrada_en_apps_sale_sin_su_mensaje: FormatoConDatos imprime la traza
    estándar, con DATO_DE_LA_FILA en la salida estándar;
  - test_un_aviso_con_su_excepcion_sale_sin_el_mensaje: el aviso sale por logging.lastResort, sin
    nivel ni logger y con la traza completa (DATO_DE_LA_BIBLIOTECA);
  - test_el_manejador_de_la_raiz_no_repite_los_registros_de_django: ninguno, nace en verde (hoy
    la raíz no tiene manejadores). Protege la nueva raíz, igual que test_con_debug_un_error_de_
    django_sale_una_sola_vez, que no cambia;
  - test_la_pila_de_cada_excepcion_de_la_cadena: falta el cuadro "in de_la_causa" (y, con
    FormatoConDatos, sale el mensaje);
  - test_una_cadena_con_un_ciclo_termina, test_raise_from_none_no_muestra_el_contexto,
    test_la_pila_del_registro_sin_el_texto_de_las_lineas y test_no_usa_la_traza_que_guardo_otro_
    manejador: con FormatoSinDatos se espera verde (regresión del cambio anterior); con
    FormatoConDatos fallan, porque escribe la traza estándar, con los mensajes y el texto de las
    líneas;
  - test_sin_excepcion_no_se_agrega_nada: probablemente verde con los 2 (regresión).
  test_las_demas_bibliotecas_avisan_por_la_salida_de_errores no cambia (regresión).
"""

import logging
import os
import re
import subprocess
import sys
import threading
import traceback
from pathlib import Path

import pytest

from config.registro import FormatoConDatos, FormatoSinDatos

pytestmark = pytest.mark.infra

# app/, la carpeta de manage.py: desde ahí se importa el paquete config
CARPETA_APP = Path(__file__).resolve().parents[2]
MODULOS = ["config.settings.local", "config.settings.prod"]
MARCA = "prueba_registro_tk02"
MARCA_PROPAGACION = "prueba_propagacion_hb10"
MARCA_AVISO_APPS = "prueba_aviso_apps_hb10"
EMITIR_UN_INFO = (
    "import django; django.setup(); import logging; "
    f'logging.getLogger("apps.inventario.services").info("{MARCA}")'
)
EMITIR_EL_EVENTO = (
    "import django; django.setup(); import logging; "
    'logging.getLogger("apps.inventario.services").info("movimiento_registrado", '
    'extra={"movimiento_id": 7, "tipo": "ENTRADA", "usuario_id": 2})'
)
# Imprime cómo quedó el logger "apps"; después, un INFO y un WARNING del servicio
REVISAR_LOS_MANEJADORES = "\n".join(
    [
        "import logging, sys",
        "import django",
        "django.setup()",
        'apps = logging.getLogger("apps")',
        'print("propaga=" + str(apps.propagate))',
        'print("nivel_apps=" + logging.getLevelName(apps.level))',
        "consola = any(",
        "    isinstance(m, logging.StreamHandler) and getattr(m, 'stream', None) is sys.stdout",
        "    for m in apps.handlers",
        ")",
        'print("apps_con_consola=" + str(consola))',
        "sys.stdout.flush()",
        f'logging.getLogger("apps.inventario.services").info("{MARCA_PROPAGACION}")',
        f'logging.getLogger("apps.inventario.services").warning("{MARCA_AVISO_APPS}")',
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
# El error de django.request de un 500 (como en EMITIR_UN_ERROR_DE_DJANGO) y, después, un ERROR
# de django.security: ninguno de los 2 debe pasar por el manejador de la raíz
EMITIR_ERRORES_DE_DJANGO_A_LA_RAIZ = "\n".join(
    [
        EMITIR_UN_ERROR_DE_DJANGO,
        "import logging",
        'logging.getLogger("django.security.DisallowedHost").error("MARCA_" + "SECURITY")',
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
# Un ERROR de apps.api con la excepción y un dato en extra, como lo hará la API (TK-05)
EMITIR_UNA_EXCEPCION_EN_APPS = "\n".join(
    [
        "import logging, sys",
        "import django",
        "django.setup()",
        "def de_la_api():",
        '    raise RuntimeError("DATO_DE_" + "LA_FILA")',
        "try:",
        "    de_la_api()",
        "except RuntimeError as exc:",
        '    logging.getLogger("apps.api").error(',
        '        "error_interno_api", exc_info=exc, extra={"movimiento_id": 7}',
        "    )",
        "sys.stdout.flush()",
        "sys.stderr.flush()",
    ]
)
# Un WARNING de una biblioteca con su excepción y un dato en extra
EMITIR_UN_AVISO_CON_EXCEPCION = "\n".join(
    [
        "import logging, sys",
        "import django",
        "django.setup()",
        "def de_la_biblioteca():",
        '    raise ValueError("DATO_DE_" + "LA_BIBLIOTECA")',
        "try:",
        "    de_la_biblioteca()",
        "except ValueError as exc:",
        '    logging.getLogger("otra.biblioteca").warning(',
        '        "aviso_de_la_biblioteca", exc_info=exc, extra={"usuario": "DATO_DEL_" + "EXTRA"}',
        "    )",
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


def tipo_omitido(tipo):
    """El patrón de la línea de una excepción: su tipo seguido de "(mensaje omitido)"."""
    return re.compile(r"\b" + tipo + r"\b.*\(mensaje omitido\)")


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
    # propagate; revisión acotada de 80a0702, menor 1; revisión acotada de 9dbf793, m4).
    # Nace en verde: hoy la raíz no tiene manejadores; protege la que agrega este cambio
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
    # El INFO y el WARNING del servicio salen cada uno una sola vez entre las 2 salidas, por el
    # manejador de "apps" (la cuenta de 1 exige que salgan): ningún manejador de la raíz los repite
    for marca in (MARCA_PROPAGACION, MARCA_AVISO_APPS):
        assert ambas_salidas(resultado).count(marca) == 1, (marca, salidas)
        assert marca in resultado.stdout, (marca, salidas)


@pytest.mark.parametrize("modulo", MODULOS)
def test_una_excepcion_registrada_en_apps_sale_sin_su_mensaje(modulo):
    # Scenario: Una excepción registrada en apps sale sin su mensaje (revisión acotada de
    # 9dbf793, m1)
    resultado = emitir_con_la_configuracion(modulo, EMITIR_UNA_EXCEPCION_EN_APPS)
    salidas = (resultado.stdout, resultado.stderr)
    # Control: la configuración cargó y el código terminó
    assert resultado.returncode == 0, resultado.stderr
    # El mensaje sale una sola vez, en la salida estándar (la cuenta de 1 exige que salga)
    assert resultado.stdout.count("error_interno_api") == 1, salidas
    assert "error_interno_api" not in resultado.stderr, salidas
    linea = next(linea for linea in resultado.stdout.splitlines() if "error_interno_api" in linea)
    # Con el dato de extra en la línea del mensaje
    assert "movimiento_id=7" in linea, (linea, salidas)
    # El tipo de la excepción seguido de "(mensaje omitido)" y su pila
    assert any(
        tipo_omitido("RuntimeError").search(otra) for otra in resultado.stdout.splitlines()
    ), salidas
    assert re.search(r":\d+ in de_la_api\b", resultado.stdout), salidas
    # Ni el mensaje de la excepción, en ninguna salida
    assert "DATO_DE_LA_FILA" not in ambas_salidas(resultado), salidas


@pytest.mark.parametrize("modulo", MODULOS)
def test_un_aviso_con_su_excepcion_sale_sin_el_mensaje(modulo):
    # Scenario: Un aviso con su excepción sale sin el mensaje (revisión acotada de 9dbf793, m4)
    resultado = emitir_con_la_configuracion(modulo, EMITIR_UN_AVISO_CON_EXCEPCION)
    salidas = (resultado.stdout, resultado.stderr)
    # Control: la configuración cargó y el código terminó
    assert resultado.returncode == 0, resultado.stderr
    # El aviso sale una sola vez, en la salida de errores (la cuenta de 1 exige que salga)
    assert resultado.stderr.count("aviso_de_la_biblioteca") == 1, salidas
    assert "aviso_de_la_biblioteca" not in resultado.stdout, salidas
    lineas = resultado.stderr.splitlines()
    # Con el formato de los errores de django.request: nivel, logger y mensaje
    patron = re.compile(r"\bWARNING\b.*\botra\.biblioteca\b.*\baviso_de_la_biblioteca\b")
    assert any(patron.search(linea) for linea in lineas), salidas
    # El tipo de la excepción seguido de "(mensaje omitido)" y su pila
    assert any(tipo_omitido("ValueError").search(linea) for linea in lineas), salidas
    assert re.search(r":\d+ in de_la_biblioteca\b", resultado.stderr), salidas
    # Ni el mensaje de la excepción ni el dato de extra, en ninguna salida
    for dato in ("DATO_DE_LA_BIBLIOTECA", "DATO_DEL_EXTRA"):
        assert dato not in ambas_salidas(resultado), (dato, salidas)


def test_el_manejador_de_la_raiz_no_repite_los_registros_de_django():
    # Scenario: El manejador de la raíz no repite los registros de Django (revisión acotada de
    # 9dbf793, m4). Nace en verde: hoy la raíz no tiene manejadores; protege la que agrega este
    # cambio
    resultado = emitir_con_la_configuracion(
        "config.settings.prod", EMITIR_ERRORES_DE_DJANGO_A_LA_RAIZ, entorno_extra={"DEBUG": "False"}
    )
    salidas = (resultado.stdout, resultado.stderr)
    # Control: la configuración cargó y el código terminó, y es la de producción (sin DEBUG)
    assert resultado.returncode == 0, resultado.stderr
    assert "debug=False" in resultado.stdout.splitlines(), salidas
    # El de django.request, una sola vez entre las 2 salidas (la cuenta de 1 exige que salga)
    assert ambas_salidas(resultado).count("Internal Server Error") == 1, salidas
    # El de django.security, en ninguna
    assert "MARCA_SECURITY" not in ambas_salidas(resultado), salidas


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
        assert any(tipo_omitido(tipo).search(linea) for linea in lineas), (tipo, salidas)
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


# Los formateadores, en proceso (requisito "Formato de los errores sin datos"). Los mensajes de
# las excepciones se arman con una concatenación, para que el texto completo no esté en las líneas
# de este archivo: si un formateador mostrara el texto de las líneas, no aparecerían por eso (el
# texto de las líneas tiene su propio test, con DATO_DE_LA_LINEA escrito a propósito en una línea).

FORMATO = "%(levelname)s %(name)s %(message)s"
MENSAJE = "mensaje_de_prueba"
LINEA_DEL_MENSAJE = f"ERROR otra.biblioteca {MENSAJE}"
FORMATEADORES = [
    pytest.param(FormatoSinDatos, id="sin_datos"),
    pytest.param(FormatoConDatos, id="con_datos"),
]


def de_la_causa():
    raise ValueError("DATO_DE_" + "LA_CAUSA")


def de_la_principal():
    try:
        de_la_causa()
    except ValueError as causa:
        raise RuntimeError("DATO_DE_" + "LA_FILA") from causa


def de_la_primera():
    raise KeyError("DATO_DE_" + "LA_PRIMERA")


def de_la_segunda():
    raise TypeError("DATO_DE_" + "LA_SEGUNDA")


def de_la_suprimida():
    try:
        raise IndexError("DATO_DE_" + "LA_MANEJADA")
    except IndexError:
        raise PermissionError("DATO_DE_" + "LA_SUPRIMIDA") from None


def con_la_pila():
    # La línea que sigue lleva el dato a propósito: es el texto que el formato no debe escribir
    pila = traceback.format_stack()  # DATO_DE_LA_LINEA
    return "Stack (most recent call last):\n" + "".join(pila)


def lanzada(funcion):
    """El exc_info de la excepción que lanza `funcion` (con su __traceback__ real)."""
    try:
        funcion()
    except Exception:
        return sys.exc_info()
    raise AssertionError(f"{funcion.__name__} no lanzó ninguna excepción")


def registro(exc_info=None, sinfo=None):
    """Un LogRecord de ERROR del logger otra.biblioteca, sin datos de extra."""
    return logging.LogRecord(
        "otra.biblioteca", logging.ERROR, __file__, 1, MENSAJE, None, exc_info, sinfo=sinfo
    )


def formatear_con_limite(formateador, record, segundos=10):
    """formateador.format(record) en un hilo: falla si no termina en `segundos`."""
    resultado = {}

    def formatear():
        resultado["salida"] = formateador.format(record)

    hilo = threading.Thread(target=formatear, daemon=True)
    hilo.start()
    hilo.join(segundos)
    assert not hilo.is_alive(), "el formato no terminó"
    # Control: el formato terminó porque devolvió algo, no porque lanzó una excepción en el hilo
    assert "salida" in resultado, "el formato lanzó una excepción"
    return resultado["salida"]


def primera_linea_que_cumple(lineas, patron):
    """El índice de la primera línea que cumple `patron`; falla si no hay ninguna."""
    indices = [i for i, linea in enumerate(lineas) if patron.search(linea)]
    assert indices, (patron.pattern, lineas)
    return indices[0]


@pytest.mark.parametrize("clase", FORMATEADORES)
def test_la_pila_de_cada_excepcion_de_la_cadena(clase):
    # Scenario: La pila de cada excepción de la cadena (revisión acotada de 9dbf793, nit)
    exc_info = lanzada(de_la_principal)
    # Control: la cadena es la del Scenario (la principal, causada por la de de_la_causa)
    assert isinstance(exc_info[1].__cause__, ValueError), exc_info
    record = registro(exc_info)
    salida = clase(fmt=FORMATO).format(record)
    lineas = salida.splitlines()
    # La línea del mensaje va primero
    assert lineas and lineas[0].startswith(LINEA_DEL_MENSAJE), salida
    # Los 2 tipos con "(mensaje omitido)": la principal y, después, la causa con su prefijo
    principal = primera_linea_que_cumple(lineas, tipo_omitido("RuntimeError"))
    causa = primera_linea_que_cumple(
        lineas, re.compile(r"causada por: .*\bValueError\b.*\(mensaje omitido\)")
    )
    assert principal < causa, salida
    # Debajo de cada una, los cuadros de SU pila: in de_la_principal en la de la principal, y
    # in de_la_causa solo en la de la causa
    de_la_pila_principal = "\n".join(lineas[principal + 1 : causa])
    de_la_pila_de_la_causa = "\n".join(lineas[causa + 1 :])
    assert re.search(r":\d+ in de_la_principal\b", de_la_pila_principal), salida
    assert not re.search(r"\bin de_la_causa\b", de_la_pila_principal), salida
    assert re.search(r":\d+ in de_la_causa\b", de_la_pila_de_la_causa), salida
    # Ni el mensaje de ninguna excepción, y el registro queda sin traza guardada
    for dato in ("DATO_DE_LA_FILA", "DATO_DE_LA_CAUSA"):
        assert dato not in salida, (dato, salida)
    assert record.exc_text is None, record.exc_text


@pytest.mark.parametrize("clase", FORMATEADORES)
def test_una_cadena_con_un_ciclo_termina(clase):
    # Scenario: Una cadena con un ciclo termina (revisión acotada de 9dbf793, m2)
    _tipo, primera, _traza = exc_info = lanzada(de_la_primera)
    segunda = lanzada(de_la_segunda)[1]
    primera.__context__ = segunda
    segunda.__context__ = primera
    # Control: el ciclo está armado y nada lo corta (sin causa ni contexto suprimido)
    assert primera.__context__ is segunda and segunda.__context__ is primera
    assert primera.__cause__ is None and segunda.__cause__ is None
    assert not primera.__suppress_context__ and not segunda.__suppress_context__
    salida = formatear_con_limite(clase(fmt=FORMATO), registro(exc_info))
    lineas = salida.splitlines()
    assert lineas and lineas[0].startswith(LINEA_DEL_MENSAJE), salida
    # Cada tipo aparece una sola vez (la cuenta de 1 exige que aparezca)
    for tipo in ("KeyError", "TypeError"):
        apariciones = [linea for linea in lineas if tipo_omitido(tipo).search(linea)]
        assert len(apariciones) == 1, (tipo, salida)
    for dato in ("DATO_DE_LA_PRIMERA", "DATO_DE_LA_SEGUNDA"):
        assert dato not in salida, (dato, salida)


@pytest.mark.parametrize("clase", FORMATEADORES)
def test_raise_from_none_no_muestra_el_contexto(clase):
    # Scenario: raise from None no muestra el contexto (revisión acotada de 9dbf793, m2)
    exc_info = lanzada(de_la_suprimida)
    # Control: la excepción sí tiene el contexto de la que se manejaba, suprimido
    assert isinstance(exc_info[1].__context__, IndexError), exc_info
    assert exc_info[1].__suppress_context__, exc_info
    salida = clase(fmt=FORMATO).format(registro(exc_info))
    lineas = salida.splitlines()
    assert lineas and lineas[0].startswith(LINEA_DEL_MENSAJE), salida
    # Solo su tipo, no el de la que se manejaba
    assert any(tipo_omitido("PermissionError").search(linea) for linea in lineas), salida
    assert "IndexError" not in salida, salida
    assert "durante el manejo de" not in salida, salida
    for dato in ("DATO_DE_LA_SUPRIMIDA", "DATO_DE_LA_MANEJADA"):
        assert dato not in salida, (dato, salida)


@pytest.mark.parametrize("clase", FORMATEADORES)
def test_sin_excepcion_no_se_agrega_nada(clase):
    # Scenario: Sin excepción no se agrega nada (revisión acotada de 9dbf793, m2). Probablemente
    # nace en verde con los 2 formateadores (regresión)
    salida = clase(fmt=FORMATO).format(registro((None, None, None)))
    # Solo la línea del mensaje (que también es el control de que el formato escribió algo)
    assert [linea.rstrip() for linea in salida.splitlines()] == [LINEA_DEL_MENSAJE], salida


@pytest.mark.parametrize("clase", FORMATEADORES)
def test_la_pila_del_registro_sin_el_texto_de_las_lineas(clase):
    # Scenario: La pila del registro sin el texto de las líneas (revisión acotada de 9dbf793, m2)
    pila = con_la_pila()
    # Control: la pila estándar sí lleva el texto de la línea con el dato y el cuadro de con_la_pila
    assert "DATO_DE_LA_LINEA" in pila, pila
    assert "in con_la_pila" in pila, pila
    salida = clase(fmt=FORMATO).format(registro(sinfo=pila))
    lineas = salida.splitlines()
    assert lineas and lineas[0].startswith(LINEA_DEL_MENSAJE), salida
    # Los cuadros, como archivo:línea in función, sin el texto de las líneas
    assert re.search(r"test_registro\.py:\d+ in con_la_pila\b", salida), salida
    assert "DATO_DE_LA_LINEA" not in salida, salida


@pytest.mark.parametrize("clase", FORMATEADORES)
def test_no_usa_la_traza_que_guardo_otro_manejador(clase):
    # Scenario: No usa la traza que guardó otro manejador (revisión acotada de 9dbf793, m2)
    record = registro(lanzada(de_la_principal))
    # Otro manejador, con el formato estándar, ya formateó el registro y guardó su traza
    logging.Formatter().format(record)
    antes = record.exc_text
    # Control: la traza guardada sí lleva el mensaje de la excepción
    assert antes and "DATO_DE_LA_FILA" in antes, antes
    salida = clase(fmt=FORMATO).format(record)
    # Control: el formato sí escribió la excepción, a su manera
    assert any(tipo_omitido("RuntimeError").search(linea) for linea in salida.splitlines()), salida
    assert "DATO_DE_LA_FILA" not in salida, salida
    # Y no cambió la traza guardada
    assert record.exc_text == antes, record.exc_text
