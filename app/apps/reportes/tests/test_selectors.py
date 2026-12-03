"""Selector reporte_mensual (TK-08, HU-04), sobre el dataset mock y contra PostgreSQL real.

Los tests corren como app_user (como_app_user), salvo los lentos, que crean tablas como
app_owner. hoy se fija en cada test: así el resultado no depende del día en que corre la suite.

El historial con fecha se arma con registrar(), que inserta como app_owner con fecha_hora
explícita y deja la Existencia al día, como cargar_mock.sql (los servicios no reciben la fecha).
Vale porque el selector solo lee. todo_cuadra_al_terminar (autouse) exige que
v_conciliacion_existencia siga vacía: si un test descuadra sus propios datos, falla.

Rojo esperado: ModuleNotFoundError (No module named 'apps.reportes.exceptions') al recolectar el
módulo. El paquete apps.reportes ya existe: lo crean los tests.
"""

import time
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.inventario import services
from apps.inventario.models import Existencia
from apps.reportes.exceptions import EntidadNoExiste, MesNoComienza
from apps.reportes.selectors import reporte_mensual
from pruebas import ejecutar_sql

pytestmark = pytest.mark.django_db

HOGAR_TZ = ZoneInfo("America/Mexico_City")
HOY = date(2026, 10, 19)  # la fecha del mock
NOVIEMBRE = date(2026, 11, 15)  # la fecha de los escenarios de correcciones de HU-04
MARIA, JOSE, CARMEN = 101, 102, 103

# (entidad, medicamento): (inicial, entradas, recibidas, enviadas, bajas, final)
SEPTIEMBRE = {
    ("HOGAR", "Aspirina Protect"): (0, 60, 0, 0, 2, 58),
    ("HOGAR", "Losartán"): (0, 30, 0, 0, 0, 30),
    ("HOGAR", "Omeprazol"): (0, 60, 0, 0, 0, 60),
    ("HOGAR", "Paracetamol"): (0, 100, 0, 20, 0, 80),
    ("HOGAR", "Tempra"): (0, 24, 0, 0, 24, 0),
    (MARIA, "Atorvastatina"): (0, 30, 0, 0, 29, 1),
    (MARIA, "Metformina"): (0, 60, 0, 0, 58, 2),
    (JOSE, "Cozaar"): (0, 30, 0, 0, 28, 2),
    (JOSE, "Donepezilo"): (0, 30, 0, 0, 28, 2),
    (CARMEN, "Eutirox"): (0, 30, 0, 0, 27, 3),
    (CARMEN, "Exelon"): (0, 30, 0, 0, 27, 3),
    (CARMEN, "Paracetamol"): (0, 0, 20, 0, 6, 14),
}
OCTUBRE = {
    ("HOGAR", "Aspirina Protect"): (58, 0, 0, 0, 0, 58),
    ("HOGAR", "Losartán"): (30, 0, 0, 10, 0, 20),
    ("HOGAR", "Omeprazol"): (60, 0, 0, 0, 1, 59),
    ("HOGAR", "Paracetamol"): (80, 0, 0, 0, 0, 80),
    (MARIA, "Atorvastatina"): (1, 0, 0, 0, 0, 1),
    (MARIA, "Metformina"): (2, 660, 0, 0, 600, 62),
    (JOSE, "Cozaar"): (2, 30, 0, 0, 0, 32),
    (JOSE, "Donepezilo"): (2, 0, 0, 0, 0, 2),
    (JOSE, "Losartán"): (0, 0, 10, 0, 0, 10),
    (CARMEN, "Eutirox"): (3, 30, 0, 0, 0, 33),
    (CARMEN, "Exelon"): (3, 0, 0, 0, 0, 3),
    (CARMEN, "Paracetamol"): (14, 0, 0, 0, 0, 14),
}


# ---------------------------------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(request):
    """La conciliación queda vacía al terminar cada test con el mock (punto de integración 8)."""
    if "demo" not in request.fixturenames and "como_app_user" not in request.fixturenames:
        yield
        return
    request.getfixturevalue("datos_demo")
    yield
    assert ejecutar_sql("SELECT * FROM v_conciliacion_existencia", rol="app_owner") == []


def hora(anio, mes, dia, horas=12, minutos=0):
    """Un instante en la hora del hogar; sin hora, las 12:00."""
    return datetime(anio, mes, dia, horas, minutos, tzinfo=HOGAR_TZ)


def registrar(
    tipo, medicamento, cantidad, cuando, *, origen=None, destino=None, motivo=None, corrige=None
):
    """Inserta un Movimiento con su fecha_hora y deja la Existencia al día. Devuelve su id.

    Ejemplo: registrar("BAJA", demo.med["Eutirox"], 5, hora(2026, 11, 10), origen=demo.carmen,
    motivo="CONSUMO") -> baja de 5 el 10 de noviembre a las 12:00, en la hora del hogar.
    """
    de_entrada = tipo == "ENTRADA" and corrige is None
    ((pk,),) = ejecutar_sql(
        """
        INSERT INTO movimiento (tipo, medicamento_id, cantidad, entidad_origen_id,
                                entidad_destino_id, motivo_baja_id, origen_entrada, entregado_por,
                                corrige_a_id, usuario_id, fecha_hora)
        VALUES (%s, %s, %s, %s, %s, (SELECT id FROM motivo_baja WHERE clave = %s), %s, %s, %s,
                (SELECT id FROM usuario WHERE username = 'operador.demo'), %s)
        RETURNING id
        """,
        [
            tipo,
            medicamento.pk,
            cantidad,
            origen and origen.pk,
            destino and destino.pk,
            motivo,
            "FAMILIAR" if de_entrada else None,
            "Familia" if de_entrada else None,
            corrige,
            cuando,
        ],
        rol="app_owner",
    )
    for entidad, delta in ((destino, cantidad), (origen, -cantidad)):
        if entidad:
            ejecutar_sql(
                """
                INSERT INTO existencia (entidad_id, medicamento_id, saldo) VALUES (%s, %s, 0)
                ON CONFLICT (entidad_id, medicamento_id) DO NOTHING
                """,
                [entidad.pk, medicamento.pk],
                rol="app_owner",
            )
            ejecutar_sql(
                "UPDATE existencia SET saldo = saldo + %s "
                "WHERE entidad_id = %s AND medicamento_id = %s",
                [delta, entidad.pk, medicamento.pk],
                rol="app_owner",
            )
    return pk


