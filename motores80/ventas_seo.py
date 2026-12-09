# -*- coding: utf-8 -*-
"""Motores de VENTAS: buscadores, conversión y estructura de embudo (propuestas y arreglos seguros)."""
import html as _h
import json, re
from collections import Counter, defaultdict
from nucleo import *


def _esc(t):
    return _h.escape(t, quote=True)


def _kws():
    return [(k, "es") for k in CFG.get("keywords_es", [])] + [(k, "en") for k in CFG.get("keywords_en", [])]


def _cubre(p, k):
    t = set(tokens(k, 3))
    if not t: return 0
    campos = set(tokens(" ".join([p.titulo, " ".join(p.h1), " ".join(p.h2), p.ruta.replace("-", " ").replace("/", " ").replace(".html", "")]), 3))
    return len(t & campos) / len(t)


import threading
_LOCK = threading.Lock(); _BR = {}


def _brecha():
    with _LOCK:
        if not _BR:
            ps = indexables(); gaps = []; cub = []
            for k, idi in _kws():
                mejor = max(((_cubre(p, k), p.ruta) for p in ps), default=(0, ""))
                (cub if mejor[0] >= 0.75 else gaps).append(dict(k=k, idioma=idi, mejor=mejor[0], pagina=mejor[1]))
            _BR.update(gaps=gaps, cubiertas=cub)
    return _BR


@motor("v01_brecha_palabras", "Brecha de palabras clave", "seo", venta=True, desc="Cruza las palabras clave de la marca con títulos, h1, h2 y URLs de la web y lista las que no tienen página propia.")
def brecha_palabras():
    gaps, cubiertas = _brecha()["gaps"], _brecha()["cubiertas"]
    guardar_json(DATOS / "brecha_palabras.json", dict(gaps=gaps, cubiertas=cubiertas))
    for g in gaps[:3]:
        accion(2, f"Crear página para «{g['k']}» ({g['idioma']}): hoy la mejor es {g['pagina']} y solo cubre {int(g['mejor']*100)} %.", venta=True, motor_id="v01")
    return R(f"{len(gaps)} palabras clave sin página propia de {len(gaps)+len(cubiertas)}", len(gaps), min(len(gaps), 3), dict(gaps=[g['k'] for g in gaps][:20]))


def _plantilla_landing(k, idi, rel, cta, cuerpo):
    marca = CFG["marca"]; es = idi == "es"
    h = "".join(f'<li><a href="/{r}">{t}</a></li>' for r, t in rel)
    return f'''<!doctype html>
<html lang="{idi}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{k.capitalize()} | {marca}</title>
<meta name="description" content="{(cuerpo.split(chr(10))[0] if cuerpo else k)[:150]}">
<meta name="robots" content="noindex"><link rel="canonical" href="https://{dominio()}/{re.sub(r"[^a-z0-9]+", "-", k.lower()).strip("-")}.html">
</head><body>
<main style="width:100%;max-width:none;padding:24px">
<h1>{k.capitalize()}</h1>
{"".join(f"<p>{x}</p>" for x in cuerpo.split(chr(10)) if x.strip())}
<h2>{"Sigue leyendo" if es else "Keep reading"}</h2><ul>{h}</ul>
<p><a href="{cta}">{"Empieza gratis" if es else "Start free"}</a></p>
</main></body></html>
'''


@motor("v02_landings_borrador", "Borradores de páginas de búsqueda", "seo", venta=True, ia=True, desc="Escribe, listo para subir, el borrador HTML de las 3 páginas nuevas más rentables de la brecha de palabras (rotando cada día).")
def landings_borrador():
    d = _brecha()["gaps"]
    if not d: return R("sin brecha que cubrir hoy", 0, 0)
    ps = indexables(); n = 0; hechos = []
    ini = (HOY.toordinal() * 3) % max(1, len(d))
    for g in (d[ini:] + d[:ini])[:3]:
        rel = sorted(((_cubre(p, g["k"]), p.ruta, p.h1[0] if p.h1 else p.titulo) for p in ps if p.es == (g["idioma"] == "es")), reverse=True)[:4]
        base = ia(f"Escribe 2 párrafos breves y útiles (idioma {g['idioma']}) para la página «{g['k']}» de {CFG['marca']} ({CFG.get('descripcion','')}). Sin cifras inventadas, sin promesas de resultados.", max_llamadas=4)
        if not base:
            base = (f"{g['k'].capitalize()}: guía práctica de {CFG['marca']}.\nAquí reunimos lo esencial sobre {g['k']} y te llevamos a las páginas de la web que lo explican paso a paso." if g["idioma"] == "es" else
                    f"{g['k'].capitalize()}: a practical guide from {CFG['marca']}.\nHere is what matters about {g['k']}, with links to the pages that explain it step by step.")
        slug = re.sub(r"[^a-z0-9]+", "-", g["k"].lower()).strip("-")
        if escribir(PROP / "landings" / f"{slug}.html", _plantilla_landing(g["k"], g["idioma"], [(r, t) for _, r, t in rel], CFG.get("cta_url", "/"), base)): n += 1
        hechos.append(slug)
    return R(f"{len(hechos)} borradores de página en propuestas/landings/", len(hechos), len(hechos), dict(paginas=hechos))


