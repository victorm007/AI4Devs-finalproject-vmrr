# 07 - Pull requests (sesión con Claude)

> Transcripción de la sesión de definición del proceso de *pull requests* con Claude, que actúa como Principal Software Engineer.

---

## Prompt 1 — Usuario

Ahora a trabajar en la sección 7. Como Principal Software Engineer, documentemos lo siguiente para las 3 *pull requests* que necesitamos, de acuerdo con el objetivo de la sección:

- Plantilla estándar para el PR con checklist, proceso de revisión y aprobación, archivos modificados, comentarios de la revisión, métricas de impacto (si aplican) y lecciones aprendidas.

Criterios para hacer el *merge*: pruebas, cobertura, aprobaciones y que cumpla la definición de hecho.

El objetivo es mantener la calidad del código y facilitar la colaboración.

Agrega 3 ejemplos de PR, uno por cada una de las historias que se crearon en la sección anterior.

---

## Respuesta 1 — Claude

Escribí la sección 7 del `readme.md` y creé la plantilla real de GitHub.

**Plantilla (`.github/pull_request_template.md`).** GitHub la carga sola al abrir un PR. Tiene estas secciones:
- Ticket e historia.
- Qué cambia y por qué.
- Cómo probarlo.
- Archivos modificados por capa.
- Puntos de integración afectados.
- Checklist del autor: definición de hecho común, la del ticket y la del tipo de cambio.
- Capturas.
- Métricas de impacto (antes, después y objetivo).
- Riesgos y cómo revertir.
- Revisión, con una tabla de comentarios por severidad y resolución.
- Lecciones aprendidas.

**Sección 7 del readme:**
- **7.1 Plantilla:** qué contiene cada sección, quién la llena y el formato del título (`feat(inventario): ... (TK-02)`).
- **7.2 Proceso de revisión y aprobación:** diagrama y 5 pasos, desde el PR en borrador hasta el *squash merge*, con las severidades [bloqueante] / [sugerencia] / [nit], respuesta en máximo 1 día hábil y el caso de un solo desarrollador.
- **7.3 Criterios de *merge*:** pruebas (incluidas la integración y los e2e si toca el frontend), calidad estática, cobertura (≥ 80 %, el umbral del ticket y sin bajar respecto de `main`), aprobaciones, definición de hecho e integración. También la configuración de la protección de la rama `main`.
- **3 PR de ejemplo, uno por historia:**

  | PR | Historia | Ticket |
  |---|---|---|
  | `feat(inventario): servicio de movimientos ...` | HU-01 | TK-02 |
  | `feat(inventario): pantalla de existencias ...` | HU-02 | TK-03 (incluye la prueba de integración, por ser el último) |
  | `feat(conteos): servicio de conteo físico ...` | HU-03 | TK-06, del backlog |

**Los PR son ejemplos, no PR reales:** el proyecto todavía no tiene código, y lo dejé indicado al inicio de la sección. Los archivos, los comentarios de revisión y las lecciones salen de problemas reales encontrados en el diseño (por ejemplo, `FOR UPDATE` sin permiso de `UPDATE`, o una expresión de búsqueda distinta a la del índice). Las métricas son objetivos y se reemplazan por las medidas al abrir cada PR.

**Cambios en la sección 6 para mantener la coherencia:**
- Punto de integración 12: el servicio de conteos (TK-06) que consumirá TK-07.
- Criterio de revisión de backend: el servicio valida antes de que actúe un *trigger*, para que el usuario nunca vea un `500` por una regla de negocio.

**Decisiones a validar:**
1. **Para HU-03 elegí TK-06** (servicio de conteos, del backlog), porque ninguno de los 3 tickets detallados es de HU-03.
2. **Con un solo desarrollador, la aprobación obligatoria de GitHub queda desactivada**, porque GitHub no permite aprobar un PR propio. La reemplazan la autorrevisión y la revisión con IA registradas en el PR. Los *checks* sí son obligatorios siempre.
3. **Los nombres de los *checks* obligatorios** (`lint`, `tests` y `e2e`) deberán coincidir con los *jobs* de `.github/workflows/ci.yml` cuando se cree.

---

## Prompt 2 — Usuario

Confirmo las decisiones 1, 2 y 3. Crea el `ci.yml` completo con los 3 nombres de las pruebas o procesos, y agrega a la sección 7.3 una nota con las reglas (la protección de ramas solo funciona con repositorios públicos).

---

## Respuesta 2 — Claude

Quedan confirmadas las 3 decisiones: TK-06 como PR de HU-03, la aprobación con un solo desarrollador y los nombres de los *checks* obligatorios.

**Creé `.github/workflows/ci.yml`** con 5 *jobs*:

| *Job* (`name:`) | ¿Obligatorio? | Qué hace |
|---|---|---|
| `detectar cambios` | No | Detecta si ya existe `app/manage.py` y si el PR toca el frontend |
| `lint` | **Sí** | `ruff check` y `ruff format --check`, con la versión fijada en `requirements-dev.txt` |
| `tests` | **Sí** | PostgreSQL 17 como servicio, crea `app_owner` y `app_user` con `db/init/01_roles.sh`, `makemigrations --check`, `pytest` con cobertura mínima de 80 % y guarda `coverage.xml` |
| `e2e` | **Sí** | Playwright con Chromium; se salta con `if:` si el PR no toca el frontend; guarda las trazas si falla |
| `build de la imagen` | No | `docker build` del `Dockerfile` de `app/` |

Además:
- Corre en cada PR y *push* a `main`, a mano (`workflow_dispatch`) y cada noche, cuando incluye los tests marcados `lento`.
- Un *push* nuevo al mismo PR cancela la ejecución anterior.
- El workflow solo tiene permiso de lectura sobre el repositorio.
- Mientras no exista `app/manage.py`, `lint`, `tests` y `e2e` se saltan, así los PR de solo documentación no fallan.

**Lo validé con `actionlint`**, un linter de workflows de GitHub Actions: sin errores. Corrigió un detalle: el contexto `env` no está disponible dentro de `services`, así que los datos de PostgreSQL de ese bloque van escritos directamente. El workflow no se ha ejecutado en GitHub: correrá en el primer PR.

