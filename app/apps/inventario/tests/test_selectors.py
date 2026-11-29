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
"""

from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings

from apps.catalogo.models import PrincipioActivo
from apps.entidades.models import Residente
from apps.entidades.services import registrar_residente
from apps.inventario import services
from apps.inventario.models import Existencia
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
