"""Medición de criterios de UX sobre páginas ya pintadas. Solo lee.

Uso:
  auditar.py salida.json --adaptador adaptador.py [opciones] [patrón ...]
  auditar.py salida.json [opciones] --urls URL [URL ...]
  auditar.py --help

Opciones (antes de --adaptador o --urls):
  --paralelo N        reparte las páginas entre N navegadores (por defecto 4). El servidor se arranca una vez.
  --sin-pixeles       no mide en píxeles el texto sobre vidrio, degradado o imagen (más rápido; queda «no evaluable»).
  --tope-pixeles N    cuántos textos y campos sobre fondo desconocido se miden en píxeles por página (600 por defecto;
                      0 = todos, más lento). Los que pasan del tope salen como «no evaluables» con ese motivo.
  --detalle           escribe además salida.detalle.jsonl con cada caso (tema, página, ámbito, zona, regla, firma,
                      detalle y el identificador del elemento) y salida.exentos.jsonl con los casos exentos y su motivo.
  --detalle-max N     casos detallados por regla y página (80 por defecto; 0 = sin corte). Los totales NO dependen
                      de él: la salida dice cuántos casos se omitieron del detalle en cada regla.
  --css REGLAS        inyecta esas reglas CSS en cada página antes de medir: mide una variante sin tocar el código.
  --contrafactual CSS mide dos veces las mismas páginas, sin y con ese CSS (encima de --css, si lo hay), y dice
                      cuántos casos de cada regla desaparecen de verdad y cuántos solo dejan de evaluarse. Deja
                      salida.json (sin el CSS), salida.contrafactual.json (con él) y salida.contrafactual.md (tabla).
                      Ejemplo: --contrafactual ".is-inactive{opacity:1!important}" responde «¿cuántos casos causa
                      esa opacidad?». Las páginas que fallan en una de las dos pasadas se reintentan una vez; las que
                      siguen fallando se quitan de la comparación y la tabla lo dice arriba, con sus nombres.
  --ruido N           mide N veces las mismas páginas (N >= 2) y lista las reglas y páginas cuyo recuento cambia entre
                      pasadas (contenido aleatorio, tiempos relativos, carga a destiempo). Deja salida.json (primera
                      pasada), salida.ruido.json y salida.ruido.md. Esas diferencias no son del cambio que se mide.
  --reloj ISO         fija la hora del navegador (p. ej. 2026-11-29T10:00:00): las fechas relativas no cambian.
  --abrir-dialogos    abre a la fuerza (solo CSS y atributos, sin ejecutar el JS de la página ni enviar nada) cada
                      diálogo cerrado al cargar (modal de Bootstrap, <dialog>, role=dialog) y mide lo de dentro. Sin
                      la opción, su contenido cuenta como «no evaluable» (C1/C2, B2b y F1), nunca como «cumple».
  --idioma xx-XX      idioma del navegador. Por defecto, el IDIOMA del adaptador; si no lo declara, el lang de <html>
                      de la primera página; si tampoco, en-US. La salida dice de dónde salió.
  --movil / --sin-movil  mide (o no) a 390 px. Por defecto se mide salvo que el adaptador diga MOVIL = False: entonces
                      las filas @movil no se miden y la salida las da como «no aplica».
  --listo SELECTOR    espera a que exista ese selector antes de medir cada página (o LISTO en el adaptador: un selector
                      o {patrón de página: selector}).
  --espera-lista MS   cuánto se espera, como mucho, a que la página esté lista (8000 por defecto): sin cambios en el
                      DOM durante 400 ms, la red en calma y sin indicadores de carga a la vista ([v-cloak], [x-cloak],
                      [aria-busy=true], .spinner-border, «Loading…», «Cargando…»). Lo que no llega a estar listo se
                      mide igual y sale en «paginas_no_listas».
  --tope-pagina S     segundos como mucho por página y configuración (120 por defecto). Lo que no dé tiempo a medir
                      en píxeles queda «no evaluable» con ese motivo.
  --espera-servidor S con REUTILIZAR_SERVIDOR=1, cuánto se espera a que servidor.py diga «estado listo» en su .vivo
                      (180 por defecto). Si no llega, no se mide nada y termina con código 4.
  --tope-global S     segundos como mucho para toda la medición (3600 por defecto; 0 = sin tope). Al llegar, no se
                      empiezan más páginas: las que faltan salen en «sin_medir_por_tope» y en «fallidas», y la
                      herramienta termina con código 3. Si un navegador no vuelve, el vigía espera 15 s más, escribe
                      lo que tiene y termina con código 4 (se colgó).

Códigos de salida: 0 todo medido y sin casos; 1 hay casos (hallazgos; los avisos B10b y B10c no cuentan); 2 uso
incorrecto; 3 algo quedó sin medir, y manda sobre el 1: páginas fallidas (también una que navega sola a otra URL,
durante la carga o después, una que responde con una página de error ≥400 que el adaptador no declara en
ESTADOS_ESPERADOS {nombre o patrón: estado}, y una cuyo servidor no responde: salen «NO MEDIDA» con el motivo),
medidas sin hacer por el tope global, o píxeles o fases de una animación cortados por --tope-pagina; 4 un navegador
se colgó (cortó el vigía) o el servidor reutilizado no llegó a «estado listo». Lo no evaluable por naturaleza (texto
de SVG o de un lienzo, diálogos cerrados) y las páginas «no listas» no cambian el código: la salida los nombra.

Lo que el medidor no puede decir con seguridad sale como «aviso a confirmar» (B10b, B10c): aparte, en «avisos», sin
contar en las cifras de hallazgos.

El adaptador es un módulo de Python del proyecto con:
  paginas(patrones) -> [(nombre, url)]   las páginas a recorrer
  preparar(page[, nombre, url])          opcional: rutas simuladas, sesión, lo que haga falta antes de navegar;
                                         si acepta nombre y url, se le pasan (sesión distinta por página)
  arrancar() / parar()                   opcionales: servidor local
  EXCEPCIONES = {regla: [trozos de firma]}     opcional: lo que el proyecto declara excepción
  SELECTORES = {principal, buscable, bloque}   opcional: selectores CSS del botón principal, de los
      desplegables con búsqueda y de los bloques donde no debe haber dos principales. Cada uno puede ser una cadena
      o una lista de selectores. Sin «principal», B1 usa las clases habituales (.btn-primary, .btn--primary,
      [data-variant=primary]…) y además todo botón relleno del color de acento de la página (el relleno opaco y
      saturado más frecuente entre los botones de enviar, sin contar los rojos o de peligro). La salida dice en
      «principal_origen» cuál se usó.
  IDIOMA = "es-ES"                       opcional: idioma del navegador (ver --idioma)
  AMBITOS = {nombre: [prefijos]}         opcional: partes de la aplicación por prefijo del nombre de página (lo que
      el proyecto declara fuera de su sistema de diseño, módulos aplazados…). La salida da los totales por ámbito.
  ZONAS = {nombre: selector}             opcional: zonas dentro de una página (un dibujo de ejemplo del manual, una vista
      previa que imita otro medio). Cada caso dice su zona; la salida reparte los totales por zona.
  MOVIL = True/False                     opcional: si la aplicación se usa en móvil. False: no se mide a 390 px.
  TEMAS = ["claro", "oscuro"]            opcional: los temas que tiene la aplicación. Una aplicación solo oscura
      pone ["oscuro"]: medir en «claro» repetiría lo mismo y doblaría las cifras. El primero es el principal
      (todas las reglas); en los demás solo cuentan las que dependen del color. El móvil va en el principal.
  TEMAS_POR_AMBITO = {ámbito: [temas]}   opcional: los temas de un ámbito que no tiene los de la aplicación (un panel
      de administración solo claro). Las páginas de ese ámbito solo se miden en sus temas; su principal es el primero.
  LISTO = selector o {patrón: selector}  opcional: ver --listo.

Recorre cada página en sus temas a 1440 px y en el principal a 390 px, inyecta medir.js y agrega por regla y por
firma (etiqueta y clases del elemento). El texto y los bordes de campo sobre vidrio, degradado o imagen, que medir.js
no puede calcular, se miden sobre los píxeles reales (pixeles.py), recorriendo la página entera. B2b (botón o enlace
sin nombre) pregunta el nombre al árbol de accesibilidad de Chromium (CDP); los glifos de iconos de uso privado (Font
Awesome…) no cuentan como nombre. Para ver los clics que no están en atributos (addEventListener, Alpine, Vue, jQuery),
inyecta antes de cargar un guion que solo anota qué elementos escuchan clics (no cambia nada de la página).

«No evaluable» no es «cumple»: cada regla cuenta aparte, con su motivo, los casos que no pudo juzgar (texto sobre un
fondo desconocido que no se midió en píxeles, texto de SVG o de un lienzo, diálogos cerrados al cargar…). Van en
«no_evaluables» y en «matriz». Los elementos dentro de aria-hidden="true" o inert no cuentan en las reglas de lector
de pantalla y teclado (F1*, B2b, N8, B10; con inert también B3 y F15): van en «exentos_aria_hidden_inert» y, con su
motivo (también «búsqueda» para F1b), en «exentos_por_motivo» y «matriz.exentos».

Cada caso del detalle lleva un identificador del elemento que no depende de la zona ni de las clases (contrato con
resumen.py --comparar): «selector» (el ancestro más cercano con id estable y posiciones :nth-child desde él), «texto»
(su texto visible normalizado), «id_elemento» (los dos juntos), «exento» (null, o el motivo) y, en F1*,
«etiqueta_no_visible» (true si tiene nombre pero su etiqueta no se ve: visually-hidden, aria-label…).

Para las cifras del informe (tablas por regla y ámbito, antes y después), usa resumen.py sobre la salida.
"""
import datetime
import importlib.util
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, wait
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
if not args or args[0] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if args else 2)

from playwright.sync_api import sync_playwright  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import pixeles  # noqa: E402
import comun_navegador as cn  # noqa: E402

salida = Path(args.pop(0))


def _opcion(nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


paralelo = max(1, int(_opcion("--paralelo", "4")))
css_variante = _opcion("--css")
contrafactual = _opcion("--contrafactual")
ruido = int(_opcion("--ruido", "0"))
reloj = _opcion("--reloj")
detalle_max = int(_opcion("--detalle-max", "80"))
tope_pixeles = _opcion("--tope-pixeles")
idioma_opcion = _opcion("--idioma")
listo_opcion = _opcion("--listo")
espera_lista = int(_opcion("--espera-lista", "15000"))
tope_pagina = float(_opcion("--tope-pagina", "120"))
tope_global = float(_opcion("--tope-global", "3600"))
espera_servidor = float(_opcion("--espera-servidor", "180"))
BANDERAS = ("--sin-pixeles", "--detalle", "--abrir-dialogos", "--movil", "--sin-movil")
con_pixeles = "--sin-pixeles" not in args
detalle = "--detalle" in args
abrir_dialogos = "--abrir-dialogos" in args
forzar_movil = True if "--movil" in args else (False if "--sin-movil" in args else None)
args = [a for a in args if a not in BANDERAS]
if contrafactual and ruido:
    _salir(2, "--contrafactual y --ruido no se combinan: lanza primero --ruido y después el contrafactual.")
if ruido == 1:
    _salir(2, "--ruido necesita al menos 2 pasadas.")
if tope_pixeles is not None:
    # con un tope propio, también se amplían las rondas que traen a la vista lo que el recorrido no enseña
    tope_pixeles = int(tope_pixeles)
    pixeles.MAX_EXTRA = tope_pixeles or 100000
adaptador = None
ruta_adaptador = None
if args and args[0] == "--adaptador":
    ruta_adaptador = Path(args[1]).resolve()
    spec = importlib.util.spec_from_file_location("adaptador_ux", ruta_adaptador)
    adaptador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adaptador)
    paginas = adaptador.paginas(args[2:])
