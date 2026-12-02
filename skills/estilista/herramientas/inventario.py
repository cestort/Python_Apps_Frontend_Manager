"""Inventario de pantallas: cuáles llevan el estilo, cuáles quedan fuera y por qué, cuáles no se pueden verificar.

Uso:
  inventario.py --adaptador adaptador.py [--interruptor REGEX] [--base base.html] [--patron "**/*.html"]
                [--raiz carpeta] [--salida inventario.md] [--servidas]
  inventario.py --raiz carpeta_de_plantillas [--patron "**/*.html"] [--base base.html] [--interruptor REGEX]
                [--salida inventario.md]

Con adaptador, las opciones de la línea de órdenes MANDAN sobre su INVENTARIO (--interruptor, --base, --patron,
--raiz): no hace falta tocar el adaptador para contar quién lleva un interruptor nuevo. La cabecera dice de dónde sale
cada valor. Sin adaptador (--raiz sola) no hay páginas que cruzar: el arnés no se mira y la salida lo dice así, en vez
de dar todas las pantallas por «sin arnés».

Antes de «aplicar a todas» o de dar una cifra «N de M», hazlo con esta herramienta: el recuento a mano se equivoca
(una base de una app que resuelve a la base común, una plantilla con su propio <style>, una sin arnés).

Del adaptador lee, si están:
  INVENTARIO = {
      "raices": ["ruta/templates", ...],          # carpetas de plantillas, en el orden en que las busca el motor
      "raices_con_prefijo": [{"prefijo": "admin/", "ruta": "ruta/admin/templates"}, ...],
                                                 # carpetas cuyo nombre lógico lleva prefijo (Jinja PrefixLoader,
                                                 # temas, blueprints): «admin/base.html» = ruta/admin/templates/base.html.
                                                 # Así no hacen falta uniones de directorio (un rm -rf las atraviesa)
      "patrones": ["**/*.html"],
      "hereda": r'{%\\s*extends\\s+["\\']([^"\\']+)["\\']',   # cómo se declara la herencia (Django/Jinja por defecto)
      "base": "base.html",                       # la base con las barras: «pantalla» es lo que hereda de ella;
                                                 # una lista si cada módulo tiene la suya, o "*": toda plantilla
                                                 # que hereda de otra, no es base de ninguna y no se incluye
      "interruptor": r"{%\\s*block vidrio",        # marca de que la pantalla lleva el estilo
      "estilo_propio": r"<style",                # plantillas que no heredan el estilo
  }
  EXCLUIDAS = {"ruta/plantilla.html": "motivo", ...}   # las que la ficha deja fuera, con su motivo
  plantilla_de_pagina(nombre) -> "ruta/plantilla.html" o None   # qué plantilla pinta cada página del arnés
Si no hay plantilla_de_pagina, se adivina por el nombre: «app__pantalla__variante» → app/pantalla.html.

--raiz acepta varias carpetas separadas por «;», y cada una con prefijo si hace falta:
  --raiz "C:/app/temas/publico/templates;admin/=C:/app/temas/panel/templates;plugins/=C:/app/plugins"
Dada en la línea de órdenes, sustituye a raices Y a raices_con_prefijo del adaptador.

--servidas  además abre cada página (con su sesión) y cuenta en la RESPUESTA servida los bloques <style>, las hojas
            enlazadas y los bytes: un <style> dentro de un bucle o de un fragmento incluido se repite N veces y la
            plantilla no lo dice (pasó en un módulo con 12 copias del mismo bloque en una página).

Saca una tabla con cada plantilla (hereda de la base, lleva el interruptor, tiene <style> propio, excluida y motivo,
páginas del arnés) y el resumen: con el estilo, excluidas, pendientes, y cuántas no tienen arnés (no se pueden
verificar con capturas).

Códigos de salida: 0 hecho (es un inventario: nunca sale con 1); 2 uso incorrecto o faltan las carpetas de
plantillas; 3 con --servidas, páginas que no se pudieron pedir (sin medir); 4 falló o el servidor no arrancó.
"""
import importlib.util
import re
import sys
from collections import defaultdict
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

args = sys.argv[1:]
if args and args[0] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)
if not args:
    _salir(2, __doc__)


