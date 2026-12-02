# Python Apps Frontend Manager

**English** · [Español](README.es.md)

AI agents that review the UX of your **Django or Flask** app, fix what you choose and restyle its interface. **Every
change and every figure is re-checked by an independent verifier agent.** They run inside
[Claude Code](https://claude.com/claude-code), and a generated version runs in [OpenCode](https://opencode.ai).

It is built for backend developers who make server-rendered apps (Django templates, Jinja2) and don't know much
frontend. You ask in plain words: *"review the UX of my app"*, *"fix findings 1, 3 and 5"*, *"apply the glass
style"*. The agents measure real pages in a real browser, work on a copy of your repository, and hand you a report
with evidence and the decisions that are yours to make.

![Baby Buddy, before and after: a slider sweeps from the original app to the version with the agents' UX fixes and the glass style](docs/img/babybuddy_antes_despues.gif)

*[Baby Buddy](https://github.com/babybuddy/babybuddy), an open-source Django app: the original on the left, and on the
right after 21 verified UX fixes and the `cristal` style, done by the agents in one unattended run. To compare 12
screens on desktop and mobile with a slider, clone the repository and open
[`docs/comparador/index.html`](docs/comparador/index.html) in your browser.*

> **Status: v0.2, experimental.** Tested on three real apps: a Django app with about 200 screens, a Flask app with
> Alpine.js and Bootstrap 5 with 85 screens, and Baby Buddy (Django, 180 screens), run end to end without a person at
> the keyboard. Read [What it does not do](#what-it-does-not-do) before you use it. Changes: [CHANGELOG.md](CHANGELOG.md).

---

## Contents

- [What you get](#what-you-get)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation (Claude Code)](#installation-claude-code)
- [Installation (OpenCode)](#installation-opencode)
- [First use, step by step](#first-use-step-by-step)
- [What the agents deliver](#what-the-agents-deliver)
- [Safety: what they touch and what they don't](#safety-what-they-touch-and-what-they-dont)
- [Running unattended (`claude -p`)](#running-unattended-claude--p)
- [Time and cost](#time-and-cost)
- [What it does not do](#what-it-does-not-do)
- [Exit codes of the tools](#exit-codes-of-the-tools)
- [Repository layout](#repository-layout)
- [Language](#language)
- [License](#license)

---

## What you get

Five agents and one guide for the main session:

| Agent | What it does | Changes code? |
|---|---|---|
| **preparador** (preparer) | Recognises your project and starts it in isolation: its own environment, a throwaway database and no external services. Seeds fake data, lists every screen and how to log in, installs your test suite, and writes the **adapter** the other agents use. Run it once per project. | No (works outside your repo) |
| **revisor-ux** (UX reviewer) | Measures every screen against **84 checkable criteria**: contrast, type, spacing, buttons, forms, states, navigation, figures and keyboard. Returns findings with priority and evidence. | No |
| **corrector-ux** (UX fixer) | Fixes the findings **you choose**, at their cause and with your project's own pieces, on a copy. Proves each fix and declares every visible side effect. | Yes, on a copy |
| **estilista** (stylist) | Applies a visual style from its catalogue, checks it against your design document first and stops if they clash. Proves the result with before/after screenshots, contrast measured on the real background and your tests. | Yes, on a copy |
| **verificador** (verifier) | Re-measures what another agent claims with a fixed script, and returns a verdict table: confirmed, false, false by omission or not checked. **It never fixes anything.** | No |

The main session follows the **`flujo-interfaz`** skill: it launches the agents in order, gives each one its brief and
ports, and stops to ask you when a decision is yours.

Under the agents there are about 45 deterministic **Python tools** (Playwright and Pillow). They do the measuring:
contrast in pixels, the accessibility tree, keyboard and dialog probes, fixed bars at many widths, data states (0 and
N items), HTML before/after, what gets sent to the server, missing translations… **The figures come from the tools,
not from the model.**

### Style catalogue

| Style | Look | Light | Dark |
|---|---|---|---|
| `cristal` | Frosted glass: translucent bars and cards over soft shapes, monochrome | <a href="skills/estilista/estilos/cristal/muestra_claro.png"><img src="docs/img/estilos/cristal_claro.jpg" width="240" alt="cristal style, light"></a> | <a href="skills/estilista/estilos/cristal/muestra_oscuro.png"><img src="docs/img/estilos/cristal_oscuro.jpg" width="240" alt="cristal style, dark"></a> |
| `parte-de-ejercicio` | Operator console, dark only: graphite steps, one ochre marking ink, 1 px rules, monospaced figures | — | <a href="skills/estilista/estilos/parte-de-ejercicio/muestra_oscuro.png"><img src="docs/img/estilos/parte-de-ejercicio_oscuro.jpg" width="240" alt="parte-de-ejercicio style, dark"></a> |
| `grafito` | **New in v0.2.** Monochrome with no accent colour: pearl cards floating on a blue-grey gradient and near-black graphite pieces. The important piece stands out by inverting light and dark. Pill buttons, very heavy tight headings. *On trial: not used in production yet* | <a href="skills/estilista/estilos/grafito/muestra_claro.png"><img src="docs/img/estilos/grafito_claro.jpg" width="240" alt="grafito style, light"></a> | <a href="skills/estilista/estilos/grafito/muestra_oscuro.png"><img src="docs/img/estilos/grafito_oscuro.jpg" width="240" alt="grafito style, dark"></a> |

Click a preview to see the whole sample. Each style has a card (`ficha.md`) with its values, measured contrast and
when **not** to use it, its CSS and a live sample (`muestra.html`) in `skills/estilista/estilos/`. Ask *"what styles
do you have?"* and the stylist shows you the catalogue.

---

## How it works

```
preparador ─► revisor-ux ─► verificador ─► YOU choose findings ─► corrector-ux ─► verificador ─► YOU decide to merge
                                     └──► estilista ─► verificador ─► YOU decide
```

Three ideas carry the whole system:

1. **Nothing reaches you unverified.** In testing, the verifier found something in *every* report: inflated
   figures, "fixed" cases that had only stopped being visible, and regressions the fixer did not declare. It took
   20–50 minutes against the agent's 1–2 hours.
2. **"Not measured" never counts as "fine".** A page that failed to load, an error page, a dialog that could not be
   opened, an animation that could not be sampled: each is named in the output as not measured, with its reason.
   It never quietly disappears.
3. **The agents stop and ask.** If a style clashes with your design document, or a fix would change your design,
   you get a decision with options, not a fait accompli.

---

## Requirements

- **Claude Code** (CLI, desktop or IDE extension), or **OpenCode V2** (see below).
- **Python 3.11+** for the tools, plus `playwright==1.62.0` and `pillow==13.0.0` (`requisitos.txt`).
- **Chromium for Playwright** (`python -m playwright install chromium`).
- **git.** The agents work on `git worktree` copies.
- **Your app must run locally:** a Django or Flask project with its own virtual environment. The preparer creates a
  throwaway database, so you don't need production data.
- **On Windows:** Git Bash. Tested on Windows Server 2022; Linux and macOS should work but are not tested yet.

---

## Installation (Claude Code)

**1. The agents, as a plugin (recommended).** Inside Claude Code (2.1.275 or later):

```
/plugin install frontend-manager --marketplace cestort/Python_Apps_Frontend_Manager
```

From a terminal it is the same: `claude plugin install frontend-manager --marketplace cestort/Python_Apps_Frontend_Manager`.
On older versions, first `/plugin marketplace add cestort/Python_Apps_Frontend_Manager`, then
`/plugin install frontend-manager@python-apps-frontend-manager`. Run `/reload-plugins` or restart Claude Code.

As a plugin, every name carries the `frontend-manager:` prefix: the agents are `frontend-manager:revisor-ux`,
`frontend-manager:verificador` and so on, and the orchestrator guide is `/frontend-manager:flujo-interfaz`. You still
ask in plain words (*"review the UX with revisor-ux"*). To update: `claude plugin update frontend-manager`.

**2. Python for the tools (once, for all your projects).**

```bash
python -m venv ~/frontend-manager-venv
~/frontend-manager-venv/Scripts/python -m pip install playwright==1.62.0 pillow==13.0.0   # Linux/macOS: bin/python
~/frontend-manager-venv/Scripts/python -m playwright install chromium
```

When an agent needs Python with Playwright, tell it where it is the first time, for example: *"the Python for the
tools is `C:/Users/me/frontend-manager-venv/Scripts/python.exe`"*. The preparer writes it into the adapter for the
next runs.

**Alternative: copy by hand** (no prefix in the names):

```bash
git clone https://github.com/cestort/Python_Apps_Frontend_Manager.git
cd Python_Apps_Frontend_Manager
cp agents/*.md  ~/.claude/agents/
cp -r skills/*  ~/.claude/skills/
```

To install for one project only, copy them to `<your project>/.claude/agents/` and `<your project>/.claude/skills/`
instead, and restart Claude Code. **Don't install both ways at once**: you would get every agent twice.

## Installation (OpenCode)

`opencode/paquete/` is the same system, generated for OpenCode V2 (`@opencode/cli` 2.4.3) by
`opencode/portar_opencode.py`.

```bash
cp -r opencode/paquete/agents/*  ~/.config/opencode/agents/
cp -r opencode/paquete/skills/*  ~/.config/opencode/skills/
```

- **On Windows** set the shell to Git Bash in `opencode.json`:
  `"shell": "C:\\Program Files\\Git\\bin\\bash.exe"`. By default OpenCode uses PowerShell 5.1, and a bare `bash` may
  be WSL.
- **To regenerate it** after changing the Claude version:
  `python opencode/portar_opencode.py --origen . --destino opencode/paquete`. It fails, rather than producing
  a stale package, if a patch anchor no longer exists.
- **Choice of model.** With a local model (tested: Qwen3.6-35B through vLLM) the tools measure exactly the same, but
  the reports invented figures and the verifier was too lenient. With local models, treat the output as a draft for
  human review. The Anthropic models are the tested path.
- **Permissions.** In OpenCode, denying file writes to an agent does **not** stop it writing through the shell. Don't
  rely on permissions as a sandbox.

---

## First use, step by step

Open Claude Code **in your project folder** and talk to it in plain words. The agents understand Spanish and English
(see [Language](#language)).

**1. Prepare the project (once).**

> *"Prepare this project for the interface agents. Work folder: `../my_app_agents`."*

The preparer recognises Django or Flask, starts the app isolated, seeds fake data, lists the screens, and writes
`adaptador_<name>.py` and `COMO_ARRANCAR.md` in that folder. Your repository is not modified. Expect **20–40 min**.

**2. Review and verify.**

> *"Review the UX of the app with revisor-ux and verify the report with verificador."*

You get a list of findings with priority (critical, recommended, optional), the screens affected and the evidence,
already corrected by the verifier. Expect **1–2 h**, with the verification included.

**3. Choose what to fix.**

> *"Fix findings 1, 2 and 5. Leave 3 for later."*

The fixer works on a branch of a copy (`git worktree`), with no upstream, so nothing can be pushed by accident. Then
the verifier checks the fix. It re-measures, confirms that what your forms send has not changed, probes dialogs and
keyboard, and runs your tests.

**4. Merge, if you agree.** You review the branch and merge it yourself. **The agents never push or deploy.**

**Applying a style** works the same way:

> *"Apply the `cristal` style to the whole app."*

If your project has a `DESIGN.md` or a design system, the stylist cross-checks it first and **stops** to show you
the clashes before touching anything.

---

## What the agents deliver

Everything is written to a results folder outside your repository, for example `resultados/ux/` and
`resultados/correccion/`:

- **`informe.md`:** the report, in plain language.
  - *Reviewer:* the findings.
  - *Fixer:* the fixes, the before/after for each one, the declared visible changes and the decisions left for you.
  - *Verifier:* the verdict table.
- **Evidence:** the measurement JSON, screenshots, before/after sheets (`laminas/`), keyboard and dialog probe
  results, and test output. Every figure in a report points to a file.
- **Decisions for you,** when something is a design choice rather than a defect. Each comes with options and a
  recommendation. Example: *"the icons now show in status colours. A) keep them, B) make them grey"*.

---

## Safety: what they touch and what they don't

- **Your repository is read-only.** Fixes and styles go to a `git worktree` copy on a local branch **with no
  upstream**. No push, no deploy.
- **Throwaway data.** The preparer creates its own database (SQLite copied safely, or a Postgres test database) and
  seeds fake data. External services (email, payments, AI models…) are switched off or pointed to a dead address,
  and on Flask a network guard cuts outgoing connections from the test server.
- **Your data goes to the model provider.** Screenshots, HTML and code of the screens are read by the AI model you
  use. **Don't run it on real confidential data** unless your agreement with the provider allows it. With OpenCode
  you can use a local model, with the quality caveat above.
- **The probes don't submit for real.** The tools that press buttons cut every non-GET request and avoid buttons
  like "Delete", "Send" or "Publish". They cannot see WebSocket messages, so use test data anyway (see
  `LIMITACIONES.md`).
- **Ports.** Each agent gets its own ports and stops its servers when it finishes.

---

## Running unattended (`claude -p`)

You can launch the whole process from a script and come back later. That is how the Baby Buddy test ran. Three
things matter:

1. **Let the background agents live.** In `-p` mode, Claude Code stops background tasks 10 minutes after the turn
   ends, and the reviewer and the verifier run for hours. Export `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` first.
2. **Put fences around bypass mode.** Use `--permission-mode bypassPermissions` only with a deny list
   (`--settings fences.json`): containers, `git push`, `gh`, killing processes, and writing outside the work folder.
3. **Your decisions end the turn.** When a decision is yours (which findings to fix, a style that clashes with your
   design document), the orchestrator ends its turn with the question, the options and its recommendation. You
   answer with `--resume`.

```bash
export CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0
cd my_app
claude -p "Run the full interface process on this project (flujo-interfaz). Work folder: ../my_app_interfaz." \
  --permission-mode bypassPermissions --settings ../fences.json --add-dir ../my_app_interfaz \
  --output-format stream-json --verbose > turn_1.jsonl
# later, answering its question (the session id is in turn_1.jsonl):
claude -p "Fix UX-01 to UX-05." --resume <session_id> --permission-mode bypassPermissions \
  --settings ../fences.json --add-dir ../my_app_interfaz --output-format stream-json --verbose > turn_2.jsonl
```

A minimal `fences.json` (adapt the paths):

```json
{"permissions": {"deny": [
  "Bash(docker *)", "Bash(git push*)", "Bash(gh *)", "Bash(taskkill *)", "Bash(kill *)",
  "Edit(//c/Users/me/.claude/**)", "Edit(//c/Users/me/other_projects/**)"
]}}
```

A turn has finished when its file has a `result` event with `num_turns` greater than 0 (a resumed session can emit an
empty `result` first). If you hit the usage limit, the turn ends with an error: resume with *"carry on where you left
off"*.

---

## Time and cost

A full process on a mid-size app runs in the background:

| Step | Time |
|---|---|
| Prepare | 20–40 min, once |
| Review + verify | 1–2 h |
| Fix + verify | 1–2 h |
| Style + verify | 2–3 h |

Verification adds about **40 %**, and it is what makes the figures trustworthy. It uses many tokens: on a
subscription plan, a full day of work can reach the usage limits. Run fewer agents in parallel if that happens.

**A real run.** Baby Buddy, unattended, everything in one go (prepare 180 screens, review, fix 21 findings, glass on 133
screens, and a verification after each step, two of which sent the work back): about **12.5 hours** of wall time and
about **US$143** of API-equivalent usage on a subscription plan, with three stops at the 5-hour usage limit.

---

## What it does not do

- **It doesn't replace a designer or an accessibility audit by a person.** It checks measurable criteria, such as
  WCAG contrast, names and keyboard. It does not judge whether your product makes sense.
- **Server-rendered apps only.** Full single-page apps (React, Angular, a Vue SPA) are out of scope. Server templates
  with Alpine.js, htmx, jQuery, Bootstrap or small Vue components on top are fine.
- **Known limitations are listed, tool by tool, in [`LIMITACIONES.md`](LIMITACIONES.md)** (in Spanish). A few that
  matter:
  - only `auditar.py` detects a page that redirects itself by JavaScript;
  - the fixed-bar, data-state and form-submission tools don't check the HTTP status of a page;
  - the HTML "only what was declared" comparison can miss a duplicated line in some template branches;
  - an infinite animation is measured at 4 phases, not continuously.
- **Not tested yet:** Linux and macOS, Django versions other than 4.2, and Flask apps without Bootstrap.

---

## Exit codes of the tools

All the tools follow the same convention, so a script can trust them:

| Code | Meaning |
|---|---|
| `0` | Everything measured, no findings |
| `1` | Findings or regressions |
| `2` | Wrong usage (arguments) |
| `3` | **Something was not measured** (error page, timeout, cannot evaluate). Wins over `1`. |
| `4` | Something hung, crashed, or the server was not ready |

`auditar.py` usually exits with `1`, because real apps have findings. Chain commands with `;`, not `&&`.

---

## Repository layout

```
.claude-plugin/    plugin.json and marketplace.json (what /plugin install reads)
agents/            the 5 agent definitions (Claude Code)
skills/            6 skills: preparador, revisor-ux, corrector-ux, estilista, verificador, flujo-interfaz
                   each one has SKILL.md (instructions), LEEME.md (for people) and herramientas/ (Python tools)
opencode/
  paquete/         the same system generated for OpenCode V2 (PORTADO.md says what was translated)
  portar_opencode.py, parches/   the generator and its patch for the orchestrator skill
docs/              comparador/ (before/after slider of the Baby Buddy run), img/ (README images),
                   vistas_estilos.py (rebuilds the style previews from each style's sample)
requisitos.txt     Python dependencies of the tools
LIMITACIONES.md    known limitations, tool by tool
```

---

## Language

The agents, skills and tool output are written in **Spanish**: the project started in Spanish. The models understand
English requests and will answer in your language if you ask. The checks themselves work on interfaces in any
language. The adapter's `IDIOMA` (or the page's `lang`) sets which language the copy checks expect.

---

## License

[MIT](LICENSE). You can use, modify and share it, keeping the copyright notice.

The fonts bundled with the `parte-de-ejercicio` style keep their own licenses (SIL Open Font License), included next
to them in `skills/estilista/estilos/parte-de-ejercicio/fonts/`.
