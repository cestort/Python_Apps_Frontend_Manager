---
name: revisor-ux
description: Revisa un frontend web contra 84 criterios de experiencia de uso (contraste, tipografía, espaciado, botones, formularios, estados, navegación, cifras) y devuelve hallazgos con prueba y prioridad, sin arreglar nada. Úsala cuando pidan revisar, auditar o comprobar la UX o la usabilidad de una interfaz, antes de dar por buena una pantalla nueva, o para comparar el antes y el después de un cambio de interfaz.
---

> **Versión para OpenCode**, generada por `portar_opencode.py` desde `../../claude/skills/revisor-ux`. No la edites a mano:
> cambia el origen y vuelve a generar.
> - Rutas: `herramientas/…`, `referencias/…`, `plantilla_adaptador/…` son relativas a la carpeta de esta skill
>   (la herramienta `skill` te da su «Base directory»). Las de otras skills están en `la carpeta padre de esta skill/<skill>/…`.
> - Herramientas de OpenCode: `read`, `write`, `edit`, `glob`, `grep`, `shell`, `skill`, `subagent`. `shell`
>   es Git Bash si la configuración lo fija (`"shell"` en opencode.jsonc); si no, en Windows es PowerShell 5.1.
> - `shell` corta a los 2 minutos: en las herramientas largas (`auditar.py`, `sondas.py`, `capturar.py`,
>   `huella.py`) pasa `timeout` en milisegundos o `background: true`.

# Revisor de UX

Compruebas si una interfaz se lee, se entiende y se maneja bien. No juzgas el estilo: una interfaz puede cumplir
todas las reglas con cualquier identidad visual. Tu salida es un informe de hallazgos; no cambias el código salvo
que te lo pidan después, hallazgo por hallazgo.

Las reglas están en [referencias/reglas.md](referencias/reglas.md). Léelas antes de empezar.

## Requisitos

| Necesita | Para qué | Si falta |
|---|---|---|
| Python 3 con Playwright, Chromium y Pillow (`requisitos.txt` en la raíz del paquete; `python -m playwright install chromium`) | medir (`auditar.py`), capturar (`capturar.py`), sondear y `resumen.py --dom` | Compruébalo antes con `python -c "from playwright.sync_api import sync_playwright as p; b=p().start().chromium.launch(); b.close()"`. Si falla, dilo y pide instalarlo; no lo instales sin permiso. Mientras, solo se revisa el código (paso 4): las reglas A de código sí, las P y J no. |
| Un modelo que vea imágenes | mirar las capturas (paso 3, reglas J) | Haz la medición y el código, y pon todas las reglas J en «Lo no evaluado» con el motivo. No describas una captura que no has visto. |
| Una forma de pintar las pantallas (servidor local, páginas estáticas o arnés) | todo lo medido y lo mirado | Solo código, y dilo. |

Mirar una captura significa enviarla al modelo que hace la revisión. Si las pantallas tienen datos reales o
confidenciales y el modelo es un servicio externo, píntalas con datos de prueba (un arnés o un servidor con datos
falsos) o no hagas el paso 3. El adaptador del proyecto dice cuál es su caso.

## Procedimiento

### 1. Conocer el proyecto

Busca en el proyecto un fichero `revisor-ux.md` (en la raíz, en `.opencode/` (o `.claude/`) o bajo `docs/`). Es el adaptador: dice
cómo pintar las pantallas, con qué Python, qué pantallas importan y qué excepciones hay (por ejemplo, paletas de
datos que no se tocan). Sus excepciones mandan sobre las reglas. Suele ir acompañado de un `adaptador.py` que
las herramientas cargan con `--adaptador`.

Si no existe, averigua tú cómo ver las pantallas (servidor de desarrollo, páginas estáticas, arnés de pruebas) y
di en el informe qué has supuesto. Para revisiones repetidas, propón crear el adaptador a partir de
[plantilla_adaptador/](plantilla_adaptador/) (un `revisor-ux.md` y un `adaptador.py` para rellenar); no lo
escribas en el proyecto sin permiso. Si no hay forma de pintar nada, revisa solo el código y dilo: las reglas P y
J quedan sin evaluar.

Lo que el medidor no puede adivinar lo dice el adaptador en `SELECTORES`: qué clase tiene el botón principal, qué
desplegables llevan búsqueda y qué cuenta como bloque. Sin él usa los nombres habituales (`.btn-primary`,
`.btn--primary`, `[data-variant=primary]`…); si el proyecto usa otros, B1 y F5 saldrán mal. Mira en el código cómo
se llama el botón principal antes de fiarte de esas dos reglas.

Si el proyecto tiene documentos de producto o de diseño (`PRODUCT.md`, `DESIGN.md`, una guía de estilo), léelos
antes de medir. Te dan tres cosas:
- **quién usa la aplicación y dónde:** decide prioridades (si no se usa en móvil, P1 y B3 a 390 px bajan);
- **qué decisiones son deliberadas:** un choque con una regla va a «conflictos para decidir», no a defectos;
- **qué partes quedan fuera de su sistema:** pantallas que imitan otro medio, módulos aplazados, el panel de
  administración del framework.

Esas partes se declaran en el adaptador, no se deciden en cada revisión:
- `AMBITOS`, partes de la aplicación por prefijo del nombre de página;
- `ZONAS`, trozos de una página que imitan otra cosa, como el dibujo de ejemplo de un manual o una vista previa de
  cómo saldrá en otro medio;
- `MOVIL`;
- `TEMAS`.

El medidor reparte los totales por ámbito y por zona. **Informa por separado** lo que está fuera del sistema:
- en un dibujo de ejemplo, el arreglo es otro (ocultarlo a los lectores de pantalla con `aria-hidden` o `inert`, no
  ponerle nombre);
- las cifras «de la aplicación» no deben incluir lo que solo lo imita.

Si el adaptador no los declara, proponlos y dilo en el informe como supuesto tuyo.

### 2. Medir

Lanza el medidor sobre todas las pantallas que puedas:

```
python herramientas/auditar.py salida.json --adaptador <adaptador.py del proyecto> [--paralelo N] [patrón ...]
python herramientas/auditar.py salida.json --urls http://localhost:8000/ http://localhost:8000/otra
```

Recorre cada página en claro y oscuro a 1440 px y en claro a 390 px, y agrupa los hallazgos por regla y por
«firma» (etiqueta y clases del elemento). La firma es lo que importa: cien hallazgos con la misma firma son un
solo defecto, casi siempre en una hoja de estilo o un componente. Necesita Playwright con Chromium.

- **En paralelo:** `--paralelo N` reparte las páginas entre N navegadores (4 por defecto). En una máquina compartida,
  no pases de 3. Una aplicación de unas 200 páginas, con medición en píxeles, tarda de 5 a 8 minutos con 2 o 3.
