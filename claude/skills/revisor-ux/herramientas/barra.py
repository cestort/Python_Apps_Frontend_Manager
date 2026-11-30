"""Mide las barras de navegación fijas a muchos anchos y altos de ventana: qué se sale, qué tapa y qué no se alcanza.

Uso:
  barra.py salida.json --adaptador adaptador.py [opciones] [patrón ...]
  barra.py salida.json --urls URL [URL ...] [opciones]
  barra.py --comparar antes.json despues.json [--salida comparacion.md]
  barra.py --resumir salida.json        rehace el resumen y el .md desde las medidas guardadas, sin medir

Qué hace, en cada página:
  1. Abre la página a 1440 px y busca las barras: elementos `position: fixed` o `sticky` que ocupan media ventana de
     ancho (barra de arriba o de abajo) o de alto (lateral) y llevan algún control. `--selector CSS` (o
     SELECTORES["barra"] del adaptador) fija cuáles son.
  2. Recorre los anchos sin recargar (cambia el tamaño de la ventana): una rejilla cada `--paso` px (8) entre
     `--desde` (320) y `--hasta` (1440), más cada corte de las media queries de las hojas que sirve la página, a −1, 0 y
     +1 px. Donde cambia algo entre dos anchos medidos, parte el hueco hasta dar con el píxel exacto: un «hasta 1312
     px» es 1312, no «entre 1312 y 1320». Entre dos anchos medidos sin cambio no se afirma nada (con --paso 1, todos).
  3. En cada ancho mide, de cada barra:
     - su caja (izquierda, derecha, ancho, alto, radio de las esquinas);
     - cada hijo que es un control (enlace, botón, campo, `@click`, `role=button`…) o una insignia (`.badge`…), por su
       «tinta» (el texto y los iconos; la caja entera si tiene fondo o borde propios):
         fuera_ventana     entero fuera de la ventana
         cortado_ventana   en parte fuera de la ventana
         fuera_barra       dentro de la ventana pero fuera de la caja de la barra
         sobre_borde       montado sobre el borde de la caja de la barra
         borde_redondeado  dentro de la caja, pero en la esquina que el radio recorta
         recortado         cortado por un contenedor con `overflow` (la barra o uno de dentro)
         tapado            otro elemento queda encima de su centro (elementFromPoint)
         solapado          se pisa con otro hijo de la barra
       Lo que queda fuera pero se trae a la vista desplazando un contenedor de la barra (una lateral larga con
       overflow: auto) o la página (una barra sticky) no es un problema: sale como «se_alcanza_desplazando». Un
       control que no se puede pulsar en su centro (el centro de su caja, fuera de la ventana) se cuenta aparte.
     - si tapa el contenido (barras fijas de arriba o laterales): el primer elemento visible de `main` (o de
       SELECTORES["contenido"]) debe empezar bajo la barra. Da los píxeles tapados de ese primer elemento y del primer
       texto, y si el primer texto queda oculto.
  4. Menús desplegables: en los anchos de corte, más 390, 1280 y 1440 (`--menus todos` en todos; `--menus no`, ninguno),
     abre cada disparador de la barra (desplegables, `aria-haspopup`, `aria-controls`, el botón de menú plegado; dentro
     del menú plegado, también sus desplegables) con un clic de verdad. Si el disparador no se puede pulsar (fuera de la
     ventana, tapado) lo dice y lo abre por JavaScript para medir igual. Del menú abierto mide lo que sale de la
     ventana y, de cada opción, si se ve, si se alcanza desplazando el menú y si algo la tapa. Un menú que sale de la
     ventana pero se recorre entero desplazándolo no es un problema. Un disparador que abre un diálogo en vez de un
     menú se dice, y el diálogo se cierra (o se recarga la página) antes de seguir.
  5. Lo repite en cada alto de `--altos` (por defecto «auto»: 900 y 600, más los cortes de alto de las media queries).
     La rejilla entera va solo en el primer alto; en los demás, los anchos de corte y los anchos donde algo cambió.

Opciones:
  --anchos LISTA      solo esos anchos (sin rejilla ni cortes): «768,992,1199,1200»
  --paso N            separación de la rejilla en px (8; 0 = sin rejilla, solo cortes)
  --desde N --hasta N extremos de la rejilla (320 y 1440)
  --altos auto|LISTA  altos de ventana («auto» = 900,600 y los cortes de alto de las hojas)
  --temas claro,oscuro  qué temas (por defecto el primero del adaptador; la maquetación rara vez cambia con el tema)
  --menus cortes|todos|no
  --selector CSS      las barras que medir (si no, se buscan solas)
  --contenido CSS     dónde empieza el contenido (por defecto SELECTORES["contenido"] o «main, [role=main]»)
  --recargar          recarga la página en cada ancho en vez de solo cambiar el tamaño (más lento; para páginas
                      que solo maquetan al cargar)
  --paralelo N        navegadores a la vez (2)
  --tope S            tope global en segundos (1800); al pasarlo, lo que falta queda en «sin_medir»
  --tope-pagina S     tope por página (420)
  --colgado S         si ninguna llamada al navegador avanza en S segundos (90), el vigilante corta: escribe lo medido,
                      nombra en «sin_medir» la página, el ancho y el alto que se quedaron colgados y sale con código 4
  --sin-animaciones   (por defecto) quita transiciones; --con-animaciones las deja

Salida: salida.json (todo, más «sin_medir» y «avisos») y salida.md (el resumen legible, por página, alto y barra:
qué hijos fallan y en qué tramos de ancho, cuánto tapa, qué menús se salen). Código de salida: 0 sin problemas,
1 con problemas, 2 uso incorrecto, 3 si algo quedó sin medir (manda sobre el 1), 4 si el vigilante cortó una llamada
colgada o el servidor no arrancó. Con --comparar: 1 si algo cambia; 3 si una de las dos tiene «sin medir» o hay
páginas sin pareja (medidas en un solo lado, o con error): las nombra.

Con --comparar: empareja las dos mediciones por página, alto, barra y ancho, y dice dónde cambia la caja de la barra
(«pierde 16 px de ancho en 320–1440») y qué problemas aparecen o desaparecen, con sus tramos.

Lo que no hace: no mide el contraste (contraste.py) ni el foco (sondas.py); no pulsa nada que no sea un disparador de
menú; corta toda petición que no sea GET o HEAD y las rutas de salir.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun_navegador as cn  # noqa: E402

cn.utf8()

SIN_ANIMACIONES = ("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');"
                   "s.textContent='*,*::before,*::after{transition:none!important;animation:none!important;"
                   "scroll-behavior:auto!important}';document.head.appendChild(s)})")

# ── JavaScript ──────────────────────────────────────────────────────────────
COMUN_JS = r"""
const B3 = window.__B3 || (window.__B3 = {});
B3.visible = (e) => {
  if (!e || !e.getBoundingClientRect) return false;
  if (e.checkVisibility && !e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) return false;
  const r = e.getBoundingClientRect();
  return r.width > 0 && r.height > 0;
};
B3.esControl = (e) => {
  const t = e.tagName;
  if (t === 'A' && (e.hasAttribute('href') || e.hasAttribute('role') || e.hasAttribute('tabindex'))) return true;
  if (['BUTTON', 'SELECT', 'TEXTAREA', 'SUMMARY'].includes(t)) return true;
  if (t === 'INPUT' && e.type !== 'hidden') return true;
  const rol = e.getAttribute('role');
  if (rol && ['button', 'link', 'menuitem', 'tab', 'switch', 'checkbox', 'combobox', 'searchbox', 'option'].includes(rol)) return true;
  const ti = e.getAttribute('tabindex');
  if (ti !== null && +ti >= 0) return true;
  if (e.hasAttribute('onclick')) return true;
  const tg = e.getAttribute('data-bs-toggle') || e.getAttribute('data-toggle');
  if (tg && !['tooltip', 'popover'].includes(tg)) return true;
  for (const a of e.attributes) if (a.name === '@click' || a.name.startsWith('@click.') || a.name.startsWith('x-on:click') || a.name.startsWith('v-on:click')) return true;
  return false;
};
B3.esInsignia = (e) => {
  const c = (e.getAttribute('class') || '').toLowerCase();
  return /(^|[\s_-])(badge|pill|counter|count|bubble|notification-count)([\s_-]|$)/.test(c) || e.hasAttribute('data-count');
};
B3.nombre = (e) => {
  const lim = (s) => (s || '').replace(/\s+/g, ' ').trim().slice(0, 40);
  let n = lim(e.getAttribute('aria-label'));
  if (!n && e.getAttribute('aria-labelledby')) n = lim(e.getAttribute('aria-labelledby').split(/\s+/).map(i => (document.getElementById(i) || {}).textContent || '').join(' '));
  if (!n) n = lim(e.innerText);
  if (!n) n = lim(e.getAttribute('title') || e.getAttribute('data-bs-original-title') || e.getAttribute('data-original-title') || e.getAttribute('data-bs-title'));
  if (!n) { const t = e.querySelector('[title],[data-bs-original-title],[data-bs-title],[aria-label],img[alt]'); if (t) n = lim(t.getAttribute('aria-label') || t.getAttribute('title') || t.getAttribute('data-bs-original-title') || t.getAttribute('data-bs-title') || t.getAttribute('alt')); }
  if (!n) n = lim(e.textContent);
  if (!n && e.getAttribute('href')) n = lim(e.getAttribute('href'));
  if (!n) n = e.tagName.toLowerCase() + (e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : '');
  return n;
};
B3.firma = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].slice(0, 3).join('.') : '');
B3.clip = (desde, hasta) => {
  let l = -Infinity, t = -Infinity, r = Infinity, b = Infinity;
  for (let p = desde; p; p = p.parentElement) {
    const c = getComputedStyle(p);
    if (c.overflowX !== 'visible' || c.overflowY !== 'visible') { const q = p.getBoundingClientRect();
      if (c.overflowX !== 'visible') { l = Math.max(l, q.left); r = Math.min(r, q.right); }
      if (c.overflowY !== 'visible') { t = Math.max(t, q.top); b = Math.min(b, q.bottom); } }
    if (p === hasta) break;
  }
  return {l, t, r, b};
};
B3.tinta = (e) => {
  // lo que se ve del elemento: su caja si tiene fondo o borde propios; si no, la unión del texto y los iconos
  const cs = getComputedStyle(e);
  const opaco = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return c !== 'transparent' && c !== 'none'; const p = m[1].split(/[\s,\/]+/).filter(Boolean); return p.length < 4 || parseFloat(p[3]) > 0.05; };
  const r0 = e.getBoundingClientRect();
  if (opaco(cs.backgroundColor) || cs.backgroundImage !== 'none' || (parseFloat(cs.borderTopWidth) + parseFloat(cs.borderBottomWidth) + parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth) > 0 && opaco(cs.borderTopColor)) || cs.boxShadow !== 'none' || ['INPUT', 'SELECT', 'TEXTAREA', 'IMG', 'SVG', 'CANVAS'].includes(e.tagName.toUpperCase()))
    return {l: r0.left, t: r0.top, r: r0.right, b: r0.bottom, caja: true};
  let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
  const sumar = (q, desde) => { const k = B3.clip(desde, e);
    const ql = Math.max(q.left, k.l), qt = Math.max(q.top, k.t), qr = Math.min(q.right, k.r), qb = Math.min(q.bottom, k.b);
    if (qr - ql <= 0 || qb - qt <= 0) return; l = Math.min(l, ql); t = Math.min(t, qt); r = Math.max(r, qr); b = Math.max(b, qb); };
  const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
  let n = w.currentNode;
  while (n) {
    if (n.nodeType === 3) { if (n.textContent.trim()) { const rg = document.createRange(); rg.selectNodeContents(n); for (const q of rg.getClientRects()) sumar(q, n.parentElement); } }
    else if (n !== e) {
      const tg = n.tagName.toUpperCase();
      if (!B3.visible(n)) { n = w.nextSibling() || (w.parentNode() && w.nextSibling()); if (!n) break; continue; }
      const c2 = getComputedStyle(n);
      if (['SVG', 'IMG', 'I', 'CANVAS', 'VIDEO'].includes(tg) || opaco(c2.backgroundColor) || c2.backgroundImage !== 'none') sumar(n.getBoundingClientRect(), n.parentElement);
      else { for (const ps of ['::before', '::after']) { const p = getComputedStyle(n, ps); if (p.content && p.content !== 'none' && p.content !== 'normal' && p.content !== '""') { sumar(n.getBoundingClientRect(), n); break; } } }
    }
    n = w.nextNode();
  }
  for (const ps of ['::before', '::after']) { const p = getComputedStyle(e, ps); if (p.content && p.content !== 'none' && p.content !== 'normal' && p.content !== '""') sumar(r0, e); }
  if (l === Infinity) return {l: r0.left, t: r0.top, r: r0.right, b: r0.bottom, caja: true};
  return {l, t, r, b, caja: false};
};
B3.dentroDeMenu = (e, barra) => {
  let p = e.parentElement;
  while (p && p !== barra) {
    if (p.matches('.dropdown-menu,[role=menu],[role=listbox],[popover]')) return true;
    p = p.parentElement;
  }
  return false;
};
B3.recorte = (e, hasta) => {
  // caja visible tras los contenedores con overflow distinto de visible, de e hacia arriba hasta «hasta» incluido
  let r = e.getBoundingClientRect(); let l = r.left, t = r.top, d = r.right, b = r.bottom, quien = null, desplazable = false;
  let p = e.parentElement;
  while (p) {
    const cs = getComputedStyle(p);
    if ((cs.overflowX !== 'visible' || cs.overflowY !== 'visible') && p !== document.body && p !== document.documentElement) {
      const q = p.getBoundingClientRect();
      const nl = cs.overflowX !== 'visible' ? Math.max(l, q.left) : l, nd = cs.overflowX !== 'visible' ? Math.min(d, q.right) : d;
      const nt = cs.overflowY !== 'visible' ? Math.max(t, q.top) : t, nb = cs.overflowY !== 'visible' ? Math.min(b, q.bottom) : b;
      if ((nl > l + 0.5 || nd < d - 0.5 || nt > t + 0.5 || nb < b - 0.5) && !quien) {
        quien = B3.firma(p);
        desplazable = (/(auto|scroll)/.test(cs.overflowX) && p.scrollWidth > p.clientWidth + 1) || (/(auto|scroll)/.test(cs.overflowY) && p.scrollHeight > p.clientHeight + 1);
      }
      l = nl; d = nd; t = nt; b = nb;
    }
    if (p === hasta) break;
    p = p.parentElement;
  }
  return {l, t, r: d, b, quien, desplazable};
};
"""

DETECTAR = COMUN_JS + r"""
return ((sel) => {
  B3.porSelector = !!sel;       // con --selector se mide lo pedido aunque a un ancho deje de ser fixed o sticky
  const cands = [];
  if (sel) { for (const e of document.querySelectorAll(sel)) if (B3.visible(e)) cands.push(e); }
  else {
    const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
    for (const e of document.body.querySelectorAll('*')) {
      const cs = getComputedStyle(e);
      if (cs.position !== 'fixed' && cs.position !== 'sticky') continue;
      if (!B3.visible(e)) continue;
      if (e.closest('.modal,dialog,[role=dialog],[role=alertdialog],.toast,table,.dropdown-menu,[role=menu],[role=tooltip],.tooltip,.popover')) continue;
      const r = e.getBoundingClientRect();
      const horiz = r.width >= W * 0.5 && r.height <= H * 0.4;
      const lat = r.height >= H * 0.5 && r.width <= W * 0.4;
      if (!horiz && !lat) continue;
      if (![...e.querySelectorAll('*')].some(B3.esControl)) continue;
      cands.push(e);
    }
  }
  const finales = cands.filter(e => !cands.some(o => o !== e && o.contains(e)));
  let siguiente = document.querySelectorAll('[data-barra-b3]').length;
  return finales.map((e) => {
    if (!e.hasAttribute('data-barra-b3')) e.setAttribute('data-barra-b3', String(siguiente++));
    const i = +e.getAttribute('data-barra-b3');
    const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
    const horiz = r.width >= r.height;
    const lado = horiz ? (r.top < H * 0.25 ? 'arriba' : (r.bottom > H * 0.75 ? 'abajo' : 'en medio')) : (r.left < W * 0.25 ? 'izquierda' : 'derecha');
    return {id: i, firma: B3.firma(e), posicion: cs.position, lado};
  });
})(arguments[0]);
"""

MEDIR = COMUN_JS + r"""
return (([id, selContenido]) => {
  const b = document.querySelector('[data-barra-b3="' + id + '"]');
  if (!b) return {ausente: true};
  window.scrollTo(0, 0);
  const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
  const cs = getComputedStyle(b);
  if (!B3.visible(b)) return {oculta: true, posicion: cs.position};
  // a este ancho ya no es una barra fija: no se mide (una lateral que pasa a static en móvil, por ejemplo)
  if (cs.position !== 'fixed' && cs.position !== 'sticky' && !B3.porSelector) return {oculta: true, no_fija: true, posicion: cs.position};
  const rb = b.getBoundingClientRect();
  const rad = ['borderTopLeftRadius', 'borderTopRightRadius', 'borderBottomRightRadius', 'borderBottomLeftRadius'].map(k => {
    const v = cs[k] || '0'; const n = parseFloat(v); return v.includes('%') ? Math.min(rb.width, rb.height) * n / 100 : (n || 0); });
  const hijos = [];
  for (const e of b.querySelectorAll('*')) {
    const tipo = B3.esControl(e) ? 'control' : (B3.esInsignia(e) ? 'insignia' : null);
    if (!tipo) continue;
    if (B3.dentroDeMenu(e, b)) continue;
    if (!B3.visible(e)) continue;
    // un control dentro de otro control cuenta una vez (el de fuera); una insignia dentro de un control, aparte
    if (tipo === 'control' && e.parentElement && e.parentElement.closest && (() => { for (let p = e.parentElement; p && p !== b; p = p.parentElement) if (B3.esControl(p)) return true; return false; })()) continue;
    const r = e.getBoundingClientRect();
    if (r.width <= 1 || r.height <= 1) continue;               // solo para lectores de pantalla
    hijos.push({e, tipo, r, ti: B3.tinta(e)});
  }
  const cuenta = {};
  const out = [];
  for (const h of hijos) {
    const e = h.e, t = h.ti, nombre = B3.nombre(e);
    cuenta[nombre] = (cuenta[nombre] || 0) + 1;
    const clave = cuenta[nombre] > 1 ? nombre + ' #' + cuenta[nombre] : nombre;
    const p = [];
    const enVentana = t.r > 0.5 && t.l < W - 0.5 && t.b > 0.5 && t.t < H - 0.5;
    const enteroVentana = t.l >= -0.5 && t.r <= W + 0.5 && t.t >= -0.5 && t.b <= H + 0.5;
    const enBarra = t.r > rb.left + 0.5 && t.l < rb.right - 0.5 && t.b > rb.top + 0.5 && t.t < rb.bottom - 0.5;
    const enteroBarra = t.l >= rb.left - 0.5 && t.r <= rb.right + 0.5 && t.t >= rb.top - 0.5 && t.b <= rb.bottom + 0.5;
    // 1) ¿se alcanza desplazando? Se decide ANTES de apuntar ningún problema de ventana, de caja o de recorte
    const rc = B3.recorte(e, b);
    const ancho0 = t.r - t.l, alto0 = t.b - t.t;
    const vl = Math.max(t.l, rc.l), vr = Math.min(t.r, rc.r), vt = Math.max(t.t, rc.t), vb = Math.min(t.b, rc.b);
    const recortadoDentro = !!rc.quien && (vr - vl < ancho0 - 1 || vb - vt < alto0 - 1);
    let desplazando = false;
    // una barra sticky más alta que la ventana se recorre desplazando la página
    if (!enteroVentana && cs.position === 'sticky' && t.l >= -0.5 && t.r <= W + 0.5 && document.documentElement.scrollHeight > H + 1) desplazando = true;
    if ((!enteroVentana || !enteroBarra || recortadoDentro) && !desplazando) {
      // un contenedor de la barra (o la barra misma) que se desplaza y está a la vista lo trae
      for (let q = e.parentElement; q; q = q.parentElement) {
        const c = getComputedStyle(q);
        const vy = /(auto|scroll)/.test(c.overflowY) && q.scrollHeight > q.clientHeight + 1;
        const vx = /(auto|scroll)/.test(c.overflowX) && q.scrollWidth > q.clientWidth + 1;
        if (vy || vx) { const rq = q.getBoundingClientRect();
          if (rq.bottom > 0 && rq.top < H && rq.right > 0 && rq.left < W) { desplazando = true; break; } }
        if (q === b) break;
      }
    }
    // 2) los problemas, solo si no se alcanza desplazando
    if (!desplazando) {
      if (!enVentana) p.push('fuera_ventana'); else if (!enteroVentana) p.push('cortado_ventana');
      if (!enBarra) p.push('fuera_barra'); else if (!enteroBarra) p.push('sobre_borde');
      if (enteroBarra) {
        // esquinas que el radio recorta: el punto de la tinta más cercano a la esquina, fuera del círculo
        const esq = [[rb.left + rad[0], rb.top + rad[0], rad[0], t.l, t.t, -1, -1], [rb.right - rad[1], rb.top + rad[1], rad[1], t.r, t.t, 1, -1],
                     [rb.right - rad[2], rb.bottom - rad[2], rad[2], t.r, t.b, 1, 1], [rb.left + rad[3], rb.bottom - rad[3], rad[3], t.l, t.b, -1, 1]];
        for (const [cx, cy, R, px, py, sx, sy] of esq) {
          if (R < 2) continue;
          if ((px - cx) * sx > 0 && (py - cy) * sy > 0 && Math.hypot(px - cx, py - cy) > R + 1) { p.push('borde_redondeado'); break; }
        }
      }
      if (recortadoDentro) p.push('recortado');
    }
    const ccx = (h.r.left + h.r.right) / 2, ccy = (h.r.top + h.r.bottom) / 2;
    const centroFuera = h.tipo === 'control' && !desplazando && !(ccx >= 0 && ccx < W && ccy >= 0 && ccy < H);
    let tapadoPor = null;
    if (h.tipo === 'control' && enVentana && !desplazando) {
      const cx = Math.min(Math.max((Math.max(vl, 0) + Math.min(vr, W)) / 2, 0), W - 1), cy = Math.min(Math.max((Math.max(vt, 0) + Math.min(vb, H)) / 2, 0), H - 1);
      if (vr > vl && vb > vt) {
        const hit = document.elementFromPoint(cx, cy);
        if (hit && !(hit === e || e.contains(hit))) {
          tapadoPor = hit.contains(e) ? 'un ::before/::after o el fondo de ' + B3.firma(hit) + (getComputedStyle(e).pointerEvents === 'none' ? ' (pointer-events: none)' : '') : B3.firma(hit);
          p.push('tapado');
        }
      }
    }
    out.push({clave, nombre, tipo: h.tipo, firma: B3.firma(e), caja: [Math.round(h.r.left), Math.round(h.r.top), Math.round(h.r.right), Math.round(h.r.bottom)],
              tinta: [Math.round(t.l), Math.round(t.t), Math.round(t.r), Math.round(t.b)], problemas: p, centro_fuera: centroFuera, se_alcanza_desplazando: desplazando, tapado_por: tapadoPor, recortado_por: rc.quien, _e: e});
  }
  // solapes entre hijos que no son uno ancestro del otro
  for (let i = 0; i < out.length; i++) for (let j = i + 1; j < out.length; j++) {
    const a = out[i], c = out[j];
    if (a._e.contains(c._e) || c._e.contains(a._e)) continue;
    const [al, at, ar, ab] = a.tinta, [cl, ct, cr, cb] = c.tinta;
    const sw = Math.min(ar, cr) - Math.max(al, cl), sh = Math.min(ab, cb) - Math.max(at, ct);
    if (sw > 1 && sh > 1) {
      if (!a.problemas.includes('solapado')) a.problemas.push('solapado');
      if (!c.problemas.includes('solapado')) c.problemas.push('solapado');
      (a.solapa_con = a.solapa_con || []).push(c.clave); (c.solapa_con = c.solapa_con || []).push(a.clave);
    }
  }
  out.forEach(o => delete o._e);
  // ¿tapa el contenido?
  let tapa = null;
  if (cs.position === 'fixed') {
    const lado = rb.width >= rb.height ? (rb.top < H * 0.25 ? 'arriba' : (rb.bottom > H * 0.75 ? 'abajo' : null)) : (rb.left < W * 0.25 ? 'izquierda' : 'derecha');
    let raiz = null, nota = null;
    try { raiz = document.querySelector(selContenido); } catch (err) { nota = 'selector de contenido no válido'; }
    if (!raiz) { raiz = document.body; nota = nota || ('sin ' + selContenido + ': se usa <body>'); }
    const fuera = (x) => x === b || b.contains(x) || x.contains(b) || ['fixed', 'absolute'].includes(getComputedStyle(x).position)
                         || ['SCRIPT', 'STYLE', 'TEMPLATE', 'NOSCRIPT', 'LINK', 'META'].includes(x.tagName);
    // «el primer elemento de main»: su primer hijo visible directo (si no hay, el primer descendiente visible)
    let directo = null;
    for (const x of raiz.children) { if (!fuera(x) && B3.visible(x)) { directo = x; break; } }
    let primero = null;
    if (!directo) for (const x of raiz.querySelectorAll('*')) { if (!fuera(x) && B3.visible(x)) { primero = x; break; } }
    let texto = null;
    const w = document.createTreeWalker(raiz, NodeFilter.SHOW_ELEMENT);
    for (let x = w.nextNode(); x; x = w.nextNode()) {
      if (fuera(x) || !B3.visible(x)) continue;
      const propio = [...x.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
      if (propio || ['IMG', 'SVG', 'INPUT', 'BUTTON', 'SELECT', 'TEXTAREA', 'CANVAS', 'VIDEO'].includes(x.tagName.toUpperCase())) { texto = x; break; }
    }
    const medida = (x) => {
      if (!x) return null;
      const q = x.getBoundingClientRect();
      let px = 0;
      if (lado === 'arriba' && q.left < rb.right && q.right > rb.left) px = Math.max(0, rb.bottom - q.top);
      else if (lado === 'abajo' && q.left < rb.right && q.right > rb.left) px = Math.max(0, q.bottom - rb.top) * (q.bottom > rb.top && q.top < H ? 1 : 0);
      else if (lado === 'izquierda' && q.top < rb.bottom && q.bottom > rb.top) px = Math.max(0, rb.right - q.left);
      else if (lado === 'derecha' && q.top < rb.bottom && q.bottom > rb.top) px = Math.max(0, q.right - rb.left);
      px = Math.min(px, lado === 'arriba' || lado === 'abajo' ? q.height : q.width);
      return {firma: B3.firma(x), texto: (x.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 40), arriba: Math.round(q.top), izquierda: Math.round(q.left), alto: Math.round(q.height), tapado_px: Math.round(px)};
    };
    tapa = {lado, raiz: raiz === document.body ? 'body' : B3.firma(raiz), nota, primer_elemento: medida(directo || primero), primer_texto: medida(texto)};
    if (texto && tapa.primer_texto && lado) {
      const q = texto.getBoundingClientRect();
      const px = Math.min(Math.max(q.left + Math.min(6, q.width / 2), 0), W - 1), py = Math.min(Math.max(q.top + Math.min(4, q.height / 2), 0), H - 1);
      const hit = document.elementFromPoint(px, py);
      tapa.primer_texto.oculto = !!hit && (hit === b || b.contains(hit));
    }
  }
  return {posicion: cs.position, caja: [Math.round(rb.left), Math.round(rb.top), Math.round(rb.right), Math.round(rb.bottom)],
          ancho_barra: Math.round(rb.width), alto_barra: Math.round(rb.height), radio: rad.map(x => Math.round(x)), ventana: [W, H],
          desborde_pagina: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          hijos: out, tapa};
})(arguments[0]);
"""

DISPARADORES = COMUN_JS + r"""
return (([raizSel, soloDentro]) => {
  const raiz = document.querySelector(raizSel);
  if (!raiz) return [];
  const sel = '[data-bs-toggle=dropdown],[data-toggle=dropdown],[data-bs-toggle=collapse],[data-toggle=collapse],[data-bs-toggle=offcanvas],' +
              '[aria-haspopup]:not([aria-haspopup=false]),[aria-controls][aria-expanded],details>summary,.dropdown-toggle,.navbar-toggler';
  const out = [];
  let k = document.querySelectorAll('[data-b3-disp]').length;
  for (const e of raiz.querySelectorAll(sel)) {
    if (!soloDentro && B3.dentroDeMenu(e, raiz)) continue;
    if (!B3.visible(e)) continue;
    const tipo = (e.getAttribute('data-bs-toggle') || e.getAttribute('data-toggle') || '').includes('collapse') || e.classList.contains('navbar-toggler') ? 'plegado' : 'desplegable';
    if (e.hasAttribute('data-b3-disp')) { out.push({k: e.getAttribute('data-b3-disp'), nombre: B3.nombre(e), tipo}); continue; }
    e.setAttribute('data-b3-disp', String(k));
    out.push({k: String(k), nombre: B3.nombre(e), tipo});
    k++;
  }
  return out;
})(arguments[0]);
"""

MENU = COMUN_JS + r"""
return ((k) => {
  const d = document.querySelector('[data-b3-disp="' + k + '"]');
  if (!d) return {abierto: false, motivo: 'el disparador ya no está'};
  const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
  const cand = [];
  const id = (d.getAttribute('aria-controls') || '').split(/\s+/)[0];
  if (id) cand.push(document.getElementById(id));
  const t = d.getAttribute('data-bs-target') || d.getAttribute('data-target') || ((d.getAttribute('href') || '').startsWith('#') && d.getAttribute('href').length > 1 ? d.getAttribute('href') : null);
  if (t) { try { cand.push(document.querySelector(t)); } catch (e) {} }
  if (d.tagName === 'SUMMARY') cand.push(d.parentElement);
  cand.push(d.nextElementSibling);
  if (d.parentElement) cand.push(d.parentElement.querySelector('.dropdown-menu,[role=menu],[role=listbox]'));
  cand.push(document.querySelector('.dropdown-menu.show,[role=menu]:not([hidden]),[role=listbox]:not([hidden]),.offcanvas.show'));
  const m = cand.find(x => x && x !== d && B3.visible(x) && !x.contains(d));
  if (!m) return {abierto: false, motivo: 'no aparece ningún menú visible'};
  m.setAttribute('data-b3-menu', k);
  const rm = m.getBoundingClientRect();
  const sale = {izquierda: Math.max(0, Math.round(-rm.left)), derecha: Math.max(0, Math.round(rm.right - W)),
                arriba: Math.max(0, Math.round(-rm.top)), abajo: Math.max(0, Math.round(rm.bottom - H))};
  const guardados = [];
  for (let p = m; p; p = p.parentElement) guardados.push([p, p.scrollTop, p.scrollLeft]);
  const wx = scrollX, wy = scrollY;
  const items = [...m.querySelectorAll('*')].filter(e => B3.esControl(e) && B3.visible(e) && !(e.parentElement && e.parentElement.closest('a,button') && e.parentElement.closest('a,button') !== e && m.contains(e.parentElement.closest('a,button'))));
  const res = [];
  for (const e of items) {
    const r0 = e.getBoundingClientRect();
    const dentro0 = r0.left >= -0.5 && r0.right <= W + 0.5 && r0.top >= -0.5 && r0.bottom <= H + 0.5;
    let r = r0;
    if (!dentro0) { e.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'}); r = e.getBoundingClientRect(); }
    const dentro = r.left >= -0.5 && r.right <= W + 0.5 && r.top >= -0.5 && r.bottom <= H + 0.5;
    let tapado = null;
    if (dentro) {
      const hit = document.elementFromPoint(Math.min(r.left + r.width / 2, W - 1), Math.min(r.top + r.height / 2, H - 1));
      if (hit && !(hit === e || e.contains(hit))) tapado = B3.firma(hit);
    }
    res.push({nombre: B3.nombre(e), a_la_vista: dentro0, alcanzable: dentro && !tapado, tapado_por: tapado});
    if (!dentro0) { for (const [p, st, sl] of guardados) { p.scrollTop = st; p.scrollLeft = sl; } window.scrollTo(wx, wy); }
  }
  let desplazable = false;
  for (let p = m; p && p !== document.body; p = p.parentElement) { const c = getComputedStyle(p); if (/(auto|scroll)/.test(c.overflowY) && p.scrollHeight > p.clientHeight + 1) { desplazable = true; break; } }
  return {abierto: true, firma: B3.firma(m), caja: [Math.round(rm.left), Math.round(rm.top), Math.round(rm.right), Math.round(rm.bottom)], sale,
          desplazable, opciones: res.length, fuera_de_vista: res.filter(x => !x.a_la_vista).map(x => x.nombre),
          inalcanzables: res.filter(x => !x.alcanzable).map(x => x.nombre + (x.tapado_por ? ' (tapada por ' + x.tapado_por + ')' : '')),
          tapadas: res.filter(x => x.tapado_por).length};
})(arguments[0]);
"""

SIGUE_ABIERTO = r"""(k) => { const m = document.querySelector('[data-b3-menu="' + k + '"]'); if (!m) return false;
  const r = m.getBoundingClientRect(); const ok = r.width > 0 && r.height > 0 && (!m.checkVisibility || m.checkVisibility({checkVisibilityCSS: true}));
  if (!ok) m.removeAttribute('data-b3-menu'); return ok; }"""

DIALOGO_ABIERTO = r"""() => { const d = [...document.querySelectorAll('.modal.show, dialog[open], [role=dialog], [role=alertdialog], [aria-modal=true]')]
  .find(x => { const r = x.getBoundingClientRect(); return r.width > 0 && r.height > 0 && (!x.checkVisibility || x.checkVisibility({checkVisibilityCSS: true})); });
  return d ? d.tagName.toLowerCase() + (d.id ? '#' + d.id : '') + (d.classList.length ? '.' + [...d.classList].slice(0, 2).join('.') : '') : null; }"""

CLIC_JS = r"""(k) => { const d = document.querySelector('[data-b3-disp="' + k + '"]'); if (d) d.click(); return !!d; }"""

CORTES_ALTO = r"""() => {
  const out = new Set();
  const leer = (reglas) => { for (const r of reglas) {
      const t = r.media ? r.media.mediaText : (r.conditionText || '');
      if (t) {
        for (const m of t.matchAll(/(min|max)-height\s*:\s*([\d.]+)(px|em|rem)/g)) { const v = +m[2] * (m[3] === 'px' ? 1 : 16); out.add(m[1] === 'min' ? Math.ceil(v) : Math.floor(v) + 1); }
        for (const m of t.matchAll(/(?<![-\w])height\s*(>=|<=|>|<)\s*([\d.]+)(px|em|rem)/g)) { const v = +m[2] * (m[3] === 'px' ? 1 : 16); out.add(m[1] === '>=' ? Math.ceil(v) : m[1] === '>' ? Math.floor(v) + 1 : m[1] === '<=' ? Math.floor(v) + 1 : Math.ceil(v)); }
      }
      try { if (r.cssRules) leer(r.cssRules); } catch (e) {}
      try { if (r.styleSheet) leer(r.styleSheet.cssRules); } catch (e) {}
  } };
  for (const h of document.styleSheets) { try { leer(h.cssRules); } catch (e) {} }
  return [...out].sort((a, b) => a - b);
}"""


# page.evaluate pasa un solo argumento: cada cuerpo se envuelve en una función que lo recibe como «__a»
def _envolver(cuerpo):
    return "(__a) => { " + cuerpo.replace("arguments[0]", "__a") + " }"


JS_DETECTAR, JS_MEDIR, JS_DISPARADORES, JS_MENU = (_envolver(x) for x in (DETECTAR, MEDIR, DISPARADORES, MENU))


# ── opciones ────────────────────────────────────────────────────────────────
def _leer_args(argv):
    args = list(argv)
    o = {}

    def opcion(nombre, defecto=None):
        if nombre in args:
            i = args.index(nombre)
            if i + 1 >= len(args):
                _salir(2, f"{nombre} necesita un valor")
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return defecto

    def bandera(nombre):
        if nombre in args:
            args.remove(nombre)
            return True
        return False

    o["anchos"] = opcion("--anchos")
    o["paso"] = int(opcion("--paso", "8"))
    o["desde"] = int(opcion("--desde", "320"))
    o["hasta"] = int(opcion("--hasta", "1440"))
    o["altos"] = opcion("--altos", "auto")
    o["temas"] = opcion("--temas")
    o["menus"] = opcion("--menus", "cortes")
    o["selector"] = opcion("--selector")
    o["contenido"] = opcion("--contenido")
    o["paralelo"] = max(1, int(opcion("--paralelo", "2")))
    o["tope"] = float(opcion("--tope", "1800"))
    o["tope_pagina"] = float(opcion("--tope-pagina", "420"))
    o["colgado"] = float(opcion("--colgado", "90"))
    o["recargar"] = bandera("--recargar")
    o["animaciones"] = bandera("--con-animaciones")
    bandera("--sin-animaciones")
    if o["menus"] not in ("cortes", "todos", "no"):
        _salir(2, "--menus: cortes, todos o no")
    return o, args


# ── medición de una página ──────────────────────────────────────────────────
class Pagina:
    def __init__(self, ctx_fab, adaptador, nombre, url, o, topes, sel_barra, sel_contenido):
        self.ctx_fab, self.ad, self.nombre, self.url, self.o, self.topes = ctx_fab, adaptador, nombre, url, o, topes
        self.sel_barra, self.sel_contenido = sel_barra, sel_contenido
        self.page = None
        self.ctx = None
        self.barras = []
        self.inicio = time.time()
        self.avisos = []

    def abrir(self, ancho, alto):
        self.topes.vivo(pagina=self.nombre, ancho=ancho, alto=alto, paso="carga")
        if self.ctx:
            try:
                self.ctx.close()
            except Exception:  # noqa: BLE001
                pass
        self.ctx = self.ctx_fab(ancho, alto)
        self.page = self.ctx.new_page()
        self.page.set_default_timeout(15000)
        self.page.route("**/*", _solo_lectura)
        cn.preparar(self.ad, self.page, self.nombre, self.url)
        try:
            self.page.goto(self.url, wait_until="networkidle", timeout=30000)
        except Exception as e:  # noqa: BLE001
            self.avisos.append(f"la carga no llegó a «networkidle» ({type(e).__name__}); se mide igual")
        self.page.wait_for_timeout(300)
        self.barras = self.page.evaluate(JS_DETECTAR, self.sel_barra)
        primera, self._abierta = not getattr(self, "_abierta", False), True
        if primera and not self.sel_barra and ancho > 600:
            # una barra que solo sale en móvil (de abajo, por ejemplo) no se ve a 1440: se busca también a 390
            self.page.set_viewport_size({"width": 390, "height": alto})
            self.page.wait_for_timeout(150)
            vistas = {b["id"] for b in self.barras}
            self.barras += [b for b in self.page.evaluate(JS_DETECTAR, None) if b["id"] not in vistas]
            self.page.set_viewport_size({"width": ancho, "height": alto})
            self.page.wait_for_timeout(150)
        self.topes.vivo()

    def tam(self, ancho, alto):
        if self.o["recargar"]:
            self.abrir(ancho, alto)
            return
        self.page.set_viewport_size({"width": ancho, "height": alto})
        self.page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        self.page.wait_for_timeout(40)

    def medir(self, ancho, alto, menus):
        self.topes.vivo(pagina=self.nombre, ancho=ancho, alto=alto)
        self.tam(ancho, alto)
        filas = []
        for b in self.barras:
            m = self.page.evaluate(JS_MEDIR, [b["id"], self.sel_contenido])
            m["barra"] = b["id"]
            if menus and not m.get("oculta") and not m.get("ausente"):
                m["menus"] = self.menus(b["id"])
                if self.page.evaluate(DIALOGO_ABIERTO):        # que nada abierto pase al ancho siguiente
                    vp = self.page.viewport_size
                    self.abrir(vp["width"], vp["height"])
            filas.append(m)
        self.topes.vivo()
        return filas

    def menus(self, id_barra):
        out = []
        disp = self.page.evaluate(JS_DISPARADORES, [f'[data-barra-b3="{id_barra}"]', False])
        for d in disp:
            out += self._un_menu(d, None)
        return out

    def _un_menu(self, d, padre):
        page = self.page
        self.topes.vivo()
        nombre = d["nombre"] if not padre else f"{padre} › {d['nombre']}"
        fila = {"disparador": nombre, "tipo": d.get("tipo")}
        try:
            page.locator(f'[data-b3-disp="{d["k"]}"]').click(timeout=1500)
            fila["con_raton"] = True
        except Exception as e:  # noqa: BLE001 — fuera de la ventana o tapado: se dice y se abre por JS
            fila["con_raton"] = False
            fila["motivo_raton"] = str(e).splitlines()[0][:120]
            page.evaluate(CLIC_JS, d["k"])
        page.wait_for_timeout(250)
        r = page.evaluate(JS_MENU, d["k"])
        fila.update(r)
        if not r.get("abierto"):
            dlg = page.evaluate(DIALOGO_ABIERTO)
            if dlg:
                fila["abre_dialogo"] = dlg
                fila["motivo"] = f"abre un diálogo ({dlg}), no un menú"
                page.keyboard.press("Escape")
                page.wait_for_timeout(200)
                if page.evaluate(DIALOGO_ABIERTO):
                    vp = page.viewport_size
                    self.abrir(vp["width"], vp["height"])
                return [fila]
        hijos = []
        if r.get("abierto") and d.get("tipo") == "plegado":
            dentro = page.evaluate(JS_DISPARADORES, [f'[data-b3-menu="{d["k"]}"]', True])
            for d2 in dentro:
                if d2["k"] != d["k"]:
                    hijos += self._un_menu(d2, nombre)
        self._cerrar(d["k"])
        return [fila] + hijos

    def _cerrar(self, k):
        page = self.page
        try:
            if not page.evaluate(SIGUE_ABIERTO, k):
                return
            page.keyboard.press("Escape")
            page.wait_for_timeout(150)
            if not page.evaluate(SIGUE_ABIERTO, k):
                return
            page.evaluate(CLIC_JS, k)
            page.wait_for_timeout(250)
            if not page.evaluate(SIGUE_ABIERTO, k):
                return
        except Exception:  # noqa: BLE001
            pass
        # no se cierra: se recarga para no medir lo siguiente con el menú abierto
        vp = page.viewport_size
        self.abrir(vp["width"], vp["height"])


def _solo_lectura(route):
    r = route.request
    if r.method not in ("GET", "HEAD") or "logout" in r.url or "logoff" in r.url or "salir" in r.url.rsplit("/", 2)[-2:]:
        return route.abort()
    return route.continue_()


def _firma_medida(filas):
    """Lo que tiene que coincidir entre dos anchos para no partir el hueco que hay entre ellos."""
    out = []
    for f in filas:
        if f.get("ausente") or f.get("oculta"):
            out.append((f.get("barra"), "no_fija" if f.get("no_fija") else "oculta"))
            continue
        t = f.get("tapa") or {}
        pe = (t.get("primer_elemento") or {}).get("tapado_px", 0)
        prob = [(h["clave"], p) for h in f["hijos"] for p in h["problemas"]]
        prob += [(h["clave"], "centro_fuera") for h in f["hijos"] if h.get("centro_fuera")]
        out.append((f["barra"], f["alto_barra"], bool(pe), tuple(sorted(prob))))
    return tuple(out)


def medir_pagina(nav_fab, adaptador, nombre, url, o, topes, cortes_cache):
    """Devuelve el bloque de resultados de una página."""
    sel_barra = o["selector"] or (getattr(adaptador, "SELECTORES", {}) or {}).get("barra")
    sel_contenido = o["contenido"] or (getattr(adaptador, "SELECTORES", {}) or {}).get("contenido") or "main, [role=main]"
    res = {"url": url, "mediciones": [], "avisos": [], "sin_medir": []}
    import anchos as _anchos
    temas = o["temas_lista"]
    for tema in temas:
        pag = Pagina(lambda w, h: nav_fab(tema, w, h), adaptador, nombre, url, o, topes, sel_barra, sel_contenido)
        try:
            pag.abrir(1440, 900)
        except Exception as e:  # noqa: BLE001
            res["error"] = f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"
            return res
        res.setdefault("barras", {})[tema] = pag.barras
        if not pag.barras:
            res["avisos"].append(f"{tema}: no hay ninguna barra fija con controles" + (f" que case con {sel_barra}" if sel_barra else ""))
            continue
        # anchos
        cortes, no_leidas = _anchos.cortes_de_pagina(pag.page)
        cortes_alto = pag.page.evaluate(CORTES_ALTO)
        res["cortes"] = cortes
        res["hojas_no_leidas"] = no_leidas
        anchos_corte = set()
        for c in cortes:
            a, b = c["lados"]
            anchos_corte.update(w for w in (a - 1, a, b, b + 1) if 240 <= w <= 3840)
        if o["anchos"]:
            base = sorted({int(x) for x in o["anchos"].split(",") if x.strip()})
            rejilla, anchos_menu = base, set(base)
        else:
            rejilla = sorted(set(range(o["desde"], o["hasta"] + 1, o["paso"]) if o["paso"] else []) | {o["hasta"]}
                             | anchos_corte | {390, 1280, 1440})
            anchos_menu = anchos_corte | {390, 1280, 1440}
        if o["altos"] == "auto":
            altos = [900, 600] + [h for c in cortes_alto for h in (c - 1, c) if 300 <= h <= 2000 and h not in (900, 600)]
        else:
            altos = [int(x) for x in o["altos"].split(",") if x.strip()]
        altos = list(dict.fromkeys(altos))
        res["altos"] = altos
        res["cortes_alto"] = cortes_alto
        cambios = set()
        for n_alto, alto in enumerate(altos):
            lista = rejilla if n_alto == 0 else sorted(anchos_menu | cambios)
            medidas = {}
            pendientes = list(lista)

            def una(w):
                if topes.global_agotado() or topes.pagina_agotada(pag.inicio):
                    return None
                mm = o["menus"] == "todos" or (o["menus"] == "cortes" and w in anchos_menu)
                filas = pag.medir(w, alto, mm)
                medidas[w] = filas
                for f in filas:
                    res["mediciones"].append({"tema": tema, "alto_ventana": alto, "ancho": w, **f})
                return filas

            cortada = False
            for w in pendientes:
                if una(w) is None:
                    cortada = True
                    res["sin_medir"].append({"tema": tema, "alto_ventana": alto, "anchos": [x for x in pendientes if x not in medidas]})
                    break
            # partir los huecos donde algo cambia (solo en la rejilla del primer alto)
            if not cortada and not o["anchos"]:
                cola = sorted(medidas)
                i = 0
                while i < len(cola) - 1:
                    a, b = cola[i], cola[i + 1]
                    if b - a > 1 and _firma_medida(medidas[a]) != _firma_medida(medidas[b]):
                        m = (a + b) // 2
                        if una(m) is None:
                            res["sin_medir"].append({"tema": tema, "alto_ventana": alto, "nota": "sin terminar de partir los huecos"})
                            break
                        cola.insert(i + 1, m)
                        continue
                    if _firma_medida(medidas[a]) != _firma_medida(medidas[b]):
                        cambios.update((a, b))
                    i += 1
            cn.avance(f"  {nombre} · {tema} · alto {alto}: {len(medidas)} anchos ({round(time.time() - pag.inicio)} s)")
        res["avisos"] += pag.avisos
        try:
            pag.ctx.close()
        except Exception:  # noqa: BLE001
            pass
    return res


# ── resumen ─────────────────────────────────────────────────────────────────
ETIQUETA = {"fuera_ventana": "fuera de la ventana", "cortado_ventana": "cortado por el borde de la ventana",
            "fuera_barra": "fuera de la caja de la barra (dentro de la ventana)", "sobre_borde": "montado sobre el borde de la barra",
            "borde_redondeado": "en la esquina redondeada de la barra", "recortado": "recortado por un contenedor",
            "tapado": "tapado por otro elemento", "solapado": "solapado con otro hijo"}
ORDEN = list(ETIQUETA)


def principal(problemas):
    """El problema que manda: lo que está fuera de la ventana ya no se cuenta además como «fuera de la barra»."""
    ps = set(problemas)
    if ps & {"fuera_ventana", "cortado_ventana"}:
        ps -= {"fuera_barra", "sobre_borde", "borde_redondeado", "tapado"}
    return [p for p in ORDEN if p in ps]


def resumir(res):
    """Por página, tema, alto y barra: tramos de cada problema de cada hijo, tapa y menús."""
    out = {}
    for nombre, d in res["paginas"].items():
        if d.get("error"):
            continue
        grupos = {}
        for m in d["mediciones"]:
            grupos.setdefault((m["tema"], m["alto_ventana"], m["barra"]), []).append(m)
        for (tema, alto, barra), ms in grupos.items():
            anchos = sorted({m["ancho"] for m in ms if not m.get("oculta") and not m.get("ausente")})
            porw = {m["ancho"]: m for m in ms}
            # los tramos se cuentan sobre TODOS los anchos medidos: un ancho donde la barra no se mide corta el tramo
            todos = sorted(porw)
            no_fija = [w for w in todos if porw[w].get("no_fija")]
            oculta = [w for w in todos if porw[w].get("oculta") and not porw[w].get("no_fija")]
            prob = {}
            controles_fuera = {}
            for m in ms:
                if m.get("oculta") or m.get("ausente"):
                    continue
                enteros = cortados = sin_centro = 0
                for h in m["hijos"]:
                    for p in principal(h["problemas"]):
                        prob.setdefault((p, h["clave"], h["tipo"]), set()).add(m["ancho"])
                    if h["tipo"] == "control":
                        enteros += "fuera_ventana" in h["problemas"]
                        cortados += "cortado_ventana" in h["problemas"]
                        sin_centro += bool(h.get("centro_fuera"))
                controles_fuera[m["ancho"]] = (enteros, cortados, sin_centro)
            filas = []
            for (p, clave, tipo), ws in sorted(prob.items(), key=lambda x: (ORDEN.index(x[0][0]), min(x[1]))):
                filas.append({"problema": p, "hijo": clave, "tipo": tipo, "tramos": cn.tramos(todos, ws), "anchos": len(ws)})
            tapa = {}
            for w in anchos:
                t = porw[w].get("tapa") or {}
                pe = (t.get("primer_elemento") or {})
                pt = (t.get("primer_texto") or {})
                if pe.get("tapado_px") or pt.get("tapado_px") or pt.get("oculto"):
                    tapa.setdefault((pe.get("tapado_px", 0), pe.get("firma"), bool(pt.get("oculto")), pt.get("texto")), {})[w] = pt.get("tapado_px", 0)
            tapa_tramos = []
            for (pe_px, pe_f, oculto, texto), ws in sorted(tapa.items(), key=lambda x: (-x[0][0], min(x[1]))):
                tapa_tramos.append({"primer_elemento_px": pe_px, "primer_elemento": pe_f, "primer_texto": texto, "primer_texto_oculto": oculto,
                                    "primer_texto_px": [min(ws.values()), max(ws.values())], "tramos": cn.tramos(todos, ws)})
            # menús: se agrupan los anchos con el mismo resultado; los px que sale pueden variar dentro del grupo
            anchos_menu = [w for w in anchos if porw[w].get("menus") is not None]
            grupos_m = {}
            for w in anchos_menu:
                for mm in porw[w]["menus"]:
                    # un menú que sale de la ventana pero se recorre entero desplazándolo no es un problema
                    malo = (not mm.get("abierto") and not mm.get("abre_dialogo")) or mm.get("inalcanzables") or not mm.get("con_raton", True)
                    if not malo:
                        continue
                    k = (mm.get("disparador"), mm.get("con_raton", True), bool(mm.get("abierto")), mm.get("motivo"),
                         tuple(mm.get("inalcanzables") or ()), bool(mm.get("desplazable")),
                         tuple(sorted(s for s, v in (mm.get("sale") or {}).items() if v)))
                    g = grupos_m.setdefault(k, {"anchos": [], "sale": {}, "opciones": mm.get("opciones")})
                    g["anchos"].append(w)
                    for s, v in (mm.get("sale") or {}).items():
                        if v:
                            g["sale"].setdefault(s, []).append(v)
            menus = []
            for (disp, raton, abierto, motivo, inal, despl, _), g in sorted(grupos_m.items(), key=lambda x: (str(x[0][0]), min(x[1]["anchos"]))):
                menus.append({"disparador": disp, "con_raton": raton, "abierto": abierto, "motivo": motivo,
                              "inalcanzables": list(inal), "desplazable": despl, "opciones": g["opciones"],
                              "sale": {s: [min(v), max(v)] for s, v in g["sale"].items()},
                              "tramos": cn.tramos(anchos_menu, g["anchos"])})
            altos_b = {}
            for w in anchos:
                altos_b.setdefault(porw[w]["alto_barra"], []).append(w)
            cajas = {}
            for w in anchos:
                c = porw[w]["caja"]
                if c[2] - c[0] >= c[3] - c[1]:          # los márgenes laterales solo dicen algo en una barra horizontal
                    cajas.setdefault((c[0], w - c[2]), []).append(w)
            out.setdefault(nombre, []).append({
                "tema": tema, "alto_ventana": alto, "barra": barra,
                "firma": next((b["firma"] for b in d.get("barras", {}).get(tema, []) if b["id"] == barra), "?"),
                "anchos_medidos": len(anchos), "desde": anchos[0] if anchos else None, "hasta": anchos[-1] if anchos else None,
                "alto_barra": [{"px": px, "tramos": cn.tramos(todos, ws)} for px, ws in sorted(altos_b.items())],
                "margenes": [{"izquierda": a, "derecha": b, "tramos": cn.tramos(todos, ws)} for (a, b), ws in sorted(cajas.items())],
                "max_controles_fuera": max((a for a, _, _ in controles_fuera.values()), default=0),
                "max_controles_cortados": max((c for _, c, _ in controles_fuera.values()), default=0),
                "controles_fuera_por_ancho": {w: {"enteros_fuera": a, "cortados": c, "sin_centro": z}
                                              for w, (a, c, z) in controles_fuera.items() if a or c or z},
                "problemas": filas, "tapa": tapa_tramos, "menus": menus,
                "no_fija": cn.tramos(todos, no_fija), "oculta": cn.tramos(todos, oculta)})
    return out


def texto_resumen(res, resumen):
    L = [f"# Barras fijas · {res['fecha']}", "", f"Origen servido: {res.get('origen')}",
         f"Opciones: {json.dumps(res['opciones'], ensure_ascii=False)}", ""]
    n_prob = 0
    for nombre, bloques in resumen.items():
        L.append(f"## {nombre}")
        for b in bloques:
            L.append(f"### {b['tema']} · ventana de {b['alto_ventana']} px de alto · barra {b['firma']}")
            L.append(f"- {b['anchos_medidos']} anchos medidos, de {b['desde']} a {b['hasta']} px.")
            if b.get("no_fija"):
                L.append(f"- No se mide en {cn.texto_tramos(b['no_fija'])} px: ahí no es fixed ni sticky (deja de ser barra).")
            if b.get("oculta"):
                L.append(f"- No se ve en {cn.texto_tramos(b['oculta'])} px.")
            if len(b["alto_barra"]) > 6:
                pxs = [x["px"] for x in b["alto_barra"]]
                L.append(f"- Alto de la barra: variable, de {min(pxs)} a {max(pxs)} px ({len(pxs)} valores; detalle en el JSON).")
            else:
                L.append("- Alto de la barra: " + "; ".join(f"{x['px']} px en {cn.texto_tramos(x['tramos'])}" for x in b["alto_barra"]))
            if len(b["margenes"]) > 6:
                iz = [x["izquierda"] for x in b["margenes"]]
                de = [x["derecha"] for x in b["margenes"]]
                L.append(f"- Márgenes de la barra con la ventana: variables (izquierda {min(iz)}–{max(iz)} px, derecha {min(de)}–{max(de)} px).")
            elif any(x["izquierda"] or x["derecha"] for x in b["margenes"]):
                L.append("- Márgenes de la barra con la ventana (izquierda/derecha): " + "; ".join(
                    f"{x['izquierda']}/{x['derecha']} px en {cn.texto_tramos(x['tramos'])}" for x in b["margenes"]))
            if b["max_controles_fuera"] or b["max_controles_cortados"]:
                cpa = b["controles_fuera_por_ancho"]
                peor = max(cpa.items(), key=lambda x: (x[1]["enteros_fuera"], x[1]["cortados"]))
                med = _medidos(res, nombre, b)
                L.append(f"- **Controles fuera de la ventana:** como mucho {b['max_controles_fuera']} enteros fuera "
                         f"(a {peor[0]} px: {peor[1]['enteros_fuera']} enteros fuera y {peor[1]['cortados']} cortados por el borde). "
                         f"Anchos con alguno entero fuera: {cn.texto_tramos(cn.tramos(med, [w for w, v in cpa.items() if v['enteros_fuera']]))}; "
                         f"con alguno fuera o cortado: {cn.texto_tramos(cn.tramos(med, cpa))}; con alguno que no se puede pulsar en "
                         f"su centro (el centro de su caja cae fuera de la ventana): "
                         f"{cn.texto_tramos(cn.tramos(med, [w for w, v in cpa.items() if v['sin_centro']]))}.")
            if b["problemas"]:
                n_prob += len(b["problemas"])
                L.append("- Hijos con problemas:")
                for f in b["problemas"]:
                    L.append(f"  - {ETIQUETA[f['problema']]}: «{f['hijo']}» ({f['tipo']}) en {cn.texto_tramos(f['tramos'])}")
            else:
                L.append("- Ningún hijo fuera, cortado, tapado ni solapado en los anchos medidos.")
            for t in b["tapa"]:
                n_prob += 1
                a_, b_ = t["primer_texto_px"]
                txt = (f"el primer texto («{t['primer_texto']}») queda tapado {a_ if a_ == b_ else f'{a_}–{b_}'} px" +
                       (" y oculto" if t["primer_texto_oculto"] else "")) if b_ or t["primer_texto_oculto"] else "el primer texto queda a la vista"
                L.append(f"- **Tapa el contenido:** {t['primer_elemento_px']} px del primer elemento ({t['primer_elemento']}); {txt}; "
                         f"en {cn.texto_tramos(t['tramos'])}.")
            for mm in b["menus"]:
                n_prob += 1
                partes = []
                if not mm.get("con_raton", True):
                    partes.append("el disparador no se puede pulsar con el ratón")
                if not mm.get("abierto"):
                    partes.append(f"no se abre ({mm.get('motivo')})")
                sale = mm.get("sale") or {}
                if sale:
                    partes.append("el menú sale de la ventana " + ", ".join(
                        f"{a if a == b else f'{a}–{b}'} px por {k}" for k, (a, b) in sale.items()))
                if mm.get("inalcanzables"):
                    partes.append(f"{len(mm['inalcanzables'])} de {mm.get('opciones')} opciones no se alcanzan"
                                  + (" (el menú no se desplaza)" if not mm.get("desplazable") else "") + ": " + ", ".join(mm["inalcanzables"][:6])
                                  + ("…" if len(mm["inalcanzables"]) > 6 else ""))
                L.append(f"- **Menú «{mm['disparador']}»** en {cn.texto_tramos(mm['tramos'])} px (de los anchos donde se abren "
                         f"los menús): " + "; ".join(partes))
        L.append("")
    if res.get("sin_medir"):
        L.append("## SIN MEDIR (no cuenta como bien)")
        for s in res["sin_medir"]:
            L.append(f"- {json.dumps(s, ensure_ascii=False)}")
    for a in res.get("avisos", []):
        L.append(f"- aviso: {a}")
    return "\n".join(L) + "\n", n_prob


def _medidos(res, nombre, b):
    return sorted({m["ancho"] for m in res["paginas"][nombre]["mediciones"]
                   if m["tema"] == b["tema"] and m["alto_ventana"] == b["alto_ventana"] and m["barra"] == b["barra"]})


def _tramos_de_un_lado(mediciones, grupo, clave, problema):
    """Tramos exactos (con los anchos partidos de esa toma) donde un hijo tiene un problema, en una sola medición."""
    ms = [m for m in mediciones if (m["tema"], m["alto_ventana"], m["barra"]) == grupo]
    todos = sorted({m["ancho"] for m in ms})
    ws = [m["ancho"] for m in ms if not m.get("oculta") and not m.get("ausente")
          and any(h["clave"] == clave and problema in principal(h["problemas"]) for h in m["hijos"])]
    return cn.texto_tramos(cn.tramos(todos, ws)) if ws else "ningún ancho"


# ── comparar ────────────────────────────────────────────────────────────────
def comparar(ra, rd, ruta_md):
    L = [f"# Barras fijas: antes ({ra['fecha']}) frente a después ({rd['fecha']})", "",
         f"- antes: {ra.get('origen')}", f"- después: {rd.get('origen')}", ""]
    hay = False
    sin_pareja = []
    for nombre in sorted(set(ra["paginas"]) | set(rd["paginas"])):
        a, d = ra["paginas"].get(nombre), rd["paginas"].get(nombre)
        if not a or not d or a.get("error") or d.get("error"):
            sin_a, sin_d = not a or a.get("error"), not d or d.get("error")
            donde = "sin medir en las dos" if sin_a and sin_d else "medida solo en " + ("el después" if sin_a else "el antes")
            L.append(f"## {nombre}: {donde}")
            sin_pareja.append(f"{nombre} ({donde})")
            continue
        ia = {(m["tema"], m["alto_ventana"], m["barra"], m["ancho"]): m for m in a["mediciones"]}
        idd = {(m["tema"], m["alto_ventana"], m["barra"], m["ancho"]): m for m in d["mediciones"]}
        comunes = sorted(set(ia) & set(idd))
        grupos = {}
        for k in comunes:
            grupos.setdefault(k[:3], []).append(k[3])
        bloque = []
        for (tema, alto, barra), ws in sorted(grupos.items()):
            ws = sorted(ws)
            cambio_caja, nuevos, idos, tapa = {}, {}, {}, {}
            for w in ws:
                ma, md = ia[(tema, alto, barra, w)], idd[(tema, alto, barra, w)]
                if ma.get("oculta") or md.get("oculta") or ma.get("ausente") or md.get("ausente"):
                    if bool(ma.get("oculta") or ma.get("ausente")) != bool(md.get("oculta") or md.get("ausente")):
                        cambio_caja.setdefault(("visibilidad", "se ve en el antes" if md.get("oculta") or md.get("ausente") else "se ve en el después"), []).append(w)
                    continue
                dw, dh = md["ancho_barra"] - ma["ancho_barra"], md["alto_barra"] - ma["alto_barra"]
                dl, dr = md["caja"][0] - ma["caja"][0], md["caja"][2] - ma["caja"][2]
                if dw:
                    cambio_caja.setdefault(("ancho", dw), []).append(w)
                if dh:
                    cambio_caja.setdefault(("alto", dh), []).append(w)
                if dl or dr:
                    cambio_caja.setdefault(("bordes", (dl, dr)), []).append(w)
                pa = {(h["clave"], p) for h in ma["hijos"] for p in principal(h["problemas"])}
                pd = {(h["clave"], p) for h in md["hijos"] for p in principal(h["problemas"])}
                for x in pd - pa:
                    nuevos.setdefault(x, []).append(w)
                for x in pa - pd:
                    idos.setdefault(x, []).append(w)
                ta = ((ma.get("tapa") or {}).get("primer_elemento") or {}).get("tapado_px", 0)
                td = ((md.get("tapa") or {}).get("primer_elemento") or {}).get("tapado_px", 0)
                if ta != td:
                    tapa.setdefault((ta, td), []).append(w)
            if not (cambio_caja or nuevos or idos or tapa):
                bloque.append(f"- {tema} · alto {alto} · barra {barra}: sin cambios en {len(ws)} anchos comunes")
                continue
            hay = True
            bloque.append(f"- {tema} · alto {alto} · barra {barra} ({len(ws)} anchos comunes):")
            for (tipo, v), wl in sorted(cambio_caja.items(), key=lambda x: str(x)):
                if tipo == "ancho":
                    txt = f"la barra {'pierde' if v < 0 else 'gana'} {abs(v)} px de ancho"
                elif tipo == "alto":
                    txt = f"la barra {'pierde' if v < 0 else 'gana'} {abs(v)} px de alto"
                elif tipo == "bordes":
                    txt = f"borde izquierdo {v[0]:+d} px, borde derecho {v[1]:+d} px"
                else:
                    txt = v
                bloque.append(f"  - {txt} en los anchos comunes {cn.texto_tramos(cn.tramos(ws, wl))}")
            for (clave, p), wl in sorted(nuevos.items(), key=lambda x: min(x[1])):
                bloque.append(f"  - **NUEVO** «{clave}» {ETIQUETA[p]}: en los anchos comunes {cn.texto_tramos(cn.tramos(ws, wl))}; "
                              f"al píxel, después en {_tramos_de_un_lado(d['mediciones'], (tema, alto, barra), clave, p)}, "
                              f"antes en {_tramos_de_un_lado(a['mediciones'], (tema, alto, barra), clave, p)}")
            for (clave, p), wl in sorted(idos.items(), key=lambda x: min(x[1])):
                bloque.append(f"  - desaparece: «{clave}» {ETIQUETA[p]}: en los anchos comunes {cn.texto_tramos(cn.tramos(ws, wl))}; "
                              f"al píxel, antes en {_tramos_de_un_lado(a['mediciones'], (tema, alto, barra), clave, p)}, "
                              f"después en {_tramos_de_un_lado(d['mediciones'], (tema, alto, barra), clave, p)}")
            for (ta, td), wl in sorted(tapa.items()):
                bloque.append(f"  - tapa del primer elemento: {ta} → {td} px en los anchos comunes {cn.texto_tramos(cn.tramos(ws, wl))}")
        solo = (set(ia) ^ set(idd))
        if solo:
            bloque.append(f"- {len(solo)} medidas solo en uno de los dos (anchos partidos distintos): no se comparan")
        L.append(f"## {nombre}")
        L.append("Los tramos «en los anchos comunes» solo cuentan los anchos medidos en las dos tomas (los partidos de cada "
                 "toma difieren); los bordes exactos de cada problema van detrás, «al píxel», con los anchos de cada toma.")
        L += bloque
        L.append("")
    texto = "\n".join(L) + "\n"
    if ruta_md:
        Path(ruta_md).write_text(texto, encoding="utf-8")
    print(texto)
    return (1 if hay else 0), sin_pareja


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


# ── principal ───────────────────────────────────────────────────────────────
def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--resumir":
        # rehace el resumen y el .md desde las medidas guardadas, sin volver a medir
        ruta = Path(argv[1])
        res = json.loads(ruta.read_text(encoding="utf-8"))
        res["resumen"] = resumir(res)
        ruta.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        md, n_prob = texto_resumen(res, res["resumen"])
        ruta.with_suffix(".md").write_text(md, encoding="utf-8")
        print(md)
        return 3 if res.get("sin_medir") else (1 if n_prob else 0)
    if argv[0] == "--comparar":
        if len(argv) < 3:
            _salir(2, "Uso: barra.py --comparar antes.json despues.json [--salida comparacion.md]")
        ruta_md = argv[argv.index("--salida") + 1] if "--salida" in argv else None
        ra = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        rd = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        codigo, sin_pareja = comparar(ra, rd, ruta_md)
        if ra.get("sin_medir") or rd.get("sin_medir"):
            cn.aviso("Código de salida 3: alguna de las dos mediciones tiene bloques «sin medir»; lo de ahí no se compara")
            return 3
        if sin_pareja:
            # una página medida en un solo lado no se compara: no es «sin cambios»
            cn.aviso(f"Código de salida 3: {len(sin_pareja)} páginas sin pareja, no se comparan: " + ", ".join(sin_pareja))
            return 3
        return codigo
    o, args = _leer_args(argv)
    salida = Path(args.pop(0))
    if not args:
        _salir(2, "Falta --adaptador adaptador.py [patrón …] o --urls URL …")
    adaptador = None
    if args[0] == "--adaptador":
        adaptador = cn.cargar_adaptador(args[1])
        paginas = adaptador.paginas(args[2:])
    elif args[0] == "--urls":
        paginas = [(u.rstrip("/").rsplit("/", 1)[-1] or "inicio", u) for u in args[1:]]
    else:
        _salir(2, __doc__)
    if not paginas:
        _salir(2, "Ninguna página casa con los patrones.")
    temas = cn.temas_del(adaptador)
    o["temas_lista"] = [t for t in (o["temas"].split(",") if o["temas"] else temas[:1]) if t in ("claro", "oscuro")]
    idioma = getattr(adaptador, "IDIOMA", "es-ES") if adaptador else "es-ES"
    origen = cn.origen_servido(adaptador)
    if origen:
        cn.avance(f"origen servido: {origen}")
    res = {"herramienta": "barra.py", "fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "origen": str(origen) if origen else None,
           "opciones": {k: v for k, v in o.items() if k != "temas_lista"} | {"temas": o["temas_lista"]},
           "lista_paginas": [n for n, _ in paginas], "paginas": {}, "sin_medir": [], "avisos": []}

    def escribir(cortado=False):
        if cortado:
            res["cortado_por_vigilante"] = True
            hechas = set(res["paginas"])
            for x in topes.en_curso():
                res["sin_medir"].append({**x, "motivo": "vigilante: esta llamada al navegador no volvió"})
            enc = {x.get("pagina") for x in topes.en_curso()}
            res["sin_medir"] += [{"pagina": n, "motivo": "vigilante: sin empezar o a medias cuando se cortó"}
                                 for n, _ in paginas if n not in hechas and n not in enc]
        salida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    def al_cortar():
        escribir(cortado=True)
        if adaptador and hasattr(adaptador, "parar"):
            try:
                adaptador.parar()
            except Exception:  # noqa: BLE001
                pass

    topes = cn.Topes(o["tope"], o["tope_pagina"], o["colgado"], al_cortar)
    from playwright.sync_api import sync_playwright
    if adaptador and hasattr(adaptador, "arrancar"):
        _arrancar(adaptador)
    topes.armar()
    t0 = time.time()
    try:
        partes = [p for p in (paginas[i::o["paralelo"]] for i in range(o["paralelo"])) if p]

        def lote(parte):
            out = {}
            with sync_playwright() as pw:
                nav = pw.chromium.launch()

                def fab(tema, w, h):
                    ctx = nav.new_context(color_scheme=cn.ESQUEMA[tema], viewport={"width": w, "height": h}, locale=idioma,
                                          reduced_motion="reduce")
                    if not o["animaciones"]:
                        ctx.add_init_script(SIN_ANIMACIONES)
                    return ctx

                for nombre, url in parte:
                    if topes.global_agotado():
                        out[nombre] = {"url": url, "mediciones": [], "avisos": [], "sin_medir": [{"motivo": "tope global"}]}
                        continue
                    cn.avance(f"{nombre}: midiendo…")
                    try:
                        out[nombre] = medir_pagina(fab, adaptador, nombre, url, o, topes, None)
                    except Exception as e:  # noqa: BLE001 — una página que falla no para la tanda
                        out[nombre] = {"url": url, "mediciones": [], "avisos": [], "sin_medir": [],
                                       "error": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"}
                        cn.aviso(f"FALLO {nombre}: {out[nombre]['error']}")
                    res["paginas"][nombre] = out[nombre]
                nav.close()
            return out

        with ThreadPoolExecutor(len(partes)) as ex:
            for out in ex.map(lote, partes):
                res["paginas"].update(out)
    finally:
        topes.terminar()
        if adaptador and hasattr(adaptador, "parar"):
            adaptador.parar()
    for n, d in res["paginas"].items():
        for s in d.get("sin_medir", []):
            res["sin_medir"].append({"pagina": n, **s})
        for a in d.get("avisos", []):
            res["avisos"].append(f"{n}: {a}")
        if d.get("error"):
            res["sin_medir"].append({"pagina": n, "motivo": d["error"]})
    res["resumen"] = resumir(res)
    res["segundos"] = round(time.time() - t0)
    escribir()
    md, n_prob = texto_resumen(res, res["resumen"])
    salida.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    cn.avance(f"en {salida} y {salida.with_suffix('.md')} · {res['segundos']} s")
    if res["sin_medir"]:
        cn.aviso(f"SIN MEDIR: {len(res['sin_medir'])} bloques (ver «sin_medir»); no cuentan como bien")
        return 3
    return 1 if n_prob else 0


if __name__ == "__main__":
    sys.excepthook = _error_inesperado
    sys.exit(main(sys.argv[1:]))
