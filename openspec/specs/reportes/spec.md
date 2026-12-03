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
