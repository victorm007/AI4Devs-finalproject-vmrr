## MODIFIED Requirements

### Requirement: Lo registrado contra la diferencia

Con `inventario.view_movimiento`, un renglón con diferencia y con Movimientos que la resuelven DEBE (MUST) mostrar la suma de sus cantidades contra la diferencia y cuánto falta o sobra ("Movimientos registrados: 33 de 32.5 dosis · 0.5 de más"), también en la confirmación del cierre. Se calcula al mostrar: la foto del renglón no cambia, y el renglón no se marca como resuelto (HU-03).

#### Scenario: Registrado de más (revisión manual de TK-07, 1.2 y 1.5)

- **GIVEN** un conteo de Carmen con Eutirox 0.5 contadas contra 33 registradas
- **WHEN** registro desde el renglón bajas de 32.5 y de 0.5 dosis
- **THEN** el renglón sigue diciendo "−32.5 · Faltante"
- **AND** dice "Movimientos registrados: 33 de 32.5 dosis · 0.5 de más"

#### Scenario: Registrado completo (revisión manual de TK-07)

- **GIVEN** el conteo 2, con Omeprazol −1, y una baja de 1 Omeprazol del Hogar con la nota del conteo
- **WHEN** abro el conteo 2
- **THEN** el renglón dice "Movimientos registrados: 1 de 1 dosis · completo"

#### Scenario: Falta por registrar (revisión manual de TK-07)

- **GIVEN** un renglón de Ventolin con +5 en un conteo de Carmen y una entrada de 2 Ventolin a Carmen con la nota del conteo
- **WHEN** abro el conteo
- **THEN** el renglón dice "Movimientos registrados: 2 de 5 dosis · faltan 3 por registrar"
- **AND** sin Movimientos que la resuelvan, el renglón no muestra esa línea

### Requirement: Guardar la resolución vuelve al conteo

"Registrar baja" y "Registrar entrada" del renglón DEBEN (MUST) llevar la ruta del conteo en `siguiente`, y al guardar, el formulario DEBE (MUST) volver al conteo con el mensaje de éxito (con HTMX, `HX-Redirect`). Supersede la decisión 1 de TK-07: lo pidió la revisión manual del 1 de diciembre de 2026.

#### Scenario: Volver al conteo al guardar (revisión manual de TK-07, 1.2)

- **GIVEN** el conteo 2, con Omeprazol −1
- **WHEN** elijo "Registrar baja" en ese renglón y la guardo con motivo MERMA
- **THEN** la respuesta es `302` a `/conteos/2/`
- **AND** el conteo muestra el mensaje "Baja registrada: …" y "Movimientos registrados: 1 de 1 dosis · completo"

### Requirement: Confirmación del cierre

Cerrar un conteo DEBE (MUST) pedir confirmación, que lista lo contado con su cifra y su diferencia, lo que queda sin contar y que las Existencias no cambian. Al confirmar, el conteo queda `CERRADO` con su fecha y hora y sin campos, "Agregar" ni "Cerrar conteo" (*Post/Redirect/Get*). Los errores del servicio DEBEN (MUST) ir al aviso general, con el foco; un conteo ya cerrado lo dice, sin formulario.

#### Scenario: Cerrar el conteo (HU-03)

- **GIVEN** que ya capturé los renglones del conteo 2
- **WHEN** lo cierro
- **THEN** la confirmación lista lo contado con su cifra ("Omeprazol 20 mg: 58") y lo que queda sin contar
- **AND** el conteo queda CERRADO con la fecha y hora de cierre
- **AND** ya no puedo capturar ni modificar renglones
- **AND** las existencias del Hogar no cambian

#### Scenario: Cerrar sin renglones (HU-03)

- **GIVEN** un conteo nuevo sin renglones capturados
- **WHEN** intento cerrarlo
- **THEN** veo el mensaje "Captura al menos un medicamento antes de cerrar el conteo." en el aviso general, con el foco
- **AND** el conteo sigue EN_PROCESO

#### Scenario: Cerrar 2 veces (TK-07, descripción técnica 3)

- **WHEN** envío el cierre de un conteo que ya está cerrado
- **THEN** veo "El conteo #2 ya está cerrado." sin formulario

#### Scenario: Cerrar sin salir del campo (revisión de `f064942`, m5)

- **WHEN** escribo 20 en Losartán y pulso "Cerrar conteo" sin salir del campo
- **THEN** la confirmación muestra Losartán entre lo contado (con 20) o entre lo que queda sin contar, nunca en ninguna

#### Scenario: Lo registrado en la confirmación (revisión manual de TK-07, 1.5)

- **GIVEN** un conteo con Eutirox −32.5 y bajas de 32.5 y 0.5 dosis con la nota del conteo
- **WHEN** abro la confirmación del cierre
- **THEN** el renglón de Eutirox muestra también "Movimientos registrados: 33 de 32.5 dosis · 0.5 de más"

### Requirement: Resolver una diferencia desde el renglón

