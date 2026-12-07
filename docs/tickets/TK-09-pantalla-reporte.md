# TK-09 · Guía paso a paso: pantalla e impresión del reporte mensual

> **Ticket:** [readme, sección 6, TK-09](../../readme.md#6-tickets-de-trabajo) · **Tipo:** frontend (una pantalla de solo lectura, con su hoja impresa; sin modelos ni migraciones) · **Estimación:** 3 puntos · **Rama:** la de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-09-pantalla-reporte` solo si se empieza desde `main` (`CLAUDE.md`, Git)
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en HU-04 (readme, sección 5) y en los ADR. Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **provee** el punto 14 (impresión, para TK-11) y **consume** los puntos 4, 7, 8, 11, 13, 16 y 19.

> ✅ **Ticket implementado el 3 de diciembre de 2026** (cambio de OpenSpec `tk-09-pantalla-reporte`), con el código de la sección 2 tal cual. Un solo cambio, antes de escribir los tests: el texto de un mes vacío dice "registrados" (decisión 8) y `test_un_mes_sin_nada` tiene 2 casos. Resultado: 1426 tests en verde y 1 omitido sin los e2e, 66 e2e en verde y 100 % de `apps/reportes`, con ramas. Los pasos 1 a 5 de la prueba a mano se hicieron en Chromium por HTTPS (en el 5, la hoja se guardó como PDF). El usuario hizo los pasos 6 a 8 el mismo día: el celular real (pantalla e impresión), Firefox, Chrome y una hoja en papel, en blanco y negro, se ven bien. Esa hoja llevaba texto de 9 pt; después pidió 12 pt (decisión 17), que se comprobó con los e2e, mirando el PDF de septiembre y, por el usuario, en papel. La revisión adversarial de `4e4fb29` pidió 2 arreglos, ya hechos: la leyenda del renglón, de 9 a 10.5 pt, y un test que une cada título con su cifra. También `hojas()` pide A4, para que la hoja solo salga en carta si lo manda el CSS. La revisión acotada de `6637978` lo dio por aprobable.
>
> **Ticket cerrado el 3 de diciembre de 2026:** `4e4fb29` y `6637978`, con el CI en verde (corrida 47211012701).
>
> **Roturas repetidas** (sección 3.7): sin `d-print-table`, 2 e2e; sin `novalidate`, 2 e2e; con el permiso de registrar, 51 de vista; y el nombre de la Entidad al final de una hoja, 1 e2e (la tabla dice 2: aquí solo se cambió `break-after`). Estas 4 se hicieron con la hoja a 9 pt. A 12 pt se repitieron 4 de la hoja, y cada una hace fallar 1 e2e: `break-after`, `thead` que no se repite, `tfoot` que no se repite y renglón que se puede partir. Con los tests de la revisión, sin `@page` fallan los 3 e2e que generan el PDF, y con los títulos cruzados, en la tabla o en las tarjetas, 1 de vista. Los 2 e2e que pasan desde el inicio también se comprobaron: fallan al ensanchar el nombre a 500 px y al limitarlo a 5rem.

> **El código ya se probó.** Se ejecutó el 3 de diciembre de 2026 en una copia del repositorio, con su propia base de datos, siguiendo los pasos en orden:
> - **Sin navegador:** toda la suite, 1423 tests en verde y 1 omitido, con cobertura del 100 % de `apps/reportes` (con ramas). El test de la sección 3.8, el segundo caso de `test_un_mes_sin_nada` y `test_cada_titulo_corresponde_a_su_cifra` llegaron después, y no cuentan en los 1423.
> - **Con navegador:** 64 e2e en verde, 20 de ellos nuevos (los 2 del tamaño del texto llegaron después). Solo se probó Chromium.
> - **Corregida el mismo día,** con la revisión de `4d6fd97` (PR #3). Lo más importante: el formulario de filtros no llevaba `novalidate`, y un año inválido no daba aviso en el navegador.
> - **Lo que no se probó entonces:** Firefox, Safari, un celular real y una hoja en papel. Firefox, el celular y el papel se revisaron a mano después (nota de arriba). Safari en computadora no se probó.

**Resultado al terminar:**
- **Una pantalla nueva:** `/reportes/mensual/`. Abre el mes anterior, y sus filtros cambian el reporte sin recargar la página.
- **Las mismas cifras que la API.** Las 2 usan `reporte_mensual` (TK-08).
- **Una hoja lista para firmar.** El botón "Imprimir" abre el diálogo del navegador. Cada hoja lleva el encabezado y el aviso de confidencialidad, y la última, las firmas.
- **HU-04 queda completa,** y TK-11 puede reutilizar la impresión.

---

## 0. Antes de empezar

### 0.1 Lee primero (30 min)

| Qué | Dónde |
|---|---|
| HU-04 completa, con su definición de terminado | readme, sección 5 |
| TK-09 y los puntos de integración 13, 14, 16 y 19 | readme, sección 6 |
| El selector que vas a usar | `app/apps/reportes/selectors.py` y la guía de TK-08, secciones 0.4 y 0.6 |
| La pantalla más parecida | `HistorialView` en `app/apps/inventario/views.py`, con sus 2 plantillas |
| ADR-0002 (pantallas), **ADR-0029 (botón "Imprimir", nuevo)**, 0010 (cantidades), 0011 (solo lee), 0021 (permisos) y 0023 (pruebas) | `docs/adr/` |

### 0.2 Requisitos previos

- **TK-08 cerrado** (3 de diciembre de 2026): da las cifras.
- **ADR-0029 en estado Aceptado.** Ya está escrito. Sin él, el botón contradice a ADR-0002.
- **La ficha en el readme** (Ticket 9), ya escrita.
- TK-01 (`datos_demo`, `demo`, `como_app_user`), TK-04 y TK-07 integrados.
- **Orden** (readme, sección 6, paso 5): TK-08 → **TK-09** → TK-11. No espera a la parte B de HB-10.
- **Los tests en verde antes de tocar nada.** Anota el resultado.

```bash
git branch --show-current     # si dice main: git pull y git switch -c feature/TK-09-pantalla-reporte
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }
e2e()   { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" \
              -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e -q "$@"; }

dtest apps/reportes apps/inventario apps/conteos -q -m "not lento"     # todo en verde
make e2e                                                               # todo en verde
ls app/apps/reportes/views.py            # No such file or directory   (lo crea este ticket)
```

> La línea que exporta `.env` lleva las contraseñas: los cuidados de la guía de TK-05, sección 0.2, valen aquí igual.

**Instala la fuente del CI** en tu contenedor. El menú se mide con ella, porque es más ancha que la de la imagen. Se pierde al recrear el contenedor, y entonces hay que repetirlo:

```bash
docker compose exec -u root web sh -c "apt-get update -qq && apt-get install -y -qq fonts-dejavu-core"
docker compose exec web fc-match system-ui       # DejaVuSans.ttf
```

**Cambio de OpenSpec** (`implementar-ticket`): `tk-09-pantalla-reporte`, con la línea `**Historia:** HU-04 · **Ticket:** TK-09 · **Épica:** EP-04`. Las *capabilities*:
- **`reportes` (ADDED):** la pantalla, las leyendas y la hoja impresa. Un *Scenario* por criterio de la ficha.
- **`inventario` (MODIFIED):** el requisito "Menú de Movimientos según el permiso", que suma "Reporte" y el nombre del usuario. **Copia los 4 *Scenarios* que ya tiene:** un bloque `MODIFIED` reemplaza el requisito completo.

**Los textos,** ya comprobados con `openspec validate --strict`. Un requisito no pasa de 500 caracteres. Los demás *Scenarios* salen de los criterios de la ficha.

`specs/reportes/spec.md`:

```markdown
## ADDED Requirements

### Requirement: Pantalla del reporte mensual

La pantalla `/reportes/mensual/` DEBE (MUST) mostrar las cifras de `reporte_mensual` para el mes, el año y la Entidad elegidos, con tabla en el escritorio y tarjetas en el celular. Sin mes ni año, DEBE (MUST) abrir el mes anterior, medido en la hora del hogar. Un filtro inválido o un mes que aún no comienza DEBE (MUST) dar un aviso y ningún reporte. Con HTMX, los filtros DEBEN (MUST) cambiar solo el reporte y la URL.

#### Scenario: Reporte de septiembre de una residente (HU-04)

- **GIVEN** el mock y la sesión de "consulta.demo"
- **WHEN** abro el reporte de septiembre de 2026 de María Guadalupe Hernández López
- **THEN** veo Atorvastatina 0 + 30 − 29 = 1 y Metformina 0 + 60 − 58 = 2
- **AND** sus bajas dicen "Consumo / administración"

### Requirement: Permisos y caché de la pantalla del reporte

La pantalla DEBE (MUST) pedir sesión e `inventario.view_movimiento`, que tienen los 2 grupos: sin sesión lleva al login y después vuelve; sin el permiso responde `403`. NO DEBE (MUST NOT) aceptar `POST`, y tanto la pantalla como la redirección al login DEBEN (MUST) llevar `no-store`.

#### Scenario: Sin sesión (HU-04)

- **WHEN** abro `/reportes/mensual/` sin sesión
- **THEN** me lleva al login
- **AND** al entrar, vuelvo al reporte

### Requirement: Leyendas de correcciones en la pantalla

El renglón y el encabezado DEBEN (MUST) mostrar "Incluye correcciones" y "Corregido en un mes posterior" cuando el reporte los marca, por separado o juntas. En la tabla y en las tarjetas, las leyendas DEBEN (MUST) ser las mismas.

#### Scenario: Un Movimiento corregido en un mes posterior (HU-04)

- **GIVEN** que la entrada de 30 Eutirox de Carmen del 3 de octubre se corrigió el 10 de noviembre
- **WHEN** abro el reporte de octubre de 2026 de Carmen
- **THEN** Eutirox muestra 3 + 30 = 33
- **AND** el renglón y el encabezado dicen "Corregido en un mes posterior", y no "Incluye correcciones"

### Requirement: Hoja impresa del reporte

La hoja DEBE (MUST) ser tamaño carta vertical y usar la tabla, también desde el celular, sin menú, filtros ni botones, con el texto de los renglones a 12 pt y ningún texto por debajo de 10.5 pt. Cada hoja DEBE (MUST) llevar el encabezado y el aviso de confidencialidad; las firmas van una sola vez, en la última. Ningún renglón se parte entre 2 hojas. "Imprimir" DEBE (MUST) abrir el diálogo del navegador sin JavaScript en línea (ADR-0029).

#### Scenario: Cada hoja lleva el encabezado y el aviso (HU-04)

- **GIVEN** un reporte que ocupa 2 o más hojas
- **WHEN** lo guardo como PDF
- **THEN** cada hoja lleva una vez el encabezado y una vez el aviso
- **AND** las firmas salen una sola vez, en la última hoja, también si quedan solas en ella
```

`specs/inventario/spec.md` (solo lo que cambia; los 4 *Scenarios* van igual que hoy):

```markdown
## MODIFIED Requirements

### Requirement: Menú de Movimientos según el permiso

El menú DEBE (MUST) mostrar "Historial" y "Reporte" con `inventario.view_movimiento` y el desplegable "Registrar" solo con `inventario.add_movimiento`, sin JavaScript en línea. La barra DEBE (MUST) quedar colapsada por debajo de 1200 px y caber en una línea desde ahí; un nombre de usuario largo DEBE (MUST) usar el espacio libre y recortarse solo si no cabe. A 390 px, cada entrada del menú abierto DEBE (MUST) medir al menos 44 px.

<!-- Aquí van los 4 escenarios que ya tiene, sin cambios. Se agregan: -->

#### Scenario: La entrada "Reporte" (TK-09)

- **WHEN** "operador.demo" o "consulta.demo" abre una pantalla
- **THEN** el menú muestra "Reporte"
- **AND** un usuario sin grupo no la ve

#### Scenario: El nombre usa el espacio libre (TK-09)

- **GIVEN** la fuente DejaVu Sans y la sesión de "operador.demo"
- **WHEN** la ventana mide 1400 px
- **THEN** el nombre se ve completo
- **AND** con un nombre de 40 caracteres, la barra sigue en una línea a 1200 px
```

### 0.3 Pendientes que retoma este ticket

Vienen de la sección TK-09 de [`pendientes.md`](pendientes.md).

| Pendiente | Qué hace este ticket |
|---|---|
| 1. `SinCacheMixin`, `HtmxLoginMixin` y un test de `no-store` | **Se atiende:** la vista usa los 2, y `test_views_sin_cache.py` suma la pantalla (sección 3.5) |
| 2. Las 2 leyendas, vistas en la pantalla: en el renglón y en el encabezado, una sin la otra y las 2 | **Se atiende:** 5 tests de vista (sección 3.3). La vista **no** pasa `hoy` al selector (decisión 2) |
| 3. El recorte del nombre del usuario en el menú | **Se atiende de otra forma:** sin ancho fijo, el nombre usa el espacio libre (decisión 9), con 9 casos e2e |

### 0.4 Las 5 preguntas de la revisión de esta guía

| Pregunta | Respuesta | Cómo se comprueba |
|---|---|---|
| ¿El botón necesita un ADR? | **Sí, ADR-0029.** ADR-0002 dice que toda interactividad nueva va con HTMX, y ADR-0028 solo exceptúa el conteo | `test_el_boton_imprimir_sin_javascript_en_linea` |
| ¿Cómo se prueba lo que va en cada hoja? | Se genera el **PDF de verdad** y se lee con pypdf (solo para pruebas) | `test_cada_hoja_lleva_el_encabezado_y_el_aviso` |
| ¿La tabla se ve en una hoja de 725 px útiles? | Sí, con **`d-print-table`**. Solo con `d-md-table` (desde 768 px) no se vería | `test_la_hoja_usa_la_tabla_y_no_muestra_los_controles` |
| ¿Y si las firmas quedan solas en la última hoja? | También lleva encabezado y aviso, porque las firmas son **un renglón de la tabla** | El mismo test del PDF, que exige haber pasado por ese caso |
| ¿"Reporte" cabe en el menú a 1200 px? | Sí, con DejaVu Sans. Con el ancho fijo de antes se salía unos 21 px | `test_el_menu_cabe_en_una_linea` |

### 0.5 Trampas

| Trampa | Qué pasa | Cómo se evita |
|---|---|---|
| Mostrar la tabla solo con `d-md-table` | La hoja carta mide 725 px útiles: se imprimiría vacía | `d-none d-md-table d-print-table` en la tabla, y `d-md-none d-print-none` en las tarjetas |
| Repetir el encabezado con `position: fixed` | Tapa renglones, y no todos los navegadores lo repiten | El encabezado va en `<thead>` y el aviso en `<tfoot>`: los navegadores los repiten |
| Poner las firmas después de la tabla | Si caen en una hoja nueva, esa hoja no lleva encabezado ni aviso | Las firmas son el último renglón de la tabla |
| Probar la impresión solo con `emulate_media` | No hay hojas: no se ve si algo se repite | El PDF, leído con pypdf |
| Ignorar un filtro inválido, como el historial | Alguien imprime y firma "Todas las entidades" creyendo que es María | Un filtro inválido da el aviso y ningún reporte |
| Formulario sin `novalidate` | Con un año inválido, HTMX no hace la petición ni avisa: se quedan el reporte anterior y su botón | `novalidate`, como en Existencias, y un e2e con 1999 y con el año vacío |
| Completar el mes si solo llega el año | Sale un mes que nadie pidió | Se usa el mes anterior solo si faltan **los 2** |
| `pagina.evaluate("a; window.print = () => ...")` en Playwright | Si el resultado es una función, Playwright la ejecuta: cuenta una impresión de más | Envuélvelo: `"() => { ... }"` |
| Buscar el texto "Imprimir" o una cifra sin decir dónde | La tabla y las tarjetas están las 2 en el HTML | Los tests buscan por `data-test`, dentro de la tabla o de las tarjetas |
| `style="..."` u `onclick` en una plantilla | La CSP lo bloquea y el e2e falla | Clases de Bootstrap, `impresion.css` e `impresion.js` |

### 0.6 Decisiones de diseño

1. **Una sola vista, `TemplateView`.** El reporte no se pagina. Con HTMX responde solo el reporte; sin HTMX, la página completa.
2. **La vista no pasa `hoy` al selector:** usa la fecha real. Los tests usan meses que ya terminaron (septiembre a noviembre de 2026), así que no dependen del día. Las fechas fijas ya se prueban en el selector (TK-08). Solo `mes_anterior(hoy)` recibe la fecha en sus tests.
3. **Los filtros se llaman `anio`, `mes` y `entidad`,** como en las demás pantallas. En la API, el tercero es `entidad_id`.
4. **Un filtro inválido no se ignora:** sale el aviso en rojo y no hay reporte ni botón. Lo que se firma debe ser lo que se pidió.
5. **Sin `anio` ni `mes`, abre el mes anterior** (HU-04), que es el del corte. Si llega solo uno, falta el otro.
6. **El motivo se muestra con su descripción,** como en el historial: "Consumo / administración", no `CONSUMO`. HU-04 nombra los motivos por su clave.
7. **Todo lo impreso va en una sola tabla:** encabezado en `<thead>`, aviso en `<tfoot>` y firmas en el último renglón.
8. **Un mes sin datos también se puede imprimir:** dice "No hay saldo ni movimientos registrados en el mes." La hoja firmada también prueba eso. Dice "registrados" porque, en un mes anterior al uso del sistema, pudo haber medicamentos que nadie registró.
9. **El nombre del usuario en el menú no tiene ancho fijo.** Ocupa el espacio libre y se recorta solo si no cabe. Con DejaVu Sans y "Reporte" en el menú, a 1200 px caben 139 px: "Jorge Salinas Pérez" pide 152 y se recorta un poco. Desde 1400 px caben 319.
10. **La entrada del menú dice "Reporte"** y la ven los 2 grupos (`view_movimiento`).
11. **pypdf 7.2.0, solo para pruebas.** Lee el texto de cada hoja del PDF. Es la última versión estable y es Python puro.
12. **Los nombres de los meses salen de `conteos_extras`** (punto 19), para no tenerlos 2 veces.
13. **El año va de 2020 a 2100, como en la API.** Los 2 números se repiten en `reportes/forms.py`: importar de `api` pondría a la pantalla a depender de la API.
14. **El aviso de un conteo sin cerrar no va aquí:** es de TK-11.
15. **Si la petición de un filtro falla** (sin red o error del servidor), queda el reporte anterior, sin aviso, como en las demás pantallas con filtros. El encabezado dice siempre el mes que de verdad se ve, también en la hoja.
16. **El Hogar se lee con `hogar()`,** en `apps/entidades/selectors.py`, porque TK-11 también lo necesita. Los motivos solo los usa esta vista.
17. **El texto de los renglones mide 12 pt** (antes, 9), a petición del usuario tras imprimir una hoja. Los textos chicos (motivo, leyenda del renglón, "Generado el" y aviso) miden 10.5 pt, el mínimo de la hoja, y septiembre de todas las Entidades ocupa 2 hojas en lugar de 1. `test_la_hoja_no_corta_columnas` no cambió: pasa hasta 13 pt y falla con 14. Su límite: llena 2 columnas con cantidades muy largas. Con las 6 columnas llenas a la vez, la hoja a 12 pt aguanta 99999.75 y se corta con 999999.75, un caso que no se espera en un hogar de 20 residentes. `test_cada_hoja_lleva_el_encabezado_y_el_aviso` tampoco cambió: a 12 pt va de 5 hojas a 2, y 3 veces deja las firmas solas en la última.

### 0.7 Cómo funciona una petición (lee esto antes de programar)

```
GET /reportes/mensual/?mes=9&anio=2026&entidad=101
   │
   ├─ SinCacheMixin: no-store en la pantalla y en la redirección al login
   ├─ ¿sin sesión?   → login, y después vuelve aquí (con HTMX, HX-Redirect)
   ├─ ¿sin view_movimiento? → 403
   ├─ ¿faltan mes y anio? → el mes anterior
   ├─ FiltroReporteForm: ¿algo inválido? → aviso, sin reporte
   ├─ reporte_mensual(anio, mes, entidad_id)                    (punto 13)
   │      └─ ¿el mes aún no comienza? → MesNoComienza → aviso, sin reporte
   └─ ¿HTMX? → _reporte.html   ·   si no → mensual.html, que incluye _reporte.html
```

---

## 1. Archivos que vas a crear o modificar

| Archivo | Qué |
|---|---|
| `app/apps/reportes/forms.py` | **Nuevo.** Los filtros y `mes_anterior` |
| `app/apps/reportes/templatetags/__init__.py`, `reportes_extras.py` | **Nuevos.** 3 filtros de formato |
| `app/apps/reportes/views.py`, `urls.py` | **Nuevos.** La vista y su ruta |
| `app/apps/entidades/selectors.py` | **Nuevo.** `hogar()`, también para TK-11 |
| `app/apps/reportes/templates/reportes/` | **Nuevos:** `mensual.html` (página), `_reporte.html` (lo que cambia HTMX), `_encabezado.html` y `_leyendas.html` |
| `app/templates/impresion/` | **Nuevos,** para TK-11 también: `_encabezado.html`, `_confidencial.html` y `_firmas.html` |
| `app/static/css/impresion.css`, `app/static/js/impresion.js` | **Nuevos.** La hoja y el botón (punto 14) |
| `app/static/css/app.css` | Filtros de 44 px y el nombre del usuario en el menú |
| `app/templates/base.html` | La entrada "Reporte" |
| `app/config/urls.py` | 1 línea |
| `app/requirements-dev.txt` | `pypdf==7.2.0` |
| `app/apps/entidades/tests/test_selectors.py` | **Nuevo.** El test de `hogar()` |
| `app/apps/reportes/tests/` | **Nuevos:** `test_formularios.py`, `test_templatetags.py` y `test_views_mensual.py` |
| `app/e2e/test_reporte.py` | **Nuevo** |
| `app/apps/inventario/tests/test_views_sin_cache.py` | 1 pantalla más |
| `app/apps/inventario/tests/test_integracion.py` | Escenario 13 |
| `docs/tickets/integracion.md` | Escenario 13 |

**Puntos de integración:**

| Capa | Qué aporta o usa |
|---|---|
| Base de datos | Nada nuevo. Lee lo mismo que TK-08, más el Hogar y los motivos |
| Backend | Usa `reporte_mensual` (punto 13). No cambia |
| Frontend | La pantalla y la impresión (punto 14). Usa los *mixins* (16) y los filtros del conteo (19) |

**No cambian:** `selectors.py` y `exceptions.py` de `reportes`, `apps/api`, `openapi.yaml`, `services.py`, `conftest.py`, `pruebas.py`, `docker-compose.yml` ni las migraciones. Si falla un test que ya existía, el error está en el código nuevo.

### 1.1 Archivos compartidos: con quién choca cada uno

| Archivo | Quién más lo toca | Qué hace TK-09 |
|---|---|---|
| `templates/base.html` | HB-08, TK-03, TK-04 y TK-07 | Agrega una entrada, después de "Conteos" |
| `static/css/app.css` | TK-03, TK-04 y TK-07 | Agrega un bloque y reemplaza la regla de `.nombre-usuario` |
| `config/urls.py` | Todos | Agrega 1 línea |
| `apps/entidades/selectors.py` | Después, TK-11, que solo lo usa | Lo crea |
| `test_views_sin_cache.py` | TK-04 y TK-07; después TK-11 | Agrega 1 pantalla a sus 4 listas |
| `test_integracion.py` | TK-03 a TK-08 y TK-10 | Agrega el escenario 13 |
| `templates/impresion/`, `impresion.css`, `impresion.js` | Después, TK-11 | Los crea |
| `readme.md`, `CLAUDE.md`, `pendientes.md`, `integracion.md` y los transcripts | Todos | Al cerrar, en el commit de este ticket |

---

## 2. Tareas paso a paso

El orden es el de `implementar-ticket`: primero los tests, en rojo, y después el código.

> Tabla de avance: paso 0 ☑ · paso 1 ☑ · paso 2 ☑ · paso 3 ☑ · paso 4 ☑ · paso 5 ☑.

### Paso 0. Tests en rojo (≈ 30 min)

1. **Comprueba** los requisitos de la sección 0.2.
2. **Agrega pypdf** a `app/requirements-dev.txt`, entre `playwright` y `pytest`, y reconstruye la imagen:

```
pypdf==7.2.0
```

```bash
docker compose up -d --build                 # después, instala otra vez la fuente (sección 0.2)
docker compose exec web pip show pypdf       # Version: 7.2.0
```

3. **Escribe los tests de la sección 3,** en sus 7 archivos. Desde aquí quedan congelados: ningún paso posterior los toca.
4. **Míralos fallar,** cada archivo por separado:

```bash
dtest apps/reportes/tests/test_formularios.py -q        # 1 error: No module named 'apps.reportes.forms'
dtest apps/reportes/tests/test_templatetags.py -q       # 1 error: No module named 'apps.reportes.templatetags'
dtest apps/reportes/tests/test_views_mensual.py -q      # 1 error: cannot import name 'views'
dtest apps/entidades/tests/test_selectors.py -q         # 1 error: No module named 'apps.entidades.selectors'
dtest apps/inventario/tests/test_views_sin_cache.py -q  # 3 failed, 29 passed
dtest apps/inventario/tests/test_integracion.py -q      # 1 failed, 12 passed
e2e e2e/test_reporte.py                                 # 20 failed, 2 passed
```

Así avanza con cada paso (comprobado en una copia limpia, antes de agregar los 2 tests del tamaño del texto y el de los títulos, que aquí ya se suman):

| Archivo | Paso 0 | Paso 1 | Paso 2 | Paso 3 | Paso 4 |
|---|---|---|---|---|---|
| `test_formularios.py` | Error | **23 pasan** | 23 | 23 | 23 |
| `test_templatetags.py` | Error | **5 pasan** | 5 | 5 | 5 |
| `test_views_mensual.py` | Error | Error | 56 pasan, 3 fallan | Igual | **59 pasan** |
| `test_selectors.py` de `entidades` | Error | Error | **1 pasa** | 1 | 1 |
| `test_views_sin_cache.py` | 29 pasan, 3 fallan | Igual | **32 pasan** | 32 | 32 |
| `test_integracion.py` | 12 pasan, 1 falla | Igual | **13 pasan** | 13 | 13 |
| `e2e/test_reporte.py` | 2 pasan, 20 fallan | Igual | 5 pasan, 17 fallan | 14 pasan, 8 fallan | **22 pasan** |

Los 2 e2e que pasan desde el inicio son de regresión: el menú colapsado a 390 px y el nombre normal a 1400 px ya cabían. Los 3 de `test_views_mensual.py` que fallan hasta el paso 4 buscan la entrada "Reporte" del menú.

### Paso 1. Los filtros y el formato (≈ 20 min)

1. Crea `app/apps/reportes/forms.py`:

```python
"""Filtros del reporte mensual, por GET (TK-09, HU-04).

Validan solo el formato. Que el mes ya haya comenzado lo decide el selector (MesNoComienza).
"""

from datetime import date

from django import forms
from django.utils import timezone

from apps.conteos.templatetags.conteos_extras import MESES
from apps.entidades.models import Entidad
from apps.inventario.forms import EntidadChoiceField, entidades_ordenadas

# Los de GET /api/v1/reportes/mensual (openapi.yaml)
ANIO_MINIMO, ANIO_MAXIMO = 2020, 2100
MENSAJE_ANIO = f"Escribe un año de {ANIO_MINIMO} a {ANIO_MAXIMO}."
MENSAJE_MES = "Elige un mes de la lista."
MENSAJE_ENTIDAD = "Esa entidad no existe."


def mes_anterior(hoy: date | None = None) -> tuple[int, int]:
    """(año, mes) del mes anterior al de hoy: el del corte, con el que abre la pantalla.

    Ejemplo: mes_anterior(date(2027, 1, 15)) -> (2026, 12). Sin hoy, la fecha actual en la hora
    del hogar, como reporte_mensual.
    """
    if hoy is None:
        hoy = timezone.localdate(timezone=timezone.get_default_timezone())
    return (hoy.year - 1, 12) if hoy.month == 1 else (hoy.year, hoy.month - 1)


class FiltroReporteForm(forms.Form):
    mes = forms.TypedChoiceField(
        label="Mes",
        coerce=int,
        choices=[(numero, nombre.capitalize()) for numero, nombre in enumerate(MESES, start=1)],
        widget=forms.Select(attrs={"class": "form-select"}),
        error_messages={"required": MENSAJE_MES, "invalid_choice": MENSAJE_MES},
    )
    anio = forms.IntegerField(
        label="Año",
        min_value=ANIO_MINIMO,
        max_value=ANIO_MAXIMO,
        widget=forms.NumberInput(attrs={"class": "form-control", "inputmode": "numeric"}),
        error_messages={
            clave: MENSAJE_ANIO for clave in ("required", "invalid", "min_value", "max_value")
        },
    )
    entidad = EntidadChoiceField(
        label="Residente u Hogar",
        queryset=Entidad.objects.none(),
        required=False,
        empty_label="Todas las entidades",
        widget=forms.Select(attrs={"class": "form-select"}),
        error_messages={"invalid_choice": MENSAJE_ENTIDAD},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # También los egresados y fallecidos: pudieron tener Movimientos en el mes (HU-04)
        self.fields["entidad"].queryset = entidades_ordenadas()
```

2. Crea `app/apps/reportes/templatetags/__init__.py`, vacío, y `reportes_extras.py`:

```python
"""Filtros de plantilla del reporte mensual (TK-09). Solo dan formato."""

from django import template

from apps.conteos.templatetags.conteos_extras import MESES

register = template.Library()


@register.filter
def mes_y_anio(fecha) -> str:
    """ "septiembre de 2026", sin depender del idioma activo."""
    return f"{MESES[fecha.month - 1]} de {fecha.year}"


@register.filter
def con_estado(entidad) -> str:
    """El nombre y, si el Residente ya no está, su estado: "María ... (egresado)". Sin Entidad,
    "Todas las entidades"."""
    if entidad is None:
        return "Todas las entidades"
    if entidad.activa:
        return str(entidad)
    return f"{entidad} ({entidad.residente.get_estado_display().lower()})"


@register.filter
def por_descripcion(bajas_por_motivo, motivos) -> list[tuple]:
    """Los motivos de un renglón con su descripción: {"MERMA": 2} -> [("Merma", 2)]."""
    return [(motivos[clave], total) for clave, total in bajas_por_motivo.items()]
```

3. Reinicia `web`, para que Django encuentre la carpeta nueva: `docker compose restart web`.

### Paso 2. La vista y las plantillas (≈ 60 min)

1. Crea `app/apps/entidades/selectors.py`:

```python
"""Lecturas de las Entidades que usan varias pantallas (solo leen)."""

from .models import Entidad


def hogar() -> Entidad:
    """El Hogar: existe siempre y es uno solo (lo crea una migración, HB-06)."""
    return Entidad.objects.get(tipo=Entidad.Tipo.HOGAR)
```

   Y `app/apps/reportes/views.py`:

```python
"""Pantalla del reporte mensual (TK-09, HU-04). Solo lee: las cifras son las de
reporte_mensual (punto de integración 13), las mismas de GET /api/v1/reportes/mensual."""

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import TemplateView

from apps.entidades.selectors import hogar
from apps.inventario.models import MotivoBaja
from apps.vistas import HtmxLoginMixin, SinCacheMixin

from .exceptions import MesNoComienza
from .forms import FiltroReporteForm, mes_anterior
from .selectors import reporte_mensual


class ReporteMensualView(
    SinCacheMixin, HtmxLoginMixin, LoginRequiredMixin, PermissionRequiredMixin, TemplateView
):
    """El reporte de un mes: la página completa o, por HTMX, solo el reporte.

    Sin anio ni mes en la URL abre el mes anterior, el del corte. Un filtro inválido no se
    ignora, como en el historial: se avisa y no hay reporte, para que nadie imprima y firme uno
    distinto del que pidió.
    """

    permission_required = "inventario.view_movimiento"  # lo tienen los 2 grupos

    def get_template_names(self):
        return ["reportes/_reporte.html"] if self.es_fragmento() else ["reportes/mensual.html"]

    def datos_del_filtro(self):
        datos = self.request.GET.copy()
        if "anio" not in datos and "mes" not in datos:
            datos["anio"], datos["mes"] = mes_anterior()
        return datos

    def get_context_data(self, **kwargs):
        form = FiltroReporteForm(self.datos_del_filtro())
        contexto = super().get_context_data(form=form, **kwargs)
        if not form.is_valid():
            return contexto
        entidad = form.cleaned_data["entidad"]  # el formulario ya comprobó que existe
        try:
            reporte = reporte_mensual(
                anio=form.cleaned_data["anio"],
                mes=form.cleaned_data["mes"],
                entidad_id=entidad.pk if entidad else None,
            )
        except MesNoComienza as error:
            form.add_error(error.campo, error.mensaje)
            return contexto
        return contexto | {
            "reporte": reporte,
            "entidad": entidad,
            "hogar": hogar(),
            # bajas_por_motivo trae las claves; la pantalla dice la descripción, como el historial
            "motivos": dict(MotivoBaja.objects.values_list("clave", "descripcion")),
        }
```

2. Crea `app/apps/reportes/urls.py`:

```python
"""Rutas del reporte mensual (TK-09). La app se incluye en la raíz del proyecto."""

from django.urls import path

from .views import ReporteMensualView

app_name = "reportes"
urlpatterns = [
    path("reportes/mensual/", ReporteMensualView.as_view(), name="mensual"),
]
```

3. En `app/config/urls.py`, después de la línea de `apps.conteos.urls`:

```python
    path("", include("apps.reportes.urls")),
```

4. Crea las 3 piezas que reutilizará TK-11, en `app/templates/impresion/`.

`_encabezado.html`:

```html
{% load conteos_extras %}
{# Encabezado de una hoja impresa (punto de integración 14; lo reutiliza TK-11). Recibe hogar, #}
{# titulo, subtitulo y generado_en #}
<div class="fw-semibold text-break">{{ hogar }}</div>
<div class="h5 mb-1" data-test="titulo">{{ titulo }}</div>
<div class="text-break" data-test="subtitulo">{{ subtitulo }}</div>
<div class="small text-body-secondary text-break" data-test="generado">
  Generado el {{ generado_en|fecha_hora_larga }} por {{ user.get_full_name|default:user.username }}
</div>
```

`_confidencial.html`:

```html
{# Aviso de cada hoja impresa (punto de integración 14; lo reutiliza TK-11) #}
<div class="small text-center" data-test="confidencial">
  Documento confidencial: contiene datos personales y de salud (LFPDPPP)
</div>
```

`_firmas.html`:

```html
{# Espacios para firmar (punto de integración 14; lo reutiliza TK-11) #}
<div class="firmas" data-test="firmas">
  <div class="firma">Elaboró (nombre y firma)</div>
  <div class="firma">Dirección (nombre y firma)</div>
</div>
```

5. Crea las 4 plantillas del reporte, en `app/apps/reportes/templates/reportes/`.

`_encabezado.html`:

```html
{% load conteos_extras reportes_extras %}
{# El encabezado del reporte: en pantalla, una vez; impreso, en cada hoja #}
{% with periodo=reporte.desde|mes_y_anio nombre=entidad|con_estado %}
  {% include "impresion/_encabezado.html" with titulo="Reporte mensual · "|add:periodo subtitulo=nombre generado_en=reporte.generado_en %}
{% endwith %}
{% if reporte.en_curso %}
  <div data-test="en-curso">
    <strong>Saldo a la fecha:</strong> el mes no ha terminado. Cifras al {{ reporte.generado_en|fecha_hora_larga }}.
  </div>
{% endif %}
{% if reporte.incluye_correcciones %}
  <div data-test="encabezado-incluye">
    <strong>Incluye correcciones:</strong> las cifras ya las toman en cuenta.
  </div>
{% endif %}
{% if reporte.correcciones_posteriores %}
  <div data-test="encabezado-posteriores">
    <strong>Corregido en un mes posterior:</strong> las cifras son las de antes de esa corrección.
  </div>
{% endif %}
```

`_leyendas.html`:

```html
{# Las leyendas de un renglón r: en la tabla y en las tarjetas #}
{% if r.incluye_correcciones %}
  <span class="badge text-bg-warning text-wrap" data-test="incluye">Incluye correcciones</span>
{% endif %}
{% if r.correcciones_posteriores %}
  <span class="badge text-bg-secondary text-wrap" data-test="posteriores">Corregido en un mes posterior</span>
{% endif %}
```

`_reporte.html`:

```html
{% load inventario_extras reportes_extras %}
{# Lo que reemplaza HTMX al cambiar un filtro (también lo incluye la página completa): los #}
{# errores, o el reporte con su botón "Imprimir" #}
{% if form.errors %}
  <div class="alert alert-danger" role="alert" data-test="errores">
    {% for campo in form %}
      {% for error in campo.errors %}<div data-test="error-{{ campo.name }}">{{ error }}</div>{% endfor %}
    {% endfor %}
  </div>
{% else %}
  <div class="d-print-none d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
    <div data-test="encabezado-pantalla">{% include "reportes/_encabezado.html" %}</div>
    <button type="button" class="btn btn-primary" id="imprimir" data-imprimir>Imprimir</button>
  </div>
  {# Una sola tabla: los navegadores repiten su thead y su tfoot en cada hoja. Por eso el #}
  {# encabezado va en thead, el aviso en tfoot y las firmas en el último renglón #}
  <table class="table table-sm align-middle tabla-impresa d-none d-md-table d-print-table"
         data-test="tabla">
    <thead>
      <tr class="d-none d-print-table-row">
        <td colspan="7" data-test="encabezado-impreso">{% include "reportes/_encabezado.html" %}</td>
      </tr>
      <tr>
        <th scope="col">Medicamento</th>
        <th scope="col" class="text-end">Saldo inicial</th>
        <th scope="col" class="text-end">Entradas</th>
        <th scope="col" class="text-end">Recibidas</th>
        <th scope="col" class="text-end">Enviadas</th>
        <th scope="col" class="text-end">Bajas</th>
        <th scope="col" class="text-end">Saldo final</th>
      </tr>
    </thead>
    {% for e in reporte.entidades %}
      <tbody data-test="entidad" data-entidad="{{ e.entidad.pk }}">
        <tr class="fila-entidad">
          <th colspan="7" scope="rowgroup">{{ e.entidad|con_estado }}</th>
        </tr>
        {% for r in e.medicamentos %}
          <tr data-test="renglon" data-medicamento="{{ r.medicamento.pk }}">
            <td class="text-break">
              {{ r.medicamento }} <span class="text-body-secondary">{{ r.medicamento.presentacion }}</span>
              {% include "reportes/_leyendas.html" %}
            </td>
            <td class="text-end" data-test="inicial">{{ r.saldo_inicial|dosis }}</td>
            <td class="text-end" data-test="entradas">{{ r.entradas|dosis }}</td>
            <td class="text-end" data-test="recibidas">{{ r.transferencias_recibidas|dosis }}</td>
            <td class="text-end" data-test="enviadas">{{ r.transferencias_enviadas|dosis }}</td>
            <td class="text-end">
              <span data-test="bajas">{{ r.bajas|dosis }}</span>
              {% for motivo, total in r.bajas_por_motivo|por_descripcion:motivos %}
                <div class="small" data-test="motivo">{{ motivo }}: {{ total|dosis }}</div>
              {% endfor %}
            </td>
            <td class="text-end fw-semibold" data-test="final">{{ r.saldo_final|dosis }}</td>
          </tr>
        {% endfor %}
      </tbody>
    {% empty %}
      <tbody>
        <tr>
          <td colspan="7" data-test="sin-datos">No hay saldo ni movimientos registrados en el mes.</td>
        </tr>
      </tbody>
    {% endfor %}
    <tbody>
      <tr class="d-none d-print-table-row">
        <td colspan="7">{% include "impresion/_firmas.html" %}</td>
      </tr>
    </tbody>
    <tfoot>
      <tr class="d-none d-print-table-row">
        <td colspan="7">{% include "impresion/_confidencial.html" %}</td>
      </tr>
    </tfoot>
  </table>
  {# Celular (menos de 768 px): una tarjeta por Medicamento. Al imprimir se usa la tabla #}
  <div class="d-md-none d-print-none" data-test="tarjetas">
    {% for e in reporte.entidades %}
      <h2 class="h6 text-break">{{ e.entidad|con_estado }}</h2>
      <ul class="list-group mb-3"
          data-test="entidad"
          data-entidad="{{ e.entidad.pk }}">
        {% for r in e.medicamentos %}
          <li class="list-group-item"
              data-test="renglon"
              data-medicamento="{{ r.medicamento.pk }}">
            <div class="text-break">
              <span class="fw-semibold">{{ r.medicamento }}</span> {{ r.medicamento.presentacion }}
              {% include "reportes/_leyendas.html" %}
            </div>
            <dl class="row row-cols-2 g-0 small mb-0">
              <dt class="col fw-normal">Saldo inicial</dt>
              <dd class="col text-end mb-0" data-test="inicial">
                {{ r.saldo_inicial|dosis }}
              </dd>
              <dt class="col fw-normal">Entradas</dt>
              <dd class="col text-end mb-0" data-test="entradas">
                {{ r.entradas|dosis }}
              </dd>
              <dt class="col fw-normal">Recibidas</dt>
              <dd class="col text-end mb-0" data-test="recibidas">
                {{ r.transferencias_recibidas|dosis }}
              </dd>
              <dt class="col fw-normal">Enviadas</dt>
              <dd class="col text-end mb-0" data-test="enviadas">
                {{ r.transferencias_enviadas|dosis }}
              </dd>
              <dt class="col fw-normal">Bajas</dt>
              <dd class="col text-end mb-0">
                <span data-test="bajas">{{ r.bajas|dosis }}</span>
                {% for motivo, total in r.bajas_por_motivo|por_descripcion:motivos %}
                  <div data-test="motivo">{{ motivo }}: {{ total|dosis }}</div>
                {% endfor %}
              </dd>
              <dt class="col">Saldo final</dt>
              <dd class="col text-end fw-semibold mb-0" data-test="final">
                {{ r.saldo_final|dosis }}
              </dd>
            </dl>
          </li>
        {% endfor %}
      </ul>
    {% empty %}
      <p data-test="sin-datos">No hay saldo ni movimientos registrados en el mes.</p>
    {% endfor %}
  </div>
{% endif %}
```

`mensual.html`:

```html
{% extends "base.html" %}
{% load static %}
{% block title %}Reporte mensual{% endblock %}
{% block extra_head %}
  <link rel="stylesheet" href="{% static 'css/impresion.css' %}">
{% endblock %}
{% block content %}
  <h1 class="h3 mb-3 d-print-none">Reporte mensual</h1>
  {# Al cambiar un filtro, HTMX pide solo el reporte y pone los filtros en la URL; sin #}
  {# JavaScript, el botón de noscript envía el formulario y llega la página completa. #}
  {# novalidate: el servidor avisa de un año inválido; HTMX no debe frenar la petición #}
  <form id="filtro-reporte"
        method="get"
        action="{% url 'reportes:mensual' %}"
        class="row g-2 align-items-end mb-3 d-print-none"
        hx-get="{% url 'reportes:mensual' %}"
        hx-target="#reporte"
        hx-push-url="true"
        hx-sync="this:replace"
        hx-trigger="change, submit"
        novalidate>
    <div class="col-6 col-md-3">
      <label for="{{ form.mes.id_for_label }}" class="form-label">{{ form.mes.label }}</label>
      {{ form.mes }}
    </div>
    <div class="col-6 col-md-2">
      <label for="{{ form.anio.id_for_label }}" class="form-label">{{ form.anio.label }}</label>
      {{ form.anio }}
    </div>
    <div class="col-12 col-md-5">
      <label for="{{ form.entidad.id_for_label }}" class="form-label">{{ form.entidad.label }}</label>
      {{ form.entidad }}
    </div>
    <noscript>
      <div class="col-12 col-md-2">
        <button type="submit" class="btn btn-primary w-100">Ver</button>
      </div>
    </noscript>
  </form>
  <div id="reporte" aria-live="polite">{% include "reportes/_reporte.html" %}</div>
{% endblock %}
{% block scripts %}
  <script src="{% static 'js/impresion.js' %}" defer></script>
{% endblock %}
```

6. Reinicia `web`, porque no nota solo los archivos nuevos: `docker compose restart web`. Después abre `https://localhost/reportes/mensual/?anio=2026&mes=9`. Ya se ven las cifras. La hoja impresa aún no sale bien: falta el paso 3.

### Paso 3. La hoja impresa y el botón (≈ 30 min)

1. Crea `app/static/css/impresion.css`:

```css
/* Hoja impresa (TK-09; punto de integración 14, lo reutiliza TK-11): tamaño carta, en vertical.
   Solo la cargan las pantallas que se imprimen. */
@page {
  size: letter portrait;
  margin: 12mm;
}

.firmas {
  display: flex;
  gap: 2rem;
  padding-top: 4rem;
}

.firma {
  flex: 1;
  padding-top: 0.25rem;
  border-top: 1px solid #000;
  text-align: center;
}

@media print {
  .navbar,
  #aviso-conexion,
  main > .alert {
    display: none !important;
  }

  main.container {
    max-width: none;
    padding: 0;
  }

  .tabla-impresa {
    font-size: 12pt;
  }

  /* El encabezado y el aviso se repiten en cada hoja; ninguno se parte, ni los renglones. */
  .tabla-impresa thead {
    display: table-header-group;
    break-inside: avoid;
  }

  .tabla-impresa tfoot {
    display: table-footer-group;
    break-inside: avoid;
  }

  .tabla-impresa tr {
    break-inside: avoid;
  }

  /* El nombre de la Entidad no se queda solo al final de una hoja. */
  .tabla-impresa .fila-entidad {
    break-after: avoid;
  }

  /* Los navegadores no imprimen el color de fondo: la leyenda se distingue por su borde. Mide
     10.5 pt, el mínimo de la hoja: el 0.75em de Bootstrap daría 9 pt. */
  .badge {
    border: 1px solid #000;
    font-size: 0.875em;
    background: none !important;
    color: #000 !important;
  }
}
```

2. Crea `app/static/js/impresion.js`:

```js
// Botón "Imprimir" (TK-09; punto de integración 14): abre el diálogo del navegador. Escucha en
// document para que sirva también con lo que reemplaza HTMX. Sin JavaScript en línea (ADR-0029).
document.addEventListener("click", function (evento) {
  if (evento.target.closest("[data-imprimir]")) {
    window.print();
  }
});
```

3. Publica los archivos nuevos: `dj collectstatic --noinput`.
4. Abre el reporte, pulsa "Imprimir" y mira la vista previa.

### Paso 4. El menú (≈ 20 min)

1. En `app/templates/base.html`, justo antes de `{% block menu %}{% endblock %}`:

```html
              {# Reporte mensual (TK-09): lo ven los 2 grupos #}
              {% if perms.inventario.view_movimiento %}
                <li class="nav-item">
                  <a class="nav-link" href="{% url 'reportes:mensual' %}">Reporte</a>
                </li>
              {% endif %}
```

2. En `app/static/css/app.css`, **reemplaza** el último bloque (el comentario "Un nombre de usuario largo se recorta…" y la regla `.navbar .nombre-usuario`) por:

```css
/* Reporte mensual (TK-09): los filtros e "Imprimir", de al menos 44 px de alto para el dedo. */
#filtro-reporte .form-control,
#filtro-reporte .form-select,
#filtro-reporte .btn,
#imprimir {
  min-height: 44px;
}

/* El nombre del usuario ocupa solo el espacio libre de la barra, en cualquier ancho y con
   cualquier fuente; si no cabe, se recorta con puntos suspensivos (text-truncate en base.html).
   Antes tenía un ancho fijo de 10rem, que con la entrada "Reporte" ya no cabía a 1200 px con
   DejaVu Sans, la fuente del CI, y que recortaba también donde sobraba espacio (TK-09;
   pendiente de TK-07). El nombre completo queda en el texto de la página y en su title. */
.navbar .navbar-collapse,
.navbar .navbar-collapse form,
.navbar .nombre-usuario {
  min-width: 0;
}
```

3. `docker compose restart web`, `dj collectstatic --noinput` y mira el menú a 390, 1200 y 1400 px.

### Paso 5. Verde, verificación y documentos (≈ 40 min)

1. Toda la sección 5.
2. **La revisión a mano** que pide HU-04: el reporte en un celular real y una hoja impresa, en blanco y negro. Anota el resultado en el PR.
3. Actualiza los documentos:

| Documento | Qué cambia |
|---|---|
| readme, sección 6, Ticket 9 | Los criterios y la definición de hecho, marcados, y un párrafo **Avance** |
| readme, sección 6, plan | El avance en puntos, y que HU-04 está completa |
| `CLAUDE.md`, "Estado del repositorio" | La pantalla del reporte, la impresión (punto 14), pypdf y ADR-0029 |
| `docs/tickets/integracion.md` | La "Ampliación de TK-09" (texto abajo) y el número de escenarios (13) |
| `docs/tickets/pendientes.md` | La sección TK-09, vacía, y lo que deje este ticket |
| Esta guía | La nota de cierre al inicio y las casillas de la sección 6 |
| `05-historias-usuario.md` y `06-tickets-trabajo.md` | Los anexos, regenerados, y el transcript |

   Texto para `integracion.md`, después de la "Ampliación de TK-08":

   > **Ampliación de TK-09 (del formulario al reporte):** la pantalla del reporte agregó el escenario 13 (readme, sección 6, prueba de integración), `test_lo_registrado_en_los_formularios_sale_en_el_reporte`. `operador.demo` registra en los formularios una entrada de 7.5 Eutirox para Carmen y una baja de 2 por rotura, y corrige la baja. `consulta.demo` lo ve en el reporte del mes real: 33 + 9.5 − 2 = 40.5, con "Incluye correcciones". El saldo final es la Existencia, y `v_conciliacion_existencia` queda vacía. El código está en la [guía de TK-09](TK-09-pantalla-reporte.md), sección 3.6.

4. En el PR: la salida de la sección 5, la revisión a mano y el aviso del punto 14 a TK-11.
5. Cierra con `/openspec-verify-change` y `/openspec-archive-change`.

---

## 3. Tests requeridos

El rojo esperado está en el paso 0.

**Qué criterio cubre cada test:**

| Criterio de HU-04 | Test |
|---|---|
| Septiembre de una residente | `test_septiembre_de_una_residente` |
| La corrección se ve en el reporte | `test_incluye_correcciones` |
| Una baja corregida también se marca | `test_una_baja_corregida` |
| Corregido en un mes posterior | `test_corregido_en_un_mes_posterior` y 2 más, con las 2 leyendas |
| Todas las entidades, con las pérdidas | `test_septiembre_de_todas_con_las_perdidas` |
| Transferencia y rotura de octubre | `test_octubre_de_todas_con_transferencia_y_rotura` |
| Mes en curso | `test_el_mes_en_curso`, `test_un_mes_cerrado_no_lleva_la_marca` |
| Mes que aún no comienza | `test_un_mes_que_aun_no_comienza` |
| Abre el mes anterior | `test_abre_el_mes_anterior_de_todas_las_entidades`, `test_el_mes_anterior` |
| Residentes que ya no están | `test_un_residente_que_ya_no_esta_lleva_su_estado` |
| Imprimir el reporte | `test_imprimir`, `test_la_hoja_usa_la_tabla_y_no_muestra_los_controles`, `test_cada_hoja_lleva_el_encabezado_y_el_aviso` |
| Ningún renglón se parte | `test_ningun_renglon_se_parte_entre_2_hojas` |
| Imprimir desde el celular | `test_la_hoja_usa_la_tabla_y_no_muestra_los_controles`, en el caso `celular` |
| Cabe en carta sin cortar columnas | `test_la_hoja_no_corta_columnas` |
| En el celular, sin desplazamiento horizontal | `test_el_reporte_en_el_celular` |
| Sin sesión | `test_sin_sesion_va_al_login_y_vuelve_al_reporte` |
| La API devuelve lo mismo | `test_da_lo_mismo_que_la_api` |
| Permisos de los 2 grupos | `test_la_ven_los_2_grupos`, `test_sin_grupo_responde_403`, `test_el_menu_no_muestra_el_reporte_sin_permiso` |
| Un año inválido, en el navegador | `test_un_anio_invalido_avisa_y_quita_el_reporte` |

### 3.1 `apps/reportes/tests/test_formularios.py` (nuevo)

```python
"""Filtros del reporte mensual (TK-09): el mes por omisión y los errores de cada campo.

Rojo esperado: ModuleNotFoundError (No module named 'apps.reportes.forms') al recolectar.
"""

from datetime import UTC, date, datetime

import pytest
from django.utils import timezone

from apps.reportes.forms import FiltroReporteForm, mes_anterior

pytestmark = pytest.mark.django_db

ANIO = "Escribe un año de 2020 a 2100."
MES = "Elige un mes de la lista."
ENTIDAD = "Esa entidad no existe."


@pytest.mark.parametrize(
    ("hoy", "esperado"),
    [
        (date(2026, 12, 3), (2026, 11)),
        (date(2027, 1, 1), (2026, 12)),  # cambia de año
        (date(2027, 1, 31), (2026, 12)),
        (date(2026, 3, 31), (2026, 2)),  # febrero no tiene día 31
        (date(2026, 2, 1), (2026, 1)),
    ],
)
def test_el_mes_anterior(hoy, esperado):
    assert mes_anterior(hoy) == esperado


@pytest.mark.parametrize(
    ("ahora", "esperado"),
    [
        # 05:59 UTC del 1 de enero son las 23:59 del 31 de diciembre en el hogar
        (datetime(2027, 1, 1, 5, 59, tzinfo=UTC), (2026, 11)),
        (datetime(2027, 1, 1, 6, 0, tzinfo=UTC), (2026, 12)),
    ],
)
def test_el_mes_anterior_se_mide_en_la_hora_del_hogar(monkeypatch, ahora, esperado):
    monkeypatch.setattr(timezone, "now", lambda: ahora)
    with timezone.override("UTC"):  # la zona activa no cambia el resultado
        assert mes_anterior() == esperado


def test_un_filtro_valido(datos_demo):
    form = FiltroReporteForm({"mes": "9", "anio": "2026", "entidad": "101"})
    assert form.is_valid(), form.errors
    assert (form.cleaned_data["mes"], form.cleaned_data["anio"]) == (9, 2026)
    assert form.cleaned_data["entidad"].pk == 101


def test_sin_entidad_son_todas(datos_demo):
    form = FiltroReporteForm({"mes": "9", "anio": "2026", "entidad": ""})
    assert form.is_valid(), form.errors
    assert form.cleaned_data["entidad"] is None


def test_los_limites_del_anio(datos_demo):
    for anio in ("2020", "2100"):
        assert FiltroReporteForm({"mes": "1", "anio": anio}).is_valid()


@pytest.mark.parametrize(
    ("campo", "valor", "mensaje"),
    [
        ("mes", "", MES),
        ("mes", "0", MES),
        ("mes", "13", MES),
        ("mes", "abc", MES),
        ("anio", "", ANIO),
        ("anio", "2019", ANIO),
        ("anio", "2101", ANIO),
        ("anio", "abc", ANIO),
        ("anio", "2026.5", ANIO),
        ("entidad", "999", ENTIDAD),
        ("entidad", "abc", ENTIDAD),
        ("entidad", "99999999999999999999", ENTIDAD),  # no cabe en un bigint
    ],
)
def test_un_valor_invalido_da_su_mensaje(datos_demo, campo, valor, mensaje):
    form = FiltroReporteForm({"mes": "9", "anio": "2026"} | {campo: valor})
    assert form.errors == {campo: [mensaje]}


def test_las_opciones_de_la_entidad(datos_demo):
    from apps.entidades.models import Residente

    Residente.objects.filter(pk=102).update(estado="EGRESADO", fecha_baja=date(2026, 11, 1))
    opciones = [texto for _, texto in FiltroReporteForm().fields["entidad"].choices]
    assert opciones[0] == "Todas las entidades"
    assert any(texto.endswith("(egresado)") for texto in opciones), opciones
    # El Hogar primero y después los Residentes: con el mock, 4 Entidades
    assert len(opciones) == 5
```

### 3.2 `apps/reportes/tests/test_templatetags.py` (nuevo)

```python
"""Filtros de plantilla del reporte mensual (TK-09).

Rojo esperado: ModuleNotFoundError (No module named 'apps.reportes.templatetags').
"""

from datetime import date
from decimal import Decimal

import pytest
from django.utils import translation

from apps.entidades.models import Entidad, Residente
from apps.reportes.templatetags.reportes_extras import con_estado, mes_y_anio, por_descripcion

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("fecha", "texto"),
    [
        (date(2026, 1, 1), "enero de 2026"),
        (date(2026, 9, 1), "septiembre de 2026"),
        (date(2027, 12, 31), "diciembre de 2027"),
    ],
)
def test_mes_y_anio(fecha, texto):
    with translation.override("en"):  # no depende del idioma activo
        assert mes_y_anio(fecha) == texto


def test_con_estado(demo):
    assert con_estado(None) == "Todas las entidades"
    assert con_estado(demo.hogar) == demo.hogar.nombre
    assert con_estado(demo.maria) == "María Guadalupe Hernández López"
    for estado, texto in (("EGRESADO", "egresado"), ("FALLECIDO", "fallecido")):
        Residente.objects.filter(pk=101).update(estado=estado, fecha_baja=date(2026, 11, 1))
        maria = Entidad.objects.get(pk=101)
        assert con_estado(maria) == f"María Guadalupe Hernández López ({texto})"


def test_por_descripcion():
    motivos = {"MERMA": "Merma", "CONSUMO": "Consumo / administración"}
    bajas = {"CONSUMO": Decimal("2"), "MERMA": Decimal("1.5")}
    assert por_descripcion(bajas, motivos) == [
        ("Consumo / administración", Decimal("2")),
        ("Merma", Decimal("1.5")),
    ]
    assert por_descripcion({}, motivos) == []
```

### 3.3 `apps/reportes/tests/test_views_mensual.py` (nuevo)

```python
"""Pantalla del reporte mensual (TK-09, HU-04), por HTTP, con el mock y como app_user.

La vista usa la fecha real: no pasa hoy al selector. Los meses del mock (septiembre y octubre de
2026) ya terminaron, así que sus cifras no dependen del día en que corre la suite; las fechas
fijas se prueban en el selector (TK-08). El historial con fecha se arma con registrar(), de
test_selectors.py, que también deja la Existencia al día.

La tabla y las tarjetas están las 2 en el HTML (una se ve en escritorio, la otra en el celular):
cada cifra se comprueba en las 2.

Rojo esperado: ImportError al cargar el archivo (cannot import name 'views' from 'apps.reportes').
"""

import re
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise

import pytest
from django.db import connection
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Usuario
from apps.conteos.templatetags.conteos_extras import fecha_hora_larga
from apps.conteos.tests.test_views_lista import arbol, buscar, texto_de
from apps.entidades.models import Residente
from apps.inventario import services
from apps.reportes import views
from apps.reportes.forms import mes_anterior
from apps.reportes.tests.test_selectors import hora, registrar
from pruebas import ejecutar_sql

pytestmark = [pytest.mark.django_db, pytest.mark.http]

MARIA, JOSE, CARMEN = 101, 102, 103
CIFRAS = ("inicial", "entradas", "recibidas", "enviadas", "bajas", "final")
TITULOS = ("Saldo inicial", "Entradas", "Recibidas", "Enviadas", "Bajas", "Saldo final")
INCLUYE, POSTERIORES = "Incluye correcciones", "Corregido en un mes posterior"


# ---------------------------------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def consulta(client, como_app_user):
    """consulta.demo (Solo lectura) con sesión, y la base como app_user."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client


@pytest.fixture(autouse=True)
def todo_cuadra_al_terminar(datos_demo):
    yield
    assert ejecutar_sql("SELECT * FROM v_conciliacion_existencia", rol="app_owner") == []


def pedir(cliente, anio=None, mes=None, entidad=None, **cabeceras):
    filtros = {"anio": anio, "mes": mes, "entidad": entidad}
    filtros = {nombre: valor for nombre, valor in filtros.items() if valor is not None}
    return cliente.get(reverse("reportes:mensual"), filtros, headers=cabeceras)


def uno(nodo, **atributos):
    (encontrado,) = buscar(nodo, **atributos)
    return encontrado


def partes(respuesta):
    """La tabla y las tarjetas."""
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    return uno(raiz, data_test="tabla"), uno(raiz, data_test="tarjetas")


def renglones(parte):
    """{(id de la Entidad, id del Medicamento): nodo del renglón}, en el orden de la página."""
    return {
        (int(e["attrs"]["data-entidad"]), int(r["attrs"]["data-medicamento"])): r
        for e in buscar(parte, data_test="entidad")
        for r in buscar(e, data_test="renglon")
    }


def cifras(renglon):
    return tuple(texto_de(uno(renglon, data_test=nombre)) for nombre in CIFRAS)


def motivos(renglon):
    return [texto_de(nodo) for nodo in buscar(renglon, data_test="motivo")]


def leyendas(renglon):
    return [
        texto_de(nodo)
        for nombre in ("incluye", "posteriores")
        for nodo in buscar(renglon, data_test=nombre)
    ]


def del_encabezado(respuesta):
    """Las leyendas del encabezado, iguales en la pantalla y en la hoja impresa."""
    raiz = arbol(respuesta)
    por_lugar = []
    for lugar in ("encabezado-pantalla", "encabezado-impreso"):
        texto = texto_de(uno(raiz, data_test=lugar))
        por_lugar.append([leyenda for leyenda in (INCLUYE, POSTERIORES) if leyenda in texto])
    assert por_lugar[0] == por_lugar[1]
    return por_lugar[0]


def comprobar(respuesta, entidad_id, medicamento, esperado, *, por=(), con=()):
    """Las cifras, los motivos y las leyendas de un renglón, en la tabla y en las tarjetas."""
    for parte in partes(respuesta):
        renglon = renglones(parte)[entidad_id, medicamento.pk]
        assert cifras(renglon) == tuple(str(numero) for numero in esperado)
        assert motivos(renglon) == list(por)
        assert leyendas(renglon) == list(con)


# ---------------------------------------------------------------------------------------------
# Quién la ve
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("usuario", ["consulta.demo", "operador.demo"])
def test_la_ven_los_2_grupos(client, como_app_user, usuario):
    client.force_login(Usuario.objects.get(username=usuario))
    assert pedir(client, 2026, 9).status_code == 200
    # Y su entrada en el menú
    menu = arbol(client.get("/existencias/"))
    assert "Reporte" in [texto_de(a) for a in buscar(menu, "a", href="/reportes/mensual/")]


def test_sin_grupo_responde_403(client, como_app_user):
    ejecutar_sql(
        "DELETE FROM usuario_groups WHERE usuario_id = "
        "(SELECT id FROM usuario WHERE username = 'consulta.demo')",
        rol="app_owner",
    )
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    assert pedir(client, 2026, 9).status_code == 403


def test_el_menu_no_muestra_el_reporte_sin_permiso(como_app_user):
    def barra(usuario):
        peticion = RequestFactory().get("/")
        peticion.user = usuario
        return render_to_string("base.html", request=peticion)

    sin_grupo = Usuario.objects.create_user("prueba.sin.grupo", password="Prueba-sin-grupo-2026")
    enlace = f'href="{reverse("reportes:mensual")}"'
    assert enlace in barra(como_app_user.operador)  # control
    assert enlace not in barra(sin_grupo)


def test_sin_sesion_va_al_login_y_vuelve_al_reporte(client, como_app_user):
    respuesta = pedir(client, 2026, 9, MARIA)
    assert respuesta.status_code == 302
    respuesta = client.post(
        respuesta["Location"], {"username": "consulta.demo", "password": "DemoLectura2026!"}
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == "/reportes/mensual/?anio=2026&mes=9&entidad=101"


def test_sin_sesion_por_htmx_redirige_la_pagina_entera(client, como_app_user):
    respuesta = pedir(client, 2026, 9, **{"HX-Request": "true"})
    assert respuesta["HX-Redirect"].startswith("/accounts/login/?next=/reportes/mensual/")


def test_es_de_solo_lectura(consulta):
    assert consulta.post(reverse("reportes:mensual")).status_code == 405


# ---------------------------------------------------------------------------------------------
# Las cifras de HU-04
# ---------------------------------------------------------------------------------------------


def test_septiembre_de_una_residente(consulta, como_app_user):
    med = como_app_user.med
    respuesta = pedir(consulta, 2026, 9, MARIA)
    consumo = "Consumo / administración"
    comprobar(respuesta, MARIA, med["Atorvastatina"], (0, 30, 0, 0, 29, 1), por=[f"{consumo}: 29"])
    comprobar(respuesta, MARIA, med["Metformina"], (0, 60, 0, 0, 58, 2), por=[f"{consumo}: 58"])
    for parte in partes(respuesta):
        assert {entidad for entidad, _ in renglones(parte)} == {MARIA}
    assert del_encabezado(respuesta) == []


def test_septiembre_de_todas_con_las_perdidas(consulta, como_app_user):
    med, hogar = como_app_user.med, como_app_user.hogar.pk
    respuesta = pedir(consulta, 2026, 9)
    for parte in partes(respuesta):
        orden = [int(e["attrs"]["data-entidad"]) for e in buscar(parte, data_test="entidad")]
        assert orden == [hogar, MARIA, JOSE, CARMEN]
    comprobar(respuesta, hogar, med["Aspirina Protect"], (0, 60, 0, 0, 2, 58), por=["Merma: 2"])
    comprobar(respuesta, hogar, med["Tempra"], (0, 24, 0, 0, 24, 0), por=["Caducidad: 24"])
    comprobar(respuesta, hogar, med["Paracetamol"], (0, 100, 0, 20, 0, 80))
    comprobar(
        respuesta,
        CARMEN,
        med["Paracetamol"],
        (0, 0, 20, 0, 6, 14),
        por=["Consumo / administración: 6"],
    )


def test_octubre_de_todas_con_transferencia_y_rotura(consulta, como_app_user):
    med, hogar = como_app_user.med, como_app_user.hogar.pk
    respuesta = pedir(consulta, 2026, 10)
    comprobar(respuesta, hogar, med["Losartán"], (30, 0, 0, 10, 0, 20))
    comprobar(respuesta, JOSE, med["Losartán"], (0, 0, 10, 0, 0, 10))
    comprobar(respuesta, hogar, med["Omeprazol"], (60, 0, 0, 0, 1, 59), por=["Rotura: 1"])
    for parte in partes(respuesta):
        assert (hogar, med["Tempra"].pk) not in renglones(parte)


@pytest.mark.parametrize("entidad", [None, MARIA], ids=["todas", "una"])
@pytest.mark.parametrize("mes", [9, 10])
def test_da_lo_mismo_que_la_api(consulta, como_app_user, mes, entidad):
    parametros = {"anio": 2026, "mes": mes} | ({"entidad_id": entidad} if entidad else {})
    datos = consulta.get("/api/v1/reportes/mensual", parametros).json()
    de_la_api = {
        (e["entidad"]["id"], r["medicamento"]["id"]): tuple(
            Decimal(str(r[campo]))
            for campo in (
                "saldo_inicial",
                "entradas",
                "transferencias_recibidas",
                "transferencias_enviadas",
                "bajas",
                "saldo_final",
            )
        )
        for e in datos["entidades"]
        for r in e["medicamentos"]
    }
    for parte in partes(pedir(consulta, 2026, mes, entidad)):
        de_la_pantalla = {
            clave: tuple(Decimal(numero) for numero in cifras(renglon))
            for clave, renglon in renglones(parte).items()
        }
        assert list(de_la_pantalla.items()) == list(de_la_api.items())  # y en el mismo orden


def test_las_dosis_sin_ceros_de_mas(consulta, como_app_user):
    demo = como_app_user
    registrar("BAJA", demo.med["Eutirox"], Decimal("0.5"), hora(2026, 11, 3), origen=demo.carmen,
              motivo="MERMA")  # fmt: skip
    respuesta = pedir(consulta, 2026, 11, CARMEN)
    comprobar(
        respuesta, CARMEN, demo.med["Eutirox"], (33, 0, 0, 0, "0.5", "32.5"), por=["Merma: 0.5"]
    )


def elementos(nodo):
    """Los hijos directos que son elementos, sin el texto suelto."""
    return [hijo for hijo in nodo["hijos"] if isinstance(hijo, dict)]


def titulos_por_cifra(pares):
    """{cifra: títulos de las celdas que la llevan}: en la celda misma o en algo de adentro."""
    return {
        nombre: [
            titulo
            for titulo, celda in pares
            if celda["attrs"].get("data-test") == nombre or buscar(celda, data_test=nombre)
        ]
        for nombre in CIFRAS
    }


def test_cada_titulo_corresponde_a_su_cifra(consulta):
    # Los demás tests buscan cada cifra por su data-test: no ven un título puesto en otra columna
    esperado = {nombre: [titulo] for nombre, titulo in zip(CIFRAS, TITULOS, strict=True)}
    tabla, tarjetas = partes(pedir(consulta, 2026, 9))
    assert renglones(tabla)  # control
    assert list(renglones(tabla)) == list(renglones(tarjetas))
    # En la tabla, el título es el de la columna de la celda
    thead = uno(tabla, tag="thead")
    (fila,) = [tr for tr in buscar(thead, "tr") if buscar(tr, "th", scope="col")]
    columnas = buscar(fila, "th", scope="col")
    assert columnas == elementos(fila)  # la fila no lleva otras celdas, que moverían las columnas
    titulos = [texto_de(columna) for columna in columnas]
    assert titulos == ["Medicamento", *TITULOS]
    for clave, renglon in renglones(tabla).items():
        pares = list(zip(titulos, elementos(renglon), strict=True))
        assert titulos_por_cifra(pares) == esperado, clave
    # En las tarjetas, es el dt que va justo antes del dd
    for clave, renglon in renglones(tarjetas).items():
        pares = [
            (texto_de(dt), dd)
            for dt, dd in pairwise(elementos(uno(renglon, tag="dl")))
            if (dt["tag"], dd["tag"]) == ("dt", "dd")
        ]
        assert [titulo for titulo, _ in pares] == list(TITULOS), clave
        assert titulos_por_cifra(pares) == esperado, clave


@pytest.mark.parametrize("entidad", [None, MARIA], ids=["todas", "una"])
def test_un_mes_sin_nada(consulta, entidad):
    respuesta = pedir(consulta, 2026, 1, entidad)
    for parte in partes(respuesta):
        texto = texto_de(uno(parte, data_test="sin-datos"))
        assert texto == "No hay saldo ni movimientos registrados en el mes."
    # También se puede imprimir y firmar
    assert len(buscar(arbol(respuesta), "button", id="imprimir")) == 1
    assert len(buscar(arbol(respuesta), data_test="firmas")) == 1


@pytest.mark.parametrize("estado", ["EGRESADO", "FALLECIDO"])
def test_un_residente_que_ya_no_esta_lleva_su_estado(consulta, estado):
    ejecutar_sql(
        "UPDATE residente SET estado = %s, fecha_baja = '2026-11-01' WHERE entidad_id = 101",
        [estado],
        rol="app_owner",
    )
    texto = f"María Guadalupe Hernández López ({estado.lower()})"
    for parte in partes(pedir(consulta, 2026, 9)):
        assert texto in texto_de(parte)
    # Elegida en el filtro, también en el encabezado
    raiz = arbol(pedir(consulta, 2026, 9, MARIA))
    assert [texto_de(n) for n in buscar(raiz, data_test="subtitulo")] == [texto, texto]


# ---------------------------------------------------------------------------------------------
# Las leyendas de correcciones: en el renglón y en el encabezado, una sin la otra y las 2
# ---------------------------------------------------------------------------------------------


def test_incluye_correcciones(consulta, como_app_user):
    med = como_app_user.med
    respuesta = pedir(consulta, 2026, 10, MARIA)
    comprobar(
        respuesta,
        MARIA,
        med["Metformina"],
        (2, 660, 0, 0, 600, 62),
        por=["Corrección de un movimiento: 600"],
        con=[INCLUYE],
    )
    comprobar(respuesta, MARIA, med["Atorvastatina"], (1, 0, 0, 0, 0, 1))
    assert del_encabezado(respuesta) == [INCLUYE]


def test_una_baja_corregida(consulta, como_app_user):
    demo, eutirox = como_app_user, como_app_user.med["Eutirox"]
    cuando = hora(2026, 11, 10)
    baja = registrar("BAJA", eutirox, 5, cuando, origen=demo.carmen, motivo="CONSUMO")
    registrar("ENTRADA", eutirox, 5, cuando, destino=demo.carmen, corrige=baja)
    respuesta = pedir(consulta, 2026, 11, CARMEN)
    comprobar(
        respuesta,
        CARMEN,
        eutirox,
        (33, 5, 0, 0, 5, 33),
        por=["Consumo / administración: 5"],
        con=[INCLUYE],
    )


def entrada_de_octubre(demo):
    """El id de la entrada de 30 Eutirox de Carmen del 3 de octubre, del mock."""
    ((pk,),) = ejecutar_sql(
        "SELECT id FROM movimiento WHERE tipo = 'ENTRADA' AND entidad_destino_id = %s "
        "AND medicamento_id = %s AND fecha_hora >= '2026-10-01'",
        [demo.carmen.pk, demo.med["Eutirox"].pk],
    )
    return pk


def test_corregido_en_un_mes_posterior(consulta, como_app_user):
    demo, eutirox = como_app_user, como_app_user.med["Eutirox"]
    registrar(
        "BAJA",
        eutirox,
        30,
        hora(2026, 11, 10),
        origen=demo.carmen,
        motivo="CORRECCION",
        corrige=entrada_de_octubre(demo),
    )
    octubre = pedir(consulta, 2026, 10, CARMEN)
    comprobar(octubre, CARMEN, eutirox, (3, 30, 0, 0, 0, 33), con=[POSTERIORES])
    assert del_encabezado(octubre) == [POSTERIORES]
    noviembre = pedir(consulta, 2026, 11, CARMEN)
    comprobar(
        noviembre,
        CARMEN,
        eutirox,
        (33, 0, 0, 0, 30, 3),
        por=["Corrección de un movimiento: 30"],
        con=[INCLUYE],
    )
    assert del_encabezado(noviembre) == [INCLUYE]


def test_las_2_leyendas_en_un_renglon(consulta, como_app_user):
    # Metformina de María en octubre (22 y 23), y el 24, corregido en noviembre
    demo, metformina = como_app_user, como_app_user.med["Metformina"]
    ((cantidad,),) = ejecutar_sql("SELECT cantidad FROM movimiento WHERE id = 24")
    registrar(
        "BAJA",
        metformina,
        cantidad,
        hora(2026, 11, 10),
        origen=demo.maria,
        motivo="CORRECCION",
        corrige=24,
    )
    respuesta = pedir(consulta, 2026, 10, MARIA)
    comprobar(
        respuesta,
        MARIA,
        metformina,
        (2, 660, 0, 0, 600, 62),
        por=["Corrección de un movimiento: 600"],
        con=[INCLUYE, POSTERIORES],
    )
    assert del_encabezado(respuesta) == [INCLUYE, POSTERIORES]


def test_las_2_leyendas_en_renglones_distintos(consulta, como_app_user):
    # Cada leyenda sale por su lado: María lleva una, y Carmen, la otra
    demo = como_app_user
    registrar(
        "BAJA",
        demo.med["Eutirox"],
        30,
        hora(2026, 11, 10),
        origen=demo.carmen,
        motivo="CORRECCION",
        corrige=entrada_de_octubre(demo),
    )
    respuesta = pedir(consulta, 2026, 10)
    for parte in partes(respuesta):
        por_renglon = {c: leyendas(r) for c, r in renglones(parte).items() if leyendas(r)}
        assert por_renglon == {
            (MARIA, demo.med["Metformina"].pk): [INCLUYE],
            (CARMEN, demo.med["Eutirox"].pk): [POSTERIORES],
        }
    assert del_encabezado(respuesta) == [INCLUYE, POSTERIORES]


# ---------------------------------------------------------------------------------------------
# El mes: por omisión, en curso y futuro
# ---------------------------------------------------------------------------------------------


def elegido(raiz, nombre):
    (opcion,) = [o for o in buscar(uno(raiz, name=nombre), "option") if "selected" in o["attrs"]]
    return opcion["attrs"]["value"]


def test_abre_el_mes_anterior_de_todas_las_entidades(consulta, monkeypatch):
    monkeypatch.setattr(views, "mes_anterior", lambda: (2026, 9))
    respuesta = pedir(consulta)
    raiz = arbol(respuesta)
    titulos = {texto_de(n) for n in buscar(raiz, data_test="titulo")}
    assert titulos == {"Reporte mensual · septiembre de 2026"}
    assert {texto_de(n) for n in buscar(raiz, data_test="subtitulo")} == {"Todas las entidades"}
    # Los filtros dicen lo mismo que el reporte
    assert (elegido(raiz, "mes"), uno(raiz, name="anio")["attrs"]["value"]) == ("9", "2026")
    assert elegido(raiz, "entidad") == ""


def test_sin_mes_usa_el_anterior_al_de_hoy(consulta):
    antes = mes_anterior()
    raiz = arbol(pedir(consulta))
    assert antes == mes_anterior(), "cambió el mes durante el test: repítelo"
    assert (uno(raiz, name="anio")["attrs"]["value"], elegido(raiz, "mes")) == tuple(
        str(numero) for numero in antes
    )


def test_con_solo_la_entidad_abre_el_mes_anterior(consulta, monkeypatch):
    monkeypatch.setattr(views, "mes_anterior", lambda: (2026, 9))
    for parte in partes(pedir(consulta, entidad=MARIA)):
        assert {entidad for entidad, _ in renglones(parte)} == {MARIA}


def test_el_mes_en_curso(consulta):
    antes = timezone.now()
    hoy = timezone.localdate()
    raiz = arbol(pedir(consulta, hoy.year, hoy.month))
    despues = timezone.now()
    marcas = [texto_de(n) for n in buscar(raiz, data_test="en-curso")]
    assert len(marcas) == 2  # en la pantalla y en la hoja impresa
    posibles = {fecha_hora_larga(antes), fecha_hora_larga(despues)}
    for marca in marcas:
        assert marca.startswith("Saldo a la fecha:")
        assert any(texto in marca for texto in posibles), marca


def test_un_mes_cerrado_no_lleva_la_marca(consulta):
    ayer = timezone.localdate().replace(day=1) - timedelta(days=1)
    respuesta = pedir(consulta, ayer.year, ayer.month)
    assert respuesta.status_code == 200
    assert buscar(arbol(respuesta), data_test="tabla")  # control
    assert "Saldo a la fecha" not in respuesta.content.decode()


# ---------------------------------------------------------------------------------------------
# Filtros inválidos: el aviso y ningún reporte
# ---------------------------------------------------------------------------------------------

ANIO, MES = "Escribe un año de 2020 a 2100.", "Elige un mes de la lista."
INVALIDOS = [
    ({"anio": 2026, "mes": 13}, "error-mes", MES),
    ({"anio": 2026, "mes": "abc"}, "error-mes", MES),
    ({"anio": 2026}, "error-mes", MES),  # uno solo no se completa con el mes anterior
    ({"mes": 9}, "error-anio", ANIO),
    ({"anio": "", "mes": 9}, "error-anio", ANIO),
    ({"anio": 2019, "mes": 9}, "error-anio", ANIO),
    ({"anio": 2026, "mes": 9, "entidad": 999}, "error-entidad", "Esa entidad no existe."),
    ({"anio": 2026, "mes": 9, "entidad": "abc"}, "error-entidad", "Esa entidad no existe."),
]


@pytest.mark.parametrize("htmx", [False, True], ids=["pagina", "htmx"])
@pytest.mark.parametrize(("filtros", "lugar", "mensaje"), INVALIDOS)
def test_un_filtro_invalido(consulta, monkeypatch, filtros, lugar, mensaje, htmx):
    def no_se_calcula(**_):
        raise AssertionError("no debe calcular el reporte")

    monkeypatch.setattr(views, "reporte_mensual", no_se_calcula)
    respuesta = pedir(consulta, **filtros, **({"HX-Request": "true"} if htmx else {}))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    assert texto_de(uno(raiz, data_test=lugar)) == mensaje
    assert uno(raiz, data_test="errores")["attrs"]["role"] == "alert"
    # Nada que imprimir
    assert buscar(raiz, data_test="tabla") == []
    assert buscar(raiz, id="imprimir") == []


def test_los_errores_salen_juntos(consulta):
    raiz = arbol(pedir(consulta, 1999, 13, 999))
    textos = [texto_de(n) for n in uno(raiz, data_test="errores")["hijos"] if isinstance(n, dict)]
    assert textos == [MES, ANIO, "Esa entidad no existe."]


@pytest.mark.parametrize("entidad", [None, MARIA], ids=["todas", "una"])
def test_un_mes_que_aun_no_comienza(consulta, entidad):
    raiz = arbol(pedir(consulta, 2100, 1, entidad))
    assert texto_de(uno(raiz, data_test="error-mes")) == "El mes aún no comienza."
    assert buscar(raiz, data_test="tabla") == []


# ---------------------------------------------------------------------------------------------
# La página, el fragmento de HTMX y la hoja impresa
# ---------------------------------------------------------------------------------------------


def test_htmx_recibe_solo_el_reporte(consulta):
    respuesta = pedir(consulta, 2026, 9, **{"HX-Request": "true"})
    texto = respuesta.content.decode()
    assert "<html" not in texto and 'id="filtro-reporte"' not in texto
    assert buscar(arbol(respuesta), data_test="tabla")


def test_al_restaurar_el_historial_llega_la_pagina(consulta):
    respuesta = pedir(
        consulta, 2026, 9, **{"HX-Request": "true", "HX-History-Restore-Request": "true"}
    )
    assert "<html" in respuesta.content.decode()


def test_los_filtros_se_envian_por_get_y_por_htmx(consulta):
    form = uno(arbol(pedir(consulta, 2026, 9)), tag="form", id="filtro-reporte")
    atributos = form["attrs"]
    assert (atributos["method"], atributos["action"]) == ("get", "/reportes/mensual/")
    assert atributos["hx-get"] == "/reportes/mensual/"
    assert atributos["hx-target"] == "#reporte"
    assert atributos["hx-push-url"] == "true"
    assert len(buscar(form, "noscript")) == 1  # sin JavaScript, hay un botón


def test_el_encabezado(consulta, como_app_user):
    antes = timezone.now()
    raiz = arbol(pedir(consulta, 2026, 9, MARIA))
    despues = timezone.now()
    usuario = Usuario.objects.get(username="consulta.demo")
    quien = usuario.get_full_name() or usuario.username
    posibles = {f"Generado el {fecha_hora_larga(h)} por {quien}" for h in (antes, despues)}
    for lugar in ("encabezado-pantalla", "encabezado-impreso"):
        encabezado = uno(raiz, data_test=lugar)
        assert como_app_user.hogar.nombre in texto_de(encabezado)
        titulo = texto_de(uno(encabezado, data_test="titulo"))
        assert titulo == "Reporte mensual · septiembre de 2026"
        subtitulo = texto_de(uno(encabezado, data_test="subtitulo"))
        assert subtitulo == "María Guadalupe Hernández López"
        assert texto_de(uno(encabezado, data_test="generado")) in posibles


def test_sin_nombre_completo_el_encabezado_lleva_el_usuario(consulta):
    ejecutar_sql(
        "UPDATE usuario SET first_name = '', last_name = '' WHERE username = 'consulta.demo'",
        rol="app_owner",
    )
    raiz = arbol(pedir(consulta, 2026, 9))
    for nodo in buscar(raiz, data_test="generado"):
        assert texto_de(nodo).endswith("por consulta.demo")


def test_lo_que_se_repite_en_cada_hoja_va_en_thead_y_tfoot(consulta):
    tabla, _ = partes(pedir(consulta, 2026, 9))
    assert buscar(uno(tabla, tag="thead"), data_test="encabezado-impreso")
    aviso = texto_de(uno(uno(tabla, tag="tfoot"), data_test="confidencial"))
    assert aviso == "Documento confidencial: contiene datos personales y de salud (LFPDPPP)"
    # Las firmas, en el último renglón: si fueran después de la tabla, podrían quedar solas en una
    # hoja sin encabezado ni aviso
    cuerpos = buscar(tabla, "tbody")
    assert [bool(buscar(c, data_test="firmas")) for c in cuerpos] == [False] * (
        len(cuerpos) - 1
    ) + [True]


def test_el_boton_imprimir_sin_javascript_en_linea(consulta):
    respuesta = pedir(consulta, 2026, 9)
    raiz = arbol(respuesta)
    boton = uno(raiz, tag="button", id="imprimir")
    assert texto_de(boton) == "Imprimir"
    assert "data-imprimir" in boton["attrs"]
    assert boton["attrs"]["type"] == "button"
    fuentes = [s["attrs"].get("src", "") for s in buscar(raiz, "script")]
    assert any("js/impresion" in fuente for fuente in fuentes), fuentes
    hojas = [h["attrs"].get("href", "") for h in buscar(raiz, "link", rel="stylesheet")]
    assert any("css/impresion" in hoja for hoja in hojas), hojas
    # ADR-0002: nada en línea
    assert all(fuentes)
    texto = respuesta.content.decode()
    assert not re.search(r"<style|\sstyle=|\son[a-z]+=", texto)


def test_los_datos_no_se_escapan_de_la_pagina(consulta):
    # Un nombre con HTML sale como texto
    ejecutar_sql(
        "UPDATE residente SET primer_nombre = '<b>x</b>' WHERE entidad_id = 101", rol="app_owner"
    )
    texto = pedir(consulta, 2026, 9, MARIA).content.decode()
    assert "<b>x</b>" not in texto
    assert "&lt;b&gt;x&lt;/b&gt;" in texto


def test_sin_n_mas_1(consulta, como_app_user):
    demo = como_app_user
    with CaptureQueriesContext(connection) as antes:
        pedir(consulta, 2026, 11)
    nuevos = {"Cozaar", "Donepezilo", "Exelon", "Quetiapina", "Tempra"}
    for nombre in nuevos:
        registrar("ENTRADA", demo.med[nombre], 3, hora(2026, 11, 5), destino=demo.maria)
    Residente.objects.filter(pk=JOSE).update(estado="EGRESADO", fecha_baja=date(2026, 11, 1))
    with CaptureQueriesContext(connection) as despues:
        respuesta = pedir(consulta, 2026, 11)
    tabla, _ = partes(respuesta)
    assert len([c for c in renglones(tabla) if c[0] == MARIA]) == 2 + len(nuevos)  # control
    assert len(despues) == len(antes)


def test_el_reporte_sigue_a_los_movimientos(consulta, como_app_user):
    # Sin caché: un Movimiento nuevo sale en la siguiente carga
    demo = como_app_user
    hoy = timezone.localdate()
    services.registrar_entrada(
        usuario=demo.operador,
        destino=demo.carmen,
        medicamento=demo.med["Eutirox"],
        cantidad=Decimal("7.5"),
        origen_entrada="FAMILIAR",
        entregado_por="Rosa Torres",
    )
    respuesta = pedir(consulta, hoy.year, hoy.month, CARMEN)
    comprobar(respuesta, CARMEN, demo.med["Eutirox"], (33, "7.5", 0, 0, 0, "40.5"))
```

### 3.4 `e2e/test_reporte.py` (nuevo)

```python
"""Reporte mensual en Chromium: filtros en vivo, celular, hoja impresa y menú (TK-09, HU-04).

Extremo a extremo con Playwright, contra live_server y como app_user (e2e/conftest.py), igual que
test_conteos.py, del que usa pagina_operador, demo_e2e, abrir y entrar. Al terminar cada test no
puede haber errores de JavaScript ni de CSP.

Lo que se repite en cada hoja no se puede ver con emulate_media: se genera el PDF de verdad y se
lee su texto con pypdf (solo para pruebas).

Rojo esperado: 404 en /reportes/mensual/ (no hay tabla, filtros ni "Imprimir"), y en los del menú,
que falta la entrada "Reporte".
"""

import io
import re
from collections import Counter
from decimal import Decimal

import pytest
from django.contrib.auth.models import Group
from django.utils import timezone
from playwright.sync_api import expect
from pypdf import PdfReader

from apps.accounts.models import Usuario
from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario import services

from .test_conteos import abrir, controles_bajos, demo_e2e, entrar, pagina_operador  # noqa: F401

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]

SEPTIEMBRE = "/reportes/mensual/?anio=2026&mes=9"
CONFIDENCIAL = "Documento confidencial: contiene datos personales y de salud (LFPDPPP)"
RENGLON = '[data-test="tabla"] [data-test="renglon"]'
CARTA = (612, 792)  # puntos: 8.5 × 11 pulgadas, en vertical
ANCHO_UTIL = 725  # píxeles de CSS: 8.5 pulgadas menos 2 márgenes de 12 mm
NOMBRE_LARGO = ("Maximiliano Alejandro", "Fernández Villegas")  # 40 caracteres con el espacio
CONTRASENA = "Prueba-demo-reporte-2026"  # secreto-ok (inventada, solo para este test)


def tabla(pagina):
    return pagina.locator('[data-test="tabla"]')


def tarjetas(pagina):
    return pagina.locator('[data-test="tarjetas"]')


def desborda(pagina):
    """Píxeles de desplazamiento horizontal de la página."""
    return pagina.evaluate("document.documentElement.scrollWidth - window.innerWidth")


def contar_impresiones(pagina):
    """Cambia window.print por un contador: el diálogo del navegador no se puede probar."""
    pagina.evaluate(
        "() => { window.__impresas = 0; window.print = () => { window.__impresas += 1 } }"
    )


def impresas(pagina):
    return pagina.evaluate("window.__impresas")


def hojas(pagina):
    """El texto de cada hoja del PDF, sin el color de fondo, como lo imprime un navegador."""
    # Pide A4 a propósito: la hoja solo sale en carta si lo manda el @page del CSS
    contenido = pagina.pdf(format="A4", prefer_css_page_size=True, print_background=False)
    pdf = PdfReader(io.BytesIO(contenido))
    for hoja in pdf.pages:
        assert (round(hoja.mediabox.width), round(hoja.mediabox.height)) == CARTA
    return [" ".join(hoja.extract_text().split()) for hoja in pdf.pages]


def llenar_el_mes(demo, cantidad="1.5"):
    """Una entrada de cada Medicamento vigente en cada Entidad: 60 renglones en el mes real."""
    for entidad in Entidad.objects.order_by("id"):
        for medicamento in Medicamento.objects.filter(activo=True):
            services.registrar_entrada(
                usuario=demo.operador,
                destino=entidad,
                medicamento=medicamento,
                cantidad=Decimal(cantidad),
                origen_entrada="FAMILIAR",
                entregado_por="Rosa Torres",
            )


def mes_real():
    hoy = timezone.localdate()
    return f"/reportes/mensual/?anio={hoy.year}&mes={hoy.month}"


# ---------------------------------------------------------------------------------------------
# En pantalla
# ---------------------------------------------------------------------------------------------


def test_filtros_en_vivo(pagina_operador, live_server, demo_e2e):  # noqa: F811
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    pagina.evaluate("window.__sin_recarga = true")
    titulo = pagina.locator('[data-test="encabezado-pantalla"] [data-test="titulo"]')
    pagina.get_by_label("Residente u Hogar").select_option("101")
    expect(tabla(pagina).locator('[data-test="entidad"]')).to_have_count(1)
    pagina.get_by_label("Mes").select_option("10")
    expect(titulo).to_have_text("Reporte mensual · octubre de 2026")
    expect(pagina).to_have_url(re.compile(r"mes=10&anio=2026&entidad=101$"))
    expect(tabla(pagina).get_by_text("Incluye correcciones")).to_have_count(2)  # thead y renglón
    # Un mes que aún no comienza: el aviso y ningún reporte
    pagina.get_by_label("Año").fill("2100")
    pagina.get_by_label("Año").press("Tab")
    expect(pagina.locator('[data-test="error-mes"]')).to_have_text("El mes aún no comienza.")
    expect(tabla(pagina)).to_have_count(0)
    assert pagina.evaluate("window.__sin_recarga === true")  # todo, sin recargar la página
    # "Atrás" vuelve al reporte anterior, con sus filtros
    pagina.go_back()
    expect(titulo).to_have_text("Reporte mensual · octubre de 2026")
    expect(pagina.get_by_label("Año")).to_have_value("2026")


@pytest.mark.parametrize("anio", ["1999", ""], ids=["1999", "vacio"])
def test_un_anio_invalido_avisa_y_quita_el_reporte(pagina_operador, live_server, demo_e2e, anio):  # noqa: F811
    # El formulario lleva novalidate: sin él, HTMX no envía un año inválido y se quedan a la vista
    # el reporte anterior y su botón, sin ningún aviso
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    expect(pagina.locator("#imprimir")).to_be_visible()
    pagina.get_by_label("Año").fill(anio)
    pagina.get_by_label("Año").press("Tab")
    aviso = pagina.locator('[data-test="error-anio"]')
    expect(aviso).to_have_text("Escribe un año de 2020 a 2100.")
    expect(tabla(pagina)).to_have_count(0)
    expect(pagina.locator("#imprimir")).to_have_count(0)
    # Al corregir el año, vuelve el reporte
    pagina.get_by_label("Año").fill("2026")
    pagina.get_by_label("Año").press("Tab")
    expect(tabla(pagina)).to_be_visible()


def test_el_reporte_en_el_celular(pagina_operador, live_server, demo_e2e):  # noqa: F811
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 390, "height": 844})
    for ruta in (SEPTIEMBRE, "/reportes/mensual/?anio=2026&mes=10"):
        abrir(pagina, live_server, ruta)
        expect(tarjetas(pagina)).to_be_visible()
        expect(tabla(pagina)).to_be_hidden()
        assert desborda(pagina) == 0
    controles = pagina.locator("#filtro-reporte select, #filtro-reporte input, #imprimir")
    assert controles.count() == 4
    assert controles_bajos(controles) == []


# ---------------------------------------------------------------------------------------------
# La hoja impresa
# ---------------------------------------------------------------------------------------------


def test_imprimir(pagina_operador, live_server, demo_e2e):  # noqa: F811
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    contar_impresiones(pagina)
    pagina.get_by_role("button", name="Imprimir").click()
    assert impresas(pagina) == 1
    # También con el botón que llega por HTMX al cambiar un filtro
    pagina.get_by_label("Mes").select_option("10")
    expect(pagina).to_have_url(re.compile("mes=10"))
    expect(tabla(pagina)).to_contain_text("octubre de 2026")
    pagina.get_by_role("button", name="Imprimir").click()
    assert impresas(pagina) == 2


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_la_hoja_usa_la_tabla_y_no_muestra_los_controles(
    pagina_operador,  # noqa: F811
    live_server,
    demo_e2e,  # noqa: F811
    ancho,
):
    pagina = pagina_operador
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, SEPTIEMBRE)
    # Control: en pantalla, los controles se ven y lo de la hoja, no
    controles = [pagina.locator(s) for s in ("nav.navbar", "#filtro-reporte", "#imprimir")]
    de_la_hoja = [
        tabla(pagina).locator(f'[data-test="{nombre}"]')
        for nombre in ("encabezado-impreso", "confidencial", "firmas")
    ]
    for elemento in controles:
        expect(elemento).to_be_visible()
    for elemento in de_la_hoja:
        expect(elemento).to_be_hidden()
    pagina.emulate_media(media="print")
    # El ancho útil de una hoja carta: menos de 768 px, donde d-md-table no mostraría la tabla
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_be_visible()
    expect(tarjetas(pagina)).to_be_hidden()
    for elemento in controles:
        expect(elemento).to_be_hidden()
    for elemento in de_la_hoja:
        expect(elemento).to_be_visible()
    encabezado = de_la_hoja[0]
    hogar = Entidad.objects.get(tipo="HOGAR")
    for texto in (
        hogar.nombre,
        "septiembre de 2026",
        "Todas las entidades",
        "Generado el",
        "Jorge Salinas Pérez",
    ):
        expect(encabezado).to_contain_text(texto)


def test_cada_hoja_lleva_el_encabezado_y_el_aviso(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # Con 60 renglones y quitando de uno en uno, el corte entre hojas cae en todos los lugares:
    # también donde las firmas quedan solas en la última hoja
    pagina = pagina_operador
    llenar_el_mes(demo_e2e)
    nombres = [m.nombre_comercial for m in Medicamento.objects.all()]
    abrir(pagina, live_server, mes_real())
    total = pagina.locator(RENGLON).count()
    assert total == 60
    firmas_solas = 0
    for cuantos in range(total, 20, -1):
        pagina.evaluate(
            """([selector, n]) => [...document.querySelectorAll(selector)].slice(n)
                                  .forEach((renglon) => renglon.remove())""",
            [RENGLON, cuantos],
        )
        textos = hojas(pagina)
        assert [t.count("Reporte mensual ·") for t in textos] == [1] * len(textos), cuantos
        assert [t.count("Todas las entidades") for t in textos] == [1] * len(textos), cuantos
        assert [t.count("Generado el") for t in textos] == [1] * len(textos), cuantos
        assert [t.count("Saldo inicial") for t in textos] == [1] * len(textos), cuantos
        assert [t.count(CONFIDENCIAL) for t in textos] == [1] * len(textos), cuantos
        firmas = [t.count("Elaboró") for t in textos]
        assert firmas == [0] * (len(textos) - 1) + [1], cuantos
        firmas_solas += not any(nombre in textos[-1] for nombre in nombres)
        if cuantos == total:
            assert len(textos) >= 2  # control
    assert firmas_solas, "ningún corte dejó las firmas solas: cambia el número de renglones"


def test_ningun_renglon_se_parte_entre_2_hojas(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # A cada renglón se le agregan líneas numeradas: todas deben salir en la misma hoja. Con
    # renglones de distinto alto, el corte cae en lugares distintos
    pagina = pagina_operador
    llenar_el_mes(demo_e2e)
    abrir(pagina, live_server, mes_real())
    for lineas in range(3, 8):
        pagina.evaluate(
            """([selector, lineas]) => {
                document.querySelectorAll(".linea-de-prueba").forEach((linea) => linea.remove());
                document.querySelectorAll(selector).forEach((renglon, n) => {
                    for (let i = 0; i < lineas; i += 1) {
                        const linea = document.createElement("div");
                        linea.className = "linea-de-prueba";
                        linea.textContent = `renglon${n}linea${i}.`;
                        renglon.cells[0].append(linea);
                    }
                });
            }""",
            [RENGLON, lineas],
        )
        vistos = []
        for texto in hojas(pagina):
            en_la_hoja = Counter(re.findall(r"renglon(\d+)linea\d+\.", texto))
            assert set(en_la_hoja.values()) <= {lineas}, (lineas, en_la_hoja)
            vistos += en_la_hoja
        assert sorted(vistos, key=int) == [str(n) for n in range(60)]  # ninguno se pierde


def test_el_nombre_de_la_entidad_no_queda_solo_al_final_de_una_hoja(
    pagina_operador,  # noqa: F811
    live_server,
    demo_e2e,  # noqa: F811
):
    pagina = pagina_operador
    llenar_el_mes(demo_e2e)
    residentes = [str(e) for e in Entidad.objects.select_related("residente").exclude(tipo="HOGAR")]
    abrir(pagina, live_server, mes_real())
    # Quita de uno en uno los renglones del Hogar: los demás nombres pasan por el final de la hoja
    for _ in range(15):
        for texto in hojas(pagina):
            cuerpo = texto.split(CONFIDENCIAL)[0].rstrip()
            assert not any(cuerpo.endswith(nombre) for nombre in residentes), cuerpo[-80:]
        pagina.evaluate("selector => document.querySelector(selector).remove()", RENGLON)


def test_la_hoja_no_corta_columnas(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # Con las cantidades más largas que se aceptan
    pagina = pagina_operador
    llenar_el_mes(demo_e2e, cantidad="99999000.25")
    abrir(pagina, live_server, mes_real())
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_contain_text("99999000.25")
    assert desborda(pagina) <= 0
    assert tabla(pagina).evaluate("t => t.scrollWidth - t.parentElement.clientWidth") <= 0


def test_el_texto_de_la_hoja_mide_12_pt(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # getComputedStyle responde en píxeles de CSS: 12 pt son 16 px (96 px y 72 pt por pulgada)
    pagina = pagina_operador
    abrir(pagina, live_server, SEPTIEMBRE)
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_be_visible()
    tamanos = pagina.locator(f"{RENGLON} td").evaluate_all(
        "celdas => celdas.map((celda) => getComputedStyle(celda).fontSize)"
    )
    assert tamanos  # control: hay celdas que medir
    assert set(tamanos) == {"16px"}


def test_ningun_texto_de_la_hoja_mide_menos_de_10_5_pt(pagina_operador, live_server, demo_e2e):  # noqa: F811
    # 10.5 pt son 14 px. Mide cada elemento visible con texto propio: un tamaño relativo, como el
    # de una leyenda, puede quedar más chico que el de su celda
    pagina = pagina_operador
    abrir(pagina, live_server, "/reportes/mensual/?anio=2026&mes=10")
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})
    expect(tabla(pagina)).to_be_visible()
    medidos = tabla(pagina).evaluate(
        """tabla => [...tabla.querySelectorAll("*")]
            .filter((e) => e.checkVisibility({ visibilityProperty: true }))
            .map((e) => ({
                texto: [...e.childNodes]
                    .filter((n) => n.nodeType === Node.TEXT_NODE)
                    .map((n) => n.textContent.trim().replace(/\\s+/g, " "))
                    .filter(Boolean)
                    .join(" "),
                px: parseFloat(getComputedStyle(e).fontSize),
                lugar: e.closest("[data-test]").dataset.test,
                enRenglon: e.closest('[data-test="renglon"]') !== null,
            }))
            .filter((medido) => medido.texto)"""
    )
    # Controles: entre lo medido están la leyenda del renglón (no la del encabezado), un motivo de
    # baja, "Generado el" y el aviso
    lugares = {(m["lugar"], m["enRenglon"]) for m in medidos}
    assert {("incluye", True), ("motivo", True)} <= lugares
    assert {("generado", False), ("confidencial", False)} <= lugares
    textos = [m["texto"] for m in medidos]
    for esperado in ("Generado el", CONFIDENCIAL):
        assert any(esperado in texto for texto in textos), textos
    chicos = sorted({(m["px"], m["texto"]) for m in medidos if m["px"] < 14})
    assert chicos == [], f"textos de menos de 14 px (10.5 pt): {chicos}"


# ---------------------------------------------------------------------------------------------
# El menú, con la entrada "Reporte" (pendiente de TK-07)
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def pagina_nombre_largo(page, live_server, datos_demo):
    nombre, apellidos = NOMBRE_LARGO
    usuario = Usuario.objects.create_user(
        "prueba.reporte",
        password=CONTRASENA,  # secreto-ok (constante inventada)
        first_name=nombre,
        last_name=apellidos,
        is_staff=True,
    )
    usuario.groups.add(Group.objects.get(name="Lectura y escritura"))
    errores = []
    page.on("pageerror", lambda error: errores.append(str(error)))
    page.on(
        "console",
        lambda m: errores.append(m.text) if "Content Security Policy" in m.text else None,
    )
    entrar(page, live_server, "prueba.reporte", CONTRASENA)
    yield page
    assert errores == []


@pytest.mark.parametrize("ancho", [1200, 1280, 1399, 1400, 1600])
def test_el_menu_cabe_en_una_linea(pagina_nombre_largo, live_server, ancho):
    pagina = pagina_nombre_largo
    pagina.set_viewport_size({"width": ancho, "height": 900})
    abrir(pagina, live_server, "/existencias/")
    barra = pagina.locator("nav.navbar").first
    expect(barra.get_by_role("link", name="Reporte", exact=True)).to_be_visible()
    expect(barra.get_by_role("link", name="Administración", exact=True)).to_be_visible()
    assert abs(barra.bounding_box()["height"] - 56) < 1
    # Nada se sale ni se encima: "Cerrar sesión" termina dentro del contenedor, y el nombre
    # empieza después de "Administración"
    assert desborda(pagina) <= 0
    caja = barra.locator(".container").bounding_box()
    cerrar = barra.get_by_role("button", name="Cerrar sesión").bounding_box()
    assert cerrar["x"] + cerrar["width"] <= caja["x"] + caja["width"] + 0.5
    administracion = barra.get_by_role("link", name="Administración").bounding_box()
    nombre = barra.locator(".nombre-usuario").bounding_box()
    assert nombre["x"] >= administracion["x"] + administracion["width"] - 0.5
    assert nombre["width"] >= 100  # se recorta, pero se lee quién es


@pytest.mark.parametrize("ancho", [390, 768, 1199])
def test_el_nombre_largo_en_el_menu_colapsado(pagina_nombre_largo, live_server, ancho):
    pagina = pagina_nombre_largo
    pagina.set_viewport_size({"width": ancho, "height": 900})
    abrir(pagina, live_server, "/existencias/")
    pagina.locator(".navbar-toggler").click()
    expect(pagina.locator("#menu")).to_have_class(re.compile(r"(^|\s)show(\s|$)"))
    cerrar = pagina.get_by_role("button", name="Cerrar sesión")
    expect(cerrar).to_be_visible()
    assert desborda(pagina) <= 0
    nombre = pagina.locator(".nombre-usuario")
    if ancho >= 768:  # donde sobra espacio, el nombre sale completo
        assert nombre.evaluate("n => n.scrollWidth - n.clientWidth") <= 0


def test_un_nombre_normal_sale_completo_desde_1400(pagina_operador, live_server):  # noqa: F811
    pagina = pagina_operador
    pagina.set_viewport_size({"width": 1400, "height": 900})
    abrir(pagina, live_server, "/existencias/")
    nombre = pagina.locator(".nombre-usuario")
    expect(nombre).to_have_text("Jorge Salinas Pérez")
    assert nombre.evaluate("n => n.scrollWidth - n.clientWidth") <= 0
```

### 3.5 `apps/inventario/tests/test_views_sin_cache.py` (4 listas)

```diff
@@ -2,5 +2,5 @@
 
 Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
-como app_user (como_app_user). Cada una de las 12 pantallas responde con Cache-Control no-store y
+como app_user (como_app_user). Cada una de las 13 pantallas responde con Cache-Control no-store y
 Vary con HX-Request y HX-History-Restore-Request (SinCacheMixin, punto de integración 16;
 revisión acotada de TK-03, menor 4; ADR-0002 y ADR-0021), también en su redirección al login:
@@ -13,7 +13,8 @@
   escriben"): iniciar, agregar al conteo 2 y la confirmación del cierre del conteo 2. Solo
   operador.demo las abre, así que no van en DE_LOS_2_GRUPOS.
+- El reporte mensual, de TK-09. Lo ven los 2 grupos.
 Al terminar cada test, v_conciliacion_existencia queda vacía.
 
-Cuando TK-09 y TK-11 agreguen pantallas, agregan su URL a PANTALLAS (y, si también las ve
+Cuando TK-11 agregue pantallas, agrega su URL a PANTALLAS (y, si también las ve
 consulta.demo, a DE_LOS_2_GRUPOS).
 
@@ -31,4 +32,7 @@
 tests (6 casos). Los otros 9 casos de cada test y los 5 de
 test_las_pantallas_de_los_2_grupos_tampoco_para_solo_lectura siguen en verde: son de regresión.
+
+Rojo esperado (TK-09): NoReverseMatch ('reportes' is not a registered namespace) en los 3 casos
+reporte-mensual. Los otros 29 siguen en verde.
 """
 
@@ -60,4 +64,6 @@
     ("conteos:agregar", {"pk": 2}),
     ("conteos:cierre", {"pk": 2}),
+    # TK-09: el reporte mensual, que abre el mes anterior
+    ("reportes:mensual", {}),
 ]
 IDS = [
@@ -74,4 +80,5 @@
     "agregar",
     "cierre",
+    "reporte-mensual",
 ]
 
@@ -83,6 +90,14 @@
     ("conteos:detalle", {"pk": 2}),
     ("conteos:movimientos", {"pk": 2, "medicamento_id": 5}),
+    ("reportes:mensual", {}),
 ]
-IDS_DE_LOS_2_GRUPOS = ["existencias", "historial", "conteos", "conteo", "movimientos-del-periodo"]
+IDS_DE_LOS_2_GRUPOS = [
+    "existencias",
+    "historial",
+    "conteos",
+    "conteo",
+    "movimientos-del-periodo",
+    "reporte-mensual",
+]
 
 
```

### 3.6 `apps/inventario/tests/test_integracion.py` (escenario 13)

En el *docstring*, la primera línea y un párrafo al final; en las importaciones, `saldo`; y el test, al final:

```diff
@@ -1,3 +1,3 @@
-"""Integración de TK-01 a TK-08 y TK-10.
+"""Integración de TK-01 a TK-10.
 
 Escenarios de la sección 6 del readme y de integracion.md.
@@ -74,4 +74,10 @@
 test. Rojo esperado: NoReverseMatch ('reporte-mensual' is not a valid view function or pattern
 name) solo en ese test; los escenarios anteriores siguen en verde.
+
+TK-09, escenario 13 (test_lo_registrado_en_los_formularios_sale_en_el_reporte): operador.demo
+registra una entrada, una baja y su corrección desde los formularios (TK-04), y consulta.demo las
+ve en la pantalla del reporte del mes real (TK-09): el saldo final es la Existencia, con la leyenda
+"Incluye correcciones", y v_conciliacion_existencia queda vacía. Rojo esperado: NoReverseMatch
+('reportes' is not a registered namespace) solo en ese test.
 """
 
@@ -88,5 +94,5 @@
 from apps.inventario.exceptions import ExistenciaInsuficiente
 from apps.inventario.models import Movimiento
-from pruebas import ejecutar_sql
+from pruebas import ejecutar_sql, saldo
 
 pytestmark = pytest.mark.integracion
@@ -596,2 +602,53 @@
     assert len(con_saldo) == 12  # control
     # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía (punto 8)
+
+
+def test_lo_registrado_en_los_formularios_sale_en_el_reporte(cliente, como_app_user):
+    # Escenario 13: formularios (TK-04) → services.py (TK-02) → base → pantalla del reporte (TK-09)
+    demo = como_app_user
+    eutirox = demo.med["Eutirox"]
+    hoy = timezone.localdate()
+    cliente.force_login(demo.operador)
+    entrada = cliente.post(
+        reverse("inventario:entrada"),
+        {
+            "destino": demo.carmen.pk,
+            "medicamento": eutirox.pk,
+            "cantidad": "7.5",
+            "origen_entrada": "FAMILIAR",
+            "entregado_por": "Rosa Torres",
+        },
+    )
+    baja = cliente.post(
+        reverse("inventario:baja"),
+        {
+            "origen": demo.carmen.pk,
+            "medicamento": eutirox.pk,
+            "cantidad": "2",
+            "motivo_baja": demo.motivo["ROTURA"].pk,
+        },
+    )
+    assert (entrada.status_code, baja.status_code) == (302, 302)
+    registrada = Movimiento.objects.filter(tipo="BAJA").latest("pk")
+    correccion = cliente.post(reverse("inventario:correccion", args=[registrada.pk]), {"nota": ""})
+    assert correccion.status_code == 302
+
+    # consulta.demo, que no puede registrar, sí ve el reporte del mes real
+    cliente.force_login(Usuario.objects.get(username="consulta.demo"))
+    respuesta = cliente.get(
+        reverse("reportes:mensual"),
+        {"anio": hoy.year, "mes": hoy.month, "entidad": demo.carmen.pk},
+    )
+    assert respuesta.status_code == 200
+    (de_carmen,) = respuesta.context["reporte"].entidades
+    renglon = next(r for r in de_carmen.medicamentos if r.medicamento == eutirox)
+    # 33 + 7.5 + 2 (la corrección es una entrada) − 2 = 40.5
+    assert (renglon.saldo_inicial, renglon.entradas) == (Decimal("33"), Decimal("9.5"))
+    assert renglon.bajas_por_motivo == {"ROTURA": Decimal("2")}
+    html = texto(respuesta)
+    assert "Rotura: 2" in html
+    assert "Incluye correcciones" in html
+    assert "Saldo a la fecha" in html
+    # Y el saldo final es la Existencia, la misma que muestra su pantalla
+    assert renglon.saldo_final == saldo(demo.carmen, eutirox) == Decimal("40.5")
+    assert (demo.carmen.pk, "Eutirox", Decimal("40.5")) in pantalla(cliente, entidad=demo.carmen.pk)
```

### 3.7 Comprobado rompiendo el código a propósito

El 3 de diciembre se puso un error a propósito en el código, uno a la vez, y se corrieron los tests. Estos son los más importantes:

| Error puesto a propósito | Tests que fallan |
|---|---|
| Tabla sin `d-print-table` | 2 e2e |
| Tarjetas que también se imprimen | 2 e2e |
| `thead` o `tfoot` que no se repite en cada hoja | 1 e2e en cada caso |
| Firmas después de la tabla | 3 e2e |
| Firmas en `tfoot` (salen en todas las hojas) | 3 e2e |
| El nombre de la Entidad queda solo al final de una hoja | 2 e2e |
| Un renglón se parte entre 2 hojas | `test_ningun_renglon_se_parte_entre_2_hojas` |
| Hoja A4 u horizontal | 2 e2e en cada caso |
| Sin `@page` | 3 e2e |
| Títulos cruzados, solo en la tabla o solo en las tarjetas | 1 de vista en cada caso |
| Leyenda del renglón a 9 pt | 1 e2e |
| Se imprime el menú, o los filtros | 2 y 4 e2e |
| El botón no imprime después de cambiar un filtro | 1 e2e |
| Nombre del menú con el ancho fijo de antes | 5 e2e |
| Vista sin permiso | 1 de vista |
| Vista con el permiso de registrar | 51 de vista |
| Vista sin `SinCacheMixin` | 3 de vista |
| Reporte calculado aunque el filtro sea inválido | Al menos 1 de vista |
| Mes actual en lugar del anterior, o medido en UTC | Al menos 1 del formulario |
| Recibidas y enviadas al revés | Al menos 1 de vista |
| Leyendas cruzadas, o sin leyendas en la tabla o en las tarjetas | Al menos 1 de vista |
| Una consulta más por renglón | Al menos 1 de vista |
| Formulario sin `novalidate` | 2 e2e |
| "Reporte" en el menú sin pedir permiso | 1 de vista |

"Al menos 1": para ir más rápido, esas pruebas se detenían en el primer test que fallaba.

**Total:** se pusieron 64 errores y los tests descubrieron 62. Los otros 2 cambiaron el código de esta guía:
- **Renglones partidos:** ningún test lo cuidaba. Se agregó `test_ningun_renglon_se_parte_entre_2_hojas`.
- **`flex-shrink: 0` en el menú:** quitarlo no cambiaba nada. Se borró esa regla.

Los 2 últimos de la tabla se agregaron después, con la revisión de `4d6fd97`, y los 3 que siguen a "Hoja A4", con la de `4e4fb29`. No cuentan en esos 64 errores. La tabla se midió con la hoja a 9 pt; las que se repitieron a 12 pt están en la nota del inicio.

Al implementar, repite 3 de estos errores y deja el código como estaba.

### 3.8 `apps/entidades/tests/test_selectors.py` (nuevo)

Se agregó con la revisión de `e32d198` y se probó aparte: falla sin `hogar()`, pasa con ella y descubre que devuelva un Residente.

```python
"""Lecturas de las Entidades (TK-09), con el mock y como app_user.

Rojo esperado: ModuleNotFoundError (No module named 'apps.entidades.selectors') al recolectar.
"""

import pytest

from apps.entidades.selectors import hogar

pytestmark = pytest.mark.django_db


def test_hogar(como_app_user, django_assert_num_queries):
    with django_assert_num_queries(1):
        entidad = hogar()
    assert entidad == como_app_user.hogar
    assert entidad.tipo == "HOGAR"
```

---

## 4. Criterios de calidad

| Criterio | Cómo se comprueba |
|---|---|
| Las cifras son las de HU-04, en la tabla y en las tarjetas | `comprobar()`, en los tests de vista |
| La pantalla y la API dan lo mismo | `test_da_lo_mismo_que_la_api` |
| Cada hoja lleva encabezado y aviso; las firmas, solo la última | El PDF, leído con pypdf |
| Nada en línea (CSP) | `test_el_boton_imprimir_sin_javascript_en_linea` y la consola, en cada e2e |
| No se guarda en el navegador | `test_views_sin_cache.py` |
| Sin N+1 | `test_sin_n_mas_1` |
| La vista no decide reglas | Solo valida, llama al selector y traduce 1 excepción |
| Controles de 44 px y sin desplazamiento a 390 px | `test_el_reporte_en_el_celular` |
| Cobertura del 100 % de `apps/reportes`, con ramas | Comando 3 de la sección 5 |

**Criterios de revisión de código** (además de los de la sección 6 del readme, fila **Frontend**):
- ¿Un filtro inválido deja alguna forma de imprimir un reporte? No debe.
- ¿Encabezado, aviso y firmas están dentro de la tabla?
- ¿La tabla lleva `d-print-table` y las tarjetas, `d-print-none`?
- ¿`impresion.js` solo llama a `window.print()`? (ADR-0029)
- ¿Las piezas de `templates/impresion/` sirven para TK-11, sin nada propio del reporte?
- ¿`git diff` no toca tests que ya existían, salvo los 2 de las secciones 3.5 y 3.6?

---

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad del código (lo mismo que el job lint del CI)
python scripts/verificar.py

# 2. Todos los tests sin los e2e
dtest -q -m "not e2e"                        # todo en verde

# 3. Cobertura del ticket y la del CI
dtest apps/reportes -m "not lento" --cov=apps.reportes --cov-branch --cov-report=term-missing --cov-fail-under=100
dtest -m "not e2e and not lento" --cov=apps --cov-fail-under=80

# 4. Los e2e, con la fuente del CI (sección 0.2). Con otra fuente, el e2e del menú no prueba lo que debe
docker compose exec web fc-match system-ui   # DejaVuSans.ttf
e2e e2e/test_reporte.py                      # 22 en verde
make e2e                                     # todo en verde

# 5. Solo lee, y nada en línea. --untracked: los archivos nuevos aún no están en el índice
git grep --untracked -nE "services|\.(create|update|delete|bulk_create|save)\(|select_for_update|float\(" \
    -- app/apps/reportes ':!*/tests/*'
# (sin resultados)
git grep --untracked -nE "style=|onclick|hx-on|<style" -- app/apps/reportes/templates app/templates/impresion
# (sin resultados)

# 6. Lo que no debía cambiar
git diff --stat HEAD -- app/apps/api app/apps/reportes/selectors.py app/apps/reportes/exceptions.py \
    app/apps/inventario/services.py app/conftest.py app/pruebas.py docs/api
# (vacío)

# 7. Django, migraciones y specs
dj check                                     # sin errores
dj makemigrations --check --dry-run          # No changes detected
openspec validate --specs --strict           # sin errores nuevos
```

**Prueba a mano,** con el mock recién cargado, como `consulta.demo`:

| Paso | Qué debe pasar |
|---|---|
| 1. Menú → "Reporte" | Abre el mes anterior, "Todas las entidades" |
| 2. Septiembre, 2026, María | Atorvastatina 0 + 30 − 29 = 1 y Metformina 0 + 60 − 58 = 2 |
| 3. Octubre | Metformina y el encabezado dicen "Incluye correcciones" |
| 4. Año 2100 y, después, 1999 | "El mes aún no comienza." y, después, "Escribe un año de 2020 a 2100." Ningún reporte |
| 5. Septiembre, "Todas las entidades", "Imprimir" | La vista previa, en carta vertical, sin menú ni filtros |
| 6. Lo mismo en el celular | La pantalla, con tarjetas; la vista previa, con la tabla |
| 7. Lo mismo en Firefox | Encabezado y aviso en cada hoja (es la primera vez que se prueba en Firefox) |
| 8. Una hoja en blanco y negro | Las leyendas se leen, con borde |

---

## 6. Lista para el *pull request*

- [x] Todos los comandos de la sección 5 dan el resultado esperado.
- [x] 4 roturas de la sección 3.7 se repitieron, y los tests fallaron (una, con 1 e2e en lugar de 2: nota del inicio).
- [x] Ningún test que ya existía se editó, salvo los de las secciones 3.5 y 3.6.
- [x] La prueba a mano, con el celular y la hoja impresa, anotada.
- [x] Todos los criterios de aceptación del ticket están marcados.
- [x] Los pendientes de la sección 0.3, atendidos.
- [x] El PR avisa del punto 14 a TK-11: las 3 piezas de `templates/impresion/`, `impresion.css`, `impresion.js` y cómo se usan. También avisa que el conteo es una cuadrícula (ADR-0028), así que TK-11 necesita una tabla solo para imprimir.

## 7. Si te bloqueas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `'reportes_extras' is not a registered tag library` | Falta `templatetags/__init__.py`, o no se reinició `web` | Paso 1 |
| `'reportes' is not a registered namespace` | Falta la línea en `config/urls.py` | Paso 2 |
| `'NoneType' object has no attribute 'activa'` | `con_estado` no contempla "Todas las entidades" | Compara con el paso 1 |
| 404 en `/reportes/mensual/`, o el menú no cambia | `web` sigue con el código anterior | `docker compose restart web` |
| Un año inválido no da aviso | Falta `novalidate` en el formulario | Paso 2, `mensual.html` |
| La hoja sale vacía | Falta `d-print-table` en la tabla | Paso 2, `_reporte.html` |
| El encabezado sale solo en la primera hoja | Falta `break-inside: avoid` en `thead`, o el encabezado creció demasiado | Paso 3. Chromium repite el encabezado solo si no es muy alto |
| El botón no hace nada | `impresion.js` no se cargó, o falta `collectstatic` | Paso 3 |
| Los estilos no cambian en `https://localhost` | nginx sirve la copia anterior | `dj collectstatic --noinput` |
| `ModuleNotFoundError: No module named 'pypdf'` | La imagen no se reconstruyó | Paso 0 |
| El e2e del menú pasa en tu equipo y falla en el CI | La fuente es otra | Instala DejaVu Sans (sección 0.2) |
| `impresas == 2` en `test_imprimir` | Playwright ejecutó la función del `evaluate` | Trampas, sección 0.5 |
| `page.pdf` falla con `PrintToPDF is not implemented` | El navegador se abrió con ventana (`--headed`) | Corre los e2e sin `--headed` |
| `connection already closed` o faltan datos en los e2e | Se corrieron junto con otros tests | `e2e e2e/` por separado |
