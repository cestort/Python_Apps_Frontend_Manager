"""Sondas funcionales: diálogos, teclado, activar con el teclado y peticiones que fallan. Prueban lo que el medidor no
ve. No envía nada.

Uso:
  sondas.py salida.json --adaptador adaptador.py [--sondas dialogos,teclado,activar,fallas] [--paralelo N]
            [--max-tab N] [--controles N] [--activables N] [--posibles N] [--espera MS] [--todas]
            [--tope-pagina S] [--tope S] [--sin-capturas] [patrón ...]
  sondas.py --help

Escribe salida.json (cada caso: sonda, página, caso, prueba, regla, resultado, firma) y salida.md (el resumen: cifras
por sonda y una tabla «caso · casos · páginas · prueba» de lo que falla, agrupado por firma). Con la sonda de diálogos,
una captura de cada diálogo abierto en salida_capturas/ (--sin-capturas para no hacerlas).

Seguridad, en todas las sondas: toda petición que no sea GET ni HEAD se corta con page.route (no llega al servidor) y se
apunta en «cortadas»; también una navegación de la página principal después de cargar (un enlace, un formulario GET), las
ventanas nuevas, las descargas, los selectores de ficheros y cualquier GET a una ruta de salir (logout, salir,
cerrar-sesion). Los GET normales sí llegan, como al abrir la página: solo con datos de prueba, nunca contra producción.

Cómo trabaja: primero abre cada página una vez sin tocar nada (reconocimiento): anota sus disparadores, sus controles,
lo que pide al cargar y lo que pide sola después (sondeo). Con eso decide, siempre igual, en qué página se prueba cada
cosa: sin --todas, cada diálogo, control o disparador repetido (misma firma y mismo manejador) se prueba en la PRIMERA
página del adaptador que lo tiene, aunque se repartan entre varios navegadores; con --todas, en cada página. Después
prueba cada página con un tope de tiempo (--tope-pagina, 240 s) y el conjunto con otro (--tope, 2700 s): lo que no da
tiempo a probar sale como «no evaluado» y la salida lista las páginas sin medir. Si una página cuelga el navegador
(un bucle en su JavaScript), a los --tope-pagina + 30 s se cierra ese navegador, la página sale «colgada» y se sigue
con las demás. Si el servidor deja de responder, la salida lo dice en grande: esas cifras no valen.

diálogos  Disparadores: [data-bs-toggle=modal], [data-toggle=modal], [aria-haspopup=dialog], botones de peligro
          (.btn-danger, «Eliminar», «Borrar»…), lo que diga SELECTORES["dialogo"] del adaptador y los controles con
          manejador (onclick, @click y x-on:click de Alpine, .click()/.on("click") de jQuery, directos o delegados, y
          oyentes puestos con addEventListener, que se leen por CDP) cuyo código nombra un modal, un diálogo o una
          confirmación. Si la página tiene diálogos cerrados en el DOM, también hasta --posibles (8) controles con
          manejador que no lo nombran («posible»). Un disparador deshabilitado (acción masiva) se prueba marcando antes
          una casilla de la lista. Pulsa cada uno (enfocado antes), espera a que el diálogo termine de abrirse
          (shown.bs.modal o el fin de la transición), lo captura y comprueba: rol y nombre accesible, que el foco entra,
          que Tab y Mayús+Tab no lo sacan, que Escape lo cierra (esperando también al cierre) y que el foco vuelve al
          disparador; si el disparador ya no está, que el foco no se pierde. Un diálogo abierto al cargar (por el «#» de
          la URL) se prueba igual, sin disparador, y luego se cierra para probar lo que hay detrás. Un confirm() nativo
          se cuenta aparte. Un disparador que navega se apunta y no es un fallo. «Envía sin pedir confirmación» solo con
          un POST, PUT, PATCH o DELETE cortado justo tras el clic y que la página no hace sola (sondeo).
teclado   Recorre la página con Tab desde el principio (hasta --max-tab, 300) con las transiciones apagadas. Compara el
          estilo de cada elemento con foco y sin él (contorno, sombra, borde, fondo, color, subrayado, ::before/::after,
          cuatro antepasados y el hermano siguiente); la referencia «sin foco» se toma con el foco quitado (un diálogo
          que roba el foco al cargar no la falsea). Señala lo que no tiene foco visible (C11, WCAG 2.4.7), el foco en
          un elemento invisible, el tabindex positivo, el foco atrapado y los controles a los que no se llega. Un
          control de un grupo con tabindex rotatorio (pestañas, menús, listas, radios) al que no se llega con Tab se
          prueba con las flechas desde el miembro del grupo que sí se alcanza: si se llega, no es un fallo. Con un
          diálogo abierto al cargar, recorre el diálogo y, tras cerrarlo, la página.
activar   Para los controles hechos a mano (div, span, li… con manejador propio, delegado en document —se leen los
          closest('…') de su oyente— o con rol de control) y los controles con tabindex=-1: si reciben el foco, pulsa
          Intro y, si no pasa nada, Espacio, y mira el efecto (cambios en el DOM fuera de lo que cambia solo, un
          diálogo, una navegación, una petición, una ventana, un selector de ficheros); si el teclado no hace nada,
          prueba el clic. «El clic hace algo y el teclado no» es un fallo (WCAG 2.1.1). Una fila o tarjeta que no
          recibe el foco pero lleva dentro un enlace, un botón o una casilla se prueba con ese control: si hace algo con
          el teclado, «se activa con el control de dentro» (los dos efectos van en la prueba: comprueba que son lo
          mismo). Si el primero hace otra cosa, prueba los siguientes (hasta 4); si ninguno hace lo del clic, es una
          falla (WCAG 2.1.1), no un aviso, salvo que la fila tenga más de 5 controles dentro: entonces el bueno puede
          ser uno no probado y sale «no evaluado (más de 5 controles dentro)». Los editores (CodeMirror, contenteditable…) no se prueban: reciben el
          teclado por su campo.
          Si el control desaparece al activarlo (borrar una fila, elegir un elemento) mira dónde queda el foco: en
          <body> se ha perdido (WCAG 2.4.3). Hasta --activables (10) controles distintos por página.
fallas    Usa lo que la página pidió en el reconocimiento. Las peticiones «de fondo» (la misma ruta en al menos el 30 %
          de las páginas y en 3 o más, o las que el adaptador declare en PETICIONES_DE_FONDO, una lista de
          expresiones) se hacen fallar una sola vez, en la primera página que las pide; en las demás páginas solo
          fallan las suyas. Abre la página haciendo fallar sus fetch/XHR, con un 500 y con la red caída. Después pulsa
          hasta --controles (4) botones principales (ni de peligro, ni de salir, ni el submit de un formulario, ni
          los que dicen «Enviar», «Publicar», «Ejecutar» o «Lanzar»: la guardia corta lo que no es GET ni HEAD, pero
          no ve WebSocket, ventanas nuevas ni service workers)
          con los fetch/XHR
          fallando. Tras --espera ms (2000; 1500 tras un clic) mira si sale un error comprensible nuevo, si se queda
          cargando o si calla. Lo que la página pide sola cada poco (sondeo) no se atribuye al clic. Un control que en
          su página no pide nada se prueba en las siguientes del adaptador que lo tienen (hasta 3, fase 3); uno que
          no se encuentra o no deja pulsarse sale «no evaluado». (R8, R5)

Códigos de salida: 0 todo probado y sin fallas; 1 alguna falla (los avisos no cuentan); 2 uso incorrecto; 3 páginas
sin medir (también las que responden con una página de error ≥400 que el adaptador no declara en ESTADOS_ESPERADOS:
salen «NO MEDIDA» con el motivo y no se sondean), sondas que fallaron o casos «no evaluado» (manda sobre el 1); 4 un
navegador colgado, el servidor no arranca o deja de responder.

Límites: EventSource y WebSocket no se hacen fallar; un fetch GET que escriba (mala práctica) sí llegaría al servidor;
los oyentes delegados en un antepasado que no sean de jQuery no se ven; «posible» no garantiza encontrar todos los
diálogos que abre un control sin pistas.
"""
import datetime
import importlib.util
import inspect
import json
import math
import os
import re
import sys
import threading
import time
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, wait as esperar_futuros
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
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

SONDAS = ("dialogos", "teclado", "activar", "fallas")
args = sys.argv[1:]
if not args or "-h" in args or "--help" in args:
    print(__doc__)
    sys.exit(0 if args else 2)
if "--adaptador" not in args:
    _salir(2, "falta --adaptador (sondas.py --help)")
salida = Path(args.pop(0))


def opcion(nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        if i + 1 >= len(args):
            _salir(2, f"falta el valor de {nombre}")
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


def bandera(nombre):
    if nombre in args:
        args.remove(nombre)
        return True
    return False


ruta_adaptador = Path(opcion("--adaptador")).resolve()
sondas = [s.strip() for s in opcion("--sondas", ",".join(SONDAS)).split(",") if s.strip()]
paralelo = min(3, max(1, int(opcion("--paralelo", "3"))))
max_tab = int(opcion("--max-tab", "300"))
max_controles = int(opcion("--controles", "4"))
max_activables = int(opcion("--activables", "10"))
max_posibles = int(opcion("--posibles", "8"))
espera = int(opcion("--espera", "2000"))
tope_pagina = float(opcion("--tope-pagina", "240"))
tope_total = float(opcion("--tope", "2700"))
todas = bandera("--todas")
sin_capturas = bandera("--sin-capturas")
raras = [a for a in args if a.startswith("--")]
if raras:
    _salir(2, f"opción desconocida: {' '.join(raras)} (sondas.py --help)")
for s in sondas:
    if s not in SONDAS:
        _salir(2, f"sonda desconocida «{s}»: {', '.join(SONDAS)}")

from playwright.sync_api import sync_playwright  # noqa: E402  (después de --help: la ayuda no necesita Playwright)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun_navegador as cn  # noqa: E402

spec = importlib.util.spec_from_file_location("adaptador_sondas", ruta_adaptador)
adaptador = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adaptador)
paginas = adaptador.paginas(args)
total_adaptador = len(adaptador.paginas([]))
orden_pag = {n: i for i, (n, _) in enumerate(paginas)}
idioma = getattr(adaptador, "IDIOMA", "es-ES")
tema = {"claro": "light", "oscuro": "dark"}.get((getattr(adaptador, "TEMAS", None) or ["claro"])[0], "light")
ambitos = getattr(adaptador, "AMBITOS", {}) or {}
sel_extra = (getattr(adaptador, "SELECTORES", {}) or {}).get("dialogo")
if isinstance(sel_extra, (list, tuple)):
    sel_extra = ",".join(sel_extra)
fondo_declarado = [re.compile(x) for x in (getattr(adaptador, "PETICIONES_DE_FONDO", None) or [])]
SALIR = re.compile(r"/(logout|log-out|salir|cerrar[-_]sesion|signout|sign-out)(/|$|\?)", re.I)
ENVIO = ("POST", "PUT", "PATCH", "DELETE")
PELIGRO = re.compile(r"eliminar|borrar|suprimir|quitar|descartar|delete|remove|disband|unlink", re.I)
dir_capturas = salida.with_name(salida.stem + "_capturas")
cerrojo = threading.Lock()
t_inicio = time.time()
t_fin_global = t_inicio + tope_total
CORTADAS = []            # todo lo que cortó la guardia, de todas las pestañas: [fase, página, método, url, motivo]
EN_CURSO = {}            # hilo -> (página, desde cuándo): el vigilante avisa de lo que pasa del tope
FASE = ["reconocimiento"]


def log(msg):
    with cerrojo:
        print(msg, flush=True)


def ambito_de(nombre):
    return next((a for a, prefijos in ambitos.items() if any(nombre.startswith(p) for p in prefijos)), "resto" if ambitos else "")


def preparar(page, nombre, url):
    if not hasattr(adaptador, "preparar"):
        return
    try:
        n = len(inspect.signature(adaptador.preparar).parameters)
    except (TypeError, ValueError):
        n = 1
    adaptador.preparar(page, *((nombre, url)[:max(0, n - 1)]))


def ruta_de(u):
    return urllib.parse.urlparse(u).path


class TopeDeTiempo(Exception):
    pass


# ---------------------------------------------------------------- JS común

JS_COMUN = r"""
window.__sondaFirma = e => {
  if (!e || e.nodeType !== 1) return '';
  const cl = (typeof e.className === 'string' ? e.className : '').trim().split(/\s+/).filter(c => c && !c.startsWith('__sonda')).slice(0, 3);
  return e.tagName.toLowerCase() + cl.map(c => '.' + c).join('');
};
window.__sondaTexto = e => {
  if (!e) return '';
  const t = (e.getAttribute('aria-label') || e.innerText || e.value || e.getAttribute('title') || '').trim();
  return t.replace(/\s+/g, ' ').slice(0, 50);
};
window.__sondaVisible = e => {
  if (!e || e.nodeType !== 1) return false;
  const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.01;
};
window.__sondaDialogos = () => [...document.querySelectorAll(
  'dialog[open],[role=dialog],[role=alertdialog],.modal.show,[aria-modal=true],.offcanvas.show')]
  .filter(e => window.__sondaVisible(e) || window.__sondaVisible(e.querySelector('.modal-dialog,.modal-content') || e))
  .filter((e, i, a) => !a.some(o => o !== e && o.contains(e)));
window.__sondaCerrados = () => [...document.querySelectorAll('dialog:not([open]),.modal:not(.show),[role=dialog],[role=alertdialog]')]
  .filter(e => !window.__sondaDialogos().includes(e) && !window.__sondaDialogos().some(d => d.contains(e))).length;
// código del manejador de clic de un elemento: atributo onclick, propiedad onclick, Alpine (@click, x-on:click), jQuery
// (directo o delegado en document/body) u oyente leído por CDP. Sin cifras ni cadenas: dos filas son el mismo manejador.
window.__sondaJQ = () => { const jq = window.jQuery || window.$; return (jq && jq._data) ? jq : null; };
window.__sondaDelegados = () => {
  if (window.__sondaDel) return window.__sondaDel;
  const out = [], jq = window.__sondaJQ();
  if (jq) for (const raiz of [document, document.body, document.documentElement]) {
    const ev = jq._data(raiz, 'events') || {};
    for (const tipo of ['click', 'mousedown', 'mouseup']) for (const h of (ev[tipo] || []))
      if (h.selector) out.push({selector: h.selector, codigo: String(h.handler || '')});
  }
  return window.__sondaDel = out;
};
window.__sondaManejador = e => {
  let t = '', tipo = '';
  const at = e.getAttribute && e.getAttribute('onclick');
  if (at) { t = at; tipo = 'onclick'; }
  if (!t && e.attributes) for (const a of e.attributes)
    if (/^(@|x-on:)click/.test(a.name)) { t = a.value; tipo = 'alpine'; break; }
  const jq = window.__sondaJQ();
  if (!t && jq) {
    const ev = jq._data(e, 'events') || {};
    const hs = [...(ev.click || []), ...(ev.mousedown || []), ...(ev.mouseup || [])].filter(h => !h.selector);
    if (hs.length) { t = String(hs[0].handler || ''); tipo = 'jquery'; }
    if (!t) for (const d of window.__sondaDelegados()) { try { if (e.matches(d.selector)) { t = d.codigo; tipo = 'jquery delegado'; break; } } catch (x) {} }
  }
  if (!t && typeof e.onclick === 'function') { t = String(e.onclick); tipo = 'propiedad onclick'; }
  if (!t && e.hasAttribute && e.hasAttribute('data-sonda-oyente')) { t = (window.__sondaOyTxt && window.__sondaOyTxt.get(e)) || 'oyente'; tipo = 'addEventListener'; }
  const limpio = t.replace(/(["'`])(?:\\.|(?!\1).)*\1/g, 'S').replace(/\d+/g, '').replace(/\s+/g, ' ').trim().slice(0, 160);
  return {tipo, codigo: t.slice(0, 400), limpio};
};
// ¿recibe el foco con Tab? tabIndex >= 0 no basta: un <a> sin href da 0 y no lo recibe
window.__sondaEnfocable = e => {
  if (!e || e.disabled || e.closest('fieldset[disabled],[inert]')) return false;
  const t = e.getAttribute('tabindex');
  if (t !== null && t.trim() !== '' && !isNaN(+t)) return +t >= 0;
  return e.matches('a[href],area[href],button,input:not([type=hidden]),select,textarea,summary,iframe,[contenteditable=""],[contenteditable=true]');
};
// cambios en el DOM: se apuntan los elementos que cambian (sin los atributos data-sonda)
window.__sondaMut = window.__sondaMut || {lista: [], obs: null};
window.__sondaVigilar = () => {
  if (window.__sondaMut.obs) return;
  window.__sondaMut.obs = new MutationObserver(ms => { for (const m of ms) {
    if (m.type === 'attributes' && /^data-sonda/.test(m.attributeName || '')) continue;
    const t = m.target.nodeType === 1 ? m.target : m.target.parentElement;
    if (t && t.id !== '__sonda_inicio') window.__sondaMut.lista.push(t);
  } });
  window.__sondaMut.obs.observe(document.documentElement, {subtree: true, childList: true, attributes: true, characterData: true});
};
"""


