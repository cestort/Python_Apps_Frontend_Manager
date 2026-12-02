# Oficio: cómo se imprime un estilo en el código

Reglas para llevar una ficha de estilo al CSS y a las plantillas sin romper nada. Salen de un piloto real (el vidrio
de un panel Django, 28-11-2026: tres hojas, nueve pantallas, 412 capturas) y de las referencias de oficio de diseño que
merecen la pena. La ficha del proyecto manda sobre estas reglas, salvo las marcadas como **prohibición**.

## Material y variables

**O1 · Una receta por material.** Si varias piezas comparten un aspecto (vidrio, papel, metal, tarjeta), la receta
va **una vez**: una regla con la lista de piezas que pinta cuerpo, filete, esquinas, desenfoque, brillo y sombra.
Cada pieza solo cambia las variables que la distinguen (`--material-radio`, `--material-caida`…). Copiar la receta
en cada pieza es la deuda más común; se detecta buscando el mismo `backdrop-filter` o el mismo `box-shadow` repetido.

**O2 · Una variable por intención, no por valor.** Se promueve a variable lo que se repite tres o más veces con la
misma intención, o lo que la ficha nombra. Un valor único de una pieza se queda en su regla. Dos piezas iguales con
propósitos distintos no comparten variable.

**O3 · Los colores, solo en variables.** Ningún color escrito a mano en una regla. Excepción: el negro o blanco
translúcido de una sombra es geometría, aunque mejor también como variable si se repite. Si el proyecto tiene
pruebas de estilo, este es el primer fallo que dan.

**O4 · Un interruptor por pantalla.** Una pantalla entra en el estilo con una sola marca: un atributo en `<html>` (o
en el contenedor del módulo, si el estilo es de una parte) puesto por un bloque de su plantilla. No en `<body>` por
defecto: ver O35. No listas de pantallas dentro de los selectores (`:is(body[data-x=a], …, body[data-x=i])`): cada
pantalla nueva obliga a tocar todos los selectores y alguno se olvida.

**O5 · Especificidad: no la cambies sin querer.** `:is(a, b)` toma la especificidad del más fuerte de la lista;
`:where()` vale cero. Al agrupar piezas en la regla del material:
- con `:is()`, solo si todos los miembros pesan lo mismo;
- si pesan distinto, una lista de selectores separados por comas: cada uno conserva el suyo;
- comprueba que las variantes (aviso, activo, error) siguen ganando a la receta: van después y pesan igual o más.
Una consolidación bien hecha no cambia ningún píxel; si cambia, casi siempre es esto.

**O6 · Los temas que tenga, siempre los dos si tiene dos.** Cada color con su valor claro y oscuro (`light-dark()`,
o la convención del proyecto). Se prueba en los dos. Un estilo de un solo tema (una sala en penumbra: solo oscuro) es
válido si se declara: la ficha lo dice, el adaptador pone `TEMAS`, y se mide solo ese tema. Si el proyecto tiene varias paletas o estilos además del material, el material se prueba con
todas y no lleva colores de marca escritos a mano: los toma de las variables de la paleta.

## Contraste

**O7 · Mínimos.** Texto: 4,5:1. Letra grande (24 px, o 18,66 px en negrita): 3:1. Lo que no es texto pero hay que
ver (iconos que significan algo, borde de un campo, anillo de foco): 3:1.

**O8 · Sobre vidrio, degradado o imagen, se mide sobre el fondo real.** Una cifra calculada sobre el color medio
engaña: el fondo cambia con lo que pasa por detrás. Mide con `herramientas/contraste.py` y usa el peor caso. En una
barra fija de vidrio, el peor caso está con la página desplazada (contraste.py la barre en varias posiciones): en
una aplicación Flask, arriba 8–13 y al final 2,00 en oscuro. Los iconos sin texto también se miden (3:1): un `text-white` pensado
para una banda oscura es invisible sobre vidrio claro. Vale también para los **bordes de los campos** (3:1): un filete blanco
translúcido sobre vidrio claro casi desaparece (en la prueba de Almacén Norte, 1,2:1). Un campo sobre vidrio
necesita un filete oscuro translúcido o un fondo que lo separe.

