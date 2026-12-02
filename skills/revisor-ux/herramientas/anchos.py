"""Los anchos que hay que probar en una página: los puntos de corte de sus media queries, a cada lado.

Uso:
  anchos.py --adaptador adaptador.py [patrón ...] [--json salida.json] [--tope S]
  anchos.py --urls URL [URL ...] [--json salida.json] [--tope S]

Abre cada página a 1440 px, lee todas las hojas CSS que sirve (enlazadas, <style>, @import; las de otro origen, que el
navegador no deja leer, se descargan aparte) y saca los cortes de ancho de las media queries: min-width, max-width y
la sintaxis de rangos (width >= 600px, 600px < width <= 900px), en px, em o rem (1em = 16px). Las de solo impresión y
las de contenedor (@container, que no dependen de la ventana) no cuentan.

Por cada corte propone los dos anchos que lo rodean: el último sin la regla y el primero con ella. Para
max-width: 991.98px son 991 y 992; para min-width: 992px, 991 y 992. Añade siempre 390 y 1280. Así no se afirma
«por debajo de X no cambia nada» sin haber mirado cada corte de la plantilla.

Altos: hace lo mismo con las media queries de alto (min-height, max-height, height <= …) y propone los altos que
hay que probar: 600 y 900 siempre, más los dos lados de cada corte de alto. Una ventana baja (un portátil con la barra
de tareas, un móvil apaisado) saca rebotes que a 900 no se ven. Las condiciones de orientación (portrait/landscape)
dependen de la relación ancho/alto: se cuentan y se avisa.

Imprime, por página, los cortes (con cuántas reglas y de qué hojas), la lista de anchos y la de altos. capturar.py lo
usa con --anchos auto. Como módulo: cortes_de_pagina(page) -> (cortes, hojas_no_leidas), proponer(cortes) -> [anchos],
cortes_completos(page) -> {"ancho": cortes, "alto": cortes, "orientacion": n, "hojas_no_leidas": [...]} y
proponer_altos(cortes_alto) -> [altos].
--tope S: tiempo máximo (600 s por defecto); las páginas que queden se dicen sin medir y el código de salida es 3.
--colgado S: si una página no avanza en S segundos (90), el vigilante corta: escribe lo medido (con --json), nombra la
página colgada y las que faltaban, y sale con código 4. Código 3 también si alguna página falló (una que responde con
una página de error ≥400 que el adaptador no declara en ESTADOS_ESPERADOS, o cuyo servidor no responde, sale «FALLO
… NO MEDIDA» con el motivo); 2, uso incorrecto.
No juzga nada: nunca sale con 1.
"""
import importlib.util
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

SIEMPRE = (390, 1280)
MINIMO, MAXIMO = 240, 3840
SIEMPRE_ALTOS = (600, 900)
MINIMO_ALTO, MAXIMO_ALTO = 300, 2160

LEER_HOJAS = r"""() => {
  const conds = [], sinLeer = [];
  const visita = (reglas, hoja) => {
    for (const r of reglas) {
      if (typeof CSSContainerRule !== "undefined" && r instanceof CSSContainerRule) { visita(r.cssRules, hoja); continue; }
      if (r instanceof CSSMediaRule) { conds.push([r.conditionText || r.media.mediaText, hoja]); visita(r.cssRules, hoja); continue; }
      if (r instanceof CSSImportRule) {
        if (r.media && r.media.mediaText) conds.push([r.media.mediaText, r.href || hoja]);
        try { if (r.styleSheet) visita(r.styleSheet.cssRules, r.href || hoja); } catch (e) { sinLeer.push(r.href); }
        continue;
      }
      if (r.cssRules) visita(r.cssRules, hoja);     // @supports, @layer…
    }
  };
  for (const s of document.styleSheets) {
    const hoja = s.href || "<style> de la página";
    if (s.media && s.media.mediaText) conds.push([s.media.mediaText, hoja]);
    try { visita(s.cssRules, hoja); } catch (e) { if (s.href) sinLeer.push(s.href); }
  }
  for (const l of document.querySelectorAll("link[rel~=stylesheet][media]")) conds.push([l.media, l.href]);
  return { conds, sinLeer };
}"""

_UNIDAD = {"px": 1, "em": 16, "rem": 16}
_NUM = r"([\d.]+)\s*(px|em|rem)"
_OPUESTO = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}


def _a_px(v, u):
    return float(v) * _UNIDAD[u]


def _limites(cond, eje="width"):
    """[(px, sentido)] de una condición; sentido '>=' (se aplica desde ese ancho), '>' , '<=' o '<'.
    eje: «width» (por defecto) o «height»."""
    c = cond.lower()
    if "print" in c and not re.search(r"\b(screen|all)\b", c):
        return []
    out = []
    for tipo, v, u in re.findall(r"(?<![-\w])(min|max)-" + eje + r"\s*:\s*" + _NUM, c):
        out.append((_a_px(v, u), ">=" if tipo == "min" else "<="))
    for op, v, u in re.findall(r"(?<![-\w])" + eje + r"\s*(>=|<=|>|<)\s*" + _NUM, c):
        out.append((_a_px(v, u), op))
    for v, u, op in re.findall(_NUM + r"\s*(>=|<=|>|<)\s*" + eje + r"(?![-\w])", c):
        out.append((_a_px(v, u), _OPUESTO[op]))
    return out


