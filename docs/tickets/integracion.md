# Integración de TK-01, TK-02 y TK-03

> **Readme:** sección 6, "Orden de ejecución", "Puntos de integración" y "Prueba de integración final".
>
> **Quién la hace:** quien integra el último de los 3 tickets (normalmente TK-03), en su rama, después de `git rebase main` y antes del *merge*. Desde entonces la prueba corre en CI en cada PR.

**Objetivo:** demostrar que las 3 capas funcionan juntas. Lo que registra el servicio (TK-02), guardado con las reglas y permisos de la base (TK-01), aparece correctamente en la pantalla (TK-03), y los saldos siguen cuadrando con los movimientos.

---

## 1. Antes de empezar

```bash
git switch main && git pull
git log --oneline -5          # deben estar los merges de TK-01 y TK-02
git switch feature/TK-03-pantalla-existencias
git rebase main               # resuelve conflictos con las reglas de "Archivos que tocan varios tickets"

while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }
dpsql() { docker compose exec db psql -U app_owner -d "$POSTGRES_DB" "$@"; }
```

Comprueba los puntos de integración antes de escribir la prueba:

| # | Comprobación | Comando | Esperado |
|---|---|---|---|
| 1 | Los *fixtures* de TK-01 existen | `dtest --fixtures apps/inventario \| grep -E "datos_demo\|como_app_user"` | Aparecen los 2 |
| 2 | Una sola vía de escritura (ADR-0011): fuera de los tests y las migraciones, solo `apps/inventario/services.py` crea o cambia Movimientos y Existencias con el ORM | `git grep -nE "(Movimiento\|Existencia)\.objects\.(create\|bulk_create\|update)" -- app/apps ':!*/tests/*' ':!*/migrations/*'` (ver la nota debajo de la tabla) | 2 líneas, las 2 de `apps/inventario/services.py`: `Existencia.objects.bulk_create(` y `Movimiento.objects.create(`. Ningún otro archivo, tampoco `apps/conteos/services.py` (TK-06): el conteo solo lee el saldo y nunca lo ajusta (ADR-0015). No detecta un `save()` sobre una instancia ni SQL escrito a mano: eso lo cubren la revisión del PR y la conciliación vacía |
| 3 | Las migraciones están en orden y sin huecos | `dj showmigrations inventario conteos accounts` | Todas con `[X]`, sin duplicados de número |
| 4 | Los grupos tienen los permisos | `dj shell -c "from django.contrib.auth.models import Group; print(sorted(Group.objects.get(name='Solo lectura').permissions.values_list('codename', flat=True)))"` | Incluye `view_existencia` |

> **Los comandos de la tabla llevan `\|`** porque en Markdown el `|` separa columnas. En la terminal se escriben con `|` simple. La comprobación 2, lista para copiar:
>
> ```bash
> git grep -nE "(Movimiento|Existencia)\.objects\.(create|bulk_create|update)" -- app/apps ':!*/tests/*' ':!*/migrations/*'
> # app/apps/inventario/services.py:117:    Existencia.objects.bulk_create(
> # app/apps/inventario/services.py:152:    movimiento = Movimiento.objects.create(**campos)
> ```

---

## 2. La prueba: `app/apps/inventario/tests/test_integracion.py`