**O8b · Los enlaces de color sobre vidrio claro pierden contraste.** El vidrio aclara el fondo: un acento que daba
4,6:1 sobre blanco puede bajar de 4,5:1. Mídelo y, si baja, una variable de enlace sobre vidrio algo más oscura.

**O9 · La jerarquía de tintas no se invierte.** Si un nivel de tinta (texto secundario, etiquetas) sube para llegar
al mínimo, revisa los de arriba: un nivel «más apagado» no puede quedar más oscuro que el anterior. Si dos niveles
quedan casi iguales, distingue con tamaño, peso o espaciado, no con más transparencia.

**O9b · Si el material baja el texto secundario, la tinta se deriva de la paleta.** Dentro del material, el texto
apagado se acerca un poco al principal con `color-mix(in srgb, var(--suave) 80%, var(--texto))` en vez de un color
nuevo: cumple O3 y O6 y sigue a las otras paletas. Caso: vidrio de un panel Django (29-11-2026), etiquetas en claro de 4,6 a
4,36 sin la tinta y por encima de 5 con ella.

**O10 · Texto secundario sobre una superficie de color: del tono de esa superficie,** nunca un gris neutro que se
ensucia.

## Color con significado

**O11 · Se conserva siempre.** Estados, alertas, selección, series de datos, el punto de «en vivo»: el estilo no los
apaga ni los recolorea. Las paletas de datos validadas no se tocan (el adaptador las nombra).

**O12 · Barrita en vez de borde ancho.** Si un borde lateral de color se curvaría con el radio, va como barrita de
3 px pegada al borde. **Prohibición:** bordes laterales de color de más de 1 px como adorno en tarjetas, avisos o
filas.

**O25 · Color con significado que el material deja por debajo del mínimo: píldora, nunca otro color.** Si un texto
de color con significado iba justo (por ejemplo, 4,67:1) y cae bajo el mínimo solo por el material de detrás, se le
da su propio fondo sólido (el del panel, en forma de píldora) o se deja esa pieza fuera del material. No se
recolorea: la paleta es de otro. Caso: niveles de alerta y aviso sobre el vidrio de un panel Django (29-11-2026), ROJO en
oscuro de 4,32 a 4,67 con la píldora.

## Profundidad, material y movimiento

**O13 · El vidrio es un efecto, no un adorno.** Necesita algo detrás que esmerilar (un fondo con formas suaves) y un
motivo (capas que flotan sobre el contenido). En contenido denso, la versión suave: menos brillo, sombra corta.

**O14 · Sombras con desplazamiento y desenfoque.** Nada de halos de color sin desplazamiento como adorno, ni sombras
duras (`4px 4px 0`) salvo que la ficha las pida.

**O15 · Prohibición: texto con degradado.** El énfasis va con peso o tamaño.

**O16 · Movimiento con variables.** Una curva y pocas duraciones, como variables. `prefers-reduced-motion` siempre.
No se añade animación para que se note el cambio.

## Lo que se suele olvidar

**O17 · Las piezas del navegador también llevan el estilo:** anillo de foco, selección de texto, barras de
desplazamiento, cursor de texto, subrayado de enlaces, cifras tabulares en tablas. Se tematizan desde la paleta.

**O18 · Estados de cada pieza nueva:** normal, encima, foco, pulsado, desactivado, cargando, vacío, error.

**O19 · Pantallas de trabajo (paneles, listados, formularios):** el estilo aporta letra, paleta, densidad y un gesto
propio. No cambia la navegación ni los controles estándar: un botón sigue pareciendo un botón y una tabla, una tabla.

**O20 · Iconos de una sola familia,** mismo trazo y tamaño. **Prohibición:** emojis o glifos sueltos haciendo de
icono.

**O21 · Dónde no.** Lienzos que se exportan (gráficos con el fondo del informe), piezas de otra persona en curso y
plantillas con su propio `<style>` no heredan el estilo. Se listan en la ficha y no se tocan.

## Verificar

**O22 · Una consolidación se demuestra con píxeles.** Capturas de todas las pantallas antes y después, con las
animaciones apagadas (`capturar.py --sin-animaciones`); `comparar.py` debe dar cero cambios. Las pantallas con dibujo
por JavaScript (partículas, grafos de fuerzas, gráficos, barras de progreso) cambian entre dos capturas del mismo
código: captura el antes dos veces y pásalo con `--ruido`.

