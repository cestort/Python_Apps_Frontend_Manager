# Estilo: grafito

Monocromo sin acento. Superficies perla que flotan con sombras largas y suaves sobre un fondo gris azulado en degradado,
y superficies de grafito casi negro. El énfasis se hace por **inversión**: la pieza destacada invierte claro y oscuro
respecto a sus vecinas. **Claro y oscuro** (el claro es el de la referencia; el oscuro, derivado). Estado: **en prueba**
(catalogado el 01-12-2026 desde una referencia visual aportada por la persona; aún sin uso en producción).

Ficheros:
- `grafito.css`: implementación de referencia, con las variables `--gr-*` y las clases `.gr-*`;
- `muestra.html`: una pantalla de trabajo con datos inventados (un panel de solicitudes de compra);
- `muestra_claro.png` y `muestra_oscuro.png`: capturas a 1440 px de la página entera; `muestra_movil.png`: a 390 px, en claro.

Sin fuentes empaquetadas: pila del sistema con Inter como preferida si está instalada (ver 4).

## 1. Identidad

Sobrio y «de producto»: pocas piezas, mucho aire, contraste fuerte entre perla y grafito. No hay color de marca: la
jerarquía sale del peso de la letra, del tamaño y de la inversión claro/oscuro.

Se apoya en:
- **dos materiales en la misma familia**: perla (tarjetas claras, casi blancas, con un brillo de 1 px en el canto
  superior) y grafito (barras y piezas destacadas, casi negras, con un degradado muy sutil de arriba abajo);
- **inversión como énfasis**: entre tarjetas claras, la importante es de grafito; entre tarjetas de grafito, la
  importante es perla. Una por grupo;
- **flotación**: radios grandes (22–24 px) y sombras largas y difusas en tres capas, con desplazamiento hacia abajo;
- **píldoras**: todos los botones con radio completo. Relleno de tinta (negro sobre perla, blanco sobre grafito),
  contorno o relleno tenue;
- **voz tipográfica**: títulos grotescos muy pesados (800) con interletraje apretado (−0,035 em); cejas en mayúsculas
  pequeñas espaciadas (.14 em); texto secundario gris medio; filetes finos; contadores «01 / 05».

Evita: color de acento, halos de color, texto con degradado, bordes laterales de color, sombras duras, vidrio (para eso
está `cristal`).

**Lo que no se imita de la referencia** (era presentación, no estilo): la perspectiva inclinada y el giro 3D de las
piezas; el bisel tridimensional de los cantos (queda en un brillo de 1 px); las ondas satinadas fotorrealistas (quedan
en un SVG plano de degradados, ver 3); los retratos; la barra esmerilada (es el estilo `cristal`: si se quiere, se
combina con él, no se duplica aquí).

### Temas: por qué dos

La referencia es un tema claro con superficies oscuras de énfasis. El estilo da los dos:
- **claro** (el de la referencia): página gris azulada, tarjetas perla, barra y destacadas en grafito;
- **oscuro** (derivado): página casi negra, tarjetas de grafito, barra de grafito; las destacadas se invierten a perla.

Se hace con un solo juego de variables: superficies y tinta van en `light-dark()`, y una superficie invertida cambia
su `color-scheme`. Coste del oscuro: la tarjeta destacada es perla sobre negro, muy luminosa. Es la consecuencia
directa de la regla de inversión y es decisión del dueño de cada proyecto (ver «Cómo adoptarlo», punto 4).

## 2. Materiales

Una receta para las superficies (`.gr-tarjeta, .gr-barra`): degradado de `--gr-superficie-1` a `--gr-superficie-2`,
brillo de 1 px en el canto (`--gr-canto`, inset), perfil de 1 px (`--gr-perfil`) y sombra larga (`--gr-sombra`).

| Superficie | Variable | Claro | Oscuro | Uso |
|---|---|---|---|---|
| Página, arriba → abajo | `--gr-pagina-1` → `--gr-pagina-2` | `#f3f3fb` → `#dfe1ec` | `#131417` → `#08090b` | fondo en degradado vertical |
| Superficie, arriba → abajo | `--gr-superficie-1` → `--gr-superficie-2` | `#fbfbfe` → `#f0f0f8` (perla) | `#2b2d34` → `#1a1b20` (grafito) | tarjetas, barra, avisos |
| Campo | `--gr-campo-fondo` | `#ffffff` | `#121317` | fondo de los campos |
| Canto | `--gr-canto` | blanco .95 | blanco .07 | brillo superior, inset 1 px |
| Perfil | `--gr-perfil` | tinta .06 | blanco .06 | contorno de 1 px |

