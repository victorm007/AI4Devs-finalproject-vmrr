# La demo es la instalación de desarrollo, con el mock (HB-10, parte C; ADR-0030)

**Historia:** — (habilitador de EP-01) · **Ticket:** HB-10 · **Épica:** EP-01

## Why

La demo es para revisores, que necesitan seguir el guion con el mock y además correr las pruebas. Con ADR-0026, la demo usa la imagen y la configuración de producción (`config.settings.prod`, `INSTALAR_DEV=false`, `DB_OWNER_CREATEDB=false`): no trae pytest ni Playwright y no puede crear la base de tests. [ADR-0030](../../../docs/adr/0030-demo-como-instalacion-de-desarrollo.md) supersede ese punto: la demo es la instalación de desarrollo de la sección 1.4 del readme, con el Hogar de la demo y el mock.

## What Changes

- **La máquina de la demo** (guía de HB-10, paso 15) usa el `.env` de `.env.example`: `config.settings.local`, `INSTALAR_DEV=true` y `DB_OWNER_CREATEDB=true`. Solo cambian las 3 contraseñas, `SECRET_KEY` y `NGINX_IP=127.0.0.1`. Se mantienen el Hogar de la demo, el mock, sin respaldos ni cron, el candado y los volúmenes separados.
- **La comprobación** cambia `check --deploy`, que queda para el servidor del hogar (parte B), por `make test` y `make e2e`.
- **La demo de `Ubuntu-prueba`** pasa al `.env` de desarrollo y se comprueba con `make reset && make mock`, `make test`, `make e2e` y los puertos de nginx.
- **Documentación:** ADR-0030 (con ADR-0026 supersedido en parte y el índice), readme (secciones 1.4, 2.4 punto 5, 2.6 y la ficha de HB-10), la guía de HB-10 (Estado, paso 15 y sección 5, punto 8), `.env.example` (solo el comentario), la nota de la guía de HB-01, `CLAUDE.md`, los *docstrings* de `config/settings/local.py` y `prod.py`, el transcript de la fase y la descripción del PR #3. Reemplaza la "opción B" (documentar 2 instalaciones), que no llegó a un commit.

No cambia el comportamiento de `app/`, `db/`, `nginx/`, `docker-compose.yml`, el `Makefile` ni `scripts/`. El candado ya deja pasar `config.settings.local` con el Hogar de la demo, y `.env.example` ya trae los valores de desarrollo. Es configuración de un equipo (CLAUDE.md, "Excepción de TDD"), sin rojo de pytest.

**Fuera de alcance:** la parte B; la unión del PR #3 a `main`; y la otra WSL del ensayo del usuario (`Ubuntu-prueba-2`), que queda detenida con su demo de producción.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `infraestructura`: el requisito "Demo en una máquina local" cambia la configuración de la demo y su comprobación.

## Impact

- `openspec/specs/infraestructura/spec.md`: el requisito "Demo en una máquina local".
- Documentación listada arriba; ningún código de producción.