def asegurar_js(page):
    page.evaluate("js => { if (!window.__sondaFirma) (0, eval)(js); }", JS_COMUN)


# ---------------------------------------------------------------- oyentes por CDP

JS_CAND_OYENTES = r"""
(max) => {
  const NATIVO = 'a,button,input,select,textarea,summary,label,option,video,audio,iframe';
  const out = [];
  for (const e of document.body.querySelectorAll('*')) {
    if (out.length >= max) break;
    if ((e.matches(NATIVO) && !e.matches('a:not([href])')) || e.hasAttribute('onclick') || !window.__sondaVisible(e)) continue;
    const s = getComputedStyle(e);
    if (s.cursor === 'pointer' || e.matches('a:not([href]),[tabindex]') ||
        /^(button|link|checkbox|radio|switch|tab|menuitem|option)$/.test(e.getAttribute('role') || '')) {
      // si el padre ya tiene cursor pointer, el oyente suele estar en él
      out.push(e);
    }
  }
  window.__sondaCandOy = out;
  return out.length;
}
"""


JS_MARCAR_DELEGADOS = r"""
(lista) => {
  let n = 0;
  window.__sondaOyTxt = window.__sondaOyTxt || new WeakMap();
  for (const [sel, txt] of lista) {
    let els = [];
    try { els = [...document.querySelectorAll(sel)]; } catch (e) { continue; }
    for (const e of els) {
      if (e.hasAttribute('data-sonda-oyente') || e === document.body || e === document.documentElement) continue;
      e.setAttribute('data-sonda-oyente', '1');
      e.setAttribute('data-sonda-delegado', sel.slice(0, 80));
      window.__sondaOyTxt.set(e, 'delegado en document: ' + sel + ' · ' + txt.slice(0, 200));
      n++;
    }
  }
  return n;
}
"""
SELECTOR_DELEGADO = re.compile(r"""\.(?:closest|matches)\(\s*(['"`])((?:(?!\1).){1,120})\1\s*\)""")


def marcar_delegados(page, cdp):
    """Clic delegado en document, body o window: los selectores de sus closest()/matches() son controles."""
    pares = []
    for expr in ("document", "document.body", "window"):
        try:
            o = cdp.send("Runtime.evaluate", {"expression": expr, "objectGroup": "sonda"})
            ls = cdp.send("DOMDebugger.getEventListeners", {"objectId": o["result"]["objectId"]}).get("listeners", [])
        except Exception:  # noqa: BLE001
            continue
        for x in ls:
            if x["type"] not in ("click", "mousedown", "pointerdown"):
                continue
            txt = (x.get("handler") or {}).get("description", "")
            for m in SELECTOR_DELEGADO.finditer(txt):
                sel = m.group(2).strip()
                # lo que se excluye (a, button, input…) suele ir en la misma función: solo selectores con clase o id
                if ("." in sel or "#" in sel) and not sel.startswith("[data-sonda"):
                    pares.append([sel, txt])
    if not pares:
        return 0
    try:
        return page.evaluate(JS_MARCAR_DELEGADOS, pares)
    except Exception:  # noqa: BLE001
        return 0


def marcar_oyentes(page, maximo=250):
    """Marca con data-sonda-oyente los elementos con un oyente de clic (y data-sonda-tecla si tiene de teclado) puesto
    con addEventListener, que el JS de la página no puede ver. Devuelve cuántos marcó, o -1 si CDP no está."""
    try:
        page.evaluate(JS_CAND_OYENTES, maximo)
        cdp = page.context.new_cdp_session(page)
    except Exception:  # noqa: BLE001
        return -1
    marcados = 0
    try:
        marcados += marcar_delegados(page, cdp)
        lista = cdp.send("Runtime.evaluate", {"expression": "window.__sondaCandOy", "objectGroup": "sonda"})
        props = cdp.send("Runtime.getProperties", {"objectId": lista["result"]["objectId"], "ownProperties": True})
        for p in props.get("result", []):
            if not p["name"].isdigit() or "objectId" not in p.get("value", {}):
                continue
            oid = p["value"]["objectId"]
            ls = cdp.send("DOMDebugger.getEventListeners", {"objectId": oid}).get("listeners", [])
            clic = [x for x in ls if x["type"] in ("click", "mousedown", "mouseup", "pointerdown", "pointerup")]
            tecla = any(x["type"] in ("keydown", "keyup", "keypress") for x in ls)
            if clic:
                txt = (clic[0].get("handler") or {}).get("description", "")[:400]
                cdp.send("Runtime.callFunctionOn", {
                    "objectId": oid, "arguments": [{"value": txt}, {"value": tecla}],
                    "functionDeclaration": "function(t, k){ this.setAttribute('data-sonda-oyente','1'); if (k) "
                                           "this.setAttribute('data-sonda-tecla','1'); window.__sondaOyTxt = "
                                           "window.__sondaOyTxt || new WeakMap(); window.__sondaOyTxt.set(this, t); }"})
                marcados += 1
        cdp.send("Runtime.releaseObjectGroup", {"objectGroup": "sonda"})
    except Exception:  # noqa: BLE001
        pass
    finally:
        try:
            cdp.detach()
        except Exception:  # noqa: BLE001
            pass
    return marcados


# ---------------------------------------------------------------- abrir con la guardia


class Pestana:
    """Una pestaña con la guardia puesta: corta lo que no es GET ni HEAD, las salidas, las navegaciones tras cargar, las
    ventanas nuevas, las descargas y los selectores de ficheros; y, si se pide, hace fallar los fetch/XHR (500 o red
    caída), todos o solo los que diga «fallar» (una función de la ruta). Todo lo que pasa se apunta en ESTA pestaña."""

    def __init__(self, ctx, nombre, url):
        self.nombre, self.url = nombre, url
        self.page = ctx.new_page()
        self.page.set_default_timeout(15000)
        self.page.set_default_navigation_timeout(45000)
        self.cargada = False
        self.fallo = None              # None, "500" o "red"
        self.fallar = None             # None = todos; si no, función(ruta) -> bool
        self.peticiones = []           # todas: (t, método, ruta, tipo, cortada, motivo)
        self.pedidas = []              # fetch/XHR: método, url, si se hizo fallar
        self.cortadas = []
        self.consola, self.nativos, self.ventanas, self.ficheros, self.descargas = [], [], [], [], []
        self.navegaciones = 0
        preparar(self.page, nombre, url)
        self.page.route("**/*", self._guardia)
        self.page.on("console", lambda m: m.type == "error" and self.consola.append(m.text[:160]))
        self.page.on("pageerror", lambda e: self.consola.append("excepción: " + str(e)[:160]))
        self.page.on("dialog", self._dialogo)
        self.page.on("popup", self._ventana)
        self.page.on("download", self._descarga)
        self.page.on("filechooser", lambda fc: self.ficheros.append(time.time()))
        self.page.on("framenavigated", lambda f: self.cargada and f == self.page.main_frame and self._navego())

    def _navego(self):
        self.navegaciones += 1

    def _dialogo(self, d):
        self.nativos.append(f"{d.type}: {d.message[:120]}")
        try:
            d.accept() if d.type in ("alert", "beforeunload") else d.dismiss()
        except Exception:  # noqa: BLE001
            pass

    def _ventana(self, p):
        self.ventanas.append(p.url)
        try:
            p.close()
        except Exception:  # noqa: BLE001
            pass

    def _descarga(self, d):
        self.descargas.append(d.url)
        try:
            d.cancel()
        except Exception:  # noqa: BLE001
            pass

    def _cortar(self, r, req, motivo):
        c = {"pagina": self.nombre, "metodo": req.method, "url": req.url, "motivo": motivo, "t": time.time()}
        self.cortadas.append(c)
        with cerrojo:
            CORTADAS.append([FASE[0], self.nombre, req.method, req.url, motivo])
        self.peticiones.append((time.time(), req.method, ruta_de(req.url), req.resource_type, True, motivo))
        return r.abort("blockedbyclient")

    def _guardia(self, r):
        req = r.request
        try:
            principal = req.is_navigation_request() and req.frame.parent_frame is None
        except Exception:  # noqa: BLE001
            principal = False
        if SALIR.search(req.url):
            return self._cortar(r, req, "salir")
        if req.resource_type in ("fetch", "xhr"):
            ruta = ruta_de(req.url)
            falla = self.fallo and (self.fallar is None or self.fallar(ruta))
            self.pedidas.append({"metodo": req.method, "url": req.url, "fallo": self.fallo if falla else None,
                                 "t": time.time()})
            if falla and self.fallo == "500":
                self.peticiones.append((time.time(), req.method, ruta, req.resource_type, False, "500"))
                return r.fulfill(status=500, content_type="text/html", body="<h1>Server Error (500)</h1>")
            if falla and self.fallo == "red":
                self.peticiones.append((time.time(), req.method, ruta, req.resource_type, False, "red"))
                return r.abort("internetdisconnected")
        if req.method not in ("GET", "HEAD"):
            return self._cortar(r, req, "no es GET")
        if principal and self.cargada:
            return self._cortar(r, req, "navegación")
        self.peticiones.append((time.time(), req.method, ruta_de(req.url), req.resource_type, False, ""))
        r.fallback()

    def abrir(self, limite=None):
        # una página de error (estado ≥400 no declarado en ESTADOS_ESPERADOS) o un servidor que no responde: la página
        # sale como no medida, con el motivo, y no se sondea la página de error
        try:
            cn.ir(self.page, self.url, adaptador, self.nombre, wait_until="domcontentloaded", timeout=45000)
        except Exception:
            self.cerrar()
            raise
        for estado_carga, tope in (("load", 15000), ("networkidle", 4000)):
            try:
                self.page.wait_for_load_state(estado_carga, timeout=tope)
            except Exception:  # noqa: BLE001 — un recurso que no llega o una página que sondea sin parar
                pass
        self.cargada = True
        self.t_carga = time.time()
        self.n_al_cargar = len(self.pedidas)     # lo que venga después sin tocar nada es sondeo
        asegurar_js(self.page)
        return self

    def cerrar(self):
        try:
            self.page.close()
        except Exception:  # noqa: BLE001
            pass


def caso(sonda, pagina, texto, prueba, regla, resultado="falla", firma="", **detalle):
    return {"sonda": sonda, "pagina": pagina, "ambito": ambito_de(pagina), "caso": texto, "prueba": prueba,
            "regla": regla, "resultado": resultado, "firma": firma, **detalle}


def comprobar_tope(limite):
    if time.time() > limite:
        raise TopeDeTiempo()


# ---------------------------------------------------------------- reconocimiento (fase 1)

JS_DISPARADORES = r"""
([extra, maxPosibles]) => {
  const vistos = new Set(), out = [];
  const peligro = /eliminar|borrar|suprimir|quitar|descartar|delete|remove|disband|unlink/i;
  const marca = /modal|dialog|confirm|ezQuery|ezAlert|showModal|pedirConfirmacion|offcanvas|\.show\(/i;
  const DECL = '[data-bs-toggle=modal],[data-toggle=modal],[aria-haspopup=dialog],[data-bs-toggle=offcanvas]';
  const dentroDeDialogo = e => !!e.closest('dialog,[role=dialog],[role=alertdialog],.modal,.offcanvas');
  const cerrados = window.__sondaCerrados();
  const cand = new Set([...document.querySelectorAll(DECL + ',button,a,input[type=submit],input[type=button],[role=button],[onclick],[data-sonda-oyente]' + (extra ? ',' + extra : ''))]);
  for (const e of document.body.querySelectorAll('*')) if (e.attributes) for (const a of e.attributes) if (/^(@|x-on:)click/.test(a.name)) { cand.add(e); break; }
  const jq = window.__sondaJQ();
  if (jq) {
    for (const e of document.body.querySelectorAll('*')) { const ev = jq._data(e, 'events'); if (ev && (ev.click || ev.mousedown)) cand.add(e); }
    for (const d of window.__sondaDelegados()) { try { document.querySelectorAll(d.selector).forEach(e => cand.add(e)); } catch (x) {} }
  }
  let posibles = 0;
  for (const e of cand) {
    if (vistos.has(e) || e.closest('[inert]') || dentroDeDialogo(e)) continue;
    const deshabilitado = !!(e.disabled || e.getAttribute('aria-disabled') === 'true' || e.closest('fieldset[disabled]'));
    if (!window.__sondaVisible(e)) continue;
    const declarado = e.matches(DECL) || !!(extra && e.matches(extra));
    const f = e.form || e.closest('form');
    const m = window.__sondaManejador(e);
    const js = m.codigo + ' ' + (f ? f.getAttribute('onsubmit') || '' : '');
    const cls = typeof e.className === 'string' ? e.className : '';
    const texto = window.__sondaTexto(e);
    const esPeligro = /btn-(outline-)?danger/.test(cls) || peligro.test(texto);
    const href = e.tagName === 'A' ? (e.getAttribute('href') || '') : '';
    const navega = href && !href.startsWith('#') && !/^javascript:/i.test(href);
    if (/salir|logout|cerrar sesi|sign out/i.test(texto)) continue;
    if (e.matches('[data-bs-toggle=dropdown],[data-bs-toggle=collapse],[data-bs-toggle=tab],[data-bs-toggle=pill],[data-bs-toggle=tooltip],[data-bs-dismiss],[data-dismiss],.btn-close')) continue;
    let como = '';
    if (declarado) como = 'declarado';
    else if (marca.test(js)) como = 'por JS';
    else if (esPeligro && !navega && e.tagName !== 'A') como = 'botón de peligro';
    else if (esPeligro && e.tagName === 'A' && !navega && m.tipo) como = 'botón de peligro';
    else if (m.tipo && cerrados > 0 && !navega && !(e.type === 'submit' && f) && posibles < maxPosibles) { como = 'posible'; posibles++; }
    if (!como) continue;
    vistos.add(e);
    const destino = e.getAttribute('data-bs-target') || e.getAttribute('data-target') ||
      (declarado && href.startsWith('#') ? href : '') || e.getAttribute('aria-controls') || '';
    e.setAttribute('data-sonda-disparador', out.length);
    out.push({i: out.length, firma: window.__sondaFirma(e), texto, destino, manejador: m.limpio, tipo_manejador: m.tipo,
              como, deshabilitado});
  }
  const enDom = document.querySelectorAll('dialog,[role=dialog],[role=alertdialog],.modal').length;
  return {disparadores: out, dialogos_en_dom: enDom, cerrados_en_dom: cerrados};
}
"""

