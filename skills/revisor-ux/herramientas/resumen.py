"""Las cifras del informe a partir de las salidas de auditar.py, en markdown para pegar tal cual. Nada se cuenta a mano.

Uso:
  resumen.py salida.json [--salida resumen.md] [--adaptador a.py] [--firmas [N]]
  resumen.py --comparar antes.json despues.json [--salida comparacion.md] [--solo-cambios]
             [--desglose [N]] [--tsv desglose.tsv] [--sin-detalle] [--dom --adaptador a.py] [--tope S]
  resumen.py --help

Sin --comparar, por regla y por parte (cada ámbito del adaptador y, aparte, cada zona: las maquetas del manual o las
vistas previas de otro medio no se suman a su ámbito):
  casos, pantallas, firmas y no evaluables; una fila de total por regla;
  los no evaluables por motivo;
  los recuentos globales: T1 (tamaños, decimales, menores de 11 px) por ámbito y por zona; E2 (espacios fuera de la
  escala) y E6 (radios distintos), también por ámbito si la medición lo trae;
  lo exento por aria-hidden o inert, lo exceptuado por el adaptador, las páginas fallidas y el texto sin medir.
  --adaptador   lee del adaptador las URL (paginas()) y las plantillas (plantilla_de_pagina()). Las páginas que solo
                cambian en el «#» de la URL pintan lo mismo: la tabla da además «URL distintas» y «Casos sin repetir»
                (por URL, firma y zona, el máximo de sus páginas, no la suma); con plantillas, «Plantillas» y «Casos
                sin repetir por plantilla». Lista también los grupos.
  --firmas N    desglose de firmas por regla y parte (las N con más casos, 8 por defecto; 0 = todas): casos, pantallas,
                un ejemplo y hasta 4 páginas.
  Si la medición dice MOVIL=False, las reglas @movil van a una tabla aparte, «no aplica», y no se suman.

Con --comparar, por regla y parte: antes, después y qué pasa con cada caso que desaparece:
  arreglado               desaparece y no hay otra explicación;
  deja de evaluarse       en su sitio (misma página, zona y firma, o misma página y zona) aparece un no evaluable;
  cambia de zona o parte  la misma página y firma lo tienen en otra zona (o el ámbito cambió): sale de una fila y
                          llega a otra; no es arreglo ni nuevo;
  firma renombrada        misma página, zona y regla, otra firma con el mismo detalle (con el .detalle.jsonl) o, sin él,
                          la misma etiqueta HTML;
  pasa a exento           aria-hidden o inert lo sacan de las reglas de lector de pantalla y teclado. Con sitio si la
                          medición lo da (ver «contrato»); si no, por regla y sin sitio (la subida de
                          exentos_aria_hidden_inert), y los arreglados de esa regla salen como «≤ N»;
  cambia de regla         el mismo elemento sale en otra regla (B10 → B10b_clic_delegado): no es arreglo;
  cambia a aviso          un B10 (o B10b de una v3 anterior) que el medidor pasa al canal de avisos (B10b, B10c): no
                          es arreglo. Los avisos no son hallazgos: se listan aparte y no suman;
  etiqueta oculta         un caso de F1/F1c/F1d/F1e que pasa a F1b (etiqueta no visible) en el mismo campo, o que el
                          medidor marca con etiqueta_no_visible=true;
  no medida               la página falta o falló en una de las dos mediciones, o la regla no se midió en una de ellas
                          («no_aplica», MOVIL=False): esos casos no se comparan.
  --desglose N  añade el reparto por regla, página, zona y firma (lo que no persiste), las N primeras filas (40 por
                defecto; 0 = todas). --tsv escribe el reparto entero en un fichero de texto con tabuladores.
  --dom         abre en el navegador las páginas del después (adaptador, servidor en marcha) y mira si los
                elementos de los casos que «se arreglan» en las reglas de lector de pantalla y teclado siguen ahí
                dentro de aria-hidden o inert (pasa a exento), o, en F1, con una etiqueta que no se ve (etiqueta
                oculta). Necesita Playwright. --tope S: tope de segundos de esa comprobación (300).
  --sin-detalle no lee los .detalle.jsonl (que se buscan solos junto a cada JSON).

Contrato con auditar.py v3 y medir.js (bloque B1; lo que falte se deduce como se puede y la salida lo dice):
  - salida.detalle.jsonl (los casos), salida.exentos.jsonl (los exentos) y salida.avisos.jsonl (los avisos, con
    «aviso»: true), con --detalle (completos con --detalle-max 0). Se leen solos si están junto al JSON. Cada línea lleva:
      «selector», «texto» (sin aria-label, para que no cambie al ponerle nombre) e «id_elemento» = selector + " | " +
      texto: empareja el mismo elemento aunque cambie de zona, de firma o de regla; de respaldo, (página, firma, texto).
      Si los selectores de los dos lados tienen formatos distintos (nth-child frente a nth-of-type: versiones de
      medir.js distintas), los id no casan: se avisa y se usa solo el respaldo;
      «exento»: null en el detalle; en exentos.jsonl "aria-hidden", "inert" o "búsqueda";
      «etiqueta_no_visible»: true en F1b (tiene nombre, pero la etiqueta no se ve), false en F1/F1c/F1d/F1e;
      otros que no se usan aquí: «fuente_nombre», «origen_clic», «control_dentro», «dialogo».
  - en el JSON (version 3): «matriz.exentos» = [[regla, página, zona, firma, motivo, n], ...] (exentos con sitio) y
    «exentos_por_motivo»; «no_aplica» (reglas que no se midieron); «paginas_no_listas» y «sin_medir_por_tope» (que
    también va en «fallidas»). «matriz.casos» y «matriz.no_evaluables» no cambian. «matriz.avisos» = [[regla, página,
    zona, firma, n], ...] y «avisos» (B10b_clic_delegado, B10c_clic_con_control_dentro): fuera de los hallazgos.
    «medidas» = {hechas, total}: si hechas < total, la medición está incompleta (auditar.py sale con 3 si venció el tope
    global y con 4 si el servidor reutilizado no llegó a «listo») y se avisa. «animaciones_congeladas» va a las notas y,
    si las páginas con animaciones infinitas pausadas difieren entre los dos lados, a los avisos. «lista.remedida» no
    se usa.
  - Se aceptan también «etiqueta_visible»=false (sentido contrario), «exentos_por_pagina» = {página: {regla: n}},
    «espacios_por_ambito» = {ámbito: {"en_escala": n, "fuera": {valor: n}}}, «radios_por_ambito» = {ámbito: {radio: n}}
    (E2 y E6 por ámbito; auditar.py v3 todavía no los da) y «urls»/«plantillas» = {página: ...} si no hay --adaptador.
  Un campo de más en las filas de «matriz» se ignora. Las salidas de la versión 2 (sin nada de esto) se comparan con las
  de la 3: lo que una no mide va a «no medida».

Las salidas anteriores a la versión 2 de auditar.py (sin «matriz») se leen con lo que tienen: sin firmas por parte ni
no evaluables, y la tabla lo dice.

Códigos de salida. Sin --comparar: 0 medición completa y sin casos; 1 hay casos; 3 la medición está incompleta
(páginas fallidas o medidas sin hacer). Con --comparar: 0 nada nuevo; 1 hay casos nuevos; 3 algo no se pudo comparar
(una medición incompleta o anterior a la versión 2, casos que dejan de evaluarse o que caen en «no medida»): manda
sobre el 1. 2 uso incorrecto. Los códigos 3 y 4 de auditar.py no se ven aquí; sus huellas (fallidas, medidas), sí.
"""
import json
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from pathlib import Path

SOLO_AT = re.compile(r"^(F1[b-e]?|B2b|N8|B10)_")
SOLO_PUNTERO = re.compile(r"^(B3|F15)_")
F1_SIN_ETIQUETA = ("F1_campo_sin_etiqueta", "F1c_solo_ejemplo", "F1d_etiqueta_sin_for", "F1e_casilla_sin_nombre")
F1_OCULTA = "F1b_etiqueta_no_visible"
CAMBIO_DE_REGLA = {"B10_clic_sin_teclado": "B10b_clic_delegado"}
REGLAS_NUEVAS_DEL_MEDIDOR = {"B10b_clic_delegado", "B10c_clic_con_control_dentro"}
A_AVISO = {"B10_clic_sin_teclado", "B10b_clic_delegado", "B10c_clic_con_control_dentro"}   # pueden pasar a «avisos» (v3 final)      # las que añadió auditar.py v3


def _base_regla(r):
    return r.split("@", 1)[0]


def _es_movil(r):
    return r.endswith("@movil")