**En la sección 7.3:**
- Cada criterio indica qué *job* lo verifica.
- Agregué una nota con 8 reglas. Entre ellas: los nombres exactos de los *checks*; que solo se pueden marcar como obligatorios después de ejecutarse una vez; que no se usan filtros de rutas en `on:`; que `e2e` se salta con `if:`; y que **la protección de ramas solo funciona en repositorios públicos** con una cuenta gratuita (en uno privado, las reglas quedan como acuerdo de trabajo).

También actualicé la descripción de la integración continua en la sección 2.4.

**Pasos pendientes en GitHub** (no los puedo hacer desde aquí):
1. Integrar `ci.yml` a `main` con un PR, para que los *jobs* corran una vez.
2. En *Settings → Branches* (o *Rules*), proteger `main` y marcar como obligatorios `lint`, `tests` y `e2e`.

---

## Prompt 3 — Usuario

(Tras una revisión de `CLAUDE.md` contra el readme.) Corrige las inconsistencias como sugieres. La regla de `docs/capabilities` queda comentada con un recordatorio: trabajaremos con OpenSpec, pero aún no definimos las capabilities. Corrige el mapeo de conceptos a Django; sugiero este, pero si no es correcto haz tu sugerencia:
- Rutas → `urls.py` (URL dispatcher).
- Controladores → vistas (`views.py`).
- Validadores → `validators.py` y formularios (`forms.py`).
- Transformers → serializers de DRF (`serializers.py`).

De los demás puntos:
1. Commit cuando lo pida.
3. PR solo al final.
5. Crea el subagente `adversarial-reviewer` (revisor de solo lectura que intenta refutar el cambio contra los scenarios de `openspec/specs/`).
8. Cambia "paciente" por "residente", incluyendo el readme y `openapi.yaml`, por consistencia.

---

## Respuesta 3 — Claude

**Proceso de PR (sección 7.2 del readme):**
- El PR se abre **una sola vez, al terminar la unidad de trabajo**, en lugar de en borrador al primer *push*. Antes, el autor verifica en local con `make lint` y `make test-ci`, que es lo mismo que corre el CI.
- La revisión con un solo desarrollador es la autorrevisión del día siguiente más el subagente **`adversarial-reviewer`**. Lo creé en `.claude/agents/adversarial-reviewer.md` con la especificación indicada.
- Actualicé el diagrama del proceso y la sección 6 ("Quién revisa").

**"Paciente" → "residente"** en el readme (secciones 0.3, 1.2, 3.2 y 4), en `docs/api/openapi.yaml` (validado con Redocly: 0 errores), en `00-ficha-proyecto.md` y en los anexos. Los prompts y respuestas ya registrados en los transcripts conservan su texto original, porque son historia.

**El mapeo propuesto es correcto**, con 3 precisiones que dejé en el recordatorio de `CLAUDE.md`:
- **Controladores:** son las vistas de las pantallas (`views.py`) y, en la API, las vistas de DRF (`apps/api/views.py`).
- **Validadores:** también incluyen la validación de los serializers (`validate_<campo>()`). Las reglas de negocio se validan además en `services.py`, y la base de datos es la última barrera.
- **Transformers:** en las pantallas no hay *transformer*: la vista arma el contexto con `selectors.py`.

Además, al activar la regla habrá que cambiar 2 cosas que venían de otro proyecto: aquí el contrato OpenAPI se escribe a mano, así que sí hay que actualizar `docs/api/openapi.yaml`; y la "spec" de cada capability probablemente vivirá en `openspec/specs/`.

**`CLAUDE.md`:** commit solo cuando se pida, ramas `feature/`, push y PR solo al final, reglas de Git reunidas en su sección, cobertura (80 % en CI y 90 % como umbral de ticket), `como_app_user` y los tests con hilos, vocabulario (Pauta, Movimiento, Transacción), prefijos de nombres de la BD, búsquedas de texto, `numeric(6,2)` de la pauta y autorización de pantallas, API y `/admin/`.

**Pendiente:** el subagente contrasta contra `openspec/specs/`, que todavía no existe. Mientras tanto, `CLAUDE.md` indica que contraste contra los criterios de aceptación del readme y la guía del ticket, y que al invocarlo se le pase el diff, porque no tiene Bash.

---

## Prompt 4 — Usuario

En la versión de djLint tienes razón: usemos la más reciente, que es la estable, 1.50.0, para las plantillas de Django. Además, configura un hook `PostToolUse` para cuando hagas `Edit` y `Write` de código, y otro `PreToolUse` antes de los commits, con un script verificador que vaya en ese `PreToolUse`. Ese script verificador también debe quedar integrado en el flujo de CI de GitHub.

(Respuesta a mi pregunta sobre la versión, porque la más reciente de la serie 1.50 es la 1.50.4:) 1.50.4.

---

## Respuesta 4 — Claude

**djLint 1.50.4:** queda congelado en esa versión en la guía de HB-02, la ficha de HB-02 (sección 6) y `CLAUDE.md`. Las plantillas de las guías de HB-08 y TK-03 pasan `--check` y `--lint` con ella, igual que con la 1.49.9.

**Verificador `scripts/verificar.py`:** solo usa la biblioteca estándar de Python. Corre `ruff check`, `ruff format --check` y, si hay plantillas, `djlint --check` y `djlint --lint`, desde `app/` y con su `pyproject.toml`.
- Usa el contenedor `web` si está corriendo, con las versiones de `requirements-dev.txt`; si no, las herramientas instaladas en el equipo (`--modo auto|docker|local`).
- `--corregir` formatea antes de verificar, y con rutas de archivos revisa solo esos archivos.
- Antes de que exista `app/manage.py` (HB-02) no hay nada que verificar y termina bien. Sin ruff ni djLint termina con código 3, y con errores, con 1.

