"""Qué plantilla pinta cada pantalla de rutas.json, con el cliente de pruebas de Django (proyectos Django).

Se ejecuta DENTRO del proyecto, con su entorno de prueba (en Git Bash, rutas C:/…, no /c/…):
  python manage.py shell -c "import sys; sys.argv=['', r'<carpeta de trabajo>']; exec(open(r'<esta ruta>', encoding='utf-8').read())"
Lee rutas.json y sesiones.json de la carpeta de trabajo y escribe plantillas.json: {nombre: plantilla principal}.
Hace los mismos pasos de sesión que el adaptador (formularios y JSON) con el cliente de Django. Solo deja sesiones en la
base de prueba. La plantilla principal es la primera que pinta la vista que no es del propio Django ni del admin.
Sirve al inventario (estilista/inventario.py) para cruzar plantillas con pantallas capturables.
Topes (en sys.argv tras la carpeta): --tope-pagina S (30) por GET y --tope-global S (1800). Lo que no da tiempo sale en
«sin comprobar» y la salida es 3 (algo quedó sin medir). --help imprime esta ayuda sin necesitar Django.

Códigos de salida: 0 hecho; 2 falta un fichero o un módulo; 3 páginas sin comprobar por un tope; 4 falló. Un error de
Django antes de llegar a la herramienta sale con el código que dé Django.
"""
import sys as _sys

for _f in (_sys.stdout, _sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
if any(_a in ("-h", "--help") for _a in _sys.argv[1:]):
    print(__doc__)
    raise SystemExit(0)
import copy
import json
import sys
import threading
import time
from pathlib import Path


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

from django.db import transaction
from django.test import Client
from django.test.utils import setup_test_environment

argv = sys.argv[1:]
carpeta = Path(argv[0] if argv and argv[0] and not argv[0].startswith("--") else ".").resolve()
TOPE_PAGINA = float(argv[argv.index("--tope-pagina") + 1]) if "--tope-pagina" in argv else 30.0
TOPE_GLOBAL = float(argv[argv.index("--tope-global") + 1]) if "--tope-global" in argv else 1800.0
T0 = time.time()
rutas = json.loads((carpeta / "rutas.json").read_text(encoding="utf-8"))
sesiones = json.loads((carpeta / "sesiones.json").read_text(encoding="utf-8"))
setup_test_environment()
_arrancar_hilo = threading.Thread.start         # el de verdad, para el tope por página
threading.Thread.start = lambda self: None       # ninguna vista lanza trabajo en segundo plano


def cliente(pasos):
    c = Client(HTTP_HOST="127.0.0.1")
    for p in pasos:
        if "get" in p:
            c.get(p["get"])
        elif "post_json" in p:
            c.post(p["post_json"], data=json.dumps(p.get("cuerpo", {})), content_type="application/json")
        else:
            c.post(p["post"], p.get("campos", {}))
    return c


clientes = {m: cliente(pasos) for m, pasos in sesiones.get("modos", {}).items()}


def modo_de(nombre):
    for sufijo, modo in sesiones.get("sufijos", {}).items():
        if nombre.endswith(sufijo):
            return modo
    return sesiones.get("principal", "principal")


def get_con_tope(c, ruta):
    """El GET en un hilo propio con su transacción, que se deshace; si pasa del tope, se deja y se dice."""
    caja = {}

    def trabajo():
        from django.db import connection
        try:
            with transaction.atomic():           # nada de lo que haga la vista queda en la base
                try:
                    caja["r"] = c.get(ruta)
                except Exception as e:  # noqa: BLE001
                    caja["e"] = e
                transaction.set_rollback(True)
        except Exception as e:  # noqa: BLE001
            caja.setdefault("e", e)
        finally:
            connection.close()

    h = threading.Thread(target=trabajo, daemon=True)
    _arrancar_hilo(h)
    h.join(TOPE_PAGINA)
    if h.is_alive():
        return None, f"sin respuesta en {TOPE_PAGINA:g} s"
    return caja.get("r"), (f"{type(caja['e']).__name__}: {str(caja['e'])[:120]}" if "e" in caja else None)


salida, sin, sin_comprobar = {}, [], []
for k, (nombre, ruta) in enumerate(rutas.items(), 1):
    if time.time() - T0 > TOPE_GLOBAL:
        sin_comprobar.append(f"{nombre} (tope global de {TOPE_GLOBAL:g} s)")
        continue
    c = clientes.get(modo_de(nombre)) or Client(HTTP_HOST="127.0.0.1")
    galletas = copy.deepcopy(c.cookies)          # una ruta de «salir» no cierra la sesión de las demás
    r, error = get_con_tope(c, ruta)
    c.cookies = galletas
    if k % 25 == 0:
        print(f"  {k}/{len(rutas)} ({round(time.time() - T0)} s)", flush=True)
    if r is None:
        sin_comprobar.append(f"{nombre} ({error})")
        continue
    nombres = [t.name for t in (r.templates or []) if t.name]
    principal = next((n for n in nombres if not n.startswith(("django/", "admin/"))), nombres[0] if nombres else None)
    if principal:
        salida[nombre] = principal
    else:
        sin.append(nombre)
(carpeta / "plantillas.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(salida)} pantallas con plantilla; sin plantilla: {len(sin)} {sin[:5]}", flush=True)
if sin_comprobar:
    print(f"  ⚠ SIN COMPROBAR {len(sin_comprobar)}: {', '.join(sin_comprobar[:8])}", flush=True)
    raise SystemExit(3)
