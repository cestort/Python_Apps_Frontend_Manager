"""Cadenas sin traducir: los textos que un cambio añade a las plantillas y que no están en los catálogos .po / .mo.

Uso:
  traducciones.py --repo <copia> --base <commit> [--catalogos <carpeta>] [--salida trad.json] [--todas]
  traducciones.py --antes <árbol> --despues <árbol> [--catalogos <carpeta>] [--salida trad.json]
  traducciones.py --diff cambio.patch --despues <árbol> [--catalogos <carpeta>]

Mira solo las líneas AÑADIDAS por el cambio (git diff de <base> a la copia, o el diff entre dos árboles, o un parche)
en plantillas (.html, .jinja, .jinja2, .j2, .djhtml, .txt, .xml) y en .py/.js con llamadas a gettext. En cada línea
añadida saca:
  marcadas     las cadenas que pasan por la traducción:
                 Jinja (Flask-Babel, pybabel): {% trans %}…{% endtrans %} (con variables: {{ x }} → %(x)s;
                 {% pluralize %}; «trimmed»), _("…"), gettext("…"), ngettext("…", "…", n), lazy_gettext, _l;
                 Django: {% trans "…" %}, {% translate "…" %}, {% blocktrans %}…{% endblocktrans %},
                 {% blocktranslate %}, gettext / gettext_lazy / pgettext.
  literales    textos en lengua natural que NO pasan por la traducción, en un proyecto que sí traduce:
                 atributos aria-label, title, placeholder, alt, aria-description y aria-roledescription con texto fijo;
                 cadenas con espacios dentro de {{ … }} (form.q.label("Search for matching items"),
                 placeholder="…" como argumento) que no van dentro de _();
                 texto entre etiquetas («>Some text<») fuera de {% trans %}. Este último es heurístico: míralo.
Y las busca en los catálogos (por defecto, todos los .po y .mo bajo la copia, sin venv ni node_modules):
  - en el .po: si el msgid está y su msgstr no está vacío ni marcado «fuzzy», en cuántos idiomas;
  - en el .mo (lo que se usa de verdad al servir): en cuántos idiomas está compilada.
Una cadena marcada que no está en ningún catálogo se ve en el idioma original en TODOS los idiomas: es un texto sin
traducir aunque la plantilla esté bien. Si el msgid ya estaba en el antes (la misma cadena en otro sitio), se dice:
puede que ya estuviera sin traducir, pero ahora sale en un sitio nuevo (una etiqueta visible que antes era un
placeholder sigue contando).

Salida: una fila por cadena con su fichero:línea, «en .po k/N», «en .mo k/N» y si ya estaba; al final, cuántas
quedan sin traducir (marcadas que faltan en algún idioma + literales). Código de salida 1 si hay alguna; 2 uso incorrecto (o una --base que git no conoce).
--todas lista también las que están traducidas en todos los idiomas.
"""
import difflib
import gettext
import json
import re
import subprocess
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
if {"-h", "--help"} & set(args) or not args:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)


def local(p):
    m = re.match(r"^/([a-zA-Z])/(.*)$", p or "")
    return f"{m.group(1)}:/{m.group(2)}" if m else p


def opcion(nombre):
    return local(args[args.index(nombre) + 1]) if nombre in args else None


repo, base = opcion("--repo"), opcion("--base")
antes_d, despues_d = opcion("--antes"), opcion("--despues")
diff_f, catalogos_d, salida = opcion("--diff"), opcion("--catalogos"), opcion("--salida")
todas = "--todas" in args
if repo and not base:
    _salir(2, "--repo necesita --base <commit de partida>.")
raiz = Path(repo or despues_d or ".")
if not (repo or (antes_d and despues_d) or (diff_f and despues_d)):
    _salir(2, "Da --repo y --base, o --antes y --despues, o --diff y --despues.")

