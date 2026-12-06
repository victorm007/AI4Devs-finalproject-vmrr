# 02 - Arquitectura del sistema (sesión con Claude)

> Transcripción de la sesión de diseño de la arquitectura con Claude, que actúa como arquitecto de software experto en aplicaciones web.

---

## Prompt 1 — Usuario

Vamos al punto 2 referente a Arquitectura. Como arquitecto de software experto en aplicaciones web, propón la arquitectura de este proyecto, preferentemente simple y escalable.

Antes de comenzar pregunta qué necesitas saber y qué vas a considerar para diseñar esta arquitectura. Explícame paso por paso qué vas a seguir.

Con estas preguntas analiza y explica qué vas a hacer para diseñar este diagrama y la arquitectura del proyecto.

---

## Respuesta 1 — Claude

Antes de proponer nada te explico qué voy a tener en cuenta, qué datos me faltan y en qué orden voy a trabajar.

### 1. Qué ya sé (lo que guía la arquitectura)

| Tipo | Requisito | Qué implica para la arquitectura |
|---|---|---|
| **Escala** | 1 sede, unos 20 residentes, de 1 a 3 usuarios | La carga es muy baja. Microservicios, colas o caché distribuida no tienen sentido aquí. |
| **Acceso** | Web responsive, desde celular y computadora | Un solo cliente web adaptable, sin app nativa. |
| **Despliegue** | Servidor local, con opción de pasar a hosting | Todo debe ser **portable**: el mismo paquete tiene que correr en local y en la nube sin cambiar código. |
| **Seguridad** | Datos personales y de salud, LFPDPPP | HTTPS, contraseñas cifradas, permisos por nivel validados en el servidor, respaldos. |
| **Datos** | Existencias por entidad, movimientos, conteos físicos | Los datos son muy relacionales y deben cuadrar siempre, así que conviene una **base de datos relacional con transacciones**. |
| **Integraciones** | Ninguna | Sin dependencias externas. |
| **Mantenimiento** | Empresa pequeña | Pocas piezas, fácil de instalar, respaldar y actualizar. |

**Mi hipótesis de partida (la confirmo con tus respuestas):** un **monolito modular** con frontend web, una API REST con módulos bien separados y una base de datos relacional, todo empaquetado en **contenedores Docker**. Es la opción más simple de operar y escala bien para este caso: los módulos se pueden separar más adelante si algún día hace falta.

### 2. Preguntas

**Tecnología y equipo**
1. ⭐ **¿Qué lenguaje o stack prefieres o dominas?** Vi que el proyecto en IntelliJ está configurado con **JDK 24**. ¿Lo hago con **Java + Spring Boot**, o prefieres otra opción como Node/TypeScript, Python o .NET?
2. ⭐ **Para el frontend, ¿prefieres una SPA** (React, Angular o Vue) **o páginas generadas en el servidor** (por ejemplo Thymeleaf)? La SPA es más moderna y mejor en celular. Las páginas en servidor son más simples de desarrollar y desplegar.
3. ¿Tienes preferencia de base de datos (PostgreSQL, MySQL o SQL Server)? Si no la tienes, propongo **PostgreSQL**.
4. ¿Quién va a mantener el sistema después de la entrega? ¿Tú, o alguien del hogar sin perfil técnico?

**Servidor local**

5. ⭐ **¿Con qué sistema operativo y recursos cuenta el servidor** (Windows o Linux, RAM aproximada)? **¿Se puede instalar Docker?**
6. ⭐ **Por ahora, ¿el acceso es solo dentro de la red del hogar (wifi), o también desde internet?** Si es desde internet hay que resolver dominio, certificado HTTPS y apertura de puertos (o un túnel), y eso cambia el diagrama de despliegue.
7. ¿Se cae el internet o la luz con frecuencia en el hogar? ¿Hace falta que el sistema funcione sin conexión?

**Operación y continuidad**

8. ¿Cuántos datos se pueden perder como máximo si falla el servidor (un día, una semana)? ¿Dónde guardamos los respaldos (disco externo, nube)?
9. ¿Basta con usuario y contraseña, o quieres doble factor (2FA) para el Administrador?

**Requisitos de la entrega del curso**

10. ⭐ **La plantilla pide una "URL del proyecto" (0.4).** ¿Los evaluadores necesitan entrar al sistema? Si es así, propongo además un **despliegue de demostración** en un hosting gratuito o barato, con datos ficticios, sin tocar el servidor local.
11. ¿La entrega del 22 de octubre es solo documentación, o también tiene que haber código funcionando? ¿Quieres integración continua (por ejemplo GitHub Actions con tests)?
12. ¿Te parece bien hacer los diagramas en **Mermaid** (se ven directo en GitHub y son coherentes con el modelo de datos) siguiendo el modelo **C4** (contexto, contenedores, componentes)?

