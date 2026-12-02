"""Adaptador de <PROYECTO> para los agentes de interfaz (revisor-ux, estilista, verificador). Lo escribe el preparador.

Caso: aplicación con servidor de desarrollo, base de datos de prueba y datos inventados, en una carpeta de trabajo
FUERA del repositorio:
  <carpeta de trabajo>/
    adaptador_<proyecto>.py   este fichero
    entorno.sh                variables del entorno de prueba (export A=b …), sin secretos reales
    servidor.py               (Flask) arranca la app con los ajustes de prueba: plantilla servidor_flask.py
    guardia_red.py            (Flask) corta la red en el propio proceso: plantilla guardia_red.py
    rutas.json                {nombre: ruta} — las pantallas, comprobadas (comprobar_adaptador.py)
    sesiones.json             cómo se entra en cada modo (ver sesiones.ejemplo.json)
    plantillas.json           opcional: {nombre: plantilla} (plantillas_django.py, rutas_flask.py --rutas)
    COMO_ARRANCAR.md
El modo de sesión de cada pantalla: manda el SUFIJO del nombre («__anonimo», «__sin_usuario»…); si no lleva, el
PREFIJO («admin__»…, en "prefijos" de sesiones.json); si tampoco, el modo principal.

Variables para usar otra copia, otro puerto u otra carpeta sin tocar el fichero (así lo reutiliza cualquier agente,
y un envoltorio no tiene que fijar nada):
  <PREFIJO>_RAIZ=<copia servida>
  <PREFIJO>_BASE=http://127.0.0.1:<puerto>   o solo el puerto: <PREFIJO>_PUERTO=<n> o ADAPTADOR_PUERTO=<n>
  <PREFIJO>_REGISTROS=<carpeta> o ADAPTADOR_REGISTROS=<carpeta>   servidor_<puerto>.log y la base de ese puerto
  <PREFIJO>_BASE_COMPARTIDA=1   usar la base sembrada tal cual, sin copia por puerto (no lo hagas con dos servidores)
  REUTILIZAR_SERVIDOR=1         usar el servidor que ya escucha en el puerto (servidor.py de revisor-ux)
Un envoltorio que solo cambia el puerto o la copia NO hace falta: basta con esas variables. Si hace falta uno
(otras rutas, otro ESTADO), que lea el puerto de una variable y no lo escriba.
"""
import http.cookiejar
import json
import os
import re
import sqlite3
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PREFIJO = "PROYECTO"                                   # para las variables de entorno: PROYECTO_RAIZ, PROYECTO_BASE…
_env = os.environ.get
#: Lo que se sirve (las herramientas lo imprimen como «origen servido»).
RAIZ = Path(_env(f"{PREFIJO}_RAIZ") or AQUI / "repo").resolve()
PUERTO_POR_DEFECTO = 8791
BASE = _env(f"{PREFIJO}_BASE") or \
    f"http://127.0.0.1:{_env(f'{PREFIJO}_PUERTO') or _env('ADAPTADOR_PUERTO') or PUERTO_POR_DEFECTO}"
PUERTO = urllib.parse.urlparse(BASE).port
#: Dónde van servidor_<puerto>.log y la copia de la base de ese puerto. Cada agente, en su carpeta.
REGISTROS = Path(_env(f"{PREFIJO}_REGISTROS") or _env("ADAPTADOR_REGISTROS") or AQUI / "registros").resolve()
#: Orden de arranque, con las variables de entorno.sh. {puerto} se sustituye.
#: Django: runserver con --noreload (si no, el recargador deja un proceso huérfano). OJO: con --noreload el cargador
#: de plantillas en caché NO relee las plantillas; en settings_prueba, loaders sin caché (ver SKILL.md).
ARRANQUE = [str(AQUI / "venv" / "Scripts" / "python.exe"), "manage.py", "runserver", "127.0.0.1:{puerto}", "--noreload"]
#: Flask: [python del venv, str(AQUI / "servidor.py"), "{puerto}"] (plantilla servidor_flask.py, con
#: TEMPLATES_AUTO_RELOAD=True: las plantillas cambiadas se ven sin reiniciar).
#: Directorio desde el que se arranca. Django: donde está manage.py (RAIZ / "…"). Flask: la carpeta de trabajo, para
#: que lo que la app escriba en el directorio actual (claves, cachés: reconocer.py lo dice) no caiga en el repositorio.
CWD_ARRANQUE = RAIZ
#: Ruta que responde sin sesión, para saber si el servidor está arriba.
SONDA = "/"

