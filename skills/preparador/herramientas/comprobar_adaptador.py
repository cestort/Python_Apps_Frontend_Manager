"""Comprueba un adaptador antes de dárselo a los agentes: cada pantalla se abre como la abrirán ellos.

Uso:
  comprobar_adaptador.py --adaptador adaptador.py [--salida comprobacion.json] [--paralelo N] [--espera-red S]
                         [--tope-pagina S] [--tope-global S] [patrón ...]

Para cada página de paginas(): navegador limpio en el tema principal, preparar(page, nombre, url), y entonces:
- código de respuesta: 200, o el de ESTADOS_ESPERADOS del adaptador ({"errores__404": 404});
- tipo HTML y que no redirige a otra ruta (una sesión que no entra acaba en el formulario de acceso con 200: por eso
  se compara la ruta final con la pedida);
- **networkidle**: las herramientas de los agentes (auditar, capturar, contraste) esperan a que la red quede quieta,
  con un tope de 20 s. Una pantalla que no llega en --espera-red s (8 por defecto) se marca, con las peticiones que
  siguen abiertas: un sondeo largo (un fetch que el servidor retiene) la deja colgada. Un EventSource (SSE) NO la
  cuelga (Playwright 1.62 lo excluye: medido), pero se avisa de las pantallas que lo abren, porque pinta avisos en
  mitad de una captura. Se sigue midiendo con «load», pero es un problema: apágalo en los ajustes de prueba;
- **LISTO** del adaptador ({"patrón*": "selector CSS" | "js:expresión"}): la condición de que la pantalla ya pintó
  lo suyo (Vue/Alpine montados, una tabla cargada). Si no se cumple en --espera-red s, es un problema;
- errores de la consola y peticiones que fallan (404 de estáticos, CDN sin red);
- texto visible: una página en blanco o con la página de depuración del marco no vale;
- variantes: una pantalla «base__variante» con el mismo texto que «base» se avisa (el modo de sesión no hace nada,
  o la pantalla no depende de él).
También: que el servidor responde, que se para al terminar (nada queda escuchando en el puerto) y cuánto tarda.
Topes: --tope-pagina (45 s) por pantalla y --tope-global (1800 s); lo que no se pudo abrir sale como «no
comprobada» y NUNCA cuenta como bien. Códigos de salida: 1 si alguna pantalla falla o el servidor no se para al
terminar; 3 si alguna quedó sin comprobar (manda sobre el 1); 2 uso incorrecto; 4 el servidor no arranca.
Navegadores en paralelo: 3 como mucho (--paralelo).
"""
import importlib.util
import inspect
import json
import socket
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8", errors="replace")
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
if "--adaptador" not in args or "-h" in args or "--help" in args:
    print(__doc__)
    sys.exit(0 if ("-h" in args or "--help" in args) else 2)


def opcion(nombre, defecto=None, tipo=str):
    if nombre in args:
        i = args.index(nombre)
        v = args[i + 1]
        del args[i:i + 2]
        return tipo(v)
    return defecto


ruta = Path(opcion("--adaptador")).resolve()
salida = opcion("--salida")
paralelo = min(3, opcion("--paralelo", 3, int))
espera_red = opcion("--espera-red", 8.0, float)
tope_pagina = opcion("--tope-pagina", 45.0, float)
tope_global = opcion("--tope-global", 1800.0, float)

from playwright.sync_api import TimeoutError as TiempoAgotado  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

spec = importlib.util.spec_from_file_location("adaptador_proyecto", ruta)
adaptador = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adaptador)
paginas = adaptador.paginas(args)
temas = getattr(adaptador, "TEMAS", None) or ["claro", "oscuro"]
esquema = {"claro": "light", "oscuro": "dark"}[temas[0]]
idioma = getattr(adaptador, "IDIOMA", "es-ES")
LISTO = getattr(adaptador, "LISTO", {}) or {}
ESPERADOS = getattr(adaptador, "ESTADOS_ESPERADOS", {}) or {}
DEPURACION = ("Traceback", "Exception Value", "Page not found (404)", "Server Error (500)", "Whoops", "Stack trace",
              "Werkzeug Debugger", "jinja2.exceptions")
INICIO = time.time()


def _casa(nombre, patron):
    return nombre == patron or (patron.endswith("*") and nombre.startswith(patron[:-1]))


def listo_de(nombre):
    """La condición más concreta que casa con el nombre (el patrón exacto gana al de asterisco más largo)."""
    casan = [p for p in LISTO if _casa(nombre, p)]
    return LISTO[max(casan, key=lambda p: (p == nombre, len(p)))] if casan else None


def esperado_de(nombre):
    casan = [p for p in ESPERADOS if _casa(nombre, p)]
    return ESPERADOS[max(casan, key=lambda p: (p == nombre, len(p)))] if casan else 200


