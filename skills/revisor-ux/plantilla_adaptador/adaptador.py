"""Adaptador del proyecto para la skill revisor-ux. Copiar a la carpeta del proyecto (por ejemplo docs/ux/) y rellenar.

Las herramientas lo cargan con --adaptador ruta/adaptador.py. Todo es opcional salvo paginas().

Caso cubierto: una aplicación web arrancada en local (servidor de desarrollo). Para páginas estáticas, basta con
que BASE apunte a un servidor de ficheros (python -m http.server) o con devolver URL file:///.
"""
import os
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

#: Dónde escucha la aplicación. Se puede cambiar sin tocar el fichero: REVISOR_UX_BASE=http://127.0.0.1:<puerto>, o
#: solo el puerto con ADAPTADOR_PUERTO (la variable común a todos los adaptadores: así otro agente lo reutiliza en su
#: puerto sin escribir un envoltorio).
BASE = os.environ.get("REVISOR_UX_BASE") or \
    (f"http://127.0.0.1:{os.environ['ADAPTADOR_PUERTO']}" if os.environ.get("ADAPTADOR_PUERTO") else "http://localhost:3000")
PUERTO = urllib.parse.urlparse(BASE).port
#: Dónde va el registro del servidor que arranca ARRANQUE (servidor_<puerto>.log). Cada agente, en su carpeta.
REGISTROS = Path(os.environ.get("ADAPTADOR_REGISTROS") or Path(__file__).resolve().parent / "registros")

#: Pantallas a revisar: nombre corto -> ruta. Poner primero las que más se usan.
RUTAS = {
    "inicio": "/",
    # "listado": "/pedidos",
    # "detalle": "/pedidos/1",
    # "formulario": "/pedidos/nuevo",
}

#: Comando para arrancar la aplicación si no está ya en marcha. None = la arranca la persona antes de revisar.
#: «{puerto}» se sustituye por el de BASE. Para una aplicación con base de datos y sesiones, mejor la plantilla
#: adaptador_servidor.py del preparador (una base por puerto, CSRF en el HTML, varios modos de sesión).
ARRANQUE = None          # por ejemplo ["npm", "run", "dev", "--", "--port", "{puerto}"]

#: Sesión. Si las pantallas piden entrar, guardar antes el estado del navegador con
#: `playwright codegen --save-storage=sesion.json <BASE>` y poner aquí la ruta. Usar siempre un usuario de pruebas.
SESION = None            # por ejemplo "docs/ux/sesion.json"

#: Excepciones del proyecto: regla -> trozos de la firma (etiqueta.clases) que no cuentan.
EXCEPCIONES = {
    # "C7": ["chart"],          # los gráficos van sobre blanco a propósito
    # "B3": ["drawer-handle"],  # tirador fino a toda la altura
}

#: Idioma del navegador: fechas, cifras y textos que dependen de él salen como los verá el usuario.
IDIOMA = "es-ES"

#: Temas que tiene la aplicación. Una solo oscura: ["oscuro"] (medir en claro repetiría lo mismo y doblaría cifras).
TEMAS = ["claro", "oscuro"]

#: Selectores CSS que el medidor no puede adivinar. Quitar los que valgan por defecto.
SELECTORES = {
    # "principal": ".btn-primary",                  # botón de la acción principal
    # "buscable": "[data-searchable]",              # desplegables con búsqueda
    # "bloque": "dialog,form,.card,section,main",   # dónde no debe haber dos principales
    # "barra": "header.fixed-top",                 # barra.py: la barra fija que mide (si no, las fixed y sticky)
    # "contenido": "main",                         # barra.py: lo que la barra no debe tapar
}

#: Cuándo está lista una pantalla que pinta después de cargar (Vue, Alpine, una tabla por fetch):
#: {"patrón*": "selector CSS" | "js:expresión"}. Lo exige comprobar_adaptador.py del preparador.
LISTO = {}

#: Pantallas que deben dar otro estado que 200 (una página de error a propósito): {"errores__404": 404}.
ESTADOS_ESPERADOS = {}

#: estados.py: las respuestas de la API que dependen de los datos (patrones glob); sin ella, todas las del origen.
API_DATOS = []          # por ejemplo ["*/api/avisos*"]

#: (opcional, para el verificador) ruido del HTML servido: {"nombre": r"regex"}; huella.py lo quita y lo cuenta.
RUIDO_HTML = {}
#: (opcional, para el verificador) zonas que cambian solas en pantalla (relojes): selectores; muestra.py las aparta.
ZONAS_VIVAS = []

_proceso = None


def _cortar(codigo, mensaje):
    """Corta con los códigos de salida de las herramientas: 2 configuración (un puerto ocupado), 4 el servidor o la
    sesión no están listos. Un SystemExit("…") a secas saldría con 1, que un guion lee como «hay hallazgos»."""
    import sys
    print(mensaje, file=sys.stderr, flush=True)
    raise SystemExit(codigo)


def paginas(patrones):
    """Un patrón es un nombre de RUTAS; con * al final, todos los que empiezan así. Sin patrones, todas."""
    nombres = [n for n in RUTAS if not patrones
               or any(n == p or (p.endswith("*") and n.startswith(p[:-1])) for p in patrones)]
    return [(n, BASE.rstrip("/") + RUTAS[n]) for n in nombres]


def preparar(page, nombre=None, url=None):
    """Antes de navegar a cada página: sesión, rutas simuladas, lo que haga falta. Las herramientas le pasan el nombre
    y la URL de la página, así que puede poner una sesión distinta a cada una (anónima, otro usuario, otro escenario):
    por ejemplo, según un sufijo del nombre («__anonimo»). Limpia siempre antes: el contexto se comparte entre páginas."""
    page.context.clear_cookies()
    if SESION and not (nombre or "").endswith("__anonimo"):
        page.context.add_cookies(_cookies_de(SESION))


def arrancar():
    global _proceso
    if ARRANQUE and _responde() and os.environ.get("REUTILIZAR_SERVIDOR") != "1":
        # algo contesta ya en BASE: se reutiliza solo si se pide (herramientas/servidor.py lo mantiene vivo)
        _cortar(2, f"Ya hay algo en {BASE}. Si es tu servidor.py, lanza con REUTILIZAR_SERVIDOR=1; si no, otro puerto.")
    if ARRANQUE and not _responde():
        # la salida, a un registro en la carpeta de quien lo usa: ante un 500 es lo único que dice qué pasó
        REGISTROS.mkdir(parents=True, exist_ok=True)
        registro = open(REGISTROS / f"servidor_{PUERTO}.log", "a", encoding="utf-8", errors="replace")
        _proceso = subprocess.Popen([a.replace("{puerto}", str(PUERTO)) for a in ARRANQUE],
                                    stdout=registro, stderr=subprocess.STDOUT)
        for _ in range(60):
            if _responde():
                return
            time.sleep(1)
        _cortar(4, f"La aplicación no responde en {BASE}")


def parar():
    if _proceso:
        # en Windows, el python.exe de un venv (y npm) es un lanzador que abre otro proceso: se cierra el árbol entero,
        # o el servidor queda huérfano escuchando en el puerto y la siguiente ejecución lo reutiliza sin saberlo
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(_proceso.pid), "/T", "/F"], capture_output=True)
        else:
            _proceso.terminate()


def _responde():
    try:
        urllib.request.urlopen(BASE, timeout=2)
        return True
    except Exception:  # noqa: BLE001
        return False


def _cookies_de(ruta):
    import json
    with open(ruta, encoding="utf-8") as f:
        return json.load(f).get("cookies", [])
