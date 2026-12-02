# Estilo: parte de ejercicio

Pantallas de trabajo que se leen como la documentación de plana mayor de un ejercicio o de una operación: grafito por
escalones, papel, una sola tinta ocre de marcado, filetes de 1 px, rótulos estrechos y cifras en monoespaciada.
**Solo oscuro.** Estado: **probado** (extraído el 29-11-2026 de una herramienta de operador en producción).

Ficheros:
- `parte-de-ejercicio.css`: implementación de referencia, con las variables `--pe-*` y las clases `.pe-*`;
- `muestra.html`: una pantalla de ejemplo con datos inventados (un simulacro de salvamento);
- `muestra_oscuro.png`: captura a 1440 px; `muestra_movil.png`: a 390 px;
- `muestra_claro.png`: la misma muestra con el sistema en claro. **Sale idéntica a la oscura** (0 píxeles distintos):
  el estilo no tiene variante clara y no cambia con `prefers-color-scheme`;
- `fonts/`: Archivo variable y JetBrains Mono 400/600 en woff2, con sus licencias OFL.

## 1. Identidad

La pantalla es material de trabajo de un ejercicio: lo dice una **banda** fija arriba, ocre, con el contexto activo
en el centro y el día y la hora a la derecha. El tiempo se escribe como lo cuenta un estado mayor: grupo fecha-hora
(`140930A MAR 27`) y día relativo (`D+2`).

Se apoya en:
- **grafito por escalones** en vez de sombras: hundido, página, panel, control, encima;
- **papel cálido** en tres niveles para el texto, nunca gris frío;
- **una sola tinta** (ocre) que marca y no decora: banda, día, acción principal, selección y foco;
- **dos voces de letra**: Archivo variable estrechada (78–88 %) en mayúsculas espaciadas para rótulos, y JetBrains Mono
  tabular para todo lo que se cuenta o se fecha;
- **densidad tranquila**: tablas como anexos de un parte, secciones rotuladas, filetes de 1 px, esquinas de 2 a 6 px.

Evita: halos, vidrio, degradados, retículas, tarjetas que se elevan al pasar, el ocre en títulos o iconos, y el color
de estado para categorías.

## 2. Materiales

Plano: no hay material. Las superficies son escalones de grafito separados por filetes.

| Escalón | Variable | Valor de referencia | Uso |
|---|---|---|---|
| Hundido | `--pe-hundido` | `#0e1012` | campos |
| Página | `--pe-pagina` | `#14171a` | suelo |
| Panel | `--pe-panel` | `#1a1e22` | paneles, barra lateral, cabeceras de tabla |
| Control | `--pe-control` | `#21262b` | botón secundario, menús |
| Encima | `--pe-encima` | `#2a3036` | hover de control, pista de progreso |
| Filete / filete 2 | `--pe-filete` / `--pe-filete-2` | `#2d3439` / `#3b444b` | separadores / bordes de control, estado vacío |

| Pieza | Valores |
|---|---|
| Banda (`.pe-banda`) | 30 px, fija, fondo acento, texto `--pe-sobre-acento` 700 · 78 % · .14em; naranja (`is-sin`) sin contexto activo; chip de día invertido |
| Navegación (`.pe-nav`) | 220 px, panel, filete derecho; grupos rotulados; enlace 32 px, 520; activo con velo del 12 % e icono en acento; carril de 56 px por debajo de 1180 px (el texto sigue como nombre accesible) |
| Panel (`.pe-panel`) | panel, filete, radio 6, cabecera 10×14 px, cuerpo 14 px, sin sombra |
| Totales (`.pe-totales`) | pares cifra/etiqueta separados por filetes verticales; cifra mono 20 px/600 |
| Tabla (`.pe-tabla`) | cabecera en panel con rótulo 11 px · 620 · 85 % · .07em, filete inferior `filete-2`; celdas 8×12; hover velo 12 %; elegida velo 22 % |
| Sello (`.pe-sello`) | punto de 7 px + palabra en rótulo 11 px · 640 · 88 %; nunca solo color |
| Sello tintado (`.pe-tinte`) | fondo del color al 16 %, texto al 70 % hacia el papel, borde al 45 %; radio 3 |
| Botón (`.pe-boton`) | 13 px · 560, 6×12,8 px, radio 4; principal en acento, secundario en control, contorno transparente |
| Campo (`.pe-campo`) | hundido, borde `--pe-campo-borde`, radio 4; foco: borde acento + anillo 3 px al 22 % |
| Aviso (`.pe-aviso`) | velo del estado al 14 %, borde del estado, texto papel; **sin** borde lateral |
| Estado vacío (`.pe-vacio`) | filete discontinuo, una frase de qué falta y otra de dónde aparecerá |
| Sombra | solo lo que flota (menús, modales): `0 6px 18px rgba(0,0,0,.38), 0 1px 3px rgba(0,0,0,.4)` |
| Radios | 2 (chips de día, progreso), 3 (sellos, enlaces de navegación), 4 (botones, campos, avisos), 6 (paneles). Nunca más de 6 |

## 3. Fondo

Liso, `--pe-pagina`. Sin formas, tramas ni retículas: la densidad de datos no admite nada detrás.

## 4. Tinta

| Nivel | Variable | Uso | Contraste medido en la muestra (peor caso, oscuro) |
|---|---|---|---|
| Papel | `--pe-texto` | texto principal | 8,11 (enlace de sección) |
| Papel 2 | `--pe-suave` | secundario, etiquetas, cabeceras de tabla, DTG | 8,73 |
| Papel 3 | `--pe-apagado` | metadatos, etiquetas de cifra, ayuda | 5,05 |
| Sobre el acento | `--pe-sobre-acento` | banda, botón principal | 5,69 (subtítulo de la banda, opacidad .8) |
| Acento como texto | `--pe-acento-hi` | chip de día | 4,60 (sobre el velo del 22 % de la fila elegida) |
| Sello tintado | `color-mix(c 70 %, papel)` | series y estados | 4,59 (serie 3 en la fila elegida) – 7,69 |
| Borde de campo | `--pe-campo-borde` | campos | 3,58 (mínimo 3) |

