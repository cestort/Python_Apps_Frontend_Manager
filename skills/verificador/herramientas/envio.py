"""Lo confirmado envía lo mismo: hace cada acción en dos árboles, corta la petición que sale y compara lo enviado.

Uso:
  envio.py --adaptador a.py --casos casos.json --env-a "K=V;K=V" --env-b "K=V;K=V" [--salida envio.json]
           [--commit REF --repo R [--tmp CARPETA]] [--cancelar] [--teclado] [--negativos N] [--paralelo N]
           [--esperar MS] [--tope S] [--tope-caso S] [caso ...]

Cada caso (casos.json) abre una página del adaptador, hace los pasos previos, dispara la acción y, si sale un diálogo
de confirmación, lo acepta: un confirm() nativo se acepta solo; uno propio, pulsando el selector de «confirmar». Toda
petición que no sea GET, HEAD u OPTIONS se corta (no llega al servidor) y se guarda: método, URL y cuerpo, sin el token
CSRF. Tras disparar se cortan y guardan también las navegaciones (un <select> que cambia de página en «change», un
enlace) y lo que se abre en una pestaña nueva. Se hace en los dos árboles y se compara. Salida: idénticos, distintos
(con la diferencia) y no disparados (con el motivo).

Lo que se compara:
  - lo enviado al disparar y confirmar;
  - lo enviado durante los pasos previos (también se corta): si difiere, el caso sale «distinto» y se dice;
  - las pestañas nuevas (window.open, target=_blank): su primera petición, cortada, cuenta como enviada.

--teclado      dispara y confirma con el teclado en todos los casos: enfoca el control (si no puede tener el foco, el
               caso sale «no disparado» con ese motivo) y pulsa Intro («tecla_disparo» en el caso para otra: " " o
               "Space"). Por caso: "modo": "teclado".
--cancelar     prueba además a cancelar (Escape en una confirmación propia, descartar la nativa). Distingue:
                 - confirmación (propia o nativa): al cancelar no debe salir nada; si sale, «SALE ALGO»;
                 - acción directa (sin confirmación en ninguno de los dos): sale lo mismo que al aceptar, y es lo
                   esperado; se marca «directa» y no cuenta como fallo;
                 - confirmación en A que en B ya no está (o al revés): «B YA NO PIDE CONFIRMACIÓN».
               "directa": true en un caso declara que no debe pedir confirmación: si la pide, se avisa.
--negativos N  controles negativos (2 por defecto; 0 los quita y la salida avisa de que nada prueba que la
               herramienta distinga). Un control negativo es un caso que DEBE salir distinto: si sale idéntico, los
               «idénticos» no valen. Se construyen solos: en casos idénticos cuyo disparador casa con más de un
               elemento, B pulsa el segundo (nth=1) en vez del primero. Si los dos botones envían lo mismo, ese
               control no sirve y se prueba otro. Los que escribas tú llevan "negativo": true (y, por ejemplo,
               "disparar_b" con otro elemento) y cuentan igual. Si ningún control negativo sale
               distinto, el código de salida es 3 (antes del 30-11-2026, 5).
--tope S       tope global en segundos (1800 por defecto): los casos que no empiecen a tiempo salen «no disparado:
               sin medir (tope)». --tope-caso S: tope por caso y lado (120 por defecto).
--tmp CARPETA  dónde extraer --commit (por defecto, la carpeta temporal del sistema).

Formato de casos.json (una lista de casos, o {"por_defecto": {...}, "casos": [...]}):
  {
    "por_defecto": {"confirmar": ["#confirmarAccionBtn"], "esperar_ms": 1500},
    "casos": [
      {"id": "monitor: cancelar la ejecución",            # opcional (por defecto, la página)
       "pagina": "centro__run__monitor_en_curso",          # nombre del adaptador (paginas())
       "antes": [{"clic": ".abrir-menu"}, {"rellenar": "#q", "valor": "x"}, {"elegir": "select#tipo", "valor": "2"},
                 {"marcar": "#acepto"}, {"tecla": "Escape"}, {"esperar": 500}, {"js": "() => window.x = 1"},
                 {"ir": "/otra/ruta/"}, {"ir": "nombre_de_pagina_del_adaptador"}, {"enfocar": "#campo"}],
       "disparar": "form[action*='cancel'] button[type=submit]",   # o una lista: selectores (se pulsan en orden)
                                                           # o pasos como los de «antes»: [{"elegir": "#pag", "valor": "2"}]
       "confirmar": "#confirmarAccionBtn",                 # opcional; o lista. Si no aparece, no se pulsa
       "capturar": "envios",                               # por defecto: lo que no es GET, más navegaciones y pestañas
                                                           # nuevas tras disparar. "no_get": solo lo que no es GET (como
                                                           # antes del 30-11-2026). "todo": también los fetch GET.
       "modo": "teclado", "tecla_disparo": "Enter",        # opcional
       "directa": true,                                    # opcional: acción sin confirmación a propósito
       "negativo": true,                                   # opcional: control negativo (debe salir distinto)
       "esperar_ms": 1500}                                 # opcional: cuánto esperar a la petición
    ]
  }
Cualquier clave admite una variante por lado con _a o _b («disparar_b») si el selector cambió entre árboles. Los
selectores son de Playwright («… >> nth=1» vale). El paso «ir» navega sin un paso js: una ruta («/x/») se abre en la
BASE de cada lado; un nombre de página del adaptador, con la sesión de esa página.

Los dos árboles se sirven como en huella.py: --env-a/--env-b (BASE distinta), y --commit/--repo para que A sea un
commit extraído con git archive («{commit}» en --env-a, o se deduce del adaptador). REUTILIZAR_SERVIDOR=1 dentro de
--env-a o --env-b vale.
"""
import json
import re
import sys
import threading
import time
import urllib.parse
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
if {"-h", "--help"} & set(args) or "--adaptador" not in args or "--casos" not in args:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)


