# Design · ajustes de la revisión de `f734e86`

## Context

Ver proposal.md. El código es el de `tk-05-api-existencias` (archivado). El único cambio de producción está en `apps/api/errores.py`.

## Goals / Non-Goals

**Goals:** corregir M1 y que cada requisito tenga un test que falle si se rompe.

**Non-Goals:** preparar la API V2 (M2 y M4) y hacer más estricta la lectura de enteros.

## Decisions

1. **M1: `400 VALIDACION` con el `detail` "La petición no es válida." y sin `errores`.** El esquema `Problema` no exige `errores`, y aquí no hay un campo culpable. El mensaje es fijo: el de la excepción no sale. No se registra un error, porque la falla es de la petición. Se descartó devolver `None` para que Django conteste: daría una página HTML y no Problem Details (ADR-0019).
2. **M3: el test compara todos los textos simples del catálogo de Django** (`es_MX` y, si falta, `es`) con lo que traduce la aplicación. Comprobado al planear: son 312 textos, hoy ninguno difiere, y los que cambia `rest_framework` son 5. Nace en verde.
3. **M5: el test lee `docker compose config`** con `compose_config`, que ya existe en `tests/test_compose.py`. No levanta nada. Nace en verde.
4. **M6: se documenta, no se cambia.** La guía de TK-05 (decisión 7) ya acepta `1_0` y los dígitos de otros alfabetos, porque el resultado es un entero válido. Se agregan ahí `+5` y `5.0`, que un parámetro repetido toma el último valor (así lee Django la URL) y que un id de solo espacios da `400`. Se descartó una expresión estricta: rechazaría peticiones inocuas y cambiaría una decisión cerrada.
5. **M7: se completa el test que ya lanza la excepción.** Lee el registro, lo pasa por el manejador real de `apps` y comprueba la misma referencia, el tipo, la pila y que no salga el nombre. El caso de `test_errores.py` se queda.
6. **M2 y M4 a la V2.** Un fallo de CSRF no puede ocurrir mientras el `405` vaya antes. TK-10 y TK-08 solo tienen parámetros sueltos, así que no hay errores anidados. El formato del campo anidado (`principios_activos_ids[0]`) se fija cuando exista el primero.

## Risks / Trade-offs

- [Un `SuspiciousOperation` lanzado por código propio saldría como `400` y sin registro] → es lo mismo que hace Django con las pantallas, y la API no lanza ninguno.
- [5 tests nacen en verde] → cada uno se valida con una mutación (tasks.md, 1.3).

## Migration Plan

Sin migraciones. Vuelta atrás: revertir el commit.