### 3. Pasos que voy a seguir

1. **Consolidar los requisitos que guían la arquitectura**: la tabla de arriba más tus respuestas, priorizando simplicidad, seguridad y portabilidad.
2. **Elegir el estilo de arquitectura**: comparar en pocas líneas monolito modular, microservicios y serverless, y justificar la elección con sus beneficios y sacrificios, como pide la sección 2.1.
3. **Definir los componentes principales (2.2)**:
   - Frontend web responsive.
   - Backend con API REST dividido en módulos: autenticación y usuarios, catálogo de medicamentos, entidades (residentes y hogar), movimientos (entradas, transferencias y bajas), pautas, inventario físico y reportes.
   - Base de datos relacional.
   - Proxy inverso (Nginx o Caddy) para HTTPS.
4. **Elegir el stack concreto** según tus respuestas 1 a 3, justificando cada pieza.
5. **Diseñar la estructura del repositorio (2.3)**: carpetas `frontend/`, `backend/` (organizado por módulo o dominio), `docker/` y `docs/`, y explicar el patrón interno del backend (capas controlador → servicio → repositorio).
6. **Diseñar infraestructura y despliegue (2.4)**:
   - Un archivo Docker Compose con proxy, aplicación y base de datos.
   - Diagrama del despliegue en el servidor local y del camino para pasar a hosting.
   - Respaldos programados de la base de datos.
   - Opcional: despliegue de demostración y CI.
7. **Definir la seguridad (2.5)**, relacionada con la LFPDPPP:
   - HTTPS y contraseñas con hash (bcrypt o Argon2).
   - Sesión o token con expiración y permisos por rol en el backend.
   - Validación de entradas, protección contra inyección SQL, XSS y CSRF.
   - Secretos fuera del código, respaldos y aviso de privacidad.
8. **Definir la estrategia de tests (2.6)**: unitarios para las reglas de existencias (por ejemplo, que no haya saldo negativo y que las transferencias sean atómicas), de integración para la API y uno de extremo a extremo para el flujo principal.
9. **Hacer los diagramas en Mermaid**: contexto (C4 nivel 1), contenedores (C4 nivel 2) y despliegue.
10. **Escribir las secciones 2.1 a 2.6 en el `readme.md`** y pedirte revisión.

Con las preguntas marcadas con ⭐ (1, 2, 5, 6 y 10) ya puedo arrancar. Las demás las resuelvo con valores razonables y las dejo anotadas como supuestos.

---

## Prompt 2 — Usuario

Puedes pasar todo el contenido de este chat justo antes de la pregunta del punto 2 de ingeniería, formateado con markdown, a un archivo `01-descripcion-general-producto-claude.md`.

## Respuesta 2 — Claude

Ya guardé la conversación de definición del producto en `01-descripcion-general-producto-claude.md`: los prompts, las preguntas de Product Owner, tus respuestas y el texto final de las secciones 0.3, 1.1 y 1.2.

---

## Prompt 3 — Usuario (respuestas 1 a 4)

1. **Stack:** Prefiero un stack con todo incluido como Django, si es viable. Necesito que sea sencillo de montar en un hosting y que sea soportado por HostGator o Hostinger con VPS.
2. **Frontend:** Soy ingeniero de infraestructura y backend. No quiero SPA porque son lentas para cargar; queda cubierto con la respuesta 1.
3. **Base de datos:** PostgreSQL.
4. **Mantenimiento:** Yo.

---

## Respuesta 3 — Claude

Con estas respuestas el stack queda definido. Te explico cómo lo voy a plantear y qué me falta para escribir la sección 2.

### Decisiones tomadas

| Pieza | Elección | Por qué encaja |
|---|---|---|
| **Framework** | **Django** (monolito modular, una *app* de Django por módulo) | Trae casi todo lo que necesitamos: ORM, migraciones, login, sesiones, permisos, protección CSRF, formularios con validación y panel de administración. Hay menos piezas que montar y mantener, y eso te conviene si lo mantienes tú solo. |
| **Frontend** | **Plantillas de Django generadas en el servidor + Bootstrap 5**, y opcionalmente **HTMX** para los filtros | Carga rápido y funciona bien en celular, sin compilar JavaScript. HTMX permite filtrar y paginar sin recargar la página entera, sin convertirlo en una SPA. |
| **Base de datos** | **PostgreSQL** | Transacciones fiables para los movimientos de existencias (una transferencia descuenta y suma en un solo paso). Bloqueo de filas para evitar saldos negativos. Buena búsqueda de texto por nombre y principio activo. |
| **Servidor de aplicación** | **Gunicorn** detrás de **Nginx** (HTTPS y archivos estáticos) | Es la forma estándar y probada de desplegar Django. |
| **Empaquetado** | **Docker Compose** (`nginx` + `web` + `db`) | El mismo `docker-compose.yml` corre en el servidor local y en un VPS. Hostinger VPS y HostGator VPS dan acceso root con Ubuntu, así que se puede instalar Docker. |

