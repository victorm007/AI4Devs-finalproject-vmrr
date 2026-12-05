"""Lecturas de las Entidades (TK-09), con el mock y como app_user.

Rojo esperado: ModuleNotFoundError (No module named 'apps.entidades.selectors') al recolectar.
"""

import pytest

from apps.entidades.selectors import hogar

pytestmark = pytest.mark.django_db


def test_hogar(como_app_user, django_assert_num_queries):
    with django_assert_num_queries(1):
        entidad = hogar()
    assert entidad == como_app_user.hogar
    assert entidad.tipo == "HOGAR"