def registrar_3(demo, cuando):
    """Las 3 formas de Movimiento, para corregirlas: entrada de Omeprazol y baja de Eutirox de
    Carmen, y transferencia de Omeprazol del Hogar a José Luis. Devuelve sus ids."""
    omeprazol = demo.med["Omeprazol"]
    return (
        registrar("ENTRADA", omeprazol, 8, cuando, destino=demo.carmen),
        registrar("BAJA", demo.med["Eutirox"], 5, cuando, origen=demo.carmen, motivo="CONSUMO"),
        registrar("TRANSFERENCIA", omeprazol, 4, cuando, origen=demo.hogar, destino=demo.jose),
    )


def corregir_3(demo, ids, cuando):
    """Sus movimientos inversos, como los que crea services.corregir."""
    entrada, baja, transferencia = ids
    omeprazol = demo.med["Omeprazol"]
    registrar(
        "BAJA",
        omeprazol,
        8,
        cuando,
        origen=demo.carmen,
        motivo="CORRECCION",
        corrige=entrada,
    )
    registrar("ENTRADA", demo.med["Eutirox"], 5, cuando, destino=demo.carmen, corrige=baja)
    registrar(
        "TRANSFERENCIA",
        omeprazol,
        4,
        cuando,
        origen=demo.jose,
        destino=demo.hogar,
        corrige=transferencia,
    )


# Los renglones que tocan registrar_3 y corregir_3
LOS_4 = {
    (CARMEN, "Omeprazol"),
    (CARMEN, "Eutirox"),
    ("HOGAR", "Omeprazol"),
    (JOSE, "Omeprazol"),
}


def renglones(reporte):
    """{(entidad, medicamento): renglón}; el Hogar va como "HOGAR", no con su id."""
    return {
        (
            "HOGAR" if e.entidad.tipo == "HOGAR" else e.entidad.pk,
            r.medicamento.nombre_comercial,
        ): r
        for e in reporte.entidades
        for r in e.medicamentos
    }


def cifras(renglon):
    return (
        renglon.saldo_inicial,
        renglon.entradas,
        renglon.transferencias_recibidas,
        renglon.transferencias_enviadas,
        renglon.bajas,
        renglon.saldo_final,
    )


def con_leyenda(reporte, nombre):
    return {clave for clave, r in renglones(reporte).items() if getattr(r, nombre)}


def cuadra(reporte):
    """El invariante del saldo en cada renglón, y la suma de los motivos igual a las bajas.

    Su límite: los 2 saldos salen de la misma Existencia, así que el invariante no ve una Existencia
    mal sumada. Eso lo comprueba test_los_saldos_son_la_suma_de_los_movimientos.
    """
    todos = list(renglones(reporte).values())
    assert todos, "control: sin renglones no se comprobaría nada"
    for r in todos:
        assert (
            r.saldo_inicial
            + r.entradas
            + r.transferencias_recibidas
            - r.transferencias_enviadas
            - r.bajas
            == r.saldo_final
        ), r
        assert sum(r.bajas_por_motivo.values()) == r.bajas, r


# ---------------------------------------------------------------------------------------------
# Las cifras del mock
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("mes", "esperado"), [(9, SEPTIEMBRE), (10, OCTUBRE)])
def test_las_cifras_del_mes_de_todas_las_entidades(como_app_user, mes, esperado):
    # HU-04: "Todas las entidades, con las pérdidas del mes" y "Transferencia y rotura de octubre"
    reporte = reporte_mensual(anio=2026, mes=mes, hoy=HOY)
    assert {clave: cifras(r) for clave, r in renglones(reporte).items()} == esperado
    cuadra(reporte)


@pytest.mark.parametrize("entidad_id", [MARIA, JOSE, CARMEN])
@pytest.mark.parametrize(("mes", "esperado"), [(9, SEPTIEMBRE), (10, OCTUBRE)])
def test_las_cifras_del_mes_de_una_entidad(como_app_user, entidad_id, mes, esperado):
    # HU-04: "Reporte de septiembre de una residente"
    reporte = reporte_mensual(anio=2026, mes=mes, entidad_id=entidad_id, hoy=HOY)
    assert {clave: cifras(r) for clave, r in renglones(reporte).items()} == {
        clave: c for clave, c in esperado.items() if clave[0] == entidad_id
    }
    cuadra(reporte)


def test_las_cifras_del_hogar(como_app_user):
    # El id del Hogar no es fijo entre tests: por eso va aparte
    reporte = reporte_mensual(anio=2026, mes=9, entidad_id=como_app_user.hogar.pk, hoy=HOY)
    assert {clave: cifras(r) for clave, r in renglones(reporte).items()} == {
        clave: c for clave, c in SEPTIEMBRE.items() if clave[0] == "HOGAR"
    }


@pytest.mark.parametrize("mes", [9, 10])
def test_los_saldos_son_la_suma_de_los_movimientos(como_app_user, mes):
    # Un cálculo independiente: suma los Movimientos hacia adelante, sin leer existencia
    demo = como_app_user
    # En noviembre: así también hay Movimientos después del mes del reporte
    cuando = hora(2026, 11, 3)
    registrar("BAJA", demo.med["Eutirox"], 5, cuando, origen=demo.carmen, motivo="CONSUMO")
    registrar(
        "TRANSFERENCIA", demo.med["Omeprazol"], 4, cuando, origen=demo.hogar, destino=demo.carmen
    )
    sumas = ejecutar_sql(
        """
        WITH efectos AS (
            SELECT entidad_destino_id AS entidad_id, medicamento_id, cantidad AS efecto, fecha_hora
              FROM movimiento WHERE entidad_destino_id IS NOT NULL
             UNION ALL
            SELECT entidad_origen_id, medicamento_id, -cantidad, fecha_hora
              FROM movimiento WHERE entidad_origen_id IS NOT NULL
        )
        SELECT entidad_id, medicamento_id,
               coalesce(sum(efecto) FILTER (WHERE fecha_hora < %(inicio)s), 0),
               coalesce(sum(efecto) FILTER (WHERE fecha_hora < %(fin)s), 0),
               bool_or(fecha_hora >= %(inicio)s AND fecha_hora < %(fin)s)
          FROM efectos
         GROUP BY entidad_id, medicamento_id
        """,
        {"inicio": hora(2026, mes, 1, 0), "fin": hora(2026, mes + 1, 1, 0)},
    )
    esperado = {
        (entidad_id, medicamento_id): (inicial, final)
        for entidad_id, medicamento_id, inicial, final, se_movio in sumas
        if inicial or se_movio
    }
    assert len(esperado) == 12  # control
    reporte = reporte_mensual(anio=2026, mes=mes, hoy=NOVIEMBRE)
    assert {
        (e.entidad.pk, r.medicamento.pk): (r.saldo_inicial, r.saldo_final)
        for e in reporte.entidades
        for r in e.medicamentos
    } == esperado


