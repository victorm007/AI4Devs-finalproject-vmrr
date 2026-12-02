"""docker-compose.yml: los puertos de nginx según NGINX_IP (HB-10, sección 0.5; plan, decisión 5).

Con NGINX_IP, nginx publica los puertos 80 y 443 solo en esa IP (la demo usa 127.0.0.1); sin
ella, como desde HB-04: en todas las interfaces, y web y db sin publicar ninguno. Lo revisa
docker compose config, que no levanta nada, con un .env temporal copiado de .env.example. Sin
docker en el PATH, se omite.

Rojo esperado: test_con_nginx_ip_publica_solo_en_esa_ip falla porque los puertos de nginx no
tienen host_ip. test_sin_nginx_ip_publica_como_hasta_ahora nace en verde (regresión de HB-04):
se valida poniendo una IP fija en los puertos de nginx.

Revisión de 2b43a6e (M1; design, decisión 10): test_una_clave_repetida_vale_la_ultima_linea
documenta la regla de docker compose que siguen el Makefile y los scripts: si una clave se repite
en .env, vale la última línea. Nace en verde (es docker compose, no código del repositorio); se
valida cambiando su esperado por el valor de la primera línea. Su control (sin la línea
repetida, el valor de .env.example) asegura que HOGAR_NOMBRE sí sale del .env temporal.

Revisión acotada de 9dbf793, cambio hb-10-registro-db-y-errores (M1):
test_los_parametros_de_db_en_docker_compose exige que db arranque con postgres -c
log_error_verbosity=terse -c log_min_error_statement=panic, para que el registro de PostgreSQL no
lleve el DETAIL (los valores de la fila) ni la consulta. Rojo esperado: db no tiene command. Que el
registro de un error de restricción de verdad no deje el valor se comprueba a mano, con el servicio
corriendo.

Cambio tk-05-ajustes-revision (revisión de f734e86), M5: test_web_monta_el_contrato_de_solo_lectura
exige que web monte docs/api en /docs/api, de solo lectura. Rojo esperado: ninguno, nace en verde
(el montaje es de TK-05). Se valida quitando el :ro del montaje.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="sin docker en el PATH")


def _claves_de(texto):
    return {m.group(1) for m in re.finditer(r"^([A-Za-z_][A-Za-z0-9_]*)=", texto, flags=re.MULTILINE)}


def compose_config(tmp_path, nginx_ip=None, lineas_extra=()):
    """Los servicios de docker compose config --format json, con un .env copiado de .env.example
    y, al final, las líneas extra (para repetir una clave)."""
    ejemplo = (RAIZ / ".env.example").read_text(encoding="utf-8")  # en modo texto: queda en LF
    contenido = ejemplo if ejemplo.endswith("\n") else ejemplo + "\n"
    if nginx_ip is not None:
        contenido += f"NGINX_IP={nginx_ip}\n"
    contenido += "".join(f"{linea}\n" for linea in lineas_extra)
    env_file = tmp_path / ".env"
    env_file.write_text(contenido, encoding="utf-8", newline="\n")
    # Sin NGINX_IP ni las variables de .env.example en el entorno: manda el archivo
    fuera = _claves_de(ejemplo) | {"NGINX_IP"}
    entorno = {clave: valor for clave, valor in os.environ.items() if clave not in fuera}
    resultado = subprocess.run(
        [
            "docker",
            "compose",
            "--env-file",
            str(env_file),
            "-f",
            str(RAIZ / "docker-compose.yml"),
            "config",
            "--format",
            "json",
        ],
        cwd=RAIZ,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env=entorno,
        check=False,
        timeout=60,
    )
    assert resultado.returncode == 0, resultado.stderr
    return json.loads(resultado.stdout)["services"]


def puertos_de_nginx(servicios):
    """Los puertos 80 y 443 de nginx, por su puerto del contenedor."""
    puertos = {int(p["target"]): p for p in servicios["nginx"].get("ports", [])}
    # Control: los 2 puertos de HB-04 están, para no pasar con una lista vacía
    assert {80, 443} <= set(puertos), servicios["nginx"].get("ports")
    return puertos[80], puertos[443]


def test_con_nginx_ip_publica_solo_en_esa_ip(tmp_path):
    # Scenario: La demo publica solo en 127.0.0.1 (HB-10, sección 0.5)
    for puerto in puertos_de_nginx(compose_config(tmp_path, "127.0.0.1")):
        assert puerto.get("host_ip") == "127.0.0.1", puerto


def test_sin_nginx_ip_publica_como_hasta_ahora(tmp_path):
    # Scenario: Sin NGINX_IP, como hasta ahora (HB-04; HB-10, sección 0.5). Regresión
    servicios = compose_config(tmp_path)
    for puerto in puertos_de_nginx(servicios):
        assert not puerto.get("host_ip"), puerto
        assert str(puerto.get("published")) == str(puerto["target"]), puerto  # 80:80 y 443:443
    assert not servicios["web"].get("ports"), servicios["web"].get("ports")
    assert not servicios["db"].get("ports"), servicios["db"].get("ports")


def test_una_clave_repetida_vale_la_ultima_linea(tmp_path):
    # Scenario: Una clave repetida vale lo mismo que en docker compose (revisión de 2b43a6e, M1).
    # Regresión: es la regla de docker compose; compose_config saca HOGAR_NOMBRE del entorno
    control = compose_config(tmp_path)["web"].get("environment", {})
    # Control: sin la línea repetida, el valor de .env.example (sí sale del .env temporal)
    assert control.get("HOGAR_NOMBRE") == "Hogar Gerontológico Demo", control
    entorno = compose_config(tmp_path, lineas_extra=("HOGAR_NOMBRE=Hogar San José",))["web"].get("environment", {})
    assert entorno.get("HOGAR_NOMBRE") == "Hogar San José", entorno


def test_los_parametros_de_db_en_docker_compose(tmp_path):
    # Scenario: Los parámetros de db en docker compose (revisión acotada de 9dbf793, M1)
    servicios = compose_config(tmp_path)
    # Control: el servicio db existe, para que la falta de command no se deba a otro nombre
    assert "db" in servicios, sorted(servicios)
    comando = servicios["db"].get("command")
    assert isinstance(comando, list) and comando, comando
    # El servidor de la imagen, con los 2 parámetros, cada valor justo después de un -c
    assert comando[0] == "postgres", comando
    pares = {comando[i + 1] for i in range(len(comando) - 1) if comando[i] == "-c"}
    for parametro in ("log_error_verbosity=terse", "log_min_error_statement=panic"):
        assert parametro in pares, (parametro, comando)


def test_web_monta_el_contrato_de_solo_lectura(tmp_path):
    # Scenario: Definición del servicio web (HB-02, descripción técnica; el montaje es de TK-05).
    # Nace en verde
    volumenes = compose_config(tmp_path)["web"].get("volumes", [])
    montajes = {v["target"]: v for v in volumenes}
    assert "/docs/api" in montajes, volumenes
    contrato = montajes["/docs/api"]
    assert contrato.get("type") == "bind", contrato
    assert Path(contrato["source"]).resolve() == (RAIZ / "docs" / "api").resolve(), contrato
    assert contrato.get("read_only") is True, contrato
    # Control: no todos los montajes son de solo lectura; el de /app se puede escribir
    assert "/app" in montajes, volumenes
    assert not montajes["/app"].get("read_only"), montajes["/app"]
