"""Abrir las piezas que no se ven al cargar (modales, menús, avisos) y enfocar controles, para capturarlos.
Módulo de capturar.py (no se lanza solo). El capturar.py de la estilista lo importa desde aquí
(../../revisor-ux/herramientas/piezas.py): las dos skills se instalan juntas.

- abrir: Bootstrap 5 (window.bootstrap), Bootstrap 4 (jQuery), el disparador [data-bs-toggle] o, si no hay nada de
  eso (Bootstrap empaquetado como módulo y abierto desde Alpine o Vue, como en una aplicación Flask con Alpine y Bootstrap), «a mano»: la clase .show, el
  display y **el velo** (.modal-backdrop.fade.show, que pinta la hoja del proyecto; si la hoja no lo pinta, un velo
  negro al 50 %). Así el pantallazo enseña el modal como lo ve el usuario, con lo de detrás oscurecido.
- enfocar: pulsa Tab N veces (en la página o dentro de la pieza abierta) y recorta cada control enfocado con su
  anillo; o enfoca los que casan con un selector después de una pulsación de teclado (así aplica :focus-visible).
"""
import json

LISTAR = r"""([tipos, maximo]) => {
  const fuera = [], vis = (e) => e.checkVisibility ? e.checkVisibility({checkVisibilityCSS: true}) : !!e.offsetParent;
  const id = (e, i) => (e.id || e.getAttribute('aria-label') || (e.textContent || '').trim().slice(0, 24) || String(i))
                        .normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\w-]+/g, '_').replace(/^_|_$/g, '').slice(0, 40) || String(i);
  const poner = (e, tipo, nombre, extra) => { const c = tipo + '-' + fuera.length; e.setAttribute('data-cap-sup', c);
    fuera.push(Object.assign({clave: c, tipo, nombre}, extra || {})); };
  if (tipos.includes('modales')) {
    const disparadores = {};
    for (const t of document.querySelectorAll('[data-bs-toggle="modal"],[data-toggle="modal"]')) {
      const sel = t.getAttribute('data-bs-target') || t.getAttribute('data-target') || t.getAttribute('href');
      if (sel && sel.startsWith('#') && !disparadores[sel] && vis(t)) disparadores[sel] = t;
    }
    let n = 0;
    for (const m of document.querySelectorAll('.modal, dialog')) {
      if (n >= maximo) break;
      if (m.classList.contains('show') || m.open) continue;          // ya abierto al cargar: sale en la captura normal
      const t = m.id ? disparadores['#' + m.id] : null;
      if (t) t.setAttribute('data-cap-disparador', 'modal-' + fuera.length);
      poner(m, 'modal', id(m, n++), {disparador: !!t, dialogo: m.tagName === 'DIALOG'});
    }
  }
  if (tipos.includes('menus')) {
    let n = 0;
    for (const t of document.querySelectorAll('[data-bs-toggle="dropdown"],[data-toggle="dropdown"]')) {
      if (n >= maximo) break;
      if (!vis(t)) continue;
      poner(t, 'menu', id(t, n++));
    }
    for (const p of document.querySelectorAll('[popover]')) { if (n >= maximo) break; poner(p, 'menu', id(p, n++), {nativo: true}); }
  }
  if (tipos.includes('avisos')) {
    let n = 0;
    for (const t of document.querySelectorAll('.toast')) {
      if (n >= maximo) break;
      if (t.classList.contains('show')) continue;
      poner(t, 'aviso', id(t, n++));
    }
    for (const t of document.querySelectorAll('[data-bs-toggle="popover"],[data-toggle="popover"]')) {
      if (n >= maximo) break;
      if (!vis(t)) continue;
      poner(t, 'aviso', id(t, n++), {popover: true});
    }
  }
  return fuera;
}"""