@motor("v03_faq_schema", "FAQ con datos estructurados", "seo", venta=True, fase=0, desc="Añade JSON-LD FAQPage a las páginas que ya muestran preguntas (details/summary) y aún no lo tienen. Cambio en vivo y seguro.")
def faq_schema():
    n = 0; prop = []
    for p in indexables():
        if any("FAQPage" in x for x in p.ld) or len(p.preguntas) < 2: continue
        if "data-l=" in p.html or 'data-es=' in p.html: continue   # páginas con dos idiomas mezclados: solo propuesta
        pares = re.findall(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>\s*(.*?)</details>", p.html, flags=re.S)
        qa = []
        for q, a in pares:
            q = re.sub(r"<[^>]+>", "", q).strip(); a = re.sub(r"<[^>]+>", " ", a); a = re.sub(r"\s+", " ", a).strip()
            if 8 <= len(q) <= 200 and len(a) >= 20: qa.append((q, a[:600]))
        if len(qa) < 2: continue
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}
        bloque = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n"
        if "</head>" in p.html and cambiar(p.ruta, p.html.replace("</head>", bloque + "</head>", 1), "FAQPage JSON-LD", "v03"): n += 1
        else: prop.append(p.ruta)
    return R(f"{n} páginas con FAQPage añadido", n, n, dict(pendientes=prop[:20]))


@motor("v04_titulos_ctr", "Títulos que atraen clics", "seo", venta=True, desc="Detecta títulos largos, cortos o sin marca y propone una reescritura con h1 + marca.")
def titulos_ctr():
    filas = []
    for p in indexables():
        t = p.titulo; m = CFG["marca"]
        if not t: filas.append((p.ruta, "sin título", f"{(p.h1 or [p.ruta])[0]} | {m}")); continue
        if len(t) > 65: filas.append((p.ruta, f"largo ({len(t)})", (t[:58].rsplit(" ", 1)[0] + f" | {m}")[:65]))
        elif len(t) < 25: filas.append((p.ruta, f"corto ({len(t)})", f"{t} | {m}"))
    tx = md_cab("Títulos propuestos", "Revisar y aplicar a mano o con el revisor.") + "| Página | Problema | Propuesta |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in filas[:120])
    escribir(PROP / "titulos_ctr.md", tx)
    if filas: accion(3, f"Reescribir {len(filas)} títulos (propuestas en propuestas/titulos_ctr.md).", venta=True, motor_id="v04")
    return R(f"{len(filas)} títulos mejorables", len(filas), 1 if filas else 0, dict(ejemplos=[f[0] for f in filas[:10]]))


@motor("v05_enlaces_sugeridos", "Enlaces internos sugeridos", "seo", venta=True, desc="Propone enlaces entre páginas que hablan de lo mismo y hoy no se enlazan.")
def enlaces_sugeridos():
    ps = indexables(); g = enlaces_internos(); tk = {p.ruta: set(tokens(p.titulo + " " + " ".join(p.h1), 4)) for p in ps}
    prop = []
    for p in ps[:1500]:
        mejor = []
        for q in ps:
            if q.ruta == p.ruta or q.ruta in g.get(p.ruta, ()) or q.es != p.es: continue
            c = len(tk[p.ruta] & tk[q.ruta])
            if c >= 2: mejor.append((c, q.ruta, (q.h1 or [q.titulo])[0]))
        mejor.sort(reverse=True)
        for c, r, t in mejor[:2]: prop.append((p.ruta, r, t))
    prop = prop[:150]
    escribir(PROP / "enlaces_internos.md", md_cab("Enlaces internos sugeridos") + "| Desde | Hacia | Texto del enlace |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {t} |\n" for a, b, t in prop))
    return R(f"{len(prop)} enlaces internos sugeridos", len(prop), 1 if prop else 0)


def _top_paginas(n=14, idioma=None):
    ps = [p for p in indexables() if p.h1 and p.palabras > 150 and (idioma is None or p.es == (idioma == "es"))]
    ps.sort(key=lambda p: (-p.palabras, p.ruta))
    ini = (HOY.toordinal() * 3) % max(1, len(ps))
    return (ps[ini:] + ps[:ini])[:n]


def _imagen(p):
    og = p.og.get("og:image")
    return og if og else None


@motor("v06_pinterest_pines", "Calendario de Pinterest", "social", venta=True, desc="Plan de 14 días de pines (título, descripción, tablero, enlace con UTM) con la imagen real de la página.")
def pinterest():
    filas = []; uso = Counter(p.og.get("og:image") for p in indexables() if p.og.get("og:image"))
    for i, p in enumerate(_top_paginas(14)):
        img = _imagen(p)
        if img and uso[img] > 3: img = None
        filas.append(f"| {i+1} | {(p.h1[0])[:95]} | {(p.desc or p.texto[:150])[:300]} | {CFG.get('tablero','Guías')} | {utm(p.url,'pinterest','pin')} | {img or 'FALTA foto real propia con logo (la imagen de la página es genérica): no publicar sin ella'} |")
    escribir(PROP / "social" / "pinterest.md", md_cab("Pines de Pinterest (14 días)", "Solo fotos de aspecto real y con el logo; nada de renders planos ni recortes feos (redes_calidad).") + "| Día | Título | Descripción | Tablero | Enlace | Imagen |\n|---|---|---|---|---|---|\n" + "\n".join(filas) + "\n")
    sin = sum(1 for f in filas if "FALTA" in f)
    return R(f"{len(filas)} pines planificados; {sin} sin imagen válida", len(filas), len(filas), dict(sin_imagen=sin))


GANCHOS_ES = ["Lo que casi nadie te cuenta sobre {t}", "3 errores con {t} que te cuestan tiempo", "{t}: explicado en 30 segundos", "Si haces esto con {t}, para ya", "La forma más sencilla de entender {t}"]
GANCHOS_EN = ["What almost nobody tells you about {t}", "3 mistakes with {t} that cost you time", "{t}: explained in 30 seconds", "If you do this with {t}, stop now", "The simplest way to understand {t}"]


