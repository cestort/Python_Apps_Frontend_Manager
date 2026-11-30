"""Compara dos mediciones de contraste.py (antes y después) y dice qué empeoró.

Uso:
  regresiones.py antes.json despues.json [--salida informe.txt] [--json regresiones.json]

Empareja por tema, firma y COLOR. No empareja sin color a propósito: si una firma sale en dos colores (dos tintas, o
un nivel en verde y otro en rojo), quedarse con el peor de cualquiera esconde la regresión de uno detrás de un fallo
que el otro ya tenía. Pasó con un estilo de vidrio (28-11-2026): el ROJO bajó de 4,67 a 4,25 y no se vio porque el
naranja de la misma firma ya fallaba.

Saca cuatro listas:
1. REGRESIONES: cumplía antes y no cumple después (misma firma y color). Es lo que no puede pasar.
2. EMPEORA SIN CRUZAR EL MÍNIMO: baja más de 0,3 y sigue cumpliendo (aviso, no fallo).
3. COLOR CAMBIADO: la firma está en los dos lados, pero con otro color (una tinta nueva a propósito, o un cambio que
   no se declaró). Se enseñan los dos y se marca si el nuevo no cumple.
4. MISMA PIEZA, OTRA ETIQUETA: la firma del después no está en el antes, pero sí una con las mismas clases y el
   mismo texto de ejemplo con otra etiqueta (`div.tarjeta` ↔ `a.tarjeta`, `span.chip` ↔ `button.chip`): una pieza
   que pasó a enlace o a botón. Si no hay texto igual, vale la misma clase con un solo candidato por lado y alguna
   página en común. Se compara su contraste como el de cualquier pareja; si cumplía y deja de cumplir, sale también
   en REGRESIONES. Antes del 29-11-2026 caían en «solo en el antes» y «solo en el después» y no se comparaban.
5. ARREGLADAS y SIGUEN SIN LLEGAR: lo que no cumplía antes, para el informe.

Si la medición trae «por_pagina» (contraste.py desde el 29-11-2026), cada regresión dice en qué páginas baja.

Con el formato de contraste.py del 30-11-2026 lee también <medida>.apartados.json y <medida>.estado.json, y avisa:
- si las dos medidas son de VERSIONES distintas (una sin .estado.json) u OPCIONES distintas (iconos, entera, ruido,
  pasos_barrido, temas…): lo que solo mide una no es ni regresión ni arreglo;
- si un TIPO de fila (icono, borde de campo) solo viene en un lado: no se compara y sus fallos salen aparte;
- PASAN A APARTADO: firmas medidas en el antes que en el después quedaron apartadas («sin medir (fuera de la vista)»,
  «inestable», «no medible»). No son arreglos;
- páginas sin medir o a medias en cualquiera de los dos lados (.estado.json);
- las filas «a_veces» (falla en alguna de las cargas de --ruido), «barrido» (vidrio fijo) y «en_forma» llevan su marca.
--json guarda las listas en JSON (para cifras.py o para otro guion), con las filas enteras de cada lado.
Código de salida: 1 si hay alguna regresión; 3 si la comparación está incompleta (versiones u opciones distintas de
contraste.py, páginas sin medir, un tipo de fila que solo viene en un lado, firmas que pasan a apartado o que vuelven
a medirse): manda sobre el 1; 2 uso incorrecto; 0 si no.

Es la ÚNICA regresiones.py: la usan la estilista, el corrector-ux y el verificador. verificador/herramientas/
regresiones.py solo la llama (con los mismos argumentos y el mismo código de salida), para que las dos rutas que citan
las skills den lo mismo. Antes del 30-11-2026 había dos copias que divergían: la del verificador no emparejaba «misma
pieza, otra etiqueta», no contaba «solo en el antes» y no tenía --json.
"""
import json
import sys
from pathlib import Path

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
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
if {"-h", "--help"} & set(args) or len(args) < 2:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)
antes = json.loads(Path(args[0]).read_text(encoding="utf-8"))
despues = json.loads(Path(args[1]).read_text(encoding="utf-8"))
salida = Path(args[args.index("--salida") + 1]) if "--salida" in args else None
salida_json = Path(args[args.index("--json") + 1]) if "--json" in args else None


