"""Compara píxel a píxel dos carpetas de capturas y separa el ruido, por zonas.

Uso:
  comparar.py antes despues salida [--ruido antes_otra_vez [otra_toma ...]] [--margen PX] [--tope S]

Un píxel cuenta como distinto si algún canal cambia más de 2 (suavizado).

Ruido: con --ruido (las mismas capturas del «antes» hechas otra vez; puede ser más de una toma), la zona que cambia
sola entre tomas del mismo código (reloj, datos al azar, una animación) se aparta, ampliada --margen píxeles (8 por
defecto). Una captura del después es:
  - «igual»: 0 píxeles distintos;
  - «ruido»: solo cambia dentro de la zona que también cambia entre tomas del antes;
  - «cambio»: cambia FUERA de esa zona (se dice cuántos píxeles y dónde). Así un ruido en la cabecera no tapa un
    cambio real en el cuerpo de la misma captura.
Si las tomas del antes tienen distinto alto (contenido al azar de distinta longitud), no hay zona comparable: se
marca «ruido sin zona» y conviene repetir con datos fijos (semilla fija en el servidor) o mirar el HTML servido.

Sin pareja, en los dos sentidos: «solo_antes» (capturas que el después ya no tiene: una pantalla que falló o dejó de
capturarse) y «solo_despues» (pantallas, piezas abiertas o focos que solo están en el después). Ninguna cuenta como
igual. En resumen.json, «sin_pareja» es la suma de las dos listas.

Deja en <salida>, por cada captura que cambia: antes | después | mapa con los píxeles distintos en rojo, y
resumen.json. El veredicto de una consolidación es «0 cambios» y «0 sin pareja».
--tope S (1800 por defecto): tiempo máximo; lo que quede sin comparar va a «sin_comparar» y no cuenta como igual.
Códigos de salida: 0 todo igual (o solo ruido); 1 hay cambios; 3 alguna captura sin comparar, sin pareja o con ruido
sin zona comparable (manda sobre el 1); 2 uso incorrecto.
"""
import json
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
tope = float(args[args.index("--tope") + 1]) if "--tope" in args else 1800.0

from PIL import Image, ImageChops, ImageFilter  # noqa: E402

antes, despues, salida = (Path(a) for a in args[:3])
ruidos = []
if "--ruido" in args:
    i = args.index("--ruido") + 1
    while i < len(args) and not args[i].startswith("--"):
        ruidos.append(Path(args[i]))
        i += 1
margen = int(args[args.index("--margen") + 1]) if "--margen" in args else 8
salida.mkdir(parents=True, exist_ok=True)


def abrir(p):
    return Image.open(p).convert("RGB")


def mapa_de(ia, ib):
    """Máscara (L, 255 = distinto) o None si son iguales. Tamaños distintos: excepción."""
    if ia.size != ib.size:
        raise ValueError("tamaño")
    dif = ImageChops.difference(ia, ib)
    if dif.getbbox() is None:
        return None
    r, g, b = dif.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > 2 else 0)


def contar(mapa):
    return mapa.histogram()[255] if mapa else 0


for c in (antes, despues):
    if not c.is_dir():
        _salir(2, f"no existe la carpeta {c}")
res = {"iguales": [], "cambios": [], "ruido": [], "ruido_sin_zona": [], "sin_pareja": [], "solo_antes": [], "solo_despues": [],
       "sin_comparar": []}