```python
"""Prueba de integración de TK-01 + TK-02 + TK-03 (readme, sección 6).

Cada escenario registra movimientos con services.py (TK-02), sobre el esquema y los
permisos de app_user (TK-01), y comprueba lo que muestra la pantalla de existencias (TK-03).
"""

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.inventario import services
from apps.inventario.exceptions import ExistenciaInsuficiente
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql

pytestmark = pytest.mark.integracion
URL = reverse("inventario:existencias")
HTMX = {"HX-Request": "true"}


@pytest.fixture
def cliente(client, como_app_user):
    """Navegador de consulta.demo. Toda la base se usa como app_user (punto de integración 4)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar():
    """Punto de integración 8: los saldos siempre son la suma de los movimientos."""
    yield
    assert ejecutar_sql("SELECT count(*) FROM v_conciliacion_existencia") == [(0,)]


def pantalla(cliente, **filtros) -> list[tuple[int, str, Decimal]]:
    """Lo que la pantalla de existencias (TK-03) muestra con esos filtros."""
    respuesta = cliente.get(URL, filtros, headers=HTMX)
    assert respuesta.status_code == 200
    return [
        (e.entidad_id, e.medicamento.nombre_comercial, e.saldo)
        for e in respuesta.context["existencias"]
    ]


def test_lo_que_registra_el_servicio_aparece_en_la_pantalla(cliente, demo):
    carmen = demo.carmen.pk
    assert pantalla(cliente, entidad=carmen) == [
        (carmen, "Eutirox", 33), (carmen, "Exelon", 3), (carmen, "Paracetamol", 14),
    ]

    services.registrar_entrada(
        usuario=demo.operador, destino=demo.carmen, medicamento=demo.med["Eutirox"],
        cantidad="30", origen_entrada="FAMILIAR", entregado_por="Rosa Torres",
    )
    services.transferir(
        usuario=demo.operador, origen=demo.hogar, destino=demo.carmen,
        medicamento=demo.med["Omeprazol"], cantidad="0.5",
    )

    assert pantalla(cliente, entidad=carmen) == [
        (carmen, "Eutirox", 63), (carmen, "Exelon", 3),
        (carmen, "Omeprazol", Decimal("0.5")), (carmen, "Paracetamol", 14),
    ]
    html = cliente.get(URL, {"entidad": carmen}, headers=HTMX).content.decode()
    assert "0.5 dosis" in html                                  # filtro dosis de TK-03


def test_una_baja_rechazada_no_cambia_la_pantalla(cliente, demo):
    with pytest.raises(ExistenciaInsuficiente):
        services.dar_de_baja(
            usuario=demo.operador, origen=demo.maria, medicamento=demo.med["Atorvastatina"],
            cantidad=5, motivo=demo.motivo["CONSUMO"],
        )
    assert pantalla(cliente, q="atorvastatina") == [(demo.maria.pk, "Atorvastatina", 1)]


def test_lo_agotado_solo_aparece_con_incluir_sin_saldo(cliente, demo):
    services.dar_de_baja(
        usuario=demo.operador, origen=demo.maria, medicamento=demo.med["Atorvastatina"],
        cantidad=1, motivo=demo.motivo["CONSUMO"],
    )
    assert pantalla(cliente, q="atorvastatina") == []
    assert pantalla(cliente, q="atorvastatina", incluir_sin_saldo="on") == [
        (demo.maria.pk, "Atorvastatina", 0),
    ]
    html = cliente.get(URL, {"q": "atorvastatina", "incluir_sin_saldo": "on"}, headers=HTMX)
    assert "Agotado" in html.content.decode()


def test_una_correccion_se_refleja_en_la_pantalla(cliente, demo):
    entrada = services.registrar_entrada(
        usuario=demo.operador, destino=demo.carmen, medicamento=demo.med["Eutirox"],
        cantidad="30", origen_entrada="FAMILIAR", entregado_por="Rosa Torres",
    )
    services.corregir(usuario=demo.operador, movimiento=entrada)

    assert (demo.carmen.pk, "Eutirox", 33) in pantalla(cliente, entidad=demo.carmen.pk)
    assert Movimiento.objects.filter(corrige_a=entrada).count() == 1


def test_el_ultimo_movimiento_actualiza_la_fecha_de_la_pantalla(cliente, demo):
    antes = cliente.get(URL, {"entidad": demo.carmen.pk}, headers=HTMX).context["existencias"]
    fecha_antes = next(e.actualizado_en for e in antes if e.medicamento.nombre_comercial == "Exelon")

    services.registrar_entrada(
        usuario=demo.operador, destino=demo.carmen, medicamento=demo.med["Exelon"],
        cantidad="7", origen_entrada="FAMILIAR", entregado_por="Rosa Torres",
    )
    despues = cliente.get(URL, {"entidad": demo.carmen.pk}, headers=HTMX).context["existencias"]
    exelon = next(e for e in despues if e.medicamento.nombre_comercial == "Exelon")
    assert exelon.saldo == 10
    assert exelon.actualizado_en > fecha_antes
```

> Los escenarios usan `entidad_id` en lugar del nombre mostrado, para no depender del formato de `Entidad.__str__`.

> **Ampliación de TK-04 (flujo por HTTP):** TK-04, la primera pantalla que escribe, agregó al final de `test_integracion.py` 2 escenarios que registran desde los formularios con el cliente de pruebas, como `operador.demo` y `app_user`: formulario → `services.py` → base → pantalla de Existencias → `v_conciliacion_existencia` (readme, sección 6, prueba de integración, escenarios 6 y 7). `test_lo_que_se_registra_en_los_formularios_aparece_en_la_pantalla` registra una entrada de 30 Eutirox a Carmen y la corrige desde el historial (la pantalla muestra 63 y después 33), y `test_una_baja_rechazada_en_el_formulario_no_cambia_nada` intenta dar de baja 5 Atorvastatina de María (el formulario responde con el error y la pantalla sigue mostrando 1).