**O23 · Un cambio visible se enseña.** Lámina antes | después (`lamina.py`) de lo que cambia, en los dos temas, con
el contraste medido. La persona decide; tú no das por bueno un cambio de aspecto.

**O24 · El arnés también puede estar roto.** Si una pantalla no se pinta, arregla el contexto de prueba (en la copia)
y dilo; no dejes la pantalla sin verificar en silencio.

## Aprendido en otros proyectos

**O26 · Sacar un `<style>` a una hoja conserva la cascada solo si el `<link>` va en el mismo sitio** que el
`<style>`. Si la hoja va al `<head>` y el bloque estaba al final, cambia qué regla gana. Caso: consolidación del Centro de
operaciones de una herramienta de operador (29-11-2026), 0 píxeles con el `<link>` en el mismo sitio.

**O27 · Un estilo portátil no fija el tamaño de letra en `rem` si su clase va en `<html>` o en el contenedor:** el
`rem` lo pone el documento que lo adopta. Usa variables de tamaño propias del estilo, calculadas desde las suyas.

**O28 · El velo de selección baja el texto secundario.** Un velo del acento al 22 % sobre la fila elegida puede dejar
el texto apagado por debajo de 4,5:1. Mide la fila elegida, no solo la normal.

**O29 · Una muestra del catálogo abierta con `file://` no puede precargar fuentes** (`<link rel=preload>` falla por
origen): carga las fuentes con `@font-face` y rutas relativas, y comprueba en `comprobar_muestra.py` que cargaron.

**O30 · Una variable redefinida en `<body>` o en `:root` llega a todo lo que cuelga de ellos:** modales, menús
desplegables, avisos emergentes y barras fijas, que suelen montarse fuera del contenedor del módulo. Si el estilo es
para una zona, redefine en la zona (`.main-content`, la superficie del estilo) o declara que llega a esas piezas, y
ábrelas en las capturas (`capturar.py --abrir`). Caso: vidrio en el panel principal de una herramienta de
operador (29-11-2026); la ficha decía «modales excluidos» y la tinta apagada nueva llegaba a modales, menús y avisos.

**O31 · Un selector del estilo que reposiciona una pieza pisa las media queries de la plantilla.** Si la plantilla
pone `left: 0` por debajo de 992 px y el estilo pone `left: var(--x)` sin media query, el estilo gana a todos los
anchos. Pon el reposicionamiento en los mismos cortes que la plantilla y barre los anchos de corte
(`capturar.py --anchos auto`). Caso: el mismo; la barra de selección salía cortada a 390 px y desplazada entre 861 y
992.

**O32 · Sobre un material translúcido, el medidor puede quedarse ciego, y la ceguera parece mejora.** Una regla que
necesita el color de fondo (texto blanco sobre color) no se evalúa sobre un vidrio. Si el recuento baja, mira los «no
evaluables» antes de llamarlo mejora. Caso: el mismo; 36 de 37 «casos que desaparecen» eran de C7 sin evaluar.

**O33 · Las superposiciones van opacas.** Un modal, un menú desplegable o un aviso emergente se pintan encima de
todo, y muchas veces sobre un velo oscuro (el de los modales de Bootstrap). Un material translúcido ahí se vuelve
gris y deja pasar lo de detrás: el texto apagado de un modal de vidrio oscuro sobre fichas verdes dio 2,54 y opaco
7,29. La variante de la superposición conserva la forma del material (radio, filete, brillo, sombra larga) con el
cuerpo sólido del panel y sin `backdrop-filter` (en cristal: `.vd-lamina--opaca`). Mídela sobre el velo, con
contenido detrás. Caso: cristal en una aplicación Flask con Bootstrap (29-11-2026); el título de la página se leía a través del modal y las pestañas
del reto bajaban a 3,13.

**O34 · Un `backdrop-filter` dentro de otro no esmerila la página.** El desenfoque de fondo de un elemento solo ve lo
que pinta su raíz de fondo: si un antepasado ya tiene `backdrop-filter` (o `filter`, `opacity` < 1, `mask`…), el hijo
esmerila lo de dentro de ese antepasado, no la página. Un menú que cuelga de una barra de vidrio sale transparente sobre
lo de detrás. O lo montas fuera (en `<body>`) o va opaco (O33). Caso: el menú de idioma de esa aplicación en la barra de cristal.

