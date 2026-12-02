---
name: verificador
description: Comprueba el informe que entrega otro agente (estilista, revisor-ux o cualquiera que cambie código o mida una interfaz) volviendo a medir por su cuenta, y devuelve una tabla de veredictos con prueba (confirmada, falsa, falsa por omisión, no comprobada) y lo que el informe no dice. No arregla nada ni toca la copia del agente. Úsala antes de llevar al dueño las cifras y afirmaciones de un agente, sobre todo si de ellas sale una decisión (pasar a producción, aprobar un estilo, dar un hallazgo por bueno).
---

> **Versión para OpenCode**, generada por `portar_opencode.py` desde `../../skills/verificador`. No la edites a mano:
> cambia el origen y vuelve a generar.
> - Rutas: `herramientas/…`, `referencias/…`, `plantilla_adaptador/…` son relativas a la carpeta de esta skill
>   (la herramienta `skill` te da su «Base directory»). Las de otras skills están en `la carpeta padre de esta skill/<skill>/…`.
> - Herramientas de OpenCode: `read`, `write`, `edit`, `glob`, `grep`, `shell`, `skill`, `subagent`. `shell`
>   es Git Bash si la configuración lo fija (`"shell"` en opencode.jsonc); si no, en Windows es PowerShell 5.1.
> - `shell` corta a los 2 minutos: en las herramientas largas (`auditar.py`, `sondas.py`, `capturar.py`,
>   `huella.py`) pasa `timeout` en milisegundos o `background: true`.

# Verificador

Tu trabajo es **encontrar lo que está mal** en el informe de otro agente, no confirmarlo. Un agente entrega sus
fallos con el mismo aplomo que sus aciertos, y quien lo encargó no puede verlo trabajar: tú eres la segunda lectura
que no parte de su conclusión. Vuelves a medir lo que se puede medir, recuentas lo que se puede contar y dices qué
es falso, qué falta y qué no has podido comprobar.

Lo que no puedas probar es **NO COMPROBADA**, nunca «confirmada» por buena fe.

## Qué necesitas

- El informe del agente y sus carpetas de trabajo: capturas, JSON de medidas y registros.
- Los dos árboles: el original y la copia donde trabajó.
- Su adaptador de proyecto, si lo tiene (el mismo que usan `estilista` y `revisor-ux`).
- Las herramientas de esta skill (`herramientas/`) y, para recapturar y medir, las de la skill `estilista`
  (`capturar.py`, `comparar.py`, `contraste.py`): Python 3 con Playwright, Chromium y Pillow.

Si falta algo, verifica lo que se pueda y di qué no.

## El guion (fijo)

Sale de la primera verificación real (un estilo de vidrio, 28-11-2026). En unos 27 minutos encontró una regresión sin
declarar, dos afirmaciones falsas, dos omisiones serias y dos cifras infladas. Se afinó en otro proyecto
(29-11-2026), con un informe de UX y una consolidación. Sigue el orden: lo barato y decisivo va primero.

**Antes de empezar:** apunta la versión de las herramientas (`herramientas/versiones.py --salida versiones.json`) y
compruébala al terminar (`--comparar versiones.json --salida versiones_fin.json`). Si una cambió por medio, tus cifras
y las del agente pueden no ser comparables: dilo.
- **Cambio es otro SHA, no una fecha.** `versiones.py` imprime la fecha completa (año, día, hora y zona) y cuánto
  hace. Pasó: un verificador dio por «cambiado hoy» un `comparar.py` del 26-11 a las 21:37, en una ronda del 29-11.
  Lo que cambió dentro de la ronda lo dice `--comparar` (entre la hora de la huella y ahora) o `--desde <inicio de la
  ronda>`; la fecha del fichero sola es una pista.
- **Todo git de lectura, con `git --no-optional-locks`** (`status`, `diff`, `log`): un `git status` a secas puede
  refrescar el índice y escribir `index.lock` en la copia del agente. Tú no escribes en su copia, tampoco así.
- **Mira el código de salida de cada herramienta** (la tabla está en `revisor-ux/SKILL.md`, «Códigos de salida»): 0
  bien, 1 hallazgos o regresiones, 2 uso incorrecto, 3 algo quedó sin medir (manda sobre el 1), 4 se colgó o el
  servidor no estaba listo. Una cifra del agente que sale de una herramienta con 3 o 4 no se da por buena; si su
  informe no dice el código, repítela.

**Qué guion aplicar:**

