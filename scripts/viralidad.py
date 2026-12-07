#!/usr/bin/env python3
"""Motor de viralidad: mide qué publicaciones propias funcionan y deja que el publicador elija según eso.

Cada día:
  1) Lee las publicaciones ya publicadas (data/social_queue.json).
  2) Mide cada una con datos REALES: alcance, guardados y clics. Si hay acceso a Meta
     (secretos FB_PAGE_TOKEN / IG_USER_ID), usa los "insights" de Facebook e Instagram.
     Además suma las visitas a la web que llegaron con la etiqueta de esa publicación
     (data/analitica_resumen.json, solo si la analítica con consentimiento está activa).
  3) Puntúa ganchos (pregunta / número / afirmación), formatos, franjas horarias (UTC) y días.
  4) Escribe data/viralidad.json con puntuaciones y una recomendación.
Sin datos suficientes NO recomienda nada ("modo seco"): el publicador sigue como siempre.
No cambia el veto: el botón «No publicar» sigue mandando.
"""
import datetime
import re
import sys

import c16lib as c

PESOS = {"alcance": 1.0, "guardados": 5.0, "clics": 10.0, "visitas": 8.0}
MIN_MEDIDAS = 6        # publicaciones medidas antes de recomendar nada
MIN_POR_VALOR = 2      # publicaciones por valor para poder compararlo
VENTAJA = 1.15         # el mejor debe superar al segundo en un 15 %
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
GRAPH = "https://graph.facebook.com/v21.0"


# ------------------------------------------------------------------ rasgos de cada publicación
def gancho(texto):
    """Clasifica la primera línea: pregunta, número o afirmación."""
    for linea in (texto or "").splitlines():
        linea = linea.strip()
        if linea:
            break
    else:
        return "afirmacion"
    if "?" in linea or "¿" in linea:
        return "pregunta"
    if re.search(r"\d", linea):
        return "numero"
    return "afirmacion"


