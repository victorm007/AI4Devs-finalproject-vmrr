"""buscar_medicamentos y medicamentos_por_texto sobre el dataset mock (TK-10, HU-02).

Los tests de búsqueda corren como app_user (como_app_user), igual que la API. El de plan de
ejecución (lento) corre como app_owner, porque ANALYZE exige ser el dueño de las tablas.

Los 15 Medicamentos del mock son vigentes. Tempra (Paracetamol) tiene una Existencia con saldo 0,
así que admite la baja (tg_medicamento_baja).

Los tests de la forma del SQL, de la búsqueda única y de las importaciones no llevan lento: corren
en cada PR. Cuidan que la búsqueda siga usando sus índices trigram, que ningún test de resultados
comprueba (guía, sección 0.4).
"""

import ast
import re
from pathlib import Path

import pytest

from apps.catalogo import selectors
from apps.catalogo.models import Medicamento, MedicamentoPrincipioActivo, PrincipioActivo
from apps.catalogo.selectors import buscar_medicamentos, medicamentos_por_texto
from apps.inventario import selectors as selectores_de_inventario
from apps.inventario.selectors import buscar_existencias
from pruebas import ejecutar_sql

TODOS = [
    "Aspirina Protect",
    "Atorvastatina",
    "Cozaar",
    "Donepezilo",
    "Eutirox",
    "Exelon",
    "Hipromelosa",
    "Hyzaar",
    "Losartán",
    "Metformina",
    "Omeprazol",
    "Paracetamol",
    "Quetiapina",
    "Tempra",
    "Ventolin",
]
ORIGINALES = ["Aspirina Protect", "Cozaar", "Eutirox", "Exelon", "Hyzaar", "Tempra", "Ventolin"]


def nombres(medicamentos):
    return [m.nombre_comercial for m in medicamentos]


def dar_de_baja(nombre):
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = %s",
        [nombre],
        rol="app_owner",
    )


def test_todos_los_vigentes_por_nombre(como_app_user):
    assert nombres(buscar_medicamentos()) == TODOS


@pytest.mark.parametrize(
    ("q", "esperado"),
    [
        ("losartan", ["Cozaar", "Hyzaar", "Losartán"]),  # Losartán, por los 2 caminos, 1 sola vez
        ("paracetamol", ["Paracetamol", "Tempra"]),  # Tempra, por su principio activo
        ("ACIDO", ["Aspirina Protect"]),
        ("hidroclorotiazida", ["Hyzaar"]),
        ("ibuprofeno", []),
        ("", TODOS),
        (None, TODOS),
    ],
)
def test_busqueda_por_nombre_o_principio_activo(como_app_user, q, esperado):
    assert nombres(buscar_medicamentos(q=q)) == esperado


def test_filtros(como_app_user):
    losartan = PrincipioActivo.objects.get(nombre="Losartán")
    jarabe = como_app_user.med["Tempra"].presentacion
    assert nombres(buscar_medicamentos(tipo="ORIGINAL")) == ORIGINALES
    esperado = ["Cozaar", "Hyzaar", "Losartán"]
    assert nombres(buscar_medicamentos(principio_activo=losartan)) == esperado
    assert nombres(buscar_medicamentos(principio_activo=losartan.pk)) == esperado
    assert nombres(buscar_medicamentos(presentacion=jarabe)) == ["Tempra"]
    assert nombres(buscar_medicamentos(presentacion=jarabe.pk)) == ["Tempra"]
    assert nombres(buscar_medicamentos(q="paracetamol", tipo="GENERICO")) == ["Paracetamol"]


def test_activo_separa_los_vigentes_de_los_dados_de_baja(como_app_user):
    dar_de_baja("Tempra")
    assert nombres(buscar_medicamentos()) == [n for n in TODOS if n != "Tempra"]
    assert nombres(buscar_medicamentos(activo=False)) == ["Tempra"]
    # También por texto, por el nombre y por el principio activo
    assert nombres(buscar_medicamentos(q="paracetamol")) == ["Paracetamol"]
    assert nombres(buscar_medicamentos(q="paracetamol", activo=False)) == ["Tempra"]
    assert nombres(buscar_medicamentos(q="tempra", activo=False)) == ["Tempra"]
    assert nombres(buscar_medicamentos(q="losartan", activo=False)) == []


