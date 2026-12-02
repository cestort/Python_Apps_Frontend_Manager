"""Recaptura una muestra de las capturas de un agente y la compara al píxel con las suyas.

Uso:
  muestra.py <capturas_del_agente> <salida> --adaptador adaptador.py [--paginas N] [--elegir pag1,pag2,...]
             [--ignorar x0,y0,x1,y1 ...] [--sin-zonas-vivas] [--tope S] [opciones de capturar.py]

Las opciones de captura del agente se repiten tal cual (si no, todo sale «distinta: tamaño»): TODO lo que no sea de
muestra.py pasa a capturar.py (--sin-animaciones, --entera, --reloj ISO, --esperar MS, --listo SELECTOR, --css REGLAS,
--solo …, --abrir modales,menus,avisos, --abrir-max N, --sin X, --anchos …, --paralelo N). Sin --solo, los TEMAS del
adaptador y el móvil, como capturar.py.

Zonas vivas: lo que cambia solo entre dos capturas del mismo código (un reloj en la banda) se aparta antes de comparar:
  - las que declara el adaptador en ZONAS_VIVAS = [".reloj", …] (selectores CSS): muestra.py abre cada página
    elegida con la misma ventana, tema e idioma que capturar.py, mide dónde caen y las pinta igual en las dos capturas.
    Cuesta un arranque más del servidor. --sin-zonas-vivas no las aparta (para ver si el reloj es lo único distinto);
  - las de --ignorar x0,y0,x1,y1 (rectángulos a mano, en píxeles de la captura), en todas las capturas.
La salida dice qué se apartó y en cuántas capturas: una zona apartada no se ha comparado.

Sirve para probar de dónde salieron las capturas del agente: si sus «después» salen de la copia (y no del original
por un choque de puertos o una variable mal puesta), tus capturas de la copia salen iguales al píxel a las suyas.
Haz lo mismo con sus «antes» contra el original.

- Elige N páginas (por defecto 10) repartidas por orden alfabético entre las que hay en <capturas_del_agente>
  (ficheros <página>__<variante>.png, también los de --abrir: <página>__<variante>__modal-x.png), o las de --elegir.
  Mezcla adrede las que el agente dice que cambian y las que dice que no: pasa las dos listas con --elegir.
- Las captura con `capturar.py` de la skill estilista, con el mismo adaptador, en <salida>/capturas.
- Compara cada par: «igual» (0 píxeles distintos, con tolerancia 2 por canal), «distinta» (% de píxeles) o
  «falta». Una página con animación por JavaScript puede salir distinta sin culpa del agente: míralo antes de
  concluir. Las piezas abiertas (--abrir) que el agente tiene y tú no, o al revés, salen como «falta» por lado.

Códigos de salida: 0 todas iguales; 1 alguna distinta; 3 alguna sin comparar (falla de capturar.py, o falta de un
lado; manda sobre el 1); 2 uso incorrecto; 4 capturar.py no terminó o falló, o el servidor no arrancó.

Antes de lanzarla, comprueba que el puerto del adaptador está libre (netstat) y que «origen servido» es el árbol que
quieres medir.
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arboles  # noqa: E402

arboles.consola_utf8()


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
if {"-h", "--help"} & set(args) or len(args) < 4 or "--adaptador" not in args:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)
agente, salida = Path(arboles.ruta_local(args.pop(0))), Path(arboles.ruta_local(args.pop(0)))


def opcion(nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


def bandera(nombre):
    if nombre in args:
        args.remove(nombre)
        return True
    return False


adaptador = arboles.ruta_local(opcion("--adaptador"))
n = int(opcion("--paginas", "10"))
elegidas = opcion("--elegir")
elegidas = elegidas.split(",") if elegidas else None
sin_zonas = bandera("--sin-zonas-vivas")
tope = float(opcion("--tope", "1800"))
ignorar = []
while "--ignorar" in args:
    i = args.index("--ignorar")
    del args[i]
    while i < len(args) and re.fullmatch(r"\d+,\d+,\d+,\d+", args[i]):
        ignorar.append(tuple(int(v) for v in args.pop(i).split(",")))
pasar = args          # lo que queda, a capturar.py tal cual
if "--paralelo" not in pasar:
    pasar += ["--paralelo", "3"]      # capturar.py usa 4 por defecto; en una máquina compartida, 3 como mucho
abiertas = "--abrir" in pasar

capturar = Path(__file__).resolve().parents[2] / "estilista" / "herramientas" / "capturar.py"
if not capturar.exists():
    _salir(2, f"No encuentro {capturar}: la muestra usa las herramientas de la skill estilista.")

VARIANTE = re.compile(r"^(.*)__(claro|oscuro|movil|ancho\d+)((?:__(?:sin|(?:modal|menu|aviso)-.+?))?(?:__pieza)?)\.png$")


def pagina_de(nombre):
    m = VARIANTE.match(nombre)
    return (m.group(1), m.group(2), m.group(3)) if m else (None, None, None)


paginas = sorted({pagina_de(p.name)[0] for p in agente.glob("*.png")} - {None})
if not paginas:
    _salir(2, f"No hay capturas <página>__<variante>.png en {agente}")
if elegidas:
    muestra = [p for p in elegidas if p in paginas]
    faltan = [p for p in elegidas if p not in paginas]
    if faltan:
        print(f"Sin captura del agente (no se comparan): {', '.join(faltan)}")
else:
    paso = max(1, len(paginas) // n)
    muestra = paginas[::paso][:n]
print(f"Muestra: {len(muestra)} de {len(paginas)} páginas", flush=True)
if abiertas:
    suyas_abiertas = [p for p in agente.glob("*.png") if pagina_de(p.name)[0] in muestra and pagina_de(p.name)[2]]
    print(f"--abrir: el agente tiene {len(suyas_abiertas)} capturas de piezas abiertas en la muestra", flush=True)

destino = salida / "capturas"
orden = [sys.executable, str(capturar), str(destino), "--adaptador", adaptador] + pasar
print("capturando: " + " ".join(Path(x).name if i < 2 else x for i, x in enumerate(orden)) + f" + {len(muestra)} páginas",
      flush=True)
t0 = time.time()
try:
    r = subprocess.run(orden + muestra, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=tope)
except subprocess.TimeoutExpired:
    _salir(4, f"capturar.py no terminó en {tope:.0f} s (--tope): no se compara nada. Sube --tope o elige menos páginas.")
origen = next((l for l in (r.stdout + r.stderr).splitlines() if l.startswith("origen servido")), "origen servido: ?")
print(f"{origen} · capturas en {time.time() - t0:.0f} s", flush=True)
if r.returncode not in (0, 3):
    print(r.stdout[-2000:], r.stderr[-2000:])
    _salir(2 if r.returncode == 2 else 4, "capturar.py falló")
if r.returncode == 3:
    print("capturar.py anotó fallos (ver capturas/fallos.txt): esas capturas no se comparan", flush=True)

# ---------------------------------------------------------------- zonas vivas del adaptador

zonas = {}          # nombre de fichero -> [rectángulos]
selectores = []
if not sin_zonas:
    m = arboles.cargar_adaptador(adaptador, None, "adaptador_muestra")
    selectores = list(getattr(m, "ZONAS_VIVAS", None) or [])
    if selectores:
        from playwright.sync_api import sync_playwright

        CAJAS = """(sels) => { const out = [];
          for (const s of sels) for (const e of document.querySelectorAll(s)) {
            const r = e.getBoundingClientRect(); if (!r.width || !r.height) continue;
            out.push([r.left + scrollX - 2, r.top + scrollY - 2, r.right + scrollX + 2, r.bottom + scrollY + 2]); }
          return out; }"""
        temas = [x for x in (getattr(m, "TEMAS", None) or ["claro", "oscuro"]) if x in ("claro", "oscuro")]
        esquema = {"claro": "light", "oscuro": "dark"}
        mias = sorted(destino.glob("*.png"))
        # cada (página, variante) se mide una vez con la ventana de capturar.py
        pedir = {}
        for f in mias:
            pg, var, _ = pagina_de(f.name)
            if not pg:
                continue
            if var in ("claro", "oscuro"):
                conf = (esquema[var], 1440, 900)
            elif var == "movil":
                conf = (esquema[temas[0]], 390, 844)
            else:
                conf = (esquema[temas[0]], int(var[5:]), 900)
            pedir.setdefault((pg, conf), []).append(f.name)
        urls = dict(m.paginas(sorted({pg for pg, _ in pedir})))
        print(f"zonas vivas del adaptador ({', '.join(selectores)}): midiendo en {len(pedir)} combinaciones…", flush=True)
        _arrancar(m)
        try:
            with sync_playwright() as pw:
                nav = pw.chromium.launch()
                for (pg, (esq, w, h)), ficheros in pedir.items():
                    ctx = nav.new_context(color_scheme=esq, viewport={"width": w, "height": h},
                                          locale=getattr(m, "IDIOMA", "es-ES"))
                    page = ctx.new_page()
                    try:
                        arboles.preparar(m, page, pg, urls.get(pg))
                        page.goto(urls[pg], wait_until="load", timeout=30000)
                        page.wait_for_timeout(700)
                        cajas = [tuple(int(round(v)) for v in c) for c in page.evaluate(CAJAS, selectores)]
                    except Exception as e:  # noqa: BLE001
                        print(f"  aviso: no pude medir las zonas vivas de {pg} ({type(e).__name__}): no se apartan", flush=True)
                        cajas = []
                    finally:
                        ctx.close()
                    for f in ficheros:
                        zonas[f] = cajas
                nav.close()
        finally:
            m.parar()

# ---------------------------------------------------------------- comparar

from PIL import Image, ImageChops  # noqa: E402

iguales = distintas = faltan = 0
con_zona = 0
lineas = []
mias = sorted(destino.glob("*.png"))
for mia in mias:
    suya = agente / mia.name
    if not suya.exists():
        lineas.append(f"  falta     {mia.name} (el agente no la tiene)")
        faltan += 1
        continue
    a, b = Image.open(suya).convert("RGB"), Image.open(mia).convert("RGB")
    apartar = list(ignorar) + list(zonas.get(mia.name, []))
    if zonas.get(mia.name):
        con_zona += 1
    for x0, y0, x1, y1 in apartar:            # zonas vivas: se igualan antes de comparar
        a.paste((0, 0, 0), (max(0, x0), max(0, y0), x1, y1))
        b.paste((0, 0, 0), (max(0, x0), max(0, y0), x1, y1))
    nota = f" (apartado: {len(apartar)} zona{'s' if len(apartar) != 1 else ''})" if apartar else ""
    if a.size != b.size:
        lineas.append(f"  distinta  {mia.name}: tamaño {a.size} frente a {b.size}")
        distintas += 1
        continue
    dif = ImageChops.difference(a, b)
    if dif.getbbox() is None:
        px = 0
    else:   # algún canal cambia más de 2; recuento por histograma (rápido)
        r_, g_, b_ = dif.split()
        px = ImageChops.lighter(ImageChops.lighter(r_, g_), b_).point(lambda v: 255 if v > 2 else 0).histogram()[255]
    if px == 0:
        iguales += 1
        lineas.append(f"  igual     {mia.name}{nota}")
    else:
        distintas += 1
        caja = ImageChops.lighter(ImageChops.lighter(*dif.split()[:2]), dif.split()[2]).point(lambda v: 255 if v > 2 else 0).getbbox()
        lineas.append(f"  distinta  {mia.name}: {100 * px / (a.width * a.height):.2f} % de píxeles, en {caja}{nota}")
# lo que el agente tiene de la muestra y yo no (piezas abiertas que no salieron, variantes que no pedí)
mis_variantes = {pagina_de(f.name)[1] for f in mias}
solo_suyas = sorted(p.name for p in agente.glob("*.png")
                    if pagina_de(p.name)[0] in muestra and pagina_de(p.name)[1] in mis_variantes
                    and not (destino / p.name).exists())
for s in solo_suyas:
    lineas.append(f"  falta     {s} (yo no la tengo: ¿otra opción de captura, otra pieza abierta?)")
resumen = f"iguales {iguales}, distintas {distintas}, faltan {faltan} mías sin la suya y {len(solo_suyas)} suyas sin la mía"
apartado = []
if selectores:
    apartado.append(f"zonas vivas del adaptador ({', '.join(selectores)}) apartadas en {con_zona} de {len(mias)} capturas")
elif not sin_zonas:
    apartado.append("el adaptador no declara ZONAS_VIVAS")
else:
    apartado.append("zonas vivas sin apartar (--sin-zonas-vivas)")
if ignorar:
    apartado.append(f"--ignorar {len(ignorar)} rectángulos en todas")
print(resumen)
print("; ".join(apartado))
print("\n".join(lineas))
salida.mkdir(parents=True, exist_ok=True)
(salida / "muestra.txt").write_text("\n".join([origen, resumen, "; ".join(apartado)] + lineas) + "\n", encoding="utf-8")
(salida / "zonas_vivas.json").write_text(json.dumps({"selectores": selectores, "por_captura": zonas,
                                                      "ignorar": ignorar}, indent=1), encoding="utf-8")
if r.returncode == 3 or faltan or solo_suyas or [p for p in (elegidas or []) if p not in paginas]:
    print("Código de salida 3: hay capturas que no se compararon (fallos de capturar.py, o que faltan de un lado).",
          flush=True)
    sys.exit(3)
sys.exit(1 if distintas else 0)
