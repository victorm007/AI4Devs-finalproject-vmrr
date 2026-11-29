"""FiltroExistenciasForm: los filtros de la consulta de Existencias, por GET (TK-03).

Capa de servicio y base de datos (sin HTTP), contra PostgreSQL real y sobre el dataset mock.
Corren como app_user (como_app_user), salvo el de los residentes egresados o fallecidos: su
cambio de estado es un dato de partida, no una regla de este ticket, y se hace como app_owner
con el ORM antes de construir el formulario.

Los nombres de los campos son los argumentos de buscar_existencias, así que la vista (y TK-05)
llaman a buscar_existencias(**form.cleaned_data) sin traducir nada (design, Goals).

Rojo esperado: apps.inventario.forms no existe, así que falla la importación del módulo
(ModuleNotFoundError) y ningún test llega a correr.

Ajustes de la revisión de TK-03 (tk-03-ajustes-revision, M1):
test_homonimos_en_la_lista_de_entidades registra "Ana Ruiz Mora" antes que "Ana Ruiz López".
Rojo esperado: la lista las ordena solo por primer apellido y primer nombre, así que Mora (id
menor) aparece antes que López.
"""

from datetime import date

import pytest
from django.conf import settings

from apps.catalogo.models import PrincipioActivo
from apps.entidades.models import Residente
from apps.entidades.services import registrar_residente
from apps.inventario.forms import FiltroExistenciasForm
from apps.inventario.selectors import buscar_existencias

pytestmark = pytest.mark.django_db

CAMPOS = {"q", "entidad", "principio_activo", "incluir_sin_saldo", "medicamento"}
MENSAJE_CORTO = "Escribe al menos 3 caracteres."


def opciones(formulario, campo):
    """Los textos de las opciones de una lista, en el orden en que se muestran."""
    return [texto for _, texto in formulario.fields[campo].choices]


def test_campos_y_etiquetas(como_app_user):
    # Requirement: Formulario de filtros de Existencias ("Buscar", "Residente u Hogar",
    # "Principio activo" e "Incluir sin saldo", cada uno con su <label>)
    formulario = FiltroExistenciasForm()
    assert set(formulario.fields) == CAMPOS
    assert formulario.fields["q"].label == "Buscar"
    assert formulario.fields["entidad"].label == "Residente u Hogar"
    assert formulario.fields["principio_activo"].label == "Principio activo"
    assert formulario.fields["incluir_sin_saldo"].label == "Incluir sin saldo"
    # El Medicamento llega del enlace de cada renglón, no de una lista
    assert formulario.fields["medicamento"].widget.is_hidden
    # Ninguno es obligatorio: la consulta sin filtros es válida
    assert not any(campo.required for campo in formulario.fields.values())
    # El orden de los campos es el del recorrido con el teclado
    assert list(formulario.fields)[:4] == ["q", "entidad", "principio_activo", "incluir_sin_saldo"]


def test_orden_de_la_lista_de_entidades(como_app_user):
    # Scenario: Orden de la lista de entidades (TK-03, descripción técnica 2)
    assert opciones(FiltroExistenciasForm(), "entidad") == [
        "Todos",
        settings.HOGAR_NOMBRE,  # "Hogar Gerontológico Demo" por defecto
        "María Guadalupe Hernández López",
        "José Luis Ramírez Ortega",
        "Carmen Torres Vega",
    ]


def test_homonimos_en_la_lista_de_entidades(como_app_user):
    # Scenario: Homónimos en la lista de entidades (revisión de TK-03, M1)
    # Mora se registra primero: sin el desempate por segundo apellido, el orden por id la
    # pondría antes que López
    registradas = [
        registrar_residente(
            Residente(
                primer_nombre="Ana",
                primer_apellido="Ruiz",
                segundo_apellido=segundo_apellido,
                fecha_nacimiento=date(1940, 1, 1),
                fecha_ingreso=date(2026, 1, 1),
            )
        )
        for segundo_apellido in ("Mora", "López")
    ]
    # Control: Mora tiene el id menor
    assert registradas[0].pk < registradas[1].pk
    assert opciones(FiltroExistenciasForm(), "entidad") == [
        "Todos",
        settings.HOGAR_NOMBRE,
        "María Guadalupe Hernández López",
        "José Luis Ramírez Ortega",
        "Ana Ruiz López",
        "Ana Ruiz Mora",
        "Carmen Torres Vega",
    ]


def test_lista_de_principios_activos_empieza_con_todos(como_app_user):
    # Requirement: Formulario de filtros de Existencias ("Principio activo" con "Todos")
    textos = opciones(FiltroExistenciasForm(), "principio_activo")
    assert textos[0] == "Todos"
    # Control: los principios activos del catálogo están en la lista
    assert "Losartán" in textos and "Ácido acetilsalicílico" in textos


