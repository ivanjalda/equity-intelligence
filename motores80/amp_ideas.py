# -*- coding: utf-8 -*-
"""Ola 150 · motores que salen del banco de ideas del propio equipo (motores80/ideas.json, capa de evolución).
Cada motor usa solo páginas y datos de este repositorio; lo que cambia la web en vivo es mínimo y seguro, el resto son propuestas."""
import json, re, ssl, urllib.request
from datetime import datetime
from amp_util import *
from nucleo import *
import ventas_seo

GENERICAS = ("aquí", "aqui", "click here", "here", "más", "mas", "leer más", "leer mas", "read more", "ver más", "ver mas", "more", "link", "enlace", "pulsa aquí", "haz clic aquí", "this", "esto", "ver", "learn more", "click")


# ------------------------------------------------------------------ SEO
@motor("i01_enlaces_ancla_variados", "Enlaces con texto ancla variado", "seo", desc="Detecta anclas genéricas («haz clic aquí») en enlaces internos y propone anclas descriptivas con el título real de la página destino.")
def anclas():
    ps = {p.ruta: p for p in paginas()}; g = enlaces_internos(); filas = []; rep = Counter()
    for p in a_mano():
        for h, t in p.links:
            r = resolver(p, h)
            if not r: continue
            d = ps.get(normal(r))
            tl = t.lower().strip(" .:→>»")
            if d and d.h1 and (tl in GENERICAS or len(tl) <= 2 and tl.isalpha()):
                filas.append((p.ruta, t, d.ruta, d.h1[0][:70]))
            if t.strip(): rep[(normal(r), tl)] += 1
    mono = [(k, v) for k, v in rep.items() if v >= 8 and k[1] and k[1] not in GENERICAS][:15]
    cuerpo = "| Página | Ancla actual | Destino | Ancla propuesta |\n|---|---|---|---|\n" + "".join(f"| {a} | {b or '(vacía)'} | {c} | {d} |\n" for a, b, c, d in filas[:150])
    cuerpo += "\n## Misma ancla repetida muchas veces al mismo destino\n" + "".join(f"- «{k[1]}» → {k[0]}: {v} veces\n" for k, v in mono)
    md("seo/anclas.md", "Anclas de enlaces internos", "Cambiar con el revisor o a mano; no se aplica solo.", cuerpo)
    if filas: accion(4, f"{len(filas)} enlaces internos con ancla genérica (lista en propuestas/seo/anclas.md).", venta=True, motor_id="i01")
    return R(f"{len(filas)} anclas genéricas y {len(mono)} anclas repetidas en exceso", len(filas) + len(mono), 1 if filas else 0)


@motor("i02_paginas_ciudad_pais", "Páginas por país", "seo", venta=True, frec="semanal", desc="Propone páginas por país/región con título, h1, meta y esquema, comprobando si la web ya cubre cada búsqueda local.")
def paises():
    pais = CFG.get("paises", []); ps = indexables(); filas = []
    for pa in pais:
        es = pa.get("idioma", "es") == "es"
        base = (CFG.get("keywords_es") if es else CFG.get("keywords_en")) or []
        for k in base[:3]:
            q = f"{k} {pa['nombre']}" if es else f"{k} {pa['nombre']}"
            mejor = max(((ventas_seo._cubre(p, q), p.ruta) for p in ps), default=(0, ""))
            filas.append((pa["nombre"], pa.get("idioma", "es"), q, mejor[0], mejor[1]))
    huecos = [f for f in filas if f[3] < 0.75]
    cuerpo = "Solo se propone una página por país cuando hay algo propio y real que decir de ese país (precios locales, normas, unidades); no páginas de relleno.\n\n| País | Idioma | Búsqueda | Cobertura actual | Mejor página hoy |\n|---|---|---|---|---|\n"
    cuerpo += "".join(f"| {a} | {b} | {c} | {int(d*100)} % | {e} |\n" for a, b, c, d, e in filas)
    cuerpo += "\nPlantilla de página: title «{búsqueda} | " + CFG["marca"] + "», un solo h1 con la búsqueda, 3 secciones con datos propios, enlace a la conversión y hreflang con la versión del otro idioma.\n"
    md("seo/paises.md", "Páginas por país", "Solo propuesta.", cuerpo)
    if huecos: accion(3, f"{len(huecos)} búsquedas por país sin página propia (propuestas/seo/paises.md).", venta=True, motor_id="i02")
    return R(f"{len(huecos)} búsquedas por país sin cubrir de {len(filas)}", len(huecos), 1 if huecos else 0)


@motor("i03_glosario_terminos", "Glosario de términos", "seo", venta=True, frec="semanal", desc="Reúne los términos que más se repiten en los encabezados de la web y deja un borrador de página de glosario que enlaza a cada guía.")
def glosario():
    cuenta = defaultdict(set)
    for p in a_mano():
        for k, t in p.heads:
            if k in ("h2", "h3") and 2 <= len(t.split()) <= 4 and not t.endswith("?"):
                cuenta[(t.lower().strip(" :.¿?"), p.es)].add(p.ruta)
    terms = sorted(((k, v) for k, v in cuenta.items() if len(v) >= 2), key=lambda kv: (-len(kv[1]), kv[0][0]))[:60]
    if not terms: return R("sin términos repetidos en al menos 2 páginas", 0, 0)
    for es in (True, False):
        sel = [(k[0], sorted(v)) for k, v in terms if k[1] == es][:40]
        if not sel: continue
        li = "".join(f'<li><strong>{esc(t.capitalize())}</strong>: ' + ", ".join(f'<a href="/{r}">{esc(r.rsplit("/",1)[-1].replace(".html","").replace("-"," "))}</a>' for r in rs[:3]) + "</li>\n" for t, rs in sel)
        h = (f'<!doctype html><html lang="{"es" if es else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{"Glosario" if es else "Glossary"} | {esc(CFG["marca"])}</title>'
             f'<meta name="robots" content="noindex"></head><body><main style="width:100%;max-width:none;padding:24px"><h1>{"Glosario" if es else "Glossary"}</h1><ul>\n{li}</ul>'
             f'<p>{esc(descargo(es))}</p></main></body></html>\n')
        escribir(PROP / "landings" / f"glosario-{'es' if es else 'en'}.html", h)
    return R(f"{len(terms)} términos frecuentes; borradores de glosario ES/EN en propuestas/landings/", len(terms), 1)


@motor("i04_migas_pan", "Migas de pan", "seo", desc="Prepara el BreadcrumbList (JSON-LD) de cada página dentro de carpetas, con los nombres reales de las páginas.")
def migas():
    ps = {p.ruta: p for p in paginas()}; sal = {}; n = 0
    for p in a_mano():
        if "/" not in p.ruta or any("BreadcrumbList" in x for x in p.ld) or not p.h1: continue
        partes = p.ruta.split("/"); items = [("Inicio" if p.es else "Home", url_de("index.html"))]
        for i in range(1, len(partes)):
            idx = "/".join(partes[:i]) + "/index.html"
            if idx in ps and ps[idx].h1: items.append((ps[idx].h1[0][:60], url_de(idx)))
        items.append((p.h1[0][:60], p.url))
        if len(items) < 3: continue
        sal[p.ruta] = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": a, "item": b} for i, (a, b) in enumerate(items)]}
        n += 1
        if n >= 400: break
    guardar_json(DATOS / "migas_jsonld.json", sal)
    md("seo/migas.md", "Migas de pan (BreadcrumbList)", "Los bloques completos están en data/motores80/migas_jsonld.json; pegar como <script type=\"application/ld+json\"> en cada página.",
       f"{len(sal)} páginas sin BreadcrumbList. Ejemplos:\n" + "".join(f"- {r}\n" for r in list(sal)[:20]))
    return R(f"{len(sal)} páginas sin migas de pan estructuradas", len(sal), 1 if sal else 0)


