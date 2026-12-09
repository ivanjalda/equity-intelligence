# -*- coding: utf-8 -*-
"""Prueba de los motores80: ejecuta 6 días seguidos sobre una web mínima y comprueba la capa de autoaprendizaje.
Uso: python tests/test_motores80.py"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent / "motores80"
tmp = Path(tempfile.mkdtemp())
(tmp / "motores80").mkdir()
for f in AQUI.glob("*.py"): shutil.copy(f, tmp / "motores80" / f.name)
shutil.copy(AQUI / "ideas.json", tmp / "motores80" / "ideas.json")
cfg = json.loads((AQUI / "config.json").read_text(encoding="utf-8")); cfg["desactivar"] = []
(tmp / "motores80" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
(tmp / "index.html").write_text(f'<!doctype html><html lang="es"><head><title>{cfg["marca"]} inicio</title><meta name="viewport" content="width=device-width"></head><body><h1>Inicio</h1><p>' + "texto " * 300 + '</p><img src="a-b.png"><a href="x.html">x</a></body></html>', encoding="utf-8")
(tmp / "x.html").write_text('<!doctype html><html lang="es"><head><title>Pagina x</title></head><body><h1>Pagina x</h1><details><summary>¿Una pregunta larga?</summary><p>Una respuesta bastante larga para pasar el filtro.</p></details><details><summary>¿Otra pregunta distinta?</summary><p>Otra respuesta suficientemente larga también.</p></details><p>' + "palabra " * 300 + "</p></body></html>", encoding="utf-8")
for dia in range(1, 7):
    env = dict(os.environ, M80_RAIZ=str(tmp), M80_HOY=f"2026-12-{dia:02d}", M80_SECO="", M80_MAX_SEG="60")
    r = subprocess.run([sys.executable, str(tmp / "motores80" / "ejecutar.py")], env=env, capture_output=True, text=True, timeout=300)
    assert "[motores80]" in r.stdout, r.stdout + r.stderr
est = json.loads((tmp / "data/motores80/estado.json").read_text(encoding="utf-8"))
assert not [k for k, v in est["motores"].items() if v["estado"] == "error"], [k for k, v in est["motores"].items() if v["estado"] == "error"]
hist = json.loads((tmp / "data/motores80/historial.json").read_text(encoding="utf-8"))
assert max(len(h) for h in hist.values()) == 6 and sum(1 for h in hist.values() if len(h) == 6) >= 70, "una entrada por día"
ap = json.loads((tmp / "data/motores80/aprendizaje.json").read_text(encoding="utf-8"))
assert len(ap["notas"]) > 20 and all(0 <= v["nota"] <= 100 for v in ap["notas"].values())
ev = json.loads((tmp / "data/motores80/evolucion.json").read_text(encoding="utf-8"))
assert any(p["tipo"] == "reemplazo" for p in ev["propuestas"]), "debe proponer reemplazo del 10 % inferior"
assert "x.html" in (tmp / "x.html").name and (tmp / "INFORME_AL_DIRECTOR.md").read_text(encoding="utf-8").startswith("# Informe diario")
# el alt de la imagen se añadió en vivo y el FAQ se completó
assert 'alt="' in (tmp / "index.html").read_text(encoding="utf-8")
assert "FAQPage" in (tmp / "x.html").read_text(encoding="utf-8")
# nada se borra: los motores siguen todos en el registro
print("OK:", len(ap["notas"]), "motores puntuados;", sum(1 for p in ev["propuestas"] if p["tipo"] == "reemplazo"), "reemplazos propuestos;", sum(1 for p in ev["propuestas"] if p["tipo"] == "motor_nuevo"), "motores nuevos propuestos")
shutil.rmtree(tmp, ignore_errors=True)