@pytest.mark.parametrize(
    ("estado", "marca"), [("EGRESADO", "egresado"), ("FALLECIDO", "fallecido")]
)
def test_residentes_egresados_o_fallecidos_marcados(demo, estado, marca):
    # Scenario: Residentes egresados o fallecidos marcados (TK-03, descripción técnica 2)
    # Dato de partida como app_owner: María deja de estar activa
    actualizados = Residente.objects.filter(pk=101).update(
        estado=estado, fecha_baja=date(2026, 10, 31)
    )
    assert actualizados == 1
    textos = opciones(FiltroExistenciasForm(), "entidad")
    # Sigue en la lista, marcada, porque puede tener sobrantes
    assert f"María Guadalupe Hernández López ({marca})" in textos
    assert "María Guadalupe Hernández López" not in textos
    # Los activos, solo con su nombre
    assert "José Luis Ramírez Ortega" in textos
    assert "Carmen Torres Vega" in textos
    assert settings.HOGAR_NOMBRE in textos


@pytest.mark.parametrize("q", ["l", "lo", "  lo  "])
def test_busqueda_demasiado_corta_es_invalida(como_app_user, q):
    # Scenario: Búsqueda demasiado corta (HU-02; TK-03, criterio 5)
    formulario = FiltroExistenciasForm({"q": q})
    assert not formulario.is_valid()
    assert formulario.errors["q"] == [MENSAJE_CORTO]


def test_busqueda_de_mas_de_100_caracteres_es_invalida(como_app_user):
    # Requirement: Búsqueda demasiado corta (un texto de más de 100 caracteres se rechaza igual)
    # Control: 100 caracteres todavía son válidos
    assert FiltroExistenciasForm({"q": "a" * 100}).is_valid()
    formulario = FiltroExistenciasForm({"q": "a" * 101})
    assert not formulario.is_valid()
    assert "q" in formulario.errors


def test_busqueda_solo_con_espacios_es_una_busqueda_vacia(como_app_user):
    # Requirement: Búsqueda de Existencias (el texto se recorta; vacío no filtra)
    formulario = FiltroExistenciasForm({"q": "   "})
    assert formulario.is_valid(), formulario.errors
    assert formulario.cleaned_data["q"] == ""


@pytest.mark.parametrize("campo", ["entidad", "principio_activo", "medicamento"])
def test_filtros_inexistentes_son_invalidos(como_app_user, campo):
    # Scenario: Filtros inválidos no consultan (TK-03, descripción técnica 2)
    formulario = FiltroExistenciasForm({campo: "999999"})
    assert not formulario.is_valid()
    assert campo in formulario.errors


def test_los_campos_son_los_argumentos_del_selector(como_app_user):
    # Requirement: Filtros combinados de Existencias (el formulario alimenta al selector tal cual)
    demo = como_app_user
    losartan = PrincipioActivo.objects.get(nombre="Losartán")
    formulario = FiltroExistenciasForm(
        {"entidad": str(demo.jose.pk), "principio_activo": str(losartan.pk), "q": "cozaar"}
    )
    assert formulario.is_valid(), formulario.errors
    assert set(formulario.cleaned_data) == CAMPOS
    resultado = [
        (e.entidad_id, e.medicamento.nombre_comercial, e.saldo)
        for e in buscar_existencias(**formulario.cleaned_data)
    ]
    assert resultado == [(demo.jose.pk, "Cozaar", 32)]


def test_el_formulario_vacio_busca_todo_lo_que_tiene_saldo(como_app_user):
    # Requirement: Búsqueda de Existencias (sin filtros, los saldos mayores a 0)
    formulario = FiltroExistenciasForm({})
    assert formulario.is_valid(), formulario.errors
    assert len(buscar_existencias(**formulario.cleaned_data)) == 12
    # Con "Incluir sin saldo" marcado, las 13 del mock (Tempra tiene saldo 0)
    marcado = FiltroExistenciasForm({"incluir_sin_saldo": "on"})
    assert marcado.is_valid(), marcado.errors
    assert marcado.cleaned_data["incluir_sin_saldo"] is True
    assert len(buscar_existencias(**marcado.cleaned_data)) == 13


def test_filtro_por_medicamento_desde_el_campo_oculto(como_app_user):
    # Scenario: Filtro por Medicamento (TK-03, descripción técnica 2)
    demo = como_app_user
    formulario = FiltroExistenciasForm({"medicamento": str(demo.med["Losartán"].pk)})
    assert formulario.is_valid(), formulario.errors
    assert formulario.cleaned_data["medicamento"] == demo.med["Losartán"]
    resultado = [(e.entidad_id, e.saldo) for e in buscar_existencias(**formulario.cleaned_data)]
    assert resultado == [(demo.hogar.pk, 20), (demo.jose.pk, 10)]
