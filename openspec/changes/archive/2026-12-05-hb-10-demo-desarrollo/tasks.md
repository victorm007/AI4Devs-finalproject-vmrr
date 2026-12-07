# Tasks

Configuración de un equipo, sin rojo de pytest (CLAUDE.md, "Excepción de TDD"). Los comandos corren dentro de `Ubuntu-prueba` (`wsl -d Ubuntu-prueba`), salvo los que dicen Windows.

## 1. Documentación (ADR primero)

- [x] 1.1 ADR-0030 creado; ADR-0026 "Aceptado. Supersedido en parte por ADR-0030" y el índice de `docs/adr/README.md` actualizado
- [x] 1.2 Readme: sección 1.4 (aviso de la demo, nota de los tests), 2.4 punto 5, 2.6 y la ficha de HB-10 (parte C y criterio de la máquina de demo)
- [x] 1.3 Guía de HB-10: Estado, paso 15 (puntos 1 a 6, pruebas opcionales en el 5, y el 8, la grabación del guion, quitado a pedido del usuario) y sección 5, punto 8; readme 2.4 (tabla de entornos, sin el video); `.env.example` (comentario), guía de HB-01 (nota de `DB_OWNER_CREATEDB`), `CLAUDE.md` y los *docstrings* de `config/settings/local.py` y `prod.py`

## 2. La demo de `Ubuntu-prueba` con el `.env` de desarrollo (guía, paso 15.3)

- [x] 2.1 En su `.env`: `config.settings.local`, `INSTALAR_DEV=true`, `DB_OWNER_CREATEDB=true` y `GUNICORN_CMD_ARGS=--reload`, sin imprimir secretos; `grep -c cambia-esto .env` y `grep -c '^RESPALDO_' .env` dan 0, y `NGINX_IP=127.0.0.1` sigue
- [x] 2.2 `make candado` deja pasar ("candado: deja pasar (desarrollo o demo)")
- [x] 2.3 Con los puertos 80 y 443 libres (sin otra demo de WSL encendida), `make reset && make mock` termina con el resumen del mock (28 movimientos, 13 existencias)
- [x] 2.4 `docker compose ps` muestra nginx solo en `127.0.0.1:80` y `127.0.0.1:443`, y `web` y `db` sin publicar; desde Windows, `curl --ssl-no-revoke -sI https://localhost/accounts/login/` responde `200`

## 3. Las pruebas en la demo (guía, paso 15.5)

- [x] 3.1 `make test` termina sin fallas: 1446 *passed* y 1 *skipped* (`test_proxy.py`, `nginx/default.conf` no está en `web`; lo comprueba el CI)
- [x] 3.2 `make e2e` termina sin fallas (78 tests)
- [x] 3.3 Después de las pruebas, el mock sigue en la base de la demo (el Hogar "Hogar Gerontológico Demo" y `v_conciliacion_existencia` vacía); al final, `make reset && make mock` la deja como nueva

## 4. Cierre

- [x] 4.1 `openspec validate hb-10-demo-desarrollo --strict` pasa
- [x] 4.2 Transcript `06-tickets-trabajo.md` (prompt 275) y anexos `02` y `06` sincronizados
- [ ] 4.3 Descripción del PR #3: "Cómo revisar" y "Cómo correr la demo" con un solo camino (al hacer el push)
