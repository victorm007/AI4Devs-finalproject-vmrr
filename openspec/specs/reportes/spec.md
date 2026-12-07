# reportes Specification

## Purpose

Define el reporte mensual: las cifras de cada Entidad y Medicamento en un mes, las correcciones a la vista y su velocidad.

## Requirements

### Requirement: Cifras del mes por Entidad y Medicamento

El reporte DEBE (MUST) dar, para un mes calendario en la hora del hogar, el saldo inicial, las entradas, las transferencias recibidas y enviadas, las bajas (total y por motivo) y el saldo final de cada Entidad y Medicamento con saldo o Movimientos en el mes. Inicial + entradas + recibidas − enviadas − bajas DEBE (MUST) ser igual al final.

#### Scenario: Septiembre de una residente (HU-04; TK-08, criterio 2; caso 12)
- **GIVEN** el mock cargado y la base usada como `app_user`
- **WHEN** se pide el reporte de septiembre de 2026 de María
- **THEN** Atorvastatina da 0 + 30 − 29 = 1 y Metformina, 0 + 60 − 58 = 2
- **AND** sus bajas llevan el motivo CONSUMO y ninguna leyenda

#### Scenario: Octubre con una corrección (HU-04; TK-08, criterio 3; caso 13)
- **GIVEN** el mock cargado
- **WHEN** se pide el reporte de octubre de 2026 de María
- **THEN** Metformina da 2 + 660 − 600 = 62, con 600 de baja por CORRECCION
- **AND** Metformina y el encabezado llevan `incluye_correcciones`, y Atorvastatina no lleva ninguna leyenda

#### Scenario: Todas las Entidades, con las pérdidas del mes (HU-04; TK-08, criterio 4)
- **WHEN** se pide el reporte de septiembre de 2026 sin Entidad
- **THEN** salen el Hogar, María, José Luis y Carmen, en ese orden
- **AND** en el Hogar, Aspirina Protect tiene 2 de baja por MERMA y Tempra da 0 + 24 − 24 = 0 por CADUCIDAD
- **AND** Paracetamol del Hogar tiene 20 enviadas, y el de Carmen, 20 recibidas

#### Scenario: Transferencia y rotura de octubre (HU-04; TK-08, criterio 5)
- **WHEN** se pide el reporte de octubre de 2026 sin Entidad
- **THEN** Losartán del Hogar da 30 − 10 = 20, y el de José Luis, 0 + 10 = 10
- **AND** Omeprazol del Hogar da 60 − 1 por ROTURA = 59
- **AND** Tempra no aparece

#### Scenario: El saldo cuadra en cada renglón (HU-04; TK-08, criterio 6)
- **WHEN** se pide cualquier reporte del mock
- **THEN** en cada renglón, inicial + entradas + recibidas − enviadas − bajas es igual al final
- **AND** la suma de los motivos es igual a las bajas

#### Scenario: El mes se mide en la hora del hogar (HU-04; TK-08, criterio 8)
- **GIVEN** un Movimiento a las 23:30 del día 30 y otro a las 00:00 del día 1 siguiente, en `America/Mexico_City`
- **WHEN** se pide el reporte de los 2 meses
- **THEN** el primero cuenta en su mes y el segundo, en el siguiente

#### Scenario: Egresados y dados de baja (HU-04; TK-08, criterio 11)
- **GIVEN** un Residente egresado o fallecido y un Medicamento dado de baja, con saldo o Movimientos en el mes
- **WHEN** se pide el reporte de ese mes
- **THEN** los 2 aparecen

### Requirement: Mes en curso y mes futuro

El saldo final del mes en curso DEBE (MUST) ser la Existencia de hoy. Un mes que aún no comienza DEBE (MUST) rechazarse sin calcular el reporte.

#### Scenario: Mes en curso (HU-04; TK-08, criterio 7)
- **GIVEN** el mock y que hoy es 19 de octubre de 2026
- **WHEN** se pide el reporte de octubre de 2026
- **THEN** el saldo final de cada renglón es su Existencia de hoy
- **AND** el reporte dice que el mes está en curso, y `generado_en` es la fecha y hora reales

#### Scenario: Un mes que aún no comienza (HU-04; TK-08, criterio 12; caso 17)
- **GIVEN** que hoy es 31 de octubre de 2026
- **WHEN** se pide el reporte de noviembre de 2026
- **THEN** se rechaza con `VALOR_FUERA_DE_RANGO` en `mes` y "El mes aún no comienza."
- **AND** no se consulta la base

### Requirement: Correcciones a la vista

