"""Prueba las piezas que dependen de los datos con 0 elementos y con N: avisos, insignias y listas vacías.

Uso:
  estados.py salida.json --adaptador adaptador.py [opciones] [patrón ...]
  estados.py salida.json --urls URL [URL ...] [opciones]

Cada página se abre en varios estados de datos:
  tal_cual   los datos de prueba, sin tocar (N elementos);
  vacio      las respuestas de la API que lee el navegador, vaciadas con page.route: en el JSON, cada lista pasa a []
             y cada contador (count, total, unread…) a 0; en las cabeceras de recuento (Result-Count, X-Total-Count…),
             «0». Así sale lo que ve quien no tiene avisos, pedidos ni mensajes;
  muchos     (con --muchos K) las listas repetidas hasta K elementos y los contadores a K: insignias de tres cifras,
             listas largas;
  y los ESTADOS del adaptador cuya página entre en los patrones, cada uno a su ancho y alto (un estado preparado con
  datos de verdad: por ejemplo, «avisos ya leídos»).
Solo se tocan las peticiones fetch/XHR del mismo origen; con --api GLOB (o API_DATOS en el adaptador) solo las que
casen («*/api/avisos*»). Corta toda petición que no sea GET o HEAD y las rutas de salir.

En cada estado mide la página a varios anchos sin recargar (los cortes de las media queries, a cada lado, más 390,
1280 y 1440; o --anchos LISTA), y busca:
  - ocultos que se ven: un elemento que su código quiere ocultar (x-show o v-show en falso, que ponen
    style="display:none"; el atributo hidden) y que sigue a la vista porque una clase con !important manda más
    (Bootstrap: d-inline, d-xl-inline, d-flex…). Dice qué regla lo saca y en qué media query;
  - insignias (.badge, contadores) a la vista con «0» en algún estado, y su texto en los demás;
  - listas (ul, ol, tbody, role=list, .list-group) que tienen elementos en tal_cual y se quedan sin ninguno en vacio
    sin que aparezca ningún texto nuevo a su alrededor: «lista vacía sin aviso» (R5).
Lo que no puede probar lo dice: una lista que no cambia al vaciar la API la pinta el servidor y no se puede vaciar
desde el navegador (cuenta como «no evaluable», nunca como bien; usa un ESTADO del adaptador o una base vacía).

Opciones:
  --anchos auto|LISTA  (auto)
  --alto N             alto de la ventana (900)
  --api GLOB           solo esas respuestas (se puede repetir)
  --muchos K           añade el estado «muchos»
  --sin-estados-adaptador  no usa los ESTADOS del adaptador
  --temas claro,oscuro (el primero del adaptador)
  --paralelo N         (2)  --tope S (1200)  --tope-pagina S (240)
  --colgado S          si nada avanza en S segundos (90), el vigilante corta: escribe lo medido, nombra en «sin_medir»
                       la página, el estado, el ancho y el alto que se quedaron colgados y sale con código 4

Salida: salida.json y salida.md. Código: 0 sin hallazgos y todo evaluado; 1 con hallazgos; 2 uso incorrecto; 3 si
algo quedó sin medir o sin evaluar, aunque haya hallazgos (el 3 manda sobre el 1): una página que no se pudo probar
sin datos (ninguna respuesta de la API se dejó vaciar y no hay ESTADOS del adaptador: esa página dice «NO
EVALUABLE», no «sin hallazgos»), o listas e insignias que no cambian al vaciar la API (las pinta el servidor: salen
como no evaluables); 4 si el vigilante cortó una llamada colgada o el servidor no arrancó.
"""
import fnmatch
import json
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun_navegador as cn  # noqa: E402

cn.utf8()

CONTADORES_CABECERA = ("result-count", "x-total-count", "x-total", "x-count", "total-count", "x-result-count", "x-unread-count")
CLAVES_CONTADOR = ("count", "total", "unread", "unread_count", "total_count", "num", "num_results", "results", "badge")
SIN_ANIMACIONES = ("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');"
                   "s.textContent='*,*::before,*::after{transition:none!important;animation:none!important}';"
                   "document.head.appendChild(s)})")

