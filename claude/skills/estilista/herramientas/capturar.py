"""Capturas para comparar el antes y el después de un cambio de estilo.

Uso:
  capturar.py carpeta --adaptador adaptador.py [opciones] [patrón ...]
  capturar.py carpeta [opciones] --urls URL [URL ...]

Opciones:
  --sin-animaciones   apaga transiciones y animaciones CSS al cargar: el estado final, igual en las dos versiones.
                      Úsalo para comparar píxel a píxel; sin él, una transición a medias parece un cambio.
  --entera            la página completa, no solo el primer pantallazo (listados, cuadros de mando largos, barras
                      pegajosas a mitad de página). Más lento y más pesado: úsalo en las pantallas que lo necesitan.
  --solo claro,oscuro,movil   qué variantes (por defecto las tres). «--solo anchos» con --anchos: solo el barrido.
  --altos auto|LISTA  altos de ventana de las variantes de escritorio (claro, oscuro) y del barrido de anchos (por
                      defecto 900). «auto»: 900, 600 y los dos lados de cada corte de alto de las media queries de las
                      páginas pedidas (la unión; revisor-ux/herramientas/anchos.py). Todo alto distinto de 900 lleva su sufijo: <nombre>__claro__alto600.png,
                      <nombre>__ancho992x600.png. Las ventanas bajas sacan rebotes que a 900 no se ven (un menú
                      plegado que no cabe, una barra fija que tapa medio formulario). El móvil sigue a 390×844.
  --paralelo N        reparte las capturas entre N navegadores (por defecto 4). El servidor se arranca una vez.
  --reloj ISO         fija la hora del navegador (p. ej. 2026-11-29T10:00:00): un reloj en la barra o un «hace 5 min»
                      no cambian entre el antes y el después. Úsalo siempre al consolidar.
  --esperar MS        espera tras cargar (por defecto 700).
  --listo SELECTOR    además, espera a que aparezca ese elemento.
  --css REGLAS        inyecta esas reglas CSS antes de capturar (una variante sin tocar el código).
  --sin X             además de cada captura normal, otra «sin X» con X quitado por JavaScript antes de capturar:
                      X es un atributo de <body> o <html> (p. ej. data-vidrio). Da el antes y el después de una pieza
                      con un solo código: <nombre>__<variante>__sin.png. Sirve para enseñar el efecto de un
                      interruptor sin recapturar el original.
  --abrir modales,menus,avisos
                      además, en cada página y variante de escritorio (claro, oscuro), abre una a una las piezas que
                      no se ven al cargar y captura cada una abierta (el pantallazo, no la página entera):
                        modales: los .modal de Bootstrap (con el disparador [data-bs-toggle=modal] si lo hay, para
                                 que se rellene como al pulsarlo) y los <dialog>;
                        menus:   los disparadores [data-bs-toggle=dropdown] visibles y los [popover] nativos;
                        avisos:  los .toast (sin ocultarse solos) y los [data-bs-toggle=popover].
                      Bootstrap 5 (window.bootstrap), Bootstrap 4 (jQuery), un clic en el disparador o, si no hay
                      nada de eso (Bootstrap empaquetado como módulo y abierto desde Alpine o Vue),
                      «a mano»: el modal con su clase .show y **el velo oscuro** (.modal-backdrop de la hoja del
                      proyecto; si la hoja no lo pinta, uno negro al 50 %). La salida dice cuántos se abrieron así.
                      Cada una sale como <nombre>__<variante>__modal-<id>.png (menu-…, aviso-…), más su recorte solo
                      (…__pieza.png: el contenido del modal, el menú, el aviso), y se cierra antes de la siguiente
                      (si no se cierra, se recarga la página). Compara los __pieza.png para que no cuente lo que
                      cambia detrás.
  --abrir-max N       como mucho N piezas de cada tipo por página (por defecto 12).
  --enfocar N         en cada variante de escritorio (y dentro de cada modal abierto con --abrir) pulsa Tab N veces y
                      recorta cada control enfocado con su anillo: <nombre>__<variante>__foco-<k>.png, más _foco.json
                      (control, :focus-visible, outline, sombra). --enfocar-sel SELECTOR enfoca los que casen.
  --anchos auto|LISTA barrido de anchos en el tema principal: <nombre>__ancho<W>.png (alto 900). Con una lista
                      («861,992,390»), esos anchos. Con «auto», en cada página lee los puntos de corte de las media
                      queries de las hojas que sirve (min-width, max-width, width <= …, en px o em) y captura cada
                      corte −1 y +1 px, más 390 y 1280; la lista de cada página queda en <carpeta>/anchos.json. Las
                      hojas de otro origen sin CORS no se pueden leer: se dice. Para saber QUÉ se sale de una barra
                      fija a cada ancho, usa revisor-ux/herramientas/barra.py.
  --tope S            tope global en segundos (3600): lo que quede sin capturar va a fallos.txt.
  --tope-pagina S     tope de cada carga y acción en el navegador (40).
  --colgado S         si nada avanza en S segundos (160), el vigilante corta: escribe en fallos.txt la captura que se
                      quedó colgada y las que faltaban, y sale con código 4. Empieza a contar cuando el servidor del
                      adaptador ya está arriba.
  Abrir piezas, enfocar y --altos auto usan revisor-ux/herramientas (piezas.py y anchos.py): las dos skills van juntas.

Cada página en claro y oscuro (1440x900) y en móvil (390x844, en el tema principal); con TEMAS en el adaptador,
solo esos: <nombre>__claro.png, __oscuro.png, __movil.png.
Después, los ESTADOS del adaptador (pantallas con una acción o una preferencia guardada: un menú abierto, una pestaña,
la barra plegada, el ratón encima). Cada estado: (nombre, página, esquema, ancho, alto, js_al_cargar, acción(page)),
con None en lo que no haga falta. Se capturan siempre que su página entre en los patrones.
El idioma del navegador sale de IDIOMA en el adaptador (por defecto es-ES).

Si una captura o un estado falla (la acción no encuentra su elemento, la página da error), se anota y se sigue con
el resto: la tanda no se aborta. Los fallos salen al final y en <carpeta>/fallos.txt, y el código de salida es 3.
"""
import fnmatch
import importlib.util
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", line_buffering=True)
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

