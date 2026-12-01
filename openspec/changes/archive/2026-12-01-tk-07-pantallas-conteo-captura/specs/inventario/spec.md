## ADDED Requirements

### Requirement: Los POST comprueban el token CSRF

Cada `POST` de las pantallas (los 3 formularios de Movimientos, la corrección, iniciar un conteo, la captura, agregar y el cierre) DEBE (MUST) rechazar con `403` una petición sin el token CSRF, y aceptar la que trae el token que dibuja su propio formulario.

#### Scenario: CSRF real en los 8 POST (TK-04, *nit* 6; TK-07, criterio de aceptación 16)

- **GIVEN** un cliente que sí comprueba el CSRF, con la sesión de "operador.demo"
- **WHEN** envía cada uno de los 8 `POST` sin token
- **THEN** la respuesta es `403`
- **AND** con el token leído del `<form>` de su página, la respuesta es la normal (`200` o `302`)

### Requirement: Mensajes de error en rojo

Los mensajes de error que una pantalla deja para la siguiente (por ejemplo, el de un conteo que otro usuario cerró) DEBEN (MUST) mostrarse en rojo y con `role="alert"`; los demás mensajes siguen con `role="status"`.

#### Scenario: El mensaje del conteo cerrado (TK-07, revisión de `f064942`, m9)

- **GIVEN** que otro usuario cerró el conteo 2
- **WHEN** capturo un renglón y la pantalla me lleva al detalle
- **THEN** el mensaje "El conteo #2 está cerrado y ya no se puede modificar." va en rojo (`alert-danger`) y con `role="alert"`

## MODIFIED Requirements

### Requirement: Menú de Movimientos según el permiso

El menú DEBE (MUST) mostrar "Historial" con `inventario.view_movimiento` y el desplegable "Registrar" ("Registrar entrada", "Transferencia" y "Baja") solo con `inventario.add_movimiento`, sin JavaScript en línea. La barra DEBE (MUST) quedar colapsada por debajo de 1200 px y caber en una línea desde ahí, también con un nombre de usuario largo; a 390 px, cada entrada del menú abierto DEBE (MUST) medir al menos 44 px.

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