Referencia medida en las imágenes (Pillow, mediana de 9×9 px): fondo `#efeff7`–`#f1f1fb` arriba y hasta `#dcdfe8` en
zonas bajas; grafito `#25262b` → `#131418`; tarjeta oscura interior `#2a2d34`; tarjetas claras `#f4f4fc`–`#f8f7fd`.
Los valores del estilo están redondeados hacia ahí y ajustados al contraste (sección 4).

**Inversión** (`.gr-invertida`): la superficie toma el esquema contrario al de la página, y con él todo lo de dentro
(tinta, botones, campos, avisos, sellos). `.gr-barra` es siempre grafito. Una invertida dentro de otra vuelve al
esquema de la página; dentro de la barra, una invertida es siempre perla (comprobado en los dos temas y con el tema
forzado). La inversión va en una pieza con superficie propia (`.gr-tarjeta`, un aviso): `.gr-invertida` vuelve a pedir
la tinta, pero no pinta fondo.

| Pieza | Valores |
|---|---|
| Barra (`.gr-barra`) | grafito siempre; radio 22; pegajosa a 12 px del borde; sombra alta; marca + navegación + acciones. Enlace activo: tinta, 600 y una raya de 2 px debajo (no solo color) |
| Tarjeta (`.gr-tarjeta`) | radio 24, relleno 24 px. `.gr-tarjeta--enlace`: sube 2 px y alarga la sombra al pasar |
| Botón (`.gr-boton`) | píldora, alto 40 (32 en `--chico`), 14 px · 600. Principal: relleno de tinta, letra del color de la superficie. `--contorno`: borde de 1,5 px de tinta al 70 %. `--tenue`: velo de tinta al 9 %. `--peligro`: contorno y letra de peligro. `--icono`: círculo de 40 px (lleva `aria-label`). Deshabilitado: velo al 5 % y letra apagada, sin sombra |
| Campo (`.gr-campo`) | radio 14, alto 44, borde `--gr-campo-borde`; error con borde de peligro doble (1 px + anillo de 1 px) y mensaje con icono (`.gr-error`) enlazado por `aria-describedby` |
| Tabla (`.gr-tabla`) | cabecera en ceja (11,5 px · 600 · .12 em, mayúsculas), filete fuerte bajo la cabecera, filetes de fila al 10 %; cifras tabulares; fila encima y fila elegida (`.gr-fila--elegida`) con velo y esquinas de 12 px |
| Sello (`.gr-sello`) | píldora con punto de 6 px y palabra; fondo del color al 11 % |
| Aviso (`.gr-aviso`) | la superficie + velo del color al 9 % + filete de 1 px del color al 32 % + icono; radio 18; sin borde lateral |
| Paginación | puntos en píldora (el actual, alargado a 22 px) y contador «01 / 05» con nombre accesible («Página 1 de 5») |
| Cabecera de pantalla | fila de rótulo · filete largo · contador «48 / 52»; ceja; título; entradilla |
| Sombras | `--gr-sombra` (tarjetas), `--gr-sombra-alta` (barra, tarjeta encima), `--gr-sombra-corta` (botones, avisos). Tres capas con desplazamiento: 1–2 px, 12–18 px y 34–48 px con dispersión negativa |
| Radios | 999 (píldoras), 24 (tarjetas), 22 (barra), 18 (avisos), 14 (campos), 12 (filas de tabla) |

## 3. Fondo

Degradado vertical de `--gr-pagina-1` a `--gr-pagina-2`. Encima, opcional, **ondas satinadas** (`.gr-ondas`): un SVG
decorativo (`aria-hidden`) arriba a la derecha con dos ondas en degradado (`--gr-onda-luz`, `--gr-onda-medio`,
`--gr-onda-sombra`) y un brillo fino en la cresta, fundido hacia la izquierda y hacia abajo con `mask-image`. Va detrás
del contenido (`z-index: 0`; el contenido en una capa posicionada por encima). Los colores salen de variables
(el SVG va en línea, no como imagen de fondo: así sus `stop-color` pueden leer las variables).

Las ondas son el único adorno: en pantallas densas o de mucho uso se quitan sin perder el estilo. En la muestra, la
diferencia de píxeles entre dos tomas del mismo código se concentra en ellas (≤ 1 nivel de 255, por el desenfoque).

## 4. Tinta

