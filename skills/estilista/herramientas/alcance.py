"""Alcance de un cambio de estilo: qué pantallas y qué piezas toca, incluidas las compartidas que nadie mira.

Uso:
  alcance.py --antes <árbol> --despues <árbol> [--sub carpeta] [--plantillas plantillas.json | --adaptador a.py]
             [--fuera modales,menus,avisos,barras] [--dentro modales,menus,avisos,barras] [--salida alcance.md]
  alcance.py --raiz <árbol> --vars --x,--y [--selectores ".a .b,.c"] [--sub carpeta] [--plantillas …] [--fuera …]
             [--dentro …]

Con dos árboles (el original y la copia) saca el cambio solo: compara las hojas (CSS) y las plantillas de --sub (por
defecto todo el árbol) y saca las propiedades personalizadas que se definen o redefinen, los selectores con
declaraciones nuevas o cambiadas, las hojas que se enlazan de nuevo y los atributos o clases que se añaden en las
plantillas. Con --raiz se le da la lista a mano.

Para cada variable cambiada:
  - dónde se define y en qué ÁMBITO: si el selector cae en <html>, <body> o :root (también un atributo o una clase
    que en las plantillas va en <body>, como [data-vidrio]), llega a TODA la página: modales, menús desplegables y
    avisos emergentes cuelgan de <body> y la heredan aunque el estilo «no se aplique» a ellos;
  - si ya existía en el proyecto (redefinir un token del sistema no es lo mismo que crear uno);
  - quién la usa (var(--x)), en qué hoja y línea, también a través de otras variables (--b: var(--x)).
Para cada selector cambiado: qué plantillas tienen sus clases.
Con las plantillas (`plantillas.json` del adaptador, {pantalla: plantilla}, o plantilla_de_pagina() del adaptador):
qué pantallas llegan a cargar la hoja cambiada, siguiendo la herencia ({% extends %}) y las inclusiones
({% include %}).
Y las PIEZAS COMPARTIDAS de esas pantallas (modales, menús desplegables, avisos emergentes, barras fijas o pegajosas):
si alguna regla cambiada, o alguna que usa una variable cambiada, llega a ellas o a lo que llevan dentro, lo dice
expresamente. --fuera dice qué se declaró fuera del cambio («los modales no»): si llega, sale como AVISO.
--dentro dice qué piezas compartidas son parte del cambio a propósito («los modales también»): si llega, sale como
«esperado» y no como aviso; si NO llega, el AVISO es ese (se esperaba y no ocurre). Una pieza en las dos listas, o
sin declarar, se trata como hasta ahora.

Herencia: las plantillas de --sub se comparan (qué cambió), pero la herencia y las inclusiones se siguen en TODO el
árbol: una pantalla cuya plantilla vive fuera de --sub (`admin/productos/vista_previa.html`, que hereda de `page.html`)
también cuenta. Un nombre que no está tal cual bajo una carpeta `templates/` se busca por el final de la ruta
(`admin/base.html` → `themes/admin/templates/base.html`): si hay más de uno, se dice.
Un bloque de plantilla dentro de una etiqueta (`<html{% block cristal %}{% endblock %}>`) se resuelve con lo que
ponen las plantillas en ese bloque (`{% block cristal %} data-cristal{% endblock %}`): el atributo cuenta como de
<html>. Antes no se veía: «<html> lleva —» y 45 pantallas en vez de 46 (un proyecto Flask, 29-11-2026).

Error real que lo motiva (29-11-2026): una variable redefinida en <body> («el vidrio no toca los modales»), y los
modales, los menús y los avisos cambiaban de tinta.

Límites: lee el texto de las hojas y plantillas, no el DOM. No ve las clases que pone JavaScript ni las hojas que
se cargan desde otro sitio (una CDN). Un selector con ancestros (`.main-content .card`) puede llegar o no a una pieza
según dónde caiga el bloque de la plantilla: sale como «posible».

Códigos de salida: 0 hecho («dentro», «fuera» y «posible» son un inventario, no hallazgos: nunca sale con 1); 2 uso
incorrecto o una carpeta que no existe; 4 falló.
"""
import bisect
import difflib
import importlib.util
import json
import re
import sys
from html.parser import HTMLParser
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


def opcion(n, defecto=None):
    """«--x valor» o «--x=valor» (la segunda hace falta cuando el valor empieza por guiones: --vars=--ui-paper-3)."""
    for i, a in enumerate(args):
        if a.startswith(n + "="):
            del args[i]
            return a[len(n) + 1:]
    if n in args:
        i = args.index(n)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