def cargar(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def cargar_detalle(ruta_json):
    """El .detalle.jsonl junto al JSON (auditar.py --detalle), o None."""
    p = Path(ruta_json)
    d = p.with_suffix(".detalle.jsonl")
    if not d.exists():
        return None
    out = []
    for fichero in (d, p.with_suffix(".exentos.jsonl"), p.with_suffix(".avisos.jsonl")):   # v3: exentos y avisos aparte
        if not fichero.exists():
            continue
        with open(fichero, encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if linea:
                    try:
                        out.append(json.loads(linea))
                    except ValueError:
                        continue
    return out


def _oculta(c):
    """El campo tiene etiqueta (o nombre) pero no se ve: etiqueta_no_visible=true (auditar.py v3) o etiqueta_visible=false."""
    return c.get("etiqueta_no_visible") is True or c.get("etiqueta_visible") is False


def _pagina_a_ambito(datos):
    amb = datos.get("ambitos") or {}
    return {p: a for a, ps in amb.items() for p in ps}


def _parte(datos, mapa, pagina, zona):
    """Cada caso cae en su zona si la tiene (va aparte); si no, en el ámbito de su página."""
    if zona:
        return "zona: " + zona
    return mapa.get(pagina) or ("todo" if not datos.get("ambitos") else "resto")


def _matriz(datos):
    """[(regla, página, zona, firma, n)] y [(regla, página, zona, firma, motivo, n)]. Con salidas antiguas, por página.
    Un elemento de más al final de cada fila (lo puede añadir auditar.py) se ignora."""
    m = datos.get("matriz")
    if m:
        casos = [(x[0], x[1], x[2] or "", x[3], x[4]) for x in m["casos"]]
        ne = [(x[0], x[1], x[2] or "", x[3], x[4], x[5]) for x in m.get("no_evaluables", [])]
        return casos, ne, True
    casos = [(r, p, "", "", n) for p, c in datos.get("por_pagina", {}).items() for r, n in c.items()]
    return casos, [], False


def _orden_partes(partes):
    return sorted(partes, key=lambda x: (x.startswith("zona: "), x not in ("resto", "todo"), x))


def _n(x):
    """Millares con espacio, como en los informes («1 240»)."""
    return f"{x:,}".replace(",", " ") if isinstance(x, int) else str(x)


def _es_decimal(t):
    try:
        return float(t) != int(float(t))
    except ValueError:
        return False


def _valor_px(r):
    m = re.match(r"[\d.]+", r)
    return float(m.group()) if m else 0.0


def _radio_cuenta(r):
    """Sin píldoras (radio enorme) ni círculos (%)."""
    if "%" in r:
        return False
    m = re.match(r"([\d.]+)px", r)
    return bool(m) and float(m.group(1)) < 100


def _mayus(s):
    """Primera letra en mayúscula sin tocar el resto (capitalize() pondría «css» en minúsculas)."""
    return s[:1].upper() + s[1:]


def _celda(s):
    return str(s).replace("|", "/").replace("\n", " ")


# ---------------------------------------------------------------- adaptador: URL y plantillas

def info_adaptador(ruta):
    """{página: url sin host} y {página: plantilla} del adaptador (no arranca nada)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("adaptador_resumen", Path(ruta).resolve())
    ad = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ad)
    urls, plantillas = {}, {}
    for nombre, url in ad.paginas([]):
        urls[nombre] = url
        if hasattr(ad, "plantilla_de_pagina"):
            try:
                p = ad.plantilla_de_pagina(nombre)
            except Exception:  # noqa: BLE001
                p = None
            if p:
                plantillas[nombre] = p
    return urls, plantillas, ad


def _sin_almohadilla(url):
    u = urllib.parse.urlsplit(url)
    return u.path + (("?" + u.query) if u.query else "")


# ---------------------------------------------------------------- una medición

def _tabla_regla(filas, reglas, completo, extra_cols):
    L = []
    for r in reglas:
        partes = [p for (rr, p) in filas if rr == r and p != "**total**"]
        orden = _orden_partes(partes) + (["**total**"] if len(partes) > 1 else [])
        for parte in orden:
            d = filas[(r, parte)]
            firmas = len(d["firmas"]) if completo else "—"
            nev = f"{_n(d['ne'])} ({len(d['ne_paginas'])})" if d["ne"] else "0"
            extra = ""
            if "url" in extra_cols:
                extra += f" {len(d['urls'])} | {_n(sum(d['por_url'].values()))} |"
            if "plantilla" in extra_cols:
                extra += f" {len(d['plantillas'])} | {_n(sum(d['por_plantilla'].values()))} |"
            L.append(f"| {r} | {parte} | {_n(d['casos'])} | {len(d['paginas'])} |{extra} {firmas} | {nev} |")
    return L


def tabla_md(datos, titulo=None, urls=None, plantillas=None, firmas_top=None):
    mapa = _pagina_a_ambito(datos)
    casos, ne, completo = _matriz(datos)
    urls = urls if urls is not None else (datos.get("urls") or {})
    plantillas = plantillas if plantillas is not None else (datos.get("plantillas") or {})
    url_de = {p: _sin_almohadilla(u) for p, u in urls.items()}
    no_movil = datos.get("movil") is False

    def nueva():
        return {"casos": 0, "paginas": set(), "firmas": set(), "ne": 0, "ne_paginas": set(), "urls": set(),
                "plantillas": set(), "max_url": Counter(), "max_pl": Counter(), "por_url": Counter(),
                "por_plantilla": Counter()}
    filas = defaultdict(nueva)
    por_firma = defaultdict(lambda: {"n": 0, "paginas": Counter()})
    for r, p, z, f, n in casos:
        for parte in (_parte(datos, mapa, p, z), "**total**"):
            d = filas[(r, parte)]
            d["casos"] += n
            d["paginas"].add(p)
            d["firmas"].add(f)
            u = url_de.get(p, "pág:" + p)
            d["urls"].add(u)
            k = (u, z, f)
            d["por_url"][k] = max(d["por_url"][k], n)
            pl = plantillas.get(p) or ("pág:" + p)
            d["plantillas"].add(pl)
            k2 = (pl, z, f)
            d["por_plantilla"][k2] = max(d["por_plantilla"][k2], n)
        pf = por_firma[(r, _parte(datos, mapa, p, z), f)]
        pf["n"] += n
        pf["paginas"][p] += n
    motivos = defaultdict(lambda: {"n": 0, "paginas": set(), "firmas": Counter()})
    for r, p, z, f, m, n in ne:
        for parte in (_parte(datos, mapa, p, z), "**total**"):
            d = filas[(r, parte)]
            d["ne"] += n
            d["ne_paginas"].add(p)
        mo = motivos[(r, m)]
        mo["n"] += n
        mo["paginas"].add(p)
        mo["firmas"][f] += n
    todas = sorted({r for r, _ in filas})
    reglas = [r for r in todas if not (no_movil and _es_movil(r))]
    movil_fuera = [r for r in todas if no_movil and _es_movil(r)]
    # grupos de páginas con la misma URL (solo cambia el «#») y con la misma plantilla
    grupos_url = defaultdict(list)
    for p in datos.get("lista_paginas", []):
        if p in url_de:
            grupos_url[url_de[p]].append(p)
    grupos_url = {u: ps for u, ps in grupos_url.items() if len(ps) > 1}
    grupos_pl = defaultdict(list)
    for p in datos.get("lista_paginas", []):
        if p in plantillas:
            grupos_pl[plantillas[p]].append(p)
    grupos_pl = {u: ps for u, ps in grupos_pl.items() if len(ps) > 1}
    extra_cols = (["url"] if grupos_url else []) + (["plantilla"] if plantillas else [])

    L = [f"## {titulo or 'Medición'}", "",
         f"Medición del {datos.get('fecha', '?')} · {datos.get('paginas', '?')} páginas · temas {', '.join(datos.get('temas', []))}"
         + (f" · variante CSS `{datos['variante_css']}`" if datos.get("variante_css") else "")
         + (f" · reloj {datos['reloj']}" if datos.get("reloj") else "")
         + {True: " · MOVIL=True", False: " · MOVIL=False", None: " · MOVIL sin declarar"}[datos.get("movil")], ""]
    if not completo:
        L += ["> Salida anterior a la versión 2 de auditar.py: sin firmas por parte, sin zonas y sin no evaluables. "
              "Vuelve a medir para tenerlos.", ""]
    L += ["«Parte» es el ámbito de la página (los del adaptador; «resto» es lo que no está en ninguno) o, si el caso cae "
          "en una zona del adaptador, esa zona, que no se suma a su ámbito. «No evaluables»: casos que la regla no pudo "
          "juzgar; no cumplen ni fallan."]
    cab = "| Regla | Parte | Casos | Pantallas |"
    sep = "|---|---|---:|---:|"
    if "url" in extra_cols:
        L[-1] += (" «URL distintas» cuenta las páginas que solo cambian en el «#» como una; «Casos sin repetir» suma, "
                  "por URL, firma y zona, el máximo de sus páginas: es lo que hay que arreglar.")
        cab += " URL distintas | Casos sin repetir |"
        sep += "---:|---:|"
    if "plantilla" in extra_cols:
        L[-1] += (" «Plantillas» y «Casos sin repetir por plantilla» hacen lo mismo con la plantilla que pinta cada "
                  "página (del adaptador): una plantilla con varios estados cuenta una vez.")
        cab += " Plantillas | Casos sin repetir por plantilla |"
        sep += "---:|---:|"
    L += ["", cab + " Firmas | No evaluables (pantallas) |", sep + "---:|---:|"]
    L += _tabla_regla(filas, reglas, completo, extra_cols)
    if movil_fuera:
        L += ["", "### No aplica: reglas a 390 px con MOVIL=False", "",
              "El adaptador dice que la aplicación no se usa en móvil (MOVIL=False). Estas filas se midieron, pero no son "
              "hallazgos ni se suman a nada.", "",
              cab + " Firmas | No evaluables (pantallas) |", sep + "---:|---:|"]
        L += _tabla_regla(filas, movil_fuera, completo, extra_cols)
    elif datos.get("movil") is None and any(_es_movil(r) for r in todas):
        L += ["", "> El adaptador no dice si la aplicación se usa en móvil (MOVIL): la prioridad de las filas @movil la "
                  "decides tú."]
    if grupos_url:
        L += ["", "### Páginas con la misma URL (solo cambia el «#»)", "",
              "| URL | Páginas |", "|---|---|"]
        for u, ps in sorted(grupos_url.items(), key=lambda x: -len(x[1])):
            L.append(f"| `{_celda(u)}` | {len(ps)}: {', '.join(ps[:8])}{' …' if len(ps) > 8 else ''} |")
    if grupos_pl:
        L += ["", "### Páginas que pinta la misma plantilla", "", "| Plantilla | Páginas |", "|---|---|"]
        for u, ps in sorted(grupos_pl.items(), key=lambda x: -len(x[1]))[:30]:
            L.append(f"| `{_celda(u)}` | {len(ps)}: {', '.join(ps[:6])}{' …' if len(ps) > 6 else ''} |")
        if len(grupos_pl) > 30:
            L.append(f"| … | {len(grupos_pl) - 30} plantillas más |")
    av = (datos.get("matriz") or {}).get("avisos") or []
    if av:
        por = defaultdict(lambda: {"n": 0, "paginas": set(), "firmas": Counter()})
        for x in av:
            d = por[(x[0], _parte(datos, mapa, x[1], x[2] or ""))]
            d["n"] += x[-1]
            d["paginas"].add(x[1])
            d["firmas"][x[3]] += x[-1]
        L += ["", "### Avisos (no son hallazgos ni suman)", "",
              "Lo que el medidor pide mirar a mano (clic delegado, fila clicable con un control dentro).", "",
              "| Regla | Parte | Avisos | Pantallas | Firma más frecuente |", "|---|---|---:|---:|---|"]
        for (r, parte), d in sorted(por.items()):
            f, k = d["firmas"].most_common(1)[0]
            L.append(f"| {r} | {parte} | {_n(d['n'])} | {len(d['paginas'])} | `{_celda(f)}` ({k}) |")
    if motivos:
        L += ["", "### No evaluables por motivo", "", "| Regla | Motivo | Casos | Pantallas | Firma más frecuente |",
              "|---|---|---:|---:|---|"]
        for (r, m), d in sorted(motivos.items(), key=lambda x: (x[0][0], -x[1]["n"])):
            f, k = d["firmas"].most_common(1)[0]
            L.append(f"| {r} | {_celda(m)} | {_n(d['n'])} | {len(d['paginas'])} | `{_celda(f)}` ({k}) |")
    # firmas por regla y parte
    if firmas_top is not None and completo:
        ejemplos = {}
        for r, d in (datos.get("reglas") or {}).items():
            for x in d.get("firmas", []):
                ejemplos[(r, x.get("firma"))] = x.get("ejemplo", "")
        L += ["", "### Firmas por regla y parte", "",
              f"Las {firmas_top if firmas_top else 'todas las'} firmas con más casos de cada regla en cada parte. "
              "«Ejemplo» es el primero que vio el medidor (de cualquier parte).", "",
              "| Regla | Parte | Firma | Casos | Pantallas | Ejemplo | Páginas |", "|---|---|---|---:|---:|---|---|"]
        por_rp = defaultdict(list)
        for (r, parte, f), d in por_firma.items():
            por_rp[(r, parte)].append((f, d))
        for r in reglas + movil_fuera:
            partes = _orden_partes([p for (rr, p) in por_rp if rr == r])
            for parte in partes:
                lista = sorted(por_rp[(r, parte)], key=lambda x: -x[1]["n"])
                tot = len(lista)
                for f, d in (lista[:firmas_top] if firmas_top else lista):
                    pags = ", ".join(p for p, _ in d["paginas"].most_common(4)) + (" …" if len(d["paginas"]) > 4 else "")
                    L.append(f"| {r} | {parte} | `{_celda(f)}` | {_n(d['n'])} | {len(d['paginas'])} | "
                             f"{_celda(ejemplos.get((r, f), ''))[:70]} | {pags} |")
                if firmas_top and tot > firmas_top:
                    resto = sum(d["n"] for _, d in lista[firmas_top:])
                    L.append(f"| {r} | {parte} | … {tot - firmas_top} firmas más | {_n(resto)} | | | |")
    # recuentos globales: T1, E2, E6
    tam = datos.get("tamanos", {})
    dec = {t: n for t, n in tam.items() if _es_decimal(t)}
    menores = {t: n for t, n in tam.items() if float(t) < 11}
    esp = datos.get("espacios", {})
    fuera = sum(esp.get("fuera", {}).values())
    en = esp.get("en_escala", 0)
    radios = [r for r in datos.get("radios", {}) if _radio_cuenta(r)]
    L += ["", "### Recuentos globales (tema principal, 1440 px)", "",
          "| Recuento | Valor | Detalle |", "|---|---:|---|",
          f"| T1 tamaños de letra distintos | {len(tam)} | más de 8 es hallazgo |",
          f"| T1 tamaños con decimales | {len(dec)} | los usan {_n(sum(dec.values()))} textos: "
          + ", ".join(f"{t} px ({n})" for t, n in sorted(dec.items(), key=lambda x: float(x[0]))[:20])
          + (" …" if len(dec) > 20 else "") + " |",
          f"| T1 tamaños por debajo de 11 px | {len(menores)} | los usan {_n(sum(menores.values()))} textos |",
          f"| E2 espacios fuera de la escala de 4 | {_n(fuera)} de {_n(fuera + en)} | "
          f"{(100 * fuera / (fuera + en)):.1f} % (hallazgo si pasa del 10 %) |" if fuera + en else "| E2 espacios | 0 | |",
          f"| E6 radios distintos | {len(radios)} | sin píldoras ni círculos: {', '.join(sorted(radios, key=_valor_px)[:12])} |"]
    tpa = datos.get("tamanos_por_ambito") or {}
    epa = datos.get("espacios_por_ambito") or {}
    rpa = datos.get("radios_por_ambito") or {}
    if len(tpa) > 1 and not (epa or rpa):
        L += ["", "| Ámbito (T1) | Tamaños distintos | Con decimales | Textos con decimales |", "|---|---:|---:|---:|"]
        for a in _orden_partes(list(tpa)):
            t = tpa[a]
            d = {k: v for k, v in t.items() if _es_decimal(k)}
            L.append(f"| {a} | {len(t)} | {len(d)} | {_n(sum(d.values()))} |")
    elif epa or rpa:
        partes = _orden_partes(list(set(tpa) | set(epa) | set(rpa)))
        L += ["", "| Ámbito o zona | T1 tamaños distintos | T1 con decimales | T1 textos con decimales | "
                  "E2 fuera de la escala | E6 radios distintos |", "|---|---:|---:|---:|---:|---:|"]
        for a in partes:
            t = tpa.get(a, {})
            d = {k: v for k, v in t.items() if _es_decimal(k)}
            e = epa.get(a)
            if e:
                fu = sum((e.get("fuera") or {}).values())
                tot = fu + e.get("en_escala", 0)
                e2 = f"{_n(fu)} de {_n(tot)} ({100 * fu / tot:.1f} %)" if tot else "0"
            else:
                e2 = "s. d."
            e6 = str(len([r for r in rpa[a] if _radio_cuenta(r)])) if a in rpa else "s. d."
            L.append(f"| {a} | {len(t) if a in tpa else 's. d.'} | {len(d) if a in tpa else 's. d.'} | "
                     f"{_n(sum(d.values())) if a in tpa else 's. d.'} | {e2} | {e6} |")
    if not (epa or rpa):
        L += ["", "> E2 y E6 por ámbito: esta medición no los trae (faltan «espacios_por_ambito» y «radios_por_ambito» "
                  "en el JSON de auditar.py); las cifras de arriba son de todas las páginas juntas, maquetas incluidas."]
    # lo demás que el informe tiene que decir
    otros = []
    ac = datos.get("animaciones_congeladas") or {}
    if ac.get("finitas_acabadas") or ac.get("infinitas_pausadas_al_inicio"):
        otros.append(f"Animaciones congeladas al medir: {ac.get('finitas_acabadas', 0)} finitas llevadas a su final y "
                     f"{ac.get('infinitas_pausadas_al_inicio', 0)} infinitas pausadas en su primer fotograma (en "
                     f"{len(ac.get('paginas_con_infinitas') or [])} medidas: su contraste es el de ese fotograma)")
    m = datos.get("medidas") or {}
    if m and m.get("hechas", 0) < m.get("total", 0):
        otros.append(f"**Medición incompleta: {m['hechas']} de {m['total']} medidas** (tope global o servidor sin «listo»).")
    if datos.get("exentos_por_motivo"):
        otros.append("Exentos por motivo: " + "; ".join(f"{r}: " + ", ".join(f"{m} {n}" for m, n in ms.items())
                                                      for r, ms in sorted(datos["exentos_por_motivo"].items())))
    if datos.get("no_aplica"):
        otros.append("No se midieron (no aplica con MOVIL=False): " + ", ".join(datos["no_aplica"]))
    if datos.get("paginas_no_listas"):
        otros.append(f"Páginas medidas sin llegar a estar listas ({len(datos['paginas_no_listas'])}): "
                     + "; ".join(f"{p}: {', '.join(m)}" for p, m in list(datos["paginas_no_listas"].items())[:6]))
    if datos.get("sin_medir_por_tope"):
        otros.append(f"Sin medir por el tope de tiempo ({len(datos['sin_medir_por_tope'])}): "
                     + ", ".join(map(str, datos["sin_medir_por_tope"][:10])))
    if datos.get("exentos_aria_hidden_inert"):
        otros.append("Exentos por aria-hidden o inert (no cuentan en las reglas de lector de pantalla y teclado): "
                     + ", ".join(f"{r} {n}" for r, n in sorted(datos["exentos_aria_hidden_inert"].items())))
    if datos.get("excepciones_aplicadas"):
        otros.append("Exceptuados por el adaptador: " + ", ".join(f"{r} {n}" for r, n in sorted(datos["excepciones_aplicadas"].items())))
    if datos.get("fallidas"):
        otros.append(f"Páginas fallidas ({len(datos['fallidas'])}): " + "; ".join(datos["fallidas"][:10]) + (" …" if len(datos["fallidas"]) > 10 else ""))
    v = datos.get("sobre_vidrio_o_imagen") or {}
    if v.get("elementos"):
        otros.append(f"Texto sobre vidrio, degradado o imagen: {_n(v['elementos'])}; medidos en píxeles {_n(v.get('medidos_en_pixeles', 0))}; "
                     f"sin medir {_n(v.get('sin_medir', 0))}; texto de SVG sin medir {_n(v.get('texto_svg_no_medido', 0))}")
    omit = {r: d.get("detalle_omitidos", 0) for r, d in datos.get("reglas", {}).items() if d.get("detalle_omitidos")}
    if datos.get("tope_detalle") is not None:
        otros.append(f"Detalle (--detalle-max {datos['tope_detalle']}): "
                     + (f"{_n(sum(omit.values()))} casos omitidos del .detalle.jsonl (" + ", ".join(f"{r} {n}" for r, n in sorted(omit.items())) + "); los totales sí los cuentan"
                        if omit else "no se omitió ninguno"))
    if datos.get("principal_origen"):
        otros.append("B1, botón principal según: " + ", ".join(f"{k} ({n} pág.)" for k, n in datos["principal_origen"].items()))
    if no_movil and movil_fuera:
        otros.append("MOVIL=False: " + ", ".join(movil_fuera) + " van aparte como «no aplica»")
    if otros:
        L += ["", "### Notas de la medición", ""] + [f"- {o}" for o in otros]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- antes y después

def _fallidas(datos):
    return {f.split(":", 2)[1] for f in datos.get("fallidas", []) if f.count(":") >= 2}


def _exentos_con_sitio(datos, det):
    """Counter (regla, página, zona, firma) de exentos con sitio, y su fuente. Zona y firma «*» si solo hay página."""
    X = Counter()
    m = (datos.get("matriz") or {}).get("exentos")
    if m:
        for x in m:
            X[(x[0], x[1], x[2] or "", x[3])] += x[-1]
        return X, "matriz.exentos"
    if det and any("exento" in c for c in det):
        for c in det:
            if c.get("exento"):
                X[(c["regla"], c["pagina"], c.get("zona") or "", c["firma"])] += 1
        return X, "detalle (campo «exento»)"
    epp = datos.get("exentos_por_pagina")
    if epp:
        for p, rs in epp.items():
            for r, n in rs.items():
                X[(r, p, "*", "*")] += n
        return X, "exentos_por_pagina"
    return X, None


def _detalles(det):
    """{(regla, página, zona, firma): Counter(detalle)} sin los exentos."""
    D = defaultdict(Counter)
    for c in det or []:
        if c.get("exento") or c.get("aviso"):
            continue
        D[(c["regla"], c["pagina"], c.get("zona") or "", c["firma"])][str(c.get("detalle", ""))] += 1
    return D


def clasificar(antes, despues, det_a=None, det_d=None, dom=None):
    """Empareja los casos de dos mediciones y clasifica cada uno que desaparece. Devuelve un dict con contadores por
    clave (regla, página, zona, firma) para cada clase, y las notas."""
    ca, na, completo_a = _matriz(antes)
    cd, nd, completo_d = _matriz(despues)
    pa, pd = set(antes.get("lista_paginas", [])), set(despues.get("lista_paginas", []))
    fuera = _fallidas(antes) | _fallidas(despues)
    comunes = (pa & pd) - fuera
    A, D, NA, ND = Counter(), Counter(), Counter(), Counter()
    for r, p, z, f, k in ca:
        A[(r, p, z, f)] += k
    for r, p, z, f, k in cd:
        D[(r, p, z, f)] += k
    for r, p, z, f, m, k in na:
        if p in comunes:
            NA[(r, p, z, f)] += k
    for r, p, z, f, m, k in nd:
        if p in comunes:
            ND[(r, p, z, f)] += k
    C = defaultdict(Counter)   # clase -> Counter(clave)
    notas = []
    baja, sube = Counter(), Counter()
    sin_medir_regla = set(antes.get("no_aplica") or []) | set(despues.get("no_aplica") or [])
    if sin_medir_regla:
        notas.append("No se miden en una de las dos (no_aplica, MOVIL=False): " + ", ".join(sorted(sin_medir_regla))
                     + "; sus casos van a «no medida», no a arreglados ni nuevos.")
    # reglas que solo existen en una de las dos versiones del medidor (B10b, nueva en la 3): no son del cambio
    va, vd = antes.get("version"), despues.get("version")
    if va != vd:
        ra, rd = {k[0] for k in A} | {k[0] for k in NA}, {k[0] for k in D} | {k[0] for k in ND}
        solo_una = {r for r in ra ^ rd if r not in sin_medir_regla and not _es_movil(r)
                    and _base_regla(r) in REGLAS_NUEVAS_DEL_MEDIDOR}
        if solo_una:
            notas.append(f"Reglas que la versión {va if va else '?'} del medidor no tenía (o la {vd} quitó): "
                         + ", ".join(sorted(solo_una)) + "; sus casos van a «no medida».")
            sin_medir_regla |= solo_una
    for k in set(A) | set(D):
        if k[1] not in comunes or k[0] in sin_medir_regla:
            if A[k]:
                C["regla_no_medida_sale" if k[1] in comunes else "no_medida_sale"][k] += A[k]
            if D[k]:
                C["regla_no_medida_llega" if k[1] in comunes else "no_medida_llega"][k] += D[k]
            continue
        b, s = max(0, A[k] - D[k]), max(0, D[k] - A[k])
        if b:
            baja[k] = b
        if s:
            sube[k] = s

    def tomar(clase_b, kb, clase_s, ks, n):
        n = min(n, baja[kb] if kb else n, sube[ks] if ks else n)
        if n <= 0:
            return 0
        if kb:
            baja[kb] -= n
            C[clase_b][kb] += n
        if ks:
            sube[ks] -= n
            C[clase_s][ks] += n
        return n

    # 0) mismo elemento (id_elemento de medir.js; de respaldo, página + firma + texto): lo que cambia decide la clase
    con_id = bool(det_a) and bool(det_d) and any(c.get("id_elemento") for c in det_a) and any(c.get("id_elemento") for c in det_d)
    usar_id = con_id
    if con_id:
        def formato(det):
            sel = next((c.get("selector") or "" for c in det if c.get("selector") and ">" in c.get("selector", "")), "")
            return "nth-of-type" if ":nth-of-type(" in sel else "nth-child" if ":nth-child(" in sel else "?"
        fa, fd = formato(det_a), formato(det_d)
        if fa != fd:
            usar_id = False
            notas.append(f"Los selectores de las dos mediciones tienen formatos distintos ({fa} → {fd}): los id_elemento no "
                         "casan entre versiones de medir.js y se empareja por página + firma + texto.")
    if con_id:
        dd = defaultdict(list)                     # (página, id) y (página, firma, texto) -> casos y exentos del después
        for c in det_d:
            if c.get("id_elemento") and usar_id:
                dd[("id", c["pagina"], c["id_elemento"])].append(c)
            if c.get("texto") is not None:
                dd[("pft", c["pagina"], c["firma"], c["texto"])].append(c)
        for c in det_a:
            if c.get("exento") or c.get("aviso"):
                continue
            r, p, z, f = c["regla"], c["pagina"], c.get("zona") or "", c["firma"]
            kb = (r, p, z, f)
            if not baja[kb]:
                continue
            otros = dd.get(("id", p, c.get("id_elemento")), []) or (
                dd.get(("pft", p, f, c.get("texto")), []) if c.get("texto") is not None else [])
            if not otros:
                continue
            if any(x.get("aviso") for x in otros) and not any(x["regla"] == r and not x.get("aviso") and not x.get("exento")
                                                               for x in otros):
                tomar("aviso_sale", kb, None, None, 1)     # el mismo elemento, ahora en el canal de avisos (B10 → B10c)
                continue
            casos_d = [x for x in otros if not x.get("exento") and not x.get("aviso")]
            if any(x["regla"] == r and (x.get("zona") or "") == z and x["firma"] == f for x in casos_d):
                continue                                 # sigue igual (lo que baja es otro elemento)
            misma = [x for x in casos_d if x["regla"] == r]
            if misma:
                x = misma[0]
                ks = (r, p, x.get("zona") or "", x["firma"])
                if ks[2] != z:
                    tomar("zona_sale", kb, "zona_llega", ks, 1)
                else:
                    tomar("renombrada", kb, "renombrada_llega", ks, 1)
                continue
            if _base_regla(r) in F1_SIN_ETIQUETA and any(_oculta(x) for x in otros):
                x = next((x for x in casos_d if _oculta(x)), None)
                ks = (x["regla"], p, x.get("zona") or "", x["firma"]) if x else None
                ok = bool(ks) and sube[ks] > 0
                tomar("etiqueta_sale", kb, "etiqueta_llega" if ok else None, ks if ok else None, 1)
                continue
            if any(x.get("exento") and x["regla"] == r for x in otros):
                tomar("exento", kb, None, None, 1)
                continue
            # el mismo elemento aparece NUEVO en otra regla (B10 → B10b). Si solo tenía ya casos en otras reglas
            # (un borde de campo, un desplegable), no es un cambio de regla: es un arreglo.
            for x in casos_d:
                ks = (x["regla"], p, x.get("zona") or "", x["firma"])
                if sube[ks] > 0 and _base_regla(x["regla"]) != _base_regla(r):
                    tomar("regla_sale", kb, "regla_llega", ks, 1)
                    break
        notas.append("Emparejados por elemento (id_elemento y, de respaldo, página + firma + texto) antes que por recuento.")
    # 1) deja de evaluarse: misma página, zona y firma; después, misma página y zona
    for k in list(baja):
        tomar("dejo", k, None, None, min(baja[k], max(0, ND[k] - NA[k])))
    for k in list(sube):
        tomar(None, None, "empezo", k, min(sube[k], max(0, NA[k] - ND[k])))
    ne_sube, ne_baja = Counter(), Counter()
    for k in set(NA) | set(ND):
        k3 = k[:3]
        ne_sube[k3] += max(0, ND[k] - NA[k]) - C["dejo"][k]
        ne_baja[k3] += max(0, NA[k] - ND[k]) - C["empezo"][k]
    for k in sorted(baja, key=lambda x: -baja[x]):
        k3 = k[:3]
        n = tomar("dejo", k, None, None, max(0, ne_sube[k3]))
        ne_sube[k3] -= n
    for k in sorted(sube, key=lambda x: -sube[x]):
        k3 = k[:3]
        n = tomar(None, None, "empezo", k, max(0, ne_baja[k3]))
        ne_baja[k3] -= n
    # 2) cambia de zona: misma regla, página y firma, otra zona
    por_rpf_s = defaultdict(list)
    for k, s in sube.items():
        if s:
            por_rpf_s[(k[0], k[1], k[3])].append(k)
    for kb in sorted(baja):
        for ks in por_rpf_s.get((kb[0], kb[1], kb[3]), []):
            if ks[2] != kb[2]:
                tomar("zona_sale", kb, "zona_llega", ks, baja[kb])
    # 3) firma renombrada: misma regla, página y zona, otra firma
    Da, Dd = (_detalles(det_a), _detalles(det_d)) if (det_a and det_d) else ({}, {})
    por_rpz_s = defaultdict(list)
    for k, s in sube.items():
        if s:
            por_rpz_s[k[:3]].append(k)
    sin_detalle = 0
    for kb in sorted(baja):
        for ks in por_rpz_s.get(kb[:3], []):
            if not baja[kb]:
                break
            if not sube[ks] or ks[3] == kb[3]:
                continue
            if Da.get(kb) and Dd.get(ks):
                comun = sum((Da[kb] & Dd[ks]).values())
                tomar("renombrada", kb, "renombrada_llega", ks, comun)
            elif kb[3].split(".")[0] == ks[3].split(".")[0]:
                sin_detalle += tomar("renombrada", kb, "renombrada_llega", ks, baja[kb])
    if sin_detalle:
        notas.append(f"{sin_detalle} firmas renombradas emparejadas sin el .detalle.jsonl (misma página, zona y etiqueta "
                     "HTML, otras clases): compruébalas.")
    # 3b) con el detalle, el mismo detalle en otra zona y otra firma (de la misma página) también es el mismo caso
    if Da and Dd:
        por_rp_s = defaultdict(list)
        for k, s in sube.items():
            if s:
                por_rp_s[k[:2]].append(k)
        for kb in sorted(baja):
            if not baja[kb] or not Da.get(kb):
                continue
            for ks in por_rp_s.get(kb[:2], []):
                if baja[kb] and sube[ks] and ks[2] != kb[2] and ks[3] != kb[3] and Dd.get(ks):
                    tomar("zona_sale", kb, "zona_llega", ks, sum((Da[kb] & Dd[ks]).values()))
    # 3b2) cambia a aviso: un B10/B10b que desaparece donde el después pone un aviso (B10b, B10c) en el mismo sitio
    AVd = Counter()
    for x in (despues.get("matriz") or {}).get("avisos", []) or []:
        AVd[(x[1], x[2] or "", x[3])] += x[-1]
    AVa = Counter()
    for x in (antes.get("matriz") or {}).get("avisos", []) or []:
        AVa[(x[1], x[2] or "", x[3])] += x[-1]
    for kb in sorted(baja):
        if _base_regla(kb[0]) in A_AVISO and baja[kb]:
            k3 = (kb[1], kb[2], kb[3])
            libre = AVd[k3] - AVa[k3]
            if libre > 0:
                n = tomar("aviso_sale", kb, None, None, libre)
                AVa[k3] += n
    # 3c) cambia de regla: pares conocidos (B10 → B10b, el clic delegado), misma página, zona y firma
    for kb in sorted(baja):
        dest = CAMBIO_DE_REGLA.get(_base_regla(kb[0]))
        if dest:
            sufijo = kb[0][len(_base_regla(kb[0])):]
            tomar("regla_sale", kb, "regla_llega", (dest + sufijo, kb[1], kb[2], kb[3]), baja[kb])
    # 4) etiqueta oculta: F1/F1c/F1d/F1e → F1b en el mismo campo (página, zona y firma; si no, página y firma)
    for kb in sorted(baja):
        if _base_regla(kb[0]) not in F1_SIN_ETIQUETA:
            continue
        sufijo = kb[0][len(_base_regla(kb[0])):]
        for ks in ((F1_OCULTA + sufijo, kb[1], kb[2], kb[3]),):
            tomar("etiqueta_sale", kb, "etiqueta_llega", ks, baja[kb])
        for ks in [k for k in sube if k[0] == F1_OCULTA + sufijo and k[1] == kb[1] and k[3] == kb[3]]:
            tomar("etiqueta_sale", kb, "etiqueta_llega", ks, baja[kb])
    if det_d and any("etiqueta_visible" in c or "etiqueta_no_visible" in c for c in det_d):
        ocultas = Counter((c["pagina"], c["firma"]) for c in det_d if _oculta(c))
        for kb in sorted(baja):
            if _base_regla(kb[0]) in F1_SIN_ETIQUETA and ocultas[(kb[1], kb[3])]:
                n = tomar("etiqueta_sale", kb, None, None, ocultas[(kb[1], kb[3])])
                ocultas[(kb[1], kb[3])] -= n
    # 5) pasa a exento, con sitio
    Xa, _ = _exentos_con_sitio(antes, det_a)
    Xd, fuente = _exentos_con_sitio(despues, det_d)
    sube_x = Counter()
    for k in set(Xa) | set(Xd):
        if max(0, Xd[k] - Xa[k]):
            sube_x[k] = Xd[k] - Xa[k]
    if fuente:
        for kb in sorted(baja):
            for kx in ((kb[0], kb[1], kb[2], kb[3]), (kb[0], kb[1], "*", "*")):
                n = min(baja[kb], sube_x[kx])
                if n:
                    tomar("exento", kb, None, None, n)
                    sube_x[kx] -= n
        for kb in sorted(baja):          # misma regla, página y firma, en otra zona (el aria-hidden puede ir con la zona)
            for kx in [k for k in sube_x if k[0] == kb[0] and k[1] == kb[1] and k[3] == kb[3] and sube_x[k]]:
                n = tomar("exento", kb, None, None, sube_x[kx])
                sube_x[kx] -= n
        notas.append(f"Exentos con sitio leídos de {fuente}.")
    # 6) comprobación en el DOM (opcional)
    if dom:
        res = dom({k: v for k, v in baja.items() if v and not _es_movil(k[0])
                   and (SOLO_AT.match(_base_regla(k[0])) or SOLO_PUNTERO.match(_base_regla(k[0])))})
        for kb, (n_ex, n_et) in res["por_clave"].items():
            tomar("exento_dom", kb, None, None, n_ex)
            if _base_regla(kb[0]) in F1_SIN_ETIQUETA:
                tomar("etiqueta_dom", kb, None, None, n_et)
        notas += res["notas"]
    # 7) pasa a exento sin sitio: la subida de exentos_aria_hidden_inert de cada regla
    ea, ed = antes.get("exentos_aria_hidden_inert") or {}, despues.get("exentos_aria_hidden_inert") or {}
    sin_sitio = {}
    for r in set(ea) | set(ed):
        delta = ed.get(r, 0) - ea.get(r, 0) - sum(n for k, n in C["exento"].items() if k[0] == r) \
            - sum(n for k, n in C["exento_dom"].items() if k[0] == r)
        resto = sum(n for k, n in baja.items() if k[0] == r)
        if delta > 0 and resto:
            sin_sitio[r] = min(delta, resto)
    return {"A": A, "D": D, "NA": NA, "ND": ND, "C": C, "baja": baja, "sube": sube, "comunes": comunes,
            "pa": pa, "pd": pd, "fuera": fuera, "completo": completo_a and completo_d, "notas": notas,
            "exento_sin_sitio": sin_sitio, "con_id": con_id}


COLS_BAJA = ("dejo", "zona_sale", "regla_sale", "aviso_sale", "renombrada", "exento", "exento_dom", "etiqueta_sale", "etiqueta_dom", "no_medida_sale",
             "regla_no_medida_sale")
COLS_SUBE = ("empezo", "zona_llega", "regla_llega", "renombrada_llega", "etiqueta_llega", "no_medida_llega", "regla_no_medida_llega")
NOMBRE_CLASE = {"arreglado": "arreglado", "arreglado_o_exento": "arreglado o exento sin sitio", "dejo": "deja de evaluarse", "zona_sale": "cambia de zona o parte (sale)",
                "zona_llega": "cambia de zona o parte (llega)",
                "aviso_sale": "cambia a aviso", "regla_sale": "cambia de regla (sale)", "regla_llega": "cambia de regla (llega)", "renombrada": "firma renombrada (antes)",
                "renombrada_llega": "firma renombrada (después)", "exento": "pasa a exento",
                "exento_dom": "pasa a exento (visto en el DOM)", "etiqueta_sale": "etiqueta oculta",
                "etiqueta_llega": "etiqueta oculta (llega a F1b)", "etiqueta_dom": "etiqueta oculta (visto en el DOM)",
                "no_medida_sale": "la página no se midió (después)", "no_medida_llega": "la página no se midió (antes)",
                "regla_no_medida_sale": "regla no medida en el después", "regla_no_medida_llega": "regla no medida en el antes",
                "nuevo": "nuevo", "empezo": "nuevo que antes no se evaluaba"}


_ULTIMA = {}          # la última clasificación de comparar_md, para el código de salida de main()


def comparar_md(antes, despues, titulo="Antes y después", nombres=("antes", "después"), contrafactual=False,
                solo_cambios=False, det_a=None, det_d=None, dom=None, desglose=None, tsv=None):
    mapa_a, mapa_d = _pagina_a_ambito(antes), _pagina_a_ambito(despues)
    k_ = clasificar(antes, despues, det_a, det_d, dom)
    _ULTIMA["clasificacion"] = k_
    A, D, C, baja, sube = k_["A"], k_["D"], k_["C"], k_["baja"], k_["sube"]
    completo = k_["completo"]
    no_movil = despues.get("movil") is False or antes.get("movil") is False
    claves = set(A) | set(D)
    filas = defaultdict(Counter)

    def parte_a(k):
        return _parte(antes, mapa_a or mapa_d, k[1], k[2])

    def parte_d(k):
        return _parte(despues, mapa_d or mapa_a, k[1], k[2])

    for k in claves:
        r = k[0]
        pa_, pd_ = parte_a(k), parte_d(k)
        persisten = min(A[k], D[k]) if k[1] in k_["comunes"] else 0
        for parte in (pa_, "**total**"):
            fl = filas[(r, parte)]
            fl["antes"] += A[k]
            fl["arreglado"] += baja[k]
            for c in COLS_BAJA:
                fl[c] += C[c][k]
            fl["ne_antes"] += k_["NA"][k]
        for parte in (pd_, "**total**"):
            fl = filas[(r, parte)]
            fl["despues"] += D[k]
            fl["nuevo"] += sube[k] + C["empezo"][k]
            for c in COLS_SUBE:
                fl[c] += C[c][k]
            fl["ne_despues"] += k_["ND"][k]
        if pa_ != pd_ and persisten:          # el ámbito cambió entre las dos mediciones: cambia de parte
            filas[(r, pa_)]["zona_sale"] += persisten
            filas[(r, pd_)]["zona_llega"] += persisten
            filas[(r, "**total**")]["zona_sale"] += persisten
            filas[(r, "**total**")]["zona_llega"] += persisten
    for k in set(k_["NA"]) | set(k_["ND"]):
        if k not in claves:
            filas[(k[0], parte_a(k))]["ne_antes"] += k_["NA"][k]
            filas[(k[0], parte_d(k))]["ne_despues"] += k_["ND"][k]
            filas[(k[0], "**total**")]["ne_antes"] += k_["NA"][k]
            filas[(k[0], "**total**")]["ne_despues"] += k_["ND"][k]
    sin_sitio = k_["exento_sin_sitio"]
    et_arr, et_nue = ("Desaparecen de verdad", "Aparecen") if contrafactual else ("Arreglados", "Nuevos")
    pa, pd, fuera = k_["pa"], k_["pd"], k_["fuera"]
    L = [f"## {titulo}", "",
         f"{_mayus(nombres[0])}: medición del {antes.get('fecha', '?')}"
         + (f" (CSS `{antes['variante_css']}`)" if antes.get("variante_css") else "")
         + f" · {nombres[1]}: {despues.get('fecha', '?')}" + (f" (CSS `{despues['variante_css']}`)" if despues.get("variante_css") else "")
         + f" · {len(k_['comunes'])} páginas comparadas"
         + (" · detalle: " + ("los dos" if det_a and det_d else "solo " + nombres[0] if det_a else "solo " + nombres[1] if det_d else "ninguno")), ""]
    avisos = []
    if pa ^ pd:
        avisos.append(f"{len(pa - pd)} páginas solo en «{nombres[0]}» y {len(pd - pa)} solo en «{nombres[1]}»: sus casos van a "
                      f"«página no medida» ({', '.join(sorted(pa ^ pd)[:8])}{' …' if len(pa ^ pd) > 8 else ''}).")
    if fuera & (pa | pd):
        avisos.append(f"{len(fuera & (pa | pd))} páginas fallaron en alguna de las dos: sus casos van a «página no medida» "
                      f"({', '.join(sorted(fuera)[:8])}).")
    if antes.get("version") != despues.get("version"):
        avisos.append(f"Las dos mediciones son de versiones distintas de auditar.py ({antes.get('version', '?')} → "
                      f"{despues.get('version', '?')}): lo que cambia puede ser del medidor, no de la aplicación. Para un "
                      "antes y después, mide los dos lados con la misma versión.")
    if not completo:
        avisos.append("Alguna salida es anterior a la versión 2 de auditar.py: sin no evaluables ni firmas, «dejaron de "
                      "evaluarse», «cambian de zona» y «renombradas» no se pueden calcular y lo que baja puede ser "
                      "ceguera del medidor. Vuelve a medir las dos.")
    if sin_sitio:
        avisos.append("Pasan a exento sin sitio (la medición no dice en qué página): "
                      + ", ".join(f"{r} {n}" for r, n in sorted(sin_sitio.items()))
                      + ". Son la subida de «exentos_aria_hidden_inert» de esa regla; sus «arreglados» salen como «≤ N»: "
                        "como mucho N son arreglos. --dom (o un auditar.py que dé el exento por caso) los localiza.")
    if not (det_a and det_d):
        avisos.append("Sin .detalle.jsonl en los dos lados: las firmas renombradas se emparejan por la etiqueta HTML, sin "
                      "comparar el detalle. Mide con --detalle --detalle-max 0 para emparejarlas por el caso.")
    elif antes.get("tope_detalle") or despues.get("tope_detalle"):
        omit = sum(d.get("detalle_omitidos", 0) for x in (antes, despues) for d in (x.get("reglas") or {}).values())
        if omit:
            avisos.append(f"El detalle se cortó (--detalle-max): {_n(omit)} casos no están en los .detalle.jsonl; lo que no "
                          "se empareja por el detalle se empareja por recuento.")
    for nombre_m, x in zip(nombres, (antes, despues)):
        if x.get("paginas_no_listas"):
            avisos.append(f"En «{nombre_m}», {len(x['paginas_no_listas'])} páginas se midieron sin llegar a estar listas "
                          f"(paginas_no_listas): {', '.join(sorted(x['paginas_no_listas'])[:6])}. Lo que cambie en ellas "
                          "puede ser carga a destiempo.")
        if x.get("sin_medir_por_tope"):
            avisos.append(f"En «{nombre_m}», sin medir por el tope de tiempo: {', '.join(map(str, x['sin_medir_por_tope'][:8]))}.")
    inf = [set((x.get("animaciones_congeladas") or {}).get("paginas_con_infinitas") or []) for x in (antes, despues)]
    if inf[0] ^ inf[1]:
        avisos.append(f"Animaciones infinitas pausadas en su primer fotograma en un lado y no en el otro ("
                      f"{', '.join(sorted(inf[0] ^ inf[1])[:6])}): lo que cambie de contraste en ellas puede ser del fotograma.")
    for nombre_m, x in zip(nombres, (antes, despues)):
        m = x.get("medidas") or {}
        if m and m.get("hechas", 0) < m.get("total", 0):
            avisos.append(f"La medición «{nombre_m}» no está completa: {m['hechas']} de {m['total']} medidas (tope global o "
                          "servidor sin «listo»). Lo que falta va a «no medida».")
    avisos += k_["notas"]
    L += [f"> {a}" for a in avisos] + ([""] if avisos else [])
    L += [f"«{et_arr}» = casos que desaparecen sin otra explicación. Lo demás que desaparece se reparte: «dejan de "
          "evaluarse» (en su sitio aparece un no evaluable; no es una mejora), «cambian de zona o parte» (salen de una "
          "fila y llegan a otra: «salen · llegan»), «firma renombrada» (mismo caso con otras clases), «pasan a exento» "
          "(aria-hidden o inert), «etiqueta oculta» (el campo tiene etiqueta, pero no se ve) y «página no medida» "
          f"(«{nombres[0]} · {nombres[1]}»). «{et_nue}» no incluye lo que llega de otra zona, de otra firma o de una "
          f"página que en «{nombres[0]}» no se midió. «Nuevos que antes no se evaluaban» está dentro de «{et_nue}».", "",
          f"| Regla | Parte | {_mayus(nombres[0])} | {_mayus(nombres[1])} | {et_arr} | {et_nue} | Dejan de evaluarse | "
          "Cambian de zona o parte (salen · llegan) | Cambian de regla (salen · llegan) | Firma renombrada | "
          "Pasan a exento | Cambian a aviso | Etiqueta oculta | No medida (antes · después) | Nuevos que antes no se evaluaban | "
          "No evaluables (antes → después) |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    reglas = sorted({r for r, _ in filas})
    movil_fuera = [r for r in reglas if no_movil and _es_movil(r)]
    reglas_si = [r for r in reglas if r not in movil_fuera]

    def fila_txt(r, parte):
        f = filas[(r, parte)]
        arr = f["arreglado"]
        arr_txt = _n(arr)
        if r in sin_sitio and arr:
            arr_txt = f"≤ {_n(arr)}" if parte != "**total**" else f"{_n(max(0, arr - sin_sitio[r]))} a {_n(arr)}"
        exn = f["exento"] + f["exento_dom"] + (sin_sitio.get(r, 0) if parte == "**total**" else 0)
        exn_txt = _n(exn) + (" (sin sitio)" if parte == "**total**" and r in sin_sitio else "")
        if parte != "**total**" and r in sin_sitio and arr:
            exn_txt += " + ?"
        et = f["etiqueta_sale"] + f["etiqueta_dom"]
        et_txt = _n(et) if not f["etiqueta_llega"] else (f"{_n(et)} · llegan {_n(f['etiqueta_llega'])}" if et else f"llegan {_n(f['etiqueta_llega'])}")
        ren = max(f["renombrada"], f["renombrada_llega"]) if parte == "**total**" else f["renombrada"] or f["renombrada_llega"]
        ne_txt = f"{_n(f['ne_antes'])} → {_n(f['ne_despues'])}" if completo else "s. d."
        sd = (lambda v: _n(v)) if completo else (lambda v: "s. d.")
        return (f"| {r} | {parte} | {_n(f['antes'])} | {_n(f['despues'])} | {arr_txt} | "
                f"{_n(f['nuevo'])} | {sd(f['dejo'])} | {sd(f['zona_sale'])} · {sd(f['zona_llega'])} | "
                f"{_n(f['regla_sale'])} · {_n(f['regla_llega'])} | "
                f"{sd(ren)} | {exn_txt} | {_n(f['aviso_sale'])} | {et_txt} | {_n(f['no_medida_sale'] + f['regla_no_medida_sale'])} · {_n(f['no_medida_llega'] + f['regla_no_medida_llega'])} | "
                f"{sd(f['empezo'])} | {ne_txt} |")

    def cambia(r):
        t = filas[(r, "**total**")]
        return any(t[c] for c in ("arreglado", "nuevo") + COLS_BAJA + COLS_SUBE) or t["ne_antes"] != t["ne_despues"] \
            or r in sin_sitio

    def bloque(lista):
        out = []
        for r in lista:
            if solo_cambios and not cambia(r):
                continue
            partes = [p for (rr, p) in filas if rr == r and p != "**total**"]
            orden = _orden_partes(partes) + (["**total**"] if len(partes) > 1 else [])
            for parte in orden:
                out.append(fila_txt(r, parte))
        return out

    L += bloque(reglas_si)
    # comprobación: antes − lo que sale + lo que llega = después, en cada fila de total
    descuadre = []
    for r in reglas:
        t = filas[(r, "**total**")]
        salen = t["arreglado"] + sum(t[c] for c in COLS_BAJA)
        llegan = t["nuevo"] + sum(t[c] for c in COLS_SUBE if c != "empezo")
        if t["antes"] - salen + llegan != t["despues"]:
            descuadre.append(r)
    g = Counter()
    for (r, parte), f in filas.items():
        if parte == "**total**" and r not in movil_fuera:
            g.update(f)
    exento_tot = g["exento"] + g["exento_dom"] + sum(v for r, v in sin_sitio.items() if r not in movil_fuera)
    arr_g = g["arreglado"]
    arr_g_txt = (f"{_n(max(0, arr_g - sum(v for r, v in sin_sitio.items() if r not in movil_fuera)))} a {_n(arr_g)}"
                 if any(r not in movil_fuera for r in sin_sitio) else _n(arr_g))
    if completo:
        L += ["", f"Total{' (sin las filas que no aplican)' if movil_fuera else ''}: {nombres[0]} {_n(g['antes'])} → "
                  f"{nombres[1]} {_n(g['despues'])}; {et_arr.lower()} {arr_g_txt}, {et_nue.lower()} {_n(g['nuevo'])}, "
                  f"dejan de evaluarse {_n(g['dejo'])}, cambian de zona o parte {_n(g['zona_sale'])}, cambian de regla "
                  f"{_n(g['regla_sale'])}, firmas renombradas "
                  f"{_n(g['renombrada'])}, pasan a exento {_n(exento_tot)}, cambian a aviso {_n(g['aviso_sale'])}, etiqueta oculta "
                  f"{_n(g['etiqueta_sale'] + g['etiqueta_dom'])}, no medida {_n(g['no_medida_sale'] + g['regla_no_medida_sale'])} · "
                  f"{_n(g['no_medida_llega'] + g['regla_no_medida_llega'])} (páginas {_n(g['no_medida_sale'])} · "
                  f"{_n(g['no_medida_llega'])}, reglas {_n(g['regla_no_medida_sale'])} · {_n(g['regla_no_medida_llega'])}); "
                  f"no evaluables {_n(g['ne_antes'])} → {_n(g['ne_despues'])}."]
    else:
        L += ["", f"Total: {nombres[0]} {_n(g['antes'])} → {nombres[1]} {_n(g['despues'])}."]
    if antes.get("version") != despues.get("version"):
        L[-1] += (f" **Ojo: mediciones de versiones distintas de auditar.py ({antes.get('version', '?')} → "
                  f"{despues.get('version', '?')}); estas cifras mezclan el cambio del medidor con el de la aplicación.**")
    if descuadre:
        L += ["", f"> Aviso: en {', '.join(descuadre)} las columnas no cuadran con antes y después (el ámbito cambió entre "
                  "las dos mediciones o hay claves raras): revisa esas filas a mano."]
    if movil_fuera:
        L += ["", "### No aplica: reglas a 390 px con MOVIL=False", "",
              "El adaptador dice que la aplicación no se usa en móvil: estas filas no son arreglos ni regresiones y no "
              "entran en el total.", "",
              L[next(i for i, x in enumerate(L) if x.startswith("| Regla | Parte"))],
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"] + bloque(movil_fuera)
    # reparto por página y firma
    ava = Counter(); avd = Counter()
    for x in (antes.get("matriz") or {}).get("avisos", []) or []:
        ava[x[0]] += x[-1]
    for x in (despues.get("matriz") or {}).get("avisos", []) or []:
        avd[x[0]] += x[-1]
    if ava or avd:
        L += ["", "### Avisos (no son hallazgos ni suman)", "",
              "Controles que el medidor señala para mirarlos a mano (clic delegado, fila con un control dentro).", "",
              f"| Regla | {_mayus(nombres[0])} | {_mayus(nombres[1])} |", "|---|---:|---:|"]
        for r in sorted(set(ava) | set(avd)):
            L.append(f"| {r} | {_n(ava[r])} | {_n(avd[r])} |")
    if desglose is not None or tsv:
        filas_d = []
        for k in sorted(claves | set(k_["NA"]) | set(k_["ND"])):
            clases = {c: C[c][k] for c in COLS_BAJA + COLS_SUBE if C[c][k]}
            if baja[k]:
                clases["arreglado_o_exento" if k[0] in sin_sitio else "arreglado"] = baja[k]
            if sube[k]:
                clases["nuevo"] = sube[k]
            if not clases:
                continue
            filas_d.append((k, A[k], D[k], clases))
        orden = sorted(filas_d, key=lambda x: (x[0][0], -sum(x[3].values()), x[0][1]))
        if tsv:
            with open(tsv, "w", encoding="utf-8") as fh:
                fh.write("regla\tpagina\tzona\tfirma\tantes\tdespues\t" + "\t".join(NOMBRE_CLASE[c] for c in
                         ("arreglado", "nuevo") + COLS_BAJA + COLS_SUBE) + "\n")
                for (r, p, z, f), a, d, cl in orden:
                    fh.write(f"{r}\t{p}\t{z}\t{f}\t{a}\t{d}\t" + "\t".join(str(cl.get(c, 0)) for c in
                             ("arreglado", "nuevo") + COLS_BAJA + COLS_SUBE) + "\n")
        if desglose is not None:
            mostrar = orden if not desglose else orden[:desglose]
            L += ["", "### Reparto por página y firma", "",
                  f"Cada fila es una regla en una página, zona y firma donde algo no persiste ({len(orden)} filas"
                  + (f"; se muestran {len(mostrar)}" if len(mostrar) < len(orden) else "") + (f"; todas en `{tsv}`" if tsv else "")
                  + ").", "", "| Regla | Página | Zona | Firma | Antes → después | Qué pasa |", "|---|---|---|---|---|---|"]
            for (r, p, z, f), a, d, cl in mostrar:
                L.append(f"| {r} | {p} | {z or '—'} | `{_celda(f)}` | {a} → {d} | "
                         + ", ".join(f"{NOMBRE_CLASE[c]} {n}" for c, n in sorted(cl.items(), key=lambda x: -x[1])) + " |")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- comprobación en el DOM

JS_DOM = r"""
(items) => {
  const oculta = (el) => {
    if (!el) return false;
    const s = getComputedStyle(el), r = el.getBoundingClientRect();
    if (el.checkVisibility && !el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) return true;
    if (r.width <= 2 || r.height <= 2) return true;
    if (/inset\(50%\)|rect\(0/.test((s.clipPath || '') + (s.clip || ''))) return true;
    if (r.right < 0 || r.bottom < 0 || r.left > document.documentElement.scrollWidth) return true;
    return /(^|\s)(visually-hidden|sr-only|screen-reader-text|visuallyhidden|hidden-accessible|a11y-hidden)(\s|$)/.test(el.className || '');
  };
  const etiqueta = (el) => {
    const out = [];
    if (el.id) document.querySelectorAll('label[for="' + CSS.escape(el.id) + '"]').forEach(l => out.push(l));
    const w = el.closest('label'); if (w) out.push(w);
    (el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).forEach(i => { const x = document.getElementById(i); if (x) out.push(x); });
    return out;
  };
  return items.map(([tag, clases]) => {
    let sel = tag || '*';
    for (const c of clases) sel += '.' + CSS.escape(c);
    let els = [];
    try { els = [...document.querySelectorAll(sel)]; } catch (e) { return {sel, error: String(e)}; }
    const ex = els.filter(e => e.closest('[aria-hidden="true"],[inert]')).length;
    const et = els.filter(e => { const l = etiqueta(e); return l.length && l.every(oculta); }).length;
    return {sel, total: els.length, exentos: ex, etiqueta_oculta: et};
  });
}
"""


def hacer_dom(ad, tope):
    """Devuelve la función que mira en el DOM del después los casos que bajan (por clave)."""
    def mirar(pendientes):
        from playwright.sync_api import sync_playwright
        t0 = time.time()
        urls = dict(ad.paginas([]))
        por_pagina = defaultdict(list)
        for k, n in pendientes.items():
            por_pagina[k[1]].append(k)
        notas, por_clave, sin_medir = [], {}, []
        idioma = getattr(ad, "IDIOMA", "es-ES")
        tema = {"claro": "light", "oscuro": "dark"}.get((getattr(ad, "TEMAS", None) or ["claro"])[0], "light")
        if hasattr(ad, "arrancar"):
            ad.arrancar()
        try:
            with sync_playwright() as pw:
                nav = pw.chromium.launch()
                ctx = nav.new_context(viewport={"width": 1440, "height": 900}, locale=idioma, color_scheme=tema)
                for pagina, ks in sorted(por_pagina.items()):
                    if time.time() - t0 > tope:
                        sin_medir.append(pagina)
                        continue
                    if pagina not in urls:
                        sin_medir.append(pagina)
                        continue
                    page = ctx.new_page()
                    page.set_default_timeout(20000)
                    try:
                        if hasattr(ad, "preparar"):
                            try:
                                ad.preparar(page, pagina, urls[pagina])
                            except TypeError:
                                ad.preparar(page)
                        page.route("**/*", lambda r: r.abort() if r.request.method not in ("GET", "HEAD") else r.fallback())
                        page.goto(urls[pagina], wait_until="load", timeout=30000)
                        try:
                            page.wait_for_load_state("networkidle", timeout=5000)
                        except Exception:  # noqa: BLE001
                            pass
                        items = []
                        for k in ks:
                            partes = k[3].split(".")
                            items.append([partes[0], partes[1:]])
                        res = page.evaluate(JS_DOM, items)
                        for k, x in zip(ks, res):
                            if x.get("error"):
                                continue
                            por_clave[k] = (min(pendientes[k], x["exentos"]), min(pendientes[k], x["etiqueta_oculta"]))
                    except Exception as e:  # noqa: BLE001
                        sin_medir.append(f"{pagina} ({type(e).__name__})")
                    finally:
                        page.close()
                nav.close()
        finally:
            if hasattr(ad, "parar"):
                ad.parar()
        notas.append(f"--dom: {len(por_pagina) - len(sin_medir)} páginas del después miradas en el navegador "
                     f"({round(time.time() - t0)} s)." + (f" SIN MIRAR ({len(sin_medir)}, tope {tope} s o error): "
                                                           + ", ".join(sin_medir[:10]) if sin_medir else ""))
        print(notas[-1], file=sys.stderr, flush=True)
        return {"por_clave": por_clave, "notas": notas}
    return mirar


# ---------------------------------------------------------------- línea de órdenes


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


def _completa(d):
    m = d.get("medidas") or {}
    return not d.get("fallidas") and m.get("hechas", 0) >= m.get("total", 0)


def _codigo_medicion(d):
    """Sin --comparar: 3 si la medición está incompleta (páginas fallidas o medidas sin hacer), 1 si hay casos, 0."""
    if not _completa(d):
        print("Código de salida 3: la medición está incompleta (páginas fallidas o medidas sin hacer).",
              file=sys.stderr, flush=True)
        return 3
    return 1 if any(r.get("hallazgos") for r in (d.get("reglas") or {}).values()) else 0


def _codigo_comparar(antes, despues):
    """Con --comparar: 3 si algo no se pudo comparar (una medición incompleta o de antes de la versión 2, casos que
    dejan de evaluarse o que caen en «no medida»); si no, 1 si hay nuevos; si no, 0."""
    k_ = _ULTIMA.get("clasificacion") or {}
    C = k_.get("C") or {}
    n = lambda clase: sum((C.get(clase) or {}).values())  # noqa: E731
    sin_comparar = sum(n(c) for c in ("dejo", "no_medida_sale", "no_medida_llega", "regla_no_medida_sale",
                                      "regla_no_medida_llega"))
    if not (_completa(antes) and _completa(despues)) or not k_.get("completo", True) or sin_comparar:
        print("Código de salida 3: la comparación no está completa (una medición incompleta o antigua, o casos que "
              "dejan de evaluarse o no se midieron en un lado): eso no es ni arreglo ni regresión.",
              file=sys.stderr, flush=True)
        return 3
    return 1 if sum((k_.get("sube") or {}).values()) + n("empezo") else 0


def main(argv):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    args = list(argv)
    if not args or args[0] in ("-h", "--help") or "--help" in args or "-h" in args:
        print(__doc__)
        sys.exit(0 if args else 2)

    def opcion(nombre, con_valor=True, defecto=None, opcional=False):
        if nombre not in args:
            return defecto
        i = args.index(nombre)
        if not con_valor:
            del args[i]
            return True
        if opcional and (i + 1 >= len(args) or not args[i + 1].lstrip("-").isdigit() or args[i + 1].startswith("--")):
            del args[i]
            return None
        if i + 1 >= len(args):
            _salir(2, f"falta el valor de {nombre}")
        v = args[i + 1]
        del args[i:i + 2]
        return v

    ruta_salida = opcion("--salida")
    ruta_ad = opcion("--adaptador")
    tsv = opcion("--tsv")
    tope = int(opcion("--tope", defecto="300"))
    solo = opcion("--solo-cambios", con_valor=False)
    sin_det = opcion("--sin-detalle", con_valor=False)
    con_dom = opcion("--dom", con_valor=False)
    desglose = firmas = None
    if "--desglose" in args:
        v = opcion("--desglose", opcional=True)
        desglose = int(v) if v is not None else 40
    if "--firmas" in args:
        v = opcion("--firmas", opcional=True)
        firmas = int(v) if v is not None else 8
    comparar = opcion("--comparar", con_valor=False)
    raras = [a for a in args if a.startswith("--")]
    if raras:
        _salir(2, f"opción desconocida: {' '.join(raras)} (resumen.py --help)")
    urls = plantillas = ad = None
    if ruta_ad:
        urls, plantillas, ad = info_adaptador(ruta_ad)
    if comparar:
        if len(args) != 2:
            _salir(2, "--comparar necesita dos JSON: antes y después (resumen.py --help)")
        det_a = None if sin_det else cargar_detalle(args[0])
        det_d = None if sin_det else cargar_detalle(args[1])
        dom = None
        if con_dom:
            if not ad:
                _salir(2, "--dom necesita --adaptador (y el servidor del después en marcha, con REUTILIZAR_SERVIDOR=1)")
            dom = hacer_dom(ad, tope)
        antes, despues = cargar(args[0]), cargar(args[1])
        md = comparar_md(antes, despues, solo_cambios=solo, det_a=det_a, det_d=det_d, dom=dom,
                         desglose=desglose, tsv=tsv,
                         titulo=f"Antes y después: {Path(args[0]).name} → {Path(args[1]).name}")
    else:
        if len(args) != 1:
            _salir(2, "un JSON de auditar.py, o --comparar antes.json despues.json (resumen.py --help)")
        datos = cargar(args[0])
        md = tabla_md(datos, titulo=f"Medición: {Path(args[0]).name}", urls=urls, plantillas=plantillas,
                      firmas_top=firmas)
    if ruta_salida:
        Path(ruta_salida).write_text(md, encoding="utf-8")
    print(md, flush=True)
    return _codigo_comparar(antes, despues) if comparar else _codigo_medicion(datos)


if __name__ == "__main__":
    sys.excepthook = _error_inesperado
    sys.exit(main(sys.argv[1:]))