if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)

from playwright.sync_api import sync_playwright  # noqa: E402

SIN_ANIMACIONES = ("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');"
                   "s.textContent='*,*::before,*::after{transition:none!important;animation:none!important;"
                   "caret-color:transparent!important}';document.head.appendChild(s)})")
CONFIGS = {"claro": ("light", 1440, 900), "oscuro": ("dark", 1440, 900), "movil": ("light", 390, 844)}

args = sys.argv[1:]
if len(args) < 2:
    _salir(2, __doc__)
carpeta = Path(args.pop(0))
carpeta.mkdir(parents=True, exist_ok=True)


def opcion(nombre, por_defecto=None):
    if nombre in args:
        i = args.index(nombre)
        if i + 1 >= len(args):
            _salir(2, f"{nombre} necesita un valor")
        valor = args[i + 1]
        del args[i:i + 2]
        return valor
    return por_defecto


def bandera(nombre):
    if nombre in args:
        args.remove(nombre)
        return True
    return False


quietas = bandera("--sin-animaciones")
entera = bandera("--entera")
solo_pedido = opcion("--solo")
paralelo = max(1, int(opcion("--paralelo", "4")))
quitar = opcion("--sin")
reloj = opcion("--reloj")
espera = int(opcion("--esperar", "700"))
listo = opcion("--listo")
css_variante = opcion("--css")
abrir = [x.strip() for x in (opcion("--abrir") or "").split(",") if x.strip()]
abrir_max = int(opcion("--abrir-max", "12"))
anchos_pedido = opcion("--anchos")
altos_op = opcion("--altos", "900")
if altos_op == "auto":
    altos = None              # se calculan al abrir las páginas: 900, 600 y los cortes de alto (anchos.py del revisor)
