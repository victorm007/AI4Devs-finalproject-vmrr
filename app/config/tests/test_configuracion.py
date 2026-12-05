"""HOGAR_NOMBRE por entorno: obligatoria en producción, con valor de la demo en desarrollo,
y con un máximo de 150 caracteres en todos los entornos. Y los textos en español de Django.

Va en config/tests/ porque prueba la configuración del proyecto, no una app: lleva el
marcador infra y se corre sola con -m infra. No usa la base de datos.

Cada caso de HOGAR_NOMBRE carga la configuración en un subproceso, con una copia del entorno del
test en la que solo cambian DJANGO_SETTINGS_MODULE y HOGAR_NOMBRE. Recargar el módulo de
configuración dentro de pytest dejaría settings a medias para los demás tests.

"Compose no inventa el nombre del Hogar" no es un test de pytest: se comprueba con
docker compose config en el cierre del cambio.

Cambio tk-05-ajustes-revision (revisión de f734e86), M3:
test_los_textos_en_espanol_son_los_de_django. Corre en el proceso de pytest, porque no recarga la
configuración. Rojo esperado: ninguno, nace en verde (LOCALE_PATHS ya existe, TK-05). Se valida
quitando LOCALE_PATHS: difieren los 5 textos que cambia rest_framework.
"""

import os
import subprocess
import sys
from gettext import GNUTranslations
from pathlib import Path

import django
import pytest
from django.conf import settings
from django.utils import translation

pytestmark = pytest.mark.infra

# app/, la carpeta de manage.py: desde ahí se importa el paquete config
CARPETA_APP = Path(__file__).resolve().parents[2]
NOMBRE_DEMO = "Hogar Gerontológico Demo"
# El largo de entidad.nombre
LARGO_MAXIMO = 150
LEER_HOGAR_NOMBRE = "from django.conf import settings; print(settings.HOGAR_NOMBRE)"