r_antes, r_despues, r_raiz = opcion("--antes"), opcion("--despues"), opcion("--raiz")
sub = opcion("--sub", "")
ruta_plantillas, ruta_adaptador = opcion("--plantillas"), opcion("--adaptador")
fuera_pedido = [x.strip() for x in opcion("--fuera", "").split(",") if x.strip()]
dentro_pedido = [x.strip() for x in opcion("--dentro", "").split(",") if x.strip()]
vars_mano = [x.strip() for x in opcion("--vars", "").split(",") if x.strip()]
sels_mano = [x.strip() for x in opcion("--selectores", "").split(",") if x.strip()]
salida = opcion("--salida")
arbol = Path(r_despues or r_raiz or "")
if not (r_despues and r_antes) and not r_raiz:
    _salir(2, __doc__)
EXCLUIR = {".git", "node_modules", "venv", ".venv", "__pycache__", "staticfiles", "media", "site-packages"}
EXT_CSS = {".css", ".scss"}
EXT_PLANTILLA = {".html", ".htm", ".jinja", ".j2", ".njk", ".djhtml"}

PIEZAS = {
    "modales": {"clases": {"modal", "modal-dialog", "modal-content"}, "etiquetas": {"dialog"}},
    "menus": {"clases": {"dropdown-menu", "offcanvas", "popover"}, "etiquetas": set()},
    "avisos": {"clases": {"toast", "toast-container", "alert-dismissible", "tooltip"}, "etiquetas": set()},
    "barras": {"clases": {"fixed-top", "fixed-bottom", "sticky-top", "sticky-bottom"}, "etiquetas": set()},
}
NOMBRE_PIEZA = {"modales": "modales y diálogos", "menus": "menús desplegables", "avisos": "avisos emergentes",
                "barras": "barras fijas o pegajosas"}


def ficheros(raiz):
    base = raiz / sub if sub else raiz
    for f in base.rglob("*"):
        if f.is_file() and f.suffix.lower() in EXT_CSS | EXT_PLANTILLA and not (EXCLUIR & set(f.parts)):
            yield f


def leer(f):
    try:
        return f.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        return ""


# ── CSS ──────────────────────────────────────────────────────────────────────
def sin_comentarios(t):
    return re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), t, flags=re.S)


def reglas_css(texto):
    """[(selector, contexto, [(prop, valor, línea)], línea)] de una hoja; entiende @media/@supports/@layer anidados."""
    t = sin_comentarios(texto)
    inicios = [0] + [m.end() for m in re.finditer(r"\n", t)]
    linea = lambda pos: bisect.bisect_right(inicios, pos)
    reglas, pila, buf, ini, i, n = [], [], [], 0, 0, len(t)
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
            buf, ini_bloque = [], i + 1
            if preludio.startswith("@") and re.match(r"@(media|supports|layer|container|document|scope)\b", preludio):
                pila.append(preludio)
                i += 1
                continue
            # bloque de declaraciones (o @font-face, @keyframes…): hasta su llave de cierre, con anidados
            prof, j = 1, i + 1
            while j < n and prof:
                if t[j] == "{":
                    prof += 1
                elif t[j] == "}":
                    prof -= 1
                j += 1
            cuerpo = t[ini_bloque:j - 1]
            if not preludio.startswith("@"):
                decls, pos = [], ini_bloque
                for trozo in re.split(r";(?![^(]*\))", cuerpo):
                    if ":" in trozo and "{" not in trozo:
                        prop, _, valor = trozo.partition(":")
                        if prop.strip():
                            off = len(trozo) - len(trozo.lstrip())
                            decls.append((prop.strip().lower() if not prop.strip().startswith("--") else prop.strip(),
                                          valor.strip(), linea(pos + off)))
                    pos += len(trozo) + 1
                reglas.append((preludio, " ".join(pila), decls, linea(ini_bloque - 1)))
            i = j
            continue
        if c == "}":
            if pila:
                pila.pop()
            buf = []
            i += 1
            continue
        if c == ";" and not pila and "".join(buf).strip().startswith("@"):
            buf = []          # @import, @charset
            i += 1
            continue
        buf.append(c)
        i += 1
    return reglas


def selectores(preludio):
    return [s.strip() for s in re.split(r",(?![^(]*\))", preludio) if s.strip()]


def compuestos(sel):
    """Partes de un selector separadas por combinadores, sin lo de dentro de :not()/:is() (para la clave)."""
    limpio = re.sub(r"\([^()]*\)", "", sel)
    return [p for p in re.split(r"\s*[>+~]\s*|\s+", limpio.strip()) if p]


def clases_de(compuesto):
    return set(re.findall(r"\.([\w-]+)", compuesto))


def atributos_de(compuesto):
    return set(re.findall(r"\[([\w-]+)", compuesto))


def etiqueta_de(compuesto):
    m = re.match(r"([a-zA-Z][\w-]*)", compuesto)
    return m.group(1).lower() if m else ""


# ── plantillas ──────────────────────────────────────────────────────────────
QUITAR_TAGS = re.compile(r"{%.*?%}|{{.*?}}|{#.*?#}", re.S)