JS_ACTIVABLES = r"""
(max) => {
  const NATIVO = 'a[href],button,input,select,textarea,summary';
  const ROL = /^(button|link|checkbox|radio|switch|tab|menuitem|option|treeitem)$/;
  const COMPUESTO = '[role=tablist],[role=menubar],[role=menu],[role=radiogroup],[role=listbox],[role=tree],[role=grid],[role=toolbar]';
  const EDITOR = '.CodeMirror,.cm-editor,.ProseMirror,.ql-editor,.monaco-editor,.tox-edit-area,[contenteditable=""],[contenteditable=true]';
  const out = [], vistos = new Set();
  const todos = new Set([...document.querySelectorAll('[onclick],[role],[tabindex="-1"],[data-sonda-oyente]')]);
  for (const e of document.body.querySelectorAll('*')) if (e.attributes) for (const a of e.attributes) if (/^(@|x-on:)click/.test(a.name)) { todos.add(e); break; }
  const jq = window.__sondaJQ();
  if (jq) {
    for (const e of document.body.querySelectorAll('*')) { const ev = jq._data(e, 'events'); if (ev && (ev.click || ev.mousedown)) todos.add(e); }
    for (const d of window.__sondaDelegados()) { try { document.querySelectorAll(d.selector).forEach(e => todos.add(e)); } catch (x) {} }
  }
  let nDentro = 0;
  const dentroDe = (e) => {
    const x = [...e.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex]')]
      .find(y => window.__sondaEnfocable(y) && window.__sondaVisible(y) && !y.disabled);
    if (!x) return null;
    x.setAttribute('data-sonda-dentro', nDentro);
    return {n: nDentro++, firma: window.__sondaFirma(x), texto: window.__sondaTexto(x),
            tipo: x.matches('input[type=checkbox],input[type=radio]') ? 'casilla' : x.matches('a') ? 'enlace' : 'control'};
  };
  const ordenados = [...todos].sort((a, b) => a === b ? 0 : (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) ? -1 : 1);
  for (const e of ordenados) {
    if (out.length >= max) break;
    if (!window.__sondaVisible(e) || e.closest('[inert],[aria-hidden="true"]') || e.disabled) continue;
    if (e.closest('dialog,[role=dialog],[role=alertdialog],.modal,.offcanvas')) continue;
    if (e.closest(EDITOR)) continue;      // un editor recibe el teclado por su propio campo (oculto)
    const nativo = e.matches(NATIVO);
    const rol = e.getAttribute('role') || '';
    const m = window.__sondaManejador(e);
    // los nativos se activan solos con el teclado; solo interesan si no reciben el foco (tabindex=-1)
    if (nativo && window.__sondaEnfocable(e)) continue;
    if (!nativo && !m.tipo && !ROL.test(rol)) continue;
    // miembro de un grupo con tabindex rotatorio: se llega con las flechas (lo mira la sonda de teclado)
    if (e.tabIndex < 0 && e.closest(COMPUESTO) && /^(tab|menuitem|option|radio|treeitem|gridcell)$/.test(rol || (e.matches('[data-bs-toggle=tab],[data-bs-toggle=pill]') ? 'tab' : ''))) continue;
    if (e.tabIndex < 0 && e.matches('[data-bs-toggle=tab],[data-bs-toggle=pill]')) continue;
    if (e.matches('a[href]') && !/^#|^javascript:/i.test(e.getAttribute('href') || '#') && window.__sondaEnfocable(e)) continue;
    // si un antepasado ya está en la lista con el mismo manejador, es el mismo control
    if ([...vistos].some(v => v.contains(e))) continue;
    vistos.add(e);
    const clave = window.__sondaFirma(e) + '|' + m.limpio + '|' + rol;
    e.setAttribute('data-sonda-act', out.length);
    const dentro = dentroDe(e);
    out.push({i: out.length, firma: window.__sondaFirma(e), texto: window.__sondaTexto(e), rol, nativo,
              enfocable: window.__sondaEnfocable(e), tecla_propia: e.hasAttribute('data-sonda-tecla') || !!e.getAttribute('onkeydown'),
              manejador: m.limpio, tipo_manejador: m.tipo, clave, dentro, fila: false});
  }
  // filas y tarjetas con cursor de mano que no reciben el foco pero llevan dentro un control que sí (un enlace, una
  // casilla): el arreglo habitual de «fila clicable». Se prueba que ese control haga con el teclado lo que la fila con
  // el clic. Con manejador delegado en un antepasado, el medidor y la búsqueda de arriba no las ven.
  for (const e of document.body.querySelectorAll('div,li,tr,article,section,span')) {
    if (out.length >= max) break;
    if (!window.__sondaVisible(e) || e.closest('[inert],[aria-hidden="true"],dialog,[role=dialog],.modal,.offcanvas')) continue;
    if (getComputedStyle(e).cursor !== 'pointer' || window.__sondaEnfocable(e) || e.closest(EDITOR)) continue;
    if (e.parentElement && getComputedStyle(e.parentElement).cursor === 'pointer') continue;
    if ([...vistos].some(v => v.contains(e) || e.contains(v))) continue;
    const d = dentroDe(e);
    if (!d) continue;
    const re = e.getBoundingClientRect(), rd = document.querySelector('[data-sonda-dentro="' + d.n + '"]').getBoundingClientRect();
    if (re.width * re.height < rd.width * rd.height * 1.5) continue;     // es el propio control con un envoltorio
    vistos.add(e);
    e.setAttribute('data-sonda-act', out.length);
    out.push({i: out.length, firma: window.__sondaFirma(e), texto: window.__sondaTexto(e), rol: e.getAttribute('role') || '',
              nativo: false, enfocable: false, tecla_propia: false, manejador: '', tipo_manejador: 'fila con cursor de mano',
              clave: window.__sondaFirma(e) + '|fila|' + d.firma, dentro: d, fila: true});
  }
  return out;
}
"""

ERROR_TXT = re.compile(r"error|no se (ha )?pudo|no se puede|fall[oóa]|ha fallado|int[ée]ntalo|reintent|sin conexi[oó]n|"
                       r"problema|no disponible|no responde|failed|could not|unable|try again|went wrong", re.I)
JS_ESTADO = r"""
() => {
  const vis = window.__sondaVisible;
  const lineas = (document.body.innerText || '').split('\n').map(l => l.trim()).filter(Boolean);
  const alertas = [...document.querySelectorAll('[role=alert],[aria-live],.alert,.toast,.invalid-feedback,.error,.text-danger')]
    .filter(vis).map(e => (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 120)).filter(Boolean);
  const giros = [...document.querySelectorAll('.spinner-border,.spinner-grow,.spinner,.loader,.loading,[aria-busy=true],progress:not([value]),.fa-spin')]
    .filter(vis).map(e => window.__sondaFirma(e));
  const cargando = lineas.filter(l => /^(cargando|loading|comprobando|procesando|buscando|consultando)\b/i.test(l) && l.length < 80);
  return {lineas, alertas, giros, cargando};
}
"""

JS_CONTROLES = r"""
(n) => {
  // botones principales que se pueden pulsar sin riesgo: ni de peligro, ni de salir, ni de abrir diálogos, ni el
  // submit de un formulario (lo que envían por JS lo corta la guardia)
  // «enviar», «publicar», «ejecutar» y «lanzar» se excluyen: la guardia corta lo que no es GET ni HEAD, pero NO ve los
  // mensajes de WebSocket, las ventanas nuevas ni los service workers, y un botón así puede escribir por ahí
  // (comprobado: un «Ejecutar» con ws.send() llegó al servidor). Coste: esos controles no se prueban (LIMITACIONES.md)
  const malo = /eliminar|borrar|suprimir|salir|cerrar sesi|logout|enviar|publicar|ejecutar|lanzar|cancelar|delete/i;
  return [...document.querySelectorAll('button,[role=button],[role=tab]')].filter(e => {
    if (!window.__sondaVisible(e) || e.disabled || e.closest('[inert],.modal,dialog')) return false;
    if (e.tagName === 'BUTTON' && e.type === 'submit' && e.form) return false;
    if (/btn-(outline-)?danger/.test(e.className || '') || malo.test(window.__sondaTexto(e))) return false;
    if (e.matches('[data-bs-toggle=modal],[data-bs-toggle=dropdown],[data-bs-toggle=collapse],[data-bs-dismiss],.btn-close')) return false;
    return true;
  }).slice(0, n).map((e, i) => { e.setAttribute('data-sonda-control', i);
                                 return {i, firma: window.__sondaFirma(e), texto: window.__sondaTexto(e)}; });
}
"""


def estado(pg):
    asegurar_js(pg)
    return pg.evaluate(JS_ESTADO)


def clave_disparador(d):
    return "|".join([re.sub(r"\d+", "", d["destino"]) or "—", d["firma"], d["como"], d["manejador"]])


def reconocer(ctx, nombre, url):
    """Fase 1: abre la página sin tocar nada y anota lo que hay. Nada de esto se informa como caso."""
    p = Pestana(ctx, nombre, url).abrir()
    try:
        p.page.wait_for_timeout(espera)
        pg = p.page
        info = {"al_cargar": pg.evaluate("() => window.__sondaDialogos().length")}
        info["oyentes_cdp"] = marcar_oyentes(pg) if ("dialogos" in sondas or "activar" in sondas) else 0
        if "dialogos" in sondas:
            r = pg.evaluate(JS_DISPARADORES, [sel_extra, max_posibles])
            info["disparadores"] = [dict(d, clave=clave_disparador(d)) for d in r["disparadores"]]
            info["dialogos_en_dom"], info["cerrados_en_dom"] = r["dialogos_en_dom"], r["cerrados_en_dom"]
        if "activar" in sondas:
            info["activables"] = pg.evaluate(JS_ACTIVABLES, 200)
        if "fallas" in sondas:
            info["normal"] = estado(pg)
            info["controles"] = pg.evaluate(JS_CONTROLES, max_controles)
        # todo lo que pide durante la carga y la espera, también lo que llega tarde (Alpine, un fetch tras otro); lo
        # que se repite en muchas páginas queda como «de fondo» y se prueba una vez
        info["al_cargar_fetch"] = sorted({(x["metodo"], ruta_de(x["url"])) for x in p.pedidas})
        info["sondeo"] = sorted({x[2] for x in p.peticiones if x[0] > p.t_carga and x[3] in ("fetch", "xhr", "other")}
                                | {ruta_de(c["url"]) for c in p.cortadas if c["t"] > p.t_carga})
        info["consola"] = len(p.consola)
        return info
    finally:
        p.cerrar()


# ---------------------------------------------------------------- diálogos

JS_INFO_DIALOGO = r"""
(d) => {
  const rol = d.getAttribute('role') || (d.tagName === 'DIALOG' ? 'dialog (nativo)' : '');
  let nombre = d.getAttribute('aria-label') || '';
  const ids = (d.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean);
  if (!nombre && ids.length) nombre = ids.map(i => (document.getElementById(i) || {}).innerText || '').join(' ').trim();
  const foc = [...d.querySelectorAll('a[href],button,input,select,textarea,[tabindex]:not([tabindex="-1"])')]
    .filter(e => !e.disabled && window.__sondaVisible(e));
  const a = document.activeElement;
  return {rol, nombre: nombre.replace(/\s+/g, ' ').slice(0, 80), aria_modal: d.getAttribute('aria-modal'),
          id: d.id || '', firma: window.__sondaFirma(d), enfocables: foc.length,
          foco_dentro: d.contains(a), foco_en: window.__sondaFirma(a) + ' «' + window.__sondaTexto(a) + '»'};
}
"""

# espera a que el diálogo termine de abrirse: evento shown.bs.modal (Bootstrap 4 y 5) o, si no es de Bootstrap, que no
# quede ninguna animación ni transición en marcha dentro de él
JS_ESCUCHAR_BS = r"""
() => {
  window.__sondaShown = 0; window.__sondaHidden = 0;
  if (!window.__sondaEscucha) {
    window.__sondaEscucha = true;
    document.addEventListener('shown.bs.modal', () => window.__sondaShown++, true);
    document.addEventListener('hidden.bs.modal', () => window.__sondaHidden++, true);
    document.addEventListener('shown.bs.offcanvas', () => window.__sondaShown++, true);
    document.addEventListener('hidden.bs.offcanvas', () => window.__sondaHidden++, true);
    const jq = window.jQuery;
    if (jq && jq.fn && jq.fn.modal) { jq(document).on('shown.bs.modal', () => window.__sondaShown++);
                                       jq(document).on('hidden.bs.modal', () => window.__sondaHidden++); }
  }
}
"""
JS_ABIERTO_DEL_TODO = r"""
(d) => {
  const quietas = !(d.getAnimations ? d.getAnimations({subtree: true}) : []).some(a => a.playState === 'running');
  const bs = d.classList.contains('modal') || d.classList.contains('offcanvas');
  return quietas && (!bs || window.__sondaShown > 0 || d.classList.contains('show') && !d.classList.contains('fade'));
}
"""
JS_CERRADO_DEL_TODO = r"""
(d) => {
  const abierto = window.__sondaDialogos().includes(d);
  const quietas = !(d.getAnimations ? d.getAnimations({subtree: true}) : []).some(a => a.playState === 'running');
  const bs = d.classList.contains('modal') || d.classList.contains('offcanvas');
  return !abierto && quietas && (!bs || window.__sondaHidden > 0 || !document.body.classList.contains('modal-open'));
}
"""


def esperar(pg, js, arg, tope_ms):
    try:
        pg.wait_for_function(js, arg=arg, timeout=tope_ms, polling=50)
        return True
    except Exception:  # noqa: BLE001
        return False


def captura_dialogo(pg, nombre, n):
    if sin_capturas:
        return ""
    try:
        dir_capturas.mkdir(parents=True, exist_ok=True)
        ruta = dir_capturas / f"{nombre}__{n:02d}.png"
        pg.screenshot(path=str(ruta), timeout=10000)
        return str(ruta)
    except Exception:  # noqa: BLE001
        return ""


def sondeo_de(p, global_sondeo):
    return set(global_sondeo) | {x[2] for x in p.peticiones if p.cargada and x[0] > p.t_carga and x[0] < getattr(p, "t_toque", 1e18)}


