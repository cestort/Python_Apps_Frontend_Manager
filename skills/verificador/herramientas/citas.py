"""Saca las citas «fichero:línea» de un informe y enseña esas líneas del proyecto, para comprobarlas de una vez.

Uso:
  citas.py <informe.md> --raiz <carpeta del proyecto> [--contexto N] [--salida citas.txt] [--preferir <subcarpeta>]

Reconoce `ruta/al/fichero.ext:123`, `:123-130` y `:123,140` (con o sin comillas invertidas). Busca el fichero por su
ruta desde la raíz y, si no está así, por el final de la ruta (las citas suelen ir abreviadas). Para cada cita:
encontrada o no, y las líneas con N de contexto (2 por defecto).

Rutas cortas AMBIGUAS: si el final de la ruta casa con más de un fichero (`equipos/lista.html` está en el tema público
y en el del panel), la cita sale marcada «AMBIGUA» con todos los candidatos y las líneas de CADA UNO: elige tú cuál
quería decir el informe (mira el contexto de la cita). No se escoge uno en silencio. Al final, el recuento: citas,
ambiguas y no encontradas (la ruta está mal o la línea se pasa del final del fichero). Código de salida 1 si hay
alguna no encontrada; 3 si hay alguna ambigua (no se pudo comprobar; manda sobre el 1); 2 uso incorrecto.

--preferir <subcarpeta> (relativa a la raíz, p. ej. mi_app/themes/publico): si una ruta ambigua tiene UN solo candidato
dentro de esa subcarpeta, se toma ese y se dice («elegido por --preferir entre 3 ficheros»). Úsalo solo si el informe
dice de qué parte habla (el tema público, no el admin).
"""
import re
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
if {"-h", "--help"} & set(args) or not args or "--raiz" not in args:
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(args) else 2)


def local(p):
    m = re.match(r"^/([a-zA-Z])/(.*)$", p)
    return f"{m.group(1)}:/{m.group(2)}" if m else p


informe = Path(local(args[0]))
raiz = Path(local(args[args.index("--raiz") + 1]))
contexto = int(args[args.index("--contexto") + 1]) if "--contexto" in args else 2
salida = Path(local(args[args.index("--salida") + 1])) if "--salida" in args else None
preferir = args[args.index("--preferir") + 1].replace("\\", "/").strip("/") if "--preferir" in args else None

texto = informe.read_text(encoding="utf-8", errors="replace")
CITA = re.compile(r"([\w./\\-]+\.(?:html|py|css|js|ts|tsx|jsx|vue|md|json|scss|txt|jinja|j2|po)):(\d+)(?:[-–](\d+))?((?:,\d+)*)")
todos = [f for f in raiz.rglob("*") if f.is_file() and not ({".git", "node_modules", "venv", ".venv", "__pycache__"} & set(f.parts))]


def buscar(ruta):
    """Lista de candidatos: uno si la ruta es exacta o el final solo casa con un fichero."""
    ruta = ruta.replace("\\", "/").lstrip("./")
    directo = raiz / ruta
    if directo.exists():
        return [directo]
    return sorted([f for f in todos if f.as_posix().endswith("/" + ruta) or f.name == ruta], key=lambda f: f.as_posix())


def bloque(f, numeros, desde, hasta, fin, etiqueta):
    contenido = f.read_text(encoding="utf-8", errors="replace").splitlines()
    if desde > len(contenido):
        return None, len(contenido)
    out = [f"== {etiqueta}  ({f.relative_to(raiz).as_posix()})"]
    for n in range(max(1, desde - contexto), min(len(contenido), hasta + contexto) + 1):
        marca = ">" if n in numeros or desde <= n <= hasta and fin else " "
        out.append(f"{marca}{n:5d}  {contenido[n - 1][:160]}")
    return out, len(contenido)


vistas, lineas, malas, ambiguas, preferidas = set(), [], [], [], []
for m in CITA.finditer(texto):
    ruta, ini, fin, sueltas = m.group(1), int(m.group(2)), m.group(3), m.group(4)
    numeros = [ini] + ([int(fin)] if fin else []) + [int(x) for x in sueltas.split(",") if x]
    clave = (ruta, tuple(numeros))
    if clave in vistas:
        continue
    vistas.add(clave)
    candidatos = buscar(ruta)
    cita = f"{ruta}:{m.group(0).split(':', 1)[1]}"
    if not candidatos:
        malas.append(f"{cita} — fichero no encontrado")
        continue
    desde, hasta = min(numeros), max(numeros)
    if len(candidatos) > 1 and preferir:
        dentro = [c for c in candidatos if (c.relative_to(raiz).as_posix() + "/").startswith(preferir + "/")]
        if len(dentro) == 1:
            b, n_lin = bloque(dentro[0], numeros, desde, hasta, fin,
                              f"{m.group(0)}  (elegido por --preferir entre {len(candidatos)} ficheros)")
            if not b:
                malas.append(f"{ruta}:{desde} — el fichero elegido tiene {n_lin} líneas")
            else:
                lineas += b
                preferidas.append(cita)
            continue
    if len(candidatos) > 1:
        ambiguas.append(f"{cita} — {len(candidatos)} ficheros: " + ", ".join(c.relative_to(raiz).as_posix() for c in candidatos))
        lineas.append(f"== {m.group(0)}  AMBIGUA: «{ruta}» casa con {len(candidatos)} ficheros; elige por el contexto")
        for i, f in enumerate(candidatos, 1):
            b, n_lin = bloque(f, numeros, desde, hasta, fin, f"   candidato {i}")
            lineas += b if b else [f"   candidato {i} ({f.relative_to(raiz).as_posix()}): tiene {n_lin} líneas, no llega a la {desde}"]
        continue
    b, n_lin = bloque(candidatos[0], numeros, desde, hasta, fin, m.group(0))
    if not b:
        malas.append(f"{ruta}:{desde} — el fichero tiene {n_lin} líneas")
        continue
    lineas += b
resumen = (f"{len(vistas)} citas; ambiguas: {len(ambiguas)}"
           + (f" (y {len(preferidas)} resueltas con --preferir {preferir})" if preferidas else "")
           + f"; no encontradas: {len(malas)}")
out = "\n".join(lineas + ["", resumen] + [f"  ? AMBIGUA {x}" for x in ambiguas] + [f"  ✗ {x}" for x in malas])
print(out)
if salida:
    salida.write_text(out + "\n", encoding="utf-8")
sys.exit(3 if ambiguas else (1 if malas else 0))      # una cita ambigua no se ha podido comprobar
