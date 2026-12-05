# 05 - Historias de usuario (sesión con Claude)

> Transcripción de la sesión de definición de las historias de usuario con Claude, que actúa como Product Owner experimentado.

---

## Prompt 1 — Usuario

Trabajemos con las historias de usuario. Como Product Owner experimentado, crea historias de usuario, limitándote a las 3 más críticas o importantes para lograr el MVP y el máximo impacto en el proyecto. Toma en cuenta lo que hemos documentado, con especial foco en los requisitos funcionales:

- Creación de valor inmediata.
- Viabilidad técnica para el MVP en 6 semanas.
- ROI desde el primer día.

Enfócate en las funcionalidades más importantes para lograr un MVP efectivo.

---

## Respuesta 1 — Claude

Escribí la sección 5 del `readme.md` con las 3 historias que resuelven el problema central del hogar: **cuánto medicamento hay, de quién es y si coincide con el anaquel**.

| # | Historia | Prioridad | Puntos |
|---|---|---|---|
| HU-01 | Registrar entradas, transferencias y bajas por entidad | Must | 8 |
| HU-02 | Consultar existencias por residente, medicamento o principio activo | Must | 5 |
| HU-03 | Conteo físico comparado contra lo registrado | Must | 8 |

**Cómo las elegí:**
- **Valor inmediato:** HU-01 y HU-02 sirven desde el primer día. El hogar carga sus existencias actuales como entradas y ya puede consultarlas.
- **ROI:** HU-03 detecta faltantes y mermas en el primer corte, contra un registro confiable en lugar de una libreta.
- **Viabilidad en 6 semanas:** las 3 historias suman 21 puntos y se apoyan en el modelo de datos y en los 3 endpoints ya diseñados. Incluí un plan semana por semana.
- **Fuera de las 3:** login, catálogo y residentes quedan como **habilitadores** (necesarios, pero sin valor por sí solos). El reporte mensual queda como el siguiente del backlog (*Should*) y las pautas como *Could*.

**Cada historia incluye:**
- El enunciado *Como / quiero / para*, prioridad, estimación, dependencias y módulo de Django.
- Reglas de negocio tomadas de las secciones 1.2 y 3.
- Criterios de aceptación en Gherkin con datos reales del dataset mock (sección 3.4), así los escenarios sirven directamente como tests.
- Requisitos no funcionales y una definición de terminado ligada a los tests de la sección 2.6 y a los casos de la sección 4.6.

**Decisiones a validar:**
1. **El reporte mensual no está entre las 3.** Es lo que pide la dirección, pero se calcula sobre los movimientos de HU-01 y ya tiene su endpoint diseñado. Lo planeé para la semana 6.
2. **El conteo no ajusta existencias.** Cada diferencia se resuelve con un movimiento de HU-01 desde el mismo renglón, para que quede la razón en el historial (como define la sección 3).
3. **Los habilitadores se operan desde `/admin/` en la semana 1.** Si prefieres pantallas propias para el catálogo y los residentes, hay que sumar unos 5 puntos al plan.

---

## Prompt 2 — Usuario

Contestando a las preguntas que hiciste:

1. **El reporte mensual:** de acuerdo. En una iteración posterior vamos a definir la historia de los reportes.
2. **Login, catálogo de medicamentos y residentes son "habilitadores":** me parece bien. Documenta qué es el `/admin/` de Django, por qué lo estamos usando en lugar de crear nuestras propias pantallas (por el momento) y cuáles son las ventajas para un desarrollo rápido.
3. **El conteo no ajusta existencias, tal como define la sección 3:** de acuerdo. Documenta la mecánica de esta función, si no lo está ya.

---

## Respuesta 2 — Claude

Hice los 3 cambios en la sección 5 del `readme.md`:

1. **Reporte mensual:** quedó como el siguiente del backlog. Su historia se definirá en una iteración posterior, y el endpoint `GET /reportes/mensual` ya está diseñado.
2. **Nueva subsección "Habilitadores en el panel `/admin/` de Django":**
   - Qué es el panel (`django.contrib.admin`) y que ya se usaba para los usuarios.
   - Por qué se usa por ahora: el catálogo y los residentes cambian poco, y la semana que costarían las pantallas propias rinde más en HU-01 a HU-03. Las pantallas propias quedan para la V2.
   - Tabla de qué se hace en el panel y quién lo hace.
   - Ventajas para un desarrollo rápido: poco código, validaciones y permisos ya resueltos, búsqueda y filtros incluidos, historial de cambios, mantenido por Django y desechable sin costo.
   - Controles para que el panel respete las reglas: sin borrado (solo baja lógica), y movimientos, existencias y conteos fuera del panel.
   - Limitaciones aceptadas: interfaz genérica y menos cómoda en el celular.
3. **Mecánica del conteo en HU-03.** La sección 3 solo decía en una línea que el conteo no ajusta existencias, y no explicaba para qué sirve el período. Agregué:
   - Un diagrama de estados (`EN_PROCESO` → `CERRADO`).
   - Los 5 pasos: iniciar, capturar (foto del saldo y diferencia), revisar las diferencias con los movimientos del período, resolver con un movimiento de HU-01 desde el renglón y cerrar.
   - Por qué no ajusta solo.
   - Un ejemplo con el omeprazol del mock.
   - 2 escenarios más en los criterios de aceptación.

   En la sección 3.2 agregué una referencia a esta mecánica.

**Decisiones a validar:**
1. **Para entrar al panel**, los usuarios de los 2 grupos necesitan `is_staff = True`. Solo el Administrador ve usuarios y grupos.
2. **Una diferencia se resuelve desde el renglón** con el formulario de HU-01 ya llenado. La nota del movimiento indica el conteo de origen, así que no hace falta una columna nueva en el modelo de datos.
3. **Cerrar el conteo no exige que todas las diferencias estén resueltas:** el conteo es la evidencia de lo que se encontró y los movimientos, de cómo se resolvió.

---

## Prompt 3 — Usuario

Creemos las épicas bajo la sección 5 del `readme.md`, para que guíen y aglutinen el trabajo y las historias de usuario con sus tickets. Esta es mi propuesta:

- **Épica 1: Gestión de catálogos, entidades y usuarios (configuración base).** Agrupa la configuración inicial y el mantenimiento de los elementos estructurales que dan soporte al sistema (medicamentos, residentes, el Hogar y el control de accesos). Elementos y habilitadores agrupados:
  - Catálogo de medicamentos (alta, baja lógica y modificación de nombre comercial, principio activo, tipo, presentación y concentración).
  - Gestión de entidades (alta, cambio y control de estado de los residentes —activo, egresado, fallecido— y la entidad propia del Hogar).
  - Gestión de usuarios y niveles de acceso globales (asignación de roles de *Solo lectura* o *Lectura y escritura*, administrados desde el panel de Django).
- **Épica 2: Control y registro de movimientos de inventario.** Engloba las operaciones transaccionales diarias que modifican las existencias físicas y garantizan la trazabilidad por entidad. Historias agrupadas: HU-01, registrar entradas (indicando quién entregó y el origen), transferencias entre entidades y bajas por motivo (consumo, caducidad, merma, rotura, devolución, defunción o egreso).
- **Épica 3: Consulta y filtrado de existencias.** Se enfoca en la visibilidad rápida y eficiente del inventario disponible para la toma de decisiones operativa. Historias agrupadas: HU-02, consultar existencias combinando filtros por residente, nombre comercial o principio activo (con búsqueda optimizada sin acentos).
- **Épica 4: Auditoría, conteos físicos y reportes gerenciales.** Agrupa los procesos de control periódico, conciliación entre lo físico y el sistema, y la generación de reportes para la dirección. Historias agrupadas: HU-03, conteo físico a demanda por entidad y rango de fechas, comparando existencias físicas contra el registro y resaltando diferencias; y el reporte mensual de movimientos y existencias para la dirección.
- **Épica 5: Gestión de pautas y prescripciones médicas.** Comprende el registro de la medicación prescrita a los residentes desde un enfoque informativo. Elementos agrupados: pauta del residente (registro de dosis, frecuencia, indicaciones y vigencia de cada medicamento por residente, clasificado en el MVP como alcance *Could*).

---

## Respuesta 3 — Claude

Agregué el apartado **Épicas** a la sección 5, después de la tabla de historias y antes de los habilitadores. Tiene una tabla resumen y una ficha por épica con su objetivo, qué incluye, sus tickets y cuándo se da por terminada.

| Épica | Historias y habilitadores | Tickets | Puntos |
|---|---|---|---|
| EP-01 · Configuración base: catálogo, entidades y usuarios | Habilitadores en `/admin/` | HB-01 a HB-06, HB-08 y HB-09 | 21 |
| EP-02 · Registro de movimientos de inventario | HU-01 | TK-01, TK-02 y TK-04 | 13 |
| EP-03 · Consulta y filtrado de existencias | HU-02 | TK-03 y TK-05 | 5 |
| EP-04 · Conteos físicos y reportes para la dirección | HU-03 y reporte mensual (por definir) | TK-06 y TK-07 | 8 + reporte |
| EP-05 · Pautas de los residentes | Pantallas de pautas (por definir) | HB-07 (esquema) | 2 + pantallas |

Los 49 puntos de la sección 6 quedan repartidos entre las 5 épicas, sin sobrantes.

**Cambios respecto de tu propuesta:**
1. **EP-05 se llama "Pautas de los residentes":** el vocabulario del proyecto prohíbe "receta" y "prescripción"; el término es "pauta".
2. **EP-04 no lleva "Auditoría":** la "bitácora de auditoría completa" está fuera de alcance (sección 1.2), y el nombre podía prometerla. Lo que hace la épica es conteo y conciliación.
3. **"Roles" se dice "grupos"**, como en el resto del diseño.
4. **La base técnica (HB-01 a HB-04) quedó en EP-01**, como parte de la configuración base. HB-07 quedó en EP-05.
5. **TK-01 quedó en EP-02**, aunque también es la base de EP-03 y EP-04, porque HU-01 es su primer consumidor.

**Otros cambios:**
- Cada historia tiene una fila nueva **Épica** en su tabla de campos.
- Corregí 2 números de funcionalidad que no coincidían con la sección 1.2: el reporte mensual es la funcionalidad 6 (no la 7), y la búsqueda en el catálogo de HU-02 es la 1 (no la 2).

---

## Prompt 4 — Usuario

Trabajemos con las historias de usuario. Como Product Owner experimentado, crea las historias de usuario para la EP-04 "Conteos fisicos y reportes para la direccion", HU-03 "Conteo fisico contra lo registrado", y una nueva HU-04? para cubrir el reporte mensual, que viene relacionada al requerimiento funcional 6, si ves alguna otra HU proponla antes de escribir.

Toma en cuenta lo que hemos documentado, la arquitectura, el stack, y los tickets implementados (codigo existente).

---

## Respuesta 4 — Claude

Antes de escribir te dejo la propuesta, porque hay 2 historias candidatas más y 5 decisiones que te tocan a ti como dueño del producto.

**1. HU-03 (ya existe): propongo completarla.** Coincide con el esquema que ya existe en `conteos` (`ConteoFisico`, `DetalleConteo` con `diferencia` generada y los *triggers* de cierre), pero tiene reglas sin escenario. Mantengo sus 8 puntos y agrego estos escenarios:
- Iniciar un conteo de Carmen.
- Agregar un medicamento que no está registrado.
- Recapturar un renglón.
- Cantidad inválida (se aceptan 0.5 dosis).
- Período inválido.
- Lista de conteos.
- Contar a un residente egresado.
- Un solo conteo `EN_PROCESO` por entidad (decisión a).

