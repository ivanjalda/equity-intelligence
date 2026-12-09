#!/usr/bin/env python3
"""Publicación en redes con revisión y veto de 2 horas — Equity Intrinsic.

Flujo (todo automático; el dueño solo puede frenar):
  1) Toma la publicación del día que ya prepara el motor de mejora (data/social/AAAA-MM-DD.json, que escribe scripts/mejora_diaria.py).
  2) Revisión automática: texto y enlaces, imagen accesible, frases prohibidas, aviso obligatorio.
  3) Si falla algo: NO se publica y llega un aviso corto con el motivo.
  4) Si todo está bien: vista previa a Telegram con UN botón «🚫 No publicar». Pasadas 2 horas
     sin pulsarlo, sale sola en Facebook e Instagram. Si se pulsa, se cancela para siempre.
  5) Cada publicación guarda sus enlaces en data/social_queue.json (el motor de viralidad los mide).

Sin redes conectadas (faltan FB_PAGE_ID/FB_PAGE_TOKEN/IG_USER_ID) no hace nada: modo seco.
Sin poder leer el botón (por ejemplo, un webhook activo en el bot) NO publica nada.
SECO=1: enseña lo que haría sin enviar ni publicar.
"""
import datetime
import re
import sys
import uuid

import c16lib as c

try:
    import viralidad as vi
except Exception:  # noqa: BLE001
    vi = None

GRAPH = "https://graph.facebook.com/v21.0"
VETO_HORAS = 2
MAX_POR_EJECUCION = 3


def parse_dt(s):
    try:
        d = datetime.datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def url_completa(u):
    u = (u or "").strip()
    if not u:
        return ""
    return u if u.startswith("http") else "https://" + u.lstrip("/")


# ------------------------------------------------------------------ fuente de la publicación del día
def post_del_dia():
    d = c.cargar("social/%s.json" % c.hoy(), {})
    if not d or not d.get("es"):
        return None
    img = d.get("imagen") or ""
    return {"key": d["fecha"], "kind": "valor-del-dia", "title": "%s (%s)" % (d.get("ticker", ""), d["fecha"]),
            "es": d["es"] + "\n\n" + " ".join(d.get("hashtags_es", [])),
            "en": d.get("en", "") + "\n\n" + " ".join(d.get("hashtags_en", [])),
            "image": url_completa(img if img.startswith("http") else c.SITIO + "/" + img.lstrip("/")),
            "link": url_completa(d.get("enlace_es") or c.SITIO + "/")}


def post_legends():
    """Segunda publicación del día: «Veredicto de la Mesa de las Leyendas» (la prepara scripts/legends_table.py)."""
    d = c.cargar("social/legends-%s.json" % c.hoy(), {})
    if not d or not d.get("es") or not d.get("imagen"):
        return None
    img = d["imagen"]
    return {"key": "legends-" + d["fecha"], "kind": "legends-verdict", "title": "Legends %s (%s)" % (d.get("ticker", ""), d["fecha"]),
            "es": d["es"] + "\n\n" + " ".join(d.get("hashtags_es", [])),
            "en": d.get("en", "") + "\n\n" + " ".join(d.get("hashtags_en", [])),
            "image": url_completa(img if img.startswith("http") else c.SITIO + "/" + img.lstrip("/")),
            "link": url_completa(d.get("enlace_es") or c.SITIO + "/")}


# ------------------------------------------------------------------ cola
def cargar_cola():
    q = c.cargar("social_queue.json", {})
    q.setdefault("items", [])
    q.setdefault("vetoed_keys", [])
    q.setdefault("telegram_offset", 0)
    return q


def redes():
    out = []
    if c.env("FB_PAGE_ID") and c.env("FB_PAGE_TOKEN"):
        out.append("Facebook")
    if c.env("IG_USER_ID") and c.env("FB_PAGE_TOKEN"):
        out.append("Instagram")
    return out


def etiquetar(texto, campana):
    """Añade la etiqueta de origen a los enlaces propios que tengan ruta (para medir visitas)."""
    patron = re.compile(r"(?<![\w/@.])((?:https?://)?(?:www\.)?%s/[^\s)]*)" % re.escape(c.DOMINIO))

    def f(m):
        u = m.group(1)
        if "utm_campaign=" in u:
            return u
        sep = "&" if "?" in u else "?"
        return "%s%sutm_source=social&utm_campaign=%s" % (u, sep, campana)
    return patron.sub(f, texto)


def legible(post):
    es, en = post["es"], post["en"]
    return es + "\n\n— — —\n\n" + en if en and en != es else es


