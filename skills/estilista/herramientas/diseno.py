"""Compatibilidad de un estilo con el sistema de diseño del proyecto, regla por regla.

Uso:
  diseno.py --proyecto <raíz> --ficha <estilos/clave/ficha.md> [--css hoja.css ...] [--doc DESIGN.md]
            [--salida diseno.md] [--json diseno.json]
            [--dom URL|fichero.html ...] [--adaptador a.py [--paginas patrón,patrón] [--max-paginas N]]
            [--comprobar 258,262,...]
  diseno.py --recalcular diseno.json [--salida otra.md]

Busca el documento del sistema de diseño del proyecto (DESIGN.md, design.md, docs/design*, docs/**/design*.md;
--doc para darlo a mano) y saca sus reglas:
  - las líneas con «no», «nunca», «sin», «nada», «ni», «solo», «único(s)», «siempre», «en lugar de», «reservar» (y sus
    equivalentes en inglés: don't, never, only, always, avoid…), incluidas las de «Do / Don't»;
  - las que fijan valores: piezas con tokens (`g2`, `rule-2`…) o medidas («radio 6px», «sin sombra»), también en la
    prosa («4px en botones») y en las viñetas con rótulo de propiedad bajo el encabezado de la pieza
    («### Buttons» → «- **Shape:** esquina suave (4px)»);
  - el encabezado YAML: tokens de color y radios que el CSS redefine, y los componentes (`components:` → una regla por
    componente con su fondo, su radio, su color…);
y las cruza con la ficha del estilo y con el CSS que se va a aplicar (--css, una o más hojas). Las variables se
resuelven como en el navegador, por ámbito: la de la misma regla; si no, la definida en un selector que envuelve al
que la usa (`.zona { --r }` llega a `.zona .card`; `body[data-e~="v"]` también); si no, la del proyecto en
:root/html/body; y, como último recurso, una de otra regla (se dice). Para cada regla:
  - CHOCA: el CSS (o la ficha) hace lo que la regla prohíbe, o cambia lo que fija: con la línea del CSS o de la
    ficha que lo prueba;
  - COMPATIBLE: el CSS toca lo mismo y no lo contradice;
  - NO APLICA: el CSS no toca nada de lo que habla la regla.
Sin --css se juzga con la ficha: sus radios, sus colores sueltos, sus superficies translúcidas y los temas que nombra
(menos fino: la ficha describe, el CSS es lo que se aplica).

CONTRA EL DOM (--dom o --adaptador): un querySelectorAll por cada selector del CSS, en las páginas reales del
proyecto (sin estados: :hover, :focus… y los pseudoelementos se quitan para contar). Un selector que no casa con
nada no se aplica: el borrador está mal escrito y sus choques no dicen nada. Sin DOM, el informe lo avisa.

SALIDA QUE SE RECALCULA: además del .md, un JSON (--json; por defecto, junto a --salida con .json) con la orden, la
huella de cada entrada, todas las reglas extraídas (línea y texto), los rasgos del CSS y cada choque con la regla y
la línea del CSS que lo prueban. El .md lleva también «Choques uno por línea»: `CHOCA | DESIGN.md:34 | tema | hoja:l |
selector | declaración → valor resuelto | «regla»`. `--recalcular diseno.json` vuelve a calcular con la misma orden y
dice si sale lo mismo (código 0) o qué cambia (código 1); si una entrada cambió desde entonces, lo dice.
`--comprobar 258,262` dice, para cada línea del documento, si es una regla extraída y con qué veredicto: una línea que
un informe da por «desaparece», «dudosa» o «sin choque» tiene que estar entre las extraídas.

Sin documento de diseño: escribe igual la --salida (y el JSON) con «no hay documento de diseño» y sale con código 0.
Códigos de salida: 0 sin choques; 1 con choques (con --recalcular: si algo cambia); 3 si hay CSS y sus selectores no
se comprobaron contra el DOM en todas las páginas (manda sobre el 1); 2 uso incorrecto; 4 el servidor no arrancó.

Temas que reconoce: vidrio y desenfoque, sombras, brillos y halos, degradados, fondos decorativos, radios (contra el
mayor del sistema y contra la medida fijada para la pieza), círculos y píldoras, flotar, elevar al pasar el ratón,
escalones tonales sustituidos por velos translúcidos, colores sueltos fuera de la paleta (hex, rgb(), hsl(),
color-mix() con colores escritos, nombres), tokens del sistema redefinidos (un alias `--x: var(--ui-x)` no lo es),
tema propio por módulo, un color reservado («el ocre solo para marcar») usado para decorar, también por una variable,
CDN y movimiento; y piezas: botones, tablas y su cabecera, navegación lateral, subnavegación de módulo, tarjetas y
paneles, modales, campos, sellos, menús, alertas y avisos, más las que el documento nombra con un selector.

Error real que lo motiva (29-11-2026): el vidrio chocaba con unas 13 reglas del DESIGN.md de un proyecto Django y el informe
citó 4; el borrador no casaba con el DOM (`body … .mi-panel` frente a `body.mi-panel`) y nadie lo vio. La herramienta
no decide si el choque se acepta: eso es del dueño. Revisa las filas «choca»: es un cruce por palabras y propiedades,
no una lectura; una regla con matices puede salir de más o de menos.
"""
import argparse
import bisect
import colorsys
import hashlib
import json
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

VERSION = 2
EXCLUIR = {".git", "node_modules", "venv", ".venv", "__pycache__", "site-packages", "staticfiles"}


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def huella(p):
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
    except OSError:
        return None


# ── selectores ──────────────────────────────────────────────────────────────
def _partir(s, es_sep):
    """Parte s por los separadores de primer nivel (fuera de (), [] y comillas). es_sep(c) → True si c separa."""
    partes, buf, prof, comilla = [], [], 0, None
    for c in s:
        if comilla:
            buf.append(c)
            if c == comilla:
                comilla = None
            continue
        if c in "\"'":
            comilla = c
        elif c in "([":
            prof += 1
        elif c in ")]":
            prof -= 1
        elif prof == 0 and es_sep(c):
            partes.append("".join(buf))
            buf = []
            continue
        buf.append(c)
    partes.append("".join(buf))
    return partes


def partes_selector(sel):
    return [p.strip() for p in _partir(sel, lambda c: c == ",") if p.strip()]


def compuestos(sel):
    """Los compuestos de un selector, separados por combinadores (espacio, >, +, ~) de primer nivel."""
    return [p.strip() for p in _partir(sel.strip(), lambda c: c in " >+~\t\n") if p.strip()]


RE_SIMPLE = re.compile(r"\*|[a-zA-Z][\w-]*|#[\w-]+|\.[\w-]+|\[[^\]]*\]|::?[\w-]+(?:\((?:[^()]|\([^()]*\))*\))?")


def simples(comp):
    return {re.sub(r"\s+", "", x) for x in RE_SIMPLE.findall(comp)}


def es_pagina(comp):
    """El compuesto cae en la página entera: html, body, :root o solo atributos ([data-x])."""
    s = simples(comp)
    if not s:
        return False
    if s & {":root", "html", "body"}:
        return True
    return all(x.startswith("[") for x in s)


def envuelve(def_sel, uso_sel):
    """¿Una variable definida en def_sel llega a uso_sel? Sí si def_sel es de página o si sus compuestos aparecen,
    en orden, dentro de los de uso_sel (cada uno con sus simples incluidos en los del compuesto de uso_sel)."""
    dc, uc = compuestos(def_sel), compuestos(uso_sel)
    if dc and all(es_pagina(c) for c in dc):
        return True
    j = 0
    for d in dc:
        sd = simples(d)
        while j < len(uc) and not sd <= simples(uc[j]):
            j += 1
        if j == len(uc):
            return False
        j += 1
    return True


def sujeto_de(sel):
    c = compuestos(sel)
    return c[-1] if c else ""


# ── CSS ──────────────────────────────────────────────────────────────────────
def sin_comentarios(t):
    return re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), t, flags=re.S)


