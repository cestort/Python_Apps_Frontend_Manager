"""Las búsquedas en el código del paso 4, siempre iguales, para que dos revisiones den las mismas cifras.

Uso:
  codigo.py --raiz <carpeta del frontend> [--plantillas "**/*.{html,vue}"] [--css "**/*.{css,scss}"] [--js "**/*.js"]
            [--excluir "vendor,node_modules,*.min.*"] [--idioma es|en|…] [--salida codigo.json]
  codigo.py --help

Los patrones entienden llaves ({css,scss}) y varios separados por «;». Por defecto:
  --plantillas "**/*.{html,htm,jinja,jinja2,j2,njk,vue,svelte}"
  --css        "**/*.{css,scss,sass,less}"
  --js         "**/*.{js,mjs,cjs,ts,jsx,tsx}"
Cada fichero se lee una sola vez, aunque case con dos patrones (un .vue en --js y en --plantillas no cuenta doble).
Un patrón que no encuentra nada se avisa.

Lee en UTF-8 (sin grep: en Git Bash las clases de caracteres con acentos dan coincidencias falsas) y cuenta, con
fichero y línea:
  C11  estados de foco y demás: :hover, :focus-visible, :active, :disabled; outline:none sin sustituto cerca. Solo en
       CSS: las hojas, los bloques <style> y los atributos style="…" de las plantillas. Un atributo de Alpine o Vue
       (`:disabled="…"`, `:class`) no es una pseudoclase y no cuenta.
  R3   transiciones y animaciones de más de 300 ms; bloques prefers-reduced-motion
  N1   familias de iconos (Bootstrap Icons, Font Awesome, Lucide, Material, Feather, Heroicons) y emoji o glifos
       usados como icono
  B8   confirm()/alert()/prompt() nativos; los textos de confirm() que preguntan «¿Cancelar…?» (se contestan con
       «Aceptar/Cancelar»: ambiguos)
  R8   errores que se callan: catch vacío, catch cuyo cuerpo es solo un comentario, o que solo escribe en la
       consola (también .catch(() => {}) de las promesas). Se buscan en el texto entero, no línea a línea: un catch
       vacío repartido en varias líneas también cuenta
  R9   x-show (Alpine) o v-show (Vue) sobre un elemento con una clase de visualización con !important (d-none,
       d-xl-inline… de Bootstrap; !block de Tailwind; las del propio CSS): el display:none en línea pierde y el
       elemento se ve cuando debería ocultarse (la insignia «0»). x-show.important no cuenta.
  B10  onclick en elementos que no son controles (div, span, li, tr, td, img) sin role ni tabindex
  T1/E2/E6  font-size, padding/margin/gap y border-radius con valor escrito a mano frente a variable
  idioma    textos de la interfaz en otro idioma que el de la interfaz: en las plantillas (palabras frecuentes de
       botones y avisos entre etiquetas) y en el JavaScript (cadenas enteras y lo que se asigna a textContent,
       innerText, innerHTML, title o placeholder). El idioma sale de --idioma o, si no, del lang de <html> más
       frecuente en las plantillas; si no se sabe, no se comprueba y se dice. Hoy entiende es y en.
No cuenta lo que está dentro de comentarios: <!-- -->, {# #} y {% comment %} en las plantillas, /* */ en el CSS
(hojas y <style>; también // en SCSS y Less), y // y /* */ en el JavaScript (ficheros y <script>), respetando cadenas y
expresiones regulares. Los comentarios se sustituyen por espacios, así que fichero y línea siguen siendo los del
original. Imprime un resumen y, con --salida, todos los casos.
Códigos de salida: 0; 3 si el idioma no se pudo comprobar; 2 uso incorrecto. Da recuentos, no veredictos: nunca
sale con 1.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from fnmatch import fnmatch
from pathlib import Path

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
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
if not args or "-h" in args or "--help" in args:
    print(__doc__)
    sys.exit(0 if args else 2)


def opcion(nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        return args[i + 1]
    return defecto


raiz = opcion("--raiz")
if not raiz:
    _salir(2, __doc__)
raiz = Path(raiz)
if not raiz.is_dir():
    _salir(2, f"--raiz {raiz}: no es una carpeta")
excluir = [x.strip() for x in opcion("--excluir", "vendor,node_modules,*.min.*,staticfiles,bootstrap*,bootstrap-icons*").split(",")]
salida = opcion("--salida")
idioma_opcion = opcion("--idioma")
avisos = []

PLANTILLA_EXT = {".html", ".htm", ".jinja", ".jinja2", ".j2", ".njk", ".vue", ".svelte"}
CSS_EXT = {".css", ".scss", ".sass", ".less"}
JS_EXT = {".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx"}


def expandir(patron):
    """Llaves de shell: «**/*.{css,scss}» → «**/*.css», «**/*.scss» (anidadas también). «;» separa patrones."""
    salida_ = []
    for p in patron.split(";"):
        p = p.strip()
        m = re.search(r"\{([^{}]*)\}", p)
        if not m:
            if p:
                salida_.append(p)
            continue
        for alt in m.group(1).split(","):
            salida_.extend(expandir(p[:m.start()] + alt + p[m.end():]))
    return salida_


def ficheros(patron, opcion_dada):
    """Los ficheros de un patrón. Avisa si no encuentra ninguno: el patrón entero si es el de por defecto (casi ningún
    proyecto tiene todas las extensiones), y cada alternativa si lo dio la persona."""
    vistos = {}
    for p in expandir(patron):
        n = 0
        for f in sorted(raiz.glob(p)):
            rel = f.relative_to(raiz).as_posix()
            if f.is_file() and not any(fnmatch(x_, x) for x_ in rel.split("/") for x in excluir):
                vistos.setdefault(f, rel)
                n += 1
        if not n and opcion_dada:
            avisos.append(f"el patrón «{p}» no encuentra ningún fichero (fuera los excluidos: {', '.join(excluir)})")
    if not vistos and not opcion_dada:
        avisos.append(f"«{patron}» no encuentra ningún fichero (fuera los excluidos: {', '.join(excluir)})")
    return vistos


# cada fichero, una sola vez, en una sola clase: plantilla (incluye .vue) > hoja > JS. La extensión manda; si no es
# ninguna conocida, la del patrón por el que entró.
clase_de = {}
for clase, nombre_op, defecto in (("plantilla", "--plantillas", "**/*.{html,htm,jinja,jinja2,j2,njk,vue,svelte}"),
                                  ("css", "--css", "**/*.{css,scss,sass,less}"),
                                  ("js", "--js", "**/*.{js,mjs,cjs,ts,jsx,tsx}")):
    for f, rel in ficheros(opcion(nombre_op, defecto), nombre_op in args).items():
        suf = f.suffix.lower()
        propia = "plantilla" if suf in PLANTILLA_EXT else "css" if suf in CSS_EXT else "js" if suf in JS_EXT else clase
        clase_de.setdefault(f, (propia, rel))


