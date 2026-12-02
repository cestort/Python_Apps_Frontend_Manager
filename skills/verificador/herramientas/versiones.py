"""Huella de las herramientas de las skills: para dejar escrito con qué versión se midió cada cosa.

Uso:
  versiones.py [--skills <carpeta de skills>] [--salida versiones.json] [--desde FECHA]
  versiones.py --comparar versiones_antes.json [--salida versiones_despues.json] [--skills …]

Calcula el SHA-256 (los 12 primeros caracteres) de cada herramienta de revisor-ux, estilista, verificador, preparador y
corrector-ux, y su fecha de modificación COMPLETA (año, día, hora y zona: «2026-11-26 21:37:05 +01:00»), con cuánto
hace. El agente lo apunta al empezar, y el verificador al empezar y al terminar: si una herramienta cambió por medio
(pasó en la primera prueba real: alguien mejoró capturar.py mientras se verificaba), sus cifras pueden no ser
comparables.

  --salida F     escribe la huella en F (también con --comparar: así queda la del final).
  --comparar F   compara con una huella anterior y dice qué cambió DENTRO de ese intervalo (entre la hora de F y
                 ahora): las herramientas con otro contenido, las nuevas y las que faltan, cada una con su fecha de
                 antes y de ahora. Una fecha vieja (del 26-11 en una ronda del 29-11) NO es un cambio de la ronda:
                 cambio es otro SHA. Código de salida 1 si alguna cambió.
  --desde FECHA  marca las herramientas modificadas después de FECHA (ISO: 2026-11-29 o 2026-11-29T18:00): «qué se
                 tocó en esta ronda» sin una huella anterior. La fecha del fichero es pista, no prueba: un `git
                 checkout` o una copia la cambian sin cambiar el contenido.

Formato de versiones.json (desde el 30-11-2026):
  {"fecha": "<ISO con zona>", "skills": "<carpeta>",
   "herramientas": {"<skill>/<fichero>": {"sha": "<12>", "modificada": "<ISO con zona>"}}}
--comparar también lee el formato anterior ({"<skill>/<fichero>": "<sha>"}), sin fechas.
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

for flujo in (sys.stdout, sys.stderr):
    try:
        flujo.reconfigure(encoding="utf-8")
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
if {"-h", "--help"} & set(args):
    print(__doc__)
    sys.exit(0)


def opcion(nombre):
    return args[args.index(nombre) + 1] if nombre in args else None


skills = Path(opcion("--skills")) if opcion("--skills") else Path(__file__).resolve().parents[2]
ahora = dt.datetime.now().astimezone()


def iso(t):
    return t.isoformat(sep=" ", timespec="seconds")


def hace(t):
    s = (ahora - t).total_seconds()
    if s < 0:
        return "en el futuro"
    d, s = divmod(int(s), 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    return f"hace {d} d {h} h" if d else f"hace {h} h {m} min" if h else f"hace {m} min"


def leer_fecha(texto):
    t = dt.datetime.fromisoformat(texto.replace("T", " ").strip())
    return t if t.tzinfo else t.astimezone()


huellas = {}
for skill in ("revisor-ux", "estilista", "verificador", "preparador", "corrector-ux"):
    for f in sorted((skills / skill / "herramientas").glob("*")):
        if f.is_file() and f.suffix in (".py", ".js"):
            mod = dt.datetime.fromtimestamp(f.stat().st_mtime).astimezone()
            huellas[f"{skill}/{f.name}"] = {"sha": hashlib.sha256(f.read_bytes()).hexdigest()[:12], "modificada": iso(mod),
                                           "_t": mod}
datos = {"fecha": iso(ahora), "skills": str(skills),
         "herramientas": {k: {"sha": v["sha"], "modificada": v["modificada"]} for k, v in huellas.items()}}
print(f"huella de {len(huellas)} herramientas en {skills} · ahora: {iso(ahora)}")

codigo = 0
if opcion("--comparar"):
    previo = json.loads(Path(opcion("--comparar")).read_text(encoding="utf-8"))
    if "herramientas" in previo:
        antes, fecha_antes = previo["herramientas"], previo.get("fecha")
    else:                                     # formato anterior: {nombre: sha}
        antes, fecha_antes = {k: {"sha": v, "modificada": None} for k, v in previo.items()}, None
    cuando = (f"entre {fecha_antes} y {iso(ahora)}" if fecha_antes
              else f"desde la huella {opcion('--comparar')} (formato antiguo, sin su fecha) hasta {iso(ahora)}")
    cambiadas = [k for k in huellas if k in antes and antes[k]["sha"] != huellas[k]["sha"]]
    nuevas = [k for k in huellas if k not in antes]
    faltan = [k for k in antes if k not in huellas]
    print(f"cambios {cuando}: {len(cambiadas)} cambiadas, {len(nuevas)} nuevas, {len(faltan)} que ya no están")
    for k in cambiadas:
        print(f"  CAMBIADA  {k}: {antes[k]['sha']} → {huellas[k]['sha']} · modificada {huellas[k]['modificada']} "
              f"({hace(huellas[k]['_t'])})" + (f"; antes {antes[k]['modificada']}" if antes[k].get("modificada") else ""))
    for k in nuevas:
        print(f"  NUEVA     {k}: {huellas[k]['sha']} · modificada {huellas[k]['modificada']} ({hace(huellas[k]['_t'])})")
    for k in faltan:
        print(f"  FALTA     {k} (estaba en la huella anterior)")
    # mismo contenido aunque la fecha del fichero cambiara: no es un cambio
    tocadas = [k for k in huellas if k in antes and antes[k]["sha"] == huellas[k]["sha"] and antes[k].get("modificada")
               and antes[k]["modificada"] != huellas[k]["modificada"]]
    if tocadas:
        print(f"  con otra fecha pero el MISMO contenido (no es un cambio): {', '.join(tocadas)}")
    if not (cambiadas or nuevas or faltan):
        print("  ninguna herramienta cambió en ese intervalo")
    codigo = 1 if cambiadas else 0
else:
    desde = leer_fecha(opcion("--desde")) if opcion("--desde") else None
    for k, v in huellas.items():
        marca = "  ← modificada después de --desde" if desde and v["_t"] > desde else ""
        print(f"{v['sha']}  {v['modificada']}  ({hace(v['_t']):>16})  {k}{marca}")
    if desde:
        n = sum(v["_t"] > desde for v in huellas.values())
        print(f"modificadas después de {iso(desde)}: {n} de {len(huellas)} (la fecha es pista; el SHA, prueba)")
if opcion("--salida"):
    Path(opcion("--salida")).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"huella escrita en {opcion('--salida')}")
sys.exit(codigo)
