"""Lámina antes | después para enseñar un cambio a una persona.

Uso:
  lamina.py salida.png --antes carpeta --despues carpeta captura[:recorte[;recorte_después]][@escala] [...]
            [--escala 1.5] [--titulo "Qué cambia"] [--nota "cifras: contraste 2,6 → 4,7"]

Cada captura es el nombre de un .png de las dos carpetas (sin la extensión). Un recorte es x,y,ancho,alto; solo esa
zona, ampliada con --escala. Si el estilo mueve la maquetación (márgenes, posiciones), da un segundo recorte para el
después tras un «;» para enmarcar la misma pieza. --nota pone una línea bajo el título (las cifras que lo prueban).
Una fila por captura: a la izquierda el antes, a la derecha el después, con su rótulo.

Varias escalas en la misma lámina: «@escala» al final de una fila manda sobre --escala solo en esa fila. Así cabe
una vista general reducida y, debajo, recortes ampliados de la misma captura:
  lamina.py l.png --antes A --despues D  panel__oscuro@0.5  "panel__oscuro:300,820,520,90@2.5"
La misma captura puede salir en varias filas. Cada fila dice su escala en el rótulo («×2,5») si no es 1.

El título y la nota se parten en varias líneas para que quepan en el ancho de la lámina (antes del 30-11-2026 la
nota larga se cortaba en el borde y las cifras del final no salían). Un «\n» en la nota fuerza un salto. Si una
línea no cabe ni partida (una palabra más larga que la lámina), la lámina se ensancha.

Códigos de salida: 0 lámina hecha (no juzga: nunca sale con 1); 2 uso incorrecto o una captura que no existe;
4 falló.
"""
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


# Códigos de salida (SKILL.md, «Códigos de salida»): 0 todo medido y sin hallazgos · 1 hallazgos o regresiones ·
# 2 uso incorrecto · 3 algo quedó sin medir (manda sobre el 1) · 4 se colgó, falló o el servidor no estaba listo.
def _salir(codigo, mensaje=None):
    if mensaje:
        print(mensaje, file=sys.stderr, flush=True)
    sys.exit(codigo)


def _error_inesperado(tipo, valor, traza):
    """Una traza sin capturar sale con 4 (falló), no con el 1 de Python, que un guion leería como «hay hallazgos». Un
    fichero o un módulo que no existen son de uso o de instalación: 2."""
    import os
    sys.__excepthook__(tipo, valor, traza)
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.flush()
        except Exception:  # noqa: BLE001
            pass
    os._exit(2 if issubclass(tipo, (FileNotFoundError, ModuleNotFoundError)) else 4)


sys.excepthook = _error_inesperado

if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

args = sys.argv[1:]
if len(args) < 6:
    _salir(2, __doc__)
salida = Path(args.pop(0))
opciones = {"--antes": None, "--despues": None, "--escala": "1", "--titulo": "", "--nota": ""}
resto = []
while args:
    a = args.pop(0)
    if a in opciones:
        opciones[a] = args.pop(0)
    else:
        resto.append(a)
antes, despues, escala_general = Path(opciones["--antes"]), Path(opciones["--despues"]), float(opciones["--escala"])


def letra(tam, negrita=False):
    for nombre in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if negrita else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            pass
    return ImageFont.load_default()


filas = []
for item in resto:
    item, _, escala_fila = item.rpartition("@") if "@" in item else (item, "", "")
    escala = float(escala_fila.replace(",", ".")) if escala_fila else escala_general
    nombre, _, recortes = item.partition(":")
    recortes = recortes.split(";") if recortes else []
    pares = []
    for i, carpeta in enumerate((antes, despues)):
        im = Image.open(carpeta / f"{nombre}.png").convert("RGB")
        recorte = recortes[min(i, len(recortes) - 1)] if recortes else ""
        if recorte:
            x, y, w, h = (int(v) for v in recorte.split(","))
            im = im.crop((x, y, x + w, y + h))
        if escala != 1:
            im = im.resize((max(1, int(im.width * escala)), max(1, int(im.height * escala))), Image.LANCZOS)
        pares.append(im)
    rotulo = nombre + (f"  ·  recorte {recortes[0]}" if recortes else "") + \
        (f"  ·  ×{str(round(escala, 2)).replace('.', ',')}" if escala != 1 else "")
    filas.append((rotulo, pares))

def partir(texto, fuente, ancho_max):
    """Parte el texto en líneas que quepan en ancho_max píxeles (por palabras; «\n» fuerza un salto)."""
    lineas = []
    for parrafo in texto.replace("\\n", "\n").split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = (actual + " " + palabra) if actual else palabra
            if actual and fuente.getlength(prueba) > ancho_max:
                lineas.append(actual)
                actual = palabra
            else:
                actual = prueba
        lineas.append(actual)
    return lineas


hueco, cabeza = 24, 74
ancho = max(max(p[0].width for _, p in filas) * 2 + hueco * 3, 520)
ancho = max(ancho, max(p[0].width + p[1].width for _, p in filas) + hueco * 3)
f_titulo, f_nota = letra(28, True), letra(20)
l_titulo = partir(opciones["--titulo"], f_titulo, ancho - 2 * hueco) if opciones["--titulo"] else []
l_nota = partir(opciones["--nota"], f_nota, ancho - 2 * hueco) if opciones["--nota"] else []
# una palabra más larga que la lámina: se ensancha para que nada quede cortado
ancho = max([ancho] + [int(f_titulo.getlength(x)) + 2 * hueco for x in l_titulo] + [int(f_nota.getlength(x)) + 2 * hueco for x in l_nota])
alto = (sum(max(p[0].height, p[1].height) + cabeza for _, p in filas) + hueco * (len(filas) + 1)
        + 38 * len(l_titulo) + (12 if l_titulo else 0) + 27 * len(l_nota) + (9 if l_nota else 0))
lam = Image.new("RGB", (ancho, alto), "white")
d = ImageDraw.Draw(lam)
y = hueco
for x in l_titulo:
    d.text((hueco, y), x, fill="black", font=f_titulo)
    y += 38
y += 12 if l_titulo else 0
for x in l_nota:
    d.text((hueco, y), x, fill=(50, 50, 50), font=f_nota)
    y += 27
y += 9 if l_nota else 0
for rotulo, (a, b) in filas:
    d.text((hueco, y), rotulo, fill=(60, 60, 60), font=letra(18))
    d.text((hueco, y + 34), "Antes", fill=(90, 90, 90), font=letra(20))
    d.text((hueco * 2 + a.width, y + 34), "Después", fill="black", font=letra(20, True))
    y += cabeza
    lam.paste(a, (hueco, y))
    lam.paste(b, (hueco * 2 + a.width, y))
    y += max(a.height, b.height) + hueco
lam.save(salida)
print(salida, lam.size, flush=True)