elif args and args[0] == "--urls":
    paginas = [(u.rstrip("/").rsplit("/", 1)[-1] or "inicio", u) for u in args[1:]]
else:
    _salir(2, __doc__)
if not paginas:
    _salir(2, "Ninguna página casa con esos patrones (un patrón es el nombre exacto o termina en *).")
medir = (AQUI / "medir.js").read_text(encoding="utf-8")

ESQUEMA = {"claro": "light", "oscuro": "dark"}
temas = [t for t in (getattr(adaptador, "TEMAS", None) or ["claro", "oscuro"]) if t in ESQUEMA] if adaptador else ["claro", "oscuro"]
PRINCIPAL = temas[0]
SOLO_MOVIL = ("P1_", "B3_")           # a 390 px solo cuenta lo que depende del ancho
DEPENDE_DEL_TEMA = ("C1", "C2", "C7", "F14")

excepciones = getattr(adaptador, "EXCEPCIONES", {}) if adaptador else {}
selectores = dict(getattr(adaptador, "SELECTORES", {}) if adaptador else {})
selectores["zonas"] = getattr(adaptador, "ZONAS", {}) if adaptador else {}
selectores["tope"] = detalle_max
selectores["abrir_dialogos"] = abrir_dialogos
if tope_pixeles is not None:
    selectores["tope_pixeles"] = tope_pixeles
ambitos = getattr(adaptador, "AMBITOS", {}) if adaptador else {}
movil = getattr(adaptador, "MOVIL", None) if adaptador else None
medir_movil = forzar_movil if forzar_movil is not None else (movil is not False)
temas_por_ambito = dict(getattr(adaptador, "TEMAS_POR_AMBITO", {}) or {}) if adaptador else {}
for _a, _t in temas_por_ambito.items():
    if _a not in list(ambitos) + ["resto"]:
        _salir(2, f"TEMAS_POR_AMBITO nombra el ámbito «{_a}», que no está en AMBITOS ({', '.join(ambitos) or 'ninguno'}; "
                 f"o «resto»).")
    if not [x for x in _t if x in ESQUEMA]:
        _salir(2, f"TEMAS_POR_AMBITO[«{_a}»] no tiene ningún tema conocido ({', '.join(ESQUEMA)}).")
listo_adaptador = getattr(adaptador, "LISTO", None) if adaptador else None


def ambito_de(nombre):
    return next((a for a, prefijos in ambitos.items() if any(nombre.startswith(p) for p in prefijos)), "resto" if ambitos else "")


def temas_de(nombre):
    propios = temas_por_ambito.get(ambito_de(nombre))
    return [t for t in propios if t in ESQUEMA] if propios else temas


def principal_de(nombre):
    return temas_de(nombre)[0]


TEMAS_TODOS = list(dict.fromkeys(temas + [t for ts in temas_por_ambito.values() for t in ts if t in ESQUEMA]))
CONFIGS = [(t, 1440) for t in TEMAS_TODOS] + ([("movil", 390)] if medir_movil else [])


def aplica(config, nombre):
    return config == "movil" or config in temas_de(nombre)


def clave_de(regla, config, nombre=""):
    principal = principal_de(nombre) if nombre else PRINCIPAL
    if config == "movil":
        return regla + "@movil" if regla.startswith(SOLO_MOVIL) else None
    if config != principal:
        return regla + "@" + config if regla.startswith(DEPENDE_DEL_TEMA) else None   # lo demás ya se contó en el principal
    return regla


def listo_de(nombre):
    if listo_opcion:
        return listo_opcion
    if isinstance(listo_adaptador, str):
        return listo_adaptador
    if isinstance(listo_adaptador, dict):
        for p, sel in listo_adaptador.items():
            if nombre == p or (p.endswith("*") and nombre.startswith(p[:-1])):
                return sel
    return None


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


def exceptuado(regla, firma):
    return any(regla.startswith(r) and any(x in firma for x in firmas) for r, firmas in excepciones.items())


def _sin_pixeles(r, motivo_extra):
    """Los textos y campos marcados para píxeles que no se midieron: no evaluables de C1/C2 y F14."""
    px = r.get("pixeles", {})
    out = []
    for t in px.get("textos", []):
        out.append(["C2_contraste_boton" if t.get("boton") else "C1_contraste_texto", t["firma"], t.get("zona", ""),
                    (t.get("motivo") or "fondo desconocido") + "; " + motivo_extra, 1, "«" + t.get("texto", "") + "»"])
    for c in px.get("campos", []):
        out.append(["F14_borde_de_campo", c["firma"], c.get("zona", ""), (c.get("motivo") or "fondo desconocido") + "; " + motivo_extra, 1, ""])
    return out


# --- Guiones que se inyectan

#: antes de que cargue la página: anota qué elementos escuchan clics (addEventListener, que es lo que usan Alpine, Vue,
#: jQuery y el JS a mano). No cambia el comportamiento: llama siempre al original.
OYENTES = r"""(() => {
  if (window.__uxOyentes) return;
  const TIPOS = new Set(["click", "mousedown", "mouseup", "pointerdown", "pointerup", "touchstart", "touchend", "dblclick", "auxclick"]);
  const TECLAS = new Set(["keydown", "keyup", "keypress"]);
  const clic = new WeakMap(), teclas = new WeakMap();
  const P = EventTarget.prototype, poner = P.addEventListener, quitar = P.removeEventListener;
  const mapa = (t) => TIPOS.has(t) ? clic : (TECLAS.has(t) ? teclas : null);
  // red: peticiones en curso y oyentes que se van poniendo (un jQuery tardío engancha los clics después de cargar)
  const red = { pend: 0, ultimo: performance.now(), oy: 0, ultimoOy: performance.now() };
  P.addEventListener = function (t, f, o) {
    try {
      red.oy++; red.ultimoOy = performance.now();
      const m = mapa(t); if (m && f) { let s = m.get(this); if (!s) m.set(this, s = new Set()); s.add(f); }
    } catch (e) {}
    return poner.call(this, t, f, o);
  };
  P.removeEventListener = function (t, f, o) {
    try { const m = mapa(t); const s = m && m.get(this); if (s) s.delete(f); } catch (e) {}
    return quitar.call(this, t, f, o);
  };
  Object.defineProperty(window, "__uxOyentes", { value: { clic, teclas }, enumerable: false });
  // peticiones fetch/XHR en curso: una página que carga sus datos después del «networkidle» (Vue, Alpine) no está lista
  const fin = () => { red.pend = Math.max(0, red.pend - 1); red.ultimo = performance.now(); };
  if (window.fetch) {
    const f0 = window.fetch;
    window.fetch = function (...a) { red.pend++; red.ultimo = performance.now(); return f0.apply(this, a).finally(fin); };
  }
  const send0 = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function (...a) { red.pend++; red.ultimo = performance.now(); poner.call(this, "loadend", fin); return send0.apply(this, a); };
  Object.defineProperty(window, "__uxRed", { value: red, enumerable: false });
})();"""

#: espera a que la página esté lista: DOM quieto, sin indicadores de carga a la vista y, si se da, el selector LISTO
ESPERAR_LISTA = r"""async (o) => {
  const t0 = performance.now();
  let ultimo = performance.now();
  const obs = new MutationObserver(() => { ultimo = performance.now(); });
  obs.observe(document, { subtree: true, childList: true, characterData: true });
  const vis = (el) => el.checkVisibility && el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && el.getBoundingClientRect().width > 0;
  const pendientes = () => {
    const p = [];
    if (o.listo) { let ok = false; try { ok = !!document.querySelector(o.listo); } catch (e) { p.push("selector LISTO no válido: " + o.listo); } if (!ok) p.push("no aparece " + o.listo); }
    for (const sel of ["[v-cloak]", "[x-cloak]", "[aria-busy=true]", ".spinner-border", ".spinner-grow"]) {
      const n = [...document.querySelectorAll(sel)].filter(vis).length;
      if (n) p.push(n + " × " + sel);
    }
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) {
      if (/^\s*(loading|cargando)(\s*(\.\.\.|…))?\s*$/i.test(t.nodeValue) && t.parentElement && vis(t.parentElement)) { p.push("texto «" + t.nodeValue.trim() + "»"); break; }
    }
    return p;
  };
  const red = window.__uxRed;
  const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
  // lentitud del hilo principal (CPU cargada o frenada): una cuenta fija que en una máquina libre tarda ~3 ms. Las
  // ventanas de calma se alargan en proporción (hasta 10 veces)
  const lento = (() => { const a = performance.now(); let x = 0; for (let i = 0; i < 1000000; i++) x += i % 7; return Math.min(10, Math.max(1, (performance.now() - a) / o.calibre)); })();
  const quieto = o.quieto * lento, muestra = o.muestra * lento, max = Math.min(o.max * Math.min(lento, 4), o.tope);
  // huella: nodos, texto visible y oyentes puestos. Dos muestras iguales separadas por «muestra» ms = estable
  const huella = () => [document.getElementsByTagName("*").length, document.body ? document.body.innerText.length : 0, red ? red.oy : 0].join("/");
  const ocioso = () => new Promise((r) => (window.requestIdleCallback
    ? requestIdleCallback((d) => r(!d.didTimeout), { timeout: 300 }) : setTimeout(() => r(true), 100)));
  let p = pendientes(), listo = false, h = "", motivo = "";
  while (performance.now() - t0 < max) {
    const libre = await ocioso();
    await dormir(50);
    const ahora = performance.now();
    if (!libre) { motivo = "el hilo principal no queda libre"; continue; }
    if (document.readyState !== "complete") { motivo = "el documento no termina de cargar"; continue; }
    if (ahora - ultimo < quieto) { motivo = "el DOM sigue cambiando"; continue; }
    if (red && (red.pend > 0 || ahora - red.ultimo < quieto)) { motivo = "peticiones fetch/XHR"; continue; }
    if (red && ahora - red.ultimoOy < quieto) { motivo = "se siguen poniendo oyentes"; continue; }
    const h1 = huella();
    await dormir(muestra);
    h = huella();
    if (h1 !== h) { motivo = "la página cambia entre dos muestras"; continue; }
    p = pendientes();
    if (!p.length) { listo = true; break; }
  }
  obs.disconnect();
  if (!listo) {
    p = pendientes();
    if (red && red.pend > 0) p.push(red.pend + " peticiones fetch/XHR en curso");
    if (!p.length) p.push(motivo + " (esperados " + Math.round(max) + " ms)");
  }
  return { listo, ms: Math.round(performance.now() - t0), pendientes: listo ? [] : p, huella: h || huella(), lento: Math.round(lento * 10) / 10 };
}"""