def _gancho(p, i):
    return (GANCHOS_ES if p.es else GANCHOS_EN)[i % 5].format(t=(p.h1[0] if p.h1 else p.titulo)[:60])


@motor("v07_tiktok_guiones", "Guiones de TikTok/Shorts", "social", venta=True, ia=True, desc="7 guiones de 20-30 s con gancho de 3 segundos, 3 puntos de la propia página y llamada a la acción.")
def tiktok():
    out = []
    for i, p in enumerate(_top_paginas(7)):
        pts = [x for x in (p.h2 or [])[:3]] or [s[:80] for s in p.parrafos[:3]]
        out.append(f"## Día {i+1} · {p.h1[0][:70]}\n- Gancho (0-3 s): {_gancho(p, i)}\n- Puntos: " + "; ".join(pts) + f"\n- Cierre: «Más en {dominio()}»  ·  Enlace: {utm(p.url,'tiktok','guion')}\n- Imagen/vídeo: material propio real con logo de {CFG['marca']}.\n")
    escribir(PROP / "social" / "tiktok_guiones.md", md_cab("Guiones cortos (TikTok, Reels, Shorts)") + "\n".join(out))
    return R(f"{len(out)} guiones", len(out), len(out))


@motor("v08_instagram_calendario", "Calendario de Instagram", "social", venta=True, desc="7 publicaciones con texto, hashtags y esquema de carrusel sacados de páginas reales.")
def instagram():
    out = []
    for i, p in enumerate(_top_paginas(7)):
        tags = " ".join("#" + w for w in dict.fromkeys(tokens(" ".join(p.h1) + " " + CFG["marca"], 4)))[:120]
        puntos = (p.h2 or [s[:60] for s in p.parrafos[:4]])[:5]
        out.append(f"## Día {i+1} · {p.h1[0][:70]}\n{_gancho(p, i)}\n\nCarrusel: portada con logo + " + " | ".join(puntos) + f" | llamada a la acción.\nTexto: {(p.desc or p.texto[:160])[:220]}\n{tags}\nLink en bio: {utm(p.url,'instagram','post')}\n")
    escribir(PROP / "social" / "instagram.md", md_cab("Instagram (7 días)", "Foto real con logo; sin renders.") + "\n".join(out))
    return R(f"{len(out)} publicaciones preparadas", len(out), len(out))


@motor("v09_youtube_titulos", "Títulos y descripciones de YouTube", "social", venta=True, desc="Títulos (<60), descripciones y capítulos a partir de las secciones h2 de las mejores páginas.")
def youtube():
    out = []
    for p in _top_paginas(5):
        caps = "\n".join(f"{i*2:02d}:00 {h[:60]}" for i, h in enumerate(p.h2[:6]))
        out.append(f"## {p.h1[0][:58]}\n{(p.desc or p.texto[:200])[:240]}\n\nCapítulos:\n{caps}\n\nMás: {utm(p.url,'youtube','video')}\n")
    escribir(PROP / "social" / "youtube.md", md_cab("YouTube") + "\n".join(out))
    return R(f"{len(out)} fichas de vídeo", len(out), len(out))


@motor("v10_email_bienvenida", "Secuencia de bienvenida por correo", "email", venta=True, desc="Borrador de 5 correos de bienvenida para Brevo con las páginas reales de la web (solo borrador, nunca se envía).")
def email_bienvenida():
    es = CFG.get("idiomas", ["es"])[0] == "es"
    top = _top_paginas(4, "es" if es else "en") or _top_paginas(4)
    li = lambda i: (top[i % len(top)].h1[0], top[i % len(top)].url) if top else (CFG["marca"], f"https://{dominio()}/")
    asuntos = ["Bienvenido a {m}: empieza por aquí", "{t}: lo más leído", "Un error común y cómo evitarlo", "{t}: guía paso a paso", "¿Qué te falta para dar el siguiente paso?"] if es else \
              ["Welcome to {m}: start here", "{t}: most read", "A common mistake and how to avoid it", "{t}: step-by-step guide", "What's missing for your next step?"]
    tx = md_cab("Secuencia de bienvenida (5 correos)", f"Remitente: {CFG['correo_marca']}. Incluir enlace de baja y dirección postal de la empresa.")
    for i, a in enumerate(asuntos):
        t, u = li(i)
        tx += f"## Correo {i+1} (día {[0,1,3,6,10][i]})\nAsunto: {a.format(m=CFG['marca'], t=t[:40])}\nCuerpo: saludo breve, 1 idea útil sacada de la página, botón a {utm(u,'email','bienvenida')}. Cierre firmado por {CFG['marca']}.\n\n"
    escribir(PROP / "email" / "bienvenida.md", tx)
    return R("secuencia de 5 correos preparada", 5, 1)


@motor("v11_email_reactivacion", "Reactivación y recuperación de altas", "email", venta=True, desc="Borrador de flujo de reactivación (30/60/90 días sin abrir) y de recuperación de quien empezó el alta y no terminó.")
def email_reactivacion():
    c = CFG["marca"]
    tx = md_cab("Reactivación y recuperación", "Borradores para Brevo; el envío lo aprueba el dueño.") + f"""## Flujo A · alta empezada y no terminada
1. A las 2 h: «Te quedaste a un paso de {c}» + botón directo a {CFG.get('cta_url','/')}
2. A las 48 h: una duda frecuente resuelta con enlace a una página real
3. A los 5 días: último aviso amable, sin presión

## Flujo B · suscriptor dormido
- 30 días sin abrir: lo más leído del mes. 60 días: encuesta de 1 pregunta. 90 días: «¿Seguimos?» y baja automática si no responde.

Reglas: baja visible en cada correo, nada de urgencias falsas, sin cifras inventadas.
"""
    escribir(PROP / "email" / "reactivacion.md", tx)
    return R("2 flujos preparados", 2, 1)


