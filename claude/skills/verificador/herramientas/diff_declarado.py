"""Compara los ficheros que cambió un agente con los que dice haber cambiado.

Uso:
  diff_declarado.py <original> <copia> <declarados.txt> [-x patrón ...]

<original> y <copia> son la misma carpeta en los dos árboles (por ejemplo, el frontend del árbol principal y el de
la copia del agente). <declarados.txt> tiene un fichero por línea, relativo a esa carpeta (líneas vacías y las que
empiezan por # no cuentan). -x excluye nombres de carpeta o fichero (por defecto: .git, __pycache__, node_modules).

Compara el contenido sin tener en cuenta el fin de línea (CRLF = LF), como `diff -rq --strip-trailing-cr`, y saca:
- CAMBIADOS SIN DECLARAR: lo grave; el informe no los cuenta;
- DECLARADOS QUE NO CAMBIAN: el informe dice más de lo que hay;
- NUEVOS y BORRADOS;
- de cada fichero cambiado, si su fin de línea es distinto en los dos árboles o mezcla los dos.
Termina con código 1 si hay cambios sin declarar.
"""
import sys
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
if {"-h", "--help"} & set(args) or len(args) < 3:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)
original, copia, declarados_txt = Path(args[0]), Path(args[1]), Path(args[2])
excluir = {".git", "__pycache__", "node_modules"}
if "-x" in args:
    i = args.index("-x")
    excluir |= set(args[i + 1:])

declarados = {l.strip().replace("\\", "/") for l in declarados_txt.read_text(encoding="utf-8").splitlines()
              if l.strip() and not l.strip().startswith("#")}


def ficheros(raiz):
    r = {}
    for f in raiz.rglob("*"):
        if f.is_file() and not any(p in excluir for p in f.relative_to(raiz).parts):
            r[f.relative_to(raiz).as_posix()] = f
    return r


def fin_de_linea(datos):
    crlf = datos.count(b"\r\n")
    lf = datos.count(b"\n") - crlf
    return "CRLF" if crlf and not lf else "LF" if lf and not crlf else "mezcla" if crlf and lf else "—"


fo, fc = ficheros(original), ficheros(copia)
cambiados, nuevos, borrados = [], sorted(set(fc) - set(fo)), sorted(set(fo) - set(fc))
avisos_eol = []
for rel in sorted(set(fo) & set(fc)):
    a, b = fo[rel].read_bytes(), fc[rel].read_bytes()
    if a == b:
        continue
    if a.replace(b"\r\n", b"\n") != b.replace(b"\r\n", b"\n"):
        cambiados.append(rel)
        ea, eb = fin_de_linea(a), fin_de_linea(b)
        if ea != eb or "mezcla" in (ea, eb):
            avisos_eol.append(f"{rel}: {ea} en el original, {eb} en la copia")

tocados = set(cambiados) | set(nuevos) | set(borrados)
sin_declarar = sorted(tocados - declarados)
de_mas = sorted(declarados - tocados)

print(f"Tocados: {len(tocados)} (cambiados {len(cambiados)}, nuevos {len(nuevos)}, borrados {len(borrados)}); "
      f"declarados: {len(declarados)}")
print(f"CAMBIADOS SIN DECLARAR: {len(sin_declarar)}")
for r in sin_declarar:
    print(f"  {r}")
print(f"DECLARADOS QUE NO CAMBIAN (o no existen): {len(de_mas)}")
for r in de_mas:
    print(f"  {r}")
if nuevos:
    print(f"NUEVOS: {len(nuevos)}")
    for r in nuevos:
        print(f"  {r}")
if borrados:
    print(f"BORRADOS: {len(borrados)}")
    for r in borrados:
        print(f"  {r}")
print(f"FIN DE LÍNEA distinto o mezclado en ficheros cambiados: {len(avisos_eol)}")
for a in avisos_eol:
    print(f"  {a}")
sys.exit(1 if sin_declarar else 0)