#: congela animaciones y transiciones antes de medir, para medir un estado determinista: las finitas se llevan a su
#: final (finish) y las infinitas se pausan en su primer fotograma (currentTime 0); las transiciones se anulan. Sin
#: esto, el contraste de un texto con una animación infinita de opacidad (un «pulse» de carga) depende del momento.
CONGELAR = r"""() => {
  let finitas = 0, infinitas = 0, errores = 0;
  const muestras = [];
  for (const a of document.getAnimations()) {
    try {
      const t = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : null;
      if (t && t.endTime !== Infinity) { a.finish(); finitas++; }
      else {
        a.pause(); a.currentTime = 0; infinitas++;
        const el = a.effect && a.effect.target;
        if (el && el.setAttribute) el.setAttribute("data-ux-anim", "");
        if (el && muestras.length < 5) muestras.push((el.tagName || "").toLowerCase() + (typeof el.className === "string" && el.className.trim() ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "") + " (" + (a.animationName || "animación") + ")");
      }
    } catch (e) { errores++; }
  }
  if (!document.getElementById("ux-congelar")) {
    const st = document.createElement("style");
    st.id = "ux-congelar";
    st.textContent = "*,*::before,*::after{transition:none!important;animation-play-state:paused!important}";
    (document.head || document.documentElement).appendChild(st);
  }
  return { finitas, infinitas, errores, muestras };
}"""

#: pone cada animación infinita pausada en una fase de su ciclo (0 a 1), para medir el texto en varias fases
FASE = r"""(f) => {
  let n = 0;
  for (const a of document.getAnimations()) {
    try {
      const t = a.effect.getComputedTiming();
      if (t.endTime !== Infinity || a.playState !== "paused") continue;
      const d = typeof t.duration === "number" ? t.duration : 0;
      a.currentTime = (a.effect.getTiming().delay || 0) + f * d;
      n++;
    } catch (e) {}
  }
  return n;
}"""
FASES = (0.25, 0.5, 0.75)

#: la misma huella que ESPERAR_LISTA, para ver si la página cambió mientras se medía
HUELLA = r"""() => [document.getElementsByTagName("*").length, document.body ? document.body.innerText.length : 0,
                     window.__uxRed ? window.__uxRed.oy : 0].join("/")"""
#: quita las marcas de una medición, antes de repetirla
LIMPIAR = r"""() => { for (const a of ["data-ux-b2b", "data-ux-px", "data-ux-campo", "data-ux-dialogo", "data-ux-anim"])
  document.querySelectorAll("[" + a + "]").forEach((e) => e.removeAttribute(a)); }"""

#: abre a la fuerza un diálogo cerrado (solo CSS y atributos: no llama al JS de la página) y lo deja como estaba
ABRIR_DIALOGO = r"""(k) => {
  const d = document.querySelector('[data-ux-dialogo="' + k + '"]');
  if (!d) return false;
  const sel = '[data-ux-dialogo="' + k + '"]';
  const st = document.createElement("style");
  st.id = "ux-abrir-dialogo";
  st.textContent = sel + "{display:block!important;visibility:visible!important;opacity:1!important;transition:none!important;animation:none!important}" +
                   sel + " *{transition:none!important;animation:none!important}" + sel + " .modal-dialog{transform:none!important}";
  document.head.appendChild(st);
  if (d.tagName === "DIALOG" && !d.open) { d.setAttribute("open", ""); d.dataset.uxAbierto = "1"; }
  if (d.classList.contains("modal") && !d.classList.contains("show")) { d.classList.add("show"); d.dataset.uxShow = "1"; }
  if (d.getAttribute("aria-hidden") === "true") { d.removeAttribute("aria-hidden"); d.dataset.uxAriaHidden = "1"; }
  const r = d.getBoundingClientRect();
  return d.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && r.width > 0 && r.height > 0;
}"""
CERRAR_DIALOGO = r"""(k) => {
  const d = document.querySelector('[data-ux-dialogo="' + k + '"]');
  document.querySelectorAll("#ux-abrir-dialogo").forEach((e) => e.remove());
  if (!d) return;
  if (d.dataset.uxAbierto) { d.removeAttribute("open"); delete d.dataset.uxAbierto; }
  if (d.dataset.uxShow) { d.classList.remove("show"); delete d.dataset.uxShow; }
  if (d.dataset.uxAriaHidden) { d.setAttribute("aria-hidden", "true"); delete d.dataset.uxAriaHidden; }
}"""

# glifos de uso privado (Font Awesome, Bootstrap Icons…) y espacios de anchura cero: no son nombre
PUA = re.compile("[-​-‍⁠﻿\U000f0000-\U0010ffff]")


def _anadir(r, regla, h, contar=True):
    """Añade un caso a un resultado de medir.js (agregado, cuenta y, con el tope, hallazgos)."""
    r.setdefault("agregado", []).append([regla, h["firma"], h.get("zona", ""), 1, h.get("detalle", "")])
    cuenta = r.setdefault("cuenta", {})
    cuenta[regla] = cuenta.get(regla, 0) + 1
    if not detalle_max or cuenta[regla] <= detalle_max:
        r.setdefault("hallazgos", []).append(dict(h, regla=regla))


def resolver_ax(page, r):
    """B2b: pide a Chromium (CDP) el nombre accesible de los botones y enlaces que parecen no tenerlo. Solo los que
    siguen sin nombre (quitando glifos de iconos) son casos; si no se puede leer el árbol, quedan «no evaluables»."""
    pend = r.pop("pendientesAX", None) or []
    est = {"candidatos": len(pend), "con_nombre": 0, "sin_nombre": 0, "sin_leer": 0}
    if not pend:
        return est
    regla = "B2b_boton_sin_nombre"
    try:
        cdp = page.context.new_cdp_session(page)
        raiz = cdp.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
        for p in pend:
            nombre = None
            q = cdp.send("DOM.querySelector", {"nodeId": raiz, "selector": f'[data-ux-b2b="{p["marca"]}"]'})
            if q.get("nodeId"):
                nodos = cdp.send("Accessibility.getPartialAXTree", {"nodeId": q["nodeId"], "fetchRelatives": False}).get("nodes", [])
                if nodos:
                    nombre = (nodos[0].get("name") or {}).get("value", "") or ""
            base = {k: v for k, v in p.items() if k != "marca"}
            if nombre is None:
                est["sin_leer"] += 1
                r.setdefault("noEvaluables", []).append([regla, p["firma"], p.get("zona", ""), "no está en el árbol de accesibilidad al leerlo", 1, ""])
            elif not PUA.sub("", nombre).strip():
                est["sin_nombre"] += 1
                _anadir(r, regla, dict(base, detalle="sin nombre en el árbol de accesibilidad" + (f" (solo glifos: {nombre!r})" if nombre.strip() else ""), exento=None))
            else:
                est["con_nombre"] += 1
        cdp.detach()
    except Exception as e:  # noqa: BLE001
        motivo = f"no se pudo leer el árbol de accesibilidad (CDP): {type(e).__name__}"
        quedan = len(pend) - est["con_nombre"] - est["sin_nombre"] - est["sin_leer"]
        est["sin_leer"] += quedan
        for p in pend[len(pend) - quedan:]:
            r.setdefault("noEvaluables", []).append([regla, p["firma"], p.get("zona", ""), motivo, 1, ""])
    return est


def _fusionar(r, rd):
    """Los casos medidos dentro de un diálogo, al resultado de la página."""
    for fila in rd.get("agregado", []):
        r["agregado"].append(fila)
    for h in rd.get("hallazgos", []):
        c = r.setdefault("cuenta", {})
        c[h["regla"]] = c.get(h["regla"], 0) + 1
        if not detalle_max or c[h["regla"]] <= detalle_max:
            r["hallazgos"].append(h)
    r["noEvaluables"] = r.get("noEvaluables", []) + rd.get("noEvaluables", [])
    for regla, n in (rd.get("exentos") or {}).items():
        r["exentos"][regla] = r["exentos"].get(regla, 0) + n
    r["exentosAgregado"] = r.get("exentosAgregado", []) + rd.get("exentosAgregado", [])
    r["exentosCasos"] = r.get("exentosCasos", []) + rd.get("exentosCasos", [])
    r["avisos"] = r.get("avisos", []) + rd.get("avisos", [])
    r["avisosCasos"] = r.get("avisosCasos", []) + rd.get("avisosCasos", [])


def _es_navegacion(e):
    m = str(e)
    return "Execution context was destroyed" in m or "navigation" in m.lower() or "Target page, context or browser has been closed" in m