**Hooks en `.claude/settings.json`:**
- **`PostToolUse` (`Edit|Write`), `formatear_codigo.py`:** formatea el `.py` o `.html` de `app/` recién escrito con `verificar.py --corregir <archivo>`. Si lo cambió, avisa para volver a leerlo antes de la siguiente edición. Si quedan errores de lint que no se corrigen solos, los devuelve para arreglarlos.
- **`PreToolUse` (`Bash|PowerShell`), `verificar_antes_commit.py`:** antes de cada commit que incluya código de `app/`, corre el verificador completo y niega el commit si hay errores o si no se pudo verificar (falla cerrada, como el hook de secretos). Los commits de solo documentación pasan sin verificar. Corre junto al hook de secretos, no lo reemplaza.

**CI:** el *job* `lint` instala ruff y djLint de `requirements-dev.txt` y corre `python scripts/verificar.py --modo local`. Así, el CI y el hook de commits ejecutan exactamente lo mismo, y la lógica para saltar djLint sin plantillas vive en un solo lugar.

**Lo probé** en un repositorio de prueba con ruff y djLint 1.50.4: archivo bien formateado, mal formateado, plantilla con estilo en línea (H021), sin herramientas, archivo fuera de `app/`, commit de solo documentación, commit con código mal formateado (se niega), el mismo commit ya corregido (pasa) y la opción `-C` de git desde otra carpeta.

**Documentación:** `CLAUDE.md` (estado del repositorio, tabla de comandos, CI y los 2 hooks), readme (estructura de 2.3, CI de 2.4, proceso de 7.2 y criterio "Calidad estática" de 7.3) y guía de HB-02.

---

## Prompt 5 — Usuario

1. Haz que el hook reaccione a los commits reales: esa es la intención.
2. Recuérdame mañana.
3. ¿Recordarás esta sesión?

---

## Respuesta 5 — Claude

**1. Solo commits y push reales.** Los 2 hooks `PreToolUse` (secretos y verificación) buscaban el texto `git ... commit` con una expresión regular. Por eso bloqueaban comandos que solo lo mencionaban: un `echo`, el cuerpo de un heredoc con un mensaje o un script, o el texto `git -C <ruta>`. En 3 casos, la "ruta" del texto ni siquiera existía, y el hook bloqueó por precaución.

Ahora los 2 usan `.claude/hooks/comandos_git.py`, que separa el comando como lo haría el shell, sin ejecutar nada:
- Respeta comillas, heredocs de Bash, here-strings de PowerShell y comentarios: su contenido es texto, no comandos.
- Corta por `;`, `&&`, `||`, `|` y saltos de línea, y solo cuenta un comando cuya primera palabra es `git` (saltando `VAR=valor`, `&`, `if`, `then` o `{`).
- Salta las opciones globales de git y respeta `git -C <ruta>`, `cd <ruta>` y `Set-Location`, incluidas las rutas de Git Bash (`/c/...`).
- Detecta `-a`, `--all` o `-am` en el commit, y un `git add` en el mismo comando, para revisar también lo no preparado.

Lo probé con 23 comandos (commits con mensaje en heredoc, here-string o `-C`, y los 3 falsos positivos de hoy) y con los 2 hooks en un repositorio de prueba: siguen bloqueando un `.env` en staging, un correo real antes del push y el código mal formateado, y ya no reaccionan al texto.

**2. Recordatorio:** quedó programado para mañana en esta sesión. Solo funciona si la sesión sigue abierta.

**3. Memoria:** no recuerdo las conversaciones por mí mismo. Lo que se conserva es la memoria del proyecto (`MEMORY.md` y sus notas), que actualicé con el estado de hoy, y el historial de la sesión, que se puede retomar con `claude --continue` o `claude --resume`. Además, el repositorio y los transcripts guardan todas las decisiones.

---

## Prompt 6 — Usuario

Crea una skill para hacer `git push`, por petición y de forma segura, que sirva para hacer push o para actualizar un PR.

---

## Respuesta 6 — Claude

Creé la skill **`/push`** en `.claude/skills/push/SKILL.md`. Solo se ejecuta cuando el usuario la pide.

- **`/push`:** sube los commits de la rama actual. Si la rama ya tiene un PR abierto, el push lo actualiza y la skill deja un comentario con los commits nuevos.
- **`/push pr`:** además, crea el PR con la plantilla llena si no existe, o regenera su descripción si ya existe. Después pasa el subagente `adversarial-reviewer` (contra los ADR y los criterios de aceptación) y registra sus hallazgos como comentario del PR.

**Qué la hace segura:**
- No sube a `main` ni con la cabeza separada, y solo sube la rama actual.
- Nunca fuerza: si el remoto tiene commits que no están en local, se detiene y propone `git pull --rebase`, sin ejecutarlo.
- Avisa si quedan cambios sin commitear (no van en el push) o si la rama está atrasada respecto de `main`, que es un criterio de *merge*.
- Antes de subir corre `scripts/verificar.py`, lo mismo que el *job* `lint` del CI. El hook de secretos sigue revisando cada push y no se esquiva.
- El PR no lleva secretos, datos personales ni menciones `@` sueltas, y la respuesta final es solo la URL del PR, como pide `CLAUDE.md`.

**GitHub CLI:** `gh` no está instalado en este equipo. Sin él, la skill hace el push y entrega la URL para abrir el PR en el navegador y el cuerpo listo en un archivo; para crear y actualizar PR desde la skill hace falta `winget install --id GitHub.cli` y `gh auth login`.

Probé los pasos de solo lectura sobre `feature/entrega-2-vmrr`: la rama todavía no existe en el remoto, tiene 34 commits por subir respecto de `origin/main`, `main` no está adelantado y el verificador termina bien. No hice push.

También lo documenté en `CLAUDE.md` (sección Git) y en el paso 1 del proceso de revisión del readme (apartado 7.2).

---

## Prompt 7 — Usuario

1. Que lo haga la skill.
2. Sí se permite, si el plan aprobado lo declara.
3. Déjalas como están; pon un comentario de que el ancla de `CLAUDE.md` evita el commit que dejaría commits rotos.

---

## Respuesta 7 — Claude

Creé el flujo TDD para implementar tickets, con estas 3 decisiones:

