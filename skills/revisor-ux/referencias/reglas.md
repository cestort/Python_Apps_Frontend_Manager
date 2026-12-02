# Reglas del revisor de UX

Cada regla lleva su identificador, su prioridad, cómo se comprueba y la norma que la respalda.

- **A** automática: la da el medidor o una búsqueda en el código.
- **P** en pantalla: se mide sobre la página pintada, en claro, oscuro y a ancho de móvil.
- **J** juicio: se valora sobre capturas y el hallazgo debe señalar la captura y el elemento.

Prioridades: **crítica** (impide leer, entender o manejar; casi todas coinciden con WCAG), **recomendada** (mejora clara y barata) y **opcional** (pulido; se informa solo si se pide una revisión a fondo).

## Color y contraste

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| C1 | crítica | El texto contrasta al menos 4,5:1 con su fondo (3:1 si es grande). El gris de texto secundario también: sobre blanco, no más claro que #767676. | A+P | WCAG 1.4.3 |
| C2 | crítica | El texto de un botón contrasta 4,5:1 con el color del botón; sobre amarillos y claros, texto oscuro. | P | WCAG 1.4.3 |
| C3 | crítica | El estado no se comunica solo con color: va con icono o texto (errores, avisos, selección). | J+A | WCAG 1.4.1 |
| C4 | crítica | Las acciones destructivas van en rojo y el rojo no se usa para acciones corrientes. | A+J | — |
| C5 | recomendada | Cada color significa una sola cosa en toda la aplicación (estados: error, aviso, información, éxito). | J | Nielsen 4 |
| C6 | recomendada | Un solo color de acento para la acción principal; el resto, neutros. El color de marca no tiñe grandes superficies. | P+J | Von Restorff |
| C7 | recomendada | Ni negro puro ni blanco puro en fondos y texto. | A | — |
| C8 | recomendada | Pocos colores y más tonos del mismo: las variaciones salen de una escala, no de colores nuevos. | A+J | — |
| C9 | recomendada | El modo oscuro tiene su propia paleta: colores menos saturados y elevación con superficies más claras, no con sombra. | P+J | Material |
| C10 | recomendada | Las capas se distinguen: una tarjeta o un panel no tiene el mismo tono que su fondo. | P | — |
| C11 | recomendada | Cada estado de un control tiene su tono: reposo, sobre, pulsado, foco y desactivado. | A | WCAG 2.4.7 |
| C12 | opcional | Las superficies grandes de color usan tintes suaves, no el color saturado. | J | — |
| C13 | opcional | Sin degradados, brillos ni destellos decorativos. | J | — |
| C14 | opcional | Texto sobre imagen: lleva velo o degradado detrás para leerse. | P | WCAG 1.4.3 |
| C15 | opcional | Sombras sutiles; ninguna sombra negra y pesada. | A | — |

## Tipografía

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| T1 | recomendada | Los tamaños de letra salen de una escala corta; no hay tamaños sueltos. | A | — |
| T2 | recomendada | Una familia tipográfica (o las definidas en el sistema), con dos pesos para contrastar. | A | — |
| T3 | recomendada | La jerarquía se construye con tamaño, peso, color y espacio; el dato importante es el que más pesa. | J | — |
| T4 | recomendada | Los renglones de texto corrido no pasan de unos 75 caracteres. | P | Bringhurst |
| T5 | recomendada | Mayúsculas sostenidas solo en etiquetas cortas, nunca en frases. | A+P | — |
| T6 | recomendada | Interlineado ajustado en títulos y amplio en el cuerpo (alrededor de 1,5). | A | WCAG 1.4.12 |
| T7 | recomendada | El texto se alinea a la izquierda, con la misma alineación en toda la pantalla; el texto corrido no se centra. | P+J | — |

## Espaciado y composición

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| E1 | crítica | Lo relacionado va junto y lo distinto, separado: el hueco entre grupos es claramente mayor que dentro del grupo. | P+J | Proximidad (Gestalt) |
| E2 | recomendada | Los espacios salen de una escala (múltiplos de 4 u 8); no hay huecos al azar. | A | — |
| E3 | recomendada | Se separa con espacio antes que con líneas; pocos bordes. | J | — |
| E4 | recomendada | Aire suficiente: bloques de texto, tarjetas y secciones no van apretados ni sobrecargados. | J | — |
| E5 | opcional | El espaciado crece con la pantalla: lo que vale en móvil se amplía en escritorio. | P | — |
| E6 | opcional | Un solo radio de esquina en la aplicación; en elementos anidados, el interior es menor que el exterior. | A | — |
| E7 | opcional | Contenido homogéneo en lista o tabla, no en tarjetas. | J | — |
| E8 | opcional | Si hay más contenido al desplazar, se ve asomar. | P | — |
| E9 | recomendada | Menos opciones a la vista y en grupos manejables (unos 7 como mucho). | J | Hick, Miller |
| E10 | recomendada | No se mete cada cosa en su caja: el espacio agrupa y la caja se reserva para lo que debe destacar. | J | — |
| E11 | opcional | Las imágenes de una lista tienen la misma proporción. | P | — |