def test_el_orden_por_nombre_no_distingue_acentos(como_app_user):
    # Por bytes, "Ácido fólico" iría después de Ventolin
    tableta = como_app_user.med["Paracetamol"].presentacion
    Medicamento.objects.create(
        nombre_comercial="Ácido fólico", tipo="GENERICO", presentacion=tableta, concentracion="5 mg"
    )
    esperado = ["Ácido fólico", *TODOS]
    assert nombres(buscar_medicamentos()) == esperado
    assert nombres(buscar_medicamentos(orden="-nombre_comercial")) == esperado[::-1]


def test_orden_por_fecha_de_alta_con_desempate_por_id(como_app_user):
    ejecutar_sql(
        "UPDATE medicamento SET creado_en = '2026-01-01T12:00:00Z' "
        "WHERE nombre_comercial = 'Ventolin'",
        rol="app_owner",
    )
    resto = sorted((m.pk, n) for n, m in como_app_user.med.items() if n != "Ventolin")
    esperado = ["Ventolin", *(n for _, n in resto)]
    assert nombres(buscar_medicamentos(orden="creado_en")) == esperado
    assert nombres(buscar_medicamentos(orden="-creado_en")) == esperado[::-1]


def test_los_principios_activos_van_por_id(como_app_user):
    hyzaar = como_app_user.med["Hyzaar"]
    # Se agrega el de id más bajo después de los otros 2: manda el id, no el orden de captura
    primero = PrincipioActivo.objects.order_by("id").first()
    assert primero not in hyzaar.principios_activos.all()  # control
    MedicamentoPrincipioActivo.objects.create(medicamento=hyzaar, principio_activo=primero)
    ids = [p.pk for p in buscar_medicamentos(q="hyzaar").get().principios_activos.all()]
    assert len(ids) == 3
    assert ids == sorted(ids)


def test_sin_n_mas_1(como_app_user, django_assert_num_queries):
    # 2 consultas, sean 1 o 15: los Medicamentos con su presentación, y sus principios activos
    for q, total in (("tempra", 1), (None, 15)):
        with django_assert_num_queries(2):
            lista = list(buscar_medicamentos(q=q))
            for m in lista:
                assert m.presentacion.nombre
                assert [p.nombre for p in m.principios_activos.all()]
        assert len(lista) == total


# ---------- Que la búsqueda no se vuelva lenta (corren en cada PR) ----------

RAMA_POR_NOMBRE = re.compile(
    r'WHERE \((?P<negado>NOT )?"?\w+"?\."activo" '
    r'AND f_unaccent\(LOWER\("?\w+"?\."nombre_comercial"\)\)(::text)? LIKE '
)
RAMA_POR_PRINCIPIO = re.compile(
    r'WHERE \((?P<negado>NOT )?"?\w+"?\."activo" '
    r'AND f_unaccent\(LOWER\("?\w+"?\."nombre"\)\)(::text)? LIKE '
)


def comprobar_la_forma(sql, *, negado):
    """Cada rama, con activo (negado: None o "NOT ") y f_unaccent(lower(...)); las 2, unidas con
    UNION y sin OR (ADR-0017)."""
    for patron in (RAMA_POR_NOMBRE, RAMA_POR_PRINCIPIO):
        rama = patron.search(sql)
        assert rama, sql
        assert rama["negado"] == negado, sql
    assert sql.count(" UNION ") == 1, sql
    assert " UNION ALL " not in sql, sql
    assert " OR " not in sql, sql
    assert sql.count("%losartan%") == 2, sql  # normalizado en Python: un literal constante