MOD_ES = ["precio", "para principiantes", "paso a paso", "gratis", "ejemplo", "calculadora", "errores comunes", "guía completa"]
MOD_EN = ["price", "for beginners", "step by step", "free", "example", "calculator", "common mistakes", "complete guide"]


@motor("i05_busquedas_cola_larga", "Búsquedas de cola larga", "seo", venta=True, desc="Combina cada palabra clave con intenciones de compra y aprendizaje y lista las combinaciones sin página propia.")
def cola_larga():
    ps = indexables(); out = []
    for es, kws, mods in ((True, CFG.get("keywords_es", []), CFG.get("modificadores_es", MOD_ES)), (False, CFG.get("keywords_en", []), CFG.get("modificadores_en", MOD_EN))):
        for k in kws:
            for m in mods:
                q = f"{k} {m}"
                mejor = max((ventas_seo._cubre(p, q) for p in ps if p.es == es), default=0)
                out.append((mejor, q, "es" if es else "en", mods.index(m)))
    huecos = sorted((o for o in out if o[0] < 0.75), key=lambda o: (o[3], o[0]))
    sem = (HOY.toordinal() % 4) * 10
    cuerpo = "| Búsqueda | Idioma | Cobertura |\n|---|---|---|\n" + "".join(f"| {q} | {i} | {int(c*100)} % |\n" for c, q, i, _ in huecos[sem:sem + 40])
    md("seo/cola_larga.md", "Búsquedas de cola larga sin página", "Cada día rota 40 combinaciones; crear solo las que tengan algo útil propio que decir.", cuerpo)
    guardar_json(DATOS / "cola_larga.json", dict(huecos=[dict(q=q, idioma=i, cobertura=round(c, 2)) for c, q, i, _ in huecos[:200]]))
    if huecos: accion(3, f"{len(huecos)} búsquedas de cola larga sin página (lista rotativa en propuestas/seo/cola_larga.md).", venta=True, motor_id="i05")
    return R(f"{len(huecos)} combinaciones sin cubrir de {len(out)}", len(huecos), 1 if huecos else 0)


@motor("i06_resumen_tabla_contenido", "Índice en páginas largas", "seo", desc="Lista las páginas largas sin índice anclado y deja el bloque de tabla de contenido listo con sus propios encabezados.")
def tabla_contenido():
    sin = []
    for p in a_mano():
        if p.palabras < 1200 or len(p.h2) < 4: continue
        anclas = [h for h, _ in p.links if h.startswith("#") and len(h) > 1]
        if len(anclas) >= 3: continue
        ids = re.findall(r'<h2[^>]*\sid="([^"]+)"[^>]*>(.*?)</h2>', p.html, flags=re.S)
        sin.append((p, ids))
    cuerpo = ""
    for p, ids in sin[:15]:
        li = "".join(f'<li><a href="#{i}">{re.sub(r"<[^>]+>", "", t).strip()}</a></li>' for i, t in ids[:10]) if ids else "(los h2 no tienen id: añadir id a cada h2 y repetirlo aquí)"
        cuerpo += f"## {p.ruta} ({p.palabras} palabras, {len(p.h2)} h2)\n```html\n<nav aria-label=\"{'Índice' if p.es else 'Contents'}\"><ul>{li}</ul></nav>\n```\n"
    md("seo/indice_paginas_largas.md", "Índice en páginas largas", "Solo propuesta.", f"{len(sin)} páginas largas sin índice.\n\n" + cuerpo)
    return R(f"{len(sin)} páginas largas sin índice", len(sin), 1 if sin else 0)


# ------------------------------------------------------------------ SOCIAL
def _tablas(p):
    out = []
    for t in re.findall(r"<table.*?</table>", p.html, flags=re.S)[:2]:
        filas = [[re.sub(r"<[^>]+>", " ", c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, flags=re.S)] for r in re.findall(r"<tr.*?</tr>", t, flags=re.S)]
        filas = [[re.sub(r"\s+", " ", c).strip() for c in f] for f in filas if f]
        if len(filas) >= 3: out.append(filas)
    return out


@motor("i07_carruseles_cuadro", "Carruseles desde tablas", "social", venta=True, desc="Convierte tablas y listas reales de la web en carruseles de 6 diapositivas con logo, citando la página de origen.")
def carruseles():
    out = []
    for p in contenido(200):
        tb = _tablas(p)
        if tb:
            f = tb[0]; sl = [f"{' · '.join(c for c in fila[:3] if c)[:110]}" for fila in f[1:5]]; tipo = "tabla"
        else:
            li = re.findall(r"<li[^>]*>(.*?)</li>", p.html, flags=re.S); li = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip() for x in li]
            li = [x for x in li if 20 <= len(x) <= 110 and not x.lower().startswith(("inicio", "home"))]
            if len(li) < 4: continue
            sl = li[:4]; tipo = "lista"
        out.append((p, sl, tipo))
        if len(out) >= 6: break
    L = ""
    for i, (p, sl, tipo) in enumerate(out):
        L += f"## {i+1}. {p.h1[0][:80]} (de una {tipo} de {p.ruta})\n1. Portada con logo de {CFG['marca']}: «{_g(p)}»\n" + "".join(f"{j+2}. {s}\n" for j, s in enumerate(sl)) + f"6. Cierre con enlace: {utm2(p.url, 'instagram', 'carrusel')}" + (f"\n   Aviso en la última diapositiva: {descargo(p.es)}" if descargo(p.es) else "") + "\n\n"
    md("social/carruseles.md", "Carruseles desde tablas y listas", "Imagen real con logo; nada de renders planos ni recortes feos (redes_calidad).", L or "Sin tablas ni listas aptas hoy.\n")
    return R(f"{len(out)} carruseles preparados", len(out), len(out))


def _g(p):
    return ventas_seo._gancho(p, HOY.toordinal())


@motor("i08_hilos_x", "Hilos para X/Threads", "social", venta=True, desc="Resume cada guía en un hilo de 6 mensajes de hasta 270 caracteres con enlace con UTM.")
def hilos():
    L = ""; n = 0
    for p in top_manual(14):
        if n >= 4: break
        pts = [h for h in p.h2[:4] if h] or [s[:150] for s in p.parrafos[1:5]]
        if len(pts) < 3: continue
        msgs = [f"{_g(p)} 🧵", *[f"{i+1}/ {x[:250]}" for i, x in enumerate(pts)], f"Todo explicado aquí: {utm2(p.url, 'x', 'hilo')}" if p.es else f"Full guide: {utm2(p.url, 'x', 'thread')}"]
        if descargo(p.es): msgs[-1] = (msgs[-1] + " · " + descargo(p.es))[:270]
        L += f"## {p.h1[0][:70]}\n" + "".join(f"- {m[:270]}\n" for m in msgs[:6]) + "\n"; n += 1
    md("social/hilos_x.md", "Hilos para X/Threads", "Publicación siempre con el aviso de Telegram «🚫 No publicar».", L or "Sin páginas aptas hoy.\n")
    return R(f"{n} hilos preparados", n, n)


