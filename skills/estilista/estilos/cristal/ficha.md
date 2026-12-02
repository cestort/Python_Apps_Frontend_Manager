# Estilo: cristal

Láminas de vidrio esmerilado sobre un fondo de formas suaves, para paneles y aplicaciones de trabajo. Estado:
**probado** (en producción en un panel Django desde noviembre de 2026).

Ficheros:
- `cristal.css`: implementación de referencia, con las variables `--vd-*` y las clases `.vd-*`;
- `muestra.html`: una pantalla de ejemplo con datos inventados;
- `muestra_claro.png` y `muestra_oscuro.png`: capturas de esa muestra.

## 1. Identidad

Superficies de vidrio que flotan sobre formas suaves y quietas.

**Monocromo.** El vidrio y la tinta no llevan color. El color solo aparece cuando significa algo: estado, nivel,
acento o selección.

Hay dos intensidades, nunca más:
- **Armazón**, para las barras lateral y de arriba. Es más presente: cantos con grosor, brillo especular arriba y
  sombra larga.
- **Lámina**, para tarjetas, cifras y fichas del contenido. Es más apagada: casi transparente, filete fino, brillo
  leve y sombra corta.

Evita la refracción exagerada, los brillos que compiten con los datos y el vidrio sin nada detrás.

## 2. Materiales

Los valores van en claro / oscuro. Todos son blanco con transparencia, salvo los perfiles y las sombras.

| Propiedad | Armazón (`--vd-a-*`) | Lámina (`--vd-l-*`) |
|---|---|---|
| Cuerpo | `.34 / .03` | `.52 / .035` (al pasar: `.70 / .06`) |
| Canto lateral · centro · tapa | `.50/.055` · `.18/.005` · `.30/.025` (degradados) | — |
| Filete | `.85 / .16` | `.85 / .09` (al pasar: acento al 30 % / blanco `.20`) |
| Perfil exterior | `rgba(31,35,40,.08)` / ninguno | `rgba(31,35,40,.07)` / ninguno |
| Brillo | `.95 / .20` arriba, `.55 / .07` en los lados | `.9 / .06` arriba |
| Sombra | `rgba(31,35,40,.10) / rgba(0,0,0,.32)`, `0 18px 50px` | `rgba(31,35,40,.07) / rgba(0,0,0,.28)`, `0 6px 20px` (cifra: `0 4px 14px`) |
| Desenfoque | 12 px + `saturate(140%)` | 14 px + `saturate(130%)` |
| Radio | 26 px (panel), 20 px (barra de arriba) | 16 px tarjeta, 14 px cifra, 12 px selector |

**Receta.** Cada pieza de vidrio usa la misma receta: cuerpo, filete, radio, desenfoque y sombras. Las variantes
solo cambian variables (`--vd-cuerpo`, `--vd-radio`, `--vd-caida`). Si no hay `backdrop-filter`, el cuerpo pasa a
casi opaco.

| Pieza menor | Valores |
|---|---|
| Cuadro de icono (32 × 32, icono 16) | `.55 / .06`, filete `rgba(31,35,40,.10) / rgba(255,255,255,.12)`, radio 10 |
| Pastilla (botón neutro, chip) | `.78 / .14`, filete `.14 / .30`, radio 10 |
| Activo | cuadro **sólido**: oscuro con icono claro en claro, al revés en oscuro. Nunca color |
| Segmento elegido | `.95 / .13` con sombra corta |
| Surco (carril hundido) | `rgba(31,35,40,.10) / rgba(0,0,0,.34)` |
| Separador | degradado que se desvanece por los dos extremos |

### Superposiciones: lámina opaca (O33, O34)

Modales, menús desplegables y avisos emergentes **no son de vidrio**: llevan `.vd-lamina--opaca`, con la forma de la
lámina (radio, filete, brillo, sombra larga `0 18px 44px`) y el cuerpo **sólido** del panel, sin `backdrop-filter`.

- **Sobre el velo de un modal** (Bootstrap pone `rgba(0,0,0,.5)` detrás), el vidrio claro se vuelve gris y el
  oscuro deja pasar lo de detrás. Medido con `contraste.py` sobre un modal encima de fichas verdes y el velo
  (`b5_estilista/pruebas/contraste/o33/`):

  | Texto del modal | Vidrio (`--aviso`, claro / oscuro) | Opaca (claro / oscuro) |
  |---|---|---|
  | título | 9,71 / 5,10 | 15,80 / 14,64 |
  | texto apagado | 4,58 / **2,54** | 7,46 / 7,29 |

  En una aplicación Flask con Bootstrap (29-11-2026), el modal de vidrio dejaba leer el título de la página a través y las pestañas del reto
  bajaban a 3,13.
