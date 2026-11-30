# Limitaciones conocidas

Lo que las herramientas no hacen, o hacen a medias, según lo que declararon quienes las escribieron y lo que
encontraron sus verificadores (30-11-2026). Va por herramienta. Si vas a sacar una conclusión que toca algo de esta
lista, compruébalo a mano o dilo en el informe.

Dos ideas sirven para todas:
- **Lo que no se pudo medir no cuenta como bien.** Las herramientas lo dicen en su salida y con su código de salida
  (`revisor-ux/SKILL.md`, «Códigos de salida»). Si una sale con 3, algo quedó sin medir.
- **Las cifras dependen de la máquina.** Con la CPU cargada, las páginas tardan más en pintarse. Mide el antes y el
  después en las mismas condiciones, sin otras cargas.

## Códigos de salida (todas)

- Un error que nadie esperaba sale con 4. Un fichero o un módulo que no existen salen con 2. Pero un fichero de
  entrada que existe y está roto (un JSON a medias) sale con 4, no con 2.
- Un adaptador antiguo que corte en `arrancar()` con un mensaje (`SystemExit("…")`) sale con 4. Si corta así en otra
  función (`preparar()`, una sesión), puede salir con 1, que parece «hay hallazgos». Las plantillas de adaptador de
  ahora ya no lo hacen.
- Si `arrancar()` del adaptador hace `sys.exit()` sin argumento (o con 0), la herramienta sale con 0 sin haber medido
  nada: se deja pasar a propósito, porque es lo que pide el adaptador. Un adaptador no debe cortar así.
- Una traza sin capturar sale con 4 por `os._exit`, que no corre los `atexit`: se pierde el resumen final de
  `guardia_red.py` («N salidas bloqueadas»). Las líneas de cada bloqueo sí se imprimen.
- Las herramientas de Django del preparador corren dentro de `manage.py shell`: un error de Django antes de llegar a
  la herramienta sale con el código que dé Django.

## Páginas de error

- `auditar.py`, `contraste.py`, `sondas.py`, `anchos.py`, `huella.py` y los dos `capturar.py` no miden una página cuya
  respuesta principal tiene un estado ≥400 que el adaptador no declara en `ESTADOS_ESPERADOS` (nombre exacto o patrón
  de `fnmatch`, como en `comprobar_adaptador.py`), ni una cuyo servidor no responde: sale como no medida, con el
  motivo, y la herramienta termina con 3. En `huella.py --comparar`, si solo un lado da error es un cambio, «error en
  A (estado N)» (código 1).
- Las demás herramientas que abren páginas (`barra.py`, `estados.py`, `envio.py`, `diseno.py`, `inventario.py
  --servidas`, `comprobar_muestra.py`) no miran el estado de la respuesta. Si sospechas de una pantalla rota, pasa
  antes `comprobar_adaptador.py` o `auditar.py`.
- Solo se mira la respuesta principal: un 500 en una petición de datos (fetch/XHR) que deja la pantalla a medias no
  la convierte en página de error.

## revisor-ux

### auditar.py y medir.js (el medidor)

- **Páginas que cargan tarde** (Vue, Alpine, datos por API): antes de medir espera a que la página esté quieta. Con
  la CPU frenada 20 veces, dio lo mismo que sin carga en las 3 pantallas probadas. Una página que sigue pintando
  después de la espera, o que pone sus oyentes de clic sin cambiar nada visible, puede escaparse. La medida sale
  «no lista» cuando lo nota; no compares esas páginas.
- **Animaciones:**
  - un fundido hecho con JavaScript (como `jQuery.fadeIn`) no se puede congelar: su contraste cambia de una pasada a
    otra;
  - un texto que parpadea falla siempre en su peor momento, sea cual sea su color: lo que hay que arreglar es el
    parpadeo, no el color;
  - un texto invisible al principio de su animación, si el tiempo corta la medida antes del primer cuarto del ciclo,
    no sale ni como fallo ni como no evaluable.
- **Una página que se va sola a otra** (una redirección por JavaScript, durante la carga o después) sale como medida
  fallida, «NO MEDIDA: la página navegó sola a …», con la URL a la que fue. No se mide la página pedida: mídela con la
  URL de destino. Un `pushState` o un `replaceState` no cuentan. Una redirección que llega después de terminar la
  medida no se ve: se mide la página pedida, que es lo que había.
  **Esto solo lo comprueba `auditar.py`.** `contraste.py`, `sondas.py`, `anchos.py` y los dos `capturar.py` miden la
  página de destino como si fuera la pedida, sin aviso (`sondas.py` puede salir incluso con 0). Si una pantalla
  redirige sola, pásala primero por `auditar.py`, que lo dice, y quítala de las demás.