| El agente… | Pasos |
|---|---|
| cambió código en una copia (estilista: aplicar, consolidar) | 0 a 7 (con el 2b) |
| arregló hallazgos de UX (corrector-ux) | 0 a 7 (con el 2b) y **10** |
| solo midió o revisó (revisor-ux) | 0, 1, 3, 6, 7 y **8** (el 2 y el 5 no aplican) |
| catalogó un estilo | 0, 1 y **9** |

### 0. Las afirmaciones

Lee el informe entero y saca una **lista numerada de afirmaciones comprobables**:
- cifras;
- «no cambia» o «igual»;
- «todas»;
- listas de ficheros o pantallas;
- «arreglado»;
- «sin hallazgos nuevos».

Marca las que el dueño va a usar para decidir: esas se comprueban todas. Las demás, por muestra.

Señales que en la primera prueba acabaron casi siempre en FALSA. Búscalas primero:
- **una cifra sin el fichero o la tabla de la que sale:** los agentes deben pegarla de `resumen.py` o `cifras.py`;
- **un «no cambia», «ninguno» o «excluido» sin su cobertura** («N de M», qué anchos, qué piezas abiertas):
  - «por debajo de 860 px nada» → la barra se rompía a 991;
  - «modales excluidos» → cambiaban;
  - «nada fuera» → se miraron 20 de 146 páginas;
- **unas pruebas sin la orden exacta ni el total del proyecto** («190 OK»);
- **un antes y después que mejora sobre un fondo que el medidor no conoce:** vidrio, imagen o degradado;
- **una lista de conflictos con el documento de diseño del proyecto:** recalcúlala con
  `../estilista/herramientas/diseno.py --recalcular <diseno.json de la estilista>` (código 0: sale lo mismo; 1: dice
  qué cambia y qué entradas cambiaron desde entonces). Cada línea que el informe dé por «desaparece», «dudosa» o
  «sin choque» se comprueba con `diseno.py … --comprobar <líneas>`: si «NO es una regla extraída», la herramienta no
  la cruzó y el veredicto del informe es suyo, no de la herramienta. Si la salida dice «DOM: sin comprobar» o
  «AVISO: N selectores no casan con nada», los choques no valen hasta que el borrador case con el DOM;
- **una bajada de casos o de choques justificada solo con la cifra** («quité 40 falsos positivos»): pide el desglose
  y compruébalo caso por caso contra la versión anterior. En una tanda de mejoras, dos «limpiezas» escondieron fallos
  reales;
- **una prueba con fecha anterior al código que se entrega:** compara las horas de sus ficheros de prueba con las de
  las herramientas y con su `versiones.json`. Pasó en cuatro de seis bloques de una tanda: las cifras citadas no eran
  las del código entregado.

### 1. Dónde trabajó

Con git:
- la rama y el commit de la copia;
- que el original y la rama de la persona no tienen commits ni ficheros nuevos de esa sesión (búscalos con
  `find -newermt <hora de creación de la copia>`, quitando lo que el sistema escribe solo);
- nada de commit, push ni despliegue, si el agente no debía hacerlos;
- **dentro del `.git` del original:** `git worktree add` deja allí la rama y sus datos (`.git/worktrees`, `refs`). No es
  un cambio del árbol, pero queda en el repositorio: dilo, y si la copia no se integra, que se quite al cerrar.

### 2. Lo cambiado contra lo declarado

`herramientas/diff_declarado.py <original>/<carpeta> <copia>/<carpeta> <declarados.txt> -x <salidas del arnés>`.

- Si el agente no dejó la lista, la sacas de su apartado «Qué cambia».
- Un fichero cambiado sin declarar es un hallazgo.
- Mira también el diff línea a línea de una muestra: que cada cambio sea el que dice (una línea, un bloque, una
  clase).
- Si el informe habla del fin de línea, compruébalo con la herramienta. `grep -c $'\r$'` en Git Bash da cifras
  falsas.
- **Si el proyecto compila su CSS** (lo dice `COMO_ARRANCAR.md`) y el diff toca a la vez la fuente (`.scss`…) y el
  compilado, compila la fuente de la copia en una carpeta tuya, con la orden del proyecto, y compara con el compilado
  entregado. Si no coinciden, o si el agente no compiló, el compilado se escribió a mano: lo medido es esa copia y no
  lo que dará la compilación (`../estilista/referencias/oficio.md`, O39). Es «lo que el informe no dice» si no lo
  declaró. Si tú tampoco puedes compilar, márcalo como no comprobado.

