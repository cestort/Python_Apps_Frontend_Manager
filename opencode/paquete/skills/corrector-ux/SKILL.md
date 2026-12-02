---
name: corrector-ux
description: Aplica en una copia los hallazgos de UX que la persona eligió de un informe verificado de revisor-ux, uno a uno y en su causa, y demuestra cada arreglo. Vuelve a medir: separa lo arreglado de lo que dejó de evaluarse. Comprueba que lo que se envía no cambia, sondea diálogos y teclado, y declara todos los cambios visibles, también los efectos de rebote. Trabaja solo en una copia (rama local sin seguimiento) y nunca sube ni despliega. Úsala cuando haya que arreglar hallazgos de una revisión de UX.
---

> **Versión para OpenCode**, generada por `portar_opencode.py` desde `../../skills/corrector-ux`. No la edites a mano:
> cambia el origen y vuelve a generar.
> - Rutas: `herramientas/…`, `referencias/…`, `plantilla_adaptador/…` son relativas a la carpeta de esta skill
>   (la herramienta `skill` te da su «Base directory»). Las de otras skills están en `la carpeta padre de esta skill/<skill>/…`.
> - Herramientas de OpenCode: `read`, `write`, `edit`, `glob`, `grep`, `shell`, `skill`, `subagent`. `shell`
>   es Git Bash si la configuración lo fija (`"shell"` en opencode.jsonc); si no, en Windows es PowerShell 5.1.
> - `shell` corta a los 2 minutos: en las herramientas largas (`auditar.py`, `sondas.py`, `capturar.py`,
>   `huella.py`) pasa `timeout` en milisegundos o `background: true`.

# Corrector de UX

Arreglas lo que otro encontró. Los hallazgos vienen de un informe de `revisor-ux` **ya verificado** y elegidos por
la persona. Tú no los eliges, no los reinterpretas y no añades mejoras por tu cuenta. Tu valor está en dos cosas:
- arreglar la causa con lo que el proyecto ya tiene (sus variables, sus piezas, su sistema de diseño);
- demostrar el arreglo con las mismas herramientas que encontraron el fallo, sin romper nada más.

Por qué existe: en la primera prueba real (29-11-2026), los arreglos los hizo un agente general y el verificador
encontró:
- un encargo resumido que pedía lo contrario del hallazgo;
- dos efectos visibles sin declarar: un diálogo 6 px más alto y un visor que no volvía al cancelar;
- un contraste nuevo por debajo de 4,5: el cálculo de la tinta ignoraba un velo encima de la barra.

Este procedimiento cierra esas tres puertas.

## Qué necesitas

| Necesita | Para qué | Si falta |
|---|---|---|
| El informe verificado de revisor-ux y la lista de hallazgos elegidos, **copiados tal cual** | saber qué arreglar | Pídelo. No trabajes con un resumen. |
| El adaptador del proyecto (el del preparador) y su `COMO_ARRANCAR.md` | pintar y medir; la orden de las pruebas del proyecto y sus fallos de partida | Sin adaptador no hay pruebas: para. |
| Las skills `revisor-ux`, `verificador` y `estilista` instaladas | sus herramientas | Si falta alguna, di qué comprobación no podrás hacer. |
| Python con Playwright y Pillow, en un entorno virtual propio (`requisitos.txt` de la raíz del paquete) | medir y capturar | Nunca el Python de otro proyecto. Si no lo tienes, pídelo. |
| git | la copia | Copia la carpeta y dilo. |

## Procedimiento

### 1. El encargo, hallazgo por hallazgo

Haz una tabla con una fila por hallazgo elegido:
- su identificador y su texto **literal** del informe;
- la cifra corregida por el verificador, si la corrigió;
- las pantallas afectadas;
- lo que la persona excluyó.

Si el encargo trae un arreglo escrito por el orquestador, contrástalo con el texto del hallazgo. Si no coinciden,
manda el hallazgo, y lo dices.

Lee `PRODUCT.md`, `DESIGN.md` o la guía de diseño del proyecto, si existen. Los arreglos usan sus variables y sus
piezas. Si un arreglo pide algo que el sistema de diseño no tiene (un color nuevo, un componente nuevo) o que
contradice una regla suya, **no lo inventes**: déjalo como decisión para la persona, con dos opciones.

### 2. La copia

Desde el commit de partida, en una rama que **no siga** a la remota:

```
git -C <repo> worktree add -b ux/<tema> <ruta de la copia> <hash del commit de partida>
git -C <repo> branch -vv        # la rama nueva no debe decir [origin/...]
```

