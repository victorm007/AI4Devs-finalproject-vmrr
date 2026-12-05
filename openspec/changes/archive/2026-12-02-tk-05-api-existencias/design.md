# Design · TK-05

## Context

Ver proposal.md (Why). El selector `buscar_existencias` (TK-03, punto 9) ya trae el `select_related` y el orden, y el ORM acepta un id donde espera una instancia. Los errores del registro salen sin el mensaje de la excepción (`FormatoConDatos`, HB-10). El código de referencia es el de `docs/tickets/TK-05-api-existencias.md`, secciones 2 y 3, que nunca se ha ejecutado. No hubo cambios de infraestructura después de `eb44355`, salvo la línea de `conteos` en `config/urls.py` (TK-07).

## Goals / Non-Goals

**Goals:** una base que TK-10 y TK-08 reutilicen sin copiar; que la API y la pantalla no puedan dar cosas distintas; tests de contrato que de verdad puedan fallar.

**Non-Goals:** traducir excepciones de dominio (V2), Swagger UI (TK-10) y responder Problem Details en rutas desconocidas de `/api/v1/` (límite aceptado).

## Decisions

Las 16 decisiones de la guía (sección 0.6) siguen vigentes. Las que fijan la forma del código:

1. **`401` con `WWW-Authenticate: Session realm="api"`** (`SesionDjango`). DRF responde `403` si la clase de autenticación no da esa cabecera. Alternativa descartada: cambiar el código en el manejador de errores, que separaría el estado de la cabecera que RFC 9110 exige.
2. **`405` en `perform_authentication`.** Es el único punto posterior a la negociación (que `finalize_response` necesita) y anterior a la sesión y al CSRF. Alternativa descartada: `initial` o `dispatch`, que dejan la vista sin `format_kwarg`.
3. **Negociación propia (`SoloJson`)** con un solo renderizador. Alternativa descartada: la de DRF, que da `406` o la API navegable.
4. **Paginación propia** (`PaginacionHogar`), con `pagina` y `por_pagina` en el mismo *serializer* que los filtros. Alternativa descartada: `PageNumberPagination`, que recorta un `por_pagina` de más, da `404` en una página de más y usa otros nombres.
5. **`q` se valida con el mismo `normalizar` del selector** (pendiente de TK-03): se mide lo que de verdad se busca.
6. **El manejador de errores no llama al de DRF.** Cada camino arma su Problem Details, y lo que no reconoce es `500 ERROR_INTERNO` con referencia.
7. **`saldo` sigue siendo `Decimal` hasta el codificador JSON** (`COERCE_DECIMAL_TO_STRING: False`; ADR-0010).
8. **El contrato se monta en `web`** (`./docs/api` en `/docs/api`, `:ro`). Alternativas descartadas: copiarlo a `app/` (2 fuentes de verdad) o en la imagen (queda viejo).

Decisiones propias de este cambio:

9. **Versiones**, las últimas estables el 2 de diciembre de 2026: `djangorestframework==3.18.3` (declara Django 5.2), `jsonschema==4.26.0` y `PyYAML==6.0.4`.
10. **3 comprobaciones más que la guía.** `test_parametros_invalidos` comprueba en todos sus casos que no se consulta `existencia`: la ficha lo pide y la guía solo lo probaba con `q=lo`. `test_un_parametro_vacio_equivale_a_omitirlo` suma un `q` de solo espacios, que la guía describe sin probarlo. `test_parametros_invalidos` compara también el `detail` con el número de errores ("La petición tiene 3 errores de validación.").
11. **El *docstring* de `test_integracion.py`** nombra TK-05 en la primera línea y suma el párrafo del escenario 10, como los anteriores.
12. **`LOCALE_PATHS` con las traducciones de Django** (`config/settings/base.py`), que el plan no tenía. `rest_framework` trae su propio catálogo en español, y las traducciones de una app instalada ganan a las de Django: 5 textos cambiaban en todas las pantallas ("Este campo es obligatorio." pasaba a "Este campo es requerido."), y 8 tests de `inventario` fallaban. Con `LOCALE_PATHS` ningún texto del catálogo `es-mx` cambia respecto al de antes de DRF, y los textos propios de DRF siguen en español. Alternativas descartadas: quitar `rest_framework` de `INSTALLED_APPS` (el readme lo pide ahí) y fijar a mano los 5 textos en cada formulario.

## Risks / Trade-offs

- [Un test de contrato que pasa sin probar nada] → `test_contrato.py` exige que el *helper* rechace un cuerpo, un código y un tipo que no cumplen.
- [La API y la pantalla divergen] → el mismo selector, sin filtros propios en la vista, un test de vista y el escenario 10.
- [Los ids de los principios activos cambian entre tests] → el *fixture* `losartan_id` los busca por nombre.
- [Reconstruir `web` quita las fuentes DejaVu instaladas a mano] → solo las usan las mediciones del menú de TK-07; el CI ya las trae.

## Migration Plan

Reconstruir la imagen y recrear `web` (`make actualizar`). No hay migraciones. Para volver atrás, basta con revertir el commit y repetir `make actualizar`.
