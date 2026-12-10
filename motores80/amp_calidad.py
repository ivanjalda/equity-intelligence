# -*- coding: utf-8 -*-
"""Ola 150 · confianza, calidad y control del propio sistema: avisos y promesas, fuentes y fechas, accesibilidad, rendimiento,
seguimiento de propuestas y presupuesto de tiempo. Los cambios en vivo son solo atributos seguros e idempotentes."""
import hashlib, json, re
from datetime import date, datetime
from amp_util import *
from nucleo import *
import ventas_seo

PRESUPUESTO_MIN = 20


# ------------------------------------------------------------------ control del sistema
@motor("n24_seguimiento_propuestas", "Seguimiento de propuestas aplicadas", "mejora", fase=2, desc="Comprueba si cada borrador de página de propuestas/landings ya existe en la web o su búsqueda ya está cubierta, y marca los que se pueden retirar.")
def seguimiento():
    estado = []; ps = indexables()
    for f in sorted((PROP / "landings").glob("*.html")) if (PROP / "landings").exists() else []:
        slug = f.stem; aplicada = existe(slug + ".html") or existe(f"en/{slug}.html")
        k = slug.replace("-", " "); cub = max((ventas_seo._cubre(p, k) for p in ps), default=0)
        estado.append(dict(borrador=f.name, estado="aplicada" if aplicada else ("cubierta por otra página" if cub >= 0.75 else "pendiente"), cobertura=round(cub, 2)))
    guardar_json(DATOS / "propuestas_estado.json", dict(fecha=HOY.isoformat(), landings=estado))
    pend = [e for e in estado if e["estado"] == "pendiente"]
    md("mejora/seguimiento.md", "Seguimiento de propuestas de páginas", "No se borra nada solo; el director decide.", "".join(f"- {e['borrador']}: {e['estado']} (cobertura {int(e['cobertura']*100)} %)\n" for e in estado) or "Sin borradores de página.\n")
    return R(f"{len(pend)} borradores pendientes, {len(estado)-len(pend)} ya cubiertos o aplicados", len(pend), 0)


@motor("n25_antiguedad_propuestas", "Propuestas que envejecen", "mejora", fase=2, desc="Mide los días que lleva cada archivo de propuesta sin tocarse y avisa de las de ventas que llevan más de 14 días sin acción.")
def antiguedad():
    t = tiempo_git("propuestas"); viejas = []
    for f, (a, b) in t.items():
        if f.endswith(("EVOLUCION.md",)) or not (RAIZ / f).exists(): continue
        try: dias = (HOY - date.fromisoformat(a)).days
        except Exception: continue
        if dias > 14: viejas.append((dias, f))
    viejas.sort(reverse=True)
    md("mejora/antiguedad.md", "Propuestas con más de 14 días", "Un archivo viejo que se sigue regenerando indica que nadie lo ha aplicado.", "".join(f"- {d} días · {f}\n" for d, f in viejas[:60]) or "Ninguna propuesta supera los 14 días.\n")
    ven = [x for x in viejas if any(k in x[1] for k in ("cro/", "seo/", "email/", "social/", "landings/"))]
    if ven: accion(4, f"{len(ven)} propuestas de ventas sin aplicar desde hace más de 14 días (más antigua: {ven[0][1]}).", venta=True, motor_id="n25")
    return R(f"{len(viejas)} propuestas con más de 14 días", len(viejas), 1 if ven else 0)