- **`.claude/skills/implementar-ticket/SKILL.md`:** una sola skill para backend, frontend e infraestructura. Su orden es explorar, plan, parada para aprobar, tests, rojo, congelar, implementar hasta el verde, comprobar que la huella está intacta y cierre. No hace commit, push ni PR.
- **`.claude/agents/test-writer.md`:** escribe los tests a partir de los criterios de aceptación y de las piezas de contrato. No lee `docs/tickets/`, porque las guías traen la implementación, ni el código de producción, y no tiene Bash.
- **`.claude/agents/implementer.md`:** implementa contra los tests congelados. Si un test parece incorrecto, lo devuelve como disputa en lugar de cambiarlo.
- **Ancla en `CLAUDE.md`:** cualquier ticket HB o TK, o cualquier cambio de la aplicación, pasa por la skill sin que nadie tenga que pedirlo.

**Decisiones aplicadas:**
1. **OpenSpec:** si falta el cambio del ticket, la skill lo crea y lo valida antes de la parada, para aprobar la spec junto con el plan.
2. **`docker compose down -v`:** solo se ejecuta si el plan aprobado lo declara, y nunca lo lanza un subagente.
3. **Commits por paso:** las guías no cambian. El ancla explica que su frase "Haz un commit al terminar cada paso" no aplica dentro de la skill, porque dejaría commits rotos en la historia, con tests en rojo o pasos a medias.

El ciclo todavía no se ha probado con un ticket real.

---

## Prompt 8 — Usuario

Regístralo. Otra pregunta: ¿esta configuración dispara `/opsx:propose`, `/opsx:apply`, etc.?

---

## Respuesta 8 — Claude

No. Esos comandos no están instalados en este proyecto ni en el perfil del usuario, y la skill `implementar-ticket` no los invoca: usa directamente la CLI (`openspec new change`, `openspec instructions` y `openspec validate`).

| Comando | Qué lo cubre hoy |
|---|---|
| `/opsx:propose` | El paso 2 de la skill, que crea y valida el cambio antes de la parada |
| `/opsx:apply` | Los pasos 3 a 8 de la skill, que además exigen rojo, huella y disputas |
| `/opsx:archive` y `/opsx:sync` | Nada: es un hueco del flujo |

Como nadie archiva los cambios, `openspec/specs/` seguiría vacío, y el subagente `adversarial-reviewer` contrasta contra esas specs. La CLI ya trae `openspec archive <cambio>`, que actualiza las specs principales, así que basta agregar ese paso al flujo sin instalar `/opsx:apply`, que competiría con la skill.

---

## Anexo — Texto final escrito en `readme.md` (sección 7)

## 7. Pull Requests

> Documenta 3 de las Pull Requests realizadas durante la ejecución del proyecto

**Objetivo:** mantener la calidad del código y facilitar la colaboración. Cada cambio entra a `main` por un *pull request* (PR) con la misma plantilla, el mismo proceso de revisión y los mismos criterios de *merge*.

> **Estado:** el proyecto todavía no tiene código. Los 3 PR de esta sección son **ejemplos completos** del formato, escritos sobre los tickets de la sección 6. Archivos, comentarios de revisión y lecciones salen del diseño ya hecho. Las métricas son **objetivos**, no mediciones. Al abrir cada PR real, se reemplazan por los datos reales y se agrega el enlace.

#### 7.1 Plantilla estándar

La plantilla vive en [`.github/pull_request_template.md`](.github/pull_request_template.md) y GitHub la carga sola al abrir un PR. Secciones:

| Sección | Qué contiene | Quién la llena |
|---|---|---|
| Ticket e historia | TK, HU, guía, dependencias | Autor |
| Qué cambia y por qué | Problema, solución y decisión técnica principal, en 3 a 6 líneas | Autor |
| Cómo probarlo | Comandos exactos con su resultado esperado | Autor |
| Archivos modificados | Tabla por capa: archivo, tipo de cambio y motivo | Autor |
| Puntos de integración afectados | Los números de la tabla de la sección 6 que provee o consume, y si cambia algún contrato | Autor |
| Checklist del autor | Definición de hecho común, la del ticket y la del tipo de cambio (BD, backend o frontend) | Autor |
| Capturas | Escritorio y celular (solo frontend) | Autor |
| Métricas de impacto | Tests, cobertura, consultas por operación y tiempo de respuesta: antes, después y objetivo | Autor |
| Riesgos y cómo revertir | Qué podría fallar y cómo se deshace | Autor |
| Revisión | Revisor, resumen y tabla de comentarios con severidad y resolución | Revisor |
| Lecciones aprendidas | Qué haríamos distinto y qué hay que llevar a la documentación | Autor y revisor |

**Título:** `<tipo>(<módulo>): <qué hace> (TK-NN)`, con `feat`, `fix`, `refactor`, `test`, `docs` o `chore`. Al hacer *squash*, ese título es el mensaje del commit en `main`.

#### 7.2 Proceso de revisión y aprobación

```mermaid
flowchart LR
    A["Rama feature/TK-NN<br/>commits pequeños"] --> B["PR al terminar la unidad<br/>plantilla llena"]
    B --> C{"CI en verde?"}
    C -- no --> A
    C -- sí --> D["Listo para revisión<br/>autor completa su checklist"]
    D --> E["Revisión<br/>Tech Lead o autorrevisión<br/>+ adversarial-reviewer"]
    E --> F{"Comentarios<br/>bloqueantes?"}
    F -- sí --> G["Autor corrige<br/>y responde cada uno"] --> E
    F -- no --> H{"Criterios de merge<br/>(7.3)"}
    H -- cumple --> I["Squash merge<br/>se borra la rama"]
    I --> J["Ticket cerrado<br/>lecciones al readme/guías"]
```