def probar_abierto(p, dlg, etiqueta, firma, n_captura, disp=None, nombre_disp=""):
    """Las comprobaciones de un diálogo ya abierto. disp = localizador del disparador (None si se abrió al cargar)."""
    pg = p.page
    esperar(pg, JS_ABIERTO_DEL_TODO, dlg, 2000)
    out = []
    i = dlg.evaluate(JS_INFO_DIALOGO)
    cap = captura_dialogo(pg, p.nombre, n_captura)
    extra = {"captura": cap} if cap else {}
    if not i["rol"]:
        out.append(caso("dialogos", p.nombre, "el diálogo no tiene rol", etiqueta + ": sin role=dialog", "WCAG 4.1.2",
                        firma=firma, **extra))
    if not i["nombre"]:
        out.append(caso("dialogos", p.nombre, "el diálogo no tiene nombre accesible",
                        etiqueta + ": sin aria-labelledby ni aria-label que den texto", "WCAG 4.1.2", firma=firma, **extra))
    if not i["foco_dentro"]:
        out.append(caso("dialogos", p.nombre, "el foco no entra en el diálogo", etiqueta + f": el foco sigue en {i['foco_en']}",
                        "WCAG 2.4.3", firma=firma, **extra))
        dlg.evaluate("d => { const f = d.querySelector('button,a[href],input,select,textarea,[tabindex]'); (f || d).focus() }")
    inicial = pg.evaluate_handle("() => document.activeElement")
    # Tab no se escapa. Salir del documento (a la barra del navegador) y volver a entrar en el diálogo con el Tab
    # siguiente es lo que hace también un <dialog> nativo: no cuenta como escape.
    escapa, sale_al_navegador = None, False
    for tecla, veces in (("Tab", min(i["enfocables"] + 2, 25)), ("Shift+Tab", 3)):
        for _ in range(veces):
            pg.keyboard.press(tecla)
            pg.wait_for_timeout(40)
            if dlg.evaluate("d => d.contains(document.activeElement)"):
                continue
            if pg.evaluate("() => !document.activeElement || document.activeElement === document.body"):
                pg.keyboard.press(tecla)
                pg.wait_for_timeout(60)
                if dlg.evaluate("d => d.contains(document.activeElement)"):
                    sale_al_navegador = True
                    continue
            escapa = f"{tecla} lleva el foco a " + pg.evaluate(
                "() => { const a = document.activeElement; return (!a || a === document.body) ? 'body (fuera del diálogo)' :"
                " window.__sondaFirma(a) + ' «' + window.__sondaTexto(a) + '»' }")
            break
        if escapa:
            break
    if escapa:
        out.append(caso("dialogos", p.nombre, "Tab saca el foco del diálogo", etiqueta + ": " + escapa, "WCAG 2.4.3",
                        firma=firma, **extra))
    try:
        if dlg.evaluate("(d, e) => d.contains(e)", inicial):
            inicial.as_element().focus()
        else:
            dlg.evaluate("d => { const f = d.querySelector('button,a[href],input,select,textarea,[tabindex]'); (f || d).focus() }")
    except Exception:  # noqa: BLE001
        pass
    pg.evaluate("() => { window.__sondaHidden = 0; }")
    pg.keyboard.press("Escape")
    esperar(pg, JS_CERRADO_DEL_TODO, dlg, 1500)
    abierto = dlg.evaluate("d => window.__sondaDialogos().includes(d)")
    sucia = False
    if abierto:
        out.append(caso("dialogos", p.nombre, "Escape no cierra el diálogo", etiqueta, "WCAG 2.1.2", firma=firma, **extra))
        boton = dlg.query_selector("[data-bs-dismiss],[data-dismiss],.btn-close,[aria-label*=errar],[aria-label*=lose],button[value=cancel]")
        try:
            if boton:
                boton.click(timeout=2000)
                esperar(pg, JS_CERRADO_DEL_TODO, dlg, 1500)
        except Exception:  # noqa: BLE001
            pass
        if dlg.evaluate("d => window.__sondaDialogos().includes(d)"):
            return {"casos": out + [caso("dialogos", p.nombre, "no se pudo cerrar el diálogo para seguir", etiqueta,
                                         "—", "no evaluado", firma, **extra)], "sucia": True, "cerrado": False}
        sucia = True
    como_cierra = " con el botón" if abierto else " con Escape"
    foco = pg.evaluate("() => { const a = document.activeElement; return (a === document.body || !a) ? 'body (perdido)' :"
                       " window.__sondaFirma(a) + ' «' + window.__sondaTexto(a) + '»' }")
    if disp is None:
        if foco.startswith("body"):
            out.append(caso("dialogos", p.nombre, "diálogo abierto al cargar: al cerrarlo, el foco se pierde",
                            etiqueta + f": tras cerrar{como_cierra}, el foco está en {foco} (no hay disparador al que "
                            "volver; debería ir al principio del contenido)", "WCAG 2.4.3", "aviso", firma, **extra))
    else:
        conectado = disp.count() > 0 and disp.first.evaluate("e => e.isConnected && window.__sondaVisible(e)")
        if not conectado:
            if foco.startswith("body"):
                out.append(caso("dialogos", p.nombre, "el foco se pierde: el disparador ya no está",
                                etiqueta + f": tras cerrar{como_cierra}, el disparador desapareció y el foco está en {foco}",
                                "WCAG 2.4.3", firma=firma, **extra))
        else:
            vuelve = disp.first.evaluate("e => e === document.activeElement || e.contains(document.activeElement)")
            if not vuelve:
                out.append(caso("dialogos", p.nombre, "el foco no vuelve al disparador al cerrar",
                                etiqueta + f": tras cerrar{como_cierra}, el foco está en {foco}", "WCAG 2.4.3",
                                firma=firma, **extra))
    if not out or all(c["resultado"] == "aviso" for c in out):
        out.append(caso("dialogos", p.nombre, "diálogo correcto", etiqueta + ": rol, nombre «" + i["nombre"][:40] +
                        "», foco dentro, Tab dentro" + (" (sale a la barra del navegador y vuelve)" if sale_al_navegador else "")
                        + ", Escape cierra" + (", foco vuelve" if disp is not None else ""), "—", "cumple", firma, **extra))
    return {"casos": out, "sucia": sucia, "cerrado": True}


JS_HABILITAR = r"""
(i) => {
  // marca la primera casilla sin marcar de la lista (fuera de diálogos) y dice si el disparador se habilita
  const d = document.querySelector('[data-sonda-disparador="' + i + '"]');
  const raiz = (d && (d.closest('form') || d.closest('main') || d.closest('section'))) || document.body;
  const casillas = [...document.querySelectorAll('input[type=checkbox]:not(:checked)')]
    .filter(c => window.__sondaVisible(c) && !c.disabled && !c.closest('dialog,.modal,[role=dialog]'));
  casillas.sort((a, b) => (raiz.contains(b) ? 1 : 0) - (raiz.contains(a) ? 1 : 0));
  const c = casillas.find(x => !x.closest('thead')) || casillas[0];
  if (!c) return null;
  c.click();
  return window.__sondaFirma(c) + ' «' + window.__sondaTexto(c.closest('tr,li,label,.card') || c) + '»';
}
"""


def probar_disparador(p, d, n_captura, global_sondeo):
    pg = p.page
    disp = pg.locator(f'[data-sonda-disparador="{d["i"]}"]')
    if not disp.count() or not disp.first.is_visible():
        return {"no_evaluado": "el disparador ya no está o no se ve al ir a pulsarlo"}
    seleccion = ""
    if d.get("deshabilitado"):
        seleccion = pg.evaluate(JS_HABILITAR, d["i"]) or ""
        pg.wait_for_timeout(250)
        if not seleccion or disp.first.evaluate("e => !!(e.disabled || e.getAttribute('aria-disabled') === 'true')"):
            return {"deshabilitado": True}
    sondeo = sondeo_de(p, global_sondeo)
    p.t_toque = time.time()
    pg.evaluate(JS_ESCUCHAR_BS)
    antes = pg.evaluate("() => window.__sondaDialogos().length")
    n_nat, n_cort, n_nav, n_ven = len(p.nativos), len(p.cortadas), p.navegaciones, len(p.ventanas)
    t_clic = time.time()
    try:
        disp.first.focus()
        enfocado = disp.first.evaluate("e => e === document.activeElement || e.contains(document.activeElement)")
        disp.first.click(timeout=3000)
    except Exception as e:  # noqa: BLE001 — tapado, se mueve o el navegador no responde
        return {"no_evaluado": f"el clic falla: {type(e).__name__}: {(str(e).splitlines() or [''])[0][:90]}", "sucia": True}
    dlg = None
    for _ in range(15):
        pg.wait_for_timeout(100)
        if len(p.nativos) > n_nat:
            return {"nativo": p.nativos[-1]}
        if p.navegaciones > n_nav or any(c["motivo"] == "navegación" for c in p.cortadas[n_cort:]):
            return {"navega": next((c["url"] for c in p.cortadas[n_cort:] if c["motivo"] == "navegación"), pg.url)}
        if len(p.ventanas) > n_ven:
            return {"navega": "ventana nueva: " + p.ventanas[-1]}
        try:
            h = pg.evaluate_handle("(n) => { const l = window.__sondaDialogos(); return l.length > n ? l[l.length - 1] : null }", antes)
        except Exception:  # noqa: BLE001 — el documento cambió (una navegación que no se vio como tal)
            return {"navega": pg.url}
        dlg = h.as_element()
        if dlg:
            break
    if not dlg:
        envios = [c for c in p.cortadas[n_cort:] if c["metodo"] in ENVIO and c["t"] - t_clic < 2.5
                  and ruta_de(c["url"]) not in sondeo]
        if envios:
            c = envios[0]
            if d["como"] == "botón de peligro" or PELIGRO.search(d["texto"] + " " + d["firma"]):
                return {"casos": [caso("dialogos", p.nombre, "envía sin pedir confirmación",
                                       f"{d['firma']} «{d['texto']}» → {c['metodo']} {ruta_de(c['url'])} (cortado)", "B8",
                                       "falla", d["firma"])], "sucia": True}
            # no es de peligro: envía algo y después quizá abre un diálogo, que con la petición cortada no se ve
            return {"casos": [caso("dialogos", p.nombre, "envía al pulsar: el diálogo que abra después no se probó",
                                   f"{d['firma']} «{d['texto']}» → {c['metodo']} {ruta_de(c['url'])} (cortado; {d['como']})",
                                   "—", "no evaluado", d["firma"])], "sucia": True}
        # no abre nada: si el control desaparece (quitar una fila), ¿dónde queda el foco?
        try:
            sigue = disp.count() > 0 and disp.first.evaluate("e => e.isConnected && window.__sondaVisible(e)")
            foco_body = pg.evaluate("() => !document.activeElement || document.activeElement === document.body")
        except Exception:  # noqa: BLE001
            sigue, foco_body = True, False
        if not sigue and foco_body and enfocado:      # el foco estaba en él (si no recibe el foco, no lo pierde)
            return {"casos": [caso("dialogos", p.nombre, "el foco se pierde: el control desaparece al activarlo",
                                   f"{d['firma']} «{d['texto']}»: tras pulsarlo ya no está y el foco queda en body",
                                   "WCAG 2.4.3", "falla", d["firma"])], "sucia": True}
        return {"nada": True, "sucia": len(p.cortadas) > n_cort or not sigue}
    nombre_disp = f"{d['firma']} «{d['texto']}»"
    i_firma = dlg.evaluate("d => window.__sondaFirma(d) + (d.id ? '#' + d.id : '')")
    etiqueta = (f"diálogo {i_firma} abierto con {nombre_disp} ({d['como']}"
                + (f"; con {seleccion} marcada antes" if seleccion else "") + ")")
    r = probar_abierto(p, dlg, etiqueta, i_firma, n_captura, disp=disp, nombre_disp=nombre_disp)
    r["sucia"] = r["sucia"] or len(p.cortadas) > n_cort or bool(seleccion)
    return r


def sonda_dialogos(ctx, nombre, url, info, propios, limite, global_sondeo):
    casos, res = [], Counter()
    p = Pestana(ctx, nombre, url).abrir()
    n_cap = 0
    try:
        pg = p.page
        pg.wait_for_timeout(min(espera, 1500))     # lo que se pinta después de cargar (Alpine, fetch)
        # 1) diálogo abierto al cargar: se prueba sin disparador y se cierra para poder probar lo de detrás
        abiertos = pg.evaluate("() => window.__sondaDialogos().length")
        if abiertos:
            pg.evaluate(JS_ESCUCHAR_BS)
            dlg = pg.evaluate_handle("() => window.__sondaDialogos()[0]").as_element()
            fi = dlg.evaluate("d => window.__sondaFirma(d) + (d.id ? '#' + d.id : '')")
            casos.append(caso("dialogos", nombre, "hay un diálogo abierto al cargar", f"{fi} abierto sin pulsar nada"
                              + (" (lo abre el «#» de la URL)" if "#" in url else ""), "WCAG 2.4.3", "aviso", fi))
            n_cap += 1
            r = probar_abierto(p, dlg, f"diálogo {fi} abierto al cargar", fi, n_cap)
            casos.extend(r["casos"])
            res["probados"] += 1
            if not r.get("cerrado"):
                casos.append(caso("dialogos", nombre, "lo que hay detrás del diálogo abierto al cargar no se probó",
                                  "el diálogo no se cierra", "—", "no evaluado", fi))
                return casos, dict(res)
        marcar_oyentes(pg)
        lista = pg.evaluate(JS_DISPARADORES, [sel_extra, max_posibles])["disparadores"]
        for d in lista:
            d["clave"] = clave_disparador(d)
        hechos = set()
        sucia = False
        for d in lista:
            d["clave"] = clave_disparador(d)
            if d["clave"] in hechos or d["clave"] not in propios:
                continue
            hechos.add(d["clave"])
            if time.time() > limite:
                casos.append(caso("dialogos", nombre, "sin probar por el tope de tiempo",
                                  f"{len([x for x in lista if x['clave'] in propios and x['clave'] not in hechos]) + 1} "
                                  f"disparadores sin probar (--tope-pagina {tope_pagina:g} s)", "—", "no evaluado"))
                res["sin_probar_por_tope"] += 1
                break
            if sucia:
                p.cerrar()
                p = Pestana(ctx, nombre, url).abrir()
                pg = p.page
                pg.wait_for_timeout(min(espera, 1500))
                if pg.evaluate("() => window.__sondaDialogos().length"):
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(600)
                marcar_oyentes(pg)
                nueva = {clave_disparador(x): x for x in pg.evaluate(JS_DISPARADORES, [sel_extra, max_posibles])["disparadores"]}
                if d["clave"] not in nueva:
                    casos.append(caso("dialogos", nombre, "no se pudo probar", f"{d['firma']} «{d['texto']}»: no aparece "
                                      "al volver a abrir la página", "—", "no evaluado", d["firma"]))
                    continue
                d = dict(nueva[d["clave"]], clave=d["clave"])
                sucia = False
            try:
                n_cap += 1
                r = probar_disparador(p, d, n_cap, global_sondeo)
            except Exception as e:  # noqa: BLE001 — el clic recargó la página u otra cosa: se anota y se sigue con otra
                casos.append(caso("dialogos", nombre, "no se pudo probar", f"{d['firma']} «{d['texto']}»: "
                                  f"{type(e).__name__}: {str(e).splitlines()[0][:100]}", "—", "no evaluado", d["firma"]))
                sucia = True
                continue
            if r is None:
                continue
            if r.get("no_evaluado"):
                res["no_evaluados"] += 1
                casos.append(caso("dialogos", nombre, "no se pudo probar", f"{d['firma']} «{d['texto']}»: {r['no_evaluado']}",
                                  "—", "no evaluado", d["firma"]))
                sucia = sucia or r.get("sucia", False)
                continue
            visto = propios[d["clave"]]
            extra = {"visto_tambien_en": len(visto) - 1, "paginas_tambien": visto[1:21]} if len(visto) > 1 else {}
            if r.get("deshabilitado"):
                res["deshabilitados_sin_poder_habilitar"] += 1
                continue
            if r.get("nativo"):
                if r["nativo"].startswith("confirm"):
                    res["nativos"] += 1
                    casos.append(caso("dialogos", nombre, "confirmación con confirm() nativo", f"{d['firma']} «{d['texto']}»: "
                                      f"{r['nativo']}", "B8", "aviso", d["firma"], **extra))
                else:                       # un alert() (a menudo, el error de la petición que la guardia cortó)
                    res["alertas_nativas"] += 1
                sucia = True
                continue
            if r.get("navega"):
                res["disparadores_que_navegan"] += 1
                sucia = True
                continue
            if r.get("nada"):
                res["sin_dialogo"] += 1
                sucia = r.get("sucia", False)
                continue
            if r.get("cerrado") is not None:          # abrió un diálogo (no solo envió o desapareció)
                res["probados"] += 1
            for c in r["casos"]:
                c.update(extra)
            casos.extend(r["casos"])
            sucia = r["sucia"]
    finally:
        p.cerrar()
    res["disparadores"] = len(info.get("disparadores", []))
    res["propios"] = len({d["clave"] for d in info.get("disparadores", []) if d["clave"] in propios})
    res["ya_probados_en_otra"] = len({d["clave"] for d in info.get("disparadores", [])}) - res["propios"]
    res["dialogos_en_dom"] = info.get("dialogos_en_dom", 0)
    res["posibles"] = sum(1 for d in info.get("disparadores", []) if d["como"] == "posible")
    return casos, dict(res)


# ---------------------------------------------------------------- teclado