PLANTILLAS = {".html", ".htm", ".jinja", ".jinja2", ".j2", ".djhtml", ".txt", ".xml"}
CODIGO = {".py", ".js", ".ts", ".vue"}
FUERA = {".git", "node_modules", "venv", ".venv", "__pycache__", "site-packages"}


# ---------------------------------------------------------------- las líneas añadidas


def leer_diff(texto):
    """[(fichero, nº de línea en el después, texto)] de las líneas añadidas de un diff unificado."""
    out, fichero, n = [], None, 0
    for l in texto.splitlines():
        if l.startswith("+++ "):
            f = l[4:].strip()
            fichero = None if f == "/dev/null" else re.sub(r"^b/", "", f)
            continue
        if l.startswith("--- ") or l.startswith("diff ") or l.startswith("index "):
            continue
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", l)
        if m:
            n = int(m.group(1))
            continue
        if fichero is None:
            continue
        if l.startswith("+"):
            out.append((fichero, n, l[1:]))
            n += 1
        elif l.startswith("-"):
            pass
        else:
            n += 1
    return out


def interesa(ruta):
    p = Path(ruta)
    return (p.suffix.lower() in PLANTILLAS | CODIGO) and not (FUERA & set(p.parts))


antes_de = {}       # fichero -> texto del antes (para «ya estaba»)
if repo:
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "diff", "--unified=0", "--no-color", base, "--"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        _salir(2, f"git diff falló: {r.stderr.strip()}")
    anadidas = [x for x in leer_diff(r.stdout) if interesa(x[0])]
    for f in {x[0] for x in anadidas}:
        s = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "show", f"{base}:{f}"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        antes_de[f] = s.stdout if s.returncode == 0 else ""
    origen = f"git diff {base} en {repo}"
elif diff_f:
    anadidas = [x for x in leer_diff(Path(diff_f).read_text(encoding="utf-8", errors="replace")) if interesa(x[0])]
    origen = f"el parche {diff_f}"
else:
    a, d = Path(antes_d), Path(despues_d)
    anadidas = []
    for f in sorted(d.rglob("*")):
        if not f.is_file() or not interesa(f.relative_to(d).as_posix()):
            continue
        rel = f.relative_to(d).as_posix()
        g = a / rel
        nuevo = f.read_bytes()
        viejo = g.read_bytes() if g.exists() else b""
        if nuevo == viejo:
            continue
        tv = viejo.decode("utf-8", "replace").splitlines()
        tn = nuevo.decode("utf-8", "replace").splitlines()
        antes_de[rel] = "\n".join(tv)
        diff = "\n".join(difflib.unified_diff(tv, tn, f"a/{rel}", f"b/{rel}", n=0, lineterm=""))
        anadidas += leer_diff(diff)
    origen = f"diff de {antes_d} a {despues_d}"

# ---------------------------------------------------------------- cadenas de las líneas añadidas

BLANCO = re.compile(r"\s+")
CADENA = r"""(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')"""
LLAMADAS = re.compile(rf"(?<![\w.])(?:_|gettext|gettext_lazy|lazy_gettext|_l|ugettext|ugettext_lazy)\s*\(\s*{CADENA}")
PGETTEXT = re.compile(rf"\bpgettext(?:_lazy)?\s*\(\s*{CADENA}\s*,\s*{CADENA}")
NGETTEXT = re.compile(rf"\bn(?:gettext|gettext_lazy|_)\s*\(\s*{CADENA}\s*,\s*{CADENA}")
DJ_TRANS = re.compile(rf"{{%\s*(?:trans|translate)\s+{CADENA}")
BLOQUE = re.compile(r"{%-?\s*(trans|blocktrans|blocktranslate)\b([^%]*)-?%}(.*?){%-?\s*(?:endtrans|endblocktrans|endblocktranslate)\s*-?%}",
                    re.S)
ATRIB = re.compile(r"""\b(aria-label|title|placeholder|alt|aria-description|aria-roledescription)\s*=\s*(?:"([^"]*)"|'([^']*)')""",
                   re.I)