def preparar(page, nombre, url):
    if hasattr(adaptador, "preparar"):
        n = len(inspect.signature(adaptador.preparar).parameters)
        adaptador.preparar(page, *((nombre, url)[:max(0, n - 1)]))


def lote(parte, indice):
    out = []
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        ctx = nav.new_context(color_scheme=esquema, locale=idioma)
        for k, (nombre, url) in enumerate(parte, 1):
            fila = {"pagina": nombre, "url": url}
            if time.time() - INICIO > tope_global:
                fila["no_comprobada"] = f"tope global de {tope_global:g} s agotado"
                fila["problemas"] = [fila["no_comprobada"]]
                fila.update(consola=[], fallidas=[], flujos_de_eventos=[], segundos=0)   # las mismas claves que las demás
                out.append(fila)
                continue
            page = ctx.new_page()
            consola, fallidas, abiertas, flujos = [], [], {}, []
            page.on("console", lambda m, c=consola: c.append(m.text[:160]) if m.type == "error" else None)
            # un vídeo o audio que el navegador corta él mismo (ERR_ABORTED) no es un fallo
            page.on("requestfailed", lambda r, f=fallidas, a=abiertas: (a.pop(id(r), None), None if (
                r.resource_type == "media" or "ERR_ABORTED" in (r.failure or "")) else f.append(r.url[:160])))
            page.on("request", lambda r, a=abiertas: a.__setitem__(id(r), (r.resource_type, r.url[:140])))
            page.on("requestfinished", lambda r, a=abiertas: a.pop(id(r), None))
            page.on("response", lambda r, f=fallidas, fl=flujos: (
                f.append(f"{r.status} {r.url[:150]}") if r.status >= 400 else None,
                fl.append(r.url[:140]) if "event-stream" in (r.headers.get("content-type") or "") else None))
            t0 = time.time()
            esperado = esperado_de(nombre)
            try:
                preparar(page, nombre, url)
                resp = page.goto(url, wait_until="load", timeout=tope_pagina * 1000)
                fila["estado"] = resp.status if resp else None
                fila["tipo"] = (resp.headers.get("content-type", "") if resp else "").split(";")[0]
                t_red = time.time()
                try:
                    page.wait_for_load_state("networkidle", timeout=espera_red * 1000)
                    fila["networkidle"] = round(time.time() - t_red, 1)
                except TiempoAgotado:
                    fila["networkidle"] = None
                    pendientes = [f"{t} {u}" for t, u in abiertas.values()]
                    fila["sin_networkidle"] = (["flujo de eventos (SSE): " + u for u in flujos] + pendientes)[:5] \
                        or ["(ninguna petición visible abierta: sondeo periódico o websocket)"]
                cond = listo_de(nombre)
                if cond:
                    t_l = time.time()
                    try:
                        if cond.startswith("js:"):
                            page.wait_for_function(cond[3:], timeout=espera_red * 1000)
                        else:
                            page.wait_for_selector(cond, state="attached", timeout=espera_red * 1000)
                        fila["listo"] = round(time.time() - t_l, 1)
                    except TiempoAgotado:
                        fila["listo"] = None
                        fila["listo_falla"] = cond
                page.wait_for_timeout(300)
                pedida = urllib.parse.urlparse(url).path.rstrip("/")
                final = urllib.parse.urlparse(page.url).path.rstrip("/")
                fila["redirige_a"] = page.url if final != pedida else ""
                texto = page.evaluate("document.body ? document.body.innerText : ''")
                fila["texto"] = len(texto.strip())
                fila["huella_texto"] = hash(" ".join(texto.split()))
                fila["depuracion"] = next((d for d in DEPURACION if d in texto), "")
            except Exception as e:  # noqa: BLE001
                fila["error"] = f"{type(e).__name__}: {str(e).splitlines()[0][:140]}"
            fila["segundos"] = round(time.time() - t0, 1)
            fila["flujos_de_eventos"] = flujos[:3]
            fila["consola"] = consola[:5]
            # las respuestas con el estado esperado (una 404 a propósito) no cuentan como petición fallida
            fila["fallidas"] = [x for x in fallidas if not (esperado != 200 and x.startswith(f"{esperado} {url}"))][:5]
            problemas = []
            if fila.get("error"):
                problemas.append(fila["error"])
            if fila.get("estado") != esperado and not fila.get("error"):
                problemas.append(f"estado {fila.get('estado')}" + (f" (se esperaba {esperado})" if esperado != 200 else ""))
            if fila.get("tipo") and "html" not in fila["tipo"]:
                problemas.append(f"tipo {fila['tipo']}")
            if fila.get("redirige_a"):
                problemas.append(f"redirige a {fila['redirige_a']}")
            if fila.get("depuracion"):
                problemas.append(f"página de depuración ({fila['depuracion']})")
            if fila.get("texto", 1) < 20 and not fila.get("error"):
                problemas.append("casi sin texto")
            if "sin_networkidle" in fila:
                problemas.append(f"no llega a networkidle en {espera_red:g} s ({fila['sin_networkidle'][0]})")
            if fila.get("listo_falla"):
                problemas.append(f"no llega a LISTO ({fila['listo_falla']}) en {espera_red:g} s")
            fila["problemas"] = problemas
            out.append(fila)
            page.close()
            print(f"  [{indice}] {k}/{len(parte)} {nombre}: {'✓' if not problemas else '✗ ' + problemas[0]} "
                  f"({fila['segundos']} s)", flush=True)
        nav.close()
    return out