def clases_plantilla(texto):
    t = QUITAR_TAGS.sub(" ", texto)
    return {c for m in re.finditer(r"""class\s*=\s*["']([^"']*)["']""", t) for c in m.group(1).split()}


class Arbol(HTMLParser):
    """Recorre una plantilla y apunta, para cada pieza compartida, las clases y etiquetas que lleva dentro."""
    VACIAS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pila, self.piezas = [], []   # pila: (etiqueta, clases, índice de pieza o None)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        clases = set((a.get("class") or "").split())
        tipo = next((k for k, v in PIEZAS.items() if clases & v["clases"] or tag in v["etiquetas"]), None)
        if tipo == "menus" and "dropdown-menu" not in clases and not clases & {"offcanvas", "popover"}:
            tipo = None
        idx = None
        if tipo and not any(p[2] is not None and self.piezas[p[2]]["tipo"] == tipo for p in self.pila):
            idx = len(self.piezas)
            self.piezas.append({"tipo": tipo, "linea": self.getpos()[0], "id": a.get("id") or "",
                                "clases_raiz": clases, "dentro": set(), "etiquetas": set(),
                                "ancestros": {c for _, cs, _ in self.pila for c in cs}})
        for _, _, j in self.pila:
            if j is not None:
                self.piezas[j]["dentro"] |= clases
                self.piezas[j]["etiquetas"].add(tag)
        if tag not in self.VACIAS:
            self.pila.append((tag, clases, idx))

    def handle_endtag(self, tag):
        for k in range(len(self.pila) - 1, -1, -1):
            if self.pila[k][0] == tag:
                del self.pila[k:]
                break


def piezas_de(texto):
    a = Arbol()
    try:
        a.feed(QUITAR_TAGS.sub(" ", texto))
    except Exception:  # noqa: BLE001
        pass
    for p in a.piezas:
        p["dentro"] |= p["clases_raiz"]
    return a.piezas


# ── lectura del árbol ───────────────────────────────────────────────────────
def indexar(raiz):
    css, plant = {}, {}
    for f in ficheros(raiz):
        rel = f.relative_to(raiz).as_posix()
        (css if f.suffix.lower() in EXT_CSS else plant)[rel] = leer(f)
    return css, plant


css_d, plant_d = indexar(arbol)


def plantillas_del_arbol(raiz):
    """Todas las plantillas del árbol (no solo las de --sub): la herencia puede venir de fuera."""
    out = {}
    for f in raiz.rglob("*"):
        if f.is_file() and f.suffix.lower() in EXT_PLANTILLA and not (EXCLUIR & set(f.parts)):
            out[f.relative_to(raiz).as_posix()] = leer(f)
    return out


plant_todas = dict(plantillas_del_arbol(arbol)) if sub else dict(plant_d)
plant_todas.update(plant_d)
reglas_d = {rel: reglas_css(t) for rel, t in css_d.items()}


def estilos_en_plantillas(plant):
    """Los <style> de las plantillas, como hojas: «plantilla.html#style» (con los números de línea de la plantilla)."""
    hojas = {}
    for rel, t in plant.items():
        trozos = []
        for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", t, re.S | re.I):
            antes = t[:m.start(1)].count("\n")
            trozos.append("\n" * (antes - sum(x.count("\n") for x in trozos)) + m.group(1))
        if trozos:
            hojas[rel + "#style"] = QUITAR_TAGS.sub(" ", "".join(trozos))
    return hojas


css_d.update(estilos_en_plantillas(plant_d))
reglas_d.update({rel: reglas_css(t) for rel, t in css_d.items() if rel.endswith("#style")})

# nombres lógicos de las plantillas (relativos a su carpeta templates/), como los busca el motor
def nombre_logico(rel):
    partes = rel.split("/")
    if "templates" in partes:
        k = len(partes) - 1 - partes[::-1].index("templates")
        return "/".join(partes[k + 1:])
    return rel


por_nombre = {}
# primero las de --sub (y dentro, las de su templates/), después el resto del árbol
for rel in sorted(plant_todas, key=lambda r: (r not in plant_d, not r.startswith((sub + "/" if sub else "") + "templates/"), r)):
    por_nombre.setdefault(nombre_logico(rel), rel)
sin_templates = {rel: "/" + rel.replace("/templates/", "/") for rel in plant_todas}
avisos_nombres = []


def resolver(nombre):
    """El fichero de una plantilla por su nombre lógico; si no está tal cual, por el final de la ruta sin «templates/»
    (`admin/base.html` → `…/themes/admin/templates/base.html`)."""
    if nombre in por_nombre:
        return por_nombre[nombre]
    cand = sorted((rel for rel, s in sin_templates.items() if s.endswith("/" + nombre)), key=lambda r: (r not in plant_d, r))
    if not cand:
        return None
    if len(cand) > 1:
        avisos_nombres.append(f"`{nombre}` resuelto a `{cand[0]}` por el final de la ruta; también encaja en "
                              + ", ".join(f"`{c}`" for c in cand[1:3]))
    por_nombre[nombre] = cand[0]
    return cand[0]