Cada renglón DEBE (MUST) indicar si un Movimiento suyo del mes es una corrección (`incluye_correcciones`) y si alguno se corrigió después del fin del mes (`correcciones_posteriores`), con las 3 formas de corregir. En el mes en curso, `correcciones_posteriores` DEBE (MUST) ser `false`.

#### Scenario: Corregidos en el mismo mes (HU-04; TK-08, criterio 9)
- **GIVEN** una entrada, una baja y una transferencia, corregidas en su mismo mes con los servicios reales
- **WHEN** se pide el reporte de ese mes
- **THEN** sus renglones llevan `incluye_correcciones`, el de la transferencia en las 2 Entidades

#### Scenario: Corregidos en un mes posterior (HU-04; TK-08, criterio 9)
- **GIVEN** una entrada, una baja y una transferencia de octubre, corregidas en noviembre o en diciembre
- **WHEN** se pide el reporte de octubre con el mes ya cerrado
- **THEN** sus renglones llevan `correcciones_posteriores`, el de la transferencia en las 2 Entidades
- **AND** en el mes de la corrección llevan `incluye_correcciones`

#### Scenario: Un renglón con las 2 leyendas (TK-08, criterio 9)
- **GIVEN** un renglón de octubre con una corrección del mes y otro Movimiento corregido en noviembre
- **WHEN** se pide el reporte de octubre
- **THEN** el renglón lleva las 2 leyendas

#### Scenario: El mes en curso no mira hacia adelante (TK-08, criterio 10)
- **GIVEN** que hoy está dentro del mes pedido y el historial tiene una corrección con fecha posterior
- **WHEN** se pide el reporte
- **THEN** `correcciones_posteriores` es `false` en todos los renglones

### Requirement: Reporte rápido con un año de datos

El reporte DEBE (MUST) responder en menos de 1 segundo con un año de datos, también el del mes más viejo. El del mes anterior DEBE (MUST) usar `brin_movimiento_fecha`, y la búsqueda de las correcciones posteriores NO DEBE (MUST NOT) recorrer `movimiento` completo. El número de consultas NO DEBE (MUST NOT) depender de los renglones.

#### Scenario: Un año de datos (HU-04; TK-08, criterio 15)
- **GIVEN** 175,200 Movimientos en 365 días
- **WHEN** se pide el mes en curso, el anterior y el de hace un año, de todas las Entidades y de una
- **THEN** cada reporte tarda menos de 1 segundo
- **AND** el del mes anterior usa `brin_movimiento_fecha`, y buscar las correcciones no recorre `movimiento` completo

#### Scenario: Sin consultas por renglón (TK-08, criterio 16)
- **WHEN** se pide el reporte de todas las Entidades, y después el de una
- **THEN** se hacen 3 consultas, y 4 con una Entidad, sin importar cuántos renglones haya

### Requirement: Pantalla del reporte mensual

La pantalla `/reportes/mensual/` DEBE (MUST) mostrar las cifras de `reporte_mensual` para el mes, el año y la Entidad elegidos, con tabla en el escritorio y tarjetas en el celular. Sin mes ni año, DEBE (MUST) abrir el mes anterior, medido en la hora del hogar. Un filtro inválido o un mes que aún no comienza DEBE (MUST) dar un aviso y ningún reporte. Con HTMX, los filtros DEBEN (MUST) cambiar solo el reporte y la URL.

#### Scenario: Reporte de septiembre de una residente (HU-04; TK-09, criterio 2)

- **GIVEN** el mock y la sesión de "consulta.demo"
- **WHEN** abro el reporte de septiembre de 2026 de María Guadalupe Hernández López
- **THEN** veo Atorvastatina 0 + 30 − 29 = 1 y Metformina 0 + 60 − 58 = 2
- **AND** sus bajas dicen "Consumo / administración"
- **AND** cada título corresponde a su cifra, en la tabla y en las tarjetas

#### Scenario: Todas las Entidades, con las pérdidas del mes (HU-04; TK-09, criterio 5)

- **WHEN** abro el reporte de septiembre de 2026 sin elegir Entidad
- **THEN** salen el Hogar, María, José Luis y Carmen, en ese orden
- **AND** en el Hogar, Aspirina Protect tiene 2 de baja por "Merma" y Tempra da 0 + 24 − 24 = 0 por "Caducidad"
- **AND** Paracetamol del Hogar muestra 20 enviadas, y el de Carmen, 20 recibidas

#### Scenario: Transferencia y rotura de octubre (HU-04; TK-09, criterio 5)