**Ojo con el hosting:** Django **necesita un VPS**. El *hosting compartido* de HostGator o Hostinger no lo soporta bien, porque no deja tener procesos permanentes como Gunicorn ni instalar PostgreSQL. Con VPS no hay problema.

**Permisos:** los dos niveles de acceso se resuelven con los **grupos de Django**: "Solo lectura" y "Lectura y escritura", y el superusuario es el Administrador. El panel de administración de Django queda solo para gestionar usuarios. La operación diaria se hace en pantallas propias.

### Lo que me falta (le puse una opción por defecto a cada pregunta)

1. **Servidor local (pregunta 5):** ¿qué sistema operativo tiene y se puede instalar Docker?
   *Por defecto: Linux (Ubuntu) con Docker. Si es Windows, uso Docker Desktop o WSL2.*
2. **Acceso (pregunta 6):** por ahora, ¿solo desde la red del hogar o también desde internet?
   *Por defecto: solo desde la red del hogar, con un certificado HTTPS autofirmado o hecho con `mkcert`. Al pasar al VPS se activa un certificado de Let's Encrypt con un dominio.*
3. **URL para los evaluadores (pregunta 10):** ¿armamos un despliegue de demostración en un VPS con datos ficticios para llenar la sección 0.4?
   *Por defecto: sí, documentado como "entorno demo".*
4. **Sección 4 (API):** la plantilla pide documentar hasta 3 endpoints en formato OpenAPI "si tu backend se comunica a través de API". Al generar las páginas en el servidor, no hace falta una API. Hay dos opciones:
   - **a)** Exponer 2 o 3 endpoints JSON de solo lectura (existencias por entidad, búsqueda de medicamentos, reporte mensual) con Django REST Framework, documentados con OpenAPI. Sirven para la entrega y quedan para integraciones futuras.
   - **b)** Indicar que la sección no aplica y explicar por qué.

   *Mi recomendación es la **a**: es poco esfuerzo y cubre la rúbrica.*

¿Confirmas estas opciones por defecto o cambias alguna? Con tu respuesta escribo las secciones 2.1 a 2.6 en el `readme.md`, con los diagramas en Mermaid.

---

## Prompt 4 — Usuario (respuestas)

- **Servidor local:** Por defecto (Linux Ubuntu con Docker).
- **Acceso:** Por ahora la máquina solo es accesible desde la red del hogar; el despliegue futuro será en HostGator/VPS una vez que se fondee.
- **URL para evaluadores:** Sí.
- **Sección 4 (API):** Tomemos la opción **a)**.

Revisa las respuestas, casi todo son tus valores por defecto.

---

## Respuesta 4 — Claude

Ya escribí las secciones 2.1 a 2.6 en el `readme.md`, con tres diagramas en Mermaid que GitHub muestra directamente.

- **2.1 Diagrama de arquitectura:** monolito modular con Django: Nginx → Gunicorn/Django → PostgreSQL, más respaldos. Incluye la justificación, los beneficios y los sacrificios que pide la plantilla.
- **2.2 Componentes:** tabla de tecnologías (Django 5.2 LTS, Bootstrap 5 + HTMX, DRF + OpenAPI, PostgreSQL 17) y un diagrama de los 8 módulos y sus dependencias.
- **2.3 Estructura de ficheros:** el árbol del repositorio organizado por dominio, con `services.py` para las reglas de inventario y la configuración separada por entorno.
- **2.4 Infraestructura y despliegue:** diagrama con la red del hogar, el VPS y GitHub; tabla de entornos (desarrollo, producción local, demo y producción futura); pipeline de CI; comandos de despliegue; respaldos y pasos para migrar a hosting.
- **2.5 Seguridad:** 12 prácticas concretas (HTTPS, Argon2, expiración de sesión, `django-axes`, permisos validados en el backend, CSRF/XSS/SQLi, aislamiento de la base de datos, LFPDPPP, respaldos cifrados…).
- **2.6 Tests:** herramientas y 9 casos concretos de servicios, concurrencia, permisos, API y un flujo completo.

**Tres puntos a revisar:**
1. **El entorno demo cuesta dinero.** El VPS se contrataría "una vez que se fondee", pero también se aceptó la demo para los evaluadores. Los VPS de Hostinger o HostGator son de pago. Si no quieres pagar todavía, puedo cambiar la demo a una opción gratuita, como Oracle Cloud Free Tier, que también corre Docker.
2. **La sección 2.6 describe tests que aún no existen.** La plantilla pide "tests realizados", pero todavía no hay código. Cuando los implementemos, habrá que ajustar la redacción.
3. **Agregué una decisión de diseño: los movimientos no se editan ni se borran.** Los errores se corrigen con un movimiento inverso. Es una buena práctica para que el inventario cuadre y apoya la trazabilidad mínima, pero no lo habías pedido explícitamente.