def medir_pagina(page, config, nombre, url, css, limite):
    """Abre y mide una página en una configuración. Devuelve el resultado de medir.js ampliado."""
    page.set_default_timeout(max(1000, min(tope_pagina, limite - time.time()) * 1000))
    if reloj:
        page.clock.set_fixed_time(reloj)
    _preparar(page, nombre, url)
    # una página de error (estado ≥400 no declarado en ESTADOS_ESPERADOS) o un servidor que no responde: NO MEDIDA
    resp = cn.ir(page, url, adaptador, nombre, wait_until="networkidle",
                 timeout=max(1000, min(20000, (limite - time.time()) * 1000)))
    # la URL a la que llevó la carga (con las redirecciones del servidor ya hechas): si al medir es otra, la página
    # navegó sola por JS y lo medido no es de la página pedida
    # el documento se reconoce por performance.timeOrigin: cambia con una navegación de verdad, no con pushState ni
    # con un cambio de #, que no son otra página
    doc_cargado = page.evaluate("performance.timeOrigin")
    url_cargada = page.url.split("#")[0]
    # una redirección por JS DURANTE la carga (location.replace en línea o al «load») termina dentro del goto: lo que
    # queda abierto ya es el destino. Se ve en que la URL abierta no es la de la respuesta del goto (resp.url, con las
    # redirecciones del servidor) y en que el documento tampoco se cargó desde ella: la entrada de navegación guarda la
    # URL con la que se cargó el documento, y un pushState o replaceState no la cambia (no son otra página)
    if resp is not None:
        url_resp = resp.url.split("#")[0]
        if url_cargada != url_resp:
            url_doc = (page.evaluate("(performance.getEntriesByType('navigation')[0] || {}).name || ''") or "").split("#")[0]
            if url_doc != url_resp:
                raise RuntimeError(f"NO MEDIDA: la página navegó sola a {url_cargada} durante la carga; lo medido sería "
                                   f"de esa página, no de la pedida (mídela con la URL de destino, o sin su redirección)")
    if css:
        page.add_style_tag(content=css)
    recargas = [0]

    def queda_ms(margen=0.0):
        return max(0, (limite - time.time() - margen) * 1000)

    def esperar():
        """La espera de «lista», acotada por lo que queda del tope de la página (con margen para medir). Si la página
        navega o se recarga sola durante la espera, se espera a que cargue y se vuelve a intentar, como mucho 3 veces;
        después (o sin tiempo) se mide en cuanto carga, marcada «no lista» con el motivo."""
        while True:
            o_lista = {"max": espera_lista, "quieto": 400, "muestra": 600, "calibre": 6, "listo": listo_de(nombre),
                       "tope": queda_ms(tope_pagina * 0.4)}
            try:
                ls = page.evaluate(ESPERAR_LISTA, o_lista)
                try:
                    page.wait_for_load_state("networkidle", timeout=min(3000, max(1, queda_ms(tope_pagina * 0.3))))
                except Exception:  # noqa: BLE001 — si la red no calla, se mide igual y se dice
                    ls.setdefault("pendientes", []).append("la red no llega a estar en calma")
                return ls
            except Exception as e:  # noqa: BLE001
                if not _es_navegacion(e):
                    raise
                recargas[0] += 1
                page.wait_for_load_state("load", timeout=max(1000, queda_ms()))
                if recargas[0] >= 3 or queda_ms(tope_pagina * 0.4) < 1000:
                    return {"listo": False, "huella": None, "pendientes": [
                        f"la página se recarga o navega sola ({recargas[0]} veces durante la espera): se mide en cuanto carga"]}

    def medir_ya(lista):
        """CONGELAR + medir.js + árbol de accesibilidad + fases de las animaciones infinitas. Si la página navega en
        medio, se espera a que cargue y se repite una vez, sin espera de «lista»."""
        for intento in range(2):
            try:
                cong = page.evaluate(CONGELAR)
                rr = page.evaluate(medir, dict(cfg, fases_animadas=bool(cong.get("infinitas")) and config != "movil"))
                rr["ax"] = resolver_ax(page, rr)
                medir_fases(rr, cong)
                return cong, rr
            except Exception as e:  # noqa: BLE001
                if intento or not _es_navegacion(e):
                    raise
                recargas[0] += 1
                lista.setdefault("pendientes", []).append("la página se recargó mientras se medía: se mide otra vez en cuanto carga")
                page.wait_for_load_state("load", timeout=max(1000, queda_ms()))

    def medir_fases(rr, cong):
        """El texto que cuelga de una animación infinita se mide en las fases 0, ¼, ½ y ¾ de su ciclo y cuenta la peor.
        Si no da tiempo a todas, lo que no falla en las medidas queda «no evaluable», nunca «cumple»."""
        anim = rr.pop("animados", None) or []
        if not cong.get("infinitas") or config == "movil":
            return
        peor = {}
        for e in anim:
            peor[e["selector"]] = dict(e, fases={"0": round(e["razon"], 2)})
        completas = True
        for f in FASES:
            if queda_ms(2) <= 0:
                completas = False
                break
            page.evaluate(FASE, f)
            for e in page.evaluate(medir, dict(cfg, modo="fases")).get("animados", []):
                k = e["selector"]
                if k not in peor:
                    peor[k] = dict(e, fases={})
                peor[k]["fases"][f"{int(f * 100)}"] = round(e["razon"], 2)
                if e["razon"] < peor[k]["razon"]:
                    peor[k].update(razon=e["razon"], detalle=e["detalle"])
        page.evaluate(FASE, 0)
        for e in peor.values():
            fases = ", ".join(f"{k} % {v}:1" for k, v in sorted(e["fases"].items(), key=lambda x: int(x[0])))
            if e["razon"] < e["umbral"]:
                h = {k: v for k, v in e.items() if k not in ("razon", "umbral", "fases", "regla", "detalle")}
                _anadir(rr, e["regla"], dict(h, detalle=f"{e['detalle']} (peor fase de una animación infinita; fases: {fases})",
                                             fases=e["fases"], medido_con_fases=True, exento=None))
            elif not completas:
                rr.setdefault("noEvaluables", []).append([e["regla"], e["firma"], e.get("zona", ""),
                                                          "animación infinita: no dio tiempo a medir todas sus fases", 1, ""])
        rr["fases_animadas"] = {"elementos": len(peor), "completas": completas}

    lista = esperar()
    # B2b solo cuenta en el tema principal de la página: en los demás no se pregunta al árbol de accesibilidad
    cfg = dict(selectores, sin_ax=config != principal_de(nombre))
    congeladas, r = medir_ya(lista)
    # si la página cambió mientras se medía (nodos, texto u oyentes), la medida no vale: se espera otra vez y se repite
    # una vez; si vuelve a cambiar, se dice
    for intento in range(2):
        if lista.get("huella") is None:
            break
        try:
            igual = page.evaluate(HUELLA) == lista.get("huella")
        except Exception as e:  # noqa: BLE001
            if not _es_navegacion(e):
                raise
            igual = False
        if igual:
            break
        if intento == 1 or queda_ms(tope_pagina * 0.4) < 1000:
            lista.setdefault("pendientes", []).append("la página cambió mientras se medía")
            break
        try:
            page.evaluate(LIMPIAR)
        except Exception as e:  # noqa: BLE001
            if not _es_navegacion(e):
                raise
        lista = dict(esperar(), remedida=True)
        congeladas, r = medir_ya(lista)
    if recargas[0]:
        lista["recargas"] = recargas[0]
    url_medida = page.url.split("#")[0]
    # otro documento Y otra URL: navegó a otra página (una recarga de la misma URL es la misma página y ya se trata
    # arriba; un pushState no cambia de documento)
    if page.evaluate("performance.timeOrigin") != doc_cargado and url_medida != url_cargada:
        # una redirección por JS en los primeros instantes no siempre se ve como recarga: sin esto, los fallos de la
        # página de destino se atribuían a la pedida, sin aviso. Lo medido no es de la página pedida, así que no se
        # cuenta: la medida sale como fallida, con el motivo (nunca como «cumple» ni con casos ajenos)
        raise RuntimeError(f"NO MEDIDA: la página navegó sola a {url_medida}; lo medido sería de esa página, "
                           f"no de la pedida (mídela con la URL de destino, o sin su redirección)")
    r["lista"] = lista
    r["animaciones"] = congeladas
    # diálogos cerrados al cargar: se abren uno a uno, se miden y se vuelven a cerrar
    dlg = {"cerrados": r.get("dialogosCerrados", len(r.get("dialogos") or [])), "medidos": 0, "no_abren": 0, "sin_tiempo": 0}
    if abrir_dialogos and config != "movil":
        for d in r.get("dialogos") or []:
            k = d["k"]
            base_cfg = dict(cfg, raiz=f'[data-ux-dialogo="{k}"]', lote=f"d{k}-")
            if time.time() > limite:
                rd = page.evaluate(medir, dict(base_cfg, modo="cerrado", motivo_cerrado="dentro de un diálogo cerrado al cargar; no dio tiempo a abrirlo (--tope-pagina)"))
                dlg["sin_tiempo"] += 1
            else:
                try:
                    if page.evaluate(ABRIR_DIALOGO, k):
                        rd = page.evaluate(medir, dict(base_cfg, modo="dialogo", etiqueta_dialogo=d["selector"]))
                        ax = resolver_ax(page, rd)
                        for x in r["ax"]:
                            r["ax"][x] += ax[x]
                        dlg["medidos"] += 1
                    else:
                        rd = page.evaluate(medir, dict(base_cfg, modo="cerrado", motivo_cerrado="dentro de un diálogo cerrado al cargar que no se pudo abrir para medir"))
                        dlg["no_abren"] += 1
                finally:
                    page.evaluate(CERRAR_DIALOGO, k)
            _fusionar(r, rd)
    r["dialogos_resumen"] = dlg
    r.pop("dialogos", None)
    r["px_hallazgos"], r["px_medidos"], r["px_sin_medir"] = [], 0, r["sinFondo"] - r.get("textoSvg", 0)
    r["px_no_evaluables"] = []
    if con_pixeles and config != "movil":
        try:
            h, med, sin, pend = pixeles.medir(page, r.get("pixeles", {}), pendientes=True, hasta=limite)
            px = r.get("pixeles", {})
            motivo = ("no medido en píxeles: se acabó el tiempo de la página (--tope-pagina)" if pend.get("por_tiempo")
                      else "no medido en píxeles: tapado en todas las pantallas o fuera del recorrido")
            r["px_no_evaluables"] = _sin_pixeles(
                {"pixeles": {"textos": [px["textos"][j] for j in pend["textos"]],
                             "campos": [px["campos"][j] for j in pend["campos"]]}}, motivo)
            if pend.get("por_tiempo"):
                r["px_por_tiempo"] = True
        except Exception as e:  # noqa: BLE001 — lo demás de la página vale; esto queda sin medir
            px = r.get("pixeles", {})
            h, med, sin = [], 0, len(px.get("textos", [])) + len(px.get("campos", []))
            r["px_error"] = f"{type(e).__name__}: {str(e).splitlines()[0][:100]}"
            r["px_no_evaluables"] = _sin_pixeles(r, "falló la medición en píxeles")
        r["px_hallazgos"], r["px_medidos"], r["px_sin_medir"] = h, med, sin + max(
            0, r["sinFondo"] - r.get("textoSvg", 0) - len(r.get("pixeles", {}).get("textos", [])))
    elif config != "movil":
        r["px_no_evaluables"] = _sin_pixeles(r, "sin medición en píxeles (--sin-pixeles)")
    r.pop("pixeles", None)
    return r


SIN_MEDIR_TOPE = "sin medir: se acabó el tope global"
TOPE_VENCIDO = False
#: segundos que el vigía espera, tras el tope global, a que vuelvan los navegadores: las operaciones de cada página ya
#: están acotadas por el tope, así que solo un hilo bloqueado (un evaluate que no vuelve) llega hasta aquí
MARGEN_VIGIA = 15
progreso = {"hechas": 0, "total": 0}
cerrojo = threading.Lock()
fin_global = time.time() + tope_global if tope_global else float("inf")


