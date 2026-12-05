# Design · Ajustes de la revisión de TK-10

## Context

Ver proposal.md (Why). `_errores_de_campo` deja el primer error de cada entrada de `detail`, y los errores sin campo llegan como una sola entrada, `non_field_errors`. El test de la búsqueda única solo reconoce `__contains`, `__icontains`, `Contains` e `IContains`.

## Goals / Non-Goals

**Goals:** no perder errores sin campo; que las salvaguardas vean las copias de la búsqueda escritas de otra forma.

**Non-Goals:** errores anidados (V2), cambiar `openapi.yaml` o la búsqueda.

## Decisions

1. **El recorte no aplica a `non_field_errors`,** que no es un parámetro. Alternativa descartada: quitar el recorte, porque el requisito pide un error por parámetro.
2. **El detector se amplía con más nombres,** no con una revisión del SQL de todas las consultas. Alternativa descartada: capturar el SQL de toda la suite, lento y difícil de leer. Sigue siendo una red: una copia muy rebuscada puede pasar.
3. **Que el resultado se use se prueba sustituyendo `medicamentos_por_texto`** por una búsqueda vacía en `catalogo.selectors` y en `inventario.selectors`. Así se prueba el comportamiento, no solo que el nombre aparezca.
4. **Los casos límite se quedan como están** y se fijan con tests: el comportamiento es el de DRF, igual que en `GET /existencias`.

## Risks / Trade-offs

- [Un archivo legítimo usa `.execute()` o `__startswith`] → el test lo señala, y el ticket que lo agregue suma su archivo a la lista.
- [Los tests nuevos nacen en verde, salvo el de M2] → se validan rompiendo el código a propósito.

## Migration Plan

No hay migraciones. Para volver atrás, basta con revertir el commit.