> **Ampliación de TK-06 (del conteo a la baja):** el servicio del conteo agregó el escenario 8 (readme, sección 6, prueba de integración), `test_una_diferencia_del_conteo_se_resuelve_con_una_baja`: `conteos/services.py` → base (*triggers* del conteo y columna generada) → `inventario/services.py` → pantalla de Existencias → `v_conciliacion_existencia`. En el conteo 2 se capturan 18 Losartán contra 20 registradas y se cierra: la pantalla sigue mostrando 20 en el Hogar, porque el conteo no ajusta (ADR-0015). Una baja de 2 con motivo `MERMA` y la nota "Diferencia del conteo #2" la deja en 18, y el renglón conserva 20 registradas y diferencia −2 como evidencia. Importa `apps.conteos.services` dentro del test, para que el rojo de TK-06 no tumbe los 7 escenarios anteriores. El código está en la [guía de TK-06](TK-06-servicio-conteos.md), sección 3.5.

> **Ampliación de TK-07 (las pantallas del conteo):** las pantallas que escriben en el conteo agregaron el escenario 9 (readme, sección 6, prueba de integración), `test_el_conteo_se_resuelve_desde_sus_pantallas`: pantallas del conteo → `conteos/services.py` → base → formulario de baja de TK-04 → `inventario/services.py` → pantalla de Existencias → `v_conciliacion_existencia`. Como `operador.demo` y `app_user`, y sin HTMX (*Post/Redirect/Get*), captura 18 Losartán en el conteo 2 desde `conteos:captura` y lo cierra desde `conteos:cierre`: la pantalla sigue mostrando 20 en el Hogar, porque el conteo no ajusta (ADR-0015). Después abre la baja que ofrece el renglón (`Fila.url_resolver`: el formulario de TK-04 ya llenado, punto de integración 15) y la guarda con motivo `MERMA` y la nota "Diferencia del conteo #2": la pantalla muestra 18, y el renglón conserva 20 registradas y diferencia −2 como evidencia. Resuelve las rutas del conteo e importa sus modelos dentro del test, para que el rojo de TK-07 no tumbe los 8 escenarios anteriores. El código está en la [guía de TK-07](TK-07-pantallas-conteo.md), sección 3.8. Desde la ronda 3 de ajustes de TK-07 (`tk-07-ajustes-revision-3`), la baja se guarda por el enlace del renglón, que lleva `siguiente`: la respuesta es `302` a `/conteos/2/`, y el renglón dice "Movimientos registrados: 2 de 2 dosis · completo".

> **Ampliación de TK-05 (la API y la pantalla):** la API de existencias agregó el escenario 10 (readme, sección 6, prueba de integración), `test_la_api_y_la_pantalla_coinciden_despues_de_una_entrada`: `inventario/services.py` → base → `GET /api/v1/existencias` y pantalla de Existencias → `v_conciliacion_existencia`. Después de una entrada de 30 Eutirox a Carmen, la API y la pantalla muestran los mismos renglones (Eutirox 63, Exelon 3 y Paracetamol 14). Llama a `reverse("api:existencias")` dentro del test, para que el rojo de TK-05 no tumbe los escenarios anteriores. El código está en la [guía de TK-05](TK-05-api-existencias.md), sección 3.5.

> **Ampliación de TK-10 (una sola búsqueda):** la API de medicamentos agregó el escenario 11 (readme, sección 6, prueba de integración), `test_el_catalogo_y_las_existencias_encuentran_lo_mismo`: `inventario/services.py` → base → `GET /api/v1/medicamentos`, `GET /api/v1/existencias` y pantalla de Existencias → `v_conciliacion_existencia`. Hyzaar no tiene Existencias: "LOSARTÁN" lo encuentra en el catálogo, pero no en la pantalla. Después de una entrada de 30 Hyzaar a Carmen, las 3 consultas encuentran Cozaar, Hyzaar y Losartán. El código está en la [guía de TK-10](TK-10-api-medicamentos.md), sección 3.4.