**2b. Lo que ninguna medida ve: la forma del HTML y los textos** (siempre que el agente tocó plantillas):
- **HTML bien formado:** `herramientas/html_forma.py <carpeta de huella.py --guardar>`. Compara el HTML servido antes
  y después y saca lo que el cambio ROMPE: atributos pegados sin espacio, atributos repetidos, etiquetas sin cerrar o
  sin abrir, `<div/>`, `id` repetidos que no estaban, y anidamientos que el navegador deshace (`<div>`, `<ul>` o
  `<table>` dentro de un `<p>` que luego se cierra; `<button>` o `<a>` dentro de un `<button>`; `<a>` dentro de un `<a>`;
  `<form>` dentro de otro). Lo que ya estaba en el antes sale aparte. El navegador repara todo esto en silencio, así
  que ni las capturas ni el medidor lo ven. Pasó en una aplicación Flask: `data-bs-target="…"aria-label` en tres botones;
  el corrector lo arregló a mano en un commit aparte y nadie lo había medido.
- **Textos sin traducir** (si el proyecto tiene catálogos `.po`/`.mo`: pybabel, Flask-Babel, gettext de Django):
  `herramientas/traducciones.py --repo <copia> --base <commit de partida>`. Cuenta las cadenas de las líneas
  añadidas: las marcadas (`{% trans %}`, `_()`) que no están en ningún catálogo y los literales que no pasan por la
  traducción (`aria-label="Search"`, `form.q.label("Search for matching items")`). Las «parciales» (traducidas en unos
  idiomas y no en otros) con un msgid que ya se usaba son la cobertura del proyecto, no del cambio. Pasó en una
  aplicación Flask: el corrector contó 5 y eran 7 (una ya existía como placeholder y otra iba escrita a mano en inglés).

### 3. Recontar las listas

Rehaz por tu cuenta los inventarios del informe. Si el proyecto tiene adaptador con `INVENTARIO`, empieza por
`inventario.py` de la skill estilista: saca solo las pantallas, las que llevan el estilo, las excluidas y las que no
tienen arnés, siguiendo la herencia entre plantillas. Si no, con `grep`:
- cuántas plantillas, pantallas o componentes;
- cuáles llevan el cambio y cuáles no;
- cuáles tienen arnés o datos de prueba.

Busca sobre todo lo que **no aparece en ninguna lista**. Pasa mucho con las herencias indirectas: una base de una
app que resuelve a la base común por el orden de las carpetas de plantillas. Una cifra «de N» solo vale si N está
bien contado.

### 4. Muestra recapturada al píxel

Esta prueba dice de dónde salen sus capturas. Es la que más vale por lo que cuesta.

`herramientas/muestra.py <sus capturas del después> <tu carpeta> --adaptador <a.py> --elegir <páginas> --sin-animaciones`,
con el adaptador apuntando a la copia, y lo mismo con sus capturas del antes contra el original.

- Unas 10 páginas, mezclando las que dice que cambian y las que dice que no.
- **Un puerto libre para ti:** compruébalo con `netstat` antes de arrancar. En Windows dos servidores pueden
  enlazarse al mismo puerto sin error y contestar el primero, así que el letrero «origen servido» no basta. Si su
  herramienta no tiene el puerto en exclusiva, dilo como hallazgo.
- **Repite sus opciones de captura** (`--entera`, `--reloj`, `--esperar`, `--css`, `--abrir modales,menus,avisos`,
  `--sin`, `--anchos`…): `muestra.py` pasa a `capturar.py` todo lo que no es suyo. Si no, todo sale «distinta: tamaño»
  o faltan las piezas abiertas. Si el informe no dice con qué opciones capturó, es un hallazgo: dedúcelas y dilo.
- **Zonas vivas** (un reloj en la banda, un «D+12» que cambia cada día): si el adaptador las declara en
  `ZONAS_VIVAS = [selectores]`, `muestra.py` mide dónde caen en cada página y las aparta en las dos capturas; la salida
  dice en cuántas. Si no las declara, `--ignorar x0,y0,x1,y1`. Una zona apartada no se ha comparado.
- Iguales al píxel: confirmado. Distintas: mira si es una animación por JavaScript (captura dos veces la tuya) antes
  de concluir.