def recorrer(lote, css, destino, espera_ms=20000):
    """Un navegador propio (Playwright no se comparte entre hilos). Va dejando [(config, nombre, resultado o error)] en
    destino, para que un tope global pueda escribir lo que haya."""
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        contextos = {}
        try:
            for config, ancho in CONFIGS:
                for nombre, url in lote:
                    if not aplica(config, nombre):
                        continue
                    if time.time() > fin_global:
                        with cerrojo:
                            destino.append((config, nombre, f"{SIN_MEDIR_TOPE} ({int(tope_global)} s)"))
                        continue
                    esquema = ESQUEMA[principal_de(nombre)] if config == "movil" else ESQUEMA[config]
                    if (esquema, ancho) not in contextos:
                        ctx = nav.new_context(color_scheme=esquema, viewport={"width": ancho, "height": 900}, locale=idioma)
                        ctx.add_init_script(OYENTES)
                        contextos[(esquema, ancho)] = ctx
                    # una pestaña por página: una que se recarga sola (un «esperando…») no arrastra a las siguientes
                    page = contextos[(esquema, ancho)].new_page()
                    t0 = time.time()
                    try:
                        res = medir_pagina(page, config, nombre, url, css, min(fin_global, t0 + tope_pagina))
                    except Exception as e:  # noqa: BLE001
                        motivo = str(e).splitlines()[0][:120]
                        if "navigation" in motivo.lower() or "destroyed" in motivo.lower():
                            motivo += " (la página navega o se recarga sola: mídela aparte o sin su temporizador)"
                        res = f"{type(e).__name__}: {motivo}"
                        if time.time() >= fin_global - 0.5:   # la cortó el tope global, no la página
                            res = f"{SIN_MEDIR_TOPE} ({int(tope_global)} s): empezada y cortada ({res[:80]})"
                    finally:
                        # una pestaña a media recarga (CPU lenta) puede colgar page.close(): se lleva antes a
                        # about:blank, con tiempo acotado, para cortar su temporizador de recarga
                        try:
                            page.goto("about:blank", timeout=5000)
                        except Exception:  # noqa: BLE001
                            pass
                        try:
                            page.close()
                        except Exception:  # noqa: BLE001
                            pass
                    with cerrojo:
                        destino.append((config, nombre, res))
                        progreso["hechas"] += 1
                        n, tot = progreso["hechas"], progreso["total"]
                    estado = "FALLA " + res[:80] if isinstance(res, str) else (
                        "no lista: " + "; ".join(res["lista"]["pendientes"])[:80] if res.get("lista", {}).get("pendientes") else "")
                    print(f"[{n}/{tot}] {config}:{nombre} {time.time() - t0:.1f} s {estado}".rstrip(), flush=True)
        finally:
            for ctx in contextos.values():
                try:
                    ctx.close()
                except Exception:  # noqa: BLE001
                    pass
            nav.close()


def _tareas(pags):
    return sum(1 for config, _ in CONFIGS for n, _ in pags if aplica(config, n))


def medir_todo(css, etiqueta=""):
    """Mide todas las páginas; reintenta una vez, de una en una, las que fallaron por tiempo de espera o red."""
    destino = []
    lotes = [l for l in (paginas[i::paralelo] for i in range(paralelo)) if l]
    progreso["hechas"], progreso["total"] = 0, _tareas(paginas)
    if etiqueta:
        print(f"--- {etiqueta}: {progreso['total']} medidas", flush=True)
    ex = ThreadPoolExecutor(len(lotes))
    futs = [ex.submit(recorrer, l, css, destino) for l in lotes]
    hechos, pendientes = wait(futs, timeout=None if fin_global == float("inf") else max(1.0, fin_global - time.time()) + MARGEN_VIGIA)
    if pendientes:
        _cortar(destino, css, etiqueta)
    ex.shutdown(wait=True)
    for f in hechos:
        if f.exception():
            print(f"aviso: un navegador falló entero: {f.exception()}", flush=True)
    # reintento de lo que falló por tiempo de espera o red (con carga, el contrafactual perdía páginas sin avisar)
    fallos = [(c, n) for c, n, r in destino if isinstance(r, str) and not r.startswith(SIN_MEDIR_TOPE)
              and re.search(r"timeout|timed out|net::|ERR_|Target closed|crash", r, re.I)]
    reintentos = {}
    if fallos and time.time() < fin_global:
        print(f"reintento, de una en una, {len(fallos)} medidas que fallaron por tiempo o red", flush=True)
        por_nombre = dict(paginas)
        nuevos = []
        global CONFIGS
        configs_orig = CONFIGS
        try:
            for c, n in fallos:
                CONFIGS = [x for x in configs_orig if x[0] == c]
                recorrer([(n, por_nombre[n])], css, nuevos)
        finally:
            CONFIGS = configs_orig
        for c, n, r in nuevos:
            reintentos[f"{c}:{n}"] = "recuperada" if not isinstance(r, str) else "sigue fallando: " + r[:100]
            destino[:] = [x for x in destino if not (x[0] == c and x[1] == n)] + [(c, n, r)]
    return destino, reintentos


def _cortar(destino, css, etiqueta):
    """Tope global vencido con un navegador que no vuelve: se escribe lo medido y se termina."""
    with cerrojo:
        parciales = list(destino)
    hechas = {(c, n) for c, n, _ in parciales}
    for config, _ in CONFIGS:
        for n, _ in paginas:
            if aplica(config, n) and (config, n) not in hechas:
                parciales.append((config, n, f"{SIN_MEDIR_TOPE} ({int(tope_global)} s): el navegador no volvió"))
    datos, casos, exc = agregar(parciales, css, round(time.time() - inicio), {})
    datos["interrumpida"] = f"tope global de {int(tope_global)} s vencido{' en ' + etiqueta if etiqueta else ''}"
    escribir(datos, salida, casos, exc)
    print(f"\nTOPE GLOBAL: {int(tope_global)} s vencidos y un navegador no vuelve. Escrito lo medido en {salida}; "
          f"sin medir: {len(datos['sin_medir_por_tope'])} medidas (ver «sin_medir_por_tope»).", flush=True)
    if adaptador and hasattr(adaptador, "parar"):
        try:
            adaptador.parar()
        except Exception:  # noqa: BLE001
            pass
    os._exit(4)                         # un navegador colgado: «se colgó», no «sin medir»


