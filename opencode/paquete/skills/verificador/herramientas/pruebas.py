"""El total de pruebas de un proyecto, dicho como lo que es: definidas en el código, recogidas por el ejecutor y
ejecutadas. Son tres cifras distintas y un informe que dice «N pruebas» tiene que decir cuál.

Uso:
  pruebas.py --raiz <carpeta> [--patron "test_*.py,*_test.py"] [--recogidas collect.txt | --recoger "<orden>"]
             [--resultado salida.txt|junit.xml ...] [--salida pruebas.json]

  definidas   contadas en el código con el AST, sin ejecutar nada: funciones test* de módulo, métodos test* de las
              clases Test* (pytest) y de las subclases de TestCase (unittest, Django), en los ficheros del patrón
              (por defecto test_*.py y *_test.py; para Django, «test*.py»). Una función parametrizada cuenta 1 aquí.
  recogidas   las que el ejecutor encuentra de verdad: la salida de `pytest --collect-only -q` (--recogidas fichero,
              o --recoger "orden" para lanzarla aquí; solo recoge, no corre ninguna prueba). Sube con
              @pytest.mark.parametrize y baja con los módulos que no cargan (una dependencia que falta: sus pruebas no
              existen para el ejecutor, y el «total» del informe las pierde sin decirlo).
  ejecutadas  lo que dice el resumen de una pasada (--resultado, se puede repetir): «5 failed, 732 passed,
              5 skipped, 1 error» de pytest, «Ran 190 tests … FAILED (failures=16, skipped=3)» de Django/unittest, o un
              JUnit XML.

--recoger "<orden>" [--proyecto DIR]: la orden NO corre en el árbol que se analiza (recoger importa el proyecto, y
importar escribe: en una aplicación Flask dejó tests/.secret_key). Se copia DIR (por defecto, la carpeta que contiene --raiz;
sin .git, node_modules ni venv) a una carpeta temporal, la orden corre allí y la copia se borra; la salida dice qué
ficheros escribió la recogida. Escribe la orden con rutas relativas a DIR («python -m pytest --collect-only -q
tests»). Si la orden falla o no da un recuento, lo dice con sus últimas líneas y sale con código 3 (no medido; 4 si
la orden no terminó en 900 s y 2 si no se pudo lanzar): nunca «?» en silencio. --recogidas con un fichero que no
trae recuento, igual (3).

Ejemplo real (una aplicación Flask, 29-11-2026): 747 definidas en el código (AST), 742 recogidas y ejecutadas
(tests/utils/test_uploaders.py no carga sin moto: 7 pruebas que no corren; y 2 parametrizadas suben la recogida) y
749 si cargara ese módulo (742 + 7). «742 pruebas» era cierto como ejecutadas y falso como «el total del proyecto»;
«749» no son las definidas en el código. La salida dice qué fichero explica cada diferencia.
"""
import ast
import fnmatch
import json
import re
import shlex
import shutil
import subprocess
import tempfile
import sys
import xml.etree.ElementTree as ET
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
if {"-h", "--help"} & set(args) or "--raiz" not in args:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)


def local(p):
    m = re.match(r"^/([a-zA-Z])/(.*)$", p or "")
    return f"{m.group(1)}:/{m.group(2)}" if m else p


def opcion(nombre):
    return args[args.index(nombre) + 1] if nombre in args else None


def opciones(nombre):
    return [args[i + 1] for i, a in enumerate(args) if a == nombre and i + 1 < len(args)]


raiz = Path(local(opcion("--raiz"))).resolve()
patrones = (opcion("--patron") or "test_*.py,*_test.py").split(",")
recogidas_f, recoger = local(opcion("--recogidas")), opcion("--recoger")
resultados_f = [local(x) for x in opciones("--resultado")]
salida = local(opcion("--salida"))
FUERA = {".git", "node_modules", "venv", ".venv", "__pycache__", "site-packages", "env"}

# ---------------------------------------------------------------- definidas (AST)


def es_testcase(clase):
    for b in clase.bases:
        nombre = b.attr if isinstance(b, ast.Attribute) else b.id if isinstance(b, ast.Name) else ""
        if nombre.endswith("TestCase") or nombre in ("TestCase", "SimpleTestCase", "TransactionTestCase",
                                                    "LiveServerTestCase", "StaticLiveServerTestCase", "APITestCase"):
            return True
    return False


def decorada(f, *trozos):
    return any(any(t in ast.unparse(d) for t in trozos) for d in f.decorator_list)


def nombre_base(b):
    return b.attr if isinstance(b, ast.Attribute) else b.id if isinstance(b, ast.Name) else ""


