# TK-11 · Guía paso a paso: el conteo cerrado impreso

> **Ticket:** [readme, sección 6, TK-11](../../readme.md#6-tickets-de-trabajo) · **Tipo:** frontend, con un cambio de backend en un selector (la hoja impresa del detalle del conteo y lo que nadie contó; sin modelos, migraciones ni pantallas nuevas) · **Estimación:** 3 puntos (eran 2; sección 0.6, decisión 14) · **Rama:** la de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-11-conteo-impreso` solo si se empieza desde `main` (`CLAUDE.md`, Git)
>
> Esta guía explica **cómo** hacerlo. El **qué** y el **porqué** están en HU-05 (readme, sección 5) y en los ADR. Si algo de esta guía contradice al readme, manda el readme: avisa en el PR.
>
> **Integración** (readme, sección 6, "Puntos de integración"): este ticket **cambia** los puntos 12 (los renglones de un conteo cerrado) y 14 (el texto de la primera firma y la hoja de estilos del reporte), y **consume** los puntos 4, 7, 8, 11, 16 y 19.

> ✅ **El código de esta guía ya se ejecutó** el 4 de diciembre de 2026, paso por paso, en una copia limpia de `a23ebd9` con su propia base de pruebas (proyecto de Docker aparte), fuera del repositorio. El rojo del paso 0 y el verde de cada paso salieron como dice la guía: la suite sin los e2e ni los lentos (`make test-ci`), 1419 en verde y 1 omitido, con 99.2 % de cobertura (`conteos/selectors.py` 100 %; `conteos/views.py` 99 %, con la línea sin cubrir que ya tenía TK-07); los lentos de `conteos` e `inventario`, 11 en verde 3 veces seguidas; los e2e, 75 en verde con DejaVu Sans; lint, `check` y migraciones sin cambios; y el cambio de OpenSpec de la sección 0.2, válido con `--strict` y archivable, con las 9 specs en verde. Las 10 roturas de la sección 3.5 de entonces hicieron fallar su test. La ejecución corrigió la guía en 6 puntos: los títulos de 3 *Scenarios* de TK-06 se conservan (OpenSpec rechaza renombrarlos), la spec viva tiene 8 *Scenarios* y no 7, el test del N+1 de la hoja compara 2 conteos con diferencia, el ancho de impresión es siempre el de la hoja carta, el `EXPLAIN` de la consulta 2d apaga el *Index Scan* (sin eso falló 1 vez) y el código pasa `ruff format`.
>
> **Revisión adversarial de `a7523cc` (4 de diciembre de 2026), atendida:** aprobable, sin bloqueantes, con 2 mayores. El delta suma los *Scenarios* de los criterios 10, 12 y 13 de la ficha, y un requisito de integración (mayor 1). Lo capturado se excluye dentro de la consulta de lo no contado, como la consulta 2d del readme, para que un renglón guardado a media petición no salga como no contado (mayor 2). Por decisión del usuario, lo registrado al cerrar se ve sin el permiso de ver Movimientos, "Registradas al cerrar" se lee también en el escritorio, la hoja aclara esa cifra y "Contó:" queda documentado como quien inició el conteo (decisiones 8, 12 y 13). Se suman 4 tests (el cierre a media petición, en la pantalla y en la confirmación; los permisos parciales y lo capturado) y el e2e de lo no contado a 390 px. Todo se volvió a ejecutar en la copia: el rojo del paso 0; el verde, con la suite sin los e2e, esta vez con los 23 lentos (`dtest -m "not e2e"`), en 1446 en verde y 1 omitido (1419 + 4 tests nuevos + 23 lentos) y 99 % de cobertura (`conteos/selectors.py` 100 %, `conteos/views.py` 99 %); los lentos, 3 veces; los 76 e2e (75 + el caso nuevo a 390 px); lint, `check` y migraciones sin cambios; las 3 roturas nuevas, y el cambio de OpenSpec, válido y archivable, con 166 *Scenarios* en `conteos`.
>
> **Revisión acotada de `1c1e742` (4 de diciembre de 2026), atendida:** aprobable, sin bloqueantes ni mayores. La aclaración de lo no contado pasó al pie de la hoja, que se repite en cada hoja; el delta le da su propio *Scenario* (167 en `conteos`), restaura "si está cerrado" y el "DEBEN" de los campos, y el requisito de la hoja dice "quien inició el conteo"; las cifras llevan su comando, y la limitación de "Contó:" está en los pendientes ("Sin ticket"). Se volvió a ejecutar en la copia: `conteos` y la integración, los e2e de impresión del conteo y del reporte, y el cambio de OpenSpec. **Guía cerrada el 4 de diciembre de 2026**: lo que sigue es su implementación con `implementar-ticket`.

**Resultado al terminar:**
- **"Imprimir" en el detalle de un conteo cerrado,** para los 2 grupos. Abre el diálogo del navegador (`impresion.js`, ADR-0029).
- **Una hoja carta lista para firmar:** el encabezado y el aviso de confidencialidad en cada hoja, la nota, un renglón por Medicamento con registradas, contadas y la diferencia en palabras, y al final las firmas de quien contó y de la dirección.
- **Lo que nadie contó se dice,** en la hoja y en la pantalla: "No se realizó el conteo", con lo registrado al cerrar. Lo que llegó después del cierre no sale.
- **Un conteo en proceso no se imprime:** sin botón, y si alguien lo imprime desde el navegador, la hoja solo dice "Este conteo no está cerrado: no se puede imprimir.".
- **HU-05 y la épica EP-04 quedan completas.**

---

## 0. Antes de empezar

### 0.1 Lee primero (30 min)

| Qué | Dónde |
|---|---|
| HU-05 completa, con sus reglas (cambiadas el 3 de diciembre de 2026) y su definición de terminado | readme, sección 5 |
| TK-11 (Ticket 11) y los puntos de integración 12, 14, 16 y 19 | readme, sección 6 |
| El selector que vas a cambiar | `app/apps/conteos/selectors.py` (`Renglon` y `renglones_del_conteo`) |
| La pantalla que vas a ampliar | `DetalleConteoView` y `ConteoMixin` en `app/apps/conteos/views.py`, con `detalle.html`, `_renglon.html` y `_resultado.html` |
| La hoja que vas a copiar | `app/apps/reportes/templates/reportes/_reporte.html` (la tabla impresa), `templates/impresion/` y `static/css/impresion.css` |
| Los e2e de la hoja del reporte | `app/e2e/test_reporte.py` (`hojas()`, `contar_impresiones()` y los tests de la hoja) |
| ADR-0015 (el conteo no ajusta), **0012 (Movimientos inmutables)**, 0028 (cuadrícula del conteo), **0029 (botón "Imprimir")**, 0010 (cantidades), 0018 (índices) y 0023 (pruebas) | `docs/adr/` |
| La sección TK-11 de los pendientes | [`pendientes.md`](pendientes.md) |

### 0.2 Requisitos previos

- **TK-07 y TK-09 cerrados** (1 y 3 de diciembre de 2026): dan el detalle del conteo (punto 19) y la impresión (punto 14).
- **La ficha en el readme** (Ticket 11), ya escrita.
- **El criterio de la decisión 2 y la estimación, confirmados por el usuario el 4 de diciembre de 2026:** un Medicamento que llega después del cierre no sale en ese conteo, y el ticket vale 3 puntos.
- **Orden** (readme, sección 6, paso 5): TK-09 → **TK-11** → HB-10, parte C. Nunca en paralelo con otro ticket: comparte `test_integracion.py`, `impresion.css` e `integracion.md`.
- **Los tests en verde antes de tocar nada.** Anota el resultado.

```bash
git branch --show-current     # si dice main: git pull y git switch -c feature/TK-11-conteo-impreso
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
dj()    { docker compose exec web python manage.py "$@"; }
dtest() { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest "$@"; }
e2e()   { docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" \
              -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e -q "$@"; }

dtest apps/conteos apps/reportes apps/inventario -q -m "not lento"     # todo en verde
dtest apps/conteos -q -m lento                                         # los EXPLAIN, en verde
make e2e                                                               # todo en verde
ls app/apps/conteos/templates/conteos/_hoja.html   # No such file or directory   (lo crea este ticket)
```

> La línea que exporta `.env` lleva las contraseñas: los cuidados de la guía de TK-05, sección 0.2, valen aquí igual.

**Instala la fuente del CI** en tu contenedor, como en TK-09: los e2e de la hoja miden texto y cortes de página, y la fuente cambia los dos. Se pierde al recrear el contenedor:

```bash
docker compose exec -u root web sh -c "apt-get update -qq && apt-get install -y -qq fonts-dejavu-core"
docker compose exec web fc-match system-ui       # DejaVuSans.ttf
```

**Cambio de OpenSpec** (`implementar-ticket`): `tk-11-conteo-impreso`, con la línea `**Historia:** HU-05 · **Ticket:** TK-11 · **Épica:** EP-04`. Una sola *capability*, `conteos`:
- **ADDED:** "Hoja impresa del conteo cerrado", "Un conteo en proceso no se imprime" e "Integración de la hoja impresa con el inventario" (el escenario 14).
- **MODIFIED:** "Renglones del conteo a ciegas" (TK-06) y "Pantalla del detalle del conteo" (TK-07). **Copia los *Scenarios* que ya tienen** (8 y 6): un bloque `MODIFIED` reemplaza el requisito completo. Abajo están los que cambian y los nuevos; los demás van igual que en `openspec/specs/conteos/spec.md`. **Un *Scenario* que cambia conserva su título** aunque cambie su contenido: OpenSpec 2.1.0 rechaza un `MODIFIED` que omite un *Scenario* de la spec viva, y un título nuevo cuenta como omitir el viejo (comprobado en la copia: "omits scenario(s) the current spec still has").

`reportes` no cambia de comportamiento: la firma del reporte sigue diciendo "Elaboró", y la regla de `.fila-entidad` solo cambia de archivo (decisiones 10 y 11). Sus tests lo vigilan.

**Los textos.** Un requisito no pasa de 500 caracteres. Compruébalos con `openspec validate tk-11-conteo-impreso --strict` antes de escribir los tests.

`specs/conteos/spec.md`:

```markdown
## ADDED Requirements

### Requirement: Hoja impresa del conteo cerrado

Un conteo `CERRADO` DEBE (MUST) ofrecer "Imprimir" a los 2 grupos (ADR-0029). Su hoja DEBE (MUST) ser carta vertical, también desde el celular, sin menú ni botones: en cada hoja, el encabezado (Hogar, número, Entidad, período, cierre y quien inició el conteo) y el aviso de confidencialidad; la nota; cada renglón con registradas, contadas y la diferencia con palabra, o "No se realizó el conteo"; y al final las firmas de quien contó y de la dirección. Ninguna cantidad se oculta.

#### Scenario: Imprimir un conteo cerrado (HU-05)

- **GIVEN** que inicié sesión como "consulta.demo"
- **WHEN** abro el conteo 1 de María (septiembre de 2026) y pulso "Imprimir"
- **THEN** la hoja impresa muestra Metformina con 2 registradas, 2 contadas y "0 · Cuadra"
- **AND** Atorvastatina con 1 registrada, 0 contadas y "−1 · Faltante"
- **AND** el encabezado con el conteo #1, María Guadalupe Hernández López, del 1 al 30 de septiembre de 2026, cerrado el 30 de septiembre de 2026 a las 21:30, y "Contó: Jorge Salinas Pérez"
- **AND** la nota "Corte mensual de María. Falta 1 tableta de atorvastatina; se informó a la familia."
- **AND** los espacios para las firmas "Contó (nombre y firma)" y "Dirección (nombre y firma)"

#### Scenario: Cada hoja lleva el encabezado y el aviso (HU-05)

- **GIVEN** un conteo cerrado que ocupa 2 o más hojas
- **WHEN** lo guardo como PDF
- **THEN** cada hoja lleva una vez el encabezado, los títulos de las columnas y el aviso de confidencialidad
- **AND** las firmas salen una sola vez, en la última hoja, también si quedan solas en ella

#### Scenario: La hoja desde el celular (HU-05, requisito no funcional)

- **GIVEN** una ventana de 390 px
- **WHEN** imprimo el conteo 1
- **THEN** la hoja usa la tabla, sin el menú, la cuadrícula ni los botones, y no corta columnas, también con cantidades de 8 cifras

#### Scenario: El tamaño del texto de la hoja (pendiente de TK-09)

- **WHEN** imprimo el conteo 1
- **THEN** el texto de los renglones mide 12 pt y ningún texto de la hoja mide menos de 10.5 pt

#### Scenario: La hoja aclara lo registrado al cerrar (TK-11, decisión 8)

- **GIVEN** el conteo 2 cerrado sin contar Losartán ni Tempra
- **WHEN** lo imprimo
- **THEN** cada hoja lleva al pie "En lo que no se contó, "Registradas" es lo registrado al cerrar el conteo."
- **AND** el conteo 1, en el que todo se contó, no lo lleva

#### Scenario: Lo registrado al cerrar sin permiso de ver Movimientos (TK-11, decisión 13)

- **GIVEN** un usuario con solo el permiso de ver conteos, sin `inventario.view_movimiento`
- **AND** el conteo 2 cerrado sin contar Losartán
- **WHEN** lo abro
- **THEN** veo "Imprimir", y Losartán con 20 registradas al cerrar en la pantalla y en la hoja
- **AND** no veo "Movimientos del período"

#### Scenario: Las firmas del reporte siguen igual (TK-11, decisión 10)

- **WHEN** abro el reporte mensual de septiembre de 2026
- **THEN** su firma sigue diciendo "Elaboró (nombre y firma)", no "Contó (nombre y firma)"
- **AND** la página carga `impresion.css` y `reporte.css`

#### Scenario: La hoja sin JavaScript ni estilos en línea (TK-11)

- **WHEN** abro el conteo 1 cerrado, con su hoja y su botón
- **THEN** la página no tiene *scripts* en línea, `<style>`, atributos `style` ni `on*`
- **AND** ningún `id` se repite

### Requirement: Un conteo en proceso no se imprime

Un conteo `EN_PROCESO` NO DEBE (MUST NOT) ofrecer "Imprimir", y si se imprime desde el navegador, la hoja DEBE (MUST) llevar solo "Este conteo no está cerrado: no se puede imprimir.", sin encabezado, renglones, cantidades ni firmas. El HTML de un conteo en proceso NO DEBE (MUST NOT) traer la hoja.

#### Scenario: Un conteo en proceso no se imprime (HU-05)

- **WHEN** abro el conteo 2 del Hogar, que está `EN_PROCESO`
- **THEN** no veo el botón "Imprimir"
- **AND** si lo imprimo desde el navegador, la hoja solo dice "Este conteo no está cerrado: no se puede imprimir."
- **AND** no lleva encabezado, renglones, cantidades ni firmas

### Requirement: Integración de la hoja impresa con el inventario

El cierre desde la pantalla del conteo y una entrada posterior desde el formulario de TK-04 DEBEN (MUST) dejar en la pantalla y en la hoja lo que nadie contó, sin lo que llegó después del cierre, y `v_conciliacion_existencia` vacía: el conteo no ajusta (ADR-0015) (escenario 14 de la prueba de integración).

#### Scenario: Del cierre a la hoja impresa (integración, escenario 14)

- **GIVEN** que "operador.demo" cerró el conteo 2 desde su pantalla sin contar Losartán ni Tempra
- **AND** que después registró en el formulario una entrada de 2 Ventolin al Hogar
- **WHEN** "consulta.demo" abre el conteo 2
- **THEN** Losartán (20) y Tempra (0) dicen "No se realizó el conteo" en la pantalla y en la hoja
- **AND** Ventolin no sale, aunque la pantalla de Existencias ya lo muestra
- **AND** `v_conciliacion_existencia` queda vacía

## MODIFIED Requirements

### Requirement: Renglones del conteo a ciegas

Los renglones de un conteo DEBEN (MUST) ser los capturados y, según el estado en la base (no el de la instancia): en `EN_PROCESO`, los pendientes (Medicamentos con fila de saldo de la Entidad, incluidos los agotados, sin renglón), que NO DEBEN (MUST NOT) traer lo registrado; en `CERRADO`, los no contados (Medicamentos sin renglón con Movimientos de la Entidad hasta `cerrado_en`), con lo registrado al cerrar. Ordenados por nombre sin acentos y sin N+1.

<!-- Aquí van, sin cambios, los 5 Scenarios que no cambian de los 8 que ya tiene: "Al iniciar, los
     pendientes no muestran lo registrado", "Continuar un conteo en proceso y ver diferencias",
     "Los pendientes de un residente egresado", "Consultar un conteo cerrado" y "Los renglones
     capturados usan uq_detalle_conteo". Los otros 3 cambian de contenido, no de título (abajo):
     OpenSpec 2.1.0 no deja quitar un Scenario en un MODIFIED, y renombrarlo cuenta como quitarlo.
     Después, los 5 nuevos. -->

#### Scenario: Un conteo cerrado no muestra pendientes (TK-06, criterio 13)

- **GIVEN** el conteo 2 cerrado con Losartán y Tempra sin capturar
- **WHEN** consulto sus renglones
- **THEN** son Aspirina Protect 58/58/0, Losartán no contado con 20 registradas, Omeprazol 58/59/−1, Paracetamol 80/80/0 y Tempra no contado con 0 registradas
- **AND** ninguno es pendiente

#### Scenario: Una instancia leída antes del cierre no muestra pendientes (revisión de TK-06, menor 3)

- **GIVEN** una pantalla que leyó el conteo 2 `EN_PROCESO`, y otro usuario que lo cerró después con Losartán y Tempra sin capturar
- **WHEN** consulto los renglones con lo que leyó la pantalla
- **THEN** son los mismos 5 del Scenario anterior, sin pendientes

#### Scenario: Los renglones sin N+1 (TK-06, pruebas)

- **GIVEN** el conteo 2 del Hogar
- **WHEN** consulto sus renglones y la presentación de cada medicamento
- **THEN** se hacen 3 consultas con el conteo `EN_PROCESO` y 4 con el conteo `CERRADO` y algo sin contar, sin importar cuántos renglones haya

#### Scenario: Lo que llega después del cierre no sale (HU-05)

- **GIVEN** el conteo 2 cerrado el 15 de octubre de 2026 a las 19:00 sin contar Losartán ni Tempra
- **WHEN** después entran 2 Ventolin y 5 Losartán al Hogar, y consulto sus renglones
- **THEN** Ventolin no sale
- **AND** Losartán sigue con 20 registradas, aunque su Existencia ya sea 25

#### Scenario: El instante del cierre (TK-11, decisión 3)

- **WHEN** el conteo 2 se cierra en el mismo instante de una entrada de 2 Ventolin al Hogar
- **THEN** Ventolin sale como no contado, con 2 registradas
- **AND** si se cierra un microsegundo antes, no sale

#### Scenario: Lo que llega y sale por transferencia (TK-11)

- **GIVEN** un conteo de Carmen en el que solo se contó Eutirox
- **WHEN** lo cierro y consulto sus renglones
- **THEN** Exelon no contado tiene 3 registradas (30 − 27) y Paracetamol 14 (20 recibidas − 6)

#### Scenario: Lo capturado nunca sale como no contado (TK-11)

- **GIVEN** el conteo 2 cerrado, con Aspirina Protect, Omeprazol y Paracetamol capturados
- **WHEN** se consulta lo no contado sin la lista de los capturados que se leyó antes
- **THEN** solo salen Losartán (20) y Tempra (0): lo capturado se excluye en la base, en la misma consulta

#### Scenario: Lo no contado usa los índices de la Entidad (consulta 2d; TK-11)

- **GIVEN** los recorridos secuenciales desalentados
- **WHEN** se explica la consulta de lo no contado del conteo 2 cerrado, tal como la hace el selector
- **THEN** el plan usa `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`, sin recorrer `movimiento`

### Requirement: Pantalla del detalle del conteo

El detalle DEBE (MUST) mostrar el número, la Entidad, el período, el estado, quién contó, la nota y, si está cerrado, su cierre. Cada renglón DEBE (MUST) tener una sola representación en pantalla, una cuadrícula (ADR-0028). Un pendiente NO DEBE (MUST NOT) mostrar lo registrado; un no contado DEBE (MUST) decir "No se realizó el conteo" con lo registrado al cerrar; un inactivo, "Dado de baja". Los campos, "Agregar" y "Cerrar conteo" DEBEN (MUST) verse solo en `EN_PROCESO` con su permiso. Sin N+1.

<!-- Aquí van los 6 Scenarios que ya tiene, sin cambios. Se agregan: -->

#### Scenario: Lo que nadie contó se dice (HU-05)

- **GIVEN** que el conteo 2 del Hogar se cerró sin contar Losartán ni Tempra
- **WHEN** lo abro
- **THEN** Losartán dice "No se realizó el conteo" con "Registradas al cerrar: 20", y Tempra con 0, en el escritorio y en el celular, sin desplazamiento horizontal
- **AND** no tienen campo, ni "Pendiente de contar", ni lo contado, ni "Registrar baja/entrada"

#### Scenario: Un cierre a media petición (TK-11)

- **GIVEN** una pantalla que leyó el conteo 2 `EN_PROCESO`, y otro usuario que lo cierra antes de que lea sus renglones, sin contar Losartán ni Tempra
- **WHEN** se dibuja el detalle o la confirmación del cierre
- **THEN** Losartán y Tempra salen como no contados, sin campo
- **AND** la confirmación cuenta como contados solo los 3 que tienen cifra

#### Scenario: La hoja de un conteo cerrado sin N+1 (TK-11)

- **WHEN** abro un conteo cerrado con 3 renglones (1 contado) y otro con 6 (3 contados)
- **THEN** las 2 respuestas hacen el mismo número de consultas
```

### 0.3 Pendientes que retoma este ticket

Vienen de la sección TK-11 de [`pendientes.md`](pendientes.md). Los atiende todos.

| Pendiente | Qué hace este ticket |
|---|---|
| 1. `_firmas.html` dice "Elaboró", y HU-05 pide la firma de quien contó | **Se atiende:** la pieza recibe `primera_firma`, con "Elaboró (nombre y firma)" por omisión, y el conteo pasa "Contó (nombre y firma)" (decisión 10). Un test comprueba que el reporte sigue diciendo "Elaboró" |
| 2. Un conteo `EN_PROCESO` no se imprime; el navegador no se puede bloquear | **Se atiende** con las clases de impresión de Bootstrap (`d-print-none` y `d-print-block`), que son reglas de `@media print`, y un e2e que lee el PDF: su único texto es el aviso (decisión 6) |
| 3. "No se realizó el conteo" en lo que nadie contó, también en la pantalla, con lo registrado al cerrar, calculado con los Movimientos | **Se atiende:** `renglones_del_conteo` suma los no contados de un conteo `CERRADO` (decisiones 1 a 4), con sus tests y su `EXPLAIN` |
| 4. El riesgo de que un Medicamento que llega después del cierre salga como no contado | **Se atiende:** la lista sale de los Movimientos hasta `cerrado_en`, no de las Existencias de hoy (decisión 2). El criterio del usuario ("al cierre de mes se cierra con lo que se tiene en mano") está en el Gherkin de HU-05, y el usuario lo confirmó el 4 de diciembre de 2026 (sección 0.2) |
| 5. Lo que HU-05 contradice: la spec de `conteos`, el punto 12, la ficha de TK-06, el *docstring* de `renglones_del_conteo` y sus tests | **Se atiende:** los 2 requisitos `MODIFIED` de la sección 0.2, el punto 12 y la ficha de TK-06 (en el readme, ya cambiados al escribir esta guía), el *docstring* (paso 1) y 3 tests de TK-06 que cambian (sección 3.1). `Renglon.pendiente` no se reutiliza: hay un concepto nuevo, `no_contado` (decisión 4). Las guías de TK-06 y TK-07 son registro histórico: siguen diciendo "solo lo capturado" y "2 consultas", y no se cambian |
| 6. La estimación de 2 puntos es anterior a las decisiones del 3 de diciembre | **Se atiende:** 3 puntos (decisión 14) |
| 7. `.badge` se imprime a `0.875em`: 10.5 pt solo si su padre mide 12 pt | **Se atiende:** la hoja del conteo no usa `.badge` (la diferencia va en texto), y el test de tamaños se repite sobre ella (sección 3.3) |
| 8. Por qué lo registrado de un renglón sin contar se calcula y no se guarda (ADR-0015) | **Se atiende:** las 2 opciones y sus costos, en la decisión 1. No contradice ADR-0015: no hace falta un ADR nuevo |
| 9. `impresion.css` mezcla reglas comunes con `.fila-entidad`, que es del reporte | **Se atiende:** `.fila-entidad` pasa a `static/css/reporte.css`, que solo carga el reporte (decisión 11) |
| 10. `_encabezado.html` toma `hogar` y `user` del contexto | **Se atiende:** la vista del conteo da `hogar` y `generado_en`; `user` lo pone el procesador de contexto de Django, como en el reporte |

### 0.4 Las 6 preguntas de esta guía

| Pregunta | Respuesta | Cómo se comprueba |
|---|---|---|
| ¿Hace falta guardar lo que nadie contó? | **No.** Se calcula con los Movimientos de la Entidad hasta `cerrado_en`, que son inmutables (ADR-0012): el resultado no cambia, salvo en los milisegundos de la decisión 3 (decisión 1) | `test_lo_que_llega_despues_del_cierre_no_cuenta` |
| ¿De dónde sale la lista de lo no contado? | De los **Movimientos**, no de las filas de `existencia` de hoy: si no, un Medicamento que llegó después del cierre saldría | El mismo test, con Ventolin |
| ¿La hoja necesita una pantalla nueva? | **No** (HU-05): es una tabla solo para imprimir dentro del detalle, porque la pantalla es una cuadrícula (ADR-0028) | `test_la_hoja_del_conteo_1` |
| ¿Cómo se prueba que un conteo en proceso no se imprime? | Se genera el **PDF de verdad**: su único texto es el aviso | `test_un_conteo_en_proceso_no_se_imprime` |
| ¿Se puede romper la captura a ciegas? | **No:** con el conteo `EN_PROCESO`, la subconsulta del cierre no da fila y lo no contado sale vacío, aunque la instancia diga otra cosa | `test_un_pendiente_no_es_un_no_contado` |
| ¿Necesita un ADR? | **No.** ADR-0015 habla de la foto de lo contado; lo no contado no tiene foto, porque nadie lo contó. ADR-0029 ya prevé el botón en el detalle del conteo | Revisión adversarial contra los ADR |

### 0.5 Trampas

| Trampa | Qué pasa | Cómo se evita |
|---|---|---|
| Sacar lo no contado de las Existencias de hoy | Un Medicamento que entró después del cierre sale como "No se realizó el conteo" | La lista y la cifra salen de los Movimientos con `fecha_hora <= cerrado_en` |
| Calcular lo registrado al cerrar con `existencia.saldo` | Da el saldo de hoy, no el del cierre | La suma de los Movimientos hasta el cierre |
| Leer `conteo.cerrado_en` o `conteo.estado` de la instancia | Una pantalla que leyó el conteo antes del cierre lo calcula mal | El cierre se lee en la misma consulta, con una subconsulta (`Subquery`) de la base |
| Marcar lo no contado como `pendiente` | Lo registrado llegaría a la plantilla de un pendiente, que lo oculta: se rompe la regla "un pendiente nunca trae lo registrado" | Un campo nuevo, `Renglon.no_contado`, y `pendiente` es falso para él |
| Contar como capturado todo lo que no es pendiente (`not r.pendiente`) | La confirmación del cierre listaría lo no contado como contado | Capturado es `r.cantidad_fisica is not None` |
| Cerrar el conteo con el servicio y después registrar una entrada, en un test que compara horas | Si el reloj de la máquina virtual salta, la entrada queda antes del cierre (`pendientes.md`, "Al tocar el archivo") | Los tests de "después del cierre" cierran el conteo 2 con `ejecutar_sql`, en el 15 de octubre a las 19:00, como `cargar_mock.sql` |
| Usar `data-test="nota"` o `data-test="renglon"` en la hoja | Rompe los tests de TK-07, que buscan un solo elemento con esos nombres en la página | La hoja usa `nota-impresa` y `renglon-impreso` |
| Poner la hoja dentro del `<div class="d-print-none">` | No se imprime nada | La hoja va después de ese `<div>` |
| Dibujar la hoja en un conteo en proceso, oculta | Las cantidades de lo capturado viajan en el HTML de una hoja que no se puede imprimir | La hoja solo se incluye con `cerrado` |
| La diferencia con `.badge` en la hoja | En blanco y negro el color no se ve, y `.badge` mide `0.875em` | Texto: "−1 · Faltante" |
| `{% include ... with titulo="Conteo físico #"|add:conteo.pk %}` | `add` no suma un texto y un número: da `""` | `conteo.pk|stringformat:"d"` en un `{% with %}` (paso 3) |
| Sobrescribir `{% block scripts %}` y perder `avisos.js` | La captura deja de avisar si falla | `avisos.js` está fuera del bloque en `base.html`: el bloque solo agrega `impresion.js` |
| `pagina.evaluate("a; window.print = ...")` en Playwright | Si el resultado es una función, Playwright la ejecuta | `contar_impresiones()` de `test_reporte.py` |
| Comparar el texto de un renglón del PDF como una sola frase | pypdf puede leer las celdas en otro orden | Los renglones se comprueban en el DOM con `emulate_media`; el PDF solo cuenta lo que se repite en cada hoja |

### 0.6 Decisiones de diseño

1. **Lo no contado se calcula, no se guarda.** Hay 2 opciones, y la guía elige la A:
   - **A. Calcularlo al leer** con los Movimientos de la Entidad hasta `cerrado_en` (elegida). Sin migración y sin tocar el servicio de TK-06 ni los *triggers*. El resultado no cambia: los Movimientos son inmutables (ADR-0012), su `fecha_hora` la pone la base, y una corrección posterior es otro Movimiento, con su propia fecha. La única excepción es la ventana de la decisión 3: un Movimiento con `fecha_hora` anterior al cierre que confirma después cambia lo calculado entre una lectura y la siguiente, durante milisegundos. Sirve también para el conteo 1 del mock y cualquier conteo ya cerrado. Costo: 2 consultas más al abrir un conteo cerrado, y que nadie inserte Movimientos con fecha en el pasado (solo `app_owner` podría, como el mock; la aplicación no: ADR-0011).
   - **B. Guardarlo al cerrar,** como renglones con `cantidad_fisica` nula o en una tabla nueva. Costo: una migración (`cantidad_fisica` deja de ser obligatoria, `diferencia` generada con nulos, `ck_detalle_fisica`), cambiar `cerrar_conteo`, `tg_detalle_conteo_cerrado`, `listar_conteos` (que cuenta los renglones capturados), la API V2 y la conciliación del mock, y una migración de datos para los conteos ya cerrados. Descartada: más riesgo, sin ganar exactitud.

   No contradice ADR-0015: la foto sigue siendo la de cada renglón capturado, tomada al contar. Lo no contado no tiene foto porque nadie lo contó; lo que se muestra es lo registrado al cerrar, un dato que el ADR no trata.
2. **La lista de lo no contado también sale de los Movimientos.** Son los Medicamentos sin renglón con algún Movimiento de la Entidad hasta `cerrado_en`, aunque sumen 0 (Tempra). Uno que llegó después del cierre no sale (HU-05: "al cierre de mes se cierra con lo que se tiene en mano"). Equivale a "tenía fila de saldo al cerrar", porque la fila de `existencia` nace con el primer Movimiento y nunca se borra.
3. **El instante del cierre cuenta: `fecha_hora <= cerrado_en`,** como `cargar_mock.sql` con la foto (`fecha_hora <= creado_en`). La línea del tiempo es `fecha_hora`, la misma del reporte mensual y del historial: un Movimiento cuya transacción empezó antes del cierre y se confirmó después cuenta como anterior. Mientras esa transacción no confirma (milisegundos), una pantalla abierta no lo ve; la siguiente sí. Se acepta: la hoja se imprime después.
4. **Un concepto nuevo, `Renglon.no_contado`.** `pendiente` es lo que falta contar en un conteo `EN_PROCESO`, sin lo registrado (a ciegas); `no_contado` es lo que nadie contó en un conteo `CERRADO`, con lo registrado al cerrar en `cantidad_sistema`. `pendiente` pasa a ser `cantidad_fisica is None and not no_contado`. El estado lo decide la base, como ya lo hacía la consulta de los pendientes.
5. **La hoja es una tabla solo para imprimir** (`d-none d-print-table`), porque la pantalla es una cuadrícula (ADR-0028), y solo se dibuja con el conteo cerrado. Todo lo demás del detalle va en un `<div class="d-print-none">`.
6. **Un conteo en proceso imprime solo el aviso,** con `d-none d-print-block`. No hace falta una regla nueva en `impresion.css`: las clases de impresión de Bootstrap ya son reglas de `@media print`. El detalle carga `impresion.css` en los 2 estados, porque es la hoja que oculta el menú.
7. **La nota va una vez, en el primer renglón del cuerpo,** no en el encabezado que se repite: puede tener hasta 1000 caracteres y llenaría cada hoja. Sigue en la primera hoja, justo después del encabezado.
8. **Las columnas:** Medicamento, Registradas, Contadas y Diferencia. La diferencia en texto, con signo y palabra ("−1 · Faltante"), sin color. Lo no contado: "No se realizó el conteo" en las 2 últimas columnas (`colspan="2"`), con lo registrado al cerrar en "Registradas", y un renglón del pie, que se repite en cada hoja, aclara que, en lo que no se contó, "Registradas" es lo registrado al cerrar: lo contado lleva la foto de cuando se contó. En la pantalla, esa cifra dice "Registradas al cerrar" en todos los anchos (decisión del usuario, 4 de diciembre de 2026).
9. **Lo que se registró para resolver las diferencias no va en la hoja.** La hoja es la evidencia de lo que se encontró; los Movimientos, de cómo se resolvió (ADR-0015, consecuencias). Están en el historial y en el reporte mensual.
10. **`_firmas.html` recibe `primera_firma`.** Por omisión, "Elaboró (nombre y firma)", así el reporte no cambia; el conteo pasa "Contó (nombre y firma)".
11. **`.fila-entidad` pasa a `static/css/reporte.css`,** que solo carga `reportes/mensual.html`. `impresion.css` queda con lo común a las 2 hojas.
12. **El encabezado:** el de `impresion/_encabezado.html` (Hogar, "Conteo físico #1", la Entidad y "Generado el … por" quien imprime), más el período, el cierre y "Contó:" con el nombre de quien hizo el conteo. Se repite en cada hoja. **Limitación aceptada** (decisión del usuario, 4 de diciembre de 2026): "Contó:" es `conteo.usuario`, quien inició el conteo, porque `detalle_conteo` no guarda quién capturó cada renglón; con 1 a 3 usuarios, otro pudo capturar. Quien contó de verdad firma en "Contó (nombre y firma)". Para el Hogar, el subtítulo repite su nombre, como en el reporte mensual, y la nota pierde sus saltos de línea, como en la pantalla.
13. **Lo cargan todos los que ven el detalle** (`view_conteofisico`): imprimir es leer. **Lo registrado al cerrar se ve también sin `inventario.view_movimiento`** (decisión del usuario, 4 de diciembre de 2026), aunque salga de la suma de los Movimientos y el detalle oculte a ese usuario "Ya registrado" y los Movimientos del período: es una cifra del conteo que se firma, no un Movimiento, y HU-05 pide no ocultar ninguna cantidad. Lo prueba `test_lo_registrado_al_cerrar_sin_permiso_de_ver_movimientos`.
14. **3 puntos, no 2.** El backlog estimaba solo la plantilla. Después de las decisiones del 3 de diciembre, el ticket cambia también un selector de TK-06 con su spec y 3 de sus tests, la pantalla del conteo cerrado y 2 piezas de TK-09, y suma un `EXPLAIN` y un escenario de integración. Es comparable a TK-09 (3 puntos).
15. **Sin URL nueva,** así que `test_views_sin_cache.py` no cambia: el detalle ya está en sus listas.
16. **La Entidad se muestra como en la pantalla** (`{{ conteo.entidad }}`), sin el estado del Residente.

### 0.7 Cómo funciona una petición (lee esto antes de programar)

```
GET /conteos/1/
   │
   ├─ SinCacheMixin, HtmxLoginMixin, permisos (view_conteofisico)     (sin cambios, TK-07)
   ├─ ConteoMixin.contexto_del_detalle()
   │     ├─ renglones_del_conteo(conteo)                               (punto 12, cambia)
   │     │     ├─ 1. los capturados                                    (consulta 2a)
   │     │     ├─ 2. los pendientes: solo si la base dice EN_PROCESO
   │     │     ├─ 3. lo registrado al cerrar: solo si la base dice CERRADO   (consulta 2d, nueva)
   │     │     └─ 4. los Medicamentos de lo no contado (si hubo)
   │     └─ ¿cerrado? → hogar() y generado_en, para el encabezado de la hoja
   └─ detalle.html
         ├─ <div class="d-print-none">  la pantalla, con "Imprimir" si está cerrado
         └─ ¿cerrado? → _hoja.html (d-none d-print-table)
            si no     → el aviso (d-none d-print-block)
```

---

## 1. Archivos que vas a crear o modificar

| Archivo | Qué |
|---|---|
| `app/apps/conteos/selectors.py` | `Renglon.no_contado`, `_registrado_al_cerrar` y `renglones_del_conteo` |
| `app/apps/conteos/views.py` | `ConteoMixin.fila` (sin campo en lo no contado), `contexto_del_detalle` (`hogar`, `generado_en` y `con_no_contados`) y `CierreConteoView` (capturado = con lo contado) |
| `app/apps/conteos/templates/conteos/detalle.html` | La pantalla en `d-print-none`, el botón, la hoja o el aviso, y los 2 archivos de impresión |
| `app/apps/conteos/templates/conteos/_hoja.html` | **Nuevo.** La tabla impresa |
| `app/apps/conteos/templates/conteos/_renglon.html`, `_resultado.html` | Lo no contado |
| `app/templates/impresion/_firmas.html` | `primera_firma` |
| `app/static/css/impresion.css` | Sin `.fila-entidad` |
| `app/static/css/reporte.css` | **Nuevo.** `.fila-entidad` |
| `app/apps/reportes/templates/reportes/mensual.html` | Carga `reporte.css` |
| `app/apps/conteos/tests/test_selectors.py` | 3 tests cambian y se suman 6 (sección 3.1) |
| `app/apps/conteos/tests/test_views_impresion.py` | **Nuevo** (sección 3.2) |
| `app/e2e/test_conteo_impreso.py` | **Nuevo** (sección 3.3) |
| `app/apps/inventario/tests/test_integracion.py` | Escenario 14 (sección 3.4) |
| `docs/tickets/integracion.md` | Escenario 14 |

**Puntos de integración:**

| Capa | Qué aporta o usa |
|---|---|
| Base de datos | Nada nuevo: la consulta 2d usa los índices de la consulta 2c (`ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha`) |
| Backend | Cambia `renglones_del_conteo` (punto 12): un conteo cerrado lista también lo no contado. Ningún servicio cambia |
| Frontend | La hoja y el botón en el detalle (punto 14, con `primera_firma`); usa los *mixins* (16) y los filtros del conteo (19) |

**No cambian:** `services.py`, `exceptions.py`, `forms.py`, `urls.py` y las migraciones de `conteos`; `apps/reportes` salvo `mensual.html`; `apps/api`, `openapi.yaml`, `conftest.py`, `pruebas.py` y `impresion.js`. Si falla un test que ya existía y no está en la sección 3.1, el error está en el código nuevo.

### 1.1 Archivos compartidos: con quién choca cada uno

| Archivo | Quién más lo toca | Qué hace TK-11 |
|---|---|---|
| `conteos/selectors.py` | TK-06 y TK-07 | Cambia `Renglon` y `renglones_del_conteo`; `listar_conteos` y `movimientos_del_conteo` no cambian |
| `conteos/views.py` y las plantillas del detalle | TK-07 | Cambia 3 métodos y 3 plantillas, y agrega `_hoja.html` |
| `templates/impresion/_firmas.html`, `impresion.css` | TK-09 | `primera_firma`; saca `.fila-entidad` |
| `reportes/mensual.html` | TK-09 | 1 línea |
| `conteos/tests/test_selectors.py` | TK-06 y TK-07 | Cambia 3 tests de TK-06 y agrega 6 |
| `test_integracion.py`, `integracion.md` | TK-03 a TK-10 | Agrega el escenario 14 |
| `readme.md`, `CLAUDE.md`, `pendientes.md` y los transcripts | Todos | Al cerrar, en el commit de este ticket |

---

## 2. Tareas paso a paso

El orden es el de `implementar-ticket`: primero los tests, en rojo, y después el código.

Los 6 casos nuevos del selector sin los lentos son 5 tests, uno de ellos con 2 casos (`test_el_instante_del_cierre`); el sexto test nuevo es el `EXPLAIN` (`lento`).

> Tabla de avance: paso 0 ☐ · paso 1 ☐ · paso 2 ☐ · paso 3 ☐ · paso 4 ☐.

### Paso 0. Tests en rojo (≈ 40 min)

1. **Comprueba** los requisitos de la sección 0.2 y escribe el cambio de OpenSpec.
2. **Escribe los tests de la sección 3,** en sus 4 archivos. Desde aquí quedan congelados: ningún paso posterior los toca.
3. **Míralos fallar,** cada archivo por separado, y anota el número de cada uno en el PR:

```bash
dtest apps/conteos/tests/test_selectors.py -q -m "not lento"   # 9 fallan: los 3 que cambian y 6 casos nuevos
dtest apps/conteos/tests/test_selectors.py -q -m lento         # 1 falla: el EXPLAIN de la consulta 2d
dtest apps/conteos/tests/test_views_impresion.py -q    # 11 fallan y 1 pasa (la CSP, regresión)
dtest apps/inventario/tests/test_integracion.py -q     # 1 falla (el escenario 14), los 13 anteriores pasan
e2e e2e/test_conteo_impreso.py                         # los 10 fallan: no hay botón, hoja ni aviso
```

El rojo de cada test está en el *docstring* de su archivo (sección 3). Si alguno pasa antes de tiempo y no dice "regresión", el test no prueba lo que dice.

### Paso 1. Lo que nadie contó, en el selector (≈ 40 min)

En `app/apps/conteos/selectors.py`:

1. **Las importaciones.** Cambia la línea de `django.db.models` y quita la de `normalizar` de `inventario.selectors`, que solo la reexporta (pendiente de "Al tocar el archivo"):

```python
from django.db.models import (
    Case,
    Count,
    DecimalField,
    Exists,
    F,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Sum,
    When,
)

from apps.catalogo.models import Medicamento
from apps.entidades.models import Entidad
from apps.expresiones import normalizar
from apps.inventario.models import Movimiento
```

2. **El *docstring* del módulo:** agrega al final un párrafo nuevo, partido en 2 líneas para no pasar de 99 caracteres: "Desde TK-11, un conteo CERRADO lista también lo que nadie contó, con lo registrado al cerrar (consulta 2d)."

3. **`Renglon`, con el concepto nuevo:**

```python
@dataclass(frozen=True)
class Renglon:
    """Un renglón del conteo. Hay 3 clases:

    - Capturado: lo contado, lo registrado (la foto, al contar) y la diferencia.
    - Pendiente (conteo EN_PROCESO, aún sin contar): sin cantidades (conteo a ciegas, HU-03).
    - No contado (conteo CERRADO, nadie lo contó; TK-11): sin lo contado ni la diferencia, y con
      lo registrado al cerrar en cantidad_sistema (HU-05). No es una foto: se calcula con los
      Movimientos, que son inmutables (decisión 1 de la guía de TK-11).
    """

    medicamento: Medicamento
    cantidad_fisica: Decimal | None = None
    cantidad_sistema: Decimal | None = None
    diferencia: Decimal | None = None
    no_contado: bool = False

    @property
    def pendiente(self) -> bool:
        return self.cantidad_fisica is None and not self.no_contado
```

4. **La consulta 2d**, debajo de `_orden`:

```python
def _registrado_al_cerrar(*, conteo: ConteoFisico, sin: list[int]) -> dict[int, Decimal]:
    """Lo registrado de cada Medicamento de la Entidad al cerrar el conteo (consulta 2d).

    Es la suma de los Movimientos de la Entidad con fecha_hora hasta cerrado_en, incluido: lo que
    llega (Entradas y Transferencias recibidas) suma, y lo que sale (Bajas y Transferencias
    enviadas) resta. Solo salen los Medicamentos con algún Movimiento hasta entonces, también si
    suman 0, sin los que tienen renglón en el conteo y sin los de sin (los pendientes ya
    listados). Un Medicamento que llegó después del cierre no sale (HU-05).

    El cierre y lo capturado se leen en la misma consulta y con el estado de la base: si el
    conteo no está CERRADO, la subconsulta no da fila, fecha_hora <= NULL no es verdadero y el
    resultado es {}. Así, la captura a ciegas no puede recibir lo registrado, y un renglón
    capturado nunca sale como no contado, aunque se haya guardado después de leer los capturados
    (revisión de a7523cc, M2). Una consulta, por los índices de Entidad de la consulta 2c
    (sección 3.3 del readme).

    Ejemplo, con el mock y el conteo 2 cerrado sin contar Losartán ni Tempra:
        _registrado_al_cerrar(conteo=conteo_2, sin=[])
        # {2: Decimal("20.00"), 7: Decimal("0.00")}
    """
    entidad = conteo.entidad_id
    cierre = ConteoFisico.objects.filter(pk=conteo.pk, estado=ConteoFisico.Estado.CERRADO).values(
        "cerrado_en"
    )
    contado = DetalleConteo.objects.filter(
        conteo_id=conteo.pk, medicamento_id=OuterRef("medicamento_id")
    )
    filas = (
        Movimiento.objects.filter(
            ~Exists(contado),
            Q(entidad_origen_id=entidad) | Q(entidad_destino_id=entidad),
            fecha_hora__lte=Subquery(cierre),
        )
        .exclude(medicamento_id__in=sin)
        .order_by()
        .values("medicamento_id")
        .annotate(
            registrado=Sum(
                Case(
                    When(entidad_destino_id=entidad, then=F("cantidad")),
                    default=-F("cantidad"),
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            )
        )
        .values_list("medicamento_id", "registrado")
    )
    return dict(filas)
```

> **Por qué lo capturado se excluye en la consulta (`~Exists(contado)`) y no con la lista que se leyó antes:** si otro usuario guarda un renglón después de la consulta de los capturados y cierra el conteo antes de la de lo no contado, la lista no lo trae y saldría como "No se realizó el conteo" aunque se contó. Excluido en la base, en esa respuesta solo falta, y la siguiente lo muestra (revisión de `a7523cc`, M2). Es la consulta 2d del readme (`NOT IN` de `detalle_conteo`). `sin` lleva solo los pendientes: si el cierre cae entre la consulta de los pendientes y esta, uno ya listado no se repite.
>
> **Por qué `When(entidad_destino_id=entidad)` basta:** un Movimiento de la consulta tiene la Entidad como origen o como destino, nunca las 2 (una Transferencia no va de una Entidad a sí misma). Si es el destino, llega; si no, sale.

5. **`renglones_del_conteo`.** Reemplaza su *docstring* y su final:

```python
def renglones_del_conteo(*, conteo: ConteoFisico) -> list[Renglon]:
    """Los renglones capturados y, según el estado del conteo en la base, los pendientes o los
    no contados.

    - EN_PROCESO: los pendientes, los medicamentos con fila de saldo de la Entidad (incluidos los
      agotados, saldo 0) que aún no tienen renglón. No llevan lo registrado: ni siquiera se lee
      (conteo a ciegas).
    - CERRADO (TK-11, HU-05): los no contados, los medicamentos sin renglón con Movimientos de la
      Entidad hasta cerrado_en, con lo registrado al cerrar (_registrado_al_cerrar). Lo que llegó
      después del cierre no sale.

    El estado lo decide la base, no la instancia que recibe (revisión de TK-06, menor 3): la
    consulta de los pendientes lleva un Exists del conteo EN_PROCESO, y la de lo no contado, una
    subconsulta del cierre del conteo CERRADO. Una instancia leída antes de un cierre muestra lo
    no contado, y nunca pendientes con lo registrado. Usa solo conteo.pk y conteo.entidad_id, sin
    releer el conteo. Ordenados por nombre sin acentos, concentración e id. 3 consultas, y 4 si
    hay algo no contado: sin N+1.

    Si otro usuario captura o cierra entre una consulta y otra, la respuesta puede quedarse corta,
    pero nunca miente: un Medicamento ya listado como pendiente no se repite como no contado, y
    uno capturado después de leer los capturados no sale como no contado (la consulta de lo no
    contado excluye lo capturado en la base), aunque falte en esta respuesta. La siguiente
    petición lo corrige (como la decisión 4 de TK-07).

    Ejemplo, con el mock:
        renglones_del_conteo(conteo=conteo_2)
        # Aspirina Protect 58/58/0, Losartán (pendiente), Omeprazol 58/59/-1,
        # Paracetamol 80/80/0, Tempra (pendiente)
        # Cerrado sin contar Losartán ni Tempra: Losartán (no contado, 20 registradas) y Tempra
        # (no contado, 0)
    """
    capturados = [
        Renglon(
            medicamento=d.medicamento,
            cantidad_fisica=d.cantidad_fisica,
            cantidad_sistema=d.cantidad_sistema,
            diferencia=d.diferencia,
        )
        for d in DetalleConteo.objects.filter(conteo=conteo).select_related(
            "medicamento__presentacion"
        )
    ]
    en_proceso = Exists(
        ConteoFisico.objects.filter(pk=conteo.pk, estado=ConteoFisico.Estado.EN_PROCESO)
    )
    pendientes = [
        Renglon(medicamento=m)
        for m in Medicamento.objects.filter(en_proceso, existencias__entidad_id=conteo.entidad_id)
        .exclude(pk__in=[r.medicamento.pk for r in capturados])
        .select_related("presentacion")
    ]
    registrado = _registrado_al_cerrar(conteo=conteo, sin=[r.medicamento.pk for r in pendientes])
    no_contados = []
    if registrado:  # solo con el conteo CERRADO y algo sin contar: no hay consulta de más
        no_contados = [
            Renglon(medicamento=m, cantidad_sistema=registrado[m.pk], no_contado=True)
            for m in Medicamento.objects.filter(pk__in=registrado).select_related("presentacion")
        ]
    return sorted(capturados + pendientes + no_contados, key=_orden)
```

6. **Comprueba:**

```bash
dtest apps/conteos/tests/test_selectors.py -q -m "not lento"   # todo en verde
dtest apps/conteos/tests/test_selectors.py -q -m lento         # todo en verde, también el de la consulta 2d
dtest apps/conteos -q -m "not lento" --ignore=apps/conteos/tests/test_views_impresion.py
#   lo de TK-06 y TK-07 sigue en verde; test_views_impresion.py, en rojo hasta el paso 3
```

### Paso 2. Lo no contado en la pantalla (≈ 30 min)

1. **`app/apps/conteos/views.py`:**
   - Importa `hogar`: `from apps.entidades.selectors import hogar`.
   - En `ConteoMixin.fila`, lo no contado nunca lleva campo (si la instancia es vieja, `puede_capturar()` aún diría que sí):

```python
        if form is None and con_campo and not renglon.no_contado and self.puede_capturar():
```

   - `contexto_del_detalle` termina así (el encabezado de la hoja y, si hay algo no contado, su aclaración; solo con el conteo cerrado):

```python
        puede_capturar = self.puede_capturar()
        contexto = {
            "conteo": self.conteo,
            "cerrado": self.cerrado(),
            "filas": filas,
            "url_detalle": self.url_detalle(),
            "puede_capturar": puede_capturar,
            "form_agregar": AgregarMedicamentoForm(conteo=self.conteo) if puede_capturar else None,
        }
        if contexto["cerrado"]:  # la hoja impresa (TK-11, HU-05): su encabezado y su aclaración
            contexto["hogar"] = hogar()
            contexto["generado_en"] = timezone.now()
            contexto["con_no_contados"] = any(r.no_contado for r in renglones)
        return contexto
```

   - En `CierreConteoView.get_context_data`, capturado es lo que tiene lo contado:

```python
        capturados = [r for r in renglones if r.cantidad_fisica is not None]
```

2. **`_renglon.html`:** lo contado solo si hay cifra (lo no contado no tiene). Cambia la rama `{% elif not r.pendiente %}` por:

```django
        {% elif r.cantidad_fisica is not None %}
```

   y en el comentario de arriba, "lo contado, si ya se capturó" queda igual.

3. **`_resultado.html`:** una rama nueva antes de la del pendiente. Lo no contado no tiene diferencia, así que el bloque `{% if r.diferencia %}` (las acciones) no se dibuja:

```django
    {% if r.no_contado %}
      {# Conteo CERRADO: nadie lo contó (TK-11, HU-05). Lo registrado es el del cierre, no una foto: #}
      {# su texto se ve en todos los anchos, porque el encabezado de la columna no lo dice #}
      <span>Registradas al cerrar: <span data-test="registradas">{{ r.cantidad_sistema|dosis }}</span></span>
      <span class="badge text-bg-secondary text-wrap" data-test="no-contado">No se realizó el conteo</span>
    {% elif r.pendiente %}
```

   > "Registradas al cerrar" no lleva `.etiqueta`, que se oculta desde 768 px: el encabezado de la columna dice "Registradas y diferencia", y en el escritorio no se sabría que la cifra es la del cierre (revisión de `a7523cc`, m4). El e2e lo mira a 1280 y a 390 px.

4. **Comprueba:**

```bash
dtest apps/conteos -q -m "not lento" --ignore=apps/conteos/tests/test_views_impresion.py
#   todo en verde: TK-06, TK-07 y el selector nuevo. Los de test_views_impresion.py también miran
#   la hoja, así que siguen en rojo hasta el paso 3
```

### Paso 3. La hoja impresa y el botón (≈ 60 min)

1. **`app/templates/impresion/_firmas.html`:**

```django
{# Espacios para firmar (punto de integración 14). primera_firma: quien hizo el documento. Por #}
{# omisión, "Elaboró (nombre y firma)", la del reporte; el conteo pasa "Contó (nombre y firma)" #}
{# (TK-11) #}
<div class="firmas" data-test="firmas">
  <div class="firma">{{ primera_firma|default:"Elaboró (nombre y firma)" }}</div>
  <div class="firma">Dirección (nombre y firma)</div>
</div>
```

2. **`app/static/css/reporte.css`** (nuevo) y **`impresion.css`**. Quita de `impresion.css` el bloque de `.fila-entidad` (con su comentario) y cambia su primer comentario por "Hoja impresa (punto de integración 14): lo común al reporte mensual (TK-09) y al conteo (TK-11). Tamaño carta, en vertical. Solo la cargan las pantallas que se imprimen.":

```css
/* Hoja impresa del reporte mensual (TK-09): lo que solo usa el reporte. Lo común a las hojas
   está en impresion.css (punto de integración 14). */
@media print {
  /* El nombre de la Entidad no se queda solo al final de una hoja. */
  .tabla-impresa .fila-entidad {
    break-after: avoid;
  }
}
```

3. **`reportes/mensual.html`:** en `extra_head`, debajo de `impresion.css`:

```django
  <link rel="stylesheet" href="{% static 'css/reporte.css' %}">
```

4. **`conteos/_hoja.html`** (nuevo). Es la tabla del reporte con las columnas del conteo: el encabezado en `thead`, el aviso en `tfoot` y las firmas en el último renglón (punto 14). Si algo no se contó, un renglón del pie (`tfoot`, que se repite en cada hoja) aclara que esas registradas son las del cierre (revisiones de `a7523cc`, m5, y de `1c1e742`, menor 2):

```django
{% load conteos_extras inventario_extras %}
{# La hoja impresa del conteo cerrado (TK-11, HU-05; punto de integración 14). La pantalla es #}
{# una cuadrícula (ADR-0028): esta tabla solo se ve al imprimir. Una sola tabla, porque los #}
{# navegadores repiten su thead y su tfoot en cada hoja: el encabezado va en thead, el aviso en #}
{# tfoot y las firmas en el último renglón. Sin .badge ni color: la diferencia va con palabra #}
<table class="table table-sm align-middle tabla-impresa d-none d-print-table"
       data-test="hoja">
  <thead>
    <tr>
      <td colspan="4" data-test="encabezado-impreso">
        {% with numero=conteo.pk|stringformat:"d" %}
          {% include "impresion/_encabezado.html" with titulo="Conteo físico #"|add:numero subtitulo=conteo.entidad %}
        {% endwith %}
        <div>Período: {{ conteo|periodo }}</div>
        <div>Cerrado el {{ conteo.cerrado_en|fecha_hora_larga }}</div>
        <div data-test="conto">Contó: {{ conteo.usuario.get_full_name|default:conteo.usuario.username }}</div>
      </td>
    </tr>
    <tr>
      <th scope="col">Medicamento</th>
      <th scope="col" class="text-end">Registradas</th>
      <th scope="col" class="text-end">Contadas</th>
      <th scope="col" class="text-end">Diferencia</th>
    </tr>
  </thead>
  <tbody>
    {# La nota, una vez: puede ser larga y no se repite en cada hoja (decisión 7) #}
    {% if conteo.nota %}
      <tr>
        <td colspan="4" class="text-break" data-test="nota-impresa">Nota: {{ conteo.nota }}</td>
      </tr>
    {% endif %}
    {% for fila in filas %}
      {% with r=fila.renglon %}
        <tr data-test="renglon-impreso" data-medicamento="{{ r.medicamento.pk }}">
          <td class="text-break">{{ r.medicamento }} {{ r.medicamento.presentacion }}</td>
          <td class="text-end" data-test="registradas">{{ r.cantidad_sistema|dosis }}</td>
          {% if r.no_contado %}
            <td colspan="2" class="text-end" data-test="no-contado">No se realizó el conteo</td>
          {% else %}
            <td class="text-end" data-test="contadas">{{ r.cantidad_fisica|dosis }}</td>
            <td class="text-end" data-test="diferencia">{{ r.diferencia|con_signo }} · {{ r.diferencia|resultado }}</td>
          {% endif %}
        </tr>
      {% endwith %}
    {% endfor %}
    <tr>
      <td colspan="4">{% include "impresion/_firmas.html" with primera_firma="Contó (nombre y firma)" %}</td>
    </tr>
  </tbody>
  <tfoot>
    {# Lo contado trae la foto de cuando se contó; lo no contado, lo registrado al cerrar. En el #}
    {# pie, para que la aclaración salga en cada hoja, junto a lo que aclara #}
    {% if con_no_contados %}
      <tr>
        <td colspan="4" data-test="aclaracion-no-contado">
          En lo que no se contó, "Registradas" es lo registrado al cerrar el conteo.
        </td>
      </tr>
    {% endif %}
    <tr>
      <td colspan="4">{% include "impresion/_confidencial.html" %}</td>
    </tr>
  </tfoot>
</table>
```

   > `_encabezado.html` lee `hogar`, `generado_en` y `user` del contexto de la página (decisión 12 y pendiente 10). En una tabla oculta en la pantalla, los renglones no necesitan `d-print-table-row`, a diferencia del reporte, que muestra la misma tabla en el escritorio.

5. **`conteos/detalle.html`.** 4 cambios:
   - `{% load static conteos_extras %}` en lugar de `{% load conteos_extras %}`.
   - Después del bloque `title`, la hoja de estilos (para los 2 estados: decisión 6):

```django
{% block extra_head %}
  <link rel="stylesheet" href="{% static 'css/impresion.css' %}">
{% endblock %}
```

   - Todo lo que hay dentro de `{% block content %}` queda dentro de `<div class="d-print-none">`, y en `.acciones-conteo`, antes de "Cerrar conteo", el botón (mide 44 px por `.acciones-conteo .btn`):

```django
      {% if cerrado %}
        <button type="button" class="btn btn-primary" id="imprimir" data-imprimir>Imprimir</button>
      {% endif %}
```

   - Después de ese `<div>`, todavía dentro del bloque, la hoja o el aviso; y después del bloque, el *script*:

```django
  {# Lo único que se imprime: la hoja de un conteo cerrado, o el aviso de uno en proceso (HU-05). #}
  {# El aviso se ve solo en papel; la hoja de un conteo en proceso ni siquiera se dibuja #}
  {% if cerrado %}
    {% include "conteos/_hoja.html" %}
  {% else %}
    <p class="d-none d-print-block" data-test="no-se-imprime">Este conteo no está cerrado: no se puede imprimir.</p>
  {% endif %}
{% endblock %}
{% block scripts %}
  <script src="{% static 'js/impresion.js' %}" defer></script>
{% endblock %}
```

6. **Comprueba:**

```bash
dtest apps/conteos/tests/test_views_impresion.py -q    # todo en verde
e2e e2e/test_conteo_impreso.py e2e/test_reporte.py     # todo en verde
```

### Paso 4. Verde, verificación y documentos (≈ 40 min)

1. **El escenario 14 de la prueba de integración** (sección 3.4) ya está escrito: debe pasar sin tocar nada más.
2. **La sección 5** completa, con su resultado en el PR.
3. **La revisión a mano** (definición de terminado de HU-05), en Chromium por HTTPS (`make actualizar` antes, por los 2 archivos estáticos):
   1. Como `consulta.demo`, el conteo 1: "Imprimir" abre el diálogo; la vista previa es carta vertical, con la hoja del Scenario y sin el menú.
   2. Como `operador.demo`, el conteo 2 en proceso: sin botón; `Ctrl+P` muestra solo el aviso.
   3. Cierra el conteo 2 sin contar Losartán ni Tempra: la pantalla dice "No se realizó el conteo" con "Registradas al cerrar" 20 y 0, en el escritorio y a 390 px, y la hoja también, con la aclaración al pie.
   4. Imprime el conteo 1 desde el celular (o su emulación a 390 px) y desde Firefox.
   5. **Una hoja en papel, en blanco y negro:** las diferencias se leen sin color. Anota el resultado en el PR.
4. **Documentos, en el commit del ticket:** el avance de la ficha (readme, Ticket 11), el estado de `CLAUDE.md`, `integracion.md` (escenario 14), `pendientes.md` (quita la sección TK-11 y anota lo que quede) y el transcript.

---

## 3. Tests requeridos

Todos corren contra PostgreSQL real y como `app_user`. Cada *docstring* dice qué Scenario cubre y cuál es su rojo.

| Archivo | Capa | Tests | Rojo esperado |
|---|---|---|---|
| `apps/conteos/tests/test_selectors.py` | Servicio y base de datos | 3 cambian y se suman 6 (uno con 2 casos) | `AttributeError` o `TypeError` por `no_contado`, o la lista sin lo no contado |
| `apps/conteos/tests/test_views_impresion.py` (nuevo) | HTTP | 11 (12 casos: uno es para los 2 grupos) | Sin botón, hoja ni aviso; lo no contado no sale |
| `e2e/test_conteo_impreso.py` (nuevo) | Extremo a extremo | 7 (10 casos con los anchos) | Sin botón ni hoja: el PDF trae la pantalla |
| `apps/inventario/tests/test_integracion.py` | Integración | 1 (escenario 14) | Lo no contado no sale |

### 3.1 `apps/conteos/tests/test_selectors.py` (3 cambian, 6 nuevos)

Agrega al final del *docstring* del módulo:

```text
TK-11 (delta openspec/changes/tk-11-conteo-impreso/specs/conteos; HU-05): un conteo CERRADO
lista también lo que nadie contó (Renglon.no_contado), con lo registrado al cerrar: la suma de
los Movimientos de la Entidad hasta cerrado_en, incluido, sin lo capturado (que se excluye en la
misma consulta). Cambian 3 tests de TK-06, con su nombre y su Scenario, que siguen siendo
ciertos: test_un_conteo_cerrado_no_muestra_pendientes y
test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes esperan ahora también Losartán y
Tempra como no contados, y test_los_renglones_sin_n_mas_1 cuenta 3 consultas (y 4 cerrado). Los
"después del cierre" cierran el conteo 2 con ejecutar_sql el 15 de octubre de 2026 a las 19:00
(como cargar_mock.sql): no comparan con la hora del servicio, y solo suponen que hoy es
posterior a ese cierre. Rojo esperado (comprobado en una copia: 9 sin los lentos, y 1 lento):
AttributeError ('Renglon' object has no attribute 'no_contado', o el módulo sin
_registrado_al_cerrar) en los que lo leen, y AssertionError en los demás: la lista sin Losartán
ni Tempra, o 2 consultas en vez de 3. El EXPLAIN de la consulta 2d (lento) también falla.
test_los_renglones_de_un_conteo_cerrado (el conteo 1) no cambia y sigue en verde: María no
tenía otros Medicamentos al cerrar.
```

Debajo de `resumen`, la ayuda de los cierres:

```python
CIERRE_2 = "2026-10-15T19:00:00-06:00"  # después de su inicio (18:00) y del mock (5 de octubre)


def no_contados(renglones):
    """(nombre, registradas) de cada renglón no contado."""
    return [(r.medicamento.nombre_comercial, r.cantidad_sistema) for r in renglones if r.no_contado]


def cerrar_el_conteo_2(cerrado_en=CIERRE_2) -> ConteoFisico:
    """Cierra el conteo 2 en ese instante, como cargar_mock.sql (como app_owner), y lo relee."""
    ejecutar_sql(
        "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = %s WHERE id = 2",
        [cerrado_en],
        rol="app_owner",
    )
    return ConteoFisico.objects.get(pk=2)


def entrada_al_hogar(demo, nombre: str, cantidad: str):
    return inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.hogar,
        medicamento=demo.med[nombre],
        cantidad=Decimal(cantidad),
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar",
    )
```

> `resumen()` da `(nombre, contadas, registradas, diferencia)`. En un no contado sale `(nombre, None, registradas, None)`.

Los 3 que cambian (reemplázalos en su sitio):

```python
LOS_5_DEL_CONTEO_2_CERRADO = [
    ("Aspirina Protect", Decimal("58"), Decimal("58"), Decimal("0")),
    ("Losartán", None, Decimal("20"), None),  # no contado: lo registrado al cerrar
    ("Omeprazol", Decimal("58"), Decimal("59"), Decimal("-1")),
    ("Paracetamol", Decimal("80"), Decimal("80"), Decimal("0")),
    ("Tempra", None, Decimal("0"), None),  # no contado, agotado: también sale
]


def test_un_conteo_cerrado_no_muestra_pendientes(demo):
    # Scenario: Un conteo cerrado no muestra pendientes (TK-06, criterio 13)
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO  # control
    renglones = selectors.renglones_del_conteo(conteo=conteo)
    assert resumen(renglones) == LOS_5_DEL_CONTEO_2_CERRADO
    assert [r.no_contado for r in renglones] == [False, True, False, False, True]
    assert not any(r.pendiente for r in renglones)


def test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes(demo):
    # Scenario: Una instancia leída antes del cierre no muestra pendientes (revisión de TK-06,
    # menor 3)
    vieja = ConteoFisico.objects.get(pk=2)
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    # Control: la base lo tiene CERRADO y la instancia vieja no se enteró del cierre
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.CERRADO
    assert vieja.estado == ConteoFisico.Estado.EN_PROCESO
    assert vieja.cerrado_en is None
    renglones = selectors.renglones_del_conteo(conteo=vieja)
    assert resumen(renglones) == LOS_5_DEL_CONTEO_2_CERRADO
    assert not any(r.pendiente for r in renglones)


def test_los_renglones_sin_n_mas_1(demo, django_assert_num_queries):
    # Scenario: Los renglones sin N+1 (TK-06, pruebas)
    # EN_PROCESO: capturados, pendientes y lo registrado al cerrar (vacío): 3
    conteo = ConteoFisico.objects.get(pk=2)
    with django_assert_num_queries(3):
        renglones = selectors.renglones_del_conteo(conteo=conteo)
        presentaciones = [str(r.medicamento.presentacion) for r in renglones]
    assert len(presentaciones) == 5  # control: los 5 renglones, cada uno con su presentación
    assert all(presentaciones)
    # CERRADO, con 2 no contados (Carmen) y con 3 (el Hogar, con Ventolin): 4 en los 2. Son 2
    # conteos porque uno cerrado no se vuelve a cerrar (tg_conteo_cerrado)
    carmen = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    services.capturar_renglon(conteo=carmen, medicamento=demo.med["Eutirox"], cantidad_fisica=33)
    carmen = services.cerrar_conteo(conteo=carmen)
    entrada_al_hogar(demo, "Ventolin", "2")
    hogar = cerrar_el_conteo_2(Movimiento.objects.order_by("-fecha_hora").first().fecha_hora)
    for conteo, cuantos in ((carmen, 2), (hogar, 3)):
        with django_assert_num_queries(4):
            renglones = selectors.renglones_del_conteo(conteo=conteo)
            presentaciones = [str(r.medicamento.presentacion) for r in renglones]
        assert sum(r.no_contado for r in renglones) == cuantos  # control
        assert all(presentaciones)
```

Los 6 nuevos, al final del archivo:

```python
# ---------------------------------------------------------------------------------------------
# TK-11: lo que nadie contó, en un conteo cerrado
# ---------------------------------------------------------------------------------------------


def test_un_pendiente_no_es_un_no_contado(demo):
    # La captura a ciegas no cambia: con el conteo EN_PROCESO en la base no hay no contados, y un
    # pendiente sigue sin lo registrado, aunque la instancia diga CERRADO (la base manda)
    falsa = ConteoFisico.objects.get(pk=2)
    falsa.estado = ConteoFisico.Estado.CERRADO  # solo en memoria: no se guarda
    falsa.cerrado_en = timezone.now()
    renglones = selectors.renglones_del_conteo(conteo=falsa)
    assert no_contados(renglones) == []
    pendientes = [r for r in renglones if r.pendiente]
    assert [r.medicamento.nombre_comercial for r in pendientes] == ["Losartán", "Tempra"]
    assert all(r.cantidad_sistema is None for r in pendientes)
    assert ConteoFisico.objects.get(pk=2).estado == ConteoFisico.Estado.EN_PROCESO  # control


def test_lo_que_llega_despues_del_cierre_no_cuenta(demo):
    # Scenario: Lo que llega después del cierre no sale (HU-05)
    conteo = cerrar_el_conteo_2()
    entrada_al_hogar(demo, "Ventolin", "2")
    entrada_al_hogar(demo, "Losartán", "5")
    assert saldo(demo.hogar, demo.med["Losartán"]) == Decimal("25")  # control: sí entraron
    assert no_contados(selectors.renglones_del_conteo(conteo=conteo)) == [
        ("Losartán", Decimal("20")),
        ("Tempra", Decimal("0")),
    ]


@pytest.mark.parametrize(
    ("desfase", "sale"),
    [(timedelta(0), True), (timedelta(microseconds=-1), False)],
    ids=["en-el-instante", "un-microsegundo-antes"],
)
def test_el_instante_del_cierre(demo, desfase, sale):
    # Scenario: El instante del cierre (TK-11, decisión 3): fecha_hora <= cerrado_en
    entrada = entrada_al_hogar(demo, "Ventolin", "2")
    entrada.refresh_from_db(fields=["fecha_hora"])  # la pone la base (db_default)
    conteo = cerrar_el_conteo_2(entrada.fecha_hora + desfase)
    esperado = [("Losartán", Decimal("20")), ("Tempra", Decimal("0"))]
    if sale:
        esperado.append(("Ventolin", Decimal("2")))
    assert no_contados(selectors.renglones_del_conteo(conteo=conteo)) == esperado


def test_lo_que_llega_y_sale_por_transferencia(demo):
    # Scenario: Lo que llega y sale por transferencia (TK-11): Paracetamol de Carmen llegó por una
    # Transferencia del Hogar (+20) y salió por una Baja (−6); Exelon, por una Entrada y una Baja
    conteo = services.iniciar_conteo(usuario=demo.operador, entidad=demo.carmen, **OCTUBRE)
    services.capturar_renglon(conteo=conteo, medicamento=demo.med["Eutirox"], cantidad_fisica=33)
    conteo = services.cerrar_conteo(conteo=conteo)
    assert resumen(selectors.renglones_del_conteo(conteo=conteo)) == [
        ("Eutirox", Decimal("33"), Decimal("33"), Decimal("0")),
        ("Exelon", None, Decimal("3"), None),
        ("Paracetamol", None, Decimal("14"), None),
    ]


def test_lo_capturado_nunca_sale_como_no_contado(demo):
    # Scenario: Lo capturado nunca sale como no contado (TK-11; revisión de a7523cc, M2). La
    # consulta de lo no contado excluye lo capturado en la base, no con la lista que se leyó
    # antes: un renglón guardado entre la consulta de los capturados y la de lo no contado
    # (mientras otro usuario cierra) no sale como no contado. Se prueba sin esa lista (sin=[]),
    # llamando a la función privada a propósito: la carrera no se puede provocar desde fuera
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    registrado = selectors._registrado_al_cerrar(conteo=conteo, sin=[])
    nombres = {demo.med[n].pk: n for n in ("Losartán", "Tempra")}
    assert {nombres.get(pk, pk): cifra for pk, cifra in registrado.items()} == {
        "Losartán": Decimal("20"),
        "Tempra": Decimal("0"),
    }


@pytest.mark.lento
def test_lo_no_contado_usa_los_indices_de_la_entidad(demo):
    # Scenario: Lo no contado usa los índices de la Entidad (consulta 2d; TK-11). Como
    # test_historial_usa_los_indices_de_movimiento (TK-04): estadísticas al día (ANALYZE, como
    # app_owner, el dueño de la tabla), sin lectura secuencial y sin Index Scan. Sin esto último,
    # con 28 filas el planificador puede preferir ix_movimiento_med_fecha, que ya da el orden del
    # GROUP BY, y filtrar la Entidad (pasó en la copia de verificación). Sin Index Scan, con el
    # mock, el OR de origen y destino se resuelve con los 2 índices (BitmapOr), y lo contado se
    # excluye con un Anti Join sobre uq_detalle_conteo. Prueba que los índices sirven a la
    # consulta, no que el planificador los elija con un año de datos (pendientes.md, "Sin ticket")
    conteo = services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    with CaptureQueriesContext(connection) as consultas:
        selectors.renglones_del_conteo(conteo=conteo)
    sql = uno(c["sql"] for c in consultas.captured_queries if 'FROM "movimiento"' in c["sql"])
    ejecutar_sql("ANALYZE movimiento", rol="app_owner")
    ejecutar_sql("SET LOCAL enable_seqscan = off")
    ejecutar_sql("SET LOCAL enable_indexscan = off")
    with connection.cursor() as cursor:
        cursor.execute(f"EXPLAIN {sql}")
        plan = "\n".join(fila[0] for fila in cursor.fetchall())
    assert "ix_movimiento_origen_med_fecha" in plan, plan
    assert "ix_movimiento_dest_med_fecha" in plan, plan
    assert "Seq Scan on movimiento" not in plan, plan
```

Importaciones nuevas del archivo: `from django.utils import timezone` y `saldo` en la línea de `pruebas` (`from pruebas import ejecutar_sql, saldo`). Para el `EXPLAIN`, una ayuda `uno()` que exige un solo elemento:

```python
def uno(elementos):
    lista = list(elementos)
    assert len(lista) == 1, lista
    return lista[0]
```

`demo.carmen` y `demo.hogar` son `Entidad`, `demo.med[nombre]` un `Medicamento` y `demo.operador` un `Usuario` (*fixture* `demo` de `app/conftest.py`). Las cifras de Carmen salen del mock: Eutirox 30 − 27 + 30 = 33, Exelon 30 − 27 = 3 y Paracetamol 20 − 6 = 14 (Movimientos 9, 10, 12, 19, 20, 21 y 27). El archivo ya tiene ayudas `entrada()` y `baja()` para los tests de `movimientos_del_conteo` (piden una nota); `entrada_al_hogar()` es aparte para no cambiarlas.

### 3.2 `apps/conteos/tests/test_views_impresion.py` (nuevo)

Usa las ayudas de `test_views_conteo.py` en lugar de copiarlas (el pendiente de mover el *parser* a `pruebas.py` sigue en "Al tocar el archivo"). Importar su *fixture* `autouse` lo activa también aquí.

```python
"""El conteo impreso por HTTP (TK-11, HU-05): el botón, la hoja y lo que nadie contó.

Capa HTTP: URL + vista + plantilla con el cliente de pruebas de Django, sobre el dataset mock y
como app_user (operador y consulta de conftest.py). Usa las ayudas de test_views_conteo.py (el
árbol de html.parser, url_detalle, renglon y resultado) y su fixture todo_cuadra_al_terminar:
al terminar cada test, v_conciliacion_existencia queda vacía.

La hoja es <table data-test="hoja" class="... d-none d-print-table">, con el encabezado en thead
(data-test="encabezado-impreso"), un <tr data-test="renglon-impreso" data-medicamento="N"> por
renglón (registradas, contadas y diferencia, o no-contado) y las firmas y el aviso al final. Un
conteo en proceso no la trae: solo <p data-test="no-se-imprime" class="d-none d-print-block">.

Cubre los Scenarios del delta openspec/changes/tk-11-conteo-impreso/specs/conteos: "Imprimir un
conteo cerrado" (lo que se ve sin navegador), "Un conteo en proceso no se imprime", "Lo que nadie
contó se dice", "La hoja aclara lo registrado al cerrar", "Lo que llega después del cierre no
sale" (en la pantalla), "La hoja de un conteo cerrado sin N+1", "Un cierre a media petición",
"Lo registrado al cerrar sin permiso de ver Movimientos", "Las firmas del reporte siguen igual"
y "La hoja sin JavaScript ni estilos en línea".

Rojo esperado (comprobado en una copia: 11 fallan y 1 pasa): no hay botón ni hoja (uno_solo de
0 elementos), el aviso no existe, y lo no contado no sale en la pantalla.
Los 2 del cierre a media petición fallan porque lo no contado no sale (AttributeError de
no_contado o la lista sin Losartán).
test_las_firmas_del_reporte_siguen_igual falla solo porque falta reporte.css: su parte de
"Elaboró" es una regresión de la decisión 10, que ya pasa.
test_la_hoja_sin_javascript_ni_estilos_en_linea nace en verde: es la regresión de la CSP sobre
el conteo cerrado (sin hoja aún, mira la pantalla), y vigila que la hoja y el botón no la rompan.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.conteos import selectors, services, views
from apps.conteos.models import ConteoFisico
from apps.entidades.models import Entidad
from apps.inventario import services as inventario
from apps.inventario.models import Movimiento
from pruebas import ejecutar_sql, saldo

from .test_views_conteo import (  # noqa: F401  (todo_cuadra_al_terminar es un fixture autouse)
    HOGAR,
    MARIA,
    NOTA_CONTEO_1,
    arbol,
    buscar,
    clases,
    dato,
    renglon,
    renglones,
    resultado,
    texto_de,
    todo_cuadra_al_terminar,
    uno_solo,
    url_detalle,
    usuario_nuevo,
)

pytestmark = [pytest.mark.django_db, pytest.mark.http]

AVISO = "Este conteo no está cerrado: no se puede imprimir."
NO_CONTADO = "No se realizó el conteo"
FIRMA = "Contó (nombre y firma)"
ACLARACION = 'En lo que no se contó, "Registradas" es lo registrado al cerrar el conteo.'
CIERRE_2 = "2026-10-15T19:00:00-06:00"


def hoja(raiz) -> dict:
    return uno_solo(buscar(raiz, "table", data_test="hoja"))


def impresos(nodo) -> list[int]:
    """Los ids de Medicamento de los renglones de la hoja, en su orden."""
    return [
        int(tr["attrs"]["data-medicamento"])
        for tr in buscar(nodo, "tr", data_test="renglon-impreso")
    ]


def impreso(nodo, medicamento_id: int) -> dict:
    return uno_solo(
        buscar(nodo, "tr", data_test="renglon-impreso", data_medicamento=str(medicamento_id))
    )


def botones_imprimir(raiz) -> list[dict]:
    return [n for n in buscar(raiz, "button") if "data-imprimir" in n["attrs"]]


def cerrar_el_conteo_2(cerrado_en=CIERRE_2) -> None:
    ejecutar_sql(
        "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = %s WHERE id = 2",
        [cerrado_en],
        rol="app_owner",
    )


def entrada_al_hogar(demo, nombre: str, cantidad: str) -> None:
    inventario.registrar_entrada(
        usuario=demo.operador,
        destino=demo.hogar,
        medicamento=demo.med[nombre],
        cantidad=cantidad,
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar",
    )


@pytest.mark.parametrize("grupo", ["operador", "consulta"])
def test_imprimir_solo_en_un_conteo_cerrado(request, grupo):
    # Scenario: Imprimir un conteo cerrado (HU-05), el botón; Un conteo en proceso no se imprime.
    # Los 2 grupos (decisión 13): los fixtures operador y consulta de conteos/tests/conftest.py
    cliente = request.getfixturevalue(grupo)
    cerrado = arbol(cliente.get(url_detalle(1)))
    boton = uno_solo(botones_imprimir(cerrado))
    assert texto_de(boton) == "Imprimir" and boton["attrs"].get("type") == "button"
    en_proceso = arbol(cliente.get(url_detalle(2)))
    assert botones_imprimir(en_proceso) == []
    # Las 2 páginas cargan la hoja de estilos y el script de impresión (decisión 6)
    for raiz in (cerrado, en_proceso):
        scripts = [n["attrs"].get("src", "") for n in buscar(raiz, "script")]
        hojas_de_estilo = [n["attrs"].get("href", "") for n in buscar(raiz, "link")]
        assert any(s.endswith("js/impresion.js") for s in scripts), scripts
        assert any(h.endswith("css/impresion.css") for h in hojas_de_estilo), hojas_de_estilo


def test_la_hoja_del_conteo_1(consulta, demo):
    # Scenario: Imprimir un conteo cerrado (HU-05)
    respuesta = consulta.get(url_detalle(1))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    tabla = hoja(raiz)
    assert {"tabla-impresa", "d-none", "d-print-table"} <= clases(tabla)
    encabezado = texto_de(uno_solo(buscar(tabla, data_test="encabezado-impreso")))
    for esperado in (
        HOGAR,
        "Conteo físico #1",
        MARIA,
        "Período: del 1 al 30 de septiembre de 2026",
        "Cerrado el 30 de septiembre de 2026 a las 21:30",
        "Contó: Jorge Salinas Pérez",
        "por Laura Méndez Castro",  # quien imprime
    ):
        assert esperado in encabezado, (esperado, encabezado)
    assert dato(tabla, "nota-impresa") == f"Nota: {NOTA_CONTEO_1}"
    atorvastatina, metformina = demo.med["Atorvastatina"].pk, demo.med["Metformina"].pk
    assert impresos(tabla) == [atorvastatina, metformina]
    for medicamento_id, registradas, contadas, diferencia in (
        (atorvastatina, "1", "0", "−1 · Faltante"),
        (metformina, "2", "2", "0 · Cuadra"),
    ):
        tr = impreso(tabla, medicamento_id)
        assert dato(tr, "registradas") == registradas
        assert dato(tr, "contadas") == contadas
        assert dato(tr, "diferencia") == diferencia
        assert not [n for n in buscar(tr) if "badge" in clases(n)]  # sin color: la palabra basta
    firmas = dato(tabla, "firmas")
    assert FIRMA in firmas and "Dirección (nombre y firma)" in firmas
    assert "Elaboró" not in firmas
    # Scenario: La hoja aclara lo registrado al cerrar: nada sin contar, sin aclaración
    assert not buscar(tabla, data_test="aclaracion-no-contado")
    pie = uno_solo(buscar(tabla, "tfoot"))
    assert "Documento confidencial" in texto_de(pie)
    # La pantalla no se imprime, y la hoja no está dentro de ella
    pantalla = uno_solo(
        [
            n
            for n in buscar(raiz, "div")
            if "d-print-none" in clases(n) and buscar(n, "ul", id="renglones")
        ]
    )
    assert not buscar(pantalla, "table", data_test="hoja")
    assert not buscar(raiz, data_test="no-se-imprime")
    assert respuesta.context["hogar"] == Entidad.objects.get(tipo="HOGAR")
    assert respuesta.context["generado_en"] is not None


def test_un_conteo_en_proceso_no_trae_la_hoja(operador):
    # Scenario: Un conteo en proceso no se imprime (HU-05)
    respuesta = operador.get(url_detalle(2))
    assert respuesta.status_code == 200
    raiz = arbol(respuesta)
    assert buscar(raiz, "table", data_test="hoja") == []
    aviso = uno_solo(buscar(raiz, "p", data_test="no-se-imprime"))
    assert texto_de(aviso) == AVISO
    assert {"d-none", "d-print-block"} <= clases(aviso)
    html = respuesta.content.decode()
    for ausente in ("Generado el", FIRMA, "Documento confidencial"):
        assert ausente not in html, ausente
    assert "hogar" not in respuesta.context
    # Control: la pantalla sí está, dentro del <div> que no se imprime
    pantalla = [n for n in buscar(raiz, "div") if "d-print-none" in clases(n)]
    assert any(buscar(n, "ul", id="renglones") for n in pantalla)


def test_lo_que_nadie_conto_se_dice(operador, demo):
    # Scenario: Lo que nadie contó se dice (HU-05), en la pantalla y en la hoja
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    respuesta = operador.get(url_detalle(2))
    raiz = arbol(respuesta)
    ids = {
        nombre: demo.med[nombre].pk
        for nombre in ("Aspirina Protect", "Losartán", "Omeprazol", "Paracetamol", "Tempra")
    }
    assert renglones(raiz) == list(ids.values())  # por nombre, como siempre
    for nombre, registradas in (("Losartán", "20"), ("Tempra", "0")):
        nodo = resultado(raiz, ids[nombre])
        assert dato(nodo, "no-contado") == NO_CONTADO
        assert dato(nodo, "registradas") == registradas
        li = renglon(raiz, ids[nombre])
        for marca in ("pendiente", "contadas", "diferencia", "resolver"):
            assert not buscar(li, data_test=marca), (nombre, marca)
        assert not buscar(li, "input"), nombre
        assert "Registradas al cerrar" in texto_de(li)
        tr = impreso(hoja(raiz), ids[nombre])
        assert dato(tr, "registradas") == registradas
        assert dato(tr, "no-contado") == NO_CONTADO
        assert not buscar(tr, data_test="contadas")
    # Scenario: La hoja aclara lo registrado al cerrar (TK-11, decisión 8)
    # La hoja aclara que esa cifra es la del cierre, no una foto (revisión de a7523cc, m5), en el
    # pie, que se repite en cada hoja (revisión de 1c1e742, menor 2)
    pie = uno_solo(buscar(hoja(raiz), "tfoot"))
    assert dato(pie, "aclaracion-no-contado") == ACLARACION
    filas = {f.renglon.medicamento.nombre_comercial: f for f in respuesta.context["filas"]}
    for nombre in ("Losartán", "Tempra"):
        assert filas[nombre].renglon.no_contado
        assert filas[nombre].form is None and filas[nombre].url_resolver == ""


def test_lo_que_entra_despues_del_cierre_no_sale(operador, demo):
    # Scenario: Lo que llega después del cierre no sale (HU-05), en la pantalla y en la hoja
    cerrar_el_conteo_2()
    entrada_al_hogar(demo, "Ventolin", "2")
    entrada_al_hogar(demo, "Losartán", "5")
    assert saldo(demo.hogar, demo.med["Losartán"]) == 25  # control: sí entraron
    raiz = arbol(operador.get(url_detalle(2)))
    assert demo.med["Ventolin"].pk not in renglones(raiz)
    assert demo.med["Ventolin"].pk not in impresos(hoja(raiz))
    assert dato(resultado(raiz, demo.med["Losartán"].pk), "registradas") == "20"
    assert "Cerrado el 15 de octubre de 2026 a las 19:00" in texto_de(hoja(raiz))


def test_la_hoja_sin_n_mas_1(operador, demo):
    # Scenario: La hoja de un conteo cerrado sin N+1 (TK-11). Carmen: Eutirox contado, Exelon y
    # Paracetamol sin contar (3 renglones); el Hogar: 3 contados, Losartán, Tempra y Ventolin (6).
    # Los 2 tienen una diferencia (Eutirox 32 de 33; Omeprazol 58 de 59): sin ella, la vista se
    # ahorra la consulta de "Ya registrado" (movimientos_del_conteo), y la cuenta no compararía
    # lo mismo
    carmen = services.iniciar_conteo(
        usuario=demo.operador,
        entidad=Entidad.objects.get(pk=103),
        periodo_inicio=ConteoFisico.objects.get(pk=2).periodo_inicio,
        periodo_fin=ConteoFisico.objects.get(pk=2).periodo_fin,
    )
    services.capturar_renglon(conteo=carmen, medicamento=demo.med["Eutirox"], cantidad_fisica=32)
    services.cerrar_conteo(conteo=carmen)
    entrada_al_hogar(demo, "Ventolin", "2")
    ultimo = Movimiento.objects.order_by("-fecha_hora").first().fecha_hora
    cerrar_el_conteo_2(ultimo)  # Ventolin, en el instante del cierre: sale como no contado
    cuentas = []
    for pk, cuantos in ((carmen.pk, 3), (2, 6)):
        with CaptureQueriesContext(connection) as consultas:
            respuesta = operador.get(url_detalle(pk))
        assert len(impresos(hoja(arbol(respuesta)))) == cuantos  # control
        cuentas.append(len(consultas.captured_queries))
    assert cuentas[0] == cuentas[1], cuentas


@pytest.fixture
def cierre_a_media_peticion(monkeypatch):
    """Otro usuario cierra el conteo 2 después de que la vista lo leyó EN_PROCESO y antes de que
    lea sus renglones: la vista tiene una instancia vieja, que aún deja capturar, y los renglones
    ya traen lo no contado (la base manda). Depende a propósito de que la vista lea el conteo
    antes que sus renglones: si un día lo releyera, este fixture se ajusta con ella."""
    original = views.renglones_del_conteo

    def cerrar_y_leer(*, conteo):
        assert conteo.estado == ConteoFisico.Estado.EN_PROCESO  # control: la instancia vieja
        cerrar_el_conteo_2()
        return original(conteo=conteo)

    monkeypatch.setattr(views, "renglones_del_conteo", cerrar_y_leer)


def test_lo_no_contado_no_lleva_campo_aunque_la_vista_llegue_tarde(
    operador, demo, cierre_a_media_peticion
):
    # Scenario: Un cierre a media petición (TK-11; revisión de a7523cc, m2): ConteoMixin.fila
    raiz = arbol(operador.get(url_detalle(2)))
    for nombre in ("Losartán", "Tempra"):
        li = renglon(raiz, demo.med[nombre].pk)
        assert dato(li, "no-contado") == NO_CONTADO  # control: el cierre sí ocurrió a la mitad
        assert not buscar(li, "input"), nombre
    # Control: la vista aún cree que se puede capturar, y lo contado conserva su campo
    assert buscar(renglon(raiz, demo.med["Omeprazol"].pk), "input")


def test_la_confirmacion_del_cierre_no_cuenta_lo_no_contado(
    operador, demo, cierre_a_media_peticion
):
    # Scenario: Un cierre a media petición (TK-11; revisión de a7523cc, m2): capturado es lo que
    # tiene lo contado, no lo que no es pendiente
    respuesta = operador.get(reverse("conteos:cierre", args=[2]))
    assert respuesta.status_code == 200

    def nombres(clave):
        return [r.medicamento.nombre_comercial for r in respuesta.context[clave]]

    # Control: la carrera sí dejó lo no contado entre los renglones (sin TK-11 no existe, y el
    # test pasaría sin probar nada)
    cerrado = ConteoFisico.objects.get(pk=2)
    no_contados = [r for r in selectors.renglones_del_conteo(conteo=cerrado) if r.no_contado]
    assert [r.medicamento.nombre_comercial for r in no_contados] == ["Losartán", "Tempra"]

    assert nombres("capturados") == ["Aspirina Protect", "Omeprazol", "Paracetamol"]
    assert nombres("pendientes") == []
    assert nombres("con_diferencia") == ["Omeprazol"]


def test_lo_registrado_al_cerrar_sin_permiso_de_ver_movimientos(client, como_app_user):
    # Scenario: Lo registrado al cerrar sin permiso de ver Movimientos (TK-11, decisión 13): la
    # cifra se firma, así que se ve con solo view_conteofisico, aunque salga de los Movimientos
    demo = como_app_user
    services.cerrar_conteo(conteo=ConteoFisico.objects.get(pk=2))
    permiso = Permission.objects.get(
        content_type__app_label="conteos", codename="view_conteofisico"
    )
    usuario = usuario_nuevo("prueba.solo.conteos")
    usuario.user_permissions.add(permiso)
    usuario = get_user_model().objects.get(pk=usuario.pk)  # sin la caché de permisos
    assert not usuario.has_perm("inventario.view_movimiento")  # control
    client.force_login(usuario)
    raiz = arbol(client.get(url_detalle(2)))
    losartan = demo.med["Losartán"].pk
    assert dato(resultado(raiz, losartan), "registradas") == "20"
    assert dato(impreso(hoja(raiz), losartan), "registradas") == "20"
    assert uno_solo(botones_imprimir(raiz))
    assert not buscar(raiz, data_test="ver-movimientos")  # control: lo demás sigue oculto


def test_las_firmas_del_reporte_siguen_igual(consulta):
    # Scenario: Las firmas del reporte siguen igual (TK-11, decisión 10)
    # Regresión de la decisión 10: el reporte no pasa primera_firma, y sigue diciendo "Elaboró";
    # su hoja de estilos propia (decisión 11) se carga junto a la común
    respuesta = consulta.get(reverse("reportes:mensual") + "?anio=2026&mes=9")
    raiz = arbol(respuesta)
    firmas = dato(raiz, "firmas")
    assert "Elaboró (nombre y firma)" in firmas and FIRMA not in firmas
    hojas_de_estilo = [n["attrs"].get("href", "") for n in buscar(raiz, "link")]
    assert any(h.endswith("css/reporte.css") for h in hojas_de_estilo), hojas_de_estilo
    assert any(h.endswith("css/impresion.css") for h in hojas_de_estilo), hojas_de_estilo


def test_la_hoja_sin_javascript_ni_estilos_en_linea(consulta):
    # Scenario: La hoja sin JavaScript ni estilos en línea (TK-11)
    # Como test_sin_javascript_en_linea_y_con_labels de TK-07, que solo mira el conteo 2: aquí,
    # el conteo cerrado con su hoja y su botón (CSP, ADR-0002 y ADR-0029)
    raiz = arbol(consulta.get(url_detalle(1)))
    todos = list(buscar(raiz))
    for nodo in todos:
        if nodo["tag"] == "script":
            assert nodo["attrs"].get("src"), nodo["attrs"]
        assert nodo["tag"] != "style"
        assert "style" not in nodo["attrs"], (nodo["tag"], nodo["attrs"])
        assert not [a for a in nodo["attrs"] if a.startswith("on")], nodo["attrs"]
    ids = [n["attrs"]["id"] for n in todos if n["attrs"].get("id")]
    assert len(ids) == len(set(ids)), ids
```

> `buscar(nodo)` sin etiqueta da todos los nodos debajo de `nodo`, y `clases(n)` el conjunto de sus clases (los 2, de `test_views_conteo.py`). `demo.hogar` es una `Entidad` y `demo.med[...]`, un `Medicamento`.

### 3.3 `e2e/test_conteo_impreso.py` (nuevo)

```python
"""El conteo impreso en Chromium (TK-11, HU-05): el botón, la hoja del conteo cerrado, lo que
nadie contó y el aviso del conteo en proceso.

Extremo a extremo con Playwright, contra live_server y como app_user (e2e/conftest.py). Usa las
ayudas de test_conteos.py (pagina_operador, demo_e2e, abrir y entrar) y de test_reporte.py (el PDF
leído con pypdf, contar_impresiones y el ancho útil de la hoja). Lo que va en cada hoja no se ve
con emulate_media: se genera el PDF. Los renglones se comprueban en el DOM con emulate_media,
porque pypdf puede leer las celdas de una fila en otro orden.

Los "después del cierre" cierran el conteo 2 con ejecutar_sql el 15 de octubre de 2026 a las
19:00, como cargar_mock.sql: no comparan con la hora del servicio, y solo suponen que hoy es
posterior a ese cierre.

Rojo esperado: sin botón "Imprimir" ni hoja; el PDF del conteo 2 trae la pantalla (los
renglones y los botones) en lugar del aviso, y el del conteo 1 no tiene "Conteo físico #1".
"""

from datetime import date

import pytest
from playwright.sync_api import expect

from apps.catalogo.models import Medicamento
from apps.conteos import services as conteos
from apps.entidades.models import Entidad
from apps.inventario import services
from pruebas import ejecutar_sql

from .test_conteos import abrir, demo_e2e, entrar, pagina_operador  # noqa: F401
from .test_reporte import ANCHO_UTIL, CONFIDENCIAL, contar_impresiones, desborda, hojas, impresas

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True, serialized_rollback=True)]

AVISO = "Este conteo no está cerrado: no se puede imprimir."
NO_CONTADO = "No se realizó el conteo"
FIRMA = "Contó (nombre y firma)"
NOTA_1 = "Corte mensual de María. Falta 1 tableta de atorvastatina; se informó a la familia."
RENGLON = '[data-test="hoja"] [data-test="renglon-impreso"]'
CIERRE_2 = "2026-10-15T19:00:00-06:00"


@pytest.fixture
def pagina_consulta(page, live_server, datos_demo):
    """consulta.demo (Solo lectura), con la misma vigilancia de errores que pagina_operador."""
    errores = []

    def en_consola(mensaje):
        if "Content Security Policy" in mensaje.text:
            errores.append(mensaje.text)

    page.on("pageerror", lambda error: errores.append(str(error)))
    page.on("console", en_consola)
    entrar(page, live_server, "consulta.demo", "DemoLectura2026!")
    yield page
    assert errores == []


def hoja(pagina):
    return pagina.locator('[data-test="hoja"]')


def a_la_hoja(pagina):
    """La página como la ve la impresora: medios de impresión y el ancho útil de la carta. Al
    imprimir, el navegador acomoda la página a la hoja, también desde un celular (TK-09)."""
    pagina.emulate_media(media="print")
    pagina.set_viewport_size({"width": ANCHO_UTIL, "height": 1000})


def cerrar_el_conteo_2(cerrado_en=CIERRE_2):
    ejecutar_sql(
        "UPDATE conteo_fisico SET estado = 'CERRADO', cerrado_en = %s WHERE id = 2",
        [cerrado_en],
        rol="app_owner",
    )


def entrada(demo, entidad_id: int, nombre: str, cantidad: str):
    services.registrar_entrada(
        usuario=demo.operador,
        destino=Entidad.objects.get(pk=entidad_id),
        medicamento=Medicamento.objects.get(pk=demo.med[nombre]),
        cantidad=cantidad,
        origen_entrada="HOGAR",
        entregado_por="Compra del hogar",
    )


def test_imprimir_un_conteo_cerrado(pagina_consulta, live_server):
    # Scenario: Imprimir un conteo cerrado (HU-05): el botón abre el diálogo una vez
    pagina = pagina_consulta
    abrir(pagina, live_server, "/conteos/1/")
    contar_impresiones(pagina)
    pagina.get_by_role("button", name="Imprimir").click()
    assert impresas(pagina) == 1


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_la_hoja_del_conteo_1(pagina_consulta, live_server, demo_e2e, ancho):  # noqa: F811
    # Scenario: Imprimir un conteo cerrado (HU-05); La hoja desde el celular
    pagina = pagina_consulta
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, "/conteos/1/")
    # Control: en pantalla se ven la cuadrícula y el botón, y la hoja no
    expect(pagina.locator("#renglones")).to_be_visible()
    expect(hoja(pagina)).to_be_hidden()
    a_la_hoja(pagina)
    expect(hoja(pagina)).to_be_visible()
    for oculto in ("nav.navbar", "#renglones", "#imprimir"):
        expect(pagina.locator(oculto)).to_be_hidden()
    for nombre, registradas, contadas, diferencia in (
        ("Atorvastatina", "1", "0", "−1 · Faltante"),
        ("Metformina", "2", "2", "0 · Cuadra"),
    ):
        fila = hoja(pagina).locator(f'[data-medicamento="{demo_e2e.med[nombre]}"]')
        expect(fila.locator('[data-test="registradas"]')).to_have_text(registradas)
        expect(fila.locator('[data-test="contadas"]')).to_have_text(contadas)
        expect(fila.locator('[data-test="diferencia"]')).to_have_text(diferencia)
    assert desborda(pagina) <= 0
    # El PDF: una hoja carta con todo lo de HU-05 y nada de la pantalla
    textos = hojas(pagina)
    assert len(textos) == 1, textos
    texto = textos[0]
    for esperado in (
        Entidad.objects.get(tipo="HOGAR").nombre,
        "Conteo físico #1",
        "María Guadalupe Hernández López",
        "del 1 al 30 de septiembre de 2026",
        "30 de septiembre de 2026 a las 21:30",
        "Contó: Jorge Salinas Pérez",
        NOTA_1,
        "Faltante",
        "Cuadra",
        FIRMA,
        "Dirección (nombre y firma)",
        CONFIDENCIAL,
    ):
        assert esperado in texto, (esperado, texto)
    for ausente in ("Imprimir", "Volver a la lista", "Registradas al cerrar"):
        assert ausente not in texto, (ausente, texto)


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_lo_que_nadie_conto_se_dice(pagina_consulta, live_server, demo_e2e, ancho):  # noqa: F811
    # Scenario: Lo que nadie contó se dice (HU-05), con lo que llega después del cierre, en el
    # escritorio y en el celular (revisión de a7523cc, m4 y m9)
    cerrar_el_conteo_2()
    entrada(demo_e2e, demo_e2e.hogar, "Ventolin", "2")
    entrada(demo_e2e, demo_e2e.hogar, "Losartán", "5")
    pagina = pagina_consulta
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, "/conteos/2/")
    ventolin = demo_e2e.med["Ventolin"]
    # En la pantalla: "Registradas al cerrar" se lee en los 2 anchos, sin desplazamiento
    for nombre, registradas in (("Losartán", "20"), ("Tempra", "0")):
        renglon = pagina.locator(f"#renglon-{demo_e2e.med[nombre]}")
        expect(renglon.locator('[data-test="no-contado"]')).to_have_text(NO_CONTADO)
        expect(renglon.locator('[data-test="registradas"]')).to_have_text(registradas)
        expect(renglon.get_by_text("Registradas al cerrar")).to_be_visible()
    expect(pagina.locator(f"#renglon-{ventolin}")).to_have_count(0)
    assert desborda(pagina) <= 0
    # En la hoja
    a_la_hoja(pagina)
    for nombre, registradas in (("Losartán", "20"), ("Tempra", "0")):
        fila = hoja(pagina).locator(f'[data-medicamento="{demo_e2e.med[nombre]}"]')
        expect(fila.locator('[data-test="no-contado"]')).to_have_text(NO_CONTADO)
        expect(fila.locator('[data-test="registradas"]')).to_have_text(registradas)
    expect(hoja(pagina).locator(f'[data-medicamento="{ventolin}"]')).to_have_count(0)
    expect(hoja(pagina).locator('[data-test="aclaracion-no-contado"]')).to_be_visible()
    # Scenario: La hoja aclara lo registrado al cerrar (TK-11, decisión 8): va en el pie, una vez
    # en cada hoja, como el aviso de confidencialidad
    textos = hojas(pagina)
    assert [t.count("registrado al cerrar el conteo") for t in textos] == [1] * len(textos)
    texto = " ".join(textos)
    assert texto.count(NO_CONTADO) == 2, texto
    assert "Ventolin" not in texto
    assert "15 de octubre de 2026 a las 19:00" in texto


@pytest.mark.parametrize("ancho", [1280, 390], ids=["escritorio", "celular"])
def test_un_conteo_en_proceso_no_se_imprime(pagina_operador, live_server, ancho):  # noqa: F811
    # Scenario: Un conteo en proceso no se imprime (HU-05)
    pagina = pagina_operador
    pagina.set_viewport_size({"width": ancho, "height": 844})
    abrir(pagina, live_server, "/conteos/2/")
    expect(pagina.locator("#renglones")).to_be_visible()  # control: es el conteo 2
    expect(pagina.get_by_role("button", name="Imprimir")).to_have_count(0)
    expect(pagina.locator('[data-test="no-se-imprime"]')).to_be_hidden()
    # El PDF: una sola hoja, con el aviso y nada más
    assert hojas(pagina) == [AVISO]


def test_cada_hoja_lleva_el_encabezado_y_el_aviso(pagina_consulta, live_server):
    # Scenario: Cada hoja lleva el encabezado y el aviso (HU-05). Con 60 renglones (copias de los 2
    # del conteo 1) y quitando de uno en uno, el corte cae en todos los lugares: también donde las
    # firmas quedan solas en la última hoja
    pagina = pagina_consulta
    abrir(pagina, live_server, "/conteos/1/")
    pagina.evaluate(
        """(selector) => {
            const renglones = [...document.querySelectorAll(selector)];
            const firmas = document.querySelector('[data-test="hoja"] [data-test="firmas"]');
            const antes = firmas.closest("tr");
            for (let i = 0; i < 29; i += 1) {
                renglones.forEach((renglon) => antes.before(renglon.cloneNode(true)));
            }
        }""",
        RENGLON,
    )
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
        for marca in (
            "Conteo físico #1",
            "Contó: Jorge Salinas Pérez",
            "Registradas",
            CONFIDENCIAL,
        ):
            assert [t.count(marca) for t in textos] == [1] * len(textos), (marca, cuantos)
        assert [t.count(FIRMA) for t in textos] == [0] * (len(textos) - 1) + [1], cuantos
        firmas_solas += not any(m in textos[-1] for m in ("Atorvastatina", "Metformina"))
        if cuantos == total:
            assert len(textos) >= 2  # control
    assert firmas_solas, "ningún corte dejó las firmas solas: cambia el número de renglones"


def test_la_hoja_no_corta_columnas(pagina_consulta, live_server, demo_e2e):  # noqa: F811
    # Scenario: La hoja desde el celular, con cantidades de 8 cifras: un conteo de Carmen con
    # Eutirox registrado 99999033.25 y contado 0, y Exelon registrado 3 y contado 99999999.99
    entrada(demo_e2e, demo_e2e.carmen, "Eutirox", "99999000.25")
    conteo = conteos.iniciar_conteo(
        usuario=demo_e2e.operador,
        entidad=Entidad.objects.get(pk=demo_e2e.carmen),
        periodo_inicio=date(2026, 10, 1),
        periodo_fin=date(2026, 10, 31),
    )
    for nombre, contadas in (("Eutirox", "0"), ("Exelon", "99999999.99")):
        conteos.capturar_renglon(
            conteo=conteo,
            medicamento=Medicamento.objects.get(pk=demo_e2e.med[nombre]),
            cantidad_fisica=contadas,
        )
    conteos.cerrar_conteo(conteo=conteo)
    pagina = pagina_consulta
    pagina.set_viewport_size({"width": 390, "height": 844})
    abrir(pagina, live_server, f"/conteos/{conteo.pk}/")
    a_la_hoja(pagina)
    expect(hoja(pagina)).to_contain_text("99999033.25")
    expect(hoja(pagina)).to_contain_text("+99999996.99 · Sobrante")
    assert desborda(pagina) <= 0
    assert hoja(pagina).evaluate("t => t.scrollWidth - t.parentElement.clientWidth") <= 0


def test_el_texto_de_la_hoja(pagina_consulta, live_server):
    # Scenario: El tamaño del texto de la hoja (pendiente de TK-09): los renglones a 12 pt (16 px
    # de CSS) y nada por debajo de 10.5 pt (14 px)
    pagina = pagina_consulta
    abrir(pagina, live_server, "/conteos/1/")
    a_la_hoja(pagina)
    expect(hoja(pagina)).to_be_visible()
    tamanos = pagina.locator(f"{RENGLON} td").evaluate_all(
        "celdas => celdas.map((celda) => getComputedStyle(celda).fontSize)"
    )
    assert tamanos  # control: hay celdas que medir
    assert set(tamanos) == {"16px"}
    medidos = hoja(pagina).evaluate(
        """tabla => [...tabla.querySelectorAll("*")]
            .filter((e) => e.checkVisibility({ visibilityProperty: true }))
            .map((e) => ({
                texto: [...e.childNodes]
                    .filter((n) => n.nodeType === Node.TEXT_NODE)
                    .map((n) => n.textContent.trim().replace(/\\s+/g, " "))
                    .filter(Boolean)
                    .join(" "),
                px: parseFloat(getComputedStyle(e).fontSize),
            }))
            .filter((medido) => medido.texto)"""
    )
    textos = [m["texto"] for m in medidos]
    for esperado in ("Generado el", CONFIDENCIAL, FIRMA):  # control: lo chico sí se midió
        assert any(esperado in texto for texto in textos), textos
    chicos = sorted({(m["px"], m["texto"]) for m in medidos if m["px"] < 14})
    assert chicos == [], f"textos de menos de 14 px (10.5 pt): {chicos}"
```

> **`demo_e2e.carmen` y `demo_e2e.hogar` son ids** (`SimpleNamespace` de `test_conteos.py`), y `demo_e2e.med[nombre]`, el id del Medicamento: por eso `entrada()` busca los objetos.

### 3.4 `apps/inventario/tests/test_integracion.py` (escenario 14)

Agrega al final del *docstring* del módulo:

```text
TK-11, escenario 14 (test_el_conteo_cerrado_se_imprime_con_lo_que_nadie_conto): operador.demo
cierra el conteo 2 desde su pantalla sin contar Losartán ni Tempra (TK-07 → TK-06) y después
registra una entrada de 2 Ventolin al Hogar desde el formulario de TK-04 (→ TK-02). consulta.demo
abre el detalle: lo no contado (Losartán 20 y Tempra 0) sale en la pantalla y en la hoja con "No
se realizó el conteo", Ventolin no, aunque la pantalla de Existencias ya lo muestra, y
v_conciliacion_existencia queda vacía. Rojo esperado: la lista sin lo no contado (o
AttributeError de no_contado) solo en ese test; los 13 anteriores siguen en verde.
```

```python
def test_el_conteo_cerrado_se_imprime_con_lo_que_nadie_conto(cliente, demo):
    # Scenario: Del cierre a la hoja impresa (integración, escenario 14)
    from apps.conteos.models import ConteoFisico

    cliente.force_login(demo.operador)  # el fixture es consulta.demo; aquí se cierra y se registra
    hogar, ventolin = demo.hogar.pk, demo.med["Ventolin"]
    # El cierre, desde la pantalla, sin contar Losartán ni Tempra
    assert cliente.post(reverse("conteos:cierre", args=[2])).status_code == 302
    cerrado_en = ConteoFisico.objects.get(pk=2).cerrado_en
    assert cerrado_en is not None
    # Después del cierre, una entrada de 2 Ventolin al Hogar, desde el formulario de TK-04
    respuesta = cliente.post(
        reverse("inventario:entrada"),
        {
            "destino": hogar,
            "medicamento": ventolin.pk,
            "cantidad": "2",
            "origen_entrada": "HOGAR",
            "entregado_por": "Compra del hogar",
            "nota": "",
        },
    )
    assert respuesta.status_code == 302
    llegada = Movimiento.objects.filter(medicamento=ventolin).latest("id")
    assert llegada.fecha_hora > cerrado_en  # control: de verdad llegó después del cierre
    assert (hogar, "Ventolin", Decimal("2")) in pantalla(cliente, entidad=hogar)
    # consulta.demo abre el conteo cerrado: la pantalla y la hoja dicen lo que nadie contó
    cliente.force_login(Usuario.objects.get(username="consulta.demo"))
    detalle = cliente.get(reverse("conteos:detalle", args=[2]))
    assert detalle.status_code == 200
    filas = [
        (f.renglon.medicamento.nombre_comercial, f.renglon.cantidad_sistema, f.renglon.no_contado)
        for f in detalle.context["filas"]
    ]
    assert filas == [
        ("Aspirina Protect", Decimal("58"), False),
        ("Losartán", Decimal("20"), True),
        ("Omeprazol", Decimal("59"), False),
        ("Paracetamol", Decimal("80"), False),
        ("Tempra", Decimal("0"), True),
    ]
    contenido = detalle.content.decode()
    assert contenido.count("No se realizó el conteo") == 4  # 2 en la pantalla y 2 en la hoja
    assert "Ventolin" not in contenido
    assert "data-imprimir" in contenido
```

> Cambia también la primera línea del *docstring*: "Integración de TK-01 a TK-11.". El archivo ya importa `Usuario`, `Movimiento`, `Decimal` y `reverse`, y tiene `pantalla()`, que da `(entidad_id, nombre, saldo)`. `ConteoFisico` se importa dentro del test, como en los escenarios 8 y 9. `todo_cuadra_al_terminar` (*autouse*) exige `v_conciliacion_existencia` vacía al terminar.

Y en `docs/tickets/integracion.md`, después de la ampliación de TK-09:

```markdown
> **Ampliación de TK-11 (del cierre a la hoja impresa):** el conteo impreso agregó el escenario 14 (readme, sección 6, prueba de integración), `test_el_conteo_cerrado_se_imprime_con_lo_que_nadie_conto`. `operador.demo` cierra el conteo 2 desde su pantalla sin contar Losartán ni Tempra, y después registra en el formulario una entrada de 2 Ventolin al Hogar. `consulta.demo` abre el conteo: Losartán (20) y Tempra (0) dicen "No se realizó el conteo" en la pantalla y en la hoja, Ventolin no sale, y `v_conciliacion_existencia` queda vacía. El código está en la [guía de TK-11](TK-11-conteo-impreso.md), sección 3.4.
```

En su sección 3, cambia "los 13 escenarios en PASSED (…)" por "los 14 escenarios en PASSED (… y 1 de TK-11)".

### 3.5 Comprobado rompiendo el código a propósito

Con todo en verde, rompe cada cosa, mira fallar al menos un test y deshazlo:

| Rotura | Debe fallar |
|---|---|
| `fecha_hora__lte` por `fecha_hora__lt` | `test_el_instante_del_cierre[en-el-instante]` |
| Lo no contado sacado de `existencias__entidad_id` en lugar de los Movimientos | `test_lo_que_llega_despues_del_cierre_no_cuenta` y su test de vista |
| `cierre` leído de `conteo.cerrado_en` en lugar de la subconsulta | `test_una_instancia_leida_antes_del_cierre_no_muestra_pendientes` |
| `default=-F("cantidad")` por `default=F("cantidad")` | `test_un_conteo_cerrado_no_muestra_pendientes` (Losartán daría 40) |
| `pendiente` sin `and not self.no_contado` | `test_un_conteo_cerrado_no_muestra_pendientes` (`any(r.pendiente)`) |
| Sin `d-print-none` en el `<div>` de la pantalla | `test_un_conteo_en_proceso_no_se_imprime` (el PDF trae la pantalla) |
| La hoja incluida también en un conteo en proceso | `test_un_conteo_en_proceso_no_trae_la_hoja` |
| `primera_firma` sin `default` | `test_las_firmas_del_reporte_siguen_igual` |
| La firma de las firmas fuera de la tabla | `test_cada_hoja_lleva_el_encabezado_y_el_aviso` |
| La diferencia con `<span class="badge">` | `test_la_hoja_del_conteo_1` |
| Lo capturado excluido con la lista leída antes (sin `~Exists(contado)` y `sin` con los capturados) | `test_lo_capturado_nunca_sale_como_no_contado` |
| `ConteoMixin.fila` sin `not renglon.no_contado` | `test_lo_no_contado_no_lleva_campo_aunque_la_vista_llegue_tarde` |
| `capturados` como `not r.pendiente` en `CierreConteoView` | `test_la_confirmacion_del_cierre_no_cuenta_lo_no_contado` |

Anota en el PR cuáles hiciste y qué falló. En la copia de verificación fallaron las 13, cada una en su test (la primera, solo en el caso `en-el-instante`; las 3 últimas, agregadas tras la revisión de `a7523cc`, solo en el suyo).

---

## 4. Criterios de calidad

- **Solo lee:** ninguna escritura nueva. `git status --short` no muestra `services.py` ni las migraciones.
- **La captura a ciegas intacta:** con el conteo `EN_PROCESO`, lo registrado nunca llega a la plantilla (test de la sección 3.1 y los de TK-07 sin cambios).
- **Sin N+1:** 3 consultas en proceso y 4 cerrado con algo no contado, sin importar cuántos renglones haya.
- **Sin JavaScript ni estilos en línea** (CSP). `impresion.js` no cambia.
- **Ninguna cantidad de un conteo cerrado se oculta** (decisión del usuario, 3 de diciembre de 2026): ni en la pantalla ni en la hoja.
- **Cobertura:** 100 % de ramas en `conteos/selectors.py` y ≥ 95 % en `conteos/views.py`.
- **Formato:** `ruff` y `djLint` (el *hook* los corre al guardar). Los nombres de los tests, en español, y cada uno con su Scenario.
- **Los tests de TK-06, TK-07 y TK-09 que no están en la sección 3.1 no cambian.**

## 5. Verificación: comandos y resultado esperado

```bash
# 1. Calidad del código (lo mismo que el job lint del CI)
python scripts/verificar.py                                          # 0 errores

# 2. Todos los tests sin los e2e, y los lentos de conteos
dtest -q -m "not e2e"                                                # todo en verde
dtest apps/conteos -q -m lento                                       # todo en verde, también la consulta 2d

# 3. Cobertura del ticket y la del CI
dtest apps/conteos -q -m "not lento" --cov=apps/conteos --cov-branch --cov-report=term-missing
#   selectors.py 100 %; views.py ≥ 95 %
make test-ci                                                         # ≥ 80 % en apps/

# 4. Los e2e, con la fuente del CI (sección 0.2)
make e2e                                                             # todo en verde

# 5. Solo lee, y nada en línea
git status --short -- app/apps/conteos/services.py app/apps/conteos/migrations   # (vacío: sin cambios ni migraciones nuevas)
git grep -n "style=\|onclick\|<script>" -- app/apps/conteos/templates app/templates/impresion
# (sin resultados)

# 6. Django, migraciones y specs
dj check                                                             # System check identified no issues
dj makemigrations --check --dry-run                                  # No changes detected
openspec validate tk-11-conteo-impreso --strict                      # valid

# 7. La prueba de integración
dtest apps/inventario/tests/test_integracion.py -v                   # los 14 escenarios en PASSED
```

## 6. Lista para el *pull request*

- [ ] Criterios de aceptación de la ficha (readme, Ticket 11), cada uno con su test.
- [ ] El rojo de la sección 2, paso 0, y el verde, con su número.
- [ ] Las roturas de la sección 3.5 que hiciste.
- [ ] La salida de los `lento` de `conteos` (el CI del PR no los corre).
- [ ] La revisión a mano del paso 4, con la hoja en papel en blanco y negro.
- [x] El criterio de la decisión 2 y los 3 puntos, confirmados por el usuario (4 de diciembre de 2026).
- [ ] El aviso de los puntos 12 y 14 a los tickets que los consumen (V2: la API de conteos usará `renglones_del_conteo`).
- [ ] El cambio de OpenSpec `tk-11-conteo-impreso` verificado y archivado.

## 7. Si te bloqueas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `test_el_instante_del_cierre[en-el-instante]` falla | La base guarda `fecha_hora` y `cerrado_en` con otra precisión, o `refresh_from_db` no leyó la hora | Imprime `entrada.fecha_hora` y el `cerrado_en` guardado; los 2 son `timestamptz` con microsegundos |
| Losartán sale con 40 o −20 | El signo del `Case` | Lo que llega (`entidad_destino_id = entidad`) suma; lo demás resta |
| Lo no contado sale también en el conteo en proceso | La subconsulta no filtra `estado = CERRADO`, o se leyó `conteo.cerrado_en` | Sección 2, paso 1, punto 4 |
| El conteo 1 muestra algo no contado | Falta excluir lo capturado en la consulta | `~Exists(contado)` en `_registrado_al_cerrar`; `sin` lleva solo los pendientes |
| `test_consultar_un_conteo_cerrado` de TK-07 falla con `uno_solo` | La hoja usa `data-test="nota"` o `"renglon"` | `nota-impresa` y `renglon-impreso` |
| La hoja sale en blanco | La tabla quedó dentro del `<div class="d-print-none">`, o le falta `d-print-table` | Sección 2, paso 3, punto 5 |
| El PDF del conteo en proceso trae el menú | La página no cargó `impresion.css` | `extra_head` en los 2 estados |
| `pypdf` no encuentra "−1 · Faltante" | Lee el signo o el orden de las celdas de otro modo | El PDF solo busca "Faltante" y "Cuadra"; la cifra se comprueba en el DOM |
| `test_cada_hoja_...` no llega a 2 hojas con 60 renglones | La fuente del contenedor no es la del CI | Instala DejaVu (sección 0.2); si aún así cabe en una, sube el número de copias |
| El EXPLAIN usa `ix_movimiento_med_fecha` en lugar de los 2 de Entidad | Sin `ANALYZE` o con *Index Scan*, el planificador puede preferir el índice que ya da el orden del `GROUP BY` (pasó en la copia de verificación, en una de varias corridas) | El test ya hace `ANALYZE movimiento` y apaga `enable_seqscan` y `enable_indexscan`, como `test_historial_usa_los_indices_de_movimiento` (TK-04). Si aun así falla, guarda el plan en el PR |
| El escenario 14 falla en "llegó después del cierre" | El reloj de la máquina virtual de Docker saltó (`pendientes.md`, "Al tocar el archivo") | Sincroniza el reloj y repítelo; guarda la traza |
