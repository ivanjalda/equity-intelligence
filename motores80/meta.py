# -*- coding: utf-8 -*-
"""Capa de autoaprendizaje (aprendizaje + evolucion) e informe diario al director."""
import json, math
from collections import defaultdict
import nucleo
from nucleo import *

VENTANA = 30


def _puntuar(h):
    """Nota 0-100 de utilidad de un motor con sus últimas ejecuciones: fiabilidad 40 %, aporte 35 %, novedad 25 %."""
    h = h[-VENTANA:]; n = len(h)
    fiab = sum(1 for x in h if x["ok"]) / n
    aporte = sum(1 for x in h if x["ok"] and (x["h"] > 0 or x["a"] > 0)) / n
    nov = 1.0 if n < 2 else sum(1 for a, b in zip(h, h[1:]) if a["d"] != b["d"]) / (n - 1)
    return round(100 * (0.40 * fiab + 0.35 * aporte + 0.25 * nov), 1), dict(fiabilidad=round(fiab, 2), aporte=round(aporte, 2), novedad=round(nov, 2), ejecuciones=n)


INFRA = {"x01_aprendizaje", "x02_evolucion", "x03_informe_director"}


@motor("x01_aprendizaje", "Aprendizaje: utilidad de cada motor", "mejora", fase=2, desc="Puntúa de 0 a 100 la utilidad de cada motor en sus últimas 30 ejecuciones (fiabilidad, aporte y novedad) y deja el ranking.")
def aprendizaje():
    hist = leer(DATOS / "historial.json", {}); minimo = CFG.get("aprendizaje_min_ejecuciones", 5)
    notas = {}; sin = []
    for mid, m in REGISTRO.items():
        if mid in INFRA: continue
        h = hist.get(mid, [])
        if len(h) < minimo: sin.append((mid, len(h))); continue
        s, det = _puntuar(h); notas[mid] = dict(nota=s, **det, area=m["area"], venta=m["venta"])
    rank = sorted(notas.items(), key=lambda kv: kv[1]["nota"])
    guardar_json(DATOS / "aprendizaje.json", dict(fecha=HOY.isoformat(), ventana=VENTANA, minimo_ejecuciones=minimo, notas=notas, sin_datos_suficientes=len(sin),
                                                  peores=[k for k, _ in rank[:5]], mejores=[k for k, _ in rank[::-1][:5]]))
    if not notas:
        return R(f"aún sin datos suficientes: ningún motor tiene {minimo} ejecuciones (faltan días de historial)", 0, 0, dict(sin_datos=len(sin)))
    media = sum(v["nota"] for v in notas.values()) / len(notas)
    return R(f"{len(notas)} motores puntuados; nota media {media:.0f}; peor: {rank[0][0]} ({rank[0][1]['nota']})", len(notas), 1, dict(media=round(media, 1), peores=[k for k, _ in rank[:3]], sin_datos=len(sin)))