def opcion(nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


def bandera(nombre):
    global args
    si = nombre in args
    args = [a for a in args if a != nombre]
    return si


ruta = Path(arboles.ruta_local(opcion("--adaptador"))).resolve()
fichero_casos = Path(arboles.ruta_local(opcion("--casos")))
env_a, env_b = opcion("--env-a"), opcion("--env-b")
salida = arboles.ruta_local(opcion("--salida"))
commit, repo = opcion("--commit"), arboles.ruta_local(opcion("--repo"))
tmp = arboles.ruta_local(opcion("--tmp"))
paralelo = max(1, int(opcion("--paralelo", "2")))
esperar_defecto = int(opcion("--esperar", "1500"))
n_negativos = int(opcion("--negativos", "2"))
tope = float(opcion("--tope", "1800"))
tope_caso = float(opcion("--tope-caso", "120"))
cancelar = bandera("--cancelar")
teclado_global = bandera("--teclado")
solo = args
if not (env_a and env_b):
    _salir(2, "Faltan --env-a y --env-b (al menos una BASE distinta en cada uno).")
if commit and not repo:
    _salir(2, "--commit necesita --repo <ruta del repositorio>.")
if paralelo > 3:
    print(f"aviso: --paralelo {paralelo} abre {paralelo} navegadores; en una máquina compartida, 3 como mucho", flush=True)

datos = json.loads(fichero_casos.read_text(encoding="utf-8"))
defecto = {} if isinstance(datos, list) else datos.get("por_defecto", {})
casos = datos if isinstance(datos, list) else datos["casos"]
for i, c in enumerate(casos):
    c.setdefault("id", c["pagina"] if not any(x.get("pagina") == c["pagina"] for x in casos[:i]) else f"{c['pagina']}#{i}")
if solo:
    casos = [c for c in casos if c["id"] in solo or c["pagina"] in solo]


def valor(caso, clave, lado, por_omision=None):
    for k in (f"{clave}_{lado}", clave):
        if k in caso:
            return caso[k]
    return defecto.get(clave, por_omision)


def lista(v):
    return [] if v is None else v if isinstance(v, list) else [v]


# ---------------------------------------------------------------- lo enviado, sin el CSRF

CSRF_CAMPO = re.compile(r"csrf|^nonce$", re.I)
SEGUROS = ("GET", "HEAD", "OPTIONS")


def cuerpo(req):
    tipo = (req.headers.get("content-type") or "").split(";")[0].strip().lower()
    try:
        crudo = req.post_data_buffer or b""
    except Exception:  # noqa: BLE001
        crudo = b""
    if not crudo:
        return tipo, None
    if tipo == "application/x-www-form-urlencoded":
        pares = urllib.parse.parse_qsl(crudo.decode("utf-8", "replace"), keep_blank_values=True)
        return tipo, sorted([k, v] for k, v in pares if not CSRF_CAMPO.search(k))
    if tipo == "multipart/form-data":
        frontera = re.search(r'boundary=("?)([^";]+)\1', req.headers.get("content-type", ""))
        campos = []
        if frontera:
            for parte in crudo.split(b"--" + frontera.group(2).encode())[1:]:
                if parte.strip() in (b"", b"--"):
                    continue
                cab, _, contenido = parte.partition(b"\r\n\r\n")
                cab = cab.decode("utf-8", "replace")
                nombre = re.search(r'name="([^"]*)"', cab)
                fich = re.search(r'filename="([^"]*)"', cab)
                if not nombre or CSRF_CAMPO.search(nombre.group(1)):
                    continue
                contenido = contenido[:-2] if contenido.endswith(b"\r\n") else contenido
                v = (f"<fichero {fich.group(1)!r}, {len(contenido)} bytes>" if fich
                     else contenido.decode("utf-8", "replace"))
                campos.append([nombre.group(1), v])
        return tipo, sorted(campos)
    texto = crudo.decode("utf-8", "replace")
    if "json" in tipo:
        try:
            obj = json.loads(texto)
            if isinstance(obj, dict):
                obj = {k: v for k, v in obj.items() if not CSRF_CAMPO.search(k)}
            return tipo, obj
        except ValueError:
            pass
    return tipo, re.sub(r"[A-Za-z0-9]{64}", "X", texto)[:4000]


def normalizar(req, base, recurso=None):
    u = urllib.parse.urlparse(req.url)
    b = urllib.parse.urlparse(base)
    destino = u.path if u.netloc == b.netloc else f"{u.netloc}{u.path}"
    q = sorted((k, v) for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True) if not CSRF_CAMPO.search(k))
    tipo, c = cuerpo(req)
    return {"metodo": req.method, "url": destino + ("?" + urllib.parse.urlencode(q) if q else ""), "tipo": tipo,
            "cuerpo": c, "recurso": recurso or req.resource_type}


