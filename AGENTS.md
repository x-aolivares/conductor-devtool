# horus-devtool — Agent Instructions

## Nombrado de iniciativas

Todo trabajo se agrupa en una **iniciativa**: un cambio pequeño y entregable, con un
nombre que el equipo reconoce (ej. "Horus sin Kafka local"). Este repo no tiene
tracker de tickets, así que el **código de la iniciativa** se genera con una regla fija:

```
<SIGLAS>-<AAAAMM>          ejemplo: HSKL-202612
```

- **SIGLAS**: primera letra de cada palabra del nombre, en mayúsculas y sin acentos.
  Solo se omiten estas palabras: `de, del, la, las, el, los, en, y, a, un, una`.
  Quedan entre 2 y 8 letras.
  - "Horus sin Kafka local" → `HSKL`
  - "Yappy comercial en otros bancos" → `YCOB`
- **AAAAMM**: año y mes en que se definió la iniciativa (`date +%Y%m`). Es fijo: no
  cambia aunque el trabajo siga el mes siguiente.

### Cómo crear una iniciativa (agentes)

1. Pídele al mantenedor el **nombre de la iniciativa en palabras**. No lo inventes
   ni lo deduzcas.
2. Calcula las siglas con la regla, propón el código (ej. `HSKL-202612`) y **espera
   su confirmación**. Si salen menos de 2 o más de 8 letras, pídele las siglas.
3. Verifica que no exista: `git ls-remote --heads origin "release/<CODIGO>"`. Si
   existe, detente y pregunta: ¿es la misma iniciativa (se reutiliza) o es otra
   (hay que cambiar las siglas)?
4. Con el código confirmado: `git fetch origin`, crea `release/<CODIGO>` desde
   `origin/master` y pushéala sin commits; luego crea
   `feature/<CODIGO>-<descripcion-corta>` también desde `origin/master` (no
   desde la release: ambas ramas nacen de master).

La descripción corta va en minúsculas y con guiones
(`feature/HSKL-202612-quitar-compose`). Varias features de la misma iniciativa
comparten el código y cambian la descripción.

## Ramas

El repo tiene ramas protegidas (rulesets de GitHub). Un `git push` directo a una
rama protegida falla, y no hay que intentar rodearlo.

| Rama | Qué es | Nace de | Va hacia |
|---|---|---|---|
| `master` | Producto final, lo que usa el usuario | — | — |
| `release/<CODIGO>` | Un entregable pequeño (días, no meses) | `master` | `master` |
| `feature/<CODIGO>-<descripcion>` | El trabajo concreto de una iniciativa | `master` | `release/<CODIGO>` |

No hay rama `development` (eliminada): todo nace de `master`.

Reglas:

- **Nunca** commitees ni pushees a `master` ni `release/*`.
- Se trabaja siempre en `feature/<CODIGO>-<descripcion>`, creada desde
  `master`. El `<CODIGO>` (`SIGLAS-AAAAMM`) es el mismo en la release, en
  la feature y en el scope de los commits.
- El PR de una feature va **solo** hacia su `release/<CODIGO>`.
- El PR de `release/<CODIGO>` hacia `master` lo abre y aprueba el mantenedor.
- Cualquier otra combinación origen → destino la rechaza el check
  `validar-flujo-de-ramas`. Una release debe cumplir
  `^release/[A-Z]{2,8}-20[0-9]{2}(0[1-9]|1[0-2])$`.
- Si `git branch --show-current` no devuelve una `feature/<CODIGO>-...` válida,
  **detente y pregunta** antes de modificar nada.
