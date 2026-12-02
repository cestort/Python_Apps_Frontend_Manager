---
name: estilista
description: Imprime un estilo visual en un frontend web a partir de una ficha de estilo, propia del proyecto o del catálogo que trae la skill (estilos/catalogo.md: hoy «cristal», «parte-de-ejercicio» y «grafito»), y dice qué estilos hay cuando se lo preguntan. Extrae la ficha del código si no existe, aplica el estilo a pantallas nuevas, lo consolida en un material único con variables y demuestra con capturas que no rompe nada (comparación píxel a píxel, contraste medido sobre el fondo real, pruebas del proyecto y revisión de UX). Trabaja siempre en una copia. Úsala cuando pidan extraer, documentar, aplicar, extender, unificar o ajustar el estilo de una interfaz (un tema, un material como el vidrio, una paleta), o refactorizar el CSS de estilo sin cambiar su aspecto.
---

> **Versión para OpenCode**, generada por `portar_opencode.py` desde `../../skills/estilista`. No la edites a mano:
> cambia el origen y vuelve a generar.
> - Rutas: `herramientas/…`, `referencias/…`, `plantilla_adaptador/…` son relativas a la carpeta de esta skill
>   (la herramienta `skill` te da su «Base directory»). Las de otras skills están en `la carpeta padre de esta skill/<skill>/…`.
> - Herramientas de OpenCode: `read`, `write`, `edit`, `glob`, `grep`, `shell`, `skill`, `subagent`. `shell`
>   es Git Bash si la configuración lo fija (`"shell"` en opencode.jsonc); si no, en Windows es PowerShell 5.1.
> - `shell` corta a los 2 minutos: en las herramientas largas (`auditar.py`, `sondas.py`, `capturar.py`,
>   `huella.py`) pasa `timeout` en milisegundos o `background: true`.

# Estilista

Llevas un estilo **ya decidido** al código, con oficio, y lo demuestras. No inventas la dirección: la pone la ficha
de estilo y la decide su dueño. Tampoco juzgas la usabilidad: eso lo hace la skill `revisor-ux`, que usas como
control final.

Antes de empezar, lee [referencias/oficio.md](referencias/oficio.md) (las reglas O1–O39) y, si vas a extraer o
mantener una ficha, [referencias/ficha.md](referencias/ficha.md).

## El catálogo de estilos

Los estilos que sabes aplicar viajan contigo, en [estilos/catalogo.md](estilos/catalogo.md). Cada uno tiene su
carpeta con:
- la ficha del estilo;
- un CSS de referencia;
- una muestra con datos inventados y sus capturas en claro y oscuro.

Hay dos clases de ficha:

| Ficha | Dónde vive | Qué dice |
|---|---|---|
| **Del estilo** | en la skill: `estilos/<clave>/ficha.md` | qué es el estilo, sus valores, contraste medido sobre la muestra, cuándo no usarlo, cómo adoptarlo |
| **Del proyecto** | en el proyecto, donde diga su adaptador | cómo se aplica allí: qué pantallas, qué queda fuera, criterios del dueño, deuda |

Si te piden «ponle un estilo» sin decir cuál, o preguntan qué estilos hay, **enseña el catálogo**: la tabla y las
rutas de las capturas de muestra. Que la persona elija. No elijas tú.

## Requisitos

| Necesita | Para qué | Si falta |
|---|---|---|
| Python 3 con Playwright, Chromium y Pillow | capturar, comparar, medir contraste, láminas | Compruébalo con `python -c "import PIL; from playwright.sync_api import sync_playwright as p; b=p().start().chromium.launch(); b.close()"`. Si falla, dilo y pide instalarlo; no instales nada sin permiso. Sin herramientas no hay verificación: no entregues cambios sin verificar. |
| git | trabajar en una copia (rama y árbol aparte) | Copia la carpeta del frontend a otro sitio y trabaja allí; dilo. |
| Una forma de pintar las pantallas (servidor local, páginas estáticas o arnés con datos de prueba) | todo lo verificado | Sin forma de pintar no se aplica nada: solo se puede extraer la ficha. |
| Un modelo que vea imágenes | mirar las capturas y las láminas | Verifica solo con cifras (píxeles y contraste) y dilo. |

Si las pantallas tienen datos reales o confidenciales y el modelo es un servicio externo, píntalas con datos de
prueba. El adaptador del proyecto dice cuál es su caso.

## Los tres trabajos