def _lados(px, sentido):
    """Los dos anchos enteros que rodean el corte: el último sin la regla y el primero con ella (o al revés)."""
    if sentido == ">=":
        primero = math.ceil(px)                 # se aplica desde aquí
    elif sentido == ">":
        primero = math.floor(px) + 1
    elif sentido == "<=":
        primero = math.floor(px) + 1            # deja de aplicarse aquí
    else:   # "<"
        primero = math.ceil(px)
    return primero - 1, primero


def analizar(conds, eje="width"):
    """De [(condición, hoja)] a cortes: [{"valor", "sentido", "lados", "reglas", "hojas"}]."""
    cortes = defaultdict(lambda: {"reglas": 0, "hojas": defaultdict(int)})
    for cond, hoja in conds:
        for px, sentido in _limites(cond, eje):
            d = cortes[(round(px, 2), sentido)]
            d["reglas"] += 1
            d["hojas"][Path(str(hoja).split("?")[0]).name or str(hoja)] += 1
    out = []
    for (px, sentido), d in sorted(cortes.items()):
        a, b = _lados(px, sentido)
        out.append({"valor": px, "sentido": sentido, "lados": [a, b], "reglas": d["reglas"],
                    "hojas": dict(sorted(d["hojas"].items(), key=lambda x: -x[1]))})
    return out


def proponer(cortes):
    anchos = set(SIEMPRE)
    for c in cortes:
        anchos.update(w for w in c["lados"] if MINIMO <= w <= MAXIMO)
    return sorted(anchos)


def proponer_altos(cortes_alto):
    altos = set(SIEMPRE_ALTOS)
    for c in cortes_alto:
        altos.update(h for h in c["lados"] if MINIMO_ALTO <= h <= MAXIMO_ALTO)
    return sorted(altos)


def _condiciones_de_texto(css, hoja):
    conds = [(m.strip(), hoja) for m in re.findall(r"@media\s+([^{]+)\{", css)]
    conds += [(m.strip(), hoja) for m in re.findall(r"@import\s+[^;]*?\)\s*([^;]*\bwidth[^;]*);", css)]
    return conds


def cortes_de_pagina(page):
    """Lee las hojas de la página ya cargada. Devuelve (cortes, hojas que no se pudieron leer)."""
    conds, no_leidas = _condiciones(page)
    return analizar(conds), no_leidas


def cortes_completos(page):
    """Cortes de ancho y de alto, cuántas condiciones de orientación hay y qué hojas no se pudieron leer."""
    conds, no_leidas = _condiciones(page)
    orient = sum(1 for c, _ in conds if "orientation" in c.lower())
    return {"ancho": analizar(conds), "alto": analizar(conds, "height"), "orientacion": orient, "hojas_no_leidas": no_leidas}


def _condiciones(page):
    r = page.evaluate(LEER_HOJAS)
    conds = [tuple(x) for x in r["conds"]]
    no_leidas = []
    for href in dict.fromkeys(h for h in r["sinLeer"] if h):
        try:
            resp = page.request.get(href, timeout=10000)
            if not resp.ok:
                raise RuntimeError(f"HTTP {resp.status}")
            conds += _condiciones_de_texto(resp.text(), href)
        except Exception as e:  # noqa: BLE001 — sin red, una hoja de CDN no se lee: se dice
            no_leidas.append(f"{href} ({type(e).__name__}: {str(e).splitlines()[0][:60]})")
    return conds, no_leidas


def _cargar_paginas(args):
    adaptador = None
    if args and args[0] == "--adaptador":
        spec = importlib.util.spec_from_file_location("adaptador_ux", Path(args[1]).resolve())
        adaptador = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adaptador)
        return adaptador, adaptador.paginas(args[2:])
    if args and args[0] == "--urls":
        return None, [(u.rstrip("/").rsplit("/", 1)[-1] or "inicio", u) for u in args[1:]]
    _salir(2, __doc__)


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


def _arrancar(adaptador):
    """adaptador.arrancar(): un servidor que no arranca es «no estaba listo» (4), aunque el adaptador corte con un
    SystemExit("…"), que saldría con 1."""
    try:
        adaptador.arrancar()
    except SystemExit as e:
        if e.code in (None, 0, 2, 3, 4):
            raise
        _salir(4, e.code if isinstance(e.code, str) else f"el adaptador cortó al arrancar (código {e.code})")