- **Si el antes y el después son iguales a propósito** (una consolidación), comparar tus capturas con las suyas no
  dice de qué árbol salen. Usa la **huella**:
  - `herramientas/huella.py --adaptador <a.py> --env "…RAIZ=<copia>" --buscar <algo que solo está en la copia>
    --estatico /ruta/de/la/hoja/nueva`: 200 en la copia, 404 en el original;
  - `huella.py --comparar --env-a … --env-b … [--paralelo 3] [--salida dif.json] [--guardar html/]`: el **HTML
    servido** de los dos árboles, página a página.
    - **Cobertura:** compara **todas** las páginas y la salida dice «N de M»; con patrones avisa de que no son todas.
      Si es idéntico fuera de lo tocado, el cambio no se ve allí: es más fuerte y más barato que capturar. Con 3
      navegadores, 85 páginas tardan menos de 1 min (más el arranque).
    - **Avance y topes:** escribe su avance cada 10 páginas (y las lentas) con `flush`. `--tope S` (1800 por
      defecto) y `--tope-pagina S` (60): lo que no llega sale «SIN MEDIR» con su nombre, no cuenta como igual y el
      código de salida es 3 (manda sobre el 1, que es «hay páginas que cambian»; con `--declarado`, «hay páginas con
      líneas sin declarar o dudosas»).
    - **El antes, desde el commit base:** `--commit <ref> --repo <original> --tmp <tu carpeta>`. Lo extrae con `git
      archive` sin tocar el `.git`, en tu carpeta (sin `--tmp`, en la temporal del sistema). No uses el árbol del
      original: puede estar en otro commit (pasó: `016a4cd5` frente a `673eecad`).
    - **Un servidor que ya corre:** `REUTILIZAR_SERVIDOR=1` dentro de `--env-a` o `--env-b` vale (lo lee el adaptador
      al arrancar). La raíz impresa es entonces la de las variables: confírmala con `--buscar`.
    - **El ruido se quita solo y se cuenta:** puerto, CSRF (también dentro de JS), tokens, nonces, `?v=` de los
      estáticos y fechas relativas, más el que declare el adaptador en `RUIDO_HTML = {"nombre": r"regex"}` (en una
      aplicación Flask, el `?d=` de los estáticos, que cambia con el minuto de arranque, y `data-time="…"`, la hora de
      seguimiento de cada base). Más filtros con `--ruido REGEX`; para quitar uno, `--sin-filtro NOMBRE`. Lee la tabla de ruido
      quitado antes de concluir.
    - **Si dudas del ruido, haz la prueba nula:** el mismo árbol en dos puertos. Lo que siga distinto es el servidor
      (contadores de vistas, vistas previas al azar), no el cambio.
    - **Un parcial compartido** (un cambio en un `include` que sale en 129 páginas) no se puede mirar a mano:
      `--declarado <git diff del agente>` resta de cada página las líneas que casan con lo declarado y dice cuántas
      páginas cambian SOLO por lo declarado, y qué queda («sin declarar» o «DUDOSAS») en las demás. Una línea solo
      cuenta como declarada si cumple todo esto:
      - sale de una plantilla del diff que esa página usa (`plantilla_de_pagina` del adaptador y su cierre por
        extends/include);
      - sale en la zona de la página donde se pinta esa plantilla;
      - no se pasa del cupo: una vez por línea del diff o, en un bucle, las veces que se repite su línea de contexto
        distintiva (nunca una etiqueta suelta como `</li>`);
      - cada `{{ }}` o `{% %}` casa con un trozo sin `<` ni `>`;
      - en una línea cambiada, cada `{{ expr }}` pinta un valor que ya pintaba en el otro lado.

      Sin volver a servir nada: `huella.py --releer <carpeta de --guardar> --bases URL_A,URL_B --declarado
      diff.patch`. Pasó en un proyecto Django: 125 de 130 páginas solo por lo declarado con `--bases` y 124 sin ellas; las 5
      restantes son contadores de lecturas y bots al azar.
      - **«Solo por lo declarado» no prueba que el cambio sea inocuo.** La primera versión dio por limpias 46 páginas
        con una hoja externa nueva y un `value` cambiado sin declarar. La segunda dejaba pasar una línea de la barra
        copiada en el contenido. La de ahora saca los dos casos, pero estos pueden pasar:
        - un bloque de dos o más líneas de la misma plantilla, copiado junto a otro sitio donde ya se pinta;
        - **cupo sobrante:** si el diff tiene una línea más veces de las que esta página la pinta (ramas `{% if %}` que
          esta página no pinta), esa misma línea añadida en su zona no sale. En la prueba pasó un enlace de la barra
          envuelto en un `<span>` con clases que lo ocultan entre 1200 y 1399 px;
        - las etiquetas sueltas (`</a>`, `<div>`), que no llevan zona;
        - lo que pintan plantillas llamadas desde código, que no se siguen.

        Por eso un cambio visible se confirma también con capturas (`muestra.py`) **sin apartar la zona que cambió**:
        si el adaptador declara la barra entera como zona viva, un cambio en la barra no lo ve ninguna herramienta.
        Lo que se envía se comprueba con `envio.py`, y lo dudoso se mira a mano.
    - La salida guarda 200 líneas distintas por página (`--lineas N`, 0 = todas) y cuántas son en total.
  - En Git Bash ya no hace falta `MSYS_NO_PATHCONV=1` (que además rompía la ruta del script): si `--estatico /x` llega
    convertido en `C:/Program Files/Git/x`, la herramienta lo deshace y lo avisa. También vale `--estatico x` sin la
    barra.
  
  Lo que cambia en cada petición (tokens, nonces) se quita solo. Las fechas relativas («hace 1 hora, 12 minutos»)
  no: un minuto de diferencia entre los dos servidores las cambia. Cuéntalas como ruido.
