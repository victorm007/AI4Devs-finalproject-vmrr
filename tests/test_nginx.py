"""nginx/default.conf: estáticos que se revalidan y registro de acceso sin la query string.

HB-10, antes de la parte B (openspec/changes/hb-10-registro-y-estaticos/). Lee el archivo, sin
levantar nginx: lo que se comprueba con el servicio corriendo ("Una búsqueda no deja su texto en
los registros" y "Una corrección de app.css llega en la siguiente carga") va con curl, a mano.

- La location /static/ sirve el volumen (alias /static/) con expires -1 (Cache-Control: no-cache,
  con revalidación y 304), sin expires 7d y sin add_header: un add_header en la location haría que
  no heredara las cabeceras de seguridad del server (revisión de TK-03, menor 9).
- El formato sin_consulta anota el método, la ruta ($uri) y el código, sin $request, $request_uri,
  $args, $query_string, $arg_* ni $http_referer: una búsqueda puede llevar el nombre de un
  Residente (LFPDPPP). Cada server tiene su propio access_log con sin_consulta (u off), y no hay
  access_log fuera de los server, que se sumaría al de nginx.conf (formato main) en vez de
  reemplazarlo.

Los comentarios del archivo se quitan antes de buscar, para que un comentario como "antes:
expires 7d" no cuente como directiva.

Rojo esperado: test_los_estaticos_se_revalidan falla por expires 7d (y sin expires -1);
test_el_formato_de_acceso_de_nginx_no_lleva_la_query_string, porque no hay log_format
sin_consulta.

Revisión acotada de 9dbf793, cambio hb-10-registro-db-y-errores (openspec/changes/hb-10-registro-
db-y-errores/; m6 y M1):
- test_el_formato_de_acceso_de_nginx_no_lleva_la_query_string cambia la lista negra por una lista
  blanca: el formato sin_consulta solo usa $remote_addr, $remote_user, $time_local,
  $request_method, $uri, $server_protocol, $status, $body_bytes_sent y $http_user_agent (también
  como ${...}). Nace en verde (regresión): el formato actual ya cumple; la lista blanca impide que
  una variable nueva con datos ($http_cookie, $request_body...) pase sin que nadie la mire.
- test_el_registro_de_errores_de_nginx_en_cada_server: cada server tiene su propio error_log en
  nivel crit, para que las líneas de nivel error (un 404 de /static/, un 502, un 413) no anoten la
  petición con su query string y el Referer, y no hay error_log fuera de los server (en este
  archivo, el contexto http). Rojo esperado: no hay ningún error_log.
Lo que se comprueba con el servicio corriendo ("Un error de nginx no deja la búsqueda") va con
curl, a mano.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CONF = RAIZ / "nginx" / "default.conf"
# Un nombre de variable de nginx que sigue: lo que impide que $request coincida con $request_method
SIGUE_NOMBRE = r"(?![A-Za-z0-9_])"
# Las únicas variables que puede usar el formato sin_consulta (revisión acotada de 9dbf793, m6)
VARIABLES_PERMITIDAS = {
    "remote_addr",
    "remote_user",
    "time_local",
    "request_method",
    "uri",
    "server_protocol",
    "status",
    "body_bytes_sent",
    "http_user_agent",
}


def sin_comentarios(texto):
    """El texto sin los comentarios de nginx (de # al final de la línea, fuera de comillas)."""
    resultado = []
    comilla = None
    en_comentario = False
    for caracter in texto:
        if en_comentario:
            if caracter == "\n":
                en_comentario = False
                resultado.append(caracter)
            continue
        if comilla:
            if caracter == comilla:
                comilla = None
        elif caracter in "'\"":
            comilla = caracter
        elif caracter == "#":
            en_comentario = True
            continue
        resultado.append(caracter)
    return "".join(resultado)


def configuracion():
    # Control: el archivo existe, para no pasar las ausencias sobre un texto vacío
    assert CONF.is_file(), CONF
    texto = sin_comentarios(CONF.read_text(encoding="utf-8"))
    assert "server" in texto, texto
    return texto


def fin_del_bloque(texto, despues_de_la_llave):
    """La posición siguiente a la llave que cierra el bloque abierto justo antes de la posición dada."""
    profundidad = 1
    posicion = despues_de_la_llave
    while profundidad and posicion < len(texto):
        if texto[posicion] == "{":
            profundidad += 1
        elif texto[posicion] == "}":
            profundidad -= 1
        posicion += 1
    assert profundidad == 0, "un bloque no cierra"
    return posicion


def bloques(texto, encabezado):
    """Los bloques de primer nivel que empiezan con `encabezado` (regex), como (inicio, fin, contenido):
    de inicio a fin va el bloque entero, y el contenido es lo que queda entre sus llaves."""
    encontrados = []
    posicion = 0
    while inicio := re.compile(encabezado + r"\s*\{").search(texto, posicion):
        fin = fin_del_bloque(texto, inicio.end())
        encontrados.append((inicio.start(), fin, texto[inicio.end() : fin - 1]))
        posicion = fin
    return encontrados


def bloque_de(texto, encabezado):
    """El contenido entre las llaves del primer bloque que empieza con `encabezado` (regex)."""
    encontrados = bloques(texto, encabezado)
    assert encontrados, (encabezado, texto)
    return encontrados[0][2]


def nivel_propio(contenido):
    """El contenido de un bloque sin sus bloques anidados (por ejemplo, un server sin sus location)."""
    resultado = []
    posicion = 0
    while (llave := contenido.find("{", posicion)) != -1:
        resultado.append(contenido[posicion:llave])
        posicion = fin_del_bloque(contenido, llave + 1)
    resultado.append(contenido[posicion:])
    return "".join(resultado)


def access_logs(texto):
    """Los argumentos de cada directiva access_log de `texto`, como listas."""
    return [linea.split() for linea in re.findall(r"\baccess_log\s+([^;]*);", texto)]


def sin_consulta_u_off(partes):
    """Si un access_log está apagado o anota con el formato sin_consulta."""
    return partes == ["off"] or (len(partes) >= 2 and partes[1] == "sin_consulta")


def formato_sin_consulta(texto):
    """Las cadenas del log_format sin_consulta, unidas (puede ocupar varias líneas)."""
    directiva = re.search(
        r"\blog_format\s+sin_consulta((?:\s+(?:escape=\S+|'[^']*'|\"[^\"]*\"))+)\s*;",
        texto,
    )
    assert directiva, "no hay log_format sin_consulta"
    cadenas = re.findall(r"'([^']*)'|\"([^\"]*)\"", directiva.group(1))
    formato = "".join(simple or doble for simple, doble in cadenas)
    # Control: el formato no está vacío
    assert formato.strip(), directiva.group(0)
    return formato


def usa_variable(formato, nombre):
    """Si `formato` usa la variable $nombre (o ${nombre}) completa, no como prefijo de otra."""
    return re.search(r"\$\{?" + re.escape(nombre) + SIGUE_NOMBRE, formato) is not None


def variables(formato):
    """Los nombres de todas las variables que usa `formato`, como $nombre o ${nombre}."""
    return set(re.findall(r"\$\{?([A-Za-z0-9_]+)", formato))


def error_logs(texto):
    """Los argumentos de cada directiva error_log de `texto`, como listas."""
    return [linea.split() for linea in re.findall(r"\berror_log\s+([^;]*);", texto)]


def fuera_de_los_server(texto, servidores):
    """El texto sin los bloques server (en default.conf, lo que queda es el contexto http)."""
    fuera = texto
    for inicio, fin, _contenido in reversed(servidores):
        fuera = fuera[:inicio] + fuera[fin:]
    return fuera


def test_los_estaticos_se_revalidan():
    # Scenario: Los estáticos se revalidan (revisión de TK-03, menor 9)
    estaticos = bloque_de(configuracion(), r"\blocation\s+/static/")
    # Regresión de HB-04: sirve el volumen static sin pasar por Django
    assert re.search(r"\balias\s+/static/\s*;", estaticos), estaticos
    assert re.search(r"\bexpires\s+-1\s*;", estaticos), estaticos
    assert not re.search(r"\bexpires\s+7d\b", estaticos), estaticos
    # Sin add_header, para heredar las cabeceras de seguridad del server
    assert "add_header" not in estaticos, estaticos


def test_el_formato_de_acceso_de_nginx_no_lleva_la_query_string():
    # Scenario: El formato de acceso de nginx sin la query string (HB-10, antes de la parte B;
    # lista blanca: revisión acotada de 9dbf793, m6). Nace en verde con la lista blanca (regresión)
    texto = configuracion()
    formato = formato_sin_consulta(texto)
    # El método, la ruta sin la query string y el código (requisito "Registros de acceso sin la
    # query string"): también son el control de que la lista de variables no está vacía
    assert usa_variable(formato, "request_method"), formato
    assert usa_variable(formato, "uri"), formato
    assert usa_variable(formato, "status"), formato
    # Solo variables de la lista blanca: ni la línea completa ($request), ni la query string
    # ($request_uri, $args, $query_string, $arg_*), ni el Referer, ni cualquier otra con datos
    usadas = variables(formato)
    assert usadas, formato
    assert usadas <= VARIABLES_PERMITIDAS, (sorted(usadas - VARIABLES_PERMITIDAS), formato)
    # Cada server tiene su propio access_log, con sin_consulta u off. Un server sin él heredaría el
    # access_log del contexto http de nginx.conf, con el formato main, que anota la línea completa
    # ($request, con la query string) y el Referer: así pasaría con el server del puerto 80, que
    # solo redirige pero registraría la búsqueda de quien teclee http://...?q=...
    servidores = bloques(texto, r"\bserver")
    # Control: hay al menos un server, para no pasar con una lista vacía
    assert servidores, texto
    for _inicio, _fin, contenido in servidores:
        propios = access_logs(nivel_propio(contenido))
        assert propios, ("un server sin su propio access_log", contenido)
        # Ni el suyo ni el de una location anotan con otro formato
        for partes in access_logs(contenido):
            assert sin_consulta_u_off(partes), partes
    # Fuera de los server (en default.conf, el contexto http) no hay access_log: nginx.conf ya define
    # uno con main en ese contexto, y otro aquí se sumaría a él en vez de reemplazarlo
    fuera = fuera_de_los_server(texto, servidores)
    assert not access_logs(fuera), access_logs(fuera)


def test_el_registro_de_errores_de_nginx_en_cada_server():
    # Scenario: El registro de errores de nginx en cada server (revisión acotada de 9dbf793, M1)
    texto = configuracion()
    servidores = bloques(texto, r"\bserver")
    # Control: hay al menos un server, para no pasar con una lista vacía
    assert servidores, texto
    for _inicio, _fin, contenido in servidores:
        # Su propio error_log, a nivel del server (no solo en una location), con ruta y nivel
        propios = error_logs(nivel_propio(contenido))
        assert propios, ("un server sin su propio error_log", contenido)
        # El suyo y el de cualquier location, en nivel crit: con error, nginx anotaría la petición
        # (con la query string y el Referer) en los 404 de /static/, los 502 y los 413
        for partes in error_logs(contenido):
            assert len(partes) == 2 and partes[1] == "crit", partes
    # Fuera de los server (en default.conf, el contexto http) no hay error_log
    fuera = fuera_de_los_server(texto, servidores)
    assert not error_logs(fuera), error_logs(fuera)
