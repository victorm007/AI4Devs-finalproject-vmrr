"""Inicio de sesión, cierre de sesión, sesiones y bloqueo por intentos fallidos (sección 2.5).

HB-08. Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django. Antes de TK-01
no hay mock: el usuario de prueba es "prueba.operador", del grupo "Lectura y escritura", que
crea la migración 0003_grupos.

Los usuarios nunca entran con client.login(): no pasa la petición al backend de django-axes y
falla. Se usa client.force_login(usuario) o un POST al login.

Se comprueban fuera de pytest:
- "Login a 390 px y sin violaciones de CSP" (criterio 6): en el navegador, en
  https://localhost/accounts/login/, en escritorio y a 390 px (no hay Playwright hasta TK-03).
- "djLint sin cambios ni errores" (criterio 7): con python scripts/verificar.py, el mismo
  verificador del job lint.

Ajustes de la revisión adversarial de HB-08 (hallazgos 1, 2, 6 y 7): la barra de base.html con
sesión, el bloqueo por usuario y su fin a los 15 minutos, la sesión de 1800 segundos, el 429
desde el quinto intento fallido y el texto de bloqueado.html.

Ajustes de la 2.ª revisión adversarial de HB-08 (hallazgos 1, 5 y 6): la sesión real en la base
(1800 segundos, renovada con cada petición, cookie sin max-age ni expires), los bordes del
bloqueo (sigue a los 14 minutos y cada intento lo reinicia) y el mensaje de bloqueado.html.

Ajustes de TK-03 (la página de inicio pasa a ser la consulta de Existencias): el login correcto
lleva a /existencias/ (test_login_correcto_lleva_a_existencias, y los 3 tests de bloqueo que
terminan en un login correcto), la raíz sin sesión pasa por /existencias/ antes de llegar al
login, y la barra muestra la entrada "Existencias". Rojo esperado: esos 6 tests, porque hoy el
login lleva al panel, la raíz redirige directo al login y la barra no tiene esa entrada.
"""

import re
from datetime import timedelta

import pytest
from axes.models import AccessAttempt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.sessions.models import Session
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

pytestmark = [pytest.mark.django_db, pytest.mark.http]
CLAVE = "Prueba-operador-2026"
CLAVE_INCORRECTA = "Prueba-equivocada-1"


@pytest.fixture
def operador():
    usuario = get_user_model().objects.create_user("prueba.operador", password=CLAVE, is_staff=True)
    usuario.groups.add(Group.objects.get(name="Lectura y escritura"))
    return usuario


def entrar(client, usuario, clave):
    return client.post(reverse("login"), {"username": usuario, "password": clave})


def plantillas(respuesta):
    return {plantilla.name for plantilla in respuesta.templates}


def test_la_pagina_de_login_no_usa_recursos_externos(client):
    # Scenario: Recursos propios y etiquetas (HB-08, criterio 6)
    respuesta = client.get(reverse("login"))
    # Sin el valor del token CSRF: es aleatorio y, en minúsculas, podría contener "cdn" y
    # hacer fallar el test de vez en cuando. Django lo escribe siempre con este formato
    html = re.sub(
        r'name="csrfmiddlewaretoken" value="[^"]*"',
        'name="csrfmiddlewaretoken"',
        respuesta.content.decode(),
    )
    assert respuesta.status_code == 200
    assert reverse("login") == "/accounts/login/"
    assert {"base.html", "registration/login.html"} <= plantillas(respuesta)
    assert "css/vendor/bootstrap.min.css" in html
    assert "cdn" not in html.lower() and "<script>" not in html
    assert 'for="id_username"' in html and 'for="id_password"' in html  # <label> en cada campo
    # Ningún <script> sin src (JavaScript en línea), aunque lleve otros atributos
    for etiqueta in re.findall(r"<script\b[^>]*>", html):
        assert "src=" in etiqueta, etiqueta
    # Sin estilos en línea: ni el atributo style ni un elemento <style>
    assert " style=" not in html
    assert "<style" not in html.lower()
    # La misma política CSP que nginx (HB-04)
    assert respuesta.headers["Content-Security-Policy"] == settings.CONTENT_SECURITY_POLICY