# ------------------------------------------------------------------ revisión
def revisar(post):
    motivos = []
    for lang in ("es", "en"):
        t = post.get(lang) or ""
        if not t.strip():
            motivos.append("falta el texto en %s" % lang.upper())
        bajo = t.lower()
        for f in c.FRASES_PROHIBIDAS:
            if f in bajo:
                motivos.append("frase no permitida («%s»)" % f)
    if c.AVISO_OBLIGATORIO:
        for lang, aviso in zip(("es", "en"), c.AVISO_OBLIGATORIO):
            if aviso.lower() not in (post.get(lang) or "").lower():
                motivos.append("falta el aviso obligatorio en %s" % lang.upper())
    if len(legible(post)) > 2100:
        motivos.append("texto demasiado largo para Instagram")
    img = post.get("image")
    if not img:
        motivos.append("falta la imagen")
    else:
        code, _ = c.http(img, metodo="HEAD", timeout=20)
        if code != 200:
            motivos.append("la imagen no está accesible (%s)" % code)
    code, _ = c.http(post.get("link") or c.SITIO + "/", metodo="HEAD", timeout=20)
    if code not in (200, 301, 302):
        motivos.append("el enlace no responde (%s)" % code)
    return motivos


# ------------------------------------------------------------------ veto
def leer_vetos(q):
    """Devuelve (leido_ok, ids_vetados). Mira el botón por Telegram y, si existe, por el worker."""
    vetados, ok = set(), False
    base = c.env("C16_VETO_URL")
    if base:
        for it in q["items"]:
            if it.get("status") == "pendiente":
                code, r = c.http(base.rstrip("/") + "/veto/" + it["id"], timeout=15)
                if code == 200:
                    ok = True
                    if str(r).strip() == "si":
                        vetados.add(it["id"])
    tok, dueno = c.env(*c.TG_TOKEN), c.env(*c.TG_CHAT)
    if tok:
        code, r = c.http("https://api.telegram.org/bot%s/getUpdates" % tok,
                         {"offset": q["telegram_offset"], "timeout": 0, "allowed_updates": ["callback_query"]}, timeout=20)
        if code == 200 and isinstance(r, dict) and r.get("ok"):
            ok = True
            for u in r.get("result", []):
                q["telegram_offset"] = max(q["telegram_offset"], u["update_id"] + 1)
                cb = u.get("callback_query") or {}
                m = re.match(r"^veto:(\S+)$", cb.get("data") or "")
                if m and str((cb.get("from") or {}).get("id")) == dueno:
                    vetados.add(m.group(1))
                    c.http("https://api.telegram.org/bot%s/answerCallbackQuery" % tok,
                           {"callback_query_id": cb["id"], "text": "Cancelada: no se publicará."})
    return ok, vetados


# ------------------------------------------------------------------ publicar
def publicar(post, campana):
    token = c.env("FB_PAGE_TOKEN")
    texto = etiquetar(legible(post), campana)
    resultados, enlaces = {}, {}
    if c.env("FB_PAGE_ID") and token:
        code, r = c.http("%s/%s/photos" % (GRAPH, c.env("FB_PAGE_ID")),
                         {"url": post["image"], "caption": texto, "access_token": token}, formulario=True)
        if isinstance(r, dict) and r.get("id"):
            resultados["facebook"] = "ok"
            enlaces["Facebook"] = "https://www.facebook.com/%s" % (r.get("post_id") or r["id"])
        else:
            resultados["facebook"] = str(r)[:200]
    if c.env("IG_USER_ID") and token:
        ig = c.env("IG_USER_ID")
        code, cre = c.http("%s/%s/media" % (GRAPH, ig),
                           {"image_url": post["image"], "caption": texto, "access_token": token}, formulario=True)
        if isinstance(cre, dict) and cre.get("id"):
            code, r = c.http("%s/%s/media_publish" % (GRAPH, ig),
                             {"creation_id": cre["id"], "access_token": token}, formulario=True)
            if isinstance(r, dict) and r.get("id"):
                resultados["instagram"] = "ok"
                code, pl = c.http("%s/%s?%s" % (GRAPH, r["id"], c.urllib.parse.urlencode(
                    {"fields": "permalink", "access_token": token})))
                enlaces["Instagram"] = (pl.get("permalink") if isinstance(pl, dict) else None) or "https://www.instagram.com/"
            else:
                resultados["instagram"] = str(r)[:200]
        else:
            resultados["instagram"] = str(cre)[:200]
    return resultados, enlaces