RE_HEREDA = re.compile(r"""{%\s*extends\s+["']([^"']+)["']""")
RE_INCLUYE = re.compile(r"""{%\s*include\s+["']([^"']+)["']""")


def cadena(nombre, vistos=None):
    """La plantilla, sus bases y todo lo que incluyen (transitivo): lo que acaba en la página servida."""
    vistos = set() if vistos is None else vistos
    if nombre in vistos or resolver(nombre) is None:
        return vistos
    vistos.add(nombre)
    t = plant_todas[resolver(nombre)]
    for m in list(RE_HEREDA.finditer(t)) + list(RE_INCLUYE.finditer(t)):
        cadena(m.group(1), vistos)
    return vistos


# pantallas → plantilla
pantallas = {}
if ruta_plantillas:
    pantallas = json.loads(Path(ruta_plantillas).read_text(encoding="utf-8"))
elif ruta_adaptador:
    spec = importlib.util.spec_from_file_location("adaptador_proyecto", Path(ruta_adaptador).resolve())
    ad = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ad)
    if hasattr(ad, "plantilla_de_pagina"):
        pantallas = {n: ad.plantilla_de_pagina(n) for n, _ in ad.paginas([])}
pantallas = {n: p for n, p in pantallas.items() if p}
cadena_de = {n: cadena(p) for n, p in pantallas.items()}


# ── niveles: lo que cae en <html> (o :root) y lo que cae en <body>, según las plantillas ─────────────────────
en = {"html": {"atributos": set(), "clases": set()}, "body": {"atributos": set(), "clases": set()}}
bloques_en_etiqueta = []     # (etiqueta, bloque, lo que ponen las plantillas)
contenido_bloque = {}
for t in plant_todas.values():
    for m in re.finditer(r"{%-?\s*block\s+([\w-]+)\s*-?%}(.*?){%-?\s*endblock", t, re.S):
        if len(m.group(2)) < 400:
            contenido_bloque.setdefault(m.group(1), set()).add(m.group(2))
for t in plant_d.values():
    for m in re.finditer(r"<(html|body)\b((?:{%.*?%}|[^>])*)>", t, re.S):
        extra = ""
        for b in re.findall(r"{%-?\s*block\s+([\w-]+)", m.group(2)):
            puesto = " ".join(contenido_bloque.get(b, set()))
            if puesto.strip():
                bloques_en_etiqueta.append((m.group(1), b, " ".join(sorted({x.strip() for x in contenido_bloque[b] if x.strip()}))[:80]))
            extra += " " + puesto
        crudo = re.sub(r"{%-?\s*(end)?block[^%]*%}", " ", m.group(2)) + " " + extra
        sin_valores = re.sub(r"""=\s*("[^"]*"|'[^']*'|\S+)""", " ", crudo)
        en[m.group(1)]["atributos"] |= set(re.findall(r"(?:^|\s)([\w-]+)(?=\s|$)", QUITAR_TAGS.sub(" ", sin_valores)))
        cm = re.search(r"""class\s*=\s*["']([^"']*)["']""", crudo)
        if cm:
            en[m.group(1)]["clases"] |= set(QUITAR_TAGS.sub(" ", cm.group(1)).split())
for x in en.values():
    x["atributos"] -= {"class", "id", "style", "lang", "dir"}


def nivel(comp):
    """'html' si el compuesto cae en <html> o :root, 'body' si cae en <body>, None si es una pieza."""
    e = etiqueta_de(comp)
    if comp.startswith(":root") or e == "html":
        return "html"
    if e == "body":
        return "body"
    if e or comp in ("*", ""):
        return None
    at, cl = atributos_de(comp), clases_de(comp)
    for niv in ("html", "body"):
        if at & en[niv]["atributos"] or (not at and cl and cl & en[niv]["clases"]):
            return niv
    return None


def nivel_sel(sel):
    comps = compuestos(sel)
    return nivel(comps[-1]) if comps else None


def compuesto_es_pagina(comp):
    return nivel(comp) is not None


AMBITO = {"html": "**toda la página** (:root/html)",
          "body": "**toda la página desde &lt;body&gt;**: modales, menús y avisos incluidos",
          None: "solo esas piezas"}