def reglas_css(texto):
    """[(selector, contexto, [(prop, valor, línea)], línea)]; entiende @media/@supports anidados."""
    t = sin_comentarios(texto)
    inicios = [0] + [m.end() for m in re.finditer(r"\n", t)]
    linea = lambda pos: bisect.bisect_right(inicios, pos)
    reglas, pila, buf, i, n = [], [], [], 0, len(t)
    while i < n:
        c = t[i]
        if c in "\"'":
            j = t.find(c, i + 1)
            j = n - 1 if j < 0 else j
            buf.append(t[i:j + 1])
            i = j + 1
            continue
        if c == "{":
            preludio = "".join(buf).strip()
            buf, ini = [], i + 1
            if preludio.startswith("@") and re.match(r"@(media|supports|layer|container|document|scope)\b", preludio):
                pila.append(preludio)
                i += 1
                continue
            prof, j = 1, i + 1
            while j < n and prof:
                prof += {"{": 1, "}": -1}.get(t[j], 0)
                j += 1
            cuerpo = t[ini:j - 1]
            if not preludio.startswith("@"):
                decls, pos = [], ini
                for trozo in re.split(r";(?![^(]*\))", cuerpo):
                    if ":" in trozo and "{" not in trozo:
                        p, _, v = trozo.partition(":")
                        off = len(trozo) - len(trozo.lstrip())
                        decls.append((p.strip() if p.strip().startswith("--") else p.strip().lower(), v.strip(),
                                      linea(pos + off)))
                    pos += len(trozo) + 1
                reglas.append((" ".join(preludio.split()), " ".join(pila), decls, linea(ini - 1)))
            i = j
            continue
        if c == "}":
            if pila:
                pila.pop()
            buf = []
            i += 1
            continue
        if c == ";" and "".join(buf).strip().startswith("@"):
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    return reglas


# ── colores ──────────────────────────────────────────────────────────────────
NOMBRADOS = {"white": (255, 255, 255), "black": (0, 0, 0), "red": (255, 0, 0), "gray": (128, 128, 128),
             "grey": (128, 128, 128), "silver": (192, 192, 192), "green": (0, 128, 0), "blue": (0, 0, 255),
             "yellow": (255, 255, 0), "orange": (255, 165, 0), "purple": (128, 0, 128), "navy": (0, 0, 128)}
RE_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?)\([^()]*\)|(?<![\w-])(?:" + "|".join(NOMBRADOS) + r")(?![\w-])")
PROP_COLOR = re.compile(r"^(color|background|border|outline|box-shadow|text-shadow|fill|stroke|caret-color|"
                        r"accent-color|text-decoration|column-rule)|^--")