1. **Autor.** Trabaja la unidad completa en su rama, con commits pequeños, y la verifica en local con `make lint` y `make test-ci` (lo mismo que corre el CI). Con Claude Code, además, los hooks del proyecto formatean cada archivo de código que escribe y corren `scripts/verificar.py`, el mismo del *job* `lint`, antes de cada commit. **Al terminar la unidad** hace *push* y abre **un solo PR**, con la plantilla llena (con Claude Code, la skill `/push pr`, que sube la rama sin forzar y verifica antes con `scripts/verificar.py`). CI corre en ese momento y en cada *push* posterior; si falla, el autor lo corrige en la misma rama antes de pedir revisión.
2. **Revisor.** Usa los **criterios de revisión de código** de la sección 6. Marca cada comentario como **[bloqueante]**, **[sugerencia]** o **[nit]** y responde en máximo 1 día hábil.
   - **Con un solo desarrollador:** el autor revisa al día siguiente con la lista y pasa además el subagente `adversarial-reviewer` (`.claude/agents/`), que revisa el cambio con el objetivo de refutarlo, también contra las decisiones de arquitectura aceptadas de [`docs/adr/`](docs/adr/README.md). Las 2 revisiones quedan registradas como comentarios en el PR.
3. **Autor.** Responde cada comentario: lo corrige (con el commit que lo resuelve) o explica por qué no. Solo el revisor marca un comentario bloqueante como resuelto.
4. **Aprobación.** El revisor aprueba cuando no queda ningún bloqueante abierto. Las sugerencias que no se atiendan pasan al backlog como tarea.
5. ***Merge*.** Con *squash*, cuando se cumplen los criterios de 7.3. Después se borra la rama, se cierra el ticket y las lecciones aprendidas que lo ameriten se pasan al readme o a la guía del ticket.

#### 7.3 Criterios para hacer el *merge*

Un PR se integra a `main` solo si cumple **todos**:

| Criterio | Umbral | Cómo se verifica |
|---|---|---|
| **Pruebas** | `pytest` completo en verde contra PostgreSQL 17, incluida la prueba de integración de la sección 6. Si toca el frontend, también los e2e de Playwright | *Checks* obligatorios `tests` y `e2e` |
| **Calidad estática** | `ruff check`, `ruff format --check`, `djlint --check`, `djlint --lint` y `makemigrations --check` sin errores | *Checks* obligatorios `lint` (`scripts/verificar.py`: ruff y djLint) y `tests` (migraciones) |
| **Cobertura** | ≥ 80 % en todo `apps/` (sección 2.6), más el umbral del ticket (TK-02 ≥ 90 % en `services.py`); la cobertura total no baja respecto de `main` | El *job* `tests` falla con menos de 80 % (`--cov-fail-under=80`) y guarda `coverage.xml`; el umbral del ticket y la comparación con `main` los verifica el autor y los anota en la plantilla |
| **Aprobaciones** | 1 aprobación sin comentarios bloqueantes abiertos. Con un solo desarrollador: autorrevisión y revisión con IA registradas en el PR | Revisión en GitHub y conversaciones resueltas |
| **Definición de hecho** | La común y la del ticket (sección 6), con todos los criterios de aceptación cumplidos | Checklist del autor, revisada por el revisor |
| **Integración** | Rama al día con `main`; ningún contrato de "Puntos de integración" cambiado sin avisar | Protección de rama "*require branches to be up to date*" |

**Protección de la rama `main`** (configuración de GitHub):
- Prohibido el *push* directo.
- *Checks* obligatorios: `lint`, `tests` y, para cambios de frontend, `e2e`.
- Rama al día con `main` y conversaciones resueltas.
- Solo *squash merge*.

Con un solo desarrollador, GitHub no permite aprobar un PR propio. Por eso la aprobación obligatoria queda desactivada y se reemplaza por el registro de las 2 revisiones del paso 2. Los *checks* sí son obligatorios siempre.

> **Nota: reglas para que la protección de rama funcione con el CI** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml))
>
> | # | Regla | Por qué |
> |---|---|---|
> | 1 | Los *checks* obligatorios son los *jobs* de `ci.yml` con `name:` **`lint`**, **`tests`** y **`e2e`**. No se renombran ni se convierten en matriz sin actualizar también la protección de la rama | GitHub busca el *check* por su nombre exacto. Si no coincide (por ejemplo, `test` o `tests (3.12)`), el PR queda para siempre en "*Expected — Waiting for status to be reported*" y no se puede integrar |
> | 2 | Primero se integra `ci.yml` y se abre un PR para que los *jobs* corran; después se marcan como obligatorios | GitHub solo deja elegir *checks* que ya se ejecutaron alguna vez en el repositorio |
> | 3 | El workflow corre **siempre**: nada de `paths:` ni `paths-ignore:` en `on:` | Si el workflow no corre, el *check* obligatorio nunca se reporta y el PR queda bloqueado |
> | 4 | `e2e` se salta con una condición `if:` cuando el PR no toca el frontend (lo detecta el *job* `detectar cambios`) | Un *job* saltado cuenta como aprobado. En `push` a `main` y en el CI nocturno, `e2e` corre siempre |
> | 5 | Cada *job* se activa cuando existe lo que necesita: `lint` e `imagen` con `app/manage.py` (HB-02), `tests` con `app/conftest.py` (HB-03) y `e2e` con `app/e2e/` (TK-03). Antes, se saltan | Los PR de solo documentación (como esta entrega) y los primeros tickets de habilitación no fallan por algo que todavía no existe |
> | 6 | Los tests marcados `lento` (planes de ejecución) solo corren en el CI nocturno | Mantiene rápido el CI de cada PR |
> | 7 | `detectar cambios`, `build de la imagen`, `contrato OpenAPI`, `herramientas del repositorio` y, desde HB-10, `respaldos (scripts de HB-10)` corren pero **no** son obligatorios | El primero es auxiliar; el segundo verifica el `Dockerfile` sin bloquear PR de documentación; los 2 siguientes revisan el contrato y los hooks y scripts, que no son código de la aplicación; `respaldos` prueba los scripts de respaldo con los contenedores levantados y tarda varios minutos |
> | 8 | **La protección de ramas solo funciona en repositorios públicos** con una cuenta gratuita de GitHub | En un repositorio privado se necesita GitHub Pro, Team o Enterprise. Sin eso, las reglas de 7.3 son un acuerdo de trabajo: antes del *merge*, el autor comprueba a mano que `lint`, `tests` y `e2e` estén en verde |

---

**Pull Request 1**

**`feat(inventario): servicio de movimientos con bloqueo de saldos y correcciones (TK-02)`** · HU-01

