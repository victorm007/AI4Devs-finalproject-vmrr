"""Fixtures de cliente de las pantallas del conteo (TK-07).

Solo usan los compartidos de app/conftest.py (como_app_user, que devuelve demo), sin
modificarlos: así test_views_lista.py y test_views_conteo.py no repiten el inicio de sesión.
"""

import pytest

from apps.accounts.models import Usuario


@pytest.fixture
def operador(client, como_app_user):
    """operador.demo (Lectura y escritura) con sesión, y la base como app_user."""
    client.force_login(como_app_user.operador)
    return client


@pytest.fixture
def consulta(client, como_app_user):
    """consulta.demo (Solo lectura) con sesión, y la base como app_user."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client