@motor("n26_presupuesto_tiempo", "Presupuesto de tiempo diario", "coste", fase=3, desc="Suma el tiempo de cada motor, lo compara con el presupuesto de 20 minutos al día y propone qué pasar a semanal si se acerca al límite.")
def presupuesto():
    hist = leer(DATOS / "historial.json", {}); tot = 0; filas = []
    for mid, h in hist.items():
        if h:
            ms = sum(x["ms"] for x in h[-7:]) / len(h[-7:]); tot += ms; filas.append((ms, mid))
    filas.sort(reverse=True); seg = tot / 1000
    est = leer(DATOS / "estado.json", {})
    guardar_json(DATOS / "presupuesto.json", dict(fecha=HOY.isoformat(), segundos_motores_media=round(seg, 1), segundos_ultima=est.get("segundos"), presupuesto_min=PRESUPUESTO_MIN, mas_lentos=[dict(motor=m, ms=int(ms)) for ms, m in filas[:8]]))
    uso = seg / (PRESUPUESTO_MIN * 60)
    md("coste/presupuesto_tiempo.md", "Presupuesto de tiempo", "Informativo.", f"Suma media de motores (7 días): {seg:.0f} s de {PRESUPUESTO_MIN * 60} s ({uso*100:.0f} %).\n\nMás lentos:\n" + "".join(f"- {m}: {ms/1000:.1f} s\n" for ms, m in filas[:8]) + ("\nSi pasa del 60 %: convertir a semanal los más lentos que no vendan.\n" if uso > 0.6 else ""))
    return R(f"{seg:.0f} s de motores al día ({uso*100:.0f} % del presupuesto de {PRESUPUESTO_MIN} min)", len(filas), 1 if uso > 0.6 else 0, estado="aviso" if uso > 0.6 else "ok")


@motor("n45_pdf_de_pago_guardia", "Guardia de PDF de pago", "seguridad", desc="Vigila que no haya PDF ni archivos de producto de pago en la rama principal pública fuera de la lista permitida (los productos de pago se venden en plataformas, no se publican).")
def guardia_pdf():
    perm = tuple(CFG.get("pdf_permitidos", []))
    todos = []
    for d, ds, fs in os.walk(RAIZ):
        ds[:] = [x for x in ds if x not in (".git", "node_modules")]
        for f in fs:
            if f.lower().endswith((".pdf", ".epub", ".mobi", ".zip")): todos.append(os.path.relpath(os.path.join(d, f), RAIZ).replace(os.sep, "/"))
    fuera = [f for f in todos if not f.startswith(perm)] if perm else todos
    sospe = [f for f in fuera if re.search(r"premium|pago|paid|producto|pack|curso|course|ebook", f.lower())]
    md("seguridad/pdf_pago.md", "Guardia de PDF de pago", "Un PDF de pago publicado en un repositorio público lo puede descargar cualquiera.", f"Archivos de libro/PDF/zip: {len(todos)}; fuera de la lista permitida: {len(fuera)}; con nombre de producto de pago: {len(sospe)}.\n\n" + "".join(f"- {f}\n" for f in fuera[:50]))
    if sospe: accion(1, f"{len(sospe)} archivos con nombre de producto de pago en la rama principal pública: {sospe[0]}.", motor_id="n45", dueno=True)
    return R(f"{len(fuera)} PDF/libros fuera de la lista permitida, {len(sospe)} sospechosos de ser de pago", len(sospe), 1 if sospe else 0, estado="aviso" if sospe else "ok")


# ------------------------------------------------------------------ confianza y cumplimiento
@motor("n27_riesgo_resenas_inventadas", "Reseñas estructuradas sin respaldo", "seo", desc="Detecta JSON-LD con valoraciones (aggregateRating, Review) cuyo texto visible no muestra opiniones reales; Google lo penaliza y es engañoso.")
def resenas_riesgo():
    mal = []; con = 0
    for p in indexables():
        j = " ".join(p.ld)
        if re.search(r'aggregateRating|"Review"|ratingValue', j):
            con += 1
            if not re.search(r"reseña|opini[oó]n|review|testimonial|valoraci[oó]n", p.texto, flags=re.I): mal.append(p.ruta)
    if mal: accion(1, f"{len(mal)} páginas con valoraciones en datos estructurados sin opiniones visibles ({mal[0]}).", motor_id="n27")
    md("seo/resenas_riesgo.md", "Valoraciones en datos estructurados", "Quitar el marcado si no hay opiniones reales visibles.", f"{con} páginas con marcado de valoraciones; {len(mal)} sin opiniones visibles.\n\n" + "".join(f"- {r}\n" for r in mal[:60]))
    return R(f"{con} páginas con valoraciones estructuradas, {len(mal)} sin respaldo visible", len(mal), 1 if mal else 0, estado="aviso" if mal else "ok")