| Campo | Valor |
|---|---|
| Rama | `feature/TK-02-servicio-movimientos` → `main` |
| Ticket / historia | TK-02 / HU-01 · guía [`TK-02-servicio-movimientos.md`](docs/tickets/TK-02-servicio-movimientos.md) |
| Depende de | PR de TK-01 (esquema, permisos y *fixtures*), ya integrado |
| Puntos de integración | Provee 2 y 10 · consume 1, 3, 4, 7, 8 y 11 · no cambia ningún contrato |

**Qué cambia y por qué.** Agrega `services.py`, el único código que escribe en `movimiento` y `existencia`, con 4 operaciones: entrada, transferencia, baja y corrección. Cada una valida antes de escribir, bloquea los saldos en orden fijo (`SELECT ... FOR UPDATE` por `entidad_id`) y registra el movimiento en la misma transacción. Así ningún saldo queda negativo, ni siquiera con 2 usuarios a la vez, y no hay *deadlocks* entre transferencias cruzadas. Los errores de negocio son excepciones con el mismo `code` que la API (sección 4.4).

**Cómo probarlo**

```bash
dtest apps/inventario -q
dtest apps/inventario --cov=apps.inventario.services --cov=apps.inventario.exceptions --cov-branch --cov-fail-under=90
for i in $(seq 1 20); do dtest apps/inventario/tests/test_concurrencia.py -q || break; done
```

**Archivos modificados**

| Capa | Archivo | Cambio |
|---|---|---|
| Backend | `app/apps/inventario/exceptions.py` | Nuevo: 10 excepciones de dominio (una base y 9 específicas) con `code` y mensaje en español |
| Backend | `app/apps/inventario/services.py` | Nuevo: `registrar_entrada`, `transferir`, `dar_de_baja`, `corregir` y los *helpers* de bloqueo |
| Tests | `app/apps/inventario/tests/test_services.py` | Nuevo: un test por criterio de aceptación de HU-01, como `app_user` |
| Tests | `app/apps/inventario/tests/test_concurrencia.py` | Nuevo: bajas simultáneas, transferencias cruzadas y atomicidad |
| Infra | `app/requirements-dev.txt` | Modificado: `pytest-cov` |

**Checklist del autor:** definición de hecho común ✔ · los 12 criterios de aceptación de TK-02 con su test ✔ · cobertura de `services.py` ≥ 90 % ✔ · `git grep` confirma que nadie más escribe en inventario ✔ · tests de concurrencia 20 de 20 ✔.

**Métricas de impacto** (objetivos; se reemplazan por las medidas al abrir el PR)

| Métrica | Antes | Objetivo |
|---|---|---|
| Tests de `inventario` | Los de TK-01 | + ~30 (reglas, corrección y concurrencia) |
| Cobertura de `services.py` / ramas de `exceptions.py` | — | ≥ 90 % / 100 % |
| Ejecuciones seguidas de los tests de concurrencia sin fallar | — | 20 de 20 |
| Saldos que no cuadran (`v_conciliacion_existencia`) después de cada test | — | 0 |

**Riesgos y cómo revertir:** no tiene migraciones; revertir el commit de *squash* deja el esquema intacto. El riesgo es un *deadlock* no previsto: los tests de concurrencia tienen tiempo límite para detectarlo en CI y no en producción.

**Revisión** (Tech Lead o autorrevisión + IA): 2 bloqueantes (resueltos), 2 sugerencias, 1 nit

| # | Severidad | Archivo | Comentario | Resolución |
|---|---|---|---|---|
| 1 | [bloqueante] | `services.py` | `corregir` usaba `select_for_update()` sobre `Movimiento`. PostgreSQL exige permiso de `UPDATE` para `FOR UPDATE`, y `app_user` no lo tiene: en producción falla con `permission denied` | Se quitó el bloqueo; la restricción `uq_movimiento_corrige` deja pasar una sola corrección y el `IntegrityError` se traduce a `MovimientoYaCorregido` |
| 2 | [bloqueante] | `test_concurrencia.py` | El test de las 2 bajas simultáneas falla 1 de cada 10 veces: los hilos no arrancan al mismo tiempo | Se agregó `threading.Barrier(2)` y un tiempo límite por hilo; 20 de 20 en verde |
| 3 | [sugerencia] | `services.py` | Explicar en el *docstring* de `_bloquear_saldos` por qué el orden por `entidad_id` evita *deadlocks* | Hecho |
| 4 | [sugerencia] | `exceptions.py` | `DatoInvalido` debería indicar el campo, para que el formulario de TK-04 marque el campo correcto | Se agregó el atributo `campo` (punto de integración 10) |
| 5 | [nit] | `exceptions.py` | "hay 1 dosis disponibles": falta el singular | Corregido; coincide con el criterio de HU-01 |

**Lecciones aprendidas**
- **Los tests deben correr con los permisos de producción.** El comentario 1 no se habría detectado con los tests corriendo como `app_owner`. Por eso existe el *fixture* `como_app_user`, que ya está en la guía de TK-01.
- **Las pruebas de concurrencia necesitan sincronización explícita** (barrera y tiempo límite). Si no, son intermitentes y se pierde la confianza en CI.
- **Diseñar las excepciones pensando en quien las consume** (formularios y API) ahorra un cambio de contrato después.

---

**Pull Request 2**

**`feat(inventario): pantalla de existencias con filtros en vivo y diseño para celular (TK-03)`** · HU-02

| Campo | Valor |
|---|---|
| Rama | `feature/TK-03-pantalla-existencias` → `main` |
| Ticket / historia | TK-03 / HU-02 · guía [`TK-03-pantalla-existencias.md`](docs/tickets/TK-03-pantalla-existencias.md) |
| Depende de | PR de TK-01 y PR 1 (TK-02), ya integrados. Es el último de los 3: incluye la **prueba de integración** |
| Puntos de integración | Provee 9 · consume 1, 2, 5, 6, 7 y 11 · no cambia ningún contrato |

