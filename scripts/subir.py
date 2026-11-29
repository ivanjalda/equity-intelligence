# -*- coding: utf-8 -*-
"""Guarda en GitHub los archivos que han cambiado, usando la propia llave del trabajo (sin configurar ninguna identidad).
Uso: python scripts/subir.py "mensaje" ruta1 ruta2 ... (las carpetas se recorren enteras)"""
import base64, json, os, sys, urllib.request
from pathlib import Path

repo = os.environ["GITHUB_REPOSITORY"]; tok = os.environ["GH_TOKEN"]; rama = os.environ.get("GITHUB_REF_NAME", "main")
API = f"https://api.github.com/repos/{repo}/contents/"


def llamar(metodo, ruta, datos=None):
    r = urllib.request.Request(API + ruta + (f"?ref={rama}" if metodo == "GET" else ""), method=metodo,
                               data=json.dumps(datos).encode() if datos else None,
                               headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "equity-motores"})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=60).read() or b"{}")
    except urllib.error.HTTPError as e:
        if e.code == 404 and metodo == "GET":
            return None
        raise


msg, rutas = sys.argv[1], sys.argv[2:]
archivos = []
for r in rutas:
    p = Path(r)
    if p.is_dir():
        archivos += [x for x in p.rglob("*") if x.is_file()]
    elif p.is_file():
        archivos.append(p)
n = 0
for f in archivos:
    ruta = f.as_posix(); nuevo = f.read_bytes()
    ex = llamar("GET", ruta)
    if ex and base64.b64decode(ex.get("content", "") or "") == nuevo:
        continue
    d = {"message": msg, "content": base64.b64encode(nuevo).decode(), "branch": rama}
    if ex:
        d["sha"] = ex["sha"]
    llamar("PUT", ruta, d); n += 1
    print("subido", ruta)
print(n, "archivos guardados")
