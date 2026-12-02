"""Adaptador del proyecto para las skills estilista y revisor-ux. Copiar a la carpeta del proyecto y rellenar.

Interfaz común (la usan las herramientas de las dos skills con --adaptador):
  paginas(patrones) -> [(nombre, url)]   obligatorio
  preparar(page)                         opcional: rutas simuladas, sesión
  arrancar() / parar()                   opcionales: servidor local
Solo para revisor-ux: EXCEPCIONES, SELECTORES (ver su plantilla).
  IDIOMA = "es-ES"                       opcional: idioma del navegador en todas las herramientas
Solo para estilista:
  SUPERFICIES = {nombre: selector}       dónde medir el contraste (contraste.py); por defecto, toda la página
  ESTADOS = [(nombre, página, esquema, ancho, alto, js_al_cargar, acción)]   capturas extra (capturar.py)
  INVENTARIO, EXCLUIDAS, plantilla_de_pagina(nombre)   el inventario de pantallas (inventario.py)
Para una aplicación con servidor, base de datos y sesiones (Django, Flask), la plantilla adaptador_servidor.py del
preparador: puerto, copia y registros por variable (ADAPTADOR_PUERTO, <PREFIJO>_RAIZ, ADAPTADOR_REGISTROS), una base
por puerto y la recarga de plantillas.
"""
import functools
import http.server
import os
import socket
import threading
from pathlib import Path

#: Caso cubierto: páginas estáticas servidas desde una carpeta. Para un servidor de desarrollo, poner BASE y RUTAS
#: y quitar arrancar()/parar(). La carpeta se puede cambiar sin tocar el fichero con ESTILISTA_RAIZ (útil para
#: señalar la copia de trabajo).
RAIZ = Path(os.environ.get("ESTILISTA_RAIZ") or os.environ.get("ADAPTADOR_RAIZ")
            or Path(__file__).resolve().parent / "sitio").resolve()
#: El puerto, de una variable: ESTILISTA_PUERTO o la común ADAPTADOR_PUERTO. Así otro agente lo usa en su puerto sin
#: escribir un envoltorio que lo fije.
PUERTO = int(os.environ.get("ESTILISTA_PUERTO") or os.environ.get("ADAPTADOR_PUERTO") or "8780")
BASE = f"http://127.0.0.1:{PUERTO}"

#: Pantallas: nombre corto -> ruta. Primero las que más se usan.
RUTAS = {
    "inicio": "/index.html",
}

IDIOMA = "es-ES"

#: Temas que tiene la aplicación. Una solo oscura: ["oscuro"] (medir en claro repetiría lo mismo y doblaría cifras).
TEMAS = ["claro", "oscuro"]

#: Inventario (inventario.py): carpetas de plantillas en el orden del motor, la base de las pantallas y la marca
#: de que una pantalla lleva el estilo. Quitar si el proyecto no tiene plantillas (una SPA: ver «Proyectos sin
#: plantillas» en la guía).
#: Con un cargador con prefijo (PrefixLoader de Jinja, temas, blueprints: «admin/base.html» vive en
#: themes/admin/templates/base.html), "raices_con_prefijo": [{"prefijo": "admin/", "ruta": "…/admin/templates"}].
#: NUNCA uniones de directorio para reunir las carpetas: un borrado recursivo las atraviesa y vacía el repositorio.
INVENTARIO = {
    # "raices": [str(Path(__file__).resolve().parent / "templates")],
    # "raices_con_prefijo": [{"prefijo": "admin/", "ruta": str(RAIZ / "themes/admin/templates")}],
    # "patrones": ["**/*.html"],
    # "base": "base.html",
    # "interruptor": r"{%\s*block vidrio",
    # "estilo_propio": r"<style",
}

#: Pantallas que la ficha del proyecto deja fuera del estilo, con su motivo.
EXCLUIDAS = {
    # "informes/documento.html": "documento para imprimir",
}


def plantilla_de_pagina(nombre):
    """Qué plantilla pinta cada página (para cruzar el inventario con lo que se puede capturar). None: se adivina
    por el nombre («app__pantalla__variante» → app/pantalla.html)."""
    return None

SUPERFICIES = {
    # "tarjeta": ".card",
    # "barra lateral": ".sidebar",
}

ESTADOS = [
    # ("menu_abierto__claro", "inicio", "light", 1440, 900, None, lambda page: page.click(".menu-boton")),
    # ("barra_plegada__oscuro", "inicio", "dark", 1440, 900, "localStorage.setItem('plegada','1')", None),
]

#: (opcional, para el verificador) ruido del HTML servido: {"nombre": r"regex"}; huella.py lo quita y lo cuenta.
RUIDO_HTML = {}
#: (opcional, para el verificador) zonas que cambian solas en pantalla (relojes): selectores; muestra.py las aparta.
ZONAS_VIVAS = []

_srv = None


def paginas(patrones):
    nombres = [n for n in RUTAS if not patrones
               or any(n == p or (p.endswith("*") and n.startswith(p[:-1])) for p in patrones)]
    return [(n, BASE + RUTAS[n]) for n in nombres]


def preparar(page):
    pass


class _Exclusivo(http.server.ThreadingHTTPServer):
    """Puerto en exclusiva: en Windows, con la reutilización de dirección por defecto, un segundo servidor se enlaza
    al mismo puerto sin error y contesta el primero (las capturas saldrían de otra copia)."""
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def arrancar():
    global _srv
    class Callado(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    manejador = functools.partial(Callado, directory=str(RAIZ))
    _srv = _Exclusivo(("127.0.0.1", PUERTO), manejador)   # si está ocupado, falla: usa otro ESTILISTA_PUERTO
    threading.Thread(target=_srv.serve_forever, daemon=True).start()


def parar():
    if _srv:
        _srv.shutdown()
        _srv.server_close()
