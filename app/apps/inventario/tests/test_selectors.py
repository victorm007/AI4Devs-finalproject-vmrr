"""buscar_existencias y normalizar sobre el dataset mock (HU-02 y TK-03).

Capa de servicio y base de datos, contra PostgreSQL real. Los tests de búsqueda corren como
app_user (como_app_user), igual que la pantalla; los de plan de ejecución (EXPLAIN, marcados
lento) corren como app_owner, porque ANALYZE exige ser el dueño de las tablas (como los de
test_esquema.py).

Existencias del mock (sección 3.4): el Hogar tiene Paracetamol 80, Omeprazol 59, Aspirina
Protect 58, Tempra 0 y Losartán 20; María (101), Metformina 62 y Atorvastatina 1; José Luis
(102), Cozaar 32, Donepezilo 2 y Losartán 10; Carmen (103), Eutirox 33, Exelon 3 y Paracetamol
14. Hyzaar (Losartán + Hidroclorotiazida) no tiene Existencias.

Los nombres de las filas son los de Entidad.__str__ (HB-06): el nombre del Hogar o el nombre
completo del Residente, sin los nombres vacíos.

Rojo esperado: apps.inventario.selectors no existe, así que falla la importación del módulo
(ModuleNotFoundError) y ningún test llega a correr.

Agregados a la guía (sección 3.1): el orden completo de las 13 Existencias, el apellido con
acento (design, decisión 3), las combinaciones de filtros, el filtro por Medicamento, lo
agotado por defecto, el catálogo vigente y los 2 EXPLAIN de la consulta 1 (sección 3.3).

Ajustes de la revisión de TK-03 (tk-03-ajustes-revision, M1):
test_residentes_homonimos_no_se_mezclan registra "Ana Ruiz Mora" antes que "Ana Ruiz López"
(así, sin desempate por segundo apellido, el orden por id pondría a Mora primero), cada una con
Paracetamol y Omeprazol. Rojo esperado: los renglones intercalados (Omeprazol de las 2 y después
Paracetamol de las 2), porque el orden solo tiene primer apellido y primer nombre.

TK-04 (historial_movimientos, al final del archivo): orden, filtro por Medicamento, origen y
destino, desempate por id, marcas de corrección, N+1 y el EXPLAIN lento de la consulta c. Rojo
esperado: AttributeError en cada test nuevo, porque selectors no tiene historial_movimientos; los
de TK-03 siguen en verde (se llama por el módulo, sin importar el nombre).
"""

from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.catalogo.models import PrincipioActivo
from apps.entidades.models import Residente
from apps.entidades.services import registrar_residente
from apps.inventario import selectors, services
from apps.inventario.models import Existencia, Movimiento
from apps.inventario.selectors import buscar_existencias, normalizar
from pruebas import ejecutar_sql

# El nombre del Hogar semilla sale de HOGAR_NOMBRE ("Hogar Gerontológico Demo" por defecto)
HOGAR = settings.HOGAR_NOMBRE
MARIA = "María Guadalupe Hernández López"
JOSE = "José Luis Ramírez Ortega"
CARMEN = "Carmen Torres Vega"

# Las 13 Existencias del mock, en el orden de la pantalla: el Hogar primero, después los
# Residentes por primer apellido (Hernández, Ramírez, Torres) y, dentro de cada uno, por nombre
# comercial sin acentos
TODAS = [
    (HOGAR, "Aspirina Protect", 58),
    (HOGAR, "Losartán", 20),
    (HOGAR, "Omeprazol", 59),
    (HOGAR, "Paracetamol", 80),
    (HOGAR, "Tempra", 0),
    (MARIA, "Atorvastatina", 1),
    (MARIA, "Metformina", 62),
    (JOSE, "Cozaar", 32),
    (JOSE, "Donepezilo", 2),
    (JOSE, "Losartán", 10),
    (CARMEN, "Eutirox", 33),
    (CARMEN, "Exelon", 3),
    (CARMEN, "Paracetamol", 14),
]


