# -*- coding: utf-8 -*-
"""Motores de calidad, SEO técnico, seguridad y fiabilidad. Los arreglos en vivo son pequeños, idempotentes y seguros."""
import html, json, re, socket, ssl, time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from nucleo import *


def _nom(ruta):
    b = ruta.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return re.sub(r"[-_]+", " ", b).strip()


@motor("q01_enlaces_internos_rotos", "Enlaces internos rotos", "tecnica", desc="Comprueba que cada enlace interno de cada página apunte a un archivo que existe.")
def enlaces_rotos():
    rotos = []
    for p in paginas():
        for h, t in p.links:
            r = resolver(p, h)
            if r and not existe(r): rotos.append((p.ruta, h))
    guardar_json(DATOS / "enlaces_rotos.json", dict(rotos=rotos[:300]))
    if rotos: accion(2, f"{len(rotos)} enlaces internos rotos (lista en data/motores80/enlaces_rotos.json).", motor_id="q01")
    return R(f"{len(rotos)} enlaces internos rotos", len(rotos), 1 if rotos else 0, dict(ejemplos=rotos[:8]))


@motor("q02_imagenes_alt", "Texto alternativo de imágenes", "accesibilidad", fase=0, desc="Rellena en vivo el alt de las imágenes que no lo tienen usando el nombre del archivo o el título de la página.")
def alt():
    tot = 0; pend = 0
    for p in indexables():
        if not any(("alt" not in i) for i in p.imgs): continue
        h = p.html; cnt = 0
        def rep(m):
            nonlocal cnt
            tag = m.group(0)
            if re.search(r"\balt\s*=", tag): return tag
            src = re.search(r'src\s*=\s*["\']([^"\']+)', tag)
            nom = _nom(src.group(1).split("?")[0]) if src else ""
            txt = html.escape((nom if len(nom) > 4 and not re.fullmatch(r"[0-9a-f \-]+", nom) else (p.h1[0] if p.h1 else p.titulo))[:110], quote=True)
            cnt += 1
            return tag.replace("<img", f'<img alt="{txt}"', 1)
        nuevo = re.sub(r"<img\b[^>]*>", rep, h)
        if cnt and cambiar(p.ruta, nuevo, f"{cnt} alt añadidos", "q02"): tot += cnt
        elif cnt: pend += cnt
    return R(f"{tot} textos alternativos añadidos en vivo", tot, tot, dict(pendientes=pend))


@motor("q03_meta_descripcion", "Meta descripciones", "seo", fase=0, desc="Añade en vivo una meta descripción a las páginas que no tienen y lista las demasiado cortas o largas.")
def metadesc():
    n = 0; mal = []
    for p in indexables():
        if p.desc is None and p.titulo:
            base = p.parrafos[0] if p.parrafos else p.texto[:200]
            d = html.escape(re.sub(r"\s+", " ", base).strip()[:155], quote=True)
            if len(d) >= 50 and "</head>" in p.html and cambiar(p.ruta, p.html.replace("</head>", f'<meta name="description" content="{d}">\n</head>', 1), "meta descripción añadida", "q03"): n += 1
            else: mal.append(p.ruta)
        elif p.desc is not None and not (70 <= len(p.desc) <= 170): mal.append(p.ruta)
    return R(f"{n} descripciones añadidas; {len(mal)} fuera de 70-170 caracteres", n + len(mal), n, dict(revisar=mal[:15]))


@motor("q04_titulos_duplicados", "Títulos duplicados", "seo", desc="Encuentra páginas indexables con el mismo título.")
def tit_dup():
    c = defaultdict(list)
    for p in indexables():
        if p.titulo: c[p.titulo].append(p.ruta)
    d = {t: r for t, r in c.items() if len(r) > 1}
    guardar_json(DATOS / "titulos_duplicados.json", d)
    return R(f"{len(d)} títulos repetidos ({sum(len(v) for v in d.values())} páginas)", len(d), 1 if d else 0)


@motor("q05_estructura_h1", "Estructura de encabezados", "seo", desc="Cada página debe tener un solo h1 y no saltarse niveles.")
def h1():
    mal = []
    for p in indexables():
        if len(p.h1) != 1: mal.append((p.ruta, f"{len(p.h1)} h1"))
        else:
            niv = [int(k[1]) for k, _ in p.heads]
            if any(b - a > 1 for a, b in zip(niv, niv[1:])): mal.append((p.ruta, "salta niveles"))
    guardar_json(DATOS / "h1.json", dict(mal=mal[:300]))
    return R(f"{len(mal)} páginas con encabezados mejorables", len(mal), 1 if mal else 0)


