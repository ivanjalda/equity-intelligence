#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ejecutor único de motores80: todo en una ejecución diaria, en paralelo, con tiempo máximo por motor.
Uso: python motores80/ejecutar.py [--seco] [--todo] [--solo id1,id2] [--catalogo]"""
import hashlib, json, os, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor, wait
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nucleo
from nucleo import *
import ventas_seo, calidad, meta   # registran los motores
import amp_ideas, amp_ventas, amp_calidad   # ola 150: motores nuevos

MAX_SEG = int(os.environ.get("M80_MAX_SEG", "240"))


def toca(m, hist):
    if os.environ.get("M80_TODO") or "--todo" in sys.argv: return True
    if m["frec"] == "semanal":
        return not hist.get(m["id"]) or HOY.weekday() == int(hashlib.md5(m["id"].encode()).hexdigest(), 16) % 7
    return True


def correr(m):
    t0 = time.time()
    try:
        r = m["fn"]()
        if not isinstance(r, dict) or "resumen" not in r: r = R(str(r))
    except Exception as e:
        r = R(f"error: {type(e).__name__}: {str(e)[:120]}", 0, 0, dict(traza=traceback.format_exc()[-400:]), estado="error")
    r["ms"] = int((time.time() - t0) * 1000)
    return r


def registrar(hist, mid, r):
    h = hist.setdefault(mid, [])
    d = hashlib.sha1(json.dumps(r.get("datos", {}), sort_keys=True, default=str).encode() + r["resumen"].encode()).hexdigest()[:10]
    h.append(dict(f=HOY.isoformat(), ok=int(r["estado"] != "error"), h=r["hallazgos"], a=r["acciones"], d=d, ms=r["ms"]))
    if len(h) >= 2 and h[-2]["f"] == h[-1]["f"]: h.pop(-2)       # una sola entrada por día
    del h[:-30]


def main():
    if "--seco" in sys.argv: os.environ["M80_SECO"] = "1"
    solo = None
    for a in sys.argv:
        if a.startswith("--solo"): solo = (sys.argv[sys.argv.index(a) + 1] if a == "--solo" else a.split("=", 1)[1]).split(",")
    t0 = time.time()
    DATOS.mkdir(parents=True, exist_ok=True)
    hist = leer(DATOS / "historial.json", {})
    paginas(); fecha_paginas(); enlaces_internos()          # se calculan una vez, en el hilo principal
    ms = [m for m in REGISTRO.values() if (solo is None or m["id"] in solo) and m["id"] not in CFG.get("desactivar", [])]
    res = nucleo.RESULTADOS
    for m in [x for x in ms if x["fase"] == 0 and toca(x, hist)]:   # los que cambian la web, uno a uno
        res[m["id"]] = correr(m)
    par = [x for x in ms if x["fase"] == 1 and toca(x, hist)]
    ex = ThreadPoolExecutor(max_workers=8); fut = {ex.submit(correr, m): m for m in par}
    hechos, pend = wait(fut, timeout=MAX_SEG)
    for f in hechos: res[fut[f]["id"]] = f.result()
    for f in pend: res[fut[f]["id"]] = R("tiempo agotado", 0, 0, estado="error"); res[fut[f]["id"]]["ms"] = MAX_SEG * 1000
    for mid, r in list(res.items()): registrar(hist, mid, r)
    guardar_json(DATOS / "historial.json", hist)
    for fase in (2, 3):
        for m in [x for x in ms if x["fase"] == fase]:
            res[m["id"]] = correr(m); registrar(hist, m["id"], res[m["id"]])
        guardar_json(DATOS / "historial.json", hist)
    estado = dict(fecha=HOY.isoformat(), equipo=CFG["equipo"], director=CFG["director"], segundos=round(time.time() - t0, 1), firma=firma(),
                  motores={k: dict(estado=v["estado"], resumen=v["resumen"], hallazgos=v["hallazgos"], acciones=v["acciones"], ms=v["ms"]) for k, v in sorted(res.items())},
                  cambios_en_vivo=nucleo.CAMBIOS)
    guardar_json(DATOS / "estado.json", estado)
    guardar_json(DATOS / "cambios.json", dict(fecha=HOY.isoformat(), cambios=nucleo.CAMBIOS))
    catalogo()
    ok = sum(1 for v in res.values() if v["estado"] == "ok"); er = [k for k, v in res.items() if v["estado"] == "error"]
    print(f"[motores80] {len(res)} motores en {time.time()-t0:.1f}s · ok {ok} · aviso {sum(1 for v in res.values() if v['estado']=='aviso')} · error {len(er)} {er}")
    for k, v in sorted(res.items()): print(f"  {v['estado']:6} {k:32} {v['resumen'][:110]}")
    sys.stdout.flush(); os._exit(0)


def catalogo():
    """Escribe MOTORES.md (o su bloque generado si ya existe el catálogo antiguo)."""
    est = leer(DATOS / "estado.json", {}).get("motores", {}); ex = CFG.get("existentes", [])
    nuevos = [m for m in REGISTRO.values() if m["id"] not in CFG.get("desactivar", [])]
    nv = sum(1 for m in nuevos if m["venta"])
    L = [f"<!-- motores80:inicio -->", f"## Camino a 150 motores: catálogo del Equipo {CFG['equipo']} ({CFG['marca']})", "",
         f"Informa a {CFG['director']} con `INFORME_AL_DIRECTOR.md` cada día. Todo se ejecuta en `motores80/ejecutar.py` (un solo flujo diario, hilos en paralelo).", "",
         f"- Motores reales ya existentes: **{sum(x.get('cuenta', 1) for x in ex)}**", f"- Motores nuevos (`motores80/`): **{len(nuevos)}** (de ellos de ventas/captación: **{nv}**)", f"- **Total: {sum(x.get('cuenta', 1) for x in ex) + len(nuevos)}**", "",
         "### Motores que ya existían (se mantienen)", "", "| Motor | Qué hace | Archivo | Cuándo | Estado |", "|---|---|---|---|---|"]
    for e in ex: L.append(f"| {e['nombre']} | {e['que']} | `{e['archivo']}` | {e['cuando']} | existente, en servicio |")
    L += ["", "### Motores nuevos", "", "| Id | Motor | Área | Ventas | Qué hace | Fuente | Frecuencia | Último estado |", "|---|---|---|---|---|---|---|---|"]
    for m in sorted(nuevos, key=lambda x: x["id"]):
        L.append(f"| `{m['id']}` | {m['nombre']} | {m['area']} | {'sí' if m['venta'] else ''} | {m['desc']} | {m['fuente']} | {m['frec']} | {est.get(m['id'], {}).get('estado', 'sin ejecutar')} |")
    L += ["", "Reglas: los motores solo actúan dentro de este negocio; los cambios en vivo se limitan a arreglos seguros de la web (alt, meta, FAQ, vista previa); precios, pagos, Stripe, descuentos, correos a clientes y publicaciones públicas son siempre propuesta o pasan por el aviso de Telegram «🚫 No publicar».", "", f"{firma()}", "<!-- motores80:fin -->", ""]
    bloque = "\n".join(L); p = RAIZ / "MOTORES.md"
    if p.exists():
        t = p.read_text(encoding="utf-8")
        if "<!-- motores80:inicio -->" in t:
            a = t.index("<!-- motores80:inicio -->"); b = t.index("<!-- motores80:fin -->") + len("<!-- motores80:fin -->\n")
            t = t[:a] + bloque + t[b:]
        else: t = t.rstrip() + "\n\n" + bloque
        escribir(p, t)
    else:
        escribir(p, f"# Motores de {CFG['marca']}\n\n" + bloque)


if __name__ == "__main__":
    if "--catalogo" in sys.argv: catalogo(); sys.exit(0)
    main()