def cargar_configuracion(modulo, hogar_nombre):
    """Carga `modulo` en un subproceso; con hogar_nombre=None, la variable no existe."""
    # Control: el subproceso corre desde la carpeta de manage.py, o no encontraría config
    assert (CARPETA_APP / "manage.py").exists()
    entorno = os.environ.copy()
    entorno["DJANGO_SETTINGS_MODULE"] = modulo
    entorno["PYTHONIOENCODING"] = "utf-8"
    entorno.pop("HOGAR_NOMBRE", None)
    if hogar_nombre is not None:
        entorno["HOGAR_NOMBRE"] = hogar_nombre
    return subprocess.run(
        [sys.executable, "-c", LEER_HOGAR_NOMBRE],
        env=entorno,
        cwd=CARPETA_APP,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


@pytest.mark.parametrize("hogar_nombre", [None, ""], ids=["ausente", "vacia"])
def test_produccion_sin_hogar_nombre_no_carga(hogar_nombre):
    # Scenario: Producción sin HOGAR_NOMBRE (revisión de HB-06, sugerencia 4)
    resultado = cargar_configuracion("config.settings.prod", hogar_nombre)
    assert resultado.returncode != 0, resultado.stdout
    # La última línea del traceback es la excepción que se lanzó, con su mensaje. Se busca
    # ahí, y no en todo stderr, porque el código del subproceso también nombra HOGAR_NOMBRE.
    ultima_linea = resultado.stderr.strip().splitlines()[-1]
    assert ultima_linea.startswith("django.core.exceptions.ImproperlyConfigured:"), resultado.stderr
    assert "HOGAR_NOMBRE" in ultima_linea
    # No llegó a imprimir un nombre del Hogar
    assert resultado.stdout == ""


def test_produccion_con_hogar_nombre_usa_el_de_la_variable():
    # Scenario: Producción con HOGAR_NOMBRE (revisión de HB-06, sugerencia 4)
    # Regresión: nace en verde, porque base.py ya lee la variable. Es también el control de
    # test_produccion_sin_hogar_nombre_no_carga: en este entorno, config.settings.prod sí
    # carga cuando la variable está definida, así que allá falla solo por HOGAR_NOMBRE.
    resultado = cargar_configuracion("config.settings.prod", "Hogar de prueba")
    assert resultado.returncode == 0, resultado.stderr
    assert resultado.stdout.strip() == "Hogar de prueba"


@pytest.mark.parametrize("hogar_nombre", [None, ""], ids=["ausente", "vacia"])
def test_desarrollo_sin_hogar_nombre_usa_el_de_la_demo(hogar_nombre):
    # Scenario: Desarrollo sin HOGAR_NOMBRE (revisión de HB-06, sugerencia 4)
    # El caso "ausente" es de regresión: ya toma el valor por defecto de base.py. El caso
    # "vacia" protege contra un os.environ.get que deje el nombre del Hogar en "".
    resultado = cargar_configuracion("config.settings.local", hogar_nombre)
    assert resultado.returncode == 0, resultado.stderr
    assert resultado.stdout.strip() == NOMBRE_DEMO


@pytest.mark.parametrize("modulo", ["config.settings.local", "config.settings.prod"])
def test_hogar_nombre_demasiado_largo_no_carga(modulo):
    # Scenario: HOGAR_NOMBRE demasiado largo (segunda revisión de HB-06, nit 6)
    # Rojo esperado: hoy la configuración carga, y el error llegaría como DataError en la
    # migración (entidad.nombre es de 150 caracteres)
    resultado = cargar_configuracion(modulo, "H" * (LARGO_MAXIMO + 1))
    assert resultado.returncode != 0, resultado.stdout
    # Como en test_produccion_sin_hogar_nombre_no_carga: el mensaje está en la última línea
    ultima_linea = resultado.stderr.strip().splitlines()[-1]
    assert ultima_linea.startswith("django.core.exceptions.ImproperlyConfigured:"), resultado.stderr
    assert "HOGAR_NOMBRE" in ultima_linea
    assert str(LARGO_MAXIMO) in ultima_linea
    # No llegó a imprimir un nombre del Hogar
    assert resultado.stdout == ""


def test_hogar_nombre_de_150_caracteres_carga():
    # Scenario: HOGAR_NOMBRE de 150 caracteres (segunda revisión de HB-06, nit 6)
    # Regresión: nace en verde. Es el control de test_hogar_nombre_demasiado_largo_no_carga: el
    # límite admite exactamente 150, así que allá falla solo por el carácter de más.
    nombre = "H" * LARGO_MAXIMO
    resultado = cargar_configuracion("config.settings.prod", nombre)
    assert resultado.returncode == 0, resultado.stderr
    assert resultado.stdout.strip() == nombre


def textos_simples_de_django():
    """{texto: traducción} del catálogo de Django: es y, por encima, es_MX. Sin las formas
    plurales ni los textos con contexto."""
    textos = {}
    for locale in ("es", "es_MX"):
        carpeta = Path(django.__file__).parent / "conf" / "locale" / locale / "LC_MESSAGES"
        with (carpeta / "django.mo").open("rb") as archivo:
            # _catalog es de la biblioteca estándar (no de Django): GNUTranslations no ofrece otra
            # forma de listar los textos. Las claves de las formas plurales son tuplas
            catalogo = GNUTranslations(archivo)._catalog
        textos |= {
            texto: traduccion
            for texto, traduccion in catalogo.items()
            if isinstance(texto, str) and texto and "\x04" not in texto and traduccion
        }
    return textos


def test_los_textos_en_espanol_son_los_de_django():
    # Scenario: Los textos en español son los de Django (TK-05, revisión de f734e86)
    # Nace en verde: LOCALE_PATHS pone los textos de Django por encima de los de rest_framework
    assert "rest_framework" in settings.INSTALLED_APPS  # control: el GIVEN del Scenario
    esperados = textos_simples_de_django()
    # Controles: el catálogo se leyó (hoy son 312 textos; el mínimo deja margen a otra versión de
    # Django) y trae uno de los textos que cambia rest_framework
    assert len(esperados) > 200
    assert "This field is required." in esperados
    with translation.override("es-mx"):
        assert translation.gettext("This field is required.") == "Este campo es obligatorio."
        traducidos = {texto: translation.gettext(texto) for texto in esperados}
    diferentes = {
        texto: (traducidos[texto], esperado)
        for texto, esperado in esperados.items()
        if traducidos[texto] != esperado
    }
    assert diferentes == {}  # {texto: (lo que da la aplicación, lo que da Django)}
