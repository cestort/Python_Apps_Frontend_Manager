"""Guardia de red en el propio proceso: toda conexión saliente que no vaya a esta máquina falla al instante.
Plantilla del preparador: cópiala a la carpeta de trabajo tal cual.

Se importa ANTES que la aplicación (servidor.py, sembrar.py; rutas_flask.py y modelos_flask.py la importan solos si
está en la carpeta de trabajo). Es la red de seguridad por si algún ajuste se escapa (comprobación de versiones,
OAuth, correo, S3, modelos de IA): en vez de salir a Internet, falla con ConnectionRefusedError y queda anotado con
el destino en la salida (el registro del servidor) y, si se pide, en un fichero.

Variables:
  GUARDIA_RED_PERMITIDOS=host1,host2   destinos que sí se dejan (además de 127.0.0.1, ::1 y localhost); p. ej. la
                                       base de datos en otra dirección local. Nunca un servicio real de modelos.
  GUARDIA_RED_REGISTRO=<fichero>       además de imprimirlos, añade ahí los destinos bloqueados (uno por línea)
  GUARDIA_RED=0                        la apaga (solo para depurar la propia guardia)

Lo que NO cubre: los subprocesos (curl, git, un navegador lanzado por la app) y las extensiones en C que abren sus
propios sockets sin pasar por el módulo socket. Si la app parchea con gevent (monkey.patch_all), importa la guardia
DESPUÉS del parche, o el parche la sustituye.
"""
import atexit
import os
import socket
import sys

_PERMITIDOS = {"127.0.0.1", "::1", "localhost", "::ffff:127.0.0.1"} | {
    h.strip() for h in os.environ.get("GUARDIA_RED_PERMITIDOS", "").split(",") if h.strip()}
_REGISTRO = os.environ.get("GUARDIA_RED_REGISTRO")
BLOQUEADOS = []


def _anotar(que, destino):
    BLOQUEADOS.append(destino)
    linea = f"[guardia_red] {que} bloqueada: {destino!r}"
    print(linea, file=sys.stderr, flush=True)
    if _REGISTRO:
        try:
            with open(_REGISTRO, "a", encoding="utf-8") as f:
                f.write(linea + "\n")
        except OSError:
            pass


def _permitido(direccion):
    try:
        host = direccion[0]
    except (TypeError, IndexError):
        return True                      # sockets de Unix u otros: no son red
    return str(host) in _PERMITIDOS


if os.environ.get("GUARDIA_RED") != "0":
    _connect = socket.socket.connect
    _connect_ex = socket.socket.connect_ex
    _getaddrinfo = socket.getaddrinfo

    def connect(self, direccion):
        if self.family in (socket.AF_INET, socket.AF_INET6) and not _permitido(direccion):
            _anotar("conexión", direccion)
            raise ConnectionRefusedError(f"guardia_red: salida bloqueada a {direccion!r}")
        return _connect(self, direccion)

    def connect_ex(self, direccion):
        if self.family in (socket.AF_INET, socket.AF_INET6) and not _permitido(direccion):
            _anotar("conexión", direccion)
            return 111                   # ECONNREFUSED
        return _connect_ex(self, direccion)

    def getaddrinfo(host, *args, **kwargs):
        if host not in (None, "") and str(host if not isinstance(host, bytes) else host.decode()) not in _PERMITIDOS:
            _anotar("resolución", host)
            raise socket.gaierror(f"guardia_red: resolución bloqueada de {host!r}")
        return _getaddrinfo(host, *args, **kwargs)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
    socket.getaddrinfo = getaddrinfo

    @atexit.register
    def _resumen():
        if BLOQUEADOS:
            print(f"[guardia_red] {len(BLOQUEADOS)} salidas bloqueadas en este proceso", file=sys.stderr, flush=True)