CHEQUEO = r"""() => {
  const visible = (e) => { if (e.checkVisibility && !e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) return false;
                           const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const firma = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].slice(0, 6).join('.') : '');
  const ruta = (e) => { const p = []; for (let x = e; x && x !== document.body; x = x.parentElement) {
      let i = 1; for (let s = x.previousElementSibling; s; s = s.previousElementSibling) if (s.tagName === x.tagName) i++;
      p.unshift(x.tagName.toLowerCase() + ':' + i); } return p.join('>'); };
  const texto = (e) => (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60);
  // reglas con display !important, y en qué media query
  const imp = [];
  const leer = (reglas, media, hoja) => { for (const r of reglas) {
      if (r.selectorText !== undefined && r.style && r.style.getPropertyPriority('display') === 'important')
        imp.push({sel: r.selectorText, valor: r.style.getPropertyValue('display'), media, hoja});
      else if (r.media && r.cssRules) leer(r.cssRules, r.conditionText || r.media.mediaText, hoja);
      else if (r.cssRules) leer(r.cssRules, media, hoja);
  } };
  let sinLeer = 0;
  for (const s of document.styleSheets) { try { leer(s.cssRules, null, s.href ? s.href.split('/').pop().split('?')[0] : '<style>'); } catch (e) { sinLeer++; } }
  const ocultos = [];
  for (const e of document.querySelectorAll('[style*="display"],[hidden],[x-show],[v-show]')) {
    const st = e.getAttribute('style') || '';
    const enLinea = /display\s*:\s*none/i.test(st);
    const oculto = enLinea || e.hasAttribute('hidden');
    if (!oculto) continue;
    const cs = getComputedStyle(e);
    if (cs.display === 'none') continue;           // lo oculta de verdad
    const reglas = imp.filter(x => (!x.media || matchMedia(x.media).matches) && x.valor !== 'none' && (() => { try { return e.matches(x.sel); } catch (er) { return false; } })());
    const dir = e.getAttribute('x-show') !== null ? 'x-show="' + e.getAttribute('x-show') + '"' : (e.getAttribute('v-show') !== null ? 'v-show="' + e.getAttribute('v-show') + '"' : null);
    ocultos.push({clave: ruta(e), firma: firma(e), texto: texto(e), directiva: dir, como: enLinea ? 'style="display: none"' : 'hidden',
                  display: cs.display, se_ve: visible(e), reglas: reglas.slice(0, 4)});
  }
  const esInsignia = (e) => /(^|[\s_-])(badge|pill|counter|count|bubble)([\s_-]|$)/i.test(e.getAttribute('class') || '') || e.hasAttribute('data-count');
  const insignias = [];
  for (const e of document.querySelectorAll('[class*="badge"],[class*="count"],[class*="pill"],[class*="bubble"],[data-count],[x-text]')) {
    if (!esInsignia(e) && !(e.hasAttribute('x-text') && /^\d+$/.test(texto(e)))) continue;
    insignias.push({clave: ruta(e), firma: firma(e), texto: texto(e), se_ve: visible(e)});
  }
  const listas = [];
  for (const e of document.querySelectorAll('ul,ol,tbody,[role=list],[role=rowgroup],.list-group')) {
    if (e.closest('nav,header,footer,.dropdown-menu,[role=menu],select,.pagination')) continue;
    const items = [...e.children].filter(visible).length;
    const marco = e.closest('section,article,.card,form,[role=main],main,.container,.container-fluid') || e.parentElement;
    const lineas = (marco && marco.innerText ? marco.innerText : '').split('\n').map(x => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
    listas.push({clave: ruta(e), firma: firma(e), items, marco: marco ? firma(marco) : null, lineas: [...new Set(lineas)].slice(0, 120)});
  }
  return {ocultos, insignias, listas, hojas_sin_leer: sinLeer};
}"""


