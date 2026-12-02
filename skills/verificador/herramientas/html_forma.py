"""HTML bien formado: compara el HTML servido antes y después y señala lo que el cambio ROMPE.

Uso:
  html_forma.py <carpeta de huella.py --guardar> [--salida forma.json] [--todo] [patrón ...]
  html_forma.py --a antes.html --b despues.html [--salida forma.json]

Lee los pares <página>.a.html / <página>.b.html que deja `huella.py --comparar --guardar <carpeta>` (A = antes,
B = después) y busca en cada lado los errores de forma que el navegador tapa en silencio (los recupera al analizar y
ninguna captura ni medida los ve):
  pegado        un atributo pegado al anterior, sin espacio: data-bs-target="#x"aria-label="…". El navegador lo
                acepta, pero es HTML incorrecto (y otros analizadores, lectores de pantalla o pruebas que buscan el
                atributo pueden no verlo).
  repetido      el mismo atributo dos veces en una etiqueta (el navegador se queda con el primero).
  sin cerrar    una etiqueta que se abre y no se cierra antes de que se cierre la que la contiene (un <div> sin
                </div>), o que llega abierta al final. Las de cierre opcional (p, li, td, tr, option…) no cuentan.
  sin abrir     un cierre </x> sin su apertura.
  autocierre    <div/> en un elemento HTML que no es vacío: el navegador lo trata como <div> abierto.
  id repetido   un id que sale más de una vez en la página (fuera de <template>, donde Alpine o Vue lo repiten).
  anidado       un elemento donde el modelo de contenido no lo deja, y el navegador cambia el DOM para arreglarlo:
                <div>, <p>, <ul>, <ol>, <dl>, <table>, <form>, <section>, <h1>-<h6>… dentro de un <p> (el navegador
                cierra el <p> antes y lo que venía después queda fuera); <button> o <a> dentro de un <button>; <a> o
                <button> dentro de un <a>; <form> dentro de otro <form> (el de dentro se ignora y sus campos se envían
                con el de fuera).
El contenido de <script>, <style>, <textarea> y <title>, y los comentarios, no se analizan.

Lo que importa es lo NUEVO: los errores de B que no estaban en A (por firma: tipo, etiqueta y el trozo de etiqueta,
sin el número de línea, que cambia de un lado a otro). Lo que ya estaba en A sale contado aparte («ya estaban»), para
no achacar al cambio fallos viejos. Sin --todo solo se listan los nuevos y los que desaparecen; con --todo, también
todos los de cada lado.

Código de salida 1 si el cambio rompe algo (algún error nuevo en B); 2 uso incorrecto; 0 si no.
"""
import bisect
import json
import re
import sys
from collections import Counter
from pathlib import Path

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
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


sys.excepthook = _error_inesperado

args = sys.argv[1:]
if {"-h", "--help"} & set(args) or not args:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)


def opcion(nombre):
    if nombre in args:
        i = args.index(nombre)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return None


def local(p):
    m = re.match(r"^/([a-zA-Z])/(.*)$", p or "")
    return f"{m.group(1)}:/{m.group(2)}" if m else p


salida = local(opcion("--salida"))
fa, fb = local(opcion("--a")), local(opcion("--b"))
todo = "--todo" in args
args = [a for a in args if a != "--todo"]

VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr",
          "param", "keygen", "frame", "basefont", "bgsound", "command"}
OPCIONALES = {"p", "li", "dt", "dd", "option", "optgroup", "tr", "td", "th", "thead", "tbody", "tfoot", "rb", "rt",
              "rtc", "rp", "colgroup", "caption", "html", "head", "body"}
CRUDOS = {"script", "style", "textarea", "title", "xmp", "iframe", "noembed", "noframes", "plaintext"}
EXTRANJEROS = {"svg", "math"}
#: (padre, hijos que no puede tener): el navegador reescribe el DOM al encontrarlos (cierra el padre o ignora el hijo)
BLOQUES_P = {"address", "article", "aside", "blockquote", "details", "div", "dl", "fieldset", "figcaption", "figure",
             "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hgroup", "hr", "main", "menu", "nav", "ol",
             "p", "pre", "section", "table", "ul"}
