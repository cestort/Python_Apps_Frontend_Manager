"""Monta lado a lado (antes | después) las capturas de dos carpetas hechas con capturar.py.

Uso: comparar.py carpeta_antes carpeta_despues carpeta_salida [--tope S]
Empareja por nombre de fichero y deja un JPG por pantalla y configuración.

Las capturas sin pareja se cuentan en los dos sentidos y se listan: las que solo están en el antes (una pantalla que
dejó de capturarse o falló) y las que solo están en el después (una pantalla, una pieza abierta o un foco nuevos). Ni
unas ni otras se montan, y ninguna cuenta como «sin cambios». Lo mismo, en _sin_pareja.txt dentro de la salida.
--tope S (600 por defecto): tiempo máximo; lo que quede sin montar se dice.
Códigos de salida: 0 todo montado; 3 si alguna queda sin montar o sin pareja; 2 uso incorrecto. No juzga si las
capturas cambian (eso es estilista/herramientas/comparar.py): nunca sale con 1.
"""
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:  # noqa: BLE001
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

args = sys.argv[1:]
if len(args) < 3 or args[0] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if args and args[0] in ("-h", "--help") else 2)
tope = 600.0
if "--tope" in args:
    i = args.index("--tope")
    tope = float(args[i + 1])
    del args[i:i + 2]

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

antes, despues, salida = (Path(a) for a in args[:3])
for c in (antes, despues):
    if not c.is_dir():
        _salir(2, f"no existe la carpeta {c}")
salida.mkdir(parents=True, exist_ok=True)
try:
    letra = ImageFont.truetype("arial.ttf", 20)
except OSError:
    letra = ImageFont.load_default()
nombres_a = {f.name for f in antes.glob("*.png")}
nombres_d = {f.name for f in despues.glob("*.png")}
solo_antes = sorted(nombres_a - nombres_d)
solo_despues = sorted(nombres_d - nombres_a)
comunes = sorted(nombres_a & nombres_d)
inicio = time.time()
montadas, sin_montar = 0, []
for nombre in comunes:
    if time.time() - inicio > tope:
        sin_montar.append(nombre)
        continue
    a, d = Image.open(antes / nombre).convert("RGB"), Image.open(despues / nombre).convert("RGB")
    hoja = Image.new("RGB", (a.width + d.width + 24, max(a.height, d.height) + 44), "#20242b")
    hoja.paste(a, (0, 44))
    hoja.paste(d, (a.width + 24, 44))
    dib = ImageDraw.Draw(hoja)
    dib.text((16, 10), "ANTES", fill="#ffffff", font=letra)
    dib.text((a.width + 40, 10), "DESPUÉS", fill="#ffffff", font=letra)
    destino = salida / (Path(nombre).stem + ".jpg")
    hoja.save(destino, quality=88)
    montadas += 1
    print(destino, flush=True)
lineas = [f"solo en el antes ({len(solo_antes)}):"] + [f"  {n}" for n in solo_antes] + \
         [f"solo en el después ({len(solo_despues)}):"] + [f"  {n}" for n in solo_despues]
(salida / "_sin_pareja.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
for n in solo_antes:
    print("sin pareja (solo en el antes):", n)
for n in solo_despues:
    print("sin pareja (solo en el después):", n)
print(f"montadas: {montadas} de {len(comunes)} parejas · sin pareja: {len(solo_antes) + len(solo_despues)} "
      f"({len(solo_antes)} solo en el antes, {len(solo_despues)} solo en el después; lista en {salida / '_sin_pareja.txt'})"
      + (f" · SIN MONTAR por el tope de {tope:.0f} s: {len(sin_montar)}" if sin_montar else ""))
sys.exit(3 if sin_montar or solo_antes or solo_despues else 0)   # lo que no se monta no se ha comparado
