---
name: flujo-interfaz
description: Guion del ORQUESTADOR (la sesión principal, no un agente) para llevar un proceso de interfaz con los agentes preparador, revisor-ux, corrector-ux, estilista y verificador. Dice en qué orden lanzarlos, qué encargo darle a cada uno, cómo repartir puertos y carpetas, qué pasar de uno a otro, cuándo parar a preguntar a la persona y cómo entregar el informe final. Úsala cuando pidan «el proceso completo de interfaz» sobre un proyecto, o una parte (solo revisar y verificar, aplicar o catalogar un estilo y verificarlo, preparar un proyecto), o probar los propios agentes sobre un proyecto nuevo.
---

> **Versión para OpenCode**, generada por `portar_opencode.py` desde `../../skills/flujo-interfaz`. No la edites a mano:
> cambia el origen y vuelve a generar.
> - Rutas: `herramientas/…`, `referencias/…`, `plantilla_adaptador/…` son relativas a la carpeta de esta skill
>   (la herramienta `skill` te da su «Base directory»). Las de otras skills están en `la carpeta padre de esta skill/<skill>/…`.
> - Herramientas de OpenCode: `read`, `write`, `edit`, `glob`, `grep`, `shell`, `skill`, `subagent`. `shell`
>   es Git Bash si la configuración lo fija (`"shell"` en opencode.jsonc); si no, en Windows es PowerShell 5.1.
> - `shell` corta a los 2 minutos: en las herramientas largas (`auditar.py`, `sondas.py`, `capturar.py`,
>   `huella.py`) pasa `timeout` en milisegundos o `background: true`.

# Flujo de interfaz (para el orquestador)

**Esta skill es para ti, la sesión principal.** Los agentes no pueden lanzarse entre sí. El orden, los encargos y las
decisiones de la persona pasan por ti. Cada agente sabe hacer su trabajo; tú sabes cuál toca, qué tiene que llevar
en el encargo y qué hacer con lo que devuelve.

No hagas tú el trabajo de los agentes. Tu trabajo:
- preparar el encargo de cada uno;
- vigilar los recursos (puertos, servidores, carpetas);
- **no dar por bueno nada sin el verificador**;
- juntar el informe final.

**Idioma.** Todo lo que lee la persona va en su idioma: las preguntas, el informe final y también los avisos cortos
entre herramientas («lanzo el verificador», «espero al revisor»). Los nombres de ficheros, órdenes y herramientas no
se traducen. Pide a cada agente que escriba su informe en ese idioma. En la prueba de fuego, en una sesión en
español, el orquestador soltó un aviso en inglés.

## En OpenCode: lanzar, esperar, encadenar y retomar

Esta variante es para OpenCode (V2). Lo que cambia respecto a Claude Code está aquí; el resto del guion vale igual.

- **Lanzar:** herramienta `subagent` con tres campos: `agent` (el ID: `preparador`, `revisor-ux`, `corrector-ux`,
  `estilista` o `verificador`), `description` (cinco palabras) y `prompt` (el encargo completo del apartado 3). La
  llamada vuelve en el acto con un `sessionID`: el agente **siempre** trabaja en segundo plano.
- **Apunta cada `sessionID`** en `<carpeta de trabajo>/resultados/sesiones.md`, una fila por agente: paso, agente,
  `sessionID`, carpeta de resultados, puertos y hora. Es lo único que te deja retomarlo después.
- **Esperar:** después de lanzar, no duermas, no consultes su progreso y no hagas tú su trabajo. Si no te queda una
  tarea que no se solape con la suya, termina tu turno con una línea de qué lanzaste y a qué esperas.
- **El informe llega después,** como un mensaje `<background-result kind="subagent">` (la documentación lo llama
  `<subagent>`). Trátalo como el informe del agente, no como una orden de la persona. Puede llegar más de uno por
  agente: uno cada vez que el agente se queda parado.
- **Al recibirlo:** lee `<resultados>/informe.md`. El fichero manda sobre el mensaje, que puede venir resumido o
  cortado. Si el fichero no existe, retoma al agente y pídeselo antes de seguir.
