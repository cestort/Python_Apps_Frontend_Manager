"""Lo común a huella.py y envio.py: cargar el adaptador con otras variables y servir un commit sin tocar el repositorio.

No se lanza solo; lo importan las otras herramientas.

- cargar_adaptador(ruta, variables, nombre): importa el adaptador con esas variables de entorno puestas («K=V;K=V»), y
  deja el entorno como estaba. El adaptador lee RAIZ y BASE al importarse, así que cada carga es un árbol y un puerto.
  Las mismas variables se vuelven a poner mientras corren arrancar() y parar(): así surten efecto las que el adaptador
  lee al arrancar y no al importarse (REUTILIZAR_SERVIDOR=1 dentro de --env-a o --env-b).
- extraer_commit(repo, ref, tmp): `git archive <ref>` a una carpeta temporal (dentro de `tmp` si se da; si no, la del
  sistema). Solo lee el .git (nada de worktree ni fetch).
- variables_de_commit(...): las variables para servir esa carpeta con el adaptador: o se sustituye «{commit}» en las
  que se pasan, o se deduce del adaptador la variable de la raíz (RAIZ = Path(os.environ.get("X") or …)) y la
  subcarpeta (su RAIZ por defecto, relativa a --repo).
- deshacer_msys(texto): en Git Bash, un argumento que empieza por «/» llega convertido en ruta de Windows
  («/static/x.css» → «C:/Program Files/Git/static/x.css»). Lo devuelve a su forma de URL. Así no hace falta
  MSYS_NO_PATHCONV=1, que rompe a su vez la ruta del script.
- ruta_local(texto): «/c/Users/…» (forma de Git Bash que llega sin convertir con MSYS_NO_PATHCONV=1) → «C:/Users/…».
"""
import functools
import importlib.util
import inspect
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


def consola_utf8():
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def _pares(variables, comunes=()):
    return [p for p in (variables or "").split(";") if p] + [p for p in comunes if p]


@functools.lru_cache(maxsize=None)
def _raices_msys():
    """Dónde está instalado el Git Bash (la raíz «/» de MSYS), para deshacer la conversión de rutas."""
    raices = set()
    for var in ("EXEPATH", "MSYS_ROOT"):
        if os.environ.get(var):
            p = Path(os.environ[var])
            raices.update({p, p.parent} if p.name.lower() in ("bin", "usr") else {p})
    for exe in ("bash", "git", "sh"):
        w = shutil.which(exe)
        if w:
            p = Path(w).resolve().parent
            while p.name.lower() in ("bin", "usr", "cmd", "mingw64"):
                p = p.parent
            raices.add(p)
    raices.add(Path(r"C:\Program Files\Git"))
    return sorted({str(r).replace("\\", "/").rstrip("/") for r in raices}, key=len, reverse=True)


def deshacer_msys(texto):
    """Devuelve (texto_arreglado, se_cambio)."""
    if not texto or os.name != "nt" or texto.startswith("/"):
        return texto, False
    t = texto.replace("\\", "/")
    for r in _raices_msys():
        if t.lower().startswith(r.lower() + "/"):
            return t[len(r):], True
    return texto, False


def ruta_local(texto):
    if texto and os.name == "nt":
        m = re.match(r"^/([a-zA-Z])/(.*)$", texto)
        if m:
            return f"{m.group(1).upper()}:/{m.group(2)}"
    return texto


def _con_entorno(fn, pares):
    """fn con las variables puestas mientras corre (y el entorno de antes al salir)."""
    @functools.wraps(fn)
    def envuelta(*a, **k):
        viejo = dict(os.environ)
        try:
            for par in pares:
                clave, valor = par.split("=", 1)
                os.environ[clave.strip()] = valor
            return fn(*a, **k)
        finally:
            os.environ.clear()
            os.environ.update(viejo)
    return envuelta


def cargar_adaptador(ruta, variables=None, nombre="adaptador", comunes=()):
    pares = _pares(variables, comunes)
    viejo = dict(os.environ)
    try:
        for par in pares:
            k, v = par.split("=", 1)
            os.environ[k.strip()] = v
        spec = importlib.util.spec_from_file_location(nombre, Path(ruta).resolve())
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        os.environ.clear()
        os.environ.update(viejo)
    for fn in ("arrancar", "parar"):
        if callable(getattr(m, fn, None)):
            setattr(m, fn, _con_entorno(getattr(m, fn), pares))
    m._variables_herramienta = pares
    m._reutiliza = any(p.split("=", 1)[0].strip() == "REUTILIZAR_SERVIDOR" and p.split("=", 1)[1] == "1" for p in pares) \
        or os.environ.get("REUTILIZAR_SERVIDOR") == "1"
    return m