def filas(existencias):
    return [(str(e.entidad), e.medicamento.nombre_comercial, e.saldo) for e in existencias]


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("Losartán", "losartan"), ("ÁCIDO", "acido"), ("Ñandú", "nandu"), ("eutirox", "eutirox")],
)
def test_normalizar_quita_acentos_y_mayusculas(texto, esperado):
    # Scenario: Normalización del texto buscado (TK-03, descripción técnica 1)
    assert normalizar(texto) == esperado


def test_devuelve_un_queryset_de_existencias(como_app_user):
    # Contrato del selector: la vista lo pagina y TK-05 lo reutiliza tal cual
    resultado = buscar_existencias()
    assert resultado.model is Existencia
    # Control: sin filtros devuelve las 12 Existencias con saldo mayor a 0
    assert resultado.count() == 12


def test_busqueda_sin_acentos_por_nombre_y_principio_activo(como_app_user):
    # Scenario: Buscar sin acentos encuentra por nombre y por principio activo (HU-02)
    assert filas(buscar_existencias(q="losartan")) == [
        (HOGAR, "Losartán", 20),
        (JOSE, "Cozaar", 32),
        (JOSE, "Losartán", 10),
    ]  # Hyzaar no aparece: no tiene Existencias


def test_existencias_de_un_residente(como_app_user):
    # Scenario: Existencias de un residente (HU-02; TK-03, criterio 2)
    demo = como_app_user
    assert filas(buscar_existencias(entidad=demo.carmen)) == [
        (CARMEN, "Eutirox", 33),
        (CARMEN, "Exelon", 3),
        (CARMEN, "Paracetamol", 14),
    ]


def test_principio_activo_con_otro_nombre_comercial_e_incluir_sin_saldo(como_app_user):
    # Scenario: Medicamento con otro nombre comercial (HU-02; TK-03, criterio 3)
    # Tempra aparece aunque su nombre no coincida: su principio activo es Paracetamol
    assert filas(buscar_existencias(q="paracetamol", incluir_sin_saldo=True)) == [
        (HOGAR, "Paracetamol", 80),
        (HOGAR, "Tempra", 0),
        (CARMEN, "Paracetamol", 14),
    ]


def test_lo_agotado_no_aparece_por_defecto(como_app_user):
    # Scenario: Lo agotado no aparece por defecto (HU-02, reglas de negocio)
    assert filas(buscar_existencias(q="paracetamol")) == [
        (HOGAR, "Paracetamol", 80),
        (CARMEN, "Paracetamol", 14),
    ]


def test_sin_mayusculas_ni_acentos(como_app_user):
    # Scenario: Sin mayúsculas ni acentos (TK-03, criterio 4)
    # El principio activo de Aspirina Protect es "Ácido acetilsalicílico"
    assert filas(buscar_existencias(q="ACIDO")) == [(HOGAR, "Aspirina Protect", 58)]


def test_filtro_por_principio_activo(como_app_user):
    # Scenario: Filtro por principio activo (TK-03, descripción técnica 2)
    losartan = PrincipioActivo.objects.get(nombre="Losartán")
    assert filas(buscar_existencias(principio_activo=losartan)) == [
        (HOGAR, "Losartán", 20),
        (JOSE, "Cozaar", 32),
        (JOSE, "Losartán", 10),
    ]


def test_filtro_por_medicamento(como_app_user):
    # Scenario: Filtro por Medicamento (TK-03, descripción técnica 2)
    demo = como_app_user
    assert filas(buscar_existencias(medicamento=demo.med["Losartán"])) == [
        (HOGAR, "Losartán", 20),
        (JOSE, "Losartán", 10),
    ]