@motor("v12_newsletter_semana", "Boletín semanal", "email", venta=True, desc="Boletín de la semana con las páginas más nuevas o actualizadas de la web.")
def newsletter():
    f = fecha_paginas(); rec = sorted(((f.get(p.ruta), p) for p in indexables() if f.get(p.ruta)), key=lambda x: x[0], reverse=True)
    rec = [(d, p) for d, p in rec if p.h1 and p.palabras > 120][:5]
    tx = md_cab("Boletín de la semana") + f"Asunto: Lo nuevo en {CFG['marca']} esta semana\n\n" + "".join(f"- **{p.h1[0]}** ({d}) — {(p.desc or p.texto[:140])[:160]} → {utm(p.url,'email','boletin')}\n" for d, p in rec)
    escribir(PROP / "email" / "boletin_semana.md", tx)
    return R(f"{len(rec)} novedades en el boletín", len(rec), 1 if rec else 0)


@motor("v13_lead_magnets", "Imanes de suscriptores", "email", venta=True, desc="Ideas de regalo gratuito (lista de comprobación, plantilla, mini-guía) a partir de los temas con más páginas.")
def lead_magnets():
    cont = Counter()
    for p in indexables():
        for w in set(tokens(" ".join(p.h1), 5)): cont[w] += 1
    top = [w for w, _ in cont.most_common(8)]
    ideas = [f"- Lista de comprobación «{w}» en 1 página (PDF con logo de {CFG['marca']}) a cambio del correo; hay {cont[w]} páginas sobre el tema para alimentarla." for w in top]
    escribir(PROP / "email" / "lead_magnets.md", md_cab("Imanes de suscriptores") + "\n".join(ideas) + "\n")
    return R(f"{len(top)} ideas de regalo gratuito", len(top), 1 if top else 0, dict(temas=top))


@motor("v14_cta_auditoria", "Auditoría de llamadas a la acción", "cro", venta=True, desc="Lista las páginas con contenido que no enlazan a ninguna página de conversión y propone dónde colocar el botón.")
def cta_auditoria():
    cta = [c.lower() for c in CFG.get("cta_urls", [])]; sin = []
    for p in indexables():
        if p.palabras < 200: continue
        hrefs = " ".join(h.lower() for h, _ in p.links)
        if not any(c in hrefs for c in cta): sin.append(p.ruta)
    escribir(PROP / "cro" / "paginas_sin_cta.md", md_cab("Páginas sin llamada a la acción", f"Conversión = {', '.join(CFG.get('cta_urls', []))}") + "\n".join(f"- {r}" for r in sin[:300]) + "\n")
    if sin: accion(2, f"{len(sin)} páginas con contenido no llevan a ningún botón de conversión (lista en propuestas/cro/paginas_sin_cta.md).", venta=True, motor_id="v14")
    return R(f"{len(sin)} páginas sin llamada a la acción", len(sin), 1 if sin else 0)


@motor("v15_embudo_mapa", "Mapa del embudo", "cro", venta=True, desc="Calcula cuántos clics hay desde cada página hasta la conversión y señala las que están a más de 3.")
def embudo():
    g = enlaces_internos(); cta = CFG.get("cta_urls", [])
    obj = {r for r in todos_los_archivos() if r.endswith(".html") and any(c.strip("/").lower() in r.lower() for c in cta)} or {"index.html"}
    inv = defaultdict(set)
    for o, ds in g.items():
        for d in ds: inv[d].add(o)
    dist = {r: 0 for r in obj}; cola = list(obj)
    while cola:
        x = cola.pop(0)
        for y in inv.get(x, ()):
            if y not in dist: dist[y] = dist[x] + 1; cola.append(y)
    lejos = [p.ruta for p in indexables() if dist.get(p.ruta, 99) > 3]
    guardar_json(DATOS / "embudo.json", dict(objetivos=sorted(obj), lejos=lejos[:200], total_lejos=len(lejos)))
    return R(f"{len(lejos)} páginas a más de 3 clics de la conversión", len(lejos), 1 if lejos else 0)


@motor("v16_cro_movil", "Conversión en móvil", "cro", venta=True, desc="Comprueba viewport, imágenes sin tamaño, texto sin respiración y si la llamada a la acción aparece en el primer pantallazo.")
def cro_movil():
    mal = []; cta = [c.lower() for c in CFG.get("cta_urls", [])]
    for p in indexables():
        f = []
        if not p.p.viewport: f.append("sin viewport")
        prim = " ".join(h.lower() for h, _ in p.links[:12])
        if p.palabras > 200 and cta and not any(c in prim for c in cta): f.append("sin botón de conversión entre los primeros enlaces")
        sin_tam = [i for i in p.imgs if not (i.get("width") and i.get("height")) and not i.get("style")]
        if len(sin_tam) > 3: f.append(f"{len(sin_tam)} imágenes sin ancho/alto (saltos de diseño)")
        if f: mal.append((p.ruta, f))
    escribir(PROP / "cro" / "movil.md", md_cab("Conversión en móvil") + "\n".join(f"- {r}: {'; '.join(f)}" for r, f in mal[:300]) + "\n")
    return R(f"{len(mal)} páginas con problemas de móvil", len(mal), 1 if mal else 0)