EXPR = re.compile(r"{{(.*?)}}", re.S)
TEXTO = re.compile(r">([^<>]*)<")


def grupo(m, *idx):
    return next((m.group(i) for i in idx if m.group(i) is not None), "")


def de_bloque(cuerpo, opciones, etiqueta):
    """msgid de un {% trans %}…{% endtrans %}: {{ x }} → %(x)s; con {% pluralize %}, el singular."""
    singular = re.split(r"{%-?\s*(?:pluralize|plural)\b[^%]*%}", cuerpo)[0]
    msg = re.sub(r"{{\s*([\w.]+)\s*}}", lambda m: f"%({m.group(1).split('.')[-1]})s", singular)
    return msg


def lengua(t):
    """¿Parece lengua natural? Al menos una palabra de 2 letras y nada que huela a código."""
    t = t.strip()
    if not t or not re.search(r"[A-Za-zÀ-ÿ]{2,}", t):
        return False
    if re.search(r"[{}$=;]|^\W+$|^[\w.-]+\.(?:png|svg|jpg|css|js)$|^#|^https?:", t):
        return False
    return True


def cadenas_de(lineas_fichero):
    """De las líneas añadidas de un fichero, [(n, cadena, tipo)]. Junta líneas seguidas para los bloques partidos."""
    out = []
    for n, l in lineas_fichero:
        marcadas_aqui = []
        for m in BLOQUE.finditer(l):
            marcadas_aqui.append((m.span(), de_bloque(m.group(3), m.group(2), m.group(1)), "trimmed" in m.group(2)))
        for m in LLAMADAS.finditer(l):
            marcadas_aqui.append((m.span(), grupo(m, 1, 2), False))
        for m in PGETTEXT.finditer(l):
            marcadas_aqui.append((m.span(), grupo(m, 3, 4), False))
        for m in NGETTEXT.finditer(l):
            marcadas_aqui.append((m.span(), grupo(m, 1, 2), False))
        for m in DJ_TRANS.finditer(l):
            marcadas_aqui.append((m.span(), grupo(m, 1, 2), False))
        for _, s, trimmed in marcadas_aqui:
            if s.strip():
                out.append((n, BLANCO.sub(" ", s).strip() if trimmed else s, "marcada"))
        # literales: sin lo que ya está marcado
        resto = l
        for (i, j), _, _ in sorted(marcadas_aqui, reverse=True):
            resto = resto[:i] + " " * (j - i) + resto[j:]
        for m in ATRIB.finditer(resto):
            v = grupo(m, 2, 3)
            if re.search(r"{%-?\s*(?:trans|translate|blocktrans)|\b_\(|gettext", v):
                continue
            # «Abrir la portada de {{ medio.nombre }}»: lo fijo es texto sin traducir aunque lleve una variable
            if lengua(re.sub(r"{{.*?}}|{%.*?%}", " ", v)):
                out.append((n, v.strip(), f"literal ({m.group(1)})"))
        for m in EXPR.finditer(resto):
            for c in re.finditer(CADENA, m.group(1)):
                v = grupo(c, 1, 2)
                previo = m.group(1)[:c.start()]
                # argumentos que no son texto para leer: clases, ids, nombres, rutas
                if re.search(r"\b(?:class_?|classes|id|name|type|href|src|action|method|role|style|for_?)\s*=\s*$", previo):
                    continue
                if re.fullmatch(r"[a-z0-9_\-: ]+", v.strip()) and re.search(r"[-_:]", v):
                    continue
                if " " in v.strip() and lengua(v):
                    out.append((n, v.strip(), "literal (en {{ }})"))
        sin_expr = re.sub(r"{{.*?}}|{%.*?%}|{#.*?#}", " ", resto)
        for m in TEXTO.finditer(sin_expr):
            v = m.group(1)
            if lengua(v) and len(v.strip()) > 1 and not re.search(r"[(){}\[\];]|=>|&&", v):
                out.append((n, v.strip(), "literal (texto)"))
    return out