def por_clave(filas):
    return {(f["tema"], f.get("tipo", "texto"), f["firma"], f.get("color", "")): f for f in filas}


def acompanantes(ruta):
    """<medida>.apartados.json y <medida>.estado.json, si están (contraste.py desde el 30-11-2026)."""
    r = Path(ruta)
    leer = lambda f: json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    return leer(r.with_name(r.stem + ".apartados.json")), leer(r.with_name(r.stem + ".estado.json"))


lineas = []
p = lineas.append
avisos = []
ap_a, es_a = acompanantes(args[0])
ap_d, es_d = acompanantes(args[1])

# 1. ¿la misma versión de contraste.py y las mismas opciones? Si no, lo que una mide y la otra no parece un cambio
OPCIONES = ("iconos", "entera", "ruido", "pasos_barrido", "una_muestra", "temas", "variante")
if (es_a is None) != (es_d is None):
    viejo = "el antes" if es_a is None else "el después"
    avisos.append(f"AVISO: las dos medidas son de VERSIONES DISTINTAS de contraste.py: {viejo} no trae .estado.json "
                  f"(es anterior al 30-11-2026: sin iconos, sin barrido del vidrio fijo, sin apartar lo de fuera de la "
                  f"vista). Lo que solo mide la nueva no es una regresión ni un arreglo: vuelve a medir los dos lados con "
                  f"la misma versión.")
elif es_a and es_d:
    oa, od = es_a.get("opciones", {}), es_d.get("opciones", {})
    distintas = [f"{k}: {oa.get(k)!r} frente a {od.get(k)!r}" for k in OPCIONES if oa.get(k) != od.get(k)]
    if distintas:
        avisos.append("AVISO: las dos medidas se hicieron con OPCIONES DISTINTAS de contraste.py: " + "; ".join(distintas))
for lado, es in (("antes", es_a), ("después", es_d)):
    if es and (es.get("sin_medir") or es.get("parciales")):
        avisos.append(f"AVISO: en el {lado} quedaron páginas sin medir ({len(es.get('sin_medir') or [])}) o a medias "
                      f"({len(es.get('parciales') or [])}): lo de esas páginas no se compara (ver su .estado.json)")

# 2. un tipo de fila (icono, borde) que solo viene en un lado no se compara: no lo midió el otro
tipo_de = lambda f: f.get("tipo", "texto")
tipos_a, tipos_d = {tipo_de(f) for f in antes}, {tipo_de(f) for f in despues}
solo_tipo = []
for t in sorted(tipos_a ^ tipos_d):
    lado = "después" if t in tipos_d else "antes"
    filas_t = [f for f in (despues if t in tipos_d else antes) if tipo_de(f) == t]
    solo_tipo.append((t, lado, filas_t))
    avisos.append(f"AVISO: el tipo «{t}» solo viene en el {lado} ({len(filas_t)} firmas, "
                  f"{sum(not f['cumple'] for f in filas_t)} sin llegar): el otro lado no lo midió. No se compara; sus "
                  f"fallos salen aparte, abajo, y no son ni regresiones ni arreglos.")
fuera = {t for t, _, _ in solo_tipo}
A = por_clave([f for f in antes if tipo_de(f) not in fuera])
D = por_clave([f for f in despues if tipo_de(f) not in fuera])
sin_color = lambda k: k[:3]
for a in avisos:
    p(a)


def clave_ap(x):
    return (x["tema"], x.get("tipo", "texto"), x["firma"], x.get("color", ""))


# 3. lo apartado (ni cumple ni falla): lo medido en un lado que en el otro quedó apartado NO es un arreglo
AP_A = {clave_ap(x): x for x in (ap_a or [])}
AP_D = {clave_ap(x): x for x in (ap_d or [])}
pasan_a_apartado = [(k, A[k], AP_D[k]) for k in A if k not in D and k in AP_D]
vuelven_a_medirse = [(k, AP_A[k], D[k]) for k in D if k not in A and k in AP_A]


