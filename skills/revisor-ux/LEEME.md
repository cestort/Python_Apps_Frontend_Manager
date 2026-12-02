# Revisor de UX: manual de usuario

El revisor de UX es un agente de Claude Code que **revisa si una interfaz web se lee, se entiende y se maneja bien**,
contra 84 criterios comprobables. Devuelve un informe de hallazgos, cada uno con su prueba y su prioridad.

No arregla nada ni opina sobre el estilo: una interfaz puede cumplir todos los criterios con cualquier identidad
visual.

## Qué revisa

Los 84 criterios están en `referencias/reglas.md`, agrupados en nueve familias:

| Familia | Ejemplos |
|---|---|
| Color y contraste | texto legible (4,5:1), estados que no dependen solo del color |
| Tipografía | pocos tamaños de letra, nada por debajo de 11 px |
| Espaciado y composición | escala de espacios, grupos que se distinguen sin leer |
| Botones y acciones | un solo botón principal por zona, tamaño mínimo de clic, confirmación al borrar |
| Formularios | etiquetas a la vista (no solo el texto de ayuda), errores junto al campo |
| Respuesta y estados | qué se ve cuando carga, cuando no hay datos y cuando falla |
| Navegación e iconos | se sabe dónde estás, una sola familia de iconos |
| Cuadros de mando y cifras | cifras con referencia, redondeadas, gráficos que se leen sin leyenda |
| Texto de la interfaz | botones que dicen lo que hacen, un solo idioma |

Cada criterio se comprueba de una de tres formas:
- **medido:** un medidor recorre las pantallas en claro, oscuro y móvil;
- **mirado:** en capturas;
- **buscado en el código:** estados, animaciones, iconos, confirmaciones.

Lo que no se puede comprobar de ninguna de las tres formas no es un criterio.

## Cómo pedírselo

| Quieres… | Dile algo como… |
|---|---|
| Una revisión completa | «Revisa la UX de toda la aplicación» |
| Comprobar una pantalla nueva antes de darla por buena | «Revisa la pantalla de alta de clientes» |
| Ver solo un aspecto | «Revisa solo el contraste y los formularios» |
| Medir el antes y el después de un cambio | «Compara la usabilidad antes y después de este cambio» |
| Una revisión a fondo, con lo opcional | «Revisión a fondo de la UX, incluidas las recomendaciones opcionales» |

Si el proyecto declara partes fuera de su sistema de diseño (pantallas que imitan otro medio, módulos aplazados, el
panel de administración) o tiene dibujos de ejemplo en un manual, el revisor las cuenta **aparte**: las cifras de la
aplicación no se inflan con lo que solo la imita.

## Qué te entrega

Un informe con los **hallazgos por prioridad** (crítica, recomendada y, si lo pides, opcional). Cada hallazgo dice:
- qué pasa;
- dónde (la pieza y cuántas pantallas);
- la prueba (cifra del medidor, captura o fichero con su línea);
- un arreglo propuesto.

```
[C2 · crítica] Botón principal ilegible en modo oscuro
  Qué: texto #ffffff sobre #4493f8, 3,1:1 (mínimo 4,5:1).
  Dónde: .btn-primary — 213 casos en 137 pantallas. src/styles/buttons.css:152
  Prueba: medición (salida.json) · captura buscar__oscuro.png
  Arreglo propuesto: tinta oscura sobre el acento en oscuro (una variable).
```

Agrupa por causa: cien casos de la misma pieza son **un** hallazgo con cien casos, casi siempre una línea de CSS. Al
final, cuatro listas cortas:
- **conflictos para decidir:** criterios que chocan con una decisión de diseño tuya;
- **lo que cumple**, para no romperlo al tocar otra cosa;
- **lo no evaluado**, y por qué;
- **las excepciones** que aplicó.

Si luego quieres arreglar hallazgos, pídelo uno a uno. Se hace en una copia y se vuelve a medir.

## Preparar un proyecto (una vez)

El revisor necesita un **adaptador**: un `revisor-ux.md` y un `adaptador.py` en tu proyecto que le dicen:
- cómo se pintan las pantallas: un servidor local o, mejor, un arnés con datos de prueba;
- qué pantallas importan más;
- cómo se llama tu botón principal;
- **qué excepciones hay**, por ejemplo una paleta de datos validada que no se toca.

Las plantillas están en `plantilla_adaptador/`. Si no hay adaptador, el revisor averigua cómo ver las pantallas y
te dice qué ha supuesto. Para revisiones repetidas te propone crearlo, y no lo escribe sin tu permiso. La estilista
y el verificador usan el mismo adaptador.

**Requisitos:** Python 3.11 o posterior con Playwright, Chromium y Pillow, en un entorno virtual propio
(`pip install -r requisitos.txt` desde la raíz del paquete y `python -m playwright install chromium`). Sin ellos solo
puede revisar el código.

## Cosas que conviene saber

- **Datos confidenciales:** las capturas las ve el modelo. Si tus pantallas tienen datos reales y el modelo es un
  servicio externo, usa un arnés con datos de prueba.
- **Texto sobre vidrio, degradado o imagen:** lo mide sobre los píxeles reales de la pantalla, recorriendo la página
  entera, también lo que queda en listas con su propio desplazamiento. No mide el texto de los gráficos SVG, que
  cuenta aparte, ni lo que está tapado (lo dice como «sin medir»).
- **Botones pequeños:** aplica la excepción de separación de WCAG 2.5.8. Un botón de menos de 24 px cumple si tiene
  sitio libre alrededor. Los enlaces dentro de una frase y las casillas con su etiqueta también están exentos.
- **Falsos positivos que aún se filtran a mano:** un «Buscar» junto a su campo o un «Enviar» en un chat (botón
  «genérico» que en su contexto se entiende), y el texto apagado a propósito (una serie oculta en una leyenda).
- **Solo prueba en Chromium.** El navegador abre en el idioma del adaptador (`IDIOMA`) o, si no lo dice, en el
  `lang` de la página.
- **Lo que no puede medir lo dice:** páginas que no cargan, lo que corta un tope, el texto de un lienzo o de un SVG,
  el contenido de los diálogos cerrados. Nada de eso cuenta como «cumple».
- **Cada herramienta termina con un código** que dice si hay hallazgos (1), si algo quedó sin medir (3) o si algo se
  colgó (4); la tabla está en `SKILL.md`, «Códigos de salida».
- **Tarda:** una aplicación de unas 200 pantallas, de 5 a 8 minutos con 2 o 3 navegadores en paralelo (en una máquina
  compartida, no pases de 3); una pantalla, menos de un minuto. Las sondas de diálogos, teclado y errores de red
  tardan unos 9 minutos en 85 pantallas.
- **Una segunda lectura:** si de su informe sale una decisión importante, pasa el agente `verificador` por encima.

## Contenido de la carpeta

```
SKILL.md              lo que lee el agente: procedimiento paso a paso
LEEME.md              este manual
referencias/reglas.md los 84 criterios, con prioridad, forma de comprobarse y fuente
herramientas/         auditar.py, medir.js y pixeles.py (medidor), resumen.py (las cifras del informe y el antes y
                      después), sondas.py (diálogos, teclado y errores de red), capturar.py, comparar.py,
                      anchos.py (cortes de ancho y alto), barra.py (barras fijas), estados.py (piezas con 0 y con N
                      datos), codigo.py (búsquedas en el código, siempre iguales), servidor.py (un servidor para
                      varias herramientas); piezas.py y comun_navegador.py son módulos que usan las demás
plantilla_adaptador/  para preparar un proyecto
```