Con `inventario.add_movimiento`, un renglón con faltante DEBE (MUST) ofrecer "Registrar baja", y uno con sobrante, "Registrar entrada" si la Entidad y el Medicamento están activos, llenados con la Entidad, el Medicamento, la cantidad y la nota "Diferencia del conteo #N"; "Cancelar" vuelve al conteo. Con `inventario.view_movimiento`, "Ya registrado" DEBE (MUST) listar con su cantidad las bajas (faltante) o entradas (sobrante) de la Entidad con esa nota, desde el inicio del conteo y sin corregir.

#### Scenario: Resolver una diferencia (HU-03)

- **GIVEN** un conteo con Omeprazol −1
- **WHEN** elijo "Registrar baja" en ese renglón
- **THEN** se abre el formulario de baja de HU-01 con el Hogar, Omeprazol y 1 dosis ya llenados
- **AND** "Cancelar" vuelve a `/conteos/2/`
- **AND** al guardarlo con motivo MERMA el saldo de Omeprazol del Hogar queda en 58
- **AND** la nota del movimiento dice "Diferencia del conteo #2"
- **AND** el renglón del conteo conserva 59 registradas y diferencia −1

#### Scenario: Resolver un sobrante (HU-03, mecánica, paso 4)

- **GIVEN** un renglón de Ventolin con +2 en un conteo de Carmen
- **THEN** ofrece "Registrar entrada" con origen `OTRO` y "Conteo físico #N" como quien la entregó
- **AND** para un residente egresado, o un Medicamento dado de baja, no la ofrece

#### Scenario: Ya registrado (revisiones de `f064942`, m7, y de `5e7d800`, m4)

- **GIVEN** una baja de 1 Omeprazol del Hogar con la nota "Diferencia del conteo #2"
- **WHEN** abro el conteo 2
- **THEN** el renglón dice "Ya registrado: #29 (1 dosis)" y sigue ofreciendo "Registrar baja"
- **AND** después de corregir la 29, ya no dice "Ya registrado"

#### Scenario: Sin permiso de registrar (HU-03, "Usuario de solo lectura")

- **WHEN** "consulta.demo" abre el conteo 2
- **THEN** no ve "Registrar baja"

#### Scenario: Ya registrado solo con lo que resuelve (revisión de `d54807e`, M3)

- **GIVEN** una transferencia de Omeprazol del Hogar a Carmen y una entrada de Omeprazol al Hogar, las 2 con la nota "Diferencia del conteo #2"
- **WHEN** abro el conteo 2, con Omeprazol −1
- **THEN** el renglón no dice "Ya registrado"
- **AND** una baja de 1 Omeprazol del Hogar con esa nota sí lo marca, con su cantidad

#### Scenario: Ya registrado sin permiso de ver Movimientos (revisión de `d54807e`, M3)

- **GIVEN** una baja de 1 Omeprazol del Hogar con la nota "Diferencia del conteo #2"
- **WHEN** abre el conteo 2 un usuario con `conteos.view_conteofisico` y sin `inventario.view_movimiento`
- **THEN** el renglón no dice "Ya registrado"

#### Scenario: Un Movimiento anterior al conteo no cuenta (revisión de `d54807e`, N3)

- **GIVEN** una baja del Hogar con la nota "Diferencia del conteo #3", registrada antes de iniciar el conteo 3
- **WHEN** abro el conteo 3
- **THEN** ningún renglón dice "Ya registrado"

#### Scenario: Un sobrante no cuenta las bajas (revisión acotada de `587f388`, nit 2)

- **GIVEN** un renglón de Ventolin con +2 en un conteo de Carmen y una baja de Ventolin de Carmen con la nota del conteo
- **WHEN** abro el conteo
- **THEN** el renglón de Ventolin no dice "Ya registrado" ni "Movimientos registrados"

### Requirement: Integración de las pantallas del conteo con el inventario

La captura y el cierre desde las pantallas del conteo, y la baja que resuelve su diferencia desde el renglón, DEBEN (MUST) dejar Existencias y `v_conciliacion_existencia` en orden: el conteo no ajusta (ADR-0015) y la baja sí (escenario 9 de la prueba de integración).

#### Scenario: El conteo se resuelve desde sus pantallas (readme, sección 6, prueba de integración, escenario 9)

- **GIVEN** la sesión de "operador.demo" y la base como `app_user`
- **WHEN** capturo 18 Losartán en el conteo 2 y lo cierro desde sus pantallas
- **THEN** Existencias sigue mostrando 20 Losartán del Hogar
- **AND** al guardar la baja de 2 que ofrece el renglón, con motivo MERMA, vuelve al conteo (`302` a `/conteos/2/`) y Existencias muestra 18
- **AND** el renglón dice "Movimientos registrados: 2 de 2 dosis · completo"
- **AND** el renglón conserva 20 registradas y −2, y `v_conciliacion_existencia` queda vacía

#### Scenario: Paso 6 del guion de demo (HU-03, definición de terminado)

- **GIVEN** el navegador con la sesión de "operador.demo"
- **WHEN** abro "Conteos" en el menú y el conteo 2, capturo 20 Losartán y 0 Tempra y lo cierro con la confirmación
- **THEN** el detalle queda "Cerrado" y sin campos