@motor("x02_evolucion", "Evolución: propuestas de reemplazo y huecos", "mejora", fase=2, ia=True, desc="Propone sustituir el 10 % de motores menos útiles y crear motores nuevos para las áreas con huecos. Solo propone: nunca borra ni apaga nada.")
def evolucion():
    ap = leer(DATOS / "aprendizaje.json", {}); notas = ap.get("notas", {})
    ideas = json.loads((RAIZ / "motores80" / "ideas.json").read_text(encoding="utf-8")) if (RAIZ / "motores80" / "ideas.json").exists() else []
    usadas = {x["id"] for x in leer(DATOS / "evolucion.json", {}).get("aceptadas", [])}
    usadas |= set(REGISTRO)      # una idea cuyo id ya es un motor registrado está aceptada
    props = []; huecos = []
    # 1) 10 % inferior
    if notas:
        rank = sorted(notas.items(), key=lambda kv: kv[1]["nota"]); k = max(1, math.ceil(len(rank) * 0.10))
        for mid, v in rank[:k]:
            area = v["area"]; cand = [i for i in ideas if i["area"] == area and i["id"] not in usadas] or [i for i in ideas if i["id"] not in usadas]
            idea = cand[0] if cand else None
            razon = []
            if v["fiabilidad"] < 0.8: razon.append("falla a menudo")
            if v["aporte"] < 0.3: razon.append("casi nunca aporta hallazgos ni acciones")
            if v["novedad"] < 0.2: razon.append("su resultado no cambia")
            props.append(dict(tipo="reemplazo", motor=mid, nota=v["nota"], motivo=", ".join(razon) or "es el 10 % con menor utilidad", idea=idea))
            if idea: usadas.add(idea["id"])
    # 2) huecos por área
    por_area = defaultdict(list)
    for mid, m in REGISTRO.items():
        if mid not in INFRA: por_area[m["area"]].append(mid)
    for area, minimo in CFG.get("areas_minimo", {}).items():
        n = len(por_area.get(area, []))
        sc = [notas[m]["nota"] for m in por_area.get(area, []) if m in notas]
        if n < minimo or (sc and sum(sc) / len(sc) < 35):
            cand = [i for i in ideas if i["area"] == area and i["id"] not in usadas]
            huecos.append(dict(area=area, motores=n, minimo=minimo, nota_media=round(sum(sc) / len(sc), 1) if sc else None))
            for idea in cand[:2]:
                props.append(dict(tipo="motor_nuevo", area=area, motivo=f"el área «{area}» tiene {n} motores (mínimo {minimo})" + (f" y nota media {sum(sc)/len(sc):.0f}" if sc else ""), idea=idea)); usadas.add(idea["id"])
    # 3) ideas libres con IA si hay llave y no hay propuestas
    if not props and notas:
        t = ia(f"Propón 3 motores nuevos (nombre y qué hacen en una frase) para {CFG['marca']} ({CFG.get('descripcion','')}) que aumenten ventas, sin gastar dinero. Responde en español, una línea por motor.", max_llamadas=3)
        if t: props.append(dict(tipo="idea_ia", motivo="sin huecos detectados; ideas libres", texto=t[:800]))
    estado_txt = "datos insuficientes: la puntuación necesita al menos %d ejecuciones por motor" % CFG.get("aprendizaje_min_ejecuciones", 5) if not notas else f"{len(props)} propuestas"
    guardar_json(DATOS / "evolucion.json", dict(fecha=HOY.isoformat(), propuestas=props, huecos=huecos, aceptadas=[x for x in leer(DATOS / "evolucion.json", {}).get("aceptadas", [])], estado=estado_txt))
    tx = md_cab("Evolución de los motores", "Propone, no ejecuta: ningún motor se borra ni se apaga solo. El director decide.") + f"Estado: {estado_txt}\n\n"
    for p in props:
        if p["tipo"] == "reemplazo":
            tx += f"## Reemplazar `{p['motor']}` (nota {p['nota']})\nMotivo: {p['motivo']}.\n" + (f"Sustituto propuesto: **{p['idea']['nombre']}** — {p['idea']['que']}\n\n" if p.get("idea") else "Sin sustituto en la lista de ideas: pedir a la IA o al director.\n\n")
        elif p["tipo"] == "motor_nuevo":
            tx += f"## Motor nuevo para «{p['area']}»\nMotivo: {p['motivo']}.\nPropuesta: **{p['idea']['nombre']}** — {p['idea']['que']}\n\n"
        else: tx += f"## Ideas libres\n{p['texto']}\n\n"
    escribir(PROP / "EVOLUCION.md", tx)
    return R(estado_txt, len(props), len(props), dict(huecos=[h["area"] for h in huecos]))