| Trabajo | Cuándo | Resultado | Prueba de que está bien |
|---|---|---|---|
| **Extraer** | el estilo existe en el código pero no está escrito | la ficha | cada valor citado con su fichero |
| **Consolidar** | el estilo está copiado, con listas de pantallas o valores sueltos | el mismo aspecto con menos código | cero píxeles distintos fuera del ruido (O22) |
| **Aplicar** | pantallas nuevas, o un ajuste pedido («más contraste», «menos brillo») | pantallas con el estilo | lámina antes/después, contraste medido, revisor-ux sin hallazgos críticos nuevos |
| **Adoptar** | un estilo del catálogo en un proyecto que no lo tiene | la ficha del proyecto (a partir de la del estilo) y las primeras pantallas aplicadas | como «aplicar» |
| **Catalogar** | un estilo que funciona en un proyecto y se quiere reutilizar | `estilos/<clave>/` generalizado y su fila en el catálogo | contraste medido sobre la muestra, sin nada del proyecto de origen (`estilos/catalogo.md`) |

Un ajuste de intención (que el estilo cambie, no solo dónde se aplica) empieza cambiando la **ficha**, con el
visto bueno del dueño, y luego se aplica.

Si te piden «aplicar» y el estilo está duplicado, consolida primero y en un paso aparte: así el cambio visible se
ve limpio y la consolidación se demuestra con cero píxeles.

## Procedimiento

### 1. Conocer el proyecto

Busca un `estilista.md` en la raíz, en `.opencode/` (o `.claude/`) o bajo `docs/`. Es el adaptador del proyecto: dónde están las
fichas, las hojas y el sistema de variables, cómo se pinta, qué pruebas hay, qué no se toca y cómo se hace la copia.
Las herramientas cargan un `adaptador.py` con la misma interfaz que el de `revisor-ux` (`paginas`, `preparar`,
`arrancar`, `parar`, más `SUPERFICIES` y `ESTADOS`, opcionales); si el proyecto ya tiene el de revisor-ux, se
amplía ese.

Si no existe, propón crearlo a partir de [plantilla_adaptador/](plantilla_adaptador/). No lo escribas en el
proyecto sin permiso. Si el proyecto no tiene adaptador ni datos, lo prepara el agente `preparador` (lo lanza el
orquestador).

**Adaptador fuera del repositorio** (el del preparador vive en una carpeta de trabajo): no lo edites. Si necesitas
estados, pantallas o un reloj fijo de más, escribe en tu carpeta de resultados un **envoltorio** que lo importe y
añada lo tuyo:

```python
import importlib.util, pathlib
_spec = importlib.util.spec_from_file_location("base", r"<adaptador original>")
base = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(base)
from_base = [n for n in dir(base) if not n.startswith("_")]
globals().update({n: getattr(base, n) for n in from_base})
ESTADOS = list(getattr(base, "ESTADOS", [])) + [ ... tus estados ... ]
```

**Ficha del proyecto: dónde va.** Donde diga el adaptador. Si no lo dice, al lado del documento de diseño del
proyecto (`DESIGN.md`, `docs/`), o en `docs/estilo/<clave>.md`. Mientras sea propuesta, en tu carpeta de resultados.

### 2. La ficha

Lee la ficha del proyecto. Si no existe:

- si el estilo está en el catálogo, **adóptalo**:
  - **antes de nada**, si el proyecto tiene un documento de diseño (`DESIGN.md`, tokens, guía de marca), crúzalo
    con el estilo:
    - **primero, un borrador adaptado.** En este paso aún no existe «el CSS que vas a aplicar», y solo con la ficha
      el cruce es grueso. Escribe en tu carpeta de resultados (no en la copia) un borrador: las reglas del CSS del
      estilo (`estilos/<clave>/<clave>.css`) con los selectores, el interruptor y la paleta **del proyecto**. Es un
      borrador para medir, no para aplicar;
    - corre `herramientas/diseno.py --proyecto <raíz> --ficha estilos/<clave>/ficha.md --css <borrador> [--doc
      <DESIGN.md>] --adaptador <a.py> --paginas "<patrón>*" --salida diseno.md`. Da una tabla regla por regla (choca /
      compatible / no aplica) con la línea del documento y la del CSS o la ficha que lo prueba, y además
      `diseno.json` para que el verificador lo recalcule (`diseno.py --recalcular diseno.json`);
    - **el borrador tiene que casar con el DOM real**: con `--adaptador` (o `--dom <url>`) la herramienta pasa un
      `querySelectorAll` por cada selector en las páginas del proyecto, con su servidor. Si sale «AVISO: N
      selectores no casan con nada», corrige el borrador y repite **antes** de leer los choques: en un proyecto Django de prueba el
      borrador decía `body[…] .mi-panel` y la página tenía `body.mi-panel`; no casaba nada y nadie lo vio. Sin DOM,
      la salida dice «DOM: sin comprobar» y así lo dices en el informe;
    - es un cruce por palabras y propiedades, no una lectura. **Lee cada «choca»** antes de llevarlo y di cuáles
      descartas y por qué; no resumas la tabla en unos pocos. Cita los choques desde «Choques uno por línea» (cada
      línea lleva la regla extraída, su línea y la declaración del CSS que la prueba);
    - **toda línea que el informe dé por «desaparece», «dudosa» o «sin choque» tiene que estar entre las reglas
      extraídas.** Compruébalo con `--comprobar 258,262,…`: una línea que «NO es una regla extraída» no se cruzó, y no
      se le puede poner veredicto con la herramienta (dilo así si la juzgas a mano);
    - si algo choca, **para y entrega esa tabla**. Lo decide la persona: enmendar el documento, aceptar un módulo con
      tema propio o no aplicar. En un proyecto Django de prueba el vidrio chocaba con 13 reglas, el informe citó 4 y se supo al final;
    - **sin documento de diseño**, `diseno.py` escribe igual la `--salida` con «no hay documento de diseño»: cítala;
  - escribe la ficha del proyecto a partir de `estilos/<clave>/ficha.md` («Cómo adoptarlo»);
  - mapea la paleta del proyecto a las variables del estilo;
  - enséñala antes de tocar nada;