def opcion(nombre, por_defecto=None):
    if nombre in args:
        i = args.index(nombre)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return por_defecto


salida = opcion("--salida")
#: --servidas: tope de toda la pasada (segundos); cada página tiene además 30 s para responder
tope = float(opcion("--tope", "1800"))
servidas = "--servidas" in args
if servidas:
    args.remove("--servidas")
ruta_adaptador = opcion("--adaptador")
adaptador = None
cfg = {}
if ruta_adaptador:
    spec = importlib.util.spec_from_file_location("adaptador_proyecto", Path(ruta_adaptador).resolve())
    adaptador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adaptador)
    cfg = dict(getattr(adaptador, "INVENTARIO", {}))
origen = {k: "del adaptador" for k in cfg}
# lo que se da en la línea de órdenes manda sobre el INVENTARIO del adaptador
for opt, clave, como in (("--patron", "patrones", lambda v: [v]),
                         ("--base", "base", lambda v: v), ("--interruptor", "interruptor", lambda v: v)):
    v = opcion(opt)
    if v:
        cfg[clave] = como(v)
        origen[clave] = f"de {opt}"
if (v := opcion("--raiz")):
    # «carpeta» o «prefijo/=carpeta», separadas por «;» (una unidad «C:/…» no es un prefijo)
    cfg["raices"], cfg["raices_con_prefijo"] = [], []
    for trozo in (t for t in v.split(";") if t):
        if "=" in trozo and not re.match(r"^[A-Za-z]:[\\/]", trozo):
            pref, ruta = trozo.split("=", 1)
            cfg["raices_con_prefijo"].append({"prefijo": pref, "ruta": ruta})
        else:
            cfg["raices"].append(trozo)
    origen["raices"] = "de --raiz"
cfg.setdefault("patrones", ["**/*.html"])
cfg.setdefault("hereda", r"""{%\s*extends\s+["']([^"']+)["']""")
cfg.setdefault("base", "base.html")
origen.setdefault("base", "por defecto")
if args:
    _salir(2, f"No entiendo: {' '.join(args)}\n\n{__doc__}")
cfg.setdefault("estilo_propio", r"<style")
cfg.setdefault("incluye", r"""{%\s*include\s+["']([^"']+)["']""")
# una raíz es una carpeta (nombre lógico = ruta relativa) o {"prefijo": …, "ruta": …} (nombre = prefijo + relativa)
entradas = list(cfg.get("raices") or []) + list(cfg.get("raices_con_prefijo") or [])
if not entradas:
    _salir(2, "Faltan las carpetas de plantillas: INVENTARIO['raices'] o ['raices_con_prefijo'] en el adaptador, o --raiz.")
excluidas = getattr(adaptador, "EXCLUIDAS", {}) if adaptador else {}

# plantillas por nombre lógico (relativo a su raíz); la primera raíz gana, como en el motor de plantillas
plantillas = {}
for entrada in entradas:
    if isinstance(entrada, dict):
        raiz, prefijo = Path(entrada["ruta"]), entrada.get("prefijo", "")
    else:
        raiz, prefijo = Path(entrada), ""
    if not raiz.is_dir():
        print(f"aviso: la raíz {raiz} no existe", file=sys.stderr)
        continue
    for patron in cfg["patrones"]:
        for f in sorted(raiz.glob(patron)):
            nombre = prefijo + f.relative_to(raiz).as_posix()
            plantillas.setdefault(nombre, f)

re_hereda = re.compile(cfg["hereda"])
re_interruptor = re.compile(cfg["interruptor"]) if cfg.get("interruptor") else None
re_estilo = re.compile(cfg["estilo_propio"], re.I)
texto = {n: f.read_text(encoding="utf-8", errors="replace") for n, f in plantillas.items()}
padre = {n: (m.group(1) if (m := re_hereda.search(t)) else None) for n, t in texto.items()}


def cadena(n):
    vistos, c = [], n
    while c and c not in vistos and len(vistos) < 12:
        vistos.append(c)
        c = padre.get(c)
    return vistos


