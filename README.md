# Conductor DevTool

CLI toolkit para el flujo de desarrollo diario en Conductor: sesiones AWS, túneles SSM,
conexión a bases de datos Aurora, Kafka local y más.

## Requisitos previos

Instalar en este orden:

### 1. Python 3.14+

```
python --version   # >= 3.14
```

### 2. AWS CLI v2

```
aws --version
```

Descargar desde: https://aws.amazon.com/cli/

### 3. Session Manager Plugin

```
session-manager-plugin --version
```

Descargar desde: https://docs.aws.amazon.com/systems-manager/latest/userguide/install-plugin.html

### 4. Kafka

Estructura esperada en disco (configurable vía `KAFKA_PATH` en `backend/config/env.base`):

```
{KAFKA_PATH}/kafka-core/        # bin/, config/, libs/
{KAFKA_PATH}/kafka-ui/          # main.jar (Kafdrop)
{KAFKA_PATH}/temp-logs/         # logs de los procesos
```

Por defecto Kafka se instala dentro del repo (bajo `devkit/kafka`), sin rutas
absolutas: la ubicación vale para cualquier checkout.

```
devkit/kafka/kafka-core/         # bin/, config/, libs/
devkit/kafka/kafka-ui/           # main.jar (Kafdrop)
devkit/kafka/temp-logs/          # logs de los procesos
```

### 5. Java 17+ (solo para Kafdrop UI)

```
java --version
```

---

## Uso (devs)

La herramienta la instala y mantiene el maintainer. **No clonés ni instalés nada.**

¿Necesitás un cambio o un comando nuevo? Decile al maintainer y él lo integra.

## Onboarding (maintainer)

```bash
git clone git@github.com:x-aolivares/conductor-devtool.git
cd conductor-devtool
bash install.sh           # Bootstrap: instala el paquete + configura PATH
source ~/.bashrc
conductor setup               # Instala deps (backend + frontend), config, kafka
```

Si solo tocás una mitad del proyecto, no hace falta el setup entero:

```bash
conductor setup --front       # Solo npm install en frontend/
conductor setup --back        # Solo el backend (sin tocar frontend/)
```

`install.sh` es **solo bootstrap**: su único trabajo es hacer que el comando `conductor`
exista. No instala dependencias, porque eso vive en `conductor setup`
(`backend/cli/conductor_cli/cli.py`) y duplicar esa lógica en un script la haría divergir del
código. La primera corrida de `pip install -e .` tiene que vivir en el script por
la paradoja de bootstrap: el comando que instalaría las dependencias no puede
correr hasta que el comando mismo existe.

Después de cada commit:

```bash
conductor update              # git pull + pip install -e .
```

`conductor setup` hace todo automáticamente:

1. **Recursos del backend** — migra `build/`, `config/` y `data/` heredados desde la raíz hacia `backend/`, conservando los archivos locales ignorados; la suite vive en `backend/tests/`
2. **Shell integration** — agrega `eval "$(conductor init bash)"` al `.bashrc`
3. **Config files** — crea `backend/config/env.base` desde `backend/config/env.base.example` si no existe (los archivos de entorno como `env.dev`/`env.qa` deben crearse manualmente copiando un `.example`)
4. **Dependencias backend** — `python -m pip install -e .` (resuelve desde `docs/requirements.txt`, declarado dinámico en `pyproject.toml`)
5. **Dependencias frontend** — `npm install` en `frontend/` (resuelve desde `frontend/package.json`)
6. **Herramientas externas** — verifica que `aws` y `session-manager-plugin` estén instalados
7. **Kafka** — descarga server + UI si no están
8. **Perfil AWS** — verifica que el perfil configurado exista

Los pasos 1 a 4 y 6 a 8 son del backend y el 5 es el único de la web, así que
`--front` corre solo el 5 y `--back` corre todo menos el 5. Los dos flags a la vez
son un error. Sin flags se hace todo, como siempre.

Después del setup, editá los archivos de config con tus valores:

```bash
conductor edit           # Abre el proyecto en VS Code
# Editar backend/config/env.base (los archivos por entorno deben crearse a mano, p. ej. copiando backend/config/env.environment.example a backend/config/env.dev)
```

---

## Uso

### AWS

```bash
conductor aws session        # Iniciar sesion SSO (aws sso login)
conductor aws mfa             # Generar token MFA + configurar perfil
```

### Base de datos

```bash
conductor db up dev           # Tunnel + token (bloquea)
conductor db up dev -d        # Tunnel + token (background)
conductor db up qa -r         # Tunnel + auto-refresh cada 12 min
conductor db up qa -r -d      # Tunnel + auto-refresh en background
conductor db refresh dev      # Solo regenerar token y guardar en .env.local
```

### SSM Tunnels (port-forwarding)

```bash
conductor ssm connect 8080 qa cap              # Tunnel a cluster (bloquea)
conductor ssm connect 8080 qa cap -d           # Tunnel a cluster (background)
conductor ssm connect 8080,9090,3000 qa cap    # Multiples puertos (bloquea)
conductor ssm connect "8080 9090 3000" qa cap  # Multiples puertos (bloquea)
conductor ssm producer qa                # Tunnel a producer (bloquea)
conductor ssm producer qa -d             # Tunnel a producer (background)
conductor ssm kafdrop qa                 # Tunnel a Kafdrop UI
conductor ssm databricks dev             # Tunnel a Databricks
conductor ssm kill                       # Matar todos los túneles SSM activos
```

### Kafka local