def test_residente_y_texto_libre_a_la_vez(como_app_user):
    # Scenario: Residente y texto libre a la vez (HU-02, reglas de negocio)
    demo = como_app_user
    assert filas(buscar_existencias(entidad=demo.carmen, q="paracetamol")) == [
        (CARMEN, "Paracetamol", 14),
    ]


def test_cada_filtro_presente_reduce_el_resultado(como_app_user):
    # Requirement: Filtros combinados de Existencias (cada filtro presente reduce el resultado)
    demo = como_app_user
    losartan = PrincipioActivo.objects.get(nombre="Losartán")
    # Control: el principio activo solo da 2 renglones de José Luis
    assert filas(buscar_existencias(entidad=demo.jose, principio_activo=losartan)) == [
        (JOSE, "Cozaar", 32),
        (JOSE, "Losartán", 10),
    ]
    # Con el texto libre, queda uno
    assert filas(buscar_existencias(entidad=demo.jose, principio_activo=losartan, q="cozaar")) == [
        (JOSE, "Cozaar", 32)
    ]
    # Residente y Medicamento a la vez
    assert filas(buscar_existencias(entidad=demo.jose, medicamento=demo.med["Losartán"])) == [
        (JOSE, "Losartán", 10),
    ]
    # Un Medicamento que el Residente no tiene: ningún renglón
    assert filas(buscar_existencias(entidad=demo.carmen, medicamento=demo.med["Losartán"])) == []


def test_el_hogar_primero_y_los_residentes_por_apellido(como_app_user):
    # Scenario: El Hogar primero y los residentes por apellido (HU-02, reglas de negocio)
    assert filas(buscar_existencias(incluir_sin_saldo=True)) == TODAS


def test_un_apellido_con_acento_se_ordena_como_sin_acento(como_app_user):
    # Scenario: Un apellido con acento se ordena como sin acento (HU-02, reglas de negocio)
    # Con la intercalación por bytes de postgres:17-alpine, "Álvarez" quedaría después de
    # "Torres" si se ordenara por la columna cruda (design, decisión 3)
    demo = como_app_user
    ana = registrar_residente(
        Residente(
            primer_nombre="Ana",
            primer_apellido="Álvarez",
            fecha_nacimiento=date(1940, 1, 1),
            fecha_ingreso=date(2026, 1, 1),
        )
    )
    services.registrar_entrada(
        usuario=demo.operador,
        destino=ana.entidad,
        medicamento=demo.med["Paracetamol"],
        cantidad="5",
        origen_entrada="FAMILIAR",
        entregado_por="Familiar de prueba",
    )
    resultado = [(e.entidad_id, e.saldo) for e in buscar_existencias(q="paracetamol")]
    assert resultado == [(demo.hogar.pk, 80), (ana.pk, 5), (demo.carmen.pk, 14)]


ANA_LOPEZ = "Ana Ruiz López"
ANA_MORA = "Ana Ruiz Mora"


def registrar_homonimas(demo):
    """Las residentes "Ana Ruiz Mora" (primero) y "Ana Ruiz López", con Paracetamol y Omeprazol.

    Mora se registra antes, así que tiene el id menor: sin el desempate por segundo apellido,
    sus renglones irían primero. Las entradas van en orden Paracetamol y Omeprazol, al revés del
    nombre comercial, para que el orden por id de la Existencia tampoco dé el resultado.
    """
    anas = {}
    for segundo_apellido in ("Mora", "López"):
        ana = registrar_residente(
            Residente(
                primer_nombre="Ana",
                primer_apellido="Ruiz",
                segundo_apellido=segundo_apellido,
                fecha_nacimiento=date(1940, 1, 1),
                fecha_ingreso=date(2026, 1, 1),
            )
        )
        for nombre in ("Paracetamol", "Omeprazol"):
            services.registrar_entrada(
                usuario=demo.operador,
                destino=ana.entidad,
                medicamento=demo.med[nombre],
                cantidad=Decimal("5"),
                origen_entrada="FAMILIAR",
                entregado_por="Familiar de prueba",
            )
        anas[segundo_apellido] = ana
    return anas


