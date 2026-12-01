"""Respaldo y restauración de la base (HB-10): scripts/backup_db.sh y scripts/restore_db.sh.

Corren en el equipo de desarrollo, contra el contenedor db de docker compose, con una llave GPG
de prueba en una carpeta temporal (nunca la del Administrador). Sin db corriendo, o sin gpg o
bash, se omiten: el job herramientas del CI no levanta contenedores. El job respaldos sí los
levanta y pone RESPALDOS_EXIGIR=1: ahí, lo que los omitiría hace fallar la recolección, para que
nunca pasen en verde sin haber corrido.

Rojo esperado: los scripts no existen, y bash responde "No such file or directory". Los tests
que esperan un error comprueban también su mensaje, para no pasar por accidente.

Ajustes de la revisión de 2b43a6e (design, decisiones 12 y 13):
- test_con_respaldo_dias_invalida_no_respalda (m6), con "0" y "abc". Rojo esperado: hoy respalda
  antes de mirar RESPALDO_DIAS, así que la carpeta no queda vacía.
- test_sin_disco_no_vale_con_el_cron_del_hogar (m5): RESPALDO_CRON apunta a un archivo temporal
  que hace de /etc/cron.d/hogar. Rojo esperado: hoy RESPALDO_SIN_DISCO=1 respalda igual. Su
  control (el mismo entorno, sin el archivo del cron, sí respalda) va en el mismo test.

Revisión acotada de e2f89f1 (design, decisión 18; menor 2):
- test_respaldo_dias_con_ceros_a_la_izquierda_no_respalda: RESPALDO_DIAS="07". Rojo esperado:
  hoy se rechaza, pero el mensaje no nombra los ceros a la izquierda.
- test_respaldo_dias_vacia_usa_14_dias: RESPALDO_DIAS="" respalda con la retención por omisión
  (borra el de 15 días y conserva el de 13). Nace en verde (regresión): ${RESPALDO_DIAS:-14} ya
  convierte el valor vacío en 14, y por eso la rama '' del case sobra; fija que quitarla no
  cambia nada. Se valida haciendo que el valor vacío se rechace (o que no se borre el viejo).
"""

import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
BACKUP = "scripts/backup_db.sh"  # relativas a RAIZ, el cwd de correr()
RESTORE = "scripts/restore_db.sh"
LLAVE = "prueba@respaldos.test"
DIA = 24 * 60 * 60
DEMO_HOGAR = "Hogar Gerontológico Demo"


def _de_git_bash(programa):
    """La ruta completa del programa. En Windows, solo el de Git Bash: "bash" a secas ejecuta el
    de WSL (System32 va antes que el PATH), que no hereda las variables de entorno, y el gpg de
    Gpg4win no entiende las rutas /c/... que les pasa posix()."""
    ruta = shutil.which(programa)
    if ruta and os.name == "nt" and "\\git\\" not in ruta.lower():
        return None
    return ruta


BASH = _de_git_bash("bash")
GPG = _de_git_bash("gpg")


def de_env(clave, defecto):
    """Un valor de .env, como lo leen los scripts, o el de por defecto."""
    env = RAIZ / ".env"
    for linea in env.read_text(encoding="utf-8").splitlines() if env.exists() else []:
        if linea.startswith(clave + "="):
            return linea.split("=", 1)[1]
    return defecto