- Si la iniciativa no tiene su `release/<CODIGO>`, sigue
  [Cómo crear una iniciativa](#cómo-crear-una-iniciativa-agentes). No uses otra rama.

### Cómo está protegido

- `.github/CODEOWNERS`: toda aprobación pasa por el mantenedor.
- `.github/workflows/validar-flujo-de-ramas.yml`: valida origen → destino en cada PR.
- Rulesets sobre `master` y `release/**`: PR obligatorio, 1
  aprobación de code owner, checks obligatorios (`validar-flujo-de-ramas` y los
  tres jobs de CI), sin force push.
- Método de merge: `squash` para feature → release; `merge` para release → master.
- **Los nombres de los checks son parte del contrato.** Renombrar un job de
  `ci.yml` o de `validar-flujo-de-ramas.yml` rompe el ruleset: el check requerido
  deja de existir y todos los PR quedan bloqueados. Si hay que renombrar uno,
  se actualiza el ruleset en el mismo cambio.

## Versioning

La versión de `pyproject.toml` se sube **una sola vez por release**, en la rama
`release/<CODIGO>`, antes de mergearla a `master`. **Las ramas `feature/*` no
tocan la versión**: si dos features del mismo release la subieran, cada PR
chocaría con el otro.

| Tipo de cambio | Formato | Rango | Ejemplo |
|---|---|---|---|
| Ajuste pequeño (bug fix, tweak) | `0.2.x` | x: 0–9 | `0.2.0` → `0.2.1` |
| Ajuste significativo | `0.x.0` | x: 0–9 | `0.2.0` → `0.3.0` |
| Nueva funcionalidad mayor | `x.0.0` | x: 0–∞ | `0.2.0` → `1.0.0` |

Si el release agrupa varios cambios, la versión la define el de mayor alcance.

## Convención de nombres de comandos

Los comandos se piensan como una conversación con la terminal: **verbo humano
+ objeto**, sin siglas obligatorias. Ejemplos: `odin open horus`,
`odin install --dependencies python:3.15.3`, `ares run`, `ares sync`.

- El **entrypoint manda**: `odin`, `ares`, `horus` + verbo. Nunca verbos sueltos
  que colisionen con binarios del sistema (`run`, `sync`, `build` a secas).
- Una sola fuente por concepto: la navegación va a un repo es `odin open
  <proyecto>`; ver/servir el README de un proyecto es `odin readme <proyecto>`.
  Los proyectos **no** mantienen comandos propios equivalentes
  (nada de `groot`, `horus edit`/`home`, ni `mdopen --<proyecto>` propio).
- Renombrar = agregar el nombre humano y conservar el viejo como **alias**
  (compatibilidad), nunca borrar funcionalidad ni cambiar parámetros.
- Los alias cortos históricos (`mrun`, `gfp`, …) se retiran solo cuando el
  mantenedor lo confirme; mientras tanto siguen funcionando.
- Superficie mínima: si dos comandos hacen lo mismo, queda uno. Si un flag
  solo sirve para un caso raro, va a `.env`/config, no a la CLI pública.

## Principles

- **Modular** — cada dominio en su propio módulo (`aws/`, `db/`, `ssm/`, `kafka/`, `workflow/`)
- **Retrocompatible** — no romper comandos existentes. Si un cambio altera comportamiento, version mayor
- **Versionable** — todo cambio se versiona, se commitea y se pushea (por el flujo de ramas)

## Estándar de diseño (frontend)

El `frontend/` sigue el sistema visual de Apple: los colores, radios, elevación y
movimiento de las
[Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/design-principles).
**Es el estándar del proyecto, no una preferencia:** un control nuevo se hace con
esta escala, no eligiendo un valor suelto.

### Cómo se aplica

Los tokens viven todos en `frontend/src/styles.scss`. **No escribas un color, un
radio ni un tiempo de transición literal en una plantilla o en un `styles` de
componente** — usá el token. El motivo es concreto: cada valor tiene una versión
distinta en claro y en oscuro, y un literal se ve bien en un tema y cortado en el
otro.

| Qué | Tokens | Valores |
|---|---|---|
| Tinta | `--sys-text`, `--sys-text-secondary` | `#1d1d1f` / `#f5f5f7`; secundario `#6e6e73` / `#a1a1a6` |
| Superficies | `--sys-bg`, `--sys-surface`, `--sys-elevated`, `--sys-hover-bg`, `--sys-selected-bg`, `--sys-code-bg` | fondo `#ffffff` / `#1c1c1e`; superficie `#f5f5f7` / `#000000` |
| Línea | `--sys-border` | `#d2d2d7` / `#38383a` |
| Acento | `--sys-blue`, `--sys-blue-hover`, `--sys-blue-on` | `#0071e3` / `#0077ed`; en oscuro `#0a84ff` / `#409cff` |
| Semánticos | `--sys-success`, `--sys-success-text`, `--sys-success-bg`, `--sys-success-border`, `--sys-warning`, `--sys-warning-text`, `--sys-warning-bg`, `--sys-warning-border`, `--sys-danger`, `--sys-danger-text`, `--sys-danger-bg`, `--sys-danger-border` | verde `#34c759`/`#30d158`, ámbar `#ff9500`/`#ff9f0a`, rojo `#ff3b30`/`#ff453a` |
| Radios | `--sys-radius-sm`, `--sys-radius-md`, `--sys-radius-lg`, `--sys-radius-pill` | 6 / 10 / 14px / píldora |
| Elevación | `--sys-shadow-sm`, `--sys-shadow-md`, `--sys-shadow-lg` | tres niveles; en oscuro van más densos |
| Movimiento | `--sys-ease`, `--sys-dur-fast`, `--sys-dur` | `cubic-bezier(0.4, 0, 0.2, 1)`, 0.15s / 0.25s |
| Medidas | `--sys-control-h`, `--sys-control-pad-x` | 2.5rem (40px) / 1.125rem |
| Foco | `--sys-focus-ring` | halo del anillo de foco |
| Tipografía | `--sys-sans`, `--sys-mono` | tipografía del sistema del usuario |

Son 39 tokens en total y esta tabla los cubre todos: si agregas uno, agregalo
acá.

En modo oscuro, `html[data-theme='dark']` **redefine** los tokens. Un componente
no consulta el tema: consume la misma variable y hereda el valor del tema activo.

### Reglas que ya se pagaron de una romperse

- **El prefijo es `--sys-`, no `--bb-`.** El `--bb-` era la paleta de BBit, que
  este frontend dejó de usar. No lo re-introduzcas ni como alias.
- **Nada de `Cascadia Code` como primera fuente.** Es una fuente de Windows: en
  una Mac el bloque de código caía a Consolas y se veía distinto según el SO.
  Arrancá siempre por `var(--sys-mono)` o `var(--sys-sans)`, que resuelven a la
  tipografía del sistema del usuario — que es el criterio del HIG: nunca una
  fuente incrustada salvo la de marca.
- **Valdema es sólo el wordmark.** Es la única fuente de marca del producto y
  vive en `.sidebar .brand`. No la lleves a otra parte.
- **El `.secondary` y el toggle de tema conservan el `outline` en el foco.** Su
  borde ya es del color de acento, así que el anillo de acento no se distingue
  del control. Es la excepción consciente a la regla del anillo.
- **Todo movimiento nuevo respeta `prefers-reduced-motion`.** Si agregas una
  animación o una transición, agregala también al bloque del final de
  `styles.scss`. Una animación de *entrada* es la que más molesta, porque no se
  puede esquivar mirando.
- **El `--sys-control-h` no sube a 44px.** 44px es el área táctil de iOS y
  duplicaba la altura de cada barra de filtros. Este frontend corre en puntero y
  con muchos controles por pantalla; 40px conserva el aire sin regalar espacio de
  trabajo.

### Lo que este estándar todavía no cubre

**El `confirm()` nativo ya no está.** El issue #6 quedó resuelto: el frontend
Angular no tiene ninguna llamada a `confirm()`. Todas las acciones que piden
confirmación pasan por `components/notice-modal/notice-modal.ts`, que tiene los
dos desenlaces —cancelar y confirmar— que el `confirm()` del navegador no
tenía. Ese componente además confirma varias filas a la vez, que es justo lo
que `confirm()` no podía expresar.

(Las seis llamadas que este documento mencionaba estaban en los `.js` legacy
de `backend/api/horus_api/static/`, que eran el frontend anterior y ya no se
sirven. Se borraron junto con el resto del frontend vanilla.)

**Lo que sí falta, y es real:** `notice-modal.ts` declara `role="dialog"` y
`aria-modal="true"`, pero **no tiene foco preso** y **no devuelve el foco** al
elemento que lo tenía cuando se cierra. El teclado sale del diálogo al fondo de
la página y vuelve a empezar desde arriba. `components/busy-modal/busy-modal.ts`
sí lo hace —guarda `document.activeElement` y lo restaura—; `notice-modal`
debería copiar ese patrón y agregar el ciclado de Tab.

## Workflow

When a user requests an adjustment:

1. Start from `master`: create the work branch
   `feature/<CODIGO>-<descripcion>` from `origin/master` and work there.
   (Direct edits on `master` are only for the maintainer's own one-line
   tweaks; the default for every requested change is the feature branch.)
2. Make the code change (do **not** touch `version` in `pyproject.toml` unless
   the maintainer asks for a bump/release; it is bumped once per release,
   see [Release](#release))
3. Run the gate: `python -m pytest` (includes the ruff gate) and
   `python -m ruff check backend backend/tests`
4. `git add -A && git commit -m "tipo(<CODIGO>): descripción concisa"` (on the
   feature branch)
5. **Regression before merge (mandatory)**: re-run the gate plus a real
   end-to-end pass of the touched flow (full `install.sh` run against the
   touched runtime/CLI). Only when the result is correct end-to-end
   ("perfecto tal cual") do you merge.
6. **Close every task by merging to `master` and pushing immediately**:
   `git checkout master && git merge --no-ff feature/<CODIGO>-<desc> &&
   git push origin master` (direct, admin bypass). Done means *remote*:
   verify `git status` is clean and `origin/master` has the new commit, so
   the change is usable right away from the remote one-liner. Delete the
   feature branch after merging. Only open a PR (feature → release) when
   the maintainer explicitly asks for the full flow; never leave work
   sitting only on a feature branch.

The initiative code goes in the scope of the message — see
[Commit message format](#commit-message-format).

If the change touches the API contract, regenerate the client in the same
commit: `cd frontend && npm run api:gen`. CI checks both halves — the spec
(`frontend/openapi.json`) and the generated client (`frontend/src/app/api-gen/`)
— and a stale one compiles fine and fails at runtime.

## Release

Lo hace el mantenedor (o un agente a pedido suyo) en `master` directo (fase de
desarrollo actual, bypass admin):

1. Bumpear `version` en `pyproject.toml` según la tabla de [Versioning](#versioning)
2. Commit: `chore(<CODIGO>): bump versión a X.Y.Z`
3. `git push origin master` y verificar que el remoto lo tenga

Con flujo completo (para otros colaboradores o cuando lo pida el mantenedor):
en la rama `release/<CODIGO>`, cuando las features ya están mergeadas y
probadas, abrir un PR hacia `master` con método de merge `merge`; el
mantenedor revisa, prueba la app y mergea. Nada se mergea sin su aprobación.

## CI

`.github/workflows/ci.yml` is where the gate really runs. It runs on every PR
towards `master` and `release/**`, **without `paths` filters**:
a required check that does not run leaves the PR blocked forever. Three jobs:

- **backend** (Linux): ruff, pytest with coverage, and the check that
  `frontend/openapi.json` is up to date. Coverage cannot drop below 85%
  (`--fail-under`); it is at 90% today.
- **frontend** (Linux): the Vitest suite, the production build, and the check
  that the generated client is up to date.
- **windows** (Windows): pytest. It exists because the product is Windows-first
  (`taskkill`, the Toolhelp API for the process table) and the Windows
  assertions are marked with `skipif`, so on Linux they never ran at all.
  Without that job, half of `process_identity` was unverified.

The three jobs are **required checks** in the rulesets, together with
`validar-flujo-de-ramas`. Do not rename them (see [Ramas](#ramas)).

The `prettier` check is **informative** (`continue-on-error`): the repo is not
formatted yet — 147 files — and reformatting in the middle of a real change
hides the diff and moves whitespace inside Angular templates, which is text
that gets rendered. When the reformat lands as its own commit, that step
becomes blocking.

## Repo hygiene

Caches and machine-local artifacts do not go in the repo. `.gitignore` covers
`.angular/`, `.atl/`, `.pytest_cache/` and `.ruff_cache/`; if you see one of
them staged, it is a mistake, not a convention.

## Lint gate (ruff)

`ruff` runs with a deliberately narrow selection — `F821`, `F811`, `E9` — defined
in `pyproject.toml` and enforced by `backend/tests/test_ruff_gate.py`, so it runs with
`pytest`. It exists because a `NameError` shipped in `horus setup` (it called
`_win_to_posix` while the function is `win_to_posix`) and the command had never
completed for anyone.

Style rules are intentionally **not** enforced. Notably `F841` must stay off:
`backend/cli/horus_cli/workflow/executor.py` calls `session.multiple.pf(...)` for its side
effect (opening port-forwards) and discards the return value, so "fixing" that
warning would tear down working tunnels.

If you add a rule, update `backend/tests/test_ruff_gate.py::test_ruff_config_is_scoped_to_correctness_rules`
in the same commit, and say in the description why the rule is safe here.

## Commit message format

Use conventional commits (tipo en inglés, descripción en español) **con el código de la iniciativa en el scope**:

```
tipo(<CODIGO>): descripción concisa en español
```

- `feat(HSKL-202612):` — new feature
- `fix(HSKL-202612):` — bug fix
- `refactor(HSKL-202612):` — code restructuring
- `docs:` — documentation only
- `chore:` — tooling, config, dependencies

El **código de la iniciativa** (`SIGLAS-AAAAMM`, ver [Nombrado de iniciativas](#nombrado-de-iniciativas))
es el mismo que va en las ramas (`feature/HSKL-202612-...`, `release/HSKL-202612`). Números de
GitHub (`#12`) son otra cosa y no van en el scope.

Reglas del scope:

- **Obligatorio** para `feat`, `fix` y `refactor`: todo cambio de comportamiento lleva su iniciativa.
- **Opcional** para `chore` y `docs`: esas cosas no siempre pertenecen a una iniciativa.
- Sale de la rama actual: `git branch --show-current` → `feature/HSKL-202612-quitar-compose` → scope `HSKL-202612`.
  Si el commit va a un `release/`, se usa el código del release.
- Si el trabajo no tiene iniciativa todavía, **créala primero** (ver
  [Cómo crear una iniciativa](#cómo-crear-una-iniciativa-agentes)) y recién ahí
  commiteá. No inventar un código.
- Un commit que cubre varias iniciativas va con la principal en el scope; las demás se mencionan en el
  cuerpo.

El mensaje debe ser descriptivo: sujeto corto en español y, si el cambio es grande, un cuerpo
con viñetas detallando qué se tocó.

> El historial anterior usaba el sufijo `(#2)` al final del asunto
> (ej: `feat: portar paleta BBit con modo oscuro (#2)`) o códigos `REP-XXXXXX`. Esos
> formatos quedan superados: el código de la iniciativa va ahora en el scope. No
> reescribas historia para adaptarlo.

Ejemplos:

```
feat(HSKL-202612): quitar Kafka del entorno de desarrollo local
fix(HSKL-202612): el comando setup no falla si falta el compose
refactor(YCOB-202701): agrupar los recursos del backend bajo backend/
chore(HSKL-202612): bump versión a 0.3.0
chore: bumpear ruff a 0.15
```

## Config files

Files under `backend/config/env.*` (without `.example`) are gitignored. Legacy
root-level `config/env.*` files remain ignored during migration.
Never commit real credentials or environment-specific values.
Always update the `backend/config/*.example` templates when the config shape changes.

## Dependencias compartidas (sync con bbit-release-manager)

Este paquete y `bbit-release-manager` viven en el mismo entorno editable y
comparten convenciones. Mantené el **stack común** alineado en `docs/requirements.txt`:

- `typer`, `rich`, `python-dotenv` (runtime)
- `pytest`, `coverage` (`docs/requirements-dev.txt`)

El runtime distintivo (AWS/Kafka/DB en este repo; Bitbucket/CircleCI/SSM en
bbit) puede y debe diferir — son dominios distintos. Al tocar una dep común,
actualizala en AMBOS repos y commitealos juntos para no generar drift.