# páginas del arnés por plantilla
arnes = defaultdict(list)
paginas = adaptador.paginas([]) if adaptador and hasattr(adaptador, "paginas") else []
sin_plantilla = []
for nombre, _url in paginas:
    p = adaptador.plantilla_de_pagina(nombre) if hasattr(adaptador, "plantilla_de_pagina") else None
    if p is None:
        partes = nombre.split("__")
        for k in range(len(partes), 0, -1):
            candidata = "/".join(partes[:k]) + ".html"
            if candidata in plantillas:
                p = candidata
                break
    if p:
        arnes[p].append(nombre)
    else:
        sin_plantilla.append(nombre)

filas = []
bases_intermedias = {p for p in padre.values() if p}
incluidas = {m for t in texto.values() for m in re.findall(cfg["incluye"], t)}
bases = cfg["base"] if isinstance(cfg["base"], (list, tuple)) else [cfg["base"]]
for n in sorted(plantillas):
    c = cadena(n)
    # pantalla: hereda de la base (directa o indirectamente) y nadie hereda de ella (si no, es una base intermedia);
    # con "*", cualquier plantilla que hereda de otra, no es base de nadie y no se incluye en otra
    hereda_de_base = len(c) > 1 if "*" in bases else any(b in c[1:] for b in bases)
    es_pantalla = hereda_de_base and n not in bases_intermedias and n not in incluidas
    filas.append({
        "plantilla": n,
        "pantalla": es_pantalla,
        "hereda": " → ".join(c[1:]) if len(c) > 1 else "",
        "raiz_base": c[-1] if len(c) > 1 else "",
        "interruptor": bool(re_interruptor and re_interruptor.search(texto[n])),
        "estilo_propio": bool(re_estilo.search(texto[n])),
        "excluida": excluidas.get(n, ""),
        "arnes": len(arnes.get(n, [])),
    })

pantallas = [f for f in filas if f["pantalla"]]
con = [f for f in pantallas if f["interruptor"]]
fuera = [f for f in pantallas if not f["interruptor"] and f["excluida"]]
pendientes = [f for f in pantallas if not f["interruptor"] and not f["excluida"]]
sin_arnes = [f for f in pantallas if not f["arnes"]]
excluida_con_interruptor = [f for f in pantallas if f["interruptor"] and f["excluida"]]

lineas = [
    "# Inventario de pantallas", "",
    f"Raíces: {len(entradas)} carpetas de plantillas ({len(cfg.get('raices_con_prefijo') or [])} con prefijo; la primera: "
    f"{entradas[0] if not isinstance(entradas[0], dict) else entradas[0]['prefijo'] + ' → ' + entradas[0]['ruta']}; "
    f"{origen.get('raices') or origen.get('raices_con_prefijo', '')}) · "
    f"base: `{', '.join(bases)}` ({origen.get('base', '')}) · interruptor: `{cfg.get('interruptor', '—')}`"
    + (f" ({origen['interruptor']})" if cfg.get("interruptor") else ""), "",
    f"- Plantillas: {len(filas)}; **pantallas** (heredan de `{', '.join(bases)}`, directa o indirectamente): {len(pantallas)}",
] + ([
    f"- Con el estilo (interruptor): **{len(con)}** de {len(pantallas)}",
    f"- Excluidas con motivo: {len(fuera)}",
    f"- **Pendientes** (ni estilo ni motivo para quedar fuera): {len(pendientes)}",
] if re_interruptor else ["- Sin interruptor de estilo en el adaptador: no se cuenta quién lleva el estilo"]) + [
    (f"- **Sin arnés** (no se pueden verificar con capturas): {len(sin_arnes)}" if paginas else
     "- Arnés: **no se mira** (sin adaptador no hay páginas que cruzar; con --adaptador sale cuántas no lo tienen)"),
    f"- Con `<style>` propio: {sum(f['estilo_propio'] for f in pantallas)}",
]
por_base = {}
for f in pantallas:
    por_base[f["hereda"].split(" → ")[0] if f["hereda"] else "—"] = por_base.get(f["hereda"].split(" → ")[0] if f["hereda"] else "—", 0) + 1
if len(por_base) > 1:
    lineas.append("- Por base: " + ", ".join(f"`{b}` {n}" for b, n in sorted(por_base.items(), key=lambda x: -x[1])))
if excluida_con_interruptor:
    lineas.append(f"- ⚠ Excluidas que llevan el interruptor: {', '.join(f['plantilla'] for f in excluida_con_interruptor)}")