ANIDADO = [("p", BLOQUES_P), ("button", {"button", "a"}), ("a", {"a", "button"}), ("form", {"form"})]
NOMBRE = re.compile(r"[^\s/>=\"'<]+")


def analizar(html):
    """Lista de errores [(tipo, firma, línea, trozo)] y Counter de ids (fuera de <template>)."""
    if html.startswith("<<"):          # la línea de estado que añade huella.py
        html = html.split("\n", 1)[1] if "\n" in html else ""
    inicios = [0] + [m.end() for m in re.finditer("\n", html)]
    linea = lambda pos: bisect.bisect_right(inicios, pos)
    errores, ids, pila = [], Counter(), []
    p_cortados = []        # bloques que cerraron un <p> abierto (el navegador lo cierra solo)
    plantilla = 0
    i, n = 0, len(html)
    while i < n:
        j = html.find("<", i)
        if j < 0:
            break
        if html.startswith("<!--", j):
            k = html.find("-->", j + 4)
            i = n if k < 0 else k + 3
            continue
        if html.startswith("<!", j) or html.startswith("<?", j):
            k = html.find(">", j)
            i = n if k < 0 else k + 1
            continue
        cierre = html.startswith("</", j)
        m = NOMBRE.match(html, j + (2 if cierre else 1))
        if not m or not re.match(r"[A-Za-z]", m.group(0)):
            i = j + 1
            continue
        tag = m.group(0).lower()
        k = m.end()
        if cierre:
            fin = html.find(">", k)
            fin = n if fin < 0 else fin + 1
            if tag in VACIOS:
                i = fin
                continue
            if tag == "template":
                plantilla = max(0, plantilla - 1)
            if not any(t == tag for t, _, _ in pila):
                if tag == "p" and p_cortados:
                    # <p>…<div>…</div></p>: el autor quería el bloque dentro del <p>; el navegador lo dejó fuera
                    b, trozo_b, pos_b = p_cortados.pop()
                    errores.append(("anidado", f"<{b}> dentro de <p>: {trozo_b}", linea(pos_b), trozo_b))
                elif tag not in OPCIONALES:
                    errores.append(("sin abrir", f"</{tag}>", linea(j), html[j:fin][:80]))
                i = fin
                continue
            while pila:
                t, pos, trozo = pila.pop()
                if t == tag:
                    break
                if t not in OPCIONALES:
                    errores.append(("sin cerrar", f"<{t}> cerrado por </{tag}>: {trozo}", linea(pos), trozo))
            i = fin
            continue
        # etiqueta de apertura: atributos, con comillas
        atributos, vistos = [], set()
        auto = False
        while k < n:
            while k < n and html[k] in " \t\r\n\f":
                k += 1
            if k >= n:
                break
            if html[k] == ">":
                k += 1
                break
            if html.startswith("/>", k):
                auto, k = True, k + 2
                break
            if html[k] == "/":
                k += 1
                continue
            mn = re.compile(r"[^\s/>=]+").match(html, k)
            if not mn:
                k += 1
                continue
            nombre = mn.group(0)
            k = mn.end()
            if nombre.lower() in vistos:
                errores.append(("repetido", f"<{tag} {nombre.lower()}=…{nombre.lower()}=…>", linea(j), html[j:k][:120]))
            vistos.add(nombre.lower())
            atributos.append(nombre)
            p = k
            while p < n and html[p] in " \t\r\n\f":
                p += 1
            if p < n and html[p] == "=":
                p += 1
                while p < n and html[p] in " \t\r\n\f":
                    p += 1
                if p < n and html[p] in "\"'":
                    q = html.find(html[p], p + 1)
                    q = n - 1 if q < 0 else q
                    valor = html[p + 1:q]
                    k = q + 1
                    if k < n and html[k] not in " \t\r\n\f>/":
                        sig = re.compile(r"[^\s/>=]*").match(html, k).group(0)
                        errores.append(("pegado", f"<{tag}> {nombre}=\"…\"{sig}", linea(k),
                                        html[max(j, k - 60):k + 40].replace("\n", " ")))
                else:
                    mv = re.compile(r"[^\s>]*").match(html, p)
                    valor = mv.group(0)
                    k = mv.end()
                if nombre.lower() == "id" and not plantilla and valor and not re.search(r"\{\{|\$\{|\{%", valor):
                    ids[valor] += 1
        trozo = html[j:min(k, j + 80)].replace("\n", " ")
        dentro_extranjero = any(t in EXTRANJEROS for t, _, _ in pila) or tag in EXTRANJEROS
        if auto and tag not in VACIOS:
            if not dentro_extranjero:
                errores.append(("autocierre", f"<{tag}/>", linea(j), trozo))
                pila.append((tag, j, trozo))
            i = k
            continue
        if tag in VACIOS:
            i = k
            continue
        abiertos = {t for t, _, _ in pila}
        if tag in BLOQUES_P and "p" in abiertos:
            # el navegador cierra el <p> (cierre implícito, válido); solo es un error si luego llega su </p>
            while pila:
                t, _, _ = pila.pop()
                if t == "p":
                    break
            p_cortados.append((tag, trozo, j))
            abiertos = {t for t, _, _ in pila}
        for padre, hijos in ANIDADO:
            if padre != "p" and tag in hijos and padre in abiertos:
                errores.append(("anidado", f"<{tag}> dentro de <{padre}>: {trozo}", linea(j), trozo))
                break
        if tag == "template":
            plantilla += 1
        # un bloque cierra el <p> abierto; un <li>/<option>/<tr>/<td> cierra a su hermano abierto (cierre implícito)
        if tag in ("li", "dt", "dd", "option", "tr", "td", "th", "p") and pila and pila[-1][0] == tag:
            pila.pop()
        elif tag in ("dt", "dd") and pila and pila[-1][0] in ("dt", "dd"):
            pila.pop()
        elif tag in ("td", "th") and pila and pila[-1][0] in ("td", "th"):
            pila.pop()
        pila.append((tag, j, trozo))
        i = k
        if tag in CRUDOS:
            fin = re.compile(rf"</{tag}\s*>", re.I).search(html, k)
            if fin:
                pila.pop()
                i = fin.end()
            else:
                i = n
    for t, pos, trozo in pila:
        if t not in OPCIONALES:
            errores.append(("sin cerrar", f"<{t}> abierto al final: {trozo}", linea(pos), trozo))
    for v, c in ids.items():
        if c > 1:
            errores.append(("id repetido", f'id="{v}" ×{c}', 0, f'id="{v}" sale {c} veces'))
    return errores