@motor("n28_promesas_rentabilidad", "Promesas de resultados o rentabilidad", "legal", desc="Busca en el texto de todas las páginas frases de promesa (rentabilidad o resultados garantizados, sin riesgo) que no estén negadas, y las lista para corregir.")
def promesas_pag():
    L = []
    for p in indexables():
        pr = promesas(p.texto)
        if pr: L.append((p.ruta, pr[0][0], pr[0][1]))
    md("legal/promesas.md", "Promesas de resultados o rentabilidad", "Ninguna página debe prometer resultados ni rentabilidad; reescribir con tono informativo y aviso de riesgo.", "".join(f"- {r}: «{f}» … «{c}»\n" for r, f, c in L[:100]) or "Ninguna promesa detectada.\n")
    if L: accion(1, f"{len(L)} páginas con posibles promesas de resultados o rentabilidad (propuestas/legal/promesas.md).", motor_id="n28", dueno=True)
    return R(f"{len(L)} páginas con posibles promesas", len(L), 1 if L else 0, estado="aviso" if L else "ok")


@motor("n29_aviso_por_pagina", "Aviso en cada página sensible", "legal", desc="Comprueba que cada página que habla de valoración, dosis o decisiones de compra incluya el aviso obligatorio de la marca (no es asesoramiento, no sustituye al médico).")
def aviso_pagina():
    trig = re.compile(CFG.get("paginas_con_aviso", r"$^"), flags=re.I); obl = [w.lower() for w in CFG.get("avisos_pagina", CFG.get("avisos_obligatorios", []))]
    sin = []; tot = 0
    for p in indexables():
        if p.palabras < 60 or not trig.search(p.texto): continue
        tot += 1
        if not any(w in p.texto.lower() or w in p.html.lower() for w in obl): sin.append(p.ruta)
    md("legal/aviso_por_pagina.md", "Páginas sensibles sin aviso", "El texto legal lo fija el responsable de Legal (SPICA); aquí solo se detecta.", f"{tot} páginas sensibles; {len(sin)} sin el aviso ({', '.join(obl)}).\n\n" + agrupar(sin))
    if sin: accion(2, f"{len(sin)} páginas sensibles sin aviso obligatorio (propuestas/legal/aviso_por_pagina.md).", motor_id="n29")
    return R(f"{len(sin)} páginas sensibles sin aviso de {tot}", len(sin), 1 if sin else 0, estado="aviso" if sin else "ok")


@motor("n30_fecha_visible", "Fecha de actualización visible", "contenido", desc="Comprueba que las guías y páginas de datos muestren una fecha de actualización (visible y en datos estructurados): genera confianza y es señal de frescura.")
def fecha_visible():
    sin = []
    for p in contenido(300):
        j = " ".join(p.ld)
        tiene = "dateModified" in j or "datePublished" in j or "<time" in p.html or re.search(r"(actualizad|updated|revisad|reviewed|datos a fecha|as of|última)\s*[:.]?\s*\S*\s*\d", p.texto, flags=re.I) or re.search(r"\b20\d\d-\d\d-\d\d\b", p.texto)
        if not tiene: sin.append(p.ruta)
    md("contenido/fecha_visible.md", "Páginas sin fecha visible", "Añadir «Actualizado: fecha» y dateModified en el JSON-LD.", f"{len(sin)} páginas sin fecha.\n\n" + agrupar(sin))
    return R(f"{len(sin)} páginas con contenido sin fecha de actualización", len(sin), 1 if sin else 0)


@motor("n31_fuentes_citadas", "Fuentes citadas", "contenido", desc="Marca las páginas con muchos datos numéricos y ningún enlace externo a una fuente; citar la fuente es base de la confianza y del posicionamiento.")
def fuentes():
    sin = []
    for p in contenido(500):
        nums = len(re.findall(r"\b\d+[.,]?\d*\s?(?:%|mg|g|kg|g/kg|kcal|\$|€|millones|billion|million)", p.texto))
        ext = [h for h, _ in p.links if h.startswith("http") and dominio() not in h]
        if nums >= 8 and not ext: sin.append((p.ruta, nums))
    md("contenido/fuentes.md", "Datos sin fuente enlazada", "Añadir enlace a la fuente primaria (estudio, organismo, SEC...).", "".join(f"- {r}: {n} cifras y 0 enlaces externos\n" for r, n in sin[:100]) or "Todas las páginas con cifras enlazan fuentes.\n")
    return R(f"{len(sin)} páginas con cifras y sin fuente enlazada", len(sin), 1 if sin else 0)


