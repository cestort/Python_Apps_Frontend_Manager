"""Rehace las miniaturas del catálogo de estilos que enseña el README.

Para cada estilo de skills/estilista/estilos/<clave>/ toma muestra_claro.png y muestra_oscuro.png (las que haya),
recorta la parte de arriba en proporción 16:10 y escribe docs/img/estilos/<clave>_<claro|oscuro>.jpg a 640×400.

Uso (desde la raíz del repositorio, con un Python que tenga Pillow):
    python docs/vistas_estilos.py

Códigos de salida: 0 bien · 1 algún estilo sin ninguna captura de muestra.
"""
import sys
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
ESTILOS = RAIZ / "skills" / "estilista" / "estilos"
SALIDA = RAIZ / "docs" / "img" / "estilos"
ANCHO, ALTO = 640, 400


def main() -> int:
    SALIDA.mkdir(parents=True, exist_ok=True)
    sin_captura = []
    for carpeta in sorted(p for p in ESTILOS.iterdir() if p.is_dir()):
        hechas = 0
        for tema in ("claro", "oscuro"):
            origen = carpeta / f"muestra_{tema}.png"
            if not origen.exists():
                continue
            im = Image.open(origen).convert("RGB")
            alto = min(im.height, round(im.width * ALTO / ANCHO))
            im = im.crop((0, 0, im.width, alto)).resize((ANCHO, ALTO), Image.LANCZOS)
            destino = SALIDA / f"{carpeta.name}_{tema}.jpg"
            im.save(destino, "JPEG", quality=86, optimize=True, progressive=True)
            print(f"{destino.relative_to(RAIZ).as_posix()}  ({destino.stat().st_size // 1024} KB)")
            hechas += 1
        if not hechas:
            sin_captura.append(carpeta.name)
    if sin_captura:
        print("Sin muestra_claro.png ni muestra_oscuro.png:", ", ".join(sin_captura))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
