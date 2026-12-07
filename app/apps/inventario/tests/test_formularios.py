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

TK-04 (formularios de Movimientos, al final del archivo): CantidadField, etiquetas, motivo
obligatorio con aria-invalid, sin CORRECCION y solo activos, destinos activos, origen con
egresados, Medicamentos activos salvo en la Baja y FiltroHistorialForm. Rojo esperado:
AttributeError en cada test nuevo, porque forms no tiene CantidadField, EntradaForm...; los de
TK-03 siguen en verde (se usan por el módulo, sin importar los nombres).

TK-07, parte 1 (al final del archivo): test_solo_errores_generales, la propiedad
FormularioBootstrap.solo_errores_generales que decide si el aviso general lleva el foco
(Scenario "Errores generales y de campo"). Rojo esperado: AttributeError, porque los formularios
no tienen solo_errores_generales; los demás tests siguen en verde.
"""

from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings
from django.core.exceptions import ValidationError

from apps.catalogo.models import PrincipioActivo
from apps.entidades.models import Residente
from apps.entidades.services import registrar_residente
from apps.inventario import forms as formularios
from apps.inventario.forms import FiltroExistenciasForm
from apps.inventario.selectors import buscar_existencias
from pruebas import ejecutar_sql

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


# ---------------------------------------------------------------------------------------------
# Formularios de Movimientos (TK-04)
#
# CantidadField, EntradaForm, TransferenciaForm, BajaForm, CorreccionForm y FiltroHistorialForm
# validan solo el formato; las reglas de negocio las aplica services.py (design, decisión 2).
# Los cambios de estado de los datos de partida (egresar a José Luis, dar de baja Tempra o un
# motivo) se hacen como app_owner con ejecutar_sql, para que no dependan del privilegio.
#
# Rojo esperado: AttributeError (module 'apps.inventario.forms' has no attribute
# 'CantidadField', 'EntradaForm'...). Se usan por el módulo, sin importar los nombres, para que
# los tests de TK-03 de este archivo sigan en verde durante el rojo.
# ---------------------------------------------------------------------------------------------


def egresar_a_jose_luis():
    """José Luis (102) egresa: fecha_baja es obligatoria fuera de ACTIVO (ck_residente_*)."""
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-20' "
        "WHERE entidad_id = 102",
        rol="app_owner",
    )
    # Control: la preparación sí egresó a José Luis
    assert ejecutar_sql("SELECT estado FROM residente WHERE entidad_id = 102") == [("EGRESADO",)]


def pks(formulario, campo) -> list[int]:
    return list(formulario.fields[campo].queryset.values_list("pk", flat=True))


@pytest.mark.parametrize("texto", ["1_0", "١٠", "-3", "0", "0.00", "1.234", "abc", "1e3", "NaN"])
def test_cantidad_rechaza_lo_que_no_es_una_cantidad(texto):
    # Scenario: Formatos que se rechazan (TK-04, descripción técnica 2; pendiente de TK-02)
    # Decimal acepta "1_0" (10) y los dígitos de otros alfabetos ("١٠" es 10 en árabe)
    campo = formularios.CantidadField()
    with pytest.raises(ValidationError) as error:
        campo.clean(texto)
    assert error.value.messages == [formularios.MENSAJE_CANTIDAD]


def test_el_mensaje_de_la_cantidad():
    # Requirement: Cantidad en dosis con formato estricto (el texto del mensaje)
    assert formularios.MENSAJE_CANTIDAD == (
        "La cantidad debe ser mayor a 0 y tener máximo 2 decimales."
    )


@pytest.mark.parametrize(
    ("texto", "esperado"), [("0.5", "0.5"), (" 30 ", "30"), ("12.25", "12.25")]
)
def test_cantidad_acepta_dosis_con_hasta_2_decimales(texto, esperado):
    # Scenario: Formatos que se aceptan (TK-04, descripción técnica 2)
    valor = formularios.CantidadField().clean(texto)
    assert isinstance(valor, Decimal)
    assert valor == Decimal(esperado)


def test_campos_y_etiquetas_de_los_formularios(como_app_user):
    # Requirement: Formulario de Entrada, de Transferencia y de Baja (los campos, con los nombres
    # de los argumentos del servicio, y sus etiquetas)
    esperado = {
        formularios.EntradaForm: {
            "destino": "Para (residente u Hogar)",
            "medicamento": "Medicamento",
            "cantidad": "Cantidad (dosis)",
            "origen_entrada": "Quién lo entregó",
            "entregado_por": "Nombre de quien lo entregó",
            "nota": "Nota",
        },
        formularios.TransferenciaForm: {
            "origen": "De",
            "destino": "Para",
            "medicamento": "Medicamento",
            "cantidad": "Cantidad (dosis)",
            "nota": "Nota",
        },
        formularios.BajaForm: {
            "origen": "De (residente u Hogar)",
            "medicamento": "Medicamento",
            "cantidad": "Cantidad (dosis)",
            "motivo_baja": "Motivo",
            "nota": "Nota",
        },
        formularios.CorreccionForm: {"nota": "Nota (opcional)"},
    }
    for clase, etiquetas in esperado.items():
        formulario = clase()
        assert list(formulario.fields) == list(etiquetas), clase
        assert {nombre: campo.label for nombre, campo in formulario.fields.items()} == etiquetas
    # La cantidad es un CantidadField en los 3 formularios
    for clase in (formularios.EntradaForm, formularios.TransferenciaForm, formularios.BajaForm):
        assert isinstance(clase().fields["cantidad"], formularios.CantidadField), clase
    # La nota es opcional, también la de la corrección
    assert not formularios.CorreccionForm().fields["nota"].required
    assert formularios.CorreccionForm({}).is_valid()


def test_entrada_valida_da_los_argumentos_del_servicio(como_app_user):
    # Requirement: Formulario de Entrada (el formulario alimenta al servicio tal cual; design,
    # decisión 3)
    demo = como_app_user
    formulario = formularios.EntradaForm(
        data={
            "destino": demo.carmen.pk,
            "medicamento": demo.med["Eutirox"].pk,
            "cantidad": "30",
            "origen_entrada": "FAMILIAR",
            "entregado_por": "Rosa Torres",
        }
    )
    assert formulario.is_valid(), formulario.errors
    datos = formulario.cleaned_data
    assert set(datos) == {
        "destino",
        "medicamento",
        "cantidad",
        "origen_entrada",
        "entregado_por",
        "nota",
    }
    assert datos["destino"].pk == demo.carmen.pk
    assert datos["medicamento"] == demo.med["Eutirox"]
    assert datos["cantidad"] == Decimal("30") and isinstance(datos["cantidad"], Decimal)
    assert datos["origen_entrada"] == "FAMILIAR"
    assert datos["entregado_por"] == "Rosa Torres"


def test_quien_lo_entrego_ofrece_familiar_hogar_u_otro(como_app_user):
    # Requirement: Formulario de Entrada ("Quién lo entregó": Familiar, Hogar u Otro)
    valores = {
        valor for valor, _ in formularios.EntradaForm().fields["origen_entrada"].choices if valor
    }
    assert valores == {"FAMILIAR", "HOGAR", "OTRO"}


def test_nombre_de_quien_lo_entrego_obligatorio_y_de_hasta_150(como_app_user):
    # Requirement: Formulario de Entrada ("Nombre de quien lo entregó", obligatorio, de hasta 150
    # caracteres)
    demo = como_app_user
    datos = {
        "destino": demo.carmen.pk,
        "medicamento": demo.med["Eutirox"].pk,
        "cantidad": "30",
        "origen_entrada": "FAMILIAR",
    }
    # Control: con 150 caracteres el formulario es válido
    assert formularios.EntradaForm(data={**datos, "entregado_por": "a" * 150}).is_valid()
    sin_nombre = formularios.EntradaForm(data=datos)
    assert not sin_nombre.is_valid()
    assert sin_nombre.errors["entregado_por"] == ["Este campo es obligatorio."]
    largo = formularios.EntradaForm(data={**datos, "entregado_por": "a" * 151})
    assert not largo.is_valid()
    assert "entregado_por" in largo.errors


def test_baja_sin_motivo_marca_el_campo(como_app_user):
    # Scenario: Baja sin motivo (HU-01; TK-04, criterio 4)
    demo = como_app_user
    formulario = formularios.BajaForm(
        data={"origen": demo.hogar.pk, "medicamento": demo.med["Paracetamol"].pk, "cantidad": "1"}
    )
    assert not formulario.is_valid()
    assert formulario.errors["motivo_baja"] == ["Este campo es obligatorio."]
    widget = formulario.fields["motivo_baja"].widget
    assert widget.attrs["aria-invalid"] == "true"
    assert "is-invalid" in widget.attrs.get("class", "").split()
    # Control: los campos sin error no se marcan
    assert formulario.fields["cantidad"].widget.attrs.get("aria-invalid") != "true"


def test_baja_no_ofrece_el_motivo_correccion(como_app_user):
    # Scenario: La baja no ofrece el motivo de corrección (TK-04, descripción técnica 2)
    claves = {m.clave for m in formularios.BajaForm().fields["motivo_baja"].queryset}
    assert "CORRECCION" not in claves and "CONSUMO" in claves


def test_baja_solo_ofrece_motivos_activos(como_app_user):
    # Requirement: Formulario de Baja ("Motivo", de los motivos activos)
    # Control: MERMA se ofrece mientras está activo
    assert "MERMA" in {m.clave for m in formularios.BajaForm().fields["motivo_baja"].queryset}
    ejecutar_sql("UPDATE motivo_baja SET activo = false WHERE clave = 'MERMA'", rol="app_owner")
    claves = {m.clave for m in formularios.BajaForm().fields["motivo_baja"].queryset}
    assert "MERMA" not in claves and "CONSUMO" in claves


def test_destino_solo_entidades_activas(como_app_user):
    # Scenario: El destino solo ofrece entidades activas (TK-04, criterio 6)
    demo = como_app_user
    # Control: mientras está activo, José Luis es un destino
    assert demo.jose.pk in pks(formularios.EntradaForm(), "destino")
    egresar_a_jose_luis()
    for clase in (formularios.EntradaForm, formularios.TransferenciaForm):
        destinos = pks(clase(), "destino")
        assert demo.jose.pk not in destinos, clase
        assert demo.hogar.pk in destinos and demo.carmen.pk in destinos, clase


def test_un_residente_egresado_puede_ser_origen(como_app_user):
    # Scenario: Un residente egresado cede sus sobrantes (TK-04, criterio 6)
    # Scenario: Un residente egresado da de baja sus sobrantes (TK-04, criterio 6)
    demo = como_app_user
    egresar_a_jose_luis()
    for clase in (formularios.TransferenciaForm, formularios.BajaForm):
        origenes = pks(clase(), "origen")
        assert demo.jose.pk in origenes, clase
        assert demo.hogar.pk in origenes, clase


def test_lista_de_entidades_con_el_hogar_primero(como_app_user):
    # Requirement: Formulario de Entrada y de Transferencia (design, decisión 2: el Hogar primero
    # y los residentes por apellido, como FiltroExistenciasForm)
    demo = como_app_user
    orden = [demo.hogar.pk, demo.maria.pk, demo.jose.pk, demo.carmen.pk]
    assert pks(formularios.EntradaForm(), "destino") == orden
    assert pks(formularios.TransferenciaForm(), "origen") == orden
    assert pks(formularios.BajaForm(), "origen") == orden


def test_medicamentos_activos_salvo_en_la_baja(como_app_user):
    # Requirement: Formulario de Entrada y de Transferencia ("Medicamento", solo los activos) y
    # de Baja (también los dados de baja del catálogo, para retirar sus sobrantes)
    demo = como_app_user
    tempra = demo.med["Tempra"].pk
    # Control: mientras está activo, Tempra se ofrece en los 3
    assert tempra in pks(formularios.EntradaForm(), "medicamento")
    # tg_medicamento_baja permite la baja lógica porque su saldo es 0
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Tempra'", rol="app_owner"
    )
    assert tempra not in pks(formularios.EntradaForm(), "medicamento")
    assert tempra not in pks(formularios.TransferenciaForm(), "medicamento")
    assert tempra in pks(formularios.BajaForm(), "medicamento")


def test_filtros_del_historial(como_app_user):
    # Requirement: Historial de Movimientos por Entidad (FiltroHistorialForm con la Entidad y el
    # Medicamento)
    demo = como_app_user
    assert set(formularios.FiltroHistorialForm().fields) == {"entidad", "medicamento"}
    formulario = formularios.FiltroHistorialForm(
        {"entidad": str(demo.maria.pk), "medicamento": str(demo.med["Metformina"].pk)}
    )
    assert formulario.is_valid(), formulario.errors
    assert formulario.cleaned_data["entidad"].pk == demo.maria.pk
    assert formulario.cleaned_data["medicamento"] == demo.med["Metformina"]


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión manual de TK-04 (tk-04-ajustes-revision-manual)
#
# La "Nota" de los 4 formularios (EntradaForm, TransferenciaForm, BajaForm y CorreccionForm) es
# opcional y de hasta 1000 caracteres (formularios.LARGO_NOTA), el maxLength del esquema Nota de
# docs/api/openapi.yaml, y su widget lleva maxlength="1000" para que el navegador no deje
# escribir más. No se compara el texto del mensaje de Django, solo que el error está en "nota".
#
# Rojo esperado:
# - test_el_largo_de_la_nota_es_el_del_contrato: AttributeError (module 'apps.inventario.forms'
#   has no attribute 'LARGO_NOTA').
# - test_nota_de_hasta_1000_caracteres (4 casos): la nota de 1001 caracteres es válida, así que
#   falla "assert not formulario.is_valid()" (el control de 1000 caracteres pasa).
# - test_el_widget_de_la_nota_lleva_maxlength (4 casos): el <textarea> no lleva maxlength.
# ---------------------------------------------------------------------------------------------

FORMULARIOS_CON_NOTA = ["entrada", "transferencia", "baja", "correccion"]


def formulario_con_nota(demo, nombre, nota=None):
    """El formulario, válido salvo quizá la nota (sin datos si nota es None)."""
    clase = {
        "entrada": formularios.EntradaForm,
        "transferencia": formularios.TransferenciaForm,
        "baja": formularios.BajaForm,
        "correccion": formularios.CorreccionForm,
    }[nombre]
    if nota is None:
        return clase()
    datos = {
        "entrada": {
            "destino": demo.carmen.pk,
            "medicamento": demo.med["Eutirox"].pk,
            "cantidad": "30",
            "origen_entrada": "FAMILIAR",
            "entregado_por": "Rosa Torres",
        },
        "transferencia": {
            "origen": demo.hogar.pk,
            "destino": demo.carmen.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "10",
        },
        "baja": {
            "origen": demo.hogar.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "1",
            "motivo_baja": demo.motivo["CONSUMO"].pk,
        },
        "correccion": {},
    }[nombre]
    return clase(data={**datos, "nota": nota})


def test_el_largo_de_la_nota_es_el_del_contrato():
    # Requirement: Nota de los Movimientos de hasta 1000 caracteres (el maxLength del esquema
    # Nota de docs/api/openapi.yaml; design, decisión 1)
    assert formularios.LARGO_NOTA == 1000


@pytest.mark.parametrize("nombre", FORMULARIOS_CON_NOTA)
def test_nota_de_hasta_1000_caracteres(como_app_user, nombre):
    # Scenario: Una nota de 1000 caracteres se acepta (ajustes de la revisión manual de TK-04)
    # Scenario: Una nota de 1001 caracteres se rechaza (ajustes de la revisión manual de TK-04)
    demo = como_app_user
    # Control: con 1000 caracteres el formulario es válido y conserva la nota completa
    aceptado = formulario_con_nota(demo, nombre, "n" * 1000)
    assert aceptado.is_valid(), (nombre, aceptado.errors)
    assert aceptado.cleaned_data["nota"] == "n" * 1000
    formulario = formulario_con_nota(demo, nombre, "n" * 1001)
    assert not formulario.is_valid(), nombre
    # Solo la nota tiene error: los demás campos son los del control
    assert set(formulario.errors) == {"nota"}, (nombre, formulario.errors)


@pytest.mark.parametrize("nombre", FORMULARIOS_CON_NOTA)
def test_el_widget_de_la_nota_lleva_maxlength(como_app_user, nombre):
    # Scenario: El campo no deja escribir más de 1000 caracteres (ajustes de la revisión manual
    # de TK-04)
    formulario = formulario_con_nota(como_app_user, nombre)
    html = str(formulario["nota"])
    # Control: es el campo de la nota
    assert 'name="nota"' in html, html
    assert 'maxlength="1000"' in html, (nombre, html)
    # La nota sigue siendo opcional
    assert not formulario.fields["nota"].required, nombre


# ---------------------------------------------------------------------------------------------
# Ajustes de la revisión adversarial de TK-04 (tk-04-ajustes-revision)
#
# M1: "Quién lo entregó" (origen_entrada) empieza con la opción vacía ("", "---------") y sigue
# siendo obligatorio. M3: la nota es un formularios.NotaField que cambia "\r\n" (y "\r" suelto)
# por "\n" antes de medir el largo, así que cada salto cuenta como 1 carácter, igual que el
# maxlength del navegador. M7: tras is_valid(), cada campo con error lleva
# aria-describedby="error-<campo>", y solo el primero (en el orden de los campos) autofocus.
#
# Rojo esperado:
# - test_origen_entrada_empieza_sin_opcion_elegida: la primera opción es "FAMILIAR", no "".
# - test_origen_entrada_vacio_es_obligatorio (2 casos): según tasks.md (1.2), hoy la Entrada
#   sin origen se guarda, así que el formulario no marca origen_entrada. Si el campo ya fuera
#   obligatorio, estos 2 casos nacen en verde (regresión de "obligatorio"); el rojo de M1 lo
#   da entonces el test anterior.
# - test_la_nota_es_un_nota_field (4 casos): AttributeError (module 'apps.inventario.forms'
#   has no attribute 'NotaField').
# - test_nota_de_1000_caracteres_con_saltos_crlf (4 casos): la nota llega con 1009 caracteres
#   ("\r\n" cuenta 2), así que el formulario no es válido.
# - test_retorno_de_carro_suelto_se_guarda_como_salto: el "\r" se conserva.
# - test_errores_con_aria_describedby_y_foco_en_el_primero: el widget no lleva
#   aria-describedby ni autofocus.
#
# Regresión (nacen en verde):
# - test_nota_de_1001_caracteres_con_saltos_se_rechaza: hoy la nota mide 1010 y se rechaza;
#   fija que contar el salto como 1 no quite el límite (su control positivo es
#   test_nota_de_1000_caracteres_con_saltos_crlf, que hoy falla).
#
# Las notas con saltos no empiezan ni terminan en un salto ni en un espacio: el campo recorta
# los extremos como cualquier CharField, y services._limpiar_nota también (strip()), así que
# ningún test depende de que se conserve un salto final.
# ---------------------------------------------------------------------------------------------

# 1000 caracteres contando cada salto como 1 (100 + 9 * 100); 1009 al enviarse con "\r\n"
NOTA_CRLF_1000 = "a" * 100 + ("\r\n" + "a" * 99) * 9
NOTA_LF_1000 = "a" * 100 + ("\n" + "a" * 99) * 9


def test_origen_entrada_empieza_sin_opcion_elegida(como_app_user):
    # Scenario: Entrada sin origen (revisión adversarial de TK-04, M1): sin opción elegida
    opciones_origen = list(formularios.EntradaForm().fields["origen_entrada"].choices)
    assert opciones_origen[0][0] == "", opciones_origen
    # Control: después de la vacía, Familiar, Hogar y Otro, y nada más
    assert len(opciones_origen) == 4, opciones_origen
    assert {valor for valor, _ in opciones_origen[1:]} == {"FAMILIAR", "HOGAR", "OTRO"}
    # Sigue siendo obligatorio y sin valor inicial
    campo = formularios.EntradaForm().fields["origen_entrada"]
    assert campo.required
    assert formularios.EntradaForm()["origen_entrada"].value() in (None, "")


@pytest.mark.parametrize("origen", [None, ""], ids=["sin-campo", "vacio"])
def test_origen_entrada_vacio_es_obligatorio(como_app_user, origen):
    # Scenario: Entrada sin origen (revisión adversarial de TK-04, M1): si guardo sin elegirla,
    # "Este campo es obligatorio."
    demo = como_app_user
    datos = {
        "destino": demo.carmen.pk,
        "medicamento": demo.med["Eutirox"].pk,
        "cantidad": "30",
        "entregado_por": "Rosa Torres",
    }
    # Control: con el origen elegido, el mismo formulario es válido
    assert formularios.EntradaForm(data={**datos, "origen_entrada": "FAMILIAR"}).is_valid()
    if origen is not None:
        datos["origen_entrada"] = origen
    formulario = formularios.EntradaForm(data=datos)
    assert not formulario.is_valid()
    assert formulario.errors["origen_entrada"] == ["Este campo es obligatorio."]
    # Solo ese campo tiene error
    assert set(formulario.errors) == {"origen_entrada"}, formulario.errors


@pytest.mark.parametrize("nombre", FORMULARIOS_CON_NOTA)
def test_la_nota_es_un_nota_field(como_app_user, nombre):
    # Requirement: Saltos de línea en la nota (design, decisión 3: NotaField en los 4
    # formularios, por campo_nota())
    formulario = formulario_con_nota(como_app_user, nombre)
    assert isinstance(formulario.fields["nota"], formularios.NotaField), nombre
    # Sigue siendo opcional y de hasta 1000
    assert not formulario.fields["nota"].required, nombre
    assert 'maxlength="1000"' in str(formulario["nota"]), nombre


@pytest.mark.parametrize("nombre", FORMULARIOS_CON_NOTA)
def test_nota_de_1000_caracteres_con_saltos_crlf(como_app_user, nombre):
    # Scenario: Nota de 1000 caracteres con saltos de línea (revisión adversarial de TK-04, M3)
    # Control: así llega del navegador, con 1009 caracteres, y son 1000 contando cada salto 1;
    # sin saltos ni espacios en los extremos, que el recorte quitaría
    assert len(NOTA_CRLF_1000) == 1009
    assert len(NOTA_CRLF_1000.replace("\r\n", "\n")) == 1000
    assert NOTA_CRLF_1000 == NOTA_CRLF_1000.strip()
    formulario = formulario_con_nota(como_app_user, nombre, NOTA_CRLF_1000)
    assert formulario.is_valid(), (nombre, formulario.errors)
    nota = formulario.cleaned_data["nota"]
    assert "\r" not in nota, nombre
    assert len(nota) == 1000, (nombre, len(nota))
    assert nota == NOTA_LF_1000, nombre


@pytest.mark.parametrize("nombre", FORMULARIOS_CON_NOTA)
def test_nota_de_1001_caracteres_con_saltos_se_rechaza(como_app_user, nombre):
    # Requirement: Saltos de línea en la nota (el límite de 1000 sigue, contando cada salto 1)
    formulario = formulario_con_nota(como_app_user, nombre, NOTA_CRLF_1000 + "a")
    assert not formulario.is_valid(), nombre
    assert set(formulario.errors) == {"nota"}, (nombre, formulario.errors)


def test_retorno_de_carro_suelto_se_guarda_como_salto(como_app_user):
    # Requirement: Saltos de línea en la nota (design, decisión 3: también el "\r" suelto)
    formulario = formulario_con_nota(como_app_user, "baja", "uno\rdos\r\ntres")
    assert formulario.is_valid(), formulario.errors
    assert formulario.cleaned_data["nota"] == "uno\ndos\ntres"


def test_errores_con_aria_describedby_y_foco_en_el_primero(como_app_user):
    # Scenario: El error se anuncia y el foco va al campo (revisión adversarial de TK-04, M7)
    demo = como_app_user
    formulario = formularios.BajaForm(
        data={
            "origen": demo.hogar.pk,
            "medicamento": demo.med["Paracetamol"].pk,
            "cantidad": "abc",
        }
    )
    assert not formulario.is_valid()
    # Control: los 2 errores, en cantidad y en motivo_baja
    assert set(formulario.errors) == {"cantidad", "motivo_baja"}, formulario.errors
    cantidad = formulario.fields["cantidad"].widget.attrs
    assert cantidad.get("aria-describedby") == "error-cantidad", cantidad
    assert cantidad.get("autofocus"), cantidad
    motivo = formulario.fields["motivo_baja"].widget.attrs
    assert motivo.get("aria-describedby") == "error-motivo_baja", motivo
    assert not motivo.get("autofocus"), motivo
    # Los campos sin error no llevan ninguno de los 2
    for campo in ("origen", "medicamento", "nota"):
        atributos = formulario.fields[campo].widget.attrs
        assert "aria-describedby" not in atributos, (campo, atributos)
        assert not atributos.get("autofocus"), (campo, atributos)
    # Y así se dibuja el control
    html = str(formulario["cantidad"])
    assert 'aria-describedby="error-cantidad"' in html, html
    assert "autofocus" in html, html
    assert "autofocus" not in str(formulario["motivo_baja"])


# ---------------------------------------------------------------------------------------------
# El foco del error general (TK-07, parte 1; pendiente 3 de TK-04)
#
# FormularioBootstrap.solo_errores_generales es una propiedad booleana: True si el formulario
# tiene errores y todos son generales (NON_FIELD_ERRORS, sin campo). Las plantillas de TK-04
# (_movimiento_form.html y _correccion_form.html) la usan para poner autofocus en el aviso
# general solo cuando no hay ningún campo con error, que entonces se lleva el foco (Scenario
# "Errores generales y de campo" del delta tk-07-pantallas-conteo-lectura/specs/inventario).
#
# Rojo esperado: AttributeError ('CorreccionForm' / 'BajaForm' object has no attribute
# 'solo_errores_generales').
# ---------------------------------------------------------------------------------------------


def test_solo_errores_generales(como_app_user):
    # Scenario: Errores generales y de campo (TK-07, descripción técnica 6)
    demo = como_app_user
    sin_errores = formularios.CorreccionForm({})
    # Control: los formularios de TK-04 son FormularioBootstrap, y este es válido
    assert isinstance(sin_errores, formularios.FormularioBootstrap)
    assert sin_errores.is_valid(), sin_errores.errors
    assert sin_errores.solo_errores_generales is False

    # Solo un error general (así pone la vista la excepción del servicio sin campo)
    general = formularios.CorreccionForm({})
    assert general.is_valid()
    general.add_error(None, "Existencia insuficiente: hay 0 dosis disponibles.")
    assert general.non_field_errors()  # control: el error quedó como general
    assert general.solo_errores_generales is True

    # Solo un error de campo: el foco va al campo, no al aviso
    de_campo = formularios.BajaForm(
        data={"origen": demo.hogar.pk, "medicamento": demo.med["Paracetamol"].pk, "cantidad": "1"}
    )
    assert isinstance(de_campo, formularios.FormularioBootstrap)
    assert not de_campo.is_valid()
    assert set(de_campo.errors) == {"motivo_baja"}  # control
    assert de_campo.solo_errores_generales is False

    # Un error general y uno de campo a la vez: tampoco
    los_dos = formularios.BajaForm(
        data={"origen": demo.hogar.pk, "medicamento": demo.med["Paracetamol"].pk, "cantidad": "1"}
    )
    assert not los_dos.is_valid()
    los_dos.add_error(None, "Existencia insuficiente: hay 0 dosis disponibles.")
    assert los_dos.non_field_errors() and "motivo_baja" in los_dos.errors  # control
    assert los_dos.solo_errores_generales is False
