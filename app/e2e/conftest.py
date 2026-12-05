"""Configuración de las pruebas de extremo a extremo (readme, sección 2.6; TK-03).

El servidor de pruebas (live_server) atiende cada petición en un hilo propio, con su propia
conexión: esas conexiones hacen SET ROLE app_user al abrirse, así las pantallas se prueban con
los privilegios reales de la aplicación. El hilo principal sigue como app_owner, porque carga el
mock (crea una vista temporal y reajusta secuencias) y, al terminar cada test, vacía las tablas
y restaura los datos semilla (serialized_rollback).

Es SET ROLE y no SET LOCAL ROLE: las conexiones del servidor no tienen una transacción
envolvente, y SET LOCAL se perdería al terminar la primera.
"""

import threading

import pytest
from django.db.backends.signals import connection_created


def _como_app_user(sender, connection, **kwargs):
    if threading.current_thread() is not threading.main_thread():
        with connection.cursor() as cursor:
            cursor.execute("SET ROLE app_user")


@pytest.fixture(autouse=True, scope="session")
def servidor_como_app_user():
    connection_created.connect(_como_app_user, dispatch_uid="e2e_como_app_user")
    yield
    connection_created.disconnect(dispatch_uid="e2e_como_app_user")
