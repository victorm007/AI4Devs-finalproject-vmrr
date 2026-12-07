# ADR-0030 · La demo es la instalación de desarrollo, con el mock

- **Estado:** Aceptado
- **Fecha:** 2026-12-05
- **Supersede a:** en parte [ADR-0026](0026-despliegue-servidor-del-hogar-y-demo-local.md), solo en el punto de la **Decisión** "La demo usa la configuración de producción (`config.settings.prod`, imagen sin herramientas de desarrollo)" y en la consecuencia positiva "La demo es la misma aplicación que producción, con la misma configuración y la misma imagen, solo con otros datos". También en el video que ADR-0026 deja "como respaldo para quien evalúe a distancia" (**Alternativas** y **Consecuencias negativas**): quien evalúa a distancia instala la demo desde el repositorio. El resto de ADR-0026 sigue vigente: la demo corre en una máquina local, con `mkcert` para `localhost`, el Hogar de la demo, el mock, sin respaldos ni cron y con el candado de `make reset` y `make mock`.
- **Capabilities afectadas:** `infraestructura` (la máquina de la demo)
- **Fuentes:** `readme.md` §1.4, §2.4 (punto 5), §2.6, §3.4 y §6 (HB-10, parte C); guía de HB-10, paso 15

## Contexto

La demo es para revisores del proyecto. Además de recorrer el guion con el mock (§3.4), necesitan correr las pruebas: `make test`, `make test-ci` y `make e2e` (§2.6).

Con ADR-0026, la demo usa la configuración de producción y una imagen sin herramientas de desarrollo. La guía de HB-10 (paso 15.3) lo concretaba con `config.settings.prod`, `INSTALAR_DEV=false` (sin pytest ni Playwright) y `DB_OWNER_CREATEDB=false` (pytest no puede crear la base de tests). Así no corre ninguna prueba. Para correrlas, quien revisa tendría que montar además la instalación de desarrollo de la sección 1.4, que ya carga el mock y sirve para el guion.

Encender solo las 2 variables no basta. En el contenedor, `DJANGO_SETTINGS_MODULE=config.settings.prod` le gana al `config.settings.local` de `app/pyproject.toml`, y los tests correrían con la configuración de producción, que ni el CI ni el desarrollo usan.

## Decisión

- **La demo es la instalación de desarrollo de la sección 1.4 del readme**: `config.settings.local`, la imagen con las herramientas de desarrollo (`INSTALAR_DEV=true`) y `DB_OWNER_CREATEDB=true`, los valores que ya trae `.env.example`.
- Lo que la hace demo no cambia: el Hogar de la demo (`HOGAR_NOMBRE=Hogar Gerontológico Demo`), el mock (`make reset && make mock` antes de cada presentación), sin respaldos ni cron, con el candado, contraseñas generadas en su `.env` y `NGINX_IP=127.0.0.1`, para publicar nginx solo en la propia máquina.
- Las pruebas son opcionales: quien revisa las corre, y quien solo presenta puede saltárselas. Corren en una base de tests aparte, así que no tocan los datos del mock.
- La configuración de producción (`config.settings.prod` y `check --deploy`) se comprueba en el servidor del hogar (HB-10, parte B) y en su ensayo en una máquina virtual, no en la demo.

## Alternativas consideradas

- **Producción con las herramientas de desarrollo:** `config.settings.prod` con `INSTALAR_DEV=true` y `DB_OWNER_CREATEDB=true`. Obliga a cambiar el `Makefile` para forzar `pytest --ds=config.settings.local`, y la suite nunca se probó así. Se descarta: es más trabajo y más riesgo, y la demo seguiría sin ser exactamente producción.
- **2 instalaciones:** la de desarrollo para las pruebas y una demo de producción aparte. Se descarta: quien revisa tendría que montar 2 veces el proyecto, o elegir entre ver las pruebas y ver la configuración de producción.

## Consecuencias

**Positivas:**
- Una sola instalación sirve para el guion, el mock y las pruebas.
- La guía de la demo se reduce a la sección 1.4 del readme, más `NGINX_IP` y las contraseñas generadas.
- Lo que se ve en la demo es lo mismo que prueba el CI.
- Quien evalúa a distancia instala la demo desde el repositorio y la recorre por su cuenta, así que ya no hace falta el video grabado que ADR-0026 dejaba como respaldo. Las pruebas automatizadas son opcionales: la demo funciona igual sin correrlas.

**Negativas:**
- La demo ya no muestra lo propio de `config.settings.prod`: `DEBUG` fijo en `False` (en la demo depende de `.env`, que trae `False`), `HOGAR_NOMBRE` obligatoria y `check --deploy` sin avisos. Gunicorn corre con `--reload`. La configuración común de HTTPS, CSP y *cookies* `Secure` está en `config/settings/base.py`, así que la demo sí la tiene. Lo demás solo se ve en el servidor del hogar.
- La imagen de la demo es más grande y tarda más en construirse la primera vez, porque trae Playwright y Chromium.
- `DB_OWNER_CREATEDB=true` deja que `app_owner` cree bases. En la demo no importa, porque sus datos son ficticios y nginx publica solo en `127.0.0.1`.
