# Corrector de UX: manual de usuario

El corrector es un agente de Claude Code que **arregla en una copia los hallazgos de UX** que tú eliges de un informe
del revisor, y demuestra cada arreglo. Es el paso que va entre «el revisor encontró esto» y «lo subo».

## Qué hace y qué no

**Hace:**
- crea una copia del proyecto (rama local, sin seguir a la remota) y trabaja solo allí;
- arregla cada hallazgo elegido en su causa, con las variables y piezas que ya tiene el proyecto;
- vuelve a medir con las mismas herramientas del revisor y separa lo arreglado de lo que el medidor ya no ve;
- comprueba que formularios y confirmaciones envían exactamente lo mismo que antes;
- sondea diálogos, teclado y errores de red;
- lista **todos** los cambios visibles, también los de rebote;
- entrega láminas antes y después.

**No hace:**
- elegir qué se arregla: lo decides tú;
- inventar colores o piezas que el sistema de diseño no tiene: te lo plantea como decisión;
- subir, desplegar ni tocar el proyecto original;
- dar su trabajo por bueno: lo comprueba el verificador.

## Cómo pedírselo

Normalmente lo lanza el orquestador después de que tú elijas los hallazgos («arregla del 1 al 6 menos el 4»). Si lo
pides tú directamente:

| Quieres… | Dile algo como… |
|---|---|
| Arreglar unos hallazgos | «Arregla los hallazgos C1, B8 y N8 del informe `resultados/ux/informe.md`, en una copia de `repo` desde `673eecad`» |
| Rehacer un arreglo | «El verificador dice que el cronograma queda a 4,28; arréglalo en la misma copia» |

## Qué te entrega

- una tabla hallazgo por hallazgo: estado, cifra antes y después, la causa arreglada y la prueba;
- la lista de cambios visibles con captura;
- envío idéntico («17 de 17»), sondas, páginas cuyo HTML cambia («58 de 201, todas declaradas»), contraste y pruebas
  del proyecto con su orden exacta;
- las decisiones que quedan para ti y lo que no pudo comprobar;
- la copia con un commit por hallazgo, lista para que decidas si sube.

## Cosas que conviene saber

- Usa las herramientas de `revisor-ux`, `estilista` y `verificador`: tienen que estar instaladas las tres, con su
  Python en un entorno virtual propio (`requisitos.txt` de la raíz del paquete).
- Necesita el adaptador del proyecto (lo hace el preparador), con la orden de las pruebas del proyecto y sus fallos
  de partida. Corre esas pruebas justo después de su primer cambio, no al final.
- Prueba con el teclado de verdad lo que cambia: los envíos se repiten pulsando Intro, y cada comparación lleva
  controles negativos (casos que deben salir distintos) para demostrar que la herramienta distingue.
- Si un arreglo deja alcanzable algo que ya estaba roto, no lo arregla de paso: te lo plantea como decisión, con la
  prueba de que ese código ya estaba así.
- Tarda más en demostrar que en arreglar: es lo esperado.
- La copia vive en el `.git` del original (`git worktree`). Si no se integra, al cerrar se quita
  (`git worktree remove` y `git branch -D`).
