# ADR-0028 · Captura del conteo en línea: cuadrícula por renglón y guardado sin PRG

- **Estado:** Aceptado
- **Fecha:** 2026-11-30
- **Supersede a:** en parte [ADR-0002](0002-renderizado-en-servidor-con-htmx.md), solo en las pantallas de captura del conteo, en 2 puntos: "*Responsive*: tarjetas `list-group` en el celular y tabla en el escritorio" y "Doble envío en el MVP: después de guardar se redirige (PRG) y el botón de enviar se desactiva".
- **Capabilities afectadas:** `conteos`
- **Fuentes:** `readme.md` §5 (HU-03, requisito no funcional: "un campo numérico por renglón que se guarda al salir del campo") y §6 (TK-07 y criterios de revisión); guía de TK-07 (`docs/tickets/TK-07-pantallas-conteo.md`, secciones 0.3 y 0.4, decisiones 3 y 5); revisión adversarial de `f064942` (PR #3), bloqueante 1 y mayores 1 y 2

## Contexto

HU-03 pide capturar el conteo frente al anaquel, desde el celular, con un campo por renglón que se guarda al salir del campo, sin perder lo capturado si el operador se interrumpe. ADR-0002 fija 2 reglas pensadas para listados de solo lectura y formularios de una sola operación:
- **Tabla en el escritorio y tarjetas `list-group` en el celular**, como 2 bloques de HTML. Con un campo de captura por renglón, cada campo existiría 2 veces: 2 `id` iguales, 2 `<label>` para lo mismo, y al guardar solo se actualizaría una de las 2 copias.
- **PRG y botón desactivado después de guardar.** Una redirección por cada renglón recargaría la página y movería el foco en medio del conteo. Además, la captura es idempotente: sobrescribe el renglón, así que un doble envío deja el mismo resultado.

Además, HTMX 2 solo devuelve el foco a un elemento reemplazado si tiene `id`, y descarta en silencio una petición en cola cuyo elemento ya no está en la página.

## Decisión

En las pantallas de captura del conteo (TK-07):
- **Una cuadrícula por renglón.** Cada renglón es un `list-group-item` con columnas de Bootstrap (`row`, `col-md-*`). En el celular se lee como tarjeta; desde 768 px, las columnas se alinean como una tabla, con una fila de encabezados oculta al lector de pantalla y una etiqueta por celda que en escritorio queda solo para el lector de pantalla. Cada campo existe una sola vez.
- **Guardar sin PRG.** Con HTMX, la captura responde solo el resultado del renglón (registradas, diferencia y acciones) y no reemplaza el `<form>`: el foco, lo escrito y la petición en cola (`hx-sync="this:queue last"`) se conservan. Un error responde el `<form>` con el error en su lugar (`HX-Retarget`), y el foco vuelve al campo. Sin HTMX, la captura sí sigue PRG (`302` al renglón).
- **Sin bloqueo del doble envío en la captura**, porque es idempotente. Iniciar un conteo, agregar un Medicamento y cerrar el conteo siguen las reglas de ADR-0002 (PRG y doble envío bloqueado).
- **Un aviso cuando una petición de HTMX falla** (red, `4xx` o `5xx`), desde un archivo propio en `static/js/`, sin JavaScript en línea: si no, una captura que no se guardó se vería igual que una que sí.

El resto de ADR-0002 sigue vigente: renderizado en el servidor, cero SPA, sin JavaScript en línea, Bootstrap y HTMX desde `static/`, sin desplazamiento horizontal a 390 px y un `<label>` por campo. Los listados de solo lectura del conteo (la lista de conteos y los movimientos del período) siguen con tabla en el escritorio y tarjetas en el celular.

## Alternativas consideradas

- **Tabla y tarjetas, con el campo solo en una de las 2.** Descartada: en el celular la tarjeta necesita el campo, y en el escritorio, la tabla.
- **Una `<table>` que el CSS vuelve tarjetas en el celular.** Descartada: no es la tarjeta `list-group` de las demás pantallas, y a 390 px las celdas de una tabla no se reacomodan bien con un campo y un botón.
- **Reemplazar el renglón completo al guardar.** Descartada por la revisión adversarial de `f064942`: al tabular, el foco cae en `<body>`, y una segunda cifra escrita mientras viaja la primera se pierde.
- **PRG por renglón.** Descartada: recarga la página en cada captura, frente al anaquel y con el celular en la mano.

## Consecuencias

**Positivas:**
- Cada campo existe una vez: `id` únicos, un `<label>` por campo y una sola fuente de lo capturado.
- La captura no pierde ni el foco ni la última cifra, y lo capturado queda en la base en cuanto se sale del campo.
- Un fallo de la red o del servidor no pasa inadvertido.

**Negativas:**
- La captura tiene 3 respuestas distintas: el resultado, el `<form>` con error, y el `<form>` limpio con el resultado fuera de banda tras un error. Cada una necesita su test de vista y su e2e.
- La regla de *responsive* del proyecto tiene una excepción, que el criterio de revisión **Frontend** del readme nombra.
- Aparece el primer JavaScript propio del proyecto (`static/js/avisos.js`), sin cambiar la regla de no tener JavaScript en línea.