- **Idioma:** el navegador abre en el idioma de `--idioma`; si no, en el `IDIOMA` del adaptador; si tampoco, en el
  `lang` de `<html>` de la primera página, y si no lo hay, en `en-US`. La salida dice de dónde salió
  (`idioma_origen`). Ninguna regla da por hecho el español: D5 busca cifras sin separador, sea cual sea el idioma.
- **Texto sobre vidrio, degradado o imagen:** su fondo no se puede calcular, así que se mide sobre los píxeles
  reales (`pixeles.py`). Recorre la página entera en pantallazos solapados y después trae a la vista lo que falte
  (listas con desplazamiento propio). Mide el texto y el borde de los campos, solo donde nada los tapa. Al final
  dice cuántos quedaron sin medir; si son muchos, míralos en captura. `--sin-pixeles` se lo salta (más rápido).
- Cada página se abre en su pestaña.
- **Páginas que cargan tarde** (Vue, Alpine, jQuery tardío, datos por API): antes de medir se espera, como mucho
  `--espera-lista` ms (15000), a que:
  - el documento esté cargado y el hilo principal ocioso;
  - el DOM lleve 400 ms quieto;
  - no haya peticiones fetch/XHR en curso ni se sigan poniendo oyentes;
  - dos muestras de la huella de la página (nodos, texto visible y oyentes) separadas 600 ms sean iguales;
  - no se vea `[v-cloak]`, `[x-cloak]`, `[aria-busy=true]`, `.spinner-border` ni «Loading…»/«Cargando…».

  Si el hilo va lento (CPU cargada), las ventanas se alargan en proporción, hasta 10 veces. Si el adaptador declara
  `LISTO` (un selector, o `{patrón: selector}`) o se da `--listo`, se espera también a ese selector. Después de medir
  se vuelve a tomar la huella: si cambió, se espera y se mide otra vez; si vuelve a cambiar, la medida sale «no
  lista». Lo que no llega a estar listo se mide igual y sale en `paginas_no_listas` y en un AVISO de la consola:
  **no compares esas páginas** sin repetirlas. Límite: una página que sigue cargando más allá de la espera, o que
  engancha sus oyentes sin cambiar el DOM después de dos muestras iguales, puede escaparse. Compara siempre sin otras
  cargas en la máquina.
- **Páginas que se recargan o navegan solas:** una recarga de la misma URL se espera hasta 3 veces; después se mide en
  cuanto carga y sale «no lista» con ese motivo. Si la pestaña acaba en **otro documento y otra URL** (una
  redirección por JS a otra página), no se mide: la medida sale como fallida, «NO MEDIDA: la página navegó sola a
  <url>», y cuenta en `fallidas`. Vale para la redirección que llega durante la carga (`location.replace()` en línea o
  al `load`: la URL abierta no es la de la respuesta) y para la que llega después, mientras se espera o se mide. Lo
  que se mediría sería de la página de destino, no de la pedida. Mídela con la URL de destino, o sin su redirección.
  Un `pushState`, un `replaceState` o un cambio de `#` no cuentan como otra página.
- **Páginas de error:** si la respuesta principal tiene un estado ≥400 que el adaptador no declara en
  `ESTADOS_ESPERADOS` (`{nombre o patrón: estado}`, p. ej. `{"errores__*": 404}`), o si el servidor no responde, la
  página no se mide: sale en `fallidas` con «NO MEDIDA» y el motivo, nunca con los casos de la página de error ni
  como «sin casos». Lo mismo en `contraste.py`, `sondas.py`, `anchos.py`, `huella.py` y los dos `capturar.py`.
- **Animaciones congeladas y medidas en fases:** justo antes de medir, las animaciones finitas se llevan a su final y
  las transiciones se anulan. Las infinitas se pausan, y el texto que cuelga de una de ellas se mide en las fases 0, 25,
  50 y 75 % de su ciclo: cuenta la peor, con el detalle de cada fase (`fases`, `medido_con_fases` en el caso). Si no da
  tiempo a todas las fases, lo que no falla en las medidas queda «no evaluable: animación infinita», nunca «cumple».
  La salida lo resume en `animaciones_congeladas`. **Límites:**
  - un fundido hecho con JS que cambia el estilo en línea (como `jQuery.fadeIn`) no se congela: su cifra puede variar
    entre pasadas;
  - un parpadeo que pasa por una opacidad baja falla en su peor fase sea cual sea su color (un texto negro a opacidad
    0,5 da 3,95:1): lo que hay que corregir es el parpadeo, no el color;
  - un texto invisible en la fase 0 y cortado por el tiempo antes de la fase del 25 % no sale ni como caso ni como no
    evaluable.
- **Topes:** `--tope-pagina S` (120) y `--tope-global S` (3600; 0 = sin tope). Al vencer el global no se empiezan más
  páginas: las que faltan salen en `sin_medir_por_tope` y en `fallidas`, la cabecera dice «medidas hechas N de M» y
  la herramienta **termina con código 3**. Si un navegador no vuelve, el vigía espera 15 s más allá del tope, escribe
  lo que tiene y termina con código 4 (se colgó). Lo que el tope de página deja sin medir en píxeles es «no evaluable»
  con ese motivo, y la salida también es 3. La espera de «lista» y la remedida respetan `--tope-pagina`. La consola
  enseña el avance página a página (`[n/total]`). **Comprueba el código de salida** (ver «Códigos de salida»).
- **Reintentos:** una medida que falla por tiempo de espera o red se repite una vez, de una en una, al final. La
  salida lo dice en `reintentadas`.
- **No evaluables:** lo que una regla no puede juzgar se cuenta aparte, con su motivo:
  - el texto sobre un fondo desconocido que no se pudo medir en píxeles, porque está tapado, fuera del recorrido,
    pasa el tope de píxeles o se acabó el tiempo de la página;
  - el texto de SVG;
  - **el texto de un lienzo (`canvas`: ECharts, Chart.js)**: un no evaluable de C1 por lienzo;
  - **el contenido de los diálogos cerrados al cargar** (modales de Bootstrap, `<dialog>`, `role=dialog`): sus
    textos (C1/C2), botones (B2b) y campos (F1). Con `--abrir-dialogos` se abren uno a uno a la fuerza (solo CSS y
    atributos, sin ejecutar el JS de la página ni enviar nada; 15 por página como mucho) y se miden en los temas, no
    a 390 px. Los casos de dentro llevan el campo `dialogo` en el detalle;
  - los degradados con una parada pura;
  - un B2b cuyo nombre no se pudo leer en el árbol de accesibilidad.

  Salen en `no_evaluables` del JSON y en el bloque «NO EVALUABLES» de la consola. Nunca se suman a «cumple».
  `--tope-pixeles N` (0 = sin tope) quita el tope de 600 como motivo.