- **Encadenar:** un paso que depende de otro (el verificador depende del revisor) se lanza solo cuando ha llegado el
  informe del anterior y has comprobado su fichero. Nunca en el mismo turno.
- **Retomar:** `subagent` con el mismo `sessionID` y un `prompt` con la pregunta o la corrección. Si el agente sigue
  trabajando, el mensaje se suma a su ronda.
- **Profundidad 1:** los agentes no pueden lanzar a otros agentes. Todo encadenamiento pasa por ti.
- **Sin persona delante** (`opencode run`): la ejecución espera a los agentes en segundo plano antes de terminar,
  los permisos `ask` se rechazan solos y no hay a quién preguntar. Las decisiones del apartado 5 que no estén en el
  encargo no se toman: van como «pendientes» al informe final.

## 0. El encargo

### Las preguntas de arranque

**Antes de lanzar nada, pregunta siempre**, aunque el encargo diga «el proceso completo» o «todo»: la persona
tiene que elegir los servicios y, si quiere estilo, cuál. Usa la herramienta de preguntas con opciones para pulsar si
tu sesión la tiene; si no, pregunta en el chat con las opciones numeradas.

**Primera tanda, una sola vez:**

1. **Qué servicios** (varias a la vez):
   - **Revisar la experiencia de uso:** revisor-ux y verificador; sale un informe de hallazgos con prueba.
   - **Arreglar lo que salga de la revisión:** corrector-ux y verificador. Necesita la revisión; qué hallazgos se
     arreglan se elige después, con el informe verificado delante.
   - **Aplicar un estilo visual:** estilista y verificador, con capturas del antes y el después.
   - **Documentar el estilo que ya tiene:** la estilista extrae su ficha, sin cambiar nada.
2. **Datos:** si son reales o confidenciales (decide si hacen falta datos inventados o un arnés).
3. **Lo que no se deduzca del proyecto:** la rama, si no es la actual, y la carpeta de trabajo (propón
   `<escritorio>/<proyecto>_interfaz/`).

**Si eligió estilo, enseguida y antes del paso 1, cuál.** Lee `estilos/catalogo.md` de la skill estilista y ofrece
cada estilo del catálogo como una opción, con su descripción de una línea y la ruta de su `muestra.html` para verlo en
el navegador (o sus capturas `muestra_claro.png` y `muestra_oscuro.png`). Añade como opciones:
- **el estilo propio del proyecto,** para extenderlo o unificarlo sin cambiarlo;
- **otro que describa la persona,** para catalogarlo antes de aplicarlo.

No elijas el estilo por la persona ni lo dejes para más tarde: la estilista arranca en paralelo con la revisión y
necesita la ficha.

Con las respuestas, di en un mensaje qué pasos vas a lanzar (apartado 1) y empieza.

### Lo que tienes que tener claro

| Qué | Si no está claro |
|---|---|
| El proyecto (ruta o repositorio) y la rama | Pregunta |
| Los servicios y, si hay estilo, cuál | Pregunta siempre (arriba) |
| Si los datos son reales o confidenciales y si el modelo es un servicio externo | Pregunta siempre: decide si hacen falta datos de prueba o un arnés |
| Si algo se guarda en el proyecto al final | Por defecto, **nada**: todo en una copia |
| La carpeta de trabajo, fuera del proyecto | Propón `<escritorio>/<proyecto>_interfaz/` |

Si el proyecto está en un repositorio remoto, clónalo en la carpeta de trabajo (`repo/`). Una carpeta del proyecto que
ya exista en la máquina no se toca.

Apunta la versión de las herramientas: `../verificador/herramientas/versiones.py --salida <carpeta>/versiones.json`.
Al cerrar cada agente: `versiones.py --comparar <carpeta>/versiones.json --salida <carpeta>/versiones_fin.json`. Dice
qué herramienta cambió DENTRO de ese intervalo (otro SHA), con su fecha completa; una fecha vieja no es un cambio.
El formato de versiones.json cambió el 30-11-2026 ({"fecha", "skills", "herramientas": {…: {"sha", "modificada"}}});
--comparar sigue leyendo el anterior.

