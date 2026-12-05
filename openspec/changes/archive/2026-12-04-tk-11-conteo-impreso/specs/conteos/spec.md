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

- **WHEN** imprimo el conteo 1, o el conteo 2 cerrado sin contar Losartán ni Tempra
- **THEN** el texto de los renglones mide 12 pt, también "No se realizó el conteo"
- **AND** ningún texto de la hoja mide menos de 10.5 pt, tampoco la aclaración del pie (revisión de `54fc045`, menor 2)

#### Scenario: La hoja aclara lo registrado al cerrar (TK-11, decisión 8)

- **GIVEN** el conteo 2 cerrado sin contar Losartán ni Tempra
- **WHEN** lo imprimo
- **THEN** cada hoja lleva al pie "En lo que no se contó, "Registradas" es lo registrado al cerrar el conteo.", una sola vez, también cuando ocupa 2 o más hojas (revisión de `54fc045`, menor 2)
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

#### Scenario: Al iniciar, los pendientes no muestran lo registrado (HU-03; TK-06, criterio 1)

- **GIVEN** un conteo nuevo de Carmen
- **WHEN** consulto sus renglones
- **THEN** son Eutirox, Exelon y Paracetamol, pendientes y sin contadas, registradas ni diferencia

#### Scenario: Continuar un conteo en proceso y ver diferencias (HU-03; TK-06, criterio 6)

- **GIVEN** que el conteo 2 del Hogar (1 al 15 de octubre de 2026) está `EN_PROCESO`
- **WHEN** consulto sus renglones
- **THEN** son, en orden, Aspirina Protect 58/58/0, Losartán pendiente, Omeprazol 58/59/−1, Paracetamol 80/80/0 y Tempra pendiente (agotado)
- **AND** los pendientes no traen lo registrado

#### Scenario: Los pendientes de un residente egresado (HU-03; TK-06, criterio 5)

- **GIVEN** que José Luis egresó
- **WHEN** inicio un conteo suyo y consulto sus renglones
- **THEN** son Cozaar, Donepezilo y Losartán, pendientes

#### Scenario: Consultar un conteo cerrado (HU-03; TK-06, criterio 13)

- **WHEN** consulto los renglones del conteo 1 de María (septiembre de 2026)
- **THEN** son Atorvastatina con 0 contadas contra 1 registrada (−1) y Metformina con diferencia 0

#### Scenario: Los renglones capturados usan uq_detalle_conteo (TK-06, pruebas; consulta 2a)

- **GIVEN** los recorridos secuenciales desalentados
- **WHEN** se explica la consulta de los renglones capturados del conteo 2 tal como la hace el selector
- **THEN** el plan usa `uq_detalle_conteo`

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

#### Scenario: Continuar un conteo en proceso y ver diferencias (HU-03)

- **GIVEN** que inicié sesión como "operador.demo"
- **AND** que el conteo 2 del Hogar (1 al 15 de octubre de 2026) está `EN_PROCESO`
- **WHEN** lo abro
- **THEN** veo Paracetamol y Aspirina Protect con diferencia 0 ("0 · Cuadra")
- **AND** Omeprazol con 58 contadas contra 59 registradas, diferencia −1, resaltada en rojo ("−1 · Faltante")
- **AND** Losartán y Tempra aparecen como pendientes de contar, sin lo registrado

#### Scenario: Consultar un conteo cerrado (HU-03)

- **WHEN** abro el conteo 1 de María (septiembre de 2026)
- **THEN** veo Metformina con diferencia 0 y Atorvastatina con 0 contadas contra 1 registrada, diferencia −1
- **AND** no hay opciones para editarlo: ni campos, ni "Agregar", ni "Cerrar conteo"
- **AND** veo la nota del conteo y "cerrado el 30 de septiembre de 2026 a las 21:30"

#### Scenario: El detalle sin N+1 (TK-07, criterios de calidad)

- **WHEN** el conteo 2 tiene 5 renglones, después 6, con un pendiente más, y después 7, con un capturado más
- **THEN** las 3 respuestas hacen el mismo número de consultas

#### Scenario: Un Medicamento dado de baja (revisión de `db36a5b`, m2)

- **GIVEN** Tempra 160 mg / 5 ml dado de baja del catálogo, con saldo 0 del Hogar
- **WHEN** abro el conteo 2
- **THEN** su renglón sigue como pendiente y lleva la marca "Dado de baja"
- **AND** los demás renglones no la llevan

#### Scenario: Sin renglones, sin encabezados (revisión de `db36a5b`, n1)

- **GIVEN** un conteo sin renglones capturados ni pendientes
- **WHEN** lo abro
- **THEN** veo "No hay medicamentos registrados de esta entidad." y no la fila de encabezados

#### Scenario: Iniciar muestra los pendientes a ciegas (HU-03, "Iniciar un conteo")

- **GIVEN** un conteo nuevo de Carmen
- **WHEN** "operador.demo" lo abre
- **THEN** Eutirox, Exelon y Paracetamol están pendientes, cada uno con su campo y sin lo registrado ni la diferencia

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

### Requirement: Pantallas del conteo accesibles y sin JavaScript en línea

Las pantallas del conteo NO DEBEN (MUST NOT) tener `<script>` sin `src`, atributos `on...=` ni `style=` (ADR-0002). Cada campo visible DEBE (MUST) tener su `<label for>`, y NO DEBE (MUST NOT) haber `id` repetidos. A 390 × 844 NO DEBE (MUST NOT) haber desplazamiento horizontal, y cada control DEBE (MUST) medir al menos 44 px de alto.

#### Scenario: Sin JavaScript en línea y con etiquetas (ADR-0002)

- **WHEN** se abren la lista, el detalle del conteo 2, los Movimientos del período, iniciar y el cierre
- **THEN** no hay `<script>` sin `src` ni atributos `on...=` ni `style=`
- **AND** cada campo visible tiene su `<label for>` y ningún `id` se repite

#### Scenario: El conteo en el celular (HU-03, requisito no funcional)

- **GIVEN** un viewport de 390 × 844 y la sesión de "operador.demo"
- **WHEN** abro la lista, el detalle del conteo 2, el cierre, los Movimientos del período y el detalle del conteo 1 cerrado
- **THEN** no hay desplazamiento horizontal
- **AND** cada campo y botón visible mide al menos 44 px, también "Cerrar conteo", "Volver a la lista", "Iniciar conteo", "Volver al conteo" e "Imprimir" (TK-11; revisión de `54fc045`, menor 2)
- **AND** se ve "Registradas:"