@motor("i09_mejor_hora_publicar", "Mejor hora de publicación", "social", desc="Lee las horas reales de publicación y las puntuaciones de viralidad propias para recomendar franjas; sin datos, lo dice.")
def mejor_hora():
    vir = leer(RAIZ / "data" / "viralidad.json", {}); rec = vir.get("recomendacion") or {}
    pub = leer(RAIZ / "social" / "published.json", {}); horas = Counter()
    for d, redes in (pub.items() if isinstance(pub, dict) else []):
        for r, ts in (redes or {}).items():
            try: horas[(r, datetime.fromisoformat(ts).hour)] += 1
            except Exception: pass
    medidas = vir.get("publicaciones_medidas", 0) or 0
    L = f"Publicaciones medidas con datos reales: {medidas}.\n\n"
    if rec: L += "Recomendación de viralidad.py (datos propios):\n```json\n" + json.dumps(rec, ensure_ascii=False, indent=1)[:1200] + "\n```\n"
    else: L += "Aún no hay publicaciones medidas suficientes: no se recomienda ninguna franja como «la mejor». Franjas de partida a validar con datos propios: mañana (8-10 h), mediodía (12-14 h) y tarde-noche (19-21 h), hora local de la audiencia.\n"
    L += "\nHoras reales de publicación hasta hoy (UTC):\n" + "".join(f"- {r}: {h:02d}h → {n} publicaciones\n" for (r, h), n in sorted(horas.items()))
    md("social/mejor_hora.md", "Mejor hora de publicación", "Informativo.", L)
    guardar_json(DATOS / "mejor_hora.json", dict(medidas=medidas, recomendacion=rec, publicadas={f"{r}@{h}": n for (r, h), n in horas.items()}))
    return R("recomendación con datos propios" if rec else f"sin datos de rendimiento aún ({medidas} medidas): se registran las horas publicadas", len(horas), 0 if not rec else 1)


@motor("i10_reciclar_contenido", "Reciclaje de contenido", "social", venta=True, desc="Selecciona las publicaciones propias con más de 60 días y las reprograma con otro gancho, sin repetir el texto.")
def reciclar():
    posts = []
    pj = leer(RAIZ / "social" / "posts.json", [])
    if isinstance(pj, list): posts += [dict(fecha=x.get("date"), titulo=x.get("title"), enlace=x.get("link")) for x in pj if isinstance(x, dict)]
    for f in sorted((RAIZ / "data" / "social").glob("*.json")) if (RAIZ / "data" / "social").exists() else []:
        d = leer(f, {})
        if isinstance(d, dict) and d.get("fecha"): posts.append(dict(fecha=d["fecha"], titulo=(d.get("ticker") or d.get("es", ""))[:80], enlace=d.get("enlace_es")))
    viejos = []
    for x in posts:
        try:
            dias = (HOY - datetime.fromisoformat(str(x["fecha"])[:10]).date()).days
            if dias >= 60: viejos.append((dias, x))
        except Exception: pass
    primera = min((str(x["fecha"])[:10] for x in posts if x.get("fecha")), default="n/d")
    nuevos = ["Lo que aprendimos desde la última vez sobre «{t}»", "«{t}»: la pregunta que más nos hacen", "Repaso rápido: «{t}» en 30 segundos"]
    L = f"Publicaciones propias registradas: {len(posts)} (la más antigua: {primera}). Candidatas con 60 días o más: {len(viejos)}.\n\n"
    for i, (d, x) in enumerate(sorted(viejos, key=lambda a: -a[0])[:10]): L += f"- {x['titulo']} ({d} días) → nuevo gancho: {nuevos[i % 3].format(t=x['titulo'])} · {x.get('enlace','')}\n"
    md("social/reciclar.md", "Reciclaje de contenido", "Misma regla de calidad: foto real con logo.", L)
    return R(f"{len(viejos)} publicaciones listas para reciclar de {len(posts)}", len(viejos), 1 if viejos else 0)


# ------------------------------------------------------------------ EMAIL
@motor("i11_asuntos_ab", "Asuntos A/B", "email", venta=True, desc="Propone dos asuntos por correo (curiosidad y beneficio, máx. 55 caracteres) y deja un registro para anotar cuál abre más.")
def asuntos():
    reg = leer(DATOS / "asuntos_ab.json", {"pruebas": []}); L = ""; nuevas = 0
    vistos = {x["pagina"] for x in reg["pruebas"]}
    for p in top_manual(6):
        if p.ruta in vistos: continue
        t = p.h1[0].rstrip(".")
        a = (f"{t}: lo esencial" if p.es else f"{t}: the essentials")[:55]; b = (f"Cómo aplicar «{t[:30]}» hoy" if p.es else f"How to use «{t[:30]}» today")[:55]
        if not (seguro(a) and seguro(b)): continue
        reg["pruebas"].append(dict(fecha=HOY.isoformat(), pagina=p.ruta, A=a, B=b, aperturas_A=None, aperturas_B=None)); nuevas += 1
    for x in reg["pruebas"][-12:]: L += f"- {x['pagina']}: A «{x['A']}» · B «{x['B']}» · resultado: {x['aperturas_A'] if x['aperturas_A'] is not None else 'pendiente de datos reales de Brevo'}\n"
    guardar_json(DATOS / "asuntos_ab.json", reg)
    md("email/asuntos_ab.md", "Asuntos A/B", "Solo se anota un ganador con aperturas reales; nunca se envía nada desde aquí.", L or "Sin páginas nuevas para probar.\n")
    return R(f"{nuevas} pruebas nuevas; {len(reg['pruebas'])} en registro", nuevas, 1 if nuevas else 0)


@motor("i12_segmentos_intereses", "Segmentos por interés", "email", venta=True, desc="Agrupa las páginas por tema y propone segmentos de la lista (etiquetas y campo de interés) con las páginas que los alimentan.")
def segmentos():
    tema = defaultdict(list)
    for p in a_mano():
        if p.h1 and p.palabras > 150:
            clave = p.ruta.split("/")[0].replace(".html", "") if "/" in p.ruta else (tokens(p.h1[0], 5) or ["general"])[0]
            tema[clave].append(p.ruta)
    top = sorted(tema.items(), key=lambda kv: -len(kv[1]))[:10]
    guardar_json(DATOS / "segmentos_intereses.json", {k: v[:30] for k, v in top})
    L = "| Etiqueta Brevo | Páginas que la alimentan | Ejemplos |\n|---|---|---|\n" + "".join(f"| interes_{re.sub(r'[^a-z0-9]+', '_', k.lower())} | {len(v)} | {', '.join(v[:2])} |\n" for k, v in top)
    L += "\nCómo: añadir un campo «interés» al formulario de alta (solo si hay consentimiento) y etiquetar según la página de origen. Nunca segmentar con datos sensibles (salud, finanzas personales) sin permiso expreso.\n"
    md("email/segmentos.md", "Segmentos por interés", "Solo propuesta.", L)
    return R(f"{len(top)} segmentos propuestos", len(top), 1 if top else 0)


