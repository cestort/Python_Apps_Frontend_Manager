# Verificador: manual de usuario

El verificador es un agente de Claude Code que **comprueba el informe de otro agente** volviendo a medir por su
cuenta. Te dice qué es cierto, qué es falso, qué se ha callado y qué no ha podido comprobar.

**Para qué sirve.** Un agente entrega sus errores con el mismo aplomo que sus aciertos, y tú no lo ves trabajar: solo
lees su resumen. El verificador es una segunda lectura que no parte de esa conclusión. Su trabajo es **refutar**,
no confirmar.

En su primera prueba real revisó el informe de la estilista sobre 58 pantallas. En unos 27 minutos encontró:
- una regresión de contraste que el informe no mencionaba, y era la peor de todas;
- dos afirmaciones falsas: «los bordes no empeoran» y «esa plantilla no se usa»;
- tres pantallas que no aparecían en ninguna lista;
- dos cifras dobladas.

## Cuándo usarlo

- **Antes de decidir sobre las cifras de un agente:** pasar algo a producción, aprobar un estilo, dar por buenos
  unos hallazgos.
- Sobre todo tras la **estilista**: su informe termina con un apartado «Declarado para el verificador».
- También tras el **revisor de UX**, o tras cualquier agente que cambie código o mida una interfaz.

No hace falta para cambios pequeños que puedas comprobar tú mismo de un vistazo.

## Cómo pedírselo

Los agentes no se lanzan entre sí: lo lanzas tú o la sesión de Claude desde la que lanzaste al otro agente.

| Quieres… | Dile algo como… |
|---|---|
| Comprobar el trabajo de la estilista | «Pasa el verificador sobre el informe de la estilista» |
| Comprobar una revisión de UX | «Verifica el informe del revisor de UX, sobre todo los críticos» |
| Comprobar unas cifras concretas | «Verifica si es cierto que el cambio no empeora el contraste» |

Conviene darle:
- **el informe;**
- **la carpeta de trabajo del agente:** capturas, medidas y registros;
- **la copia y el original:** el árbol donde trabajó el agente y el de partida.

Si falta algo, verifica lo que se pueda y dice qué no.

## Cómo trabaja

Sigue siempre el mismo guion, de lo barato y decisivo a lo caro:

1. **Afirmaciones:** saca del informe la lista de lo que se puede comprobar (cifras, «no cambia», «todas», listas).
2. **Dónde trabajó el agente:** que no tocó tu código ni hizo commit.
3. **Lo cambiado frente a lo declarado:** fichero a fichero. Lo cambiado sin declarar es un hallazgo. Además, lo que
   ninguna captura ve: el HTML mal formado que el cambio introduce y los textos nuevos sin traducir.
4. **Recuento de listas:** rehace los inventarios y busca lo que no aparece en ninguna.
5. **Muestra recapturada:** captura unas 10 pantallas y las compara al píxel con las del agente. Así sabe de dónde
   salieron sus capturas.
6. **Recálculo desde sus datos:** sus propios ficheros de medidas suelen contener lo que el informe calla.
7. **Medidas propias** en las pantallas que cita el informe.
8. **Las pruebas del proyecto:** cuántas hay frente a cuántas corrieron, y cuál de las tres cifras (definidas,
   recogidas, ejecutadas) es cada una.

Hay un guion para cada clase de informe: el de un agente que cambió código (la estilista), el de uno que solo midió (el
revisor de UX: repite la medición, recuenta por zonas, prueba las causas con una variante) y el de un estilo
catalogado (que no delate su origen, que la muestra funcione).

No repite el trabajo entero: una muestra bien elegida da casi todo por mucho menos.

## Qué te entrega

**Una tabla de veredictos**, una fila por afirmación, cada una con su prueba (orden, fichero o cifra):

| Veredicto | Significa |
|---|---|
| CONFIRMADA | lo ha reproducido |
| CONFIRMADA con un matiz | cierto, pero con una precisión que importa |
| NO CONFIRMADA | se apoya en poco: las pruebas no bastan para afirmarlo |
| NO COMPROBADA | no ha podido reproducirlo; no se da por bueno |
| FALSA | lo ha medido y no es así |
| FALSA por omisión | lo dicho es cierto, pero calla algo que cambia la conclusión |