**2. HU-04 · Reporte mensual (nueva), *Should*, 5 puntos: TK-08 (2) + TK-09 (3).**
- **Período:** un mes calendario en la hora de la Ciudad de México.
- **Cálculo:** cumple el invariante del contrato, muestra las bajas por motivo, presenta las correcciones como están en el historial y nunca suma dosis de medicamentos distintos.
- **Entidades:** todas las que tuvieron saldo o movimientos en el mes, con el Hogar primero.
- **Permiso:** `inventario.view_movimiento`, que los 2 grupos ya tienen.
- **Impresión:** la que ya quedó en EP-04.
- **Escenarios:** usan septiembre y octubre de 2026 del mock.
- **Rendimiento:** menos de 1 segundo con un año de datos, usando `brin_movimiento_fecha`.

**3. Otras historias:**
- **HU-05 · Imprimir un conteo cerrado** (*Could*, 2 puntos): la recomiendo.
- **`GET /medicamentos`:** no tenía dónde vivir; recomiendo pasarlo a HU-02 como TK-10 (1 punto).
- **Corte general de todas las entidades** y **alertas:** no las recomiendo (V2 y fuera de alcance).

**4. Decisiones:**
- **a.** ¿Un solo conteo `EN_PROCESO` por entidad, con el código `CONTEO_EN_PROCESO`?
- **b.** ¿Un mes futuro responde `400 VALOR_FUERA_DE_RANGO`?
- **c.** ¿Los conteos quedan fuera del reporte en el MVP?
- **d.** ¿Incluyo HU-05?
- **e.** ¿Paso `GET /medicamentos` a HU-02 como TK-10?

---

## Prompt 5 — Usuario

Pregunta antes de aceptar cuantos puntos son incluyendo HU-05 y sin incluir?

---

## Respuesta 5 — Claude

Con todo lo que recomiendo, el MVP queda en **60 puntos sin HU-05 y 62 con HU-05** (hoy son 54):

| Concepto | Sin HU-05 | Con HU-05 |
|---|---|---|
| MVP actual | 54 | 54 |
| HU-04 (TK-08: 2 + TK-09: 3) | +5 | +5 |
| TK-10, `GET /medicamentos` | +1 | +1 |
| HU-05 | — | +2 |
| **Total** | **60** | **62** |

EP-03 pasa de 5 a 6 puntos, y EP-04 de 8 a 13 (15 con HU-05). Si `GET /medicamentos` se queda fuera de la cuenta, el total baja a 59 (61 con HU-05). En el plan de 6 semanas, el ritmo pasa de unos 9 a unos 10 puntos por semana. Los puntos nuevos son *Should* y *Could*, así que son lo primero que se recorta si algo se retrasa.

---

## Prompt 6 — Usuario

Estamos generando alrededor de 1.5 tickets por dia, cuantos puntos hariamos tomando toda la semana desde hoy hasta el 5 de Dic?

---

## Respuesta 6 — Claude

Hasta el 5 de diciembre caben **unos 27 a 31 puntos**:
- Los 12 tickets terminados (HB-01 a HB-09 y TK-01 a TK-03) suman 36 puntos: unos 3 por ticket.
- A 1.5 tickets por día, son 9 tickets en 6 días (unos 27 puntos) o 10.5 en 7 días (unos 31).
- Lo pendiente suma 26 puntos en 9 tickets: TK-04, TK-05, TK-06, TK-07, HB-10, TK-08, TK-09, TK-10 y el de HU-05. Cabe incluso con HU-05, aunque con poco margen.

El margen es poco por 3 motivos:
- HB-10 necesita el servidor del hogar y una noche de cron.
- TK-07 y HB-10 valen 5 puntos cada uno.
- TK-01, TK-02 y TK-03 tuvieron de 3 a 4 rondas de revisión adversarial.

Recomiendo aprobar HU-05 como *Could* y dejarla al final de la cola.

---

## Prompt 7 — Usuario

Acepto las decisiones de a a e. Ajusta el plan que tenemos documentado.

---

## Respuesta 7 — Claude

Escribí HU-04 y HU-05, completé HU-03 y ajusté el plan.

**Sección 5:**
- Una tabla nueva con HU-04 (*Should*, 5 puntos) y HU-05 (*Could*, 2), y el orden del backlog: primero lo *Must*, después HU-04 y al final HU-05.
- EP-03 queda en 6 puntos (con TK-10), EP-04 en 15 (HU-03, HU-04 y HU-05) y el total en 62.
- El plan de 6 semanas suma HU-04 y HU-05 a la semana 6. El riesgo del plan dice qué se recorta primero (HU-05 y después HU-04) y el avance al 29 de noviembre: 36 puntos hechos y 26 pendientes, que caben hasta el 5 de diciembre con poco margen.
- HU-02 queda en 6 puntos: TK-10 hace `GET /medicamentos`.
- HU-03 suma reglas y escenarios nuevos:
  - Un solo conteo `EN_PROCESO` por entidad.
  - Conteo a ciegas.
  - Se cuentan también los agotados (así cuadra con el conteo 2 del mock, que tiene Tempra pendiente).
  - Los residentes egresados se pueden contar.
  - Validación de la cantidad y del período.
  - Lista de conteos.
- HU-04 y HU-05 completas, con sus reglas, escenarios sobre el mock, requisitos no funcionales y definición de terminado.

**Secciones 3, 4, 6 y 7:**
- **3.3:** el índice único parcial `uq_conteo_en_proceso`, que crea TK-06 como última barrera.
- **4.4 y 4.6:** el código `CONTEO_EN_PROCESO` y el mes que aún no comienza como `VALOR_FUERA_DE_RANGO`. Agregué el caso 17 de la API.
- **6:**
  - El backlog suma TK-08, TK-09, TK-10 y TK-11, y queda en 62 puntos.
  - Los puntos de integración 13 (selector del reporte) y 14 (hoja de estilos de impresión).
  - El paso 5 del orden de ejecución.
- **7:** el ejemplo del PR de TK-06 con `ConteoEnProceso` y su migración.

**Fuera del readme:**
- `openapi.yaml`: el código nuevo, la respuesta `409` de `POST /conteos` y el mes futuro del reporte. Redocly sigue con 0 errores.
- `pendientes.md`: la tarea de TK-06.
- La guía de HB-10.
- `CLAUDE.md` y `openspec/config.yaml`, con los nuevos rangos de historias y tickets.
- Los anexos de `03` a `07`.

---

## Prompt 8 — Usuario

en el plan que sugieres, en donde encaja HB-10?

---

## Respuesta 8 — Claude

HB-10 no va en un solo punto del plan: sus 3 partes van en momentos distintos. El paso 5 de la sección 6 solo ubicaba la parte B.

| Parte de HB-10 | Qué necesita | Dónde encaja |
|---|---|---|
| A. Repositorio (scripts, candado del `Makefile`, ShellCheck y ensayo) | Solo TK-01 en `main`, que ya está | Ya, primero |
| B. Servidor del hogar (instalación y cron) | Lo *Must* integrado y en verde, y el equipo del servidor | Justo después de TK-07, antes de TK-08 |
| C. Demo local | La parte A | Al final, para que muestre también el reporte |

**El orden sugerido:**
1. HB-10, parte A.
2. Lo *Must*: TK-04 → TK-06 → TK-07 y TK-05 → TK-10.
3. HB-10, parte B, en el servidor del hogar.
4. TK-08 → TK-09.
5. TK-11, si alcanza.
6. HB-10, parte C: la demo.

Con la parte B antes del reporte, la noche de espera del cron coincide con el desarrollo de TK-08 y TK-09, y los problemas del servidor aparecen con días de margen. El riesgo que queda es que el servidor y la máquina de la demo estén disponibles. Si el servidor no está listo al terminar TK-07, se sigue con TK-08 y TK-09 sin esperarlo.

---

## Prompt 9 — Usuario

Si por favor

---

## Respuesta 9 — Claude

Dejé el orden documentado en `readme.md`:
- **Sección 6, "Orden de ejecución":**
  - El paso 4 ahora dice que HB-10 va en 3 momentos, no solo al final.
  - El paso 5 trae la secuencia completa, con la parte A primero, la B después de lo *Must* y la C al final, el motivo de cada lugar y qué hacer si el servidor no está listo.
- **Sección 5, plan de 6 semanas:** la fila de HB-10 indica dónde va cada parte, y la de HU-04, que se hace mientras corre la primera noche del cron. "Avance al 29 de noviembre" lista el orden de lo que falta.

---

## Prompt 10 — Usuario

Cual fue el hallazgo mayor?

---

## Respuesta 10 — Claude

El hallazgo mayor de la revisión adversarial del PR #3 fue que la nota **"Incluye correcciones"** que exige HU-04 no se puede sacar del contrato de la API.

- HU-04 la pide en el reporte mensual, y su escenario de octubre la comprueba.
- `LineaReporte` (`docs/api/openapi.yaml`) no trae ningún dato de correcciones. Solo la baja `CORRECCION` de una entrada aparece en `bajas_por_motivo`.
- Corregir una baja da una entrada que se suma a `entradas` sin marca, y corregir una transferencia da otra transferencia en sentido contrario, también sin marca. La primera es la corrección más frecuente en el hogar: un consumo mal capturado.
- La pantalla de TK-09 usa solo los campos de `LineaReporte` (punto de integración 13), así que no podría cumplir la regla.

Hay que decidirlo antes de TK-08: agregar un campo al contrato o acotar la regla.

---

## Prompt 11 — Usuario

Hazlo asi

---

## Respuesta 11 — Claude

Comprobé el hallazgo y es correcto. `LineaReporte` no tiene ningún dato de correcciones, y `corregir()` registra la corrección como el movimiento inverso del original. El mock solo trae una entrada corregida (María, Metformina, movimientos 22 y 23), y por eso el escenario actual pasa.

Propuse agregar a `LineaReporte` el campo obligatorio `incluye_correcciones`:
- Vale `true` si algún movimiento del renglón en el mes es una corrección o ya fue corregido, aunque la corrección caiga en otro mes.
- Cubre las 3 formas de corregir, y en una transferencia marca los renglones de las 2 entidades.

Con eso cambian la regla y los escenarios de HU-04, el punto de integración 13, los ejemplos de la sección 4.5 y los anexos. La opción barata era acotar la regla a las bajas `CORRECCION`, pero el reporte callaría justo la corrección más frecuente.

---

## Prompt 12 — Usuario

Aplica el cambio propuesto, descarta la opcion barata.

---

## Respuesta 12 — Claude

Apliqué el campo `incluye_correcciones`:
- **`docs/api/openapi.yaml`:**
  - `LineaReporte` tiene el campo obligatorio `incluye_correcciones` (booleano), con su definición.
  - La descripción de `GET /reportes/mensual` lo menciona.
  - Los ejemplos de septiembre lo llevan en `false`.
  - Redocly sigue con 0 errores y las 2 advertencias intencionales.
- **Sección 4.5 y 4.6 del readme:**
  - El ejemplo de octubre lo trae en `true` para Metformina y en `false` para Atorvastatina, con un párrafo que lo explica.
  - Los casos 12 y 13 lo comprueban.