def _blanco(trozo):
    """El trozo en espacios, conservando los saltos de línea: las líneas siguen siendo las del original."""
    return "".join(c if c == "\n" else " " for c in trozo)


def sin_comentarios_css(t, doble_barra=False):
    t = re.sub(r"/\*.*?\*/", lambda m: _blanco(m.group()), t, flags=re.S)
    if doble_barra:   # SCSS, Sass y Less: // hasta el final de la línea (no el de una URL: http://)
        t = re.sub(r"(?<![:\"'\w])//[^\n]*", lambda m: _blanco(m.group()), t)
    return t


# tras estos caracteres (o palabras), una barra abre una expresión regular y no es una división
_ANTES_DE_REGEX = set("(,=:[!&|?{};+-*%<>~^")
_PALABRAS_REGEX = ("return", "typeof", "case", "do", "else", "in", "of", "new", "delete", "void", "throw", "yield", "await")


def sin_comentarios_js(t):
    """Quita // y /* */ del JavaScript sin tocar cadenas, plantillas `...` ni expresiones regulares."""
    out, i, n = list(t), 0, len(t)
    ultimo = ""      # último carácter significativo fuera de comentarios
    while i < n:
        c = t[i]
        if c in "'\"":
            j = i + 1
            while j < n and t[j] != c and t[j] != "\n":
                j += 2 if t[j] == "\\" else 1
            i, ultimo = j + 1, c
        elif c == "`":
            j = i + 1
            while j < n and t[j] != "`":
                j += 2 if t[j] == "\\" else 1
            i, ultimo = j + 1, c
        elif t.startswith("//", i):
            j = t.find("\n", i)
            j = n if j < 0 else j
            out[i:j] = _blanco(t[i:j])
            i = j
        elif t.startswith("/*", i):
            j = t.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out[i:j] = _blanco(t[i:j])
            i = j
        elif c == "/":
            previa = re.search(r"(\w+)\s*$", t[max(0, i - 12):i])
            if not ultimo or ultimo in _ANTES_DE_REGEX or (previa and previa.group(1) in _PALABRAS_REGEX):
                j, clase = i + 1, False
                while j < n and t[j] != "\n" and (clase or t[j] != "/"):
                    if t[j] == "\\":
                        j += 1
                    elif t[j] == "[":
                        clase = True
                    elif t[j] == "]":
                        clase = False
                    j += 1
                i = j + 1
            else:
                i += 1
            ultimo = "/"
        else:
            if not c.isspace():
                ultimo = c
            i += 1
    return "".join(out)