definidas, parametrizadas, con_skip, sin_leer = {}, Counter(), Counter(), []
heredadas = Counter()
ficheros = sorted(f for f in raiz.rglob("*.py") if not (FUERA & set(f.relative_to(raiz).parts))
                  and any(fnmatch.fnmatch(f.name, p) for p in patrones))
clases = {}          # nombre -> [(fichero, nodo)] (también las mezclas sin TestCase, que aportan pruebas heredadas)
modulos = {}
for f in ficheros:
    rel = f.relative_to(raiz).as_posix()
    try:
        modulos[rel] = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError as e:
        sin_leer.append(f"{rel}: {e}")
        continue
    for nodo in modulos[rel].body:
        if isinstance(nodo, ast.ClassDef):
            clases.setdefault(nodo.name, []).append((rel, nodo))


def propias(nodo):
    return [x for x in nodo.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name.startswith("test")]


def es_de_pruebas(nodo, vistos=()):
    """Test* (pytest) o subclase de TestCase, también a través de otra clase de los ficheros."""
    if nodo.name.startswith("Test") or es_testcase(nodo):
        return True
    return any(es_de_pruebas(c[0][1], vistos + (nodo.name,)) for b in nodo.bases
               for c in [clases.get(nombre_base(b), [])] if c and nombre_base(b) not in vistos)


def metodos(nodo, vistos=()):
    """Nombres de las pruebas de la clase, con las heredadas de las clases de los ficheros (Django las corre otra vez)."""
    nombres = {x.name for x in propias(nodo)}
    for b in nodo.bases:
        nb = nombre_base(b)
        if nb in clases and nb not in vistos:
            nombres |= metodos(clases[nb][0][1], vistos + (nodo.name,))
    return nombres


for rel, arbol in modulos.items():
    n = 0
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and nodo.name.startswith("test"):
            n += 1
            parametrizadas[rel] += decorada(nodo, "parametrize")
            con_skip[rel] += decorada(nodo, "skip")
        elif isinstance(nodo, ast.ClassDef) and es_de_pruebas(nodo):
            if any(isinstance(x, ast.FunctionDef) and x.name == "__init__" for x in nodo.body) and not es_testcase(nodo):
                continue          # pytest no recoge clases Test* con __init__
            todas_m = metodos(nodo)
            n += len(todas_m)
            heredadas[rel] += len(todas_m) - len(propias(nodo))
            for x in propias(nodo):
                parametrizadas[rel] += decorada(x, "parametrize")
                con_skip[rel] += decorada(x, "skip") or decorada(nodo, "skip")
    if n:
        definidas[rel] = n
total_def = sum(definidas.values())

# ---------------------------------------------------------------- recogidas (pytest --collect-only -q)

recogidas, errores_recoger, total_recogidas, texto_recoger = Counter(), [], None, None
fallo_recoger, escritos_recoger, codigo_recoger = None, [], None
IGNORAR = shutil.ignore_patterns(".git", "node_modules", "venv", ".venv", "__pycache__", "*.pyc", ".pytest_cache")
if recoger:
    proyecto = Path(local(opcion("--proyecto"))).resolve() if opcion("--proyecto") else raiz.parent
    tmp = Path(tempfile.mkdtemp(prefix="recoger_"))
    copia = tmp / proyecto.name
    try:
        shutil.copytree(proyecto, copia, ignore=IGNORAR)
        antes_set = {p.relative_to(copia).as_posix() for p in copia.rglob("*")}
        print(f"recogiendo en una copia temporal de {proyecto} (no en el árbol analizado)…", flush=True)
        try:
            r = subprocess.run(shlex.split(recoger, posix=False), capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=900, cwd=copia)
            texto_recoger = r.stdout + r.stderr
            codigo_recoger = r.returncode
        except subprocess.TimeoutExpired:
            texto_recoger = ""
            fallo_recoger = "--recoger no terminó en 900 s"
        except OSError as e:
            texto_recoger = ""
            fallo_recoger = f"no se pudo lanzar la orden: {e}"
        escritos_recoger = sorted(p.relative_to(copia).as_posix() for p in copia.rglob("*")
                                  if p.relative_to(copia).as_posix() not in antes_set and "__pycache__" not in p.parts
                                  and ".pytest_cache" not in p.parts)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
elif recogidas_f:
    texto_recoger = Path(recogidas_f).read_text(encoding="utf-8", errors="replace")