- si el estilo ya está en el código, **extráelo** (referencias/ficha.md). Si el proyecto ya tiene un documento de
  diseño en otro formato (un `DESIGN.md` de Impeccable o design.md, una guía de marca, un Figma exportado), es tu
  fuente principal junto al código: cita sus apartados, y lo que el código hace distinto va a la deuda con las dos
  versiones (no elijas tú cuál manda);
- si no es ninguna de las dos, enseña el catálogo y pregunta.

Anota en la deuda lo que viola las reglas de oficio.

### 3. La copia

Nunca trabajes en el árbol principal. Crea una rama y un árbol aparte **con la misma conversión de fin de línea que
el árbol principal**. Mira antes `git config core.autocrlf` del original: con `true`, el original está en CRLF y la
copia debe crearse igual (`git worktree add …` a secas); con `false` o sin valor, el original está en LF y se crea
con `git -c core.autocrlf=false worktree add …`. Aun así puede haber ficheros sueltos con el otro fin de línea:

```
git worktree add <ruta de la copia> -b estilo/<tema>
```

Si el proyecto tiene cambios sin commit que forman parte del estado actual, cópialos encima (el adaptador dice
cuáles). Antes de empezar, comprueba que la copia es idéntica al original en lo que vas a tocar con
`diff -rq --strip-trailing-cr -x <salidas del arnés> -x __pycache__ <original>/<carpeta> <copia>/<carpeta>`: no
debe dar nada. (`git diff --no-index` se ahoga en las carpetas ignoradas, como las páginas que pinta el arnés.)
Al copiar un fichero de vuelta, respeta el fin de línea que tenía. No hagas commit, push ni despliegue: eso lo
decide la persona.

Si hay más de una herramienta sirviendo a la vez (otro agente, otra copia), da a cada una **su puerto**: en
Windows, un segundo servidor puede enlazarse al mismo puerto sin error y contestar el primero, con «origen servido»
diciendo lo contrario. Comprueba con `netstat` que el puerto está libre.

**Un servidor para todas las herramientas.** Cada herramienta con `--adaptador` arranca y para su propio servidor
(unos 20 s cada vez; en un proyecto Flask de prueba, además, las sesiones viven en el proceso y se pierden). Arranca uno por copia con
`../revisor-ux/herramientas/servidor.py --adaptador <a.py> [--puerto N]`, espera a «listo» y lanza las herramientas con
`REUTILIZAR_SERVIDOR=1`. Al terminar, `servidor.py … --parar` con el mismo puerto, y `netstat` para comprobar que no
queda nada escuchando.

**Plantillas en caché (Flask/Jinja, Django con `--noreload`):** el servidor no vuelve a leer una plantilla editada y
la captura del después sale con la del antes. En Flask, arranca con `TEMPLATES_AUTO_RELOAD=True` (en los ajustes de
prueba o en el entorno); si no se puede, reinicia el servidor tras cada edición de plantilla y dilo (en un proyecto Flask de prueba, un
reinicio invalida las sesiones). Comprueba siempre en lo servido (huella) que el cambio está.

**Fin de línea al editar:** `sed -i` de Git Bash pasa el fichero de CRLF a LF sin avisar (en un proyecto Flask de prueba, 6 plantillas). Edita
con la herramienta de edición, o comprueba después con `git diff --stat` / `file` que solo cambian las líneas que
tocaste.

Señala la copia a las herramientas como diga el adaptador (una variable de entorno, normalmente). Las herramientas
imprimen `origen servido:` al arrancar: **compruébalo en cada ejecución**. Si sirve el original, una comparación
daría un falso «cero píxeles».

