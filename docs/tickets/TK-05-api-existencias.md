# TK-05 · Guía paso a paso: API de existencias (`GET /api/v1/existencias`)

> **Ticket:** [readme, sección 6, TK-05](../../readme.md#6-tickets-de-trabajo) · **Tipo:** backend (API REST de solo lectura con Django REST Framework; sin modelos ni migraciones) · **Estimación:** 2 puntos · **Rama:** la de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-05-api-existencias` solo si se empieza desde `main` (`CLAUDE.md`, Git)
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en el ticket, en HU-02 (sección 5), en la sección 4 (la API) y en ADR-0019. El contrato es `docs/api/openapi.yaml`: si el código y el contrato no coinciden, manda el contrato. Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **provee** el punto 20 (la base común de la API y el *helper* de los tests de contrato, que reutilizan TK-10 y TK-08) y **consume** los puntos 4, 7, 8, 9 y 11. No cambies un punto que provees sin avisar en el PR. Amplía la prueba de integración de [`integracion.md`](integracion.md) con el escenario 10: la API y la pantalla dicen lo mismo después de una entrada.

> ✅ **Ticket cerrado el 2 de diciembre de 2026** (`f734e86`, `b05a593` y `ead6d97`), con el CI de `ead6d97` en verde.

> ✅ **Reconciliada con el cierre de HB-10, parte A** (archivada en `86174c3`), y con los 2 cambios que siguieron: `hb-10-registro-y-estaticos` (`9dbf793`, `0cb1f5f`) y `hb-10-registro-db-y-errores` (`c7c39cb`, `eb44355`). La guía se escribió el 30 de noviembre de 2026, mientras otra sesión implementaba esa parte, y se revisó contra su cierre con la lista de la **sección 0.5**. El resultado: el diseño no cambia. Ajusté el registro del `500`, que ahora se escribe sin el mensaje de la excepción y se comprueba con un test; la prueba de humo, por el candado del `Makefile`; y el aviso sobre exportar `.env`.

**Resultado al terminar:**
- **La consulta de Existencias, por API.** `GET /api/v1/existencias` devuelve lo mismo que la pantalla de TK-03, con los mismos filtros (Residente u Hogar, Medicamento, principio activo, texto libre e "incluir sin saldo"), paginado y en JSON, para cualquier usuario con sesión.
- **Errores con contrato.** Cada error sale en Problem Details (RFC 9457) con un `code` estable: `400 VALIDACION` con el detalle por campo, `401 NO_AUTENTICADO`, `405 METODO_NO_PERMITIDO` y `500 ERROR_INTERNO`, sin detalles internos.
- **La base de la API.** La configuración de DRF, el manejador de errores, la paginación y la vista base de las consultas quedan listos para `GET /medicamentos` (TK-10) y `GET /reportes/mensual` (TK-08).
- **Tests de contrato.** Cada respuesta de los tests se valida contra `openapi.yaml` con `jsonschema`, a través de un *helper* compartido en `pruebas.py`.

---

## 0. Antes de empezar

### 0.1 Lee primero (40 min)

| Qué | Dónde |
|---|---|
| HU-02: reglas y criterios de aceptación, incluido "La API devuelve lo mismo que la pantalla" | readme, sección 5 |
| TK-05 y los puntos de integración 9, 11 y 20 | readme, sección 6 (Ticket 5) |
| La API: convenciones, autenticación, errores, `GET /existencias`, casos de prueba e implementación | readme, secciones 4.1 a 4.7 |
| La operación `listarExistencias` y los esquemas `PaginaExistencias`, `Existencia`, `EntidadResumen`, `MedicamentoResumen`, `Problema` y `ErrorCampo` | `docs/api/openapi.yaml` (busca `/existencias:` y `components:`) |
| El selector que vas a llamar, con su orden y su búsqueda sin acentos | `app/apps/inventario/selectors.py` (`buscar_existencias` y `normalizar`, TK-03) |
| ADR-0019 (API de solo lectura, contrato *design-first*), ADR-0017 (búsqueda sin acentos), ADR-0010 (cantidades en dosis), ADR-0021 (autorización en el servidor) y ADR-0022 (sesión de Django) | `docs/adr/` |
| DRF: `ListAPIView`, autenticación, manejo de excepciones y negociación de contenido | <https://www.django-rest-framework.org/api-guide/generic-views/>, <https://www.django-rest-framework.org/api-guide/exceptions/> y <https://www.django-rest-framework.org/api-guide/content-negotiation/> (20 min) |
| Problem Details | <https://www.rfc-editor.org/rfc/rfc9457> (secciones 3 y 3.1, 5 min) |

### 0.2 Requisitos previos

- **HB-10, parte A, cerrada** (`86174c3`), con esta guía ya reconciliada con su cierre (sección 0.5).
- **TK-07 cerrado: todas sus partes, con sus revisiones** (la 1 y la 2, o la 2a y la 2b si la 2 se parte; guía de TK-07, sección 0.6). Un ticket se implementa solo cuando el anterior cerró sus revisiones (readme, sección 6, "Orden de ejecución", paso 5), y TK-05 va después de TK-07, **nunca en paralelo**. Comparten archivos (guía de TK-07, secciones 1.1 y 1.2): `config/urls.py`, `integracion.md`, `test_selectors.py` de `inventario` y `test_integracion.py`, donde el escenario 9 de TK-07 va antes que el 10 de esta guía. Con los 2 abiertos fallan 4 cosas:
  - **La huella de `implementar-ticket`:** el `sha256sum -c` del que congeló primero falla cuando el otro agrega su escenario a un archivo congelado. Además, el `git status` de la huella de cada uno encuentra los tests del otro fuera de su plan, también los que esta guía crea (`app/apps/api/tests/*` y `app/pruebas.py`).
  - **El rojo esperado:** el del paso 2 supone que los escenarios 1 a 9 existen y están en verde.
  - **El entorno Docker:** el paso 1 reconstruye la imagen de `web` y cambia sus montajes, y la base de pruebas es la misma para las 2 sesiones.
  - **La revisión adversarial:** su diff mezclaría los 2 tickets.

  Mientras corre una revisión de TK-07, esta guía solo se repasa; no se implementa.
- TK-03 integrado: `buscar_existencias` (punto 9) y la pantalla de Existencias, con la que se compara la API.
- TK-01: los *fixtures* `datos_demo`, `demo` y `como_app_user` (punto 7) y `v_conciliacion_existencia` (punto 8).
- El mock cargado en tu base de desarrollo (`make mock`), para la prueba de humo con curl.
- **La rama** (`CLAUDE.md`, sección Git): si ya estás en una rama de trabajo que no es `main`, sigue en ella. Solo desde `main` se crea `feature/TK-05-api-existencias`.

```bash
git branch --show-current     # si dice main: git pull y git switch -c feature/TK-05-api-existencias
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }
dpsql() { docker compose exec db psql -U app_owner -d "$POSTGRES_DB" "$@"; }

docker compose exec web python -c "import rest_framework" 2>&1 | tail -1
# ModuleNotFoundError: No module named 'rest_framework'   (lo agrega este ticket)
MSYS_NO_PATHCONV=1 docker compose exec web ls /docs/api/openapi.yaml 2>&1 | tail -1
# ls: cannot access '/docs/api/openapi.yaml': No such file or directory   (lo monta el paso 1)
dtest apps/inventario -q -m "not lento"     # todo en verde antes de empezar
```

> **`MSYS_NO_PATHCONV=1` en Git Bash.** Sin él, MSYS convierte `/docs/api/...` en `C:/Program Files/Git/docs/api/...` antes de pasarlo a `docker`, y el comando falla aunque el montaje esté bien (lo mismo pasa en las guías de HB-02 y HB-04). En Linux o macOS no hace nada. Úsalo en cada comando que pase al contenedor una ruta absoluta.

> **Cuidado con la primera línea** (skill `implementar-ticket`, desde HB-10). Exporta todo `.env`, contraseñas incluidas, y el entorno manda sobre `.env` en el `Makefile` y los scripts. Úsala solo en el comando que la necesita, y no la combines con `make -p`, `env`, `printenv`, `set`, `set -x` ni `bash -x`: imprimirían las contraseñas en el transcript, que se publica.

**Cambio de OpenSpec** (`implementar-ticket`): `tk-05-api-existencias`, con la línea `**Historia:** HU-02 · **Ticket:** TK-05 · **Épica:** EP-03`. Las *capabilities*:
- **`api` (nueva):** un requisito por cada criterio de aceptación del ticket (sección 6, Ticket 5), más el *Scenario* de HU-02 "La API devuelve lo mismo que la pantalla".
- **`infraestructura` (MODIFIED):** el requisito "Servicio web disponible", cuyo *Scenario* "Definición del servicio web" describe los montajes de `web` (`openspec/specs/infraestructura/spec.md`, línea 186) y suma `./docs/api` en `/docs/api`, de solo lectura. Un MODIFIED copia el requisito completo, con todos sus *Scenarios*. Al copiarlo, corrige el que espera `System check identified no issues (0 silenced).` (línea 172): desde HB-08, `axes.W006` está silenciado y la salida real es `(1 silenced)`.

### 0.3 Cómo funciona una petición a la API (lee esto antes de programar)

```
GET /api/v1/existencias?principio_activo_id=2&pagina=1          (cookie sessionid)
   │
   ├─ ConsultaApiMixin.perform_authentication
   │    ¿método distinto de GET o HEAD? → 405 METODO_NO_PERMITIDO  (antes de la sesión y del CSRF)
   ├─ SesionDjango + IsAuthenticated
   │    ¿sin sesión? → 401 NO_AUTENTICADO, con WWW-Authenticate
   ├─ ExistenciasApi.get_queryset
   │    ConsultaExistencias valida TODOS los parámetros → 400 VALIDACION con errores[]
   │    selectors.buscar_existencias(entidad=…, principio_activo=2, …)   (punto 9, sin cambios)
   ├─ PaginacionHogar: COUNT + la página (o nada, si la página está después de la última)
   ├─ ExistenciaSerializer: entidad, medicamento, saldo (número JSON), actualizado_en (-06:00)
   └─ finalize_response: Cache-Control no-store
200 {"total": 3, "pagina": 1, "por_pagina": 20, "resultados": [...]}
```

Cualquier excepción, en cualquier punto, pasa por `manejador_de_errores` (`EXCEPTION_HANDLER`), que la convierte en Problem Details con `application/problem+json`. La vista no decide nada: valida los parámetros y llama al selector (ADR-0011: la API del MVP no escribe).

**5 trampas de DRF que este ticket evita.** Cada una tiene su test:

1. **Sin sesión, DRF responde `403`, no `401`.** `APIView.handle_exception` cambia el 401 por 403 si la primera clase de autenticación no da la cabecera `WWW-Authenticate`, y `SessionAuthentication` no la da. Por eso existe `SesionDjango`, que sí la da. El contrato pide `401 NO_AUTENTICADO` (caso 1 de la sección 4.6).
2. **El `405` llega tarde.** DRF autentica (y `SessionAuthentication` revisa el token CSRF en un `POST` con sesión) **antes** de mirar si el método existe. Un `POST` real, sin token, recibiría `403` por el CSRF, y uno sin sesión recibiría `401`. El cliente de pruebas de Django apaga el CSRF y no lo detectaría. Por eso `ConsultaApiMixin` lanza `MethodNotAllowed` antes de autenticar, y el test usa `Client(enforce_csrf_checks=True)` (caso 16).
3. **Los `Decimal` salen como texto.** Por omisión, DRF escribe `"saldo": "20.00"`, y el contrato pide un número (`Saldo`, `type: number`). Lo arregla `COERCE_DECIMAL_TO_STRING: False`. La aplicación trabaja siempre con el `Decimal` de la base, y solo el codificador JSON de DRF lo convierte con `float()` al escribir la respuesta (`20.0`). Con `numeric(10,2)` y hasta 99999999.99 esa conversión es exacta al imprimirse, y ningún cálculo usa `float` (ADR-0010). Por lo mismo, los tests comparan el saldo como `Decimal(str(x))`, no como `float`: `Decimal("0.30") == 0.3` es `False`.
4. **`PageNumberPagination` no cumple el contrato.** Ignora un `por_pagina` de más (lo recorta, cuando el caso 11 pide `400 VALOR_FUERA_DE_RANGO`), responde 404 a una página de más y usa `page` y `results`. Por eso hay una paginación propia, con los parámetros validados junto con los filtros.
5. **La API navegable y la negociación de contenido.** Con los valores por omisión, un navegador recibiría la API navegable (HTML con su JavaScript, otra interfaz que mantener y revisar contra la CSP), `?format=api` cambiaría el formato y `Accept: application/problem+json` daría `406`. Por eso solo hay `JSONRenderer` y la negociación `SoloJson`, que siempre responde JSON.

### 0.4 Pendientes que retoma este ticket

Vienen de tickets anteriores ([`pendientes.md`](pendientes.md), sección TK-05). Cada uno entra en el plan: se atiende, o se explica por qué sigue esperando.

| Pendiente | Origen | Qué hace este ticket |
|---|---|---|
| `GET /api/v1/existencias` reutiliza `buscar_existencias`, que normaliza `q` en Python (NFKD) y no valida su largo: un `q` de 3 marcas diacríticas sueltas queda vacío y devuelve todo. El mínimo de 3 lo valida `FiltroExistenciasForm` | Cierre de TK-03; revisión de `19ac6cb`, *nit* 2 | **Se atiende.** `ConsultaExistencias.validate_q` exige al menos 3 caracteres **después de normalizar** con el mismo `normalizar` del selector, y hasta 100. Un `q` que queda vacío al normalizar responde `400 LONGITUD_INVALIDA`. Los argumentos del selector conservan sus nombres (`entidad`, `medicamento`, `principio_activo`, `q`, `incluir_sin_saldo`), y el parámetro de la API agrega `_id` (paso 5) |
| Las reglas de formato de la cantidad viven en `CantidadField` y no en `services.py`, y lo mismo pasa con la cantidad contada y el largo de la nota | Revisión de TK-02; cierres de TK-04 y TK-06 | **Sigue esperando a la V2.** El MVP no tiene operaciones de escritura por API: ninguna llama a un servicio sin formulario. Al cerrar, pasa a la sección "API V2 (sin ticket)" de `pendientes.md` |
| Los `detail` de ejemplo de `ConteoEnProceso`, `ConteoCerrado` y `CONTEO_SIN_RENGLONES` en `openapi.yaml` no coinciden con los mensajes de `apps/conteos/exceptions.py` | Guía de TK-06 | **Sigue esperando a la V2** (`/conteos` es V2). Pasa a "API V2 (sin ticket)" |
| El `detail` de las operaciones V2 lleva nombres e ids que las excepciones no traen, y las excepciones con argumentos propios no se pueden serializar con `pickle` | Revisiones de TK-02 y TK-06 | **Sigue esperando a la V2.** `manejador_de_errores` no traduce excepciones de dominio en el MVP. Pasa a "API V2 (sin ticket)" |

### 0.5 Reconciliada con el cierre de HB-10, parte A (`86174c3`) y sus 2 cambios de registro (`eb44355`)

Esta guía se escribió el 30 de noviembre de 2026, mientras otra sesión implementaba la parte A de HB-10. Después de que cerró (`2b43a6e` a `e4398d6`, archivada en `86174c3`), se hicieron 2 cambios más, ya en el PR #3: `hb-10-registro-y-estaticos` (`9dbf793` y `0cb1f5f`) y `hb-10-registro-db-y-errores` (`c7c39cb` y `eb44355`). La reconciliación se hizo después de esos commits, el 1 de diciembre de 2026, fila por fila contra los archivos:

| Qué se revisó | Qué cambió en HB-10 | Efecto en esta guía |
|---|---|---|
| `docker-compose.yml`, los `volumes` de `web` | Nada en `web`, que sigue con `./app:/app` y `static:/app/staticfiles` (con los mismos comentarios). Sí cambiaron otros 2 servicios: `nginx` publica solo en `NGINX_IP` si está definida (la demo usa `127.0.0.1`), y `db` arranca con `log_error_verbosity=terse` y `log_min_error_statement=panic`. Ningún test (`tests/test_compose.py`) fija la lista de montajes de `web`. La spec de `infraestructura` sí la describe (*Scenario* "Definición del servicio web"), y por eso TK-05 la modifica (sección 0.2) | Ninguno: el ejemplo del paso 1 coincide con el texto real. La prueba de humo usa `https://localhost`, que vale en desarrollo y en la demo |
| El `Makefile` | 22 comandos (`backup`, `restore`, `restore-ensayo` y `candado`). Ya no hace `-include .env`: lee solo `HOGAR_NOMBRE`, `DJANGO_SETTINGS_MODULE`, `RESPALDO_DESTINATARIO` y `POSTGRES_DB`. El candado niega `reset` y `mock` si hay `RESPALDO_DESTINATARIO` (en el entorno o en `.env`), si existe `/etc/cron.d/hogar`, si `.env` no se puede leer o si `HOGAR_NOMBRE` no es el de la demo (o se usa `config.settings.prod`) | `make actualizar` y `make test` no cambian. La prueba de humo (sección 5) dice cuándo se niega `make mock`. Con el `.env.example` de desarrollo, pasa |
| `LOGGING` y `config/registro.py` | `consola` (salida estándar, `FormatoConDatos`) cuelga ahora del logger `apps`. La raíz solo tiene `avisos_sin_datos` (salida de errores, `WARNING`, sin `apps` ni `django`), y `django.request` escribe sus `500` en producción con `FormatoSinDatos`. **Los 2 formateadores escriben las excepciones sin su mensaje**: el tipo, "(mensaje omitido)" y la pila de cada excepción de la cadena | El registro de `_error_interno` (paso 4) sale como `ERROR apps.api.errores error_interno_api referencia=7c1e2d` más el tipo y la pila, sin el mensaje (que puede traer el `DETAIL` de psycopg con valores de la fila). `caplog` lo sigue viendo y conserva `exc_info`. `test_un_error_inesperado_no_expone_detalles` (sección 3.3) suma una comprobación con el formateador real. Ya no hay que escribir un mensaje de registro "seguro" a mano, pero el **mensaje** sí se imprime: la API no pone en él datos de Residentes |
| Los registros de acceso | Gunicorn y nginx registran los accesos sin la *query string* ni el `Referer`, y nginx tiene `error_log ... crit` | A favor de la API: `?q=` (un nombre buscado) no queda en ningún registro. `instance` usa `request.path`, también sin la *query* (decisión 11) |
| Los estáticos | Se descartó `ManifestStaticFilesStorage` (su `collectstatic` falla por los `.map` de `vendor/`). El *storage* sigue siendo el de omisión, y nginx sirve `/static/` con `expires -1` (revalida cada archivo) | Ninguno: los estáticos de `rest_framework` (que la API no usa, porque no hay API navegable) entran al `collectstatic` sin problema |
| `requirements.txt` y `requirements-dev.txt` | Sin cambios | Ninguno: las listas del paso 1 siguen en orden |
| `.github/workflows/ci.yml` | Se sumó el *job* `respaldos`, y `herramientas` exige ShellCheck 0.11.0. El *job* `tests` no cambió | Ninguno: los tests de contrato leen `../docs/api/openapi.yaml` desde `app/` en el *checkout* |
| `.env.example` y `config/settings/prod.py` | Comentarios y las variables de los respaldos y de `NGINX_IP`, todas comentadas | Ninguno: la API no necesita variables nuevas |
| Seguridad: cabeceras, CSP y sesión (decisiones 3, 9 y 10) | Sin cambios; solo los formatos de registro | Ninguno |
| `readme.md` (sección 6), `pendientes.md`, `CLAUDE.md` y `06-tickets-trabajo.md` | `2b43a6e` llevó las ediciones de TK-05 de esos documentos junto con HB-10, y la guía quedó sin commitear (`pendientes.md`, HB-10, menor 9 de la revisión de `2b43a6e`). Los prompts de HB-10 se numeraron después del 85 de esta guía | La ficha, el punto 20, el escenario 10 y el criterio **API** siguen en pie. El commit de esta guía resuelve el menor 9, y su fila se quita de `pendientes.md`. No hubo que renumerar |

### 0.6 Decisiones de diseño

Precisan lo que el contrato deja abierto. No cambian `openapi.yaml`.

1. **Una app `api`** (`app/apps/api/`, la octava de la sección 2.2) con la base común y las vistas de las 3 consultas. La vista es una `ListAPIView` delgada: valida los parámetros con un *serializer* de consulta y llama al selector de TK-03 (punto 9), sin reglas de negocio ni SQL propio.
2. **`401` con `WWW-Authenticate`** (`SesionDjango`; trampa 1). El valor es `Session realm="api"`: la sesión de Django no tiene un esquema registrado, y RFC 9110 exige la cabecera en un 401.
3. **`405` antes de autenticar** (trampa 2): con o sin sesión, y sin pedir el token CSRF. `OPTIONS` también responde 405. `HEAD` se responde como `GET`. El cuerpo es Problem Details, validado contra `Problema`, porque `POST /existencias` no es una operación del contrato.
4. **Siempre JSON** (trampa 5): ni API navegable ni `?format=`, y ningún `406`.
5. **Paginación propia** (trampa 4): `pagina` (desde 1) y `por_pagina` (de 1 a 100, 20 por omisión) se validan junto con los filtros, en un solo `400` con todos los errores. Una página después de la última responde `200` con `resultados` vacíos y el `total`, sin consultar la página, así una `pagina` enorme no desborda el `OFFSET` de PostgreSQL.
6. **Un filtro que no existe da una lista vacía.** `entidad_id=999` responde `200` con `total: 0`. El contrato no declara `404` ni `REFERENCIA_INVALIDA` para esta operación (sección 4.4: el `404` es del reporte), y no hace falta otra consulta para comprobarlo.
7. **Un parámetro vacío equivale a omitirlo** (`?q=` o `?entidad_id=`), como en la pantalla. `q` se valida **después de normalizar** (pendiente de la sección 0.4). Los ids van de 1 a 2^63 − 1, el rango de `bigint`: un id mayor daría un `DataError`, un `500`. `int()` de Python acepta también `1_0` (10) y dígitos de otros alfabetos: el resultado es un entero válido, así que es inocuo y se acepta. Lo mismo con `+5` y `5.0` (5). De un parámetro repetido vale el último, como en las demás vistas de Django, y un id de solo espacios da `400 TIPO_INVALIDO`. Lo fija un test (revisión de `f734e86`, M6).
8. **Los parámetros desconocidos se ignoran.** El contrato solo exige rechazar los campos desconocidos en los cuerpos de la V2 (`additionalProperties: false`, sección 4.1).
9. **`saldo` es un número JSON** (trampa 3) y `actualizado_en` va en la hora del hogar (`America/Mexico_City`, `-06:00`), como el ejemplo del contrato.
10. **`no-store` en todas las respuestas de la vista**, también en los errores (el `404` de la decisión 15 no es de la vista): llevan nombres de Residentes, como las pantallas (ADR-0021, `SinCacheMixin`).
11. **Un error inesperado responde `500 ERROR_INTERNO`** sin detalles: el `detail` lleva una referencia de 6 caracteres hexadecimales, y el registro, esa misma referencia con el tipo y la pila de la excepción, sin su mensaje (`FormatoConDatos`, HB-10). Una `APIException` con un *status* que el contrato no tiene (`406` o `415`, que el MVP no produce) también responde 500, porque `CodigoError` no tiene un `code` para ella, y se registra como un error del código. Una petición que Django rechaza por mal hecha (`SuspiciousOperation` o `BadRequest`; por ejemplo, con más de 1000 parámetros) no es un error inesperado: responde `400 VALIDACION` con "La petición no es válida.", sin `errores` y sin un registro de error (revisión de `f734e86`, M1). Queda la línea del registro de accesos de `web` y de nginx, con su `400` y sin los parámetros, igual que con las pantallas (comprobado; revisión de `b05a593`, m1).
12. **El contrato dentro del contenedor.** `web` monta `./docs/api` en `/docs/api`, de solo lectura, para que `dtest` lea `openapi.yaml`. En el CI, el *checkout* completo ya lo deja en `../docs/api` desde `app/`. Es el único cambio de un ticket TK a `docker-compose.yml` después de TK-01 (readme, sección 6, "Archivos que tocan varios tickets").
13. **Swagger UI fuera de alcance.** La documentación interactiva con drf-spectacular (ADR-0019, sección 4.7) necesita servir Swagger UI desde `static/` (`drf-spectacular-sidecar`) y una vista sin JavaScript en línea, por la CSP. Con eso pasaría de 2 puntos. Pasa como pendiente a TK-10, que decide en su guía si cabe en su punto o se reestima. (Decidido el 2 de diciembre de 2026: es TK-13, fuera del MVP.)
14. **Sin comprobar `format`.** El validador no comprueba `format: date-time` ni `uri`: para eso `jsonschema` necesita dependencias extra. Un test comprueba la fecha de forma explícita (`datetime.fromisoformat` y su desfase).
15. **Una ruta desconocida bajo `/api/v1/` responde el `404` HTML de Django**, no Problem Details. Por ejemplo, `/api/v1/existencias/` con barra final, `/api/v1/medicamentos` antes de TK-10 o `/api/v1/docs/`. Es un límite aceptado: el contrato no declara esas rutas, y un comodín (`re_path(r"^api/v1/.*")` que lance `NotFound`) ocultaría el `404` de una ruta mal escrita en `urls.py` detrás de una respuesta "válida". Si un cliente de la V2 lo necesita, se agrega entonces, con su test.
16. **Un usuario sin grupo también consulta la API.** La API pide solo sesión (`IsAuthenticated`, sección 4.2 y ADR-0019), mientras que la pantalla pide `view_existencia`, que da un grupo. Un usuario con sesión y sin grupo recibe `200` en la API y `403` en la pantalla. Es el contrato, y además es raro: el alta en `/admin/` exige un grupo (HB-08; `pendientes.md`, "Al tocar el archivo", la fila del `403` sin grupo). Un test lo fija (`test_un_usuario_sin_grupo_tambien_consulta`), para que un cambio de permisos sea una decisión y no un accidente.

---

## 1. Archivos que vas a crear o modificar

```
docker-compose.yml                              # MODIFICAR: web monta ./docs/api en /docs/api (:ro)
app/requirements.txt                            # MODIFICAR: djangorestframework
app/requirements-dev.txt                        # MODIFICAR: jsonschema y PyYAML
app/config/settings/base.py                     # MODIFICAR: rest_framework, apps.api y REST_FRAMEWORK
app/config/urls.py                              # MODIFICAR: path("api/v1/", include("apps.api.urls"))
app/apps/api/
├── __init__.py                                 # NUEVO (vacío)
├── apps.py                                     # NUEVO: ApiConfig
├── drf.py                                      # NUEVO: SesionDjango (401) y SoloJson (siempre JSON)
├── errores.py                                  # NUEVO: manejador_de_errores (Problem Details)
├── paginacion.py                               # NUEVO: ConsultaPaginada y PaginacionHogar
├── serializers.py                              # NUEVO: ConsultaExistencias y ExistenciaSerializer
├── views.py                                    # NUEVO: ConsultaApiMixin y ExistenciasApi
├── urls.py                                     # NUEVO: app_name = "api"
└── tests/
    ├── __init__.py                             # NUEVO (vacío)
    ├── test_contrato.py                        # NUEVO: el helper detecta lo que no cumple
    ├── test_errores.py                         # NUEVO: el manejador, excepción por excepción
    └── test_views_existencias.py               # NUEVO: los casos 1 a 6 y 16, y los de la guía
app/pruebas.py                                  # MODIFICAR: validar_esquema, validar_contrato y validar_problema
app/apps/inventario/selectors.py                # MODIFICAR: solo el docstring de buscar_existencias
app/apps/inventario/forms.py                    # MODIFICAR: solo el docstring de FiltroExistenciasForm
app/apps/inventario/tests/test_selectors.py     # MODIFICAR: el selector acepta ids (regresión del punto 9)
app/apps/inventario/tests/test_integracion.py   # MODIFICAR: escenario 10 y el docstring
docs/tickets/integracion.md                     # MODIFICAR: "Ampliación de TK-05"
```

No hay modelos, migraciones, plantillas ni estáticos propios. No se toca `openapi.yaml`: es el contrato, y este ticket lo cumple. Tampoco cambian `conftest.py`, `inventario/views.py` ni el selector (salvo su *docstring*). Si necesitas cambiar algo de eso, es una disputa: avisa en el PR.

Al cerrar, `CLAUDE.md` se actualiza (sección 8 de la skill): su párrafo de estado y, en "Capas y nombres de los tests", `test_errores.py` y `test_contrato.py` como tests sin HTTP ni base de datos.

---

## 2. Tareas paso a paso

El orden sigue TDD (`CLAUDE.md`): primero los tests en rojo, después la implementación. Dentro de la skill `implementar-ticket` no se hace un commit por paso (ancla de `CLAUDE.md`).

### Paso 1. Dependencias y el contrato dentro del contenedor (≈ 30 min)

Es configuración, sin lógica: va antes de los tests, porque el *helper* de contrato necesita `jsonschema`, `PyYAML` y el archivo.

**Dependencias.** Fija la última versión estable de cada una (memoria del proyecto: siempre la última estable de PyPI) y comprueba que DRF declara compatibilidad con Django 5.2 (desde 3.16):

```bash
docker compose exec web pip index versions djangorestframework | head -1
docker compose exec web pip index versions jsonschema | head -1
docker compose exec web pip index versions PyYAML | head -1
```

`app/requirements.txt`, en orden alfabético (`django-*` va antes que `djangorestframework`):

```text
Django[argon2]==5.2.19
django-axes==9.1.0
django-htmx==1.29.0
djangorestframework==<la última estable>
gunicorn==27.0.1
psycopg[binary]==3.3.9
```

`app/requirements-dev.txt`:

```text
djlint==1.50.4
jsonschema==<la última estable>
playwright==1.65.2
pytest==9.2.0
pytest-cov==7.1.0
pytest-django==4.14.0
pytest-playwright==0.10.0
PyYAML==<la última estable>
ruff==0.17.5
```

> `jsonschema` instala `referencing`, que resuelve los `$ref` del contrato. `PyYAML` solo lo usan los tests: la aplicación nunca lee `openapi.yaml`.

**El montaje.** En `docker-compose.yml`, en los `volumes` de `web`:

```yaml
    volumes:
      - ./app:/app                 # el código del repositorio (makemigrations escribe aquí)
      - ./docs/api:/docs/api:ro    # el contrato OpenAPI, para los tests de contrato (TK-05)
      - static:/app/staticfiles    # collectstatic escribe; nginx (HB-04) lo lee
```

`settings.BASE_DIR` es `/app` dentro del contenedor, así que `BASE_DIR.parent / "docs/api/openapi.yaml"` es `/docs/api/openapi.yaml`. En el CI, `BASE_DIR` es `<checkout>/app` y la misma expresión llega al archivo del repositorio. En producción, el montaje es inofensivo: solo lectura y un contrato que ya es público.

```bash
make actualizar        # reconstruye la imagen con las dependencias y recrea web con el montaje
docker compose exec web python -c "import rest_framework, jsonschema, yaml; print('ok')"
# ok
MSYS_NO_PATHCONV=1 docker compose exec web head -1 /docs/api/openapi.yaml
# openapi: 3.2.0
MSYS_NO_PATHCONV=1 docker compose exec web touch /docs/api/x 2>&1 | tail -1
# touch: cannot touch '/docs/api/x': Read-only file system
```

### Paso 2. Tests en rojo (≈ 1 h 30 min)

Escribe los tests de la sección 3, con el *helper* de `pruebas.py` (sección 3.1), que es parte de los tests. Incluye el escenario 10 de `test_integracion.py` y, en el *docstring* de ese archivo, un párrafo "TK-05, escenario 10" como el de TK-06 (sección 3.5): desde aquí quedan congelados, y ningún paso posterior los toca. Crea vacíos `app/apps/api/__init__.py` y `app/apps/api/tests/__init__.py`, para que pytest recolecte la carpeta. Ejecuta cada archivo por separado (un error de recolección oculta los demás):

```bash
dtest apps/api/tests/test_views_existencias.py -q
# ERROR ... NoReverseMatch: 'api' is not a registered namespace   (al recolectar; ningún test corre)
dtest apps/api/tests/test_errores.py -q
# ERROR ... ModuleNotFoundError: No module named 'apps.api.errores'
dtest apps/api/tests/test_contrato.py -q
# Todos pasan (nacen en verde: ver la tabla de abajo)
dtest apps/inventario/tests/test_selectors.py -q -k ids
# Pasa (nace en verde: ver la tabla de abajo)
dtest apps/inventario/tests/test_integracion.py -q
# Falla solo test_la_api_y_la_pantalla_coinciden_despues_de_una_entrada (NoReverseMatch dentro
# del test); los escenarios anteriores siguen en verde
```

**Tests que nacen en verde** (decláralos en el plan de `implementar-ticket`, con su motivo):

| Test | Por qué pasa antes de implementar | Cómo se valida |
|---|---|---|
| Los de `test_contrato.py` | Prueban el *helper* de `pruebas.py`, que es código de test y se escribe en este paso. Sin ellos, un *helper* que aceptara cualquier cosa haría pasar todos los tests de contrato sin probar nada | Se validan al revés: cada test arma una respuesta que **no** cumple y exige que el *helper* la rechace |
| `test_buscar_existencias_acepta_ids` (`inventario/tests/test_selectors.py`) | El ORM ya acepta un id donde espera una instancia (`filter(entidad=103)`). Fija ese contrato del punto 9, del que ahora depende la API | Es de regresión: si alguien cambia el selector para usar `entidad.pk`, falla |

> **Ojo con el escenario de integración:** llama a `reverse("api:existencias")` **dentro** de la función de test, no arriba del archivo. Si lo llamas arriba, el `NoReverseMatch` tumba los escenarios de TK-03, TK-04, TK-06 y TK-07, que deben seguir en verde mientras dura el rojo.

Así avanza el rojo con cada paso:

| Al terminar | Comando | Resultado esperado |
|---|---|---|
| Paso 3 (app y configuración) | `dj check` y `dtest apps/api/tests/test_errores.py -q` | `System check identified no issues (1 silenced).`; los tests siguen con `ModuleNotFoundError` (falta `errores.py`) |
| Paso 4 (errores) | `dtest apps/api/tests/test_errores.py -q` | Todos pasan |
| Paso 5 (consulta y paginación) | `dtest apps/api/tests/test_views_existencias.py -q` | Sigue el `NoReverseMatch`: la URL llega en el paso 6 |
| Paso 6 (respuesta, vista y URL) | `dtest apps/api -q` | Todos pasan |
| Paso 7 (integración) | `dtest -m integracion -q` | Todos pasan |

### Paso 3. La app `api` y la configuración de DRF (≈ 20 min)

`app/apps/api/apps.py`:

```python
from django.apps import AppConfig


class ApiConfig(AppConfig):
    name = "apps.api"
    label = "api"
    verbose_name = "API de consulta"
```

`app/config/settings/base.py`, en `INSTALLED_APPS`, después de `django_htmx` y al final de las apps del proyecto:

```python
    "django_htmx",  # request.htmx y respuestas HTMX (TK-03)
    "rest_framework",  # API REST de solo lectura (TK-05, ADR-0019)
    # Apps del proyecto (readme, sección 2.3)
    ...
    "apps.conteos",
    "apps.api",
]
```

Y un bloque propio, después de `LOGOUT_REDIRECT_URL`:

```python
# API REST (readme, sección 4.7; ADR-0019; TK-05). La misma sesión que las pantallas; solo JSON;
# errores en Problem Details. Las 5 trampas que evita están en la guía de TK-05, sección 0.3.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.api.drf.SesionDjango"],  # 401, no 403
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],  # sin API navegable
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_CONTENT_NEGOTIATION_CLASS": "apps.api.drf.SoloJson",
    "EXCEPTION_HANDLER": "apps.api.errores.manejador_de_errores",
    "URL_FORMAT_OVERRIDE": None,  # ?format= no cambia nada
    "COERCE_DECIMAL_TO_STRING": False,  # las cantidades, números JSON (Saldo de openapi.yaml)
}
```

Y en la sección de idioma, después de `USE_I18N` (con `import django` arriba del archivo). **Se descubrió al implementar:** `rest_framework` trae su propio catálogo en español y, como app instalada, cambiaba 5 textos de Django en todas las pantallas. Por eso fallaban 8 tests de `inventario`:

```python
# Las traducciones de Django, por encima de las de las apps instaladas. Sin esto, rest_framework
# (TK-05) cambia 5 textos de Django en todas las pantallas: "Este campo es obligatorio." pasaría a
# "Este campo es requerido.". Los textos propios de rest_framework siguen en español.
LOCALE_PATHS = [Path(django.__file__).parent / "conf" / "locale"]
```

`app/apps/api/drf.py`:

```python
"""Ajustes de DRF al contrato de la API (readme, secciones 4.1 y 4.2; ADR-0019, ADR-0022)."""

from rest_framework.authentication import SessionAuthentication
from rest_framework.negotiation import BaseContentNegotiation


class SesionDjango(SessionAuthentication):
    """La sesión de Django de las pantallas, con 401 en lugar de 403 cuando no hay sesión.

    DRF responde 403 a una petición sin credenciales si la primera clase de autenticación no
    da la cabecera WWW-Authenticate (APIView.handle_exception). El contrato pide
    401 NO_AUTENTICADO (sección 4.2), y RFC 9110 exige WWW-Authenticate en un 401.

    Ejemplo: GET /api/v1/existencias sin la cookie sessionid -> 401, con
    WWW-Authenticate: Session realm="api".
    """

    def authenticate_header(self, request):
        return 'Session realm="api"'


class SoloJson(BaseContentNegotiation):
    """Siempre JSON, sin mirar Accept ni ?format= (sección 4.1).

    Con la negociación de DRF, Accept: application/problem+json o text/html sin */* darían
    406 Not Acceptable, que el contrato no tiene. El único renderizador es JSONRenderer y el
    único parser, JSONParser (REST_FRAMEWORK en settings); select_parser lo usará la V2, que
    lee cuerpos JSON.
    """

    def select_parser(self, request, parsers):
        return parsers[0]

    def select_renderer(self, request, renderers, format_suffix=None):
        return renderers[0], renderers[0].media_type
```

Las URL llegan en el paso 6, con la vista: un `urls.py` que apunte a una vista que todavía no existe rompe `dj check` y la recolección de todos los tests.

### Paso 4. Problem Details: `errores.py` (≈ 40 min)

```python
"""Errores de la API en Problem Details (RFC 9457; readme, sección 4.4; ADR-0019).

Cada error lleva application/problem+json, un code estable de la sección 4.4 y, en VALIDACION,
errores[] con el detalle por campo. Lo configura REST_FRAMEWORK["EXCEPTION_HANDLER"]; las
vistas solo lanzan las excepciones de DRF (punto de integración 20).
"""

import logging
import secrets

from django.core.exceptions import BadRequest, SuspiciousOperation
from django.core.exceptions import PermissionDenied as PermisoDenegadoDjango
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import set_rollback

logger = logging.getLogger(__name__)

TIPO_PROBLEMA = "application/problem+json"
BASE_TIPO = "https://hogar.example/errores/"

# status -> (code de la sección 4.4, final del type, title), como los ejemplos de openapi.yaml.
# El 405 no tiene ejemplo en el contrato: su type y su title siguen el mismo patrón.
PROBLEMAS = {
    400: ("VALIDACION", "validacion", "Datos inválidos"),
    401: ("NO_AUTENTICADO", "no-autenticado", "No autenticado"),
    403: ("SIN_PERMISO", "sin-permiso", "Sin permiso"),
    404: ("NO_ENCONTRADO", "no-encontrado", "No encontrado"),
    405: ("METODO_NO_PERMITIDO", "metodo-no-permitido", "Método no permitido"),
    429: ("DEMASIADOS_INTENTOS", "demasiados-intentos", "Demasiados intentos"),
}
ERROR_INTERNO = ("ERROR_INTERNO", "error-interno", "Error interno")

# ErrorDetail.code de DRF -> ErrorCampo.codigo de openapi.yaml. Cualquier otro (por ejemplo,
# null_characters_not_allowed) es FORMATO_INVALIDO.
CODIGOS_DE_CAMPO = {
    "required": "CAMPO_REQUERIDO",
    "null": "CAMPO_REQUERIDO",
    "blank": "CAMPO_VACIO",
    "invalid": "TIPO_INVALIDO",
    "max_string_length": "TIPO_INVALIDO",
    "min_value": "VALOR_FUERA_DE_RANGO",
    "max_value": "VALOR_FUERA_DE_RANGO",
    "min_length": "LONGITUD_INVALIDA",
    "max_length": "LONGITUD_INVALIDA",
    "invalid_choice": "OPCION_INVALIDA",
}

MENSAJE_SIN_SESION = "Inicie sesión para continuar."  # el ejemplo sinSesion de openapi.yaml
MENSAJE_PETICION_INVALIDA = "La petición no es válida."


def manejador_de_errores(exc, context) -> Response:
    """EXCEPTION_HANDLER de DRF: toda excepción sale como Problem Details.

    - ValidationError -> 400 VALIDACION, con errores[] (campo, codigo, mensaje).
    - SuspiciousOperation (por ejemplo, demasiados parámetros) y BadRequest, de Django -> 400
      VALIDACION sin errores[], con un detail fijo: el mensaje de la excepción no sale.
    - NotAuthenticated -> 401 NO_AUTENTICADO, con WWW-Authenticate (lo pone SesionDjango).
    - PermissionDenied (de DRF o de Django) -> 403; NotFound y Http404 -> 404;
      MethodNotAllowed -> 405; Throttled -> 429, con Retry-After.
    - Cualquier otra -> 500 ERROR_INTERNO sin detalles internos (_error_interno).

    Ejemplo: GET /api/v1/existencias?q=lo -> 400, code VALIDACION y errores =
    [{"campo": "q", "codigo": "LONGITUD_INVALIDA", "mensaje": "La búsqueda requiere ..."}].
    """
    request = context["request"]
    # Las excepciones de Django, como sus equivalentes de DRF. El manejador de DRF solo traduce las
    # 2 primeras; sin la tercera, una petición mal hecha daría 500 (revisión de f734e86)
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, PermisoDenegadoDjango):
        exc = exceptions.PermissionDenied()
    elif isinstance(exc, SuspiciousOperation | BadRequest):
        exc = exceptions.ParseError(MENSAJE_PETICION_INVALIDA)
    if not isinstance(exc, exceptions.APIException) or exc.status_code not in PROBLEMAS:
        return _error_interno(exc, request)

    set_rollback()
    cuerpo = _problema(PROBLEMAS[exc.status_code], exc.status_code, _detail(exc, request), request)
    if isinstance(exc, exceptions.ValidationError):
        cuerpo["errores"] = _errores_de_campo(exc.detail)
        cuerpo["detail"] = _resumen(len(cuerpo["errores"]))
    cabeceras = {}
    if getattr(exc, "auth_header", None):
        cabeceras["WWW-Authenticate"] = exc.auth_header
    if getattr(exc, "wait", None):
        cabeceras["Retry-After"] = str(int(exc.wait))
    return Response(cuerpo, status=exc.status_code, headers=cabeceras, content_type=TIPO_PROBLEMA)


def _problema(definicion: tuple, status: int, detail: str, request) -> dict:
    code, final_del_tipo, titulo = definicion
    return {
        "type": BASE_TIPO + final_del_tipo,
        "title": titulo,
        "status": status,
        "code": code,
        "detail": detail,
        "instance": request.path,  # sin la query: puede llevar el texto buscado
    }


def _detail(exc, request) -> str:
    if isinstance(exc, exceptions.NotAuthenticated | exceptions.AuthenticationFailed):
        return MENSAJE_SIN_SESION
    if isinstance(exc, exceptions.MethodNotAllowed):
        return f"La API del MVP es de solo lectura: el método {request.method} no está permitido."
    return str(exc.detail)


def _errores_de_campo(detalle) -> list[dict]:
    """errores[] desde el detail de un ValidationError: {campo: [ErrorDetail, ...]} si viene de
    un serializer, o [ErrorDetail, ...] (campo non_field_errors) si no tiene campo.

    Los serializers anidados de la V2 (principios_activos_ids[0]) se agregarán cuando existan.
    """
    if not isinstance(detalle, dict):
        detalle = {"non_field_errors": detalle}
    return [
        {
            "campo": campo,
            "codigo": CODIGOS_DE_CAMPO.get(error.code, "FORMATO_INVALIDO"),
            "mensaje": str(error),
        }
        for campo, errores in detalle.items()
        for error in errores
    ]


def _resumen(cuantos: int) -> str:
    if cuantos == 1:
        return "La petición tiene 1 error de validación."
    return f"La petición tiene {cuantos} errores de validación."


def _error_interno(exc, request) -> Response:
    """500 sin detalles internos: el detail solo lleva la referencia que se busca en el registro.

    El registro (logger apps.api.errores -> manejador consola de apps, a la salida del
    contenedor) lleva la misma referencia y el tipo y la pila de la excepción. FormatoConDatos
    omite el mensaje de la excepción (HB-10), que podría traer valores de la fila; el mensaje
    del registro es fijo y nunca lleva datos de Residentes, el cuerpo ni la query.
    """
    set_rollback()
    referencia = secrets.token_hex(3)
    logger.error("error_interno_api", exc_info=exc, extra={"referencia": referencia})
    detail = f"Ocurrió un error inesperado. Referencia {referencia}."
    cuerpo = _problema(ERROR_INTERNO, 500, detail, request)
    return Response(cuerpo, status=500, content_type=TIPO_PROBLEMA)
```

> **Por qué no se llama al manejador de DRF primero.** El de DRF devuelve `None` para las excepciones que no son de DRF (y Django las convierte en el `500` HTML), y su cuerpo es `{"detail": ...}`. Aquí cada camino arma el suyo. `set_rollback()` hace lo mismo que el de DRF: si algún día se activa `ATOMIC_REQUESTS`, la transacción se revierte.

### Paso 5. La consulta y la paginación (≈ 30 min)

`app/apps/api/paginacion.py`:

```python
"""Paginación de la API: ?pagina=&por_pagina= (readme, sección 4.1; punto de integración 20)."""

from rest_framework import serializers
from rest_framework.pagination import BasePagination
from rest_framework.response import Response

POR_PAGINA = 20
POR_PAGINA_MAXIMO = 100
MENSAJE_PAGINA = "La página debe ser un número entero mayor que 0."
MENSAJE_POR_PAGINA = f"por_pagina debe ser un número entero de 1 a {POR_PAGINA_MAXIMO}."


class ConsultaPaginada(serializers.Serializer):
    """Los parámetros de la página. Las consultas de la API heredan de ella (TK-05, TK-10).

    Un parámetro vacío (?pagina=) toma el valor por omisión, como si no viniera.
    """

    pagina = serializers.IntegerField(
        default=1,
        min_value=1,
        error_messages={c: MENSAJE_PAGINA for c in ("invalid", "min_value", "max_string_length")},
    )
    por_pagina = serializers.IntegerField(
        default=POR_PAGINA,
        min_value=1,
        max_value=POR_PAGINA_MAXIMO,
        error_messages={
            c: MENSAJE_POR_PAGINA for c in ("invalid", "min_value", "max_value", "max_string_length")
        },
    )


class PaginacionHogar(BasePagination):
    """{total, pagina, por_pagina, resultados}, como Pagina de openapi.yaml.

    Lee pagina y por_pagina ya validados de view.consulta (ConsultaApiMixin), así que un
    parámetro inválido responde 400 junto con los de los filtros. Una página después de la
    última da resultados vacíos con el total, sin consultarla: el contrato no tiene 404 aquí, y
    una pagina enorme no desborda el OFFSET de PostgreSQL.

    Ejemplo: 12 Existencias, ?por_pagina=5&pagina=3 -> total 12 y los renglones 11 y 12.
    """

    def paginate_queryset(self, queryset, request, view=None):
        self.pagina = view.consulta["pagina"]
        self.por_pagina = view.consulta["por_pagina"]
        self.total = queryset.count()
        inicio = (self.pagina - 1) * self.por_pagina
        if inicio >= self.total:
            return []
        return list(queryset[inicio : inicio + self.por_pagina])

    def get_paginated_response(self, data):
        return Response(
            {
                "total": self.total,
                "pagina": self.pagina,
                "por_pagina": self.por_pagina,
                "resultados": data,
            }
        )
```

`app/apps/api/serializers.py`, la consulta:

```python
"""Consultas y respuestas de la API (readme, sección 4.5; esquemas de openapi.yaml)."""

from rest_framework import serializers

from apps.inventario.selectors import normalizar

from .paginacion import ConsultaPaginada

ID_MAXIMO = 2**63 - 1  # bigint de PostgreSQL: un id mayor daría un DataError (un 500)
MENSAJE_ID = f"Debe ser un número entero de 1 a {ID_MAXIMO}."
LARGO_MINIMO_Q = 3  # trigram (ADR-0017)
MENSAJE_Q_CORTA = "La búsqueda requiere al menos 3 caracteres."  # sección 4.4
MENSAJE_Q_LARGA = "La búsqueda admite hasta 100 caracteres."


def campo_id() -> serializers.IntegerField:
    """Un id opcional (Id de openapi.yaml): entero de 1 a 2^63 - 1."""
    return serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=ID_MAXIMO,
        error_messages={
            c: MENSAJE_ID for c in ("invalid", "min_value", "max_value", "max_string_length")
        },
    )


class ConsultaExistencias(ConsultaPaginada):
    """Los parámetros de GET /existencias. Cada filtro es un argumento de buscar_existencias
    (punto de integración 9) con _id cuando es un id.

    - Un parámetro vacío (?q=, ?entidad_id=) equivale a omitirlo, como en la pantalla.
    - Un id que no existe no es un error: el filtro da una lista vacía (guía, decisión 6).
    - Los parámetros desconocidos se ignoran (decisión 8).
    """

    entidad_id = campo_id()
    medicamento_id = campo_id()
    principio_activo_id = campo_id()
    q = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        error_messages={"max_length": MENSAJE_Q_LARGA},
    )
    incluir_sin_saldo = serializers.BooleanField(
        default=False, error_messages={"invalid": "Debe ser true o false."}
    )

    def validate_q(self, valor: str) -> str | None:
        """Al menos 3 caracteres después de quitar mayúsculas y acentos, como los compara el
        selector (pendiente de TK-03: 3 marcas diacríticas sueltas quedan vacías).

        Ejemplo: "lo" y "\\u0301\\u0301\\u0301" -> LONGITUD_INVALIDA; "Losartán" -> "Losartán".
        """
        if not valor:
            return None
        if len(normalizar(valor)) < LARGO_MINIMO_Q:
            raise serializers.ValidationError(MENSAJE_Q_CORTA, code="min_length")
        return valor

    def argumentos_del_selector(self) -> dict:
        """Los argumentos por nombre de buscar_existencias; el selector acepta ids."""
        datos = self.validated_data
        return {
            "entidad": datos.get("entidad_id"),
            "medicamento": datos.get("medicamento_id"),
            "principio_activo": datos.get("principio_activo_id"),
            "q": datos.get("q"),
            "incluir_sin_saldo": datos["incluir_sin_saldo"],
        }
```

> **Cómo trata DRF un parámetro vacío.** Con `QueryDict`, un campo no obligatorio que llega vacío (`?entidad_id=`) se trata como ausente (`Field.get_value`). `q` es la excepción, porque permite el texto vacío (`allow_blank=True`): llega `""` a `validate_q`, que lo convierte en `None`. Un `q` con solo espacios se recorta (`trim_whitespace`) y termina igual.

> **Orden de los errores.** DRF valida primero los campos heredados (`pagina`, `por_pagina`) y después los propios. El contrato no fija el orden de `errores[]`, así que los tests lo comparan sin orden.

### Paso 6. La respuesta, la vista y la URL (≈ 30 min)

`app/apps/api/serializers.py`, al final, la respuesta (la forma exacta de `Existencia`, `EntidadResumen` y `MedicamentoResumen` de `openapi.yaml`):

```python
class EntidadResumenSerializer(serializers.Serializer):
    """EntidadResumen: nombre y activa vienen de Entidad (punto de integración 11), que
    necesita select_related("entidad__residente"): ya lo hace buscar_existencias."""

    id = serializers.IntegerField()
    tipo = serializers.CharField()
    nombre = serializers.CharField(source="__str__")
    activa = serializers.BooleanField()


class MedicamentoResumenSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nombre_comercial = serializers.CharField()
    presentacion = serializers.CharField(source="presentacion.nombre")
    concentracion = serializers.CharField()


class ExistenciaSerializer(serializers.Serializer):
    """Existencia de openapi.yaml. saldo sale como número JSON (COERCE_DECIMAL_TO_STRING) y
    actualizado_en, en la hora del hogar (TIME_ZONE): "2026-10-02T09:00:00-06:00"."""

    entidad = EntidadResumenSerializer()
    medicamento = MedicamentoResumenSerializer()
    saldo = serializers.DecimalField(max_digits=10, decimal_places=2)
    actualizado_en = serializers.DateTimeField()
```

`app/apps/api/views.py`:

```python
"""Vistas de la API REST del MVP: solo GET y sin lógica (readme, sección 4.7; ADR-0019).

Cada vista valida sus parámetros con un serializer de consulta y llama a un selector. No decide
reglas de negocio, no arma SQL y no escribe (ADR-0011).
"""

from django.utils.cache import add_never_cache_headers
from rest_framework import exceptions
from rest_framework.generics import ListAPIView

from apps.inventario import selectors

from .paginacion import PaginacionHogar
from .serializers import ConsultaExistencias, ExistenciaSerializer


class ConsultaApiMixin:
    """Lo común a las consultas del MVP (punto de integración 20: lo reutilizan TK-10 y TK-08).

    - Solo GET y HEAD. Cualquier otro método responde 405 antes de autenticar: con o sin
      sesión, y sin pedir el token CSRF (DRF autentica antes de mirar el método).
    - Ninguna respuesta se guarda en el navegador ni en un proxy (no-store): llevan nombres de
      Residentes, como las pantallas (ADR-0021).
    - validar_consulta valida los parámetros con consulta_class, en un solo 400 con todos los
      errores, y deja el resultado en self.consulta, que lee PaginacionHogar.
    """

    http_method_names = ["get", "head"]
    pagination_class = PaginacionHogar
    consulta_class = None

    def perform_authentication(self, request):
        if request.method.lower() not in self.http_method_names:
            raise exceptions.MethodNotAllowed(request.method)
        super().perform_authentication(request)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        add_never_cache_headers(response)
        return response

    def validar_consulta(self):
        consulta = self.consulta_class(data=self.request.query_params)
        consulta.is_valid(raise_exception=True)
        self.consulta = consulta.validated_data
        return consulta


class ExistenciasApi(ConsultaApiMixin, ListAPIView):
    """GET /api/v1/existencias (sección 4.5; casos 1 a 6 y 16 de la sección 4.6).

    Ejemplo, con el mock recién cargado (Losartán es el principio activo 2):
    ?principio_activo_id=2 -> total 3: Hogar · Losartán 20, José Luis · Cozaar 32 y
    José Luis · Losartán 10, en el orden de la pantalla (buscar_existencias, punto 9).
    """

    consulta_class = ConsultaExistencias
    serializer_class = ExistenciaSerializer

    def get_queryset(self):
        consulta = self.validar_consulta()
        return selectors.buscar_existencias(**consulta.argumentos_del_selector())
```

> **Por qué `perform_authentication`.** `APIView.initial` hace, en orden: el sufijo de formato, la negociación de contenido, la versión, `perform_authentication` (que lee `request.user`: ahí `SessionAuthentication` revisa el CSRF de un `POST` con sesión), los permisos y el *throttling*. El 405 tiene que ir antes de la autenticación y después de la negociación, porque `finalize_response` necesita el renderizador para responder. `perform_authentication` es justo ese punto.

> `http_method_names = ["get", "head"]` da también la cabecera `Allow: GET, HEAD` del 405 (`APIView.allowed_methods`). `HEAD` funciona porque Django lo asigna a `get` (`View.setup`).

`app/apps/api/urls.py` y, en `app/config/urls.py`, la línea de la API:

```python
"""Rutas de la API REST bajo /api/v1/ (readme, sección 4.1). Sin barra final, como el contrato."""

from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("existencias", views.ExistenciasApi.as_view(), name="existencias"),
]
```

```python
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.api.urls")),  # API REST de solo lectura (TK-05, ADR-0019)
]
```

> `/api/v1/existencias/`, con barra final, responde el `404` HTML de Django: `APPEND_SLASH` solo agrega la barra, nunca la quita. El contrato no lleva barra final. Lo mismo pasa con cualquier otra ruta desconocida bajo `/api/v1/` (decisión 15).

### Paso 7. `integracion.md` y los *docstrings* de producción (≈ 20 min)

El escenario 10 y el párrafo de su *docstring* ya están en `test_integracion.py` desde el paso 2, y están congelados: este paso no los toca. Solo cambia documentación y *docstrings* de código de producción.

1. **`docs/tickets/integracion.md`**, después de "Ampliación de TK-07":

   > **Ampliación de TK-05 (la API y la pantalla):** la API de existencias agregó el escenario 10 (readme, sección 6, prueba de integración), `test_la_api_y_la_pantalla_coinciden_despues_de_una_entrada`: `inventario/services.py` → base → `GET /api/v1/existencias` y pantalla de Existencias → `v_conciliacion_existencia`. Después de una entrada de 30 Eutirox a Carmen, la API y la pantalla muestran los mismos renglones (Eutirox 63, Exelon 3 y Paracetamol 14). Llama a `reverse("api:existencias")` dentro del test, para que el rojo de TK-05 no tumbe los escenarios anteriores. El código está en la [guía de TK-05](TK-05-api-existencias.md), sección 3.5.

   Y en la sección 3, paso 2, el número de escenarios que da `dtest apps/inventario/tests/test_integracion.py -v`.
2. **Los *docstrings* del punto 9**, que hoy dicen que la API usaría el formulario:
   - `FiltroExistenciasForm`: "la vista llama a `buscar_existencias(**form.cleaned_data)`; la API (TK-05) usa los mismos nombres desde `ConsultaExistencias`, con ids".
   - `buscar_existencias`: "`entidad`, `medicamento` y `principio_activo` aceptan la instancia o su id (la API pasa ids)".

### Paso 8. Verde, verificación y *pull request* (≈ 45 min)

```bash
dtest apps/api apps/inventario -q -m "not lento"       # todo en verde
```

Después, la sección 5 completa. En el cierre (`implementar-ticket`, sección 8):
- **`pendientes.md`:** quita el pendiente de `q` de la sección TK-05; mueve los 3 de la V2 a una sección nueva "API V2 (sin ticket)"; confirma que el pendiente de Swagger UI está en TK-10 (después pasó a TK-13), y agrega los que deje este ticket, con su destino.
- **`CLAUDE.md`:** el párrafo de estado (la app `api`, el punto 20, el montaje de `docs/api`) y la capa de `test_errores.py` y `test_contrato.py`.
- **El readme:** marca los criterios de la ficha, la fila 20 de los puntos de integración y la 10 de la prueba de integración.

---

## 3. Tests requeridos

Todos usan el mock (`datos_demo` a través de `como_app_user`), salvo los que no necesitan la base. Ningún test usa *factories* ni Faker (`CLAUDE.md`).

| Archivo | Capa (`CLAUDE.md`) | Marcador |
|---|---|---|
| `apps/api/tests/test_contrato.py` | Sin HTTP ni base: el *helper* de `pruebas.py` | — |
| `apps/api/tests/test_errores.py` | Sin HTTP ni base: el manejador, con una petición armada | — |
| `apps/api/tests/test_views_existencias.py` | HTTP (URL + vista + *serializer*) | `django_db`, `http` |
| `apps/inventario/tests/test_selectors.py` (1 test nuevo) | Selector | `django_db` |
| `apps/inventario/tests/test_integracion.py` (escenario 10) | Flujo completo | `integracion` |

Los datos del mock que usan (sección 3.4). Las 12 Existencias con saldo, en el orden de la pantalla (el Hogar primero, después los residentes por apellido y, dentro de cada Entidad, por nombre comercial sin acentos):

| Entidad (id) | Existencias |
|---|---|
| Hogar (1) | Aspirina Protect 58, Losartán 20, Omeprazol 59, Paracetamol 80 (y Tempra 0, solo con "incluir sin saldo") |
| María Guadalupe Hernández López (101) | Atorvastatina 1, Metformina 62 |
| José Luis Ramírez Ortega (102) | Cozaar 32, Donepezilo 2, Losartán 10 |
| Carmen Torres Vega (103) | Eutirox 33, Exelon 3, Paracetamol 14 |

El principio activo Losartán lo comparten Losartán, Cozaar e Hyzaar (Hyzaar no tiene Existencias).

> **Los ids de los principios activos no son fijos en los tests.** `cargar_mock.sql` inserta los principios activos sin id explícito y, a diferencia de `medicamento`, `entidad`, `movimiento` y `conteo_fisico`, no reajusta su secuencia (líneas 67 a 69 y 246 a 249). Además, PostgreSQL no revierte las secuencias con el *rollback* de cada test. Solo el primer test que carga el mock obtiene los ids 1 a 13; los siguientes obtienen ids más altos. Por eso los tests buscan el id por nombre, con el *fixture* `losartan_id`, como `test_selectors.py` y `test_formularios.py` (`PrincipioActivo.objects.get(nombre="Losartán")`). El `principio_activo_id=2` del caso 3 de la sección 4.6 y de la prueba de humo solo vale con el mock recién cargado en una base nueva. Los ids de Medicamentos y Entidades sí son fijos: el mock los inserta explícitos.

### 3.1 El *helper* de contrato, en `app/pruebas.py` (se agrega)

Es un punto de integración (20): TK-10 y TK-08 lo usan sin modificarlo. Agrega los imports arriba del archivo y las funciones al final:

```python
import json
from functools import cache
from pathlib import Path

from django.conf import settings
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

# El contrato de la API (readme, sección 4.7). En el contenedor web, docker-compose.yml monta
# docs/api en /docs/api (TK-05); en el CI, el checkout completo lo deja junto a app/.
RUTA_CONTRATO = Path(settings.BASE_DIR).parent / "docs" / "api" / "openapi.yaml"
# Una URI jerárquica: con urn: no se resolverían los $ref relativos ("#/components/...")
URI_CONTRATO = "https://hogar.example/openapi.yaml"


@cache
def _contrato() -> dict:
    import yaml

    if not RUTA_CONTRATO.exists():
        raise FileNotFoundError(
            f"No existe {RUTA_CONTRATO}. En el contenedor web, docker-compose.yml monta docs/api "
            "en /docs/api (TK-05): recrea el contenedor con docker compose up -d."
        )
    return yaml.safe_load(RUTA_CONTRATO.read_text(encoding="utf-8"))


@cache
def _registro() -> Registry:
    recurso = Resource.from_contents(_contrato(), default_specification=DRAFT202012)
    return Registry().with_resource(URI_CONTRATO, recurso)


def _escapar(parte: str) -> str:
    """Un segmento de JSON Pointer (RFC 6901): "/existencias" -> "~1existencias"."""
    return parte.replace("~", "~0").replace("/", "~1")


def _nodo(puntero: str):
    nodo = _contrato()
    for parte in puntero.split("/")[1:]:
        nodo = nodo[parte.replace("~1", "/").replace("~0", "~")]
    return nodo


def _ubicar(puntero: str) -> tuple[str, dict]:
    """Sigue los $ref de un objeto del contrato (una respuesta) hasta su definición."""
    nodo = _nodo(puntero)
    while "$ref" in nodo:
        puntero = nodo["$ref"].removeprefix("#")
        nodo = _nodo(puntero)
    return puntero, nodo


def validar_esquema(datos, puntero: str) -> None:
    """Valida datos contra el esquema de openapi.yaml en ese puntero (JSON Schema 2020-12).

    No comprueba format (date-time, uri): los tests lo hacen a mano (guía de TK-05,
    decisión 14).
    Ejemplo: validar_esquema({"total": 0}, "/components/schemas/Pagina") lanza
    jsonschema.ValidationError: faltan pagina, por_pagina y resultados.
    """
    esquema = {"$ref": f"{URI_CONTRATO}#{puntero}"}
    Draft202012Validator(esquema, registry=_registro()).validate(datos)


def validar_contrato(respuesta, *, ruta: str, metodo: str = "get"):
    """Comprueba una respuesta del cliente de pruebas contra la operación de openapi.yaml y
    devuelve su JSON (readme, sección 4.7; punto de integración 20):

    1. el código HTTP está declarado en la operación;
    2. el Content-Type, sin parámetros, es uno de los de esa respuesta;
    3. el cuerpo cumple su esquema, con los $ref resueltos.

    Ejemplo: datos = validar_contrato(client.get("/api/v1/existencias"), ruta="/existencias")
    """
    operacion = f"/paths/{_escapar(ruta)}/{metodo}"
    codigo = str(respuesta.status_code)
    assert codigo in _nodo(operacion)["responses"], (
        f"{metodo.upper()} {ruta} no declara la respuesta {codigo} en openapi.yaml"
    )
    puntero, declarada = _ubicar(f"{operacion}/responses/{codigo}")
    tipo = respuesta["Content-Type"].split(";")[0].strip()
    assert tipo in declarada["content"], f"{codigo} de {ruta} no declara {tipo}"
    datos = json.loads(respuesta.content)
    validar_esquema(datos, f"{puntero}/content/{_escapar(tipo)}/schema")
    return datos


def validar_problema(respuesta, *, status: int, code: str) -> dict:
    """Un error que ninguna operación declara (el 405 de POST /existencias, un 500): lo valida
    contra components/schemas/Problema y devuelve su JSON."""
    assert respuesta.status_code == status
    assert respuesta["Content-Type"] == "application/problem+json"
    datos = json.loads(respuesta.content)
    validar_esquema(datos, "/components/schemas/Problema")
    assert (datos["status"], datos["code"]) == (status, code)
    return datos
```

> `yaml` se importa dentro de `_contrato` para que el *traceback* de un `PyYAML` faltante apunte al único lugar que lo usa. `jsonschema` y `referencing` van arriba, como cualquier dependencia de los tests.

### 3.2 `apps/api/tests/test_contrato.py` (nuevo)

```python
"""El helper de los tests de contrato (pruebas.py) rechaza lo que no cumple openapi.yaml.

Sin base de datos ni HTTP: respuestas armadas a mano. Si validar_contrato aceptara cualquier
cosa, todos los tests de contrato pasarían sin probar nada (riesgo del ticket).

Nacen en verde: el helper es parte de los tests (guía de TK-05, paso 2).
"""

import jsonschema
import pytest
from django.http import JsonResponse

from pruebas import validar_contrato, validar_esquema

RUTA = "/existencias"
PAGINA_VACIA = {"total": 0, "pagina": 1, "por_pagina": 20, "resultados": []}
EXISTENCIA = {
    "entidad": {"id": 1, "tipo": "HOGAR", "nombre": "Hogar Gerontológico Demo", "activa": True},
    "medicamento": {
        "id": 2,
        "nombre_comercial": "Losartán",
        "presentacion": "tableta",
        "concentracion": "50 mg",
    },
    "saldo": 20.0,
    "actualizado_en": "2026-10-02T09:00:00-06:00",
}


def test_acepta_una_respuesta_que_cumple():
    pagina = {**PAGINA_VACIA, "total": 1, "resultados": [EXISTENCIA]}
    assert validar_contrato(JsonResponse(pagina), ruta=RUTA) == pagina


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"pagina": 1, "por_pagina": 20, "resultados": []},
        {**PAGINA_VACIA, "por_pagina": 500},
        {**PAGINA_VACIA, "total": 1, "resultados": [{"saldo": 20.0}]},
        {**PAGINA_VACIA, "total": 1, "resultados": [{**EXISTENCIA, "saldo": "20.00"}]},
        {**PAGINA_VACIA, "total": 1, "resultados": [{**EXISTENCIA, "saldo": -1}]},
    ],
    ids=["sin-total", "por-pagina-de-mas", "existencia-incompleta", "saldo-texto", "saldo-negativo"],
)
def test_rechaza_un_cuerpo_que_no_cumple(cuerpo):
    with pytest.raises(jsonschema.ValidationError):
        validar_contrato(JsonResponse(cuerpo), ruta=RUTA)


def test_rechaza_un_codigo_no_declarado():
    with pytest.raises(AssertionError, match="no declara la respuesta 404"):
        validar_contrato(JsonResponse({}, status=404), ruta=RUTA)


def test_rechaza_un_content_type_no_declarado():
    # Un 400 en application/json, no en application/problem+json
    with pytest.raises(AssertionError, match="no declara application/json"):
        validar_contrato(JsonResponse({"code": "VALIDACION"}, status=400), ruta=RUTA)


def test_el_problema_exige_su_code():
    problema = {"type": "https://hogar.example/errores/x", "title": "X", "status": 400}
    with pytest.raises(jsonschema.ValidationError):
        validar_esquema(problema, "/components/schemas/Problema")  # faltan code y detail
```

### 3.3 `apps/api/tests/test_errores.py` (nuevo)

```python
"""manejador_de_errores: cada excepción sale como Problem Details (readme, sección 4.4).

Sin HTTP ni base de datos: se llama al manejador con una petición armada, como lo hace DRF
(APIView.handle_exception). Las respuestas reales las prueba test_views_existencias.py.

Rojo esperado: ModuleNotFoundError: No module named 'apps.api.errores'.
"""

import logging
import re

import pytest
from django.core.exceptions import PermissionDenied as PermisoDenegadoDjango
from django.http import Http404
from django.test import RequestFactory
from rest_framework import exceptions
from rest_framework.exceptions import ErrorDetail

from apps.api.errores import manejador_de_errores
from pruebas import validar_esquema

RUTA = "/api/v1/existencias"


def manejar(exc, metodo="get"):
    """La respuesta del manejador, validada contra Problema de openapi.yaml."""
    request = getattr(RequestFactory(), metodo)(RUTA)
    respuesta = manejador_de_errores(exc, {"request": request, "view": None})
    assert respuesta.content_type == "application/problem+json"
    validar_esquema(respuesta.data, "/components/schemas/Problema")
    assert respuesta.data["instance"] == RUTA
    return respuesta


@pytest.mark.parametrize(
    ("exc", "status", "code", "final_del_tipo", "titulo"),
    [
        (exceptions.NotAuthenticated(), 401, "NO_AUTENTICADO", "no-autenticado", "No autenticado"),
        (exceptions.PermissionDenied(), 403, "SIN_PERMISO", "sin-permiso", "Sin permiso"),
        (PermisoDenegadoDjango(), 403, "SIN_PERMISO", "sin-permiso", "Sin permiso"),
        (exceptions.NotFound(), 404, "NO_ENCONTRADO", "no-encontrado", "No encontrado"),
        (Http404(), 404, "NO_ENCONTRADO", "no-encontrado", "No encontrado"),
        (
            exceptions.MethodNotAllowed("POST"),
            405,
            "METODO_NO_PERMITIDO",
            "metodo-no-permitido",
            "Método no permitido",
        ),
        (
            exceptions.Throttled(wait=60),
            429,
            "DEMASIADOS_INTENTOS",
            "demasiados-intentos",
            "Demasiados intentos",
        ),
    ],
    ids=["401", "403", "403-de-django", "404", "http404", "405", "429"],
)
def test_cada_excepcion_con_su_problema(exc, status, code, final_del_tipo, titulo):
    r = manejar(exc)
    assert r.status_code == status
    assert r.data["type"] == f"https://hogar.example/errores/{final_del_tipo}"
    assert (r.data["title"], r.data["status"], r.data["code"]) == (titulo, status, code)


def test_los_textos_del_detail():
    assert manejar(exceptions.NotAuthenticated()).data["detail"] == "Inicie sesión para continuar."
    no_existe = exceptions.NotFound("No existe la entidad 999.")  # así lo lanzará TK-08
    assert manejar(no_existe).data["detail"] == "No existe la entidad 999."
    assert manejar(exceptions.MethodNotAllowed("POST"), metodo="post").data["detail"] == (
        "La API del MVP es de solo lectura: el método POST no está permitido."
    )


def test_las_cabeceras_del_401_y_del_429():
    sin_sesion = exceptions.NotAuthenticated()
    sin_sesion.auth_header = 'Session realm="api"'  # lo pone DRF con SesionDjango
    assert manejar(sin_sesion).headers["WWW-Authenticate"] == 'Session realm="api"'
    assert manejar(exceptions.Throttled(wait=60)).headers["Retry-After"] == "60"


@pytest.mark.parametrize(
    ("codigo_drf", "codigo"),
    [
        ("required", "CAMPO_REQUERIDO"),
        ("null", "CAMPO_REQUERIDO"),
        ("blank", "CAMPO_VACIO"),
        ("invalid", "TIPO_INVALIDO"),
        ("max_string_length", "TIPO_INVALIDO"),
        ("min_value", "VALOR_FUERA_DE_RANGO"),
        ("max_value", "VALOR_FUERA_DE_RANGO"),
        ("min_length", "LONGITUD_INVALIDA"),
        ("max_length", "LONGITUD_INVALIDA"),
        ("invalid_choice", "OPCION_INVALIDA"),
        ("null_characters_not_allowed", "FORMATO_INVALIDO"),
    ],
)
def test_codigos_de_campo(codigo_drf, codigo):
    exc = exceptions.ValidationError({"q": [ErrorDetail("Mensaje.", code=codigo_drf)]})
    r = manejar(exc)
    assert r.status_code == 400
    assert r.data["code"] == "VALIDACION"
    assert r.data["errores"] == [{"campo": "q", "codigo": codigo, "mensaje": "Mensaje."}]
    assert r.data["detail"] == "La petición tiene 1 error de validación."


def test_varios_errores_y_un_error_sin_campo():
    varios = exceptions.ValidationError(
        {
            "entidad_id": [ErrorDetail("A.", code="invalid")],
            "q": [ErrorDetail("B.", code="min_length")],
        }
    )
    assert manejar(varios).data["detail"] == "La petición tiene 2 errores de validación."
    sin_campo = manejar(exceptions.ValidationError("C."))
    assert sin_campo.data["errores"] == [
        {"campo": "non_field_errors", "codigo": "TIPO_INVALIDO", "mensaje": "C."}
    ]


@pytest.mark.parametrize(
    "exc",
    [
        ValueError("dato interno de Carmen Torres Vega"),
        exceptions.APIException(),  # status 500 de DRF
        exceptions.NotAcceptable(),  # 406: el contrato no lo tiene (decisión 11)
    ],
    ids=["excepcion-de-python", "apiexception-500", "status-no-previsto"],
)
def test_un_error_inesperado_no_expone_detalles(exc, caplog):
    with caplog.at_level(logging.ERROR, logger="apps.api"):
        r = manejar(exc)
    assert (r.status_code, r.data["code"]) == (500, "ERROR_INTERNO")
    coincidencia = re.fullmatch(
        r"Ocurrió un error inesperado\. Referencia ([0-9a-f]{6})\.", r.data["detail"]
    )
    assert coincidencia
    assert "Carmen" not in str(r.data)
    (registro,) = [x for x in caplog.records if x.getMessage() == "error_interno_api"]
    assert registro.referencia == coincidencia.group(1)  # la misma referencia en el registro
    assert registro.exc_info[1] is exc  # con su traza
    # Lo que de verdad sale por el manejador consola de apps (FormatoConDatos, HB-10): la
    # referencia y el tipo de la excepción, sin su mensaje
    (consola,) = logging.getLogger("apps").handlers
    salida = consola.format(registro)
    assert f"referencia={coincidencia.group(1)}" in salida
    assert type(exc).__name__ in salida and "Carmen" not in salida
```

### 3.4 `apps/api/tests/test_views_existencias.py` (nuevo)

```python
"""GET /api/v1/existencias (TK-05): los casos 1 a 6 y 16 de la sección 4.6, contra openapi.yaml.

Capa HTTP: URL + vista + serializer con el cliente de pruebas de Django. Cada respuesta se valida
con validar_contrato o validar_problema (pruebas.py, punto de integración 20). Los tests con datos
del mock corren como app_user (como_app_user): el cliente usa la conexión del test.

Los usuarios entran con client.force_login(), nunca con client.login() (django-axes, HB-08).

Los ids de los principios activos no son fijos entre tests (cargar_mock.sql no reajusta su
secuencia): Losartán se busca por nombre (losartan_id). Los saldos se comparan como Decimal.

Rojo esperado: URL = reverse("api:existencias") falla al recolectar el módulo
(NoReverseMatch: 'api' is not a registered namespace) y ningún test llega a correr.
"""

from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from django.conf import settings
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Usuario
from apps.catalogo.models import PrincipioActivo
from apps.inventario import selectors, services
from apps.inventario.models import Movimiento
from pruebas import validar_contrato, validar_problema

pytestmark = [pytest.mark.django_db, pytest.mark.http]
URL = reverse("api:existencias")
RUTA = "/existencias"
PANTALLA = reverse("inventario:existencias")
HTMX = {"HX-Request": "true"}
# Las 12 Existencias con saldo del mock, en el orden de la pantalla (guía, sección 3)
TODAS = [
    (1, "Aspirina Protect", 58),
    (1, "Losartán", 20),
    (1, "Omeprazol", 59),
    (1, "Paracetamol", 80),
    (101, "Atorvastatina", 1),
    (101, "Metformina", 62),
    (102, "Cozaar", 32),
    (102, "Donepezilo", 2),
    (102, "Losartán", 10),
    (103, "Eutirox", 33),
    (103, "Exelon", 3),
    (103, "Paracetamol", 14),
]


@pytest.fixture
def cliente(client, como_app_user):
    """consulta.demo (Solo lectura): los 2 grupos consultan la API (sección 4.2)."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture
def losartan_id(como_app_user):
    """El id del principio activo Losartán. No es fijo: depende de qué test cargó el mock antes."""
    return PrincipioActivo.objects.get(nombre="Losartán").pk


def consultar(cliente, **parametros):
    respuesta = cliente.get(URL, parametros)
    return respuesta, validar_contrato(respuesta, ruta=RUTA)


def renglones(datos):
    """(entidad_id, nombre comercial, saldo) de cada renglón, con el saldo como Decimal: el JSON
    lo trae como float, y Decimal("0.30") == 0.3 es False (ADR-0010)."""
    return [
        (r["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo"])))
        for r in datos["resultados"]
    ]


# ---------- Sesión y permisos ----------


def test_sin_sesion_responde_401(client):
    # Caso 1; Scenario de HU-02 "La API devuelve lo mismo que la pantalla" (sin sesión, 401)
    respuesta = client.get(URL)
    datos = validar_contrato(respuesta, ruta=RUTA)
    assert respuesta.status_code == 401
    assert (datos["code"], datos["instance"]) == ("NO_AUTENTICADO", "/api/v1/existencias")
    assert respuesta["WWW-Authenticate"] == 'Session realm="api"'


def test_solo_lectura_consulta_todas_las_existencias_con_saldo(cliente):
    # Caso 2: el nivel de solo lectura puede consultar la API
    respuesta, datos = consultar(cliente)
    assert respuesta.status_code == 200
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (12, 1, 20)
    assert renglones(datos) == TODAS


def test_lectura_y_escritura_tambien_consulta(client, como_app_user):
    client.force_login(como_app_user.operador)
    assert client.get(URL).status_code == 200


def test_un_usuario_sin_grupo_tambien_consulta(client, como_app_user):
    # Decisión 16: la API pide solo sesión (IsAuthenticated); la pantalla, view_existencia
    sin_grupo = Usuario.objects.create(username="sin.grupo")
    client.force_login(sin_grupo)
    assert client.get(URL).status_code == 200
    assert client.get(PANTALLA).status_code == 403


# ---------- Filtros (casos 3 a 5) ----------


def test_por_principio_activo(cliente, losartan_id):
    # Caso 3 y el ejemplo "losartan" de openapi.yaml (allí, con el id 2 del mock recién cargado)
    _, datos = consultar(cliente, principio_activo_id=losartan_id)
    assert datos["total"] == 3
    assert renglones(datos) == [(1, "Losartán", 20), (102, "Cozaar", 32), (102, "Losartán", 10)]
    hogar, jose = datos["resultados"][0], datos["resultados"][1]
    assert set(hogar) == {"entidad", "medicamento", "saldo", "actualizado_en"}
    assert hogar["entidad"] == {
        "id": 1, "tipo": "HOGAR", "nombre": settings.HOGAR_NOMBRE, "activa": True,
    }
    assert hogar["medicamento"] == {
        "id": 2, "nombre_comercial": "Losartán", "presentacion": "tableta", "concentracion": "50 mg",
    }
    assert jose["entidad"] == {
        "id": 102, "tipo": "RESIDENTE", "nombre": "José Luis Ramírez Ortega", "activa": True,
    }


def test_la_fecha_va_en_la_hora_del_hogar(cliente, losartan_id):
    # Decisión 14: el validador no comprueba format: date-time
    _, datos = consultar(cliente, principio_activo_id=losartan_id)
    for r in datos["resultados"]:
        assert datetime.fromisoformat(r["actualizado_en"]).utcoffset() == timedelta(hours=-6)


def test_por_entidad(cliente):
    # Caso 4
    _, datos = consultar(cliente, entidad_id=103)
    assert renglones(datos) == [(103, "Eutirox", 33), (103, "Exelon", 3), (103, "Paracetamol", 14)]


def test_incluir_sin_saldo(cliente):
    # Caso 5
    _, datos = consultar(cliente, entidad_id=1, incluir_sin_saldo="true")
    assert datos["total"] == 5
    assert (1, "Tempra", 0) in renglones(datos)


@pytest.mark.parametrize(
    ("q", "esperado"),
    [
        # Hyzaar no aparece: no tiene Existencias
        ("losartan", [(1, "Losartán", 20), (102, "Cozaar", 32), (102, "Losartán", 10)]),
        ("ACIDO", [(1, "Aspirina Protect", 58)]),  # por "Ácido acetilsalicílico"
    ],
)
def test_busqueda_sin_mayusculas_ni_acentos(cliente, q, esperado):
    _, datos = consultar(cliente, q=q)
    assert renglones(datos) == esperado


def test_un_filtro_que_no_existe_da_una_lista_vacia(cliente):
    # Decisión 6
    _, datos = consultar(cliente, entidad_id=999)
    assert (datos["total"], datos["resultados"]) == (0, [])


def test_un_parametro_vacio_equivale_a_omitirlo(cliente):
    # Decisión 7
    _, datos = consultar(cliente, q="", entidad_id="", incluir_sin_saldo="", pagina="")
    assert renglones(datos) == TODAS


# ---------- Validación (caso 6 y los de la guía) ----------


def test_busqueda_corta_no_consulta_existencias(cliente):
    # Caso 6
    with CaptureQueriesContext(connection) as consultas:
        respuesta, datos = consultar(cliente, q="lo")
    assert respuesta.status_code == 400
    assert (datos["code"], datos["detail"]) == (
        "VALIDACION",
        "La petición tiene 1 error de validación.",
    )
    assert datos["errores"] == [
        {
            "campo": "q",
            "codigo": "LONGITUD_INVALIDA",
            "mensaje": "La búsqueda requiere al menos 3 caracteres.",
        }
    ]
    assert not [c for c in consultas.captured_queries if '"existencia"' in c["sql"]]


@pytest.mark.parametrize(
    ("parametros", "esperado"),
    [
        ({"q": "\u0301" * 3}, {("q", "LONGITUD_INVALIDA")}),  # 3 acentos sueltos
        ({"q": "x" * 101}, {("q", "LONGITUD_INVALIDA")}),
        ({"q": "abc\x00"}, {("q", "FORMATO_INVALIDO")}),
        ({"entidad_id": "abc"}, {("entidad_id", "TIPO_INVALIDO")}),
        ({"entidad_id": "0"}, {("entidad_id", "VALOR_FUERA_DE_RANGO")}),
        ({"medicamento_id": str(2**63)}, {("medicamento_id", "VALOR_FUERA_DE_RANGO")}),
        ({"principio_activo_id": "1.5"}, {("principio_activo_id", "TIPO_INVALIDO")}),
        ({"incluir_sin_saldo": "quizas"}, {("incluir_sin_saldo", "TIPO_INVALIDO")}),
        ({"pagina": "0"}, {("pagina", "VALOR_FUERA_DE_RANGO")}),
        ({"pagina": "abc"}, {("pagina", "TIPO_INVALIDO")}),
        ({"por_pagina": "500"}, {("por_pagina", "VALOR_FUERA_DE_RANGO")}),
        (
            {"entidad_id": "abc", "q": "lo", "por_pagina": "0"},
            {
                ("entidad_id", "TIPO_INVALIDO"),
                ("q", "LONGITUD_INVALIDA"),
                ("por_pagina", "VALOR_FUERA_DE_RANGO"),
            },
        ),
    ],
    ids=[
        "q-solo-acentos", "q-larga", "q-con-nulo", "id-texto", "id-cero", "id-mayor-que-bigint",
        "id-decimal", "booleano-invalido", "pagina-cero", "pagina-texto", "por-pagina-de-mas",
        "varios-a-la-vez",
    ],
)
def test_parametros_invalidos(cliente, parametros, esperado):
    respuesta, datos = consultar(cliente, **parametros)
    assert respuesta.status_code == 400
    assert {(e["campo"], e["codigo"]) for e in datos["errores"]} == esperado
    assert len(datos["errores"]) == len(esperado)


# ---------- Paginación y formato ----------


def test_paginacion(cliente):
    # Decisión 5
    _, datos = consultar(cliente, por_pagina=5, pagina=3)
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (12, 3, 5)
    assert renglones(datos) == TODAS[10:]
    _, datos = consultar(cliente, por_pagina=5, pagina=4)
    assert (datos["total"], datos["resultados"]) == (12, [])
    _, datos = consultar(cliente, pagina=10**20)  # no desborda el OFFSET de PostgreSQL
    assert datos["resultados"] == []


def test_los_saldos_son_numeros(cliente, como_app_user):
    # Trampa 3: COERCE_DECIMAL_TO_STRING
    demo = como_app_user
    services.transferir(
        usuario=demo.operador,
        origen=demo.hogar,
        destino=demo.carmen,
        medicamento=demo.med["Omeprazol"],
        cantidad="0.5",
    )
    respuesta, datos = consultar(cliente, entidad_id=103)
    assert b'"saldo":0.5' in respuesta.content  # un número JSON, no "0.50"
    assert (103, "Omeprazol", Decimal("0.5")) in renglones(datos)


@pytest.mark.parametrize("accept", ["text/html", "application/xml", "application/problem+json"])
def test_siempre_responde_json(cliente, accept):
    # Trampa 5: ningún 406
    respuesta = cliente.get(URL, {"entidad_id": 103}, headers={"Accept": accept})
    assert (respuesta.status_code, respuesta["Content-Type"]) == (200, "application/json")


def test_format_no_cambia_el_formato(cliente):
    # Trampa 5: sin API navegable (URL_FORMAT_OVERRIDE = None)
    respuesta = cliente.get(URL, {"format": "api"})
    assert (respuesta.status_code, respuesta["Content-Type"]) == (200, "application/json")


def test_ninguna_respuesta_se_guarda_en_el_navegador(cliente):
    # Decisión 10: también los errores
    for respuesta in (cliente.get(URL), cliente.get(URL, {"q": "lo"}), Client().get(URL)):
        assert "no-store" in respuesta["Cache-Control"]


def test_sin_n_mas_1(cliente):
    def contar(**parametros):
        with CaptureQueriesContext(connection) as consultas:
            assert cliente.get(URL, parametros).status_code == 200
        return len(consultas)

    assert contar(q="atorvastatina") == contar()  # 1 renglón contra 12


# ---------- Solo lectura (caso 16) ----------


@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete", "options"])
def test_cualquier_metodo_distinto_de_get_responde_405(metodo, como_app_user):
    # Caso 16 y trampa 2: el 405 va antes de la sesión y del token CSRF
    antes = Movimiento.objects.count()
    for usuario in (None, como_app_user.operador):
        navegador = Client(enforce_csrf_checks=True)
        if usuario:
            navegador.force_login(usuario)
        respuesta = getattr(navegador, metodo)(URL, "{}", content_type="application/json")
        validar_problema(respuesta, status=405, code="METODO_NO_PERMITIDO")
        assert respuesta["Allow"] == "GET, HEAD"
    assert Movimiento.objects.count() == antes


def test_head_responde_como_get(cliente):
    assert cliente.head(URL).status_code == 200


# ---------- La pantalla y los errores inesperados ----------


@pytest.mark.parametrize("caso", ["residente", "principio-activo", "texto-con-agotados"])
def test_la_api_devuelve_lo_mismo_que_la_pantalla(cliente, losartan_id, caso):
    # Scenario de HU-02: La API devuelve lo mismo que la pantalla
    en_pantalla, en_api = {
        "residente": ({"entidad": 103}, {"entidad_id": 103}),
        "principio-activo": ({"principio_activo": losartan_id}, {"principio_activo_id": losartan_id}),
        "texto-con-agotados": (
            {"q": "paracetamol", "incluir_sin_saldo": "on"},
            {"q": "paracetamol", "incluir_sin_saldo": "true"},
        ),
    }[caso]
    vista = cliente.get(PANTALLA, en_pantalla, headers=HTMX)
    pantalla = [
        (e.entidad_id, e.medicamento.nombre_comercial, e.saldo) for e in vista.context["existencias"]
    ]
    _, datos = consultar(cliente, **en_api)
    assert renglones(datos) == pantalla  # Decimal == Decimal


def test_un_error_inesperado_responde_500_sin_detalles(cliente, monkeypatch):
    def fallar(**argumentos):
        raise RuntimeError("detalle interno: Carmen Torres Vega")

    monkeypatch.setattr(selectors, "buscar_existencias", fallar)
    respuesta = cliente.get(URL)
    validar_problema(respuesta, status=500, code="ERROR_INTERNO")
    assert "Carmen" not in respuesta.content.decode()
    assert "no-store" in respuesta["Cache-Control"]
```

> **Por qué `django_assert_num_queries` no basta para el N+1.** El número de consultas incluye las de la sesión (leerla y, con `SESSION_SAVE_EVERY_REQUEST`, guardarla) y el `COUNT` de la paginación. Comparar 1 renglón contra 12 aísla lo que importa: el número no crece con los renglones.

### 3.5 Otros archivos (se modifican)

`apps/inventario/tests/test_selectors.py`, un test de regresión del punto 9:

```python
def test_buscar_existencias_acepta_ids(como_app_user):
    # Punto de integración 9: la API (TK-05) pasa los ids de su consulta
    demo = como_app_user
    assert list(buscar_existencias(entidad=demo.carmen.pk)) == list(
        buscar_existencias(entidad=demo.carmen)
    )
    losartan = demo.med["Losartán"]
    assert list(buscar_existencias(medicamento=losartan.pk)) == list(
        buscar_existencias(medicamento=losartan)
    )
    principio = losartan.principios_activos.get()
    assert list(buscar_existencias(principio_activo=principio.pk)) == list(
        buscar_existencias(principio_activo=principio)
    )
```

> Ajusta el import a como ya lo hace el archivo (`from apps.inventario.selectors import buscar_existencias` o `selectors.` por módulo).

`apps/inventario/tests/test_integracion.py`, el escenario 10, al final del archivo:

```python
def test_la_api_y_la_pantalla_coinciden_despues_de_una_entrada(cliente, demo):
    # Scenario: La API devuelve lo mismo que la pantalla (HU-02; TK-05, escenario 10)
    api = reverse("api:existencias")  # dentro del test: en el rojo solo falla este escenario
    carmen = demo.carmen.pk
    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad="30",
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )

    respuesta = cliente.get(api, {"entidad_id": carmen})
    assert respuesta.status_code == 200
    en_api = [
        (r["entidad"]["id"], r["medicamento"]["nombre_comercial"], Decimal(str(r["saldo"])))
        for r in respuesta.json()["resultados"]
    ]
    assert en_api == pantalla(cliente, entidad=carmen) == [
        (carmen, "Eutirox", 63),
        (carmen, "Exelon", 3),
        (carmen, "Paracetamol", 14),
    ]
    # todo_cuadra_al_terminar comprueba la conciliación (punto de integración 8)
```

### 3.6 Tests que agregó la revisión de `f734e86`

El código de las secciones 3.3 y 3.4 es el de la primera implementación. Estos tests llegaron después, con el cambio `tk-05-ajustes-revision`; su código está en el repositorio.

| Test | Archivo | Qué comprueba |
|---|---|---|
| `test_una_peticion_mal_hecha_responde_400` | `apps/api/tests/test_errores.py` | `SuspiciousOperation`, `TooManyFieldsSent` y `BadRequest` dan `400` (M1) |
| `test_demasiados_parametros_responde_400` | `apps/api/tests/test_views_existencias.py` | 1001 parámetros dan `400`; 1000, `200` (M1) |
| `test_parametros_repetidos_y_enteros_con_otra_escritura` y `test_parametros_repetidos_y_enteros_invalidos` | El mismo | La decisión 7 (M6) |
| `test_un_error_inesperado_responde_500_sin_detalles` (ampliado) | El mismo | La respuesta y el registro llevan la misma referencia, sin el nombre (M7) |
| `test_ninguna_respuesta_se_guarda_en_el_navegador` (ampliado) | El mismo | Suma un `HEAD` y un `405` (*nit* 1) |
| `test_los_textos_en_espanol_son_los_de_django` | `config/tests/test_configuracion.py` | `LOCALE_PATHS` (M3) |
| `test_web_monta_el_contrato_de_solo_lectura` | `tests/test_compose.py` | El montaje de `./docs/api` (M5) |

---

## 4. Criterios de calidad

| Criterio | Cómo se comprueba |
|---|---|
| La API no escribe ni decide reglas: solo valida parámetros y llama a un selector | Comando 4 de la sección 5; revisión del PR (criterio **API**, sección 6) |
| Cada respuesta de los tests, validada contra `openapi.yaml` (código declarado, `Content-Type` y esquema) | `validar_contrato` o `validar_problema` en cada test de vista; `test_contrato.py` prueba que el *helper* rechaza lo que no cumple |
| Todo error en Problem Details, con su `code` de la sección 4.4 y sin detalles internos | `test_errores.py` y los tests de vista de 400, 401, 405 y 500 |
| `401` y no `403` sin sesión; `405` antes de la sesión y del CSRF | `test_sin_sesion_responde_401` y `test_cualquier_metodo_distinto_de_get_responde_405` (con `enforce_csrf_checks=True`) |
| Cantidades: `Decimal` en Python y número en el JSON, nunca texto | `test_los_saldos_son_numeros` y `test_contrato.py` (`saldo-texto`) |
| Sin N+1 | `test_sin_n_mas_1` |
| `no-store` en todas las respuestas de la vista | `test_ninguna_respuesta_se_guarda_en_el_navegador` |
| Una petición mal hecha da `400`, no `500` | `test_una_peticion_mal_hecha_responde_400` y `test_demasiados_parametros_responde_400` |
| La API y la pantalla, iguales | `test_la_api_devuelve_lo_mismo_que_la_pantalla` y el escenario 10 |
| Funciones y clases con *docstring* y ejemplo; nombres en español con el vocabulario de `CLAUDE.md` | Revisión del PR |
| Cobertura ≥ 95 % de `apps/api`, con ramas | Comando 3 de la sección 5 |
| El contrato no cambia | `make openapi`: 0 errores y las 2 advertencias de siempre; `git diff --stat docs/api` vacío |

---

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad del código (lo mismo que el job lint del CI)
python scripts/verificar.py

# 2. Todos los tests sin los e2e
dtest -q -m "not e2e"

# 3. Cobertura del ticket y la del CI (≥ 80 % en apps/)
dtest apps/api --cov=apps.api --cov-branch --cov-report=term-missing --cov-fail-under=95
dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80

# 4. La API solo lee: ningún servicio, escritura ni bloqueo. --untracked, porque al verificar
#    app/apps/api todavía no está en el índice (implementar-ticket solo agrega los tests):
#    sin él, git grep no mira esos archivos y el "sin resultados" no probaría nada
git grep --untracked -nE "services|\.(create|update|delete|bulk_create|save)\(|select_for_update" \
    -- app/apps/api ':!*/tests/*'
# (sin resultados)
git ls-files --cached --others --exclude-standard -- app/apps/api | grep -v /tests/ | wc -l
# 8   (los 8 archivos de la sección 1, fuera de tests/: el grep de arriba sí los recorrió)

# 5. Django, migraciones y contrato
dj check                                     # System check identified no issues (1 silenced).
dj makemigrations --check --dry-run          # No changes detected
make openapi                                 # 0 errores y 2 advertencias (sin cambios)
git diff --stat -- docs/api                  # (vacío)

# 6. La prueba de integración
dtest -m integracion -q                      # todos los escenarios en verde, con el 10
```

**Prueba de humo con curl**, a través de nginx, con el mock cargado (`make mock`). Usa la función `login()` de [`integracion.md`](integracion.md), sección 3, paso 4.

> **El candado de `make mock`** (HB-10). Se niega si hay `RESPALDO_DESTINATARIO` en el entorno o en `.env`, si existe `/etc/cron.d/hogar`, si `.env` no se puede leer o si `HOGAR_NOMBRE` no es el de la demo. En desarrollo, con el `.env.example`, pasa. Si se niega en tu equipo de desarrollo, `make candado` lo comprueba sin borrar ni cargar nada: revisa esas 4 señales, quita la que sobra (por ejemplo, un `RESPALDO_DESTINATARIO` que quedó exportado en la sesión) y vuelve a intentarlo. Nunca lo fuerces ni lo rodees: `reset` tiene el mismo candado, y en el servidor del hogar los 2 borrarían datos reales.

```bash
BASE=https://localhost; JAR=/tmp/hogar.cookies; CURL="curl -s -k"
login() { rm -f "$JAR"; $CURL -c "$JAR" "$BASE/accounts/login/" -o /dev/null
  local csrf; csrf=$(awk '$6 == "csrftoken" { print $7 }' "$JAR")
  $CURL -b "$JAR" -c "$JAR" -o /dev/null -w "login: %{http_code}\n" -X POST "$BASE/accounts/login/" \
    -H "Referer: $BASE/accounts/login/" --data-urlencode "csrfmiddlewaretoken=$csrf" \
    --data-urlencode "username=$1" --data-urlencode "password=$2"; }

$CURL -o /dev/null -w "%{http_code} %{content_type}\n" "$BASE/api/v1/existencias"
# 401 application/problem+json
login consulta.demo 'DemoLectura2026!'                                    # login: 302
# El id de Losartán: es 2 con el mock recién cargado en una base nueva, pero no es fijo (sección 3)
losartan=$(docker compose exec -T db psql -U app_owner -d "$POSTGRES_DB" -tAc \
    "SELECT id FROM principio_activo WHERE nombre = 'Losartán'")
$CURL -b "$JAR" "$BASE/api/v1/existencias?principio_activo_id=$losartan" | python -m json.tool
# "total": 3 ... Losartán 20.0 (Hogar), Cozaar 32.0 y Losartán 10.0 (José Luis)
$CURL -b "$JAR" "$BASE/api/v1/existencias?q=lo" | python -m json.tool | grep codigo
# "codigo": "LONGITUD_INVALIDA"
$CURL -b "$JAR" -X POST -o /dev/null -w "%{http_code}\n" "$BASE/api/v1/existencias"
# 405   (sin token CSRF: el 405 va antes)
$CURL -b "$JAR" -D - -o /dev/null "$BASE/api/v1/existencias" | grep -iE "^(cache-control|content-type)"
# Cache-Control: max-age=0, no-cache, no-store, must-revalidate, private
# Content-Type: application/json
```

> La CSP de nginx también llega a las respuestas JSON. Es inofensiva: solo afecta a documentos que el navegador interpreta como HTML.

---

## 6. Lista para el *pull request*

- [x] Si hubo commits de infraestructura después de `eb44355` (`docker-compose.yml`, `Makefile`, `LOGGING`, `ci.yml`), la sección 0.5 se repasó contra ellos.
- [x] Todos los comandos de la sección 5 dan el resultado esperado.
- [x] Todos los criterios de aceptación del ticket (readme, sección 6, Ticket 5) están marcados.
- [x] La definición de hecho común y la del ticket se cumplen.
- [x] La descripción del PR incluye la salida de la cobertura y de la prueba de humo, y explica en 2 líneas las trampas 1 y 2 (401 y 405).
- [x] El PR avisa a TK-10 y TK-08 del punto de integración 20: `ConsultaApiMixin`, `ConsultaPaginada`, `PaginacionHogar`, `manejador_de_errores` (los `NotFound` con su `detail`) y `validar_contrato` y `validar_problema`.
- [x] Los pendientes de TK-05 de `pendientes.md` atendidos o movidos a "API V2 (sin ticket)"; el de Swagger UI, en TK-10 (después pasó a TK-13).

## 7. Si te bloqueas

| Síntoma | Causa probable | Solución |
|---|---|---|
| Sin sesión responde `403` con `"detail": "Authentication credentials were not provided."` | DRF cambia el 401 por 403 sin `WWW-Authenticate` (trampa 1), o el `REST_FRAMEWORK` no apunta a `SesionDjango` | `DEFAULT_AUTHENTICATION_CLASSES` con `apps.api.drf.SesionDjango` (paso 3) |
| El `POST` del test da `403` (CSRF) o `401` en lugar de `405` | La comprobación del método está después de autenticar (trampa 2) | `perform_authentication` de `ConsultaApiMixin` (paso 6) |
| `AttributeError: 'ExistenciasApi' object has no attribute 'format_kwarg'` en un 405 | Lanzaste `MethodNotAllowed` en `initial`, antes de la negociación | Lánzalo en `perform_authentication`, no en `initial` ni en `dispatch` |
| `"saldo": "20.00"` en la respuesta | Falta `COERCE_DECIMAL_TO_STRING: False` | Paso 3 |
| `?principio_activo_id=2` da `total: 0` en un test, aunque pasa si se corre solo | Los ids de los principios activos no son fijos: el mock no reajusta su secuencia, y las secuencias no se revierten entre tests | El *fixture* `losartan_id` (sección 3, la nota de los datos) |
| Un test de formularios espera "Este campo es obligatorio." y recibe "Este campo es requerido." | El catálogo de `rest_framework` reemplaza textos de Django | `LOCALE_PATHS` con las traducciones de Django (paso 3) |
| Un comando con `/docs/api/...` falla en Git Bash con una ruta `C:/Program Files/Git/...` | MSYS convierte las rutas absolutas antes de pasarlas a `docker` | `MSYS_NO_PATHCONV=1` delante del comando (sección 0.2) |
| `FileNotFoundError: No existe /docs/api/openapi.yaml` | El contenedor `web` no se recreó con el montaje | `docker compose up -d` (o `make actualizar`) y el comando de comprobación del paso 1 |
| `PointerToNowhere` o `Unresolvable` al validar | La URI del registro no es jerárquica, o el puntero no escapa `/` | `URI_CONTRATO` con `https://` y `_escapar` para la ruta y el tipo de contenido (sección 3.1) |
| El 400 de `por_pagina=500` sale como `200` con 100 renglones | Se usó `PageNumberPagination`, que recorta en silencio (trampa 4) | `ConsultaPaginada` y `PaginacionHogar` (paso 5) |
| `?pagina=99` responde `404` | Igual que el anterior | `PaginacionHogar` devuelve una lista vacía |
| `q` con solo acentos devuelve todo | `validate_q` mide el largo crudo, no el normalizado | `len(normalizar(valor))` (paso 5) |
| El escenario de integración tumba los anteriores en el rojo | `reverse("api:existencias")` arriba del archivo | Dentro de la función de test (paso 2) |
| `test_un_error_inesperado_no_expone_detalles` no encuentra el registro, o `logging.getLogger("apps").handlers` no tiene un solo manejador | El logger no es hijo de `apps`, o `LOGGING` cambió después de HB-10 (hoy `apps` tiene solo `consola`) | `logging.getLogger(__name__)` en `errores.py`; si `LOGGING` cambió, busca el manejador por nombre (`handler.name == "consola"`) y repasa la sección 0.5 |
| `test_la_api_devuelve_lo_mismo_que_la_pantalla` falla por el orden | La vista ordena o filtra por su cuenta | La vista no toca el *queryset*: devuelve el de `buscar_existencias` tal cual |