- **HU-04:**
  - La regla "Correcciones" pone la nota en cada renglón con correcciones y la repite en el encabezado.
  - Cuentan las 3 formas de corregir, y también una corrección que cae en otro mes.
  - El escenario de octubre exige la nota en Metformina y no en Atorvastatina.
  - Se agregó el escenario "Una baja corregida también se marca", con una baja de Eutirox de Carmen registrada y corregida en el mes en curso.
- **Sección 6:**
  - TK-08 prueba `incluye_correcciones` con las 3 formas de corregir.
  - TK-09 muestra la nota.
  - El punto de integración 13 lo incluye.
- **Anexos:** los de `04`, `05` y `06` siguen la sección del readme. En `04` también se puso al día el caso 13 de los ejemplos con curl.

---

## Prompt 13 — Usuario

hubo hallazgos?

---

## Respuesta 13 — Claude

Sí, pero ninguno bloqueante ni mayor. La revisión adversarial del commit de `incluye_correcciones` dejó 6 menores y 3 *nits*, y quedaron como comentario en el PR #3.

1. La nota podía ser falsa. Si un movimiento de septiembre se corregía en octubre, el reporte de septiembre decía "Incluye correcciones" aunque solo mostraba el error. Además, el mismo mes daba `false` o `true` según el día en que se generaba.
2. Ni los escenarios de HU-04 ni la Definición de terminado pedían los casos difíciles: la baja corregida, la transferencia corregida y la corrección en otro mes.
3. El escenario nuevo dependía de la fecha real.
4. "Qué muestra cada renglón" no mencionaba el campo.
5. El contrato no traía ningún ejemplo con `true`.
6. El `EXPLAIN` no cubría la búsqueda por `uq_movimiento_corrige`.

El 1 cambiaba la definición del campo, y por eso pregunté cómo resolverlo.

---

## Prompt 14 — Usuario

Si, atiendelos. Para el 1. "Separa correcion dentro del mes" "corregido despues"

---

## Respuesta 14 — Claude

Separé el campo en 2 y atendí los demás hallazgos.

- **Contrato (`docs/api/openapi.yaml`):**
  - `incluye_correcciones` queda solo para las correcciones dentro del mes: algún movimiento del renglón en el mes es una corrección, sea de uno del mismo mes o de uno anterior.
  - El campo nuevo y obligatorio `correcciones_posteriores` indica que algún movimiento del renglón en el mes se corrigió después del fin del mes. Las cifras todavía lo incluyen sin corregir. Depende de `generado_en`, y en un mes en curso siempre es `false`.
  - Hay un ejemplo nuevo, `mariaOctubre`, con `incluye_correcciones: true`.
  - La descripción del campo explica por qué existe.
- **HU-04:**
  - Las 2 leyendas se llaman "Incluye correcciones" y "Corregido en un mes posterior". Digo "leyenda" y no "nota" para no confundirla con `Movimiento.nota`.
  - "Qué muestra cada renglón" las menciona.
  - El escenario de la baja corregida fija la fecha (15 de noviembre de 2026) y los saldos: 33 + 5 − 5 = 33.
  - El escenario nuevo, "Un movimiento corregido en un mes posterior", corrige en noviembre la entrada de 30 Eutirox de Carmen del 3 de octubre (movimiento 27). Octubre sigue mostrando 3 + 30 = 33 con "Corregido en un mes posterior", y noviembre muestra 33 − 30 = 3 con "Incluye correcciones".
  - La Definición de terminado pide tests del selector con las 3 formas de corregir y una corrección en el mes siguiente, y un `EXPLAIN` con `brin_movimiento_fecha` y `uq_movimiento_corrige`, también en los requisitos no funcionales.
- **Sección 6:** TK-08, TK-09 y el punto de integración 13 nombran los 2 campos y las 2 leyendas.
- **Anexos:** los de `04`, `05` y `06` quedan iguales al readme, y el caso 13 con curl trae los 2 campos.
- **Redocly:** 0 errores y las 2 advertencias intencionales.

---

## Prompt 15 — Usuario

hallazgos?

---

## Respuesta 15 — Claude

Sí. La revisión de `a1b3a97` no encontró bloqueantes. Dejó 1 mayor, 4 menores y 3 *nits*.

**Mayor (comprobado en el código):** la Definición de terminado pedía crear las correcciones con los servicios "y la fecha fijada", pero no se puede:
- `fecha_hora` la pone PostgreSQL (`db_default=Now()`) y los servicios no reciben fecha.
- El *trigger* de inmutabilidad impide cambiarla después.
- Un test del reporte de noviembre de 2026 fallaría desde el 1 de diciembre.

**Menores:**
- No se definía dónde termina el mes para decidir "corregido después".
- Faltaban casos de prueba: la transferencia y la baja corregidas después, un renglón con las 2 leyendas y una corrección 2 meses después.
- Ningún ejemplo traía `correcciones_posteriores: true`.
- El `EXPLAIN` con `uq_movimiento_corrige` dependía del planificador.

**Propuesta para el mayor:**
- Que los tests del selector armen el historial como `cargar_mock.sql`: insertando con SQL, como `app_owner`, con `fecha_hora` explícita. Vale porque el selector solo lee.
- Que el selector reciba la fecha de hoy como argumento, para "mes en curso" y "mes futuro".

---

## Prompt 16 — Usuario

si

---

## Respuesta 16 — Claude

Lo apliqué así:

- **Fechas en los tests (mayor):**
  - La Definición de terminado de HU-04 dice que el selector recibe `hoy` como argumento opcional. Por omisión es la fecha actual en `America/Mexico_City`, y sus tests la fijan.
  - Los tests de vista usan el mes real y, para el mes futuro, el caso 17.
  - El historial con fecha se inserta como en `cargar_mock.sql`, con `ejecutar_sql` como `app_owner`, `fecha_hora` explícita y la existencia al día.
  - Los escenarios del 15 de noviembre ya no dicen "registro… y la corrijo": describen el historial con su fecha ("se corrigió el 10 de noviembre").
  - `hoy` también está en el punto de integración 13, y TK-08 lo incluye.
- **Fin de mes:** "después del fin del mes" es desde las 00:00 del día 1 del mes siguiente en la hora del hogar, no en UTC. La Definición de terminado prueba la frontera de las 23:30 y las 00:00.
- **Casos de prueba:**
  - las 3 formas de corregir, en el mismo mes, en el mes siguiente y 2 meses después;
  - un renglón con las 2 leyendas: Metformina de octubre, con el movimiento 24 corregido en noviembre.
- **Encabezado:** muestra por separado cada leyenda.
- **Contrato:** el ejemplo nuevo `carmenSeptiembreCorregidoDespues` es el septiembre de Carmen generado el 10 de noviembre, después de corregir la baja 19, con `correcciones_posteriores: true` en Eutirox.
- **`EXPLAIN`:** usa `SET LOCAL enable_seqscan = off`, como los de TK-03. Comprueba que el período usa `brin_movimiento_fecha` y que la búsqueda de las correcciones posteriores no recorre `movimiento` completo, sin exigir un índice concreto.
- ***Nits*:**
  - quité "corrija a uno del mismo mes o de uno anterior", que era redundante;
  - "Cuentan las 3 formas de corregir" pasó al párrafo que introduce las leyendas.
- **Anexos:** `04`, `05` y `06` quedan iguales al readme. Redocly da 0 errores y las 2 advertencias intencionales.

---

## Prompt 17 — Usuario

resumen de hallazgos

---

## Respuesta 17 — Claude

La revisión de `c05b9eb` no encontró bloqueantes ni mayores: dejó 5 menores y 3 *nits*. Confirmó que insertar el historial con SQL como `app_owner` no contradice ADR-0011, y que el ejemplo de Carmen y el caso de las 2 leyendas cuadran con el mock.

**Los menores:**
1. **`hoy` no está definido del todo:** una corrección de un test con fecha posterior a `hoy` daría "Corregido en un mes posterior" en un mes en curso.
2. **El `EXPLAIN` casi no puede fallar** con 28 filas, y el requisito de 1 segundo con 175,000 movimientos no tiene test.
3. **Ningún test usa `corregir()` real** en el reporte.
4. **Las leyendas se prueban en el selector,** que no las pinta.
5. **"Muestra el caso" es ambiguo:** el ejemplo solo trae un campo en `true`.

---

## Prompt 18 — Usuario

que hace mas sentido o que recomendarias?

---

## Respuesta 18 — Claude

Recomendé corregir ahora lo que define el contrato y dejar para las guías de TK-08 y TK-09 lo que define cómo se prueba.

- **Ahora:**
  - El menor 1, con una regla: en el mes de `hoy` el selector no busca correcciones posteriores y devuelve `false`. Así el contrato se cumple por construcción.
  - El menor 5 y los *nits*.
- **En `pendientes.md`:** el volumen del `EXPLAIN`, `corregir()` real y las leyendas en pantalla. El `EXPLAIN` de TK-03 tiene la misma debilidad, y esas pruebas se verifican mejor en una guía que se ejecuta.

También recomendé cerrar las rondas de revisión sobre este tema. Las últimas 3 ya solo encontraban menores cada vez más finos sobre tests de tickets que aún no existen.

---

## Prompt 19 — Usuario

ok, hazlo asi

---

## Respuesta 19 — Claude

Lo apliqué:

- **`hoy` (menor 1):**
  - `hoy` solo decide qué mes está en curso y cuál aún no comienza.
  - `generado_en` es siempre la fecha y hora reales.
  - En el mes de `hoy`, el selector no busca correcciones posteriores y `correcciones_posteriores` es `false`, aunque el historial de un test tenga movimientos con fecha posterior.
  - Está en la Definición de terminado de HU-04, en su regla "Correcciones", en la sección 4.5 y en la descripción del campo en `openapi.yaml`.
- **Ejemplo (menor 5):** la sección 4.5 separa las 2 frases. Un renglón puede llevar los 2 campos en `true`, como Metformina de octubre si en noviembre se corrige el movimiento 24, y `carmenSeptiembreCorregidoDespues` muestra solo `correcciones_posteriores` en `true`.
- ***Nits*:**
  - el saldo del mes en curso se prueba con `hoy` del 19 de octubre;
  - el texto dice `ejecutar_sql(..., rol="app_owner")`;
  - la frontera explica que las 23:30 del 31 de octubre son las 05:30 del 1 de noviembre en UTC.
- **`docs/tickets/pendientes.md`:**
  - secciones nuevas para TK-08 (el `EXPLAIN` con un año de datos y `corregir()` real en los casos del mismo mes) y TK-09 (las leyendas en tests de vista);
  - cuando se escriban sus guías, van también en su sección 0.

---

## Prompt 20 — Usuario

hallazgos nuevos?

---

## Respuesta 20 — Claude

No. La revisión acotada de `7e2ecd8` no encontró bloqueantes, mayores ni menores: solo 2 *nits*.

1. La fila de TK-09 en `pendientes.md` daba por hecho que la vista pasa `hoy` desde `timezone.localdate()`, aunque esa decisión aún le toca a la guía.
2. "Depende de cuándo se genera el reporte (`generado_en`)" es impreciso en los tests con `hoy` fijo. En producción las 2 fechas coinciden.

Recomendé corregir solo el 1, y sin otra ronda de revisión.

---

## Prompt 21 — Usuario

hagamoslo asi

---

## Respuesta 21 — Claude

Corregí la fila de TK-09 en `docs/tickets/pendientes.md`. Ahora pide decidir en la guía si la vista pasa `hoy` al selector o usa su valor por omisión (la fecha actual en `America/Mexico_City`), y cómo lo fija el test. El *nit* 2 queda como está.