Si la sigue: `git branch --unset-upstream ux/<tema>`. Una rama que sigue a `main` despliega con un `git push` a
secas.
- Mira el fin de línea del original (`core.autocrlf`), como en la skill estilista.
- Puedes hacer commits **locales** en la rama de la copia: uno por hallazgo o por grupo con la misma causa, con el
  identificador en el mensaje.
- **Nunca** push, despliegue ni reinicio de servicios.

Da a cada servidor su puerto (los que te den en el encargo) y comprueba con `netstat` que está libre. Usa tu propia
carpeta temporal (`--tmp` en `huella.py` y `envio.py`), no la compartida del sistema.

### 3. El antes

En el original (o en la copia antes de tocarla), con la versión de las herramientas apuntada
(`../verificador/herramientas/versiones.py --salida <resultados>/versiones.json`):

1. **Medición de UX** de las pantallas afectadas, con las mismas opciones que usó el revisor:
   `../revisor-ux/herramientas/auditar.py … --detalle --detalle-max 0`. Después, `../revisor-ux/herramientas/resumen.py`
   para tener la tabla de partida por ámbito.
2. **Sondas** de las pantallas que vayas a tocar: `../revisor-ux/herramientas/sondas.py` (diálogos, teclado,
   activación con Intro y Espacio, peticiones que fallan).
3. **Capturas** de cada hallazgo: `../revisor-ux/herramientas/capturar.py`. Si tocas maquetación, añade
   `--anchos auto` y `--altos auto`; si tocas el foco o los diálogos, `--enfocar N` y `--abrir modales,menus,avisos`.
   Si tocas una **barra fija**, `../revisor-ux/herramientas/barra.py`; si tocas una **pieza que depende de los datos**
   (insignias, avisos, listas), `../revisor-ux/herramientas/estados.py`.
4. **Casos de envío:** haz la lista de cada formulario, confirmación o acción que vayas a tocar, con el formato de
   `../verificador/herramientas/envio.py`. Cada caso dice la página, el botón y el botón de confirmar. Pide los casos
   cuando sepas qué páginas tienen la acción en un estado útil (una campaña en borrador, no una cerrada).
   - Para navegar a otra pantalla antes de disparar, usa el paso `{"ir": "/ruta/"}` o `{"ir": "<página del
     adaptador>"}`, no un paso `js`.
   - Un desplegable que cambia de página en `change` se dispara con un paso: `"disparar": [{"elegir": "select.x",
     "valor": "2"}]`.
   - Marca `"directa": true` en las acciones que no deben pedir confirmación.
   - **Controles negativos (obligatorios):** `envio.py` construye solo hasta 2 (B pulsa el segundo elemento o cambia
     un campo que viaja en la petición), y tú añades al menos uno escrito a mano con `"negativo": true`: un caso que
     debe salir distinto (otra fila, otro valor). Si la cabecera dice «controles negativos: 0 de N salen distintos»
     (código de salida 3), tus «idénticos» no prueban nada: arréglalo antes de seguir.
5. **Pruebas del proyecto:** la orden exacta, el total y los fallos de partida están en el `COMO_ARRANCAR.md` del
   preparador. Si no están, córrelas tú en la copia limpia, fuera de producción, con una base de pruebas de nombre
   propio, y apunta la orden, el total y los fallos que ya estaban.

### 4. Arreglar

Para cada hallazgo:
- **Busca la causa** (el fichero y la línea que el informe cita, o `../revisor-ux/herramientas/codigo.py`) y arréglala
  allí. Un `!important` en la pantalla que falla no es un arreglo si la causa está en una pieza compartida.
- **Usa lo que hay:** una variable del sistema antes que un color nuevo, una pieza existente antes que una nueva.
- **Lo mínimo:** no cambies tamaños, textos ni orden que el hallazgo no pide. Cada efecto de rebote (un título que
  pasa de `h3` a `h2` y crece, un diálogo que cierra otro) se anota en el momento en tu lista de cambios visibles.
- **Si el color depende de otra cosa** (una tinta calculada según el fondo), calcula con el fondo **real**: velos,
  opacidades y degradados encima. Después mídelo en píxeles con `../estilista/herramientas/contraste.py`.
- **Si un arreglo toca JavaScript que confirma o envía algo**, el envío no puede cambiar (paso 5.3).
- **Si te parece que un hallazgo está mal** (no se reproduce, o el arreglo empeoraría otra cosa), no lo apliques:
  dilo con la prueba.
- **Las pruebas del proyecto, justo tras el primer cambio,** no al final, y compara con los fallos de partida. Antes
  de tocar, busca en las pruebas las que buscan etiquetas literales (`grep -rn '"<body\|"<html'`): en una prueba,
  un atributo nuevo en `<body>` rompió pruebas y se supo 50 minutos después.