@motor("x03_informe_director", "Informe diario al director", "mejora", fase=3, desc="Compone INFORME_AL_DIRECTOR.md: ventas, cinco acciones principales, qué necesita al dueño y estado de los motores.")
def informe():
    res = nucleo.RESULTADOS; venta = [m for m in REGISTRO.values() if m["venta"]]
    ok = sum(1 for r in res.values() if r["estado"] == "ok"); av = [k for k, r in res.items() if r["estado"] == "aviso"]; er = [k for k, r in res.items() if r["estado"] == "error"]
    top = sorted(nucleo.ACCIONES, key=lambda a: (a["p"], not a["venta"]))
    vistos = []; top5 = []
    for a in top:
        if a["texto"] not in vistos: vistos.append(a["texto"]); top5.append(a)
    top5 = top5[:5]
    dueno = [a for a in nucleo.ACCIONES if a["dueno"]]
    cif = leer(DATOS / "metricas_ventas.json", {}).get("cifras", {})
    ap = leer(DATOS / "aprendizaje.json", {}); ev = leer(DATOS / "evolucion.json", {})
    L = [f"# Informe diario al director · {CFG['marca']}", "", f"{firma()}", f"Fecha: {HOY.isoformat()} · Para: {CFG['director']}", f"Motores: **{sum(x.get('cuenta', 1) for x in CFG.get('existentes', [])) + sum(1 for m in REGISTRO.values() if m['id'] not in CFG.get('desactivar', []))}** (existentes {sum(x.get('cuenta', 1) for x in CFG.get('existentes', []))} + nuevos {sum(1 for m in REGISTRO.values() if m['id'] not in CFG.get('desactivar', []))}) · de ventas: {sum(1 for m in REGISTRO.values() if m['venta'])}", ""]
    L += ["## 1. Ventas y clientes nuevos", ""]
    L += [f"- {k}: {v}" for k, v in list(cif.items())[:8]] or ["- Todavía no hay cifras de altas leídas en los datos del repositorio."]
    ms = [r for k, r in res.items() if REGISTRO.get(k, {}).get("venta") and r["acciones"]]
    L += [f"- Motores de ventas que hoy dejaron trabajo listo: {len(ms)} de {len(venta)} (propuestas en `propuestas/`)."]
    L += ["", "## 2. Las 5 acciones principales para " + CFG["director"], ""]
    L += [f"{i}. {'[VENTAS] ' if a['venta'] else ''}{a['texto']}" for i, a in enumerate(top5, 1)] or ["- Sin acciones urgentes hoy."]
    L += ["", "## 3. Lo que necesita al dueño", ""]
    L += [f"- {a['texto']}" for a in dueno[:6]] or ["- Nada urgente. Pendientes habituales: aprobar propuestas de precios o de publicación si las quiere."]
    L += ["", "## 4. Estado de los motores nuevos", "", f"- Ejecutados hoy: {len(res)} · bien: {ok} · con aviso: {len(av)} · con error: {len(er)}"]
    if er: L += [f"- Con error: {', '.join(er[:8])}"]
    if av: L += [f"- Con aviso: {', '.join(av[:8])}"]
    L += [f"- Cambios aplicados hoy en la web (seguros, sin tocar precios ni pagos): {len(nucleo.CAMBIOS)}"]
    for c in nucleo.CAMBIOS[:6]: L += [f"  - {c['ruta']}: {c['motivo']}"]
    L += ["", "## 5. Autoaprendizaje", ""]
    if ap.get("notas"): L += [f"- Nota media de utilidad: {sum(v['nota'] for v in ap['notas'].values())/len(ap['notas']):.0f}/100 · peores: {', '.join(ap.get('peores', [])[:3])}"]
    else: L += ["- La puntuación empieza cuando cada motor acumula 5 ejecuciones."]
    L += [f"- Evolución: {ev.get('estado', 'sin datos')} (ver `propuestas/EVOLUCION.md`)", "", f"{firma()}", ""]
    escribir(RAIZ / "INFORME_AL_DIRECTOR.md", "\n".join(L))
    return R(f"informe escrito con {len(top5)} acciones", len(top5), 1)
