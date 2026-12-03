## MODIFIED Requirements

### Requirement: Menú de Movimientos según el permiso

El menú DEBE (MUST) mostrar "Historial" y "Reporte" con `inventario.view_movimiento` y el desplegable "Registrar" solo con `inventario.add_movimiento`, sin JavaScript en línea. La barra DEBE (MUST) quedar colapsada por debajo de 1200 px y caber en una línea desde ahí; un nombre de usuario largo DEBE (MUST) usar el espacio libre y recortarse solo si no cabe. A 390 px, cada entrada del menú abierto DEBE (MUST) medir al menos 44 px.

#### Scenario: Menú de cada grupo (TK-04, descripción técnica 7)

- **WHEN** "operador.demo" abre una pantalla
- **THEN** el menú muestra "Historial", "Registrar entrada", "Transferencia" y "Baja"
- **AND** para "consulta.demo" muestra "Historial" y ninguno de los otros 3

#### Scenario: El menú en una línea o colapsado (TK-04, *nit* 6; TK-07, decisión 6)

- **GIVEN** la sesión de "operador.demo"
- **WHEN** la ventana mide 768, 991 o 1199 px de ancho
- **THEN** se ve el botón del menú y no sus entradas
- **AND** a 1200, 1280 y 1400 px la barra mide lo mismo que con una sola línea, con "Registrar", "Conteos", "Administración", el nombre y "Cerrar sesión"
- **AND** el desplegable "Registrar" abre "Registrar entrada", "Transferencia" y "Baja"

#### Scenario: El menú en el celular (revisión de `db36a5b`, *nit* 3)

- **GIVEN** un viewport de 390 × 844 y la sesión de "operador.demo"
- **WHEN** abro el menú y el desplegable "Registrar"
- **THEN** el botón del menú, cada entrada, "Registrar", sus 3 opciones y "Cerrar sesión" miden al menos 44 px de alto

#### Scenario: Un nombre de usuario largo (revisión de `db36a5b`, *nit* 4)

- **GIVEN** la sesión de un usuario de *Lectura y escritura* con un nombre completo de 40 caracteres
- **WHEN** la ventana mide 1200, 1280 o 1400 px
- **THEN** la barra mide lo mismo que con una sola línea
- **AND** el nombre completo sigue en la página, aunque se vea recortado

#### Scenario: La entrada "Reporte" (TK-09, criterio 18)

- **WHEN** "operador.demo" o "consulta.demo" abre una pantalla
- **THEN** el menú muestra "Reporte"
- **AND** un usuario sin grupo no la ve

#### Scenario: El nombre usa el espacio libre (TK-09, criterio 18)

- **GIVEN** la fuente DejaVu Sans y la sesión de "operador.demo"
- **WHEN** la ventana mide 1400 px
- **THEN** el nombre se ve completo
- **AND** con un nombre de 40 caracteres, la barra sigue en una línea a 1200 px