## Botones y acciones

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| B1 | crítica | Un solo botón principal por pantalla o por diálogo; los demás, visiblemente secundarios. | P | Von Restorff |
| B2 | crítica | El texto del botón dice lo que va a pasar («Borrar 3 ficheros»), no «Aceptar», «Sí» o «Enviar». `B2b`: botón o enlace sin nombre; el nombre lo da el árbol de accesibilidad del navegador (aria-labelledby, el texto de los hijos, el aria-label que pone una ayuda emergente), y un glifo de icono (Font Awesome, Bootstrap Icons) no es nombre. | A+J | Nielsen 2, WCAG 4.1.2 |
| B3 | crítica | El área de clic mide al menos 24×24 px (44×44 en táctil) y es mayor que el icono. | P | WCAG 2.5.8, Fitts |
| B4 | recomendada | Lo seleccionado o activo se distingue de un vistazo (pestaña, fila, opción, menú). | P+J | Nielsen 1 |
| B5 | recomendada | Lo que se puede pulsar lo parece (tarjetas, filas, iconos). | J | — |
| B6 | opcional | En un botón, el relleno lateral es aproximadamente el doble que el vertical. | A | — |
| B7 | opcional | La acción principal está donde termina la lectura y cerca de lo que afecta. | J | Fitts |
| B8 | crítica | Un diálogo de confirmación dice qué va a pasar y qué se pierde, con el verbo de la acción en el botón. | A+J | Nielsen 5 |
| B9 | recomendada | En un par de botones, la acción principal va a la derecha y cancelar a la izquierda; las etiquetas, en un renglón. | P | — |
| B10 | crítica | Todo lo que se pulsa con el ratón se alcanza y se activa con el teclado (un `div` con `onclick` sin rol ni `tabindex` no). El medidor ve `onclick`, `@click`/`x-on:click` (Alpine), `v-on:click`, `addEventListener` y jQuery (propio o delegado con selector). Dos **avisos a confirmar**, que no son hallazgos ni cuentan en sus cifras (salen aparte, en «avisos»): `B10b`, cursor de mano sin control ni manejador propio con un ancestro o `document` que escucha clics (un oyente delegado probable; en una prueba acertó 13 de 85), y `B10c`, algo que se pulsa con un control enfocable dentro (la fila con su enlace: en una prueba, los 270 casos llevaban al mismo destino). Un aviso solo pasa a hallazgo si se prueba con el teclado que la acción no se alcanza. | A | WCAG 2.1.1 |

## Formularios

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| F1 | crítica | Todo campo tiene una etiqueta visible y fija, encima del campo; el texto de ejemplo no hace de etiqueta. El medidor separa las causas, que se arreglan distinto: `F1d` etiqueta visible sin unir (falta `for`), `F1c` solo texto de ejemplo, `F1` nada, `F1e` casilla u opción sin nombre, `F1b` nombre accesible sin etiqueta a la vista: `aria-label`, `title` o una etiqueta que existe pero no se ve (`visually-hidden`, `sr-only`, fuera de la pantalla). Esconder la etiqueta no arregla F1: el caso pasa a `F1b` con `etiqueta_no_visible`. En un campo de búsqueda, el nombre solo para el lector de pantalla es la práctica habitual: cuenta como exento con motivo «búsqueda», no desaparece. | A | WCAG 3.3.2, 1.3.1 |
| F2 | crítica | Un error dice qué ha pasado, dónde y cómo arreglarlo, junto al campo. | J+A | WCAG 3.3.1, 3.3.3 |
| F3 | recomendada | El campo de búsqueda dice qué se puede buscar. | A | — |
| F4 | recomendada | Una sola opción: botones de radio; varias: casillas. Hasta 5 opciones se muestran todas; desde 6, desplegable. | A | — |
| F5 | recomendada | Una lista larga se puede buscar escribiendo, además de recorrerla. | A | — |
| F6 | recomendada | Formularios en una columna, con etiquetas y campos alineados a la izquierda. | P | — |
| F7 | recomendada | Se dice qué campos son obligatorios y cuáles opcionales, con palabras; no se confía solo en el asterisco. | A | — |
| F8 | recomendada | El formato esperado se enseña o se impone (fechas, teléfonos). | J | WCAG 3.3.2 |
| F9 | opcional | El ancho del campo se corresponde con lo que se espera escribir. | P | — |
| F10 | opcional | Un formulario largo se parte en pasos y enseña el avance. | J | Zeigarnik |
| F11 | opcional | El campo de contraseña permite verla. | A | — |
| F12 | opcional | No se trocea un dato en varios campos (nombre, teléfono). | J | — |
| F13 | recomendada | La ayuda y el error de un campo van debajo del campo y a la vista, no en una ventanita emergente. | J | WCAG 3.3.1 |
| F14 | recomendada | El borde de un campo se distingue del fondo (3:1). | P | WCAG 1.4.11 |
| F15 | recomendada | Cada campo usa su tipo (correo, teléfono, fecha, número) para que el navegador y el móvil ayuden. | A | WCAG 1.3.5 |
| F16 | opcional | En un desplegable, las opciones más usadas van arriba. | J | — |
| F17 | opcional | Sin botón «Borrar todo» en formularios de alta: es fácil perder lo escrito. | A | Nielsen 5 |