@pytest.mark.parametrize(
    "consulta",
    [
        lambda: medicamentos_por_texto("Losartán"),
        lambda: buscar_medicamentos(q="Losartán"),
        lambda: buscar_existencias(q="Losartán"),
    ],
    ids=["medicamentos_por_texto", "buscar_medicamentos", "buscar_existencias"],
)
def test_la_busqueda_conserva_la_forma_que_usan_los_indices(consulta):
    comprobar_la_forma(str(consulta().query), negado=None)


@pytest.mark.parametrize(
    "consulta",
    [
        lambda: medicamentos_por_texto("Losartán", activo=False),
        lambda: buscar_medicamentos(q="Losartán", activo=False),
    ],
    ids=["medicamentos_por_texto", "buscar_medicamentos"],
)
def test_la_busqueda_conserva_la_forma_con_los_dados_de_baja(consulta):
    # Scenario: La forma del SQL también con los dados de baja (TK-10, revisión de 2a78ed1, M3)
    comprobar_la_forma(str(consulta().query), negado="NOT ")


def test_las_2_consultas_usan_el_resultado_de_la_busqueda(como_app_user, monkeypatch):
    # Scenario: Las consultas usan el resultado de la búsqueda (TK-10, revisión de 2a78ed1, M3)
    assert len(buscar_medicamentos(q="losartan")) > 0  # control: sin sustituir, sí encuentran
    assert len(buscar_existencias(q="losartan")) > 0

    def sin_resultados(q, *, activo=True):
        return Medicamento.objects.none().values("id")

    for modulo in (selectors, selectores_de_inventario):
        monkeypatch.setattr(modulo, "medicamentos_por_texto", sin_resultados)
    assert list(buscar_medicamentos(q="losartan")) == []
    assert list(buscar_existencias(q="losartan")) == []


APPS = Path(selectors.__file__).resolve().parents[1]
LOOKUPS_DE_TEXTO = (
    "__contains",
    "__icontains",
    "__startswith",
    "__istartswith",
    "__endswith",
    "__iendswith",
    "__regex",
    "__iregex",
    "__search",
    "__trigram_similar",
    "__trigram_word_similar",
    "__trigram_strict_word_similar",
)
CLASES_DE_TEXTO = {
    "Contains",
    "IContains",
    "StartsWith",
    "IStartsWith",
    "EndsWith",
    "IEndsWith",
    "Regex",
    "IRegex",
    "RawSQL",
    "SearchVector",
    "TrigramSimilarity",
    "TrigramWordSimilarity",
    "StrIndex",
}
METODOS_DE_SQL_DIRECTO = {"extra", "raw", "execute"}


def codigo_de_las_apps():
    """{ruta: árbol} de cada .py de apps/, sin tests ni migraciones."""
    rutas = [r.relative_to(APPS) for r in APPS.rglob("*.py")]
    rutas = [r for r in rutas if not {"tests", "migrations"} & set(r.parts)]
    return {r.as_posix(): ast.parse((APPS / r).read_text(encoding="utf-8")) for r in rutas}


def es_comparacion_de_texto(nodo):
    """Un lookup (filter(x__contains=...) o {"x__contains": ...}), una clase (Contains) o un método
    de SQL directo (.raw(...))."""
    textos = [getattr(nodo, "arg", None), getattr(nodo, "value", None)]
    if any(isinstance(x, str) and x.endswith(LOOKUPS_DE_TEXTO) for x in textos):
        return True
    if getattr(nodo, "id", getattr(nodo, "attr", None)) in CLASES_DE_TEXTO:
        return True
    # Solo la llamada a un método: el argumento extra= del registro no es una comparación
    return (
        isinstance(nodo, ast.Call)
        and isinstance(nodo.func, ast.Attribute)
        and nodo.func.attr in METODOS_DE_SQL_DIRECTO
    )


def contar_comparaciones_de_texto(arbol):
    return sum(es_comparacion_de_texto(nodo) for nodo in ast.walk(arbol))