#: Una base por puerto. SQLite: copia de la sembrada con la API de backup de sqlite3 (sirve en modo WAL; un cp no),
#: en REGISTROS/base_<puerto>.db, y la variable apunta a ella. None si la base es un contenedor (ver _preparar_base).
BASE_DATOS = None
# BASE_DATOS = {"plantilla": AQUI / "datos" / "proyecto.db", "variable": "DATABASE_URL", "url": "sqlite:///{ruta}"}

RUTAS = json.loads((AQUI / "rutas.json").read_text(encoding="utf-8"))
SESIONES = json.loads((AQUI / "sesiones.json").read_text(encoding="utf-8")) if (AQUI / "sesiones.json").exists() else {}

TEMAS = ["claro", "oscuro"]            # ["oscuro"] si la aplicación es solo oscura (reconocer.py dice por qué)
IDIOMA = "es-ES"
MOVIL = None                           # True / False según PRODUCT.md o el dueño
SELECTORES = {}                        # {"principal": ".btn-primary", "bloque": "dialog,form,.card,section,main"}
#                                        barra.py: "barra" (la barra fija que mide) y "contenido" (lo que tapa)
AMBITOS = {}                           # {"fuera del sistema": ["prefijo__", …]}
ZONAS = {}                             # {"maqueta del manual": '[class*="mock-"]'}
EXCEPCIONES = {}                       # {"C7": ["chart"]}
#: Inventario de plantillas. Flask: lo propone rutas_flask.py (raices_plantillas.json), con "raices_con_prefijo"
#: para PrefixLoader y temas. NUNCA uniones de directorio: un borrado recursivo las atraviesa.
INVENTARIO = {}                        # {"raices": [...], "raices_con_prefijo": [{"prefijo": "admin/", "ruta": ...}], ...}
EXCLUIDAS = {}
#: Lo que cambia solo en el HTML servido entre dos arranques o dos bases (no es un cambio del código): huella.py lo
#: quita en los dos lados y lo cuenta con su nombre. Ejemplo: el ?d= de los estáticos de una aplicación Flask (cambia
#: con el minuto de arranque) y la hora de seguimiento de cada base.
RUIDO_HTML = {}                        # {"estaticos_d": r"\?d=[0-9a-f]{8}", "hora": r'data-time="[^"]*"'}
#: Lo que cambia solo en pantalla con la hora (un reloj en la barra, un «D+12»): muestra.py lo aparta al comparar.
#: Si apartas una barra entera, un cambio en ella deja de verse en muestra.py: compáralo con huella.py.
ZONAS_VIVAS = []                       # [".reloj", ".dia"]
#: estados.py: las respuestas de la API que dependen de los datos (patrones glob); sin ella, todas las del origen.
API_DATOS = []                         # ["*/api/avisos*"]
#: Cuándo está lista cada pantalla, si no basta con la carga: {"patrón*": "selector CSS" | "js:expresión"}.
#: comprobar_adaptador.py lo exige; p. ej. {"*": "js:document.readyState === 'complete'", "panel__*": "#app[data-v-app]"}
LISTO = {}
#: Pantallas que deben dar otro estado que 200 (una página de error): {"errores__404": 404}. En un fichero, porque
#: también lo lee rutas_flask.py --rutas.
_EE = AQUI / "estados_esperados.json"
ESTADOS_ESPERADOS = json.loads(_EE.read_text(encoding="utf-8")) if _EE.exists() else {}

_proceso = None
_cookies = {}
_marca_sesiones = None