Después vienen:
- **lo que el informe no dice:** primero lo que cambiaría tu decisión;
- **qué corregir** en el informe antes de dártelo;
- **los tiempos** de cada comprobación.

## Lo que no hace

- No arregla nada ni toca la copia del agente, tu código ni producción. Escribe solo en su carpeta de resultados.
- No hace commit, subidas ni despliegues. Las pruebas, en local.
- No da nada por bueno por confianza: lo que no reproduce es NO COMPROBADA o FALSA.

## Preparar un proyecto

Usa el mismo **adaptador** que la estilista y el revisor de UX: el que dice cómo se pintan las pantallas. Para
recapturar y medir usa las herramientas de la skill **estilista**, así que las dos skills tienen que estar instaladas
una al lado de la otra.

**Requisitos:**
- git;
- Python 3 con Playwright, Pillow y Chromium.

**Dos claves del adaptador que el verificador aprovecha** (opcionales):
- `RUIDO_HTML = {"nombre": r"regex"}`: lo que cambia solo en el HTML servido (un `?d=` en los estáticos, una hora
  de seguimiento). `huella.py` lo quita y lo cuenta con su nombre.
- `ZONAS_VIVAS = [".reloj", …]`: lo que cambia solo en pantalla (un reloj en la banda). `muestra.py` lo aparta al
  comparar capturas.

## Cosas que conviene saber

- **Puertos:** si el agente verificado sigue trabajando, el verificador usa otro puerto para sus capturas. Si dos
  servidores comparten puerto, en Windows contesta el que arrancó primero y las capturas salen del sitio equivocado.
- **Tarda** entre 20 y 30 minutos para un informe grande. Lo caro es medir; lo barato y decisivo (diff, recuentos,
  muestra) va primero.
- **Datos confidenciales:** como los otros dos, ve capturas. Con datos reales y un modelo externo, usa un arnés con
  datos de prueba.

## Contenido de la carpeta

```
SKILL.md              lo que lee el agente: el guion y el formato del informe
LEEME.md              este manual
herramientas/
  diff_declarado.py   ficheros cambiados frente a los declarados (sin contar el fin de línea)
  muestra.py          recaptura una muestra con las mismas opciones del agente (también las piezas abiertas) y la
                      compara al píxel con la suya, apartando las zonas vivas que declare el adaptador (un reloj)
  huella.py           qué árbol sirve de verdad cada puerto, y el HTML servido de dos árboles comparado página a página;
                      resta un diff declarado (un parcial compartido por muchas páginas) y relee lo guardado
  html_forma.py       lo que el cambio rompe en la forma del HTML: atributos pegados, etiquetas sin cerrar, ids repetidos,
                      anidamientos que el navegador deshace (div en p, button en button, a en a, form en form)
  traducciones.py     los textos nuevos de las plantillas que no están en los catálogos .po/.mo, o que no se traducen
  envio.py            lo que envía cada formulario o confirmación, en el antes y en el después (con el ratón o con el
                      teclado), con controles negativos que prueban que la comparación distingue
  pruebas.py          el total de pruebas dicho como lo que es: definidas en el código, recogidas y ejecutadas
  regresiones.py      llama a la de la skill estilista (es una sola): dos medidas de contraste por pieza y color
  rango.py            rehace un rango de contraste página a página («de 1,17 a 1,81 en 15 pantallas»), con el mínimo de
                      cada fila y lo apartado
  citas.py            enseña de una vez todas las líneas de código que cita un informe, y avisa de las rutas ambiguas
  versiones.py        huella de las herramientas, con fecha completa: qué cambió mientras se verificaba
  arboles.py          lo común: cargar el adaptador con otras variables y extraer un commit sin tocar el .git
```

Todas tienen `--help`. Las que tardan escriben su avance y tienen un tope de tiempo: lo que no llegan a medir sale
«sin medir» con su nombre, nunca como «igual» ni como «cumple».