JS_TECLADO_PREP = r"""
() => {
  const st = document.createElement('style');
  st.textContent = '*,*::before,*::after{transition:none!important;animation:none!important;scroll-behavior:auto!important}';
  document.head.appendChild(st);
  const P = ['outlineStyle','outlineWidth','outlineColor','outlineOffset','boxShadow','borderTopColor','borderRightColor',
             'borderBottomColor','borderLeftColor','borderTopWidth','borderBottomWidth','backgroundColor','color',
             'textDecorationLine','backgroundImage','filter'];
  const PS = ['content','outlineStyle','outlineWidth','boxShadow','backgroundColor','borderTopColor','borderBottomColor','opacity'];
  window.__sondaSig = e => {
    const o = {};
    if (!e || e.nodeType !== 1) return o;
    const s = getComputedStyle(e);
    P.forEach(p => o[p] = s[p]);
    for (const ps of ['::before', '::after']) { const q = getComputedStyle(e, ps); PS.forEach(p => o[ps + p] = q[p]); }
    return o;
  };
  window.__sondaSigTotal = e => {
    const o = {e: window.__sondaSig(e), hermano: window.__sondaSig(e.nextElementSibling)};
    let a = e.parentElement;
    for (let n = 1; n <= 4 && a && a !== document.body; n++, a = a.parentElement) o['antepasado' + n] = window.__sondaSig(a);
    return o;
  };
  const INTER = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex],[onclick],[role=button],' +
                '[role=link],[role=tab],[role=checkbox],[role=radio],[role=menuitem],[role=switch],[role=option],' +
                '[contenteditable=""],[contenteditable=true]';
  let ini = document.getElementById('__sonda_inicio');
  if (!ini) {
    ini = document.createElement('span');
    ini.id = '__sonda_inicio'; ini.tabIndex = -1; ini.style.cssText = 'position:absolute;top:0;left:0;width:1px;height:1px';
    document.body.prepend(ini);
  }
  window.scrollTo(0, 0);
  ini.focus();
  // un diálogo con trampa de foco (Bootstrap) roba el foco al primer elemento enfocable de dentro: la referencia «sin
  // foco» se tomaría CON foco. Se quita y, si vuelve, lo que lo tenga queda sin referencia.
  if (document.activeElement && document.activeElement !== ini && document.activeElement !== document.body) document.activeElement.blur();
  const act = document.activeElement;
  window.__sondaRef = new Map();
  const todos = [...document.querySelectorAll(INTER)];
  let sinRef = 0;
  todos.forEach((e, k) => {
    e.setAttribute('data-sonda-k', k);
    if (act && act !== document.body && act !== ini && (e === act || e.contains(act))) { sinRef++; return; }
    window.__sondaRef.set(String(k), window.__sondaSigTotal(e));
  });
  return {n: todos.length, sin_ref_por_foco: sinRef};
}
"""

JS_TECLADO_PASO = r"""
() => {
  const e = document.activeElement;
  if (!e || e === document.body || e === document.documentElement || e.id === '__sonda_inicio') return null;
  if (!e.hasAttribute('data-sonda-k') && !e.hasAttribute('data-sonda-n'))
    e.setAttribute('data-sonda-n', 'n' + (window.__sondaN = (window.__sondaN || 0) + 1));
  const k = e.getAttribute('data-sonda-k');
  const unico = k !== null ? k : e.getAttribute('data-sonda-n');
  const r = e.getBoundingClientRect();
  const s = getComputedStyle(e);
  const visible = r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && +s.opacity > 0.01 &&
                  r.right > 0 && r.bottom > -window.scrollY - 5 && r.left < document.documentElement.scrollWidth;
  let cambios = null;
  if (k !== null && window.__sondaRef.has(k)) {
    const ref = window.__sondaRef.get(k), ahora = window.__sondaSigTotal(e);
    cambios = [];
    for (const parte in ahora)
      for (const p in ahora[parte]) if (ref[parte] && ref[parte][p] !== ahora[parte][p]) cambios.push(parte + '.' + p);
  }
  return {k, unico, firma: window.__sondaFirma(e), texto: window.__sondaTexto(e), visible, cambios,
          tabindex: e.getAttribute('tabindex'), y: Math.round(r.top + window.scrollY), iframe: e.tagName === 'IFRAME'};
}
"""

JS_TECLADO_SIN_LLEGAR = r"""
(alcanzados) => {
  const ok = new Set(alcanzados);
  const ROL = /^(button|link|tab|checkbox|radio|menuitem|switch|option)$/;
  const COMPUESTO = '[role=tablist],[role=menubar],[role=menu],[role=radiogroup],[role=listbox],[role=tree],[role=grid],[role=toolbar],.nav-tabs,.nav-pills';
  const out = [];
  const modal = document.querySelector('[data-sonda-modal]');
  document.querySelectorAll('[data-sonda-k]').forEach(e => {
    if (ok.has(e.getAttribute('data-sonda-k')) || !window.__sondaVisible(e) || e.closest('[inert]')) return;
    if (modal && !modal.contains(e)) return;      // detrás de un diálogo modal abierto: inalcanzable a propósito
    if (e.disabled || e.closest('fieldset[disabled]')) return;
    const nativo = e.matches('a[href],button,input,select,textarea,summary');
    const control = nativo || e.hasAttribute('onclick') || ROL.test(e.getAttribute('role') || '');
    if (!control) return;                         // un tabindex=-1 sin más es un destino de foco, no un control
    const enfocable = window.__sondaEnfocable(e);
    // grupo con tabindex rotatorio: pestañas, menús, listas, radios con el mismo name
    let grupo = null, miembros = [];
    const cont = e.closest(COMPUESTO);
    if (e.matches('input[type=radio]') && e.name) {
      const raiz = e.form || document;
      miembros = [...raiz.querySelectorAll('input[type=radio]')].filter(x => x.name === e.name);
      grupo = 'radio «' + e.name + '»';
    } else if (cont) {
      miembros = [...cont.querySelectorAll('[data-sonda-k]')].filter(x => x.closest(COMPUESTO) === cont &&
        (x.matches('[role=tab],[role=menuitem],[role=option],[role=radio],[role=treeitem],[role=gridcell],[data-bs-toggle=tab],[data-bs-toggle=pill],.nav-link')));
      grupo = window.__sondaFirma(cont);
    }
    const alcanzado = miembros.find(x => ok.has(x.getAttribute('data-sonda-k')));
    out.push({k: e.getAttribute('data-sonda-k'), firma: window.__sondaFirma(e), texto: window.__sondaTexto(e), enfocable,
              grupo, desde: alcanzado ? alcanzado.getAttribute('data-sonda-k') : null, tam_grupo: miembros.length,
              motivo: !enfocable ? (nativo ? 'tabindex=-1 en un control' : 'onclick o rol de control sin foco posible') : 'no salió en el recorrido'});
  });
  const positivos = [...document.querySelectorAll('[tabindex]')].filter(e => e.tabIndex > 0).map(e => window.__sondaFirma(e));
  return {sin_llegar: out, tabindex_positivo: positivos};
}
"""


def con_flechas(pg, pendientes):
    """Prueba las flechas desde el miembro alcanzado de cada grupo. Devuelve el conjunto de k a los que se llega."""
    llega = set()
    por_desde = defaultdict(list)
    for x in pendientes:
        por_desde[x["desde"]].append(x)
    for desde, xs in por_desde.items():
        objetivo = {x["k"] for x in xs}
        n = min(max(x["tam_grupo"] for x in xs) + 1, 30)
        for tecla in ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp"):
            if objetivo <= llega:
                break
            try:
                pg.locator(f'[data-sonda-k="{desde}"]').first.focus()
            except Exception:  # noqa: BLE001
                break
            for _ in range(n):
                pg.keyboard.press(tecla)
                k = pg.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-sonda-k')")
                if k in objetivo:
                    llega.add(k)
    return llega


def recorrido(pg, nombre, limite, sufijo=""):
    prep = pg.evaluate(JS_TECLADO_PREP)
    n_inter = prep["n"]
    orden, vistos, completo, atrapado = [], set(), False, None
    primero, salio, seguidos, cortado_por_tope = None, False, 0, False
    modal_abierto = pg.evaluate("() => window.__sondaDialogos().filter(d => d.matches('dialog:modal,[aria-modal=true],"
                                ".modal.show')).map(d => (d.setAttribute('data-sonda-modal', '1'), window.__sondaFirma(d)))")
    for _ in range(max_tab):
        if time.time() > limite:
            cortado_por_tope = True
            break
        pg.keyboard.press("Tab")
        r = pg.evaluate(JS_TECLADO_PASO)
        if r is None:
            if salio:
                completo = True
                break
            salio = True
            continue
        clave = r["unico"]
        if orden and clave == orden[-1]["unico"]:
            seguidos += 1
            if seguidos > 15:
                atrapado = r
                break
            continue
        seguidos = 0
        if primero is None:
            primero = clave
        elif clave == primero:
            completo = True
            break
        if clave in vistos:
            atrapado = r
            break
        vistos.add(clave)
        orden.append(r)
        if r["iframe"]:
            completo = False
    sin_foco = [r for r in orden if r["cambios"] == [] and r["visible"]]
    invisibles = [r for r in orden if not r["visible"] and not r["cambios"]]
    sin_ref = sum(r["cambios"] is None for r in orden)
    alc = [r["k"] for r in orden if r["k"] is not None]
    lleg = pg.evaluate(JS_TECLADO_SIN_LLEGAR, alc)
    candidatos = [x for x in lleg["sin_llegar"] if completo or not x["enfocable"]]
    flechas = set()
    con_grupo = [x for x in candidatos if x["desde"] is not None]
    if con_grupo and time.time() < limite:
        flechas = con_flechas(pg, con_grupo)
    sin_llegar = [x for x in candidatos if x["k"] not in flechas]
    casos = []
    for r in sin_foco:
        casos.append(caso("teclado", nombre, "sin foco visible",
                          f"{r['firma']} «{r['texto']}»: con foco y sin él, mismo contorno, sombra, borde, fondo y color "
                          "(en él, sus pseudoelementos, cuatro antepasados y el hermano siguiente)" + sufijo,
                          "C11", firma=r["firma"]))
    for r in invisibles:
        casos.append(caso("teclado", nombre, "el foco cae en un elemento invisible",
                          f"{r['firma']} «{r['texto']}» (tamaño cero, oculto o fuera de la página)" + sufijo, "WCAG 2.4.7",
                          firma=r["firma"]))
    for x in sin_llegar:
        extra = f" (grupo {x['grupo']}: tampoco con las flechas)" if x["desde"] is not None else ""
        casos.append(caso("teclado", nombre, "control al que no se llega con Tab",
                          f"{x['firma']} «{x['texto']}»: {x['motivo']}{extra}" + sufijo, "B10", firma=x["firma"]))
    for f in lleg["tabindex_positivo"]:
        casos.append(caso("teclado", nombre, "tabindex positivo (cambia el orden)", f + sufijo, "WCAG 2.4.3", "aviso", f))
    if atrapado:
        casos.append(caso("teclado", nombre, "el foco queda atrapado",
                          f"tras {len(orden)} pasos vuelve a {atrapado['firma']} «{atrapado['texto']}» sin pasar por el principio"
                          + sufijo, "WCAG 2.1.2", firma=atrapado["firma"]))
    if cortado_por_tope:
        casos.append(caso("teclado", nombre, "recorrido cortado por el tope de tiempo", f"{len(orden)} pasos en "
                          f"--tope-pagina {tope_pagina:g} s; lo no alcanzado no se cuenta" + sufijo, "—", "no evaluado"))
    elif not completo and not atrapado:
        casos.append(caso("teclado", nombre, "recorrido cortado", f"{len(orden)} pasos (--max-tab {max_tab}); los "
                          "controles enfocables no alcanzados no se cuentan" + sufijo, "—", "no evaluado"))
    res = {"interactivos": n_inter, "pasos": len(orden), "completo": completo, "sin_foco_visible": len(sin_foco),
           "invisibles": len(invisibles), "sin_referencia": sin_ref, "sin_referencia_por_foco": prep["sin_ref_por_foco"],
           "sin_llegar": len(sin_llegar), "con_flechas": len(flechas),
           "orden": [f"{r['firma']} «{r['texto']}»" for r in orden[:400]]}
    return casos, res, modal_abierto


def sonda_teclado(ctx, nombre, url, limite):
    p = Pestana(ctx, nombre, url).abrir()
    pg = p.page
    try:
        casos, res, modal = recorrido(pg, nombre, limite)
        if modal:
            casos.append(caso("teclado", nombre, "recorrido dentro de un diálogo abierto al cargar",
                              f"{modal[0]} está abierto y modal: primero se recorre él y, tras cerrarlo, la página", "—",
                              "aviso", modal[0]))
            pg.evaluate(JS_ESCUCHAR_BS)
            dlg0 = pg.evaluate_handle("() => window.__sondaDialogos()[0]").as_element()
            pg.keyboard.press("Escape")
            if dlg0:
                esperar(pg, JS_CERRADO_DEL_TODO, dlg0, 2500)
            pg.wait_for_timeout(300)
            if pg.evaluate("() => window.__sondaDialogos().length"):
                b = pg.query_selector(".modal.show [data-bs-dismiss], .modal.show .btn-close, dialog[open] button[value=cancel]")
                if b:
                    try:
                        b.click(timeout=2000)
                        if dlg0:
                            esperar(pg, JS_CERRADO_DEL_TODO, dlg0, 2500)
                        pg.wait_for_timeout(300)
                    except Exception:  # noqa: BLE001
                        pass
            if pg.evaluate("() => window.__sondaDialogos().length"):
                casos.append(caso("teclado", nombre, "lo que hay detrás del diálogo abierto al cargar no se recorrió",
                                  "el diálogo no se cierra con Escape ni con su botón", "—", "no evaluado", modal[0]))
            else:
                # la trampa de foco del diálogo puede seguir activa unos instantes tras cerrarse (Bootstrap la quita al
                # final de la transición): se espera a que el foco se quede donde se pone
                for _ in range(30):
                    if pg.evaluate("() => { const i = document.getElementById('__sonda_inicio'); if (!i) return true; "
                                   "i.focus(); return document.activeElement === i; }"):
                        break
                    pg.wait_for_timeout(100)
                pg.evaluate("() => document.querySelectorAll('[data-sonda-modal],[data-sonda-k],[data-sonda-n]').forEach(e => "
                            "{ e.removeAttribute('data-sonda-modal'); e.removeAttribute('data-sonda-k'); e.removeAttribute('data-sonda-n'); })")
                c2, r2, _ = recorrido(pg, nombre, limite, " (tras cerrar el diálogo abierto al cargar)")
                casos += c2
                res = {k: (res[k] + r2[k] if isinstance(res.get(k), int) and not isinstance(res.get(k), bool) else r2[k])
                       for k in r2}
                res["completo"] = r2["completo"]
    finally:
        p.cerrar()
    return casos, res


# ---------------------------------------------------------------- activar con el teclado

JS_EFECTO_INI = r"""
(i) => {
  window.__sondaVigilar();
  window.__sondaMut.lista = [];
  const e = document.querySelector('[data-sonda-act="' + i + '"]');
  window.__sondaActEl = e;
  window.__sondaActAntes = e ? {cls: e.className && String(e.className), aria: ['aria-expanded','aria-pressed','aria-checked','aria-selected']
    .map(a => e.getAttribute(a)).join('|'), checked: e.checked} : null;
  window.__sondaActUrl = location.href;
  window.__sondaActDlg = window.__sondaDialogos().length;
}
"""
JS_EFECTO_INI_SEL = r"""
(sel) => {
  window.__sondaVigilar();
  window.__sondaMut.lista = [];
  const e = document.querySelector(sel);
  window.__sondaActEl = e;
  window.__sondaActAntes = e ? {cls: e.className && String(e.className), aria: ['aria-expanded','aria-pressed','aria-checked','aria-selected']
    .map(a => e.getAttribute(a)).join('|'), checked: e.checked} : null;
  window.__sondaActUrl = location.href;
  window.__sondaActDlg = window.__sondaDialogos().length;
}
"""
JS_VIVOS = r"""
() => { window.__sondaVivos = [...new Set(window.__sondaMut.lista)]; window.__sondaMut.lista = []; return window.__sondaVivos.length; }
"""
JS_EFECTO_FIN = r"""
() => {
  const vivos = window.__sondaVivos || [];
  const mut = [...new Set(window.__sondaMut.lista)].filter(t => t.isConnected !== false && !vivos.some(v => v === t || v.contains(t)));
  const e = window.__sondaActEl;
  const ahora = e ? {cls: e.className && String(e.className), aria: ['aria-expanded','aria-pressed','aria-checked','aria-selected']
    .map(a => e.getAttribute(a)).join('|'), checked: e.checked} : null;
  const a = document.activeElement;
  return {mutaciones: mut.length, donde: mut.slice(0, 3).map(t => window.__sondaFirma(t)),
          estado: JSON.stringify(ahora) !== JSON.stringify(window.__sondaActAntes),
          url: location.href !== window.__sondaActUrl, dialogos: window.__sondaDialogos().length > window.__sondaActDlg,
          conectado: !!(e && e.isConnected && window.__sondaVisible(e)),
          foco: (!a || a === document.body) ? 'body' : window.__sondaFirma(a) + ' «' + window.__sondaTexto(a) + '»'};
}
"""