| Nivel | Variable | Claro | Oscuro | Uso |
|---|---|---|---|---|
| Tinta | `--gr-tinta` | `#121317` | `#f2f2f6` | texto, títulos, cifras; relleno del botón principal; anillo de foco |
| Apagada | `--gr-suave` | `#575963` | `#a8a9b2` | entradilla, cejas, cabeceras de tabla, ayudas, enlaces de la barra |
| Sobre botón principal | `--gr-superficie-1` | `#fbfbfe` | `#2b2d34` | letra del botón de tinta |
| Borde de campo | `--gr-campo-borde` | `color-mix(suave 82 %, superficie-1)` | ídem | campos |
| Filetes | `--gr-filete`, `--gr-filete-fuerte` | tinta al 10 %, apagada al 55 % | ídem | separadores; la línea larga de la cabecera |

**Contraste medido** con `contraste.py --entera --temas claro,oscuro` sobre `muestra.html` (Chromium, 1440×900, página
entera, dos muestras a 1000 ms): **104 filas, 42 firmas en 2 temas, ninguna bajo el mínimo, ningún apartado**.
Cifras de `cifras.py` (peor caso por tinta; las tintas de un tema aparecen también en el otro dentro de la tarjeta
invertida):

| Qué | Peor caso | Dónde |
|---|---|---|
| Tinta `#121317` | 13,60 | botón tenue «Exportar» (claro) |
| Tinta `#f2f2f6` | 9,57 | botón tenue «Exportar» (oscuro) |
| Apagada `#575963` | **5,02** (peor texto del tema claro) | pie de página, sobre el fondo en su parte más baja |
| Apagada `#a8a9b2` | 5,64 | sello neutro «Borrador» (oscuro) |
| Letra del botón principal | 17,97 (claro) · 12,31 (botón blanco en la barra) | «Aprobar», «Nueva solicitud» |
| Borde de campo | **4,07**–4,69 (mínimo 3) | `textarea` en claro |
| Iconos sin texto | 5,51–6,37 (mínimo 3) | botones de icono; el peor, el deshabilitado |
| Peor texto del tema oscuro | **5,18** | sello «En compra» (información) |

Estados que el medidor no fuerza (calculados sobre la paleta, peor de las dos puntas del degradado de la tarjeta):
botón principal al pasar 8,81 (oscuro); contorno al pasar 10,66; tenue al pasar 8,10; peligro al pasar 5,01;
deshabilitado 5,09; **apagada sobre la fila elegida 4,51 en oscuro** en lo alto de una tarjeta (justo: en la muestra la
tabla queda más abajo y mide 5,64). Anillo de foco: medido en la muestra recorriendo con el tabulador los 26 controles
de cada tema; todos con anillo visible; mediana del anillo frente a lo que había detrás, ≥ 7,81 (el peor, un enlace
de la barra).

**Tipografía propia:**
- pila: `"Inter", "Inter Variable", "SF Pro Display", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui,
  sans-serif`. Sin dependencias: si Inter no está instalada, la del sistema. **En la muestra se pintó con Segoe UI**
  (Inter no está instalada en el equipo de prueba): el peso 800 cae en Segoe UI Black (900), algo más negra que la
  referencia. Si un proyecto quiere Inter en todos los equipos, que la sirva en local con su licencia OFL al lado;
- tamaños en px propios del estilo (no en rem: O27): ceja 11,5, pequeño 13, base 15, entradilla 18, h2 19, cifra 40,
  título `clamp(34px, 4.6vw, 58px)`;
- título 800, −0,035 em, interlineado 1,02, `text-wrap: balance`, **margen superior de 10 px** (O38);
  cifras 800, −0,03 em, tabulares; cejas 600, .14 em, mayúsculas;
- los enlaces de la barra van en apagada y pasan a tinta al pasar; el activo, en tinta con raya.

## 5. Color con significado

La paleta es monocroma: el color **solo** significa. Cuatro colores apagados, distinguibles entre sí y siempre con su
palabra o su icono:

| Significado | Variable | Claro | Oscuro | Peor medido |
|---|---|---|---|---|
| Peligro / error | `--gr-peligro` | `#a3323a` | `#f28c90` | 5,24 · 5,29 |
| Aviso | `--gr-aviso` | `#7d5409` | `#deb56a` | 5,30 · 6,08 |
| Correcto | `--gr-ok` | `#2b6843` | `#86c99e` | 5,07 · 6,20 |
| Información | `--gr-info` | `#32507f` | `#a6c3ee` | 5,30 · 5,18 |

- **Sello** (tabla): punto + palabra, fondo del color al 11 %. **Aviso**: velo al 9 %, filete al 32 %, icono y título
  en el color, texto en tinta. **Error de campo**: borde de peligro y mensaje con icono. Nunca borde lateral (O12).