# ── el cambio ────────────────────────────────────────────────────────────────
cambio = {"vars": {}, "reglas": [], "hojas_nuevas": [], "plantillas": [], "hojas": []}
if r_antes:
    css_a, plant_a = indexar(Path(r_antes))
    css_a.update(estilos_en_plantillas(plant_a))
    for rel in sorted(set(css_a) | set(css_d)):
        if css_a.get(rel) == css_d.get(rel):
            continue
        cambio["hojas"].append(rel)
        viejas = {(s, ctx): {p: v for p, v, _ in ds} for s, ctx, ds, _ in reglas_css(css_a.get(rel, ""))}
        for s, ctx, ds, ln in reglas_d.get(rel, []):
            antes_d = viejas.get((s, ctx), {})
            nuevas = [(p, v, l) for p, v, l in ds if antes_d.get(p) != v]
            for p, v, l in nuevas:
                if p.startswith("--"):
                    cambio["vars"].setdefault(p, []).append((rel, l, s, ctx, v))
            if nuevas:
                cambio["reglas"].append((rel, ln, s, ctx, [p for p, _, _ in nuevas]))
    for rel in sorted(set(plant_a) | set(plant_d)):
        if plant_a.get(rel) == plant_d.get(rel):
            continue
        dif = [l for l in difflib.unified_diff(plant_a.get(rel, "").splitlines(), plant_d.get(rel, "").splitlines(), lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        mas = "\n".join(l[1:] for l in dif if l.startswith("+"))
        menos = "\n".join(l[1:] for l in dif if l.startswith("-"))
        hojas = re.findall(r"""href=["'][^"']*?([\w.-]+\.css)""", mas) + re.findall(r"""static\s+["']([^"']+\.css)""", mas)
        cambio["hojas_nuevas"] += [h.rsplit("/", 1)[-1] for h in hojas]
        at_mas = set(re.findall(r"\s(data-[\w-]+)", mas)) - set(re.findall(r"\s(data-[\w-]+)", menos))
        cl_mas = clases_plantilla(mas) - clases_plantilla(menos)
        cambio["plantillas"].append((rel, len(dif), sorted(at_mas), sorted(cl_mas)))
else:
    for v in vars_mano:
        cambio["vars"][v] = [(rel, l, s, ctx, val) for rel, rs in reglas_d.items() for s, ctx, ds, _ in rs
                             for p, val, l in ds if p == v]
    for s in sels_mano:
        hallado = False
        for rel, rs in reglas_d.items():
            for sel, ctx, ds, ln in rs:
                if s in selectores(sel) or s == sel:
                    cambio["reglas"].append((rel, ln, sel, ctx, [p for p, _, _ in ds]))
                    hallado = True
        if not hallado:
            cambio["reglas"].append(("(dado a mano)", 0, s, "", []))

# ── efectos: qué elementos (por selector) cambian algo que se ve ────────────
# (selector sujeto, hoja, línea, contexto, propiedad, por qué)
efectos, efectos_pagina = [], []
for rel, ln, sel, ctx, props in cambio["reglas"]:
    for s in selectores(sel):
        n = nivel_sel(s)
        visibles = [p for p in props if not p.startswith("--")]
        if n is None:
            efectos.append((s, rel, ln, ctx, ", ".join(props[:4]), "regla cambiada"))
        elif visibles:
            efectos_pagina.append((s, rel, ln, ctx, ", ".join(visibles[:4])))


def propagar(var, niv, camino, vistos, salida_usos):
    """Usos de una variable redefinida en el nivel niv (html o body). var() se resuelve donde se declara: una
    regla de <html>/:root que lee la variable no ve la redefinición hecha en <body>."""
    if (var, niv) in vistos:
        return
    vistos.add((var, niv))
    pat = re.compile(r"var\(\s*" + re.escape(var) + r"\s*[,)]")
    for rel, rs in reglas_d.items():
        for s_regla, ctx, ds, _ in rs:
            for p, v, l in ds:
                if not pat.search(v):
                    continue
                for s in selectores(s_regla):
                    n = nivel_sel(s)
                    if n == "html" and niv == "body":
                        salida_usos.append((s, rel, l, ctx, p, camino, "no le llega (se resuelve en html)"))
                        continue
                    salida_usos.append((s, rel, l, ctx, p, camino, ""))
                    if p.startswith("--") and n is not None:
                        propagar(p, "body" if "body" in (n, niv) else "html", camino + [p], vistos, salida_usos)
                    elif n is None:
                        efectos.append((s, rel, l, ctx, p, " ← ".join(reversed(camino))))
                    else:
                        efectos_pagina.append((s, rel, l, ctx, p + " ← " + " ← ".join(reversed(camino))))
    for rel, t in plant_d.items():
        for m in re.finditer(r"""style\s*=\s*["'][^"']*var\(\s*""" + re.escape(var), t):
            salida_usos.append(("(style en la plantilla)", rel, t[:m.start()].count("\n") + 1, "", "style", camino, ""))


usos, definidas_fuera, niveles_var = {}, {}, {}
for v, defs in cambio["vars"].items():
    usos[v] = []
    niveles_var[v] = sorted({nivel_sel(s) or "pieza" for d in defs for s in selectores(d[2])})
    for niv in ("html", "body"):
        if any(nivel_sel(s) == niv for d in defs for s in selectores(d[2])):
            propagar(v, niv, [v], set(), usos[v])
    definidas_fuera[v] = [(rel, l, s) for rel, rs in reglas_d.items() if rel not in cambio["hojas"]
                          for s, ctx, ds, _ in rs for p, _, l in ds if p == v]

# ── pantallas a las que llega ───────────────────────────────────────────────
# con dos árboles, las hojas cambiadas; a mano, las hojas donde están las variables y los selectores dados
hojas_alcance = cambio["hojas"] or sorted({d[0] for defs in cambio["vars"].values() for d in defs}
                                          | {r[0] for r in cambio["reglas"] if r[0] != "(dado a mano)"})
hojas_cambiadas = {h.rsplit("/", 1)[-1] for h in hojas_alcance if not h.endswith("#style")} | set(cambio["hojas_nuevas"])
plantillas_con_style = {nombre_logico(h[:-len("#style")]) for h in hojas_alcance if h.endswith("#style")}


def carga_hoja(nombres):
    return any(n in plantillas_con_style for n in nombres) or \
        any(h in plant_todas.get(resolver(n) or "", "") for n in nombres for h in hojas_cambiadas)


alcanzadas = sorted(n for n, c in cadena_de.items() if carga_hoja(c)) if pantallas else []
fuera_de_sub = sorted(n for n in alcanzadas if (resolver(pantallas[n]) or "") not in plant_d)
sin_plantilla = sorted(n for n, p_ in pantallas.items() if not resolver(p_))
# sin pantallas alcanzadas se miran todas las plantillas de --sub (como antes), no las del resto del árbol
plantillas_alcanzadas = set().union(*(cadena_de[n] for n in alcanzadas)) if alcanzadas else \
    {nombre_logico(r) for r in plant_d}

# barras fijas o pegajosas que pone el CSS (position: fixed/sticky), además de las clases de Bootstrap
otras = set().union(*(v["clases"] for k, v in PIEZAS.items() if k != "barras"))
for rs in reglas_d.values():
    for s_regla, ctx, ds, _ in rs:
        if any(p == "position" and re.match(r"(fixed|sticky)\b", v) for p, v, _ in ds):
            for s in selectores(s_regla):
                comps = compuestos(s)
                cl = clases_de(comps[-1]) if comps else set()
                if cl and not cl & otras and nivel_sel(s) is None and len(cl) == 1:
                    PIEZAS["barras"]["clases"] |= cl

incluidas = {m.group(1) for t in plant_todas.values() for m in RE_INCLUYE.finditer(t)}
clases_alcanzadas = set().union(*(clases_plantilla(plant_todas[resolver(n)]) for n in plantillas_alcanzadas if resolver(n)))
piezas = []
for nombre in sorted(plantillas_alcanzadas):
    rel = resolver(nombre)
    if not rel:
        continue
    # «completa»: la plantilla no hereda ni se incluye en otra, así que los ancestros de sus piezas están todos aquí
    completa = not RE_HEREDA.search(plant_todas[rel]) and nombre not in incluidas
    for p in piezas_de(plant_todas[rel]):
        p["plantilla"], p["nombre"], p["completa"] = rel, nombre, completa
        p["pantallas"] = sorted(n for n in alcanzadas if nombre in cadena_de[n])
        piezas.append(p)


def llega(sel, pieza):
    """'sí', 'posible' o None: ¿la regla con este selector pinta la pieza o algo de dentro?"""
    comps = compuestos(sel)
    if not comps:
        return None
    sujeto = comps[-1]
    cl, et = clases_de(sujeto), etiqueta_de(sujeto)
    if nivel(sujeto):
        toca = True                                   # pinta <body>/<html>: lo heredan todas las piezas
    elif cl:
        toca = cl <= pieza["dentro"]
    else:
        toca = bool(et) and et in pieza["etiquetas"]
    if not toca:
        return None
    ancestros = [c for c in comps[:-1] if nivel(c) is None]
    if not ancestros:
        return "sí"
    cl_anc = set().union(*(clases_de(c) for c in ancestros))
    if cl_anc and cl_anc <= (pieza["ancestros"] | pieza["dentro"]):
        return "sí"
    # los ancestros de la pieza se conocen todos (plantilla raíz) o la clase del ancestro no está en ninguna
    # plantilla de esas pantallas: no puede llegar
    if pieza["completa"] or not cl_anc <= clases_alcanzadas:
        return None
    return "posible"


por_pieza = {}
for p in piezas:
    vistos = set()
    for s, rel, l, ctx, prop, como in efectos:
        r = llega(s, p)
        if r and (s, rel, l) not in vistos:
            vistos.add((s, rel, l))
            por_pieza.setdefault(id(p), (p, []))[1].append((r, s, rel, l, ctx, prop, como))

# ── informe ─────────────────────────────────────────────────────────────────
L = []
o = L.append
corto = lambda rel: rel.rsplit("/", 1)[-1]
o(f"# Alcance del cambio · {arbol}" + (f" (frente a {r_antes})" if r_antes else ""))
o("")
o("## El cambio")
o("")
if r_antes:
    o(f"- Hojas cambiadas: {len(cambio['hojas'])}: " + ", ".join(f"`{h}`" for h in cambio["hojas"]))
    o(f"- Plantillas cambiadas: {len(cambio['plantillas'])}")
    for rel, n, at, cl in cambio["plantillas"]:
        o(f"  - `{rel}`: {n} líneas; atributos nuevos {', '.join(at) or '—'}; clases nuevas {', '.join(cl[:12]) or '—'}")
    if cambio["hojas_nuevas"]:
        o(f"- Hojas enlazadas de nuevo: {', '.join(cambio['hojas_nuevas'])}")
o(f"- Reglas nuevas o cambiadas: {len(cambio['reglas'])}; variables definidas o cambiadas: {len(cambio['vars'])} "
  f"({sum(bool(definidas_fuera[v]) for v in cambio['vars'])} ya existían en el proyecto)")
o(f"- En las plantillas, &lt;html&gt; lleva {sorted(en['html']['atributos'] | en['html']['clases']) or '—'} y &lt;body&gt; lleva "
  f"{sorted(en['body']['atributos'] | en['body']['clases']) or '—'}: un selector con eso cae en toda la página")
for etq, b, puesto in bloques_en_etiqueta:
    o(f"  - &lt;{etq}&gt; lleva el bloque `{{% block {b} %}}`; las plantillas ponen en él: `{puesto}`")
o("")
o("## Variables que ya existían y se redefinen")
o("")
redef = [v for v in cambio["vars"] if definidas_fuera[v]]
if not redef:
    o("Ninguna: todas las variables del cambio son nuevas.")
else:
    o("| Variable | Se redefine en (ámbito) | Antes estaba en | Reglas que la leen (y les llega / no) |")
    o("|---|---|---|---|")
    for v in sorted(redef):
        defs = cambio["vars"][v]
        amb = "; ".join(f"`{corto(d[0])}:{d[1]}` `{' '.join(d[2].split())[:50]}`{' @' + d[3] if d[3] else ''} → "
                        + AMBITO[nivel_sel(selectores(d[2])[0]) if selectores(d[2]) else None] for d in defs[:3])
        ya = ", ".join(f"`{corto(r)}:{l}` `{' '.join(s.split())[:30]}`" for r, l, s in definidas_fuera[v][:2])
        us = usos[v]
        llegan = [u for u in us if not u[6]]
        nollegan = [u for u in us if u[6]]
        o(f"| `{v}` | {amb} | {ya} | {len(llegan)} le llegan, {len(nollegan)} no (se resuelven en html)"
          + (": " + ", ".join(f"`{' '.join(u[0].split())[:36]}` ({corto(u[1])}:{u[2]})" for u in llegan[:6])
             + (" …" if len(llegan) > 6 else "") if llegan else "") + " |")
o("")
nuevas = [v for v in cambio["vars"] if not definidas_fuera[v]]
if nuevas:
    pag = [v for v in nuevas if set(niveles_var[v]) & {"html", "body"}]
    o(f"Variables nuevas: {len(nuevas)} ({len(pag)} puestas en html/body, el resto en piezas): "
      + ", ".join(f"`{v}`" for v in sorted(nuevas)[:30]) + (" …" if len(nuevas) > 30 else ""))
    o("")
if efectos_pagina:
    o(f"Reglas que pintan la página entera (html/body): {len({(e[0], e[1], e[2]) for e in efectos_pagina})}: "
      + ", ".join(sorted({f'`{e[0]}` ({corto(e[1])}:{e[2]}, {e[4][:40]})' for e in efectos_pagina})[:8]))
    o("")
o("## Pantallas")
o("")
if pantallas:
    o(f"- Cargan una hoja cambiada (por herencia o inclusión): **{len(alcanzadas)} de {len(pantallas)}** pantallas")
    grupos = {}
    for n in alcanzadas:
        grupos.setdefault(n.split("__")[0], []).append(n)
    for g, ns in sorted(grupos.items(), key=lambda x: -len(x[1])):
        o(f"  - `{g}__*`: {len(ns)}")
    o(f"- Plantillas en juego (las de esas pantallas, con bases e inclusiones): {len(plantillas_alcanzadas)}")
    if fuera_de_sub:
        o(f"- Con la plantilla fuera de `{sub}` (heredan de dentro): {len(fuera_de_sub)}: "
          + ", ".join(f"`{n}` ({pantallas[n]})" for n in fuera_de_sub[:8]) + (" …" if len(fuera_de_sub) > 8 else ""))
    if sin_plantilla:
        o(f"- **Pantallas cuya plantilla no se encuentra en el árbol** ({len(sin_plantilla)}): no se sabe si les llega: "
          + ", ".join(f"`{n}` ({pantallas[n]})" for n in sin_plantilla[:8]) + (" …" if len(sin_plantilla) > 8 else ""))
    for a_ in avisos_nombres[:5]:
        o(f"- Aviso: {a_}")
else:
    o("- Sin plantillas.json ni adaptador: no se sabe a qué pantallas llega (se miran todas las plantillas).")
o("")
o("## Piezas compartidas a las que llega")
o("")
avisos = []
resumen_tipos = []
for tipo in PIEZAS:
    total = [p for p in piezas if p["tipo"] == tipo]
    if not total:
        o(f"### {NOMBRE_PIEZA[tipo]}: no hay en las plantillas de esas pantallas (los que cree JavaScript no se ven aquí)")
        o("")
        resumen_tipos.append(f"{NOMBRE_PIEZA[tipo]}: no hay")
        continue
    tocadas = [(p, lista) for p, lista in por_pieza.values() if p["tipo"] == tipo]
    seguro = [x for x in tocadas if any(r == "sí" for r, *_ in x[1])]
    pantallas_t = {n for p, _ in tocadas for n in p["pantallas"]}
    declarada = any(tipo.startswith(f[:4].lower()) for f in fuera_pedido)
    dentro = any(tipo.startswith(f[:4].lower()) for f in dentro_pedido) and not declarada
    resumen_tipos.append(f"{NOMBRE_PIEZA[tipo]} {len(tocadas)} de {len(total)}")
    o(f"### {NOMBRE_PIEZA[tipo]}: el cambio llega a {len(tocadas)} de {len(total)} "
      f"({len(seguro)} seguro, {len(tocadas) - len(seguro)} posible)" + (f", en {len(pantallas_t)} pantallas" if pantallas else "")
      + (" · declaradas DENTRO del cambio" if dentro else ""))
    o("")
    if dentro and not tocadas:
        o(f"**AVISO: se declararon dentro del cambio («{', '.join(dentro_pedido)}») y no les llega nada.**")
        o("")
        avisos.append(f"{NOMBRE_PIEZA[tipo]}: declarados dentro y el cambio no llega a ninguno de {len(total)}")
    if tocadas:
        if dentro:
            o(f"Esperado: se declararon dentro del cambio («{', '.join(dentro_pedido)}»). Ábrelos en las capturas igual.")
            o("")
            resumen_tipos[-1] += " (dentro, esperado)"
        elif declarada:
            o(f"**AVISO: se declararon fuera del cambio («{', '.join(fuera_pedido)}») y les llega.**")
            o("")
            avisos.append(f"{NOMBRE_PIEZA[tipo]}: declarados fuera y el cambio llega a {len(tocadas)} de {len(total)} "
                          f"({len(seguro)} seguro)")
        else:
            avisos.append(f"{NOMBRE_PIEZA[tipo]}: el cambio llega a {len(tocadas)} de {len(total)} ({len(seguro)} seguro)")
    for p, lista in sorted(tocadas, key=lambda x: (not any(r == "sí" for r, *_ in x[1]), x[0]["plantilla"], x[0]["linea"])):
        lista.sort(key=lambda e: (e[0] != "sí", e[6] != "regla cambiada", e[1]))
        o(f"- `{p['plantilla']}:{p['linea']}`{' #' + p['id'] if p['id'] else ''} "
          f"({len(p['pantallas'])} pantallas): {len(lista)} reglas")
        for r, s, rel, l, ctx, prop, como in lista[:6]:
            o(f"    - {r}: `{' '.join(s.split())[:70]}` ({corto(rel)}:{l}{' @' + ctx if ctx else ''}; {prop[:40]}"
              + (f"; vía {como}" if como != "regla cambiada" else "; regla cambiada") + ")")
        if len(lista) > 6:
            o(f"    - … y {len(lista) - 6} más")
    for p in [p for p in total if id(p) not in por_pieza][:5]:
        o(f"- no le llega: `{p['plantilla']}:{p['linea']}`{' #' + p['id'] if p['id'] else ''}")
    o("")
o("## Avisos")
o("")
if avisos or any(dentro_pedido):
    avisos.append("captura esas piezas abiertas, antes y después (capturar.py --abrir modales,menus,avisos), "
                  "y no digas «no cambian» sin esas capturas")
for a in avisos or ["ninguno: el cambio no llega a piezas compartidas"]:
    o(f"- {a}")
o("")
o("Resumen: " + "; ".join(resumen_tipos) if resumen_tipos else "Resumen: no hay piezas compartidas en esas plantillas")
texto = "\n".join(L) + "\n"
try:
    print(texto)
except OSError:
    pass
if salida:
    Path(salida).write_text(texto, encoding="utf-8")