@motor("v17_afiliados_alianzas", "Alianzas y afiliados", "alianzas", venta=True, desc="Busca categorías de socios y redacta la búsqueda y el mensaje de contacto (sin inventar empresas).")
def afiliados():
    seg = CFG.get("alianzas", [])
    tx = md_cab("Alianzas y afiliados", "Nada se envía solo; sin inventar nombres: usa estas búsquedas para encontrar candidatos reales.")
    for s in seg:
        tx += f"## {s['tipo']}\n- Búsqueda: {s['busqueda']}\n- Qué ofrecemos: {s['oferta']}\n- Mensaje: «Hola, soy del equipo de {CFG['marca']} ({dominio()}). {s['oferta']} ¿Hablamos?»\n- Aviso: indicar siempre la relación comercial (FTC).\n\n"
    escribir(PROP / "alianzas" / "afiliados.md", tx)
    return R(f"{len(seg)} segmentos de alianza", len(seg), len(seg))


@motor("v18_foros_respuestas", "Respuestas útiles para foros", "comunidad", venta=True, ia=True, desc="Borradores de respuestas útiles (con aviso de afiliación) a preguntas frecuentes de Reddit/Quora, tomadas de las dudas de la propia web.")
def foros():
    foros = CFG.get("foros", [])
    preg = []
    for p in indexables():
        for q in p.preguntas[:3]:
            if q.endswith("?") or q.startswith("¿"): preg.append((q, p))
    preg = preg[(HOY.toordinal() % 7) * 3:][:6]
    tx = md_cab("Respuestas para foros", "Reglas: responder primero con valor, avisar de que somos de la marca, enlazar solo si encaja y la norma del foro lo permite. Nada automático.")
    for q, p in preg:
        tx += f"## {q}\nDónde: {', '.join(foros[:3])}\nRespuesta: (1) responde la duda en 3-4 frases con lo que dice la página; (2) «Soy parte del equipo de {CFG['marca']}; lo explicamos con más detalle aquí: {p.url}».\n\n"
    escribir(PROP / "comunidad" / "foros.md", tx)
    return R(f"{len(preg)} respuestas preparadas", len(preg), len(preg))


@motor("v19_marketplace_borradores", "Fichas para tiendas externas", "marketplace", venta=True, desc="Fichas listas para Gumroad, Hotmart, KDP, Udemy, Etsy... a partir del contenido real de la web.")
def marketplace():
    mp = CFG.get("marketplaces", [])
    tops = _top_paginas(3)
    tx = md_cab("Fichas para plataformas externas", "Crear la ficha solo con autorización del dueño y sin gastar nada.")
    for m in mp:
        for p in tops[:1]:
            tx += f"## {m} · {p.h1[0][:80]}\n- Título: {p.h1[0][:80]} — por {CFG['marca']}\n- Descripción: {(p.desc or p.texto[:300])[:300]}\n- Capítulos: {'; '.join(p.h2[:8])}\n- Portada: imagen real con el logo de {CFG['marca']}.\n- Enlace de vuelta a la web: {utm(p.url, m.lower(), 'ficha')}\n\n"
    escribir(PROP / "marketplace" / "fichas.md", tx)
    return R(f"{len(mp)} plataformas con ficha", len(mp), len(mp))


@motor("v20_backlinks_directorios", "Directorios y enlaces entrantes", "alianzas", venta=True, desc="Lista de comprobación de directorios y comunidades gratuitas donde dar de alta la web, con seguimiento de lo ya hecho.")
def backlinks():
    estado = leer(DATOS / "backlinks.json", {"hecho": []})
    lista = CFG.get("directorios", [])
    pend = [d for d in lista if d not in estado["hecho"]]
    escribir(PROP / "alianzas" / "directorios.md", md_cab("Directorios y comunidades") + "Pendientes (marcar en data/motores80/backlinks.json al hacerlo):\n" + "\n".join(f"- [ ] {d}" for d in pend) + "\n")
    guardar_json(DATOS / "backlinks.json", estado)
    return R(f"{len(pend)} directorios pendientes de {len(lista)}", len(pend), 1 if pend else 0)


@motor("v21_notas_prensa", "Notas de prensa", "alianzas", venta=True, ia=True, desc="Nota de prensa y mensaje a periodistas/bloggers a partir del contenido más nuevo.")
def prensa():
    f = fecha_paginas(); cand = sorted(((f.get(p.ruta), p) for p in indexables() if p.h1 and p.palabras > 300 and f.get(p.ruta)), key=lambda x: x[0], reverse=True)[:1]
    if not cand: return R("sin novedad para nota", 0, 0)
    d, p = cand[0]
    tx = md_cab("Nota de prensa") + f"**{p.h1[0]}**\n\n{CFG['marca']} publica {p.h1[0].lower()} ({d}). {(p.desc or p.texto[:200])[:260]}\n\nMás: {p.url}\nContacto de prensa: {CFG['correo_marca']}\n\n### Mensaje a un periodista\nHola, soy de {CFG['marca']}. Creemos que a tu audiencia le sirve «{p.h1[0]}». Lo tienes aquí: {p.url}. Si quieres datos o una entrevista, escríbenos.\n"
    escribir(PROP / "alianzas" / "nota_prensa.md", tx)
    return R("nota de prensa preparada", 1, 1)