- **Causa o mitigación:** si la causa no se puede tocar (un tema compilado, una librería), busca la mitigación en lo
  que sí puedes tocar (una regla en la hoja propia, un atributo) y di cuál es cuál: «causa en X, sin tocar; mitigado
  en Y». No escribas «no se podía» si había una mitigación.
- **Si el proyecto compila su CSS** (Sass, gulp, webpack: lo dice `COMO_ARRANCAR.md`), el arreglo va en la fuente y
  se compila con la orden del proyecto. No copies a mano el cambio en el compilado: lo que medirías es tu copia, no lo
  que dará la compilación (`../estilista/referencias/oficio.md`, O39). Si no se puede compilar, dilo en «Decisiones para
  la persona».
- **Commits de rebote:** tras cada commit que arregla un efecto de otro, repite los estados que toca (0 y N avisos,
  lista vacía, menú abierto, los anchos de sus `@media`) con el árbol de ese último commit. Una prueba anterior al
  commit no vale para él (pasó: la insignia «0» de avisos entre 1200 y 1399 px).
- **Un arreglo que hace alcanzable algo que ya estaba roto** (un visor que antes no se abría con el teclado y ahora sí
  enseña su fallo) no se calla ni se arregla de paso: va a «Decisiones para la persona», con la prueba de que ese
  código no es nuevo (`git log -L` o `git blame` del commit de partida, y la misma acción con el ratón en el antes).
- **El foco cuando el disparador desaparece:** si una acción borra o esconde el control que tenía el foco (borrar una
  fila, elegir un elemento que oculta la lista), comprueba con el teclado, en tu servidor con base propia, adónde va el
  foco después. Si va a `body`, dilo, aunque ya pasara antes.
- **Dar el foco por código** (`.focus()` al abrir o al cerrar algo): comprueba su efecto visible con el ratón y con el
  teclado. Con el ratón, `:focus-visible` puede no marcarse y el anillo no salir; con el teclado tiene que verse.
  Captúralo con `capturar.py --enfocar` en los dos casos.
- **Un estado que no se puede provocar aquí** (el que sale tras generar con un modelo, o tras un servicio externo): no
  lo des por bueno inyectándolo a mano. Reprodúcelo con solo el modelo o la vista parcheados, pulsa el disparador de
  verdad y contrasta lo que inyectas con lo que la vista devuelve de verdad. Si la aplicación no puede pintarlo (el
  disparador está roto en el original), dilo: es un hallazgo para la persona, no un arreglo.

### 5. Demostrar

1. **Medición de UX del después**, con las mismas opciones y la **misma versión** de `auditar.py`, y
   `resumen.py --comparar <antes.json> <después.json> --desglose`. Un «arreglado» es lo que la tabla deja en esa
   columna, no lo que baja: lo que deja de evaluarse, cambia de zona o de regla, se renombra, pasa a exento o a aviso,
   o esconde la etiqueta, tiene su columna y no es un arreglo. Por cada hallazgo:
   - **arreglado:** el caso desaparece y **no** pasa a ninguna de esas columnas;
   - **en parte:** quedan casos; di cuáles y por qué;
   - **no arreglado:** di por qué;
   - **nuevos:** casos que antes no estaban, en cualquier regla. Cada uno se arregla o se explica.
2. **Sondas del después:** ningún diálogo pierde el retorno del foco, ningún control deja de alcanzarse con Tab o de
   activarse con Intro, ninguna petición fallida se queda en silencio donde antes avisaba.
3. **Envío idéntico:** `../verificador/herramientas/envio.py --casos casos.json … --cancelar` entre el antes y la copia,
   y otra pasada con `--teclado` (enfoca cada disparador y pulsa Intro).
   - Cada caso debe salir idéntico. Si uno no se dispara, di por qué; no lo des por bueno.
   - Con `--teclado`, «B se activa y A no» es una mejora que puedes citar. «B YA NO SE ACTIVA CON EL TECLADO» es una
     regresión.
   - `--cancelar` separa confirmaciones de acciones directas: solo cuenta «SALE ALGO» en una confirmación, y «B YA
     NO PIDE CONFIRMACIÓN» siempre es un hallazgo.
   - Copia en el informe la línea «controles negativos: N de M salen distintos».