def a_rgb(lit):
    """Un color escrito → (r, g, b, alfa) o None."""
    s = lit.strip().lower()
    if s.startswith("#"):
        h = s[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a
    if s in NOMBRADOS:
        return NOMBRADOS[s] + (1.0,)
    m = re.match(r"(rgba?|hsla?)\((.*)\)", s)
    if not m:
        return None
    nums = re.findall(r"-?[\d.]+%?", m.group(2))
    if len(nums) < 3:
        return None

    def num(x, escala):
        return float(x[:-1]) * escala / 100 if x.endswith("%") else float(x)
    a = num(nums[3], 1) if len(nums) > 3 else 1.0
    if m.group(1).startswith("rgb"):
        return tuple(round(num(x, 255)) for x in nums[:3]) + (a,)
    hh = float(nums[0]) / 360
    ss, ll = float(nums[1].rstrip("%")) / 100, float(nums[2].rstrip("%")) / 100
    r, g, b = colorsys.hls_to_rgb(hh, ll, ss)
    return round(r * 255), round(g * 255), round(b * 255), a


# ── el documento ────────────────────────────────────────────────────────────
def yaml_simple(lineas):
    """El encabezado YAML entre «---» como árbol {clave: (valor | dict, línea)}; basta para colors/rounded/components."""
    if not lineas or lineas[0].strip() != "---":
        return {}, 0
    raiz, pila, fin = {}, [(-1, {})], 0
    pila[0] = (-1, raiz)
    for i, l in enumerate(lineas[1:], start=2):
        if l.strip() == "---":
            fin = i
            break
        if not l.strip() or l.lstrip().startswith("#"):
            continue
        sangria = len(l) - len(l.lstrip())
        m = re.match(r"^\s*([\w.-]+)\s*:\s*(.*)$", l)
        if not m:
            continue
        while pila and pila[-1][0] >= sangria:
            pila.pop()
        padre = pila[-1][1]
        clave, valor = m.group(1), m.group(2).strip().strip("\"'")
        if valor:
            padre[clave] = (valor, i)
        else:
            hijo = {}
            padre[clave] = (hijo, i)
            pila.append((sangria, hijo))
    return raiz, fin


PROHIBE = re.compile(r"\b(no|nunca|sin|nada|ni|jamas|evita|rechazo|prohibid\w*|don'?t|never|avoid|without|en lugar de|instead of)\b")
LIMITA = re.compile(r"\b(solo|unic[oa]s?|unicamente|exclusiv\w*|siempre|reserva\w*|always|only|must|como mucho|como maximo)\b")
TEMAS_DOC = {
    "vidrio": r"vidrio|glass|backdrop|desenfoq|blur|esmerilad|translucid",
    "sombra": r"sombra|shadow|proyecta|plano\b",
    "brillo": r"brill|text-shadow|box-shadow de brillo",
    "halo": r"\bhalo|glow|neon|text-shadow",
    "degradado": r"degradad|gradient",
    "fondo": r"fondos? decorativ|fondo decorativo",
    "radio": r"\bradio|esquina|rounded|redondead|radius|recta",
    "circulo": r"circul|pildora|\bpills?\b",
    "flotar": r"\bflota|flotante",
    "elevar": r"eleva|se eleva|sube en hover|elevar",
    "escalones": r"escalon|escalones|tonales",
    "hex": r"\bhex\b|hex suelto|color suelto|colores sueltos",
    "tema": r"tema propio|temas? distintos? por modulo|tema por modulo",
    "cdn": r"\bcdn\b|google fonts|jsdelivr|unpkg|cdnjs",
    "movimiento": r"prefers-reduced-motion|animacion|transicion",
}
# pieza: (cómo la nombra el documento, cómo se escribe en un selector, selector que la excluye)
PIEZAS = {
    "botón secundario": (r"secundari|secondary", r"btn-secondary|btn-outline-secondary|btn-dark|btn-light", None),
    "botón principal": (r"\bprimary\b|boton primario|accion primaria", r"btn-primary|btn-outline-primary", None),
    "botón de contorno": (r"\boutline\b|contorno", r"btn-outline", None),
    "botón de peligro": (r"\bdanger\b|peligro", r"btn-danger|btn-outline-danger", None),
    "botón": (r"\bbotone?s?\b|\bbuttons?\b|\bbtn\b", r"\.btn\b|\.btn-|(?<![\w-])button\b", None),
    "tabla": (r"tabla|table|cabecera de tabla|anexo", r"\bthead\b|\bth\b|\.table\b", None),
    "navegación lateral": (r"\blateral\b|carril|(?<!sub)navegacion(?! de modulo)", r"ui-nav|sidebar|\brail", r"subnav"),
    "subnavegación": (r"subnavegaci|subnav|segunda columna", r"subnav|sub-nav", None),
    "tarjeta o panel": (r"tarjeta|\bpanel|\bcard", r"\.card\b|\.ui-panel|\.panel\b|co-totals", None),
    "bloques anidados": (r"bloques anidados|\bevento\b|\bcampana\b|\baccion\b", r"evento|campana|accion|item-container", None),
    "modal": (r"\bmodal|dialogo", r"\.modal|dialog", None),
    "campo": (r"\bcampo|input|formulario", r"form-control|form-select|\binput\b|textarea", None),
    "sello": (r"\bsello|badge|\bstamp|insignia", r"badge|stamp", None),
    "chip": (r"\bchips?\b", r"chip", None),
    "menú": (r"\bmenu", r"dropdown|\.menu", None),
    "alerta o aviso": (r"alerta|toast|aviso", r"\.alert|\.toast", None),
    "banda": (r"\bbanda\b", r"[.-]band(?![a-z])", None),
}
BOTONES_CONCRETOS = ("botón secundario", "botón principal", "botón de contorno", "botón de peligro")


def afinar(piezas):
    """Si la regla nombra un botón concreto (primary, secondary, outline, danger), no es una regla de todos los
    botones: se quita la pieza genérica. Antes, `button-primary` del YAML caía sobre `.btn-secondary`."""
    if any(p in BOTONES_CONCRETOS for p in piezas):
        return [p for p in piezas if p != "botón"]
    return piezas


NEGACION = re.compile(r"\b(no|sin|nunca|ni|jamas|without|never|not|no son|no es)\b[^.;:!?]{0,30}$")


def negada(texto, pos):
    """¿La palabra que empieza en pos va negada en su frase? («no son de vidrio», «sin backdrop-filter»)."""
    return bool(NEGACION.search(texto[max(0, pos - 40):pos]))


# rótulos de viñeta que nombran una propiedad, no una pieza: la pieza la da el encabezado («### Buttons»)
ROTULO_PROPIEDAD = {"radio": r"shape|forma|radio|radius|esquina|rounded|corner",
                    "fondo": r"background|fondo|surface|superficie",
                    "borde": r"border|borde|filete",
                    "color": r"^color|texto|text color|tinta",
                    "sombra": r"shadow|sombra|elevation|elevacion"}
H2_FAMILIA = {"radio": r"shape|forma|esquina|radio|rounded|corner"}
FAMILIAS = {
    "fondo": r"^background|^--.*(bg|cuerpo|velo|hundido|pastilla)$|^--bs-.*-bg$",
    "borde": r"^border(?!-radius)|^--.*(border|borde)(-color)?$",
    "radio": r"^border-radius|^border-.*-radius$",
    "sombra": r"^box-shadow|^--.*(sombra|shadow|caida)$",
    "color": r"^color$|^--.*-color$",
}
YAML_PROP = {"backgroundcolor": "fondo", "background": "fondo", "rounded": "radio", "radius": "radio",
             "textcolor": "color", "color": "color", "bordercolor": "borde", "border": "borde", "shadow": "sombra"}
PROHIBIBLES = ("vidrio", "sombra", "brillo", "halo", "degradado", "fondo", "flotar", "elevar", "tema", "cdn")
SIEMPRE = ("radio", "escalones", "hex", "tema", "cdn")
OVERLAY = re.compile(r"modal|dropdown|toast|popover|tooltip|dialog|menu|offcanvas")
FICHA_TEMAS = {"vidrio": r"vidrio|esmerilad|desenfoque|backdrop", "sombra": r"sombra", "brillo": r"brillo",
               "degradado": r"degradad", "fondo": r"fondo|formas radiales", "flotar": r"flotan|flota",
               "elevar": r"sube \d", "escalones": r"casi transparente|transparencia|translucid|\bvelo\b",
               "tema": r"interruptor por pantalla", "movimiento": r"transici|curva"}


def pieza_de_selector(pieza, sel):
    _, pat, excl = PIEZAS[pieza]
    return bool(re.search(pat, sel)) and not (excl and re.search(excl, sel))


def px_de(valor):
    """Las medidas de un valor en px (em/rem a 16 px). 50 % o más cuenta como 9999 (círculo)."""
    out = []
    for n, u in re.findall(r"(-?[\d.]+)\s*(px|rem|em|%)", valor):
        try:
            x = float(n)
        except ValueError:
            continue
        out.append(9999.0 if u == "%" and x >= 50 else x * 16 if u in ("rem", "em") else x if u == "px" else x)
    return out


# ═══ el cálculo ═══════════════════════════════════════════════════════════════
def calcular(op):
    raiz = Path(op["proyecto"])
    hojas = [Path(h) for h in op["css"]]
    R = {"version": VERSION, "orden": op, "entradas": {}, "documento": None, "reglas": [], "rasgos": [],
         "filas": [], "dom": None, "avisos": []}
    for h in hojas + ([Path(op["ficha"])] if op.get("ficha") else []):
        R["entradas"][str(h)] = huella(h)

    # el documento
    if op.get("doc"):
        doc = Path(op["doc"])
    else:
        candidatos = [p for pat in ("DESIGN.md", "design.md", "Design.md", "docs/design*.md", "docs/**/design*.md",
                                    "docs/**/DESIGN*.md", "**/DESIGN.md")
                      for p in raiz.glob(pat) if not (EXCLUIR & set(p.parts))]
        doc = candidatos[0] if candidatos else None
    if doc is None or not doc.exists():
        R["avisos"].append(f"no hay documento de diseño en {raiz} (DESIGN.md, design.md, docs/design*)"
                           + (f": {doc} no existe" if doc else "") + "; si existe con otro nombre, dalo con --doc")
        return R
    R["documento"] = str(doc)
    R["entradas"][str(doc)] = huella(doc)
    lineas_doc = doc.read_text(encoding="utf-8", errors="replace").splitlines()
    R["lineas_doc"] = len(lineas_doc)

    yml, fin_yaml = yaml_simple(lineas_doc)
    tokens = {k: v for k, v in (yml.get("colors", ({}, 0))[0] or {}).items() if isinstance(v[0], str)}
    radios = {k: v for k, v in (yml.get("rounded", ({}, 0))[0] or {}).items() if isinstance(v[0], str)}
    paleta = {a_rgb(v)[:3] for v, _ in tokens.values() if a_rgb(v)}
    radio_max = max((x for v, _ in radios.values() for x in px_de(v) if x < 9999), default=None)
    nombres_token = sorted(tokens, key=len, reverse=True)
    R.update(tokens=len(tokens), radio_max=radio_max)

    sinonimos = {}
    for l in lineas_doc:
        for m in re.finditer(r"\*\*([^*]+)\*\*\s*\(`([\w-]+)`", l):
            palabra = sin_tildes(m.group(1).split()[0])
            if m.group(2) in tokens and len(palabra) > 2:
                sinonimos.setdefault(palabra, m.group(2))

    # ── CSS aplicado y variables por ámbito ─────────────────────────────────
    aplicadas = []        # (fichero, selector, contexto, prop, valor, línea)
    locales = {}          # (fichero, selector, contexto) → {variable: valor}
    defs = {}             # variable → [(fichero, parte de selector, contexto, valor, línea)]
    for h in hojas:
        for s, ctx, ds, _ in reglas_css(h.read_text(encoding="utf-8", errors="replace")):
            for p, v, l in ds:
                aplicadas.append((h.name, s, ctx, p, v, l))
                if p.startswith("--"):
                    locales.setdefault((h.name, s, ctx), {})[p] = v
                    for parte in partes_selector(s):
                        defs.setdefault(p, []).append((h.name, parte, ctx, v, l))
    del_proyecto = {}
    rutas_hojas = {h.resolve() for h in hojas}
    for f in raiz.rglob("*.css"):
        if EXCLUIR & set(f.parts) or f.resolve() in rutas_hojas or ".min." in f.name:
            continue
        for s, ctx, ds, _ in reglas_css(f.read_text(encoding="utf-8", errors="replace")):
            if not ctx and all(es_pagina(c) for parte in partes_selector(s) for c in compuestos(parte)):
                for p, v, _ in ds:
                    if p.startswith("--"):
                        del_proyecto.setdefault(p, v)

    es_token = lambda nombre: any(nombre.endswith("-" + t) or nombre == "--" + t for t in nombres_token)

    def resolver(nombre, parte, local):
        """(valor, de dónde) de var(nombre) usada en el selector parte."""
        if local and nombre in local:
            return local[nombre], "la misma regla"
        cand = [d for d in defs.get(nombre, []) if envuelve(d[1], parte)]
        if cand:
            d = max(cand, key=lambda d: (not d[2], len(compuestos(d[1]))))
            return d[3], f"`{d[1][:40]}` ({d[0]}:{d[4]})"
        if nombre in del_proyecto:
            return del_proyecto[nombre], "el proyecto"
        if defs.get(nombre):
            d = defs[nombre][0]
            return d[3], f"`{d[1][:40]}` ({d[0]}:{d[4]}, otro ámbito: puede no llegar)"
        return None, None

    def expandir(v, parte, local, prof=0, notas=None):
        """var(--x) → su valor. Los tokens de color del sistema (--ui-mark…) se dejan sin expandir."""
        if prof > 8 or "var(" not in v:
            return v

        def sustituir(m):
            nombre = m.group(1)
            if es_token(nombre):
                return m.group(0)
            val, de = resolver(nombre, parte, local)
            if val is None:
                return (m.group(2) or nombre).strip()
            if notas is not None and de not in ("la misma regla",):
                notas.append(f"{nombre} de {de}")
            return val
        nuevo = re.sub(r"var\(\s*(--[\w-]+)\s*(?:,([^()]*(?:\([^()]*\))?[^()]*))?\)", sustituir, v)
        return nuevo if nuevo == v else expandir(nuevo, parte, local, prof + 1, notas)

    def longitudes(v):
        sin_color = re.sub(r"(color-mix|rgba?|hsla?|color)\([^()]*(\([^()]*\)[^()]*)*\)|#[0-9a-fA-F]{3,8}|\b[a-z]+\b", " ", v)
        return [float(x) for x in re.findall(r"-?\d*\.?\d+", sin_color)]

    def usa_token(valor, tok):
        return re.search(r"--[\w-]*" + re.escape(tok) + r"(?![\w-])", valor) is not None

    rasgos, vistos_r = [], set()

    def rasgo(tema, f, l, s, prop, v, e, que, notas=(), origen="css", piezas=()):
        clave = (tema, f, l, que)
        if clave in vistos_r:
            return
        vistos_r.add(clave)
        rasgos.append({"tema": tema, "fichero": f, "linea": l, "selector": s, "prop": prop, "valor": v,
                       "resuelto": e if e != v else "", "que": que, "via": "; ".join(notas), "origen": origen,
                       "piezas": list(piezas)})

    for f, s, ctx, p, v, l in aplicadas:
        local = locales.get((f, s, ctx), {})
        for parte in partes_selector(s) or [s]:
            notas = []
            e = expandir(v, parte, local, notas=notas)
            suj = sujeto_de(parte)
            pagina = es_pagina(suj)
            R_ = lambda tema, que: rasgo(tema, f, l, s, p, v, e, que, notas)
            if p in ("backdrop-filter", "-webkit-backdrop-filter") and "none" not in e:
                R_("vidrio", f"{p}: {v}")
            if p == "box-shadow" and "none" not in e:
                partes_s = [x.strip() for x in re.split(r",(?![^(]*\))", e)]
                exteriores = [x for x in partes_s if "inset" not in x and any(n != 0 for n in longitudes(x)[:3])
                              and "transparent" != x.split()[-1]]
                interiores = [x for x in partes_s if "inset" in x]
                if exteriores:
                    R_("sombra", f"box-shadow: {v[:70]} → {exteriores[0][:40]}")
                    if not OVERLAY.search(s):
                        R_("flotar", "sombra exterior en una superficie que no es capa flotante")
                    if ":hover" in s:
                        R_("elevar", "sombra al pasar el ratón")
                if interiores:
                    R_("brillo", f"brillo interior (inset): {interiores[0][:40]}")
            if p == "text-shadow" and "none" not in e:
                R_("halo", f"text-shadow: {v[:60]}")
            if "gradient(" in e and p.startswith("background"):
                R_("degradado", f"{p}: {v[:60]}")
                if pagina:
                    R_("fondo", f"fondo decorativo de la página: {p}")
            if p == "background-attachment" and "fixed" in e:
                R_("fondo", "background-attachment: fixed")
            if re.match(r"border(-[a-z]+)*-radius$", p):
                medidas = px_de(e)
                if any(x >= 99 for x in medidas):
                    R_("circulo", f"{p}: {v} → {e[:30]} (círculo o píldora)")
                grandes = [x for x in medidas if radio_max is not None and x > radio_max]
                if grandes:
                    R_("radio", f"{p}: {v} → {e[:30]} (el mayor del sistema es {radio_max:g}px)")
            if ":hover" in s and p == "transform" and "translate" in e:
                R_("elevar", f"{p}: {v}")
            if (p.startswith("background") or p == "--bs-card-bg") and not OVERLAY.search(s) and not pagina:
                if re.search(r"transparent|rgba\([^)]*,\s*0?\.\d+\)|/\s*0?\.\d+\)|hsla", e) and "gradient(" not in e \
                        and e.strip() != "transparent":
                    R_("escalones", f"superficie translúcida en vez de un escalón tonal: {p}: {v[:50]}")
            if PROP_COLOR.search(p):
                for lit in RE_COLOR.findall(v):
                    c = a_rgb(lit)
                    if not c or c[:3] in paleta:
                        continue
                    sombra = p in ("box-shadow", "text-shadow") and c[:3] in ((0, 0, 0), (255, 255, 255))
                    R_("hex", f"{p}: {v[:40]} ({lit} no está en la paleta"
                              + ("; negro o blanco de una sombra: O3 lo admite" if sombra else "")
                              + ")")
            if p in ("transition", "animation") or p.startswith(("transition-", "animation-")):
                R_("movimiento", f"{p}: {v[:40]}")
            if re.search(r"url\(\s*['\"]?https?://|@import", v):
                R_("cdn", f"{p}: {v[:50]}")
            if p.startswith("--"):
                tok = next((t for t in nombres_token if p.endswith("-" + t) or p == "--" + t), None)
                alias = re.fullmatch(r"\s*var\(\s*(--[\w-]+)\s*\)\s*", v)
                mismo_valor = tok and a_rgb(v) and a_rgb(tokens[tok][0]) and a_rgb(v)[:3] == a_rgb(tokens[tok][0])[:3]
                if tok and alias and (alias.group(1).endswith("-" + tok) or alias.group(1) == "--" + tok):
                    pass          # alias del token del sistema: no lo redefine (--vd-ok: var(--ui-ok))
                elif tok and mismo_valor and p not in del_proyecto:
                    pass          # variable del estilo con el mismo valor que el token (--pe-ok: #5db37f = ok)
                elif tok:
                    del_sistema = p in del_proyecto or not del_proyecto
                    R_("token:" + tok, f"{p}: {v[:50]}" + ("" if p in del_proyecto or not del_proyecto
                                                          else " (variable del estilo con un valor propio)"))
                    if del_sistema and not all(es_pagina(c) and simples(c) & {":root", "html"} for c in compuestos(parte)):
                        R_("tema", f"redefine el token {p} solo bajo `{parte[:40]}`: un tema propio de esa parte")
            if p.startswith("background") and ("gradient(" in e or pagina):
                for t in nombres_token:
                    if usa_token(e, t):
                        R_("decora:" + t, f"{p} usa `{t}` en un degradado o fondo decorativo")

    # la ficha del estilo: sus temas y, sin CSS, sus rasgos (radios, colores, superficies translúcidas)
    lineas_ficha = Path(op["ficha"]).read_text(encoding="utf-8", errors="replace").splitlines() if op.get("ficha") else []
    nombre_ficha = Path(op["ficha"]).name if op.get("ficha") else "ficha"
    ficha_por_tema = {t: [(i, l.strip()) for i, l in enumerate(lineas_ficha, 1) if re.search(pat, sin_tildes(l))]
                      for t, pat in FICHA_TEMAS.items()}
    radios_ficha = []     # (línea, [px], piezas, texto)
    if not hojas and lineas_ficha:
        # piezas de las que la ficha NIEGA un tema («Modales, menús y avisos no son de vidrio»): ese tema no se les
        # atribuye por otra línea que las nombre (la que explica por qué el vidrio falla sobre el velo de un modal)
        negadas_por_tema = {}
        for l in lineas_ficha:
            b = sin_tildes(l)
            for t, pat in FICHA_TEMAS.items():
                if any(negada(b, m.start()) for m in re.finditer(pat, b)):
                    negadas_por_tema.setdefault(t, set()).update(
                        k for k, (pp, _, _) in PIEZAS.items() if re.search(pp, b))
        for i, l in enumerate(lineas_ficha, 1):
            b = sin_tildes(l)
            piezas_l = [k for k, (pat, _, _) in PIEZAS.items() if re.search(pat, b)]
            fr = lambda tema, que, pz=None: rasgo(tema, nombre_ficha, i, "(ficha)", "", l.strip()[:80], l.strip()[:80],
                                                  que, origen="ficha", piezas=piezas_l if pz is None else pz)
            for t, pat in FICHA_TEMAS.items():
                # «no son de vidrio», «sin backdrop-filter»: una mención negada no es un rasgo del estilo
                afirmadas = [m for m in re.finditer(pat, b) if not negada(b, m.start())]
                if not afirmadas:
                    continue
                pz = [k for k in piezas_l if k not in negadas_por_tema.get(t, set())]
                if piezas_l and not pz:
                    continue                   # todas sus piezas tienen ese tema negado en la ficha
                fr(t, f"según la ficha: «{l.strip()[:70]}»", pz)
            if re.search(r"\bradio", b):
                nums = [float(x.replace(",", ".")) for x in re.findall(r"(\d+(?:[.,]\d+)?)\s*px", b)]
                nums += [float(x) for x in re.findall(r"radio\s+(\d+)\b(?!\s*%)", b)]
                if nums:
                    radios_ficha.append((i, nums, piezas_l, l.strip()))
                    grandes = [x for x in nums if radio_max is not None and x > radio_max]
                    if grandes:
                        fr("radio", f"radio {', '.join(f'{x:g}' for x in grandes)} px según la ficha "
                                    f"(el mayor del sistema es {radio_max:g}px)")
            for lit in RE_COLOR.findall(l):
                c = a_rgb(lit)
                if c and c[:3] not in paleta and not re.fullmatch(r"(?:" + "|".join(NOMBRADOS) + ")", lit):
                    fr("hex", f"color {lit} de la ficha, fuera de la paleta")
                    break

    # ── las reglas del documento ───────────────────────────────────────────
    reglas, h2, h3 = [], "", ""
    # componentes del YAML: una regla por componente
    comps = (yml.get("components", ({}, 0))[0] or {})
    for nombre, (props, ln) in comps.items():
        if not isinstance(props, dict):
            continue
        piezas_c = afinar([k for k, (pat, _, _) in PIEZAS.items() if re.search(pat, sin_tildes(nombre))])
        familias, toks, medidas, trozos = set(), [], [], []
        for clave, (valor, _) in props.items():
            if not isinstance(valor, str):
                continue
            fam = YAML_PROP.get(clave.lower())
            ref = re.fullmatch(r"\{(\w+)\.([\w-]+)\}", valor)
            real = valor
            if ref and ref.group(1) == "colors" and ref.group(2) in tokens:
                toks.append(ref.group(2))
                real = tokens[ref.group(2)][0]
            elif ref and ref.group(1) == "rounded" and ref.group(2) in radios:
                real = radios[ref.group(2)][0]
            if fam:
                familias.add(fam)
                if fam == "radio":
                    medidas += px_de(real)
            trozos.append(f"{clave} {valor}" + (f" ({real})" if real != valor else ""))
        if piezas_c and familias:
            reglas.append({"linea": ln, "texto": f"components.{nombre}: " + "; ".join(trozos), "temas": [],
                           "tokens": sorted(set(toks)), "fija_token": [], "piezas": piezas_c, "familias": sorted(familias),
                           "prohibe": False, "limita": False, "reservados": [],
                           "radio_fijado": {k: sorted(set(medidas)) for k in piezas_c} if medidas else {},
                           "radio_modo": "exacto", "yaml": True})
    for i, l in enumerate(lineas_doc, 1):
        if i <= fin_yaml:
            continue
        if l.startswith("## "):
            h2, h3 = l[3:].strip(), ""
            continue
        if l.startswith("### "):
            h3 = l[4:].strip()
            continue
        if l.startswith("#"):
            continue
        texto = l.strip()
        if len(texto) < 12:
            continue
        bajo = sin_tildes(texto)
        tokens_l = sorted({t for t in nombres_token if re.search(r"`" + re.escape(t) + r"`", texto)})
        prohibe, limita = bool(PROHIBE.search(bajo)), bool(LIMITA.search(bajo))
        m = re.match(r"^(?:[-*]|\d+\.)?\s*\*\*([^*]+)\*\*", texto)
        rotulo = sin_tildes(m.group(1)) if m else ""
        b_h3, b_h2 = sin_tildes(h3), sin_tildes(h2)
        fam_rotulo = next((f for f, pat in ROTULO_PROPIEDAD.items() if rotulo and re.search(pat, rotulo.strip(" :"))), None)
        if fam_rotulo and not any(re.search(pat, rotulo) for pat, _, _ in PIEZAS.values()):
            base = b_h3                                    # «- **Shape:**» bajo «### Buttons»: la pieza es el botón
        else:
            base = rotulo or (b_h3 if texto.startswith(("-", "*")) else "")
        piezas_l = [k for k, (pat, _, _) in PIEZAS.items() if base and re.search(pat, base + " " + (b_h3 if rotulo else ""))
                    and (not rotulo or fam_rotulo or re.search(pat, rotulo) or k == "botón secundario" and "button" in b_h3)]
        if rotulo and not piezas_l and re.search(r"secondary|secundari", rotulo) and re.search(r"button|boton", b_h3):
            piezas_l = ["botón secundario"]
        # una medida en la prosa: «4px en botones»
        for mm in re.finditer(r"\d+(?:[.,]\d+)?\s*px\s+(?:en|para|de)\s+(?:los\s+|las\s+|el\s+|la\s+)?(\w+)", bajo):
            piezas_l += [k for k, (pat, _, _) in PIEZAS.items() if re.search(pat, mm.group(1)) and k not in piezas_l]
        piezas_l = afinar(piezas_l)
        familias = set()
        if any(re.match(r"g\d|mark", t) for t in tokens_l):
            familias.add("fondo")
        if any(t.startswith("rule") for t in tokens_l) or re.search(r"filete|borde", bajo):
            familias.add("borde")
        if any(t.startswith("paper") for t in tokens_l):
            familias.add("color")
        if re.search(r"\bradio\b|esquina", bajo) or fam_rotulo == "radio" or \
                (re.search(H2_FAMILIA["radio"], b_h2) and re.search(r"\d\s*px", bajo)):
            familias.add("radio")
        if re.search(r"sin sombra|no llevan sombra|sombra", bajo):
            familias.add("sombra")
        if fam_rotulo:
            familias.add(fam_rotulo)
        # radios que fija la línea, por pieza: «2px en chips; 3px en badges, enlaces…» (cada tramo, sus piezas) y
        # «radio 6px» / «esquina suave (4px)» (la medida pegada a la palabra, para las piezas de la línea)
        radio_por_pieza, radio_modo = {}, "exacto"
        if "radio" in familias:
            for tramo in bajo.split(";"):
                for mm in re.finditer(r"(\d+(?:[.,]\d+)?)\s*px\s+(?:en|para)\s+([^;]*)", tramo):
                    for k, (pat, _, _) in PIEZAS.items():
                        if re.search(pat, mm.group(2)):
                            radio_por_pieza.setdefault(k, set()).add(float(mm.group(1).replace(",", ".")))
            pegadas = [float(x.replace(",", ".")) for x in
                       re.findall(r"(?:radio|esquinas?|radius|rounded|corner)\b[^,;:]{0,30}?(\d+(?:[.,]\d+)?)\s*px", bajo)]
            if pegadas:
                for k in piezas_l:
                    radio_por_pieza.setdefault(k, set()).update(pegadas)
            if re.search(r"\d\s*[–-]\s*\d+\s*px|mayor de|como mucho|como maximo|maximo|hasta|no mas de|at most|\bmax", bajo):
                radio_modo = "tope"
        for k in radio_por_pieza:
            if k not in piezas_l:
                piezas_l.append(k)
        radio_fijado = {k: sorted(v) for k, v in radio_por_pieza.items()}
        fija_token = [t for t in tokens_l if (b_h2.startswith(("color", "colour")) and re.match(r"^[-*]\s*\*\*", texto))
                      or re.search(r"\d(\.\d+)?:1|#[0-9a-f]{3,8}", bajo)]
        temas_l = [t for t, pat in TEMAS_DOC.items() if re.search(pat, bajo)]
        reservados = set()
        for w, tok in list(sinonimos.items()) + [(t, t) for t in tokens_l]:
            pw = r"`?" + re.escape(w) + r"`?"
            if re.search(pw + r"[^.;]{0,25}\bsolo\b|\breserva\w*\b[^.;]{0,20}" + pw, bajo) or \
                    (re.search(r"no decora", bajo) and re.search(r"\b" + re.escape(w) + r"\b", bajo)):
                reservados.add(tok)
        fija_medida = bool(radio_fijado)
        if not (prohibe or limita or fija_token or piezas_l or reservados or fija_medida):
            continue
        reglas.append({"linea": i, "texto": texto, "temas": temas_l, "tokens": tokens_l, "fija_token": fija_token,
                       "piezas": piezas_l, "familias": sorted(familias), "prohibe": prohibe, "limita": limita,
                       "reservados": sorted(reservados), "radio_fijado": radio_fijado, "radio_modo": radio_modo,
                       "yaml": False})
    reglas.sort(key=lambda r: r["linea"])

    def cita(x):
        sel = " ".join(x["selector"].split())[:48]
        via = x.get("via") or ""
        if via.count(";") > 1:
            via = "; ".join(via.split("; ")[:2]) + f"; y {via.count(';') - 1} más"
        return f"{x['fichero']}:{x['linea']} `{sel}` ({x['que'][:110]})" + (f" [vía {via}]" if via else "")

    def de_pieza(x, piezas):
        if not piezas:
            return True
        if x["origen"] == "ficha":
            return bool(set(x["piezas"]) & set(piezas))
        return any(pieza_de_selector(k, x["selector"]) for k in piezas)

    filas = []
    for r in reglas:
        motivos, toca = [], False

        def motivo(tema, texto, pruebas):
            if any(m["texto"] == texto for m in motivos):
                return
            motivos.append({"tema": tema, "texto": texto, "pruebas": pruebas})

        for t in r["temas"]:
            if t == "circulo":
                continue
            rs = [x for x in rasgos if x["tema"] == t and de_pieza(x, r["piezas"])
                  and not (x["origen"] == "ficha" and r["piezas"] and not x["piezas"])]
            if not rs:
                continue
            toca = True
            if t == "movimiento":
                reduce = any("prefers-reduced-motion" in ctx for _, _, ctx, _, _, _ in aplicadas)
                if "reduced-motion" in sin_tildes(r["texto"]) and not reduce and hojas:
                    motivo(t, f"movimiento sin `prefers-reduced-motion`: {cita(rs[0])}", [rs[0]])
                continue
            if (r["prohibe"] and t in PROHIBIBLES) or t in SIEMPRE:
                if rs[0]["origen"] == "ficha":
                    motivo(t, f"{t} (según la ficha, l. {rs[0]['linea']}: «{rs[0]['valor'][:70]}»)"
                              + (f" y {len(rs) - 1} más" if len(rs) > 1 else ""), rs[:3])
                else:
                    motivo(t, f"{t}: {cita(rs[0])}" + (f" y {len(rs) - 1} más" if len(rs) > 1 else ""), rs[:3])
        # círculos y píldoras: «los únicos círculos son los puntos de los sellos»
        if "circulo" in r["temas"] and (r["prohibe"] or r["limita"]):
            exento = r"dot|punto|bullet|indicador" if "punto" in sin_tildes(r["texto"]) else None
            if "avatar" in sin_tildes(r["texto"]):
                exento = (exento + "|" if exento else "") + "avatar"
            rs = [x for x in rasgos if x["tema"] == "circulo" and not (exento and re.search(exento, x["selector"]))]
            if rs:
                toca = True
                motivo("circulo", f"círculo o píldora fuera de lo que la regla permite: {cita(rs[0])}"
                       + (f" y {len(rs) - 1} más" if len(rs) > 1 else ""), rs[:3])
        for tok in r["fija_token"]:
            rs = [x for x in rasgos if x["tema"] == "token:" + tok]
            if rs:
                toca = True
                motivo("token", f"fija el valor de `{tok}` y el CSS lo redefine: {cita(rs[0])}", rs[:1])
        for tok in r["reservados"]:
            rs = [x for x in rasgos if x["tema"] == "decora:" + tok]
            if rs:
                toca = True
                motivo("reservado", f"`{tok}` está reservado y el CSS lo usa para decorar: {cita(rs[0])}", rs[:1])
        # radio fijado para la pieza (exacto o tope)
        for pieza_r, fij in (r["radio_fijado"] or {}).items():
            modo = r["radio_modo"]
            fuera = lambda xs, fij=fij, modo=modo: [x for x in xs if x > 0 and (
                x > max(fij) + 0.5 if modo == "tope" else not any(abs(x - a) <= 0.5 for a in fij))]
            dice = (f"como mucho {max(fij):g}px" if modo == "tope" else " o ".join(f"{a:g}px" for a in fij))
            hecho = False
            for f, s, ctx, p, v, l in aplicadas:
                if hecho or not re.match(r"border(-[a-z]+)*-radius$", p):
                    continue
                for parte in partes_selector(s):
                    if not pieza_de_selector(pieza_r, sujeto_de(parte)):
                        continue
                    e = expandir(v, parte, locales.get((f, s, ctx), {}))
                    toca = True
                    malos = fuera(px_de(e))
                    if malos:
                        x = {"fichero": f, "linea": l, "selector": s, "prop": p, "valor": v,
                             "resuelto": e if e != v else "", "que": f"{p}: {v} → {e[:30]}", "origen": "css"}
                        motivo("radio", f"radio: la regla fija {dice} para {pieza_r} y el CSS pone "
                                        f"{'círculo' if malos[0] >= 9999 else f'{malos[0]:g}px'}: {cita(x)}", [x])
                        hecho = True
                        break
            for ln, nums, piezas_f, txt in radios_ficha:
                if pieza_r in piezas_f:
                    toca = True
                    malos = fuera(nums)
                    if malos:
                        x = {"fichero": nombre_ficha, "linea": ln, "selector": "(ficha)", "que": txt[:80], "origen": "ficha"}
                        motivo("radio", f"radio: la regla fija {dice} para {pieza_r} y la ficha pone "
                                        f"{malos[0]:g}px: {cita(x)}", [x])
                        break
        for pieza in r["piezas"]:
            cambios = [(f, s, ctx, p, v, l) for f, s, ctx, p, v, l in aplicadas if pieza_de_selector(pieza, s)]
            if not cambios:
                continue
            toca = True
            for fam in r["familias"]:
                de_fam = [c for c in cambios if re.search(FAMILIAS[fam], c[3])]
                if fam in ("fondo", "borde", "color"):
                    fijados = [t for t in r["tokens"] if (fam == "fondo" and re.match(r"g\d|mark", t)) or
                               (fam == "borde" and t.startswith(("rule", "paper"))) or (fam == "color" and t.startswith("paper"))]
                    if r.get("yaml"):
                        fijados = r["tokens"] if fam in ("fondo", "color", "borde") else []
                    if not fijados:
                        continue
                    ajenos = [c for c in de_fam
                              if not any(usa_token(expandir(c[4], partes_selector(c[1])[0] if partes_selector(c[1]) else c[1],
                                                            locales.get((c[0], c[1], c[2]), {})), t) for t in fijados)]
                    if ajenos:
                        c = ajenos[0]
                        x = {"fichero": c[0], "linea": c[5], "selector": c[1], "que": f"{c[3]}: {c[4][:60]}", "origen": "css"}
                        motivo(fam, f"{pieza}, {fam}: la regla dice {', '.join(f'`{t}`' for t in fijados)} y el CSS pone "
                                    f"{c[0]}:{c[5]} `{' '.join(c[1].split())[:44]}` {c[3]}: {c[4][:36]}"
                                    + (f" ({len(ajenos) - 1} más)" if len(ajenos) > 1 else ""), [x])
                elif fam == "sombra" and re.search(r"sin sombra|no llevan sombra", sin_tildes(r["texto"])):
                    con = [x for x in rasgos if x["tema"] == "sombra" and x["origen"] == "css" and pieza_de_selector(pieza, x["selector"])]
                    if con:
                        motivo("sombra", f"{pieza}: «sin sombra» y el CSS le pone sombra: {cita(con[0])}", con[:1])
        veredicto = "choca" if motivos else ("compatible" if toca else "no aplica")
        filas.append(dict(r, veredicto=veredicto, motivos=motivos))

    R["reglas"] = reglas
    R["rasgos"] = rasgos
    R["filas"] = filas
    R["ficha_por_tema"] = {t: v[:1] for t, v in ficha_por_tema.items() if v}
    R["selectores"] = sorted({parte for _, s, _, _, _, _ in aplicadas for parte in partes_selector(s)})
    return R


# ── contra el DOM ────────────────────────────────────────────────────────────
# los nombres largos antes que los cortos y con (?![\w-]): «:focus» no puede comerse el principio de «:focus-visible»
# (antes contaba «… :focus-visible» como «… -visible» y lo daba por muerto)
ESTADOS_PSEUDO = re.compile(r"::?(?:focus-visible|focus-within|focus|hover|active|visited|target|checked|"
                            r"placeholder-shown|-webkit-autofill|autofill|before|after|placeholder|selection|marker|"
                            r"first-line|first-letter|backdrop|file-selector-button|-webkit-[\w-]+|-moz-[\w-]+)"
                            r"(?![\w-])(?:\([^()]*\))?")
CONTAR = r"""(sels) => sels.map((s) => {
  try { const els = document.querySelectorAll(s);
        let sub = 0; for (const e of els) if (e.closest('[class*="subnav"]')) sub++;
        return [els.length, sub, null]; }
  catch (e) { return [0, 0, String(e.message || e).slice(0, 80)]; }
})"""


def para_contar(sel):
    limpio = ESTADOS_PSEUDO.sub("", sel).strip()
    limpio = re.sub(r":(?:is|where|not)\(\s*\)", "", limpio)
    return limpio or "*"


def comprobar_dom(selectores, op):
    """{selector: [elementos, de ellos dentro de una subnavegación, error]} sumando todas las páginas."""
    from playwright.sync_api import sync_playwright
    fuentes, adaptador = [], None
    for d in op.get("dom") or []:
        fuentes.append((d, d if re.match(r"https?://|file:", d) else Path(d).resolve().as_uri()))
    if op.get("adaptador"):
        import importlib.util
        spec = importlib.util.spec_from_file_location("adaptador_proyecto", Path(op["adaptador"]).resolve())
        adaptador = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adaptador)
        pats = [x for x in (op.get("paginas") or "").split(",") if x]
        pags = adaptador.paginas(pats)
        if op.get("max_paginas"):
            pags = pags[:op["max_paginas"]]
        fuentes += list(pags)
        origen = next((getattr(adaptador, a) for a in ("RAIZ", "QA", "BASE") if hasattr(adaptador, a)), None)
        if origen:
            print(f"origen servido: {origen}", flush=True)
    cuentas = {s: [0, 0, None] for s in selectores}
    limpios = {s: para_contar(s) for s in selectores}
    paginas_ok, sin_medir = [], []
    inicio = time.time()
    if adaptador and hasattr(adaptador, "arrancar"):
        _arrancar(adaptador)
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch()
            for nombre, url in fuentes:
                if time.time() - inicio > op["tope"]:
                    sin_medir.append((nombre, f"tope global de {op['tope']} s"))
                    continue
                ctx = nav.new_context()
                page = ctx.new_page()
                page.set_default_timeout(op["tope_pagina"] * 1000)
                try:
                    if adaptador and hasattr(adaptador, "preparar"):
                        import inspect
                        n = len(inspect.signature(adaptador.preparar).parameters)
                        adaptador.preparar(page, *((nombre, url)[:max(0, n - 1)]))
                    page.goto(url, wait_until="load", timeout=op["tope_pagina"] * 1000)
                    res = page.evaluate(CONTAR, list(limpios.values()))
                    for s, (n_el, n_sub, err) in zip(limpios, res):
                        cuentas[s][0] += n_el
                        cuentas[s][1] += n_sub
                        cuentas[s][2] = cuentas[s][2] or err
                    paginas_ok.append(nombre)
                    print(f"  dom: {nombre}", flush=True)
                except Exception as e:  # noqa: BLE001
                    sin_medir.append((nombre, f"{type(e).__name__}: {str(e)[:100]}"))
                ctx.close()
            nav.close()
    finally:
        if adaptador and hasattr(adaptador, "parar"):
            adaptador.parar()
    return {"paginas": paginas_ok, "sin_medir": sin_medir, "cuentas": cuentas, "limpios": limpios}