def agregar(resultados, css, segundos, reintentos):
    """De los resultados crudos a la salida JSON (y las listas de casos y exentos para --detalle)."""
    por_regla = defaultdict(lambda: {"total": 0, "paginas": set(), "firmas": Counter(), "ejemplos": {}, "zonas": Counter(),
                                      "ambitos": Counter()})
    no_eval = defaultdict(lambda: {"total": 0, "paginas": set(), "firmas": Counter(), "ejemplos": {}, "motivos": Counter(),
                                    "zonas": Counter(), "ambitos": Counter()})
    matriz_casos, matriz_ne, matriz_ex, matriz_av = Counter(), Counter(), Counter(), Counter()
    avisos = defaultdict(lambda: {"total": 0, "paginas": set(), "firmas": Counter(), "ejemplos": {}, "ambitos": Counter()})
    hechas = 0
    anim = Counter()
    anim_infinitas = {}
    casos, casos_exentos = [], []
    en_detalle = Counter()
    glob = {"tamanos": Counter(), "familias": Counter(), "radios": Counter(), "fuera": Counter(), "en": 0,
            "sin_fondo": 0, "svg": 0, "lienzos": 0, "px_medidos": 0, "px_sin_medir": 0, "b3_separados": 0}
    tamanos_por_ambito = defaultdict(Counter)
    fallidas, pixeles_fallidos, sin_medir_tope, no_listas, px_tiempo = [], [], [], {}, []
    por_pagina, por_pagina_ne = defaultdict(Counter), defaultdict(Counter)
    exceptuados, exentos, exentos_motivo = Counter(), Counter(), defaultdict(Counter)
    origen_principal = Counter()
    ax = Counter()
    dialogos = Counter()
    sin_oyentes = []
    for config, nombre, r in resultados:
        if isinstance(r, str):
            fallidas.append(f"{config}:{nombre}: {r}")
            if r.startswith(SIN_MEDIR_TOPE):
                sin_medir_tope.append(f"{config}:{nombre}")
            continue
        amb = ambito_de(nombre)
        hechas += 1
        fa = r.get("fases_animadas") or {}
        anim["con_fases"] += fa.get("elementos", 0)
        if fa and not fa.get("completas"):
            anim["fases_incompletas"] += 1
        an = r.get("animaciones") or {}
        anim["finitas"] += an.get("finitas", 0)
        anim["infinitas"] += an.get("infinitas", 0)
        anim["errores"] += an.get("errores", 0)
        if an.get("infinitas"):
            anim_infinitas[f"{config}:{nombre}"] = {"n": an["infinitas"], "ejemplos": an.get("muestras", [])}
        # avisos a confirmar (B10b, B10c): aparte, nunca en las cifras de hallazgos
        for regla, firma, zona, n, ejemplo in r.get("avisos") or []:
            clave = clave_de(regla, config, nombre)
            if not clave or exceptuado(regla, firma):
                continue
            a = avisos[clave]
            a["total"] += n
            a["paginas"].add(nombre)
            a["firmas"][firma] += n
            a["ejemplos"].setdefault(firma, f"{ejemplo} · {nombre}")
            a["ambitos"][amb or "—"] += n
            matriz_av[(clave, nombre, zona or "", firma)] += n
        # recuento completo: medir.js agrega sin tope; los de píxeles llegan uno a uno
        agregado = r.get("agregado")
        if agregado is None:   # medir.js antiguo: solo la lista con tope
            agregado = [[h["regla"], h["firma"], h.get("zona", ""), 1, h["detalle"]] for h in r["hallazgos"]]
        agregado = agregado + [[h["regla"], h["firma"], h.get("zona", ""), 1, h["detalle"]] for h in r["px_hallazgos"]]
        for regla, firma, zona, n, ejemplo in agregado:
            clave = clave_de(regla, config, nombre)
            if not clave:
                continue
            if exceptuado(regla, firma):
                exceptuados[clave] += n
                continue
            d = por_regla[clave]
            d["total"] += n
            d["paginas"].add(nombre)
            por_pagina[nombre][clave] += n
            d["firmas"][firma] += n
            d["ejemplos"].setdefault(firma, f"{ejemplo} · {nombre}")
            d["zonas"][zona or "—"] += n
            d["ambitos"][amb or "—"] += n
            matriz_casos[(clave, nombre, zona or "", firma)] += n
        for regla, firma, zona, motivo, n, ejemplo in r.get("noEvaluables", []) + r.get("px_no_evaluables", []):
            clave = clave_de(regla, config, nombre)
            if not clave or exceptuado(regla, firma):
                continue
            d = no_eval[clave]
            d["total"] += n
            d["paginas"].add(nombre)
            d["firmas"][(firma, motivo)] += n
            d["ejemplos"].setdefault((firma, motivo), f"{ejemplo} · {nombre}".strip(" ·"))
            d["motivos"][motivo] += n
            d["zonas"][zona or "—"] += n
            d["ambitos"][amb or "—"] += n
            por_pagina_ne[nombre][clave] += n
            matriz_ne[(clave, nombre, zona or "", firma, motivo)] += n
        for regla, n in (r.get("exentos") or {}).items():
            clave = clave_de(regla, config, nombre)
            if clave:
                exentos[clave] += n
        for regla, firma, zona, motivo, n in r.get("exentosAgregado") or []:
            clave = clave_de(regla, config, nombre)
            if clave:
                exentos_motivo[clave][motivo] += n
                matriz_ex[(clave, nombre, zona or "", firma, motivo)] += n
        if detalle:
            por_pag = Counter()
            for h in r["hallazgos"] + r["px_hallazgos"]:
                clave = clave_de(h["regla"], config, nombre)
                if not clave or exceptuado(h["regla"], h["firma"]):
                    continue
                por_pag[clave] += 1
                if detalle_max and por_pag[clave] > detalle_max:
                    continue
                en_detalle[clave] += 1
                extra = {k: v for k, v in h.items() if k not in ("regla", "firma", "detalle", "zona")}
                casos.append({"tema": config, "pagina": nombre, "ambito": amb, "zona": h.get("zona", ""),
                              "regla": clave, "firma": h["firma"], "detalle": h["detalle"], **extra})
            for h in (r.get("exentosCasos") or []) + (r.get("avisosCasos") or []):
                clave = clave_de(h["regla"], config, nombre)
                if not clave:
                    continue
                extra = {k: v for k, v in h.items() if k not in ("regla", "firma", "detalle", "zona")}
                casos_exentos.append({"tema": config, "pagina": nombre, "ambito": amb, "zona": h.get("zona", ""),
                                      "regla": clave, "firma": h["firma"], "detalle": h["detalle"], **extra})
        if r.get("px_error"):
            pixeles_fallidos.append(f"{config}:{nombre}: {r['px_error']}")
        if r.get("px_por_tiempo"):
            px_tiempo.append(f"{config}:{nombre}")
        if (r.get("lista") or {}).get("pendientes"):
            no_listas[f"{config}:{nombre}"] = r["lista"]["pendientes"]
        if not r.get("oyentes"):
            sin_oyentes.append(f"{config}:{nombre}")
        for k, v in (r.get("ax") or {}).items():
            ax[k] += v
        for k, v in (r.get("dialogos_resumen") or {}).items():
            if config == principal_de(nombre):
                dialogos[k] += v
        if config != "movil":
            glob["sin_fondo"] += r["sinFondo"]
            glob["svg"] += r.get("textoSvg", 0)
            glob["lienzos"] += r.get("lienzos", 0)
            glob["px_medidos"] += r["px_medidos"]
            glob["px_sin_medir"] += r["px_sin_medir"]
        if config == principal_de(nombre):
            for k in ("tamanos", "familias", "radios"):
                glob[k].update(r[k])
            # el ámbito sin lo de sus zonas (maquetas, vistas previas), que va aparte como en las reglas
            propios = Counter(r["tamanos"])
            for z, t in (r.get("tamanosZona") or {}).items():
                tamanos_por_ambito["zona: " + z].update(t)
                propios.subtract(t)
            tamanos_por_ambito[amb or "todo"].update(+propios)
            glob["fuera"].update(r["espacios"]["valores"])
            glob["en"] += r["espacios"]["en"]
            glob["b3_separados"] += r.get("b3Separados", 0)
            origen_principal[r.get("principalOrigen", "?")] += 1

    resumen = {}
    for regla, d in sorted(por_regla.items()):
        resumen[regla] = {"hallazgos": d["total"], "paginas": len(d["paginas"]),
                          "por_ambito": dict(d["ambitos"]) if ambitos else None,
                          "por_zona": dict(d["zonas"]) if selectores["zonas"] else None,
                          "firmas": [{"firma": f, "n": n, "ejemplo": d["ejemplos"].get(f, "")} for f, n in d["firmas"].most_common()]}
        if regla in no_eval:
            resumen[regla]["no_evaluables"] = no_eval[regla]["total"]
        if detalle:
            resumen[regla]["detalle_omitidos"] = d["total"] - en_detalle[regla]
    resumen_ne = {}
    for regla, d in sorted(no_eval.items()):
        resumen_ne[regla] = {"casos": d["total"], "paginas": len(d["paginas"]), "por_motivo": dict(d["motivos"].most_common()),
                             "por_ambito": dict(d["ambitos"]) if ambitos else None,
                             "por_zona": dict(d["zonas"]) if selectores["zonas"] else None,
                             "firmas": [{"firma": f, "motivo": m, "n": n, "ejemplo": d["ejemplos"].get((f, m), "")}
                                        for (f, m), n in d["firmas"].most_common()]}
    no_aplica = [] if medir_movil else ["P1_desborde_horizontal@movil", "B3_area_clic_menor_24@movil"]
    datos = {"version": 3, "fecha": datetime.datetime.now().isoformat(timespec="minutes"), "origen": " ".join(sys.argv[2:]),
             "origen_servido": ORIGEN[0], "origen_servido_fuente": ORIGEN[1],
             "idioma": idioma, "idioma_origen": idioma_origen, "temas": temas,
             "temas_por_ambito": temas_por_ambito or None,
             "configuraciones": [c for c, _ in CONFIGS], "movil_medido": medir_movil, "no_aplica": no_aplica,
             "segundos": segundos, "tope_global_s": tope_global or None, "tope_pagina_s": tope_pagina,
             "paginas": len(paginas), "lista_paginas": [n for n, _ in paginas], "fallidas": fallidas,
             "sin_medir_por_tope": sin_medir_tope, "reintentadas": reintentos or {},
             "paginas_no_listas": no_listas,
             "excepciones_aplicadas": dict(exceptuados), "por_pagina": {p: dict(c) for p, c in sorted(por_pagina.items())},
             "reglas": resumen,
             "no_evaluables": resumen_ne,
             "por_pagina_no_evaluables": {p: dict(c) for p, c in sorted(por_pagina_ne.items())},
             "exentos_aria_hidden_inert": dict(exentos),
             "exentos_por_motivo": {r: dict(c) for r, c in sorted(exentos_motivo.items())},
             "principal_origen": dict(origen_principal),
             "b2b_arbol_accesibilidad": dict(ax),
             "dialogos_cerrados": dict(dialogos, abrir_dialogos=abrir_dialogos),
             "clics_sin_registro_de_oyentes": sin_oyentes,
             "tope_detalle": detalle_max if detalle else None,
             "tamanos": dict(glob["tamanos"].most_common()), "familias": dict(glob["familias"].most_common()),
             "radios": dict(glob["radios"].most_common()),
             "tamanos_por_ambito": {a: dict(c.most_common()) for a, c in tamanos_por_ambito.items()},
             "espacios": {"en_escala": glob["en"], "fuera": dict(glob["fuera"].most_common())},
             "ambitos": {a: [n for n, _ in paginas if ambito_de(n) == a] for a in list(ambitos) + ["resto"]} if ambitos else None,
             "movil": movil, "variante_css": css, "reloj": reloj,
             "B3_exentos_por_separacion": glob["b3_separados"],
             "lienzos_no_evaluables": glob["lienzos"],
             "sobre_vidrio_o_imagen": {"elementos": glob["sin_fondo"], "medidos_en_pixeles": glob["px_medidos"],
                                       "sin_medir": glob["px_sin_medir"], "texto_svg_no_medido": glob["svg"],
                                       "paginas_con_fallo_en_pixeles": pixeles_fallidos,
                                       "paginas_cortadas_por_tiempo": px_tiempo},
             # recuento fino para resumen.py (antes y después, contrafactual): [regla, página, zona, firma, n],
             # [regla, página, zona, firma, motivo, n] y [regla, página, zona, firma, motivo_exento, n]
             "matriz": {"casos": [[*k, n] for k, n in sorted(matriz_casos.items())],
                        "no_evaluables": [[*k, n] for k, n in sorted(matriz_ne.items())],
                        "exentos": [[*k, n] for k, n in sorted(matriz_ex.items())],
                        "avisos": [[*k, n] for k, n in sorted(matriz_av.items())]}}
    datos["avisos"] = {r: {"casos": a["total"], "paginas": len(a["paginas"]),
                           "por_ambito": dict(a["ambitos"]) if ambitos else None,
                           "firmas": [{"firma": f, "n": n, "ejemplo": a["ejemplos"].get(f, "")} for f, n in a["firmas"].most_common()]}
                       for r, a in sorted(avisos.items())}
    datos["medidas"] = {"hechas": hechas, "total": len(resultados)}
    datos["animaciones_congeladas"] = {"finitas_acabadas": anim["finitas"], "infinitas_pausadas_al_inicio": anim["infinitas"],
                                       "no_congeladas": anim["errores"], "paginas_con_infinitas": anim_infinitas,
                                       "textos_medidos_en_fases": anim["con_fases"], "medidas_con_fases_incompletas": anim["fases_incompletas"]}
    if sin_medir_tope:
        global TOPE_VENCIDO
        TOPE_VENCIDO = True
    return datos, casos, casos_exentos