---

## Anexo — Texto final escrito en `readme.md` (sección 5)

## 5. Historias de Usuario

> Documenta 3 de las historias de usuario principales utilizadas durante el desarrollo, teniendo en cuenta las buenas prácticas de producto al respecto.

**Criterio de selección.** De las 8 funcionalidades de la sección 1.2 se eligieron las 3 que resuelven el problema central del hogar: no saber con certeza **cuánto medicamento hay, de quién es y si coincide con lo que hay en el anaquel**. Cada historia entrega valor por sí sola y en este orden:

| # | Historia | Valor inmediato | Prioridad | Puntos |
|---|---|---|---|---|
| HU-01 | Registrar movimientos de inventario | Desde el primer día queda registrado quién trajo cada medicamento, a quién pertenece y en qué se usó | Must | 10 |
| HU-02 | Consultar existencias | Responder en segundos "¿cuánto le queda a este residente?" desde la computadora o el celular | Must | 6 |
| HU-03 | Conteo físico contra lo registrado | Detectar faltantes y mermas en cada corte, con evidencia por medicamento | Must | 10 |

**Historias que completan EP-04** (también se documentan abajo, después de las 3 principales):

| # | Historia | Valor inmediato | Prioridad | Puntos |
|---|---|---|---|---|
| HU-04 | Reporte mensual para la dirección, en pantalla e imprimible | El corte del mes, firmado, explica en qué se fue cada dosis: consumo, merma, caducidad o rotura | *Should* | 6 |
| HU-05 | Imprimir un conteo cerrado | Lo que se encontró en el anaquel queda archivado en papel, firmado por quien contó | *Could* | 3 |

**Habilitadores** (necesarios, pero sin valor por sí solos, así que no se cuentan como historias principales): inicio de sesión con los 2 niveles de acceso, catálogo de medicamentos y alta de residentes. En el MVP se operan desde el panel `/admin/` de Django (ver más abajo).

**Orden del backlog:** primero las 3 historias *Must*; después HU-04 (*Should*), que se calcula sobre los movimientos de HU-01, y al final HU-05 (*Could*), que reutiliza la hoja de estilos de impresión de HU-04. Si el tiempo no alcanza, HU-05 es lo primero que pasa a la siguiente iteración, y después HU-04 ("Riesgo del plan", más abajo). Las pautas (funcionalidad 4) son informativas y no bloquean el inventario (*Could*).

#### Épicas

Las épicas agrupan el trabajo por objetivo de negocio. Cada una reúne funcionalidades de la sección 1.2, sus historias o habilitadores y los tickets que las implementan (sección 6). Así se ve qué avance de valor representa cada ticket y cuándo está completo un frente de trabajo.

| Épica | Funcionalidades (1.2) | Historias y habilitadores | Tickets | Puntos | Prioridad | Semanas |
|---|---|---|---|---|---|---|
| **EP-01** · Configuración base: catálogo, entidades y usuarios | 1, 2 y 7 | Habilitadores en `/admin/` | HB-01 a HB-06 y HB-08 a HB-10 | 26 | Must (habilitadora) | 1–2 (HB-10: 6) |
| **EP-02** · Registro de movimientos de inventario | 3 y 8 | HU-01 | TK-01, TK-02 y TK-04 | 15 | Must | 3–4 |
| **EP-03** · Consulta y filtrado de existencias | 5 (y 1 y 3) | HU-02 | TK-03, TK-05 y TK-10 | 6 | Must | 4–5 |
| **EP-04** · Conteos físicos y reportes para la dirección | 6 | HU-03, HU-04 y HU-05 | TK-06, TK-07, TK-08, TK-09 y TK-11 | 19 | Must (HU-03), *Should* (HU-04), *Could* (HU-05) | 5–6 |
| **EP-05** · Pautas de los residentes | 4 | Pantallas de pautas (historia por definir) | HB-07 (solo el esquema) | 2, más las pantallas sin estimar | *Could* (el esquema es Must: lo usa el mock) | 2 |
| **Total** | | | | **68** | | |

**EP-01 · Configuración base: catálogo, entidades y usuarios**
- **Objetivo:** dejar listos y mantenibles los elementos estructurales del sistema: medicamentos, residentes, el Hogar y el control de acceso. No entrega valor por sí sola, pero todas las demás épicas dependen de ella.
- **Incluye:**
  - **Catálogo de medicamentos:** alta, cambio y baja lógica de nombre comercial, principio activo, tipo (genérico u original), presentación y concentración.
  - **Entidades:** alta y cambio de residentes y de su estado (activo, egresado o fallecido). El Hogar es una entidad fija que crean las migraciones.
  - **Usuarios y niveles de acceso globales:** el Administrador da de alta a los usuarios y les asigna el grupo *Solo lectura* o *Lectura y escritura* desde el panel `/admin/`.
  - **Base técnica** que lo hace posible: contenedores, conexión con los 2 usuarios de base de datos y HTTPS (HB-01 a HB-04).
  - **Puesta en producción:** el despliegue en el servidor del hogar, los respaldos cifrados con su prueba de restauración y la demo en una máquina local (HB-10, semana 6).
- **Tickets:** HB-01 a HB-04 (base técnica, 10 puntos), HB-05 y HB-06 (modelos de catálogo y entidades, 6), HB-08 y HB-09 (login, grupos y panel, 5) y HB-10 (despliegue, 5).
- **Se da por terminada cuando** el Administrador crea un usuario de cada grupo por HTTPS, y uno de *Lectura y escritura* da de alta medicamentos y residentes en `/admin/` sin poder borrar nada. Su última parte, HB-10, termina cuando el sistema corre en el servidor del hogar y el ensayo de restauración del respaldo cuadra.

**EP-02 · Registro de movimientos de inventario**
- **Objetivo:** registrar las operaciones diarias que cambian las existencias de cada entidad, con trazabilidad de quién, cuándo y por qué.
- **Incluye:** HU-01, con las entradas (quién entregó y el origen), las transferencias entre entidades, las bajas por motivo (consumo, caducidad, merma, rotura, devolución a la familia, defunción o egreso) y la corrección de un movimiento con su movimiento inverso.
- **Tickets:** TK-01 (esquema de existencias, movimientos y conteos; también es la base de EP-03 y EP-04), TK-02 (servicio de movimientos) y TK-04 (formularios e historial).
- **Se da por terminada cuando** se cumplen los criterios de aceptación de HU-01 y la vista de conciliación queda vacía después de cualquier secuencia de movimientos.

**EP-03 · Consulta y filtrado de existencias**
- **Objetivo:** responder en segundos cuánto medicamento le queda a cada residente y al Hogar, desde la computadora o el celular.
- **Incluye:** HU-02, con los filtros combinados por residente, nombre comercial o principio activo y la búsqueda sin mayúsculas ni acentos que usa los índices trigram, en pantalla y en `GET /api/v1/existencias`, más la búsqueda del catálogo en `GET /api/v1/medicamentos` (funcionalidad 1).
- **Tickets:** TK-03 (pantalla con HTMX), TK-05 (`GET /api/v1/existencias`) y TK-10 (`GET /api/v1/medicamentos`).
- **Se da por terminada cuando** se cumplen los criterios de aceptación de HU-02 y la prueba de integración de la sección 6 pasa en CI.

**EP-04 · Conteos físicos y reportes para la dirección**
- **Objetivo:** controlar periódicamente que lo registrado coincida con lo que hay en el anaquel, y entregar a la dirección un corte confiable, en pantalla o impreso.
- **Incluye:**
  - **HU-03:** conteo físico a demanda por entidad y período, que compara lo físico contra lo registrado y resalta las diferencias. Cada diferencia se resuelve con un movimiento de EP-02.
  - **HU-04:** reporte mensual de movimientos y existencias, en pantalla e imprimible, sobre el endpoint `GET /reportes/mensual` de la sección 4.5. La versión para imprimir es la misma página HTML con una hoja de estilos de impresión, y su detalle (encabezado, leyenda de confidencialidad y firmas) está en la historia.
  - **HU-05:** el conteo cerrado impreso, con la misma hoja de estilos, como evidencia firmada de lo que se encontró en el anaquel.
- **Tickets:** TK-06 (servicio de conteos) y TK-07 (pantallas del conteo) para HU-03; TK-08 (cálculo del reporte y su endpoint) y TK-09 (pantalla e impresión) para HU-04; TK-11 (conteo impreso) para HU-05.
- **Se da por terminada cuando** se cumplen los criterios de aceptación de HU-03 y HU-04. HU-05 entra si alcanza el tiempo. Si el reporte no entra en el MVP, la épica cierra con HU-03 y HU-04 pasa a la siguiente iteración, con HU-05, que depende de ella (sección 5, "Riesgo del plan").

**EP-05 · Pautas de los residentes**
- **Objetivo:** registrar, de forma informativa, la dosis, la frecuencia, las indicaciones y la vigencia de cada medicamento por residente. No mueve existencias ni registra la administración por turno.
- **Incluye:** el esquema de la tabla `pauta` con sus reglas (sin vigencias traslapadas, solo residentes y medicamentos activos) y, más adelante, sus pantallas.
- **Tickets:** HB-07 (esquema). Las pantallas son *Could*: su historia y sus tickets se definirán si hay tiempo después de EP-04.
- **Pendientes de HB-07 para la historia de pautas.** Las 2 revisiones adversariales de HB-07 dejaron ajustes que no afectan al mock ni a TK-01 y se resuelven junto con las pantallas. El detalle, con su origen, está en la [guía de HB-07](docs/tickets/HB-07-pautas.md) (final de la sección 5):
  - decidir si se quedan los índices que Django crea sobre `medicamento_id` y `registrado_por_id`, que no usa ninguna consulta de la sección 3.3;
  - decidir si `tg_pauta_validar` cubre también `UPDATE`, para que no se reabra la pauta de un residente egresado, o si lo impide el servicio de pautas;
  - `Pauta.__str__` sin consultas extra en los listados y con "(en caso necesario)" en las pautas PRN;
  - `Pauta.clean()` sin `TypeError` ante fechas sin convertir, y un formulario que incluya las 2 fechas;
  - acotar el requisito de mensajes de la spec de pautas a `full_clean()` y los formularios, y agrupar los escenarios de privilegios de `app_user`;
  - tests del formulario y del borde `fecha_fin = fecha_inicio`, que es válido (rango de un día).
- **Se da por terminada cuando** existan la historia y las pantallas de pautas. En el MVP solo se entrega el esquema.

#### Habilitadores en el panel `/admin/` de Django

**Qué es.** Django incluye un panel de administración (`django.contrib.admin`) que se publica en la ruta `/admin/`. Al registrar un modelo en el `admin.py` de su app, Django genera las pantallas para listar, buscar, filtrar, dar de alta y editar ese modelo, sin programar vistas, formularios ni plantillas. El panel usa la misma autenticación, los mismos grupos y los mismos permisos que el resto de la aplicación. En este proyecto ya se usaba para la gestión de usuarios (secciones 2.2 y 4.2).

**Por qué se usa por ahora en lugar de pantallas propias.** El catálogo de medicamentos y los residentes se capturan al arrancar y después cambian poco. Hacerles pantallas propias costaría cerca de una semana de las 6, y ese tiempo rinde más en HU-01, HU-02 y HU-03, que son las que dan valor diario. Las pantallas propias, con Bootstrap y HTMX como el resto de la aplicación, quedan para la V2.