def _categorias(senales):
    """Qué clase de efecto: navegar, abrir algo, enviar o pedir, o cambiar la página."""
    out = set()
    for x in senales:
        for clave in ("navega", "ventana", "diálogo", "selector de ficheros", "descarga", "envía", "pide", "cambia"):
            if clave in x:
                out.add({"ventana": "navega", "pide": "envía"}.get(clave, clave))
    return out


def efecto(p, accion, sondeo):
    try:
        return _efecto(p, accion, sondeo)
    except Exception as e:  # noqa: BLE001 — el clic no llega (tapado, se mueve): no se sabe qué hace
        return [], {"conectado": True, "foco": "?", "error": f"{type(e).__name__}: {str(e).splitlines()[0][:80]}"}


def _efecto(p, accion, sondeo):
    """Hace la acción y dice qué cambió (lo que cambia solo en la página no cuenta)."""
    pg = p.page
    pg.evaluate(JS_VIVOS)
    pg.wait_for_timeout(350)
    pg.evaluate(JS_VIVOS)        # lo que cambió en esa espera, sin tocar nada, es «vivo» (relojes, contadores)
    n_c, n_p, n_v, n_f, n_n, n_d, n_nat = (len(p.cortadas), len(p.pedidas), len(p.ventanas), len(p.ficheros),
                                           p.navegaciones, len(p.descargas), len(p.nativos))
    t0 = time.time()
    accion()
    pg.wait_for_timeout(800)
    try:
        r = pg.evaluate(JS_EFECTO_FIN)
    except Exception:  # noqa: BLE001 — el documento cambió: navegó
        r = {"mutaciones": 0, "donde": [], "estado": False, "url": True, "dialogos": False, "conectado": False, "foco": "?"}
    senales = []
    if r["dialogos"]:
        senales.append("abre un diálogo")
    if r["url"] or p.navegaciones > n_n or any(c["motivo"] == "navegación" for c in p.cortadas[n_c:]):
        senales.append("navega")
    if len(p.ventanas) > n_v:
        senales.append("abre una ventana")
    if len(p.ficheros) > n_f:
        senales.append("abre el selector de ficheros")
    if len(p.descargas) > n_d:
        senales.append("descarga")
    if len(p.nativos) > n_nat:
        senales.append("abre un " + p.nativos[-1].split(":")[0] + "() nativo")
    env = [c for c in p.cortadas[n_c:] if c["metodo"] in ENVIO and ruta_de(c["url"]) not in sondeo]
    if env:
        senales.append(f"envía {env[0]['metodo']} {ruta_de(env[0]['url'])} (cortado)")
    ped = [x for x in p.pedidas[n_p:] if ruta_de(x["url"]) not in sondeo and x["t"] >= t0]
    if ped:
        senales.append(f"pide {ped[0]['metodo']} {ruta_de(ped[0]['url'])}")
    if r["estado"]:
        senales.append("cambia su estado (clase, aria-*, checked)")
    if r["mutaciones"]:
        senales.append(f"cambia el DOM ({r['mutaciones']} elementos: {', '.join(r['donde'])})")
    return senales, r


JS_DENTRO_K = r"""
([act, k]) => {
  // el control número k (enfocable y visible) de dentro de una fila o tarjeta: el mismo criterio que dentroDe()
  const fila = document.querySelector('[data-sonda-act="' + act + '"]');
  if (!fila) return null;
  const xs = [...fila.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex]')]
    .filter(y => window.__sondaEnfocable(y) && window.__sondaVisible(y) && !y.disabled);
  if (k >= xs.length) return {total: xs.length};
  xs[k].setAttribute('data-sonda-dentro-k', k);
  return {total: xs.length, firma: window.__sondaFirma(xs[k]), texto: window.__sondaTexto(xs[k]),
          casilla: xs[k].matches('input[type=checkbox],input[type=radio]')};
}
"""


def otro_de_dentro(ctx, nombre, url, clave, s, global_sondeo, maximo=4):
    """El primer control de dentro de una fila hace con el teclado otra cosa que la fila con el clic: ¿lo hace otro de
    los suyos? Prueba los siguientes (hasta `maximo`), cada uno en una página limpia. Devuelve ((control, efecto) del
    primero que hace lo mismo (la misma clase de efecto) o None si ninguno, cuántos controles tiene la fila dentro o
    None si no se supo)."""
    total = None
    for k in range(1, maximo + 1):
        q = Pestana(ctx, nombre, url).abrir()
        try:
            q.page.wait_for_timeout(min(espera, 1500))
            marcar_oyentes(q.page)
            fila = {y["clave"]: y for y in q.page.evaluate(JS_ACTIVABLES, 200)}.get(clave)
            if not fila:
                return None, total
            x = q.page.evaluate(JS_DENTRO_K, [fila["i"], k])
            total = (x or {}).get("total", total)
            if not x or "firma" not in x:
                return None, total
            sel = f'[data-sonda-dentro-k="{k}"]'
            q.page.evaluate(JS_EFECTO_INI_SEL, sel)
            s3 = []
            for tecla in (("Space", "Enter") if x["casilla"] else ("Enter", "Space")):
                q.page.locator(sel).first.focus()
                s3, _ = efecto(q, lambda: q.page.keyboard.press(tecla), sondeo_de(q, global_sondeo))
                if s3:
                    break
            if s3 and (_categorias(s) & _categorias(s3)):
                return (f"{x['firma']} «{x['texto']}»", s3), total
        finally:
            q.cerrar()
    return None, total


def sonda_activar(ctx, nombre, url, info, propios, limite, global_sondeo):
    casos, res = [], Counter()
    lista = [a for a in info.get("activables", []) if a["clave"] in propios]
    vistos = set()
    lista = [a for a in lista if not (a["clave"] in vistos or vistos.add(a["clave"]))][:max_activables]
    res["activables"] = len(info.get("activables", []))
    res["propios"] = len(lista)
    if not lista:
        return casos, dict(res)
    p = None
    limpia = False
    try:
        for a in lista:
            if time.time() > limite:
                casos.append(caso("activar", nombre, "sin probar por el tope de tiempo",
                                  f"{len(lista) - res['probados']} controles sin probar (--tope-pagina {tope_pagina:g} s)",
                                  "—", "no evaluado"))
                break
            if not limpia:
                if p:
                    p.cerrar()
                p = Pestana(ctx, nombre, url).abrir()
                p.page.wait_for_timeout(min(espera, 1500))
                marcar_oyentes(p.page)
                actuales = {x["clave"]: x for x in p.page.evaluate(JS_ACTIVABLES, 200)}
                limpia = True
            x = actuales.get(a["clave"])
            if not x:
                casos.append(caso("activar", nombre, "control sin probar", f"{a['firma']} «{a['texto']}»: no aparece al "
                                  "volver a abrir la página", "—", "no evaluado", a["firma"]))
                continue
            pg = p.page
            sel = f'[data-sonda-act="{x["i"]}"]'
            etiqueta = f"{x['firma']} «{x['texto']}»" + (f" (rol {x['rol']})" if x["rol"] else "")
            visto = propios[a["clave"]]
            extra = {"visto_tambien_en": len(visto) - 1, "paginas_tambien": visto[1:21]} if len(visto) > 1 else {}
            sondeo = sondeo_de(p, global_sondeo)
            p.t_toque = time.time()
            res["probados"] += 1
            pg.evaluate(JS_EFECTO_INI, x["i"])
            if not x["enfocable"]:
                # no recibe el foco: el teclado no puede activarlo. ¿Hace algo con el clic?
                s, r = efecto(p, lambda: pg.locator(sel).first.click(timeout=3000), sondeo)
                limpia = not s
                if r.get("error"):
                    casos.append(caso("activar", nombre, "control sin probar", f"{etiqueta}: {r['error']}", "—",
                                      "no evaluado", x["firma"], **extra))
                    continue
                if not s:
                    res["sin_efecto"] += 1
                    if x.get("fila"):
                        res["probados"] -= 1          # una fila con cursor de mano que no hace nada: no era un control
                    continue
                d = x.get("dentro")
                if d:
                    # ¿hace el control de dentro con el teclado lo que la fila con el clic? En una página limpia.
                    q = Pestana(ctx, nombre, url).abrir()
                    try:
                        q.page.wait_for_timeout(min(espera, 1500))
                        marcar_oyentes(q.page)
                        otra = {y["clave"]: y for y in q.page.evaluate(JS_ACTIVABLES, 200)}.get(a["clave"])
                        s2 = []
                        if otra and otra.get("dentro"):
                            sel_d = f'[data-sonda-dentro="{otra["dentro"]["n"]}"]'
                            q.page.evaluate(JS_EFECTO_INI_SEL, sel_d)
                            for tecla in (("Space", "Enter") if d["tipo"] == "casilla" else ("Enter", "Space")):
                                q.page.locator(sel_d).first.focus()
                                s2, _ = efecto(q, lambda: q.page.keyboard.press(tecla), sondeo_de(q, global_sondeo))
                                if s2:
                                    break
                    finally:
                        q.cerrar()
                    nd = f"{d['firma']} «{d['texto']}»"
                    if not (otra and otra.get("dentro")):
                        casos.append(caso("activar", nombre, "control sin probar", f"{etiqueta}: el control de dentro "
                                          f"({nd}) no aparece al volver a abrir la página", "—", "no evaluado",
                                          x["firma"], **extra))
                    elif s2 and not (_categorias(s) & _categorias(s2)):
                        otro, total_dentro = otro_de_dentro(ctx, nombre, url, a["clave"], s, global_sondeo)
                        if otro:
                            casos.append(caso("activar", nombre, "se activa con el control de dentro",
                                              f"{etiqueta}: la fila no recibe el foco; con el clic {', '.join(s[:1])}; su "
                                              f"control {otro[0]} con el teclado {', '.join(otro[1][:1])} (el primero, "
                                              f"{nd}, hace otra cosa)", "—", "cumple", x["firma"], **extra))
                        elif total_dentro and total_dentro > 5:
                            # solo se prueban 5 (el primero y 4 más): el bueno puede estar más allá; no se sabe
                            casos.append(caso("activar", nombre, "no evaluado (más de 5 controles dentro)",
                                              f"{etiqueta}: con el clic la fila {', '.join(s[:1])}; su {d['tipo']} {nd} "
                                              f"con el teclado {', '.join(s2[:1])}, y ninguno de los 4 siguientes hace lo "
                                              f"del clic; la fila tiene {total_dentro} controles dentro y solo se prueban "
                                              f"5", "—", "no evaluado", x["firma"], **extra))
                        else:
                            casos.append(caso("activar", nombre, "ningún control de dentro hace lo de la fila",
                                              f"{etiqueta}: con el clic la fila {', '.join(s[:1])}; su {d['tipo']} {nd} con "
                                              f"el teclado {', '.join(s2[:1])}, y ningún otro control de dentro (hasta 4 "
                                              f"más) hace lo del clic: con el teclado no se puede hacer", "WCAG 2.1.1",
                                              firma=x["firma"], **extra))
                    elif s2:
                        casos.append(caso("activar", nombre, "se activa con el control de dentro",
                                          f"{etiqueta}: la fila no recibe el foco; con el clic {', '.join(s[:1])}; su "
                                          f"{d['tipo']} {nd} con el teclado {', '.join(s2[:1])}", "—", "cumple",
                                          x["firma"], **extra))
                    else:
                        casos.append(caso("activar", nombre, "el clic hace algo y ni el control ni el de dentro se activan "
                                          "con el teclado", f"{etiqueta}: el clic {', '.join(s[:2])}; su {d['tipo']} {nd} "
                                          "recibe el foco, pero Intro y Espacio no hacen nada", "WCAG 2.1.1",
                                          firma=x["firma"], **extra))
                    continue
                casos.append(caso("activar", nombre, "el clic hace algo y el control no recibe el foco",
                                  f"{etiqueta}: el clic {', '.join(s[:2])}; con el teclado no se llega (tabindex "
                                  f"{'-1' if x['nativo'] else 'ausente'})", "WCAG 2.1.1", firma=x["firma"], **extra))
                continue
            hecho = []
            for tecla in ("Enter", "Space"):
                pg.locator(sel).first.focus()
                s, r = efecto(p, lambda: pg.keyboard.press(tecla), sondeo)
                if s:
                    hecho = [tecla, s, r]
                    break
            if hecho:
                limpia = False
                tecla, s, r = hecho
                nombre_tecla = {"Enter": "Intro", "Space": "Espacio"}[tecla]
                if not r["conectado"] and r["foco"] == "body" and "navega" not in s and "abre un diálogo" not in s:
                    casos.append(caso("activar", nombre, "el foco se pierde: el control desaparece al activarlo",
                                      f"{etiqueta}: con {nombre_tecla} {', '.join(s[:2])}, el control ya no está y el foco "
                                      "queda en body", "WCAG 2.4.3", firma=x["firma"], **extra))
                elif x["rol"] in ("button", "") and tecla == "Space" and not x["nativo"]:
                    casos.append(caso("activar", nombre, "solo Espacio activa el control (Intro no)",
                                      f"{etiqueta}: Intro no hace nada; Espacio {', '.join(s[:2])}", "WCAG 2.1.1", "aviso",
                                      x["firma"], **extra))
                else:
                    casos.append(caso("activar", nombre, f"{nombre_tecla} activa el control",
                                      f"{etiqueta}: {', '.join(s[:2])}", "—", "cumple", x["firma"], **extra))
                continue
            # el teclado no hace nada: ¿y el clic?
            s, r = efecto(p, lambda: pg.locator(sel).first.click(timeout=3000), sondeo)
            if s:
                limpia = False
                casos.append(caso("activar", nombre, "el clic hace algo y el teclado no",
                                  f"{etiqueta}: recibe el foco, pero Intro y Espacio no hacen nada; el clic "
                                  f"{', '.join(s[:2])}", "WCAG 2.1.1", firma=x["firma"], **extra))
                if not r["conectado"] and r["foco"] == "body" and "navega" not in s:
                    casos.append(caso("activar", nombre, "el foco se pierde: el control desaparece al activarlo",
                                      f"{etiqueta}: tras el clic el control ya no está y el foco queda en body",
                                      "WCAG 2.4.3", firma=x["firma"], **extra))
            else:
                res["sin_efecto"] += 1
                casos.append(caso("activar", nombre, "ni el clic ni el teclado hacen nada visible",
                                  f"{etiqueta}: sin cambios en el DOM, sin diálogo, sin navegación ni peticiones", "—",
                                  "no evaluado", x["firma"], **extra))
    finally:
        if p:
            p.cerrar()
    return casos, dict(res)


# ---------------------------------------------------------------- peticiones que fallan


def juzgar(antes, despues, consola):
    nuevas = [l for l in despues["lineas"] if l not in set(antes["lineas"])]
    nuevas_alertas = [a for a in despues["alertas"] if a not in set(antes["alertas"])]
    errores = [l for l in nuevas + nuevas_alertas if ERROR_TXT.search(l) and len(l) < 300]
    if errores:
        return "dice el error", f"«{errores[0][:100]}»"
    if despues["giros"] or despues["cargando"]:
        return "se queda cargando", ", ".join((despues["cargando"] + despues["giros"])[:3])
    return "en silencio", f"sin texto de error nuevo; {len(consola)} errores en la consola" + (
        f" («{consola[0][:80]}»)" if consola else "")