---

## Prompt 5 — Usuario

1. Sin preocupaciones, quédate con HostGator; si no se fondea siempre puedo grabar el demo en mi máquina de desarrollo.
2. De acuerdo.
3. De acuerdo.

¿Podrías meter la conversación a partir de la sección 2 de Arquitectura, hasta este prompt, en el archivo `02-arquitectura.md`, dándole formato con markdown? Gracias.

---

## Respuesta 5 — Claude

- Actualicé el `readme.md` para dejar **HostGator** como único proveedor de VPS. Agregué como alternativa para la demo un **video grabado en el equipo de desarrollo** si todavía no hay VPS.
- Se mantienen la sección 2.6 (se ajustará al implementar los tests) y la regla de **movimientos inmutables**.
- Esta transcripción quedó en `02-arquitectura.md`.

---

## Prompt 6 — Usuario

**Diagrama de Flujo de Datos**

Crea un diagrama de flujo de datos. Crea un diagrama que muestre los principales flujos de información en esta aplicación.

Modela los flujos principales de los requisitos funcionales:
1. Flujo de datos del catálogo de medicamentos: alta, baja y cambios (ABC).
2. Cómo fluye la información en la gestión de entidades (ABC).
3. Proceso de definir existencias por entidad: entradas, transferencias y bajas.
4. Registro de la pauta de medicamentos del residente (registro de dosis y frecuencia).
5. Proceso de alta de usuarios y nivel de acceso global: asignación de solo lectura o lectura y escritura.

---

## Respuesta 6 — Claude

Agregué el subapartado **2.1.1. Diagrama de flujo de datos (DFD)** al `readme.md`, después del diagrama de arquitectura. Usa notación clásica de DFD en Mermaid: entidades externas, procesos numerados y almacenes de datos D1 a D6.

- **Tabla de almacenes de datos:** D1 Usuarios y grupos, D2 Medicamentos, D3 Entidades, D4 Existencias, D5 Movimientos y D6 Pautas.
- **Nivel 0 (contexto):** el sistema y sus actores (Administrador, Lectura y escritura, Solo lectura, y el familiar como fuente física del medicamento).
- **Nivel 1:** los 5 procesos principales y cómo leen y escriben en los almacenes.
- **Un diagrama de detalle por cada flujo pedido**, con validaciones, respuestas de error y reglas de negocio:
  1. Catálogo: alta, cambio, baja lógica y búsqueda.
  2. Entidades: alta de residente, cambio de datos y cambio de estado (egreso o defunción).
  3. Existencias: entrada, transferencia y baja, en una transacción y con bloqueo de saldo.
  4. Pautas: registro, modificación con historial y consulta.
  5. Usuarios: alta, asignación de nivel, desactivación, autenticación y autorización de cada petición.

**Reglas que agregué al modelar los flujos (a validar):**
1. **La baja de un medicamento es lógica** y se rechaza si todavía tiene existencias en alguna entidad.
2. **No se permiten medicamentos duplicados** (misma combinación de nombre comercial, presentación y concentración).
3. **La entidad Hogar se crea al instalar** y no se puede dar de baja.
4. **El egreso o la defunción no bloquean el cambio de estado**, pero el sistema muestra las existencias pendientes del residente para resolverlas con transferencia o baja.
5. **Cambiar una pauta** cierra la vigente y crea una nueva, para conservar el historial.
6. **Cada usuario tiene un solo grupo**, y los usuarios se desactivan en lugar de borrarse.

---

## Prompt 7 — Usuario

1. Correcto. 2. Correcto. 3. Correcto. 4. Correcto. 5. Correcto. 6. Correcto. Los diagramas están revisados y están correctos.

---

## Respuesta 7 — Claude

Quedan confirmadas las 6 reglas del diagrama de flujo de datos, y los diagramas fueron revisados en la vista previa. El texto del `readme.md` (apartado 2.1.1) no cambia, porque ya presentaba esas reglas como definitivas. Estas reglas pasan a ser restricciones del modelo de datos (sección 3).

---

## Prompt 8 — Usuario

Seguimos en la misma sección 2. Como tenemos contenedores, necesitamos diagramarlos con la misma metodología C4 (Nivel 2). Incluye los 3 contenedores del sistema que propusiste y que están documentados, representa las relaciones y los flujos de comunicación entre contenedores, e incluye protocolos. Especifica qué hace cada contenedor (app, API backend, DB).

---

## Respuesta 8 — Claude

Agregué el apartado **2.4.1. Diagrama de contenedores (C4 – Nivel 2)** al `readme.md`, en la sección de infraestructura. Reemplaza la lista breve de contenedores que había.

