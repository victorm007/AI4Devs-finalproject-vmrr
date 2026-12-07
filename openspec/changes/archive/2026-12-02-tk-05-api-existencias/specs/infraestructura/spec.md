# Spec Delta

## MODIFIED Requirements

### Requirement: Servicio web disponible

El servicio `web` DEBE (MUST) arrancar después de que `db` esté sana y atender peticiones con Gunicorn en el puerto 8000.

#### Scenario: Arranque de los servicios (HB-02, criterio 1)

- **GIVEN** un archivo `.env` con las variables requeridas
- **WHEN** se ejecuta `docker compose up -d`
- **THEN** `db` queda `healthy`
- **AND** `web` queda corriendo sin reinicios

#### Scenario: Configuración de Django válida (HB-02, criterio 1)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se ejecuta `python manage.py check` en `web`
- **THEN** la salida es `System check identified no issues (1 silenced).`

#### Scenario: Gunicorn atiende peticiones (HB-02, criterio 2)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se hace una petición a `http://localhost:8000/` desde el contenedor
- **THEN** la respuesta es `404`
- **AND** la cabecera `Server` indica `gunicorn`

#### Scenario: Definición del servicio web (HB-02, descripción técnica)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se inspecciona su configuración
- **THEN** está en las redes `frontend` y `backend`
- **AND** monta `./app` en `/app`, el volumen `static` en `/app/staticfiles` y `./docs/api` en `/docs/api`, de solo lectura (TK-05)
- **AND** espera a que `db` esté `healthy`

#### Scenario: El contrato de la API dentro del contenedor (TK-05, descripción técnica)

- **GIVEN** el servicio `web` corriendo
- **WHEN** se lee `/docs/api/openapi.yaml` y se intenta crear un archivo en `/docs/api`
- **THEN** la primera línea es `openapi: 3.2.0`
- **AND** la escritura falla, porque el montaje es de solo lectura
