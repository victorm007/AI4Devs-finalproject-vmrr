"""Permisos de los grupos sobre los conteos físicos (readme, sección 5, HU-03; TK-06).

Los grupos nacen en accounts/0003_grupos (HB-08), antes que estos modelos. Los 2 grupos ven los
conteos y sus diferencias; solo Lectura y escritura los inicia, captura y cierra (add_ y
change_). Nadie recibe delete_: un conteo cerrado es inmutable y uno en proceso no se borra.
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

SOLO_LECTURA = ["view_conteofisico", "view_detalleconteo"]
LECTURA_ESCRITURA = [
    *SOLO_LECTURA,
    "add_conteofisico",
    "change_conteofisico",
    "add_detalleconteo",
    "change_detalleconteo",
]
GRUPOS = {"Solo lectura": SOLO_LECTURA, "Lectura y escritura": LECTURA_ESCRITURA}


def asignar_permisos(apps, schema_editor):
    # Django crea los permisos al final de migrate; aquí se fuerzan para poder asignarlos
    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, apps=apps, verbosity=0)
        app_config.models_module = None

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for grupo, codigos in GRUPOS.items():
        permisos = Permission.objects.filter(
            content_type__app_label="conteos", codename__in=codigos
        )
        Group.objects.get(name=grupo).permissions.add(*permisos)


def retirar_permisos(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    permisos = Permission.objects.filter(content_type__app_label="conteos")
    for grupo in apps.get_model("auth", "Group").objects.filter(name__in=GRUPOS):
        grupo.permissions.remove(*permisos)


class Migration(migrations.Migration):
    dependencies = [("conteos", "0005_detalle_conteo_bloqueo"), ("accounts", "0003_grupos")]
    operations = [migrations.RunPython(asignar_permisos, retirar_permisos)]