# ------------------------------------------------------------------ ejecución
def preparar_hoy(q, nets, post=None):
    post = post or post_del_dia()
    if not post:
        print("Hoy no hay publicación preparada por el motor de mejora.")
        return None
    if any(it.get("key") == post["key"] for it in q["items"]) or post["key"] in q["vetoed_keys"]:
        return None
    # Gancho: solo si los datos reales de viralidad dicen que las preguntas funcionan mejor
    if vi:
        for lang in ("es", "en"):
            g = vi.gancho_pregunta_hoy(lang)
            if g and "?" not in (post[lang].splitlines() or [""])[0]:
                post[lang] = g + "\n\n" + post[lang]
    ahora = c.ahora()
    it = {"id": post["key"], "key": post["key"], "kind": post["kind"], "title": post["title"],
          "created": ahora.isoformat(), "post": post}
    post["campana"] = "social-" + post["key"]
    motivos = revisar(post)
    if motivos:
        it["status"] = "rechazada"
        it["reason"] = motivos
        q["items"].append(it)
        c.telegram("⛔ %s: hoy no publico «%s».\nMotivo: %s." % (c.NEGOCIO, post["title"][:80], "; ".join(motivos[:3])))
        return it
    cuando = ahora + datetime.timedelta(hours=VETO_HORAS)
    if vi:
        cuando = vi.ajustar_hora(cuando)
    it["publish_after"] = cuando.isoformat()
    it["status"] = "pendiente"
    if post.get("aviso_ya_enviado"):
        it["preview"] = "enviada por el motor de la publicación"
    else:
        cab = ("👀 %s · Publicación revisada ✅\nSaldrá sola a partir de las %s UTC en: %s.\n"
               "Si NO quieres que salga, pulsa el botón.\n— — —\n" % (c.NEGOCIO, cuando.strftime("%H:%M"), ", ".join(nets)))
        r = c.telegram(cab + post["es"], [[{"text": "🚫 No publicar", "callback_data": "veto:" + it["id"]}]], foto=post["image"])
        if not r:
            it["status"] = "rechazada"
            it["reason"] = ["no se pudo enviar la vista previa a Telegram"]
        elif isinstance(r, dict):
            it["preview_message_id"] = r.get("message_id")
    q["items"].append(it)
    return it


def publicar_vencidas(q):
    ahora = c.ahora()
    hechas = []
    for it in q["items"]:
        if it.get("status") != "pendiente":
            continue
        if (parse_dt(it.get("publish_after")) or ahora) > ahora or len(hechas) >= MAX_POR_EJECUCION:
            continue
        if c.SECO:
            print("[seco] se publicaría:", it["title"])
            continue
        res, enl = publicar(it["post"], it["post"].get("campana", ""))
        it["status"] = "publicada"
        it["published"] = ahora.isoformat()
        it["results"], it["links"] = res, enl
        c.guardar("social_queue.json", q)      # guardado al momento: nunca se publica dos veces
        hechas.append(it)
        lineas = ["✅ %s: ya está publicado «%s»" % (c.NEGOCIO, it["title"][:80])]
        lineas += ["  %s: %s" % (k, v) for k, v in enl.items()]
        malas = [k for k, v in res.items() if v != "ok"]
        if malas:
            lineas.append("  No se pudo en: " + ", ".join(malas))
        c.telegram("\n".join(lineas))
    return hechas


def main():
    nets = redes()
    estado = {"actualizado": c.ahora().isoformat(timespec="seconds"), "redes": nets}
    if not nets:
        estado["modo"] = "seco"
        estado["motivo"] = "Sin redes conectadas (faltan FB_PAGE_ID, FB_PAGE_TOKEN e IG_USER_ID). No se prepara ni se avisa."
        c.guardar("social_estado.json", estado)
        print(estado["motivo"])
        return 0
    if not c.telegram_listo() and not c.SECO:
        print("Falta Telegram: sin vista previa no se publica nada.")
        return 0
    q = cargar_cola()
    leido, vetados = leer_vetos(q)
    for v in vetados:
        if v not in q["vetoed_keys"]:
            q["vetoed_keys"].append(v)
    for it in q["items"]:
        if it.get("status") == "pendiente" and it["key"] in q["vetoed_keys"]:
            it["status"] = "cancelada"
    if not (leido or c.SECO):
        estado["aviso"] = "No se puede leer el botón «No publicar»: no se publica nada."
        estado["modo"] = "parado"
        c.guardar("social_estado.json", estado)
        print(estado["aviso"])
        return 0
    preparar_hoy(q, nets)
    lp = post_legends()
    if lp:
        preparar_hoy(q, nets, lp)
    publicar_vencidas(q)
    q["items"] = q["items"][-300:]
    q["vetoed_keys"] = q["vetoed_keys"][-1000:]
    estado["modo"] = "activo"
    c.guardar("social_queue.json", q)
    c.guardar("social_estado.json", estado)
    return 0


if __name__ == "__main__":
    sys.exit(main())