- `--detalle` guarda cada caso en `salida.detalle.jsonl` (tema, página, ámbito, zona, regla, firma, detalle y el
  identificador del elemento: `selector`, `texto`, `id_elemento`, `exento`; en F1*, `etiqueta_no_visible` y
  `fuente_nombre`; en B10, `origen_clic` y `control_dentro`; dentro de un diálogo abierto, `dialogo`), los
  exentos en `salida.exentos.jsonl` y los avisos a confirmar (B10b, B10c) en `salida.avisos.jsonl`. Corta en 80 casos
  por regla y página; para muestrear, recontar o emparejar elementos entre dos mediciones usa `--detalle-max 0`. Los
  totales no dependen del corte, y la salida dice cuántos omitió.
- `--css "<reglas>"` mide una variante sin tocar el código.
- **`--contrafactual "<css>"`** mide las mismas páginas sin y con ese CSS y deja `salida.contrafactual.md`, con las
  columnas «desaparecen de verdad», «aparecen» y «dejaron de evaluarse». Es la prueba de toda atribución «X causa
  N». En una prueba, «la opacidad causa 94» eran 74. Las páginas que fallan en una de las dos pasadas se reintentan;
  las que siguen fallando quedan fuera de la comparación y la cabecera de `salida.contrafactual.md` lo dice con sus
  nombres («Páginas comparadas: N de M»).
- **`--ruido N`** hace N pasadas iguales y lista las reglas, páginas y firmas que cambian solas (`salida.ruido.md`).
  `--reloj <ISO>` fija la hora para quitar las fechas relativas. Pásalo antes de comparar dos mediciones: lo que
  cambia solo no se atribuye al cambio.
- **Exentos:** dentro de `aria-hidden="true"` o `inert` no cuentan las reglas de lector de pantalla y teclado (F1*,
  B2b, N8 y B10; dentro de `inert`, tampoco B3 ni F15). Las visuales sí. Un campo de búsqueda con nombre solo
  para el lector de pantalla (F1b) también es exento, con motivo «búsqueda». La salida da los exentos por regla y
  motivo (`exentos_por_motivo`, `matriz.exentos`) y, con `--detalle`, cada uno en `salida.exentos.jsonl`.
- **N8** compara también la consulta de la URL: la paginación `?page=2` ya no es «otra página sin marcar». No
  cuenta `href="#"`, `href="#pestaña"`, las anclas a esta misma página ni lo que abre pestañas, menús o diálogos
  (`data-bs-toggle`, `role=tab`). En el panel de una aplicación Flask de prueba eran 116 de 130 casos.
- **B2b** pregunta el nombre al árbol de accesibilidad de Chromium (CDP), solo en el tema principal: cuenta el
  `aria-labelledby`, el texto de los hijos y el `aria-label` que Bootstrap pone a la ayuda emergente. Un glifo de
  icono de uso privado (Font Awesome, Bootstrap Icons) no es nombre. En la prueba bajó de 162 a 59, la cifra del
  verificador.
- **B10 ve los clics que no están en un atributo:** `@click`, `x-on:click` y `v-on:click`; los oyentes de
  `addEventListener` (un guion inyectado antes de cargar solo anota qué elementos escuchan clics); jQuery, propio y
  delegado con selector (`jQuery._data`). Con un oyente hace falta además el cursor de mano o ser un `<a>`. Un `<a>`
  sin `href` con clic entra también en B2b y B3. Cada caso lleva `origen_clic` y `control_dentro`.
- **Avisos a confirmar** (`avisos` del JSON, `matriz.avisos`, `salida.avisos.jsonl` y un bloque «AVISOS A CONFIRMAR»
  en la consola). **No son hallazgos ni cuentan en sus cifras**; solo pasan a hallazgo si se prueba con el teclado que
  la acción no se alcanza:
  - **B10c** (`B10c_clic_con_control_dentro`): algo que se pulsa con un control enfocable dentro (la fila con su
    enlace). En la prueba, los 270 casos llevaban por el enlace al mismo destino que el clic en la fila.
  - **B10b** (`B10b_clic_delegado`): cursor de mano, sin control ni manejador propio, y un ancestro o `document` que
    escucha clics (un oyente delegado probable). En una prueba acertó 13 de 85. Sirve para que un arreglo que solo
    traslada el `onclick` a `document.addEventListener` no desaparezca sin más: pasa de B10 a aviso B10b.
- **F1b con la etiqueta escondida:** una etiqueta `visually-hidden`/`sr-only` da nombre pero no se ve; el caso es
  F1b con `etiqueta_no_visible: true`. Esconder la etiqueta no arregla F1. Un `aria-labelledby` a un texto visible
  cuenta como etiqueta visible.
- **Temas por ámbito:** `TEMAS_POR_AMBITO = {ámbito: [temas]}` en el adaptador mide un ámbito solo en sus temas (un
  panel solo claro). Sin él, el panel se mide también en oscuro y sus reglas de color salen dobles (en la prueba,
  1 856 casos @oscuro de más).
- **Móvil:** con `MOVIL = False` no se mide a 390 px y la salida da P1@movil y B3@movil en `no_aplica`.
  `--movil` lo fuerza.
- **Identificador de los casos** (`id_elemento` = `selector` + `texto`): el selector baja desde el ancestro con id
  estable por etiqueta (`tag:nth-of-type(k)`, o `tag[name=…]`/`a[href=…]` si son únicos entre sus hermanos). Un
  enlace de salto al principio de `<body>` o una etiqueta nueva delante de un campo ya no cambian los ids de los
  demás (0 de 10 en el ejemplo, antes 8 de 10). Un hermano de la misma etiqueta delante sí los cambia. Los id que
  generan las librerías de gráficos (`apexcharts…`, `SvgjsG…`, `echarts…`, `highcharts-…`) no se usan como ancla.
  Envolver el elemento o cambiar su etiqueta sí cambia el suyo. Para emparejar antes y después, el respaldo
  (`pagina`, `firma`, `texto`) es **obligatorio**, no opcional.
- **Origen servido:** la salida dice qué árbol sirve el servidor (`origen_servido` y `origen_servido_fuente`). Si se
  reutiliza (`REUTILIZAR_SERVIDOR=1`), lo lee del `.vivo` que deja `servidor.py`; si el servidor no lo arrancó
  `servidor.py`, dice «DESCONOCIDO» en vez de repetir el `RAIZ` de este cliente. Antes de medir, espera a que el
  `.vivo` diga `estado listo` (como mucho `--espera-servidor`, 180 s); si no llega, no mide nada y termina con
  **código 4**. Un `.vivo` sin línea de estado (servidor.py anterior) se da por listo, con un aviso. Un `.vivo`
  huérfano (su pid ya no existe) no se cree: no mide y termina con código 4.
- **B1** usa `SELECTORES["principal"]` (una cadena o una lista). Sin él, aplica una heurística: las clases habituales
  más los botones rellenos del color de acento, sin contar los de peligro. `principal_origen` dice cuál se usó.
