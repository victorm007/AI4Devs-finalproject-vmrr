"""Formularios de las pantallas del conteo: solo validan el formato (TK-07, parte 2).

Capa de servicio, sin HTTP: los formularios de apps.conteos.forms (punto de integración 12) se
llaman como los argumentos del servicio de TK-06 y no aplican sus reglas (ADR-0005, ADR-0011): el
período al revés o el conteo en proceso los rechaza el servicio, y la pantalla pone su error en
el campo. Los que leen la base usan el mock como app_user (como_app_user).

Cubre los Scenarios del delta
openspec/changes/archive/2026-12-01-tk-07-pantallas-conteo-captura/specs/conteos:
- "Cantidad contada inválida" y "Formato estricto de la cantidad contada": CantidadContadaField
  acepta el 0 y las medias, y rechaza los negativos (MENSAJE_NEGATIVA) y lo que Decimal sí acepta
  pero no es una cantidad escrita a mano (MENSAJE_FORMATO: "1_0", "1e2", dígitos de otros
  alfabetos, más de 2 decimales, espacios dentro, más de 8 cifras enteras).
- "Fechas y nota del conteo": IniciarConteoForm exige las 2 fechas, rechaza "2026-02-30", y la
  nota es de hasta 1000 caracteres y sin carácter nulo.
- "Contar a un residente egresado": la lista de Entidades incluye a los egresados, marcados.
- "Solo se ofrece lo que no está en el conteo": medicamentos_para_agregar y
  AgregarMedicamentoForm.
- "Captura a ciegas al salir del campo": CapturaForm con un id por renglón (id_del_renglon), y
  el error enlazado al campo con aria-describedby.

Datos del mock (sección 3.4): el conteo 2 del Hogar tiene capturados Paracetamol (6), Omeprazol
(5) y Aspirina Protect (10), y pendientes Losartán (2) y Tempra (7). Quetiapina (12) no tiene
Existencias, así que se puede dar de baja del catálogo (tg_medicamento_baja).

Rojo esperado: apps.conteos.forms no tiene CantidadContadaField ni los demás nombres, así que
falla la importación del módulo (ImportError) y ningún test llega a correr.
"""

import re
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.conteos.forms import (
    MENSAJE_FORMATO,
    MENSAJE_NEGATIVA,
    AgregarMedicamentoForm,
    CantidadContadaField,
    CapturaForm,
    IniciarConteoForm,
    medicamentos_para_agregar,
)
from apps.conteos.models import ConteoFisico
from pruebas import ejecutar_sql

OCTUBRE = {"periodo_inicio": "2026-10-01", "periodo_fin": "2026-10-31"}
JOSE_EGRESADO = "José Luis Ramírez Ortega (egresado)"


def iniciar(**datos) -> IniciarConteoForm:
    """IniciarConteoForm con Carmen (103) y octubre de 2026, salvo lo que se cambie."""
    return IniciarConteoForm(data={"entidad": "103", **OCTUBRE, **datos})


# ---------------------------------------------------------------------------------------------
# La cantidad contada
# ---------------------------------------------------------------------------------------------


def test_los_mensajes_de_la_cantidad():
    # Requirement: Captura a ciegas al salir del campo (los 2 mensajes, completos)
    assert MENSAJE_NEGATIVA == "La cantidad debe ser 0 o mayor."
    assert MENSAJE_FORMATO == (
        "Escribe la cantidad con números y máximo 2 decimales (por ejemplo, 0.5)."
    )


@pytest.mark.parametrize(
    ("escrito", "esperado"),
    [
        ("0", Decimal("0")),
        ("0.5", Decimal("0.5")),
        ("20", Decimal("20")),
        (" 58 ", Decimal("58")),
    ],
    ids=["0", "0.5", "20", "con-espacios-alrededor"],
)
def test_cantidad_contada_acepta_el_0_y_medias(escrito, esperado):
    # Scenario: Cantidad contada inválida (HU-03): 0.5 y 0 sí se aceptan
    limpio = CantidadContadaField().clean(escrito)
    assert limpio == esperado
    assert isinstance(limpio, Decimal)


