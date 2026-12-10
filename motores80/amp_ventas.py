# -*- coding: utf-8 -*-
"""Ola 150 · motores que mueven ventas: conversión del tráfico existente, venta cruzada dentro de la misma marca,
retención, preparación de canales y feeds. Los cambios en vivo son solo atributos o metadatos seguros; precios, pagos,
descuentos, correos a clientes y publicaciones públicas siempre son propuesta."""
import json, re
from datetime import timedelta
from xml.etree import ElementTree as ET
from amp_util import *
from nucleo import *
import ventas_seo

GEN_TXT_ES = ("haz clic aquí", "click aquí", "pulsa aquí", "aquí", "enviar", "más información", "saber más", "ver más", "continuar", "siguiente", "ok", "ir")
GEN_TXT_EN = ("click here", "here", "submit", "more info", "read more", "learn more", "continue", "next", "go", "ok", "see more")


@motor("n01_cta_texto_generico", "Texto de botones de conversión", "cro", venta=True, desc="Detecta botones y enlaces de conversión con texto genérico («aquí», «enviar») y propone textos que expresan la acción y el beneficio.")
def cta_texto():
    L = []
    for p in a_mano():
        for h, t in enlaces_conversion(p):
            tl = t.lower().strip(" .:→>»")
            if tl in GEN_TXT_ES + GEN_TXT_EN or (0 < len(tl) <= 3):
                L.append((p.ruta, t or "(vacío)", ofe(p.es)))
                break
    md("cro/cta_textos.md", "Texto de los botones de conversión", "Textos de acción con beneficio real; sin urgencia falsa ni promesas.", ("| Página | Texto actual | Propuesta |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in L[:150])) if L else "Todos los botones expresan una acción clara.\n")
    return R(f"{len(L)} páginas con botón de conversión genérico", len(L), 1 if L else 0)


@motor("n02_cta_mitad_pagina", "Botón a mitad de página", "cro", venta=True, desc="En páginas largas con un solo enlace de conversión, propone un bloque de llamada a la acción tras la mitad del contenido, ya redactado.")
def cta_mitad():
    L = []
    for p in contenido(900):
        n = len(enlaces_conversion(p))
        if n >= 2: continue
        h2 = re.findall(r"</h2>", p.html)
        if len(h2) < 3: continue
        L.append((p, n))
    cuerpo = ""
    for p, n in L[:12]:
        txt = ofe(p.es); url = CFG.get("cta_url", "/")
        cuerpo += f"## {p.ruta} ({p.palabras} palabras, {n} enlaces de conversión)\nColocar tras el h2 nº {max(2, len(p.h2)//2)}:\n```html\n<aside class=\"cta-mitad\"><p>{esc(txt)}</p><p><a href=\"{esc(url)}\">{esc(txt)}</a></p></aside>\n```\n\n"
    md("cro/cta_mitad.md", "Botón a mitad de página", "Solo propuesta.", f"{len(L)} páginas largas con 0-1 enlaces de conversión.\n\n" + cuerpo)
    if L: accion(3, f"{len(L)} páginas largas sin botón a mitad de página (propuestas/cro/cta_mitad.md).", venta=True, motor_id="n02")
    return R(f"{len(L)} páginas largas con poca llamada a la acción", len(L), 1 if L else 0)


@motor("n03_exit_intent_oferta", "Oferta de salida (propuesta)", "cro", venta=True, frec="semanal", desc="Prepara un aviso de salida (exit-intent) con un recurso gratuito, accesible y que se muestra una sola vez; solo propuesta, sin descuentos ni cupones.")
def exit_intent():
    ps = top_manual(8); es = (ps[0].es if ps else True)
    js = f"""// PROPUESTA exit-intent de {CFG['marca']}: una vez por sesión, solo escritorio, cierra con Esc, sin cupones.
(function(){{
  if (sessionStorage.getItem('exitShown') || matchMedia('(pointer:coarse)').matches) return;
  document.addEventListener('mouseout', function(e){{
    if (e.relatedTarget || e.clientY > 10) return;
    sessionStorage.setItem('exitShown','1');
    var d=document.createElement('div'); d.setAttribute('role','dialog'); d.setAttribute('aria-modal','true'); d.setAttribute('aria-label',{json.dumps(ofe(es))});
    d.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center;z-index:9999';
    d.innerHTML='<div style="background:#fff;color:#111;padding:24px;border-radius:12px;width:min(92vw,420px)"><p><strong>{esc(ofe(es))}</strong></p><p><a href="{esc(CFG.get('cta_url','/'))}">{esc(ofe(es))}</a></p><button type="button" id="exitX">{'Cerrar' if es else 'Close'}</button></div>';
    document.body.appendChild(d); document.getElementById('exitX').onclick=function(){{d.remove()}};
    document.addEventListener('keydown', function(k){{ if(k.key==='Escape') d.remove() }});
  }});
}})();
"""
    escribir(PROP / "cro" / "exit-intent.js", js)
    md("cro/exit_intent.md", "Oferta de salida", "Solo propuesta: instalar con permiso del dueño y respetando el consentimiento de cookies.",
       f"Oferta: **{ofe(es)}** (recurso gratuito real, sin cupones ni descuentos).\nCódigo listo: `propuestas/cro/exit-intent.js`.\nPáginas objetivo (mayor tráfico potencial):\n" + "".join(f"- {p.ruta}\n" for p in ps) + "\nMedir: clics en el aviso frente a visitas, con la analítica propia con consentimiento. Retirar si baja la conversión.\n")
    return R(f"aviso de salida listo para {len(ps)} páginas", len(ps), 1)


@motor("n04_friccion_pagina_pago", "Fricción de las páginas de conversión", "cro", venta=True, desc="Puntúa de 0 a 100 cada página de planes o alta: campos obligatorios, salidas competidoras, precio y condiciones visibles, botón en el primer pantallazo.")
def friccion():
    L = []
    for p in conv_paginas():
        if p.palabras < 40: continue
        punt = 100; porq = []
        forms = re.findall(r"<form.*?</form>", p.html, flags=re.S); req = sum(len(re.findall(r"\brequired\b", f)) for f in forms)
        if req > 3: punt -= 15; porq.append(f"{req} campos obligatorios")
        sal = [h for h, _ in p.links if h.startswith("http") and dominio() not in h and "stripe" not in h and "t.me" not in h]
        if len(sal) > 6: punt -= 15; porq.append(f"{len(sal)} enlaces que sacan al visitante")
        ctas = enlaces_conversion(p)
        if not ctas: punt -= 25; porq.append("sin botón de conversión")
        elif len(ctas) > 8: punt -= 10; porq.append("demasiados botones compiten")
        if not re.search(r"[€$]\s?\d|\d\s?[€$]|eur|usd", p.texto, flags=re.I) and "premium" in p.ruta: punt -= 10; porq.append("sin precio visible")
        if not any(k in p.texto.lower() for k in ("cancel", "gratis", "free", "garant", "waitlist", "lista de espera")): punt -= 15; porq.append("sin condiciones (cancelación/gratis)")
        if len(p.html) > 250_000: punt -= 10; porq.append("página pesada")
        L.append((punt, p.ruta, porq))
    L.sort()
    guardar_json(DATOS / "friccion.json", dict(paginas=[dict(nota=a, ruta=b, motivos=c) for a, b, c in L]))
    md("cro/friccion.md", "Fricción de las páginas de conversión", "Cuanto más baja la nota, más visitantes se pierden.", "".join(f"- {a}/100 · {b}: {'; '.join(c) or 'sin problemas'}\n" for a, b, c in L) or "Sin páginas de conversión detectadas.\n")
    bajas = [x for x in L if x[0] < 80]
    if bajas: accion(2, f"Página de conversión con fricción: {bajas[0][1]} ({bajas[0][0]}/100): {'; '.join(bajas[0][2][:2])}.", venta=True, motor_id="n04")
    return R(f"{len(L)} páginas de conversión puntuadas; {len(bajas)} por debajo de 80", len(bajas), 1 if bajas else 0)


@motor("n05_bloque_siguiente_paso", "Bloque «siguiente paso»", "cro", venta=True, desc="Genera para cada guía un bloque de venta cruzada dentro de la misma marca: la guía relacionada más cercana y el paso gratuito; fragmentos HTML listos.")
def siguiente_paso():
    ps = contenido(400); g = enlaces_internos(); sal = {}; n = 0
    for p in ps:
        if "siguiente-paso" in p.html or "next-step" in p.html: continue
        rel = None; mejor = 0; tk = set(tokens(" ".join(p.h1) + " " + " ".join(p.h2[:4]), 4))
        for q in ps:
            if q.ruta == p.ruta or q.es != p.es or q.ruta in g.get(p.ruta, ()): continue
            s = len(tk & set(tokens(" ".join(q.h1) + " " + " ".join(q.h2[:4]), 4)))
            if s > mejor: mejor, rel = s, q
        if not rel or mejor < 2: continue
        es = p.es; cta = CFG.get("cta_url", "/")
        sal[p.ruta] = f'<aside class="siguiente-paso" aria-label="{"Siguiente paso" if es else "Next step"}"><p><strong>{"Siguiente paso" if es else "Next step"}:</strong> <a href="/{esc(rel.ruta)}">{esc(rel.h1[0][:80])}</a> · <a href="{esc(cta)}">{esc(ofe(es))}</a></p></aside>'
        n += 1
        if n >= 300: break
    guardar_json(DATOS / "siguiente_paso.json", sal)
    md("cro/siguiente_paso.md", "Bloque «siguiente paso»", "Solo enlaces internos de esta marca. Los fragmentos completos están en data/motores80/siguiente_paso.json.", f"{len(sal)} páginas sin bloque de siguiente paso. Ejemplos:\n\n" + "".join(f"### {r}\n```html\n{h}\n```\n" for r, h in list(sal.items())[:8]))
    return R(f"{len(sal)} guías con bloque de siguiente paso listo", len(sal), 1 if sal else 0)


@motor("n06_pagina_gracias", "Página de gracias", "cro", venta=True, frec="semanal", desc="Comprueba que exista una página de confirmación tras el alta y, si falta, deja un borrador con los siguientes pasos y compartir.")
def gracias():
    ex = [f for f in todos_los_archivos() if re.search(r"gracias|thank|confirm|welcome|bienvenid", f.lower()) and f.endswith(".html")]
    if ex: return R(f"existe página de confirmación: {ex[0]}", 0, 0)
    es = CFG.get("idiomas", ["es"])[0] == "es"
    ps = top_manual(3, "es" if es else "en")
    li = "".join(f'<li><a href="/{p.ruta}">{esc(p.h1[0][:80])}</a></li>' for p in ps)
    h = (f'<!doctype html><html lang="{"es" if es else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{"Gracias" if es else "Thank you"} | {esc(CFG["marca"])}</title><meta name="robots" content="noindex"></head>'
         f'<body><main style="width:100%;max-width:none;padding:24px"><h1>{"¡Gracias! Ya estás dentro" if es else "Thank you! You are in"}</h1><p>{"Revisa tu correo (y la carpeta de spam). Mientras tanto, empieza por aquí:" if es else "Check your inbox (and spam). Meanwhile, start here:"}</p><ul>{li}</ul>'
         f'<p>{esc(descargo(es))}</p><p><a href="mailto:{esc(CFG["correo_marca"])}">{esc(CFG["correo_marca"])}</a></p></main></body></html>\n')
    escribir(PROP / "landings" / "gracias.html", h)
    accion(4, "Falta una página de gracias tras el alta (borrador en propuestas/landings/gracias.html).", venta=True, motor_id="n06")
    return R("sin página de gracias: borrador creado", 1, 1)


@motor("n07_pagina_404_util", "Página 404 que recupera visitas", "cro", venta=True, frec="semanal", desc="Comprueba que exista una 404 con enlaces útiles y, si no, deja un borrador con las mejores páginas y el botón de conversión.")
def p404():
    p = next((x for x in paginas() if x.ruta == "404.html"), None)
    if p and len(p.links) >= 6 and enlaces_conversion(p): return R("404 útil: enlaces suficientes y llamada a la acción", 0, 0)
    es = CFG.get("idiomas", ["es"])[0] == "es"; ps = top_manual(6, "es" if es else "en")
    li = "".join(f'<li><a href="/{x.ruta}">{esc(x.h1[0][:80])}</a></li>' for x in ps)
    h = (f'<!doctype html><html lang="{"es" if es else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{"Página no encontrada" if es else "Page not found"} | {esc(CFG["marca"])}</title><meta name="robots" content="noindex"></head>'
         f'<body><main style="width:100%;max-width:none;padding:24px"><h1>{"No encontramos esa página" if es else "We could not find that page"}</h1><p>{"Prueba con estas:" if es else "Try these:"}</p><ul>{li}</ul><p><a href="{esc(CFG.get("cta_url","/"))}">{esc(ofe(es))}</a> · <a href="/">{"Inicio" if es else "Home"}</a></p></main></body></html>\n')
    escribir(PROP / "landings" / "404.html", h)
    return R("404 ausente o pobre: borrador creado", 1, 1)


@motor("n08_captura_email_cobertura", "Captura de correo en las guías", "email", venta=True, desc="Lista las guías con contenido sin ningún formulario ni enlace de suscripción, agrupadas por carpeta, y dónde colocar el bloque de alta.")
def captura_email():
    pat = [w.lower() for w in CFG.get("suscripcion_patrones", ["suscrib", "subscribe", "newsletter", "boletín", "boletin", "lista de espera", "waitlist", 'type="email"', "brevo", "telegram", "premium"])]
    sin = [p.ruta for p in contenido(400) if not any(w in p.html.lower() for w in pat)]
    md("email/captura_cobertura.md", "Guías sin captura de correo", "Colocar el bloque de alta tras el segundo h2 y al final.", f"{len(sin)} guías con contenido sin forma de suscribirse.\n\n" + agrupar(sin))
    if sin: accion(3, f"{len(sin)} guías no ofrecen suscribirse (propuestas/email/captura_cobertura.md).", venta=True, motor_id="n08")
    return R(f"{len(sin)} guías sin captura de correo", len(sin), 1 if sin else 0)


@motor("n09_encuesta_baja", "Encuesta de baja y recuperación", "email", venta=True, frec="semanal", desc="Borrador de la encuesta de 3 preguntas al darse de baja y un correo de recuperación a los 14 días con novedades reales de la web.")
def encuesta_baja():
    nov = sorted(((fecha_paginas().get(p.ruta), p) for p in contenido(300) if fecha_paginas().get(p.ruta)), key=lambda x: x[0], reverse=True)[:3]
    es = CFG.get("idiomas", ["es"])[0] == "es"
    L = ("## Encuesta de baja (1 minuto)\n1. ¿Qué es lo principal que te hizo irte?  (precio · no lo uso · falta algo · otra)\n2. ¿Qué te habría hecho quedarte?\n3. ¿Podemos escribirte si lo mejoramos? (sí/no)\n\n" if es else
         "## Cancellation survey (1 minute)\n1. What was the main reason you left? (price · not using it · missing something · other)\n2. What would have made you stay?\n3. May we write if we improve it? (yes/no)\n\n")
    L += "## Correo a los 14 días (solo a quien dijo «sí» a la pregunta 3)\nAsunto: " + ("Lo nuevo desde que te fuiste" if es else "What is new since you left") + "\n" + "".join(f"- {p.h1[0][:80]}: {utm2(p.url, 'email', 'recuperacion')}\n" for _, p in nov)
    L += f"\nSin presión ni urgencia falsa; baja en un clic. Contacto: {CFG['correo_marca']}.\n" + (descargo(es) + "\n" if descargo(es) else "")
    md("email/encuesta_baja.md", "Encuesta de baja y recuperación", "Solo borrador para Brevo; no se envía.", L)
    return R(f"borrador listo con {len(nov)} novedades reales", len(nov), 1)


@motor("n11_bio_link_pagina", "Página «enlace en la bio»", "social", venta=True, frec="semanal", desc="Borrador de página de enlaces para la bio de Instagram y TikTok, con las mejores páginas y la conversión, con UTM por red y el logo de la marca.")
def bio_link():
    neg = leer(RAIZ / "yarvis" / "negocio.json", {}); logo = (neg.get("marca") or {}).get("logo", ""); col = (neg.get("marca") or {}).get("colores", ["#111", "#fff"])
    es = CFG.get("idiomas", ["es"])[0] == "es"; ps = top_manual(5, "es" if es else "en")
    def li(red): return "".join(f'<li><a href="{esc(utm2(p.url, red, "bio"))}">{esc(p.h1[0][:70])}</a></li>' for p in ps)
    h = (f'<!doctype html><html lang="{"es" if es else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(CFG["marca"])}</title><meta name="robots" content="noindex"></head>'
         f'<body style="background:{col[0] if col else "#111"};color:#fff;font-family:system-ui"><main style="width:100%;max-width:none;padding:24px;text-align:center">'
         + (f'<img src="{esc(logo)}" alt="{esc(CFG["marca"])}" width="96" height="96">' if logo else "") + f'<h1>{esc(CFG["marca"])}</h1><p><a href="{esc(utm2(url_de("index.html") if not CFG.get("cta_url") else "https://" + dominio() + CFG["cta_url"], "bio", "cta"))}"><strong>{esc(ofe(es))}</strong></a></p><ul style="list-style:none;padding:0">{li("instagram")}</ul>'
         f'<p style="font-size:.85em">{esc(descargo(es))}</p></main></body></html>\n')
    escribir(PROP / "social" / "bio.html", h)
    return R(f"página de bio lista con {len(ps)} enlaces", len(ps), 1)


@motor("n12_pinterest_imagenes_verticales", "Imágenes verticales para Pinterest", "social", venta=True, desc="Mide la proporción de las imágenes de las mejores páginas y lista las que no tienen versión vertical 2:3 (formato que más rinde en Pinterest).")
def pin_vertical():
    L = []; ok = 0
    for p in top_manual(30):
        im = p.og.get("og:image")
        loc = None
        if im: loc = ruta_local(p, im.replace(f"https://{dominio()}", ""))
        dims = img_dims(RAIZ / loc) if loc else None
        if dims and dims[1] / dims[0] >= 1.4: ok += 1
        else: L.append((p.ruta, f"{dims[0]}x{dims[1]}" if dims else "sin imagen propia"))
    md("social/pines_verticales.md", "Imágenes verticales para Pinterest", "Crear con foto real y el logo; nada de renders planos ni recortes feos.", f"{ok} páginas ya tienen imagen vertical.\n\nSin versión vertical:\n" + "".join(f"- {r} ({d})\n" for r, d in L))
    return R(f"{len(L)} de {len(L)+ok} páginas sin imagen vertical", len(L), 1 if L else 0)


@motor("n13_calendario_editorial_30d", "Calendario editorial de 30 días", "social", venta=True, desc="Une las propuestas sociales en un calendario de 30 días con una pieza y una red por día, rotando páginas y respetando las fechas del nicho.")
def calendario30():
    plan = ["Instagram carrusel", "TikTok/Reels guion", "Pinterest pin vertical", "YouTube Short o X hilo", "Correo boletín", "Instagram historia", "Descanso / responder comentarios"]
    ps = top_manual(30); ev = {}
    for md_, t in CFG.get("eventos", []):
        for i in range(30):
            d = HOY + timedelta(days=i)
            if d.strftime("%m-%d") == md_: ev[d] = t
    filas = []
    for i in range(30):
        d = HOY + timedelta(days=i); tipo = plan[d.weekday()]
        if tipo.startswith("Descanso"): filas.append((d, tipo, "", ev.get(d, ""))); continue
        p = ps[(i * 7 // 6) % len(ps)] if ps else None
        filas.append((d, tipo, p.h1[0][:60] if p else "", ev.get(d, "")))
    csv = "fecha,pieza,pagina,fecha_nicho\n" + "".join(f"{d},{t},\"{p}\",\"{e}\"\n" for d, t, p, e in filas)
    escribir(PROP / "social" / "calendario_30d.csv", csv)
    md("social/calendario_30d.md", "Calendario editorial de 30 días", "Todo pasa por la revisión y el aviso «🚫 No publicar»; foto real con logo.", "| Fecha | Pieza | Página | Fecha del nicho |\n|---|---|---|---|\n" + "".join(f"| {d} | {t} | {p} | {e} |\n" for d, t, p, e in filas))
    return R(f"{sum(1 for f in filas if f[2])} piezas planificadas en 30 días", len(filas), 1)


@motor("n14_feed_contenido", "Feed de contenido para sindicar", "seo", venta=True, desc="Valida el feed RSS si existe (XML correcto, enlaces, fechas, imágenes) y, si no, deja un feed listo para agregadores y Pinterest.")
def feed():
    cand = [f for f in ("feed.xml", "rss.xml", "social/feed.xml", "atom.xml") if (RAIZ / f).exists()]
    if cand:
        try:
            r = ET.fromstring((RAIZ / cand[0]).read_text(encoding="utf-8")); items = r.findall(".//item")
            mal = [i for i in items if i.findtext("link") in (None, "") or i.findtext("title") in (None, "")]
            fechas = [i.findtext("pubDate") for i in items if i.findtext("pubDate")]
            return R(f"feed {cand[0]} válido: {len(items)} entradas, {len(mal)} incompletas, {len(fechas)} con fecha", len(mal), 1 if mal else 0, estado="aviso" if mal else "ok")
        except Exception as e:
            return R(f"feed {cand[0]} con XML no válido: {str(e)[:80]}", 1, 1, estado="aviso")
    f = fecha_paginas(); ps = sorted(((f.get(p.ruta), p) for p in contenido(300) if f.get(p.ruta)), key=lambda x: x[0], reverse=True)[:20]
    it = "".join(f"<item><title>{esc(p.h1[0])}</title><link>{esc(p.url)}</link><guid>{esc(p.url)}</guid><pubDate>{d.strftime('%a, %d %b %Y 00:00:00 +0000')}</pubDate><description>{esc((p.desc or p.texto[:200])[:300])}</description></item>" for d, p in ps)
    escribir(PROP / "feeds" / "rss.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{esc(CFG["marca"])}</title><link>https://{dominio()}/</link><description>{esc(CFG.get("descripcion",""))}</description>{it}</channel></rss>\n')
    return R(f"sin feed: creado borrador con {len(ps)} entradas en propuestas/feeds/rss.xml", len(ps), 1)


@motor("n15_llms_txt", "Visibilidad en asistentes de IA (llms.txt)", "seo", venta=True, frec="semanal", desc="Si falta llms.txt, prepara uno con las mejores páginas y revisa que robots.txt no cierre el paso a los rastreadores de IA por error.")
def llms():
    rb = (RAIZ / "robots.txt").read_text(encoding="utf-8", errors="replace") if (RAIZ / "robots.txt").exists() else ""
    ia_bots = [b for b in ("GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended", "CCBot") if re.search(rf"User-agent:\s*{b}[\s\S]{{0,40}}Disallow:\s*/\s*$", rb, flags=re.M)]
    g = enlaces_internos(); inv = Counter(d for ds in g.values() for d in ds)
    ps = sorted(contenido(150), key=lambda p: (-inv.get(p.ruta, 0), p.ruta))[:30]
    existe_ = (RAIZ / "llms.txt").exists()
    txt = f"# {CFG['marca']}\n\n> {CFG.get('descripcion','')}\n\n## Páginas principales\n" + "".join(f"- [{p.h1[0][:80]}]({p.url}): {(p.desc or '')[:120]}\n" for p in ps)
    if descargo(True): txt += f"\n## Aviso\n{descargo(True)}\n"
    if not existe_: escribir(PROP / "seo" / "llms.txt", txt)
    return R(("llms.txt ya existe" if existe_ else "borrador de llms.txt en propuestas/seo/") + f"; rastreadores de IA bloqueados: {', '.join(ia_bots) or 'ninguno'}", len(ia_bots) + (0 if existe_ else 1), 0 if existe_ else 1)


# ------------------------------------------------------------------ CAMBIOS EN VIVO SEGUROS
@motor("n16_schema_organizacion", "Datos de organización (JSON-LD)", "seo", venta=True, fase=0, desc="Añade en vivo el JSON-LD Organization/WebSite a las portadas que no lo tienen, con nombre, URL, logo propio y correo de la marca.")
def schema_org():
    neg = leer(RAIZ / "yarvis" / "negocio.json", {}); logo = (neg.get("marca") or {}).get("logo", ""); n = 0
    for r in ("index.html", "en/index.html"):
        p = next((x for x in paginas() if x.ruta == r), None)
        if not p or any(("Organization" in x or "WebSite" in x) for x in p.ld) or "</head>" not in p.html: continue
        d = {"@context": "https://schema.org", "@type": "Organization", "name": CFG["marca"], "url": f"https://{dominio()}/", "email": CFG["correo_marca"], "description": CFG.get("descripcion", "")[:300]}
        if logo and dominio() in logo: d["logo"] = logo
        if cambiar(r, p.html.replace("</head>", '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>\n</head>", 1), "JSON-LD Organization", "n16"): n += 1
    return R(f"{n} portadas con datos de organización añadidos", n, n)


@motor("n17_twitter_cards", "Tarjetas para X/Twitter", "seo", venta=True, fase=0, desc="Añade en vivo twitter:card (imagen grande) a las páginas que ya tienen og:image y no tienen tarjeta, para que se compartan con vista previa.")
def twitter_cards():
    n = 0
    for p in a_mano():
        if n >= 40: break
        if "og:image" not in p.og or "twitter:card" in p.og or "</head>" not in p.html: continue
        if cambiar(p.ruta, p.html.replace("</head>", '<meta name="twitter:card" content="summary_large_image">\n</head>', 1), "twitter:card", "n17"): n += 1
    return R(f"{n} páginas con tarjeta de X añadida", n, n)


def _es_afiliado(h):
    if not h.startswith(("http://", "https://")) or dominio() in h: return False
    return any(x in h.lower() for x in CFG.get("afiliados_patrones", ["?tag=", "&tag=", "aff=", "affiliate", "ref=", "hotmart", "amzn.to", "shareasale", "awin", "partnerstack", "clickbank", "impact.com"]))


@motor("n18_afiliados_rel", "Enlaces de afiliado marcados", "legal", venta=True, fase=0, desc="Añade en vivo rel=\"sponsored nofollow noopener\" a los enlaces de afiliado detectados que no lo tienen (exigencia de Google y de la FTC).")
def afiliados_rel():
    n = 0; tot = 0
    for p in a_mano():
        if n >= 30 or not any(_es_afiliado(h) for h, _ in p.links): continue
        def sub(m):
            tag = m.group(0); h = re.search(r'href="([^"]+)"', tag)
            if not h or not _es_afiliado(h.group(1)) or "sponsored" in tag: return tag
            if re.search(r'\brel="', tag): return re.sub(r'\brel="([^"]*)"', lambda r: 'rel="' + " ".join(dict.fromkeys((r.group(1) + " sponsored nofollow noopener").split())) + '"', tag, count=1)
            return tag[:-1] + ' rel="sponsored nofollow noopener">'
        nuevo = re.sub(r"<a\b[^>]*>", sub, p.html); tot += 1
        if nuevo != p.html and cambiar(p.ruta, nuevo, "rel=sponsored en enlaces de afiliado", "n18"): n += 1
    return R(f"{tot} páginas con enlaces de afiliado; {n} marcadas hoy", tot, n)


@motor("n19_afiliados_aviso", "Aviso de afiliación visible", "legal", venta=True, desc="Comprueba que cada página con enlaces de afiliado diga que lo son (comisión) y, en finanzas, recuerde el riesgo; propone el texto.")
def afiliados_aviso():
    pal = ("afiliad", "affiliate", "comisión", "commission", "patrocin", "sponsored", "enlace de pago", "we may earn", "podemos recibir")
    sin = [p.ruta for p in a_mano() if any(_es_afiliado(h) for h, _ in p.links) and not any(w in p.texto.lower() for w in pal)]
    txt = {"es": "Algunos enlaces de esta página son de afiliación: si contratas a través de ellos podemos recibir una comisión sin coste extra para ti. " + descargo(True),
           "en": "Some links on this page are affiliate links: if you sign up through them we may earn a commission at no extra cost to you. " + descargo(False)}
    md("legal/aviso_afiliacion.md", "Aviso de afiliación", "Poner el aviso antes del primer enlace de afiliado.", f"{len(sin)} páginas con afiliados sin aviso.\n\n" + "".join(f"- {r}\n" for r in sin) + f"\nTexto ES: {txt['es']}\nTexto EN: {txt['en']}\n")
    return R(f"{len(sin)} páginas con afiliados sin aviso", len(sin), 1 if sin else 0, estado="aviso" if sin else "ok")


@motor("n20_coherencia_oferta", "Coherencia de la oferta", "cro", venta=True, desc="Compara en todas las páginas la duración de la prueba gratuita y los precios mencionados y los contrasta con los planes de negocio.json; las incoherencias restan confianza.")
def coherencia():
    dias = defaultdict(set); precios = defaultdict(set)
    for p in indexables():
        t = p.texto
        for m in re.finditer(r"(\d+)\s*(?:d[ií]as|days)\s*(?:de\s*)?(?:prueba|gratis|free|trial)|(?:free|gratis)\s*(?:for\s*)?(\d+)[- ]?(?:day|d[ií]as)", t, flags=re.I):
            dias[int(m.group(1) or m.group(2))].add(p.ruta)
        for m in re.finditer(r"(\d+[.,]\d{2})\s?(?:€|EUR|eur|\$|USD)\s*(?:/|al|por|a|per)\s*(?:mes|month)|(?:€|\$)\s?(\d+[.,]\d{2})\s*(?:/|al|por|a|per)\s*(?:mes|month)", t):
            if re.search(r"ahorr|save|saving|descuento|discount|off\b", t[max(0, m.start() - 40):m.start()], flags=re.I): continue
            precios[float((m.group(1) or m.group(2)).replace(",", "."))].add(p.ruta)
    oficiales = {float(x.get("precio_eur", x.get("precio"))) for x in leer(RAIZ / "yarvis" / "negocio.json", {}).get("productos", []) if isinstance(x.get("precio_eur", x.get("precio")), (int, float))}
    raros = {pr: sorted(rs)[:3] for pr, rs in precios.items() if oficiales and pr not in oficiales}
    L = f"Duraciones de prueba gratuita encontradas: {({k: len(v) for k, v in dias.items()})}\n\nPrecios mensuales mencionados: {({k: len(v) for k, v in sorted(precios.items())})}\nPrecios oficiales (negocio.json): {sorted(oficiales)}\n\n"
    L += "".join(f"- Precio {pr} no coincide con ningún plan oficial; aparece en: {', '.join(rs)}\n" for pr, rs in raros.items())
    guardar_json(DATOS / "coherencia_oferta.json", dict(dias={str(k): sorted(v)[:5] for k, v in dias.items()}, precios={str(k): sorted(v)[:5] for k, v in precios.items()}, oficiales=sorted(oficiales)))
    md("cro/coherencia_oferta.md", "Coherencia de la oferta", "Corregir a mano el texto que no coincida; los precios nunca se tocan desde aquí.", L)
    inc = (1 if len(dias) > 1 else 0) + len(raros)
    if inc: accion(2, f"Oferta incoherente entre páginas: {len(dias)} duraciones de prueba y {len(raros)} precios que no coinciden (propuestas/cro/coherencia_oferta.md).", venta=True, motor_id="n20")
    return R(f"{len(dias)} duraciones de prueba y {len(precios)} precios distintos; {inc} incoherencias", inc, 1 if inc else 0, estado="aviso" if inc else "ok")


@motor("n21_precio_claro", "Precio claro y completo", "cro", venta=True, desc="Revisa que cada página que muestra un precio indique también el periodo, la moneda y cómo cancelar; la falta de claridad frena la compra.")
def precio_claro():
    L = []
    for p in a_mano():
        for m in re.finditer(r"(?:(?:€|\$)\s?\d+[.,]?\d*|\d+[.,]?\d*\s?(?:€|\$|EUR|USD))", p.texto):
            ctx = p.texto[max(0, m.start() - 80):m.end() + 120].lower()
            f = []
            if not any(w in ctx for w in ("mes", "month", "año", "year", "/m", "único", "one-time", "pago único")): f.append("sin periodo")
            if not any(w in ctx for w in ("cancel", "sin permanencia", "no commitment", "gratis", "free")) and not any(w in p.texto.lower() for w in ("cancel", "sin permanencia")): f.append("sin condiciones de cancelación en la página")
            if f: L.append((p.ruta, m.group(0), f)); break
    md("cro/precio_claro.md", "Precios sin periodo o condiciones", "Solo texto; los precios no se modifican.", "".join(f"- {r}: «{pr}» → {', '.join(f)}\n" for r, pr, f in L[:100]) or "Todos los precios llevan periodo y condiciones.\n")
    return R(f"{len(L)} páginas con precio poco claro", len(L), 1 if L else 0)


BRIT = ("colour", "flavour", "programme", "optimis", "centre", "favourite", "behaviour", "analyse", "fibre", "metre", "litre", "organis", "recognis", "whilst", "realise", "licence", "grey", "tonne")


@motor("n22_localizacion_ee_uu", "Localización para EE. UU.", "contenido", venta=True, desc="En las páginas en inglés busca ortografía británica, precios en euros y unidades sin su equivalente (kg sin lb) para el mercado de EE. UU.")
def localizacion():
    L = []
    for p in a_mano():
        if p.es or not (p.lang or "").lower().startswith("en"): continue
        t = p.texto.lower(); f = []
        br = sorted({w for w in BRIT if w in t})
        if br: f.append("ortografía británica: " + ", ".join(br[:4]))
        if "€" in p.texto: f.append("precio en euros")
        if CFG.get("unidades_dual") and re.search(r"\d\s?kg\b", t) and not re.search(r"\blbs?\b|pounds", t): f.append("kg sin lb")
        if f: L.append((p.ruta, f))
    md("contenido/localizacion_eeuu.md", "Localización para EE. UU.", "Cambiar el texto a mano; los precios solo se proponen.", "".join(f"- {r}: {'; '.join(f)}\n" for r, f in L[:150]) or "Sin problemas de localización.\n")
    return R(f"{len(L)} páginas en inglés por localizar", len(L), 1 if L else 0)


@motor("n23_conversion_en_vivo", "Páginas de conversión en vivo", "fiabilidad", venta=True, fuente="web pública", desc="Comprueba en el dominio real que las páginas de conversión respondan 200, su tiempo, que enseñen el mismo título que el repositorio y que mantengan su botón.")
def conversion_vivo():
    ps = conv_paginas()[:5]
    if not ps: return R("sin páginas de conversión locales que comprobar", 0, 0)
    mal = []; caidas = []; det = []
    for p in ps:
        c, b, ms = http(p.url, 12)
        t = re.search(r"<title[^>]*>(.*?)</title>", b.decode("utf-8", "replace"), flags=re.S)
        igual = bool(t) and re.sub(r"\s+", " ", t.group(1)).strip() == p.titulo
        det.append(f"{p.ruta}: {c} · {ms} ms · título {'igual' if igual else 'distinto'}")
        if c != 200: mal.append(p.ruta)
        if c in (404, 410) or c >= 500: caidas.append(p.ruta)
    if caidas: telegram(f"Página de conversión que no responde: {', '.join(caidas)}", clave="n23-" + ",".join(caidas))   # solo 404/410/5xx; un fallo de red (código 0) no avisa
    md("fiabilidad/conversion_vivo.md", "Páginas de conversión en vivo", "Solo lectura.", "\n".join(f"- {d}" for d in det) + "\n")
    if mal: accion(1, f"Página de conversión caída: {', '.join(mal)}.", venta=True, motor_id="n23")
    return R(f"{len(ps)} páginas probadas, {len(mal)} sin respuesta 200", len(mal), 1 if mal else 0, estado="aviso" if mal else "ok")


@motor("n48_schema_oferta", "Datos estructurados de la oferta", "seo", venta=True, frec="semanal", desc="Prepara el JSON-LD de oferta (nombre, precio, moneda, enlace) a partir de los planes de pago publicados en negocio.json; solo propuesta y sin tocar precios.")
def schema_oferta():
    neg = leer(RAIZ / "yarvis" / "negocio.json", {}); pl = [x for x in neg.get("productos", []) if (x.get("precio_eur") or x.get("precio")) and (x.get("enlace") or x.get("enlace_pago"))]
    if not pl: return R("sin plan de pago abierto con enlace: no aplica todavía", 0, 0)
    d = {"@context": "https://schema.org", "@type": "Service", "name": CFG["marca"], "provider": {"@type": "Organization", "name": CFG["marca"], "url": f"https://{dominio()}/"},
         "offers": [{"@type": "Offer", "name": x.get("nombre"), "price": str(x.get("precio_eur", x.get("precio"))), "priceCurrency": x.get("moneda", "EUR"), "url": f"https://{dominio()}{CFG.get('cta_url','/')}"} for x in pl]}
    md("seo/schema_oferta.md", "Datos estructurados de la oferta", "Pegar en la página de planes solo cuando el dueño confirme los precios.", "```json\n" + json.dumps(d, ensure_ascii=False, indent=1) + "\n```\n")
    return R(f"JSON-LD de oferta preparado para {len(pl)} planes", len(pl), 1)