**Qué cambia y por qué.** Agrega la pantalla `/existencias/`, que pasa a ser la página de inicio. El usuario escribe "losartan" y, sin recargar, ve el saldo de cada medicamento por entidad, buscando por nombre comercial o principio activo, sin acentos. La búsqueda vive en `selectors.py`, que reutilizará el endpoint de TK-05. La misma vista responde la página completa o solo el fragmento HTMX, así la URL con filtros funciona sola. En el celular los resultados son tarjetas. Como es el último de los 3 tickets en integrarse, agrega `test_integracion.py`.

**Cómo probarlo**

```bash
dtest apps/inventario -q                                   # incluye selector, vista e integración
docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" \
    -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e e2e/ -q
# Manual: https://localhost/existencias/ como consulta.demo → escribir "losartan" → 3 resultados
```

**Archivos modificados**

| Capa | Archivo | Cambio |
|---|---|---|
| Backend | `app/apps/inventario/selectors.py` | Nuevo: `buscar_existencias` y `normalizar` |
| Backend | `app/apps/inventario/forms.py`, `views.py`, `urls.py` | Nuevos: filtros, `ExistenciasView` (página o fragmento) y la ruta |
| Frontend | `templates/inventario/existencias.html`, `_resultados.html`, `_aviso.html` | Nuevos: filtros HTMX, tabla en escritorio, tarjetas en celular, estado vacío y paginación |
| Frontend | `app/apps/inventario/templatetags/inventario_extras.py` | Nuevo: filtro `dosis` (`0.5`, `10`) |
| Frontend | `app/static/js/vendor/htmx.min.js`, `templates/base.html` | Nuevo / modificado: HTMX local y la entrada "Existencias" del menú |
| Infra | `config/settings/base.py`, `config/urls.py`, `requirements.txt`, `requirements-dev.txt` | Modificados: `django-htmx`, página de inicio, `pytest-playwright` |
| Tests | `tests/test_selectors.py`, `test_views_existencias.py`, `test_templatetags.py`, `e2e/test_existencias.py` | Nuevos |
| Tests | `app/apps/inventario/tests/test_integracion.py` | Nuevo: 5 escenarios de servicio → base → pantalla |

**Checklist del autor:** definición de hecho común ✔ · los 11 criterios de aceptación de TK-03 ✔ · prueba de integración en verde ✔ · revisado en Chrome, Firefox y a 390 px ✔ · sin errores de CSP en consola ✔ · capturas agregadas a la sección 1.3 ✔.

**Métricas de impacto** (objetivos)

| Métrica | Objetivo |
|---|---|
| Tiempo de respuesta del fragmento con el mock | < 300 ms |
| Consultas a la BD por página | Constantes: las mismas con 1 que con 13 resultados |
| Accesibilidad (Lighthouse) | ≥ 90 |
| Desplazamiento horizontal a 390 px | Ninguno |
| Escenarios de integración en verde | 5 de 5 |

**Riesgos y cómo revertir:** no tiene migraciones. Revertir el *squash* quita la pantalla, y la página de inicio vuelve a la anterior. El riesgo es que la búsqueda no use el índice trigram y se vuelva lenta con el catálogo completo; se verifica con el plan de ejecución (verificación 4 de la guía).

**Revisión:** 2 bloqueantes (resueltos), 1 sugerencia, 1 nit

| # | Severidad | Archivo | Comentario | Resolución |
|---|---|---|---|---|
| 1 | [bloqueante] | `selectors.py` | Usaba `Unaccent(Lower(...))` de `django.contrib.postgres`, que genera `UNACCENT(LOWER(...))`. No es la expresión del índice (`f_unaccent(lower(...))`), y el plan muestra *Seq Scan* | Se cambió a `_sin_acentos()`, idéntica al índice; el plan ahora usa `ix_medicamento_nombre_trgm` |
| 2 | [bloqueante] | `views.py` | Si la sesión vence mientras se busca, HTMX inserta el formulario de login dentro de la tabla de resultados | `handle_no_permission` responde `HX-Redirect` al login; test agregado |
| 3 | [sugerencia] | `_resultados.html` | `floatformat:"-2"` muestra `0.50` en lugar de `0.5` | Filtro propio `dosis`, con su test |
| 4 | [nit] | `existencias.html` | Falta `aria-live="polite"` en `#resultados` para lectores de pantalla | Agregado |

**Lecciones aprendidas**
- **Un índice por expresión solo sirve si la consulta usa exactamente la misma expresión.** Ahora la revisión de frontend pide el plan de ejecución de las búsquedas.
- **HTMX necesita pensar los casos de error**, no solo el camino feliz: sesión vencida, búsqueda demasiado corta y estado vacío.
- **Integrar el último ticket con una prueba que cruce las 3 capas** detecta contratos rotos que ningún test de un solo ticket ve.

---

**Pull Request 3**

**`feat(conteos): servicio de conteo físico con foto del saldo y cierre (TK-06)`** · HU-03

> **Ejemplo, todavía no es un PR real.** TK-06 está documentado (Ticket 6 de la sección 6) pero no implementado. Las marcas ✔, la revisión y las lecciones son ilustrativas y se reemplazarán por las reales al implementarlo. "Pull Request 3" es el número del ejemplo en esta sección, no el del PR #3 de GitHub, que reúne TK-01 a TK-04 en la rama `final-project-vmrr` y donde entrará también TK-06.