@motor("v22_precios_propuesta", "Propuesta de planes y precios", "precios", venta=True, desc="Revisa los planes de negocio.json y propone estructura de precios (solo propuesta: nunca toca precios ni pagos).")
def precios():
    neg = leer(RAIZ / "yarvis" / "negocio.json", {}); prod = neg.get("productos", [])
    ref = []
    for x in prod:
        pr = x.get("precio_eur") if x.get("precio_eur") is not None else x.get("precio")
        ref.append(f"- {x.get('nombre')}: {pr if pr is not None else 'sin precio'} ({x.get('periodo','')})")
    bajos = [x for x in prod if isinstance(x.get("precio_eur", x.get("precio")), (int, float)) and 0 < x.get("precio_eur", x.get("precio")) < 3]
    tx = md_cab("Planes y precios (propuesta, no se aplica)", "Cambiar precios o crear productos en Stripe necesita permiso expreso del dueño.") + "Planes actuales:\n" + ("\n".join(ref) or "- (ninguno de pago publicado)") + "\n\n"
    tx += "Propuestas:\n- Un plan central claro (el que se destaca) y uno superior con más servicio; el barato como puerta de entrada, no como único.\n- Un precio demasiado bajo puede restar confianza: probar dos niveles más altos con garantía de devolución visible.\n- Plan anual con 2 meses gratis para subir el valor por cliente.\n"
    if bajos: tx += f"- Atención: {len(bajos)} plan(es) por debajo de 3 por periodo: valorar subirlos.\n"
    escribir(PROP / "precios" / "planes.md", tx)
    if bajos: accion(3, "Valorar subir planes con precio muy bajo (propuesta en propuestas/precios/planes.md; necesita permiso del dueño).", venta=True, dueno=True, motor_id="v22")
    return R(f"{len(prod)} planes revisados, {len(bajos)} con precio muy bajo", len(bajos), 1)


@motor("v23_prueba_social", "Prueba social real", "cro", venta=True, desc="Localiza páginas clave sin testimonios ni cifras reales y prepara la forma de pedir opiniones (no inventa reseñas).")
def prueba_social():
    pal = ("testimonio", "reseña", "opinión", "opiniones", "review", "testimonial", "rated", "valoración")
    sin = [p.ruta for p in indexables() if p.palabras > 150 and any(c.strip('/').lower() in p.ruta.lower() for c in CFG.get("cta_urls", [])) and not any(w in p.texto.lower() for w in pal)]
    tx = md_cab("Prueba social") + "Páginas de conversión sin opiniones visibles:\n" + "\n".join(f"- {r}" for r in sin) + f"\n\nCómo conseguir opiniones reales: correo a los 14 días del alta con 1 pregunta y permiso para publicar; mostrar nombre de pila y fecha; NUNCA inventar ni comprar reseñas.\nCorreo de contacto: {CFG['correo_marca']}\n"
    escribir(PROP / "cro" / "prueba_social.md", tx)
    return R(f"{len(sin)} páginas de conversión sin opiniones", len(sin), 1 if sin else 0)


@motor("v24_utm_enlaces", "Hoja de enlaces con UTM", "social", venta=True, desc="Genera la hoja de enlaces con UTM por canal para las 20 páginas principales, para saber qué red vende.")
def utms():
    redes = CFG.get("redes", ["instagram", "tiktok", "pinterest", "facebook", "youtube", "email"])
    ps = _top_paginas(20)
    csv = "pagina,red,enlace\n" + "".join(f"{p.ruta},{r},{utm(p.url, r, 'organico')}\n" for p in ps for r in redes)
    escribir(PROP / "social" / "utm.csv", csv)
    return R(f"{len(ps) * len(redes)} enlaces con UTM", len(ps) * len(redes), 0)


@motor("v25_clusters_contenido", "Grupos de contenido", "seo", venta=True, desc="Agrupa páginas por tema, elige la página eje y detecta páginas huérfanas sin enlaces entrantes.")
def clusters():
    g = enlaces_internos(); entran = Counter()
    for o, ds in g.items():
        for d in ds:
            if d != o: entran[d] += 1
    huerf = [p.ruta for p in indexables() if entran[p.ruta] == 0 and p.ruta != "index.html"]
    tema = defaultdict(list)
    for p in indexables():
        for w in set(tokens(" ".join(p.h1), 5)): tema[w].append(p.ruta)
    gr = sorted(((w, rs) for w, rs in tema.items() if len(rs) >= 4), key=lambda x: -len(x[1]))[:12]
    tx = md_cab("Grupos de contenido") + "".join(f"## {w} ({len(rs)} páginas)\nEje sugerido: {max(rs, key=lambda r: entran[r])}\n\n" for w, rs in gr) + f"## Páginas huérfanas ({len(huerf)})\n" + "\n".join(f"- {r}" for r in huerf[:150]) + "\n"
    escribir(PROP / "seo" / "clusters.md", tx)
    return R(f"{len(gr)} grupos y {len(huerf)} páginas huérfanas", len(huerf), 1 if huerf else 0)


@motor("v26_calendario_estacional", "Calendario estacional", "social", venta=True, desc="Próximos 60 días de fechas que mueven búsquedas en este nicho, con idea de contenido y de campaña.")
def estacional():
    out = []
    for md, txt in CFG.get("eventos", []):
        m, d = map(int, md.split("-"))
        for y in (HOY.year, HOY.year + 1):
            try: f = date(y, m, d)
            except ValueError: continue
            if 0 <= (f - HOY).days <= 60: out.append((f, txt))
    out.sort()
    escribir(PROP / "social" / "estacional.md", md_cab("Fechas de los próximos 60 días") + "\n".join(f"- {f}: {t}" for f, t in out) + "\n")
    return R(f"{len(out)} fechas con oportunidad", len(out), 1 if out else 0)