# ---------------------------------------------------------------- una pasada


def primer_nativo(est):
    """El confirm() o prompt() que pidió la confirmación (el alert que pueda salir después es la respuesta)."""
    return next((n for n in est["nativos"] if n.startswith(("confirm", "prompt"))), est["nativos"][0])


ENFOCADO = "e => e === document.activeElement || e.contains(document.activeElement)"
FOCO_EN_DIALOGO = """e => { const d = e.closest('dialog,[role=dialog],[role=alertdialog],.modal');
  return d ? d.contains(document.activeElement) : null; }"""


#: control negativo «campo»: cambia el valor de un campo visible que viaja en la petición. Prefiere el campo cuyo valor
#: actual está entre lo que A envió; si no, el primero con nombre del formulario del disparador. Devuelve su nombre.
ALTERAR = """(e, enviados) => {
  const ok = c => !/csrf|nonce|token/i.test(c.name || c.id || '') && c.offsetParent !== null
    && !['hidden','submit','button','file','checkbox','radio','image','reset','password'].includes((c.type||'').toLowerCase());
  const f = e.form || e.closest('form');
  const delForm = f ? [...f.querySelectorAll('input,textarea,select')].filter(ok) : [];
  const todos = [...document.querySelectorAll('input,textarea,select')].filter(ok);
  const c = [...delForm, ...todos].find(x => x.value && enviados.includes(String(x.value)))
    || delForm.find(x => x.name);
  if (!c) return null;
  if (c.tagName === 'SELECT') {
    const otra = [...c.options].find(o => o.value !== c.value);
    if (!otra) return null;
    c.value = otra.value;
  } else if (c.type === 'number') { c.value = String((Number(c.value) || 0) + 7); }
  else { c.value = (c.value || '') + 'NEG'; }
  c.dispatchEvent(new Event('input', {bubbles: true}));
  c.dispatchEvent(new Event('change', {bubbles: true}));
  return c.name || c.id || c.tagName.toLowerCase();
}"""


def valores_enviados(peticiones):
    """Los valores sueltos (texto) que viajaron en los cuerpos de A, para elegir qué campo alterar."""
    out = []

    def recorrer(x):
        if isinstance(x, dict):
            for v in x.values():
                recorrer(v)
        elif isinstance(x, list):
            for v in x:
                recorrer(v)
        elif x is not None and str(x).strip():
            out.append(str(x))
    for p in peticiones:
        recorrer(p.get("cuerpo"))
        q = urllib.parse.urlparse(p.get("url", "")).query
        out += [v for _, v in urllib.parse.parse_qsl(q) if v]
    return out


class TopeCaso(Exception):
    pass