- **Diagrama en sintaxis `C4Container` de Mermaid:**
  - Los 3 tipos de usuario.
  - El límite del sistema (Docker Compose) con `nginx`, `web` y `db`.
  - El sistema externo de respaldos.
  - Cada relación con su protocolo y puerto.
- **Nota sobre app y API backend:** las dos viven en el contenedor `web`, porque son el mismo proceso Django y comparten servicios, modelos y permisos.
- **Tabla de responsabilidades por contenedor:** imagen, qué hace, puertos, volúmenes y redes.
- **Tabla de los 5 flujos de comunicación:** navegador ↔ `nginx` (HTTPS 443), `nginx` → `web` (HTTP 8000 interno), `web` → `db` (protocolo PostgreSQL, TCP 5432) y respaldos (`pg_dump`), con el contenido y las medidas de seguridad de cada flujo.
- **Orden de arranque** con *healthcheck* de `db` y `depends_on`.

**Detalles nuevos que agregué (a validar):**
1. **Dos redes Docker:** `frontend` (`nginx` ↔ `web`) y `backend` (`web` ↔ `db`). Así `nginx` no tiene ninguna ruta a la base de datos.
2. **Un volumen `static` compartido:** `web` lo escribe con `collectstatic` y `nginx` lo lee y sirve directamente.
3. **Imágenes base:** `nginx:stable-alpine` y `postgres:17-alpine`, y Gunicorn escuchando en el puerto 8000.

---

## Prompt 9 — Usuario

Confirmo 1, 2 y 3. Deja un comentario en `readme.md` de que es posible convertir el diagrama a un diagrama de flujo con estilo C4 si no se renderiza correctamente en GitHub.

---

## Respuesta 9 — Claude

Quedan confirmadas las dos redes Docker (`frontend` y `backend`), el volumen `static` compartido y las imágenes base. Agregué un comentario HTML (`<!-- ... -->`) justo después del diagrama de contenedores del apartado 2.4.1. Indica que la sintaxis `C4Container` es experimental y que, si no se renderiza bien en GitHub, se puede convertir a un diagrama de flujo con estilo C4, con los mismos elementos y relaciones.

---

## Prompt 10 — Usuario

Para las pruebas en este proyecto, ¿son por defecto sobre una DB efímera? ¿Necesitamos especificarlo en el `readme.md`? Sí, agrégalo.

---

## Respuesta 10 — Claude

Sí: según el diseño, solo la base de tests es efímera; el servidor de PostgreSQL no. `pytest-django` crea `test_<POSTGRES_DB>`, le aplica las migraciones y la borra al terminar, sin tocar la base de desarrollo. Cada test se revierte con su transacción, y los de `transaction=True` vacían las tablas al final y recuperan los datos semilla con `serialized_rollback=True`. En CI, el servidor también es un contenedor nuevo en cada *job*.

El `readme.md` lo mencionaba solo de forma indirecta (`CREATEDB` en el apartado 1.4 y en TK-01, `serialized_rollback` en TK-02). Agregué un párrafo **Aislamiento** en el apartado 2.6, después de **Herramientas**, para que el diseño respalde la regla de "base temporal y separada" del `CLAUDE.md`.

---

## Prompt 11 — Usuario

Lee `readme.md` (secciones 2, 3, 4, 5 y 6) y `CLAUDE.md` para extraer las decisiones arquitectónicas significativas ya tomadas y formalizarlas como Architecture Decision Records (ADR) en `docs/adr/`, antes de inicializar OpenSpec.

Restricciones obligatorias:
1. *Zero hallucination*: toda decisión, restricción SQL, tabla, índice, umbral o regla de negocio debe salir estrictamente de `readme.md` y `CLAUDE.md`. No inventes requisitos ni alternativas que no se deduzcan del diseño actual.
2. Vocabulario de dominio estricto: usa exclusivamente Residente, Entidad, Medicamento, Existencia, Movimiento, Pauta y Baja (nunca sinónimos).
3. Idioma: español en todos los archivos.

Archivos a crear:
1. `docs/adr/README.md`: tabla índice con ID, título, estado (`Aceptado`), fecha (`2026-11-16`) y *capabilities* futuras afectadas (`accounts`, `catalogo`, `entidades`, `pautas`, `inventario`, `conteos`, `reportes`, `api`).
2. Un ADR numerado (`docs/adr/0001-titulo-en-kebab-case.md`, `0002-...`) por cada decisión arquitectónica encontrada en el `readme.md`, en formato MADR ligero.

Al terminar, muéstrame la estructura creada en `docs/adr/` y verifica que ningún archivo contenga datos sensibles ni viole los hooks del proyecto. No hagas commit todavía.

---

## Respuesta 11 — Claude

