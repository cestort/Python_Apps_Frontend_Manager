"""Compara dos mediciones de contraste.py (antes y después) y dice qué empeoró.

Uso:
  regresiones.py antes.json despues.json [--salida informe.txt] [--json regresiones.json]

Esta herramienta vive en la skill estilista (estilista/herramientas/regresiones.py) y es una sola para todos: este
fichero solo la llama, con los mismos argumentos, la misma salida y el mismo código de salida (1 si hay alguna
regresión). Así «verificador/herramientas/regresiones.py» y «estilista/herramientas/regresiones.py» no pueden dar
cifras distintas, como pasó en la ronda 2 (29-11-2026): la copia del verificador no emparejaba «misma pieza, otra
etiqueta» y contaba como «solo en el después» lo que la de la estilista comparaba.

Empareja por tema, firma y COLOR; lee su ayuda completa con --help.
"""
import runpy
import sys
from pathlib import Path

compartida = Path(__file__).resolve().parents[2] / "estilista" / "herramientas" / "regresiones.py"
if not compartida.exists():
    print(f"No encuentro {compartida}: regresiones.py es de la skill estilista, que tiene que estar instalada al "
          f"lado de esta (las dos en la misma carpeta de skills).", file=sys.stderr)
    sys.exit(2)
sys.argv[0] = str(compartida)
runpy.run_path(str(compartida), run_name="__main__")
