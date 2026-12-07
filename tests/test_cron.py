"""scripts/hogar.cron: las tareas programadas del servidor del hogar (HB-10; revisión de 2b43a6e, m4).

Se instala como /etc/cron.d/hogar. cron no ejecuta una línea con \\r al final como se espera, ni la
última si no termina en salto de línea: por eso el archivo va en LF y con salto final. Lo prueba
leyendo el archivo, sin instalarlo ni ejecutar nada (Scenario "El cron del hogar"; design,
decisión 15).

Nace en verde (regresión: scripts/hogar.cron ya existe desde 2b43a6e). Se valida rompiendo el
archivo a propósito: guardarlo en CRLF o sin el salto final, cambiar la hora del respaldo, quitar
axes_reset o correr una tarea como root.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CRON = RAIZ / "scripts" / "hogar.cron"
LOGS = "/var/log/hogar/"
# Una asignación de variable de cron (SHELL=..., PATH=...), que no es una tarea
ASIGNACION = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def contenido():
    # En bytes: leer en modo texto convertiría un \r\n en \n y escondería el CRLF
    return CRON.read_bytes()


def lineas():
    return contenido().decode("utf-8").split("\n")


def es_tarea(linea):
    """Ni vacía, ni comentario, ni asignación."""
    return bool(linea.strip()) and not linea.lstrip().startswith("#") and not ASIGNACION.match(linea)


def tareas():
    return [linea for linea in lineas() if es_tarea(linea)]


def tarea_que_empieza(inicio):
    encontradas = [linea for linea in tareas() if linea.startswith(inicio)]
    assert len(encontradas) == 1, (inicio, tareas())
    return encontradas[0]


def redirige_a(linea, log):
    return re.search(r">>?\s*" + re.escape(LOGS + log) + r"(\s|$)", linea) is not None


def test_el_cron_esta_en_lf_y_termina_en_salto_de_linea():
    # Scenario: El cron del hogar (revisión de 2b43a6e, m4): LF y salto de línea final
    datos = contenido()
    assert b"\r" not in datos
    assert datos.endswith(b"\n")
    assert "SHELL=/bin/bash" in lineas()
    assert any(linea.startswith("PATH=") for linea in lineas()), lineas()


def test_el_respaldo_corre_cada_dia_a_las_2_30():
    # Scenario: El cron del hogar: backup_db.sh a las 30 2 * * *
    linea = tarea_que_empieza("30 2 * * * hogar cd /opt/hogar && ./scripts/backup_db.sh")
    assert redirige_a(linea, "respaldo.log"), linea


def test_clearsessions_corre_cada_dia():
    # Scenario: El cron del hogar: clearsessions cada día
    linea = tarea_que_empieza("15 3 * * * ")
    assert "python manage.py clearsessions" in linea, linea
    assert redirige_a(linea, "sesiones.log"), linea


def test_la_limpieza_de_axes_corre_los_domingos():
    # Scenario: El cron del hogar: axes_reset_logs --age 30, axes_reset_failure_logs --age 30 y
    # axes_reset los domingos (ADR-0022)
    linea = tarea_que_empieza("0 3 * * 0 ")
    assert "axes_reset_logs --age 30" in linea, linea
    assert "axes_reset_failure_logs --age 30" in linea, linea
    # axes_reset a secas, no solo como parte de los otros 2 nombres
    assert re.search(r"\baxes_reset\b", linea), linea
    assert redirige_a(linea, "axes.log"), linea


def test_todas_las_tareas_corren_como_hogar():
    # Scenario: El cron del hogar: para el usuario hogar (sexto campo de /etc/cron.d)
    lista = tareas()
    # Control: las 3 tareas están, para no pasar con una lista vacía
    assert len(lista) >= 3, lista
    for linea in lista:
        assert linea.split()[5] == "hogar", linea