- **WHEN** abro el reporte de octubre de 2026 sin elegir Entidad
- **THEN** Losartán del Hogar da 30 − 10 enviadas = 20, y el de José Luis, 0 + 10 recibidas = 10
- **AND** Omeprazol del Hogar da 60 − 1 por "Rotura" = 59
- **AND** Tempra no aparece

#### Scenario: Un Residente que ya no está (HU-04; TK-09, criterio 6)

- **GIVEN** que María está egresada o fallecida
- **WHEN** abro el reporte de septiembre de 2026
- **THEN** su nombre lleva "(egresado)" o "(fallecido)", en la tabla, en las tarjetas y, si la elegí, en el encabezado

#### Scenario: La API devuelve lo mismo que la pantalla (HU-04; TK-09, criterio 7)

- **WHEN** consulto el mismo mes y la misma Entidad en `GET /api/v1/reportes/mensual` y en la pantalla
- **THEN** los números y el orden son los mismos

#### Scenario: Abre el mes anterior (HU-04; TK-09, criterio 8)

- **WHEN** abro `/reportes/mensual/` sin mes ni año
- **THEN** veo el reporte del mes anterior, de todas las Entidades
- **AND** los filtros dicen lo mismo que el reporte
- **AND** a las 23:59 del 31 de diciembre en el hogar, el mes anterior es noviembre, aunque en UTC ya sea enero

#### Scenario: Mes en curso (HU-04; TK-09, criterio 9)

- **WHEN** abro el reporte del mes de hoy
- **THEN** veo "Saldo a la fecha" con la fecha y la hora en que se generó
- **AND** el reporte de un mes terminado no lleva esa marca

#### Scenario: Mes que aún no comienza (HU-04; TK-09, criterio 9)

- **WHEN** pido el reporte de enero de 2100
- **THEN** veo "El mes aún no comienza." y ningún reporte

#### Scenario: Un filtro inválido (TK-09, criterio 10)

- **WHEN** pido un mes, un año o una Entidad inválidos, o solo el mes o solo el año
- **THEN** veo "Elige un mes de la lista.", "Escribe un año de 2020 a 2100." o "Esa entidad no existe."
- **AND** no hay reporte ni botón "Imprimir"
- **AND** con el año 1999 o vacío, el aviso también sale en el navegador

#### Scenario: Cambiar un filtro sin recargar (TK-09, criterio 11)

- **WHEN** cambio el mes, el año o la Entidad
- **THEN** cambian solo el reporte y la URL
- **AND** "Atrás" vuelve al reporte anterior, con sus filtros
- **AND** sin JavaScript, el botón "Ver" envía los filtros

#### Scenario: El reporte en el celular (HU-04; TK-09, criterio 12)

- **GIVEN** una ventana de 390 × 844
- **WHEN** abro el reporte
- **THEN** veo tarjetas, sin desplazamiento horizontal
- **AND** cada filtro e "Imprimir" miden al menos 44 px de alto

#### Scenario: Sin consultas por renglón (TK-09, criterio 17)

- **WHEN** el reporte tiene más renglones
- **THEN** la pantalla hace el mismo número de consultas

#### Scenario: De los formularios al reporte (TK-09, criterio 19; integración, escenario 13)

- **GIVEN** que "operador.demo" registró en los formularios una entrada de 7.5 Eutirox a Carmen, una baja de 2 por rotura y la corrección de la baja
- **WHEN** "consulta.demo" abre el reporte del mes de hoy
- **THEN** Eutirox de Carmen da 33 + 9.5 − 2 = 40.5, con "Incluye correcciones"
- **AND** el saldo final es la Existencia, y `v_conciliacion_existencia` queda vacía

### Requirement: Permisos y caché de la pantalla del reporte

La pantalla DEBE (MUST) pedir sesión e `inventario.view_movimiento`, que tienen los 2 grupos: sin sesión lleva al login y después vuelve; sin el permiso responde `403`. NO DEBE (MUST NOT) aceptar `POST`, y tanto la pantalla como la redirección al login DEBEN (MUST) llevar `no-store`.

#### Scenario: Sin sesión (HU-04; TK-09, criterio 1)

- **WHEN** abro `/reportes/mensual/` sin sesión
- **THEN** me lleva al login
- **AND** al entrar, vuelvo al reporte

#### Scenario: Los 2 grupos y un usuario sin grupo (HU-04; TK-09, criterio 1)

- **WHEN** "operador.demo" o "consulta.demo" abre la pantalla
- **THEN** ve el reporte
- **AND** un usuario sin grupo recibe `403`
- **AND** un `POST` recibe `405`

#### Scenario: Nada se guarda ni va en línea (TK-09, criterio 16)

