"""Contraste medido sobre los píxeles reales del fondo (vidrio, degradados, imágenes, desenfoque).

Uso:
  contraste.py salida.json --adaptador adaptador.py [--entera] [--paralelo N] [opciones] [patrón ...]
  contraste.py salida.json [--entera] [--paralelo N] [--temas oscuro] [opciones] --urls URL [URL ...]

--temas claro,oscuro   qué temas medir (por defecto, los TEMAS del adaptador; con --urls, los dos). Un estilo solo
                       oscuro se mide con --temas oscuro: medir «claro» repetiría lo mismo y doblaría las firmas.
--css REGLAS           mide una variante: inyecta esas reglas CSS antes de medir (¿qué pasa sin esa opacidad?).
--intervalo MS         separación entre las dos muestras de cada vista (por defecto 1000 ms).
--una-muestra          solo una muestra por vista (como antes del 29-11-2026): más rápido, sin detectar lo inestable.
--ruido N              carga cada página N veces (por defecto 1) y mira lo que no sale igual en todas: una firma que
                       solo aparece en algunas cargas (una pantalla que carga tarde) o cuyo peor cambia más de 0,1.
                       - si en ALGUNA carga baja de su mínimo, es «falla a veces»: se queda entre lo medido, con el
                         peor de todas las cargas, cuenta como fallo y lleva «a_veces» con el motivo;
                       - si no baja del mínimo en ninguna, va a apartados como «inestable (sin bajar del mínimo)».
                       «Inestable» no es «cumple»: esos casos se miran a mano. Úsalo en el antes y en el después: un
                       «arreglado» que solo es una carga lenta deja de parecer arreglado, y un fallo que pinta tarde
                       no desaparece.
--sin-iconos           no mide los iconos sin texto (por defecto, sí: ver ICONOS).
--pliegue-no-falla     no sale con código 3 por los textos que quedan fuera de la vista sin --entera (se apartan
                       igual y la salida lo avisa igual).
--pasos-barrido N      posiciones de desplazamiento para medir el texto sobre un vidrio fijo (por defecto 6; 0 = no
                       barrer y apartarlo como «no medible», como antes del 30-11-2026).
--tope S               tiempo máximo de toda la medición, en segundos (por defecto 3600). Lo que quede sin medir se
                       dice en la salida y en <salida>.estado.json.
--tope-pagina S        tiempo máximo por página y tema (por defecto 180). Una página cortada queda «parcial».

Qué hace, en claro y en oscuro a 1440x900 (o en los TEMAS del adaptador):
1. recoge, dentro de las superficies (SUPERFICIES del adaptador: {nombre: selector}; por defecto toda la página):
   - los elementos con texto propio, con su color calculado con alfa, su tamaño de letra y su caja;
   - el texto de los campos (valor de input, opción elegida de select, textarea);
   - los campos (input, select, textarea) para medir su BORDE contra lo que tienen alrededor (regla F14, 3:1);
   - ICONOS SIN TEXTO (desde el 30-11-2026): un <svg> o un icono de fuente (un <i>/<span> vacío con ::before) de
     6 a 64 px, cuando el control que lo lleva (enlace, botón) o su padre no tiene texto: el icono ES el control.
     Se mide su color contra el fondo real, con mínimo 3:1 (O7). Antes no se medían: un `text-white` sobre fondo
     claro (acciones de equipo de una aplicación Flask) era invisible y ninguna herramienta lo vio;
   solo lo que está a la vista y no tapado por otra cosa (barras fijas, un botón flotante, un menú): se comprueba en
   el centro y cerca de las cuatro esquinas;
2. RECORTE: la caja de cada texto se corta por los contenedores que lo recortan (overflow hidden, clip, auto o
   scroll; contain: paint), respetando los posicionados (un absoluto escapa de los contenedores no posicionados) y
   parando en los fijos. Solo se mide la parte visible. Un texto cortado entero se aparta como «recortado».
   FORMA: si el fondo propio del texto (el antepasado más cercano con fondo) tiene esquinas redondeadas (una
   píldora), no se cuentan los píxeles de la caja del texto que caen en las esquinas, fuera de la forma: con 999px
   el percentil 5 contaba el fondo de fuera y dio un 4,36 falso (una aplicación Flask, 29-11-2026). Las filas medidas así llevan
   «en_forma» (casos);
3. captura la página tal cual (para los bordes) y otra vez con todo el texto transparente: ese es el fondo real
   (para los iconos, también sin los iconos);
4. DOS MUESTRAS: espera --intervalo y vuelve a capturar las dos cosas y a leer la caja y el color de cada elemento.
   Lo que cambia entre las dos se aparta como «inestable», con las dos cifras: ni cumple ni falla;
5. NO MEDIBLE: el texto sobre vídeo, lienzo, marco incrustado o imagen se aparta como «no medible», con el motivo y
   la cifra de ese momento solo como orientación.
   VIDRIO FIJO (desde el 30-11-2026): el texto de una barra fija o pegajosa de vidrio, con contenido que pasa por
   debajo, se mide en --pasos-barrido posiciones de desplazamiento de la página (de arriba abajo) y se queda el
   peor: «medido» con «barrido» (las posiciones). Es el peor de esas posiciones, no de todas las posibles: dilo así.
   Antes quedaba entero como «no medible» (904 casos en una aplicación Flask) y nadie medía el estado desplazado;
6. en cada caja mezcla el color del texto sobre cada píxel del fondo y calcula el contraste WCAG; «peor» es el
   percentil 5 (un píxel suelto no cuenta) y «mediana» la del conjunto.
Con --entera recorre la página en pantallazos solapados (hasta 12) y después trae a la vista, uno a uno, los textos
que falten; sin él, solo el primer pantallazo, y lo que queda FUERA DE LA VISTA (bajo el pliegue o a la derecha) se
aparta como «sin medir (fuera de la vista)», con su firma: un cambio que empuja texto bajo el pliegue no parece
arreglado. Para medir de verdad lo de abajo, --entera.
--paralelo N reparte las páginas entre N navegadores (por defecto 4; la máquina es compartida: no pases de 3).

Salidas:
- salida.json: SOLO lo medido de verdad (una fila por firma y color; «cumple», «peor», «mediana», «por_pagina»,
  «peor_pagina», «hex»; y «tipo»: texto, borde de campo o icono; opcionales «en_forma», «barrido» y «a_veces»). Es lo
  que leen regresiones.py y cifras.py.
- salida.apartados.json: lo que no se puede dar por cumple ni por falla, por categoría («recortado», «inestable»,
  «no medible», «sin medir (fuera de la vista)»), firma, color y motivo, con casos, páginas y la cifra orientativa.
  Una cifra de contraste citada nunca sale de aquí.
- salida.estado.json: opciones, páginas medidas, parciales y sin medir (por tiempo o por error), con el motivo.
Código de salida: 0 si se midió todo y todo cumple; 1 si algo no llega a su mínimo; 3 si alguna página quedó sin
medir (también la que responde con una página de error ≥400 que el adaptador no declara en ESTADOS_ESPERADOS, con
nombre o patrón, o cuyo servidor no responde: sale en «sin medir» con el motivo) o parcial, o si quedaron textos fuera de la vista sin medir (sin --entera; --pliegue-no-falla lo desactiva): el
3 manda sobre el 1; 2 uso incorrecto; 4 el servidor no arrancó. Lo apartado por naturaleza («no medible»,
«inestable», «recortado») no cambia el código, pero no es «cumple». Lo dice al final.

Agrupa por firma y color (superficie › etiqueta.clases · color). Marca lo que no llega a 4,5:1 (3:1 si la letra es
grande: 24 px, o 18,66 px en negrita; 3:1 en bordes e iconos). Los colores se normalizan en el navegador.
Los <text> y <tspan> de SVG no se miden como texto (su color va en fill). El texto de ayuda (placeholder) tampoco.
"""
import fnmatch
import importlib.util
import io
import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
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
    sys.exit(0 if len(sys.argv) >= 2 else 2)

