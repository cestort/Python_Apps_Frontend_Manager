"""Las cifras citables de una medición de contraste, sacadas del JSON (no a mano).

Uso:
  cifras.py despues.json [--antes antes.json] [--tinta NOMBRE=COLOR ...] [--filtro TROZO] [--max N]
            [--salida cifras.md]

Pega en el informe lo que sale de aquí, no lo que se lee mirando el JSON o la lista de regresiones. Las tres
equivocaciones que lo motivan (pruebas reales de noviembre de 2026):
  - «borde de los campos 1,54–1,69 en 8 pantallas»: era el peor y la mediana de UNA firma; con todas las firmas del
    mismo tipo, página a página, era 1,17–1,81 en 15 pantallas;
  - «la mayor bajada es el h2»: era la segunda de la lista; la mayor era `a.btn.btn-secondary`;
  - «100 firmas»: eran 50 firmas medidas en dos temas (100 filas).

Qué saca, por categoría (cada tinta de texto por su color normalizado; el borde de los campos y los iconos sin
texto, que contraste.py mide desde el 30-11-2026, aparte):
  - filas (firma × color × tema), firmas distintas, temas, pantallas y casos, dicho así, sin mezclar;
  - el RANGO REAL: el peor por pantalla de todas las firmas de la categoría, de mínimo a máximo («por_pagina»);
  - el PEOR CASO con su firma, su pantalla, su tema y un ejemplo de texto;
  - lo que no llega: filas y pantallas por debajo del mínimo.
Con --antes, además, por categoría de tinta del ANTES:
  - pares comparados (misma firma, color y tema; o la misma firma con el color cambiado, o la misma pieza con otra
    etiqueta, como en regresiones.py), y cuántos bajan;
  - la MAYOR BAJADA, con su firma, cifras y pantallas, y la segunda (para no confundirlas);
  - página a página: pares, bajadas que cruzan el mínimo y la mayor bajada en una pantalla.
--tinta papel="rgb(235, 232, 223)" pone nombre a una tinta (se compara por el color normalizado, #rrggbb).
--filtro TROZO   solo las firmas que contienen TROZO (p. ej. «.main-content» o «btn»).
--max N          cuántas categorías de tinta enseñar (por casos; 12 por defecto). El borde sale siempre.
Si al lado está el «.apartados.json» de contraste.py, dice cuánto quedó apartado (recortado, inestable, no medible):
eso no se cita como contraste.

Códigos de salida: 0 hecho (da cifras, no juzga: nunca sale con 1); 2 uso incorrecto o un fichero que no existe;
4 falló.
"""
import json
import re
import statistics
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

args = sys.argv[1:]
if args and args[0] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)
if not args or args[0].startswith("--"):
    _salir(2, __doc__)
ruta_d = Path(args.pop(0))


def opcion(n, defecto=None):
    if n in args:
        i = args.index(n)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


ruta_a = opcion("--antes")
filtro = opcion("--filtro")
maximo = int(opcion("--max", "12"))
salida = opcion("--salida")
tintas = {}
while "--tinta" in args:
    nombre, _, color = opcion("--tinta").partition("=")
    tintas[nombre] = color


