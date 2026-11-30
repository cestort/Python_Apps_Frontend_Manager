"""Comprobaciones de una muestra del catálogo (catalogo.md, paso 4) que no son de contraste.

Uso:
  comprobar_muestra.py <muestra.html> [--temas claro,oscuro] [--salida comprobacion.json]

En cada tema pedido (por defecto los dos) a 1440 px, a 390 px y con prefers-reduced-motion:
- consola: errores, avisos, excepciones y peticiones que fallan (una fuente que no carga, un recurso que falta);
- desborde: si la página se desplaza de lado y qué piezas se salen (sin contar las fijas);
- movimiento reducido: animaciones y transiciones que siguen vivas con «reduce» (deberían ser 0 o fundidos cortos);
- fuentes: las que el documento pide y si cargaron;
- si cambia con el tema: captura en claro y en oscuro; si salen iguales, el estilo es de un solo tema (dilo en la
  ficha y mide el contraste solo en ese tema).
Termina con código 1 si hay errores de consola, desborde o movimiento sin reducir.
"""
import io
import json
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
if not args:
    _salir(2, __doc__)

from PIL import Image, ImageChops  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
url = Path(args[0]).resolve().as_uri()
temas = args[args.index("--temas") + 1].split(",") if "--temas" in args else ["claro", "oscuro"]
salida = Path(args[args.index("--salida") + 1]) if "--salida" in args else None
ESQ = {"claro": "light", "oscuro": "dark"}

MEDIR = r"""() => {
  const doc = document.documentElement;
  const fuera = [...document.querySelectorAll('body *')].filter(e => {
    const r = e.getBoundingClientRect(); return r.right > doc.clientWidth + 1 && getComputedStyle(e).position !== 'fixed';
  }).map(e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/).join('.') : '')).slice(0, 8);
  return {desborda: doc.scrollWidth > doc.clientWidth + 1, ancho: doc.scrollWidth, piezas_fuera: fuera,
          fuentes: [...document.fonts].map(f => `${f.family.replace(/"/g, '')} ${f.weight} ${f.status}`)};
}"""
VIVAS = r"""() => {
  const n = document.getAnimations().filter(a => a.playState === 'running').length;
  let largas = 0;
  for (const e of document.querySelectorAll('*')) {
    const s = getComputedStyle(e);
    const d = Math.max(...s.transitionDuration.split(',').map(x => parseFloat(x) * (x.includes('ms') ? 1 : 1000)));
    if (d > 150) largas++;
  }
  return {animaciones_vivas: n, transiciones_de_mas_de_150ms: largas};
}"""

res, capturas, problemas = {}, {}, []
with sync_playwright() as pw:
    nav = pw.chromium.launch()
    for tema in temas:
        for nombre, opciones in {"escritorio": dict(viewport={"width": 1440, "height": 900}),
                                 "movil_390": dict(viewport={"width": 390, "height": 844}),
                                 "reducido": dict(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")}.items():
            ctx = nav.new_context(color_scheme=ESQ[tema], **opciones)
            page = ctx.new_page()
            consola = []
            page.on("console", lambda m, c=consola: c.append(f"{m.type}: {m.text[:160]}") if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e, c=consola: c.append(f"excepción: {str(e)[:160]}"))
            page.on("requestfailed", lambda r, c=consola: c.append(f"petición fallida: {r.url[:160]}"))
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(500)
            d = page.evaluate(MEDIR)
            d["consola"] = consola
            if nombre == "reducido":
                d.update(page.evaluate(VIVAS))
                if d["animaciones_vivas"]:
                    problemas.append(f"{tema}: {d['animaciones_vivas']} animaciones vivas con movimiento reducido")
            if nombre == "escritorio":
                capturas[tema] = Image.open(io.BytesIO(page.screenshot(full_page=True))).convert("RGB")
            if consola:
                problemas.append(f"{tema} {nombre}: {len(consola)} errores o avisos de consola")
            if d["desborda"]:
                problemas.append(f"{tema} {nombre}: desborda ({d['ancho']} px): {', '.join(d['piezas_fuera'][:3])}")
            no_cargadas = [f for f in d["fuentes"] if not f.endswith("loaded")]
            if no_cargadas and nombre == "escritorio":
                problemas.append(f"{tema}: fuentes sin cargar: {', '.join(no_cargadas[:4])}")
            res[f"{tema}·{nombre}"] = d
            ctx.close()
    nav.close()

un_tema = None
if len(capturas) == 2:
    a, b = capturas["claro"], capturas["oscuro"]
    un_tema = a.size == b.size and ImageChops.difference(a, b).getbbox() is None
    res["claro_igual_a_oscuro"] = un_tema
print(f"muestra: {url}")
for clave, d in res.items():
    if isinstance(d, dict):
        print(f"  {clave:22s} desborda {d['desborda']!s:5s} consola {len(d['consola'])}"
              + (f"  vivas {d.get('animaciones_vivas')} · transiciones>150ms {d.get('transiciones_de_mas_de_150ms')}" if 'animaciones_vivas' in d else ""))
if un_tema:
    print("  claro y oscuro salen IGUALES: el estilo es de un solo tema; mide el contraste con --temas oscuro (o claro)")
for p in problemas:
    print("  ✗ " + p)
if not problemas:
    print("  ✓ sin errores de consola, sin desborde, movimiento reducido respetado, fuentes cargadas")
if salida:
    salida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
sys.exit(1 if problemas else 0)