def _cortar(codigo, mensaje):
    """Corta con los códigos de salida de las herramientas: 2 configuración (un puerto ocupado), 4 el servidor o la
    sesión no están listos. Un SystemExit("…") a secas saldría con 1, que un guion lee como «hay hallazgos»."""
    import sys
    print(mensaje, file=sys.stderr, flush=True)
    raise SystemExit(codigo)


def modo_de(nombre):
    for sufijo, modo in SESIONES.get("sufijos", {}).items():
        if (nombre or "").endswith(sufijo):
            return modo
    for prefijo, modo in SESIONES.get("prefijos", {}).items():
        if (nombre or "").startswith(prefijo):
            return modo
    return SESIONES.get("principal", "principal")


def paginas(patrones):
    nombres = [n for n in RUTAS if not patrones
               or any(n == p or (p.endswith("*") and n.startswith(p[:-1])) for p in patrones)]
    return [(n, BASE + RUTAS[n]) for n in nombres]


def _marca_arranque():
    return REGISTROS / f"servidor_{PUERTO}.arranque"


def preparar(page, nombre=None, url=None):
    page.context.clear_cookies()          # el contexto se comparte entre páginas: nada se hereda de la anterior
    _sesiones_al_dia()
    cookies = _cookies.get(modo_de(nombre))
    if cookies:
        page.context.add_cookies(cookies)


def _sesiones_al_dia():
    """Si el servidor se reinició desde que se abrieron las sesiones (otra herramienta lo paró y lo volvió a
    arrancar), las cookies ya no valen en las apps que guardan la sesión en el servidor (caché, Redis): se vuelve a
    entrar. La marca la deja arrancar() cada vez que lanza el servidor."""
    global _marca_sesiones
    m = _marca_arranque()
    actual = m.stat().st_mtime if m.exists() else None
    if _cookies and actual is not None and actual != _marca_sesiones:
        _abrir_todas()


def plantilla_de_pagina(nombre):
    f = AQUI / "plantillas.json"
    return json.loads(f.read_text(encoding="utf-8")).get(nombre) if f.exists() else None


def _entorno():
    """Las variables de entorno.sh (export A=b …), sin bash. Entiende ${VAR:-defecto}: manda lo que ya esté puesto."""
    env = dict(os.environ)
    f = AQUI / "entorno.sh"
    if f.exists():
        for linea in f.read_text(encoding="utf-8").splitlines():
            if linea.startswith("export "):
                for k, v in re.findall(r"(\w+)=('[^']*'|\"[^\"]*\"|\S+)", linea[7:]):
                    v = v.strip("'\"")
                    v = re.sub(r"\$\{(\w+):-([^}]*)\}", lambda m: env.get(m.group(1)) or m.group(2), v)
                    v = re.sub(r"\$\{?(\w+)\}?", lambda m: env.get(m.group(1), ""), v)
                    env[k] = v
    env[f"{PREFIJO}_RAIZ"] = str(RAIZ)
    env["ADAPTADOR_RAIZ"] = str(RAIZ)                  # la lee servidor.py (plantilla servidor_flask.py)
    env.setdefault("PYTHONUNBUFFERED", "1")           # que «listo» y los errores lleguen al registro al momento
    return env