def pasada(nav, m, caso, lado, modo):
    """modo «aceptar» o «cancelar». Devuelve {confirmacion, peticiones, durante_pasos, error, …}."""
    idioma = getattr(m, "IDIOMA", "es-ES")
    tema = {"claro": "light", "oscuro": "dark"}.get((getattr(m, "TEMAS", None) or ["claro"])[0], "light")
    ctx = nav.new_context(viewport={"width": 1440, "height": 900}, locale=idioma, color_scheme=tema)
    page = ctx.new_page()
    url = dict(m.paginas([caso["pagina"]])).get(caso["pagina"])
    est = {"armado": False, "peticiones": [], "durante_pasos": [], "nativos": [], "confirmacion": "ninguna",
           "pestanas_nuevas": 0}
    capturar = valor(caso, "capturar", lado, "envios")
    teclado = teclado_global or valor(caso, "modo", lado) == "teclado"
    tecla = valor(caso, "tecla_disparo", lado, "Enter")
    fin_caso = time.time() + tope_caso
    nth_b = caso.get("_nth_b")
    if not url:
        ctx.close()
        return {"error": f"la página «{caso['pagina']}» no está en el adaptador"}

    def ruta(r):
        req = r.request
        try:
            pag = req.frame.page
            principal = req.frame.parent_frame is None
        except Exception:  # noqa: BLE001
            # sin marco: o un service worker, o la primera navegación de una pestaña nueva (el marco aún no existe)
            pag, principal = (None, True) if req.is_navigation_request() else (page, False)
        nueva = pag is not page
        navegacion = req.is_navigation_request() and principal
        cortar, recurso = req.method not in SEGUROS, None
        if est["armado"] and capturar != "no_get":
            if nueva and navegacion:
                cortar, recurso = True, "pestaña nueva"
            elif navegacion and req.method in SEGUROS:
                cortar, recurso = True, "navegación"
            elif capturar == "todo" and req.resource_type in ("fetch", "xhr"):
                cortar = True
        elif nueva and navegacion and req.method in SEGUROS and not est["armado"]:
            cortar, recurso = True, "pestaña nueva (pasos previos)"
        if cortar:
            (est["peticiones"] if est["armado"] else est["durante_pasos"]).append(normalizar(req, m.BASE, recurso))
            r.abort()
        else:
            r.fallback()

    def dialogo(d):
        est["nativos"].append(f"{d.type}: {d.message[:160]}")
        if est["armado"] and modo == "aceptar" and d.type in ("confirm", "prompt"):
            d.accept()
        elif d.type == "alert" or d.type == "beforeunload":
            d.accept()
        else:
            d.dismiss()

    def nueva_pagina(p):
        est["pestanas_nuevas"] += 1
        p.on("dialog", dialogo)

    def mirar_tope():
        if time.time() > fin_caso:
            raise TopeCaso(f"más de {tope_caso:.0f} s en el caso (--tope-caso)")

    def pulsar(loc, que):
        if teclado:
            # un diálogo que entra con transición (Bootstrap: ~300 ms) se lleva el foco al terminar de abrirse: se
            # reintenta hasta 2 s antes de decir que el control no puede tener el foco
            for _ in range(10):
                loc.focus(timeout=5000)
                if loc.evaluate(ENFOCADO):
                    break
                page.wait_for_timeout(200)
            else:
                raise LookupError(f"{que} no puede tener el foco del teclado")
            page.keyboard.press(tecla)
        else:
            loc.click(timeout=5000)

    def paso(p):
        mirar_tope()
        if "clic" in p:
            pulsar(page.locator(p["clic"]).first, f"«{p['clic']}»")
        elif "rellenar" in p:
            page.locator(p["rellenar"]).first.fill(str(p.get("valor", "")), timeout=5000)
        elif "elegir" in p:
            page.locator(p["elegir"]).first.select_option(str(p.get("valor", "")), timeout=5000)
        elif "marcar" in p:
            page.locator(p["marcar"]).first.check(timeout=5000)
        elif "enfocar" in p:
            page.locator(p["enfocar"]).first.focus(timeout=5000)
        elif "tecla" in p:
            page.keyboard.press(p["tecla"])
        elif "ir" in p:
            destino = p["ir"]
            if destino.startswith(("/", "http")):
                destino_url = destino if destino.startswith("http") else m.BASE.rstrip("/") + destino
            else:
                destino_url = dict(m.paginas([destino])).get(destino)
                if not destino_url:
                    raise LookupError(f"«ir»: la página «{destino}» no está en el adaptador")
                arboles.preparar(m, page, destino, destino_url)
            page.goto(destino_url, wait_until="load", timeout=30000)
            try:
                page.wait_for_load_state("networkidle", timeout=5000)
            except Exception:  # noqa: BLE001
                pass
        elif "js" in p:
            page.evaluate(p["js"])
        elif "esperar" in p:
            pass
        page.wait_for_timeout(int(p.get("esperar", 300)))

    try:
        arboles.preparar(m, page, caso["pagina"], url)
        ctx.route("**/*", ruta)          # en el contexto: también corta lo que salga de una pestaña nueva
        page.on("dialog", dialogo)
        ctx.on("page", nueva_pagina)
        page.goto(url, wait_until="load", timeout=30000)
        try:
            page.wait_for_load_state("networkidle", timeout=5000)
        except Exception:  # noqa: BLE001 — una página que sondea sin parar nunca queda en reposo
            pass
        page.wait_for_timeout(300)
        for p in lista(valor(caso, "antes", lado)):
            paso(p)
        est["armado"] = True
        disparos = lista(valor(caso, "disparar", lado))
        for i, sel in enumerate(disparos):
            mirar_tope()
            if isinstance(sel, dict):
                paso(sel)
                continue
            loc = page.locator(sel)
            n = loc.count()
            if i == len(disparos) - 1:
                est["n_disparador"] = n
            if not n:
                raise LookupError(f"no está el disparador «{sel}»")
            ultimo_b = lado == "b" and i == len(disparos) - 1
            elegido = loc.nth(nth_b) if (nth_b is not None and ultimo_b) else loc.first
            if caso.get("_alterar_b") and ultimo_b:
                est["campo_alterado"] = elegido.evaluate(ALTERAR, caso.get("_valores_a", []))
                if not est["campo_alterado"]:
                    raise LookupError("control negativo: no hay un campo visible que alterar junto al disparador")
            pulsar(elegido, f"el disparador «{sel}»")
            page.wait_for_timeout(400)
        confirmar = lista(valor(caso, "confirmar", lado))
        fin = time.time() + 2.0
        visto = None
        while confirmar and not visto and time.time() < fin and not est["peticiones"]:
            visto = next((s for s in confirmar if page.locator(s).first.is_visible()), None)
            if not visto:
                page.wait_for_timeout(100)
        if visto:
            est["confirmacion"] = f"propia ({visto})"
            boton = page.locator(visto).first
            if teclado:
                page.wait_for_timeout(500)          # que termine la transición de entrada del diálogo
                est["foco_en_dialogo"] = boton.evaluate(FOCO_EN_DIALOGO)
            if modo == "aceptar":
                pulsar(boton, f"el botón de confirmar «{visto}»")
            else:
                page.keyboard.press("Escape")
                page.wait_for_timeout(400)
                if boton.is_visible():
                    est["confirmacion"] += " · Escape NO la cierra"
        elif est["nativos"]:
            est["confirmacion"] = "nativa: " + primer_nativo(est)
        espera = int(valor(caso, "esperar_ms", lado, esperar_defecto))
        fin = time.time() + espera / 1000
        while time.time() < fin and (modo == "cancelar" or not est["peticiones"]):
            page.wait_for_timeout(100)
        if est["confirmacion"] == "ninguna" and est["nativos"]:
            est["confirmacion"] = "nativa: " + primer_nativo(est)
        page.wait_for_timeout(200)       # por si sale más de una
    except Exception as e:  # noqa: BLE001
        est["error"] = f"{type(e).__name__}: {str(e).splitlines()[0][:200] if str(e) else ''}"
    finally:
        ctx.close()
    est.pop("armado")
    return est