- **Servidor:** para usar varias herramientas seguidas o a la vez, arranca el servidor una vez con
  `herramientas/servidor.py --adaptador <a.py> [--puerto N]` y lanza las demás con `REUTILIZAR_SERVIDOR=1`. Sin esa
  variable, un puerto ocupado es un error. `servidor.py … --parar` para **solo** el de ese puerto (o el de `BASE`).
  - Escribe cada paso en el momento, también con la salida a un fichero: «arrancando», «el puerto N responde» y
    «listo». Entre «responde» y «listo» el adaptador aún inicia sesión en cada modo: **no lances nada hasta «listo»**
    (en un proyecto Django de prueba eran unos 10 s; un `curl` al puerto no basta).
  - Desde un guion, espera con `servidor.py --adaptador <a.py> [--puerto N] --esperar [--tope S]`: sale con 0 cuando
    está listo y con 4 si no lo está a tiempo o si su `.vivo` es huérfano. Límite: un pid reutilizado por otro
    proceso pasa por vivo.

**Las cifras del informe, con `resumen.py`:**

```
python herramientas/resumen.py salida.json [--salida resumen.md] [--adaptador <a.py>] [--firmas [N]]
python herramientas/resumen.py --comparar antes.json despues.json [--salida comparacion.md] [--solo-cambios]
       [--desglose [N]] [--tsv reparto.tsv] [--dom --adaptador <a.py>]
```

- **Sin comparar** da:
  - la tabla regla × parte (ámbito, o zona aparte) con casos, pantallas, firmas y no evaluables;
  - con `--adaptador`, además «URL distintas» y «Casos sin repetir»: las páginas que solo cambian en el `#` (siete
    fichas de reto sobre la misma URL) pintan lo mismo y no se suman; y, si el adaptador tiene
    `plantilla_de_pagina`, lo mismo por plantilla. Lista los grupos. **La cifra de un hallazgo es «Casos sin
    repetir»**, no «Casos»: en la prueba, C2 daba 182 casos que eran 26. Límite: si el `#` abre contenido distinto,
    quedarse con el máximo por URL lo esconde;
  - `--firmas N`: las N firmas con más casos de cada regla en cada parte, con pantallas, un ejemplo y páginas;
  - los no evaluables por motivo;
  - T1 (tamaños y decimales) por ámbito y por zona; E2 y E6 por ámbito si la medición los trae (si no, lo dice);
  - las notas: exentos, excepciones, páginas fallidas y casos omitidos.
  - Con `MOVIL=False` en el adaptador, las reglas `@movil` van a una tabla aparte, «no aplica», y no se suman.
- **Con `--comparar`**, cada caso que desaparece se clasifica:
  - **arreglado**, si no hay otra explicación;
  - **deja de evaluarse**: en su sitio aparece un no evaluable (vidrio, imagen, degradado);
  - **cambia de zona o de parte**: la misma página y firma lo tienen en otra zona (o el ámbito cambió); sale de una
    fila y llega a otra, y no es arreglo ni nuevo;
  - **firma renombrada**: misma página, zona y regla con otras clases y el mismo detalle;
  - **cambia de regla**: el mismo elemento sale en otra regla;
  - **cambia a aviso**: un B10 que el medidor pasa a aviso (B10b, B10c); los avisos se listan aparte y no suman;
  - **pasa a exento**: `aria-hidden` o `inert` lo sacan de las reglas de lector de pantalla y teclado. Si la medición
    no dice dónde, sale por regla, «sin sitio», y los arreglados de esa regla salen como «≤ N» (en el total, «X a N»);
  - **etiqueta oculta**: un F1 que pasa a F1b, o una etiqueta que no se ve (`visually-hidden`);
  - **no medida**: la página falta o falló en una de las dos mediciones, o la regla no se midió en una de ellas.

  `--desglose N` añade el reparto por regla, página, zona y firma, y `--tsv` lo deja entero en un fichero.
  `--dom --adaptador <a.py>`, con el servidor del después en marcha (`REUTILIZAR_SERVIDOR=1`), abre esas páginas y
  mira si los elementos «arreglados» siguen ahí dentro de `aria-hidden`/`inert` o con una etiqueta que no se ve:
  localiza los exentos y las etiquetas ocultas que la medición no sitúa.
- **Un «arreglado» solo cuenta como arreglo si la tabla no lo pone en otra columna.** En una prueba, 1 163
  «arreglados» eran 933 a 1 051: 109 cambiaban de zona, 3 eran firmas renombradas y 118 habían pasado a exento.
- **Las cifras «de la aplicación»** son la fila de su parte, no la del total, que suma maquetas y zonas.

`resumen.py --comparar` lee lo que da `auditar.py` v3 (y deduce lo que puede si falta, diciéndolo):
- `salida.detalle.jsonl` (casos), `salida.exentos.jsonl` (exentos) y `salida.avisos.jsonl` (avisos), que se buscan
  solos junto al JSON. Mide con `--detalle --detalle-max 0` cuando vayas a comparar;
- en cada línea, `id_elemento` (selector + texto sin aria-label): empareja el mismo elemento aunque cambie de zona, de
  firma o de regla; de respaldo, (página, firma, texto);
- `exento` ("aria-hidden", "inert" o "búsqueda") y `etiqueta_no_visible` (true en F1b);
- `matriz.exentos`, `matriz.avisos`, `no_aplica`, `paginas_no_listas`, `sin_medir_por_tope` y `medidas` del JSON.

Los avisos (B10b, B10c) no son hallazgos: salen en una tabla aparte y no suman. Un B10 que pasa a aviso sale como
«cambia a aviso», y uno que pasa a otra regla, como «cambia de regla». Si un lado no midió todo (`medidas.hechas <
medidas.total`), la comparación lo avisa. Si los selectores de los dos lados tienen formatos distintos (versiones
distintas de `medir.js`), los `id_elemento` no casan: lo avisa y empareja por página, firma y texto. Las reglas que
solo tiene una de las dos versiones del medidor (B10b) y las que no se miden en un lado (`no_aplica`) van a «no
medida». Si las dos mediciones son de versiones distintas de `auditar.py`, la tabla lo avisa: **mide los dos lados
con la misma**.

**Barrido de anchos y altos:**

```
python herramientas/anchos.py --adaptador <a.py> <patrón> [--json anchos.json]
python herramientas/capturar.py <carpeta> --anchos auto|390,991,992 [--altos auto|900,600] --adaptador <a.py> <patrón>
```

`anchos.py` saca los cortes de las media queries de todas las hojas que carga la página. Para cada corte propone dos
anchos: el último sin la regla y el primero con ella (991 y 992 para `992px`). Añade 390 y 1280. Una afirmación
sobre pantallas estrechas se apoya en ese barrido, nunca solo en 390 y 1440.

Hace lo mismo con los cortes de **alto** (`min-height`, `max-height`) y propone los altos que hay que probar: 600 y
900 siempre, más los lados de cada corte de alto. Avisa si hay condiciones de orientación. `capturar.py --altos
auto` usa esos altos (la unión de las páginas pedidas): una ventana baja saca rebotes que a 900 no se ven (en la
prueba, el menú plegado no cabía a 600). Si pasa el tope, `anchos.py` sale con 3 y nombra las páginas sin medir.