por_fichero = {}
for f, n, l in anadidas:
    por_fichero.setdefault(f, []).append((n, l))
encontradas = []
for f, ls in por_fichero.items():
    # un {% trans %} partido en varias líneas seguidas: se junta
    juntas, actual = [], None
    for n, l in ls:
        if actual and n == actual[1] + 1 and re.search(r"{%-?\s*(?:trans|blocktrans|blocktranslate)\b(?![^%]*%}.*{%-?\s*end)", actual[2]):
            actual = (actual[0], n, actual[2] + "\n" + l)
        else:
            if actual:
                juntas.append((actual[0], actual[2]))
            actual = (n, n, l)
    if actual:
        juntas.append((actual[0], actual[2]))
    for n, s, tipo in cadenas_de(juntas):
        encontradas.append({"fichero": f, "linea": n, "cadena": s, "tipo": tipo})

# ---------------------------------------------------------------- catálogos


def leer_po(ruta):
    """{msgid: (traducida, fuzzy)} de un .po."""
    out, actual, campo, fuzzy = {}, {}, None, False

    def cerrar():
        if "msgid" in actual and actual["msgid"]:
            trad = any(v for k, v in actual.items() if k.startswith("msgstr"))
            out[actual["msgid"]] = (trad, fuzzy)

    for l in Path(ruta).read_text(encoding="utf-8", errors="replace").splitlines() + [""]:
        l = l.strip()
        if not l:
            cerrar()
            actual, campo, fuzzy = {}, None, False
            continue
        if l.startswith("#,") and "fuzzy" in l:
            fuzzy = True
            continue
        if l.startswith("#"):
            continue
        m = re.match(r'^(msgid|msgid_plural|msgstr(?:\[\d+\])?|msgctxt)\s+"(.*)"$', l)
        if m:
            if m.group(1) == "msgid" and "msgid" in actual:
                cerrar()
                actual, fuzzy = {}, False
            campo = m.group(1)
            actual[campo] = m.group(2)
        elif l.startswith('"') and campo:
            actual[campo] += l[1:-1]
    return {des_escapar(k): v for k, v in out.items()}


def des_escapar(t):
    return re.sub(r'\\(["\\nt])', lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), t)


def idioma_de(ruta):
    p = Path(ruta)
    return p.parent.parent.name if p.parent.name == "LC_MESSAGES" else p.stem


busca = Path(catalogos_d) if catalogos_d else raiz
pos = [p for p in busca.rglob("*.po") if not (FUERA & set(p.parts))] if busca.exists() else []
mos = [p for p in busca.rglob("*.mo") if not (FUERA & set(p.parts))] if busca.exists() else []
cat_po = {}
for p in pos:
    cat_po.setdefault(idioma_de(p), {}).update(leer_po(p))
cat_mo = {}
for p in mos:
    try:
        with open(p, "rb") as fh:
            t = gettext.GNUTranslations(fh)
        cat_mo.setdefault(idioma_de(p), set()).update(k if isinstance(k, str) else k[0] for k, v in t._catalog.items() if v)
    except Exception as e:  # noqa: BLE001
        print(f"aviso: no puedo leer {p}: {type(e).__name__}")
idiomas = sorted(set(cat_po) | set(cat_mo))


def variantes(s):
    return {s, BLANCO.sub(" ", s).strip(), s.strip()}