def busca_por_texto(arbol):
    return contar_comparaciones_de_texto(arbol) > 0


FORMAS_DE_BUSCAR = {
    "contains": "x.filter(nombre__contains=q)",
    "contains-diccionario": 'x.filter(**{"nombre__contains": q})',
    "icontains": "x.filter(nombre__icontains=q)",
    "icontains-diccionario": 'x.filter(**{"nombre__icontains": q})',
    "startswith": "x.filter(nombre__startswith=q)",
    "istartswith": "x.filter(nombre__istartswith=q)",
    "endswith": "x.filter(nombre__endswith=q)",
    "iendswith": "x.filter(nombre__iendswith=q)",
    "regex": "x.filter(nombre__regex=q)",
    "iregex": "x.filter(nombre__iregex=q)",
    "search": "x.filter(nombre__search=q)",
    "trigram-similar": "x.filter(nombre__trigram_similar=q)",
    "trigram-word-similar": "x.filter(nombre__trigram_word_similar=q)",
    "trigram-strict-word-similar": "x.filter(nombre__trigram_strict_word_similar=q)",
    "Contains": "x.filter(Contains(nombre, q))",
    "lookups.Contains": "x.filter(lookups.Contains(nombre, q))",
    "IContains": "x.filter(IContains(nombre, q))",
    "StartsWith": "x.filter(StartsWith(nombre, q))",
    "IStartsWith": "x.filter(IStartsWith(nombre, q))",
    "EndsWith": "x.filter(EndsWith(nombre, q))",
    "IEndsWith": "x.filter(IEndsWith(nombre, q))",
    "Regex": "x.filter(Regex(nombre, q))",
    "IRegex": "x.filter(IRegex(nombre, q))",
    "RawSQL": 'x.filter(id__in=RawSQL("SELECT 1", []))',
    "SearchVector": 'x.annotate(v=SearchVector("nombre"))',
    "TrigramSimilarity": 'x.annotate(s=TrigramSimilarity("nombre", q))',
    "TrigramWordSimilarity": 'x.annotate(s=TrigramWordSimilarity(q, "nombre"))',
    "StrIndex": 'x.annotate(i=StrIndex("nombre", q))',
    "extra": 'x.extra(where=["true"])',
    "raw": 'x.raw("SELECT 1")',
    "execute": 'cursor.execute("SELECT 1")',
}


@pytest.mark.parametrize("codigo", FORMAS_DE_BUSCAR.values(), ids=FORMAS_DE_BUSCAR.keys())
def test_el_detector_ve_cada_forma_de_buscar_texto(codigo):
    # Scenario: Una copia escrita de otra forma también se detecta (TK-10, revisión de 2a78ed1, M3)
    arbol = ast.parse(codigo)
    assert busca_por_texto(arbol)
    assert contar_comparaciones_de_texto(arbol) == 1  # ninguna se cuenta 2 veces


@pytest.mark.parametrize(
    "codigo",
    [
        'logger.info("x", extra={"a": 1})',
        'orden.startswith("-")',
        'x.filter(nombre="a")',
        "x.filter(id__in=[1])",
    ],
    ids=["extra-del-registro", "startswith-de-python", "igualdad", "id-in"],
)
def test_el_detector_no_ve_lo_que_no_busca_texto(codigo):
    assert not busca_por_texto(ast.parse(codigo))


def test_la_busqueda_del_catalogo_tiene_exactamente_2_comparaciones():
    # Scenario: Una copia escrita de otra forma también se detecta: una tercera comparación, en el
    # mismo archivo, no la ve test_una_sola_busqueda_por_texto
    assert contar_comparaciones_de_texto(codigo_de_las_apps()["catalogo/selectors.py"]) == 2