| Habilitador | Qué se hace en `/admin/` | Quién |
|---|---|---|
| Usuarios y niveles de acceso | Alta de usuarios, asignación del grupo y desactivación | Administrador |
| Catálogo de medicamentos | Alta, cambio y baja lógica de medicamentos, principios activos y presentaciones | *Lectura y escritura* (edita) y *Solo lectura* (consulta) |
| Residentes | Alta, cambio de datos y cambio de estado (activo, egresado, fallecido) | *Lectura y escritura* (edita) y *Solo lectura* (consulta) |

El Hogar es una entidad fija que crean las migraciones, así que no se da de alta.

Se implementan en los tickets de habilitación HB-08 (login, grupos y usuarios) y HB-09 (catálogo y residentes), sobre los modelos de HB-05 a HB-07 (sección 6).

**Ventajas para un desarrollo rápido:**
- **Poco código:** cada modelo se configura en unas 20–30 líneas de `admin.py` (columnas, búsqueda, filtros y campos editables). Toda la configuración del panel (HB-09) cabe en horas, no en días.
- **Validaciones incluidas:** los formularios del panel aplican las validaciones del modelo y las restricciones declaradas en `Meta.constraints` (por ejemplo, rechazan un segundo "Losartán 50 mg tableta") y muestran el error junto al campo.
- **Permisos ya resueltos:** el panel respeta los permisos de Django por grupo (`view`, `add`, `change`), validados en el servidor.
- **Búsqueda, filtros y paginación** incluidos sin código.
- **Historial de cambios:** el panel registra quién creó o modificó cada registro y cuándo (`LogEntry`).
- **Mantenido por Django:** es parte de Django 5.2 LTS, así que recibe correcciones de seguridad sin trabajo extra.
- **Desechable sin costo:** cuando lleguen las pantallas propias, se quitan los modelos del panel y nada más cambia, porque las reglas viven en los modelos, en la base de datos y en `services.py`.

**Controles que se configuran para que el panel respete las reglas del proyecto:**
- **Sin borrado:** se desactiva la acción "Eliminar" (`has_delete_permission = False`). La baja es lógica: se cambia `activo` o `estado`.
- **Movimientos, existencias y conteos no se registran en el panel.** Solo se operan desde las pantallas de HU-01 y HU-03, así nadie puede editar un saldo ni un movimiento a mano.
- **Principios activos en línea:** en el formulario del medicamento se agregan sus principios activos en la misma pantalla (*inline* de la tabla puente).
- **Acceso de los grupos:** los usuarios de los 2 grupos tienen `is_staff = True` para entrar al panel. Solo el Administrador ve las secciones de usuarios y grupos.
- **Reglas que viven en *triggers*:** el formulario las valida antes de guardar, para que el usuario vea un mensaje y no un error `500`. Por ejemplo, el formulario de `MedicamentoAdmin` rechaza desmarcar `activo` si el medicamento tiene existencias ("No se puede dar de baja: hay existencias de este medicamento."); el *trigger* `tg_medicamento_baja` queda como última barrera.

**Limitaciones aceptadas para el MVP:** la interfaz es genérica (no tiene el estilo de la aplicación) y es menos cómoda en el celular. Como estas operaciones se hacen pocas veces y desde la computadora, no afecta el uso diario.

**Plan de 6 semanas** (1 desarrollador, sprints de 1 semana; fecha de entrega: 7 de diciembre de 2026):

| Semana | Entrega | Puntos |
|---|---|---|
| 1 | **HB-01 a HB-04**: contenedores `db`, `web` y `nginx`, conexión con los 2 usuarios de base de datos y modelo de usuario (sección 6) | 10 |
| 2 | **HB-05 a HB-09**: catálogo, residentes y pautas (sección 3: D2, D3 y D6), login, grupos y habilitadores en `/admin/` | 13 |
| 3 | **TK-01**: esquema de existencias, movimientos y conteos (sección 6) | 5 |
| 3–4 | **HU-01** (servicios, pantallas y tests de concurrencia) | 10 |
| 4–5 | **HU-02** (pantalla con filtros HTMX, `GET /existencias` y `GET /medicamentos`) | 6 |
| 5–6 | **HU-03** (servicio del conteo, captura, diferencias y cierre) | 10 |
| 6 | **HB-10**: despliegue en el servidor del hogar, respaldos y demo local; pruebas de extremo a extremo. La parte A va antes del backlog, la B después de lo *Must* y la C al final | 5 |
| 6 | **HU-04** (*Should*): reporte mensual en pantalla e imprimible, mientras corre la primera noche del cron en el servidor | 6 |
| 6 | **HU-05** (*Could*): conteo cerrado impreso, si alcanza | 3 |

**Riesgo del plan:** con la habilitación detallada en tickets, el MVP suma 68 puntos (sección 6), unos 11 por semana, y las semanas 1 y 2 quedan por encima de ese ritmo. El margen está en la semana 6, que también lleva HB-10 (5 puntos). Si algo se retrasa, primero pasa a la siguiente iteración HU-05 (*Could*, 3 puntos) y después HU-04 (*Should*, 6). Las 3 historias *Must* y el despliegue no se recortan. HB-10 queda en la ruta crítica de esa última semana: su parte A (scripts y ensayo) estaba prevista en cuanto TK-01 estuviera en `main`; no se adelantó, y se hizo el 30 de noviembre, antes de TK-07 (sección 6, "Orden de ejecución", paso 5). La parte B necesita una noche de cron para su último criterio.

**Avance al 4 de diciembre de 2026:**
- **Terminado:** 19 tickets (HB-01 a HB-09 y TK-01 a TK-10), con 60 puntos. HU-02 y HU-04 están completas.
- **Pendiente:** 2 tickets con 8 puntos: HB-10 (5), con sus partes A hecha y B ensayada, y TK-11 (3), implementado el 4 de diciembre, con la revisión a mano hecha: falta la revisión adversarial del PR y sus correcciones. HU-05 y EP-04 quedan completas al cerrarlo.
- **Ritmo:** del 1 al 3 de diciembre se terminaron 5 tickets, TK-07, TK-05, TK-10, TK-08 y TK-09, con 14 puntos: casi 5 por día. La entrega es el 7 de diciembre. A ese ritmo caben unos 18 puntos en los 4 días que quedan (del 4 al 7 de diciembre), contra 8 pendientes. El plan tiene margen, también con TK-11 estimado de nuevo en 3 puntos (eran 2) al escribir su guía.
- **Margen:** HU-05 es lo primero que sale si no alcanza. Además, HB-10 necesita el servidor del hogar y una noche de cron, que no dependen del ritmo.
- **Orden para lo que falta** (detalle en la sección 6, "Orden de ejecución", paso 5):
  1. HB-10, parte A: hecha el 30 de noviembre, con el *job* `respaldos` en verde. El ticket se cierra con las partes B y C.
  2. TK-07: cerrado el 1 de diciembre (cierra HU-03).
  3. TK-05 y TK-10: cerrados el 2 de diciembre (completan HU-02).
  4. HB-10, parte B, en el servidor del hogar. Ensayada en una máquina virtual el 3 de diciembre, con el cron de la noche comprobado el 4: falta hacerla en el servidor real.
  5. TK-08: cerrado el 3 de diciembre. No esperó a la parte B, porque el servidor no está listo. TK-09: cerrado el mismo día (completa HU-04).
  6. TK-11 (HU-05): implementado el 4 de diciembre, con la revisión a mano hecha; falta la revisión adversarial del PR y sus correcciones.
  7. HB-10, parte C: la demo.

**ROI desde el primer día:** el hogar carga sus existencias actuales como entradas (HU-01) y desde ese momento puede consultarlas (HU-02). El primer conteo (HU-03) ya compara el anaquel contra un registro confiable, en lugar de contra una libreta.

---

**Historia de Usuario 1**

**HU-01 · Registrar entradas, transferencias y bajas de medicamentos por entidad**

> **Como** usuario de *Lectura y escritura*,
> **quiero** registrar cada entrada, transferencia y baja de un medicamento indicando a qué entidad (residente u Hogar) pertenece,
> **para** saber en todo momento cuánto medicamento tiene cada residente y el Hogar, quién lo entregó y por qué salió.

| Campo | Valor |
|---|---|
| Épica | EP-02 · Registro de movimientos de inventario |
| Prioridad | Must (1 de 3) |
| Estimación | 10 puntos (TK-02 y TK-04) |
| Funcionalidades | 3 (existencias por entidad) y 8 (trazabilidad mínima) de la sección 1.2 |
| Depende de | Habilitadores de EP-01: login, catálogo de medicamentos, residentes |
| Módulo | `inventario` (`services.py`: `registrar_entrada`, `transferir`, `dar_de_baja`, `corregir`; formularios, historial y corrección de TK-04) |

**Reglas de negocio**
- Las cantidades están en **dosis** y admiten 2 decimales (0.5 tableta).
- **Entrada:** destino obligatorio, origen (`FAMILIAR`, `HOGAR`, `OTRO`) y nombre de quien entregó.
- **Transferencia:** origen y destino distintos. Sirve para préstamos y para reasignar sobrantes tras un egreso o defunción.
- **Baja:** motivo obligatorio del catálogo (consumo, caducidad, merma, rotura, devolución a la familia, defunción, egreso).
- Ningún saldo puede quedar negativo. El movimiento y el cambio de saldo se guardan en la misma transacción.
- Los movimientos **no se editan ni se borran**. Un error se corrige una sola vez con el movimiento inverso, que referencia al original.
- Las entradas y transferencias solo pueden ir a entidades activas y con medicamentos activos. Un residente egresado o fallecido sí puede ceder o dar de baja sus sobrantes. Las correcciones quedan exentas.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Entrada entregada por un familiar
  Dado que inicié sesión como "operador.demo"
  Y que Carmen Torres Vega tiene 33 dosis de Eutirox 100 mcg
  Cuando registro una entrada de 30 dosis de Eutirox para Carmen, origen "FAMILIAR", entregado por "Rosa Torres"
  Entonces el saldo de Eutirox de Carmen es 63
  Y el movimiento guarda mi usuario, la fecha y hora, y "Rosa Torres" como quien entregó

Escenario: Transferencia del Hogar a un residente
  Dado que el Hogar tiene 80 dosis de Paracetamol 500 mg y Carmen tiene 14
  Cuando transfiero 10 dosis de Paracetamol del Hogar a Carmen
  Entonces el saldo del Hogar es 70 y el de Carmen es 24
  Y se registra un solo movimiento de tipo TRANSFERENCIA

Escenario: Baja mayor que la existencia
  Dado que María Guadalupe Hernández López tiene 1 dosis de Atorvastatina 20 mg
  Cuando intento dar de baja 5 dosis por consumo
  Entonces veo el mensaje "Existencia insuficiente: hay 1 dosis disponible"
  Y no se crea el movimiento y el saldo sigue en 1

Escenario: Baja sin motivo
  Cuando intento registrar una baja sin seleccionar motivo
  Entonces el formulario marca el campo "Motivo" como obligatorio y no se guarda nada

Escenario: Transferencia a la misma entidad
  Cuando intento transferir del Hogar al Hogar
  Entonces veo el mensaje "El origen y el destino deben ser distintos"

Escenario: Corrección de una captura errónea
  Dado que el 1 de octubre se registró por error una entrada de 600 dosis de Metformina para María
  Cuando elijo "Corregir" sobre ese movimiento
  Entonces se crea una baja de 600 dosis con motivo CORRECCION que referencia la entrada original
  Y el historial de María muestra los dos movimientos
  Y la opción "Corregir" ya no aparece en ninguno de los dos