## Respuesta y estados

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| R1 | recomendada | Toda acción da señal visible antes de 0,4 s. | P | Doherty |
| R2 | recomendada | En esperas de más de un segundo, un esqueleto con la forma del contenido en lugar de un indicador giratorio. | A+J | — |
| R3 | recomendada | Las animaciones duran entre 150 y 300 ms, con aceleración suave, y se apagan con «movimiento reducido». | A | WCAG 2.3.3 |
| R4 | opcional | Las animaciones responden a una acción del usuario; nada se mueve por su cuenta en cada sección. | J | — |
| R5 | crítica | Cada pantalla tiene diseñados sus estados: vacío, cargando, error y hecho. | A+J | Nielsen 1 |
| R6 | recomendada | Un estado vacío dice por qué está vacío y ofrece la primera acción. | J | — |
| R7 | recomendada | Una página de error (404, sin permiso) dice qué ha pasado y adónde ir. | J | Nielsen 9 |
| R8 | recomendada | Un fallo no se calla: si una petición falla, la pantalla lo dice (no se queda en «Cargando…» ni en blanco). | A+J | Nielsen 1, 9 |
| R9 | recomendada | Lo que se oculta según el estado se oculta de verdad: `x-show` (Alpine) o `v-show` (Vue) no van sobre un elemento con una clase de visualización con `!important` (`d-none`, `d-xl-inline`… de Bootstrap, `!block` de Tailwind), porque su `display:none` en línea pierde y el elemento se ve cuando no toca (una insignia «0»). Arreglo: las clases en un envoltorio y `x-show` en el hijo, o `x-show.important`. Se prueba con el estado vacío y con datos. | A+P | — |

## Navegación e iconos

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| N1 | recomendada | Un solo juego de iconos y un solo estilo; un tamaño y un grosor de trazo por grupo; el relleno indica el estado activo. | A+J | — |
| N2 | recomendada | Las funciones poco evidentes llevan icono y texto, no solo uno de los dos. | P | Nielsen 6 |
| N3 | recomendada | La aplicación se comporta como las que el usuario ya conoce; mismo patrón, mismo aspecto en todas las pantallas. | J | Jakob, Nielsen 4 |
| N4 | opcional | Lo más usado va en los extremos de la navegación. | J | Posición serial |
| N5 | opcional | La ayuda emergente de un icono dice qué hace y su atajo de teclado. | A | — |
| N6 | recomendada | Paginación cuando hay que situarse o comparar; desplazamiento sin fin solo para explorar. | J | — |
| N7 | recomendada | La navegación principal tiene pocos destinos por nivel (de 5 a 8); lo demás se agrupa. | P+J | Hick |
| N8 | recomendada | La navegación marca dónde estás, también para el lector de pantalla (`aria-current="page"` en el enlace de la página actual). No cuentan `href="#"`, `href="#pestaña"`, las anclas dentro de la misma página ni lo que abre pestañas, menús o diálogos (`data-bs-toggle`, `role=tab`). | A | WCAG 1.3.1, 2.4.8 |

## Cuadros de mando y cifras

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| D1 | recomendada | Una cifra manda en cada panel; no todas con el mismo peso. | J | — |
| D2 | recomendada | Una cifra va con su comparación (periodo anterior, tendencia). | J | — |
| D3 | recomendada | Las series de un gráfico se rotulan sobre la propia línea, sin obligar a ir a la leyenda. | J | — |
| D4 | recomendada | Las cifras se redondean a lo que importa. | A+J | — |
| D5 | recomendada | Las cifras grandes llevan el separador de miles del idioma de la interfaz, no «1240». Cuál es depende del idioma: 1 240 o 1.240 en español, 1,240 en inglés, 1 240 en francés. Lo que el medidor detecta es la cifra de cinco o más dígitos sin ninguno; un separador de otro idioma («1,240» en una interfaz española) se mira en captura. | A | CLDR |

## Texto de la interfaz

| Id | Prioridad | Regla | Comprobación | Ancla |
|---|---|---|---|---|
| X1 | recomendada | Lenguaje de persona, no de sistema: frases que conectan la etiqueta con el dato. | J | Nielsen 2 |
| X2 | opcional | El texto dice lo que la cosa hace; sin eslóganes, sin emojis en títulos y sin cifras sin fuente. | J | — |

## Lo que no es una regla

No se informa como defecto, aunque aparezca en guías populares:

- técnicas de persuasión (escasez, urgencia, prueba social, recompensa variable);
- modas visuales (3D, titulares animados, vidrio, neobrutalismo, cuadrículas «bento»);
- medidas de barras de navegación de móvil nativo, salvo que el proyecto sea una app móvil;
- deslizadores en lugar de campos, o quitar los verbos de las etiquetas.