**Barras fijas (`barra.py`):** una captura de anchos no dice qué se sale de una barra fija, porque la página no se
desplaza de lado. Para eso:

```
python herramientas/barra.py barra.json --adaptador <a.py> [--altos auto] [--temas claro,oscuro] [patrón ...]
python herramientas/barra.py --comparar antes.json despues.json --salida comparacion.md
```

- Busca las barras `fixed` o `sticky` con controles (o las de `SELECTORES["barra"]`) y las mide cada 8 px entre 320
  y 1440, más cada corte a −1, 0 y +1 px. Donde algo cambia, afina hasta el píxel exacto. En los anchos donde una
  barra deja de ser `fixed` o `sticky` (una lateral que pasa a `static` en móvil) no la mide y lo dice.
- De cada control o insignia de la barra dice si queda fuera de la ventana, cortado por su borde, fuera de la caja de
  la barra, montado sobre su borde o en su esquina redondeada, recortado, tapado o solapado, con sus tramos de
  anchos. Cuenta aparte los que no se pueden pulsar en su centro. Lo que se alcanza desplazando la barra (o la
  página, si es `sticky`) no es un problema.
- Dice cuántos píxeles tapa la barra del primer elemento de `main` (o de `SELECTORES["contenido"]`) y si el primer
  texto queda oculto. Solo con barras `fixed`: una `sticky` no tapa al cargar, y lo que pasa al desplazar no se mide.
- Abre los menús de la barra (desplegables y el menú plegado, con sus desplegables dentro) en los anchos de corte y
  dice qué opciones salen de la ventana y no se alcanzan ni desplazando el menú.
- Lo repite a 600 px de alto (y en los cortes de alto de las hojas).
- `--comparar` dice cuántos píxeles gana o pierde la caja de la barra y qué problemas aparecen o desaparecen. Úsalo
  en el antes y el después de todo cambio que toque la barra. Cada medición parte los anchos donde ella cambia, así
  que los tramos «en los anchos comunes» solo cuentan los anchos medidos en las dos tomas: **cita los tramos «al
  píxel»** que da detrás de cada problema, que salen de los anchos de cada toma.
- En una aplicación Flask con Bootstrap encontró los 7 controles fuera a 768 px, el último control sin poder pulsarse
  en su centro hasta 1315 px con la cuenta de administración, los 48 px que tapa la barra del panel y las opciones
  del menú de idiomas que no se alcanzan; y, con un estilo de vidrio, los 16 px que pierde la barra y el icono de tema
  montado sobre su borde (portada anónima, claro: 992–996 px; listado principal: 1207–1222 en claro y 1200–1214 en oscuro).
- Vigilante: si ninguna llamada al navegador avanza en `--colgado` segundos (90), corta con código 4 y nombra en
  `sin_medir` la página, el ancho y el alto que se quedaron colgados.
- Lo que no mide: el contraste (`contraste.py`) y el foco (`sondas.py`). Solo pulsa disparadores de menú y corta
  toda petición que no sea GET o HEAD.

**Sondas funcionales:**

```
python herramientas/sondas.py salida.json --adaptador <a.py> [--sondas dialogos,teclado,activar,fallas]
       [--paralelo 3] [--todas] [--tope-pagina 240] [--tope 2700] [--sin-capturas] [patrón ...]
```

Escribe `salida.json`, `salida.md` y, con diálogos, una captura de cada diálogo abierto en `salida_capturas/`. Corta
toda petición que no sea GET ni HEAD, las navegaciones, las ventanas nuevas, las descargas y las rutas de salir. Los
GET llegan al servidor y pueden escribir (contadores de vistas): solo con datos de prueba, nunca contra producción.
No pasa de 3 navegadores (`--paralelo`): si se pide más, usa 3.

Primero abre cada página sin tocar nada (reconocimiento) y decide, siempre igual, dónde se prueba cada cosa: sin
`--todas`, un diálogo, control o disparador repetido se prueba en la **primera página del adaptador** que lo tiene,
con cualquier `--paralelo`; con `--todas`, en cada página. Un control de la sonda de fallas que en esa página no
pide nada se prueba después en las siguientes del adaptador que lo tienen (hasta 3), también siempre igual. Lo que no
se puede pulsar o no reaparece al reabrir la página sale como «no evaluado», con el motivo; nunca desaparece.
**Cuántos controles quedan «no evaluado» o «sin probar» varía de una pasada a otra** (en la prueba, 3 o 4 en el
mismo sitio; con `--todas`, 2 más en una página estática): no compares esa cifra entre dos pasadas; mira qué controles
son.

Cada página tiene un tope (`--tope-pagina`, 240 s) y el conjunto otro (`--tope`, 2700 s): lo que no da tiempo sale como
«no evaluado» y la salida lista las páginas sin medir. Si una página cuelga el navegador (un bucle en su JavaScript),
a los 240 + 30 s se cierra ese navegador, la página sale «colgada» y se sigue con las demás.

- **diálogos:** encuentra los disparadores declarados (`data-bs-toggle=modal`…), los botones de peligro y los
  controles con manejador de clic: `onclick`, `@click`/`x-on:click` de Alpine, jQuery (directo o delegado) y
  `addEventListener` (leído por CDP). Si el manejador no nombra un modal y la página tiene diálogos cerrados en el
  DOM, prueba también hasta 8 «posibles». Un disparador deshabilitado (acción masiva) se prueba tras marcar una
  casilla. En cada diálogo comprueba:
  - que tiene rol y nombre accesible;
  - que el foco entra (tras esperar a que acabe de abrirse: `shown.bs.modal` o el fin de la transición);
  - que Tab no se escapa;
  - que Escape lo cierra;
  - que el foco **vuelve al disparador**, y, si el disparador ya no está, que no se pierde en `<body>`.

  Un diálogo abierto al cargar (por el `#` de la URL) se prueba sin disparador y después se cierra para probar lo
  de detrás. Un disparador que navega se apunta y no es un fallo. «Envía sin pedir confirmación» solo sale con un
  POST, PUT, PATCH o DELETE de un botón de peligro, nunca con lo que la página pide sola (sondeo).
- **teclado:**
  - recorre la página con Tab;
  - señala lo que no tiene foco visible, el foco en un elemento invisible, el tabindex positivo y el foco atrapado;
  - señala los controles a los que no se llega. Un miembro de un grupo con tabindex rotatorio (pestañas de
    Bootstrap, menús, radios) se prueba con las flechas antes de darlo por inalcanzable. Infórmalos por firma.

  Un «sin foco visible» que no se vea en captura queda pendiente, no es hallazgo. La sonda mira que el indicador
  exista, no su contraste: un filete de 1,33:1 cuenta como foco visible. Compruébalo en captura (`capturar.py
  --enfocar`) antes de afirmar un anillo.