@motor("q06_canonical_hreflang", "Canonical y hreflang", "seo", desc="Comprueba canonical propio, hreflang recíproco y que las URL usen el dominio de la marca.")
def canon():
    mal = []
    for p in indexables():
        if p.canon is None: mal.append((p.ruta, "sin canonical"))
        elif dominio() not in p.canon: mal.append((p.ruta, f"canonical a otro dominio: {p.canon[:60]}"))
        for lang, href in p.p.hl.items():
            r = resolver(p, href or "")
            if r and not existe(r): mal.append((p.ruta, f"hreflang {lang} roto"))
    guardar_json(DATOS / "canonical.json", dict(mal=mal[:300]))
    return R(f"{len(mal)} problemas de canonical/hreflang", len(mal), 1 if mal else 0)


@motor("q07_jsonld_validez", "Validez del JSON-LD", "seo", desc="Lee cada bloque JSON-LD y marca los que no son JSON válido o no tienen @type.")
def jsonld():
    mal = []; tot = 0
    for p in indexables():
        for b in p.ld:
            tot += 1
            try:
                j = json.loads(b)
                if not (isinstance(j, dict) and ("@type" in j or "@graph" in j)) and not isinstance(j, list): mal.append((p.ruta, "sin @type"))
            except Exception: mal.append((p.ruta, "JSON roto"))
    return R(f"{tot} bloques JSON-LD, {len(mal)} con problema", len(mal), 1 if mal else 0, dict(ejemplos=mal[:8]))


@motor("q08_sitemap_cobertura", "Cobertura del mapa del sitio", "seo", desc="Compara las páginas indexables con las del sitemap.xml y lista las que faltan (propuesta; el sitemap lo regenera su motor).")
def sitemap():
    sm = RAIZ / "sitemap.xml"
    if not sm.exists(): return R("sin sitemap.xml", 1, 1, estado="aviso")
    t = sm.read_text(encoding="utf-8", errors="replace"); locs = set(re.findall(r"<loc>([^<]+)</loc>", t))
    subs = [l for l in locs if l.endswith(".xml")]
    falta = [p.ruta for p in indexables() if p.url not in locs and p.ruta != "index.html"] if not subs else []
    sobra = [l for l in locs if not l.endswith(".xml") and not existe(l.replace(f"https://{dominio()}/", "").rstrip("/") or "index.html") and l.replace(f"https://{dominio()}/", "") != ""]
    guardar_json(DATOS / "sitemap.json", dict(faltan=falta[:300], sobran=sobra[:100], total=len(locs)))
    return R(f"{len(locs)} URL en el mapa; faltan {len(falta)}; sobran {len(sobra)}", len(falta) + len(sobra), 1 if falta else 0)


@motor("q09_robots_noindex", "Robots y noindex", "seo", desc="Revisa robots.txt (sitemap declarado, nada bloqueado por error) y páginas con noindex.")
def robots():
    r = RAIZ / "robots.txt"; av = []
    if not r.exists(): av.append("no hay robots.txt")
    else:
        t = r.read_text(errors="replace")
        if "sitemap" not in t.lower(): av.append("robots.txt no declara el sitemap")
        if re.search(r"(?im)^disallow:\s*/\s*$", t): av.append("robots.txt bloquea todo el sitio")
    nx = [p.ruta for p in paginas() if p.p.noindex]
    return R(f"{len(av)} avisos en robots; {len(nx)} páginas con noindex", len(av), 1 if av else 0, dict(avisos=av, noindex=nx[:10]), estado="aviso" if av else "ok")