def marcas(f):
    m = []
    if f.get("a_veces"):
        m.append("falla a veces" if not f.get("cumple") else "a veces")
    if f.get("barrido"):
        m.append(f"barrido {f['barrido']}")
    if f.get("en_forma"):
        m.append("en forma")
    return f"  [{'; '.join(m)}]" if m else ""

# las dos mediciones tienen que cubrir las mismas páginas: si no, el «peor» de cada lado sale de páginas distintas y
# aparecen regresiones y arreglos que no existen
pag_a = {n for f in antes for n in f.get("paginas", [])}
pag_d = {n for f in despues for n in f.get("paginas", [])}
if pag_a != pag_d:
    p(f"AVISO: no se midieron las mismas páginas ({len(pag_a)} antes, {len(pag_d)} después, "
      f"{len(pag_a & pag_d)} en común). Las cifras no son comparables: vuelve a medir con los mismos patrones.")
    for n in sorted(pag_a - pag_d)[:8]:
        p(f"  solo en el antes: {n}")
    for n in sorted(pag_d - pag_a)[:8]:
        p(f"  solo en el después: {n}")


def paginas_que_bajan(a, d):
    pa, pd = a.get("por_pagina") or {}, d.get("por_pagina") or {}
    bajan = [(n, pa[n], pd[n]) for n in pd if n in pa and pd[n] < d["minimo"] <= pa[n]]
    return ", ".join(f"{n} {x}→{y}" for n, x, y in sorted(bajan, key=lambda t: t[2])[:6])


regresiones, empeoran, arregladas, siguen = [], [], [], []
for k, d in D.items():
    a = A.get(k)
    if not a:
        continue
    if a["cumple"] and not d["cumple"]:
        regresiones.append((k, a, d))
    elif d["cumple"] and a["peor"] - d["peor"] > 0.3:
        empeoran.append((k, a, d))
    elif not a["cumple"] and d["cumple"]:
        arregladas.append((k, a, d))
    elif not a["cumple"] and not d["cumple"]:
        siguen.append((k, a, d))

# firmas cuyo color cambia: en los dos lados, pero sin pareja de color
claves_a = {}
for k in A:
    claves_a.setdefault(sin_color(k), []).append(k)
cambiadas = []
for k, d in D.items():
    if k in A or sin_color(k) not in claves_a:
        continue
    previas = [A[x] for x in claves_a[sin_color(k)] if (x[0], x[1], x[2], x[3]) not in D]
    if previas:
        cambiadas.append((k, previas, d))

# misma pieza, otra etiqueta: firmas del después sin pareja ni por color, con las mismas clases y el mismo texto que
# una firma del antes que tampoco tiene pareja
def partes(firma):
    sup, _, el = firma.rpartition(" › ")
    etiqueta, _, clases = el.partition(".")
    return sup, etiqueta, clases


sin_pareja_d = [k for k in D if k not in A and sin_color(k) not in claves_a]
claves_d_sin_color = {sin_color(k) for k in D}
sin_pareja_a = [k for k in A if sin_color(k) not in claves_d_sin_color]
otra_etiqueta, usadas = [], set()
for k in sin_pareja_d:
    d = D[k]
    sd, ed, cd = partes(k[2])

    def candidatas(con_texto):
        return [x for x in sin_pareja_a if x not in usadas and x[0] == k[0] and x[1] == k[1]
                and partes(x[2])[0] == sd and partes(x[2])[2] == cd and partes(x[2])[1] != ed
                and (not con_texto or A[x].get("ejemplo", "") == d.get("ejemplo", ""))]
    cand = candidatas(True)
    # con el mismo texto, se prefiere el mismo color
    cand = [x for x in cand if x[3] == k[3]] or cand
    como = "misma clase y mismo texto"
    if len(cand) != 1 and cd:
        otras = [x for x in candidatas(False)
                 if set(A[x].get("paginas", [])) & set(d.get("paginas", []))]
        hermanas_d = [y for y in sin_pareja_d if y[0] == k[0] and y[1] == k[1] and partes(y[2])[0] == sd
                      and partes(y[2])[2] == cd]
        if len(otras) == 1 and len(hermanas_d) == 1:
            cand, como = otras, "misma clase, un solo candidato y páginas en común"
        else:
            cand = []
    if len(cand) == 1:
        x = cand[0]
        usadas.add(x)
        otra_etiqueta.append((k, x, A[x], d, como))
        if A[x]["cumple"] and not d["cumple"]:
            regresiones.append((k, A[x], d))
        elif d["cumple"] and A[x]["peor"] - d["peor"] > 0.3:
            empeoran.append((k, A[x], d))
        elif not A[x]["cumple"] and d["cumple"]:
            arregladas.append((k, A[x], d))
        elif not A[x]["cumple"] and not d["cumple"]:
            siguen.append((k, A[x], d))
