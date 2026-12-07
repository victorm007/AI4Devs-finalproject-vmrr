# Design · ajustes de la revisión acotada de `587f388`

## Context

Ver proposal.md. El código es el de `tk-07-ajustes-revision-2` (archivado). El único cambio de producción es el texto que devuelve `resumen_de_lo_registrado`; lo demás son tests y documentación.

## Decisions

1. **"Movimientos registrados: {suma} de {|diferencia|} dosis · …"** reemplaza a "Registrado: …". Nombra la fuente (los Movimientos con la nota) y no choca con "Registradas: 33", que es la foto del saldo. Se descartaron 2 alternativas: "Dado de baja", que no sirve para un sobrante resuelto con una entrada, y "Resuelto", que sugiere que el renglón se marca como resuelto, algo fuera de alcance.
2. **El test de N6** fija que la respuesta normal de la captura con HTMX no construye un `CapturaForm`: con `monkeypatch` sobre `CapturaForm.__init__` cuenta las instancias y espera como máximo 1, la del formulario que valida el `POST`. El control es una captura con `habia_error`, que construye una más para el `<form>` limpio. Es un detalle interno sin escenario en la spec, igual que el *nit* que lo pidió.
3. **El sobrante con una baja** es un escenario nuevo bajo "Resolver una diferencia desde el renglón". Fija que `resuelto_con` filtra por tipo también en el sobrante.
4. **El escenario 9** guarda la baja por la URL del renglón, que ya trae `siguiente`. Espera `302` a `/conteos/2/` y comprueba el resumen en el detalle.
5. **El límite de la recaptura (menor 7) se acepta y se documenta.** La suma cuenta los Movimientos desde el inicio del conteo, porque `detalle_conteo` no guarda cuándo se capturó el renglón. Si se recaptura después de una baja, la baja se sigue contando contra la nueva foto, y con diferencia 0 desaparecen "Ya registrado" y "Movimientos del período". Resolverlo pide una columna nueva con la hora de captura y una migración. Pasa a `pendientes.md`, como mejora de TK-12 o de la V2.
6. **N2:** la revisión tiene razón. Un bloque `MODIFIED` reemplaza los escenarios, así que se podía renombrar el escenario. Aquí no se renombra, porque cambiaría su referencia en los tests y en el transcript sin otro beneficio. Se corrige la justificación en `pendientes.md`.
7. **TK-12 y el modo con referencia van al backlog:** una fila nueva en la tabla de tickets de la sección 6 del readme, marcada como fuera del MVP. No suma a los 66 puntos. Su paso va al final del "Orden de ejecución" y se anota en `pendientes.md`.
8. **El menú con un nombre largo falla en el CI** (`test_menu_con_un_nombre_largo`, desde `d54807e`). A 1200 px la barra mide 68 px y no 56. El *job* `e2e` corre en `ubuntu-latest`, donde `system-ui` resuelve a una fuente más ancha (DejaVu Sans) que la de la imagen local (WenQuanYi o Liberation). El nombre recortado a `14rem` ya no deja lugar al resto de la barra. **Arreglo:** "Cerrar sesión", que era lo que se partía, lleva `text-nowrap`, y el nombre se recorta a `10rem` (160 px). Ese ancho deja entero "Jorge Salinas Pérez" (152 px en DejaVu) y unos 58 px libres a 1200 px con un nombre de 40 caracteres. Cada cambio por sí solo deja la barra en 56 px; con los 2 queda margen. El test no cambia. **Rojo y verde en local:** se instala `fonts-dejavu-core` en caliente en el contenedor `web`, sin tocar la imagen. La prueba definitiva es el CI después del *push*.

## Risks / Trade-offs

- [Cambiar un texto visible hace fallar los tests que lo comparan] → se reescriben en el mismo ciclo y se vuelven a congelar.

## Migration Plan

Sin migraciones. Vuelta atrás: revertir el commit.