> **Ampliación de TK-08 (el reporte mensual):** el reporte agregó el escenario 12 (readme, sección 6, prueba de integración), `test_el_reporte_coincide_con_las_existencias`. Carmen recibe 30 Eutirox y se le da de baja 1.5 por rotura. El Hogar le transfiere 9 Omeprazol, y la transferencia se corrige. El reporte del mes real termina en Eutirox 61.5 y Omeprazol 0 para Carmen. Sus renglones con saldo son los mismos, y en el mismo orden, que dan `GET /api/v1/existencias` y la pantalla, y `v_conciliacion_existencia` queda vacía. El código está en la [guía de TK-08](TK-08-reporte-mensual.md), sección 3.3.

> **Ampliación de TK-09 (del formulario al reporte):** la pantalla del reporte agregó el escenario 13 (readme, sección 6, prueba de integración), `test_lo_registrado_en_los_formularios_sale_en_el_reporte`. `operador.demo` registra en los formularios una entrada de 7.5 Eutirox para Carmen y una baja de 2 por rotura, y corrige la baja. `consulta.demo` lo ve en el reporte del mes real: 33 + 9.5 − 2 = 40.5, con "Incluye correcciones". El saldo final es la Existencia, y `v_conciliacion_existencia` queda vacía. El código está en la [guía de TK-09](TK-09-pantalla-reporte.md), sección 3.6.

> **Ampliación de TK-11 (del cierre a la hoja impresa):** el conteo impreso agregó el escenario 14 (readme, sección 6, prueba de integración), `test_el_conteo_cerrado_se_imprime_con_lo_que_nadie_conto`. `operador.demo` cierra el conteo 2 desde su pantalla sin contar Losartán ni Tempra, y después registra en el formulario una entrada de 2 Ventolin al Hogar. `consulta.demo` abre el conteo: Losartán (20) y Tempra (0) dicen "No se realizó el conteo" en la pantalla y en la hoja, Ventolin no sale, y `v_conciliacion_existencia` queda vacía. El código está en la [guía de TK-11](TK-11-conteo-impreso.md), sección 3.4.

---

## 3. Verificación completa sobre una instalación desde cero

Simula lo que pasará en el servidor del hogar: base nueva, migraciones como `app_owner`, la aplicación como `app_user`.