def aplicar_dom(R, dom):
    """Marca cada rasgo y cada choque cuyo selector no casa con nada; reclasifica la navegación lateral que el DOM
    pone dentro de una subnavegación."""
    R["dom"] = {"paginas": dom["paginas"], "sin_medir": dom["sin_medir"],
                "selectores": {s: {"elementos": c[0], "en_subnav": c[1], "error": c[2], "contado_como": dom["limpios"][s]}
                               for s, c in dom["cuentas"].items()}}
    if not dom["paginas"]:
        return
    cuenta = lambda sel: sum(dom["cuentas"].get(p, [0])[0] for p in partes_selector(sel))
    for x in R["rasgos"]:
        if x["origen"] == "css":
            x["elementos"] = cuenta(x["selector"])
    for f in R["filas"]:
        muertos = 0
        for m in f["motivos"]:
            css = [p for p in m["pruebas"] if p.get("origen") == "css"]
            m["selector_muerto"] = bool(css) and all(cuenta(p["selector"]) == 0 for p in css)
            muertos += m["selector_muerto"]
        f["solo_selectores_muertos"] = bool(f["motivos"]) and muertos == len(f["motivos"])
        if "navegación lateral" in f["piezas"]:
            for m in f["motivos"]:
                for p in m["pruebas"]:
                    sel = p.get("selector", "")
                    tot = sum(dom["cuentas"].get(q, [0, 0])[0] for q in partes_selector(sel))
                    sub = sum(dom["cuentas"].get(q, [0, 0])[1] for q in partes_selector(sel))
                    if tot and sub == tot:
                        m["en_subnav"] = True
                        m["texto"] += " — OJO: en el DOM, todos sus elementos están dentro de la subnavegación del módulo"