def a_hex(color):
    """«rgb(1, 2, 3)», «rgba(…)», «color(srgb .1 .2 .3)» o «#abc» → «#rrggbb» (sin alfa salvo que no sea 1)."""
    if not color:
        return ""
    c = color.strip().lower()
    if c.startswith("#"):
        h = c[1:]
        if len(h) in (3, 4):
            h = "".join(x * 2 for x in h)
        return "#" + h[:6] + (h[6:8] if len(h) == 8 and h[6:8] != "ff" else "")
    nums = [float(x) for x in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", c)]
    if c.startswith("color(") and len(nums) >= 3:
        rgb = [v * 255 for v in nums[:3]]
        alfa = nums[3] if len(nums) > 3 else 1
    elif c.startswith("rgb") and len(nums) >= 3:
        rgb = nums[:3]
        alfa = nums[3] if len(nums) > 3 else 1
    else:
        return c
    return "#" + "".join(f"{max(0, min(255, int(round(v)))):02x}" for v in rgb) + ("" if alfa >= 0.999 else f"{int(round(alfa * 255)):02x}")


nombre_tinta = {a_hex(c): n for n, c in tintas.items()}


def num(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def cargar(ruta):
    filas = json.loads(Path(ruta).read_text(encoding="utf-8"))
    return [f for f in filas if not filtro or filtro in f["firma"]]


FIJAS = ("borde de campo", "iconos sin texto")   # categorías que no son una tinta: salen siempre, con mínimo 3:1


def categoria(f):
    if f.get("tipo", "texto") == "icono":
        return "iconos sin texto"
    if f.get("tipo", "texto") != "texto":
        return "borde de campo"
    h = f.get("hex") or a_hex(f.get("color", ""))
    return f"tinta {nombre_tinta[h]} ({h})" if h in nombre_tinta else f"tinta {h}"


def por_pagina(f):
    return f.get("por_pagina") or ({f["peor_pagina"]: f["peor"]} if f.get("peor_pagina") else {})


D = cargar(ruta_d)
A = cargar(ruta_a) if ruta_a else None
lineas = []
p = lineas.append
citables = []


def resumen(filas, titulo):
    temas = sorted({f["tema"] for f in filas})
    firmas = {(f.get("tipo", "texto"), f["firma"]) for f in filas}
    pantallas = {n for f in filas for n in (f.get("paginas") or por_pagina(f))}
    p(f"## {titulo}: {Path(ruta_d if titulo == 'Después' else ruta_a).name}")
    p("")
    p(f"- Filas (firma × color × tema): **{len(filas)}**; firmas distintas (sin color ni tema): **{len(firmas)}**; "
      f"temas: {len(temas)} ({', '.join(temas)}); pantallas: {len(pantallas)}; casos: {sum(f.get('casos', 0) for f in filas)}")
    p(f"- No llegan: {sum(not f['cumple'] for f in filas)} filas "
      f"({len({(f.get('tipo'), f['firma']) for f in filas if not f['cumple']})} firmas)")
    p("")
    return len(filas), len(firmas), len(temas), len(pantallas)


def categorias(filas):
    grupos = {}
    for f in filas:
        grupos.setdefault(categoria(f), []).append(f)
    return grupos


def tabla_categorias(filas, lado):
    grupos = categorias(filas)
    orden = sorted(grupos, key=lambda c: (c not in FIJAS, -sum(f.get("casos", 0) for f in grupos[c])))
    enseñadas = [c for c in orden if c in FIJAS] + [c for c in orden if c not in FIJAS][:maximo]
    p("| Categoría | Filas | Firmas | Temas | Pantallas | Casos | Rango real por pantalla (mín.–máx.) | Peor caso | No llegan (filas · pantallas) |")
    p("|---|---|---|---|---|---|---|---|---|")
    for c in enseñadas:
        fs = grupos[c]
        pp = {}
        for f in fs:
            for n, v in por_pagina(f).items():
                k = (f["tema"], n)
                pp[k] = min(pp.get(k, 99), v)
        peor = min(fs, key=lambda f: f["peor"])
        minimo = min(f["minimo"] for f in fs)
        bajo_pant = {n for f in fs for n, v in por_pagina(f).items() if v < f["minimo"]}
        rango = f"{num(min(pp.values()))}–{num(max(pp.values()))}" if pp else "¿? (sin «por_pagina»)"
        firmas = {f["firma"] for f in fs}
        temas = {f["tema"] for f in fs}
        pantallas = {n for (_, n) in pp}
        p(f"| {c} | {len(fs)} | {len(firmas)} | {len(temas)} | {len(pantallas)} | {sum(f.get('casos', 0) for f in fs)} | "
          f"{rango} | {num(peor['peor'])} `{peor['firma']}` en {peor.get('peor_pagina', '¿?')} ({peor['tema']})"
          f"{' «' + peor['ejemplo'] + '»' if peor.get('ejemplo') else ''} | "
          f"{sum(not f['cumple'] for f in fs)} · {len(bajo_pant)} |")
        if pp:
            citables.append(f"{lado} · {c}: {num(min(pp.values()))}–{num(max(pp.values()))}:1 (peor por pantalla) en "
                            f"{len(pantallas)} pantallas, {len(firmas)} firmas"
                            f"{f' en {len(temas)} temas' if len(temas) > 1 else ''}; peor `{peor['firma']}` "
                            f"{num(peor['peor'])} en {peor.get('peor_pagina', '¿?')}"
                            + (f"; por debajo del mínimo de su tamaño (4,5:1; 3:1 la letra grande): {len(bajo_pant)} pantallas"
                               if bajo_pant and c not in FIJAS else
                               f"; por debajo de 3:1: {len(bajo_pant)} pantallas" if bajo_pant else "; todas llegan"))
    resto = [c for c in orden if c not in enseñadas]
    if resto:
        p(f"\n(y {len(resto)} tintas más, con {sum(len(grupos[c]) for c in resto)} filas: --max {len(orden)} para verlas)")
    p("")


def emparejar(A, D):
    """Pares (a, d, cómo) entre las dos mediciones, como regresiones.py: misma firma y color; si no, la misma firma con
    el color cambiado (un candidato por lado); si no, la misma pieza con otra etiqueta (mismas clases y texto)."""
    clave = lambda f: (f["tema"], f.get("tipo", "texto"), f["firma"], f.get("color", ""))
    ia = {clave(f): f for f in A}
    pares, libres_a, libres_d = [], dict(ia), []
    for d in D:
        a = ia.get(clave(d))
        if a:
            pares.append((a, d, "igual"))
            libres_a.pop(clave(d), None)
        else:
            libres_d.append(d)
    sin_color = {}
    for k, a in libres_a.items():
        sin_color.setdefault(k[:3], []).append(a)
    resto_d = []
    for d in libres_d:
        cand = sin_color.get(clave(d)[:3], [])
        otras_d = [x for x in libres_d if clave(x)[:3] == clave(d)[:3]]
        if len(cand) == 1 and len(otras_d) == 1:
            pares.append((cand[0], d, "color cambiado"))
            libres_a.pop(clave(cand[0]), None)
            sin_color[clave(d)[:3]] = []
        else:
            resto_d.append(d)

    def partes(firma):
        sup, _, el = firma.rpartition(" › ")
        etiqueta, _, clases = el.partition(".")
        return sup, etiqueta, clases

    for d in resto_d:
        sd, ed, cd = partes(d["firma"])
        cand = [a for k, a in libres_a.items() if k[0] == d["tema"] and k[1] == d.get("tipo", "texto")
                and partes(a["firma"])[0] == sd and partes(a["firma"])[2] == cd and partes(a["firma"])[1] != ed
                and a.get("ejemplo", "") == d.get("ejemplo", "") and a.get("color", "") == d.get("color", "")]
        if len(cand) == 1:
            pares.append((cand[0], d, "otra etiqueta"))
            libres_a.pop(clave(cand[0]), None)
    return pares


def bajadas(pares):
    grupos = {}
    for a, d, como in pares:
        grupos.setdefault(categoria(a), []).append((a, d, como))
    orden = sorted(grupos, key=lambda c: (c not in FIJAS, -len(grupos[c])))
    p("| Categoría (tinta del antes) | Pares | Bajan > 0,3 | Regresiones | Mayor bajada | Segunda | Página a página: pares · cruzan el mínimo · mayor bajada |")
    p("|---|---|---|---|---|---|---|")
    for c in orden[:maximo + 1]:
        ps = grupos[c]
        orden_b = sorted(ps, key=lambda t: t[0]["peor"] - t[1]["peor"], reverse=True)
        regres = [t for t in ps if t[0]["cumple"] and not t[1]["cumple"]]
        bajan = [t for t in ps if t[0]["peor"] - t[1]["peor"] > 0.3]

        def describe(t):
            a, d, como = t
            pags = sorted(set(por_pagina(a)) & set(por_pagina(d)))
            extra = "" if como == "igual" else f" ({como}: {a['firma'].rpartition(' › ')[2]} {a.get('color', '')} → {d['firma'].rpartition(' › ')[2]} {d.get('color', '')})"
            return (f"`{d['firma']}` {num(a['peor'])} → {num(d['peor'])} (−{num(a['peor'] - d['peor'])}) "
                    f"en {len(pags)} pantallas{extra}")

        mayor = describe(orden_b[0]) if orden_b and orden_b[0][0]["peor"] > orden_b[0][1]["peor"] else "ninguna baja"
        segunda = describe(orden_b[1]) if len(orden_b) > 1 and orden_b[1][0]["peor"] > orden_b[1][1]["peor"] else "—"
        n_pp, cruzan, mayor_pp = 0, 0, None
        for a, d, _ in ps:
            pa, pd = por_pagina(a), por_pagina(d)
            for n in set(pa) & set(pd):
                n_pp += 1
                if pa[n] >= d["minimo"] > pd[n]:
                    cruzan += 1
                b = pa[n] - pd[n]
                if mayor_pp is None or b > mayor_pp[0]:
                    mayor_pp = (b, d["firma"], n, pa[n], pd[n])
        pp_txt = f"{n_pp} · {cruzan} · " + (f"`{mayor_pp[1]}` {num(mayor_pp[3])} → {num(mayor_pp[4])} en {mayor_pp[2]}"
                                            if mayor_pp and mayor_pp[0] > 0 else "ninguna baja")
        p(f"| {c} | {len(ps)} | {len(bajan)} | {len(regres)} | {mayor} | {segunda} | {pp_txt} |")
        if orden_b and orden_b[0][0]["peor"] > orden_b[0][1]["peor"]:
            citables.append(f"Antes → después · {c}: la mayor bajada es {describe(orden_b[0])}; "
                            f"{len(regres)} regresiones en {len(ps)} pares ({n_pp} pares página a página, {cruzan} cruzan el mínimo)")
    p("")


p(f"# Cifras citables · {ruta_d.name}" + (f" frente a {Path(ruta_a).name}" if ruta_a else "")
  + (f" · solo firmas con «{filtro}»" if filtro else ""))
p("")
p("Sale de los JSON; cópialas tal cual. «Filas» = firma × color × tema; «firmas» = distintas sin color ni tema; "
  "«rango real» = el peor de cada pantalla, de todas las firmas de la categoría.")
p("")
n_d = resumen(D, "Después")
tabla_categorias(D, "Después")
if A is not None:
    n_a = resumen(A, "Antes")
    tabla_categorias(A, "Antes")
    pares = emparejar(A, D)
    como = {}
    for _, _, c in pares:
        como[c] = como.get(c, 0) + 1
    pag_a = {n for f in A for n in f.get("paginas", [])}
    pag_d = {n for f in D for n in f.get("paginas", [])}
    p("## Antes → después")
    p("")
    if pag_a != pag_d:
        p(f"**AVISO: no se midieron las mismas pantallas** ({len(pag_a)} antes, {len(pag_d)} después, "
          f"{len(pag_a & pag_d)} en común): las bajadas no son comparables.")
        p("")
    p(f"- Pares: {len(pares)} ({', '.join(f'{k}: {v}' for k, v in sorted(como.items()))}); "
      f"regresiones (cumplía y deja de cumplir): {sum(a['cumple'] and not d['cumple'] for a, d, _ in pares)}")
    p("")
    bajadas(pares)
for ruta in [ruta_d] + ([Path(ruta_a)] if ruta_a else []):
    ap = ruta.with_name(ruta.stem + ".apartados.json")
    if ap.exists():
        lista = json.loads(ap.read_text(encoding="utf-8"))
        cats = {}
        for a in lista:
            if filtro and filtro not in a["firma"]:
                continue
            c = cats.setdefault(a["categoria"], [0, 0, set()])
            c[0] += 1
            c[1] += a["casos"]
            c[2].update(a["paginas"])
        p(f"Apartados en {ap.name} (no se citan como contraste): "
          + ("; ".join(f"{k}: {v[0]} firmas, {v[1]} casos, {len(v[2])} pantallas" for k, v in sorted(cats.items())) or "ninguno"))
        p("")
p("## Frases citables")
p("")
for c in citables:
    p(f"- {c}")
texto = "\n".join(lineas) + "\n"
print(texto)
if salida:
    Path(salida).write_text(texto, encoding="utf-8")