def test_residentes_homonimos_no_se_mezclan(como_app_user):
    # Scenario: Residentes homónimos no se mezclan (revisión de TK-03, M1)
    demo = como_app_user
    anas = registrar_homonimas(demo)
    # Control: Mora se registró primero, así que el orden por id la pondría antes
    assert anas["Mora"].pk < anas["López"].pk
    antes = [fila for fila in TODAS if fila[2] > 0 and fila[0] != CARMEN]
    carmen = [fila for fila in TODAS if fila[0] == CARMEN]
    # Las 2 "Ana Ruiz" van entre José Luis Ramírez y Carmen Torres: primero las 2 Existencias de
    # López y después las 2 de Mora, cada grupo por nombre comercial
    homonimas = [
        (ANA_LOPEZ, "Omeprazol", Decimal("5")),
        (ANA_LOPEZ, "Paracetamol", Decimal("5")),
        (ANA_MORA, "Omeprazol", Decimal("5")),
        (ANA_MORA, "Paracetamol", Decimal("5")),
    ]
    assert filas(buscar_existencias()) == antes + homonimas + carmen
    # Los renglones de cada Entidad van juntos
    ids = [
        e.entidad_id
        for e in buscar_existencias()
        if e.entidad_id in (anas["Mora"].pk, anas["López"].pk)
    ]
    assert ids == [anas["López"].pk] * 2 + [anas["Mora"].pk] * 2


def test_solo_medicamentos_del_catalogo_vigente(como_app_user):
    # Requirement: Búsqueda de Existencias sin mayúsculas ni acentos (solo DEBE incluir
    # Medicamentos del catálogo vigente)
    # Control: con "Incluir sin saldo", Tempra (saldo 0) aparece mientras está activo
    nombres = [e.medicamento.nombre_comercial for e in buscar_existencias(incluir_sin_saldo=True)]
    assert "Tempra" in nombres
    # Preparación como app_owner: la baja lógica de Tempra (tg_medicamento_baja la permite
    # porque su saldo es 0)
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Tempra'", rol="app_owner"
    )
    nombres = [e.medicamento.nombre_comercial for e in buscar_existencias(incluir_sin_saldo=True)]
    assert "Tempra" not in nombres
    assert len(nombres) == 12


def test_sin_resultados(como_app_user):
    # Scenario: Sin resultados (HU-02; TK-03, criterio 6)
    assert filas(buscar_existencias(q="ibuprofeno")) == []


# ---------------------------------------------------------------------------------------------
# Plan de ejecución (consulta 1 de la sección 3.3)
# ---------------------------------------------------------------------------------------------


def _preparar_plan():
    """Estadísticas al día y sin lectura secuencial, como los EXPLAIN de test_esquema.py.

    Con pocos datos PostgreSQL prefiere leer la tabla completa; con enable_seqscan apagado se
    comprueba que el índice SÍ sirve. El SET LOCAL dura hasta el fin de la transacción del test.
    """
    ejecutar_sql("ANALYZE medicamento, principio_activo, medicamento_principio_activo, existencia")
    ejecutar_sql("SET LOCAL enable_seqscan = off")


@pytest.mark.lento
def test_el_texto_libre_usa_los_indices_trigram(datos_demo):
    # Scenario: El texto libre usa los índices trigram (TK-03, riesgos; revisión de TK-01,
    # hallazgo 8)
    _preparar_plan()
    # Los índices GIN solo se leen con Bitmap Index Scan: apagar los Index Scan comprueba que la
    # expresión de la consulta es la de los índices trigram sin depender del tamaño de las
    # tablas (con pocas filas el planificador prefiere recorrer la clave primaria)
    ejecutar_sql("SET LOCAL enable_indexscan = off")
    consulta = buscar_existencias(q="losartan")
    # Control: la consulta sí encuentra los 3 renglones
    assert len(list(consulta)) == 3
    plan = consulta.explain()
    assert "ix_medicamento_nombre_trgm" in plan, plan
    assert "ix_principio_activo_trgm" in plan, plan