- Dentro de una superficie invertida, los colores se invierten con ella (toman su valor del otro tema).
- El botón principal **no** es de color: es de tinta. No hay acento que ocupe el sitio del significado.
- **Las paletas de datos de cada proyecto (gráficos, series) no se tocan** ni se derivan de estas.

## 6. Movimiento

| Qué | Valor |
|---|---|
| Curva | `cubic-bezier(.2, .8, .2, 1)` (`--gr-curva`) |
| Duración | 160 ms (`--gr-dur`): color, fondo, borde, sombra |
| Al pasar | botones: el relleno se aclara u oscurece; tarjeta enlace: sube 2 px y alarga la sombra; filas: velo |
| Al pulsar | botón a escala .98 |
| `prefers-reduced-motion` | transiciones y animaciones a .01 ms; sin subida de tarjeta ni escala (comprobado: 0 animaciones vivas y 0 transiciones de más de 150 ms con «reduce», en los dos temas) |

No hay animaciones de entrada ni nada que se mueva solo.

## 7. Dónde sí y dónde no

**Sí:** paneles y aplicaciones de trabajo de densidad media (resúmenes con cifras, listados, fichas, formularios) que
quieren un aspecto sobrio, «de producto», sin color de marca; pantallas con una acción o una cifra que destacar por
encima de las demás.

**No:**
- interfaces que necesitan un color de acento o de marca para orientarse (estados de navegación muy ricos, muchas
  acciones de distinto peso): aquí todo es tinta;
- tablas muy densas o sesiones largas en penumbra: las sombras y los radios grandes gastan sitio (mejor
  `parte-de-ejercicio`);
- documentos para imprimir y lienzos que se exportan (gráficos con fondo propio): no heredan el estilo;
- pantallas que imitan otro medio (una red social, un periódico): tienen su identidad;
- quien quiera vidrio: es `cristal` (se pueden combinar: la barra de cristal sobre este fondo);
- más de una pieza invertida por grupo: la inversión deja de destacar.

## Cómo adoptarlo

1. Mapea la paleta del proyecto al bloque «paleta» de `.gr`: tinta y apagada, las dos puntas de la página y de la
   superficie, el fondo del campo y los cuatro colores con significado (cada uno con su valor claro y oscuro, medido).
   Filetes, velos, canto, perfil, borde de campo y contorno se derivan solos.
2. Pon `.gr` en `<html>` (o en el contenedor del módulo) y, si el tema no sigue al sistema, `data-tema="claro"` u
   `"oscuro"` en el mismo elemento. No en `<body>` (O35).
3. Si el proyecto usa Bootstrap u otras clases, lleva las recetas a sus clases en una sola hoja que cargue después
   del framework. Ojo con las reglas de elemento del proyecto (`a { color }`): pueden pisar la letra de los botones
   que son enlaces (O37).
4. Decide con el dueño la inversión en oscuro (tarjeta perla sobre negro) y qué pieza se invierte en cada pantalla:
   una por grupo.
5. Las ondas son opcionales. Si se usan, en línea (para que lean las variables) y detrás del contenido.
6. Superposiciones (menús, modales): la superficie es opaca, así que vale tal cual (O33); dales `--gr-sombra-alta`.
7. Verifica como en todo «aplicar»: capturas, `contraste.py` y `regresiones.py`, revisor-ux y el verificador. Mide
   sobre todo la apagada sobre filas elegidas en oscuro y los colores con significado con la paleta nueva.

## Probado

- **Catalogado desde una referencia visual aportada por la persona** (cinco imágenes de presentación), el 01-12-2026.
  **Aún sin uso en producción**: ningún proyecto lo lleva.
- **Muestra con datos inventados**, en claro y oscuro:
  - contraste: 104 filas (42 firmas, 2 temas), ninguna bajo el mínimo, ningún apartado;
  - `comprobar_muestra.py`: sin errores de consola, sin desborde a 1440 ni a 390 px, movimiento reducido respetado;
  - medidor de revisor-ux (`auditar.py --urls`, claro, oscuro y 390 px): 0 hallazgos y 0 no evaluables tras dos
    arreglos en la muestra (un desplegable de 3 opciones y la ceja tapada por la caja del título);
  - tema forzado con `data-tema` igual al tema del sistema (diferencias ≤ 1/255 solo en las ondas);
  - foco de teclado visible en los 26 controles de cada tema.
- Lo que enseñó (reglas O36–O38 de `referencias/oficio.md`): la inversión se hace cambiando `color-scheme` y volviendo a
  declarar `color` en cada superficie; las reglas de elemento del estilo van en `:where()` (un `a { color: inherit }`
  dejó un botón-enlace blanco sobre blanco); un título con interlineado muy apretado tapa lo de encima para el medidor.