- **activar:** a los controles hechos a mano (div, span o li con manejador o con rol de control) y a los que tienen
  `tabindex=-1` les pulsa Intro y Espacio y compara con el clic. «El clic hace algo y el teclado no» es un fallo
  (WCAG 2.1.1); si el control desaparece al activarlo y el foco cae en `<body>`, también (WCAG 2.4.3). Una fila o
  tarjeta clicable que no recibe el foco pero lleva dentro un enlace, un botón o una casilla se da por buena si ese
  control hace con el teclado lo que la fila con el clic («se activa con el control de dentro»). Si ningún control de
  dentro hace con el teclado lo que hace el clic (la fila navega y la casilla solo se marca), es un **fallo** de WCAG
  2.1.1, no un aviso. Los clics delegados en `document` se encuentran leyendo los `closest('…')` de su oyente. Los
  editores (CodeMirror, `contenteditable`) no se prueban. «Se activa con el control de dentro» compara la clase de
  efecto (navega, abre, envía, cambia), no el efecto exacto: la prueba lleva los dos efectos para que alguien los mire.
- **fallas:** hace fallar con 500 y con la red caída los fetch y XHR de la carga y de hasta 4 controles principales.
  Las peticiones «de fondo» (en el 30 % de las páginas o más, o las del adaptador en `PETICIONES_DE_FONDO`) se
  prueban una vez, no en cada página. Cada prueba sale como «dice el error», «se queda cargando» o «en silencio». «En
  silencio» es R8. No pulsa los que dicen «Enviar», «Publicar», «Ejecutar» o «Lanzar»: la guardia corta lo que no es
  GET ni HEAD, pero no ve WebSocket, ventanas nuevas ni service workers, y un botón así puede escribir por ahí (un GET
  que escriba también llegaría). Tampoco pulsa los de peligro, salir o cancelar, ni el submit
  de un formulario. No pulsa los controles de dentro de un diálogo: el envío de un diálogo se prueba en otra página
  que tenga el mismo componente fuera, o a mano.

En una aplicación Flask con Bootstrap, las 85 páginas con las cuatro sondas tardan unos 9 min; en un proyecto Django
de prueba, 23 páginas, unos 5 min.

**Estados de datos (`estados.py`):** las piezas que dependen de los datos (insignias, avisos, listas) se prueban con
0 elementos y con N, no solo con los datos sembrados:

```
python herramientas/estados.py estados.json --adaptador <a.py> [--api "*/api/*"] [--muchos 120] [patrón ...]
```

- Abre cada página tal cual y con las respuestas de la API vaciadas (`page.route`: listas a `[]`, contadores y
  cabeceras de recuento a 0); con `--muchos K`, también llenas. Usa además los `ESTADOS` del adaptador de esa página.
  `API_DATOS` en el adaptador (patrones glob) limita qué respuestas se tocan.
- Mide cada estado en los anchos de corte y señala:
  - un `x-show` o `v-show` en falso (o un `hidden`) que **sigue a la vista** porque una clase con `!important` manda
    más, con la regla y la media query que lo sacan;
  - una insignia con «0» a la vista;
  - una lista que se queda vacía sin ningún aviso alrededor (R5).
- Lo que pinta el servidor no se vacía desde el navegador: esas listas e insignias salen como «no evaluables», nunca
  como bien, y la herramienta sale con 3 aunque haya hallazgos. Si en una página no se pudo vaciar nada (ni hay
  `ESTADOS`), dice «NO EVALUABLE» en vez de «sin hallazgos». Para ellas hace falta un `ESTADO` del adaptador o una
  base vacía.
- Vigilante: si nada avanza en `--colgado` segundos (90), corta con código 4 y nombra la página, el estado, el ancho
  y el alto. Con dos navegadores, el estado que el otro hilo tenía a medias sale con el mismo rótulo, aunque no se
  colgara.
- En una aplicación Flask con Alpine encontró la insignia «0» de avisos entre 1200 y 1399 px (`x-show` frente a
  `d-xl-inline`), que nadie vio porque todas las pruebas se hicieron con 7 avisos.
- Tras cada commit que toque una pieza con datos, repítelo: una prueba con 0 avisos de antes del commit no vale.

Un patrón es el nombre exacto de una página; con `*` al final, todas las que empiezan así. La salida lleva la
fecha, la lista de páginas, el recuento por página (`por_pagina`) y lo que el adaptador exceptuó.

Qué mide con veredicto: C1, C2, C7, T4, T5, T6, B1, B2, B3, F1, F3, F4, F5, F14, F15 y el desborde horizontal.

Qué da solo como recuento, y cuándo es un hallazgo:

- **T1** tamaños de letra distintos: más de 8 en el conjunto es un hallazgo; cualquier medio píxel, también.
- **E2** espacios fuera de la escala de 4: hallazgo si pasan del 10 % de los medidos. Los de 1 a 3 px no cuentan.
- **E6** radios distintos: más de 4 (sin contar píldoras y círculos).

Identificadores del medidor que no tienen fila propia en las reglas:

| Identificador | Regla | Prioridad |
|---|---|---|
| `T1b_letra_menor_11` | T1: texto por debajo de 11 px | recomendada |
| `F1b_etiqueta_no_visible` | F1: tiene nombre accesible pero no etiqueta a la vista (aria-label, title o una etiqueta escondida con visually-hidden/sr-only) | recomendada |
| `B10b_clic_delegado` | aviso a confirmar (B10): cursor de mano con un oyente delegado probable | no es hallazgo; si el teclado no llega, B10 crítica |
| `B10c_clic_con_control_dentro` | aviso a confirmar (B10): se pulsa entero y tiene un control enfocable dentro | no es hallazgo; si el control no hace lo mismo, B10 crítica |
| `R9 x-show/v-show sobre clase display !important` (`codigo.py`) | R9 | recomendada |
| `B2b_boton_sin_nombre` | B2: botón o enlace sin texto ni nombre accesible (WCAG 4.1.2) | crítica |
| `P1_desborde_horizontal` | La página se desplaza de lado | crítica; a 390 px, lo que diga el adaptador |

`B3@movil` se informa solo si el adaptador dice que el proyecto se usa en móvil.

El medidor se equivoca en casos conocidos; descártalos antes de informar:

- texto de SVG (gráficos): no se mide, porque pinta con `fill` (lo cuenta aparte); se mira en captura;
- texto con opacidad a propósito (una serie apagada en una leyenda): la cifra es real, pero puede ser una decisión;
  míralo antes de llamarlo defecto;
- fragmentos de página pintados sin su hoja de estilo: dan colores y tipografías que no son reales;
- un botón «Enviar» en un chat o un «Buscar» junto a un campo son descriptivos en su contexto;
- B3 ya aplica las excepciones de WCAG 2.5.8: un objetivo pequeño cumple si un círculo de 24 px centrado en él no
  toca otro objetivo ni el círculo de otro objetivo pequeño (separación), y están exentos los enlaces dentro de una
  frase y las casillas con su etiqueta. La salida cuenta cuántos salvó la separación;
