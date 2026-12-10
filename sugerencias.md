# Sugerencias de instalación e incrementos para horus-devtool

Propuestas para que el flujo de `/ypd-build` pueda compilar y probar servicios Java (`yappy-trnxd-*`) desde la máquina de un desarrollador. Hoy el instalador no deja Maven disponible.

## Estado

- [x] **Punto 1** — Maven lo instala **Odin** (capacidad `maven`, ver punto 4): Apache Maven `3.9.16` (fuente de verdad: `MAVEN_VERSION` en el `toolchain.env` de Odin) en `~/.odin/tools/maven`, `mvn` en el PATH (sesión + `~/.bashrc`) y `MAVEN_HOME` exportado, con fallback `archive.apache.org`.
- [x] **Punto 3** — `verify()` chequea `mvn -v` y marca error explícito si falta.
- [x] **Punto 4** — Capacidad `maven` agregada a Odin (PR x-aolivares/odin-devtool#4) y `maven` sumado al `needs` de Horus; el `ensure_maven` directo que Horus tuvo un commit ya no existe. Orden de merge: primero Odin a `master`, después Horus.
- [ ] **Punto 2** — falta confirmar la versión de Java que exige `backend-parent` (el instalador pide 25).
- [ ] **Punto 5** — wrapper `mvnw` en los servicios Java: historia aparte, en cada repo.

## Hallazgos

- `install.sh` no tiene ningún paso para Maven. Las herramientas que asegura son: Python, Node, npm, Angular CLI, Java, AWS CLI, Session Manager Plugin y Kafka.
- Java se pide a Odin con `--need java` (`ensure_via_odin`). Si Odin no lo deja, `ensure_java` descarga Temurin 25 a `~/.horus/tools/java`.
- En la máquina de referencia no existe `~/.odin/tools/java` ni `~/.horus/tools/java`. El Java en el PATH viene de otra instalación (21.0.13).
- Los servicios `yappy-trnxd-*` heredan de `backend-parent` 13.1.1. Su memoria indica Java 25 para Spring Boot 4.
- `yappy-trnxd-backend-utility` no trae `mvnw`, así que depende de un Maven instalado globalmente.

## Sugerencias

### 1. Agregar Maven al instalador

- Crear `ensure_maven()` con el mismo patrón que `ensure_java`: detectar si `mvn -v` funciona, descargar el binario de Apache Maven y extraerlo en `$TOOLS_DIR/maven`.
- Fijar la versión en el archivo de versiones que ya usa `load_versions`, por ejemplo `MAVEN_VERSION=3.9.x` (confirmar la versión vigente antes de fijarla).
- Persistir el PATH con `persist_path` y exportar `MAVEN_HOME`, igual que `JAVA_HOME`.
- Agregar `maven` a la lista `needs` de `ensure_via_odin`, si Odin soporta ese runtime. Si no lo soporta, usar solo la descarga directa.

### 2. Confirmar la versión de Java

- `ensure_java` usa `JAVA_VERSION` con valor 25 por defecto. Confirmar que `backend-parent` compila con 25 y no con 21, antes de considerar Java 21 suficiente.
- En `verify()`, comprobar `java -version` contra `JAVA_VERSION` y reportar la versión real. Hoy no falla si la versión no coincide.

### 3. Verificación en `verify()`

- Agregar `mvn -v` a `verify()`, junto a los demás runtimes, con el mismo formato de salida.
- Si falla, marcar el error de forma explícita, en lugar de continuar en silencio.

### 4. Actualizar la lista de runtimes que Odin asegura

- Hoy `needs="python,node,npm,angular,java,awscli,session-manager,kafka"`. Agregar `maven` si Odin lo soporta.
- Confirmar con el equipo de Odin cómo se declara un runtime nuevo.

### 5. Wrapper de Maven en los repositorios

- Agregar `mvnw`, `mvnw.cmd` y `.mvn/wrapper` a `yappy-trnxd-backend-utility` y a los demás servicios Java. Así el build usa la misma versión de Maven en cada máquina, sin depender de la instalación global.
- Esto es un cambio en cada repositorio, no en Horus. Conviene coordinarlo con el equipo antes de hacerlo.

### 6. Caché de Maven y credenciales

- Dejar `~/.m2` como directorio de caché estándar. Hoy ya existe en la máquina.
- Si el build necesita un repositorio privado de Maven, Horus debería pedir las credenciales a través de `~/.m2/settings.xml`, sin guardarlas en el repo.

## Orden sugerido

1. Confirmar la versión de Java que exige `backend-parent` (punto 2).
2. Agregar `ensure_maven` y `verify` (puntos 1 y 3).
3. Ajustar la lista de Odin (punto 4).
4. Agregar el wrapper a los servicios (punto 5), en una historia aparte.