@pytest.mark.parametrize("escrito", ["-1", "-0.5"])
def test_cantidad_contada_negativa(escrito):
    # Scenario: Cantidad contada inválida (HU-03)
    with pytest.raises(ValidationError) as error:
        CantidadContadaField().clean(escrito)
    assert error.value.messages == ["La cantidad debe ser 0 o mayor."]


@pytest.mark.parametrize(
    "escrito",
    ["1_0", "١٠", "1e2", "1.234", "abc", "5 5", "123456789"],
    ids=["guion-bajo", "arabigos", "exponente", "3-decimales", "letras", "espacio", "9-cifras"],
)
def test_cantidad_contada_rechaza_lo_que_decimal_acepta(escrito):
    # Scenario: Formato estricto de la cantidad contada (TK-07, pendiente 8 de la guía)
    with pytest.raises(ValidationError) as error:
        CantidadContadaField().clean(escrito)
    assert error.value.messages == [
        "Escribe la cantidad con números y máximo 2 decimales (por ejemplo, 0.5)."
    ]


# ---------------------------------------------------------------------------------------------
# Iniciar un conteo
# ---------------------------------------------------------------------------------------------


def test_iniciar_sin_fechas_o_con_fecha_invalida(como_app_user):
    # Scenario: Fechas y nota del conteo (TK-07, pendiente 11 de la guía)
    # Control: con las 2 fechas, el formulario es válido y las da como date
    valido = iniciar()
    assert valido.is_valid(), valido.errors
    assert valido.cleaned_data["periodo_inicio"] == date(2026, 10, 1)
    assert valido.cleaned_data["periodo_fin"] == date(2026, 10, 31)
    assert valido.cleaned_data["entidad"].pk == 103

    sin_fechas = IniciarConteoForm(data={"entidad": "103"})
    assert not sin_fechas.is_valid()
    assert {"periodo_inicio", "periodo_fin"} <= set(sin_fechas.errors), sin_fechas.errors

    for campo in ("periodo_inicio", "periodo_fin"):
        sin_una = iniciar(**{campo: ""})
        assert not sin_una.is_valid(), campo
        assert campo in sin_una.errors, (campo, sin_una.errors)
        # El 30 de febrero no existe: lo rechaza el formulario, no el servicio
        invalida = iniciar(**{campo: "2026-02-30"})
        assert not invalida.is_valid(), campo
        assert campo in invalida.errors, (campo, invalida.errors)


def test_iniciar_lista_tambien_egresados(como_app_user):
    # Scenario: Contar a un residente egresado (HU-03): en la lista de Entidades, marcado
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 102",
        rol="app_owner",
    )
    etiquetas = {
        str(valor): str(etiqueta)
        for valor, etiqueta in IniciarConteoForm().fields["entidad"].choices
        if str(valor)
    }
    assert etiquetas.get("102") == JOSE_EGRESADO, etiquetas
    # El Hogar y los residentes activos también están, sin la marca
    assert {"1", "101", "103"} <= set(etiquetas), etiquetas
    assert etiquetas["101"] == "María Guadalupe Hernández López"
    assert etiquetas["103"] == "Carmen Torres Vega"
    assert [e for e in etiquetas.values() if "(egresado)" in e] == [JOSE_EGRESADO]
    # Y se puede elegir: el formulario lo acepta
    elegido = iniciar(entidad="102")
    assert elegido.is_valid(), elegido.errors


def test_nota_del_conteo_hasta_1000_y_sin_nulos(como_app_user):
    # Scenario: Fechas y nota del conteo (TK-07, pendiente 11 de la guía)
    con_1000 = iniciar(nota="n" * 1000)
    assert con_1000.is_valid(), con_1000.errors
    assert con_1000.cleaned_data["nota"] == "n" * 1000
    con_1001 = iniciar(nota="n" * 1001)
    assert not con_1001.is_valid()
    assert set(con_1001.errors) == {"nota"}, con_1001.errors
    con_nulo = iniciar(nota="a\x00b")
    assert not con_nulo.is_valid()
    assert set(con_nulo.errors) == {"nota"}, con_nulo.errors
    # La nota es opcional
    sin_nota = iniciar()
    assert sin_nota.is_valid(), sin_nota.errors


