# Registros sin datos personales y estáticos sin caché vieja (HB-10, antes de la parte B)

**Historia:** — (habilitador de EP-01) · **Ticket:** HB-10 · **Épica:** EP-01

## Why

La parte B de HB-10 pone la aplicación con datos reales en el servidor del hogar (ADR-0026). Antes hay que cerrar los pendientes que la parte A dejó fuera porque cambian la aplicación (guía de HB-10, sección 0.5; `docs/tickets/pendientes.md`, sección HB-10), más uno que salió al plantearlos:

- **El registro de Django.** El manejador `consola` de `LOGGING` cuelga de la raíz (TK-02). En producción, `django.request` escribe en la salida del contenedor los errores con su traza completa, y esa traza puede llevar el `DETAIL` de psycopg con valores de una fila, como el nombre de un Residente (LFPDPPP). Con `DEBUG`, además, sale 2 veces. Viene de la revisión acotada de TK-02 (`80a0702`), menor 1.
- **Los registros de acceso.** Los de Gunicorn y nginx anotan la petición con su *query string* y el `Referer`, así que una búsqueda deja su texto en el registro. Salió al plantear el pendiente anterior.
- **La caché de los estáticos.** `nginx` sirve `/static/` con `expires 7d` y sin huella en los nombres, así que una corrección de `app.css` tarda hasta 7 días en llegar a los navegadores. Viene de la revisión de TK-03 (`19ac6cb`), menor 9.

## What Changes

- **`LOGGING` (`app/config/settings/base.py`):**
  - el manejador `consola` pasa de la raíz al logger `apps` (`INFO`, `propagate: True`), y la raíz queda en `WARNING` y sin manejadores;
  - en producción, `django.request` escribe sus errores en la salida de errores con el formateador nuevo `config.registro.FormatoSinDatos`: la ruta, el tipo de cada excepción y su pila, sin el mensaje de las excepciones ni los datos de la petición;
  - con `DEBUG`, el error sale completo una sola vez;
  - los demás registros de Django no salen en producción, y las bibliotecas sin configuración propia avisan por la salida de errores.
- **Gunicorn (`CMD` de `app/Dockerfile`):** `--access-logformat` con el método y la ruta, sin la *query string* ni el `Referer`.
- **`nginx/default.conf`:**
  - `log_format sin_consulta` y `access_log` con él: el método y `$uri`, sin la *query string* ni el `Referer`;
  - `/static/` pasa de `expires 7d` a `expires -1` (`Cache-Control: no-cache`, con revalidación y `304`), sin `add_header`, para heredar las cabeceras de seguridad.
- **Tests:**
  - `app/config/tests/test_registro.py`;
  - `tests/test_nginx.py` (nuevo);
  - `tests/test_dockerfile.py` (nuevo).
- **Fuera de alcance:**
  - `ManifestStaticFilesStorage`: su `collectstatic` falla porque los archivos de `vendor/` apuntan a sus `.map`, que no están en el repositorio;
  - un destino aparte para los errores (correo, archivo o servicio externo);
  - el registro de errores de nginx, que conserva la *query string* en sus líneas de `502`;
  - el resto de la parte B.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `inventario`: el requisito "Registro de eventos sin datos personales" pide que `apps` tenga su propio manejador, siga propagando y escriba cada evento una sola vez.
- `infraestructura`:
  - requisito nuevo "Registro del contenedor sin trazas de Django";
  - requisito nuevo "Registros de acceso sin la query string";
  - "Estáticos servidos por nginx" agrega la revalidación y la herencia de las cabeceras de seguridad.

## Impact

- **Código:**
  - `app/config/settings/base.py`, que heredan `local.py` y `prod.py`;
  - `app/config/registro.py`;
  - `app/Dockerfile`;
  - `nginx/default.conf`.
- **Tests:**
  - `app/config/tests/test_registro.py`;
  - `tests/test_nginx.py` y `tests/test_dockerfile.py` (nuevos);
  - los de `caplog` de `inventario` y `conteos`, sin tocarlos, como regresión.
- **Documentación:**
  - las specs de `inventario` e `infraestructura`;
  - `readme.md` (TK-02, punto 6, y la tabla de `config/settings/base.py`);
  - `CLAUDE.md`;
  - `docs/tickets/pendientes.md` y la sección 0.5 de la guía de HB-10.
- **Puntos de integración:** ninguno cambia de contrato. El evento `movimiento_registrado` sigue igual (TK-02).
- **ADR:**
  - ADR-0026: el despliegue en el servidor del hogar motiva el cambio.
  - ADR-0024: verificador único.
  - Ningún ADR aceptado se contradice.