def _preparar_base(env):
    """Una base por puerto: dos servidores (el antes y el después, dos agentes) no comparten datos ni bloqueos."""
    if not BASE_DATOS or _env(f"{PREFIJO}_BASE_COMPARTIDA") == "1" or _env("ADAPTADOR_BASE_COMPARTIDA") == "1":
        return
    destino = REGISTROS / f"base_{PUERTO}.db"
    for extra in ("", "-wal", "-shm", "-journal"):
        Path(str(destino) + extra).unlink(missing_ok=True)
    # Sin tocar la sembrada (ni su -shm): sin -wal, se abre con immutable=1; con un -wal con contenido, immutable=1 NO
    # lo lee (se perderían filas) y mode=ro escribe en el -shm, así que se copian .db y -wal aparte y se abre la copia.
    import shutil
    import tempfile
    plantilla = Path(BASE_DATOS["plantilla"])
    wal = Path(str(plantilla) + "-wal")
    temporal = None
    if wal.exists() and wal.stat().st_size > 0:
        temporal = Path(tempfile.mkdtemp(prefix="copia_sqlite_", dir=str(REGISTROS)))
        shutil.copy2(plantilla, temporal / plantilla.name)
        shutil.copy2(wal, temporal / wal.name)
        origen = sqlite3.connect(str(temporal / plantilla.name))
    else:
        origen = sqlite3.connect(f"file:{plantilla.as_posix()}?immutable=1", uri=True)
    copia = sqlite3.connect(str(destino))
    try:
        origen.backup(copia)                           # API de backup: coherente aunque la sembrada esté en WAL
    finally:
        copia.close()
        origen.close()
        if temporal:
            shutil.rmtree(temporal, ignore_errors=True)
    env[BASE_DATOS["variable"]] = BASE_DATOS["url"].format(ruta=destino.as_posix())
    # Postgres en contenedor: una base por puerto a partir de la sembrada, p. ej.
    #   docker exec <proyecto>_prueba_db psql -U postgres -c "DROP DATABASE IF EXISTS p_<puerto>"
    #   docker exec <proyecto>_prueba_db psql -U postgres -c "CREATE DATABASE p_<puerto> TEMPLATE <sembrada>"
    # y env["DB_NAME"] = f"p_{PUERTO}". (TEMPLATE exige que nadie esté conectado a la sembrada.)


def _responde():
    try:
        urllib.request.urlopen(BASE + SONDA, timeout=2)
        return True
    except urllib.error.HTTPError:
        return True                       # contesta, aunque sea con un error: hay alguien escuchando
    except Exception:  # noqa: BLE001
        return False


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _abrir_sesion(modo, pasos):
    """Ejecuta los pasos de un modo (sesiones.json) con urllib y devuelve las cookies para Playwright.

    Cada paso: {get: ruta} | {post: ruta, campos: {...}} | {post_json: ruta, cuerpo: {...}}, y además:
      csrf_campo          campo del token en el formulario (Django: csrfmiddlewaretoken, por defecto; "" = ninguno)
      csrf_html           expresión con un grupo que saca el token del HTML del formulario (Flask: un «nonce» propio,
                          el «csrf_token» de Flask-WTF, que no van en una cookie legible)
      get_antes           false si la ruta solo admite POST (no se pide antes el formulario)
      espera_redireccion  por defecto sí en un "post": un inicio de sesión que entra redirige; uno que falla suele
                          devolver 200 con el formulario y un error. false si ese paso no redirige nunca.
      comprobar           ruta que, tras el paso, debe dar 200 sin redirigir (p. ej. el perfil)
    """
    tarro = http.cookiejar.CookieJar()
    abrir = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(tarro)).open
    sin_redir = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(tarro), _SinRedireccion).open
    csrf_cookie = lambda: next((c.value for c in tarro if c.name.lower() in ("csrftoken", "xsrf-token", "csrf_token")), "")  # noqa: E731
    for n, paso in enumerate(pasos, 1):
        try:
            if "get" in paso:
                abrir(BASE + paso["get"], timeout=20).read()
            else:
                destino = paso.get("post") or paso.get("post_json")
                token = ""
                if paso.get("get_antes", "post" in paso):
                    html = abrir(BASE + destino, timeout=20).read().decode("utf-8", "replace")
                    if paso.get("csrf_html"):
                        m = re.search(paso["csrf_html"], html)
                        if not m:
                            _cortar(4, f"Sesión {modo}: el paso {n} no encuentra el token (csrf_html) en {destino}")
                        token = m.group(1)
                token = token or csrf_cookie()
                if "post_json" in paso:
                    datos, tipo = json.dumps(paso.get("cuerpo", {})).encode(), "application/json"
                else:
                    campos = dict(paso.get("campos", {}))
                    campo = paso.get("csrf_campo", "csrfmiddlewaretoken")
                    if campo:
                        campos.setdefault(campo, token)
                    datos, tipo = urllib.parse.urlencode(campos).encode(), "application/x-www-form-urlencoded"
                try:
                    r = sin_redir(urllib.request.Request(BASE + destino, data=datos, method="POST", headers={
                        "Content-Type": tipo, "X-CSRFToken": token, "CSRF-Token": token, "Referer": BASE + destino}),
                        timeout=20)
                    codigo = r.status
                    r.read()
                except urllib.error.HTTPError as e:
                    codigo = e.code
                    if codigo not in (301, 302, 303, 307, 308):
                        raise
                if paso.get("espera_redireccion", "post" in paso) and codigo not in (301, 302, 303, 307, 308):
                    _cortar(4, f"Sesión {modo}: el paso {n} ({destino}) devolvió {codigo} sin redirigir: el usuario "
                                     f"o la contraseña de prueba no entran (¿se sembró la base?). Si ese paso no redirige "
                                     f'nunca, ponle "espera_redireccion": false.')
            if paso.get("comprobar"):
                try:
                    r = sin_redir(BASE + paso["comprobar"], timeout=20)
                    codigo = r.status
                except urllib.error.HTTPError as e:
                    codigo = e.code
                if codigo != 200:
                    _cortar(4, f"Sesión {modo}: tras el paso {n}, {paso['comprobar']} da {codigo}: no entró")
        except urllib.error.HTTPError as e:
            _cortar(4, f"Sesión {modo}: falla el paso {n} ({paso}): {e.code} {e.reason}. Si es un 405 en el GET "
                       f'previo, ponle "get_antes": false.')
    host = urllib.parse.urlparse(BASE).hostname
    return [{"name": c.name, "value": c.value, "domain": host, "path": c.path or "/"} for c in tarro]