def escribir(datos, ruta, casos, exentos_casos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    if detalle:
        with open(ruta.with_suffix(".detalle.jsonl"), "w", encoding="utf-8") as f:
            for c in casos:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        with open(ruta.with_suffix(".exentos.jsonl"), "w", encoding="utf-8") as f:
            for c in exentos_casos:
                if not c.get("aviso"):
                    f.write(json.dumps(c, ensure_ascii=False) + "\n")
        with open(ruta.with_suffix(".avisos.jsonl"), "w", encoding="utf-8") as f:
            for c in exentos_casos:
                if c.get("aviso"):
                    f.write(json.dumps(c, ensure_ascii=False) + "\n")


def imprimir(datos):
    glob = datos["sobre_vidrio_o_imagen"]
    print(f"páginas {datos['paginas']} | medidas hechas {datos['medidas']['hechas']} de {datos['medidas']['total']} | fallidas {len(datos['fallidas'])} | {datos['segundos']} s con {paralelo} navegadores "
          f"| idioma {idioma} ({idioma_origen}) | temas {', '.join(temas)}"
          + (" | temas por ámbito: " + "; ".join(f"{a}: {', '.join(t)}" for a, t in temas_por_ambito.items()) if temas_por_ambito else ""))
    print(f"origen servido: {datos['origen_servido']} ({datos['origen_servido_fuente']})")
    for regla, d in datos["reglas"].items():
        extra = ""
        if d.get("por_ambito"):
            extra += "  ámbitos: " + ", ".join(f"{a} {n}" for a, n in sorted(d["por_ambito"].items(), key=lambda x: -x[1]))
        if d.get("por_zona") and set(d["por_zona"]) != {"—"}:
            extra += "  zonas: " + ", ".join(f"{z} {n}" for z, n in sorted(d["por_zona"].items(), key=lambda x: -x[1]))
        if d.get("no_evaluables"):
            extra += f"  | NO EVALUABLES {d['no_evaluables']}"
        if d.get("detalle_omitidos"):
            extra += f"  | {d['detalle_omitidos']} fuera del detalle (--detalle-max {detalle_max})"
        print(f"{regla:34s} {d['hallazgos']:6d} en {d['paginas']:3d} pág.{extra}")
        for f in d["firmas"][:4]:
            print(f"      {f['n']:4d} {f['firma'][:44]:44s} {f['ejemplo'][:70]}")
    if datos["no_evaluables"]:
        print("NO EVALUABLES (ni cumplen ni fallan; si suben al cambiar algo, no es una mejora):")
        for regla, d in datos["no_evaluables"].items():
            print(f"  {regla:32s} {d['casos']:6d} en {d['paginas']:3d} pág.")
            for m, n in list(d["por_motivo"].items())[:4]:
                print(f"      {n:4d} {m[:100]}")
    if datos["avisos"]:
        print("AVISOS A CONFIRMAR (no son hallazgos ni cuentan en sus cifras; pruébalos con el teclado):")
        for regla, d in datos["avisos"].items():
            print(f"  {regla:32s} {d['casos']:6d} en {d['paginas']:3d} pág.")
            for f in d["firmas"][:4]:
                print(f"      {f['n']:4d} {f['firma'][:44]:44s} {f['ejemplo'][:70]}")
    if datos["exentos_por_motivo"]:
        print("exentos (no cuentan; por regla y motivo):",
              "; ".join(f"{r} " + ", ".join(f"{m} {n}" for m, n in c.items()) for r, c in datos["exentos_por_motivo"].items()))
    if datos["excepciones_aplicadas"]:
        print("exceptuados por el adaptador:", datos["excepciones_aplicadas"])
    if datos["variante_css"]:
        print("VARIANTE: medido con este CSS añadido:", datos["variante_css"])
    print("B1, botón principal según:", ", ".join(f"{k} ({n} pág.)" for k, n in datos["principal_origen"].items()))
    ax = datos["b2b_arbol_accesibilidad"]
    if ax:
        print(f"B2b con el árbol de accesibilidad: {ax.get('candidatos', 0)} sin nombre a primera vista; "
              f"{ax.get('con_nombre', 0)} lo tienen (aria-labelledby, hijos…), {ax.get('sin_nombre', 0)} no, "
              f"{ax.get('sin_leer', 0)} sin leer (no evaluables)")
    dl = datos["dialogos_cerrados"]
    if dl.get("cerrados"):
        if abrir_dialogos:
            print(f"diálogos cerrados al cargar: {dl['cerrados']}; abiertos y medidos {dl.get('medidos', 0)}, "
                  f"no se abren {dl.get('no_abren', 0)}, sin tiempo {dl.get('sin_tiempo', 0)}")
        else:
            print(f"diálogos cerrados al cargar: {dl['cerrados']} con su contenido «no evaluable» (C1/C2, B2b, F1); "
                  f"--abrir-dialogos los abre y los mide")
    ac = datos.get("animaciones_congeladas") or {}
    if ac.get("finitas_acabadas") or ac.get("infinitas_pausadas_al_inicio"):
        print(f"animaciones congeladas al medir: {ac['finitas_acabadas']} finitas llevadas a su final y "
              f"{ac['infinitas_pausadas_al_inicio']} infinitas pausadas en su primer fotograma "
              f"(en {len(ac['paginas_con_infinitas'])} medidas); {ac.get('textos_medidos_en_fases', 0)} textos bajo una infinita "
              f"medidos en las fases 0, 25, 50 y 75 %, con la peor" + (f"; {ac['medidas_con_fases_incompletas']} medidas sin "
              f"todas las fases (sus textos que no fallan quedan no evaluables)" if ac.get("medidas_con_fases_incompletas") else ""))
    if datos["lienzos_no_evaluables"]:
        print(f"lienzos (canvas) a la vista: {datos['lienzos_no_evaluables']}: su texto no se mide (no evaluable de C1); míralos en captura")
    if not medir_movil:
        print("móvil (390 px): NO se mide (" + ("--sin-movil" if forzar_movil is False else "MOVIL = False en el adaptador")
              + "); P1@movil y B3@movil «no aplica»")
    elif movil is None:
        print("aviso: el adaptador no dice si la aplicación se usa en móvil (MOVIL): la prioridad de P1@movil y B3@movil la decides tú")
    print("tamaños de letra distintos:", len(datos["tamanos"]), "| familias:", list(datos["familias"])[:5],
          "| radios distintos:", len(datos["radios"]))
    if glob["paginas_con_fallo_en_pixeles"]:
        print("sin medición en píxeles (el resto de la página sí):", "; ".join(glob["paginas_con_fallo_en_pixeles"]))
    if glob["paginas_cortadas_por_tiempo"]:
        print("medición en píxeles cortada por --tope-pagina:", "; ".join(glob["paginas_cortadas_por_tiempo"]))
    print(f"B3: {datos['B3_exentos_por_separacion']} objetivos pequeños exentos por separación (WCAG 2.5.8)")
    print(f"sobre vidrio o imagen ({' y '.join(TEMAS_TODOS)}): {glob['elementos']} textos; medidos en píxeles {glob['medidos_en_pixeles']} "
          f"(textos y bordes de campo); SIN MEDIR {glob['sin_medir']} (tapados, fuera del recorrido o en contenedores con su "
          f"propio desplazamiento); texto de SVG, que no se mide: {glob['texto_svg_no_medido']}" + ("" if con_pixeles else " (--sin-pixeles)"))
    if datos["clics_sin_registro_de_oyentes"]:
        print(f"aviso: en {len(datos['clics_sin_registro_de_oyentes'])} medidas no se pudo registrar los oyentes de clic "
              f"(B10 solo ve onclick, @click y jQuery)")
    if datos["paginas_no_listas"]:
        print(f"AVISO: {len(datos['paginas_no_listas'])} medidas no estaban listas al medir (se midieron igual; repítelas "
              f"con más --espera-lista o un --listo):")
        for k, v in list(datos["paginas_no_listas"].items())[:15]:
            print(f"   {k}: {'; '.join(v)[:120]}")
    if datos["reintentadas"]:
        print("reintentadas:", "; ".join(f"{k} {v}" for k, v in datos["reintentadas"].items()))
    if datos["sin_medir_por_tope"]:
        print(f"AVISO: TOPE GLOBAL ({int(tope_global)} s): {len(datos['sin_medir_por_tope'])} medidas SIN MEDIR: "
              + ", ".join(datos["sin_medir_por_tope"][:20]) + (" …" if len(datos["sin_medir_por_tope"]) > 20 else ""))
    if datos["fallidas"]:
        print("fallidas:", "; ".join(datos["fallidas"][:10]) + (" …" if len(datos["fallidas"]) > 10 else ""))
    if datos.get("tope_detalle") is not None:
        omit = sum(d.get("detalle_omitidos", 0) for d in datos["reglas"].values())
        print(f"detalle: {omit} casos omitidos por --detalle-max {detalle_max}" + (" (0 = sin corte)" if not detalle_max else ""))


def informe_ruido(pasadas):
    """Qué reglas y páginas cambian de recuento entre pasadas idénticas."""
    n = len(pasadas)
    claves = set()
    for d in pasadas:
        for p, c in d["por_pagina"].items():
            claves.update((p, r) for r in c)
        for p, c in d["por_pagina_no_evaluables"].items():
            claves.update((p, "no evaluable · " + r) for r in c)
    variables = []
    for p, r in sorted(claves):
        if r.startswith("no evaluable · "):
            serie = [d["por_pagina_no_evaluables"].get(p, {}).get(r[15:], 0) for d in pasadas]
        else:
            serie = [d["por_pagina"].get(p, {}).get(r, 0) for d in pasadas]
        if min(serie) != max(serie):
            variables.append({"regla": r, "pagina": p, "serie": serie, "amplitud": max(serie) - min(serie)})
    # firmas que cambian, para ver la causa
    firmas = defaultdict(lambda: [0] * n)
    for i, d in enumerate(pasadas):
        for regla, pagina, zona, firma, k in d["matriz"]["casos"]:
            firmas[(regla, pagina, firma)][i] += k
    firmas_var = [{"regla": r, "pagina": p, "firma": f, "serie": s} for (r, p, f), s in sorted(firmas.items()) if min(s) != max(s)]
    totales = {}
    for d in pasadas:
        for r, x in d["reglas"].items():
            totales.setdefault(r, [0] * n)
    for i, d in enumerate(pasadas):
        for r, x in d["reglas"].items():
            totales[r][i] = x["hallazgos"]
    fallidas = [d["fallidas"] for d in pasadas]
    no_listas = [sorted(d["paginas_no_listas"]) for d in pasadas]
    return {"pasadas": n, "variables": variables, "firmas_variables": firmas_var,
            "totales_por_regla": {r: s for r, s in sorted(totales.items())},
            "reglas_variables": sorted({v["regla"] for v in variables}), "fallidas_por_pasada": fallidas,
            "no_listas_por_pasada": no_listas}


def ruido_md(inf):
    lineas = [f"## Ruido: {inf['pasadas']} pasadas idénticas", "",
              "Lo que cambia aquí sin tocar nada no se puede atribuir a un cambio de la interfaz.", ""]
    if not inf["variables"]:
        lineas.append("Ningún recuento cambia entre pasadas.")
    else:
        lineas += ["| Regla | Página | Recuento por pasada | Amplitud |", "|---|---|---|---:|"]
        for v in inf["variables"]:
            lineas.append(f"| {v['regla']} | {v['pagina']} | {' · '.join(map(str, v['serie']))} | {v['amplitud']} |")
        if inf["firmas_variables"]:
            lineas += ["", "Firmas que cambian:", "", "| Regla | Página | Firma | Por pasada |", "|---|---|---|---|"]
            for v in inf["firmas_variables"][:60]:
                lineas.append(f"| {v['regla']} | {v['pagina']} | `{v['firma']}` | {' · '.join(map(str, v['serie']))} |")
    lineas += ["", "Totales por regla y pasada:", "", "| Regla | Por pasada |", "|---|---|"]
    for r, s in inf["totales_por_regla"].items():
        lineas.append(f"| {r} | {' · '.join(map(str, s))}{'  ← cambia' if min(s) != max(s) else ''} |")
    if any(inf["fallidas_por_pasada"]):
        lineas += ["", "Páginas fallidas por pasada: " + " | ".join(str(len(f)) for f in inf["fallidas_por_pasada"])]
    if any(inf["no_listas_por_pasada"]):
        lineas += ["", "Medidas que no estaban listas, por pasada: " + " | ".join(str(len(f)) for f in inf["no_listas_por_pasada"])]
    return "\n".join(lineas) + "\n"


def cabecera_contrafactual(base, con):
    """Qué páginas entran de verdad en la comparación: las que fallan en una de las dos pasadas se quitan."""
    def caidas(d):
        return {f.split(":", 2)[1] for f in d["fallidas"]}
    fuera = sorted(caidas(base) | caidas(con))
    total = len(paginas)
    lineas = [f"**Páginas comparadas: {total - len(fuera)} de {total}.**"]
    if fuera:
        lineas.append(f"**AVISO: {len(fuera)} páginas fallaron en alguna de las dos pasadas y quedan FUERA de la "
                      f"comparación** (sus casos no se cuentan ni como arreglados ni como nuevos): " + ", ".join(fuera))
    reint = {**{f"sin CSS · {k}": v for k, v in base.get("reintentadas", {}).items()},
             **{f"con CSS · {k}": v for k, v in con.get("reintentadas", {}).items()}}
    if reint:
        lineas.append("Reintentadas: " + "; ".join(f"{k}: {v}" for k, v in reint.items()))
    nl = sorted(set(base.get("paginas_no_listas", {})) | set(con.get("paginas_no_listas", {})))
    if nl:
        lineas.append(f"No estaban listas al medir (comparadas igual; míralas): {', '.join(nl[:20])}")
    return "\n\n".join(lineas) + "\n\n"


def _responde(base):
    try:
        urllib.request.urlopen(base, timeout=3)
        return True
    except urllib.error.HTTPError:
        return True
    except Exception:  # noqa: BLE001
        return False


def _vivos():
    """Los .vivo de servidor.py para el puerto del adaptador (el del propio adaptador primero)."""
    if not adaptador or not ruta_adaptador:
        return []
    base = getattr(adaptador, "BASE", None)
    puerto = getattr(adaptador, "PUERTO", None) or (urllib.parse.urlparse(base).port if base else None)
    if not puerto:
        return []
    return [v for v in [ruta_adaptador.with_name(f"{ruta_adaptador.stem}.{puerto}.vivo")]
            + sorted(ruta_adaptador.parent.glob(f"*.{puerto}.vivo")) if v.exists()]


def _pid_vivo(pid):
    """¿Sigue vivo ese proceso? Sin mandarle nada (en Windows, os.kill lo terminaría)."""
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        codigo = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(codigo))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and codigo.value == 259                           # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _comprobar_pid(v):
    """Un .vivo cuyo pid no existe es un huérfano (servidor.py murió sin borrarlo): su origen y su estado no valen."""
    m = re.search(r"^pid (\d+)", v.read_text(encoding="utf-8", errors="replace"), re.M) if v.exists() else None
    if not m:
        print(f"ERROR: {v.name} no dice el pid de servidor.py: no puedo saber si sigue vivo. No mido nada. Código 4.", flush=True)
        sys.exit(4)
    if not _pid_vivo(int(m.group(1))):
        print(f"ERROR: {v.name} es huérfano: su servidor.py (pid {m.group(1)}) ya no existe, así que su origen y su estado no "
              f"valen. Bórralo o vuelve a arrancar servidor.py. No mido nada. Código 4.", flush=True)
        sys.exit(4)