def main(argv):
    import time
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", line_buffering=True)
        except Exception:  # noqa: BLE001
            pass
    args = list(argv)
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    ruta_json = None
    if "--json" in args:
        i = args.index("--json")
        ruta_json = args[i + 1]
        del args[i:i + 2]
    tope, colgado = 600.0, 90.0
    for op in ("--tope", "--colgado"):
        if op in args:
            i = args.index(op)
            v = float(args[i + 1])
            del args[i:i + 2]
            if op == "--tope":
                tope = v
            else:
                colgado = v
    inicio = time.time()
    adaptador, paginas = _cargar_paginas(args)
    from playwright.sync_api import sync_playwright
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import comun_navegador as cn
    salida = {}
    if adaptador and hasattr(adaptador, "arrancar"):
        _arrancar(adaptador)
    # vigilante: una llamada al navegador que no vuelve no deja el proceso colgado para siempre
    import os
    import threading
    estado = {"ultimo": time.time(), "pagina": None, "fin": False}

    def vigilar():
        while not estado["fin"]:
            time.sleep(2)
            if time.time() - estado["ultimo"] > colgado:
                print(f"CORTE: {colgado:.0f} s sin avance en {estado['pagina']}; salgo con código 4", file=sys.stderr, flush=True)
                try:
                    salida[estado["pagina"]] = {"error": f"sin medir: el vigilante cortó tras {colgado:.0f} s colgada"}
                    for n, u in paginas:
                        salida.setdefault(n, {"url": u, "error": "sin medir: el vigilante cortó antes de llegar"})
                    if ruta_json:
                        Path(ruta_json).write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
                    for n, d in salida.items():
                        if "error" in d:
                            print(f"{n}: {d['error']}", flush=True)
                    if adaptador and hasattr(adaptador, "parar"):
                        adaptador.parar()
                finally:
                    os._exit(4)

    threading.Thread(target=vigilar, daemon=True).start()
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch()
            ctx = nav.new_context(viewport={"width": 1440, "height": 900},
                                  locale=getattr(adaptador, "IDIOMA", "es-ES") if adaptador else "es-ES")
            for nombre, url in paginas:
                if time.time() - inicio > tope:
                    salida[nombre] = {"url": url, "error": f"sin medir: tope de {tope:.0f} s"}
                    continue
                print(f"{nombre}…", flush=True)
                estado["ultimo"], estado["pagina"] = time.time(), nombre
                page = ctx.new_page()
                page.set_default_timeout(30000)
                try:
                    if adaptador and hasattr(adaptador, "preparar"):
                        import inspect
                        n = len(inspect.signature(adaptador.preparar).parameters)
                        adaptador.preparar(page, *((nombre, url)[:max(0, n - 1)]))
                    # una página de error (≥400 no declarado en ESTADOS_ESPERADOS) o un servidor que no responde: FALLO
                    # con el motivo, nunca los cortes de la página de error
                    cn.ir(page, url, adaptador, nombre, wait_until="networkidle", timeout=20000)
                    cc = cortes_completos(page)
                    salida[nombre] = {"url": url, "anchos": proponer(cc["ancho"]), "cortes": cc["ancho"],
                                      "altos": proponer_altos(cc["alto"]), "cortes_alto": cc["alto"],
                                      "orientacion": cc["orientacion"], "hojas_no_leidas": cc["hojas_no_leidas"]}
                except Exception as e:  # noqa: BLE001
                    salida[nombre] = {"url": url, "error": f"{type(e).__name__}: {str(e).splitlines()[0][:120]}"}
                finally:
                    page.close()
            nav.close()
    finally:
        estado["fin"] = True
        if adaptador and hasattr(adaptador, "parar"):
            adaptador.parar()
    for nombre, d in salida.items():
        if "error" in d:
            print(f"{nombre}: FALLO {d['error']}")
            continue
        print(f"{nombre}: anchos {', '.join(map(str, d['anchos']))}")
        for c in d["cortes"]:
            hojas = ", ".join(f"{h} {n}" for h, n in list(c["hojas"].items())[:3])
            print(f"   width {c['sentido']} {c['valor']:g}px → {c['lados'][0]} | {c['lados'][1]}   ({c['reglas']} reglas: {hojas})")
        print(f"   altos: {', '.join(map(str, d['altos']))}")
        for c in d["cortes_alto"]:
            print(f"   height {c['sentido']} {c['valor']:g}px → {c['lados'][0]} | {c['lados'][1]}   ({c['reglas']} reglas)")
        if d["orientacion"]:
            print(f"   aviso: {d['orientacion']} condiciones de orientación (portrait/landscape): dependen de ancho y alto a la vez")
        for h in d["hojas_no_leidas"]:
            print(f"   sin leer: {h}")
    if ruta_json:
        Path(ruta_json).write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"en {ruta_json}")
    sin_medir = [n for n, d in salida.items() if d.get("error", "").startswith("sin medir")]
    if sin_medir:
        print(f"SIN MEDIR (tope de {tope:.0f} s): {', '.join(sin_medir)}", file=sys.stderr, flush=True)
        return 3
    return 3 if any("error" in d for d in salida.values()) else 0      # una página que falla queda sin medir


if __name__ == "__main__":
    sys.excepthook = _error_inesperado
    sys.exit(main(sys.argv[1:]))