def test_login_correcto_lleva_a_existencias(client, operador):
    # Scenario: Credenciales correctas (HB-08, criterio 1; TK-03, descripción técnica 6)
    respuesta = entrar(client, "prueba.operador", CLAVE)
    assert respuesta.status_code == 302
    assert respuesta.url == reverse("inventario:existencias")
    # La sesión quedó iniciada con ese usuario
    assert client.session["_auth_user_id"] == str(operador.pk)


def test_login_incorrecto_muestra_el_error(client, operador):
    # Scenario: Credenciales incorrectas (HB-08, criterio 1)
    respuesta = entrar(client, "prueba.operador", CLAVE_INCORRECTA)
    assert respuesta.status_code == 200
    assert "Usuario o contraseña incorrectos." in respuesta.content.decode()
    assert "_auth_user_id" not in client.session


def test_la_raiz_lleva_al_login(client):
    # Scenario: La raíz lleva al login (HB-08, criterio 1; TK-03, descripción técnica 6)
    respuesta = client.get("/", follow=True)
    saltos = [url for url, _ in respuesta.redirect_chain]
    # Pasa por la consulta de Existencias, que pide la sesión
    assert saltos[0] == reverse("inventario:existencias")
    assert saltos[-1].startswith(reverse("login"))
    # Control: termina en la página de login, no en un error
    assert respuesta.status_code == 200


def test_sin_sesion_el_panel_pide_login(client):
    # Scenario: Sin sesión, el panel pide iniciarla (HB-08, regresión)
    # De regresión: nace en verde, porque el panel de Django ya redirige a su login. Protege
    # contra un LOGIN_URL o una ruta que dejen /admin/ abierto sin sesión
    respuesta = client.get("/admin/")
    assert respuesta.status_code == 302
    assert respuesta.url.startswith("/admin/login/")


def test_cerrar_sesion_solo_con_post(client, operador):
    # Scenario: Cerrar sesión solo con POST (HB-08, descripción técnica)
    client.force_login(operador)
    assert client.get(reverse("logout")).status_code == 405
    # Control: el GET no cerró la sesión
    assert client.session["_auth_user_id"] == str(operador.pk)
    respuesta = client.post(reverse("logout"))
    assert respuesta.status_code == 302
    assert respuesta.url == reverse("login")
    assert "_auth_user_id" not in client.session


def test_4_intentos_fallidos_no_bloquean_la_cuenta(client, operador):
    # Scenario: El sexto intento responde 429 (HB-08, criterio 5)
    # Control del bloqueo: con un intento fallido menos que el límite, la contraseña correcta
    # todavía entra; el bloqueo no llega antes de tiempo
    for _ in range(settings.AXES_FAILURE_LIMIT - 1):
        assert entrar(client, "prueba.operador", CLAVE_INCORRECTA).status_code == 200
    respuesta = entrar(client, "prueba.operador", CLAVE)
    assert respuesta.status_code == 302
    assert respuesta.url == reverse("inventario:existencias")


def test_5_intentos_fallidos_bloquean_la_cuenta(client, operador):
    # Scenario: El sexto intento responde 429 (HB-08, criterio 5)
    for _ in range(settings.AXES_FAILURE_LIMIT):
        entrar(client, "prueba.operador", CLAVE_INCORRECTA)
    respuesta = entrar(client, "prueba.operador", CLAVE)  # ni con la contraseña correcta
    assert respuesta.status_code == 429
    assert "bloqueada" in respuesta.content.decode()
    assert "registration/bloqueado.html" in plantillas(respuesta)
    assert "_auth_user_id" not in client.session


def test_el_bloqueo_dura_15_minutos_y_se_cuenta_por_usuario():
    # Scenario: Configuración del bloqueo y de la sesión (HB-08, descripción técnica)
    assert settings.AXES_FAILURE_LIMIT == 5
    assert settings.AXES_COOLOFF_TIME == timedelta(minutes=15)
    assert settings.AXES_LOCKOUT_PARAMETERS == ["username"]