# ── informe ─────────────────────────────────────────────────────────────────
def informe(R, comprobar=()):
    L = []
    o = L.append
    op = R["orden"]
    hojas = op["css"]
    if R["documento"] is None:
        o("# Compatibilidad con el sistema de diseño · sin documento")
        o("")
        o(f"- Estilo: ficha {op.get('ficha') or '—'}; CSS: {', '.join(hojas) or '— (solo la ficha)'}")
        for a in R["avisos"]:
            o(f"- **No hay documento de diseño**: {a}.")
        o("- Choques con el documento de diseño: **no hay documento** (ninguna regla que cruzar). Dilo así en el informe.")
        return "\n".join(L) + "\n"
    doc = Path(R["documento"])
    filas = R["filas"]
    choca = [f for f in filas if f["veredicto"] == "choca"]
    compat = [f for f in filas if f["veredicto"] == "compatible"]
    noap = [f for f in filas if f["veredicto"] == "no aplica"]
    rasgos = R["rasgos"]
    o(f"# Compatibilidad con el sistema de diseño · {doc}")
    o("")
    o(f"- Estilo: ficha {op.get('ficha') or '—'}; CSS: {', '.join(hojas) or '— (solo la ficha: sus radios, colores, superficies y temas)'}")
    rm = R.get("radio_max")
    o(f"- Reglas sacadas del documento: {len(filas)} (de {R['lineas_doc']} líneas; tokens de color {R['tokens']}"
      + (f", radio máximo {rm:g}px" if rm is not None else "") + f"; del YAML `components:` {sum(1 for f in filas if f.get('yaml'))})")
    o(f"- **Choca: {len(choca)}** · compatible: {len(compat)} · no aplica: {len(noap)}")
    # una misma declaración del CSS (o línea de la ficha) puede chocar con varias reglas: se cuentan las dos cosas
    conflictos = {}
    for f in choca:
        for m in f["motivos"]:
            for p in m["pruebas"][:1]:
                clave = (p["fichero"], p["linea"], p.get("prop") or m["tema"])
                conflictos.setdefault(clave, {"selector": p.get("selector", ""), "que": p.get("que", ""), "lineas": set()})
                conflictos[clave]["lineas"].add(f["linea"])
    R["conflictos"] = [{"fichero": k[0], "linea": k[1], "prop": k[2], "selector": v["selector"],
                        "reglas": sorted(v["lineas"])} for k, v in sorted(conflictos.items(), key=lambda kv: -len(kv[1]["lineas"]))]
    o(f"- **Conflictos distintos: {len(conflictos)}** (declaraciones del CSS o líneas de la ficha que chocan) en "
      f"{len(choca)} filas del documento; los que chocan con más de una regla, en «Conflictos por declaración»")
    cuenta_t = {}
    for x in rasgos:
        cuenta_t[x["tema"]] = cuenta_t.get(x["tema"], 0) + 1
    o(f"- Rasgos del {'CSS' if hojas else 'estilo (ficha)'}: " + ", ".join(f"{t} {n}" for t, n in sorted(cuenta_t.items())))
    dom = R.get("dom")
    if hojas and not dom:
        o("- **DOM: sin comprobar** (ni --dom ni --adaptador): no se sabe si los selectores del CSS casan con algo. "
          "Un borrador que no casa da choques que no existen y esconde los que sí.")
    elif hojas and dom and not dom["paginas"]:
        o(f"- **DOM: no se comprobó ninguna página** ({len(dom['sin_medir'])} sin comprobar"
          + (f": {'; '.join(f'{n}: {m}' for n, m in dom['sin_medir'][:3])}" if dom["sin_medir"] else
             "; el adaptador no dio ninguna página con esos patrones (¿falta el «*» del final?)")
          + "): los selectores siguen **sin comprobar**.")
    elif hojas and dom:
        sels = dom["selectores"]
        muertos = sorted(s for s, c in sels.items() if not c["elementos"])
        o(f"- DOM: {len(dom['paginas'])} páginas comprobadas"
          + (f", {len(dom['sin_medir'])} sin comprobar ({'; '.join(f'{n}: {m}' for n, m in dom['sin_medir'][:3])})" if dom["sin_medir"] else "")
          + f"; selectores del CSS que casan con algo: {len(sels) - len(muertos)} de {len(sels)}")
        if muertos and dom["paginas"]:
            o(f"- **AVISO: {len(muertos)} de {len(sels)} selectores no casan con nada** en esas páginas: corrige el "
              f"borrador antes de leer los choques (lista en «Selectores contra el DOM»).")
            sm = [f for f in choca if f.get("solo_selectores_muertos")]
            if sm:
                o(f"- Choques que solo salen de selectores sin elementos: {len(sm)} de {len(choca)} "
                  f"({', '.join(str(f['linea']) for f in sm)})")
    for a in R["avisos"]:
        o(f"- Aviso: {a}")
    o("")
    o("## Choca")
    o("")
    o("| Línea | Regla extraída | Por qué choca |")
    o("|---|---|---|")
    for f in choca:
        o(f"| {doc.name}:{f['linea']} | {f['texto'][:160].replace('|', '/')}{'…' if len(f['texto']) > 160 else ''} | "
          + "<br>".join(m["texto"].replace("|", "/") + (" **(selector sin elementos en el DOM)**" if m.get("selector_muerto") else "")
                        for m in f["motivos"][:5])
          + (f"<br>… y {len(f['motivos']) - 5} motivos más" if len(f["motivos"]) > 5 else "") + " |")
    o("")
    o("## Conflictos por declaración")
    o("")
    o("Cada declaración del CSS (o línea de la ficha) con las reglas del documento con que choca. Una sola declaración "
      "puede llenar varias filas de «Choca»: cuenta conflictos, no filas.")
    o("")
    for c in R["conflictos"]:
        o(f"- {c['fichero']}:{c['linea']} `{' '.join(c['selector'].split())[:60]}` {c['prop']} → "
          f"{len(c['reglas'])} reglas: {', '.join(f'{doc.name}:{n}' for n in c['reglas'])}")
    o("")
    o("## Choques uno por línea (para recalcular)")
    o("")
    o("`CHOCA | regla (doc:línea) | tema | prueba (fichero:línea) | selector | declaración → valor resuelto | regla extraída`")
    o("")
    for f in choca:
        for m in f["motivos"]:
            for p in m["pruebas"][:1]:
                res = p.get("resuelto") or ""
                decl = f"{p['prop']}: {p['valor'][:70]}" if p.get("prop") else p.get("que", "")[:90]
                o(f"- CHOCA | {doc.name}:{f['linea']} | {m['tema']} | {p['fichero']}:{p['linea']} | "
                  f"`{' '.join(p.get('selector', '').split())[:70]}` | {decl}"
                  + (f" → {res[:60]}" if res else "") + (f" (vía {p['via']})" if p.get("via") else "")
                  + (" | SIN ELEMENTOS EN EL DOM" if m.get("selector_muerto") else "")
                  + f" | «{f['texto'][:90]}»")
    o("")
    o("## Compatible (el CSS toca lo mismo y no lo contradice)")
    o("")
    for f in compat:
        o(f"- {doc.name}:{f['linea']}: {f['texto'][:140]}")
    o("")
    o("## No aplica")
    o("")
    o(", ".join(f"{f['linea']}" for f in noap))
    o("")
    extraidas = {f["linea"] for f in filas}
    o(f"Las demás líneas del documento ({R['lineas_doc'] - len(extraidas)}) no se sacaron como regla. Una línea que un "
      f"informe cite como «desaparece», «dudosa» o «sin choque» tiene que estar arriba; compruébalo con --comprobar.")
    o("")
    if comprobar:
        o("## Líneas comprobadas (--comprobar)")
        o("")
        por_linea = {f["linea"]: f for f in filas}
        for n in comprobar:
            f = por_linea.get(n)
            o(f"- {doc.name}:{n}: " + (f"regla extraída, **{f['veredicto']}**" if f else
                                        "**NO es una regla extraída** (la herramienta no la cruzó: no se puede citar su veredicto)"))
        o("")
    if hojas and dom and dom["paginas"]:
        o("## Selectores contra el DOM")
        o("")
        o(f"Páginas: {', '.join(dom['paginas'][:12])}{' …' if len(dom['paginas']) > 12 else ''}. Cuenta sin estados "
          f"(:hover, :focus…) ni pseudoelementos.")
        o("")
        o("| Selector | Elementos | Contado como |")
        o("|---|---|---|")
        for s, c in sorted(dom["selectores"].items(), key=lambda kv: (kv[1]["elementos"] > 0, kv[0])):
            o(f"| `{s[:90]}` | {c['elementos'] if not c['error'] else 'error: ' + c['error']} | "
              f"{'' if c['contado_como'] == s else '`' + c['contado_como'][:60] + '`'} |")
        o("")
    fpt = R.get("ficha_por_tema") or {}
    if fpt and hojas:
        o("## Lo que la ficha del estilo pide en esos temas")
        o("")
        for t in sorted({m["tema"] for f in choca for m in f["motivos"]} | {t for f in choca for t in f["temas"]}):
            if fpt.get(t):
                n, l = fpt[t][0]
                o(f"- {t}: ficha l. {n}: «{l[:110]}»")
        o("")
    return "\n".join(L) + "\n"