def _vaciar(dato, modo, k, cuenta):
    """Lista -> [] (vacio) o repetida hasta k (muchos); contadores numéricos -> 0 o k. Devuelve el dato nuevo."""
    if isinstance(dato, list):
        cuenta[0] += 1
        if modo == "vacio":
            return []
        if not dato:
            return dato
        return [dato[i % len(dato)] for i in range(k)]
    if isinstance(dato, dict):
        out = {}
        for c, v in dato.items():
            if isinstance(v, bool):
                out[c] = v
            elif isinstance(v, (int, float)) and (c.lower() in CLAVES_CONTADOR or c.lower().endswith("_count") or c.lower().startswith("num_")):
                cuenta[0] += 1
                out[c] = 0 if modo == "vacio" else k
            else:
                out[c] = _vaciar(v, modo, k, cuenta)
        return out
    return dato


def _manejador(modo, k, origen, globs, registro):
    def h(route):
        req = route.request
        url = req.url
        if req.method not in ("GET", "HEAD") or any(x in url for x in ("logout", "logoff", "/salir")):
            return route.abort()
        if modo == "tal_cual" or req.resource_type not in ("fetch", "xhr"):
            return route.continue_()
        u = urllib.parse.urlsplit(url)
        if f"{u.scheme}://{u.netloc}" != origen:
            return route.continue_()
        camino = u.path + (f"?{u.query}" if u.query else "")
        if globs and not any(fnmatch.fnmatch(camino, g) or fnmatch.fnmatch(url, g) for g in globs):
            return route.continue_()
        try:
            resp = route.fetch()
        except Exception:  # noqa: BLE001
            return route.continue_()
        cab = {c: v for c, v in resp.headers.items() if c.lower() not in ("content-length", "content-encoding", "transfer-encoding")}
        cambios = []
        for c in list(cab):
            if c.lower() in CONTADORES_CABECERA:
                cab[c] = "0" if modo == "vacio" else str(k)
                cambios.append(f"cabecera {c}")
        cuerpo = resp.body() if req.method == "GET" else b""
        if cuerpo and "json" in cab.get("content-type", cab.get("Content-Type", "")).lower():
            try:
                cuenta = [0]
                nuevo = _vaciar(json.loads(cuerpo), modo, k, cuenta)
                if cuenta[0]:
                    cuerpo = json.dumps(nuevo).encode("utf-8")
                    cambios.append(f"{cuenta[0]} listas o contadores del JSON")
            except ValueError:
                pass
        if cambios:
            registro.append(f"{req.method} {camino[:90]}: " + ", ".join(cambios))
        route.fulfill(status=resp.status, headers=cab, body=cuerpo)
    return h


def _anchos(page, o):
    if o["anchos"] and o["anchos"] != "auto":
        return sorted({int(x) for x in o["anchos"].split(",") if x.strip()})
    import anchos as _anchos
    cortes, _ = _anchos.cortes_de_pagina(page)
    ws = {390, 1280, 1440}
    for c in cortes:
        ws.update(w for w in c["lados"] if 240 <= w <= 3840)
    return sorted(ws)


