#!/usr/bin/env python3
"""Añade (una sola vez por página) la línea que carga analitica.js. Idempotente.

analitica.js no hace NADA mientras no tenga dirección de worker configurada (ENDPOINT vacío) y,
una vez activa, solo envía eventos anónimos si la persona pulsa «Aceptar» en el aviso.
Ejecutar:  python scripts/inyectar_analitica.py        (o con --comprobar para no escribir)
"""
import os
import sys

LINEA = '<script defer src="/analitica.js"></script>'
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALTAR = {".git", "node_modules", "tests", "scripts"}


def main(comprobar=False):
    cambiadas = 0
    for base, dirs, files in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in SALTAR]
        for f in files:
            if not f.endswith(".html"):
                continue
            p = os.path.join(base, f)
            try:
                t = open(p, encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                continue
            if "analitica.js" in t or "</body>" not in t:
                continue
            cambiadas += 1
            if not comprobar:
                i = t.rfind("</body>")
                open(p, "w", encoding="utf-8").write(t[:i] + LINEA + "\n" + t[i:])
    print("Páginas %s: %d" % ("pendientes" if comprobar else "actualizadas", cambiadas))
    return 0


if __name__ == "__main__":
    sys.exit(main("--comprobar" in sys.argv))