def test_las_bajas_por_motivo(como_app_user):
    # HU-04: CONSUMO de María, MERMA y CADUCIDAD del Hogar en septiembre, ROTURA en octubre
    septiembre = renglones(reporte_mensual(anio=2026, mes=9, hoy=HOY))
    assert septiembre[MARIA, "Metformina"].bajas_por_motivo == {"CONSUMO": 58}
    assert septiembre["HOGAR", "Aspirina Protect"].bajas_por_motivo == {"MERMA": 2}
    assert septiembre["HOGAR", "Tempra"].bajas_por_motivo == {"CADUCIDAD": 24}
    assert septiembre["HOGAR", "Omeprazol"].bajas_por_motivo == {}
    octubre = renglones(reporte_mensual(anio=2026, mes=10, hoy=HOY))
    assert octubre["HOGAR", "Omeprazol"].bajas_por_motivo == {"ROTURA": 1}
    assert octubre[MARIA, "Metformina"].bajas_por_motivo == {"CORRECCION": 600}


def test_varios_motivos_en_un_renglon(como_app_user):
    demo = como_app_user
    eutirox = demo.med["Eutirox"]
    for motivo, cantidad in (("ROTURA", 1), ("CONSUMO", 4), ("ROTURA", 2)):
        registrar("BAJA", eutirox, cantidad, hora(2026, 10, 8), origen=demo.carmen, motivo=motivo)
    r = renglones(reporte_mensual(anio=2026, mes=10, entidad_id=CARMEN, hoy=HOY))
    assert list(r[CARMEN, "Eutirox"].bajas_por_motivo.items()) == [("CONSUMO", 4), ("ROTURA", 3)]
    assert r[CARMEN, "Eutirox"].bajas == 7


def test_las_cifras_son_decimal_con_centesimas(como_app_user):
    # ADR-0010: nunca float
    demo = como_app_user
    registrar(
        "BAJA",
        demo.med["Eutirox"],
        Decimal("0.35"),
        hora(2026, 10, 8),
        origen=demo.carmen,
        motivo="CONSUMO",
    )
    r = renglones(reporte_mensual(anio=2026, mes=10, entidad_id=CARMEN, hoy=HOY))[CARMEN, "Eutirox"]
    assert cifras(r) == (3, 30, 0, 0, Decimal("0.35"), Decimal("32.65"))
    valores = [*cifras(r), *r.bajas_por_motivo.values()]
    assert [type(v) for v in valores] == [Decimal] * 7


def test_un_mes_en_cero_no_muestra_el_renglon(como_app_user):
    # HU-04: Tempra tiene saldo 0 y ningún Movimiento en octubre; en septiembre sí se movió
    assert ("HOGAR", "Tempra") in renglones(reporte_mensual(anio=2026, mes=9, hoy=HOY))
    assert ("HOGAR", "Tempra") not in renglones(reporte_mensual(anio=2026, mes=10, hoy=HOY))


def test_antes_del_primer_movimiento_el_reporte_esta_vacio(como_app_user):
    # Las Existencias de hoy no aparecen: en agosto todo estaba en cero
    reporte = reporte_mensual(anio=2026, mes=8, hoy=HOY)
    assert reporte.entidades == []
    assert (reporte.incluye_correcciones, reporte.correcciones_posteriores) == (False, False)


def test_una_entidad_sin_nada_en_el_mes_da_una_lista_vacia(como_app_user):
    # Existe, así que no es un error; solo no tiene renglones
    assert reporte_mensual(anio=2026, mes=8, entidad_id=MARIA, hoy=HOY).entidades == []


def test_un_medicamento_que_hoy_esta_en_cero_aparece_en_su_mes(como_app_user):
    # El saldo se calcula hacia atrás desde la Existencia de hoy, aunque hoy sea 0
    demo = como_app_user
    registrar(
        "BAJA",
        demo.med["Exelon"],
        3,
        hora(2026, 11, 3),
        origen=demo.carmen,
        motivo="CADUCIDAD",
    )
    octubre = renglones(reporte_mensual(anio=2026, mes=10, entidad_id=CARMEN, hoy=NOVIEMBRE))
    assert cifras(octubre[CARMEN, "Exelon"]) == (3, 0, 0, 0, 0, 3)
    noviembre = renglones(reporte_mensual(anio=2026, mes=11, entidad_id=CARMEN, hoy=NOVIEMBRE))
    assert cifras(noviembre[CARMEN, "Exelon"]) == (3, 0, 0, 0, 3, 0)


# ---------------------------------------------------------------------------------------------
# Qué Entidades y en qué orden
# ---------------------------------------------------------------------------------------------


def test_el_orden(como_app_user):
    # HU-04: el Hogar, los Residentes por apellido (Hernández, Ramírez, Torres) y los
    # Medicamentos por nombre comercial
    reporte = reporte_mensual(anio=2026, mes=10, hoy=HOY)
    assert [e.entidad.tipo for e in reporte.entidades] == ["HOGAR"] + ["RESIDENTE"] * 3
    assert list(renglones(reporte)) == list(OCTUBRE)


