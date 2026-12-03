# Design · TK-08

## Context

Ver proposal.md (Why). La base de la API (sesión, errores y `no-store`) es la de TK-05 (punto 20). El código de referencia es el de `docs/tickets/TK-08-reporte-mensual.md`, secciones 2 y 3, que ya se ejecutó en una copia de `b0e8f8c`.

## Goals / Non-Goals

**Goals:** un solo cálculo para la API y la pantalla; cifras que siempre cuadran; un reporte que no se vuelve más lento con los años.

**Non-Goals:** la pantalla y la impresión (TK-09), índices nuevos y medir el historial o los conteos.

## Decisions

Las 17 decisiones de la guía (sección 0.6) siguen vigentes. Las que fijan la forma del código:

1. **El saldo se calcula hacia atrás:** la Existencia de hoy menos lo que pasó después. Decidido por el dueño del producto. Alternativa descartada: sumar desde el primer Movimiento, porque cada año sería más lento.
2. **SQL escrito a mano,** con los valores como parámetros. Alternativa descartada: el ORM, que necesitaría varias consultas; entre una y otra podría registrarse un Movimiento y el reporte no cuadraría.
3. **El selector devuelve objetos propios e inmutables,** con los nombres del contrato.
4. **`hoy` es un argumento del selector,** no un parámetro de la API. `generado_en` es siempre la hora real.
5. **Las correcciones posteriores se buscan solo por fecha;** PostgreSQL elige el índice (ADR-0018). En el mes en curso no se buscan.
6. **Una Entidad que no existe da `404`; una que no tuvo nada en el mes, `200` con la lista vacía.** Si además el mes no comienza, gana el `400`.
7. **La API pide solo sesión** (sección 4.2 del readme). `view_movimiento` lo pedirá la pantalla.
8. **`campo_dosis()` usa 14 dígitos:** con 10, una suma grande del mes daría un `500`. En el contrato, las sumas usan `TotalDelMes`, sin máximo; los 2 saldos conservan el de `Saldo`.
9. **El mes futuro se avisa cuando los demás parámetros están bien,** porque depende de la fecha de hoy y lo decide el selector.

## Risks / Trade-offs

- [Una cifra sale mal sin que se note] → el mock, el invariante en cada renglón y los cambios malos de la guía, sección 3.5.
- [El mes se corta en UTC] → `inicio_del_dia()` y los tests de frontera.
- [La Existencia no cuadra con los Movimientos, y el reporte tampoco] → lo vigila `v_conciliacion_existencia` (ADR-0011).
- [Los `lento` no corren en los PR] → se corren a mano al cerrar, con su salida en el PR.

## Migration Plan

No hay migraciones ni dependencias. Para volver atrás, basta con revertir el commit.
