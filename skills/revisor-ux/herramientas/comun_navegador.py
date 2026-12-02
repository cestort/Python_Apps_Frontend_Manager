"""Piezas comunes de las herramientas que abren páginas (módulo: no se lanza solo).

- cargar el adaptador y llamar a su preparar() con el nombre y la URL si los acepta;
- salida en UTF-8 y sin búfer;
- topes de tiempo: global, por página y un vigilante que corta si una llamada al navegador se cuelga;
- tramos de anchos («768–1199, 1400») a partir de las medidas;
- ir(): page.goto que no deja medir una página de error (estado ≥400 no declarado o servidor sin responder).
"""
import fnmatch
import importlib.util
import inspect
import os
import sys
import threading
import time
from pathlib import Path


def utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", line_buffering=True)
        except Exception:  # noqa: BLE001
            pass


def avance(*partes):
    print(*partes, flush=True)


def aviso(*partes):
    print(*partes, file=sys.stderr, flush=True)


def cargar_adaptador(ruta):
    spec = importlib.util.spec_from_file_location("adaptador_proyecto", Path(ruta).resolve())
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def preparar(adaptador, page, nombre, url):
    """preparar(page) o preparar(page, nombre, url), según lo que acepte el del adaptador."""
    if not (adaptador and hasattr(adaptador, "preparar")):
        return
    try:
        n = len(inspect.signature(adaptador.preparar).parameters)
    except (TypeError, ValueError):
        n = 1
    adaptador.preparar(page, *((nombre, url)[:max(0, n - 1)]))


def origen_servido(adaptador):
    return next((getattr(adaptador, a) for a in ("RAIZ", "QA", "BASE") if adaptador and hasattr(adaptador, a)), None)


def temas_del(adaptador):
    t = [x for x in (getattr(adaptador, "TEMAS", None) or ["claro", "oscuro"]) if x in ("claro", "oscuro")]
    return t or ["claro"]


ESQUEMA = {"claro": "light", "oscuro": "dark"}


class Topes:
    """Tope global y por página. `vivo()` marca progreso; el vigilante corta si no hay progreso en `colgado` s."""

    def __init__(self, global_s, pagina_s, colgado_s, al_cortar):
        self.inicio = time.time()
        self.global_s = global_s
        self.pagina_s = pagina_s
        self.colgado_s = colgado_s
        self._ultimo = time.time()
        self._al_cortar = al_cortar
        self._parar = False
        self._armado = False
        #: dónde está cada hilo ahora (página, estado, ancho, alto…): lo que el vigilante nombra si corta
        self.actual = {}

    def armar(self):
        """Arranca el vigilante. Se llama DESPUÉS de adaptador.arrancar(): un servidor lento no es una llamada colgada."""
        self._ultimo = time.time()
        if self.colgado_s and not self._armado:
            self._armado = True
            threading.Thread(target=self._vigilar, daemon=True).start()

    def vivo(self, **donde):
        """Marca progreso. Con argumentos, apunta además dónde está este hilo (pagina=…, ancho=…, alto=…)."""
        self._ultimo = time.time()
        if donde:
            self.actual[threading.get_ident()] = donde

    def en_curso(self):
        """Lo que cada hilo estaba midiendo cuando se cortó: una lista de dicts."""
        return list(self.actual.values())

    def global_agotado(self):
        return bool(self.global_s) and time.time() - self.inicio > self.global_s

    def pagina_agotada(self, inicio_pagina):
        return bool(self.pagina_s) and time.time() - inicio_pagina > self.pagina_s

    def terminar(self):
        self._parar = True

    def _vigilar(self):
        while not self._parar:
            time.sleep(2)
            if time.time() - self._ultimo > self.colgado_s:
                aviso(f"CORTE: {self.colgado_s:.0f} s sin avance (una llamada al navegador no vuelve). Escribo lo medido "
                      f"y salgo con código 4; lo que faltaba queda como «sin medir».")
                try:
                    self._al_cortar()
                finally:
                    os._exit(4)


def tramos(medidos, cumplen):
    """De los anchos medidos (ordenados) y los que cumplen una condición, los tramos seguidos: [[a, b], …].
    Un tramo junta anchos medidos consecutivos; entre dos medidos sin medir nada en medio no se afirma nada."""
    out = []
    cumplen = set(cumplen)
    for w in sorted(medidos):
        if w in cumplen:
            if out and out[-1][2]:
                out[-1][1] = w
            else:
                out.append([w, w, True])
        elif out:
            out[-1][2] = False
    return [[a, b] for a, b, _ in out]


def texto_tramos(ts):
    return ", ".join(f"{a}–{b}" if a != b else f"{a}" for a, b in ts) or "—"


def coinciden(nombre, patrones):
    return not patrones or any(nombre == p or (p.endswith("*") and nombre.startswith(p[:-1])) for p in patrones)


# --- páginas de error: una respuesta ≥400 no es la pantalla pedida --------------------------------------------------
# El mismo criterio en todas las herramientas que abren páginas (auditar, contraste, sondas, anchos, huella y los dos
# capturar). Las de otras skills que no importan este módulo llevan una copia comentada de esta lógica.

def estado_esperado(adaptador, nombre):
    """El estado que el adaptador declara para la página en ESTADOS_ESPERADOS ({nombre o patrón: estado}), o None.
    Las claves aceptan patrones de fnmatch («errores__*»), como comprobar_adaptador.py; gana el nombre exacto y, si no
    lo hay, el patrón más largo."""
    ee = (getattr(adaptador, "ESTADOS_ESPERADOS", None) or {}) if adaptador else {}
    casan = [p for p in ee if p == nombre or fnmatch.fnmatchcase(nombre or "", p)]
    return ee[max(casan, key=lambda p: (p == nombre, len(p)))] if casan else None


def motivo_error_red(e):
    """Si la excepción de page.goto es que el servidor no respondió (net::ERR_…), el motivo; si no, None."""
    m = str(e)
    return f"el servidor no respondió ({m.split('net::')[1].split()[0]})" if "net::ERR_" in m else None


def motivo_estado(resp, adaptador, nombre):
    """Si la respuesta principal es una página de error (≥400) que el adaptador no declara, el motivo; si no, None."""
    if resp is None or resp.status < 400 or resp.status == estado_esperado(adaptador, nombre):
        return None
    return (f"respondió {resp.status}; una página de error no es la pantalla pedida (si ese estado es el esperado, "
            f"decláralo en ESTADOS_ESPERADOS del adaptador)")


def ir(page, url, adaptador, nombre, que="MEDIDA", **opciones):
    """page.goto(url, **opciones) que no deja medir una página de error: si el servidor no responde, o la respuesta
    principal tiene estado ≥400 sin estar en ESTADOS_ESPERADOS, lanza RuntimeError «NO MEDIDA: …» con el motivo (la
    herramienta la cuenta como no medida, nunca con los casos de la página de error ni como «sin casos»). Las demás
    excepciones de goto (un tope de tiempo) suben tal cual. Devuelve la respuesta."""
    try:
        resp = page.goto(url, **opciones)
    except Exception as e:  # noqa: BLE001
        red = motivo_error_red(e)
        if red:
            raise RuntimeError(f"NO {que}: {red} en {url}") from None
        raise
    mal = motivo_estado(resp, adaptador, nombre)
    if mal:
        raise RuntimeError(f"NO {que}: {url} {mal}")
    return resp