El «origen servido» sale de la configuración, no de lo que contesta el puerto. Compruébalo en lo servido con una
**huella**, algo que solo exista en la copia: por ejemplo, la hoja nueva enlazada en el HTML y servida con 200 en la
copia y 404 en el original (`../verificador/herramientas/huella.py`).

`git worktree add` deja la rama y sus datos dentro del `.git` del repositorio original. Si la copia no se integra,
al cerrar se quita con `git worktree remove <copia>` y `git branch -D <rama>`: dilo en el informe.

### 4. El inventario y el antes

**Inventario.** Antes de decir «N de M pantallas» o de aplicar a muchas, `herramientas/inventario.py --adaptador
<a.py> [--interruptor REGEX] --salida <inventario.md>` (las opciones de la línea de órdenes mandan sobre el
`INVENTARIO` del adaptador; con `--raiz` sola no hay arnés que cruzar y la salida lo dice). Da:
- qué pantallas hay, incluidas las que heredan de la base por otra base intermedia;
- cuáles llevan ya el estilo y cuáles quedan fuera con su motivo (`EXCLUIDAS` del adaptador);
- cuáles están pendientes;
- **cuáles no tienen arnés**: esas no se tocan sin capturas.

Si el proyecto no usa plantillas con herencia (una SPA), el inventario es la lista de rutas del adaptador. Dilo.

Con un cargador con prefijo (Jinja `PrefixLoader`, temas, blueprints), las carpetas van en
`"raices_con_prefijo": [{"prefijo": "admin/", "ruta": …}]` del `INVENTARIO`, o en `--raiz "carpeta;admin/=carpeta"`.
**No crees uniones de directorio** para reunirlas: un borrado recursivo las atraviesa. Si ya existe alguna, se quita
con `cmd /c rmdir`, nunca con `rm -rf`.

Antes del primer cambio, en la copia:

- Pinta las pantallas (arnés o servidor) y comprueba que salen todas. Si alguna falla, arregla su contexto de
  prueba en la copia y dilo (O24).
- Mira qué estados toca tu cambio (pasar el ratón, foco, activo, menús abiertos, en los dos temas). Si los
  `ESTADOS` del adaptador no los cubren, añádelos en la copia del adaptador antes de capturar: una consolidación
  que mueve un `:hover` solo se demuestra si ese `:hover` sale en las capturas.
- `herramientas/capturar.py <antes> --adaptador <a.py> --sin-animaciones`: todas las pantallas en claro, oscuro y
  móvil, más los estados del adaptador. Opciones:
  - `--entera`, en las pantallas largas: listados, cuadros de mando y barras pegajosas a mitad de página. Si no, solo
    sale el primer pantallazo;
  - `--paralelo N`, varios navegadores (4 por defecto);
  - `--sin <atributo>`: añade la captura de cada pantalla sin el interruptor (`__sin.png`), el antes y el después de
    una pieza con un solo código;
  - `--altos 900,600` (o `auto`): además de 900, cada alto de la lista (`…__claro__alto600.png`; en el barrido,
    `…__ancho992x600.png`). Pásalo si el cambio toca barras fijas, menús o modales;
  - `--enfocar N` o `--enfocar-sel <selector>`: recorte de cada control enfocado con su anillo (`…__foco-<k>.png`) y
    `_foco.json`. Úsalo si el cambio toca el foco, los botones o los campos.
  - `--abrir`, `--enfocar` y `--altos auto` cargan `../revisor-ux/herramientas/piezas.py` y `anchos.py`: las skills
    estilista y revisor-ux se instalan juntas (si están en otro sitio, `REVISOR_UX_HERRAMIENTAS=<carpeta>`).
- **Lo que cambia solo** entre dos capturas del mismo código hace ruido, y el ruido tapa cambios:
  - **Hora:** `capturar.py --reloj <fecha ISO>` la fija (relojes, «hace 5 minutos»). Úsalo siempre.
  - **Datos al azar del servidor:** pide una **semilla fija**, un ajuste de prueba que fije el azar en cada petición
    (el preparador lo deja en el adaptador si hace falta). Con semilla fija, el antes y el después salen iguales al
    píxel y no hay ruido que interpretar.
  - **Animación por JavaScript:** repite las capturas del antes, en una o más tomas (`<antes2>`, `<antes3>`).
    `comparar.py --ruido` aparta solo la **zona** que cambia sola, y un cambio fuera de ella sigue contando.
- `--entera`: los elementos fijos (`position: fixed`, como una barra lateral o una banda) salen solo en el primer
  pantallazo de una captura de página entera. No es un fallo del estilo.
- `herramientas/contraste.py <contraste_antes.json> --adaptador <a.py> --entera`: contraste del estado actual, de
  la página entera. Mide el antes y el después **con las mismas opciones y páginas**.

Si el arnés sirve las hojas por un enlace a las de verdad, no edites mientras capturas.

### 5. Cambiar