def test_la_sesion_expira_tras_30_minutos_de_inactividad():
    # Scenario: Configuración del bloqueo y de la sesión (HB-08, descripción técnica)
    # Ninguno de los 3 valores es el de Django por defecto (1209600, False y False): no pasa
    # sin la configuración de este ticket
    assert settings.SESSION_COOKIE_AGE == 1800
    assert settings.SESSION_SAVE_EVERY_REQUEST and settings.SESSION_EXPIRE_AT_BROWSER_CLOSE


def fallar(client, usuario, veces=None):
    """Envía `veces` contraseñas incorrectas (por defecto, AXES_FAILURE_LIMIT)."""
    for _ in range(settings.AXES_FAILURE_LIMIT if veces is None else veces):
        entrar(client, usuario, CLAVE_INCORRECTA)


def texto(respuesta):
    """El HTML con los espacios y saltos de línea reducidos a uno: djLint puede partir un
    texto largo en varias líneas, y el test no debe depender de dónde lo corta."""
    return " ".join(respuesta.content.decode().split())


def test_la_barra_con_sesion_cierra_la_sesion_por_post(operador):
    # Scenario: Barra con sesión iniciada (revisión de HB-08, hallazgo 1; TK-03)
    # Lo de HB-08 es de regresión: base.html ya tiene la barra. Protege el cierre de sesión por
    # POST con su token CSRF y el enlace al panel. Con TK-03 falla hasta que la barra tenga la
    # entrada "Existencias" (el grupo "Lectura y escritura" tiene inventario.view_existencia)
    peticion = RequestFactory().get("/")
    peticion.user = operador
    html = render_to_string("base.html", request=peticion)
    # Formulario POST al cierre de sesión, con su token CSRF y su botón
    assert reverse("logout") == "/accounts/logout/"
    assert '<form method="post"' in html
    assert 'action="/accounts/logout/"' in html
    assert 'name="csrfmiddlewaretoken"' in html
    assert "Cerrar sesión" in html
    # Su nombre: sin nombre completo, el nombre de usuario
    assert "prueba.operador" in html
    # El enlace al panel, porque tiene is_staff
    assert 'href="/admin/"' in html and "Administración" in html
    # La entrada "Existencias", porque tiene inventario.view_existencia
    assert operador.has_perm("inventario.view_existencia")
    assert reverse("inventario:existencias") == "/existencias/"
    assert re.search(
        r'<a\b[^>]*href="/existencias/"[^>]*>(?:(?!</a>).)*Existencias', " ".join(html.split())
    ), html
    # Ningún <script> sin src (JavaScript en línea) ni atributos style
    for etiqueta in re.findall(r"<script\b[^>]*>", html):
        assert "src=" in etiqueta, etiqueta
    assert " style=" not in html


def test_el_bloqueo_de_un_usuario_no_afecta_a_otro(client, operador):
    # Scenario: El bloqueo de un usuario no afecta a otro (revisión de HB-08, hallazgo 2)
    # De regresión: nace en verde, porque AXES_LOCKOUT_PARAMETERS es ["username"]. Protege la
    # razón para silenciar axes.W006: un bloqueo por IP dejaría fuera a todo el hogar
    clave_otro = "Prueba-otro-2026"
    otro = get_user_model().objects.create_user("prueba.otro", password=clave_otro, is_staff=True)
    otro.groups.add(Group.objects.get(name="Lectura y escritura"))
    # El mismo client: las peticiones llegan desde la misma IP (REMOTE_ADDR 127.0.0.1)
    fallar(client, "prueba.operador")
    # Control: el primero sí quedó bloqueado, aun con su contraseña correcta
    assert entrar(client, "prueba.operador", CLAVE).status_code == 429
    respuesta = entrar(client, "prueba.otro", clave_otro)
    assert respuesta.status_code == 302
    assert respuesta.url == reverse("inventario:existencias")
    assert client.session["_auth_user_id"] == str(otro.pk)