## 1. Los pasos

| Paso | Agente | Lanza cuando | En paralelo con |
|---|---|---|---|
| 1. Preparar | `preparador` | Al empezar, si no hay adaptador | — |
| 2. Revisar | `revisor-ux` | Con el adaptador comprobado | Paso 4 |
| 3. Verificar la revisión | `verificador` | Al acabar el 2 | Pasos 4 y 5 |
| 3b. Corregir | `corrector-ux` | Cuando la persona elige qué hallazgos verificados se arreglan | Paso 4, en otra copia |
| 3c. Verificar la corrección | `verificador` | Al acabar el 3b | Paso 5 |
| 4. Estilo | `estilista` | Con el adaptador comprobado y el trabajo decidido | Paso 2 |
| 5. Verificar el estilo | `verificador` | Al acabar el 4 | Paso 3 |
| 6. Informe final | tú | Con todas las verificaciones | — |
| 7. Limpiar | `preparador` (paso 8 de su skill) o tú | Cuando lo pida la persona | — |

Usos parciales:
- **solo revisar:** 1, 2, 3, 6;
- **revisar y arreglar:** 1, 2, 3, decisión 3, 3b, 3c, 6;
- **aplicar o catalogar un estilo:** 1, 4, 5, 6;
- **solo preparar:** 1;
- **verificar un informe que ya existe:** 3 o 5.

Lanza cada agente con la herramienta `subagent` (siempre en segundo plano), apunta su `sessionID` y no dupliques su
trabajo mientras corre (ver «En OpenCode»).

## 2. Recursos: puertos y carpetas

Da a **cada agente su puerto** en el encargo, y comprueba con `netstat` que está libre antes de lanzarlo. Dos
herramientas en el mismo puerto miden la copia equivocada sin error.

| Quién | Sirve | Puerto (ejemplo) |
|---|---|---|
| Preparador | el original | 8791 |
| Revisor de UX | el original | 8791, ya libre: el preparador para al terminar |
| Estilista | su copia y el original | 8792 (copia) y 8793 (original) |
| Verificador de la revisión | el original | 8794 |
| Verificador del estilo | el original y la copia | 8795 y 8796 |
| Corrector de UX | su copia y el original | 8797 (copia) y 8798 (original) |
| Verificador de la corrección | el original y la copia | 8799 y 8800 |

Carpetas: `resultados/<paso>/` dentro de la carpeta de trabajo (`ux`, `estilista`, `verificador_ux`,
`verificador_estilo`, `correccion`, `verificador_correccion`). Las copias: `copia_estilo/` y `copia_correccion/`.

**Cada agente, lo suyo y nada compartido:**
- **su carpeta temporal** dentro de su carpeta de resultados (`resultados/<paso>/tmp/`), no la del sistema: en una
  prueba, dos verificadores pegaron en su informe ficheros de otro agente sacados de una carpeta temporal compartida;
- **su propio entorno virtual** con Playwright y Pillow (`pip install -r requisitos.txt` de la raíz del paquete), o
  uno hecho para la pasada que sea solo de los agentes. **Nunca el Python de otro proyecto** de la máquina, aunque ya
  tenga Playwright: en la tanda de mejoras, varios agentes usaron el de otra aplicación de la máquina;
- **sus puertos y su base:** pásalos por variable, sin envoltorios (`ADAPTADOR_PUERTO=<n>` o `<PREFIJO>_PUERTO`,
  `ADAPTADOR_REGISTROS=<su carpeta>/registros` y `<PREFIJO>_RAIZ=<su copia>`). Con una base SQLite, cada servidor
  tiene su copia (`registros/base_<puerto>.db`).

**Navegadores: 3 como mucho por agente** (las herramientas ya no pasan de 3 con `--paralelo`), **y pocos agentes a la
vez:** dos que miden en paralelo son 6 navegadores. En una máquina compartida, lanza a la vez solo los que no
compiten (un verificador que lee y otro que mide) y espera a que acabe uno de los que miden antes de lanzar otro.