def para_comparar(R):
    return {(f["linea"], f["veredicto"], tuple(sorted(m["texto"] for m in f["motivos"]))) for f in R["filas"]}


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


def main():
    ap = argparse.ArgumentParser(prog="diseno.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage=argparse.SUPPRESS)
    ap.add_argument("--proyecto", default=".")
    ap.add_argument("--ficha")
    ap.add_argument("--css", action="append", default=[])
    ap.add_argument("--doc")
    ap.add_argument("--salida")
    ap.add_argument("--json", dest="json_salida")
    ap.add_argument("--dom", action="append", default=[], help="URL o fichero HTML para contar los selectores")
    ap.add_argument("--adaptador", help="adaptador del proyecto: sus páginas, con su servidor y su sesión")
    ap.add_argument("--paginas", default="", help="patrones de páginas del adaptador, separados por comas")
    ap.add_argument("--max-paginas", type=int, default=0)
    ap.add_argument("--tope", type=int, default=600, help="segundos como mucho para la comprobación del DOM")
    ap.add_argument("--tope-pagina", type=int, default=45)
    ap.add_argument("--comprobar", default="", help="líneas del documento: ¿son reglas extraídas?")
    ap.add_argument("--recalcular", help="JSON de una pasada anterior: vuelve a calcular y compara")
    a = ap.parse_args()

    if a.recalcular:
        previo = json.loads(Path(a.recalcular).read_text(encoding="utf-8"))
        op = previo["orden"]
        cambiadas = [p for p, h in previo.get("entradas", {}).items() if huella(p) != h]
        R = calcular(op)
        if previo.get("dom") and (op.get("dom") or op.get("adaptador")):
            aplicar_dom(R, comprobar_dom(R["selectores"], op))
        a_, b_ = para_comparar(previo), para_comparar(R)
        print(f"recalculado con la orden de {a.recalcular}")
        if cambiadas:
            print("entradas que cambiaron desde entonces: " + ", ".join(cambiadas))
        if a_ == b_:
            print(f"sale lo mismo: {len(R['filas'])} reglas, {sum(f['veredicto'] == 'choca' for f in R['filas'])} choques")
            code = 0
        else:
            for x in sorted(a_ - b_):
                print(f"  antes, ya no: línea {x[0]} {x[1]}: {' / '.join(x[2])[:160]}")
            for x in sorted(b_ - a_):
                print(f"  ahora:        línea {x[0]} {x[1]}: {' / '.join(x[2])[:160]}")
            code = 1
        if a.salida:
            Path(a.salida).write_text(informe(R), encoding="utf-8")
        sys.exit(code)

    if not a.ficha and not a.css:
        ap.print_usage()
        _salir(2, "Falta --ficha o --css: no hay con qué comparar.")
    op = {"proyecto": a.proyecto, "ficha": a.ficha, "css": a.css, "doc": a.doc, "dom": a.dom,
          "adaptador": a.adaptador, "paginas": a.paginas, "max_paginas": a.max_paginas, "tope": a.tope,
          "tope_pagina": a.tope_pagina}
    R = calcular(op)
    if R["documento"] and a.css and (a.dom or a.adaptador):
        print("comprobando los selectores contra el DOM…", flush=True)
        aplicar_dom(R, comprobar_dom(R["selectores"], op))
    comprobar = [int(x) for x in a.comprobar.split(",") if x.strip().isdigit()]
    texto = informe(R, comprobar)
    print(texto, flush=True)
    if a.salida:
        Path(a.salida).write_text(texto, encoding="utf-8")
    ruta_json = a.json_salida or (str(Path(a.salida).with_suffix(".json")) if a.salida else None)
    if ruta_json:
        Path(ruta_json).write_text(json.dumps(R, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        print(f"(JSON para recalcular: {ruta_json})")
    dom = R.get("dom")
    if R["documento"] and a.css and (not dom or not dom["paginas"] or dom["sin_medir"]):
        print("Código de salida 3: los selectores del CSS no se han comprobado contra el DOM en todas las páginas "
              "(--dom o --adaptador): los choques no valen hasta entonces.", flush=True)
        sys.exit(3)
    sys.exit(1 if any(f["veredicto"] == "choca" for f in R["filas"]) else 0)


if __name__ == "__main__":
    sys.excepthook = _error_inesperado
    main()