- **Un menú dentro del armazón no esmerila** (O34): un `backdrop-filter` dentro de otro elemento con
  `backdrop-filter` solo ve lo que pinta ese elemento, no la página. Un menú de idioma colgado de la barra de
  vidrio, salía transparente sobre la tabla.
- Si el dueño quiere vidrio en una superposición, que sea **fuera del armazón** (montada en `<body>`), con el cuerpo
  `.94` o más y medida sobre el velo y con contenido detrás. Por defecto, opaca.

## 3. Fondo

Sin fondo, el vidrio es una tarjeta gris. Detrás del contenido hay tres formas radiales fijas
(`background-attachment: fixed`) sobre el color de página:
- dos del tono del acento, al 11 % y al 7 % en claro;
- una gris azulada.

Salen del acento del proyecto, así que siguen a su paleta. Son suaves y quietas: no se animan ni compiten con los
datos.

## 4. Tinta

| Nivel | Claro | Oscuro | Uso | Contraste medido (peor caso) |
|---|---|---|---|---|
| Tinta 1 | `rgba(18,22,30,.92)` | `rgba(255,255,255,.92)` | texto principal | ≥ 9 |
| Tinta 2 | `.78` | `.80` | enlaces de la navegación | 8,4 / 9,9 |
| Tinta 3 | `.66` | `.62` | miga, iconos | 5,7 / 6,5 |
| Tinta 4 | `.62` | `.54` | etiquetas de grupo, en versalitas espaciadas | 4,9 / 5,4 |
| Apagado sobre lámina | `color-mix(--suave 80 %, --texto)` | igual | texto secundario del contenido | 6,7 / 6,2 |

Medido con `contraste.py` sobre los píxeles reales de `muestra.html` (Chromium, 1280 × 800): 42 firmas y ninguna bajo
el mínimo. En un proyecto real hay que volver a medir. Con el vidrio, el contraste cambia con lo que pasa por
detrás.

- La tinta 4 llegó a quedar cerca de la 3 al subirla. La etiqueta de grupo se distingue por las versalitas
  espaciadas (`.2em`, 11 px), no por ser más clara (O9).
- **El texto apagado del contenido** se acerca un quinto al principal dentro de la lámina (O9b). Sin eso, el vidrio
  lo baja de 4,5:1 en claro.
- **Tipografía propia:**
  - versalitas espaciadas en las etiquetas de grupo (`.2em`), los títulos de tarjeta (`.12em`) y las etiquetas de
    cifra (`.1em`);
  - la marca, a `.3em`.

## 5. Color con significado

Se conserva siempre (O11). El vidrio no lo apaga ni lo recolorea.

- **Barrita** (`.vd-marca`): 3 × 22 px, radio `0 3px 3px 0`, pegada al borde izquierdo. Sustituye al borde lateral
  de color, que se curvaría con el radio (O12).
- **Píldora** (`.vd-pildora`): el texto de color con significado lleva su propio fondo sólido, el del panel, y
  conserva el contraste que tenía sin vidrio (O25). En la muestra, 4,9–5,4 en claro y 5,2–6,9 en oscuro.
  - Siempre con punto o icono y texto: el color solo no distingue niveles cercanos.
- **Activo:** cuadro sólido, nunca un color.
- Botones primario y de peligro: se quedan sólidos. Solo los neutros pasan a pastilla.
- Las paletas de datos (series de gráficos, niveles validados) no se tocan.

## 6. Movimiento

| Qué | Valor |
|---|---|
| Curva | `cubic-bezier(.2, .8, .2, 1)` |
| Pasar el ratón (fondo, filete) | .15 s |
| Tarjeta enlace | sube 1 px |
| Plegar una barra lateral | .42 s; los textos se apagan en .12 s antes de que el panel los corte y vuelven en .26 s, con 20 ms por fila |
| `prefers-reduced-motion` | sin transiciones ni desplazamientos |

## 7. Dónde sí y dónde no

**Sí:**
- pantallas de trabajo con barras (paneles, listados, fichas, formularios);
- las barras **del ámbito adoptado** siempre: en toda la aplicación, las de la aplicación; en un solo módulo, las del
  módulo (ver «Adoptarlo en un solo módulo»);
- el contenido pantalla a pantalla, con un interruptor por pantalla.

**Texto sobre una barra fija de vidrio:** el contenido pasa por debajo al desplazar. Se mide desplazado, no solo
arriba (`contraste.py` lo barre en varias posiciones). En una prueba, en oscuro, los enlaces de la barra daban 8–13 arriba y
**2,00** con la página al final, sobre las fichas verdes de los elementos completados: si pasa, sube el cuerpo del armazón en
oscuro o dale un velo propio a la barra.

**No:**
- lienzos que se exportan (gráficos que salen con el fondo de un informe): solo se les ajustan las esquinas;
- documentos e informes para imprimir;
- pantallas que imitan otro medio (un periódico, una red social), que tienen su propia identidad;
- catálogos de color: las muestras deben verse sobre fondo liso;
- plantillas con su propio `<style>`;
- cualquier pieza donde el color de fondo signifique algo.

