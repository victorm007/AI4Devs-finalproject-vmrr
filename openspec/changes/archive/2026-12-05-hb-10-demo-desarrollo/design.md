# Diseño: la demo es la instalación de desarrollo

## Context

ADR-0026 definió la demo como producción con otros datos. Los revisores necesitan correr las pruebas, y la imagen de producción no las trae. La decisión de fondo está en ADR-0030; aquí solo va cómo se aplica.

## Goals / Non-Goals

**Goals:** una sola instalación para el guion, el mock y las pruebas, sin cambiar código.

**Non-Goals:** mostrar `config.settings.prod` en la demo; cambiar el `Makefile` o `docker-compose.yml`.

## Decisions

1. **El `.env` de la demo es el de `.env.example`, con 2 cambios**: las contraseñas generadas (las 3 de la base y `SECRET_KEY`) y `NGINX_IP` (más `APP_UID`, solo si `id -u` no da `1000`). Ya trae `config.settings.local`, `INSTALAR_DEV=true`, `DB_OWNER_CREATEDB=true` y el Hogar de la demo. Las contraseñas se generan en el paso 1 del bloque de la sección 1.4 del readme, antes de `make up`, también en desarrollo, y ahí mismo está la línea de `NGINX_IP` para la demo. El paso 15.3 de la guía solo comprueba. Así se decidió después del ensayo desde cero en `Ubuntu-prueba-3`: con el bloque en el 15.3, quien seguía la 1.4 completa llegaba a él después de `make up`, y las contraseñas de la base ya no coincidían.
2. **No hace falta `--ds` ni tocar el `Makefile`.** Con `config.settings.local` en el entorno, pytest usa la misma configuración que en desarrollo y en el CI.
3. **El candado no cambia.** Sin señales del servidor, deja pasar el Hogar de la demo con cualquier configuración (`Makefile`, `solo_demo`). `tests/test_candado.py` lo prueba con `config.settings.prod` (caso `demo`) y, con `config.settings.local`, solo sin nombre (caso `desarrollo`). La combinación de la demo de hoy, el Hogar de la demo con `config.settings.local`, se comprobó con `make candado` en `Ubuntu-prueba`. Su caso de test (`demo-local`) queda en `docs/tickets/pendientes.md`.
4. **`check --deploy` sale de la comprobación de la parte C.** Con `config.settings.local` no aplica, y la parte B lo sigue exigiendo en el servidor.
5. **Las demos que ya existían (`Ubuntu-prueba` y `Ubuntu-prueba-2`) se migran** cambiando 4 variables del `.env` (`DJANGO_SETTINGS_MODULE`, `INSTALAR_DEV`, `DB_OWNER_CREATEDB` y `GUNICORN_CMD_ARGS`) y con `make reset`. Así se reconstruye la imagen con las herramientas y se recrea el volumen, porque `DB_OWNER_CREATEDB` solo se aplica al crearlo (`db/init/01_roles.sh`). La guía no lo incluye, porque quien revisa instala desde cero.
6. **La numeración del paso 15 se conserva** (15.2 certificado de WSL, 15.3 `.env`, 15.5 guion y notas de WSL, 15.6 misma máquina), porque la spec y la tabla "Si te bloqueas" la citan.

## Risks / Trade-offs

- La demo ya no muestra lo propio de producción (`DEBUG` fijo, `check --deploy`). HTTPS, CSP y las *cookies* `Secure` están en `base.py`, así que sí se ven.
- La primera construcción tarda más, porque la imagen trae Playwright y Chromium.