RX_STYLE = re.compile(r"(<style\b[^>]*>)(.*?)(</style>)", re.S | re.I)
RX_SCRIPT = re.compile(r"(<script\b[^>]*>)(.*?)(</script>)", re.S | re.I)
# style="…" de verdad, no :style / x-bind:style / v-bind:style (enlaces de Alpine o Vue con un objeto JS)
RX_ESTILO_JS = re.compile(r"\.style\.(?:[a-zA-Z]+|cssText)\s*=\s*(?:\"[^\"\n]*\"|'[^'\n]*'|`[^`]*`)")
RX_ATR_STYLE = re.compile(r"(?<![:\w-])style\s*=\s*(\"[^\"]*\"|'[^']*')", re.I)


def sin_comentarios_html(t):
    """Comentarios de la plantilla (HTML, Django/Jinja) y, dentro de <style> y <script>, los de CSS y JavaScript."""
    for rx in (r"<!--.*?-->", r"\{#.*?#\}", r"\{%-?\s*comment\s*-?%\}.*?\{%-?\s*endcomment\s*-?%\}"):
        t = re.sub(rx, lambda m: _blanco(m.group()), t, flags=re.S)
    t = RX_STYLE.sub(lambda m: m.group(1) + sin_comentarios_css(m.group(2), "scss" in m.group(1) or "less" in m.group(1)) + m.group(3), t)
    t = RX_SCRIPT.sub(lambda m: m.group(1) + sin_comentarios_js(m.group(2)) + m.group(3), t)
    return t


def solo_css_de_plantilla(t):
    """De una plantilla, solo lo que es CSS (bloques <style> y atributos style="…"), el resto en blanco. Así un
    `:disabled="…"` de Alpine no pasa por pseudoclase."""
    keep = [False] * len(t)
    for m in RX_STYLE.finditer(t):
        for i in range(m.start(2), m.end(2)):
            keep[i] = True
    for m in RX_ATR_STYLE.finditer(t):
        for i in range(m.start(1) + 1, m.end(1) - 1):
            keep[i] = True
    # el estilo que pone el JS de la plantilla (el.style.transition = '…', el.style.cssText = '…') también es CSS
    for m in RX_ESTILO_JS.finditer(t):
        for i in range(m.start(), m.end()):
            keep[i] = True
    return "".join(c if (k or c == "\n") else " " for c, k in zip(t, keep))


def texto_sin_comentarios(f):
    """(original, sin comentarios): mismos caracteres y líneas, con los comentarios en blanco."""
    t = f.read_text(encoding="utf-8", errors="replace")
    suf = f.suffix.lower()
    if suf in CSS_EXT:
        return t, sin_comentarios_css(t, suf != ".css")
    if suf in JS_EXT:
        return t, sin_comentarios_js(t)
    return t, sin_comentarios_html(t)


casos = defaultdict(list)
cuenta = Counter()


def anota(clave, rel, n, linea):
    cuenta[clave] += 1
    if len(casos[clave]) < 400:
        casos[clave].append(f"{rel}:{n}: {linea.strip()[:140]}")


EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿←-⇿✀-➿■-◿]")
ICONOS = {
    "Bootstrap Icons": re.compile(r"\bbi bi-|\bbi-[a-z]"),
    "Font Awesome": re.compile(r"\bfa[srlbd]? fa-|\bfa-solid\b|\bfa-regular\b"),
    "Lucide": re.compile(r"data-lucide=|lucide\."),
    "Material": re.compile(r"material-icons|material-symbols"),
    "Feather": re.compile(r"data-feather="),
    "Heroicons": re.compile(r"heroicon"),
}
# R8: el grupo 1 es el cuerpo del catch, para mirar en el original si era solo un comentario
_PARAM = r"(?:\(\s*[\w${}\[\],\s]*\)|[\w$]+|function\s*[\w$]*\s*\([^)]*\))"
_CONSOLA = r"console\.(?:log|error|warn|info|debug)\((?:[^()]|\([^()]*\))*\)"
# (?<!\.) para que el .catch( de una promesa lo cuente solo su propia expresión
RX_CATCH_VACIO = re.compile(r"(?<!\.)\bcatch\s*(?:\([^)]*\))?\s*\{(\s*)\}")
RX_PROMESA_VACIA = re.compile(r"\.catch\(\s*" + _PARAM + r"\s*(?:=>)?\s*\{(\s*)\}\s*\)")
RX_CATCH_CONSOLA = re.compile(r"(?<!\.)\bcatch\s*(?:\([^)]*\))?\s*\{\s*" + _CONSOLA + r"\s*;?\s*\}")
RX_PROMESA_CONSOLA = re.compile(r"\.catch\(\s*" + _PARAM + r"\s*(?:=>)?\s*(?:\{\s*" + _CONSOLA + r"\s*;?\s*\}|" + _CONSOLA + r")\s*\)")

# --- idioma: palabras de interfaz que delatan otro idioma. Sin las que se escriben igual en los dos («No», «Error»,
# «Total», «Normal»…): daban falsos en una interfaz española.
PALABRAS = {
    "en": r"Save|Cancel|Delete|Remove|Submit|Search|Loading|Close|Edit|Back|Next|Previous|Warning|Success|Yes|Settings|"
          r"Logout|Log out|Login|Log in|Sign in|Sign out|Sign up|Continue|Confirm|Update|Upload|Download|Show more|"
          r"Are you sure\?|Something went wrong|No results|Required",
    "es": r"Guardar|Cancelar|Borrar|Eliminar|Enviar|Buscar|Cargando|Cerrar|Editar|Volver|Siguiente|Anterior|Aviso|"
          r"Éxito|Sí|Ajustes|Configuración|Salir|Entrar|Iniciar sesión|Cerrar sesión|Registrarse|Continuar|Confirmar|"
          r"Actualizar|Subir|Descargar|Ver más|¿Estás seguro\?|Algo ha ido mal|Sin resultados|Obligatorio",
}
NOMBRE_IDIOMA = {"en": "inglés", "es": "español"}


def _rx_idioma(ajeno):
    w = PALABRAS[ajeno]
    marcado = re.compile(r">\s*(" + w + r")(?:\s*(?:\.\.\.|…))?\s*<")
    cadena_js = re.compile(r"""(["'`])\s*(""" + w + r""")(?:\s*(?:\.\.\.|…|!))?\s*\1""")
    asignado_js = re.compile(r"""\.(?:textContent|innerText|innerHTML|title|placeholder|value)\s*=\s*(["'`])[^"'`]*?\b(""" + w + r""")\b""")
    return marcado, cadena_js, asignado_js


def idioma_de_interfaz():
    if idioma_opcion:
        return idioma_opcion.split("-")[0].lower(), "--idioma"
    langs = Counter()
    for f, (clase, rel) in clase_de.items():
        if clase == "plantilla":
            for m in re.finditer(r"<html[^>]*\blang=[\"']?([A-Za-z]{2,3})", f.read_text(encoding="utf-8", errors="replace"), re.I):
                langs[m.group(1).lower()] += 1
    if langs:
        return langs.most_common(1)[0][0], "lang de <html> en las plantillas (" + ", ".join(f"{k} {v}" for k, v in langs.most_common()) + ")"
    return None, "no se sabe: ni --idioma ni lang en <html>"


idioma, idioma_origen = idioma_de_interfaz()
ajeno = {"es": "en", "en": "es"}.get(idioma or "")
if not ajeno:
    avisos.append(f"idioma: sin comprobar ({idioma_origen if not idioma else 'no sé qué buscar en una interfaz «' + idioma + '»'}); "
                  f"da --idioma es o --idioma en")
RX_IDIOMA = _rx_idioma(ajeno) if ajeno else None
CLAVE_IDIOMA = f"idioma: texto en {NOMBRE_IDIOMA.get(ajeno, '?')}"

