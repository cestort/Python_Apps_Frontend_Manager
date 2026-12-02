"""Contraste sobre los píxeles reales, para lo que medir.js no puede calcular: texto y bordes de campos sobre vidrio
(backdrop-filter), degradado o imagen.

medir.js marca esos elementos (data-ux-px, data-ux-campo) y los devuelve en r["pixeles"]. Aquí se recorre la página
entera de pantalla en pantalla, solapadas (hasta MAX_PASOS), y en cada una:
  - se captura tal cual (para los bordes de los campos);
  - se captura con todo el texto transparente: ese es el fondo real del texto;
  - para cada elemento a la vista y no tapado por otro (barras fijas, menús), se mezcla su color sobre cada píxel de
    su caja y se toma el percentil 5 del contraste (un píxel suelto no cuenta).
Devuelve hallazgos con las mismas reglas que medir.js (C1, C2, F14) y cuántos quedaron sin medir. Cada hallazgo lleva el
identificador del elemento que le da medir.js (selector, texto, id_elemento) y exento=None.

Con hasta=<time.time() límite> deja de recorrer al pasar esa hora: lo que falte queda pendiente y el resultado lo dice
(resto["por_tiempo"] = True), para que auditar.py lo cuente como «no evaluable» por el tope de la página.

No se lanza solo: lo usa auditar.py. `python pixeles.py --help` imprime esta ayuda.
"""
import io
import sys
import time

try:
    from PIL import Image
except ImportError:  # la ayuda se puede leer sin Pillow; medir, no
    Image = None

MAX_PASOS = 12
#: los pantallazos se solapan: lo que cae en el borde, o bajo una barra fija de arriba, sale entero en el siguiente
SOLAPE = 240
#: rondas para traer a la vista lo que el recorrido de la página no enseña
MAX_EXTRA = 25
TRAER = r"""(a) => {
  const ht = new Set(a.hechos_t), hc = new Set(a.hechos_c), int = new Set(a.intentados);
  for (const el of document.querySelectorAll('[data-ux-px],[data-ux-campo]')) {
    const i = el.dataset.uxPx !== undefined ? +el.dataset.uxPx : 100000 + +el.dataset.uxCampo;
    if (int.has(i) || (el.dataset.uxPx !== undefined ? ht.has(+el.dataset.uxPx) : hc.has(+el.dataset.uxCampo))) continue;
    el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    return i;
  }
  return null;
}"""
OCULTAR = ("*{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;"
           "caret-color:transparent!important;transition:none!important;animation:none!important}")

A_LA_VISTA = r"""() => {
  const H = innerHeight, W = innerWidth, out = {textos: [], campos: []};
  // libre si nada lo tapa en el centro ni cerca de las cuatro esquinas (un botón flotante puede tapar solo una)
  const libre = (el, b) => {
    const dx = Math.min(3, b.width / 4), dy = Math.min(3, b.height / 4);
    const puntos = [[b.left + b.width / 2, b.top + b.height / 2], [b.left + dx, b.top + dy], [b.right - dx, b.top + dy],
                    [b.left + dx, b.bottom - dy], [b.right - dx, b.bottom - dy]];
    return puntos.every(([x, y]) => {
      const e = document.elementFromPoint(x, y);
      return e && (e === el || el.contains(e) || e.contains(el));
    });
  };
  const dentro = (b) => b.width >= 2 && b.height >= 2 && b.top >= 0 && b.left >= 0 && b.bottom <= H && b.right <= W;
  for (const el of document.querySelectorAll('[data-ux-px]')) {
    const n = [...el.childNodes].find(x => x.nodeType === 3 && x.nodeValue.trim().length >= 2);
    if (!n) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    const b = r.getBoundingClientRect();
    if (dentro(b) && libre(el, b)) out.textos.push([+el.dataset.uxPx, b.left, b.top, b.width, b.height]);
  }
  for (const el of document.querySelectorAll('[data-ux-campo]')) {
    const b = el.getBoundingClientRect();
    if (dentro(b) && libre(el, b)) out.campos.push([+el.dataset.uxCampo, b.left, b.top, b.width, b.height]);
  }
  return out;
}"""