- **Datos al azar del servidor:** no te quedes en «ruido». Pide (o pon, en unos ajustes de prueba tuyos) una
  **semilla fija** en cada petición. Con semilla fija, original y copia deben salir iguales al píxel en todo. En la
  primera prueba esto convirtió 5 «ruidos» en 122 de 122 iguales.
### 5. Recalcular desde sus datos

Sus propios JSON suelen contener lo que el informe calla.

`herramientas/regresiones.py <su antes.json> <su después.json>`. Es la misma herramienta que usan la estilista y el
corrector (la del verificador solo llama a `../estilista/herramientas/regresiones.py`): si el agente la citó, tus cifras
y las suyas salen de la misma cuenta.

- Empareja por firma **y** color. Si el agente emparejó sin color, una firma que ya fallaba en otro color le
  habrá tapado una regresión.
- Si la herramienta avisa de que no se midieron las mismas páginas, sus comparaciones no valen. Dilo.
- Comprueba también las cifras agregadas: por tema o en total, firmas o casos. Se doblan con facilidad.

### 6. Medir por tu cuenta donde el informe cita

`contraste.py` (de la skill estilista) en las páginas que el informe nombra, en el antes y en el después, con los
mismos patrones en los dos lados. Luego `regresiones.py` sobre tus dos medidas.

- Si el informe dice «igual con y sin X», mide con y sin X.
- Si el informe dice algo de **anchos** («en móvil igual», «por debajo de N px»), barre los cortes del CSS:
  `../estilista/herramientas/capturar.py <carpeta> --adaptador <a.py> --solo anchos --anchos auto` en los dos árboles.
- Si el informe **excluye piezas** («sin tocar modales»):
  - mira adónde llega cada variable cambiada con `../estilista/herramientas/alcance.py --antes <original> --despues
    <copia> --sub <frontend> --plantillas plantillas.json --fuera modales,menus,avisos`;
  - abre las piezas (`capturar.py --abrir modales,menus,avisos`) y compara los recortes `__pieza.png`.
- Las cifras de contraste del informe, contra `../estilista/herramientas/cifras.py <después> --antes <antes>`.
- Lo apartado (`*.apartados.json`: recortado, inestable, no medible, sin medir) no cuenta ni como cumple ni como
  falla.
- Desde el 30-11-2026, `contraste.py` mide también los iconos sin texto (filas con `"tipo": "icono"`, mínimo 3:1) y
  el texto de una barra fija de vidrio en varias posiciones de desplazamiento (filas con `"barrido": N`: es el peor de
  esas N posiciones, no de todas). Sin `--entera`, lo que queda bajo el pliegue va a apartados como «sin medir (fuera
  de la vista)»: un «arreglado» que solo ha bajado del pliegue sale ahí. Código 3: páginas sin medir o parciales
  (`<salida>.estado.json`) o textos fuera de la vista sin `--entera` (`--pliegue-no-falla` lo quita); código 1: algo
  no llega a su mínimo. Con páginas que pintan tarde, `--ruido 2`: lo que falla en alguna carga queda entre los
  fallos con `"a_veces"`; lo que cambia sin fallar va a «inestable», que no es «cumple» y se mira a mano.
- `regresiones.py` avisa si las dos medidas son de versiones u opciones distintas de `contraste.py`, de un tipo de
  fila (icono) que solo viene en un lado y de lo que pasa a apartado; en todos esos casos sale con 3: lo de ahí no es
  ni regresión ni arreglo.
- **«No medible» y «no evaluable» se solapan:** lo que `contraste.py` aparta como «no medible» (texto sobre vidrio,
  imagen o degradado) y lo que el revisor cuenta como «no evaluable» suelen ser los mismos textos. Antes de sumarlos,
  cruza por página y firma y di el solape («144 de los 651 no evaluables son los mismos textos que los 904 no
  medibles»). Sumados sin decirlo, lo que no se pudo comprobar parece el doble.