Escenario: Usuario de solo lectura
  Dado que inicié sesión como "consulta.demo"
  Entonces no veo los botones para registrar movimientos
  Y si envío directamente un POST a /inventario/bajas/ recibo 403 y no se crea el movimiento

Escenario: Doble clic al guardar
  Cuando pulso "Guardar" dos veces seguidas en una entrada
  Entonces solo se registra un movimiento
```

**Requisitos no funcionales:** dos bajas simultáneas que juntas superan la existencia aplican solo una (`select_for_update`). Formularios usables en el celular.

**Definición de terminado:** tests unitarios de `services.py` para cada regla, test de concurrencia, test de permisos (`403`), cobertura ≥ 80 % en servicios, consulta de conciliación saldo = suma de movimientos en verde, y revisión en pantalla de celular.

---

**Historia de Usuario 2**

**HU-02 · Consultar existencias por residente, medicamento o principio activo**

> **Como** usuario del hogar (*Solo lectura* o *Lectura y escritura*),
> **quiero** consultar las existencias filtrando por residente, por nombre comercial o por principio activo, sin preocuparme por mayúsculas ni acentos,
> **para** saber al instante cuánto medicamento le queda a cada residente y al Hogar, y decidir si hay que pedir más a la familia o prestar del Hogar.

| Campo | Valor |
|---|---|
| Épica | EP-03 · Consulta y filtrado de existencias |
| Prioridad | Must (2 de 3) |
| Estimación | 6 puntos (TK-03, TK-05 y TK-10) |
| Funcionalidades | 3 (existencias), 5 (filtros combinados) y 1 (búsqueda en el catálogo) de la sección 1.2 |
| Depende de | HU-01 (sin movimientos no hay saldos) |
| Módulo | `inventario` (pantalla con filtros HTMX) y `api` (`GET /existencias`, `GET /medicamentos`, sección 4.5) |

**Reglas de negocio**
- Los filtros se combinan: residente u Hogar, medicamento, principio activo y texto libre.
- El texto libre requiere al menos 3 caracteres y busca en el nombre comercial **y** en los principios activos, sin mayúsculas ni acentos.
- Por defecto solo se muestran saldos mayores a 0. La opción "Incluir sin saldo" muestra también los agotados.
- Orden: el Hogar primero, después los residentes, y dentro de cada uno por nombre comercial.
- Cada renglón muestra entidad, medicamento (nombre, presentación y concentración), saldo en dosis y fecha del último movimiento.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Buscar sin acentos encuentra por nombre y por principio activo
  Dado que inicié sesión como "consulta.demo"
  Cuando busco "losartan"
  Entonces veo 3 renglones: Hogar · Losartán 20, José Luis · Cozaar 32 y José Luis · Losartán 10
  Y Hyzaar no aparece porque no tiene existencias

Escenario: Existencias de un residente
  Cuando filtro por la residente Carmen Torres Vega
  Entonces veo Eutirox 33, Exelon 3 y Paracetamol 14

Escenario: Medicamento con otro nombre comercial
  Cuando busco "paracetamol" y marco "Incluir sin saldo"
  Entonces veo Paracetamol del Hogar 80, Paracetamol de Carmen 14 y Tempra del Hogar 0
  Y Tempra aparece aunque su nombre no coincida, porque su principio activo es paracetamol

Escenario: Búsqueda demasiado corta
  Cuando busco "lo"
  Entonces veo el mensaje "Escribe al menos 3 caracteres" y la lista no cambia

Escenario: Sin resultados
  Cuando busco "ibuprofeno"
  Entonces veo "No hay existencias que coincidan con la búsqueda"

Escenario: La API devuelve lo mismo que la pantalla
  Cuando consulto GET /api/v1/existencias?principio_activo_id=2 con una sesión válida
  Entonces recibo 200 con total 3 y los mismos saldos que la pantalla
  Y sin sesión recibo 401
```

**Requisitos no funcionales:** el resultado se actualiza al escribir, sin recargar la página (HTMX), y responde en menos de 1 segundo con los volúmenes de la sección 3.3 gracias a los índices trigram. La tabla se lee en el celular sin desplazamiento horizontal.

**Definición de terminado:** tests de las consultas con el mock (casos 1 a 6 de la sección 4.6; los casos 7 a 11 son de `GET /medicamentos`, hechos en TK-10), test de contrato de `GET /existencias` contra `openapi.yaml`, plan de ejecución que usa los índices de la sección 3.3, y revisión en pantalla de celular.

---

**Historia de Usuario 3**

**HU-03 · Conteo físico de una entidad comparado contra lo registrado**

> **Como** usuario de *Lectura y escritura* responsable del corte,
> **quiero** capturar lo que hay físicamente de cada medicamento de un residente o del Hogar y ver la diferencia contra lo registrado,
> **para** detectar faltantes o sobrantes a tiempo, aclarar su causa y entregar a la dirección un corte confiable.

| Campo | Valor |
|---|---|
| Épica | EP-04 · Conteos físicos y reportes para la dirección |
| Prioridad | Must (3 de 3) |
| Estimación | 10 puntos (TK-06 y TK-07) |
| Funcionalidades | 6 (inventario físico a demanda, existencia contra registrado) de la sección 1.2 |
| Depende de | HU-01 y HU-02 |
| Módulo | `conteos` (`services.py`: `iniciar_conteo`, `capturar_renglon`, `cerrar_conteo`; `selectors.py`: `renglones_del_conteo`, `listar_conteos`, de TK-06; pantallas de TK-07) |

**Reglas de negocio**
- Un conteo es de **una entidad** y un **período** (fecha de inicio y fin) elegidos a demanda. La fecha de fin no puede ser anterior a la de inicio.
- **Un solo conteo `EN_PROCESO` por entidad:** para iniciar otro hay que cerrar el que está abierto, así no quedan 2 fotos del mismo anaquel que se contradigan. Lo valida el servicio (`CONTEO_EN_PROCESO`), y el índice único parcial `uq_conteo_en_proceso` (sección 3.3) es la última barrera.
- Se puede contar a un residente egresado o fallecido, para cuadrar sus sobrantes antes de cederlos o darlos de baja (HU-01).
- Al iniciarlo se listan los medicamentos con existencia registrada de esa entidad, incluidos los agotados (saldo 0), para confirmar que de verdad no queda nada. También se puede agregar un medicamento que aparezca físicamente sin estar registrado.
- **Conteo a ciegas:** un renglón pendiente no muestra lo registrado. El registrado y la diferencia aparecen al capturar, para que el número contado no se acomode a lo que dice el sistema.
- La cantidad contada es 0 o mayor, en dosis con hasta 2 decimales (0.5 tableta).
- Al capturar cada renglón se guarda la **foto** del saldo registrado en ese momento. La diferencia (físico − registrado) la calcula la base de datos.
- La lista de conteos se filtra por entidad y por estado, del período más reciente al más antiguo.
- El conteo puede quedar `EN_PROCESO` y continuarse en otra sesión. Al cerrarlo queda `CERRADO`, con fecha, y ya no se modifica.
- No se puede cerrar un conteo sin renglones.
- El conteo **no ajusta existencias automáticamente**. Cada diferencia se resuelve con un movimiento de HU-01 (por ejemplo, una baja por merma), así queda la razón en el historial.

**Mecánica del conteo**

```mermaid
stateDiagram-v2
    [*] --> EN_PROCESO: Iniciar (entidad + período)
    EN_PROCESO --> EN_PROCESO: Capturar / recapturar renglón
    EN_PROCESO --> CERRADO: Cerrar (al menos 1 renglón)
    CERRADO --> [*]
    note right of CERRADO: Inmutable (trigger).<br/>Las diferencias se resuelven<br/>con movimientos de HU-01
```

1. **Iniciar.** El usuario elige la entidad (un residente o el Hogar) y el período, por ejemplo del 1 al 30 de septiembre. Se crea el conteo `EN_PROCESO` y la pantalla lista los medicamentos con existencia registrada de esa entidad, incluidos los agotados, como renglones pendientes y sin mostrar lo registrado (conteo a ciegas). Si la entidad ya tiene un conteo en proceso, no se crea otro: la pantalla ofrece abrir el que está abierto.
2. **Capturar.** Frente al anaquel, el usuario escribe cuántas dosis hay de cada medicamento. Al guardar el renglón:
   - Se toma la **foto** del saldo registrado en ese instante (`cantidad_sistema`).
   - La base de datos calcula la `diferencia` (físico − registrado).
   - La pantalla la resalta: negativa = **faltante**, positiva = **sobrante**, 0 = cuadra.
   
   Si después se corrige el número contado, se recaptura el renglón y la foto se vuelve a tomar en ese momento. Un medicamento que aparece en el anaquel sin estar registrado se agrega como renglón con registrado 0.
3. **Revisar las diferencias.** El período sirve para investigar la causa: para un renglón con diferencia, la pantalla muestra los movimientos de esa entidad y ese medicamento dentro del período (consulta c de la sección 3.3). Así se ve, por ejemplo, si faltó registrar el consumo de unos días.
4. **Resolver.** Cada diferencia se aclara con un movimiento de HU-01. El renglón tiene el botón "Registrar baja" (faltante) o "Registrar entrada" (sobrante), que abre el formulario con entidad, medicamento y cantidad ya llenados. En una baja, el usuario elige el motivo real (merma, rotura, consumo no registrado…). En una entrada por sobrante, el origen se llena como `OTRO` y "entregado por" como "Conteo físico #2". En los dos casos, la nota del movimiento indica el conteo de origen ("Diferencia del conteo #2"). Si la diferencia fue un error de captura, basta con recapturar el renglón.
5. **Cerrar.** El usuario cierra el conteo cuando terminó de contar. Queda `CERRADO` con la fecha y hora de cierre, y los *triggers* de la sección 3.3 impiden modificarlo. Cerrar no exige que todas las diferencias estén resueltas: el conteo es la evidencia de lo que se encontró, y los movimientos son la evidencia de cómo se resolvió.

**Por qué no ajusta solo:** un ajuste automático escondería la causa de la diferencia y movería saldos sin un responsable ni un motivo. Al resolverla con un movimiento:
- Queda quién lo registró, cuándo y por qué.
- El saldo sigue siendo la suma de los movimientos, de modo que la conciliación de la sección 3.2 se mantiene.
- El reporte mensual muestra las mermas con su motivo.

**Ejemplo con el mock:** en el conteo 2 del Hogar se contaron 58 cápsulas de Omeprazol contra 59 registradas (diferencia −1). El operador revisa los movimientos de octubre, no encuentra una baja que la explique y registra desde el renglón una baja de 1 dosis con motivo `MERMA`. El saldo pasa a 58. El renglón del conteo conserva su foto (59 registradas, diferencia −1) como evidencia de lo que se encontró.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Iniciar un conteo
  Dado que inicié sesión como "operador.demo"
  Cuando inicio un conteo de Carmen Torres Vega del 1 al 31 de octubre de 2026
  Entonces el conteo queda EN_PROCESO
  Y veo Eutirox, Exelon y Paracetamol como pendientes de contar, sin lo registrado

Escenario: Un segundo conteo de la misma entidad
  Dado que el conteo 2 del Hogar está EN_PROCESO
  Cuando intento iniciar otro conteo del Hogar
  Entonces veo el mensaje "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro."
  Y no se crea el conteo