- **B10b** (un clic delegado probable) es una suposición: cursor de mano y algo que escucha clics más arriba. En una
  prueba acertó 13 de 85. Por eso es un aviso, no un hallazgo. Una delegación sin selector no se puede ver.
- **B10c** (una fila que se pulsa y tiene un enlace dentro) avisa siempre que hay un control dentro: no comprueba si
  el enlace lleva al mismo sitio que el clic.
- **El identificador de cada caso** (`id_elemento`) cambia si se mete delante un hermano con la misma etiqueta (un
  `<div>` de aviso delante de otro `<div>`), si se envuelve el elemento o si se cambia su etiqueta. Para emparejar el
  antes y el después hace falta el respaldo (página, firma y texto).
- **Diálogos cerrados al cargar:** sin `--abrir-dialogos`, su contenido es «no evaluable». Con la opción, se abren a
  la fuerza: 15 por página como mucho, no a 390 px, sin medir en píxeles lo de dentro y repitiendo los modales iguales
  de cada fila. Los botones de un diálogo cerrado cuentan como no evaluables aunque su nombre se podría leer.
- **Origen servido:** solo `auditar.py` lee del servidor reutilizado qué árbol sirve. `capturar.py`, `contraste.py`,
  `muestra.py` y `huella.py` dicen el que pone la configuración del adaptador.
- **El `.vivo` de `servidor.py`:** si el sistema reutiliza el número de proceso de un servidor que murió, el `.vivo`
  huérfano pasa por vivo.
- **Texto sobre vidrio, imagen o degradado:** se mide en píxeles hasta 600 elementos por página (`--tope-pixeles`).
  Lo que queda tapado o fuera del recorrido sale «no evaluable».

### codigo.py

- El idioma solo lo comprueba en español e inglés, y solo ve un elemento cuyo texto entero es una palabra de su lista
  («Borrar» sí; «Guardar cambios» no). No es una comprobación completa del idioma.
- Da recuentos, no veredictos: un `:hover` contado no dice si el estado está bien.

### resumen.py

- E2 y E6 (espacios y radios) por ámbito: `auditar.py` todavía no los da; la tabla lo dice.
- Con mediciones antiguas (versión 2), los exentos no tienen sitio: solo `--dom` los localiza.
- «Casos sin repetir» se queda con el máximo de cada URL sin el `#`: si el `#` abre contenido distinto, esconde casos.
- En `--contrafactual` no empareja por elemento (no le llegan los `.detalle.jsonl`).
- Comparar dos versiones distintas de `auditar.py` mezcla cambios del medidor con cambios de la aplicación. Lo avisa
  (y sale con 3 si una regla solo existe en una de las dos), pero la tabla sigue enseñando las cifras: no las cites;
  mide los dos lados con la misma versión.

### sondas.py

- No cubre el foco tras una acción que de verdad se ejecuta (borrar una conversación: la guardia corta el envío) ni
  las acciones de dos pasos (abrir una lista y elegir).
- «Se activa con el control de dentro» compara el tipo de efecto (navega, abre, envía, cambia), no el efecto exacto.
  Prueba el primer control de dentro y, si hace otra cosa, hasta 4 más. Si la fila tiene más de 5 controles dentro y
  ninguno de los probados hace lo del clic, sale «no evaluado (más de 5 controles dentro)» (código 3): el bueno puede
  ser uno de los que no se probaron. Míralo a mano.
- Los clics delegados solo se encuentran si el oyente usa `closest('…')` o `matches('…')` con una clase o un id.
- La sonda de fallas no pulsa controles de dentro de un diálogo.
- Cuántos controles quedan «sin probar» o «no evaluado» cambia de una pasada a otra: no compares esa cifra.
- «Sin foco visible» mira que el indicador exista, no su contraste: un filete casi invisible (1,33:1) pasa.
- No hace fallar `EventSource` ni `WebSocket`, y su guardia no ve los mensajes de WebSocket, las ventanas nuevas ni los
  service workers. Por eso no pulsa los botones «Enviar», «Publicar», «Ejecutar» o «Lanzar»: uno así puede escribir
  por WebSocket (pasó en una prueba). El coste es que esos controles no se prueban. Un GET que escribe en la base sí
  llega al servidor: úsala solo con datos de prueba.