@motor("v27_comparativas", "Páginas «X frente a Y»", "seo", venta=True, desc="Propone páginas de comparación y alternativas (búsquedas de compra) con esquema listo para redactar.")
def comparativas():
    comp = CFG.get("competidores", [])
    tx = md_cab("Páginas de comparación") + "".join(
        f"## {CFG['marca']} frente a {c['nombre']}\n- Esquema: para quién es cada uno · qué incluye · precio público (citar la fuente y la fecha) · cuándo elegir cada uno.\n- Palabra clave: «{c['nombre'].lower()} alternativas» / «{c['nombre'].lower()} alternatives»\n- Regla: solo datos públicos verificables; sin atacar a la marca.\n\n" for c in comp)
    escribir(PROP / "seo" / "comparativas.md", tx)
    return R(f"{len(comp)} comparativas propuestas", len(comp), len(comp))


@motor("v28_preguntas_gente", "Preguntas de la gente", "seo", venta=True, desc="Genera las preguntas típicas (precio, mejor opción, errores, paso a paso) por palabra clave y marca cuáles ya responde alguna página.")
def preguntas():
    ps = indexables(); filas = []
    for k, idi in _kws()[:40]:
        plant = [("{k}: ¿cuánto cuesta?", "cuest|precio|€"), ("{k}: ¿cuál es la mejor opción?", "mejor"), ("{k}: errores comunes", "error"), ("{k}: guía paso a paso", "paso")] if idi == "es" else \
                [("{k}: how much does it cost?", "cost|price|\\$"), ("{k}: what is the best option?", "best"), ("{k}: common mistakes", "mistake"), ("{k}: step-by-step guide", "step")]
        for t, pat in plant:
            resp = any(_cubre(p, k) >= 0.7 and re.search(pat, p.texto.lower()) for p in ps)
            filas.append((t.format(k=k), resp))
    sin = [q for q, r in filas if not r]
    escribir(PROP / "seo" / "preguntas.md", md_cab("Búsquedas de compra y comparación sin respuesta en la web") + "\n".join(f"- {q}" for q in sin[:200]) + "\n")
    return R(f"{len(sin)} búsquedas sin página de {len(filas)}", len(sin), 1 if sin else 0)


@motor("v29_b2b_alianzas", "Ventas a empresas e instituciones", "alianzas", venta=True, desc="Borradores de mensaje a empresas/instituciones que podrían usar o recomendar la web (solo borradores).")
def b2b():
    seg = CFG.get("b2b", [])
    tx = md_cab("Contacto con empresas e instituciones", "Nunca se envía solo.") + "".join(f"## {s['tipo']}\n- Búsqueda de candidatos: {s['busqueda']}\n- Propuesta: {s['propuesta']}\n- Mensaje: «Hola, soy de {CFG['marca']}. {s['propuesta']} Escríbenos a {CFG['correo_marca']}.»\n\n" for s in seg)
    escribir(PROP / "alianzas" / "b2b.md", tx)
    return R(f"{len(seg)} segmentos B2B", len(seg), len(seg))


@motor("v30_referidos", "Programa de recomendación", "email", venta=True, desc="Diseño del programa «trae a un amigo» con texto del correo y reglas, sin tocar pagos.")
def referidos():
    escribir(PROP / "email" / "referidos.md", md_cab("Programa de recomendación", "Cualquier recompensa económica necesita permiso del dueño.") + f"- Mecánica: enlace personal con ?ref=; el amigo prueba gratis, quien recomienda recibe un beneficio en contenido (no dinero) al activarse.\n- Correo: «Si {CFG['marca']} te sirve, compártelo: {dominio()}/?ref=TU_CODIGO».\n- Medir: altas con ref / altas totales.\n")
    return R("programa de recomendación propuesto", 1, 1)


@motor("v31_metricas_ventas", "Métricas de ventas y altas", "cro", venta=True, desc="Lee los datos de suscriptores y analítica del propio repo y calcula la tendencia de altas.")
def metricas():
    datos = {}
    for f in ("suscriptores.json", "analitica.json", "analitica_resumen.json", "viralidad.json"):
        for base in (RAIZ / "data", RAIZ / "data" / "kit"):
            j = leer(base / f)
            if j is not None: datos[f] = j; break
    cifras = {}
    def busca(o, pre=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, (int, float)) and any(w in k.lower() for w in ("suscri", "premium", "altas", "visitas", "gratis", "total")): cifras[pre + k] = v
                elif isinstance(v, (dict, list)) and len(pre) < 24: busca(v, pre + k + ".")
        elif isinstance(o, list) and o and isinstance(o[-1], dict): busca(o[-1], pre + "ultimo.")
    busca(datos)
    ant = leer(DATOS / "metricas_ventas.json", {}).get("cifras", {})
    cambios = {k: v - ant[k] for k, v in cifras.items() if k in ant and isinstance(ant[k], (int, float)) and v != ant[k]}
    guardar_json(DATOS / "metricas_ventas.json", dict(cifras=cifras, cambios=cambios, fuentes=sorted(datos)))
    return R(f"{len(cifras)} cifras de ventas/altas leídas; {len(cambios)} cambiaron", len(cambios), 0, dict(cifras=dict(list(cifras.items())[:12]), cambios=cambios))