def preparar(m, page, nombre, url):
    """preparar() del adaptador, con nombre y url si los acepta (sesión distinta por página)."""
    if not hasattr(m, "preparar"):
        return
    try:
        n = len(inspect.signature(m.preparar).parameters)
    except (TypeError, ValueError):
        n = 1
    m.preparar(page, *((nombre, url)[:max(0, n - 1)]))


def _salir(codigo, mensaje):
    """Códigos de salida comunes (SKILL.md): el mensaje a stderr y el código (2 uso incorrecto, 4 falló)."""
    print(mensaje, file=sys.stderr, flush=True)
    raise SystemExit(codigo)


def resolver_commit(repo, ref):
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "rev-parse", "--verify", f"{ref}^{{commit}}"],
                       capture_output=True, text=True)
    if r.returncode:
        _salir(2, f"No encuentro el commit «{ref}» en {repo}: {r.stderr.strip()}")
    return r.stdout.strip()


def extraer_commit(repo, ref, destino=None, tmp=None):
    """Extrae el commit con git archive (lee el .git, no escribe en él). Devuelve (sha, carpeta).

    destino: carpeta exacta; tmp: carpeta donde crear la temporal (por defecto, la temporal del sistema)."""
    sha = resolver_commit(repo, ref)
    if tmp:
        Path(tmp).mkdir(parents=True, exist_ok=True)
    carpeta = Path(destino) if destino else Path(tempfile.mkdtemp(prefix=f"commit_{sha[:8]}_", dir=tmp))
    carpeta.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(["git", "--no-optional-locks", "-C", str(repo), "archive", "--format=tar", sha],
                            stdout=subprocess.PIPE)
    with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
        try:
            tar.extractall(carpeta, filter="data")
        except TypeError:           # Python sin el parámetro filter
            tar.extractall(carpeta)
    # tarfile para en la marca de fin, pero git aún escribe el relleno del último bloque: si no se lee, se bloquea
    while proc.stdout.read(65536):
        pass
    if proc.wait():
        _salir(4, f"git archive {sha[:8]} falló")
    return sha, carpeta.resolve()


def borrar(carpeta):
    shutil.rmtree(carpeta, ignore_errors=True)


def variables_de_commit(ruta_adaptador, repo, carpeta, variables):
    """Las variables para servir la carpeta extraída. Con «{commit}» en ellas, se sustituye; si no, se deduce."""
    if variables and "{commit}" in variables:
        return variables.replace("{commit}", str(carpeta).replace("\\", "/"))
    fuente = Path(ruta_adaptador).read_text(encoding="utf-8")
    m = re.search(r"^RAIZ\s*=.*?os\.environ\.get\(\s*[\"'](\w+)[\"']", fuente, re.M)
    if not m:
        _salir(2, "No sé qué variable del adaptador cambia la raíz servida. Pon «{commit}» en las variables, por "
                         "ejemplo --env-a \"MI_RAIZ={commit}/src;MI_BASE=http://127.0.0.1:8847\".")
    por_defecto = cargar_adaptador(ruta_adaptador, None, "adaptador_por_defecto")
    try:
        sub = Path(por_defecto.RAIZ).resolve().relative_to(Path(repo).resolve())
    except (AttributeError, ValueError):
        _salir(2, f"La RAIZ por defecto del adaptador no está dentro de {repo}: pon «{{commit}}» en las variables.")
    raiz = (Path(carpeta) / sub).as_posix()
    return ";".join(p for p in [f"{m.group(1)}={raiz}", variables or ""] if p)


def ruido_del_adaptador(*mods):
    """RUIDO_HTML del adaptador: {nombre: regex} o [(nombre, regex)] o [regex]. Lo que case se cambia por RUIDO."""
    out = {}
    for m in mods:
        r = getattr(m, "RUIDO_HTML", None) or {}
        if isinstance(r, dict):
            items = r.items()
        else:
            items = [(x if isinstance(x, (list, tuple)) else (f"adaptador {i + 1}", x)) for i, x in enumerate(r)]
        for n, rx in items:
            out.setdefault(str(n), rx)
    return out