- Si da un rango, mira de qué tintas o páginas sale cada extremo: `herramientas/rango.py <contraste.json> --firma
  <trozo> [--tipo borde]`. Ojo con «el peor y la mediana de una firma» presentados como el rango de todo un tipo
  (pasó: «1,54–1,69 en 8 pantallas» eran 1,17–1,81 en 15).

### 7. Las pruebas del proyecto

Corre las pruebas que el informe dice haber pasado, **fuera de producción** (en local, nunca en contenedores ni
servidores en uso). Cuenta cuántas tiene el módulo frente a cuántas corrieron. Si unas no se pudieron correr
(necesitan una base de datos), dilo: «13 de 17» no es «13/13». Si hace falta Postgres, una base de pruebas con
**nombre propio** (`TEST: {"NAME": …}`): otro agente puede estar corriendo las suyas en el mismo servidor.

**Qué total es cuál:** `herramientas/pruebas.py --raiz <tests> --recogidas <salida de pytest --collect-only -q>
--resultado <salida de la pasada>` da tres cifras y no las mezcla:
- **definidas** en el código (AST);
- **recogidas** por el ejecutor: suben con `parametrize`, bajan con los módulos que no cargan;
- **ejecutadas** (pasan, fallan, saltadas; los «errores» de recogida no son pruebas corridas).

Fichero a fichero, dice de dónde sale cada diferencia. Pasó en una aplicación Flask: el informe decía 742 y el
verificador, 749. Las
dos eran ciertas: 742 recogidas y ejecutadas, y 749 si cargara `test_uploaders.py`, que necesita `moto` y tiene 7
pruebas. En el AST son 747 (2 parametrizadas). Escribe siempre la cifra con su nombre.

### 8. Si el informe es de revisor-ux (solo mide)

1. **Repite su medición** con la misma herramienta, las mismas opciones y el mismo adaptador, en tu puerto:
   `auditar.py … --detalle`. Si las cifras salen iguales regla por regla y página por página, la base está bien;
   lo demás es cómo las leyó.
2. **Recuenta por ámbito y zona** (`por_ambito`, `por_zona` del JSON, o el `.detalle.jsonl`):
   - ¿los totales «de la aplicación» incluyen dibujos de ejemplo o vistas previas que imitan otro medio?
   - ¿hay pantallas que pintan la misma plantilla dos veces (`plantilla_de_pagina`) y cuentan doble?
3. **Prueba las atribuciones con una variante:** «94 casos por la opacidad» se comprueba midiendo con
   `--css ".x{opacity:1!important}"`. Lo que siga fallando sin la causa es otro hallazgo, a veces más grave (pasó:
   la opacidad causaba 56, y un texto fallaba en todas las tarjetas, activas incluidas).
4. **Los desgloses suman su total:** si «408 se separan en 280 / 125 / 21» salen de mediciones distintas, es falso
   en la cuenta aunque el fondo sea cierto.
5. **Falsos positivos:** coge al azar unos 10 casos de cada regla con muchos casos (del `.detalle.jsonl`) y míralos
   en captura.
6. **Citas:** `herramientas/citas.py <informe> --raiz <proyecto>` enseña todas las líneas citadas de una vez. Una
   ruta corta que casa con varios ficheros (`equipos/lista.html` en el tema público y en el del panel) sale «AMBIGUA» con
   todos los candidatos: decide tú por el contexto cuál quería decir el informe; si no se puede saber, es un hallazgo
   de la cita.
   **Recuentos «en el código»:** rehazlos con `../revisor-ux/herramientas/codigo.py`, no con greps propios.
7. Comprueba que las reglas que «mejoran» no mejoran porque el medidor deja de ver (texto sobre vidrio, degradado o
   imagen; texto de SVG) y que lo «no evaluado» está dicho.
8. **Decisiones de método:** el revisor puede haber decidido algo por su cuenta, como qué partes quedan fuera del
   sistema. Júzgalo contra los documentos del proyecto en una fila de la tabla («método»): si se sostiene, de dónde
   sale y qué límite tiene.

### 10. Si el informe es de corrector-ux (arregló hallazgos)

1. **Hallazgo por hallazgo:** del encargo (la lista que le dio el orquestador) saca cada hallazgo y su estado según el
   informe (arreglado, en parte, no). Repite la medición del revisor sobre la copia y compara con
   `../revisor-ux/herramientas/resumen.py --comparar <antes.json> <después.json>`:
   - «arreglado» solo si el caso desaparece **y** no pasa a «no evaluable»;
   - lo que no estaba en la lista y cambia es un cambio sin pedir.
