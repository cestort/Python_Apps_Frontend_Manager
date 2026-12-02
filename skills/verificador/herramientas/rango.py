"""Rehace un rango de contraste que da un informe, desde el JSON de contraste.py, página a página.

Uso:
  rango.py <contraste.json> --firma TROZO [--color TROZO] [--tema oscuro] [--tipo texto|borde|icono]

De todas las filas cuya firma contiene TROZO: el peor por página («por_pagina»), cuántas páginas, casos, el peor y el
mejor de esas páginas y la mediana de cada firma. Sirve para comprobar frases como «entre 1,54 y 1,69:1 en 25 campos
de 8 pantallas»: la primera verificación real encontró que eran el peor y la mediana de UNA firma, y que con todas las
firmas del mismo tipo el rango era 1,17–1,81 en 15 pantallas.

Cada fila se juzga con SU mínimo (4,5 el texto normal; 3 la letra grande, los bordes y los iconos): «por debajo»
cuenta las páginas donde alguna fila baja del suyo, y si las filas elegidas tienen mínimos distintos se avisa y el
rango sale por tipo (un rango que mezcla texto con iconos no se puede citar como uno). Con el formato de contraste.py
del 30-11-2026 dice además cuántas filas de la firma quedaron APARTADAS (<medida>.apartados.json: fuera de la vista,
inestables, no medibles), que no entran en el rango, y las marcas «falla a veces», «barrido» y «en forma».

Códigos de salida: 0 hecho (da cifras, no juzga: nunca sale con 1); 2 uso incorrecto, o ninguna fila de la medida
tiene esa firma; 3 la firma solo está entre las filas apartadas (sin medir); 4 falló.
"""
import json
import statistics
import sys
from pathlib import Path

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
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

args = sys.argv[1:]
if {"-h", "--help"} & set(args) or not args or "--firma" not in args:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)
ruta = Path(args[0])
datos = json.loads(ruta.read_text(encoding="utf-8"))


def opcion(n):
    return args[args.index(n) + 1] if n in args else None


firma, color, tema, tipo = opcion("--firma"), opcion("--color"), opcion("--tema"), opcion("--tipo")


def elegida(f):
    return (firma in f["firma"] and (not color or color in f.get("color", "")) and (not tema or f["tema"] == tema)
            and (not tipo or f.get("tipo", "texto").startswith(tipo)))


filas = [f for f in datos if elegida(f)]
ruta_ap = ruta.with_name(ruta.stem + ".apartados.json")
apartadas = [a for a in json.loads(ruta_ap.read_text(encoding="utf-8")) if elegida(a)] if ruta_ap.exists() else None
if not filas:
    print("ninguna fila medida con esa firma"
          + (f"; apartadas: {sum(a.get('casos', 1) for a in apartadas)} casos" if apartadas else ""))
    sys.exit(3 if apartadas else 2)      # apartada: está, pero sin medir; si no, esa firma no está en la medida


def marcas(f):
    m = []
    if f.get("a_veces"):
        m.append("falla a veces" if not f.get("cumple") else "a veces")
    if f.get("barrido"):
        m.append(f"barrido {f['barrido']}")
    if f.get("en_forma"):
        m.append("en forma")
    return f"  [{'; '.join(m)}]" if m else ""


minimos = sorted({f.get("minimo", 4.5) for f in filas})
tipos = sorted({f.get("tipo", "texto") for f in filas})
print(f"{len(filas)} firmas · {sum(f['casos'] for f in filas)} casos · tipos: {', '.join(tipos)} · "
      f"mínimos: {', '.join(str(m) for m in minimos)}")
if len(minimos) > 1 or len(tipos) > 1:
    print("AVISO: las filas tienen mínimos o tipos distintos (texto 4,5; letra grande, bordes e iconos 3). Cada una se "
          "juzga con el suyo y el rango sale por tipo y mínimo: no se puede citar como un solo rango. Filtra con --tipo.")
for f in sorted(filas, key=lambda f: f["peor"]):
    print(f"  {f['tema']:6} peor {f['peor']:5.2f}  mediana {f['mediana']:5.2f}  mínimo {f.get('minimo', 4.5):<4} "
          f"×{f['casos']:<4} {f.get('tipo', 'texto')[:6]:6} {f['firma']}  {f.get('color', '')}{marcas(f)}")

grupos = {}
for f in filas:
    grupos.setdefault((f.get("tipo", "texto"), f.get("minimo", 4.5)), []).append(f)
if any(f.get("por_pagina") for f in filas):
    for (t, minimo), fs in sorted(grupos.items()):
        por_pagina = {}
        for f in fs:
            for p, v in (f.get("por_pagina") or {}).items():
                por_pagina[p] = min(por_pagina.get(p, 99), v)
        if not por_pagina:
            continue
        v = sorted(por_pagina.values())
        bajo = {p: x for p, x in por_pagina.items() if x < minimo}
        print(f"[{t}, mínimo {minimo}] peor por página: de {v[0]:.2f} a {v[-1]:.2f} (mediana {statistics.median(v):.2f}) "
              f"en {len(v)} páginas; por debajo de {minimo}: {len(bajo)}")
        for p, x in sorted(bajo.items(), key=lambda t: t[1])[:15]:
            print(f"    {x:5.2f}  {p}")
    # una página está «por debajo» si alguna fila baja de SU mínimo
    bajo_total = {p for f in filas for p, x in (f.get("por_pagina") or {}).items() if x < f.get("minimo", 4.5)}
    paginas = {p for f in filas for p in (f.get("por_pagina") or {})}
    print(f"páginas con alguna fila por debajo de su propio mínimo: {len(bajo_total)} de {len(paginas)}")
else:
    print("(el JSON no trae «por_pagina»: es de una versión anterior de contraste.py; el rango por página no se puede rehacer)")
if apartadas is None:
    print("(sin .apartados.json al lado: no sé si quedaron filas de esta firma sin medir)")
elif apartadas:
    por_cat = {}
    for a in apartadas:
        por_cat[a.get("categoria", "?")] = por_cat.get(a.get("categoria", "?"), 0) + a.get("casos", 1)
    print("APARTADAS con esta firma (no entran en el rango; ni cumplen ni fallan): "
          + ", ".join(f"{c} {n} casos" for c, n in sorted(por_cat.items())))
