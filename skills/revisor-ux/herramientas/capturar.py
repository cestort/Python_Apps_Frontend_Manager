"""Capturas para las reglas de juicio: cada pantalla en claro, oscuro y a ancho de móvil.

Uso:
  capturar.py carpeta --adaptador adaptador.py patrón [patrón ...]
  capturar.py carpeta --urls URL [URL ...]
Con --entera (en cualquier sitio) captura la página completa (cuadros de mando largos).
Opciones (en cualquier sitio de la orden):
  --esperar MS       espera tras cargar (por defecto 400). Súbela si hay animaciones de entrada o recorridos guiados.
  --listo SELECTOR   además, espera a que aparezca ese elemento (un gráfico pintado, una tabla cargada).
  --reloj ISO        fija la hora del navegador (p. ej. 2026-11-29T10:00:00): relojes y fechas relativas no cambian
                     entre capturas.
  --altos auto|LISTA altos de ventana de escritorio (por defecto 900). «auto»: 900, 600 y los dos lados de cada corte
                     de alto de las media queries de las páginas pedidas (la unión; anchos.py). Con «900,600» deja además
                     <nombre>__<tema>__alto600.png (todo alto distinto de 900 lleva su sufijo): las ventanas bajas
                     sacan rebotes que a 900 no se ven (un menú plegado que no cabe, una barra fija que tapa medio
                     formulario). El móvil sigue a 390×844.
  --anchos auto|LISTA  barrido de anchos en el tema principal, en vez de claro/oscuro/móvil. «auto» saca de las hojas
                     CSS de cada página los cortes de sus media queries y captura a los dos lados de cada uno, más 390 y
                     1280 (anchos.py); una LISTA es «390,991,992,1280». Deja <nombre>__<tema>__<ancho>.png (a 900 de
                     alto) y <nombre>__<tema>__<ancho>x<alto>.png en los demás altos; con auto, _anchos.json con los
                     cortes de cada página. Para saber QUÉ se sale de una barra fija a cada ancho, usa barra.py.
  --abrir modales,menus,avisos
                     además, en cada pantalla de escritorio abre una a una las piezas que no se ven al cargar y captura
                     cada una abierta: <nombre>__<tema>__modal-<id>.png (el pantallazo, con el velo oscuro detrás) y
                     …__pieza.png (la pieza sola). Si el proyecto abre sus modales desde JS empaquetado (sin
                     window.bootstrap ni disparador [data-bs-toggle]), el modal se abre «a mano» con su velo
                     (.modal-backdrop de la hoja del proyecto) y la salida lo dice.
  --abrir-max N      como mucho N piezas de cada tipo por página (12).
  --enfocar N        pulsa Tab N veces en cada pantalla de escritorio (y dentro de cada modal abierto con --abrir) y
                     recorta cada control enfocado con su anillo: <nombre>__<tema>__foco-<k>.png. Con --enfocar-sel
                     SELECTOR enfoca los que casen (tras una pulsación de teclado, para que aplique :focus-visible).
                     Deja _foco.json: control, si :focus-visible lo marca, su outline y su sombra.
  --sin-animaciones  apaga transiciones y animaciones CSS.
  --tope S           tope global en segundos (1800); lo que quede sin capturar va a _fallos.txt.
  --tope-pagina S    tope de cada carga y acción en el navegador (40).
  --colgado S        si nada avanza en S segundos (120), el vigilante corta: escribe en _fallos.txt la captura que se
                     quedó colgada y las que faltaban, con su página, tema y alto, y sale con código 4.
Deja <nombre>__claro.png, __oscuro.png y __movil.png (la ventana, no la página entera, para que se lean).

Si falla una captura (una página que no carga, un tema, un ancho), la anota y sigue con las demás: al final dice
cuáles fallaron, las deja en _fallos.txt dentro de la carpeta y sale con código 3 (algo quedó sin capturar).
Códigos de salida: 0 todo capturado; 2 uso incorrecto; 3 alguna captura falló; 4 cortó el vigilante o el servidor
no arrancó. No juzga nada: nunca sale con 1.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun_navegador as cn  # noqa: E402

cn.utf8()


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
    sys.exit(0)
entera = "--entera" in args
args = [a for a in args if a != "--entera"]
quietas = "--sin-animaciones" in args
args = [a for a in args if a != "--sin-animaciones"]


def _opcion(nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        if i + 1 >= len(args):
            _salir(2, f"{nombre} necesita un valor")
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return defecto


espera = int(_opcion("--esperar", "400"))
listo = _opcion("--listo")
reloj = _opcion("--reloj")
anchos_op = _opcion("--anchos")
altos_op = _opcion("--altos", "900")
if altos_op == "auto":
    altos = None                    # se calculan con anchos.py al abrir las páginas (900, 600 y los cortes de alto)
else:
    try:
        altos = [int(x) for x in altos_op.split(",") if x.strip()]
    except ValueError:
        _salir(2, "--altos espera «auto» o una lista de enteros separados por comas (900,600)")
    if not altos:
        _salir(2, "--altos: la lista está vacía")
abrir = [x.strip() for x in (_opcion("--abrir") or "").split(",") if x.strip()]
abrir_max = int(_opcion("--abrir-max", "12"))
enfocar_n = int(_opcion("--enfocar", "0"))
enfocar_sel = _opcion("--enfocar-sel")
tope = float(_opcion("--tope", "1800"))
tope_pagina = float(_opcion("--tope-pagina", "40"))
colgado = float(_opcion("--colgado", "120"))
for x in abrir:
    if x not in ("modales", "menus", "avisos"):
        _salir(2, f"--abrir: «{x}» no es modales, menus ni avisos")
if len(args) < 3:
    _salir(2, __doc__)
carpeta = Path(args.pop(0))
carpeta.mkdir(parents=True, exist_ok=True)
(carpeta / "_fallos.txt").unlink(missing_ok=True)     # el de una tanda anterior no vale para esta
adaptador = None
if args[0] == "--adaptador":
    adaptador = cn.cargar_adaptador(args[1])
    paginas = adaptador.paginas(args[2:])
else:
    paginas = [(u.rstrip("/").rsplit("/", 1)[-1] or "inicio", u) for u in args[1:]]
lista_anchos = None
if anchos_op and anchos_op != "auto":
    try:
        lista_anchos = sorted({int(x) for x in anchos_op.split(",") if x.strip()})
    except ValueError:
        _salir(2, "--anchos espera «auto» o una lista de enteros separados por comas (390,991,992,1280)")

import piezas  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

SIN_ANIMACIONES = ("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');"
                   "s.textContent='*,*::before,*::after{transition:none!important;animation:none!important;"
                   "caret-color:transparent!important}';document.head.appendChild(s)})")


def _abrir(ctx, nombre, url, ancho=None, alto=900):
    page = ctx.new_page()
    page.set_default_timeout(tope_pagina * 1000)
    if ancho:
        page.set_viewport_size({"width": ancho, "height": alto})
    if reloj:
        page.clock.set_fixed_time(reloj)
    cn.preparar(adaptador, page, nombre, url)
    # una página de error no es la pantalla pedida: falla con el motivo, salvo que el adaptador la declare en
    # ESTADOS_ESPERADOS (nombre exacto o patrón); un servidor que no responde, también
    try:
        cn.ir(page, url, adaptador, nombre, que="CAPTURADA", wait_until="networkidle",
              timeout=max(20000, tope_pagina * 1000))
    except Exception:
        page.close()
        raise
    if listo:
        try:
            page.wait_for_selector(listo, timeout=15000)
        except Exception:  # noqa: BLE001
            cn.aviso(f"aviso: {nombre}: no apareció {listo}")
    page.wait_for_timeout(espera)
    page.evaluate("window.scrollTo(0, 0)")
    return page


def _nombre_alto(alto):
    return "" if alto == 900 else f"__alto{alto}"


fallos, avisos, foco = [], [], []
cortes_por_pagina = {}
hechas = 0
abiertas = 0
temas = cn.temas_del(adaptador) if adaptador else ["claro", "oscuro"]
idioma = getattr(adaptador, "IDIOMA", "es-ES") if adaptador else "es-ES"
origen = cn.origen_servido(adaptador)
if origen:
    cn.avance(f"origen servido: {origen}")
inicio = time.time()


hechas_nombres = set()    # «página captura» ya hechas
plan = []                 # «página captura» previstas (en el barrido de anchos se añaden al saber los anchos)


def al_cortar():
    lineas = [f"CORTE del vigilante ({colgado:.0f} s sin avance): una llamada al navegador no volvió."]
    lineas += [f"colgada: {x.get('pagina')} {x.get('captura', '')} {('pieza ' + x['pieza']) if x.get('pieza') else ''}".rstrip()
               for x in topes.en_curso()]
    colgadas = {f"{x.get('pagina')} {x.get('captura', '')}" for x in topes.en_curso()}
    faltan = [x for x in plan if x not in hechas_nombres and x not in colgadas]
    lineas += [f"sin capturar: {x}" for x in faltan]
    paginas_vistas = {x.split(" ")[0] for x in plan}
    lineas += [f"sin capturar: {n} (sin empezar)" for n, _ in paginas if n not in paginas_vistas]
    (carpeta / "_fallos.txt").write_text("\n".join(fallos + lineas) + "\n", encoding="utf-8")
    if adaptador and hasattr(adaptador, "parar"):
        adaptador.parar()


topes = cn.Topes(tope, 0, colgado, al_cortar)


def _agotado(que):
    if topes.global_agotado():
        fallos.append(f"sin capturar (tope global de {tope:.0f} s): {que}")
        return True
    return False


def _nuevo_ctx(nav, esquema, ancho, alto):
    ctx = nav.new_context(color_scheme=esquema, viewport={"width": ancho, "height": alto}, locale=idioma)
    if quietas:
        ctx.add_init_script(SIN_ANIMACIONES)
    return ctx


if adaptador and hasattr(adaptador, "arrancar"):
    _arrancar(adaptador)
topes.armar()
try:
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        if altos is None:
            # --altos auto: los altos que propone anchos.py para las páginas pedidas (la unión)
            import anchos as _anchos
            ctx = _nuevo_ctx(nav, cn.ESQUEMA[temas[0]], 1440, 900)
            conjunto = set()
            for nombre, url in paginas:
                topes.vivo(pagina=nombre, captura="cortes de alto")
                page = None
                try:
                    page = _abrir(ctx, nombre, url)
                    conjunto.update(_anchos.proponer_altos(_anchos.cortes_completos(page)["alto"]))
                except Exception as e:  # noqa: BLE001
                    fallos.append(f"{nombre} (cortes de alto): {type(e).__name__}: {str(e).splitlines()[0][:120]}")
                finally:
                    if page:
                        page.close()
            ctx.close()
            altos = sorted(conjunto | {900, 600}, key=lambda h: (h != 900, h))
            cn.avance(f"altos (auto): {', '.join(map(str, altos))}")
        if anchos_op:
            # barrido de anchos: tema principal, una captura por ancho (y alto)
            import anchos as _anchos
            tema = temas[0]
            ctx = _nuevo_ctx(nav, cn.ESQUEMA[tema], 1440, altos[0])
            for nombre, url in paginas:
                lista = lista_anchos
                if lista is None:
                    page = None
                    try:
                        page = _abrir(ctx, nombre, url)
                        cortes, no_leidas = _anchos.cortes_de_pagina(page)
                        lista = _anchos.proponer(cortes)
                        cortes_por_pagina[nombre] = {"anchos": lista, "cortes": cortes, "hojas_no_leidas": no_leidas}
                        cn.avance(f"{nombre}: anchos {', '.join(map(str, lista))}" + (f" ({len(no_leidas)} hojas sin leer)" if no_leidas else ""))
                    except Exception as e:  # noqa: BLE001
                        fallos.append(f"{nombre} (cortes): {type(e).__name__}: {str(e).splitlines()[0][:120]}")
                        cn.aviso(f"FALLO {fallos[-1]}")
                        continue
                    finally:
                        if page:
                            page.close()
                plan.extend(f"{nombre} {tema} {ancho}x{alto}" for alto in altos for ancho in lista)
                for alto in altos:
                    for ancho in lista:
                        if _agotado(f"{nombre} {tema} {ancho}x{alto}"):
                            continue
                        page = None
                        try:
                            topes.vivo(pagina=nombre, captura=f"{tema} {ancho}x{alto}")
                            page = _abrir(ctx, nombre, url, ancho, alto)
                            sufijo = f"{ancho}" if alto == 900 else f"{ancho}x{alto}"
                            destino = carpeta / f"{nombre}__{tema}__{sufijo}.png"
                            page.screenshot(path=str(destino), full_page=entera)
                            hechas += 1
                            hechas_nombres.add(f"{nombre} {tema} {ancho}x{alto}")
                            topes.vivo()
                            cn.avance(destino)
                        except Exception as e:  # noqa: BLE001 — una captura que falla no para la tanda
                            fallos.append(f"{nombre} {tema} {ancho}x{alto}px: {type(e).__name__}: {str(e).splitlines()[0][:120]}")
                            cn.aviso(f"FALLO {fallos[-1]}")
                        finally:
                            if page:
                                page.close()
            ctx.close()
        else:
            configs = [(x, cn.ESQUEMA[x], 1440, alto) for alto in altos for x in temas] + [("movil", cn.ESQUEMA[temas[0]], 390, 844)]
            plan.extend(f"{n} {c + (_nombre_alto(a) if c != 'movil' else '')}" for c, _, _, a in configs for n, _ in paginas)
            for config, esquema, ancho, alto in configs:
                ctx = _nuevo_ctx(nav, esquema, ancho, alto)
                for nombre, url in paginas:
                    etiqueta = config + (_nombre_alto(alto) if config != "movil" else "")
                    if _agotado(f"{nombre} {etiqueta}"):
                        continue
                    page = None
                    try:
                        topes.vivo(pagina=nombre, captura=etiqueta)
                        page = _abrir(ctx, nombre, url)
                        destino = carpeta / f"{nombre}__{etiqueta}.png"
                        page.screenshot(path=str(destino), full_page=entera)
                        hechas += 1
                        topes.vivo()
                        cn.avance(destino)

                        def vivo_pieza(nombre=nombre, etiqueta=etiqueta, **k):
                            topes.vivo(pagina=nombre, captura=etiqueta, **k)
                        if config != "movil" and (enfocar_n or enfocar_sel):
                            hechas += piezas.enfocar(page, destino, enfocar_n, enfocar_sel, abrir_max, foco, vivo=vivo_pieza)
                            page.keyboard.press("Escape")
                            page.reload(wait_until="networkidle")
                            page.wait_for_timeout(espera)
                        if config != "movil" and abrir:
                            def recargar(page=page):
                                page.reload(wait_until="networkidle")
                                page.wait_for_timeout(espera)
                            abiertas += piezas.abrir_piezas(page, destino, abrir, abrir_max, recargar, avisos, fallos, set(),
                                                            enfocar_n, enfocar_sel, foco, vivo=vivo_pieza)
                        hechas_nombres.add(f"{nombre} {etiqueta}")
                        topes.vivo()
                    except Exception as e:  # noqa: BLE001 — una captura que falla no para la tanda
                        fallos.append(f"{nombre} {etiqueta}: {type(e).__name__}: {str(e).splitlines()[0][:120]}")
                        cn.aviso(f"FALLO {fallos[-1]}")
                    finally:
                        if page:
                            page.close()
                ctx.close()
        nav.close()
finally:
    topes.terminar()
    if adaptador and hasattr(adaptador, "parar"):
        adaptador.parar()
if cortes_por_pagina:
    (carpeta / "_anchos.json").write_text(json.dumps(cortes_por_pagina, ensure_ascii=False, indent=1), encoding="utf-8")
piezas.escribir_manifiesto(carpeta / "_foco.json", foco)
for a in avisos:
    cn.aviso("aviso: " + a)
sin_fv = [f for f in foco if f.get("captura") and not f.get("focus_visible")]
cn.avance(f"capturas hechas: {hechas}" + (f" (con {abiertas} piezas abiertas)" if abrir else "")
          + (f" · foco: {len([f for f in foco if f.get('captura')])} controles en _foco.json, {len(sin_fv)} sin :focus-visible" if foco else "")
          + f" · fallidas: {len(fallos)} · {round(time.time() - inicio)} s")
if fallos:
    (carpeta / "_fallos.txt").write_text("\n".join(fallos) + "\n", encoding="utf-8")
    cn.avance("fallaron (en _fallos.txt):\n  " + "\n  ".join(fallos))
    sys.exit(3)                         # capturas fallidas: algo quedó sin capturar