# ---------------------------------------------------------------------------------------------
# Agregar y capturar
# ---------------------------------------------------------------------------------------------


def test_agregar_solo_ofrece_lo_que_no_esta_en_el_conteo(como_app_user):
    # Scenario: Solo se ofrece lo que no está en el conteo (TK-07, descripción técnica 2)
    demo = como_app_user
    quetiapina = demo.med["Quetiapina"]
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE id = %s", [quetiapina.pk], rol="app_owner"
    )
    conteo = ConteoFisico.objects.get(pk=2)
    ofrecidos = {m.nombre_comercial for m in medicamentos_para_agregar(conteo)}
    # Los activos que no son renglones del conteo 2 (ni capturados ni pendientes)
    assert ofrecidos == {
        "Metformina",
        "Cozaar",
        "Hyzaar",
        "Eutirox",
        "Atorvastatina",
        "Donepezilo",
        "Ventolin",
        "Exelon",
        "Hipromelosa",
    }
    for nombre in ("Paracetamol", "Omeprazol", "Aspirina Protect", "Losartán", "Tempra"):
        assert nombre not in ofrecidos, nombre
    assert "Quetiapina" not in ofrecidos  # dada de baja

    # El formulario ofrece lo mismo, y rechaza lo que ya está en el conteo
    formulario = AgregarMedicamentoForm(conteo=conteo)
    en_la_lista = {m.nombre_comercial for m in formulario.fields["medicamento"].queryset}
    assert en_la_lista == ofrecidos
    ventolin = AgregarMedicamentoForm(
        conteo=conteo, data={"medicamento": str(demo.med["Ventolin"].pk), "cantidad_fisica": "2"}
    )
    assert ventolin.is_valid(), ventolin.errors
    assert ventolin.cleaned_data["cantidad_fisica"] == Decimal("2")
    for nombre in ("Paracetamol", "Losartán", "Quetiapina"):
        repetido = AgregarMedicamentoForm(
            conteo=conteo, data={"medicamento": str(demo.med[nombre].pk), "cantidad_fisica": "1"}
        )
        assert not repetido.is_valid(), nombre
        assert "medicamento" in repetido.errors, (nombre, repetido.errors)


def describe(html: str) -> list[str]:
    """Los ids de aria-describedby del único campo de la cantidad en el HTML."""
    encontrado = re.search(r'aria-describedby="([^"]*)"', html)
    return encontrado.group(1).split() if encontrado else []


def test_captura_con_id_por_renglon(como_app_user):
    # Requirement: Captura a ciegas al salir del campo (un <form> por renglón, con id propios)
    omeprazol = como_app_user.med["Omeprazol"]
    assert CapturaForm.id_del_renglon(omeprazol.pk) == "renglon-5-%s"
    sin_datos = CapturaForm(auto_id="renglon-5-%s")
    campo = str(sin_datos["cantidad_fisica"])
    assert 'id="renglon-5-cantidad_fisica"' in campo, campo
    assert 'name="cantidad_fisica"' in campo, campo
    assert "error-renglon-5-cantidad_fisica" not in campo, campo
    # medicamento va oculto
    assert 'type="hidden"' in str(sin_datos["medicamento"]), str(sin_datos["medicamento"])

    con_error = CapturaForm(
        auto_id="renglon-5-%s", data={"medicamento": str(omeprazol.pk), "cantidad_fisica": "-1"}
    )
    assert not con_error.is_valid()
    assert con_error.errors["cantidad_fisica"] == ["La cantidad debe ser 0 o mayor."]
    campo = str(con_error["cantidad_fisica"])
    assert 'id="renglon-5-cantidad_fisica"' in campo, campo
    assert "error-renglon-5-cantidad_fisica" in describe(campo), campo
    assert 'aria-invalid="true"' in campo, campo

    valido = CapturaForm(
        auto_id="renglon-5-%s", data={"medicamento": str(omeprazol.pk), "cantidad_fisica": "58"}
    )
    assert valido.is_valid(), valido.errors
    assert valido.cleaned_data["cantidad_fisica"] == Decimal("58")