def test_una_sola_busqueda_por_texto():
    # panel.py es la búsqueda por palabras de /admin/ (ADR-0017). Si un ticket agrega una búsqueda
    # sobre otra tabla, o SQL directo (.raw, .execute...) aunque no busque texto, su archivo se suma
    # aquí; la de Medicamentos se reutiliza
    codigo = codigo_de_las_apps()
    con_busqueda = {ruta for ruta, arbol in codigo.items() if busca_por_texto(arbol)}
    # reportes/selectors.py suma el mes con SQL directo (TK-08); no busca texto
    assert con_busqueda == {"catalogo/selectors.py", "panel.py", "reportes/selectors.py"}
    # Cuenta llamadas, y la única es el execute de su SQL directo: así una copia de la búsqueda con
    # el ORM no pasa inadvertida. No ve un LIKE escrito dentro del texto del SQL
    assert contar_comparaciones_de_texto(codigo["reportes/selectors.py"]) == 1
    (existencias,) = [
        n
        for n in ast.walk(codigo["inventario/selectors.py"])
        if isinstance(n, ast.FunctionDef) and n.name == "buscar_existencias"
    ]
    llamadas = {
        n.func.id
        for n in ast.walk(existencias)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    }
    assert "medicamentos_por_texto" in llamadas


def test_el_selector_del_catalogo_no_importa_de_inventario():
    # Al revés sí: si los 2 se importaran uno al otro, la aplicación no arrancaría
    importados = set()
    for nodo in ast.walk(codigo_de_las_apps()["catalogo/selectors.py"]):
        if isinstance(nodo, ast.Import):
            importados |= {a.name for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom):
            importados |= {f"{nodo.module or ''}.{a.name}" for a in nodo.names}
    assert "apps.expresiones.normalizar" in importados  # control: la lista no está vacía
    assert not [m for m in importados if "inventario" in m]


# ---------- Plan de ejecución (lento) ----------


def cargar_catalogo_grande():
    """5000 Medicamentos vigentes, cada uno con su principio activo, y las estadísticas al día: así
    el planificador elige por costo, sin apagar enable_seqscan."""
    ejecutar_sql(
        "INSERT INTO principio_activo (nombre) "
        "SELECT 'Principio ' || md5('p' || n) FROM generate_series(1, 5000) n"
    )
    ejecutar_sql(
        "INSERT INTO medicamento (nombre_comercial, tipo, presentacion_id, concentracion) "
        "SELECT 'Marca ' || md5('m' || n), 'GENERICO', (SELECT min(id) FROM presentacion), '1 mg' "
        "FROM generate_series(1, 5000) n"
    )
    ejecutar_sql(
        "INSERT INTO medicamento_principio_activo (medicamento_id, principio_activo_id) "
        "SELECT m.id, p.id FROM "
        "(SELECT id, row_number() OVER (ORDER BY id) AS n FROM medicamento "
        "WHERE left(nombre_comercial, 6) = 'Marca ') m JOIN "
        "(SELECT id, row_number() OVER (ORDER BY id) AS n FROM principio_activo "
        "WHERE left(nombre, 10) = 'Principio ') p USING (n)"
    )
    # Lo que hace el autovacuum después de una carga: sin esto, las filas nuevas siguen en la lista
    # pendiente de cada índice GIN, y leerla cuesta más que recorrer la tabla
    for indice in ("ix_medicamento_nombre_trgm", "ix_principio_activo_trgm"):
        ejecutar_sql("SELECT gin_clean_pending_list(%s::regclass)", [indice])
    ejecutar_sql("ANALYZE medicamento, principio_activo, medicamento_principio_activo, existencia")


@pytest.mark.lento
@pytest.mark.parametrize(
    "buscar", [buscar_medicamentos, buscar_existencias], ids=["medicamentos", "existencias"]
)
def test_con_un_catalogo_grande_se_eligen_los_indices_trigram(datos_demo, buscar):
    cargar_catalogo_grande()
    consulta = buscar(q="losartan")
    assert len(consulta) == 3  # control
    plan = consulta.explain()
    assert "ix_medicamento_nombre_trgm" in plan, plan
    assert "ix_principio_activo_trgm" in plan, plan
