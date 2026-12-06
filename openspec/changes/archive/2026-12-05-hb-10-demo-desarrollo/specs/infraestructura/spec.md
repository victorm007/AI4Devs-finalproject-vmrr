# Spec Delta

## MODIFIED Requirements

### Requirement: Demo en una máquina local

La máquina de la demo DEBE (MUST) ser la instalación de desarrollo de la sección 1.4 del readme (`config.settings.local`, la imagen con las herramientas de desarrollo y `DB_OWNER_CREATEDB=true`), con el Hogar de la demo y el mock, sin respaldos ni cron, con nginx publicado solo en `127.0.0.1` y sin compartir volúmenes con otra copia del proyecto en el mismo equipo. Así, quien revisa sigue el guion y corre las pruebas en la misma instalación (readme, sección 2.4, punto 5; ADR-0026 y ADR-0030).

#### Scenario: make reset y make mock dejan lista la demo (HB-10, criterio de la máquina de demo)

- **GIVEN** la máquina de la demo, con `HOGAR_NOMBRE=Hogar Gerontológico Demo`, `config.settings.local`, `INSTALAR_DEV=true` y `DB_OWNER_CREATEDB=true` en su `.env`, sin `RESPALDO_*`
- **WHEN** se ejecutan `make candado` y después `make reset && make mock`
- **THEN** el candado deja pasar, y el resumen del mock muestra 28 movimientos y 13 existencias
- **AND** `consulta.demo` y `operador.demo` entran por <https://localhost> y el guion de la sección 3.4 del readme se puede seguir
- **AND** `docker compose ps` muestra nginx solo en `127.0.0.1:80` y `127.0.0.1:443`, y `web` y `db` sin puertos publicados
- **AND** la negativa del candado con otro `HOGAR_NOMBRE` o con `RESPALDO_DESTINATARIO` es la del Scenario "El candado deja pasar desarrollo y demo y se niega en el servidor (HB-10, criterios 6 y 10)"

#### Scenario: Las pruebas opcionales corren en la demo sin tocar el mock (HB-10, paso 15.5; ADR-0030)

- **GIVEN** la máquina de la demo recién preparada con `make reset && make mock`
- **WHEN** quien revisa el proyecto decide ejecutar `make test` y `make e2e`, que la demo no necesita
- **THEN** las 2 terminan sin fallas, con la base de tests que crea pytest
- **AND** la base de la demo sigue con los datos del mock

#### Scenario: La demo no comparte la base con la copia de desarrollo del mismo equipo (HB-10, pasos 15.5 y 15.6)

- **GIVEN** la máquina de la demo en el mismo equipo que una copia de desarrollo, con su propio Docker Engine (una WSL, paso 15.5) o en el mismo Docker con otro `COMPOSE_PROJECT_NAME` (paso 15.6)
- **WHEN** se ejecuta `make reset` en la demo
- **THEN** los volúmenes de la copia de desarrollo siguen ahí
- **AND** la demo del 5 de diciembre de 2026 usó la primera vía