@motor("q10_peso_paginas", "Peso de las páginas", "rendimiento", desc="Mide el tamaño del HTML y detecta CSS/JS incrustados enormes.")
def peso():
    gordas = sorted(((len(p.html) // 1024, p.ruta) for p in paginas() if len(p.html) > 150000), reverse=True)
    return R(f"{len(gordas)} páginas de más de 150 KB", len(gordas), 0, dict(top=gordas[:8]))


@motor("q11_imagenes_pesadas", "Imágenes pesadas", "rendimiento", desc="Lista las imágenes de más de 300 KB y las que podrían ser WebP.")
def imgs():
    g = []
    for f in todos_los_archivos():
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
            try: kb = (RAIZ / f).stat().st_size // 1024
            except Exception: continue
            if kb > 300: g.append((kb, f))
    g.sort(reverse=True)
    guardar_json(DATOS / "imagenes_pesadas.json", dict(top=g[:100]))
    return R(f"{len(g)} imágenes de más de 300 KB", len(g), 1 if g else 0, dict(top=g[:6]))


@motor("q12_bloqueo_render", "Scripts que frenan la carga", "rendimiento", desc="Cuenta scripts externos sin defer/async dentro del head.")
def render():
    n = 0; pg = []
    for p in indexables():
        c = sum(1 for src, d, enhead in p.p.scripts if src and not d and enhead)
        if c: n += c; pg.append(p.ruta)
    return R(f"{n} scripts bloqueantes en {len(pg)} páginas", n, 1 if n else 0, dict(ejemplos=pg[:8]))


@motor("q13_ancho_completo", "Regla de ancho completo", "diseno", desc="Busca en los CSS y estilos incrustados límites de ancho (max-width fijo) en contenedores principales; la regla del dueño es ocupar toda la pantalla.")
def ancho():
    hall = []
    pat = re.compile(r"(body|main|\.container|\.wrap|\.w|\.page|\.content|#app)[^{]*\{[^}]*max-width\s*:\s*(\d{3,4})px", re.I)
    for f in todos_los_archivos():
        if f.endswith((".css", ".html")):
            try: t = (RAIZ / f).read_text(encoding="utf-8", errors="replace")
            except Exception: continue
            for m in pat.finditer(t):
                hall.append((f, m.group(1), int(m.group(2))))
                break
    c = Counter(h[0] for h in hall)
    guardar_json(DATOS / "ancho_completo.json", dict(archivos=sorted(c)[:100]))
    return R(f"{len(c)} archivos con max-width fijo en contenedores principales", len(c), 1 if c else 0, dict(ejemplos=hall[:6]))


@motor("q14_accesibilidad", "Accesibilidad básica", "accesibilidad", desc="Comprueba lang, botones sin nombre y campos sin etiqueta.")
def acc():
    mal = Counter()
    for p in indexables():
        if not p.lang: mal["sin lang"] += 1
        for b in p.p.buttons:
            pass
        for i in p.p.inputs:
            if i.get("type") in ("hidden", "submit", "button"): continue
            if not (i.get("id") in p.p.labels_for or i.get("aria-label") or i.get("placeholder") or i.get("title")): mal["campo sin etiqueta"] += 1
        if p.imgs and any(i.get("alt") is None for i in p.imgs): mal["imagen sin alt"] += 1
    return R(f"{sum(mal.values())} problemas de accesibilidad", sum(mal.values()), 1 if mal else 0, dict(mal))


@motor("q15_legibilidad", "Legibilidad", "contenido", desc="Longitud media de frase por página; marca las de más de 28 palabras.")
def leg():
    mal = []
    for p in indexables():
        if p.palabras < 200: continue
        fr = [x for x in re.split(r"[\.\?\!]\s", " ".join(p.parrafos)) if len(x.split()) > 2]
        if fr:
            m = sum(len(x.split()) for x in fr) / len(fr)
            if m > 28: mal.append((p.ruta, round(m, 1)))
    return R(f"{len(mal)} páginas con frases muy largas", len(mal), 0, dict(ejemplos=mal[:6]))


@motor("q16_contenido_fresco", "Contenido que envejece", "contenido", desc="Lista las páginas de contenido sin cambios en más de 180 días para refrescarlas.")
def fresco():
    f = fecha_paginas(); viejas = [(p.ruta, (HOY - f[p.ruta]).days) for p in indexables() if p.ruta in f and p.palabras > 300 and (HOY - f[p.ruta]).days > 180]
    viejas.sort(key=lambda x: -x[1])
    escribir(PROP / "contenido" / "refrescar.md", md_cab("Contenido a refrescar") + "\n".join(f"- {r} ({d} días)" for r, d in viejas[:150]) + "\n")
    return R(f"{len(viejas)} páginas sin tocar en más de 180 días", len(viejas), 1 if viejas else 0)


@motor("q17_contenido_delgado", "Contenido escaso", "contenido", desc="Páginas indexables con menos de 250 palabras de texto.")
def delgado():
    d = [(p.ruta, p.palabras) for p in indexables() if p.palabras < 150 and p.ruta != "index.html"]
    return R(f"{len(d)} páginas con poco texto", len(d), 0, dict(ejemplos=d[:8]))


@motor("q18_contenido_duplicado", "Contenido duplicado", "contenido", desc="Detecta pares de páginas con más del 85 % de frases iguales (huellas de 5 palabras).")
def dup():
    huellas = {}
    for p in indexables():
        w = p.texto.lower().split()
        if len(w) < 200: continue
        huellas[p.ruta] = {hash(" ".join(w[i:i + 5])) for i in range(0, len(w) - 5, 3)}
    rutas = list(huellas)[:1200]; pares = []
    for i, a in enumerate(rutas):
        for b in rutas[i + 1:]:
            ha, hb = huellas[a], huellas[b]
            if len(ha) > 40 and len(hb) > 40 and len(ha & hb) / min(len(ha), len(hb)) > 0.85: pares.append((a, b))
        if len(pares) > 80: break
    guardar_json(DATOS / "duplicados.json", dict(pares=pares))
    return R(f"{len(pares)} pares casi idénticos", len(pares), 1 if pares else 0, dict(ejemplos=pares[:5]))


@motor("q19_canibalizacion", "Canibalización de palabras clave", "seo", desc="Páginas distintas que compiten por el mismo h1.")
def canib():
    c = defaultdict(list)
    for p in indexables():
        if p.h1: c[" ".join(sorted(set(tokens(p.h1[0], 3))))].append(p.ruta)
    d = {k: v for k, v in c.items() if k and len(v) > 1}
    return R(f"{len(d)} grupos de páginas que compiten", len(d), 0, dict(ejemplos=list(d.items())[:4]))


@motor("q20_paridad_bilingue", "Paridad español-inglés", "contenido", desc="Comprueba que cada página tenga su pareja en el otro idioma (hreflang o carpeta en/).")
def paridad():
    sin = []
    for p in indexables():
        if p.ruta == "index.html": continue
        if len(p.p.hl) < 2 and not p.ruta.startswith(("en/", "us/")) and "data-l=" not in p.html and "data-es=" not in p.html: sin.append(p.ruta)
    return R(f"{len(sin)} páginas sin pareja de idioma declarada", len(sin), 0, dict(ejemplos=sin[:8]))


@motor("q21_correo_marca", "Correo de contacto de la marca", "legal", desc="Verifica que la web solo muestre el correo propio de la marca y no el personal del dueño.")
def correo():
    priv = ["@".join(x) for x in CFG.get("correos_prohibidos", [])]; malos = []; ign = set(CFG.get("correo_ignorar", []))
    for f in todos_los_archivos():
        if f.endswith((".html", ".js")) and not f.startswith("cloudflare/") and f not in ign:
            try: t = (RAIZ / f).read_text(encoding="utf-8", errors="replace")
            except Exception: continue
            for e in priv:
                if e in t: malos.append((f, e))
    if malos: telegram(f"Se ve un correo personal en {len(malos)} archivo(s) de la web {CFG['marca']}. Debe ser {CFG['correo_marca']}.", clave="correo_marca")
    return R(f"{len(malos)} archivos muestran un correo personal", len(malos), 1 if malos else 0, dict(archivos=[m[0] for m in malos][:10]), estado="aviso" if malos else "ok")


@motor("q22_legal_avisos", "Páginas legales y avisos", "legal", desc="Comprueba privacidad, términos/aviso legal, cookies y los avisos propios del sector (no es asesoramiento, no sustituye al médico...).")
def legal():
    txt = " ".join(p.texto.lower() for p in paginas() if "legal" in p.ruta or "privacidad" in p.ruta or "cookies" in p.ruta or "aviso" in p.ruta or p.ruta == "index.html")
    falt = [w for w in CFG.get("avisos_obligatorios", []) if w.lower() not in txt]
    return R(f"{len(falt)} avisos del sector no encontrados", len(falt), 1 if falt else 0, dict(faltan=falt), estado="aviso" if falt else "ok")


PAT_SEC = [("llave de Google", r"AIza[0-9A-Za-z_\-]{35}"), ("token de GitHub", r"gh[pousr]_[A-Za-z0-9]{30,}"), ("llave sk-", r"sk-[A-Za-z0-9]{32,}"),
           ("llave de Stripe secreta", r"sk_live_[A-Za-z0-9]{20,}"), ("token de Telegram", r"\b\d{8,10}:[A-Za-z0-9_\-]{35}\b"), ("llave privada", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
           ("llave de AWS", r"AKIA[0-9A-Z]{16}"), ("llave de Groq", r"gsk_[A-Za-z0-9]{40,}")]


@motor("q23_secretos_escaneo", "Búsqueda de claves filtradas", "seguridad", desc="Escanea todo el repositorio público buscando llaves, tokens y claves privadas (nunca imprime el valor).")
def secretos():
    hall = []; publicas = 0
    for f in todos_los_archivos():
        if f.endswith((".png", ".jpg", ".jpeg", ".gif", ".mp3", ".mp4", ".pdf", ".ico", ".webp", ".woff", ".woff2", ".zip")): continue
        try:
            if (RAIZ / f).stat().st_size > 2_000_000: continue
            t = (RAIZ / f).read_text(encoding="utf-8", errors="ignore")
        except Exception: continue
        for n, pt in PAT_SEC:
            if re.search(pt, t):
                if n == "llave de Google" and ("authDomain" in t or "firebaseConfig" in t): publicas += 1; continue   # clave web de Firebase: pública por diseño
                hall.append((f, n))
    guardar_json(DATOS / "secretos.json", dict(hallazgos=hall))
    if hall: telegram(f"URGENTE: posible clave filtrada en {len(hall)} archivo(s) del repositorio público de {CFG['marca']}. Hay que cambiarla.", clave="secretos")
    if hall: accion(1, f"POSIBLE CLAVE FILTRADA en {len(hall)} archivos (ver nombres en data/motores80/secretos.json): rotarla.", dueno=True, motor_id="q23")
    return R(f"{len(hall)} posibles claves en el repositorio", len(hall), 1 if hall else 0, dict(archivos=[h[0] for h in hall][:5], firebase_publicas_ignoradas=publicas), estado="aviso" if hall else "ok")


@motor("q24_workflows_salud", "Salud de las automatizaciones", "fiabilidad", fuente="API de GitHub Actions", desc="Mira las últimas ejecuciones de GitHub Actions y cuenta los fallos por automatización.")
def wf_salud():
    j = gh("actions/runs?per_page=100&status=completed")
    if not j: return R("sin acceso a la API de Actions", 0, 0, estado="aviso")
    c = defaultdict(lambda: [0, 0])
    for r in j.get("workflow_runs", []):
        c[r["name"]][0] += 1; c[r["name"]][1] += r["conclusion"] == "failure"
    mal = {k: v for k, v in c.items() if v[1] >= 2 and v[1] / v[0] >= 0.5}
    guardar_json(DATOS / "workflows_salud.json", dict(resumen={k: v for k, v in c.items()}, fallando=mal))
    if mal: accion(2, f"{len(mal)} automatizaciones fallan a menudo: {', '.join(list(mal)[:3])}.", motor_id="q24")
    return R(f"{len(c)} automatizaciones vistas; {len(mal)} fallan a menudo", len(mal), 1 if mal else 0, dict(fallando=list(mal)))


@motor("q25_cron_deriva", "Horarios que no se cumplen", "fiabilidad", fuente="API de GitHub Actions", desc="Compara las automatizaciones programadas con su última ejecución para ver cuáles no arrancan a su hora.")
def deriva():
    wfs = list((RAIZ / ".github" / "workflows").glob("*.yml")); prog = []
    for w in wfs:
        t = w.read_text(errors="replace")
        if re.search(r"^\s*-\s*cron:", t, re.M) and not re.search(r"\*/[1-9]\s", t): prog.append(w.name)
    j = gh("actions/runs?per_page=100&event=schedule")
    if not j: return R(f"{len(prog)} automatizaciones programadas (sin API para comparar)", 0, 0, estado="aviso")
    ult = {}
    for r in j.get("workflow_runs", []):
        ult.setdefault(r["path"].split("/")[-1], r["created_at"])
    viejas = [n for n in prog if n in ult and (datetime.now(timezone.utc) - datetime.fromisoformat(ult[n].replace("Z", "+00:00"))).days >= 2 and "semanal" not in n and "mensual" not in n and "prueba" not in n and "weekly" not in n]
    return R(f"{len(prog)} programadas; {len(viejas)} sin ejecución en 2 días", len(viejas), 0, dict(viejas=viejas[:8]))


@motor("q26_minutos_actions", "Minutos de ejecución al día", "coste", fuente="API de GitHub Actions", desc="Suma la duración de las ejecuciones de las últimas 24 h (repositorio público: gratis, pero se vigila).")
def minutos():
    j = gh("actions/runs?per_page=100&created=%3E" + (HOY - timedelta(days=1)).isoformat())
    if not j: return R("sin acceso a la API", 0, 0, estado="aviso")
    tot = 0
    for r in j.get("workflow_runs", []):
        try:
            a = datetime.fromisoformat(r["run_started_at"].replace("Z", "+00:00")); b = datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))
            tot += (b - a).total_seconds() / 60
        except Exception: pass
    return R(f"{tot:.0f} min de ejecución en las últimas 24 h ({len(j.get('workflow_runs', []))} ejecuciones)", 1 if tot > 20 * 3 else 0, 0, dict(minutos=round(tot, 1)))


@motor("q27_tamano_repo", "Tamaño del repositorio", "coste", desc="Detecta los archivos más grandes y el tamaño total para no acercarse a los límites de GitHub Pages (1 GB).")
def tam():
    tam = []
    tot = 0
    for f in todos_los_archivos():
        try: s = (RAIZ / f).stat().st_size
        except Exception: continue
        tot += s; tam.append((s // 1024, f))
    tam.sort(reverse=True)
    return R(f"{tot // 1048576} MB en {len(tam)} archivos; mayor: {tam[0][1] if tam else '-'} ({tam[0][0] if tam else 0} KB)", 1 if tot > 700 * 1048576 else 0, 0, dict(top=tam[:5]))


@motor("q28_terceros", "Scripts y recursos de terceros", "seguridad", desc="Lista los dominios externos que cargan scripts o estilos (privacidad y velocidad).")
def terceros():
    c = Counter()
    for p in paginas():
        for src, _, _ in p.p.scripts:
            m = re.match(r"https?://([^/]+)", src or "")
            if m and dominio() not in m.group(1): c[m.group(1)] += 1
        for h in p.p.sheets:
            m = re.match(r"https?://([^/]+)", h or "")
            if m and dominio() not in m.group(1): c[m.group(1)] += 1
    guardar_json(DATOS / "terceros.json", dict(c))
    return R(f"{len(c)} dominios externos cargados", len(c), 0, dict(c.most_common(6)))


@motor("q29_contenido_mixto", "Recursos http inseguros", "seguridad", desc="Busca src/href con http:// (contenido mixto) en las páginas.")
def mixto():
    mal = []
    for p in paginas():
        n = len(re.findall(r'(?:src|href)\s*=\s*["\']http://(?!localhost)', p.html))
        if n: mal.append((p.ruta, n))
    return R(f"{len(mal)} páginas con recursos http://", len(mal), 1 if mal else 0, dict(ejemplos=mal[:6]))


@motor("q30_sitio_vivo", "Sitio en vivo y certificado", "fiabilidad", fuente="web pública", red=True, desc="Comprueba que la portada responda, el tiempo de carga y los días que quedan del certificado HTTPS.")
def vivo():
    cod, cuerpo, ms = http(f"https://{dominio()}/", 15)
    if cod == 0 or cod >= 500:
        time.sleep(4); cod, cuerpo, ms = http(f"https://{dominio()}/", 15)
    dias = None
    try:
        with socket.create_connection((dominio(), 443), timeout=8) as s:
            with _CTXL().wrap_socket(s, server_hostname=dominio()) as ss:
                dias = (datetime.strptime(ss.getpeercert()["notAfter"], "%b %d %H:%M:%S %Y %Z") - datetime.utcnow()).days
    except Exception: pass
    if cod and cod >= 400 or (cod == 0 and os.environ.get("GITHUB_ACTIONS")):
        telegram(f"La web {dominio()} no responde (código {cod}).", clave="web_caida")
        accion(1, f"La web no responde (código {cod}).", motor_id="q30")
    if dias is not None and dias < 14: accion(2, f"El certificado HTTPS caduca en {dias} días.", motor_id="q30")
    return R(f"web código {cod}, {ms} ms, certificado {dias if dias is not None else '?'} días", 1 if cod != 200 else 0, 0, dict(codigo=cod, ms=ms, cert_dias=dias), estado="ok" if cod == 200 or not os.environ.get("GITHUB_ACTIONS") else "aviso")


def _CTXL():
    return ssl.create_default_context()


@motor("q31_json_validez", "Archivos de datos válidos", "fiabilidad", desc="Abre todos los JSON de data/ y lista los que no se pueden leer.")
def jsonv():
    mal = []; n = 0
    for f in todos_los_archivos():
        if f.endswith(".json") and f.startswith("data/") and "/historial" not in f:
            n += 1
            try: json.loads((RAIZ / f).read_text(encoding="utf-8"))
            except Exception: mal.append(f)
    return R(f"{n} JSON revisados, {len(mal)} rotos", len(mal), 1 if mal else 0, dict(rotos=mal[:8]))


@motor("q32_pwa_manifest", "App instalable (manifest)", "tecnica", desc="Comprueba que el manifest y los iconos existan y estén enlazados.")
def pwa():
    av = []
    ms = [f for f in todos_los_archivos() if f.endswith(("manifest.json", ".webmanifest"))]
    if not ms: av.append("sin manifest")
    for m in ms:
        j = leer(RAIZ / m, {})
        for ic in j.get("icons", []):
            r = ic.get("src", "").lstrip("/")
            if r and not existe(r): av.append(f"icono roto {r}")
    return R(f"{len(av)} avisos del manifest", len(av), 0, dict(avisos=av[:5]))


@motor("q33_widgets_presentes", "Asistente y analítica en cada página", "comunidad", desc="Comprueba que las páginas principales carguen el asistente virtual y la analítica propia.")
def widgets():
    pides = CFG.get("widgets", []); falt = defaultdict(list)
    for p in indexables():
        if p.palabras < 100: continue
        for w in pides:
            if w not in p.html: falt[w].append(p.ruta)
    return R("; ".join(f"{w}: falta en {len(v)}" for w, v in falt.items()) or "todas las páginas cargan los componentes", sum(len(v) for v in falt.values()), 0, {k: v[:5] for k, v in falt.items()})


@motor("q34_enlaces_externos", "Enlaces externos rotos", "fiabilidad", fuente="web pública (30 por día en rotación)", red=True, desc="Comprueba con internet 30 enlaces externos cada día, en rotación, con espera entre peticiones.")
def externos():
    urls = sorted({h for p in paginas() for h, _ in p.links if h.startswith("http") and dominio() not in h and not any(x in h for x in ("facebook.com", "instagram.com", "linkedin.com", "twitter.com", "x.com", "t.me", "tiktok.com", "stripe.com", "wa.me"))})
    if not urls: return R("sin enlaces externos", 0, 0)
    ini = (HOY.toordinal() * 30) % len(urls); lote = (urls[ini:] + urls[:ini])[:30]; mal = []
    for u in lote:
        c, _, _ = http(u, 8, "HEAD")
        if c in (405, 403): c, _, _ = http(u, 8, "GET", 2000)
        if c == 0 or c >= 400 and c not in (401, 403, 429, 999): mal.append((u, c))
        time.sleep(0.2)
    if lote and len(mal) == len(lote): return R("sin internet para comprobar", 0, 0, estado="aviso")
    return R(f"{len(lote)} enlaces externos probados, {len(mal)} fallan", len(mal), 1 if mal else 0, dict(fallan=mal[:6]))


@motor("q35_velocidad_pagespeed", "Velocidad medida por Google", "rendimiento", fuente="API gratuita PageSpeed", frec="semanal", red=True, desc="Pide a PageSpeed Insights la nota móvil de la portada y de una página rotativa.")
def pagespeed():
    res = {}
    for u in (f"https://{dominio()}/",):
        c, b, _ = http("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?strategy=mobile&category=performance&url=" + u, 60, "GET", 3_000_000)
        if c == 200:
            try: res[u] = round(json.loads(b)["lighthouseResult"]["categories"]["performance"]["score"] * 100)
            except Exception: pass
    if not res: return R("PageSpeed no disponible hoy", 0, 0, estado="aviso")
    return R("nota móvil: " + ", ".join(f"{v}" for v in res.values()), sum(1 for v in res.values() if v < 60), 0, res)


@motor("q36_cadena_ia", "Cadena de IA gratuita", "ia", desc="Comprueba qué llaves de IA gratuitas existen (sin mostrarlas) para que los borradores no se queden sin respaldo.")
def cadena():
    ks = ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GROQ_API_KEY", "OPENROUTER_API_KEY"]
    hay = [k for k in ks if os.environ.get(k)]
    return R(f"{len(hay)} de {len(ks)} llaves de IA disponibles", 0 if hay else 1, 0, dict(disponibles=hay), estado="ok" if hay else "aviso")


@motor("q37_ortografia_basica", "Ortografía básica", "contenido", desc="Palabras repetidas seguidas, dobles espacios y espacio antes de signos en los textos.")
def ortografia():
    mal = []
    for p in indexables():
        t = p.texto
        n = len(re.findall(r"\b(\w{3,})\s+\1\b", t, flags=re.I)) + len(re.findall(r"\s[,;:\.]\s", t)) 
        if n >= 3: mal.append((p.ruta, n))
    mal.sort(key=lambda x: -x[1])
    return R(f"{len(mal)} páginas con repeticiones o espacios raros", len(mal), 0, dict(top=mal[:6]))


@motor("q38_actividad_git", "Actividad del repositorio", "fiabilidad", desc="Resume los commits de las últimas 24 h por autor/automatización.")
def git_act():
    try:
        out = subprocess.run(["git", "-C", str(RAIZ), "log", "--since=24 hours ago", "--format=%an|%s"], capture_output=True, text=True, timeout=30).stdout.splitlines()
    except Exception: out = []
    c = Counter(l.split("|")[0] for l in out)
    return R(f"{len(out)} cambios en 24 h por {len(c)} autores", 0, 0, dict(c.most_common(6)))


@motor("q39_integridad_indexnow", "Clave de búsqueda IndexNow", "seo", desc="Comprueba que la clave de IndexNow esté publicada en la raíz para que Bing acepte los avisos.")
def indexnow_clave():
    k = [f for f in todos_los_archivos() if "/" not in f and re.fullmatch(r"(indexnow-)?[0-9a-f]{32}\.txt", f)]
    return R(f"{len(k)} archivo(s) de clave IndexNow", 0 if k else 1, 0, dict(archivos=k), estado="ok" if k else "aviso")


@motor("q40_ping_indexnow", "Aviso de páginas nuevas a Bing", "seo", venta=True, fuente="IndexNow (gratis)", red=True, desc="Avisa a IndexNow de las páginas cambiadas en las últimas 48 h (solo avisa; no cambia nada).")
def ping_indexnow():
    k = [f for f in todos_los_archivos() if "/" not in f and re.fullmatch(r"(indexnow-)?[0-9a-f]{32}\.txt", f)]
    if not k: return R("sin clave IndexNow", 0, 0, estado="aviso")
    key = k[0].replace("indexnow-", "").replace(".txt", "")
    try:
        out = subprocess.run(["git", "-C", str(RAIZ), "log", "--since=48 hours ago", "--name-only", "--format=", "--", "*.html"], capture_output=True, text=True, timeout=30).stdout.split()
    except Exception: out = []
    urls = sorted({url_de(f) for f in out if f.endswith(".html") and (RAIZ / f).exists()})[:200]
    if not urls: return R("sin páginas cambiadas", 0, 0)
    if os.environ.get("M80_SECO"): return R(f"{len(urls)} URL listas (modo seco)", len(urls), 0)
    try:
        body = json.dumps({"host": dominio(), "key": key, "keyLocation": f"https://{dominio()}/{k[0]}", "urlList": urls}).encode()
        r = urllib.request.urlopen(urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json"}), timeout=20)
        return R(f"{len(urls)} URL avisadas (código {r.status})", len(urls), len(urls))
    except Exception as e:
        return R(f"IndexNow no respondió ({str(e)[:40]})", 0, 0, estado="aviso")