@motor("i13_secuencia_premium", "Secuencia hacia Premium", "email", venta=True, desc="Borrador de 4 correos para pasar de gratis a Premium con valor real y páginas propias, sin promesas de resultados.")
def secuencia_premium():
    base = top_manual(1)
    if not base: return R("sin páginas para la secuencia", 0, 0)
    es = base[0].es; ps = top_manual(3, "es" if es else "en") or base
    pl = CFG.get("cta_url", "/"); u = lambda r: f"https://{dominio()}{r if r.startswith('/') else '/' + r}"
    q = next((x for p in ps for x in p.preguntas if len(x) > 15), None)
    d = "Día" if es else "Day"
    c = [(f"{d} 3", "Un recurso que te falta" if es else "A resource you may be missing", (f"Resumen útil de «{ps[0].h1[0]}» y enlace: " if es else f"A short summary of «{ps[0].h1[0]}» and the link: ") + utm2(ps[0].url, 'email', 'premium1')),
         (f"{d} 7", "Lo que hace Premium (y lo que no)" if es else "What Premium does (and does not)", ("Qué incluye Premium, explicado sin letra pequeña, y qué sigue siendo gratis. Enlace: " if es else "What Premium includes, with no fine print, and what stays free. Link: ") + utm2(u(pl), 'email', 'premium2')),
         (f"{d} 10", f"Pregunta frecuente: «{q[:70]}»" if q else ("Una pregunta frecuente" if es else "A frequently asked question"), ("Respuesta honesta y enlace a la página que lo explica: " if es else "An honest answer and the page that explains it: ") + utm2(ps[-1].url, 'email', 'premium3')),
         (f"{d} 14", "¿Te lo explicamos en directo?" if es else "Want a quick walkthrough?", ("Último recordatorio amable, sin presión ni urgencia falsa: " if es else "A last friendly reminder, no pressure or fake urgency: ") + utm2(u(pl), 'email', 'premium4') + (". Darse de baja siempre visible." if es else ". Unsubscribe always visible."))]
    L = f"Oferta gratuita de partida: {ofe(es)}.\n\n" + "".join(f"## {d_}: {a}\n{b}\n\n" for d_, a, b in c)
    if descargo(es): L += f"Pie de cada correo: {descargo(es)} · Contacto: {CFG['correo_marca']}\n"
    if not seguro(L): return R("la secuencia contenía una promesa y no se escribió", 1, 0, estado="aviso")
    md("email/secuencia_premium.md", "Secuencia de 4 correos hacia Premium", "Solo borrador para Brevo; no se envía.", L)
    return R("secuencia de 4 correos preparada", 4, 1)


# ------------------------------------------------------------------ CRO
@motor("i14_pruebas_titulares", "Pruebas de titulares", "cro", venta=True, desc="Propone 2 titulares alternativos para cada portada y deja un registro para medir clics con el contador propio.")
def pruebas_titulares():
    reg = leer(DATOS / "pruebas_titulares.json", {"pruebas": []}); L = ""
    for r in ("index.html", "en/index.html"):
        p = next((x for x in paginas() if x.ruta == r), None)
        if not p or not p.h1: continue
        ya = {x["pagina"] for x in reg["pruebas"]}
        if r in ya: continue
        base = p.h1[0]; d = (p.desc or "").split(".")[0][:80]
        a = base; b = d if d and d != base else (f"{base}: {CFG.get('descripcion','')[:60]}")
        if not seguro(b): continue
        reg["pruebas"].append(dict(pagina=r, fecha=HOY.isoformat(), A=a, B=b, clics_A=None, clics_B=None))
    for x in reg["pruebas"]: L += f"- {x['pagina']}: A «{x['A']}» · B «{x['B']}» · clics: {x['clics_A']} / {x['clics_B']} (se rellenan con la analítica propia con consentimiento)\n"
    guardar_json(DATOS / "pruebas_titulares.json", reg)
    md("cro/pruebas_titulares.md", "Pruebas de titulares", "No se cambia la portada sola; el dueño decide.", L or "Sin portadas con h1.\n")
    return R(f"{len(reg['pruebas'])} pruebas de titular en registro", len(reg["pruebas"]), 1 if reg["pruebas"] else 0)


@motor("i15_formularios_cortos", "Formularios más cortos", "cro", venta=True, desc="Detecta formularios con más de 4 campos visibles y propone qué campos quitar o pedir después.")
def formularios_cortos():
    raros = ("telefono", "teléfono", "phone", "tel", "empresa", "company", "apellido", "surname", "address", "direccion", "dirección", "cp", "zip", "dni", "nif")
    L = []
    for p in a_mano():
        for f in re.findall(r"<form.*?</form>", p.html, flags=re.S):
            campos = [dict(re.findall(r'(\w[\w-]*)="([^"]*)"', i)) for i in re.findall(r"<(?:input|select|textarea)\b[^>]*>", f)]
            vis = [c for c in campos if c.get("type", "text") not in ("hidden", "submit", "button", "checkbox", "radio", "image")]
            if len(vis) > 4:
                quitar = [c.get("name") or c.get("id") or "?" for c in vis if any(r in (c.get("name", "") + c.get("id", "") + c.get("placeholder", "")).lower() for r in raros)]
                L.append((p.ruta, len(vis), quitar))
    md("cro/formularios.md", "Formularios con demasiados campos", "Cada campo extra baja el porcentaje de altas.", "".join(f"- {r}: {n} campos visibles; candidatos a quitar o pedir después: {', '.join(q) or 'revisar'}\n" for r, n, q in L) or "Ningún formulario supera 4 campos visibles.\n")
    return R(f"{len(L)} formularios con más de 4 campos", len(L), 1 if L else 0)


@motor("i16_preguntas_objeciones", "Preguntas de objeciones", "cro", venta=True, desc="Comprueba si la web responde las objeciones típicas de compra (precio, cancelación, datos, seguridad) y marca las que faltan.")
def objeciones():
    obj = CFG.get("objeciones", []); ps = indexables(); L = []; faltan = 0
    for o in obj:
        pal = [w.lower() for w in o["palabras"]]
        donde = [p.ruta for p in ps if any(w in p.texto.lower() for w in pal)][:3]
        if not donde: faltan += 1
        L.append(f"| {o['q']} | {', '.join(donde) or '**SIN RESPUESTA**'} |")
    md("cro/objeciones.md", "Objeciones de compra", "Añadir las respuestas que faltan a la FAQ de la página de planes.", "| Objeción | Dónde se responde hoy |\n|---|---|\n" + "\n".join(L) + "\n")
    if faltan: accion(3, f"{faltan} objeciones de compra sin respuesta en la web (propuestas/cro/objeciones.md).", venta=True, motor_id="i16")
    return R(f"{faltan} objeciones sin responder de {len(obj)}", faltan, 1 if faltan else 0)


@motor("i17_garantia_visible", "Garantía visible", "cro", venta=True, desc="Comprueba que junto a cada botón de conversión aparezca la prueba gratis, la cancelación o el aviso de condiciones.")
def garantia():
    claves = [w.lower() for w in CFG.get("garantia_palabras", ["gratis", "free", "cancel", "garant", "devol", "refund", "sin tarjeta", "waitlist", "lista de espera", "sin compromiso", "no commitment"])]
    cta = [c.lower() for c in CFG.get("cta_urls", [])]; sin = []; tot = 0
    for p in a_mano():
        if p.palabras < 120: continue
        for m in re.finditer(r'<a\b[^>]*href="([^"]*)"[^>]*>(.*?)</a>', p.html, flags=re.S):
            if not any(c in m.group(1).lower() for c in cta): continue
            tot += 1
            ctx = re.sub(r"<[^>]+>", " ", p.html[max(0, m.start() - 350):m.end() + 350]).lower()
            if not any(k in ctx for k in claves): sin.append(p.ruta); break
    md("cro/garantia_visible.md", "Garantía junto a cada botón", "Añadir una línea corta («7 días gratis, cancela cuando quieras») bajo el botón; solo con condiciones reales.", "".join(f"- {r}\n" for r in sin[:200]) or "Todos los botones llevan condiciones cerca.\n")
    return R(f"{len(sin)} páginas con botón de conversión sin garantía ni condiciones cerca ({tot} botones)", len(sin), 1 if sin else 0)