def medir_pagina(nav, adaptador, nombre, url, o, topes, idioma, tema):
    res = {"url": url, "estados": {}, "api": {}, "avisos": [], "sin_medir": []}
    inicio = time.time()
    origen = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(url))
    globs = o["api"] or list(getattr(adaptador, "API_DATOS", []) or [])
    modos = ["tal_cual", "vacio"] + (["muchos"] if o["muchos"] else [])
    anchos = None
    for modo in modos:
        if topes.global_agotado() or topes.pagina_agotada(inicio):
            res["sin_medir"].append({"estado": modo, "motivo": "tope de tiempo"})
            continue
        registro = []
        topes.vivo(pagina=nombre, estado=modo, ancho=1440, alto=o["alto"], paso="carga")
        ctx = nav.new_context(color_scheme=cn.ESQUEMA[tema], viewport={"width": 1440, "height": o["alto"]}, locale=idioma,
                              reduced_motion="reduce")
        ctx.add_init_script(SIN_ANIMACIONES)
        try:
            page = ctx.new_page()
            page.set_default_timeout(15000)
            page.route("**/*", _manejador(modo, o["muchos"] or 0, origen, globs, registro))
            cn.preparar(adaptador, page, nombre, url)
            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
            except Exception as e:  # noqa: BLE001
                res["avisos"].append(f"{modo}: la carga no llegó a «networkidle» ({type(e).__name__})")
            page.wait_for_timeout(o["esperar"])
            if anchos is None:
                anchos = _anchos(page, o)
                res["anchos"] = anchos
            medidas = {}
            for w in anchos:
                if topes.pagina_agotada(inicio) or topes.global_agotado():
                    res["sin_medir"].append({"estado": modo, "anchos": [x for x in anchos if x not in medidas], "motivo": "tope de tiempo"})
                    break
                topes.vivo(pagina=nombre, estado=modo, ancho=w, alto=o["alto"])
                page.set_viewport_size({"width": w, "height": o["alto"]})
                page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                page.wait_for_timeout(40)
                medidas[w] = page.evaluate(CHEQUEO)
                topes.vivo()
            res["estados"][modo] = medidas
            res["api"][modo] = registro
        except Exception as e:  # noqa: BLE001
            res["sin_medir"].append({"estado": modo, "motivo": f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"})
        finally:
            ctx.close()
    # estados del adaptador
    if not o["sin_estados_adaptador"] and adaptador:
        for est in getattr(adaptador, "ESTADOS", []) or []:
            try:
                e_nombre, e_pag, esquema, ancho, alto, js, accion = est
            except ValueError:
                continue
            if e_pag != nombre:
                continue
            if topes.global_agotado() or topes.pagina_agotada(inicio):
                res["sin_medir"].append({"estado": f"adaptador:{e_nombre}", "motivo": "tope de tiempo"})
                continue
            topes.vivo(pagina=nombre, estado=f"adaptador:{e_nombre}", ancho=ancho or 1440, alto=alto or o["alto"])
            ctx = nav.new_context(color_scheme=esquema or cn.ESQUEMA[tema], viewport={"width": ancho or 1440, "height": alto or o["alto"]},
                                  locale=idioma, reduced_motion="reduce")
            ctx.add_init_script(SIN_ANIMACIONES)
            if js:
                ctx.add_init_script(js)
            try:
                page = ctx.new_page()
                page.route("**/*", _manejador("tal_cual", 0, origen, globs, []))
                cn.preparar(adaptador, page, nombre, url)
                try:
                    page.goto(url, wait_until="networkidle", timeout=30000)
                except Exception:  # noqa: BLE001
                    pass
                if accion:
                    accion(page)
                page.wait_for_timeout(o["esperar"])
                res["estados"][f"adaptador:{e_nombre}"] = {ancho or 1440: page.evaluate(CHEQUEO)}
                topes.vivo()
            except Exception as e:  # noqa: BLE001
                res["sin_medir"].append({"estado": f"adaptador:{e_nombre}", "motivo": f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"})
            finally:
                ctx.close()
    return res


def analizar(nombre, d):
    """Hallazgos de una página a partir de sus estados."""
    h = {"ocultos_visibles": [], "insignias_cero": [], "listas_sin_aviso": [], "listas_no_evaluables": [], "api_sin_tocar": [],
         "insignias_no_evaluables": []}
    estados = d.get("estados", {})
    for modo, medidas in estados.items():
        anchos = sorted(int(w) for w in medidas)
        grupos = {}
        for w, m in medidas.items():
            for x in m["ocultos"]:
                if x["se_ve"]:
                    reglas = "; ".join(f"{r['sel']} {{display: {r['valor']} !important}}" + (f" en @media {r['media']}" if r["media"] else "")
                                       + f" ({r['hoja']})" for r in x["reglas"]) or "ninguna regla !important casa (¿estilo en línea con !important o sobreescrito por JS?)"
                    g = grupos.setdefault((x["clave"], x["firma"], x["directiva"], x["como"], x["texto"]), {"anchos": set(), "reglas": set()})
                    g["anchos"].add(int(w))
                    g["reglas"].add(reglas)
        for (clave, firma, dire, como, texto), g in grupos.items():
            h["ocultos_visibles"].append({"estado": modo, "firma": firma, "clave": clave, "directiva": dire, "como": como, "texto": texto,
                                          "tramos": cn.tramos(anchos, g["anchos"]), "reglas": sorted(g["reglas"])})
        cero = {}
        for w, m in medidas.items():
            for x in m["insignias"]:
                if x["se_ve"] and x["texto"] in ("0", "0+", "00"):
                    cero.setdefault((x["clave"], x["firma"]), set()).add(int(w))
        for (clave, firma), ws in cero.items():
            otros = {}
            for modo2, med2 in estados.items():
                if modo2 == modo:
                    continue
                textos = sorted({x["texto"] for m2 in med2.values() for x in m2["insignias"] if x["clave"] == clave and x["se_ve"]})
                otros[modo2] = textos
            h["insignias_cero"].append({"estado": modo, "firma": firma, "clave": clave, "tramos": cn.tramos(anchos, ws), "en_otros_estados": otros})
    lleno, vacio = estados.get("tal_cual"), estados.get("vacio")
    if lleno and vacio:
        w = max(set(lleno) & set(vacio), key=int, default=None)
        if w is not None:
            ll = {x["clave"]: x for x in lleno[w]["listas"]}
            for x in vacio[w]["listas"]:
                a = ll.get(x["clave"])
                if not a or not a["items"]:
                    continue
                if x["items"] == 0:
                    nuevas = [t for t in x["lineas"] if t not in set(a["lineas"])]
                    if not nuevas:
                        h["listas_sin_aviso"].append({"firma": x["firma"], "clave": x["clave"], "marco": x["marco"], "items_lleno": a["items"], "ancho": int(w)})
                elif x["items"] == a["items"] and x["lineas"] == a["lineas"]:
                    h["listas_no_evaluables"].append({"firma": x["firma"], "clave": x["clave"], "items": a["items"],
                                                      "motivo": "no cambia al vaciar la API: la pinta el servidor"})
    if lleno and vacio:
        # insignias con cifra que no cambian al vaciar la API: las pinta el servidor, su estado vacío no se ha probado
        w = max(set(lleno) & set(vacio), key=int, default=None)
        if w is not None:
            iv = {x["clave"]: x for x in vacio[w]["insignias"]}
            for x in lleno[w]["insignias"]:
                y = iv.get(x["clave"])
                if (x["se_ve"] and x["texto"].strip().isdigit() and x["texto"].strip() != "0" and y and y["se_ve"]
                        and y["texto"] == x["texto"]):
                    h["insignias_no_evaluables"].append({"firma": x["firma"], "clave": x["clave"], "texto": x["texto"],
                                                         "motivo": "no cambia al vaciar la API: la pinta el servidor"})
    if "vacio" in d.get("api", {}) and not d["api"]["vacio"]:
        h["api_sin_tocar"].append("ninguna respuesta de la API se pudo vaciar: el estado «vacío» es igual que el lleno")
    # ¿se probó de verdad algún estado sin datos? (la API vaciada o un ESTADO del adaptador)
    h["vacio_probado"] = bool(d.get("api", {}).get("vacio")) or any(k.startswith("adaptador:") for k in estados)
    return h


def texto(res):
    L = [f"# Estados de datos · {res['fecha']}", "", f"Origen servido: {res.get('origen')}",
         f"Opciones: {json.dumps(res['opciones'], ensure_ascii=False)}", ""]
    n = 0
    for nombre, d in res["paginas"].items():
        L.append(f"## {nombre}")
        if d.get("error"):
            L.append(f"- FALLO: {d['error']}")
            continue
        for modo, reg in d.get("api", {}).items():
            if modo != "tal_cual":
                L.append(f"- API en «{modo}»: {len(reg)} respuestas cambiadas" + (": " + "; ".join(reg[:4]) + ("…" if len(reg) > 4 else "") if reg else ""))
        L.append(f"- Anchos: {', '.join(map(str, d.get('anchos', [])))} · estados: {', '.join(d.get('estados', {}))}")
        h = d["hallazgos"]
        for x in h["ocultos_visibles"]:
            n += 1
            L.append(f"- **Oculto que se ve** ({x['estado']}): {x['firma']} «{x['texto']}» — {x['directiva'] or x['como']} lo oculta, "
                     f"pero se ve en {cn.texto_tramos(x['tramos'])} px. Lo saca: {' | '.join(x['reglas'])}")
        for x in h["insignias_cero"]:
            n += 1
            otros = "; ".join(f"en {k}: {', '.join(v) or 'no se ve'}" for k, v in x["en_otros_estados"].items())
            L.append(f"- **Insignia «0» a la vista** ({x['estado']}): {x['firma']} en {cn.texto_tramos(x['tramos'])} px ({otros})")
        for x in h["listas_sin_aviso"]:
            n += 1
            L.append(f"- **Lista vacía sin aviso** (R5): {x['firma']} en {x['marco']}: {x['items_lleno']} elementos con datos, ninguno al "
                     f"vaciar la API y ningún texto nuevo alrededor")
        if h["insignias_no_evaluables"]:
            L.append(f"- No evaluable: {len(h['insignias_no_evaluables'])} insignias no cambian al vaciar la API (las pinta el servidor): "
                     + ", ".join(f"{x['firma']} «{x['texto']}»" for x in h["insignias_no_evaluables"][:5]))
        if h["listas_no_evaluables"]:
            L.append(f"- No evaluable: {len(h['listas_no_evaluables'])} listas no cambian al vaciar la API (las pinta el servidor): "
                     + ", ".join(x["firma"] for x in h["listas_no_evaluables"][:5]))
        for x in h["api_sin_tocar"]:
            L.append(f"- No evaluable: {x}")
        if not (h["ocultos_visibles"] or h["insignias_cero"] or h["listas_sin_aviso"]):
            if h.get("vacio_probado"):
                L.append("- Sin hallazgos en los estados medidos" + (" (lo marcado «no evaluable» queda fuera: no cuenta como bien)."
                                                                      if h["listas_no_evaluables"] or h["insignias_no_evaluables"] else "."))
            else:
                L.append("- **NO EVALUABLE:** solo se pudo medir con los datos sembrados; el estado sin datos no se ha probado. "
                         "No cuenta como bien (hace falta un ESTADO del adaptador o una base vacía).")
        for s in d.get("sin_medir", []):
            L.append(f"- SIN MEDIR: {json.dumps(s, ensure_ascii=False)}")
        L.append("")
    for s in res.get("sin_medir", []):
        L.append(f"- SIN MEDIR (vigilante): {json.dumps(s, ensure_ascii=False)}")
    return "\n".join(L) + "\n", n


def _leer_args(argv):
    args = list(argv)
    o = {"api": []}

    def opcion(nombre, defecto=None):
        if nombre in args:
            i = args.index(nombre)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return defecto

    while "--api" in args:
        o["api"].append(opcion("--api"))
    o["anchos"] = opcion("--anchos", "auto")
    o["alto"] = int(opcion("--alto", "900"))
    o["muchos"] = int(opcion("--muchos", "0"))
    o["temas"] = opcion("--temas")
    o["esperar"] = int(opcion("--esperar", "600"))
    o["paralelo"] = max(1, int(opcion("--paralelo", "2")))
    o["tope"] = float(opcion("--tope", "1200"))
    o["tope_pagina"] = float(opcion("--tope-pagina", "240"))
    o["colgado"] = float(opcion("--colgado", "90"))
    o["sin_estados_adaptador"] = "--sin-estados-adaptador" in args
    args = [a for a in args if a != "--sin-estados-adaptador"]
    return o, args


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


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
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
    temas = [t for t in (o["temas"].split(",") if o["temas"] else cn.temas_del(adaptador)[:1]) if t in ("claro", "oscuro")]
    idioma = getattr(adaptador, "IDIOMA", "es-ES") if adaptador else "es-ES"
    origen = cn.origen_servido(adaptador)
    if origen:
        cn.avance(f"origen servido: {origen}")
    res = {"herramienta": "estados.py", "fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "origen": str(origen) if origen else None,
           "opciones": o | {"temas": temas}, "lista_paginas": [n for n, _ in paginas], "paginas": {}}

    def escribir():
        salida.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")

    def al_cortar():
        # nombra lo que se quedó colgado (página, estado, ancho, alto) y lo que no llegó a empezar
        res["cortado_por_vigilante"] = True
        en_curso = topes.en_curso()
        res["sin_medir"] = [{**x, "motivo": "vigilante: esta llamada al navegador no volvió"} for x in en_curso]
        hechas = set(res["paginas"])
        empezadas = {x.get("pagina") for x in en_curso}
        res["sin_medir"] += [{"pagina": n, "motivo": "vigilante: sin empezar cuando se cortó"} for n, _ in paginas
                             if n not in hechas and n not in empezadas]
        for nombre, d in list(res["paginas"].items()):
            d["hallazgos"] = analizar(nombre, d) if not d.get("error") else {}
        escribir()
        try:
            salida.with_suffix(".md").write_text(texto(res)[0], encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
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
        trabajos = [(n, u, t) for n, u in paginas for t in temas]
        partes = [p for p in (trabajos[i::o["paralelo"]] for i in range(o["paralelo"])) if p]

        def lote(parte):
            out = {}
            with sync_playwright() as pw:
                nav = pw.chromium.launch()
                for nombre, url, tema in parte:
                    clave = nombre if len(temas) == 1 else f"{nombre} [{tema}]"
                    if topes.global_agotado():
                        out[clave] = {"url": url, "estados": {}, "api": {}, "sin_medir": [{"motivo": "tope global"}], "avisos": []}
                        continue
                    cn.avance(f"{clave}: midiendo…")
                    try:
                        out[clave] = medir_pagina(nav, adaptador, nombre, url, o, topes, idioma, tema)
                    except Exception as e:  # noqa: BLE001
                        out[clave] = {"url": url, "estados": {}, "api": {}, "sin_medir": [], "avisos": [],
                                      "error": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"}
                    res["paginas"][clave] = out[clave]
                nav.close()
            return out

        with ThreadPoolExecutor(len(partes)) as ex:
            for out in ex.map(lote, partes):
                res["paginas"].update(out)
    finally:
        topes.terminar()
        if adaptador and hasattr(adaptador, "parar"):
            adaptador.parar()
    sin_medir = 0
    for nombre, d in res["paginas"].items():
        d["hallazgos"] = analizar(nombre, d) if not d.get("error") else {}
        sin_medir += len(d.get("sin_medir", [])) + bool(d.get("error"))
    res["segundos"] = round(time.time() - t0)
    escribir()
    md, n = texto(res)
    salida.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    cn.avance(f"en {salida} y {salida.with_suffix('.md')} · {res['segundos']} s")
    sin_vacio = [k for k, d in res["paginas"].items() if not d.get("error") and not d["hallazgos"].get("vacio_probado")]
    no_evaluables = [k for k, d in res["paginas"].items() if not d.get("error")
                     and (d["hallazgos"].get("listas_no_evaluables") or d["hallazgos"].get("insignias_no_evaluables"))]
    if sin_medir or sin_vacio or no_evaluables:
        if sin_medir:
            cn.aviso(f"SIN MEDIR: {sin_medir} (ver «sin_medir»); no cuentan como bien")
        if sin_vacio:
            cn.aviso(f"NO EVALUABLE: en {len(sin_vacio)} de {len(res['paginas'])} páginas no se pudo probar el estado sin datos "
                     f"({', '.join(sin_vacio[:5])}); no cuentan como bien")
        if no_evaluables:
            cn.aviso(f"NO EVALUABLE: listas o insignias que no cambian al vaciar la API (las pinta el servidor) en "
                     f"{len(no_evaluables)} páginas ({', '.join(no_evaluables[:5])}); no cuentan como bien")
        if n:
            cn.aviso(f"{n} hallazgos, pero algo quedó sin medir o sin evaluar: código 3 (manda sobre el 1)")
        return 3
    return 1 if n else 0


if __name__ == "__main__":
    sys.excepthook = _error_inesperado
    sys.exit(main(sys.argv[1:]))