def franja(hora):
    ini = (hora // 6) * 6
    return "%02d-%02d UTC" % (ini, ini + 5)


def parse_dt(s):
    try:
        d = datetime.datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def publicaciones():
    q = c.cargar("social_queue.json", {"items": []})
    salida = []
    for it in q.get("items", []):
        if it.get("status") != "publicada":
            continue
        post = it.get("post") or {}
        es = post.get("es") or ""
        if isinstance(es, dict):
            es = es.get("text", "")
        pub = parse_dt(it.get("published"))
        if not pub:
            continue
        salida.append({
            "id": str(it.get("id") or it.get("key") or pub.isoformat()),
            "publicada": pub.isoformat(),
            "tipo": it.get("kind") or post.get("kind") or "post",
            "texto": es,
            "imagen": bool(post.get("image")),
            "links": it.get("links") or {},
            "campana": post.get("campana") or it.get("campana") or "",
        })
    return salida


def rasgos(p):
    d = parse_dt(p["publicada"])
    return {
        "gancho": gancho(p["texto"]),
        "formato": "%s·%s" % (p["tipo"], "imagen" if p["imagen"] else "texto"),
        "franja": franja(d.hour),
        "dia": DIAS[d.weekday()],
    }


# ------------------------------------------------------------------ medición real (Meta)
def _valor(dato):
    v = dato
    if isinstance(v, dict):
        v = sum(x for x in v.values() if isinstance(x, (int, float)))
    return v if isinstance(v, (int, float)) else None


def _insights(id_, metricas, token):
    """Pide métricas una a una (Meta las retira de vez en cuando) y devuelve {metrica: valor}."""
    out = {}
    for m in metricas:
        code, r = c.http("%s/%s/insights?%s" % (GRAPH, id_, c.urllib.parse.urlencode({"metric": m, "access_token": token})))
        if code == 200 and isinstance(r, dict):
            try:
                out[m] = _valor(r["data"][0]["values"][0]["value"])
            except (KeyError, IndexError, TypeError):
                pass
    return out


def medir_meta(pubs, previas):
    token, ig = c.env("FB_PAGE_TOKEN"), c.env("IG_USER_ID")
    if not token:
        return {}
    mapa_ig = {}
    if ig:
        code, r = c.http("%s/%s/media?%s" % (GRAPH, ig, c.urllib.parse.urlencode(
            {"fields": "id,permalink", "limit": 50, "access_token": token})))
        if code == 200 and isinstance(r, dict):
            mapa_ig = {m.get("permalink", "").rstrip("/"): m["id"] for m in r.get("data", []) if m.get("id")}
    limite = c.ahora() - datetime.timedelta(days=30)
    medidas = {}
    for p in pubs:
        antes = previas.get(p["id"])
        if antes and parse_dt(p["publicada"]) < limite:
            medidas[p["id"]] = antes      # ya madura: no se vuelve a pedir
            continue
        m = {"alcance": 0, "guardados": 0, "clics": 0, "fuentes": []}
        fb = (p["links"].get("Facebook") or "").rstrip("/").split("/")[-1]
        if fb:
            r = _insights(fb, ["post_impressions_unique", "post_total_media_view_unique", "post_clicks"], token)
            alc = r.get("post_impressions_unique") or r.get("post_total_media_view_unique")
            if alc is not None or r.get("post_clicks") is not None:
                m["alcance"] += alc or 0
                m["clics"] += r.get("post_clicks") or 0
                m["fuentes"].append("facebook")
        mid = mapa_ig.get((p["links"].get("Instagram") or "").rstrip("/"))
        if mid:
            r = _insights(mid, ["reach", "saved"], token)
            if r:
                m["alcance"] += r.get("reach") or 0
                m["guardados"] += r.get("saved") or 0
                m["fuentes"].append("instagram")
        if m["fuentes"]:
            medidas[p["id"]] = m
    return medidas


def visitas_por_campana():
    """Visitas anónimas llegadas con la etiqueta de la publicación (solo si hay analítica activa)."""
    r = c.cargar("analitica_resumen.json", {})
    return r.get("campanas") or {}


# ------------------------------------------------------------------ puntuación
def puntos(m):
    return sum(PESOS[k] * (m.get(k) or 0) for k in PESOS)


def puntuar(pubs, medidas):
    filas = []
    for p in pubs:
        m = medidas.get(p["id"])
        if not m:
            continue
        filas.append((p, m, puntos(m)))
    tabla = {"gancho": {}, "formato": {}, "franja": {}, "dia": {}}
    for p, m, pt in filas:
        for dim, val in rasgos(p).items():
            e = tabla[dim].setdefault(val, {"n": 0, "puntos": 0.0})
            e["n"] += 1
            e["puntos"] += pt
    for dim in tabla:
        for val, e in tabla[dim].items():
            e["media"] = round(e["puntos"] / e["n"], 1)
            e["puntos"] = round(e["puntos"], 1)
    return tabla, len(filas)


def recomendar(tabla, n):
    rec = {}
    if n < MIN_MEDIDAS:
        return rec, "Aún no hay publicaciones medidas suficientes (%d de %d): no se recomienda nada." % (n, MIN_MEDIDAS)
    for dim in ("gancho", "formato", "franja"):
        vals = sorted(((e["media"], v) for v, e in tabla[dim].items() if e["n"] >= MIN_POR_VALOR), reverse=True)
        if len(vals) < 2:
            continue
        (m1, v1), (m2, _v2) = vals[0], vals[1]
        if m1 > 0 and m1 >= m2 * VENTAJA:
            rec[dim] = v1
    rec["confianza"] = "alta" if n >= 20 else "media"
    rec["medidas"] = n
    return rec, ""


# ------------------------------------------------------------------ uso desde el publicador
def ajustar_hora(base):
    """Devuelve la primera hora >= base (máx. 12 h después) dentro de la franja que mejor funciona."""
    r = c.recomendacion()
    f = r.get("franja")
    if not f or r.get("confianza") not in ("media", "alta"):
        return base
    ini = int(f[:2])
    for extra in range(0, 13):
        t = (base + datetime.timedelta(hours=extra)).replace(minute=base.minute, second=0, microsecond=0)
        if ini <= t.hour <= ini + 5:
            return t
    return base


def gancho_pregunta_hoy(lang):
    """Texto de pregunta para abrir la publicación, solo si los datos dicen que las preguntas ganan."""
    r = c.recomendacion()
    if r.get("gancho") == "pregunta" and r.get("confianza") in ("media", "alta") and not c.explorar_hoy():
        return (c.GANCHO_PREGUNTA or {}).get(lang) or None
    return None


def preferir_formato(formato_base):
    """True si hoy toca dar prioridad al formato recomendado (2 de cada 3 días)."""
    r = c.recomendacion()
    f = (r.get("formato") or "")
    return bool(f) and f.split("·")[0] == formato_base and r.get("confianza") in ("media", "alta") and not c.explorar_hoy()


def formato_preferido():
    """Tipo de publicación (deal / marketing / tip...) que mejor funciona; None si no hay datos claros u hoy se explora."""
    r = c.recomendacion()
    f = (r.get("formato") or "").split("·")[0]
    if f and r.get("confianza") in ("media", "alta") and not c.explorar_hoy():
        return f
    return None


# ------------------------------------------------------------------ principal
def main():
    pubs = publicaciones()
    previo = c.cargar("viralidad.json", {})
    previas = previo.get("publicaciones", {})
    medidas = medir_meta(pubs, previas)
    camp = visitas_por_campana()
    for p in pubs:
        if p["campana"] and p["campana"] in camp:
            m = medidas.setdefault(p["id"], {"alcance": 0, "guardados": 0, "clics": 0, "fuentes": []})
            m["visitas"] = camp[p["campana"]]
            if "web" not in m["fuentes"]:
                m["fuentes"].append("web")
    # Lo que ya estaba medido y no se ha vuelto a pedir se conserva
    for pid, m in previas.items():
        medidas.setdefault(pid, m)
    tabla, n = puntuar(pubs, medidas)
    rec, nota = recomendar(tabla, n)
    modo = "datos" if n else "seco"
    if not n and not nota:
        nota = "Sin publicaciones medibles todavía (faltan redes conectadas o publicaciones hechas)."
    salida = {
        "negocio": c.NEGOCIO, "generado": c.ahora().isoformat(timespec="seconds"), "modo": modo,
        "publicaciones_publicadas": len(pubs), "publicaciones_medidas": n,
        "pesos": PESOS, "puntuaciones": tabla, "recomendacion": rec, "nota": nota,
        "publicaciones": {k: v for k, v in medidas.items() if k in {p["id"] for p in pubs}},
    }
    c.guardar("viralidad.json", salida)
    print("Viralidad:", modo, "| publicadas", len(pubs), "| medidas", n, "| recomendación", rec or "ninguna")
    return 0


if __name__ == "__main__":
    sys.exit(main())
