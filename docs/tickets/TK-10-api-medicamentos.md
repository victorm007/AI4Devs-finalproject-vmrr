# TK-10 · Guía paso a paso: API de medicamentos (`GET /api/v1/medicamentos`)

> **Ticket:** [readme, sección 6, TK-10](../../readme.md#6-tickets-de-trabajo) · **Tipo:** backend (API REST de solo lectura; sin modelos, migraciones ni dependencias nuevas) · **Estimación:** 1 punto · **Rama:** la de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-10-api-medicamentos` solo si se empieza desde `main` (`CLAUDE.md`, Git)
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en el ticket, en HU-02 (sección 5), en la sección 4 (la API) y en ADR-0017 y ADR-0019. El contrato es `docs/api/openapi.yaml`: si el código y el contrato no coinciden, manda el contrato. Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **provee** el punto 21 (la búsqueda por texto del catálogo) y **consume** los puntos 4, 6, 7 y 20, y el escenario 11 también el 2 y el 8. Del punto 20 cambia 1 cosa: cada parámetro da un solo error. Cambia por dentro el punto 9 (`buscar_existencias`), sin cambiar su firma ni sus resultados. Amplía la prueba de integración de [`integracion.md`](integracion.md) con el escenario 11.

> ✅ **Ticket implementado el 2 de diciembre de 2026** (cambio de OpenSpec `tk-10-api-medicamentos`), sin desviaciones. Esta vez sí se corrieron `verificar.py` y la prueba de humo con curl.
>
> ✅ **Ticket cerrado el 2 de diciembre de 2026** (`2a78ed1`, `e230e75` y `01c6ac2`), con el CI de `01c6ac2` en verde. La revisión se atendió en el cambio `tk-10-ajustes-revision`, que agregó tests a 3 archivos y cambió `_errores_de_campo`: los errores sin campo salen todos.

> ✅ **El código de esta guía ya se ejecutó** el 2 de diciembre de 2026, paso por paso, en una copia limpia de `81e693f` con su propia base de pruebas. La copia está fuera del repositorio.
>
> | Qué | Resultado |
> |---|---|
> | Los "Comprueba" de los pasos 0 a 3 | Como dice la guía |
> | Comando 1 de la sección 5 | `verificar.py` no; sí sus 4 comprobaciones de ruff y djLint, en verde |
> | Comando 2 | 1165 en verde (13 lentos) y 1 omitido |
> | Comando 3 | 99.62 % y 100 %; la general del CI, 99.11 % |
> | Comandos 4, 5 y 6 | Como dice la guía. Redocly y OpenSpec se corrieron con `npx`, y las 8 specs pasan después de archivar |
> | Comandos 7 y 8 | 44 e2e y 11 escenarios en verde |
> | Las 3 roturas del contrato (sección 3.5) | El test falla en las 3 |
> | Prueba de humo con curl | **No se corrió** |
>
> Al final se agregaron `activo=1` y `activo=0` a un test y se corrigió una cita en un texto de OpenSpec. Después de eso se repitieron ruff, djLint, los comandos 4, 5 y 6, los 239 tests de la API y del catálogo, y toda la suite sin los lentos ni los e2e (1152 en verde). Lo demás es de antes de ese cambio.
>
> Aun así, `implementar-ticket` sigue su orden completo: tests, rojo, huella, verde.

**Resultado al terminar:**
- **El catálogo, por API.** `GET /api/v1/medicamentos` busca por nombre comercial o principio activo, sin acentos, y filtra por tipo, presentación, principio activo y vigencia, con orden y paginación.
- **Una sola búsqueda por texto.** Pasa de `inventario` a `catalogo`, porque busca Medicamentos. La usan la pantalla de Existencias, la API de existencias y la de medicamentos.
- **Salvaguardas.** Si un cambio hace que la búsqueda deje de usar sus índices, un test falla en cada PR.
- **Una prueba final** (escenario 11). Después de una entrada, la API de medicamentos, la de existencias y la pantalla encuentran lo mismo.

---

## 0. Antes de empezar

### 0.1 Lee primero (30 min)

| Qué | Dónde |
|---|---|
| HU-02: reglas y criterios de la búsqueda | readme, sección 5 |
| TK-10 y los puntos de integración 6, 7, 9, 20 y 21 | readme, sección 6 (Ticket 10) |
| La API: convenciones, sesión, errores, `GET /medicamentos` y los casos 7 a 11 | readme, secciones 4.1 a 4.6 |
| La operación `listarMedicamentos` y los esquemas `PaginaMedicamentos`, `Medicamento`, `Presentacion` y `PrincipioActivo` | `docs/api/openapi.yaml` (busca `/medicamentos:`) |
| La base que reutilizas | `app/apps/api/` y la guía de TK-05, secciones 0.3 (las 5 trampas de DRF) y 0.6 |
| La búsqueda que vas a mover | `app/apps/inventario/selectors.py` (TK-03) |
| ADR-0017 (búsqueda sin acentos), ADR-0018 (índices), ADR-0019 (API de solo lectura), ADR-0021 (permisos en el servidor) y ADR-0022 (sesión de Django) | `docs/adr/` |
| Django: `union()` y `Prefetch` | <https://docs.djangoproject.com/es/5.2/ref/models/querysets/> (10 min) |

### 0.2 Requisitos previos

- TK-05 cerrado, con sus revisiones (`ead6d97`).
- TK-03 (la búsqueda), HB-05 (los índices) y TK-01 (`datos_demo`, `demo` y `como_app_user`) integrados.
- El mock cargado en tu base de desarrollo, para la prueba de humo: `make mock`, en una base recién migrada. Si se niega, lee la nota del candado en la sección 5 de la guía de TK-05.
- **Nunca en paralelo con otro ticket que cambie `app/apps/api/`,** sobre todo TK-08 (sección 1.1). Las guías sí se pueden escribir a la vez.
- **Los tests lentos en verde antes de tocar nada.** Anota el resultado: es con lo que compararás al final.

```bash
git branch --show-current     # si dice main: git pull y git switch -c feature/TK-10-api-medicamentos
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }
dpsql() { docker compose exec db psql -U app_owner -d "$POSTGRES_DB" "$@"; }

ls app/apps/catalogo/selectors.py                # No such file or directory   (lo crea este ticket)
git grep -n "def normalizar" -- app/apps         # 1 línea: app/apps/inventario/selectors.py   (el paso 1 la mueve)
dpsql -tAc "SELECT count(*) FROM medicamento WHERE activo"     # 15   (el mock recién cargado)
dtest apps -q -m lento                           # 11 en verde, antes de empezar
dtest apps/inventario apps/api apps/conteos -q -m "not lento"     # todo en verde
```

> La línea que exporta `.env` lleva las contraseñas: los cuidados de la guía de TK-05, sección 0.2, valen aquí igual.

**Cambio de OpenSpec** (`implementar-ticket`): `tk-10-api-medicamentos`, con la línea `**Historia:** HU-02 · **Ticket:** TK-10 · **Épica:** EP-03`. Las *capabilities*:
- **`api` (ADDED):** la consulta de Medicamentos, sus parámetros y su respuesta, con un *Scenario* por criterio de aceptación. Y **MODIFIED** "Parámetros validados en un solo 400", con los *Scenarios* de los pendientes 2 y 5 de la sección 0.3.
- **`catalogo` (ADDED):** "Una sola búsqueda por texto del catálogo", con los *Scenarios* de las salvaguardas y el del escenario 11. Y **MODIFIED** "Principios activos en la pantalla del medicamento", por el pendiente 3 de la sección 0.3.

**Los textos que cambian,** ya comprobados en una copia con `openspec validate --strict` y con el archivado (las 8 specs pasan). Un MODIFIED copia el requisito completo, con todos sus *Scenarios*, y solo cambia esto:

| Requisito | Qué cambia |
|---|---|
| `api`, "Parámetros validados en un solo 400" | El texto dice "antes de consultar **la base**" en lugar de "antes de consultar Existencias", y se agregan 2 *Scenarios* |
| `catalogo`, "Principios activos en la pantalla del medicamento" | Se quitan las 2 últimas frases del texto (queda en 345 caracteres). La primera ya está en el *Scenario* "La regla se puede reutilizar fuera del panel"; la segunda pasa a un *Scenario* nuevo |

```markdown
#### Scenario: Un parámetro que falla por 2 motivos (TK-10, criterio 6)

- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta con un `q` de más de 100 caracteres que además lleva un carácter nulo
- **THEN** recibe `400` con un solo error de `q`, `LONGITUD_INVALIDA`

#### Scenario: Un error de campo sin lista (TK-10, criterio 12)

- **GIVEN** un error de validación de un campo que llega como un solo texto y no como una lista
- **WHEN** lo recibe el manejador de errores
- **THEN** responde `400 VALIDACION` con ese error en `errores[]`, y no `500`

#### Scenario: La API de la V2 exige lo mismo (TK-10, pendiente 3)

- **GIVEN** el contrato de `POST` y `PATCH /medicamentos`, que son de la V2
- **WHEN** se valida una lista vacía contra el esquema de `principios_activos_ids`
- **THEN** la rechaza
- **AND** el contrato dice que el error es `errores[].codigo = CAMPO_VACIO`, con el mismo mensaje del panel
```

Los textos de los 2 requisitos nuevos:

```markdown
### Requirement: Consulta de Medicamentos

`GET /api/v1/medicamentos` DEBE (MUST) devolver los Medicamentos del catálogo, paginados y con la forma de `PaginaMedicamentos`, a cualquier usuario con sesión. Filtra por `q`, `principio_activo_id`, `tipo`, `presentacion_id` y `activo` (`true` si se omite), y ordena por `nombre_comercial` o `creado_en`, en los 2 sentidos.

### Requirement: Una sola búsqueda por texto del catálogo

La búsqueda por texto de Medicamentos DEBE (MUST) vivir en `catalogo/selectors.py` y usarse desde la pantalla de Existencias y las 2 consultas de la API. El panel `/admin/` tiene la suya, por palabras (ADR-0017, precisión de HB-09). Cada rama DEBE (MUST) filtrar `activo` y comparar con `f_unaccent(lower(...))`, unidas con `UNION`, para que PostgreSQL use los índices trigram (ADR-0017).

#### Scenario: Las 3 consultas encuentran lo mismo (TK-10, criterio 15; escenario 11)

- **GIVEN** el mock cargado, una sesión de `consulta.demo` y la base usada como `app_user`
- **WHEN** se registra una entrada de 30 Hyzaar a Carmen y se busca "LOSARTÁN" en las 2 consultas de la API y en la pantalla de Existencias
- **THEN** las 3 encuentran Cozaar, Hyzaar y Losartán
- **AND** `v_conciliacion_existencia` queda vacía
```

Los demás *Scenarios* salen de los criterios de la ficha, uno por criterio. El del escenario 11 va en `catalogo` y no en `api`, como el 10, porque prueba que la búsqueda es una sola. Un requisito no pasa de 500 caracteres: `--strict` lo rechaza.

### 0.3 Pendientes que retoma este ticket

Vienen de [`pendientes.md`](pendientes.md), secciones TK-10, TK-13 (el 1) y "API V2 (sin ticket)" (el 4). Los números los usa el resto de la guía.

| Pendiente | Origen | Qué hace este ticket |
|---|---|---|
| 1. Swagger UI en `/api/v1/docs/` | Guía de TK-05, decisión 13 | **Sale a TK-13, fuera del MVP** (decisión 1). Decidido por el dueño del producto el 2 de diciembre de 2026 |
| 2. Un `q` de más de 100 caracteres con un carácter nulo da 2 errores de `q` | Implementación de TK-05 | **Se atiende:** `_errores_de_campo` deja el primer error de cada parámetro, como dice el requisito "un error por parámetro" |
| 3. `openspec validate --specs --strict` falla en `catalogo` por un requisito de 665 caracteres (el límite es 500) | Segunda revisión de TK-01 | **Se atiende,** porque este ticket toca esa spec: las 2 últimas frases del requisito pasan a un *Scenario*. Sin cambio de comportamiento |
| 4. Una ruta desconocida bajo `/api/v1/` responde el `404` HTML de Django | Guía de TK-05, decisión 15 | **Se queda igual** (decisión 2). Ya está en "API V2 (sin ticket)" |
| 5. Un error de campo sin lista, como `ValidationError({"mes": "texto"})`, rompe `_errores_de_campo` y da un `500`. Hoy ninguna consulta lo lanza, pero TK-08 podría | Revisión de `a602520`, nota 1 | **Se atiende:** la función acepta el error con lista o sin ella. Los errores anidados siguen siendo de la V2 |

### 0.4 Que la búsqueda no se vuelva lenta (lee esto antes de mover código)

La búsqueda por nombre es rápida porque usa el índice `ix_medicamento_nombre_trgm`. Ese índice solo contiene los Medicamentos vigentes (`WHERE activo`). Por eso la consulta **tiene que** filtrar `activo`: sin ese filtro, PostgreSQL no puede usarlo y lee la tabla completa.

**El peligro:** si el filtro se pierde al mover el código, los resultados siguen siendo correctos, porque `buscar_existencias` y `buscar_medicamentos` filtran `activo` por su cuenta. La búsqueda solo se vuelve lenta, y ningún test de resultados lo nota.

Antes de este ticket, solo lo notaba el `EXPLAIN` de TK-03, que es `lento`. Los `lento` no corren en los PR ni al lanzar el CI a mano (`workflow_dispatch`). El CI nocturno sí los corre, pero sobre la rama por omisión del repositorio, no sobre la de trabajo (GitHub ejecuta `schedule` solo ahí). En esta rama, nadie lo habría notado.

**Las 5 salvaguardas:**

| # | Salvaguarda | Cuándo corre |
|---|---|---|
| 1 | `test_la_busqueda_conserva_la_forma_que_usan_los_indices`: revisa el SQL de las 3 búsquedas. Cada rama lleva `activo` y `f_unaccent(lower(...))`, unidas con `UNION` y sin `OR` | **En cada PR** |
| 2 | `test_una_sola_busqueda_por_texto`: revisa el código de todas las apps; solo `catalogo/selectors.py` y el panel buscan con "contiene", y `buscar_existencias` llama a `medicamentos_por_texto`. `test_el_selector_del_catalogo_no_importa_de_inventario`: lo que dice su nombre | **En cada PR** |
| 3 | `test_con_un_catalogo_grande_se_eligen_los_indices_trigram`: con 5000 Medicamentos, PostgreSQL elige los 2 índices sin que el test le apague nada | Con `lento`, a mano |
| 4 | Los 2 `EXPLAIN` de TK-03, sin cambios | Con `lento`, a mano |
| 5 | Mover primero, sin cambiar nada más (paso 1), y ver en verde los tests que ya existían, sin editarlos (el escenario 11 es nuevo y sigue en rojo hasta el paso 3) | Al implementar |

**Comprobado rompiendo el código a propósito** (en la copia, un cambio a la vez):

| Rotura | ¿Falla en un PR? | ¿Fallan los lentos? |
|---|---|---|
| La rama del nombre pierde el filtro `activo` | Sí, la salvaguarda 1 | Sí |
| La rama del principio activo pierde el filtro `activo` | Sí, la salvaguarda 1 | No (ese índice no es parcial) |
| El nombre se busca sin `f_unaccent(lower())` | Sí, la salvaguarda 1 | Sí |
| `buscar_existencias` pide los dados de baja | Sí, 13 tests | Sí |
| La rama del nombre deja `activo=True` fijo | Sí, `test_activo_separa_los_vigentes_de_los_dados_de_baja` | No |
| `q` se usa sin normalizar | Sí, 7 tests | No |
| `UNION ALL` en lugar de `UNION` | Sí, la salvaguarda 1 | No (los resultados son los mismos) |
| Se quita el `id` del orden, el orden es por bytes, o los principios activos no van por `id` | Sí | No |
| Se quita el `Prefetch` o el `select_related` | Sí, los 2 `test_sin_n_mas_1` | No |
| `activo` sin `default=True` en la API | Sí, 12 tests | No |
| Otra app copia la búsqueda (con `filter()` o con un diccionario) | Sí, la salvaguarda 2 | No |
| `buscar_existencias` deja de llamar a `medicamentos_por_texto` | Sí, la salvaguarda 2 | No se corrió |
| `catalogo/selectors.py` importa de `inventario` (con `import` o con `from`) | Sí, la salvaguarda 2 | No |
| Salen todos los errores de un parámetro, o un error sin lista rompe la API | Sí, los 2 tests de `test_errores.py` | No |
| En `openapi.yaml`, se quita `minItems` de los 2 `principios_activos_ids` | Sí, los 2 casos de la sección 3.5 | No |
| En `openapi.yaml`, `codigo: CAMPO_VACIO` de esos 2 campos cambia por otro | Sí, los 2 casos de la sección 3.5 | No |
| En `openapi.yaml`, el mensaje de esos 2 campos cambia por otro | Sí, los 2 casos de la sección 3.5 | No |

**El margen del test con 5000 Medicamentos:** se corrió solo y en una base recién creada, 3 de 3 veces en verde. Con 5000 Medicamentos y 5000 principios activos, cada índice cuesta unas 16 veces menos que leer su tabla (86 contra 1401 y 86 contra 1385). Con 500 principios activos, el segundo margen era de solo 2.5 veces.

**El SQL es el mismo:** con `activo=True`, la consulta que genera el código nuevo es idéntica a la anterior, carácter por carácter.

### 0.5 Qué falla si se mueve mal

| Trampa | Qué pasa | Cómo se evita |
|---|---|---|
| Dejar `normalizar` en `inventario/selectors.py` | Los 2 `selectors.py` se importan uno al otro, y la aplicación no arranca | `normalizar` va a `apps/expresiones.py` |
| Quitar `normalizar` de `inventario/selectors.py` | Falla la importación en `conteos/selectors.py` y en los tests de TK-03 | `from apps.expresiones import normalizar as normalizar`. El "`as normalizar`" le dice a ruff que se exporta a propósito: sin él, marca `F401` |
| Mover `buscar_existencias` o cambiar cómo la llama la vista | Falla el test del `500` de TK-05, que sustituye `selectors.buscar_existencias` | No se toca: la vista sigue importando `selectors` de `inventario` |
| Probar índices con muchas filas recién insertadas | Las filas nuevas siguen en la lista pendiente del índice GIN, y PostgreSQL prefiere leer la tabla | `gin_clean_pending_list` antes de `ANALYZE`: es lo que hace el autovacuum |

### 0.6 Decisiones de diseño

1. **Swagger UI, a TK-13 y fuera del MVP.** Se revisaron `drf-spectacular` 0.30.0 y `drf-spectacular-sidecar` 2026.10.1. Su plantilla trae un bloque `<style>` en línea, que la CSP bloquea; el JavaScript de Swagger UI contiene un `new Function(`, que la CSP bloquearía si se ejecuta (sin comprobar); y las vistas necesitan `extend_schema`. Con eso pasa de 1 punto. El contrato se sigue leyendo en `openapi.yaml`. No contradice a ADR-0019: el ADR dice para qué se usa drf-spectacular, no que entre en el MVP.
2. **Una ruta desconocida bajo `/api/v1/` sigue dando el `404` HTML.** El contrato no la declara y ningún cliente del MVP la necesita. Un comodín taparía una ruta mal escrita en `urls.py`.
3. **La búsqueda vive en `catalogo/selectors.py`,** con un argumento `activo`. La alternativa era copiarla, y con el tiempo las 2 copias darían resultados distintos. `catalogo/selectors.py` no importa de `inventario`; el panel (`catalogo/admin.py`) sí lo hacía desde TK-01 y no cambia.
4. **Con `activo=false`, la rama del nombre no usa su índice,** que solo tiene los vigentes. Es aceptable: son pocos Medicamentos, y en el catálogo hay cientos. No se crea otro índice (ADR-0018).
5. **El orden por nombre usa `sin_acentos()`,** con `concentracion` e `id` de desempate. Sin el `id`, la paginación podría repetir o saltar renglones. `creado_en` lo necesita siempre: en el mock, todos tienen la misma fecha.
6. **Los principios activos de cada Medicamento van por `id`,** como el ejemplo del contrato (Hyzaar: Losartán y después Hidroclorotiazida).
7. **Un filtro que no existe da una lista vacía; uno vacío equivale a omitirlo; uno desconocido se ignora.** Igual que `GET /existencias`. `presentacion_id` acepta hasta 2^63 − 1 aunque la columna sea `smallint`: se comprobó que da una lista vacía y no un `500`.
8. **`activo` omitido o vacío es `true`.** El `default=True` es obligatorio: sin él, DRF no lo agrega a los datos validados.
9. **Un Medicamento sin principios activos** incumpliría el contrato (`minItems: 1`). La base no lo impide, pero el panel sí, y es la única vía de alta del MVP. No se filtra: es un límite aceptado, y un test fija que sale con la lista vacía.
10. **`medicamentos_por_texto` solo sirve dentro de `id__in`.** Es una `UNION`: Django no deja agregarle otro `.filter()`.
11. **Con un escenario nuevo, el 11.** Comprueba de punta a punta que las 3 consultas usan la misma búsqueda. Antes se había decidido no agregarlo, porque esta consulta no lee Existencias. Se cambió al revisar la guía: sin él, nada prueba juntas las 3 consultas después de una entrada. El 12 queda libre para TK-08.

### 0.7 Cómo funciona una petición (lee esto antes de programar)

```
GET /api/v1/medicamentos?q=paracetamol&pagina=1                 (cookie sessionid)
   │
   ├─ ConsultaApiMixin: ¿método distinto de GET o HEAD?  → 405
   ├─ SesionDjango + IsAuthenticated: ¿sin sesión?        → 401
   ├─ MedicamentosApi.get_queryset
   │    ConsultaMedicamentos valida TODOS los parámetros → 400, un error por parámetro
   │    buscar_medicamentos(q="paracetamol", activo=True, …)             (punto 21)
   │      └─ id__in = medicamentos_por_texto("paracetamol")
   │           nombre del Medicamento  ─┐
   │                                    ├─ UNION, cada rama con su índice trigram
   │           principio activo        ─┘
   ├─ PaginacionHogar: COUNT + la página
   ├─ MedicamentoSerializer: presentación y principios activos, sin N+1
   └─ no-store en la respuesta
200 {"total": 2, "pagina": 1, "por_pagina": 20, "resultados": [Paracetamol, Tempra]}
```

`buscar_existencias` (la pantalla y `GET /existencias`) llama a la misma `medicamentos_por_texto`. Así hay **una** búsqueda y 3 consultas que la usan:

```
pantalla de Existencias ─┐
                         ├─ buscar_existencias ──┐
GET /existencias ────────┘                       ├─ medicamentos_por_texto ─ PostgreSQL
GET /medicamentos ────────── buscar_medicamentos ┘
```

La vista no decide nada: valida los parámetros y llama al selector. La base de TK-05 ya resuelve la sesión, los errores, la paginación y `no-store`: no los vuelvas a escribir.

---

## 1. Archivos que vas a crear o modificar

```
app/apps/expresiones.py                         # MODIFICAR: recibe normalizar
app/apps/catalogo/selectors.py                  # NUEVO: medicamentos_por_texto y buscar_medicamentos
app/apps/inventario/selectors.py                # MODIFICAR: usa medicamentos_por_texto
app/apps/api/serializers.py                     # MODIFICAR: ConsultaConTexto, ConsultaMedicamentos, MedicamentoSerializer
app/apps/api/errores.py                         # MODIFICAR: un error por parámetro (pendientes 2 y 5)
app/apps/api/views.py                           # MODIFICAR: MedicamentosApi
app/apps/api/urls.py                            # MODIFICAR: la ruta medicamentos
app/apps/catalogo/tests/test_selectors.py       # NUEVO
app/apps/api/tests/test_views_medicamentos.py   # NUEVO
app/apps/api/tests/test_errores.py              # MODIFICAR: 2 tests (pendientes 2 y 5)
app/apps/api/tests/test_contrato.py             # MODIFICAR: 1 test (pendiente 3)
app/apps/inventario/tests/test_integracion.py   # MODIFICAR: solo se agrega el escenario 11
docs/tickets/integracion.md                     # MODIFICAR: "Ampliación de TK-10" (paso 4)
```

**No cambian:** `openapi.yaml`, `pruebas.py`, `conftest.py`, `conteos/`, la pantalla de Existencias, los tests que ya existían en `inventario/tests/` ni `test_views_existencias.py`. Si alguno de esos tests falla, el error está en el código movido, no en el test.

### 1.1 Archivos compartidos: con quién choca cada uno

| Archivo | Quién más lo toca | Qué hace TK-10 |
|---|---|---|
| `app/apps/api/serializers.py`, `views.py` y `urls.py` | TK-05; después TK-08 | Agrega clases y una ruta. En `serializers.py`, `ConsultaExistencias` pasa a heredar de `ConsultaConTexto`. Con varios errores a la vez, el de `q` sale antes que los de los ids: el contrato no fija ese orden y ningún test lo usa |
| `app/apps/api/errores.py` | TK-05; TK-08 lo usa | Un solo error por parámetro. TK-08 ya lo recibe así |
| `app/apps/inventario/selectors.py` | TK-03, TK-04, TK-07 | Salen `normalizar` (se vuelve a exportar) y las 2 funciones de búsqueda. Cambian los imports y las líneas de `q` en `buscar_existencias` |
| `app/apps/expresiones.py` | HB-05 | Agrega `normalizar` |
| `app/apps/inventario/tests/test_integracion.py` | TK-03 a TK-07; después TK-08, si lo amplía | Agrega el escenario 11 al final y su párrafo en el *docstring*. El 12 es de TK-08 |
| `readme.md`, `CLAUDE.md`, `pendientes.md`, `integracion.md` y `06-tickets-trabajo.md` | Todos | Al cerrar, en el commit de este ticket y sin mezclar otro |

**TK-08 va después, nunca en paralelo.** Con los 2 abiertos fallaría la comprobación de la huella de `implementar-ticket`, porque cada uno vería cambiar los tests que el otro congeló.

---

## 2. Tareas paso a paso

> Tabla de avance: paso 0 ☑ · paso 1 ☑ · paso 2 ☑ · paso 3 ☑ · paso 4 ☑.

### Paso 0. Tests en rojo (≈ 30 min)

1. **Comprueba los *fixtures* y el mock** con los comandos de la sección 0.2. Los tests usan `datos_demo`, `demo` y `como_app_user`, sin cambiarlos.
2. **Escribe los tests de la sección 3,** en sus 5 archivos. Desde aquí quedan congelados: ningún paso posterior los toca.
3. **Míralos fallar.** Corre cada archivo por separado, porque un error al recolectar oculta los demás:

```bash
dtest apps/catalogo/tests/test_selectors.py -q
# ERROR ... ImportError: cannot import name 'selectors' from 'apps.catalogo'   (ningún test corre)
dtest apps/api/tests/test_views_medicamentos.py -q
# ERROR ... ImportError: cannot import name 'selectors' from 'apps.catalogo'   (ningún test corre)
dtest apps/api/tests/test_errores.py -q
# 2 failed, 27 passed: los 2 tests nuevos (2 errores en lugar de 1, y AttributeError)
dtest apps/inventario/tests/test_integracion.py -q
# 1 failed, 10 passed: solo el escenario 11 (NoReverseMatch dentro del test)
dtest apps/api/tests/test_contrato.py -q
# Todos pasan, también el nuevo: nace en verde (sección 3.5)
```

Así avanza el rojo con cada paso (comprobado en una copia limpia):

| Al terminar | Comando | Resultado esperado |
|---|---|---|
| Paso 1 (mover la búsqueda) | `dtest apps/catalogo/tests/test_selectors.py -q` | Sigue en rojo: `ImportError: cannot import name 'buscar_medicamentos'`. Es lo esperado |
| Paso 2 (el selector) | El mismo | 21 en verde |
| Paso 2 | `dtest apps/api/tests/test_views_medicamentos.py -q` | Sigue en rojo, pero cambia: `NoReverseMatch` (falta la ruta) |
| Paso 3 (la API) | `dtest apps/api apps/catalogo -q` | 239 en verde |
| Paso 3 | `dtest -m integracion -q` | Todos en verde, con el escenario 11 |

### Paso 1. Mover la búsqueda, sin cambiar nada más (≈ 30 min)

`app/apps/expresiones.py`: cambia el *docstring*, importa `unicodedata` y agrega `normalizar` entre `sin_acentos` y `no_vacio`:

```python
"""Expresiones SQL y normalización de texto compartidas (readme, sección 3.3)."""

import unicodedata
...


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, igual que f_unaccent(lower(...)) en PostgreSQL.

    Ejemplo: normalizar("Losartán") -> "losartan". El término queda como un literal constante
    en el LIKE, que el planificador empareja con los índices trigram (TK-03, design, decisión 2).
    Vive aquí desde TK-10, junto a sin_acentos(): es su par en Python.
    """
    descompuesto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))
```

`app/apps/catalogo/selectors.py` (nuevo), por ahora **sin** `buscar_medicamentos` (ni `Prefetch` ni `PrincipioActivo` en los imports):

```python
"""Consultas de lectura del catálogo. Las reutilizan inventario (TK-03) y la API (TK-10).

Solo leen. Este módulo no importa de apps.inventario: inventario.selectors importa de aquí, y los
2 se importarían uno al otro.
"""

from django.db.models import QuerySet

from apps.expresiones import normalizar, sin_acentos

from .models import Medicamento, MedicamentoPrincipioActivo


def _por_nombre(texto: str, *, activo: bool) -> QuerySet:
    """Ids de los Medicamentos cuyo nombre comercial contiene el texto.

    El filtro por activo no es redundante: ix_medicamento_nombre_trgm es parcial (WHERE activo), y
    sin él PostgreSQL no puede usarlo. Los resultados no cambian, así que un test de resultados no
    lo detecta (guía de TK-10, sección 0.4).
    """
    return (
        Medicamento.objects.filter(activo=activo)
        .annotate(nombre_sin_acentos=sin_acentos("nombre_comercial"))
        .filter(nombre_sin_acentos__contains=texto)
        .values("id")
    )


def _por_principio_activo(texto: str, *, activo: bool) -> QuerySet:
    """Ids de los Medicamentos con un principio activo cuyo nombre contiene el texto.

    La búsqueda en principio_activo usa ix_principio_activo_trgm.
    """
    return (
        MedicamentoPrincipioActivo.objects.filter(medicamento__activo=activo)
        .annotate(nombre_sin_acentos=sin_acentos("principio_activo__nombre"))
        .filter(nombre_sin_acentos__contains=texto)
        .values("medicamento_id")
    )


def medicamentos_por_texto(q: str, *, activo: bool = True) -> QuerySet:
    """Ids de los Medicamentos cuyo nombre comercial o principio activo contiene q, sin mayúsculas
    ni acentos: UNION de 2 ramas, para que cada una use su índice trigram (ADR-0017).

    La única búsqueda por texto del catálogo: la usan buscar_existencias (punto de integración 9)
    y buscar_medicamentos.
    Ejemplo: medicamentos_por_texto("losartan") -> los ids de Losartán, Cozaar y Hyzaar.
    """
    texto = normalizar(q)
    return _por_nombre(texto, activo=activo).union(_por_principio_activo(texto, activo=activo))
```

`app/apps/inventario/selectors.py`: quita `import unicodedata`, `normalizar`, `_medicamentos_por_nombre` y `_medicamentos_por_principio_activo`. Los imports quedan así:

```python
from datetime import date, datetime, time, timedelta

from django.db.models import Exists, OuterRef, Q, QuerySet
from django.utils import timezone

from apps.catalogo.models import Medicamento
from apps.catalogo.selectors import medicamentos_por_texto
from apps.entidades.models import Entidad

# "as normalizar" la exporta otra vez: conteos/selectors.py y los tests de TK-03 la piden de aquí
from apps.expresiones import normalizar as normalizar
from apps.expresiones import sin_acentos

from .models import Existencia, Movimiento
```

Y en `buscar_existencias`, el bloque de `q`:

```python
    if q:
        existencias = existencias.filter(medicamento_id__in=medicamentos_por_texto(q))
```

`app/apps/api/serializers.py`: cambia solo el import, `from apps.expresiones import normalizar`.

**Comprueba, antes de seguir:**

```bash
dj check                                                       # 0 issues (1 silenced)
dtest apps/inventario apps/conteos apps/api/tests/test_views_existencias.py -q \
    --deselect apps/inventario/tests/test_integracion.py::test_el_catalogo_y_las_existencias_encuentran_lo_mismo
# todo en verde, con los lentos, y sin haber editado ninguno de esos tests.
# Sin --deselect, falla solo el escenario 11: es lo esperado hasta el paso 3
```

### Paso 2. `buscar_medicamentos` (≈ 15 min)

`app/apps/catalogo/selectors.py`, al final (agrega `Prefetch` y `PrincipioActivo` a los imports):

```python
def buscar_medicamentos(
    *,
    q: str | None = None,
    principio_activo=None,
    tipo: str | None = None,
    presentacion=None,
    activo: bool = True,
    orden: str = "nombre_comercial",
) -> QuerySet[Medicamento]:
    """Medicamentos del catálogo, con su presentación y sus principios activos.

    Ejemplo: buscar_medicamentos(q="paracetamol") -> Paracetamol y Tempra (su principio activo).

    - activo=True da los vigentes y activo=False, solo los dados de baja.
    - principio_activo y presentacion aceptan una instancia o su id.
    - orden: nombre_comercial (sin acentos) o creado_en; con "-" delante, al revés. El id al final
      hace estable la paginación: en el mock, todos tienen la misma fecha de alta.
    - Los principios activos de cada Medicamento van por id, como el ejemplo de openapi.yaml.
    - Un filtro en None (o q vacío) no filtra.
    """
    medicamentos = (
        Medicamento.objects.filter(activo=activo)
        .select_related("presentacion")
        .prefetch_related(
            Prefetch("principios_activos", queryset=PrincipioActivo.objects.order_by("id"))
        )
    )
    if tipo is not None:
        medicamentos = medicamentos.filter(tipo=tipo)
    if presentacion is not None:
        medicamentos = medicamentos.filter(presentacion=presentacion)
    if principio_activo is not None:
        # uq_mpa_medicamento_principio: un solo renglón por Medicamento, sin duplicados
        medicamentos = medicamentos.filter(principios_activos=principio_activo)
    if q:
        medicamentos = medicamentos.filter(id__in=medicamentos_por_texto(q, activo=activo))

    campos = {
        "nombre_comercial": (sin_acentos("nombre_comercial"), "concentracion", "id"),
        "creado_en": ("creado_en", "id"),
    }[orden.removeprefix("-")]
    medicamentos = medicamentos.order_by(*campos)
    return medicamentos.reverse() if orden.startswith("-") else medicamentos
```

```bash
dtest apps/catalogo/tests/test_selectors.py -q                 # todo en verde, con los lentos
```

**Comprueba, antes de seguir:**

```bash
dtest apps/catalogo/tests/test_selectors.py -q      # 21 en verde, con los 2 lentos
```

### Paso 3. La API (≈ 30 min)

`app/apps/api/serializers.py`. `q` y `validate_q` salen de `ConsultaExistencias`, **sin cambios**, a una clase común. Arriba, los imports y las constantes:

```python
from apps.catalogo.models import Medicamento
from apps.expresiones import normalizar

from .paginacion import ConsultaPaginada
...
ORDENES = ["nombre_comercial", "-nombre_comercial", "creado_en", "-creado_en"]
MENSAJE_ORDEN = f"Debe ser uno de: {', '.join(ORDENES)}."
```

```python
class ConsultaConTexto(ConsultaPaginada):
    """q, la búsqueda por texto (Busqueda de openapi.yaml): la comparten GET /existencias (TK-05)
    y GET /medicamentos (TK-10)."""

    q = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        error_messages={"max_length": MENSAJE_Q_LARGA},
    )

    def validate_q(self, valor: str) -> str | None:
        """Al menos 3 caracteres después de quitar mayúsculas y acentos, como los compara el
        selector (pendiente de TK-03: 3 marcas diacríticas sueltas quedan vacías).

        Ejemplo: "lo" y 3 acentos sueltos (U+0301) -> LONGITUD_INVALIDA; "Losartán" ->
        "Losartán".
        """
        if not valor:
            return None
        if len(normalizar(valor)) < LARGO_MINIMO_Q:
            raise serializers.ValidationError(MENSAJE_Q_CORTA, code="min_length")
        return valor


class ConsultaMedicamentos(ConsultaConTexto):
    """Los parámetros de GET /medicamentos: los argumentos de buscar_medicamentos, con _id cuando
    es un id. Un parámetro vacío, uno que no existe y uno desconocido, como en ConsultaExistencias.
    """

    principio_activo_id = campo_id()
    tipo = serializers.ChoiceField(
        choices=Medicamento.Tipo.values,
        required=False,
        error_messages={"invalid_choice": "Debe ser GENERICO u ORIGINAL."},
    )
    presentacion_id = campo_id()
    activo = serializers.BooleanField(
        default=True, error_messages={"invalid": "Debe ser true o false."}
    )
    orden = serializers.ChoiceField(
        choices=ORDENES,
        default="nombre_comercial",
        error_messages={"invalid_choice": MENSAJE_ORDEN},
    )

    def argumentos_del_selector(self) -> dict:
        """Los argumentos por nombre de buscar_medicamentos; el selector acepta ids."""
        datos = self.validated_data
        return {
            "q": datos.get("q"),
            "principio_activo": datos.get("principio_activo_id"),
            "tipo": datos.get("tipo"),
            "presentacion": datos.get("presentacion_id"),
            "activo": datos["activo"],
            "orden": datos["orden"],
        }
```

`ConsultaExistencias` hereda ahora de `ConsultaConTexto`, y pierde `q` y `validate_q`. Solo cambia el orden de los errores cuando hay varios (sección 1.1). Al final del archivo:

```python
class ReferenciaSerializer(serializers.Serializer):
    """{id, nombre}: Presentacion y PrincipioActivo de openapi.yaml."""

    id = serializers.IntegerField()
    nombre = serializers.CharField()


class MedicamentoSerializer(serializers.Serializer):
    """Medicamento de openapi.yaml. Las fechas van en la hora del hogar (TIME_ZONE)."""

    id = serializers.IntegerField()
    nombre_comercial = serializers.CharField()
    tipo = serializers.CharField()
    presentacion = ReferenciaSerializer()
    concentracion = serializers.CharField()
    principios_activos = ReferenciaSerializer(many=True)
    activo = serializers.BooleanField()
    creado_en = serializers.DateTimeField()
    actualizado_en = serializers.DateTimeField()
```

`app/apps/api/views.py`:

```python
from apps.catalogo import selectors as selectores_del_catalogo
from apps.inventario import selectors

from .paginacion import PaginacionHogar
from .serializers import (
    ConsultaExistencias,
    ConsultaMedicamentos,
    ExistenciaSerializer,
    MedicamentoSerializer,
)
```

```python
class MedicamentosApi(ConsultaApiMixin, ListAPIView):
    """GET /api/v1/medicamentos (sección 4.5; casos 7 a 11 de la sección 4.6).

    Ejemplo, con el mock: ?q=paracetamol -> total 2: Paracetamol, y Tempra por su principio activo.
    """

    consulta_class = ConsultaMedicamentos
    serializer_class = MedicamentoSerializer

    def get_queryset(self):
        consulta = self.validar_consulta()
        return selectores_del_catalogo.buscar_medicamentos(**consulta.argumentos_del_selector())
```

`app/apps/api/urls.py`:

```python
    path("medicamentos", views.MedicamentosApi.as_view(), name="medicamentos"),
```

`app/apps/api/errores.py`, en `_errores_de_campo`, la última línea (pendientes 2 y 5). Agrega al *docstring*: "De cada campo sale solo el primer error: el contrato pide uno por parámetro (TK-10)."

```python
        for campo, errores in detalle.items()
        for error in (errores if isinstance(errores, list) else [errores])[:1]
```

**Comprueba, antes de seguir:**

```bash
dtest apps/api apps/catalogo -q      # 239 en verde
dtest -m integracion -q              # todos en verde, con el escenario 11
```

### Paso 4. Verde, verificación y documentos (≈ 45 min)

1. Corre la sección 5 completa.
2. Actualiza los documentos:

| Documento | Qué cambia |
|---|---|
| readme, sección 6, Ticket 10 | Los criterios y la definición de hecho, marcados, y un párrafo **Avance** con la fecha, la cobertura y las desviaciones de la guía |
| readme, sección 6, plan | El avance en puntos y el paso 5 del orden de ejecución: TK-10 cerrado y HU-02 completa |
| readme, sección 5, HU-02 | "los casos 7 a 11 son de `GET /medicamentos`, que hará TK-10" pasa a decir que ya están |
| `CLAUDE.md`, "Estado del repositorio" | La API ya tiene 2 consultas; `catalogo/selectors.py` y el punto 21; y se quita TK-10 de la frase que dice qué guía se ejecutó en una copia |
| `docs/tickets/integracion.md` | La "Ampliación de TK-10", después de la de TK-05, y en la sección 3, paso 2, "los 11 escenarios … y 1 de TK-10" |
| `docs/tickets/pendientes.md` | Se quitan las 3 filas de la sección TK-10. La fila de los `lento` en el CI se queda: este ticket no la resuelve. Se agregan los pendientes que deje |
| Esta guía | La nota de cierre al inicio y las casillas de la sección 6 |
| `05-historias-usuario.md` y `06-tickets-trabajo.md` | Los anexos, regenerados desde el readme, y el transcript de la sesión |

   El texto para `integracion.md`:

   > **Ampliación de TK-10 (una sola búsqueda):** la API de medicamentos agregó el escenario 11 (readme, sección 6, prueba de integración), `test_el_catalogo_y_las_existencias_encuentran_lo_mismo`: `inventario/services.py` → base → `GET /api/v1/medicamentos`, `GET /api/v1/existencias` y pantalla de Existencias → `v_conciliacion_existencia`. Hyzaar no tiene Existencias: "LOSARTÁN" lo encuentra en el catálogo, pero no en la pantalla. Después de una entrada de 30 Hyzaar a Carmen, las 3 consultas encuentran Cozaar, Hyzaar y Losartán. El código está en la [guía de TK-10](TK-10-api-medicamentos.md), sección 3.4.

3. Después de archivar el cambio de OpenSpec, corre `openspec validate --specs --strict`: pasan las 8 specs (pendiente 3). Antes de archivar falla en `catalogo`, y es lo esperado.
4. En el PR: la salida de los `lento`, antes y después, la de la cobertura y la de la prueba de humo, y el aviso de los puntos 20 y 21.

---

## 3. Tests requeridos

| Archivo | Qué prueba | Rojo esperado |
|---|---|---|
| `apps/catalogo/tests/test_selectors.py` | El selector, las salvaguardas 1 y 2, y la 3 (`lento`) | `ImportError` (`apps.catalogo.selectors` no existe): ningún test corre |
| `apps/api/tests/test_views_medicamentos.py` | La API, por HTTP, contra `openapi.yaml` | `ImportError` (`apps.catalogo.selectors` no existe): ningún test corre. Después del paso 2, `NoReverseMatch` |
| `apps/api/tests/test_errores.py`, 2 tests | Un error por parámetro (también `q-larga-y-con-nulo`, del archivo anterior) y un error sin lista | Fallan: llegan 2 errores, y `AttributeError` |
| `apps/inventario/tests/test_integracion.py`, escenario 11 | Las 3 consultas encuentran lo mismo después de una entrada | `NoReverseMatch` dentro del test: los otros 10 siguen en verde |
| `apps/api/tests/test_contrato.py`, 1 test | El contrato de la V2 rechaza un Medicamento sin principios activos | Ninguno: nace en verde. Se valida al revés: si se quita `minItems` del contrato, falla |

> **Regresión:** la salvaguarda 1 para `buscar_existencias` describe algo que hoy ya se cumple. Está en rojo solo porque el módulo no se importa. Se valida con las roturas a propósito de la sección 0.4: al cerrar, repite al menos las 3 primeras y anota el resultado en el PR.

> **Datos:** los `id` de los principios activos no son fijos entre tests, así que se buscan por nombre (guía de TK-05, sección 3). Todos los Medicamentos del mock son vigentes. Para probar una baja se usa Tempra, que tiene saldo 0: `tg_medicamento_baja` rechaza los que tienen Existencias.

### 3.1 `apps/catalogo/tests/test_selectors.py` (nuevo)

```python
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
    r'WHERE \("?\w+"?\."activo" '
    r'AND f_unaccent\(LOWER\("?\w+"?\."nombre"\)\)(::text)? LIKE '
)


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
    # Cada rama, con activo y f_unaccent(lower(...)); las 2, unidas con UNION y sin OR (ADR-0017)
    sql = str(consulta().query)
    rama = RAMA_POR_NOMBRE.search(sql)
    assert rama, sql
    assert rama["negado"] is None, sql
    assert RAMA_POR_PRINCIPIO.search(sql), sql
    assert sql.count(" UNION ") == 1, sql
    assert " UNION ALL " not in sql, sql
    assert " OR " not in sql, sql
    assert sql.count("%losartan%") == 2, sql  # normalizado en Python: un literal constante


APPS = Path(selectors.__file__).resolve().parents[1]
LOOKUPS_DE_TEXTO = ("__contains", "__icontains")
CLASES_DE_TEXTO = {"Contains", "IContains"}


def codigo_de_las_apps():
    """{ruta: árbol} de cada .py de apps/, sin tests ni migraciones."""
    rutas = [r.relative_to(APPS) for r in APPS.rglob("*.py")]
    rutas = [r for r in rutas if not {"tests", "migrations"} & set(r.parts)]
    return {r.as_posix(): ast.parse((APPS / r).read_text(encoding="utf-8")) for r in rutas}


def busca_por_texto(arbol):
    """Si el código usa un "contiene": filter(x__contains=...), {"x__contains": ...} o Contains."""
    for nodo in ast.walk(arbol):
        textos = [getattr(nodo, "arg", None), getattr(nodo, "value", None)]
        if any(isinstance(x, str) and x.endswith(LOOKUPS_DE_TEXTO) for x in textos):
            return True
        if getattr(nodo, "id", getattr(nodo, "attr", None)) in CLASES_DE_TEXTO:
            return True
    return False


def test_una_sola_busqueda_por_texto():
    # panel.py es la búsqueda por palabras de /admin/ (ADR-0017). Si un ticket agrega una búsqueda
    # sobre otra tabla, se suma aquí; la de Medicamentos se reutiliza
    codigo = codigo_de_las_apps()
    con_busqueda = {ruta for ruta, arbol in codigo.items() if busca_por_texto(arbol)}
    assert con_busqueda == {"catalogo/selectors.py", "panel.py"}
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
```

### 3.2 `apps/api/tests/test_views_medicamentos.py` (nuevo)

```python
"""GET /api/v1/medicamentos (TK-10): los casos 7 a 11 de la sección 4.6, contra openapi.yaml.

Capa HTTP, como test_views_existencias.py: cada respuesta se valida con validar_contrato o
validar_problema (pruebas.py, punto de integración 20), y los tests con datos corren como app_user.
Los ids de los principios activos no son fijos entre tests: se buscan por nombre.

Rojo esperado: ImportError al recolectar (no existe apps.catalogo.selectors). Con el selector y
sin la ruta, URL = reverse("api:medicamentos") da NoReverseMatch. En los 2 casos no corre ningún test.
"""

import logging
import re
from datetime import datetime, timedelta

import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.catalogo import selectors
from apps.catalogo.models import PrincipioActivo
from pruebas import ejecutar_sql, validar_contrato, validar_problema

pytestmark = [pytest.mark.django_db, pytest.mark.http]
URL = reverse("api:medicamentos")
RUTA = "/medicamentos"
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


@pytest.fixture
def cliente(client, como_app_user):
    """consulta.demo (Solo lectura): los 2 grupos consultan la API (sección 4.2)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


def consultar(cliente, **parametros):
    respuesta = cliente.get(URL, parametros)
    return respuesta, validar_contrato(respuesta, ruta=RUTA)


def nombres(datos):
    return [m["nombre_comercial"] for m in datos["resultados"]]


def toca_medicamento(captura):
    return any('"medicamento"' in consulta["sql"] for consulta in captura.captured_queries)


# ---------- Sesión y solo lectura ----------


def test_sin_sesion_responde_401(client):
    respuesta = client.get(URL)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 401
    assert (datos["code"], datos["instance"]) == ("NO_AUTENTICADO", "/api/v1/medicamentos")


def test_los_2_grupos_consultan(client, como_app_user):
    for usuario in ("consulta.demo", "operador.demo"):
        client.force_login(Usuario.objects.get(username=usuario))
        _, datos = consultar(client)
        assert nombres(datos) == TODOS


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete", "options"])
def test_cualquier_metodo_distinto_de_get_responde_405(metodo, como_app_user):
    for usuario in (None, como_app_user.operador):
        navegador = Client(enforce_csrf_checks=True)
        if usuario:
            navegador.force_login(usuario)
        respuesta = getattr(navegador, metodo)(URL, "{}", content_type="application/json")
        validar_problema(respuesta, status=405, code="METODO_NO_PERMITIDO")
        assert respuesta["Allow"] == "GET, HEAD"


def test_ninguna_respuesta_se_guarda_en_el_navegador(cliente):
    casos = [
        (cliente.get(URL), 200),
        (cliente.get(URL, {"q": "lo"}), 400),
        (Client().get(URL), 401),
        (cliente.head(URL), 200),
        (Client().post(URL), 405),
    ]
    for respuesta, status in casos:
        assert respuesta.status_code == status
        assert "no-store" in respuesta["Cache-Control"]


# ---------- Filtros (casos 7 a 10) ----------


def test_todo_el_catalogo_vigente(cliente):
    _, datos = consultar(cliente)
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (15, 1, 20)
    assert nombres(datos) == TODOS


@pytest.mark.parametrize(
    ("q", "esperado"),
    [
        ("losartan", ["Cozaar", "Hyzaar", "Losartán"]),  # caso 7
        ("paracetamol", ["Paracetamol", "Tempra"]),  # caso 8
        ("ACIDO", ["Aspirina Protect"]),  # caso 9
        ("ibuprofeno", []),
    ],
)
def test_busqueda_por_texto(cliente, q, esperado):
    _, datos = consultar(cliente, q=q)
    assert datos["total"] == len(esperado)
    assert nombres(datos) == esperado


def test_por_tipo(cliente):
    # Caso 10
    _, datos = consultar(cliente, tipo="ORIGINAL")
    assert datos["total"] == 7
    assert {m["tipo"] for m in datos["resultados"]} == {"ORIGINAL"}
    _, datos = consultar(cliente, tipo="GENERICO")
    assert datos["total"] == 8


def test_por_principio_activo_y_por_presentacion(cliente, como_app_user):
    losartan = PrincipioActivo.objects.get(nombre="Losartán").pk
    _, datos = consultar(cliente, principio_activo_id=losartan)
    assert nombres(datos) == ["Cozaar", "Hyzaar", "Losartán"]
    jarabe = como_app_user.med["Tempra"].presentacion_id
    _, datos = consultar(cliente, presentacion_id=jarabe)
    assert nombres(datos) == ["Tempra"]


def test_activo_da_los_vigentes_o_los_dados_de_baja(cliente):
    ejecutar_sql(
        "UPDATE medicamento SET activo = false WHERE nombre_comercial = 'Tempra'", rol="app_owner"
    )
    vigentes = [n for n in TODOS if n != "Tempra"]
    # Omitido, vacío, true o 1: los vigentes. Un BooleanField sin default se leería como false
    for parametros in ({}, {"activo": ""}, {"activo": "true"}, {"activo": "1"}):
        _, datos = consultar(cliente, **parametros)
        assert nombres(datos) == vigentes
    _, datos = consultar(cliente, activo="0")
    assert nombres(datos) == ["Tempra"]
    _, datos = consultar(cliente, activo="false")
    assert nombres(datos) == ["Tempra"]
    assert datos["resultados"][0]["activo"] is False
    _, datos = consultar(cliente, activo="false", q="paracetamol")
    assert nombres(datos) == ["Tempra"]


def test_orden(cliente):
    _, datos = consultar(cliente, orden="-nombre_comercial")
    assert nombres(datos) == TODOS[::-1]
    _, datos = consultar(cliente, orden="creado_en")
    ids = [m["id"] for m in datos["resultados"]]
    assert ids == sorted(ids)  # en el mock, todos tienen la misma fecha: manda el id
    _, datos = consultar(cliente, orden="-creado_en")
    assert [m["id"] for m in datos["resultados"]] == ids[::-1]


def test_un_filtro_inexistente_da_una_lista_vacia_y_uno_vacio_no_filtra(cliente):
    for parametros in (
        {"principio_activo_id": 2**63 - 1},
        {"presentacion_id": 999},
        {"presentacion_id": 2**63 - 1},  # la columna es smallint: no da un 500
    ):
        respuesta, datos = consultar(cliente, **parametros)
        assert respuesta.status_code == 200
        assert (datos["total"], datos["resultados"]) == (0, [])
    _, datos = consultar(
        cliente, q="", tipo="", orden="", principio_activo_id="", presentacion_id="", otro="1"
    )
    assert nombres(datos) == TODOS


def test_q_acepta_hasta_100_caracteres(cliente):
    respuesta, datos = consultar(cliente, q="x" * 100)
    assert respuesta.status_code == 200
    assert datos["total"] == 0


# ---------- La respuesta ----------


def test_la_forma_de_cada_medicamento(cliente, como_app_user):
    _, datos = consultar(cliente, q="hyzaar")
    (hyzaar,) = datos["resultados"]
    esperados = PrincipioActivo.objects.filter(nombre__in=["Losartán", "Hidroclorotiazida"])
    for campo in ("creado_en", "actualizado_en"):
        # El validador no comprueba format: date-time (guía de TK-05, decisión 14)
        assert datetime.fromisoformat(hyzaar.pop(campo)).utcoffset() == timedelta(hours=-6)
    assert hyzaar == {
        "id": como_app_user.med["Hyzaar"].pk,
        "nombre_comercial": "Hyzaar",
        "tipo": "ORIGINAL",
        "presentacion": {
            "id": como_app_user.med["Hyzaar"].presentacion_id,
            "nombre": "tableta",
        },
        "concentracion": "50 mg / 12.5 mg",
        "principios_activos": [{"id": p.pk, "nombre": p.nombre} for p in esperados.order_by("id")],
        "activo": True,
    }


def test_un_medicamento_sin_principios_activos_da_la_lista_vacia(cliente):
    # Límite aceptado (guía, decisión 9): el contrato pide al menos 1 y la base no lo impide, pero el
    # panel sí, y es la única vía de alta. Sin validar_contrato, que lo rechazaría
    ejecutar_sql(
        "DELETE FROM medicamento_principio_activo WHERE medicamento_id = "
        "(SELECT id FROM medicamento WHERE nombre_comercial = 'Tempra')",
        rol="app_owner",
    )
    respuesta = cliente.get(URL, {"q": "tempra"})
    assert respuesta.status_code == 200
    (tempra,) = respuesta.json()["resultados"]
    assert tempra["principios_activos"] == []


def test_paginacion(cliente):
    _, datos = consultar(cliente, por_pagina=10, pagina=2)
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (15, 2, 10)
    assert nombres(datos) == TODOS[10:]
    _, datos = consultar(cliente, por_pagina=10, pagina=3)
    assert (datos["total"], datos["resultados"]) == (15, [])


def test_sin_n_mas_1(cliente):
    def contar(total, **parametros):
        with CaptureQueriesContext(connection) as consultas:
            respuesta = cliente.get(URL, parametros)
        assert len(respuesta.json()["resultados"]) == total
        return len(consultas)

    contar(15)  # una petición previa, para que ninguna caché de la primera cuente en una sola
    assert contar(1, q="tempra") == contar(15)


# ---------- Validación (caso 11 y los de la guía) ----------


@pytest.mark.parametrize(
    ("parametros", "esperado"),
    [
        ({"por_pagina": "500"}, {("por_pagina", "VALOR_FUERA_DE_RANGO")}),  # caso 11
        ({"q": "lo"}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "\N{COMBINING ACUTE ACCENT}" * 3}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "x" * 101}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "x" * 101 + "\x00"}, {("q", "LONGITUD_INVALIDA")}),  # 2 fallas, 1 solo error
        ({"q": "los\x00"}, {("q", "FORMATO_INVALIDO")}),
        ({"tipo": "generico"}, {("tipo", "OPCION_INVALIDA")}),
        ({"orden": "tipo"}, {("orden", "OPCION_INVALIDA")}),
        ({"activo": "quizas"}, {("activo", "TIPO_INVALIDO")}),
        ({"principio_activo_id": "0"}, {("principio_activo_id", "VALOR_FUERA_DE_RANGO")}),
        ({"presentacion_id": "abc"}, {("presentacion_id", "TIPO_INVALIDO")}),
        (
            {"q": "lo", "tipo": "X", "pagina": "0"},
            {
                ("q", "LONGITUD_INVALIDA"),
                ("tipo", "OPCION_INVALIDA"),
                ("pagina", "VALOR_FUERA_DE_RANGO"),
            },
        ),
    ],
    ids=[
        "por-pagina-de-mas",
        "q-corta",
        "q-solo-acentos",
        "q-larga",
        "q-larga-y-con-nulo",
        "q-con-nulo",
        "tipo-en-minusculas",
        "orden-por-otro-campo",
        "booleano-invalido",
        "id-cero",
        "id-texto",
        "varios-a-la-vez",
    ],
)
def test_parametros_invalidos(cliente, parametros, esperado):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **parametros)
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert {(e["campo"], e["codigo"]) for e in datos["errores"]} == esperado
    assert len(datos["errores"]) == len(esperado)
    assert not toca_medicamento(consultas), [c["sql"] for c in consultas.captured_queries]


def test_una_consulta_valida_si_toca_medicamento(cliente):
    # Control de test_parametros_invalidos: la captura lo detectaría
    with CaptureQueriesContext(connection) as consultas:
        assert consultar(cliente)[0].status_code == 200
    assert toca_medicamento(consultas)


def test_un_error_inesperado_responde_500_sin_detalles(cliente, monkeypatch, caplog):
    def fallar(**argumentos):
        raise RuntimeError("detalle interno: Carmen Torres Vega")

    monkeypatch.setattr(selectors, "buscar_medicamentos", fallar)
    with caplog.at_level(logging.ERROR, logger="apps.api"):
        respuesta = cliente.get(URL)
    datos = validar_problema(respuesta, status=500, code="ERROR_INTERNO")
    assert "Carmen" not in respuesta.content.decode()
    assert "no-store" in respuesta["Cache-Control"]
    # El registro lleva la misma referencia que la respuesta
    (registro,) = [x for x in caplog.records if x.getMessage() == "error_interno_api"]
    coincidencia = re.search(r"Referencia ([0-9a-f]{6})\.", datos["detail"])
    assert coincidencia, datos["detail"]
    assert registro.referencia == coincidencia.group(1)
```

### 3.3 `apps/api/tests/test_errores.py` (2 tests, después de `test_varios_errores_y_un_error_sin_campo`)

```python
def test_de_cada_parametro_sale_un_solo_error():
    # Scenario: Un parámetro con 2 errores (TK-10). Ejemplo: un q de más de 100 caracteres que
    # además lleva un carácter nulo
    exc = exceptions.ValidationError(
        {
            "q": [
                ErrorDetail("A.", code="max_length"),
                ErrorDetail("B.", code="null_characters_not_allowed"),
            ],
            "pagina": [ErrorDetail("C.", code="min_value")],
        }
    )
    r = manejar(exc)
    assert r.data["errores"] == [
        {"campo": "q", "codigo": "LONGITUD_INVALIDA", "mensaje": "A."},
        {"campo": "pagina", "codigo": "VALOR_FUERA_DE_RANGO", "mensaje": "C."},
    ]
    assert r.data["detail"] == "La petición tiene 2 errores de validación."


def test_un_error_de_campo_sin_lista():
    # ValidationError({"mes": "texto"}): DRF no lo pone en una lista. Así podría lanzarlo TK-08
    exc = exceptions.ValidationError({"mes": "El mes aún no comienza."}, code="max_value")
    r = manejar(exc)
    assert r.status_code == 400
    assert r.data["errores"] == [
        {"campo": "mes", "codigo": "VALOR_FUERA_DE_RANGO", "mensaje": "El mes aún no comienza."}
    ]
```

### 3.4 `apps/inventario/tests/test_integracion.py` (escenario 11, al final)

Cambia la primera línea del *docstring* por "Integración de TK-01 a TK-07 y TK-10." y agrega este párrafo al final:

```
TK-10, escenario 11 (test_el_catalogo_y_las_existencias_encuentran_lo_mismo): "LOSARTÁN" encuentra
Hyzaar en GET /api/v1/medicamentos, pero no en la pantalla de Existencias, porque no tiene. Después
de una entrada de 30 Hyzaar a Carmen con el servicio de TK-02, las 2 consultas de la API y la
pantalla encuentran Cozaar, Hyzaar y Losartán, y v_conciliacion_existencia queda vacía. La ruta se
resuelve dentro del test. Rojo esperado: NoReverseMatch ('medicamentos' is not a valid view function
or pattern name) solo en ese test; los 10 escenarios anteriores siguen en verde.
```

```python
def test_el_catalogo_y_las_existencias_encuentran_lo_mismo(cliente, demo):
    # TK-10, escenario 11: las 3 consultas usan la misma búsqueda por texto
    catalogo = reverse("api:medicamentos")  # dentro del test: en el rojo solo falla este escenario
    existencias = reverse("api:existencias")

    def por_api(url):
        respuesta = cliente.get(url, {"q": "LOSARTÁN"})
        assert respuesta.status_code == 200
        return respuesta.json()["resultados"]

    def en_pantalla():
        return {nombre for _, nombre, _ in pantalla(cliente, q="LOSARTÁN")}

    del_catalogo = {m["nombre_comercial"] for m in por_api(catalogo)}
    assert del_catalogo == {"Cozaar", "Hyzaar", "Losartán"}
    assert en_pantalla() == {"Cozaar", "Losartán"}  # Hyzaar no tiene Existencias

    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Hyzaar"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )

    assert {m["nombre_comercial"] for m in por_api(catalogo)} == del_catalogo
    assert {e["medicamento"]["nombre_comercial"] for e in por_api(existencias)} == del_catalogo
    assert en_pantalla() == del_catalogo
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)
```

### 3.5 `apps/api/tests/test_contrato.py` (1 test con 2 casos, al final)

Comprueba el *Scenario* "La API de la V2 exige lo mismo". Nace en verde, porque el contrato ya lo dice: cuida que nadie lo quite. Cambia los imports y agrega el test:

```python
from apps.catalogo.validadores import SIN_PRINCIPIO_ACTIVO
from pruebas import _nodo, validar_contrato, validar_esquema
```

```python
@pytest.mark.parametrize("esquema", ["MedicamentoCrear", "MedicamentoActualizar"])
def test_la_v2_rechaza_un_medicamento_sin_principios_activos(esquema):
    # Scenario: La API de la V2 exige lo mismo (TK-10, pendiente 3)
    puntero = f"/components/schemas/{esquema}/properties/principios_activos_ids"
    validar_esquema([1], puntero)  # control: con 1 elemento se acepta
    with pytest.raises(jsonschema.ValidationError) as error:
        validar_esquema([], puntero)
    assert error.value.validator == "minItems"
    descripcion = " ".join(_nodo(f"{puntero}/description").split())
    assert "codigo: CAMPO_VACIO" in descripcion
    assert SIN_PRINCIPIO_ACTIVO in descripcion
```

`_nodo` es una función interna de `pruebas.py`. Se usa así para no cambiar ese archivo: la descripción del contrato no se puede leer con `validar_esquema`.

**Cómo comprobar que el test sirve.** Haz un cambio a la vez en `docs/api/openapi.yaml`, en `MedicamentoCrear` y `MedicamentoActualizar`, y corre el archivo:

| Cambio | Resultado esperado |
|---|---|
| Ninguno | 11 en verde |
| Quitar `minItems: 1` de `principios_activos_ids` | 2 failed, 9 passed |
| Cambiar `codigo: CAMPO_VACIO` por `codigo: OTRO` en su descripción | 2 failed, 9 passed |
| Cambiar el mensaje en su descripción | 2 failed, 9 passed |

```bash
dtest apps/api/tests/test_contrato.py -q
git restore docs/api/openapi.yaml      # después de cada cambio: el contrato no cambia en este ticket
```

---

## 4. Criterios de calidad

| Criterio | Cómo se comprueba |
|---|---|
| Existencias da lo mismo que antes | Los tests de `inventario`, `conteos` y `test_views_existencias.py`, sin editar |
| La búsqueda usa sus índices | Las 5 salvaguardas de la sección 0.4 |
| Una sola búsqueda por texto | Los 2 tests de la salvaguarda 2 |
| La API solo lee y no decide reglas | Comando 4 de la sección 5; criterio **API** de la sección 6 del readme |
| Cada código HTTP, contra `openapi.yaml` | `validar_contrato` o `validar_problema` en cada test de vista |
| Sin N+1 | `test_sin_n_mas_1`, en el selector y en la vista |
| Cobertura ≥ 95 % de `apps/api` y 100 % de `catalogo/selectors.py`, con ramas | Comando 3 de la sección 5 |
| El contrato no cambia | `git diff --stat HEAD -- docs/api` vacío |
| Permisos: `401` sin sesión, y los 2 grupos consultan | `test_views_medicamentos.py`, que además corre como `app_user` |
| Todo error en Problem Details, sin detalles internos | Los tests de vista de 400, 401, 405 y 500 |
| `no-store` en todas las respuestas | `test_ninguna_respuesta_se_guarda_en_el_navegador` |
| Las 3 consultas encuentran lo mismo | El escenario 11 |
| Funciones y clases con *docstring* y ejemplo, y nombres con el vocabulario de `CLAUDE.md` | Revisión del PR |

---

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad del código (lo mismo que el job lint del CI)
python scripts/verificar.py

# 2. Todos los tests sin los e2e, con los lentos: el CI del PR no los corre
dtest -q -m "not e2e"
dtest apps -q -m lento                       # 13: los 11 de antes, más 2

# 3. Cobertura del ticket y la del CI
dtest apps/api apps/catalogo/tests/test_selectors.py --cov=apps.api --cov=apps.catalogo.selectors \
    --cov-branch --cov-report=term-missing --cov-fail-under=95
dtest apps/catalogo/tests/test_selectors.py -m "not lento" --cov=apps.catalogo.selectors --cov-branch --cov-fail-under=100   # 100 % en la copia
dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80

# 4. Solo lee, y hay una sola búsqueda. --untracked: catalogo/selectors.py aún no está en el índice
git grep --untracked -nE "services|\.(create|update|delete|bulk_create|save)\(|select_for_update" \
    -- app/apps/api app/apps/catalogo/selectors.py ':!*/tests/*'
# (sin resultados)
git grep --untracked -n "nombre_sin_acentos__contains" -- app/apps
# 2 líneas, las 2 en app/apps/catalogo/selectors.py
git grep --untracked -n "def normalizar" -- app/apps
# 1 línea: app/apps/expresiones.py

# 5. Los tests que no debían cambiar
git diff --stat HEAD -- app/apps/inventario/tests app/apps/conteos app/apps/api/tests/test_views_existencias.py \
    app/conftest.py app/pruebas.py docs/api ':!*/test_integracion.py'
# (vacío)
git diff HEAD -- app/apps/inventario/tests/test_integracion.py | grep -c '^-[^-]'
# 1   (solo la primera línea del docstring)

# 6. Django, migraciones, contrato y specs
dj check                                     # System check identified no issues (1 silenced).
dj makemigrations --check --dry-run          # No changes detected
make openapi                                 # 0 errores y 2 advertencias (sin cambios)
openspec validate tk-10-api-medicamentos --strict     # Change 'tk-10-api-medicamentos' is valid
# openspec validate --specs --strict todavía falla en catalogo: las specs se actualizan al archivar

# 7. La búsqueda en el navegador: Existencias es una de las pantallas que la usan
make e2e

# 8. La prueba de integración
dtest apps/inventario/tests/test_integracion.py -q     # 11 en verde
```

**Prueba de humo con curl**, a través de nginx y con el mock cargado:

```bash
BASE=https://localhost; JAR=/tmp/hogar.cookies; CURL="curl -s -k"
login() { rm -f "$JAR"; $CURL -c "$JAR" "$BASE/accounts/login/" -o /dev/null
  local csrf; csrf=$(awk '$6 == "csrftoken" { print $7 }' "$JAR")
  $CURL -b "$JAR" -c "$JAR" -o /dev/null -w "login: %{http_code}\n" -X POST "$BASE/accounts/login/" \
    -H "Referer: $BASE/accounts/login/" --data-urlencode "csrfmiddlewaretoken=$csrf" \
    --data-urlencode "username=$1" --data-urlencode "password=$2"; }

$CURL -o /dev/null -w "%{http_code} %{content_type}\n" "$BASE/api/v1/medicamentos"
# 401 application/problem+json
login consulta.demo 'DemoLectura2026!'                                    # login: 302
$CURL -b "$JAR" "$BASE/api/v1/medicamentos?q=losartan" | python -X utf8 -m json.tool --no-ensure-ascii | grep -E "total|nombre_comercial"
# "total": 3, Cozaar, Hyzaar y Losartán
$CURL -b "$JAR" "$BASE/api/v1/medicamentos?tipo=ORIGINAL" | python -X utf8 -m json.tool --no-ensure-ascii | grep total       # "total": 7
$CURL -b "$JAR" "$BASE/api/v1/medicamentos?por_pagina=500" | python -X utf8 -m json.tool --no-ensure-ascii | grep codigo
# "codigo": "VALOR_FUERA_DE_RANGO"
$CURL -b "$JAR" "$BASE/api/v1/existencias?q=losartan" | python -X utf8 -m json.tool --no-ensure-ascii | grep total           # "total": 3, como antes
$CURL -b "$JAR" -X POST -o /dev/null -w "%{http_code}\n" "$BASE/api/v1/medicamentos"
# 405
$CURL -b "$JAR" -D - -o /dev/null "$BASE/api/v1/medicamentos" | grep -i "^cache-control"
# cache-control: max-age=0, no-cache, no-store, must-revalidate, private   (en minúsculas con HTTP/2)
```

> En una base que ya se usó (por ejemplo, con Medicamentos dados de alta en `/admin/`), los totales pueden ser otros. Con el mock recién cargado son estos.

---

## 6. Lista para el *pull request*

- [x] Todos los comandos de la sección 5 dan el resultado esperado.
- [x] Los tests `lento` pasan antes y después, con su salida en el PR.
- [x] Las 3 primeras roturas a propósito de la sección 0.4 y las 3 del contrato (sección 3.5) se repitieron, y los tests fallaron como dice cada tabla. `openapi.yaml` quedó como estaba.
- [x] Después de archivar, `openspec validate --specs --strict` pasa las 8 specs.
- [x] Ningún test que ya existía se editó: a `test_errores.py` solo se le agregaron 2; a `test_contrato.py`, 1 y sus imports, y a `test_integracion.py`, el escenario 11.
- [x] La definición de hecho común y la del ticket se cumplen.
- [x] La descripción del PR incluye la salida de la cobertura y de la prueba de humo.
- [x] Los documentos de la tabla del paso 4 están al día.
- [x] Todos los criterios de aceptación del ticket (readme, sección 6, Ticket 10) están marcados.
- [x] Los pendientes de la sección 0.3, atendidos o movidos.
- [x] El PR avisa del punto 21 a quien use `buscar_existencias` (punto 9), y del cambio del punto 20 a TK-08: un solo error por parámetro, con lista o sin ella.

## 7. Si te bloqueas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ImportError: cannot import name ... (most likely due to a circular import)` | `catalogo/selectors.py` importa de `inventario` | `normalizar` sale de `apps.expresiones` (paso 1) |
| `ImportError: cannot import name 'normalizar' from 'apps.inventario.selectors'` | Falta volver a exportarla | `from apps.expresiones import normalizar as normalizar` |
| ruff marca `F401` en `normalizar` | El import no lleva `as normalizar` | El mismo import |
| Falla `test_la_busqueda_conserva_la_forma_que_usan_los_indices` | Una rama perdió `activo` o `sin_acentos()` | Compara con el paso 1. No cambies el test: cuida la velocidad |
| El test del catálogo grande muestra `Seq Scan` | Falta `gin_clean_pending_list` o `ANALYZE` | `cargar_catalogo_grande` (sección 3.1) |
| `?activo=` o sin `activo` responde `500` (`KeyError`) | Falta `default=True` | Decisión 8 |
| La lista repite un Medicamento | Se filtró por principio activo con un `JOIN` sin el índice único, o con `OR` en lugar de `UNION` | `id__in=medicamentos_por_texto(...)` |
| Falla `test_una_sola_busqueda_por_texto` y no tocaste la búsqueda | Otro archivo usa `__contains` o `Contains` | Si busca Medicamentos, usa `medicamentos_por_texto`; si busca en otra tabla, suma su archivo a la lista del test |
| `test_por_tipo` da otro total | Hay Medicamentos que no son del mock | Los tests corren con el mock recién cargado; revisa que uses `como_app_user` |
| El test de los principios activos falla si se corre con otros | Se compararon `id` fijos | Búscalos por nombre |