emparejadas_etiqueta = {k for k, *_ in otra_etiqueta} | {x for _, x, *_ in otra_etiqueta}
de_etiqueta = {k: x for k, x, *_ in otra_etiqueta}

fmt = lambda k: f"{k[0]:6} {k[2]}  {k[3]}" + (f"  (misma pieza, otra etiqueta: era {de_etiqueta[k][2].rpartition(' › ')[2]})"
                                             if k in de_etiqueta else "")
p(f"REGRESIONES (cumplía y deja de cumplir, misma firma y color): {len(regresiones)}")
for k, a, d in sorted(regresiones, key=lambda t: t[2]["peor"]):
    donde = paginas_que_bajan(a, d)
    p(f"  {fmt(k)}  {a['peor']} → {d['peor']} (mínimo {d['minimo']})" + (f"  en: {donde}" if donde else "") + marcas(d))
p(f"EMPEORA MÁS DE 0,3 SIN CRUZAR EL MÍNIMO: {len(empeoran)}")
for k, a, d in sorted(empeoran, key=lambda t: t[1]["peor"] - t[2]["peor"], reverse=True):
    p(f"  {fmt(k)}  {a['peor']} → {d['peor']}")
p(f"COLOR CAMBIADO (declararlo: ¿tinta nueva a propósito?): {len(cambiadas)}")
for k, previas, d in cambiadas:
    marca = "" if d["cumple"] else "   ← NO CUMPLE"
    p(f"  {k[0]:6} {k[2]}  antes {', '.join(x['color'] + ' ' + str(x['peor']) for x in previas)}"
      f"  →  {k[3]} {d['peor']}{marca}")
p(f"MISMA PIEZA, OTRA ETIQUETA (emparejadas por clase y texto): {len(otra_etiqueta)}")
for k, x, a, d, como in otra_etiqueta:
    marca = "   ← NO CUMPLE" if not d["cumple"] else ""
    color = f"  {k[3]}" if x[3] == k[3] else f"  {x[3]} → {k[3]}"
    p(f"  {k[0]:6} {x[2].rpartition(' › ')[2]} → {k[2].rpartition(' › ')[2]}{color}  {a['peor']} → {d['peor']}"
      f"  «{d.get('ejemplo', '')}» ({como}){marca}")
p(f"ARREGLADAS: {len(arregladas)}")
for k, a, d in arregladas:
    p(f"  {fmt(k)}  {a['peor']} → {d['peor']}")
p(f"SIGUEN SIN LLEGAR (ya fallaban): {len(siguen)}")
for k, a, d in sorted(siguen, key=lambda t: t[2]["peor"]):
    p(f"  {fmt(k)}  {a['peor']} → {d['peor']}" + marcas(d))
ya_explicadas = {k for k, *_ in vuelven_a_medirse}
solo_d = [k for k in D if k not in A and sin_color(k) not in claves_a and k not in emparejadas_etiqueta
          and k not in ya_explicadas]
p(f"SOLO EN EL DESPUÉS (páginas o piezas nuevas en la medición): {len(solo_d)}, "
  f"de ellas sin llegar: {sum(not D[k]['cumple'] for k in solo_d)}")
for k in solo_d:
    if not D[k]["cumple"]:
        p(f"  {fmt(k)}  {D[k]['peor']}" + marcas(D[k]))
apartadas = {k for k, *_ in pasan_a_apartado}
solo_a = [k for k in A if sin_color(k) not in claves_d_sin_color and k not in emparejadas_etiqueta
          and k not in apartadas]
