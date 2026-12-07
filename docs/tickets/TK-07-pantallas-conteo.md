# TK-07 · Guía paso a paso: pantallas del conteo físico

> **Ticket:** [readme, sección 6, TK-07](../../readme.md#6-tickets-de-trabajo) · **Tipo:** frontend (vistas, formularios y plantillas Django + Bootstrap 5 + HTMX), con un cambio menor de backend en un selector de TK-04 · **Estimación:** 5 puntos · **Rama:** la de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-07-pantallas-conteo` solo si se empieza desde `main` (`CLAUDE.md`, Git)
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en el ticket y en HU-03 (sección 5). Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **provee** el punto 19 y amplía el 16 y el 17, y **consume** los puntos 2, 4, 7, 8, 10, 11, 12, 15 y 18. No cambies un punto que provees sin avisar en el PR. Amplía la prueba de integración de [`integracion.md`](integracion.md) con el escenario 9.

> ✅ **Reconciliada con el cierre de TK-06** (commits `24c6695`, `231fdb1` y `e805caf`, 30 de noviembre de 2026). Se escribió con los ajustes de la revisión de TK-06 todavía abiertos, y se revisó contra su cierre con la lista de la **sección 0.5**. El resultado: el selector y el punto 12 no cambiaron para esta guía, entró un pendiente nuevo (el 12 de la tabla 0.4) y el dueño del producto confirmó las decisiones 1 y 2.

**Resultado al terminar:**
- **La lista de conteos.** Los 2 grupos ven los conteos del período más reciente al más antiguo, con filtros en vivo por Residente u Hogar y por estado.
- **Iniciar y capturar frente al anaquel.** El usuario de *Lectura y escritura* inicia un conteo y, desde el celular, escribe cuántas dosis hay de cada Medicamento. Cada renglón se guarda al salir del campo, sin recargar la página. Un renglón pendiente nunca muestra lo registrado (conteo a ciegas); al capturarlo aparecen lo registrado y la diferencia, resaltada con color y con palabra.
- **Revisar y resolver.** Un renglón con diferencia muestra los Movimientos de esa Entidad y ese Medicamento dentro del período, y ofrece "Registrar baja" o "Registrar entrada", que abren el formulario de TK-04 ya llenado.
- **Cerrar.** El conteo se cierra con una confirmación, y después solo se consulta.

---

## 0. Antes de empezar

### 0.1 Lee primero (45 min)

| Qué | Dónde |
|---|---|
| HU-03: reglas, mecánica (los 5 pasos) y criterios de aceptación | readme, sección 5 |
| TK-07 y los puntos de integración 12, 15, 16, 17, 18 y 19 | readme, sección 6 |
| El servicio y los selectores que vas a llamar: firmas, `Renglon`, excepciones y sus `code` | `app/apps/conteos/services.py`, `selectors.py` y `exceptions.py` (TK-06); guía de TK-06, sección 0.3 |
| Cómo responde un formulario a HTMX (página completa o fragmento, PRG, doble envío, errores en su campo) | Guía de TK-04, secciones 0.3 y pasos 4 a 6 ([`TK-04-formularios-movimientos.md`](TK-04-formularios-movimientos.md)) |
| ADR-0002 (HTMX, sin JavaScript en línea), **ADR-0028 (la captura del conteo: cuadrícula y sin PRG; supersede en parte a ADR-0002)**, ADR-0011 (una sola vía de escritura), ADR-0015 (el conteo no ajusta Existencias), ADR-0021 (autorización en el servidor) | `docs/adr/` |
| HTMX: `hx-trigger="change"`, `hx-sync="this:queue last"`, `hx-swap="outerHTML"`, la cabecera `HX-Retarget`, `hx-swap-oob` y cómo conserva el foco (solo por `id`) | <https://htmx.org/attributes/hx-sync/>, <https://htmx.org/attributes/hx-swap-oob/> y <https://htmx.org/reference/#response_headers> (20 min) |

### 0.2 Requisitos previos

- **TK-06 cerrado** (`e805caf`), con sus 2 cambios de OpenSpec archivados (sección 0.5).
- **HB-10, parte A, cerrada**: según el orden acordado va antes de TK-07 (readme, sección 6, "Orden de ejecución", paso 5). Un ticket no se implementa mientras el anterior siga en revisión: el diff que revisa el subagente adversarial mezclaría los 2.
- TK-04 integrado: los formularios prellenados por la URL (punto 15), `app/apps/vistas.py` (punto 16) e `historial_movimientos` (punto 17).
- Los permisos de los grupos sobre los conteos (`conteos/0006_permisos_grupos`, punto 18): **este ticket no crea migraciones**.
- El mock cargado en tu base de desarrollo (`make mock`), para la revisión manual.

```bash
git switch final-project-vmrr && git pull          # o main, si TK-06 ya se integró
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }

dj shell -c "
from django.contrib.auth.models import Group
for g in Group.objects.order_by('name'):
    print(g.name, sorted(p.codename for p in g.permissions.filter(content_type__app_label='conteos')))
"
# Lectura y escritura ['add_conteofisico', 'add_detalleconteo', 'change_conteofisico', 'change_detalleconteo', 'view_conteofisico', 'view_detalleconteo']
# Solo lectura ['view_conteofisico', 'view_detalleconteo']
ls openspec/changes/ | grep tk-06       # nada: los cambios de TK-06 están archivados
dtest -q -m "not e2e"                   # todo en verde antes de empezar
```

### 0.3 Cómo funciona la captura de un renglón (lee esto antes de programar)

Cada renglón tiene 2 partes que HTMX trata por separado: el `<form id="captura-2">` (el campo y "Guardar") y el `<div id="resultado-2">` (registradas, diferencia y acciones).

```
El operador escribe 18 en "Contadas" de Losartán y sale del campo (Tab, o toca otro)
   │  el <input> dispara "change"; el <form id="captura-2"> lo atrapa (hx-trigger="change, submit")
   │  hx-sync="this:queue last": si ya viaja una petición de ese renglón, la nueva espera su turno
   │  (y de varias en espera, solo la última), así se guarda la última cifra escrita
   ▼
POST /conteos/2/renglones/   medicamento=2, cantidad_fisica=18   (con HX-Request: true)
   │
   ▼
CapturarRenglonView ── valida CapturaForm (formato: 0 o mayor, máximo 2 decimales)
   │          │
   │          └─ inválido → responde el <form> con el error y lo escrito, y lo pone en lugar del
   │                        de la página (HX-Retarget: #captura-2): el foco vuelve al campo (200)
   ▼
services.capturar_renglon(conteo=..., medicamento=..., cantidad_fisica=Decimal("18"))   (TK-06)
   │   bloquea la fila del conteo, valida que siga EN_PROCESO, toma la foto de existencia.saldo
   │
   ├─ ConteoCerrado (otro usuario lo cerró) → mensaje y HX-Redirect al detalle, ya de solo lectura
   ├─ DatoInvalido / CantidadInvalida → como el formato inválido: el <form> con el error (200)
   └─ renglón guardado → responde solo <div id="resultado-2">: 20 registradas, "−2 · Faltante"
                         y las acciones. El <form> no se toca: lo escrito, el foco y la petición
                         que espera en la cola siguen ahí
```

- **La vista no tiene reglas de negocio.** El formulario valida el **formato** (la cantidad es 0 o mayor, con dígitos ASCII y hasta 2 decimales). Las **reglas** (el conteo sigue `EN_PROCESO`, el período es válido, un solo conteo en proceso por Entidad, el Medicamento nuevo está activo) las aplica `conteos/services.py`, y la vista pone el mensaje en el campo que dice `DatoInvalido.campo` (punto 12).
- **Conteo a ciegas desde el backend.** `renglones_del_conteo` no lee lo registrado de un pendiente: el `Renglon` llega con `cantidad_sistema=None`. La plantilla solo dibuja lo que recibe, así que no hay forma de que una pantalla "se equivoque" y lo muestre.
- **Por qué no se reemplaza el `<form>` al guardar** (revisión adversarial de `f064942`, M1 y M2). HTMX 2 solo devuelve el foco a un elemento reemplazado si tiene `id`, y descarta en silencio una petición en cola cuyo elemento ya no está en la página. Si la respuesta reemplazara el renglón completo, el foco caería en `<body>` al tabular (de "Contadas" a "Guardar") y una segunda cifra escrita mientras viajaba la primera se perdería, pisada por la primera respuesta. Por eso, al guardar, solo cambia `#resultado-2`.
- **Después de un error**, el `<form>` vuelve con un campo oculto `habia_error`. La siguiente captura correcta responde, además del resultado, el `<form>` limpio (sin `aria-invalid` ni el texto del error). El campo y "Guardar" tienen `id`, así que HTMX les devuelve el foco.
- **Una sola representación por renglón** (ADR-0028). Cada renglón es un `<li>` con una cuadrícula de Bootstrap: en el celular se lee como tarjeta, y desde 768 px las columnas se alinean como una tabla, con una fila de encabezados. No hay una `<table>` y unas tarjetas a la vez (como en el historial), porque cada campo de captura debe existir **una sola vez** en la página: con 2 copias habría 2 `id` iguales, 2 `<label>` para lo mismo, y al guardar solo se actualizaría una (decisión 3).
- **Sin perder lo capturado.** Cada renglón se guarda en la base en cuanto se sale del campo. Si el operador se interrumpe, el conteo sigue `EN_PROCESO` y al volver encuentra lo capturado. Si una captura falla por la red o por un error del servidor, un aviso lo dice y nombra el renglón, y se queda hasta que ese renglón se guarda (`static/js/avisos.js`, paso 8): HTMX 2 no muestra nada ante un `4xx`, un `5xx` o la red caída.
- **La captura no sigue *Post/Redirect/Get* con HTMX** (ADR-0028): es una actualización en su lugar, como un filtro en vivo, y es idempotente (sobrescribe el renglón), así que tampoco necesita bloquear el doble envío. Sin HTMX, sí: `302` al detalle, al renglón (`#renglon-2`). Iniciar, agregar un Medicamento y cerrar sí siguen PRG y bloquean el doble envío, como los formularios de TK-04. Agregar, con HTMX, redirige al detalle **sin** el ancla `#renglon-N`: su `<form>` está en el detalle, y un `HX-Redirect` a la misma página con un ancla solo saltaría a ella, sin recargar (revisión de `5e7d800`, M-A). Se pierde la posición de desplazamiento: la página recargada empieza arriba, donde está el mensaje que nombra lo agregado con su cifra. Se acepta, porque agregar es raro frente a capturar (revisión de `77be9b3`, *nit*).
- **El límite de la cola** (revisión de `5e7d800`, m1). Hay 2 respuestas que sí reemplazan el `<form>`: la de un error, y la de la primera captura correcta después de un error. Si mientras viaja una de ellas el operador escribe otra cifra en ese renglón, la petición en cola se descarta con el `<form>` viejo. Por ejemplo: −1 da error; escribe 20 y sale del campo; antes de la respuesta cambia a 21: queda 20. La pantalla nunca contradice a la base, porque el `<form>` nuevo trae la cifra de la respuesta (20, o el −1 con su error), y el operador la ve y la recaptura. Se acepta: hace falta un error y 2 cambios en lo que tarda una respuesta en la red del hogar. Lo fija `test_tras_un_error_la_pantalla_coincide_con_la_base` (e2e).
- **El foco después de un error de captura** (revisión de `5e7d800`, *nit* 4). El `<form>` con el error trae `autofocus`: si el operador ya pasó a otro renglón cuando llega la respuesta, el foco vuelve al campo con el error. Es a propósito: un renglón con un error no está guardado, y conviene corregirlo antes de seguir. El aviso de conexión, en cambio, no mueve el foco (paso 8).
- **Escribir y pulsar "Cerrar conteo" sin salir del campo** (m5). El clic saca el foco del campo y la captura sale, pero la navegación puede cortarla. Por eso la confirmación del cierre lista **lo contado con su cifra** y lo que queda sin contar: el operador ve si falta un renglón antes de confirmar.

### 0.4 Pendientes que retoma este ticket

Vienen de tickets anteriores ([`pendientes.md`](pendientes.md), sección TK-07). Cada uno entra en el plan: se atiende, o se explica por qué sigue esperando.

| # | Pendiente | Origen | Qué hacer en este ticket |
|---|---|---|---|
| 1 | Las pantallas nuevas heredan `SinCacheMixin`, `HtmxLoginMixin` y, si paginan, `PaginaToleranteMixin`, antes de `LoginRequiredMixin` | Cierre de TK-04 (punto 16) | Pasos 1 y 5, y las 6 pantallas nuevas en `PANTALLAS` de `apps/inventario/tests/test_views_sin_cache.py` (sección 3.6; 3 en cada parte) |
| 2 | "Registrar baja/entrada" abre el formulario de TK-04 prellenado (con `volver`); decidir si guardar vuelve al conteo | Cierre de TK-04 (punto 15) | `url_para_resolver()` (paso 4.3). **Decisión 1:** guardar sigue yendo al historial de la Entidad; el punto 15 no cambia. *Superada el 1 de diciembre de 2026: guardar vuelve al conteo con `siguiente` (sección 0.6)* |
| 3 | El foco y el anuncio cubren solo los errores de campo: un error general no recibe el foco, y "Este movimiento ya fue corregido." va en `role="status"` | Revisión acotada de `e9fe4eb`, menor 2 | `FormularioBootstrap.solo_errores_generales` y `role="alert"`, `tabindex="-1"` y `autofocus` en el aviso general, en las plantillas del conteo y en las 3 de TK-04 (paso 7), con un e2e del foco |
| 4 | Ningún test envía los `POST` con `enforce_csrf_checks=True` | Revisión adversarial de TK-04, *nit* 6 | `apps/inventario/tests/test_views_csrf.py` (nuevo, sección 3.7): los `POST` de TK-04 y de TK-07, sin token `403` y con token la respuesta normal |
| 5 | El menú, con 7 entradas, no se revisó entre 768 y 991 px | Revisión adversarial de TK-04, *nit* 6 | **Decisión 6**, medida: "Conteos" en el menú, "Registrar entrada", "Transferencia" y "Baja" agrupados en el desplegable "Registrar", y `navbar-expand-xl` (paso 8), con `test_menu_en_una_linea_o_colapsado` (e2e) |
| 6 | Los movimientos del período reutilizan `historial_movimientos` | Cierre de TK-04 (punto 17) | `desde` y `hasta` opcionales (paso 3), sin cambiar lo que devuelve sin ellos |
| 7 | Las pantallas solo llaman a `conteos/services.py` y `selectors.py`, atrapan `ErrorConteo`, ponen cada `DatoInvalido` en su campo y piden los permisos del punto 18; `ConteoEnProceso.conteo_id` para "abrir el que está abierto" | Guía de TK-06 | Pasos 4 y 5; `test_permisos_*` (sección 3.3) |
| 8 | La cantidad contada acepta lo que acepta `Decimal` (`" 5 "`, `"1_0"`, `"1e2"`, dígitos de otros alfabetos) | Revisión de `728a88c`, menor 11; revisión de `410c1cb`, *nit* 6 | `CantidadContadaField` (paso 4.2): como `CantidadField`, pero acepta el 0. Las reglas en `services.py` siguen esperando a la API V2 (pendiente de TK-05) |
| 9 | Un Medicamento dado de baja con saldo 0 aparece como pendiente en cada conteo | Revisión de `410c1cb`, menor 4 | **Decisión 2** (confirmada por el dueño del producto): se queda como pendiente, para confirmar que no queda nada, con la marca "Dado de baja"; el selector no cambia |
| 10 | "Sin *deadlocks* posibles" vale para una operación sobre un conteo, no para 2 en la misma transacción | Revisión de `410c1cb`, *nit* 3 | Cada vista llama al servicio una sola vez por petición (criterio de revisión, sección 4). El *docstring* de `services.py` no se toca aquí: el pendiente pasa a "Al tocar el archivo" |
| 11 | La nota del conteo no tiene tope, y un `\x00` daría un `DataError` (`500`) | Revisión de `410c1cb`, *nit* 4 | `IniciarConteoForm.nota` usa `campo_nota()` de TK-04: hasta `LARGO_NOTA` (1000) y sin `\x00` (el `CharField` de Django lo rechaza), con sus tests de formulario |
| 12 | Las 2 consultas de `renglones_del_conteo` (capturados y pendientes) no van en una lectura consistente: una captura confirmada entre las 2 hace que ese Medicamento salga solo como pendiente, sin su renglón, en esa respuesta (no se duplica ni muestra lo registrado) | Revisión acotada de `24c6695`, *nit* 4 (entró al cerrar TK-06) | **Decisión 4:** se acepta, y lo dice el *docstring* de `DetalleConteoView` (paso 5). La siguiente petición lo corrige, la respuesta de la captura sale del servicio y no del selector, y con 1 a 3 usuarios es improbable. `REPEATABLE READ` pediría una transacción en una vista de solo lectura, sin beneficio visible |

**Las 7 decisiones de diseño** (anótalas en el `design.md` del cambio de OpenSpec; la 1 y la 2 las confirmó el dueño del producto el 30 de noviembre de 2026, y la 3 y la 5 están en ADR-0028):
1. **(Superada el 1 de diciembre de 2026 por la revisión manual: guardar vuelve al conteo con `siguiente`; sección 0.6.)** **Guardar una baja o una entrada desde el conteo lleva al historial de la Entidad**, como desde cualquier otra pantalla: el punto 15 no cambia y TK-04 no se toca. El historial muestra el mensaje de éxito y el Movimiento recién registrado, con su nota "Diferencia del conteo #2", y ahí está "Corregir" si hubo un error. "Cancelar" sí vuelve al conteo (`volver`). Volver al conteo al guardar (un parámetro `siguiente` en los 3 formularios) queda como mejora si el uso lo pide.
2. **Un Medicamento dado de baja con saldo 0 sigue como pendiente**, con la marca "Dado de baja", porque HU-03 lista los agotados para confirmar que de verdad no queda nada. `renglones_del_conteo` (TK-06) no cambia; `test_dado_de_baja_con_saldo_0_sigue_pendiente` y su Scenario lo fijan.
3. **El detalle del conteo es una lista con cuadrícula, no tabla y tarjetas**, porque cada campo de captura debe existir una sola vez (sección 0.3). La lista de conteos y los movimientos del período, que solo se leen, sí usan tabla en escritorio y tarjetas en el celular, como el historial. Supersede en parte a ADR-0002 (ADR-0028).
4. **El detalle acepta que las 2 consultas de los renglones no sean una lectura consistente** (pendiente 12).
5. **La captura de un renglón no sigue PRG ni bloquea el doble envío**, porque es una actualización en su lugar e idempotente: 2 envíos de la misma cifra dejan el mismo renglón. Supersede en parte a ADR-0002 (ADR-0028), y el criterio de revisión **Frontend** del readme la exceptúa.
6. **El menú agrupa los 3 registros en el desplegable "Registrar" y se expande desde 1200 px** (`navbar-expand-xl`). Se midió con Chromium y Bootstrap 5.3.9, con las entradas de `operador.demo` (que es `is_staff`), su nombre y "Cerrar sesión":

   | Menú | Una sola línea (56 px de alto) | 2 o 3 líneas |
   |---|---|---|
   | 7 entradas, con `md`, `lg` o `xl` | Desde 1400 px | De 992 a 1399 px (80 a 104 px) |
   | 5 entradas ("Registrar" agrupado) con `xl` | Desde 1200 px; colapsada por debajo | Nunca |

   Los 3 enlaces conservan su texto dentro del desplegable, así que los tests del menú de TK-04 no cambian. El desplegable usa el JavaScript de Bootstrap que ya carga `base.html` (`data-bs-toggle="dropdown"`), sin JavaScript en línea.
7. **TK-07 se entrega en 2 partes** (sección 0.6), porque su código de referencia ronda las 700 líneas de Python, más que las ~400 del criterio "Tamaño" (revisión de `f064942`, m8).

### 0.5 Reconciliación con el cierre de TK-06 (hecha)

La guía se escribió con `tk-06-ajustes-revision` abierto, y se revisó contra su cierre (`24c6695`, `231fdb1` y `e805caf`) el 30 de noviembre de 2026, antes de registrarla. Queda como constancia de lo que se comprobó:

| # | Qué se revisó | Resultado |
|---|---|---|
| 1 | `renglones_del_conteo` (`apps/conteos/selectors.py`) | La misma firma `(*, conteo)` y el mismo `Renglon`. Los pendientes salen con un `Exists` del conteo `EN_PROCESO` en la base: una instancia leída antes de un cierre ya no muestra pendientes. Siguen siendo 2 consultas. La guía no cambia: la vista lee el conteo en cada petición de todos modos |
| 2 | Los cambios de OpenSpec y las specs vivas | `tk-06-servicio-conteos` y `tk-06-ajustes-revision` están archivados (`openspec/changes/archive/2026-11-30-*`). En `openspec/specs/conteos/spec.md`, "Renglones del conteo a ciegas" ya dice "según la base". Ojo: ya existe el requisito "Lista de conteos" (el del selector), así que los *deltas* de TK-07 usan otros nombres (paso 10). En `inventario/spec.md`, TK-07 modifica "Errores anunciados y con el foco" |
| 3 | La sección TK-07 de `pendientes.md` | 12 filas, no 11: el cierre agregó las 2 consultas de los renglones sin lectura consistente (*nit* 4 de la revisión acotada de `24c6695`). Entró como el pendiente 12 de la tabla 0.4, con la decisión 4 |
| 4 | `test_los_movimientos_de_un_periodo_usan_indice` (`apps/inventario/tests/test_esquema.py`) | Mismo nombre; ahora quita antes `ix_movimiento_med_fecha` y `brin_movimiento_fecha` (m5). TK-07 se apoya en él y no lo toca |
| 5 | La ficha de TK-06 y el "Orden de ejecución", paso 5 | La casilla "El PR avisa a TK-07 de los puntos de integración 12 y 18" está marcada. El paso 5 ya no tiene "cerrar TK-06": primero HB-10, parte A, y después TK-07. La ficha de TK-07 dice lo mismo |
| 6 | El punto de integración 12 | Sin cambios de contrato |
| 7 | La numeración del transcript `06-tickets-trabajo.md` | El cierre de TK-06 ocupó las entradas 77 a 79: la de esta guía es la 80 |
| 8 | Los números que cita la guía | La guía no cita totales de tests; los ids del mock, los nombres de los tests y las rutas siguen valiendo |

### 0.6 Entrega en 2 partes

El ticket es uno (5 puntos, una ficha), pero se implementa en **2 cambios de OpenSpec**, cada uno con su commit y su revisión adversarial, para que ningún diff pase de ~400 líneas de Python (decisión 7). La parte 2 empieza cuando la revisión de la parte 1 cierra.

**La línea que las separa: la parte 1 no escribe en los conteos.** Solo consulta los que ya existen. Todo lo que crea o cambia un conteo (iniciar, capturar, agregar y cerrar) va junto en la parte 2. Si iniciar fuera en la parte 1, el conteo nuevo quedaría `EN_PROCESO` sin forma de capturarlo ni cerrarlo desde la interfaz, y `uq_conteo_en_proceso` impediría iniciar otro de esa Entidad (revisión de `5e7d800`, M-B).

| | Parte 1 · `tk-07-pantallas-conteo-lectura` (≈ 2 puntos) | Parte 2 · `tk-07-pantallas-conteo-captura` (≈ 3 puntos) |
|---|---|---|
| Pantallas y URLs | `conteos:lista` (sin "Iniciar conteo"), `conteos:detalle` **de solo lectura** (sin campos, "Agregar" ni "Cerrar conteo", para los 2 grupos) y `conteos:movimientos` | `conteos:iniciar`, `conteos:captura`, `conteos:agregar` y `conteos:cierre`; en el detalle, los campos, "Agregar", "Cerrar conteo", "Registrar baja/entrada" y "Ya registrado"; en la lista, "Iniciar conteo" |
| Paso 1 | Todo (*refactor*) | — |
| Pasos 2 y 10 | El rojo y el cierre con los tests de esta parte | Lo mismo, con los suyos |
| Paso 3 | Todo (`desde` y `hasta`) | — |
| Paso 4 | 4.1 (`solo_errores_generales`); de 4.2, `FiltroConteosForm`; de 4.3, `periodo`, `fecha_hora_larga`, `con_signo`, `resultado` y `clase_diferencia` | De 4.2, `CantidadContadaField`, `IniciarConteoForm`, `CapturaForm`, `AgregarMedicamentoForm` y `CierreForm`; de 4.3, `url_para_resolver` y `nota_de_resolucion`; 4.4 (`movimientos_del_conteo`) |
| Paso 5 | `Fila`; `ConteoMixin` con `conteo`, `url_detalle` y un `fila()` que solo envuelve el renglón (`Fila(renglon=renglon)`); `ListaConteosView`, `DetalleConteoView` (sin `puede_capturar` ni `form_agregar` en el contexto) y `MovimientosDelPeriodoView`; las 3 rutas y el `include` | `PERMISOS_CAPTURA`; en `ConteoMixin`, `resueltos`, `puede_capturar`, `conteo_cerrado` y el `fila()` completo; en `DetalleConteoView`, `puede_capturar` y `form_agregar`; `IniciarConteoView`, `CapturaBaseView`, `CapturarRenglonView`, `AgregarMedicamentoView` y `CierreConteoView`, y sus 4 rutas |
| Paso 6 | 6.1 `_renglon.html` completo (sin `fila.form`, dibuja la rama de solo lectura: paso 5) y `_resultado.html` (sin `fila.url_resolver` ni `fila.resuelto_con`, que valen `""` y `[]`); 6.2 sin la ayuda, "Agregar" ni "Cerrar conteo"; 6.5 sin "Iniciar conteo"; 6.7 | 6.1 `_captura_form.html` y `_captura_corregida.html` (`_renglon.html` no cambia); lo que falta de 6.2 y 6.5; 6.3, 6.4 y 6.6 |
| Paso 7 | El aviso general en las 3 plantillas de TK-04 | El aviso general en `_iniciar_form.html`, `_agregar_form.html` y `_cierre.html`, y los mensajes de error en rojo de `base.html` (se movieron de la parte 1: ahí ninguna vista emitía `messages.error`, y su test, `test_capturar_en_un_conteo_que_otro_cerro`, es de esta parte) |
| Paso 8 | El menú y los estilos | `#aviso-conexion` y `static/js/avisos.js` (solo escucha la captura); medir a 390 px el desplegable "Registrar" y sus entradas, y el menú en una línea con un nombre de usuario largo (revisión de `db36a5b`, *nits* 3 y 4) |
| Paso 9 | — | Todo (el escenario 9) |
| Tests | 3.1; de 3.2, los 3 de los filtros de presentación (`test_periodo_en_palabras`, `test_fecha_hora_larga_en_la_hora_del_hogar` y `test_diferencia_con_signo_palabra_y_clase`) y `test_solo_errores_generales`; de 3.3, los 4 de la lista y `test_permisos_de_la_lista`; de 3.4, los marcados con **(1)**; 3.5; de 3.6, la lista, el detalle y los movimientos; de 3.9, `test_movimientos_del_periodo_sin_recargar`, `test_el_foco_va_al_error_general_de_la_correccion` y `test_menu_en_una_linea_o_colapsado` | El resto de 3.2, 3.3 y 3.4; de 3.6, iniciar, agregar y cierre; 3.7 (los 8 `POST`); 3.8; el resto de 3.9 |
| Pendientes de la tabla 0.4 | 1 (las 3 pantallas de lectura), 3 (las plantillas de TK-04), 5, 6, 7 (lectura) y 12 | 1 (las 4 que escriben), 2, 3 (las plantillas del conteo), 4, 7 (iniciar, captura y cierre), 8, 9, 10 y 11 |

**Cómo se usa el código de referencia.** Los pasos 4 a 8 muestran el código de las 2 partes juntas. En la parte 1 se escribe solo lo que dice la tabla. Lo de la parte 2 no existe todavía, así que tampoco se nombra: el paso 5 tiene los imports, la `Fila` (sin `form`) y el `ConteoMixin` de la parte 1, y `urls.py` importa solo sus 3 vistas. La parte 2 agrega lo demás. Además, en 2 tests de la parte 1 solo agrega parámetros a sus listas: `PANTALLAS` de 3.6 y las pantallas de `test_sin_javascript_en_linea_y_con_labels`. No cambia ningún otro test de la parte 1.

**Si la parte 2 pasa de ~400 líneas de Python** (con iniciar ahora en ella; revisión de `77be9b3`, *nit*), se parte otra vez, con la misma regla de no dejar un conteo sin salida: 2a, iniciar, la captura y el cierre; 2b, agregar, "Registrar baja/entrada" con "Ya registrado" (4.3 `url_para_resolver` y 4.4) y el escenario 9. Se decide al terminar el plan de la parte 2, contando el código de los pasos 4 a 6 que le tocan.

La parte 1 no se despliega sola en el servidor del hogar (HB-10, parte B): sin la parte 2, no hay forma de crear conteos para consultarlos. Se revisa con los conteos 1 y 2 del mock.

**La parte 1 está hecha** (`tk-07-pantallas-conteo-lectura`, 1 de diciembre de 2026, más los ajustes de su revisión en `tk-07-ajustes-revision`). Se desvió de esta guía en 4 puntos, los 3 primeros ya corregidos aquí:
- Los mensajes de error en rojo de `base.html` pasaron a la parte 2 (paso 7 de la tabla de arriba).
- `test_el_periodo_usa_los_indices_de_movimiento` quita `ix_movimiento_med_fecha` y `brin_movimiento_fecha` antes del `EXPLAIN` (sección 3.1). Con un Medicamento, PostgreSQL prefiere `ix_movimiento_med_fecha`, como en el test de TK-01.
- El detalle dice "Período: del 1 al 15 de octubre de 2026", sin `capfirst` (sección 6.2): los tests buscan el período en minúscula, igual que en la lista.
- La fila de encabezados del detalle tiene 3 columnas y no 4 (sección 6.2): Medicamento, Contadas y "Registradas y diferencia". `_resultado.html` junta lo registrado y la diferencia en una sola columna (`col-md-5`), así que una cuarta no tendría con qué alinearse (revisión de `db36a5b`, m6). Además, la fila solo se dibuja si hay renglones.

Los ajustes de la revisión de `db36a5b` agregaron lo siguiente, ya incluido en el código de los pasos 5 y 6:
- Atributos `data-test`: `capturados` y `con-diferencia` en la lista, `dado-de-baja` en el renglón y `encabezados` en el detalle.
- La variable `cerrado` en el contexto del detalle.
- En los Movimientos del período, el aviso `tope-movimientos` cuando hay más de `MOVIMIENTOS_DEL_RENGLON` (50), con `hay_mas` y `tope` en el contexto.

La parte 2 los conserva.

**Para la parte 2, del menú** (revisión de `db36a5b`, *nits* 3 y 4; también en `pendientes.md`, sección TK-07):
- Medir a 390 px el desplegable "Registrar" y sus entradas (hoy unos 32 y 40 px), junto con `test_conteo_en_el_celular`.
- Medir el menú en una línea con un nombre de usuario largo.

**Para el plan de la parte 2, de los tests** (revisión acotada de `0606cc1`, menor 2 y *nit* 1; también en `pendientes.md`). La parte 2 vuelve a congelar `test_views_conteo.py`:
- `test_detalle_sin_n_mas_1` conserva su renglón pendiente y agrega además un capturado.
- `test_movimientos_con_fecha_tipo_y_cantidad` compara "−1 dosis" y "#28 Baja", no los textos sueltos.

**La parte 2 está hecha** (`tk-07-pantallas-conteo-captura`, 1 de diciembre de 2026), en una sola parte: el dueño del producto decidió no partirla en 2a y 2b. Se estimó en ≈ 440 líneas de Python y quedó en unas 540. También decidió que el escenario 9 lleve su "Ampliación de TK-07" en `integracion.md` (el ancla de TK-05 pasa a ella) y su párrafo en el *docstring* de `test_integracion.py`. Se desvió de esta guía en estos puntos:
- **El `action` de cada `<form>`** se arma con `{% url %}` y sin la *query*, no con `request.get_full_path`: el de agregar vive en el detalle y debe enviar a `conteos:agregar`. `test_views_csrf.py` busca cada `<form>` por ese `action`.
- **La captura sin HTMX con un error** responde el detalle completo, con ese renglón marcado, y no `formulario.html`, que queda solo para agregar. Por eso `CapturarRenglonView.fragmento` es `_captura_form.html`, y `ConteoMixin` tiene `cerrado()` y `contexto_del_detalle()`, que usa también `DetalleConteoView`.
- **`con_diferencia` del cierre** es la lista de renglones con diferencia, no un número (la plantilla usa `|length`).
- **"Iniciar conteo"** va en `_lista_resultados.html`, así su `?entidad=` sigue al filtro en vivo.
- **El menú:** por debajo de 1200 px, el botón, las entradas, el desplegable y "Cerrar sesión" miden 44 px (`app.css`), y el nombre del usuario se recorta con `text-truncate` y lleva el nombre completo en `title`. Lo fijan 2 e2e nuevos, `test_menu_en_el_celular` y `test_menu_con_un_nombre_largo`. El segundo nació en verde en local, pero falló en el CI (`ubuntu-latest`, fuente DejaVu Sans): lo corrigió `tk-07-ajustes-revision-3` (más abajo).
- **Disputa aceptada:** en `test_agregar_un_medicamento`, `wait_for_function` recibe una función (`"() => ..."`). Con una expresión suelta, Playwright usa `eval`, y la CSP (sin `'unsafe-eval'`) la bloquea.

**Ajustes de la revisión de `d54807e` y de la revisión manual** (`tk-07-ajustes-revision-2`, 1 de diciembre de 2026):
- **"Ya registrado"** cuenta solo lo que resuelve la diferencia: las bajas de la Entidad para un faltante y las entradas a la Entidad para un sobrante, no las Transferencias. Muestra la cantidad ("#29 (1 dosis)") y solo lo ve, y solo se consulta, con `inventario.view_movimiento`. `movimientos_del_conteo` devuelve `Resolucion` (id, tipo y cantidad).
- **Lo registrado contra la diferencia** se muestra en el renglón y en la confirmación del cierre: "Registrado: 33 de 32.5 dosis · 0.5 de más". Lo pidió la revisión manual, en la que 2 bajas resolvieron de más un faltante sin que la pantalla lo mostrara. La foto del renglón no cambia. *(Desde la ronda 3, el texto es "Movimientos registrados: …".)*
- **La decisión 1 queda superada.** "Registrar baja/entrada" lleva `siguiente`, y guardar vuelve al conteo. Los 3 formularios de TK-04 aceptan `siguiente`, una ruta del mismo sitio: sin él, van al historial como antes. Esto amplía el punto 15.
- **Tests nuevos:** la carrera de la captura con el servicio, una captura alterada (`400`) y los permisos parciales de escritura. Se validaron con mutaciones: sin un `except` o con un permiso cambiado, fallan.

**Ajustes de la revisión acotada de `587f388`** (`tk-07-ajustes-revision-3`):
- La línea de lo registrado pasa a decir "Movimientos registrados: …", para que no se confunda con "Registradas: 33", la foto del saldo.
- **Tests nuevos:** un sobrante no cuenta las bajas, el escenario 9 vuelve al conteo con `siguiente`, y la captura no construye un formulario de más. El del sobrante y el de la captura nacieron en verde (el escenario 9 falló por el texto del resumen) y se validaron con mutaciones.
- **El menú con un nombre largo en el CI:** `test_menu_con_un_nombre_largo` fallaba en `ubuntu-latest` desde `d54807e` (68 px a 1200). Su fuente `system-ui`, DejaVu Sans, es más ancha que la de la imagen local, y "Cerrar sesión" se partía. Ahora lleva `text-nowrap`, y el nombre se recorta a `10rem`. Se reprodujo en local instalando `fonts-dejavu-core` en caliente en `web`.
- **Límite aceptado:** si se recaptura un renglón después de registrar una baja, la baja se sigue contando contra la nueva foto, y con diferencia 0 desaparecen "Ya registrado" y "Movimientos del período". `detalle_conteo` no guarda cuándo se capturó el renglón (`pendientes.md`).

---

## 1. Archivos que vas a crear o modificar

```
app/
├── config/urls.py                                    # MODIFICAR: include("apps.conteos.urls")
├── apps/vistas.py                                    # MODIFICAR: recibe FormularioHtmxMixin y url_segura (paso 1)
├── templates/base.html                               # MODIFICAR: menú ("Registrar" desplegable, "Conteos", navbar-expand-xl), mensajes de error y aviso de conexión
├── static/css/app.css                                # MODIFICAR: 44 px en el conteo; etiquetas de la cuadrícula
├── static/js/avisos.js                               # NUEVO: aviso si una captura del conteo no se guarda (red, 4xx o 5xx)
├── apps/inventario/
│   ├── views.py                                      # MODIFICAR: importa los 2 de apps/vistas.py (paso 1)
│   ├── selectors.py                                  # MODIFICAR: historial_movimientos con desde y hasta
│   ├── forms.py                                      # MODIFICAR: FormularioBootstrap.solo_errores_generales
│   ├── templates/inventario/_movimiento_form.html    # MODIFICAR: foco en el error general
│   ├── templates/inventario/_correccion_form.html    # MODIFICAR: foco en el error general
│   ├── templates/inventario/_correccion.html         # MODIFICAR: el aviso en role="alert" con foco
│   └── tests/
│       ├── test_selectors.py                         # MODIFICAR: desde y hasta, y su EXPLAIN (se agregan)
│       ├── test_formularios.py                       # MODIFICAR: solo_errores_generales (se agregan)
│       ├── test_views_historial.py                   # MODIFICAR: el aviso de "ya corregido" con foco (se agregan)
│       ├── test_views_sin_cache.py                   # MODIFICAR: las 6 pantallas del conteo en PANTALLAS
│       ├── test_views_csrf.py                        # NUEVO: los POST de TK-04 y TK-07 con CSRF real
│       └── test_integracion.py                       # MODIFICAR: escenario 9 (se agrega)
└── apps/conteos/
    ├── selectors.py                                  # MODIFICAR: movimientos_del_conteo (se agrega; lo demás, de TK-06, no cambia)
    ├── forms.py                                      # NUEVO: CantidadContadaField y 5 formularios
    ├── views.py                                      # NUEVO: 7 vistas y Fila
    ├── urls.py                                       # NUEVO: 7 rutas
    ├── templatetags/__init__.py                      # NUEVO (vacío)
    ├── templatetags/conteos_extras.py                # NUEVO: periodo, fecha_hora_larga, con_signo, resultado, clase_diferencia y url_para_resolver
    ├── templates/conteos/lista.html                  # NUEVO: lista con filtros en vivo
    ├── templates/conteos/_lista_resultados.html      # NUEVO: tabla, tarjetas y paginación (fragmento HTMX)
    ├── templates/conteos/iniciar.html                # NUEVO: página de iniciar
    ├── templates/conteos/_iniciar_form.html          # NUEVO: el <form> de iniciar (fragmento HTMX)
    ├── templates/conteos/detalle.html                # NUEVO: encabezado, renglones, agregar y cerrar
    ├── templates/conteos/_renglon.html               # NUEVO: un renglón: nombre, _captura_form y _resultado
    ├── templates/conteos/_captura_form.html          # NUEVO: el <form id="captura-N"> (fragmento HTMX con error)
    ├── templates/conteos/_resultado.html             # NUEVO: <div id="resultado-N"> (fragmento HTMX al guardar)
    ├── templates/conteos/_captura_corregida.html     # NUEVO: <form> limpio + resultado fuera de banda, tras un error
    ├── templates/conteos/_agregar_form.html          # NUEVO: agregar un Medicamento no registrado
    ├── templates/conteos/formulario.html             # NUEVO: página sin HTMX de la captura y de agregar
    ├── templates/conteos/cierre.html                 # NUEVO: confirmación del cierre
    ├── templates/conteos/_cierre.html                # NUEVO: resumen y <form> del cierre (fragmento HTMX)
    ├── templates/conteos/movimientos.html            # NUEVO: movimientos del período (página)
    ├── templates/conteos/_movimientos.html           # NUEVO: movimientos del período (fragmento HTMX)
    └── tests/
        ├── conftest.py                               # NUEVO: los clientes operador y consulta de los tests de conteos
        ├── test_selectors.py                         # MODIFICAR: movimientos_del_conteo (se agregan)
        ├── test_formularios.py                       # NUEVO
        ├── test_templatetags.py                      # NUEVO
        ├── test_views_lista.py                       # NUEVO: lista e iniciar
        └── test_views_conteo.py                      # NUEVO: detalle, captura, agregar, cierre y movimientos
app/e2e/
└── test_conteos.py                                   # NUEVO: Playwright como operador.demo
docs/tickets/integracion.md                           # MODIFICAR: el escenario 9
```

No se tocan `app/conftest.py`, `pruebas.py`, las migraciones, `conteos/services.py`, `conteos/exceptions.py`, `conteos/models.py` ni las 2 funciones de TK-06 en `conteos/selectors.py` (`renglones_del_conteo` y `listar_conteos`): son de TK-01 y TK-06. Si necesitas cambiarlos, es una disputa: avisa en el PR. El `conftest.py` nuevo de `apps/conteos/tests/` solo define 2 *fixtures* de cliente sobre los compartidos, sin modificarlos.

### 1.1 Archivos compartidos: con quién choca cada uno

| Archivo | Lo tocó o lo tocará | Qué hace TK-07 | Estado tras el cierre de TK-06 (`e805caf`) |
|---|---|---|---|
| `app/apps/conteos/selectors.py` | TK-06 y sus ajustes (menor 3) | Lee `renglones_del_conteo` y `listar_conteos`, sin cambiarlos, y agrega `movimientos_del_conteo` al final | Sin choque: la versión final es la de la sección 0.5, fila 1 |
| `app/apps/conteos/tests/*` (los de TK-06) | TK-06 y sus ajustes | No los toca: los tests de TK-07 van en archivos nuevos | Sin choque |
| `app/apps/inventario/tests/test_esquema.py` | TK-01, TK-06 y sus ajustes (M1, m5) | No lo toca | Sin choque |
| `openspec/specs/conteos/spec.md`, `inventario/spec.md` | TK-06 y sus ajustes | *Deltas* nuevos al archivar TK-07 | Sin choque: se escriben sobre las specs vivas ya sincronizadas (sección 0.5, fila 2) |
| `app/apps/vistas.py`, `inventario/views.py` | TK-04 (punto 16) | Mueve `FormularioHtmxMixin` y `url_segura` (*refactor* en verde) | Sin choque |
| `app/config/urls.py` | HB-02, HB-08, HB-09, TK-03; después TK-05 | `include("apps.conteos.urls")` | Sin choque con TK-06. TK-05 agrega después su `include` de `api/v1/` en la misma lista (sección 1.2) |
| `app/apps/inventario/selectors.py` | TK-03, TK-04; después TK-05 (solo el *docstring* de `buscar_existencias`) | `desde` y `hasta` en `historial_movimientos` | Sin choque con TK-06. TK-05 toca otra función, y va después (sección 1.2) |
| `app/apps/inventario/forms.py` y las 3 plantillas de los formularios | TK-04; después TK-05 (solo el *docstring* de `FiltroExistenciasForm`) | El foco del error general | Sin choque con TK-06. TK-05 toca otra clase, y va después (sección 1.2) |
| `app/templates/base.html`, `static/css/app.css`, `static/js/` | HB-08, TK-03, TK-04; después TK-09 | Menú, mensajes, estilos y `avisos.js` | Sin choque. TK-09 agrega después su entrada y su hoja de impresión, y su JS de "Imprimir" va junto a `avisos.js` |
| `app/apps/inventario/tests/test_views_sin_cache.py` | TK-03, TK-04 | Agrega las pantallas del conteo a `PANTALLAS` | Sin choque |
| `app/apps/inventario/tests/test_selectors.py` | TK-03, TK-04; después TK-05 (`test_buscar_existencias_acepta_ids`) | Agrega los casos de `desde` y `hasta` | TK-05 agrega su caso al final, después de los de TK-07 (sección 1.2) |
| `app/apps/inventario/tests/test_integracion.py` | TK-03, TK-04, TK-06 (escenario 8); después TK-05 (escenario 10) | El escenario 9, al final | Choca con TK-05 si van en paralelo: los 2 agregan su escenario al final, y TK-05 además su párrafo en el *docstring*. El 9 va antes que el 10 (sección 1.2) |
| `docs/tickets/integracion.md` | TK-01, TK-03, TK-04, TK-06; después TK-05 ("Ampliación de TK-05") | El escenario 9, en la tabla y con su resultado esperado | TK-05 agrega después el escenario 10 (sección 1.2) |
| `readme.md`, `CLAUDE.md`, `docs/tickets/pendientes.md`, `06-tickets-trabajo.md` | Todos los tickets, y HB-10, parte A, que va antes | Al cerrar TK-07 | Documentos comunes: cada ticket los cambia en su propio commit, nunca mezclado con otro |

### 1.2 TK-05 va después, nunca en paralelo

TK-05 (la API de existencias) comparte con TK-07 los archivos de la tabla anterior, y su guía se escribió suponiendo que TK-07 ya cerró. Por eso se implementa cuando cierren las revisiones de todas las partes de TK-07: la 1 y la 2, o la 2a y la 2b si la 2 se parte (sección 0.6; readme, sección 6, "Orden de ejecución", paso 5). Con los 2 abiertos a la vez fallan 4 cosas:

1. **La huella de `implementar-ticket`.** Cada ticket congela sus archivos de tests completos con `sha256sum` y los deja en *staging*. Fallan 2 comprobaciones:
   - El `sha256sum -c` falla en el ticket que congeló primero, cuando el otro agrega su escenario a `test_integracion.py` o sus casos a `test_selectors.py`.
   - El `git status --short -- 'app/**/tests/**' ... app/pruebas.py` de cada uno encuentra los tests del otro fuera de su plan. Esto pasa aunque no compartieran ningún archivo: TK-05 crea `app/apps/api/tests/*` y modifica `app/pruebas.py`.

   Ninguno de los 2 cierra sin separar antes el índice.
2. **El rojo esperado.** Esta guía espera "el escenario 9: NoReverseMatch; los 8 anteriores siguen en verde" (paso 2), y la de TK-05 da por hecho que el escenario 9 ya existe. En paralelo, los 2 conteos salen mal, y el escenario 10 quedaría en el archivo antes que el 9.
3. **El entorno Docker.** TK-05 reconstruye la imagen de `web` (`djangorestframework`, `jsonschema` y `PyYAML`), cambia sus montajes y agrega `apps.api` a `INSTALLED_APPS`. A mitad de TK-07, eso tira sus tests al recolectar o reinicia el contenedor. Además, las 2 sesiones comparten la base de pruebas, que pytest-django crea y destruye en cada corrida.
4. **La revisión adversarial.** Su diff mezclaría los 2 tickets en el PR, contra la regla del paso 5 del readme.

Mientras corre una revisión de TK-07, solo se escriben fichas y guías, en un commit aparte de solo documentación.

**Para el plan de la parte 2** (revisión de `67b0d5c`, menor 1 y *nit* 7; también en `pendientes.md`, sección TK-07). Hay que decidir 2 cosas sobre cómo se documenta el escenario 9:
- **`integracion.md`.** Si el escenario 9 entra solo en la tabla de escenarios, con su resultado esperado (paso 9), o con su propia "Ampliación de TK-07", como TK-04 y TK-06. TK-05 ancla la suya "después de 'Ampliación de TK-06'" (su paso 7). Con una de TK-07, ese ancla pasa a "después de 'Ampliación de TK-07'", y el conteo de escenarios del archivo sube de 8 a 9.
- **El *docstring* de `test_integracion.py`.** TK-04 y TK-06 agregaron un párrafo con su escenario y su rojo esperado, y TK-05 agrega el suyo. Si TK-07 agrega el del escenario 9, va en el paso 2, junto con los tests congelados.

---

## 2. Tareas paso a paso

El orden sigue TDD (`CLAUDE.md`): el paso 1 es un *refactor* en verde, protegido por los tests de TK-04; después, los tests en rojo y la implementación. Dentro de la skill `implementar-ticket` no se hace un commit por paso (ancla de `CLAUDE.md`).

### Paso 1. `FormularioHtmxMixin` y `url_segura` a `apps/vistas.py`, en verde (≈ 20 min)

Las 2 piezas viven hoy en `apps/inventario/views.py`, y las pantallas del conteo las necesitan igual. Importarlas de las vistas de otra app acoplaría `conteos` a `inventario`: se mueven a `app/apps/vistas.py` (punto 16), sin cambiar su código.

1. Corta de `apps/inventario/views.py` la función `url_segura` y la clase `FormularioHtmxMixin`, y pégalas al final de `app/apps/vistas.py`. Agrega allí sus imports: `from django.shortcuts import redirect` y `from django.utils.http import url_has_allowed_host_and_scheme` (`HttpResponseClientRedirect` ya está).
2. En `apps/inventario/views.py`:

   ```python
   from apps.vistas import (
       FormularioHtmxMixin,
       HtmxLoginMixin,
       PaginaToleranteMixin,
       SinCacheMixin,
       url_segura,
   )
   ```

   y quita los imports que ya no use (`url_has_allowed_host_and_scheme`; `HttpResponseClientRedirect` y `redirect` si ruff dice que sobran).
3. Actualiza el *docstring* de `app/apps/vistas.py`: agrega `FormularioHtmxMixin` (con HTMX, un error responde solo el formulario y guardar responde `HX-Redirect`) y `url_segura` (el parámetro `volver`).

```bash
python scripts/verificar.py --corregir
dtest apps/inventario -q -m "not e2e"     # los mismos tests de TK-04 siguen en verde
```

> Si un test de TK-04 falla aquí, el *refactor* cambió el comportamiento: deshazlo y compáralo con el original. No toques el test.

### Paso 2. Tests en rojo (≈ 2.5 h)

Pide los tests al subagente `test-writer` con la sección 3 y los criterios de aceptación de la ficha. Ejecútalos **antes** de implementar, cada archivo por separado (un error de recolección oculta los demás):

```bash
dtest apps/inventario/tests/test_selectors.py -q
# TypeError: historial_movimientos() got an unexpected keyword argument 'desde'
dtest apps/inventario/tests/test_formularios.py -q
# AttributeError: 'BajaForm' object has no attribute 'solo_errores_generales'
dtest apps/conteos/tests/test_formularios.py apps/conteos/tests/test_templatetags.py -q
# ModuleNotFoundError: No module named 'apps.conteos.forms' (y ... 'apps.conteos.templatetags')
dtest apps/conteos/tests/test_selectors.py -q
# los nuevos: ImportError (movimientos_del_conteo); los de TK-06 siguen en verde
dtest apps/conteos/tests/test_views_lista.py apps/conteos/tests/test_views_conteo.py -q
# NoReverseMatch: 'conteos' is not a registered namespace
dtest apps/inventario/tests/test_views_sin_cache.py apps/inventario/tests/test_views_csrf.py -q
# los casos de TK-04 pasan; los del conteo: NoReverseMatch
dtest apps/inventario/tests/test_views_historial.py -q
# los nuevos del foco fallan: el aviso todavía es role="status"
dtest -m integracion -q
# el escenario 9: NoReverseMatch; los 8 anteriores siguen en verde
docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" \
    -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e e2e/test_conteos.py -q
# 404 en /conteos/
```

Comprueba que cada test falle **por la razón esperada**, congela los archivos por su huella (skill `implementar-ticket`) y sigue. Así avanza el rojo:

| Al terminar | Comando | Resultado esperado |
|---|---|---|
| Paso 3 (selector) | `dtest apps/inventario/tests/test_selectors.py -q` | Todos pasan |
| Paso 4 (formularios, filtros y `movimientos_del_conteo`) | `dtest apps/conteos/tests/test_formularios.py apps/conteos/tests/test_templatetags.py apps/conteos/tests/test_selectors.py apps/inventario/tests/test_formularios.py -q` | Todos pasan |
| Paso 5 (vistas y URLs) | `dtest apps/conteos -q -m "not e2e"` | Pasan los de permisos y redirección; los que leen HTML fallan con `TemplateDoesNotExist` |
| Paso 6 (plantillas) | El mismo comando, más `test_views_sin_cache.py` y `test_views_csrf.py` | Todos pasan, salvo los que exigen `autofocus` en el aviso general (`test_cerrar_sin_renglones`, `test_un_segundo_conteo_de_la_misma_entidad`) y los mensajes de error en rojo (`test_capturar_en_un_conteo_que_otro_cerro`), que esperan al paso 7 |
| Paso 7 (foco y mensajes) | `dtest apps/inventario apps/conteos -q -m "not e2e"` | Todos pasan |
| Paso 8 (menú y estilos) | `make e2e` | Todos pasan |
| Paso 9 (integración) | `dtest -m integracion -q` | Los 9 escenarios pasan |

Cada parte (sección 0.6) recorre esta tabla solo con sus tests y sus pasos: en la parte 1, el rojo de los `POST` y del escenario 9 no existe todavía, y en la parte 2 los tests de la parte 1 ya están en verde desde el principio (son de regresión).

### Paso 3. Los movimientos del período: `desde` y `hasta` (≈ 30 min)

En `apps/inventario/selectors.py` (punto 17), `historial_movimientos` recibe 2 fechas de calendario opcionales. Sin ellas devuelve exactamente lo mismo que antes:

```python
from datetime import date, datetime, time, timedelta

from django.utils import timezone


def _inicio_del_dia(dia: date) -> datetime:
    """Las 00:00 del día en la hora del hogar (TIME_ZONE, America/Mexico_City).

    Ejemplo: date(2026, 10, 1) -> 2026-10-01 00:00-06:00 (06:00 en UTC). Así el período se mide
    en la hora del hogar: una baja de las 20:00 del 30 de septiembre es de septiembre, aunque en
    UTC ya sea 1 de octubre.
    """
    return timezone.make_aware(datetime.combine(dia, time.min), timezone.get_default_timezone())


def historial_movimientos(
    *,
    entidad: Entidad,
    medicamento: Medicamento | None = None,
    desde: date | None = None,
    hasta: date | None = None,
) -> QuerySet[Movimiento]:
    """... (el docstring de TK-04, más:)

    desde y hasta (TK-07, los movimientos del período de un renglón del conteo) son fechas de
    calendario, las 2 incluidas: fecha_hora >= las 00:00 de desde y < las 00:00 del día
    siguiente a hasta, en la hora del hogar (consulta c de la sección 3.3). Así el filtro
    compara fecha_hora directamente y sirven ix_movimiento_origen_med_fecha e
    ix_movimiento_dest_med_fecha.

    Ejemplo, con el mock:
        historial_movimientos(entidad=hogar, medicamento=omeprazol,
                              desde=date(2026, 10, 1), hasta=date(2026, 10, 15))  # 28
    """
    movimientos = movimientos_con_detalle().filter(
        Q(entidad_origen=entidad) | Q(entidad_destino=entidad)
    )
    if medicamento is not None:
        movimientos = movimientos.filter(medicamento=medicamento)
    if desde is not None:
        movimientos = movimientos.filter(fecha_hora__gte=_inicio_del_dia(desde))
    if hasta is not None and hasta < date.max:  # date.max + 1 día no existe: sin tope
        movimientos = movimientos.filter(fecha_hora__lt=_inicio_del_dia(hasta + timedelta(days=1)))
    return movimientos.order_by("-fecha_hora", "-id")
```

> **No uses `fecha_hora__date__range`.** Django lo traduce a `(fecha_hora AT TIME ZONE ...)::date`, una expresión que ningún índice de `movimiento` cubre (ADR-0018). Comparar `fecha_hora` con 2 instantes sí usa los índices de la consulta c. Lo comprueba un `EXPLAIN` propio (`test_el_periodo_usa_los_indices_de_movimiento`, sección 3.1): el de TK-01 (`test_los_movimientos_de_un_periodo_usan_indice`) usa SQL escrito a mano y no pasa por este selector.

```bash
dtest apps/inventario/tests/test_selectors.py -q
dtest -m lento apps/inventario/tests/test_selectors.py -q
```

### Paso 4. Formularios y filtros de plantilla (≈ 1.5 h)

**4.1 El foco del error general** (pendiente 3). En `apps/inventario/forms.py`, dentro de `FormularioBootstrap`:

```python
from django.forms.forms import NON_FIELD_ERRORS


class FormularioBootstrap(forms.Form):
    ...

    @property
    def solo_errores_generales(self) -> bool:
        """Hay errores y ninguno es de un campo: el aviso general recibe el foco (TK-07).

        Ejemplo: "Ya hay un conteo en proceso del Hogar (conteo #2)..." o "Captura al menos un
        medicamento antes de cerrar el conteo." no tienen campo; sin esto, el foco quedaba en
        <body> y el lector de pantalla podía no anunciarlos (revisión acotada de e9fe4eb, m2).
        """
        return bool(self.errors) and set(self.errors) == {NON_FIELD_ERRORS}
```

**4.2 `apps/conteos/forms.py`** (nuevo):

```python
"""Formularios del conteo físico (TK-07).

Validan solo el formato. Las reglas (el fin no anterior al inicio, un solo conteo en proceso
por Entidad, el conteo sigue EN_PROCESO, el Medicamento nuevo está activo) las aplica
conteos/services.py (ADR-0011, ADR-0005), y la vista pone su excepción en el campo que dice
DatoInvalido.campo (punto de integración 12). Los nombres de los campos son los argumentos del
servicio.
"""

from decimal import Decimal

from django import forms

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.inventario.forms import (
    FORMATO_CANTIDAD,
    EntidadChoiceField,
    FormularioBootstrap,
    MedicamentoChoiceField,
    campo_nota,
    entidades_ordenadas,
    medicamentos_ordenados,
)

from .models import ConteoFisico

MENSAJE_NEGATIVA = "La cantidad debe ser 0 o mayor."  # el mismo texto que CantidadInvalida
MENSAJE_FORMATO = "Escribe la cantidad con números y máximo 2 decimales (por ejemplo, 0.5)."
FECHA = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class CantidadContadaField(forms.CharField):
    """Dosis contadas en el anaquel: como CantidadField de TK-04, pero el 0 sí vale.

    Ejemplo: "0" -> Decimal("0"), "0.5" -> Decimal("0.5"). "-1" -> "La cantidad debe ser 0 o
    mayor." (HU-03); "1_0", "١٠", "1e2", " 5 5", "1.234" y "abc" -> MENSAJE_FORMATO, aunque
    Decimal los aceptaría (pendiente de TK-06, menor 11). El largo máximo va en el widget.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("label", "Contadas (dosis)")
        kwargs.setdefault(
            "widget",
            forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off", "maxlength": 11}),
        )
        super().__init__(**kwargs)

    def to_python(self, value):
        texto = super().to_python(value)  # CharField recorta los espacios de los extremos
        if texto in self.empty_values:
            return None
        if texto.startswith("-") and FORMATO_CANTIDAD.fullmatch(texto[1:]):
            raise forms.ValidationError(MENSAJE_NEGATIVA, code="negativa")
        if not FORMATO_CANTIDAD.fullmatch(texto):
            raise forms.ValidationError(MENSAJE_FORMATO, code="formato")
        return Decimal(texto)


class IniciarConteoForm(FormularioBootstrap):
    """Iniciar un conteo (HU-03). Los campos son los argumentos de services.iniciar_conteo."""

    entidad = EntidadChoiceField(label="Residente u Hogar", queryset=Entidad.objects.none())
    periodo_inicio = forms.DateField(label="Desde", widget=FECHA, input_formats=["%Y-%m-%d"])
    periodo_fin = forms.DateField(label="Hasta", widget=FECHA, input_formats=["%Y-%m-%d"])
    nota = campo_nota()  # hasta LARGO_NOTA; CharField rechaza "\x00" (pendiente de TK-06, nit 4)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # También los egresados y fallecidos, marcados: se cuentan sus sobrantes (HU-03)
        self.fields["entidad"].queryset = entidades_ordenadas()


class CapturaForm(FormularioBootstrap):
    """Un renglón del conteo: el Medicamento va oculto. Los campos son los argumentos de
    services.capturar_renglon.

    La página tiene un formulario por renglón: cada uno recibe auto_id=id_del_renglon(pk), así
    los id de sus campos y de su contenedor de error no se repiten.
    """

    medicamento = forms.ModelChoiceField(
        queryset=Medicamento.objects.select_related("presentacion"), widget=forms.HiddenInput
    )
    cantidad_fisica = CantidadContadaField()

    @staticmethod
    def id_del_renglon(medicamento_id) -> str:
        return f"renglon-{medicamento_id}-%s"

    def add_error(self, field, error):
        super().add_error(field, error)
        # FormularioBootstrap apunta a "error-<campo>", que se repetiría en cada renglón
        for nombre in self.errors:
            if nombre in self.fields:
                self.fields[nombre].widget.attrs["aria-describedby"] = f"error-{self[nombre].auto_id}"


def medicamentos_para_agregar(conteo: ConteoFisico):
    """Los activos que no están en el conteo: sin renglón y sin saldo de la Entidad (esos ya
    son renglones pendientes). Es ayuda de interfaz: el servicio rechaza un Medicamento dado de
    baja sin existencia (DatoInvalido en "medicamento")."""
    return (
        medicamentos_ordenados()
        .filter(activo=True)
        .exclude(detalles_conteo__conteo=conteo)
        .exclude(existencias__entidad_id=conteo.entidad_id)
    )


class AgregarMedicamentoForm(FormularioBootstrap):
    """Un Medicamento que está en el anaquel sin estar registrado (HU-03): registrado 0."""

    medicamento = MedicamentoChoiceField(
        label="Medicamento que no está en la lista", queryset=Medicamento.objects.none()
    )
    cantidad_fisica = CantidadContadaField()

    def __init__(self, *args, conteo: ConteoFisico, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["medicamento"].queryset = medicamentos_para_agregar(conteo)


class CierreForm(FormularioBootstrap):
    """Confirmación del cierre: sin campos (solo el token CSRF y los errores generales)."""


class FiltroConteosForm(forms.Form):
    """Filtros de la lista, por GET. Los nombres son los argumentos de listar_conteos."""

    entidad = EntidadChoiceField(
        label="Residente u Hogar",
        required=False,
        empty_label="Todos",
        queryset=Entidad.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    estado = forms.ChoiceField(
        label="Estado",
        required=False,
        choices=[("", "Todos"), *ConteoFisico.Estado.choices],
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["entidad"].queryset = entidades_ordenadas()
```

> `CantidadContadaField` no hereda de `CantidadField` a propósito: la de TK-04 rechaza el 0 con su propio mensaje. Las 2 comparten `FORMATO_CANTIDAD`, la misma expresión de dígitos ASCII.

**4.3 `apps/conteos/templatetags/conteos_extras.py`** (nuevo; crea también `templatetags/__init__.py` vacío). Las palabras "Faltante", "Sobrante" y "Cuadra" las reutiliza el conteo impreso de TK-11 (punto 19): en blanco y negro el color no se ve.

```python
"""Filtros de plantilla del conteo físico (TK-07; los reutiliza TK-11, punto 19)."""

from django import template
from django.utils import timezone

from apps.inventario.templatetags.inventario_extras import dosis

register = template.Library()

MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def _dia_y_mes(fecha) -> str:
    return f"{fecha.day} de {MESES[fecha.month - 1]}"


@register.filter
def periodo(conteo) -> str:
    """El período del conteo en palabras, sin depender del idioma activo.

    Ejemplos: "del 1 al 15 de octubre de 2026", "del 25 de septiembre al 5 de octubre de 2026",
    "del 15 de diciembre de 2026 al 15 de enero de 2027" y, de un solo día, "el 5 de octubre de 2026".
    """
    inicio, fin = conteo.periodo_inicio, conteo.periodo_fin
    if inicio == fin:
        return f"el {_dia_y_mes(fin)} de {fin.year}"
    if (inicio.year, inicio.month) == (fin.year, fin.month):
        return f"del {inicio.day} al {_dia_y_mes(fin)} de {fin.year}"
    if inicio.year == fin.year:
        return f"del {_dia_y_mes(inicio)} al {_dia_y_mes(fin)} de {fin.year}"
    return f"del {_dia_y_mes(inicio)} de {inicio.year} al {_dia_y_mes(fin)} de {fin.year}"


@register.filter
def fecha_hora_larga(valor) -> str:
    """"30 de septiembre de 2026 a las 21:30", en la hora del hogar. None da ""."""
    if valor is None:
        return ""
    local = timezone.localtime(valor)
    return f"{_dia_y_mes(local)} de {local.year} a las {local:%H:%M}"


@register.filter
def con_signo(diferencia) -> str:
    """"+2", "−1" (signo menos U+2212, como el historial) o "0". None da ""."""
    if diferencia is None:
        return ""
    if diferencia > 0:
        return f"+{dosis(diferencia)}"
    if diferencia < 0:
        return f"−{dosis(-diferencia)}"
    return "0"


@register.filter
def resultado(diferencia) -> str:
    """La diferencia en palabras: "Faltante", "Sobrante" o "Cuadra". None da ""."""
    if diferencia is None:
        return ""
    if diferencia < 0:
        return "Faltante"
    return "Sobrante" if diferencia > 0 else "Cuadra"


@register.filter
def clase_diferencia(diferencia) -> str:
    """Clase de Bootstrap del resaltado: faltante en rojo, sobrante en amarillo, cuadra en verde."""
    if diferencia is None:
        return ""
    if diferencia < 0:
        return "text-bg-danger"
    return "text-bg-warning" if diferencia > 0 else "text-bg-success"


def url_para_resolver(*, renglon, conteo, volver: str) -> str:
    """El formulario de TK-04 que resuelve la diferencia, prellenado por la URL (punto 15).

    Es presentación, como las acciones de cada renglón de Existencias (TK-04): arma un enlace
    con lo que HU-03 (mecánica, paso 4) dice que se llena, y no decide nada. El servicio de
    inventario vuelve a validar todo al guardar. Vive aquí, y no en views.py, para probarlo sin
    HTTP en test_templatetags.py (revisión de f064942, m3).

    Faltante: una Baja de la diferencia, con el motivo por elegir (merma, rotura, consumo no
    registrado...). Sobrante: una Entrada con origen OTRO y "Conteo físico #N" como quien la
    entregó, solo si la Entidad y el Medicamento están activos (como "Entrada" en Existencias:
    si no, el servicio la rechazaría). Las 2 llevan la nota "Diferencia del conteo #N" y volver,
    para que "Cancelar" regrese al conteo. Sin diferencia, o pendiente, "".

    Ejemplo, con el mock (conteo 2, Omeprazol 58 contra 59):
        "/inventario/bajas/?origen=1&medicamento=5&cantidad=1"
        "&nota=Diferencia+del+conteo+%232&volver=%2Fconteos%2F2%2F"
    """
    diferencia = renglon.diferencia
    if not diferencia:  # None (pendiente) o 0 (cuadra)
        return ""
    nota = nota_de_resolucion(conteo)
    if diferencia < 0:
        ruta = reverse("inventario:baja")
        datos = {"origen": conteo.entidad_id, "medicamento": renglon.medicamento.pk,
                 "cantidad": dosis(-diferencia), "nota": nota}
    else:
        if not (conteo.entidad.activa and renglon.medicamento.activo):
            return ""
        ruta = reverse("inventario:entrada")
        datos = {"destino": conteo.entidad_id, "medicamento": renglon.medicamento.pk,
                 "cantidad": dosis(diferencia), "origen_entrada": "OTRO",
                 "entregado_por": f"Conteo físico #{conteo.pk}", "nota": nota}
    return f"{ruta}?{urlencode({**datos, 'volver': volver})}"


def nota_de_resolucion(conteo) -> str:
    """La nota de los Movimientos que resuelven sus diferencias: "Diferencia del conteo #2"."""
    return f"Diferencia del conteo #{conteo.pk}"
```

Agrega al principio del módulo `from urllib.parse import urlencode` y `from django.urls import reverse`.

> **Superado en parte** por los ajustes de la parte 2 (sección 0.6, `tk-07-ajustes-revision-2` y `-3`): `movimientos_del_conteo` devuelve `dict[int, list[Resolucion]]` (id, tipo y cantidad) y cuenta solo las bajas de la Entidad y las entradas a la Entidad. El código de abajo es el de la parte 2 original.

**4.4 `movimientos_del_conteo`** (al final de `apps/conteos/selectors.py`; revisión de `f064942`, m7). Un renglón no sabe si su diferencia ya se resolvió, y "Registrar baja" se podía pulsar 2 veces. Con esta lectura, el renglón dice "Ya registrado: #29" junto al botón:

```python
def movimientos_del_conteo(*, conteo: ConteoFisico) -> dict[int, list[int]]:
    """Los Movimientos que resuelven diferencias del conteo, por Medicamento: {id: [ids]}.

    Son los de la Entidad del conteo con la nota que pone url_para_resolver ("Diferencia del
    conteo #2"), registrados desde que se inició el conteo y sin corregir. Uno corregido no
    cuenta: su corrección (con la nota "Corrige el movimiento N" de services.corregir) lo
    anula, y la diferencia vuelve a estar sin resolver (revisión de 5e7d800, m4). Es una
    ayuda: si el usuario cambió la nota en el formulario, el Movimiento no aparece aquí, pero
    sí en el historial. Una consulta, por los índices de Entidad de la consulta c (sin N+1).

    Ejemplo, con el mock y una baja de 1 Omeprazol del Hogar con esa nota:
        movimientos_del_conteo(conteo=conteo_2)   # {5: [29]}; tras corregir la 29: {}
    """
    filas = (
        Movimiento.objects.filter(
            Q(entidad_origen_id=conteo.entidad_id) | Q(entidad_destino_id=conteo.entidad_id),
            nota=f"Diferencia del conteo #{conteo.pk}",
            fecha_hora__gte=conteo.creado_en,
            correcciones__isnull=True,  # corrige_a, related_name="correcciones" (TK-01)
        )
        .order_by("id")
        .values_list("medicamento_id", "id")
    )
    resueltos: dict[int, list[int]] = {}
    for medicamento_id, movimiento_id in filas:
        resueltos.setdefault(medicamento_id, []).append(movimiento_id)
    return resueltos
```

> Agrega arriba `from apps.inventario.models import Movimiento`: `conteos` ya importa de `inventario` (`normalizar`, `Existencia`), y la dependencia va en un solo sentido (`inventario` nunca importa de `conteos`). El texto de la nota se repite aquí y en `nota_de_resolucion`: si cambia uno sin el otro, `test_movimientos_del_conteo` falla.

```bash
dtest apps/conteos/tests/test_formularios.py apps/conteos/tests/test_templatetags.py \
      apps/conteos/tests/test_selectors.py apps/inventario/tests/test_formularios.py -q
```

### Paso 5. Las vistas y las URLs (≈ 2 h)

> **Superado en parte** por los ajustes de la parte 2 (sección 0.6, `tk-07-ajustes-revision-2` y `-3`): `Fila.resuelto_con` es `list[Resolucion]`, `Fila` lleva además `resumen`, `fila()` acepta `con_campo`, `ConteoMixin.resuelto_con()` elige por el signo y pide `view_movimiento`, el cierre recibe `filas_capturadas`, y los formularios de TK-04 aceptan `siguiente`.

`apps/conteos/views.py` (nuevo). Lee en orden: primero las piezas comunes y después cada vista.

```python
"""Pantallas del conteo físico (HU-03; readme, sección 6, TK-07).

Sin lógica de negocio: leen con conteos/selectors.py e inventario/selectors.py y escriben solo
con conteos/services.py (ADR-0011). Cada petición llama al servicio una sola vez: una
transacción por operación, así el bloqueo de la fila del conteo nunca se combina con otro
(pendiente de TK-06, nit 3). El conteo no ajusta Existencias (ADR-0015): cada diferencia se
resuelve con un formulario de TK-04 prellenado por la URL (punto de integración 15).
"""

from dataclasses import dataclass, field
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.functional import cached_property
from django.views.generic import FormView, ListView, TemplateView
from django_htmx.http import reswap, retarget

from apps.catalogo.models import Medicamento
from apps.inventario.selectors import historial_movimientos
from apps.inventario.templatetags.inventario_extras import dosis
from apps.vistas import FormularioHtmxMixin, HtmxLoginMixin, PaginaToleranteMixin, SinCacheMixin

from . import services
from .exceptions import ConteoCerrado, ConteoEnProceso, DatoInvalido, ErrorConteo
from .forms import (
    AgregarMedicamentoForm,
    CapturaForm,
    CierreForm,
    FiltroConteosForm,
    IniciarConteoForm,
)
from .models import ConteoFisico
from .selectors import Renglon, listar_conteos, movimientos_del_conteo, renglones_del_conteo
from .templatetags.conteos_extras import periodo, url_para_resolver

# La captura crea el renglón o lo recaptura: pide los 2 permisos (punto de integración 18)
PERMISOS_CAPTURA = ("conteos.add_detalleconteo", "conteos.change_detalleconteo")
MOVIMIENTOS_DEL_RENGLON = 50  # el resto, en el historial completo


@dataclass(frozen=True)
class Fila:
    """Lo que dibujan _renglon.html, _captura_form.html y _resultado.html: el renglón del
    selector, su campo de captura (None si no se puede capturar), el enlace que resuelve su
    diferencia ("" si no hay o no se puede) y los Movimientos que ya la resolvieron."""

    renglon: Renglon
    form: CapturaForm | None = None
    url_resolver: str = ""
    resuelto_con: list[int] = field(default_factory=list)


class ConteoMixin:
    """El conteo de la URL, leído de la base en cada petición, y cómo se dibuja un renglón."""

    @cached_property
    def conteo(self) -> ConteoFisico:
        # Se evalúa después de PermissionRequiredMixin.dispatch: sin permiso, 403 aunque el
        # conteo no exista (como la corrección de TK-04)
        return get_object_or_404(
            ConteoFisico.objects.select_related("entidad__residente", "usuario"),
            pk=self.kwargs["pk"],
        )

    @cached_property
    def resueltos(self) -> dict[int, list[int]]:
        return movimientos_del_conteo(conteo=self.conteo)  # una consulta por petición

    def url_detalle(self) -> str:
        return reverse("conteos:detalle", args=[self.conteo.pk])

    def puede_capturar(self) -> bool:
        # Ayuda de interfaz: el servicio vuelve a validar que el conteo siga EN_PROCESO
        return self.conteo.estado == ConteoFisico.Estado.EN_PROCESO and self.request.user.has_perms(
            PERMISOS_CAPTURA
        )

    def conteo_cerrado(self, mensaje: str):
        """Otro usuario lo cerró: esta pantalla ya no sirve; al detalle, de solo lectura."""
        messages.error(self.request, mensaje)
        return self.redirigir(self.url_detalle())

    def fila(self, renglon: Renglon, form: CapturaForm | None = None) -> Fila:
        if form is None and self.puede_capturar():
            form = CapturaForm(
                auto_id=CapturaForm.id_del_renglon(renglon.medicamento.pk),
                initial={
                    "medicamento": renglon.medicamento.pk,
                    "cantidad_fisica": dosis(renglon.cantidad_fisica),  # "" si es pendiente
                },
            )
        url = ""
        if self.request.user.has_perm("inventario.add_movimiento"):
            url = url_para_resolver(renglon=renglon, conteo=self.conteo, volver=self.url_detalle())
        return Fila(
            renglon=renglon,
            form=form,
            url_resolver=url,
            resuelto_con=self.resueltos.get(renglon.medicamento.pk, []),
        )


class ListaConteosView(
    SinCacheMixin,
    HtmxLoginMixin,
    PaginaToleranteMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
    ListView,
):
    """Conteos del período más reciente al más antiguo, con filtros en vivo (los 2 grupos)."""

    permission_required = "conteos.view_conteofisico"
    paginate_by = 20
    context_object_name = "conteos"

    def get(self, request, *args, **kwargs):
        self.form = FiltroConteosForm(request.GET)
        self.form.is_valid()  # un filtro inválido se ignora, como en el historial de TK-04
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        datos = self.form.cleaned_data
        return listar_conteos(entidad=datos.get("entidad"), estado=datos.get("estado") or None)

    def get_template_names(self):
        if self.es_fragmento():
            return ["conteos/_lista_resultados.html"]
        return ["conteos/lista.html"]

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.form, **kwargs)


class IniciarConteoView(
    SinCacheMixin, FormularioHtmxMixin, LoginRequiredMixin, PermissionRequiredMixin, FormView
):
    """Iniciar un conteo (HU-03, paso 1). Al guardar, al detalle del conteo nuevo (PRG)."""

    permission_required = "conteos.add_conteofisico"
    form_class = IniciarConteoForm
    template_name = "conteos/iniciar.html"
    fragmento = "conteos/_iniciar_form.html"
    conteo_abierto = None  # el id de ConteoEnProceso, para el enlace "Abrir el conteo #2"

    def get_initial(self):
        # Por omisión, del 1 del mes a hoy; la lista prellena la Entidad (?entidad=101)
        hoy = timezone.localdate()
        inicial = {"periodo_inicio": hoy.replace(day=1), "periodo_fin": hoy}
        campos = self.get_form_class().base_fields
        inicial.update({nombre: v for nombre, v in self.request.GET.items() if nombre in campos})
        return inicial

    def get_context_data(self, **kwargs):
        return super().get_context_data(conteo_abierto=self.conteo_abierto, **kwargs)

    def form_valid(self, form):
        try:
            conteo = services.iniciar_conteo(usuario=self.request.user, **form.cleaned_data)
        except ConteoEnProceso as error:
            self.conteo_abierto = error.conteo_id
            form.add_error(None, error.mensaje)
            return self.form_invalid(form)
        except DatoInvalido as error:
            form.add_error(error.campo if error.campo in form.fields else None, error.mensaje)
            return self.form_invalid(form)
        messages.success(
            self.request, f"Conteo #{conteo.pk} iniciado: {conteo.entidad}, {periodo(conteo)}."
        )
        return self.redirigir(reverse("conteos:detalle", args=[conteo.pk]))


class DetalleConteoView(
    SinCacheMixin, HtmxLoginMixin, ConteoMixin, LoginRequiredMixin, PermissionRequiredMixin,
    TemplateView,
):
    """El conteo: encabezado, renglones (a ciegas los pendientes), agregar y cerrar.

    Las 2 consultas de renglones_del_conteo no van en una lectura consistente: si otro usuario
    confirma una captura entre las 2, ese Medicamento sale como pendiente en esta respuesta (no
    se duplica ni muestra lo registrado) y la siguiente petición lo corrige. Se acepta (design,
    decisión 4; revisión acotada de 24c6695, nit 4).
    """

    permission_required = "conteos.view_conteofisico"
    template_name = "conteos/detalle.html"

    def get_context_data(self, **kwargs):
        filas = [self.fila(r) for r in renglones_del_conteo(conteo=self.conteo)]
        return super().get_context_data(
            conteo=self.conteo,
            cerrado=self.conteo.estado == ConteoFisico.Estado.CERRADO,  # presentación
            filas=filas,
            url_detalle=self.url_detalle(),
            puede_capturar=self.puede_capturar(),
            form_agregar=AgregarMedicamentoForm(conteo=self.conteo) if self.puede_capturar() else None,
            **kwargs,
        )


class CapturaBaseView(
    SinCacheMixin, FormularioHtmxMixin, ConteoMixin, LoginRequiredMixin, PermissionRequiredMixin,
    FormView,
):
    """Base de la captura de un renglón y de agregar un Medicamento: las 2 llaman a
    services.capturar_renglon una sola vez."""

    permission_required = PERMISOS_CAPTURA
    template_name = "conteos/formulario.html"  # la página sin HTMX incluye self.fragmento

    def cerrado(self) -> bool:
        return self.conteo.estado == ConteoFisico.Estado.CERRADO

    def get(self, request, *args, **kwargs):
        # En un conteo cerrado no se dibuja un campo que ya no sirve (revisión de f064942, m10)
        if self.cerrado():
            return self.conteo_cerrado(ConteoCerrado(conteo_id=self.conteo.pk).mensaje)
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        # Ayuda de interfaz, como en get(): el servicio lo vuelve a validar con el bloqueo
        if self.cerrado():
            return self.conteo_cerrado(ConteoCerrado(conteo_id=self.conteo.pk).mensaje)
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            conteo=self.conteo, url_detalle=self.url_detalle(), fragmento=self.fragmento, **kwargs
        )

    def form_valid(self, form):
        try:
            detalle = services.capturar_renglon(conteo=self.conteo, **form.cleaned_data)
        except ConteoCerrado as error:  # otro usuario lo cerró entre la lectura y el bloqueo
            return self.conteo_cerrado(error.mensaje)
        except DatoInvalido as error:
            form.add_error(error.campo if error.campo in form.fields else None, error.mensaje)
            return self.form_invalid(form)
        return self.capturado(detalle)


class CapturarRenglonView(CapturaBaseView):
    """Captura o recaptura un renglón (HU-03, paso 2).

    Con HTMX, guardar responde solo <div id="resultado-N">: el <form> no se toca, así el foco
    y la petición que espera en la cola (hx-sync) siguen ahí (revisión de f064942, M1 y M2). Un
    error responde el <form> con el error, en lugar del de la página (HX-Retarget), y el foco
    vuelve al campo. La primera captura correcta después de un error (campo habia_error)
    responde el <form> limpio y el resultado fuera de banda. Sin HTMX, PRG al renglón.
    """

    form_class = CapturaForm
    fragmento = "conteos/_renglon.html"

    def get(self, request, *args, **kwargs):
        # Ruta de solo POST: un GET (el "next" del login tras vencer la sesión) va al detalle
        return redirect("conteos:detalle", pk=self.kwargs["pk"])

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        medicamento = self.request.POST.get("medicamento", "")
        if medicamento.isascii() and medicamento.isdigit():  # "²" o "١" no llegan a un id
            kwargs["auto_id"] = CapturaForm.id_del_renglon(medicamento)
        return kwargs

    def renglon_actual(self, medicamento: Medicamento) -> Renglon:
        """El renglón como está en la base, para volver a dibujarlo con el error."""
        renglones = renglones_del_conteo(conteo=self.conteo)
        return next(
            (r for r in renglones if r.medicamento.pk == medicamento.pk),
            Renglon(medicamento=medicamento),
        )

    def responder_formulario(self, contexto, medicamento_id: int, plantilla: str):
        """La plantilla en lugar del <form id="captura-N"> de la página (HX-Retarget)."""
        respuesta = render(self.request, plantilla, contexto)
        retarget(respuesta, f"#captura-{medicamento_id}")
        reswap(respuesta, "outerHTML")
        return respuesta

    def form_invalid(self, form):
        if "medicamento" in form.errors:  # solo con un POST alterado: no hay renglón que dibujar
            return HttpResponseBadRequest("Medicamento inválido.")
        renglon = self.renglon_actual(form.cleaned_data["medicamento"])
        contexto = self.get_context_data(form=form, fila=self.fila(renglon, form))
        if not self.es_fragmento():
            return self.render_to_response(contexto)  # formulario.html, con el renglón
        return self.responder_formulario(
            contexto, renglon.medicamento.pk, "conteos/_captura_form.html"
        )

    def capturado(self, detalle):
        if not self.es_fragmento():
            return redirect(f"{self.url_detalle()}#renglon-{detalle.medicamento_id}")
        renglon = Renglon(
            medicamento=detalle.medicamento,
            cantidad_fisica=detalle.cantidad_fisica,
            cantidad_sistema=detalle.cantidad_sistema,
            diferencia=detalle.diferencia,
        )
        if "habia_error" not in self.request.POST:
            # Lo normal: solo el resultado (hx-target="#resultado-N" del <form>)
            return render(
                self.request, "conteos/_resultado.html", self.get_context_data(fila=self.fila(renglon))
            )
        contexto = self.get_context_data(fila=self.fila(renglon), oob=True)
        return self.responder_formulario(
            contexto, detalle.medicamento_id, "conteos/_captura_corregida.html"
        )


class AgregarMedicamentoView(CapturaBaseView):
    """Agrega un Medicamento que está en el anaquel sin estar registrado (registrado 0)."""

    form_class = AgregarMedicamentoForm
    fragmento = "conteos/_agregar_form.html"

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "conteo": self.conteo}

    def capturado(self, detalle):
        messages.success(
            self.request,
            f"{detalle.medicamento} agregado al conteo #{self.conteo.pk}: "
            f"{dosis(detalle.cantidad_fisica)} contadas, {dosis(detalle.cantidad_sistema)} registradas.",
        )
        if self.es_fragmento():
            # El <form> de agregar está en el detalle: HX-Redirect a /conteos/2/#renglon-13 solo
            # movería la página al ancla, sin recargarla, y el renglón nuevo no aparecería
            # (revisión de 5e7d800, M-A). Sin el ancla, el navegador sí recarga el detalle
            return self.redirigir(self.url_detalle())
        return self.redirigir(f"{self.url_detalle()}#renglon-{detalle.medicamento_id}")


class CierreConteoView(
    SinCacheMixin, FormularioHtmxMixin, ConteoMixin, LoginRequiredMixin, PermissionRequiredMixin,
    FormView,
):
    """Confirmación (GET) y cierre (POST) del conteo (HU-03, paso 5)."""

    permission_required = "conteos.change_conteofisico"
    form_class = CierreForm
    template_name = "conteos/cierre.html"
    fragmento = "conteos/_cierre.html"

    def get_context_data(self, **kwargs):
        renglones = renglones_del_conteo(conteo=self.conteo)
        return super().get_context_data(
            conteo=self.conteo,
            capturados=[r for r in renglones if not r.pendiente],
            pendientes=[r for r in renglones if r.pendiente],
            con_diferencia=sum(1 for r in renglones if r.diferencia),
            url_detalle=self.url_detalle(),
            **kwargs,
        )

    def form_valid(self, form):
        try:
            services.cerrar_conteo(conteo=self.conteo)
        except ErrorConteo as error:  # ConteoSinRenglones o ConteoCerrado
            form.add_error(None, error.mensaje)
            self.__dict__.pop("conteo", None)  # dibuja el estado actual (otro pudo cerrarlo)
            return self.form_invalid(form)
        messages.success(
            self.request,
            f"Conteo #{self.conteo.pk} cerrado. Las Existencias no cambiaron: "
            "resuelve cada diferencia con una baja o una entrada.",
        )
        return self.redirigir(self.url_detalle())


class MovimientosDelPeriodoView(
    SinCacheMixin, HtmxLoginMixin, ConteoMixin, LoginRequiredMixin, PermissionRequiredMixin,
    TemplateView,
):
    """Los Movimientos de la Entidad y el Medicamento de un renglón dentro del período del
    conteo (HU-03, paso 3; consulta c de la sección 3.3). Con HTMX, solo la lista."""

    permission_required = ("conteos.view_conteofisico", "inventario.view_movimiento")

    def get_template_names(self):
        if self.es_fragmento():
            return ["conteos/_movimientos.html"]
        return ["conteos/movimientos.html"]

    def get_context_data(self, **kwargs):
        medicamento = get_object_or_404(
            Medicamento.objects.select_related("presentacion"), pk=self.kwargs["medicamento_id"]
        )
        entidad = self.conteo.entidad
        # El global del módulo, leído en cada petición. Se pide uno de más para saber si hay más
        # sin un count() aparte: sigue siendo una sola consulta (revisión de db36a5b, m5)
        tope = MOVIMIENTOS_DEL_RENGLON
        movimientos = list(
            historial_movimientos(
                entidad=entidad,
                medicamento=medicamento,
                desde=self.conteo.periodo_inicio,
                hasta=self.conteo.periodo_fin,
            )[: tope + 1]
        )
        return super().get_context_data(
            conteo=self.conteo,
            entidad=entidad,  # _detalle_movimiento.html lo usa para "De" o "Para"
            medicamento=medicamento,
            movimientos=movimientos[:tope],
            hay_mas=len(movimientos) > tope,
            tope=tope,
            url_historial=f"{reverse('inventario:historial')}?"
            f"{urlencode({'entidad': entidad.pk, 'medicamento': medicamento.pk})}",
            url_detalle=self.url_detalle(),
            **kwargs,
        )
```

**En la parte 1** (sección 0.6), `views.py` no puede nombrar nada de la parte 2: las anotaciones de tipo de una `dataclass` y de un método se evalúan al cargar el módulo (el archivo no usa `from __future__ import annotations`), así que `CapturaForm | None` daría `NameError` sin su import (revisión de `77be9b3`, menor 3). Sus imports y sus piezas comunes son estas, y ruff avisa si sobra algo:

```python
from dataclasses import dataclass, field
from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.functional import cached_property
from django.views.generic import ListView, TemplateView

from apps.catalogo.models import Medicamento
from apps.inventario.selectors import historial_movimientos
from apps.vistas import HtmxLoginMixin, PaginaToleranteMixin, SinCacheMixin

from .forms import FiltroConteosForm
from .models import ConteoFisico
from .selectors import Renglon, listar_conteos, renglones_del_conteo

MOVIMIENTOS_DEL_RENGLON = 50


@dataclass(frozen=True)
class Fila:
    """Lo que dibujan _renglon.html y _resultado.html. La parte 2 agrega el campo form."""

    renglon: Renglon
    url_resolver: str = ""
    resuelto_con: list[int] = field(default_factory=list)


class ConteoMixin:
    """El conteo de la URL, leído de la base en cada petición, y cómo se dibuja un renglón."""

    @cached_property
    def conteo(self) -> ConteoFisico:
        return get_object_or_404(
            ConteoFisico.objects.select_related("entidad__residente", "usuario"),
            pk=self.kwargs["pk"],
        )

    def url_detalle(self) -> str:
        return reverse("conteos:detalle", args=[self.conteo.pk])

    def fila(self, renglon: Renglon) -> Fila:
        return Fila(renglon=renglon)  # parte 2: el campo, url_resolver y resuelto_con
```

`ListaConteosView` y `MovimientosDelPeriodoView` son las de arriba, sin cambios. `DetalleConteoView` pasa al contexto solo `conteo`, `cerrado`, `filas` y `url_detalle`. `_renglon.html` se escribe completo desde la parte 1, con la rama `{% if fila.form %}`: `fila.form` no existe, la plantilla lo toma como vacío y dibuja la rama de solo lectura. Un pendiente deja vacía la columna del campo, que en el celular suma el espacio de `g-2`; se acepta, porque la parte 2 la llena (revisión de `d63a608`, *nit*). La parte 2 agrega sus imports (los del bloque completo de arriba), `form: CapturaForm | None = None` a `Fila` (antes de `url_resolver`), y reemplaza `fila()` y el contexto del detalle por los de arriba.

`apps/conteos/urls.py` (nuevo):

```python
"""Rutas del conteo físico (TK-07). La app se incluye en la raíz del proyecto."""

from django.urls import path

from .views import (
    AgregarMedicamentoView,
    CapturarRenglonView,
    CierreConteoView,
    DetalleConteoView,
    IniciarConteoView,
    ListaConteosView,
    MovimientosDelPeriodoView,
)

app_name = "conteos"
urlpatterns = [
    path("conteos/", ListaConteosView.as_view(), name="lista"),
    path("conteos/nuevo/", IniciarConteoView.as_view(), name="iniciar"),
    path("conteos/<int:pk>/", DetalleConteoView.as_view(), name="detalle"),
    path("conteos/<int:pk>/renglones/", CapturarRenglonView.as_view(), name="captura"),
    path("conteos/<int:pk>/renglones/nuevo/", AgregarMedicamentoView.as_view(), name="agregar"),
    path("conteos/<int:pk>/cierre/", CierreConteoView.as_view(), name="cierre"),
    path(
        "conteos/<int:pk>/movimientos/<int:medicamento_id>/",
        MovimientosDelPeriodoView.as_view(),
        name="movimientos",
    ),
]
```

En `config/urls.py`, después de la línea de `apps.inventario.urls`:

```python
    path("", include("apps.conteos.urls")),
```

| Nombre | Ruta | Métodos | Permiso |
|---|---|---|---|
| `conteos:lista` | `/conteos/?entidad=&estado=&page=` | GET | `view_conteofisico` |
| `conteos:iniciar` | `/conteos/nuevo/?entidad=` | GET, POST | `add_conteofisico` |
| `conteos:detalle` | `/conteos/<id>/` | GET | `view_conteofisico` |
| `conteos:captura` | `/conteos/<id>/renglones/` | POST (un GET redirige al detalle) | `add_detalleconteo` y `change_detalleconteo` |
| `conteos:agregar` | `/conteos/<id>/renglones/nuevo/` | GET, POST | `add_detalleconteo` y `change_detalleconteo` |
| `conteos:cierre` | `/conteos/<id>/cierre/` | GET, POST | `change_conteofisico` |
| `conteos:movimientos` | `/conteos/<id>/movimientos/<medicamento_id>/` | GET | `view_conteofisico` y `inventario.view_movimiento` |

> Son rutas de pantalla, no de la API: `openapi.yaml` describe `/api/v1/conteos` (V2), que no se implementa aquí.

```bash
dtest apps/conteos -q -m "not e2e"   # permisos y redirecciones en verde; HTML: TemplateDoesNotExist
```

### Paso 6. Las plantillas (≈ 2.5 h)

Reglas para todas: heredan `base.html`, sin `<script>` propio ni atributos `on...=` ni `style=` (CSP, ADR-0002), un `<label for>` por campo, `data-test` en lo que leen los tests y fechas con los filtros del paso 4. Los formularios llevan `{% csrf_token %}`, `method` y `action` (funcionan sin HTMX), `hx-sync` contra el doble envío y `novalidate` (los errores los da el servidor).

> **Superado en parte** por los ajustes de la parte 2 (sección 0.6, `tk-07-ajustes-revision-2` y `-3`): `_resultado.html` dice "Ya registrado: #29 (1 dosis)" y, debajo, "Movimientos registrados: 1 de 1 dosis · completo" (`data-test="registrado"`).

**6.1 El renglón: `_renglon.html`, `_captura_form.html` y `_resultado.html`.** El `<li>` no se reemplaza nunca con HTMX: al guardar cambia `#resultado-N`, y con un error, `#captura-N` (sección 0.3).

`conteos/_renglon.html`:

```django
{% load inventario_extras %}
{# Un renglón del conteo (TK-07). Un pendiente no muestra lo registrado: el Renglon no lo trae #}
{# (conteo a ciegas, HU-03). Cuadrícula: tarjeta en el celular y columnas desde 768 px (ADR-0028) #}
{% with r=fila.renglon m=fila.renglon.medicamento %}
  <li class="list-group-item renglon-conteo"
      id="renglon-{{ m.pk }}"
      data-test="renglon"
      data-medicamento="{{ m.pk }}">
    <div class="row g-2 align-items-center">
      <div class="col-12 col-md-4 text-break">
        <span class="fw-semibold">{{ m }}</span> <span class="text-body-secondary">{{ m.presentacion }}</span>
        {% if not m.activo %}<span class="badge text-bg-secondary" data-test="dado-de-baja">Dado de baja</span>{% endif %}
      </div>
      <div class="col-12 col-md-3">
        {% if fila.form %}
          {% include "conteos/_captura_form.html" %}
        {% elif not r.pendiente %}
          <span class="etiqueta">Contadas: </span><span data-test="contadas">{{ r.cantidad_fisica|dosis }}</span>
        {% endif %}
      </div>
      {% include "conteos/_resultado.html" %}
    </div>
    <div id="movimientos-{{ m.pk }}" aria-live="polite"></div>
  </li>
{% endwith %}
```

`conteos/_captura_form.html` (también es la respuesta de un error):

```django
{# El campo de un renglón. HTMX no lo reemplaza al guardar: el foco y la cola siguen aquí. #}
{# Con un error, la vista lo devuelve con HX-Retarget: #captura-N. Su <input> y su botón #}
{# tienen id, para que HTMX les devuelva el foco cuando sí se reemplaza #}
{% with r=fila.renglon m=fila.renglon.medicamento f=fila.form %}
  <form id="captura-{{ m.pk }}"
        class="captura d-flex flex-wrap gap-2"
        data-medicamento="{{ m }}"
        method="post"
        action="{% url 'conteos:captura' conteo.pk %}"
        hx-post="{% url 'conteos:captura' conteo.pk %}"
        hx-target="#resultado-{{ m.pk }}"
        hx-swap="outerHTML"
        hx-trigger="change, submit"
        hx-sync="this:queue last"
        novalidate>
    {% csrf_token %}
    {{ f.medicamento }}
    {% if f.errors %}<input type="hidden" name="habia_error" value="1">{% endif %}
    <label class="etiqueta" for="{{ f.cantidad_fisica.auto_id }}">Contadas<span class="visually-hidden"> de {{ m }}</span></label>
    {{ f.cantidad_fisica }}
    <button type="submit" id="renglon-{{ m.pk }}-guardar" class="btn btn-outline-primary">Guardar</button>
    {% if f.cantidad_fisica.errors %}
      <div id="error-{{ f.cantidad_fisica.auto_id }}" class="w-100" role="alert">
        {% for error in f.cantidad_fisica.errors %}
          <div class="invalid-feedback d-block" data-test="error-cantidad_fisica">{{ error }}</div>
        {% endfor %}
      </div>
    {% endif %}
  </form>
{% endwith %}
```

`conteos/_resultado.html` (la respuesta al guardar; con `oob`, va fuera de banda):

```django
{% load conteos_extras inventario_extras %}
{% with r=fila.renglon m=fila.renglon.medicamento %}
  <div id="resultado-{{ m.pk }}"
       class="col-12 col-md-5 d-flex flex-wrap align-items-center gap-2"
       {% if oob %}hx-swap-oob="true"{% endif %}>
    {% if r.pendiente %}
      {# La marca va aquí y no en el <li>: al guardar, este <div> se reemplaza y la marca se va #}
      <span class="text-body-secondary" data-test="pendiente">Pendiente de contar</span>
    {% else %}
      <span><span class="etiqueta">Registradas: </span><span data-test="registradas">{{ r.cantidad_sistema|dosis }}</span></span>
      <span class="badge {{ r.diferencia|clase_diferencia }}" data-test="diferencia">{{ r.diferencia|con_signo }} · {{ r.diferencia|resultado }}</span>
    {% endif %}
    {% if r.diferencia %}
      <span class="acciones-conteo d-flex flex-wrap gap-2">
        {% if fila.url_resolver %}
          <a class="btn btn-sm btn-outline-danger" href="{{ fila.url_resolver }}" data-test="resolver">
            {% if r.diferencia < 0 %}Registrar baja{% else %}Registrar entrada{% endif %}
          </a>
        {% endif %}
        {% if perms.inventario.view_movimiento %}
          <a class="btn btn-sm btn-outline-secondary"
             href="{% url 'conteos:movimientos' conteo.pk m.pk %}"
             hx-get="{% url 'conteos:movimientos' conteo.pk m.pk %}"
             hx-target="#movimientos-{{ m.pk }}"
             data-test="ver-movimientos">Movimientos del período</a>
        {% endif %}
      </span>
      {% if fila.resuelto_con %}
        <span class="small text-body-secondary" data-test="resuelto-con">
          Ya registrado:
          {% for id in fila.resuelto_con %}#{{ id }}{% if not forloop.last %}, {% endif %}{% endfor %}
        </span>
      {% endif %}
    {% endif %}
  </div>
{% endwith %}
```

`conteos/_captura_corregida.html`, la primera captura correcta después de un error: `{% include "conteos/_captura_form.html" %}{% include "conteos/_resultado.html" %}`. La vista la responde con `HX-Retarget: #captura-N` y `oob=True`, así el `<form>` vuelve limpio y el resultado llega fuera de banda.

> El `<label>` dice "Contadas" a la vista y "Contadas de Omeprazol 20 mg" al lector de pantalla (el resto va en `visually-hidden`): en el celular, el nombre ya está arriba y no se repite. Desde 768 px, la clase `etiqueta` (paso 8) oculta también "Contadas", porque ahí se ve la fila de encabezados. "Ya registrado: #29" sale de `movimientos_del_conteo` (paso 4.4): avisa que la diferencia ya tiene un Movimiento con la nota del conteo y sin corregir, y el botón sigue, porque a veces hace falta otro.

**6.2 El detalle, `conteos/detalle.html`:**
- Título "Conteo #2 · {{ conteo.entidad }}"; debajo, "Período: {{ conteo|periodo }}" (sin `capfirst`: así quedó en la parte 1), el estado como *badge* ("En proceso" o "Cerrado"), quién contó y, si está cerrado, "cerrado el {{ conteo.cerrado_en|fecha_hora_larga }}". La nota, si la hay (`data-test="nota"`, `text-break`).
- Con `puede_capturar`, una línea de ayuda: "Escribe cuántas dosis hay en el anaquel. Cada renglón se guarda al salir del campo, y lo registrado aparece después de capturarlo."
- La fila de encabezados (`data-test="encabezados"`), solo si hay renglones, solo desde 768 px y oculta al lector de pantalla (`d-none d-md-flex`, `aria-hidden="true"`): Medicamento, Contadas y "Registradas y diferencia" (3 columnas, porque `_resultado.html` es una sola `col-md-5`). El estado se elige con `cerrado`, del contexto, no comparando `conteo.estado` con una cadena.
- `<ul class="list-group mb-3" id="renglones">` con `{% include "conteos/_renglon.html" %}` por cada `fila`. Sin renglones (una Entidad sin ningún saldo): "No hay medicamentos registrados de esta entidad. Agrega los que encuentres en el anaquel."
- Con `form_agregar`: `{% include "conteos/_agregar_form.html" with form=form_agregar %}`, bajo el título "¿Encontraste un medicamento que no está en la lista?".
- Los botones, dentro de `<div class="acciones-conteo d-flex flex-wrap gap-2">` (44 px, paso 8): "Cerrar conteo" (a `conteos:cierre`, solo si está `EN_PROCESO` y con `perms.conteos.change_conteofisico`) y "Volver a la lista". Lo mismo vale para todos los botones y enlaces con forma de botón de las pantallas del conteo que no estén en un formulario: "Iniciar conteo" en la lista, "Volver al conteo" en `formulario.html`, el cierre y los movimientos del período, y "Ver el historial completo".
- Un conteo cerrado no tiene ningún campo, ni "Agregar", ni "Cerrar conteo". Sí conserva "Registrar baja/entrada" y "Movimientos del período" en los renglones con diferencia: resolver no modifica el conteo, registra un Movimiento (HU-03, paso 5: cerrar no exige resolver).

**6.3 `conteos/_agregar_form.html`**: como `_movimiento_form.html` de TK-04 (`id="formulario-agregar"`, clase `formulario-conteo`, `hx-post` a `conteos:agregar`, `hx-target="this"`, `hx-swap="outerHTML"`, `hx-sync="this:drop"`, `hx-disabled-elt`), con los campos `medicamento` y `cantidad_fisica` y el botón "Agregar". `formulario.html` es la página sin HTMX de la captura y de agregar: título "Conteo #N", `{% include fragmento %}` (dentro de un `<ul class="list-group">` si es el renglón) y "Volver al conteo".

**6.4 Iniciar, `conteos/iniciar.html` y `_iniciar_form.html`**: como `movimiento_form.html` y `_movimiento_form.html` de TK-04 (`id="formulario-conteo"`, clase `formulario-conteo`). Si hay `conteo_abierto`, el aviso general lleva además el enlace "Abrir el conteo #{{ conteo_abierto }}" (`data-test="abrir-conteo"`). "Cancelar" lleva a la lista.

**6.5 La lista, `conteos/lista.html` y `_lista_resultados.html`**, como `historial.html` y `_historial_resultados.html` de TK-04:
- Filtros en vivo (`id="filtro-conteos"`, `hx-get`, `hx-target="#resultados-conteos"`, `hx-push-url="true"`, `hx-sync="this:replace"`, `hx-trigger="change, submit"`, y el botón "Ver" en `<noscript>`).
- Con `perms.conteos.add_conteofisico`, el botón "Iniciar conteo", que lleva la Entidad del filtro si hay una (`?entidad=101`).
- Escritorio: tabla con Conteo (`#2`, enlace al detalle), Residente u Hogar, Período (`{{ c|periodo }}`), Estado, Capturados (`c.renglones`, `data-test="capturados"`), Con diferencia (`c.con_diferencia`, `data-test="con-diferencia"`) y Contó. Celular: una tarjeta `list-group-item` por conteo, con lo mismo. Cada renglón con `data-test="conteo"` y `data-conteo="{{ c.pk }}"`.
- Sin resultados: "No hay conteos con estos filtros."; paginación de 20, igual que el historial.

**6.6 El cierre, `conteos/cierre.html` y `_cierre.html`** (`<div id="cierre">`), como la corrección de TK-04:
- `EN_PROCESO`: "Se cerrará el conteo #2 de {{ conteo.entidad }}, {{ conteo|periodo }}, con 3 medicamentos contados (1 con diferencia)." Debajo, **la lista de lo contado con su cifra** (`data-test="contados"`: "Aspirina Protect 100 mg: 58", "Omeprazol 20 mg: 58 (−1 · Faltante)"...), para que el operador vea si falta la última captura (sección 0.3, m5). Si hay `pendientes`: "Quedan sin contar: Losartán 50 mg, Tempra 160 mg / 5 ml." (`data-test="sin-contar"`) y "Al cerrarlo ya no se podrán contar." Después: "Las Existencias no cambian: cada diferencia se resuelve con una baja o una entrada." El formulario (`hx-post`, `hx-target="#cierre"`, `hx-swap="outerHTML"`, `hx-sync="this:drop"`, `hx-disabled-elt`) con "Cerrar conteo" y "Cancelar" (al detalle).
- `CERRADO` (también después de un `ConteoCerrado`): "El conteo #2 ya está cerrado." en `role="alert"` con `tabindex="-1"` y `autofocus`, y "Volver al conteo", sin formulario.
- El error general (`ConteoSinRenglones`) arriba del formulario, con el foco (paso 7).

**6.7 Los movimientos del período, `conteos/movimientos.html` y `_movimientos.html`**: el título "Movimientos de {{ medicamento }} de {{ entidad }}, {{ conteo|periodo }}"; por cada Movimiento, la fecha, `#id` y el tipo, la cantidad con signo (+ entra a la Entidad, − sale, como el historial) y `{% include "inventario/_detalle_movimiento.html" %}`. Sin Movimientos: "No hubo movimientos de este medicamento en el período." Con `hay_mas`, el aviso `data-test="tope-movimientos"`: "Se muestran los {{ tope }} movimientos más recientes del período; los demás están en el historial completo." Al final, el enlace "Ver el historial completo" (`url_historial`). La página completa agrega "Volver al conteo".

```bash
python scripts/verificar.py --corregir           # djLint formatea las plantillas
dtest apps/conteos apps/inventario/tests/test_views_sin_cache.py apps/inventario/tests/test_views_csrf.py -q
```

### Paso 7. El foco del error general, también en TK-04 (≈ 30 min)

Pendiente 3. El aviso general de cada formulario queda así, en `_movimiento_form.html`, `_correccion_form.html`, `_iniciar_form.html`, `_agregar_form.html` y `_cierre.html`:

```django
{% if form.non_field_errors %}
  <div class="alert alert-danger"
       role="alert"
       tabindex="-1"
       data-test="error-formulario"
       {% if form.solo_errores_generales %}autofocus{% endif %}>
    {% for error in form.non_field_errors %}<p class="mb-0">{{ error }}</p>{% endfor %}
  </div>
{% endif %}
```

- `tabindex="-1"` hace que el `<div>` pueda recibir el foco sin entrar en el orden del tabulador; `autofocus` se lo da al cargar la página, y HTMX 2 se lo da al contenido nuevo después de un envío, sin JavaScript propio.
- Solo si no hay errores de campo: si los hay, el foco va al primer campo con error, como hasta ahora (`FormularioBootstrap.add_error`).
- En `_correccion.html`, los 2 avisos ("Una corrección no se puede corregir." y "Este movimiento ya fue corregido.") pasan de `role="status"` a `role="alert"`, con `tabindex="-1"` y `autofocus`.

**Los mensajes de error, en rojo** (revisión de `f064942`, m9). `base.html` pinta hoy todos los mensajes como `alert-info` con `role="status"`, también el `messages.error` de un conteo que otro usuario cerró. Cámbialo por:

```django
{% for message in messages %}
  {% if message.level >= DEFAULT_MESSAGE_LEVELS.ERROR %}
    <div class="alert alert-danger" role="alert" data-test="mensaje-error">{{ message }}</div>
  {% else %}
    <div class="alert alert-info" role="status">{{ message }}</div>
  {% endif %}
{% endfor %}
```

`DEFAULT_MESSAGE_LEVELS` lo pone en el contexto el procesador `django.contrib.messages.context_processors.messages`, que ya está en `TEMPLATES`.

```bash
dtest apps/inventario apps/conteos -q -m "not e2e"
```

### Paso 8. Menú, estilos y aviso de conexión (≈ 45 min)

**El menú** (`app/templates/base.html`; decisión 6, medida con Chromium):
- "Registrar entrada", "Transferencia" y "Baja" pasan a un desplegable "Registrar", con el mismo permiso y los mismos textos (los tests del menú de TK-04 los siguen encontrando como enlaces):

  ```django
  {% if perms.inventario.add_movimiento %}
    <li class="nav-item dropdown">
      <a class="nav-link dropdown-toggle"
         href="#"
         role="button"
         data-bs-toggle="dropdown"
         aria-expanded="false">Registrar</a>
      <ul class="dropdown-menu">
        <li><a class="dropdown-item" href="{% url 'inventario:entrada' %}">Registrar entrada</a></li>
        <li><a class="dropdown-item" href="{% url 'inventario:transferencia' %}">Transferencia</a></li>
        <li><a class="dropdown-item" href="{% url 'inventario:baja' %}">Baja</a></li>
      </ul>
    </li>
  {% endif %}
  {# Conteos (TK-07): la lista para los 2 grupos; iniciar y capturar, según el permiso en cada vista #}
  {% if perms.conteos.view_conteofisico %}
    <li class="nav-item">
      <a class="nav-link" href="{% url 'conteos:lista' %}">Conteos</a>
    </li>
  {% endif %}
  ```

- `navbar-expand-md` pasa a `navbar-expand-xl`: la barra queda colapsada por debajo de 1200 px y en una línea desde ahí. El desplegable funciona también dentro de la barra colapsada, con el `bootstrap.bundle.min.js` que `base.html` ya carga.

**El aviso de conexión** (revisiones de `f064942`, m4, y de `5e7d800`, m3). HTMX 2 no muestra nada si una petición falla por la red o responde `4xx` o `5xx`, y el operador creería que guardó. Un archivo propio en `static/` (sin JavaScript en línea, ADR-0002) lo avisa, **solo para la captura del conteo**: es la única petición que guarda sin recargar ni redirigir. Los filtros en vivo y los formularios con PRG siguen como en TK-04 (un fallo no cambia la pantalla, y el usuario vuelve a intentarlo). El aviso nombra los renglones que no se guardaron y se queda hasta que cada uno se guarda: no lo oculta cualquier otra petición, así un fallo en Losartán sigue a la vista aunque el operador ya esté en Tempra.

En `base.html`, dentro de `<main>`, antes de los mensajes, `<div id="aviso-conexion" class="alert alert-danger sticky-top d-none" role="alert"></div>` (`sticky-top`: sigue a la vista al desplazarse por un conteo largo, sin quitarle el foco al operador, que puede estar escribiendo en otro renglón; `role="alert"` lo anuncia al lector de pantalla), y antes de `{% block scripts %}`, `<script src="{% static 'js/avisos.js' %}" defer></script>`. El `<form>` de cada renglón lleva `data-medicamento="{{ m }}"` (paso 6.1), el nombre que usa el aviso. `app/static/js/avisos.js`:

```javascript
// Aviso cuando una captura del conteo no se guarda (TK-07; revisiones de f064942, m4, y de
// 5e7d800, m3). HTMX 2 no reemplaza nada con un 4xx o un 5xx ni con la red caída: sin esto,
// una captura que no se guardó se vería igual que una que sí. Solo escucha los
// <form class="captura">; el aviso nombra los renglones que fallaron y se queda hasta que
// cada uno se guarda. Archivo propio, sin JavaScript en línea.
(function () {
  "use strict";
  var fallidos = {}; // id del <form> ("captura-2") -> nombre del Medicamento

  function captura(evento) {
    // requestConfig.elt es el elemento que hizo la petición, aunque la respuesta ya lo haya
    // reemplazado: entonces HTMX emite afterRequest desde un ancestro y detail.elt es ese
    // ancestro, no el <form> (revisión de 77be9b3, menor 2)
    var config = evento.detail.requestConfig;
    var elemento = (config && config.elt) || evento.detail.elt;
    return elemento && elemento.closest ? elemento.closest("form.captura") : null;
  }

  function mostrar() {
    var aviso = document.getElementById("aviso-conexion");
    if (!aviso) {
      return;
    }
    var nombres = Object.keys(fallidos).map(function (id) {
      return fallidos[id];
    });
    aviso.textContent = nombres.length
      ? "No se guardó: " + nombres.join(", ") +
        ". Revisa la conexión a la red del hogar y pulsa «Guardar» en cada uno."
      : "";
    aviso.classList.toggle("d-none", nombres.length === 0);
  }

  function fallo(evento) {
    var form = captura(evento);
    if (form) {
      fallidos[form.id] = form.dataset.medicamento;
      mostrar();
    }
  }

  document.addEventListener("htmx:sendError", fallo);
  document.addEventListener("htmx:responseError", fallo);
  document.addEventListener("htmx:afterRequest", function (evento) {
    // Un 200 con el error de la cantidad también cuenta: la petición llegó y el campo lo dice
    var form = captura(evento);
    if (form && evento.detail.successful && fallidos[form.id]) {
      delete fallidos[form.id];
      mostrar();
    }
  });
})();
```

> La CSP (`script-src 'self'`) permite archivos propios de `static/`. No hay formateador de JavaScript en el proyecto (`CLAUDE.md`): escríbelo a mano con 2 espacios, como arriba. El `id` del `<form>` no cambia cuando la respuesta lo reemplaza (`captura-2`), así que la clave de `fallidos` sigue valiendo. `closest()` también funciona sobre el `<form>` viejo, ya fuera de la página, porque empieza por el propio elemento.

**Los estilos**, al final de `app/static/css/app.css`:

```css
/* Conteo físico (TK-07): controles de al menos 44 px de alto para el dedo, frente al anaquel.
   .acciones-conteo cubre los botones fuera de un formulario: "Cerrar conteo", "Volver a la
   lista", "Iniciar conteo", "Volver al conteo", "Registrar baja/entrada", "Movimientos del
   período" y "Ver el historial completo" (revisión de f064942, M5). */
.captura .form-control,
.captura .btn,
.formulario-conteo .form-control,
.formulario-conteo .form-select,
.formulario-conteo .btn,
#filtro-conteos .form-select,
#filtro-conteos .btn,
#cierre .btn,
.acciones-conteo .btn {
  min-height: 44px;
}

.acciones-conteo .btn {
  display: inline-flex;
  align-items: center;
}

/* La cantidad contada no ocupa toda la columna: deja lugar a "Guardar". */
.captura .form-control {
  max-width: 8rem;
}

/* Las etiquetas de cada celda del renglón ("Registradas: ") se ven en el celular; desde 768 px
   las reemplaza la fila de encabezados, y quedan solo para el lector de pantalla. */
@media (min-width: 768px) {
  .renglon-conteo .etiqueta {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }
}
```

```bash
make e2e
```

### Paso 9. La prueba de integración por HTTP (≈ 30 min)

Agrega a `apps/inventario/tests/test_integracion.py` el escenario 9 (sección 3.8) y documéntalo en [`integracion.md`](integracion.md), en la tabla de escenarios y con su resultado esperado.

### Paso 10. Verde, verificación y *pull request* (≈ 1 h)

1. La sección 5 completa, con su resultado esperado.
2. La revisión manual (sección 5) y sus capturas.
3. Al cerrar cada cambio de OpenSpec (sección 0.6), los *deltas*, escritos contra las specs vivas (sección 0.5, fila 2). Los de la captura citan ADR-0028:
   - `conteos`, requisitos `ADDED` con nombres que no choquen con los de TK-06 (ya existen "Lista de conteos" e "Iniciar un conteo", que son del servicio y del selector): por ejemplo "Pantalla de la lista de conteos", "Pantalla para iniciar un conteo", "Captura a ciegas al salir del campo", "Diferencias resaltadas con color y palabra", "Resolver una diferencia desde el renglón", "Movimientos del período de un renglón", "Confirmación del cierre", "Acceso a las pantallas del conteo" y "Ninguna pantalla del conteo se guarda en el navegador".
   - `inventario`: `MODIFIED` "Errores anunciados y con el foco" (el error general); `ADDED` "Movimientos de un período en la hora del hogar" (`desde` y `hasta`) y "Los POST comprueban el token CSRF"; y el menú, en el requisito que hoy lo describe ("Menú de Movimientos según el permiso") o en uno nuevo de `conteos`.
4. `pendientes.md`: quita los 12 de TK-07 que atendiste, y los 2 de la sección 1.2 al decidirlos en la parte 2; el *docstring* de `services.py` (pendiente 10) pasa a "Al tocar el archivo", y lo que dejes, a su ticket (TK-11 o "Al tocar el archivo").
5. `readme.md` (la ficha con sus casillas y los puntos 16, 17 y 19), `CLAUDE.md` (estado del repositorio) y el transcript `06`.

---

## 3. Tests requeridos

Todos con el mock (`datos_demo`, `demo`) y, los de vista, como `app_user` (`como_app_user`), con `pytestmark = [pytest.mark.django_db, pytest.mark.http]` y un *fixture* `autouse` que exige `v_conciliacion_existencia` vacía al terminar (copia `todo_cuadra_al_terminar` de `test_views_sin_cache.py`). Los mensajes se comparan completos. Para buscar texto en el HTML, usa una función como `texto()` de `test_integracion.py`, que reduce los espacios a uno: djLint parte las líneas largas de las plantillas.

Los *fixtures* de cliente van en `apps/conteos/tests/conftest.py` (nuevo), para no repetirlos en cada archivo. Solo usan los compartidos de `app/conftest.py`, sin modificarlos:

```python
@pytest.fixture
def operador(client, como_app_user):
    """operador.demo (Lectura y escritura) con sesión, y la base como app_user."""
    client.force_login(como_app_user.operador)
    return client


@pytest.fixture
def consulta(client, como_app_user):
    """consulta.demo (Solo lectura) con sesión, y la base como app_user."""
    client.force_login(Usuario.objects.get(username="consulta.demo"))
    return client
```

> Un test que necesita cambiar datos del mock antes lo hace con `ejecutar_sql(..., rol="app_owner")`, porque `app_user` no tiene permiso de `UPDATE` en `residente`. Para egresar a José Luis hace falta también `fecha_baja` (`ck_residente_baja`), como en `apps/conteos/tests/test_services.py::test_contar_a_un_residente_egresado`: `UPDATE residente SET estado = 'EGRESADO', fecha_baja = '2026-10-16' WHERE entidad_id = 102`. Para cerrar el conteo 2, usa el servicio (`services.cerrar_conteo`), no SQL.

### 3.1 `apps/inventario/tests/test_selectors.py`: `desde` y `hasta` (se agregan)

| Test | Qué comprueba |
|---|---|
| `test_historial_sin_periodo_no_cambia` | Sin `desde` ni `hasta`, María con Metformina sigue dando 24, 23, 22, 15, 5 (punto 17 intacto) |
| `test_movimientos_del_periodo_del_conteo_2` | Hogar, Omeprazol, del 1 al 15 de octubre de 2026: solo el 28 (la rotura); el 2 (1 de septiembre) queda fuera |
| `test_el_periodo_se_mide_en_la_hora_del_hogar` | María, Metformina, del 1 al 30 de septiembre: 15 y 5. La baja 15 es de las 20:00 del 30 de septiembre, que en UTC ya es 1 de octubre; con `desde=1 de octubre`, 24, 23 y 22 |
| `test_solo_desde_o_solo_hasta` | Cada límite funciona sin el otro |
| `test_periodo_sin_n_mas_1` | El mismo número de consultas con 1 y con 2 Movimientos en el período (`django_assert_num_queries`) |
| `test_hasta_el_ultimo_dia_posible` | `hasta=date.max` no lanza `OverflowError` y no pone tope |
| `test_el_periodo_usa_los_indices_de_movimiento` (`lento`) | Con el selector por el ORM, como `test_historial_usa_los_indices_de_movimiento` de TK-04 (`ANALYZE`, sin lectura secuencial ni `Index Scan`): el plan nombra `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha` y no tiene `::date` ni `AT TIME ZONE` (revisión de `f064942`, M4) |

Sigue la convención del archivo: llama al selector por el módulo (`selectors.historial_movimientos`) y corre como `app_user` (`como_app_user`, que devuelve el mismo `demo`):

```python
def test_el_periodo_se_mide_en_la_hora_del_hogar(como_app_user):
    # Movimiento 15: 2026-09-30 20:00-06:00 = 2026-10-01 02:00 UTC
    demo = como_app_user
    metformina = demo.med["Metformina"]
    septiembre = selectors.historial_movimientos(
        entidad=demo.maria, medicamento=metformina, desde=date(2026, 9, 1), hasta=date(2026, 9, 30)
    )
    assert [m.pk for m in septiembre] == [15, 5]
    octubre = selectors.historial_movimientos(
        entidad=demo.maria, medicamento=metformina, desde=date(2026, 10, 1)
    )
    assert [m.pk for m in octubre] == [24, 23, 22]


@pytest.mark.lento
def test_el_periodo_usa_los_indices_de_movimiento(demo):
    # Revisión de f064942, M4: el filtro compara fecha_hora, no fecha_hora::date (ADR-0018).
    # Con un Medicamento, PostgreSQL prefiere ix_movimiento_med_fecha (también sirve): se quitan
    # los 2 rivales dentro de la transacción, como test_los_movimientos_de_un_periodo_usan_indice
    # de test_esquema.py (disputa de la parte 1, aceptada el 1 de diciembre de 2026)
    ejecutar_sql("DROP INDEX ix_movimiento_med_fecha")
    ejecutar_sql("DROP INDEX brin_movimiento_fecha")
    ejecutar_sql("ANALYZE movimiento")
    ejecutar_sql("SET LOCAL enable_seqscan = off")
    ejecutar_sql("SET LOCAL enable_indexscan = off")
    consulta = selectors.historial_movimientos(
        entidad=demo.hogar,
        medicamento=demo.med["Omeprazol"],
        desde=date(2026, 10, 1),
        hasta=date(2026, 10, 15),
    )
    assert [m.pk for m in consulta] == [28]  # control
    plan = consulta.explain()
    assert "ix_movimiento_origen_med_fecha" in plan, plan
    assert "ix_movimiento_dest_med_fecha" in plan, plan
    assert "::date" not in plan and "AT TIME ZONE" not in plan.upper(), plan
```

### 3.2 `apps/conteos/tests/test_formularios.py` y `test_templatetags.py` (nuevos)

| Test | Qué comprueba |
|---|---|
| `test_cantidad_contada_acepta_el_0_y_medias` | `"0"`, `"0.5"`, `"20"`, `" 58 "` → `Decimal` |
| `test_cantidad_contada_negativa` | `"-1"` y `"-0.5"`: "La cantidad debe ser 0 o mayor." (HU-03, "Cantidad contada inválida") |
| `test_cantidad_contada_rechaza_lo_que_decimal_acepta` | `"1_0"`, `"١٠"`, `"1e2"`, `"1.234"`, `"abc"`, `"5 5"` y `"123456789"`: `MENSAJE_FORMATO` (pendiente 8) |
| `test_iniciar_sin_fechas_o_con_fecha_invalida` | Fechas obligatorias; `"2026-02-30"` rechazada por el formulario |
| `test_iniciar_lista_tambien_egresados` | Con José Luis egresado (`ejecutar_sql`, con `fecha_baja`), aparece en la lista como "José Luis Ramírez Ortega (egresado)" |
| `test_nota_del_conteo_hasta_1000_y_sin_nulos` | 1000 caracteres pasa, 1001 no; `"a\x00b"` no pasa (pendiente 11) |
| `test_agregar_solo_ofrece_lo_que_no_esta_en_el_conteo` | Conteo 2: no ofrece Paracetamol, Omeprazol, Aspirina Protect, Losartán ni Tempra, ni los dados de baja; sí Ventolin |
| `test_captura_con_id_por_renglon` | `CapturaForm(auto_id="renglon-5-%s")`: el `<input>` lleva `id="renglon-5-cantidad_fisica"`; con error, `aria-describedby="error-renglon-5-cantidad_fisica"` |
| `test_solo_errores_generales` (en `inventario/tests/test_formularios.py`) | `True` con solo `add_error(None, ...)`; `False` sin errores y con un error de campo |
| `test_periodo_en_palabras` | "del 1 al 15 de octubre de 2026", "del 1 al 30 de septiembre de 2026", entre meses, entre años y un solo día |
| `test_fecha_hora_larga_en_la_hora_del_hogar` | El `cerrado_en` del conteo 1: "30 de septiembre de 2026 a las 21:30" |
| `test_diferencia_con_signo_palabra_y_clase` | −1: "−1", "Faltante", `text-bg-danger`; +2: "+2", "Sobrante", `text-bg-warning`; 0: "0", "Cuadra", `text-bg-success`; `None`: "" en los 3 |
| `test_url_para_resolver_un_faltante` | Omeprazol del conteo 2 (−1): exactamente `/inventario/bajas/?origen=1&medicamento=5&cantidad=1&nota=Diferencia+del+conteo+%232&volver=%2Fconteos%2F2%2F` |
| `test_url_para_resolver_un_sobrante` | +2 de Ventolin para Carmen: la entrada con `origen_entrada=OTRO` y `entregado_por=Conteo+f%C3%ADsico+%23N`; `""` si la Entidad es un egresado o el Medicamento está dado de baja |
| `test_url_para_resolver_sin_diferencia` | Pendiente (`None`) y 0: `""` |

En `apps/conteos/tests/test_selectors.py` (se agregan):

| Test | Qué comprueba |
|---|---|
| `test_movimientos_del_conteo` | Sin Movimientos con la nota, `{}`. Tras una baja de 1 Omeprazol del Hogar con la nota "Diferencia del conteo #2" (por `inventario.services`), `{5: [29]}`. La misma nota en otra Entidad, o una nota distinta, no cuenta. Tras `inventario.services.corregir` de la 29, `{}`: la corrección la anula y no lleva la nota del conteo (revisión de `5e7d800`, m4) |
| `test_movimientos_del_conteo_en_una_consulta` | `django_assert_num_queries(1)` |

### 3.3 `apps/conteos/tests/test_views_lista.py`: la lista e iniciar (nuevo)

| Test | Scenario o criterio | Qué comprueba |
|---|---|---|
| `test_lista_de_conteos` | HU-03, "Lista de conteos" | El conteo 2 del Hogar ("En proceso", "del 1 al 15 de octubre de 2026") antes que el conteo 1 de María ("Cerrado", "del 1 al 30 de septiembre de 2026") |
| `test_lista_filtrada_por_entidad_y_estado` | HU-03, "Lista de conteos" | `?entidad=101` solo el 1; `?estado=EN_PROCESO` solo el 2; un filtro inválido (`?entidad=abc`) se ignora |
| `test_lista_con_htmx_devuelve_solo_los_resultados` | Filtros en vivo | Con `HX-Request`: los renglones sin `<html` ni `#filtro-conteos`; con `HX-History-Restore-Request`, la página completa |
| `test_lista_sin_n_mas_1` | Sin N+1 | Las mismas consultas con 2 y con 4 conteos |
| `test_iniciar_un_conteo` | HU-03, "Iniciar un conteo" | `POST` (Carmen, 1 al 31 de octubre de 2026) → `302` al detalle del conteo nuevo, `EN_PROCESO`, con el mensaje "Conteo #3 iniciado: Carmen Torres Vega, del 1 al 31 de octubre de 2026." |
| `test_un_segundo_conteo_de_la_misma_entidad` | HU-03, "Un segundo conteo de la misma entidad" | `200`, el aviso general "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro.", el enlace a `/conteos/2/` y ningún conteo nuevo |
| `test_periodo_invalido` | HU-03, "Período inválido" | Del 31 al 1 de octubre: el error "La fecha de fin no puede ser anterior a la de inicio." en `periodo_fin` y ningún conteo |
| `test_contar_a_un_residente_egresado` | HU-03, "Contar a un residente egresado" | José Luis egresado (con `fecha_baja`): el conteo se crea y su detalle lista Cozaar, Donepezilo y Losartán como pendientes |
| `test_iniciar_prellena_entidad_y_periodo` | Descripción técnica | `?entidad=101` elige a María; sin parámetros, del 1 del mes a hoy |
| `test_iniciar_con_htmx` | PRG con HTMX | Un error responde solo el `<form id="formulario-conteo"`; guardar responde `HX-Redirect` |
| `test_permisos_de_la_lista` | HU-03, "Usuario de solo lectura" | `consulta.demo`: la lista `200` sin "Iniciar conteo". Sin sesión, `302` al login (con HTMX, `HX-Redirect`) |
| `test_permisos_de_iniciar` | HU-03, "Usuario de solo lectura" | `consulta.demo`: `GET` y `POST` de iniciar → `403` sin conteo nuevo. Sin sesión, `302` al login. `operador.demo` sí ve "Iniciar conteo" en la lista, con el enlace a `conteos:iniciar` (así la ausencia que comprueba `test_permisos_de_la_lista` depende del permiso: revisión de `77be9b3`, *nit*) |

De esta tabla, la parte 1 (sección 0.6) lleva los 4 de la lista (`test_lista_de_conteos`, `test_lista_filtrada_por_entidad_y_estado`, `test_lista_con_htmx_devuelve_solo_los_resultados` y `test_lista_sin_n_mas_1`) y `test_permisos_de_la_lista`; el resto es de la parte 2.

### 3.4 `apps/conteos/tests/test_views_conteo.py`: detalle, captura, agregar, cierre y movimientos (nuevo)

> **Superado en parte** por los ajustes de la parte 2 (sección 0.6, `tk-07-ajustes-revision-2` y `-3`): "Ya registrado" lleva la cantidad, guardar desde el renglón vuelve al conteo, y el archivo suma los tests de M1, M2, M3 y de la revisión manual. Las descripciones de abajo son las de la parte 2 original; mandan los tests.

Los marcados con **(1)** son de la parte 1 (sección 0.6); los demás, de la parte 2.

| Test | Scenario o criterio | Qué comprueba |
|---|---|---|
| `test_iniciar_muestra_pendientes_a_ciegas` | HU-03, "Iniciar un conteo" | Un conteo nuevo de Carmen: Eutirox, Exelon y Paracetamol con `data-test="pendiente"` (en `#resultado-N`) y un campo de captura cada uno, sin `data-test="registradas"` ni `"diferencia"`, y ningún `Renglon` del contexto con `cantidad_sistema` |
| `test_continuar_el_conteo_2` **(1)** | HU-03, "Continuar un conteo en proceso y ver diferencias" | Como `operador.demo`: Aspirina Protect y Paracetamol "0 · Cuadra"; Omeprazol 59 registradas y "−1 · Faltante" con `text-bg-danger`, y 58 contadas en el contexto (`fila.renglon.cantidad_fisica`); Losartán y Tempra con `data-test="pendiente"`. Como `consulta.demo`, que nunca tiene campo, el HTML de Omeprazol dice 58 en `data-test="contadas"`. Solo mira `#resultado-N`, el contexto y la vista de solo lectura, que son iguales en las 2 partes (revisiones de `77be9b3`, mayor 1, y de `d63a608`, menor 1) |
| `test_el_campo_trae_lo_contado` | HU-03, "Continuar un conteo en proceso y ver diferencias" | Conteo 2 como `operador.demo`: el campo de Omeprazol trae `value="58"`, y los de Losartán y Tempra, vacíos (revisión de `d63a608`, menor 1) |
| `test_capturar_un_renglon_que_cuadra` | HU-03, "Capturar un renglón que cuadra" | `POST` con HTMX de 20 Losartán: `200` con `no-store`; el HTML es solo `<div id="resultado-2"`, con 20 registradas y "0 · Cuadra", sin `<form`, `<li` ni `<html` (el campo no se reemplaza: M1 y M2) |
| `test_capturar_18_da_menos_2` | Sección 2.6 | 18 Losartán: "−2 · Faltante" |
| `test_recapturar_un_renglon` | HU-03, "Recapturar un renglón" | Omeprazol con 59: el mismo renglón (un solo `DetalleConteo`), 59 registradas y "0 · Cuadra" |
| `test_agregar_un_medicamento_no_registrado` | HU-03, "Agregar un medicamento que no está registrado" | Conteo nuevo de Carmen, Ventolin con 2: `302` al detalle con `#renglon-13`; ahí, 0 registradas y "+2 · Sobrante" con `text-bg-warning` |
| `test_agregar_con_htmx_recarga_el_detalle` | Revisión de `5e7d800`, M-A | Lo mismo con `HX-Request`: `HX-Redirect` exactamente `/conteos/N/`, **sin** `#`, para que el navegador recargue la página (con el ancla solo saltaría a ella); un error responde solo el `<form id="formulario-agregar"` |
| `test_cantidad_contada_invalida` | HU-03, "Cantidad contada inválida" | −1 en Losartán con HTMX: `200`, `HX-Retarget: #captura-2` y `HX-Reswap: outerHTML`; el `<form id="captura-2">` con "La cantidad debe ser 0 o mayor.", el valor `-1`, `aria-invalid`, `autofocus` y `habia_error`; ningún renglón nuevo. 0.5 sí se guarda |
| `test_la_captura_correcta_despues_de_un_error` | Sección 0.3 | Con `habia_error=1` y 20: `HX-Retarget: #captura-2`; el `<form>` sin `aria-invalid` ni error, y `<div id="resultado-2" hx-swap-oob="true">` con "0 · Cuadra" |
| `test_capturar_en_un_conteo_que_otro_cerro` | `ConteoCerrado` | Se cierra el conteo 2 por el servicio y después se captura: con HTMX, `HX-Redirect` al detalle; ahí, el mensaje "El conteo #2 está cerrado y ya no se puede modificar." en rojo (`alert-danger`, `role="alert"`) y ningún campo. Un formato inválido en el conteo cerrado tampoco dibuja el campo (m10) |
| `test_agregar_en_un_conteo_cerrado` | Revisión de `f064942`, m10 | `GET /conteos/1/renglones/nuevo/` (conteo 1, cerrado) → `302` al detalle con el mensaje de conteo cerrado |
| `test_un_get_a_la_captura_va_al_detalle` | Descripción técnica | `GET /conteos/2/renglones/` → `302` a `/conteos/2/` |
| `test_sesion_vencida_durante_la_captura` | ADR-0021; punto 16 | Sin sesión y con `HX-Request`, el `POST` de la captura responde `HX-Redirect` al login con `next=/conteos/2/renglones/`; después del login, ese `GET` lleva al detalle del conteo |
| `test_captura_sin_htmx` | Sin JavaScript | Sin `HX-Request`: guardar → `302` a `/conteos/2/#renglon-2`; con error, la página completa con el renglón y el error |
| `test_cerrar_el_conteo` | HU-03, "Cerrar el conteo" | La confirmación lista lo contado con su cifra ("Omeprazol 20 mg: 58") y lo que queda sin contar (Losartán y Tempra); el `POST` → `302` al detalle, `CERRADO` con `cerrado_en`; el detalle ya no tiene campos, "Agregar" ni "Cerrar conteo"; `saldo()` del Hogar igual antes y después |
| `test_cerrar_sin_renglones` | HU-03, "Cerrar sin renglones" | Un conteo nuevo: `200`, "Captura al menos un medicamento antes de cerrar el conteo." en el aviso general con `autofocus`, y sigue `EN_PROCESO` |
| `test_cerrar_2_veces` | `ConteoCerrado` | Un `POST` al cierre de un conteo cerrado: el aviso "El conteo #2 ya está cerrado." sin formulario |
| `test_consultar_un_conteo_cerrado` **(1)** | HU-03, "Consultar un conteo cerrado" | Conteo 1: Metformina "0 · Cuadra" y Atorvastatina 0 contadas, 1 registrada, "−1 · Faltante"; sin campos, "Agregar" ni "Cerrar conteo"; la nota del conteo y "cerrado el 30 de septiembre de 2026 a las 21:30" |
| `test_resolver_una_diferencia` | HU-03, "Resolver una diferencia" | En el conteo 2, `Fila.url_resolver` de Omeprazol es la baja prellenada (`origen=1`, `medicamento=5`, `cantidad=1`, la nota y `volver`); el formulario la abre con esos valores y "Cancelar" lleva a `/conteos/2/`; al guardarla con `MERMA`, el saldo queda en 58, la nota es "Diferencia del conteo #2" y el renglón conserva 59 registradas y −1 |
| `test_resolver_un_sobrante` | HU-03, mecánica, paso 4 | El renglón de Ventolin (+2) ofrece la entrada con `origen_entrada=OTRO` y "Conteo físico #N"; para un Residente egresado no la ofrece |
| `test_ya_registrado_despues_de_resolver` | Revisiones de `f064942`, m7, y de `5e7d800`, m4 | Tras la baja de Omeprazol con la nota del conteo, el renglón dice "Ya registrado: #29" y sigue ofreciendo "Registrar baja"; después de corregir la 29, ya no dice "Ya registrado" |
| `test_revisar_los_movimientos_del_periodo` **(1)** | HU-03, "Revisar los movimientos del período" | `conteos:movimientos` (conteo 2, Omeprazol): solo el 28 (rotura de 1 el 5 de octubre); con `HX-Request`, solo la lista |
| `test_dado_de_baja_con_saldo_0_sigue_pendiente` | Decisión 2 | Tempra dado de baja (`ejecutar_sql`, saldo 0): sigue pendiente en el conteo 2, con "Dado de baja", y se captura con 0 |
| `test_detalle_sin_n_mas_1` **(1)** | Sin N+1 | Las mismas consultas en el conteo 2 con 5 y con 6 renglones |
| `test_solo_lectura_ve_el_conteo` **(1)** | HU-03, "Usuario de solo lectura" | `consulta.demo`: el detalle del conteo 2 con sus diferencias, sin campos, "Agregar", "Cerrar conteo" ni "Registrar baja" |
| `test_solo_lectura_no_cambia` | HU-03, "Usuario de solo lectura" | `consulta.demo`: `POST` a la captura, agregar y cierre → `403` sin cambios |
| `test_conteo_inexistente` **(1)** | ADR-0021 | `operador.demo` y `consulta.demo`: `/conteos/999/` y `/conteos/999/movimientos/5/` → `404`; `/conteos/2/movimientos/999/` → `404` |
| `test_permisos_y_404` | ADR-0021 | `consulta.demo`: el cierre de `/conteos/999/` → `403` (el permiso antes que la búsqueda); `operador.demo`: la captura, agregar y el cierre de `/conteos/999/` → `404` |
| `test_sin_javascript_en_linea_y_con_labels` **(1)** | ADR-0002 | En el detalle, la lista y los movimientos del período (parte 1; la parte 2 agrega iniciar y el cierre a su lista): ningún `<script>` sin `src`, ningún atributo `on...=` ni `style=`; cada campo visible con su `<label for>`, y sin `id` repetidos |

```python
URL_CAPTURA_2 = reverse("conteos:captura", args=[2])
HTMX = {"HX-Request": "true"}


def test_capturar_18_da_menos_2(operador, demo):
    # Sección 2.6: 18 contadas contra 20 registradas = -2
    losartan = demo.med["Losartán"]
    respuesta = operador.post(
        URL_CAPTURA_2, {"medicamento": losartan.pk, "cantidad_fisica": "18"}, headers=HTMX
    )
    assert respuesta.status_code == 200
    html = texto(respuesta)
    # Solo el resultado: el <form> del campo no se reemplaza (revisión de f064942, M1 y M2)
    assert html.startswith(f'<div id="resultado-{losartan.pk}"'), html[:80]
    assert "<form" not in html and "<li" not in html and "<html" not in html
    renglon = DetalleConteo.objects.get(conteo_id=2, medicamento=losartan)
    assert (renglon.cantidad_sistema, renglon.diferencia) == (Decimal("20"), Decimal("-2"))
    assert "−2 · Faltante" in html


def test_cantidad_contada_invalida(operador, demo):
    # Scenario: Cantidad contada inválida (HU-03)
    losartan = demo.med["Losartán"]
    antes = DetalleConteo.objects.count()
    respuesta = operador.post(
        URL_CAPTURA_2, {"medicamento": losartan.pk, "cantidad_fisica": "-1"}, headers=HTMX
    )
    assert respuesta.status_code == 200
    assert respuesta["HX-Retarget"] == f"#captura-{losartan.pk}"
    assert respuesta["HX-Reswap"] == "outerHTML"
    html = texto(respuesta)
    assert "La cantidad debe ser 0 o mayor." in html
    assert 'value="-1"' in html and 'aria-invalid="true"' in html
    assert 'name="habia_error"' in html
    assert DetalleConteo.objects.count() == antes


def test_resolver_una_diferencia(operador, demo):
    # Scenario: Resolver una diferencia (HU-03)
    omeprazol = demo.med["Omeprazol"]
    detalle = operador.get(reverse("conteos:detalle", args=[2]))
    fila = next(f for f in detalle.context["filas"] if f.renglon.medicamento == omeprazol)
    formulario = operador.get(fila.url_resolver)
    assert formulario.context["form"].initial == {
        "origen": str(demo.hogar.pk), "medicamento": str(omeprazol.pk), "cantidad": "1",
        "nota": "Diferencia del conteo #2",
    }
    assert formulario.context["url_cancelar"] == "/conteos/2/"
    respuesta = operador.post(fila.url_resolver, {
        "origen": demo.hogar.pk, "medicamento": omeprazol.pk, "cantidad": "1",
        "motivo_baja": demo.motivo["MERMA"].pk, "nota": "Diferencia del conteo #2",
    })
    assert respuesta.status_code == 302
    assert saldo(demo.hogar, omeprazol) == Decimal("58")
    assert Movimiento.objects.latest("id").nota == "Diferencia del conteo #2"
    renglon = DetalleConteo.objects.get(conteo_id=2, medicamento=omeprazol)
    assert (renglon.cantidad_sistema, renglon.diferencia) == (Decimal("59"), Decimal("-1"))


def test_solo_lectura_ve_el_conteo(consulta):
    # Scenario: Usuario de solo lectura (HU-03), parte 1: ve las diferencias, sin cambiar nada
    html = texto(consulta.get(reverse("conteos:detalle", args=[2])))
    assert "−1 · Faltante" in html
    assert 'name="cantidad_fisica"' not in html
    assert "Cerrar conteo" not in html and "Registrar baja" not in html


def test_solo_lectura_no_cambia(consulta, demo):
    # Scenario: Usuario de solo lectura (HU-03), parte 2: cada POST, 403 y sin cambios
    antes = DetalleConteo.objects.count()
    respuesta = consulta.post(
        URL_CAPTURA_2, {"medicamento": demo.med["Losartán"].pk, "cantidad_fisica": "20"}
    )
    assert respuesta.status_code == 403
    assert consulta.post(reverse("conteos:cierre", args=[2])).status_code == 403
    assert DetalleConteo.objects.count() == antes
```

> `initial` de un formulario prellenado guarda los valores **como llegan en la URL** (texto), por eso el test compara `str(pk)`. Si `get_initial` de TK-04 cambiara, ajusta el test al código real, no al revés.

### 3.5 `apps/inventario/tests/test_views_historial.py`: el aviso con foco (se agregan)

| Test | Qué comprueba |
|---|---|
| `test_el_aviso_de_ya_corregido_recibe_el_foco` | La confirmación de #22: el aviso "Este movimiento ya fue corregido." con `role="alert"`, `tabindex="-1"` y `autofocus` |
| `test_el_error_general_de_la_correccion_recibe_el_foco` | Corregir una entrada ya consumida: el error del servicio arriba del formulario, con `autofocus`; el campo `nota` sin `autofocus` |

### 3.6 `apps/inventario/tests/test_views_sin_cache.py`: las pantallas del conteo (se agregan)

```python
PANTALLAS = [
    # ... las 6 de TK-04, sin cambios
    # Parte 1
    ("conteos:lista", {}),
    ("conteos:detalle", {"pk": 2}),
    ("conteos:movimientos", {"pk": 2, "medicamento_id": 5}),
    # Parte 2
    ("conteos:iniciar", {}),
    ("conteos:agregar", {"pk": 2}),
    ("conteos:cierre", {"pk": 2}),
]
IDS = [..., "conteos", "conteo", "movimientos-del-periodo", "iniciar-conteo", "agregar", "cierre"]
```

Y en `test_las_pantallas_de_los_2_grupos_tampoco_para_solo_lectura`, la lista, el detalle y los movimientos del período. La captura no entra en `PANTALLAS` (un `GET` redirige): su respuesta HTMX con `no-store` la comprueba `test_capturar_un_renglon_que_cuadra`. Actualiza el *docstring* del archivo ("las 12 pantallas").

### 3.7 `apps/inventario/tests/test_views_csrf.py`: los `POST` con CSRF real (nuevo)

Pendiente 4. El cliente normal de Django omite la comprobación de CSRF; este usa `Client(enforce_csrf_checks=True)`. El token se saca **del HTML del formulario** que hace ese `POST`, no de `context["csrf_token"]`: el procesador de contexto de Django lo pone aunque la plantilla no tenga `{% csrf_token %}`, y entonces el test no detectaría el olvido (revisión de `f064942`, M3).

```python
"""Los POST de las pantallas comprueban el token CSRF (TK-07; revisión de TK-04, nit 6).

El cliente de pruebas de Django omite la comprobación de CSRF, así que un {% csrf_token %}
olvidado no lo detectaba ningún test de vista. Aquí, sin token: 403; con el token que trae el
<form> de la página: la respuesta normal. El token se lee del HTML, no del contexto (que lo
tiene aunque la plantilla no lo dibuje). Cuando TK-09 o TK-11 agreguen un POST, lo agregan a
POSTS.
"""

import re

import pytest
from django.test import Client
from django.urls import reverse

from apps.inventario.models import MotivoBaja

pytestmark = [pytest.mark.django_db, pytest.mark.http]

# (nombre, ruta del POST, página con su <form>, datos); los ids son los del mock
POSTS = [
    ("baja", "/inventario/bajas/", "/inventario/bajas/",
     {"origen": 1, "medicamento": 6, "cantidad": "1", "motivo_baja": "CONSUMO"}),
    ("captura", "/conteos/2/renglones/", "/conteos/2/", {"medicamento": 2, "cantidad_fisica": "20"}),
    ("cierre", "/conteos/2/cierre/", "/conteos/2/cierre/", {}),
    # ... entrada, transferencia, correccion (/inventario/movimientos/24/correccion/),
    # iniciar (/conteos/nuevo/) y agregar (/conteos/2/renglones/nuevo/): los 8 POST
]


def token_del_formulario(html: str, accion: str) -> str:
    """El csrfmiddlewaretoken del <form> cuyo action es accion; falla si no lo tiene."""
    formulario = re.search(rf'<form[^>]*action="{re.escape(accion)}"[^>]*>(.*?)</form>', html, re.S)
    assert formulario, f'la página no tiene <form action="{accion}">'
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', formulario.group(1))
    assert token, f'el <form action="{accion}"> no tiene {{% csrf_token %}}'
    return token.group(1)


def con_motivo(datos: dict) -> dict:
    """El motivo de la baja va por su pk, que en POSTS todavía no se conoce."""
    if "motivo_baja" in datos:
        return {**datos, "motivo_baja": MotivoBaja.objects.get(clave=datos["motivo_baja"]).pk}
    return datos


@pytest.fixture
def operador_csrf(como_app_user):
    cliente = Client(enforce_csrf_checks=True)
    cliente.force_login(como_app_user.operador)
    return cliente


@pytest.mark.parametrize(("nombre", "ruta", "pagina", "datos"), POSTS, ids=[p[0] for p in POSTS])
def test_sin_token_responde_403(operador_csrf, nombre, ruta, pagina, datos):
    assert operador_csrf.post(ruta, con_motivo(datos)).status_code == 403


@pytest.mark.parametrize(("nombre", "ruta", "pagina", "datos"), POSTS, ids=[p[0] for p in POSTS])
def test_con_el_token_del_formulario_responde_normal(operador_csrf, nombre, ruta, pagina, datos):
    html = operador_csrf.get(pagina).content.decode()
    token = token_del_formulario(html, ruta)
    respuesta = operador_csrf.post(ruta, {**con_motivo(datos), "csrfmiddlewaretoken": token})
    assert respuesta.status_code in (200, 302)
```

> Un `POST` que el servicio rechaza responde `200` con el error: también cuenta como "respuesta normal", porque pasó el CSRF. Comprueba el rojo de verdad: quita un `{% csrf_token %}` de una plantilla y `test_con_el_token_del_formulario_responde_normal` debe fallar con "no tiene {% csrf_token %}"; anótalo en el PR.

### 3.8 `apps/inventario/tests/test_integracion.py`: escenario 9 (se agrega)

> **Superado en parte** por los ajustes de la parte 2 (sección 0.6, `tk-07-ajustes-revision-3`): la baja se guarda por `fila.url_resolver`, que lleva `siguiente`; el test espera `302` a `/conteos/2/` y "Movimientos registrados: 2 de 2 dosis · completo" en el renglón. El código de abajo es el original.

El *fixture* `cliente` de este archivo es `consulta.demo`, porque los escenarios de TK-03 solo consultan. Como en los escenarios 6 y 7 de TK-04, el escenario 9 cambia de usuario con `force_login(demo.operador)`; la base sigue como `app_user`. Los modelos del conteo se importan dentro del test, como en el escenario 8, para que un error de importación solo haga fallar este escenario:

```python
def test_el_conteo_se_resuelve_desde_sus_pantallas(cliente, demo):
    # Integración de TK-07 (escenario 9): pantallas del conteo → conteos/services.py (TK-06) →
    # formulario de baja de TK-04 → services.py (TK-02) → Existencias (TK-03) → conciliación
    from apps.conteos.models import DetalleConteo

    cliente.force_login(demo.operador)  # el fixture es consulta.demo; aquí se registra
    hogar, losartan = demo.hogar.pk, demo.med["Losartán"]
    captura = cliente.post(
        reverse("conteos:captura", args=[2]), {"medicamento": losartan.pk, "cantidad_fisica": "18"}
    )
    assert captura.status_code == 302
    assert cliente.post(reverse("conteos:cierre", args=[2])).status_code == 302
    # el conteo no ajusta (ADR-0015): la pantalla sigue en 20
    assert (hogar, "Losartán", Decimal("20")) in pantalla(cliente, entidad=hogar)
    detalle = cliente.get(reverse("conteos:detalle", args=[2]))
    fila = next(f for f in detalle.context["filas"] if f.renglon.medicamento == losartan)
    baja = cliente.post(fila.url_resolver, {
        "origen": hogar, "medicamento": losartan.pk, "cantidad": "2",
        "motivo_baja": demo.motivo["MERMA"].pk, "nota": "Diferencia del conteo #2",
    })
    assert baja.status_code == 302
    assert (hogar, "Losartán", Decimal("18")) in pantalla(cliente, entidad=hogar)
    renglon = DetalleConteo.objects.get(conteo_id=2, medicamento=losartan)
    assert (renglon.cantidad_sistema, renglon.diferencia) == (Decimal("20"), Decimal("-2"))
    # todo_cuadra_al_terminar (autouse) exige v_conciliacion_existencia vacía
```

> `pantalla()` del archivo devuelve `(entidad_id, nombre_comercial, saldo)`. Si su forma cambiara, adapta el test a la función real, no al revés.

### 3.9 `app/e2e/test_conteos.py`: Playwright como `operador.demo` (nuevo)

> **Superado en parte** por los ajustes de la parte 2 (sección 0.6, `tk-07-ajustes-revision-2` y `-3`): `test_resolver_una_diferencia_desde_el_renglon` termina en el conteo, no en el historial, con el mensaje de éxito, "Ya registrado: #29 (1 dosis)" y "Movimientos registrados: 1 de 1 dosis · completo". Se suman `test_menu_en_el_celular` y `test_menu_con_un_nombre_largo`.

Con `pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]` y un *fixture* `pagina_operador` igual al de `test_movimientos.py` (recoge las excepciones de JavaScript y las violaciones de CSP, y exige que no haya ninguna). Los ids, de un *fixture* local `demo_e2e`, como en TK-04. Los marcados "(parte 1)" van en la parte 1 (sección 0.6); los demás, en la parte 2.

| Test | Scenario o criterio | Qué hace |
|---|---|---|
| `test_guion_de_demo_paso_6` | HU-03, Definición de terminado (paso 6 del guion de la sección 3.4) | Abre "Conteos" en el menú y el conteo 2; captura 20 Losartán y 0 Tempra; cierra con la confirmación; el detalle queda "Cerrado" y sin campos |
| `test_captura_al_salir_del_campo_sin_recargar` | HU-03, requisito no funcional | Escribe 18 en Losartán y pulsa Tab: el resultado muestra 20 registradas y "−2 · Faltante", la marca `window.__sin_recarga` sigue, el foco está en "Guardar" de ese renglón (`to_be_focused()`, no en `<body>`), y otro Tab lo lleva a "Registrar baja" del mismo renglón, que ya trae la diferencia (no al menú; revisión de `5e7d800`, m2); en la base, un renglón (revisión de `f064942`, M1). |
| `test_dos_cambios_rapidos_guardan_el_ultimo` | Revisión de `f064942`, M2 | Con la respuesta de la captura retrasada (`page.route` que espera 500 ms), escribe 18, sale del campo, vuelve y escribe 19 antes de que llegue la primera respuesta: al final, la base tiene 19, el campo sigue mostrando 19 y el resultado "−1 · Faltante" |
| `test_el_error_vuelve_al_campo` | HU-03, "Cantidad contada inválida" | −1 y Tab: el error aparece bajo el campo y el foco vuelve a él; después, 20 y Tab: el error desaparece y el resultado dice "0 · Cuadra" |
| `test_tras_un_error_la_pantalla_coincide_con_la_base` | Sección 0.3, el límite de la cola; revisión de `5e7d800`, m1 | Con la respuesta retrasada (`page.route`, 500 ms): −1 y Tab (error); 20 y Tab; antes de la respuesta, 21 y Tab. Al final, lo que muestra el campo es lo que tiene la base (20), y el resultado corresponde a esa cifra |
| `test_cerrar_sin_salir_del_campo` | Revisión de `f064942`, m5 | Escribe 20 en Losartán y pulsa "Cerrar conteo" sin salir del campo: la confirmación muestra Losartán en la lista de lo contado (con 20) o en "Quedan sin contar", nunca en ninguna |
| `test_aviso_si_la_captura_falla` | Revisiones de `f064942`, m4, y de `5e7d800`, m3 | Con la captura respondiendo `500` (`page.route` con `fulfill(status=500)`) en Losartán: aparece `#aviso-conexion` con "No se guardó: Losartán 50 mg", y el foco sigue donde estaba. Con la red cortada (`route.abort()`), una captura en Tempra suma su nombre. Capturar en Aspirina Protect (que sí se guarda) no oculta el aviso; guardar Losartán y Tempra de nuevo, ya sin `route`, lo oculta. También después de un error: −1 en Paracetamol, la red cortada al capturar 20 (el aviso lo nombra) y, con la red de vuelta, "Guardar" responde el `<form>` limpio y el aviso se va (revisión de `77be9b3`, menor 2). Un filtro en vivo de la lista de conteos que responde `500` no lo muestra |
| `test_lo_capturado_no_se_pierde` | HU-03, requisito no funcional | Captura 18 Losartán, cierra la página y abre otra en un contexto nuevo con sesión: el conteo 2 sigue "En proceso", el campo de Losartán muestra 18 y el resultado "−2 · Faltante" |
| `test_resolver_una_diferencia_desde_el_renglon` | HU-03, "Resolver una diferencia" | "Registrar baja" en Omeprazol: el formulario trae el Hogar, Omeprazol, 1 y la nota; "Cancelar" vuelve al conteo; con "Merma" y "Guardar", el historial del Hogar con el mensaje de éxito; de vuelta en el conteo, "Ya registrado: #29" |
| `test_agregar_un_medicamento` | HU-03, "Agregar un medicamento que no está registrado"; revisión de `5e7d800`, M-A | Inicia un conteo de Carmen, elige Ventolin, escribe 2 y pulsa "Agregar": la página se recarga (la marca `window.__sin_recarga` desaparece) con el mensaje de éxito y el renglón de Ventolin con 0 registradas y "+2 · Sobrante", y el formulario de agregar vuelve habilitado y ya no ofrece Ventolin |
| `test_movimientos_del_periodo_sin_recargar` (parte 1) | HU-03, "Revisar los movimientos del período" | "Movimientos del período" en Omeprazol: aparece la rotura del 5 de octubre debajo del renglón, sin recargar |
| `test_el_foco_va_al_error_general_de_la_correccion` (parte 1) | Pendiente 3 | La corrección de TK-04 con un error general: el foco (`document.activeElement`) queda en el aviso `[data-test=error-formulario]` |
| `test_el_foco_va_al_error_general` | Pendiente 3 | Cerrar un conteo sin renglones: el foco queda en el aviso `[data-test=error-formulario]` |
| `test_conteo_en_el_celular` | HU-03, requisito no funcional | A 390 × 844: sin desplazamiento horizontal en la lista, el detalle del conteo 2, el cierre y los movimientos del período; cada campo y botón visible mide ≥ 44 px (también "Cerrar conteo", "Volver a la lista", "Iniciar conteo" y "Volver al conteo"); "Registradas:" se ve |
| `test_menu_en_una_linea_o_colapsado` (parte 1) | Pendiente 5, decisión 6 | A 768, 991 y 1199 px, el botón del menú se ve y las entradas no; a 1200, 1280 y 1400 px, la barra mide lo mismo que con una sola línea (56 px) con el desplegable "Registrar", "Conteos", "Administración", el nombre y "Cerrar sesión"; el desplegable abre "Registrar entrada", "Transferencia" y "Baja" |

```python
def test_captura_al_salir_del_campo_sin_recargar(pagina_operador, live_server, demo_e2e):
    pagina = pagina_operador
    pagina.goto(f"{live_server.url}/conteos/2/")
    pagina.evaluate("window.__sin_recarga = true")
    campo = pagina.get_by_label("Contadas de Losartán 50 mg")
    campo.fill("18")
    campo.press("Tab")
    resultado = pagina.locator(f"#resultado-{demo_e2e.losartan}")
    expect(resultado.locator('[data-test="diferencia"]')).to_have_text("−2 · Faltante")
    expect(resultado.locator('[data-test="registradas"]')).to_have_text("20")
    # El <form> no se reemplazó: el foco sigue en su "Guardar", no en <body> (M1)
    expect(pagina.locator(f"#renglon-{demo_e2e.losartan}-guardar")).to_be_focused()
    # El siguiente Tab sigue en el renglón: "Registrar baja" va antes del renglón siguiente
    pagina.keyboard.press("Tab")
    expect(resultado.get_by_role("link", name="Registrar baja")).to_be_focused()
    assert pagina.evaluate("window.__sin_recarga === true")  # sin recargar la página
    assert DetalleConteo.objects.filter(conteo_id=2, medicamento_id=demo_e2e.losartan).count() == 1
```

> `get_by_label("Contadas de Losartán 50 mg")` encuentra el campo por su nombre accesible completo, aunque a la vista solo diga "Contadas". `pagina.route(...)` intercepta solo las peticiones de esa página; quítalo con `pagina.unroute(...)` antes del siguiente paso.

---

## 4. Criterios de calidad

| Criterio | Cómo se comprueba |
|---|---|
| Las vistas no tienen reglas de negocio: solo llaman a `conteos/services.py`, una vez por petición, y traducen sus excepciones | Revisión del PR; `git grep -n "\.save()\|objects.create\|objects.update\|select_for_update" app/apps/conteos/views.py app/apps/conteos/forms.py` sin resultados |
| El conteo no ajusta Existencias (ADR-0015) | `git grep -nE "import.*(Existencia\|services as inventario)\|Existencia\.objects\|inventario\.services\|Movimiento\.objects" app/apps/conteos/views.py app/apps/conteos/forms.py` sin resultados (los textos "Las Existencias no cambiaron" no cuentan: el patrón busca imports y consultas, no palabras; revisión de `f064942`, m1); `test_cerrar_el_conteo` compara los saldos |
| Un pendiente nunca muestra lo registrado | `test_iniciar_muestra_pendientes_a_ciegas` y `test_continuar_el_conteo_2` |
| Cada error del servicio aparece en su campo o arriba, con el texto de HU-03 | Tests de la sección 3.3 y 3.4 |
| PRG en iniciar, agregar y cerrar; la captura con HTMX responde solo el resultado y no reemplaza el campo (ADR-0028) | `test_iniciar_con_htmx`, `test_captura_sin_htmx`, `test_cerrar_el_conteo`, `test_capturar_18_da_menos_2`, `test_captura_al_salir_del_campo_sin_recargar` y `test_dos_cambios_rapidos_guardan_el_ultimo` |
| Autorización en el servidor: `403` a cada `POST` de *Solo lectura* | `test_solo_lectura_no_cambia`, `test_permisos_de_iniciar` |
| CSRF real en los 8 `POST`, con el token leído del `<form>` | `test_views_csrf.py`, y su rojo comprobado quitando un `{% csrf_token %}` |
| Sin JavaScript en línea ni estilos en línea; el único JavaScript propio es `static/js/avisos.js` | `test_sin_javascript_en_linea_y_con_labels`, `test_aviso_si_la_captura_falla` y consola sin violaciones de CSP en los e2e |
| Ninguna pantalla se guarda en el navegador | `test_views_sin_cache.py` |
| Sin N+1 en la lista, el detalle y los movimientos del período | `test_lista_sin_n_mas_1`, `test_detalle_sin_n_mas_1`, `test_periodo_sin_n_mas_1` |
| El período usa los índices de la consulta c | `test_el_periodo_usa_los_indices_de_movimiento` (`lento`, por el ORM): el filtro compara `fecha_hora`, no `fecha_hora::date` |
| *Responsive* a 390 px, controles ≥ 44 px, sin `id` repetidos | `test_conteo_en_el_celular` y `test_sin_javascript_en_linea_y_con_labels` |
| Accesible: `<label>` en cada campo, error con texto y `aria-describedby`, diferencia con palabra además del color, foco en el error | Tests de formulario, `test_el_foco_va_al_error_general` y Lighthouse ≥ 90 |
| Los tests de TK-03, TK-04 y TK-06 siguen en verde sin cambiarlos (salvo los del aviso con foco, que cambian a propósito) | Sección 5, comando 1 |
| Cobertura ≥ 90 % de `views.py`, `forms.py` y `templatetags/conteos_extras.py` de `conteos` | Sección 5, comando 2 |
| Plantillas con el formato y el lint de djLint | Sección 5, comando 1 |

---

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad y tests (sin los e2e)
python scripts/verificar.py                                # 0 errores
dtest -q -m "not e2e"                                       # todo en verde, también TK-03, TK-04 y TK-06
dtest -m lento -q                                           # los EXPLAIN, también el del período (TK-01)

# 2. Cobertura del ticket (≥ 90 %) y la del CI (≥ 80 % en apps/)
dtest apps/conteos apps/inventario -m "not e2e" --cov=apps.conteos.views --cov=apps.conteos.forms \
    --cov=apps.conteos.templatetags --cov-branch --cov-fail-under=90 -q
make test-ci

# 3. Pruebas de extremo a extremo
make e2e                                                    # las de TK-03, TK-04 y test_conteos.py

# 4. Con el mock recién cargado (make reset && make mock): la captura por curl
#    (04-api.md, sección 2: función login)
BASE=https://localhost; JAR=/tmp/hogar.cookies; CURL="curl -s -k"
login operador.demo 'DemoEscritura2026!'                   # login: 302
csrf=$(awk '$6 == "csrftoken" { print $7 }' "$JAR")
$CURL -b "$JAR" -X POST "$BASE/conteos/2/renglones/" -H "HX-Request: true" \
    -H "Referer: $BASE/conteos/2/" --data-urlencode "csrfmiddlewaretoken=$csrf" \
    -d medicamento=2 -d cantidad_fisica=18 | grep -o '−2 · Faltante'
# −2 · Faltante
$CURL -b "$JAR" -X POST "$BASE/conteos/2/renglones/" -H "HX-Request: true" \
    -H "Referer: $BASE/conteos/2/" --data-urlencode "csrfmiddlewaretoken=$csrf" \
    -d medicamento=2 -d cantidad_fisica=-1 | grep -o 'La cantidad debe ser 0 o mayor.'
# La cantidad debe ser 0 o mayor.
login consulta.demo 'DemoLectura2026!'
$CURL -b "$JAR" -o /dev/null -w "%{http_code}\n" "$BASE/conteos/2/cierre/"
# 403

# 5. Cache-Control en una pantalla nueva
$CURL -b "$JAR" -D - -o /dev/null "$BASE/conteos/2/" | grep -i '^cache-control'
# Cache-Control: max-age=0, no-cache, no-store, must-revalidate, private

# 6. El conteo no tocó las Existencias, y todo cuadra
docker compose exec db psql -U app_owner -d "$POSTGRES_DB" -tAc \
    "SELECT saldo FROM existencia WHERE entidad_id = 1 AND medicamento_id = 2;"
# 20.00
docker compose exec db psql -U app_owner -d "$POSTGRES_DB" -c "SELECT count(*) FROM v_conciliacion_existencia;"
# 0
```

**Revisión manual** (anota el resultado en el PR):
1. Chrome y Firefox de escritorio, como `operador.demo`:
   1. Inicia un conteo de Carmen y otro del Hogar (este debe ofrecer abrir el conteo 2).
   2. En el conteo 2, captura con Tab entre campos (el foco nunca salta al menú), recaptura Omeprazol, prueba −1, 0.5 y "abc", y cambia una cifra 2 veces seguidas.
   3. Con la red desconectada (las herramientas del navegador, "Offline"), captura un renglón: aparece el aviso de conexión.
   4. Agrega Ventolin al conteo de Carmen.
   5. "Movimientos del período" y "Registrar baja" en Omeprazol; "Cancelar" vuelve al conteo; después de guardar, el renglón dice "Ya registrado".
   6. Escribe una cifra y pulsa "Cerrar conteo" sin salir del campo: la confirmación la muestra contada o sin contar.
   7. Cierra el conteo 2 y comprueba que el detalle ya no tiene campos.
2. Celular (o el modo dispositivo de Chrome a 390 × 844): la captura frente al anaquel, sin desplazamiento horizontal; el teclado numérico (`inputmode="decimal"`) con el punto decimal; el campo no queda tapado por el teclado.
3. Como `consulta.demo`: la lista y el conteo 2 con sus diferencias, sin campos ni botones de cambio.
4. El menú a 768, 1100, 1200 y 1366 px (colapsado por debajo de 1200 y en una línea desde ahí), con el desplegable "Registrar" abierto con el teclado.
5. Lighthouse (*Accessibility*) en el detalle del conteo 2 y en iniciar con un error: ≥ 90.
6. Consola del navegador: sin errores ni avisos de CSP.

---

## 6. Lista para el *pull request*

- [ ] Todos los comandos de la sección 5 dan el resultado esperado.
- [ ] Todos los criterios de aceptación del ticket (readme, sección 6) están marcados.
- [ ] La definición de hecho común y la del ticket se cumplen.
- [ ] Los 12 pendientes de la sección 0.4 están atendidos y quitados de `pendientes.md`, salvo el *docstring* de `services.py`, que pasa a "Al tocar el archivo". Las 7 decisiones están en el `design.md` del cambio (la 1, superada el 1 de diciembre de 2026: sección 0.6).
- [ ] Cada parte (sección 0.6) tiene su cambio de OpenSpec, su commit y su revisión adversarial, y ninguna pasa de ~400 líneas de Python.
- [ ] Nada contradice ADR-0002 fuera de lo que supersede ADR-0028.
- [ ] Los puntos 16 (ampliado), 17 (ampliado) y 19 (nuevo) están descritos en el PR para TK-11.
- [ ] Capturas del conteo 2 en captura, con diferencias y cerrado, de la lista y de iniciar con el error de conteo en proceso, en escritorio y celular.

## 7. Si te bloqueas

| Síntoma | Causa probable | Solución |
|---|---|---|
| Al salir del campo no pasa nada | El `<form>` no tiene `hx-trigger="change, submit"`, o HTMX no cargó | Paso 6.1; la consola del navegador |
| Al capturar, la página entera aparece dentro del renglón | La vista no responde el fragmento a HTMX | `es_fragmento()` en `capturado()` y `form_invalid()`, y la cabecera `HX-Request` |
| Al capturar, el foco cae en `<body>` y el siguiente Tab empieza en el menú | La respuesta reemplaza el `<form>` (o el `<li>`), y el elemento con el foco no tiene `id`: HTMX 2 solo devuelve el foco por `id` | Al guardar, solo `#resultado-N` (`hx-target` del `<form>`); el campo y "Guardar" con `id` para los casos en que sí se reemplaza (paso 6.1) |
| Con 2 cambios rápidos queda guardado el primero, o el campo vuelve al valor viejo | La primera respuesta reemplazó el `<form>`: HTMX descarta la petición en cola de un elemento que ya no está, y el campo nuevo trae el valor viejo | No reemplazar el `<form>` al guardar; `hx-sync="this:queue last"` en el `<form>` (paso 6.1) |
| Al agregar un Medicamento con HTMX, el renglón no aparece y "Agregar" queda deshabilitado | `HX-Redirect` a la misma página con `#renglon-N`: el navegador solo salta al ancla y no recarga | Con HTMX, redirigir al detalle sin el ancla (`AgregarMedicamentoView.capturado`, paso 5) |
| El error de la cantidad no aparece | La respuesta de error fue a `#resultado-N` | `HX-Retarget: #captura-N` y `HX-Reswap: outerHTML` en `form_invalid` (`retarget` y `reswap` de `django_htmx.http`) |
| Después de corregir un error, el campo sigue marcado en rojo | La captura correcta respondió solo el resultado | El campo oculto `habia_error` y `_captura_corregida.html` (paso 5) |
| Una captura falló y no se vio nada | HTMX 2 no reemplaza nada con un `4xx`, un `5xx` o la red caída | `static/js/avisos.js` y `#aviso-conexion` en `base.html` (paso 8); el `<form>` necesita la clase `captura` y `data-medicamento` |
| `id` repetidos o el error de un renglón aparece en otro | Los `CapturaForm` sin `auto_id` propio | `CapturaForm.id_del_renglon()` en `ConteoMixin.fila` y en `get_form_kwargs` |
| El renglón pendiente muestra lo registrado | La plantilla lo calcula por su cuenta | Solo se dibuja lo que trae el `Renglon`; nunca se consulta `existencia` desde la vista |
| La baja del 30 de septiembre a las 20:00 aparece en octubre | El período se comparó en UTC | `_inicio_del_dia()` con `get_default_timezone()` (paso 3) |
| `NoReverseMatch: 'conteos' is not a registered namespace` | Falta el `include` en `config/urls.py` | Paso 5 |
| `403` en un `POST` del e2e | Falta `{% csrf_token %}` en un `<form>` | Paso 6; `test_views_csrf.py` lo detecta, porque lee el token del HTML |
| El enlace "Registrar baja" abre el formulario vacío | Los parámetros no se llaman como los campos de TK-04 (`origen`, `medicamento`, `cantidad`, `nota`) | `url_para_resolver` (paso 4.3) |
| `permission denied for table residente` en un test | El `UPDATE` de la prueba corre como `app_user` | Hazlo con `ejecutar_sql(..., rol="app_owner")` |
| `test_menu_en_una_linea_o_colapsado` falla a 1200 px | El menú tiene más de 5 entradas (no se agrupó "Registrar") o se agregó una nueva | El desplegable "Registrar" y `navbar-expand-xl` (paso 8, decisión 6); con más entradas, vuelve a medir |
| `DEFAULT_MESSAGE_LEVELS` no existe en la plantilla | Falta el procesador de contexto de mensajes | Está en `TEMPLATES` de `config/settings/base.py`: revisa que la vista use `RequestContext` (`render`, no `render_to_string` sin `request`) |
| Un test de TK-04 falla después del paso 1 | El *refactor* cambió algo más que el lugar del código | Compara con el original: solo cambian los imports |