else:
    try:
        altos = [int(x) for x in altos_op.split(",") if x.strip()]
    except ValueError:
        _salir(2, "--altos espera «auto» o una lista de enteros separados por comas (900,600)")
    if not altos:
        _salir(2, "--altos: la lista está vacía")
enfocar_n = int(opcion("--enfocar", "0"))
enfocar_sel = opcion("--enfocar-sel")
tope = float(opcion("--tope", "3600"))
tope_pagina = float(opcion("--tope-pagina", "40"))
colgado = float(opcion("--colgado", "160"))
for x in abrir:
    if x not in ("modales", "menus", "avisos"):
        _salir(2, f"--abrir: «{x}» no es modales, menus ni avisos")

adaptador = None
if not args:
    _salir(2, __doc__)
if args[0] == "--adaptador":
    spec = importlib.util.spec_from_file_location("adaptador_proyecto", Path(args[1]).resolve())
    adaptador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adaptador)
    paginas = adaptador.paginas(args[2:])
elif args[0] == "--urls":
    paginas = [(u.rstrip("/").rsplit("/", 1)[-1] or "inicio", u) for u in args[1:]]
else:
    _salir(2, __doc__)
urls = dict(paginas)
# TEMAS del adaptador: una aplicación solo oscura no se captura en claro (saldría igual); el móvil, en el principal
temas = [x for x in (getattr(adaptador, "TEMAS", None) or ["claro", "oscuro"]) if x in ("claro", "oscuro")] if adaptador else ["claro", "oscuro"]
temas = temas or ["claro"]
CONFIGS["movil"] = (CONFIGS[temas[0]][0], 390, 844)
solo = solo_pedido.split(",") if solo_pedido else temas + ["movil"]
solo_variantes = [s for s in solo if s != "anchos"]
estados = [e for e in getattr(adaptador, "ESTADOS", []) if e[1] in urls]
idioma = getattr(adaptador, "IDIOMA", "es-ES") if adaptador else "es-ES"
# qué se está sirviendo: si la copia no se señala bien, se capturaría el original dos veces y saldría un falso «0»
origen = next((getattr(adaptador, a) for a in ("RAIZ", "QA", "BASE") if adaptador and hasattr(adaptador, a)), None)
if origen:
    print(f"origen servido: {origen}", flush=True)

# cada tarea: (página, esquema, ancho, alto, url, destino, js, acción, clase)
#   clase: «pagina» (variante normal, admite --sin y --abrir), «estado» o «ancho»
tareas = []


def tareas_de_variantes(altos):
    for config in solo_variantes:
        esquema, ancho, alto0 = CONFIGS[config]
        for alto in (altos if config != "movil" else [alto0]):
            sufijo = "" if (config == "movil" or alto == 900) else f"__alto{alto}"
            for nombre, url in paginas:
                tareas.append((nombre, esquema, ancho, alto, url, carpeta / f"{nombre}__{config}{sufijo}.png", None, None,
                               "pagina" if config != "movil" else "movil"))
    for nombre, pagina, esquema, ancho, alto, js, accion in estados:
        tareas.append((pagina, esquema, ancho, alto, urls[pagina], carpeta / f"{nombre}.png", js, accion, "estado"))


if altos is not None:
    tareas_de_variantes(altos)


def _preparar(page, nombre, url):
    """Llama a preparar() del adaptador. Si acepta más argumentos, le pasa el nombre y la URL de la página: así puede
    poner una sesión distinta a cada una (anónima, sin usuario, otro escenario)."""
    if not (adaptador and hasattr(adaptador, "preparar")):
        return
    import inspect
    try:
        n = len(inspect.signature(adaptador.preparar).parameters)
    except (TypeError, ValueError):
        n = 1
    adaptador.preparar(page, *((nombre, url)[:max(0, n - 1)]))