p(f"SOLO EN EL ANTES (piezas que ya no se miden): {len(solo_a)}, de ellas sin llegar: "
  f"{sum(not A[k]['cumple'] for k in solo_a)}")
p(f"PASAN A APARTADO EN EL DESPUÉS (medidas antes; ahora ni cumplen ni fallan: NO son arreglos): {len(pasan_a_apartado)}, "
  f"de ellas no llegaban antes: {sum(not a['cumple'] for _, a, _ in pasan_a_apartado)}")
for k, a, x in pasan_a_apartado[:15]:
    p(f"  {fmt(k)}  {a['peor']} → «{x.get('categoria')}» ({x.get('motivo', '')[:60]})")
if vuelven_a_medirse:
    p(f"APARTADAS EN EL ANTES Y MEDIDAS EN EL DESPUÉS (no se pueden comparar): {len(vuelven_a_medirse)}, de ellas sin "
      f"llegar: {sum(not d['cumple'] for _, _, d in vuelven_a_medirse)}")
    for k, x, d in vuelven_a_medirse:
        if not d["cumple"]:
            p(f"  {fmt(k)}  «{x.get('categoria')}» → {d['peor']}" + marcas(d))
for t, lado, filas_t in solo_tipo:
    malas = [f for f in filas_t if not f["cumple"]]
    p(f"TIPO «{t}» SOLO EN EL {lado.upper()} (no se compara): {len(filas_t)} firmas, sin llegar: {len(malas)}")
    for f in sorted(malas, key=lambda f: f["peor"])[:15]:
        p(f"  {f['tema']:6} {f['firma']}  {f.get('color', '')}  {f['peor']} (mínimo {f['minimo']})" + marcas(f))
for lado, ap in (("antes", ap_a), ("después", ap_d)):
    if ap:
        por_cat = {}
        for x in ap:
            por_cat[x.get("categoria", "?")] = por_cat.get(x.get("categoria", "?"), 0) + x.get("casos", 1)
        p(f"APARTADO en el {lado} (ni cumple ni falla; casos por categoría): "
          + ", ".join(f"{c} {n}" for c, n in sorted(por_cat.items())))
    elif ap is None:
        p(f"APARTADO en el {lado}: sin .apartados.json (medida anterior al 29-11-2026 o sin él al lado)")

texto = "\n".join(lineas)
print(texto)
if salida:
    salida.write_text(texto + "\n", encoding="utf-8")
if salida_json:
    tri = lambda lista: [{"antes": a, "despues": d} for _, a, d in lista]
    salida_json.write_text(json.dumps({
        "regresiones": tri(regresiones), "empeoran": tri(empeoran), "arregladas": tri(arregladas), "siguen": tri(siguen),
        "color_cambiado": [{"antes": previas, "despues": d} for _, previas, d in cambiadas],
        "otra_etiqueta": [{"antes": a, "despues": d, "como": como} for _, _, a, d, como in otra_etiqueta],
        "solo_despues": [D[k] for k in solo_d], "solo_antes": [A[k] for k in solo_a],
        "mismas_paginas": pag_a == pag_d, "avisos": avisos,
        "pasan_a_apartado": [{"antes": a, "apartado_despues": x} for _, a, x in pasan_a_apartado],
        "apartadas_antes_medidas_despues": [{"apartado_antes": x, "despues": d} for _, x, d in vuelven_a_medirse],
        "tipo_solo_en_un_lado": [{"tipo": t, "lado": lado, "filas": f} for t, lado, f in solo_tipo],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
_incompleta = [a for a in avisos if "VERSIONES DISTINTAS" in a or "OPCIONES DISTINTAS" in a or "páginas sin medir" in a]
if _incompleta or solo_tipo or pasan_a_apartado or vuelven_a_medirse:
    print("Código de salida 3: la comparación está incompleta (versiones u opciones distintas, páginas sin medir, un "
          "tipo que solo viene en un lado o firmas que pasan a apartado o vuelven a medirse): lo de ahí no es ni "
          "regresión ni arreglo.", flush=True)
    sys.exit(3)
sys.exit(1 if regresiones else 0)