```bash
# 1. Instalación limpia (borra tu base de desarrollo)
docker compose down -v && docker compose up -d --build
./scripts/migrate.sh
docker compose cp app/fixtures/mock/. db:/tmp/mock/
dpsql -v ON_ERROR_STOP=1 -f /tmp/mock/cargar_mock.sql      # resumen: 28 movimientos, 13 existencias...

# 2. Calidad y suite completa (los 3 tickets + integración)
docker compose exec web ruff check . && docker compose exec web ruff format --check .
dj makemigrations --check --dry-run                          # No changes detected
dtest -q -m "not e2e"                                         # todo en verde (los e2e, en el paso 3)
dtest apps/inventario/tests/test_integracion.py -v           # los 14 escenarios en PASSED (5 de TK-03, 2 de TK-04, 1 de TK-06, 1 de TK-07, 1 de TK-05, 1 de TK-10, 1 de TK-08, 1 de TK-09 y 1 de TK-11)

# 3. Extremo a extremo en Chromium
# Van aparte: con el resto de la suite, desde el segundo e2e falta el Hogar, y piden DJANGO_ALLOW_ASYNC_UNSAFE
docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" \
    -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e e2e/ -q

# 4. Prueba de humo: servicio (TK-02) → base (TK-01) → pantalla (TK-03)
dj shell -c "
from apps.inventario import services
from apps.entidades.models import Entidad
from apps.catalogo.models import Medicamento
from apps.accounts.models import Usuario
services.transferir(usuario=Usuario.objects.get(username='operador.demo'),
                    origen=Entidad.objects.get(tipo='HOGAR'), destino=Entidad.objects.get(pk=103),
                    medicamento=Medicamento.objects.get(nombre_comercial='Paracetamol'), cantidad=10)
"
BASE=https://localhost; JAR=/tmp/hogar.cookies; CURL="curl -s -k"
login() { rm -f "$JAR"; $CURL -c "$JAR" "$BASE/accounts/login/" -o /dev/null
  local csrf; csrf=$(awk '$6 == "csrftoken" { print $7 }' "$JAR")
  $CURL -b "$JAR" -c "$JAR" -o /dev/null -w "login: %{http_code}\n" -X POST "$BASE/accounts/login/" \
    -H "Referer: $BASE/accounts/login/" --data-urlencode "csrfmiddlewaretoken=$csrf" \
    --data-urlencode "username=$1" --data-urlencode "password=$2"; }
login consulta.demo 'DemoLectura2026!'                                    # login: 302
$CURL -b "$JAR" -H "HX-Request: true" "$BASE/existencias/?entidad=103&q=paracetamol" | grep -o '24 dosis' | head -1
# 24 dosis   (14 + 10)
$CURL -b "$JAR" -H "HX-Request: true" "$BASE/existencias/?q=paracetamol" | grep -o '70 dosis' | head -1
# 70 dosis   (Hogar: 80 - 10)

# 4b. Prueba de humo de TK-04: formulario (TK-04) → servicio (TK-02) → base (TK-01), con login() de arriba
login operador.demo 'DemoEscritura2026!'                                  # login: 302
csrf=$(awk '$6 == "csrftoken" { print $7 }' "$JAR")
consumo=$(docker compose exec -T db psql -U app_owner -d "$POSTGRES_DB" -tAc \
    "SELECT id FROM motivo_baja WHERE clave = 'CONSUMO'")
# 5 Atorvastatina (id 9) de María (101), que tiene 1
$CURL -b "$JAR" -X POST "$BASE/inventario/bajas/" \
    -H "Referer: $BASE/inventario/bajas/" --data-urlencode "csrfmiddlewaretoken=$csrf" \
    -d origen=101 -d medicamento=9 -d cantidad=5 -d motivo_baja="$consumo" \
    | grep -o 'Existencia insuficiente: hay 1 dosis disponible.'
# Existencia insuficiente: hay 1 dosis disponible.   (y ningún movimiento nuevo)
login consulta.demo 'DemoLectura2026!'                                    # login: 302
$CURL -b "$JAR" -o /dev/null -w "%{http_code}\n" "$BASE/inventario/bajas/"
# 403   (Solo lectura no abre los formularios)

# 5. La aplicación no puede reescribir el historial y todo cuadra
docker compose exec db psql -U app_user -d "$POSTGRES_DB" -c 'DELETE FROM movimiento'
# ERROR:  permission denied for table movimiento
dpsql -c 'SELECT count(*) FROM v_conciliacion_existencia'               # 0
```

---

## 4. Lista de integración (en el PR del último ticket)

- [ ] `git rebase main` sin conflictos pendientes; las reglas de "Archivos que tocan varios tickets" se respetaron.
- [ ] Los puntos de integración de la sección 6 siguen como están documentados; si alguno cambió, el readme está actualizado.
- [ ] `test_integracion.py` está en el repositorio y pasa en CI.
- [ ] Los 5 comandos de la sección 3 (y el 4b de TK-04) dan el resultado esperado; la salida de los pasos 2 y 4 está en la descripción del PR.
- [ ] El guion de demo de la sección 3.4 (pasos 1, 2, 3 y 5) se puede hacer en la pantalla nueva.

## 5. Si algo no integra

| Síntoma | Punto de integración | Qué revisar |
|---|---|---|
| La pantalla responde `403` a todos | 5 | Migración `inventario/0003_permisos_grupos` aplicada y el `permission_required` de la vista |
| `permission denied for table movimiento` al registrar | 4 | Algún `select_for_update()` o `update()` sobre `Movimiento` en `services.py` |
| La pantalla no muestra un movimiento recién registrado | 2 | El servicio actualiza `existencia` en la misma transacción; el selector no filtra de más (por ejemplo, `medicamento__activo`) |
| `v_conciliacion_existencia` no está vacía | 2 y 8 | Algún código fuera de `services.py` escribió en `existencia`; comando 2 de la sección 1 |
| `fixture 'demo' not found` en TK-03 | 7 | El `conftest.py` de `main` (TK-01) y que TK-03 no lo haya sobrescrito al resolver conflictos |
| Dos migraciones con el mismo número | — | Renumera la de tu rama después del *rebase* y vuelve a ejecutar `./scripts/migrate.sh` |
| El escenario 8 falla con `InternalError: El conteo 2 está cerrado` | 12 | El servicio del conteo no bloqueó y releyó el conteo antes de mirar su estado (guía de TK-06, sección 0.3) |
| Después del escenario 8, el saldo del Hogar cambió al cerrar el conteo | 2 | Algún código de `conteos` escribió en `existencia`: el conteo nunca ajusta (ADR-0015) |