**O35 · El interruptor va en `<html>`, y antes se buscan las etiquetas literales en las pruebas.** Un atributo nuevo
en `<body>` cambia el texto `<body>` de todas las páginas, y hay pruebas que lo buscan literal
(`assert "<body>" in r.get_data(as_text=True)`): fallan, o peor, una comprobación de «no aparece» que corta la
respuesta por `<body>` pasa en vacío. Pon el interruptor en `<html>` (las reglas cuelgan de `[data-x] > body …`), o
en el contenedor del módulo. Antes del primer cambio, busca `"<body` y `"<html` en las pruebas, y córrelas **justo
después** de poner el interruptor. Caso: la misma aplicación Flask (29-11-2026), una prueba de visibilidad rota por `<body
data-cristal>`; se supo 50 minutos después, al final.

**O36 · Inversión claro/oscuro: cambia `color-scheme` en la pieza y vuelve a pedir `color`.** Si las superficies y la
tinta van en `light-dark()` dentro de variables sin registrar, la variable se resuelve donde se usa: basta poner el
esquema contrario en la pieza invertida para que todo lo de dentro (tinta, botones, campos, avisos) se invierta, sin un
segundo juego de variables. Dos trampas: la propiedad `color` se hereda **ya resuelta**, así que cada superficie
invertida tiene que volver a declarar `color: var(--tinta)`; y las sombras dependen de la página, no de la pieza, así
que no van en `light-dark()` (si no, una tarjeta oscura sobre página clara se lleva la sombra del tema oscuro): van
en variables que cambian con el tema de la página. Caso: estilo `grafito` del catálogo (01-12-2026).

**O37 · Las reglas de elemento de un estilo van en `:where()`.** Un `.x a { color: inherit }` pesa (0,1,1) y gana a
`.x-boton` (0,1,0): un botón que es un enlace (`<a class="x-boton">`) pierde su letra. En la tarjeta invertida de la
muestra de `grafito` (01-12-2026), «Revisar ahora» salió blanco sobre blanco. Con `:where(.x) a` (0,0,1) gana la
clase del botón. Vale para todo lo que el estilo pone a etiquetas sueltas (`a`, `button`, `input`, `table`).

**O38 · Un título con interlineado muy apretado tapa lo de encima.** Con `line-height` por debajo de la altura de la
fuente (1,02 en una grotesca negra), la caja del texto sobresale unos 9 px por arriba y por abajo: el navegador la usa
para el clic y los medidores la ven encima de la ceja, que queda «tapada» y sin medir (en la muestra de `grafito`,
01-12-2026, la ceja de la cabecera salió como no evaluable en `auditar.py` y no apareció en `contraste.py`). Deja un
margen de al menos la mitad de esa diferencia entre el título y lo que tiene encima, y comprueba con
`elementFromPoint` en las cuatro esquinas de la pieza de arriba.

**O39 · Si el proyecto compila su CSS, se compila: el compilado no se escribe a mano.** Con Sass, gulp, webpack o
similar, el CSS que sirve la página es un producto. Si cambias la fuente y copias «lo mismo» a mano en el compilado,
lo que mides es tu copia, no lo que dará la compilación: la siguiente compilación del dueño puede cambiar el aspecto
sin que nadie lo haya medido. Antes de cambiar nada, mira `COMO_ARRANCAR.md` (el preparador apunta si hay compilación,
con qué orden y si quedó instalada): el cambio va en la fuente, se compila con la orden del proyecto y se mide lo
compilado. Si no se puede compilar en la máquina, dilo en el informe como decisión de la persona («compilado escrito a
mano: hay que compilar y volver a medir») y no lo des por terminado. Caso: cristal en una aplicación Django con
Bootstrap compilado por gulp (02-12-2026): sin Sass ni gulp instalados, se cambiaron los `.scss` y se escribió a mano
el mismo cambio en el `app.css` compilado, sin poder comprobar que la compilación da lo mismo.