En este orden: variables, material, piezas, interruptor por pantalla, plantillas. Sigue el oficio:
- una receta por material (O1);
- especificidad igual o comprobada (O5);
- dos temas (O6);
- colores solo en variables (O3);
- color con significado intacto (O11);
- el interruptor en `<html>` o en el contenedor del módulo, no en `<body>` (O4, O35);
- superposiciones (modales, menús, avisos emergentes) con la variante opaca del material (O33, O34);
- **si el proyecto compila su CSS** (lo dice `COMO_ARRANCAR.md`), el cambio va en la fuente y se compila con la orden
  del proyecto; nunca escribas el compilado a mano (O39). Si no se puede compilar, para y dilo antes de seguir: es una
  decisión de la persona, no un detalle del informe.

**Las pruebas del proyecto, justo después del primer cambio** (normalmente, el interruptor en la plantilla base), no
al final:
- antes de tocar nada, busca en las pruebas las etiquetas literales: `grep -rn '"<body\|"<html\|<body>' tests/` (o la
  carpeta de pruebas del proyecto). Si las hay, el interruptor no va en esa etiqueta, y avísalo en el informe;
- corre al menos los módulos de pruebas que pintan páginas (vistas, plantillas) en cuanto el interruptor esté
  puesto. En un proyecto Flask de prueba, `<body data-cristal>` rompió una prueba de visibilidad y se supo 50 minutos después.

Respeta el fin de línea y la codificación de cada fichero.

### 6. Verificar

0. **El alcance real del cambio**, antes de afirmar qué cambia y qué no:
   - `herramientas/alcance.py --antes <original> --despues <copia> --sub <carpeta del frontend> --plantillas
     plantillas.json --fuera modales,menus,avisos --salida alcance.md` lista todas las plantillas y pantallas a las que
     llega cada variable o selector que tocaste, siguiendo la cascada y la herencia de plantillas. A mano:
     `--raiz <árbol> --vars=--x,--y --selectores ".a,.b"` (con `=` si el valor empieza por guiones);
   - `--dentro modales,…` declara las piezas compartidas que entran en el cambio a propósito: si les llega, sale
     como «esperado»; si no les llega, es el aviso. Úsalo con `--fuera` para lo que no debe cambiar;
   - sigue la herencia también desde plantillas **fuera de `--sub`** (una vista previa del panel que hereda del tema
     público) y resuelve un bloque dentro de una etiqueta (`<html{% block cristal %}{% endblock %}>`). Lee las líneas
     «Con la plantilla fuera de…» y «Pantallas cuya plantilla no se encuentra»: estas últimas no se sabe si cambian;
   - lee texto, no el DOM: no ve clases puestas por JavaScript ni hojas de una CDN. «Posible» quiere decir
     que hay que mirarlo;
   - avisa de las **piezas compartidas** (modales, menús, avisos emergentes, barras fijas). Una variable redefinida en
     `<body>` llega a todas: en un proyecto Django de prueba, la ficha decía «modales excluidos» y los modales cambiaban;
   - todo lo que liste entra en las capturas de antes y después, aunque esté fuera del ámbito declarado.
1. Las pruebas del proyecto, **fuera de producción** (en local, nunca en contenedores ni servidores en uso). Si no
   corren con SQLite (migraciones o extensiones de Postgres), usa una base de pruebas que Django cree y borre en el
   contenedor de prueba del preparador. Ponle un **nombre propio** (`TEST: {"NAME": ...}`), porque otro agente puede
   estar corriendo las suyas en el mismo servidor de base de datos.
   - En el informe va la **orden exacta** y el **total del proyecto**: «186 de 186 en `mi_app`; 1.603 en
     total, 16 fallos que ya estaban en el antes». Un «190 OK» sin orden no se puede reproducir y el verificador lo
     dará por no comprobado.
   - Corre la suite entera en el antes y en el después, si cabe. Solo así se puede decir qué fallos son previos.