def comparar_peticiones(pa, pb):
    """Lista de diferencias legibles entre lo que envía A y lo que envía B (vacía si es lo mismo)."""
    dif = []
    if len(pa) != len(pb):
        dif.append(f"número de peticiones: A {len(pa)} · B {len(pb)}")
    for i, (x, y) in enumerate(zip(pa, pb)):
        pre = f"[{i + 1}] " if max(len(pa), len(pb)) > 1 else ""
        for k in ("metodo", "url", "tipo"):
            if x[k] != y[k]:
                dif.append(f"{pre}{k}: A {x[k]} · B {y[k]}")
        if x.get("recurso") in ("pestaña nueva", "navegación") or y.get("recurso") in ("pestaña nueva", "navegación"):
            if x.get("recurso") != y.get("recurso"):
                dif.append(f"{pre}cómo sale: A {x.get('recurso')} · B {y.get('recurso')}")
        cx, cy = x["cuerpo"], y["cuerpo"]
        if cx == cy:
            continue
        if isinstance(cx, list) and isinstance(cy, list):
            sa, sb = [tuple(p) for p in cx], [tuple(p) for p in cy]
            solo_a = [p for p in sa if p not in sb]
            solo_b = [p for p in sb if p not in sa]
            for k, v in solo_a[:10]:
                dif.append(f"{pre}campo solo en A: {k}={v[:80]!r}")
            for k, v in solo_b[:10]:
                dif.append(f"{pre}campo solo en B: {k}={v[:80]!r}")
            if len(solo_a) > 10 or len(solo_b) > 10:
                dif.append(f"{pre}en total: {len(solo_a)} campos solo en A y {len(solo_b)} solo en B")
            if not solo_a and not solo_b:
                dif.append(f"{pre}mismos campos, distinto número de repeticiones ({len(sa)} frente a {len(sb)})")
        elif isinstance(cx, dict) and isinstance(cy, dict):
            for k in sorted(set(cx) | set(cy)):
                if cx.get(k) != cy.get(k):
                    dif.append(f"{pre}JSON {k}: A {json.dumps(cx.get(k), ensure_ascii=False)[:80]} · "
                               f"B {json.dumps(cy.get(k), ensure_ascii=False)[:80]}")
        else:
            dif.append(f"{pre}cuerpo: A {json.dumps(cx, ensure_ascii=False)[:120]} · B {json.dumps(cy, ensure_ascii=False)[:120]}")
    return dif


fin_global = None


def probar(lote, mods, con_cancelar=True):
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for caso in lote:
            r = {"id": caso["id"], "pagina": caso["pagina"]}
            if time.time() > fin_global:
                r["sin_medir"] = f"tope global de {tope:.0f} s"
                for lado in "ab":
                    r[lado] = {"aceptar": {"error": f"sin medir (tope global de {tope:.0f} s)"}}
                out.append(r)
                continue
            t0 = time.time()
            for lado, m in zip("ab", mods):
                r[lado] = {"aceptar": pasada(nav, m, caso, lado, "aceptar")}
                if cancelar and con_cancelar:
                    r[lado]["cancelar"] = pasada(nav, m, caso, lado, "cancelar")
            out.append(r)
            with cerrojo:
                hechos_n[0] += 1
                print(f"  [{hechos_n[0]}] {caso['id']} ({time.time() - t0:.1f} s)", flush=True)
        nav.close()
    return out