def test_el_bloqueo_termina_a_los_15_minutos(client, operador):
    # Scenario: El bloqueo termina a los 15 minutos (revisión de HB-08, hallazgo 2)
    # De regresión: nace en verde, porque AXES_COOLOFF_TIME es de 15 minutos. Protege que el
    # bloqueo tenga fin. En lugar de esperar, los intentos se pasan a hace 16 minutos: es el
    # mismo cálculo de axes, que solo cuenta los intentos dentro de la ventana de bloqueo
    fallar(client, "prueba.operador")
    # Control: está bloqueado
    assert entrar(client, "prueba.operador", CLAVE).status_code == 429
    actualizados = AccessAttempt.objects.filter(username="prueba.operador").update(
        attempt_time=timezone.now() - timedelta(minutes=16)
    )
    # Control: había intentos registrados que mover; sin ellos, el 302 no probaría nada
    assert actualizados >= 1
    respuesta = entrar(client, "prueba.operador", CLAVE)
    assert respuesta.status_code == 302
    assert respuesta.url == reverse("inventario:existencias")
    assert client.session["_auth_user_id"] == str(operador.pk)


def segundos_para_expirar(clave_sesion):
    """Segundos que faltan para la expire_date guardada en django_session."""
    sesion = Session.objects.get(session_key=clave_sesion)
    return (sesion.expire_date - timezone.now()).total_seconds()


def test_la_sesion_dura_30_minutos_y_expira_al_cerrar_el_navegador(client, operador):
    # Scenario: La sesión dura 30 minutos (revisión de HB-08, hallazgo 2; 2.ª revisión de
    # HB-08, hallazgo 1)
    # De regresión: nace en verde, por SESSION_COOKIE_AGE y SESSION_EXPIRE_AT_BROWSER_CLOSE.
    # Comprueba la sesión real, no la configuración: detecta un SESSION_COOKIE_AGE distinto de
    # 1800 (la fila de django_session expiraría en otro momento) y un
    # SESSION_EXPIRE_AT_BROWSER_CLOSE en False (la cookie llevaría max-age y expires)
    respuesta = entrar(client, "prueba.operador", CLAVE)
    # Control: el login fue correcto y la sesión existe
    assert respuesta.status_code == 302
    assert client.session["_auth_user_id"] == str(operador.pk)
    # La sesión guardada en la base expira en 1800 segundos (margen de 60 s por el reloj)
    assert abs(segundos_para_expirar(client.session.session_key) - 1800) <= 60
    # La cookie es de sesión del navegador: sin max-age ni expires, se borra al cerrarlo
    cookie = respuesta.cookies["sessionid"]
    # Control: la respuesta del login sí envía la cookie, con la clave de la sesión
    assert cookie.value == client.session.session_key
    assert cookie["max-age"] == ""
    assert cookie["expires"] == ""


def test_cada_peticion_renueva_la_sesion(client, operador):
    # Scenario: Cada petición renueva la sesión (2.ª revisión de HB-08, hallazgo 1)
    # De regresión: nace en verde, por SESSION_SAVE_EVERY_REQUEST. Detecta que se apague: el
    # panel no modifica la sesión, así que sin ese ajuste la expire_date no se movería
    assert entrar(client, "prueba.operador", CLAVE).status_code == 302
    clave_sesion = client.session.session_key
    # A la sesión le quedan 100 segundos, como si el usuario llevara casi 30 minutos inactivo
    actualizadas = Session.objects.filter(session_key=clave_sesion).update(
        expire_date=timezone.now() + timedelta(seconds=100)
    )
    # Control: había una sesión que adelantar, y quedó a 100 segundos
    assert actualizadas == 1
    assert abs(segundos_para_expirar(clave_sesion) - 100) <= 60
    respuesta = client.get(reverse("admin:index"))
    # Control: la sesión seguía viva y abrió el panel con ella (no con otra nueva)
    assert respuesta.status_code == 200
    assert client.session.session_key == clave_sesion
    assert client.session["_auth_user_id"] == str(operador.pk)
    # La expiración vuelve a quedar a 1800 segundos
    assert abs(segundos_para_expirar(clave_sesion) - 1800) <= 60