- B1 da por defecto un botón por fila de una lista (no lo es). Sin `SELECTORES["principal"]`, la heurística del
  acento cuenta también los chips activos rellenos del acento, que sí compiten con el botón, pero míralos;
- C7 sobre el color de superficie del sistema de diseño es una decisión de ese sistema: un solo hallazgo sobre
  la variable, o un conflicto si está documentada;
- una regla con la misma cifra en claro y en oscuro, o miles de casos en pocas páginas, suele venir de páginas
  pintadas sin su hoja: compruébalo antes de informar;
- los avisos B10b y B10c no son hallazgos: no los pases al corrector sin probarlos con Tab e Intro;
- un `<a>` de solo icono sin `href` con clic da a la vez B10 y B2b: un solo arreglo (un `<button>` con `aria-label`)
  quita los dos.

Lo que la salida da «sin medir» sobre vidrio o imagen no está comprobado. Si es una parte apreciable del texto,
amplía esas zonas en captura y di qué has mirado.

### 3. Mirar

Las reglas de juicio no las mide nadie: se miran. Elige las pantallas que más se usan (el adaptador las nombra; si
no, la de inicio, un listado, un detalle, un formulario y un diálogo) y captúralas con
`herramientas/capturar.py` en los temas del adaptador y en móvil. Opciones:
- `--entera`, en pantallas largas (cuadros de mando); si no, te dejarás fuera lo que queda bajo el primer
  pantallazo;
- `--esperar <ms>` y `--listo <selector>`, si hay animaciones de entrada o gráficos que tardan;
- `--reloj <fecha ISO>`, para que horas y fechas relativas no cambien;
- `--altos 900,600` (o `auto`, con los cortes de alto de las hojas), para ver también la ventana baja (deja
  `…__alto600.png`);
- `--abrir modales,menus,avisos`, para capturar cada pieza abierta con el velo oscuro detrás (`…__modal-<id>.png`) y
  sola (`…__pieza.png`). Si el proyecto abre los modales desde su JS empaquetado, se abren «a mano» con el velo de su
  hoja, y la salida lo dice. Un modal abierto así sale sin lo que su JS rellene al abrirlo;
- `--enfocar N` (Tab N veces, también dentro de cada modal abierto) o `--enfocar-sel <selector>`, para ver el anillo
  de foco: deja un recorte por control (`…__foco-<k>.png`) y `_foco.json` con su `outline`, su sombra y si
  `:focus-visible` lo marca.

Los errores de formulario siguen comprobándose en el código. Mira cada captura con estas preguntas, en este orden:

1. ¿Qué es lo primero que se ve? ¿Es lo más importante de la pantalla? (T3, D1, B1, C6)
2. ¿Se distinguen los grupos sin leer? ¿El hueco entre grupos es mayor que dentro? (E1, E3, E4, E10)
3. ¿Se sabe qué se puede pulsar y qué está activo o seleccionado? (B4, B5, N2)
4. ¿Un mismo color significa siempre lo mismo? ¿Algún estado depende solo del color? (C3, C4, C5)
5. ¿Las cifras tienen con qué compararse y están redondeadas? ¿Los gráficos se leen sin ir a la leyenda? (D2, D3, D4)
6. ¿Los textos hablan como una persona y los botones dicen lo que va a pasar? (X1, B2, B8)
7. ¿Qué pasa cuando no hay datos, cuando carga y cuando falla? (R5, R6, R7, R2, F2, F13)

Para el punto 7 busca en el código los estados, no solo en la captura: una pantalla sin estado vacío no lo enseña.

### 4. Comprobar en el código lo que no se ve

Lanza `herramientas/codigo.py --raiz <carpeta del frontend> --salida codigo.json`. Hace las búsquedas de abajo siempre
igual, en UTF-8, con fichero y línea, para que dos revisiones den las mismas cifras. No uses `grep` en Git Bash para
glifos o acentos: da coincidencias falsas. Lo que la herramienta cuenta:

- **Qué lee:** por defecto plantillas `**/*.{html,htm,jinja,jinja2,j2,njk,vue,svelte}`, hojas
  `**/*.{css,scss,sass,less}` y JS `**/*.{js,mjs,cjs,ts,jsx,tsx}`. Los patrones entienden llaves y `;`. Cada fichero se
  lee una vez aunque case con dos patrones. Un patrón que no encuentra nada se avisa.
- **C11:** cuenta `:hover`, `:focus-visible`, `:active` y `:disabled`, y mira a qué selectores se aplican. Solo en
  CSS: hojas, bloques `<style>` y atributos `style="…"`. Un `:disabled="…"` de Alpine o Vue no es una pseudoclase.
  Falta si los enlaces con forma de botón, los chips o las pestañas no tienen foco propio.
- **R3:** busca `transition` y `animation` con duración mayor de 300 ms y cuenta los bloques
  `prefers-reduced-motion`.
- **N1:** cuenta los `<svg` de icono y, aparte, los glifos usados como icono en botones y enlaces
  (`✔ ✖ ✕ ↗ ▸ ●` y similares). Dos sistemas a la vez es un hallazgo.
- **B8 y C4:** localiza los botones que borran, rechazan o descartan y comprueba que piden confirmación con el
  verbo de la acción y que usan la clase de peligro.
- **T1, E2, E6:** cuenta las declaraciones `font-size`, `padding`, `margin`, `gap` y `border-radius` escritas
  con un valor a mano frente a las que usan una variable del sistema de diseño.
- **N7:** cuenta los destinos de cada nivel de navegación (barra, pestañas).
- **Idioma:** busca textos en otro idioma que el de la interfaz (`--idioma`, o el `lang` de `<html>` más frecuente):
  en las plantillas y en el JS (cadenas enteras y lo que se asigna a `textContent`, `innerText`, `innerHTML`, `title`,
  `placeholder`). Entiende es y en; con otro idioma, o sin saberlo, no comprueba, lo dice y sale con código 3. Solo
  ve un elemento cuyo texto entero es una palabra de su lista: no es una comprobación completa del idioma.
- **R8:** errores que se callan (`catch` vacío o que solo escribe en la consola): la pantalla se queda en
  «Cargando…».
- **R9:** `x-show`/`v-show` sobre un elemento con una clase de visualización con `!important` (`d-*` de Bootstrap,
  `!block` de Tailwind o las del propio CSS): el elemento se ve cuando debería ocultarse (la insignia «0» de avisos).
- **B10:** `onclick` en elementos que no son controles (div, span, li, tr, td, img) sin `role` ni `tabindex`, también
  en pantallas que no se midieron. El medidor ve además `@click`, `addEventListener` y jQuery en las que mide.

Antes de dar una cifra por buena, muestrea unos 10 casos de las reglas con muchos casos (`--detalle`) y descarta los
falsos positivos.

### 5. Informar