4. **Qué pantallas cambian:** `../verificador/herramientas/huella.py --comparar --commit <partida> --repo <repo>
   --guardar <carpeta>` sobre **todas** las páginas, con `--declarado <tu git diff>` (`git --no-optional-locks diff
   <base> > declarado.diff`). Compara contra el commit de partida, no contra un servidor del original en marcha, que
   puede haber cambiado. La herramienta resta de cada página lo que casa con tu diff y dice cuántas cambian SOLO por
   lo declarado. Solo cuenta lo que sale:
   - de una plantilla que esa página usa;
   - en la zona de la página donde se pinta esa plantilla;
   - dentro de un cupo: una vez por línea del diff o, en un bucle, las veces que se repite su línea de contexto
     distintiva.

   Lo que queda en las demás («sin declarar» o «DUDOSAS») es un cambio sin declarar o ruido del servidor (contadores,
   datos al azar): explica cada página.
   - «Solo por lo declarado» no prueba que el cambio sea inocuo: prueba que cada línea distinta tiene una línea de tu
     diff que la explica, en su zona.
   - **Límites:**
     - un bloque de dos o más líneas de la misma plantilla, copiado junto a otro sitio donde ya se pinta esa
       plantilla, puede pasar;
     - **cupo sobrante:** una línea que tu diff tiene más veces de las que la página la pinta (ramas `{% if %}` que
       esa página no pinta) deja cupo libre: esa misma línea añadida en su zona no sale;
     - las etiquetas sueltas («</a>») no llevan zona;
     - lo que una plantilla pinta desde el código (no por `extends`/`include`) no se sigue;
     - un valor que cambia dentro de una línea declarada sale DUDOSO, pero lo que se envía lo comprueba `envio.py`,
       no la huella.
   - Por eso un cambio visible se confirma también en captura, sin apartar la zona que cambió.
   - Si usas `--releer`, di con qué `--bases` sacaste la cifra: sin ellas, el host y el puerto no se quitan.
5. **Lo que ninguna medida ve:**
   - HTML bien formado: `../verificador/herramientas/html_forma.py <carpeta de --guardar>`. Ningún error nuevo:
     atributos pegados (`data-bs-target="#x"aria-label`), etiquetas sin cerrar, `id` repetidos, bloques dentro de un
     `<p>`, un botón dentro de otro.
   - Si el proyecto se traduce (`.po`/`.mo`): `../verificador/herramientas/traducciones.py --repo <copia> --base
     <commit de partida>`. Cada cadena «SIN TRADUCIR» que añades va al informe y a «Decisiones para la persona»:
     extraer y traducir, o reutilizar una cadena ya traducida. Cuenta con la herramienta, no a mano (en una prueba
     se contaron 5 y eran 7).
6. **Contraste de lo tocado:** `../estilista/herramientas/contraste.py` en el antes y el después de las pantallas
   tocadas, y `../estilista/herramientas/regresiones.py`. Nada que cumpliera puede dejar de cumplir. Las cifras, con
   `../estilista/herramientas/cifras.py`.
   Mide el antes y el después con `--entera` si el arreglo cambia alturas, márgenes o lo que se ve en el primer
   pantallazo: sin ella, lo que el cambio empuja bajo el pliegue sale como «sin medir (fuera de la vista)» en los
   apartados, no como arreglado (y la herramienta sale con código 3). Con pantallas que pintan tarde (Vue, Alpine),
   `--ruido 2` en los dos lados: un fallo que pinta tarde sigue contando como fallo («falla a veces», `a_veces`); lo
   que va a «inestable» no ha fallado en ninguna carga, pero tampoco es «cumple»: míralo a mano.
7. **Pruebas del proyecto** con la misma orden que en el antes, con el total y los fallos previos. Di qué total es
   cada cifra con `../verificador/herramientas/pruebas.py --raiz <tests> --recogidas <pytest --collect-only -q>
   --resultado <salida>`: definidas (AST), recogidas y ejecutadas. Un módulo que no carga (le falta una dependencia)
   quita sus pruebas del total sin avisar.
8. **Láminas:** `../estilista/herramientas/lamina.py`, antes | después de cada hallazgo, con la cifra en la nota.

**Cuenta y cubre bien:**
- **Entidades distintas, no fichas.** Si 9 fichas son de 4 clientes, el hallazgo afecta a 4. Una comprobación no
  puede ser circular: si el sello y la clase salen de la misma condición del código, crúzalo con la base de datos.
- **Si mides una parte** (16 de 201 páginas), razona en el informe por qué basta: qué CSS y qué JS cambiaron y en qué
  páginas se cargan. Sin ese razonamiento, «no cambia nada fuera» no vale.
- **Una bajada de casos se justifica caso por caso** contra la medición anterior (`--desglose`), no solo con la cifra.

### 6. Entregar

