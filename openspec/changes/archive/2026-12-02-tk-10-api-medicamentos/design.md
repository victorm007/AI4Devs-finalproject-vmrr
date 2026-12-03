# Design · TK-10

## Context

Ver proposal.md (Why). La base de la API (sesión, errores, paginación y `no-store`) es la de TK-05 (punto 20). La búsqueda que se mueve está en `apps/inventario/selectors.py`. El índice `ix_medicamento_nombre_trgm` es parcial (`WHERE activo`). El código de referencia es el de `docs/tickets/TK-10-api-medicamentos.md`, secciones 2 y 3, que ya se ejecutó en una copia del repositorio.

## Goals / Non-Goals

**Goals:** una sola búsqueda por texto con 3 consumidores; que un cambio que la vuelva lenta falle en cada PR; Existencias igual que antes, con sus tests sin editar.

**Non-Goals:** un índice para los dados de baja, Swagger UI (TK-13), Problem Details en rutas desconocidas y errores anidados (V2).

## Decisions

Las 11 decisiones de la guía (sección 0.6) siguen vigentes. Las que fijan la forma del código:

1. **La búsqueda vive en `catalogo/selectors.py`,** con un argumento `activo`. Alternativa descartada: copiarla, porque las 2 copias divergirían. `catalogo/selectors.py` no importa de `inventario`; por eso `normalizar` va a `apps/expresiones.py`.
2. **`UNION` de 2 ramas, cada una con `activo` y `f_unaccent(lower(...))`** (ADR-0017). Alternativa descartada: un `OR`, que impide usar los 2 índices trigram.
3. **Con `activo=False`, la rama del nombre no usa su índice.** Se acepta: el catálogo tiene cientos de Medicamentos. Alternativa descartada: otro índice (ADR-0018).
4. **Orden con desempate:** `sin_acentos("nombre_comercial")`, `concentracion` e `id`; o `creado_en` e `id`. Sin el `id`, la paginación podría repetir o saltar renglones.
5. **`activo` lleva `default=True`.** Sin él, DRF no agrega el campo a los datos validados.
6. **`q` y `validate_q` pasan a `ConsultaConTexto`,** de la que heredan las 2 consultas. Con varios errores, el de `q` sale antes que los de los ids: el contrato no fija ese orden.
7. **Un solo error por parámetro,** en `_errores_de_campo`: el primero de la lista, o el único si no viene en lista.
8. **La búsqueda se mueve primero, sin cambiar nada más** (paso 1), con los tests de antes en verde.

## Risks / Trade-offs

- [La búsqueda se vuelve lenta y ningún test de resultados lo nota] → las 5 salvaguardas de la guía, sección 0.4; 2 corren en cada PR.
- [`catalogo` e `inventario` se importan uno al otro] → `normalizar` en `apps/expresiones.py` y un test de las importaciones.
- [Un Medicamento sin principios activos incumple `minItems: 1`] → límite aceptado: el panel lo impide y es la única vía de alta; un test fija que sale con la lista vacía.
- [Los `lento` no corren en los PR] → se corren a mano antes y después.

## Migration Plan

No hay migraciones ni dependencias. Para volver atrás, basta con revertir el commit.