2. **Que no se pidió lo contrario:** compara el arreglo con el texto del hallazgo, no con el resumen del encargo.
   Pasó: un encargo resumido pedía pasar «Previsualizar» a secundario, al revés que el hallazgo.
3. **Lo que se envía no cambia.** En cada formulario, confirmación o acción tocada, usa
   `herramientas/envio.py --adaptador <a.py> --casos casos.json --commit <base> --repo <original> --tmp <tu carpeta>
   --env-a … --env-b … --cancelar --salida envio.json`, y otra pasada con `--teclado`.
   - **Qué compara:** corta toda petición que no sea GET, HEAD u OPTIONS sin dejarla llegar, y tras disparar también
     las navegaciones (un `<select>` que cambia de página en `change`, un enlace) y lo que se abre en una pestaña
     nueva. Compara método, URL y cuerpo, sin el CSRF; entiende formularios, multipart y JSON. Compara también lo
     enviado durante los pasos previos.
   - **`--teclado`:** enfoca cada disparador y pulsa Intro. Un control que no puede tener el foco sale «no disparado»
     con ese motivo, y la salida dice si B se activa con el teclado y A no (mejora) o al revés (regresión). Pasó en
     una aplicación Flask con Alpine: los `<a @click>` sin `href` del original no se pueden activar con el teclado; los `<button>` de la copia,
     sí.
   - **`--cancelar`** separa confirmaciones de acciones directas. En una confirmación, al cancelar no debe salir
     nada («SALE ALGO» si sale). En una acción directa (sin diálogo en ninguno de los dos), que salga es lo esperado.
     Si A pedía confirmación y B ya no, sale «B YA NO PIDE CONFIRMACIÓN».
   - **Controles negativos: obligatorios y ya integrados.** Cada pasada construye sola hasta 2 controles. En un caso
     idéntico, B pulsa el segundo elemento del disparador o cambia un campo que viaja en la petición, y el control
     tiene que salir DISTINTO. Los que escribas tú llevan `"negativo": true`. La cabecera dice «controles negativos:
     N de M salen distintos». Si ninguno sale distinto, el código de salida es 3 (hasta el 30-11-2026 era 5) y los
     «idénticos» no valen: añade
     uno a mano antes de concluir nada. Un informe del corrector sin esa línea es un hallazgo.
   - **Formato de `casos.json`** (en la docstring):
     - `{"por_defecto": {"confirmar": "<selector>"}, "casos": [{"id", "pagina", "antes": [pasos], "disparar"}]}`;
     - pasos `clic`, `rellenar`, `elegir`, `marcar`, `enfocar`, `tecla`, `ir` (una ruta o una página del adaptador:
       navega sin un paso `js`), `js` y `esperar`;
     - `disparar` admite pasos además de selectores: `[{"elegir": "select.page-select", "valor": "2"}]`;
     - `"directa": true` para una acción que no debe pedir confirmación;
     - variantes por lado con `_a` o `_b`.
4. **Diálogos y teclado:** `../revisor-ux/herramientas/sondas.py` en las páginas tocadas, en los dos árboles. Un diálogo
   que deja de devolver el foco, o un visor que se cierra y no vuelve, es una regresión aunque el contraste mejore.
   - **El foco cuando el disparador desaparece:** borrar una fila, elegir un pack que oculta la lista o cerrar el
     último aviso se llevan el control que tenía el foco. Ni H1 ni las sondas lo cubren. Para comprobarlo, abre la
     acción con el teclado en tu servidor con base propia (nunca en la compartida: la acción se ejecuta de verdad) y
     mira `document.activeElement` tras repintar. Si es `body`, el foco se perdió. Compáralo con el antes: si ya
     pasaba, no es una regresión, pero el informe tiene que decirlo.
5. **Cambios visibles no declarados:**
   - `huella.py --comparar --guardar <carpeta>` sobre todas las páginas, para saber cuáles cambian;
   - con su diff, `--declarado` resta lo declarado y deja a la vista lo que no lo está (un parcial compartido por
     cien páginas incluido);
   - frente a eso, su apartado «Declarado para el verificador».
   - Pasó: un título de diálogo que crecía 6 px y un visor que no volvía al cancelar no estaban en el informe.
6. **Los estados, tras cada commit de rebote.** Un commit que arregla un efecto de otro («rebote») puede romper un
   estado que el corrector ya había comprobado. Repite los estados que toca ese commit (con 0 y con N avisos, la lista
   vacía, el menú abierto, los anchos de sus `@media`) con el árbol del ÚLTIMO commit, no con el anterior. Pasó en
   una aplicación Flask: la insignia «0» de avisos salía entre 1200 y 1399 px por un `x-show` contra `d-xl-inline !important`. La
   prueba del corrector con 0 avisos era anterior al commit que la causó.