from PIL import Image, ImageChops  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

MAX_PASOS = 12
MAX_EXTRA = 25
#: dos muestras: cuánto tiene que cambiar para apartarlo como inestable
UMBRAL_PIXEL = 12        # diferencia en algún canal para que un píxel cuente como cambiado
UMBRAL_FRACCION = 0.02   # fracción de píxeles de la caja que cambian
UMBRAL_MOVIMIENTO = 1.5  # px que se mueve la caja del elemento
UMBRAL_BORDE = 0.05      # diferencia de contraste del borde de un campo entre muestras
UMBRAL_RUIDO = 0.10      # --ruido: diferencia del peor de una firma entre cargas para apartarla
MOTIVO_VIDRIO_FIJO = "vidrio fijo o pegajoso con contenido que se desplaza por debajo"

TRAER = r"""(sups) => {
  for (const sel of Object.values(sups)) for (const raiz of document.querySelectorAll(sel)) {
    const w = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) {
      const el = n.parentElement;
      if (!n.textContent.trim() || !el || el.dataset.ctHecho || el.dataset.ctIntentado || el.closest('svg') || el.closest('select')) continue;
      if (!el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) continue;
      el.dataset.ctIntentado = '1';
      el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
      return true;
    }
  }
  return false;
}"""
SOLAPE = 240   # pantallazos solapados: lo que cae en el borde o bajo una barra fija sale entero en el siguiente
args = sys.argv[1:]
salida = Path(args.pop(0))


def bandera(nombre):
    global args
    si = nombre in args
    args = [a for a in args if a != nombre]
    return si


def opcion(nombre, defecto, tipo=str):
    if nombre in args:
        i = args.index(nombre)
        v = args[i + 1]
        del args[i:i + 2]
        return tipo(v)
    return defecto


entera = bandera("--entera")
una_muestra = bandera("--una-muestra")
sin_iconos = bandera("--sin-iconos")
pliegue_no_falla = bandera("--pliegue-no-falla")
css_variante = opcion("--css", None)
temas_pedidos = opcion("--temas", None)
temas_pedidos = temas_pedidos.split(",") if temas_pedidos else None
paralelo = max(1, opcion("--paralelo", 4, int))
intervalo = max(0, opcion("--intervalo", 1000, int))
cargas = max(1, opcion("--ruido", 1, int))
pasos_barrido = max(0, opcion("--pasos-barrido", 6, int))
tope = opcion("--tope", 3600, float)
tope_pagina = opcion("--tope-pagina", 180, float)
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
superficies = getattr(adaptador, "SUPERFICIES", None) or {"página": "body"}
idioma = getattr(adaptador, "IDIOMA", "es-ES") if adaptador else "es-ES"
#: TEMAS del adaptador: una aplicación solo oscura se mide solo en oscuro
ESQUEMAS = [{"claro": "light", "oscuro": "dark"}[x] for x in (temas_pedidos or (getattr(adaptador, "TEMAS", None) if adaptador else None)
            or ["claro", "oscuro"]) if x in ("claro", "oscuro")]
origen = next((getattr(adaptador, a) for a in ("RAIZ", "QA", "BASE") if adaptador and hasattr(adaptador, a)), None)
if origen:
    print(f"origen servido: {origen}", flush=True)