if texto_recoger is not None:
    for l in texto_recoger.splitlines():
        m = re.match(r"^([\w./\\-]+\.py)::", l.strip())
        if m:
            recogidas[m.group(1).replace("\\", "/")] += 1
            continue
        m = re.match(r"^ERROR(?: collecting)? ([\w./\\-]+\.py)", l.strip())
        if m:
            errores_recoger.append(m.group(1).replace("\\", "/"))
        m = re.search(r"(\d+) tests? collected|collected (\d+) items?", l)
        if m:
            total_recogidas = int(m.group(1) or m.group(2))
    if total_recogidas is None and recogidas:
        total_recogidas = sum(recogidas.values())
    errores_recoger = sorted(set(errores_recoger))
    if total_recogidas is None and not fallo_recoger:
        ultimas = " | ".join(l.strip() for l in texto_recoger.strip().splitlines()[-4:]) or "(sin salida)"
        fallo_recoger = (f"la orden de recogida no dio ningún recuento (código {codigo_recoger}): {ultimas[:400]}"
                         if recoger else f"{recogidas_f} no trae ningún recuento de pytest --collect-only")


def a_definida(ruta):
    """La clave de «definidas» de una ruta del ejecutor (que va relativa a donde se lanzó, no a --raiz)."""
    if ruta in definidas:
        return ruta
    cands = [d for d in definidas if ruta.endswith("/" + d) or d.endswith("/" + ruta)]
    # tests/admin/test_views.py casa con admin/test_views.py y con test_views.py: vale el más largo
    return max(cands, key=len) if cands else ruta


recogidas = Counter({a_definida(k): v for k, v in recogidas.items()})
errores_recoger = sorted({a_definida(e) for e in errores_recoger})

# ---------------------------------------------------------------- ejecutadas (resumen de una pasada)


def leer_resultado(ruta):
    t = Path(ruta).read_text(encoding="utf-8", errors="replace")
    if t.lstrip().startswith("<"):
        try:
            raiz_xml = ET.fromstring(t)
            suites = [raiz_xml] if raiz_xml.tag == "testsuite" else raiz_xml.findall("testsuite")
            c = Counter()
            for s in suites:
                for k in ("tests", "failures", "errors", "skipped"):
                    c[k] += int(s.get(k, 0))
            return {"formato": "junit", "total": c["tests"], "fallan": c["failures"], "errores": c["errors"],
                    "saltadas": c["skipped"], "pasan": c["tests"] - c["failures"] - c["errors"] - c["skipped"]}
        except ET.ParseError:
            pass
    linea = None
    for l in t.splitlines():
        if re.search(r"\b\d+ (passed|failed|error|errors|skipped)\b", l) and re.search(r" in [\d.]+s", l):
            linea = l
    if linea:
        c = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed|deselected)", linea)}
        err = c.get("error", 0) + c.get("errors", 0)
        corridas = c.get("passed", 0) + c.get("failed", 0) + c.get("skipped", 0) + c.get("xfailed", 0) + c.get("xpassed", 0)
        return {"formato": "pytest", "total": corridas, "pasan": c.get("passed", 0), "fallan": c.get("failed", 0),
                "saltadas": c.get("skipped", 0), "errores": err, "deseleccionadas": c.get("deselected", 0),
                "linea": linea.strip("= ")}
    m = re.search(r"^Ran (\d+) tests?", t, re.M)
    if m:
        total = int(m.group(1))
        fin = re.search(r"^(OK|FAILED)\s*(?:\((.*)\))?", t[m.end():], re.M)
        c = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", fin.group(2) or "")} if fin else {}
        mal = c.get("failures", 0) + c.get("errors", 0)
        return {"formato": "unittest", "total": total, "fallan": c.get("failures", 0), "errores": c.get("errors", 0),
                "saltadas": c.get("skipped", 0), "pasan": total - mal - c.get("skipped", 0) - c.get("expected_failures", 0),
                "linea": f"Ran {total} tests · {fin.group(0).strip() if fin else '?'}"}
    return {"formato": "desconocido", "total": None}


ejecutadas = {r: leer_resultado(r) for r in resultados_f}
# los módulos que no cargaron en la pasada (pytest: «ERROR tests/x.py»)
no_cargan_pasada = set()
for r in resultados_f:
    for l in Path(r).read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^ERROR ([\w./\\-]+\.py)(?:\s|$| -)", l.strip())
        if m and "::" not in l:
            no_cargan_pasada.add(a_definida(m.group(1).replace("\\", "/")))

# ---------------------------------------------------------------- salida

print(f"raíz: {raiz} · patrón: {', '.join(patrones)}")
print(f"DEFINIDAS en el código (AST): {total_def} en {len(definidas)} ficheros"
      + (f" (de ellas {sum(heredadas.values())} heredadas de otra clase: el ejecutor las corre en cada subclase)"
         if sum(heredadas.values()) else "")
      + (f" · {sum(parametrizadas.values())} parametrizadas (el ejecutor las multiplica)" if sum(parametrizadas.values()) else "")
      + (f" · {sum(con_skip.values())} con skip declarado" if sum(con_skip.values()) else "")
      + (f" · {len(sin_leer)} ficheros que no se pueden leer" if sin_leer else ""))