def _db_corriendo():
    if not shutil.which("docker"):
        return False
    r = subprocess.run(
        ["docker", "compose", "ps", "--status", "running", "--services"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    return r.returncode == 0 and "db" in r.stdout.split()


def _parece_el_servidor():
    """Las mismas señales que el candado de make (guía de HB-10, paso 4): del entorno de la sesión o
    del .env, como las lee make. No se fía solo del nombre del Hogar."""

    def valor(clave):
        return os.environ.get(clave) or de_env(clave, "")

    nombre, ajustes = valor("HOGAR_NOMBRE"), valor("DJANGO_SETTINGS_MODULE")
    return (
        valor("RESPALDO_DESTINATARIO") != ""
        or Path("/etc/cron.d/hogar").exists()
        or (nombre != DEMO_HOGAR and (nombre != "" or ajustes == "config.settings.prod"))
    )


OMITIR = [
    (not (GPG and BASH), "sin el gpg y el bash de Git Bash (o de Linux)"),
    # Nunca donde pueda estar la base real: en el servidor del hogar serían superusuario sobre producción
    (
        _parece_el_servidor(),
        "esto parece el servidor del hogar (HOGAR_NOMBRE, RESPALDO_DESTINATARIO o /etc/cron.d/hogar): "
        "estos tests no corren donde puede estar la base real",
    ),
    (not _db_corriendo(), "sin el contenedor db corriendo (make up)"),
]
if os.environ.get("RESPALDOS_EXIGIR") == "1":  # el job respaldos del CI
    for omitir, razon in OMITIR:
        if omitir:
            raise RuntimeError(f"RESPALDOS_EXIGIR=1, pero no pueden correr: {razon}")
pytestmark = [pytest.mark.skipif(omitir, reason=razon) for omitir, razon in OMITIR]


def posix(ruta):
    """La ruta como la entienden bash y gpg. En Windows, los de Git Bash son programas MSYS: no
    entienden C:/... (la toman como relativa), sino /c/... En Linux, la ruta tal cual."""
    texto = Path(ruta).as_posix()
    if os.name == "nt" and texto[1:2] == ":":
        texto = "/" + texto[0].lower() + texto[2:]
    return texto


def psql(sql, base="postgres", usuario=None):
    """Una consulta en el contenedor db (por defecto, como superusuario en la base postgres)."""
    r = subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "db",
            "psql",
            "-U",
            usuario or de_env("POSTGRES_USER", "postgres"),
            "-d",
            base,
            "-AtX",
            "-c",
            sql,
        ],
        cwd=RAIZ,
        capture_output=True,
        encoding="utf-8",
        check=True,
    )
    return r.stdout.strip()


@pytest.fixture(scope="module")
def gnupg(tmp_path_factory):
    casa = tmp_path_factory.mktemp("gnupg")
    casa.chmod(0o700)
    subprocess.run(
        [
            GPG,
            "--homedir",
            posix(casa),
            "--batch",
            "--passphrase",
            "",
            "--quick-gen-key",
            f"Prueba Respaldos <{LLAVE}>",
            "default",
            "default",
            "never",
        ],
        check=True,
        capture_output=True,
    )
    return casa


@pytest.fixture
def entorno(gnupg, tmp_path):
    return {
        **os.environ,
        "GNUPGHOME": posix(gnupg),
        "RESPALDO_DESTINATARIO": LLAVE,
        "RESPALDO_DIR": posix(tmp_path / "respaldos"),
        "RESPALDO_SIN_DISCO": "1",  # sin disco externo: solo en desarrollo y en los tests
        "_RESPALDO_DIR_PY": str(tmp_path / "respaldos"),
    }


def correr(script, *args, env):
    return subprocess.run([BASH, script, *args], cwd=RAIZ, env=env, capture_output=True, encoding="utf-8", timeout=300)


def carpeta_de(env):
    """La carpeta de respaldos, del lado de Python (la del entorno está en la forma de posix())."""
    return Path(env["_RESPALDO_DIR_PY"])


def respaldos(env):
    carpeta = carpeta_de(env)
    return sorted(carpeta.glob("hogar-*.dump.gpg")) if carpeta.exists() else []


def todo_en(env):
    carpeta = carpeta_de(env)
    return sorted(carpeta.iterdir()) if carpeta.exists() else []


def test_el_respaldo_queda_cifrado(entorno, tmp_path):
    r = correr(BACKUP, env=entorno)
    assert r.returncode == 0, r.stderr
    [archivo] = respaldos(entorno)
    assert not archivo.read_bytes().startswith(b"PGDMP")  # el formato custom de pg_dump empieza así
    claro = subprocess.run([GPG, "--batch", "--decrypt", posix(archivo)], env=entorno, capture_output=True)
    assert claro.returncode == 0 and claro.stdout.startswith(b"PGDMP")
    assert (carpeta_de(entorno) / ".ultimo-ok").exists()  # la marca que revisa el aviso de SSH
    # Control negativo: sin la llave privada no se lee
    vacia = tmp_path / "sin-llave"
    vacia.mkdir(mode=0o700)
    ajeno = subprocess.run(
        [GPG, "--batch", "--decrypt", posix(archivo)],
        env={**entorno, "GNUPGHOME": posix(vacia)},
        capture_output=True,
    )
    assert ajeno.returncode != 0