RECOGER = r"""([sups, iconos]) => {
  const textos = [], campos = [], recortados = [], fuera = [], icos = [], vistos = new Set(), camposVistos = new Set();
  window.__ctN = window.__ctN || 0;
  const lienzo = document.createElement('canvas'); lienzo.width = lienzo.height = 1;
  const cx = lienzo.getContext('2d', {willReadFrequently: true});
  const rgba = (c) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
                        const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const firma = (sup, el) => {
    const cn = typeof el.className === 'string' ? el.className : (el.className && el.className.baseVal) || '';
    const c = cn.trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.');
    return sup + ' › ' + el.tagName.toLowerCase() + (c ? '.' + c : '');
  };
  const visible = (el, b) => {
    let x0 = b.left, y0 = b.top, x1 = b.left + b.width, y1 = b.top + b.height;
    let escapa = false, desplazable = false, oculto = false;
    for (let c = el; c && c !== document.body && c !== document.documentElement; c = c.parentElement) {
      const cs = getComputedStyle(c);
      const posicionado = cs.position !== 'static';
      const enLinea = cs.display === 'inline' || cs.display === 'contents';
      const pinta = /paint|strict|content/.test(cs.contain || '');
      const rx = !enLinea && (cs.overflowX !== 'visible' || pinta), ry = !enLinea && (cs.overflowY !== 'visible' || pinta);
      if ((rx || ry) && (!escapa || posicionado)) {
        const r = c.getBoundingClientRect();
        const L = r.left + c.clientLeft, T = r.top + c.clientTop;
        const W = c.clientWidth || r.width, H = c.clientHeight || r.height;
        if (rx) { x0 = Math.max(x0, L); x1 = Math.min(x1, L + W); }
        if (ry) { y0 = Math.max(y0, T); y1 = Math.min(y1, T + H); }
        if (/auto|scroll/.test(cs.overflowX + cs.overflowY) && (c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1))
          desplazable = true;
        if (r.width <= 2 && r.height <= 2) oculto = true;
      }
      if (/rect\(\s*0(px)?[ ,]+0/.test(cs.clip || '') || /inset\(\s*50%/.test(cs.clipPath || '')) {
        oculto = true; x1 = x0; y1 = y0;
      }
      if (escapa && posicionado) escapa = false;
      if (cs.position === 'fixed') break;
      if (cs.position === 'absolute') escapa = true;
    }
    return {left: x0, top: y0, width: Math.max(0, x1 - x0), height: Math.max(0, y1 - y0), desplazable, oculto,
            parcial: x0 > b.left + 1 || y0 > b.top + 1 || x1 < b.left + b.width - 1 || y1 < b.top + b.height - 1};
  };
  const enVentana = (b) => !(b.top < 0 || b.left < 0 || b.top + b.height > innerHeight || b.left + b.width > innerWidth);
  const aLaVista = (el, b) => {
    if (b.width < 2 || b.height < 2 || !enVentana(b)) return false;
    const dx = Math.min(3, b.width / 4), dy = Math.min(3, b.height / 4), R = b.left + b.width, B = b.top + b.height;
    return [[b.left + b.width / 2, b.top + b.height / 2], [b.left + dx, b.top + dy], [R - dx, b.top + dy],
            [b.left + dx, B - dy], [R - dx, B - dy]].every(([x, y]) => {
      const e = document.elementFromPoint(x, y);
      return e && (e === el || el.contains(e) || e.contains(el));
    });
  };
  // fuera de la vista (no tapado): bajo el pliegue, a la derecha, o encima del todo
  const dondeFuera = (b) => b.top >= innerHeight - 1 || b.top + b.height > innerHeight ? 'bajo el pliegue'
                          : b.left + b.width > innerWidth ? 'a la derecha de la ventana' : 'por encima o a la izquierda de la ventana';
  const opacidad = (el) => { let o = 1; for (let e = el; e; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  const vidrio = (cs) => (cs.backdropFilter && cs.backdropFilter !== 'none') || (cs.webkitBackdropFilter && cs.webkitBackdropFilter !== 'none');
  const noMedible = (el, b) => {
    const pila = document.elementsFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    if (pila.some(e => e.tagName === 'VIDEO')) return 'sobre vídeo';
    if (pila.some(e => e.tagName === 'CANVAS')) return 'sobre un lienzo (canvas: lo pinta JavaScript)';
    if (pila.some(e => /^(IFRAME|EMBED|OBJECT)$/.test(e.tagName))) return 'sobre un marco incrustado';
    if (pila.some(e => /^(IMG|PICTURE)$/.test(e.tagName) || e.tagName.toLowerCase() === 'image')) return 'sobre imagen';
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (!/url\(/.test(cs.backgroundImage)) continue;
      const tam = cs.backgroundSize.split(',')[0].trim().split(/\s+/).map(parseFloat);
      if (/no-repeat/.test(cs.backgroundRepeat) && tam.length && tam.every(v => v > 0 && v <= 40)) continue;
      return 'sobre imagen de fondo (url)';
    }
    let g = null;
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) if (vidrio(getComputedStyle(e))) { g = e; break; }
    if (g) {
      let fijo = false;
      for (let e = g; e && e !== document.documentElement; e = e.parentElement) {
        const p = getComputedStyle(e).position; if (p === 'fixed' || p === 'sticky') { fijo = true; break; }
      }
      const detras = pila.filter(e => e !== g && !g.contains(e) && !e.contains(g));
      if (detras.some(e => /^(VIDEO|CANVAS|IMG|PICTURE|IFRAME)$/.test(e.tagName))) return 'vidrio sobre imagen, vídeo o lienzo';
      if (fijo && detras.some(e => e !== document.body && e !== document.documentElement))
        return '""" + MOTIVO_VIDRIO_FIJO + r"""';
    }
    return null;
  };
  // el fondo propio del texto (antepasado más cercano con fondo) y sus esquinas: una píldora no cuenta sus esquinas
  const forma = (el) => {
    for (let e = el; e && e !== document.body && e !== document.documentElement; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (rgba(cs.backgroundColor)[3] > 0 || cs.backgroundImage !== 'none') {
        const r = e.getBoundingClientRect();
        const rad = ['borderTopLeftRadius', 'borderTopRightRadius', 'borderBottomRightRadius', 'borderBottomLeftRadius'].map(k => {
          const v = (cs[k] || '0').split(' ')[0];
          return v.endsWith('%') ? parseFloat(v) / 100 * Math.min(r.width, r.height) : parseFloat(v) || 0; });
        if (Math.max(...rad) < 2) return null;
        const f = Math.min(1, r.width / ((rad[0] + rad[1]) || 1), r.width / ((rad[3] + rad[2]) || 1),
                           r.height / ((rad[0] + rad[3]) || 1), r.height / ((rad[1] + rad[2]) || 1));
        return {caja: [r.left, r.top, r.width, r.height], radios: rad.map(x => x * f)};
      }
    }
    return null;
  };
  const marcar = (el) => { if (!el.dataset.ctId) el.dataset.ctId = String(++window.__ctN); return el.dataset.ctId; };
  const pieza = (e) => e.tagName.toLowerCase() + '.' + (typeof e.className === 'string' ? e.className.trim().split(/\s+/).sort().join('.') : '');
  const ficha = (sup, el, texto, b, color) => {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    const c = color || cs.color;
    return {firma: firma(sup, el), texto: texto.slice(0, 30), color: c, rgba: rgba(c), opacidad: opacidad(el),
            px: parseFloat(cs.fontSize), peso: +cs.fontWeight, caja: [b.left, b.top, b.width, b.height],
            id: marcar(el), pieza: pieza(el), cajaEl: [r.left, r.top, r.width, r.height], parcial: !!b.parcial,
            apartado: noMedible(el, b), forma: color ? null : forma(el)};
  };
  // icono sin texto: <svg> o icono de fuente (vacío, con ::before), de 6 a 64 px; devuelve su color o null
  const colorIcono = (el) => {
    const tag = el.tagName.toLowerCase();
    if (tag !== 'svg' && el.closest('svg')) return null;
    const r = el.getBoundingClientRect();
    if (r.width < 6 || r.height < 6 || r.width > 64 || r.height > 64) return null;
    if (tag === 'svg') {
      const f = el.querySelector('path,circle,rect,polygon,polyline,line,ellipse,use') || el;
      const cs = getComputedStyle(f);
      let c = cs.fill;
      if (!c || c === 'none' || /url\(/.test(c) || rgba(c)[3] === 0) c = cs.stroke;
      if (!c || c === 'none' || /url\(/.test(c) || rgba(c)[3] === 0) return null;
      return c;
    }
    if ((el.textContent || '').trim() || el.children.length) return null;
    const b = getComputedStyle(el, '::before');
    if (!b.content || /^(none|normal|""|'')$/.test(b.content)) return null;
    return b.color;
  };
  // ¿el control que lleva el icono (o su padre) no tiene texto A LA VISTA? (el texto «solo para lectores de pantalla»
  // no cuenta: visualmente el icono sigue siendo el control entero)
  const sinTexto = (el) => {
    const ctl = el.closest('a,button,[role=button],[role=link],[role=tab],label,summary') || el.parentElement;
    if (!ctl) return true;
    const w = document.createTreeWalker(ctl, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) {
      if (!n.textContent.trim()) continue;
      let oculto = false;
      for (let e = n.parentElement; e && e !== ctl.parentElement; e = e.parentElement) {
        const cs = getComputedStyle(e);
        if (cs.display === 'none' || cs.visibility === 'hidden' || /rect\(\s*0(px)?[ ,]+0/.test(cs.clip || '') ||
            /inset\(\s*50%/.test(cs.clipPath || '')) { oculto = true; break; }
      }
      if (!oculto) return false;
    }
    return true;
  };
  for (const [sup, sel] of Object.entries(sups)) {
    for (const raiz of document.querySelectorAll(sel)) {
      const w = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = w.nextNode())) {
        if (!n.textContent.trim()) continue;
        const el = n.parentElement;
        if (!el || vistos.has(el) || el.dataset.ctHecho || el.closest('svg') || el.closest('select')) continue;
        vistos.add(el);
        const cs = getComputedStyle(el);
        if (cs.visibility === 'hidden' || cs.display === 'none') continue;
        const r = document.createRange(); r.selectNodeContents(n);
        const b = r.getBoundingClientRect();
        if (b.width < 1 || b.height < 1 || opacidad(el) === 0) continue;
        const v = visible(el, b);
        if (v.width < 2 || v.height < 2) {
          if (v.desplazable && !v.oculto) continue;
          el.dataset.ctHecho = '1';
          recortados.push({firma: firma(sup, el), tipo: 'texto', color: cs.color, texto: n.textContent.trim().slice(0, 30),
                           motivo: v.oculto ? 'oculto a la vista (texto solo para lectores de pantalla)'
                                            : 'cortado entero por su contenedor (overflow)'});
          continue;
        }
        if (!aLaVista(el, v)) {
          if (!enVentana(v) && !v.oculto)
            fuera.push({firma: firma(sup, el), tipo: 'texto', color: cs.color, px: parseFloat(cs.fontSize),
                        texto: n.textContent.trim().slice(0, 30), motivo: dondeFuera(v)});
          continue;
        }
        el.dataset.ctHecho = '1';
        textos.push(ficha(sup, el, n.textContent.trim(), v));
      }
      for (const el of raiz.querySelectorAll('input:not([type=checkbox]):not([type=radio]):not([type=hidden]), select, textarea')) {
        if (camposVistos.has(el) || el.dataset.ctHecho) continue;
        camposVistos.add(el);
        const b = el.getBoundingClientRect();
        if (b.width < 2 || b.height < 2) continue;
        const v = el.parentElement ? visible(el.parentElement, b) : b;
        if (v.width < 2 || v.height < 2) {
          if (v.desplazable && !v.oculto) continue;
          el.dataset.ctHecho = '1';
          recortados.push({firma: firma(sup, el), tipo: 'borde de campo', color: '', texto: '',
                           motivo: 'cortado entero por su contenedor (overflow)'});
          continue;
        }
        if (!aLaVista(el, v)) continue;
        el.dataset.ctHecho = '1';
        const cs = getComputedStyle(el);
        if (v.parcial) {
          recortados.push({firma: firma(sup, el), tipo: 'borde de campo', color: '', texto: '',
                           motivo: 'campo cortado en parte por su contenedor: no se ven sus cuatro bordes'});
        } else {
          campos.push({firma: firma(sup, el), caja: [b.left, b.top, b.width, b.height], id: marcar(el), pieza: pieza(el),
                       cajaEl: [b.left, b.top, b.width, b.height], borde: parseFloat(cs.borderLeftWidth) || 0,
                       apartado: noMedible(el, b)});
        }
        const valor = el.tagName === 'SELECT' ? (el.selectedOptions[0] || {}).text || '' : el.value || '';
        if (!valor.trim()) continue;
        const pl = parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth), pt = parseFloat(cs.paddingTop) + parseFloat(cs.borderTopWidth);
        const alto = Math.min(b.height - 2 * pt, parseFloat(cs.fontSize) * 1.3);
        const caja = {left: b.left + pl, top: b.top + pt, width: Math.min(b.width - 2 * pl, valor.length * parseFloat(cs.fontSize) * 0.5), height: alto};
        const vc = visible(el, caja);
        if (vc.width < 2 || vc.height < 2) continue;
        textos.push(ficha(sup, el, valor.trim(), vc));
      }
      if (iconos) for (const el of raiz.querySelectorAll('svg, i, span')) {
        if (el.dataset.ctHecho || el.closest('[data-ct-icono]')) continue;
        const color = colorIcono(el);
        if (!color || !sinTexto(el)) continue;
        if (!el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) || opacidad(el) === 0) continue;
        const b = el.getBoundingClientRect();
        const v = visible(el, b);
        if (v.width < 2 || v.height < 2) continue;
        if (!aLaVista(el, v)) continue;
        el.dataset.ctHecho = '1'; el.dataset.ctIcono = '1';
        icos.push(ficha(sup, el, '(icono)', v, color));
      }
    }
  }
  return {textos, campos, recortados, fuera, iconos: icos};
}"""
RELEER = r"""(pedidos) => pedidos.map(([id, x, y]) => {
  const pieza = (e) => e.tagName.toLowerCase() + '.' + (typeof e.className === 'string' ? e.className.trim().split(/\s+/).sort().join('.') : '');
  let el = document.querySelector('[data-ct-id="' + id + '"]'), repintado = false;
  if (!el) {
    const otro = document.elementFromPoint(x, y);
    if (!otro) return null;
    el = otro; repintado = true;
  }
  const r = el.getBoundingClientRect();
  return {cajaEl: [r.left, r.top, r.width, r.height], color: getComputedStyle(el).color, pieza: pieza(el), repintado};
})"""
OCULTAR = ("*{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;"
           "caret-color:transparent!important;transition:none!important;animation:none!important}")