Creé `docs/adr/` con un índice (`README.md`) y **24 ADR** en formato MADR ligero: estado, fecha, *capabilities* afectadas, fuentes, contexto, decisión, alternativas consideradas y consecuencias.

| Grupo | ADR |
|---|---|
| Arquitectura y despliegue | 0001 monolito modular MVT · 0002 renderizado en el servidor con HTMX · 0003 Docker Compose con 3 contenedores · 0004 configuración por entorno y variables `DB_*` |
| Base de datos | 0005 PostgreSQL como última barrera · 0006 dos usuarios de BD · 0007 nombres con prefijo · 0008 supertipo Entidad · 0009 Bajas lógicas y `ON DELETE RESTRICT` · 0010 cantidades en dosis y fechas con zona |
| Inventario | 0011 capa de servicios como única vía de escritura · 0012 Movimientos inmutables y corrección · 0013 Existencia materializada y conciliable · 0014 concurrencia y bloqueo en orden fijo · 0015 el conteo físico no ajusta Existencias · 0016 Pautas informativas con vigencia |
| Búsqueda, API y acceso | 0017 búsqueda sin acentos con trigram · 0018 índices guiados por consultas · 0019 API de solo lectura con OpenAPI *design-first* · 0020 habilitadores en `/admin/` · 0021 autorización por 2 grupos · 0022 autenticación con Argon2, sesiones y django-axes |
| Calidad | 0023 pruebas contra PostgreSQL real · 0024 calidad estática con un verificador único |

**Cómo respeté las restricciones:**
- **Sin inventar:** cada ADR cita en "Fuentes" las secciones del readme y de `CLAUDE.md` de donde sale. "Alternativas consideradas" solo menciona las que el propio diseño descarta (por ejemplo, microservicios o SPA, `DATABASE_URL`, asociación polimórfica, `FLOAT`, ajuste automático del conteo, pantallas propias en lugar de `/admin/`); cuando el diseño no documenta ninguna, el ADR lo dice. Quité 2 afirmaciones de mi primer borrador que no salían literalmente del readme: "tokens" en la API V2 y el nombre de un formateador de CSS.
- **Vocabulario:** busqué los términos prohibidos. "Transacción" solo aparece como transacción de base de datos y `DELETE` solo como SQL, HTTP o permiso de Django. Cambié "un cliente externo" por "otra aplicación" en el ADR-0019.
- **Capabilities:** el índice usa "Todas" para las 8 y lo explica debajo de la tabla.

**Verificación:** el detector del hook de secretos no encontró nada en los 25 archivos; los 2 hooks `PreToolUse`, simulados ante `git add docs/adr && git commit`, permiten el commit; no hay correos, contraseñas ni datos personales.

**Readme:** agregué `docs/adr/` a la estructura de ficheros del apartado 2.3. No hice commit.

---

## Prompt 12 — Usuario

Agrega esta sección en el `CLAUDE.md` y verifica que no haya conflictos:

> ### Decisiones de Arquitectura (ADRs)
> Las decisiones estructurales e irreversibles del sistema están documentadas en `docs/adr/` (índice en `docs/adr/README.md`).
> - **Cumplimiento obligatorio:** Ninguna propuesta de OpenSpec, ticket ni cambio de código puede contradecir un ADR en estado `Aceptado` (por ejemplo: privilegios de `app_user`, inmutabilidad de `movimiento`, prohibición de SPA/JS en línea, uso exacto de `f_unaccent(lower(...))`, o conteos sin autoajuste).
> - **Supersedencia:** Si un requisito futuro exige cambiar una decisión aceptada, primero se crea un nuevo ADR (`docs/adr/NNNN-*.md`) que marque el anterior como `Supersedido por ADR-NNNN` y se actualiza `readme.md` antes de modificar código o specs.
> - **Revisión:** El subagente `adversarial-reviewer` debe validar cada PR contra los ADRs aplicables además de las specs de OpenSpec.

---

## Respuesta 12 — Claude

Agregué la sección tal cual en `CLAUDE.md`, como subsección de "Flujo de trabajo", justo después de las reglas de arquitectura. Los 5 ejemplos que cita corresponden a ADR existentes: 0006 (privilegios de `app_user`), 0012 (inmutabilidad de `movimiento`), 0002 (sin SPA ni JavaScript en línea), 0017 (`f_unaccent(lower(...))`) y 0015 (conteos sin autoajuste).