def lum(c):
    def f(x):
        x /= 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def razon(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _mediana(ps):
    return tuple(sorted(p[i] for p in ps)[len(ps) // 2] for i in range(3))


def borde_contra_fuera(img, caja, grosor):
    """Contraste del borde de un campo contra lo que tiene justo fuera: el peor de los cuatro lados."""
    x, y, w, h = (int(round(v)) for v in caja)
    if grosor < 0.5 or w < 8 or h < 8:
        return None
    filas, cols = range(y + h // 3, y + 2 * h // 3), range(x + w // 4, x + 3 * w // 4)
    lados = [
        ([[(x + d, j) for j in filas] for d in (-1, 0, 1)], [(x - 4, j) for j in filas]),
        ([[(x + w - 1 + d, j) for j in filas] for d in (-1, 0, 1)], [(x + w + 3, j) for j in filas]),
        ([[(i, y + d) for i in cols] for d in (-1, 0, 1)], [(i, y - 4) for i in cols]),
        ([[(i, y + h - 1 + d) for i in cols] for d in (-1, 0, 1)], [(i, y + h + 3) for i in cols]),
    ]
    dentro = lambda ps: [p for p in ps if 0 <= p[0] < img.width and 0 <= p[1] < img.height]
    peor = None
    for franja, fuera in lados:
        fuera = dentro(fuera)
        if not fuera:
            continue
        cf = _mediana([img.getpixel(p) for p in fuera])
        mejor = max((razon(_mediana([img.getpixel(p) for p in col]), cf) for col in map(dentro, franja) if col), default=None)
        if mejor is not None:
            peor = mejor if peor is None else min(peor, mejor)
    return peor


def _captura(page):
    return Image.open(io.BytesIO(page.screenshot())).convert("RGB")


def _ident(d):
    return {k: d.get(k) for k in ("selector", "texto", "id_elemento") if k in d}


def medir(page, datos, pendientes=False, hasta=None):
    """datos = r["pixeles"] de medir.js. Devuelve (hallazgos, medidos, sin_medir).

    Con pendientes=True devuelve además {"textos": [índices], "campos": [índices], "por_tiempo": bool}: los que quedaron
    sin medir (tapados en todas las pantallas, fuera del recorrido o por el tope de tiempo), para contarlos como «no
    evaluables» de su regla."""
    textos, campos = datos.get("textos", []), datos.get("campos", [])
    if not textos and not campos:
        return ([], 0, 0, {"textos": [], "campos": [], "por_tiempo": False}) if pendientes else ([], 0, 0)
    por_tiempo = False

    def fuera_de_tiempo():
        nonlocal por_tiempo
        if hasta is not None and time.time() > hasta:
            por_tiempo = True
        return por_tiempo
    alto = page.viewport_size["height"]
    alto_doc = page.evaluate("document.documentElement.scrollHeight")
    peor_texto, peor_campo = {}, {}

    def medir_vista():
        vista = page.evaluate(A_LA_VISTA)
        pend_t = [v for v in vista["textos"] if v[0] not in peor_texto]
        pend_c = [v for v in vista["campos"] if v[0] not in peor_campo]
        if pend_c:
            tal_cual = _captura(page)
            for i, *caja in pend_c:
                v = borde_contra_fuera(tal_cual, caja, campos[i]["borde"])
                if v is not None:
                    peor_campo[i] = v
        if pend_t:
            estilo = page.add_style_tag(content=OCULTAR)
            page.wait_for_timeout(60)
            fondo = _captura(page)
            estilo.evaluate("e => e.remove()")
            for i, x, y0, w, h in pend_t:
                t = textos[i]
                r, g, b, a = t["color"]
                a *= t["opacidad"]
                x0, y1 = max(int(x), 0), max(int(y0), 0)
                x1, y2 = min(int(x + w), fondo.width), min(int(y0 + h), fondo.height)
                if x1 <= x0 or y2 <= y1:
                    continue
                pix = list(fondo.crop((x0, y1, x1, y2)).getdata())[::3] or [fondo.getpixel((x0, y1))]
                cs = sorted(razon((r * a + p[0] * (1 - a), g * a + p[1] * (1 - a), b * a + p[2] * (1 - a)), p) for p in pix)
                peor_texto[i] = cs[max(0, int(len(cs) * 0.05) - 1)]

    # 1) la página, de pantalla en pantalla
    y = 0
    for _ in range(MAX_PASOS):
        if fuera_de_tiempo():
            break
        page.evaluate(f"window.scrollTo({{top: {y}, behavior: 'instant'}})")
        page.wait_for_timeout(120)
        medir_vista()
        sy = page.evaluate("scrollY")
        if sy + alto >= alto_doc - 1:
            break
        y = sy + alto - SOLAPE
    # 2) lo que quede: dentro de contenedores con desplazamiento propio (una barra lateral fija con su lista), o tapado
    #    en todas las pantallas. Se lleva cada pendiente a la vista y se mide lo que aparezca con él.
    intentados = set()
    for _ in range(MAX_EXTRA):
        if fuera_de_tiempo():
            break
        i = page.evaluate(TRAER, {"hechos_t": list(peor_texto), "hechos_c": list(peor_campo), "intentados": list(intentados)})
        if i is None:
            break
        intentados.add(i)
        page.wait_for_timeout(120)
        medir_vista()
    page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")

    hallazgos = []
    for i, v in peor_texto.items():
        t = textos[i]
        minimo = 3.0 if t["grande"] else 4.5
        if v < minimo:
            regla = "C2_contraste_boton" if t["boton"] else "C1_contraste_texto"
            hallazgos.append({"regla": regla, "firma": t["firma"], "zona": t.get("zona", ""),
                              "detalle": f"{v:.2f}:1 sobre vidrio o imagen (píxeles, peor 5 %) {t['px']:g}px «{t['texto']}»",
                              **_ident(t), "exento": None})
    for i, v in peor_campo.items():
        if v < 3:
            hallazgos.append({"regla": "F14_borde_de_campo", "firma": campos[i]["firma"], "zona": campos[i].get("zona", ""),
                              "detalle": f"{v:.2f}:1 sobre vidrio o imagen (píxeles)", **_ident(campos[i]), "exento": None})
    medidos = len(peor_texto) + len(peor_campo)
    if pendientes:
        resto = {"textos": [i for i in range(len(textos)) if i not in peor_texto],
                 "campos": [i for i in range(len(campos)) if i not in peor_campo], "por_tiempo": por_tiempo}
        return hallazgos, medidos, len(textos) + len(campos) - medidos, resto
    return hallazgos, medidos, len(textos) + len(campos) - medidos


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    print(__doc__)