@motor("n32_autoria_visible", "Autoría y revisión visibles", "contenido", frec="semanal", desc="Comprueba si las guías indican quién las escribe o revisa; la autoría real es una señal de confianza (no se inventan nombres ni credenciales).")
def autoria():
    con = 0; sin = []
    for p in contenido(500):
        j = " ".join(p.ld)
        if '"author"' in j or p.p.meta.get("author") or re.search(r"\b(por|autor|by|reviewed by|revisado por|escrito por)\b\s*[:.]?\s*[A-ZÁÉÍÓÚ]", p.texto): con += 1
        else: sin.append(p.ruta)
    md("contenido/autoria.md", "Autoría visible", "El dueño debe confirmar nombre y credenciales reales antes de publicarlos; este motor no los inventa.", f"{con} páginas con autoría; {len(sin)} sin ella.\n\nPlantilla: «Escrito por [nombre real], [credencial real verificable]. Revisado el [fecha].»\n\n" + agrupar(sin))
    return R(f"{len(sin)} guías sin autoría visible de {con+len(sin)}", len(sin), 1 if sin else 0)


# ------------------------------------------------------------------ accesibilidad, SEO técnico, rendimiento
@motor("n38_alt_calidad", "Calidad del texto alternativo", "accesibilidad", desc="Revisa los textos alt existentes: vacíos en imágenes de contenido, nombres de archivo, palabras vacías («imagen») y repetidos en muchas imágenes.")
def alt_calidad():
    mal = []; rep = Counter()
    for p in a_mano():
        for i in p.imgs:
            alt = (i.get("alt") or "").strip(); src = (i.get("src") or "").lower()
            if alt: rep[alt.lower()] += 1
            if "alt" not in i: continue
            if not alt and not any(k in src for k in ("pixel", "spacer", "icon")) and i.get("role") != "presentation": mal.append((p.ruta, src[-40:], "alt vacío en imagen de contenido"))
            elif alt.lower() in ("imagen", "image", "foto", "photo", "img", "picture", "logo") or re.match(r"^[\w-]+\.(png|jpe?g|webp|svg)$", alt.lower()): mal.append((p.ruta, alt, "alt genérico o nombre de archivo"))
    dup = [(a, n) for a, n in rep.items() if n >= 8]
    md("accesibilidad/alt_calidad.md", "Calidad del texto alternativo", "Describir lo que muestra la imagen en una frase.", "".join(f"- {r}: «{a}» ({m})\n" for r, a, m in mal[:100]) + "\nAlt repetidos 8+ veces: " + ", ".join(f"«{a}» x{n}" for a, n in dup[:10]) + "\n")
    return R(f"{len(mal)} imágenes con alt pobre y {len(dup)} alt repetidos en exceso", len(mal) + len(dup), 1 if mal else 0)


@motor("n39_meta_desc_duplicadas", "Meta descripciones duplicadas", "seo", desc="Encuentra páginas que comparten la misma meta descripción (Google las ignora y muestra un fragmento al azar) y agrupa las repetidas.")
def meta_dup():
    g = defaultdict(list)
    for p in indexables():
        if p.desc and len(p.desc) > 30: g[p.desc.strip().lower()].append(p.ruta)
    dup = {d: r for d, r in g.items() if len(r) >= 2}; filas = sorted(dup.items(), key=lambda kv: -len(kv[1]))
    md("seo/meta_duplicadas.md", "Meta descripciones duplicadas", "Escribir una descripción única por página (120-155 caracteres).", f"{sum(len(v) for v in dup.values())} páginas comparten {len(dup)} descripciones.\n\n" + "".join(f"- «{d[:90]}» → {len(r)} páginas (p. ej. {', '.join(r[:2])})\n" for d, r in filas[:50]))
    return R(f"{len(dup)} descripciones repetidas en {sum(len(v) for v in dup.values())} páginas", len(dup), 1 if dup else 0)