# ------------------------------------------------------------------ ALIANZAS Y COMUNIDAD
def _pitch(es, tema, extra=""):
    t = (f"Hola, soy del equipo de {CFG['marca']} ({dominio()}). Preparamos contenido útil sobre {tema}. {extra} Si te encaja, te enviamos datos y ejemplos para tu audiencia. Sin compromiso." if es else
         f"Hi, I'm with the {CFG['marca']} team ({dominio()}). We publish practical content on {tema}. {extra} Happy to share data and examples for your audience. No strings attached.")
    return t


@motor("i18_podcasts_invitado", "Podcasts para invitados", "alianzas", venta=True, frec="semanal", desc="Búsquedas y mensaje para ofrecerse como invitado en podcasts del nicho, con 3 temas sacados de las mejores páginas (sin inventar programas).")
def podcasts():
    ps = top_manual(3); k = (CFG.get("keywords_es") or CFG.get("keywords_en"))[:3]
    L = "Búsquedas para encontrar programas reales:\n" + "".join(f"- «podcast» «{x}» invitado\n- site:podcasts.apple.com {x}\n" for x in k)
    L += "\nTemas de charla (con enlace a la página que los respalda):\n" + "".join(f"- {p.h1[0][:80]} → {p.url}\n" for p in ps)
    L += f"\nMensaje base:\n> {_pitch(ps[0].es if ps else True, (ps[0].h1[0] if ps else CFG['marca']))}\n" + (f"\nAviso en la charla: {descargo(True)}\n" if descargo(True) else "")
    md("alianzas/podcasts.md", "Podcasts para invitados", "Nada se envía solo; verificar cada programa a mano.", L)
    return R(f"{len(ps)} temas de charla y {len(k)*2} búsquedas", len(ps), 1)


@motor("i19_guest_posts", "Artículos de invitado", "alianzas", venta=True, frec="semanal", desc="Temas de artículo de invitado a partir de los huecos de contenido y búsquedas «escribe para nosotros» del nicho.")
def guest_posts():
    gaps = [g for g in _brecha_seguro()][:4]; k = (CFG.get("keywords_en") or CFG.get("keywords_es"))[:3]
    L = "Búsquedas:\n" + "".join(f"- \"write for us\" {x}\n- \"guest post\" {x}\n- \"contribute\" {x} blog\n" for x in k)
    L += "\nTemas propuestos (con ángulo propio y enlace de apoyo):\n"
    for g in gaps: L += f"- {g['k']} → apoyo: {g['pagina'] or CFG.get('cta_url','/')}\n"
    L += f"\nMensaje:\n> {_pitch(False, k[0] if k else CFG['marca'], 'We can write an original article with our own examples.')}\n\nNormas: artículo original, enlace marcado con la relación (autor invitado), sin enlaces pagados.\n"
    md("alianzas/guest_posts.md", "Artículos de invitado", "Solo propuesta.", L)
    return R(f"{len(gaps)} temas de artículo de invitado", len(gaps), 1)


def _brecha_seguro():
    try: return ventas_seo._brecha()["gaps"]
    except Exception: return []


@motor("i20_universidades_recursos", "Páginas de recursos", "alianzas", venta=True, frec="semanal", desc="Consultas de búsqueda para encontrar páginas de recursos de centros y asociaciones donde pedir enlace, con el activo enlazable de la web.")
def recursos():
    k = (CFG.get("keywords_en") or CFG.get("keywords_es"))[:4]; ps = top_manual(3)
    L = "Consultas:\n" + "".join(f"- inurl:resources \"{x}\"\n- intitle:\"useful links\" {x}\n- site:.edu \"{x}\" recursos\n" for x in k)
    L += "\nActivos enlazables (gratuitos y útiles):\n" + "".join(f"- {p.h1[0][:80]} → {p.url}\n" for p in ps)
    L += f"\nMensaje:\n> {_pitch(True, k[0], 'Creemos que esta guía gratuita encaja en vuestra página de recursos.')}\n"
    md("alianzas/recursos.md", "Páginas de recursos para pedir enlace", "Solo propuesta: pedir con educación y una sola vez.", L)
    return R(f"{len(k)*3} consultas y {len(ps)} activos enlazables", len(k), 1)


@motor("i21_preguntas_quora", "Preguntas de Quora", "comunidad", venta=True, frec="semanal", desc="Búsquedas de preguntas reales del nicho en Quora y esquema de respuesta útil con aviso de marca, enlazando a la página propia que mejor encaja.")
def quora():
    L = ""; n = 0
    for es, kws in ((True, CFG.get("keywords_es", [])), (False, CFG.get("keywords_en", []))):
        for k in kws[:3]:
            p = mejor_pagina(k, es)
            L += f"## {k}\n- Buscar: site:quora.com {k}\n- Esquema: (1) responde en 3 frases; (2) un ejemplo; (3) «Soy parte del equipo de {CFG['marca']}; lo detallamos aquí»" + (f": {utm2(p.url, 'quora', 'respuesta')}" if p else "") + "\n"
            if descargo(es): L += f"- Aviso: {descargo(es)}\n"
            L += "\n"; n += 1
    md("comunidad/quora.md", "Preguntas de Quora", "Respuesta útil primero, relación con la marca siempre declarada, sin spam.", L)
    return R(f"{n} temas de Quora preparados", n, 1)


@motor("i22_grupos_facebook", "Grupos de Facebook", "comunidad", venta=True, frec="semanal", desc="Búsquedas para localizar grupos del nicho y lista de comprobación de sus normas de autopromoción, con ideas de aportación de valor.")
def grupos_fb():
    k = (CFG.get("keywords_es") or CFG.get("keywords_en"))[:3]; ps = top_manual(3)
    L = "Búsquedas dentro de Facebook:\n" + "".join(f"- grupos {x}\n" for x in k)
    L += "\nAntes de publicar: leer las normas, comprobar si permiten enlaces, si hay día de promoción, y participar primero comentando sin enlaces.\n\nAportaciones de valor (con tu propio contenido):\n" + "".join(f"- {p.h1[0][:80]}: resumir en 5 líneas; el enlace solo si la norma lo permite → {utm2(p.url, 'facebook', 'grupo')}\n" for p in ps)
    md("comunidad/grupos_facebook.md", "Grupos de Facebook", "Nada se publica solo; no inventamos grupos.", L)
    return R(f"{len(k)} búsquedas y {len(ps)} aportaciones", len(ps), 1)