Medido con `contraste.py --entera` sobre `muestra.html` (Chromium, 1440×900): **50 firmas (solo tema oscuro, página entera), ninguna bajo el mínimo**
(`contraste_muestra.json`). Calculado sobre la paleta de referencia: papel 3 da 5,42 sobre página, 5,05 sobre panel,
4,59 sobre control y **4,02 sobre encima**: no lo pongas sobre `--pe-encima`.

- **El borde de campo no es el filete 2.** En el proyecto de origen el campo usaba `filete-2` sobre el hundido: 1,9:1
  calculado y 1,2–1,8:1 medido, bajo el 3:1 de O7. El estilo del catálogo usa
  `color-mix(in srgb, var(--pe-apagado) 80%, var(--pe-hundido))`: 3,58:1. Es la única diferencia de aspecto con el
  origen.
- **En la fila elegida** (velo del 22 %), el papel 2 bajaba a 4,1:1: el texto secundario de esa fila sube al papel
  (regla en el CSS). La serie 3 y el chip de día quedan a 4,59 y 4,60: justos. Si la paleta del proyecto es más clara
  en el acento, mídelo.
- **Tipografía propia:** anchura estrecha solo en la voz de rótulo (banda 78 %, navegación 80 %, sección y tabla 85 %,
  sellos 88 %), siempre en mayúsculas espaciadas; el texto corrido al 100 %. Pesos intermedios de la variable (520,
  540, 560, 620, 640, 660, 680). Cifras tabulares en todas las celdas. Encabezados con `text-wrap: balance`.

## 5. Color con significado

- **El acento marca, no decora**: banda, chip de día, acción principal (una por pantalla, arriba a la derecha),
  selección, foco, progreso. Los enlaces de contenido van en papel con subrayado de filete que vira al acento.
- **Estado solo para estado** (`--pe-ok`, `--pe-aviso`, `--pe-peligro`, `--pe-info`), siempre con palabra (sello) o
  con texto (aviso). Los tonos de texto de estado se derivan de la paleta (`color-mix` al 70 % hacia el papel).
- **Series** (`--pe-serie-1` a `-4`): categorías, redes o tipos, en sellos tintados y leyendas. Elegidas para no
  leerse como estado ni como acento. Las paletas de datos validadas del proyecto no se tocan.
- Prohibido el borde lateral de color (O12).

## 6. Movimiento

| Qué | Valor |
|---|---|
| Curva | `cubic-bezier(.16, 1, .3, 1)` (`--pe-curva`) |
| Color, fondo, borde | 180 ms (`--pe-dur`) |
| Sello «en vivo» | latido de opacidad, 1,6 s |
| Al pasar el ratón | cambia el escalón de grafito o el filete; nada se eleva |
| `prefers-reduced-motion` | animaciones y transiciones a .01 ms (comprobado en la muestra: latido 1e-05 s, una vez) |

## 7. Dónde sí y dónde no

**Sí:** herramientas de operador y paneles de trabajo densos (tablas, listados, formularios, cronologías) usados en
sesiones largas, en penumbra; sobre todo si el contexto activo (ejercicio, entorno, cliente) debe verse siempre.

**No:**
- quien necesite tema claro o seguir al sistema: **no tiene variante clara**;
- documentos para imprimir y lienzos que se exportan;
- pantallas que imitan otro medio (una red social, un periódico): tienen su identidad;
- productos de consumo o de marketing: el tono de documento técnico es frío a propósito;
- sin las fuentes locales pierde la voz de rótulo (Segoe UI no tiene eje de anchura).

## Cómo adoptarlo en un proyecto

1. Mapea la paleta del proyecto al primer bloque de `.pe`: los cinco escalones y los dos filetes, los tres papeles, el
   acento con su `-hi`, `-lo` y su tinta (`--pe-sobre-acento`), los cuatro estados y las cuatro series. Los velos,
   anillos, tonos de estado y el borde de campo se derivan solos.
2. Sirve las fuentes en local (`fonts/`, OFL) o acepta la caída a Segoe UI / Consolas sabiendo que se pierde la
   anchura.
3. Si el proyecto usa Bootstrap u otras clases, lleva las recetas a sus clases (como hizo el origen remapeando las
   variables `--bs-*`) en una sola hoja que se cargue después de la del framework.
4. Escribe la **ficha del proyecto** (`referencias/ficha.md`) y la banda: qué dice, qué contexto enseña, qué pasa sin él.
5. Verifica como en todo «aplicar»: capturas, `contraste.py` y `regresiones.py`, revisor-ux y el verificador. Mide
   sobre todo los velos del acento con la paleta nueva.

## Probado

- **Una herramienta de operador en producción** (noviembre de 2026), sobre Bootstrap 5.3, con varias capas de
  navegación (lateral global, subnavegación de módulo, barra de módulo). Extraído el 29-11-2026; contraste medido en
  22 pantallas.
  - Lo que enseñó: el filete de control no vale como borde de campo (1,2–1,8:1 medido); el velo del 22 % baja el texto
    secundario por debajo de 4,5; los tonos de estado escritos a mano acaban divergiendo (dos verdes distintos para
    el mismo «ok»): mejor derivarlos con `color-mix`.
- **Muestra con datos inventados**: 50 firmas (solo oscuro) sin fallos, sin errores de consola, sin desbordar a 390 px.