- **WHEN** abro la pantalla, con sesión o sin ella
- **THEN** la respuesta lleva `no-store`
- **AND** la página no tiene JavaScript ni estilos en línea

### Requirement: Leyendas de correcciones en la pantalla

El renglón y el encabezado DEBEN (MUST) mostrar "Incluye correcciones" y "Corregido en un mes posterior" cuando el reporte los marca, por separado o juntas. En la tabla y en las tarjetas, las leyendas DEBEN (MUST) ser las mismas.

#### Scenario: La corrección se ve en el reporte (HU-04; TK-09, criterio 3)

- **WHEN** abro el reporte de octubre de 2026 de María
- **THEN** Metformina muestra 2 + 660 − 600 = 62, con 600 de baja por "Corrección de un movimiento"
- **AND** su renglón y el encabezado dicen "Incluye correcciones"
- **AND** Atorvastatina no lleva ninguna leyenda

#### Scenario: Una baja corregida también se marca (HU-04; TK-09, criterio 4)

- **GIVEN** una baja de 5 Eutirox de Carmen por consumo del 10 de noviembre, corregida ese mismo día
- **WHEN** abro el reporte de noviembre de 2026 de Carmen
- **THEN** Eutirox muestra 33 + 5 − 5 = 33 y dice "Incluye correcciones"

#### Scenario: Un Movimiento corregido en un mes posterior (HU-04; TK-09, criterio 4)

- **GIVEN** que la entrada de 30 Eutirox de Carmen del 3 de octubre se corrigió el 10 de noviembre
- **WHEN** abro el reporte de octubre de 2026 de Carmen
- **THEN** Eutirox muestra 3 + 30 = 33
- **AND** el renglón y el encabezado dicen "Corregido en un mes posterior", y no "Incluye correcciones"
- **AND** en noviembre, Eutirox muestra 33 − 30 = 3 y dice "Incluye correcciones"

#### Scenario: Las 2 leyendas (TK-09, criterio 4)

- **WHEN** un renglón lleva las 2 leyendas, o cada una está en un renglón distinto
- **THEN** cada renglón muestra las suyas
- **AND** el encabezado muestra las 2

### Requirement: Hoja impresa del reporte

La hoja DEBE (MUST) ser tamaño carta vertical y usar la tabla, también desde el celular, sin menú, filtros ni botones, con el texto de los renglones a 12 pt y ningún texto por debajo de 10.5 pt. Cada hoja DEBE (MUST) llevar el encabezado y el aviso de confidencialidad; las firmas van una sola vez, en la última. Ningún renglón se parte entre 2 hojas. "Imprimir" DEBE (MUST) abrir el diálogo del navegador sin JavaScript en línea (ADR-0029).

#### Scenario: Imprimir el reporte (HU-04; TK-09, criterio 13)

- **WHEN** abro el reporte de septiembre de 2026 y pulso "Imprimir"
- **THEN** se abre el diálogo de impresión del navegador, una sola vez
- **AND** también después de cambiar un filtro

#### Scenario: Lo que lleva la hoja (HU-04; TK-09, criterio 14)

- **WHEN** imprimo el reporte de septiembre de 2026, desde el escritorio o desde un celular de 390 px
- **THEN** la hoja es carta vertical, usa la tabla y no corta columnas
- **AND** el texto de los renglones mide 12 pt, y ningún texto, menos de 10.5 pt
- **AND** sale en carta aunque el navegador pida otro tamaño
- **AND** no muestra el menú, los filtros ni los botones
- **AND** el encabezado lleva el Hogar, septiembre de 2026, "Todas las entidades", la fecha de generación y mi nombre

#### Scenario: Cada hoja lleva el encabezado y el aviso (HU-04; TK-09, criterio 15)

- **GIVEN** un reporte que ocupa 2 o más hojas
- **WHEN** lo guardo como PDF
- **THEN** cada hoja lleva una vez el encabezado y una vez el aviso
- **AND** las firmas salen una sola vez, en la última hoja, también si quedan solas en ella

#### Scenario: Nada se parte entre 2 hojas (HU-04; TK-09, criterio 15)

- **GIVEN** un reporte que ocupa 2 o más hojas
- **WHEN** lo guardo como PDF
- **THEN** cada renglón sale completo en una sola hoja
- **AND** el nombre de una Entidad no queda solo al final de una hoja

#### Scenario: Un mes sin datos también se firma (TK-09, decisión 8)

- **WHEN** abro el reporte de un mes sin saldo ni Movimientos, de todas las Entidades o de una
- **THEN** dice "No hay saldo ni movimientos registrados en el mes."
- **AND** lleva el botón "Imprimir" y las firmas