def test_el_quinto_intento_fallido_ya_responde_429(client, operador):
    # Scenario: El sexto intento responde 429 (revisión de HB-08, hallazgo 7): el quinto
    # intento fallido ya responde 429
    # De regresión: nace en verde, porque axes bloquea al llegar a AXES_FAILURE_LIMIT. Protege
    # que el aviso llegue en el mismo intento que bloquea, y no uno después
    for _ in range(settings.AXES_FAILURE_LIMIT - 1):
        # Control: los 4 primeros fallos solo muestran el error del formulario
        assert entrar(client, "prueba.operador", CLAVE_INCORRECTA).status_code == 200
    respuesta = entrar(client, "prueba.operador", CLAVE_INCORRECTA)
    assert respuesta.status_code == 429
    assert "registration/bloqueado.html" in plantillas(respuesta)


def test_el_bloqueo_sigue_antes_de_los_15_minutos(client, operador):
    # Scenario: El bloqueo sigue antes de los 15 minutos (2.ª revisión de HB-08, hallazgo 5)
    # De regresión: nace en verde, porque AXES_COOLOFF_TIME es de 15 minutos. Detecta un
    # bloqueo más corto (por ejemplo, de 10 minutos), que dejaría entrar a los 14; con el test
    # de los 16 minutos, acota el fin del bloqueo entre los 14 y los 16
    fallar(client, "prueba.operador")
    actualizados = AccessAttempt.objects.filter(username="prueba.operador").update(
        attempt_time=timezone.now() - timedelta(minutes=14)
    )
    # Control: había intentos registrados que mover; sin ellos, el 429 no vendría de los 14
    # minutos
    assert actualizados >= 1
    respuesta = entrar(client, "prueba.operador", CLAVE)
    assert respuesta.status_code == 429
    assert "registration/bloqueado.html" in plantillas(respuesta)
    assert "_auth_user_id" not in client.session


def test_cada_intento_durante_el_bloqueo_lo_reinicia(client, operador):
    # Scenario: Cada intento durante el bloqueo lo reinicia (2.ª revisión de HB-08, hallazgo 5)
    # De regresión: nace en verde, porque axes renueva attempt_time en cada intento durante el
    # bloqueo (AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT, True por defecto). Detecta que
    # deje de hacerlo: el intento a hace 14 minutos seguiría ahí y el bloqueo terminaría 1
    # minuto después, y el mensaje de bloqueado.html ("cada intento reinicia la espera") mentiría
    fallar(client, "prueba.operador")
    actualizados = AccessAttempt.objects.filter(username="prueba.operador").update(
        attempt_time=timezone.now() - timedelta(minutes=14)
    )
    # Control: había intentos registrados que mover
    assert actualizados >= 1
    respuesta = entrar(client, "prueba.operador", CLAVE_INCORRECTA)
    assert respuesta.status_code == 429
    intentos = list(
        AccessAttempt.objects.filter(username="prueba.operador").values_list(
            "attempt_time", "failures_since_start"
        )
    )
    # Control: el usuario sigue teniendo intentos registrados (axes no los borró)
    assert intentos
    # La cuenta de los 15 minutos empieza de nuevo: ningún intento quedó a hace 14 minutos
    ahora = timezone.now()
    for momento, _ in intentos:
        assert abs((ahora - momento).total_seconds()) < 60, momento
    # Y siguen contando los fallos: el bloqueo no se levantó al reiniciar la espera
    assert sum(fallos for _, fallos in intentos) >= settings.AXES_FAILURE_LIMIT


def test_el_mensaje_de_bloqueo_pide_esperar_sin_reintentar(client, operador):
    # Scenario: Mensaje de bloqueo (revisión de HB-08, hallazgo 6; 2.ª revisión de HB-08,
    # hallazgo 5)
    fallar(client, "prueba.operador")
    respuesta = entrar(client, "prueba.operador", CLAVE)
    assert respuesta.status_code == 429
    html = texto(respuesta)
    assert (
        "Demasiados intentos fallidos. La cuenta queda bloqueada 15 minutos: espera sin volver "
        "a intentarlo, porque cada intento reinicia la espera. Si olvidaste tu contraseña, pide "
        "al Administrador que te asigne una nueva." in html
    )
    # Ya no pide al Administrador que "restablezca" la cuenta
    assert "restablezca" not in html
    # Ni invita a volver a intentarlo, que reiniciaría el bloqueo
    assert "y vuelve a intentarlo" not in html