#: para los iconos: además los iconos de SVG y los de fuente (::before)
OCULTAR_ICONOS = OCULTAR + ("svg,svg *{fill:transparent!important;stroke:transparent!important}"
                            "*::before,*::after{color:transparent!important;-webkit-text-fill-color:transparent!important}")


def lum(c):
    def f(x):
        x /= 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def contraste(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mediana_color(pixeles):
    return tuple(statistics.median(p[i] for p in pixeles) for i in range(3))


def a_hex(rgba):
    return "#" + "".join(f"{int(round(v)):02x}" for v in rgba[:3]) + ("" if rgba[3] >= 0.999 else f"{int(round(rgba[3] * 255)):02x}")


def borde_contra_fuera(img, caja, grosor):
    """Contraste del borde de un campo contra lo que tiene justo fuera, en los cuatro lados (el peor)."""
    x, y, w, h = (int(round(v)) for v in caja)
    if grosor < 0.5 or w < 8 or h < 8:
        return None
    filas = range(y + h // 3, y + 2 * h // 3)
    cols = range(x + w // 4, x + 3 * w // 4)
    lados = [
        ([[(x + d, j) for j in filas] for d in (-1, 0, 1)], [(x - 4, j) for j in filas]),
        ([[(x + w - 1 + d, j) for j in filas] for d in (-1, 0, 1)], [(x + w + 3, j) for j in filas]),
        ([[(i, y + d) for i in cols] for d in (-1, 0, 1)], [(i, y - 4) for i in cols]),
        ([[(i, y + h - 1 + d) for i in cols] for d in (-1, 0, 1)], [(i, y + h + 3) for i in cols]),
    ]
    dentro_img = lambda ps: [p for p in ps if 0 <= p[0] < img.width and 0 <= p[1] < img.height]
    peor = None
    for franja, fuera in lados:
        fuera = dentro_img(fuera)
        if not fuera:
            continue
        cf = mediana_color([img.getpixel(p) for p in fuera])
        mejor = max((contraste(mediana_color([img.getpixel(p) for p in col]), cf) for col in map(dentro_img, franja) if col),
                    default=None)
        if mejor is not None:
            peor = mejor if peor is None else min(peor, mejor)
    return peor


def captura(page):
    return Image.open(io.BytesIO(page.screenshot())).convert("RGB")


def en_la_forma(px, py, forma, contenida):
    """¿El píxel (px, py) cae dentro de la forma redondeada del fondo del texto? Si la caja del texto cabe en la de su
    fondo (con 1,5 px de redondeo), lo de fuera de esa caja es el redondeo de la captura y no cuenta; si el texto se
    sale de su píldora, lo de fuera sí cuenta: está de verdad sobre el fondo de fuera."""
    # la forma, encogida 1 px: el borde suavizado (antialias) de la píldora mezcla los dos fondos y no es fondo del
    # texto (con 999px, una píldora de 21 px de alto tiene filas enteras así)
    X, Y, W, H = forma["caja"]
    X, Y, W, H = X + 1, Y + 1, W - 2, H - 2
    tl, tr, br, bl = (max(0.0, r - 1) for r in forma["radios"])
    x, y = px + 0.5, py + 0.5
    if not (X <= x <= X + W and Y <= y <= Y + H):
        if contenida:
            return False
        en_el_filo = X - 1 <= x <= X + W + 1 and Y - 1 <= y <= Y + H + 1
        return not en_el_filo
    for cx_, cy_, r, en_esquina in ((X + tl, Y + tl, tl, x < X + tl and y < Y + tl),
                                    (X + W - tr, Y + tr, tr, x > X + W - tr and y < Y + tr),
                                    (X + W - br, Y + H - br, br, x > X + W - br and y > Y + H - br),
                                    (X + bl, Y + H - bl, bl, x < X + bl and y > Y + H - bl)):
        if en_esquina and r > 0 and (x - cx_) ** 2 + (y - cy_) ** 2 > r * r:
            return False
    return True


def contrastes_texto(t, fondo):
    """Lista ordenada de contrastes del texto t sobre cada píxel (uno de cada tres) de su caja en el fondo; con la forma
    del fondo propio, sin las esquinas que quedan fuera de ella. Devuelve (lista, recorte, píxeles quitados)."""
    r, g, b, a = t["rgba"]
    a *= t["opacidad"]
    x, yy, w, h = (int(round(v)) for v in t["caja"])
    x0, y0, x1, y1 = max(x, 0), max(yy, 0), min(x + w, fondo.width), min(yy + h, fondo.height)
    if x1 <= x0 or y1 <= y0 or a == 0:
        return None, None, 0
    recorte = fondo.crop((x0, y0, x1, y1))
    # Pillow 13 avisa de que getdata() desaparecerá en la 14; get_flattened_data() no existe en las anteriores
    datos = list(recorte.get_flattened_data() if hasattr(recorte, "get_flattened_data") else recorte.getdata())
    ancho = x1 - x0
    forma = t.get("forma")
    quitados = 0
    if forma:
        X, Y, W, H = forma["caja"]
        tx, ty, tw, th = t["caja"]
        contenida = tx >= X - 1.5 and ty >= Y - 1.5 and tx + tw <= X + W + 1.5 and ty + th <= Y + H + 1.5
        pix = []
        for i in range(0, len(datos), 3):
            if en_la_forma(x0 + i % ancho, y0 + i // ancho, forma, contenida):
                pix.append(datos[i])
            else:
                quitados += 1
        if not pix:
            pix, quitados = datos[::3], 0
    else:
        pix = datos[::3]
    pix = pix or [fondo.getpixel((x0, y0))]
    cs = sorted(contraste((r * a + p[0] * (1 - a), g * a + p[1] * (1 - a), b * a + p[2] * (1 - a)), p) for p in pix)
    return cs, (x0, y0, x1, y1), quitados


def percentil5(cs):
    return cs[max(0, int(len(cs) * 0.05) - 1)]


def fraccion_cambiada(f1, f2, caja):
    d = ImageChops.difference(f1.crop(caja), f2.crop(caja))
    r, g, b = d.split()
    m = ImageChops.lighter(ImageChops.lighter(r, g), b)
    hist = m.histogram()
    total = sum(hist) or 1
    return sum(hist[UMBRAL_PIXEL + 1:]) / total


def movido(c1, c2):
    return any(abs(a - b) > UMBRAL_MOVIMIENTO for a, b in zip(c1, c2))


class Corte(Exception):
    """Se acabó el tiempo de la página."""


def medir_pagina(page, tema, nombre, limite):
    """Devuelve (filas, parcial): las medidas (dicts) de una página ya cargada: las medidas, los inestables, los no
    medibles, los recortados y lo que queda fuera de la vista, cada uno con su «categoria». parcial: motivo si se
    cortó por tiempo."""
    filas = []
    alto = page.viewport_size["height"]

    def a_tiempo():
        if time.time() > limite:
            raise Corte()

    def apartar(base, categoria, motivo, peor=None, mediana=None, extra=None):
        filas.append(dict(base, categoria=categoria, motivo=motivo, peor=peor, mediana=mediana, pagina=nombre,
                          **(extra or {})))

    def capturar_fondo(css):
        estilo = page.add_style_tag(content=css)
        page.wait_for_timeout(120)
        img = captura(page)
        estilo.evaluate("e => e.remove()")
        return img

    def barrer(lista):
        """Texto e iconos sobre un vidrio fijo: se mide en varias posiciones de desplazamiento y se queda el peor."""
        if not lista:
            return
        y_ini = page.evaluate("scrollY")
        maximo = page.evaluate("document.documentElement.scrollHeight - innerHeight")
        posiciones = sorted({round(maximo * k / max(1, pasos_barrido - 1)) for k in range(pasos_barrido)} | {y_ini}) \
            if maximo > 0 else [y_ini]
        peores = {t["id"]: [] for t in lista}
        medianas = {t["id"]: [] for t in lista}
        for y in posiciones:
            a_tiempo()
            page.evaluate(f"window.scrollTo({{top: {y}, behavior: 'instant'}})")
            page.wait_for_timeout(200)
            fondo = capturar_fondo(OCULTAR_ICONOS)
            pedidos = [[t["id"], t["caja"][0] + t["caja"][2] / 2, t["caja"][1] + t["caja"][3] / 2] for t in lista]
            for t, otra in zip(lista, page.evaluate(RELEER, pedidos)):
                if otra is None or otra["repintado"]:
                    continue
                dx, dy = otra["cajaEl"][0] - t["cajaEl"][0], otra["cajaEl"][1] - t["cajaEl"][1]
                tt = dict(t, caja=[t["caja"][0] + dx, t["caja"][1] + dy, t["caja"][2], t["caja"][3]])
                cs, _, _ = contrastes_texto(tt, fondo)
                if cs:
                    peores[t["id"]].append(percentil5(cs))
                    medianas[t["id"]].append(statistics.median(cs))
        page.evaluate(f"window.scrollTo({{top: {y_ini}, behavior: 'instant'}})")
        page.wait_for_timeout(150)
        for t in lista:
            es_icono = t["texto"] == "(icono)"
            grande = t["px"] >= 24 or (t["px"] >= 18.66 and t["peso"] >= 700)
            base = {"tema": tema, "tipo": "icono" if es_icono else "texto", "firma": t["firma"], "color": t["color"],
                    "hex": a_hex(t["rgba"]), "px": t["px"], "minimo": 3.0 if (grande or es_icono) else 4.5,
                    "ejemplo": t["texto"]}
            if not peores[t["id"]]:
                apartar(base, "no medible", MOTIVO_VIDRIO_FIJO + " (no se pudo releer al desplazar)")
                continue
            filas.append(dict(base, categoria="medido", peor=min(peores[t["id"]]),
                              mediana=statistics.median(medianas[t["id"]]), pagina=nombre,
                              barrido=len(posiciones)))

    def medir_vista():
        a_tiempo()
        datos = page.evaluate(RECOGER, [superficies, not sin_iconos])
        for rc in datos["recortados"]:
            apartar({"tema": tema, "tipo": rc["tipo"], "firma": rc["firma"], "color": rc["color"], "px": 0,
                     "minimo": 3.0 if rc["tipo"] != "texto" else 4.5, "ejemplo": rc["texto"]}, "recortado", rc["motivo"])
        if not entera:
            for fu in datos["fuera"]:
                apartar({"tema": tema, "tipo": "texto", "firma": fu["firma"], "color": fu["color"], "px": fu["px"],
                         "minimo": 4.5, "ejemplo": fu["texto"]}, "sin medir (fuera de la vista)",
                        f"{fu['motivo']}: sin --entera solo se mide el primer pantallazo")
        if not (datos["textos"] or datos["campos"] or datos["iconos"]):
            return
        a_barrer = []
        if pasos_barrido:
            for lista in (datos["textos"], datos["iconos"]):
                for t in [t for t in lista if t["apartado"] == MOTIVO_VIDRIO_FIJO]:
                    a_barrer.append(t)
                    lista.remove(t)
        tal_cual = captura(page)
        fondo = capturar_fondo(OCULTAR)
        fondo_ic = capturar_fondo(OCULTAR_ICONOS) if datos["iconos"] else None
        tal2 = fondo2 = fondo_ic2 = relectura = None
        if not una_muestra:
            page.wait_for_timeout(intervalo)
            todos = datos["textos"] + datos["campos"] + datos["iconos"]
            pedidos = [[x["id"], x["caja"][0] + x["caja"][2] / 2, x["caja"][1] + x["caja"][3] / 2] for x in todos]
            relectura = {}
            for x, otra in zip(todos, page.evaluate(RELEER, pedidos)):
                relectura[x["id"]] = None if otra is None or (otra["repintado"] and otra["pieza"] != x["pieza"]) else otra
            tal2 = captura(page)
            fondo2 = capturar_fondo(OCULTAR)
            fondo_ic2 = capturar_fondo(OCULTAR_ICONOS) if datos["iconos"] else None
        for t, f1, f2, es_icono in ([(t, fondo, fondo2, False) for t in datos["textos"]]
                                    + [(t, fondo_ic, fondo_ic2, True) for t in datos["iconos"]]):
            cs, caja, quitados = contrastes_texto(t, f1)
            if cs is None:
                continue
            grande = t["px"] >= 24 or (t["px"] >= 18.66 and t["peso"] >= 700)
            base = {"tema": tema, "tipo": "icono" if es_icono else "texto", "firma": t["firma"], "color": t["color"],
                    "hex": a_hex(t["rgba"]), "px": t["px"], "minimo": 3.0 if (grande or es_icono) else 4.5,
                    "ejemplo": t["texto"]}
            peor, mediana = percentil5(cs), statistics.median(cs)
            if t["apartado"]:
                apartar(base, "no medible", t["apartado"], peor, mediana)
                continue
            if f2 is not None:
                otra = relectura.get(t["id"])
                motivo = None
                if otra is None:
                    motivo = "desaparece entre las dos muestras"
                elif not es_icono and otra["color"] != t["color"]:
                    motivo = f"cambia de color entre las dos muestras ({t['color']} → {otra['color']})"
                elif movido(t["cajaEl"], otra["cajaEl"]):
                    motivo = "se mueve entre las dos muestras"
                else:
                    fr = fraccion_cambiada(f1, f2, caja)
                    if fr > UMBRAL_FRACCION:
                        motivo = f"el fondo cambia entre las dos muestras ({fr:.0%} de los píxeles)"
                if motivo:
                    cs2, _, _ = contrastes_texto(t, f2)
                    p2 = percentil5(cs2) if cs2 else None
                    apartar(base, "inestable", motivo, min(peor, p2 if p2 is not None else peor), mediana,
                            {"muestras": [round(peor, 2), round(p2, 2) if p2 is not None else None]})
                    continue
            filas.append(dict(base, categoria="medido", peor=peor, mediana=mediana, pagina=nombre,
                              parcial=t.get("parcial", False), en_forma=bool(quitados)))
        for c in datos["campos"]:
            v = borde_contra_fuera(tal_cual, c["caja"], c["borde"])
            if v is None:
                continue
            base = {"tema": tema, "tipo": "borde de campo", "firma": c["firma"], "color": "", "px": 0,
                    "minimo": 3.0, "ejemplo": ""}
            if c["apartado"]:
                apartar(base, "no medible", c["apartado"], v, v)
                continue
            if tal2 is not None:
                otra = relectura.get(c["id"])
                v2 = borde_contra_fuera(tal2, c["caja"], c["borde"])
                motivo = None
                if otra is None:
                    motivo = "desaparece entre las dos muestras"
                elif movido(c["cajaEl"], otra["cajaEl"]):
                    motivo = "se mueve entre las dos muestras"
                elif v2 is not None and abs(v - v2) > UMBRAL_BORDE:
                    motivo = f"lo de alrededor cambia entre las dos muestras ({v:.2f} y {v2:.2f})"
                if motivo:
                    apartar(base, "inestable", motivo, min(v, v2 if v2 is not None else v), v,
                            {"muestras": [round(v, 2), round(v2, 2) if v2 is not None else None]})
                    continue
            filas.append(dict(base, categoria="medido", peor=v, mediana=v, pagina=nombre))
        barrer(a_barrer)

    parcial = None
    try:
        y = 0
        for _ in range(MAX_PASOS if entera else 1):
            page.evaluate(f"window.scrollTo({{top: {y}, behavior: 'instant'}})")
            page.wait_for_timeout(150)
            medir_vista()
            if not entera:
                break
            sy = page.evaluate("scrollY")
            if sy + alto >= page.evaluate("document.documentElement.scrollHeight") - 1:
                break
            y = sy + alto - SOLAPE
        if entera:
            for _ in range(MAX_EXTRA):
                a_tiempo()
                if not page.evaluate(TRAER, superficies):
                    break
                page.wait_for_timeout(150)
                medir_vista()
    except Corte:
        parcial = f"cortada por tiempo (--tope-pagina {tope_pagina:g} s): lo medido hasta ahí se guarda"
    return filas, parcial


def _estado_esperado(nombre):
    """El estado que el adaptador declara para la página en ESTADOS_ESPERADOS, o None. Copia de
    revisor-ux/herramientas/comun_navegador.py:estado_esperado (mismo criterio en todas las herramientas): las claves
    aceptan patrones de fnmatch («errores__*»); gana el nombre exacto y, si no, el patrón más largo."""
    ee = (getattr(adaptador, "ESTADOS_ESPERADOS", None) or {}) if adaptador else {}
    casan = [p for p in ee if p == nombre or fnmatch.fnmatchcase(nombre or "", p)]
    return ee[max(casan, key=lambda p: (p == nombre, len(p)))] if casan else None


def _ir(page, nombre, url, timeout):
    """page.goto que no deja medir una página de error. Copia del criterio de comun_navegador.ir() del revisor: si el
    servidor no responde (net::ERR_…) o la respuesta principal tiene estado ≥400 sin estar en ESTADOS_ESPERADOS, lanza
    «NO MEDIDA: …» y la página sale en «sin_medir» con el motivo. Un tope de tiempo de la carga se tolera, como antes:
    se mide lo que haya cargado."""
    try:
        resp = page.goto(url, wait_until="networkidle", timeout=timeout)
    except Exception as e:  # noqa: BLE001
        if "net::ERR_" in str(e):
            raise RuntimeError(f"NO MEDIDA: el servidor no respondió ({str(e).split('net::')[1].split()[0]}) "
                               f"en {url}") from None
        return
    if resp is not None and resp.status >= 400 and resp.status != _estado_esperado(nombre):
        raise RuntimeError(f"NO MEDIDA: {url} respondió {resp.status}; una página de error no es la pantalla pedida "
                           f"(si ese estado es el esperado, decláralo en ESTADOS_ESPERADOS del adaptador)")


def _preparar(page, nombre, url):
    """Llama a preparar() del adaptador. Si acepta más argumentos, le pasa el nombre y la URL de la página."""
    if not (adaptador and hasattr(adaptador, "preparar")):
        return
    import inspect
    try:
        n = len(inspect.signature(adaptador.preparar).parameters)
    except (TypeError, ValueError):
        n = 1
    adaptador.preparar(page, *((nombre, url)[:max(0, n - 1)]))


inicio = time.time()
estado = {"medidas": [], "parciales": [], "sin_medir": []}


def clave_fila(m):
    return (m["tema"], m["tipo"], m["firma"], m["color"])


def ruido_entre_cargas(medidas_por_carga, tema, nombre):
    """--ruido: lo medido que no sale igual en todas las cargas pasa a «inestable»."""
    n = len(medidas_por_carga)
    peores = []
    for ms in medidas_por_carga:
        d = {}
        for m in ms:
            if m["categoria"] == "medido":
                d[clave_fila(m)] = min(d.get(clave_fila(m), 99.0), m["peor"])
        peores.append(d)
    todas = set().union(*(set(d) for d in peores))
    malas = {}
    for k in todas:
        vals = [d[k] for d in peores if k in d]
        if len(vals) < n:
            malas[k] = f"cambia entre cargas (--ruido {n}): aparece en {len(vals)} de {n}"
        elif max(vals) - min(vals) > UMBRAL_RUIDO:
            malas[k] = f"cambia entre cargas (--ruido {n}): peor de {min(vals):.2f} a {max(vals):.2f}"
    # FALLA A VECES: si en alguna carga queda bajo su mínimo, es un fallo (aunque no salga en todas): se queda entre
    # lo medido, con su peor de todas las cargas y la marca «a_veces». Solo lo que cambia SIN fallar va a «inestable».
    minimo = {clave_fila(m): m["minimo"] for ms in medidas_por_carga for m in ms if m["categoria"] == "medido"}
    falla = {k for k in malas if min(d[k] for d in peores if k in d) < minimo[k]}
    salida_ = []
    for m in medidas_por_carga[0]:
        k = clave_fila(m)
        if m["categoria"] == "medido" and k in falla:
            continue                       # se añade abajo, desde la carga en que sale peor
        if m["categoria"] == "medido" and k in malas:
            salida_.append(dict(m, categoria="inestable", motivo=malas[k] + " (sin bajar del mínimo en ninguna)"))
        else:
            salida_.append(m)
    for k in falla:
        peor_carga = min((ms for ms in medidas_por_carga if k in {clave_fila(m) for m in ms if m["categoria"] == "medido"}),
                         key=lambda ms: min(m["peor"] for m in ms if m["categoria"] == "medido" and clave_fila(m) == k))
        for m in peor_carga:
            if m["categoria"] == "medido" and clave_fila(m) == k:
                salida_.append(dict(m, a_veces=malas[k].replace("cambia entre cargas", "falla a veces")))
    # lo inestable sin fallo que solo salió en otras cargas también se aparta (si no, no queda rastro)
    vistas = {clave_fila(m) for m in medidas_por_carga[0] if m["categoria"] == "medido"} | falla
    for ms in medidas_por_carga[1:]:
        for m in ms:
            k = clave_fila(m)
            if m["categoria"] == "medido" and k in malas and k not in vistas:
                salida_.append(dict(m, categoria="inestable", motivo=malas[k] + " (sin bajar del mínimo en ninguna)"))
                vistas.add(k)
    return salida_


def lote(parte):
    out = []
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for esquema in ESQUEMAS:
            tema = "claro" if esquema == "light" else "oscuro"
            for nombre, url in parte:
                if time.time() - inicio > tope:
                    estado["sin_medir"].append({"pagina": nombre, "tema": tema, "motivo": f"tope global de {tope:g} s"})
                    continue
                por_carga, parcial, fallo = [], None, None
                for _carga in range(cargas):
                    ctx = nav.new_context(viewport={"width": 1440, "height": 900}, color_scheme=esquema, locale=idioma)
                    page = ctx.new_page()
                    page.set_default_timeout(max(5000, int(tope_pagina * 1000)))
                    limite = time.time() + tope_pagina
                    try:
                        _preparar(page, nombre, url)
                        _ir(page, nombre, url, min(20000, int(tope_pagina * 1000)))
                        page.add_style_tag(content="*{transition:none!important;animation:none!important}")
                        if css_variante:
                            page.add_style_tag(content=css_variante)
                        page.wait_for_timeout(900)
                        filas_p, parcial_p = medir_pagina(page, tema, nombre, limite)
                        por_carga.append(filas_p)
                        parcial = parcial or parcial_p
                    except Exception as e:  # noqa: BLE001
                        fallo = f"{type(e).__name__}: {str(e)[:160]}"
                        print(f"aviso: {tema}:{nombre}: {fallo}", file=sys.stderr, flush=True)
                    ctx.close()
                    if fallo:
                        break
                if fallo and not por_carga:
                    estado["sin_medir"].append({"pagina": nombre, "tema": tema, "motivo": fallo})
                    continue
                filas_p = ruido_entre_cargas(por_carga, tema, nombre) if len(por_carga) > 1 else por_carga[0]
                if fallo:
                    parcial = (parcial + "; " if parcial else "") + f"una carga falló ({fallo})"
                if parcial:
                    estado["parciales"].append({"pagina": nombre, "tema": tema, "motivo": parcial})
                estado["medidas"].append({"pagina": nombre, "tema": tema, "cargas": len(por_carga)})
                out.extend(filas_p)
                print(f"  {tema}:{nombre}: {sum(m['categoria'] == 'medido' for m in filas_p)} medidas"
                      + (f" · {parcial}" if parcial else ""), flush=True)
        nav.close()
    return out


if adaptador and hasattr(adaptador, "arrancar"):
    _arrancar(adaptador)
try:
    partes = [p for p in (paginas[i::paralelo] for i in range(paralelo)) if p]
    with ThreadPoolExecutor(len(partes) or 1) as ex:
        medidas = [m for parte in ex.map(lote, partes) for m in parte]
finally:
    if adaptador and hasattr(adaptador, "parar"):
        adaptador.parar()

# lo medido: el formato de siempre
CAMPOS_FILA = ("tema", "tipo", "firma", "color", "px", "minimo", "ejemplo")
grupos = {}
for m in (x for x in medidas if x["categoria"] == "medido"):
    clave = (m["tema"], m["tipo"] if m["tipo"] in ("texto", "icono") else "borde", m["firma"], m["color"])
    fila = grupos.setdefault(clave, dict({k: m[k] for k in CAMPOS_FILA}, **({"hex": m["hex"]} if m.get("hex") else {}),
                                         peor=99.0, medianas=[], casos=0, paginas=set(), por_pagina={}, parciales=0,
                                         en_forma=0, barrido=0, a_veces=""))
    fila["peor"] = min(fila["peor"], m["peor"])
    fila["medianas"].append(m["mediana"])
    fila["casos"] += 1
    fila["parciales"] += 1 if m.get("parcial") else 0
    fila["en_forma"] += 1 if m.get("en_forma") else 0
    fila["barrido"] = max(fila["barrido"], m.get("barrido", 0))
    fila["a_veces"] = fila["a_veces"] or m.get("a_veces", "")
    fila["paginas"].add(m["pagina"])
    fila["por_pagina"][m["pagina"]] = round(min(fila["por_pagina"].get(m["pagina"], 99.0), m["peor"]), 2)

filas = []
for f in grupos.values():
    f["mediana"] = round(statistics.median(f.pop("medianas")), 2)
    f["peor"] = round(f["peor"], 2)
    f["paginas"] = sorted(f["paginas"])
    f["peor_pagina"] = min(f["por_pagina"], key=f["por_pagina"].get)
    f["cumple"] = f["peor"] >= f["minimo"]
    for k in ("parciales", "en_forma", "barrido", "a_veces"):
        if not f[k]:
            f.pop(k)
    filas.append(f)
filas.sort(key=lambda f: (f["cumple"], f["peor"] - f["minimo"]))
salida.write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")

# lo apartado: ni cumple ni falla
apartados = {}
for m in (x for x in medidas if x["categoria"] != "medido"):
    clave = (m["categoria"], m["motivo"], m["tema"], m["tipo"], m["firma"], m["color"])
    a = apartados.setdefault(clave, dict({k: m[k] for k in CAMPOS_FILA}, categoria=m["categoria"], motivo=m["motivo"],
                                         casos=0, paginas=set(), peor_orientativo=None, muestras=[]))
    a["casos"] += 1
    a["paginas"].add(m["pagina"])
    if m.get("peor") is not None:
        a["peor_orientativo"] = round(m["peor"] if a["peor_orientativo"] is None else min(a["peor_orientativo"], m["peor"]), 2)
    if m.get("muestras") and len(a["muestras"]) < 5:
        a["muestras"].append({"pagina": m["pagina"], "valores": m["muestras"]})
lista_apartados = []
for a in apartados.values():
    a["paginas"] = sorted(a["paginas"])
    if not a["muestras"]:
        a.pop("muestras")
    lista_apartados.append(a)
lista_apartados.sort(key=lambda a: (a["categoria"], a["motivo"], -a["casos"]))
ruta_apartados = salida.with_name(salida.stem + ".apartados.json")
ruta_apartados.write_text(json.dumps(lista_apartados, ensure_ascii=False, indent=1), encoding="utf-8")

pedidas = len(paginas) * len(ESQUEMAS)
estado.update(opciones={"entera": entera, "una_muestra": una_muestra, "intervalo": intervalo, "ruido": cargas,
                        "iconos": not sin_iconos, "pasos_barrido": pasos_barrido, "tope": tope, "tope_pagina": tope_pagina,
                        "temas": [("claro" if e == "light" else "oscuro") for e in ESQUEMAS], "variante": css_variante},
              pedidas=pedidas, segundos=round(time.time() - inicio))
ruta_estado = salida.with_name(salida.stem + ".estado.json")
ruta_estado.write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")

print(f"{len(filas)} firmas medidas; no llegan: {sum(not f['cumple'] for f in filas)} "
      f"({len(estado['medidas'])} de {pedidas} páginas×tema, {'enteras' if entera else 'primer pantallazo'}, "
      f"{'una muestra' if una_muestra else f'dos muestras a {intervalo} ms'}"
      + (f", {cargas} cargas (--ruido)" if cargas > 1 else "")
      + f", {round(time.time() - inicio)} s, {len(partes)} navegadores)" + (f" · VARIANTE: {css_variante}" if css_variante else ""))
por_tipo = {}
for f in filas:
    por_tipo[f["tipo"]] = por_tipo.get(f["tipo"], 0) + 1
print("  por tipo: " + ", ".join(f"{k} {v}" for k, v in sorted(por_tipo.items()))
      + (f"; con forma redondeada (esquinas fuera): {sum(1 for f in filas if f.get('en_forma'))}" if any(f.get("en_forma") for f in filas) else "")
      + (f"; vidrio fijo barrido en {max(f.get('barrido', 0) for f in filas)} posiciones: {sum(1 for f in filas if f.get('barrido'))} firmas"
         if any(f.get("barrido") for f in filas) else ""))
for f in filas:
    if not f["cumple"]:
        que = f"{f['px']:.0f}px  " if f["tipo"] == "texto" else ("icono  " if f["tipo"] == "icono" else "borde  ")
        print(f"  {f['tema']:6} peor {f['peor']:5.2f} (mediana {f['mediana']:5.2f}) < {f['minimo']}  {que}"
              f"{f['firma']}  {f['color']}  «{f['ejemplo']}»  ×{f['casos']}  (peor en {f['peor_pagina']})"
              + (f"  [peor de {f['barrido']} posiciones de desplazamiento]" if f.get("barrido") else "")
              + (f"  [{f['a_veces']}]" if f.get("a_veces") else ""))
por_cat = {}
for a in lista_apartados:
    c = por_cat.setdefault(a["categoria"], [0, 0])
    c[0] += 1
    c[1] += a["casos"]
print("apartados (ni cumplen ni fallan; no se citan como contraste): "
      + (", ".join(f"{k} {v[0]} firmas ({v[1]} casos)" for k, v in sorted(por_cat.items())) or "ninguno")
      + f" → {ruta_apartados.name}")
if "sin medir (fuera de la vista)" in por_cat:
    print(f"  AVISO: {por_cat['sin medir (fuera de la vista)'][1]} textos quedaron fuera del primer pantallazo y NO se "
          f"midieron: un cambio que los empuja abajo parece un arreglo. Mide con --entera.")
for a in [a for a in lista_apartados if a["categoria"] != "sin medir (fuera de la vista)"][:40]:
    orient = f"  orientativo {a['peor_orientativo']}" if a["peor_orientativo"] is not None else ""
    print(f"  [{a['categoria']}] {a['tema']:6} {a['firma']}  {a['color']}  ×{a['casos']}  {a['motivo']}{orient}")
if len(lista_apartados) > 40:
    print(f"  … y más en {ruta_apartados.name}")
bajo_pliegue = por_cat.get("sin medir (fuera de la vista)", [0, 0])[1]
codigo = 0
if estado["sin_medir"] or estado["parciales"]:
    print(f"SIN MEDIR: {len(estado['sin_medir'])} páginas×tema; PARCIALES: {len(estado['parciales'])} → {ruta_estado.name}")
    for x in (estado["sin_medir"] + estado["parciales"])[:20]:
        print(f"  {x['tema']}:{x['pagina']}: {x['motivo']}")
    codigo = 3
if bajo_pliegue and not pliegue_no_falla:
    print(f"CÓDIGO 3: {bajo_pliegue} textos fuera de la vista sin medir (sin --entera). Si es a propósito (solo el "
          f"primer pantallazo), --pliegue-no-falla.")
    codigo = 3
if codigo == 0 and any(not f["cumple"] for f in filas):
    codigo = 1                           # algo no llega a su mínimo (también lo que «falla a veces»)
sys.exit(codigo)
