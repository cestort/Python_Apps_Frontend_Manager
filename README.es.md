# Python Apps Frontend Manager

[English](README.md) · **Español**

Agentes de IA que revisan la experiencia de uso de tu aplicación **Django o Flask**, arreglan lo que eliges y le
aplican un estilo visual. **Un agente verificador independiente vuelve a comprobar cada cambio y cada cifra.**
Funcionan en [Claude Code](https://claude.com/claude-code), y hay una versión generada para
[OpenCode](https://opencode.ai).

Está pensado para quien programa el backend de aplicaciones con plantillas del servidor (Django o Jinja2) y sabe
poco de frontend. Se les habla con palabras normales: *«revisa la UX de mi aplicación»*, *«arregla los hallazgos 1, 3
y 5»*, *«aplica el estilo cristal»*. Los agentes miden las páginas reales en un navegador real y trabajan sobre una
copia de tu repositorio. Te devuelven un informe con pruebas y las decisiones que te tocan a ti.

> **Estado: v0.1, experimental.** Probado en dos aplicaciones reales: una Django de unas 200 pantallas y una Flask
> con Alpine.js y Bootstrap 5 de 85. Lee [Lo que no hace](#lo-que-no-hace) antes de usarlo.

---

## Índice

- [Qué incluye](#qué-incluye)
- [Cómo funciona](#cómo-funciona)
- [Requisitos](#requisitos)
- [Instalación (Claude Code)](#instalación-claude-code)
- [Instalación (OpenCode)](#instalación-opencode)
- [Primer uso, paso a paso](#primer-uso-paso-a-paso)
- [Qué entregan los agentes](#qué-entregan-los-agentes)
- [Seguridad: qué tocan y qué no](#seguridad-qué-tocan-y-qué-no)
- [Tiempo y coste](#tiempo-y-coste)
- [Lo que no hace](#lo-que-no-hace)
- [Códigos de salida de las herramientas](#códigos-de-salida-de-las-herramientas)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Idioma](#idioma)
- [Licencia](#licencia)

---

## Qué incluye

Cinco agentes y una guía para la sesión principal:

| Agente | Qué hace | ¿Toca el código? |
|---|---|---|
| **preparador** | Reconoce tu proyecto y lo arranca aislado: entorno propio, una base de datos de usar y tirar y sin servicios externos. Siembra datos inventados, saca la lista de pantallas y cómo se entra en cada una, deja instaladas tus pruebas y escribe el **adaptador** que usan los demás agentes. Se pasa una vez por proyecto. | No (trabaja fuera de tu repositorio) |
| **revisor-ux** | Mide cada pantalla contra **84 criterios comprobables**: contraste, tipografía, espaciado, botones, formularios, estados, navegación, cifras y teclado. Devuelve hallazgos con prioridad y prueba. | No |
| **corrector-ux** | Arregla los hallazgos **que eliges**, en su causa y con las piezas de tu proyecto, sobre una copia. Demuestra cada arreglo y declara todos los cambios visibles, también los efectos de rebote. | Sí, en una copia |
| **estilista** | Aplica un estilo visual de su catálogo. Primero lo cruza con tu documento de diseño y para si chocan. Demuestra el resultado con capturas de antes y después, el contraste medido sobre el fondo real y tus pruebas. | Sí, en una copia |
| **verificador** | Vuelve a medir lo que afirma otro agente con un guion fijo, y devuelve una tabla de veredictos: confirmada, falsa, falsa por omisión o no comprobada. **No arregla nada.** | No |

La sesión principal sigue la skill **`flujo-interfaz`**: lanza a los agentes en orden, da a cada uno su encargo y sus
puertos, y para a preguntarte cuando una decisión es tuya.

Debajo de los agentes hay unas 45 **herramientas en Python** deterministas (Playwright y Pillow), que son las que
miden:
- el contraste en píxeles y el árbol de accesibilidad;
- sondas de teclado y de diálogos;
- barras fijas a muchos anchos;
- estados con 0 y con N elementos;
- el HTML antes y después;
- lo que se envía al servidor;
- los textos sin traducir.

**Las cifras salen de las herramientas, no del modelo.**

### Catálogo de estilos

| Estilo | Aspecto |
|---|---|
| `cristal` | Vidrio esmerilado: barras y tarjetas translúcidas sobre un fondo tranquilo, en claro y oscuro |
| `parte-de-ejercicio` | Aspecto de «parte de ejercicio» impreso: papel, filetes y cifras en monoespaciada |

Cada estilo tiene su ficha (`ficha.md`), su CSS y una muestra en vivo (`muestra.html`) en
`claude/skills/estilista/estilos/`.

---

## Cómo funciona

```
preparador ─► revisor-ux ─► verificador ─► TÚ eliges hallazgos ─► corrector-ux ─► verificador ─► TÚ decides integrar
                                     └──► estilista ─► verificador ─► TÚ decides
```

Tres ideas sostienen todo el sistema:

1. **Nada te llega sin verificar.** En las pruebas, el verificador encontró algo en *todos* los informes. Encontró
   cifras infladas, casos «arreglados» que solo habían dejado de verse y regresiones que el corrector no había
   declarado. Y tardó entre 20 y 50 minutos, frente a las 1-2 horas del agente.
2. **«No medido» nunca cuenta como «bien».** Una página que no cargó, una página de error, un diálogo que no se pudo
   abrir o una animación que no se pudo muestrear salen nombrados como no medidos, con el motivo. Nunca desaparecen
   sin decir nada.
3. **Los agentes paran y preguntan.** Si un estilo choca con tu documento de diseño, o un arreglo cambiaría tu
   diseño, recibes una decisión con opciones, no un hecho consumado.

---

## Requisitos

- **Claude Code** (terminal, escritorio o extensión del editor), u **OpenCode V2** (más abajo).
- **Python 3.11 o superior** para las herramientas, con `playwright==1.62.0` y `pillow==13.0.0` (`requisitos.txt`).
- **Chromium para Playwright** (`python -m playwright install chromium`).
- **git:** los agentes trabajan sobre copias con `git worktree`.
- **Tu aplicación tiene que arrancar en local:** un proyecto Django o Flask con su propio entorno virtual. El
  preparador crea una base de datos de usar y tirar, así que no necesitas datos de producción.
- **En Windows,** Git Bash. Probado en Windows Server 2022; en Linux y macOS debería funcionar, pero aún no está
  probado.

---

## Instalación (Claude Code)

```bash
git clone https://github.com/cestort/Python_Apps_Frontend_Manager.git
cd Python_Apps_Frontend_Manager

# 1. Entorno de Python para las herramientas (uno para todos tus proyectos)
python -m venv venv
venv/Scripts/python -m pip install -r requisitos.txt      # Linux/macOS: venv/bin/python
venv/Scripts/python -m playwright install chromium

# 2. Agentes y skills, para tu usuario (todos los proyectos)
cp claude/agents/*.md  ~/.claude/agents/
cp -r claude/skills/*  ~/.claude/skills/
```

Para un solo proyecto, cópialos en `<tu proyecto>/.claude/agents/` y `<tu proyecto>/.claude/skills/`. Reinicia
Claude Code para que reconozca los agentes nuevos.

Cuando un agente necesite el Python con Playwright, dile dónde está la primera vez, por ejemplo: *«el Python de las
herramientas es `C:/herramientas/Python_Apps_Frontend_Manager/venv/Scripts/python.exe`»*. El preparador lo apunta en
el adaptador para las siguientes veces.

## Instalación (OpenCode)

`opencode/paquete/` es el mismo sistema, generado para OpenCode V2 (`@opencode/cli` 2.4.3) por
`opencode/portar_opencode.py`.

```bash
cp -r opencode/paquete/agents/*  ~/.config/opencode/agents/
cp -r opencode/paquete/skills/*  ~/.config/opencode/skills/
```

- **En Windows,** fija Git Bash como shell en `opencode.json`: `"shell": "C:\\Program Files\\Git\\bin\\bash.exe"`.
  OpenCode usa por defecto PowerShell 5.1, y un `bash` a secas puede ser el de WSL.
- **Para regenerarlo** después de cambiar la versión de Claude:
  `python opencode/portar_opencode.py --origen claude --destino opencode/paquete`. Si un ancla del parche ya no
  existe, falla en vez de producir un paquete desfasado.
- **El modelo importa.** Con un modelo local (probado: Qwen3.6-35B por vLLM), las herramientas miden exactamente lo
  mismo, pero los informes inventaron cifras y el verificador fue complaciente. Con modelos locales, toma la salida
  como un borrador que revisa una persona. Los modelos de Anthropic son el camino probado.
- **Permisos.** En OpenCode, negar a un agente la escritura de ficheros **no** impide que escriba desde la consola.
  No uses los permisos como aislamiento.

---

## Primer uso, paso a paso

Abre Claude Code **en la carpeta de tu proyecto** y háblale con palabras normales.

**1. Preparar el proyecto (una vez).**

> *«Prepara este proyecto para los agentes de interfaz. Carpeta de trabajo: `../mi_app_agentes`.»*

El preparador reconoce si es Django o Flask, arranca la aplicación aislada, siembra datos inventados, saca las
pantallas y deja en esa carpeta `adaptador_<nombre>.py` y `COMO_ARRANCAR.md`. Tu repositorio no se modifica.
Cuenta con **20-40 min**.

**2. Revisar y verificar.**

> *«Revisa la UX de la aplicación con revisor-ux y verifica el informe con verificador.»*

Recibes la lista de hallazgos con su prioridad (crítica, recomendada u opcional), las pantallas afectadas y la
prueba, ya corregida por el verificador. Cuenta con **1-2 h**, con la verificación.

**3. Elegir qué se arregla.**

> *«Arregla los hallazgos 1, 2 y 5. El 3 lo dejamos para después.»*

El corrector trabaja en una rama de una copia (`git worktree`) sin rama remota, así que no se puede subir nada por
accidente. Después, el verificador comprueba el arreglo:
- vuelve a medir;
- confirma que lo que envían tus formularios no ha cambiado;
- sondea diálogos y teclado;
- pasa tus pruebas.

**4. Integrar, si estás de acuerdo.** Revisas la rama y la integras tú. **Los agentes nunca suben ni despliegan.**

**Aplicar un estilo** funciona igual:

> *«Aplica el estilo `cristal` a toda la aplicación.»*

Si tu proyecto tiene un `DESIGN.md` o un sistema de diseño, la estilista los cruza primero y **para** a enseñarte
los choques antes de tocar nada.

---

## Qué entregan los agentes

Todo se escribe en una carpeta de resultados fuera de tu repositorio, por ejemplo `resultados/ux/` y
`resultados/correccion/`:

- **`informe.md`: el informe, en lenguaje claro.**
  - El del revisor, con los hallazgos.
  - El del corrector, con:
    - cada arreglo, con su antes y su después;
    - los cambios visibles declarados;
    - las decisiones que te deja.
  - El del verificador, con la tabla de veredictos.
- **Las pruebas:**
  - el JSON de la medición;
  - capturas;
  - láminas de antes y después (`laminas/`);
  - los resultados de las sondas de teclado y diálogos;
  - la salida de las pruebas.

  Cada cifra de un informe apunta a un fichero.
- **Las decisiones para ti,** cuando algo es una elección de diseño y no un defecto. Cada una lleva opciones y una
  recomendación. Por ejemplo: *«los iconos se ven ahora en colores de estado. A) dejarlos, B) pasarlos a gris»*.

---

## Seguridad: qué tocan y qué no

- **Tu repositorio es de solo lectura.** Los arreglos y los estilos van a una copia con `git worktree`, en una rama
  local **sin rama remota**. Ni push ni despliegue.
- **Datos de usar y tirar.** El preparador crea su propia base de datos (SQLite copiada de forma segura, o una base
  de pruebas de Postgres) y siembra datos inventados. Los servicios externos (correo, pagos, modelos de IA…) se
  apagan o apuntan a una dirección muerta. En Flask, además, una guardia corta las conexiones salientes del servidor
  de prueba.
- **Tus datos los lee el proveedor del modelo.** El modelo de IA que uses ve las capturas, el HTML y el código de
  las pantallas. **No lo uses con datos reales confidenciales** salvo que tu acuerdo con el proveedor lo permita.
  Con OpenCode puedes usar un modelo local, con la salvedad de calidad de arriba.
- **Las sondas no envían de verdad.** Las herramientas que pulsan botones cortan toda petición que no sea GET y
  evitan botones como «Borrar», «Enviar» o «Publicar». No ven los mensajes de WebSocket, así que usa datos de prueba
  de todas formas (ver `LIMITACIONES.md`).
- **Puertos.** Cada agente usa los suyos y para sus servidores al terminar.

---

## Tiempo y coste

Un proceso completo sobre una aplicación mediana corre en segundo plano:

| Paso | Tiempo |
|---|---|
| Preparar | 20-40 min, una vez |
| Revisar y verificar | 1-2 h |
| Corregir y verificar | 1-2 h |
| Estilo y verificar | 2-3 h |

La verificación añade alrededor de un **40 %**, y es lo que hace fiables las cifras. Gasta muchos tokens: con un plan
de suscripción, un día entero de trabajo puede llegar a los límites de uso. Si pasa, lanza menos agentes a la vez.

---

## Lo que no hace

- **No sustituye a un diseñador ni a una auditoría de accesibilidad hecha por una persona.** Comprueba criterios
  medibles, como el contraste WCAG, los nombres o el teclado. No juzga si tu producto tiene sentido.
- **Solo aplicaciones con plantillas del servidor.** Quedan fuera las aplicaciones de una sola página completas
  (React, Angular o una SPA de Vue). Valen las plantillas del servidor con Alpine.js, htmx, jQuery, Bootstrap o
  componentes Vue pequeños por encima.
- **Las limitaciones conocidas están, herramienta por herramienta, en [`LIMITACIONES.md`](LIMITACIONES.md).**
  Algunas importantes:
  - solo `auditar.py` detecta una página que se redirige sola por JavaScript;
  - las herramientas de barras fijas, de estados de datos y de envío de formularios no miran el estado HTTP de la
    página;
  - la comparación del HTML «solo por lo declarado» puede dejar pasar una línea duplicada en algunas ramas de
    plantilla;
  - una animación infinita se mide en 4 fases, no de forma continua.
- **Sin probar todavía:** Linux y macOS, versiones de Django distintas de la 4.2 y aplicaciones Flask sin Bootstrap.

---

## Códigos de salida de las herramientas

Todas las herramientas siguen la misma convención, así que un guion puede fiarse de ellas:

| Código | Significa |
|---|---|
| `0` | Todo medido, sin hallazgos |
| `1` | Hallazgos o regresiones |
| `2` | Uso incorrecto (argumentos) |
| `3` | **Algo quedó sin medir** (página de error, tope de tiempo, no evaluable). Manda sobre el `1`. |
| `4` | Algo se colgó, falló, o el servidor no estaba listo |

`auditar.py` suele salir con `1`, porque las aplicaciones reales tienen hallazgos. Encadena las órdenes con `;`, no
con `&&`.

---

## Estructura del repositorio

```
claude/
  agents/          las definiciones de los 5 agentes (Claude Code)
  skills/          6 skills: preparador, revisor-ux, corrector-ux, estilista, verificador, flujo-interfaz
                   cada una con SKILL.md (instrucciones), LEEME.md (para personas) y herramientas/ (Python)
opencode/
  paquete/         el mismo sistema generado para OpenCode V2 (PORTADO.md dice qué se tradujo)
  portar_opencode.py, parches/   el generador y su parche para la skill orquestadora
requisitos.txt     dependencias de Python de las herramientas
LIMITACIONES.md    limitaciones conocidas, herramienta por herramienta
```

---

## Idioma

Los agentes, las skills y la salida de las herramientas están en **español**, porque el proyecto nació en español.
Los modelos entienden encargos en inglés y te contestan en tu idioma si se lo pides. Las comprobaciones funcionan con
interfaces en cualquier idioma. El `IDIOMA` del adaptador, o el `lang` de la página, dice en qué idioma se revisan los
textos.

---

## Licencia

[MIT](LICENSE). Puedes usarlo, modificarlo y compartirlo manteniendo el aviso de copyright.

Las fuentes que acompañan al estilo `parte-de-ejercicio` conservan sus propias licencias (SIL Open Font License), que
están junto a ellas en `claude/skills/estilista/estilos/parte-de-ejercicio/fonts/`.