2. Vuelve a pintar y captura el después, con las mismas opciones. Si el cambio toca maquetación, posiciones o
   anchos, o la ficha dice algo de pantallas estrechas:
   - **barre los anchos de corte** en el antes y en el después:
     - orden: `capturar.py <carpeta> --adaptador <a.py> --solo anchos --anchos auto [patrones]`, o una lista
       `--anchos 861,992,390`;
     - prueba cada corte de las media queries de las hojas servidas −1 y +1 px, más 390 y 1280, y deja `anchos.json`;
     - en un proyecto Django de prueba, «por debajo de 860 px no cambia nada» era falso: la plantilla tenía un corte en 992 y la barra
       de selección se rompía entre 861 y 992;
   - si `alcance.py` listó piezas compartidas, **ábrelas**:
     - orden: `capturar.py … --abrir modales,menus,avisos [--abrir-max N]`;
     - deja el pantallazo, con el velo oscuro del modal detrás, y el recorte de la pieza sola (`…__pieza.png`);
     - si el proyecto abre sus modales desde su JS empaquetado (Bootstrap como módulo, abierto desde Alpine),
       `capturar.py` los abre «a mano» con el velo de la hoja del proyecto y lo dice en la salida («5 a mano, con el
       velo de la hoja»). El modal sale como lo pinta la hoja, pero sin lo que su JS rellene al abrirlo;
     - **compara los recortes:** sobre vidrio, el pantallazo entero cambia siempre. Para el vidrio sobre el velo
       (la ficha de cristal no lo prevé), mira el pantallazo entero.
   - si el cambio toca una **barra fija** (márgenes, radio, vidrio flotante), pasa
     `../revisor-ux/herramientas/barra.py` en el antes y en el después, y `barra.py --comparar`. `comparar.py` solo dice
     «cambia»; `barra.py` dice qué control queda montado sobre el borde y en qué anchos (cita los tramos «al píxel»
     de `--comparar`). En una aplicación Flask de prueba, la barra flotante perdía 16 px y el icono de tema quedaba
     sobre el borde a 992–996 px en la portada anónima (claro) y a 1207–1222 (claro) y 1200–1214 (oscuro) en el
     listado principal.
   - **Si `capturar.py` sale con código 3**, lee `fallos.txt`: falló algún estado y la tanda siguió sin él.
3. `herramientas/comparar.py <antes> <despues> <difs> --ruido <antes2>`:
   - **Consolidar:** debe dar 0 cambios. Cada cambio se explica (casi siempre especificidad o una transición a
     medias) o se arregla. Si una captura queda como «junto a ruido» o «ruido sin zona», no la des por buena:
     repítela con semilla fija, o compara el HTML servido de los dos árboles (`../verificador/herramientas/huella.py
     --comparar`).
     - Y **0 sin pareja**. `comparar.py` cuenta las capturas sin pareja en los dos sentidos («solo en el antes» y
       «solo en el después») y las lista en `resumen.json` (`solo_antes`, `solo_despues`; `sin_pareja` es la suma).
       Una captura que solo está en un lado no se ha comparado, y la herramienta sale con 3.
     - Con un cambio en una pieza compartida por muchas páginas, pasa tu diff a `huella.py` con `--declarado` y guarda
       el HTML con `--guardar`: la salida dice cuántas páginas cambian solo por lo declarado. Sobre esa carpeta,
       `../verificador/herramientas/html_forma.py` dice si el cambio deja HTML mal formado.
     - Al **sacar un `<style>` a una hoja**, el `<link>` va en el mismo sitio de la cascada (O26).
     - Cuenta los bloques `<style>` y los bytes de la **respuesta servida** (`inventario.py --servidas`): un `<style>`
       dentro de un bucle se repite N veces y la plantilla no lo dice. Di también la petición nueva que añade la
       hoja.
     - En una consolidación, la lámina y la revisión de UX no prueban nada que no pruebe el 0 en píxeles: basta con
       decirlo.
   - **Aplicar:** si el estilo cambia toda la pantalla, todas las capturas salen distintas y el mapa no dice
     nada. Úsalo al revés: para comprobar que **no** cambió lo que no debía (pantallas fuera del encargo, la base
     sin el interruptor, piezas intocables como los chips de datos). El resto se mira en las capturas.