def sonda_fallas(ctx, nombre, url, info, propios_ctrl, fondo, fondo_propio, limite, global_sondeo):
    casos = []
    normal = info.get("normal") or {"lineas": [], "alertas": [], "giros": [], "cargando": []}
    pedidas = info.get("al_cargar_fetch", [])
    propias = sorted({r for _, r in pedidas if r not in fondo})
    controles = info.get("controles", [])
    resumen = {"pide_al_cargar": len(pedidas), "urls_al_cargar": sorted({r for _, r in pedidas})[:10],
               "propias_al_cargar": len(propias), "de_fondo_al_cargar": len({r for _, r in pedidas if r in fondo}),
               "controles": len(controles), "controles_que_piden": 0,
               "normal_cargando": normal["cargando"] + normal["giros"]}
    if normal["cargando"] or normal["giros"]:
        casos.append(caso("fallas", nombre, "se queda cargando sin ningún fallo",
                          f"tras {espera} ms sin fallar nada: {', '.join((normal['cargando'] + normal['giros'])[:3])}",
                          "R5", "aviso"))
    texto_modo = {"500": "con un 500", "red": "con la red caída"}
    # 1) al cargar, fallando solo lo propio; y lo de fondo que le toca probar a esta página
    pruebas = []
    if propias:
        pruebas.append(("propias", lambda ruta: ruta not in fondo, ""))
    for ruta in fondo_propio:
        pruebas.append(("fondo", (lambda r0: (lambda ruta: ruta == r0))(ruta),
                        f" petición de fondo {ruta} (en {fondo[ruta]} páginas; se prueba solo aquí)"))
    for tipo, filtro, nota in pruebas:
        for modo in ("500", "red"):
            comprobar_tope(limite)
            q = Pestana(ctx, nombre, url)
            q.fallo, q.fallar = modo, filtro
            try:
                q.abrir()
                q.page.wait_for_timeout(espera)
                v, prueba = juzgar(normal, estado(q.page), q.consola)
                fallaron = sorted({ruta_de(x["url"]) for x in q.pedidas if x["fallo"]})
            finally:
                q.cerrar()
            if not fallaron:
                continue
            casos.append(caso("fallas", nombre, f"al cargar, {texto_modo[modo]}: {v}" + (" (petición de fondo)" if tipo == "fondo" else ""),
                              f"{len(fallaron)} fetch/XHR fallando ({', '.join(fallaron[:3])}"
                              f"{'…' if len(fallaron) > 3 else ''}){nota}; {prueba}", "R8",
                              "cumple" if v == "dice el error" else "falla", "fondo:" + fallaron[0] if tipo == "fondo" else "",
                              modo=modo, veredicto=v, urls=fallaron[:20]))
    # 2) controles principales con los fetch/XHR fallando (los de fondo y el sondeo no se atribuyen al clic)
    mios = [c for c in controles if f"{c['firma']}|{c['texto']}" in propios_ctrl]
    resumen["controles_ya_probados"] = len(controles) - len(mios)
    resumen["sin_peticion"] = []          # claves pulsadas que aquí no pidieron nada (se prueban en otra página)
    vistos_500 = set()
    for modo in ("500", "red"):
        if not mios:
            break
        comprobar_tope(limite)
        q = Pestana(ctx, nombre, url).abrir()
        probados = 0
        try:
            q.page.wait_for_timeout(min(espera, 1500))        # lo que se pinta tarde (Alpine, fetch), como en el reconocimiento
            actuales = {f"{x['firma']}|{x['texto']}": x for x in q.page.evaluate(JS_CONTROLES, max_controles)}
            sondeo = sondeo_de(q, global_sondeo) | set(fondo)
            q.fallo = modo
            for c in mios:
                comprobar_tope(limite)
                clave_c = f"{c['firma']}|{c['texto']}"
                x = actuales.get(clave_c)
                loc = q.page.locator(f'[data-sonda-control="{x["i"]}"]') if x else None
                if not x or not loc.count() or not loc.first.is_visible():
                    if modo == "500":
                        casos.append(caso("fallas", nombre, "control sin probar", f"{c['firma']} «{c['texto']}»: no aparece "
                                          "o no se ve al volver a abrir la página", "R8", "no evaluado", c["firma"]))
                    continue
                antes = estado(q.page)
                n_ped, n_con = len(q.pedidas), len(q.consola)
                q.t_toque = time.time()
                try:
                    loc.first.click(timeout=3000)
                except Exception as e:  # noqa: BLE001
                    if modo == "500":
                        casos.append(caso("fallas", nombre, "control sin probar", f"{c['firma']} «{c['texto']}»: el clic "
                                          f"falla ({type(e).__name__})", "R8", "no evaluado", c["firma"]))
                    continue
                q.page.wait_for_timeout(min(espera, 1500))
                fallidas = [x for x in q.pedidas[n_ped:] if x["fallo"]]
                nuevas = [x for x in fallidas if ruta_de(x["url"]) not in sondeo]
                if fallidas and not nuevas:
                    resumen["solo_sondeo"] = resumen.get("solo_sondeo", 0) + 1
                if not nuevas and modo == "500":
                    resumen["sin_peticion"].append(clave_c)
                if nuevas and modo == "500":
                    vistos_500.add(clave_c)
                if nuevas:
                    probados += 1
                    v, prueba = juzgar(antes, estado(q.page), q.consola[n_con:])
                    casos.append(caso("fallas", nombre, f"al pulsar, {texto_modo[modo]}: {v}",
                                      f"{c['firma']} «{c['texto']}» → {len(nuevas)} fetch/XHR fallando "
                                      f"({nuevas[0]['metodo']} {ruta_de(nuevas[0]['url'])[-60:]}); {prueba}", "R8",
                                      "cumple" if v == "dice el error" else "falla", c["firma"], modo=modo, veredicto=v))
                q.page.keyboard.press("Escape")
                q.page.wait_for_timeout(150)
        finally:
            q.cerrar()
        if modo == "500":
            resumen["controles_que_piden"] = probados
            mios = [c for c in mios if f"{c['firma']}|{c['texto']}" in vistos_500]   # la red caída, solo con los que piden
        if not probados:
            break
    return casos, resumen


# ---------------------------------------------------------------- recorrido


def nuevo_contexto(nav):
    return nav.new_context(viewport={"width": 1440, "height": 900}, locale=idioma, color_scheme=tema)


def _pid_driver(cm):
    """PID del proceso driver de Playwright de este hilo (de él cuelgan sus navegadores). Interno de Playwright: si no
    está, None y el vigía solo avisa."""
    try:
        return cm._connection._transport._proc.pid
    except Exception:  # noqa: BLE001
        return None


def _matar_arbol(pid):
    try:
        if os.name == "nt":
            import subprocess
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=30)
        else:
            import signal
            os.killpg(os.getpgid(pid), signal.SIGKILL)
    except Exception:  # noqa: BLE001
        pass


COLGADAS = {}
REINTENTOS = []          # fase 3 de fallas: qué control se probó en qué otra página            # elemento -> segundos que llevaba cuando el vigía cerró su navegador


def en_paralelo(trabajo, lista, etiqueta):
    """Reparte la lista entre navegadores. trabajo(ctx, elemento) -> resultado. Devuelve {elemento: resultado o error}.
    Si un elemento pasa de --tope-pagina + 30 s (una llamada sin tope dentro del navegador), el vigía cierra ese
    navegador: el elemento sale como colgado y el hilo sigue con los demás con un navegador nuevo."""
    out, sin_medir = {}, []
    lotes = [lista[i::paralelo] for i in range(paralelo)]

    def arrancar_nav():
        cm = sync_playwright()
        pw = cm.__enter__()
        nav = pw.chromium.launch()
        return cm, nav, nuevo_contexto(nav), _pid_driver(cm)

    def cerrar_nav(cm, nav):
        for f in (lambda: nav.close(), lambda: cm.__exit__(None, None, None)):
            try:
                f()
            except Exception:  # noqa: BLE001
                pass

    def lote(elems):
        cm, nav, ctx, pid = arrancar_nav()
        yo = threading.get_ident()
        try:
            for e in elems:
                if time.time() > t_fin_global:
                    with cerrojo:
                        sin_medir.append(e)
                    continue
                EN_CURSO[yo] = (e, time.time(), pid)
                try:
                    r = trabajo(ctx, e)
                except Exception as ex:  # noqa: BLE001
                    r = {"error": f"{type(ex).__name__}: {str(ex).splitlines()[0][:160] if str(ex) else ''}"}
                EN_CURSO.pop(yo, None)
                if e in COLGADAS:
                    # el vigía cerró este navegador: lo que haya salido de la página no vale; navegador nuevo
                    r = {"error": f"colgada: el navegador no respondía y se cerró a los {COLGADAS[e]:.0f} s "
                                  f"(--tope-pagina {tope_pagina:g} s + 30)"}
                    if isinstance(out.get(e), dict) and "pagina" in out.get(e, {}):
                        pass
                    cerrar_nav(cm, nav)
                    cm, nav, ctx, pid = arrancar_nav()
                elif isinstance(r, dict) and "error" in r and "pagina" not in r:
                    try:     # un contexto roto no arrastra a las siguientes
                        ctx.close()
                    except Exception:  # noqa: BLE001
                        pass
                    try:
                        ctx = nuevo_contexto(nav)
                    except Exception:  # noqa: BLE001 — el navegador entero cayó
                        cerrar_nav(cm, nav)
                        cm, nav, ctx, pid = arrancar_nav()
                elif isinstance(r, dict) and r.get("errores") and any("Target" in v or "closed" in v
                                                                      for v in r["errores"].values()):
                    cerrar_nav(cm, nav)
                    cm, nav, ctx, pid = arrancar_nav()
                out[e] = r
        finally:
            EN_CURSO.pop(yo, None)
            cerrar_nav(cm, nav)

    parar_vigia = threading.Event()

    def vigia():
        avisado = set()
        while not parar_vigia.wait(5):
            for hilo, (e, t0, pid) in list(EN_CURSO.items()):
                lleva = time.time() - t0
                if lleva > tope_pagina + 30 and e not in COLGADAS:
                    COLGADAS[e] = lleva
                    log(f"  aviso: {e} lleva {lleva:.0f} s ({etiqueta}), más que --tope-pagina {tope_pagina:g} s: "
                        + ("se cierra su navegador y se sigue con las demás" if pid else
                           "no se puede cerrar su navegador; espera al tope global"))
                    if pid:
                        _matar_arbol(pid)
                elif lleva > tope_pagina + 60 and (e, t0) not in avisado and not pid:
                    avisado.add((e, t0))

    threading.Thread(target=vigia, daemon=True).start()
    ex = ThreadPoolExecutor(paralelo)
    futuros = [ex.submit(lote, l) for l in lotes if l]
    # último recurso: si aun así algo no vuelve pasado el tope global, se sale con lo que haya y se dice qué faltó
    hechos, pendientes = esperar_futuros(futuros, timeout=max(60, t_fin_global - time.time() + 240))
    for f in hechos:
        if f.exception():
            log(f"  [{etiqueta}] un navegador falló: {f.exception()}")
    colgado = bool(pendientes)
    parar_vigia.set()
    ex.shutdown(wait=False, cancel_futures=True)
    return out, sin_medir, colgado


def fase_reconocer():
    def trabajo(ctx, n):
        t0 = time.time()
        r = reconocer(ctx, n, dict(paginas)[n])
        log(f"  reconocida {n} ({time.time() - t0:.1f} s)")
        return r
    log(f"fase 1: reconocimiento de {len(paginas)} páginas con {paralelo} navegadores")
    return en_paralelo(trabajo, [n for n, _ in paginas], "reconocimiento")


def propietarios(info, clave_lista):
    """{clave: [páginas en el orden del adaptador]}: la primera es la que prueba."""
    donde = defaultdict(list)
    for n, _ in paginas:
        i = info.get(n)
        if not i or "error" in i:
            continue
        for c in dict.fromkeys(clave_lista(i)):
            donde[c].append(n)
    return donde


inicio = time.time()
if hasattr(adaptador, "arrancar"):
    _arrancar(adaptador)
try:
    info, sin_reconocer, colgado1 = fase_reconocer()
    # quién prueba qué (determinista: la primera página del adaptador que lo tiene)
    dueno_disp = propietarios(info, lambda i: [d["clave"] for d in i.get("disparadores", [])])
    dueno_act = propietarios(info, lambda i: [a["clave"] for a in i.get("activables", [])])
    dueno_ctrl = propietarios(info, lambda i: [f"{c['firma']}|{c['texto']}" for c in i.get("controles", [])])
    # peticiones de fondo: en muchas páginas, o declaradas por el adaptador
    medidas = [n for n in info if "error" not in info[n]]
    por_ruta = defaultdict(list)
    for n, _ in paginas:
        if n in medidas:
            for r in dict.fromkeys(r for _, r in info[n].get("al_cargar_fetch", [])):
                por_ruta[r].append(n)
    umbral = max(3, math.ceil(0.3 * len(medidas)))
    fondo = {r: len(ps) for r, ps in por_ruta.items()
             if (len(medidas) >= 3 and len(ps) >= umbral) or any(x.search(r) for x in fondo_declarado)}
    dueno_fondo = defaultdict(list)
    for r in fondo:
        dueno_fondo[por_ruta[r][0]].append(r)
    global_sondeo = set()
    for n in medidas:
        global_sondeo |= set(info[n].get("sondeo", []))

    def propios_de(dueno, n):
        return {c: ps for c, ps in dueno.items() if n in ps and (todas or ps[0] == n)}

    def trabajo(ctx, n):
        url = dict(paginas)[n]
        r = {"pagina": n, "casos": [], "resumen": {}, "errores": {}, "segundos": {}}
        i = info.get(n)
        if not i or "error" in i:
            r["errores"]["reconocimiento"] = (i or {}).get("error", "sin reconocer")
            return r
        limite = min(time.time() + tope_pagina, t_fin_global)
        for s in sondas:
            t0 = time.time()
            try:
                if time.time() > limite:
                    raise TopeDeTiempo()
                if s == "dialogos":
                    c, res = sonda_dialogos(ctx, n, url, i, propios_de(dueno_disp, n), limite, global_sondeo)
                elif s == "teclado":
                    c, res = sonda_teclado(ctx, n, url, limite)
                elif s == "activar":
                    c, res = sonda_activar(ctx, n, url, i, propios_de(dueno_act, n), limite, global_sondeo)
                else:
                    c, res = sonda_fallas(ctx, n, url, i, propios_de(dueno_ctrl, n), fondo,
                                          dueno_fondo.get(n, []) if not todas else
                                          [x for x in fondo if x in {q for _, q in i.get("al_cargar_fetch", [])}],
                                          limite, global_sondeo)
                r["casos"] += c
                r["resumen"][s] = res
            except TopeDeTiempo:
                r["casos"].append(caso(s, n, "sonda sin terminar por el tope de tiempo",
                                       f"--tope-pagina {tope_pagina:g} s o --tope {tope_total:g} s", "—", "no evaluado"))
                r["errores"][s] = "tope de tiempo"
            except Exception as e:  # noqa: BLE001
                r["errores"][s] = f"{type(e).__name__}: {str(e).splitlines()[0][:160] if str(e) else ''}"
            r["segundos"][s] = round(time.time() - t0, 1)
        log(f"  {n}: " + ", ".join(f"{s} {sum(1 for x in r['casos'] if x['sonda'] == s and x['resultado'] == 'falla')}"
                                    for s in sondas) + (f"  ERROR {r['errores']}" if r["errores"] else "")
            + f"  ({sum(r['segundos'].values()):.0f} s)")
        return r

    FASE[0] = "sondas"
    log(f"fase 2: sondas {', '.join(sondas)}" + (" (--todas)" if todas else "") + f"; tope por página {tope_pagina:g} s, "
        f"global {tope_total:g} s")
    hechos, sin_medir, colgado2 = en_paralelo(trabajo, [n for n in medidas], "sondas")
    colgado3 = False
    if "fallas" in sondas and not todas:
        pendientes = []                   # (clave, [siguientes páginas])
        for n in [x for x, _ in paginas if x in hechos]:
            for clave in (hechos[n].get("resumen", {}).get("fallas", {}) or {}).get("sin_peticion", []):
                otras = [q for q in dueno_ctrl.get(clave, []) if q != n and q in medidas][:3]
                if otras:
                    pendientes.append((clave, n, tuple(otras)))
        if pendientes:
            FASE[0] = "reintentos"
            log(f"fase 3: {len(pendientes)} controles que en su página no pidieron nada, en la siguiente que los tiene")

            def reintento(ctx, item):
                clave, origen, otras = item
                for q in otras:
                    if time.time() > t_fin_global:
                        break
                    i = info[q]
                    limite = min(time.time() + tope_pagina, t_fin_global)
                    try:
                        c, res = sonda_fallas(ctx, q, dict(paginas)[q], dict(i, controles=[x for x in i.get("controles", [])
                                              if f"{x['firma']}|{x['texto']}" == clave], al_cargar_fetch=[]),
                                              {clave: dueno_ctrl[clave]}, fondo, [], limite, global_sondeo)
                    except TopeDeTiempo:
                        return {"clave": clave, "origen": origen, "casos": [], "probada_en": q, "nota": "tope"}
                    c = [x for x in c if x["caso"].startswith("al pulsar") or x["resultado"] == "no evaluado"]
                    if c and not all(x["resultado"] == "no evaluado" for x in c):
                        for x in c:
                            x["prueba"] += f" (en {origen} no pidió nada; se prueba aquí)"
                        return {"clave": clave, "origen": origen, "casos": c, "probada_en": q}
                return {"clave": clave, "origen": origen, "casos": [], "probada_en": None}

            hechos3, _, colgado3 = en_paralelo(reintento, pendientes, "reintentos")
            for item in pendientes:
                r3 = hechos3.get(item)
                REINTENTOS.append({"control": item[0], "sin_peticion_en": item[1], "candidatas": list(item[2]),
                                   "probado_en": (r3 or {}).get("probada_en"), "casos": len((r3 or {}).get("casos", [])),
                                   "error": (r3 or {}).get("error")})
                if r3 and r3.get("casos"):
                    q = r3["probada_en"]
                    if q in hechos:
                        hechos[q]["casos"] += r3["casos"]
                        f = hechos[q]["resumen"].setdefault("fallas", {})
                        f["controles_que_piden"] = f.get("controles_que_piden", 0) + 1
                        f["reintentos_desde_otra"] = f.get("reintentos_desde_otra", 0) + 1
    colgado2 = colgado2 or colgado3