**Conflictos que encontré y corregí:**
1. **Nombre del estado:** el índice de `docs/adr/` decía que un ADR cambiado pasa a `Reemplazado por ADR-NNNN`. Lo cambié a `Supersedido por ADR-NNNN` y agregué un apartado "Cumplimiento y supersedencia" que remite a `CLAUDE.md`.
2. **Precedencia:** el índice decía "si un ADR y el readme no coinciden, manda el readme". Eso permitía cambiar una decisión solo en el readme, sin ADR nuevo. Ahora dice que una diferencia es un error de documentación que se corrige antes de seguir, y que para cambiar una decisión se sigue la supersedencia. Sigue siendo compatible con que el readme sea la fuente de verdad del diseño, porque la supersedencia exige actualizarlo.
3. **El subagente no conocía los ADR:** `.claude/agents/adversarial-reviewer.md` solo contrastaba contra `openspec/specs/`. Ahora contrasta también contra los ADR aceptados que apliquen, y contradecir uno es un hallazgo crítico, salvo que el PR incluya el ADR que lo supersede.
4. **Instrucción de revisión en `CLAUDE.md` y en el readme:** la sección Git de `CLAUDE.md` pedía contrastar "mientras no exista `openspec/specs/`" solo contra los criterios de aceptación. Ahora pide contrastar siempre contra los ADR. También lo agregué al paso 2 del proceso de revisión del readme (apartado 7.2).

Además, el estado del repositorio de `CLAUDE.md` menciona ahora los ADR de `docs/adr/`. No hice commit.

---

## Prompt 13 — Usuario

Gracias, hagamos por ahora 1 (que entiendo son las capas) y 2. Documenta que las pruebas E2E son funcionales pero no lo contrario.

---

## Respuesta 13 — Claude

Antes de este prompt, la conversación comparó tres estructuras para los tests (plana por app, `unit/` + `integration/` dentro de cada app, y por tipo en la raíz). Concluí que, con 8 apps y solo `inventario` con muchos archivos, convenía mantener `tests/` plano por app: el tipo ya está en el nombre del archivo, el CI no distingue unitario de integración y "integración" ya significa en el proyecto el flujo Vista → Servicio → BD → conciliación. Por eso se adoptaron solo dos cosas: documentar las capas y añadir un marcador, sin mover rutas.

**1. Capas y nombres.** Agregué la convención a `CLAUDE.md` (Testing Rules) y al apartado 2.6 del `readme.md` (con una tabla): servicio y BD (`test_models`, `test_forms`, `test_services`, `test_selectors`, `test_templatetags`, `test_esquema`, `test_privilegios`, `test_concurrencia`), HTTP (`test_views_*`, `test_admin*`), flujo completo (`test_integracion`) y e2e (`app/e2e/`). Aclara que la capa de servicio y BD también corre contra PostgreSQL real, por eso no se llama "unitaria".

**2. Marcador `http`.** Lo registré junto a `lento` y `e2e` en los `pyproject.toml` de las guías HB-03 y TK-01, y lo apliqué con `pytestmark` en los tests HTTP de las guías (HB-08 login y administración de usuarios, HB-09 catálogo y residentes, TK-03 vista de existencias). `test_integracion.py` no lleva `http`. El CI no cambia: `-m "not e2e and not lento"` sigue incluyendo `http`.

**E2E y funcional.** Toda prueba E2E es funcional (verifica un criterio de aceptación como lo vive el usuario), pero no toda prueba funcional es E2E: `test_views_*`, `test_admin*`, `test_integracion.py` y los contratos de la API también lo son, sin navegador. El marcador `e2e` es solo para Playwright.

Sincronicé el anexo de este archivo y el de `06-tickets-trabajo.md`. No hice commit.

---

## Prompt 14 — Usuario

Agrega un marcador para las pruebas de Flujo completo como `integracion`.

---

## Respuesta 14 — Claude

Registré el marcador `integracion` junto a `lento`, `http` y `e2e` en los `pyproject.toml` de las guías HB-03 y TK-01 (con `--strict-markers`), y lo apliqué con `pytestmark = pytest.mark.integracion` en `test_integracion.py` de `docs/tickets/integracion.md`. La tabla de capas del apartado 2.6 del `readme.md` y de `CLAUDE.md` ahora muestra `integracion` en la fila de flujo completo (antes decía "ninguno"), y la descripción de HB-03 lista los 4 marcadores. Sigue sin llevar `http`, así que `-m integracion` corre solo esa prueba y `-m http` solo la capa de vistas. El CI no cambia: `-m "not e2e and not lento"` sigue incluyéndolo. Sincronicé el anexo de este archivo y el de `06-tickets-trabajo.md`. No hice commit.

---

## Prompt 15 — Usuario

Sí, agrégalos y también el marcador.

---

## Respuesta 15 — Claude

Agregué la categoría **Infraestructura y configuración** y su marcador `infra`. Antes de esto, la pregunta fue en qué categoría iban las pruebas de los tickets HB: HB-01 y HB-02 no tienen tests de pytest (solo comandos con resultado esperado en el PR), HB-03 tiene `test_conexion.py`, que no figuraba en ninguna capa, y HB-04 tiene `app/config/tests/test_proxy.py`, fuera de `apps/`.

