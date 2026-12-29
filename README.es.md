# ACOMPAS

**Asistente conversacional de IA para pacientes con cáncer de páncreas.**

ACOMPAS ayuda a los pacientes con cáncer de páncreas a comprender su
documentación clínica y a prepararse mejor para sus consultas con el
oncólogo. No diagnostica ni sustituye el criterio médico: es una
herramienta de apoyo para la comprensión y la preparación.

🚧 **Proyecto en desarrollo.** Lanzamiento previsto: verano de 2027.
Más información: [acompas-ia.es](https://www.acompas-ia.es)

*[Read in English](README.md)*

---

## Qué es ACOMPAS

Un diagnóstico de cáncer de páncreas genera una gran cantidad de
documentación clínica llena de terminología especializada que puede
resultar difícil de comprender sin formación médica. ACOMPAS traduce
esa documentación a un lenguaje sencillo y ayuda a los pacientes a
preparar preguntas para sus consultas de oncología.

El proyecto está desarrollado por voluntarios, con carácter no
lucrativo, en colaboración con [ACANPAN](https://asociacioncancerdepancreas.org/),
la asociación española de pacientes con cáncer de páncreas.

## Cómo funciona (visión general)

- **Conversación asistida por IA**, con respuestas fundamentadas en
  guías clínicas y publicaciones médicas seleccionadas.
- **Privacidad desde el diseño**: los documentos clínicos se
  anonimizan antes de ser utilizados por el sistema. La identidad del
  paciente nunca se almacena en la base de datos de la aplicación.

Puedes encontrar más información sobre el proyecto en
[acompas-ia.es](https://www.acompas-ia.es).

## Estado del proyecto

Actualmente se encuentra en las primeras fases de desarrollo
(Fase 0 / Fase 1). Este repositorio se irá completando
progresivamente a medida que avance la implementación.

## Entorno de desarrollo

ACOMPAS utiliza Docker como entorno de desarrollo de referencia. El
objetivo es que todos los colaboradores puedan ejecutar los mismos
servicios localmente, independientemente del sistema operativo del
equipo anfitrión.

### Requisitos

- Git
- Docker Desktop con integración con WSL2 en Windows
- Docker Engine / Docker Compose en Linux o macOS

Para el flujo de desarrollo estándar no es necesario instalar
directamente Python, PostgreSQL ni Node.js en el equipo anfitrión.

### Windows y WSL2

Windows no incluye WSL ni una distribución de Linux por defecto. Docker
Desktop necesita ambos elementos para ejecutar los contenedores del
proyecto correctamente.

Instala primero Ubuntu desde **PowerShell como administrador**
(requiere Windows 10 versión 2004 / build 19041 o Windows 11):

```bash
wsl --install -d Ubuntu
```

Reinicia el equipo cuando te lo pida. Al abrir Ubuntu por primera vez,
te pedirá crear un usuario y una contraseña de Linux. Después,
comprueba que Ubuntu se ejecuta sobre la versión 2 de WSL:

```bash
wsl -l -v
```

La columna VERSION debe mostrar 2. Si aparece 1, corrígelo con:

```bash
wsl --set-version Ubuntu 2
```

Si WSL2 no arranca, asegúrate de tener
activada la virtualización en la BIOS/UEFI.

A continuación, indica a Docker Desktop que utilice ese entorno Linux. Abre
Docker Desktop > Settings > Resources > WSL integration, activa el
interruptor de Ubuntu y pulsa en Apply & restart.

Con Docker Desktop abierto, comprueba desde la terminal de Ubuntu que
Docker responde sin errores:

```bash
docker ps
```

Guarda siempre el repositorio dentro del sistema de archivos de Linux
(por ejemplo, en ~/acompas) y nunca en el disco de Windows (/mnt/c/...). Trabajar
entre ambos sistemas ralentiza mucho Docker y provoca errores de permisos en los archivos.

Para conservar los saltos de línea de Linux (LF) y evitar problemas de conversión
al formato de Windows (CRLF), configura Git dentro de Ubuntu:

```bash
git config --global core.autocrlf input
```

### Claves SSH

El clonado usa SSH, y **cada persona usa su propia clave**, registrada en su
cuenta de GitHub. La clave de la organización (`ACOMPAS-IA`) queda reservada
para la máquina que despliega, no para los portátiles (decisión #211).

Antes de clonar, comprueba con qué cuenta te identifica GitHub:

```bash
ssh -T git@github.com
```

El saludo esperado lleva **tu** nombre de usuario:

```
Hi <usuario>! You've successfully authenticated, but GitHub does not provide shell access.
```

Si el saludo muestra otra cuenta, la clave que ofrece tu equipo no es la tuya:
registra la tuya en <https://github.com/settings/keys>. Si aparece
`Permission denied (publickey)`, la clave no está cargada o no está registrada:

- `ssh-add -l` lista las claves cargadas en el agente. Si la tuya no aparece,
  cárgala con `ssh-add ~/.ssh/id_ed25519` (o la ruta de tu clave).
- Comprueba que esa clave está en la lista de claves de tu cuenta de GitHub.

Si prefieres no usar SSH y tienes la CLI de GitHub (`gh`), clona por HTTPS y
deja que ella autentique:

```bash
gh auth login --hostname github.com --git-protocol https
gh auth setup-git
```

### Primera configuración

Clona el repositorio y entra en el directorio del proyecto:

```bash
git clone git@github.com:ACOMPAS-IA/acompas.git
cd acompas
```

Crea el archivo de entorno local y mantenlo privado:

```bash
cp .env.example .env
chmod 600 .env
```

Inicia el entorno de desarrollo:

```bash
docker compose up -d --build
```

Comprueba los servicios en ejecución:

```bash
docker compose ps
```

El endpoint de salud del backend debe devolver:

```json
{"status":"ok"}
```

Puedes comprobarlo con:

```bash
curl http://localhost:8000/health
```

### Frontend

El frontend React se sirve en <http://localhost:5173> (o el puerto de
`FRONTEND_PORT`) y se recarga automáticamente al cambiar los ficheros
de `frontend/`.

Antes del primer `docker compose up`, crea la carpeta donde el
contenedor monta `node_modules`, para que sea de tu usuario:

```bash
mkdir frontend/node_modules
```

Si Docker ya la creó como `root`, bórrala y vuelve a crearla:

```bash
sudo rm -rf frontend/node_modules
mkdir frontend/node_modules
```

Sus comprobaciones se ejecutan dentro del contenedor:

```bash
docker compose exec frontend npm run lint
docker compose exec frontend npm run typecheck
docker compose exec frontend npm test
```

`node_modules` está en un volumen del contenedor. Después de cambiar
las dependencias del frontend, reconstruye el servicio y renueva ese
volumen:

```bash
docker compose up -d --build -V frontend
```

### Keycloak

`docker compose up -d` también arranca Keycloak en modo de desarrollo.
Su puerto solo se publica en `127.0.0.1`.

- Consola de administración: <http://localhost:8080> (o el puerto de
  `KEYCLOAK_PORT`).
- Credenciales del administrador inicial: `KEYCLOAK_BOOTSTRAP_ADMIN_USER`
  y `KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD` de `.env`. Son solo de desarrollo
  y se aplican al crear el volumen de Keycloak; si las cambias después,
  borra el volumen.
- El realm de ACOMPAS es `acompas` (nombre visible `ACOMPAS`). Su
  documento de descubrimiento OIDC está en
  <http://localhost:8080/realms/acompas/.well-known/openid-configuration>
  (o el puerto de `KEYCLOAK_PORT`). Sus roles, 2FA, política de
  contraseñas, protección contra fuerza bruta y procedimiento de
  reimportación están documentados en `infra/keycloak/README.md`.

Cuando `docker compose ps` muestre `keycloak` como `healthy`, aplica la
configuración post-importación si acabas de reimportar el realm y comprueba
que responde con:

```bash
scripts/apply-realm-config.sh   # obligatorio tras una importación limpia
scripts/check-keycloak.sh
scripts/check-realm.sh
```

El primer script es idempotente: aplica el perfil de usuario (edición del email
restringida al administrador) y retira `offline_access` del rol por defecto
efectivo. Una reimportación limpia borra ambos cambios y hay que repetir el
paso. El segundo comprueba el realm `master`; el tercero, el realm `acompas`,
incluido su rol por defecto efectivo. Si cambias `KEYCLOAK_PORT` en `.env`, los
scripts lo toman de ahí.

Los datos de Keycloak se guardan en el volumen `acompas_keycloak_data` y se
conservan entre arranques. Para empezar de cero:

```bash
docker compose rm -sf keycloak
docker volume rm acompas_keycloak_data
```

El prefijo del volumen es el nombre del directorio del proyecto
(`acompas` por defecto). Tras recrear el volumen, ejecuta
`scripts/apply-realm-config.sh` antes de `scripts/check-realm.sh`; el perfil de
usuario y la retirada de `offline_access` del rol por defecto efectivo no
forman parte del JSON importado y una reimportación limpia borra ambos cambios.

Los realms en JSON que se coloquen en `infra/keycloak/import/` se
importan al arrancar. El realm de ACOMPAS está definido en
`infra/keycloak/import/acompas-realm.json`.

Keycloak se reinicia solo cada vez que arranca Docker
(`restart: unless-stopped`) y ocupa su puerto aunque no estés trabajando
en ACOMPAS. Para pararlo sin borrar sus datos:

```bash
docker compose stop keycloak
```

`docker compose up -d --build backend` no lo arranca;
`docker compose up -d` sí.

### Lista blanca del piloto (ACO-015)

El piloto solo admite a los usuarios autenticados cuyo email está en la lista.
Configúrala en tu `.env` local no versionado, separada por comas; no subas
nunca direcciones reales:

```bash
EMAILS_AUTORIZADOS=paciente@example.com,otro@example.com
```

`docker-compose.yml` pasa la variable al servicio `backend`. La lista se lee en
cada petición, se le aplican `trim` y minúsculas y se compara de forma exacta:
no hay comodines ni patrones de dominio, y `*` es un carácter literal. Si la
variable falta o está vacía, el backend arranca igualmente pero rechaza todas
las peticiones protegidas con 403 `{"detail": "forbidden"}`; nunca permite a
todos.

Después de cambiar la lista, recrea el servicio para que Compose vuelva a leer
`.env`; un `restart` no basta:

```bash
docker compose up -d backend
```

Al arrancar, el backend solo registra el número de direcciones autorizadas,
nunca sus valores. Un rechazo no registra el email ni el `sub`.

La comprobación manual usa solo usuarios locales no versionados:
`paciente@example.com` en la lista y `paciente-sintetico@example.com` fuera de
ella, ambos con rol `paciente` y TOTP y sin `offline_access`.
`scripts/check-realm.sh` debe confirmar que solo el administrador puede editar
el email de un usuario; si falla, ejecuta `scripts/apply-realm-config.sh` y
repítelo. Con los usuarios creados, comprueba a mano que el autorizado no puede
editar su email en la consola de cuenta y que una petición con
`offline_access` contra un cliente que ofrezca el scope no devuelve un token
offline.

### Claude API (LLM gateway)

El backend solo llama a Claude API a través de `backend/app/services/llm_gateway/`.
La aplicación arranca sin estas variables; solo fallan las llamadas al gateway.

Para activarlas, rellena en tu `.env` local (la clave nunca se sube al repositorio):

- `ANTHROPIC_API_KEY`: tu clave de Anthropic.
- `LLM_MODEL`: el modelo de Claude. El proyecto aún no lo ha fijado (ADR pendiente).
- Opcionales: `LLM_MAX_OUTPUT_TOKENS` (4096), `LLM_TIMEOUT_SECONDS` (60) y
  `LLM_MAX_RETRIES` (2).

Solo se permite `ANTHROPIC_API_KEY` entre las variables `ANTHROPIC_*`. El
gateway rechaza cualquier otra con `not_configured` y registra solo su nombre.

Después recrea el backend para que las reciba:

```bash
docker compose up -d backend
```

### Rotación de la API key

La clave se gestiona manualmente (ADR-015). El titular de la clave del proyecto
es responsable de la rotación. Para rotar la clave o atender un incidente:

1. Revoca la clave en la consola de Anthropic.
2. Crea una clave nueva con el titular, la cuenta y el límite de gasto definidos.
3. Actualiza `ANTHROPIC_API_KEY` en tu `.env` local y mantén el archivo privado
   (`chmod 600 .env`). No lo subas nunca al repositorio.
4. Recrea el backend: `docker compose up -d backend`.
5. Comprueba `/health` y haz una llamada al gateway.
6. Revisa `docker compose logs backend` y ejecuta `scripts/check-secrets.sh`
   para revisar logs y commits.

Las claves personales son solo para desarrollo y la demo usa la clave del
proyecto (ADR-015 §2). La rotación automática queda fuera del Sprint 1.

### Umbrales de anonimización

El servicio de anonimización lee dos umbrales del entorno en cada llamada:

- `ANONYMIZATION_FINDING_THRESHOLD` (0,35): una detección por debajo se
  descarta como ruido y no se anonimiza.
- `ANONYMIZATION_DOCUMENT_THRESHOLD` (0,85): si la confianza del documento
  queda por debajo, el documento se retiene y no se devuelve texto anonimizado.

Ambos deben ser números entre 0 y 1, y el umbral de hallazgo no puede superar
al de documento; un valor inválido impide procesar. Se calibran con el corpus
sintético de ACO-051, así que ningún test fija su valor. En Docker, actualiza
`.env` y recrea el backend para cambiarlos.

### Detener el entorno

Para detener los servicios:

```bash
docker compose down
```

El volumen local de PostgreSQL se conserva salvo que se elimine
explícitamente.

### Flujo de desarrollo

Los cambios deben desarrollarse en ramas de funcionalidad y enviarse
mediante Pull Requests. Los pushes directos a `main` no forman parte
del flujo de trabajo habitual.

Ejemplo:

```bash
git switch -c feature/ACO-XXX-descripcion-corta
```

Antes de abrir un Pull Request, comprueba que los tests correspondientes
pasan correctamente y que el entorno Docker se inicia sin errores.

## Equipo

- **Miguel Martínez** — Fundador y responsable del proyecto.
- **Javier Pérez** — Consultor técnico y acompañamiento al equipo.
- **Luis del Olmo** — IA y procesamiento del lenguaje natural.
- **Candela Prieto** — Recuperación de información y RAG.

Buscamos ampliar nuestro equipo técnico de voluntarios, sobre todo en
backend y frontend. Si estás interesado en colaborar, ponte en contacto
con nosotros en info@acompas-ia.es.

## Colaboración

ACOMPAS se desarrolla en colaboración con **ACANPAN**, que aporta
contexto clínico, acceso a pacientes y validación del producto.

## Contacto

📧 [info@acompas-ia.es](mailto:info@acompas-ia.es)

## Licencia

Este proyecto está licenciado bajo [AGPL-3.0, versión 3](LICENSE) (`AGPL-3.0-only`).

Copyright (C) 2026 Miguel Martínez Conejo y colaboradores. Véase [NOTICE](NOTICE).