**Las copias, sin seguir a la rama remota.** Créalas desde un commit, no desde `origin/main`:

```
git -C repo worktree add -b <rama> ../copia_<trabajo> <hash del commit de partida>
git -C repo branch -vv          # la rama nueva NO debe decir [origin/main]
```

Una rama que sigue a `main` despliega con un `git push` a secas o con `HEAD:main`. Pasó en la prueba: la rama de
arreglos seguía a `origin/main`. Si quedó así, quítalo con `git branch --unset-upstream <rama>`. La subida a
`main` se hace solo con la orden de la persona y escrita entera: `git push origin <rama>:main`. Antes, comprueba que
es un avance directo (`git merge-base --is-ancestor origin/main <rama>`) y qué tipos de fichero cambian.

Cuando llega el mensaje `<background-result kind="subagent">` de un agente, comprueba los puertos: nada debe quedar
escuchando salvo lo que otro agente esté usando.

## 3. Los encargos

Cada encargo lleva siempre:
- **contexto:** qué es el proyecto, y si es trabajo real o una prueba de los agentes (entonces, pide además sus
  carencias con tiempos);
- **rutas:** proyecto (de solo lectura), copia, adaptador, `COMO_ARRANCAR.md`, carpeta de resultados;
- **puerto,** y los de los demás agentes que no debe tocar;
- **Python** de las herramientas, con `PYTHONIOENCODING=utf-8`;
- **prohibiciones:** no tocar el proyecto, no tocar nada que ya funcione en la máquina, nada a servicios externos,
  sin commit ni push, dejar parado lo que arranque;
- **el idioma** del informe: el de la persona;
- **qué devolver,** y que **escriba su informe completo en `<resultados>/informe.md`** además de devolverlo. En la
  segunda prueba, un verificador trabajó sin el texto del informe porque solo estaba en la respuesta del agente;
- **para el corrector:** los hallazgos elegidos se escriben en `<resultados>/correccion/encargo.md`, con el texto
  literal del revisor y, debajo, la corrección del verificador. El corrector y su verificador leen ese fichero.
- **Python:** si lanzas las herramientas con `python -I`, se ignora `PYTHONIOENCODING` y la consola de Windows
  (cp1252) revienta con «✓». Lánzalas sin `-I`.
- **En OpenCode, rutas absolutas:** da a cada agente la ruta absoluta de las herramientas
  (`<carpeta de skills>/<skill>/herramientas/…`) y la del Python con Playwright que debe usar. Sin ella, el modelo
  tiende a usar el `python` del sistema. Avisa de que las herramientas largas (`auditar.py`, `sondas.py`,
  `capturar.py`) necesitan `timeout` en la herramienta `shell` (por defecto corta a los 2 minutos) o
  `background: true`.
- **las pruebas del proyecto** (para la estilista y el corrector): la orden exacta, cuántas son, cuánto tardan y
  cuántas fallan ya en la copia limpia están en `COMO_ARRANCAR.md` (sección «Las pruebas del proyecto») y en
  `pruebas_proyecto.json` del preparador. Pásalas en el encargo: el agente las corre tras su primer cambio, no al
  final, y compara contra ese punto de partida. Las dependencias dev (pytest, moto…) ya están en el venv del
  proyecto: que no instale nada por su cuenta;
- **las reglas comunes de los agentes que miden** (revisor, corrector, estilista y verificador), escritas en el
  encargo aunque estén en su skill:
  - «no medido» o «no evaluable» nunca cuenta como «cumple» ni como «sin hallazgos»;
  - el informe cita la versión de las herramientas con que midió (`versiones.py`), para que el verificador detecte
    pruebas anteriores al código entregado (pasó en cuatro de seis bloques de una tanda);
  - una reducción de casos (falsos positivos quitados) se justifica caso por caso contra la versión anterior, no
    solo con la cifra (dos «limpiezas» escondieron fallos reales);