# --- R9: clases de visualización con !important
RX_BS_DISPLAY = re.compile(r"^d-(?:(?:sm|md|lg|xl|xxl)-)?(?:none|inline|inline-block|block|grid|inline-grid|table|table-row|table-cell|flex|inline-flex|contents)$")
RX_TW_IMPORTANT = re.compile(r"^(?:[\w-]+:)*(?:!(?:block|inline|inline-block|flex|inline-flex|grid|inline-grid|table|contents|hidden)|(?:block|inline|inline-block|flex|inline-flex|grid|inline-grid|table|contents|hidden)!)$")
RX_TAG = re.compile(r"<([a-zA-Z][\w:-]*)\b((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>", re.S)
RX_SHOW = re.compile(r"(?<![\w:-])(x-show|v-show)((?:\.[\w-]+)*)\s*=")
RX_CLASE = re.compile(r"(?<![\w:.-])class\s*=\s*(\"[^\"]*\"|'[^']*')")
importantes_proyecto = set()


def lineas_css(rel, texto):
    lineas = texto.splitlines()
    for n, l in enumerate(lineas, 1):
        for sel, clave in ((":focus-visible", "C11 :focus-visible"), (":hover", "C11 :hover"), (":active", "C11 :active"),
                           (":disabled", "C11 :disabled")):
            if sel in l:
                anota(clave, rel, n, l)
        if re.search(r"outline\s*:\s*(none|0)\b", l):
            cerca = " ".join(lineas[max(0, n - 4):n + 3])
            if not re.search(r"box-shadow|border-color|outline-offset|:focus-visible", cerca):
                anota("C11 outline:none sin sustituto cerca", rel, n, l)
        for m in re.finditer(r"(?:transition|animation)[^;{}]*?(\d+(?:\.\d+)?)(ms|s)\b", l):
            ms = float(m.group(1)) * (1000 if m.group(2) == "s" else 1)
            if ms > 300:
                anota("R3 duración > 300 ms", rel, n, l)
        if "prefers-reduced-motion" in l:
            anota("R3 bloque prefers-reduced-motion", rel, n, l)
        if re.search(r"font-size\s*:\s*[\d.]+(px|rem|em|pt)", l):
            anota("T1 font-size a mano", rel, n, l)
        elif re.search(r"font-size\s*:\s*var\(", l):
            anota("T1 font-size con variable", rel, n, l)
        if re.search(r"\b(padding|margin|gap)[a-z-]*\s*:\s*[\d.]+(px|rem)", l):
            anota("E2 espacio a mano", rel, n, l)
        elif re.search(r"\b(padding|margin|gap)[a-z-]*\s*:\s*var\(", l):
            anota("E2 espacio con variable", rel, n, l)
        if re.search(r"border-radius\s*:\s*[\d.]+(px|rem|%)", l):
            anota("E6 radio a mano", rel, n, l)
        elif re.search(r"border-radius\s*:\s*var\(", l):
            anota("E6 radio con variable", rel, n, l)
    # clases propias con display … !important (para R9)
    # (el selector se busca hacia atrás desde la llave: un «([^{}]+)\{» sobre un texto casi en blanco es cuadrático)
    for m in re.finditer(r"\{([^{}]*)\}", texto):
        if re.search(r"display\s*:[^;}]*!important", m.group(1)):
            desde = max(texto.rfind("}", 0, m.start()), texto.rfind("{", 0, m.start()), texto.rfind(";", 0, m.start())) + 1
            for sel in texto[desde:m.start()].split(","):
                s = sel.strip()
                if re.fullmatch(r"\.[\w-]+", s):
                    importantes_proyecto.add(s[1:])


# --- CSS: hojas, <style> y style="…" de las plantillas
n_clase = Counter()
for f, (clase, rel) in sorted(clase_de.items(), key=lambda x: x[1][1]):
    n_clase[clase] += 1
    if clase == "css":
        lineas_css(rel, texto_sin_comentarios(f)[1])
    elif clase == "plantilla":
        lineas_css(rel, solo_css_de_plantilla(texto_sin_comentarios(f)[1]))