@pytest.mark.lento
def test_del_medicamento_a_sus_existencias_con_su_indice(demo):
    # Scenario: Del Medicamento a sus Existencias con su índice (revisión de TK-01, hallazgo 8)
    _preparar_plan()
    consulta = buscar_existencias(medicamento=demo.med["Losartán"])
    # Control: la consulta sí encuentra los 2 renglones
    assert len(list(consulta)) == 2
    plan = consulta.explain()
    assert "ix_existencia_med_entidad" in plan, plan


# ---------------------------------------------------------------------------------------------
# Historial de Movimientos (TK-04, punto de integración 17)
#
# historial_movimientos(*, entidad, medicamento=None) devuelve los Movimientos en los que la
# Entidad es origen o destino, del más reciente al más antiguo (-fecha_hora, -id), con la
# anotación tiene_correccion. Movimientos del mock (sección 3.4): María (101) tiene #5 y #22 a
# #24 de Metformina, #6 y #16 de Atorvastatina y #15 (consumo de Metformina); #22 es la entrada
# errónea, #23 su corrección y #24 la captura correcta. Carmen (103) es destino de la
# transferencia #12 del Hogar y origen de la baja #21 de Paracetamol. José Luis (102) solo
# tiene un Movimiento de Losartán: la transferencia #25 del Hogar.
#
# Rojo esperado: AttributeError (module 'apps.inventario.selectors' has no attribute
# 'historial_movimientos'). Se llama por el módulo, no se importa el nombre, para que los tests
# de TK-03 de este archivo sigan en verde durante el rojo.
# ---------------------------------------------------------------------------------------------


def ids_del_historial(**filtros) -> list[int]:
    return list(selectors.historial_movimientos(**filtros).values_list("id", flat=True))


def test_historial_del_mas_reciente_al_mas_antiguo(como_app_user):
    # Scenario: Historial de María (TK-04, descripción técnica 4)
    demo = como_app_user
    resultado = selectors.historial_movimientos(entidad=demo.maria)
    assert resultado.model is Movimiento
    assert ids_del_historial(entidad=demo.maria) == [24, 23, 22, 16, 15, 6, 5]


def test_historial_filtrado_por_medicamento(como_app_user):
    # Scenario: Historial filtrado por Medicamento (TK-04, punto de integración 17)
    demo = como_app_user
    assert ids_del_historial(entidad=demo.maria, medicamento=demo.med["Metformina"]) == [
        24,
        23,
        22,
        15,
        5,
    ]
    # Control: con medicamento=None no se filtra
    assert len(ids_del_historial(entidad=demo.maria, medicamento=None)) == 7


def test_historial_incluye_origen_y_destino(como_app_user):
    # Scenario: Origen y destino en el historial (TK-04, punto de integración 17)
    demo = como_app_user
    carmen = ids_del_historial(entidad=demo.carmen)
    # #12: Carmen es el destino de la transferencia del Hogar; #21: el origen de su consumo
    assert 12 in carmen and 21 in carmen
    assert carmen == [27, 21, 20, 19, 12, 10, 9]
    # El Hogar es el origen de las transferencias #12 y #25, que también aparecen en el suyo
    assert ids_del_historial(entidad=demo.hogar) == [28, 25, 14, 13, 12, 11, 4, 3, 2, 1]


def test_historial_desempata_por_id(como_app_user):
    # Requirement: Historial de Movimientos por Entidad (del más reciente al más antiguo;
    # design, decisión 8: -fecha_hora, -id para una paginación estable). Las 2 Entradas del test
    # llevan la hora de la operación: si la base les da la misma (la de la transacción), las
    # ordena el id; si no, la hora. En los 2 casos, la última registrada va primero
    demo = como_app_user
    registradas = [
        services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.maria,
            medicamento=demo.med["Metformina"],
            cantidad=Decimal("1"),
            origen_entrada="FAMILIAR",
            entregado_por="Familiar de prueba",
        ).pk
        for _ in range(2)
    ]
    assert ids_del_historial(entidad=demo.maria)[:3] == [registradas[1], registradas[0], 24]


