"""Qué se sirve de verdad: huella de una copia y comparación del HTML servido por dos árboles.

Uso:
  huella.py --adaptador a.py [--env K=V ...] --buscar "texto" [--estatico /ruta/de/un/fichero] [opciones] [patrón ...]
  huella.py --adaptador a.py --comparar --env-a "K=V;K=V" --env-b "K=V;K=V" [--salida dif.json] [opciones] [patrón ...]
  huella.py --releer <carpeta de --guardar> [--bases URL_A,URL_B] [--declarado diff.patch] [--salida dif.json] [opciones]

Opciones:
  --paralelo N           N navegadores a la vez (3 por defecto). En un proyecto Django, 201 páginas ×2 árboles bajan de 13 min
                         a menos de 2 con 6. En una máquina compartida, no pases de 3.
  --commit REF --repo R  sirve el commit REF del repositorio R (con `git archive` a una carpeta temporal: no escribe en
                         el .git). En --comparar es el lado A; en modo huella, el único. La raíz se pone sustituyendo
                         «{commit}» en --env-a/--env (p. ej. "MI_RAIZ={commit}/src;MI_BASE=http://127.0.0.1:8847") o, si no
                         aparece, se deduce del adaptador (RAIZ = Path(os.environ.get("X") or …) y su RAIZ por defecto
                         relativa a R). --conservar deja la carpeta extraída.
  --tmp CARPETA          dónde extraer el commit (por defecto, la carpeta temporal del sistema). Pon una tuya: la del
                         sistema la comparten otros procesos y puede llenarse.
  --ruido REGEX          un filtro de ruido más (se puede repetir): lo que case se cambia por RUIDO en los dos lados.
  --sin-filtro NOMBRE    quita un filtro de los de serie (host, puerto, csrf, token64, nonce, estaticos_v, tiempos) o uno
                         del adaptador («adaptador: <nombre>» o solo <nombre>).
  --guardar CARPETA      deja el HTML servido de cada página (<página>.a.html y <página>.b.html) y huella_meta.json, para
                         mirarlo a mano, para html_forma.py o para volver a clasificarlo con --releer.
  --lineas N             cuántas líneas distintas se guardan por página en --salida (200 por defecto; 0 = todas). En
                         pantalla salen 4 por página.
  --tope S               tope de tiempo global en segundos (1800 por defecto). Lo que quede sin pedir sale como «sin
                         medir» con su nombre, y no cuenta ni como igual ni como distinto.
  --tope-pagina S        tope por página en segundos (60 por defecto): la página que no contesta sale «sin medir».
  --declarado FICHERO    un diff declarado (git diff o format-patch; se puede repetir). Cada línea quitada (-) o añadida
                         (+) se convierte en un patrón y se resta de las líneas distintas. Una línea de A (o de B) solo
                         cuenta como declarada si:
                           1. casa con un «-» (o un «+») de una plantilla que ESA página usa: plantilla_de_pagina del
                              adaptador y su cierre por extends/include/import/from, en INVENTARIO["raices"] o en
                              --raices-plantillas DIR,DIR. Sin eso, lo que casa sale DUDOSO;
                           2. a esa línea del diff le queda cupo en la página: explica una línea (dos si sale dos veces
                              en el diff); si es una línea cambiada y su pareja sale N veces en el otro lado, o si la
                              línea de contexto DISTINTIVA más cercana del diff (con atributos o texto, no una etiqueta
                              suelta como «</li>») se pinta N veces en su lado (un bucle), hasta N. Lo que sobra sale
                              «[más veces que en el diff]»;
                           3. cada {{ }} y {% %} casa con un trozo sin «<» ni «>». Si solo casa dejando que una
                              etiqueta se trague HTML, la línea es DUDOSA;
                           4. en una línea cambiada, cada {{ expr }} que está en las dos versiones pinta un valor que
                              ya pintaba en el otro lado (value="{{ lang[0] }}": de «es» no puede pasar a «xx»). Si
                              no, DUDOSA;
                           5. sale en la ZONA de la página donde se pinta su plantilla: a menos de 30 líneas de un
                              tramo con al menos dos líneas distintivas distintas de esa plantilla (del diff o del
                              fichero de la plantilla, buscado en las raíces). Si no, o si la zona no se puede situar,
                              DUDOSA. Una línea de la barra copiada en el contenido sale así.
                         Las líneas genéricas (etiquetas sueltas «</a>», «});») no llevan zona: cuentan solo si el
                         mismo fichero explica otra línea de esa página, y su cupo puede salir de una etiqueta suelta.
                         La salida dice cuántas páginas cambian SOLO por lo declarado (sin resto ni dudosas), y enseña
                         el resto y las dudosas de las demás. «Solo por lo declarado» no prueba que el cambio sea
                         inocuo: prueba que cada línea tiene en el diff una línea que la explica, en su zona. Límites:
                         - un bloque de dos o más líneas de la misma plantilla copiado junto a otro sitio donde ya se
                           pinta esa plantilla puede pasar;
                         - CUPO SOBRANTE: si el diff tiene una línea más veces de las que esta página la pinta (está
                           en ramas {% if %} que esta página no pinta), sobra cupo, y esa misma línea añadida en su
                           zona no sale. Ejemplo real: envolver un enlace de la barra en un <span> con clases que lo
                           ocultan a ciertos anchos pasó como «solo por lo declarado»;
                         - las etiquetas sueltas no llevan zona;
                         - las plantillas que se pintan desde código (no por extends/include) no se siguen;
                         - lo que se envía lo comprueba envio.py, no la huella.
  --marcas FICHERO       JSON {"causa": ["trozo de línea", …]}: las líneas que contengan un trozo se atribuyen a esa causa
                         (para lo que el diff no explica bien: JS generado, líneas partidas por la plantilla).
  --releer CARPETA       no arranca nada: vuelve a comparar (y a clasificar) el HTML de una carpeta de --guardar. Las URL
                         base salen de huella_meta.json o de --bases (para los filtros host y puerto). Las cifras
                         dependen de eso: sin las bases, el host y el puerto no se quitan y una página que solo cambia
                         en ellos sale distinta (en una prueba: 124 sin --bases, 125 con ellas). Di siempre con
                         qué --bases se sacó una cifra.

Código de salida: 0 si nada cambia (con --declarado: si todo lo que cambia está declarado); 1 si alguna página cambia
(con --declarado: si le quedan líneas sin declarar o dudosas); 3 si hay páginas SIN MEDIR o sin respuesta (un tope,
o una página que no contesta): lo dicho vale solo para las medidas, y la salida dice cuántas son; manda sobre el 1;
2 uso incorrecto; 4 un servidor no arranca. En modo huella (--buscar): 0, o 3 con páginas sin medir o sin respuesta.
Una página de error (estado ≥400 que el adaptador no declara en ESTADOS_ESPERADOS, con nombre o patrón) no es la
pantalla pedida: en los dos lados, o en modo huella, sale como no medida (3); en un solo lado es un cambio, «error en A
(estado N)» o «error en B (estado N)» (1).

Sin patrones se piden TODAS las páginas del adaptador, y la salida lo dice («146 de 146»). Con patrones dice cuántas de
cuántas: «nada cambia fuera» solo vale si se miraron todas.

Modo huella: arranca el adaptador (con esas variables: otra raíz, otro puerto), pide cada página con su sesión y dice
en cuáles aparece el texto (por ejemplo, el <link> a una hoja que solo existe en la copia); con --estatico, el código
de respuesta de ese fichero (200 en la copia, 404 en el original). Así se sabe qué árbol contesta en el puerto, y no
solo lo que dice la configuración («origen servido»).

Modo comparar: arranca dos veces el mismo adaptador con variables distintas (dos árboles en dos puertos) y compara el
HTML que sirven, página a página. Cada página se pide a los dos servidores seguida (así un «hace 3 min» casi nunca
cambia por el reloj). Solo se baja el documento: hojas, scripts e imágenes se cortan. Antes de comparar se quita el
ruido conocido, filtro a filtro, y la salida dice cuántas líneas distintas (sin pareja en el otro lado) quitó cada
uno, en cuántas páginas y cuántas igualó:
  host         el host:puerto de los dos servidores
  puerto       el número de puerto suelto (aparecía como 8822 frente a 8821); los dos puertos, en los dos lados
  csrf         el token CSRF en formularios, <meta> y JS (csrfToken = "…", 'X-CSRFToken': '…', getCSRFToken() || '…')
  token64      cualquier cadena entre comillas de 64 letras y cifras (el token enmascarado de Django)
  nonce        nonce="…"
  estaticos_v  los ?v=… de los estáticos; los que cambian salen aparte (si el ?v= es un hash, el fichero cambió)
  tiempos      fechas relativas: «hace 4 horas, 6 minutos», «hace 3 min», «hace un momento», «5 minutes ago»
  adaptador: … los que declare el adaptador en RUIDO_HTML = {"nombre": r"regex"} (el ruido propio del proyecto:
               el ?d= de los estáticos de una aplicación Flask, la hora de seguimiento data-time="…"). Salen con su nombre en la tabla.
Si el HTML es idéntico, el cambio no puede verse en esa página: es una prueba más fuerte y más barata que capturar.
Las páginas que difieren salen con sus primeras líneas distintas.

REUTILIZAR_SERVIDOR=1 dentro de --env-a o --env-b vale (el adaptador lo lee al arrancar): ese lado usa el servidor que
ya escucha en su BASE. Entonces la raíz impresa es la de las variables, no la comprobada: confírmala con --buscar.

En Git Bash no hace falta MSYS_NO_PATHCONV=1: si --estatico o --buscar llegan convertidos en ruta de Windows
(«C:/Program Files/Git/static/…»), se devuelven a «/static/…» y se avisa. --estatico también vale sin la barra.
"""
import difflib
import fnmatch
import json
import re
import socket
import sys
import threading
import time
import urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arboles  # noqa: E402