ABRIR = r"""(s) => {
  const e = document.querySelector('[data-cap-sup="' + s.clave + '"]'); if (!e) return 'no está';
  const B = window.bootstrap, J = window.jQuery;
  if (s.tipo === 'modal') {
    if (s.dialogo) { e.showModal ? e.showModal() : e.setAttribute('open', ''); return 'ok'; }
    const t = document.querySelector('[data-cap-disparador="' + s.clave + '"]');
    if (B && B.Modal) { B.Modal.getOrCreateInstance(e).show(t || undefined); return 'ok'; }
    if (J && J.fn && J.fn.modal) { J(e).modal('show'); return 'ok'; }
    if (t) { t.click(); return 'ok (clic)'; }
    // a mano, como lo hace Bootstrap: el modal, la clase del <body> y el velo
    let velo = document.createElement('div');
    velo.className = 'modal-backdrop fade show'; velo.setAttribute('data-cap-velo', s.clave);
    document.body.appendChild(velo);
    const cv = getComputedStyle(velo);
    if (cv.position !== 'fixed' || cv.backgroundColor === 'rgba(0, 0, 0, 0)') {
      velo.style.cssText = 'position:fixed;inset:0;background:#000;opacity:.5;z-index:1050';
      velo.setAttribute('data-cap-velo-propio', '1');
    }
    document.body.classList.add('modal-open');
    e.style.display = 'block'; e.classList.add('show'); e.setAttribute('aria-modal', 'true'); e.setAttribute('role', e.getAttribute('role') || 'dialog');
    e.removeAttribute('aria-hidden');
    try { e.focus({preventScroll: true}); } catch (x) {}          // Bootstrap enfoca el modal al mostrarlo
    return velo.hasAttribute('data-cap-velo-propio') ? 'ok (a mano, velo propio: la hoja no pinta .modal-backdrop)' : 'ok (a mano, con el velo de la hoja)';
  }
  if (s.tipo === 'menu') {
    e.scrollIntoView({block: 'center', behavior: 'instant'});
    if (s.nativo) { e.showPopover(); return 'ok'; }
    if (B && B.Dropdown) { B.Dropdown.getOrCreateInstance(e).show(); return 'ok'; }
    if (J && J.fn && J.fn.dropdown) { J(e).dropdown('toggle'); return 'ok'; }
    e.click(); return 'ok (clic)';
  }
  if (s.tipo === 'aviso') {
    if (s.popover) {
      e.scrollIntoView({block: 'center', behavior: 'instant'});
      if (B && B.Popover) { B.Popover.getOrCreateInstance(e).show(); return 'ok'; }
      if (J && J.fn && J.fn.popover) { J(e).popover('show'); return 'ok'; }
      e.click(); return 'ok (clic)';
    }
    if (B && B.Toast) { B.Toast.getOrCreateInstance(e, {autohide: false}).show(); return 'ok'; }
    if (J && J.fn && J.fn.toast) { J(e).toast({autohide: false}).toast('show'); return 'ok'; }
    e.classList.add('show'); return 'ok (a mano)';
  }
  return 'tipo desconocido';
}"""

CERRAR = r"""(s) => {
  const e = document.querySelector('[data-cap-sup="' + s.clave + '"]'); if (!e) return;
  const B = window.bootstrap, J = window.jQuery;
  try {
    const velo = document.querySelector('[data-cap-velo="' + s.clave + '"]');
    if (velo) {   // lo abrimos a mano: se cierra a mano
      velo.remove(); document.body.classList.remove('modal-open');
      e.classList.remove('show'); e.style.display = 'none'; e.removeAttribute('aria-modal');
      return;
    }
    if (s.tipo === 'modal') {
      if (s.dialogo) { e.close ? e.close() : e.removeAttribute('open'); }
      else if (B && B.Modal) B.Modal.getOrCreateInstance(e).hide();
      else if (J && J.fn && J.fn.modal) J(e).modal('hide');
      else { e.classList.remove('show'); e.style.display = 'none'; }
    } else if (s.tipo === 'menu') {
      if (s.nativo) e.hidePopover();
      else if (B && B.Dropdown) B.Dropdown.getOrCreateInstance(e).hide();
      else document.body.click();
    } else if (s.popover) {
      if (B && B.Popover) B.Popover.getOrCreateInstance(e).hide(); else if (J && J.fn && J.fn.popover) J(e).popover('hide');
    } else {
      if (B && B.Toast) B.Toast.getOrCreateInstance(e).hide(); else e.classList.remove('show');
    }
  } catch (err) {}
}"""