def pares():
    if fa and fb:
        return {Path(fb).stem: (Path(fa), Path(fb))}
    if not args:
        _salir(2, "Falta la carpeta de huella.py --guardar (o --a y --b).")
    carpeta = Path(local(args.pop(0)))
    patrones = args
    out = {}
    for f in sorted(carpeta.glob("*.a.html")):
        nombre = f.name[:-7]
        if patrones and not any(nombre == p or (p.endswith("*") and nombre.startswith(p[:-1])) for p in patrones):
            continue
        g = carpeta / f"{nombre}.b.html"
        if g.exists():
            out[nombre] = (f, g)
    if not out:
        _salir(2, f"No hay pares <página>.a.html / .b.html en {carpeta} (¿se lanzó huella.py con --guardar?).")
    return out


TIPOS = ["pegado", "repetido", "sin cerrar", "sin abrir", "autocierre", "id repetido", "anidado"]
lista_pares = pares()
res, totales = {}, {t: [0, 0, 0, 0] for t in TIPOS}   # A, B, nuevos, desaparecen
paginas_nuevas = {t: set() for t in TIPOS}
for nombre, (f, g) in lista_pares.items():
    ea = analizar(f.read_text(encoding="utf-8", errors="replace"))
    eb = analizar(g.read_text(encoding="utf-8", errors="replace"))
    ca = Counter((t, firma) for t, firma, _, _ in ea)
    cb = Counter((t, firma) for t, firma, _, _ in eb)
    nuevos_c, idos_c = cb - ca, ca - cb
    nuevos, quedan = [], Counter(nuevos_c)
    for t, firma, ln, trozo in eb:
        if quedan[(t, firma)] > 0:
            quedan[(t, firma)] -= 1
            nuevos.append({"tipo": t, "firma": firma, "linea_b": ln, "trozo": trozo})
    idos = [{"tipo": t, "firma": firma, "veces": c} for (t, firma), c in idos_c.items()]
    for t in TIPOS:
        totales[t][0] += sum(1 for x in ea if x[0] == t)
        totales[t][1] += sum(1 for x in eb if x[0] == t)
        totales[t][2] += sum(1 for x in nuevos if x["tipo"] == t)
        totales[t][3] += sum(c for (tt, _), c in idos_c.items() if tt == t)
        if any(x["tipo"] == t for x in nuevos):
            paginas_nuevas[t].add(nombre)
    res[nombre] = {"a": len(ea), "b": len(eb), "nuevos": nuevos, "desaparecen": idos}
    if todo:
        res[nombre]["todos_a"] = [list(x) for x in ea]
        res[nombre]["todos_b"] = [list(x) for x in eb]