def test_el_orden_no_depende_de_los_acentos(como_app_user):
    # "Álvarez" iría al final si se ordenara por el código de la letra
    ejecutar_sql(
        "UPDATE residente SET primer_apellido = 'Álvarez' WHERE entidad_id = %s",
        [CARMEN],
        rol="app_owner",
    )
    ejecutar_sql(
        "UPDATE medicamento SET nombre_comercial = 'Ácido fólico' "
        "WHERE nombre_comercial = 'Paracetamol'",
        rol="app_owner",
    )
    reporte = reporte_mensual(anio=2026, mes=10, hoy=HOY)
    assert [e.entidad.pk for e in reporte.entidades][1:] == [CARMEN, MARIA, JOSE]
    carmen = [r.medicamento.nombre_comercial for r in reporte.entidades[1].medicamentos]
    assert carmen == ["Ácido fólico", "Eutirox", "Exelon"]


@pytest.mark.parametrize("estado", ["EGRESADO", "FALLECIDO"])
def test_un_residente_que_ya_no_esta_y_un_medicamento_de_baja_aparecen(
    como_app_user, django_assert_num_queries, estado
):
    # HU-04, "Residentes egresados o fallecidos"
    ejecutar_sql(
        "UPDATE residente SET estado = %s, fecha_baja = '2026-10-16' WHERE entidad_id = %s",
        [estado, JOSE],
        rol="app_owner",
    )
    # Donepezilo se agota primero: un Medicamento con Existencias no se puede dar de baja
    demo = como_app_user
    registrar(
        "BAJA",
        demo.med["Donepezilo"],
        2,
        hora(2026, 10, 17),
        origen=demo.jose,
        motivo="CADUCIDAD",
    )
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Donepezilo'",
        rol="app_owner",
    )
    reporte = reporte_mensual(anio=2026, mes=10, entidad_id=JOSE, hoy=HOY)
    (jose,) = reporte.entidades
    # La pantalla de TK-09 muestra el estado junto al nombre: leerlo no consulta más
    with django_assert_num_queries(0):
        assert jose.entidad.activa is False
        assert jose.entidad.residente.estado == estado
    assert [r.medicamento.nombre_comercial for r in jose.medicamentos] == [
        "Cozaar",
        "Donepezilo",
        "Losartán",
    ]
    assert cifras(renglones(reporte)[JOSE, "Donepezilo"]) == (2, 0, 0, 0, 2, 0)


def test_una_entidad_que_no_existe(como_app_user):
    with pytest.raises(EntidadNoExiste) as error:
        reporte_mensual(anio=2026, mes=9, entidad_id=999, hoy=HOY)
    assert (error.value.code, error.value.campo) == ("NO_ENCONTRADO", "entidad_id")
    assert error.value.mensaje == "No existe la entidad 999."


# ---------------------------------------------------------------------------------------------
# El mes: en curso, futuro y sus fronteras
# ---------------------------------------------------------------------------------------------


def test_el_mes_en_curso_termina_en_la_existencia_de_hoy(como_app_user):
    # HU-04: su saldo final coincide con la Existencia de HU-02
    reporte = reporte_mensual(anio=2026, mes=10, hoy=HOY)
    assert reporte.en_curso is True
    assert {clave: r.saldo_final for clave, r in renglones(reporte).items()} == {
        (
            "HOGAR" if e.entidad.tipo == "HOGAR" else e.entidad_id,
            e.medicamento.nombre_comercial,
        ): e.saldo
        for e in Existencia.objects.select_related("entidad", "medicamento").filter(saldo__gt=0)
    }


@pytest.mark.parametrize(
    ("hoy", "en_curso"),
    [
        (date(2026, 10, 1), True),
        (date(2026, 10, 31), True),
        (date(2026, 11, 1), False),
    ],
)
def test_el_mes_esta_en_curso_de_su_primer_a_su_ultimo_dia(como_app_user, hoy, en_curso):
    assert reporte_mensual(anio=2026, mes=10, hoy=hoy).en_curso is en_curso


def test_un_mes_que_aun_no_comienza(como_app_user, django_assert_num_queries):
    # HU-04: se rechaza y no se calcula el reporte
    with django_assert_num_queries(0), pytest.raises(MesNoComienza) as error:
        reporte_mensual(anio=2026, mes=11, hoy=date(2026, 10, 31))
    assert (error.value.code, error.value.campo) == ("VALOR_FUERA_DE_RANGO", "mes")
    assert error.value.mensaje == "El mes aún no comienza."
    # Control: el día 1 ya comenzó
    assert reporte_mensual(anio=2026, mes=11, hoy=date(2026, 11, 1)).en_curso is True


@pytest.mark.parametrize(
    ("anio", "mes", "hasta"),
    [(2026, 9, date(2026, 9, 30)), (2026, 2, date(2026, 2, 28)), (2024, 2, date(2024, 2, 29))],
)
def test_los_dias_del_mes(como_app_user, anio, mes, hasta):
    reporte = reporte_mensual(anio=anio, mes=mes, hoy=HOY)
    assert (reporte.anio, reporte.mes) == (anio, mes)
    assert (reporte.desde, reporte.hasta) == (date(anio, mes, 1), hasta)


def test_diciembre_termina_el_31_y_no_incluye_enero(como_app_user):
    demo = como_app_user
    eutirox = demo.med["Eutirox"]
    for cuando in (hora(2026, 12, 31, 23, 59), hora(2027, 1, 1, 0, 0)):
        registrar("BAJA", eutirox, 1, cuando, origen=demo.carmen, motivo="CONSUMO")
    reporte = reporte_mensual(anio=2026, mes=12, entidad_id=CARMEN, hoy=date(2027, 1, 5))
    assert reporte.hasta == date(2026, 12, 31)
    assert cifras(renglones(reporte)[CARMEN, "Eutirox"]) == (33, 0, 0, 0, 1, 32)