@motor("v32_og_social", "Vista previa al compartir", "seo", venta=True, fase=0, desc="Añade en vivo og:title, og:description y og:url a las páginas que no los tienen, para que se vean bien al compartirlas.")
def og_social():
    n = 0; sin_img = 0
    for p in indexables():
        if not p.titulo: continue
        add = ""
        if "og:title" not in p.html: add += f'<meta property="og:title" content="{_esc(p.titulo[:90])}">\n'
        if p.desc and "og:description" not in p.html: add += f'<meta property="og:description" content="{_esc(p.desc[:200])}">\n'
        if "og:url" not in p.html: add += f'<meta property="og:url" content="{p.url}">\n'
        if "og:image" not in p.html: sin_img += 1
        if add and "</head>" in p.html and cambiar(p.ruta, p.html.replace("</head>", add + "</head>", 1), "etiquetas og", "v32"): n += 1
    return R(f"{n} páginas con vista previa completada; {sin_img} sin imagen og", n, n, dict(sin_imagen=sin_img))


@motor("v33_imagenes_discover", "Imágenes grandes para Discover", "seo", venta=True, desc="Comprueba que la imagen og de cada página sea de al menos 1200 px (requisito de Google Discover y buenas vistas previas).")
def discover():
    peq = []; sin = 0
    for p in indexables():
        og = p.og.get("og:image")
        if not og: sin += 1; continue
        r = resolver(p, og.replace(f"https://{dominio()}", "") if og.startswith("http") else og)
        if r and (RAIZ / r).exists():
            d = img_dims(RAIZ / r)
            if d and d[0] < 1200: peq.append((p.ruta, d))
    escribir(PROP / "seo" / "imagenes_discover.md", md_cab("Imágenes og pequeñas") + "\n".join(f"- {r}: {d[0]}x{d[1]}" for r, d in peq[:200]) + "\n")
    return R(f"{len(peq)} imágenes og menores de 1200 px; {sin} páginas sin og:image", len(peq) + sin, 1 if peq else 0)


@motor("v34_schema_oportunidades", "Oportunidades de datos estructurados", "seo", venta=True, desc="Detecta qué tipo de dato estructurado encaja en cada página (Article, HowTo, Recipe, Course, Breadcrumb) y falta.")
def schema_op():
    fal = defaultdict(list)
    for p in indexables():
        t = " ".join(p.ld)
        if p.palabras > 400 and "Article" not in t and "BlogPosting" not in t and "NewsArticle" not in t: fal["Article"].append(p.ruta)
        if any(re.match(r"(paso|step|\d+[\.\)])", h.lower()) for h in p.h2) and "HowTo" not in t: fal["HowTo"].append(p.ruta)
        if "receta" in p.ruta or "recipe" in p.ruta:
            if "Recipe" not in t: fal["Recipe"].append(p.ruta)
        if "/" in p.ruta and "BreadcrumbList" not in t: fal["BreadcrumbList"].append(p.ruta)
    escribir(PROP / "seo" / "schema_oportunidades.md", md_cab("Datos estructurados que faltan") + "".join(f"## {k} ({len(v)})\n" + "\n".join(f"- {r}" for r in v[:40]) + "\n\n" for k, v in fal.items()))
    return R(f"{sum(len(v) for v in fal.values())} oportunidades de datos estructurados", sum(len(v) for v in fal.values()), 1 if fal else 0, {k: len(v) for k, v in fal.items()})


@motor("v35_fragmento_destacado", "Respuestas para el fragmento destacado", "seo", venta=True, desc="Revisa que tras cada pregunta (h2/h3) haya una respuesta directa de 40-60 palabras, el formato que Google destaca.")
def fragmento():
    flt = []
    for p in indexables():
        for k, t in p.heads:
            if k in ("h2", "h3") and (t.endswith("?") or t.lower().startswith(("cómo", "qué", "cuánto", "how", "what", "why"))):
                m = re.search(re.escape(t[:60]) + r".{0,40}?</h[23]>\s*(?:<[^>]+>\s*)*<p[^>]*>(.*?)</p>", p.html, flags=re.S)
                if m:
                    n = len(re.sub(r"<[^>]+>", " ", m.group(1)).split())
                    if n < 25 or n > 90: flt.append((p.ruta, t[:60], n))
                else: flt.append((p.ruta, t[:60], 0))
    escribir(PROP / "seo" / "fragmentos.md", md_cab("Preguntas sin respuesta directa") + "| Página | Pregunta | Palabras |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in flt[:200]))
    return R(f"{len(flt)} preguntas sin respuesta de 25-90 palabras", len(flt), 1 if flt else 0)


@motor("v36_intencion_cobertura", "Cobertura de intención de búsqueda", "seo", venta=True, desc="Clasifica las páginas en aprender, comparar y comprar y propone las etapas que faltan.")
def intencion():
    c = Counter()
    for p in indexables():
        t = (p.titulo + " " + p.ruta).lower()
        if any(w in t for w in ("precio", "premium", "plan", "comprar", "price", "pricing", "buy", "start")): c["comprar"] += 1
        elif any(w in t for w in ("vs", "mejor", "best", "comparativ", "alternativ", "compar")): c["comparar"] += 1
        else: c["aprender"] += 1
    falt = [k for k in ("aprender", "comparar", "comprar") if c[k] < 3]
    escribir(PROP / "seo" / "intencion.md", md_cab("Cobertura por intención") + "\n".join(f"- {k}: {c[k]} páginas" for k in ("aprender", "comparar", "comprar")) + ("\n\nEtapas con poco contenido: " + ", ".join(falt) if falt else "") + "\n")
    if falt: accion(3, f"Faltan páginas de intención «{', '.join(falt)}» (ver propuestas/seo/intencion.md).", venta=True, motor_id="v36")
    return R(f"aprender {c['aprender']} · comparar {c['comparar']} · comprar {c['comprar']}", len(falt), 1 if falt else 0, dict(c))
