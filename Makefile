# Atajos de desarrollo local (readme, sección 1.4). El CI usa los comandos directos.
# Las recetas van indentadas con tabulador.
SHELL := /bin/bash
.DEFAULT_GOAL := help

# Una sola regla para .env, la misma de scripts/leer_env.sh, migrate.sh y los respaldos (HB-10):
# el entorno, y aquí también la línea de comandos de make, mandan; lo que no traen sale de la
# última línea de .env que lo define, como en docker compose (tail), completa (con espacios) y
# sin el \r de un .env en CRLF.
# Sin .env, vacío. El Makefile no hace -include .env: solo lee las 4 variables que usa, así que
# make -p no imprime las contraseñas de .env. Los valores no deben llevar $, # ni comillas.
# Sin "export": las recetas usan los valores con $(...) y docker compose lee .env por su
# cuenta. Exportarlos haría que compose prefiriera la copia de make, que en Windows (GNU Make
# de GnuWin32) cambia la codificación de los acentos: "Gerontológico" llegaba a web como
# "GerontolÃ³gico". También evita pasar las contraseñas a cada proceso hijo.
leer_env = $(shell sed -n 's/^$(1)=//p' .env 2>/dev/null | tail -n 1 | tr -d '\r')
ENV_HOGAR_NOMBRE := $(call leer_env,HOGAR_NOMBRE)
ENV_DJANGO_SETTINGS_MODULE := $(call leer_env,DJANGO_SETTINGS_MODULE)
ENV_RESPALDO_DESTINATARIO := $(call leer_env,RESPALDO_DESTINATARIO)
ENV_POSTGRES_DB := $(call leer_env,POSTGRES_DB)
ifeq ($(origin HOGAR_NOMBRE),undefined)
HOGAR_NOMBRE := $(ENV_HOGAR_NOMBRE)
endif
ifeq ($(origin DJANGO_SETTINGS_MODULE),undefined)
DJANGO_SETTINGS_MODULE := $(ENV_DJANGO_SETTINGS_MODULE)
endif
ifeq ($(origin RESPALDO_DESTINATARIO),undefined)
RESPALDO_DESTINATARIO := $(ENV_RESPALDO_DESTINATARIO)
endif
ifeq ($(origin POSTGRES_DB),undefined)
POSTGRES_DB := $(ENV_POSTGRES_DB)
endif

DC    := docker compose
# La contraseña de app_owner la lee el shell al ejecutar la receta, no make: así ni el eco de
# la receta, ni make -n, ni --trace, ni make -p la muestran (solo la expresión). Sigue la misma
# regla: manda DB_OWNER_PASSWORD del entorno si está definida; si no, la última línea de .env
# que la define, como en docker compose (tail), sin el \r de un .env con fin de línea CRLF (tr).
# Con :=, $$ queda como $ y make no la expande. La receta la pone en el entorno de docker
# compose, entre comillas para un valor con espacios, y -e DB_PASSWORD sin valor la copia de ahí:
# no va en sus argumentos ni aparece en ps.
CLAVE_OWNER := $${DB_OWNER_PASSWORD-$$(sed -n 's/^DB_OWNER_PASSWORD=//p' .env | tail -n 1 | tr -d '\r')}
OWNER := -e DB_USER=app_owner -e DB_PASSWORD
T ?=

# Candado (HB-10, ADR-0026): reset y mock solo en desarrollo y en la demo, nunca en el servidor del
# hogar. Mira las señales en las 2 fuentes, el valor que usa make (entorno, línea de comandos o
# .env) y el que trae .env, y se niega si cualquiera muestra una: así el entorno no tapa una señal
# de .env. Un .env que existe y no se puede leer también es una señal: sus valores no se ven, y
# en el servidor del hogar .env es solo del usuario hogar (chmod 600).
DEMO_HOGAR := Hogar Gerontológico Demo
ENV_ILEGIBLE := $(shell [ -e .env ] && [ ! -r .env ] && echo si)
define solo_demo
@if [ -n "$(RESPALDO_DESTINATARIO)" ] || [ -n "$(ENV_RESPALDO_DESTINATARIO)" ] || [ -e /etc/cron.d/hogar ] \
	    || [ -n "$(ENV_ILEGIBLE)" ] \
	    || { [ "$(HOGAR_NOMBRE)" != "$(DEMO_HOGAR)" ] && { [ -n "$(HOGAR_NOMBRE)" ] || [ "$(DJANGO_SETTINGS_MODULE)" = "config.settings.prod" ]; }; } \
	    || { [ "$(ENV_HOGAR_NOMBRE)" != "$(DEMO_HOGAR)" ] && { [ -n "$(ENV_HOGAR_NOMBRE)" ] || [ "$(ENV_DJANGO_SETTINGS_MODULE)" = "config.settings.prod" ]; }; }; then \
	    echo "make $@: esto parece el servidor del hogar (HOGAR_NOMBRE '$(HOGAR_NOMBRE)', respaldos configurados o /etc/cron.d/hogar). En el servidor del hogar, make $@ no se ejecuta."; \
	    exit 1; fi