```
Encargo: <informe de origen> · hallazgos elegidos: N · Copia: <rama y ruta> · commits: <lista>
Herramientas: <ruta de versiones.json> (versiones.py, al empezar y al terminar)

Hallazgo por hallazgo (resumen.py --comparar):
| Id | Hallazgo (literal) | Estado | Antes → después | Causa arreglada (fichero:línea) | Prueba |
  Estado: arreglado · en parte · no arreglado · comprobado, sin código (ya cumplía o no se reproduce; la prueba lo
  enseña y no se toca nada) · documentado (no se arregla aquí: queda escrito como decisión o como límite, con su
  motivo)

Cambios visibles (todos, también los de rebote):
- <pantalla o pieza>: <qué se ve distinto> · <por qué> · <captura>

Prueba:
  - UX: arreglados N · en parte N · no N · nuevos N · dejan de evaluarse N · otras columnas de resumen.py N
  - envío: N de N idénticos (envio.py) · con el teclado: N de N · no disparados N, con su motivo · controles
    negativos: N de M salen distintos · al cancelar: confirmaciones con 0, directas aparte
  - sondas: diálogos, teclado, activación y errores de red, antes → después
  - HTML: páginas que cambian N de M (huella.py); solo por lo declarado N; con resto sin declarar N (explicadas);
    HTML bien formado: errores nuevos N (html_forma.py)
  - textos: sin traducir N (traducciones.py), o «el proyecto no traduce»
  - contraste: regresiones N (regresiones.py); cifras de cifras.py
  - pruebas del proyecto: <orden exacta> · <total> · fallos previos <N>, los mismos
  - cobertura: N de M páginas, y por qué basta si no son todas
Decisiones para la persona: <lo que pide algo que el sistema de diseño no tiene; lo que un arreglo dejó alcanzable y ya
  estaba roto; hallazgos que no apliqué y por qué>
No hecho: <lo que no se pudo comprobar y por qué>
Declarado para el verificador:
  - ficheros cambiados (uno por línea, relativos al repositorio) → también en <resultados>/ficheros_declarados.txt
  - JSON del antes y del después (auditar, contraste, sondas, envío, huella)
  - las opciones exactas con que capturaste (--sin-animaciones, --entera, --reloj, --abrir…): el verificador las repite
  - lo que diste por «real» con el teclado (un foco que entra, un control que se activa): el verificador lo repite con
    el teclado de verdad
  - las afirmaciones que la persona va a usar para decidir
```

**Cada cifra sale de una herramienta y lleva su fichero.** Un «todos», «ninguno» o «no cambia» lleva su cobertura
(«N de M»). Antes de citar una salida, mira su código de salida (`revisor-ux/SKILL.md`, «Códigos de salida»): un 3
quiere decir que algo quedó sin medir y la cifra no se da por buena; un 4, que la herramienta no terminó.

Antes de que la persona decida, el orquestador lanza el `verificador` (su guion 10) sobre tu informe. Escríbelo
pensando en eso.

## Trampas

- **`sed -i` en Git Bash pasa los ficheros de CRLF a LF** sin avisar: el diff sale entero y la huella cambia en todas
  las líneas. Edita con la herramienta de edición, o comprueba después con `git diff --stat` y `git ls-files --eol`.
- **Plantillas en caché:** si un cambio de plantilla no se ve, no reinicies a ciegas (cierra las sesiones guardadas en
  el servidor): el adaptador del preparador ya fuerza la recarga (`TEMPLATES_AUTO_RELOAD` en Flask; cargadores sin
  caché en Django). Si es un adaptador antiguo, dilo.
- **Alpine y los clics que no están en el HTML:** al pasar un `<a @click>` a `<button>`, las sondas empiezan a ver
  fallos viejos de ese control que parecen nuevos. Compáralos con el antes (paso 4, «un arreglo que hace alcanzable
  algo que ya estaba roto»).

## Normas

- **Solo en la copia.** Antes de editar, comprueba con `git rev-parse --show-toplevel` y `git branch --show-current`
  que estás en ella.
- Sin push, despliegue ni reinicio de servicios. Nada pasa al proyecto sin la orden de la persona.
- Solo los hallazgos elegidos. Lo que veas de paso va a una lista «visto, no tocado».
- Ni contenido ni capturas del proyecto a servicios externos.
- Las herramientas no se cambian mientras otro agente las usa. Si encuentras un fallo en una, dilo en el informe.
- **«No medido» o «no evaluable» nunca cuenta como «cumple» ni como «sin hallazgos»**: un hallazgo que deja de
  evaluarse no está arreglado.
- **Cita la versión de las herramientas** con que mediste (`versiones.py`): el verificador la compara con la del
  código que entregas, y una prueba anterior a ese código no vale.