for e in encontradas:
    vs = variantes(e["cadena"])
    e["po_traducida"] = sum(1 for lang, c in cat_po.items() if any(v in c and c[v][0] and not c[v][1] for v in vs))
    e["po_esta"] = sum(1 for lang, c in cat_po.items() if any(v in c for v in vs))
    e["mo"] = sum(1 for lang, c in cat_mo.items() if any(v in c for v in vs))
    previo = antes_de.get(e["fichero"], "")
    e["ya_estaba"] = any(v and v in previo for v in vs) if previo else None
    n_po, n_mo = len(cat_po), len(cat_mo)
    if not idiomas:
        e["estado"] = "sin catálogos"
    elif e["tipo"] != "marcada":
        e["estado"] = "SIN TRADUCIR"
    else:
        # lo que se sirve es el .mo; si no hay .mo, el .po
        hechas, total = (e["mo"], n_mo) if n_mo else (e["po_traducida"], n_po)
        e["estado"] = "SIN TRADUCIR" if hechas == 0 else "PARCIAL" if hechas < total else "traducida"

# ---------------------------------------------------------------- salida

# una fila por cadena distinta (con todos sus sitios)
filas = {}
for e in encontradas:
    k = (e["cadena"], e["tipo"])
    if k not in filas:
        filas[k] = dict(e, sitios=[])
    filas[k]["sitios"].append(f"{e['fichero']}:{e['linea']}")
marcadas = [f for f in filas.values() if f["tipo"] == "marcada"]
literales = [f for f in filas.values() if f["tipo"] != "marcada"]
sin = [f for f in filas.values() if f["estado"] == "SIN TRADUCIR"]
parciales = [f for f in filas.values() if f["estado"] == "PARCIAL"]
print(f"líneas añadidas en plantillas y código: {len(anadidas)} ({origen})")
print(f"catálogos: {len(pos)} .po y {len(mos)} .mo, {len(idiomas)} idiomas"
      + (f" ({', '.join(idiomas[:8])}{' …' if len(idiomas) > 8 else ''})" if idiomas else
         " · NO HAY CATÁLOGOS: el proyecto no traduce, o pásalos con --catalogos; nada se puede dar por traducido"))
print(f"cadenas en las líneas añadidas: {len(filas)} distintas: {len(marcadas)} marcadas para traducir y "
      f"{len(literales)} literales sin marcar")
print(f"SIN TRADUCIR en ningún idioma: {len(sin)} = {sum(1 for f in sin if f['tipo'] == 'marcada')} marcadas que no "
      f"están en ningún catálogo + {sum(1 for f in sin if f['tipo'] != 'marcada')} literales que no pasan por la traducción")
print(f"PARCIALES (traducidas en unos idiomas y no en otros): {len(parciales)}"
      + (f", de ellas {sum(1 for f in parciales if f['ya_estaba'])} con un msgid que ya se usaba antes del cambio (la "
         f"cobertura es la del proyecto, no del cambio)" if parciales else ""))
orden = {"SIN TRADUCIR": 0, "PARCIAL": 1, "sin catálogos": 2, "traducida": 3}
for f in sorted(filas.values(), key=lambda f: (orden[f["estado"]], f["tipo"] != "marcada", f["cadena"])):
    if f["estado"] == "traducida" and not todas:
        continue
    ya = {True: " · ya estaba en el antes", False: " · nueva", None: ""}[f["ya_estaba"]]
    cat = (f"en .mo {f['mo']}/{n_mo} · en .po {f['po_traducida']}/{n_po} (msgid en {f['po_esta']})"
           if f["tipo"] == "marcada" else "no pasa por la traducción")
    print(f"  {f['estado']:12s} «{f['cadena'][:90]}» [{f['tipo']}] {cat}{ya}")
    print(f"               {', '.join(f['sitios'][:4])}{' …' if len(f['sitios']) > 4 else ''}")
if not todas:
    print(f"(traducidas en todos los idiomas: {sum(1 for f in filas.values() if f['estado'] == 'traducida')}; "
          f"--todas para verlas)")
if salida:
    Path(salida).write_text(json.dumps({"origen": origen, "idiomas": idiomas, "po": [str(p) for p in pos],
                                        "mo": [str(p) for p in mos], "cadenas": list(filas.values()),
                                        "sin_traducir": len(sin), "parciales": len(parciales)},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
sys.exit(1 if sin else 0)
