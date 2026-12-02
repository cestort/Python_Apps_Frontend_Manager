# Portado a OpenCode — 2026-12-02T12:28:05

- Origen: `../..` (huella 5a32d8887c68)
- Destino: `opencode/paquete`
- Raíz de skills en OpenCode: `(relativa: ../<skill>/)`

## Agentes

| Agente | tools: de Claude Code | Permisos de OpenCode (en orden; gana la última) |
|---|---|---|
| preparador | Read, Glob, Grep, Write, Edit, Bash, PowerShell, Skill | * * → deny; read * → allow; glob * → allow; grep * → allow; edit * → allow; shell * → allow; skill * → allow; external_directory * → allow; shell git push * → deny; shell git commit * → deny; subagent * → deny; question * → deny; webfetch * → deny; websearch * → deny |
| revisor-ux | Read, Glob, Grep, Write, Bash, PowerShell, Skill | * * → deny; read * → allow; glob * → allow; grep * → allow; shell * → allow; skill * → allow; edit */resultados/* → allow; edit */resultados_*/* → allow; edit */Temp/* → allow; edit /tmp/* → allow; external_directory * → allow; shell git push * → deny; shell git commit * → deny; subagent * → deny; question * → deny; webfetch * → deny; websearch * → deny |
| corrector-ux | Read, Glob, Grep, Edit, Write, Bash, PowerShell, Skill | * * → deny; read * → allow; glob * → allow; grep * → allow; edit * → allow; shell * → allow; skill * → allow; external_directory * → allow; shell git push * → deny; subagent * → deny; question * → deny; webfetch * → deny; websearch * → deny |
| estilista | Read, Glob, Grep, Edit, Write, Bash, PowerShell, Skill | * * → deny; read * → allow; glob * → allow; grep * → allow; edit * → allow; shell * → allow; skill * → allow; external_directory * → allow; shell git push * → deny; shell git commit * → deny; subagent * → deny; question * → deny; webfetch * → deny; websearch * → deny |
| verificador | Read, Glob, Grep, Write, Bash, PowerShell, Skill | * * → deny; read * → allow; glob * → allow; grep * → allow; shell * → allow; skill * → allow; edit */resultados/* → allow; edit */resultados_*/* → allow; edit */Temp/* → allow; edit /tmp/* → allow; external_directory * → allow; shell git push * → deny; shell git commit * → deny; subagent * → deny; question * → deny; webfetch * → deny; websearch * → deny |

## Skills

| Skill | Ficheros | Transformados |
|---|---|---|
| preparador | 15 | 2 |
| revisor-ux | 19 | 3 |
| corrector-ux | 2 | 2 |
| estilista | 38 | 3 |
| verificador | 14 | 2 |
| flujo-interfaz | 1 | 1 |

## Reglas aplicadas

| Regla | Qué hace | Veces | Ficheros |
|---|---|---|---|
| plugin-nombre | nota del nombre con prefijo de plugin → fuera | 7 | agents/corrector-ux.md, agents/estilista.md, agents/preparador.md, agents/revisor-ux.md, agents/verificador.md, skills/estilista/SKILL.md, skills/revisor-ux/SKILL.md |
| herramienta-nombrada | «herramienta X» → «herramienta x» | 1 | agents/revisor-ux.md |
| claude-code | Claude Code → OpenCode | 6 | skills/corrector-ux/LEEME.md, skills/estilista/LEEME.md, skills/flujo-interfaz/SKILL.md, skills/preparador/LEEME.md, skills/revisor-ux/LEEME.md, skills/verificador/LEEME.md |
| ruta-skill-hermana | <skill>/herramientas/ → ruta de la skill hermana en OpenCode | 45 | skills/corrector-ux/SKILL.md, skills/estilista/SKILL.md, skills/flujo-interfaz/SKILL.md, skills/preparador/SKILL.md, skills/revisor-ux/SKILL.md, skills/verificador/SKILL.md |
| carpeta-claude-proyecto-2 | «a `.claude/`» del proyecto → `.opencode/` (o `.claude/`) | 2 | skills/estilista/plantilla_adaptador/estilista.md, skills/revisor-ux/plantilla_adaptador/revisor-ux.md |
| carpeta-claude-proyecto | «en `.claude/`» del proyecto → `.opencode/` (o `.claude/`) | 2 | skills/estilista/SKILL.md, skills/revisor-ux/SKILL.md |
| sesion-de-claude | sesión de Claude → sesión principal | 2 | skills/estilista/LEEME.md, skills/verificador/LEEME.md |
| pedir-a-claude | pedir a Claude → sesión principal | 1 | skills/estilista/LEEME.md |
| plugin-parrafo | párrafo «Nombres» del plugin → fuera | 1 | skills/flujo-interfaz/SKILL.md |

## Parches

- flujo-interfaz: `antes-de-titulo` «## 0. El encargo» → aplicado
- flujo-interfaz: `sustituir` «Lanza en segundo plano y no dupliques el trabajo de un agente mientras» → aplicado
- flujo-interfaz: `sustituir` «Cuando un agente avisa de que terminó con trabajo en segundo plano, co» → aplicado
- flujo-interfaz: `tras-texto` «- **Python:** si lanzas las herramientas con `python -I`, se ignora `P» → aplicado
- flujo-interfaz: `quitar-seccion` «## 8. Sin persona delante (modo desatendido)» → aplicado

## Resueltos por el parche (3)

- skills/flujo-interfaz/SKILL.md:94 (segundo plano (revisar a mano si habla de lanzar agentes) — resuelto por el parche): Lanza en segundo plano y no dupliques el trabajo de un agente mientras corre.
- skills/flujo-interfaz/SKILL.md:140 (segundo plano (revisar a mano si habla de lanzar agentes) — resuelto por el parche): Cuando un agente avisa de que terminó con trabajo en segundo plano, comprueba los puertos: nada debe quedar
- skills/flujo-interfaz/SKILL.md:299 (segundo plano (revisar a mano si habla de lanzar agentes) — resuelto por el parche): - **Las tareas en segundo plano necesitan permiso para durar.** En modo `-p`, OpenCode para las tareas en segundo

## Lo que no se traduce por diseño

- Los .py y .js: solo se cambian rutas `~/.claude/...`; las palabras (`Edit`, `Bash`…) pueden ser datos.
- Las órdenes de las skills escritas para Git Bash (`VAR=x python …`, `netstat -ano | grep`): se quedan;
  la configuración de OpenCode debe fijar `"shell"` a Git Bash (en Windows, sin eso, es PowerShell 5.1).
- El modelo de cada agente (`model:` de Claude Code): no se traslada; los agentes heredan el de la sesión.
- La configuración del proveedor (`providers`, `model`, `shell`): es de cada máquina, no del paquete.
- Los permisos no limitan lo que escribe `shell`: un agente con `edit` denegado puede escribir con `echo >`.
- Los LEEME y MANUAL para personas: solo se cambia «Claude Code» por «OpenCode».


## Sin traducir (1)

Menciones que quedan tras las reglas. No son errores por fuerza (un «Git Bash» o un LEEME para personas),
pero hay que mirarlas.

| Fichero:línea | Tipo | Texto |
|---|---|---|
| skills/preparador/SKILL.md:95 | segundo plano (revisar a mano si habla de lanzar agentes) | pruebas sin ensuciarlo y cuenta cuántas hay. Después, en segundo plano mientras sigues (paso 6): |