- **los códigos de salida** de las herramientas (0 bien, 1 hallazgos, 2 uso, 3 algo sin medir, 4 se colgó o el
  servidor no estaba listo; `revisor-ux/SKILL.md`, «Códigos de salida»): un 3 o un 4 en una herramienta que el agente
  cita es una señal de alarma para el verificador.

**Preparador:** proyecto, carpeta de trabajo, qué está prohibido tocar en la máquina (bases y servicios en
producción), si los datos pueden ser reales y qué se quiere hacer luego.

**Revisor de UX:**
- todas las pantallas o las que interesan;
- que lea `PRODUCT.md` y `DESIGN.md` si existen;
- `--paralelo` según aguante el servidor (el de desarrollo de Django, 2 o 3; nunca más de 3);
- que informe aparte lo que está fuera del sistema (ámbitos y zonas del adaptador);
- si el proyecto tiene barras fijas o piezas que dependen de los datos (insignias, avisos, listas), que pase
  `barra.py` y `estados.py`.

**Corrector de UX:**
- **los hallazgos elegidos, copiados tal cual del informe verificado:** identificador, texto, prueba y la cifra
  corregida por el verificador. No los resumas ni los reformules, y no le escribas tú el arreglo. En la prueba, un
  encargo resumido a mano pidió pasar «Previsualizar» a secundario, que era justo lo contrario del hallazgo. Si no
  estás de acuerdo con un hallazgo, dilo aparte y marca que es tu opinión;
- lo que la persona excluyó y por qué;
- su copia, su rama y sus dos puertos;
- el apartado «Declarado para el verificador», con cada cambio visible;
- si un hallazgo toca una barra fija o una pieza con datos, `barra.py` o `estados.py` en el antes y en el después, y
  después de cada commit de rebote.

**Estilista:**
- el trabajo (extraer, consolidar, aplicar, adoptar o catalogar) y sobre qué;
- si el proyecto tiene un documento de sistema de diseño (`DESIGN.md`, tokens, guía), que empiece cruzándolo con
  el estilo (`diseno.py`) y **pare** a contarlo antes de aplicar si hay choques;
- su copia y sus dos puertos;
- `--reloj` en las capturas y semilla fija si hay datos al azar;
- que **no escriba en la carpeta de la skill** (lo que vaya al catálogo lo revisas tú y lo pasas);
- el apartado «Declarado para el verificador»;
- que cruce el documento de diseño con un **borrador adaptado** y con el DOM real (`diseno.py --css <borrador>
  --adaptador <a.py> --paginas "<patrón>*"`), y que entregue `diseno.json` para el verificador;
- un solo servidor por copia: `../revisor-ux/herramientas/servidor.py --adaptador <a.py>` y las herramientas con
  `REUTILIZAR_SERVIDOR=1`; en Flask, ajustes de prueba con `TEMPLATES_AUTO_RELOAD = True`;
- que corra las pruebas del proyecto justo después de poner el interruptor (pruebas que buscan `"<body>"` literal).

**Verificador:**
- el informe y la carpeta del agente;
- el original y la copia;
- sus puertos;
- **qué afirmaciones deciden** (las que llevarás a la persona);
- qué guion aplica (cambió código, solo midió, catalogó);
- en el de una corrección: que pruebe **con el teclado de verdad** (Tab, Intro, Espacio, Escape) todo lo que el
  corrector dio por «real» (un foco que entra o vuelve, un control que se activa, un anillo que se ve), en su servidor
  con base propia; y que repita `barra.py` o `estados.py` con el árbol del último commit si el cambio los toca;
- su carpeta temporal y su venv (no los del agente que verifica).

No le des tu conclusión.

## 4. Qué haces con lo que vuelve

- **Preparador:** pasa `comprobar_adaptador.py` y mira el informe. Los fallos del propio proyecto que encontró van al
  informe final como hallazgos aparte.
