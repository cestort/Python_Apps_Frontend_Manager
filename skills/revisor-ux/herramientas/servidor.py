"""Mantiene vivo el servidor del adaptador para usar varias herramientas seguidas o a la vez.

Uso:
  servidor.py --adaptador adaptador.py [--puerto N]                 arranca (adaptador.arrancar()) y espera
  servidor.py --adaptador adaptador.py [--puerto N] --parar         pide que pare el de ese puerto, y solo ese
  servidor.py --adaptador adaptador.py [--puerto N] --esperar [--tope S]
                                                                    espera a que el de ese puerto esté listo (180 s)

Mientras está en marcha, lanza las herramientas con la variable REUTILIZAR_SERVIDOR=1: el adaptador usa ese servidor
en vez de arrancar otro. Sin la variable, un puerto ocupado es un error (así no se mide sin querer otra copia).

--puerto N fija también ADAPTADOR_PUERTO=N para el adaptador (las plantillas del preparador, revisor-ux y
estilista lo leen; si la variable ya está puesta, manda la variable); un adaptador antiguo que fije el puerto lo
ignora.

Puede haber varios servidores del mismo adaptador a la vez, cada uno en su puerto (el antes y el después, por ejemplo,
con otra variable de entorno para el puerto). Cada uno vigila su propio fichero de parada, junto al adaptador:
<adaptador>.<puerto>.parar. El puerto sale de --puerto o, si no se da, del adaptador (PUERTO o el de BASE), así que
para parar uno basta lanzar --parar con las mismas variables de entorno con que se arrancó, o con --puerto.

Qué escribe, y cuándo (cada línea sale en el momento, sin búfer, aunque la salida vaya a un fichero):
  «arrancando …»                  nada más empezar;
  «el puerto N responde (12 s) …» cuando el servidor contesta; el adaptador puede seguir (inicio de sesión en cada
                                  modo), y mientras tanto las herramientas aún no deben lanzarse;
  «sigue arrancando (60 s)»       cada 30 s si tarda;
  «listo · puerto N · …»          cuando adaptador.arrancar() ha terminado: ya se pueden lanzar las herramientas.
Además deja <adaptador>.<puerto>.vivo con el pid, el origen servido y «estado arrancando» o «estado listo»: un guion
puede esperar con --esperar (o leyendo ese fichero) en vez de leer la salida. --esperar comprueba además que el pid
del .vivo siga vivo: un .vivo huérfano (un servidor.py que murió sin borrarlo) no se da por listo. --parar avisa si no hay ninguno en ese
puerto. Para pararlo también vale Ctrl+C.

Códigos de salida: 0 bien; 2 uso incorrecto (sin puerto, o --parar sin servidor en ese puerto); 4 el servidor no
arranca, --esperar no lo ve listo a tiempo (o su .vivo es huérfano), o --parar no recibe confirmación en 60 s.
"""
import importlib.util
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:  # noqa: BLE001
        pass


def decir(*partes):
    print(*partes, flush=True)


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
if "--adaptador" not in args or "-h" in args or "--help" in args:
    print(__doc__)
    sys.exit(0 if ("-h" in args or "--help" in args) else 2)
ruta = Path(args[args.index("--adaptador") + 1]).resolve()
puerto = args[args.index("--puerto") + 1] if "--puerto" in args else None
tope = float(args[args.index("--tope") + 1]) if "--tope" in args else 180.0

if puerto is not None:
    os.environ.setdefault("ADAPTADOR_PUERTO", str(puerto))   # las plantillas de adaptador leen el puerto de aquí
spec = importlib.util.spec_from_file_location("adaptador_proyecto", ruta)
adaptador = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adaptador)
if puerto is None:
    puerto = getattr(adaptador, "PUERTO", None)
    if puerto is None and getattr(adaptador, "BASE", None):
        puerto = urllib.parse.urlparse(adaptador.BASE).port
    if puerto is None:
        _salir(2, "No sé el puerto: el adaptador no tiene PUERTO ni BASE con puerto. Dalo con --puerto N.")
marca = ruta.with_name(f"{ruta.stem}.{puerto}.parar")
vivo = ruta.with_name(f"{ruta.stem}.{puerto}.vivo")


