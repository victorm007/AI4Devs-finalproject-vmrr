# Design · ajustes de la revisión de `d54807e`

## Context

Ver proposal.md. El código es el de la parte 2 de TK-07 (`2026-12-01-tk-07-pantallas-conteo-captura`, archivado). `movimientos_del_conteo` devuelve hoy `{medicamento_id: [ids]}` con cualquier Movimiento de la Entidad que tenga la nota del conteo. `ConteoMixin.fila()` lo usa sin mirar el signo de la diferencia ni el permiso de ver Movimientos.

## Goals / Non-Goals

**Goals:** que la suite falle si se quitan las ramas de carrera, el `400` o un permiso de escritura; que "Ya registrado" no marque como resuelto lo que no resuelve; y que los documentos digan lo que hay.

**Non-Goals:** comparar lo registrado con la diferencia: el renglón muestra cantidades, no decide si está resuelto (HU-03: el conteo es la evidencia, y los Movimientos, su resolución). Tampoco se cambian los servicios, los permisos de los grupos ni ADR-0028.

## Decisions

1. **`movimientos_del_conteo` devuelve `dict[int, list[Resolucion]]`.** `Resolucion` es una *dataclass* congelada de `conteos/selectors.py`, con `movimiento_id`, `tipo` (`Movimiento.Tipo`) y `cantidad` (`Decimal`).
   - **Qué cuenta:** solo las Bajas con origen en la Entidad y las Entradas con destino en la Entidad. Las Transferencias quedan fuera, aunque tengan la nota.
   - **Lo demás no cambia:** la nota, `fecha_hora >= creado_en` y sin corregir. Sigue siendo una consulta.
   - **Alternativa descartada:** devolver solo ids y filtrar por tipo en la vista. Haría falta otra consulta para mostrar la cantidad.
2. **`fila()` elige por el signo:** para un faltante, las `BAJA`; para un sobrante, las `ENTRADA`; para un pendiente o un 0, ninguna. `Fila.resuelto_con` pasa a ser `list[Resolucion]`.
3. **El permiso:** `ConteoMixin.resueltos` devuelve `{}` sin consultar si el usuario no tiene `inventario.view_movimiento`. Así ni se consulta ni se muestra.
4. **La plantilla:** `_resultado.html` dibuja "Ya registrado: #29 (1 dosis)" con el filtro `dosis`, separado por comas si hay más de uno.
5. **N6:** `CapturarRenglonView.capturado` arma la `Fila` sin formulario: `fila(renglon, con_campo=False)`, o un equivalente que no construya un `CapturaForm`.
6. **Los tests de M1** simulan la carrera con `monkeypatch` sobre `apps.conteos.services.capturar_renglon`: el control previo de `post()` deja pasar el conteo abierto, y el servicio lanza `ConteoCerrado` o `CantidadInvalida`. El caso de agregar lanza `DatoInvalido("medicamento", ...)`. El `400` se prueba con datos reales: `abc`, `999`, y Ventolin dado de baja con `ejecutar_sql(..., rol="app_owner")`, que no tiene Existencia del Hogar.
7. **Los tests de M2** crean usuarios sin grupo con permisos sueltos (`Permission`), como `test_permisos_parciales` de la parte 1.
8. **Disputa con un test congelado de la parte 2:** `test_movimientos_del_conteo` y `test_movimientos_del_conteo_en_una_consulta` comparan con `{5: [29]}`. Este cambio los reescribe con la forma nueva, y vuelven a congelarse.

9. **`siguiente` (revisión manual, 1.2; supersede la decisión 1 de TK-07).** `RegistrarMovimientoView.form_valid` redirige a `url_segura(request, request.GET.get("siguiente"))` si es válida y, si no, al historial, como hasta ahora. Llega en la *query* también en el `POST`, porque el formulario se envía a su propia URL, igual que `volver`. `url_para_resolver` agrega `siguiente` con la misma ruta que `volver`. Alternativa descartada: reutilizar `volver`. Las acciones de Existencias y "Corregir" también lo mandan, y cambiaría a dónde va guardar desde esas pantallas.
10. **`resumen_de_lo_registrado(*, diferencia, resoluciones) -> str`** en `conteos_extras.py`, para probarlo sin HTTP y para que TK-11 lo reutilice.
    - **Qué devuelve:** "" si no hay diferencia o no hay resoluciones. Si las hay, "Registrado: {suma} de {|diferencia|} dosis · " seguido de "completo", "faltan {x} por registrar" o "{x} de más", con el filtro `dosis`.
    - **Dónde se usa:** `Fila` lo lleva en `resumen`, y la confirmación del cierre lo recibe en `filas_capturadas` (una `Fila` por renglón capturado).
    - **Permiso:** sin `inventario.view_movimiento`, `resueltos` es `{}` y no hay resumen.

## Risks / Trade-offs

- [Un usuario resuelve un faltante con una Transferencia a otro residente, con la nota] → ya no dice "Ya registrado", porque una Transferencia no da de baja. El Movimiento sigue en el historial y en "Movimientos del período".
- [El requisito "Resolver una diferencia desde el renglón" quedó en 499 caracteres] → cualquier ampliación futura lo parte en 2.

## Migration Plan

Sin migraciones ni dependencias. Vuelta atrás: revertir el commit.