Un hallazgo es un defecto con su causa, no una fila del medidor. Agrupa por causa y ordena por prioridad y por
número de pantallas afectadas.

- **Las cifras las da `herramientas/resumen.py`, no tu recuento:**
  - saca la tabla de reglas por ámbito (operador, maquetas, fuera del sistema) con casos, pantallas, firmas y no
    evaluables;
  - copia de ahí cada cifra del informe y cita la tabla;
  - en una prueba, el verificador corrigió siete cifras contadas a mano (40 por 49, 116 por 114, 14 por 13…) y
    unos totales «del operador» inflados con las maquetas del manual (99 de 408 en F1).
- **Una cifra atribuida a una causa se prueba** con la medida contrafactual (`auditar.py --contrafactual "<css>"`):
  - di cuántos casos desaparecen de verdad al quitar la causa;
  - si un mismo texto falla también sin ella, es otro hallazgo;
  - en la prueba, «la opacidad provoca 94» eran 38: «Sin biografía» fallaba en todas las tarjetas, con opacidad o sin ella.
- **Un desglose suma lo mismo que el total que desglosa.** Si sale de otra medición, dilo.
- **Antes y después: un «arreglado» es lo que `resumen.py --comparar` deja en esa columna**, no lo que baja:
  - lo que deja de evaluarse (vidrio, imagen, degradado), cambia de zona o de regla, se renombra, pasa a exento o
    esconde la etiqueta no es un arreglo; cada cosa tiene su columna;
  - en la prueba, 36 de 37 «arreglos» sobre un vidrio eran ceguera de C7, y en otra 230 de 1 163 eran cambios de
    zona, firmas renombradas o exentos;
  - para un hallazgo concreto, `--desglose` da el reparto por página y firma.
- **Diálogos, teclado y errores de red se prueban, no se suponen:** `herramientas/sondas.py` (diálogos, teclado,
  activación con Intro y Espacio, peticiones que fallan). Lo que no sondees va a «Lo no evaluado».
- **Una barra fija se mide con `barra.py`, y las piezas con datos con `estados.py`.** Un «la barra cabe» o un «la
  insignia se oculta» sin esas salidas va a «Lo no evaluado».
- **Cita la versión de las herramientas** con que mediste: `../verificador/herramientas/versiones.py --salida
  <resultados>/versiones.json` al empezar, y su ruta en el informe. Así el verificador ve si una prueba es anterior
  al código que se entrega (pasó en cuatro de seis entregas de una tanda de mejoras).

Formato de cada hallazgo:

```
[C2 · crítica] Botón principal ilegible en modo oscuro
  Qué: texto #ffffff sobre #4493f8, 3,1:1 (mínimo 4,5:1).
  Dónde: .btn-primary — 213 casos en 137 pantallas. src/styles/buttons.css:152
  Prueba: medición (salida.json) · captura buscar__oscuro.png
  Arreglo propuesto: tinta oscura sobre el acento en oscuro (una variable).
```

Si la revisión tiene un alcance acotado (unas pantallas), ordena por lo que pasa en ese alcance y da además la
cifra global de la medición completa, si existe. Una observación que matiza un hallazgo va en una línea `Nota:`
dentro del mismo bloque.

Cierra el informe con cuatro listas cortas:

- **Conflictos para decidir**: reglas que chocan con una excepción o con una decisión documentada del proyecto.

- **Lo que cumple**, para que no se rompa al tocar otra cosa.
- **Lo no evaluado** y por qué (pantallas que no se pudieron pintar, reglas de juicio no miradas).
- **Excepciones aplicadas** del adaptador.

Las opcionales solo se informan si piden una revisión a fondo.

## Normas de conducta

- No arregles nada por tu cuenta. Aplicar los hallazgos es trabajo del agente `corrector-ux`, con su skill. Si no
  existe en el sistema y te lo piden a ti, carga la skill `corrector-ux` y sigue su procedimiento.
- Todo hallazgo lleva prueba: una cifra del medidor, una captura o un fichero con su línea. Sin prueba no es un
  hallazgo.
- No informes como defecto lo que el adaptador declara excepción; menciónalo en «excepciones aplicadas».
- Distingue lo medido de lo juzgado. En un hallazgo de juicio, di qué captura y qué elemento.
- Una regla que choca con una decisión de diseño documentada del proyecto se informa como conflicto para que
  decida una persona, no como defecto.
- Las capturas y mediciones se quedan en la máquina: no las subas a ningún servicio.
- Antes de usar una medición que no has hecho tú, mira su `fecha` y su `lista_paginas`: di de cuándo es y de qué
  árbol sale, o vuelve a medir.
- **«No medido» o «no evaluable» nunca cuenta como «cumple» ni como «sin hallazgos».** Va a «Lo no evaluado», con su
  motivo y su número.
- **Una bajada de casos se justifica caso por caso** contra la medición anterior (`resumen.py --comparar
  --desglose`), no solo con la cifra: qué casos se fueron y por qué cada uno es un falso positivo o un arreglo. En
  una tanda de mejoras, dos «limpiezas» de falsos positivos escondieron fallos reales.

## Códigos de salida

Todas las herramientas de las skills (revisor-ux, estilista, verificador y preparador) siguen la misma convención.
Míralo antes de leer la salida, y en un guion, antes de seguir:

| Código | Qué quiere decir |
|---|---|
| 0 | Se midió todo lo que se debía medir y no hay hallazgos. |
| 1 | Hay hallazgos o regresiones (casos, fallos, cambios). No es un error de la herramienta. |
| 2 | Uso incorrecto: un argumento, un fichero o una carpeta que no existe, o una skill o un módulo que falta. |
| 3 | Algo quedó sin medir: páginas fallidas, un tope vencido, algo no evaluable que se debía evaluar. **Manda sobre el 1**: un resultado incompleto no se da por bueno, aunque traiga hallazgos. |
| 4 | Algo se colgó o falló sin terminar, o el servidor no estaba listo (no arranca, no llega a «listo», la sesión no entra). |

- Lo que una regla no puede juzgar por naturaleza (texto de SVG o de un lienzo, diálogos cerrados, fondos de imagen)
  no cambia el código: se lista aparte y nunca es «cumple». Lo que se debía medir y no se midió (por tiempo, por un
  fallo o porque quedó fuera) da 3.
- Las de inventario o recuento (`codigo.py`, `anchos.py`, `capturar.py`, el `comparar.py` de esta skill) no juzgan:
  nunca salen con 1.
- El `--help` de cada herramienta que se lanza sola dice lo que significa cada código en ella.

## Ampliar las reglas

Las reglas salen de consejos de divulgación contrastados con normas (WCAG, heurísticas de Nielsen, leyes de UX).
Para añadir una fuente: se extraen sus consejos, se quitan los repetidos y los que solo son moda o persuasión, y
lo que queda entra en `referencias/reglas.md` con identificador, prioridad, forma de comprobarse y ancla. Una
regla que no se puede comprobar de ninguna de las tres formas no entra.