finally:
    if hasattr(adaptador, "parar"):
        try:
            adaptador.parar()
        except Exception:  # noqa: BLE001
            pass

resultados = [hechos[n] if isinstance(hechos.get(n), dict) and "pagina" in hechos[n] else
              {"pagina": n, "casos": [], "resumen": {}, "errores": {"sondas": (hechos.get(n) or {}).get("error", "sin medir")},
               "segundos": {}} for n in medidas if n in hechos]
resultados.sort(key=lambda r: orden_pag[r["pagina"]])
no_medidas = sorted(set(sin_reconocer) | set(sin_medir) | {n for n, _ in paginas if n not in hechos and n not in sin_reconocer
                                                            and n not in sin_medir},
                    key=lambda n: orden_pag[n])
errores_reconocer = {n: info[n]["error"] for n in info if "error" in info[n]}
casos = [c for r in resultados for c in r["casos"]]
with cerrojo:
    cortadas = sorted(CORTADAS, key=lambda c: (c[0] != "reconocimiento", orden_pag.get(c[1], 1e9), c[3], c[2], c[4]))
ORDEN_S = {s: i for i, s in enumerate(SONDAS)}
casos.sort(key=lambda c: (orden_pag[c["pagina"]], ORDEN_S.get(c["sonda"], 9)))


def cifras(s):
    cs = [c for c in casos if c["sonda"] == s]
    res = [r["resumen"].get(s, {}) for r in resultados]
    base = {"casos": len(cs), "falla": sum(c["resultado"] == "falla" for c in cs),
            "cumple": sum(c["resultado"] == "cumple" for c in cs), "aviso": sum(c["resultado"] == "aviso" for c in cs),
            "no_evaluado": sum(c["resultado"] == "no evaluado" for c in cs),
            "paginas_con_fallo": len({c["pagina"] for c in cs if c["resultado"] == "falla"}),
            "por_caso": dict(Counter(c["caso"] for c in cs if c["resultado"] in ("falla", "aviso")).most_common()),
            "errores_de_la_sonda": [f"{r['pagina']}: {r['errores'][s]}" for r in resultados if s in r["errores"]]}
    suma = lambda k: sum(x.get(k, 0) for x in res)  # noqa: E731
    if s == "dialogos":
        base.update(disparadores=suma("disparadores"), dialogos_probados=suma("probados"), nativos=suma("nativos"),
                    ya_probados_en_otra=suma("ya_probados_en_otra"), alertas_nativas=suma("alertas_nativas"), disparadores_distintos=len(dueno_disp),
                    posibles=suma("posibles"), sin_dialogo=suma("sin_dialogo"),
                    disparadores_que_navegan=suma("disparadores_que_navegan"),
                    deshabilitados_sin_poder_habilitar=suma("deshabilitados_sin_poder_habilitar"),
                    sin_retorno_de_foco=sum(c["caso"].startswith("el foco no vuelve") for c in cs),
                    foco_perdido_sin_disparador=sum(c["caso"].startswith("el foco se pierde") for c in cs),
                    foco_no_entra=sum(c["caso"].startswith("el foco no entra") for c in cs),
                    tab_escapa=sum(c["caso"].startswith("Tab saca") for c in cs),
                    escape_no_cierra=sum(c["caso"].startswith("Escape no") for c in cs),
                    sin_nombre=sum(c["caso"].endswith("nombre accesible") for c in cs),
                    envia_sin_confirmar=sum(c["caso"].startswith("envía sin") for c in cs),
                    capturas=sum(1 for c in cs if c.get("captura")))
    elif s == "teclado":
        base.update(pasos=suma("pasos"), recorridos_completos=sum(1 for x in res if x.get("completo")),
                    sin_foco_visible=suma("sin_foco_visible"),
                    firmas_sin_foco_visible=len({c["firma"] for c in cs if c["caso"] == "sin foco visible"}),
                    sin_llegar=suma("sin_llegar"),
                    firmas_sin_llegar=len({c["firma"] for c in cs if c["caso"].startswith("control al que no")}),
                    con_flechas=suma("con_flechas"), invisibles=suma("invisibles"), sin_referencia=suma("sin_referencia"),
                    sin_referencia_por_foco=suma("sin_referencia_por_foco"))
    elif s == "activar":
        base.update(activables=suma("activables"), probados=suma("probados"), sin_efecto=suma("sin_efecto"),
                    # también la fila cuyo control de dentro hace con el teclado otra cosa que la fila con el clic
                    teclado_no_activa=sum(c["caso"].startswith(("el clic hace algo", "ningún control de dentro"))
                                          for c in cs),
                    foco_perdido=sum(c["caso"].startswith("el foco se pierde") for c in cs),
                    activan=sum(c["resultado"] == "cumple" for c in cs))
    else:
        base.update(paginas_que_piden_al_cargar=sum(1 for x in res if x.get("pide_al_cargar")),
                    paginas_con_peticiones_propias=sum(1 for x in res if x.get("propias_al_cargar")),
                    peticiones_de_fondo=fondo,
                    controles_que_piden=suma("controles_que_piden"), controles_ya_probados_en_otra=suma("controles_ya_probados"),
                    clics_que_solo_tocan_el_sondeo=suma("solo_sondeo"),
                    veredictos=dict(Counter(c.get("veredicto") for c in cs if c.get("veredicto"))))
    return base


resumen = {s: cifras(s) for s in sondas}
datos = {"version": 3, "fecha": datetime.datetime.now().isoformat(timespec="minutes"), "origen": " ".join(sys.argv[2:]),
         "raiz": str(getattr(adaptador, "RAIZ", getattr(adaptador, "BASE", ""))), "base": str(getattr(adaptador, "BASE", "")),
         "sondas": sondas, "segundos": round(time.time() - inicio), "paginas": len(paginas),
         "paginas_adaptador": total_adaptador, "lista_paginas": [n for n, _ in paginas],
         "sin_medir": no_medidas, "errores_de_reconocimiento": errores_reconocer, "colgado": colgado1 or colgado2,
         "opciones": {"max_tab": max_tab, "controles": max_controles, "activables": max_activables,
                      "posibles": max_posibles, "espera_ms": espera, "todas": todas, "paralelo": paralelo,
                      "tope_pagina_s": tope_pagina, "tope_s": tope_total},
         "resumen": resumen, "cortadas": [dict(zip(("fase", "pagina", "metodo", "url", "motivo"), c)) for c in cortadas],
         "casos": casos,
         "peticiones_de_fondo": fondo, "sondeo": sorted(global_sondeo),
         "controles_fallas": {c: ps[:6] for c, ps in sorted(dueno_ctrl.items())},
         "reintentos_fallas": REINTENTOS,
         "capturas": str(dir_capturas) if (not sin_capturas and "dialogos" in sondas) else None,
         "segundos_por_sonda": {s: round(sum(r.get("segundos", {}).get(s, 0) for r in resultados)) for s in sondas},
         "por_pagina": {r["pagina"]: dict(r["resumen"], segundos=r.get("segundos", {}), errores=r.get("errores", {}))
                        for r in resultados}}
salida.parent.mkdir(parents=True, exist_ok=True)
salida.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------------------------------------------------------------- resumen markdown
md = [f"# Sondas funcionales ({', '.join(sondas)})", "",
      f"- {datos['fecha']} · origen servido: `{datos['raiz']}` · {datos['base']}",
      f"- {len(paginas) - len(no_medidas)} de {len(paginas)} páginas medidas ({total_adaptador} en el adaptador) · "
      f"{datos['segundos']} s con {paralelo} navegadores" + (" · --todas" if todas else
                                                              " · cada cosa repetida, en la primera página que la tiene"),
      f"- Peticiones cortadas (no GET ni HEAD, navegaciones, salidas): {len(cortadas)} "
      f"({', '.join(f'{k} {v}' for k, v in Counter(c[4] for c in cortadas).most_common())}); esas no llegaron al servidor "
      f"(la guardia no ve WebSocket, ventanas nuevas ni service workers)"]
if no_medidas:
    md.append(f"- **SIN MEDIR ({len(no_medidas)})** por el tope global ({tope_total:g} s) o un error al reconocerlas: "
              + ", ".join(no_medidas[:15]) + (" …" if len(no_medidas) > 15 else ""))
if errores_reconocer:
    md.append("- Errores al reconocer: " + "; ".join(f"{n}: {e}" for n, e in list(errores_reconocer.items())[:5]))
if colgado1 or colgado2:
    md.append("- **Aviso:** un navegador no terminó dentro del tope global; la salida lleva lo que había.")
rechazadas = sorted({r["pagina"] for r in resultados if any("ERR_CONNECTION_REFUSED" in v for v in r.get("errores", {}).values())}
                    | {n for n, e in errores_reconocer.items() if "ERR_CONNECTION_REFUSED" in e}, key=lambda n: orden_pag[n])
if rechazadas:
    md.append(f"- **EL SERVIDOR DEJÓ DE RESPONDER** (conexión rechazada) en {len(rechazadas)} páginas, desde "
              f"{rechazadas[0]}: sus cifras no valen. Comprueba el servidor y repite la medición.")
    datos["servidor_caido_en"] = rechazadas
    salida.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
md.append("")
NOMBRES = {"dialogos": "Diálogos", "teclado": "Teclado", "activar": "Activar con el teclado", "fallas": "Peticiones que fallan"}
for s in sondas:
    r = resumen[s]
    md.append(f"## {NOMBRES[s]}")
    md.append("")
    if s == "dialogos":
        md.append(f"{r['disparadores']} disparadores ({r['posibles']} «posibles», con manejador sin pistas); "
                  f"{r['dialogos_probados']} diálogos probados"
                  + (f" ({r['ya_probados_en_otra']} repetidos en otras páginas, no se repiten)" if not todas else "")
                  + f"; {r['nativos']} confirm() nativos; {r['disparadores_que_navegan']} disparadores navegan; "
                  f"{r['sin_dialogo']} pulsados sin abrir nada; {r['deshabilitados_sin_poder_habilitar']} deshabilitados "
                  f"que no se pudieron habilitar. Sin retorno de foco: **{r['sin_retorno_de_foco']}** · foco perdido "
                  f"(disparador desaparecido o diálogo al cargar): {r['foco_perdido_sin_disparador']} · foco no entra: "
                  f"{r['foco_no_entra']} · Tab escapa: {r['tab_escapa']} · Escape no cierra: {r['escape_no_cierra']} · "
                  f"sin nombre: {r['sin_nombre']} · envía sin confirmar: {r['envia_sin_confirmar']} · correctos: "
                  f"{r['cumple']}." + (f" Capturas: {r['capturas']} en `{dir_capturas}`." if r["capturas"] else ""))
    elif s == "teclado":
        md.append(f"{r['pasos']} pasos de Tab en {len(resultados)} páginas ({r['recorridos_completos']} recorridos completos). "
                  f"Sin foco visible: **{r['sin_foco_visible']}** casos en {r['firmas_sin_foco_visible']} firmas · "
                  f"controles a los que no se llega: **{r['sin_llegar']}** en {r['firmas_sin_llegar']} firmas · "
                  f"alcanzables solo con las flechas (grupos con tabindex rotatorio, no es fallo): {r['con_flechas']} · "
                  f"foco en invisibles: {r['invisibles']}.")
    elif s == "activar":
        md.append(f"{r['activables']} controles hechos a mano o con tabindex=-1; {r['probados']} probados. El teclado no "
                  f"los activa: **{r['teclado_no_activa']}** · el foco se pierde al desaparecer: **{r['foco_perdido']}** "
                  f"· se activan con el teclado: {r['activan']} · sin efecto visible ni con el clic: {r['sin_efecto']}.")
    else:
        md.append(f"{r['paginas_que_piden_al_cargar']} páginas hacen fetch/XHR al cargar ({r['paginas_con_peticiones_propias']} "
                  f"con peticiones propias); {r['controles_que_piden']} controles piden algo al pulsarlos. Peticiones de "
                  f"fondo, probadas una sola vez: " + (", ".join(f"{k} ({v} páginas)" for k, v in sorted(fondo.items())) or "ninguna")
                  + ". Veredictos: " + ", ".join(f"{k} {v}" for k, v in r["veredictos"].items()) + ".")
    if r["errores_de_la_sonda"]:
        md.append(f"La sonda falló o no terminó en {len(r['errores_de_la_sonda'])} páginas: " + "; ".join(r["errores_de_la_sonda"][:5]))
    md.append("")
    grupos = defaultdict(list)
    for c in casos:
        if c["sonda"] == s and c["resultado"] in ("falla", "aviso"):
            grupos[(c["caso"], c["firma"] or c["prueba"][:60])].append(c)
    if grupos:
        md += ["| Caso | Casos | Página | Prueba |", "|---|---:|---|---|"]
        for (texto, _), cs in sorted(grupos.items(), key=lambda kv: (-len(kv[1]), kv[0][0])):
            pags = list(dict.fromkeys(c["pagina"] for c in cs))
            tambien = max(c.get("visto_tambien_en", 0) for c in cs)
            extra = f" (y {len(pags) - 1} páginas más)" if len(pags) > 1 else ""
            if tambien:
                extra += f" (se ve también en {tambien} páginas más; no se repite)"
            cap = next((c.get("captura") for c in cs if c.get("captura")), "")
            md.append(f"| {texto}{' · aviso' if cs[0]['resultado'] == 'aviso' else ''} | {len(cs)} | {cs[0]['pagina']}{extra} | "
                      f"{cs[0]['prueba'].replace('|', '/')}" + (f" · captura `{Path(cap).name}`" if cap else "") + " |")
        md.append("")
salida.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md), flush=True)
# código de salida: 4 un navegador colgado o el servidor caído; 3 algo sin medir o «no evaluado» (manda sobre el 1);
# 1 alguna falla; 0 si no. Los avisos no son fallas.
sin_evaluar = (no_medidas or errores_reconocer or any(r.get("errores") for r in resultados)
               or any(c["resultado"] == "no evaluado" for c in casos))
codigo = (4 if (colgado1 or colgado2 or rechazadas) else 3 if sin_evaluar
          else 1 if any(c["resultado"] == "falla" for c in casos) else 0)
if codigo in (3, 4):
    print(f"Código de salida {codigo}: " + ("un navegador se colgó o el servidor dejó de responder" if codigo == 4 else
          "hay páginas sin medir o controles «no evaluado»; no cuentan como bien"), flush=True)
if colgado1 or colgado2:
    os._exit(4)                          # un hilo con el navegador colgado no dejaría terminar al intérprete
sys.exit(codigo)