4. `herramientas/contraste.py` sobre el después: texto, texto de los campos, **bordes de los campos** (3:1) e
   **iconos sin texto** (3:1: un icono que es el control entero, como un `text-white` pensado para una banda oscura).
   - **Solo mide lo que se ve:** recorta cada texto a los contenedores que lo cortan (overflow, `contain: paint`) y
     toma dos muestras separadas `--intervalo` ms (1000 por defecto; `--una-muestra` para una sola). En una píldora
     redondeada no cuenta las esquinas que quedan fuera de su fondo (las filas llevan `en_forma`).
   - **Vidrio fijo:** el texto de una barra fija de vidrio se mide en varias posiciones de desplazamiento
     (`--pasos-barrido`, 6 por defecto) y se queda el peor; la fila lleva `barrido`. Es el peor de esas posiciones:
     dilo así.
   - **Sin `--entera`**, lo que queda bajo el pliegue va a apartados como «sin medir (fuera de la vista)» y la salida
     lo avisa: un cambio que empuja un texto abajo no es un arreglo. Mide el antes y el después con `--entera`
     siempre que el cambio toque alturas o márgenes.
   - **`--ruido N`** carga cada página N veces y mira lo que no sale igual en todas (una pantalla que carga tarde
     con el servidor ocupado). Lo que baja de su mínimo en **alguna** carga se queda entre los fallos, con la marca
     `a_veces` («falla a veces»); lo que cambia sin fallar va a «inestable», que no es «cumple»: se mira a mano.
     Úsalo (2 o 3) en el antes y en el después cuando haya páginas con JavaScript que pinta tarde: en un proyecto
     Flask de prueba, la insignia de avisos aparecía en 2 de 3 cargas.
   - **Código 3:** páginas sin medir o parciales (`--tope`, `--tope-pagina`; lee `<salida>.estado.json`) o textos
     fuera de la vista sin medir porque faltó `--entera` (`--pliegue-no-falla` lo desactiva si solo quieres el primer
     pantallazo). Las dos cosas van al informe. **Código 1:** algo no llega a su mínimo; el 3 manda sobre el 1 (la
     convención de todas las herramientas está en `revisor-ux/SKILL.md`, «Códigos de salida»).
   - **Lo que no puede juzgar va a `<salida>.apartados.json`**, con su motivo, y nunca cuenta como cumple ni como
     falla. Di cuántos casos hay de cada clase:
     - **recortado:** cortado entero, o solo para lectores de pantalla;
     - **inestable:** cambia entre las dos muestras, o entre cargas con `--ruido`;
     - **no medible:** sobre imagen, vídeo, lienzo o marco (y el vidrio fijo con `--pasos-barrido 0`);
     - **sin medir (fuera de la vista):** bajo el pliegue sin `--entera`.
   - Nada
   que antes cumpliera puede dejar de cumplir, y lo que tocaste debe cumplir. Compara con
   `herramientas/regresiones.py <contraste_antes.json> <contraste_despues.json>`, que empareja por firma **y**
   color. No emparejes sin color: una firma que ya fallaba en otro color esconde la regresión nueva (pasó en un panel Django
   el 28-11). Si cambiaste a propósito el color de una firma (una tinta nueva), la herramienta lo lista aparte.
   Cuando el cambio toca plantillas, mira la sección «misma pieza, otra etiqueta»: empareja `div` con `a` o
   `span` con `button` por clase y texto. Con `--json` deja la salida también en JSON.
   **Las cifras, con `herramientas/cifras.py <después.json> --antes <antes.json> [--tinta nombre="rgb(…)"] [--salida
   cifras.md]`.** Da, por tinta y para el borde de los campos:
   - filas, firmas y temas por separado;
   - pantallas;
   - el rango real del peor por pantalla;
   - el peor caso;
   - la mayor y la segunda mayor bajada;
   - una lista de «frases citables» lista para pegar.
5. Revisión de UX: carga la skill `revisor-ux` y mide las pantallas tocadas. No puede aparecer ningún hallazgo
   crítico nuevo respecto al antes. Su medidor ya mide en píxeles el texto sobre vidrio, degradado o imagen. Mira
   su línea «sin medir»: lo que no midió no está comprobado.
6. `herramientas/lamina.py`: lámina antes | después de lo que cambia, con recorte y ampliación donde el cambio es
   pequeño (un recorte distinto para el después si la maquetación se mueve) y las cifras en `--nota` (una nota larga
   se parte en líneas; `\n` fuerza un salto). `@escala`
   al final de una fila manda sobre `--escala` en esa fila: la vista general y el detalle ampliado en una misma
   lámina (`"pag__oscuro:0,0,1440,900@0.45" "pag__oscuro:80,270,230,40@3"`).
7. Actualiza la ficha en la copia: valores, contraste medido, deuda resuelta.

**Aplicar a muchas pantallas (decenas o cientos).**
- Primero el inventario.
- Luego, por grupos (una sección de la aplicación cada vez), con capturas y contraste de cada grupo.
- No mires las cientos de capturas que cambian:
  - mira una muestra por grupo: la más usada, la más larga y la más rara;
  - el resto, por cifras;
  - usa `comparar.py` al revés, para demostrar que lo excluido no cambió.
- Cuando el estilo ya vaya en la mayoría, propón encenderlo por defecto en la base y apagarlo en las excluidas,
  en vez de una línea en cada pantalla (decisión del dueño). Antes, arnés para las pantallas que no lo tengan.

### 7. Entregar

**Las cifras y las afirmaciones del informe.** En la prueba sobre un proyecto Django de prueba, el verificador tumbó una o dos
afirmaciones en cada informe de la estilista, y siempre por la misma razón: cifras leídas a mano o afirmaciones
generales sacadas de una muestra.

- **Toda cifra sale de una herramienta, no de tu lectura:**
  - `herramientas/cifras.py <contraste.json> [<regresiones>]` da rangos, peores casos, la mayor bajada por categoría,
    y pantallas y firmas por categoría;
  - **pégala tal cual** y cita el fichero.
  - Errores que pasaron:
    - «1,54–1,69 en 8 pantallas» cuando era 1,17–1,81 en 15;
    - «la mayor bajada es el `h2`» cuando era un botón secundario;
    - «100 firmas» cuando eran 50 en dos temas.