endef

.PHONY: help up down reset actualizar migrate superuser static mock test test-ci e2e lint format check-migrations shell psql openapi backup restore restore-ensayo candado

# Entre comillas: con make -f C:\ruta\Makefile, bash se comería las barras invertidas
help: ## Lista los comandos disponibles
	@grep -hE '^[a-z0-9-]+:.*## ' "$(firstword $(MAKEFILE_LIST))" | awk -F':.*## ' '{printf "  make %-17s %s\n", $$1, $$2}'

up: ## Levanta los contenedores
	$(DC) up -d --build
down: ## Detiene los contenedores
	$(DC) down
# Después de down -v, nginx no tiene estáticos: sin collectstatic, el login sale sin estilos
reset: ## Borra la base LOCAL y la recrea con las migraciones (solo desarrollo y demo)
	$(solo_demo)
	$(DC) down -v && $(DC) up -d --build && ./scripts/migrate.sh && $(DC) exec web python manage.py collectstatic --noinput
actualizar: ## Pone al día imagen, migraciones y estáticos tras traer cambios
	$(DC) up -d --build && ./scripts/migrate.sh && $(DC) exec web python manage.py collectstatic --noinput
migrate: ## Aplica las migraciones como app_owner
	./scripts/migrate.sh
superuser: ## Crea el usuario Administrador
	$(DC) exec web python manage.py createsuperuser
static: ## Ejecuta collectstatic
	$(DC) exec web python manage.py collectstatic --noinput
mock: ## Carga el dataset mock (solo desarrollo y demo, en una base recién migrada)
	$(solo_demo)
	$(DC) cp app/fixtures/mock/. db:/tmp/mock/
	$(DC) exec db sh -c 'psql -U app_owner -d "$$POSTGRES_DB" -v ON_ERROR_STOP=1 -f /tmp/mock/cargar_mock.sql'
test: ## Corre los tests, sin los e2e (uno solo: make test T=ruta::nombre_del_test; los e2e, con make e2e)
	DB_PASSWORD="$(CLAVE_OWNER)" $(DC) exec $(OWNER) web pytest -q -m "not e2e" $(T)
test-ci: ## Corre lo mismo que el CI en cada PR, con cobertura
	DB_PASSWORD="$(CLAVE_OWNER)" $(DC) exec $(OWNER) web pytest -m "not e2e and not lento" --cov=apps --cov-fail-under=80
e2e: ## Corre las pruebas de extremo a extremo con Playwright
	DB_PASSWORD="$(CLAVE_OWNER)" $(DC) exec $(OWNER) -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e e2e/ -q
lint: ## Revisa Python (ruff) y plantillas (djLint) sin modificar archivos
	$(DC) exec web ruff check . && $(DC) exec web ruff format --check .
	$(DC) exec web djlint . --check && $(DC) exec web djlint . --lint
# djlint --reformat termina con 1 cuando cambia algún archivo, y eso no es un error: entonces
# djlint --check distingue si quedó bien formateado o si hubo un fallo real
format: ## Formatea Python (ruff) y plantillas (djLint)
	$(DC) exec web ruff format . && $(DC) exec web ruff check --fix .
	$(DC) exec web djlint . --reformat --quiet || $(DC) exec web djlint . --check
check-migrations: ## Comprueba que no falten migraciones
	$(DC) exec web python manage.py makemigrations --check --dry-run
shell: ## Abre el shell de Django (como app_user)
	$(DC) exec web python manage.py shell
psql: ## Abre psql como app_owner
	$(DC) exec db psql -U app_owner -d "$(POSTGRES_DB)"
openapi: ## Valida el contrato OpenAPI
	npx @redocly/cli lint docs/api/openapi.yaml
backup: ## Respaldo cifrado de la base (antes de cada actualización)
	./scripts/backup_db.sh
restore: ## Restaura un respaldo en la base vacía: make restore F=archivo.dump.gpg (o F=-)
	./scripts/restore_db.sh "$(F)"
restore-ensayo: ## Ensayo de restauración en una base aparte: make restore-ensayo F=archivo.dump.gpg (o F=-)
	./scripts/restore_db.sh --ensayo "$(F)"
candado: ## Comprueba el candado de reset y mock, sin borrar ni cargar nada
	$(solo_demo)
	@echo "candado: deja pasar (desarrollo o demo)"
