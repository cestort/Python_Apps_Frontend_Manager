# Estilista: manual de usuario

La estilista es un agente de OpenCode que **aplica un estilo visual a un frontend web y demuestra que no rompe
nada**. Trae su propio catálogo de estilos para que elijas uno, o trabaja con el estilo que ya tenga tu proyecto.

No decide por ti: te enseña el antes y el después, con cifras, y el visto bueno lo das tú.

## Qué hace y qué no

**Hace:**
- llevar un estilo a tus pantallas;
- unificar el CSS de un estilo sin cambiar un píxel;
- documentar el estilo que ya tienes;
- medirlo: capturas, contraste y revisión de usabilidad.

**No hace:**
- trabajar en tu código de verdad: trabaja en una copia aparte (otra rama de git);
- commit, subida ni despliegue;
- inventar la dirección visual;
- tocar lo que le digas que no se toca (paletas de datos, gráficos que se exportan, pantallas de otra persona).

## Cómo pedírselo

Háblale en lenguaje normal. Algunos ejemplos:

| Quieres… | Dile algo como… | Trabajo |
|---|---|---|
| Saber qué estilos tiene | «¿Qué estilos tienes?» | te enseña el catálogo |
| Poner un estilo del catálogo en tu proyecto | «Pon el estilo cristal en el panel de pedidos» | **adoptar** |
| Llevar tu estilo a más pantallas | «Aplica nuestro estilo a las pantallas de informes» | **aplicar** |
| Ajustar el estilo | «Que el texto secundario tenga más contraste» | **aplicar** (cambia antes la ficha, con tu permiso) |
| Ordenar un CSS de estilo copiado por todas partes | «Unifica el CSS del tema oscuro sin cambiar nada visible» | **consolidar** |
| Documentar el estilo que ya tienes | «Saca la ficha de nuestro estilo» | **extraer** |
| Guardar tu estilo para otros proyectos | «Añade nuestro estilo al catálogo» | **catalogar** |

Si pides «un estilo» sin decir cuál, te enseña el catálogo y elige la persona.

## El catálogo de estilos

Está en `estilos/catalogo.md`. Cada estilo tiene su carpeta:

```
estilos/<estilo>/
  ficha.md            qué es, sus valores, contraste medido, cuándo NO usarlo, cómo adoptarlo
  <estilo>.css        el estilo listo para usar; los colores salen de la paleta de tu proyecto
  muestra.html        una pantalla de ejemplo con datos inventados (ábrela en el navegador)
  muestra_claro.png   y muestra_oscuro.png: para verlo sin abrir nada
```

Hoy trae tres:
- **cristal:** láminas de vidrio esmerilado sobre formas suaves, monocromo, en claro y oscuro, para paneles de trabajo;
- **parte de ejercicio:** grafito, papel y una tinta ocre, solo oscuro, para herramientas de operador en salas en
  penumbra;
- **grafito:** tarjetas perla que flotan sobre un fondo gris azulado y piezas de grafito casi negro; la pieza
  importante se destaca invirtiendo claro y oscuro, sin color de acento; botones en píldora y títulos muy pesados. En
  claro y oscuro, para paneles de densidad media con aspecto «de producto». En prueba: aún sin uso en producción.

## Dos tipos de ficha

| Ficha | Dónde está | Qué dice |
|---|---|---|
| **Del estilo** | en el agente (`estilos/<estilo>/ficha.md`) | el estilo en sí, sin nada de ningún proyecto. Viaja con el agente |
| **Del proyecto** | en tu repositorio | cómo se aplica allí: qué pantallas lo llevan, cuáles no, tus criterios y lo que queda por arreglar |

Cuando adoptas un estilo del catálogo, la estilista escribe la ficha del proyecto a partir de la del estilo.

## Qué te entrega

Un informe corto con:
- **qué cambia**, fichero a fichero, en la copia;
- **las pruebas:**
  - capturas comparadas píxel a píxel;
  - contraste medido sobre el fondo real: lo que mejora y lo que sigue sin llegar;
  - las pruebas de tu proyecto;
  - la revisión de usabilidad del agente `revisor-ux`;