- Una llamada que se cuelga dentro del navegador se corta a los `--tope-pagina` + 30 s cerrando ese navegador.

### barra.py

- Solo mide cuánto tapa una barra `fixed`; una `sticky` no tapa al cargar, y lo que pasa al desplazar no se mide.
- `--comparar` da los tramos «en los anchos comunes» de las dos tomas y, detrás, «al píxel» de cada toma. Si las tomas
  se hicieron con `--paso` distinto o con `--anchos` fijos, valen solo para esos anchos. Las páginas medidas en un
  solo lado (o con error en alguno) no se comparan: las nombra y sale con 3.

### estados.py

- No puede vaciar lo que pinta el servidor (una plantilla de Django o Jinja): esas listas e insignias salen «no
  evaluables» y la herramienta sale con 3. Hace falta un estado del adaptador o una base vacía.
- Con dos navegadores, si el vigilante corta, rotula como «colgado» también lo que el otro navegador tenía a medias.

### capturar.py (el de revisor-ux y el de la estilista)

- Un modal que el proyecto abre desde su JavaScript empaquetado se abre «a mano», con el velo de su hoja, pero sin lo
  que su JavaScript rellene al abrirlo.
- Un modal sin caja `.modal-content` sale sin su recorte `__pieza`.
- Una página que responde con error (estado ≥400) o cuyo servidor no responde sale «NO CAPTURADA», con el motivo, y
  la herramienta termina con 3. Si la página de error es la que se quiere capturar, declárala en `ESTADOS_ESPERADOS`
  del adaptador (con su nombre o con un patrón).
- El de la estilista: una página que responde pero no termina de cargar dentro del tope se captura como esté, con un
  aviso; el de revisor-ux la da por fallida.

## estilista

### contraste.py

- La barra fija de vidrio se mide en 6 posiciones de desplazamiento (`--pasos-barrido`), no en todas: la cifra es el
  peor de esas 6. Los bordes de campo sobre vidrio fijo siguen «no medibles».
- Sin `--entera`, lo que queda bajo el primer pantallazo no se mide (sale con 3). Con `--entera`, tarda el doble.
- `--ruido N` carga cada página N veces. Lo que cambia sin fallar va a «inestable», que no es «cumple»: se mira a mano.

### diseno.py

- Sin documento de diseño sale con 0, aunque no haya cruzado nada (lo dice su ayuda).
- Cruza el documento de diseño con el CSS por palabras y propiedades: lee cada «choca» antes de llevarlo.
- La subnavegación de un módulo y la navegación lateral se distinguen solo con el DOM; una fila que el DOM pone en la
  subnavegación sigue contando como choque, con una nota.
- Una misma declaración puede contar en dos piezas (fondo y navegación lateral); en una prueba, 22 conflictos eran 21.
- Algún motivo cita el token equivocado (el color del texto para un fondo), aunque el choque sea real.
- `:is(:hover,:focus)` deja un selector vacío que cuenta como «no casa con nada».
- Los patrones de páginas del adaptador necesitan `*` al final; sin él no comprueba ninguna página (lo dice).

### inventario.py

- Una plantilla que es pantalla y a la vez base de otra deja de contar como pantalla.
- `--base` con comas no se separa: pon la lista de bases en el adaptador.

### alcance.py

- Lee el texto de las plantillas y las hojas, no el DOM: no ve clases puestas por JavaScript ni hojas de una CDN.
  «Posible» quiere decir que hay que mirarlo.

### La ficha de cristal

- Ninguna herramienta detecta un `backdrop-filter` anidado (un menú dentro del armazón que no esmerila) ni un
  interruptor puesto en `<body>`: está en el oficio (O34, O35).
- La muestra del catálogo no lleva una superposición con la variante opaca; su contraste se midió en un caso aparte.

## verificador

### huella.py --declarado

Dice cuántas páginas cambian «solo por lo declarado». No prueba que el cambio sea inocuo. Pueden pasar:
- un bloque de dos o más líneas de la misma plantilla copiado junto a otro sitio donde ya se pinta;
- **el cupo sobrante:** si el diff tiene una línea más veces de las que la página la pinta (ramas `{% if %}` que esa
  página no pinta), esa misma línea añadida en su zona no sale. En la prueba pasó un enlace de la barra envuelto en
  un `<span>` que lo escondía entre 1200 y 1399 px;