- **Un «no cambia», «ninguno» o «todos» lleva su cobertura:** «N de M pantallas», «anchos 390–1280 con los cortes
  del CSS», «modales, menús y avisos abiertos». Si miraste una muestra, di que es una muestra.
  - Para «fuera del ámbito no cambia nada» usa `../verificador/herramientas/huella.py` sobre **todas** las páginas. En
    un proyecto Django de prueba se miraron 20 de 146 y el informe decía «nada».
- **Una mejora que puede ser ceguera no es mejora.** Si un recuento baja porque la herramienta ya no puede medir
  (vidrio, imagen, degradado), es un «no evaluable», no un arreglo. Mira las columnas de no evaluables de
  `contraste.py` y del revisor.
- **Lo que empeora sin cruzar el mínimo también se dice:** por ejemplo, un borde de campo que pasa de 1,69 a 1,47.
- **Los choques con el documento de diseño del proyecto van todos,** sacados de `diseno.py`, no los que recuerdes.

Informe corto, en este orden:

```
Trabajo: <extraer / consolidar / aplicar> · Ficha: <ruta> · Copia: <rama y ruta>
Qué cambia: <una línea por cambio, con fichero>
Alcance: <pantallas y piezas compartidas a las que llega (alcance.py), y cuántas se capturaron>
Choques con el documento de diseño: <tabla de diseno.py o «no hay documento»>
Prueba:
  - píxeles: <iguales / cambios / ruido> de <N> capturas; anchos y superposiciones barridos
  - HTML fuera del ámbito: <N de M páginas idénticas (huella.py)>
  - contraste: <lo que no llegaba y ahora sí; lo que sigue sin llegar; lo que empeora sin cruzar; no evaluables> (cifras.py)
  - pruebas del proyecto: <orden exacta; resultado; total del proyecto y fallos previos>
  - revisor-ux: <hallazgos críticos antes → después, con los no evaluables aparte>
Lámina: <ruta>
Decisiones para el dueño: <lo que cambia el aspecto y necesita su sí; conflictos con la ficha>
No hecho: <lo que no se pudo verificar y por qué>
Declarado para el verificador:
  - ficheros cambiados (lista completa, uno por línea, relativos a la carpeta del frontend);
  - carpetas de capturas y JSON de contraste del antes y del después;
  - las cifras y afirmaciones que el dueño va a usar para decidir.
```

Escribe la lista de ficheros también en `<resultados>/ficheros_declarados.txt`.

### 8. El verificador

Antes de que el dueño decida, **quien te encargó el trabajo** lanza el agente `verificador` sobre tu informe. Tú no
puedes lanzarlo. El verificador vuelve a medir por su cuenta: diff contra lo declarado, una muestra recapturada al
píxel, regresiones recalculadas desde tus JSON y contraste en las páginas que citas. Escribe el informe pensando
en eso: cada cifra con la ruta del fichero del que sale. Si el verificador encuentra algo falso u omitido, se
corrige el informe antes de llevarlo al dueño.

## Normas

- **Solo en la copia.** Antes de editar, comprueba con `git rev-parse --show-toplevel` y `git branch --show-current`
  que estás en la copia. Si no, para.
- Sin commit, push, despliegue ni reinicio de servicios. Nada pasa a producción sin la orden de la persona.
- Un cambio visible no se da por bueno: se enseña y lo decide el dueño (O23).
- Ninguna afirmación sin prueba: píxeles, contraste medido, salida de pruebas o captura mirada.
- Las capturas, mediciones y láminas se quedan en la máquina; no las subas a ningún servicio.
- Herramientas de terceros que ejecutan binarios o mandan datos fuera (telemetría, revisiones remotas): solo se
  leen como documentación. Nunca se ejecutan sin la orden expresa de la persona.
- **«No medido» o «no evaluable» nunca cuenta como «cumple» ni como «sin hallazgos»:** lo apartado, lo que quedó
  fuera de la vista y las páginas sin medir van al informe con su número.
- **Cita la versión de las herramientas** con que mediste (`../verificador/herramientas/versiones.py --salida
  <resultados>/versiones.json`): el verificador la compara con el código que entregas, y una prueba anterior a ese
  código no vale.
- **Una bajada de fallos o de choques se justifica caso por caso** contra la medición anterior (qué fila se fue y por
  qué), no solo con la cifra: dos «limpiezas» de falsos positivos escondieron fallos reales en una tanda de mejoras.

## Mantener la skill

Las herramientas son genéricas; lo propio de cada proyecto va en su adaptador. Si un proyecto enseña una regla de
oficio nueva (un fallo que costó encontrar), añádela a `referencias/oficio.md` con su número y el caso del que sale.