def _abrir_todas():
    global _marca_sesiones
    m = _marca_arranque()
    _marca_sesiones = m.stat().st_mtime if m.exists() else None
    for modo, pasos in SESIONES.get("modos", {}).items():
        _cookies[modo] = _abrir_sesion(modo, pasos)


def arrancar():
    global _proceso
    if _responde():
        if os.environ.get("REUTILIZAR_SERVIDOR") != "1":
            _cortar(2, f"Ya hay algo escuchando en {BASE}. Si es el servidor.py de esta pasada, lanza con "
                             f"REUTILIZAR_SERVIDOR=1; si no, usa otro puerto ({PREFIJO}_PUERTO o ADAPTADOR_PUERTO).")
    else:
        REGISTROS.mkdir(parents=True, exist_ok=True)
        env = _entorno()
        _preparar_base(env)
        orden = [a.replace("{puerto}", str(PUERTO)) for a in ARRANQUE]
        # la salida del servidor, a un registro: ante un 500 es lo único que dice qué pasó
        registro = open(REGISTROS / f"servidor_{PUERTO}.log", "a", encoding="utf-8", errors="replace")
        _proceso = subprocess.Popen(orden, cwd=str(CWD_ARRANQUE), env=env, stdout=registro, stderr=subprocess.STDOUT)
        for _ in range(120):
            if _responde():
                break
            if _proceso.poll() is not None:
                _cortar(4, f"El servidor terminó al arrancar (código {_proceso.returncode}): mira "
                                 f"{REGISTROS / f'servidor_{PUERTO}.log'}")
            time.sleep(1)
        else:
            parar()
            _cortar(4, f"No responde en {BASE}")
        _marca_arranque().write_text(f"{time.time()}\n", encoding="utf-8")
    try:
        _abrir_todas()
    except BaseException:
        parar()                           # que no quede un servidor huérfano si falla el inicio de sesión
        raise


def parar():
    global _proceso
    if _proceso:
        # en Windows, el python.exe de un venv (y npm) es un lanzador: hay que cerrar el árbol entero
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(_proceso.pid), "/T", "/F"], capture_output=True)
        else:
            _proceso.terminate()
        _proceso.wait(timeout=20)
        _proceso = None