if sin_plantilla:
    lineas.append(f"- Páginas del arnés sin plantilla reconocida ({len(sin_plantilla)}): {', '.join(sin_plantilla[:10])}"
                  + (" …" if len(sin_plantilla) > 10 else ""))
lineas += ["", "| Plantilla | Hereda de | Estilo | `<style>` | Excluida (motivo) | Páginas del arnés |", "|---|---|---|---|---|---|"]
for f in sorted(pantallas, key=lambda f: (f["interruptor"], bool(f["excluida"]), f["plantilla"])):
    lineas.append(f"| `{f['plantilla']}` | {f['hereda']} | {'sí' if f['interruptor'] else '—'} | "
                  f"{'sí' if f['estilo_propio'] else ''} | {f['excluida']} | "
                  f"{(f['arnes'] or '**ninguna**') if paginas else '— (sin adaptador)'} |")
if servidas and adaptador:
    import inspect
    from playwright.sync_api import sync_playwright
    import time
    filas_srv, sin_respuesta = [], []
    inicio = time.time()
    if hasattr(adaptador, "arrancar"):
        _arrancar(adaptador)
    try:
        with sync_playwright() as pw:
            nav = pw.chromium.launch()
            ctx = nav.new_context()
            for k, (nombre, url) in enumerate(paginas, 1):
                if time.time() - inicio > tope:
                    sin_respuesta.append((nombre, f"tope de {tope:g} s"))
                    continue
                page = ctx.new_page()
                if hasattr(adaptador, "preparar"):
                    n_args = len(inspect.signature(adaptador.preparar).parameters)
                    adaptador.preparar(page, *((nombre, url)[:max(0, n_args - 1)]))
                try:
                    r = page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    html = r.text() if r else ""
                except Exception as e:  # noqa: BLE001
                    sin_respuesta.append((nombre, f"{type(e).__name__}: {str(e)[:80]}"))
                    page.close()
                    continue
                if k % 10 == 0:
                    print(f"  servidas: {k} de {len(paginas)}", flush=True)
                bloques = re.findall(r"<style\b[^>]*>(.*?)</style>", html, re.S | re.I)
                filas_srv.append({"pagina": nombre, "bytes": len(html.encode("utf-8")), "style": len(bloques),
                                  "bytes_style": sum(len(b.encode("utf-8")) for b in bloques),
                                  "repetidos": len(bloques) - len(set(bloques)),
                                  "hojas": len(re.findall(r"<link[^>]+rel=[\"']?stylesheet", html, re.I))})
                page.close()
            nav.close()
    finally:
        if hasattr(adaptador, "parar"):
            adaptador.parar()
    filas_srv.sort(key=lambda f: (-f["repetidos"], -f["bytes_style"]))
    total_style = sum(f["bytes_style"] for f in filas_srv)
    lineas += ["", "## Respuestas servidas", "",
               f"- Páginas: {len(filas_srv)}; con algún `<style>` repetido: {sum(1 for f in filas_srv if f['repetidos'])}; "
               f"bytes de `<style>` en total: {total_style}"]
    if sin_respuesta:
        lineas += [f"- **Sin medir** ({len(sin_respuesta)} de {len(paginas)}): "
                   + "; ".join(f"`{n}`: {m}" for n, m in sin_respuesta[:10]) + (" …" if len(sin_respuesta) > 10 else "")]
    lineas += ["",
               "| Página | Bytes | `<style>` | Repetidos | Bytes de `<style>` | Hojas |", "|---|---|---|---|---|---|"]
    for f in filas_srv[:40]:
        lineas.append(f"| `{f['pagina']}` | {f['bytes']} | {f['style']} | {f['repetidos']} | {f['bytes_style']} | {f['hojas']} |")
texto_salida = "\n".join(lineas) + "\n"
if salida:
    Path(salida).write_text(texto_salida, encoding="utf-8")
    print("\n".join(lineas[:12]), flush=True)
    print(f"(tabla completa en {salida})")
else:
    print(texto_salida)
if servidas and adaptador and sin_respuesta:
    print(f"Código de salida 3: {len(sin_respuesta)} páginas sin medir con --servidas.", flush=True)
    sys.exit(3)