```bash
conductor kafka up server                # Iniciar Kafka (KRaft)
conductor kafka up server -d             # Iniciar Kafka en background
conductor kafka up ui                    # Iniciar Kafdrop UI
conductor kafka up ui -d                 # Kafdrop UI en background
conductor kafka up clean                 # Resetear storage de Kafka
conductor kafka down                     # Detener Kafka
```

### Workflows compuestos

```bash
conductor workflow debug-local qa        # Sesion AWS + tunnel DB + Kafka + agents
```

### Utilidades

```bash
conductor version                        # Version instalada
conductor config                         # Mostrar config actual
conductor config dev                     # Mostrar config de un ambiente
conductor home                           # Ir al directorio del proyecto
conductor setup                          # Onboarding inicial (backend + web)
conductor setup --front                  # Solo dependencias de la web (npm install)
conductor setup --back                   # Solo el backend (sin tocar frontend/)
conductor reload                         # Reinstalar paquete + recargar .bashrc
conductor edit                           # Abrir proyecto en VS Code
conductor py-purge                       # Limpiar cache pip
```

### Web de Region Sync

```bash
conductor web --build                    # Compilar el frontend Angular + abrir la web
conductor web --no-browser               # Servir sin abrir el navegador
conductor web --port 9000                # Servir en otro puerto
```

Por defecto sirve en `http://127.0.0.1:8765`. No es 8000 a propósito: ese puerto
es el default de vLLM, y el plugin de auto-descubrimiento de OpenCode sondea
`http://127.0.0.1:8000/health` y `/v1/models` cada 30 segundos. Con la web en el
8000, esos GET caían en el catch-all de la SPA, respondían 200 con el
`index.html` y ensuciaban el access log con dos líneas cada medio minuto.

La web (diff de DB, compilación entre ambientes, consultas SQL y migraciones de
datos, diff de parámetros/secretos) se sirve desde `frontend/` (Angular). El
frontend **no se commitea compilado**: si no existe `frontend/dist/browser`,
`conductor web` avisa que falta el build. Para compilar el frontend hace falta
**Node.js >= 24.15**:

```bash
cd frontend && npm install && npm run build
```

#### Modo desarrollo: recargar sin reiniciar la API

`conductor web` sirve los archivos de `frontend/dist/browser` leyendo del disco en
cada request, así que **no hace falta reiniciar la API cuando cambia el
frontend**: alcanza con recompilar y recargar el navegador.

```bash
# Terminal 1 — recompila solo, ~0.5s por cambio
cd frontend && npm run watch

# Terminal 2 — sirve la API (--no-build evita recompilar, ya lo hace el watch)
conductor web --no-build
```

`npm run watch` escribe en el mismo `dist/browser` que sirve la API, en
configuración `development` (sin hash de nombre ni minificación). Guardas el
archivo, esperás el "Bundle generation complete" y recargás el navegador.

Sólo hay que reiniciar `conductor web` cuando cambia el **backend** (Python).

---

## Nueva sintaxis (Docker-like)

La CLI soporta una sintaxis nueva inspirada en Docker, con retrocompatibilidad total:
los comandos viejos (`conductor db up`, `conductor ssm ...`, `conductor kafka up ...`) siguen funcionando.

```bash
conductor run db dev              # Tunnel + token (bloquea)
conductor run db dev -d           # Tunnel + token (background)
conductor run db qa -r            # Tunnel + auto-refresh cada 12 min
conductor run db qa -r -d         # Tunnel + auto-refresh en background

conductor run tunnel 8080 qa cap  # Tunnel a cluster
conductor run tunnel producer qa  # Tunnel a producer
conductor run tunnel kafdrop qa   # Tunnel a Kafdrop UI
conductor run tunnel databricks dev  # Tunnel a Databricks

conductor run kafka server -d     # Kafka en background
conductor run kafka ui -d         # Kafdrop UI en background
conductor run kafka clean         # Resetear storage de Kafka
conductor run workflow dev        # Ejecutar el workflow executor

conductor stop kafka              # Detener Kafka server
conductor stop kafka ui           # Detener Kafdrop UI
conductor stop tunnel             # Matar túneles SSM activos

conductor login aws               # Iniciar sesion SSO
conductor login mfa <user> <token>  # Generar credenciales MFA

conductor exec aws dev s3 ls      # Ejecutar aws con el profile/region del entorno

conductor logs db dev             # Logs del tunnel de DB
conductor logs kafka server -f    # Seguir logs de Kafka server
conductor logs tunnel -n 100      # Ultimas 100 lineas de los túneles
```

---

## Flujo tipico: debug local

```bash
# 1. Iniciar sesion AWS
conductor aws session

# 2. Tunnel a base de datos + auto-refresh
conductor db up qa -d

# 3. (Opcional) Tunnel a cluster para probar endpoints
conductor ssm connect 8080 qa cap -d

# 4. Iniciar Kafka
conductor kafka up server -d

# 5. Iniciar Kafdrop
conductor kafka up ui -d

# 6. Levantar el Kafka Agent (puerto 9091)
# Desde la web: Workflow → Kafka local → panel «Kafka Agent» → Levantar.
# Desde la terminal:
python -m conductor_api.kafka_agent_server

# 7. Al terminar, limpiar
conductor ssm kill
conductor kafka down
```

## Detener procesos en background

| Que inicio | Como detener |
|---|---|
| `conductor db up ... -d` | `conductor ssm kill` |
| `conductor ssm connect ... -d` | `conductor ssm kill` |
| `conductor kafka up server -d` | `conductor kafka down` |
| `conductor kafka up ui -d` | `conductor kafka down` |
| `python -m conductor_api.kafka_agent_server` | «Parar» en el panel «Kafka Agent» de la web |
