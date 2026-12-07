# Tasks

## 1. Tests en rojo

- [x] 1.1 Con `test-writer`, actualizar `app/apps/inventario/tests/test_concurrencia.py`:
  - la espera del bloqueo en las 4 operaciones (menor 1);
  - los *docstrings*.
- [x] 1.2 Con `test-writer`, actualizar `app/apps/inventario/tests/test_services.py`:
  - el SQL del bloqueo y el orden del `INSERT` (menor 2);
  - la relectura en `transferir`, las notas en `transferir` y en `corregir`, y la nota por defecto (menor 4);
  - la hora estricta (menor 5);
  - el evento con `caplog`;
  - los *docstrings*.
- [x] 1.3 Con `test-writer`, actualizar `app/config/tests/test_registro.py`: los identificadores en la salida y la propagación. Verificar las tareas 1.1 a 1.3 con `python scripts/verificar.py --corregir`.
- [x] 1.4 Rojo, archivo por archivo, con `dtest`. Los tests nuevos deben fallar por el motivo esperado. Congelar los tests por su huella.

## 2. Implementación

- [x] 2.1 `config/registro.py` y `LOGGING` en `base.py`. Verificar con `dtest config/tests/test_registro.py -q`.
- [x] 2.2 `services.py`:
  - la lectura del motivo `CORRECCION` antes del bloqueo;
  - el *docstring* de la rama `IntegrityError`.

  Verificar con `dtest apps/inventario -q`.

## 3. Cierre

- [x] 3.1 Verde con la huella intacta:
  - `sha256sum -c`;
  - la suite del CI con cobertura;
  - la cobertura de `services.py` y `exceptions.py`;
  - 20 corridas seguidas de `test_concurrencia.py`;
  - sin `select_for_update()`, la prueba del bloqueo falla en las 4 operaciones.
- [x] 3.2 Documentación (menor 6):
  - el readme: la ficha de TK-02 y la tabla de archivos, con su anexo en `06-tickets-trabajo.md`;
  - la guía de TK-02;
  - `docs/tickets/pendientes.md`.

  Verificar con `git diff --stat`.
- [x] 3.3 Definición de hecho:
  - `python scripts/verificar.py`;
  - `dj makemigrations --check --dry-run`;
  - el escaneo de secretos con 0 hallazgos.

## Workflow follow-up

- Commit y push solo cuando el usuario los pida.
- Ejecutar `/openspec-verify-change` y `/openspec-archive-change tk-02-ajustes-revision-2`, sincronizando las specs.