def test_el_mes_se_mide_en_la_hora_del_hogar(como_app_user):
    # HU-04: el de las 23:30 del 30 de septiembre es de septiembre (en UTC ya es 1 de octubre), y
    # el de las 00:00 del 1 de octubre es de octubre
    demo = como_app_user
    eutirox = demo.med["Eutirox"]
    for cuando, cantidad in ((hora(2026, 9, 30, 23, 30), 1), (hora(2026, 10, 1, 0, 0), 2)):
        registrar("BAJA", eutirox, cantidad, cuando, origen=demo.carmen, motivo="CONSUMO")
    septiembre = renglones(reporte_mensual(anio=2026, mes=9, entidad_id=CARMEN, hoy=HOY))
    octubre = renglones(reporte_mensual(anio=2026, mes=10, entidad_id=CARMEN, hoy=HOY))
    assert cifras(septiembre[CARMEN, "Eutirox"]) == (0, 30, 0, 0, 28, 2)
    assert cifras(octubre[CARMEN, "Eutirox"]) == (2, 30, 0, 0, 2, 30)


@pytest.mark.parametrize("tipo", ["ENTRADA", "TRANSFERENCIA"])
def test_la_frontera_del_mes_tambien_en_lo_que_llega(como_app_user, tipo):
    # El instante exacto de las 00:00 ya es del mes nuevo, también en el lado del destino
    demo = como_app_user
    origen = demo.hogar if tipo == "TRANSFERENCIA" else None
    registrar(
        tipo, demo.med["Omeprazol"], 7, hora(2026, 10, 1, 0, 0), origen=origen, destino=demo.carmen
    )
    septiembre = renglones(reporte_mensual(anio=2026, mes=9, hoy=HOY))
    octubre = renglones(reporte_mensual(anio=2026, mes=10, hoy=HOY))
    assert (CARMEN, "Omeprazol") not in septiembre
    llegan = (0, 7, 0, 0, 0, 7) if tipo == "ENTRADA" else (0, 0, 7, 0, 0, 7)
    assert cifras(octubre[CARMEN, "Omeprazol"]) == llegan
    if origen:
        assert cifras(septiembre["HOGAR", "Omeprazol"]) == (0, 60, 0, 0, 0, 60)
        assert cifras(octubre["HOGAR", "Omeprazol"]) == (60, 0, 0, 7, 1, 52)


def test_la_hora_del_hogar_no_depende_de_la_zona_activa(como_app_user):
    # Como historial_movimientos: la zona es la de TIME_ZONE, no la activa
    with timezone.override("Asia/Tokyo"):
        reporte = reporte_mensual(anio=2026, mes=9, hoy=HOY)
    assert {clave: cifras(r) for clave, r in renglones(reporte).items()} == SEPTIEMBRE


@pytest.mark.parametrize(
    ("instante", "en_curso"),
    [
        # 31 de octubre a las 23:30 en la hora del hogar; en UTC, ya 1 de noviembre
        (datetime(2026, 11, 1, 5, 30, tzinfo=ZoneInfo("UTC")), True),
        (datetime(2026, 11, 1, 6, 0, tzinfo=ZoneInfo("UTC")), False),
    ],
)
def test_hoy_por_omision_es_la_fecha_en_la_hora_del_hogar(
    como_app_user, monkeypatch, instante, en_curso
):
    monkeypatch.setattr(timezone, "now", lambda: instante)
    reporte = reporte_mensual(anio=2026, mes=10)
    assert reporte.en_curso is en_curso
    assert reporte.generado_en == instante


def test_generado_en_es_la_hora_real_aunque_se_fije_hoy(como_app_user):
    antes = timezone.now()
    reporte = reporte_mensual(anio=2026, mes=9, hoy=HOY)
    assert antes <= reporte.generado_en <= timezone.now()


def test_generado_en_se_toma_antes_de_calcular(como_app_user, monkeypatch):
    # Así el reporte incluye todo lo confirmado hasta la hora que muestra
    instante = datetime(2026, 10, 19, 18, 0, tzinfo=ZoneInfo("UTC"))
    ya_calculado = []

    def hay_cifras(capturadas):
        return any("WITH lado" in c["sql"] for c in capturadas.captured_queries)

    with CaptureQueriesContext(connection) as capturadas:

        def reloj():
            ya_calculado.append(hay_cifras(capturadas))
            return instante

        monkeypatch.setattr(timezone, "now", reloj)
        reporte = reporte_mensual(anio=2026, mes=9, hoy=HOY)
    assert reporte.generado_en == instante
    assert ya_calculado and not any(ya_calculado)
    assert hay_cifras(capturadas)  # control: la consulta de las cifras sí se capturó


# ---------------------------------------------------------------------------------------------
# Correcciones: en el mismo mes
# ---------------------------------------------------------------------------------------------


def test_la_correccion_se_ve_en_el_reporte(como_app_user):
    # HU-04: Metformina de María en octubre (Movimientos 22, 23 y 24)
    reporte = reporte_mensual(anio=2026, mes=10, hoy=HOY)
    assert con_leyenda(reporte, "incluye_correcciones") == {(MARIA, "Metformina")}
    assert con_leyenda(reporte, "correcciones_posteriores") == set()
    # Las leyendas del encabezado (punto de integración 13)
    assert (reporte.incluye_correcciones, reporte.correcciones_posteriores) == (True, False)
    septiembre = reporte_mensual(anio=2026, mes=9, hoy=HOY)
    assert (septiembre.incluye_correcciones, septiembre.correcciones_posteriores) == (False, False)


def test_una_baja_corregida_el_mismo_dia(como_app_user):
    # HU-04: "Una baja corregida también se marca"
    demo = como_app_user
    eutirox = demo.med["Eutirox"]
    baja = registrar("BAJA", eutirox, 5, hora(2026, 11, 10), origen=demo.carmen, motivo="CONSUMO")
    registrar("ENTRADA", eutirox, 5, hora(2026, 11, 10, 13), destino=demo.carmen, corrige=baja)
    reporte = reporte_mensual(anio=2026, mes=11, entidad_id=CARMEN, hoy=NOVIEMBRE)
    r = renglones(reporte)[CARMEN, "Eutirox"]
    assert cifras(r) == (33, 5, 0, 0, 5, 33)
    assert r.bajas_por_motivo == {"CONSUMO": 5}
    assert (r.incluye_correcciones, r.correcciones_posteriores) == (True, False)