def _estado():
    try:
        for linea in vivo.read_text(encoding="utf-8").splitlines():
            if linea.startswith("estado "):
                return linea[7:].strip()
        return "listo"          # un .vivo de antes de esta versión solo se escribía al estar listo
    except OSError:
        return None


if "--parar" in args:
    if not vivo.exists():
        decir(f"no hay ningún servidor.py de {ruta.name} en el puerto {puerto} (falta {vivo.name}); no pido nada")
        sys.exit(2)
    marca.write_text("parar\n", encoding="utf-8")
    decir(f"pedido al del puerto {puerto}: {marca}")
    for _ in range(60):
        if not vivo.exists():
            decir("parado")
            sys.exit(0)
        time.sleep(1)
    decir(f"aviso: el del puerto {puerto} no ha confirmado la parada en 60 s")
    sys.exit(4)

def _pid_del_vivo():
    try:
        for linea in vivo.read_text(encoding="utf-8").splitlines():
            if linea.startswith("pid "):
                return int(linea[4:].strip())
    except (OSError, ValueError):
        pass
    return None


def _pid_vivo(pid):
    """¿Sigue vivo ese proceso? Sin mandarle nada (en Windows, os.kill lo terminaría)."""
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        codigo = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(codigo))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and codigo.value == 259                           # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


if "--esperar" in args:
    t0 = time.time()
    while time.time() - t0 < tope:
        e = _estado()
        pid = _pid_del_vivo()
        if e and pid and not _pid_vivo(pid):
            decir(f"aviso: {vivo.name} es huérfano: el proceso {pid} ya no existe (un servidor.py que murió sin "
                  f"borrarlo). No está listo; bórralo y arranca otro.")
            sys.exit(4)
        if e == "listo":
            decir(f"listo · puerto {puerto} ({round(time.time() - t0)} s esperando)")
            sys.exit(0)
        time.sleep(0.5)
    decir(f"aviso: el del puerto {puerto} no está listo tras {tope:.0f} s (estado: {_estado() or 'no hay .vivo'})")
    sys.exit(4)

marca.unlink(missing_ok=True)
origen = next((getattr(adaptador, a) for a in ("RAIZ", "QA", "BASE") if hasattr(adaptador, a)), None)
base_url = getattr(adaptador, "BASE", None) or f"http://127.0.0.1:{puerto}"
inicio = time.time()
vivo.write_text(f"pid {os.getpid()}\norigen {origen}\nestado arrancando\n", encoding="utf-8")
decir(f"arrancando · puerto {puerto} · origen servido: {origen}")
terminado = threading.Event()


def _vigilar_puerto():
    respondio = False
    ultimo = time.time()
    while not terminado.is_set():
        if not respondio:
            try:
                urllib.request.urlopen(base_url, timeout=2)
                respondio = True
            except urllib.error.HTTPError:
                respondio = True                 # contesta, aunque sea con un error
            except Exception:  # noqa: BLE001
                pass
            if respondio and not terminado.is_set():
                decir(f"el puerto {puerto} responde ({round(time.time() - inicio)} s); el adaptador sigue preparándose "
                      f"(inicio de sesión…): espera a «listo»")
        if time.time() - ultimo >= 30 and not terminado.is_set():
            ultimo = time.time()
            decir(f"sigue arrancando ({round(time.time() - inicio)} s)")
        terminado.wait(0.5)


threading.Thread(target=_vigilar_puerto, daemon=True).start()
try:
    if hasattr(adaptador, "arrancar"):
        adaptador.arrancar()
except BaseException as e:
    terminado.set()
    vivo.unlink(missing_ok=True)
    if isinstance(e, SystemExit) and e.code not in (None, 0, 2, 3, 4):
        _salir(4, e.code if isinstance(e.code, str) else f"el adaptador cortó al arrancar (código {e.code})")
    raise
terminado.set()
vivo.write_text(f"pid {os.getpid()}\norigen {origen}\nestado listo\n", encoding="utf-8")
decir(f"listo · puerto {puerto} · origen servido: {origen} · {round(time.time() - inicio)} s · para parar: Ctrl+C o "
      f"servidor.py --adaptador {ruta.name} --puerto {puerto} --parar")
try:
    while not marca.exists():
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    if hasattr(adaptador, "parar"):
        adaptador.parar()
    marca.unlink(missing_ok=True)
    vivo.unlink(missing_ok=True)
    decir("parado")