**Coste:** `backdrop-filter` en listados largos (decenas de láminas por página) puede costar fotogramas en equipos
modestos. Mídelo en un navegador real antes de ponerlo en un listado.

## Cómo adoptarlo en un proyecto

1. Mapea la paleta del proyecto a `--vd-texto`, `--vd-suave`, `--vd-pagina`, `--vd-panel`, `--vd-acento` y los colores
   con significado (`--vd-aviso`, `--vd-peligro`, `--vd-ok`).
2. Si el proyecto tiene sus propias clases (`.card`, `.kpi`…), lleva la **receta** de la lámina a esas clases en una
   sola regla de material, con la lista de piezas. Si no, usa las clases `.vd-*` tal cual.
3. Pon un interruptor por pantalla y enciéndelo pantalla a pantalla. **Va en `<html>`, no en `<body>`** (O35): un
   atributo (`<html data-cristal>`, por un bloque de la plantilla base: `<html{% block cristal %}{% endblock %}>`) y
   las reglas cuelgan de `[data-cristal] > body …`. Muchas pruebas de proyecto buscan la etiqueta literal
   (`"<body>" in respuesta`): en una prueba, `<body data-cristal>` rompió una prueba de visibilidad y dejó pasar en vacío
   las comprobaciones de «no aparece». Antes de elegir, busca en las pruebas `"<body"` y `"<html"`; si las dos
   etiquetas se buscan literales, usa el contenedor de la aplicación.
4. Las superposiciones (modales, menús, avisos emergentes) con `.vd-lamina--opaca` (O33, O34).
5. Escribe la **ficha del proyecto** (`referencias/ficha.md`): dónde se aplica, qué queda fuera, criterios del dueño
   y deuda.
6. Verifica como en todo «aplicar»: capturas, `contraste.py` y `regresiones.py` antes y después, revisor-ux y el
   verificador. Corre las pruebas del proyecto **justo después del primer cambio** (el interruptor), no al final.

### Adoptarlo en un solo módulo

Cuando el dueño quiere el cristal solo en una parte (un módulo con su propia base o subnavegación), «las barras
siempre» se lee «las barras **del módulo**»:

- **Barras:** el armazón va en la barra propia del módulo (su subnavegación, su cabecera). Las barras globales de la
  aplicación (la lateral, la banda de arriba) **no** se tocan: no son del módulo y cambiarían todas las pantallas.
- **Variables:** se definen en el contenedor del módulo (`.modulo`, la superficie del estilo), nunca en `:root`,
  `<html>` ni `<body>` (O30): desde ahí llegarían a todo.
- **Fondo de formas:** en el contenedor del módulo, sin `background-attachment: fixed` sobre `<body>`: las formas
  se quedan dentro del módulo.
- **Interruptor:** en el contenedor del módulo (una clase o un atributo de su plantilla base), no en `<html>`.
- **Superposiciones del módulo** (sus modales, menús y avisos): se montan fuera del contenedor, colgando de
  `<body>`, y no heredan sus variables. O las dejas como están, o les das una clase propia con la lámina opaca y las
  declaras dentro del cambio (`alcance.py --dentro modales`) para que se capturen abiertas.
- **Comprueba el límite:** `alcance.py --fuera barras` (o `--dentro …` con lo que sí entra) y capturas de pantallas
  de fuera del módulo, que deben salir iguales al píxel.
- **Si el documento de diseño prohíbe temas por módulo** (por ejemplo, «no crear un tema propio por módulo»), el
  cristal en un módulo **choca** con él: lo decide el dueño antes de aplicar (`diseno.py`).

## Probado

- **Panel de trabajo Django** (noviembre de 2026): en producción en una parte de las pantallas y aplicado al resto en
  una copia.
  - Lo que enseñó: la tinta apagada sobre la lámina (O9b), la píldora (O25), la barrita (O12) y que el vidrio
    empeora un poco el borde de los campos. Ese borde se arregla aparte, en la paleta.
- **Frontend de prueba** con datos inventados: consolidado con 0 píxeles distintos y aplicado.
- **Aplicación Flask de concursos** (Jinja, Bootstrap 5; prueba de noviembre de 2026, sin pasar a producción): 18 plantillas del tema
  público con el interruptor en `<html>`.
  - Lo que enseñó: las superposiciones opacas (O33), el menú dentro de la barra que no esmerila (O34), el interruptor
    en `<html>` por las pruebas que buscan `"<body>"` (O35), los iconos `text-white` que contaban con una banda oscura
    (invisibles en claro: los mide `contraste.py` desde el 30-11-2026) y el texto de la barra fija, que en oscuro baja
    a 2,00 al desplazar sobre las fichas verdes.