def test_las_3_formas_corregidas_en_el_mismo_mes(como_app_user):
    demo = como_app_user
    corregir_3(demo, registrar_3(demo, hora(2026, 11, 3)), hora(2026, 11, 9))
    for hoy in (NOVIEMBRE, date(2026, 12, 2)):  # en curso y ya cerrado
        reporte = reporte_mensual(anio=2026, mes=11, hoy=hoy)
        assert con_leyenda(reporte, "incluye_correcciones") == LOS_4
        assert con_leyenda(reporte, "correcciones_posteriores") == set()
        cuadra(reporte)


def test_las_3_formas_con_los_servicios_reales(como_app_user):
    # Pendiente de TK-08: la corrección del mismo mes, tal como la registran los servicios
    # (la fecha_hora la pone PostgreSQL; hoy es el día del último Movimiento)
    demo = como_app_user
    omeprazol, eutirox = demo.med["Omeprazol"], demo.med["Eutirox"]
    comunes = {"usuario": demo.operador}
    entrada = services.registrar_entrada(
        **comunes,
        destino=demo.carmen,
        medicamento=omeprazol,
        cantidad=8,
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    baja = services.dar_de_baja(
        **comunes,
        origen=demo.carmen,
        medicamento=eutirox,
        cantidad=5,
        motivo=demo.motivo["CONSUMO"],
    )
    transferencia = services.transferir(
        **comunes, origen=demo.hogar, destino=demo.jose, medicamento=omeprazol, cantidad=4
    )
    for movimiento in (entrada, baja, transferencia):
        ultimo = services.corregir(**comunes, movimiento=movimiento)

    dia = timezone.localdate(ultimo.fecha_hora, HOGAR_TZ)
    reporte = reporte_mensual(anio=dia.year, mes=dia.month, hoy=dia)
    r = renglones(reporte)
    esperado = {
        (CARMEN, "Omeprazol"): (0, 8, 0, 0, 8, 0),
        (CARMEN, "Eutirox"): (33, 5, 0, 0, 5, 33),
        ("HOGAR", "Omeprazol"): (59, 0, 4, 4, 0, 59),
        (JOSE, "Omeprazol"): (0, 0, 4, 4, 0, 0),
    }
    assert {clave: cifras(r[clave]) for clave in LOS_4} == esperado
    assert r[CARMEN, "Omeprazol"].bajas_por_motivo == {"CORRECCION": 8}
    assert LOS_4 <= con_leyenda(reporte, "incluye_correcciones")
    assert reporte.en_curso is True


# ---------------------------------------------------------------------------------------------
# Correcciones: en un mes posterior
# ---------------------------------------------------------------------------------------------


def test_un_movimiento_corregido_en_un_mes_posterior(como_app_user):
    # HU-04: la entrada 27 (30 Eutirox de Carmen, 3 de octubre) se corrige el 10 de noviembre
    demo = como_app_user
    eutirox = demo.med["Eutirox"]
    ((entrada,),) = ejecutar_sql(
        "SELECT id FROM movimiento WHERE entidad_destino_id = %s AND medicamento_id = %s "
        "AND fecha_hora >= '2026-10-01'",
        [CARMEN, eutirox.pk],
    )
    registrar(
        "BAJA",
        eutirox,
        30,
        hora(2026, 11, 10),
        origen=demo.carmen,
        motivo="CORRECCION",
        corrige=entrada,
    )
    octubre = reporte_mensual(anio=2026, mes=10, entidad_id=CARMEN, hoy=NOVIEMBRE)
    r = renglones(octubre)[CARMEN, "Eutirox"]
    assert cifras(r) == (3, 30, 0, 0, 0, 33)  # como antes de la corrección
    assert (r.incluye_correcciones, r.correcciones_posteriores) == (False, True)
    assert (octubre.incluye_correcciones, octubre.correcciones_posteriores) == (False, True)
    # Solo ese renglón
    assert con_leyenda(octubre, "correcciones_posteriores") == {(CARMEN, "Eutirox")}

    noviembre = reporte_mensual(anio=2026, mes=11, entidad_id=CARMEN, hoy=NOVIEMBRE)
    r = renglones(noviembre)[CARMEN, "Eutirox"]
    assert cifras(r) == (33, 0, 0, 0, 30, 3)
    assert r.bajas_por_motivo == {"CORRECCION": 30}
    assert (r.incluye_correcciones, r.correcciones_posteriores) == (True, False)


@pytest.mark.parametrize(
    "corregido", [hora(2026, 11, 10), hora(2026, 12, 10)], ids=["mes-siguiente", "2-meses-despues"]
)
def test_las_3_formas_corregidas_en_un_mes_posterior(como_app_user, corregido):
    demo = como_app_user
    corregir_3(demo, registrar_3(demo, hora(2026, 10, 8)), corregido)
    hoy = date(2026, 12, 20)
    original = reporte_mensual(anio=2026, mes=10, hoy=hoy)
    assert con_leyenda(original, "correcciones_posteriores") == LOS_4
    assert con_leyenda(original, "incluye_correcciones") == {(MARIA, "Metformina")}  # del mock
    cuadra(original)
    correccion = reporte_mensual(anio=2026, mes=corregido.month, hoy=hoy)
    assert con_leyenda(correccion, "incluye_correcciones") == LOS_4
    assert con_leyenda(correccion, "correcciones_posteriores") == set()
    cuadra(correccion)
    # El mes de en medio no lleva ninguna
    if corregido.month == 12:
        enmedio = reporte_mensual(anio=2026, mes=11, hoy=hoy)
        assert (enmedio.incluye_correcciones, enmedio.correcciones_posteriores) == (False, False)


def test_por_entidad_tambien_se_marca_la_transferencia_corregida_despues(como_app_user):
    # Con el filtro, la corrección se busca igual: la del otro lado no se pierde
    demo = como_app_user
    corregir_3(demo, registrar_3(demo, hora(2026, 10, 8)), hora(2026, 11, 10))
    for entidad, esperado in (
        (demo.hogar, {("HOGAR", "Omeprazol")}),
        (demo.jose, {(JOSE, "Omeprazol")}),
        (demo.carmen, {(CARMEN, "Omeprazol"), (CARMEN, "Eutirox")}),
        (demo.maria, set()),
    ):
        reporte = reporte_mensual(anio=2026, mes=10, entidad_id=entidad.pk, hoy=NOVIEMBRE)
        assert con_leyenda(reporte, "correcciones_posteriores") == esperado


def test_un_renglon_con_las_2_leyendas(como_app_user):
    # HU-04: Metformina de María en octubre (22 y 23), con el 24 corregido en noviembre
    demo = como_app_user
    metformina = demo.med["Metformina"]
    ((el_24,),) = ejecutar_sql(
        "SELECT id FROM movimiento WHERE entidad_destino_id = %s AND medicamento_id = %s "
        "AND cantidad = 60 AND fecha_hora >= '2026-10-01'",
        [MARIA, metformina.pk],
    )
    registrar(
        "BAJA",
        metformina,
        60,
        hora(2026, 11, 10),
        origen=demo.maria,
        motivo="CORRECCION",
        corrige=el_24,
    )
    reporte = reporte_mensual(anio=2026, mes=10, entidad_id=MARIA, hoy=NOVIEMBRE)
    r = renglones(reporte)[MARIA, "Metformina"]
    assert (r.incluye_correcciones, r.correcciones_posteriores) == (True, True)
    assert cifras(r) == (2, 660, 0, 0, 600, 62)
    assert (reporte.incluye_correcciones, reporte.correcciones_posteriores) == (True, True)


@pytest.mark.parametrize(
    ("cuando", "posterior"),
    [(hora(2026, 10, 31, 23, 30), False), (hora(2026, 11, 1, 0, 0), True)],
    ids=["31-a-las-23:30", "1-a-las-00:00"],
)
def test_la_frontera_de_una_correccion_posterior(como_app_user, cuando, posterior):
    # HU-04: en UTC, la de las 23:30 ya cae en noviembre; cuenta la hora del hogar
    demo = como_app_user
    corregir_3(demo, registrar_3(demo, hora(2026, 10, 8)), cuando)
    reporte = reporte_mensual(anio=2026, mes=10, hoy=NOVIEMBRE)
    marcados = con_leyenda(reporte, "correcciones_posteriores")
    assert marcados == (LOS_4 if posterior else set())
    assert (LOS_4 <= con_leyenda(reporte, "incluye_correcciones")) is not posterior


def test_el_mes_en_curso_no_busca_correcciones_posteriores(como_app_user):
    # HU-04: aunque el historial tenga Movimientos con fecha posterior a hoy
    demo = como_app_user
    corregir_3(demo, registrar_3(demo, hora(2026, 10, 8)), hora(2026, 11, 10))
    reporte = reporte_mensual(anio=2026, mes=10, hoy=date(2026, 10, 31))
    assert con_leyenda(reporte, "correcciones_posteriores") == set()
    # Control: con el mes cerrado sí se marcan
    assert con_leyenda(
        reporte_mensual(anio=2026, mes=10, hoy=date(2026, 11, 1)), "correcciones_posteriores"
    )


# ---------------------------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("entidad_id", "consultas"), [(None, 3), (MARIA, 4)], ids=["todas", "una"])
def test_numero_fijo_de_consultas(como_app_user, django_assert_num_queries, entidad_id, consultas):
    # Las cifras, las Entidades y los Medicamentos (y, con una Entidad, si existe), sean cuantos
    # sean los renglones: __str__, activa y la presentación no consultan más
    with django_assert_num_queries(consultas):
        reporte = reporte_mensual(anio=2026, mes=10, entidad_id=entidad_id, hoy=HOY)
        leidos = [
            (str(e.entidad), e.entidad.activa, r.medicamento.presentacion.nombre)
            for e in reporte.entidades
            for r in e.medicamentos
        ]
    assert len(leidos) == (12 if entidad_id is None else 2)  # control


def test_las_cifras_salen_de_una_sola_consulta(como_app_user):
    # Con 2 consultas, un Movimiento confirmado entre ellas descuadraría el reporte
    with CaptureQueriesContext(connection) as capturadas:
        reporte_mensual(anio=2026, mes=10, hoy=HOY)
    sql = [c["sql"] for c in capturadas.captured_queries]
    con_cifras = [s for s in sql if "movimiento" in s or "existencia" in s]
    assert len(con_cifras) == 1, sql
    assert "movimiento" in con_cifras[0] and "existencia" in con_cifras[0]


# ---------------------------------------------------------------------------------------------
# Un año de datos: tiempo y plan de ejecución (requisito no funcional de HU-04)
# ---------------------------------------------------------------------------------------------

FIN_DEL_ANIO = date(2027, 8, 31)  # último día con Movimientos del año sintético
POR_DIA = 480
MOVIMIENTOS = 365 * POR_DIA  # 175,200: los 175,000 de la sección 3.3


@pytest.fixture
def anio_de_datos(datos_demo):
    """Un año de Movimientos en tablas propias, en un esquema aparte.

    No se usan las tablas reales: al revertirse, sus 175,000 filas muertas cambiarían los planes
    de los demás tests lentos. El esquema va primero en search_path, así que el selector lee estas
    tablas sin cambiar; las demás (entidad, residente, medicamento) siguen siendo las reales. Los
    índices son una copia exacta de los de movimiento y se crean después de cargar, para que el
    BRIN quede resumido. Todo se revierte con la transacción del test.

    - 4 Entidades y 15 Medicamentos del mock, repartidos por turnos.
    - De cada 20: 4 entradas, 1 transferencia, 14 bajas y 1 entrada que corrige la baja de 300
      Movimientos antes (menos de un día), así que hay correcciones en todos los meses.
    """
    ejecutar_sql("CREATE SCHEMA anio")
    for tabla in ("movimiento", "existencia"):
        ejecutar_sql(f"CREATE TABLE anio.{tabla} (LIKE public.{tabla} INCLUDING DEFAULTS)")
    ejecutar_sql(
        """
        INSERT INTO anio.movimiento (id, tipo, medicamento_id, cantidad, entidad_origen_id,
               entidad_destino_id, motivo_baja_id, origen_entrada, entregado_por, corrige_a_id,
               usuario_id, fecha_hora)
        SELECT n,
               CASE WHEN n %% 20 < 4 OR n %% 20 = 19 THEN 'ENTRADA'
                    WHEN n %% 20 = 4 THEN 'TRANSFERENCIA' ELSE 'BAJA' END,
               med.ids[1 + (n / 20) %% 15], 1,
               CASE WHEN n %% 20 BETWEEN 4 AND 18 THEN ent.ids[1 + (n / 300) %% 4] END,
               CASE WHEN n %% 20 < 4 OR n %% 20 = 19 THEN ent.ids[1 + (n / 300) %% 4]
                    WHEN n %% 20 = 4 THEN ent.ids[1 + (n / 300 + 1) %% 4] END,
               CASE WHEN n %% 20 BETWEEN 5 AND 18 THEN motivo.id END,
               CASE WHEN n %% 20 < 4 THEN 'FAMILIAR' END,
               CASE WHEN n %% 20 < 4 THEN 'Familia' END,
               CASE WHEN n %% 20 = 19 AND n > 300 THEN n - 301 END,
               usuario.id,
               %(fin)s::timestamptz - (%(total)s - n) * interval '3 minutes'
          FROM generate_series(1, %(total)s) n,
               (SELECT array_agg(id ORDER BY id) ids FROM public.medicamento) med,
               (SELECT array_agg(id ORDER BY id) ids FROM public.entidad) ent,
               (SELECT id FROM public.motivo_baja WHERE clave = 'CONSUMO') motivo,
               (SELECT id FROM public.usuario WHERE username = 'operador.demo') usuario
        """,
        {
            "fin": datetime(2027, 8, 31, 23, 57, tzinfo=HOGAR_TZ),
            "total": MOVIMIENTOS,
        },
    )
    # Cada fila de Existencia empieza con 100,000 para no quedar negativa
    ejecutar_sql(
        """
        INSERT INTO anio.existencia (id, entidad_id, medicamento_id, saldo, actualizado_en)
        SELECT row_number() OVER (), entidad_id, medicamento_id, 100000 + sum(efecto), now()
          FROM (SELECT entidad_destino_id AS entidad_id, medicamento_id, cantidad AS efecto
                  FROM anio.movimiento WHERE entidad_destino_id IS NOT NULL
                 UNION ALL
                SELECT entidad_origen_id, medicamento_id, -cantidad
                  FROM anio.movimiento WHERE entidad_origen_id IS NOT NULL) lado
         GROUP BY entidad_id, medicamento_id
        """
    )
    for tabla in ("movimiento", "existencia"):
        indices = ejecutar_sql(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = %s",
            [tabla],
        )
        for (definicion,) in indices:
            ejecutar_sql(definicion.replace(" ON public.", " ON anio."))
        ejecutar_sql(f"ANALYZE anio.{tabla}")
    ejecutar_sql("SET LOCAL search_path TO anio, public")
    # Controles: el selector lee el año sintético, con su año completo y sus correcciones
    ((filas, primero, correcciones),) = ejecutar_sql(
        "SELECT count(*), min(fecha_hora), count(corrige_a_id) FROM movimiento"
    )
    assert filas == MOVIMIENTOS
    assert timezone.localdate(primero, HOGAR_TZ) == FIN_DEL_ANIO - timedelta(days=364)
    assert correcciones > 8_000


def plan_y_tiempo(**argumentos):
    """El plan de la consulta de las cifras y el menor tiempo, en segundos, de 3 reportes."""
    tiempos = []
    for _ in range(3):
        with CaptureQueriesContext(connection) as capturadas:
            inicio = time.perf_counter()
            reporte = reporte_mensual(**argumentos)
            tiempos.append(time.perf_counter() - inicio)
    cuadra(reporte)
    sql = next(c["sql"] for c in capturadas.captured_queries if "WITH lado" in c["sql"])
    plan = "\n".join(fila[0] for fila in ejecutar_sql("EXPLAIN " + sql))
    return plan, min(tiempos), reporte


@pytest.mark.lento
@pytest.mark.parametrize("entidad_id", [None, MARIA], ids=["todas", "una"])
@pytest.mark.parametrize(
    ("anio", "mes", "en_curso"),
    [(2027, 8, True), (2027, 7, False), (2026, 9, False)],
    ids=["en-curso", "mes-anterior", "hace-un-anio"],
)
def test_responde_en_menos_de_1_segundo(anio_de_datos, anio, mes, en_curso, entidad_id):
    # HU-04: menos de 1 segundo con un año de datos, también el reporte más viejo
    plan, segundos, reporte = plan_y_tiempo(
        anio=anio, mes=mes, entidad_id=entidad_id, hoy=FIN_DEL_ANIO
    )
    assert reporte.en_curso is en_curso
    # Control: hay un renglón por cada Entidad y Medicamento del año sintético
    assert len(renglones(reporte)) == (60 if entidad_id is None else 15)
    assert reporte.incluye_correcciones is True  # control: el mes tiene correcciones
    assert segundos < 1, f"{segundos:.3f} s\n{plan}"


@pytest.mark.lento
def test_el_mes_anterior_usa_brin_movimiento_fecha(anio_de_datos):
    # HU-04: el período por brin_movimiento_fecha, sin recorrer movimiento completo. Sin
    # enable_seqscan = off, que es más estricto que HU-04: con un año de datos el planificador ya
    # elige solo
    plan, _, reporte = plan_y_tiempo(anio=2027, mes=7, hoy=FIN_DEL_ANIO)
    assert reporte.correcciones_posteriores is True  # control: la búsqueda sí corrió
    assert "brin_movimiento_fecha" in plan, plan
    assert "Seq Scan on movimiento" not in plan, plan


@pytest.mark.lento
@pytest.mark.parametrize(("anio", "mes"), [(2027, 7), (2026, 9)], ids=["anterior", "hace-un-anio"])
def test_las_correcciones_posteriores_se_buscan_por_indice(anio_de_datos, anio, mes):
    # HU-04: sin recorrer movimiento completo. El mes más viejo sí lee casi todos los Movimientos,
    # porque su saldo se calcula hacia atrás (guía, decisión 1): eso lo limita la prueba de tiempo
    plan, _, _ = plan_y_tiempo(anio=anio, mes=mes, hoy=FIN_DEL_ANIO)
    assert "on movimiento correccion" in plan, plan  # control: el plan sí la busca
    assert "Seq Scan on movimiento correccion" not in plan, plan