# ------------------------------------------------------------------ MARKETPLACE Y PRECIOS (solo propuestas)
@motor("i23_guia_pdf_gumroad", "Guía PDF para Gumroad", "marketplace", venta=True, frec="semanal", desc="Esquema y ficha de venta de una guía en PDF a partir de una guía real de la web; el PDF no se genera ni se sube al repositorio.")
def guia_pdf():
    ps = sorted((p for p in contenido(500) if len(p.h2) >= 3), key=lambda p: (-len(p.h2), p.ruta))
    if not ps: return R("sin guía con suficientes secciones", 0, 0)
    p = ps[HOY.toordinal() % min(5, len(ps))]
    L = (f"## Ficha (Gumroad / Hotmart / KDP)\n- Título: {p.h1[0][:80]} — por {CFG['marca']}\n- Subtítulo: {(p.desc or p.texto[:140])[:140]}\n- Capítulos: {'; '.join(p.h2[:8])}\n- Portada: imagen real con el logo de {CFG['marca']} (sin renders planos).\n"
         f"- Enlace de vuelta con UTM: {utm2(p.url, 'gumroad', 'guia')}\n- Precio: lo decide el dueño (no se propone ni se crea nada en Stripe).\n")
    if descargo(p.es): L += f"- Aviso legal en la contraportada: {descargo(p.es)}\n"
    L += "\nIMPORTANTE: el PDF de pago NO se añade a la rama main ni a este repositorio público; se maqueta fuera y se sube solo a la plataforma.\n"
    md("marketplace/guia_pdf.md", "Guía en PDF para plataformas externas", "Solo ficha; sin archivos de pago en el repositorio.", L)
    return R("ficha de guía PDF preparada (sin generar el PDF)", 1, 1)


@motor("i24_curso_mini_udemy", "Mini curso", "marketplace", venta=True, frec="semanal", desc="Esquema de mini curso de 10 lecciones con las guías reales de la web, objetivo por lección y enlace a la guía de apoyo.")
def mini_curso():
    ps = [p for p in contenido(300) if p.h2][:10]
    if len(ps) < 6: return R("menos de 6 guías aptas", 0, 0)
    L = f"Curso: «{CFG.get('descripcion','')[:100]}»\n\n" + "".join(f"{i+1}. {p.h1[0][:80]} — objetivo: entender {', '.join(p.h2[:2])[:100]}. Apoyo: {p.url}\n" for i, p in enumerate(ps))
    L += "\nPlataformas: " + ", ".join(CFG.get("marketplaces", [])) + ". Portada con logo, vídeo propio real; crear la ficha solo con permiso del dueño, sin gastar.\n" + (descargo(True) + "\n" if descargo(True) else "")
    md("marketplace/mini_curso.md", "Mini curso de 10 lecciones", "Solo propuesta.", L)
    return R(f"mini curso de {len(ps)} lecciones", len(ps), 1)


def _planes():
    neg = leer(RAIZ / "yarvis" / "negocio.json", {}); out = []
    for x in neg.get("productos", []):
        pr = x.get("precio_eur") if x.get("precio_eur") is not None else x.get("precio")
        if isinstance(pr, (int, float)) and pr > 0 and "mes" in str(x.get("periodo", "")).lower(): out.append((x.get("nombre", "plan"), pr, x.get("moneda", "EUR")))
    return out


@motor("i25_anual_vs_mensual", "Plan anual", "precios", venta=True, frec="semanal", desc="Calcula el precio de un plan anual con 2 meses gratis y el ahorro real para cada plan mensual (solo propuesta: no toca precios ni Stripe).")
def plan_anual():
    pl = _planes()
    if not pl: return R("sin plan mensual de pago publicado", 0, 0)
    L = "| Plan | Mensual | Anual propuesto (10 meses) | Ahorro |\n|---|---|---|---|\n" + "".join(f"| {n} | {p:g} {m} | {p*10:g} {m} | {p*2:g} {m} ({16.7:.0f} %) |\n" for n, p, m in pl)
    L += "\nTexto: «Paga 10 meses, usa 12.» Crear el plan anual en Stripe necesita permiso expreso del dueño; este motor nunca lo crea.\n"
    md("precios/plan_anual.md", "Plan anual", "Solo propuesta.", L)
    accion(4, "Valorar un plan anual (2 meses gratis) en propuestas/precios/plan_anual.md; necesita permiso del dueño.", venta=True, dueno=True, motor_id="i25")
    return R(f"plan anual calculado para {len(pl)} planes", len(pl), 1)