- **una lámina** antes | después, en claro y oscuro;
- **las decisiones que te tocan**, por ejemplo si un color con significado queda justo de contraste;
- **lo que no pudo verificar** y por qué.

Si estás conforme, pasas tú los cambios de la copia a tu código o se lo pides a la sesión principal. Nada llega a producción sin
tu orden.

## El verificador: la segunda lectura

Antes de decidir, pasa el agente `verificador` sobre el informe. Vuelve a medir por su cuenta y te dice qué es
cierto, qué es falso y qué se ha callado. En la primera prueba real encontró, en media hora, una regresión de
contraste que el informe no mencionaba y dos afirmaciones falsas.

La estilista no puede lanzarlo: lo lanzas tú, o la sesión principal de OpenCode desde la que la lanzaste («pasa el verificador
sobre el informe de la estilista»).

## Preparar un proyecto (una vez)

La estilista necesita un **adaptador**: un fichero pequeño en tu proyecto que le dice:
- cómo se pintan tus pantallas: un servidor local o, mejor, un arnés con datos de prueba;
- dónde están las hojas de estilo y las fichas;
- qué no se toca;
- dónde dejar capturas y resultados.

Las plantillas están en `plantilla_adaptador/`, y en la de `revisor-ux` si ya la usas: comparten adaptador. Si no
existe, la estilista te propone crearlo y no lo escribe sin tu permiso.

**Requisitos:**
- git;
- Python 3 con Playwright, Pillow y Chromium (`pip install playwright pillow` y
  `python -m playwright install chromium`).

## Cosas que conviene saber

- **Datos confidenciales:** las capturas las ve el modelo. Si tus pantallas tienen datos reales y el modelo es un
  servicio externo, usa un arnés con datos de prueba. Capturas y medidas se quedan en tu máquina.
- **Contraste sobre vidrio y degradados:** se mide sobre los píxeles reales de la pantalla, en la página entera.
  También los iconos sin texto (3:1) y el texto de una barra fija de vidrio, en varias posiciones de desplazamiento.
- **Si tu proyecto tiene un documento de diseño** (`DESIGN.md`), la estilista lo cruza con el estilo antes de tocar
  nada, con un borrador adaptado a tus selectores y comprobado contra tus páginas reales, y te enseña todos los
  choques para que decidas tú.
- **El interruptor del estilo va en `<html>`**, no en `<body>`: hay pruebas de proyecto que buscan `"<body>"` literal.
  La estilista corre tus pruebas en cuanto pone el interruptor.
- **Flask:** pon `TEMPLATES_AUTO_RELOAD = True` en la configuración de prueba; si no, el servidor sigue sirviendo la
  plantilla de antes y las capturas del después mienten.
- **Solo prueba en Chromium.** Firefox y Safari no se miran.
- **Rendimiento:** el desenfoque del vidrio en listados muy largos puede ir lento en equipos modestos. Pruébalo en tu
  navegador.
- **Tarda:** las herramientas trabajan con varios navegadores en paralelo. Medir 200 pantallas lleva unos minutos;
  aplicar un estilo a decenas de pantallas, con antes, después, contraste y revisión de UX, en torno a una hora.
  Una o dos pantallas, unos minutos.
- **Muchas pantallas:** antes de aplicar a todas, la estilista saca un inventario: qué pantallas hay, cuáles
  llevan ya el estilo, cuáles quedan fuera y por qué, y cuáles no se pueden verificar porque no hay forma de
  pintarlas.

## Contenido de la carpeta

```
SKILL.md              lo que lee el agente: procedimiento paso a paso
LEEME.md              este manual
estilos/              el catálogo de estilos
referencias/          oficio.md (las reglas de diseño O1–O39) y ficha.md (cómo se escribe una ficha)
herramientas/         capturar, comparar, contraste, cifras, regresiones, alcance, diseno, inventario,
                      comprobar_muestra y lámina (Python; todas con --help)
plantilla_adaptador/  para preparar un proyecto
```
