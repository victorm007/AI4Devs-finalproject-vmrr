# Design

## Context

La parte A de HB-10 (cambio archivado `2026-11-30-hb-10-parte-a-respaldos`) dejó en el repositorio todo lo que la demo usa: el candado de `make reset` y `make mock`, `NGINX_IP` en `docker-compose.yml` y la regla única para leer `.env`. El mock de TK-01 (`app/fixtures/mock/`) trae los 2 usuarios de la demo. `docker-compose.yml` fija `name: hogar`, y `COMPOSE_PROJECT_NAME` en `.env` tiene prioridad (comprobado en la guía, sección 3.4). El PR #3 aún no está en `main`, y `main` no tiene el `Makefile` (readme, sección 1.4).

El equipo de desarrollo es Windows con Docker Desktop, Git Bash, el GNU Make 3.81 de GnuWin32 y `mkcert`. Tiene además la distribución WSL `Ubuntu-prueba`, con Docker Engine, GNU Make, `git` y `mkcert`, donde el 3 de diciembre de 2026 se probó el camino C de la sección 1.4 desde cero; esa copia sigue en `~/AI4Devs-finalproject-vmrr`.

## Goals / Non-Goals

**Goals:**
- Una máquina de demo que se deja como nueva en 3 minutos y pasa los comandos de la sección 5 (punto 8) de la guía.
- Que la demo no borre la base de desarrollo, ni la de desarrollo la de la demo.

**Non-Goals:**
- Cambiar código, el `Makefile`, `docker-compose.yml` o los scripts.
- Probar el camino A de la sección 1.4 desde cero: esta copia usa herramientas ya instaladas.

## Decisions

1. **La máquina de la demo es la distribución WSL `Ubuntu-prueba`** (decisión del usuario, 5 de diciembre de 2026), con su propio Docker Engine: sus volúmenes no son los de Docker Desktop, así que `make reset` no puede borrar la base de desarrollo y no hace falta `COMPOSE_PROJECT_NAME`. La copia del 3 de diciembre se borra con sus volúmenes (`docker compose down -v`, solo dentro de `Ubuntu-prueba`) y se clona de nuevo, para que la demo arranque limpia y se repita el `git clone` del readme.
   - *Alternativa:* una segunda copia en Windows con Docker Desktop y `COMPOSE_PROJECT_NAME=hogar-demo`. Descartada: comparte el Docker de desarrollo, y un error en ese nombre borraría la base de desarrollo.
   - *Alternativa:* la distribución `Ubuntu` de todos los días. Descartada: usa Docker Desktop (el mismo riesgo) y no tiene `mkcert`.
   - *Alternativa:* la instalación de desarrollo. Descartada: `make reset` borraría su base, y habría que cambiar su `.env` a `config.settings.prod` y luego volver.
2. **La rama `final-project-vmrr`** después del `git clone`, mientras el PR #3 no esté en `main` (readme, sección 1.4). El paso 15.2 de la guía no la menciona: se agrega con la misma nota que el paso 8.
3. **El certificado de la demo** se emite con la CA de `mkcert` de `Ubuntu-prueba` (paso 15.2), en `nginx/certs/` de la copia, fuera del repositorio. El navegador de Windows confía en ella con el `certutil.exe` de la sección 1.4, si no se instaló ya el 3 de diciembre.
4. **El `.env`** se arma a partir de `.env.example` con la tabla del paso 15.3. Las contraseñas y `SECRET_KEY` se generan con `openssl rand` y nunca se imprimen.
5. **Las negativas del candado** se comprueban con `make candado` y no con `make reset` ni `make mock`: el candado es lo primero de los 2 *targets* (lo prueba `tests/test_candado.py`), y `make candado` no hace nada más.
6. **El guion se ensaya a mano** en el navegador de Windows: lo hace el usuario, como la revisión manual de los tickets de pantallas. Las comprobaciones automáticas son `curl` con `--cacert` de la CA de `Ubuntu-prueba`, sin `-k`, desde la WSL y desde Windows (la WSL pasa al `localhost` de Windows los puertos publicados en `127.0.0.1` de Linux; se comprueba).
7. **El guion de la sección 3.4** (decisión del usuario, 5 de diciembre de 2026): se quita el paso 8, "Ver las pautas de Carmen", porque `Pauta` no tiene pantallas ni `/admin/` en el MVP (HB-07; las pantallas son de EP-05), y se agregan pasos para el reporte mensual y su hoja impresa (TK-09), la hoja impresa del conteo cerrado con lo que nadie contó (TK-11) y `GET /api/v1/existencias?q=losartan` con la sesión abierta (TK-05). Los datos de cada paso nuevo (mes, Entidad, conteo) se eligen con el mock cargado, antes de escribirlos. La baja en `/admin/` sigue siendo el paso 7, porque la spec viva de `catalogo` la cita por número; la hoja del conteo es el 8, el reporte el 9 y la API el 10.
8. **Lo que corrigió el ensayo del usuario** (5 de diciembre de 2026): el paso 2 pide marcar "Incluir sin saldo" (Tempra tiene saldo 0, y la pantalla muestra por omisión solo lo que tiene saldo); el paso 6 empieza con "Entrar como `operador.demo`" (capturar y cerrar piden *Lectura y escritura*) y dice qué contar, como su e2e; y el paso 7 aclara que es la baja lógica del catálogo (desmarcar "Activo" en `/admin/`), no una Baja de existencias.

## Risks / Trade-offs

- [Docker Desktop y el Docker Engine de `Ubuntu-prueba` usan los puertos 80 y 443 del equipo] → La copia de desarrollo está detenida durante la demo; antes de presentar, `docker compose ls` en Windows no muestra nada corriendo.
- [`Ubuntu-prueba` se detiene sola cuando no tiene una terminal abierta, y Docker Engine con ella] → Antes de presentar, se abre su terminal y se comprueba `docker compose ps`.
- [La copia del 3 de diciembre tiene cambios locales que se perderían] → Antes de borrarla, `git status` y `git stash list` en ella.
- [`main` sin el `Makefile`] → La rama de la decisión 2, hasta el 7 de diciembre de 2026.

## Migration Plan

No aplica: no cambia el esquema ni el código. Para deshacer la demo: `docker compose down -v` en su carpeta, dentro de `Ubuntu-prueba` (borra solo sus volúmenes), y borrar la carpeta.