if fallo_recoger:
    print(f"RECOGIDAS por el ejecutor: NO MEDIDO: {fallo_recoger}")
if escritos_recoger:
    print(f"la recogida escribió {len(escritos_recoger)} ficheros (en la copia temporal, ya borrada): "
          + ", ".join(escritos_recoger[:8]) + (" …" if len(escritos_recoger) > 8 else ""))
if texto_recoger is not None and not fallo_recoger:
    print(f"RECOGIDAS por el ejecutor: {total_recogidas if total_recogidas is not None else '?'} en {len(recogidas)} ficheros"
          + (f" · ficheros que NO CARGAN: {len(errores_recoger)} ({', '.join(errores_recoger[:5])})" if errores_recoger else ""))
elif not fallo_recoger:
    print("RECOGIDAS por el ejecutor: no medido (pasa --recogidas con la salida de `pytest --collect-only -q`, o --recoger)")
for r, e in ejecutadas.items():
    if e.get("total") is None:
        print(f"EJECUTADAS ({Path(r).name}): no entiendo el resumen")
        continue
    print(f"EJECUTADAS ({Path(r).name}): {e['total']} = {e['pasan']} pasan · {e['fallan']} fallan · {e['saltadas']} "
          f"saltadas" + (f" · {e['errores']} errores (de recogida o de preparación: no son pruebas corridas)"
                         if e["errores"] else "") + (f"   [{e.get('linea', '')}]" if e.get("linea") else ""))
if no_cargan_pasada:
    print(f"módulos que no cargaron en la pasada: {', '.join(sorted(no_cargan_pasada))}")

# de dónde salen las diferencias, fichero a fichero
difs = []
if recogidas or errores_recoger or no_cargan_pasada:
    for f in sorted(set(definidas) | set(recogidas)):
        d, r = definidas.get(f, 0), recogidas.get(f, 0)
        if texto_recoger is None:
            r = None
        motivo = []
        if f in errores_recoger or f in no_cargan_pasada:
            motivo.append("el módulo no carga")
        if r is not None and r > d and parametrizadas.get(f):
            motivo.append(f"{parametrizadas[f]} parametrizadas")
        if r == 0 and not motivo:
            motivo.append("el ejecutor no lo recogió: fuera de la carpeta o del patrón que se le pasó")
        if r is not None and d != r or (r is None and f in no_cargan_pasada):
            difs.append((f, d, r, motivo))
    if difs:
        print("diferencias entre definidas y recogidas, por fichero:")
        for f, d, r, motivo in difs[:30]:
            print(f"  {f}: {d} definidas · {r if r is not None else '?'} recogidas"
                  + (f" ({'; '.join(motivo)})" if motivo else " (herencia entre clases, nombres que el ejecutor filtra o "
                                                              "ficheros fuera del patrón: míralo)"))
        if len(difs) > 30:
            print(f"  … y {len(difs) - 30} más (en --salida)")
perdidas = sum(definidas.get(f, 0) for f in set(errores_recoger) | no_cargan_pasada)
if perdidas:
    base_total = total_recogidas if total_recogidas is not None else next(
        (e["total"] for e in ejecutadas.values() if e.get("total") is not None), None)
    print(f"→ {perdidas} pruebas definidas no corren porque su módulo no carga."
          + (f" Si cargaran todos, el ejecutor tendría unas {base_total + perdidas} ({base_total} + {perdidas})."
             if base_total is not None else "")
          + " Un «total» sin decir cuál es engaña: di cuántas corrieron y cuántas se quedaron sin correr y por qué.")
print("Al citar: «N definidas (AST)», «N recogidas (pytest --collect-only)», «N ejecutadas: x pasan, y fallan, z "
      "saltadas». No las mezcles.")
if salida:
    Path(salida).write_text(json.dumps({
        "raiz": str(raiz), "patrones": patrones, "definidas": total_def, "definidas_por_fichero": definidas,
        "parametrizadas": dict(parametrizadas), "con_skip": dict(con_skip), "recogidas": total_recogidas,
        "recogidas_por_fichero": dict(recogidas), "no_cargan": sorted(set(errores_recoger) | no_cargan_pasada),
        "ejecutadas": ejecutadas, "sin_correr_por_modulo": perdidas,
        "diferencias": [{"fichero": f, "definidas": d, "recogidas": r, "motivo": m} for f, d, r, m in difs],
        "fallo_recoger": fallo_recoger, "escritos_por_la_recogida": escritos_recoger,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
if fallo_recoger:
    # no se pudo contar: 4 si la orden no terminó (se colgó), 2 si no se pudo lanzar, 3 si no dio recuento (no medido)
    sys.exit(4 if "no terminó" in fallo_recoger else 2 if fallo_recoger.startswith("no se pudo lanzar") else 3)