def en_paralelo(lista_casos, mods, **kw):
    partes = [lista_casos[i::paralelo] for i in range(paralelo)]
    with ThreadPoolExecutor(paralelo) as ex:
        return {r["id"]: r for parte in ex.map(lambda p: probar(p, mods, **kw), [p for p in partes if p]) for r in parte}


def es_tipo(est):
    c = est.get("confirmacion", "ninguna")
    return "directa" if c == "ninguna" else ("confirmación propia" if c.startswith("propia") else "confirmación nativa")


def veredicto(r):
    a, b = r["a"]["aceptar"], r["b"]["aceptar"]
    motivos = [f"{l.upper()}: {x['error']}" for l, x in (("a", a), ("b", b)) if x.get("error")]
    if motivos:
        foco = lambda x: "foco del teclado" in (x.get("error") or "")
        if foco(a) and not b.get("error"):
            motivos.append("con el teclado, B se activa y A no (mejora)")
        elif foco(b) and not a.get("error"):
            motivos.append("B YA NO SE ACTIVA CON EL TECLADO (A sí)")
        return "no disparado", motivos
    previos = comparar_peticiones(a.get("durante_pasos", []), b.get("durante_pasos", []))
    previos = [f"pasos previos: {d}" for d in previos]
    if not a["peticiones"] and not b["peticiones"]:
        if previos:
            return "distinto", previos + ["al disparar no salió nada en ninguno de los dos"]
        return "no disparado", [f"no salió ninguna petición en ninguno de los dos (confirmación A: {a['confirmacion']}; "
                                f"B: {b['confirmacion']})"]
    dif = comparar_peticiones(a["peticiones"], b["peticiones"]) + previos
    return ("idéntico" if not dif else "distinto"), dif


# ---------------------------------------------------------------- principal

inicio = time.time()
fin_global = inicio + tope
cerrojo = threading.Lock()
hechos_n = [0]
carpeta_commit = sha = None
negativos = []
if commit:
    sha, carpeta_commit = arboles.extraer_commit(repo, commit, tmp=tmp)
    env_a = arboles.variables_de_commit(ruta, repo, carpeta_commit, env_a)
    print(f"commit {sha[:8]} extraído en {carpeta_commit}", flush=True)
try:
    a = arboles.cargar_adaptador(ruta, env_a, "adaptador_a")
    b = arboles.cargar_adaptador(ruta, env_b, "adaptador_b")
    if a.BASE == b.BASE:
        _salir(2, "Las dos configuraciones apuntan al mismo puerto: pon BASE distinta en --env-a y --env-b.")
    _arrancar(a)
    try:
        _arrancar(b)
        try:
            print(f"A: {getattr(a, 'RAIZ', a.BASE)}" + (f" (commit {sha[:8]})" if sha else ""))
            print(f"B: {getattr(b, 'RAIZ', b.BASE)}")
            print(f"{len(casos)} casos, {paralelo} navegadores; todo lo que no es GET se corta, y tras disparar también "
                  f"las navegaciones y las pestañas nuevas" + (" · con el TECLADO" if teclado_global else ""), flush=True)
            hechos = en_paralelo(casos, [a, b])
            # controles negativos automáticos, en casos idénticos: (1) B pulsa el 2.º elemento del disparador;
            # (2) B cambia el primer campo visible del formulario del disparador antes de pulsarlo
            if n_negativos > 0:
                por_elemento, por_campo = [], []
                vistas = set()
                for c in casos:
                    r = hechos[c["id"]]
                    if c.get("negativo") or r.get("sin_medir"):
                        continue
                    v, _ = veredicto(r)
                    disp = lista(valor(c, "disparar", "b"))
                    if v != "idéntico" or not disp or not isinstance(disp[-1], str):
                        continue
                    if (r["b"]["aceptar"].get("n_disparador") or 0) > 1 and c["pagina"] not in vistas:
                        por_elemento.append(dict(c, id=f"NEG auto: {c['id']} (B pulsa el 2.º «{disp[-1][:40]}»)",
                                                 negativo=True, _auto="elemento", _nth_b=1))
                        vistas.add(c["pagina"])
                    elif valores_enviados(r["a"]["aceptar"].get("peticiones", [])):
                        por_campo.append(dict(c, id=f"NEG auto: {c['id']} (B cambia un campo antes de enviar)",
                                              negativo=True, _auto="campo", _alterar_b=True,
                                              _valores_a=valores_enviados(r["a"]["aceptar"]["peticiones"])))
                candidatos = por_elemento + por_campo
                hechos_neg = {}
                pendientes = candidatos[:]
                while pendientes and sum(1 for x in hechos_neg.values() if veredicto(x)[0] == "distinto") < n_negativos \
                        and time.time() < fin_global:
                    tanda, pendientes = pendientes[:n_negativos], pendientes[n_negativos:]
                    print(f"controles negativos: probando {len(tanda)}…", flush=True)
                    hechos_neg.update(en_paralelo(tanda, [a, b], con_cancelar=False))
                negativos = [(c, hechos_neg[c["id"]]) for c in candidatos if c["id"] in hechos_neg]
        finally:
            b.parar()
    finally:
        a.parar()