Escenario: Período inválido
  Cuando intento iniciar un conteo del 31 al 1 de octubre de 2026
  Entonces veo el mensaje "La fecha de fin no puede ser anterior a la de inicio" y no se crea el conteo

Escenario: Contar a un residente egresado
  Dado que José Luis Ramírez Ortega egresó y conserva 32 dosis de Cozaar
  Cuando inicio un conteo de José Luis
  Entonces el conteo se crea y lista Cozaar, Donepezilo y Losartán como pendientes

Escenario: Continuar un conteo en proceso y ver diferencias
  Dado que inicié sesión como "operador.demo"
  Y que el conteo 2 del Hogar (1 al 15 de octubre de 2026) está EN_PROCESO
  Cuando lo abro
  Entonces veo Paracetamol y Aspirina Protect con diferencia 0
  Y Omeprazol con 58 contadas contra 59 registradas, diferencia −1, resaltada en rojo
  Y Losartán y Tempra aparecen como pendientes de contar

Escenario: Capturar un renglón que cuadra
  Cuando capturo 20 dosis de Losartán
  Entonces el renglón muestra 20 registradas y diferencia 0

Escenario: Recapturar un renglón
  Dado que en el conteo 2 Omeprazol tiene 58 contadas contra 59 registradas
  Cuando lo recapturo con 59
  Entonces el renglón muestra 59 registradas y diferencia 0
  Y la foto del saldo es la del momento de la recaptura

Escenario: Agregar un medicamento que no está registrado
  Dado un conteo de Carmen en proceso
  Cuando agrego Ventolin con 2 dosis contadas
  Entonces el renglón muestra 0 registradas y diferencia +2, resaltada como sobrante

Escenario: Cantidad contada inválida
  Cuando capturo −1 dosis de Losartán
  Entonces el campo muestra "La cantidad debe ser 0 o mayor" y el renglón no se guarda
  Y una cantidad de 0.5 dosis sí se acepta

Escenario: Cerrar el conteo
  Dado que ya capturé todos los renglones del conteo 2
  Cuando lo cierro
  Entonces el conteo queda CERRADO con la fecha y hora de cierre
  Y ya no puedo capturar ni modificar renglones
  Y las existencias del Hogar no cambian

Escenario: Resolver una diferencia
  Dado un conteo con Omeprazol −1
  Cuando elijo "Registrar baja" en ese renglón
  Entonces se abre el formulario de baja de HU-01 con el Hogar, Omeprazol y 1 dosis ya llenados
  Y al guardarlo con motivo MERMA el saldo de Omeprazol del Hogar queda en 58
  Y la nota del movimiento dice "Diferencia del conteo #2"
  Y el renglón del conteo conserva 59 registradas y diferencia −1

Escenario: Revisar los movimientos del período
  Dado un conteo con Omeprazol −1
  Cuando abro el detalle del renglón
  Entonces veo los movimientos de Omeprazol del Hogar entre el 1 y el 15 de octubre de 2026

Escenario: Consultar un conteo cerrado
  Cuando abro el conteo 1 de María (septiembre de 2026)
  Entonces veo Metformina con diferencia 0 y Atorvastatina con 0 contadas contra 1 registrada, diferencia −1
  Y no hay opciones para editarlo

Escenario: Cerrar sin renglones
  Dado un conteo nuevo sin renglones capturados
  Cuando intento cerrarlo
  Entonces veo el mensaje "Captura al menos un medicamento antes de cerrar el conteo"

Escenario: Lista de conteos
  Cuando abro la lista de conteos
  Entonces veo primero el conteo 2 del Hogar (EN_PROCESO, 1 al 15 de octubre de 2026) y después el conteo 1 de María (CERRADO, septiembre de 2026)
  Y puedo filtrarla por entidad y por estado

Escenario: Usuario de solo lectura
  Dado que inicié sesión como "consulta.demo"
  Entonces puedo ver los conteos y sus diferencias, pero no iniciar, capturar ni cerrar
```

**Requisitos no funcionales:** la captura funciona en el celular, frente al anaquel: un campo numérico por renglón que se guarda al salir del campo (HTMX), sin perder lo capturado si se interrumpe.

**Definición de terminado:** tests de la diferencia calculada (18 contra 20 = −2, sección 2.6), test del *trigger* que impide modificar un conteo cerrado, test de `CONTEO_EN_PROCESO` en el servicio y de `uq_conteo_en_proceso` en la base, test de permisos, y el paso 6 del guion de demo (sección 3.4) ejecutado de extremo a extremo con Playwright.

**Para la V2** (revisión manual de TK-07, 1 de diciembre de 2026): el conteo a ciegas se mantiene. Un modo "con referencia", opcional y elegido al iniciar el conteo, mostraría lo registrado desde el principio; queda como historia futura (`docs/tickets/pendientes.md`). Cancelar un conteo en proceso es TK-12, fuera del MVP (sección 6).

---

**Historia de Usuario 4**

**HU-04 · Reporte mensual de movimientos y existencias para la dirección, en pantalla e imprimible**

> **Como** directora o director del hogar, o el usuario que prepara el corte (*Solo lectura* o *Lectura y escritura*),
> **quiero** ver e imprimir, para un mes y una entidad (o para todas), el saldo inicial, las entradas, las transferencias, las bajas por motivo y el saldo final de cada medicamento,
> **para** tener un corte mensual confiable y firmado, que explique en qué se fue cada dosis: consumo, merma, caducidad o rotura.

| Campo | Valor |
|---|---|
| Épica | EP-04 · Conteos físicos y reportes para la dirección |
| Prioridad | *Should* |
| Estimación | 6 puntos (TK-08, 3, y TK-09, 3) |
| Funcionalidades | 6 (reporte mensual en pantalla e imprimible) de la sección 1.2 |
| Depende de | HU-01 (sin movimientos no hay reporte) y TK-05 (manejador de errores Problem Details y *helper* de los tests de contrato) |
| Módulo | `reportes` (selector `reporte_mensual` y pantalla `/reportes/mensual/`) y `api` (`GET /api/v1/reportes/mensual`, sección 4.5) |

**Reglas de negocio**
- **El período es un mes calendario** (año y mes) en la hora del hogar (`America/Mexico_City`): un movimiento de las 23:30 del 30 de septiembre cuenta en septiembre. Por omisión, la pantalla abre el mes anterior, que es el del corte.
- **Mes en curso y mes futuro.** Un mes en curso se muestra con la marca "Saldo a la fecha" y la fecha y hora de generación, y su saldo final coincide con la existencia actual de HU-02. Un mes que aún no comienza se rechaza con el mensaje "El mes aún no comienza" (`VALOR_FUERA_DE_RANGO`, sección 4.4).
- **Qué muestra cada renglón.** Por cada entidad y medicamento: saldo inicial, entradas, transferencias recibidas, transferencias enviadas, bajas (total y por motivo), saldo final y las leyendas de correcciones (regla siguiente). Siempre se cumple: saldo inicial + entradas + recibidas − enviadas − bajas = saldo final.
- **Qué entidades y en qué orden.** Sin entidad elegida, el reporte incluye todas las que tuvieron saldo o movimientos en el mes: el Hogar primero y después los residentes, en el orden de HU-02. Dentro de cada una, los medicamentos van por nombre comercial. Un medicamento con saldo 0 y sin movimientos en el mes no aparece.
- **Residentes egresados o fallecidos.** Aparecen si tuvieron saldo o movimientos, con su estado junto al nombre.
- **Correcciones.** Se muestran como están en el historial: la entrada errónea suma en entradas y su baja `CORRECCION` resta en bajas. Así el reporte cuadra con los movimientos inmutables (sección 3.2). Para que no pasen inadvertidas, cada renglón puede llevar 2 leyendas, que salen de los campos de la sección 4.5. Las 2 cuentan las 3 formas de corregir: la baja `CORRECCION` de una entrada, la entrada que corrige una baja (por ejemplo, un consumo mal capturado) y la transferencia inversa, que marca los renglones de las 2 entidades.
  - **"Incluye correcciones"** (`incluye_correcciones`): algún movimiento del renglón en el mes es una corrección. Las cifras del renglón ya incluyen la corrección.
  - **"Corregido en un mes posterior"** (`correcciones_posteriores`): algún movimiento del renglón en el mes tiene una corrección registrada después del fin del mes, es decir, desde las 00:00 del día 1 del mes siguiente en la hora del hogar. Las cifras todavía incluyen el movimiento sin corregir, y la corrección aparece en el reporte de su propio mes. Esta leyenda depende de cuándo se genera el reporte: el reporte de septiembre impreso el día del corte no la lleva, y el mismo reporte generado de nuevo después de la corrección sí; la fecha y hora de generación del encabezado distinguen las 2 hojas. En un mes en curso nunca aparece: el reporte no busca correcciones posteriores, porque el mes no ha terminado.
  - Un renglón puede llevar las 2 leyendas, y el encabezado del reporte muestra por separado cada leyenda que lleve algún renglón.
- **El motivo de una baja** se muestra con su descripción del catálogo, como en el historial: `CONSUMO` se lee "Consumo / administración". Los escenarios de abajo lo nombran por su clave.
- **Sin totales por entidad,** porque no se suman dosis de medicamentos distintos.
- **Permisos.** Lo ven e imprimen los 2 grupos, con el permiso `inventario.view_movimiento` que ya tienen (`inventario/0003_permisos_grupos`). Es de solo lectura.
- **Impresión.** Es la misma página HTML; el servidor no genera PDF ni Excel (sección 1.2):
  - Una hoja de estilos de impresión (`@media print`) quita el menú, los filtros y los botones. También usa la tabla aunque se imprima desde el celular, donde la pantalla muestra tarjetas. La hoja es tamaño carta, en vertical.
  - El botón "Imprimir" abre el diálogo de impresión del navegador desde un archivo de `static/`, sin JavaScript en línea ([ADR-0029](docs/adr/0029-boton-imprimir-con-javascript-propio.md)). Ese diálogo también permite guardar el reporte como PDF.
  - Cada hoja lleva el encabezado y la leyenda "Documento confidencial: contiene datos personales y de salud (LFPDPPP)". El encabezado tiene el nombre del Hogar, el mes y el año, la entidad (o "Todas las entidades"), la fecha y hora de generación y el nombre del usuario que lo generó.
  - Los encabezados de la tabla se repiten en cada hoja, y ningún renglón se parte entre 2 hojas.
  - Al final van los espacios para las firmas de quien elaboró el reporte y de la dirección.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Reporte de septiembre de una residente
  Dado que inicié sesión como "consulta.demo"
  Cuando abro el reporte de septiembre de 2026 de María Guadalupe Hernández López
  Entonces veo Atorvastatina 0 + 30 − 29 = 1 y Metformina 0 + 60 − 58 = 2
  Y sus bajas aparecen con el motivo CONSUMO

Escenario: La corrección se ve en el reporte
  Cuando abro el reporte de octubre de 2026 de María
  Entonces Metformina muestra saldo inicial 2, entradas 660, bajas 600 por CORRECCION y saldo final 62
  Y el renglón de Metformina y el encabezado indican "Incluye correcciones"
  Y el renglón de Atorvastatina no lleva ninguna leyenda de correcciones

Escenario: Una baja corregida también se marca
  Dado que hoy es 15 de noviembre de 2026
  Y que el 10 de noviembre se registró una baja de 5 Eutirox de Carmen Torres Vega por CONSUMO y se corrigió ese mismo día
  Cuando abro el reporte de noviembre de 2026 de Carmen
  Entonces Eutirox muestra saldo inicial 33, entradas 5, bajas 5 por CONSUMO y saldo final 33
  Y el renglón de Eutirox indica "Incluye correcciones"

Escenario: Un movimiento corregido en un mes posterior
  Dado que hoy es 15 de noviembre de 2026
  Y que la entrada de 30 Eutirox de Carmen del 3 de octubre se corrigió el 10 de noviembre
  Cuando abro el reporte de octubre de 2026 de Carmen
  Entonces Eutirox muestra saldo inicial 3, entradas 30 y saldo final 33, como antes de la corrección
  Y el renglón de Eutirox y el encabezado indican "Corregido en un mes posterior", y no "Incluye correcciones"
  Y en el reporte de noviembre de 2026, Eutirox muestra 33 − 30 por CORRECCION = 3 e indica "Incluye correcciones"

Escenario: Todas las entidades, con las pérdidas del mes
  Cuando abro el reporte de septiembre de 2026 sin elegir entidad
  Entonces el Hogar aparece primero, y después María, José Luis y Carmen
  Y en el Hogar veo Aspirina Protect con 2 de baja por MERMA, y Tempra 0 + 24 − 24 = 0 por CADUCIDAD
  Y Paracetamol del Hogar muestra 20 transferencias enviadas, y el de Carmen, 20 recibidas

Escenario: Transferencia y rotura de octubre
  Cuando abro el reporte de octubre de 2026 sin elegir entidad
  Entonces Losartán del Hogar muestra 30 − 10 enviadas = 20, y el de José Luis, 0 + 10 recibidas = 10
  Y Omeprazol del Hogar muestra 60 − 1 por ROTURA = 59
  Y Tempra no aparece, porque tiene saldo 0 y ningún movimiento en octubre

Escenario: Mes en curso
  Dado que hoy es 19 de octubre de 2026
  Cuando abro el reporte de octubre de 2026
  Entonces veo la marca "Saldo a la fecha" con la fecha y hora de generación

Escenario: Mes que aún no comienza
  Dado que hoy es 19 de octubre de 2026
  Cuando pido el reporte de noviembre de 2026
  Entonces veo el mensaje "El mes aún no comienza" y no se calcula el reporte

Escenario: Imprimir el reporte
  Cuando abro el reporte de septiembre de 2026 y pulso "Imprimir"
  Entonces se abre el diálogo de impresión del navegador
  Y la hoja impresa no muestra el menú, los filtros ni los botones
  Y muestra el encabezado con el Hogar, septiembre de 2026, "Todas las entidades", la fecha de generación y mi nombre
  Y cada hoja lleva la leyenda de documento confidencial, y la última, los espacios para las firmas

Escenario: Imprimir desde el celular
  Dado que abro el reporte en una pantalla de 390 px, donde se ve en tarjetas
  Cuando lo imprimo
  Entonces la hoja impresa usa la tabla

Escenario: Sin sesión
  Cuando abro /reportes/mensual/ sin haber iniciado sesión
  Entonces me lleva al login y, al entrar, vuelvo al reporte

Escenario: La API devuelve lo mismo que la pantalla
  Cuando consulto GET /api/v1/reportes/mensual?anio=2026&mes=9&entidad_id=101 con una sesión válida
  Entonces recibo 200 con los mismos números que la pantalla
  Y con entidad_id=999 recibo 404, y sin sesión, 401
```