def _esperar_servidor_listo():
    """Con REUTILIZAR_SERVIDOR=1, si servidor.py dice «estado arrancando», espera a «estado listo» (como mucho
    --espera-servidor s). Si no llega, avisa y termina con código 4: medir un servidor a medio arrancar da cifras
    falsas. Un .vivo sin línea de estado (formato anterior) se toma por listo, con un aviso."""
    if os.environ.get("REUTILIZAR_SERVIDOR") != "1":
        return
    vivos = _vivos()
    if not vivos:
        return
    v = vivos[0]
    _comprobar_pid(v)
    leer = lambda: re.search(r"^estado (\S+)", v.read_text(encoding="utf-8", errors="replace"), re.M) if v.exists() else None
    m = leer()
    if not m:
        print(f"aviso: {v.name} no dice su estado (servidor.py anterior): lo doy por listo", flush=True)
        return
    t0 = time.time()
    while m and m.group(1) != "listo" and time.time() - t0 < espera_servidor:
        if int(time.time() - t0) % 10 == 0:
            print(f"esperando a que el servidor reutilizado esté listo ({v.name}: estado {m.group(1)})…", flush=True)
        time.sleep(1)
        m = leer()
    if v.exists():
        _comprobar_pid(v)
    if not v.exists():
        print(f"ERROR: el servidor reutilizado se paró mientras lo esperaba ({v.name} ha desaparecido). No mido nada.", flush=True)
        sys.exit(4)
    if not m or m.group(1) != "listo":
        print(f"ERROR: el servidor reutilizado no está listo tras {int(espera_servidor)} s ({v.name}: estado "
              f"{m.group(1) if m else '?'}). No mido nada: un servidor a medio arrancar da cifras falsas. Código 4.", flush=True)
        sys.exit(4)


def _origen(reutilizado):
    """Qué árbol sirve el servidor. Si se reutiliza uno que ya corría, el RAIZ del adaptador es el del entorno de
    ESTE cliente, no el del servidor: se lee el .vivo que deja servidor.py, y si no lo hay, se dice que no se sabe."""
    if not adaptador:
        return "las URL dadas", "--urls"
    raiz = next((getattr(adaptador, a) for a in ("RAIZ", "QA", "BASE") if hasattr(adaptador, a)), None)
    if not reutilizado:
        return str(raiz), "servidor arrancado por esta herramienta (RAIZ del adaptador)"
    base = getattr(adaptador, "BASE", None)
    puerto = getattr(adaptador, "PUERTO", None) or (urllib.parse.urlparse(base).port if base else None)
    for v in _vivos():
        if v.exists():
            m = re.search(r"^origen (.*)$", v.read_text(encoding="utf-8", errors="replace"), re.M)
            if m:
                return m.group(1).strip(), f"servidor reutilizado; lo dice servidor.py ({v.name})"
    return "DESCONOCIDO", (f"servidor reutilizado que no arrancó servidor.py: no se sabe qué árbol sirve; el RAIZ de este "
                           f"cliente ({raiz}) puede no ser el del servidor")


def _idioma():
    if idioma_opcion:
        return idioma_opcion, "--idioma"
    if adaptador and getattr(adaptador, "IDIOMA", None):
        return adaptador.IDIOMA, "IDIOMA del adaptador"
    try:
        html = urllib.request.urlopen(paginas[0][1], timeout=10).read(200000).decode("utf-8", "replace")
        m = re.search(r"<html[^>]*\blang=[\"']?([A-Za-z]{2,3}(?:-[A-Za-z0-9]+)?)", html, re.I)
        if m:
            return m.group(1), "lang de <html> de la primera página"
    except Exception:  # noqa: BLE001
        pass
    return "en-US", "por defecto: ni --idioma, ni IDIOMA en el adaptador, ni lang en la página"


inicio = time.time()
base_adaptador = getattr(adaptador, "BASE", None) if adaptador else None
_esperar_servidor_listo()
ya_corria = bool(base_adaptador) and _responde(base_adaptador)
if adaptador and hasattr(adaptador, "arrancar"):
    _arrancar(adaptador)
ORIGEN = _origen(ya_corria and os.environ.get("REUTILIZAR_SERVIDOR") == "1")
idioma, idioma_origen = _idioma()
print(f"origen servido: {ORIGEN[0]} ({ORIGEN[1]}) · idioma {idioma} ({idioma_origen}) · "
      f"tope global {int(tope_global) if tope_global else 'sin tope'} s, por página {int(tope_pagina)} s", flush=True)
try:
    if ruido:
        pasadas = []
        for i in range(ruido):
            t0 = time.time()
            res, rei = medir_todo(css_variante, f"pasada {i + 1}/{ruido}")
            d, casos, exc = agregar(res, css_variante, round(time.time() - t0), rei)
            pasadas.append(d)
            if i == 0:
                escribir(d, salida, casos, exc)
            print(f"pasada {i + 1}/{ruido}: {sum(x['hallazgos'] for x in d['reglas'].values())} casos, {round(time.time() - t0)} s", flush=True)
    elif contrafactual:
        t0 = time.time()
        res, rei = medir_todo(css_variante, "sin el CSS")
        base, casos_base, exc_base = agregar(res, css_variante, round(time.time() - t0), rei)
        css_con = ((css_variante or "") + "\n" + contrafactual).strip()
        t0 = time.time()
        res, rei = medir_todo(css_con, "con el CSS")
        con, casos_con, exc_con = agregar(res, css_con, round(time.time() - t0), rei)
    else:
        resultados, reintentos = medir_todo(css_variante)
finally:
    if adaptador and hasattr(adaptador, "parar"):
        adaptador.parar()

if ruido:
    inf = informe_ruido(pasadas)
    salida.with_suffix(".ruido.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ruido_md(inf)
    salida.with_suffix(".ruido.md").write_text(md, encoding="utf-8")
    imprimir(pasadas[0])
    print()
    print(md)
    print(f"ruido en {salida.with_suffix('.ruido.md')} · primera pasada en {salida}")
elif contrafactual:
    import resumen as _resumen
    escribir(base, salida, casos_base, exc_base)
    ruta_con = salida.with_suffix(".contrafactual.json")
    escribir(con, ruta_con, casos_con, exc_con)
    md = _resumen.comparar_md(base, con, titulo=f"Contrafactual: sin y con `{contrafactual}`",
                              nombres=("sin el CSS", "con el CSS"), contrafactual=True)
    cab = cabecera_contrafactual(base, con)
    # la cabecera va justo debajo del título de la tabla
    partes = md.split("\n", 1)
    md = partes[0] + "\n\n" + cab + (partes[1] if len(partes) > 1 else "")
    salida.with_suffix(".contrafactual.md").write_text(md, encoding="utf-8")
    imprimir(base)
    print()
    print(md)
    print(f"sin el CSS: {salida} · con el CSS: {ruta_con} · tabla: {salida.with_suffix('.contrafactual.md')}")
else:
    datos, casos, exc = agregar(resultados, css_variante, round(time.time() - inicio), reintentos)
    escribir(datos, salida, casos, exc)
    imprimir(datos)
def _codigo_de_salida(d):
    """3 si algo quedó sin medir (páginas fallidas o sin hacer por el tope; píxeles o fases de una animación cortados
    por --tope-pagina); si no, 1 si hay casos (los avisos no cuentan); si no, 0."""
    sv = d.get("sobre_vidrio_o_imagen") or {}
    por_tiempo = any("--tope-pagina" in m or "no dio tiempo" in m
                     for ne in (d.get("no_evaluables") or {}).values() for m in (ne.get("por_motivo") or {}))
    if (d.get("fallidas") or sv.get("paginas_cortadas_por_tiempo") or sv.get("paginas_con_fallo_en_pixeles")
            or (d.get("animaciones_congeladas") or {}).get("medidas_con_fases_incompletas") or por_tiempo):
        return 3
    return 1 if any(r.get("hallazgos") for r in (d.get("reglas") or {}).values()) else 0


_codigos = [_codigo_de_salida(d) for d in (pasadas if ruido else ([base, con] if contrafactual else [datos]))]
codigo = 3 if 3 in _codigos else _codigos[0]
if TOPE_VENCIDO:
    print("\nTOPE GLOBAL vencido: quedaron medidas sin hacer (ver «sin_medir_por_tope»). Código de salida 3.", flush=True)
elif codigo == 3:
    print("\nCódigo de salida 3: quedaron medidas sin hacer o a medias (páginas fallidas, o píxeles o fases cortados "
          "por --tope-pagina): lo de esas páginas no cuenta como «cumple».", flush=True)
sys.exit(codigo)