- **Tabla de capas** (apartado 2.6 del `readme.md` y `CLAUDE.md`): nueva fila con `app/config/tests/test_proxy.py` y `apps/accounts/tests/test_conexion.py`, marcador `infra`. La regla de ubicación ahora dice que los tests de la configuración del proyecto van en `app/config/tests/`.
- **Marcador `infra`:** registrado junto a los otros en los `pyproject.toml` de HB-03 y TK-01, y aplicado con `pytestmark` en `test_conexion.py` (HB-03) y `test_proxy.py` (HB-04). No lleva `http`, aunque use el cliente de Django, porque prueba configuración y no las vistas de una app. El CI no cambia.
- **Comandos sin marcador:** las verificaciones de HB-01 y HB-02 y los `curl` de HB-04 se documentan como comandos con resultado esperado del PR, no como tests de pytest.

Sincronicé el anexo de este archivo y el de `06-tickets-trabajo.md` (descripción de HB-03). No hice commit.

---

## Prompt 16 — Usuario

Acepto la propuesta.

---

## Respuesta 16 — Claude

Moví `test_conexion.py` (HB-03) de `apps/accounts/tests/` a `app/config/tests/`, para que toda la capa `infra` quede en una sola carpeta y no se mezcle con los tests de `accounts` en el ciclo TDD (`dtest apps/accounts` ya no la ejecuta). `test_privilegios.py` sigue en `accounts`, porque TK-01 lo extiende con los privilegios de `movimiento`.

- **HB-03:** el árbol de archivos, el paso 4.1 (ahora crea `app/config/tests/` y su `__init__.py`) y la sección 3.1 apuntan a `app/config/tests/test_conexion.py`, con una nota de por qué va ahí y cómo correrlo (`dtest config/tests -q` o `dtest -m infra`).
- **HB-04:** ya no crea `app/config/tests/__init__.py` (lo creó HB-03); `dtest config/tests -q` corre ahora ambos archivos.
- **Documentación:** la fila de infraestructura de la tabla de capas del apartado 2.6 del `readme.md`, su anexo en este archivo y la línea de `CLAUDE.md` listan los 2 archivos en `app/config/tests/`.

No hice commit.

---

## Prompt 17 — Usuario

(Tras cerrar HB-06, sobre la sugerencia de `/openspec-verify-change`:) Alinea con `test_modelos.py`: todos los módulos de prueba están en español.

---

## Respuesta 17 — Claude

La tabla de capas decía `test_models.py`, pero HB-05 y HB-06 (y sus guías) usan `test_modelos.py`. Cambié en la capa de servicio y base de datos `test_models.py` por `test_modelos.py` y `test_forms.py` por `test_formularios.py`, en el apartado 2.6 del `readme.md`, su anexo en este archivo, `CLAUDE.md` ("Testing Rules") y la skill `implementar-ticket`. `test_services.py`, `test_selectors.py` y `test_templatetags.py` no cambian: repiten el nombre del módulo que prueban (`services.py`, `selectors.py`, `templatetags/`).

---

## Anexo — Texto final escrito en `readme.md` (sección 2)

### 2.1. Diagrama de arquitectura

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

#### 2.1.1. Diagrama de flujo de datos (DFD)

**Notación:** rectángulo = entidad externa · círculo = proceso · cilindro = almacén de datos · flecha continua = flujo de datos · flecha punteada = respuesta de error o flujo físico (fuera del sistema).

**Almacenes de datos** (el detalle de cada uno está en la sección 3 del readme):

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

### 2.2. Descripción de componentes principales

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| **Proxy inverso** | Nginx | Termina HTTPS (certificado de `mkcert`), sirve `static/`, aplica cabeceras de seguridad y reenvía el resto a Gunicorn. |
| **Servidor de aplicación** | Gunicorn | Ejecuta la aplicación Django (WSGI) con varios *workers*. |
| **Backend / web** | Python 3.12 + Django 5.2 LTS | Vistas, formularios, autenticación, autorización por grupos y lógica de negocio. |
| **Frontend** | Plantillas Django + Bootstrap 5 + HTMX | Interfaz responsive renderizada en el servidor. HTMX actualiza fragmentos de página (filtros, búsquedas) sin una SPA. |
| **API REST** | Django REST Framework + drf-spectacular | 3 endpoints JSON **de solo lectura** (existencias por entidad, búsqueda de medicamentos, reporte mensual) documentados en OpenAPI. La documentación interactiva (drf-spectacular y Swagger UI) queda fuera del MVP: es TK-13. |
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

### 2.3. Descripción de alto nivel del proyecto y estructura de ficheros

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

### 2.4. Infraestructura y despliegue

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

#### 2.4.1. Diagrama de contenedores (C4 – Nivel 2)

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

### 2.5. Seguridad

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

### 2.6. Tests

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