#: la caja de la pieza abierta (el contenido del modal, el menú, el aviso), para recortarla sola
CAJA = r"""(s) => {
  const e = document.querySelector('[data-cap-sup="' + s.clave + '"]'); if (!e) return null;
  let p = e;
  if (s.tipo === 'modal') p = s.dialogo ? e : (e.querySelector('.modal-content') || e);
  else if (s.tipo === 'menu') p = s.nativo ? e : (e.parentElement && e.parentElement.querySelector('.dropdown-menu.show'))
                                              || document.querySelector('.dropdown-menu.show') || e;
  else if (s.popover) p = document.querySelector('.popover') || e;
  const r = p.getBoundingClientRect();
  const x = Math.max(0, r.left), y = Math.max(0, r.top);
  const w = Math.min(innerWidth, r.right) - x, h = Math.min(innerHeight, r.bottom) - y;
  return w >= 4 && h >= 4 ? {x, y, width: w, height: h} : null;
}"""

#: ¿hay velo a la vista? (el de Bootstrap, el puesto a mano o el ::backdrop de un <dialog>)
VELO = r"""(s) => {
  const v = document.querySelector('.modal-backdrop.show, [data-cap-velo]');
  if (v) { const c = getComputedStyle(v); return {velo: true, como: v.hasAttribute('data-cap-velo') ? (v.hasAttribute('data-cap-velo-propio') ? 'a mano, propio' : 'a mano, hoja del proyecto') : 'del proyecto', opacidad: c.opacity, fondo: c.backgroundColor}; }
  const d = document.querySelector('dialog[open]');
  if (d) { try { const b = getComputedStyle(d, '::backdrop'); return {velo: true, como: '::backdrop del <dialog>', fondo: b.backgroundColor}; } catch (e) {} }
  return {velo: false};
}"""

ABIERTO = r"""() => !!document.querySelector('.modal.show, .modal-backdrop, [data-cap-velo], dialog[open], .dropdown-menu.show, .toast.show[data-cap-sup], .popover, :popover-open')"""

#: el control enfocado: dónde está, qué anillo tiene y si :focus-visible lo marca
FOCO = r"""(dentro) => {
  const e = document.activeElement;
  if (!e || e === document.body || e === document.documentElement) return null;
  if (dentro) { const d = document.querySelector('[data-cap-sup="' + dentro + '"]'); if (d && !d.contains(e)) return {fuera_de_la_pieza: true}; }
  const r = e.getBoundingClientRect(), c = getComputedStyle(e);
  let fv = false; try { fv = e.matches(':focus-visible'); } catch (x) {}
  const nombre = (e.getAttribute('aria-label') || e.innerText || e.value || e.getAttribute('title') || e.getAttribute('name') || e.tagName).replace(/\s+/g, ' ').trim().slice(0, 40);
  return {nombre, firma: e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].slice(0, 3).join('.') : ''),
          caja: [r.left, r.top, r.width, r.height], focus_visible: fv,
          outline: c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) > 0 ? c.outlineWidth + ' ' + c.outlineStyle + ' ' + c.outlineColor : null,
          sombra: c.boxShadow !== 'none' ? c.boxShadow : null, a_la_vista: r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth};
}"""

ENFOCAR_SEL = r"""([sel, maximo]) => {
  const out = [];
  for (const e of document.querySelectorAll(sel)) {
    if (out.length >= maximo) break;
    const r = e.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    e.setAttribute('data-cap-foco', String(out.length)); out.push(out.length);
  }
  return out;
}"""


def _recorte(page, caja, margen=16):
    vp = page.viewport_size
    x0, y0 = max(0, caja[0] - margen), max(0, caja[1] - margen)
    x1, y1 = min(vp["width"], caja[0] + caja[2] + margen), min(vp["height"], caja[1] + caja[3] + margen)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    return {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}


def _nada(**_):
    pass


def enfocar(page, base, n_tab, selector, maximo, manifiesto, dentro=None, vivo=_nada):
    """Captura el anillo de foco: `n_tab` pulsaciones de Tab (o los controles de `selector`). Deja
    <base>__foco-<k>.png (recorte del control con 16 px alrededor) y una fila por control en `manifiesto`."""
    hechas = 0
    if selector:
        for k in page.evaluate(ENFOCAR_SEL, [selector, maximo]):
            page.keyboard.press("Shift")          # última interacción, el teclado: así aplica :focus-visible
            page.evaluate("(k) => document.querySelector('[data-cap-foco=\"' + k + '\"]').focus()", k)
            page.wait_for_timeout(150)
            hechas += _foto_foco(page, base, k, manifiesto, dentro)
            vivo()
        return hechas
    for k in range(n_tab):
        page.keyboard.press("Tab")
        page.wait_for_timeout(120)
        hechas += _foto_foco(page, base, k, manifiesto, dentro)
        vivo()
    return hechas