finally:
    if carpeta_commit:
        arboles.borrar(carpeta_commit)

resultados = []
for caso in casos:
    r = hechos[caso["id"]]
    r["veredicto"], r["diferencias"] = veredicto(r)
    r["negativo"] = bool(caso.get("negativo"))
    r["notas"] = []
    for l in "ab":
        dp = r[l]["aceptar"].get("durante_pasos") or []
        if dp:
            r["notas"].append(f"nota: los pasos previos de {l.upper()} enviaron {len(dp)} (cortadas)")
        if r[l]["aceptar"].get("pestanas_nuevas"):
            r["notas"].append(f"nota: {l.upper()} abrió {r[l]['aceptar']['pestanas_nuevas']} pestaña(s) nueva(s)")
        if r[l]["aceptar"].get("foco_en_dialogo") is False:
            r["notas"].append(f"nota: en {l.upper()} el foco no estaba dentro del diálogo de confirmación al abrirse")
    ta, tb = es_tipo(r["a"]["aceptar"]), es_tipo(r["b"]["aceptar"])
    r["tipo"] = {"a": ta, "b": tb}
    if r["veredicto"] != "no disparado":
        if ta != "directa" and tb == "directa":
            r["notas"].append("B YA NO PIDE CONFIRMACIÓN (A sí)")
        elif ta == "directa" and tb != "directa":
            r["notas"].append("B pide una confirmación que A no pedía")
        if caso.get("directa") and (ta != "directa" or tb != "directa"):
            r["notas"].append("declarada «directa», pero pide confirmación")
    if cancelar:
        al = {}
        for l in "ab":
            c = r[l].get("cancelar", {})
            n = len(c.get("peticiones", []))
            tipo = es_tipo(r[l]["aceptar"])
            if r.get("sin_medir"):
                estado = "sin medir"
            elif c.get("error"):
                estado = "error"
            elif tipo == "directa":
                estado = "directa"          # sin confirmación: que salga algo es lo esperado
            else:
                estado = "bien" if n == 0 else "SALE ALGO"
            al[l] = {"peticiones": n, "error": c.get("error"), "tipo": tipo, "estado": estado}
        r["al_cancelar"] = al
    resultados.append(r)

res_neg = []
for c, r in negativos:
    v, dif = veredicto(r)
    res_neg.append({"id": c["id"], "pagina": c["pagina"], "veredicto": v, "diferencias": dif,
                    "sirve": v == "distinto", "como": c.get("_auto"),
                    "campo_alterado": r["b"]["aceptar"].get("campo_alterado")})
declarados_neg = [r for r in resultados if r["negativo"]]
normales = [r for r in resultados if not r["negativo"]]
neg_ok = sum(r["veredicto"] == "distinto" for r in declarados_neg) + sum(x["sirve"] for x in res_neg)

cuenta = {v: sum(r["veredicto"] == v for r in normales) for v in ("idéntico", "distinto", "no disparado")}
cuenta["controles_negativos_distintos"] = neg_ok
cuenta["controles_negativos_probados"] = len(declarados_neg) + len(res_neg)
lineas = [f"# Envío de lo confirmado: A frente a B", "",
          f"- A: `{getattr(a, 'RAIZ', a.BASE)}`" + (f" (commit `{sha[:8]}`)" if sha else ""),
          f"- B: `{getattr(b, 'RAIZ', b.BASE)}`",
          f"- {len(normales)} casos: **{cuenta['idéntico']} idénticos**, {cuenta['distinto']} distintos, "
          f"{cuenta['no disparado']} no disparados · {time.time() - inicio:.0f} s"
          + (" · disparados con el TECLADO" if teclado_global else ""),
          f"- controles negativos: **{neg_ok} de {cuenta['controles_negativos_probados']} salen distintos**"
          + ("" if neg_ok else " · NINGÚN control negativo salió distinto: nada prueba que la herramienta distinga; "
             "los «idénticos» no valen hasta que uno salga (añade uno con \"negativo\": true)"), "",
          "| Caso | Veredicto | Lo enviado (A) | Confirmación A · B | Diferencia o motivo |", "|---|---|---|---|---|"]


