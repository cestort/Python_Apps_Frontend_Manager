# Changelog · Cambios

## 0.2.1 · 2026-12-02

**English**

- **Start-up questions.** The orchestrator (`flujo-interfaz`) now always asks before launching anything, even when
  asked for "the full process": which services (review UX, fix what the review finds, apply a visual style, document
  the current style), whether the data is real, and, if a style was chosen, which one, offering every style in the
  stylist's catalogue with its sample, plus the project's own style or a new one. Found in a first run from a fresh
  session: it went ahead without offering the style.

**Español**

- **Preguntas de arranque.** El orquestador (`flujo-interfaz`) pregunta siempre antes de lanzar nada, aunque se pida
  «el proceso completo»: qué servicios (revisar la experiencia de uso, arreglar lo que salga, aplicar un estilo
  visual, documentar el estilo que hay), si los datos son reales y, si se eligió estilo, cuál, ofreciendo cada estilo
  del catálogo de la estilista con su muestra, más el propio del proyecto u otro nuevo. Salió en una primera pasada
  desde una sesión nueva: arrancaba sin ofrecer el estilo.

## 0.2.0 · 2026-12-02

**English**

- **Plugin.** The agents install as a Claude Code plugin (`frontend-manager`), with a marketplace in this
  repository. The folders moved from `claude/` to `agents/` and `skills/` at the root.
- **New style: `grafito`.** Monochrome with no accent colour: pearl cards on a blue-grey gradient, near-black graphite
  pieces, emphasis by inverting light and dark, pill buttons. Light and dark. Measured on its sample: no contrast below
  the minimum, no overflow at 390 px, reduced motion respected. On trial: not used in production yet.
- **New design rules for the stylist:** O36 (invert a piece by switching its `color-scheme`), O37 (element rules of a
  style go in `:where()`), O38 (a very tight heading covers what sits above it), O39 (if the project compiles its
  CSS, compile it; never hand-write the compiled file).
- **Lessons from the Baby Buddy run** (a Django app, 180 screens, run end to end unattended):
  - the preparer detects a CSS build (Sass, gulp, webpack), installs it in the tests copy and checks that compiling
    the clean copy reproduces the committed CSS; the stylist and the fixer change the source and compile; the
    verifier compiles the source again and compares;
  - the orchestrator writes everything in the person's language, including the short notices between tools;
  - new section in `flujo-interfaz` and in the README for unattended runs (`claude -p`):
    `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, a deny list for bypass mode, decisions that end the turn, how to tell a
    turn has finished.
- **Before/after slider** of the Baby Buddy run in `docs/comparador/`, and style previews in the README
  (`docs/vistas_estilos.py` rebuilds them).

**Español**

- **Plugin.** Los agentes se instalan como plugin de Claude Code (`frontend-manager`), con un marketplace en este
  repositorio. Las carpetas pasan de `claude/` a `agents/` y `skills/` en la raíz.
- **Estilo nuevo: `grafito`.** Monocromo sin color de acento: tarjetas perla sobre un degradado gris azulado, piezas
  de grafito casi negro, énfasis por inversión de claro y oscuro, botones en píldora. Claro y oscuro. Medido sobre su
  muestra: nada bajo el mínimo de contraste, sin desborde a 390 px y movimiento reducido respetado. En prueba: aún sin
  uso en producción.
- **Reglas de oficio nuevas para la estilista:** O36 (invertir una pieza cambiando su `color-scheme`), O37 (las
  reglas de elemento de un estilo van en `:where()`), O38 (un título muy apretado tapa lo de encima), O39 (si el
  proyecto compila su CSS, se compila; el compilado no se escribe a mano).
- **Lecciones de la pasada con Baby Buddy** (aplicación Django de 180 pantallas, de principio a fin sin nadie
  delante):
  - el preparador detecta la compilación del CSS (Sass, gulp, webpack), la instala en la copia de las pruebas y
    comprueba que compilar la copia limpia da el CSS del repositorio; la estilista y el corrector cambian la fuente y
    compilan; el verificador vuelve a compilar la fuente y compara;
  - el orquestador escribe todo en el idioma de la persona, también los avisos cortos entre herramientas;
  - apartado nuevo en `flujo-interfaz` y en el README para el modo desatendido (`claude -p`):
    `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, una lista de denegaciones para el modo sin permisos, las decisiones que
    cierran el turno y cómo saber que un turno ha terminado.
- **Comparador con deslizador** de la pasada con Baby Buddy en `docs/comparador/`, y vistas de los estilos en el README
  (las rehace `docs/vistas_estilos.py`).

## 0.1.0 · 2026-11-30

First public version · Primera versión pública: preparador, revisor-ux, corrector-ux, estilista, verificador and the
`flujo-interfaz` skill, with the `cristal` and `parte-de-ejercicio` styles, and the generated OpenCode package.