QUITAR_JS = "(a) => { document.body.removeAttribute(a); document.documentElement.removeAttribute(a); }"

# ── herramientas del revisor ────────────────────────────────────────────────
# Abrir piezas y enfocar (piezas.py) y los cortes de alto (anchos.py) viven en revisor-ux/herramientas: las skills
# estilista y revisor-ux se instalan juntas. Se cargan por su ruta, sin tocar sys.path, porque las dos skills tienen
# ficheros con el mismo nombre (capturar.py, comparar.py).
_cargadas = {}


def herramienta_del_revisor(nombre):
    if nombre in _cargadas:
        return _cargadas[nombre]
    aqui = Path(__file__).resolve().parent                       # …/skills/estilista/herramientas
    candidatas = []
    if os.environ.get("REVISOR_UX_HERRAMIENTAS"):
        candidatas.append(Path(os.environ["REVISOR_UX_HERRAMIENTAS"]))
    candidatas += [aqui.parents[1] / "revisor-ux" / "herramientas", aqui.parents[1] / "revisor_ux" / "herramientas"]
    for c in candidatas:
        f = c / f"{nombre}.py"
        if f.is_file():
            spec = importlib.util.spec_from_file_location(f"revisor_ux_{nombre}", f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _cargadas[nombre] = mod
            return mod
    _salir(2, f"capturar.py necesita revisor-ux/herramientas/{nombre}.py (las skills estilista y revisor-ux se instalan "
             f"juntas) y no lo encuentra en: {', '.join(map(str, candidatas))}. Si está en otro sitio, dalo con la "
             f"variable REVISOR_UX_HERRAMIENTAS.")


def enfocar(*a, **k):
    return herramienta_del_revisor("piezas").enfocar(*a, **k)


def abrir_piezas(*a, **k):
    return herramienta_del_revisor("piezas").abrir_piezas(*a, **k)


if abrir or enfocar_n or enfocar_sel or altos is None:
    herramienta_del_revisor("piezas")                            # si falta, se dice ya, no a mitad de la tanda

# ── anchos ──────────────────────────────────────────────────────────────────
CORTES = r"""() => {
  const cortes = new Set(), sin_leer = [];
  const px = (v, u) => u === 'em' || u === 'rem' ? v * 16 : v;
  const leer = (reglas) => {
    for (const r of reglas) {
      const texto = r.media ? r.media.mediaText : (r.conditionText || '');
      if (texto) {
        for (const m of texto.matchAll(/(?:min|max)-width\s*:\s*([\d.]+)(px|em|rem)/g)) cortes.add(Math.round(px(+m[1], m[2])));
        for (const m of texto.matchAll(/width\s*[<>]=?\s*([\d.]+)(px|em|rem)/g)) cortes.add(Math.round(px(+m[1], m[2])));
        for (const m of texto.matchAll(/([\d.]+)(px|em|rem)\s*[<>]=?\s*width/g)) cortes.add(Math.round(px(+m[1], m[2])));
      }
      if (r.cssRules) leer(r.cssRules);
      if (r.styleSheet) { try { leer(r.styleSheet.cssRules); } catch (e) { sin_leer.push(r.href); } }
    }
  };
  for (const h of document.styleSheets) { try { leer(h.cssRules); } catch (e) { sin_leer.push(h.href); } }
  return {cortes: [...cortes].sort((a, b) => a - b), sin_leer};
}"""


def anchos_de(cortes):
    return sorted({w for c in cortes for w in (c - 1, c + 1)} | {390, 1280})


def nuevo_contexto(nav, esquema, ancho, alto, js):
    ctx = nav.new_context(color_scheme=esquema, viewport={"width": ancho, "height": alto}, locale=idioma)
    if quietas:
        ctx.add_init_script(SIN_ANIMACIONES)
    if js:
        ctx.add_init_script(js)
    return ctx


def _estado_esperado(nombre):
    """El estado que el adaptador declara para la página en ESTADOS_ESPERADOS, o None. Copia de
    revisor-ux/herramientas/comun_navegador.py:estado_esperado (mismo criterio en todas las herramientas): las claves
    aceptan patrones de fnmatch («errores__*»); gana el nombre exacto y, si no, el patrón más largo."""
    ee = (getattr(adaptador, "ESTADOS_ESPERADOS", None) or {}) if adaptador else {}
    casan = [p for p in ee if p == nombre or fnmatch.fnmatchcase(nombre or "", p)]
    return ee[max(casan, key=lambda p: (p == nombre, len(p)))] if casan else None


def cargar(page, nombre, url, destino, avisos):
    page.set_default_timeout(tope_pagina * 1000)
    if reloj:
        page.clock.set_fixed_time(reloj)
    _preparar(page, nombre, url)
    try:
        resp = page.goto(url, wait_until="networkidle", timeout=max(20000, tope_pagina * 1000))
    except Exception as e:   # una página que no termina de cargar se captura igual, y se dice
        # pero si no llegó a cargar (puerto cerrado, DNS, conexión rechazada), lo que hay es la página de error del
        # navegador: eso no es una captura de la aplicación, es un fallo
        if "net::ERR_" in str(e):
            raise RuntimeError(f"NO CAPTURADA: el servidor no respondió ({str(e).split('net::')[1].split()[0]}) en {url}")
        avisos.append(f"aviso: {destino.name}: {e.__class__.__name__}")
    else:
        if resp is not None and resp.status >= 400 and resp.status != _estado_esperado(nombre):
            raise RuntimeError(f"NO CAPTURADA: {url} respondió {resp.status}; una página de error no es la pantalla pedida "
                               f"(si se quiere capturar, decláralo en ESTADOS_ESPERADOS del adaptador)")
    if listo:
        try:
            page.wait_for_selector(listo, timeout=15000)
        except Exception:  # noqa: BLE001
            avisos.append(f"aviso: {destino.name}: no apareció {listo}")
    if css_variante:
        page.add_style_tag(content=css_variante)
    page.wait_for_timeout(espera)


class _Vigilante:
    """Tope global, y corte si ninguna captura avanza en `colgado` s (una llamada al navegador que no vuelve).
    Se arma con armar() DESPUÉS de levantar el servidor del adaptador; vivo(que) apunta qué está capturando cada hilo."""

    def __init__(self, colgado):
        self.inicio = self.ultimo = time.time()
        self.colgado = colgado
        self.fin = False
        self.actual = {}
        self.hechas = set()

    def armar(self):
        self.ultimo = time.time()
        threading.Thread(target=self._vigilar, daemon=True).start()

    def vivo(self, que=None):
        self.ultimo = time.time()
        if que:
            self.actual[threading.get_ident()] = que

    def agotado(self):
        return time.time() - self.inicio > tope

    def _vigilar(self):
        while not self.fin:
            time.sleep(2)
            if time.time() - self.ultimo > self.colgado:
                print(f"CORTE: {self.colgado:.0f} s sin avanzar; salgo con código 4 (lo hecho queda en {carpeta})",
                      file=sys.stderr, flush=True)
                try:
                    lineas = [f"CORTE del vigilante ({self.colgado:.0f} s sin avance): una llamada al navegador no volvió."]
                    lineas += [f"colgada: {x}" for x in self.actual.values()]
                    colgadas = {x.split(" · ")[0] for x in self.actual.values()}
                    lineas += [f"sin capturar: {t[5].name}" for t in tareas
                               if t[5].name not in self.hechas and t[5].name not in colgadas]
                    if not tareas:
                        lineas += [f"sin capturar: {n} (sin empezar)" for n, _ in paginas]
                    (carpeta / "fallos.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
                    if adaptador and hasattr(adaptador, "parar"):
                        adaptador.parar()
                finally:
                    os._exit(4)


vigilante = None


def lote(parte):
    avisos, fallos, abiertas, foco = [], [], 0, []
    hechas = set()
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for nombre, esquema, ancho, alto, url, destino, js, accion, clase in parte:
            if vigilante.agotado():
                fallos.append(f"sin capturar (tope global de {tope:.0f} s): {destino.name}")
                continue
            ctx = None
            vigilante.vivo(destino.name)
            try:
                ctx = nuevo_contexto(nav, esquema, ancho, alto, js)
                page = ctx.new_page()
                cargar(page, nombre, url, destino, avisos)
                if accion:
                    accion(page)
                    page.wait_for_timeout(500)
                page.screenshot(path=str(destino), full_page=entera)
                vigilante.vivo()
                if quitar and clase != "ancho":
                    page.evaluate(QUITAR_JS, quitar)
                    page.wait_for_timeout(300)
                    page.screenshot(path=str(destino.with_name(destino.stem + "__sin.png")), full_page=entera)
                    if (abrir or enfocar_n or enfocar_sel) and clase == "pagina":
                        cargar(page, nombre, url, destino, avisos)   # las superposiciones, con el interruptor puesto
                def vivo_pieza(destino=destino, **k):
                    vigilante.vivo(destino.name + (f" · pieza {k['pieza']}" if k.get("pieza") else ""))
                if (enfocar_n or enfocar_sel) and clase == "pagina":
                    enfocar(page, destino, enfocar_n, enfocar_sel, abrir_max, foco, vivo=vivo_pieza)
                    cargar(page, nombre, url, destino, avisos)
                if abrir and clase == "pagina":
                    abiertas += abrir_piezas(page, destino, abrir, abrir_max, lambda: cargar(page, nombre, url, destino, avisos),
                                             avisos, fallos, hechas, enfocar_n, enfocar_sel, foco, vivo=vivo_pieza) or 0
                vigilante.hechas.add(destino.name)
                vigilante.vivo()
            except Exception as e:  # noqa: BLE001
                # un estado que falla (su acción no encuentra el elemento, la página da error) no para la tanda
                fallos.append(f"fallo: {destino.name}: {e.__class__.__name__}: {str(e).splitlines()[0][:160] if str(e) else ''}")
            finally:
                if ctx:
                    try:
                        ctx.close()
                    except Exception:  # noqa: BLE001
                        pass
        nav.close()
    return avisos, fallos, abiertas, foco


def lote_cortes(parte):
    """Primera pasada de --anchos auto: los puntos de corte de cada página."""
    out, avisos = {}, []
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        esquema = CONFIGS[temas[0]][0]
        for nombre, url in parte:
            ctx = nuevo_contexto(nav, esquema, 1440, 900, None)
            vigilante.vivo(f"{nombre} (cortes)")
            try:
                page = ctx.new_page()
                cargar(page, nombre, url, carpeta / f"{nombre}__cortes", avisos)
                out[nombre] = page.evaluate(CORTES)
                if altos is None:
                    out[nombre]["altos"] = herramienta_del_revisor("anchos").proponer_altos(
                        herramienta_del_revisor("anchos").cortes_completos(page)["alto"])
                vigilante.vivo()
            except Exception as e:  # noqa: BLE001
                out[nombre] = {"cortes": [], "sin_leer": [], "error": f"{e.__class__.__name__}"}
            finally:
                ctx.close()
        nav.close()
    return out, avisos


inicio = time.time()
vigilante = _Vigilante(colgado)
if adaptador and hasattr(adaptador, "arrancar"):
    _arrancar(adaptador)
vigilante.armar()             # el vigilante cuenta desde aquí: un servidor lento al arrancar no es una llamada colgada
todos_avisos, todos_fallos, total_abiertas, todo_foco = [], [], 0, []
partes = []
try:
    cortes = None
    if altos is None or anchos_pedido == "auto":
        partes = [p for p in (paginas[i::paralelo] for i in range(paralelo)) if p]
        cortes = {}
        with ThreadPoolExecutor(len(partes) or 1) as ex:
            for c, av in ex.map(lote_cortes, partes):
                cortes.update(c)
                todos_avisos += av
    if altos is None:
        altos = sorted({h for c in cortes.values() for h in c.get("altos", [])} | {900, 600}, key=lambda h: (h != 900, h))
        print(f"altos (auto): {', '.join(map(str, altos))}", flush=True)
        tareas_de_variantes(altos)
    if anchos_pedido:
        esquema = CONFIGS[temas[0]][0]
        if anchos_pedido == "auto":
            plan = {n: {"cortes": c["cortes"], "anchos": anchos_de(c["cortes"]), "hojas_sin_leer": c.get("sin_leer", []),
                        **({"error": c["error"]} if c.get("error") else {})} for n, c in cortes.items()}
        else:
            lista = sorted({int(x) for x in re.split(r"[,\s]+", anchos_pedido) if x})
            plan = {n: {"cortes": [], "anchos": lista} for n, _ in paginas}
        (carpeta / "anchos.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        for nombre, url in paginas:
            for alto in altos:
                for w in plan.get(nombre, {}).get("anchos", []):
                    sufijo = f"{w}" if alto == 900 else f"{w}x{alto}"
                    tareas.append((nombre, esquema, w, alto, url, carpeta / f"{nombre}__ancho{sufijo}.png", None, None, "ancho"))
        union = sorted({c for p in plan.values() for c in p["cortes"]})
        sin_leer = sorted({h for p in plan.values() for h in p.get("hojas_sin_leer", []) if h})
        print(f"anchos: {'auto' if anchos_pedido == 'auto' else 'lista'}; cortes en las hojas: {union or '—'}; "
              f"{sum(len(p['anchos']) for p in plan.values()) * len(altos)} capturas de ancho (detalle en anchos.json)", flush=True)
        if sin_leer:
            print(f"  hojas que no se pudieron leer (otro origen sin CORS): {len(sin_leer)}, p. ej. {sin_leer[0]}", flush=True)
    partes = [p for p in (tareas[i::paralelo] for i in range(paralelo)) if p]
    with ThreadPoolExecutor(len(partes) or 1) as ex:
        for avisos, fallos, abiertas, foco in ex.map(lote, partes):
            todos_avisos += avisos
            todos_fallos += fallos
            total_abiertas += abiertas
            todo_foco += foco
finally:
    vigilante.fin = True
    if adaptador and hasattr(adaptador, "parar"):
        adaptador.parar()
for a in todos_avisos:
    print(a, file=sys.stderr, flush=True)
if todo_foco:
    (carpeta / "_foco.json").write_text(json.dumps(todo_foco, ensure_ascii=False, indent=1), encoding="utf-8")
# hechas = las que terminaron; fallidas = las pedidas que no (error, página de error, servidor caído o tope global)
hechas_n = len({t[5].name for t in tareas} & vigilante.hechas)
print(f"capturas hechas: {hechas_n} · fallidas: {len(tareas) - hechas_n} (de {len(tareas)} pedidas)"
      f"{' (página entera)' if entera else ''}{f' y otras tantas sin {quitar}' if quitar else ''}"
      + (f", más {total_abiertas} piezas abiertas ({', '.join(abrir)})" if abrir else "")
      + (f", foco en {len([f for f in todo_foco if f.get('captura')])} controles (_foco.json)" if todo_foco else "")
      + f" en {carpeta}, {round(time.time() - inicio)} s con {len(partes)} navegadores", flush=True)
ruta_fallos = carpeta / "fallos.txt"
if todos_fallos:
    ruta_fallos.write_text("\n".join(todos_fallos) + "\n", encoding="utf-8")
    print(f"FALLARON {len(todos_fallos)} (la tanda siguió; lista en {ruta_fallos}):", file=sys.stderr, flush=True)
    for f in todos_fallos:
        print("  " + f, file=sys.stderr, flush=True)
    sys.exit(3)
elif ruta_fallos.exists():
    ruta_fallos.unlink()