def puerto_libre():
    base = getattr(adaptador, "BASE", "")
    p = urllib.parse.urlparse(base).port if base else None
    if not p:
        return None
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", p)) != 0


print(f"{len(paginas)} pantallas · tema {temas[0]} · {paralelo} navegadores · networkidle {espera_red:g} s · "
      f"LISTO {len(LISTO)} · estados esperados {len(ESPERADOS)}", flush=True)
if hasattr(adaptador, "arrancar"):
    _arrancar(adaptador)
print(f"servidor arriba en {round(time.time() - INICIO)} s", flush=True)
try:
    partes = [p for p in (paginas[k::paralelo] for k in range(paralelo)) if p]
    with ThreadPoolExecutor(len(partes) or 1) as ex:
        filas = [f for parte in ex.map(lote, partes, range(1, len(partes) + 1)) for f in parte]
finally:
    if hasattr(adaptador, "parar"):
        adaptador.parar()
time.sleep(1)
libre = puerto_libre()

# una variante («__vacio», «__otro_usuario»…) que sale con el MISMO texto que su pantalla base no enseña lo que
# promete: o el modo de sesión no funciona, o la pantalla no depende de él. Se avisa; lo decide quien prepara.
por_nombre = {f["pagina"]: f for f in filas}
iguales_a_la_base = []
for f in filas:
    if "__" not in f["pagina"]:
        continue
    base = f["pagina"].rsplit("__", 1)[0]
    if base in por_nombre and f.get("huella_texto") and f.get("huella_texto") == por_nombre[base].get("huella_texto"):
        iguales_a_la_base.append(f"{f['pagina']} = {base}")
malas = [f for f in filas if f["problemas"]]
no_comprobadas = [f for f in filas if f.get("no_comprobada")]
sin_red = [f for f in filas if "sin_networkidle" in f]
con_consola = [f for f in filas if f["consola"] or f["fallidas"]]
print(f"{len(filas)} pantallas en {round(time.time() - INICIO)} s · con problemas: {len(malas)} (sin comprobar: "
      f"{len(no_comprobadas)}; sin networkidle: {len(sin_red)}) · con errores de consola o peticiones fallidas: "
      f"{len(con_consola)}", flush=True)
for f in malas[:40]:
    print(f"  ✗ {f['pagina']}: {'; '.join(f['problemas'])}")
for f in con_consola[:15]:
    print(f"  · {f['pagina']}: consola {len(f['consola'])}, fallidas {len(f['fallidas'])}  {(f['fallidas'] or f['consola'])[0]}")
con_flujo = [f for f in filas if f.get("flujos_de_eventos")]
if con_flujo:
    print(f"  · {len(con_flujo)} pantallas abren un flujo de eventos (SSE: {con_flujo[0]['flujos_de_eventos'][0]}). No impide "
          f"networkidle (Playwright lo excluye), pero puede pintar avisos en mitad de una captura: mejor apagado.")
for x in iguales_a_la_base[:20]:
    print(f"  ≈ variante igual que su base: {x}")
if no_comprobadas:
    print(f"  ⚠ {len(no_comprobadas)} pantallas SIN COMPROBAR por el tope global: {', '.join(f['pagina'] for f in no_comprobadas[:10])}")
if libre is False:
    print("  ✗ el servidor sigue escuchando después de parar(): revisa parar() (en Windows, cerrar el árbol de procesos)")
elif libre:
    print("  ✓ el servidor se paró y el puerto quedó libre")
if salida:
    Path(salida).write_text(json.dumps({"filas": filas, "puerto_libre_al_final": libre,
                                        "variantes_iguales_a_la_base": iguales_a_la_base,
                                        "no_comprobadas": [f["pagina"] for f in no_comprobadas],
                                        "opciones": {"espera_red": espera_red, "tope_pagina": tope_pagina,
                                                     "tope_global": tope_global, "paralelo": paralelo}},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
if no_comprobadas:
    print(f"Código de salida 3: {len(no_comprobadas)} pantallas sin comprobar; no cuentan como bien.", flush=True)
    sys.exit(3)
sys.exit(1 if malas or libre is False else 0)