# --- plantillas y JavaScript
familias = Counter()
for f, (clase, rel) in sorted(clase_de.items(), key=lambda x: x[1][1]):
    if clase == "css":
        continue
    original, texto = texto_sin_comentarios(f)
    lineas = texto.splitlines()
    # R8 en el texto entero (un catch vacío puede ocupar varias líneas); el original dice si el cuerpo era un comentario
    for rx in (RX_CATCH_VACIO, RX_PROMESA_VACIA):
        for m in rx.finditer(texto):
            cuerpo = original[m.start(1):m.end(1)]
            anota("R8 catch con solo un comentario" if cuerpo.strip() else "R8 catch vacío", rel,
                  texto.count("\n", 0, m.start()) + 1, " ".join(original[m.start():m.end()].split()))
    for rx in (RX_CATCH_CONSOLA, RX_PROMESA_CONSOLA):
        for m in rx.finditer(texto):
            anota("R8 catch que solo escribe en la consola", rel, texto.count("\n", 0, m.start()) + 1,
                  " ".join(original[m.start():m.end()].split()))
    for nombre, rx in ICONOS.items():
        if rx.search(texto):
            familias[nombre] += 1
    if clase == "plantilla":
        # R9: x-show / v-show sobre una clase de visualización con !important
        for m in RX_TAG.finditer(texto):
            attrs = m.group(2)
            ms = RX_SHOW.search(attrs)
            if not ms or ".important" in ms.group(2):
                continue
            mc = RX_CLASE.search(attrs)
            if not mc:
                continue
            malas = [c for c in mc.group(1)[1:-1].split()
                     if RX_BS_DISPLAY.match(c) or RX_TW_IMPORTANT.match(c) or c in importantes_proyecto]
            if malas:
                n = texto.count("\n", 0, m.start(2) + ms.start()) + 1
                anota("R9 x-show/v-show sobre clase display !important", rel, n,
                      f"{ms.group(1)} con {' '.join(malas)}: " + " ".join(original[m.start():m.end()].split())[:110])
    for n, l in enumerate(lineas, 1):
        if re.search(r"(?<![\w.])confirm\s*\(", l):
            anota("B8 confirm() nativo", rel, n, l)
            if re.search(r"""confirm\s*\(\s*[`'"]\s*¿?\s*Cancelar""", l, re.I):
                anota("B8 confirm() ambiguo «¿Cancelar…?»", rel, n, l)
        if re.search(r"(?<![\w.])alert\s*\(", l):
            anota("F2 alert() nativo", rel, n, l)
        if re.search(r"(?<![\w.])prompt\s*\(", l):
            anota("F2 prompt() nativo", rel, n, l)
        if re.search(r"<(div|span|li|tr|td|img|p)\b[^>]*\bonclick=", l, re.I) and not re.search(r"\b(role|tabindex)=", l):
            anota("B10 onclick en algo que no es un control", rel, n, l)
        if clase == "plantilla":
            if EMOJI.search(l) and not l.strip().startswith(("<!--", "{#")):
                anota("N1 emoji o glifo en plantilla", rel, n, l)
            if RX_IDIOMA and RX_IDIOMA[0].search(l):
                anota(CLAVE_IDIOMA, rel, n, l)
    # idioma en el JavaScript: ficheros JS y bloques <script> de las plantillas
    if RX_IDIOMA:
        if clase == "js":
            trozos = [(0, texto)]
        else:
            trozos = [(m.start(2), m.group(2)) for m in RX_SCRIPT.finditer(texto)]
        hechas = set()      # una línea cuenta una vez aunque case con las dos expresiones
        for desde, js in trozos:
            for rx in (RX_IDIOMA[1], RX_IDIOMA[2]):
                for m in rx.finditer(js):
                    n = texto.count("\n", 0, desde + m.start()) + 1
                    if n in hechas:
                        continue
                    hechas.add(n)
                    anota(CLAVE_IDIOMA + " en el JS", rel, n, lineas[n - 1] if n - 1 < len(lineas) else m.group())

resumen = {"raiz": str(raiz), "cuenta": dict(sorted(cuenta.items())), "familias_de_iconos": dict(familias),
           "ficheros": dict(n_clase), "idioma": {"interfaz": idioma, "origen": idioma_origen, "se_busca": ajeno},
           "clases_display_important_del_proyecto": sorted(importantes_proyecto), "avisos": avisos}
print(f"raíz: {raiz} · ficheros: " + ", ".join(f"{k} {v}" for k, v in n_clase.items())
      + f" · idioma de la interfaz: {idioma or '?'} ({idioma_origen})")
for clave, n in sorted(cuenta.items()):
    print(f"  {clave:48s} {n:5d}")
print("  familias de iconos (ficheros que las usan): " + (", ".join(f"{k} {v}" for k, v in familias.items()) or "ninguna"))
for a in avisos:
    print("aviso:", a)
if salida:
    Path(salida).write_text(json.dumps(dict(resumen, casos=casos), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"casos en {salida}")
if not ajeno:
    print("Código de salida 3: el idioma de la interfaz no se ha comprobado (da --idioma es o --idioma en).", flush=True)
    sys.exit(3)