- las etiquetas sueltas (`</a>`, `<div>`), que no llevan zona;
- lo que una plantilla pinta desde el código Python (no por `extends` o `include`), que no se sigue;
- en líneas de más de 1500 caracteres, los valores no se comprueban;
- el cupo de un bucle sale de una línea de contexto; si esa línea es muy común, el cupo puede salir alto.

Además:
- la fase de comparar no tiene tope (hasta unos 3 minutos en 200 páginas con la máquina cargada);
- con `--releer`, las cifras dependen de `--bases`: sin ellas no se quita el host ni el puerto;
- no ve lo que se envía: eso es `envio.py`;
- si el adaptador aparta una barra entera como zona viva, un cambio en ella no lo ve `muestra.py` y solo queda esta
  herramienta, con los huecos de arriba.

### html_forma.py

- Es un analizador propio, no el del navegador. Con HTML muy irregular puede contar distinto: compara el antes con el
  después, no da valores absolutos.

### traducciones.py

- Los textos que no pasan por la traducción se buscan por heurística: un trozo de código entre etiquetas podría
  colarse.
- Con `--diff` no puede decir si una cadena es nueva o ya estaba, y no lo avisa.

### pruebas.py

- En Django no hay `--collect-only`: las diferencias entre definidas y ejecutadas no se atribuyen a un fichero.
- `--recoger` copia el proyecto entero a una carpeta temporal (puede pesar) y corre la orden en su raíz: la misma
  orden sin la carpeta de pruebas puede recoger más (en una prueba, 745 en vez de 742).

### envio.py

- Los controles negativos automáticos solo se construyen en casos idénticos cuyo disparador casa con más de un
  elemento, o con un campo que viaja en la petición. Si no se puede construir ninguno, sale con 3: escribe uno a mano.
- Si ningún control negativo sale distinto, sale con 3 aunque haya encontrado casos distintos (que ya prueban que
  distingue): el mensaje lo dice; mira esos casos.

### versiones.py

- La fecha de un fichero es una pista: un `git checkout` o una copia la cambian sin cambiar el contenido. Lo que vale es
  el SHA.

## preparador

- **`rutas_flask.py`:** con Postgres o MySQL avisa de los GET que escriben en la base, pero no los deshace. Abre la base
  de trabajo en solo lectura, y SQLite toca igualmente su fichero `-shm`.
- **La copia de una base SQLite en modo WAL** supone que nadie escribe en el origen mientras se copia (la base sembrada
  con el servidor parado).
- **Las herramientas de Django** (`rutas_django.py`, `plantillas_django.py`): con un `--tope-pagina` muy bajo dejan
  conexiones abiertas en una base compartida mientras dura la pasada (87 con 0,02 s; el límite de Postgres suele ser
  100). Con los topes por defecto no pasa. Su salida es igual a la anterior en modo anónimo; con sesión no se probó.
- **Una base por puerto en Postgres:** hay una receta comentada en la plantilla, sin probar.
- **«Sin respuesta» en el sondeo de rutas:** `rutas_django.py` la cuenta como ruta que falla (código 1) y
  `rutas_flask.py` como algo sin medir (código 3). No coinciden.
- **`pruebas_proyecto.py --orden`** lee el resumen de pytest y el de unittest y Django. Con otro ejecutor, sin resumen
  que sepa leer, manda el código de la orden: 1 cuenta como pruebas que fallan, sin saber cuántas, y 0 sale con 3.
  Si el resumen leído no cuenta fallos pero la orden sale con error (un «OK» suelto antes de caerse), también sale con 1.
- **Flask-WTF:** la sesión con token en el HTML se probó con una imitación, no con la extensión.
- **`reconocer.py`:** la lista de enlaces externos se corta en 6 y no ve los `href='…'` con comillas simples.
- **`networkidle`:** un sondeo largo (una petición que el servidor retiene) impide que la página llegue a
  `networkidle`. `comprobar_adaptador.py` y `auditar.py` lo saben llevar (`LISTO`); `capturar.py`, `contraste.py`,
  `anchos.py`, `sondas.py`, `envio.py` y `comprobar_muestra.py` esperan `networkidle` y, con un sondeo largo, pueden
  dar la pantalla por fallida o medirla antes de que pinte. Apaga los sondeos largos en los ajustes de prueba.