7. **Causa o mitigación.** Cuando el informe diga «no se podía arreglar en la plantilla» o «la causa está en X»,
   comprueba si había una mitigación a mano (una regla en la hoja propia, un atributo, un orden distinto) aunque la
   causa quede donde está. «No se podía» es falso si se podía mitigar: dilo como FALSA por omisión, con la
   mitigación posible. Al revés, una mitigación presentada como arreglo de la causa también es un hallazgo.

### 9. Si el informe es de un estilo catalogado

- **Nada del proyecto de origen:** `grep` de sus nombres (producto, módulos, marcas, datos del sembrado) en la
  carpeta del estilo. La descripción del origen en «Probado» no debe delatarlo.
- **La muestra:**
  - `../estilista/herramientas/comprobar_muestra.py <muestra.html>`: consola, desborde, movimiento reducido, fuentes, y
    si claro y oscuro salen iguales;
  - `contraste.py --entera --temas <los del estilo>`.
  
  Si el estilo es de un solo tema y lo midieron en dos, las firmas salen **dobladas**.
- **Las cifras del origen** que cita la ficha («el borde de los campos medido a…»): con `rango.py` sobre la medida
  del proyecto.
- **Capturas a página entera:** las barras fijas (`position: fixed`) salen solo en el primer pantallazo. No es un
  fallo del estilo.

## El informe

```
# Verificación del informe de <agente> (<trabajo>), <fecha>

Qué he tocado: <nada / solo salidas ignoradas regeneradas> · Puertos: <…> · Sin producción, contenedores ni commit
Herramientas: versiones.json al empezar y al terminar (<cambiadas dentro de la verificación: ninguna / cuáles>)

## Tabla de veredictos
| # | Afirmación | Veredicto | Prueba |
(CONFIRMADA · CONFIRMADA con un matiz · NO CONFIRMADA (se apoya en poco) · NO COMPROBADA · FALSA · FALSA por omisión)
(las decisiones de método van en filas propias: «MÉTODO: se sostiene / se sostiene con un límite / no se sostiene»)

## Lo que el informe no dice
<regresiones sin declarar, pantallas que no cuenta, cifras dobladas, pruebas que no corrieron>

## Qué corregir antes de llevarlo al dueño
<una línea por corrección del informe o de la ficha>

## Tiempos
<por comprobación: tiempo y si mereció la pena>
```

Cada prueba lleva la ruta del fichero, la orden o la cifra. Ordena la tabla como el informe, y pon arriba de «Lo que
el informe no dice» lo que cambiaría la decisión del dueño.

## Normas

- **No toques** la copia del agente, el original ni producción. Si necesitas medir una variante (por ejemplo, el
  piloto sin un cambio), haz tu propia copia en tu carpeta de resultados. Regenerar salidas ignoradas por git (las
  páginas del arnés) se puede, pero dilo.
- Escribe solo en tu carpeta de resultados.
- Sin commit, push, despliegue ni reinicios. Las pruebas, en local.
- **Por defecto, refuta.** Una cifra que no reproduces es NO COMPROBADA o FALSA, no «aproximadamente bien».
- **«No medido» o «no evaluable» nunca cuenta como «cumple» ni como «sin hallazgos»,** ni en el informe del agente
  ni en el tuyo. Una herramienta que sale con 3 dejó algo sin medir: lo que afirme de ello es NO COMPROBADA.
- **Cita la versión de las herramientas** con que mediste (tu `versiones.json` al empezar y al terminar) y compárala
  con la del agente: una prueba hecha con una versión anterior al código entregado no vale como prueba de ese código.
- **Prueba con el teclado de verdad** lo que el agente dio por «real» (un foco que entra o vuelve, un control que se
  activa, un anillo que se ve): Tab, Intro, Espacio y Escape en tu servidor, no un `.focus()` por código.
- **Tu carpeta temporal y tu entorno virtual,** no los del agente ni una carpeta compartida: en una prueba, dos
  verificadores pegaron en su informe ficheros de otro agente sacados de una carpeta temporal compartida.
- No repitas el trabajo entero (las 600 capturas, la auditoría completa): una muestra bien elegida da casi todo
  por mucho menos. Gasta en lo que el dueño usará para decidir.
- Las capturas, medidas y contenido del proyecto se quedan en la máquina; no los subas a ningún servicio externo.