@motor("i26_ancla_de_precio", "Precio ancla", "precios", venta=True, frec="semanal", desc="Propone un plan superior (qué incluiría y rango orientativo) que haga más clara la propuesta de valor del plan central. Solo propuesta.")
def ancla_precio():
    pl = sorted(_planes(), key=lambda x: x[1])
    if not pl: return R("sin plan mensual de pago publicado", 0, 0)
    med = pl[len(pl) // 2]
    L = f"Plan central actual: {med[0]} ({med[1]:g} {med[2]}/mes).\n\nPlan superior propuesto: «{med[0]} Plus»: lo del central + una ventaja de servicio real y medible (por ejemplo, revisión más frecuente o más personalización). Rango orientativo a probar: {med[1]*2:g}-{med[1]*3:g} {med[2]}/mes.\n\nNota: un precio muy bajo puede restar confianza; probar subir antes que bajar. Cambiar precios o crear productos requiere permiso expreso del dueño.\n"
    md("precios/precio_ancla.md", "Precio ancla", "Solo propuesta.", L)
    return R(f"plan superior propuesto sobre «{med[0]}»", 1, 1)


# ------------------------------------------------------------------ CONTENIDO
@motor("i27_actualizar_cifras", "Cifras desactualizadas", "contenido", frec="semanal", desc="Detecta años antiguos en el texto de las páginas escritas a mano (2023, 2024...) para que se revisen o actualicen.")
def cifras():
    ref = HOY.year - 1; L = []
    for p in a_mano():
        yrs = Counter(int(y) for y in re.findall(r"\b(20[12]\d)\b", p.texto) if int(y) < ref)
        if yrs and p.palabras > 100: L.append((p.ruta, dict(yrs.most_common(3))))
    md("contenido/cifras_antiguas.md", "Años antiguos en el texto", "Revisar si son históricos (correctos) o datos sin actualizar.", "".join(f"- {r}: {y}\n" for r, y in L[:200]) or "Sin años antiguos.\n")
    return R(f"{len(L)} páginas con años anteriores a {ref}", len(L), 1 if L else 0)


@motor("i28_preguntas_comentarios", "Preguntas de los lectores", "contenido", desc="Convierte en ideas de artículo las dudas reales recibidas (incidencias del repositorio y datos de preguntas guardados); sin dudas, lo dice.")
def preguntas_lectores():
    qs = []
    j = gh("issues?state=all&per_page=40") or []
    for i in j if isinstance(j, list) else []:
        if "pull_request" in i or (i.get("user") or {}).get("type") == "Bot": continue
        t = (i.get("title") or "")
        if "?" in t or any(w in t.lower() for w in ("duda", "cómo", "como ", "how ", "pregunta", "question")): qs.append(t[:120])
    for f in (RAIZ / "data").glob("*.json"):
        d = leer(f, None)
        if isinstance(d, dict) and isinstance(d.get("preguntas"), list): qs += [str(x)[:120] for x in d["preguntas"][:20]]
    md("contenido/preguntas_lectores.md", "Preguntas de los lectores", "Cada duda real es un artículo posible.", "".join(f"- {q}\n" for q in qs[:50]) or "Todavía no hay dudas recibidas en el repositorio (ni incidencias ni datos de preguntas).\n")
    return R(f"{len(qs)} dudas reales encontradas" if qs else "sin dudas recibidas aún", len(qs), 1 if qs else 0)


@motor("i29_resumen_en_una_linea", "Resumen de una línea", "contenido", desc="Para guías largas sin resumen inicial claro, propone una frase de resumen de una línea con el título y la descripción reales.")
def resumen_linea():
    L = []
    for p in a_mano():
        if p.palabras < 900 or not p.h1: continue
        prim = p.parrafos[0] if p.parrafos else ""
        if 8 <= len(prim.split()) <= 40: continue
        s = (p.desc or "").strip() or prim[:140]
        if s: L.append((p.ruta, s[:160]))
    md("contenido/resumenes.md", "Resumen de una línea", "Pegar como primer párrafo o como «En breve».", "".join(f"- {r}: «{s}»\n" for r, s in L[:80]) or "Todas las guías largas ya abren con un resumen.\n")
    return R(f"{len(L)} guías largas sin resumen inicial", len(L), 1 if L else 0)


# ------------------------------------------------------------------ RENDIMIENTO
@motor("i30_imagenes_webp", "Imágenes WebP", "rendimiento", desc="Convierte a WebP (hasta 3 al día, solo si ahorra 30 % o más) las imágenes pesadas y deja el original intacto en propuestas/imagenes/.")
def webp():
    try: from PIL import Image
    except Exception: Image = None
    cand = []
    for f in todos_los_archivos():
        if f.lower().endswith((".png", ".jpg", ".jpeg")) and not f.startswith(("social/", "images/social/", "data/")):
            try: tam = (RAIZ / f).stat().st_size
            except Exception: continue
            if tam > 200_000: cand.append((tam, f))
    cand.sort(reverse=True); hechos = []; ahorro = 0
    reg = leer(DATOS / "webp.json", {"hechos": {}})
    if Image and not os.environ.get("M80_SECO"):
        for tam, f in cand:
            if f in reg["hechos"] or len(hechos) >= 3: continue
            dst = PROP / "imagenes" / (re.sub(r"[^a-zA-Z0-9]+", "-", f.rsplit(".", 1)[0]) + ".webp")
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                Image.open(RAIZ / f).convert("RGBA" if f.lower().endswith(".png") else "RGB").save(dst, "WEBP", quality=82, method=4)
                nt = dst.stat().st_size
                if nt > tam * 0.7: dst.unlink(); reg["hechos"][f] = "sin ahorro"; continue
                reg["hechos"][f] = dict(antes=tam, despues=nt); hechos.append(f); ahorro += tam - nt
            except Exception: reg["hechos"][f] = "error"
    guardar_json(DATOS / "webp.json", reg)
    md("rendimiento/webp.md", "Imágenes pesadas candidatas a WebP", "Los .webp convertidos están en propuestas/imagenes/; sustituir en las páginas con <picture> y conservar el original.", "".join(f"- {f}: {t//1024} KB {'→ convertida' if f in hechos else ''}\n" for t, f in cand[:60]))
    return R(f"{len(cand)} imágenes pesadas; {len(hechos)} convertidas hoy ({ahorro//1024} KB menos)" + ("" if Image else " (Pillow no disponible: solo lista)"), len(cand), len(hechos))


@motor("i31_carga_perezosa", "Carga perezosa", "rendimiento", fase=0, desc="Añade loading=\"lazy\" a las imágenes que no son de portada ni logo en páginas hechas a mano (cambio en vivo, hasta 25 páginas por ejecución).")
def lazy():
    n = 0; imgs = 0
    for p in a_mano():
        if n >= 25: break
        cuenta = [0]

        def sub(m):
            tag = m.group(0); cuenta[0] += 1
            if cuenta[0] <= 2 or "loading=" in tag or "fetchpriority" in tag or re.search(r'(logo|hero|banner|brand)', tag, flags=re.I) or "<noscript" in p.html[max(0, m.start() - 12):m.start()]: return tag
            imgs_c[0] += 1
            return tag[:-1].rstrip("/").rstrip() + ' loading="lazy">' if not tag.endswith("/>") else tag[:-2].rstrip() + ' loading="lazy" />'
        imgs_c = [0]
        nuevo = re.sub(r"<img\b[^>]*>", sub, p.html)
        if imgs_c[0] and cambiar(p.ruta, nuevo, f"loading=lazy en {imgs_c[0]} imágenes", "i31"): n += 1; imgs += imgs_c[0]
    return R(f"{n} páginas con carga perezosa ({imgs} imágenes)", imgs, n)


# ------------------------------------------------------------------ SEGURIDAD, FIABILIDAD, LEGAL, DISEÑO, IA
def _cabeceras(url):
    try:
        r = urllib.request.Request(url, method="GET", headers={"User-Agent": f"{CFG['marca'].replace(' ', '')}-motores80/1.0"})
        with urllib.request.urlopen(r, timeout=12, context=ssl.create_default_context()) as x: return x.status, {k.lower(): v for k, v in x.headers.items()}
    except Exception as e:
        return getattr(e, "code", 0), {}


@motor("i32_cabeceras_cloudflare", "Cabeceras de seguridad", "seguridad", fuente="web pública", frec="semanal", desc="Pide la portada y comprueba las cabeceras de seguridad servidas (HSTS, nosniff, referrer, permisos, frames); propone las reglas para Cloudflare.")
def cabeceras():
    cod, h = _cabeceras(f"https://{dominio()}/")
    if not h: return R(f"no se pudo leer la portada (código {cod})", 0, 0, estado="aviso")
    req = {"strict-transport-security": "max-age=31536000; includeSubDomains", "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "permissions-policy": "camera=(), microphone=(), geolocation=()", "x-frame-options": "SAMEORIGIN"}
    falta = {k: v for k, v in req.items() if k not in h}
    md("seguridad/cabeceras.md", "Cabeceras de seguridad", "Se añaden en Cloudflare (Reglas de transformación > Cabeceras de respuesta); no cuesta nada.", f"Código {cod}. Servidor: {h.get('server','?')}.\n\nFaltan:\n" + "".join(f"- `{k}: {v}`\n" for k, v in falta.items()) or "Todas presentes.\n")
    guardar_json(DATOS / "cabeceras.json", dict(fecha=HOY.isoformat(), faltan=list(falta), presentes=[k for k in req if k in h]))
    return R(f"{len(falta)} cabeceras de seguridad ausentes de {len(req)}", len(falta), 1 if falta else 0)


@motor("i33_pruebas_formularios", "Prueba de formularios", "fiabilidad", fuente="web pública", desc="Comprueba que los destinos de los formularios de alta respondan (solo lectura, sin enviar datos ni tocar pasarelas de pago).")
def pruebas_form():
    destinos = {}
    for p in a_mano():
        for a in re.findall(r"<form\b[^>]*\baction=\"(https?://[^\"]+)\"", p.html):
            if any(x in a for x in ("stripe.com", "paypal", "checkout")): continue
            destinos.setdefault(a, p.ruta)
    res = []
    for a, r in list(destinos.items())[:6]:
        c, _, ms = http(a, 10, "HEAD"); res.append((a, r, c, ms))
    caidos = [x for x in res if x[2] in (0, 404, 410) or x[2] >= 500]
    sin_accion = sum(1 for p in a_mano() if "<form" in p.html and not re.search(r"<form\b[^>]*\baction=", p.html))
    md("fiabilidad/formularios.md", "Prueba de formularios", "Solo lectura.", "".join(f"- {a[:80]} ({r}): código {c}, {ms} ms\n" for a, r, c, ms in res) + f"\nFormularios gestionados por JavaScript (no verificables aquí): {sin_accion} páginas.\n")
    if caidos: accion(1, f"{len(caidos)} destinos de formulario no responden (propuestas/fiabilidad/formularios.md).", venta=True, motor_id="i33")
    return R(f"{len(res)} destinos probados, {len(caidos)} caídos; {sin_accion} con formulario por JavaScript", len(caidos), 1 if caidos else 0, estado="aviso" if caidos else "ok")


TRACK = ("google-analytics.com", "googletagmanager.com", "gtag/js", "connect.facebook.net", "hotjar", "clarity.ms", "analytics.tiktok.com", "pintrest", "s.pinimg.com/ct", "static.ads-twitter", "snap.licdn.com")


@motor("i34_cookies_consentimiento", "Consentimiento de cookies", "legal", desc="Detecta scripts de seguimiento de terceros que se cargan en el HTML sin pasar por un permiso de cookies.")
def cookies_consent():
    L = []
    for p in indexables():
        if es_generada(p.ruta) and len(L) > 40: continue
        srcs = " ".join(s[0] or "" for s in p.p.scripts) + " " + " ".join(re.findall(r"<script[^>]*>(.*?)</script>", p.html, flags=re.S)[:6])[:4000]
        hit = [t for t in TRACK if t in srcs]
        if hit and not re.search(r"consent|cookie-?banner|cookiebanner|gdpr|data-consent", p.html, flags=re.I): L.append((p.ruta, hit))
    md("legal/cookies_consentimiento.md", "Seguimiento sin consentimiento", "Cargar estos scripts solo tras aceptar las cookies.", "".join(f"- {r}: {', '.join(h)}\n" for r, h in L[:150]) or "Ninguna página carga seguimiento de terceros sin consentimiento.\n")
    if L: accion(2, f"{len(L)} páginas cargan seguimiento de terceros sin consentimiento (propuestas/legal/cookies_consentimiento.md).", motor_id="i34")
    return R(f"{len(L)} páginas con seguimiento sin consentimiento", len(L), 1 if L else 0, estado="aviso" if L else "ok")


def _rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    try: return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except Exception: return None


def _lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def contraste(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


@motor("i35_contraste_colores", "Contraste de colores", "diseno", desc="Calcula el contraste (WCAG) entre color de texto y fondo en las reglas CSS que definen ambos, y entre los colores de marca; marca los de menos de 4,5:1.")
def contraste_col():
    css = web_css(); malos = []; tot = 0
    for sel, cuerpo in re.findall(r"([^{}@]+)\{([^{}]*)\}", css):
        c = re.search(r"(?<![-\w])color\s*:\s*(#[0-9a-fA-F]{3,6})\b", cuerpo); b = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{3,6})\b", cuerpo)
        if c and b:
            x, y = _rgb(c.group(1)), _rgb(b.group(1))
            if x and y:
                tot += 1; r = contraste(x, y)
                if r < 4.5: malos.append((sel.strip()[:60], c.group(1), b.group(1), round(r, 2)))
    neg = leer(RAIZ / "yarvis" / "negocio.json", {}); cols = (neg.get("marca") or {}).get("colores", []); par = []
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            x, y = _rgb(a), _rgb(b)
            if x and y: par.append((a, b, round(contraste(x, y), 2)))
    md("diseno/contraste.md", "Contraste de colores", "Mínimo 4,5:1 para texto normal (3:1 para texto grande).", f"Reglas con texto y fondo: {tot}; por debajo de 4,5: {len(malos)}.\n\n" + "".join(f"- `{s}`: {c} sobre {b} = {r}:1\n" for s, c, b, r in malos[:60]) + "\nColores de marca (pares):\n" + "".join(f"- {a} / {b}: {r}:1\n" for a, b, r in par))
    return R(f"{len(malos)} reglas CSS con contraste bajo de {tot}", len(malos), 1 if malos else 0)


BORR_MALOS = ("lorem ipsum", "todo:", "xxx", "[revisar]", "render 3d", "dibujo digital", "stock photo")


@motor("i36_calidad_borradores", "Calidad de borradores IA", "ia", desc="Puntúa cada borrador de propuestas/ (repeticiones, cifras sin fuente, promesas, restos de plantilla) antes de que nadie lo use.")
def calidad_borradores():
    filas = []
    for f in sorted(PROP.rglob("*")):
        if not f.is_file() or f.suffix not in (".md", ".html", ".txt", ".csv") or f.name in ("EVOLUCION.md", "calidad_borradores.md") or f.relative_to(PROP).parts[0] in ("legal", "seguridad"): continue
        try: t = f.read_text(encoding="utf-8", errors="replace")
        except Exception: continue
        lin = [x.strip() for x in t.splitlines() if len(x.strip()) > 25]
        rep = 1 - (len(set(lin)) / len(lin)) if lin else 0
        cifras = len(re.findall(r"\b\d{1,3}(?:[.,]\d+)?\s?%", t)); fuente = bool(re.search(r"fuente|source|según|datos propios|archivos del repositorio|utm_", t, flags=re.I))
        prom = promesas(t); mal = [m for m in BORR_MALOS if m in t.lower()]
        nota = 100 - int(rep * 60) - (15 if cifras > 5 and not fuente else 0) - 30 * min(2, len(prom)) - 10 * len(mal)
        if nota < 80 or prom: filas.append((max(0, nota), str(f.relative_to(PROP)), round(rep, 2), len(prom), mal))
    filas.sort()
    guardar_json(DATOS / "calidad_borradores.json", dict(fecha=HOY.isoformat(), revisar=[dict(nota=a, archivo=b, repeticion=c, promesas=d, restos=e) for a, b, c, d, e in filas]))
    md("calidad_borradores.md", "Calidad de borradores", "Los de nota baja no deben usarse sin revisión humana.", "".join(f"- {b}: nota {a}; repetición {c}; promesas {d}; restos {', '.join(e) or '-'}\n" for a, b, c, d, e in filas[:40]) or "Todos los borradores superan el filtro.\n")
    if any(f[3] for f in filas): accion(1, "Hay borradores con promesas de resultados o rentabilidad (propuestas/calidad_borradores.md): no usar.", motor_id="i36")
    return R(f"{len(filas)} borradores a revisar", len(filas), 1 if filas else 0, estado="aviso" if any(f[3] for f in filas) else "ok")


@motor("i37_motores_sin_uso", "Motores sin consumidores", "mejora", fase=2, desc="Detecta motores sin ningún hallazgo ni acción en 7 o más ejecuciones y carpetas de propuestas que ningún informe menciona.")
def sin_uso():
    hist = leer(DATOS / "historial.json", {}); mudos = []
    for mid, h in hist.items():
        if len(h) >= 7 and all(x["h"] == 0 and x["a"] == 0 for x in h[-7:]): mudos.append(mid)
    docs = ""
    for f in ("INFORME_AL_DIRECTOR.md", "MOTORES.md", "README.md"):
        if (RAIZ / f).exists(): docs += (RAIZ / f).read_text(encoding="utf-8", errors="replace")
    sin_ref = [d.name for d in PROP.iterdir() if d.is_dir() and d.name + "/" not in docs]
    tx = md_cab("Motores sin consumidores", "Propone, no apaga nada.") + ("Motores sin aporte en 7+ ejecuciones: " + ", ".join(mudos[:30]) + "\n\n" if mudos else "Sin motores mudos aún (hace falta historial de 7 días).\n\n") + ("Carpetas de propuestas sin mención en informes: " + ", ".join(sin_ref) + "\n" if sin_ref else "")
    escribir(PROP / "mejora" / "sin_uso.md", tx)
    return R(f"{len(mudos)} motores mudos; {len(sin_ref)} carpetas de propuestas sin mención", len(mudos) + len(sin_ref), 1 if mudos else 0)
