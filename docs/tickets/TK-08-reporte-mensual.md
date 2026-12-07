# TK-08 · Guía paso a paso: reporte mensual (selector y `GET /api/v1/reportes/mensual`)

> **Ticket:** [readme, sección 6, TK-08](../../readme.md#6-tickets-de-trabajo) · **Tipo:** backend (API REST de solo lectura y consulta a la base; sin modelos, migraciones ni dependencias nuevas) · **Estimación:** 3 puntos · **Rama:** la de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-08-reporte-mensual` solo si se empieza desde `main` (`CLAUDE.md`, Git)
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en HU-04 (readme, sección 5), en la sección 4 (la API) y en los ADR. El contrato es `docs/api/openapi.yaml`: si el código y el contrato no coinciden, manda el contrato. Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **provee** el punto 13 (`reporte_mensual`, para TK-09) y **consume** los puntos 4, 7, 8, 11 y 20.

> ✅ **Ticket implementado el 2 de diciembre de 2026** (cambio de OpenSpec `tk-08-reporte-mensual`), con una desviación: el contrato suma `TotalDelMes`. Esta vez sí se corrieron los e2e (44 en verde) y la prueba de humo con curl. `test_cerrar_el_conteo` volvió a fallar antes de escribir el código de TK-08, y pasó con el reloj de Windows ya sincronizado.
>
> **Revisión adversarial, el mismo día** (sin nada grave; 8 menores y 7 detalles): se corrigieron los tests, el contrato (`TotalDelMes`) y esta guía. El código de la sección 2 no cambió. Ahora son 1334 tests en verde y 1 omitido: este ticket agrega 115. Lo que no se cambió, y por qué, está en la sección 0.6 (decisiones 15 a 17).
>
> **Ticket cerrado el 3 de diciembre de 2026:** `c66b224`, con el CI en verde (corrida 47052589165).

> ✅ **El código de esta guía ya se ejecutó** el 2 de diciembre de 2026, en una copia de `b0e8f8c` (con TK-10 cerrado), fuera del repositorio y con su propia base.
> - **La suite, con los lentos y sin los e2e:** 1327 en verde y 1 omitido. Antes eran 1219: este ticket agrega 108.
> - **También se siguió paso por paso** en una copia limpia: los tests fallan antes de escribir el código y pasan después.
> - **Cobertura:** 100 % de `apps/reportes` y 99 % de `apps/api`, con ramas.
> - **Los cambios malos de la sección 3.5** se probaron antes, sobre `d9acff6`. El código del reporte no cambió después.
> - **No se corrieron** los e2e ni la prueba de humo por nginx: van al implementar.
> - **Una falla que no se repitió:** `test_cerrar_el_conteo`, de TK-06, falló en la primera de las 2 corridas completas. No se guardó el mensaje. Después pasó 3 veces solo y en la segunda corrida. La causa es casi seguro el reloj de Windows, que iba 45 segundos atrasado (`pendientes.md`, "Al tocar el archivo").
>
> Aun así, `implementar-ticket` sigue su orden completo: tests, rojo, huella, verde.

**Resultado al terminar:**
- **El reporte, por API.** `GET /api/v1/reportes/mensual?anio=2026&mes=9` da, por Entidad y Medicamento, el saldo inicial, las entradas, las transferencias, las bajas por motivo y el saldo final.
- **Un selector para la pantalla.** `reporte_mensual` es el que usará TK-09: la pantalla y la API darán las mismas cifras.
- **Las correcciones, a la vista.** Cada renglón dice si incluye correcciones y si algo se corrigió en un mes posterior.
- **Rápido.** Con un año de datos (175,200 Movimientos) tardó como máximo 0.2 s; el límite es 1 s.

---

## 0. Antes de empezar

### 0.1 Lee primero (30 min)

| Qué | Dónde |
|---|---|
| HU-04 completa, con su definición de terminado | readme, sección 5 |
| TK-08 y los puntos de integración 8, 13 y 20 | readme, sección 6 |
| `GET /reportes/mensual` y los casos 12 a 15 y 17 | readme, secciones 4.5 y 4.6 |
| La operación `obtenerReporteMensual` y los esquemas `ReporteMensual` y `LineaReporte` | `docs/api/openapi.yaml` |
| La base que reutilizas | `app/apps/api/` y la guía de TK-05, secciones 0.3 y 0.6 |
| Cómo se mide un día en la hora del hogar | `inicio_del_dia` e `historial_movimientos` en `app/apps/inventario/selectors.py` (TK-07) |
| ADR-0010 (cantidades), 0011 (una sola vía de escritura), 0012 (Movimientos inmutables), 0008 (Entidad), 0013 (la Existencia se deriva de los Movimientos), 0018 (índices) y 0019 (API de solo lectura) | `docs/adr/` |

### 0.2 Requisitos previos

- **TK-10 cerrado** (2 de diciembre de 2026). Los 2 tickets cambian los mismos archivos: `api/serializers.py`, `api/views.py`, `api/urls.py` e `inventario/selectors.py`.
- **La ficha en el readme** (Ticket 8), ya escrita.
- TK-01 (`datos_demo`, `demo` y `como_app_user`), TK-02, TK-05 y TK-07 integrados.
- El mock cargado en tu base de desarrollo, para la prueba de humo: `make mock`, en una base recién migrada.
- **Orden** (readme, sección 6, paso 5): TK-10 → HB-10 parte B → **TK-08** → TK-09. Si el servidor del hogar no está listo, TK-08 no lo espera.
- **Los tests en verde antes de tocar nada.** Anota el resultado.

```bash
git branch --show-current     # si dice main: git pull y git switch -c feature/TK-08-reporte-mensual
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }

dtest apps -q -m lento                                            # anota cuántos
dtest apps/inventario apps/api apps/conteos -q -m "not lento"     # todo en verde
ls app/apps/reportes                             # No such file or directory   (lo crea este ticket)
git grep -n _inicio_del_dia -- app               # 3 líneas, en app/apps/inventario/selectors.py
```

> La línea que exporta `.env` lleva las contraseñas: los cuidados de la guía de TK-05, sección 0.2, valen aquí igual.

**Cambio de OpenSpec** (`implementar-ticket`): `tk-08-reporte-mensual`, con la línea `**Historia:** HU-04 · **Ticket:** TK-08 · **Épica:** EP-04`. Las *capabilities*:
- **`reportes` (nueva, ADDED):** las cifras del mes, qué Entidades y en qué orden, el mes en curso y el futuro, las 2 leyendas de correcciones y el tiempo. Un *Scenario* por criterio de HU-04 que sea de este ticket.
- **`api` (ADDED):** la consulta del reporte, sus parámetros y sus errores (casos 12 a 15 y 17).

Los escenarios de HU-04 sobre la pantalla, el celular y la impresión son de TK-09: no van aquí.

**Los textos,** ya comprobados en una copia con `openspec validate --strict`. Los demás *Scenarios* salen de los criterios de la ficha (readme, Ticket 8), uno por criterio. Un requisito no pasa de 500 caracteres.

`specs/reportes/spec.md`:

```markdown
### Requirement: Cifras del mes por Entidad y Medicamento

El reporte DEBE (MUST) dar, para un mes calendario en la hora del hogar, el saldo inicial, las entradas, las transferencias recibidas y enviadas, las bajas (total y por motivo) y el saldo final de cada Entidad y Medicamento con saldo o Movimientos en el mes. Inicial + entradas + recibidas − enviadas − bajas DEBE (MUST) ser igual al final.

#### Scenario: Septiembre de una residente (TK-08, criterio 2; caso 12)
- **GIVEN** el mock cargado y la base usada como `app_user`
- **WHEN** se pide el reporte de septiembre de 2026 de María
- **THEN** Atorvastatina da 0 + 30 − 29 = 1 y Metformina, 0 + 60 − 58 = 2
- **AND** sus bajas llevan el motivo CONSUMO y ninguna leyenda

### Requirement: Mes en curso y mes futuro

El saldo final del mes en curso DEBE (MUST) ser la Existencia de hoy. Un mes que aún no comienza DEBE (MUST) rechazarse sin calcular el reporte.

#### Scenario: Un mes que aún no comienza (TK-08, criterio 12; caso 17)
- **GIVEN** que hoy es 31 de octubre de 2026
- **WHEN** se pide el reporte de noviembre de 2026
- **THEN** se rechaza con `VALOR_FUERA_DE_RANGO` en `mes` y "El mes aún no comienza."
- **AND** no se consulta la base

### Requirement: Correcciones a la vista

Cada renglón DEBE (MUST) indicar si un Movimiento suyo del mes es una corrección (`incluye_correcciones`) y si alguno se corrigió después del fin del mes (`correcciones_posteriores`), con las 3 formas de corregir. En el mes en curso, `correcciones_posteriores` DEBE (MUST) ser `false`.

#### Scenario: Corregidos en un mes posterior (TK-08, criterio 9)
- **GIVEN** una entrada, una baja y una transferencia de octubre, corregidas en noviembre o en diciembre
- **WHEN** se pide el reporte de octubre con el mes ya cerrado
- **THEN** sus renglones llevan `correcciones_posteriores`, el de la transferencia en las 2 Entidades
- **AND** en el mes de la corrección llevan `incluye_correcciones`

### Requirement: Reporte rápido con un año de datos

El reporte DEBE (MUST) responder en menos de 1 segundo con un año de datos, también el del mes más viejo. El del mes anterior DEBE (MUST) usar `brin_movimiento_fecha`, y la búsqueda de las correcciones posteriores NO DEBE (MUST NOT) recorrer `movimiento` completo.

#### Scenario: Un año de datos (TK-08, criterio 15)
- **GIVEN** 175,200 Movimientos en 365 días
- **WHEN** se pide el mes en curso, el anterior y el de hace un año, de todas las Entidades y de una
- **THEN** cada reporte tarda menos de 1 segundo
```

`specs/api/spec.md`:

```markdown
### Requirement: Consulta del reporte mensual

`GET /api/v1/reportes/mensual` DEBE (MUST) devolver el reporte con la forma de `ReporteMensual`, sin paginar, a cualquier usuario con sesión. `anio` (2020 a 2100) y `mes` (1 a 12) son obligatorios, y `entidad_id`, opcional. Una Entidad que no existe DEBE (MUST) dar `404 NO_ENCONTRADO`.

#### Scenario: Una Entidad que no existe (TK-08, criterio 13; caso 15)
- **GIVEN** una sesión de `consulta.demo`
- **WHEN** consulta `anio=2026&mes=9&entidad_id=999`
- **THEN** recibe `404 NO_ENCONTRADO` con "No existe la entidad 999."

#### Scenario: El reporte coincide con las Existencias (TK-08, criterio 17; escenario 12)
- **GIVEN** el mock, una sesión de `consulta.demo` y la base usada como `app_user`
- **WHEN** se registran una entrada, una baja y una transferencia corregida, y se pide el reporte del mes real
- **THEN** sus renglones con saldo son los mismos, y en el mismo orden, que dan la API de existencias y la pantalla
- **AND** `v_conciliacion_existencia` queda vacía
```

### 0.3 Pendientes que retoma este ticket

Venían de la sección TK-08 de [`pendientes.md`](pendientes.md), que ya se vació.

| Pendiente | Qué hace este ticket |
|---|---|
| 1. El plan y el tiempo del reporte con un año de datos, y cómo se buscan las correcciones posteriores | **Se atiende:** 3 tests lentos (9 casos) con 175,200 Movimientos (sección 3.1) y las decisiones 1 y 5 |
| 2. El plan del historial con un año de datos | **Sale de aquí.** El historial no tiene requisito de tiempo. Queda anotado para después (`pendientes.md`, "Sin ticket") |
| 3. El plan de los conteos y un posible índice de más | **Sale de aquí,** por lo mismo |
| 4. Tests de la corrección en el mismo mes con los servicios reales | **Se atiende:** `test_las_3_formas_con_los_servicios_reales` |
| 5. `test_una_sola_busqueda_por_texto` (TK-10) falla con cualquier archivo nuevo que use `.execute()`, aunque no busque texto | **Se atiende:** `reportes/selectors.py` entra en la lista de ese test (sección 3.4) |

### 0.4 Cómo se calcula el saldo (lee esto antes de ver la consulta)

La base guarda la Existencia **de hoy**, no la de cada mes. Para saber cuánto había al terminar septiembre se va **hacia atrás**: a lo que hay hoy se le quita el efecto de todo lo que pasó después.

```
saldo final de septiembre   = Existencia de hoy − efecto de lo que pasó después de septiembre
saldo inicial de septiembre = Existencia de hoy − efecto de lo que pasó desde el 1 de septiembre
```

"Efecto" es lo que un Movimiento suma o resta a una Entidad: una entrada suma, una baja resta, y una transferencia resta al origen y suma al destino.

**Ejemplo, con el mock:** Metformina de María. Hoy hay 62. Desde el 1 de octubre su efecto fue +600 − 600 + 60 = +60. Entonces septiembre terminó en 62 − 60 = **2**.

**¿Por qué no hacia adelante** (sumar todo desde el primer Movimiento)? Porque cada año el reporte sería más lento. Se midió con tablas simplificadas y sin más carga:

| Reporte | Hacia adelante, 1 año | Hacia adelante, 5 años | Hacia atrás, 1 año | Hacia atrás, 5 años |
|---|---|---|---|---|
| El mes más reciente (el que se usa cada mes) | 74 ms | 175 ms | **9 ms** | **8 ms** |
| Un mes viejo | 17 ms | 271 ms | 87 ms | 35 ms |

Hacia atrás, el reporte de cada mes no se vuelve más lento con los años. El mes viejo tarda más, pero se pide poco y queda lejos de 1 segundo.

**Lo que hace falta para que sea correcto:** que `existencia.saldo` sea igual a la suma de los Movimientos. Eso ya lo garantiza `services.py` y lo vigila `v_conciliacion_existencia` (ADR-0011). Si un día no cuadrara, el reporte de los meses viejos tampoco cuadraría: primero se revisa esa vista.

### 0.5 Trampas

| Trampa | Qué pasa | Cómo se evita |
|---|---|---|
| Comparar el mes en UTC o con `fecha_hora::date` | Una baja de las 23:30 del día 30 cae en el mes siguiente. Además, la consulta no puede usar el índice | `inicio_del_dia()`, que da el instante de las 00:00 en la hora del hogar |
| Calcular las cifras con 2 consultas | Si alguien registra un Movimiento entre las 2, el reporte no cuadra | Una sola consulta: `test_las_cifras_salen_de_una_sola_consulta` |
| Contar la transferencia una vez | Solo marca o suma en una de las 2 Entidades | `lado` da 2 filas por transferencia |
| Poner el filtro de la Entidad en `corregidos` | No hace falta: se busca por el `id` del Movimiento original, que ya está filtrado | `test_por_entidad_tambien_se_marca_la_transferencia_corregida_despues` |
| Usar `json_object_agg` para los motivos | Los números llegan como `float` (ADR-0010) | `array_agg` de las claves y de los totales |
| `max_digits=10` en la respuesta | Si las entradas del mes suman más de 99,999,999.99, DRF falla y responde `500` | `campo_dosis()`, con 14 dígitos |
| `?anio=` (vacío) | DRF lo toma como texto inválido, no como omitido | `EnteroObligatorio` |
| Insertar 175,200 filas en la tabla real de pruebas | Al revertirse dejan filas muertas, y los planes de otros tests lentos cambian | El año de datos va en un esquema aparte (sección 3.1) |

### 0.6 Decisiones de diseño

1. **El saldo se calcula hacia atrás** (sección 0.4). Decidido por el dueño del producto el 2 de diciembre de 2026.
2. **SQL escrito a mano, no el ORM.** La consulta necesita unir 2 lados del mismo Movimiento, filtrar sumas y leer la Existencia, todo en una sentencia. Con el ORM serían varias. Los valores van como parámetros (`%(inicio)s`), nunca pegados al texto.
3. **El selector devuelve objetos propios** (`ReporteMensual`, `EntidadDelReporte`, `RenglonDelReporte`), inmutables. Los nombres son los del contrato, así la API y la pantalla no traducen nada.
4. **`hoy` es un argumento del selector y no un parámetro de la API.** Solo decide qué mes está en curso y cuál no comienza. `generado_en` es siempre la hora real (HU-04).
5. **Las correcciones posteriores se buscan solo por fecha.** PostgreSQL elige el índice: con un año de datos usó `uq_movimiento_corrige`. No se crea otro (ADR-0018). En el mes en curso no se buscan.
6. **Una Entidad que no existe es `404`.** En `GET /existencias` da una lista vacía, pero aquí el contrato declara el `404` (caso 15).
7. **Una Entidad sin nada en el mes es `200`, con la lista vacía.** Existe, así que no es un error.
8. **Si el mes no comienza y la Entidad no existe, gana el `400`:** el mes se revisa primero y sin consultar la base.
9. **Los Residentes egresados y los Medicamentos dados de baja aparecen** si tuvieron saldo o Movimientos en el mes (HU-04).
10. **`APIView` y no `ListAPIView`:** el reporte no se pagina. `pagina` y `por_pagina` se ignoran, como cualquier parámetro desconocido. La sección 4.7 del readme ya lo dice.
11. **La API pide solo sesión** (sección 4.2), también a un usuario sin grupo, como las otras 2 consultas. El permiso `view_movimiento` lo pedirá la pantalla (TK-09).
12. **`_inicio_del_dia` pasa a llamarse `inicio_del_dia`,** porque ahora la usan 2 apps. Es solo el nombre.
13. **El mensaje es "El mes aún no comienza.",** con punto, como los demás de la API.
14. **Las sumas del mes no tienen máximo en el contrato** (`TotalDelMes`). Cada Movimiento admite hasta 99,999,999.99, y la suma puede pasar de ahí. Los saldos sí lo conservan: son los de una Existencia.
15. **El mes futuro se avisa al final.** Los demás errores de los parámetros salen juntos en un solo `400`. Este sale solo, cuando los demás están bien, porque depende de la fecha de hoy y lo decide el selector. Ejemplo: `anio=2100&mes=1&entidad_id=abc` avisa primero de `entidad_id`.
16. **`generado_en` se toma antes de la consulta.** Así el reporte incluye todo lo que ya estaba confirmado a esa hora; también puede incluir algo confirmado un instante después. Si se tomara después, podría faltarle una corrección anterior a su hora. Lo comprueba `test_generado_en_se_toma_antes_de_calcular`.
17. **`inicio_del_dia` se queda en `inventario/selectors.py`.** La usan 2 apps; moverla cambiaría código de TK-07 sin ganar nada.

### 0.7 Cómo funciona una petición (lee esto antes de programar)

```
GET /api/v1/reportes/mensual?anio=2026&mes=9&entidad_id=101      (cookie sessionid)
   │
   ├─ ConsultaApiMixin: ¿método distinto de GET o HEAD?  → 405
   ├─ SesionDjango + IsAuthenticated: ¿sin sesión?        → 401
   ├─ ReporteMensualApi.get
   │    ConsultaReporteMensual valida TODOS los parámetros → 400, un error por parámetro
   │    reporte_mensual(anio=2026, mes=9, entidad_id=101)                (punto 13)
   │      ├─ ¿el mes aún no comienza?   → MesNoComienza   → 400
   │      ├─ ¿la Entidad no existe?     → EntidadNoExiste → 404
   │      ├─ 1 consulta: todas las cifras
   │      └─ 2 consultas: nombres y orden de Entidades y Medicamentos
   ├─ ReporteMensualSerializer: la forma de ReporteMensual, con números y la hora del hogar
   └─ no-store en la respuesta
200 {"anio": 2026, "mes": 9, ..., "entidades": [{María: [Atorvastatina, Metformina]}]}
```

La vista no decide nada: valida, llama al selector y traduce 2 excepciones. La base de TK-05 ya resuelve la sesión, los errores y `no-store`: no los vuelvas a escribir.

---

## 1. Archivos que vas a crear o modificar

| Archivo | Qué |
|---|---|
| `app/apps/reportes/__init__.py`, `apps.py`, `tests/__init__.py` | **Nuevos.** La app |
| `app/apps/reportes/exceptions.py` | **Nuevo.** `MesNoComienza` y `EntidadNoExiste` |
| `app/apps/reportes/selectors.py` | **Nuevo.** La consulta y `reporte_mensual` |
| `app/apps/reportes/tests/test_selectors.py` | **Nuevo** |
| `app/config/settings/base.py` | `"apps.reportes"` en `INSTALLED_APPS` |
| `app/apps/inventario/selectors.py` | `_inicio_del_dia` → `inicio_del_dia` (3 lugares) |
| `app/apps/api/serializers.py`, `views.py`, `urls.py` | Se **agrega**; no se cambia lo que hay |
| `app/apps/api/tests/test_views_reporte_mensual.py` | **Nuevo** |
| `app/apps/inventario/tests/test_integracion.py` | Escenario 12 |
| `app/apps/catalogo/tests/test_selectors.py` | 1 archivo más en la lista de `test_una_sola_busqueda_por_texto` |
| `docs/tickets/integracion.md` | Escenario 12 |

**Puntos de integración:**

| Capa | Qué aporta o usa |
|---|---|
| Base de datos | Lee `movimiento`, `existencia`, `motivo_baja`, `entidad`, `residente`, `medicamento` y `presentacion`. Usa `brin_movimiento_fecha` y `uq_movimiento_corrige`, que ya existen |
| Backend | `reporte_mensual` (punto 13) y `GET /api/v1/reportes/mensual` (punto 20) |
| Frontend | Nada en este ticket. TK-09 llamará a `reporte_mensual`, no a la API |

Sin migraciones: la app no tiene modelos.

**El contrato cambia en un punto:** `docs/api/openapi.yaml` suma el esquema `TotalDelMes`, sin máximo, para las sumas de `LineaReporte` (entradas, transferencias, bajas y cada motivo). Los 2 saldos siguen con `Saldo`. Solo `GET /reportes/mensual` usa `LineaReporte`.

**No cambian:** `pruebas.py`, `conftest.py`, `services.py`, las pantallas ni los tests que ya existían, salvo los 2 de la tabla. Si otro de esos tests falla, el error está en el código nuevo, no en el test.

### 1.1 Archivos compartidos: con quién choca cada uno

| Archivo | Quién más lo toca | Qué hace TK-08 |
|---|---|---|
| `app/apps/api/serializers.py`, `views.py` y `urls.py` | TK-05 y TK-10 | Agrega clases y una ruta, al final |
| `app/apps/api/errores.py` | TK-05 y TK-10 | Nada: solo lo usa |
| `app/apps/inventario/selectors.py` | TK-03, TK-04, TK-07 y TK-10 | Solo el cambio de nombre a `inicio_del_dia` |
| `app/apps/inventario/tests/test_integracion.py` | TK-03 a TK-07 y TK-10 | Agrega el escenario 12 (el 11 es de TK-10) |
| `app/apps/catalogo/tests/test_selectors.py` | TK-10 | Agrega `reportes/selectors.py` a una lista y exige 1 sola coincidencia en él |
| `docs/api/openapi.yaml` | Todos los de la API | Agrega `TotalDelMes` (decisión 14) |
| `readme.md`, `CLAUDE.md`, `pendientes.md`, `integracion.md` y `06-tickets-trabajo.md` | Todos | Al cerrar, en el commit de este ticket |

**TK-10 ya está cerrado.** **TK-09 va después:** necesita el punto 13.

---

## 2. Tareas paso a paso

El orden es el de `implementar-ticket`: primero los tests, en rojo, y después el código.

> Tabla de avance: paso 0 ☑ · paso 1 ☑ · paso 2 ☑ · paso 3 ☑ · paso 4 ☑ · paso 5 ☑.

### Paso 0. Tests en rojo (≈ 30 min)

1. **Comprueba** los requisitos de la sección 0.2.
2. **Crea** `app/apps/reportes/__init__.py` y `app/apps/reportes/tests/__init__.py`, vacíos. Sin ellos, pytest no encuentra los tests como los demás.
3. **Escribe los tests de la sección 3,** en sus 4 archivos. Desde aquí quedan congelados: ningún paso posterior los toca.
4. **Míralos fallar,** cada archivo por separado:

```bash
dtest apps/reportes -q
# ERROR ... ModuleNotFoundError: No module named 'apps.reportes.exceptions'   (ningún test corre)
dtest apps/api/tests/test_views_reporte_mensual.py -q
# ERROR ... ImportError: cannot import name 'selectors' from 'apps.reportes'   (ningún test corre)
dtest apps/inventario/tests/test_integracion.py -q
# 1 failed, 11 passed: solo falla el escenario 12 (NoReverseMatch dentro del test)
dtest apps/catalogo/tests/test_selectors.py -q -m "not lento"
# 1 failed, 57 passed: solo falla test_una_sola_busqueda_por_texto (aún no existe reportes/selectors.py)
```

Así avanza el rojo con cada paso (comprobado en una copia limpia):

| Al terminar | `apps/reportes` | `test_views_reporte_mensual.py` | Escenario 12 | La lista de `catalogo` |
|---|---|---|---|---|
| Paso 1 | Igual | Igual | Igual | Igual |
| Paso 2 | Cambia: falta `apps.reportes.selectors` | Igual | Igual | Igual |
| Paso 3 | **64 en verde** (9 son lentos) | Cambia: `NoReverseMatch` (falta la ruta) | Igual | **En verde** |
| Paso 4 | 64 en verde | **50 en verde**, con el contrato del paso 4 | **En verde** | En verde |

### Paso 1. La app y el cambio de nombre (≈ 10 min)

1. Crea `app/apps/reportes/apps.py`:

```python
from django.apps import AppConfig


class ReportesConfig(AppConfig):
    name = "apps.reportes"
    label = "reportes"
    verbose_name = "Reportes"
```

2. En `app/config/settings/base.py`, agrega `"apps.reportes",` después de `"apps.conteos",`.
3. En `app/apps/inventario/selectors.py`, cambia `_inicio_del_dia` por `inicio_del_dia` en sus 3 lugares (la definición y 2 usos). Ningún test la usa.
4. Comprueba: `dj check` sin errores, y `dtest apps/inventario apps/conteos -q -m "not lento" --deselect apps/inventario/tests/test_integracion.py::test_el_reporte_coincide_con_las_existencias` en verde. El escenario 12 sigue en rojo hasta el paso 4.

### Paso 2. Las excepciones (≈ 5 min)

`app/apps/reportes/exceptions.py`:

```python
"""Errores del reporte mensual (TK-08). Los traducen la API (TK-08) y la pantalla (TK-09)."""


class ErrorReporte(Exception):
    """Base: code es el de la sección 4.4; campo, el parámetro que lo causa."""

    code: str
    campo: str

    def __init__(self, mensaje: str):
        self.mensaje = mensaje
        super().__init__(mensaje)


class MesNoComienza(ErrorReporte):
    """El mes pedido es posterior al de hoy (HU-04, "Mes que aún no comienza")."""

    code = "VALOR_FUERA_DE_RANGO"
    campo = "mes"

    def __init__(self):
        super().__init__("El mes aún no comienza.")


class EntidadNoExiste(ErrorReporte):
    code = "NO_ENCONTRADO"
    campo = "entidad_id"

    def __init__(self, entidad_id: int):
        super().__init__(f"No existe la entidad {entidad_id}.")
```

### Paso 3. El selector (≈ 60 min)

`app/apps/reportes/selectors.py`:

```python
"""Reporte mensual de Movimientos y saldos (TK-08, HU-04; punto de integración 13).

Lo usan la API (TK-08) y la pantalla (TK-09). Solo lee: no escribe ni bloquea (ADR-0011).
"""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db import connection
from django.utils import timezone

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.expresiones import sin_acentos
from apps.inventario.selectors import inicio_del_dia

from .exceptions import EntidadNoExiste, MesNoComienza

# Una sola consulta, para que todas las cifras salgan del mismo instante: con 2, un Movimiento
# confirmado entre ellas descuadraría el reporte (READ COMMITTED da una foto por sentencia).
#
# El saldo se calcula hacia atrás: la Existencia de hoy menos lo que pasó después. Así el reporte
# del mes anterior lee 1 o 2 meses de Movimientos, no toda la historia (guía, decisión 1).
#
# - lado: los Movimientos desde el inicio del mes hasta hoy, una fila por Entidad que tocan (una
#   Transferencia da 2). efecto es lo que suma (+) o resta (-) a esa Entidad.
# - corregidos: los originales corregidos después del mes; vacío si el mes es el de hoy. Busca solo
#   por fecha, así que encuentra cada corrección por un índice (el planificador elige cuál).
# - Toda Existencia con Movimientos tiene su fila (_bloquear_saldos la crea), así que basta partir
#   de existencia. Se omite lo que no tuvo saldo ni Movimientos en el mes.
CONSULTA = """
WITH lado AS (
    SELECT id, entidad_destino_id AS entidad_id, medicamento_id, tipo, motivo_baja_id,
           corrige_a_id, cantidad, cantidad AS efecto, fecha_hora < %(fin)s AS del_mes
      FROM movimiento
     WHERE fecha_hora >= %(inicio)s AND entidad_destino_id IS NOT NULL
       AND (%(entidad)s::bigint IS NULL OR entidad_destino_id = %(entidad)s)
    UNION ALL
    SELECT id, entidad_origen_id, medicamento_id, tipo, motivo_baja_id,
           corrige_a_id, cantidad, -cantidad, fecha_hora < %(fin)s
      FROM movimiento
     WHERE fecha_hora >= %(inicio)s AND entidad_origen_id IS NOT NULL
       AND (%(entidad)s::bigint IS NULL OR entidad_origen_id = %(entidad)s)
),
corregidos AS (
    SELECT corrige_a_id FROM movimiento correccion
     WHERE %(cerrado)s AND fecha_hora >= %(fin)s AND corrige_a_id IS NOT NULL
),
suma AS (
    SELECT entidad_id, medicamento_id,
           sum(efecto) AS desde_inicio,
           sum(efecto) FILTER (WHERE NOT del_mes) AS despues,
           bool_or(del_mes) AS con_movimientos,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'ENTRADA') AS entradas,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'TRANSFERENCIA' AND efecto > 0)
               AS recibidas,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'TRANSFERENCIA' AND efecto < 0)
               AS enviadas,
           sum(cantidad) FILTER (WHERE del_mes AND tipo = 'BAJA') AS bajas,
           bool_or(del_mes AND corrige_a_id IS NOT NULL) AS incluye,
           bool_or(del_mes AND id IN (SELECT corrige_a_id FROM corregidos)) AS posteriores
      FROM lado
     GROUP BY entidad_id, medicamento_id
),
motivo AS (
    SELECT entidad_id, medicamento_id, array_agg(clave ORDER BY clave) AS claves,
           array_agg(total ORDER BY clave) AS totales
      FROM (SELECT lado.entidad_id, lado.medicamento_id, mb.clave, sum(lado.cantidad) AS total
              FROM lado JOIN motivo_baja mb ON mb.id = lado.motivo_baja_id
             WHERE lado.del_mes
             GROUP BY lado.entidad_id, lado.medicamento_id, mb.clave) por_clave
     GROUP BY entidad_id, medicamento_id
)
SELECT e.entidad_id, e.medicamento_id,
       e.saldo - coalesce(s.desde_inicio, 0),
       coalesce(s.entradas, 0), coalesce(s.recibidas, 0), coalesce(s.enviadas, 0),
       coalesce(s.bajas, 0), m.claves, m.totales,
       e.saldo - coalesce(s.despues, 0),
       coalesce(s.incluye, false), coalesce(s.posteriores, false)
  FROM existencia e
  LEFT JOIN suma s ON s.entidad_id = e.entidad_id AND s.medicamento_id = e.medicamento_id
  LEFT JOIN motivo m ON m.entidad_id = e.entidad_id AND m.medicamento_id = e.medicamento_id
 WHERE (%(entidad)s::bigint IS NULL OR e.entidad_id = %(entidad)s)
   AND (coalesce(s.con_movimientos, false) OR e.saldo <> coalesce(s.desde_inicio, 0))
"""


@dataclass(frozen=True)
class RenglonDelReporte:
    """LineaReporte de openapi.yaml. Siempre: saldo_inicial + entradas + transferencias_recibidas
    - transferencias_enviadas - bajas = saldo_final."""

    medicamento: Medicamento
    saldo_inicial: Decimal
    entradas: Decimal
    transferencias_recibidas: Decimal
    transferencias_enviadas: Decimal
    bajas: Decimal
    bajas_por_motivo: dict[str, Decimal]
    saldo_final: Decimal
    incluye_correcciones: bool
    correcciones_posteriores: bool


@dataclass(frozen=True)
class EntidadDelReporte:
    entidad: Entidad
    medicamentos: list[RenglonDelReporte]


@dataclass(frozen=True)
class ReporteMensual:
    """ReporteMensual de openapi.yaml, más en_curso y las 2 leyendas del encabezado (TK-09)."""

    anio: int
    mes: int
    desde: date
    hasta: date
    generado_en: datetime
    en_curso: bool
    entidades: list[EntidadDelReporte]

    @property
    def incluye_correcciones(self) -> bool:
        return any(r.incluye_correcciones for e in self.entidades for r in e.medicamentos)

    @property
    def correcciones_posteriores(self) -> bool:
        return any(r.correcciones_posteriores for e in self.entidades for r in e.medicamentos)


def reporte_mensual(
    *, anio: int, mes: int, entidad_id: int | None = None, hoy: date | None = None
) -> ReporteMensual:
    """Saldos y Movimientos de un mes, por Entidad y Medicamento (HU-04).

    - El mes se mide en la hora del hogar: una baja de las 23:30 del 30 de septiembre es de
      septiembre, aunque en UTC ya sea 1 de octubre.
    - Aparecen las Existencias con saldo o Movimientos en el mes, también las de Residentes
      egresados y las de Medicamentos dados de baja. Orden de HU-02: el Hogar, los Residentes por
      apellido, y sus Medicamentos por nombre.
    - hoy (por omisión, la fecha actual en la hora del hogar) solo decide qué mes está en curso y
      cuál no comienza. En el mes de hoy no se buscan correcciones posteriores. generado_en es
      siempre la hora real.
    - anio y mes llegan ya validados (mes de 1 a 12): los valida la API o el formulario.

    Lanza: MesNoComienza; EntidadNoExiste.

    Ejemplo, con el mock: reporte_mensual(anio=2026, mes=9, entidad_id=101) -> María,
    Atorvastatina 0 + 30 - 29 = 1 y Metformina 0 + 60 - 58 = 2.
    """
    if hoy is None:
        hoy = timezone.localdate(timezone=timezone.get_default_timezone())
    desde = date(anio, mes, 1)
    hasta = date(anio, mes, monthrange(anio, mes)[1])
    if desde > hoy:
        raise MesNoComienza()
    if entidad_id is not None and not Entidad.objects.filter(pk=entidad_id).exists():
        raise EntidadNoExiste(entidad_id)

    en_curso = hoy <= hasta
    generado_en = timezone.now()
    with connection.cursor() as cursor:
        cursor.execute(
            CONSULTA,
            {
                "inicio": inicio_del_dia(desde),
                "fin": inicio_del_dia(hasta + timedelta(days=1)),
                "entidad": entidad_id,
                "cerrado": not en_curso,
            },
        )
        filas = cursor.fetchall()
    return ReporteMensual(
        anio=anio,
        mes=mes,
        desde=desde,
        hasta=hasta,
        generado_en=generado_en,
        en_curso=en_curso,
        entidades=_por_entidad(filas),
    )


def _por_entidad(filas: list[tuple]) -> list[EntidadDelReporte]:
    """Agrupa y ordena las filas de CONSULTA con 2 consultas más, sean cuantas sean."""
    cifras = {(fila[0], fila[1]): fila[2:] for fila in filas}
    entidades = (
        Entidad.objects.filter(pk__in={entidad for entidad, _ in cifras})
        .select_related("residente")
        .order_by(
            "tipo",  # "HOGAR" < "RESIDENTE": el mismo orden que buscar_existencias
            sin_acentos("residente__primer_apellido"),
            sin_acentos("residente__primer_nombre"),
            sin_acentos("residente__segundo_apellido"),
            sin_acentos("residente__segundo_nombre"),
            "id",
        )
    )
    medicamentos = list(
        Medicamento.objects.filter(pk__in={medicamento for _, medicamento in cifras})
        .select_related("presentacion")
        .order_by(sin_acentos("nombre_comercial"), "concentracion", "id")
    )
    return [
        EntidadDelReporte(
            entidad=entidad,
            medicamentos=[
                _renglon(medicamento, cifras[entidad.pk, medicamento.pk])
                for medicamento in medicamentos
                if (entidad.pk, medicamento.pk) in cifras
            ],
        )
        for entidad in entidades
    ]


def _renglon(medicamento: Medicamento, cifras: tuple) -> RenglonDelReporte:
    inicial, entradas, recibidas, enviadas, bajas, claves, totales, final, incluye, post = cifras
    return RenglonDelReporte(
        medicamento=medicamento,
        saldo_inicial=inicial,
        entradas=entradas,
        transferencias_recibidas=recibidas,
        transferencias_enviadas=enviadas,
        bajas=bajas,
        bajas_por_motivo=dict(zip(claves or [], totales or [], strict=True)),
        saldo_final=final,
        incluye_correcciones=incluye,
        correcciones_posteriores=post,
    )
```

**Para entender la consulta, léela en este orden:**

| Parte | Qué hace |
|---|---|
| `lado` | Los Movimientos desde el inicio del mes hasta hoy. Una transferencia sale 2 veces: una por cada Entidad |
| `corregidos` | Los `id` de los Movimientos que se corrigieron después del mes |
| `suma` | Las cifras por Entidad y Medicamento. `desde_inicio` y `despues` son los efectos de la sección 0.4 |
| `motivo` | Las bajas del mes por motivo |
| El `SELECT` final | Parte de la Existencia de hoy y resta. Deja fuera lo que no tuvo saldo ni Movimientos en el mes |

Comprueba: `dtest apps/reportes -q` da 64 en verde, con los 9 lentos.

### Paso 4. La API (≈ 30 min)

1. Al **final** de `app/apps/api/serializers.py`:

```python
ANIO_MINIMO, ANIO_MAXIMO = 2020, 2100  # openapi.yaml
MENSAJE_ANIO = f"El año debe ser un número entero de {ANIO_MINIMO} a {ANIO_MAXIMO}."
MENSAJE_MES = "El mes debe ser un número entero de 1 a 12."
ERRORES_DE_ENTERO = ("invalid", "min_value", "max_value", "max_string_length")


class EnteroObligatorio(serializers.IntegerField):
    """Un entero obligatorio: vacío equivale a omitido (CAMPO_REQUERIDO), como en los filtros.

    Sin esto, DRF toma ?anio= como un texto que no es un número (TIPO_INVALIDO).
    """

    def get_value(self, dictionary):
        valor = super().get_value(dictionary)
        return serializers.empty if valor == "" else valor


class ConsultaReporteMensual(serializers.Serializer):
    """Los parámetros de GET /reportes/mensual, que no es paginada.

    anio y mes son obligatorios: omitidos o vacíos dan CAMPO_REQUERIDO. Que el mes no haya
    comenzado lo decide el selector, porque depende de la fecha de hoy.
    """

    anio = EnteroObligatorio(
        min_value=ANIO_MINIMO,
        max_value=ANIO_MAXIMO,
        error_messages={
            "required": "El año es obligatorio.",
            **dict.fromkeys(ERRORES_DE_ENTERO, MENSAJE_ANIO),
        },
    )
    mes = EnteroObligatorio(
        min_value=1,
        max_value=12,
        error_messages={
            "required": "El mes es obligatorio.",
            **dict.fromkeys(ERRORES_DE_ENTERO, MENSAJE_MES),
        },
    )
    entidad_id = campo_id()


def campo_dosis() -> serializers.DecimalField:
    """Dosis del reporte. 14 dígitos y no 10: una suma del mes puede pasar de numeric(10,2), y
    DRF fallaría (un 500) al redondearla a 10."""
    return serializers.DecimalField(max_digits=14, decimal_places=2)


class RenglonDelReporteSerializer(serializers.Serializer):
    """LineaReporte de openapi.yaml."""

    medicamento = MedicamentoResumenSerializer()
    saldo_inicial = campo_dosis()
    entradas = campo_dosis()
    transferencias_recibidas = campo_dosis()
    transferencias_enviadas = campo_dosis()
    bajas = campo_dosis()
    bajas_por_motivo = serializers.DictField(child=campo_dosis())
    saldo_final = campo_dosis()
    incluye_correcciones = serializers.BooleanField()
    correcciones_posteriores = serializers.BooleanField()


class EntidadDelReporteSerializer(serializers.Serializer):
    entidad = EntidadResumenSerializer()
    medicamentos = RenglonDelReporteSerializer(many=True)


class ReporteMensualSerializer(serializers.Serializer):
    """ReporteMensual de openapi.yaml. en_curso y las leyendas del encabezado son de la pantalla."""

    anio = serializers.IntegerField()
    mes = serializers.IntegerField()
    desde = serializers.DateField()
    hasta = serializers.DateField()
    generado_en = serializers.DateTimeField()
    entidades = EntidadDelReporteSerializer(many=True)
```

2. En `app/apps/api/views.py`, agrega estos imports (ruff los ordena) y, en el `import` de `.serializers`, `ConsultaReporteMensual` y `ReporteMensualSerializer`:

```python
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reportes import selectors as selectores_de_reportes
from apps.reportes.exceptions import EntidadNoExiste, MesNoComienza
```

> Importa el **módulo** `selectors`, no la función: el test del `500` la sustituye ahí.

3. Al **final** de `app/apps/api/views.py`:

```python
class ReporteMensualApi(ConsultaApiMixin, APIView):
    """GET /api/v1/reportes/mensual (sección 4.5; casos 12 a 15 y 17 de la sección 4.6).

    No pagina: devuelve el mes completo. Las cifras son las de reporte_mensual (punto 13), las
    mismas que mostrará la pantalla (TK-09).
    """

    consulta_class = ConsultaReporteMensual

    def get(self, request):
        consulta = self.validar_consulta()
        try:
            reporte = selectores_de_reportes.reporte_mensual(**consulta.validated_data)
        except MesNoComienza as exc:
            # max_value sale como VALOR_FUERA_DE_RANGO (errores.py)
            error = exceptions.ErrorDetail(exc.mensaje, code="max_value")
            raise exceptions.ValidationError({exc.campo: [error]}) from exc
        except EntidadNoExiste as exc:
            raise exceptions.NotFound(exc.mensaje) from exc
        return Response(ReporteMensualSerializer(reporte).data)
```

4. En `app/apps/api/urls.py`, dentro de `urlpatterns`:

```python
    path("reportes/mensual", views.ReporteMensualApi.as_view(), name="reporte-mensual"),
```

5. En `docs/api/openapi.yaml`, agrega el esquema `TotalDelMes` antes de `Diferencia`:

```yaml
    TotalDelMes:
      description: |
        Suma de las dosis de varios movimientos de un mes. No tiene máximo: cada movimiento admite hasta
        99999999.99, y la suma puede pasar de ahí.
      type: number
      minimum: 0
```

   En `LineaReporte`, cambia `Saldo` por `TotalDelMes` en `entradas`, `transferencias_recibidas`, `transferencias_enviadas`, `bajas` y los valores de `bajas_por_motivo`. `saldo_inicial` y `saldo_final` siguen con `Saldo`. Sin este paso falla `test_una_suma_mayor_que_el_maximo_de_una_cantidad`.

Comprueba: `dtest apps/api -q` y `dtest -m integracion -q`, todo en verde.

### Paso 5. Verde, verificación y documentos (≈ 30 min)

1. Toda la sección 5.
2. Actualiza los documentos:

| Documento | Qué cambia |
|---|---|
| readme, sección 6, Ticket 8 | Los criterios y la definición de hecho, marcados, y un párrafo **Avance** con la fecha, la cobertura y las desviaciones |
| readme, sección 6, plan | El avance en puntos y el paso 5 del orden de ejecución |
| `CLAUDE.md`, "Estado del repositorio" | La app `reportes`, el punto 13 y que la API ya tiene sus 3 consultas |
| `docs/tickets/integracion.md` | La "Ampliación de TK-08" (texto abajo) y el número de escenarios |
| `docs/tickets/pendientes.md` | Los pendientes que deje este ticket |
| Esta guía | La nota de cierre al inicio y las casillas de la sección 6 |
| `05-historias-usuario.md` y `06-tickets-trabajo.md` | Los anexos, regenerados, y el transcript |

   Texto para `integracion.md`, después de la "Ampliación de TK-10":

   > **Ampliación de TK-08 (el reporte mensual):** el reporte agregó el escenario 12 (readme, sección 6, prueba de integración), `test_el_reporte_coincide_con_las_existencias`. Carmen recibe 30 Eutirox y se le da de baja 1.5 por rotura. El Hogar le transfiere 9 Omeprazol, y la transferencia se corrige. El reporte del mes real termina en Eutirox 61.5 y Omeprazol 0 para Carmen. Sus renglones con saldo son los mismos, y en el mismo orden, que dan `GET /api/v1/existencias` y la pantalla, y `v_conciliacion_existencia` queda vacía. El código está en la [guía de TK-08](TK-08-reporte-mensual.md), sección 3.3.

3. En el PR: la salida de los `lento`, la cobertura, la prueba de humo y el aviso del punto 13.
4. Cierra con `/openspec-verify-change` y `/openspec-archive-change`.

---

## 3. Tests requeridos

El rojo esperado está en el paso 0.

**Qué criterio cubre cada test:**

| Criterio de HU-04 | Test |
|---|---|
| Septiembre y octubre, todas las Entidades y una | `test_las_cifras_del_mes_de_todas_las_entidades`, `test_las_cifras_del_mes_de_una_entidad` |
| El saldo cuadra en cada renglón | `cuadra()`, dentro de los anteriores y de los de correcciones |
| Bajas por motivo (CONSUMO, MERMA, CADUCIDAD, ROTURA, CORRECCION) | `test_las_bajas_por_motivo`, `test_varios_motivos_en_un_renglon` |
| Tempra no aparece en octubre | `test_un_mes_en_cero_no_muestra_el_renglon` |
| El orden | `test_el_orden`, `test_el_orden_no_depende_de_los_acentos` |
| Mes en curso = Existencia de hoy | `test_el_mes_en_curso_termina_en_la_existencia_de_hoy` |
| Mes que aún no comienza | `test_un_mes_que_aun_no_comienza` (en el selector y en la API) |
| La hora del hogar | `test_el_mes_se_mide_en_la_hora_del_hogar`, `test_la_hora_del_hogar_no_depende_de_la_zona_activa` |
| Las 3 formas de corregir, en el mismo mes | `test_las_3_formas_corregidas_en_el_mismo_mes`, `test_las_3_formas_con_los_servicios_reales` |
| Las 3 formas, en el mes siguiente y 2 meses después | `test_las_3_formas_corregidas_en_un_mes_posterior` |
| Las 2 leyendas en un renglón, y la frontera | `test_un_renglon_con_las_2_leyendas`, `test_la_frontera_de_una_correccion_posterior` |
| Menos de 1 s, con índices | los 3 tests `lento` (9 casos) |
| Casos 12 a 15 y 17 | `test_views_reporte_mensual.py` |

### 3.1 `apps/reportes/tests/test_selectors.py` (nuevo)

**El año de datos** (`anio_de_datos`) va en un esquema aparte llamado `anio`, con los mismos índices que la tabla real. `search_path` hace que el selector lo lea sin cambiar nada. Así las tablas reales quedan limpias y el test tarda 1 a 3 segundos en preparar los datos. Todo se deshace al terminar.

```python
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
```

### 3.2 `apps/api/tests/test_views_reporte_mensual.py` (nuevo)

```python
"""GET /api/v1/reportes/mensual (TK-08): los casos 12 a 15 y 17 de la sección 4.6, contra
openapi.yaml.

Capa HTTP, como test_views_existencias.py (TK-05): cada respuesta se valida con validar_contrato o
validar_problema (punto de integración 20) y los tests con datos del mock corren como app_user. Las
cifras de cada renglón se prueban en apps/reportes/tests/test_selectors.py: aquí, que la respuesta
lleve esas mismas.

El mes en curso es el real y el mes futuro es el del caso 17 (año 2100): la API no recibe hoy.

Rojo esperado: ImportError (cannot import name 'selectors' from 'apps.reportes') al recolectar el
módulo. Con el selector ya escrito y sin la ruta, NoReverseMatch ('reporte-mensual').
"""

import copy
import logging
import re
from datetime import datetime, timedelta
from decimal import Decimal

import jsonschema
import pytest
from django.conf import settings
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Usuario
from apps.inventario import services
from apps.inventario.models import Existencia, Movimiento
from apps.reportes import selectors
from pruebas import ejecutar_sql, validar_contrato, validar_esquema, validar_problema

pytestmark = [pytest.mark.django_db, pytest.mark.http]
URL = reverse("api:reporte-mensual")
RUTA = "/reportes/mensual"
SEPTIEMBRE = {"anio": 2026, "mes": 9}
MENSAJE_ANIO = "El año debe ser un número entero de 2020 a 2100."
MENSAJE_MES = "El mes debe ser un número entero de 1 a 12."
MENSAJE_ID = "Debe ser un número entero de 1 a 9223372036854775807."


@pytest.fixture
def cliente(client, como_app_user):
    """consulta.demo (Solo lectura): los 2 grupos consultan la API (sección 4.2)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


def consultar(cliente, **parametros):
    respuesta = cliente.get(URL, parametros)
    return respuesta, validar_contrato(respuesta, ruta=RUTA)


def de_la_entidad(datos, entidad_id):
    """{nombre del Medicamento: renglón} de una Entidad del reporte."""
    (grupo,) = [e for e in datos["entidades"] if e["entidad"]["id"] == entidad_id]
    return {r["medicamento"]["nombre_comercial"]: r for r in grupo["medicamentos"]}


def cifras(renglon):
    """Como Decimal: el JSON las trae como float (ADR-0010)."""
    return tuple(
        Decimal(str(renglon[campo]))
        for campo in (
            "saldo_inicial",
            "entradas",
            "transferencias_recibidas",
            "transferencias_enviadas",
            "bajas",
            "saldo_final",
        )
    )


def mes_de(movimiento):
    """El año y el mes de un Movimiento, en la hora del hogar: no cambian aunque cambie el mes
    mientras corre el test."""
    dia = timezone.localdate(movimiento.fecha_hora, timezone.get_default_timezone())
    return {"anio": dia.year, "mes": dia.month}


def calcula_el_reporte(captura):
    return any("movimiento" in consulta["sql"] for consulta in captura.captured_queries)


# ---------- Sesión y permisos ----------


def test_sin_sesion_responde_401(client):
    # Caso 1, en este recurso; HU-04: "sin sesión, 401"
    respuesta = client.get(URL, SEPTIEMBRE)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 401
    assert (datos["code"], datos["instance"]) == ("NO_AUTENTICADO", "/api/v1/reportes/mensual")
    assert respuesta["WWW-Authenticate"] == 'Session realm="api"'


@pytest.mark.parametrize("usuario", ["consulta.demo", "operador.demo", "sin.grupo"])
def test_con_sesion_responde_200(client, como_app_user, usuario):
    # Los 2 grupos, y también un usuario sin grupo: la API pide solo sesión (sección 4.2)
    if usuario == "sin.grupo":
        Usuario.objects.create(username=usuario)
    client.force_login(Usuario.objects.get(username=usuario))
    respuesta, datos = consultar(client, **SEPTIEMBRE)
    assert respuesta.status_code == 200
    assert len(datos["entidades"]) == 4


# ---------- Las cifras (casos 12 y 13) ----------


def test_septiembre_de_maria(cliente):
    # Caso 12; HU-04: "La API devuelve lo mismo que la pantalla"
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=101)
    maria = de_la_entidad(datos, 101)
    assert list(maria) == ["Atorvastatina", "Metformina"]
    assert cifras(maria["Atorvastatina"]) == (0, 30, 0, 0, 29, 1)
    assert cifras(maria["Metformina"]) == (0, 60, 0, 0, 58, 2)
    for r in maria.values():
        assert (r["incluye_correcciones"], r["correcciones_posteriores"]) == (False, False)


def test_octubre_de_maria_con_la_correccion(cliente):
    # Caso 13
    _, datos = consultar(cliente, anio=2026, mes=10, entidad_id=101)
    maria = de_la_entidad(datos, 101)
    metformina = maria["Metformina"]
    assert cifras(metformina) == (2, 660, 0, 0, 600, 62)
    assert metformina["bajas_por_motivo"] == {"CORRECCION": 600}
    assert metformina["incluye_correcciones"] is True
    # Con el reloj real octubre ya terminó o no, pero nadie corrigió el 24 después
    assert metformina["correcciones_posteriores"] is False
    atorvastatina = maria["Atorvastatina"]
    assert cifras(atorvastatina) == (1, 0, 0, 0, 0, 1)
    assert atorvastatina["bajas_por_motivo"] == {}
    assert atorvastatina["incluye_correcciones"] is False
    assert atorvastatina["correcciones_posteriores"] is False


def test_la_forma_exacta_de_la_respuesta(cliente):
    # ReporteMensual de openapi.yaml, campo por campo: ninguno de más (no declara
    # additionalProperties: false en todos sus objetos, así que el validador no lo vería)
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=101)
    assert set(datos) == {"anio", "mes", "desde", "hasta", "generado_en", "entidades"}
    assert (datos["anio"], datos["mes"]) == (2026, 9)
    assert (datos["desde"], datos["hasta"]) == ("2026-09-01", "2026-09-30")
    (maria,) = datos["entidades"]
    assert set(maria) == {"entidad", "medicamentos"}
    assert maria["entidad"] == {
        "id": 101,
        "tipo": "RESIDENTE",
        "nombre": "María Guadalupe Hernández López",
        "activa": True,
    }
    assert maria["medicamentos"][1] == {
        "medicamento": {
            "id": 1,
            "nombre_comercial": "Metformina",
            "presentacion": "tableta",
            "concentracion": "850 mg",
        },
        "saldo_inicial": 0,
        "entradas": 60,
        "transferencias_recibidas": 0,
        "transferencias_enviadas": 0,
        "bajas": 58,
        "bajas_por_motivo": {"CONSUMO": 58},
        "saldo_final": 2,
        "incluye_correcciones": False,
        "correcciones_posteriores": False,
    }


def test_sin_entidad_incluye_todas_en_su_orden(cliente, como_app_user):
    # HU-04: el Hogar primero y después María, José Luis y Carmen
    _, datos = consultar(cliente, **SEPTIEMBRE)
    ids = [e["entidad"]["id"] for e in datos["entidades"]]
    assert ids == [como_app_user.hogar.pk, 101, 102, 103]
    assert datos["entidades"][0]["entidad"]["nombre"] == settings.HOGAR_NOMBRE
    hogar = de_la_entidad(datos, como_app_user.hogar.pk)
    assert cifras(hogar["Paracetamol"]) == (0, 100, 0, 20, 0, 80)
    assert cifras(de_la_entidad(datos, 103)["Paracetamol"]) == (0, 0, 20, 0, 6, 14)


def test_es_el_mismo_resultado_del_selector(cliente):
    # Punto de integración 13: la pantalla (TK-09) usará este mismo selector
    _, datos = consultar(cliente, anio=2026, mes=10)
    reporte = selectors.reporte_mensual(anio=2026, mes=10)
    en_api = [
        (e["entidad"]["id"], r["medicamento"]["id"], *cifras(r))
        for e in datos["entidades"]
        for r in e["medicamentos"]
    ]
    assert en_api == [
        (
            e.entidad.pk,
            r.medicamento.pk,
            r.saldo_inicial,
            r.entradas,
            r.transferencias_recibidas,
            r.transferencias_enviadas,
            r.bajas,
            r.saldo_final,
        )
        for e in reporte.entidades
        for r in e.medicamentos
    ]
    assert len(en_api) == 12  # control


def test_el_mes_en_curso_es_el_real(cliente):
    # HU-04: "en los tests de vista, el mes en curso es el real"; su saldo final es la Existencia
    hoy = timezone.localdate()
    _, datos = consultar(cliente, anio=hoy.year, mes=hoy.month)
    en_api = {
        (e["entidad"]["id"], r["medicamento"]["id"]): Decimal(str(r["saldo_final"]))
        for e in datos["entidades"]
        for r in e["medicamentos"]
    }
    con_saldo = Existencia.objects.filter(saldo__gt=0)
    assert en_api == {(x.entidad_id, x.medicamento_id): x.saldo for x in con_saldo}
    assert len(en_api) == 12  # control


def test_un_residente_egresado(cliente):
    # HU-04: su estado va junto al nombre (activa)
    ejecutar_sql(
        "UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' "
        "WHERE entidad_id = 102",
        rol="app_owner",
    )
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=102)
    assert datos["entidades"][0]["entidad"]["activa"] is False
    assert list(de_la_entidad(datos, 102)) == ["Cozaar", "Donepezilo"]


@pytest.mark.parametrize("entidad_id", [None, 101], ids=["todas", "una"])
def test_un_mes_sin_nada_da_una_lista_vacia(cliente, entidad_id):
    parametros = {"entidad_id": entidad_id} if entidad_id else {}
    respuesta, datos = consultar(cliente, anio=2026, mes=8, **parametros)
    assert (respuesta.status_code, datos["entidades"]) == (200, [])


# ---------- Formato ----------


def test_las_fechas(cliente):
    # El validador no comprueba format: las fechas, sin hora; generado_en, en la hora del hogar
    antes = timezone.now().replace(microsecond=0)
    _, datos = consultar(cliente, **SEPTIEMBRE)
    generado_en = datetime.fromisoformat(datos["generado_en"])
    assert generado_en.utcoffset() == timedelta(hours=-6)
    assert antes <= generado_en <= timezone.now()


def test_las_cantidades_son_numeros(cliente, como_app_user):
    # Un número JSON, no "0.50" (COERCE_DECIMAL_TO_STRING), también dentro de bajas_por_motivo
    demo = como_app_user
    baja = services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="0.5",
        motivo=demo.motivo["ROTURA"],
    )
    respuesta, _ = consultar(cliente, **mes_de(baja), entidad_id=103)
    assert b'"bajas":0.5' in respuesta.content
    assert b'"bajas_por_motivo":{"ROTURA":0.5}' in respuesta.content


def test_una_suma_mayor_que_el_maximo_de_una_cantidad(cliente, como_app_user):
    # Cada Movimiento admite 99999999.99, pero la suma del mes puede pasar de ahí: el contrato no le
    # pone máximo, y DRF daría un 500 si la redondeara a 10 dígitos
    demo = como_app_user
    for _ in range(2):
        entrada = services.registrar_entrada(
            usuario=demo.operador,
            destino=demo.carmen,
            medicamento=demo.med["Omeprazol"],
            cantidad="99999999.99",
            origen_entrada="FAMILIAR",
            entregado_por="Rosa Torres",
        )
        ultima = services.corregir(usuario=demo.operador, movimiento=entrada)
    respuesta, datos = consultar(cliente, **mes_de(ultima), entidad_id=103)
    assert respuesta.status_code == 200, respuesta.content.decode()
    omeprazol = de_la_entidad(datos, 103)["Omeprazol"]
    assert cifras(omeprazol) == (
        0,
        Decimal("199999999.98"),
        0,
        0,
        Decimal("199999999.98"),
        0,
    )
    por_motivo = {m: Decimal(str(v)) for m, v in omeprazol["bajas_por_motivo"].items()}
    assert por_motivo == {"CORRECCION": Decimal("199999999.98")}
    # El saldo sí conserva su máximo en el contrato: es el de una Existencia
    con_saldo_enorme = copy.deepcopy(datos)
    de_la_entidad(con_saldo_enorme, 103)["Omeprazol"]["saldo_final"] = 199999999.98
    with pytest.raises(jsonschema.ValidationError) as error:
        validar_esquema(con_saldo_enorme, "/components/schemas/ReporteMensual")
    assert (error.value.absolute_path[-1], error.value.validator) == ("saldo_final", "maximum")


@pytest.mark.parametrize("accept", ["text/html", "application/problem+json"])
def test_siempre_responde_json(cliente, accept):
    respuesta = cliente.get(URL, {**SEPTIEMBRE, "format": "api"}, headers={"Accept": accept})
    assert (respuesta.status_code, respuesta["Content-Type"]) == (200, "application/json")


def test_no_pagina(cliente):
    # El reporte es completo: pagina y por_pagina son parámetros desconocidos y se ignoran
    _, completo = consultar(cliente, **SEPTIEMBRE)
    _, datos = consultar(cliente, **SEPTIEMBRE, pagina=2, por_pagina=1)
    assert datos["entidades"] == completo["entidades"]


# ---------- Validación (casos 14, 15 y 17) ----------


def test_una_entidad_que_no_existe_responde_404(cliente):
    # Caso 15. En /existencias da una lista vacía; el contrato de este recurso declara el 404
    respuesta, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=999)
    assert respuesta.status_code == 404
    assert (datos["code"], datos["detail"]) == ("NO_ENCONTRADO", "No existe la entidad 999.")


@pytest.mark.parametrize(
    "parametros",
    [{"anio": 2100, "mes": 1}, {"anio": 2100, "mes": 1, "entidad_id": 999}],
    ids=["caso-17", "gana-al-404"],
)
def test_un_mes_que_aun_no_comienza(cliente, parametros):
    # Caso 17; HU-04: el mensaje, y no se calcula el reporte
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **parametros)
    assert respuesta.status_code == 400
    assert (datos["code"], datos["detail"]) == (
        "VALIDACION",
        "La petición tiene 1 error de validación.",
    )
    assert datos["errores"] == [
        {
            "campo": "mes",
            "codigo": "VALOR_FUERA_DE_RANGO",
            "mensaje": "El mes aún no comienza.",
        }
    ]
    assert not calcula_el_reporte(consultas)
    # Control: un mes que ya comenzó sí lo calcula
    with CaptureQueriesContext(connection) as valida:
        consultar(cliente, **SEPTIEMBRE)
    assert calcula_el_reporte(valida)


def test_el_mes_que_aun_no_comienza_se_avisa_al_final(cliente):
    # El mes depende de la fecha de hoy y lo decide el selector: no va con los demás errores
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, anio=2100, mes=1, entidad_id="abc")
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert datos["errores"] == [
        {
            "campo": "entidad_id",
            "codigo": "TIPO_INVALIDO",
            "mensaje": MENSAJE_ID,
        }
    ]
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17


@pytest.mark.parametrize(
    ("parametros", "esperado"),
    [
        ({"anio": 2026, "mes": 13}, {("mes", "VALOR_FUERA_DE_RANGO", MENSAJE_MES)}),  # caso 14
        ({"anio": 2026, "mes": 0}, {("mes", "VALOR_FUERA_DE_RANGO", MENSAJE_MES)}),
        ({"anio": 2026, "mes": "nueve"}, {("mes", "TIPO_INVALIDO", MENSAJE_MES)}),
        ({"anio": 2026, "mes": "9.5"}, {("mes", "TIPO_INVALIDO", MENSAJE_MES)}),
        ({"anio": 2026}, {("mes", "CAMPO_REQUERIDO", "El mes es obligatorio.")}),
        ({"anio": 2026, "mes": ""}, {("mes", "CAMPO_REQUERIDO", "El mes es obligatorio.")}),
        ({"mes": 9}, {("anio", "CAMPO_REQUERIDO", "El año es obligatorio.")}),
        ({"anio": 2019, "mes": 9}, {("anio", "VALOR_FUERA_DE_RANGO", MENSAJE_ANIO)}),
        ({"anio": 2101, "mes": 9}, {("anio", "VALOR_FUERA_DE_RANGO", MENSAJE_ANIO)}),
        ({"anio": "9" * 1001, "mes": 9}, {("anio", "TIPO_INVALIDO", MENSAJE_ANIO)}),
        (
            {},
            {
                ("anio", "CAMPO_REQUERIDO", "El año es obligatorio."),
                ("mes", "CAMPO_REQUERIDO", "El mes es obligatorio."),
            },
        ),
    ],
    ids=[
        "mes-13",
        "mes-0",
        "mes-texto",
        "mes-decimal",
        "sin-mes",
        "mes-vacio",
        "sin-anio",
        "anio-2019",
        "anio-2101",
        "anio-muy-largo",
        "sin-nada",
    ],
)
def test_anio_y_mes_invalidos(cliente, parametros, esperado):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **parametros)
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert {(e["campo"], e["codigo"], e["mensaje"]) for e in datos["errores"]} == esperado
    assert len(datos["errores"]) == len(esperado)
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17


@pytest.mark.parametrize(
    ("entidad_id", "codigo"),
    [
        ("abc", "TIPO_INVALIDO"),
        ("0", "VALOR_FUERA_DE_RANGO"),
        (str(2**63), "VALOR_FUERA_DE_RANGO"),  # no cabe en bigint: daría un 500
    ],
)
def test_entidad_invalida(cliente, entidad_id, codigo):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, **SEPTIEMBRE, entidad_id=entidad_id)
    assert (respuesta.status_code, datos["code"]) == (400, "VALIDACION")
    assert [(e["campo"], e["codigo"], e["mensaje"]) for e in datos["errores"]] == [
        ("entidad_id", codigo, MENSAJE_ID)
    ]
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17


def test_todos_los_errores_en_una_respuesta(cliente):
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, anio="abc", mes=13, entidad_id=0)
    assert not calcula_el_reporte(consultas)  # el control está en el caso 17
    assert respuesta.status_code == 400
    assert datos["detail"] == "La petición tiene 3 errores de validación."
    # El orden de errores[] no es parte del contrato (TK-10)
    assert sorted((e["campo"], e["codigo"]) for e in datos["errores"]) == [
        ("anio", "TIPO_INVALIDO"),
        ("entidad_id", "VALOR_FUERA_DE_RANGO"),
        ("mes", "VALOR_FUERA_DE_RANGO"),
    ]


def test_entidad_vacia_o_un_parametro_desconocido_se_ignoran(cliente):
    _, todas = consultar(cliente, **SEPTIEMBRE)
    _, datos = consultar(cliente, **SEPTIEMBRE, entidad_id="", hoy="2026-10-19")
    assert datos["entidades"] == todas["entidades"]
    assert len(datos["entidades"]) == 4  # control


def test_hoy_no_se_puede_pedir_por_la_api(cliente):
    # hoy es un argumento para los tests del selector, no un parámetro del contrato
    respuesta, _ = consultar(cliente, anio=2100, mes=1, hoy="2100-02-01")
    assert respuesta.status_code == 400


# ---------- Solo lectura y errores inesperados ----------


@pytest.mark.parametrize(
    "metodo", ["POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "PROPFIND"]
)
def test_cualquier_metodo_distinto_de_get_responde_405(metodo, como_app_user):
    antes = Movimiento.objects.count()
    for usuario in (None, como_app_user.operador):
        navegador = Client(enforce_csrf_checks=True)
        if usuario:
            navegador.force_login(usuario)
        respuesta = navegador.generic(metodo, URL, "{}", content_type="application/json")
        validar_problema(respuesta, status=405, code="METODO_NO_PERMITIDO")
        assert respuesta["Allow"] == "GET, HEAD"
    assert Movimiento.objects.count() == antes


def test_ninguna_respuesta_se_guarda_en_el_navegador(cliente):
    casos = [
        (cliente.get(URL, SEPTIEMBRE), 200),
        (cliente.head(URL, SEPTIEMBRE), 200),
        (cliente.get(URL), 400),
        (Client().get(URL), 401),
        (cliente.get(URL, {**SEPTIEMBRE, "entidad_id": 999}), 404),
        (Client().post(URL), 405),
    ]
    for respuesta, status in casos:
        assert respuesta.status_code == status
        assert "no-store" in respuesta["Cache-Control"]


def test_sin_n_mas_1(cliente):
    def contar(renglones, **parametros):
        with CaptureQueriesContext(connection) as consultas:
            respuesta = cliente.get(URL, {**SEPTIEMBRE, **parametros})
        assert sum(len(e["medicamentos"]) for e in respuesta.json()["entidades"]) == renglones
        return len(consultas)

    contar(12)  # una previa, para que ninguna caché de la primera cuente en una sola
    # Con una Entidad hay 1 consulta más: si existe
    assert contar(2, entidad_id=101) == contar(12) + 1


def test_un_error_inesperado_responde_500_sin_detalles(cliente, monkeypatch, caplog):
    def fallar(**argumentos):
        raise RuntimeError("detalle interno: Carmen Torres Vega")

    monkeypatch.setattr(selectors, "reporte_mensual", fallar)
    with caplog.at_level(logging.ERROR, logger="apps.api"):
        respuesta = cliente.get(URL, SEPTIEMBRE)
    datos = validar_problema(respuesta, status=500, code="ERROR_INTERNO")
    assert "Carmen" not in respuesta.content.decode()
    assert "no-store" in respuesta["Cache-Control"]
    referencia = re.search(r"Referencia ([0-9a-f]{6})\.", datos["detail"]).group(1)
    (registro,) = [x for x in caplog.records if x.getMessage() == "error_interno_api"]
    assert registro.referencia == referencia
```

### 3.3 `apps/inventario/tests/test_integracion.py` (escenario 12)

1. La primera línea del *docstring* pasa a `Integración de TK-01 a TK-08 y TK-10.`
2. Al final del *docstring*, antes de las comillas que lo cierran:

```text
TK-08, escenario 12 (test_el_reporte_coincide_con_las_existencias): después de una entrada, una
baja y una transferencia corregida con los servicios de TK-02, GET /api/v1/reportes/mensual del
mes real termina en las mismas Existencias que dan la pantalla (TK-03) y GET /api/v1/existencias
(TK-05), y v_conciliacion_existencia queda vacía. Las rutas de la API se resuelven dentro del
test. Rojo esperado: NoReverseMatch ('reporte-mensual' is not a valid view function or pattern
name) solo en ese test; los escenarios anteriores siguen en verde.
```

3. El import `from django.utils import timezone`, si falta.
4. Al final del archivo:

```python
# ---------------------------------------------------------------------------------------------
# Integración de TK-08: services.py (TK-02) → base (TK-01) → reporte mensual (TK-08), API de
# Existencias (TK-05) y pantalla (TK-03) → v_conciliacion_existencia (readme, sección 6, prueba de
# integración, escenario 12).
# ---------------------------------------------------------------------------------------------


def test_el_reporte_coincide_con_las_existencias(cliente, demo):
    # HU-04: el saldo final del mes en curso es la Existencia de HU-02
    api, reporte = reverse("api:existencias"), reverse("api:reporte-mensual")
    eutirox, omeprazol = demo.med["Eutirox"], demo.med["Omeprazol"]
    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=eutirox,
        cantidad=Decimal("30"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    services.dar_de_baja(
        usuario=demo.operador,
        origen=demo.carmen,
        medicamento=eutirox,
        cantidad=Decimal("1.5"),
        motivo=demo.motivo["ROTURA"],
    )
    transferencia = services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=omeprazol,
        cantidad=Decimal("9"),
    )
    correccion = services.corregir(usuario=demo.operador, movimiento=transferencia)

    dia = timezone.localdate(correccion.fecha_hora, timezone.get_default_timezone())
    respuesta = cliente.get(reporte, {"anio": dia.year, "mes": dia.month})
    assert respuesta.status_code == 200
    finales = [
        (e["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo_final"])))
        for e in respuesta.json()["entidades"]
        for r in e["medicamentos"]
    ]
    # La transferencia corregida deja a Carmen en 0 Omeprazol: el reporte lo muestra, porque tuvo
    # Movimientos en el mes; Existencias, no
    assert (demo.carmen.pk, "Omeprazol", Decimal("0")) in finales
    assert (demo.carmen.pk, "Eutirox", Decimal("61.5")) in finales
    con_saldo = [renglon for renglon in finales if renglon[2] > 0]
    en_api = [
        (r["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo"])))
        for r in cliente.get(api).json()["resultados"]
    ]
    assert con_saldo == en_api == pantalla(cliente)  # también en el mismo orden
    assert len(con_saldo) == 12  # control
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)
```

### 3.4 `apps/catalogo/tests/test_selectors.py` (2 líneas)

`test_una_sola_busqueda_por_texto` (TK-10) vigila que nadie más busque por texto. También cuenta cualquier archivo con SQL directo. El reporte usa SQL directo, aunque no busca texto, así que entra en la lista:

```python
    # reportes/selectors.py suma el mes con SQL directo (TK-08); no busca texto
    assert con_busqueda == {"catalogo/selectors.py", "panel.py", "reportes/selectors.py"}
    # Cuenta llamadas, y la única es el execute de su SQL directo: así una copia de la búsqueda con
    # el ORM no pasa inadvertida. No ve un LIKE escrito dentro del texto del SQL
    assert contar_comparaciones_de_texto(codigo["reportes/selectors.py"]) == 1
```

### 3.5 Comprobado rompiendo el código a propósito

En la copia se hicieron 50 cambios malos, uno a la vez. **Los tests detectaron 48.** Los otros 2 no son errores: los resultados siguen bien. Al principio escaparon también 2 errores reales (filas 1 y 2); por eso se agregó `test_la_frontera_del_mes_tambien_en_lo_que_llega`.

| Cambio malo | ¿Lo detectan? |
|---|---|
| 1. Contar en el mes lo que llega a las 00:00 del día 1 siguiente | Sí, 2 tests |
| 2. No contar lo que llega a las 00:00 del día 1 del mes | Sí, 2 tests |
| Lo mismo con lo que sale (2 cambios) | Sí, 2 y 3 tests |
| Cortar el mes en UTC, o un día antes (3 cambios) | Sí, 12 o 13 tests |
| Cifras: saldo de hoy en lugar del inicial o el final, sumas sin filtrar el mes, transferencias al revés o sin signo (7 cambios) | Sí, de 6 a 22 tests |
| Mostrar renglones de más o de menos (4 cambios) | Sí, de 9 a 33 tests |
| Correcciones: fuera del mes, siempre falsas, cruzadas, desde otra fecha o también en el mes en curso (8 cambios) | Sí, de 1 a 10 tests |
| No validar el mes o la Entidad, o equivocarse por un día (5 cambios) | Sí, de 2 a 28 tests |
| `hoy` en UTC, o `generado_en` fijo | Sí, 1 y 3 tests |
| Ordenar con acentos (2 cambios) o consultar una vez por renglón (2 cambios) | Sí, de 1 a 3 tests |
| No filtrar la Entidad en las Existencias | Sí, 14 tests |
| La API: códigos, mensajes, 10 dígitos, vacío, año mínimo, motivos como texto o sin la base común (8 cambios) | Sí, de 1 a 46 tests |
| La fecha convertida en el SQL: el índice ya no sirve (2 cambios) | Sí, los `lento`: 1 y 3 tests |
| Quitar el filtro de la Entidad en `lado` | **No:** el resultado es el mismo, porque el `SELECT` final también filtra. Solo lee datos de más |
| Quitarle el índice `uq_movimiento_corrige` a la búsqueda de correcciones | **No:** la encuentra por el índice de la fecha, y sigue sin recorrer la tabla |

**Después de la revisión adversarial** se hicieron otros 17 cambios malos para los tests nuevos o corregidos. Los detectaron todos: copiar la búsqueda por texto (1 test), los saldos (16 y 19), el estado del Residente con otra consulta (4), calcular antes de validar (17), otro mensaje del id (3), aceptar `TRACE` o `PROPFIND` (1 y 1), 10 dígitos (1), el máximo del contrato al revés (1 y 1), ocultar lo que quedó en 0 (1), no marcar las correcciones (9), las cantidades como texto (17), avisar del mes futuro junto con los demás errores (1), ocultar a los Residentes fallecidos (1) y tomar la hora después de calcular (1). Cada número es cuántos tests fallan.

---

## 4. Criterios de calidad

| Criterio | Cómo se comprueba |
|---|---|
| Las cifras son las de HU-04 | Los tests de la sección 3, con el mock |
| El saldo cuadra en cada renglón | `cuadra()`, y `test_los_saldos_son_la_suma_de_los_movimientos`, que suma los Movimientos por su cuenta |
| Menos de 1 segundo con un año de datos | `test_responde_en_menos_de_1_segundo` (6 casos) |
| Sin recorrer `movimiento` completo | `test_el_mes_anterior_usa_brin_movimiento_fecha` y `test_las_correcciones_posteriores_se_buscan_por_indice` |
| Solo lee; ningún `float` | Comando 4 de la sección 5; `test_las_cifras_son_decimal_con_centesimas` |
| La vista no decide reglas | Solo valida, llama al selector y traduce 2 excepciones |
| Cada código HTTP, contra `openapi.yaml` | `validar_contrato` o `validar_problema` en cada test de vista |
| Sin N+1 | `test_numero_fijo_de_consultas` y `test_sin_n_mas_1` |
| Cobertura ≥ 95 % de `apps/api` y 100 % de `apps/reportes`, con ramas | Comando 3 de la sección 5 |
| El contrato solo suma `TotalDelMes` | `git diff HEAD -- docs/api`: ese esquema y sus 5 usos |

**Criterios de revisión de código** (además de los de la sección 6 del readme):
- ¿Los límites del mes salen de `inicio_del_dia()`, sin `::date` ni `AT TIME ZONE` en el SQL?
- ¿Las cifras salen de una sola consulta y los valores van como parámetros?
- ¿Cada fila nueva de `lado` suma en su Entidad y resta en la otra?
- ¿Ningún test usa la fecha real, salvo los que dicen por qué?
- ¿`git diff` no toca tests que ya existían, salvo el escenario 12 y la lista de `test_una_sola_busqueda_por_texto`?

---

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad del código (lo mismo que el job lint del CI)
python scripts/verificar.py

# 2. Todos los tests sin los e2e, con los lentos: el CI del PR no los corre
dtest -q -m "not e2e"                        # todo en verde
dtest apps/reportes -q -m lento              # 9 en verde

# 3. Cobertura del ticket y la del CI
dtest apps/reportes -m "not lento" --cov=apps.reportes --cov-branch --cov-report=term-missing --cov-fail-under=100
dtest apps/api --cov=apps.api --cov-branch --cov-report=term-missing --cov-fail-under=95
dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80

# 4. Solo lee (ADR-0011). --untracked: los archivos nuevos aún no están en el índice
git grep --untracked -nE "services|\.(create|update|delete|bulk_create|save)\(|select_for_update|float\(" \
    -- app/apps/reportes app/apps/api ':!*/tests/*'
# (sin resultados)
git grep --untracked -n "_inicio_del_dia" -- app
# (sin resultados)

# 5. Los tests que no debían cambiar
git diff --stat HEAD -- app/apps/conteos app/apps/api/errores.py app/apps/api/tests/test_views_existencias.py \
    app/conftest.py app/pruebas.py
# (vacío)
git diff HEAD -- docs/api                     # solo TotalDelMes y sus 5 usos en LineaReporte

# 6. Django, migraciones, contrato y specs
dj check                                     # sin errores
dj makemigrations --check --dry-run          # No changes detected
make openapi                                 # 0 errores y 2 advertencias (las de siempre)
openspec validate --specs --strict           # sin errores nuevos

# 7. Los e2e: no cambian, pero el paso 1 toca un selector de las pantallas
make e2e
```

**Los planes, con `EXPLAIN (ANALYZE, BUFFERS)`** (ADR-0018). Es un test temporal: imprime los 3 planes y se borra. Su salida va en el PR.

```bash
cat > app/apps/reportes/tests/test_planes_tmp.py <<'EOF'
import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.reportes.selectors import reporte_mensual
from apps.reportes.tests.test_selectors import FIN_DEL_ANIO, anio_de_datos  # noqa: F401
from pruebas import ejecutar_sql


@pytest.mark.lento
@pytest.mark.django_db
def test_planes(anio_de_datos):  # noqa: F811
    for anio, mes in ((2027, 8), (2027, 7), (2026, 9)):
        with CaptureQueriesContext(connection) as capturadas:
            reporte_mensual(anio=anio, mes=mes, hoy=FIN_DEL_ANIO)
        sql = next(c["sql"] for c in capturadas.captured_queries if "WITH lado" in c["sql"])
        print(f"\n=== {anio}-{mes:02d}")
        for (linea,) in ejecutar_sql("EXPLAIN (ANALYZE, BUFFERS) " + sql):
            print(linea)
EOF
dtest apps/reportes/tests/test_planes_tmp.py -q -s -m lento
rm app/apps/reportes/tests/test_planes_tmp.py
```

Resultado del 2 de diciembre de 2026, con 175,200 Movimientos:

| Mes | Cómo lee `movimiento` | Cómo busca las correcciones | Tiempo |
|---|---|---|---|
| En curso (2027-08) | `brin_movimiento_fecha` | No las busca | 19 ms |
| Anterior (2027-07) | `brin_movimiento_fecha` | `uq_movimiento_corrige` | 36 ms |
| Hace un año (2026-09) | Casi toda: `ix_movimiento_dest_med_fecha` y `Seq Scan` (decisión 1) | `uq_movimiento_corrige` | 204 ms |

**Prueba de humo con curl**, con el mock recién cargado y las funciones `BASE`, `JAR`, `CURL` y `login()` de la guía de TK-05, sección 5:

```bash
R="$BASE/api/v1/reportes/mensual"
login consulta.demo 'DemoLectura2026!'                                    # login: 302
$CURL -b "$JAR" "$R?anio=2026&mes=9&entidad_id=101" | python -m json.tool --no-ensure-ascii | grep -E "nombre_comercial|saldo_final"
# Atorvastatina 1.0 y Metformina 2.0
$CURL -b "$JAR" "$R?anio=2026&mes=10&entidad_id=101" | python -m json.tool --no-ensure-ascii | grep -E "CORRECCION|incluye_correcciones"
# false (Atorvastatina), "CORRECCION": 600.0 y true (Metformina)
$CURL -b "$JAR" "$R?anio=2026&mes=13"                | python -m json.tool --no-ensure-ascii | grep codigo     # VALOR_FUERA_DE_RANGO
$CURL -b "$JAR" "$R?anio=2100&mes=1"                 | python -m json.tool --no-ensure-ascii | grep mensaje    # El mes aún no comienza.
$CURL -b "$JAR" "$R?anio=2026&mes=9&entidad_id=999"  | python -m json.tool --no-ensure-ascii | grep detail     # No existe la entidad 999.
$CURL "$R?anio=2026&mes=9"                           | python -m json.tool --no-ensure-ascii | grep code       # NO_AUTENTICADO
$CURL -b "$JAR" -o /dev/null -D - "$R?anio=2026&mes=9" | grep -i cache-control    # con no-store
```

> En una base que ya se usó, las cifras pueden ser otras.

---

## 6. Lista para el *pull request*

- [x] Todos los comandos de la sección 5 dan el resultado esperado.
- [x] Los tests `lento` pasan, con su salida y la de los planes en el PR.
- [x] 3 roturas de la sección 3.5 se repitieron, y los tests fallaron como dice la tabla.
- [x] Ningún test que ya existía se editó, salvo el escenario 12 en `test_integracion.py` y `test_una_sola_busqueda_por_texto`.
- [x] Todos los criterios de aceptación del ticket están marcados.
- [x] Los pendientes de la sección 0.3, atendidos o movidos.
- [x] El PR avisa del punto 13 a TK-09: `reporte_mensual`, sus objetos, `en_curso`, las 2 leyendas del encabezado y las 2 excepciones con `code`, `campo` y `mensaje`.

## 7. Si te bloqueas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `NoReverseMatch: 'reporte-mensual'` | Falta la ruta | Paso 4 |
| `ImportError: cannot import name 'inicio_del_dia'` | Falta el cambio de nombre | Paso 1 |
| `could not determine data type of parameter` | Falta `::bigint` junto a `%(entidad)s` | Compara con el paso 3 |
| `TypeError: not all arguments converted` o `unsupported format character` | Un `%` suelto en el SQL | Escríbelo `%%` |
| El reporte no cuadra en un test | El test insertó un Movimiento sin mover la Existencia | Usa `registrar()` |
| Falla `todo_cuadra_al_terminar` | Lo mismo: `v_conciliacion_existencia` tiene filas | Usa `registrar()` |
| Un test de frontera falla por 6 horas | Se comparó en UTC | `inicio_del_dia()` |
| El test del plan muestra `Seq Scan on movimiento` | El BRIN no está resumido o faltan estadísticas | Los índices se crean **después** de cargar, y luego `ANALYZE` (`anio_de_datos`) |
| El test de 1 segundo falla solo a veces | El equipo está ocupado | Corre `dtest apps/reportes -m lento` sin nada más. Toma el menor de 3 tiempos y lo normal son 0.2 s: si falla siempre, hay un problema real |
| `relation "anio.movimiento" already exists` | Otro test dejó el esquema | El *fixture* necesita la transacción del test: no uses `transaction=True` |
| Los `id` de los Movimientos del mock no coinciden | Otro test movió la secuencia | Búscalos por Entidad, Medicamento y fecha, como los tests |