arboles.consola_utf8()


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


sys.excepthook = _error_inesperado

args = sys.argv[1:]
if not args or {"-h", "--help"} & set(args) or ("--adaptador" not in args and "--releer" not in args):
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)


def opcion(nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        if i + 1 >= len(args):
            _salir(2, f"{nombre} necesita un valor")
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


def opciones(nombre):
    vals = []
    while nombre in args:
        vals.append(opcion(nombre))
    return vals


def bandera(nombre):
    global args
    si = nombre in args
    args = [a for a in args if a != nombre]
    return si


avisos = []
ruta = opcion("--adaptador")
ruta = Path(arboles.ruta_local(ruta)).resolve() if ruta else None
buscar = opcion("--buscar")
estatico = opcion("--estatico")
env_a, env_b = opcion("--env-a"), opcion("--env-b")
salida = arboles.ruta_local(opcion("--salida"))
paralelo = max(1, int(opcion("--paralelo", "3")))
commit, repo = opcion("--commit"), arboles.ruta_local(opcion("--repo"))
tmp = arboles.ruta_local(opcion("--tmp"))
ruidos = opciones("--ruido")
sin_filtro = set(opciones("--sin-filtro"))
conservar = bandera("--conservar")
guardar = arboles.ruta_local(opcion("--guardar"))
comparar = bandera("--comparar")
env_comun = opciones("--env")
n_lineas = int(opcion("--lineas", "200"))
tope = float(opcion("--tope", "1800"))
tope_pagina = float(opcion("--tope-pagina", "60"))
declarados = [arboles.ruta_local(x) for x in opciones("--declarado")]
marcas_f = [arboles.ruta_local(x) for x in opciones("--marcas")]
raices_plantillas = [arboles.ruta_local(x) for v in opciones("--raices-plantillas") for x in v.split(",") if x]
releer = arboles.ruta_local(opcion("--releer"))
bases_releer = opcion("--bases")
patrones = args
for nombre_op in ("estatico", "buscar"):
    v = globals()[nombre_op]
    nuevo, cambio = arboles.deshacer_msys(v)
    if cambio:
        avisos.append(f"--{nombre_op} llegó como «{v}» (Git Bash convierte lo que empieza por /): uso «{nuevo}»")
        globals()[nombre_op] = nuevo
if estatico and not estatico.startswith("/"):
    if re.match(r"^[A-Za-z]:[/\\]", estatico):
        _salir(2, f"--estatico debe ser una ruta de URL («/static/…») y llegó «{estatico}», que parece una ruta de "
                 f"Windows. Pásala sin la barra inicial («static/…») o con MSYS_NO_PATHCONV=1.")
    estatico = "/" + estatico
if commit and not repo:
    _salir(2, "--commit necesita --repo <ruta del repositorio>.")
if comparar and not (env_a and env_b):
    _salir(2, "--comparar necesita --env-a y --env-b (al menos una BASE distinta en cada uno).")
if releer and not Path(releer).is_dir():
    _salir(2, f"--releer: no existe la carpeta {releer}")
for a in avisos:
    print("aviso:", a, flush=True)


# ---------------------------------------------------------------- pedir las páginas

SIN_MEDIR = "<<sin medir"
cerrojo = threading.Lock()
hechas = [0]
inicio = time.time()
fin_global = inicio + tope


def pedir(m, ctx, nombre, url):
    """El HTML crudo de la respuesta, con la sesión de esa página. Solo baja el documento principal."""
    if not url:
        return "<<error: este lado no tiene la página (paginas() del adaptador)>>"
    if time.time() > fin_global:
        return f"{SIN_MEDIR}: tope global de {tope:.0f} s>>"
    page = ctx.new_page()
    page.set_default_timeout(tope_pagina * 1000)

    def solo_documento(r):
        try:
            principal = r.request.is_navigation_request() and r.request.frame.parent_frame is None
        except Exception:  # noqa: BLE001
            principal = False
        if principal:
            r.fallback()          # deja actuar a las rutas que haya puesto el adaptador
        else:
            r.abort()

    t0 = time.time()
    try:
        arboles.preparar(m, page, nombre, url)
        page.route("**/*", solo_documento)
        r = page.goto(url, wait_until="commit", timeout=tope_pagina * 1000)
        if not r:
            return "<<sin respuesta>>"
        final = urllib.parse.urlparse(r.url)
        texto = r.text()
        if time.time() - t0 > tope_pagina:
            return f"{SIN_MEDIR}: más de {tope_pagina:.0f} s en la página>>"
        return f"<<estado {r.status} {final.path}{'?' + final.query if final.query else ''}>>\n" + texto
    except Exception as e:  # noqa: BLE001
        primera = str(e).splitlines()[0][:120] if str(e) else ""
        if "Timeout" in type(e).__name__ or "Timeout" in primera:
            return f"{SIN_MEDIR}: tope por página ({tope_pagina:.0f} s): {primera}>>"
        return f"<<error {type(e).__name__}: {primera}>>"
    finally:
        try:
            page.close()
        except Exception:  # noqa: BLE001
            pass


ESTADO_HTML = re.compile(r"^<<estado (\d+) ")


def _estado_esperado(m, nombre):
    """El estado que el adaptador declara para la página en ESTADOS_ESPERADOS, o None. Copia de
    revisor-ux/herramientas/comun_navegador.py:estado_esperado (mismo criterio en todas las herramientas): las claves
    aceptan patrones de fnmatch («errores__*»); gana el nombre exacto y, si no, el patrón más largo."""
    ee = (getattr(m, "ESTADOS_ESPERADOS", None) or {}) if m else {}
    casan = [p for p in ee if p == nombre or fnmatch.fnmatchcase(nombre or "", p)]
    return ee[max(casan, key=lambda p: (p == nombre, len(p)))] if casan else None


def _pagina_de_error(h, m, nombre):
    """Si lo pedido es una página de error (estado ≥400 que el adaptador no declara en ESTADOS_ESPERADOS), su estado;
    si no, None. Una página de error no es la pantalla pedida: no se compara como si lo fuera (mismo criterio que
    comun_navegador.ir() del revisor)."""
    e = ESTADO_HTML.match(h or "")
    if not e:
        return None
    st = int(e.group(1))
    return st if st >= 400 and st != _estado_esperado(m, nombre) else None


def trabajador(lote, mods, total):
    """Un navegador por hilo (Playwright no se comparte entre hilos); cada página se pide a todos los lados seguida."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        ctxs = [nav.new_context() for _ in mods]
        for nombre, urls in lote:
            t0 = time.time()
            out[nombre] = [pedir(m, c, nombre, u) for m, c, u in zip(mods, ctxs, urls)]
            dt = time.time() - t0
            with cerrojo:
                hechas[0] += 1
                n = hechas[0]
                lento = dt > 10
                if n == 1 or n % 10 == 0 or n == total or lento:
                    print(f"  [{n}/{total}] {nombre} ({dt:.1f} s{', LENTA' if lento else ''}) · "
                          f"{time.time() - inicio:.0f} s en total", flush=True)
        nav.close()
    return out


def recorrer(mods):
    """{nombre: [html de cada lado]} para las páginas pedidas, y (pedidas, total del adaptador)."""
    total = len(mods[0].paginas([]))
    listas = [dict(m.paginas(patrones)) for m in mods]
    nombres = list(listas[0])
    lote = [(n, [l.get(n, "") for l in listas]) for n in nombres]
    partes = [lote[i::paralelo] for i in range(paralelo)]
    print(f"pidiendo {len(nombres)} páginas con {paralelo} navegadores (tope {tope:g} s, {tope_pagina:g} s por "
          f"página)…", flush=True)
    res = {}
    with ThreadPoolExecutor(paralelo) as ex:
        for parte in ex.map(lambda p: trabajador(p, mods, len(nombres)), [p for p in partes if p]):
            res.update(parte)
    return {n: res[n] for n in nombres}, total


def estado_estatico(m):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        p = nav.new_page()
        try:
            r = p.goto(m.BASE.rstrip("/") + estatico, timeout=tope_pagina * 1000)
            return r.status if r else None
        except Exception as e:  # noqa: BLE001
            return f"sin respuesta ({type(e).__name__})"
        finally:
            nav.close()


def escucha(base):
    u = urllib.parse.urlparse(base)
    try:
        with socket.create_connection((u.hostname or "127.0.0.1", u.port or 80), timeout=1):
            return True
    except OSError:
        return False


def _codigo_huella(datos):
    """3 si hay páginas sin medir o sin respuesta; si no, 1 si alguna cambia (con --declarado: si a alguna le quedan
    líneas sin declarar o dudosas); si no, 0."""
    if datos.get("sin_medir") or datos.get("con_error"):
        return 3
    d = datos.get("declarado")
    if d:
        return 1 if (d.get("con_lineas_sin_declarar") or d.get("con_lineas_dudosas")) else 0
    return 1 if datos.get("distintas") else 0


def _decir_codigo(codigo):
    if codigo == 3:
        print("código de salida 3: hay páginas SIN MEDIR o sin respuesta; lo dicho vale solo para las medidas", flush=True)
    elif codigo == 1:
        print("código de salida 1: hay páginas que cambian (con --declarado: con líneas sin declarar o dudosas)", flush=True)


def arrancar(m, lado):
    ya = escucha(m.BASE)
    _arrancar(m)
    if ya:
        print(f"{lado}: ya había un servidor en {m.BASE}"
              + (" y se reutiliza (REUTILIZAR_SERVIDOR=1): la raíz impresa es la de las variables, no la comprobada; "
                 "confírmala con --buscar o --estatico" if m._reutiliza else ""), flush=True)


def cobertura(pedidas, total, sin_medir=0):
    texto = f"{pedidas} de {total} páginas del adaptador"
    if sin_medir:
        texto += f" ({sin_medir} SIN MEDIR: ver abajo; lo que digas vale para {pedidas - sin_medir})"
    if patrones:
        texto += f" (patrones: {' '.join(patrones)})"
        if pedidas < total:
            texto += f": NO son todas; lo que digas vale para estas {pedidas}"
    return texto


# ---------------------------------------------------------------- ruido

UNI = (r"(?:segundos?|minutos?|min|horas?|h|d[ií]as?|semanas?|mes(?:es)?|años?|"
       r"seconds?|minutes?|mins?|hours?|days?|weeks?|months?|years?)")
NUM = r"(?:\d+|un|una|a|an)"
SEP = r"[\s ]+"
LISTA = rf"{NUM}{SEP}{UNI}(?:,?{SEP}(?:y{SEP})?{NUM}{SEP}{UNI})*"
TIEMPOS = [
    re.compile(rf"\b(?:hace|dentro{SEP}de){SEP}{LISTA}\b", re.I),
    re.compile(rf"\b{LISTA}{SEP}ago\b", re.I),
    re.compile(rf"\bhace{SEP}(?:un{SEP})?(?:momento|instante)\b", re.I),
]
CSRF = [
    re.compile(r'(name=["\']csrfmiddlewaretoken["\']\s+value=["\'])[^"\']+', re.I),
    re.compile(r'(value=["\'])[^"\']{20,}(?=["\']\s+name=["\']csrfmiddlewaretoken)', re.I),
    re.compile(r'(<meta[^>]+csrf[^>]+content=["\'])[^"\']+', re.I),
    re.compile(r'(csrf[\w-]*["\']?\s*[:=]\s*["\'])[^"\']+', re.I),
    re.compile(r'(csrf[\w-]*[^"\'\n;]{0,60}?\|\|\s*["\'])[^"\']+', re.I),
]
V_ESTATICO = re.compile(r'([?&](?:v|ver|version)=)[\w.\-]+')


def construir_filtros(bases, mods=()):
    hostports = sorted({urllib.parse.urlparse(b).netloc for b in bases}, key=len, reverse=True)
    puertos = sorted({str(urllib.parse.urlparse(b).port) for b in bases if urllib.parse.urlparse(b).port})

    def host(t):
        for h in hostports:
            t = t.replace(h, "HOST")
        return t

    def puerto(t):
        for p in puertos:
            t = re.sub(rf"(?<![\w.]){p}(?!\d)", "PUERTO", t)
        return t

    def csrf(t):
        for r in CSRF:
            t = r.sub(r"\1X", t)
        return t

    def tiempos(t):
        for r in TIEMPOS:
            t = r.sub("TIEMPO", t)
        return t

    filtros = [
        ("host", host),
        ("puerto", puerto),
        ("csrf", csrf),
        ("token64", lambda t: re.sub(r'(["\'])[A-Za-z0-9]{64}\1', r"\1X\1", t)),
        ("nonce", lambda t: re.sub(r'\bnonce=["\'][^"\']+["\']', 'nonce="X"', t)),
        ("estaticos_v", lambda t: V_ESTATICO.sub(r"\1X", t)),
        ("tiempos", tiempos),
    ]
    for n, r in arboles.ruido_del_adaptador(*mods).items():
        rx = re.compile(r)
        filtros.append((f"adaptador: {n}", lambda t, rx=rx: rx.sub("RUIDO", t)))
    filtros = [(n, f) for n, f in filtros if n not in sin_filtro and n.replace("adaptador: ", "") not in sin_filtro]
    for r in ruidos:
        rx = re.compile(r)
        filtros.append((f"ruido: {r}", lambda t, rx=rx: rx.sub("RUIDO", t)))
    return filtros


def n_distintas(x, y):
    """Líneas que no tienen pareja en el otro lado (como multiconjunto): rápido, para atribuir el ruido a cada filtro.
    difflib, que es cuadrático en páginas largas, solo se usa al final para enseñar las líneas."""
    if x == y:
        return 0
    ca, cb = Counter(x.splitlines()), Counter(y.splitlines())
    return sum((ca - cb).values()) + sum((cb - ca).values())


def sin_pareja(lineas, otras):
    """Las líneas que no tienen pareja en el otro lado, en su orden."""
    quedan = Counter(lineas) - Counter(otras)
    out = []
    for l in lineas:
        if quedan[l] > 0:
            out.append(l)
            quedan[l] -= 1
    return out


def lineas_distintas(x, y, n):
    if x == y:
        return []
    la, lb = x.splitlines(), y.splitlines()
    # difflib solo sobre lo que no tiene pareja: con páginas enteras es cuadrático (162 s en 144 páginas de un proyecto Django)
    tope_l = max(300, n) if n else None
    out = [l for l in difflib.unified_diff(sin_pareja(la, lb)[:tope_l], sin_pareja(lb, la)[:tope_l], lineterm="", n=0)
           if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    return out[:n] if n else out


def versiones_estaticos(html):
    # anclado al atributo: un [\w./-]+ suelto se atasca en las data: URI largas (72 s en 201 páginas)
    return {m.group(1): m.group(2) for m in re.finditer(r'(?:src|href)=["\']([^"\'?\s]+)\?(?:v|ver|version)=([\w.\-]+)', html)}


# ---------------------------------------------------------------- lo declarado
#
# Una línea distinta solo cuenta como declarada si cumple TODO esto (desde el 30-11-2026, tras la verificación):
#   1. sale de una plantilla del diff que ESA página usa (plantilla_de_pagina del adaptador y su cierre por extends,
#      include, import y from, buscando en INVENTARIO["raices"] o --raices-plantillas);
#   2. su patrón no se ha gastado: cada línea del diff explica UNA línea por página (si aparece dos veces en el diff,
#      dos). Si es una línea cambiada (un «-» emparejado con un «+» del mismo bloque) y el otro lado la pinta N veces
#      (un bucle), explica hasta N;
#   3. cada {{ }} y {% %} casa solo con un trozo acotado, sin «<» ni «>». Si la línea solo casa dejando que una
#      etiqueta se trague HTML, es DUDOSA;
#   4. en una línea cambiada, lo que pinta cada {{ expr }} que está en las dos versiones tiene que estar entre lo que
#      pintaba en el otro lado. Si no (value="{{ lang[0] }}" que pasa de «es» a «xx»), es DUDOSA.
# Una página cambia «solo por lo declarado» si no le quedan líneas sin declarar NI dudosas.

ETIQUETA = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})")
BLANCO = re.compile(r"\s+")
INCLUYE = re.compile(r"\{%-?\s*(?:extends|include|import|from)\s+([^%]*?)-?%\}")
COMILLAS = re.compile(r"""["']([^"']+)["']""")


def _expr(etq):
    return BLANCO.sub("", etq[2:-2]) if etq.startswith("{{") else None


def patron_de(linea):
    """{rx, rx_libre, largo, generica, grupos: {g: expr}, trozos} de una línea de plantilla, o None si no tiene nada
    que casar (solo etiquetas sin cadenas)."""
    s = BLANCO.sub(" ", linea.strip())
    partes = ETIQUETA.split(s)
    fijo = "".join(p for p in partes if not ETIQUETA.fullmatch(p))
    if not fijo.strip():
        # solo etiquetas: {{ form.q.label("Search for matching items", class="visually-hidden") }}. Valen sus cadenas:
        # la línea servida tiene que llevarlas todas (en cualquier orden). Cuenta como genérica.
        trozos = [a or b for a, b in re.findall(r'"([^"{}]{4,})"|\'([^\'{}]{4,})\'', s)]
        trozos = [t for t in trozos if re.search(r"[A-Za-z]{2}", t)]
        return {"rx": None, "rx_libre": None, "largo": "", "generica": True, "grupos": {}, "trozos": trozos} \
            if trozos else None
    # segmentos: («fijo», texto) o («var», expresión {{ }} o None). Las etiquetas seguidas, y el texto opcional que
    # quede entre ellas, se funden en UN solo hueco: varios huecos [^<>]*? seguidos hacen que la regex tarde minutos.
    segs, nivel, fijos, grupos = [], 0, [], {}
    for p in partes:
        if ETIQUETA.fullmatch(p):
            segs.append(("var", _expr(p)))
            m = re.match(r"\{%-?\s*(\w+)", p)
            if m and m.group(1) in ("if", "for", "with", "block", "ifequal", "ifchanged", "filter", "spaceless"):
                nivel += 1
            elif m and m.group(1).startswith("end"):
                nivel = max(0, nivel - 1)
        elif nivel and not re.search(r"[<>]", p):
            segs.append(("var", None))          # texto dentro de {% if %}: puede no pintarse
        elif nivel:
            segs.append(("opcional", p))
        elif p.strip():
            segs.append(("fijo", p))
            fijos.append(p)
        else:
            segs.append(("var", None) if segs and segs[-1][0] == "var" else ("fijo", p))
    acotado, libre, i = [], [], 0
    while i < len(segs):
        tipo, v = segs[i]
        if tipo == "var":
            j = i
            while j < len(segs) and segs[j][0] == "var":
                j += 1
            exprs = [x for _, x in segs[i:j]]
            if j - i == 1 and exprs[0]:
                g = f"g{len(grupos)}"
                grupos[g] = exprs[0]
                acotado.append(f"(?P<{g}>[^<>]*?)")
            else:
                acotado.append("[^<>]*?")
            libre.append(".*?")
            i = j
            continue
        lit = r"\s*".join(re.escape(w) for w in v.split()) if v.strip() else r"\s*"
        if tipo == "opcional":
            lit = f"(?:{lit})?"
        acotado.append(lit)
        libre.append(lit)
        i += 1
    solo_opcional = not "".join(fijos).strip()
    if solo_opcional:
        fijos = [p for p in partes if not ETIQUETA.fullmatch(p)]
    fijo = "".join(fijos)
    largo = max(fijos, key=len).strip()
    return {"rx": re.compile("".join(acotado)), "rx_libre": re.compile("".join(libre)), "largo": largo,
            # genérica: casi sin texto fijo, o una etiqueta suelta sin atributos («</a>», «<li>»)
            "generica": len(fijo.replace(" ", "")) < 4 or bool(ETIQUETA_SOLA.fullmatch(s)), "grupos": grupos,
            "trozos": None, "solo_opcional": solo_opcional,
            "palabras": [] if solo_opcional else [w for f in fijos for w in f.split()]}


ETIQUETA_SOLA = re.compile(r"</?[\w-]+\s*/?>")


def distintiva(p, texto):
    """¿Sirve una línea del diff para situar su plantilla en la página? No: una etiqueta suelta sin atributos
    («</li>», «<div>»), una línea genérica, o una con menos de 8 letras fijas (salen en cualquier parte)."""
    if not p or p["rx"] is None or p["generica"] or p.get("solo_opcional"):
        return False
    if ETIQUETA_SOLA.fullmatch(texto.strip()):
        return False
    return len("".join(p.get("palabras") or [])) >= 8


def leer_declarado(ficheros):
    """Las entradas del diff: una por línea quitada o añadida, con su fichero y su pareja del otro signo (la línea
    cambiada del mismo bloque que más se le parece). Y cuántas líneas no se pueden casar, los ficheros y las ANCLAS
    de cada fichero: sus líneas distintivas (de contexto o cambiadas), que sirven para saber en qué zona de la página
    se pinta esa plantilla."""
    entradas, saltadas, ficheros_diff = [], 0, set()
    anclas = {}
    for f in ficheros:
        actual, bloque = "?", {"-": [], "+": []}

        def cerrar_bloque():
            # empareja los «-» y los «+» de un bloque de cambio por parecido
            libres = list(bloque["+"])
            for e in bloque["-"]:
                if not libres:
                    break
                mejor = max(libres, key=lambda x: difflib.SequenceMatcher(None, e["texto"], x["texto"]).ratio())
                if difflib.SequenceMatcher(None, e["texto"], mejor["texto"]).ratio() >= 0.5:
                    e["pareja"], mejor["pareja"] = mejor["id"], e["id"]
                    libres.remove(mejor)
            # las cortas que quedan («</a>» → «</button>»), por orden
            menos_g = [e for e in bloque["-"] if e["pareja"] is None and e["generica"]]
            mas_g = [e for e in libres if e["generica"]]
            for e, x in zip(menos_g, mas_g):
                e["pareja"], x["pareja"] = x["id"], e["id"]
            bloque["-"], bloque["+"] = [], []

        contexto, sin_contexto, contexto_amplio, sin_amplio = None, [], None, []
        for l in Path(f).read_text(encoding="utf-8", errors="replace").splitlines():
            if l.startswith("+++ "):
                cerrar_bloque()
                actual = l[4:].strip().removeprefix("b/")
                ficheros_diff.add(actual)
                contexto, sin_contexto, contexto_amplio, sin_amplio = None, [], None, []
                continue
            if l.startswith("--- ") or l.startswith("diff --git") or l.startswith("index "):
                continue
            if l.startswith("@@"):
                cerrar_bloque()
                contexto, sin_contexto, contexto_amplio, sin_amplio = None, [], None, []
                continue
            if l[:1] not in "+-":
                cerrar_bloque()
                # línea de contexto: si tiene texto fijo, sirve para saber cuántas veces se pinta el trozo (bucles)
                pc = patron_de(l[1:]) if l[1:].strip() else None
                if distintiva(pc, l[1:]):
                    anclas.setdefault(actual, []).append(dict(pc, signo=" ", id=None))
                    contexto = pc
                    for e in sin_contexto:
                        e["contexto"] = pc
                    sin_contexto = []
                # para el cupo de las líneas genéricas («</a>», «});») vale también una etiqueta suelta como «</li>»
                if pc and pc["rx"] is not None and not pc.get("solo_opcional") and (
                        not pc["generica"] or ETIQUETA_SOLA.fullmatch(l[1:].strip())):
                    contexto_amplio = pc
                    for e in sin_amplio:
                        e["contexto_amplio"] = pc
                    sin_amplio = []
                continue
            if not l[1:].strip():
                continue
            p = patron_de(l[1:])
            if not p:
                saltadas += 1
                continue
            e = dict(p, id=len(entradas), signo=l[0], fichero=actual, texto=BLANCO.sub(" ", l[1:].strip()), pareja=None,
                     contexto=contexto, contexto_amplio=contexto_amplio)
            if contexto_amplio is None:
                sin_amplio.append(e)
            if distintiva(p, l[1:]):
                anclas.setdefault(actual, []).append(e)
            if contexto is None:
                sin_contexto.append(e)
            entradas.append(e)
            bloque[l[0]].append(e)
        cerrar_bloque()
    return entradas, saltadas, sorted(ficheros_diff), anclas


def leer_marcas(ficheros):
    out = []
    for f in ficheros:
        for causa, trozos in json.loads(Path(f).read_text(encoding="utf-8")).items():
            out.append((causa, [t for t in trozos if t]))
    return out


class Plantillas:
    """Qué ficheros de plantilla usa cada página: plantilla_de_pagina del adaptador y su cierre por extends, include,
    import y from (solo con nombres fijos entre comillas; un include con una variable no se puede seguir)."""

    def __init__(self, mods, extra):
        self.raices = [Path(r) for r in extra]
        for m in mods:
            self.raices += [Path(r) for r in ((getattr(m, "INVENTARIO", None) or {}).get("raices") or [])]
        self.mods = [m for m in mods if callable(getattr(m, "plantilla_de_pagina", None))]
        self.cache = {}
        self.cache_anclas = {}

    def resolver(self, nombre):
        for r in self.raices:
            f = r / nombre
            if f.is_file():
                return f
        return None

    def cierre(self, nombre, vistos=None):
        vistos = set() if vistos is None else vistos
        f = self.resolver(nombre)
        if not f or f in vistos:
            return vistos
        vistos.add(f)
        try:
            texto = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return vistos
        for m in INCLUYE.finditer(texto):
            for n in COMILLAS.findall(m.group(1)):
                self.cierre(n, vistos)
        return vistos

    def de_pagina(self, pagina):
        """Lista de ficheros (en posix, minúsculas) o None si no se sabe."""
        if pagina in self.cache:
            return self.cache[pagina]
        nombre = None
        for m in self.mods:
            try:
                nombre = m.plantilla_de_pagina(pagina)
            except Exception:  # noqa: BLE001
                nombre = None
            if nombre:
                break
        out = None
        if nombre and self.raices:
            fs = self.cierre(nombre)
            out = [f.resolve().as_posix().lower() for f in fs] if fs else None
        self.cache[pagina] = out
        return out

    def anclas_de(self, del_diff):
        """Las líneas distintivas de la plantilla entera (buscada en las raíces): dónde se pinta esa plantilla en la
        página. Sirve cuando el diff solo trae como contexto etiquetas sueltas o expresiones."""
        if del_diff in self.cache_anclas:
            return self.cache_anclas[del_diff]
        partes = Path(del_diff).parts
        objetivo = "/" + del_diff.lower().lstrip("/")
        fichero = None
        for r in self.raices:
            for k in range(len(partes)):
                f = r / Path(*partes[k:])
                if f.is_file() and ("/" + f.resolve().as_posix().lower()).endswith(objetivo):
                    fichero = f
                    break
            if fichero:
                break
        out = []
        if fichero:
            for linea in fichero.read_text(encoding="utf-8", errors="replace").splitlines():
                p = patron_de(linea) if linea.strip() else None
                if distintiva(p, linea):
                    out.append(dict(p, signo=" ", id=None))
        self.cache_anclas[del_diff] = out
        return out

    @staticmethod
    def usa(ficheros, del_diff):
        d = "/" + del_diff.lower().lstrip("/")
        return any(f.endswith(d) for f in ficheros)


LARGA = 1500


def en_orden(palabras, l):
    pos = 0
    for w in palabras:
        i = l.find(w, pos)
        if i < 0:
            return False
        pos = i + len(w)
    return True


def casa_entrada(e, l):
    """('si', valores de cada {{ }}), ('libre', {}) si solo casa dejando que una etiqueta se trague HTML, o None."""
    if e["rx"] is None:
        return ("si", {}) if all(t in l for t in e["trozos"]) else None
    if e["largo"] not in l or not en_orden(e["palabras"], l):
        return None
    if len(l) > LARGA:
        # una línea enorme (JSON o un script en línea): la regex podría tardar minutos; basta el texto fijo en orden,
        # sin comprobar los valores de cada {{ }}
        return "si", {}
    m = e["rx"].fullmatch(l)
    if m:
        return "si", {e["grupos"][g]: v for g, v in m.groupdict().items()}
    if e["rx_libre"].fullmatch(l):
        return "libre", {}
    return None


ZONA = 30          # líneas: una línea declarada tiene que tener cerca otra línea distintiva de su misma plantilla


def sin_pareja_idx(lineas, otras):
    """(posición, línea) de las líneas sin pareja en el otro lado, en su orden."""
    quedan = Counter(lineas) - Counter(otras)
    out = []
    for i, l in enumerate(lineas):
        if quedan[l] > 0:
            out.append((i, l))
            quedan[l] -= 1
    return out


def casa_rapido(a, l):
    return a["largo"] in l and en_orden(a["palabras"], l) and (len(l) > LARGA or a["rx"].fullmatch(l))


def clasificar(pagina, x, y, entradas, marcas, plantillas, anclas=None):
    """Reparte las líneas distintas (sin la sangría) en declaradas, dudosas y sin declarar."""
    la = [BLANCO.sub(" ", l.strip()) for l in x.splitlines()]
    lb = [BLANCO.sub(" ", l.strip()) for l in y.splitlines()]
    solo_idx = {"-": sin_pareja_idx(la, lb), "+": sin_pareja_idx(lb, la)}
    solo = {k: [l for _, l in v] for k, v in solo_idx.items()}
    usadas = plantillas.de_pagina(pagina) if plantillas else None
    validas = entradas if usadas is None else [e for e in entradas if Plantillas.usa(usadas, e["fichero"])]
    por_id = {e["id"]: e for e in entradas}
    # lo que pinta la pareja de cada entrada en el otro lado: cuántas veces (bucles) y qué valores
    veces, valores = {}, {}
    for e in validas:
        par = por_id.get(e["pareja"]) if e["pareja"] is not None else None
        if not par:
            continue
        n, vals = 0, {}
        for l in solo[par["signo"]]:
            c = casa_entrada(par, l)
            if c and c[0] == "si":
                n += 1
                for k, v in c[1].items():
                    vals.setdefault(k, set()).add(v)
        veces[e["id"]], valores[e["id"]] = n, vals
    # dentro de un bucle: la línea de contexto DISTINTIVA más cercana del diff se pinta N veces en su lado → cupo N
    lado = {"-": la, "+": lb}
    # zona de cada plantilla en la página: dónde salen sus líneas distintivas (anclas), por lado
    anclas = anclas or {}
    pos_anclas = {}

    def anclas_en(fichero, signo):
        clave = (fichero, signo)
        if clave not in pos_anclas:
            lista = [a for a in anclas.get(fichero, []) if a["signo"] in (" ", signo)]
            if plantillas:
                lista += plantillas.anclas_de(fichero)
            pos_anclas[clave] = [(j, id(a)) for j, l in enumerate(lado[signo]) if l for a in lista if casa_rapido(a, l)]
        return pos_anclas[clave]

    tramos = {}

    def tramos_de(fichero, signo):
        """Tramos de la página donde se pinta la plantilla: anclas seguidas a menos de ZONA líneas unas de otras.
        Un tramo vale si tiene al menos DOS anclas distintas (una línea copiada sola no forma zona)."""
        clave = (fichero, signo)
        if clave not in tramos:
            out, actual = [], []
            for j, a in sorted(anclas_en(fichero, signo)):
                if actual and j - actual[-1][0] > ZONA:
                    out.append(actual)
                    actual = []
                actual.append((j, a))
            if actual:
                out.append(actual)
            tramos[clave] = [(t[0][0], t[-1][0]) for t in out if len({a for _, a in t}) >= 2]
        return tramos[clave]

    def zona(e, i):
        """None si la línea i cae en la zona de la plantilla de e; si no, el motivo de la duda."""
        if not anclas_en(e["fichero"], e["signo"]):
            return f"no se puede situar la zona de {e['fichero']} en la página (sin líneas distintivas suyas)"
        if not any(ini - ZONA <= i <= fin + ZONA for ini, fin in tramos_de(e["fichero"], e["signo"])):
            return (f"sale fuera de la zona de {e['fichero']} en la página (lejos de las demás líneas de esa "
                    f"plantilla)")
        return None
    cuenta_ctx = {}
    for e in validas:
        ctx = e.get("contexto_amplio") if e["generica"] else e.get("contexto")
        if not ctx:
            continue
        clave = (id(ctx), e["signo"])
        if clave not in cuenta_ctx:
            cuenta_ctx[clave] = sum(1 for l in lado[e["signo"]] if ctx["largo"] in l and en_orden(ctx["palabras"], l)
                                    and (len(l) > LARGA or ctx["rx"].fullmatch(l)))
        veces[e["id"]] = max(veces.get(e["id"], 0), cuenta_ctx[clave])
    usado = Counter()
    por_causa, resto, dudosas, blancos, genericas = Counter(), [], [], 0, []
    for signo in ("-", "+"):
        cand = [e for e in validas if e["signo"] == signo]
        for i, l in solo_idx[signo]:
            if not l:
                blancos += 1
                continue
            causa = next((c for c, trozos in marcas if any(t in l for t in trozos)), None)
            if causa:
                por_causa[causa] += 1
                continue
            hecho, motivo_duda, excede, gen = False, None, False, []
            for e in cand:
                c = casa_entrada(e, l)
                if not c:
                    continue
                if c[0] == "libre":
                    motivo_duda = motivo_duda or "solo casa si una etiqueta {{ }} o {% %} se traga HTML"
                    continue
                par_vals = valores.get(e["id"], {})
                malo = next((k for k, v in c[1].items() if k in par_vals and v not in par_vals[k]), None)
                if malo:
                    motivo_duda = motivo_duda or f"«{{{{ {malo} }}}}» pinta «{c[1][malo][:40]}», que no salía en el otro lado"
                    continue
                if usado[e["id"]] >= max(1, veces.get(e["id"], 0)):
                    excede = True
                    continue
                if e["generica"]:
                    gen.append(e)
                    continue
                fuera = zona(e, i)
                if fuera:
                    motivo_duda = motivo_duda or fuera
                    continue
                usado[e["id"]] += 1
                por_causa[f"diff: {e['fichero']}"] += 1
                hecho = True
                break
            if hecho:
                continue
            if gen:
                genericas.append((signo, i, l, gen))
            elif motivo_duda:
                dudosas.append(f"{signo} {l[:200]}   [DUDOSA: {motivo_duda}]")
            else:
                resto.append(f"{signo} {l[:200]}" + ("   [más veces que en el diff]" if excede else ""))
    # las genéricas, solo si su fichero ya explica otra línea de esta página y les queda cupo
    for signo, i, l, gen in genericas:
        e = next((e for e in gen if por_causa.get(f"diff: {e['fichero']}")
                  and usado[e["id"]] < max(1, veces.get(e["id"], 0))), None)
        if e:
            usado[e["id"]] += 1
            por_causa[f"diff: {e['fichero']}"] += 1
        else:
            resto.append(f"{signo} {l[:200]}")
    if usadas is None and entradas:
        # sin saber qué plantillas pinta la página, nada de lo «declarado» se puede atribuir con seguridad
        n = sum(v for k, v in por_causa.items() if k.startswith("diff: "))
        if n:
            dudosas.append(f"  {n} líneas casan con el diff, pero no sé qué plantillas pinta esta página "
                           f"(plantilla_de_pagina): no cuentan como declaradas")
    return por_causa, resto, blancos, dudosas, usadas is None


# ---------------------------------------------------------------- comparar y contar


def comparar_todo(res, bases, mods, total, rotulo_a, rotulo_b, t_extra=""):
    t0 = time.time()
    filtros = construir_filtros(bases, mods)
    cuenta = {n: {"lineas_quitadas": 0, "paginas_tocadas": 0, "paginas_igualadas": 0} for n, _ in filtros}
    iguales, distintas, n_dist, con_error, sin_medir, sin_ruido = [], {}, {}, {}, {}, []
    v_distintos = {}
    entradas, saltadas, fich_decl, anclas = leer_declarado(declarados) if declarados else ([], 0, [], {})
    plantillas = Plantillas(mods, raices_plantillas) if declarados else None
    marcas = leer_marcas(marcas_f) if marcas_f else []
    clasif = {}
    for n, (x, y) in res.items():
        if x.startswith(SIN_MEDIR) or y.startswith(SIN_MEDIR):
            sin_medir[n] = [x[:160] if x.startswith(SIN_MEDIR) else "A bien", y[:160] if y.startswith(SIN_MEDIR) else "B bien"]
            continue
        if x.startswith("<<error") or y.startswith("<<error"):
            con_error[n] = [x[:160] if x.startswith("<<error") else "A bien", y[:160] if y.startswith("<<error") else "B bien"]
            continue
        # una página de error (≥400 no declarado): en los dos lados, no se mide (no es «idéntica»); en uno solo, es un
        # cambio y se dice cuál
        ea = _pagina_de_error(x, mods[0] if mods else None, n)
        eb = _pagina_de_error(y, mods[-1] if mods else None, n)
        if ea and eb:
            con_error[n] = [f"página de error en A (estado {ea})", f"página de error en B (estado {eb})"]
            continue
        if ea or eb:
            etiqueta = f"error en A (estado {ea})" if ea else f"error en B (estado {eb})"
            n_dist[n] = 1
            distintas[n] = [etiqueta]
            if declarados or marcas:
                clasif[n] = (Counter(), [etiqueta], [], [], False)
            continue
        va, vb = versiones_estaticos(x), versiones_estaticos(y)
        for f in set(va) & set(vb):
            if va[f] != vb[f]:
                v_distintos.setdefault(f, set()).add(n)
        previas = n_distintas(x, y)
        if previas == 0:
            sin_ruido.append(n)
        for nombre_f, f in filtros:
            if previas == 0:
                break
            x, y = f(x), f(y)
            ahora = n_distintas(x, y)
            if ahora < previas:
                cuenta[nombre_f]["lineas_quitadas"] += previas - ahora
                cuenta[nombre_f]["paginas_tocadas"] += 1
                if ahora == 0:
                    cuenta[nombre_f]["paginas_igualadas"] += 1
            previas = ahora
        if previas == 0:
            iguales.append(n)
        else:
            n_dist[n] = previas
            distintas[n] = lineas_distintas(x, y, n_lineas)
            if declarados or marcas:
                clasif[n] = clasificar(n, x, y, entradas, marcas, plantillas, anclas)
    medidas = len(res) - len(sin_medir)
    print(f"A: {rotulo_a} · B: {rotulo_b}")
    print(f"páginas: {cobertura(len(res), total, len(sin_medir))} · {time.time() - inicio:.0f} s"
          + (f" con {paralelo} navegadores" if not releer else "") + f"{t_extra} (comparar {time.time() - t0:.0f} s)")
    print(f"HTML servido idéntico en {len(iguales)} de {medidas} páginas medidas ({len(sin_ruido)} sin quitar nada); "
          f"distinto en {len(distintas)}"
          + (f"; sin respuesta o con página de error en algún lado: {len(con_error)}" if con_error else "")
          + (f"; SIN MEDIR: {len(sin_medir)}" if sin_medir else ""))
    print("ruido quitado (líneas distintas que quitó cada filtro, en orden; páginas tocadas; páginas que igualó):")
    for nombre_f, c in cuenta.items():
        print(f"  {nombre_f:14s} {c['lineas_quitadas']:6d} líneas · {c['paginas_tocadas']:4d} páginas · "
              f"{c['paginas_igualadas']:4d} igualadas")
    if v_distintos:
        print(f"estáticos con ?v= distinto (si es un hash, el fichero cambió): "
              + ", ".join(f"{f} ({len(p)} pág.)" for f, p in sorted(v_distintos.items())))
    for n, d in list(distintas.items())[:20]:
        print(f"  ≠ {n} ({n_dist[n]} líneas distintas)")
        for l in d[:4]:
            print(f"      {l[:150]}")
    if len(distintas) > 20:
        print(f"  … y {len(distintas) - 20} más (en --salida)")
    for n, e in list(con_error.items())[:10]:
        print(f"  ! {n}: {e}")
    if sin_medir:
        print(f"SIN MEDIR ({len(sin_medir)}; no cuentan ni como iguales ni como distintas): "
              + ", ".join(list(sin_medir)[:15]) + (" …" if len(sin_medir) > 15 else ""))
    resumen_decl = None
    if declarados or marcas:
        solo_decl = sorted(n for n, (c, r, b, d, _) in clasif.items() if not r and not d)
        con_resto = {n: r for n, (c, r, b, d, _) in clasif.items() if r}
        con_dudas = {n: d for n, (c, r, b, d, _) in clasif.items() if d}
        sin_plantilla = sorted(n for n, (c, r, b, d, sp) in clasif.items() if sp)
        por_causa = Counter()
        paginas_causa = {}
        for n, (c, r, b, d, _) in clasif.items():
            por_causa.update(c)
            for k in c:
                paginas_causa.setdefault(k, set()).add(n)
        n_pats = len(entradas)
        lineas_diff = Counter(e["fichero"] for e in entradas)
        print(f"\nlo declarado ({len(declarados)} diff, {len(fich_decl)} ficheros, {n_pats} líneas del diff; {saltadas} "
              f"sin texto fijo, que no se pueden casar; {len(marcas)} marcas; plantillas de cada página: "
              f"{'sí' if plantillas and plantillas.mods and plantillas.raices else 'NO (sin plantilla_de_pagina o sin raíces)'}):")
        print(f"  de {len(distintas)} páginas distintas, {len(solo_decl)} cambian SOLO por lo declarado, "
              f"{len(con_resto)} tienen líneas sin declarar y {len(con_dudas)} tienen líneas DUDOSAS")
        if sin_plantilla:
            print(f"  sin plantilla conocida ({len(sin_plantilla)}): lo que casa en ellas sale como dudoso: "
                  + ", ".join(sin_plantilla[:8]) + (" …" if len(sin_plantilla) > 8 else ""))
        print("  OJO: «solo por lo declarado» dice que cada línea distinta tiene una línea del diff que la explica, en una "
              "plantilla que la página usa, en su zona y sin pasarse del cupo; no prueba que el cambio sea inocuo. "
              "Pueden pasar: un bloque de varias líneas de la misma plantilla copiado junto a ella; una línea que el "
              "diff tiene más veces de las que esta página pinta (cupo sobrante de ramas {% if %}) añadida en su zona; "
              "y las etiquetas sueltas, que no llevan zona. Lo dudoso se mira a mano, y un cambio visible se confirma "
              "con capturas (muestra.py) sin apartar la zona que cambió.")
        for k, v in por_causa.most_common():
            n_d = lineas_diff.get(k[6:], 0) if k.startswith("diff: ") else 0
            por_pag = v / max(1, len(paginas_causa[k]))
            aviso = (f"  ← más que sus {n_d} líneas del diff por página (líneas cambiadas dentro de un bucle)"
                     if n_d and por_pag > n_d else "")
            print(f"  {k}: {v} líneas en {len(paginas_causa[k])} páginas" + aviso)
        for n, d in list(con_dudas.items())[:25]:
            print(f"  ¿? {n}: {len(d)} líneas dudosas")
            for l in d[:6]:
                print(f"      {l[:170]}")
        if len(con_dudas) > 25:
            print(f"  … y {len(con_dudas) - 25} más con dudosas (en --salida)")
        for n, r in list(con_resto.items())[:25]:
            print(f"  ? {n}: {len(r)} líneas sin declarar")
            for l in r[:6]:
                print(f"      {l[:150]}")
        if len(con_resto) > 25:
            print(f"  … y {len(con_resto) - 25} más (en --salida)")
        resumen_decl = {"ficheros_declarados": declarados, "ficheros_del_diff": fich_decl, "patrones": n_pats,
                        "lineas_saltadas": saltadas, "marcas": [c for c, _ in marcas],
                        "solo_lo_declarado": solo_decl, "con_lineas_dudosas": con_dudas,
                        "sin_plantilla_conocida": sin_plantilla,
                        "con_lineas_sin_declarar": {n: (r[:n_lineas] if n_lineas else r) for n, r in con_resto.items()},
                        "lineas_por_causa": dict(por_causa),
                        "paginas_por_causa": {k: sorted(v) for k, v in paginas_causa.items()},
                        "lineas_solo_sangria_o_blancas": {n: b for n, (c, r, b, d, _) in clasif.items() if b}}
    return {"iguales": iguales, "distintas": distintas, "lineas_distintas_por_pagina": n_dist, "con_error": con_error,
            "sin_medir": sin_medir, "pedidas": len(res), "medidas": medidas, "paginas_adaptador": total,
            "patrones": patrones, "iguales_sin_quitar_nada": len(sin_ruido), "ruido_quitado": cuenta,
            "estaticos_v_distintos": {f: sorted(p) for f, p in sorted(v_distintos.items())},
            "lineas_guardadas_por_pagina": n_lineas or "todas", "declarado": resumen_decl}


# ---------------------------------------------------------------- principal

carpeta_commit = sha = None
codigo = 0
try:
    if releer:
        carpeta = Path(releer)
        meta_f = carpeta / "huella_meta.json"
        meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
        bases = bases_releer.split(",") if bases_releer else [meta.get("a", {}).get("base", ""), meta.get("b", {}).get("base", "")]
        bases = [b for b in bases if b]
        if not bases:
            print("aviso: sin URL base (ni huella_meta.json ni --bases): los filtros host y puerto no quitan nada", flush=True)
        nombres = sorted(f.name[:-7] for f in carpeta.glob("*.a.html") if (carpeta / f"{f.name[:-7]}.b.html").exists())
        res = {n: [(carpeta / f"{n}.a.html").read_text(encoding="utf-8", errors="replace"),
                   (carpeta / f"{n}.b.html").read_text(encoding="utf-8", errors="replace")] for n in nombres}
        total = meta.get("paginas_adaptador", len(nombres))
        mods = [arboles.cargar_adaptador(ruta, env_a, "adaptador_a", env_comun)] if ruta else []
        datos = comparar_todo(res, bases, mods, total, meta.get("a", {}).get("raiz") or f"{carpeta}/*.a.html",
                              meta.get("b", {}).get("raiz") or f"{carpeta}/*.b.html",
                              " (releído de --guardar, sin servidores)")
        datos.update({"releido_de": str(carpeta), "a": meta.get("a"), "b": meta.get("b"),
                      "segundos": round(time.time() - inicio)})
        if salida:
            Path(salida).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        codigo = _codigo_huella(datos)
        _decir_codigo(codigo)
        sys.exit(codigo)

    if commit:
        sha, carpeta_commit = arboles.extraer_commit(repo, commit, tmp=tmp)
        print(f"commit {sha[:8]} extraído en {carpeta_commit} ({time.time() - inicio:.0f} s)", flush=True)
        if comparar:
            env_a = arboles.variables_de_commit(ruta, repo, carpeta_commit, env_a)
        else:
            unido = arboles.variables_de_commit(ruta, repo, carpeta_commit, ";".join(env_comun))
            env_comun = [p for p in unido.split(";") if p]

    if not comparar:
        m = arboles.cargar_adaptador(ruta, None, "adaptador_huella", env_comun)
        arrancar(m, "servidor")
        try:
            res, total = recorrer([m])
            estado = estado_estatico(m) if estatico else None
        finally:
            m.parar()
        paginas = {n: h[0] for n, h in res.items()}
        sin_medir = [n for n, h in paginas.items() if h.startswith(SIN_MEDIR)]
        # una página de error (≥400 no declarado) no se mide: ni «con» ni «sin» la huella
        de_error = {n: st for n, h in paginas.items() if (st := _pagina_de_error(h, m, n))}
        codigo = 3 if sin_medir or de_error or any(h.startswith("<<error") for h in paginas.values()) else 0
        con = [n for n, h in paginas.items() if buscar and buscar in h and n not in de_error]
        print(f"origen según la configuración: {getattr(m, 'RAIZ', getattr(m, 'BASE', '?'))}"
              + (f" (commit {sha[:8]})" if sha else ""))
        print(f"páginas: {cobertura(len(paginas), total, len(sin_medir))} · {time.time() - inicio:.0f} s con {paralelo} navegadores")
        errores = [n for n, h in paginas.items() if h.startswith("<<error")]
        if errores:
            print(f"sin respuesta: {len(errores)} ({', '.join(errores[:5])}…)")
        if sin_medir:
            print(f"SIN MEDIR (tope): {len(sin_medir)} ({', '.join(sin_medir[:10])}…)")
        if de_error:
            print(f"NO MEDIDAS, responden con una página de error (no declarada en ESTADOS_ESPERADOS): {len(de_error)} ("
                  + ", ".join(f"{n} estado {st}" for n, st in list(de_error.items())[:10]) + ")")
        if buscar:
            medidas = len(paginas) - len(sin_medir) - len(de_error)
            print(f"«{buscar}» aparece en {len(con)} de {medidas} páginas medidas")
            for n in sorted(set(paginas) - set(con) - set(sin_medir) - set(de_error))[:10]:
                print(f"  sin la huella: {n}")
        if estatico:
            print(f"{estatico}: {estado}")
        if salida:
            Path(salida).write_text(json.dumps({"con_la_huella": con,
                                                "sin_la_huella": sorted(set(paginas) - set(con) - set(sin_medir)
                                                                        - set(de_error)),
                                                "sin_medir": sin_medir, "paginas_de_error": de_error,
                                                "pedidas": len(paginas), "paginas_adaptador": total, "commit": sha,
                                                "estatico": estado}, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        a = arboles.cargar_adaptador(ruta, env_a, "adaptador_a", env_comun)
        b = arboles.cargar_adaptador(ruta, env_b, "adaptador_b", env_comun)
        if a.BASE == b.BASE:
            _salir(2, "Las dos configuraciones apuntan al mismo puerto: pon BASE distinta en --env-a y --env-b.")
        print(f"arrancando A ({a.BASE}) y B ({b.BASE})…", flush=True)
        arrancar(a, "A")
        try:
            arrancar(b, "B")
            try:
                t_arranque = time.time() - inicio
                print(f"arrancados en {t_arranque:.0f} s", flush=True)
                res, total = recorrer([a, b])
                t_pedir = time.time() - inicio - t_arranque
                ea, eb = (estado_estatico(a), estado_estatico(b)) if estatico else (None, None)
            finally:
                b.parar()
        finally:
            a.parar()
        meta = {"a": {"raiz": str(getattr(a, "RAIZ", "")), "base": a.BASE, "commit": sha},
                "b": {"raiz": str(getattr(b, "RAIZ", "")), "base": b.BASE}, "paginas_adaptador": total}
        if guardar:
            Path(guardar).mkdir(parents=True, exist_ok=True)
            for n, (x, y) in res.items():
                Path(guardar, f"{n}.a.html").write_text(x, encoding="utf-8")
                Path(guardar, f"{n}.b.html").write_text(y, encoding="utf-8")
            Path(guardar, "huella_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        datos = comparar_todo(res, [a.BASE, b.BASE], [a, b], total,
                              f"{getattr(a, 'RAIZ', a.BASE)}" + (f" (commit {sha[:8]})" if sha else ""),
                              f"{getattr(b, 'RAIZ', b.BASE)}",
                              f" (arrancar {t_arranque:.0f} s, pedir {t_pedir:.0f} s)")
        if estatico:
            print(f"{estatico}: A {ea} · B {eb}")
        if salida:
            datos.update(meta)
            datos.update({"segundos": round(time.time() - inicio), "paralelo": paralelo})
            Path(salida).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        codigo = _codigo_huella(datos)
finally:
    if carpeta_commit and not conservar:
        arboles.borrar(carpeta_commit)
_decir_codigo(codigo)
sys.exit(codigo)
