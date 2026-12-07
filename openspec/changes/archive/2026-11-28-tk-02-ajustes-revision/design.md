# Design

## Context

Ver `proposal.md`. Parte de `aa2dcee`: `services.py`, `exceptions.py` y sus 50 tests. Los hallazgos están en el comentario de revisión del PR #3.

## Decisions

1. **M2, segunda comprobación.**
   - `_tiene_correccion(movimiento) -> bool` es un *helper* privado de módulo que hace `Movimiento.objects.filter(corrige_a=movimiento).exists()`.
   - `corregir` lo llama 2 veces: antes de bloquear, para no tocar saldos en el caso normal, y otra vez después de `_bloquear_saldos` y antes de `_aplicar`.
   - En *read committed*, la segunda consulta es una sentencia nueva y ve la corrección que otro confirmó mientras esta esperaba el bloqueo.
   - Los tests deterministas sustituyen `_tiene_correccion` con `monkeypatch`.
   - El `IntegrityError` de `uq_movimiento_corrige` sigue siendo la última barrera (ADR-0012), para el caso en que las 2 comprobaciones lleguen antes del commit del otro.
2. **M1:**
   - `entregado_por` se recorta y no puede pasar de 150 caracteres, el `max_length` del modelo, que se lee de `Movimiento._meta`.
   - `_aplicar` rechaza un saldo final mayor que `CANTIDAD_MAXIMA` con `CantidadInvalida("La cantidad deja el saldo por encima de 99999999.99 dosis.")`.
3. **m3, estado actual.** Dentro de la transacción, antes de validar, se vuelven a leer:
   - `Entidad.objects.select_related("residente").get(pk=...)`;
   - `Medicamento.objects.get(pk=...)`;
   - `MotivoBaja.objects.get(pk=...)`.

   Las instancias releídas son las que se guardan en el Movimiento.

   Sigue habiendo una ventana mínima entre la lectura y el `INSERT`. En ella actúa `tg_movimiento_validar_destino`, la última barrera (ADR-0005). El motivo no tiene *trigger*, y esa ventana se acepta. Bloquear `residente` o `medicamento` con `FOR SHARE` sería más de lo que pide el MVP.
4. **m2, evento después del commit:**
   - `_crear_movimiento` registra el evento con `transaction.on_commit(lambda: logger.info(...))`.
   - En los tests con la transacción envolvente, el evento se comprueba con `django_capture_on_commit_callbacks(execute=True)`.
   - `LOGGING` en `base.py`, con `version 1` y `disable_existing_loggers: False`:
     - un manejador `StreamHandler` a la salida estándar;
     - el logger `apps` en `INFO`, sin propagar a la raíz.
   - `prod.py` y `local.py` lo heredan. Lo comprueba `config/tests/test_registro.py` (marcador `infra`), cargando cada configuración en un subproceso como `test_configuracion.py`.
5. **m5, cantidades.**
   - `bool` (antes que `int`, porque `True` es `int`) y `float` se rechazan con `isinstance`.
   - Se mantiene `Decimal(str(valor))` para texto, `int` y `Decimal`.
   - Hay 3 mensajes:
     - "La cantidad debe ser un número.": no numérico, no finito, `float` o `bool`;
     - "La cantidad debe ser mayor a 0 y tener máximo 2 decimales.";
     - "La cantidad no puede pasar de 99999999.99 dosis.".
6. **Nit 6:** `nota = (nota or "").strip() or None` en las 4 operaciones. La nota por defecto de la corrección se mantiene.
7. **Nit 1, punto final:** se mantiene el punto final de los mensajes, como el de `MedicamentoAdmin` ("No se puede dar de baja: hay existencias de este medicamento."; TK-01, decisión 13). El texto de HU-01 aparece completo dentro del mensaje: los tests lo buscan con `match` y comparan además la igualdad exacta con el punto.
8. **m1, pruebas:**
   - Con `Barrier`:
     - 2 entradas simultáneas al mismo saldo, que detectan una actualización perdida;
     - una corrección y una baja simultáneas sobre el mismo saldo;
     - 2 transferencias hacia una fila nueva, que fallan con `get_or_create`.
   - El test de *deadlocks* lanza sus 20 hilos con `Barrier(20)`.
   - Que se quite `order_by("entidad_id")` no se puede detectar de forma fiable: `FOR UPDATE` sobre `ix_existencia_med_entidad` ya recorre las filas en ese orden. Queda como límite aceptado, anotado en el *docstring* del test, y lo cubre la revisión de código (ADR-0014).
9. **El *nit* 5 de la revisión no aplica.** `Now()` de Django en PostgreSQL es `STATEMENT_TIMESTAMP()` (TK-01, guía, sección 5), no el `now()` del inicio de la transacción. La prueba de m4 lo deja fijado.

## Risks / Trade-offs

- [Volver a leer agrega 1 a 3 consultas por operación] → con 1 a 3 usuarios es despreciable.
- [`on_commit` en una transacción anidada] → Django lo ejecuta al confirmar la transacción más externa, que es lo que se busca.

## Migration Plan

Sin migraciones.