def _foto_foco(page, base, k, manifiesto, dentro):
    f = page.evaluate(FOCO, dentro)
    if not f:
        manifiesto.append({"captura": None, "paso": k, "nota": "el foco no está en ningún control"})
        return 0
    if f.get("fuera_de_la_pieza"):
        manifiesto.append({"captura": None, "paso": k, "nota": "el foco salió de la pieza abierta"})
        return 0
    archivo = base.with_name(f"{base.stem}__foco-{k:02d}.png")
    clip = _recorte(page, f["caja"])
    if clip:
        page.screenshot(path=str(archivo), clip=clip)
    manifiesto.append({"captura": archivo.name if clip else None, "paso": k, **f})
    return 1 if clip else 0


def abrir_piezas(page, destino, tipos, maximo, recargar, avisos, fallos, hechas, enfocar_n=0, enfocar_sel=None, manifiesto=None,
                 vivo=_nada):
    """Abre una a una las piezas de `tipos` y captura cada una (el pantallazo y su recorte __pieza). Devuelve cuántas.
    `recargar()` vuelve a cargar la página si una pieza no se cierra. `vivo(pieza=…)` da señales de vida al vigilante
    del que llama, una por pieza (una pantalla con muchas piezas no se toma por colgada)."""
    base = destino.stem
    lista = page.evaluate(LISTAR, [tipos, maximo])
    modos = {}
    for s in lista:
        vivo(pieza=f"{s['tipo']}-{s['nombre']}")
        archivo = destino.with_name(f"{base}__{s['tipo']}-{s['nombre']}.png")
        k = 2
        while archivo in hechas:
            archivo = destino.with_name(f"{base}__{s['tipo']}-{s['nombre']}_{k}.png")
            k += 1
        hechas.add(archivo)
        try:
            r = page.evaluate(ABRIR, s)
            if not r.startswith("ok"):
                fallos.append(f"fallo: {archivo.name}: no se pudo abrir ({r})")
                continue
            page.wait_for_timeout(500)
            if s["tipo"] == "modal":
                v = page.evaluate(VELO, s)
                como = (r[3:].strip(" ()") or "por la API de Bootstrap") + ("" if v.get("velo") else " · SIN VELO")
                modos[como] = modos.get(como, 0) + 1
            page.screenshot(path=str(archivo))
            caja = page.evaluate(CAJA, s)
            if caja:
                # la pieza sola: lo de detrás (que también puede cambiar) no se mezcla al comparar
                page.screenshot(path=str(archivo.with_name(archivo.stem + "__pieza.png")), clip=caja)
            if (enfocar_n or enfocar_sel) and manifiesto is not None and s["tipo"] == "modal":
                enfocar(page, archivo, enfocar_n, enfocar_sel and f'[data-cap-sup="{s["clave"]}"] :is({enfocar_sel})', maximo, manifiesto,
                        s["clave"], lambda: vivo(pieza=f"{s['tipo']}-{s['nombre']}"))
            page.evaluate(CERRAR, s)
            page.wait_for_timeout(400)
            if page.evaluate(ABIERTO):
                # no se cerró del todo: se recarga y se vuelven a marcar las piezas
                recargar()
                page.evaluate(LISTAR, [tipos, maximo])
        except Exception as e:  # noqa: BLE001
            fallos.append(f"fallo: {archivo.name}: {e.__class__.__name__}: {str(e).splitlines()[0][:140]}")
            try:
                recargar()
                page.evaluate(LISTAR, [tipos, maximo])
            except Exception:  # noqa: BLE001
                break
    if modos:
        avisos.append(f"{base}: modales abiertos: " + "; ".join(f"{n} {c}" for c, n in modos.items()))
    return len(lista)


def escribir_manifiesto(ruta, filas):
    if filas:
        ruta.write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
