# La demo en una máquina local (HB-10, parte C)

**Historia:** — (habilitador de EP-01) · **Ticket:** HB-10 · **Épica:** EP-01

## Why

La entrega del 7 de diciembre de 2026 se presenta con una demo: la misma aplicación que producción, con la misma imagen y `config.settings.prod`, pero con el Hogar de la demo y el dataset mock (readme, sección 2.4, punto 5; ADR-0026). La parte C de HB-10 deja esa máquina lista y comprobada. Es la última pieza del ticket que no depende del servidor real del hogar (readme, sección 6, "Orden de ejecución", paso 5.7).

## What Changes

- **La máquina de la demo** (guía de HB-10, paso 15): la distribución WSL `Ubuntu-prueba` del equipo de desarrollo, con su propio Docker Engine (camino C de la sección 1.4), así que no comparte volúmenes con la instalación de desarrollo, que usa Docker Desktop. Una copia recién clonada del repositorio, con un `.env` de producción salvo lo que la hace demo: `config.settings.prod`, `INSTALAR_DEV=false`, `DB_OWNER_CREATEDB=false`, contraseñas y `SECRET_KEY` generadas, `HOGAR_NOMBRE=Hogar Gerontológico Demo`, `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` de `.env.example`, `NGINX_IP=127.0.0.1` y sin `RESPALDO_*`.
- **El guion de la sección 3.4 del readme:** sin el paso de las pautas, que no tienen pantallas ni `/admin/` en el MVP (HB-07), y con pasos para el reporte mensual y su hoja impresa (TK-09), la hoja impresa del conteo cerrado (TK-11) y la API (TK-05).
- **Antes de cada demo:** `make reset && make mock` la deja como nueva, con el guion de la sección 3.4 del readme.
- **Verificación** con los comandos de la sección 5 de la guía (punto 8), más la negativa del candado con otro nombre de Hogar y con `RESPALDO_DESTINATARIO`, los puertos publicados solo en `127.0.0.1` y el login por HTTPS sin `-k`.
- **Documentación:** el estado de la parte C en la guía de HB-10, la ficha y el avance del readme (sección 6), `CLAUDE.md`, `docs/tickets/pendientes.md` y el transcript de la fase.

No cambia código de `app/`, `db/`, `nginx/`, `docker-compose.yml`, el `Makefile` ni `scripts/`: es la configuración de un equipo (CLAUDE.md, "Excepción de TDD"), sin rojo de pytest.

**Fuera de alcance:** la parte B (el servidor real del hogar); la unión del PR #3 a `main` y la línea `git checkout final-project-vmrr` del readme (pendiente "Entrega", 7 de diciembre de 2026); la grabación del guion para quien evalúe a distancia (paso 15.8), que hace el usuario; y el camino A de la sección 1.4 desde cero.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `infraestructura`: suma el requisito de la demo local (readme, sección 2.4, punto 5, y el criterio de la máquina de demo de la ficha de HB-10). El candado y los puertos según `NGINX_IP` ya están especificados y no cambian.

## Impact

- **Código:** ninguno. Se usan el `Makefile` (`reset`, `mock`, `candado`), `docker-compose.yml` (`NGINX_IP`, `name: hogar` y `COMPOSE_PROJECT_NAME`) y el mock de TK-01 (`app/fixtures/mock/`) tal como están.
- **Puntos de integración:** ninguno cambia; la demo usa el `Makefile` y la lectura de `.env` de TK-01 (fila de `docker-compose.yml` y `.env.example` de la tabla de la sección 6).
- **ADR:** ADR-0026 (demo en una máquina local, sin VPS), ADR-0006 (los 2 usuarios de base de datos: `make mock` como `app_owner`) y ADR-0022 (la demo no tiene respaldos ni cron).
- **Equipo:** una segunda instalación en el equipo de desarrollo, dentro de `Ubuntu-prueba` y con otro Docker; no corre a la vez que la de desarrollo, porque las 2 usan los puertos 80 y 443. La copia de la prueba de instalación del 3 de diciembre de 2026 en `Ubuntu-prueba` se borra con sus volúmenes y se clona de nuevo.
- **Documentación:** `readme.md` (sección 3.4, el guion) y la guía de HB-10 (paso 15.2, la rama mientras el PR #3 no esté en `main`).
