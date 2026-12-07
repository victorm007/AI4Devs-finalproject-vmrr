## Índice

0. [Ficha del proyecto](#0-ficha-del-proyecto)
1. [Descripción general del producto](#1-descripción-general-del-producto)
2. [Arquitectura del sistema](#2-arquitectura-del-sistema)
3. [Modelo de datos](#3-modelo-de-datos)
4. [Especificación de la API](#4-especificación-de-la-api)
5. [Historias de usuario](#5-historias-de-usuario)
6. [Tickets de trabajo](#6-tickets-de-trabajo)
7. [Pull requests](#7-pull-requests)

---
> **NOTA:** la sección [0.4](#04-url-del-proyecto) explica cómo evaluar - instalar, probar la demo, los test automatizados. El video del demo $\Rightarrow$[![Demo](/images/yt_icon_red_digital_icon_resized_32_yt_format.png)](https://youtu.be/cii4HtRCWlU)

 

## 0. Ficha del proyecto

### **0.1. Tu nombre completo:**
Victor Manuel Ramirez Ruvalcaba
### **0.2. Nombre del proyecto:**
Gestion Medicamentos Hogar Gerontologico
### **0.3. Descripción breve del proyecto:**
**Gestión de Medicamentos – Hogar Gerontológico** es una aplicación web responsive (computadora y celular) para controlar el inventario de medicamentos de un hogar de adultos mayores. Gestiona las existencias **por entidad** (cada residente tiene su propio inventario y el hogar es una entidad más), registra entradas indicando quién entregó el medicamento, transferencias entre entidades y bajas por motivo. Permite filtrar por residente, nombre comercial o principio activo, y realizar conteos físicos comparados contra lo registrado. Se despliega inicialmente en un servidor local (con posibilidad de migrar a un servicio de hosting), con acceso por usuario en dos niveles (solo lectura / lectura y escritura) y protección de los datos personales y de salud de los residentes conforme a la LFPDPPP (México).

### **0.4. URL del proyecto**

**Cómo evaluar**

1. **Aplicación**: la aplicación se despliega dentro de las instalaciones del hogar, en una PC dedicada; se canceló el despliegue en un VPS (ADR-0026). No hay una URL pública: la demo se instala en local siguiendo [0.6](#06-cómo-instalar-la-demo-en-tu-máquina-local), y el despliegue está descrito en [2.4](#24-infraestructura-y-despliegue).
2. **Vídeo:** El Demo aqui $\Rightarrow$[![Demo](/images/yt_icon_red_digital_icon_resized_32_yt_format.png)](https://youtu.be/cii4HtRCWlU)
3. **CI:** En cada pull request corren el lint (ruff y djLint), los tests con PostgreSQL 17 (servicios, vistas, integración y contratos de la API, con cobertura ≥ 80 %), los E2E con Playwright (si el PR toca el frontend), el build de la imagen, el lint del contrato OpenAPI, las herramientas del repositorio y los tests de los respaldos.
4. **Tests:** qué se prueba en cada nivel y las cifras actuales, en [2.6](#26-tests). Correr las pruebas: `make test`, `make test-ci`, `make e2e` y por marcador. No corras `make test` y `make e2e` al mismo tiempo porque crean y borran la misma BD y chocan. 
5. **Resetear mock:** Para dejar el mock como nuevo, corre `make reset && make mock`. No tiene que ver con las de prueba.
6. **Uso de la IA:** [`prompts.md`](prompts.md) (los prompts principales de cada fase y los mas relevantes), los changes de OpenSpec en [`openspec/changes/archive/`](openspec/changes/archive/) y las instrucciones del agente en [`CLAUDE.md`](CLAUDE.md).

**Acceso de prueba** (en https://localhost y con el mock cargado, datos 100 % ficticios; [sección 3.4](#34-datos-de-prueba-mock-para-demo-y-desarrollo)):

| Usuario | Grupo | Contraseña demo |
|---|---|---|
| `consulta.demo` | Solo lectura | `DemoLectura2026!` |
| `operador.demo` | Lectura y escritura | `DemoEscritura2026!` |

> El Administrador se crea aparte con `createsuperuser`. En producción las credenciales son otras.


### 0.5. URL o archivo comprimido del repositorio

> - Rama entrega: https://github.com/victorm007/AI4Devs-finalproject-vmrr/tree/final-project-vmrr
> - PR: https://github.com/victorm007/AI4Devs-finalproject-vmrr/pull/3

### 0.6. Cómo instalar la demo en tu máquina local

La demo es la instalación de desarrollo de la [sección 1.4](#14-instrucciones-de-instalación), con el Hogar de la demo y el dataset mock (ADR-0030). Sus pasos están en la **[guía de HB-10, paso 15 ("Prepara la máquina de la demo")](https://github.com/victorm007/AI4Devs-finalproject-vmrr/blob/final-project-vmrr/docs/tickets/HB-10-despliegue-hogar.md)**. Como lo haría quien revisa:

1. **Instalar la [sección 1.4](#14-instrucciones-de-instalación) completa** por uno de sus 3 caminos: Docker, `make`, `mkcert` y su bloque de 6 pasos, una línea a la vez. Ese bloque genera las contraseñas del `.env` (con `NGINX_IP=127.0.0.1`, que es para la demo), emite el certificado, levanta los contenedores, migra y carga el mock.
2. **Si la demo corre en una WSL**, instalar la CA de `mkcert` en Windows con `certutil.exe` (paso 15.2). Sin ese paso, el navegador responde `NET::ERR_CERT_AUTHORITY_INVALID`.
3. **Comprobar el `.env` de la demo** sin mostrar los secretos (paso 15.3), con `make candado` al final.
4. **Seguir el [guion de 10 pasos](#guion-demo)** en <https://localhost>, con `consulta.demo` y `operador.demo`. Sus contraseñas están en la [tabla de usuarios de la sección 3.4](#usuarios-demo).
5. **Antes de presentar una demo que ya se usó**, dejarla como nueva con `make reset && make mock` (paso 15.4).
6. **Los comandos con su resultado esperado** están en la sección 5, punto 8, de la guía. Si algo falla, la tabla de la sección 7 ("Si te bloqueas") tiene los síntomas conocidos.

---

## 1. Descripción general del producto

> Describe en detalle los siguientes aspectos del producto:

### **1.1. Objetivo:**

> Propósito del producto. Qué valor aporta, qué soluciona, y para quién.

En un hogar gerontológico el control manual de medicamentos genera incertidumbre: no se sabe con certeza cuánto medicamento hay de cada residente, quién lo entregó, qué ocurrió con el sobrante de un residente que egresó o falleció, ni si lo que hay físicamente coincide con lo registrado.

El producto ofrece a la **administración / dirección** del hogar un inventario confiable y consultable desde cualquier dispositivo, que separa claramente qué medicamento pertenece a cada residente y cuál al hogar, y facilita el **corte mensual** de existencias.

**Contexto de uso:** una sola sede, aproximadamente 20 residentes y de 1 a 3 usuarios del sistema.

### **1.2. Características y funcionalidades principales:**

> Enumera y describe las características y funcionalidades específicas que tiene el producto para satisfacer las necesidades identificadas.

**Funcionales**

1. **Catálogo de medicamentos (alta / baja / cambio):** nombre comercial, principio activo, tipo (genérico u original), presentación y concentración. Búsqueda y filtrado por nombre o principio activo. No se controla por lote.
2. **Gestión de entidades:** alta, baja y cambio de residentes (nombre, fecha de nacimiento, estado: activo / egresado / fallecido). El hogar existe como entidad propia.
3. **Existencias por entidad (controladas en dosis):**
   - **Entradas:** registro de quién entregó el medicamento (familiar, el hogar, otro).
   - **Transferencias** entre entidades (hogar → residente, residente → hogar, residente → residente), por ejemplo para reasignar sobrantes tras un egreso o defunción.
   - **Bajas por motivo:** consumo / administración, caducidad, merma, rotura, devolución a la familia, defunción y egreso. La baja por caducidad se registra manualmente al detectar el medicamento vencido.
4. **Pauta del residente:** registro de dosis y frecuencia de cada medicamento por residente (informativo; no incluye registro de administración por turno).
5. **Filtros combinados** por residente, nombre de medicamento y principio activo.
6. **Inventario físico y reportes (en pantalla e impresos):**
   - Conteo físico a demanda por residente y por rango de fechas (inicio y fin), comparando existencia física contra lo registrado y resaltando diferencias.
   - Reporte mensual de movimientos y existencias para la dirección, **en pantalla e imprimible**. La misma página HTML trae una versión para imprimir, que se imprime desde el navegador de la computadora o del celular. La pueden ver e imprimir los usuarios de los 2 niveles.
7. **Usuarios y niveles de acceso globales:** el Administrador da de alta a los usuarios y les asigna su nivel.
   - *Solo lectura:* consulta y reportes.
   - *Lectura y escritura:* todas las operaciones anteriores.
8. **Trazabilidad mínima:** cada movimiento de inventario guarda el usuario que lo registró y la fecha/hora.

**No funcionales**

- **Accesibilidad:** cliente web responsive, utilizable desde computadora y celular.
- **Despliegue:** servidor local en el hogar; la solución debe poder migrarse a un servicio de hosting sin cambios de arquitectura.
- **Seguridad:** autenticación con contraseñas cifradas (hash), sesiones con expiración, comunicación por HTTPS, autorización por nivel de acceso validada en el backend y respaldos periódicos de la base de datos.
- **Privacidad:** tratamiento de datos personales y de salud (nombre, fecha de nacimiento, medicamentos) conforme a la LFPDPPP, con aviso de privacidad. Cada hoja impresa del reporte mensual lleva una leyenda que la identifica como documento confidencial con datos personales y de salud.
- **Escala:** dimensionado para una pequeña empresa (1 sede, ~20 residentes, 1 a 3 usuarios).

**Fuera de alcance (MVP)**

Registro de administración por turno (MAR), alertas de stock mínimo o caducidad, control por lote, insumos distintos a medicamentos, multisede, exportación a PDF/Excel generada por el servidor (el reporte mensual se imprime desde el navegador, cuyo diálogo de impresión también permite guardarlo como PDF), bitácora de auditoría completa e integraciones con sistemas externos.

### **1.3. Diseño y experiencia de usuario:**

> Proporciona imágenes y/o videotutorial mostrando la experiencia del usuario desde que aterriza en la aplicación, pasando por todas las funcionalidades principales.

**Consulta de existencias (HU-02, TK-03).** Es la página de inicio después del login. El usuario escribe "losartan" y, sin recargar la página, ve cuánto queda de cada Medicamento en el Hogar y en cada residente. Las 2 capturas son con el dataset mock y el usuario `consulta.demo`.

| Escritorio (tabla) | Celular, 390 px (tarjetas, sin desplazamiento horizontal) |
|---|---|
| ![Consulta de existencias en escritorio: búsqueda "losartan" con 3 renglones](docs/capturas/TK-03/existencias-escritorio.png) | ![Consulta de existencias en el celular: las mismas 3 existencias como tarjetas](docs/capturas/TK-03/existencias-celular.png) |

### **1.4. Instrucciones de instalación:**
> Documenta de manera precisa las instrucciones para instalar y poner en marcha el proyecto en local (librerías, backend, frontend, servidor, base de datos, migraciones y semillas de datos, etc.)

> **Estado:** pasos comprobados el 3 de diciembre de 2026 en 3 Ubuntu 24.04 limpias: instalación, datos de ejemplo, inicio de sesión, `make test` y `make e2e`. Una, sobre WSL, usó Docker Desktop, ya instalado (camino B). Las otras 2 instalaron Docker Engine desde cero (camino C): una sobre WSL y otra en una máquina virtual con Ubuntu Server. Falta probar el camino A desde cero.

**Requisitos:** Git, Docker con Docker Compose v2, `make` y [`mkcert`](https://github.com/FiloSottile/mkcert) (para el HTTPS local). Elige **un** camino:

| Camino | Docker | Dónde se escriben los comandos |
|---|---|---|
| A. Windows | Docker Desktop | Git Bash |
| B. Windows con WSL | Docker Desktop | La terminal de Ubuntu |
| C. Ubuntu sin Windows | Docker Engine | La terminal de Ubuntu |

**A. Windows.** En PowerShell; después abre Docker Desktop, espera a que arranque y usa Git Bash:

```powershell
winget install Git.Git Docker.DockerDesktop ezwinports.make FiloSottile.mkcert
```

**B. Windows con WSL.** Instala [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) en Windows. Ábrelo, entra a *Settings > Resources > WSL Integration*, activa tu Ubuntu y elige *Apply*. No instales otro Docker dentro de Ubuntu. Después, en Ubuntu:

```bash
sudo apt update && sudo apt install -y git make mkcert libnss3-tools
```

**C. Ubuntu sin Windows.** Son los [pasos oficiales de Docker](https://docs.docker.com/engine/install/ubuntu/). El grupo `docker` da permisos equivalentes a los de administrador:

```bash
sudo apt update
sudo apt install -y ca-certificates curl git make mkcert libnss3-tools
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"      # cierra la sesión y vuelve a entrar para que aplique
```

**Si el camino C corre en una WSL** (Ubuntu dentro de Windows, con su propio Docker Engine), comprueba antes del `apt install` que la distribución arranca con systemd: Docker Engine lo necesita para iniciar como servicio.

```bash
ps -p 1 -o comm=                     # debe responder: systemd
cat /etc/wsl.conf                    # debe tener [boot] y systemd=true
```

Si `ps` no responde `systemd`, agrega esas 2 líneas y reinicia la distribución desde PowerShell con `wsl --shutdown`. El comando solo las agrega si faltan: las distribuciones recientes de Ubuntu ya las traen, y una clave repetida hace que WSL avise `Duplicated config key 'boot.systemd'` al arrancar:

```bash
grep -q '^systemd=true' /etc/wsl.conf 2>/dev/null || printf '[boot]\nsystemd=true\n' | sudo tee -a /etc/wsl.conf
```

Si ya ves ese aviso, deja una sola sección `[boot]` con `systemd=true` en `/etc/wsl.conf` (`sudo nano /etc/wsl.conf`) y reinicia la distribución con `wsl --terminate <distribución>`.

En esa distribución no actives la integración de Docker Desktop (*Settings > Resources > WSL Integration*): habría 2 Docker detrás del mismo comando `docker`.

**Comprueba Docker** antes de seguir. Los 2 comandos deben responder sin error:

```bash
docker run --rm hello-world
docker compose version               # v2 o posterior
```

> **¿Vas a preparar la demo?** La demo es esta misma instalación, con el mock (ADR-0030): sirve para el guion de la sección 3.4 y, si quieres revisar el proyecto por dentro, para las pruebas automatizadas, que son opcionales ("Pruebas", más abajo). Sigue el bloque de abajo completo, sin saltarte, en su paso 1, la línea de `NGINX_IP`, que es solo para la demo. El paso 15 de la [guía de HB-10](docs/tickets/HB-10-despliegue-hogar.md) dice cómo comprobar la demo y dejarla como nueva antes de presentar.

- **El `Makefile`** de la raíz (TK-01) tiene atajos legibles para todo lo de abajo; `make help` los lista. Cada paso muestra también el comando que ejecuta, por si no tienes `make`.
- **Ejecuta el bloque paso por paso, una línea a la vez; no lo pegues entero.** El paso 1 genera las contraseñas de `.env`, y tienen que estar antes de `make up`. `make superuser` pregunta usuario, correo y contraseña: si pegas el bloque, toma como respuestas las líneas que vienen después, y `make static` y `make mock` no se ejecutan.

```bash
# 1. Código y configuración
git clone https://github.com/victorm007/AI4Devs-finalproject-vmrr.git && cd AI4Devs-finalproject-vmrr
git checkout final-project-vmrr      # main aún no tiene el Makefile; sobra cuando el PR #3 se una a main
cp .env.example .env
chmod 600 .env
#    Genera las 3 contraseñas de la base y la clave secreta de Django, y las escribe en .env sin mostrarlas.
#    Hazlo ANTES de make up: la base fija sus contraseñas al crearse (si las cambias después, make reset).
#    Solo letras y números: make lee .env y no admite $, # ni comillas en los valores.
r() { openssl rand -hex "$1"; }
sed -i -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(r 24)|" -e "s|^DB_OWNER_PASSWORD=.*|DB_OWNER_PASSWORD=$(r 24)|" -e "s|^DB_APP_PASSWORD=.*|DB_APP_PASSWORD=$(r 24)|" -e "s|^SECRET_KEY=.*|SECRET_KEY=$(r 40)|" .env
grep -c cambia-esto .env             # debe responder 0
#    Solo si es la demo (ADR-0030): nginx publica los puertos solo en esta máquina, no en la red.
sed -i 's|^# NGINX_IP=127.0.0.1|NGINX_IP=127.0.0.1|' .env
#    Los espacios sí valen sin comillas (HOGAR_NOMBRE=Hogar Gerontológico Demo).
#    DB_OWNER_CREATEDB=true solo en desarrollo y en la demo (permite que pytest cree la base de tests).
#    ¿Ya tienes otra copia del proyecto en este equipo? Lee antes "Dos copias en el mismo equipo".

# 2. Certificado HTTPS local (los nombres deben coincidir con nginx/default.conf)
mkcert -install      # en Linux pide tu contraseña; en Windows, una confirmación
mkcert -cert-file nginx/certs/local.pem -key-file nginx/certs/local-key.pem localhost 127.0.0.1

# 3. Contenedores: al crear el volumen, db crea los usuarios app_owner y app_user
make up              # docker compose up -d --build

# 4. Esquema y datos semilla (Hogar, grupos, motivos de baja, presentaciones), como app_owner
make migrate         # ./scripts/migrate.sh

# 5. Administrador y archivos estáticos
make superuser       # docker compose exec web python manage.py createsuperuser (interactivo: córrelo solo)
make static          # docker compose exec web python manage.py collectstatic --noinput

# 6. (Opcional, solo desarrollo y demo) Dataset mock de la sección 3.4
make mock            # docker compose cp app/fixtures/mock/. db:/tmp/mock/  y  psql -U app_owner -f cargar_mock.sql
```

Abre <https://localhost>: después del login aparece la consulta de existencias. Con el mock cargado, entra como `consulta.demo` / `DemoLectura2026!` (solo lectura) u `operador.demo` / `DemoEscritura2026!` (lectura y escritura). El panel de administración está en <https://localhost/admin/>.

**Si usas WSL y el navegador de Windows no confía en el sitio:** `mkcert -install` solo avisa a Ubuntu. Ejecuta esto en Ubuntu, acepta la confirmación de Windows y reinicia el navegador. Copia solo `rootCA.pem`; nunca compartas `rootCA-key.pem`.

```bash
certutil.exe -addstore -user Root "$(wslpath -w "$(mkcert -CAROOT)/rootCA.pem")"
```

**Dos copias en el mismo equipo:** si comparten Docker, usan la misma base de datos, aunque una esté en Windows y otra en WSL, y `make reset` en una borra la de las dos. Antes de `make up`, dale otro nombre a la segunda:

```bash
echo "COMPOSE_PROJECT_NAME=hogar-copia" >> .env
docker compose config | grep '^name:'      # debe decir: name: hogar-copia
```

Las 2 copias no pueden correr a la vez, porque usan los puertos 80 y 443. Antes de encender una, ejecuta `docker compose stop` en la otra.

**Pruebas:**

```bash
make test            # toda la suite salvo los e2e (un solo test: make test T=ruta::nombre_del_test)
make test-ci         # lo mismo que corre el CI en cada PR, con cobertura
make e2e             # pruebas de extremo a extremo con Playwright (Chromium, en la imagen de desarrollo)

# Por tipo (marcador): T pasa más argumentos a pytest, y el último -m reemplaza al "not e2e" de make test
make test T="-m lento"                       # planes EXPLAIN y el año de datos del reporte (CI nocturno)
make test T="-m http"                        # URL + vista + plantilla
make test T="-m integracion"                 # flujo completo (test_integracion.py)
make test T="-m infra"                       # proxy y conexión
make test T='-m "http or integracion"'       # se combinan con comillas
make test T=apps/conteos/                    # o una carpeta
make lint            # ruff (Python) y djLint (plantillas), sin modificar archivos
make format          # formatea Python y plantillas

# Sin make, equivale a (la primera línea exporta .env a la sesión, y el entorno manda sobre .env:
# si después editas .env, abre otra terminal antes de usar make o los scripts):
while IFS= read -r linea || [ -n "$linea" ]; do case $linea in ''|'#'*) ;; *) export "$linea" ;; esac; done < .env
docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" web pytest -q -m "not e2e"
docker compose exec -e DB_USER=app_owner -e DB_PASSWORD="$DB_OWNER_PASSWORD" \
    -e DJANGO_ALLOW_ASYNC_UNSAFE=true web pytest -m e2e e2e/ -q
```

Los e2e corren aparte, como en el CI: Playwright necesita `DJANGO_ALLOW_ASYNC_UNSAFE`, y dentro de sus tests Django usa otra conexión a la que pytest-django no le repone los datos semilla cuando antes corrieron otros tests de base de datos (TK-03). Por eso `make test T="-m e2e"` no los corre (`make test` no recoge `app/e2e/`), y `make e2e` no acepta `T`: un solo e2e se corre con el comando directo de arriba, cambiando `-m e2e e2e/ -q` por su ruta (por ejemplo, `e2e/test_conteos.py::test_guion_de_demo_paso_6`).

Los tests corren en la instalación de desarrollo, que también es la de la demo (ADR-0030), y nunca en el servidor: necesitan `INSTALAR_DEV=true` (pytest y Playwright en la imagen) y `DB_OWNER_CREATEDB=true` (la base de tests). La sección 2.6 resume qué prueba cada tipo y cuántos tests tiene.

**Al traer cambios** (`git pull`): `make actualizar` reconstruye `web`, aplica las migraciones y ejecuta `collectstatic` (equivale a `docker compose up -d --build`, `./scripts/migrate.sh` y `collectstatic --noinput`).

**Volver a empezar** (borra la base local): `make reset` (equivale a `docker compose down -v`, `up`, `migrate.sh` y `collectstatic`), y repite desde el paso 5.

Las guías de `docs/tickets/` tienen los comandos de verificación de cada parte, y la sección 2.4 describe el despliegue en el servidor del hogar y la demo en una máquina local, que la guía de HB-10 detalla paso a paso.

**Documentación proceso para esta seccion:** [01-descripcion-general-producto.md](01-descripcion-general-producto.md)

---
## 2. Arquitectura del Sistema

### **2.1. Diagrama de arquitectura:**
> Usa el formato que consideres más adecuado para representar los componentes principales de la aplicación y las tecnologías utilizadas. Explica si sigue algún patrón predefinido, justifica por qué se ha elegido esta arquitectura, y destaca los beneficios principales que aportan al proyecto y justifican su uso, así como sacrificios o déficits que implica.

```mermaid
flowchart LR
    U["Usuario<br/>Administrador / Lectura y escritura / Solo lectura<br/>(navegador en PC o celular)"]
    subgraph SRV["Servidor local en la red del hogar"]
        direction LR
        NG["Nginx<br/>HTTPS, archivos estáticos,<br/>cabeceras de seguridad"]
        subgraph APP["Aplicación Django (Gunicorn)"]
            direction TB
            WEB["Vistas + plantillas<br/>Bootstrap 5 + HTMX"]
            API["API REST solo lectura<br/>Django REST Framework + OpenAPI"]
            SVC["Capa de servicios<br/>reglas de inventario"]
            MOD["Modelos / ORM"]
            WEB --> SVC
            SVC --> MOD
            API --> MOD
        end
        DB[("PostgreSQL")]
        BK["Respaldos<br/>pg_dump diario (cron)"]
    end
    U -- "HTTPS 443" --> NG
    NG -- "HTTP interno" --> WEB
    NG -- "HTTP interno" --> API
    MOD -- "SQL (red interna Docker)" --> DB
    DB -. "dump" .-> BK
```

**Patrón:** **monolito modular** sobre el patrón **MVT (Modelo–Vista–Template) de Django**, con páginas **renderizadas en el servidor**. Cada módulo de negocio es una *app* de Django independiente. Las reglas de inventario (entradas, transferencias y bajas) viven en una **capa de servicios** (`services.py`), separada de las vistas, para que la web y la API compartan la misma lógica y se pueda probar de forma aislada.

**Por qué esta arquitectura:**
- **Escala del problema:** 1 sede, ~20 residentes y 1 a 3 usuarios. La carga es mínima, y microservicios, una SPA o colas de mensajes solo añadirían complejidad.
- **Un solo mantenedor (perfil infra/backend):** Django trae ORM, migraciones, autenticación, sesiones, permisos por grupos, CSRF, formularios con validación y panel de administración. Hay menos piezas que integrar y mantener.
- **Rendimiento en celular:** el HTML llega listo desde el servidor, sin descargar ni compilar un *bundle* de JavaScript. HTMX permite filtrar y paginar sin recargar la página completa.
- **Portabilidad:** todo se empaqueta con **Docker Compose**, de modo que el mismo despliegue corre en el servidor del hogar y en una máquina local de demo, y podría moverse a un hosting sin cambiar código ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md)).
- **Integridad de datos:** PostgreSQL ofrece transacciones y bloqueo de filas, necesarios para que una transferencia descuente y abone en un solo paso y para que nunca haya existencias negativas.

**Beneficios:**
- Desarrollo rápido.
- Pocas dependencias.
- Despliegue sencillo, de 3 contenedores.
- Seguridad sólida por defecto.
- Facilidad para probar las reglas de negocio.
- Los módulos bien delimitados permiten extraer servicios en el futuro si fuera necesario.

**Sacrificios / déficits:**
- **Escalado solo vertical** (servidor más grande), suficiente para este volumen.
- **Acoplamiento a Django**: cambiar de framework implicaría reescribir.
- **Interactividad limitada** frente a una SPA: no hay edición en tiempo real ni funcionamiento sin conexión.
- **El servidor local es un punto único de falla**, que se mitiga con respaldos diarios y un procedimiento de restauración documentado.
- **Sin acceso desde fuera del hogar** mientras se despliegue solo en la red local.

#### **2.1.1. Diagrama de flujo de datos (DFD)**

**Notación:** rectángulo = entidad externa · círculo = proceso · cilindro = almacén de datos · flecha continua = flujo de datos · flecha punteada = respuesta de error o flujo físico (fuera del sistema).

**Almacenes de datos** (el detalle de cada uno está en la [sección 3](#3-modelo-de-datos)):

| Id | Almacén | Contenido |
|---|---|---|
| D1 | Usuarios y grupos | Usuarios, contraseña (hash), estado activo y grupo (`Solo lectura` / `Lectura y escritura`) |
| D2 | Medicamentos | Catálogo: nombre comercial, principio activo, genérico/original, presentación, concentración, activo |
| D3 | Entidades | El hogar y los residentes (nombre, fecha de nacimiento, estado) |
| D4 | Existencias | Saldo en dosis por entidad y medicamento |
| D5 | Movimientos | Entradas, transferencias y bajas, con usuario y fecha/hora (inmutables) |
| D6 | Pautas | Dosis y frecuencia por residente y medicamento, con vigencia |

##### Nivel 0 — Contexto

```mermaid
flowchart LR
    ADM["Administrador"]
    RW["Usuario<br/>Lectura y escritura"]
    RO["Usuario<br/>Solo lectura"]
    FAM["Familiar / quien entrega"]
    S(("Sistema de gestión<br/>de medicamentos"))
    ADM -- "usuarios y niveles de acceso" --> S
    RW -- "medicamentos, residentes,<br/>movimientos y pautas" --> S
    S -- "catálogo, existencias,<br/>historial y pautas" --> RW
    RO -- "filtros de búsqueda" --> S
    S -- "consultas y reportes" --> RO
    FAM -. "medicamento físico<br/>(lo registra el usuario)" .-> RW
```

##### Nivel 1 — Procesos principales

```mermaid
flowchart LR
    ADM["Administrador"]
    RW["Usuario<br/>Lectura y escritura"]
    RO["Usuario<br/>Solo lectura"]

    P1(("1. Gestionar<br/>catálogo"))
    P2(("2. Gestionar<br/>entidades"))
    P3(("3. Registrar<br/>movimientos"))
    P4(("4. Registrar<br/>pautas"))
    P5(("5. Gestionar usuarios<br/>y accesos"))

    D1[("D1 Usuarios y grupos")]
    D2[("D2 Medicamentos")]
    D3[("D3 Entidades")]
    D4[("D4 Existencias")]
    D5[("D5 Movimientos")]
    D6[("D6 Pautas")]

    ADM -- "datos de usuario + nivel" --> P5
    P5 -- "usuario, hash, grupo" --> D1

    RW -- "datos del medicamento" --> P1
    P1 -- "medicamento" --> D2

    RW -- "datos del residente / estado" --> P2
    P2 -- "entidad" --> D3

    RW -- "entrada / transferencia / baja" --> P3
    D2 -- "medicamento" --> P3
    D3 -- "entidad origen / destino" --> P3
    D4 -- "saldo actual" --> P3
    P3 -- "saldo actualizado" --> D4
    P3 -- "movimiento + usuario + fecha" --> D5

    RW -- "dosis y frecuencia" --> P4
    D2 -- "medicamento" --> P4
    D3 -- "residente" --> P4
    P4 -- "pauta" --> D6

    P1 -- "listado filtrado" --> RO
    P2 -- "listado de entidades" --> RO
    P3 -- "existencias e historial" --> RO
    P4 -- "pautas por residente" --> RO
```

> Todos los procesos validan la sesión y los permisos contra **D1** antes de leer o escribir (proceso 5.4 y 5.5). Un usuario `Solo lectura` solo recibe flujos de salida (consultas); cualquier escritura que intente devuelve `403`.

##### Flujo 1 — Catálogo de medicamentos (alta / baja / cambio)

```mermaid
flowchart LR
    RW["Usuario<br/>Lectura y escritura"]
    US["Cualquier usuario<br/>autenticado"]
    P11(("1.1 Validar<br/>permiso y datos"))
    P12(("1.2 Alta"))
    P13(("1.3 Cambio"))
    P14(("1.4 Baja lógica"))
    P15(("1.5 Buscar<br/>y filtrar"))
    D1[("D1 Usuarios y grupos")]
    D2[("D2 Medicamentos")]
    D4[("D4 Existencias")]

    RW -- "nombre comercial, principio activo,<br/>tipo, presentación, concentración" --> P11
    D1 -- "permisos catalogo.*" --> P11
    D2 -- "¿duplicado?" --> P11
    P11 -- "nuevo" --> P12
    P11 -- "modificado" --> P13
    P11 -- "baja" --> P14
    P12 -- "medicamento activo" --> D2
    P13 -- "datos actualizados" --> D2
    D4 -- "¿existencia > 0?" --> P14
    P14 -- "activo = falso" --> D2
    P11 -. "403 / datos inválidos / duplicado" .-> RW
    P14 -. "rechazo: tiene existencias" .-> RW
    US -- "nombre o principio activo" --> P15
    D2 -- "coincidencias" --> P15
    P15 -- "listado filtrado" --> US
```

- La **baja es lógica** (`activo = falso`) para conservar el historial de movimientos. Se rechaza si alguna entidad todavía tiene existencias de ese medicamento.
- No se permite duplicar la combinación nombre comercial + presentación + concentración.

##### Flujo 2 — Gestión de entidades (alta / baja / cambio)

```mermaid
flowchart LR
    RW["Usuario<br/>Lectura y escritura"]
    P21(("2.1 Validar<br/>permiso y datos"))
    P22(("2.2 Alta de<br/>residente"))
    P23(("2.3 Cambio<br/>de datos"))
    P24(("2.4 Cambio de estado<br/>egreso / defunción"))
    D1[("D1 Usuarios y grupos")]
    D3[("D3 Entidades")]
    D4[("D4 Existencias")]
    F3(("3. Registrar<br/>movimientos"))

    RW -- "nombre, fecha de nacimiento,<br/>estado" --> P21
    D1 -- "permisos entidades.*" --> P21
    P21 -- "nuevo" --> P22
    P21 -- "modificado" --> P23
    P21 -- "egreso / defunción" --> P24
    P22 -- "entidad tipo RESIDENTE, activo" --> D3
    P23 -- "datos actualizados" --> D3
    P24 -- "estado + fecha" --> D3
    D4 -- "existencias pendientes" --> P24
    P24 -- "lista de existencias a resolver" --> RW
    RW -- "transferir al hogar o<br/>baja por devolución / defunción / egreso" --> F3
    P21 -. "403 / datos inválidos" .-> RW
```

- La entidad **Hogar** se crea en la instalación (semilla) y no se puede dar de baja.
- Los residentes **no se borran**: el egreso o la defunción cambian su estado. El sistema muestra las existencias pendientes del residente para que el usuario las resuelva con el flujo 3.

##### Flujo 3 — Existencias por entidad (entradas, transferencias y bajas)

```mermaid
flowchart TB
    RW["Usuario<br/>Lectura y escritura"]
    P31(("3.1 Validar<br/>permiso y datos"))
    P32(("3.2 Registrar<br/>entrada"))
    P33(("3.3 Transferir"))
    P34(("3.4 Dar de baja"))
    D1[("D1 Usuarios y grupos")]
    D2[("D2 Medicamentos")]
    D3[("D3 Entidades")]
    D4[("D4 Existencias")]
    D5[("D5 Movimientos")]

    RW -- "tipo, entidad(es), medicamento, dosis,<br/>quién entregó / motivo de baja" --> P31
    D1 -- "permiso inventario.add_movimiento" --> P31
    D2 -- "medicamento activo" --> P31
    D3 -- "entidades activas" --> P31
    P31 -- "entrada" --> P32
    P31 -- "transferencia" --> P33
    P31 -- "baja" --> P34
    D4 -- "saldo origen (bloqueado)" --> P33
    D4 -- "saldo (bloqueado)" --> P34
    P32 -- "+ dosis a la entidad" --> D4
    P33 -- "− origen / + destino" --> D4
    P34 -- "− dosis" --> D4
    P32 -- "ENTRADA + quién entregó + usuario + fecha" --> D5
    P33 -- "TRANSFERENCIA + usuario + fecha" --> D5
    P34 -- "BAJA + motivo + usuario + fecha" --> D5
    P31 -. "403 / datos inválidos" .-> RW
    P33 -. "saldo insuficiente" .-> RW
    P34 -. "saldo insuficiente" .-> RW
```

- Cada operación corre en una sola transacción (`transaction.atomic()`): se escribe el movimiento en **D5** y se actualiza el saldo en **D4**, o no se hace nada.
- Transferencias y bajas **bloquean el saldo** (`select_for_update()`) y lo validan antes de descontar, para que nunca quede negativo.
- Motivos de baja: consumo / administración, caducidad, merma, rotura, devolución a la familia, defunción y egreso.
- Los movimientos no se editan ni se borran: un error se corrige con el movimiento inverso.

##### Flujo 4 — Pauta del residente (dosis y frecuencia)

```mermaid
flowchart LR
    RW["Usuario<br/>Lectura y escritura"]
    US["Cualquier usuario<br/>autenticado"]
    P41(("4.1 Validar<br/>permiso y datos"))
    P42(("4.2 Registrar<br/>pauta"))
    P43(("4.3 Modificar<br/>pauta"))
    P44(("4.4 Consultar<br/>pautas"))
    D1[("D1 Usuarios y grupos")]
    D2[("D2 Medicamentos")]
    D3[("D3 Entidades")]
    D6[("D6 Pautas")]

    RW -- "residente, medicamento, dosis,<br/>frecuencia, fecha de inicio" --> P41
    D1 -- "permisos pautas.*" --> P41
    D2 -- "medicamento activo" --> P41
    D3 -- "residente activo" --> P41
    P41 -- "nueva" --> P42
    P41 -- "cambio de dosis o frecuencia" --> P43
    P42 -- "pauta vigente" --> D6
    D6 -- "pauta vigente" --> P43
    P43 -- "cierra la vigente (fecha fin)<br/>y crea una nueva" --> D6
    P41 -. "403 / datos inválidos" .-> RW
    US -- "residente" --> P44
    D6 -- "pautas vigentes e historial" --> P44
    P44 -- "pautas del residente" --> US
```

- La pauta es **informativa**: no mueve existencias ni registra la administración.
- Un cambio de dosis o frecuencia cierra la pauta vigente y crea una nueva, así queda el historial.

##### Flujo 5 — Alta de usuarios y nivel de acceso global

```mermaid
flowchart LR
    ADM["Administrador"]
    US["Usuario"]
    P51(("5.1 Alta de<br/>usuario"))
    P52(("5.2 Asignar<br/>nivel de acceso"))
    P53(("5.3 Desactivar<br/>usuario"))
    P54(("5.4 Autenticar"))
    P55(("5.5 Autorizar<br/>petición"))
    D1[("D1 Usuarios y grupos")]
    PR(("Procesos 1 a 4"))

    ADM -- "usuario, nombre,<br/>contraseña inicial" --> P51
    P51 -- "usuario + hash Argon2" --> D1
    ADM -- "Solo lectura o<br/>Lectura y escritura" --> P52
    P52 -- "grupo único" --> D1
    ADM -- "baja de usuario" --> P53
    P53 -- "activo = falso" --> D1
    US -- "usuario y contraseña" --> P54
    D1 -- "hash, activo, intentos fallidos" --> P54
    P54 -- "sesión (30 min de inactividad)" --> US
    P54 -. "credenciales inválidas /<br/>bloqueo tras 5 intentos" .-> US
    US -- "petición con sesión" --> P55
    D1 -- "permisos del grupo" --> P55
    P55 -- "petición permitida" --> PR
    P55 -. "403 sin permiso" .-> US
```

- Solo el **Administrador** (superusuario) da de alta usuarios, desde el panel de administración de Django.
- Cada usuario pertenece a **un solo grupo**, que define su nivel global: `Solo lectura` (consulta y reportes) o `Lectura y escritura` (todas las operaciones de los flujos 1 a 4).
- Los usuarios **se desactivan en lugar de borrarse**, porque sus movimientos deben seguir mostrando quién los registró.

### **2.2. Descripción de componentes principales:**

> Describe los componentes más importantes, incluyendo la tecnología utilizada

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| **Proxy inverso** | Nginx | Termina HTTPS (certificado de `mkcert`), sirve `static/`, aplica cabeceras de seguridad y reenvía el resto a Gunicorn. |
| **Servidor de aplicación** | Gunicorn | Ejecuta la aplicación Django (WSGI) con varios *workers*. |
| **Backend / web** | Python 3.12 + Django 5.2 LTS | Vistas, formularios, autenticación, autorización por grupos y lógica de negocio. |
| **Frontend** | Plantillas Django + Bootstrap 5 + HTMX | Interfaz responsive renderizada en el servidor. HTMX actualiza fragmentos de página (filtros, búsquedas) sin una SPA. |
| **API REST** | Django REST Framework + drf-spectacular | 3 endpoints JSON **de solo lectura** (existencias por entidad, búsqueda de medicamentos, reporte mensual) documentados en OpenAPI. La documentación interactiva (drf-spectacular y Swagger UI) queda fuera del MVP: es TK-13. Ver [sección 4](#4-especificación-de-la-api). |
| **Base de datos** | PostgreSQL 17 | Persistencia relacional, transacciones y búsqueda por nombre / principio activo. |
| **Respaldos** | `pg_dump` + GPG + cron | Respaldo diario comprimido y cifrado, con retención de 14 días y copia a disco externo (`scripts/backup_db.sh`, HB-10). |

**Módulos (apps de Django) y sus dependencias:**

```mermaid
flowchart TB
    accounts["accounts<br/>usuarios y niveles de acceso"]
    catalogo["catalogo<br/>medicamentos"]
    entidades["entidades<br/>hogar y residentes"]
    pautas["pautas<br/>dosis y frecuencia"]
    inventario["inventario<br/>existencias y movimientos"]
    conteos["conteos<br/>inventario físico"]
    reportes["reportes<br/>reporte mensual"]
    api["api<br/>endpoints solo lectura"]
    pautas --> catalogo
    pautas --> entidades
    inventario --> catalogo
    inventario --> entidades
    inventario --> accounts
    conteos --> inventario
    reportes --> inventario
    reportes --> conteos
    api --> catalogo
    api --> inventario
    api --> reportes
```

- **accounts:** inicio y cierre de sesión. Grupos `Solo lectura` y `Lectura y escritura`. El Administrador (superusuario) gestiona los usuarios desde el panel de administración de Django.
- **catalogo:** alta, baja y cambio de medicamentos (nombre comercial, principio activo, genérico u original, presentación, concentración) y búsqueda. En el MVP, el alta, la baja y el cambio se hacen desde `/admin/` (sección 5); las pantallas propias quedan para la V2.
- **entidades:** el hogar y los residentes (nombre, fecha de nacimiento, estado). Cada uno es una *entidad* dueña de existencias. En el MVP, los residentes se gestionan desde `/admin/` (sección 5).
- **pautas:** dosis y frecuencia de cada medicamento por residente (informativo; prioridad *Could*, sección 5).
- **inventario:** existencias por entidad y medicamento (en dosis) y registro de **movimientos** (entrada, transferencia, baja con motivo). Incluye `services.py` con las reglas de negocio.
- **conteos:** conteo físico a demanda por entidad y rango de fechas, y comparación contra lo registrado.
- **reportes:** reporte mensual de existencias y movimientos, en pantalla y en versión para imprimir: una hoja de estilos de impresión sobre la misma página HTML, sin generar PDF en el servidor.
- **api:** *serializers* y vistas de solo lectura de DRF, además del esquema OpenAPI.

### **2.3. Descripción de alto nivel del proyecto y estructura de ficheros**

> Representa la estructura del proyecto y explica brevemente el propósito de las carpetas principales, así como si obedece a algún patrón o arquitectura específica.

```
AI4Devs-finalproject-vmrr/
├── readme.md                  # documentación del proyecto
├── prompts.md                 # prompts utilizados con IA
├── openspec/                  # OpenSpec: config.yaml (fuentes y reglas), specs/ y changes/ (un cambio por ticket)
├── docs/                      # documentación de apoyo y diagramas
│   ├── api/openapi.yaml       # contrato de la API (sección 4)
│   ├── adr/                   # decisiones de arquitectura (ADR), índice en adr/README.md
│   ├── herramientas/          # límites y pendientes de las herramientas del repositorio (hook de secretos)
│   └── tickets/               # guías paso a paso de los tickets (sección 6)
├── docker-compose.yml         # servicios: nginx, web, db
├── Makefile                   # atajos de desarrollo local (make help); el CI no lo usa
├── .env.example               # variables de entorno de ejemplo (el .env real no se versiona)
├── .github/
│   ├── workflows/ci.yml       # integración continua: lint + tests
│   └── pull_request_template.md  # plantilla de PR (sección 7)
├── nginx/
│   ├── default.conf           # proxy inverso, HTTPS, cabeceras de seguridad
│   └── certs/                 # certificados locales (no versionados)
├── db/
│   └── init/01_roles.sh       # crea los usuarios app_owner y app_user al crear el volumen
├── scripts/
│   ├── verificar.py           # ruff y djLint (con --herramientas, ruff y ShellCheck): lo corren el CI y el hook de commits
│   ├── migrate.sh             # migrate con las credenciales de app_owner; lee .env con leer_env.sh
│   ├── leer_env.sh            # lee .env sin pisar el entorno: la regla única de migrate.sh, el Makefile y los respaldos (HB-10)
│   ├── backup_db.sh           # respaldo cifrado con pg_dump y GPG (HB-10)
│   ├── restore_db.sh          # restauración de un respaldo, o ensayo en una base aparte (HB-10)
│   └── hogar.cron             # tareas programadas del servidor del hogar (HB-10)
├── tests/                     # tests de las herramientas (hooks y scripts; de HB-10, test_respaldos.py, test_candado.py y test_compose.py), con pytest; no de la aplicación
├── ruff.toml                  # ruff para scripts/, .claude/hooks/ y tests/ (app/ usa su pyproject.toml)
└── app/                       # proyecto Django
    ├── Dockerfile
    ├── requirements.txt
    ├── requirements-dev.txt   # pytest, ruff y djLint: solo desarrollo y CI, nunca en la imagen de producción
    ├── pyproject.toml         # configuración de ruff, djLint y pytest
    ├── manage.py
    ├── config/                # configuración global
    │   ├── settings/          # base.py, local.py, prod.py
    │   ├── urls.py
    │   └── wsgi.py
    ├── apps/                  # un módulo de negocio por app
    │   ├── expresiones.py     # sin_acentos(): la expresión f_unaccent(lower(...)) de los índices
    │   ├── panel.py           # reglas comunes del panel /admin/ (sin borrado, búsqueda sin acentos)
    │   ├── accounts/
    │   ├── catalogo/
    │   ├── entidades/
    │   ├── pautas/
    │   ├── inventario/
    │   │   ├── models.py      # Existencia, Movimiento, MotivoBaja
    │   │   ├── services.py    # reglas: registrar_entrada, transferir, dar_de_baja, corregir
    │   │   ├── exceptions.py  # errores de negocio con code (sección 4.4)
    │   │   ├── selectors.py   # consultas de lectura (buscar_existencias)
    │   │   ├── forms.py
    │   │   ├── views.py
    │   │   ├── urls.py
    │   │   ├── templates/inventario/
    │   │   └── tests/
    │   ├── conteos/
    │   ├── reportes/
    │   └── api/               # serializers.py, views.py, urls.py
    ├── templates/             # base.html y layout común (Bootstrap)
    ├── static/                # css, js (htmx), imágenes
    ├── fixtures/mock/         # dataset mock para demo y desarrollo (sección 3.4)
    ├── e2e/                   # pruebas de extremo a extremo con Playwright (el servidor corre como app_user)
    ├── conftest.py            # fixtures de pytest compartidos (datos_demo, demo, como_app_user)
    └── pruebas.py             # helpers de los tests (ejecutar_sql, saldo)
```

**Patrón:** estructura estándar de Django organizada **por dominio**: cada app contiene sus modelos, servicios, vistas, plantillas y tests. La configuración está separada por entorno (`local` / `prod`) y se controla con variables de entorno, siguiendo la metodología *12-factor*. La infraestructura (`nginx/`, `scripts/`, `docker-compose.yml`) queda fuera del código de la aplicación.

### **2.4. Infraestructura y despliegue**

> Detalla la infraestructura del proyecto, incluyendo un diagrama en el formato que creas conveniente, y explica el proceso de despliegue que se sigue

```mermaid
flowchart TB
    subgraph DEV["Desarrollo"]
        GH["GitHub<br/>repositorio"]
        CI["GitHub Actions<br/>ruff + djLint + pytest + build de imagen"]
        GH --> CI
    end
    subgraph LAN["Red del hogar (producción)"]
        PC["PC / celular<br/>wifi del hogar, con la CA de mkcert"]
        subgraph HOST["Servidor del hogar: Ubuntu + Docker, IP fija, disco LUKS"]
            N1["nginx<br/>certificado mkcert"] --> W1["web<br/>Django + Gunicorn"] --> D1[("db<br/>PostgreSQL<br/>volumen pgdata")]
        end
        EXT["Disco externo<br/>respaldos cifrados"]
        PC -- "HTTPS (IP fija)" --> N1
        D1 -. "pg_dump diario cifrado (cron)" .-> EXT
    end
    subgraph DEMO["Máquina local de demo"]
        N2["nginx<br/>mkcert, localhost"] --> W2["web<br/>Django + Gunicorn"] --> D2[("db<br/>PostgreSQL<br/>dataset mock")]
    end
    OFF["Disco fuera del hogar<br/>copia mensual"]
    EXT -. "copia mensual (Administrador)" .-> OFF
    GH -. "git pull + make actualizar (SSH)" .-> W1
    GH -. "git clone + make reset + make mock" .-> W2
```

**Entornos:**

| Entorno | Ubicación | Acceso | Certificado | Datos |
|---|---|---|---|---|
| **Desarrollo** | Equipo del desarrollador | `localhost` | `mkcert` (`localhost`) | Semillas y mock |
| **Producción** | Servidor Ubuntu con Docker en el hogar, con IP fija y el disco cifrado con LUKS | Solo la red del hogar | `mkcert`, con la IP del servidor (la CA se instala en cada PC y celular) | Reales |
| **Demo** | Una máquina local: una laptop o el equipo de desarrollo (quien evalúe a distancia la instala desde el repositorio, sección 1.4; ADR-0030) | `localhost` | `mkcert` (`localhost`) | Mock (sección 3.4), ficticio |

> **Sin VPS por ahora** ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md)): no hay fondos para un hosting. Docker Compose y la configuración por variables permiten mover la aplicación a uno sin cambiar la arquitectura; si se hace, un ADR nuevo decide el proveedor, el dominio y Let's Encrypt.

#### **2.4.1. Diagrama de contenedores (C4 – Nivel 2)**

```mermaid
C4Container
    title Contenedores (C4 nivel 2) - Gestión de Medicamentos Hogar Gerontológico

    Person(admin, "Administrador", "Gestiona usuarios y niveles de acceso")
    Person(rw, "Usuario Lectura y escritura", "Registra medicamentos, residentes, movimientos y pautas")
    Person(ro, "Usuario Solo lectura", "Consulta existencias y reportes")

    System_Boundary(sys, "Sistema de Gestión de Medicamentos (Docker Compose)") {
        Container(nginx, "nginx", "Nginx", "Proxy inverso: termina HTTPS, sirve archivos estáticos y aplica cabeceras de seguridad")
        Container(web, "web", "Python 3.12, Django 5.2, Gunicorn, DRF", "App web (HTML con Bootstrap + HTMX) y API REST de solo lectura; reglas de negocio y permisos")
        ContainerDb(db, "db", "PostgreSQL 17", "Usuarios, medicamentos, entidades, existencias, movimientos y pautas")
    }

    System_Ext(backup, "Respaldos", "cron + pg_dump en el host; copia cifrada a disco externo")

    Rel(admin, nginx, "Administra usuarios", "HTTPS 443")
    Rel(rw, nginx, "Opera el inventario", "HTTPS 443")
    Rel(ro, nginx, "Consulta", "HTTPS 443")
    Rel(nginx, web, "Reenvía peticiones", "HTTP 8000, red frontend")
    Rel(web, db, "Lee y escribe con transacciones", "TCP 5432, red backend")
    Rel(backup, db, "Respaldo diario", "pg_dump")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```

<!-- NOTA: la sintaxis C4Container de Mermaid es experimental. Si el diagrama no se renderiza correctamente en GitHub (etiquetas encimadas o error de render), se puede convertir a un diagrama de flujo (flowchart) con estilo C4, con los mismos elementos y relaciones, como los diagramas de las secciones 2.1 y 2.1.1. -->

> El **app** y la **API backend** viven en el mismo contenedor `web`: los ejecuta el mismo proceso Django y comparten la capa de servicios y los modelos. Así cumplen la misma lógica y los mismos permisos, con un contenedor menos que operar. Su separación interna (vistas HTML, API, servicios, ORM) se ve en el diagrama de la sección 2.1.

**Qué hace cada contenedor:**

| Contenedor | Imagen / tecnología | Responsabilidad | Puertos | Volúmenes | Redes |
|---|---|---|---|---|---|
| **`nginx`** — proxy inverso | `nginx:1.30.7-alpine` | Único punto de entrada. Termina **HTTPS** (certificado de `mkcert`) y redirige 80 → 443. Sirve `/static/` sin pasar por Django, con `Cache-Control: no-cache`: el navegador revalida cada archivo y recibe `304` si no cambió. Aplica cabeceras de seguridad (HSTS, CSP, `X-Frame-Options`) y límites de tamaño de petición. Registra los accesos sin la *query string* ni el `Referer`. Reenvía el resto a `web`. | **80 y 443 publicados** al host | `static` (solo lectura), `nginx/certs` | `frontend` |
| **`web`** — app + API backend | Imagen propia: Python 3.12 + Django 5.2 + Gunicorn | **App web:** renderiza las páginas HTML (Bootstrap + HTMX) de existencias, movimientos, conteos y reportes. En el MVP, el catálogo y los residentes se operan desde `/admin/`, y las pautas son *Could* (sección 5). **API REST** (DRF): 3 endpoints JSON de solo lectura bajo `/api/`, con esquema OpenAPI. **Backend:** autenticación, sesiones, permisos por grupo, reglas de inventario (`services.py`) y panel `/admin/` para gestionar usuarios. | 8000 (solo interno, no publicado) | `static` (escribe con `collectstatic`) | `frontend` y `backend` |
| **`db`** — base de datos | `postgres:17-alpine` | Persistencia relacional de los almacenes D1 a D6. Garantiza transacciones atómicas y bloqueo de filas (`SELECT ... FOR UPDATE`) para que las existencias nunca queden negativas. | 5432 (solo interno, no publicado) | `pgdata` (datos persistentes) | `backend` |

**Flujos de comunicación entre contenedores:**

| # | Origen → destino | Protocolo / puerto | Contenido | Seguridad |
|---|---|---|---|---|
| 1 | Navegador → `nginx` | **HTTPS (TLS 1.2+) / 443** (80 solo redirige) | Peticiones de páginas, formularios (POST), fragmentos HTMX y llamadas `GET /api/...` | Certificado TLS, HSTS, cookie de sesión `Secure` + `HttpOnly` |
| 2 | `nginx` → navegador | HTTPS / 443 | HTML completo o fragmentos HTMX, JSON de la API, archivos estáticos (CSS, JS, imágenes) | Cabeceras CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options` |
| 3 | `nginx` → `web` | **HTTP / 8000** (proxy inverso, red interna `frontend`) | La misma petición, con cabeceras `X-Forwarded-For` y `X-Forwarded-Proto` | No sale del host; Django confía en `X-Forwarded-Proto` solo desde `nginx` |
| 4 | `web` → `db` | **Protocolo PostgreSQL sobre TCP / 5432** (red interna `backend`) | Consultas SQL parametrizadas del ORM y transacciones de inventario | Se conecta como `app_user`, con privilegios mínimos y sin ser dueño de las tablas; credenciales en `.env`; `nginx` no tiene ruta a `db` |
| 5 | Host (cron) → `db` | `docker compose exec db pg_dump` | Respaldo diario comprimido y cifrado (GPG) | Se guarda fuera del contenedor, con retención de 14 días |

**Orden de arranque:** `db` declara un *healthcheck* (`pg_isready`). `web` arranca con `depends_on: condition: service_healthy` y `nginx` arranca después de `web`. Así `web` nunca intenta conectarse a una base de datos que todavía no responde.

**Proceso de despliegue:**
1. **Integración continua:** en cada *push* o *pull request* a `main`, GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) ejecuta `scripts/verificar.py` (`ruff` para el lint y el formato de Python, djLint para los de las plantillas), `pytest` con cobertura contra un servicio PostgreSQL 17, las pruebas de extremo a extremo con Playwright si el PR toca el frontend, y el *build* de la imagen. Además revisa el contrato `docs/api/openapi.yaml` con Redocly y las herramientas del repositorio (`scripts/`, `.claude/hooks/` y `tests/`) con ruff y sus propios tests. Desde HB-10, el *job* `respaldos` prueba los scripts de respaldo y restauración con los contenedores levantados. Cada noche corren además los tests lentos. Solo se integra a `main` con los *checks* obligatorios en verde (sección 7.3).
2. **Despliegue en el servidor del hogar:** se hace manualmente por SSH, lo cual es suficiente para un solo mantenedor. Antes de actualizar se hace un respaldo manual y se anota el commit en producción, para poder volver atrás:
   ```bash
   make backup                   # respaldo manual antes de actualizar (HB-10)
   git pull origin main
   docker compose up -d --build
   ./scripts/migrate.sh          # migrate como app_owner; web corre como app_user
   docker compose exec web python manage.py collectstatic --noinput
   docker compose restart nginx  # relee nginx/default.conf, que se monta del repositorio
   # up, migrate.sh y collectstatic son "make actualizar" (TK-01)
   ```
   El paso a paso de la primera instalación, la actualización, la vuelta atrás y la prueba de humo está en la guía de HB-10 ([`docs/tickets/HB-10-despliegue-hogar.md`](docs/tickets/HB-10-despliegue-hogar.md)).
3. **Primera instalación:** el servidor se instala con el disco cifrado con LUKS ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md)), y su frase se escribe en cada arranque. Se copia `.env.example` a `.env` y se configuran los secretos, incluidas las contraseñas de los 3 usuarios de PostgreSQL:
   - `POSTGRES_PASSWORD`: superusuario, solo para la inicialización. En la operación, el ensayo de restauración usa el superusuario por el *socket* del contenedor, sin contraseña ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md)).
   - `DB_OWNER_PASSWORD`: `app_owner`, para las migraciones y los respaldos.
   - `DB_APP_PASSWORD`: `app_user`, para la aplicación.

   También `HOGAR_NOMBRE`, con el nombre real del hogar (o el de la demo, si es la demo). La primera migración crea el Hogar con ese nombre, una sola vez, y `config.settings.prod` no arranca sin la variable ni con más de 150 caracteres. En desarrollo, sin ella, el Hogar se llama "Hogar Gerontológico Demo". El valor va sin comillas aunque lleve espacios: `make`, `docker compose`, `scripts/migrate.sh` y los atajos lo leen completo, porque desde TK-01 `.env` se lee línea por línea y no con `. ./.env` (sección 6, ficha de TK-01).

   Al crear el volumen `pgdata`, el contenedor `db` ejecuta `db/init/01_roles.sh`, que crea `app_owner` y `app_user` (sección 6, HB-01). Después, en la PC del Administrador y con la CA propia del hogar, se genera el certificado de `mkcert` para la IP fija del servidor. Al servidor solo van el certificado y su llave, nunca la llave de la CA, y la CA se instala en cada PC y celular del hogar. Por último se crea el superusuario con `createsuperuser` (guía de HB-10). El mock nunca se carga en el servidor del hogar. Los grupos de permisos, el Hogar y los catálogos semilla no se cargan aparte: los crean las migraciones de datos (sección 3.1).
4. **Respaldos:** un cron diario ejecuta `scripts/backup_db.sh` (HB-10), que genera un `pg_dump` comprimido y cifrado con la llave pública GPG del Administrador (la privada no queda en el servidor), sin los datos de `axes` ni de sesiones, que no salen del servidor (ADR-0022), con retención de 14 días y copia a un disco externo. Una vez al mes, el Administrador copia el último respaldo a un segundo disco que se guarda fuera del hogar, y `scripts/restore_db.sh --ensayo` restaura un respaldo recién hecho en una base aparte y compara las tablas de negocio, sin detener la aplicación. Si el último respaldo completo tiene más de 26 horas, el mensaje de entrada por SSH lo avisa. El cron también ejecuta cada día `clearsessions`, y cada semana la limpieza de `axes`: los registros de acceso y de fallos de más de 30 días y los intentos fallidos ([ADR-0022](docs/adr/0022-autenticacion-sesion-argon2-axes.md)).
5. **Demo en una máquina local:** la instalación de desarrollo de la sección 1.4 (`config.settings.local`, con pytest, Playwright y la base de tests), con el `HOGAR_NOMBRE` de la demo y el mock (sección 3.4). Así, quien revisa sigue el guion y corre las pruebas en la misma instalación ([ADR-0030](docs/adr/0030-demo-como-instalacion-de-desarrollo.md)). La configuración de producción se comprueba en el servidor del hogar. `make reset` y `make mock` la dejan como nueva antes de cada presentación. `make reset` y `make mock` se niegan si ven una señal del servidor del hogar (un `HOGAR_NOMBRE` distinto del de la demo, `RESPALDO_DESTINATARIO` definida, el cron de los respaldos o un `.env` que no se puede leer), para que `make` nunca borre la base ni cargue el mock allí (HB-10). Con `NGINX_IP=127.0.0.1` en su `.env`, nginx publica los puertos solo en la propia máquina, y no en la red donde se presenta.
6. **Hosting a futuro:** fuera de alcance mientras no haya fondos ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md)). Bastaría aprovisionar un servidor con Docker, clonar el repositorio, restaurar el último respaldo y cambiar las variables de entorno, más el certificado público que decida ese ADR nuevo.

### **2.5. Seguridad**

> Enumera y describe las prácticas de seguridad principales que se han implementado en el proyecto, añadiendo ejemplos si procede

| Práctica | Implementación |
|---|---|
| **Cifrado en tránsito** | HTTPS en todos los entornos, con certificado de `mkcert`. nginx redirige 80 → 443 y envía HSTS, y Django no los repite (`config.settings.prod`); las *cookies* de sesión y CSRF son `Secure` (`SESSION_COOKIE_SECURE` y `CSRF_COOKIE_SECURE`). |
| **Contraseñas** | Hash **Argon2** (`django[argon2]`) y validadores de longitud y complejidad de Django. |
| **Sesiones** | Expiran tras 30 min de inactividad (`SESSION_COOKIE_AGE=1800`, `SESSION_SAVE_EVERY_REQUEST=True`) y al cerrar el navegador. Cookies `HttpOnly` y `SameSite=Lax`. |
| **Fuerza bruta** | `django-axes` (9.1.0, versión fija): bloquea la cuenta 15 minutos tras 5 intentos fallidos, por usuario y no por IP (detrás de nginx, la IP sería la del proxy). |
| **Autorización** | Grupos `Solo lectura` / `Lectura y escritura` con permisos de Django, validados **en el backend** (`PermissionRequiredMixin` en las vistas; en la API, `IsAuthenticated`, porque sus 3 endpoints son de solo lectura, sección 4.2). La interfaz oculta botones según el nivel, pero la autorización real ocurre en el servidor. Ejemplo: un usuario de solo lectura que envía un `POST` a `/inventario/bajas/` recibe `403`. |
| **API** | Solo lectura (`GET`), requiere sesión autenticada y no expone métodos de escritura. |
| **Vulnerabilidades web** | CSRF por defecto en formularios y peticiones HTMX. Protección contra XSS por el *autoescape* de plantillas. Protección contra inyección SQL al usar el ORM con consultas parametrizadas. `X-Frame-Options: DENY` y `Content-Security-Policy` en Nginx. Django envía la misma política CSP (nginx oculta la suya y deja una sola), para que las pruebas que no pasan por nginx la apliquen. |
| **Secretos y configuración** | `SECRET_KEY` y credenciales de base de datos en `.env` (no versionado). `DEBUG=False` y `ALLOWED_HOSTS` restringido en producción. |
| **Aislamiento de red** | PostgreSQL sin puertos expuestos, accesible solo desde el contenedor `web`. |
| **Privilegios mínimos en la base de datos** | 2 usuarios: `app_owner` es dueño de las tablas y solo ejecuta migraciones y respaldos ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md)); `app_user` es el que usa la aplicación, sin `UPDATE`, `DELETE` ni `TRUNCATE` sobre `movimiento` y sin poder alterar tablas ni desactivar *triggers*. Así, aunque alguien robe las credenciales de la aplicación, no puede reescribir el historial. Un test en CI verifica estos permisos. |
| **Integridad y trazabilidad** | Cada movimiento guarda usuario y fecha/hora. Los movimientos **no se editan ni se borran**: los errores se corrigen con un movimiento inverso. Las operaciones de inventario corren en `transaction.atomic()` con `select_for_update()` para evitar saldos negativos. |
| **Privacidad (LFPDPPP)** | Minimización de datos (solo nombre y fecha de nacimiento del residente), aviso de privacidad visible y residentes egresados o fallecidos marcados como inactivos en lugar de borrados, para conservar el historial. El reporte mensual impreso lleva en cada hoja la leyenda de documento confidencial. Los registros de la aplicación se escriben sin datos personales: los eventos de `apps` van solo con identificadores; en producción, los errores de `django.request` salen con su tipo y su pila, sin el mensaje de las excepciones; y los accesos de nginx y Gunicorn, sin la *query string* ni el `Referer`. Las excepciones de `apps` y los avisos de las bibliotecas también salen sin el mensaje de sus excepciones; PostgreSQL registra sus errores sin el `DETAIL` ni la consulta (`log_error_verbosity=terse`), y nginx no escribe las líneas de nivel `error` de las peticiones (`error_log ... crit`). Queda como riesgo aceptado el registro de errores de Gunicorn, que solo aparece si una excepción escapa de Django (`docs/tickets/pendientes.md`). |
| **Cifrado en reposo** | El disco del servidor del hogar va cifrado con LUKS, con una frase que se escribe en cada arranque; los respaldos van cifrados con GPG (HB-10, ADR-0026). |
| **Respaldos** | Diarios y cifrados (GPG), con retención limitada, una copia mensual fuera del hogar y prueba de restauración mensual. Ni la llave privada GPG ni la de la CA de `mkcert` se guardan en el servidor (HB-10). |
| **Dependencias** | Versiones fijadas en `requirements.txt` y revisión periódica con `pip-audit`. |

### **2.6. Tests**

> Describe brevemente algunos de los tests realizados

**Herramientas:** solo `pytest`, con `pytest-django` y el dataset mock de la sección 3.4 como *fixture* (`datos_demo`), ejecutados en CI contra PostgreSQL real. Playwright (Python, con `pytest-playwright`) para el flujo de extremo a extremo. Las pruebas son funciones con *fixtures* y marcadores de pytest; no se usan clases `TestCase` de Django ni de `unittest`: las transacciones reales se piden con `@pytest.mark.django_db(transaction=True, serialized_rollback=True)` y el número de consultas se comprueba con `django_assert_num_queries`. Los marcadores `lento`, `http`, `integracion`, `infra` y `e2e` se declaran con `--strict-markers`.

**Capas y nombres:** los tests de cada app van planos en `app/apps/<app>/tests/`, sin subcarpetas por tipo, y los de la configuración del proyecto en `app/config/tests/`; la capa se reconoce por el nombre del archivo y, en las demás, por su marcador.

| Capa | Archivos | Marcador |
|---|---|---|
| Servicio y base de datos (sin HTTP) | `test_modelos.py`, `test_formularios.py`, `test_services.py`, `test_selectors.py`, `test_templatetags.py`, `test_esquema.py`, `test_privilegios.py`, `test_concurrencia.py` | `lento` solo en los planes de ejecución (`EXPLAIN`) |
| HTTP (URL + vista + plantilla, con el cliente de pruebas de Django) | `test_views_*.py`, `test_admin*.py` | `http` |
| Flujo completo (Vista → Servicio → Base de datos → `v_conciliacion_existencia`) | `test_integracion.py` | `integracion` |
| Infraestructura y configuración (HTTPS por cabecera, CSRF, CSP, conexión y usuarios de BD) | `app/config/tests/test_conexion.py` (HB-03), `app/config/tests/test_proxy.py` (HB-04) | `infra` |
| Extremo a extremo (Playwright) | `app/e2e/` | `e2e` |

Todas las capas corren contra PostgreSQL real, incluida la de servicio y base de datos, que por eso no se llama "unitaria". Toda prueba E2E es funcional, porque verifica un criterio de aceptación tal como lo vive el usuario; lo contrario no es cierto: las de `test_views_*`, `test_admin*`, `test_integracion.py` y las de contrato de la API también son funcionales y no usan navegador. `-m http` corre solo la capa HTTP y `-m infra`, solo la de infraestructura y configuración, que no lleva `http` porque prueba configuración y no las vistas de una app. Las verificaciones de HB-01 y HB-02 y los `curl` de HB-04 son comandos con resultado esperado que van en el PR: no son tests de pytest y no llevan marcador.

**Cómo correr cada tipo** (en la instalación de desarrollo de la sección 1.4, que también es la demo; conteos al 5 de diciembre de 2026):

| Tipo de test | Comando `make` | Tests |
|---|---|---|
| Toda la suite sin los e2e | `make test` | 1447 |
| Lo que corre el CI en cada PR (sin e2e ni lentos, con cobertura ≥ 80 %) | `make test-ci` | 1424 |
| Lentos (planes `EXPLAIN` y el año de datos del reporte; CI nocturno) | `make test T="-m lento"` | 23 |
| HTTP (URL + vista + plantilla) | `make test T="-m http"` | 641 |
| Integración (`test_integracion.py`) | `make test T="-m integracion"` | 14 |
| Infraestructura y configuración | `make test T="-m infra"` | 48 |
| Extremo a extremo (Playwright) | `make e2e` | 78 |
| Un solo test | `make test T=ruta::nombre_del_test` | 1 |

`T` pasa más argumentos a pytest, y el último `-m` reemplaza al `-m "not e2e"` de `make test`. Los marcadores se combinan con comillas (`make test T='-m "http or integracion"'`), y `T` también acepta una carpeta (`make test T=apps/conteos/`). Los e2e solo corren con `make e2e`, porque `make test` no recoge `app/e2e/`. Los tests de servicio y base de datos no llevan marcador propio: son los de `make test-ci` que no son `http`, `integracion` ni `infra`.

**Permisos reales también en pantalla:** el *fixture* `como_app_user` hace `SET LOCAL ROLE app_user` y falla si el test no tiene transacción envolvente (con `transaction=True`, cada hilo hace `SET ROLE app_user`). En los e2e, el servidor de pruebas corre como `app_user` y Django envía la misma CSP que nginx, así un script o un estilo en línea falla también en `live_server`.

**Aislamiento:** `pytest-django` crea una base aparte (`test_<POSTGRES_DB>`) en el mismo PostgreSQL, le aplica las migraciones y la borra al terminar; la base de desarrollo no se toca (por eso `app_owner` tiene `CREATEDB` en desarrollo y CI). Cada test corre dentro de una transacción que se revierte, así que empieza con el mock recién cargado. Los de concurrencia y Playwright (`transaction=True`) confirman sus datos y al final se vacían las tablas; `serialized_rollback=True` restaura los datos semilla de las migraciones. En CI, además, el servidor de PostgreSQL es un contenedor nuevo en cada *job*.

| Tipo | Caso | Resultado esperado |
|---|---|---|
| **Unitario (servicios)** | Registrar una entrada de 30 dosis para un residente | La existencia del residente aumenta en 30 y se crea un movimiento con usuario, fecha y quién entregó. |
| **Unitario (servicios)** | Dar de baja más dosis de las disponibles | Se lanza `ExistenciaInsuficiente` y el saldo no cambia. |
| **Unitario (servicios)** | Transferir del hogar a un residente cuando falla el abono al destino | La transacción se revierte y el saldo del hogar queda igual (atomicidad). |
| **Concurrencia** | Dos bajas simultáneas que juntas superan la existencia (`@pytest.mark.django_db(transaction=True)` con hilos) | Solo una se aplica y el saldo nunca es negativo. |
| **Unitario (conteos)** | Conteo físico de 18 dosis cuando el sistema registra 20 | La diferencia reportada es −2. |
| **Permisos** | Usuario `Solo lectura` envía un `POST` para registrar una baja | Responde `403` y no se crea el movimiento. |
| **Permisos** | Usuario sin sesión accede a cualquier pantalla | Redirige al login. |
| **API** | `GET /api/v1/existencias?entidad_id=<id>` sin autenticación / autenticado | `401` / `200` con solo las existencias de esa entidad (casos completos en la sección 4.6). |
| **Extremo a extremo** | Login → alta de medicamento → entrada a residente → consulta filtrada por principio activo | El medicamento aparece con la existencia correcta. |

**Criterio:** cobertura ≥ 80 % en todo el código de `apps/`, con ramas y sin contar migraciones ni tests (`[tool.coverage]` de `app/pyproject.toml`, la misma medida en local y en el CI), que el CI exige en cada PR (sección 7.3). Las capas de servicios y permisos, que concentran las reglas críticas del negocio, tienen además el umbral de su ticket (por ejemplo, ≥ 90 % en `services.py`).

**Documentación proceso para esta seccion:**[02-arquitectura.md](02-arquitectura.md)

---

## 3. Modelo de Datos

### **3.1. Diagrama del modelo de datos:**

> Recomendamos usar mermaid para el modelo de datos, y utilizar todos los parámetros que permite la sintaxis para dar el máximo detalle, por ejemplo las claves primarias y foráneas.

**Motor:** PostgreSQL 17. **Convenciones:**
- Claves primarias sustitutas `bigint GENERATED BY DEFAULT AS IDENTITY` (las tablas de catálogo pequeñas usan `smallint`).
- Las claves naturales se protegen con `UNIQUE`.
- Las fechas con hora son `timestamptz`.
- Las cantidades son `numeric(10,2)`, para admitir media tableta sin errores de redondeo.
- **Ninguna clave foránea permite borrar historial:** `PROTECT` en Django y, en PostgreSQL, la FK `NO ACTION` diferida que crea Django, que rechaza el borrado al confirmar la transacción ([ADR-0027](docs/adr/0027-claves-foraneas-protect-diferidas.md)); la FK manual `fk_residente_entidad` es `ON DELETE RESTRICT`. No se puede borrar físicamente ningún registro con historial.

```mermaid
erDiagram
    usuario {
        bigint id PK "IDENTITY"
        varchar username UK "150, NOT NULL"
        varchar password "128, NOT NULL, hash Argon2"
        varchar first_name "150, NOT NULL, DEFAULT vacio"
        varchar last_name "150, NOT NULL, DEFAULT vacio"
        varchar email "254, NOT NULL, DEFAULT vacio"
        boolean is_active "NOT NULL, DEFAULT true, baja logica"
        boolean is_superuser "NOT NULL, DEFAULT false, Administrador"
        boolean is_staff "NOT NULL, DEFAULT false, acceso a /admin"
        timestamptz last_login "NULL"
        timestamptz date_joined "NOT NULL, DEFAULT now()"
    }
    auth_group {
        int id PK "IDENTITY"
        varchar name UK "150, NOT NULL: Solo lectura / Lectura y escritura"
    }
    usuario_groups {
        bigint id PK "IDENTITY"
        bigint usuario_id FK, UK "NOT NULL, UNIQUE: un solo grupo por usuario"
        int group_id FK "NOT NULL"
    }
    auth_permission {
        int id PK "IDENTITY"
        varchar codename "100, NOT NULL, ej. add_movimiento"
        varchar name "255, NOT NULL"
        int content_type_id "FK a django_content_type (no mostrado)"
    }
    auth_group_permissions {
        bigint id PK "IDENTITY"
        int group_id FK "NOT NULL, UK compuesto con permission_id"
        int permission_id FK "NOT NULL"
    }
    presentacion {
        smallint id PK "IDENTITY"
        varchar nombre UK "60, NOT NULL, unico sin distinguir mayusculas ni acentos: tableta, capsula, jarabe..."
        boolean activo "NOT NULL, DEFAULT true"
    }
    principio_activo {
        bigint id PK "IDENTITY"
        varchar nombre UK "150, NOT NULL, unico sin distinguir mayusculas"
        timestamptz creado_en "NOT NULL, DEFAULT now()"
    }
    medicamento {
        bigint id PK "IDENTITY"
        varchar nombre_comercial "150, NOT NULL"
        varchar tipo "10, NOT NULL, CHECK GENERICO u ORIGINAL"
        smallint presentacion_id FK "NOT NULL"
        varchar concentracion "60, NOT NULL, ej. 500 mg"
        boolean activo "NOT NULL, DEFAULT true, baja logica"
        timestamptz creado_en "NOT NULL, DEFAULT now()"
        timestamptz actualizado_en "NOT NULL, DEFAULT now()"
    }
    medicamento_principio_activo {
        bigint id PK "IDENTITY"
        bigint medicamento_id FK "NOT NULL, UK compuesto con principio_activo_id"
        bigint principio_activo_id FK "NOT NULL"
    }
    entidad {
        bigint id PK "IDENTITY, UK compuesto (id, tipo)"
        varchar tipo "10, NOT NULL, CHECK HOGAR o RESIDENTE"
        varchar nombre "150, obligatorio solo si HOGAR; NULL si RESIDENTE"
        timestamptz creado_en "NOT NULL, DEFAULT now()"
        timestamptz actualizado_en "NOT NULL, DEFAULT now()"
    }
    residente {
        bigint entidad_id PK, FK "FK compuesta (entidad_id, tipo) a entidad"
        varchar tipo "10, NOT NULL, CHECK = RESIDENTE"
        varchar primer_nombre "60, NOT NULL"
        varchar segundo_nombre "60, NULL"
        varchar primer_apellido "60, NOT NULL"
        varchar segundo_apellido "60, NULL"
        date fecha_nacimiento "NOT NULL"
        date fecha_ingreso "NOT NULL"
        varchar estado "10, NOT NULL, DEFAULT ACTIVO, CHECK ACTIVO, EGRESADO, FALLECIDO"
        date fecha_baja "NULL si ACTIVO, obligatoria en otro caso"
    }
    existencia {
        bigint id PK "IDENTITY"
        bigint entidad_id FK "NOT NULL, UK compuesto con medicamento_id"
        bigint medicamento_id FK "NOT NULL"
        numeric saldo "10,2, NOT NULL, DEFAULT 0, CHECK mayor o igual a 0"
        timestamptz actualizado_en "NOT NULL, DEFAULT now()"
    }
    motivo_baja {
        smallint id PK "IDENTITY"
        varchar clave UK "30, NOT NULL, ej. CADUCIDAD"
        varchar descripcion "100, NOT NULL"
        boolean activo "NOT NULL, DEFAULT true"
    }
    movimiento {
        bigint id PK "IDENTITY"
        varchar tipo "15, NOT NULL, CHECK ENTRADA, TRANSFERENCIA, BAJA"
        bigint medicamento_id FK "NOT NULL"
        numeric cantidad "10,2, NOT NULL, CHECK mayor a 0, en dosis"
        bigint entidad_origen_id FK "NULL en ENTRADA"
        bigint entidad_destino_id FK "NULL en BAJA"
        smallint motivo_baja_id FK "obligatorio solo en BAJA"
        varchar origen_entrada "10, CHECK FAMILIAR, HOGAR, OTRO; solo ENTRADA"
        varchar entregado_por "150, quien entrego; solo ENTRADA"
        bigint corrige_a_id FK, UK "NULL, movimiento que corrige"
        text nota "NULL"
        bigint usuario_id FK "NOT NULL, quien registro"
        timestamptz fecha_hora "NOT NULL, DEFAULT now()"
    }
    pauta {
        bigint id PK "IDENTITY"
        bigint residente_id FK "NOT NULL, a residente.entidad_id"
        bigint medicamento_id FK "NOT NULL"
        numeric dosis "6,2, NOT NULL, CHECK mayor a 0, dosis por toma"
        smallint frecuencia_horas "NOT NULL, CHECK 1 a 168, cada N horas"
        boolean si_necesario "NOT NULL, DEFAULT false, PRN"
        text indicaciones "NULL"
        date fecha_inicio "NOT NULL"
        date fecha_fin "NULL = vigente, CHECK mayor o igual a fecha_inicio"
        bigint registrado_por_id FK "NOT NULL, a usuario"
        timestamptz creado_en "NOT NULL, DEFAULT now()"
    }
    conteo_fisico {
        bigint id PK "IDENTITY"
        bigint entidad_id FK "NOT NULL"
        date periodo_inicio "NOT NULL"
        date periodo_fin "NOT NULL, CHECK mayor o igual a periodo_inicio"
        varchar estado "10, NOT NULL, DEFAULT EN_PROCESO, CHECK EN_PROCESO o CERRADO"
        bigint usuario_id FK "NOT NULL, quien realiza el conteo"
        timestamptz creado_en "NOT NULL, DEFAULT now()"
        timestamptz cerrado_en "NULL, obligatoria si CERRADO"
        text nota "NULL"
    }
    detalle_conteo {
        bigint id PK "IDENTITY"
        bigint conteo_id FK "NOT NULL, UK compuesto con medicamento_id"
        bigint medicamento_id FK "NOT NULL"
        numeric cantidad_fisica "10,2, NOT NULL, CHECK mayor o igual a 0"
        numeric cantidad_sistema "10,2, NOT NULL, foto del saldo al contar"
        numeric diferencia "10,2, GENERATED: fisica menos sistema, STORED"
    }

    usuario ||--o| usuario_groups : "tiene a lo sumo uno"
    auth_group ||--o{ usuario_groups : "agrupa"
    auth_group ||--o{ auth_group_permissions : "otorga"
    auth_permission ||--o{ auth_group_permissions : "incluido en"
    presentacion ||--o{ medicamento : "clasifica"
    medicamento ||--|{ medicamento_principio_activo : "contiene"
    principio_activo ||--o{ medicamento_principio_activo : "forma parte de"
    entidad ||--o| residente : "subtipo"
    entidad ||--o{ existencia : "posee"
    medicamento ||--o{ existencia : "se almacena como"
    medicamento ||--o{ movimiento : "se mueve en"
    entidad |o--o{ movimiento : "origen"
    entidad |o--o{ movimiento : "destino"
    motivo_baja |o--o{ movimiento : "justifica"
    usuario ||--o{ movimiento : "registra"
    movimiento |o--o| movimiento : "corrige a"
    residente ||--o{ pauta : "tiene"
    medicamento ||--o{ pauta : "se prescribe en"
    usuario ||--o{ pauta : "registra"
    entidad ||--o{ conteo_fisico : "se cuenta en"
    usuario ||--o{ conteo_fisico : "realiza"
    conteo_fisico ||--|{ detalle_conteo : "incluye"
    medicamento ||--o{ detalle_conteo : "se cuenta en"
```

**Correspondencia con los almacenes del DFD (sección 2.1.1):**

| Almacén | Tablas |
|---|---|
| D1 Usuarios y grupos | `usuario`, `auth_group`, `usuario_groups`, `auth_permission`, `auth_group_permissions` |
| D2 Medicamentos | `medicamento`, `presentacion`, `principio_activo`, `medicamento_principio_activo` |
| D3 Entidades | `entidad` (supertipo), `residente` (subtipo) |
| D4 Existencias | `existencia` |
| D5 Movimientos | `movimiento`, `motivo_baja` |
| D6 Pautas | `pauta` |
| Conteos físicos | `conteo_fisico`, `detalle_conteo` |

**Restricciones avanzadas (DDL PostgreSQL).** Django genera la mayoría con `UniqueConstraint`, `CheckConstraint`, `ExclusionConstraint` y `GeneratedField`. Las demás se agregan en migraciones con `RunSQL`. Los índices únicos por expresión (`uq_medicamento_nombre_pres_conc`, `uq_principio_activo_nombre` y `uq_presentacion_nombre`) se declaran como `UniqueConstraint` con expresiones en `Meta.constraints`, no con `RunSQL`: así los formularios de Django (incluido `/admin/`) los validan y muestran el error junto al campo, en lugar de un error `500`.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;  -- para la restricción de exclusión de pautas
CREATE EXTENSION IF NOT EXISTS pg_trgm;     -- búsqueda por nombre / principio activo (ver 3.3)
CREATE EXTENSION IF NOT EXISTS unaccent;    -- comparar sin acentos: "Losartán" = "losartan"

-- Envoltura IMMUTABLE de unaccent, necesaria para usarla en índices
CREATE FUNCTION f_unaccent(text) RETURNS text
    LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
    RETURN public.unaccent('public.unaccent'::regdictionary, $1);

-- D1: cada usuario pertenece a un solo grupo
ALTER TABLE usuario_groups ADD CONSTRAINT uq_usuario_un_grupo UNIQUE (usuario_id);

-- D2: sin duplicados de nombre comercial + presentación + concentración
--     (sin distinguir mayúsculas ni acentos)
CREATE UNIQUE INDEX uq_medicamento_nombre_pres_conc
    ON medicamento (f_unaccent(lower(nombre_comercial)), presentacion_id, f_unaccent(lower(concentracion)));
CREATE UNIQUE INDEX uq_principio_activo_nombre ON principio_activo (f_unaccent(lower(nombre)));
CREATE UNIQUE INDEX uq_presentacion_nombre     ON presentacion     (f_unaccent(lower(nombre)));
ALTER TABLE medicamento ADD CONSTRAINT ck_medicamento_tipo CHECK (tipo IN ('GENERICO', 'ORIGINAL'));
ALTER TABLE medicamento_principio_activo
    ADD CONSTRAINT uq_mpa_medicamento_principio UNIQUE (medicamento_id, principio_activo_id);

-- D3: un solo Hogar y subtipo coherente con el supertipo
CREATE UNIQUE INDEX uq_entidad_un_hogar ON entidad (tipo) WHERE tipo = 'HOGAR';
ALTER TABLE entidad
    ADD CONSTRAINT uq_entidad_id_tipo UNIQUE (id, tipo),
    ADD CONSTRAINT ck_entidad_tipo    CHECK (tipo IN ('HOGAR', 'RESIDENTE')),
    ADD CONSTRAINT ck_entidad_nombre  CHECK ((tipo = 'HOGAR') = (nombre IS NOT NULL));
ALTER TABLE residente
    ADD CONSTRAINT ck_residente_tipo  CHECK (tipo = 'RESIDENTE'),
    ADD CONSTRAINT ck_residente_estado CHECK (estado IN ('ACTIVO', 'EGRESADO', 'FALLECIDO')),
    ADD CONSTRAINT fk_residente_entidad FOREIGN KEY (entidad_id, tipo)
        REFERENCES entidad (id, tipo) ON DELETE RESTRICT,
    ADD CONSTRAINT ck_residente_baja  CHECK ((estado = 'ACTIVO') = (fecha_baja IS NULL)),
    ADD CONSTRAINT ck_residente_fechas CHECK (fecha_baja IS NULL OR fecha_baja >= fecha_ingreso);

-- D4: un saldo por entidad y medicamento, nunca negativo
ALTER TABLE existencia
    ADD CONSTRAINT uq_existencia UNIQUE (entidad_id, medicamento_id),
    ADD CONSTRAINT ck_existencia_saldo CHECK (saldo >= 0);

-- D5: columnas obligatorias y prohibidas según el tipo de movimiento
ALTER TABLE movimiento ADD CONSTRAINT ck_movimiento_por_tipo CHECK (
    (tipo = 'ENTRADA'
        AND entidad_origen_id IS NULL AND entidad_destino_id IS NOT NULL
        AND motivo_baja_id IS NULL
        AND (corrige_a_id IS NOT NULL OR (origen_entrada IS NOT NULL AND entregado_por IS NOT NULL)))
 OR (tipo = 'TRANSFERENCIA'
        AND entidad_origen_id IS NOT NULL AND entidad_destino_id IS NOT NULL
        AND entidad_origen_id <> entidad_destino_id
        AND motivo_baja_id IS NULL AND origen_entrada IS NULL AND entregado_por IS NULL)
 OR (tipo = 'BAJA'
        AND entidad_origen_id IS NOT NULL AND entidad_destino_id IS NULL
        AND motivo_baja_id IS NOT NULL AND origen_entrada IS NULL AND entregado_por IS NULL)
);
ALTER TABLE movimiento
    ADD CONSTRAINT ck_movimiento_cantidad CHECK (cantidad > 0),
    ADD CONSTRAINT uq_movimiento_corrige UNIQUE (corrige_a_id),
    ADD CONSTRAINT ck_movimiento_no_autocorrige CHECK (corrige_a_id <> id),
    ADD CONSTRAINT ck_movimiento_origen_entrada
        CHECK (origen_entrada IS NULL OR origen_entrada IN ('FAMILIAR', 'HOGAR', 'OTRO'));

-- D5: inmutabilidad (doble barrera: privilegios + trigger)
REVOKE UPDATE, DELETE, TRUNCATE ON movimiento FROM app_user;
CREATE FUNCTION fn_movimiento_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Los movimientos son inmutables: registre un movimiento de corrección';
END $$;
CREATE TRIGGER tg_movimiento_inmutable BEFORE UPDATE OR DELETE ON movimiento
    FOR EACH ROW EXECUTE FUNCTION fn_movimiento_inmutable();

-- D6: sin pautas con vigencias traslapadas para el mismo residente y medicamento
ALTER TABLE pauta
    ADD CONSTRAINT ck_pauta_dosis      CHECK (dosis > 0),
    ADD CONSTRAINT ck_pauta_frecuencia CHECK (frecuencia_horas BETWEEN 1 AND 168),
    ADD CONSTRAINT ck_pauta_fechas     CHECK (fecha_fin IS NULL OR fecha_fin >= fecha_inicio),
    ADD CONSTRAINT ex_pauta_sin_traslape EXCLUDE USING gist (
        residente_id WITH =, medicamento_id WITH =,
        daterange(fecha_inicio, fecha_fin, '[]') WITH &&);

-- Conteos: un renglón por medicamento y diferencia calculada por la base de datos
ALTER TABLE conteo_fisico
    ADD CONSTRAINT ck_conteo_periodo CHECK (periodo_fin >= periodo_inicio),
    ADD CONSTRAINT ck_conteo_estado  CHECK (estado IN ('EN_PROCESO', 'CERRADO')),
    ADD CONSTRAINT ck_conteo_cierre  CHECK ((estado = 'CERRADO') = (cerrado_en IS NOT NULL));
ALTER TABLE detalle_conteo
    ADD CONSTRAINT uq_detalle_conteo UNIQUE (conteo_id, medicamento_id),
    ADD CONSTRAINT ck_detalle_fisica CHECK (cantidad_fisica >= 0);
-- diferencia: numeric(10,2) GENERATED ALWAYS AS (cantidad_fisica - cantidad_sistema) STORED

-- Índices de rendimiento y restricciones de integridad adicionales: ver sección 3.3
```

**Datos semilla (migración de datos):**
- La entidad `HOGAR`.
- Los grupos `Solo lectura` y `Lectura y escritura` con sus permisos.
- Los motivos de baja: `CONSUMO`, `CADUCIDAD`, `MERMA`, `ROTURA`, `DEVOLUCION_FAMILIA`, `DEFUNCION`, `EGRESO` y `CORRECCION`.
- Las presentaciones más comunes: tableta, cápsula, jarabe, gotas, ampolleta, parche, crema, inhalador.

### **3.2. Descripción de entidades principales:**

> Recuerda incluir el máximo detalle de cada entidad, como el nombre y tipo de cada atributo, descripción breve si procede, claves primarias y foráneas, relaciones y tipo de relación, restricciones (unique, not null…), etc.

#### D1 — Usuarios y grupos

**`usuario`**: modelo de usuario propio de Django (`AbstractUser`), definido desde el inicio del proyecto como recomienda Django. Representa a quienes usan el sistema.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `username` | varchar(150) | NOT NULL, UNIQUE | Nombre de inicio de sesión |
| `password` | varchar(128) | NOT NULL | Hash Argon2; nunca la contraseña en claro |
| `first_name` / `last_name` | varchar(150) | NOT NULL, DEFAULT `''` | Nombre para mostrar |
| `email` | varchar(254) | NOT NULL, DEFAULT `''` | Opcional |
| `is_active` | boolean | NOT NULL, DEFAULT true | `false` = usuario dado de baja (no se borra) |
| `is_superuser` | boolean | NOT NULL, DEFAULT false | `true` = **Administrador** |
| `is_staff` | boolean | NOT NULL, DEFAULT false | Acceso al panel `/admin/`: el Administrador y los usuarios de los 2 grupos (habilitadores, sección 5). Solo el Administrador gestiona usuarios y consulta los grupos, que son de solo consulta (HB-08) |
| `last_login` | timestamptz | NULL | Último inicio de sesión |
| `date_joined` | timestamptz | NOT NULL, DEFAULT now() | Fecha de alta |

**Relaciones:**
- `usuario` 1 — 0..1 `usuario_groups` (**un solo grupo**, por el `UNIQUE (usuario_id)`).
- 1 — N con `movimiento`, `pauta` y `conteo_fisico` (quién registró).

**`auth_group` / `usuario_groups` / `auth_permission` / `auth_group_permissions`**: tablas del sistema de permisos de Django.
- `auth_group` contiene exactamente 2 filas: **Solo lectura** (permisos `view_*`) y **Lectura y escritura** (permisos `view_*`, `add_*` y `change_*` de los módulos de negocio).
- `usuario_groups` es la tabla puente usuario ↔ grupo. Django la define como N:M; el `UNIQUE (usuario_id)` la reduce a **N:1**.
- Un usuario que no es superusuario debe tener exactamente un grupo. El "a lo sumo uno" lo garantiza la base de datos y el "al menos uno" lo valida el formulario del panel de administración.

#### D2 — Medicamentos

**`presentacion`**: catálogo de formas farmacéuticas.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | smallint | PK, identity | Identificador |
| `nombre` | varchar(60) | NOT NULL, UNIQUE sin distinguir mayúsculas ni acentos (`uq_presentacion_nombre`) | Tableta, cápsula, jarabe, gotas… |
| `activo` | boolean | NOT NULL, DEFAULT true | Permite retirar opciones sin borrarlas |

**`principio_activo`**: sustancia activa (ej. *paracetamol*, *losartán*).

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `nombre` | varchar(150) | NOT NULL, UNIQUE sin distinguir mayúsculas ni acentos | Nombre de la sustancia; índice trigram para búsqueda (3.3) |
| `creado_en` | timestamptz | NOT NULL, DEFAULT now() | Fecha de alta |

**`medicamento`**: producto del catálogo.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `nombre_comercial` | varchar(150) | NOT NULL | Nombre del producto; índice trigram para búsqueda (3.3) |
| `tipo` | varchar(10) | NOT NULL, CHECK (`GENERICO`, `ORIGINAL`) | Genérico u original |
| `presentacion_id` | smallint | FK → `presentacion.id`, NOT NULL | Forma farmacéutica |
| `concentracion` | varchar(60) | NOT NULL | Texto libre normalizado, ej. `500 mg`, `50 mg / 12.5 mg` |
| `activo` | boolean | NOT NULL, DEFAULT true | **Baja lógica**; se rechaza si existe saldo > 0 en alguna entidad |
| `creado_en` / `actualizado_en` | timestamptz | NOT NULL, DEFAULT now() | Control de cambios |

- **UNIQUE** (nombre comercial, `presentacion_id`, concentración), sin distinguir mayúsculas ni acentos (`f_unaccent(lower(...))`). La unicidad aplica también a los inactivos: en lugar de duplicar, se reactiva.
- **Relaciones:**
  - N:1 con `presentacion`.
  - N:M con `principio_activo`, a través de `medicamento_principio_activo`.
  - 1:N con `existencia`, `movimiento`, `pauta` y `detalle_conteo`.

**`medicamento_principio_activo`**: tabla puente. Un medicamento tiene **uno o más** principios activos (por ejemplo, una combinación) y un principio activo aparece en muchos medicamentos.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `medicamento_id` | bigint | FK → `medicamento.id`, NOT NULL | Medicamento |
| `principio_activo_id` | bigint | FK → `principio_activo.id`, NOT NULL | Principio activo |

- UNIQUE (`medicamento_id`, `principio_activo_id`). El "al menos uno" se valida en la entrada y no en la base, para mantener la flexibilidad (un `CHECK` no puede contar los renglones de la tabla puente): en el MVP, el formulario del panel en el alta y en el cambio del medicamento; en la V2, `POST` y `PATCH /medicamentos`. Las 2 vías dan el mismo mensaje, definido en `apps/catalogo/validadores.py`: "Un medicamento debe tener al menos un principio activo.".

#### D3 — Entidades

**`entidad`**: **supertipo** de todo lo que puede poseer existencias: el Hogar y cada residente. Gracias a él, `existencia`, `movimiento` y `conteo_fisico` tienen una sola FK real hacia "la entidad".

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity; UNIQUE (`id`, `tipo`) | Identificador |
| `tipo` | varchar(10) | NOT NULL, CHECK (`HOGAR`, `RESIDENTE`) | Discriminador del subtipo |
| `nombre` | varchar(150) | NULL; CHECK: obligatorio si y solo si `tipo = 'HOGAR'` | Nombre del Hogar. En los residentes queda nulo, porque su nombre vive desglosado en `residente` (sin duplicarlo) |
| `creado_en` / `actualizado_en` | timestamptz | NOT NULL, DEFAULT now() | Control de cambios |

- **Un solo Hogar:** índice único parcial `(tipo) WHERE tipo = 'HOGAR'`. Se crea con la semilla y la aplicación no permite modificar su tipo ni darlo de baja.

**`residente`**: **subtipo** de `entidad`, con los datos propios del residente (relación 1:0..1).

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `entidad_id` | bigint | PK; FK compuesta (`entidad_id`, `tipo`) → `entidad (id, tipo)` | Misma clave que su entidad |
| `tipo` | varchar(10) | NOT NULL, CHECK = `RESIDENTE` | Garantiza que solo una entidad `RESIDENTE` tenga fila aquí |
| `primer_nombre` | varchar(60) | NOT NULL | Primer nombre (dato personal, LFPDPPP) |
| `segundo_nombre` | varchar(60) | NULL | Segundo nombre, si lo tiene |
| `primer_apellido` | varchar(60) | NOT NULL | Primer apellido |
| `segundo_apellido` | varchar(60) | NULL | Segundo apellido, si lo tiene |
| `fecha_nacimiento` | date | NOT NULL | Dato personal (LFPDPPP) |
| `fecha_ingreso` | date | NOT NULL | Ingreso al hogar |
| `estado` | varchar(10) | NOT NULL, DEFAULT `ACTIVO`, CHECK (`ACTIVO`, `EGRESADO`, `FALLECIDO`) | La baja es **lógica** |
| `fecha_baja` | date | NULL; CHECK: nula si y solo si `ACTIVO`, y ≥ `fecha_ingreso` | Fecha de egreso o defunción |

- **Nombre para mostrar:** se compone al vuelo (`primer_nombre segundo_nombre primer_apellido segundo_apellido`, omitiendo los nulos) y no se guarda. El índice `ix_residente_nombre` (3.3) acelera la búsqueda y el orden por residente.
- **Relaciones:** 1:N con `pauta`. Las existencias, movimientos y conteos del residente cuelgan de su `entidad`.

#### D4 — Existencias

**`existencia`**: saldo actual, en dosis, de un medicamento en una entidad.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `entidad_id` | bigint | FK → `entidad.id`, NOT NULL | Dueño del saldo |
| `medicamento_id` | bigint | FK → `medicamento.id`, NOT NULL | Medicamento |
| `saldo` | numeric(10,2) | NOT NULL, DEFAULT 0, CHECK ≥ 0 | Dosis disponibles (admite 0.5) |
| `actualizado_en` | timestamptz | NOT NULL, DEFAULT now() | Último movimiento aplicado |

- UNIQUE (`entidad_id`, `medicamento_id`).
- **Dato derivado controlado:** el saldo es la suma de los movimientos de esa entidad y ese medicamento. Se guarda materializado porque el DFD lo exige como almacén (D4) y para no sumar todo el historial en cada consulta. Solo lo modifica `inventario/services.py`, dentro de la **misma transacción** que inserta el movimiento y con `SELECT ... FOR UPDATE`. Una consulta de conciliación verifica que `saldo` coincida con la suma de los movimientos; se ejecuta en los tests y como verificación periódica.

#### D5 — Movimientos

**`motivo_baja`**: catálogo de motivos de baja.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | smallint | PK, identity | Identificador |
| `clave` | varchar(30) | NOT NULL, UNIQUE | `CONSUMO`, `CADUCIDAD`, `MERMA`, `ROTURA`, `DEVOLUCION_FAMILIA`, `DEFUNCION`, `EGRESO`, `CORRECCION` |
| `descripcion` | varchar(100) | NOT NULL | Texto para mostrar |
| `activo` | boolean | NOT NULL, DEFAULT true | Permite retirar motivos sin borrarlos |

**`movimiento`**: registro **inmutable** de cada entrada, transferencia o baja. Es la trazabilidad mínima del sistema.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `tipo` | varchar(15) | NOT NULL, CHECK (`ENTRADA`, `TRANSFERENCIA`, `BAJA`) | Tipo de operación |
| `medicamento_id` | bigint | FK → `medicamento.id`, NOT NULL | Medicamento movido |
| `cantidad` | numeric(10,2) | NOT NULL, CHECK > 0 | Dosis; siempre positiva (el sentido lo dan origen y destino) |
| `entidad_origen_id` | bigint | FK → `entidad.id`, NULL | De dónde sale (transferencia y baja) |
| `entidad_destino_id` | bigint | FK → `entidad.id`, NULL | A dónde entra (entrada y transferencia) |
| `motivo_baja_id` | smallint | FK → `motivo_baja.id`, NULL | Obligatorio solo en `BAJA` |
| `origen_entrada` | varchar(10) | NULL, CHECK (`FAMILIAR`, `HOGAR`, `OTRO`) | Quién aporta, solo en `ENTRADA` |
| `entregado_por` | varchar(150) | NULL | Nombre de quien entregó, solo en `ENTRADA` |
| `corrige_a_id` | bigint | FK → `movimiento.id`, NULL, UNIQUE | Movimiento que este corrige (cada movimiento se corrige una sola vez) |
| `nota` | text | NULL | Observaciones |
| `usuario_id` | bigint | FK → `usuario.id`, NOT NULL | Quién registró |
| `fecha_hora` | timestamptz | NOT NULL, DEFAULT now() | Cuándo se registró |

**Reglas por tipo** (CHECK `ck_movimiento_por_tipo`):

| Tipo | Origen | Destino | Motivo | Origen de entrada / entregado por | Efecto en `existencia` |
|---|---|---|---|---|---|
| `ENTRADA` | NULL | obligatorio | NULL | obligatorios (salvo en una corrección) | + destino |
| `TRANSFERENCIA` | obligatorio | obligatorio, ≠ origen | NULL | NULL | − origen / + destino |
| `BAJA` | obligatorio | NULL | obligatorio | NULL | − origen |

- **Inmutabilidad:** el usuario de base de datos de la aplicación no tiene privilegios `UPDATE` ni `DELETE` sobre la tabla, y un *trigger* rechaza cualquier intento de modificación.
- **Corrección de errores:** se registra el movimiento inverso con `corrige_a_id`:
  - Una entrada se corrige con una baja de motivo `CORRECCION`.
  - Una baja se corrige con una entrada.
  - Una transferencia se corrige con la transferencia en sentido contrario.
- **Relaciones:**
  - N:1 con `medicamento`, `usuario` y `motivo_baja` (opcional).
  - N:0..1 con `entidad`, dos veces (origen y destino).
  - 0..1:0..1 consigo misma (corrección).

#### D6 — Pautas

**`pauta`**: dosis y frecuencia de un medicamento para un residente, con vigencia. Es informativa: no mueve existencias.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `residente_id` | bigint | FK → `residente.entidad_id`, NOT NULL | Solo residentes, nunca el Hogar |
| `medicamento_id` | bigint | FK → `medicamento.id`, NOT NULL | Medicamento pautado |
| `dosis` | numeric(6,2) | NOT NULL, CHECK > 0 | Dosis por toma (ej. 0.5, 1, 2) |
| `frecuencia_horas` | smallint | NOT NULL, CHECK 1–168 | Cada cuántas horas (8, 12, 24; semanal = 168) |
| `si_necesario` | boolean | NOT NULL, DEFAULT false | Pauta "en caso necesario" (PRN); la frecuencia es el intervalo mínimo |
| `indicaciones` | text | NULL | Ej. "en ayunas", "con alimentos" |
| `fecha_inicio` | date | NOT NULL | Inicio de vigencia |
| `fecha_fin` | date | NULL, CHECK ≥ `fecha_inicio` | NULL = vigente |
| `registrado_por_id` | bigint | FK → `usuario.id`, NOT NULL | Quién registró |
| `creado_en` | timestamptz | NOT NULL, DEFAULT now() | Fecha de registro |

- **Vigencia sin traslapes:** una restricción de exclusión (`EXCLUDE USING gist`) impide dos pautas con vigencias superpuestas para el mismo residente y medicamento.
- **Cambio de pauta:** se cierra la vigente (`fecha_fin`) y se crea una nueva, así se conserva el historial.

#### Conteos físicos

**`conteo_fisico`**: encabezado de un inventario físico de una entidad para un período.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `entidad_id` | bigint | FK → `entidad.id`, NOT NULL | Entidad inventariada (residente u Hogar) |
| `periodo_inicio` / `periodo_fin` | date | NOT NULL, CHECK fin ≥ inicio | Rango de fechas a demanda |
| `estado` | varchar(10) | NOT NULL, DEFAULT `EN_PROCESO`, CHECK (`EN_PROCESO`, `CERRADO`) | Permite contar en varias sesiones |
| `usuario_id` | bigint | FK → `usuario.id`, NOT NULL | Quién realiza el conteo |
| `creado_en` | timestamptz | NOT NULL, DEFAULT now() | Inicio del conteo |
| `cerrado_en` | timestamptz | NULL; CHECK: obligatoria si y solo si `CERRADO` | Cierre del conteo |
| `nota` | text | NULL | Observaciones |

**`detalle_conteo`**: un renglón por medicamento contado.

| Atributo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | bigint | PK, identity | Identificador |
| `conteo_id` | bigint | FK → `conteo_fisico.id`, NOT NULL | Conteo al que pertenece |
| `medicamento_id` | bigint | FK → `medicamento.id`, NOT NULL | Medicamento contado |
| `cantidad_fisica` | numeric(10,2) | NOT NULL, CHECK ≥ 0 | Dosis contadas físicamente |
| `cantidad_sistema` | numeric(10,2) | NOT NULL | **Foto** del saldo registrado al momento de contar |
| `diferencia` | numeric(10,2) | GENERATED ALWAYS AS (`cantidad_fisica − cantidad_sistema`) STORED | Calculada por la base de datos; nunca se escribe a mano |

- UNIQUE (`conteo_id`, `medicamento_id`).
- `cantidad_sistema` no es redundante: es un hecho histórico (el saldo de ese momento), que cambia después con nuevos movimientos.
- El conteo **no ajusta existencias automáticamente**. Si hay diferencias, el usuario registra los movimientos que correspondan (por ejemplo, una baja por merma). La mecánica completa está en la historia HU-03 (sección 5).

#### Normalización (3FN)

- **1FN:** todos los atributos son atómicos. No hay listas ni grupos repetidos: los principios activos de un medicamento van en una tabla puente, no en una columna separada por comas.
- **2FN:** todas las tablas usan una clave primaria sustituta de una sola columna, así que no hay dependencias parciales. En las tablas puente y de detalle, los atributos dependen de la combinación completa.
- **3FN:** ningún atributo no clave depende de otro atributo no clave:
  - La forma farmacéutica vive en `presentacion` y el motivo de baja en `motivo_baja`, en lugar de repetirse como texto.
  - Los datos del residente están en `residente` y no se repiten en `movimiento` ni en `pauta`.
  - El nombre del residente se guarda una sola vez, desglosado en 4 campos atómicos. `entidad.nombre` solo se usa para el Hogar, así el nombre completo no se repite en dos tablas.
  - El estado activo de una entidad no se duplica: se deriva de `residente.estado` (el Hogar siempre está activo).
- **Excepciones documentadas y controladas:**
  - `existencia.saldo`: dato derivado materializado, mantenido en la misma transacción que el movimiento y conciliable.
  - `detalle_conteo.cantidad_sistema`: foto histórica, no redundancia.
  - `detalle_conteo.diferencia`: columna generada por la base de datos.
  - El **reporte mensual no tiene tabla**: se calcula con consultas sobre `movimiento` y `existencia`.

#### Antipatrones evitados

| Antipatrón | Riesgo | Cómo se evita en este modelo |
|---|---|---|
| **Asociación polimórfica** (`entidad_tipo` + `entidad_id` sin FK) | Referencias huérfanas: la base de datos no puede validar la FK | Supertipo `entidad` con subtipo `residente`. Todas las FK son reales y la FK compuesta (`entidad_id`, `tipo`) impide subtipos incoherentes |
| **Listas separadas por comas** (*jaywalking*) en principio activo | No se puede filtrar ni indexar bien, y hay duplicados ocultos | Tabla puente `medicamento_principio_activo` |
| **EAV** (entidad-atributo-valor) | Sin tipos ni restricciones; consultas complejas | Columnas explícitas y tipadas en cada tabla |
| **ENUM/CHECK para listas que cambian** | Requiere migraciones para agregar valores | `presentacion` y `motivo_baja` son tablas de catálogo. CHECK solo para dominios fijos ligados a la lógica (`tipo` de movimiento, `estado`) |
| **Restricciones solo en la aplicación** | Un error o un acceso directo a la base de datos rompe las reglas | `UNIQUE`, `CHECK`, `EXCLUDE` y FK en PostgreSQL. La aplicación valida primero para dar mensajes claros |
| **Borrado físico de historial** | Se pierde la trazabilidad y quedan FK rotas | Baja lógica (`activo`, `estado`, `is_active`), `PROTECT` en las FK (ADR-0027) y movimientos inmutables |
| **`FLOAT` para cantidades** | Errores de redondeo en saldos | `numeric(10,2)` |
| **Claves naturales mutables como PK** | Cambiar un nombre rompe las referencias | PK sustitutas e índices `UNIQUE` sobre las claves naturales |
| **Datos derivados sin control** | Saldos que no cuadran | Saldo actualizado solo en la transacción del movimiento, con `CHECK ≥ 0`, conciliación y diferencia generada por la base de datos |
| **Fechas sin zona horaria** | Horas ambiguas al migrar a un VPS | `timestamptz` para fecha y hora; `date` para fechas de calendario |
| **Columnas repetidas** (`dosis1`, `dosis2`…) | Esquema rígido | Una fila por pauta, con vigencia |
| **Contraseñas legibles** | Exposición de credenciales | Solo el hash Argon2 en `usuario.password` |

### **3.3. Optimización para rendimiento: índices y restricciones de integridad**

**Volumen esperado.** El catálogo y las entidades son pequeños: unos 300 medicamentos y 21 entidades (20 residentes y el Hogar). La tabla que crece es **`movimiento`**: si se registran las bajas por consumo, son unas 20 personas × 8 medicamentos × 1 a 3 registros al día, es decir, **60,000 a 175,000 filas por año**. Le siguen `detalle_conteo` y `pauta`. Por eso los índices se concentran en las 3 consultas frecuentes y en `movimiento`. En las tablas de catálogo el beneficio principal es la **búsqueda parcial sin acentos**, que sin índice no escala.

**Principios aplicados:**
- Cada índice atiende una consulta concreta. No se indexa "por si acaso", porque cada índice encarece las escrituras.
- **Sin índices redundantes:** Django crea un índice por cada `ForeignKey`. Cuando un índice compuesto ya empieza por esa columna, se declara `db_index=False` para no duplicarlo. Las FK siguen protegidas por `PROTECT` (ADR-0027), porque el índice compuesto también sirve para esas comprobaciones.
- **Orden de columnas:** primero la de igualdad (`=`), luego la de rango u orden (`fecha`).
- **Índices parciales e `INCLUDE`** donde reducen tamaño o permiten *index-only scans*, sin indexar columnas que se actualizan en cada movimiento (`existencia.saldo`).

#### Consulta 1 — Búsqueda por medicamento y/o principio activo, con existencias

```sql
-- Búsqueda parcial, sin acentos ni mayúsculas (mínimo 3 caracteres, como exige trigram).
-- UNION en lugar de OR, para que cada rama use su propio índice.
WITH coincidencias AS (
    SELECT m.id
    FROM medicamento m
    WHERE m.activo
      AND f_unaccent(lower(m.nombre_comercial)) LIKE '%' || f_unaccent(lower(:q)) || '%'
    UNION
    SELECT mpa.medicamento_id
    FROM principio_activo pa
    JOIN medicamento_principio_activo mpa ON mpa.principio_activo_id = pa.id
    WHERE f_unaccent(lower(pa.nombre)) LIKE '%' || f_unaccent(lower(:q)) || '%'
)
SELECT m.id, m.nombre_comercial, p.nombre AS presentacion, m.concentracion,
       e.entidad_id, e.saldo
FROM coincidencias c
JOIN medicamento m       ON m.id = c.id AND m.activo
JOIN presentacion p      ON p.id = m.presentacion_id
LEFT JOIN existencia e   ON e.medicamento_id = m.id AND e.saldo > 0
                        AND (:entidad_id IS NULL OR e.entidad_id = :entidad_id)
ORDER BY m.nombre_comercial;
```

| Índice | Tabla | Definición | Para qué |
|---|---|---|---|
| `ix_medicamento_nombre_trgm` | `medicamento` | `GIN (f_unaccent(lower(nombre_comercial)) gin_trgm_ops) WHERE activo` | Búsqueda parcial por nombre, solo en el catálogo vigente |
| `ix_principio_activo_trgm` | `principio_activo` | `GIN (f_unaccent(lower(nombre)) gin_trgm_ops)` | Búsqueda parcial por principio activo |
| `ix_mpa_principio_medicamento` | `medicamento_principio_activo` | `(principio_activo_id, medicamento_id)` | Principio activo → medicamentos (el `UNIQUE (medicamento_id, principio_activo_id)` cubre el sentido inverso) |
| `ix_existencia_med_entidad` | `existencia` | `(medicamento_id, entidad_id)` | Medicamento → existencias en todas las entidades. El `UNIQUE (entidad_id, medicamento_id)` cubre entidad → medicamentos |

> **Por qué `existencia.saldo` no va en el índice:** el saldo cambia en cada movimiento. Si estuviera indexado (incluso en `INCLUDE`), PostgreSQL no podría hacer actualizaciones *HOT* y tendría que reescribir los índices cada vez. Además, la tabla se declara con `fillfactor = 90` para dejar espacio a esas actualizaciones en la misma página.

#### Consulta 2 — Búsqueda por medicamento y detalles del conteo físico

```sql
-- a) Detalle de un conteo (pantalla del conteo)
SELECT d.medicamento_id, m.nombre_comercial, d.cantidad_fisica, d.cantidad_sistema, d.diferencia
FROM detalle_conteo d JOIN medicamento m ON m.id = d.medicamento_id
WHERE d.conteo_id = :conteo_id;

-- b) Historial de conteos de un medicamento (¿en qué conteos hubo diferencias?)
SELECT c.id, c.entidad_id, c.periodo_inicio, c.periodo_fin, d.cantidad_fisica, d.cantidad_sistema, d.diferencia
FROM detalle_conteo d JOIN conteo_fisico c ON c.id = d.conteo_id
WHERE d.medicamento_id = :medicamento_id AND d.diferencia <> 0
ORDER BY c.periodo_fin DESC;

-- c) Existencia vs registrados: movimientos de una entidad y un medicamento en el período del conteo
SELECT tipo, cantidad, fecha_hora
FROM movimiento
WHERE (entidad_origen_id = :entidad_id OR entidad_destino_id = :entidad_id)
  AND medicamento_id = :medicamento_id
  AND fecha_hora >= :periodo_inicio AND fecha_hora < :periodo_fin + 1;

-- d) Lo registrado al cerrar lo que nadie contó (conteo cerrado, HU-05; TK-11): por Medicamento
--    sin renglón, lo que llegó menos lo que salió hasta el cierre, incluido. Lo que llega
--    después del cierre no sale
SELECT medicamento_id,
       SUM(CASE WHEN entidad_destino_id = :entidad_id THEN cantidad ELSE -cantidad END) AS registrado
FROM movimiento
WHERE (entidad_origen_id = :entidad_id OR entidad_destino_id = :entidad_id)
  AND fecha_hora <= (SELECT cerrado_en FROM conteo_fisico WHERE id = :conteo_id AND estado = 'CERRADO')
  AND medicamento_id NOT IN (SELECT medicamento_id FROM detalle_conteo WHERE conteo_id = :conteo_id)
GROUP BY medicamento_id;
```

| Índice | Tabla | Definición | Para qué |
|---|---|---|---|
| `uq_detalle_conteo` (ya existente) | `detalle_conteo` | `UNIQUE (conteo_id, medicamento_id)` | Consulta a: renglones de un conteo |
| `ix_detalle_medicamento_conteo` | `detalle_conteo` | `(medicamento_id, conteo_id) INCLUDE (cantidad_fisica, cantidad_sistema, diferencia)` | Consulta b: historial por medicamento con *index-only scan* (el detalle casi no se actualiza) |
| `ix_detalle_con_diferencia` | `detalle_conteo` | `(medicamento_id) WHERE diferencia <> 0` | Consulta b: solo los renglones con diferencias; índice muy pequeño |
| `ix_conteo_entidad_periodo` | `conteo_fisico` | `(entidad_id, periodo_fin DESC)` | Conteos de un residente o del Hogar, del más reciente al más antiguo |
| `uq_conteo_en_proceso` | `conteo_fisico` | `UNIQUE (entidad_id) WHERE estado = 'EN_PROCESO'` | Integridad: un solo conteo en proceso por entidad (HU-03). Lo crea TK-06; el servicio lo valida antes con `CONTEO_EN_PROCESO`, y con el mismo índice busca el conteo abierto de la entidad. No duplica `ix_conteo_entidad_periodo`: es parcial |
| `ix_movimiento_origen_med_fecha` | `movimiento` | `(entidad_origen_id, medicamento_id, fecha_hora) WHERE entidad_origen_id IS NOT NULL` | Consultas c y d (salidas). Parcial: excluye las entradas, que no tienen origen |
| `ix_movimiento_dest_med_fecha` | `movimiento` | `(entidad_destino_id, medicamento_id, fecha_hora) WHERE entidad_destino_id IS NOT NULL` | Consultas c y d (entradas). El planificador puede combinar ambos índices con un *BitmapOr*, o usar `ix_movimiento_med_fecha` y filtrar por entidad, según las estadísticas de la tabla |
| `ix_movimiento_med_fecha` | `movimiento` | `(medicamento_id, fecha_hora)` | Historial (kárdex) de un medicamento en todas las entidades |
| `brin_movimiento_fecha` | `movimiento` | `BRIN (fecha_hora)` | Reporte mensual por rango de fechas. `movimiento` solo recibe inserciones en orden cronológico, el caso ideal para BRIN: el índice ocupa unos KB |

#### Consulta 3 — Pautas por residente

```sql
-- a) Pautas vigentes de un residente (la consulta más frecuente)
SELECT p.*, m.nombre_comercial
FROM pauta p JOIN medicamento m ON m.id = p.medicamento_id
WHERE p.residente_id = :residente_id
  AND p.fecha_inicio <= current_date
  AND (p.fecha_fin IS NULL OR p.fecha_fin >= current_date);

-- b) Historial de pautas del residente
SELECT * FROM pauta WHERE residente_id = :residente_id ORDER BY fecha_inicio DESC;
```

| Índice | Tabla | Definición | Para qué |
|---|---|---|---|
| `ix_pauta_vigente` | `pauta` | `(residente_id, medicamento_id) WHERE fecha_fin IS NULL` | Consulta a: las pautas abiertas, que son casi todas las vigentes. Índice parcial y pequeño |
| `ix_pauta_residente_inicio` | `pauta` | `(residente_id, fecha_inicio DESC)` | Consulta b, y las pautas vigentes con fecha de fin futura |
| `ex_pauta_sin_traslape` (ya existente) | `pauta` | `GiST (residente_id, medicamento_id, daterange)` | Integridad de la vigencia; también sirve para buscar la pauta vigente de un medicamento específico |
| `ix_residente_nombre` | `residente` | `(f_unaccent(lower(primer_apellido)), f_unaccent(lower(primer_nombre)))` | Buscar y ordenar residentes por apellido y nombre, sin acentos |

#### DDL de índices

```sql
-- Consulta 1
CREATE INDEX ix_medicamento_nombre_trgm ON medicamento
    USING gin (f_unaccent(lower(nombre_comercial)) gin_trgm_ops) WHERE activo;
CREATE INDEX ix_principio_activo_trgm ON principio_activo
    USING gin (f_unaccent(lower(nombre)) gin_trgm_ops);
CREATE INDEX ix_mpa_principio_medicamento ON medicamento_principio_activo (principio_activo_id, medicamento_id);
CREATE INDEX ix_existencia_med_entidad ON existencia (medicamento_id, entidad_id);
ALTER TABLE existencia SET (fillfactor = 90);

-- Consulta 2
CREATE INDEX ix_detalle_medicamento_conteo ON detalle_conteo (medicamento_id, conteo_id)
    INCLUDE (cantidad_fisica, cantidad_sistema, diferencia);
CREATE INDEX ix_detalle_con_diferencia ON detalle_conteo (medicamento_id) WHERE diferencia <> 0;
CREATE INDEX ix_conteo_entidad_periodo ON conteo_fisico (entidad_id, periodo_fin DESC);
CREATE UNIQUE INDEX uq_conteo_en_proceso ON conteo_fisico (entidad_id) WHERE estado = 'EN_PROCESO';  -- TK-06
CREATE INDEX ix_movimiento_origen_med_fecha ON movimiento (entidad_origen_id, medicamento_id, fecha_hora)
    WHERE entidad_origen_id IS NOT NULL;
CREATE INDEX ix_movimiento_dest_med_fecha ON movimiento (entidad_destino_id, medicamento_id, fecha_hora)
    WHERE entidad_destino_id IS NOT NULL;
CREATE INDEX ix_movimiento_med_fecha ON movimiento (medicamento_id, fecha_hora);
CREATE INDEX brin_movimiento_fecha ON movimiento USING brin (fecha_hora);

-- Consulta 3
CREATE INDEX ix_pauta_vigente ON pauta (residente_id, medicamento_id) WHERE fecha_fin IS NULL;
CREATE INDEX ix_pauta_residente_inicio ON pauta (residente_id, fecha_inicio DESC);
CREATE INDEX ix_residente_nombre ON residente (f_unaccent(lower(primer_apellido)), f_unaccent(lower(primer_nombre)));
```

**Índices de FK que Django no debe crear** (`db_index=False`), porque ya los cubre un índice compuesto:

| FK | Cubierta por |
|---|---|
| `medicamento_principio_activo.medicamento_id` | `UNIQUE (medicamento_id, principio_activo_id)` |
| `medicamento_principio_activo.principio_activo_id` | `ix_mpa_principio_medicamento` |
| `existencia.entidad_id` | `uq_existencia (entidad_id, medicamento_id)` |
| `existencia.medicamento_id` | `ix_existencia_med_entidad` |
| `movimiento.entidad_origen_id` / `entidad_destino_id` | `ix_movimiento_origen_med_fecha` / `ix_movimiento_dest_med_fecha` |
| `movimiento.medicamento_id` | `ix_movimiento_med_fecha` |
| `detalle_conteo.conteo_id` / `medicamento_id` | `uq_detalle_conteo` / `ix_detalle_medicamento_conteo` |
| `conteo_fisico.entidad_id` | `ix_conteo_entidad_periodo` |
| `pauta.residente_id` | `ix_pauta_residente_inicio` |

**FK sin índice porque ninguna consulta las usa** (`db_index=False`, ADR-0018):

| FK | Por qué no lleva índice |
|---|---|
| `movimiento.motivo_baja_id` | Ninguna consulta de esta sección filtra por el motivo de baja |
| `movimiento.usuario_id` | Ninguna consulta de esta sección filtra por el usuario que registró el Movimiento |
| `conteo_fisico.usuario_id` | Ninguna consulta de esta sección filtra por el usuario del conteo |

Cada índice de más encarece las escrituras de `movimiento`, la tabla que más crece. Sin índice, el chequeo de la FK al borrar un usuario o un motivo de baja recorrería la tabla, pero ninguno se borra: `PROTECT` lo impide (ADR-0027) y se dan de baja de forma lógica (ADR-0009). La misma regla queda pendiente para `pauta.medicamento_id` y `pauta.registrado_por_id`, que conservan su índice sin que ninguna consulta lo use (historia de Pautas, `docs/tickets/pendientes.md`).

#### Restricciones de integridad adicionales

Complementan las de la sección 3.1. Llevan a la base de datos las reglas de negocio que antes solo validaba la aplicación, para que ni un error de código ni un acceso directo puedan romperlas.

| Regla | Mecanismo | Tabla |
|---|---|---|
| No se da de baja un medicamento con existencias | *Trigger* `BEFORE UPDATE OF activo` | `medicamento` |
| No entran existencias a un medicamento inactivo ni a un residente egresado o fallecido (salvo correcciones) | *Trigger* `BEFORE INSERT` | `movimiento` |
| Solo se registran pautas para residentes activos y medicamentos activos | *Trigger* `BEFORE INSERT` | `pauta` |
| Un conteo cerrado no se modifica, ni su encabezado ni sus renglones | *Triggers* `BEFORE UPDATE OR DELETE` / `INSERT OR UPDATE OR DELETE` | `conteo_fisico`, `detalle_conteo` |
| Los textos obligatorios no pueden ser solo espacios | `CHECK (btrim(col) <> '')` | `medicamento`, `principio_activo`, `presentacion`, `entidad`, `residente`, `movimiento` |
| Fechas del residente coherentes | `CHECK` | `residente` |
| La foto del saldo en el conteo no es negativa | `CHECK` | `detalle_conteo` |

```sql
-- Textos obligatorios no vacíos y fechas coherentes
ALTER TABLE medicamento      ADD CONSTRAINT ck_medicamento_textos
    CHECK (btrim(nombre_comercial) <> '' AND btrim(concentracion) <> '');
ALTER TABLE principio_activo ADD CONSTRAINT ck_principio_activo_nombre CHECK (btrim(nombre) <> '');
ALTER TABLE presentacion     ADD CONSTRAINT ck_presentacion_nombre     CHECK (btrim(nombre) <> '');
ALTER TABLE entidad          ADD CONSTRAINT ck_entidad_nombre_no_vacio CHECK (nombre IS NULL OR btrim(nombre) <> '');
ALTER TABLE residente
    ADD CONSTRAINT ck_residente_nombres
        CHECK (btrim(primer_nombre) <> '' AND btrim(primer_apellido) <> ''),
    ADD CONSTRAINT ck_residente_nacimiento
        CHECK (fecha_nacimiento >= DATE '1900-01-01' AND fecha_ingreso >= fecha_nacimiento);
ALTER TABLE movimiento       ADD CONSTRAINT ck_movimiento_entregado
    CHECK (entregado_por IS NULL OR btrim(entregado_por) <> '');
ALTER TABLE detalle_conteo   ADD CONSTRAINT ck_detalle_sistema CHECK (cantidad_sistema >= 0);

-- Medicamento: la baja lógica se rechaza si hay existencias
CREATE FUNCTION fn_medicamento_baja_sin_existencias() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.activo AND NOT NEW.activo AND EXISTS (
        SELECT 1 FROM existencia WHERE medicamento_id = NEW.id AND saldo > 0) THEN
        RAISE EXCEPTION 'No se puede dar de baja el medicamento %: tiene existencias', NEW.id;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tg_medicamento_baja BEFORE UPDATE OF activo ON medicamento
    FOR EACH ROW EXECUTE FUNCTION fn_medicamento_baja_sin_existencias();

-- Movimiento: el destino debe estar activo (las correcciones quedan exentas)
CREATE FUNCTION fn_movimiento_validar_destino() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.entidad_destino_id IS NOT NULL AND NEW.corrige_a_id IS NULL THEN
        IF NOT (SELECT activo FROM medicamento WHERE id = NEW.medicamento_id) THEN
            RAISE EXCEPTION 'El medicamento % está dado de baja', NEW.medicamento_id;
        END IF;
        IF EXISTS (SELECT 1 FROM residente
                   WHERE entidad_id = NEW.entidad_destino_id AND estado <> 'ACTIVO') THEN
            RAISE EXCEPTION 'La entidad destino % no está activa', NEW.entidad_destino_id;
        END IF;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tg_movimiento_validar_destino BEFORE INSERT ON movimiento
    FOR EACH ROW EXECUTE FUNCTION fn_movimiento_validar_destino();

-- Pauta: solo residentes y medicamentos activos
CREATE FUNCTION fn_pauta_validar() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM residente
                   WHERE entidad_id = NEW.residente_id AND estado = 'ACTIVO') THEN
        RAISE EXCEPTION 'El residente % no está activo', NEW.residente_id;
    END IF;
    IF NOT (SELECT activo FROM medicamento WHERE id = NEW.medicamento_id) THEN
        RAISE EXCEPTION 'El medicamento % está dado de baja', NEW.medicamento_id;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tg_pauta_validar BEFORE INSERT ON pauta
    FOR EACH ROW EXECUTE FUNCTION fn_pauta_validar();

-- Conteo cerrado: inmutable
CREATE FUNCTION fn_conteo_cerrado() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.estado = 'CERRADO' THEN
        RAISE EXCEPTION 'El conteo % está cerrado y no se puede modificar', OLD.id;
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tg_conteo_cerrado BEFORE UPDATE OR DELETE ON conteo_fisico
    FOR EACH ROW EXECUTE FUNCTION fn_conteo_cerrado();

-- Un renglón tampoco sale de un conteo cerrado: en UPDATE se revisan los 2 conteos.
-- FOR SHARE: el cierre del conteo espera a la captura en curso
CREATE FUNCTION fn_detalle_conteo_cerrado() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE')
       AND (SELECT estado FROM conteo_fisico WHERE id = OLD.conteo_id FOR SHARE) = 'CERRADO' THEN
        RAISE EXCEPTION 'El conteo % está cerrado', OLD.conteo_id;
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE')
       AND (SELECT estado FROM conteo_fisico WHERE id = NEW.conteo_id FOR SHARE) = 'CERRADO' THEN
        RAISE EXCEPTION 'El conteo % está cerrado', NEW.conteo_id;
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tg_detalle_conteo_cerrado BEFORE INSERT OR UPDATE OR DELETE ON detalle_conteo
    FOR EACH ROW EXECUTE FUNCTION fn_detalle_conteo_cerrado();
```

> Las reglas siguen validándose también en la aplicación (formularios y `services.py`), para dar mensajes claros al usuario. La base de datos es la **última barrera**, no la única.

#### Implementación en Django y verificación

- **Índices:** se declaran en `Meta.indexes` de cada modelo.
  - Índices por expresión, con `GinIndex(OpClass(Func(Lower('nombre_comercial'), function='f_unaccent'), name='gin_trgm_ops'), condition=Q(activo=True))`.
  - Índices compuestos y parciales, con `Index(fields=[...], condition=Q(...), include=[...])`.
  - El índice de fechas de movimiento, con `BrinIndex(fields=['fecha_hora'])`.
  - Django no acepta nombres de índice de más de 30 caracteres (error `models.E034`), por eso los nombres usan abreviaturas como `med` y `dest`.
- **Extensiones, función, *triggers* y `fillfactor`:** se agregan en migraciones con `RunSQL`, cada una con su `reverse_sql` para poder revertirla.
- **Búsquedas desde el ORM:** se usa una expresión anotada, `annotate(n=Func(Lower('nombre_comercial'), function='f_unaccent')).filter(n__contains=...)`. Así coincide exactamente con la expresión del índice.
- **Verificación:**
  - Se cargan datos sintéticos de un año (unos 175,000 movimientos) y se revisa con `EXPLAIN (ANALYZE, BUFFERS)` que cada consulta frecuente use su índice.
  - Un test de integración lo comprueba con `django_assert_num_queries` y el plan de ejecución de las consultas clave.
  - En producción, `pg_stat_statements` identifica consultas lentas, y `pg_stat_user_indexes` detecta índices que no se usan para eliminarlos.

### **3.4. Datos de prueba (mock) para demo y desarrollo**

| Archivo | Contenido |
|---|---|
| [`app/fixtures/mock/demo.json`](app/fixtures/mock/demo.json) | Dataset completo en JSON |
| [`app/fixtures/mock/cargar_mock.sql`](app/fixtures/mock/cargar_mock.sql) | Script que lo inserta con las funciones JSON de PostgreSQL (`jsonb_to_recordset`, `jsonb_array_elements_text`) en una sola transacción |

> ⚠️ **Datos 100 % ficticios y contraseñas públicas.** Solo para los entornos de desarrollo y demo; nunca en producción.

**Escenario:** septiembre y la primera quincena de octubre de 2026 en un hogar con 3 residentes. El consumo se registra al corte de cada mes. Las horas están en `America/Mexico_City` (UTC−06:00).

<a id="usuarios-demo"></a>**Usuarios** (el Administrador se crea aparte con `createsuperuser`):

| Usuario | Nombre | Grupo | Contraseña demo |
|---|---|---|---|
| `consulta.demo` | Laura Méndez Castro | Solo lectura | `DemoLectura2026!` |
| `operador.demo` | Jorge Salinas Pérez | Lectura y escritura | `DemoEscritura2026!` |

Las contraseñas vienen como hash **PBKDF2** con el formato de Django (`pbkdf2_sha256$1000000$...`), porque PostgreSQL no puede calcular Argon2. Django las acepta mientras `PBKDF2PasswordHasher` siga en `PASSWORD_HASHERS` después de Argon2, y en el primer inicio de sesión **las rehace automáticamente con Argon2**.

**Residentes:**

| Id | Nombre | Nacimiento | Ingreso | Pauta |
|---|---|---|---|---|
| 101 | María Guadalupe Hernández López | 1938-04-12 | 2023-02-01 | Metformina 850 mg: 1 dosis cada 12 h, con el desayuno y la cena |
| 102 | José Luis Ramírez Ortega | 1941-11-03 | 2024-06-15 | Cozaar 50 mg: 1 dosis cada 24 h, por la mañana |
| 103 | Carmen Torres Vega (sin segundo nombre) | 1935-07-22 | 2025-01-10 | Paracetamol 500 mg: 1 dosis cada 8 h **en caso necesario** (PRN) |

**Medicamentos (15) y existencias finales** (13 principios activos):

| Id | Nombre comercial | Tipo | Presentación | Concentración | Principio(s) activo(s) | Existencias |
|---|---|---|---|---|---|---|
| 1 | Metformina | Genérico | tableta | 850 mg | Metformina | María 62 |
| 2 | Losartán | Genérico | tableta | 50 mg | Losartán | Hogar 20 · José Luis 10 |
| 3 | Cozaar | Original | tableta | 50 mg | Losartán | José Luis 32 |
| 4 | Hyzaar | Original | tableta | 50 mg / 12.5 mg | Losartán + Hidroclorotiazida | — |
| 5 | Omeprazol | Genérico | cápsula | 20 mg | Omeprazol | Hogar 59 |
| 6 | Paracetamol | Genérico | tableta | 500 mg | Paracetamol | Hogar 80 · Carmen 14 |
| 7 | Tempra | Original | jarabe | 160 mg / 5 ml | Paracetamol | Hogar 0 (caducado) |
| 8 | Eutirox | Original | tableta | 100 mcg | Levotiroxina | Carmen 33 |
| 9 | Atorvastatina | Genérico | tableta | 20 mg | Atorvastatina | María 1 |
| 10 | Aspirina Protect | Original | tableta | 100 mg | Ácido acetilsalicílico | Hogar 58 |
| 11 | Donepezilo | Genérico | tableta | 10 mg | Donepezilo | José Luis 2 |
| 12 | Quetiapina | Genérico | tableta | 25 mg | Quetiapina | — |
| 13 | Ventolin | Original | inhalador | 100 mcg / dosis | Salbutamol | — |
| 14 | Exelon | Original | parche | 4.6 mg / 24 h | Rivastigmina | Carmen 3 |
| 15 | Hipromelosa | Genérico | gotas | 0.5 % | Hipromelosa | — |

**Movimientos (28):**
- **15 entradas.** Incluyen compras del hogar, entregas de familiares y una donación (`OTRO`).
- **2 transferencias:**
  - Del Hogar a Carmen, paracetamol para su pauta PRN.
  - **Préstamo** de losartán genérico del Hogar a José Luis mientras su familia trae Cozaar.
- **11 bajas:**
  - Consumo mensual.
  - Merma (blíster húmedo), caducidad (frasco de Tempra) y rotura (cápsula).
  - Una **corrección**: el 1 de octubre se capturó una entrada de 600 en lugar de 60. Se corrigió con una baja `CORRECCION` que la referencia (`corrige_a_id`) y se registró la entrada correcta. El historial conserva los tres movimientos.

**Conteos físicos (2):**

| Id | Entidad | Período | Estado | Resultado |
|---|---|---|---|---|
| 1 | María | 2026-09-01 a 2026-09-30 | `CERRADO` | Metformina cuadra (2 = 2). **Falta 1 tableta de atorvastatina** (0 contra 1) |
| 2 | Hogar | 2026-10-01 a 2026-10-15 | `EN_PROCESO` | Paracetamol y aspirina cuadran. **Falta 1 cápsula de omeprazol** (58 contra 59). Quedan por contar Losartán y Tempra |

**Cómo cargarlo** (en una base recién migrada, con los datos semilla):

```bash
docker compose cp app/fixtures/mock/. db:/tmp/mock/
docker compose exec db psql -U app_owner -d <base> -v ON_ERROR_STOP=1 -f /tmp/mock/cargar_mock.sql
```

Se carga con `app_owner` (sección 6, TK-01): el script crea una vista temporal y reajusta las secuencias, y `app_user` no tiene permiso para ninguna de las 2 cosas.

Para volver a empezar: `docker compose down -v`, `docker compose up -d`, `migrate` y cargar de nuevo.

**Validaciones del script** (si algo falla, la transacción completa se revierte):
- Exige que existan el Hogar y las semillas, y **rechaza la carga si la base ya tiene datos** de negocio.
- Las referencias del JSON (grupo, presentación, motivo, usuario, entidad) se resuelven con `LEFT JOIN`. Una referencia inexistente aborta la carga por `NOT NULL` o `CHECK`, en lugar de omitir la fila en silencio.
- **Las existencias no se escriben a mano:** se calculan sumando los movimientos y se comparan contra `existencias_esperadas` del JSON.
- Verifica que **ningún saldo sea negativo en ningún momento** de la historia (suma acumulada con función de ventana).
- Verifica que la foto `cantidad_sistema` de cada conteo sea el saldo real a la hora del conteo.
- Los conteos se insertan `EN_PROCESO` y después se cierran, porque el *trigger* impide agregar renglones a un conteo cerrado.
- Reajusta las secuencias de identidad tras insertar ids explícitos.
- Todos los `CHECK` y *triggers* de las secciones 3.1 y 3.3 siguen activos durante la carga.

<a id="guion-demo"></a>**Guion sugerido para la demo:**

| # | Acción | Qué demuestra |
|---|---|---|
| 1 | Buscar "losartan" (sin acento) | Encuentra Losartán y Cozaar por nombre y principio activo, y muestra sus existencias por Entidad. Hyzaar, que lleva losartán en su combinación, no sale aquí porque no tiene existencias; sí sale en el catálogo (`/api/v1/medicamentos?q=losartan`, con la sesión abierta) |
| 2 | Buscar "paracetamol" con "Incluir sin saldo" marcada | Aparece Tempra (jarabe) por su principio activo, aunque el nombre no coincida. Sin la casilla no aparece: su saldo es 0, y la pantalla muestra por omisión solo lo que tiene saldo |
| 3 | Entrar como `consulta.demo` e intentar registrar una baja | Solo lectura: responde `403` |
| 4 | Ver el historial de María | La entrada errónea de 600, su corrección y la entrada correcta: los movimientos son inmutables |
| 5 | Ver las existencias de José Luis | El préstamo de losartán genérico del Hogar |
| 6 | Entrar como `operador.demo`, abrir el conteo 2 del Hogar y terminarlo: contar 20 Losartán y 0 Tempra, y "Cerrar conteo" | Conteo en proceso, diferencia calculada y cierre. Capturar y cerrar piden *Lectura y escritura*: `consulta.demo` ve el conteo, pero sin campos ni botones |
| 7 | Todavía como `operador.demo`, en `/admin/` > Medicamentos, abrir Tempra, desmarcar "Activo" y guardar; después, lo mismo con "Paracetamol 500 mg" | Es la baja lógica del catálogo, no una Baja de existencias. La de Tempra (saldo 0) se permite; la de Paracetamol (saldo > 0) se rechaza en el formulario con "No se puede dar de baja: hay existencias de este medicamento." |
| 8 | Volver al conteo 2, ya cerrado, y elegir "Imprimir" | La hoja carta del conteo: lo contado, lo registrado, la diferencia de Omeprazol (−1) y las firmas "Contó" y "Dirección" (HU-05). Con el paso 6 tal cual no queda nada sin contar; si en el paso 6 se cierra sin contar Tempra, la hoja lo marca "No se realizó el conteo", con lo registrado al cerrar |
| 9 | Abrir "Reporte", elegir octubre de 2026 (abre en el mes anterior) e imprimirlo | Saldos y movimientos del mes por Entidad: el préstamo de losartán del Hogar a José Luis, y la corrección de los 600 de María, marcada "Incluye correcciones" (HU-04) |
| 10 | Con la sesión abierta, abrir `/api/v1/existencias?q=losartan` | La API de solo lectura da en JSON las mismas existencias que la pantalla; sin sesión (por ejemplo, en una ventana privada) responde `401` (HU-02) |

Las pautas de Carmen (una "en caso necesario", PRN) están en el mock, pero no se muestran: en el MVP, `Pauta` no tiene pantallas ni está en `/admin/` (HB-07); sus pantallas son de la historia de Pautas (EP-05).

**Verificación realizada:** el dataset se cargó en un contenedor `postgres:17` sobre las tablas y el DDL de las secciones 3.1 y 3.3, tal como están documentados. Resultado:
- La carga terminó sin errores: 2 usuarios, 13 principios activos, 15 medicamentos, 3 residentes, 3 pautas, 28 movimientos, 13 existencias, 2 conteos y 5 renglones de conteo.
- Las consultas de la sección 3.3 devuelven lo esperado, y los planes de ejecución usan los índices de búsqueda, de pautas, de conteos y de movimientos.
- Las reglas de integridad rechazaron:
  - Modificar un movimiento.
  - Dar de baja un medicamento con existencias.
  - Agregar un renglón a un conteo cerrado.
  - Duplicar "LOSARTAN 50 MG".
  - Una pauta traslapada.
  - Una baja sin motivo.
  - Una segunda carga del mock.

**Documentación proceso para esta seccion:** [03-modelo-datos.md](03-modelo-datos.md)

---

## 4. Especificación de la API

> Si tu backend se comunica a través de API, describe los endpoints principales (máximo 3) en formato OpenAPI. Opcionalmente puedes añadir un ejemplo de petición y de respuesta para mayor claridad

**Alcance del MVP: 3 endpoints de solo lectura.** La aplicación genera sus páginas en el servidor (sección 2), así que las 7 funcionalidades del MVP se operan desde **pantallas web**, que llaman directamente a `services.py`. En el MVP la API REST expone solo las 3 consultas de mayor valor, para integraciones y para documentar el contrato:

| Endpoint | Funcionalidad | Por qué este |
|---|---|---|
| `GET /existencias` | 5. Existencias por residente, medicamento o principio activo | Es la consulta más valiosa del sistema |
| `GET /medicamentos?q=` | 2. Búsqueda sin acentos por nombre o principio activo | Usa la búsqueda optimizada de la sección 3.3 |
| `GET /reportes/mensual` | 7. Movimientos y saldos del mes | Es la salida que pide la dirección |

**Contrato completo:** [`docs/api/openapi.yaml`](docs/api/openapi.yaml), escrito en **OpenAPI 3.2.0** con un enfoque *design-first*. Tiene 27 rutas y 34 operaciones, y cada operación declara su alcance en la extensión **`x-alcance`**:
- **`MVP`**: los 3 endpoints anteriores.
- **`V2`**: las otras 31, que quedan **diseñadas para una versión posterior** con clientes externos, por ejemplo una app móvil. Incluyen autenticación, altas, movimientos y conteos por API.

Se validó con **Redocly CLI** (`npx @redocly/cli lint docs/api/openapi.yaml`): **0 errores**. Quedan 2 advertencias intencionales, las dos en operaciones `V2`:
- Un ejemplo de petición inválido a propósito, para provocar el error `400`.
- `GET /auth/csrf` no tiene respuestas 4XX.

#### 4.1. Convenciones

| Aspecto | Decisión | Alcance |
|---|---|---|
| URL base | `https://{host}/api/v1`. La versión va en la ruta | MVP |
| Formato | JSON UTF-8, campos en `snake_case` y en español (iguales al modelo de datos) | MVP |
| Cantidades | En **dosis**, `number` con hasta 2 decimales (`multipleOf: 0.01`), por ejemplo 0.5 tableta | MVP |
| Fechas | `YYYY-MM-DD`. Fecha y hora en ISO 8601 con zona: `2026-10-01T10:00:00-06:00` | MVP |
| Paginación | `?pagina=1&por_pagina=20` (máximo 100). Respuesta `{ total, pagina, por_pagina, resultados[] }` | MVP |
| Búsqueda | `q` con un mínimo de 3 caracteres, parcial, sin mayúsculas ni acentos: usa los índices trigram de la sección 3.3 | MVP |
| Solo lectura | Los endpoints del MVP solo aceptan `GET`; cualquier otro método responde `405` | MVP |
| Peticiones estrictas | `additionalProperties: false`: un campo desconocido responde `400` con `CAMPO_DESCONOCIDO` | V2 |
| Baja lógica | Acciones explícitas (`POST .../baja`, `POST .../egreso`), no `DELETE` | V2 |
| Inmutabilidad | Los movimientos no tienen `PUT`, `PATCH` ni `DELETE` (`405`). Se corrigen con `POST /movimientos/{id}/correccion` | V2 |
| Doble envío | Cabecera `Idempotency-Key` en los `POST` de movimientos (requiere la tabla `clave_idempotencia`) | V2 |
| Respuesta de movimientos | `201` con el movimiento y los saldos resultantes de las entidades afectadas | V2 |

> **Doble envío en el MVP:** las pantallas web lo resuelven sin tabla nueva. Después de guardar se redirige (patrón *Post/Redirect/Get*) y el botón de enviar se desactiva al pulsarlo. La excepción es la captura de cada renglón del conteo (TK-07): se guarda en su lugar, sin redirigir, porque sobrescribe el renglón y un doble envío deja el mismo resultado ([ADR-0028](docs/adr/0028-captura-del-conteo-en-linea.md)).

#### 4.2. Autenticación y niveles de acceso

**MVP:** la API usa la **misma sesión de Django** que la aplicación web. El usuario inicia sesión en la pantalla de login y el navegador envía la cookie `sessionid` (30 min de inactividad). No hay endpoints de login ni tokens.
- Los 3 endpoints son de lectura, así que **cualquier usuario autenticado** puede usarlos: `Solo lectura`, `Lectura y escritura` o Administrador.
- Al ser `GET`, no requieren la cabecera CSRF.
- Sin sesión responden `401`.

**V2:** se agregan `GET /auth/csrf`, `POST /auth/login`, `POST /auth/logout` y `GET /auth/me`, y las operaciones de escritura, que exigen la cabecera `X-CSRFToken`. Cada operación declara su nivel en `x-nivel-acceso`:

| Nivel | Puede |
|---|---|
| `SOLO_LECTURA` | Todos los `GET` |
| `LECTURA_ESCRITURA` | Todo lo anterior y las operaciones de escritura |
| `ADMINISTRADOR` | Igual que lectura y escritura, y además la gestión de usuarios y la consulta de los grupos en `/admin/` |

La gestión de usuarios se hace en `/admin/` y no forma parte de la API.

#### 4.3. Endpoints

| Funcionalidad | Método y ruta | Nivel | Alcance |
|---|---|---|---|
| 2. Medicamentos | `GET /medicamentos` (filtros `q`, `principio_activo_id`, `tipo`, `presentacion_id`, `activo`) | Lectura | **MVP** |
| 5. Existencias | `GET /existencias` (filtros `entidad_id`, `medicamento_id`, `principio_activo_id`, `q`, `incluir_sin_saldo`) | Lectura | **MVP** |
| 7. Reporte mensual | `GET /reportes/mensual?anio=&mes=&entidad_id=` | Lectura | **MVP** |
| 1. Sesión | `GET /auth/csrf` · `POST /auth/login` · `POST /auth/logout` · `GET /auth/me` | Público / autenticado | V2 |
| Catálogos | `GET /presentaciones` · `GET /motivos-baja` · `GET /principios-activos` · `POST /principios-activos` | Lectura / escritura | V2 |
| 2. Medicamentos | `GET /medicamentos/{id}` · `POST /medicamentos` · `PATCH /medicamentos/{id}` · `POST /medicamentos/{id}/baja` · `POST /medicamentos/{id}/reactivacion` | Lectura / escritura | V2 |
| 3. Entidades y residentes | `GET /entidades` · `GET /residentes` · `GET /residentes/{id}` · `POST /residentes` · `PATCH /residentes/{id}` · `POST /residentes/{id}/egreso` | Lectura / escritura | V2 |
| 4. Movimientos | `GET /movimientos` · `GET /movimientos/{id}` · `POST /movimientos/entradas` · `POST /movimientos/transferencias` · `POST /movimientos/bajas` · `POST /movimientos/{id}/correccion` | Lectura / escritura | V2 |
| 6. Conteo físico | `GET /conteos` · `GET /conteos/{id}` · `POST /conteos` · `PUT /conteos/{id}/detalles/{medicamento_id}` · `DELETE /conteos/{id}/detalles/{medicamento_id}` · `POST /conteos/{id}/cierre` | Lectura / escritura | V2 |

> **Nota para la V2: al menos un principio activo.** En `POST /medicamentos` y `PATCH /medicamentos/{id}` (cuando trae `principios_activos_ids`), el esquema del campo exige lo mismo que el formulario del panel (al menos uno) y comparte su mensaje: un valor que no es *array*, incluido `null`, responde `400 VALIDACION` con `TIPO_INVALIDO`, y la lista vacía (`minItems: 1`) responde `400 VALIDACION` con `errores[] = { campo: principios_activos_ids, codigo: CAMPO_VACIO, mensaje: "Un medicamento debe tener al menos un principio activo." }`, el mismo mensaje de `exigir_principio_activo()` (`apps/catalogo/validadores.py`). Esa función protege además a cualquier código que guarde sin pasar por el esquema. Así la regla no depende del *inline* de `/admin/` (ajustes de la revisión de HB-09).

#### 4.4. Errores

Todos los errores usan **Problem Details (RFC 9457)**, con el tipo `application/problem+json`. Además del estándar llevan un `code` estable que la aplicación puede usar en sus condiciones, y `errores[]` con el detalle por campo:

```json
{
  "type": "https://hogar.example/errores/validacion",
  "title": "Datos inválidos",
  "status": 400,
  "code": "VALIDACION",
  "detail": "La petición tiene 1 error de validación.",
  "instance": "/api/v1/medicamentos",
  "errores": [
    { "campo": "q", "codigo": "LONGITUD_INVALIDA", "mensaje": "La búsqueda requiere al menos 3 caracteres." }
  ]
}
```

**Errores que pueden devolver los endpoints del MVP:**

| HTTP | `code` | Cuándo ocurre |
|---|---|---|
| 400 | `VALIDACION` | Un parámetro no es válido. `errores[].codigo`: `LONGITUD_INVALIDA` (`q` con menos de 3 caracteres), `TIPO_INVALIDO` (`entidad_id=abc`), `VALOR_FUERA_DE_RANGO` (`mes=13`, un mes del reporte que aún no comienza, `por_pagina=500`), `OPCION_INVALIDA` (`tipo=OTRO`) |
| 401 | `NO_AUTENTICADO` | No hay sesión o la sesión expiró |
| 404 | `NO_ENCONTRADO` | `entidad_id` inexistente en el reporte mensual |
| 405 | `METODO_NO_PERMITIDO` | Cualquier método distinto de `GET` |
| 500 | `ERROR_INTERNO` | Error inesperado; el detalle no expone información interna |

El contrato define además los códigos de las operaciones `V2`: `CREDENCIALES_INVALIDAS`, `SIN_PERMISO`, `CSRF_INVALIDO`, `ESTADO_INVALIDO`, `MEDICAMENTO_DUPLICADO`, `PRINCIPIO_ACTIVO_DUPLICADO`, `MEDICAMENTO_CON_EXISTENCIAS`, `MOVIMIENTO_YA_CORREGIDO`, `MOVIMIENTO_ES_CORRECCION`, `CONTEO_CERRADO`, `CONTEO_EN_PROCESO`, `IDEMPOTENCIA_CONFLICTO`, `EXISTENCIA_INSUFICIENTE`, `ENTIDAD_INACTIVA`, `MEDICAMENTO_INACTIVO`, `MISMA_ENTIDAD`, `MOTIVO_RESERVADO`, `REFERENCIA_INVALIDA`, `CONTEO_SIN_RENGLONES` y `DEMASIADOS_INTENTOS`. El criterio es `409` cuando la operación choca con el estado del recurso y `422` cuando viola una regla de negocio.

En el MVP, esas mismas reglas de negocio las valida `services.py` y las pantallas web las muestran como mensajes en el formulario.

#### 4.5. Endpoints principales (MVP)

**1. `GET /existencias`: consultar existencias por residente, medicamento o principio activo**

```yaml
/existencias:
  get:
    tags: [Existencias]
    operationId: listarExistencias
    summary: Consultar existencias
    description: Filtros combinables. Por defecto solo devuelve saldos mayores a 0.
    x-alcance: MVP
    x-nivel-acceso: SOLO_LECTURA
    parameters:
      - { name: entidad_id,          in: query, description: Residente o el Hogar, schema: { type: integer, format: int64, minimum: 1 } }
      - { name: medicamento_id,      in: query, schema: { type: integer, format: int64, minimum: 1 } }
      - { name: principio_activo_id, in: query, schema: { type: integer, format: int64, minimum: 1 } }
      - { name: q,                   in: query, schema: { type: string, minLength: 3, maxLength: 100 } }
      - { name: incluir_sin_saldo,   in: query, schema: { type: boolean, default: false } }
      - $ref: '#/components/parameters/Pagina'
      - $ref: '#/components/parameters/PorPagina'
    responses:
      '200':
        description: Página de existencias, ordenada por entidad (Hogar primero) y nombre comercial.
        content:
          application/json:
            schema: { $ref: '#/components/schemas/PaginaExistencias' }   # entidad, medicamento, saldo, actualizado_en
      '400': { $ref: '#/components/responses/Validacion' }
      '401': { $ref: '#/components/responses/NoAutenticado' }
```

```http
GET /api/v1/existencias?principio_activo_id=2
Cookie: sessionid=<sesión>
```

```json
200 OK
{
  "total": 3, "pagina": 1, "por_pagina": 20,
  "resultados": [
    { "entidad": { "id": 1, "tipo": "HOGAR", "nombre": "Hogar Gerontológico Demo", "activa": true },
      "medicamento": { "id": 2, "nombre_comercial": "Losartán", "presentacion": "tableta", "concentracion": "50 mg" },
      "saldo": 20, "actualizado_en": "2026-10-02T09:00:00-06:00" },
    { "entidad": { "id": 102, "tipo": "RESIDENTE", "nombre": "José Luis Ramírez Ortega", "activa": true },
      "medicamento": { "id": 3, "nombre_comercial": "Cozaar", "presentacion": "tableta", "concentracion": "50 mg" },
      "saldo": 32, "actualizado_en": "2026-10-03T11:00:00-06:00" },
    { "entidad": { "id": 102, "tipo": "RESIDENTE", "nombre": "José Luis Ramírez Ortega", "activa": true },
      "medicamento": { "id": 2, "nombre_comercial": "Losartán", "presentacion": "tableta", "concentracion": "50 mg" },
      "saldo": 10, "actualizado_en": "2026-10-02T09:00:00-06:00" }
  ]
}
```

**2. `GET /medicamentos`: buscar medicamentos por nombre o principio activo, sin acentos**

```yaml
/medicamentos:
  get:
    tags: [Medicamentos]
    operationId: listarMedicamentos
    summary: Buscar medicamentos
    description: q busca en el nombre comercial o en cualquiera de sus principios activos, sin mayúsculas ni acentos.
    x-alcance: MVP
    x-nivel-acceso: SOLO_LECTURA
    parameters:
      - { name: q,                   in: query, schema: { type: string, minLength: 3, maxLength: 100 } }
      - { name: principio_activo_id, in: query, schema: { type: integer, format: int64, minimum: 1 } }
      - { name: tipo,                in: query, schema: { type: string, enum: [GENERICO, ORIGINAL] } }
      - { name: presentacion_id,     in: query, schema: { type: integer, format: int64, minimum: 1 } }
      - { name: activo,              in: query, schema: { type: boolean, default: true } }
      - { name: orden,               in: query, schema: { type: string, enum: [nombre_comercial, -nombre_comercial, creado_en, -creado_en], default: nombre_comercial } }
      - $ref: '#/components/parameters/Pagina'
      - $ref: '#/components/parameters/PorPagina'
    responses:
      '200':
        description: Página de medicamentos con su presentación y principios activos.
        content:
          application/json:
            schema: { $ref: '#/components/schemas/PaginaMedicamentos' }
      '400': { $ref: '#/components/responses/Validacion' }
      '401': { $ref: '#/components/responses/NoAutenticado' }
```

```http
GET /api/v1/medicamentos?q=paracetamol
Cookie: sessionid=<sesión>
```

```json
200 OK
{
  "total": 2, "pagina": 1, "por_pagina": 20,
  "resultados": [
    { "id": 6, "nombre_comercial": "Paracetamol", "tipo": "GENERICO",
      "presentacion": { "id": 1, "nombre": "tableta" }, "concentracion": "500 mg",
      "principios_activos": [ { "id": 5, "nombre": "Paracetamol" } ],
      "activo": true, "creado_en": "2026-09-01T08:00:00-06:00", "actualizado_en": "2026-09-01T08:00:00-06:00" },
    { "id": 7, "nombre_comercial": "Tempra", "tipo": "ORIGINAL",
      "presentacion": { "id": 3, "nombre": "jarabe" }, "concentracion": "160 mg / 5 ml",
      "principios_activos": [ { "id": 5, "nombre": "Paracetamol" } ],
      "activo": true, "creado_en": "2026-09-01T08:00:00-06:00", "actualizado_en": "2026-09-01T08:00:00-06:00" }
  ]
}
```

Tempra aparece aunque su nombre no coincida, porque su principio activo es paracetamol.

**3. `GET /reportes/mensual`: movimientos y saldos de un mes**

```yaml
/reportes/mensual:
  get:
    tags: [Reportes]
    operationId: obtenerReporteMensual
    summary: Movimientos y saldos de un mes
    description: Se calcula al momento a partir de movimiento; un mes en curso muestra el saldo a la fecha, y un mes que aún no comienza responde 400.
    x-alcance: MVP
    x-nivel-acceso: SOLO_LECTURA
    parameters:
      - { name: anio,       in: query, required: true, schema: { type: integer, minimum: 2020, maximum: 2100 } }
      - { name: mes,        in: query, required: true, schema: { type: integer, minimum: 1, maximum: 12 } }
      - { name: entidad_id, in: query, description: Si se omite incluye todas las entidades, schema: { type: integer, format: int64, minimum: 1 } }
    responses:
      '200':
        description: Por entidad y medicamento, saldo_inicial, entradas, transferencias, bajas (total y por motivo), saldo_final, incluye_correcciones y correcciones_posteriores.
        content:
          application/json:
            schema: { $ref: '#/components/schemas/ReporteMensual' }
      '400': { $ref: '#/components/responses/Validacion' }
      '401': { $ref: '#/components/responses/NoAutenticado' }
      '404': { $ref: '#/components/responses/NoEncontrado' }
```

```http
GET /api/v1/reportes/mensual?anio=2026&mes=10&entidad_id=101
Cookie: sessionid=<sesión>
```

```json
200 OK
{
  "anio": 2026, "mes": 10, "desde": "2026-10-01", "hasta": "2026-10-31",
  "generado_en": "2026-10-19T09:00:00-06:00",
  "entidades": [
    { "entidad": { "id": 101, "tipo": "RESIDENTE", "nombre": "María Guadalupe Hernández López", "activa": true },
      "medicamentos": [
        { "medicamento": { "id": 9, "nombre_comercial": "Atorvastatina", "presentacion": "tableta", "concentracion": "20 mg" },
          "saldo_inicial": 1, "entradas": 0, "transferencias_recibidas": 0, "transferencias_enviadas": 0,
          "bajas": 0, "bajas_por_motivo": {}, "saldo_final": 1,
          "incluye_correcciones": false, "correcciones_posteriores": false },
        { "medicamento": { "id": 1, "nombre_comercial": "Metformina", "presentacion": "tableta", "concentracion": "850 mg" },
          "saldo_inicial": 2, "entradas": 660, "transferencias_recibidas": 0, "transferencias_enviadas": 0,
          "bajas": 600, "bajas_por_motivo": { "CORRECCION": 600 }, "saldo_final": 62,
          "incluye_correcciones": true, "correcciones_posteriores": false }
      ] }
  ]
}
```

Las sumas del mes (entradas, transferencias, bajas y cada motivo) usan el esquema `TotalDelMes`, sin máximo, porque la suma puede pasar del máximo de un Movimiento. Los 2 saldos usan `Saldo`.

El reporte de octubre de María muestra la corrección: 660 de entradas (600 capturadas por error y 60 correctas) y 600 de baja `CORRECCION`. El saldo final cuadra: 2 + 660 − 600 = 62.

`incluye_correcciones` es `true` si algún movimiento del renglón en el mes es una corrección (`corrige_a_id`). Cubre las 3 formas de corregir (sección 3.2): la baja `CORRECCION` de una entrada, la entrada que corrige una baja y la transferencia inversa, que marca los renglones de las 2 entidades. Sin ese campo, las 2 últimas no se distinguirían de una entrada o una transferencia normales.

`correcciones_posteriores` es `true` si algún movimiento del renglón en el mes tiene una corrección registrada después del fin del mes, es decir, desde las 00:00 del día 1 del mes siguiente en la hora del hogar (`America/Mexico_City`), no en UTC. Las cifras todavía lo incluyen sin corregir, y la corrección aparece en el reporte de su propio mes. Depende de cuándo se genera el reporte (`generado_en`). En un mes en curso siempre es `false`: el reporte no busca correcciones posteriores, porque el mes no ha terminado. Un renglón puede llevar los 2 campos en `true`, por ejemplo Metformina de María en octubre si en noviembre se corrige su entrada correcta de 60 (movimiento 24). El ejemplo `carmenSeptiembreCorregidoDespues` de `openapi.yaml` muestra `correcciones_posteriores` en `true` (con `incluye_correcciones` en `false`): el reporte de septiembre de Carmen, generado el 10 de noviembre después de corregir esa mañana su baja de 27 Eutirox del 30 de septiembre.

#### 4.6. Casos de prueba de la API del MVP (sobre el dataset mock)

Con el mock de la sección 3.4 recién cargado. La sesión es la de `operador.demo` salvo que se indique otra cosa.

| # | Petición | Esperado |
|---|---|---|
| 1 | `GET /existencias` sin sesión | `401 NO_AUTENTICADO` |
| 2 | Con la sesión de `consulta.demo` (solo lectura): `GET /existencias` | `200`: el nivel de solo lectura puede consultar la API |
| 3 | `GET /existencias?principio_activo_id=2` | `200`, `total: 3`: Hogar Losartán 20, José Luis Cozaar 32, José Luis Losartán 10 |
| 4 | `GET /existencias?entidad_id=103` | `200`: Eutirox 33, Exelon 3, Paracetamol 14 |
| 5 | `GET /existencias?entidad_id=1&incluir_sin_saldo=true` | `200`, `total: 5`, incluye Tempra con saldo 0 |
| 6 | `GET /existencias?q=lo` | `400 VALIDACION`, `errores[0].codigo: LONGITUD_INVALIDA` |
| 7 | `GET /medicamentos?q=losartan` | `200`, `total: 3`: Cozaar, Hyzaar y Losartán |
| 8 | `GET /medicamentos?q=paracetamol` | `200`, `total: 2`: Paracetamol y Tempra (por principio activo) |
| 9 | `GET /medicamentos?q=ACIDO` | `200`: Aspirina Protect, por "Ácido acetilsalicílico" (sin mayúsculas ni acentos) |
| 10 | `GET /medicamentos?tipo=ORIGINAL` | `200`, `total: 7` |
| 11 | `GET /medicamentos?por_pagina=500` | `400 VALIDACION`, `VALOR_FUERA_DE_RANGO` |
| 12 | `GET /reportes/mensual?anio=2026&mes=9&entidad_id=101` | Metformina 0 + 60 − 58 = 2; Atorvastatina 0 + 30 − 29 = 1; los 2, `incluye_correcciones` y `correcciones_posteriores` en `false` |
| 13 | `GET /reportes/mensual?anio=2026&mes=10&entidad_id=101` | Metformina 2 + 660 − 600 = 62, `bajas_por_motivo: { CORRECCION: 600 }`, `incluye_correcciones: true` y `correcciones_posteriores: false`; Atorvastatina, los 2 en `false` |
| 14 | `GET /reportes/mensual?anio=2026&mes=13` | `400 VALIDACION`, `VALOR_FUERA_DE_RANGO` |
| 15 | `GET /reportes/mensual?anio=2026&mes=9&entidad_id=999` | `404 NO_ENCONTRADO` |
| 16 | `POST /existencias` | `405 METODO_NO_PERMITIDO` |
| 17 | `GET /reportes/mensual?anio=2100&mes=1` | `400 VALIDACION`, `VALOR_FUERA_DE_RANGO`: el mes aún no comienza |

Las reglas de escritura (saldo insuficiente, duplicados, conteo cerrado, corrección, permisos de solo lectura) se prueban en el MVP desde los tests de `services.py` y de las pantallas web (sección 2.6). Los casos de la API `V2` están en los ejemplos de `openapi.yaml`.

#### 4.7. Implementación

- **MVP:** 3 vistas de Django REST Framework de solo lectura, con `SessionAuthentication` y el permiso `IsAuthenticated`. Las 2 primeras son `ListAPIView`; `/reportes/mensual` es `APIView`, porque no se pagina. Las consultas son las de la sección 3.3 y reusan los mismos índices.
- **Un `EXCEPTION_HANDLER` propio** traduce las excepciones a Problem Details: `ValidationError` → `400 VALIDACION`, `NotAuthenticated` → `401`, `NotFound` → `404`, `MethodNotAllowed` → `405`.
- **Tests de contrato:** las pruebas de `pytest` validan cada respuesta de los 3 endpoints contra los esquemas de `openapi.yaml` con un validador de JSON Schema 2020-12 (`jsonschema`). Los 17 casos de la tabla anterior son la base de esos tests. TK-05 agrega `jsonschema` a `requirements-dev.txt` y un *helper* compartido en `pruebas.py` que carga `openapi.yaml`, resuelve sus `$ref` y valida la respuesta contra el esquema de la operación y el código HTTP. El *job* `contrato` del CI ejecuta además el lint de Redocly en cada PR.
- **V2:** las operaciones marcadas `V2` se implementan sobre la misma capa `services.py`. Las vistas de la API serán delgadas y aplicarán las mismas reglas que las pantallas web.
- **Herramientas y OpenAPI 3.2:** drf-spectacular genera un esquema 3.0/3.1 para la documentación interactiva (Swagger UI en `/api/v1/docs/`). El archivo 3.2 es el contrato de diseño y la fuente de verdad. Si alguna herramienta todavía no soporta 3.2, el contrato se baja a 3.1 cambiando `dataValue` por `value` y quitando el campo `summary` de los tags. **Fuera del MVP:** la documentación interactiva es TK-13. Con la CSP del proyecto, Swagger UI tiene que servirse desde `static/` (`drf-spectacular-sidecar`) y sin JavaScript ni estilos en línea ([`pendientes.md`](docs/tickets/pendientes.md)). Mientras tanto, el contrato se lee en `openapi.yaml`.

**Documentación proceso para esta seccion:** [04-api.md](04-api.md)

---

## 5. Historias de Usuario

> Documenta 3 de las historias de usuario principales utilizadas durante el desarrollo, teniendo en cuenta las buenas prácticas de producto al respecto.

**Criterio de selección.** De las 8 funcionalidades de la sección 1.2 se eligieron las 3 que resuelven el problema central del hogar: no saber con certeza **cuánto medicamento hay, de quién es y si coincide con lo que hay en el anaquel**. Cada historia entrega valor por sí sola y en este orden:

| # | Historia | Valor inmediato | Prioridad | Puntos |
|---|---|---|---|---|
| HU-01 | Registrar movimientos de inventario | Desde el primer día queda registrado quién trajo cada medicamento, a quién pertenece y en qué se usó | Must | 10 |
| HU-02 | Consultar existencias | Responder en segundos "¿cuánto le queda a este residente?" desde la computadora o el celular | Must | 6 |
| HU-03 | Conteo físico contra lo registrado | Detectar faltantes y mermas en cada corte, con evidencia por medicamento | Must | 10 |

**Historias que completan EP-04** (también se documentan abajo, después de las 3 principales):

| # | Historia | Valor inmediato | Prioridad | Puntos |
|---|---|---|---|---|
| HU-04 | Reporte mensual para la dirección, en pantalla e imprimible | El corte del mes, firmado, explica en qué se fue cada dosis: consumo, merma, caducidad o rotura | *Should* | 6 |
| HU-05 | Imprimir un conteo cerrado | Lo que se encontró en el anaquel queda archivado en papel, firmado por quien contó | *Could* | 3 |

**Habilitadores** (necesarios, pero sin valor por sí solos, así que no se cuentan como historias principales): inicio de sesión con los 2 niveles de acceso, catálogo de medicamentos y alta de residentes. En el MVP se operan desde el panel `/admin/` de Django (ver más abajo).

**Orden del backlog:** primero las 3 historias *Must*; después HU-04 (*Should*), que se calcula sobre los movimientos de HU-01, y al final HU-05 (*Could*), que reutiliza la hoja de estilos de impresión de HU-04. Si el tiempo no alcanza, HU-05 es lo primero que pasa a la siguiente iteración, y después HU-04 ("Riesgo del plan", más abajo). Las pautas (funcionalidad 4) son informativas y no bloquean el inventario (*Could*).

#### Épicas

Las épicas agrupan el trabajo por objetivo de negocio. Cada una reúne funcionalidades de la sección 1.2, sus historias o habilitadores y los tickets que las implementan (sección 6). Así se ve qué avance de valor representa cada ticket y cuándo está completo un frente de trabajo.

| Épica | Funcionalidades (1.2) | Historias y habilitadores | Tickets | Puntos | Prioridad | Semanas |
|---|---|---|---|---|---|---|
| **EP-01** · Configuración base: catálogo, entidades y usuarios | 1, 2 y 7 | Habilitadores en `/admin/` | HB-01 a HB-06 y HB-08 a HB-10 | 26 | Must (habilitadora) | 1–2 (HB-10: 6) |
| **EP-02** · Registro de movimientos de inventario | 3 y 8 | HU-01 | TK-01, TK-02 y TK-04 | 15 | Must | 3–4 |
| **EP-03** · Consulta y filtrado de existencias | 5 (y 1 y 3) | HU-02 | TK-03, TK-05 y TK-10 | 6 | Must | 4–5 |
| **EP-04** · Conteos físicos y reportes para la dirección | 6 | HU-03, HU-04 y HU-05 | TK-06, TK-07, TK-08, TK-09 y TK-11 | 19 | Must (HU-03), *Should* (HU-04), *Could* (HU-05) | 5–6 |
| **EP-05** · Pautas de los residentes | 4 | Pantallas de pautas (historia por definir) | HB-07 (solo el esquema) | 2, más las pantallas sin estimar | *Could* (el esquema es Must: lo usa el mock) | 2 |
| **Total** | | | | **68** | | |

**EP-01 · Configuración base: catálogo, entidades y usuarios**
- **Objetivo:** dejar listos y mantenibles los elementos estructurales del sistema: medicamentos, residentes, el Hogar y el control de acceso. No entrega valor por sí sola, pero todas las demás épicas dependen de ella.
- **Incluye:**
  - **Catálogo de medicamentos:** alta, cambio y baja lógica de nombre comercial, principio activo, tipo (genérico u original), presentación y concentración.
  - **Entidades:** alta y cambio de residentes y de su estado (activo, egresado o fallecido). El Hogar es una entidad fija que crean las migraciones.
  - **Usuarios y niveles de acceso globales:** el Administrador da de alta a los usuarios y les asigna el grupo *Solo lectura* o *Lectura y escritura* desde el panel `/admin/`.
  - **Base técnica** que lo hace posible: contenedores, conexión con los 2 usuarios de base de datos y HTTPS (HB-01 a HB-04).
  - **Puesta en producción:** el despliegue en el servidor del hogar, los respaldos cifrados con su prueba de restauración y la demo en una máquina local (HB-10, semana 6).
- **Tickets:** HB-01 a HB-04 (base técnica, 10 puntos), HB-05 y HB-06 (modelos de catálogo y entidades, 6), HB-08 y HB-09 (login, grupos y panel, 5) y HB-10 (despliegue, 5).
- **Se da por terminada cuando** el Administrador crea un usuario de cada grupo por HTTPS, y uno de *Lectura y escritura* da de alta medicamentos y residentes en `/admin/` sin poder borrar nada. Su última parte, HB-10, termina cuando el sistema corre en el servidor del hogar y el ensayo de restauración del respaldo cuadra.

**EP-02 · Registro de movimientos de inventario**
- **Objetivo:** registrar las operaciones diarias que cambian las existencias de cada entidad, con trazabilidad de quién, cuándo y por qué.
- **Incluye:** HU-01, con las entradas (quién entregó y el origen), las transferencias entre entidades, las bajas por motivo (consumo, caducidad, merma, rotura, devolución a la familia, defunción o egreso) y la corrección de un movimiento con su movimiento inverso.
- **Tickets:** TK-01 (esquema de existencias, movimientos y conteos; también es la base de EP-03 y EP-04), TK-02 (servicio de movimientos) y TK-04 (formularios e historial).
- **Se da por terminada cuando** se cumplen los criterios de aceptación de HU-01 y la vista de conciliación queda vacía después de cualquier secuencia de movimientos.

**EP-03 · Consulta y filtrado de existencias**
- **Objetivo:** responder en segundos cuánto medicamento le queda a cada residente y al Hogar, desde la computadora o el celular.
- **Incluye:** HU-02, con los filtros combinados por residente, nombre comercial o principio activo y la búsqueda sin mayúsculas ni acentos que usa los índices trigram, en pantalla y en `GET /api/v1/existencias`, más la búsqueda del catálogo en `GET /api/v1/medicamentos` (funcionalidad 1).
- **Tickets:** TK-03 (pantalla con HTMX), TK-05 (`GET /api/v1/existencias`) y TK-10 (`GET /api/v1/medicamentos`).
- **Se da por terminada cuando** se cumplen los criterios de aceptación de HU-02 y la prueba de integración de la sección 6 pasa en CI.

**EP-04 · Conteos físicos y reportes para la dirección**
- **Objetivo:** controlar periódicamente que lo registrado coincida con lo que hay en el anaquel, y entregar a la dirección un corte confiable, en pantalla o impreso.
- **Incluye:**
  - **HU-03:** conteo físico a demanda por entidad y período, que compara lo físico contra lo registrado y resalta las diferencias. Cada diferencia se resuelve con un movimiento de EP-02.
  - **HU-04:** reporte mensual de movimientos y existencias, en pantalla e imprimible, sobre el endpoint `GET /reportes/mensual` de la sección 4.5. La versión para imprimir es la misma página HTML con una hoja de estilos de impresión, y su detalle (encabezado, leyenda de confidencialidad y firmas) está en la historia.
  - **HU-05:** el conteo cerrado impreso, con la misma hoja de estilos, como evidencia firmada de lo que se encontró en el anaquel.
- **Tickets:** TK-06 (servicio de conteos) y TK-07 (pantallas del conteo) para HU-03; TK-08 (cálculo del reporte y su endpoint) y TK-09 (pantalla e impresión) para HU-04; TK-11 (conteo impreso) para HU-05.
- **Se da por terminada cuando** se cumplen los criterios de aceptación de HU-03 y HU-04. HU-05 entra si alcanza el tiempo. Si el reporte no entra en el MVP, la épica cierra con HU-03 y HU-04 pasa a la siguiente iteración, con HU-05, que depende de ella (sección 5, "Riesgo del plan").

**EP-05 · Pautas de los residentes**
- **Objetivo:** registrar, de forma informativa, la dosis, la frecuencia, las indicaciones y la vigencia de cada medicamento por residente. No mueve existencias ni registra la administración por turno.
- **Incluye:** el esquema de la tabla `pauta` con sus reglas (sin vigencias traslapadas, solo residentes y medicamentos activos) y, más adelante, sus pantallas.
- **Tickets:** HB-07 (esquema). Las pantallas son *Could*: su historia y sus tickets se definirán si hay tiempo después de EP-04.
- **Pendientes de HB-07 para la historia de pautas.** Las 2 revisiones adversariales de HB-07 dejaron ajustes que no afectan al mock ni a TK-01 y se resuelven junto con las pantallas. El detalle, con su origen, está en la [guía de HB-07](docs/tickets/HB-07-pautas.md) (final de la sección 5):
  - decidir si se quedan los índices que Django crea sobre `medicamento_id` y `registrado_por_id`, que no usa ninguna consulta de la sección 3.3;
  - decidir si `tg_pauta_validar` cubre también `UPDATE`, para que no se reabra la pauta de un residente egresado, o si lo impide el servicio de pautas;
  - `Pauta.__str__` sin consultas extra en los listados y con "(en caso necesario)" en las pautas PRN;
  - `Pauta.clean()` sin `TypeError` ante fechas sin convertir, y un formulario que incluya las 2 fechas;
  - acotar el requisito de mensajes de la spec de pautas a `full_clean()` y los formularios, y agrupar los escenarios de privilegios de `app_user`;
  - tests del formulario y del borde `fecha_fin = fecha_inicio`, que es válido (rango de un día).
- **Se da por terminada cuando** existan la historia y las pantallas de pautas. En el MVP solo se entrega el esquema.

#### Habilitadores en el panel `/admin/` de Django

**Qué es.** Django incluye un panel de administración (`django.contrib.admin`) que se publica en la ruta `/admin/`. Al registrar un modelo en el `admin.py` de su app, Django genera las pantallas para listar, buscar, filtrar, dar de alta y editar ese modelo, sin programar vistas, formularios ni plantillas. El panel usa la misma autenticación, los mismos grupos y los mismos permisos que el resto de la aplicación. En este proyecto ya se usaba para la gestión de usuarios (secciones 2.2 y 4.2).

**Por qué se usa por ahora en lugar de pantallas propias.** El catálogo de medicamentos y los residentes se capturan al arrancar y después cambian poco. Hacerles pantallas propias costaría cerca de una semana de las 6, y ese tiempo rinde más en HU-01, HU-02 y HU-03, que son las que dan valor diario. Las pantallas propias, con Bootstrap y HTMX como el resto de la aplicación, quedan para la V2.

| Habilitador | Qué se hace en `/admin/` | Quién |
|---|---|---|
| Usuarios y niveles de acceso | Alta de usuarios, asignación del grupo y desactivación | Administrador |
| Catálogo de medicamentos | Alta, cambio y baja lógica de medicamentos, principios activos y presentaciones | *Lectura y escritura* (edita) y *Solo lectura* (consulta) |
| Residentes | Alta, cambio de datos y cambio de estado (activo, egresado, fallecido) | *Lectura y escritura* (edita) y *Solo lectura* (consulta) |

El Hogar es una entidad fija que crean las migraciones, así que no se da de alta.

Se implementan en los tickets de habilitación HB-08 (login, grupos y usuarios) y HB-09 (catálogo y residentes), sobre los modelos de HB-05 a HB-07 (sección 6).

**Ventajas para un desarrollo rápido:**
- **Poco código:** cada modelo se configura en unas 20–30 líneas de `admin.py` (columnas, búsqueda, filtros y campos editables). Toda la configuración del panel (HB-09) cabe en horas, no en días.
- **Validaciones incluidas:** los formularios del panel aplican las validaciones del modelo y las restricciones declaradas en `Meta.constraints` (por ejemplo, rechazan un segundo "Losartán 50 mg tableta") y muestran el error junto al campo.
- **Permisos ya resueltos:** el panel respeta los permisos de Django por grupo (`view`, `add`, `change`), validados en el servidor.
- **Búsqueda, filtros y paginación** incluidos sin código.
- **Historial de cambios:** el panel registra quién creó o modificó cada registro y cuándo (`LogEntry`).
- **Mantenido por Django:** es parte de Django 5.2 LTS, así que recibe correcciones de seguridad sin trabajo extra.
- **Desechable sin costo:** cuando lleguen las pantallas propias, se quitan los modelos del panel y nada más cambia, porque las reglas viven en los modelos, en la base de datos y en `services.py`.

**Controles que se configuran para que el panel respete las reglas del proyecto:**
- **Sin borrado:** se desactiva la acción "Eliminar" (`has_delete_permission = False`). La baja es lógica: se cambia `activo` o `estado`.
- **Movimientos, existencias y conteos no se registran en el panel.** Solo se operan desde las pantallas de HU-01 y HU-03, así nadie puede editar un saldo ni un movimiento a mano.
- **Principios activos en línea:** en el formulario del medicamento se agregan sus principios activos en la misma pantalla (*inline* de la tabla puente).
- **Acceso de los grupos:** los usuarios de los 2 grupos tienen `is_staff = True` para entrar al panel. Solo el Administrador ve las secciones de usuarios y grupos.
- **Reglas que viven en *triggers*:** el formulario las valida antes de guardar, para que el usuario vea un mensaje y no un error `500`. Por ejemplo, el formulario de `MedicamentoAdmin` rechaza desmarcar `activo` si el medicamento tiene existencias ("No se puede dar de baja: hay existencias de este medicamento."); el *trigger* `tg_medicamento_baja` queda como última barrera.

**Limitaciones aceptadas para el MVP:** la interfaz es genérica (no tiene el estilo de la aplicación) y es menos cómoda en el celular. Como estas operaciones se hacen pocas veces y desde la computadora, no afecta el uso diario.

**Plan de 6 semanas** (1 desarrollador, sprints de 1 semana; fecha de entrega: 7 de diciembre de 2026):

| Semana | Entrega | Puntos |
|---|---|---|
| 1 | **HB-01 a HB-04**: contenedores `db`, `web` y `nginx`, conexión con los 2 usuarios de base de datos y modelo de usuario (sección 6) | 10 |
| 2 | **HB-05 a HB-09**: catálogo, residentes y pautas (sección 3: D2, D3 y D6), login, grupos y habilitadores en `/admin/` | 13 |
| 3 | **TK-01**: esquema de existencias, movimientos y conteos (sección 6) | 5 |
| 3–4 | **HU-01** (servicios, pantallas y tests de concurrencia) | 10 |
| 4–5 | **HU-02** (pantalla con filtros HTMX, `GET /existencias` y `GET /medicamentos`) | 6 |
| 5–6 | **HU-03** (servicio del conteo, captura, diferencias y cierre) | 10 |
| 6 | **HB-10**: despliegue en el servidor del hogar, respaldos y demo local; pruebas de extremo a extremo. La parte A va antes del backlog, la B después de lo *Must* y la C al final | 5 |
| 6 | **HU-04** (*Should*): reporte mensual en pantalla e imprimible, mientras corre la primera noche del cron en el servidor | 6 |
| 6 | **HU-05** (*Could*): conteo cerrado impreso, si alcanza | 3 |

**Riesgo del plan:** con la habilitación detallada en tickets, el MVP suma 68 puntos (sección 6), unos 11 por semana, y las semanas 1 y 2 quedan por encima de ese ritmo. El margen está en la semana 6, que también lleva HB-10 (5 puntos). Si algo se retrasa, primero pasa a la siguiente iteración HU-05 (*Could*, 3 puntos) y después HU-04 (*Should*, 6). Las 3 historias *Must* y el despliegue no se recortan. HB-10 queda en la ruta crítica de esa última semana: su parte A (scripts y ensayo) estaba prevista en cuanto TK-01 estuviera en `main`; no se adelantó, y se hizo el 30 de noviembre, antes de TK-07 (sección 6, "Orden de ejecución", paso 5). La parte B necesita una noche de cron para su último criterio.

**Avance al 5 de diciembre de 2026:**
- **Terminado:** 20 tickets (HB-01 a HB-09 y TK-01 a TK-11), con 63 puntos. HU-02, HU-04 y HU-05 están completas, y con HU-05 también EP-04.
- **Pendiente:** 1 ticket con 5 puntos: HB-10, con las partes A y C hechas y la B ensayada en una máquina virtual. Falta la parte B en el servidor real.
- **Ritmo:** del 1 al 3 de diciembre se terminaron 5 tickets, TK-07, TK-05, TK-10, TK-08 y TK-09, con 14 puntos: casi 5 por día. La entrega es el 7 de diciembre. El 4 de diciembre se cerró TK-11 (3 puntos; eran 2 antes de escribir su guía), y el 5 quedó lista la demo (HB-10, parte C). Solo falta la parte B en el servidor real, que no depende del ritmo.
- **Margen:** HU-05, lo primero que salía si no alcanzaba, ya entró. HB-10 necesita el servidor del hogar y una noche de cron, que no dependen del ritmo.
- **Orden para lo que falta** (detalle en la sección 6, "Orden de ejecución", paso 5):
  1. HB-10, parte A: hecha el 30 de noviembre, con el *job* `respaldos` en verde. El ticket se cierra con las partes B y C.
  2. TK-07: cerrado el 1 de diciembre (cierra HU-03).
  3. TK-05 y TK-10: cerrados el 2 de diciembre (completan HU-02).
  4. HB-10, parte B, en el servidor del hogar. Ensayada en una máquina virtual el 3 de diciembre, con el cron de la noche comprobado el 4: falta hacerla en el servidor real.
  5. TK-08: cerrado el 3 de diciembre. No esperó a la parte B, porque el servidor no está listo. TK-09: cerrado el mismo día (completa HU-04).
  6. TK-11 (HU-05): cerrado el 4 de diciembre (completa HU-05 y EP-04).
  7. HB-10, parte C: la demo, hecha el 5 de diciembre en una WSL con su propio Docker Engine, con el guion de la sección 3.4 ensayado y actualizado.

**ROI desde el primer día:** el hogar carga sus existencias actuales como entradas (HU-01) y desde ese momento puede consultarlas (HU-02). El primer conteo (HU-03) ya compara el anaquel contra un registro confiable, en lugar de contra una libreta.

---

**Historia de Usuario 1**

**HU-01 · Registrar entradas, transferencias y bajas de medicamentos por entidad**

> **Como** usuario de *Lectura y escritura*,
> **quiero** registrar cada entrada, transferencia y baja de un medicamento indicando a qué entidad (residente u Hogar) pertenece,
> **para** saber en todo momento cuánto medicamento tiene cada residente y el Hogar, quién lo entregó y por qué salió.

| Campo | Valor |
|---|---|
| Épica | EP-02 · Registro de movimientos de inventario |
| Prioridad | Must (1 de 3) |
| Estimación | 10 puntos (TK-02 y TK-04) |
| Funcionalidades | 3 (existencias por entidad) y 8 (trazabilidad mínima) de la sección 1.2 |
| Depende de | Habilitadores de EP-01: login, catálogo de medicamentos, residentes |
| Módulo | `inventario` (`services.py`: `registrar_entrada`, `transferir`, `dar_de_baja`, `corregir`; formularios, historial y corrección de TK-04) |

**Reglas de negocio**
- Las cantidades están en **dosis** y admiten 2 decimales (0.5 tableta).
- **Entrada:** destino obligatorio, origen (`FAMILIAR`, `HOGAR`, `OTRO`) y nombre de quien entregó.
- **Transferencia:** origen y destino distintos. Sirve para préstamos y para reasignar sobrantes tras un egreso o defunción.
- **Baja:** motivo obligatorio del catálogo (consumo, caducidad, merma, rotura, devolución a la familia, defunción, egreso).
- Ningún saldo puede quedar negativo. El movimiento y el cambio de saldo se guardan en la misma transacción.
- Los movimientos **no se editan ni se borran**. Un error se corrige una sola vez con el movimiento inverso, que referencia al original.
- Las entradas y transferencias solo pueden ir a entidades activas y con medicamentos activos. Un residente egresado o fallecido sí puede ceder o dar de baja sus sobrantes. Las correcciones quedan exentas.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Entrada entregada por un familiar
  Dado que inicié sesión como "operador.demo"
  Y que Carmen Torres Vega tiene 33 dosis de Eutirox 100 mcg
  Cuando registro una entrada de 30 dosis de Eutirox para Carmen, origen "FAMILIAR", entregado por "Rosa Torres"
  Entonces el saldo de Eutirox de Carmen es 63
  Y el movimiento guarda mi usuario, la fecha y hora, y "Rosa Torres" como quien entregó

Escenario: Transferencia del Hogar a un residente
  Dado que el Hogar tiene 80 dosis de Paracetamol 500 mg y Carmen tiene 14
  Cuando transfiero 10 dosis de Paracetamol del Hogar a Carmen
  Entonces el saldo del Hogar es 70 y el de Carmen es 24
  Y se registra un solo movimiento de tipo TRANSFERENCIA

Escenario: Baja mayor que la existencia
  Dado que María Guadalupe Hernández López tiene 1 dosis de Atorvastatina 20 mg
  Cuando intento dar de baja 5 dosis por consumo
  Entonces veo el mensaje "Existencia insuficiente: hay 1 dosis disponible"
  Y no se crea el movimiento y el saldo sigue en 1

Escenario: Baja sin motivo
  Cuando intento registrar una baja sin seleccionar motivo
  Entonces el formulario marca el campo "Motivo" como obligatorio y no se guarda nada

Escenario: Transferencia a la misma entidad
  Cuando intento transferir del Hogar al Hogar
  Entonces veo el mensaje "El origen y el destino deben ser distintos"

Escenario: Corrección de una captura errónea
  Dado que el 1 de octubre se registró por error una entrada de 600 dosis de Metformina para María
  Cuando elijo "Corregir" sobre ese movimiento
  Entonces se crea una baja de 600 dosis con motivo CORRECCION que referencia la entrada original
  Y el historial de María muestra los dos movimientos
  Y la opción "Corregir" ya no aparece en ninguno de los dos

Escenario: Usuario de solo lectura
  Dado que inicié sesión como "consulta.demo"
  Entonces no veo los botones para registrar movimientos
  Y si envío directamente un POST a /inventario/bajas/ recibo 403 y no se crea el movimiento

Escenario: Doble clic al guardar
  Cuando pulso "Guardar" dos veces seguidas en una entrada
  Entonces solo se registra un movimiento
```

**Requisitos no funcionales:** dos bajas simultáneas que juntas superan la existencia aplican solo una (`select_for_update`). Formularios usables en el celular.

**Definición de terminado:** tests unitarios de `services.py` para cada regla, test de concurrencia, test de permisos (`403`), cobertura ≥ 80 % en servicios, consulta de conciliación saldo = suma de movimientos en verde, y revisión en pantalla de celular.

---

**Historia de Usuario 2**

**HU-02 · Consultar existencias por residente, medicamento o principio activo**

> **Como** usuario del hogar (*Solo lectura* o *Lectura y escritura*),
> **quiero** consultar las existencias filtrando por residente, por nombre comercial o por principio activo, sin preocuparme por mayúsculas ni acentos,
> **para** saber al instante cuánto medicamento le queda a cada residente y al Hogar, y decidir si hay que pedir más a la familia o prestar del Hogar.

| Campo | Valor |
|---|---|
| Épica | EP-03 · Consulta y filtrado de existencias |
| Prioridad | Must (2 de 3) |
| Estimación | 6 puntos (TK-03, TK-05 y TK-10) |
| Funcionalidades | 3 (existencias), 5 (filtros combinados) y 1 (búsqueda en el catálogo) de la sección 1.2 |
| Depende de | HU-01 (sin movimientos no hay saldos) |
| Módulo | `inventario` (pantalla con filtros HTMX) y `api` (`GET /existencias`, `GET /medicamentos`, sección 4.5) |

**Reglas de negocio**
- Los filtros se combinan: residente u Hogar, medicamento, principio activo y texto libre.
- El texto libre requiere al menos 3 caracteres y busca en el nombre comercial **y** en los principios activos, sin mayúsculas ni acentos.
- Por defecto solo se muestran saldos mayores a 0. La opción "Incluir sin saldo" muestra también los agotados.
- Orden: el Hogar primero, después los residentes, y dentro de cada uno por nombre comercial.
- Cada renglón muestra entidad, medicamento (nombre, presentación y concentración), saldo en dosis y fecha del último movimiento.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Buscar sin acentos encuentra por nombre y por principio activo
  Dado que inicié sesión como "consulta.demo"
  Cuando busco "losartan"
  Entonces veo 3 renglones: Hogar · Losartán 20, José Luis · Cozaar 32 y José Luis · Losartán 10
  Y Hyzaar no aparece porque no tiene existencias

Escenario: Existencias de un residente
  Cuando filtro por la residente Carmen Torres Vega
  Entonces veo Eutirox 33, Exelon 3 y Paracetamol 14

Escenario: Medicamento con otro nombre comercial
  Cuando busco "paracetamol" y marco "Incluir sin saldo"
  Entonces veo Paracetamol del Hogar 80, Paracetamol de Carmen 14 y Tempra del Hogar 0
  Y Tempra aparece aunque su nombre no coincida, porque su principio activo es paracetamol

Escenario: Búsqueda demasiado corta
  Cuando busco "lo"
  Entonces veo el mensaje "Escribe al menos 3 caracteres" y la lista no cambia

Escenario: Sin resultados
  Cuando busco "ibuprofeno"
  Entonces veo "No hay existencias que coincidan con la búsqueda"

Escenario: La API devuelve lo mismo que la pantalla
  Cuando consulto GET /api/v1/existencias?principio_activo_id=2 con una sesión válida
  Entonces recibo 200 con total 3 y los mismos saldos que la pantalla
  Y sin sesión recibo 401
```

**Requisitos no funcionales:** el resultado se actualiza al escribir, sin recargar la página (HTMX), y responde en menos de 1 segundo con los volúmenes de la sección 3.3 gracias a los índices trigram. La tabla se lee en el celular sin desplazamiento horizontal.

**Definición de terminado:** tests de las consultas con el mock (casos 1 a 6 de la sección 4.6; los casos 7 a 11 son de `GET /medicamentos`, hechos en TK-10), test de contrato de `GET /existencias` contra `openapi.yaml`, plan de ejecución que usa los índices de la sección 3.3, y revisión en pantalla de celular.

---

**Historia de Usuario 3**

**HU-03 · Conteo físico de una entidad comparado contra lo registrado**

> **Como** usuario de *Lectura y escritura* responsable del corte,
> **quiero** capturar lo que hay físicamente de cada medicamento de un residente o del Hogar y ver la diferencia contra lo registrado,
> **para** detectar faltantes o sobrantes a tiempo, aclarar su causa y entregar a la dirección un corte confiable.

| Campo | Valor |
|---|---|
| Épica | EP-04 · Conteos físicos y reportes para la dirección |
| Prioridad | Must (3 de 3) |
| Estimación | 10 puntos (TK-06 y TK-07) |
| Funcionalidades | 6 (inventario físico a demanda, existencia contra registrado) de la sección 1.2 |
| Depende de | HU-01 y HU-02 |
| Módulo | `conteos` (`services.py`: `iniciar_conteo`, `capturar_renglon`, `cerrar_conteo`; `selectors.py`: `renglones_del_conteo`, `listar_conteos`, de TK-06; pantallas de TK-07) |

**Reglas de negocio**
- Un conteo es de **una entidad** y un **período** (fecha de inicio y fin) elegidos a demanda. La fecha de fin no puede ser anterior a la de inicio.
- **Un solo conteo `EN_PROCESO` por entidad:** para iniciar otro hay que cerrar el que está abierto, así no quedan 2 fotos del mismo anaquel que se contradigan. Lo valida el servicio (`CONTEO_EN_PROCESO`), y el índice único parcial `uq_conteo_en_proceso` (sección 3.3) es la última barrera.
- Se puede contar a un residente egresado o fallecido, para cuadrar sus sobrantes antes de cederlos o darlos de baja (HU-01).
- Al iniciarlo se listan los medicamentos con existencia registrada de esa entidad, incluidos los agotados (saldo 0), para confirmar que de verdad no queda nada. También se puede agregar un medicamento que aparezca físicamente sin estar registrado.
- **Conteo a ciegas:** un renglón pendiente no muestra lo registrado. El registrado y la diferencia aparecen al capturar, para que el número contado no se acomode a lo que dice el sistema.
- La cantidad contada es 0 o mayor, en dosis con hasta 2 decimales (0.5 tableta).
- Al capturar cada renglón se guarda la **foto** del saldo registrado en ese momento. La diferencia (físico − registrado) la calcula la base de datos.
- La lista de conteos se filtra por entidad y por estado, del período más reciente al más antiguo.
- El conteo puede quedar `EN_PROCESO` y continuarse en otra sesión. Al cerrarlo queda `CERRADO`, con fecha, y ya no se modifica.
- No se puede cerrar un conteo sin renglones.
- El conteo **no ajusta existencias automáticamente**. Cada diferencia se resuelve con un movimiento de HU-01 (por ejemplo, una baja por merma), así queda la razón en el historial.

**Mecánica del conteo**

```mermaid
stateDiagram-v2
    [*] --> EN_PROCESO: Iniciar (entidad + período)
    EN_PROCESO --> EN_PROCESO: Capturar / recapturar renglón
    EN_PROCESO --> CERRADO: Cerrar (al menos 1 renglón)
    CERRADO --> [*]
    note right of CERRADO: Inmutable (trigger).<br/>Las diferencias se resuelven<br/>con movimientos de HU-01
```

1. **Iniciar.** El usuario elige la entidad (un residente o el Hogar) y el período, por ejemplo del 1 al 30 de septiembre. Se crea el conteo `EN_PROCESO` y la pantalla lista los medicamentos con existencia registrada de esa entidad, incluidos los agotados, como renglones pendientes y sin mostrar lo registrado (conteo a ciegas). Si la entidad ya tiene un conteo en proceso, no se crea otro: la pantalla ofrece abrir el que está abierto.
2. **Capturar.** Frente al anaquel, el usuario escribe cuántas dosis hay de cada medicamento. Al guardar el renglón:
   - Se toma la **foto** del saldo registrado en ese instante (`cantidad_sistema`).
   - La base de datos calcula la `diferencia` (físico − registrado).
   - La pantalla la resalta: negativa = **faltante**, positiva = **sobrante**, 0 = cuadra.
   
   Si después se corrige el número contado, se recaptura el renglón y la foto se vuelve a tomar en ese momento. Un medicamento que aparece en el anaquel sin estar registrado se agrega como renglón con registrado 0.
3. **Revisar las diferencias.** El período sirve para investigar la causa: para un renglón con diferencia, la pantalla muestra los movimientos de esa entidad y ese medicamento dentro del período (consulta c de la sección 3.3). Así se ve, por ejemplo, si faltó registrar el consumo de unos días.
4. **Resolver.** Cada diferencia se aclara con un movimiento de HU-01. El renglón tiene el botón "Registrar baja" (faltante) o "Registrar entrada" (sobrante), que abre el formulario con entidad, medicamento y cantidad ya llenados. En una baja, el usuario elige el motivo real (merma, rotura, consumo no registrado…). En una entrada por sobrante, el origen se llena como `OTRO` y "entregado por" como "Conteo físico #2". En los dos casos, la nota del movimiento indica el conteo de origen ("Diferencia del conteo #2"). Si la diferencia fue un error de captura, basta con recapturar el renglón.
5. **Cerrar.** El usuario cierra el conteo cuando terminó de contar. Queda `CERRADO` con la fecha y hora de cierre, y los *triggers* de la sección 3.3 impiden modificarlo. Cerrar no exige que todas las diferencias estén resueltas: el conteo es la evidencia de lo que se encontró, y los movimientos son la evidencia de cómo se resolvió.

**Por qué no ajusta solo:** un ajuste automático escondería la causa de la diferencia y movería saldos sin un responsable ni un motivo. Al resolverla con un movimiento:
- Queda quién lo registró, cuándo y por qué.
- El saldo sigue siendo la suma de los movimientos, de modo que la conciliación de la sección 3.2 se mantiene.
- El reporte mensual muestra las mermas con su motivo.

**Ejemplo con el mock:** en el conteo 2 del Hogar se contaron 58 cápsulas de Omeprazol contra 59 registradas (diferencia −1). El operador revisa los movimientos de octubre, no encuentra una baja que la explique y registra desde el renglón una baja de 1 dosis con motivo `MERMA`. El saldo pasa a 58. El renglón del conteo conserva su foto (59 registradas, diferencia −1) como evidencia de lo que se encontró.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Iniciar un conteo
  Dado que inicié sesión como "operador.demo"
  Cuando inicio un conteo de Carmen Torres Vega del 1 al 31 de octubre de 2026
  Entonces el conteo queda EN_PROCESO
  Y veo Eutirox, Exelon y Paracetamol como pendientes de contar, sin lo registrado

Escenario: Un segundo conteo de la misma entidad
  Dado que el conteo 2 del Hogar está EN_PROCESO
  Cuando intento iniciar otro conteo del Hogar
  Entonces veo el mensaje "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro."
  Y no se crea el conteo

Escenario: Período inválido
  Cuando intento iniciar un conteo del 31 al 1 de octubre de 2026
  Entonces veo el mensaje "La fecha de fin no puede ser anterior a la de inicio" y no se crea el conteo

Escenario: Contar a un residente egresado
  Dado que José Luis Ramírez Ortega egresó y conserva 32 dosis de Cozaar
  Cuando inicio un conteo de José Luis
  Entonces el conteo se crea y lista Cozaar, Donepezilo y Losartán como pendientes

Escenario: Continuar un conteo en proceso y ver diferencias
  Dado que inicié sesión como "operador.demo"
  Y que el conteo 2 del Hogar (1 al 15 de octubre de 2026) está EN_PROCESO
  Cuando lo abro
  Entonces veo Paracetamol y Aspirina Protect con diferencia 0
  Y Omeprazol con 58 contadas contra 59 registradas, diferencia −1, resaltada en rojo
  Y Losartán y Tempra aparecen como pendientes de contar

Escenario: Capturar un renglón que cuadra
  Cuando capturo 20 dosis de Losartán
  Entonces el renglón muestra 20 registradas y diferencia 0

Escenario: Recapturar un renglón
  Dado que en el conteo 2 Omeprazol tiene 58 contadas contra 59 registradas
  Cuando lo recapturo con 59
  Entonces el renglón muestra 59 registradas y diferencia 0
  Y la foto del saldo es la del momento de la recaptura

Escenario: Agregar un medicamento que no está registrado
  Dado un conteo de Carmen en proceso
  Cuando agrego Ventolin con 2 dosis contadas
  Entonces el renglón muestra 0 registradas y diferencia +2, resaltada como sobrante

Escenario: Cantidad contada inválida
  Cuando capturo −1 dosis de Losartán
  Entonces el campo muestra "La cantidad debe ser 0 o mayor" y el renglón no se guarda
  Y una cantidad de 0.5 dosis sí se acepta

Escenario: Cerrar el conteo
  Dado que ya capturé todos los renglones del conteo 2
  Cuando lo cierro
  Entonces el conteo queda CERRADO con la fecha y hora de cierre
  Y ya no puedo capturar ni modificar renglones
  Y las existencias del Hogar no cambian

Escenario: Resolver una diferencia
  Dado un conteo con Omeprazol −1
  Cuando elijo "Registrar baja" en ese renglón
  Entonces se abre el formulario de baja de HU-01 con el Hogar, Omeprazol y 1 dosis ya llenados
  Y al guardarlo con motivo MERMA el saldo de Omeprazol del Hogar queda en 58
  Y la nota del movimiento dice "Diferencia del conteo #2"
  Y el renglón del conteo conserva 59 registradas y diferencia −1

Escenario: Revisar los movimientos del período
  Dado un conteo con Omeprazol −1
  Cuando abro el detalle del renglón
  Entonces veo los movimientos de Omeprazol del Hogar entre el 1 y el 15 de octubre de 2026

Escenario: Consultar un conteo cerrado
  Cuando abro el conteo 1 de María (septiembre de 2026)
  Entonces veo Metformina con diferencia 0 y Atorvastatina con 0 contadas contra 1 registrada, diferencia −1
  Y no hay opciones para editarlo

Escenario: Cerrar sin renglones
  Dado un conteo nuevo sin renglones capturados
  Cuando intento cerrarlo
  Entonces veo el mensaje "Captura al menos un medicamento antes de cerrar el conteo"

Escenario: Lista de conteos
  Cuando abro la lista de conteos
  Entonces veo primero el conteo 2 del Hogar (EN_PROCESO, 1 al 15 de octubre de 2026) y después el conteo 1 de María (CERRADO, septiembre de 2026)
  Y puedo filtrarla por entidad y por estado

Escenario: Usuario de solo lectura
  Dado que inicié sesión como "consulta.demo"
  Entonces puedo ver los conteos y sus diferencias, pero no iniciar, capturar ni cerrar
```

**Requisitos no funcionales:** la captura funciona en el celular, frente al anaquel: un campo numérico por renglón que se guarda al salir del campo (HTMX), sin perder lo capturado si se interrumpe.

**Definición de terminado:** tests de la diferencia calculada (18 contra 20 = −2, sección 2.6), test del *trigger* que impide modificar un conteo cerrado, test de `CONTEO_EN_PROCESO` en el servicio y de `uq_conteo_en_proceso` en la base, test de permisos, y el paso 6 del guion de demo (sección 3.4) ejecutado de extremo a extremo con Playwright.

**Para la V2** (revisión manual de TK-07, 1 de diciembre de 2026): el conteo a ciegas se mantiene. Un modo "con referencia", opcional y elegido al iniciar el conteo, mostraría lo registrado desde el principio; queda como historia futura (`docs/tickets/pendientes.md`). Cancelar un conteo en proceso es TK-12, fuera del MVP (sección 6).

---

**Historia de Usuario 4**

**HU-04 · Reporte mensual de movimientos y existencias para la dirección, en pantalla e imprimible**

> **Como** directora o director del hogar, o el usuario que prepara el corte (*Solo lectura* o *Lectura y escritura*),
> **quiero** ver e imprimir, para un mes y una entidad (o para todas), el saldo inicial, las entradas, las transferencias, las bajas por motivo y el saldo final de cada medicamento,
> **para** tener un corte mensual confiable y firmado, que explique en qué se fue cada dosis: consumo, merma, caducidad o rotura.

| Campo | Valor |
|---|---|
| Épica | EP-04 · Conteos físicos y reportes para la dirección |
| Prioridad | *Should* |
| Estimación | 6 puntos (TK-08, 3, y TK-09, 3) |
| Funcionalidades | 6 (reporte mensual en pantalla e imprimible) de la sección 1.2 |
| Depende de | HU-01 (sin movimientos no hay reporte) y TK-05 (manejador de errores Problem Details y *helper* de los tests de contrato) |
| Módulo | `reportes` (selector `reporte_mensual` y pantalla `/reportes/mensual/`) y `api` (`GET /api/v1/reportes/mensual`, sección 4.5) |

**Reglas de negocio**
- **El período es un mes calendario** (año y mes) en la hora del hogar (`America/Mexico_City`): un movimiento de las 23:30 del 30 de septiembre cuenta en septiembre. Por omisión, la pantalla abre el mes anterior, que es el del corte.
- **Mes en curso y mes futuro.** Un mes en curso se muestra con la marca "Saldo a la fecha" y la fecha y hora de generación, y su saldo final coincide con la existencia actual de HU-02. Un mes que aún no comienza se rechaza con el mensaje "El mes aún no comienza" (`VALOR_FUERA_DE_RANGO`, sección 4.4).
- **Qué muestra cada renglón.** Por cada entidad y medicamento: saldo inicial, entradas, transferencias recibidas, transferencias enviadas, bajas (total y por motivo), saldo final y las leyendas de correcciones (regla siguiente). Siempre se cumple: saldo inicial + entradas + recibidas − enviadas − bajas = saldo final.
- **Qué entidades y en qué orden.** Sin entidad elegida, el reporte incluye todas las que tuvieron saldo o movimientos en el mes: el Hogar primero y después los residentes, en el orden de HU-02. Dentro de cada una, los medicamentos van por nombre comercial. Un medicamento con saldo 0 y sin movimientos en el mes no aparece.
- **Residentes egresados o fallecidos.** Aparecen si tuvieron saldo o movimientos, con su estado junto al nombre.
- **Correcciones.** Se muestran como están en el historial: la entrada errónea suma en entradas y su baja `CORRECCION` resta en bajas. Así el reporte cuadra con los movimientos inmutables (sección 3.2). Para que no pasen inadvertidas, cada renglón puede llevar 2 leyendas, que salen de los campos de la sección 4.5. Las 2 cuentan las 3 formas de corregir: la baja `CORRECCION` de una entrada, la entrada que corrige una baja (por ejemplo, un consumo mal capturado) y la transferencia inversa, que marca los renglones de las 2 entidades.
  - **"Incluye correcciones"** (`incluye_correcciones`): algún movimiento del renglón en el mes es una corrección. Las cifras del renglón ya incluyen la corrección.
  - **"Corregido en un mes posterior"** (`correcciones_posteriores`): algún movimiento del renglón en el mes tiene una corrección registrada después del fin del mes, es decir, desde las 00:00 del día 1 del mes siguiente en la hora del hogar. Las cifras todavía incluyen el movimiento sin corregir, y la corrección aparece en el reporte de su propio mes. Esta leyenda depende de cuándo se genera el reporte: el reporte de septiembre impreso el día del corte no la lleva, y el mismo reporte generado de nuevo después de la corrección sí; la fecha y hora de generación del encabezado distinguen las 2 hojas. En un mes en curso nunca aparece: el reporte no busca correcciones posteriores, porque el mes no ha terminado.
  - Un renglón puede llevar las 2 leyendas, y el encabezado del reporte muestra por separado cada leyenda que lleve algún renglón.
- **El motivo de una baja** se muestra con su descripción del catálogo, como en el historial: `CONSUMO` se lee "Consumo / administración". Los escenarios de abajo lo nombran por su clave.
- **Sin totales por entidad,** porque no se suman dosis de medicamentos distintos.
- **Permisos.** Lo ven e imprimen los 2 grupos, con el permiso `inventario.view_movimiento` que ya tienen (`inventario/0003_permisos_grupos`). Es de solo lectura.
- **Impresión.** Es la misma página HTML; el servidor no genera PDF ni Excel (sección 1.2):
  - Una hoja de estilos de impresión (`@media print`) quita el menú, los filtros y los botones. También usa la tabla aunque se imprima desde el celular, donde la pantalla muestra tarjetas. La hoja es tamaño carta, en vertical.
  - El botón "Imprimir" abre el diálogo de impresión del navegador desde un archivo de `static/`, sin JavaScript en línea ([ADR-0029](docs/adr/0029-boton-imprimir-con-javascript-propio.md)). Ese diálogo también permite guardar el reporte como PDF.
  - Cada hoja lleva el encabezado y la leyenda "Documento confidencial: contiene datos personales y de salud (LFPDPPP)". El encabezado tiene el nombre del Hogar, el mes y el año, la entidad (o "Todas las entidades"), la fecha y hora de generación y el nombre del usuario que lo generó.
  - Los encabezados de la tabla se repiten en cada hoja, y ningún renglón se parte entre 2 hojas.
  - Al final van los espacios para las firmas de quien elaboró el reporte y de la dirección.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Reporte de septiembre de una residente
  Dado que inicié sesión como "consulta.demo"
  Cuando abro el reporte de septiembre de 2026 de María Guadalupe Hernández López
  Entonces veo Atorvastatina 0 + 30 − 29 = 1 y Metformina 0 + 60 − 58 = 2
  Y sus bajas aparecen con el motivo CONSUMO

Escenario: La corrección se ve en el reporte
  Cuando abro el reporte de octubre de 2026 de María
  Entonces Metformina muestra saldo inicial 2, entradas 660, bajas 600 por CORRECCION y saldo final 62
  Y el renglón de Metformina y el encabezado indican "Incluye correcciones"
  Y el renglón de Atorvastatina no lleva ninguna leyenda de correcciones

Escenario: Una baja corregida también se marca
  Dado que hoy es 15 de noviembre de 2026
  Y que el 10 de noviembre se registró una baja de 5 Eutirox de Carmen Torres Vega por CONSUMO y se corrigió ese mismo día
  Cuando abro el reporte de noviembre de 2026 de Carmen
  Entonces Eutirox muestra saldo inicial 33, entradas 5, bajas 5 por CONSUMO y saldo final 33
  Y el renglón de Eutirox indica "Incluye correcciones"

Escenario: Un movimiento corregido en un mes posterior
  Dado que hoy es 15 de noviembre de 2026
  Y que la entrada de 30 Eutirox de Carmen del 3 de octubre se corrigió el 10 de noviembre
  Cuando abro el reporte de octubre de 2026 de Carmen
  Entonces Eutirox muestra saldo inicial 3, entradas 30 y saldo final 33, como antes de la corrección
  Y el renglón de Eutirox y el encabezado indican "Corregido en un mes posterior", y no "Incluye correcciones"
  Y en el reporte de noviembre de 2026, Eutirox muestra 33 − 30 por CORRECCION = 3 e indica "Incluye correcciones"

Escenario: Todas las entidades, con las pérdidas del mes
  Cuando abro el reporte de septiembre de 2026 sin elegir entidad
  Entonces el Hogar aparece primero, y después María, José Luis y Carmen
  Y en el Hogar veo Aspirina Protect con 2 de baja por MERMA, y Tempra 0 + 24 − 24 = 0 por CADUCIDAD
  Y Paracetamol del Hogar muestra 20 transferencias enviadas, y el de Carmen, 20 recibidas

Escenario: Transferencia y rotura de octubre
  Cuando abro el reporte de octubre de 2026 sin elegir entidad
  Entonces Losartán del Hogar muestra 30 − 10 enviadas = 20, y el de José Luis, 0 + 10 recibidas = 10
  Y Omeprazol del Hogar muestra 60 − 1 por ROTURA = 59
  Y Tempra no aparece, porque tiene saldo 0 y ningún movimiento en octubre

Escenario: Mes en curso
  Dado que hoy es 19 de octubre de 2026
  Cuando abro el reporte de octubre de 2026
  Entonces veo la marca "Saldo a la fecha" con la fecha y hora de generación

Escenario: Mes que aún no comienza
  Dado que hoy es 19 de octubre de 2026
  Cuando pido el reporte de noviembre de 2026
  Entonces veo el mensaje "El mes aún no comienza" y no se calcula el reporte

Escenario: Imprimir el reporte
  Cuando abro el reporte de septiembre de 2026 y pulso "Imprimir"
  Entonces se abre el diálogo de impresión del navegador
  Y la hoja impresa no muestra el menú, los filtros ni los botones
  Y muestra el encabezado con el Hogar, septiembre de 2026, "Todas las entidades", la fecha de generación y mi nombre
  Y cada hoja lleva la leyenda de documento confidencial, y la última, los espacios para las firmas

Escenario: Imprimir desde el celular
  Dado que abro el reporte en una pantalla de 390 px, donde se ve en tarjetas
  Cuando lo imprimo
  Entonces la hoja impresa usa la tabla

Escenario: Sin sesión
  Cuando abro /reportes/mensual/ sin haber iniciado sesión
  Entonces me lleva al login y, al entrar, vuelvo al reporte

Escenario: La API devuelve lo mismo que la pantalla
  Cuando consulto GET /api/v1/reportes/mensual?anio=2026&mes=9&entidad_id=101 con una sesión válida
  Entonces recibo 200 con los mismos números que la pantalla
  Y con entidad_id=999 recibo 404, y sin sesión, 401
```

**Requisitos no funcionales:** responde en menos de 1 segundo con un año de datos (175,000 movimientos, sección 3.3), porque la consulta usa `brin_movimiento_fecha` para el período y busca las correcciones posteriores por índice, sin recorrer `movimiento` completo. El saldo se calcula hacia atrás, desde la Existencia de hoy: un mes viejo lee los Movimientos desde entonces. En el celular se lee sin desplazamiento horizontal (tarjetas), y la hoja impresa cabe en carta vertical sin cortar columnas.

**Definición de terminado:**
- Tests del selector con el mock: septiembre y octubre, con todas las entidades y por entidad, el invariante del saldo en cada renglón, y el saldo final del mes en curso (`hoy` del 19 de octubre de 2026) igual a `existencia.saldo`.
- El selector recibe la fecha de hoy como argumento opcional (`hoy`; por omisión, la fecha actual en `America/Mexico_City`), y sus tests la fijan. `hoy` solo decide qué mes está en curso y cuál aún no comienza: `generado_en` es siempre la fecha y hora reales, y en el mes de `hoy` el selector no busca correcciones posteriores (`correcciones_posteriores` en `false`), aunque el historial de un test tenga movimientos con fecha posterior. "Mes en curso", "Mes que aún no comienza" y los escenarios del 15 de noviembre se prueban en el selector con `hoy=`. En los tests de vista, el mes en curso es el real y el mes futuro es el del caso 17 (año 2100).
- `fecha_hora` la asigna PostgreSQL (`db_default=Now()`) y los servicios no la reciben, así que los tests del selector arman el historial con fecha como lo hace `cargar_mock.sql`: con `ejecutar_sql(..., rol="app_owner")`, insertan los movimientos con `fecha_hora` explícita y dejan la existencia al día, para que `v_conciliacion_existencia` siga vacía. Vale porque el selector solo lee: ADR-0011 limita lo que escribe la aplicación, no los datos de prueba. Casos:
  - Una entrada, una baja y una transferencia corregidas en el mismo mes: `incluye_correcciones` en los renglones afectados (en la transferencia, en los de las 2 entidades).
  - Las mismas 3, corregidas en el mes siguiente: `correcciones_posteriores` en el mes del original (en la transferencia, en las 2 entidades) e `incluye_correcciones` en el de la corrección. Y una corregida 2 meses después.
  - Un renglón con las 2 leyendas: Metformina de María en octubre (movimientos 22 y 23), con el movimiento 24 corregido en noviembre.
  - La frontera: una corrección del último día del mes a las 23:30 en la hora del hogar no es posterior, y una del día 1 a las 00:00 sí. En UTC, la de las 23:30 del 31 de octubre ya cae el 1 de noviembre a las 05:30: por eso la comparación se hace en la hora del hogar.
- Test de la frontera del mes en `America/Mexico_City`.
- Los casos 12 a 15 y 17 de la sección 4.6 como tests de contrato contra `openapi.yaml`.
- Tests `lento` con un año de datos (175,200 Movimientos) en tablas de un esquema aparte, sin `enable_seqscan = off`: el reporte responde en menos de 1 segundo, también el del mes más viejo; el mes anterior usa `brin_movimiento_fecha`, y la búsqueda de las correcciones posteriores no recorre `movimiento` completo (el planificador puede elegir `uq_movimiento_corrige` o `brin_movimiento_fecha`). Con el mock no bastaría: PostgreSQL prefiere leer la tabla completa.
- Tests de vista: permisos de los 2 grupos, sin sesión, y mes inválido y futuro.
- Un e2e con Playwright en modo impresión (`emulate_media(media="print")`) y otro que genera el PDF y lee cada hoja.
- Revisión en la pantalla del celular y de una hoja impresa.

---

**Historia de Usuario 5**

**HU-05 · Imprimir un conteo cerrado**

> **Como** usuario responsable del corte (*Solo lectura* o *Lectura y escritura*),
> **quiero** imprimir un conteo cerrado con sus diferencias,
> **para** archivarlo firmado como evidencia de lo que se encontró en el anaquel, junto al reporte mensual.

| Campo | Valor |
|---|---|
| Épica | EP-04 · Conteos físicos y reportes para la dirección |
| Prioridad | *Could* |
| Estimación | 3 puntos (TK-11) |
| Funcionalidades | 6 (inventario físico) de la sección 1.2 |
| Depende de | HU-03 (pantalla del conteo, TK-07) y HU-04 (hoja de estilos de impresión, TK-09) |
| Módulo | `conteos` (plantilla del detalle del conteo) |

**Reglas de negocio**
- **Sin pantalla nueva.** Usa la hoja de estilos de impresión y el botón "Imprimir" de HU-04 sobre la pantalla del detalle del conteo de HU-03.
- **Solo se imprime un conteo cerrado.** El botón aparece solo en un conteo `CERRADO`. Si se imprime un conteo `EN_PROCESO` desde el navegador, la hoja lleva solo el aviso "Este conteo no está cerrado: no se puede imprimir.", sin encabezado, renglones, cantidades ni firmas. (Decisión del 3 de diciembre de 2026; antes se imprimía con la marca "Borrador".)
- **Lo que nadie contó se dice.** Un Medicamento de la Entidad que quedó sin contar al cerrar sale en la hoja y en la pantalla con "No se realizó el conteo" y con lo registrado al cerrar, nunca como si no existiera. (Misma decisión.)
- **Ninguna cantidad de un conteo cerrado se oculta:** la hoja puede usarse como evidencia legal.
- **Encabezado:** el nombre del Hogar, el número del conteo, la entidad, el período, la fecha y hora de cierre y el usuario que hizo el conteo, con la nota del conteo.
- **Renglones:** medicamento, registrado (la foto; en lo que nadie contó, lo calculado al cerrar), contado y diferencia. La diferencia también se escribe con palabras ("Faltante", "Sobrante" o "Cuadra"), porque en una impresión en blanco y negro el color no se ve.
- **Igual que en HU-04,** la leyenda de documento confidencial en cada hoja y, al final, los espacios para las firmas de quien contó y de la dirección.

**Criterios de aceptación** (sobre el dataset mock de la sección 3.4)

```gherkin
Escenario: Imprimir un conteo cerrado
  Dado que inicié sesión como "consulta.demo"
  Cuando abro el conteo 1 de María (septiembre de 2026) y pulso "Imprimir"
  Entonces la hoja impresa muestra Metformina con 2 registradas, 2 contadas y "Cuadra"
  Y Atorvastatina con 1 registrada, 0 contadas y −1 "Faltante"
  Y el encabezado con el conteo #1, María Guadalupe Hernández López, del 1 al 30 de septiembre de 2026, cerrado el 30 de septiembre de 2026 a las 21:30
  Y la nota "Corte mensual de María. Falta 1 tableta de atorvastatina; se informó a la familia."
  Y los espacios para las firmas de quien contó y de la dirección

Escenario: Lo que nadie contó se dice
  Dado que el conteo 2 del Hogar se cerró sin contar Losartán ni Tempra
  Cuando lo imprimo
  Entonces Losartán sale con 20 registradas y Tempra con 0, los 2 con "No se realizó el conteo"
  Y la pantalla del conteo cerrado dice lo mismo
  Y si después entra al Hogar un Medicamento nuevo, no sale en ese conteo

Escenario: Un conteo en proceso no se imprime
  Cuando abro el conteo 2 del Hogar, que está EN_PROCESO
  Entonces no veo el botón "Imprimir"
  Y si lo imprimo desde el navegador, la hoja solo dice "Este conteo no está cerrado: no se puede imprimir."
  Y no lleva encabezado, renglones, cantidades ni firmas
```

**Requisitos no funcionales:** la hoja impresa cabe en carta vertical sin cortar columnas, aunque se imprima desde el celular.

**Definición de terminado:** tests de vista (el botón solo en los conteos cerrados, el aviso de los que siguen en proceso y "No se realizó el conteo"), e2e con Playwright en modo impresión sobre el conteo 1 del mock y sobre el 2, en proceso (el aviso) y cerrado (lo que nadie contó), y la revisión de una hoja impresa en blanco y negro.

**Documentación proceso para esta seccion:** [05-historias-usuario.md](05-historias-usuario.md)

---

## 6. Tickets de Trabajo

> Documenta 3 de los tickets de trabajo principales del desarrollo, uno de backend, uno de frontend, y uno de bases de datos. Da todo el detalle requerido para desarrollar la tarea de inicio a fin teniendo en cuenta las buenas prácticas al respecto. 

Los 3 tickets forman el camino crítico del MVP: el esquema que guarda los saldos, la lógica que los mueve y la pantalla que los muestra. Cada uno se desarrolla en su propia rama y se integra con un *pull request* (sección 7). TK-04, el primero del backlog, se documenta abajo con el mismo detalle (Ticket 4): es la primera pantalla que escribe. TK-06, el servicio del conteo físico, también (Ticket 6): es el backend de HU-03, la última historia *Must*. TK-07, las pantallas del conteo que cierran HU-03, también se documenta (Ticket 7). TK-05, la API de existencias, también (Ticket 5): es la primera de las 3 consultas de la API y deja la base que reutilizan TK-10 y TK-08. TK-10, la API de medicamentos, también (Ticket 10): cierra HU-02. TK-08, el reporte mensual por API, también (Ticket 8): da las cifras que mostrará TK-09. TK-09, la pantalla del reporte y su hoja impresa, también (Ticket 9): cierra HU-04. TK-11, el conteo cerrado impreso, también (Ticket 11): cierra HU-05 y la épica EP-04. Los demás se detallan justo antes de empezarlos.

Cada ticket tiene además una **guía paso a paso** en [`docs/tickets/`](docs/tickets/), pensada para que un desarrollador junior lo implemente sin bloqueos: tareas en orden, archivos a crear, código de referencia, tests con ejemplos, criterios de calidad, comandos de verificación con su resultado esperado y una tabla de problemas frecuentes.

Antes de los 3, 9 **tickets de habilitación** (HB-01 a HB-09, semanas 1 y 2) dejan listos los contenedores, la conexión con los 2 usuarios de base de datos, los modelos de catálogo, residentes y pautas, el login y los habilitadores del panel `/admin/` (sección 5). Al final, un décimo (HB-10, semana 6) lleva el sistema al servidor del hogar con sus respaldos y prepara la demo en una máquina local. Tienen el mismo formato y su propia guía, y su detalle está al final de esta sección.

| Ticket | Tipo | Historia | Puntos | Depende de | Bloquea a |
|---|---|---|---|---|---|
| TK-01 | Base de datos | Base de HU-01, HU-02 y HU-03 | 5 | HB-03 y HB-05 a HB-08 (usuarios de BD, catálogo, residentes, pautas y grupos) | TK-02, TK-03, TK-06 |
| TK-02 | Backend | HU-01 | 5 | TK-01 | TK-04, TK-06 |
| TK-03 | Frontend | HU-02 | 3 | TK-01 (y TK-02 para tener saldos reales) | TK-05 |

**Estimación:** escala Fibonacci (1, 2, 3, 5, 8), relativa a la complejidad, al riesgo y al esfuerzo. TK-01 y los tickets de habilitación son trabajo de base que las estimaciones de las historias no incluían, así que el MVP suma **68 puntos**: 35 de las historias (HU-01 a HU-05), 5 de TK-01 y 28 de habilitación.

**Backlog del MVP** (tickets restantes, se detallan al planear su sprint):

| Ticket | Tipo | Historia | Puntos | Depende de | Alcance |
|---|---|---|---|---|---|
| TK-04 | Frontend | HU-01 | 5 | TK-02, TK-03 | Formularios de entrada, transferencia y baja; historial de movimientos por entidad con el botón "Corregir"; patrón *Post/Redirect/Get* y doble envío bloqueado con HTMX; acciones en cada renglón de Existencias; mixins comunes. **Ficha completa abajo (Ticket 4) y [guía](docs/tickets/TK-04-formularios-movimientos.md)** |
| TK-05 | Backend (API) | HU-02 | 2 | TK-03 | `GET /api/v1/existencias` con DRF sobre el selector de TK-03: app `api`, sesión de Django con `401`, solo `GET` (`405` antes de autenticar), paginación `pagina`/`por_pagina`, manejador de errores Problem Details y tests de contrato contra `openapi.yaml` con el *helper* de `pruebas.py` (punto de integración 20). **Ficha completa abajo (Ticket 5) y [guía](docs/tickets/TK-05-api-existencias.md)** |
| TK-06 | Backend | HU-03 | 5 | TK-01, TK-02 | Servicio de conteos: iniciar, capturar con foto del saldo, recapturar y cerrar, con sus excepciones (`CONTEO_CERRADO`, `CONTEO_SIN_RENGLONES`, `CONTEO_EN_PROCESO`) y el bloqueo de la fila del conteo; selectores de los renglones (a ciegas) y de la lista; migraciones de los permisos de los grupos y de `uq_conteo_en_proceso` (un solo conteo en proceso por entidad, sección 3.3). **Ficha completa abajo (Ticket 6) y [guía](docs/tickets/TK-06-servicio-conteos.md)** |
| TK-07 | Frontend | HU-03 | 5 | TK-04, TK-06 | Pantallas del conteo: lista por entidad y estado, iniciar, captura a ciegas en el celular que guarda al salir del campo, diferencias resaltadas con color y palabra, movimientos del período (`historial_movimientos` con `desde` y `hasta`), "Registrar baja/entrada" desde el renglón y cierre con confirmación; foco en el error general y CSRF real en los `POST` (pendientes de TK-04). En 2 partes, cada una con su revisión. **Ficha completa abajo (Ticket 7) y [guía](docs/tickets/TK-07-pantallas-conteo.md)** |
| TK-08 | Backend (API) | HU-04 | 3 | TK-02, TK-05, TK-07, TK-10 | App `reportes`: selector `reporte_mensual` (mes en `America/Mexico_City`, sobre `brin_movimiento_fecha`, con el saldo calculado hacia atrás desde la Existencia de hoy) y `GET /api/v1/reportes/mensual`, con el rechazo del mes que aún no comienza, `incluye_correcciones` y `correcciones_posteriores` con las 3 formas de corregir, en el mismo mes y en uno posterior (historial con fecha insertado como en `cargar_mock.sql`, y `hoy` como argumento), tests de contrato (casos 12 a 15 y 17 de la sección 4.6) y `EXPLAIN` con un año de datos (`brin_movimiento_fecha`, sin recorrer `movimiento` completo). **Ficha completa abajo (Ticket 8) y [guía](docs/tickets/TK-08-reporte-mensual.md)** |
| TK-09 | Frontend | HU-04 | 3 | TK-08 | Pantalla `/reportes/mensual/` con filtros HTMX (mes anterior por omisión), las leyendas "Incluye correcciones" y "Corregido en un mes posterior" en el renglón y el encabezado, y versión para imprimir: hoja de estilos de impresión, botón "Imprimir" desde `static/`, encabezado, leyenda de confidencialidad y firmas; el PDF se lee con pypdf en los e2e. **Ficha completa abajo (Ticket 9) y [guía](docs/tickets/TK-09-pantalla-reporte.md)** |
| TK-10 | Backend (API) | HU-02 | 1 | TK-05 | `GET /api/v1/medicamentos` (búsqueda sin acentos del catálogo, sección 4.5) con tests de contrato (casos 7 a 11 de la sección 4.6). La búsqueda por texto pasa de `inventario` a `catalogo` (punto de integración 21), con tests que cuidan que siga usando sus índices. **Ficha completa abajo (Ticket 10) y [guía](docs/tickets/TK-10-api-medicamentos.md)** |
| TK-11 | Frontend + backend (un selector) | HU-05 | 3 | TK-07, TK-09 | Conteo cerrado impreso: botón "Imprimir" solo en los conteos cerrados, un aviso en lugar de la hoja en los que siguen en proceso, "No se realizó el conteo" en lo que nadie contó, con lo registrado al cerrar calculado con los Movimientos, también en la pantalla (cambia el punto 12), diferencia escrita con palabras y firmas de quien contó y de la dirección. La pantalla usa una cuadrícula, así que necesita una tabla solo para imprimir (punto 14). **Ficha completa abajo (Ticket 11) y [guía](docs/tickets/TK-11-conteo-impreso.md)** |

**Después del MVP** (no suma a los 68 puntos ni a la tabla por historia de abajo). TK-12 se propuso en la revisión manual de TK-07 (1 de diciembre de 2026), y TK-13, al escribir la guía de TK-10 (2 de diciembre de 2026):

| Ticket | Tipo | Historia | Puntos | Depende de | Alcance |
|---|---|---|---|---|---|
| TK-12 | Backend y frontend | HU-03 | 5 (provisional) | TK-07 | Cancelar un conteo en proceso: estado lógico `CANCELADO` (nunca un borrado), con quién, cuándo y por qué; libera la Entidad para iniciar otro, no se modifica después y queda fuera del reporte y del impreso. Migración, servicio con su concurrencia, pantalla, permiso y spec. Puede incluir la hora de la última captura de cada renglón (`docs/tickets/pendientes.md`, TK-12). **Antes de implementarlo:** un ADR nuevo que supersede en parte a ADR-0015 (que fija 2 estados del conteo) y la sección 3 del readme al día; revisar `uq_conteo_en_proceso`, `tg_conteo_cerrado` y `tg_detalle_conteo_cerrado`. Sin guía todavía |
| TK-13 | Backend (API) | — (documentación de la API, sección 4.7) | 2 (provisional) | TK-05, TK-08 y TK-10 (documenta las 3 consultas) | Documentación interactiva de la API: Swagger UI en `/api/v1/docs/`, con drf-spectacular y sus archivos servidos desde `static/` (`drf-spectacular-sidecar`), sin JavaScript ni estilos en línea (CSP) y con un e2e que lo compruebe. `openapi.yaml` sigue siendo el contrato (ADR-0019). Lo ya averiguado está en `docs/tickets/pendientes.md`, TK-13. Sin guía todavía |

| Historia | Puntos | Tickets |
|---|---|---|
| HU-01 | 10 | TK-02 (5) + TK-04 (5) |
| HU-02 | 6 | TK-03 (3) + TK-05 (2) + TK-10 (1) |
| HU-03 | 10 | TK-06 (5) + TK-07 (5) |
| HU-04 | 6 | TK-08 (3) + TK-09 (3) |
| HU-05 | 3 | TK-11 (3) |
| Base | 5 | TK-01 (5) |
| Habilitación | 28 | HB-01 a HB-10 (tabla siguiente) |
| **Total** | **68** | 13 en los 3 tickets documentados abajo + 27 en el backlog (TK-04 a TK-11, que también se documentan abajo) + 28 de habilitación |

Los 3 endpoints del MVP ya entran en esta cuenta: `GET /existencias` (TK-05), `GET /medicamentos` (TK-10) y `GET /reportes/mensual` (TK-08). HU-04 (*Should*) y HU-05 (*Could*) son lo primero que se recorta si el tiempo no alcanza (sección 5, "Riesgo del plan").

**Tickets de habilitación** (semanas 1 y 2, y HB-10 en la semana 6; detalle al final de esta sección):

| Ticket | Tipo | Alcance | Puntos | Depende de | Bloquea a | Guía |
|---|---|---|---|---|---|---|
| HB-01 | Infraestructura | Servicio `db` (PostgreSQL 17), volumen `pgdata` y los 2 usuarios de BD | 2 | — | HB-02 | [HB-01](docs/tickets/HB-01-postgresql.md) |
| HB-02 | Infraestructura | Proyecto Django, `Dockerfile` y servicio `web` | 3 | HB-01 | HB-03 | [HB-02](docs/tickets/HB-02-imagen-web.md) |
| HB-03 | Infraestructura + BD | Conexión con variables `DB_*`, `web` como `app_user`, `migrate.sh`, modelo `Usuario` y privilegios | 3 | HB-02 | HB-04, HB-05 | [HB-03](docs/tickets/HB-03-conexion-bd.md) |
| HB-04 | Infraestructura | Servicio `nginx` con HTTPS local y cabeceras de seguridad | 2 | HB-03 | HB-08, TK-03 | [HB-04](docs/tickets/HB-04-nginx.md) |
| HB-05 | Base de datos | Catálogo (D2), extensiones, `f_unaccent` e índices trigram | 3 | HB-03 | HB-06 | [HB-05](docs/tickets/HB-05-catalogo.md) |
| HB-06 | Base de datos | Entidades: Hogar y residentes (D3) | 3 | HB-05 | HB-07, HB-08 | [HB-06](docs/tickets/HB-06-entidades.md) |
| HB-07 | Base de datos | Esquema de pautas (D6), sin pantallas | 2 | HB-06 | TK-01 | [HB-07](docs/tickets/HB-07-pautas.md) |
| HB-08 | Backend + frontend | Login, `base.html`, los 2 grupos, usuarios en `/admin/` y `django-axes` | 3 | HB-04, HB-06 | HB-09, TK-01, TK-03 | [HB-08](docs/tickets/HB-08-login-grupos.md) |
| HB-09 | Panel `/admin/` | Catálogo y residentes en el panel, sin borrado y con búsqueda sin acentos | 2 | HB-08 | — | [HB-09](docs/tickets/HB-09-admin-catalogo-residentes.md) |
| HB-10 | Infraestructura + operación | Despliegue en el servidor del hogar, respaldos cifrados con restauración probada y demo en una máquina local | 5 | TK-01 (y el MVP integrado, para instalar en el hogar) | — | [HB-10](docs/tickets/HB-10-despliegue-hogar.md) |

**Definición de hecho común** (aplica a todos los tickets, TK y HB, además de la propia de cada uno):
- El código pasa `ruff check` y `ruff format --check`, las plantillas pasan `djlint --check` y `djlint --lint`, y no hay `print` ni código comentado. No hay formateador de CSS ni de JS: el proyecto solo usa los de Bootstrap y HTMX, ya minificados en `static/*/vendor/`, que no se reformatean.
- CI en verde: lint, `python manage.py makemigrations --check` y `pytest` contra PostgreSQL 17 (cada *job* se activa cuando existe lo que necesita, sección 7.3).
- Cobertura ≥ 80 % en `apps/` (la exige el CI), más el umbral propio del ticket (sección 2.6).
- *Pull request* revisado y aprobado, con la descripción, cómo probarlo y el enlace al ticket. Se integra a `main` con *squash merge*.
- No hay secretos en el código ni datos personales en los logs (LFPDPPP).
- La documentación afectada del `readme.md` está actualizada.

#### Orden de ejecución

```mermaid
flowchart LR
    subgraph HAB["Semanas 1 y 2 · habilitación"]
        H1["HB-01 · db"] --> H2["HB-02 · web"] --> H3["HB-03 · conexión<br/>y usuarios de BD"]
        H3 --> H4["HB-04 · nginx"]
        H3 --> H5["HB-05 · catálogo"] --> H6["HB-06 · residentes"] --> H7["HB-07 · pautas"]
        H4 --> H8["HB-08 · login y grupos"]
        H6 --> H8
        H8 --> H9["HB-09 · /admin/"]
    end
    H7 --> T1["TK-01 · BD<br/>esquema, permisos y fixtures"]
    H8 --> T1
    T1 --> T2["TK-02 · Backend<br/>services.py"]
    T1 --> T3["TK-03 · Frontend<br/>pantalla de existencias"]
    T2 --> INT{{"Prueba de integración<br/>los 3 en main"}}
    T3 --> INT
    INT --> BL["Backlog<br/>TK-04 a TK-11"]
    BL --> H10["HB-10 · semana 6<br/>despliegue en el hogar,<br/>respaldos y demo local"]
    T1 -. "scripts y ensayo" .-> H10
```

0. **Habilitación primero, en el orden del diagrama.** Cada ticket HB se integra a `main` antes de empezar los que dependen de él. Después de HB-03, HB-04 (nginx) y la cadena HB-05 → HB-07 pueden avanzar en paralelo. HB-09 no bloquea a TK-01: puede integrarse mientras TK-01 avanza.
1. **TK-01 después de HB-07 y HB-08, y sin paralelo entre los TK.** Crea las tablas, los permisos de los grupos y los *fixtures* de prueba que usan los otros 2. Se integra a `main` antes de empezar TK-02 o TK-03.
2. **TK-02 y TK-03 pueden avanzar en paralelo.** TK-03 se desarrolla con los saldos del mock y no necesita el servicio. Con un solo desarrollador, va primero TK-02, porque está en el camino crítico de TK-04 y TK-06.
3. **Orden de integración: TK-01 → TK-02 → TK-03.** El último en integrar hace `git rebase main`, ejecuta la **prueba de integración** (más abajo) en su rama y la deja en el repositorio. Desde ahí corre en CI en cada PR.
4. **HB-10 en 3 momentos, no solo al final.** Sus scripts y el ensayo en el equipo de desarrollo (parte A de la guía) pueden hacerse desde que TK-01 está en `main`, porque usan su `Makefile` y su lectura de `.env`, así que estaban previstos primero. La instalación en el servidor del hogar (parte B) espera a lo *Must* integrado, con la prueba de integración y los e2e en verde. La demo local (parte C) usa el mock de TK-01 y va al final, para mostrar todo lo que haya entrado. La semana 6 es la última, y la parte B necesita una noche para comprobar el cron. La parte A no se adelantó como estaba previsto: va ahora, antes de TK-07 (paso 5).
5. **El backlog, primero lo *Must*, con HB-10 intercalado** (actualizado el 3 de diciembre de 2026: TK-04 a TK-10 están cerrados):
   1. **HB-10, parte A.** Estaba prevista primero, porque no depende de ningún ticket pendiente, y no se adelantó. Se hizo el 30 de noviembre, antes de TK-07: si se quedaba para el final, la parte B no podía empezar. El *job* `respaldos` ya está en verde en el PR.
   2. **TK-07 (HU-03), cerrado el 1 de diciembre.** Cierra la cadena más larga, TK-04 → TK-06 → TK-07 (HU-01 y HU-03). Usa los formularios prellenados, los *mixins* y el historial de TK-04 (puntos de integración 15 a 17), y el servicio y los selectores de TK-06 (punto 12).
   3. **TK-05 → TK-10 (HU-02), cerrados el 2 de diciembre: HU-02 está completa.** Es una cadena corta, de 3 puntos, que no bloquea a nadie del camino crítico. Va después de TK-07, cuando cierren las revisiones de todas sus partes, y nunca en paralelo con él. Los 2 tickets amplían los mismos archivos de tests (`test_integracion.py`, TK-07 con el escenario 9 y TK-05 con el 10 y su párrafo del *docstring*, en ese orden, y `test_selectors.py` de `inventario`), cambian `config/urls.py` e `integracion.md`, y TK-05 reconstruye la imagen de `web` y cambia sus montajes. Con los 2 abiertos, la huella de `implementar-ticket` de uno deja de cuadrar con los tests del otro, el rojo esperado de cada guía sale mal y las 2 sesiones comparten el contenedor y la base de pruebas (guía de TK-07, sección 1.2). Mientras corre una revisión de TK-07 solo se escriben fichas y guías. La guía de TK-05 ya está escrita (Ticket 5), porque no depende del código de TK-04 ni de TK-06. Se escribió mientras se implementaba la parte A de HB-10, y ya está reconciliada con su cierre (guía, sección 0.5). La guía de TK-10 también está escrita (Ticket 10), con TK-05 ya cerrado, y su código se ejecutó antes en una copia.
   4. **HB-10, parte B,** en cuanto lo *Must* está integrado y en verde. Va antes del reporte por 2 motivos: la noche de espera del cron coincide con el desarrollo de TK-08 y TK-09, en lugar de quedar como espera muerta al final, y si el servidor da problemas (equipo, red o disco cifrado) se descubren con días de margen.
   5. **TK-08 → TK-09 (HU-04, *Should*).** TK-08 se cerró el 3 de diciembre, sin esperar a la parte B, porque el servidor del hogar no está listo. TK-09 se cerró el mismo día. Los 2 se suben al servidor con `make actualizar`, cuando esté listo.
   6. **TK-11 (HU-05, *Could*), cerrado el 4 de diciembre: HU-05 y EP-04 están completas.** Necesitaba TK-07 y TK-09, los 2 cerrados. Cambió el punto de integración 12: fue solo, sin otro ticket abierto, porque comparte `conteos/selectors.py` y sus tests, `impresion.css` y `test_integracion.py`.
   7. **HB-10, parte C, hecha el 5 de diciembre:** la demo local, con todo lo que entró. El ensayo actualizó el guion de la sección 3.4.
   8. **TK-12 (cancelar un conteo) y TK-13 (documentación interactiva de la API), fuera del MVP,** si queda tiempo después de todo lo anterior; si no, en la siguiente iteración. La V2 tiene además pendiente el modo de conteo "con referencia" (`pendientes.md`).

   Un ticket se implementa solo cuando el anterior cerró sus revisiones, para que el diff que revisa el subagente adversarial no mezcle 2 tickets en el PR. Su ficha y su guía sí se pueden escribir antes, en un commit aparte de solo documentación.

   Las partes B y C dependen de que el servidor del hogar y la máquina de la demo estén disponibles, y eso no lo resuelve el ritmo de los tickets. Si el servidor no está listo al terminar TK-07, se sigue con TK-08 y TK-09 sin esperarlo, y la parte B se hace en cuanto lo esté.

**Archivos que tocan varios tickets** (reglas para evitar conflictos):

| Archivo | TK-01 | TK-02 | TK-03 | Regla |
|---|---|---|---|---|
| `app/conftest.py`, `app/pruebas.py` | Agrega los *fixtures* y `saldo` | Solo los usa | Solo los usa | Los crea HB-03 (`conftest.py` vacío y `ejecutar_sql`). Después, solo TK-01 los modifica, salvo TK-05, que agrega a `pruebas.py` el *helper* de los tests de contrato (`validar_esquema`, `validar_contrato` y `validar_problema`, sección 4.7 y punto de integración 20). Un *fixture* nuevo se pide en el PR de TK-01 o en uno propio |
| `apps/inventario/migrations/` | `0001` a `0004` | — | — | TK-02 y TK-03 no crean migraciones. Si alguno la necesita, se renumera después del *rebase* |
| `config/settings/base.py` | — | `LOGGING` (con `config/registro.py`) | `django_htmx`, `LOGIN_REDIRECT_URL` | Lo crea HB-02 y lo completan HB-03 a HB-08 (`DATABASES` es de HB-03). TK-05 agrega `rest_framework`, `apps.api`, el bloque `REST_FRAMEWORK` y `LOCALE_PATHS`, para que los textos de Django no cambien con las traducciones de `rest_framework`. Cambios en bloques distintos |
| `requirements.txt` / `requirements-dev.txt` | — | — | `django-htmx` / `pytest-playwright` | Los crea HB-02 (`djlint`, `pytest`, `pytest-django`, `pytest-cov` y `ruff`); TK-05 agrega `djangorestframework` / `jsonschema` y `PyYAML`, y TK-09, `pypdf` (solo para pruebas). Una dependencia por línea, en orden alfabético |
| `docker-compose.yml`, `.env.example` | Descomenta `HOGAR_NOMBRE` en `.env.example` | — | — | Los crean HB-01 a HB-04 (y HB-06 agrega `HOGAR_NOMBRE`, comentada). Los tickets TK no los modifican, salvo TK-01 en esa línea y TK-05, que monta `./docs/api` en `web` (solo lectura) para que los tests de contrato lean `openapi.yaml`. La parte A de HB-10 cambia en `docker-compose.yml` los puertos de `nginx` (`NGINX_IP`) y el comentario de su imagen, `hb-10-registro-db-y-errores` agrega el `command` de `db` (`log_error_verbosity=terse` y `log_min_error_statement=panic`), y la parte A cambia en `.env.example` sus comentarios y las variables comentadas `RESPALDO_*` y `NGINX_IP`. El montaje de TK-05 va en el bloque de `web`, que HB-10 no toca |

Los tickets del backlog también comparten archivos. TK-07, por ejemplo, toca `app/apps/vistas.py`, `base.html`, `app.css`, `inventario/selectors.py` y las plantillas de los formularios de TK-04, y solo lee `conteos/selectors.py`, de TK-06. La sección 1.1 de [su guía](docs/tickets/TK-07-pantallas-conteo.md) tiene la tabla completa, también lo que comparte con TK-05 (`config/urls.py`, `test_integracion.py`, `test_selectors.py` de `inventario` e `integracion.md`), que por eso va después (paso 5). TK-10 y TK-08 comparten `apps/api/` y `test_integracion.py` (TK-10 agrega el escenario 11, y TK-08, el 12): TK-10 va primero, y la sección 1.1 de [su guía](docs/tickets/TK-10-api-medicamentos.md) lo detalla. La regla es la misma: cada ticket en su propio commit, y los documentos comunes (`readme.md`, `CLAUDE.md`, `pendientes.md` y los transcripts) nunca mezclados con los de otro ticket.

#### Puntos de integración

Son los contratos entre las capas. Si un ticket cambia uno, avisa en su PR a los tickets que lo consumen.

| # | Punto de integración | Lo provee | Lo consume | Contrato | Cómo se verifica |
|---|---|---|---|---|---|
| 1 | Modelos `Existencia`, `Movimiento`, `MotivoBaja` | TK-01 | TK-02, TK-03, TK-06 (lee `existencia.saldo` para la foto) | Nombres de campos de la sección 3.2; `Movimiento.Tipo` y `Movimiento.OrigenEntrada`; relaciones `existencias` y `correcciones` | Los tests de TK-02 y TK-03 importan los modelos |
| 2 | Escritura de saldos | TK-02 | TK-03, TK-04, TK-06 | Solo `services.py` escribe `existencia.saldo` (≥ 0, 2 decimales) y `actualizado_en` en cada movimiento; TK-03 solo lee, los formularios de TK-04 solo llaman al servicio, y el conteo de TK-06 solo lee el saldo (nunca lo ajusta) | `git grep` de TK-02 y prueba de integración |
| 3 | Restricciones de la base ↔ excepciones de dominio | TK-01 (y TK-06, `uq_conteo_en_proceso`) | TK-02, TK-06 | El servicio valida antes de escribir; la base es la última barrera. `uq_movimiento_corrige` se traduce a `MovimientoYaCorregido`, y `uq_conteo_en_proceso`, a `ConteoEnProceso`; los *triggers* del conteo cerrado nunca llegan al usuario, porque el servicio responde antes `ConteoCerrado` | Tests de esquema (TK-01, TK-06) y de servicios (TK-02, TK-06) |
| 4 | Privilegios de `app_user` | HB-03 (todas las tablas) y TK-01 (`movimiento`) | TK-02, TK-03, TK-06 (su `UPDATE` sobre `conteo_fisico` permite el `FOR NO KEY UPDATE` del conteo) | La aplicación solo hace `SELECT`/`INSERT` en `movimiento`, sin `FOR UPDATE` sobre esa tabla | Los tests de TK-02 y la prueba de integración corren como `app_user` |
| 5 | Permisos de los grupos | TK-01 (migración `0003`, sobre los grupos de HB-08) | TK-03 (y TK-04) | Los 2 grupos tienen `view_existencia`; *Lectura y escritura* además `add_movimiento` | Tests de vista de TK-03 con `consulta.demo` |
| 6 | Búsqueda sin acentos | HB-05 (`f_unaccent`, índices trigram) | TK-03 y TK-10 | El ORM usa exactamente `f_unaccent(lower(campo))` | Plan de ejecución (TK-03, verificación 4) y, desde TK-10, el test del SQL que corre en cada PR (punto 21) |
| 7 | *Fixtures* de prueba | TK-01 (`ejecutar_sql` desde HB-03) | TK-02, TK-03 y los tickets siguientes (TK-04, TK-06) | `datos_demo`, `demo`, `como_app_user`, `ejecutar_sql`, `saldo` | Los tickets los usan sin modificarlos |
| 8 | Vista de conciliación | TK-01 | TK-02, TK-06, prueba de integración | `v_conciliacion_existencia` vacía = todo cuadra | *Fixture* `autouse` de TK-02 |
| 9 | Selector `buscar_existencias` | TK-03 | TK-05 (API) | Argumentos por nombre, igual que los campos de `FiltroExistenciasForm`; devuelve un `QuerySet[Existencia]` ordenado. Desde TK-10, su búsqueda por texto es la del punto 21, con los mismos resultados | Tests de selector de TK-03 |
| 10 | Excepciones con `code` y `campo` | TK-02 | TK-04 (formularios), TK-05/V2 (API) | `code` igual a la sección 4.4; `DatoInvalido.campo` indica qué campo del formulario marcar | Tests de servicios de TK-02 |
| 11 | `Entidad.activa` y `Entidad.__str__` | HB-06 | TK-01, TK-02, TK-03, TK-06 (el mensaje de `ConteoEnProceso`) | `activa`: el Hogar siempre, un residente solo si su estado es `ACTIVO`. `__str__`: nombre del Hogar o nombre completo del residente. Sin su fila en `residente`: no activa y `Entidad <id>`. En listas, con `select_related("residente")` | Requisitos previos de cada guía |
| 12 | Servicio y selectores de conteos, y sus excepciones | TK-06 (TK-11 amplía los renglones) | TK-07, TK-11 (y V2) | `iniciar_conteo(*, usuario, entidad, periodo_inicio, periodo_fin, nota)`, `capturar_renglon(*, conteo, medicamento, cantidad_fisica)` y `cerrar_conteo(*, conteo)`; todas bajo `ErrorConteo`: `ConteoCerrado`, `ConteoSinRenglones` y `ConteoEnProceso` (con `conteo_id`, el abierto) con `code` de la sección 4.4, y `DatoInvalido`/`CantidadInvalida` con `campo` (`periodo_inicio`, `periodo_fin`, `cantidad_fisica` o `medicamento`). `renglones_del_conteo(*, conteo)` devuelve `Renglon` (capturados y, en proceso, los pendientes sin lo registrado: conteo a ciegas; desde TK-11, en un conteo cerrado, los no contados, con `no_contado` y lo registrado al cerrar, calculado con los Movimientos hasta `cerrado_en`: consulta 2d) y `listar_conteos(*, entidad, estado)` un `QuerySet` del período más reciente al más antiguo, con `renglones` y `con_diferencia`. El conteo nunca ajusta existencias | Tests de servicio y de selectores de TK-06 y TK-11 (PR 3, sección 7) |
| 13 | Selector `reporte_mensual` | TK-08 | TK-09 | Argumentos por nombre (`anio`, `mes`, `entidad_id` opcional y `hoy` opcional, por omisión la fecha actual en `America/Mexico_City`); devuelve `anio`, `mes`, `desde`, `hasta`, `en_curso`, `generado_en`, las 2 leyendas del encabezado y, por entidad y medicamento, los campos de `LineaReporte` de `openapi.yaml`, con el invariante del saldo, `incluye_correcciones` y `correcciones_posteriores`, que la pantalla usa para las leyendas "Incluye correcciones" y "Corregido en un mes posterior" del renglón y del encabezado. Lanza `MesNoComienza` o `EntidadNoExiste` (`apps/reportes/exceptions.py`), con `code`, `campo` y `mensaje` | Tests de selector y de contrato de TK-08 |
| 14 | Hoja de estilos de impresión y botón "Imprimir" | TK-09 | TK-11 | `static/css/impresion.css` y `static/js/impresion.js`, que se cargan solo en las pantallas que se imprimen, sin JavaScript en línea (ADR-0029). El botón lleva el atributo `data-imprimir`. En `templates/impresion/`: `_encabezado.html`, `_confidencial.html` y `_firmas.html`. Van dentro de una sola tabla con la clase `tabla-impresa` (y `d-print-table`): el encabezado en `thead`, la leyenda en `tfoot` y las firmas en el último renglón, para que cada hoja lleve el encabezado y la leyenda. El detalle del conteo es una cuadrícula (ADR-0028): TK-11 necesita una tabla solo para imprimir (`conteos/_hoja.html`). Desde TK-11, `_firmas.html` recibe `primera_firma` (por omisión, "Elaboró (nombre y firma)"), e `impresion.css` solo tiene lo común: `.fila-entidad` pasa a `static/css/reporte.css` | `e2e/test_reporte.py` y `e2e/test_conteo_impreso.py`: el PDF de verdad, leído con pypdf |
| 15 | Formularios de movimientos prellenados por la URL | TK-04 | TK-07 | `GET /inventario/entradas/`, `/transferencias/` y `/bajas/` aceptan como parámetros los nombres de los campos (`origen`, `destino`, `medicamento`, `cantidad`, `origen_entrada`, `entregado_por`, `motivo_baja`, `nota`) y `volver`, la URL a la que regresa "Cancelar" (solo una ruta del mismo sitio); al guardar vuelven al historial de la entidad o, desde TK-07, a `siguiente` si es una ruta del mismo sitio (el renglón del conteo lo usa para volver al conteo) | `test_prellenado_por_la_url`, los tests de `volver` de TK-04 y `test_siguiente_al_guardar` |
| 16 | Mixins comunes de las pantallas | TK-04 (`app/apps/vistas.py`); TK-07 le suma `FormularioHtmxMixin` y `url_segura` | TK-03 (*refactor*), TK-07, TK-09, TK-11 | `SinCacheMixin` (`no-store` y `Vary` de HTMX), `PaginaToleranteMixin` y `HtmxLoginMixin`, antes de `LoginRequiredMixin`. Desde TK-07, también `FormularioHtmxMixin` (con HTMX, un error responde solo el formulario, y guardar responde `HX-Redirect`) y `url_segura` (el parámetro `volver`), que se mueven sin cambios desde `inventario/views.py` | `test_views_sin_cache.py`: cada pantalla nueva agrega su URL; `test_views_csrf.py` (TK-07): cada `POST` nuevo |
| 17 | Selector `historial_movimientos` | TK-04; TK-07 agrega `desde` y `hasta` | TK-07 (movimientos del período de un renglón) | Argumentos por nombre (`entidad`, `medicamento` opcional); movimientos como origen o destino, del más reciente al más antiguo, con `tiene_correccion`. `desde` y `hasta` (TK-07) son fechas de calendario opcionales e incluidas, medidas en la hora del hogar: `fecha_hora` desde las 00:00 de `desde` y antes de las 00:00 del día siguiente a `hasta`. Sin ellas, devuelve lo mismo que antes | Tests de selector de TK-04 y TK-07 |
| 18 | Permisos de los grupos sobre los conteos | TK-06 (migración `conteos/0006_permisos_grupos`, sobre los grupos de HB-08) | TK-07 | Los 2 grupos tienen `view_conteofisico` y `view_detalleconteo`; *Lectura y escritura* además `add_` y `change_` de los 2 modelos (10 y 25 permisos en total). Nadie recibe `delete_`. TK-07 pide `view_conteofisico` para la lista y el detalle, `add_conteofisico` para iniciar, `add_detalleconteo` y `change_detalleconteo` para capturar (la misma pantalla crea el renglón o lo recaptura) y `change_conteofisico` para cerrar | `apps/accounts/tests/test_grupos.py` |
| 19 | Detalle del conteo y las palabras de la diferencia | TK-07 | TK-11 (conteo impreso) | `conteos:detalle` (`/conteos/<id>/`) con su plantilla `conteos/detalle.html`, y los filtros de `conteos_extras`: `periodo` ("del 1 al 30 de septiembre de 2026"), `fecha_hora_larga` ("30 de septiembre de 2026 a las 21:30"), `con_signo` ("−1"), `resultado` ("Faltante", "Sobrante" o "Cuadra", porque en blanco y negro el color no se ve) y `clase_diferencia` (el color); y las funciones `url_para_resolver` (el formulario de TK-04 que resuelve una diferencia), `nota_de_resolucion` ("Diferencia del conteo #N") y `resumen_de_lo_registrado` ("Movimientos registrados: 33 de 32.5 dosis · 0.5 de más") | `test_templatetags.py` y los tests de vista de TK-07 |
| 20 | Base de la API y *helper* de los tests de contrato | TK-05 (`app/apps/api/` y `app/pruebas.py`) | TK-10 y TK-08 | `ConsultaApiMixin` (solo `GET` y `HEAD`, `405` antes de autenticar, `no-store`, `validar_consulta`), `ConsultaPaginada` y `PaginacionHogar` (`{total, pagina, por_pagina, resultados}`; una página de más da `resultados` vacíos), `manejador_de_errores` (Problem Details: `VALIDACION` con `errores[]`, desde TK-10 con un solo error por parámetro, llegue en lista o no; los errores sin campo, `non_field_errors`, salen todos, y el orden de `errores[]` no es parte del contrato; `NO_AUTENTICADO`, `NO_ENCONTRADO` con el `detail` de un `NotFound`, `METODO_NO_PERMITIDO` y `ERROR_INTERNO` con referencia), `SesionDjango` (`401` con `WWW-Authenticate`) y, en `pruebas.py`, `validar_contrato(respuesta, *, ruta, metodo="get")`, `validar_problema(respuesta, *, status, code)` y `validar_esquema(datos, puntero)` contra `docs/api/openapi.yaml` | `test_errores.py`, `test_contrato.py` y los tests de vista de TK-05 |
| 21 | Búsqueda por texto del catálogo | TK-10 (`app/apps/catalogo/selectors.py`) | TK-03 (`buscar_existencias`) y la API de medicamentos | `medicamentos_por_texto(q, *, activo=True)`: ids de los Medicamentos cuyo nombre o principio activo contiene `q`, sin mayúsculas ni acentos; es la única búsqueda por texto del catálogo fuera del panel `/admin/`. Se usa solo dentro de `id__in`: es una `UNION` y no admite más filtros. `buscar_medicamentos(*, q=None, principio_activo=None, tipo=None, presentacion=None, activo=True, orden="nombre_comercial")`: `QuerySet[Medicamento]` ordenado, sin N+1. `catalogo/selectors.py` no importa de `inventario` | `apps/catalogo/tests/test_selectors.py`: la forma del SQL y la búsqueda única, en cada PR; el plan con 5000 Medicamentos, con `lento` |

#### Prueba de integración final

Comprueba que los 3 tickets funcionan juntos: lo que registra el servicio (TK-02), guardado con las reglas de la base (TK-01), aparece en la pantalla (TK-03). La escribe quien integra el último ticket, en `apps/inventario/tests/test_integracion.py`, y desde entonces corre en CI en cada PR. Código, pasos y resultado esperado: [`docs/tickets/integracion.md`](docs/tickets/integracion.md).

| # | Escenario (como `app_user`, con el mock) | Resultado esperado |
|---|---|---|
| 1 | Entrada de 30 Eutirox a Carmen y transferencia de 0.5 Omeprazol del Hogar a Carmen; se consulta la pantalla filtrada por Carmen | Eutirox 63, Exelon 3, Omeprazol "0.5 dosis" y Paracetamol 14 |
| 2 | Baja de 5 Atorvastatina de María (saldo 1) | `ExistenciaInsuficiente`; la pantalla sigue mostrando 1 |
| 3 | Baja de la última Atorvastatina de María | Desaparece de la búsqueda y reaparece como "Agotado" con "Incluir sin saldo" |
| 4 | Corrección de la entrada de Eutirox | La pantalla vuelve a mostrar 33 |
| 5 | Al final de cada escenario | `v_conciliacion_existencia` vacía |
| 6 | TK-04, por HTTP como `app_user`: entrada de 30 Eutirox a Carmen desde el formulario y corrección desde el historial | La pantalla muestra 63 y después 33; la conciliación queda vacía |
| 7 | TK-04: baja de 5 Atorvastatina de María desde el formulario | El formulario responde con el error y la pantalla sigue mostrando 1 |
| 8 | TK-06: en el conteo 2 se capturan 18 Losartán (registradas 20) y se cierra; después, una baja de 2 con motivo `MERMA` y la nota "Diferencia del conteo #2" | Al cerrar, la pantalla sigue mostrando 20 en el Hogar (el conteo no ajusta); tras la baja, 18; el renglón conserva 20 registradas y diferencia −2 |
| 9 | TK-07: el escenario 8 por HTTP. Captura en `/conteos/2/renglones/`, cierre en `/conteos/2/cierre/` y la baja desde el enlace "Registrar baja" del renglón, prellenado | Lo mismo que el 8, ahora desde las pantallas; el enlace lleva el Hogar, Losartán, 2, la nota "Diferencia del conteo #2" y `siguiente`; guardar vuelve a `/conteos/2/`, y el renglón dice "Movimientos registrados: 2 de 2 dosis · completo" |
| 10 | TK-05: entrada de 30 Eutirox a Carmen con el servicio; se consulta `GET /api/v1/existencias?entidad_id=103` y la pantalla filtrada por Carmen | La API y la pantalla muestran los mismos renglones: Eutirox 63, Exelon 3 y Paracetamol 14 |
| 11 | TK-10: entrada de 30 Hyzaar a Carmen con el servicio; se busca "LOSARTÁN" en `GET /api/v1/medicamentos`, en `GET /api/v1/existencias` y en la pantalla | Antes de la entrada, Hyzaar solo está en el catálogo. Después, las 3 encuentran Cozaar, Hyzaar y Losartán |
| 12 | TK-08: con el servicio, entrada de 30 Eutirox a Carmen y baja de 1.5 por rotura; transferencia de 9 Omeprazol del Hogar a Carmen, corregida; se consulta el reporte del mes real, `GET /api/v1/existencias` y la pantalla | El reporte termina en Eutirox 61.5 y Omeprazol 0 para Carmen. Sus renglones con saldo son los mismos, y en el mismo orden, en las 3 |
| 13 | TK-09: en los formularios, entrada de 7.5 Eutirox a Carmen, baja de 2 por rotura y su corrección; `consulta.demo` abre el reporte del mes real | Eutirox de Carmen: 33 + 9.5 − 2 = 40.5, con "Incluye correcciones". El saldo final es la Existencia, y la conciliación queda vacía |
| 14 | TK-11: `operador.demo` cierra el conteo 2 desde su pantalla sin contar Losartán ni Tempra, y después registra en el formulario una entrada de 2 Ventolin al Hogar; `consulta.demo` abre el conteo | Losartán (20) y Tempra (0) dicen "No se realizó el conteo" en la pantalla y en la hoja, con "Imprimir"; Ventolin no sale, aunque ya está en Existencias, y la conciliación queda vacía |

Además, sobre una instalación desde cero (`docker compose down -v`, `migrate.sh` y el mock), se ejecutan la suite completa, los e2e de Playwright y una prueba de humo con curl (ver la guía).

#### Criterios de revisión de código

Quién revisa: el Tech Lead, o, si el autor es el único desarrollador, el propio autor al día siguiente con esta lista más la revisión del subagente `adversarial-reviewer`, registrada en el PR. Se aprueba solo si no queda ningún comentario **bloqueante**.

| Ámbito | El revisor comprueba que… | Severidad si falla |
|---|---|---|
| Alcance | El PR hace solo lo del ticket y cumple todos sus criterios de aceptación | Bloqueante |
| Tamaño | Menos de ~400 líneas sin contar migraciones generadas ni plantillas; si no, se divide | Sugerencia |
| Tests | Cada criterio de aceptación tiene un test; los tests fallan si se quita el código que prueban | Bloqueante |
| Integración | No cambia un punto de integración sin avisar; la prueba de integración pasa | Bloqueante |
| Seguridad | Sin secretos, sin datos personales en logs, permisos validados en el servidor, sin el filtro `safe` ni SQL armado con texto del usuario | Bloqueante |
| Datos | Cantidades en `Decimal`; escrituras de inventario solo por `services.py`, dentro de una transacción | Bloqueante |
| **Infra** (HB-01 a HB-04) | Sin secretos en el repositorio, en la imagen ni en Compose; solo `nginx` publica puertos; `web` corre sin `root` y solo recibe sus variables; imágenes y dependencias con versión fija | Bloqueante |
| **BD** (TK-01, TK-06, HB-03, HB-05 a HB-07) | Nombres idénticos a las secciones 3.1 y 3.3; toda migración reversible; `sqlmigrate` revisado; sin índices duplicados; privilegios de `app_user` intactos; los conjuntos exactos de permisos de los grupos, al día en sus tests y en la spec de `accounts` | Bloqueante |
| **Backend** (TK-02, TK-06) | Bloqueo en orden fijo; sin `FOR UPDATE` sobre `movimiento`; cada excepción con su `code`; el servicio valida antes de que actúe un *trigger* (el usuario nunca ve un `500` por una regla de negocio); *docstrings* con ejemplo. En los conteos: un solo bloqueo, la fila del conteo, tomado antes de leer su estado; la foto se lee de `existencia.saldo` sin bloquearla; ninguna escritura en `existencia` ni en `movimiento`; un pendiente no expone lo registrado; las carreras, con una prueba determinista | Bloqueante |
| **Frontend** (TK-03, TK-04, TK-07, TK-09, TK-11, HB-08, HB-09) | Sin JavaScript en línea (CSP); `<label>` en cada campo; *responsive* a 390 px; la vista sin lógica de búsqueda; sin N+1. En los formularios: escriben solo por `services.py`, validan solo el formato, muestran cada excepción del servicio en su campo, siguen *Post/Redirect/Get* y bloquean el doble envío, salvo la captura de cada renglón del conteo, que se guarda en su lugar porque es idempotente (ADR-0028); toda pantalla usa `SinCacheMixin`. En el conteo: un pendiente nunca muestra lo registrado; cada vista llama al servicio una sola vez por petición; al guardar, la captura reemplaza solo el resultado del renglón, no su campo (el foco y la cola de HTMX se conservan; solo un error, y la primera captura correcta después de un error, reemplazan el campo: ADR-0028); ningún `id` repetido; la diferencia con palabra además del color, y cada `POST` con CSRF real en `test_views_csrf.py`, con el token leído del `<form>`. En el reporte: un filtro inválido nunca deja imprimir; encabezado, leyenda y firmas, dentro de la tabla; `impresion.js` solo llama a `window.print()` (ADR-0029). En el conteo impreso: solo un conteo cerrado trae la hoja; uno en proceso imprime solo su aviso; ninguna cantidad de un conteo cerrado se oculta; lo no contado sale de los Movimientos hasta el cierre, nunca de las Existencias de hoy; la diferencia de la hoja, con palabra y sin color | Bloqueante |
| **API** (TK-05, TK-08, TK-10) | Solo `GET`: la vista valida los parámetros con un *serializer* de consulta y llama a un selector, sin reglas de negocio ni escrituras; cada código HTTP de cada operación tiene un test de contrato (`validar_contrato` o `validar_problema`) contra `openapi.yaml`, que no cambia (salvo `TotalDelMes`, en TK-08); todo error en Problem Details con su `code` de la sección 4.4 y sin detalles internos; `401` y no `403` sin sesión; `405` antes de autenticar, probado con `enforce_csrf_checks=True`; cantidades como números JSON; `no-store`; sin N+1; una sola búsqueda por texto del catálogo (punto 21), que filtra `activo` y usa sus índices trigram | Bloqueante |
| Legibilidad | Nombres y comentarios en español, como el resto del código; funciones cortas; sin código muerto | Sugerencia |
| Documentación | El readme refleja cualquier cambio de diseño | Bloqueante si cambia un contrato |

Los comentarios se marcan como **[bloqueante]**, **[sugerencia]** o **[nit]** (detalle menor). El autor responde cada uno: lo corrige o explica por qué no.

---

**Ticket 1**

**TK-01 · [BD] Esquema de existencias, movimientos y conteos, con restricciones, *triggers* e índices**

| Campo | Valor |
|---|---|
| Tipo | Base de datos |
| Historias | HU-01 (movimientos), HU-02 (consulta de existencias), HU-03 (conteos) |
| Prioridad | Must, camino crítico |
| Estimación | **5 puntos** |
| Rama | `feature/TK-01-esquema-inventario` |
| Depende de | HB-03 (`Usuario`, los 2 usuarios de BD y los privilegios de `app_user`), HB-05 a HB-07 (`Medicamento`, `Entidad`, `Residente`, `Pauta`, extensiones y `f_unaccent`) y HB-08 (los 2 grupos) |

**Guía paso a paso:** [`docs/tickets/TK-01-esquema-inventario.md`](docs/tickets/TK-01-esquema-inventario.md). Incluye tareas, archivos, código, tests con ejemplos, criterios de calidad y comandos de verificación.

**Contexto.** Las 3 historias dependen de que el saldo sea confiable. Este ticket lleva a migraciones de Django las tablas D4, D5 y de conteos de la sección 3, para que la base de datos sea la **última barrera**: aunque un error de código intente dejar un saldo negativo o editar un movimiento, PostgreSQL lo rechaza.

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| PostgreSQL | 17 (`postgres:17-alpine`) | Tablas, `CHECK`, `UNIQUE`, columna generada, índices parciales, `INCLUDE` y BRIN, *triggers* en PL/pgSQL, vista de conciliación |
| Extensiones `pg_trgm`, `unaccent`, `btree_gist` | Las de PostgreSQL 17 | Ya instaladas en HB-05; este ticket las usa en índices y restricciones |
| Django ORM y migraciones | Django 5.2 LTS | `CheckConstraint(condition=...)`, `UniqueConstraint`, `GeneratedField`, `db_default`, `Index(include=..., condition=...)`, `RunSQL` y `RunPython` |
| `django.contrib.postgres` | Incluido en Django | `BrinIndex` |
| psycopg | 3.x (`psycopg[binary]`) | Controlador de PostgreSQL de Django |
| pytest + pytest-django | Las del proyecto (sección 2.6) | Tests de esquema y de privilegios |

No agrega dependencias nuevas.

1. **Modelos** (`apps/inventario/models.py` y `apps/conteos/models.py`), con los tipos y nombres de la sección 3.2:

   | Modelo | Tabla | Puntos clave |
   |---|---|---|
   | `MotivoBaja` | `motivo_baja` | `clave` única; `activo` |
   | `Existencia` | `existencia` | `saldo` `DecimalField(10, 2)`, `db_default=0`; `actualizado_en` `db_default=Now()` |
   | `Movimiento` | `movimiento` | `tipo` con `TextChoices`; `cantidad` `DecimalField(10, 2)`; `corrige_a` `ForeignKey('self', null=True, on_delete=PROTECT)` con la restricción `uq_movimiento_corrige` (así conserva el nombre del DDL); `fecha_hora` `db_default=Now()` |
   | `ConteoFisico` | `conteo_fisico` | `estado` con `TextChoices`, `db_default='EN_PROCESO'`; `cerrado_en` nullable |
   | `DetalleConteo` | `detalle_conteo` | `diferencia = GeneratedField(expression=F('cantidad_fisica') - F('cantidad_sistema'), output_field=DecimalField(10, 2), db_persist=True)` |

   - Todas las FK con `on_delete=PROTECT`; en PostgreSQL quedan `NO ACTION` diferidas, la protección que acepta ADR-0027.
   - `db_index=False` en las FK cubiertas por un índice compuesto (tabla "Índices de FK que Django no debe crear", sección 3.3) y en las que ninguna consulta usa (tabla "FK sin índice porque ninguna consulta las usa"). Las bases que ya tenían esos últimos índices los quitan con `inventario/migrations/0005_fk_sin_indice.py` y `conteos/migrations/0004_fk_sin_indice.py`.
   - `Meta.db_table` con el nombre en español de la sección 3. Los modelos no tienen `save()` ni `delete()` personalizados: la lógica vive en `services.py` (TK-02).

2. **Restricciones declarativas** en `Meta.constraints`, con los mismos nombres del DDL para que los errores sean reconocibles:
   - `uq_existencia` y `ck_existencia_saldo`.
   - `ck_movimiento_por_tipo` (con `Q` por tipo, idéntico al DDL de la sección 3.1), `ck_movimiento_cantidad`, `ck_movimiento_entregado`, `ck_movimiento_no_autocorrige` y `ck_movimiento_origen_entrada`.
   - `ck_conteo_periodo`, `ck_conteo_estado`, `ck_conteo_cierre`, `uq_detalle_conteo`, `ck_detalle_fisica` y `ck_detalle_sistema`.

3. **Índices** en `Meta.indexes`: los de `existencia`, `movimiento`, `conteo_fisico` y `detalle_conteo` de la sección 3.3, incluidos los parciales, el `INCLUDE` y `BrinIndex(fields=['fecha_hora'], name='brin_movimiento_fecha')`.

4. **Migraciones `RunSQL`** (`inventario/migrations/0004_sql.py` y `conteos/migrations/0002_triggers.py`, `0003_detalle_conteo_cerrado.py` y `0005_detalle_conteo_bloqueo.py`), cada sentencia con su `reverse_sql`:
   - `fn_movimiento_inmutable` + `tg_movimiento_inmutable`.
   - `fn_movimiento_validar_destino` + `tg_movimiento_validar_destino`.
   - `fn_conteo_cerrado` + `tg_conteo_cerrado`, y `fn_detalle_conteo_cerrado` + `tg_detalle_conteo_cerrado`. Con `0003`, la función mira también el conteo de `OLD`, y con `0005` lee el estado con `FOR SHARE`, para que el cierre y la captura de un renglón en paralelo no dejen un renglón en un conteo cerrado.
   - `fn_medicamento_baja_sin_existencias` + `tg_medicamento_baja` (sección 3.3). Es del catálogo, pero consulta `existencia`, así que nace con esa tabla.
   - `ALTER TABLE existencia SET (fillfactor = 90)`.
   - Vista de conciliación: devuelve las existencias cuyo saldo no coincide con la suma de sus movimientos. Vacía = todo cuadra.

     ```sql
     CREATE VIEW v_conciliacion_existencia AS
     WITH suma AS (
         SELECT entidad_destino_id AS entidad_id, medicamento_id, cantidad FROM movimiento
          WHERE entidad_destino_id IS NOT NULL
         UNION ALL
         SELECT entidad_origen_id, medicamento_id, -cantidad FROM movimiento
          WHERE entidad_origen_id IS NOT NULL
     )
     SELECT coalesce(e.entidad_id, s.entidad_id)         AS entidad_id,
            coalesce(e.medicamento_id, s.medicamento_id) AS medicamento_id,
            coalesce(e.saldo, 0)                         AS saldo,
            coalesce(s.total, 0)                         AS suma_movimientos
     FROM existencia e
     FULL JOIN (SELECT entidad_id, medicamento_id, sum(cantidad) AS total
                FROM suma GROUP BY 1, 2) s
       ON s.entidad_id = e.entidad_id AND s.medicamento_id = e.medicamento_id
     WHERE coalesce(e.saldo, 0) <> coalesce(s.total, 0);
     ```

5. **Dos usuarios de base de datos y privilegios mínimos.** La inmutabilidad solo es real si la aplicación **no** se conecta con el dueño de las tablas: el dueño puede volver a darse permisos (`GRANT`) o desactivar el *trigger* (`ALTER TABLE ... DISABLE TRIGGER`). Por eso hay 2 usuarios, con el **mismo nombre en todos los entornos** (solo cambian las contraseñas). Así las migraciones son deterministas:

   | Usuario | Lo usa | Puede | No puede |
   |---|---|---|---|
   | `app_owner` | `migrate`, la carga del mock y los tests | Crear y modificar tablas; es dueño de la base y del esquema `public` | — |
   | `app_user` | La aplicación (`web`) en tiempo de ejecución | `SELECT`, `INSERT`, `UPDATE` y `DELETE` en las tablas | `UPDATE`, `DELETE` ni `TRUNCATE` en `movimiento`; crear o alterar tablas; desactivar *triggers* |

   Los 2 usuarios y los privilegios generales **ya existen** cuando empieza este ticket:
   - **HB-01**, `db/init/01_roles.sh`: script de inicio del contenedor de PostgreSQL, montado en `/docker-entrypoint-initdb.d/`. Crea los 2 usuarios con las contraseñas de `.env` (`DB_OWNER_PASSWORD`, `DB_APP_PASSWORD`), deja a `app_owner` como dueño de la base y le da a `app_user` solo `CONNECT` y `USAGE` en el esquema. Con `GRANT app_user TO app_owner`, los tests pueden actuar como `app_user` (`SET ROLE`); esto no le da a `app_user` ningún permiso del dueño. Es idempotente. En desarrollo y CI, `app_owner` tiene además `CREATEDB` para que `pytest` cree la base de tests; en producción no lo tiene.
   - **HB-03**, migración `accounts/migrations/0002_privilegios.py` (`RunSQL`, ejecutada por `app_owner`): da a `app_user` `SELECT`, `INSERT`, `UPDATE` y `DELETE` sobre todas las tablas, también las que creen las migraciones siguientes (`ALTER DEFAULT PRIVILEGES`). Va en una migración, y no en el script de inicio, porque los permisos por defecto son de cada base: así también aplican en la base de tests que crea `pytest`.
   - **HB-03**, `scripts/migrate.sh`: ejecuta `migrate` con las credenciales de `app_owner`. El contenedor `web` arranca con `DB_USER=app_user`.

   Este ticket agrega lo propio de `movimiento`: **en su migración**, después de crear la tabla, `REVOKE UPDATE, DELETE, TRUNCATE ON movimiento FROM app_user;` (con su `reverse_sql`, que vuelve a dar esos permisos). Las tablas nuevas dependen de `accounts.0002_privilegios` para nacer con los permisos de `app_user`.

6. **Migración de datos** (`inventario/migrations/0002_motivos_baja.py`) de los 8 motivos de baja (`CONSUMO` … `CORRECCION`), idempotente con `update_or_create` por `clave` y con su función inversa.

7. **Permisos de los grupos** (`inventario/migrations/0003_permisos_grupos.py`): los grupos se crearon en HB-08, antes que estos modelos. La migración les asigna `view_existencia`, `view_movimiento` y `view_motivobaja`, y a *Lectura y escritura* además `add_movimiento`. Nadie recibe `change_movimiento` ni `delete_movimiento`.

8. **Admin:** ninguno de estos modelos se registra en `/admin/` (sección 5, "Controles"). Se agrega un test que lo verifica. Además, el formulario de `MedicamentoAdmin` (HB-09) rechaza desmarcar `activo` si el medicamento tiene existencias, con el mensaje de la sección 5. Esa validación necesita la tabla `existencia`, por eso va aquí.

9. **Fixtures de prueba compartidos** (punto de integración 7): `datos_demo` (carga el mock con `cargar_mock.sql` adaptado), `demo` (accesos a entidades, medicamentos, motivos y usuario), `como_app_user` (el test corre con los permisos de la aplicación; falla si no hay transacción envolvente, para no correr en silencio como `app_owner`) y el helper `saldo`, junto a `ejecutar_sql` (de HB-03). TK-02 y TK-03 los usan sin modificarlos.

10. **`Makefile` de la raíz:** atajos de desarrollo local (`make up`, `make migrate`, `make test`, `make mock`…) sobre los mismos comandos de la guía, con `make help` como punto de entrada. Se crea en este ticket porque es el primero en que todos sus comandos funcionan (`make mock` necesita las tablas de inventario y `make test` los *fixtures*). El CI no lo usa. Como fija cómo se lee `.env`, este ticket también hace que admita valores con espacios sin comillas: `HOGAR_NOMBRE` (HB-06) quedó comentada en `.env.example` porque `. ./.env` (`scripts/migrate.sh` y los atajos `dtest`, `dj` y `dpsql`) la rompe, y así el servidor del hogar puede poner su nombre real.

**Fuera de alcance:** la lógica de negocio (TK-02), las pantallas y la API, los usuarios de base de datos (HB-01 y HB-03) y las tablas de catálogo, entidades y pautas (HB-05 a HB-07).

**Criterios de aceptación**
- [ ] `python manage.py migrate` crea el esquema en una base vacía, y `migrate inventario zero` y `migrate conteos zero` lo revierten sin errores.
- [ ] `makemigrations --check` no detecta cambios pendientes.
- [ ] `make help` lista los 18 comandos, y `make migrate`, `make test` y `make mock` hacen lo mismo que sus comandos directos.
- [ ] Un valor con espacios y sin comillas en `.env`, como `HOGAR_NOMBRE=Hogar Gerontológico Demo`, funciona con `make`, con `scripts/migrate.sh` y los atajos, y con `docker compose`; `.env.example` lo trae sin comentar, y en una base nueva el Hogar queda con ese nombre.
- [ ] `\d movimiento` en `psql` muestra todas las restricciones e índices de las secciones 3.1 y 3.3 con sus nombres exactos.
- [ ] Sin índices duplicados: ninguna FK de la tabla de la sección 3.3 tiene un índice propio además del compuesto.
- [ ] El mock de la sección 3.4 se carga con `cargar_mock.sql` sin errores, y `SELECT count(*) FROM v_conciliacion_existencia` devuelve 0.
- [ ] Cada regla de la base de datos rechaza su caso inválido:

  | Caso | Resultado esperado |
  |---|---|
  | `UPDATE movimiento SET cantidad = 1 WHERE id = 1` | Error del *trigger*: "Los movimientos son inmutables…" |
  | `DELETE FROM movimiento WHERE id = 1` | Error del *trigger* |
  | Entrada sin `entidad_destino_id` | Viola `ck_movimiento_por_tipo` |
  | Baja sin `motivo_baja_id` | Viola `ck_movimiento_por_tipo` |
  | Transferencia con origen = destino | Viola `ck_movimiento_por_tipo` |
  | `cantidad = 0` | Viola `ck_movimiento_cantidad` |
  | Segunda corrección del mismo movimiento | Viola `uq_movimiento_corrige` |
  | `UPDATE existencia SET saldo = -1` | Viola `ck_existencia_saldo` |
  | Entrada a un residente egresado | Error de `tg_movimiento_validar_destino` |
  | Insertar un renglón en el conteo 1 (cerrado) | Error de `tg_detalle_conteo_cerrado` |
  | Desmarcar `activo` de un medicamento con existencias | Error de `tg_medicamento_baja`; en el panel, el mensaje del formulario |
  | `UPDATE detalle_conteo SET diferencia = 0` | Error: columna generada |
  | Como `app_user`: `UPDATE`, `DELETE` o `TRUNCATE` sobre `movimiento` | `permission denied for table movimiento` |
  | Como `app_user`: `ALTER TABLE movimiento DISABLE TRIGGER ALL` | `must be owner of table movimiento` |

- [ ] El dueño de todas las tablas es `app_owner`, y `app_user` conserva `SELECT` e `INSERT` sobre `movimiento` y los 4 permisos sobre las demás tablas.
- [ ] En una instalación nueva (`docker compose down -v` y `up`), los 2 usuarios se crean solos, y `scripts/migrate.sh` deja la base lista para que `web` arranque como `app_user`.

- [ ] Con datos sintéticos de un año (175,000 movimientos), `EXPLAIN (ANALYZE, BUFFERS)` de las consultas 1 y 2c de la sección 3.3 usa sus índices, sin *Seq Scan* sobre `movimiento`. Queda parcial: TK-01 prueba la 2c, y TK-03 la 1 con el mock (`test_selectors.py`, marcados `lento`: los índices trigram e `ix_existencia_med_entidad`); TK-06 prueba la 2b con el mock (`test_la_consulta_2b_usa_ix_detalle_con_diferencia`, `lento`), y TK-08 agrega un año de datos solo para el reporte. Los planes de las demás consultas con ese año no tienen requisito de tiempo: quedan en `docs/tickets/pendientes.md`, "Sin ticket".

**Pruebas**
- `apps/inventario/tests/test_esquema.py` y `apps/conteos/tests/test_esquema.py`: un test por fila de la tabla anterior, con `pytest.raises(IntegrityError)` o `InternalError` y verificación del nombre de la restricción en el mensaje.
- Test de migraciones: aplicar y revertir hasta `zero` en CI.
- Test que comprueba que `admin.site` no tiene registrados `Movimiento`, `Existencia`, `ConteoFisico` ni `DetalleConteo`.
- `apps/accounts/tests/test_privilegios.py` (lo crea HB-03 con los tests de dueño y permisos generales): este ticket agrega los de `movimiento`. Consulta `has_table_privilege('app_user', 'movimiento', 'UPDATE' | 'DELETE' | 'TRUNCATE')` (falso) y `'INSERT'` (verdadero), y ejecuta las 2 filas de `app_user` de la tabla anterior con una conexión como `app_user` (`SET ROLE app_user` dentro de la transacción del test).
- CI: el servicio de PostgreSQL ejecuta `db/init/01_roles.sh` antes de los tests, igual que en desarrollo.
- Test de plan de ejecución: `connection.cursor().execute('EXPLAIN …')` y verificación del nombre del índice en el plan (marcado `@pytest.mark.lento`, corre en CI nocturno).

**Definición de hecho**
- [ ] Criterios de aceptación cumplidos y definición de hecho común.
- [ ] Migraciones revisadas línea por línea en el PR: el SQL generado (`sqlmigrate`) coincide con el DDL de las secciones 3.1 y 3.3.
- [ ] El `Makefile` y sus comandos documentados en la sección 1.4.
- [ ] El diagrama ER de la sección 3.1 sigue siendo fiel al esquema; si algo cambió, se actualizó.

**Riesgos**
- `GeneratedField` y `db_default` requieren Django ≥ 5.0: ya cubierto con Django 5.2 LTS.
- Los *triggers* no se ven desde el ORM: se mitigan con los tests de esquema y con la vista de conciliación.

---

**Ticket 2**

**TK-02 · [Backend] Servicio de movimientos de inventario: entradas, transferencias, bajas y correcciones**

| Campo | Valor |
|---|---|
| Tipo | Backend |
| Historia | HU-01 |
| Prioridad | Must, camino crítico |
| Estimación | **5 puntos** |
| Rama | `feature/TK-02-servicio-movimientos` |
| Depende de | TK-01 |

**Guía paso a paso:** [`docs/tickets/TK-02-servicio-movimientos.md`](docs/tickets/TK-02-servicio-movimientos.md).

**Contexto.** HU-01 exige que cada movimiento actualice el saldo de forma atómica, que ningún saldo quede negativo ni con usuarios concurrentes, y que los errores se corrijan con el movimiento inverso. Este ticket construye la capa `services.py`, que es **el único punto del sistema que escribe en `movimiento` y `existencia`**. Las pantallas de HU-01, el conteo de HU-03 y la API V2 la reutilizan.

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Python | 3.12 | `decimal.Decimal` para cantidades, `logging`, *type hints* |
| Django | 5.2 LTS | `transaction.atomic`, `select_for_update`, `bulk_create(ignore_conflicts=True)`, expresión `Now()` |
| PostgreSQL | 17 | Bloqueo de filas (`SELECT ... FOR UPDATE`), `INSERT ... ON CONFLICT DO NOTHING`, nivel de aislamiento *read committed* |
| pytest + pytest-django | Las del proyecto | `django_db(transaction=True, serialized_rollback=True)` para los tests con hilos |
| `threading` y `concurrent.futures` | Biblioteca estándar | Tests de concurrencia y de *deadlocks* |
| pytest-cov | Última estable, fijada en `requirements-dev.txt` | Cobertura de `services.py` y `exceptions.py` (**dependencia nueva de desarrollo**, si no estaba) |

1. **Excepciones de dominio** (`apps/inventario/exceptions.py`). Cada una lleva un `code` igual al del contrato de la API (sección 4.4) y un mensaje para el usuario:

   | Excepción | `code` | Cuándo |
   |---|---|---|
   | `ErrorInventario` | — | Base de todas |
   | `DatoInvalido` | `VALIDACION` | Falta un dato obligatorio (origen de la entrada, quién entregó, motivo de la baja) o tiene un valor no permitido (motivo inactivo). `campo` dice cuál |
   | `CantidadInvalida` | `VALIDACION` | Subclase de `DatoInvalido`: cantidad no numérica (o `float`), ≤ 0, con más de 2 decimales, fuera de rango o que deja el saldo por encima de 99999999.99; un mensaje por causa |
   | `ExistenciaInsuficiente` | `EXISTENCIA_INSUFICIENTE` | El origen no tiene saldo suficiente. Incluye el disponible |
   | `MismaEntidad` | `MISMA_ENTIDAD` | Transferencia con origen = destino |
   | `EntidadInactiva` | `ENTIDAD_INACTIVA` | Destino egresado o fallecido (salvo correcciones) |
   | `MedicamentoInactivo` | `MEDICAMENTO_INACTIVO` | Medicamento dado de baja (salvo correcciones) |
   | `MotivoReservado` | `MOTIVO_RESERVADO` | Baja manual con el motivo `CORRECCION` |
   | `MovimientoYaCorregido` | `MOVIMIENTO_YA_CORREGIDO` | El movimiento ya tiene corrección |
   | `MovimientoEsCorreccion` | `MOVIMIENTO_ES_CORRECCION` | Se intenta corregir una corrección |

2. **Servicios** (`apps/inventario/services.py`). Funciones con argumentos solo por nombre. Cada una corre en `transaction.atomic()` y devuelve el `Movimiento` creado:

   ```python
   def registrar_entrada(*, usuario, destino, medicamento, cantidad,
                         origen_entrada, entregado_por, nota="") -> Movimiento: ...
   def transferir(*, usuario, origen, destino, medicamento, cantidad, nota="") -> Movimiento: ...
   def dar_de_baja(*, usuario, origen, medicamento, cantidad, motivo, nota="") -> Movimiento: ...
   def corregir(*, usuario, movimiento, nota="") -> Movimiento: ...
   ```

3. **Bloqueo de saldos sin carreras ni *deadlocks*.** Una función privada asegura que la fila de `existencia` exista y la bloquea:

   ```python
   def _bloquear_saldos(medicamento, *entidades) -> dict[int, Existencia]:
       # 1) Crea las filas que falten sin carrera: INSERT ... ON CONFLICT DO NOTHING
       Existencia.objects.bulk_create(
           [Existencia(entidad=e, medicamento=medicamento) for e in entidades],
           ignore_conflicts=True)
       # 2) SELECT ... FOR UPDATE en orden fijo (entidad_id): dos transferencias
       #    cruzadas (Hogar→Carmen y Carmen→Hogar) no se bloquean mutuamente
       filas = (Existencia.objects.select_for_update()
                .filter(medicamento=medicamento, entidad__in=entidades)
                .order_by("entidad_id"))
       return {f.entidad_id: f for f in filas}
   ```

   Después se valida el saldo con la fila ya bloqueada (`ExistenciaInsuficiente` si no alcanza), se actualizan `saldo` y `actualizado_en` con `save(update_fields=[...])` y se inserta el movimiento, todo en la misma transacción.

4. **Reglas por operación:**
   - **Validaciones previas** (antes de escribir, para dar mensajes claros): cantidad `Decimal` > 0 con máximo 2 decimales, quién entregó de 1 a 150 caracteres, entidades y medicamento activos, motivo distinto de `CORRECCION`, origen ≠ destino. El destino, el medicamento y el motivo se vuelven a leer de la base dentro de la transacción, para que una pantalla abierta antes de un egreso reciba el mensaje y no el error del *trigger*.
   - **Corrección:**

     | Movimiento original | Corrección generada |
     |---|---|
     | `ENTRADA` a X | `BAJA` desde X, motivo `CORRECCION` |
     | `BAJA` desde X | `ENTRADA` a X, sin origen de entrada ni entregado por |
     | `TRANSFERENCIA` X → Y | `TRANSFERENCIA` Y → X |

     La corrección lleva `corrige_a` al original y la misma cantidad y medicamento. Si el saldo ya no alcanza (por ejemplo, la entrada errónea ya se consumió), se lanza `ExistenciaInsuficiente`. Las correcciones quedan exentas de la regla de entidad o medicamento activo.
   - **Carrera en la corrección:** si dos usuarios corrigen el mismo movimiento a la vez, los 2 bloquean las mismas filas de saldo; el segundo, al obtener el bloqueo, vuelve a comprobar si ya hay corrección y recibe `MovimientoYaCorregido`, aunque el saldo ya no alcance. `uq_movimiento_corrige` queda como última barrera, y su `IntegrityError` también se traduce a `MovimientoYaCorregido`. No se usa `select_for_update` sobre `movimiento`: PostgreSQL exige permiso de `UPDATE` para `FOR UPDATE`, y `app_user` no lo tiene.
   - **Los tests corren como `app_user`** (`SET LOCAL ROLE app_user`), igual que en producción, para detectar cualquier operación que necesite un permiso que la aplicación no tiene.

5. **Autorización.** El servicio no decide permisos: las vistas usan `PermissionRequiredMixin` con `inventario.add_movimiento` (sección 2.5). El servicio recibe `usuario` solo para registrar quién hizo el movimiento.

6. **Registro de eventos:** `logger.info("movimiento_registrado", extra={"movimiento_id", "tipo", "usuario_id"})` con `transaction.on_commit` (un movimiento revertido no deja evento), sin nombres de residentes (LFPDPPP). `LOGGING` escribe los `INFO` de `apps` en la salida estándar con esos identificadores (`config/registro.py`). Desde HB-10, por un manejador del logger `apps`: la raíz solo escribe los avisos de las demás bibliotecas.

**Fuera de alcance:** formularios, vistas y plantillas de HU-01 (TK-04), la API V2 y la idempotencia por `Idempotency-Key`. En el MVP el doble envío se resuelve en la pantalla (sección 4.1).

**Criterios de aceptación** (con el mock de la sección 3.4)
- [ ] `registrar_entrada` de 30 dosis de Eutirox a Carmen, origen `FAMILIAR`, entregado por "Rosa Torres": el saldo pasa de 33 a 63 y el movimiento guarda usuario, fecha y hora, origen y quien entregó.
- [ ] `transferir` 10 de Paracetamol del Hogar a Carmen: Hogar 80 → 70, Carmen 14 → 24, y se crea 1 solo movimiento.
- [ ] `transferir` a una entidad sin fila previa de `existencia` la crea con el saldo transferido.
- [ ] `dar_de_baja` de 5 Atorvastatina de María (saldo 1) lanza `ExistenciaInsuficiente` con `disponible = 1`, y no se crea nada.
- [ ] `dar_de_baja` con motivo `CORRECCION` lanza `MotivoReservado`.
- [ ] `transferir` del Hogar al Hogar lanza `MismaEntidad`.
- [ ] `corregir` una entrada errónea de 600 de Metformina de María crea una baja `CORRECCION` de 600 que la referencia. El mock ya trae esa pareja (Movimientos 22 y 23): corregir de nuevo la entrada 22 lanza `MovimientoYaCorregido`, y corregir la baja 23 lanza `MovimientoEsCorreccion`; la corrección se prueba con otra entrada de 600 registrada en el test.
- [ ] Una cantidad de `0.5` se acepta; `0.555` lanza `CantidadInvalida`.
- [ ] **Concurrencia:** 2 bajas simultáneas de 1 Atorvastatina (saldo 1), en hilos con conexiones separadas: una se aplica, la otra lanza `ExistenciaInsuficiente`, y el saldo final es 0.
- [ ] **Sin *deadlocks*:** 20 transferencias cruzadas simultáneas Hogar ↔ Carmen terminan todas, y los saldos finales cuadran.
- [ ] **Atomicidad:** si falla la inserción del movimiento, después de descontar el origen, el saldo del origen no cambia.
- [ ] Después de cada test, `v_conciliacion_existencia` está vacía.

**Pruebas**
- `apps/inventario/tests/test_services.py`: un test por criterio, sobre el mock con los *fixtures* `demo` y `como_app_user` de TK-01.
- `apps/inventario/tests/test_concurrencia.py`: `@pytest.mark.django_db(transaction=True, serialized_rollback=True)` con `threading` y `connection.close()` en cada hilo.
- Un *fixture* `autouse` que verifica la vista de conciliación al terminar cada test del módulo.

**Definición de hecho**
- [ ] Criterios de aceptación cumplidos y definición de hecho común.
- [ ] Cobertura ≥ 90 % en `services.py` y 100 % de las ramas de `exceptions.py`.
- [ ] Ningún otro módulo escribe en `Movimiento` ni en `Existencia`: verificado con `grep` en el PR (solo `services.py`, los tests y las migraciones).
- [ ] *Docstring* de cada función pública con reglas, excepciones y un ejemplo.
- [ ] Los tests de concurrencia corren en CI contra PostgreSQL real, no contra SQLite.

**Riesgos**
- Los tests de concurrencia pueden ser intermitentes: se usan barreras (`threading.Barrier`) para que los hilos arranquen juntos y un tiempo límite por test.
- `select_for_update` exige estar dentro de una transacción: lo garantiza `transaction.atomic()`, y lo verifica un test que llama al helper fuera de una transacción y espera un error.

---

**Ticket 3**

**TK-03 · [Frontend] Pantalla de consulta de existencias con filtros en vivo y diseño para celular**

| Campo | Valor |
|---|---|
| Tipo | Frontend (plantillas Django + Bootstrap 5 + HTMX) |
| Historia | HU-02 |
| Prioridad | Must |
| Estimación | **3 puntos** |
| Rama | `feature/TK-03-pantalla-existencias` |
| Depende de | TK-01. TK-02 para probar con saldos reales; para desarrollar basta con el mock |

**Guía paso a paso:** [`docs/tickets/TK-03-pantalla-existencias.md`](docs/tickets/TK-03-pantalla-existencias.md).

**Contexto.** Es la pantalla que más se usará: responde "¿cuánto le queda a este residente?". Se consulta desde la computadora de la dirección y desde el celular, a pie de anaquel. Será la **página de inicio** después del login.

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Django | 5.2 LTS | `ListView`, `LoginRequiredMixin`, `PermissionRequiredMixin`, formularios, filtro de plantilla propio y la etiqueta `{% querystring %}` (Django 5.1+) |
| Bootstrap | 5.3.9 (de `base.html`, HB-08) | Rejilla *responsive*, tabla en escritorio y `list-group` en el celular, `d-md-none` / `d-md-table` |
| HTMX | 2.0.x, servido desde `static/` | `hx-get`, `hx-trigger` con espera, `hx-target`, `hx-push-url`, `hx-swap-oob`, `hx-indicator` |
| django-htmx | Última estable, fijada en `requirements.txt` | `request.htmx` y `HttpResponseClientRedirect` (**dependencia nueva**) |
| pytest-django | La del proyecto | Tests de selector y de vista (`client`, `CaptureQueriesContext`) |
| pytest-playwright + Chromium | Última estable, fijada en `requirements-dev.txt` | Pruebas de extremo a extremo: búsqueda en vivo, celular y teclado (**dependencia nueva de desarrollo**) |
| Lighthouse (Chrome DevTools) | El del navegador | Accesibilidad ≥ 90 |

1. **Consulta reutilizable** (`apps/inventario/selectors.py`): `buscar_existencias(*, entidad=None, medicamento=None, principio_activo=None, q=None, incluir_sin_saldo=False) -> QuerySet[Existencia]`.
   - `select_related("entidad", "entidad__residente", "medicamento", "medicamento__presentacion")`, para evitar N+1.
   - `q` busca en el nombre comercial y en los principios activos, con la expresión `f_unaccent(lower(...))` de la sección 3.3, para que se usen los índices trigram. El endpoint `GET /existencias` reutilizará esta función.
   - Orden: el Hogar primero (`entidad__tipo`: `HOGAR` < `RESIDENTE`), después el residente por primer apellido, primer nombre, segundo apellido, segundo nombre y la Entidad, todo sin acentos, y después el nombre comercial, la concentración y el `id`. Así, 2 residentes homónimos no intercalan sus renglones y la paginación es estable.

2. **Formulario de filtros** (`apps/inventario/forms.py`, `FiltroExistenciasForm`, por `GET`):

   | Campo | Control | Validación |
   |---|---|---|
   | `entidad` | `select`: "Todos", el Hogar y los residentes. Los egresados o fallecidos aparecen marcados, porque pueden tener sobrantes | Debe existir |
   | `principio_activo` | `select` | Debe existir |
   | `q` | `input type="search"`, `minlength=3`, `maxlength=100` | De 3 a 100 caracteres, recortado |
   | `incluir_sin_saldo` | `checkbox` "Incluir sin saldo" | Booleano |
   | `medicamento` | Oculto. Se llena al tocar el nombre de un medicamento en los resultados | Debe existir |

3. **Vista** (`apps/inventario/views.py`, `ExistenciasView`, `ListView`):
   - `LoginRequiredMixin` + `PermissionRequiredMixin("inventario.view_existencia")`: los 2 grupos pueden consultar.
   - Paginación de 20.
   - Si la petición viene de HTMX (`request.htmx`, de `django-htmx`), responde solo el fragmento `inventario/_resultados.html`. Si no, o si HTMX restaura el historial (`HX-History-Restore-Request`), la página completa `inventario/existencias.html`, así la URL funciona sola, con el botón "Atrás" y al recargar.
   - Las respuestas no se guardan en el navegador (`Cache-Control: no-store` y `historyCacheSize: 0` en HTMX). Con `refreshOnHistoryMiss: true`, "Atrás" recarga la página completa desde el servidor: con sesión muestra la búsqueda anterior, y con la sesión cerrada lleva al login, sin mostrar Existencias. Si la sesión vence durante una búsqueda en vivo, la vista responde `HX-Redirect` al login; en una restauración del historial, la redirección normal. Una página fuera de rango muestra la última.
   - Si `q` tiene 1 o 2 caracteres, responde la cabecera `HX-Reswap: none`, para que la lista no cambie, y muestra el aviso "Escribe al menos 3 caracteres" con `hx-swap-oob`.

4. **Interacción HTMX** en el formulario:

   ```html
   <form hx-get="{% url 'inventario:existencias' %}" hx-target="#resultados"
         hx-trigger="input changed delay:300ms from:#id_q, change, submit"
         hx-push-url="true" hx-indicator="#cargando">
   ```

   - La búsqueda se lanza 300 ms después de dejar de escribir, al cambiar un `select` o el *checkbox*, y con Enter (`submit`: HTMX cancela el envío nativo, así que la página no se recarga).
   - `hx-push-url` mantiene los filtros en la URL, así se puede compartir o guardar.
   - El contenedor `#resultados` tiene `aria-live="polite"`, para que un lector de pantalla anuncie el cambio.
   - Sin JavaScript propio en línea: HTMX se sirve desde `static/`, compatible con la `Content-Security-Policy` de Nginx (sección 2.5).

5. **Diseño *responsive*** (Bootstrap 5):
   - **≥ 768 px:** tabla con Entidad · Medicamento (nombre, presentación y concentración) · Saldo · Último movimiento.
   - **< 768 px:** cada existencia es una tarjeta (`list-group`) con el medicamento en negritas, la entidad debajo y el saldo alineado a la derecha. No hay desplazamiento horizontal.
   - **Formato:** saldo con el filtro propio `dosis` (`10`, `0.5`, `62`, sin ceros sobrantes) y la palabra "dosis"; saldo 0 en gris con la etiqueta "Agotado". Fecha en formato `d/m/Y H:i`, hora de `America/Mexico_City`.
   - **Estado vacío:** "No hay existencias que coincidan con la búsqueda", con el botón "Limpiar filtros".
   - Controles táctiles de al menos 44 × 44 px y etiquetas `<label>` visibles en todos los campos.

6. **Navegación:** la entrada "Existencias" en el menú de `base.html`, y `LOGIN_REDIRECT_URL` apuntando a esta pantalla.

**Fuera de alcance:** el endpoint `GET /api/v1/existencias` (TK-05, que reutiliza el selector), la exportación y los botones de registrar movimientos en cada renglón (llegan con TK-04).

**Criterios de aceptación** (con el mock de la sección 3.4)
- [ ] Como `consulta.demo`, al buscar "losartan" aparecen 3 renglones en este orden: Hogar · Losartán 20, José Luis · Cozaar 32, José Luis · Losartán 10. Hyzaar no aparece.
- [ ] Al filtrar por Carmen Torres Vega aparecen Eutirox 33, Exelon 3 y Paracetamol 14.
- [ ] "paracetamol" con "Incluir sin saldo" muestra Hogar · Paracetamol 80, Hogar · Tempra 0 ("Agotado") y Carmen · Paracetamol 14.
- [ ] "ACIDO" encuentra Aspirina Protect (Hogar 58), sin importar mayúsculas ni acentos.
- [ ] Al escribir "lo" aparece el aviso y la lista anterior no cambia; no se hace la consulta a la base de datos.
- [ ] "ibuprofeno" muestra el estado vacío con "Limpiar filtros".
- [ ] Los resultados se actualizan sin recargar la página, y la URL refleja los filtros. Al abrir esa URL en otra pestaña se ve el mismo resultado.
- [ ] Sin sesión, la pantalla redirige al login y, después de iniciar sesión, vuelve a la consulta.
- [ ] En un viewport de 390 × 844 (celular) no hay desplazamiento horizontal y se ven las tarjetas en lugar de la tabla.
- [ ] Sin N+1: la página hace el mismo número de consultas a la base de datos con 1 resultado que con todas las existencias del mock (13).
- [ ] Con el mock, la respuesta del fragmento tarda menos de 300 ms en el servidor local.

**Pruebas**
- `apps/inventario/tests/test_selectors.py`: los casos de búsqueda anteriores directamente contra `buscar_existencias`.
- `apps/inventario/tests/test_views_existencias.py`:
  - Página completa contra fragmento (cabecera `HX-Request`).
  - `q` corto con `HX-Reswap: none`.
  - Redirección sin sesión.
  - Mismo número de consultas con 1 y con 20 resultados (`django_assert_num_queries`).
- `app/e2e/conftest.py`: el servidor de pruebas (`live_server`) corre como `app_user`.
- `app/e2e/test_existencias.py` (Playwright), sin errores de JavaScript ni violaciones de CSP en la consola:
  - Escribir "losartan" y esperar 3 renglones.
  - Viewport de celular: `document.documentElement.scrollWidth <= window.innerWidth`.
  - Navegación solo con teclado por los filtros.

**Definición de hecho**
- [ ] Criterios de aceptación cumplidos y definición de hecho común.
- [ ] Revisado en Chrome y Firefox de escritorio, y en Chrome de Android (o su emulación) a 390 px.
- [ ] Sin errores en la consola del navegador ni violaciones de la CSP.
- [ ] Lighthouse: Accesibilidad ≥ 90 en la pantalla.
- [ ] Capturas de escritorio y de celular agregadas al PR y a la sección 1.3 del `readme.md`.

**Riesgos**
- Que la búsqueda no use el índice si la expresión del ORM no coincide exactamente con la del índice: se cubre con el test de plan de ejecución de TK-01 aplicado al selector.
- Tablas con nombres largos en el celular: se resuelve con las tarjetas y con `text-break`.

---

**Ticket 4**

**TK-04 · [Frontend] Formularios de entrada, transferencia y baja, e historial de movimientos con corrección**

| Campo | Valor |
|---|---|
| Tipo | Frontend (vistas, formularios y plantillas Django + Bootstrap 5 + HTMX) |
| Historia | HU-01 (EP-02) |
| Prioridad | Must |
| Estimación | **5 puntos** (el backlog lo estimaba en 3; el alcance real son 3 formularios, el historial con la corrección, las acciones en Existencias y los mixins comunes que dejó pendientes TK-03) |
| Rama | `feature/TK-04-formularios-movimientos` |
| Depende de | TK-02 (servicio) y TK-03 (pantalla de Existencias, a la que agrega las acciones por renglón) |
| Bloquea a | TK-07 (los formularios prellenados desde el renglón del conteo) |

**Guía paso a paso:** [`docs/tickets/TK-04-formularios-movimientos.md`](docs/tickets/TK-04-formularios-movimientos.md).

**Contexto.** Es la primera pantalla que **escribe**: hasta ahora los movimientos solo se registraban desde el servicio de TK-02 o el mock. El operador la usa a diario, muchas veces desde el celular, al recibir el medicamento que trae una familia o al dar de baja lo consumido. Cada error debe explicarse junto al campo que lo causó, y un doble clic nunca debe duplicar un movimiento.

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Django | 5.2 LTS | `FormView`, `ListView`, `LoginRequiredMixin`, `PermissionRequiredMixin`, formularios con validación de formato, `messages` y `get_object_or_404` |
| Bootstrap | 5.3.9 (de `base.html`, HB-08) | Formularios (`form-control`, `form-select`, `is-invalid`), tabla en escritorio y `list-group` en el celular |
| HTMX | 2.0.11, servido desde `static/` (TK-03) | `hx-post`, `hx-target="this"` (en la corrección, `hx-target="#correccion"`), `hx-swap="outerHTML"`, `hx-sync="this:drop"` y `hx-disabled-elt` contra el doble envío |
| django-htmx | 1.29.0 (TK-03) | `request.htmx` y `HttpResponseClientRedirect` (`HX-Redirect`, el *Post/Redirect/Get* con HTMX) |
| pytest-django y pytest-playwright | Los del proyecto | Tests de formulario, de vista (`client`, `django_assert_num_queries`) y e2e con doble clic real |

No hay dependencias nuevas ni migraciones: los permisos `add_movimiento` y `view_movimiento` ya los tienen los grupos (TK-01).

1. **Mixins comunes** (`app/apps/vistas.py`, punto de integración 16; pendiente de la revisión acotada de TK-03):
   - `SinCacheMixin`: `never_cache` y `Vary` con `HX-Request` y `HX-History-Restore-Request`.
   - `PaginaToleranteMixin`: una página fuera de rango da la última.
   - `HtmxLoginMixin`: `HX-Redirect` al login si la sesión vence en una petición HTMX.

   `ExistenciasView` los usa sin cambiar su comportamiento, y los usarán TK-07, TK-09 y TK-11.

2. **Formularios** (`apps/inventario/forms.py`). Los campos se llaman como los argumentos del servicio, para que el `campo` de `DatoInvalido` marque el control correcto (punto de integración 10):

   | Formulario | Campos | Validación del formulario (formato) |
   |---|---|---|
   | `EntradaForm` | `destino`, `medicamento`, `cantidad`, `origen_entrada`, `entregado_por`, `nota` | Destino entre el Hogar y los residentes activos; medicamento activo; `origen_entrada` obligatorio y sin opción elegida de antemano; `entregado_por` obligatorio, de hasta 150 caracteres |
   | `TransferenciaForm` | `origen`, `destino`, `medicamento`, `cantidad`, `nota` | El origen puede ser un residente egresado, que cede sus sobrantes; destino activo |
   | `BajaForm` | `origen`, `medicamento`, `cantidad`, `motivo_baja`, `nota` | Motivo obligatorio, sin el reservado `CORRECCION` |
   | `CorreccionForm` | `nota` | Opcional |

   - `cantidad` es un `CantidadField`: solo dígitos ASCII y un punto con hasta 2 decimales, mayor que 0. Rechaza `1_0` y los dígitos de otros alfabetos, que `Decimal` aceptaría (pendiente de TK-02).
   - `nota` es opcional y de hasta 1000 caracteres en los 4 formularios, el `maxLength` del esquema `Nota` de `docs/api/openapi.yaml` (un par de párrafos de una nota operativa). La columna `movimiento.nota` sigue siendo `text`.
   - Las reglas de negocio (saldo suficiente, destino activo, origen distinto del destino) **no** se repiten en el formulario: las aplica `services.py`. Las listas sí se filtran (el destino solo ofrece entidades activas, la baja no ofrece `CORRECCION`) como ayuda de interfaz, y el servicio lo vuelve a validar.
   - La nota cuenta cada salto de línea como 1 carácter, igual que el navegador (`\r\n` se guarda como `\n`).

3. **Vistas** (`apps/inventario/views.py`), sin reglas de negocio:
   - `EntradaView`, `TransferenciaView` y `BajaView` heredan de `RegistrarMovimientoView`, con `PermissionRequiredMixin("inventario.add_movimiento")`.
   - Al guardar llaman al servicio de TK-02 y redirigen al historial de la entidad (*Post/Redirect/Get*): con HTMX, `HX-Redirect`; sin HTMX, `302`.
   - Una excepción del servicio se muestra en su campo (`ExistenciaInsuficiente` y `CantidadInvalida`, por ejemplo un saldo que pasaría de 99999999.99, en `cantidad`; `MismaEntidad` y `EntidadInactiva` en `destino`...), y el formulario responde `200`, porque HTMX 2 no muestra una respuesta `4xx`.
   - El mensaje de éxito, que lleva el nombre del Residente, se guarda en la sesión y no en una cookie (`MESSAGE_STORAGE`).
   - Con HTMX, un error responde solo el formulario.
   - **Prellenado por la URL** (punto de integración 15): `?origen=1&medicamento=5&cantidad=1&nota=...` abre el formulario con esos valores.
   - **"Cancelar" vuelve a donde estaba el usuario:** el parámetro `volver` lleva la URL de la pantalla de origen, con sus filtros y su página (las acciones de cada renglón de Existencias lo agregan). Solo se usa si es una ruta del mismo sitio; si no, o sin `volver` (al entrar desde el menú), "Cancelar" lleva a Existencias. Guardar no cambia: sigue yendo al historial de la entidad.

4. **Historial** (`HistorialView`, `/inventario/movimientos/?entidad=&medicamento=`, permiso `inventario.view_movimiento`, los 2 grupos):
   - Usa el selector `historial_movimientos` (punto de integración 17): movimientos de la entidad como origen o destino, del más reciente al más antiguo, con `tiene_correccion` y sin N+1.
   - Cada renglón muestra la fecha, el tipo, el medicamento, la cantidad con signo (+ entra, − sale), el detalle (quién entregó, de o para quién, el motivo y la nota) y quién lo registró.
   - Las marcas "Corrige #N" y "Corregido" indican las correcciones, y el botón "Corregir" aparece solo si el usuario tiene `add_movimiento`, el movimiento no es una corrección y no tiene una.
   - Paginación de 20.
   - Un filtro de Medicamento inválido se ignora y se conserva la Entidad.
   - **Filtros en vivo**, como en Existencias: al cambiar la Entidad o el Medicamento, HTMX pide solo los resultados y pone los filtros en la URL (`hx-push-url`), sin recargar la página. Sin JavaScript, el botón "Ver" envía el formulario. La vista responde el fragmento solo a HTMX (no a la restauración del historial), y sin sesión, `HX-Redirect` al login.

5. **Corrección** (`CorreccionView`, `/inventario/movimientos/<id>/correccion/`):
   - El `GET` confirma qué se va a registrar ("Se registrará una baja de 300 dosis de Eutirox 100 mcg de Carmen Torres Vega, con motivo Corrección de un movimiento."). El `POST` llama a `services.corregir` y vuelve al historial.
   - Si el movimiento ya se corrigió, o es una corrección, la pantalla lo dice y no ofrece el botón. El servicio lo vuelve a validar.
   - Con HTMX, un error del servicio al confirmar vuelve a dibujar el efecto y el formulario juntos, con el estado actual del movimiento: si otro usuario ya lo corrigió, la pantalla lo dice y no ofrece el botón.
   - "Corregir" lleva `volver` con la URL del historial (con su filtro de Medicamento y su página), y "Cancelar" vuelve ahí; sin `volver`, al historial de la entidad del movimiento.

6. **Rutas** (`apps/inventario/urls.py`):

   | Nombre | Ruta | Permiso |
   |---|---|---|
   | `inventario:entrada` | `/inventario/entradas/` | `add_movimiento` |
   | `inventario:transferencia` | `/inventario/transferencias/` | `add_movimiento` |
   | `inventario:baja` | `/inventario/bajas/` | `add_movimiento` |
   | `inventario:historial` | `/inventario/movimientos/` | `view_movimiento` |
   | `inventario:correccion` | `/inventario/movimientos/<id>/correccion/` | `add_movimiento` |

7. **Acciones en Existencias y menú** (pendiente de TK-03):
   - Cada renglón de la consulta (tabla y tarjetas) tiene "Historial", para los 2 grupos, y "Entrada", "Transferir" y "Baja", solo con `add_movimiento` y prellenados con la entidad y el medicamento. "Entrada" solo aparece si la entidad está activa: un residente egresado no puede recibir.
   - El menú de `base.html` agrega "Historial", "Registrar entrada", "Transferencia" y "Baja", según el permiso.

8. **Diseño:**
   - Los controles miden al menos 44 px (`static/css/app.css`), también la paginación y los botones de la corrección, y no hay desplazamiento horizontal a 390 px.
   - Cada campo tiene su `<label>`, y los campos con error llevan `aria-invalid`, `aria-describedby` hacia el texto del error (con `role="alert"`) y el foco en el primero (`autofocus`), también después de un envío con HTMX.
   - No hay JavaScript propio ni en línea: el doble envío lo resuelven `hx-sync` y `hx-disabled-elt` (ADR-0002).

**Fuera de alcance:**
- Las pantallas del conteo y su botón "Registrar baja/entrada" (TK-07, que usa el prellenado de este ticket).
- La API de escritura (V2).
- La idempotencia por `Idempotency-Key` (V2).
- Una búsqueda de medicamentos con autocompletado en los formularios: con 15 medicamentos basta un `<select>`, y se revisa si el catálogo crece.

**Criterios de aceptación** (con el mock de la sección 3.4; los Gherkin de HU-01)
- [ ] Como `operador.demo`, una entrada de 30 Eutirox para Carmen, origen "Familiar", entregado por "Rosa Torres": el saldo pasa de 33 a 63, el movimiento guarda el usuario, la fecha y hora y "Rosa Torres", y la pantalla lleva al historial de Carmen con el mensaje "Entrada registrada: 30 dosis de Eutirox 100 mcg para Carmen Torres Vega.".
- [ ] Una transferencia de 10 Paracetamol del Hogar a Carmen deja 70 y 24, con un solo movimiento `TRANSFERENCIA`.
- [ ] Una baja de 5 Atorvastatina de María (saldo 1) muestra en el campo "Cantidad" el mensaje "Existencia insuficiente: hay 1 dosis disponible.". No se crea el movimiento y el saldo sigue en 1.
- [ ] Una baja sin motivo marca "Motivo" como obligatorio y no guarda nada.
- [ ] Una transferencia del Hogar al Hogar muestra "El origen y el destino deben ser distintos." en el campo "Para".
- [ ] Un residente egresado no aparece como destino, pero sí como origen de una transferencia o una baja.
- [ ] En el historial de María, #23 dice "Corrige #22", y "Corregir" no aparece en #22 ni en #23. Al corregir una entrada errónea se crea la baja `CORRECCION` que la referencia, el saldo vuelve a su valor y ninguno de los 2 ofrece "Corregir".
- [ ] `consulta.demo` ve las Existencias y el historial sin botones de registrar ni "Corregir". Un `POST` directo a `/inventario/bajas/` responde `403` y no crea el movimiento.
- [ ] Un doble clic en "Guardar" registra un solo movimiento.
- [ ] Sin sesión, cualquier pantalla del ticket lleva al login; si la sesión vence durante un envío con HTMX, la página entera va al login.
- [ ] Las acciones de un renglón de Existencias abren el formulario con la entidad y el medicamento ya elegidos.
- [ ] A 390 × 844 no hay desplazamiento horizontal en los formularios, el historial ni Existencias con las acciones, y cada control mide al menos 44 px.
- [ ] Ninguna pantalla del ticket se guarda en el navegador (`Cache-Control: no-store`), tampoco su redirección al login.
- [ ] Sin N+1: el historial hace el mismo número de consultas con 1 y con 7 movimientos.
- [ ] Después de cualquier secuencia de formularios, `v_conciliacion_existencia` queda vacía.

**Pruebas**
- `test_selectors.py`:
  - El orden y el filtro de `historial_movimientos`.
  - Las marcas de corrección.
  - El N+1.
  - Un `EXPLAIN` `lento` con los índices de movimiento de la consulta c.
- `test_formularios.py`: `CantidadField` con los formatos que rechaza y los que acepta, el motivo obligatorio, sin `CORRECCION`, los destinos activos y la nota de hasta 1000 caracteres.
- `test_views_movimientos.py`: cada escenario de HU-01 por HTTP, como `app_user`. También el `403` de *Solo lectura*, el login sin sesión, el fragmento y el `HX-Redirect` con HTMX, el prellenado y "Cancelar" con `volver` (con filtros, sin `volver` y con una URL de otro sitio).
- `test_views_historial.py`: el historial, el fragmento de los filtros en vivo (y la página completa al restaurar el historial), la corrección con su confirmación y sus 3 errores, los permisos y el `404`.
- `test_views_sin_cache.py`: `no-store` y `Vary` en las 6 pantallas del inventario.
- `test_integracion.py` (se agregan): formulario → servicio → base → Existencias → conciliación.
- `app/e2e/test_movimientos.py`, como `operador.demo` y sin errores de JavaScript ni violaciones de CSP:
  - La entrada.
  - El doble clic.
  - El error sin recargar.
  - La corrección desde el historial.
  - Los filtros del historial en vivo, sin recargar.
  - Las acciones de Existencias, y "Cancelar" de vuelta a la búsqueda.
  - El celular a 390 px.

**Definición de hecho**
- [ ] Criterios de aceptación cumplidos y definición de hecho común.
- [ ] Los tests de TK-03 siguen en verde sin cambiarlos.
- [ ] Cobertura ≥ 90 % de `views.py` y `forms.py` de `inventario`.
- [ ] Revisado en Chrome y Firefox de escritorio, y en Chrome de Android (o su emulación) a 390 px.
- [ ] Sin errores en la consola del navegador ni violaciones de la CSP.
- [ ] Lighthouse: Accesibilidad ≥ 90 en un formulario con errores y en el historial.
- [ ] Los pendientes de TK-04 de `docs/tickets/pendientes.md` atendidos y quitados.
- [ ] Capturas de los formularios, del historial y de las acciones en Existencias, en escritorio y celular, en el PR.

**Riesgos**
- **Que la vista termine con reglas de negocio** (por ejemplo, comparar el saldo antes de llamar al servicio). Se cubre con la revisión del PR: el formulario solo valida formato.
- **Que el doble envío pase si HTMX no carga.** Se cubre con el e2e del doble clic y con la consola sin errores. Sin HTMX el formulario sigue funcionando, pero sin esa protección.
- **Que las acciones por renglón rompan la consulta de TK-03 en el celular.** Se cubre con el e2e a 390 px como `operador.demo`.

---

**Ticket 5**

**TK-05 · [Backend · API] `GET /api/v1/existencias`: consulta de existencias por API, con Problem Details y tests de contrato**

| Campo | Valor |
|---|---|
| Tipo | Backend (API REST de solo lectura con Django REST Framework; sin modelos ni migraciones) |
| Historia | HU-02 (EP-03) |
| Prioridad | Must (completa HU-02 con TK-10); fuera del camino crítico |
| Estimación | **2 puntos**. Reutiliza el selector de TK-03, y la documentación interactiva (Swagger UI) queda fuera (guía, decisión 13) |
| Rama | La de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-05-api-existencias` solo si se empieza desde `main` (`CLAUDE.md`, Git) |
| Depende de | TK-03 (`buscar_existencias`, punto 9) y TK-01 (*fixtures*, punto 7). Según el orden de ejecución (paso 5), va después de que cierren las revisiones de todas las partes de TK-07, no en paralelo: los 2 amplían `test_integracion.py` y `test_selectors.py` de `inventario` (guía de TK-07, secciones 1.1 y 1.2). La guía ya está reconciliada con el cierre de HB-10, parte A (sección 0.5) |
| Bloquea a | TK-10 (`GET /medicamentos`) y TK-08 (`GET /reportes/mensual`), que reutilizan su base y su *helper* (punto 20) |

**Guía paso a paso:** [`docs/tickets/TK-05-api-existencias.md`](docs/tickets/TK-05-api-existencias.md). Se escribió mientras otra sesión implementaba la parte A de HB-10, y su sección 0.5 la reconcilió con ese cierre (`86174c3`) y con los 2 cambios de registro que siguieron (`9dbf793` y `c7c39cb`). El diseño no cambió. Se ajustaron el registro del `500`, que sale sin el mensaje de la excepción (`FormatoConDatos`), la prueba de humo, por el candado del `Makefile`, y el aviso sobre exportar `.env`.

**Avance:** implementado el 2 de diciembre de 2026 (cambio de OpenSpec `tk-05-api-existencias`). Cobertura de `apps/api`: 99.50 %. Hubo una sola desviación de la guía: `LOCALE_PATHS`, porque las traducciones de `rest_framework` cambiaban 5 textos de las pantallas. Queda un caso límite en `pendientes.md`: un `q` demasiado largo que además lleva un carácter nulo da 2 errores del mismo parámetro. El PR #3 lleva la salida de la prueba de humo y el aviso a TK-10 y TK-08. La revisión de `f734e86` se atendió en el cambio `tk-05-ajustes-revision`: una petición mal hecha daba `500` y ahora da `400`. La revisión acotada de `b05a593` se atendió en `ead6d97`. **Cerrado el 2 de diciembre de 2026,** con el CI de `ead6d97` en verde.

**Contexto.** La pantalla de Existencias (TK-03) responde "¿cuánto le queda a este residente?" a las personas. La API responde lo mismo a otro programa, por ejemplo una futura app móvil (V2), con el contrato de `docs/api/openapi.yaml` (ADR-0019). Es la primera de las 3 consultas del MVP: además del *endpoint*, deja lista la base que usarán TK-10 y TK-08, para que las 3 respondan igual (la sesión, los errores, la paginación y los tests de contrato).

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Django REST Framework | La última estable compatible con Django 5.2 (3.16 o posterior), fijada en `requirements.txt` | `ListAPIView`, `Serializer` para la consulta y la respuesta, `SessionAuthentication`, `IsAuthenticated`, `EXCEPTION_HANDLER`, `BasePagination` y `BaseContentNegotiation` (**dependencia nueva**) |
| jsonschema (con `referencing`) | La última estable, en `requirements-dev.txt` | Validar cada respuesta contra el esquema de `openapi.yaml` (JSON Schema 2020-12), con los `$ref` resueltos (**dependencia nueva de desarrollo**) |
| PyYAML | La última estable, en `requirements-dev.txt` | Leer `openapi.yaml` en los tests (**dependencia nueva de desarrollo**) |
| Django | 5.2 LTS | `add_never_cache_headers`, `Http404`, el cliente de pruebas con `enforce_csrf_checks=True` |
| pytest-django | La del proyecto | Tests de vista (`client`, `CaptureQueriesContext`), sin HTTP (`RequestFactory`) y `caplog` |
| Redocly CLI | La del *job* `contrato` | El contrato no cambia: 0 errores y las 2 advertencias de siempre |

1. **App `api`** (`app/apps/api/`, la octava de la sección 2.2), en `INSTALLED_APPS` junto con `rest_framework`, y el bloque `REST_FRAMEWORK` en `config/settings/base.py`:
   - La misma sesión de Django que las pantallas (`SesionDjango`) y el permiso `IsAuthenticated`: los 2 grupos consultan (sección 4.2).
   - Solo `JSONRenderer`, `JSONParser` y una negociación que siempre responde JSON (`SoloJson`): sin API navegable, sin `?format=` y sin `406`.
   - `COERCE_DECIMAL_TO_STRING: False`: el saldo sale como número JSON, como pide el esquema `Saldo`.
   - `EXCEPTION_HANDLER`: `apps.api.errores.manejador_de_errores`.
   - `LOCALE_PATHS` con las traducciones de Django: sin ellas, las de `rest_framework` cambian 5 textos en las pantallas ("Este campo es obligatorio." pasaría a "Este campo es requerido.").

2. **Errores** (`apps/api/errores.py`). Toda excepción sale como Problem Details (RFC 9457), con `application/problem+json`, el `type`, el `title` y el `code` de la sección 4.4:

   | Excepción | Respuesta |
   |---|---|
   | `ValidationError` | `400 VALIDACION`, con `errores[]` (`campo`, `codigo`, `mensaje`) y "La petición tiene N error(es) de validación." |
   | `NotAuthenticated` | `401 NO_AUTENTICADO`, "Inicie sesión para continuar.", con `WWW-Authenticate` |
   | `PermissionDenied`, de DRF o de Django | `403 SIN_PERMISO` (ninguna consulta del MVP lo produce; lo traduce para TK-08 y la V2) |
   | `NotFound` y `Http404` | `404 NO_ENCONTRADO`, con el `detail` de la excepción (TK-08) |
   | `MethodNotAllowed` | `405 METODO_NO_PERMITIDO`, con `Allow: GET, HEAD` |
   | `SuspiciousOperation` y `BadRequest`, de Django (por ejemplo, más de 1000 parámetros) | `400 VALIDACION`, "La petición no es válida.", sin `errores[]` |
   | Cualquier otra | `500 ERROR_INTERNO`, "Ocurrió un error inesperado. Referencia 7c1e2d.", sin detalles internos; el registro lleva la traza y la misma referencia |

   Los códigos de DRF se traducen a los de `ErrorCampo`: `required` y `null` → `CAMPO_REQUERIDO`, `blank` → `CAMPO_VACIO`, `invalid` y `max_string_length` → `TIPO_INVALIDO`, `min_value` y `max_value` → `VALOR_FUERA_DE_RANGO`, `min_length` y `max_length` → `LONGITUD_INVALIDA`, `invalid_choice` → `OPCION_INVALIDA`, y cualquier otro → `FORMATO_INVALIDO`.

3. **Consulta y paginación** (`apps/api/serializers.py` y `paginacion.py`):
   - `ConsultaExistencias` valida `entidad_id`, `medicamento_id` y `principio_activo_id` (enteros de 1 a 2^63 − 1), `q` (de 3 a 100 caracteres **después de quitar mayúsculas y acentos**, pendiente de TK-03), `incluir_sin_saldo`, `pagina` (desde 1) y `por_pagina` (de 1 a 100, 20 por omisión). Todos los errores van en un solo `400`, y con uno solo no se consulta la base.
   - `PaginacionHogar` responde `{total, pagina, por_pagina, resultados}`. Una página después de la última da `resultados` vacíos con el `total`, sin consultarla.

4. **Vista** (`apps/api/views.py`, `ExistenciasApi`, una `ListAPIView` con `ConsultaApiMixin`):
   - Solo `GET` y `HEAD`. Cualquier otro método responde `405` **antes de autenticar**: con o sin sesión, y sin pedir el token CSRF.
   - Llama a `buscar_existencias` (punto 9) con los ids, así devuelve los mismos renglones y en el mismo orden que la pantalla.
   - `Cache-Control: no-store` en todas las respuestas de la vista, también en los errores (ADR-0021).
   - La respuesta tiene la forma exacta de `Existencia`: `entidad` (`id`, `tipo`, `nombre`, `activa`, punto 11), `medicamento` (`id`, `nombre_comercial`, `presentacion`, `concentracion`), `saldo` y `actualizado_en` en la hora del hogar (`-06:00`).
   - Ruta `/api/v1/existencias`, sin barra final, como el contrato (`api:existencias`).

5. **Tests de contrato** (sección 4.7). `app/pruebas.py` suma `validar_contrato(respuesta, *, ruta, metodo="get")`, que lee `openapi.yaml`, resuelve sus `$ref` y comprueba el código HTTP declarado, el `Content-Type` y el esquema. También suma `validar_problema` (un error que ninguna operación declara, como el `405` de `POST`) y `validar_esquema`. `web` monta `./docs/api` en `/docs/api`, de solo lectura, para que `dtest` encuentre el contrato. En el CI, el *checkout* ya lo trae.

6. **Decisiones** (guía, sección 0.6). Precisan lo que el contrato deja abierto, sin cambiarlo:
   1. Un id que no existe da una lista vacía (`200`, `total: 0`), no un `404`.
   2. Un parámetro vacío equivale a omitirlo, y los desconocidos se ignoran.
   3. Un error inesperado, o un *status* que el contrato no tiene, responde `500 ERROR_INTERNO`.
   4. La documentación interactiva con drf-spectacular y Swagger UI (sección 4.7) queda fuera. Necesita servir Swagger UI desde `static/` y una vista sin JavaScript en línea (CSP). Es TK-13, fuera del MVP.
   5. Una ruta desconocida bajo `/api/v1/` responde el `404` HTML de Django, no Problem Details: es un límite aceptado, porque el contrato no declara esas rutas.
   6. Un usuario con sesión y sin grupo consulta la API (`200`), aunque la pantalla le responda `403`: la API pide solo sesión (sección 4.2). Un test lo fija.

**Pendientes que atiende** (`docs/tickets/pendientes.md`, sección TK-05): la validación de `q` antes del selector, también cuando queda vacío al normalizarlo. Los 3 restantes son de la V2 (escritura por API) y pasan a una sección propia al cerrar.

**Fuera de alcance:**
- `GET /api/v1/medicamentos` (TK-10) y `GET /api/v1/reportes/mensual` (TK-08).
- Swagger UI y el esquema generado por drf-spectacular (TK-13).
- Las operaciones V2: autenticación por API, escrituras, `Idempotency-Key` y la traducción de las excepciones de dominio (`ExistenciaInsuficiente`, `ConteoCerrado` y las demás) a `409` y `422`.
- Cambiar `openapi.yaml` o la pantalla de Existencias.

**Criterios de aceptación** (con el mock de la sección 3.4; los casos 1 a 6 y 16 de la sección 4.6 y el Gherkin "La API devuelve lo mismo que la pantalla" de HU-02)
- [x] Sin sesión, `GET /api/v1/existencias` responde `401 NO_AUTENTICADO` en `application/problem+json`, con `WWW-Authenticate` (caso 1).
- [x] Como `consulta.demo` (solo lectura), responde `200` con las 12 Existencias con saldo, en el orden de la pantalla, `total: 12`, `pagina: 1` y `por_pagina: 20` (caso 2). `operador.demo` también consulta.
- [x] `?principio_activo_id=2` (Losartán, con el mock recién cargado; los tests buscan su id por nombre, porque no es fijo entre tests) da `total: 3`: Hogar · Losartán 20, José Luis · Cozaar 32 y José Luis · Losartán 10. Cada renglón tiene exactamente `entidad` (`id`, `tipo`, `nombre`, `activa`), `medicamento` (`id`, `nombre_comercial`, `presentacion`, `concentracion`), `saldo` (número) y `actualizado_en` con `-06:00` (caso 3).
- [x] `?entidad_id=103` da Eutirox 33, Exelon 3 y Paracetamol 14 (caso 4), y `?entidad_id=1&incluir_sin_saldo=true`, `total: 5` con Tempra 0 (caso 5).
- [x] `?q=losartan` da los mismos 3 renglones, sin Hyzaar, y `?q=ACIDO`, Aspirina Protect: sin mayúsculas ni acentos.
- [x] `?q=lo` responde `400 VALIDACION` con `errores = [{campo: q, codigo: LONGITUD_INVALIDA, mensaje: "La búsqueda requiere al menos 3 caracteres."}]` y no consulta `existencia` (caso 6). Lo mismo con un `q` de 3 marcas diacríticas sueltas o de 101 caracteres.
- [x] `entidad_id=abc` da `TIPO_INVALIDO`; `entidad_id=0` y un id mayor que 2^63 − 1, `VALOR_FUERA_DE_RANGO`; `por_pagina=500`, `VALOR_FUERA_DE_RANGO`; `incluir_sin_saldo=quizas`, `TIPO_INVALIDO`. Varios errores a la vez van en un solo `400`, uno por parámetro.
- [x] `?por_pagina=5&pagina=3` da Exelon y Paracetamol de Carmen con `total: 12`; `pagina=4`, `resultados` vacíos con `total: 12`. `entidad_id=999` da `200` con `total: 0`, y un parámetro vacío equivale a omitirlo.
- [x] `POST`, `PUT`, `PATCH`, `DELETE` y `OPTIONS` responden `405 METODO_NO_PERMITIDO` con `Allow: GET, HEAD`, con o sin sesión y sin token CSRF, sin registrar nada (caso 16). `HEAD` responde como `GET`.
- [x] Con los mismos filtros, la API devuelve los mismos renglones que la pantalla, también después de una entrada (prueba de integración, escenario 10).
- [x] Un usuario con sesión y sin grupo consulta la API (`200`), aunque la pantalla le responda `403`, y un `PermissionDenied`, de DRF o de Django, sale como `403 SIN_PERMISO` en Problem Details.
- [x] Todas las respuestas de la vista son JSON aunque `Accept` pida otro tipo, y llevan `Cache-Control: no-store`. Una petición con más de 1000 parámetros responde `400 VALIDACION`. Un error inesperado responde `500 ERROR_INTERNO` sin detalles internos, con una referencia que también está en el registro.
- [x] Cada respuesta de los tests se valida contra `openapi.yaml` (código declarado, `Content-Type` y esquema; el `405` y el `500`, que la ruta no declara, contra `Problema`), y el *helper* rechaza un cuerpo, un código o un tipo que no cumplen.
- [x] Sin N+1: el mismo número de consultas con 1 renglón que con 12, y `v_conciliacion_existencia` vacía al terminar la prueba de integración.

**Pruebas**
- `apps/api/tests/test_views_existencias.py`, por HTTP como `app_user`: los casos 1 a 6 y 16, los parámetros inválidos, los repetidos y más de 1000, la paginación, los saldos como números, el JSON fijo, el `no-store`, el N+1, la comparación con la pantalla, el usuario sin grupo y el `500` con su registro.
- `apps/api/tests/test_errores.py`: el manejador, excepción por excepción, sin HTTP.
- `apps/api/tests/test_contrato.py`: el *helper* de `pruebas.py` rechaza lo que no cumple.
- `apps/inventario/tests/test_selectors.py`: el selector acepta ids (regresión del punto 9).
- `apps/inventario/tests/test_integracion.py`: el escenario 10.
- `config/tests/test_configuracion.py`: los textos de Django en español (`LOCALE_PATHS`).
- `tests/test_compose.py`: `./docs/api` montado de solo lectura en `web`.

**Definición de hecho**
- [x] Criterios de aceptación cumplidos y definición de hecho común.
- [x] La guía reconciliada con el cierre de HB-10, parte A (sección 0.5), antes de implementar.
- [x] Cobertura ≥ 95 % de `apps/api`, con ramas.
- [x] `openapi.yaml` sin cambios y Redocly con 0 errores y las 2 advertencias de siempre.
- [x] La prueba de humo con curl a través de nginx (guía, sección 5), con su salida en el PR.
- [x] El cambio de OpenSpec con la *capability* nueva `api` y el requisito MODIFIED "Servicio web disponible" de `infraestructura` (el montaje de `docs/api`).
- [x] Los pendientes de TK-05 de `docs/tickets/pendientes.md`: el de `q`, atendido y quitado; los 3 de la V2, en su propia sección; el de Swagger UI, en TK-10 (después pasó a TK-13).
- [x] El PR avisa a TK-10 y TK-08 del punto de integración 20.

**Riesgos**
- **Que un test de contrato pase sin probar nada** (un *helper* que acepta cualquier cosa, o un esquema que no se resuelve). Se cubre con `test_contrato.py`, que exige que el *helper* rechace un cuerpo, un código y un tipo que no cumplen.
- **Las trampas de DRF** (`403` en vez de `401`, el `405` detrás del CSRF, `Decimal` como texto, la paginación que recorta en silencio, la API navegable). Cada una tiene su ajuste y su test (guía, sección 0.3).
- **Que la API y la pantalla diverjan.** Se cubre con el mismo selector, sin filtros propios en la vista, y con un test y un escenario de integración que las comparan.
- **Que `openapi.yaml` no se vea desde el contenedor.** Se cubre con el montaje de solo lectura y un error que dice cómo arreglarlo.

---

**Ticket 6**

**TK-06 · [Backend] Servicio de conteos físicos: iniciar, capturar con foto del saldo y cerrar**

| Campo | Valor |
|---|---|
| Tipo | Backend (capa de servicios, selectores y 2 migraciones; sin pantallas) |
| Historia | HU-03 (EP-04) |
| Prioridad | Must, camino crítico (TK-04 → TK-06 → TK-07) |
| Estimación | **5 puntos** (el backlog lo estimaba en 3; el alcance real son 3 operaciones con sus carreras, los selectores que necesita la pantalla, 2 migraciones y los permisos que cambian los conjuntos exactos de `accounts`: comparable a TK-02) |
| Rama | La de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-06-servicio-conteos` solo si se empieza desde `main` (`CLAUDE.md`, Git) |
| Depende de | TK-01 (tablas, *triggers* y *fixtures* de conteos) y TK-02 (el servicio de movimientos con el que se resuelven las diferencias, y su patrón). El código no necesita TK-04, pero va después de él en el camino crítico, y su escenario de integración se suma a los 7 de TK-03 y TK-04 |
| Bloquea a | TK-07 (pantallas del conteo) y, a través de él, TK-11 (conteo impreso) |

**Guía paso a paso:** [`docs/tickets/TK-06-servicio-conteos.md`](docs/tickets/TK-06-servicio-conteos.md).

**Contexto.** El esquema del conteo existe desde TK-01, con sus *triggers* de conteo cerrado, pero nadie lo escribe todavía: el mock es el único que ha creado conteos. Este ticket construye la capa que lo hará, para que TK-07 solo dibuje pantallas. Es el corte con el que la dirección se entera de lo que falta en el anaquel, así que cada regla de HU-03 debe tener su mensaje claro, y ninguna carrera entre 2 usuarios puede acabar en un `500` ni en un conteo cerrado con un renglón de más.

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Python | 3.12 | `Decimal` para las cantidades, `dataclass` para los renglones, `date` para el período |
| Django ORM | 5.2 LTS | `transaction.atomic`, `select_for_update(no_key=True)`, `UniqueConstraint(condition=...)`, `GeneratedField` (la diferencia), `Count(filter=...)`, `QuerySet.explain()`, `transaction.on_commit` |
| PostgreSQL | 17 | Índice único parcial, bloqueo de fila `FOR NO KEY UPDATE` frente al `FOR SHARE` de `tg_detalle_conteo_cerrado`, columna generada, `pg_stat_activity` en las pruebas de espera |
| psycopg | 3.x | Conexiones propias en las pruebas de bloqueo (`conectar_como_app_user` de TK-01) y el diagnóstico `constraint_name` del `IntegrityError` |
| pytest, pytest-django, pytest-cov | Los del proyecto | Tests de servicio, selectores y esquema como `app_user`; `transaction=True` con hilos; `django_assert_num_queries`, `django_capture_on_commit_callbacks` y `caplog` |

No hay dependencias nuevas.

1. **Excepciones** (`apps/conteos/exceptions.py`), todas bajo `ErrorConteo`, con su `code` de la sección 4.4 y el mensaje de HU-03:

   | Excepción | `code` | Cuándo | Mensaje |
   |---|---|---|---|
   | `ConteoEnProceso` | `CONTEO_EN_PROCESO` | La Entidad ya tiene un conteo `EN_PROCESO`; lleva `conteo_id` | "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro." |
   | `ConteoCerrado` | `CONTEO_CERRADO` | Capturar o cerrar un conteo que ya está `CERRADO` | "El conteo #1 está cerrado y ya no se puede modificar." |
   | `ConteoSinRenglones` | `CONTEO_SIN_RENGLONES` | Cerrar un conteo sin renglones | "Captura al menos un medicamento antes de cerrar el conteo." |
   | `CantidadInvalida` | `VALIDACION` (`campo="cantidad_fisica"`) | Cantidad negativa, con más de 2 decimales, no numérica (también `float` y `bool`) o mayor que 99999999.99 | "La cantidad debe ser 0 o mayor." (y uno por cada otra causa) |
   | `DatoInvalido` | `VALIDACION` (con `campo`) | Fechas que no son de calendario, fin anterior al inicio, o un medicamento nuevo en el conteo, sin existencia y dado de baja | "La fecha de fin no puede ser anterior a la de inicio." |

2. **Servicio** (`apps/conteos/services.py`), el único que escribe en `conteo_fisico` y `detalle_conteo` (ADR-0011). Cada función recibe argumentos solo por nombre, corre en `transaction.atomic` y valida con el estado actual de la base:
   - `iniciar_conteo(*, usuario, entidad, periodo_inicio, periodo_fin, nota="")`: valida el período y que no haya otro conteo `EN_PROCESO` de la Entidad. Un residente egresado se puede contar. No crea renglones. Si 2 usuarios lo inician a la vez, `uq_conteo_en_proceso` rechaza al segundo y el servicio traduce su `IntegrityError` a `ConteoEnProceso`.
   - `capturar_renglon(*, conteo, medicamento, cantidad_fisica)`: bloquea la fila del conteo, valida que siga `EN_PROCESO`, toma la **foto** de `existencia.saldo` (0 si la Entidad no tiene fila de ese medicamento) y crea o sobrescribe el renglón. La base calcula la `diferencia`. Recapturar vuelve a tomar la foto.
   - `cerrar_conteo(*, conteo)`: bloquea la fila del conteo, valida que siga `EN_PROCESO` y que tenga al menos un renglón, y lo deja `CERRADO` con `cerrado_en = now()`. No exige que las diferencias estén resueltas.
   - **Un solo bloqueo, siempre el mismo:** `select_for_update(no_key=True)` sobre la fila del conteo, antes de leer su estado. Choca con el `FOR SHARE` de `tg_detalle_conteo_cerrado` (una captura en curso) y con otra captura o cierre, así que el segundo espera, vuelve a leer y recibe la excepción, en vez del error del *trigger*. Como es el único bloqueo, no hay orden que cuidar ni *deadlocks* posibles. `existencia` no se bloquea: el conteo solo la lee.
   - **No ajusta Existencias** (ADR-0015): no escribe en `existencia` ni en `movimiento`, ni llama a `inventario.services`. TK-07 resuelve cada diferencia con un formulario de TK-04, una transacción por movimiento.
   - Registra `conteo_iniciado`, `renglon_capturado` y `conteo_cerrado` con `transaction.on_commit`, solo con identificadores (LFPDPPP).

3. **Selectores** (`apps/conteos/selectors.py`, punto de integración 12), las lecturas que usará la pantalla de TK-07:
   - `renglones_del_conteo(*, conteo)`: los renglones capturados y, si el conteo sigue `EN_PROCESO` según la base (no según la instancia que recibe), los pendientes: los medicamentos con fila de saldo de la Entidad (incluidos los agotados) que aún no tienen renglón. Un pendiente no lleva lo registrado, ni siquiera se lee (**conteo a ciegas** desde el backend). Ordenados por nombre sin acentos. 2 consultas, sin N+1. *(Desde TK-11, un conteo cerrado lista también lo que nadie contó, con lo registrado al cerrar: 3 consultas, y 4 con algo no contado; ver el Ticket 11.)*
   - `listar_conteos(*, entidad=None, estado=None)`: del período más reciente al más antiguo (`ix_conteo_entidad_periodo`), con la Entidad y el usuario cargados y las anotaciones `renglones` y `con_diferencia`.

4. **Migraciones:**
   - `conteos/migrations/0006_permisos_grupos.py` (`RunPython` reversible, el patrón de `inventario/0003`): `view_conteofisico` y `view_detalleconteo` para los 2 grupos, y `add_` y `change_` de los 2 modelos para *Lectura y escritura* (punto de integración 18). Ningún `delete_`. Los conjuntos exactos de `apps/accounts/tests/test_grupos.py`, `test_admin_usuarios.py` y la spec de `accounts` pasan a 10 y 25 permisos.
   - `conteos/migrations/0007_conteo_en_proceso.py` (generada): `uq_conteo_en_proceso`, `UniqueConstraint(fields=["entidad"], condition=Q(estado="EN_PROCESO"))`, que Django crea como el índice único parcial de la sección 3.3. La lista exacta de índices sobre `conteo_fisico.entidad_id` de `test_esquema.py` y de la spec de `conteos` lo suma. Además de la última barrera de la regla, atiende la consulta con la que el servicio busca el conteo abierto de una Entidad (ADR-0018).
   - Los tests de `accounts` que fijan los permisos de los grupos cambian en el mismo PR: las cuentas, los conjuntos por app y la aserción de las apps de los permisos, que suma `conteos`.

5. **Pendientes que atiende** (`docs/tickets/pendientes.md`, sección TK-06): los 6, detallados en la sección 0.4 de la guía. Entre ellos:
   - El `EXPLAIN` de la consulta 2b: con la consulta completa, el predicado de `ix_detalle_con_diferencia` se empareja con `NOT (diferencia = 0)`, como lo escribe Django, y con `diferencia <> 0`, como la sección 3.3. Prueba que el índice sirve, no que el planificador lo elija frente a `ix_detalle_medicamento_conteo`, que también cubre esa consulta.
   - Los 2 riesgos de bloqueo entre la captura y el cierre, que el diseño de un solo bloqueo elimina.

**Fuera de alcance:**
- Las pantallas del conteo, el resaltado de las diferencias, los movimientos del período de un renglón y "Registrar baja/entrada" (TK-07).
- El conteo impreso (TK-11).
- La API de conteos (`/conteos`, V2) y los textos de sus `detail` de ejemplo en `openapi.yaml`, que no coinciden con los mensajes del servicio (pendiente de la API V2).
- Quitar un renglón capturado por error (`DELETE /conteos/{id}/detalles/{medicamento_id}`, V2): en el MVP se recaptura.
- Un selector para la consulta 2b (historial de diferencias de un medicamento): ninguna pantalla del MVP lo usa. El test de su plan usa la consulta completa de la sección 3.3, y elegir entre sus 2 índices con datos reales queda para quien la use (V2).
- El formato estricto de la cantidad contada (solo dígitos ASCII y un punto): lo pone el campo de la captura de TK-07, como `CantidadField` en TK-04.

**Criterios de aceptación** (con el mock de la sección 3.4; los Gherkin de HU-03 que no dependen de la pantalla)
- [x] Como `operador.demo`, un conteo de Carmen del 1 al 31 de octubre de 2026 queda `EN_PROCESO`, y sus renglones son Eutirox, Exelon y Paracetamol, pendientes y sin lo registrado.
- [x] Iniciar otro conteo del Hogar con el conteo 2 en proceso lanza `ConteoEnProceso` con "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro." y `conteo_id = 2`, y no crea nada; para un Residente, el mensaje lleva su nombre ("de Carmen Torres Vega"). Con 2 inicios simultáneos de la misma Entidad, uno se crea y el otro recibe `ConteoEnProceso`, y en la base `uq_conteo_en_proceso` rechaza un segundo conteo en proceso.
- [x] Un conteo cerrado no impide iniciar otro: María, con el conteo 1 cerrado, empieza uno nuevo, y el Hogar también después de cerrar el conteo 2.
- [x] Un período del 31 al 1 de octubre lanza `DatoInvalido` en `periodo_fin` con "La fecha de fin no puede ser anterior a la de inicio." y no crea el conteo; un período de un solo día sí vale.
- [x] Con José Luis egresado, su conteo se crea y lista Cozaar, Donepezilo y Losartán como pendientes.
- [x] Los renglones del conteo 2 son Aspirina Protect y Paracetamol con diferencia 0, Omeprazol con 58 contadas, 59 registradas y −1, y Losartán y Tempra pendientes.
- [x] Capturar 20 Losartán en el conteo 2 da 20 registradas y diferencia 0, y 18 da −2 (sección 2.6).
- [x] Recapturar Omeprazol con 59 da 59 registradas y diferencia 0, en el mismo renglón; si entre las 2 capturas se registró una baja, la foto nueva es la del momento de la recaptura.
- [x] Ventolin, sin existencia de Carmen, se agrega con 2 contadas: 0 registradas y diferencia +2, sin crear su fila de saldo.
- [x] −1 lanza `CantidadInvalida` en `cantidad_fisica` con "La cantidad debe ser 0 o mayor." y no guarda el renglón; 0.5 y 0 se aceptan; un `float` se rechaza.
- [x] Cerrar el conteo 2 lo deja `CERRADO` con la fecha y hora de cierre, y las Existencias del Hogar no cambian. Después, capturar o volver a cerrar lanza `ConteoCerrado`, también con una instancia leída antes del cierre.
- [x] Cerrar un conteo sin renglones lanza `ConteoSinRenglones` con "Captura al menos un medicamento antes de cerrar el conteo." y el conteo sigue `EN_PROCESO`.
- [x] El conteo 1 de María muestra Metformina con diferencia 0 y Atorvastatina con 0 contadas contra 1 registrada (−1); capturar en él lanza `ConteoCerrado`, no el error del *trigger*. Un conteo cerrado no muestra pendientes: el conteo 2 cerrado con Losartán y Tempra sin capturar muestra solo sus 3 renglones. *(Cambia con TK-11 y HU-05: los 2 salen como no contados, con lo registrado al cerrar.)*
- [x] La lista de conteos trae primero el conteo 2 del Hogar y después el conteo 1 de María, y se filtra por Entidad y por estado.
- [x] Una baja de 1 Omeprazol del Hogar con motivo `MERMA` deja el saldo en 58, y el renglón del conteo 2 conserva 59 registradas y diferencia −1.
- [x] *Solo lectura* tiene `view_conteofisico` y `view_detalleconteo` (10 permisos en total), y *Lectura y escritura*, además `add_` y `change_` de los 2 modelos (25), sin ningún `delete_`; los permisos de los grupos son de las apps `catalogo`, `conteos`, `entidades` e `inventario`.
- [x] 2 cierres simultáneos del mismo conteo dan uno bien y un `ConteoCerrado`; una captura que llega durante un cierre espera y recibe `ConteoCerrado`; un cierre que llega durante la captura del primer renglón espera y cierra con ese renglón.
- [x] Ninguna operación del conteo escribe en `existencia` ni en `movimiento`, y `v_conciliacion_existencia` queda vacía después de cada test.
- [x] `migrate conteos 0005` y `migrate` revierten y vuelven a aplicar las 2 migraciones, y `makemigrations --check` no detecta cambios.

**Pruebas**
- `apps/conteos/tests/test_services.py`: cada criterio de arriba que no es de concurrencia ni de permisos, como `app_user`, comparando el mensaje completo. También la nota recortada, las fechas que no son de calendario, el `IntegrityError` de `uq_conteo_en_proceso` traducido (determinista, con `monkeypatch`) y los eventos solo con identificadores.
- `apps/conteos/tests/test_selectors.py`: los renglones del conteo 1, del 2 y de uno nuevo (a ciegas), un conteo cerrado sin pendientes, los pendientes del egresado, la lista con sus filtros y anotaciones, sin N+1, y 2 `EXPLAIN` `lento`: `uq_detalle_conteo` (consulta 2a) e `ix_conteo_entidad_periodo`.
- `apps/conteos/tests/test_concurrencia.py` (`transaction=True` y hilos como `app_user`): 2 inicios y 2 cierres simultáneos, y 2 pruebas deterministas de espera (otra conexión tiene el bloqueo y `pg_stat_activity` confirma que el servicio espera en el `FOR NO KEY UPDATE`), que fallan si se quita el bloqueo.
- `apps/conteos/tests/test_esquema.py` (se agregan): el rechazo de `uq_conteo_en_proceso` y su control, su definición, 2 inserciones en paralelo y el `EXPLAIN` `lento` de la consulta 2b.
- `apps/accounts/tests/test_grupos.py` y `test_admin_usuarios.py`: los conjuntos de 10 y 25 permisos.
- `apps/inventario/tests/test_integracion.py`: el escenario 8, del conteo a la baja que resuelve su diferencia.

**Definición de hecho**
- [x] Criterios de aceptación cumplidos y definición de hecho común.
- [x] Cobertura ≥ 90 % en `services.py` y en `selectors.py` de `conteos`, cada uno por separado, y 100 % de ramas en `exceptions.py` (un umbral por archivo, guía, sección 5).
- [x] Los tests de concurrencia pasan 20 veces seguidas, y las 2 pruebas de espera fallan sin el bloqueo (comprobado y anotado en el PR).
- [x] `sqlmigrate conteos 0007` coincide con el DDL de la sección 3.3, y las 2 migraciones se revierten.
- [x] La prueba de integración (8 escenarios) y los tests de TK-01 a TK-04 siguen en verde.
- [x] Las specs de `conteos` y `accounts` actualizadas en el cambio de OpenSpec (los requisitos MODIFIED de la lista de índices y de los permisos).
- [x] Los pendientes de TK-06 de `docs/tickets/pendientes.md` atendidos y quitados; los que deja, con su destino.
- [x] El PR avisa a TK-07 de los puntos de integración 12 y 18.

**Riesgos**
- **Que un cierre y una captura simultáneos acaben en un `500`** (el *trigger* rechaza la captura) o en un conteo cerrado sin el renglón que se estaba guardando. Se cubre con el bloqueo de la fila del conteo antes de leer su estado, y con las 2 pruebas deterministas de espera.
- **Que la pantalla muestre lo registrado de un pendiente** y el conteo deje de ser a ciegas. Se cubre desde el backend: el selector no lo lee, y un test exige `None`.
- **Que alguien "ajuste" el saldo desde el conteo** para ahorrar un paso. Se cubre con ADR-0015, con el `git grep` de la verificación y con `test_el_conteo_no_escribe_en_el_inventario`.
- **Que los permisos nuevos rompan tests de `accounts`** que fijan conjuntos exactos. Se cubre actualizándolos en el mismo cambio (lección de TK-01).

---

**Ticket 7**

**TK-07 · [Frontend] Pantallas del conteo físico: lista, captura a ciegas, diferencias, resolución y cierre**

| Campo | Valor |
|---|---|
| Tipo | Frontend (vistas, formularios y plantillas Django + Bootstrap 5 + HTMX), con un cambio menor de backend en un selector de TK-04 |
| Historia | HU-03 (EP-04) |
| Prioridad | Must, camino crítico (TK-04 → TK-06 → TK-07, la cadena más larga) |
| Estimación | **5 puntos** (como TK-04: 7 pantallas, 5 formularios y los 12 pendientes que le dejaron TK-04 y TK-06). Su código de referencia ronda las 700 líneas de Python, así que se entrega en **2 partes**, cada una con su cambio de OpenSpec, su commit y su revisión adversarial: lectura (lista, detalle de solo lectura y movimientos del período, sin escribir en los conteos; ≈ 2 puntos) y captura (iniciar, captura, agregar, resolución y cierre; ≈ 3 puntos). Guía, sección 0.6 |
| Rama | La de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-07-pantallas-conteo` solo si se empieza desde `main` (`CLAUDE.md`, Git) |
| Depende de | TK-04 (formularios prellenados, *mixins* e historial: puntos 15 a 17) y TK-06 (servicio, selectores y permisos: puntos 12 y 18), los 2 cerrados. Según el orden de ejecución (paso 5), se implementa después de HB-10, parte A |
| Bloquea a | TK-11 (conteo impreso, punto 19) |

**Guía paso a paso:** [`docs/tickets/TK-07-pantallas-conteo.md`](docs/tickets/TK-07-pantallas-conteo.md). Se escribió antes de que cerrara TK-06 y quedó reconciliada con su cierre (`24c6695`, `231fdb1` y `e805caf`; sección 0.5 de la guía). Después atendió la revisión adversarial de `f064942`: la captura sin reemplazar el campo, ADR-0028, el CSRF y el `EXPLAIN` del período, el menú medido y la entrega en 2 partes. Y la revisión acotada de `5e7d800`: agregar con HTMX redirige sin el ancla del renglón, iniciar pasa a la parte de captura (la de lectura no escribe en los conteos), el aviso de conexión se limita a la captura y "Ya registrado" no cuenta los Movimientos corregidos. Y la de `77be9b3`: la marca de pendiente va en el resultado del renglón (igual en las 2 partes), el aviso reconoce la captura aunque la respuesta reemplace el `<form>`, y la parte 1 tiene su propio código de partida.

**Avance:** las 2 partes están hechas (1 de diciembre de 2026). La parte 1 (`tk-07-pantallas-conteo-lectura`) trajo la lista, el detalle de solo lectura, los Movimientos del período, `desde` y `hasta` en `historial_movimientos`, el foco del error general en TK-04 y el menú con "Registrar" y "Conteos". La parte 2 (`tk-07-pantallas-conteo-captura`) trajo iniciar, la captura a ciegas, agregar, "Registrar baja/entrada" con "Ya registrado", el cierre, el aviso de conexión, los mensajes de error en rojo, los 8 `POST` con CSRF real y el escenario 9. Se entregó en una sola parte, aunque pasó de ≈ 440 a unas 540 líneas de Python, por decisión del dueño del producto. Sus desviaciones de la guía están en la sección 0.6 de la guía.

**Contexto.** TK-06 dejó listo el servicio del conteo, pero solo el mock y los tests lo usan. Este ticket le pone pantallas, para que el operador cuente frente al anaquel con el celular en la mano. La regla que más cuida es el conteo a ciegas: un pendiente nunca muestra lo registrado, así el número contado no se acomoda a lo que dice el sistema. Además, cada renglón se guarda al salir del campo, para no perder lo capturado si el operador se interrumpe.

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Django | 5.2 LTS | `ListView`, `FormView`, `TemplateView`, `LoginRequiredMixin`, `PermissionRequiredMixin` (con 2 permisos en la captura), formularios con validación de formato, `messages`, filtros de plantilla propios |
| Bootstrap | 5.3.9 (de `base.html`, HB-08) | Cuadrícula (`row`, `col-md-*`) para los renglones, `list-group`, tabla y tarjetas en la lista, *badges* de la diferencia, el desplegable "Registrar" del menú y `navbar-expand-xl` |
| HTMX | 2.0.11, servido desde `static/` (TK-03) | `hx-post` con `hx-trigger="change, submit"` (guardar al salir del campo), `hx-sync="this:queue last"` (la última captura de un renglón), `hx-target="#resultado-N"` (al guardar no se reemplaza el campo), `HX-Retarget` y `hx-swap-oob` (el error y su corrección), los eventos `htmx:sendError` y `htmx:responseError` (el aviso de conexión), `hx-get` de los movimientos del período y de los filtros en vivo, `hx-sync="this:drop"` y `hx-disabled-elt` en iniciar, agregar y cerrar |
| django-htmx | 1.29.0 (TK-03) | `request.htmx`, `HttpResponseClientRedirect` (vía `FormularioHtmxMixin`), `retarget` y `reswap` |
| pytest-django y pytest-playwright | Los del proyecto | Tests de formulario, filtros, vista (`client`, `Client(enforce_csrf_checks=True)`, `django_assert_num_queries`) y e2e con Tab entre campos, 390 px y el foco |

No hay dependencias nuevas ni migraciones: los permisos los dio TK-06 (`conteos/0006_permisos_grupos`). La captura sigue [ADR-0028](docs/adr/0028-captura-del-conteo-en-linea.md), que supersede en parte a ADR-0002 en 2 puntos: cuadrícula por renglón en lugar de tabla y tarjetas, y guardado sin PRG.

1. **Piezas comunes** (punto 16, *refactor* en verde): `FormularioHtmxMixin` y `url_segura` pasan de `inventario/views.py` a `app/apps/vistas.py`, sin cambios.

2. **Formularios** (`apps/conteos/forms.py`). Validan solo el formato, y sus campos se llaman como los argumentos del servicio (punto 12):

   | Formulario | Campos | Validación del formulario |
   |---|---|---|
   | `IniciarConteoForm` | `entidad`, `periodo_inicio`, `periodo_fin`, `nota` | La Entidad, entre el Hogar y todos los residentes (los egresados, marcados); las fechas, de calendario; la nota, con `campo_nota()` de TK-04 (hasta 1000 caracteres y sin `\x00`). Que el fin no sea anterior al inicio lo valida el servicio |
   | `CapturaForm` | `medicamento` (oculto), `cantidad_fisica` | Un formulario por renglón, con `auto_id` propio para que no se repitan los `id` |
   | `AgregarMedicamentoForm` | `medicamento`, `cantidad_fisica` | Solo los activos que no están en el conteo (ayuda de interfaz; el servicio lo vuelve a validar) |
   | `CierreForm` | — | Solo el token y los errores generales |
   | `FiltroConteosForm` | `entidad`, `estado` | Los argumentos de `listar_conteos` |

   `CantidadContadaField` acepta solo dígitos ASCII y un punto con hasta 2 decimales, **incluido el 0**. Con −1 da "La cantidad debe ser 0 o mayor.", y rechaza `"1_0"`, `"1e2"` y los dígitos de otros alfabetos, que `Decimal` aceptaría (pendiente de TK-06). Comparte la expresión `FORMATO_CANTIDAD` con `CantidadField` de TK-04.

3. **Vistas** (`apps/conteos/views.py`), sin reglas de negocio. Cada petición llama al servicio una sola vez, y el conteo se lee de la base en cada petición:

   | Nombre | Ruta | Permiso | Qué hace |
   |---|---|---|---|
   | `conteos:lista` | `/conteos/?entidad=&estado=` | `view_conteofisico` | Lista con filtros en vivo y paginación de 20 |
   | `conteos:iniciar` | `/conteos/nuevo/?entidad=` | `add_conteofisico` | Por omisión, del 1 del mes a hoy. `ConteoEnProceso` va al aviso general, con el enlace "Abrir el conteo #2" (`conteo_id`); `DatoInvalido`, a su campo. Al guardar, al detalle (PRG) |
   | `conteos:detalle` | `/conteos/<id>/` | `view_conteofisico` | Encabezado (período en palabras, estado, quién contó, cierre y nota), los renglones de `renglones_del_conteo`, agregar y "Cerrar conteo" |
   | `conteos:captura` | `/conteos/<id>/renglones/` (POST) | `add_detalleconteo` y `change_detalleconteo` | Con HTMX responde solo el resultado del renglón y no reemplaza el campo; un error responde el `<form>` en su lugar (`HX-Retarget`) y el foco vuelve al campo; sin HTMX, `302` al renglón. `ConteoCerrado` (otro usuario lo cerró) lleva al detalle con el mensaje. Un `GET` (el `next` del login) redirige al detalle |
   | `conteos:agregar` | `/conteos/<id>/renglones/nuevo/` | Los mismos | Un Medicamento no registrado; al guardar, al detalle (PRG; con HTMX, sin el ancla del renglón, para que la página se recargue) |
   | `conteos:cierre` | `/conteos/<id>/cierre/` | `change_conteofisico` | Confirmación con lo contado y su cifra (así se ve si la última captura no llegó), lo que tiene diferencia, lo registrado contra cada diferencia y lo que queda sin contar, y "Las Existencias no cambian"; `ConteoSinRenglones` y `ConteoCerrado` van en el aviso general |
   | `conteos:movimientos` | `/conteos/<id>/movimientos/<medicamento_id>/` | `view_conteofisico` y `inventario.view_movimiento` | Los Movimientos de la Entidad y el Medicamento en el período (hasta 50, con el enlace al historial completo); con HTMX, solo la lista, debajo del renglón |

4. **El renglón** (`conteos/_renglon.html`, con `_captura_form.html` y `_resultado.html`), una cuadrícula que en el celular se lee como tarjeta y desde 768 px como tabla, con una fila de encabezados. Es una sola representación, porque cada campo de captura debe existir una vez (ADR-0028). Al guardar solo cambia el resultado: HTMX 2 solo devuelve el foco por `id` y descarta la petición en cola de un elemento reemplazado, así que reemplazar el campo perdería el foco y la última cifra:
   - **Pendiente:** el campo "Contadas", sin lo registrado ni la diferencia (el `Renglon` no los trae).
   - **Capturado:** contadas, registradas y la diferencia con signo, color y palabra: "−1 · Faltante" en rojo, "+2 · Sobrante" en amarillo y "0 · Cuadra" en verde.
   - **Con diferencia:** "Movimientos del período" y, con `add_movimiento`, "Registrar baja" (faltante) o "Registrar entrada" (sobrante, solo si la Entidad y el Medicamento están activos). Abren el formulario de TK-04 prellenado (punto 15): la baja con la Entidad, el Medicamento, la cantidad y la nota "Diferencia del conteo #N"; la entrada, además, con origen `OTRO` y "Conteo físico #N" como quien la entregó. `volver` hace que "Cancelar" regrese al conteo, y `siguiente`, que guardar también regrese. Con `view_movimiento`, si ya hay una baja (faltante) o una entrada (sobrante) de la Entidad con la nota del conteo, el renglón dice "Ya registrado: #29 (1 dosis)" y "Movimientos registrados: 1 de 1 dosis · completo", o lo que falta o sobra (`movimientos_del_conteo`, nuevo en `conteos/selectors.py`, sin contar los Movimientos ya corregidos), para no resolver 2 veces la misma diferencia. La foto del renglón no cambia.
   - **Un Medicamento dado de baja** lleva la marca "Dado de baja".

   Un conteo cerrado no tiene campos, "Agregar" ni "Cerrar conteo". Sí conserva "Registrar baja/entrada": resolver una diferencia registra un Movimiento y no modifica el conteo.

5. **Movimientos del período** (punto 17): `historial_movimientos` recibe `desde` y `hasta` opcionales, fechas de calendario incluidas y medidas en la hora del hogar. Compara `fecha_hora` con 2 instantes, no `fecha_hora::date`, para que sirvan los índices de la consulta c, y un `EXPLAIN` `lento` por el ORM lo comprueba. Por ejemplo, la baja de las 20:00 del 30 de septiembre (las 02:00 del 1 de octubre en UTC) es de septiembre.

6. **Pendientes de TK-04** que se atienden aquí:
   - El foco del error general: `FormularioBootstrap.solo_errores_generales`, con `role="alert"`, `tabindex="-1"` y `autofocus` en el aviso cuando no hay error de campo, también en las 3 plantillas de TK-04.
   - `test_views_csrf.py`: los 8 `POST` de TK-04 y TK-07 con `Client(enforce_csrf_checks=True)` y el token leído del HTML del `<form>` (del contexto no detectaría un `{% csrf_token %}` olvidado).
   - "Conteos" en el menú. Se midió con Chromium: con 7 entradas, la barra solo cabe en una línea desde 1400 px. Por eso "Registrar entrada", "Transferencia" y "Baja" pasan a un desplegable "Registrar" (con los mismos textos), y con `navbar-expand-xl` la barra queda colapsada por debajo de 1200 px y en una línea desde ahí.
   - Los mensajes de error, en rojo y con `role="alert"`, y un aviso de conexión (`static/js/avisos.js`) cuando una captura no se guarda por la red o el servidor: nombra el renglón, no mueve el foco y se queda hasta que ese renglón se guarda.
   - Las 6 pantallas nuevas en `test_views_sin_cache.py`.

7. **Decisiones** (guía, sección 0.4; la 1 y la 2, confirmadas por el dueño del producto):
   1. ~~Guardar la baja o la entrada que resuelve una diferencia lleva al historial de la Entidad.~~ Supersedida por la revisión manual del 1 de diciembre de 2026: guardar vuelve al conteo (`siguiente`, punto 15).
   2. Un Medicamento dado de baja con saldo 0 sigue como pendiente, marcado, para confirmar que no queda nada.
   3. El detalle usa una cuadrícula y no tabla más tarjetas (ADR-0028).
   4. Se acepta que las 2 consultas de los renglones no sean una lectura consistente: la siguiente petición lo corrige.
   5. La captura de un renglón no sigue PRG ni bloquea el doble envío, porque es idempotente (ADR-0028).
   6. El menú agrupa los 3 registros en "Registrar" y se expande desde 1200 px (medido).
   7. El ticket se entrega en 2 partes.

**Fuera de alcance:**
- El conteo impreso (TK-11), que reutiliza el detalle y sus filtros (punto 19).
- La API de conteos (`/api/v1/conteos`, V2).
- Quitar un renglón capturado (V2): en el MVP se recaptura.
- Marcar una diferencia como "resuelta": el conteo es la evidencia de lo que se encontró, y los Movimientos, de cómo se resolvió (HU-03).
- Las reglas de formato de la cantidad dentro de `conteos/services.py`, que esperan a la API V2 (`pendientes.md`, "API V2").

**Criterios de aceptación** (con el mock de la sección 3.4; los Gherkin de HU-03 que dependen de la pantalla)
- [x] Como `operador.demo`, iniciar un conteo de Carmen del 1 al 31 de octubre de 2026 lleva a su detalle `EN_PROCESO`, con Eutirox, Exelon y Paracetamol pendientes y sin lo registrado.
- [x] Iniciar otro conteo del Hogar muestra "Ya hay un conteo en proceso del Hogar (conteo #2). Ciérralo antes de iniciar otro.", con el enlace al conteo 2, y no crea nada.
- [x] Del 31 al 1 de octubre, "La fecha de fin no puede ser anterior a la de inicio." en "Hasta", sin conteo nuevo. Con José Luis egresado, su conteo se crea y lista Cozaar, Donepezilo y Losartán como pendientes.
- [x] El conteo 2 muestra Aspirina Protect y Paracetamol "0 · Cuadra", Omeprazol 58 contadas, 59 registradas y "−1 · Faltante" en rojo, y Losartán y Tempra pendientes.
- [x] Capturar 20 Losartán al salir del campo, sin recargar la página, muestra 20 registradas y "0 · Cuadra", y el foco no se pierde; 18 da "−2 · Faltante". Recapturar Omeprazol con 59 da "0 · Cuadra" en el mismo renglón. 2 cambios rápidos guardan el último.
- [x] Agregar Ventolin con 2 al conteo de Carmen muestra 0 registradas y "+2 · Sobrante", también con HTMX (la página se recarga con el renglón nuevo y el mensaje).
- [x] −1 muestra "La cantidad debe ser 0 o mayor." en el renglón, con el foco en el campo, y no guarda nada; 0.5 y 0 se guardan; "1_0" y "1e2" se rechazan. Si la captura falla por la red o el servidor, aparece el aviso de conexión.
- [x] Cerrar el conteo 2 pide confirmación, lo deja "Cerrado" con la fecha y hora de cierre, sin campos ni botones de cambio, y las Existencias del Hogar no cambian. Cerrar un conteo sin renglones muestra "Captura al menos un medicamento antes de cerrar el conteo." con el foco en el aviso.
- [x] "Registrar baja" en Omeprazol abre la baja con el Hogar, Omeprazol, 1 y "Diferencia del conteo #2"; "Cancelar" vuelve al conteo, y guardar también (`siguiente`; decisión 1 superada en la revisión manual). Con motivo `MERMA`, el saldo queda en 58, el renglón conserva 59 registradas y −1 y dice "Ya registrado: #29 (1 dosis)" y "Movimientos registrados: 1 de 1 dosis · completo".
- [x] "Movimientos del período" en Omeprazol muestra solo la rotura del 5 de octubre de 2026.
- [x] El conteo 1 de María muestra Metformina "0 · Cuadra" y Atorvastatina 0 contadas, 1 registrada y "−1 · Faltante", su nota y "cerrado el 30 de septiembre de 2026 a las 21:30", sin opciones para editarlo.
- [x] La lista trae primero el conteo 2 del Hogar ("En proceso", del 1 al 15 de octubre de 2026) y después el conteo 1 de María ("Cerrado", del 1 al 30 de septiembre de 2026), y se filtra en vivo por Entidad y por estado.
- [x] `consulta.demo` ve la lista y los conteos con sus diferencias, sin campos ni botones de cambio; un `POST` directo a iniciar, capturar, agregar o cerrar responde `403` y no cambia nada.
- [x] Sin sesión, cada pantalla lleva al login; si la sesión vence durante una captura con HTMX, la página entera va al login y después vuelve al conteo.
- [x] A 390 × 844 no hay desplazamiento horizontal, cada control mide al menos 44 px (también los botones fuera de un formulario), ningún `id` se repite, y el menú queda colapsado por debajo de 1200 px y en una línea desde ahí.
- [x] Ninguna pantalla del ticket se guarda en el navegador (`no-store`), y los 8 `POST` de TK-04 y TK-07 rechazan una petición sin token CSRF.
- [x] Sin N+1 en la lista, el detalle y los movimientos del período, y `v_conciliacion_existencia` vacía después de cada test.

**Pruebas**
- `apps/inventario/tests/test_selectors.py`: `desde` y `hasta`, la frontera de la hora del hogar, el N+1 y el `EXPLAIN` `lento` por el ORM. `apps/conteos/tests/test_selectors.py`: `movimientos_del_conteo`.
- `apps/conteos/tests/test_formularios.py` y `test_templatetags.py`: la cantidad contada, iniciar, agregar, la nota y los filtros de la diferencia y el período.
- `apps/conteos/tests/test_views_lista.py` y `test_views_conteo.py`: cada escenario de HU-03 por HTTP como `app_user`, los permisos, el fragmento HTMX, el conteo a ciegas, la decisión 2 y el N+1.
- `apps/inventario/tests/test_views_csrf.py` (nuevo), `test_views_sin_cache.py` y `test_views_historial.py` (el foco del aviso); `test_views_movimientos.py` (`siguiente` al guardar).
- `test_integracion.py`: el escenario 9.
- `app/e2e/test_conteos.py`: el paso 6 del guion de demo, la captura al salir del campo sin recargar y sin perder el foco, 2 cambios rápidos, el error que vuelve al campo, la pantalla que coincide con la base después de un error, agregar un Medicamento, cerrar sin salir del campo, el aviso de conexión, lo capturado que no se pierde, resolver una diferencia, los movimientos del período, el foco del error general, el celular y el menú en 6 anchos.

**Definición de hecho**
- [x] Criterios de aceptación cumplidos y definición de hecho común.
- [x] Los tests de TK-03, TK-04 y TK-06 siguen en verde (salvo los del aviso de la corrección, que cambian a propósito).
- [x] Cobertura ≥ 90 % de `views.py`, `forms.py` y `templatetags/conteos_extras.py` de `conteos`.
- [ ] Revisado en Chrome y Firefox de escritorio y en Chrome de Android (o su emulación) a 390 px, con el teclado numérico.
- [ ] Sin errores en la consola ni violaciones de la CSP; Lighthouse: Accesibilidad ≥ 90 en el detalle del conteo y en iniciar con un error.
- [x] Las specs de `conteos` e `inventario` actualizadas en los cambios de OpenSpec de las 2 partes y sus 3 rondas de ajustes, con nombres de requisito que no choquen con los de TK-06, y nada que contradiga ADR-0002 fuera de lo que supersede ADR-0028.
- [ ] Cada parte con su commit y su revisión adversarial, sin pasar de ~400 líneas de Python.
- [x] Los 12 pendientes de TK-07 de `docs/tickets/pendientes.md` atendidos y quitados; los que deja, con su destino.
- [ ] El PR avisa a TK-11 del punto 19 y describe la ampliación de los puntos 16 y 17.
- [ ] Capturas de la lista, de la captura con diferencias, del conteo cerrado y de iniciar con el error, en escritorio y celular, en el PR.

**Riesgos**
- **Que la pantalla muestre lo registrado de un pendiente** y el conteo deje de ser a ciegas. Se cubre con el `Renglon` sin cantidades (TK-06) y con tests que exigen que el pendiente no tenga registradas ni diferencia.
- **Que guardar al salir del campo pierda o desordene capturas** (2 cambios rápidos, o el foco que salta a `<body>`). Se cubre con no reemplazar el campo al guardar, con `hx-sync="this:queue last"` y con los e2e del foco y de 2 cambios rápidos. Queda un caso aceptado: después de un error, una cifra escrita mientras viaja la respuesta se descarta, pero la pantalla muestra lo que tiene la base y un e2e lo fija.
- **Que una captura falle sin que se note** (red o servidor). Se cubre con el aviso de conexión y con la confirmación del cierre, que lista lo contado con su cifra.
- **Que una diferencia se resuelva 2 veces, o de más.** Se mitiga con "Ya registrado: #N (x dosis)" y "Movimientos registrados: … de … dosis" en el renglón, que buscan las bajas o entradas con la nota "Diferencia del conteo #N"; un Movimiento corregido no cuenta. Si el usuario cambió la nota, el Movimiento solo se ve en el historial.
- **Que el menú se parta en 2 líneas.** Se midió con Chromium y se cubre con el desplegable "Registrar", `navbar-expand-xl` y su e2e en 6 anchos. El ancho depende de la fuente del sistema: en `ubuntu-latest` (DejaVu Sans) un nombre de 40 caracteres partía "Cerrar sesión", y por eso el botón lleva `text-nowrap` y el nombre se recorta a `10rem` (se reproduce en local instalando `fonts-dejavu-core` en `web`).

---

**Ticket 8**

**TK-08 · [Backend · API] `GET /api/v1/reportes/mensual`: el reporte del mes, con las cifras que usará la pantalla**

| Campo | Valor |
|---|---|
| Tipo | Backend (API REST de solo lectura y consulta a la base; sin modelos, migraciones ni dependencias nuevas) |
| Historia | HU-04 (EP-04) |
| Prioridad | Should; fuera del camino crítico |
| Estimación | **3 puntos**. Eran 2: se sumó 1 por la consulta con el saldo hacia atrás, el año de datos de prueba y las 3 formas de corregir en el mismo mes y en uno posterior |
| Rama | La de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-08-reporte-mensual` solo si se empieza desde `main` (`CLAUDE.md`, Git) |
| Depende de | TK-02 (los Movimientos), TK-05 (la base de la API y el *helper* de contrato, punto 20), TK-07 (`inicio_del_dia`) y TK-01 (*fixtures*, punto 7). Va después de TK-10, ya cerrado: los 2 cambian `apps/api/` (guía, sección 1.1) |
| Bloquea a | TK-09 (la pantalla del reporte, punto 13) |

**Guía paso a paso:** [`docs/tickets/TK-08-reporte-mensual.md`](docs/tickets/TK-08-reporte-mensual.md). Su código se ejecutó antes en una copia del repositorio, con su propia base de pruebas (2 de diciembre de 2026).

**Avance:** implementado el 2 de diciembre de 2026 (cambio de OpenSpec `tk-08-reporte-mensual`), con una desviación de la guía inicial: el contrato suma `TotalDelMes`. La suite sin los e2e: 1334 en verde y 1 omitido; los e2e, 44 en verde. Cobertura con ramas: 100 % de `apps/reportes` y 99.65 % de `apps/api`. Los 9 tests `lento` están en verde: el reporte más lento tardó menos de 0.2 s con 175,200 Movimientos. 3 roturas a propósito hicieron fallar los tests (2, 10 y 2), y el código quedó como estaba. La prueba de humo con curl dio lo esperado. La revisión adversarial no encontró nada grave: se corrigieron los tests y el contrato (`TotalDelMes`), y otras 17 roturas a propósito hicieron fallar los tests. El cambio de OpenSpec se archivó el 3 de diciembre. **Cerrado el 3 de diciembre:** `c66b224`, con el CI en verde (corrida 47052589165: 1313 tests y 44 e2e), las salidas en el PR y las 2 revisiones en un comentario.

**Contexto.** Cada mes, la dirección necesita saber cuánto había, qué entró, qué salió y por qué. Este ticket calcula esas cifras y las da por API. La pantalla y la impresión son TK-09, que usa el mismo cálculo.

**Descripción técnica**

**Tecnologías y librerías** (sin dependencias nuevas)

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| PostgreSQL | 17 | `WITH`, `FILTER` y `array_agg`; los índices `brin_movimiento_fecha` y `uq_movimiento_corrige`, sin cambios |
| Django | 5.2 LTS | `connection.cursor()` con parámetros y el ORM para nombres y orden |
| Django REST Framework | 3.18.3 | `APIView` y `Serializer`, sobre la base de TK-05 |
| `dataclasses`, de Python | 3.12 | Los objetos que devuelve el selector |
| pytest-django | La del proyecto | Tests de selector, de vista y de integración, y el tiempo y el plan (`lento`) |
| jsonschema y PyYAML | 4.26.0 y 6.0.4 | Validar cada respuesta contra `openapi.yaml`, con el *helper* de TK-05 |
| Redocly CLI | La del *job* `contrato` | El contrato solo suma `TotalDelMes`: 0 errores y las 2 advertencias de siempre |

1. **La app `reportes`**, sin modelos. `reporte_mensual(*, anio, mes, entidad_id=None, hoy=None)` está en `selectors.py`, y `MesNoComienza` y `EntidadNoExiste`, en `exceptions.py` (punto 13).
2. **El saldo se calcula hacia atrás:** la Existencia de hoy menos lo que pasó después. Así, el reporte de cada mes no se vuelve más lento con los años.
3. **Todas las cifras salen de una sola consulta SQL,** para que un Movimiento registrado en ese momento no las descuadre. Otras 2 consultas traen los nombres y el orden.
4. **Las correcciones.** Cada renglón lleva `incluye_correcciones` y `correcciones_posteriores`, y el reporte tiene las mismas 2 leyendas para el encabezado de TK-09.
5. **La API** (`apps/api/`). `ConsultaReporteMensual`, los serializers de la respuesta y `ReporteMensualApi`, sobre `ConsultaApiMixin` (punto 20). Ruta `/api/v1/reportes/mensual`, sin barra final y sin paginar.

   | Parámetro | Regla | Código si no se cumple |
   |---|---|---|
   | `anio` | Obligatorio, de 2020 a 2100 | `CAMPO_REQUERIDO`, `TIPO_INVALIDO` o `VALOR_FUERA_DE_RANGO` |
   | `mes` | Obligatorio, de 1 a 12, y que ya haya comenzado | `CAMPO_REQUERIDO`, `TIPO_INVALIDO` o `VALOR_FUERA_DE_RANGO` |
   | `entidad_id` | Opcional, de 1 a 2^63 − 1, y que exista | `TIPO_INVALIDO`, `VALOR_FUERA_DE_RANGO` o `404 NO_ENCONTRADO` |

6. **El contrato:** `openapi.yaml` suma `TotalDelMes`, sin máximo, para las sumas de `LineaReporte`. Los 2 saldos conservan el máximo de `Saldo`.
7. **`_inicio_del_dia` pasa a llamarse `inicio_del_dia`** (`inventario/selectors.py`), porque ya la usan 2 apps.

**Puntos de integración:** provee el 13 y consume el 4, 7, 8, 11 y 20.

**Pendientes que atiende** (guía, sección 0.3): el plan y el tiempo con un año de datos, las correcciones con los servicios reales y la lista de `test_una_sola_busqueda_por_texto`. Los planes del historial y de los conteos salen de este ticket.

**Archivos que crea o cambia** (guía, sección 1): `apps/reportes/` (nueva), `apps/api/` (`serializers.py`, `views.py` y `urls.py`), `inventario/selectors.py` y `settings/base.py`, más los tests de abajo.

**Decisiones** (guía, sección 0.6):
1. El saldo, hacia atrás (decidido por el dueño del producto el 2 de diciembre de 2026).
2. SQL escrito a mano, con los valores como parámetros.
3. `hoy` es un argumento del selector, no un parámetro de la API.
4. Una Entidad que no existe da `404`; una que no tuvo nada en el mes, `200` con la lista vacía.
5. Si el mes no comienza y la Entidad no existe, gana el `400`. El aviso del mes sale cuando los demás parámetros están bien.
6. La API pide solo sesión; `view_movimiento` lo pedirá la pantalla (TK-09).

**Fuera de alcance:**
- La pantalla, el celular y la impresión (TK-09).
- Medir la velocidad del historial y de los conteos: no tienen requisito de tiempo.
- Cambiar `openapi.yaml`, salvo `TotalDelMes`, o crear índices.

**Criterios de aceptación** (con el mock de la sección 3.4; casos 12 a 15 y 17 de la sección 4.6)
- [x] Sin sesión, `401 NO_AUTENTICADO`. Con sesión, los 2 grupos reciben `200`.
- [x] Septiembre de María: Atorvastatina 0 + 30 − 29 = 1 y Metformina 0 + 60 − 58 = 2, las 2 por CONSUMO y sin leyendas (caso 12).
- [x] Octubre de María: Metformina 2 + 660 − 600 = 62, `bajas_por_motivo: { CORRECCION: 600 }` e `incluye_correcciones: true`; Atorvastatina, sin leyendas (caso 13).
- [x] Septiembre sin Entidad: el Hogar, María, José Luis y Carmen, en ese orden. El Hogar tiene Aspirina Protect con 2 de MERMA, Tempra 0 + 24 − 24 = 0 por CADUCIDAD y Paracetamol con 20 enviadas; Carmen, Paracetamol con 20 recibidas.
- [x] Octubre sin Entidad: Losartán del Hogar 30 − 10 = 20 y de José Luis 0 + 10 = 10; Omeprazol 60 − 1 por ROTURA = 59; Tempra no aparece.
- [x] En cada renglón: inicial + entradas + recibidas − enviadas − bajas = final, y la suma de los motivos es igual a las bajas.
- [x] El saldo final del mes en curso es la Existencia de hoy.
- [x] El mes se mide en la hora del hogar: las 23:30 del día 30 es de ese mes; las 00:00 del día 1, del siguiente.
- [x] Una entrada, una baja y una transferencia corregidas en el mismo mes llevan `incluye_correcciones` (la transferencia, en las 2 Entidades). Corregidas en el mes siguiente o 2 meses después, llevan `correcciones_posteriores` en el mes del original. Un renglón puede llevar las 2.
- [x] En el mes en curso, `correcciones_posteriores` siempre es `false`.
- [x] Los Residentes egresados o fallecidos y los Medicamentos dados de baja aparecen si tuvieron saldo o Movimientos.
- [x] `mes=13`, un año fuera de 2020 a 2100, un texto o un parámetro que falta dan su código en un solo `400` y sin calcular el reporte (caso 14). Un mes que aún no comienza da `VALOR_FUERA_DE_RANGO` con "El mes aún no comienza." (caso 17).
- [x] `entidad_id=999` responde `404 NO_ENCONTRADO` (caso 15).
- [x] Cualquier método distinto de `GET` y `HEAD` responde `405`, y todas las respuestas llevan `no-store`.
- [x] Con 175,200 Movimientos, responde en menos de 1 segundo, también el mes más viejo. El mes anterior usa `brin_movimiento_fecha`, y la búsqueda de las correcciones no recorre `movimiento` completo.
- [x] El número de consultas no depende de cuántos renglones haya.
- [x] Después de una entrada, una baja y una transferencia corregida, los renglones con saldo del reporte son los mismos, y en el mismo orden, que dan la API de existencias y la pantalla, y `v_conciliacion_existencia` queda vacía (prueba de integración, escenario 12).

**Pruebas**
- `apps/reportes/tests/test_selectors.py` (nuevo): las cifras, el orden, las fronteras, las correcciones y, con un año de datos, el tiempo y el plan (`lento`).
- `apps/api/tests/test_views_reporte_mensual.py` (nuevo): la API por HTTP, contra `openapi.yaml`, como `app_user`.
- `test_integracion.py`, escenario 12: el reporte, la API de existencias y la pantalla coinciden.
- `apps/catalogo/tests/test_selectors.py`: `reportes/selectors.py` entra en la lista de `test_una_sola_busqueda_por_texto`, porque usa SQL directo, con 1 sola coincidencia permitida.

**Definición de hecho**
- [x] Criterios de aceptación cumplidos y definición de hecho común.
- [x] Los tests `lento` en verde, con su salida y la de los planes en el PR.
- [x] Cobertura ≥ 95 % de `apps/api` y 100 % de `apps/reportes`, con ramas.
- [x] `openapi.yaml` solo con `TotalDelMes` y Redocly con 0 errores y las 2 advertencias de siempre.
- [x] El cambio de OpenSpec `tk-08-reporte-mensual` (`reportes`, nueva, y `api`, ADDED), archivado.
- [x] Los pendientes de TK-08 de `docs/tickets/pendientes.md`, atendidos o movidos.
- [x] La prueba de humo con curl y el aviso del punto 13, en el PR.

**Riesgos**
- **Que una cifra salga mal sin que se note.** Se cubre con el mock, el invariante en cada renglón y cambios malos hechos a propósito (guía, sección 3.5).
- **Que el mes se corte en UTC.** Se cubre con los tests de frontera.
- **Que sea lento en unos años.** Se cubre calculando hacia atrás y con el año de datos.
- **Que la Existencia no cuadre con los Movimientos.** El reporte depende de eso: lo vigila `v_conciliacion_existencia`.

---

**Ticket 9**

**TK-09 · [Frontend] Pantalla del reporte mensual, con su hoja para imprimir y firmar**

| Campo | Valor |
|---|---|
| Tipo | Frontend (una pantalla de solo lectura y su hoja impresa; sin modelos ni migraciones) |
| Historia | HU-04 (EP-04) |
| Prioridad | Should; fuera del camino crítico |
| Estimación | **3 puntos**. Las cifras ya las da TK-08; lo nuevo es la hoja impresa |
| Rama | La de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-09-pantalla-reporte` solo si se empieza desde `main` (`CLAUDE.md`, Git) |
| Depende de | TK-08 (las cifras, punto 13), TK-04 y TK-07 (`apps/vistas.py`, punto 16, y los filtros del conteo, punto 19), TK-01 (*fixtures*, punto 7) y ADR-0029, todos listos |
| Bloquea a | TK-11 (reutiliza la impresión, punto 14) |

**Guía paso a paso:** [`docs/tickets/TK-09-pantalla-reporte.md`](docs/tickets/TK-09-pantalla-reporte.md). Su código se ejecutó antes en una copia del repositorio, con su propia base de pruebas (3 de diciembre de 2026).

**Avance:** implementado el 3 de diciembre de 2026 (cambio de OpenSpec `tk-09-pantalla-reporte`), con un cambio sobre la guía inicial: un mes vacío dice "No hay saldo ni movimientos registrados en el mes.", porque en un mes anterior al uso del sistema pudo haber medicamentos que nadie registró. La suite sin los e2e: 1426 en verde y 1 omitido; los e2e, 66 en verde, medidos con DejaVu Sans. Cobertura con ramas: 100 % de `apps/reportes`. 6 roturas a propósito hicieron fallar los tests, y el código quedó como estaba. El mismo día se hizo la revisión a mano, con buen resultado: la pantalla y la impresión desde un celular real, Firefox, Chrome y una hoja en papel, en blanco y negro. Después, a petición del usuario, el texto de la hoja subió de 9 a 12 pt (guía, decisión 17). La revisión adversarial de `4e4fb29` (PR #3) no encontró bloqueantes y pidió 2 arreglos: la leyenda del renglón se imprimía a 9 pt (ahora, 10.5), y ningún test unía cada título con su cifra. Los 2 están hechos, y lo que no era de este ticket quedó en `docs/tickets/pendientes.md`. La revisión acotada de `6637978` lo dio por aprobable. **Cerrado el 3 de diciembre de 2026:** `4e4fb29` y `6637978`, con el CI en verde (corrida 47211012701) y el cambio de OpenSpec archivado.

**Contexto.** TK-08 ya calcula el reporte del mes. Falta que la dirección lo vea, lo imprima y lo firme. Con este ticket, HU-04 queda completa.

**Descripción técnica**

**Tecnologías y librerías**

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Django | 5.2 LTS | `TemplateView`, `Form`, plantillas y filtros de plantilla |
| HTMX y `django-htmx` | 2.0.11 y 1.29.0 | Cambiar el reporte sin recargar la página |
| Bootstrap | 5.3.9 | Tabla, tarjetas y las clases `d-print-*` |
| CSS de impresión | — | `@page` (carta vertical), `thead` y `tfoot` repetidos en cada hoja |
| JavaScript | — | Un archivo propio que llama a `window.print()` (ADR-0029) |
| pytest-django, Playwright y `pytest-playwright` | Las del proyecto | Tests de vista y e2e, con Chromium |
| **pypdf** (nueva, solo para pruebas) | 7.2.0 | Leer el texto de cada hoja del PDF |

1. **La pantalla** (`apps/reportes/views.py`, `reportes:mensual`, `/reportes/mensual/`). `ReporteMensualView` valida los filtros y llama a `reporte_mensual` (punto 13). Pide `inventario.view_movimiento` y usa `SinCacheMixin` y `HtmxLoginMixin`. Con HTMX responde solo el reporte.
2. **Los filtros:** `mes`, `anio` y `entidad`. Sin mes ni año, abre el mes anterior. Uno inválido, o un mes que aún no comienza, da un aviso y ningún reporte.
3. **El reporte:** tabla en el escritorio y tarjetas en el celular, con las 2 leyendas de correcciones en el renglón y en el encabezado.
4. **La hoja impresa** (punto 14). Todo va en una sola tabla: el encabezado en `thead`, el aviso de confidencialidad en `tfoot` y las firmas en el último renglón. Así, cada hoja lleva el encabezado y el aviso, también la última.
5. **El botón "Imprimir"** (`static/js/impresion.js`), sin JavaScript en línea (ADR-0029).
6. **El menú:** la entrada "Reporte". El nombre del usuario deja de tener un ancho fijo: usa el espacio libre.

**Puntos de integración:** provee el 14 y consume el 4, 7, 8, 11, 13, 16 y 19. Base de datos: nada nuevo. Backend: usa el selector de TK-08, sin cambiarlo. Frontend: la pantalla y la impresión.

**Pendientes que atiende** (guía, sección 0.3): los 3 de la sección TK-09 de `docs/tickets/pendientes.md`: los *mixins* y `no-store`, las 2 leyendas vistas en la pantalla y el recorte del nombre en el menú.

**Archivos que crea o cambia** (guía, sección 1): en `apps/reportes/`, `forms.py`, `views.py`, `urls.py`, `templatetags/` y `templates/`; `apps/entidades/selectors.py` (`hogar()`); `templates/impresion/` (3 piezas para TK-11); `static/css/impresion.css` y `static/js/impresion.js`; `static/css/app.css`, `templates/base.html`, `config/urls.py` y `requirements-dev.txt`; más los tests de abajo.

**Decisiones** (con su número en la guía, sección 0.6; el botón tiene su ADR-0029):
- **2.** La vista no pasa `hoy` al selector. Los tests usan meses que ya terminaron.
- **4.** Un filtro inválido no se ignora: lo que se firma debe ser lo que se pidió. Por eso el formulario lleva `novalidate`.
- **6.** El motivo de una baja se muestra con su descripción ("Consumo / administración"), como en el historial.
- **7.** Encabezado, aviso y firmas, dentro de la tabla.
- **8.** Un mes sin datos también se puede imprimir.
- **9.** El nombre del usuario, sin ancho fijo, en lugar del recorte entre 1200 y 1399 px que proponía el pendiente.
- **11.** pypdf, solo para pruebas.
- **15.** Si la petición de un filtro falla, queda el reporte anterior.
- **17.** El texto de los renglones mide 12 pt; los textos chicos, 10.5 pt.

**Fuera de alcance:**
- Imprimir el conteo y el aviso de un conteo sin cerrar (TK-11).
- Generar PDF o Excel en el servidor (sección 1.2).
- Cambiar el selector, la API u `openapi.yaml`.

**Criterios de aceptación** (con el mock de la sección 3.4)
- [x] Los 2 grupos ven la pantalla. Sin grupo, `403`. Sin sesión, lleva al login y después vuelve al reporte. `POST` responde `405`.
- [x] Septiembre de María: Atorvastatina 0 + 30 − 29 = 1 y Metformina 0 + 60 − 58 = 2, con su motivo.
- [x] Octubre de María: Metformina 2 + 660 − 600 = 62 con "Incluye correcciones", también en el encabezado; Atorvastatina, sin leyendas.
- [x] Una baja corregida el mismo mes lleva "Incluye correcciones". Un Movimiento corregido en un mes posterior lleva "Corregido en un mes posterior". El renglón y el encabezado muestran una, la otra o las 2.
- [x] Septiembre y octubre de todas las Entidades dan las cifras de HU-04, en su orden.
- [x] Un Residente egresado o fallecido lleva su estado junto al nombre.
- [x] La pantalla y `GET /api/v1/reportes/mensual` dan los mismos números.
- [x] Sin filtros, abre el mes anterior de todas las Entidades, medido en la hora del hogar.
- [x] El mes en curso lleva "Saldo a la fecha" con la fecha y la hora. Un mes que aún no comienza da "El mes aún no comienza." y ningún reporte.
- [x] Un mes, un año o una Entidad inválidos dan su aviso y ningún reporte ni botón. Con el año 1999 o vacío, también en el navegador.
- [x] Cambiar un filtro cambia solo el reporte y la URL. "Atrás" y sin JavaScript también funcionan.
- [x] A 390 px se ven tarjetas, sin desplazamiento horizontal, y cada control mide al menos 44 px.
- [x] "Imprimir" abre el diálogo del navegador una sola vez, también después de cambiar un filtro.
- [x] La hoja impresa es carta vertical y usa la tabla, también desde el celular. No muestra el menú, los filtros ni los botones, y no corta columnas. El texto de los renglones mide 12 pt, y ningún texto de la hoja, menos de 10.5 pt.
- [x] En un PDF de varias hojas, cada hoja lleva una vez el encabezado y una vez el aviso. Las firmas salen una sola vez, en la última, también si quedan solas en ella. Ningún renglón se parte, y el nombre de una Entidad no queda solo al final de una hoja.
- [x] La pantalla y la redirección al login llevan `no-store`, y no hay JavaScript ni estilos en línea.
- [x] El número de consultas no depende de cuántos renglones haya.
- [x] El menú muestra "Reporte" a los 2 grupos, y no a un usuario sin grupo. Cabe en una línea desde 1200 px, medido con DejaVu Sans y un nombre de 40 caracteres.
- [x] Una entrada, una baja y una corrección hechas en los formularios salen en el reporte, y su saldo final es la Existencia (prueba de integración, escenario 13).

**Pruebas**
- `apps/reportes/tests/`: `test_formularios.py`, `test_templatetags.py` y `test_views_mensual.py` (nuevos).
- `apps/entidades/tests/test_selectors.py` (nuevo): `hogar()`.
- `e2e/test_reporte.py` (nuevo): filtros, celular, botón, PDF y menú.
- `test_views_sin_cache.py`: 1 pantalla más. `test_integracion.py`: escenario 13.

**Definición de hecho**
- [x] Criterios de aceptación cumplidos y definición de hecho común.
- [x] Cobertura del 100 % de `apps/reportes`, con ramas.
- [x] Los e2e en verde, con DejaVu Sans instalada.
- [x] Revisión a mano: el reporte en un celular y una hoja impresa en blanco y negro, también desde Firefox.
- [x] El cambio de OpenSpec `tk-09-pantalla-reporte` (`reportes`, ADDED, e `inventario`, MODIFIED), archivado.
- [x] Los pendientes de TK-09 de `docs/tickets/pendientes.md`, atendidos.
- [x] El aviso del punto 14 a TK-11, en el PR.

**Riesgos**
- **Que una hoja salga sin encabezado o sin aviso.** Se cubre leyendo el PDF, en 40 largos distintos.
- **Que la hoja salga vacía,** porque mide menos de 768 px. Se cubre con `d-print-table` y su e2e.
- **Que otro navegador imprima distinto.** Los tests solo usan Chromium: por eso se revisa Firefox a mano.
- **Que el menú no quepa con la fuente del CI.** Se cubre midiendo con DejaVu Sans.

---

**Ticket 10**

**TK-10 · [Backend · API] `GET /api/v1/medicamentos`: búsqueda del catálogo por API, con una sola búsqueda por texto**

| Campo | Valor |
|---|---|
| Tipo | Backend (API REST de solo lectura; sin modelos, migraciones ni dependencias nuevas) |
| Historia | HU-02 (EP-03) |
| Prioridad | Must (completa HU-02 con TK-05); fuera del camino crítico |
| Estimación | **1 punto**. Reutiliza la base de TK-05, la búsqueda ya existe y el código de la guía ya se probó. Se revisó al sacar Swagger UI y agregar el error sin lista: no cambia |
| Rama | La de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-10-api-medicamentos` solo si se empieza desde `main` (`CLAUDE.md`, Git) |
| Depende de | TK-05 (la base de la API y el *helper* de contrato, punto 20), TK-03 (la búsqueda que se mueve), HB-05 (los índices, punto 6) y TK-01 (*fixtures*, punto 7), todos cerrados. Según el orden de ejecución (paso 5), va después de TK-05 y antes de la parte B de HB-10 y de TK-08, nunca en paralelo con TK-08: los 2 cambian `apps/api/` (guía, sección 1.1) |
| Bloquea a | TK-13 (fuera del MVP). TK-08 lo espera por el orden, y porque los 2 cambian `apps/api/` (`errores.py` ya le llega con un solo error por parámetro) |

**Guía paso a paso:** [`docs/tickets/TK-10-api-medicamentos.md`](docs/tickets/TK-10-api-medicamentos.md). Su código se ejecutó antes en una copia del repositorio, con su propia base de pruebas (2 de diciembre de 2026).

**Avance:** implementado el 2 de diciembre de 2026 (cambio de OpenSpec `tk-10-api-medicamentos`), sin desviaciones de la guía. Cobertura con ramas: 99.62 % de `apps/api` y `catalogo/selectors.py` juntos, y 100 % de `catalogo/selectors.py` solo. Los tests `lento` están en verde antes (11) y después (13). Las 3 primeras roturas de la guía y las 3 del contrato hicieron fallar los tests, y el código quedó como estaba. La salida de la prueba de humo y el aviso de los puntos 20 y 21 están en el PR #3. La revisión de `2a78ed1` (aprobable, 0 bloqueantes, 0 mayores, 5 menores y 6 detalles) se atendió en el cambio `tk-10-ajustes-revision`: los errores sin campo salen todos, la búsqueda única tiene salvaguardas más amplias y los casos límite de los parámetros tienen test. Con ese cambio, `apps/api` sola tiene 99.57 % de cobertura con ramas. Los detalles 1 y 5 están en `pendientes.md`, "Al tocar el archivo". La revisión acotada de `e230e75` (aprobable, 0 bloqueantes, 0 mayores, 2 menores y 5 detalles) se atendió en `01c6ac2`. **Cerrado el 2 de diciembre de 2026,** con el CI de `01c6ac2` en verde.

**Contexto.** Es la segunda de las 3 consultas de la API. Busca en el catálogo: por ejemplo, `?q=paracetamol` encuentra Paracetamol, y también Tempra, porque ese es su principio activo. La búsqueda por texto ya existe (TK-03), pero vive en `inventario`. Este ticket la mueve a `catalogo`, para que las 3 consultas que la usan compartan el mismo código.

**Descripción técnica**

**Tecnologías y librerías** (sin dependencias nuevas)

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Django | 5.2 LTS | `union()`, `Prefetch` y `select_related` en el selector |
| Django REST Framework | 3.18.3 | `ListAPIView` y `Serializer` para la consulta y la respuesta, sobre la base de TK-05 |
| PostgreSQL | 17 | Los índices trigram (`pg_trgm`) sobre `f_unaccent(lower(...))`, sin cambios |
| pytest-django | La del proyecto | Tests de selector, de vista y de integración, y el plan de ejecución (`lento`) |
| `ast`, de Python | 3.12 | El test que comprueba que hay una sola búsqueda por texto |
| jsonschema y PyYAML | 4.26.0 y 6.0.4 | Validar cada respuesta contra `openapi.yaml`, con el *helper* de TK-05 |
| Redocly CLI | La del *job* `contrato` | El contrato no cambia: 0 errores y las 2 advertencias de siempre |
| Playwright | 1.65.2 | Los e2e que ya existen, sin cambios: prueban la búsqueda en el navegador |

1. **Mover la búsqueda** (`apps/catalogo/selectors.py`, nuevo). `medicamentos_por_texto(q, *, activo=True)` busca por nombre comercial o principio activo. `normalizar()` pasa a `apps/expresiones.py`, e `inventario/selectors.py` la sigue exportando. Existencias da los mismos resultados con el mismo SQL.
2. **El selector.** `buscar_medicamentos` filtra por `q`, `principio_activo`, `tipo`, `presentacion` y `activo`, y ordena por nombre (sin acentos) o por fecha de alta, en los 2 sentidos. El `id` desempata, para que la paginación no repita ni salte renglones.
3. **La API** (`apps/api/`). `ConsultaMedicamentos`, `MedicamentoSerializer` y `MedicamentosApi`, sobre `ConsultaApiMixin` (punto 20). Ruta `/api/v1/medicamentos`, sin barra final. La respuesta tiene la forma exacta de `PaginaMedicamentos`.

   | Parámetro | Regla | Código si no se cumple |
   |---|---|---|
   | `q` | De 3 a 100 caracteres, con el mínimo medido sin acentos; sin carácter nulo | `LONGITUD_INVALIDA` o `FORMATO_INVALIDO` |
   | `principio_activo_id`, `presentacion_id` | Entero de 1 a 2^63 − 1 | `TIPO_INVALIDO` o `VALOR_FUERA_DE_RANGO` |
   | `tipo` | `GENERICO` u `ORIGINAL` | `OPCION_INVALIDA` |
   | `activo` | `true` (por omisión) o `false`. También se aceptan `1`, `0`, `yes` y las demás formas de DRF, como en `incluir_sin_saldo` | `TIPO_INVALIDO` |
   | `orden` | `nombre_comercial` (por omisión) o `creado_en`, con `-` delante para invertirlo | `OPCION_INVALIDA` |
   | `pagina` | Desde 1 (1 por omisión). Una página de más da una lista vacía | `TIPO_INVALIDO` o `VALOR_FUERA_DE_RANGO` |
   | `por_pagina` | De 1 a 100 (20 por omisión) | `TIPO_INVALIDO` o `VALOR_FUERA_DE_RANGO` |

4. **Un error por parámetro.** Si un parámetro falla por 2 motivos, el `400` lleva solo el primero (pendiente de TK-05). Un error de campo sin lista, que hoy rompe el manejador y da un `500`, sale como los demás (TK-08 podría lanzarlo). Los errores anidados siguen siendo de la V2.

**Salvaguardas para que la búsqueda no se vuelva lenta** (guía, sección 0.4). El índice del nombre solo contiene los Medicamentos vigentes. Si al mover el código se pierde el filtro `activo`, los resultados son los mismos, pero PostgreSQL deja de usar el índice.
1. Un test revisa el SQL de las 3 búsquedas. Corre **en cada PR**.
2. Otro revisa el código de todas las apps: hay una sola búsqueda por texto de Medicamentos. Corre **en cada PR**.
3. Un `EXPLAIN` con 5000 Medicamentos comprueba que PostgreSQL elige los 2 índices (`lento`).
4. Los `EXPLAIN` de TK-03 siguen sin cambios (`lento`).
5. La búsqueda se mueve primero, sin cambiar nada más, con los tests de antes en verde y sin editarlos.

**Decisiones** (resumen; la guía las tiene todas en la sección 0.6, con otros números):
1. Swagger UI sale a TK-13, fuera del MVP.
2. Una ruta desconocida bajo `/api/v1/` sigue dando el `404` HTML de Django.
3. Con `activo=false`, la búsqueda por nombre no usa su índice. Es aceptable: el catálogo tiene cientos de Medicamentos.
4. `activo` omitido o vacío es `true`, un filtro que no existe da una lista vacía y un parámetro desconocido se ignora.
5. La prueba de integración suma el escenario 11: las 3 consultas que usan la búsqueda encuentran lo mismo.

**Pendientes que atiende** (`docs/tickets/pendientes.md`, sección TK-10; guía, sección 0.3): un solo error por parámetro, el error de campo sin lista que daba `500`, y el requisito de `catalogo` demasiado largo para `openspec validate --strict`. El `404` HTML de una ruta desconocida se queda igual y Swagger UI sale a TK-13.

**Archivos que crea o cambia** (guía, sección 1): `apps/catalogo/selectors.py` (nuevo); `apps/expresiones.py`, `apps/inventario/selectors.py` y `apps/api/` (`serializers.py`, `views.py`, `urls.py` y `errores.py`), más los tests de abajo y `docs/tickets/integracion.md`.

**Fuera de alcance:**
- Swagger UI y el esquema de drf-spectacular (TK-13).
- `GET /api/v1/reportes/mensual` (TK-08) y las operaciones V2 del catálogo.
- Cambiar `openapi.yaml`, la pantalla de Existencias o la búsqueda del panel `/admin/`.

**Criterios de aceptación** (con el mock de la sección 3.4; casos 7 a 11 de la sección 4.6)
- [x] Sin sesión, `401 NO_AUTENTICADO`. Con sesión, los 2 grupos reciben `200` con los 15 Medicamentos vigentes en orden alfabético, `total: 15`, `pagina: 1` y `por_pagina: 20`.
- [x] `?q=losartan` da Cozaar, Hyzaar y Losartán (caso 7); `?q=paracetamol`, Paracetamol y Tempra (caso 8), y `?q=ACIDO`, Aspirina Protect (caso 9).
- [x] `?tipo=ORIGINAL` da `total: 7` (caso 10). Los filtros por principio activo, presentación y vigencia reducen el resultado.
- [x] Con un Medicamento dado de baja: sin `activo`, con `?activo=` y con `activo=true` no aparece; con `activo=false` sale solo él, también con `q`.
- [x] `orden` acepta `nombre_comercial` y `creado_en`, con `-` delante para invertirlo. Con la misma fecha de alta, manda el `id`.
- [x] `?por_pagina=500` responde `400 VALIDACION` con `VALOR_FUERA_DE_RANGO` (caso 11). Un `q` corto o largo, un `tipo`, un `orden`, un `activo` o un id inválidos dan su código en un solo `400`, con un error por parámetro y sin consultar `medicamento`. Un `q` de 100 caracteres se acepta.
- [x] Un filtro que no existe da `200` con `total: 0` (también un `presentacion_id` de 2^63 − 1), y un parámetro vacío equivale a omitirlo.
- [x] Cada Medicamento tiene la forma exacta del contrato, con sus principios activos por `id` y las fechas con `-06:00`.
- [x] Cualquier método distinto de `GET` y `HEAD` responde `405`, y todas las respuestas llevan `no-store`.
- [x] Existencias (pantalla y API) da lo mismo que antes, con sus tests sin editar.
- [x] Si una rama de la búsqueda pierde `activo` o `f_unaccent(lower(...))`, o si otra app copia la búsqueda, falla un test que corre en cada PR.
- [x] Un error de campo sin lista responde `400 VALIDACION`, no `500`.
- [x] Con 5000 Medicamentos, `buscar_medicamentos` y `buscar_existencias` usan `ix_medicamento_nombre_trgm` e `ix_principio_activo_trgm`.
- [x] Sin N+1: el mismo número de consultas con 1 Medicamento que con 15.
- [x] Después de una entrada de 30 Hyzaar a Carmen, "LOSARTÁN" encuentra Cozaar, Hyzaar y Losartán en las 2 consultas de la API y en la pantalla de Existencias, y `v_conciliacion_existencia` queda vacía (prueba de integración, escenario 11).

**Pruebas**
- `apps/catalogo/tests/test_selectors.py` (nuevo): el selector, las salvaguardas 1 y 2 y el `EXPLAIN` con 5000 Medicamentos. Desde `tk-10-ajustes-revision`, también la forma del SQL con los dados de baja, más formas de copiar la búsqueda y que las 2 consultas usen su resultado.
- `apps/api/tests/test_views_medicamentos.py` (nuevo): la API por HTTP, contra `openapi.yaml`, como `app_user`, con los casos límite de los parámetros (un espacio, repetidos, `activo=yes` y el tope de `por_pagina`).
- `apps/api/tests/test_errores.py`: 3 tests, un error por parámetro, un error sin lista y 2 errores sin campo.
- `apps/api/tests/test_contrato.py`: 1 test. El contrato de la V2 rechaza un Medicamento sin principios activos, con el mensaje del panel.
- `apps/inventario/tests/test_integracion.py`: el escenario 11.
- Los demás tests de `inventario`, `conteos` y `test_views_existencias.py` no cambian: son la prueba de que mover la búsqueda no rompió nada.

**Definición de hecho**
- [x] Criterios de aceptación cumplidos y definición de hecho común.
- [x] Los tests `lento` en verde antes y después, con su salida en el PR (el CI del PR no los corre, y el nocturno no corre en esta rama).
- [x] Cobertura ≥ 95 % de `apps/api` y 100 % de `catalogo/selectors.py`, con ramas.
- [x] `openapi.yaml` sin cambios y Redocly con 0 errores y las 2 advertencias de siempre.
- [x] El cambio de OpenSpec `tk-10-api-medicamentos`: `api` (ADDED y MODIFIED) y `catalogo` (ADDED y MODIFIED).
- [x] Los pendientes de TK-10 de `docs/tickets/pendientes.md`, atendidos y quitados.
- [x] La prueba de humo con curl y el aviso de los puntos 20 y 21, en el PR.

**Riesgos**
- **Que la búsqueda se vuelva lenta sin que se note.** Se cubre con las 5 salvaguardas. Se comprobó rompiendo el código a propósito (guía, sección 0.4).
- **Que `catalogo` e `inventario` se importen uno al otro** y la aplicación no arranque. Se cubre con `normalizar()` en `apps/expresiones.py` y un test.
- **Que un filtro de la API cambie Existencias.** Se cubre con sus tests, que no se editan.

---

**Ticket 11**

**TK-11 · [Frontend + backend] El conteo cerrado impreso, con lo que nadie contó**

| Campo | Valor |
|---|---|
| Tipo | Frontend (la hoja impresa y el botón en el detalle del conteo), con un cambio de backend en un selector (`renglones_del_conteo`: lo que nadie contó en un conteo cerrado). Sin modelos, migraciones, servicios ni pantallas nuevas |
| Historia | HU-05 (EP-04) |
| Prioridad | Could; lo primero que sale si no alcanza el tiempo (sección 5, "Riesgo del plan") |
| Estimación | **3 puntos** (eran 2). Después de las decisiones del 3 de diciembre de 2026, también cambia un selector de TK-06 con su spec y 3 de sus tests, y 2 piezas de la impresión de TK-09 |
| Rama | La de trabajo en curso (hoy `final-project-vmrr`, PR #3); `feature/TK-11-conteo-impreso` solo si se empieza desde `main` (`CLAUDE.md`, Git) |
| Depende de | TK-07 (el detalle del conteo y sus filtros, puntos 16 y 19), TK-09 (la impresión, punto 14), TK-06 (los renglones, punto 12), TK-01 (*fixtures*, punto 7) y ADR-0029, todos cerrados |
| Bloquea a | Ninguno del MVP. La API V2 de conteos usará los renglones del punto 12 |

**Guía paso a paso:** [`docs/tickets/TK-11-conteo-impreso.md`](docs/tickets/TK-11-conteo-impreso.md).

**Avance:** guía escrita el 4 de diciembre de 2026. Su código se ejecutó el mismo día en una copia del repositorio, con su propia base de pruebas: la suite completa, los e2e, el cambio de OpenSpec y las roturas a propósito (10, y 13 después de la revisión), todo en verde; la ejecución corrigió 6 puntos de la guía. El usuario confirmó el criterio de la decisión 2 (un Medicamento que llega después del cierre no sale) y aprobó los 3 puntos. Su revisión adversarial (`a7523cc`: sin bloqueantes, 2 mayores) se atendió el mismo día, con 3 decisiones del usuario (decisiones 8, 12 y 13 de la guía), y todo se volvió a ejecutar en la copia. La revisión acotada de los arreglos (`1c1e742`) fue aprobable, y sus 4 menores se atendieron. **Guía cerrada el 4 de diciembre de 2026.** **Implementado el mismo día** (cambio de OpenSpec `tk-11-conteo-impreso`, con `implementar-ticket`), sin desviaciones de la guía. El rojo salió como dice la guía: 9 en el selector (más 1 lento), 11 de 12 en las vistas, 1 en la integración y los 10 e2e. El verde: la suite sin los e2e, con los lentos, en 1446 y 1 omitido, con 99.2 % de cobertura (`conteos/selectors.py` 100 % y `conteos/views.py` 99 %, con ramas), y los 76 e2e con DejaVu Sans. Las 13 roturas de la sección 3.5 de la guía, más un estilo en línea en la hoja, hicieron fallar su test. La revisión a mano del usuario (4 de diciembre) pasó en sus 5 puntos: el conteo 1 y el 2 en Chromium por HTTPS, el cierre sin contar Losartán ni Tempra, Firefox, un celular real por la red local y una hoja en papel en blanco y negro. Con la impresora apagada, Chrome en Windows a veces no abre el diálogo al pulsar "Imprimir": la consola muestra que `window.print()` sí se llama, y `Ctrl+P` se comporta igual (comprobado por el usuario), así que es del navegador y no de la página. La revisión adversarial del PR (`54fc045`) fue aprobable, con 2 menores y 4 detalles. Sus correcciones (`46aa4fe`: 3 tests de regresión, validados con roturas a propósito, y la medición de la consulta 2d con un año de datos) pasaron una revisión acotada, también aprobable, cuyos hallazgos se atendieron en `2f08a98`, con el CI en verde. El aviso de los puntos de integración 12 y 14 está en el PR. El cambio de OpenSpec se archivó como `2026-12-04-tk-11-conteo-impreso`, con las specs sincronizadas (`conteos`: 39 requisitos y 167 Scenarios). **Cerrado el 4 de diciembre de 2026.**

**Contexto.** Al cierre de mes, quien contó y la dirección firman lo que se encontró en el anaquel. HU-05 lo pide en papel, sin una pantalla nueva: la hoja sale del detalle del conteo, con la impresión de HU-04. Desde el 3 de diciembre de 2026 pide además 2 cosas que el sistema aún no hace: un conteo en proceso no se imprime, y lo que nadie contó dice "No se realizó el conteo" con lo registrado al cerrar, también en la pantalla, porque ninguna cantidad se oculta. Con este ticket, HU-05 y EP-04 quedan completas.

**Descripción técnica**

**Tecnologías y librerías** (ninguna nueva)

| Tecnología | Versión | Uso en este ticket |
|---|---|---|
| Django | 5.2 LTS | El ORM del selector (`Subquery`, `Sum`, `Case` y `When`), plantillas e `{% include ... with %}` |
| PostgreSQL | 17 | La suma de los Movimientos hasta el cierre, por `ix_movimiento_origen_med_fecha` e `ix_movimiento_dest_med_fecha` |
| Bootstrap | 5.3.9 | Las clases `d-print-none`, `d-print-table` y `d-print-block` |
| CSS de impresión | — | `impresion.css` de TK-09 (carta vertical, `thead` y `tfoot` en cada hoja); `.fila-entidad` pasa a `reporte.css` |
| JavaScript | — | `impresion.js` de TK-09, sin cambios (ADR-0029) |
| pytest-django, Playwright, `pytest-playwright` y pypdf | Las del proyecto (pypdf 7.2.0, solo para pruebas) | Tests de selector y de vista; e2e que leen el PDF de verdad |

1. **Lo que nadie contó** (`apps/conteos/selectors.py`, punto 12). `Renglon` suma el campo `no_contado`. En un conteo `CERRADO`, `renglones_del_conteo` agrega los Medicamentos sin renglón con algún Movimiento de la Entidad hasta `cerrado_en`, incluido, con lo registrado al cerrar en `cantidad_sistema`: la suma de lo que llegó menos lo que salió (consulta 2d de la sección 3.3). El estado, el cierre y lo capturado los lee de la base en la misma consulta, no de la instancia ni de una lista leída antes. En proceso, todo sigue como en TK-06: los pendientes, a ciegas.
2. **La pantalla** (`conteos:detalle`, sin URL nueva). Lo no contado dice "No se realizó el conteo" con "Registradas al cerrar", que se lee en todos los anchos, sin campo (también si otro usuario cierra a media petición), sin lo contado y sin "Registrar baja/entrada". Lo ve también quien no puede ver los Movimientos. La confirmación del cierre cuenta como capturado solo lo que tiene cifra.
3. **La hoja impresa** (`conteos/_hoja.html`, punto 14). Una tabla solo para imprimir, porque la pantalla es una cuadrícula (ADR-0028), y solo en un conteo cerrado. En `thead`, el encabezado de `_encabezado.html` con el número, la Entidad, el período, el cierre y "Contó:"; la nota, una vez, en el primer renglón; cada renglón con Medicamento, registradas, contadas y la diferencia con signo y palabra, sin color, o "No se realizó el conteo"; si algo no se contó, un renglón al pie de cada hoja que aclara que esas registradas son las del cierre; las firmas "Contó (nombre y firma)" y "Dirección (nombre y firma)" en el último renglón, y el aviso de confidencialidad en `tfoot`.
4. **El botón "Imprimir"** (`data-imprimir`), solo en un conteo cerrado, para los 2 grupos. Todo el detalle va en `d-print-none`.
5. **Un conteo en proceso no se imprime:** sin botón y sin hoja en el HTML; al imprimirlo desde el navegador, la hoja solo dice "Este conteo no está cerrado: no se puede imprimir." (`d-none d-print-block`).
6. **Las piezas de TK-09:** `_firmas.html` recibe `primera_firma` ("Elaboró (nombre y firma)" por omisión, así el reporte no cambia), y `.fila-entidad` pasa de `impresion.css` a `static/css/reporte.css`, que solo carga el reporte.

**Puntos de integración:** cambia el 12 (un conteo cerrado lista también lo no contado) y el 14 (`primera_firma` y `reporte.css`), y consume el 4, 7, 8, 11, 16 y 19. Base de datos: nada nuevo; los índices de Entidad de la consulta 2c le sirven a la 2d, aunque con el año sintético de los tests `lento` de TK-08 el plan medido usa `brin_movimiento_fecha` (19 ms al final del año; revisión de `54fc045`). Backend: el selector, sin tocar el servicio. Frontend: la hoja, el botón y lo no contado en la pantalla.

**Pendientes que atiende** (guía, sección 0.3): los 10 de la sección TK-11 de `docs/tickets/pendientes.md`: el texto de la firma, el conteo en proceso, "No se realizó el conteo" calculado con los Movimientos, el riesgo de lo que llega después del cierre, lo que HU-05 contradice de TK-06, la estimación, el tamaño de `.badge`, el porqué frente a ADR-0015, `.fila-entidad` y el `hogar` del encabezado. También el de `normalizar` en `conteos/selectors.py` ("Al tocar el archivo").

**Archivos que crea o cambia** (guía, sección 1): `apps/conteos/selectors.py` y `views.py`; `conteos/detalle.html`, `_renglon.html`, `_resultado.html` y `_hoja.html` (nueva); `templates/impresion/_firmas.html`; `static/css/impresion.css` y `reporte.css` (nueva); `reportes/mensual.html`; más los tests de abajo.

**Decisiones** (con su número en la guía, sección 0.6):
- **1.** Lo no contado se calcula con los Movimientos, no se guarda: sin migración, y el resultado no cambia, porque los Movimientos son inmutables (ADR-0012), salvo los milisegundos de la decisión 3. Guardarlo al cerrar exigía cambiar el modelo, el servicio, un *trigger* y los conteos ya cerrados. No contradice ADR-0015: la foto sigue siendo la de lo contado; lo no contado no tiene foto, porque nadie lo contó.
- **2.** La lista de lo no contado sale de los Movimientos hasta el cierre, no de las Existencias de hoy: lo que llega después no sale ("al cierre de mes se cierra con lo que se tiene en mano").
- **3.** El instante del cierre cuenta (`fecha_hora <= cerrado_en`), con la misma línea del tiempo del reporte y del historial.
- **4.** `no_contado` es un concepto nuevo: un pendiente sigue sin lo registrado.
- **5 y 6.** La hoja solo se dibuja en un conteo cerrado; uno en proceso imprime solo el aviso.
- **7 a 9.** La nota, una vez; la diferencia en texto, sin color, y lo no contado con su aclaración al pie de cada hoja (8); lo que se registró para resolver una diferencia no va en la hoja: está en el historial y en el reporte.
- **10 y 11.** `primera_firma` y `reporte.css`.
- **12 y 13** (decisiones del usuario, 4 de diciembre de 2026, con la 8): "Contó:" es quien inició el conteo, porque no se guarda quién capturó cada renglón; lo registrado al cerrar se ve sin el permiso de ver Movimientos, porque es una cifra que se firma, y "Registradas al cerrar" se lee también en el escritorio.

**Fuera de alcance:**
- Guardar lo no contado o cambiar el servicio, los *triggers* o las migraciones de `conteos`.
- Una pantalla o URL nueva; un PDF generado en el servidor (sección 1.2).
- Cancelar un conteo (TK-12) y la API de conteos (V2).

**Criterios de aceptación** (con el mock de la sección 3.4)
- [x] El conteo 1 de María, como `consulta.demo`: "Imprimir" abre el diálogo una sola vez, y la hoja muestra Metformina 2/2 "0 · Cuadra" y Atorvastatina 1/0 "−1 · Faltante", con el encabezado (Hogar, conteo #1, María, del 1 al 30 de septiembre de 2026, cerrado el 30 de septiembre a las 21:30, "Contó: Jorge Salinas Pérez"), la nota y las firmas de quien contó y de la dirección.
- [x] El conteo 2 cerrado sin contar Losartán ni Tempra: los 2 dicen "No se realizó el conteo", con 20 y 0 registradas al cerrar, en la pantalla (a 1280 y a 390 px) y en la hoja, que aclara esa cifra, sin campo ni "Registrar baja/entrada"; ninguna cantidad se oculta.
- [x] Un Medicamento que llega después del cierre no sale, y lo registrado al cerrar no cambia aunque cambie la Existencia; uno registrado en el instante del cierre sí sale.
- [x] Lo que llega y sale por Transferencia cuenta: en un conteo de Carmen sin contar Exelon ni Paracetamol, 3 y 14 registradas al cerrar.
- [x] Una pantalla que leyó el conteo antes de su cierre muestra lo no contado, nunca pendientes con lo registrado; en proceso, los pendientes siguen a ciegas.
- [x] El conteo 2 en proceso no tiene botón ni hoja en el HTML; impreso desde el navegador, a 1280 y a 390 px, el PDF solo dice "Este conteo no está cerrado: no se puede imprimir.".
- [x] La hoja es carta vertical, también desde el celular, sin menú, cuadrícula ni botones, y no corta columnas con cantidades de 8 cifras.
- [x] A 390 px, el detalle del conteo 1 cerrado no tiene desplazamiento horizontal, y "Imprimir" mide al menos 44 px de alto.
- [x] En un PDF de varias hojas, cada hoja lleva una vez el encabezado y el aviso; las firmas salen una vez, en la última, también si quedan solas.
- [x] El texto de los renglones mide 12 pt, y ningún texto de la hoja, menos de 10.5 pt.
- [x] El reporte mensual sigue con "Elaboró (nombre y firma)" y carga `reporte.css`.
- [x] Sin N+1: 3 consultas de los renglones en proceso y 4 cerrado con algo no contado; la misma cantidad de consultas con 3 y con 6 renglones en la hoja. La consulta de lo no contado usa los 2 índices de Entidad de `movimiento`.
- [x] Sin JavaScript ni estilos en línea, y sin `id` repetidos, en el detalle con la hoja.
- [x] Prueba de integración, escenario 14: el cierre desde la pantalla y una entrada posterior desde el formulario; la pantalla y la hoja dicen lo que nadie contó, sin lo que llegó después, y la conciliación queda vacía.
- [x] Quien solo puede ver conteos, sin `inventario.view_movimiento`, ve lo registrado al cerrar en la pantalla y en la hoja.
- [x] Un cierre a media petición no deja campo en lo no contado ni lo cuenta como contado en la confirmación del cierre, y lo capturado nunca sale como no contado.

**Pruebas**
- `apps/conteos/tests/test_selectors.py`: cambian 3 tests de TK-06 (el conteo cerrado, la instancia vieja y el N+1) y se suman 6, entre ellos lo capturado que nunca sale como no contado y el `EXPLAIN` de la consulta 2d (`lento`).
- `apps/conteos/tests/test_views_impresion.py` (nuevo): el botón, la hoja, el aviso, lo no contado, lo que llega después, el N+1, el cierre a media petición, los permisos parciales, la firma del reporte y la CSP.
- `e2e/test_conteo_impreso.py` (nuevo): el botón, el PDF del conteo 1 y del conteo en proceso, lo no contado a 1280 y a 390 px, varias hojas, los tamaños y las columnas.
- `e2e/test_conteos.py` (TK-07): `test_conteo_en_el_celular` recorre también el conteo 1 cerrado y mide "Imprimir" (revisión de `54fc045`).
- `test_integracion.py`: escenario 14. `test_views_sin_cache.py` no cambia: no hay URL nueva.

**Definición de hecho**
- [x] Criterios de aceptación cumplidos y definición de hecho común.
- [x] Cobertura con ramas: 100 % de `conteos/selectors.py` y ≥ 95 % de `conteos/views.py`.
- [x] Los e2e en verde, con DejaVu Sans instalada.
- [x] Revisión a mano: el conteo 1 y el 2 en Chromium y Firefox, desde un celular, y una hoja en papel en blanco y negro.
- [x] El cambio de OpenSpec `tk-11-conteo-impreso` (`conteos`: 3 requisitos ADDED y 3 MODIFIED), verificado y archivado (`2026-12-04-tk-11-conteo-impreso`).
- [x] Los pendientes de TK-11 de `docs/tickets/pendientes.md`, atendidos y quitados.
- [x] El aviso de los puntos 12 y 14, en el PR.

**Riesgos**
- **Que lo no contado salga en la captura a ciegas.** Se cubre leyendo el estado de la base en la misma consulta, con un test que miente con la instancia.
- **Que lo que llegó después del cierre salga en la hoja.** Se cubre con la línea del tiempo de los Movimientos y 3 tests: después, en el instante y un microsegundo antes.
- **Que un Movimiento se inserte con fecha en el pasado.** Cambiaría lo registrado al cerrar de un conteo viejo. La aplicación no puede (la fecha la pone la base, ADR-0011 y ADR-0012); solo `app_owner`, como el mock.
- **Que otro navegador imprima distinto.** Los tests solo usan Chromium: por eso se revisa Firefox a mano.
- **Que un renglón contado salga como no contado** si se guarda mientras otro usuario cierra. Se cubre excluyendo lo capturado en la misma consulta de lo no contado, con su test.
- **Que "Contó:" no sea quien contó.** Es quien inició el conteo; quien contó de verdad firma en "Contó (nombre y firma)". Limitación aceptada por el usuario.

---

#### Tickets de habilitación (HB-01 a HB-10)

Dejan lista la base sobre la que se construyen TK-01 a TK-11: contenedores, conexión segura a la base de datos, modelos de catálogo, residentes y pautas, y los habilitadores del panel `/admin/` (sección 5). HB-10 cierra el MVP: lo instala en el servidor del hogar. Cada ticket tiene una guía paso a paso en [`docs/tickets/`](docs/tickets/) con tareas, archivos, código de referencia, tests con ejemplos, criterios de calidad, comandos de verificación y problemas frecuentes. Aplica además la definición de hecho común.

**Decisiones de diseño de la habilitación:**
- **Los 2 usuarios de base de datos existen desde el primer día** (HB-01 y HB-03), y no desde TK-01. Así la aplicación nunca corre como dueño de las tablas, y el CI, que ya los espera, funciona desde el primer ticket con código.
- **La conexión usa variables separadas** (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`) y no una sola `DATABASE_URL`. Los tests y `migrate.sh` cambian solo el usuario y la contraseña para conectarse como `app_owner`, y las contraseñas con caracteres especiales no necesitan codificarse para una URL. Son las mismas variables del CI.
- **Nginx entra en la semana 1** (HB-04), para probar el login y el panel por HTTPS desde el principio, con la CSP real.
- **Las pautas solo tienen esquema** (HB-07): son *Could*, pero el dataset mock inserta pautas y TK-01 lo carga.
- **El CI activa cada *job* cuando existe lo que necesita** (sección 7.3, regla 5): `lint` e `imagen` con `app/manage.py` (HB-02), `tests` con `app/conftest.py` (HB-03) y `e2e` con `app/e2e/` (TK-03).
- **El despliegue es un habilitador al final** (HB-10, semana 6): el plan lo daba por hecho sin ticket. Se escribe y se ensaya en el equipo de desarrollo después de TK-01, y se instala en el hogar con el MVP completo. Solo hay servidor del hogar y demo local, sin VPS ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md)).

---

**HB-01 · [Infra] Servicio de PostgreSQL y usuarios de base de datos**

| Campo | Valor |
|---|---|
| Tipo | Infraestructura |
| Prioridad | Must, habilitador (semana 1) |
| Estimación | **2 puntos** |
| Rama | `feature/HB-01-postgresql` |
| Depende de | — |
| Guía | [`docs/tickets/HB-01-postgresql.md`](docs/tickets/HB-01-postgresql.md) |

**Descripción técnica.** Crea `docker-compose.yml` con **solo** el servicio `db` (sección 2.4.1): imagen `postgres:17-alpine`, volumen `pgdata`, red `backend`, *healthcheck* con `pg_isready` y ningún puerto publicado. Monta `db/init/` en `/docker-entrypoint-initdb.d/` (solo lectura), donde `01_roles.sh` crea `app_owner` (dueño de la base y del esquema `public`, con `CREATEDB` solo si `DB_OWNER_CREATEDB=true`) y `app_user` (solo `CONNECT` y `USAGE`), de forma idempotente. Agrega `.env.example` con `POSTGRES_*`, `DB_OWNER_PASSWORD`, `DB_OWNER_CREATEDB` y `DB_APP_PASSWORD`, y un `.gitattributes` que fuerza LF en los `.sh`. Compose falla con un mensaje claro si falta una contraseña (`${VAR:?}`).

**Criterios de aceptación**
- [ ] `docker compose up -d db` deja `db` en `healthy` en menos de 30 s.
- [ ] Con un volumen nuevo, `\du` muestra `app_owner` (`Create DB` en desarrollo) y `app_user` sin atributos.
- [ ] `app_owner` es dueño de la base `hogar` y del esquema `public`.
- [ ] `app_user` se autentica por TCP con la contraseña de `.env` y no puede crear tablas (`permission denied for schema public`).
- [ ] Ejecutar `01_roles.sh` por segunda vez no da error.
- [ ] `docker compose port db 5432` no muestra ningún puerto publicado, y los datos sobreviven a `docker compose restart db`.

**Definición de hecho**
- [ ] `.env` fuera del repositorio; `.env.example` solo con valores de ejemplo.
- [ ] `01_roles.sh` con fin de línea LF y permiso de ejecución en Git.
- [ ] Salida de `\du` y del `CREATE TABLE` rechazado en el PR.

---

**HB-02 · [Infra] Proyecto Django, imagen y servicio `web`**

| Campo | Valor |
|---|---|
| Tipo | Infraestructura |
| Prioridad | Must, habilitador (semana 1) |
| Estimación | **3 puntos** |
| Rama | `feature/HB-02-imagen-web` |
| Depende de | HB-01 |
| Guía | [`docs/tickets/HB-02-imagen-web.md`](docs/tickets/HB-02-imagen-web.md) |

**Descripción técnica.** Crea el proyecto Django 5.2 en `app/`, con la configuración separada en `config/settings/{base,local,prod}.py` (sección 2.3). `SECRET_KEY` (obligatoria), `DEBUG` y `ALLOWED_HOSTS` vienen del entorno, con `es-mx`, `America/Mexico_City` y `USE_TZ = True`. `DATABASES` todavía no se define: Django arranca con el backend `dummy` hasta HB-03. Agrega `requirements.txt` (Django, Gunicorn) y `requirements-dev.txt` (djLint, congelado en 1.50.4; pytest, pytest-django, pytest-cov, ruff) con versiones fijas, y `pyproject.toml` con la configuración de ruff y de djLint (perfil `django`, sin revisar `staticfiles/` ni `static/vendor/`). El `Dockerfile` (`python:3.12-slim`) instala primero las dependencias, solo instala las de desarrollo con `INSTALAR_DEV=true`, corre como el usuario sin privilegios `django` y arranca Gunicorn en el puerto 8000. En Compose, `web` monta `./app` y el volumen `static`, está en las redes `frontend` y `backend`, espera a `db` sana, recibe solo sus variables (sin contraseñas de PostgreSQL) y no publica puertos.

**Criterios de aceptación**
- [ ] `docker compose up -d` deja `db` sana y `web` corriendo; `manage.py check` no reporta problemas.
- [ ] Una petición a `http://localhost:8000/` desde el contenedor responde `404` de Django (Gunicorn atiende).
- [ ] `whoami` en `web` responde `django`, y `web` no publica puertos.
- [ ] `web` alcanza `db:5432` por la red `backend` y no recibe `POSTGRES_PASSWORD` ni `DB_OWNER_PASSWORD`.
- [ ] Sin `SECRET_KEY` en `.env`, Compose se niega a arrancar con un mensaje claro.
- [ ] La imagen construida con `INSTALAR_DEV=false` (la del CI) no contiene pytest.
- [ ] En el PR, el CI corre `lint` y `build de la imagen` en verde, y `tests` y `e2e` aparecen saltados.
- [ ] `djlint . --check` lee `[tool.djlint]` de `pyproject.toml` y, sin plantillas todavía, responde `No files to check!`; el paso de djLint del CI se omite.

**Definición de hecho**
- [ ] Versiones fijadas anotadas en el PR.
- [ ] `ruff check` y `ruff format --check` sin errores.

---

**HB-03 · [Infra/BD] Integración de Django con PostgreSQL**

| Campo | Valor |
|---|---|
| Tipo | Infraestructura y base de datos |
| Prioridad | Must, habilitador (semana 1) |
| Estimación | **3 puntos** |
| Rama | `feature/HB-03-conexion-bd` |
| Depende de | HB-02 |
| Guía | [`docs/tickets/HB-03-conexion-bd.md`](docs/tickets/HB-03-conexion-bd.md) |

**Descripción técnica.** Configura `DATABASES` desde `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` y `DB_PASSWORD`. En Compose, `web` se conecta como `app_user`. Crea `scripts/migrate.sh`, que ejecuta `migrate` como `app_owner`. Agrega `psycopg[binary]` y `Django[argon2]`. Crea la app `accounts` con el modelo `Usuario(AbstractUser)` (tabla `usuario`, sección 3.2, D1) y `AUTH_USER_MODEL = "accounts.Usuario"` **antes del primer `migrate`**. Configura Argon2 como *hasher* principal (PBKDF2 se conserva para el mock) y los validadores de contraseña (mínimo 10 caracteres). Crea la migración `accounts/0002_privilegios.py`: `app_user` recibe `SELECT`, `INSERT`, `UPDATE` y `DELETE` sobre todas las tablas, también las futuras (`ALTER DEFAULT PRIVILEGES`). Configura pytest en `pyproject.toml` (marcadores `lento`, `http`, `integracion`, `infra` y `e2e` con `--strict-markers`) y la cobertura (`[tool.coverage]`: solo `apps/`, con ramas, sin migraciones ni tests), y crea `conftest.py`, que activa el *job* `tests` del CI, y `pruebas.py`, con el helper `ejecutar_sql`.

**Criterios de aceptación**
- [ ] En una base nueva, `./scripts/migrate.sh` aplica `accounts.0001_initial` y `0002_privilegios` sin errores.
- [ ] Desde `web`, `SELECT current_user` devuelve `app_user`; `dj migrate` falla por falta de permisos (las migraciones solo corren con `migrate.sh`).
- [ ] Todas las tablas son de `app_owner`; `app_user` tiene los 4 permisos sobre ellas y no puede crear tablas.
- [ ] Una tabla creada por `app_owner` después de `0002` nace con los permisos de `app_user`.
- [ ] Las contraseñas nuevas se guardan con Argon2, y un *hash* PBKDF2 del mock se valida.
- [ ] `migrate accounts 0001` revierte los privilegios y `migrate` los vuelve a aplicar.
- [ ] El *job* `tests` del CI corre y pasa, con cobertura ≥ 80 % en `apps/`.

**Definición de hecho**
- [ ] Ninguna contraseña en el código: solo `os.environ`.
- [ ] Salida de `showmigrations accounts` y de `current_user` en el PR.

---

**HB-04 · [Infra] Nginx con HTTPS local**

| Campo | Valor |
|---|---|
| Tipo | Infraestructura |
| Prioridad | Must, habilitador (semana 1) |
| Estimación | **2 puntos** |
| Rama | `feature/HB-04-nginx` |
| Depende de | HB-03 |
| Guía | [`docs/tickets/HB-04-nginx.md`](docs/tickets/HB-04-nginx.md) |

**Descripción técnica.** Agrega el servicio `nginx` (`nginx:1.30.7-alpine`, red `frontend`, puertos 80 y 443, el único contenedor que publica puertos) con `nginx/default.conf`. Redirige 80 → 443, termina TLS 1.2+ con el certificado de `mkcert` (`nginx/certs/`, fuera del repositorio), sirve `/static/` desde el volumen `static` y reenvía el resto a `web:8000` con `X-Forwarded-For` y `X-Forwarded-Proto`. Aplica las cabeceras de la sección 2.5: HSTS, `X-Frame-Options: DENY`, `X-Content-Type-Options`, `Referrer-Policy` y una `Content-Security-Policy` de solo recursos propios, y oculta las que repite Django. Django envía la misma política CSP (`CONTENT_SECURITY_POLICY` y un *middleware*), para que las pruebas sin nginx la apliquen. En Django: `SECURE_PROXY_SSL_HEADER`, `CSRF_TRUSTED_ORIGINS` desde el entorno y *cookies* `Secure`. En `prod.py` se silencian los avisos de HSTS y redirección, porque los hace nginx.

**Criterios de aceptación**
- [ ] `http://localhost/` responde `301` a `https://localhost/`.
- [ ] `https://localhost/admin/login/` responde `200` con las 5 cabeceras de seguridad, y el certificado es de confianza en el equipo de desarrollo.
- [ ] `/static/admin/css/base.css` lo sirve nginx (sin pasar por Django).
- [ ] Solo `nginx` publica puertos, y `nginx` no alcanza a `db`.
- [ ] El Administrador de HB-03 entra al panel por HTTPS sin error de CSRF ni violaciones de CSP en la consola.
- [ ] Django reconoce HTTPS por la cabecera de nginx y rechaza formularios de otro origen (`403`).
- [ ] Django envía la misma política CSP que nginx (un test del CI compara las 2), y por HTTPS llega una sola cabecera CSP.

**Definición de hecho**
- [ ] `nginx -t` sin errores; certificados fuera del repositorio.
- [ ] Cabeceras y tabla de puertos en el PR.

---

**HB-05 · [BD] Catálogo de medicamentos (D2)**

| Campo | Valor |
|---|---|
| Tipo | Base de datos |
| Prioridad | Must, habilitador (semana 2) |
| Estimación | **3 puntos** |
| Rama | `feature/HB-05-catalogo` |
| Depende de | HB-03 |
| Guía | [`docs/tickets/HB-05-catalogo.md`](docs/tickets/HB-05-catalogo.md) |

**Descripción técnica.** Crea la app `catalogo`. Su primera migración instala `btree_gist`, `pg_trgm` y `unaccent`, y crea la función `f_unaccent` (sección 3.1); depende de `accounts.0002_privilegios`. Modelos `Presentacion`, `PrincipioActivo`, `Medicamento` y la tabla puente `MedicamentoPrincipioActivo`, con los nombres de la sección 3.2. Restricciones en `Meta.constraints`, que el panel valida antes de llegar a la base: `uq_medicamento_nombre_pres_conc` y `uq_principio_activo_nombre` (únicos por expresión `f_unaccent(lower(...))`, con mensaje), `ck_medicamento_tipo`, `ck_medicamento_textos`, `ck_principio_activo_nombre`, `ck_presentacion_nombre` y `uq_mpa_medicamento_principio`. Índices `ix_medicamento_nombre_trgm` (GIN parcial, `WHERE activo`), `ix_principio_activo_trgm` e `ix_mpa_principio_medicamento`, sin índices duplicados sobre las FK de la tabla puente. Migración de datos con las 8 presentaciones. Crea `apps/expresiones.py` con `sin_acentos()` (la expresión exacta de los índices) y `no_vacio()`.

**Criterios de aceptación**
- [ ] `\dx` muestra las 3 extensiones, y `f_unaccent(lower('Losartán'))` devuelve `losartan`.
- [ ] `\d medicamento` muestra todas las restricciones e índices con sus nombres exactos.
- [ ] "LOSARTAN 50 MG tableta" se rechaza si existe "Losartán 50 mg tableta"; con `full_clean()` el error es un mensaje, no una excepción de la base.
- [ ] Textos solo con espacios y tipos fuera de `GENERICO`/`ORIGINAL` se rechazan en la base.
- [ ] El plan de ejecución de la búsqueda por nombre desde el ORM usa `ix_medicamento_nombre_trgm` (test `lento`).
- [ ] Existen las 8 presentaciones semilla, y `migrate catalogo zero` revierte todo.

**Definición de hecho**
- [ ] `sqlmigrate` revisado contra las secciones 3.1 y 3.3.
- [ ] Salida de `\d medicamento` y del test `lento` en el PR.

---

**HB-06 · [BD] Entidades: el Hogar y los residentes (D3)**

| Campo | Valor |
|---|---|
| Tipo | Base de datos |
| Prioridad | Must, habilitador (semana 2) |
| Estimación | **3 puntos** |
| Rama | `feature/HB-06-entidades` |
| Depende de | HB-05 |
| Guía | [`docs/tickets/HB-06-entidades.md`](docs/tickets/HB-06-entidades.md) |

**Descripción técnica.** Crea la app `entidades` con `Entidad` (supertipo) y `Residente` (subtipo, con la misma clave). Restricciones `uq_entidad_un_hogar`, `uq_entidad_id_tipo`, `ck_entidad_tipo`, `ck_entidad_nombre`, `ck_entidad_nombre_no_vacio`, `ck_residente_tipo`, `ck_residente_estado`, `ck_residente_baja`, `ck_residente_fechas`, `ck_residente_nombres` y `ck_residente_nacimiento` (secciones 3.1 y 3.3), y el índice `ix_residente_nombre`. La FK compuesta `fk_residente_entidad (entidad_id, tipo) → entidad (id, tipo)` va en una migración `RunSQL`, porque Django no declara FK compuestas. Una migración de datos crea el Hogar con el nombre de `HOGAR_NOMBRE` (por defecto, "Hogar Gerontológico Demo"). Provee el punto de integración 11: `Entidad.activa` y `Entidad.__str__`. El alta pasa por `services.registrar_residente()`, que crea la entidad y el residente en una sola transacción.

**Criterios de aceptación**
- [ ] La migración crea un solo Hogar, con `id = 1` en una base nueva; un segundo Hogar viola `uq_entidad_un_hogar`.
- [ ] Un residente no puede colgar del Hogar (`fk_residente_entidad`).
- [ ] Cada `CHECK` de entidad y residente rechaza su caso inválido (un test por restricción).
- [ ] `activa` es verdadero para el Hogar y para los residentes `ACTIVO`, y falso para `EGRESADO` y `FALLECIDO`; `str()` devuelve el nombre del Hogar o "Carmen Torres Vega", sin los nombres vacíos.
- [ ] `registrar_residente()` con datos inválidos lanza `ValidationError` y no deja una entidad suelta; funciona como `app_user`.
- [ ] `migrate entidades zero` revierte todo.

**Definición de hecho**
- [ ] `sqlmigrate` revisado contra las secciones 3.1 y 3.3.
- [ ] Salida de `\d residente` y de la fila del Hogar en el PR.

---

**HB-07 · [BD] Esquema de pautas (D6)**

| Campo | Valor |
|---|---|
| Tipo | Base de datos |
| Prioridad | Must como esquema (el mock lo necesita); las pantallas de pautas son *Could* |
| Estimación | **2 puntos** |
| Rama | `feature/HB-07-pautas` |
| Depende de | HB-06 |
| Guía | [`docs/tickets/HB-07-pautas.md`](docs/tickets/HB-07-pautas.md) |

**Descripción técnica.** Crea la app `pautas` con el modelo `Pauta` (sección 3.2, D6): `dosis` `numeric(6,2)`, `frecuencia_horas` `smallint` y la vigencia `fecha_inicio`/`fecha_fin`. Restricciones `ck_pauta_dosis`, `ck_pauta_frecuencia`, `ck_pauta_fechas` y la de exclusión `ex_pauta_sin_traslape` (`ExclusionConstraint` con `daterange(..., '[]')`, sobre `btree_gist`). Índices `ix_pauta_vigente` (parcial) e `ix_pauta_residente_inicio`, sin índice propio sobre `residente_id`. Migración `RunSQL` con `fn_pauta_validar` + `tg_pauta_validar` (sección 3.3). Sin pantallas y sin registro en `/admin/`.

**Criterios de aceptación**
- [ ] `\d pauta` muestra las restricciones, los 2 índices y el *trigger* con sus nombres exactos.
- [ ] Dosis 0, frecuencia 0 o 169 y fin anterior al inicio se rechazan.
- [ ] 2 pautas traslapadas del mismo residente y medicamento se rechazan (también si una termina el día en que empieza la otra); cerrar la vigente permite registrar la nueva.
- [ ] No se registran pautas de residentes egresados ni de medicamentos dados de baja.
- [ ] `migrate pautas zero` revierte todo.

**Definición de hecho**
- [ ] Salida de `\d pauta` en el PR.

---

**HB-08 · [Backend/Frontend] Login, grupos y usuarios**

| Campo | Valor |
|---|---|
| Tipo | Backend y frontend |
| Prioridad | Must, habilitador (semana 2) |
| Estimación | **3 puntos** |
| Rama | `feature/HB-08-login-grupos` |
| Depende de | HB-04, HB-06 |
| Guía | [`docs/tickets/HB-08-login-grupos.md`](docs/tickets/HB-08-login-grupos.md) |

**Descripción técnica.** Página de inicio de sesión propia en `/accounts/login/` y cierre de sesión por `POST`, con la plantilla común `base.html` (Bootstrap 5.3.9 servido desde `static/`, sin CDN ni JavaScript en línea, por la CSP), que heredarán todas las pantallas. Migración de datos con los 2 grupos: **Solo lectura** recibe `view_*` y **Lectura y escritura** `view_*`, `add_*` y `change_*`, sobre los modelos del catálogo y de residentes. Nadie recibe `delete_*`. Migración `RunSQL` con `uq_usuario_un_grupo`. En el panel, `UsuarioAdmin` exige exactamente un grupo a quien no es Administrador, le activa `is_staff` y no permite borrar usuarios; los grupos no se crean ni se borran a mano. Seguridad de la sección 2.5: `django-axes` bloquea la cuenta 15 min tras 5 intentos fallidos, y la sesión expira tras 30 min de inactividad y al cerrar el navegador.

**Criterios de aceptación**
- [ ] `/` lleva al login; con credenciales correctas se entra al panel y con incorrectas aparece "Usuario o contraseña incorrectos".
- [ ] Existen exactamente los 2 grupos con sus permisos; ninguno tiene `delete_*` ni permisos sobre usuarios.
- [ ] Un usuario no puede tener 2 grupos (`uq_usuario_un_grupo`), y el formulario del panel avisa si se elige ninguno o más de uno.
- [ ] Solo el Administrador ve "Usuarios" y "Grupos" (`403` para los demás), y nadie borra usuarios.
- [ ] El sexto intento tras 5 contraseñas incorrectas responde `429` con el mensaje de cuenta bloqueada.
- [ ] El login tiene `<label>` en cada campo, se usa bien a 390 px y no tiene violaciones de CSP.
- [ ] Las plantillas (`base.html`, `login.html`, `bloqueado.html`) pasan `djlint --check` y `djlint --lint`; desde este ticket el CI corre djLint.

**Definición de hecho**
- [ ] Capturas del login en escritorio y celular en el PR.
- [ ] Versión de `django-axes` fijada y anotada.

---

**HB-09 · [Panel] Catálogo y residentes en `/admin/`**

| Campo | Valor |
|---|---|
| Tipo | Panel de administración |
| Prioridad | Must, habilitador (semana 2) |
| Estimación | **2 puntos** |
| Rama | `feature/HB-09-admin-catalogo-residentes` |
| Depende de | HB-08 |
| Guía | [`docs/tickets/HB-09-admin-catalogo-residentes.md`](docs/tickets/HB-09-admin-catalogo-residentes.md) |

**Descripción técnica.** Registra en el panel `Presentacion`, `PrincipioActivo`, `Medicamento` (con sus principios activos en línea, al menos uno, con *autocomplete*) y `Residente`, con los "Controles" de la sección 5: sin la acción "Eliminar" (la baja es lógica), búsqueda sin mayúsculas ni acentos con `f_unaccent(lower(...))`, filtros por estado, tipo y presentación, y sin consultas N+1 en las listas. El alta de residentes llama a `registrar_residente()` y no pide el estado; el egreso o la defunción se registran cambiando `estado` y `fecha_baja`. `Entidad` no se registra: el Hogar es fijo. Las reglas comunes viven en `apps/panel.py`, y la búsqueda divide el término en palabras: cada una debe aparecer en algún campo. Como desde el panel se dan de alta presentaciones, el `UNIQUE` literal de `presentacion.nombre` (HB-05) se reemplaza por `uq_presentacion_nombre` sobre `f_unaccent(lower(nombre))` (migración `catalogo/0004_presentacion_unica`), para que "Tableta" no duplique "tableta" ni, con ella, un medicamento; el alta de un medicamento solo ofrece presentaciones activas.

**Criterios de aceptación**
- [ ] *Solo lectura* consulta el catálogo y los residentes (`200`), pero no da de alta ni cambia nada (`403`).
- [ ] *Lectura y escritura* da de alta un medicamento con su principio activo en la misma pantalla; sin principio activo, en el alta o en el cambio, el formulario muestra "Un medicamento debe tener al menos un principio activo." y no guarda.
- [ ] Un duplicado sin acentos y un egreso sin fecha de baja muestran un mensaje junto al formulario, nunca un `500`.
- [ ] Desmarcar `activo` da de baja un medicamento; nadie puede borrar (`403`, incluido el Administrador).
- [ ] Buscar "losartan" encuentra "Losartán" por nombre y por principio activo; "hernandez" encuentra "Hernández".
- [ ] El alta de un residente crea su entidad `RESIDENTE` y lo deja `ACTIVO`.
- [ ] Una presentación duplicada sin acentos ("Tableta" con "tableta") muestra un mensaje en el panel, y la base la rechaza por `uq_presentacion_nombre`.

**Definición de hecho**
- [ ] Capturas del alta de un medicamento y del mensaje de duplicado en el PR.
- [ ] Sin violaciones de CSP en el panel.

---

**HB-10 · [Infra] Despliegue en el servidor del hogar, respaldos y demo local**

| Campo | Valor |
|---|---|
| Tipo | Infraestructura y operación |
| Prioridad | Must, habilitador (semana 6) |
| Estimación | **5 puntos** |
| Rama | `feature/HB-10-despliegue-hogar` |
| Depende de | TK-01 (`Makefile` y lectura de `.env` con espacios); para instalar en el hogar, el MVP integrado |
| Guía | [`docs/tickets/HB-10-despliegue-hogar.md`](docs/tickets/HB-10-despliegue-hogar.md) |

**Descripción técnica.** Lleva el sistema al servidor del hogar y prepara la demo en una máquina local ([ADR-0026](docs/adr/0026-despliegue-servidor-del-hogar-y-demo-local.md) y, para la demo, [ADR-0030](docs/adr/0030-demo-como-instalacion-de-desarrollo.md)), en 3 partes:

- **A, en el repositorio:**
  - `scripts/backup_db.sh` hace un `pg_dump -Fc` como `app_owner`, sin los datos de `axes` ni de sesiones (ADR-0022), cifrado con la llave pública GPG del Administrador, con retención de 14 días y copia a un disco externo montado. Sin llave o sin disco falla con un mensaje, y nunca deja un respaldo sin cifrar.
  - `scripts/restore_db.sh` restaura solo en una base vacía, desde un archivo o desde la entrada estándar, y repone los permisos de base que `pg_dump` no respalda. Con `--ensayo`, restaura en una base aparte, compara las tablas de negocio con la base en uso y la borra.
  - `scripts/hogar.cron` programa el respaldo y `clearsessions` cada día, y la limpieza de `axes` cada semana (registros de más de 30 días e intentos fallidos).
  - El `Makefile` suma los *targets* `backup`, `restore`, `restore-ensayo` y `candado` (que evalúa el candado sin hacer nada más), y `make reset` y `make mock` se niegan si ven una señal del servidor del hogar: un `HOGAR_NOMBRE` distinto del de la demo, `RESPALDO_DESTINATARIO` definida, `/etc/cron.d/hogar` o un `.env` que no se puede leer.
  - `scripts/migrate.sh`, el `Makefile` y los scripts de respaldo leen `.env` con una sola regla (el entorno manda; `scripts/leer_env.sh`), y `docker-compose.yml` publica los puertos de nginx solo en `NGINX_IP` cuando está definida (la demo, con `127.0.0.1`).
  - Los tests de los scripts van en `tests/test_respaldos.py`, los del candado en `tests/test_candado.py` y los de `NGINX_IP` en `tests/test_compose.py`; `scripts/verificar.py --herramientas` corre ShellCheck, y se quitan las menciones del VPS de `prod.py`, `.env.example` y `docker-compose.yml`.
  - El *job* `respaldos` del CI, no obligatorio, corre esos tests con los contenedores levantados.
- **B, en el servidor del hogar:**
  - Ubuntu Server 24.04 LTS con el disco cifrado con LUKS (y una copia de su cabecera), IP fija reservada en el router, SSH con llave, `ufw` y Docker Engine con rotación de logs.
  - El `.env` de producción: `config.settings.prod`, `INSTALAR_DEV=false`, `DB_OWNER_CREATEDB=false`, y `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` con la IP.
  - El certificado de `mkcert` con la IP, emitido en la PC del Administrador con la CA del hogar, que no va al servidor. La CA se instala en cada PC y celular, y su carpeta se resguarda cifrada en una memoria USB.
  - La primera instalación sin mock, los usuarios reales con su grupo, el cron, el aviso de respaldo al entrar por SSH y la primera restauración de ensayo.
  - La copia mensual de los respaldos a un segundo disco que se guarda fuera del hogar.
- **C, la demo:** una máquina local con la instalación de desarrollo de la sección 1.4, el Hogar de la demo y el mock, para seguir el guion y correr las pruebas en la misma instalación. Hasta el 5 de diciembre de 2026 usaba la imagen y la configuración de producción; [ADR-0030](docs/adr/0030-demo-como-instalacion-de-desarrollo.md) lo cambió.

**Criterios de aceptación**
- [x] `tests/test_respaldos.py` pasa. Comprueba que:
  - el respaldo queda cifrado y sin la llave no se lee;
  - el respaldo no lleva los datos de `axes` ni de sesiones, solo su esquema;
  - tras restaurar, `app_user` sigue sin `UPDATE`, `DELETE` ni `TRUNCATE` sobre `movimiento`, y existe `tg_movimiento_inmutable`;
  - la restauración de ensayo cuadra tabla por tabla y borra su base, también con el respaldo por la entrada estándar;
  - la retención borra los respaldos de más de 14 días;
  - sin llave pública o sin disco montado, el script falla sin dejar un respaldo legible;
  - si la copia al disco externo falla (lleno o en solo lectura), el respaldo no se da por bueno.
- [x] `restore_db.sh` se niega a restaurar sobre una base que tiene tablas, y en una base vacía restaura todo con los permisos de base de `db/init/01_roles.sh`, que `pg_dump` no respalda.
- [ ] En el servidor, desde una PC y un celular de la red del hogar, `https://<IP del servidor>` muestra el candado válido, y el login funciona sin error de CSRF ni violaciones de CSP.
- [ ] `check --deploy` con el `.env` del servidor no da advertencias, y solo `nginx` publica puertos (80 y 443).
- [ ] El disco del servidor está cifrado con LUKS (`lsblk -f` muestra `crypto_LUKS`), y la copia de su cabecera está en las 2 memorias USB.
- [ ] El *job* `respaldos` del CI corre los tests de los respaldos y del candado en el PR y queda en verde, y en el servidor `make candado` se niega.
- [ ] El Hogar tiene el nombre real, nunca el de la demo (`grep -c '^HOGAR_NOMBRE=Hogar Gerontológico Demo$' .env` da 0 antes del primer `make migrate`). No hay datos del mock, y cada usuario real tiene exactamente un grupo.
- [ ] El cron dejó un respaldo en el disco externo, y el ensayo desde la PC del Administrador (guía, paso 12.6) lo restaura y cuadra.
- [ ] Una actualización con `make backup`, `git pull`, `make actualizar` y `docker compose restart nginx` deja la aplicación funcionando. La vuelta atrás, que decide con `showmigrations` antes y después, se probó en el equipo de desarrollo.
- [x] En la máquina de demo, `make reset` y `make mock` dejan listo el guion de la sección 3.4, y los 2 se niegan con otro nombre de Hogar o con `RESPALDO_DESTINATARIO` definida. La negativa se comprobó con `make candado`, que es lo primero de los 2 (`tests/test_candado.py`), sin arriesgar la base de la demo. Desde ADR-0030, en la demo también pasan `make test` y `make e2e`.
- [ ] Hay un respaldo en el disco que se guarda fuera del hogar, y el mensaje de entrada por SSH avisa si el último respaldo tiene más de 26 horas.

**Definición de hecho**
- [ ] Ni el repositorio ni el servidor tienen la llave privada GPG ni `rootCA-key.pem`, y el repositorio no tiene secretos. El `.env` del servidor tiene permiso `600`.
- [ ] Las 2 memorias USB de resguardo (una en el hogar y otra fuera) tienen la llave privada GPG, su revocación, la carpeta de la CA cifrada y la cabecera de LUKS, y `rootCA-key.pem` no quedó en la PC del Administrador.
- [ ] En el PR van la salida del ensayo de restauración y la de `docker compose ps` del servidor, sin datos de residentes.
- [ ] La sección 8 de la guía (operación) está revisada con quien administrará el servidor.

**Documentación proceso para esta seccion:** [06-tickets-trabajo.md](06-tickets-trabajo.md)

---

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

> **Ejemplo, todavía no es un PR real.** TK-06 ya está implementado (cambio de OpenSpec `tk-06-servicio-conteos`), pero su PR real es el #3 de GitHub, que reúne TK-01 a TK-06 en la rama `final-project-vmrr`. Las marcas ✔, la revisión y las lecciones de este ejemplo son ilustrativas. "Pull Request 3" es el número del ejemplo en esta sección, no el del PR #3 de GitHub.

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