| Campo | Valor |
|---|---|
| Rama | `final-project-vmrr` → `main` (el PR #3, que reúne TK-01 a TK-06); `feature/TK-06-servicio-conteos` → `main` si se empezara desde `main` |
| Ticket / historia | TK-06 / HU-03 (Ticket 6 de la sección 6, 5 puntos) · guía [`TK-06-servicio-conteos.md`](docs/tickets/TK-06-servicio-conteos.md). La pantalla del conteo llega en TK-07 |
| Depende de | PR de TK-01 (tablas y *triggers* de conteos) y PR 1 (TK-02), ya integrados |
| Puntos de integración | Consume 1, 2, 3, 4, 7, 8 y 11, y amplía el 3 con `uq_conteo_en_proceso`. **Provee 2 nuevos:** `apps/conteos/services.py`, `selectors.py` y sus excepciones (punto 12) y los permisos de los grupos sobre los conteos (punto 18), que consumirá TK-07 |

**Qué cambia y por qué.** Implementa la mecánica del conteo de HU-03 (sección 5): iniciar un conteo por entidad y período, capturar o recapturar cada renglón guardando la **foto** del saldo registrado en ese momento, y cerrarlo. La diferencia la calcula la base de datos (columna generada). El conteo **no ajusta existencias**: TK-07 resolverá cada diferencia con los formularios de TK-04, que llaman a `services.dar_de_baja` o `registrar_entrada` de TK-02. Los selectores entregan a la pantalla los renglones, con los pendientes sin lo registrado (conteo a ciegas). Incluye la migración de permisos de los grupos para `conteos`, con el mismo patrón que `inventario/0003`, y la de `uq_conteo_en_proceso`.

**Cómo probarlo**

```bash
dtest apps/conteos apps/accounts -q
dtest apps/conteos --cov=apps.conteos.services --cov-branch --cov-fail-under=90      # un umbral por archivo
dtest apps/conteos --cov=apps.conteos.selectors --cov-branch --cov-fail-under=90
dtest apps/conteos --cov=apps.conteos.exceptions --cov-branch --cov-fail-under=100
dtest -m integracion -q                                     # los 8 escenarios, con el del conteo
```

**Archivos modificados**

| Capa | Archivo | Cambio |
|---|---|---|
| Backend | `app/apps/conteos/exceptions.py` | Nuevo: `ErrorConteo` y `ConteoCerrado` (`CONTEO_CERRADO`), `ConteoSinRenglones` (`CONTEO_SIN_RENGLONES`), `ConteoEnProceso` (`CONTEO_EN_PROCESO`), `DatoInvalido` y `CantidadInvalida` |
| Backend | `app/apps/conteos/services.py` | Nuevo: `iniciar_conteo`, `capturar_renglon` (crea o recaptura y toma la foto del saldo) y `cerrar_conteo` |
| Backend | `app/apps/conteos/selectors.py` | Nuevo: `renglones_del_conteo` (capturados y pendientes, a ciegas) y `listar_conteos` |
| BD | `app/apps/conteos/models.py` y `migrations/0007_conteo_en_proceso.py` | `uq_conteo_en_proceso`, índice único parcial `(entidad_id) WHERE estado = 'EN_PROCESO'` |
| BD | `app/apps/conteos/migrations/0006_permisos_grupos.py` | Nuevo: `view_*` para los 2 grupos; `add_*` y `change_*` de conteos para *Lectura y escritura* |
| Tests | `app/apps/conteos/tests/test_services.py`, `test_selectors.py`, `test_concurrencia.py` | Nuevos: los escenarios de HU-03 sobre los conteos del mock, como `app_user`, y las carreras de inicio, cierre y captura |
| Tests | `app/apps/conteos/tests/test_esquema.py`, `apps/accounts/tests/test_grupos.py`, `test_admin_usuarios.py`, `apps/inventario/tests/test_integracion.py` | Modificados: el índice nuevo, los permisos (10 y 25) y el escenario 8 de integración |
| Docs | `readme.md` (sección 6), `docs/tickets/integracion.md` | Puntos de integración 12 y 18; escenario 8 de la prueba de integración |

**Checklist del autor:** definición de hecho común ✔ · escenarios de HU-03 que no dependen de la pantalla, cada uno con su test ✔ · migración reversible ✔ · cobertura de `services.py` ≥ 90 % ✔ · prueba de integración en verde ✔.

**Métricas de impacto** (objetivos)

| Métrica | Objetivo |
|---|---|
| Diferencia calculada en el caso de la sección 2.6 (18 contadas contra 20 registradas) | −2 |
| Conteo 2 del mock: Omeprazol 58 contra 59 | Diferencia −1 y existencias sin cambios al cerrar |
| Cobertura de `apps/conteos/services.py` | ≥ 90 % |
| Respuestas `500` por cerrar 2 veces el mismo conteo | 0: siempre `ConteoCerrado` |
| Respuestas `500` por iniciar un segundo conteo del Hogar con el conteo 2 abierto | 0: siempre `ConteoEnProceso` |

**Riesgos y cómo revertir:** ejecutar `./scripts/migrate.sh conteos 0005` para quitar el índice y los permisos, y después revertir los commits de TK-06 en la rama (con `git revert`, sin reescribir la historia del PR #3; ya en `main`, el *squash* del PR). No toca datos de inventario: el conteo nunca ajusta existencias.

**Revisión:** 2 bloqueantes (resueltos), 1 sugerencia

| # | Severidad | Archivo | Comentario | Resolución |
|---|---|---|---|---|
| 1 | [bloqueante] | `services.py` | Si 2 usuarios cierran el mismo conteo a la vez, el segundo choca con el *trigger* `tg_conteo_cerrado` y la pantalla mostraría un error `500` | `cerrar_conteo` (y `capturar_renglon`) bloquean el conteo con `select_for_update(no_key=True)` (`app_user` sí tiene `UPDATE` en `conteo_fisico`), validan el estado y lanzan `ConteoCerrado`; test con 2 hilos y una prueba determinista de espera |
| 2 | [bloqueante] | `services.py` | `cerrar_conteo` permitía cerrar un conteo sin renglones | Lanza `ConteoSinRenglones`, con el mensaje de HU-03 |
| 3 | [sugerencia] | `services.py` | La foto del saldo se calculaba sumando movimientos; `existencia.saldo` ya es ese dato y está conciliado | Se lee `existencia.saldo` (0 si la fila no existe) |

**Lecciones aprendidas**
- **Los *triggers* son la última barrera, no el mensaje al usuario.** Si el servicio no valida antes, el usuario ve un error `500` en lugar de un mensaje claro. Esto se agregó a los criterios de revisión de backend.
- **El patrón de la migración de permisos se repite en cada app nueva.** Conviene convertirlo en una función compartida antes de TK-07.
- **Que el conteo no ajuste existencias simplificó el servicio:** no necesita bloquear saldos, porque las diferencias se resuelven con el servicio de TK-02, que ya está probado.

**Documentación proceso para esta seccion:** [07-pull-requests.md](07-pull-requests.md)