@motor("n42_img_dimensiones", "Imágenes con tamaño declarado", "rendimiento", fase=0, desc="Añade en vivo width y height a las imágenes locales que no los tienen, solo si el CSS ya fuerza height:auto (así no se deforman); evita saltos de diseño.")
def img_dimensiones():
    css = web_css(); seguro_css = bool(re.search(r"img[^{}]*\{[^{}]*height\s*:\s*auto", css, flags=re.I))
    n = 0; falta = 0
    for p in a_mano():
        pend = [i for i in p.imgs if i.get("src") and not (i.get("width") and i.get("height")) and not i.get("style") and ruta_local(p, i["src"])]
        if not pend: continue
        falta += len(pend)
        if not seguro_css or n >= 20: continue
        cnt = [0]
        def sub(m):
            tag = m.group(0)
            if re.search(r"\b(width|height)=", tag) or "style=" in tag: return tag
            s = re.search(r'\bsrc="([^"]+)"', tag)
            if not s: return tag
            loc = ruta_local(p, s.group(1)); d = img_dims(RAIZ / loc) if loc else None
            if not d: return tag
            cnt[0] += 1
            return tag.replace("<img", f'<img width="{d[0]}" height="{d[1]}"', 1)
        nuevo = re.sub(r"<img\b[^>]*>", sub, p.html)
        if cnt[0] and cambiar(p.ruta, nuevo, f"width/height en {cnt[0]} imágenes", "n42"): n += 1
    if not seguro_css and falta: md("rendimiento/img_dimensiones.md", "Imágenes sin tamaño", "No se aplica en vivo porque el CSS no garantiza height:auto en las imágenes (se deformarían).", f"{falta} imágenes locales sin width/height.\n")
    return R(f"{falta} imágenes sin tamaño; {n} páginas corregidas hoy" + ("" if seguro_css else " (CSS sin height:auto: solo propuesta)"), falta, n)


@motor("n43_noopener", "Enlaces externos seguros", "seguridad", fase=0, desc="Añade en vivo rel=\"noopener noreferrer\" a los enlaces target=\"_blank\" que no lo tienen (evita que la página abierta controle la tuya).")
def noopener():
    n = 0; enl = 0
    for p in a_mano():
        if n >= 40: break
        c = [0]
        def sub(m):
            tag = m.group(0)
            if 'target="_blank"' not in tag or "noopener" in tag: return tag
            c[0] += 1
            if re.search(r'\brel="', tag): return re.sub(r'\brel="([^"]*)"', lambda r: 'rel="' + " ".join(dict.fromkeys((r.group(1) + " noopener noreferrer").split())) + '"', tag, count=1)
            return tag[:-1] + ' rel="noopener noreferrer">'
        nuevo = re.sub(r"<a\b[^>]*>", sub, p.html)
        if c[0] and cambiar(p.ruta, nuevo, f"rel=noopener en {c[0]} enlaces", "n43"): n += 1; enl += c[0]
    return R(f"{enl} enlaces protegidos en {n} páginas", enl, n)


@motor("n46_profundidad_rastreo", "Profundidad de rastreo", "seo", desc="Calcula cuántos clics hay desde la portada hasta cada página y lista las que están a más de 3 clics o son inalcanzables (Google las rastrea menos).")
def profundidad():
    g = enlaces_internos(); dist = {}; cola = []
    for r in ("index.html", "en/index.html"):
        if r in g: dist[r] = 0; cola.append(r)
    while cola:
        x = cola.pop(0)
        for y in g.get(x, ()):
            if y not in dist: dist[y] = dist[x] + 1; cola.append(y)
    ps = indexables(); lejos = [p.ruta for p in ps if dist.get(p.ruta, 99) > 3 and dist.get(p.ruta, 99) < 99]; fuera = [p.ruta for p in ps if p.ruta not in dist]
    guardar_json(DATOS / "profundidad.json", dict(maximo=max(dist.values(), default=0), lejos=len(lejos), inalcanzables=len(fuera), ejemplos_lejos=lejos[:30], ejemplos_inalcanzables=fuera[:30]))
    md("seo/profundidad.md", "Profundidad de rastreo", "Enlazar desde índices o desde la portada las páginas profundas.", f"Páginas a más de 3 clics: {len(lejos)}. Inalcanzables desde la portada: {len(fuera)}.\n\nA más de 3 clics:\n" + agrupar(lejos, 15) + "\n\nInalcanzables:\n" + agrupar(fuera, 15))
    return R(f"{len(lejos)} páginas a más de 3 clics y {len(fuera)} inalcanzables desde la portada", len(lejos) + len(fuera), 1 if (lejos or fuera) else 0)