con_nuevos = {n: r for n, r in res.items() if r["nuevos"]}
print(f"HTML bien formado: {len(res)} páginas (A antes, B después)")
print(f"{'tipo':12s} {'en A':>6s} {'en B':>6s} {'NUEVOS':>7s} {'se van':>7s}  páginas con nuevos")
for t in TIPOS:
    a, b, nu, se = totales[t]
    print(f"{t:12s} {a:6d} {b:6d} {nu:7d} {se:7d}  {len(paginas_nuevas[t])}")
print(f"páginas donde el cambio rompe algo: {len(con_nuevos)} de {len(res)}"
      + ("" if con_nuevos else " · nada nuevo (lo que haya en «en A» ya estaba antes del cambio)"))
# los nuevos, agrupados por firma (un parcial compartido sale una vez con sus páginas)
por_firma = {}
for n, r in con_nuevos.items():
    for x in r["nuevos"]:
        por_firma.setdefault((x["tipo"], x["firma"]), {"paginas": [], "ejemplo": x})["paginas"].append(n)
for (t, firma), d in sorted(por_firma.items(), key=lambda kv: (TIPOS.index(kv[0][0]), -len(kv[1]["paginas"]))):
    ej = d["ejemplo"]
    pags = sorted(set(d["paginas"]))
    print(f"  NUEVO {t}: {firma[:140]}" + (f" (×{len(d['paginas'])})" if len(d["paginas"]) > len(pags) else ""))
    print(f"      en {len(pags)} página(s): {', '.join(pags[:6])}{' …' if len(pags) > 6 else ''}"
          + (f" · línea {ej['linea_b']} de {pags[0]}.b.html" if ej["linea_b"] else ""))
    print(f"      {ej['trozo'][:150]}")
if todo:
    for n, r in res.items():
        if r.get("todos_a") or r.get("todos_b"):
            print(f"  == {n}: A {r['a']} · B {r['b']}")
            for t, firma, ln, _ in r.get("todos_b", [])[:10]:
                print(f"      B l{ln} {t}: {firma[:120]}")
if salida:
    Path(salida).write_text(json.dumps({"paginas": len(res), "totales": {t: dict(zip(["a", "b", "nuevos", "desaparecen"], v))
                                                                        for t, v in totales.items()},
                                        "con_nuevos": sorted(con_nuevos), "por_pagina": res},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
sys.exit(1 if con_nuevos else 0)
