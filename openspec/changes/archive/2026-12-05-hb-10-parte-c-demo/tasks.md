# Tasks

Parte C de HB-10: configuración de un equipo, sin rojo de pytest (CLAUDE.md, "Excepción de TDD"). Cada tarea se verifica con un comando de la sección 5 (punto 8) de la guía o del paso 15. Los comandos corren dentro de `Ubuntu-prueba` (`wsl -d Ubuntu-prueba`), salvo los que dicen Windows.

## 1. La copia de la demo (guía, pasos 15.1 y 15.2)

- [x] 1.1 En Windows, `docker compose ls` no muestra ningún proyecto corriendo (los puertos 80 y 443 quedan libres)
- [x] 1.2 Revisar la copia del 3 de diciembre (`git status` y `git stash list` sin cambios propios), bajarla con `docker compose down -v` y borrarla; verificar con `docker volume ls` que no quedan sus volúmenes
- [x] 1.3 Clonar el repositorio de GitHub y cambiar a `final-project-vmrr`; verificar que `git rev-parse --abbrev-ref HEAD` responde `final-project-vmrr` y que `make help` lista 22 comandos
- [x] 1.4 Emitir el certificado con la CA de `mkcert` de `Ubuntu-prueba` en `nginx/certs/`; verificar con `openssl x509 -noout -ext subjectAltName -in nginx/certs/local.pem` que incluye `localhost` y `127.0.0.1`

## 2. El `.env` de la demo (guía, paso 15.3)

- [x] 2.1 Crear `.env` desde `.env.example` con la tabla del paso 15.3, con contraseñas y `SECRET_KEY` generadas sin imprimirlas; verificar que `grep -c cambia-esto .env` da 0, que no hay líneas `RESPALDO_` sin comentar y que `docker compose config` muestra `config.settings.prod`, `INSTALAR_DEV` en `false` y los puertos de nginx en `127.0.0.1`

## 3. Primera puesta en marcha y comprobación (guía, paso 15.4 y sección 5, punto 8)

- [x] 3.1 `make candado` deja pasar ("candado: deja pasar"), y con otro `HOGAR_NOMBRE` en el entorno y con `RESPALDO_DESTINATARIO` en el entorno se niega con "esto parece el servidor del hogar"
- [x] 3.2 `make reset && make mock` termina con el resumen del mock (28 movimientos, 13 existencias)
- [x] 3.3 `docker compose exec web python manage.py check --deploy` responde `System check identified no issues (3 silenced).`
- [x] 3.4 `docker compose ps --format "table {{.Service}}\t{{.Ports}}"` muestra nginx solo en `127.0.0.1:80` y `127.0.0.1:443`, y `web` y `db` sin publicar
- [x] 3.5 `curl -sI --cacert "$(mkcert -CAROOT)/rootCA.pem" https://localhost/accounts/login/` responde `200`, sin `-k`, dentro de la WSL y desde Windows; la base de la demo tiene el Hogar "Hogar Gerontológico Demo" y `v_conciliacion_existencia` vacía
- [x] 3.6 En Windows, `docker volume ls` sigue mostrando los volúmenes de desarrollo (`hogar_*`)

## 4. El guion (guía, paso 15.5; readme, sección 3.4)

- [x] 4.1 Elegir con el mock cargado los datos de los pasos nuevos (el mes y la Entidad del reporte, el conteo cerrado con algo no contado, la búsqueda de la API) y comprobarlos con `curl` o `psql`
- [x] 4.2 `readme.md`, sección 3.4: el guion sin el paso de las pautas y con los pasos nuevos; verificar que cada paso nombra datos que existen en el mock
- [x] 4.3 El usuario ensaya el guion en <https://localhost> desde el navegador de Windows con `consulta.demo` y `operador.demo`, y anota lo que no se pueda mostrar
- [x] 4.4 Volver a dejar la demo como nueva con `make reset && make mock` después del ensayo; verificar el resumen del mock

## 5. Documentación y cierre

- [x] 5.1 Guía de HB-10: el estado de la parte C al inicio, la rama en el paso 15.2 y la máquina usada; verificar leyendo el bloque "Estado"
- [x] 5.2 `readme.md`: casilla del criterio de la máquina de demo en la ficha de HB-10 y el avance de la sección 6 (falta solo la parte B en el servidor real); `CLAUDE.md` con el estado de la parte C; `docs/tickets/pendientes.md` al día
- [x] 5.3 Transcript de la fase (`06-tickets-trabajo.md`) con los prompts y sus anexos regenerados
- [x] 5.4 `python scripts/verificar.py` sin errores, `python .claude/hooks/bloquear_secretos.py --escanear-repo` con `0 hallazgo(s)` y `openspec validate hb-10-parte-c-demo --strict` válido

## Workflow follow-up

- Hecho el 5 de diciembre de 2026: `/openspec-verify-change` sin hallazgos críticos, y archivado con el visto bueno del usuario, con la sincronización de las specs (`infraestructura` suma "Demo en una máquina local").
- Hecho: commit `f5320fc` y push al PR #3, a pedido del usuario. Su revisión adversarial (aprobable, 2 mayores y 3 menores) se atendió después en la documentación y en la spec viva, que ya no repite los Scenarios del candado ni de los puertos; este delta queda como registro.