def test_el_respaldo_no_lleva_los_datos_de_axes_ni_de_sesiones(entorno):
    # ADR-0022: los datos de axes y las sesiones no salen del servidor. Su esquema sí va.
    assert correr(BACKUP, env=entorno).returncode == 0
    [archivo] = respaldos(entorno)
    claro = subprocess.run(
        [GPG, "--batch", "--decrypt", posix(archivo)], env=entorno, capture_output=True, check=True
    ).stdout
    indice = subprocess.run(
        ["docker", "compose", "exec", "-T", "db", "pg_restore", "-l"],
        cwd=RAIZ,
        input=claro,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    datos = [linea for linea in indice.splitlines() if " TABLE DATA public " in linea]
    assert any(" medicamento " in linea for linea in datos)  # control: las demás tablas sí llevan sus datos
    for tabla in ("axes_accessattempt", "axes_accesslog", "django_session"):
        assert f" TABLE public {tabla} " in indice
        assert not any(f" {tabla} " in linea for linea in datos)


def test_el_ensayo_cuadra_y_borra_su_base(entorno):
    assert correr(BACKUP, env=entorno).returncode == 0
    [archivo] = respaldos(entorno)
    r = correr(RESTORE, "--ensayo", posix(archivo), env=entorno)
    assert r.returncode == 0, r.stderr
    assert "cuadra" in r.stdout
    assert psql("SELECT count(*) FROM pg_database WHERE datname = 'hogar_ensayo'") == "0"


def test_el_ensayo_por_la_entrada_estandar(entorno):
    # Así lo usan el ensayo mensual y la vuelta atrás: descifrado en la PC del Administrador y
    # recibido por la entrada estándar. Ningún psql previo debe comerse el respaldo.
    assert correr(BACKUP, env=entorno).returncode == 0
    [archivo] = respaldos(entorno)
    claro = subprocess.run(
        [GPG, "--batch", "--decrypt", posix(archivo)], env=entorno, capture_output=True, check=True
    ).stdout
    r = subprocess.run(
        [BASH, RESTORE, "--ensayo", "-"], cwd=RAIZ, env=entorno, input=claro, capture_output=True, timeout=300
    )
    assert r.returncode == 0, r.stderr.decode("utf-8")
    assert "cuadra" in r.stdout.decode("utf-8")


def test_la_retencion_borra_los_de_mas_de_14_dias(entorno):
    carpeta = carpeta_de(entorno)
    carpeta.mkdir()
    viejo, reciente = carpeta / "hogar-20260101-000000.dump.gpg", carpeta / "hogar-20260102-000000.dump.gpg"
    for archivo, dias in ((viejo, 15), (reciente, 13)):
        archivo.write_bytes(b"respaldo anterior")
        antes = time.time() - dias * DIA
        os.utime(archivo, (antes, antes))
    assert correr(BACKUP, env=entorno).returncode == 0
    assert not viejo.exists()
    assert reciente.exists()
    assert len(respaldos(entorno)) == 2  # el reciente y el nuevo


def test_sin_destinatario_no_respalda(entorno):
    r = correr(BACKUP, env={**entorno, "RESPALDO_DESTINATARIO": ""})
    assert r.returncode != 0
    assert "RESPALDO_DESTINATARIO" in r.stderr
    assert todo_en(entorno) == []


def test_con_una_llave_que_no_esta_no_respalda(entorno):
    r = correr(BACKUP, env={**entorno, "RESPALDO_DESTINATARIO": "nadie@respaldos.test"})
    assert r.returncode != 0
    assert "llave pública" in r.stderr
    assert todo_en(entorno) == []  # ni un respaldo sin cifrar ni un archivo a medias


@pytest.mark.parametrize("valor", ["0", "abc"])
def test_con_respaldo_dias_invalida_no_respalda(entorno, valor):
    # Scenario: RESPALDO_DIAS inválida no respalda (revisión de 2b43a6e, m6)
    r = correr(BACKUP, env={**entorno, "RESPALDO_DIAS": valor})
    assert r.returncode != 0
    assert "RESPALDO_DIAS" in r.stderr, r.stderr
    assert todo_en(entorno) == []  # sale antes de respaldar: ni respaldo ni .ultimo-ok


def test_respaldo_dias_con_ceros_a_la_izquierda_no_respalda(entorno):
    # Scenario: RESPALDO_DIAS inválida no respalda, con 07 (revisión acotada de e2f89f1, menor 2)
    r = correr(BACKUP, env={**entorno, "RESPALDO_DIAS": "07"})
    assert r.returncode != 0
    assert "RESPALDO_DIAS" in r.stderr, r.stderr
    assert "ceros a la izquierda" in r.stderr, r.stderr
    assert todo_en(entorno) == []  # sale antes de respaldar: ni respaldo ni .ultimo-ok


def test_respaldo_dias_vacia_usa_14_dias(entorno):
    # Scenario: RESPALDO_DIAS inválida no respalda, AND con RESPALDO_DIAS vacía usa 14 días y
    # respalda (revisión acotada de e2f89f1, menor 2). Regresión: nace en verde
    carpeta = carpeta_de(entorno)
    carpeta.mkdir()
    viejo, reciente = carpeta / "hogar-20260101-000000.dump.gpg", carpeta / "hogar-20260102-000000.dump.gpg"
    for archivo, dias in ((viejo, 15), (reciente, 13)):
        archivo.write_bytes(b"respaldo anterior")
        antes = time.time() - dias * DIA
        os.utime(archivo, (antes, antes))
    r = correr(BACKUP, env={**entorno, "RESPALDO_DIAS": ""})
    assert r.returncode == 0, r.stderr
    nuevos = [archivo for archivo in respaldos(entorno) if archivo not in (viejo, reciente)]
    assert len(nuevos) == 1, respaldos(entorno)  # un respaldo nuevo
    assert (carpeta / ".ultimo-ok").exists()
    # La retención es la de por omisión, 14 días: el de 15 se borra y el de 13 se queda
    assert not viejo.exists()
    assert reciente.exists()


def test_sin_disco_no_vale_con_el_cron_del_hogar(entorno, tmp_path):
    # Scenario: Sin disco no vale en el servidor del hogar (revisión de 2b43a6e, m5). El archivo
    # temporal hace de /etc/cron.d/hogar, que no se puede crear sin root; RESPALDO_SIN_DISCO=1 ya
    # viene en entorno
    cron = tmp_path / "hogar.cron"
    cron.write_text("# cron del hogar de prueba\n", encoding="utf-8", newline="\n")
    env = {**entorno, "RESPALDO_CRON": posix(cron)}
    r = correr(BACKUP, env=env)
    assert r.returncode != 0
    assert "RESPALDO_SIN_DISCO" in r.stderr, r.stderr
    assert todo_en(entorno) == []  # sale antes de respaldar: ni respaldo ni .ultimo-ok
    # Control: el mismo entorno, con RESPALDO_CRON apuntando a un archivo que no existe, sí
    # respalda; lo que lo detuvo fue el cron, no otra cosa
    cron.unlink()
    r = correr(BACKUP, env=env)
    assert r.returncode == 0, r.stderr
    assert len(respaldos(entorno)) == 1
    assert (carpeta_de(entorno) / ".ultimo-ok").exists()


def test_si_pg_dump_falla_no_queda_ningun_archivo(entorno):
    r = correr(BACKUP, env={**entorno, "POSTGRES_DB": "no_existe"})
    assert r.returncode != 0
    assert "no_existe" in r.stderr  # el error de pg_dump, no el de un script que falta
    assert todo_en(entorno) == []


def test_si_falla_la_copia_al_disco_no_da_por_bueno_el_respaldo(entorno, tmp_path):
    # El disco está montado, pero la copia falla (lleno o en solo lectura): un mountpoint que dice
    # "montado" y un cp que falla, delante en el PATH. El script debe fallar y no escribir la marca.
    falsos = tmp_path / "falsos"
    falsos.mkdir()
    for programa, codigo in (("mountpoint", 0), ("cp", 1)):
        ruta = falsos / programa
        ruta.write_text(f"#!/bin/sh\nexit {codigo}\n", encoding="utf-8", newline="\n")
        ruta.chmod(0o755)
    disco = tmp_path / "disco"
    disco.mkdir()
    env = {
        **entorno,
        "RESPALDO_SIN_DISCO": "",
        "RESPALDO_DISCO": posix(disco),
        "PATH": os.pathsep.join([str(falsos), os.environ["PATH"]]),
    }
    r = correr(BACKUP, env=env)
    assert r.returncode != 0
    assert "no se pudo copiar al disco externo" in r.stderr
    assert len(respaldos(entorno)) == 1  # la copia local queda
    assert not (carpeta_de(entorno) / ".ultimo-ok").exists()  # el aviso de SSH lo mostrará


def test_sin_disco_montado_avisa_y_conserva_la_copia_local(entorno):
    # Sin RESPALDO_SIN_DISCO, una RESPALDO_DISCO vacía no salta la copia: usa /mnt/respaldos, que aquí
    # no está montado. En Git Bash no hay mountpoint, así que falla esa orden; en Linux, el caso real
    r = correr(BACKUP, env={**entorno, "RESPALDO_SIN_DISCO": "", "RESPALDO_DISCO": ""})
    assert r.returncode != 0
    assert "disco externo" in r.stderr
    assert len(respaldos(entorno)) == 1
    assert not (carpeta_de(entorno) / ".ultimo-ok").exists()  # el aviso de SSH lo mostrará


def test_no_restaura_sobre_una_base_con_tablas(entorno):
    psql("DROP DATABASE IF EXISTS hogar_prueba_llena WITH (FORCE)")
    psql("CREATE DATABASE hogar_prueba_llena OWNER app_owner")
    try:
        psql("CREATE TABLE ya_estaba (id int)", base="hogar_prueba_llena", usuario="app_owner")
        assert correr(BACKUP, env=entorno).returncode == 0
        [archivo] = respaldos(entorno)
        r = correr(RESTORE, posix(archivo), env={**entorno, "RESTAURAR_BASE": "hogar_prueba_llena"})
        assert r.returncode != 0
        assert "no está vacía" in r.stderr
    finally:
        psql("DROP DATABASE IF EXISTS hogar_prueba_llena WITH (FORCE)")


VACIA = "hogar_prueba_vacia"


def restaurar_en_base_aparte(entorno):
    """La restauración normal (la de la vuelta atrás y la de una falla), en una base vacía aparte."""
    psql(f"DROP DATABASE IF EXISTS {VACIA} WITH (FORCE)")
    psql(f"CREATE DATABASE {VACIA} OWNER app_owner")
    assert correr(BACKUP, env=entorno).returncode == 0
    [archivo] = respaldos(entorno)
    return correr(RESTORE, posix(archivo), env={**entorno, "RESTAURAR_BASE": VACIA})


def test_restaura_en_una_base_vacia_con_sus_permisos(entorno):
    try:
        r = restaurar_en_base_aparte(entorno)
        assert r.returncode == 0, r.stderr
        # Los permisos de la base no van en el respaldo: el script pone los de db/init/01_roles.sh
        permisos = psql(f"SELECT datacl FROM pg_database WHERE datname = '{VACIA}'")
        assert "app_user=c/" in permisos
        assert not permisos.lstrip("{").startswith("=") and ",=" not in permisos  # PUBLIC sin CONNECT
        tablas = "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'"
        original = psql(tablas, base=de_env("POSTGRES_DB", "hogar"), usuario="app_owner")
        assert psql(tablas, base=VACIA, usuario="app_owner") == original
    finally:
        psql(f"DROP DATABASE IF EXISTS {VACIA} WITH (FORCE)")


def test_la_restauracion_conserva_la_inmutabilidad_de_movimiento(entorno):
    # ADR-0006 y ADR-0012 siguen valiendo en la base restaurada (necesita el esquema de TK-01)
    try:
        r = restaurar_en_base_aparte(entorno)
        assert r.returncode == 0, r.stderr
        for permiso in ("UPDATE", "DELETE", "TRUNCATE"):
            sql = f"SELECT has_table_privilege('app_user', 'movimiento', '{permiso}')"
            assert psql(sql, base=VACIA, usuario="app_owner") == "f"
        sql = "SELECT has_table_privilege('app_user', 'movimiento', 'INSERT')"
        assert psql(sql, base=VACIA, usuario="app_owner") == "t"  # control: sí puede registrar
        sql = "SELECT count(*) FROM pg_trigger WHERE tgname = 'tg_movimiento_inmutable' AND NOT tgisinternal"
        assert psql(sql, base=VACIA, usuario="app_owner") == "1"
        # Los privilegios por defecto de las tablas futuras (accounts/0002_privilegios)
        sql = "SELECT count(*) FROM pg_default_acl"
        assert psql(sql, base=VACIA) == psql(sql, base=de_env("POSTGRES_DB", "hogar"))
    finally:
        psql(f"DROP DATABASE IF EXISTS {VACIA} WITH (FORCE)")