def fila(r):
    pa = r["a"]["aceptar"].get("peticiones") or []
    env = "; ".join(f"{p['metodo']} {p['url']}" + (f" ({p['recurso']})" if p.get("recurso") in ("pestaña nueva", "navegación") else "")
                    + (f" ({len(p['cuerpo'])} campos)" if isinstance(p["cuerpo"], list) and p["cuerpo"] else "")
                    for p in pa) or "—"
    conf = f"{r['a']['aceptar'].get('confirmacion', '?')[:40]} · {r['b']['aceptar'].get('confirmacion', '?')[:40]}"
    dif = "<br>".join(r["diferencias"] + r["notas"]) or "—"
    return f"| {r['id']} | {r['veredicto']} | {env} | {conf} | {dif} |".replace("\n", " ")


for r in normales:
    lineas.append(fila(r))
if declarados_neg or res_neg:
    lineas += ["", "Controles negativos (deben salir DISTINTOS):", "",
               "| Control | Veredicto | ¿Sirve? | Diferencia |", "|---|---|---|---|"]
    for r in declarados_neg:
        lineas.append(f"| {r['id']} (escrito) | {r['veredicto']} | {'sí' if r['veredicto'] == 'distinto' else 'NO'} | "
                      f"{'<br>'.join(r['diferencias'])[:300] or '—'} |")
    for x in res_neg:
        motivo = ""
        if not x["sirve"] and x["veredicto"] == "idéntico":
            motivo = (" (los dos elementos envían lo mismo: no vale de control)" if x["como"] == "elemento" else
                      f" (el campo «{x['campo_alterado']}» no viaja en la petición: no vale de control)")
        elif not x["sirve"]:
            motivo = f" ({x['veredicto']}: no vale de control)"
        if x["como"] == "campo" and x["campo_alterado"]:
            x["diferencias"] = [f"B cambió el campo «{x['campo_alterado']}»"] + x["diferencias"]
        lineas.append(f"| {x['id']} (automático) | {x['veredicto']} | {'sí' if x['sirve'] else 'no' + motivo} | "
                      f"{'<br>'.join(x['diferencias'])[:300] or '—'} |")
elif n_negativos > 0:
    lineas += ["", "Controles negativos: no se pudo construir ninguno (ningún caso idéntico tiene un disparador que case "
               "con más de un elemento). Escribe uno con \"negativo\": true."]
else:
    lineas += ["", "Controles negativos: quitados (--negativos 0). Nada prueba que la herramienta distinga."]
if cancelar:
    lineas += ["", "Al cancelar (con confirmación debe salir 0; las acciones directas envían al disparar, y es lo esperado):", ""]
    for r in normales:
        al = r["al_cancelar"]
        partes = []
        for l in "ab":
            x = al[l]
            partes.append(f"{l.upper()} {x['peticiones']} ({x['tipo']}{', ' + x['error'] if x['error'] else ''})")
        estados = {al["a"]["estado"], al["b"]["estado"]}
        marca = ("  ← SALE ALGO" if "SALE ALGO" in estados else
                 "  ← B YA NO PIDE CONFIRMACIÓN" if al["a"]["tipo"] != "directa" and al["b"]["tipo"] == "directa" else
                 "  (directa: se espera que salga)" if estados == {"directa"} else
                 "  ← error" if "error" in estados else "")
        lineas.append(f"- {r['id']}: {' · '.join(partes)}{marca}")
texto = "\n".join(lineas)
print(texto)
if salida:
    Path(salida).write_text(json.dumps({"a": {"raiz": str(getattr(a, "RAIZ", "")), "base": a.BASE, "commit": sha},
                                        "b": {"raiz": str(getattr(b, "RAIZ", "")), "base": b.BASE},
                                        "cuenta": cuenta, "casos": resultados, "controles_negativos": res_neg,
                                        "teclado": teclado_global, "segundos": round(time.time() - inicio)},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
    Path(salida).with_suffix(".md").write_text(texto + "\n", encoding="utf-8")
# código de salida: 3 si algo no se comparó (casos no disparados o sin medir) o ningún control negativo salió
# distinto (los «idénticos» no valen); 1 si algo difiere o empeora; 0 si no
_neg_mal = not neg_ok and (n_negativos > 0 or bool(declarados_neg))
_sin = cuenta["no disparado"] + sum(1 for r in normales if r.get("sin_medir"))
if _sin or _neg_mal:
    # el mensaje nombra solo lo que pasó: «casos sin disparar» solo si los hay
    print("Código de salida 3: " + "; ".join(
        ([f"ningún control negativo salió distinto: nada prueba que la herramienta distinga, así que los «idénticos» no "
          f"valen" + (" (aun así hay casos distintos: míralos)" if cuenta["distinto"] else "")] if _neg_mal else [])
        + ([f"hay {_sin} casos sin disparar o sin medir: no cuentan como idénticos"] if _sin else [])) + ".", flush=True)
    sys.exit(3)
_peor = (cuenta["distinto"] or any("B YA NO" in x for r in normales for x in r["notas"] + r["diferencias"])
         or any(x.get("estado") == "SALE ALGO" for r in normales for x in (r.get("al_cancelar") or {}).values()))
sys.exit(1 if _peor else 0)