**Requisitos no funcionales:** responde en menos de 1 segundo con un año de datos (175,000 movimientos, sección 3.3), porque la consulta usa `brin_movimiento_fecha` para el período y busca las correcciones posteriores por índice, sin recorrer `movimiento` completo. El saldo se calcula hacia atrás, desde la Existencia de hoy: un mes viejo lee los Movimientos desde entonces. En el celular se lee sin desplazamiento horizontal (tarjetas), y la hoja impresa cabe en carta vertical sin cortar columnas.

**Definición de terminado:**
- Tests del selector con el mock: septiembre y octubre, con todas las entidades y por entidad, el invariante del saldo en cada renglón, y el saldo final del mes en curso (`hoy` del 19 de octubre de 2026) igual a `existencia.saldo`.
- El selector recibe la fecha de hoy como argumento opcional (`hoy`; por omisión, la fecha actual en `America/Mexico_City`), y sus tests la fijan. `hoy` solo decide qué mes está en curso y cuál aún no comienza: `generado_en` es siempre la fecha y hora reales, y en el mes de `hoy` el selector no busca correcciones posteriores (`correcciones_posteriores` en `false`), aunque el historial de un test tenga movimientos con fecha posterior. "Mes en curso", "Mes que aún no comienza" y los escenarios del 15 de noviembre se prueban en el selector con `hoy=`. En los tests de vista, el mes en curso es el real y el mes futuro es el del caso 17 (año 2100).
- `fecha_hora` la asigna PostgreSQL (`db_default=Now()`) y los servicios no la reciben, así que los tests del selector arman el historial con fecha como lo hace `cargar_mock.sql`: con `ejecutar_sql(..., rol="app_owner")`, insertan los movimientos con `fecha_hora` explícita y dejan la existencia al día, para que `v_conciliacion_existencia` siga vacía. Vale porque el selector solo lee: ADR-0011 limita lo que escribe la aplicación, no los datos de prueba. Casos:
  - Una entrada, una baja y una transferencia corregidas en el mismo mes: `incluye_correcciones` en los renglones afectados (en la transferencia, en los de las 2 entidades).
  - Las mismas 3, corregidas en el mes siguiente: `correcciones_posteriores` en el mes del original (en la transferencia, en las 2 entidades) e `incluye_correcciones` en el de la corrección. Y una corregida 2 meses después.
  - Un renglón con las 2 leyendas: Metformina de María en octubre (movimientos 22 y 23), con el movimiento 24 corregido en noviembre.
  - La frontera: una corrección del último día del mes a las 23:30 en la hora del hogar no es posterior, y una del día 1 a las 00:00 sí. En UTC, la de las 23:30 del 31 de octubre ya cae el 1 de noviembre a las 05:30: por eso la comparación se hace en la hora del hogar.
- Test de la frontera del mes en `America/Mexico_City`.
- Los casos 12 a 15 y 17 de la sección 4.6 como tests de contrato contra `openapi.yaml`.
- Tests `lento` con un año de datos (175,200 Movimientos) en tablas de un esquema aparte, sin `enable_seqscan = off`: el reporte responde en menos de 1 segundo, también el del mes más viejo; el mes anterior usa `brin_movimiento_fecha`, y la búsqueda de las correcciones posteriores no recorre `movimiento` completo (el planificador puede elegir `uq_movimiento_corrige` o `brin_movimiento_fecha`). Con el mock no bastaría: PostgreSQL prefiere leer la tabla completa.
- Tests de vista: permisos de los 2 grupos, sin sesión, y mes inválido y futuro.
- Un e2e con Playwright en modo impresión (`emulate_media(media="print")`) y otro que genera el PDF y lee cada hoja.
- Revisión en la pantalla del celular y de una hoja impresa.

---

**Historia de Usuario 5**

**HU-05 · Imprimir un conteo cerrado**

> **Como** usuario responsable del corte (*Solo lectura* o *Lectura y escritura*),
> **quiero** imprimir un conteo cerrado con sus diferencias,
> **para** archivarlo firmado como evidencia de lo que se encontró en el anaquel, junto al reporte mensual.

| Campo | Valor |
|---|---|
| Épica | EP-04 · Conteos físicos y reportes para la dirección |
| Prioridad | *Could* |
| Estimación | 3 puntos (TK-11) |
| Funcionalidades | 6 (inventario físico) de la sección 1.2 |
| Depende de | HU-03 (pantalla del conteo, TK-07) y HU-04 (hoja de estilos de impresión, TK-09) |
| Módulo | `conteos` (plantilla del detalle del conteo) |

**Reglas de negocio**
- **Sin pantalla nueva.** Usa la hoja de estilos de impresión y el botón "Imprimir" de HU-04 sobre la pantalla del detalle del conteo de HU-03.
- **Solo se imprime un conteo cerrado.** El botón aparece solo en un conteo `CERRADO`. Si se imprime un conteo `EN_PROCESO` desde el navegador, la hoja lleva solo el aviso "Este conteo no está cerrado: no se puede imprimir.", sin encabezado, renglones, cantidades ni firmas. (Decisión del 3 de diciembre de 2026; antes se imprimía con la marca "Borrador".)
- **Lo que nadie contó se dice.** Un Medicamento de la Entidad que quedó sin contar al cerrar sale en la hoja y en la pantalla con "No se realizó el conteo" y con lo registrado al cerrar, nunca como si no existiera. (Misma decisión.)
- **Ninguna cantidad de un conteo cerrado se oculta:** la hoja puede usarse como evidencia legal.
- **Encabezado:** el nombre del Hogar, el número del conteo, la entidad, el período, la fecha y hora de cierre y el usuario que hizo el conteo, con la nota del conteo.
- **Renglones:** medicamento, registrado (la foto; en lo que nadie contó, lo calculado al cerrar), contado y diferencia. La diferencia también se escribe con palabras ("Faltante", "Sobrante" o "Cuadra"), porque en una impresión en blanco y negro el color no se ve.
- **Igual que en HU-04,** la leyenda de documento confidencial en cada hoja y, al final, los espacios para las firmas de quien contó y de la dirección.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Imprimir un conteo cerrado
  Dado que inicié sesión como "consulta.demo"
  Cuando abro el conteo 1 de María (septiembre de 2026) y pulso "Imprimir"
  Entonces la hoja impresa muestra Metformina con 2 registradas, 2 contadas y "Cuadra"
  Y Atorvastatina con 1 registrada, 0 contadas y −1 "Faltante"
  Y el encabezado con el conteo #1, María Guadalupe Hernández López, del 1 al 30 de septiembre de 2026, cerrado el 30 de septiembre de 2026 a las 21:30
  Y la nota "Corte mensual de María. Falta 1 tableta de atorvastatina; se informó a la familia."
  Y los espacios para las firmas de quien contó y de la dirección

Escenario: Lo que nadie contó se dice
  Dado que el conteo 2 del Hogar se cerró sin contar Losartán ni Tempra
  Cuando lo imprimo
  Entonces Losartán sale con 20 registradas y Tempra con 0, los 2 con "No se realizó el conteo"
  Y la pantalla del conteo cerrado dice lo mismo
  Y si después entra al Hogar un Medicamento nuevo, no sale en ese conteo

Escenario: Un conteo en proceso no se imprime
  Cuando abro el conteo 2 del Hogar, que está EN_PROCESO
  Entonces no veo el botón "Imprimir"
  Y si lo imprimo desde el navegador, la hoja solo dice "Este conteo no está cerrado: no se puede imprimir."
  Y no lleva encabezado, renglones, cantidades ni firmas
```

**Requisitos no funcionales:** la hoja impresa cabe en carta vertical sin cortar columnas, aunque se imprima desde el celular.

**Definición de terminado:** tests de vista (el botón solo en los conteos cerrados, el aviso de los que siguen en proceso y "No se realizó el conteo"), e2e con Playwright en modo impresión sobre el conteo 1 del mock y sobre el 2, en proceso (el aviso) y cerrado (lo que nadie contó), y la revisión de una hoja impresa en blanco y negro.

**Documentación proceso para esta seccion:** [05-historias-usuario.md](05-historias-usuario.md)