res["solo_despues"] = sorted({f.name for f in despues.glob("*.png")} - {f.name for f in antes.glob("*.png")})
inicio = time.time()
for a in sorted(antes.glob("*.png")):
    d = despues / a.name
    if not d.exists():
        res["solo_antes"].append(a.name)
        continue
    if time.time() - inicio > tope:
        res["sin_comparar"].append(a.name)
        continue
    ia, idd = abrir(a), abrir(d)
    try:
        mapa = mapa_de(ia, idd)
    except ValueError:
        mapa = "tamaño"
    if mapa is None or (mapa != "tamaño" and contar(mapa) == 0):   # o diferencias por debajo del umbral
        res["iguales"].append(a.name)
        continue
    # zona de ruido: lo que cambia entre tomas del antes
    zona, sin_zona = None, False
    for r in ruidos:
        if not (r / a.name).exists():
            continue
        try:
            m = mapa_de(ia, abrir(r / a.name))
        except ValueError:
            sin_zona = True
            continue
        if m:
            zona = m if zona is None else ImageChops.lighter(zona, m)
    if mapa == "tamaño":
        if sin_zona or zona is not None:
            res["ruido_sin_zona"].append(a.name)
        else:
            res["cambios"].append({"captura": a.name, "pixeles": -1, "por_ciento": 100, "zona": "tamaño distinto",
                                   "tamanos": [ia.size, idd.size]})
        continue
    fuera = mapa
    if zona is not None:
        ampliada = zona.filter(ImageFilter.MaxFilter(2 * margen + 1)) if margen else zona
        fuera = ImageChops.subtract(mapa, ampliada)
    n_fuera = contar(fuera)
    if n_fuera == 0 and zona is not None:
        res["ruido"].append(a.name)
        continue
    if n_fuera == 0 and sin_zona:
        res["ruido_sin_zona"].append(a.name)
        continue
    fila = {"captura": a.name, "pixeles": n_fuera, "pixeles_total": contar(mapa),
            "por_ciento": round(100 * n_fuera / (ia.width * ia.height), 3), "zona": fuera.getbbox(),
            "con_ruido_al_lado": zona is not None}
    res["cambios"].append(fila)
    marcado = idd.copy()
    marcado.paste((230, 0, 0), mask=fuera)
    lado = Image.new("RGB", (ia.width * 3, ia.height), "white")
    for k, im in enumerate((ia, idd, marcado)):
        lado.paste(im, (k * ia.width, 0))
    lado.thumbnail((2400, 2400))
    lado.save(salida / a.name)
res["cambios"].sort(key=lambda f: -f["pixeles"])
res["sin_pareja"] = res["solo_antes"] + res["solo_despues"]
(salida / "resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
limpios = [f for f in res["cambios"] if not f.get("con_ruido_al_lado")]
print(f"iguales: {len(res['iguales'])}  cambios: {len(res['cambios'])} ({len(limpios)} en capturas sin ruido, "
      f"{len(res['cambios']) - len(limpios)} junto a ruido: compruébalos)  ruido: {len(res['ruido'])}  "
      f"ruido sin zona: {len(res['ruido_sin_zona'])}  sin pareja: {len(res['sin_pareja'])} "
      f"({len(res['solo_antes'])} solo en el antes, {len(res['solo_despues'])} solo en el después)"
      + (f"  SIN COMPARAR por el tope de {tope:.0f} s: {len(res['sin_comparar'])}" if res["sin_comparar"] else ""))
for f in res["cambios"]:
    extra = " (además de ruido en otra zona)" if f.get("con_ruido_al_lado") else ""
    print(f"  {f['por_ciento']:7.3f} %  {f['captura']}  zona {f['zona']}{extra}")
if res["ruido"]:
    print("ruido (solo cambia donde también cambia entre tomas del antes): " + ", ".join(res["ruido"]))
if res["ruido_sin_zona"]:
    print("ruido sin zona comparable (tomas del antes de distinto alto): " + ", ".join(res["ruido_sin_zona"])
          + " — repite con datos fijos o compara el HTML servido")
for clave, rotulo in (("solo_antes", "solo en el antes"), ("solo_despues", "solo en el después")):
    if res[clave]:
        print(f"sin pareja, {rotulo} ({len(res[clave])}): " + ", ".join(res[clave][:20]) + (" …(resumen.json)" if len(res[clave]) > 20 else ""))
if res["sin_comparar"] or res["sin_pareja"] or res["ruido_sin_zona"]:
    print("Código de salida 3: hay capturas sin comparar, sin pareja o con ruido sin zona comparable; no cuentan "
          "como iguales.", flush=True)
    sys.exit(3)
sys.exit(1 if res["cambios"] else 0)
