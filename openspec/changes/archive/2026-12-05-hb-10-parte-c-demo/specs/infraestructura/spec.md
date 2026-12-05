# Spec Delta

## ADDED Requirements

### Requirement: Demo en una máquina local

La máquina de la demo DEBE (MUST) correr la misma imagen y `config.settings.prod` que producción, con el Hogar de la demo y el mock, sin respaldos ni cron, con nginx publicado solo en `127.0.0.1` y sin compartir volúmenes con otra copia del proyecto en el mismo equipo (readme, sección 2.4, punto 5; ADR-0026).

#### Scenario: make reset y make mock dejan lista la demo (HB-10, criterio de la máquina de demo)

- **GIVEN** la máquina de la demo, con `HOGAR_NOMBRE=Hogar Gerontológico Demo` y `config.settings.prod` en su `.env`, sin `RESPALDO_*`
- **WHEN** se ejecutan `make candado` y después `make reset && make mock`
- **THEN** el candado deja pasar, y el resumen del mock muestra 28 movimientos y 13 existencias
- **AND** `check --deploy` responde `System check identified no issues (3 silenced).`
- **AND** `consulta.demo` y `operador.demo` entran por <https://localhost> y el guion de la sección 3.4 del readme se puede seguir

#### Scenario: El candado se niega en la máquina de la demo con una señal del servidor (HB-10, criterio de la máquina de demo)

- **GIVEN** la máquina de la demo
- **WHEN** se ejecuta `make candado` con otro `HOGAR_NOMBRE`, o con `RESPALDO_DESTINATARIO` definida
- **THEN** se niega con "esto parece el servidor del hogar", y la base de la demo no cambia

#### Scenario: La demo publica solo en la propia máquina (HB-10, paso 15)

- **GIVEN** la máquina de la demo con `NGINX_IP=127.0.0.1`
- **WHEN** se ejecuta `docker compose ps`
- **THEN** nginx muestra `127.0.0.1:80->80/tcp` y `127.0.0.1:443->443/tcp`, y ni `web` ni `db` publican puertos

#### Scenario: La demo no comparte la base con otra copia del mismo equipo (HB-10, paso 15.6)

- **GIVEN** la máquina de la demo en el mismo equipo que una copia de desarrollo
- **WHEN** se ejecuta `make reset` en la demo
- **THEN** los volúmenes de la copia de desarrollo siguen ahí, porque la demo corre en otro Docker o con otro nombre de proyecto de Compose