def test_historial_marca_lo_corregido(como_app_user):
    # Requirement: Marcas de corrección y botón Corregir (la anotación tiene_correccion)
    por_id = {m.pk: m for m in selectors.historial_movimientos(entidad=como_app_user.maria)}
    # Control: el historial trae los 7 Movimientos de María
    assert set(por_id) == {24, 23, 22, 16, 15, 6, 5}
    assert por_id[22].tiene_correccion is True and por_id[22].corrige_a_id is None
    assert por_id[23].corrige_a_id == 22 and por_id[23].tiene_correccion is False
    assert por_id[24].tiene_correccion is False and por_id[24].corrige_a_id is None


def leer_como_el_historial(movimientos) -> int:
    """Lee de cada Movimiento los campos que pinta el historial; devuelve cuántos leyó."""
    leidos = 0
    for movimiento in movimientos:
        str(movimiento.medicamento)
        _ = movimiento.medicamento.presentacion.nombre
        for entidad in (movimiento.entidad_origen, movimiento.entidad_destino):
            if entidad is not None:
                str(entidad)
        if movimiento.motivo_baja is not None:
            _ = movimiento.motivo_baja.descripcion
        _ = movimiento.usuario.username
        movimiento.usuario.get_full_name()
        _ = (movimiento.tiene_correccion, movimiento.corrige_a_id)
        leidos += 1
    return leidos


def test_historial_sin_n_mas_1(como_app_user, django_assert_num_queries):
    # Scenario: Historial sin N+1 (TK-04, criterio 14)
    demo = como_app_user
    # Una lectura previa, para que ninguna caché de la primera cuente en una sola
    leer_como_el_historial(selectors.historial_movimientos(entidad=demo.hogar))
    with CaptureQueriesContext(connection) as uno:
        leidos = leer_como_el_historial(
            selectors.historial_movimientos(entidad=demo.jose, medicamento=demo.med["Losartán"])
        )
    # Control: 1 Movimiento (la transferencia #25), y la captura sí contó las consultas
    assert leidos == 1
    assert len(uno) > 0
    with django_assert_num_queries(len(uno)):
        leidos = leer_como_el_historial(selectors.historial_movimientos(entidad=demo.maria))
    # Control: los 7 de María, con entradas, bajas, el motivo y la corrección
    assert leidos == 7


@pytest.mark.lento
def test_historial_usa_los_indices_de_movimiento(demo):
    # Scenario: El historial usa los índices de Movimiento (TK-04, pruebas; consulta c)
    # Como _preparar_plan (como app_owner, que es el dueño de las tablas y puede hacer
    # ANALYZE), con las estadísticas de movimiento al día y sin lectura secuencial. Además, sin
    # Index Scan, como test_el_texto_libre_usa_los_indices_trigram: así el plan no depende de
    # que, con 28 filas, el planificador prefiera recorrer la clave primaria entera; el OR de
    # origen y destino solo se resuelve con los 2 índices (BitmapOr)
    ejecutar_sql("ANALYZE movimiento")
    ejecutar_sql("SET LOCAL enable_seqscan = off")
    ejecutar_sql("SET LOCAL enable_indexscan = off")
    consulta = selectors.historial_movimientos(entidad=demo.maria)
    # Control: la consulta sí encuentra los 7 Movimientos de María
    assert len(list(consulta)) == 7
    plan = consulta.explain()
    assert "ix_movimiento_origen_med_fecha" in plan, plan
    assert "ix_movimiento_dest_med_fecha" in plan, plan