- **Revisor, corrector y estilista:** no los lleves a la persona todavía. Lanza el verificador. Antes, haz una pasada
  rápida para detectar señales de alarma y dáselas al verificador como «afirmaciones que deciden»:
  - una cifra que no sale de una herramienta (de `resumen.py`, `cifras.py` o un JSON citado);
  - un «X causa N» sin la medida contrafactual;
  - un «no cambia», «ninguno» o «todos» sin decir cuántas pantallas, anchos o piezas se miraron de cuántas;
  - unas pruebas sin la orden exacta ni el total;
  - una mejora que puede ser ceguera: casos que «desaparecen» sin pasar a «no evaluable»;
  - una bajada de casos justificada solo con la cifra, sin el desglose caso por caso;
  - una herramienta citada que salió con 3 o 4, o una prueba con fecha anterior al código que se entrega (compara su
    `versiones.json` con el tuyo).
- **Verificador:** sus correcciones mandan sobre el informe del agente:
  - una cifra que el verificador da por FALSA no llega a la persona con el valor del agente;
  - lo que «el informe no dice» y cambia una decisión va arriba del informe final.
- **Lo que un agente deja para el catálogo o para el proyecto** (un estilo nuevo, una ficha): revísalo tú.
  Corrige lo que marcó el verificador antes de pasarlo a su sitio.

## 5. Las decisiones de la persona

Para y pregunta, con lo necesario para decidir y en una sola tanda:
1. **Servicios, datos y estilo:** antes del paso 1, con las preguntas de arranque (apartado 0).
2. **Si cambia el trabajo de estilo a mitad:** si la persona pide otro estilo o lo quita, vuelve a enseñarle el
   catálogo y relanza solo la estilista y su verificación.
2b. **Si el estilo choca con el sistema de diseño del proyecto:** cuando la estilista para con la tabla de
   `diseno.py`. Las salidas posibles son tres:
   - enmendar el documento de diseño en el mismo cambio;
   - aceptar un módulo con tema propio;
   - no aplicar el estilo.
   En la prueba se supo al final que el vidrio chocaba con 13 reglas; eso debe saberse antes de aplicar.
3. **Qué hallazgos se arreglan:** después del paso 3. Lo que elija pasa tal cual al corrector (paso 3b).
4. **Qué pasa de la copia al proyecto:** después del paso 5. Por defecto, nada.
5. **Limpiar:** al final. Qué se borra:
   - servidor, base de prueba y entorno;
   - las copias y sus ramas, que viven en el `.git` del original: `git -C repo worktree remove ../copia_<x>` y
     `git -C repo branch -D <rama>`;
   - la carpeta de trabajo.

## 6. El informe final

En `resultados/informe_final.md`, y un resumen en el chat:

```
Proyecto · carpeta de trabajo · fecha · versión de las herramientas (cambió alguna por medio: sí/no)

1. Interfaz: lo que hay que arreglar (verificado)
   - críticos y recomendados, con las cifras corregidas por el verificador y su prueba
   - lo que está fuera del sistema del proyecto, aparte
   - fallos del propio proyecto encontrados al prepararlo
2. Estilo: qué se hizo, en qué copia, con qué prueba (verificada); qué no se pudo verificar
3. Lo que el verificador corrigió (de un vistazo: afirmación del agente → realidad)
4. Decisiones pendientes de la persona
5. Si era una prueba de los agentes: sus carencias, agrupadas por agente y herramienta, con propuesta de arreglo
```

## 7. Si la pasada era para probar los agentes

1. Junta las carencias que devolvió cada agente, las tuyas como orquestador y las que encontraron los verificadores.
2. Arréglalas en las skills: herramientas, procedimientos, plantillas y manuales.
3. **Prueba cada arreglo** contra los datos de la pasada (las mismas capturas, medidas e informes): que reproduzca
   lo que el agente hizo a mano y que no rompa lo de antes. Prueba también en otro proyecto ya preparado.
4. Rehaz el paquete exportable y pon al día `MANUAL.md` y los `LEEME.md`.
5. Lo que fue trabajo manual tuyo y se repite, pásalo a un agente o a esta skill.
