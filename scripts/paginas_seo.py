# -*- coding: utf-8 -*-
"""Páginas de búsqueda por empresa (ES y EN) con los datos reales de data/valuations.json y data/market-data.json.
Una página por acción de la lista principal: /valor-intrinseco/AAPL.html y /en/intrinsic-value/AAPL.html,
más un índice de cada idioma. Pone también las direcciones en sitemap.xml. Información, no asesoramiento."""
import json, re, html, urllib.parse
from datetime import date
from pathlib import Path

SITIO = "https://equityintrinsic.com"
HOY = str(date.today())
raiz = Path(".")
V = json.loads((raiz / "data/valuations.json").read_text(encoding="utf-8"))
M = json.loads((raiz / "data/market-data.json").read_text(encoding="utf-8"))
ITEMS = V.get("items", {})
ACT = V.get("updated", "")

lista = []
for l in (raiz / "tickers.txt").read_text(encoding="utf-8").splitlines():
    l = l.strip()
    if not l or l.startswith("#"):
        continue
    p = l.split()
    t = p[0].upper()
    tipo = p[1].upper() if len(p) > 1 and p[1].upper() in ("ETFS", "COMMODITIES", "BONOS", "ACCIONES") else "ACCIONES"
    if tipo == "ACCIONES":
        lista.append(t)

MET = [("dcf", "Flujo de caja descontado", "Discounted cash flow"), ("graham", "Fórmula de Graham", "Graham formula"),
       ("multiples", "Múltiplos de sectores parecidos", "Peer multiples"), ("pb", "Valor contable", "Book value"),
       ("gnum", "Número de Graham", "Graham number"), ("ps", "Ventas por acción", "Sales per share")]
VER = {"COMPRAR": ("Oportunidad según el modelo", "Opportunity per the model"),
       "REVISAR": ("Barata, pero con datos por revisar", "Cheap, but data to review"),
       "ESPERAR": ("Mejor esperar", "Better to wait"), "CARO": ("Cara ahora", "Expensive right now")}
SALUD = {"Sólida": "Strong", "Aceptable": "Acceptable", "Media": "Fair", "Frágil": "Weak"}


def calc(t):
    v = ITEMS.get(t)
    m = M.get(t, {})
    p = m.get("c")
    if not v or not p:
        return None
    ms = [(k, v[k]) for k, _, _ in MET if isinstance(v.get(k), (int, float)) and v[k] > 0]
    if v.get("assess"):
        a = v["assess"]
        return {"p": p, "v": v, "verdict": a.get("verdict"), "iv": None, "mg": None, "ms": ms, "assess": a}
    if not ms:
        return None
    iv = sum(x for _, x in ms) / len(ms)
    mg = (iv - p) / iv * 100
    weak = mg >= 25 and v.get("health") == "Frágil"
    ver = ("REVISAR" if v.get("fiab") == "baja" else "COMPRAR") if (mg >= 25 and not weak) else ("ESPERAR" if mg >= 0 else "CARO")
    return {"p": p, "v": v, "verdict": ver, "iv": iv, "mg": mg, "ms": ms, "assess": None}


def n(x, en, d=2):
    s = f"{x:,.{d}f}"
    return s if en else s.replace(",", "X").replace(".", ",").replace("X", ".")


def cabecera(en, titulo, desc, canon, alt_es, alt_en, nav_extra=""):
    rel = "/en/" if en else "/"
    lang = ('<a href="%s" hreflang="es" onclick="try{localStorage.setItem(\'ei_lang\',\'es\')}catch(e){}">ES</a> | <b>EN</b>' % alt_es) if en else \
           ('<b>ES</b> | <a href="%s" hreflang="en" onclick="try{localStorage.setItem(\'ei_lang\',\'en\')}catch(e){}">EN</a>' % alt_en)
    return f'''<!DOCTYPE html>
<html lang="{'en' if en else 'es'}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITIO}{canon}">
<link rel="alternate" hreflang="es" href="{SITIO}{alt_es}">
<link rel="alternate" hreflang="en" href="{SITIO}{alt_en}">
<link rel="alternate" hreflang="x-default" href="{SITIO}{alt_es}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Equity Intrinsic">
<meta property="og:title" content="{html.escape(titulo[:90])}">
<meta property="og:description" content="{html.escape(desc[:200])}">
<meta property="og:url" content="{SITIO}{canon}">
<meta property="og:image" content="{SITIO}/logo-completo.png">
<link rel="icon" type="image/png" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/estilo.css">
<script src="/tema.js"></script>
<style>.lang{{font-size:12px;margin-right:10px;color:var(--m);white-space:nowrap}}.lang a{{color:var(--gold);text-decoration:none;font-weight:700}}.lang b{{color:var(--t)}}.tb{{width:100%;border-collapse:collapse;margin:10px 0}}.tb td,.tb th{{border-bottom:1px solid var(--b,#333);padding:8px 6px;text-align:left}}.cta{{display:inline-block;margin:6px 8px 6px 0;padding:10px 16px;border-radius:8px;background:var(--gold,#d4af37);color:#10131b;font-weight:700;text-decoration:none}}a.cta,.pag a.cta{{color:#10131b}}a.cta2,.pag a.cta2{{background:transparent;color:var(--gold,#d4af37);border:1px solid var(--gold,#d4af37)}}.pag.ancha{{grid-template-columns:minmax(0,1fr);max-width:920px;margin:0 auto}}.planbox{{border:1px solid var(--gold,#d4af37);border-radius:12px;padding:6px 16px 10px;margin:18px 0}}.planbox h2{{margin-top:10px}}</style>
</head>
<body class="texto">
<header class="cab">
  <a class="marca" href="{rel}"><img src="/icono-48.png" alt="" width="30" height="30"> Equity Intrinsic</a>
  <div class="acc">
    <span class="lang" translate="no">{lang}</span>
    <a class="bt" href="{'/en/learn.html' if en else '/aprender.html'}">{'Learn' if en else 'Aprender'}</a>
    <a class="bt" href="{'/en/how-it-works.html' if en else '/como-funciona.html'}">{'How it works' if en else 'Cómo funciona'}</a>
    <a class="bt" href="{'/en/legends-table/' if en else '/mesa-de-las-leyendas/'}">{'Legends Table' if en else 'Mesa de las Leyendas'}</a>
    <a class="bt" href="{rel}">{'← Back to the site' if en else '← Volver a la web'}</a>
    <button class="bt" type="button" data-tema-btn onclick="cambiarTema()" title="Theme">☀</button>
  </div>
</header>
<main class="pag ancha"><div class="cont">
'''


def pie(en):
    if en:
        return '''</div></main>
<footer class="pie">
  <p><strong>Information, not financial advice.</strong> Investing involves the risk of losing money. Estimates come from public data and a simplified model; they are not a promise of returns.</p>
  <p><a href="/en/legal-notice.html">Legal notice</a> <a href="/en/privacy.html">Privacy</a> <a href="/en/cookies.html">Cookies</a> <a href="/en/risk-warning.html">Risk warning</a> <a href="/en/how-it-works.html">How it works</a> <a href="/en/learn.html">Learn</a></p>
  <p>© Community16 LLC. New Mexico, USA.</p>
</footer>
<script src="/asistente/asistente.js" defer></script>
<script defer src="/analitica.js"></script>
</body>
</html>
'''
    return '''</div></main>
<footer class="pie">
  <p><strong>Información, no asesoramiento financiero.</strong> Invertir conlleva riesgo de perder dinero. Las estimaciones salen de datos públicos y un modelo simplificado; no son una promesa de rentabilidad.</p>
  <p><a href="/aviso-legal.html">Aviso legal</a> <a href="/privacidad.html">Privacidad</a> <a href="/cookies.html">Cookies</a> <a href="/riesgo.html">Aviso de riesgo</a> <a href="/como-funciona.html">Cómo funciona</a> <a href="/aprender.html">Aprender</a></p>
  <p>© Community16 LLC. Nuevo México, EE. UU.</p>
</footer>
<script src="/asistente/asistente.js" defer></script>
<script defer src="/analitica.js"></script>
</body>
</html>
'''


def jsonld(en, nombre, t, url, desc):
    d = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": nombre, "url": url, "description": desc, "inLanguage": "en" if en else "es",
         "dateModified": HOY, "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": t, "item": url}]}]}
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>\n"


PARES = {}  # empresas con ficha propia: ticker -> (nombre, calc); se rellena antes de escribir las páginas


def parecidas(t, en):
    """Hasta 6 empresas del mismo sector según el código SIC oficial de la SEC (primero el mismo código,
    luego el mismo grupo de 2 cifras), solo entre las que tienen ficha. Datos reales; nada inventado."""
    sic = str((ITEMS.get(t) or {}).get("sic") or "")
    if len(sic) < 2:
        return ""
    vol = lambda x: (M.get(x, {}).get("c") or 0) * (M.get(x, {}).get("v") or 0)
    mismo = sorted([x for x in PARES if x != t and str((ITEMS.get(x) or {}).get("sic") or "") == sic], key=vol, reverse=True)
    grupo = sorted([x for x in PARES if x != t and x not in mismo and str((ITEMS.get(x) or {}).get("sic") or "")[:2] == sic[:2]], key=vol, reverse=True)
    sel = (mismo + grupo)[:6]
    if len(sel) < 2:
        return ""
    pre = "/en/intrinsic-value/" if en else "/valor-intrinseco/"
    li = ""
    for x in sel:
        nom, c = PARES[x]
        et = VER.get(c["verdict"], ("-", "-"))[1 if en else 0]
        mg = ""
        if c.get("mg") is not None and c["mg"] >= 0:
            mg = (f" · margin {c['mg']:.0f}%" if en else f" · margen {c['mg']:.0f} %")
        li += f'<li><a href="{pre}{x}.html">{html.escape(nom)} ({x})</a> <span class="sm">{html.escape(et)}{mg}</span></li>\n'
    if en:
        return (f'<h2>Similar companies</h2>\n<p class="sm">Same industry group as {html.escape(t)} (official SEC SIC code {html.escape(sic)}). '
                f'Compare their estimates before deciding.</p>\n<ul class="pares">\n{li}</ul>\n')
    return (f'<h2>Empresas parecidas</h2>\n<p class="sm">Mismo sector que {html.escape(t)} (código SIC oficial de la SEC {html.escape(sic)}). '
            f'Compara sus estimaciones antes de decidir.</p>\n<ul class="pares">\n{li}</ul>\n')


def pagina(t, c, en):
    v = c["v"]; p = c["p"]; nom = v.get("name") or t
    ver = VER.get(c["verdict"], ("Sin etiqueta", "No label"))[0 if not en else 1]
    fecha_p = M.get(t, {}).get("d", "")
    ruta_es, ruta_en = f"/valor-intrinseco/{t}.html", f"/en/intrinsic-value/{t}.html"
    canon = ruta_en if en else ruta_es
    if en:
        titulo = f"{nom} ({t}) intrinsic value: estimate and margin of safety | Equity Intrinsic"
        if c["iv"]:
            desc = f"{t} intrinsic value estimate: ${n(c['iv'], True)} per share against a last close of ${n(p, True)}, from {len(c['ms'])} valuation methods and official SEC accounts. Information, not advice."
        else:
            desc = f"{nom} ({t}) valuation read from official SEC accounts and market prices. Information, not advice."
        h1 = f"{nom} ({t}): intrinsic value estimate"
    else:
        titulo = f"Valor intrínseco de {nom} ({t}): estimación y margen de seguridad | Equity Intrinsic"
        if c["iv"]:
            desc = f"Estimación del valor intrínseco de {t}: {n(c['iv'], False)} $ por acción frente a un último cierre de {n(p, False)} $, con {len(c['ms'])} métodos y cuentas oficiales de la SEC. Información, no asesoramiento."
        else:
            desc = f"Valoración de {nom} ({t}) a partir de cuentas oficiales de la SEC y precios de mercado. Información, no asesoramiento."
        h1 = f"Valor intrínseco de {nom} ({t}): estimación"
    o = cabecera(en, titulo, desc, canon, ruta_es, ruta_en)
    o = o.replace("</head>", jsonld(en, h1, t, SITIO + canon, desc) + "</head>", 1)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += f"<p>Last close: <b>${n(p, True)}</b>{(' (' + fecha_p + ')') if fecha_p else ''}. Model label: <b>{html.escape(ver)}</b>.</p>\n"
    else:
        o += f"<p>Último cierre: <b>{n(p, False)} $</b>{(' (' + fecha_p + ')') if fecha_p else ''}. Etiqueta del modelo: <b>{html.escape(ver)}</b>.</p>\n"
    if c["iv"]:
        mg = c["mg"]
        if en:
            rel = f"{abs(mg):.0f}% below" if mg >= 0 else f"{abs(mg):.0f}% above"
            o += f"<p>Average of {len(c['ms'])} methods: <b>${n(c['iv'], True)}</b> per share. The last close sits {rel} that estimate (margin of safety {mg:.0f}%).</p>\n"
            o += '<table class="tb"><tr><th>Method</th><th>Estimate per share</th></tr>'
        else:
            rel = f"un {abs(mg):.0f} % por debajo de" if mg >= 0 else f"un {abs(mg):.0f} % por encima de"
            o += f"<p>Media de {len(c['ms'])} métodos: <b>{n(c['iv'], False)} $</b> por acción. El último cierre está {rel} esa estimación (margen de seguridad {mg:.0f} %).</p>\n"
            o += '<table class="tb"><tr><th>Método</th><th>Estimación por acción</th></tr>'
        nm = {k: (a, b) for k, a, b in MET}
        for k, x in c["ms"]:
            et = nm[k][1 if en else 0]
            if k == "dcf":
                et = f'<a href="{RUTA_DCF_EN if en else RUTA_DCF_ES}">{et}</a>'
            o += f"<tr><td>{et}</td><td>{n(x, en)} $</td></tr>" if not en else f"<tr><td>{et}</td><td>${n(x, True)}</td></tr>"
        o += "</table>\n"
        esc = v.get("esc")
        if esc and len(esc) == 3:
            o += (f"<p>Scenarios (pessimistic / base / optimistic): ${n(esc[0], True)} / ${n(esc[1], True)} / ${n(esc[2], True)}.</p>\n" if en else
                  f"<p>Escenarios (pesimista / base / optimista): {n(esc[0], False)} $ / {n(esc[1], False)} $ / {n(esc[2], False)} $.</p>\n")
    elif c["assess"]:
        a = c["assess"]
        o += f"<p>{html.escape(a.get('summary', ''))}</p>\n"
    sal = v.get("health")
    rat = v.get("ratios") or {}
    if sal or rat:
        o += "<h2>" + ("Financial health and key ratios" if en else "Salud financiera y ratios clave") + "</h2>\n<ul>\n"
        if sal:
            o += f"<li>{'Financial health' if en else 'Salud financiera'}: <b>{html.escape(SALUD.get(sal, sal) if en else sal)}</b></li>\n"
        if not en:
            for k, x in rat.items():
                o += f"<li>{html.escape(k)}: {html.escape(str(x).replace('.', ','))}</li>\n"
        else:
            tr = {"PER": "P/E", "Crecimiento beneficio (5 años)": "Earnings growth (5 years)", "Rentab. flujo de caja libre": "Free cash flow yield"}
            for k, x in rat.items():
                o += f"<li>{html.escape(tr.get(k, k))}: {html.escape(str(x).replace(',', '.'))}</li>\n"
        o += "</ul>\n"
    if v.get("review"):
        o += (f"<p>Next scheduled review: {html.escape(v['review'])}.</p>\n" if en else f"<p>Próxima revisión prevista: {html.escape(v['review'])}.</p>\n")
    qt = urllib.parse.quote(t)
    o += parecidas(t, en)
    if en:
        o += f'''<h2>How to read this</h2>
<p>Intrinsic value is an estimate of what a business is worth from its own numbers, not from its daily price. We combine several methods because each has blind spots, and we show the spread so you can see how much they disagree. Our data comes from official SEC filings and market prices; it can be wrong or out of date. This page is general information, not personalized financial advice, and it does not promise any return.</p>
<div class="planbox"><h2>Follow {html.escape(t)} for free</h2>
<p>Free account: verdict and estimated value of every company, markets, news and up to 5 favorites.</p>
<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/?t={qt}">See the full analysis of {html.escape(t)}</a></p>
<p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a> · <a href="/en/how-it-works.html">How it works</a></p></div>
<p><a href="/en/intrinsic-value/">All companies</a> · <a href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a> · <a href="/en/intrinsic-value/discounted-cash-flow.html">How DCF works</a> · <a href="/en/intrinsic-value/margin-of-safety.html">Margin of safety</a> · <a href="/en/intrinsic-value/13f-big-funds.html">Big funds (13F)</a> · <a href="/en/intrinsic-value/insider-buying.html">Insider buying</a> · <a href="/en/intrinsic-value/warren-buffett-portfolio.html">Warren Buffett's portfolio</a> · <a href="/en/intrinsic-value/fundamental-analysis-for-beginners.html">Fundamental analysis for beginners</a> · <a href="{ruta_es}">Ver en español</a></p>
'''
    else:
        o += f'''<h2>Cómo leer esto</h2>
<p>El valor intrínseco es una estimación de lo que vale un negocio por sus propias cifras, no por su precio del día. Combinamos varios métodos porque cada uno tiene puntos ciegos, y mostramos la distancia entre ellos para que veas cuánto discrepan. Los datos salen de las cuentas oficiales de la SEC y de precios de mercado; pueden ser erróneos o estar desfasados. Esta página es información general, no asesoramiento personalizado, y no promete ninguna rentabilidad.</p>
<div class="planbox"><h2>Sigue {html.escape(t)} gratis</h2>
<p>Cuenta gratis: veredicto y valor estimado de cada empresa, mercados, noticias y hasta 5 favoritas.</p>
<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/?t={qt}">Ver el análisis completo de {html.escape(t)}</a></p>
<p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a> · <a href="/como-funciona.html">Cómo funciona</a></p></div>
<p><a href="/valor-intrinseco/">Todas las empresas</a> · <a href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a> · <a href="/valor-intrinseco/flujo-de-caja-descontado.html">Cómo funciona el DCF</a> · <a href="/valor-intrinseco/margen-de-seguridad.html">Margen de seguridad</a> · <a href="/valor-intrinseco/grandes-fondos-13f.html">Grandes fondos (13F)</a> · <a href="/valor-intrinseco/compras-de-directivos.html">Compras de directivos</a> · <a href="/valor-intrinseco/cartera-de-warren-buffett.html">Cartera de Warren Buffett</a> · <a href="/valor-intrinseco/analisis-fundamental-principiantes.html">Análisis fundamental para principiantes</a> · <a href="{ruta_en}">View in English</a></p>
'''
    o += pie(en)
    return o


def indice(en, filas):
    ruta_es, ruta_en = "/valor-intrinseco/", "/en/intrinsic-value/"
    canon = ruta_en if en else ruta_es
    titulo = f"Intrinsic value of {len(filas)} U.S. stocks | Equity Intrinsic" if en else f"Valor intrínseco de {len(filas)} acciones de EE. UU. | Equity Intrinsic"
    desc = ("Intrinsic value estimates for the main U.S. stocks, from official SEC accounts, with margin of safety and financial health. Information, not advice." if en else
            "Estimaciones del valor intrínseco de las principales acciones de EE. UU., con cuentas oficiales de la SEC, margen de seguridad y salud financiera. Información, no asesoramiento.")
    o = cabecera(en, titulo, desc, canon, ruta_es, ruta_en)
    o += f"<h1>{'Intrinsic value of U.S. stocks' if en else 'Valor intrínseco de acciones de EE. UU.'}</h1>\n"
    o += ("<p>Pick a company to see its estimate, the methods behind it and its financial health. Updated with each daily and weekly data run.</p>\n" if en else
          "<p>Elige una empresa para ver su estimación, los métodos que la forman y su salud financiera. Se actualiza con cada cálculo diario y semanal.</p>\n")
    o += ('<p><a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">See today\'s undervalued stocks</a> <a class="cta cta2" href="/en/intrinsic-value/discounted-cash-flow.html">How a DCF valuation works</a> <a class="cta cta2" href="/en/intrinsic-value/margin-of-safety.html">What is the margin of safety?</a> <a class="cta cta2" href="/en/intrinsic-value/13f-big-funds.html">What the big funds bought (13F)</a> <a class="cta cta2" href="/en/intrinsic-value/insider-buying.html">What executives are buying</a> <a class="cta cta2" href="/en/intrinsic-value/fundamental-analysis-for-beginners.html">Fundamental analysis for beginners</a></p>\n' if en else
          '<p><a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Ver las acciones infravaloradas de hoy</a> <a class="cta cta2" href="/valor-intrinseco/flujo-de-caja-descontado.html">Cómo funciona la valoración DCF</a> <a class="cta cta2" href="/valor-intrinseco/margen-de-seguridad.html">¿Qué es el margen de seguridad?</a> <a class="cta cta2" href="/valor-intrinseco/grandes-fondos-13f.html">Qué compran los grandes fondos (13F)</a> <a class="cta cta2" href="/valor-intrinseco/compras-de-directivos.html">Qué compran los directivos</a> <a class="cta cta2" href="/valor-intrinseco/analisis-fundamental-principiantes.html">Análisis fundamental para principiantes</a></p>\n')
    o += ('<div class="planbox"><h2>Follow your companies for free</h2><p>Free account: verdict and estimated value of every company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a></p><p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n' if en else
          '<div class="planbox"><h2>Sigue tus empresas gratis</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa, mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a></p><p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n')
    o += '<table class="tb"><tr><th>' + ("Company" if en else "Empresa") + "</th><th>" + ("Last close" if en else "Último cierre") + "</th><th>" + ("Model label" if en else "Etiqueta del modelo") + "</th></tr>\n"
    for t, nom, c in filas:
        pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
        pr = f"${n(c['p'], True)}" if en else f"{n(c['p'], False)} $"
        o += f'<tr><td><a href="{pre}">{html.escape(nom)} ({t})</a></td><td>{pr}</td><td>{html.escape(VER.get(c["verdict"], ("-", "-"))[1 if en else 0])}</td></tr>\n'
    o += "</table>\n"
    if en:
        o += ("<h2>What is the intrinsic value of a stock?</h2>\n<p>Intrinsic value is an estimate of what a business is worth from its own numbers, not from its daily price. "
              "We combine several methods because each has blind spots, and each company page shows the spread so you can see how much they disagree. Our data comes from official SEC filings and market prices; it can be wrong or out of date.</p>\n"
              "<h2>What is the margin of safety?</h2>\n<p>The margin of safety is the gap between the estimated intrinsic value and the current price, as a percentage of the estimate. "
              "The larger it is, the more room there is for the estimate to be wrong. Our model labels a company \u201cOpportunity according to the model\u201d when it closes at least 25% below its estimate, its financial health is not rated weak and its data reliability is not low: "
              '<a href="/en/intrinsic-value/undervalued-stocks.html">see today\'s list</a>. This is general information, not personalized financial advice, and it does not promise any return.</p>\n')
    else:
        o += ("<h2>¿Qué es el valor intrínseco de una acción?</h2>\n<p>El valor intrínseco es una estimación de lo que vale un negocio según sus propias cuentas, no según su precio de cada día. "
              "Combinamos varios métodos porque cada uno tiene puntos ciegos, y en la ficha de cada empresa mostramos la diferencia entre ellos para que veas cuánto discrepan. Los datos vienen de las cuentas oficiales de la SEC y de precios de mercado; pueden contener errores o estar desactualizados.</p>\n"
              "<h2>¿Qué es el margen de seguridad?</h2>\n<p>El margen de seguridad es la distancia entre el valor intrínseco estimado y el precio actual, en porcentaje de la estimación. "
              "Cuanto mayor es, más margen hay para que la estimación se equivoque. Nuestro modelo marca una empresa como «Oportunidad según el modelo» cuando cierra al menos un 25 % por debajo de su estimación, su salud financiera no está calificada como débil y la fiabilidad de sus datos no es baja: "
              '<a href="/valor-intrinseco/acciones-infravaloradas.html">ver la lista de hoy</a>. Es información general, no asesoramiento financiero personalizado, y no promete ninguna rentabilidad.</p>\n')
    o += f'<p><a class="cta" href="{"/en/?cuenta=crear" if en else "/?cuenta=crear"}">{"Create a free account" if en else "Crear cuenta gratis"}</a> <a class="cta cta2" href="{"/en/" if en else "/"}">{"Open the full analysis" if en else "Abrir el análisis completo"}</a></p>\n'
    o += pie(en)
    # Datos para Google: página de colección con la lista de empresas y migas de pan
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": titulo, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es",
         "dateModified": HOY, "isPartOf": {"@id": SITIO + "/#web"}, "publisher": {"@id": SITIO + "/#org"},
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(filas), "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "name": f"{nom} ({t})",
              "url": SITIO + (f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html")}
             for i, (t, nom, c) in enumerate(filas[:100])]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + canon}]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o


def infravaloradas(en, filas):
    """Lista de hoy de las empresas que el modelo marca como «Oportunidad según el modelo» (margen de seguridad >= 25 %,
    salud no frágil, fiabilidad de datos no baja), con sus cifras reales. Información, no recomendación."""
    ruta_es, ruta_en = "/valor-intrinseco/acciones-infravaloradas.html", "/en/intrinsic-value/undervalued-stocks.html"
    canon = ruta_en if en else ruta_es
    sel = [(t, nom, c) for t, nom, c in filas if c["verdict"] == "COMPRAR" and c["iv"] and c["mg"] is not None]
    sel.sort(key=lambda x: -x[2]["mg"])
    fechas = sorted({M.get(t, {}).get("d", "") for t, _, _ in filas if M.get(t, {}).get("d")})
    fecha = fechas[-1] if fechas else HOY
    N, T = len(sel), len(filas)
    if en:
        titulo = f"Undervalued U.S. stocks today: {N} below intrinsic value | Equity Intrinsic"
        desc = f"{N} of {T} U.S. stocks close at least 25% below their estimated intrinsic value (close of {fecha}), from official SEC accounts. Margin of safety and financial health for each. Information, not advice."
        h1 = "Undervalued U.S. stocks by intrinsic value"
    else:
        titulo = f"Acciones infravaloradas de EE. UU. hoy: {N} por debajo de su valor intrínseco | Equity Intrinsic"
        desc = f"{N} de {T} acciones de EE. UU. cierran al menos un 25 % por debajo de su valor intrínseco estimado (cierre del {fecha}), con cuentas oficiales de la SEC. Margen de seguridad y salud financiera de cada una. Información, no asesoramiento."
        h1 = "Acciones infravaloradas de EE. UU. según su valor intrínseco"
    o = cabecera(en, titulo, desc, canon, ruta_es, ruta_en)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += f"<p><b>{N}</b> of the <b>{T}</b> U.S. companies we follow close at least 25% below our intrinsic value estimate, and their financial health is not rated weak. Last close: <b>{fecha}</b>. This is a screen from a simplified model built on official SEC filings, not a recommendation to buy.</p>\n"
        o += '<div class="planbox"><h2>Get this list free every day</h2><p>Free account: verdict and estimated value of every company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/">Open the full analysis</a></p><p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n'
        o += '<table class="tb"><tr><th>Company</th><th>Last close</th><th>Estimate per share</th><th>Margin of safety</th><th>Financial health</th></tr>\n'
    else:
        o += f"<p><b>{N}</b> de las <b>{T}</b> empresas de EE. UU. que seguimos cierran al menos un 25 % por debajo de nuestra estimación de valor intrínseco, y su salud financiera no está calificada como frágil. Último cierre: <b>{fecha}</b>. Es un filtro de un modelo simplificado con cuentas oficiales de la SEC, no una recomendación de compra.</p>\n"
        o += '<div class="planbox"><h2>Recibe esta lista gratis cada día</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa, mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/">Abrir el análisis completo</a></p><p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n'
        o += '<table class="tb"><tr><th>Empresa</th><th>Último cierre</th><th>Estimación por acción</th><th>Margen de seguridad</th><th>Salud financiera</th></tr>\n'
    for t, nom, c in sel:
        pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
        sal = c["v"].get("health") or ""
        sal = (SALUD.get(sal, sal) if en else sal) or "-"
        if en:
            o += f'<tr><td><a href="{pre}">{html.escape(nom)} ({t})</a></td><td>${n(c["p"], True)}</td><td>${n(c["iv"], True)}</td><td>{c["mg"]:.0f}%</td><td>{html.escape(sal)}</td></tr>\n'
        else:
            o += f'<tr><td><a href="{pre}">{html.escape(nom)} ({t})</a></td><td>{n(c["p"], False)} $</td><td>{n(c["iv"], False)} $</td><td>{c["mg"]:.0f} %</td><td>{html.escape(sal)}</td></tr>\n'
    o += "</table>\n"
    if en:
        faq = [("What is an undervalued stock?", "A stock whose market price is below an estimate of what the business is worth from its own numbers (its intrinsic value). The gap between the two is the margin of safety."),
               ("How is this list chosen?", "We average several valuation methods (discounted cash flow, peer multiples and others when the data allows) from official SEC filings. A company enters when its last close is at least 25% below that average, its financial health is not rated weak and its data reliability is not low."),
               ("How often is it updated?", "Every trading day, after the market close data run. The date of the last close is shown at the top."),
               ("Is this a recommendation to buy?", "No. It is general information from a simplified model. A low price can reflect real problems the model does not see, and estimates can be wrong or out of date. Investing involves the risk of losing money.")]
        o += "<h2>How to read this list</h2>\n<p>A big margin of safety is a reason to look closer, not a reason to buy: a cheap price can reflect real problems (a value trap). Open each company to see the methods behind its estimate, how much they disagree, its scenarios and its next scheduled review. <a href=\"/en/intrinsic-value/margin-of-safety.html\">How the margin of safety is calculated</a>.</p>\n<h2>Frequently asked questions</h2>\n"
    else:
        faq = [("¿Qué es una acción infravalorada?", "Una acción cuyo precio de mercado está por debajo de una estimación de lo que vale el negocio por sus propias cifras (su valor intrínseco). La distancia entre ambos es el margen de seguridad."),
               ("¿Cómo se elige esta lista?", "Hacemos la media de varios métodos de valoración (flujo de caja descontado, múltiplos de empresas parecidas y otros cuando los datos lo permiten) con las cuentas oficiales de la SEC. Una empresa entra cuando su último cierre está al menos un 25 % por debajo de esa media, su salud financiera no está calificada como frágil y la fiabilidad de sus datos no es baja."),
               ("¿Cada cuánto se actualiza?", "Cada día de mercado, después del cálculo con los precios de cierre. Arriba se indica la fecha del último cierre."),
               ("¿Es una recomendación de compra?", "No. Es información general de un modelo simplificado. Un precio bajo puede reflejar problemas reales que el modelo no ve, y las estimaciones pueden ser erróneas o estar desfasadas. Invertir conlleva riesgo de perder dinero.")]
        o += "<h2>Cómo leer esta lista</h2>\n<p>Un margen de seguridad grande es un motivo para mirar más de cerca, no para comprar: un precio barato puede reflejar problemas reales (una trampa de valor). Abre cada empresa para ver los métodos de su estimación, cuánto discrepan, sus escenarios y su próxima revisión. <a href=\"/valor-intrinseco/margen-de-seguridad.html\">Cómo se calcula el margen de seguridad</a>.</p>\n<h2>Preguntas frecuentes</h2>\n"
    for q, a in faq:
        o += f"<h3>{html.escape(q)}</h3>\n<p>{html.escape(a)}</p>\n"
    if en:
        o += f'<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/">All {T} companies</a></p>\n<p><a href="{ruta_es}">Ver en español</a></p>\n'
    else:
        o += f'<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/">Las {T} empresas</a></p>\n<p><a href="{ruta_en}">View in English</a></p>\n'
    o += pie(en)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": titulo, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es", "dateModified": HOY,
         "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}},
         "mainEntity": {"@type": "ItemList", "numberOfItems": N, "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "name": f"{nom} ({t})", "url": SITIO + (f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html")}
             for i, (t, nom, c) in enumerate(sel)]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": h1, "item": SITIO + canon}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o



RUTA_DCF_ES, RUTA_DCF_EN = "/valor-intrinseco/flujo-de-caja-descontado.html", "/en/intrinsic-value/discounted-cash-flow.html"


def _dcf_pasos(f0, g, r, term=0.025):
    """Mismo cálculo que dcf() de scripts/engine.py, año a año, para enseñarlo en la página."""
    filas, f, v = [], f0, 0.0
    for y in range(1, 11):
        gy = g if y <= 5 else g / 2
        f *= 1 + gy
        pv = f / (1 + r) ** y
        v += pv
        filas.append((y, gy, f, pv))
    tv = f * (1 + term) / (r - term)
    tv_pv = tv / (1 + r) ** 10
    return filas, v, tv, tv_pv, v + tv_pv


def dcf_pagina(en, filas):
    """Página «Valoración por flujos de caja descontados / Discounted cash flow valuation»: explica el método DCF tal como
    lo usa el modelo (parámetros reales de scripts/engine.py), con un ejemplo año a año de una empresa real con los datos de
    hoy y la tabla de las principales empresas. Información, no asesoramiento."""
    canon = RUTA_DCF_EN if en else RUTA_DCF_ES
    con = [(t, nom, c) for t, nom, c in filas if isinstance(c["v"].get("dcf"), (int, float)) and c["v"]["dcf"] > 0
           and all(isinstance(c["v"].get(k), (int, float)) for k in ("fcfps", "g", "r"))]
    ej = next((x for x in con if x[0] == "AAPL"), con[0] if con else None)
    fechas = sorted({M.get(t, {}).get("d", "") for t, _, _ in filas if M.get(t, {}).get("d")})
    fecha = fechas[-1] if fechas else HOY
    N = len(con)
    pct = (lambda x: f"{x * 100:.1f}%") if en else (lambda x: f"{x * 100:.1f} %".replace(".", ","))
    usd = (lambda x: f"${n(x, True)}") if en else (lambda x: f"{n(x, False)} $")
    if en:
        titulo = "Discounted cash flow (DCF) valuation: how it works, with a real example | Equity Intrinsic"
        desc = f"How a discounted cash flow valuation estimates what a stock is worth: free cash flow, growth, discount rate and terminal value, with a year-by-year example and DCF estimates for {N} U.S. companies (close of {fecha}). Information, not advice."
        h1 = "Discounted cash flow (DCF) valuation, step by step"
    else:
        titulo = "Valoración por flujos de caja descontados (DCF): cómo funciona, con un ejemplo real | Equity Intrinsic"
        desc = f"Cómo estima un descuento de flujos de caja (DCF) lo que vale una acción: flujo de caja libre, crecimiento, tasa de descuento y valor terminal, con un ejemplo año a año y la estimación DCF de {N} empresas de EE. UU. (cierre del {fecha}). Información, no asesoramiento."
        h1 = "Valoración por flujos de caja descontados (DCF), paso a paso"
    o = cabecera(en, titulo, desc, canon, RUTA_DCF_ES, RUTA_DCF_EN)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += "<p>A discounted cash flow (DCF) valuation estimates what a company is worth today by adding up the cash it is expected to generate in the future, with each future dollar <b>discounted</b> (worth less) the further away it is. It is one of the methods behind every intrinsic value estimate on Equity Intrinsic, and below you can see exactly how we calculate it, with real numbers.</p>\n"
        o += '<div class="planbox"><h2>See the DCF of any U.S. company, free</h2><p>Free account: verdict and estimated value of every company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/">All companies</a></p><p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n'
        o += "<h2>The 4 ingredients of our DCF</h2>\n<ol>\n"
        o += "<li><b>Free cash flow per share.</b> Operating cash flow minus capital expenditure (capex), from the company's official SEC filings. We use the average of the last 3 years (7 for cyclical companies) to avoid relying on one unusual year, divided by the number of shares.</li>\n"
        o += "<li><b>Growth.</b> The company's own earnings-per-share growth over the last years, capped between 0% and 12% a year (3% for cyclical companies). It applies in full for years 1 to 5 and at half the rate for years 6 to 10.</li>\n"
        o += "<li><b>Discount rate.</b> What an investor asks for taking the risk: the official 10-year U.S. Treasury yield plus the stock's beta (how much it moves compared with the market over the last 5 years) times a 5.5% equity risk premium, kept between 7.5% and 13% (10% when there is not enough price history to measure the beta).</li>\n"
        o += "<li><b>Terminal value.</b> After year 10 we assume the cash flow keeps growing forever at 2.5% a year, close to long-run inflation, and discount that value back to today.</li>\n</ol>\n"
        o += "<p>The DCF result is then averaged with the other methods available for each company (Graham formula, historical multiples and others), because each method has blind spots.</p>\n"
    else:
        o += "<p>Una valoración por flujos de caja descontados (DCF, por sus siglas en inglés) estima lo que vale hoy una empresa sumando el dinero que se espera que genere en el futuro, y cada dólar futuro se <b>descuenta</b> (vale menos) cuanto más lejos está. Es uno de los métodos de cada estimación de valor intrínseco de Equity Intrinsic, y aquí puedes ver exactamente cómo lo calculamos, con cifras reales.</p>\n"
        o += '<div class="planbox"><h2>Mira el DCF de cualquier empresa de EE. UU., gratis</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa, mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/">Todas las empresas</a></p><p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n'
        o += "<h2>Los 4 ingredientes de nuestro DCF</h2>\n<ol>\n"
        o += "<li><b>Flujo de caja libre por acción.</b> Flujo de caja de las operaciones menos la inversión en activos (capex), de las cuentas oficiales de la empresa en la SEC. Usamos la media de los 3 últimos años (7 en empresas cíclicas) para no depender de un año raro, dividida entre el número de acciones.</li>\n"
        o += "<li><b>Crecimiento.</b> El crecimiento del beneficio por acción de la propia empresa en los últimos años, limitado entre el 0 % y el 12 % anual (3 % en empresas cíclicas). Se aplica entero los años 1 a 5 y a la mitad los años 6 a 10.</li>\n"
        o += "<li><b>Tasa de descuento.</b> Lo que exige un inversor por asumir el riesgo: la rentabilidad oficial del bono del Tesoro de EE. UU. a 10 años más la beta de la acción (cuánto se mueve frente al mercado en los últimos 5 años) por una prima de riesgo del 5,5 %, entre el 7,5 % y el 13 % (un 10 % si no hay historial de precios suficiente para medir la beta).</li>\n"
        o += "<li><b>Valor terminal.</b> A partir del año 10 suponemos que el flujo de caja sigue creciendo para siempre al 2,5 % anual, cerca de la inflación a largo plazo, y ese valor también se descuenta a hoy.</li>\n</ol>\n"
        o += "<p>Después, el resultado del DCF se promedia con los demás métodos disponibles para cada empresa (fórmula de Graham, múltiplos históricos y otros), porque cada método tiene puntos ciegos.</p>\n"
    if ej:
        t, nom, c = ej
        v = c["v"]
        pasos, suma, tv, tv_pv, tot = _dcf_pasos(v["fcfps"], v["g"], v["r"])
        pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
        if en:
            o += f'<h2>Real example: {html.escape(nom)} ({t})</h2>\n<p>With today\'s data: free cash flow per share <b>{usd(v["fcfps"])}</b>, growth <b>{pct(v["g"])}</b> a year, discount rate <b>{pct(v["r"])}</b>' + (f' (beta {v["beta"]:.2f})' if isinstance(v.get("beta"), (int, float)) else "") + '.</p>\n'
            o += '<table class="tb"><tr><th>Year</th><th>Growth</th><th>Free cash flow per share</th><th>Value today</th></tr>\n'
            for y, gy, f, pv in pasos:
                o += f"<tr><td>{y}</td><td>{pct(gy)}</td><td>{usd(f)}</td><td>{usd(pv)}</td></tr>\n"
            o += "</table>\n"
            o += f'<p>Years 1-10 add up to <b>{usd(suma)}</b> in today\'s money. The terminal value (year 10 onwards, growing 2.5%) is {usd(tv)}, worth <b>{usd(tv_pv)}</b> today. DCF estimate: <b>{usd(tot)}</b> per share, against a last close of <b>{usd(c["p"])}</b>. Small differences of a few cents with the company page come from rounding.</p>\n'
            o += f'<p>The DCF is only one of the methods: see the <a href="{pre}">full intrinsic value estimate of {html.escape(nom)}</a>, with its other methods, scenarios and margin of safety.</p>\n'
        else:
            o += f'<h2>Ejemplo real: {html.escape(nom)} ({t})</h2>\n<p>Con los datos de hoy: flujo de caja libre por acción <b>{usd(v["fcfps"])}</b>, crecimiento <b>{pct(v["g"])}</b> anual, tasa de descuento <b>{pct(v["r"])}</b>' + (f' (beta {str(round(v["beta"], 2)).replace(".", ",")})' if isinstance(v.get("beta"), (int, float)) else "") + '.</p>\n'
            o += '<table class="tb"><tr><th>Año</th><th>Crecimiento</th><th>Flujo de caja libre por acción</th><th>Valor hoy</th></tr>\n'
            for y, gy, f, pv in pasos:
                o += f"<tr><td>{y}</td><td>{pct(gy)}</td><td>{usd(f)}</td><td>{usd(pv)}</td></tr>\n"
            o += "</table>\n"
            o += f'<p>Los años 1 a 10 suman <b>{usd(suma)}</b> en dinero de hoy. El valor terminal (del año 10 en adelante, creciendo un 2,5 %) es de {usd(tv)}, que hoy valen <b>{usd(tv_pv)}</b>. Estimación DCF: <b>{usd(tot)}</b> por acción, frente a un último cierre de <b>{usd(c["p"])}</b>. Las diferencias de unos céntimos con la ficha de la empresa son de redondeo.</p>\n'
            o += f'<p>El DCF es solo uno de los métodos: mira la <a href="{pre}">estimación completa del valor intrínseco de {html.escape(nom)}</a>, con sus otros métodos, escenarios y margen de seguridad.</p>\n'
    top = con[:25]
    if top:
        if en:
            o += f'<h2>DCF estimate of the main U.S. companies</h2>\n<p>Last close: <b>{fecha}</b>. The DCF alone is not our final estimate; open each company to see all its methods.</p>\n'
            o += '<table class="tb"><tr><th>Company</th><th>Last close</th><th>DCF per share</th><th>Discount rate</th></tr>\n'
        else:
            o += f'<h2>Estimación DCF de las principales empresas de EE. UU.</h2>\n<p>Último cierre: <b>{fecha}</b>. El DCF por sí solo no es nuestra estimación final; abre cada empresa para ver todos sus métodos.</p>\n'
            o += '<table class="tb"><tr><th>Empresa</th><th>Último cierre</th><th>DCF por acción</th><th>Tasa de descuento</th></tr>\n'
        for t, nom, c in top:
            pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
            o += f'<tr><td><a href="{pre}">{html.escape(nom)} ({t})</a></td><td>{usd(c["p"])}</td><td>{usd(c["v"]["dcf"])}</td><td>{pct(c["v"]["r"])}</td></tr>\n'
        o += "</table>\n"
    if en:
        faq = [("What is a discounted cash flow (DCF) valuation?", "A way to estimate what a business is worth today by projecting the free cash flow it will generate and discounting each future year back to today with a rate that reflects risk."),
               ("Why discount future cash?", "A dollar received in ten years is worth less than a dollar today: it could have been invested in the meantime, and it is less certain. The discount rate measures both."),
               ("What are the weak points of a DCF?", "It is very sensitive to growth and the discount rate: a small change moves the result a lot. It does not work for companies with negative free cash flow, which is why we average it with other methods and show pessimistic and optimistic scenarios."),
               ("Is a stock below its DCF a buy?", "No. It is general information from a simplified model with public data that can be wrong or out of date. A low price can reflect real problems the model does not see. Investing involves the risk of losing money.")]
        o += "<h2>Frequently asked questions</h2>\n"
    else:
        faq = [("¿Qué es una valoración por flujos de caja descontados (DCF)?", "Una forma de estimar lo que vale hoy un negocio proyectando el flujo de caja libre que generará y descontando cada año futuro a hoy con una tasa que refleja el riesgo."),
               ("¿Por qué se descuenta el dinero futuro?", "Un dólar que llega dentro de diez años vale menos que un dólar hoy: se podría haber invertido mientras tanto y es menos seguro. La tasa de descuento mide las dos cosas."),
               ("¿Qué puntos débiles tiene el DCF?", "Es muy sensible al crecimiento y a la tasa de descuento: un cambio pequeño mueve mucho el resultado. No sirve para empresas con flujo de caja libre negativo; por eso lo promediamos con otros métodos y mostramos escenarios pesimista y optimista."),
               ("¿Una acción por debajo de su DCF es una compra?", "No. Es información general de un modelo simplificado con datos públicos que pueden ser erróneos o estar desfasados. Un precio bajo puede reflejar problemas reales que el modelo no ve. Invertir conlleva riesgo de perder dinero.")]
        o += "<h2>Preguntas frecuentes</h2>\n"
    for q, a in faq:
        o += f"<h3>{html.escape(q)}</h3>\n<p>{html.escape(a)}</p>\n"
    if en:
        o += f'<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a></p>\n<p><a href="/en/intrinsic-value/">All companies</a> · <a href="/en/learn.html">Learn</a> · <a href="{RUTA_FA_EN}">Fundamental analysis for beginners</a> · <a href="{RUTA_DCF_ES}">Ver en español</a></p>\n'
    else:
        o += f'<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a></p>\n<p><a href="/valor-intrinseco/">Todas las empresas</a> · <a href="/aprender.html">Aprender</a> · <a href="{RUTA_FA_ES}">Análisis fundamental para principiantes</a> · <a href="{RUTA_DCF_EN}">View in English</a></p>\n'
    o += pie(en)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es", "dateModified": HOY,
         "author": {"@type": "Organization", "name": "Equity Intrinsic"},
         "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": h1, "item": SITIO + canon}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o


RUTA_MS_ES, RUTA_MS_EN = "/valor-intrinseco/margen-de-seguridad.html", "/en/intrinsic-value/margin-of-safety.html"


def margen_pagina(en, filas):
    """Página «Margen de seguridad en inversión / Margin of safety»: qué es, la fórmula y la regla real del modelo
    (25 %, salud no frágil, fiabilidad no baja: calc()), un ejemplo de hoy con una empresa real, cuántas empresas hay
    en cada tramo de margen y las de mayor margen. Información, no asesoramiento."""
    canon = RUTA_MS_EN if en else RUTA_MS_ES
    con = [(t, nom, c) for t, nom, c in filas if c["iv"] and c["mg"] is not None]
    comp = sorted([x for x in con if x[2]["verdict"] == "COMPRAR"], key=lambda x: -x[2]["mg"])
    N, T = len(comp), len(filas)
    t25 = sum(1 for x in con if x[2]["mg"] >= 25)
    t0 = sum(1 for x in con if 0 <= x[2]["mg"] < 25)
    tneg = sum(1 for x in con if x[2]["mg"] < 0)
    ej = next((x for x in con if x[0] in lista and x[2]["verdict"] == "COMPRAR" and len(x[2]["ms"]) >= 2), None) or \
         next((x for x in con if x[0] == "AAPL"), con[0] if con else None)
    fechas = sorted({M.get(t, {}).get("d", "") for t, _, _ in filas if M.get(t, {}).get("d")})
    fecha = fechas[-1] if fechas else HOY
    usd = (lambda x: f"${n(x, True)}") if en else (lambda x: f"{n(x, False)} $")
    pc = (lambda x: f"{x:.0f}%") if en else (lambda x: f"{x:.0f} %")
    if en:
        titulo = "Margin of safety in investing: what it is, how to calculate it and stocks that have it today | Equity Intrinsic"
        desc = f"What the margin of safety is, the formula, a real example and the {N} U.S. stocks that close at least 25% below their estimated intrinsic value today (close of {fecha}). Information, not advice."
        h1 = "Margin of safety in investing: what it is and how to calculate it"
    else:
        titulo = "Margen de seguridad en inversión: qué es, cómo se calcula y qué acciones lo tienen hoy | Equity Intrinsic"
        desc = f"Qué es el margen de seguridad, la fórmula, un ejemplo real y las {N} acciones de EE. UU. que hoy cierran al menos un 25 % por debajo de su valor intrínseco estimado (cierre del {fecha}). Información, no asesoramiento."
        h1 = "Margen de seguridad en inversión: qué es y cómo se calcula"
    o = cabecera(en, titulo, desc, canon, RUTA_MS_ES, RUTA_MS_EN)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += "<p>The <b>margin of safety</b> is the gap between what a business is estimated to be worth (its intrinsic value) and the price you pay for it. The idea comes from Benjamin Graham, Warren Buffett's teacher: since any estimate can be wrong, buy only when the price leaves enough room for that error. Below you can see the formula, the exact rule our model uses and which U.S. stocks have a margin of safety today.</p>\n"
        o += '<div class="planbox"><h2>See the margin of safety of any U.S. company, free</h2><p>Free account: verdict and estimated value of every company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a></p><p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n'
        o += "<h2>The formula</h2>\n<p><b>Margin of safety = (intrinsic value − price) ÷ intrinsic value × 100</b></p>\n"
        o += "<p>If a company is estimated to be worth $100 a share and trades at $70, its margin of safety is 30%. If it trades at $110, there is no margin: the price is above the estimate. The <b>entry price</b> is the price that gives a 25% margin, that is, intrinsic value × 0.75.</p>\n"
        o += "<h2>The rule our model uses</h2>\n<ul>\n<li>Intrinsic value is the average of the valuation methods available for each company (discounted cash flow, Graham formula, peer multiples and others when the data allows), from official SEC filings.</li>\n"
        o += "<li>A company is labeled <b>“Opportunity per the model”</b> when it closes at least <b>25%</b> below that average and its financial health is not rated weak. If its data reliability is low, it is labeled “Cheap, but data to review” instead.</li>\n"
        o += "<li>Between 0% and 25% it is <b>“Better to wait”</b>; below 0% (price above the estimate) it is <b>“Expensive right now”</b>.</li>\n</ul>\n"
    else:
        o += "<p>El <b>margen de seguridad</b> es la distancia entre lo que se estima que vale un negocio (su valor intrínseco) y el precio que pagas por él. La idea es de Benjamin Graham, el maestro de Warren Buffett: como cualquier estimación puede fallar, compra solo cuando el precio deja sitio suficiente para ese error. Aquí tienes la fórmula, la regla exacta que usa nuestro modelo y qué acciones de EE. UU. tienen hoy margen de seguridad.</p>\n"
        o += '<div class="planbox"><h2>Mira el margen de seguridad de cualquier empresa de EE. UU., gratis</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa, mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a></p><p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n'
        o += "<h2>La fórmula</h2>\n<p><b>Margen de seguridad = (valor intrínseco − precio) ÷ valor intrínseco × 100</b></p>\n"
        o += "<p>Si se estima que una empresa vale 100 $ por acción y cotiza a 70 $, su margen de seguridad es del 30 %. Si cotiza a 110 $, no hay margen: el precio está por encima de la estimación. El <b>precio de entrada</b> es el que da un margen del 25 %, es decir, valor intrínseco × 0,75.</p>\n"
        o += "<h2>La regla que usa nuestro modelo</h2>\n<ul>\n<li>El valor intrínseco es la media de los métodos de valoración disponibles para cada empresa (flujo de caja descontado, fórmula de Graham, múltiplos de empresas parecidas y otros cuando los datos lo permiten), con las cuentas oficiales de la SEC.</li>\n"
        o += "<li>Una empresa se marca como <b>«Oportunidad según el modelo»</b> cuando cierra al menos un <b>25 %</b> por debajo de esa media y su salud financiera no está calificada como frágil. Si la fiabilidad de sus datos es baja, se marca en cambio «Barata, pero con datos por revisar».</li>\n"
        o += "<li>Entre el 0 % y el 25 % es <b>«Mejor esperar»</b>; por debajo de 0 % (precio por encima de la estimación) es <b>«Cara ahora»</b>.</li>\n</ul>\n"
    if ej:
        t, nom, c = ej
        pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
        nm = {k: (e if en else s) for k, s, e in MET}
        o += (f"<h2>Real example: {html.escape(nom)} ({t})</h2>\n" if en else f"<h2>Ejemplo real: {html.escape(nom)} ({t})</h2>\n")
        o += '<table class="tb"><tr><th>' + ("Method" if en else "Método") + "</th><th>" + ("Value per share" if en else "Valor por acción") + "</th></tr>\n"
        for k, x in c["ms"]:
            o += f"<tr><td>{html.escape(nm.get(k, k))}</td><td>{usd(x)}</td></tr>\n"
        o += "</table>\n"
        if en:
            o += f'<p>Average (intrinsic value): <b>{usd(c["iv"])}</b>. Last close: <b>{usd(c["p"])}</b>. Margin of safety: ({usd(c["iv"])} − {usd(c["p"])}) ÷ {usd(c["iv"])} = <b>{pc(c["mg"])}</b>. Entry price (25% margin): <b>{usd(c["iv"] * 0.75)}</b>. Model label: <b>{html.escape(VER.get(c["verdict"], ("-", "-"))[1])}</b>. <a href="{pre}">See the full page of {html.escape(nom)}</a>.</p>\n'
        else:
            o += f'<p>Media (valor intrínseco): <b>{usd(c["iv"])}</b>. Último cierre: <b>{usd(c["p"])}</b>. Margen de seguridad: ({usd(c["iv"])} − {usd(c["p"])}) ÷ {usd(c["iv"])} = <b>{pc(c["mg"])}</b>. Precio de entrada (margen del 25 %): <b>{usd(c["iv"] * 0.75)}</b>. Etiqueta del modelo: <b>{html.escape(VER.get(c["verdict"], ("-", "-"))[0])}</b>. <a href="{pre}">Ver la ficha completa de {html.escape(nom)}</a>.</p>\n'
    if en:
        o += f"<h2>Margin of safety of U.S. stocks today</h2>\n<p>Of the {len(con)} companies with an estimate (close of {fecha}): <b>{t25}</b> have a margin of 25% or more, <b>{t0}</b> between 0% and 25%, and <b>{tneg}</b> trade above their estimate. <b>{N}</b> of them meet the full rule and are labeled “Opportunity per the model”. These are the ones with the largest margin:</p>\n"
        o += '<table class="tb"><tr><th>Company</th><th>Last close</th><th>Intrinsic value</th><th>Margin of safety</th><th>Entry price</th></tr>\n'
    else:
        o += f"<h2>Margen de seguridad de las acciones de EE. UU. hoy</h2>\n<p>De las {len(con)} empresas con estimación (cierre del {fecha}): <b>{t25}</b> tienen un margen del 25 % o más, <b>{t0}</b> entre el 0 % y el 25 %, y <b>{tneg}</b> cotizan por encima de su estimación. <b>{N}</b> cumplen la regla completa y llevan la etiqueta «Oportunidad según el modelo». Estas son las de mayor margen:</p>\n"
        o += '<table class="tb"><tr><th>Empresa</th><th>Último cierre</th><th>Valor intrínseco</th><th>Margen de seguridad</th><th>Precio de entrada</th></tr>\n'
    for t, nom, c in comp[:15]:
        pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
        o += f'<tr><td><a href="{pre}">{html.escape(nom)} ({t})</a></td><td>{usd(c["p"])}</td><td>{usd(c["iv"])}</td><td>{pc(c["mg"])}</td><td>{usd(c["iv"] * 0.75)}</td></tr>\n'
    o += "</table>\n"
    if en:
        o += f'<p><a href="/en/intrinsic-value/undervalued-stocks.html">See all {N} with their financial health</a></p>\n'
        o += "<h2>When a big margin is a warning</h2>\n<p>A large margin of safety is a cushion, but it can also be an alarm. If the price has fallen sharply and the margin jumps, the market may know something that past accounts do not show yet (a business problem, a new competitor, a technology change). Intrinsic value is calculated with yesterday's data; the price includes tomorrow's expectations. That is why we also look at financial health and data reliability, and why a cheap stock can be a value trap.</p>\n"
        faq = [("What is the margin of safety?", "The difference between the estimated intrinsic value of a stock and its price, as a percentage of the estimate. It is the room left for the estimate to be wrong."),
               ("How do you calculate the margin of safety?", "(Intrinsic value − price) ÷ intrinsic value × 100. With a value of $100 and a price of $70, the margin is 30%."),
               ("What margin of safety is enough?", "There is no universal number. Our model asks for at least 25%, together with financial health that is not weak and reliable data. Some investors ask for more on riskier businesses."),
               ("Is a stock with a big margin of safety a buy?", "No. It is general information from a simplified model with public data that can be wrong or out of date. A low price can reflect real problems the model does not see. Investing involves the risk of losing money.")]
        o += "<h2>Frequently asked questions</h2>\n"
    else:
        o += f'<p><a href="/valor-intrinseco/acciones-infravaloradas.html">Ver las {N} con su salud financiera</a></p>\n'
        o += "<h2>Cuándo un margen grande es una alarma</h2>\n<p>Un margen de seguridad grande es un colchón, pero también puede ser una señal de alarma. Si el precio ha caído mucho de golpe y el margen se dispara, a veces el mercado sabe algo que las cuentas pasadas aún no reflejan (un problema de negocio, un competidor nuevo, un cambio tecnológico). El valor intrínseco se calcula con datos de ayer; el precio incorpora las expectativas de mañana. Por eso miramos también la salud financiera y la fiabilidad de los datos, y por eso una acción barata puede ser una trampa de valor.</p>\n"
        faq = [("¿Qué es el margen de seguridad?", "La diferencia entre el valor intrínseco estimado de una acción y su precio, en porcentaje de la estimación. Es el espacio que queda para que la estimación se equivoque."),
               ("¿Cómo se calcula el margen de seguridad?", "(Valor intrínseco − precio) ÷ valor intrínseco × 100. Con un valor de 100 $ y un precio de 70 $, el margen es del 30 %."),
               ("¿Qué margen de seguridad es suficiente?", "No hay un número universal. Nuestro modelo pide al menos un 25 %, junto con una salud financiera que no sea frágil y datos fiables. Algunos inversores piden más en negocios más arriesgados."),
               ("¿Una acción con mucho margen de seguridad es una compra?", "No. Es información general de un modelo simplificado con datos públicos que pueden ser erróneos o estar desfasados. Un precio bajo puede reflejar problemas reales que el modelo no ve. Invertir conlleva riesgo de perder dinero.")]
        o += "<h2>Preguntas frecuentes</h2>\n"
    for q, a in faq:
        o += f"<h3>{html.escape(q)}</h3>\n<p>{html.escape(a)}</p>\n"
    if en:
        o += f'<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/discounted-cash-flow.html">How a DCF valuation works</a></p>\n<p><a href="/en/intrinsic-value/">All {T} companies</a> · <a href="/en/learn.html">Learn</a> · <a href="{RUTA_FA_EN}">Fundamental analysis for beginners</a> · <a href="{RUTA_MS_ES}">Ver en español</a></p>\n'
    else:
        o += f'<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/flujo-de-caja-descontado.html">Cómo funciona la valoración DCF</a></p>\n<p><a href="/valor-intrinseco/">Las {T} empresas</a> · <a href="/aprender.html">Aprender</a> · <a href="{RUTA_FA_ES}">Análisis fundamental para principiantes</a> · <a href="{RUTA_MS_EN}">View in English</a></p>\n'
    o += pie(en)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es", "dateModified": HOY,
         "author": {"@type": "Organization", "name": "Equity Intrinsic"},
         "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": h1, "item": SITIO + canon}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o


RUTA_13F_ES, RUTA_13F_EN = "/valor-intrinseco/grandes-fondos-13f.html", "/en/intrinsic-value/13f-big-funds.html"


def fondos_pagina(en):
    """Página «Grandes fondos 13F / 13F filings of the big funds»: qué es el formulario 13F de la SEC, qué acciones
    repiten los grandes gestores, qué compraron y vendieron en el último trimestre (data/13f.json, motor funds.py) y,
    al lado, el margen de seguridad de nuestro modelo cuando la empresa tiene ficha (PARES). Información, no asesoramiento."""
    p13 = raiz / "data/13f.json"
    if not p13.exists():
        return None
    F = json.loads(p13.read_text(encoding="utf-8"))
    mans = F.get("managers") or []
    if not mans or not F.get("top"):
        return None
    canon = RUTA_13F_EN if en else RUTA_13F_ES
    N = F.get("total") or sum(1 for m in mans if not m.get("stale"))
    q = F.get("quarter", "")
    trim = q.replace("-T", " Q") if en else q.replace("-T", " T")
    if "Q" in trim and en:
        a, b = trim.split(" Q")
        trim = f"Q{b} {a}"
    elif " T" in trim:
        a, b = trim.split(" T")
        trim = f"{b}.º trimestre de {a}"
    per = max((m.get("period", "") for m in mans if not m.get("stale")), default="")
    pc = (lambda x: f"{x:.1f}%") if en else (lambda x: f"{n(x, False, 1)} %")
    VE = 1 if en else 0

    def celda_modelo(t):
        if t and t in PARES:
            nom, c = PARES[t]
            pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
            if c.get("mg") is None:
                return f'<a href="{pre}">{"See page" if en else "Ver ficha"}</a>'
            return f'<a href="{pre}">{pc(c["mg"])} · {html.escape(VER.get(c["verdict"], ("-", "-"))[VE])}</a>'
        return "—"

    def tabla(lista_, col):
        s = '<div style="overflow-x:auto"><table class="tb"><tr><th>' + ("Company" if en else "Empresa") + f"</th><th>{col}</th><th>" + \
            ("Margin of safety per our model" if en else "Margen de seguridad según nuestro modelo") + "</th></tr>\n"
        for x in lista_[:12]:
            t = x.get("ticker")
            s += f'<tr><td>{html.escape(x.get("name", ""))}{" (" + t + ")" if t else ""}</td><td>{x.get("funds", 0)}</td><td>{celda_modelo(t)}</td></tr>\n'
        return s + "</table></div>\n"

    if en:
        titulo = f"13F filings: what the big funds own and bought | Equity Intrinsic"
        desc = f"What SEC Form 13F is and what {N} famous funds (Buffett, Dalio, Tepper…) own, bought and sold in {trim}, with our model's margin of safety."
        h1 = f"13F filings: what the big funds own, bought and sold ({trim})"
    else:
        titulo = f"Grandes fondos 13F: qué tienen, compran y venden | Equity Intrinsic"
        desc = f"Qué es el formulario 13F y qué tienen, compraron y vendieron {N} grandes fondos (Buffett, Dalio, Tepper…) en el {trim}, con el margen de seguridad del modelo."
        h1 = f"Grandes fondos 13F: qué tienen, qué compran y qué venden ({trim})"
    o = cabecera(en, titulo, desc, canon, RUTA_13F_ES, RUTA_13F_EN)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += f"<p>Every quarter, investment managers with more than $100 million in U.S. stocks must tell the SEC what they own, on <b>Form 13F</b>, within 45 days after the quarter ends. That is how we know what Warren Buffett, Ray Dalio or Stanley Druckenmiller hold. Below: the stocks that {N} big funds repeat the most, what they bought and sold in their latest filing (period ending {per}), and, next to each one, the margin of safety our model estimates today.</p>\n"
        o += '<div class="planbox"><h2>Check any of these companies, free</h2><p>Free account: verdict and estimated value of every U.S. company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/legends-table/">Open the Legends Table</a></p><p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n'
        o += f"<h2>The stocks the big funds repeat the most</h2>\n<p>How many of the {N} funds have each company among their 15 largest positions:</p>\n" + tabla(F["top"], "Funds")
        o += f"<h2>What they bought the most in {trim}</h2>\n<p>Number of funds that opened a new position or increased it by 20% or more:</p>\n" + tabla(F.get("buys") or [], "Funds buying")
        o += f"<h2>What they sold the most in {trim}</h2>\n<p>Number of funds that cut a position by 20% or more or sold it completely:</p>\n" + tabla(F.get("sells") or [], "Funds selling")
        o += "<h2>The funds we follow</h2>\n"
        o += '<div style="overflow-x:auto"><table class="tb"><tr><th>Manager</th><th>Fund</th><th>Period</th><th>Positions</th><th>Largest position</th></tr>\n'
    else:
        o += f"<p>Cada trimestre, los gestores con más de 100 millones de dólares en acciones de EE. UU. tienen que contar a la SEC qué tienen, con el <b>formulario 13F</b>, como mucho 45 días después del cierre del trimestre. Así se sabe qué tienen Warren Buffett, Ray Dalio o Stanley Druckenmiller. Aquí tienes las acciones que más repiten {N} grandes fondos, qué compraron y vendieron en su último informe (periodo cerrado el {per}) y, al lado de cada una, el margen de seguridad que estima hoy nuestro modelo.</p>\n"
        o += '<div class="planbox"><h2>Consulta gratis cualquiera de estas empresas</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa de EE. UU., mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/mesa-de-las-leyendas/">Abrir la Mesa de las Leyendas</a></p><p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n'
        o += f"<h2>Las acciones que más repiten los grandes fondos</h2>\n<p>En cuántos de los {N} fondos está cada empresa entre sus 15 mayores posiciones:</p>\n" + tabla(F["top"], "Fondos")
        o += f"<h2>Lo que más compraron en el {trim}</h2>\n<p>Número de fondos que abrieron una posición nueva o la subieron un 20 % o más:</p>\n" + tabla(F.get("buys") or [], "Fondos que compran")
        o += f"<h2>Lo que más vendieron en el {trim}</h2>\n<p>Número de fondos que bajaron una posición un 20 % o más o la vendieron entera:</p>\n" + tabla(F.get("sells") or [], "Fondos que venden")
        o += "<h2>Los fondos que seguimos</h2>\n"
        o += '<div style="overflow-x:auto"><table class="tb"><tr><th>Gestor</th><th>Fondo</th><th>Periodo</th><th>Posiciones</th><th>Mayor posición</th></tr>\n'
    for m in mans:
        pos = m.get("positions") or []
        mayor = pos[0] if pos else None
        my = (f'{html.escape(mayor.get("name", ""))}{" (" + mayor["ticker"] + ")" if mayor.get("ticker") else ""} · {pc(mayor.get("pct", 0))}') if mayor else "—"
        nota = (" (older filing)" if en else " (informe antiguo)") if m.get("stale") else ""
        o += f'<tr><td>{html.escape(m.get("who", ""))}</td><td>{html.escape(m.get("name", ""))}</td><td>{m.get("period", "")}{nota}</td><td>{m.get("count", 0)}</td><td>{my}</td></tr>\n'
    o += "</table></div>\n"
    o += (f'<p><a href="{RUTA_BRK_EN}">See every holding in Warren Buffett\'s portfolio (Berkshire Hathaway) →</a></p>\n' if en else
          f'<p><a href="{RUTA_BRK_ES}">Ver todas las posiciones de la cartera de Warren Buffett (Berkshire Hathaway) →</a></p>\n')
    if en:
        o += "<h2>What a 13F does not tell you</h2>\n<ul>\n<li>It arrives late: up to 45 days after the quarter ends, so the fund may have already sold.</li>\n<li>It only shows long positions in U.S.-listed stocks and some other securities: no short positions, no cash, no bonds and no foreign shares.</li>\n<li>It does not say why they bought or at what price.</li>\n</ul>\n<p>That is why copying a fund blindly is risky. A better use: take its ideas as a starting point and check if the price still leaves a margin of safety. <a href=\"/en/intrinsic-value/margin-of-safety.html\">How the margin of safety is calculated</a>.</p>\n"
        faq = [("What is a 13F filing?", "A quarterly report that investment managers with more than $100 million in qualifying U.S. securities must file with the SEC, listing their long positions at the end of the quarter."),
               ("When are 13F filings published?", "Within 45 days after the end of each calendar quarter: around mid-February, mid-May, mid-August and mid-November."),
               ("Can I copy what Warren Buffett buys?", "You can see what Berkshire Hathaway reported, but with a delay of up to 45 days and without knowing the price or the reason. It is general information, not a recommendation; investing involves the risk of losing money."),
               ("Where does this data come from?", "From the official 13F filings on the SEC's EDGAR system, read automatically by our model and updated when new filings appear.")]
        o += "<h2>Frequently asked questions</h2>\n"
    else:
        o += "<h2>Lo que un 13F no te cuenta</h2>\n<ul>\n<li>Llega tarde: hasta 45 días después de cerrar el trimestre, así que el fondo puede haber vendido ya.</li>\n<li>Solo enseña posiciones largas en acciones que cotizan en EE. UU. y algunos otros valores: no hay posiciones cortas, ni efectivo, ni bonos, ni acciones extranjeras.</li>\n<li>No dice por qué compraron ni a qué precio.</li>\n</ul>\n<p>Por eso copiar a un fondo a ciegas es arriesgado. Un uso mejor: tomar sus ideas como punto de partida y comprobar si el precio todavía deja margen de seguridad. <a href=\"/valor-intrinseco/margen-de-seguridad.html\">Cómo se calcula el margen de seguridad</a>.</p>\n"
        faq = [("¿Qué es el formulario 13F?", "Un informe trimestral que deben presentar a la SEC los gestores con más de 100 millones de dólares en valores de EE. UU. que cuentan para el 13F, con sus posiciones largas al cierre del trimestre."),
               ("¿Cuándo se publican los 13F?", "Como mucho 45 días después de cada trimestre natural: hacia mediados de febrero, mayo, agosto y noviembre."),
               ("¿Puedo copiar lo que compra Warren Buffett?", "Puedes ver lo que declaró Berkshire Hathaway, pero con hasta 45 días de retraso y sin saber el precio ni el motivo. Es información general, no una recomendación; invertir conlleva riesgo de perder dinero."),
               ("¿De dónde salen estos datos?", "De los informes 13F oficiales del sistema EDGAR de la SEC, que nuestro modelo lee de forma automática y actualiza cuando aparecen informes nuevos.")]
        o += "<h2>Preguntas frecuentes</h2>\n"
    for qq, a in faq:
        o += f"<h3>{html.escape(qq)}</h3>\n<p>{html.escape(a)}</p>\n"
    if en:
        o += f'<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a></p>\n<p><a href="/en/legends-table/">Legends Table</a> · <a href="/en/intrinsic-value/">All companies</a> · <a href="/en/learn.html">Learn</a> · <a href="{RUTA_13F_ES}">Ver en español</a></p>\n'
    else:
        o += f'<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a></p>\n<p><a href="/mesa-de-las-leyendas/">Mesa de las Leyendas</a> · <a href="/valor-intrinseco/">Todas las empresas</a> · <a href="/aprender.html">Aprender</a> · <a href="{RUTA_13F_EN}">View in English</a></p>\n'
    o += pie(en)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es", "dateModified": HOY,
         "author": {"@type": "Organization", "name": "Equity Intrinsic"},
         "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": h1, "item": SITIO + canon}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": a}} for qq, a in faq]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o


RUTA_BRK_ES, RUTA_BRK_EN = "/valor-intrinseco/cartera-de-warren-buffett.html", "/en/intrinsic-value/warren-buffett-portfolio.html"
# Nombres del 13F que el lector de tickers de funds.py no reconoce (abreviaturas de la SEC). Solo tickers comprobados.
TICKER_13F = {"Bank Of Amer Corp": "BAC", "Occidental Pete Corp": "OXY", "Verisign Inc": "VRSN", "Ally Finl Inc": "ALLY",
              "Capital One Finl Corp": "COF", "Macys Inc": "M", "D R Horton Inc": "DHI", "Louisiana Pac Corp": "LPX"}


def buffett_pagina(en):
    """Página «Cartera de Warren Buffett / Warren Buffett's portfolio»: las posiciones que Berkshire Hathaway declaró en
    su último 13F (data/13f.json, motor funds.py), juntando las líneas de un mismo emisor con varias clases de acciones
    (p. ej. Alphabet A y C), qué compró, vendió o abrió frente al informe anterior y, al lado, el margen de seguridad
    del modelo cuando la empresa tiene ficha (PARES). Información, no asesoramiento."""
    p13 = raiz / "data/13f.json"
    if not p13.exists():
        return None
    F = json.loads(p13.read_text(encoding="utf-8"))
    brk = next((m for m in F.get("managers") or [] if m.get("id") == 1067983 and not m.get("stale")), None)
    if not brk or not brk.get("positions"):
        return None
    canon = RUTA_BRK_EN if en else RUTA_BRK_ES
    VE = 1 if en else 0
    pc = (lambda x: f"{x:.1f}%") if en else (lambda x: f"{n(x, False, 1)} %")
    def mil(x):
        if x >= 1e9:
            return ("$" + n(x / 1e9, True, 1) + " billion") if en else (n(x / 1e9, False, 1) + " mil millones $")
        if x >= 1e6:
            return ("$" + n(x / 1e6, True, 0) + " million") if en else (n(x / 1e6, False, 0) + " millones $")
        return "< $1 million" if en else "< 1 millón $"
    per, filed = brk.get("period", ""), brk.get("filed", "")
    # una fila por emisor (las clases de acciones distintas tienen CUSIP distinto en el 13F)
    filas, idx = [], {}
    for p in brk["positions"]:
        k = p.get("name", "")
        if k in idx:
            f = filas[idx[k]]
            f["pct"] += p.get("pct", 0)
            f["value"] += p.get("value", 0)
            f["clases"] += 1
            f["acciones"].add(p.get("action"))
            if p.get("delta") is not None:
                f["deltas"].append(p["delta"])
            continue
        idx[k] = len(filas)
        filas.append({"name": k, "ticker": p.get("ticker") or TICKER_13F.get(k), "pct": p.get("pct", 0), "value": p.get("value", 0),
                      "clases": 1, "acciones": {p.get("action")}, "deltas": [p["delta"]] if p.get("delta") is not None else []})
    filas.sort(key=lambda f: -f["value"])
    top5 = sum(f["pct"] for f in filas[:5])
    nuevas = [f for f in filas if f["acciones"] == {"nuevo"}]
    compras = [f for f in filas if "compra" in f["acciones"]]
    ventas = [f for f in filas if "venta" in f["acciones"]]
    cerradas = brk.get("sold") or []

    def accion(f):
        a = f["acciones"]
        if len(a) != 1:
            return "Mixed" if en else "Mixto"
        a = next(iter(a))
        d = f["deltas"]
        rango = ""
        if d and a in ("compra", "venta"):
            lo, hi = min(d), max(d)
            sg = "+" if a == "compra" else ""
            rango = f" ({sg}{lo}%)" if lo == hi else f" ({sg}{lo} to {sg}{hi}%)" if en else f" ({sg}{lo} a {sg}{hi} %)"
            if not en and lo == hi:
                rango = f" ({sg}{lo} %)"
        return {"igual": ("Sin cambios", "No change"), "nuevo": ("Nueva", "New"), "compra": ("Compra", "Bought more"),
                "venta": ("Venta", "Sold some")}.get(a, ("—", "—"))[VE] + rango

    def celda_modelo(t):
        if t and t in PARES:
            nom, c = PARES[t]
            pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
            if c.get("mg") is None:
                return f'<a href="{pre}">{"See page" if en else "Ver ficha"}</a>'
            return f'<a href="{pre}">{pc(c["mg"])} · {html.escape(VER.get(c["verdict"], ("-", "-"))[VE])}</a>'
        return "—"

    def nombre(f):
        s = html.escape(f["name"]) + (f" ({f['ticker']})" if f.get("ticker") else "")
        if f["clases"] > 1:
            s += f' <span class="sm">({f["clases"]} {"share classes" if en else "clases de acciones"})</span>'
        return s

    def lista(fs):
        return ", ".join(f"{html.escape(f['name'])}{' (' + f['ticker'] + ')' if f.get('ticker') else ''}" for f in fs)

    if en:
        titulo = "Warren Buffett's Portfolio (Berkshire 13F) | Equity Intrinsic"
        desc = f"Every stock Berkshire Hathaway reported in its latest 13F (quarter ending {per}): weights, what it bought and sold, and our model's margin of safety."
        h1 = f"Warren Buffett's portfolio: what Berkshire Hathaway owns ({per})"
        cols = ["#", "Company", "Weight", "Value", "Change vs. previous filing", "Margin of safety per our model"]
    else:
        titulo = "Cartera de Warren Buffett: el 13F de Berkshire | Equity Intrinsic"
        desc = f"Todas las acciones que declaró Berkshire Hathaway en su último 13F (trimestre cerrado el {per}): peso, qué compró y vendió y el margen de seguridad del modelo."
        h1 = f"Cartera de Warren Buffett: qué tiene Berkshire Hathaway ({per})"
        cols = ["#", "Empresa", "Peso", "Valor", "Cambio frente al informe anterior", "Margen de seguridad según nuestro modelo"]
    o = cabecera(en, titulo, desc, canon, RUTA_BRK_ES, RUTA_BRK_EN)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += f"<p>Warren Buffett's company, <b>Berkshire Hathaway</b>, filed its latest <b>Form 13F</b> with the SEC on {filed}, for the quarter ending {per}. It lists {brk.get('count', 0)} lines of U.S.-listed stocks ({len(filas)} companies) worth <b>{mil(brk.get('value', 0))}</b>. The five largest holdings make up <b>{pc(top5)}</b> of that portfolio. Below: every holding, how it changed against the previous filing and, next to each one, the margin of safety our model estimates today.</p>\n"
        o += '<div class="planbox"><h2>Check any of these companies, free</h2><p>Free account: verdict and estimated value of every U.S. company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/legends-table/">Value them like Buffett: Legends Table</a></p><p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n'
        o += "<h2>What changed in the latest filing</h2>\n<ul>\n"
        o += f"<li><b>New positions:</b> {lista(nuevas) or 'none'}.</li>\n<li><b>Bought more:</b> {lista(compras) or 'none'}.</li>\n<li><b>Sold part:</b> {lista(ventas) or 'none'}.</li>\n"
        o += f"<li><b>Sold completely:</b> {lista(cerradas) or 'none, compared with the previous filing'}.</li>\n</ul>\n"
        o += "<h2>Every holding in Berkshire's 13F</h2>\n<p>Share classes of the same company are added together. Weight = share of the value reported in the 13F.</p>\n"
    else:
        o += f"<p>La empresa de Warren Buffett, <b>Berkshire Hathaway</b>, presentó a la SEC su último <b>formulario 13F</b> el {filed}, con el trimestre cerrado el {per}. Declara {brk.get('count', 0)} líneas de acciones que cotizan en EE. UU. ({len(filas)} empresas) por valor de <b>{mil(brk.get('value', 0))}</b>. Las cinco mayores posiciones suman el <b>{pc(top5)}</b> de esa cartera. Aquí tienes todas, cómo cambiaron frente al informe anterior y, al lado de cada una, el margen de seguridad que estima hoy nuestro modelo.</p>\n"
        o += '<div class="planbox"><h2>Consulta gratis cualquiera de estas empresas</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa de EE. UU., mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/mesa-de-las-leyendas/">Valóralas como Buffett: Mesa de las Leyendas</a></p><p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n'
        o += "<h2>Qué cambió en el último informe</h2>\n<ul>\n"
        o += f"<li><b>Posiciones nuevas:</b> {lista(nuevas) or 'ninguna'}.</li>\n<li><b>Compró más:</b> {lista(compras) or 'nada'}.</li>\n<li><b>Vendió una parte:</b> {lista(ventas) or 'nada'}.</li>\n"
        o += f"<li><b>Vendió entera:</b> {lista(cerradas) or 'ninguna, frente al informe anterior'}.</li>\n</ul>\n"
        o += "<h2>Todas las posiciones del 13F de Berkshire</h2>\n<p>Las distintas clases de acciones de una misma empresa se suman. Peso = parte del valor declarado en el 13F.</p>\n"
    o += '<div style="overflow-x:auto"><table class="tb"><tr>' + "".join(f"<th>{c}</th>" for c in cols) + "</tr>\n"
    for i, f in enumerate(filas, 1):
        o += f'<tr><td>{i}</td><td>{nombre(f)}</td><td>{pc(f["pct"])}</td><td>{mil(f["value"])}</td><td>{accion(f)}</td><td>{celda_modelo(f.get("ticker"))}</td></tr>\n'
    o += "</table></div>\n"
    if en:
        o += "<h2>What this list does not tell you</h2>\n<ul>\n<li>It arrives late: up to 45 days after the quarter ends, so Berkshire may have already changed it.</li>\n<li>It is not all of Berkshire: the 13F only covers U.S.-listed stocks. It leaves out the companies Berkshire owns outright, its cash and Treasury bills, and its shares listed outside the U.S.</li>\n<li>It does not say at what price they bought or why.</li>\n</ul>\n"
        o += f'<p>Buffett\'s own rule is to buy a good business only when the price leaves a margin of safety. That is what the last column measures: if it is negative, the price today is above the value our model estimates. <a href="/en/intrinsic-value/margin-of-safety.html">How the margin of safety is calculated</a> · <a href="{RUTA_13F_EN}">What 23 big funds own (13F)</a>.</p>\n'
        faq = [("What stocks does Warren Buffett own?", f"In its latest 13F (quarter ending {per}), Berkshire Hathaway's largest holdings were {lista(filas[:5])}, which together make up {pc(top5)} of the reported portfolio."),
               ("How often is Berkshire's portfolio updated?", "Every quarter, through Form 13F, within 45 days after the quarter ends: around mid-February, mid-May, mid-August and mid-November. This page updates when the new filing appears on the SEC's EDGAR system."),
               ("Should I copy Buffett's portfolio?", "You can use it as a source of ideas, but the data is up to 45 days old and does not show the purchase price. It is general information, not a recommendation; investing involves the risk of losing money."),
               ("Where does this data come from?", "From Berkshire Hathaway's official 13F filings on the SEC's EDGAR system, read automatically by our model.")]
        o += "<h2>Frequently asked questions</h2>\n"
    else:
        o += "<h2>Lo que esta lista no te cuenta</h2>\n<ul>\n<li>Llega tarde: hasta 45 días después de cerrar el trimestre, así que Berkshire puede haberla cambiado ya.</li>\n<li>No es todo Berkshire: el 13F solo recoge acciones que cotizan en EE. UU. Deja fuera las empresas que Berkshire posee enteras, su efectivo y letras del Tesoro y sus acciones que cotizan fuera de EE. UU.</li>\n<li>No dice a qué precio compraron ni por qué.</li>\n</ul>\n"
        o += f'<p>La regla de Buffett es comprar un buen negocio solo cuando el precio deja margen de seguridad. Eso es lo que mide la última columna: si es negativo, el precio de hoy está por encima del valor que estima nuestro modelo. <a href="/valor-intrinseco/margen-de-seguridad.html">Cómo se calcula el margen de seguridad</a> · <a href="{RUTA_13F_ES}">Qué tienen 23 grandes fondos (13F)</a>.</p>\n'
        faq = [("¿Qué acciones tiene Warren Buffett?", f"En su último 13F (trimestre cerrado el {per}), las mayores posiciones de Berkshire Hathaway eran {lista(filas[:5])}, que suman el {pc(top5)} de la cartera declarada."),
               ("¿Cada cuánto se actualiza la cartera de Berkshire?", "Cada trimestre, con el formulario 13F, como mucho 45 días después del cierre: hacia mediados de febrero, mayo, agosto y noviembre. Esta página se actualiza cuando el informe nuevo aparece en el sistema EDGAR de la SEC."),
               ("¿Conviene copiar la cartera de Buffett?", "Puedes usarla como fuente de ideas, pero los datos tienen hasta 45 días de retraso y no dicen el precio de compra. Es información general, no una recomendación; invertir conlleva riesgo de perder dinero."),
               ("¿De dónde salen estos datos?", "De los informes 13F oficiales de Berkshire Hathaway en el sistema EDGAR de la SEC, que nuestro modelo lee de forma automática.")]
        o += "<h2>Preguntas frecuentes</h2>\n"
    if en:
        faq = [(q, a.replace(" ,", ",")) for q, a in faq]
    for qq, a in faq:
        o += f"<h3>{html.escape(qq)}</h3>\n<p>{html.escape(a)}</p>\n"
    if en:
        o += f'<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a></p>\n<p><a href="/en/legends-table/">Legends Table</a> · <a href="{RUTA_13F_EN}">Big funds (13F)</a> · <a href="/en/intrinsic-value/">All companies</a> · <a href="/en/learn.html">Learn</a> · <a href="{RUTA_BRK_ES}">Ver en español</a></p>\n'
    else:
        o += f'<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a></p>\n<p><a href="/mesa-de-las-leyendas/">Mesa de las Leyendas</a> · <a href="{RUTA_13F_ES}">Grandes fondos (13F)</a> · <a href="/valor-intrinseco/">Todas las empresas</a> · <a href="/aprender.html">Aprender</a> · <a href="{RUTA_BRK_EN}">View in English</a></p>\n'
    o += pie(en)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es", "dateModified": HOY,
         "author": {"@type": "Organization", "name": "Equity Intrinsic"},
         "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": h1, "item": SITIO + canon}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": a}} for qq, a in faq]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o


RUTA_FA_ES, RUTA_FA_EN = "/valor-intrinseco/analisis-fundamental-principiantes.html", "/en/intrinsic-value/fundamental-analysis-for-beginners.html"
FA_TICKER = "AAPL"


def fundamental_pagina(en):
    """Página «Análisis fundamental para principiantes / Fundamental analysis for beginners»: cómo leer la cuenta de
    resultados, el balance y el flujo de caja, los ratios clave, valor intrínseco y margen de seguridad, una lista de pasos
    y errores típicos, con UN ejemplo real calculado con la ficha de FA_TICKER (data/fundamentals/*.json y la valoración
    del modelo, PARES). Todas las cifras se leen de los datos del repositorio; nada se inventa. Información, no asesoramiento."""
    t = FA_TICKER
    fp = raiz / f"data/fundamentals/{t}.json"
    if not fp.exists() or t not in PARES:
        return None
    st = json.loads(fp.read_text(encoding="utf-8")).get("st") or {}
    I, B, C = st.get("is") or {}, st.get("bs") or {}, st.get("cf") or {}
    def u(s, k):
        x = (s.get(k) or [None])[-1]
        return x
    need = [u(I, "Ingresos"), u(I, "Beneficio bruto"), u(I, "Resultado operativo"), u(I, "Beneficio neto"), u(I, "Beneficio por acción"),
            u(B, "Patrimonio neto"), u(B, "Pasivos totales"), u(B, "Deuda a largo plazo"), u(B, "Deuda a corto plazo"), u(B, "Activo corriente"),
            u(B, "Pasivo corriente"), u(C, "Flujo de caja operativo"), u(C, "Inversión en activos (capex)"), u(C, "Flujo de caja libre")]
    if any(x is None for x in need) or not st.get("e") or not st.get("src"):
        return None
    nom, c = PARES[t]
    if not c.get("iv"):
        return None
    ing, bru, ope, net, eps, pat, pas, dlp, dcp, ac, pc_, cfo, capex, fcl = need
    fin, src = st["e"][-1], st["src"]
    dm = M.get(t, {}).get("d", "")
    pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
    canon = RUTA_FA_EN if en else RUTA_FA_ES
    ratio = lambda a, b: a / b
    mb, mo, mn = ratio(bru, ing) * 100, ratio(ope, ing) * 100, ratio(net, ing) * 100
    roe = ratio(net, pat) * 100
    de_f = ratio(dlp + dcp, pat)
    de_t = ratio(pas, pat)
    liq = ratio(ac, pc_)
    p = c["p"]
    per = p / eps
    acc = st.get("src", {}).get("acc", "")
    sh = u(I, "Acciones (millones)")
    fcf_ps = fcl / sh if sh else None
    pfcf = p / fcf_ps if fcf_ps else None
    v_mod = ITEMS.get(t, {})            # el modelo (DCF y ficha) usa la media de varios años
    f_mod = v_mod.get("fcfps")
    n_mod = 7 if v_mod.get("cyclical") else 3
    nota_fcf = isinstance(f_mod, (int, float)) and fcf_ps and abs(f_mod - fcf_ps) >= 0.01
    K = lambda x: n(x, en, 0)               # millones de dólares con separador de miles
    D = lambda x: (f"${n(x, True)}" if en else f"{n(x, False)} $")
    X = lambda x: (f"{x:.1f}x" if en else f"{n(x, False, 1)}x")
    PCT = lambda x: (f"{x:.1f}%" if en else f"{n(x, False, 1)} %")
    MM = (lambda x: "$" + K(x) + " million") if en else (lambda x: K(x) + " millones $")
    ms = {k: (e if en else s_) for k, s_, e in MET}
    metodos = ", ".join(f"{ms[k]} {D(x)}" for k, x in c["ms"])
    if en:
        titulo = "Fundamental analysis for beginners | Equity Intrinsic"
        desc = "Fundamental analysis for beginners: income statement, balance sheet, cash flow, key ratios, intrinsic value and margin of safety, with a real example."
        h1 = "Fundamental analysis for beginners: how to value a stock step by step"
    else:
        titulo = "Análisis fundamental para principiantes | Equity Intrinsic"
        desc = "Análisis fundamental para principiantes: cuenta de resultados, balance, flujo de caja, ratios clave, valor intrínseco y margen de seguridad, con ejemplo real."
        h1 = "Análisis fundamental para principiantes: cómo valorar una acción paso a paso"
    o = cabecera(en, titulo, desc, canon, RUTA_FA_ES, RUTA_FA_EN)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += "<p><b>Fundamental analysis</b> means judging a company by its own numbers (what it sells, earns, owns and owes) instead of by how its share price moves. The goal is to estimate what the business is worth, its <b>intrinsic value</b>, and only then compare it with the price. This guide explains the three financial statements, the handful of ratios worth knowing, a step-by-step checklist and the usual beginner mistakes, with one real company worked through using the data on this site.</p>\n"
        o += '<div class="planbox"><h2>Practice on real companies, free</h2><p>Free account: verdict and estimated value of every company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/">See the company pages</a></p><p class="sm">Premium (opening soon): 10-year financial statements, executive trades, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n'
        o += "<h2>Where the numbers come from</h2>\n<p>Listed U.S. companies publish their accounts with the SEC. According to the SEC's investor education site, <b>Form 10-K</b> is the annual report: it gives a comprehensive overview of the company's business and financial condition and includes audited financial statements; <b>Form 10-Q</b> is the quarterly report. Both can be read for free on the SEC's EDGAR system (<a href=\"https://www.investor.gov/introduction-investing/investing-basics/glossary/form-10-k\" rel=\"noopener\">definition of Form 10-K at investor.gov</a>). The company pages on this site are built from those official filings.</p>\n"
        o += "<h2>The three financial statements</h2>\n<ul>\n"
        o += "<li><b>Income statement</b>: what happened over a period. It starts with revenue (sales), subtracts the cost of sales to get gross profit, then operating costs to get operating income, and finally interest and taxes to get <b>net income</b>. Look at whether revenue grows and whether profit grows with it.</li>\n"
        o += "<li><b>Balance sheet</b>: a photo of one day. <b>Assets</b> (what it owns) equal <b>liabilities</b> (what it owes) plus <b>equity</b> (what would be left for shareholders). Look at how much debt there is compared with equity and whether short-term assets cover short-term bills.</li>\n"
        o += "<li><b>Cash flow statement</b>: where the real money came from and went. Operating cash flow minus capital expenditure (capex) is <b>free cash flow</b>, the cash left after investing in the business. Profit can be shaped by accounting choices; cash is harder to disguise, so check that profit turns into cash.</li>\n</ul>\n"
        o += "<h2>The key ratios</h2>\n<ul>\n"
        o += "<li><b>P/E</b> (price ÷ earnings per share): how many dollars you pay for each dollar of yearly profit. High is not wrong by itself, but it needs growth to justify it.</li>\n<li><b>P/FCF</b> (price ÷ free cash flow per share): the same idea using cash. Its inverse is the free cash flow yield.</li>\n"
        o += "<li><b>Margins</b> (gross, operating, net = each profit ÷ revenue): how much of each dollar of sales stays as profit. Compare with the same company over time and with rivals, not with other industries.</li>\n"
        o += "<li><b>ROE</b> (net income ÷ equity) and <b>ROIC</b> (operating profit after tax ÷ capital invested in the business, equity plus debt): how well the company turns capital into profit. ROE can look very high when equity is small because of buybacks or debt, which is why ROIC is a useful second look.</li>\n"
        o += "<li><b>Debt to equity</b> (debt ÷ equity) and <b>current ratio</b> (current assets ÷ current liabilities): how fragile the company is. Always check which debt is included, because definitions differ.</li>\n</ul>\n"
        o += "<h2>Intrinsic value and margin of safety</h2>\n<p>With the accounts understood, you estimate what the business is worth. Our model averages several methods (discounted cash flow, Graham formula, peer multiples and others when the data allows) because each has blind spots. <a href=\"" + RUTA_DCF_EN + "\">How a DCF valuation works</a>. The <b>margin of safety</b> is (intrinsic value − price) ÷ intrinsic value: the room left in case your estimate is wrong. <a href=\"" + RUTA_MS_EN + "\">What the margin of safety is and which stocks have it today</a>.</p>\n"
    else:
        o += "<p>El <b>análisis fundamental</b> consiste en juzgar una empresa por sus propias cifras (lo que vende, gana, posee y debe) en lugar de por cómo se mueve el precio de su acción. El objetivo es estimar cuánto vale el negocio, su <b>valor intrínseco</b>, y solo después compararlo con el precio. Esta guía explica los tres estados financieros, los pocos ratios que conviene conocer, una lista de pasos y los errores típicos de quien empieza, con una empresa real resuelta con los datos de esta web.</p>\n"
        o += '<div class="planbox"><h2>Practica con empresas reales, gratis</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa, mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/">Ver las fichas de empresas</a></p><p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n'
        o += "<h2>De dónde salen los números</h2>\n<p>Las empresas de EE. UU. que cotizan publican sus cuentas ante la SEC. Según la web de educación del inversor de la SEC, el <b>formulario 10-K</b> es el informe anual: ofrece una visión completa del negocio y de su situación financiera e incluye estados financieros auditados; el <b>formulario 10-Q</b> es el informe trimestral. Ambos se pueden leer gratis en el sistema EDGAR de la SEC (<a href=\"https://www.investor.gov/introduction-investing/investing-basics/glossary/form-10-k\" rel=\"noopener\">definición del formulario 10-K en investor.gov</a>, en inglés). Las fichas de esta web se construyen con esos informes oficiales.</p>\n"
        o += "<h2>Los tres estados financieros</h2>\n<ul>\n"
        o += "<li><b>Cuenta de resultados</b>: lo que pasó durante un periodo. Parte de los ingresos (ventas), resta el coste de ventas para llegar al beneficio bruto, luego los gastos de funcionamiento para llegar al resultado operativo y, por último, intereses e impuestos para llegar al <b>beneficio neto</b>. Mira si las ventas crecen y si el beneficio crece con ellas.</li>\n"
        o += "<li><b>Balance</b>: una foto de un solo día. Los <b>activos</b> (lo que posee) son iguales a los <b>pasivos</b> (lo que debe) más el <b>patrimonio neto</b> (lo que quedaría para los accionistas). Mira cuánta deuda hay frente al patrimonio y si lo que tiene a corto plazo cubre lo que debe a corto plazo.</li>\n"
        o += "<li><b>Estado de flujos de caja</b>: de dónde vino y adónde fue el dinero real. El flujo de caja operativo menos las inversiones en activos (capex) es el <b>flujo de caja libre</b>, lo que sobra tras invertir en el negocio. El beneficio puede moldearse con criterios contables; el efectivo es más difícil de disfrazar, así que comprueba que el beneficio se convierta en caja.</li>\n</ul>\n"
        o += "<h2>Los ratios clave</h2>\n<ul>\n"
        o += "<li><b>PER</b> (precio ÷ beneficio por acción): cuántos dólares pagas por cada dólar de beneficio anual. Alto no es malo por sí solo, pero necesita crecimiento que lo justifique.</li>\n<li><b>P/FCF</b> (precio ÷ flujo de caja libre por acción): la misma idea con el efectivo. Su inverso es la rentabilidad del flujo de caja libre.</li>\n"
        o += "<li><b>Márgenes</b> (bruto, operativo y neto = cada beneficio ÷ ingresos): cuánto de cada dólar vendido se queda como beneficio. Compáralos con la misma empresa a lo largo del tiempo y con sus rivales, no con otros sectores.</li>\n"
        o += "<li><b>ROE</b> (beneficio neto ÷ patrimonio) y <b>ROIC</b> (resultado operativo después de impuestos ÷ capital invertido en el negocio, patrimonio más deuda): con qué eficacia convierte el capital en beneficio. El ROE puede parecer altísimo cuando el patrimonio es pequeño por recompras de acciones o deuda; por eso el ROIC es una segunda mirada útil.</li>\n"
        o += "<li><b>Deuda sobre patrimonio</b> (deuda ÷ patrimonio) y <b>liquidez corriente</b> (activo corriente ÷ pasivo corriente): lo frágil que es la empresa. Comprueba siempre qué deuda se incluye, porque las definiciones varían.</li>\n</ul>\n"
        o += "<h2>Valor intrínseco y margen de seguridad</h2>\n<p>Entendidas las cuentas, se estima lo que vale el negocio. Nuestro modelo promedia varios métodos (flujo de caja descontado, fórmula de Graham, múltiplos de empresas parecidas y otros cuando los datos lo permiten) porque cada uno tiene puntos ciegos. <a href=\"" + RUTA_DCF_ES + "\">Cómo funciona la valoración DCF</a>. El <b>margen de seguridad</b> es (valor intrínseco − precio) ÷ valor intrínseco: el espacio que queda por si tu estimación falla. <a href=\"" + RUTA_MS_ES + "\">Qué es el margen de seguridad y qué acciones lo tienen hoy</a>.</p>\n"
    # ---- ejemplo real
    nm = html.escape(nom)
    if en:
        o += f"<h2>Worked example: {nm} ({t})</h2>\n<p>Figures in millions of dollars from the company's {html.escape(src.get('form', '10-K'))} for the fiscal year ended <b>{fin}</b> (filed {src.get('filed', '')}), as stored in our data; the price is the close of <b>{dm}</b>. Ratios are calculated by us from those figures.</p>\n"
        o += '<table class="tb"><tr><th>What</th><th>Figure</th><th>How</th></tr>\n'
        filas = [("Revenue", MM(ing), "income statement"), ("Gross profit", MM(bru), f"gross margin {PCT(mb)}"), ("Operating income", MM(ope), f"operating margin {PCT(mo)}"),
                 ("Net income", MM(net), f"net margin {PCT(mn)}"), ("Earnings per share", D(eps), "income statement"),
                 ("Equity", MM(pat), "balance sheet"), ("Financial debt (short + long term)", MM(dlp + dcp), f"debt ÷ equity {n(de_f, True)}"),
                 ("Total liabilities", MM(pas), f"liabilities ÷ equity {n(de_t, True)}"), ("Current ratio", n(liq, True), "current assets ÷ current liabilities"),
                 ("Operating cash flow", MM(cfo), "cash flow statement"), ("Capex", MM(capex), "cash flow statement"), ("Free cash flow", MM(fcl), "operating cash flow − capex"),
                 ("ROE", PCT(roe), "net income ÷ equity"), ("P/E", X(per), f"{D(p)} ÷ {D(eps)}")]
        if pfcf:
            filas.append(("P/FCF", X(pfcf), f"{D(p)} ÷ free cash flow per share ({D(fcf_ps)})"))
        for a, b, d_ in filas:
            o += f"<tr><td>{a}</td><td>{b}</td><td>{d_}</td></tr>\n"
        o += "</table>\n"
        if pfcf and nota_fcf:
            o += f"<p class=\"muted\"><b>Why two free cash flow figures?</b> The P/FCF above uses the last fiscal year only ({D(fcf_ps)} per share). Our DCF model and the free cash flow yield on the <a href=\"{pre}\">{t} page</a> use the average of the last {n_mod} fiscal years ({D(f_mod)} per share), so one unusually good or bad year does not move the valuation too much.</p>\n"
        o += f"<p><b>Reading it:</b> {nm} keeps {PCT(mn)} of every dollar of sales as net profit and turns it into cash (free cash flow of {MM(fcl)}). Its ROE of {PCT(roe)} looks extraordinary but is inflated by a small equity base after years of share buybacks, so do not read it alone. Financial debt is {n(de_f, True)} times equity, and the current ratio is {n(liq, True)}: short-term assets only just cover short-term bills.</p>\n"
        o += f"<p><b>Valuation:</b> our model's methods give {metodos}. Their average, the intrinsic value estimate, is <b>{D(c['iv'])}</b> per share against a close of <b>{D(p)}</b>, a margin of safety of <b>{PCT(c['mg'])}</b>"
        o += (" (negative: the price is above the estimate, so there is no margin of safety under this model)" if c["mg"] < 0 else "") + f". Model label: <b>{html.escape(VER.get(c['verdict'], ('-', '-'))[1])}</b>. A P/E of {X(per)} implies the market expects a lot of growth; the three methods disagree widely, which is itself a warning to read the estimate with caution. <a href=\"{pre}\">See the full {nm} page</a> · <a href=\"/en/?t={t}\">open it in the analysis tool</a>. This is one illustration, not a recommendation.</p>\n"
    else:
        o += f"<h2>Ejemplo real: {nm} ({t})</h2>\n<p>Cifras en millones de dólares del {html.escape(src.get('form', '10-K'))} de la empresa para el ejercicio cerrado el <b>{fin}</b> (presentado el {src.get('filed', '')}), tal como constan en nuestros datos; el precio es el cierre del <b>{dm}</b>. Los ratios los calculamos nosotros con esas cifras.</p>\n"
        o += '<table class="tb"><tr><th>Concepto</th><th>Cifra</th><th>Cómo</th></tr>\n'
        filas = [("Ingresos", MM(ing), "cuenta de resultados"), ("Beneficio bruto", MM(bru), f"margen bruto {PCT(mb)}"), ("Resultado operativo", MM(ope), f"margen operativo {PCT(mo)}"),
                 ("Beneficio neto", MM(net), f"margen neto {PCT(mn)}"), ("Beneficio por acción", D(eps), "cuenta de resultados"),
                 ("Patrimonio neto", MM(pat), "balance"), ("Deuda financiera (corto + largo plazo)", MM(dlp + dcp), f"deuda ÷ patrimonio {n(de_f, False)}"),
                 ("Pasivos totales", MM(pas), f"pasivos ÷ patrimonio {n(de_t, False)}"), ("Liquidez corriente", n(liq, False), "activo corriente ÷ pasivo corriente"),
                 ("Flujo de caja operativo", MM(cfo), "estado de flujos de caja"), ("Capex", MM(capex), "estado de flujos de caja"), ("Flujo de caja libre", MM(fcl), "operativo − capex"),
                 ("ROE", PCT(roe), "beneficio neto ÷ patrimonio"), ("PER", X(per), f"{D(p)} ÷ {D(eps)}")]
        if pfcf:
            filas.append(("P/FCF", X(pfcf), f"{D(p)} ÷ flujo de caja libre por acción ({D(fcf_ps)})"))
        for a, b, d_ in filas:
            o += f"<tr><td>{a}</td><td>{b}</td><td>{d_}</td></tr>\n"
        o += "</table>\n"
        if pfcf and nota_fcf:
            o += f"<p class=\"muted\"><b>¿Por qué hay dos cifras de flujo de caja libre?</b> El P/FCF de arriba usa solo el último ejercicio ({D(fcf_ps)} por acción). Nuestro modelo DCF y la rentabilidad del flujo de caja libre de la <a href=\"{pre}\">ficha de {t}</a> usan la media de los últimos {n_mod} ejercicios ({D(f_mod)} por acción), para que un año especialmente bueno o malo no mueva demasiado la valoración.</p>\n"
        o += f"<p><b>Cómo leerlo:</b> {nm} conserva el {PCT(mn)} de cada dólar vendido como beneficio neto y lo convierte en caja (flujo de caja libre de {MM(fcl)}). Su ROE del {PCT(roe)} parece extraordinario, pero está inflado por un patrimonio pequeño tras años de recompras de acciones, así que no lo leas solo. La deuda financiera es {n(de_f, False)} veces el patrimonio y la liquidez corriente es {n(liq, False)}: lo que tiene a corto plazo apenas cubre lo que debe a corto plazo.</p>\n"
        o += f"<p><b>Valoración:</b> los métodos de nuestro modelo dan {metodos}. Su media, la estimación del valor intrínseco, es <b>{D(c['iv'])}</b> por acción frente a un cierre de <b>{D(p)}</b>, un margen de seguridad del <b>{PCT(c['mg'])}</b>"
        o += (" (negativo: el precio está por encima de la estimación, así que con este modelo no hay margen de seguridad)" if c["mg"] < 0 else "") + f". Etiqueta del modelo: <b>{html.escape(VER.get(c['verdict'], ('-', '-'))[0])}</b>. Un PER de {X(per)} implica que el mercado espera mucho crecimiento; los tres métodos discrepan mucho entre sí, lo que ya es un aviso para leer la estimación con cautela. <a href=\"{pre}\">Ver la ficha completa de {nm}</a> · <a href=\"/?t={t}\">abrirla en la herramienta de análisis</a>. Es una ilustración, no una recomendación.</p>\n"
    # ---- checklist, errores, FAQ
    if en:
        o += "<h2>Step-by-step checklist</h2>\n<ol>\n<li>Understand the business: how does it make money? If you cannot explain it in two sentences, stop.</li>\n<li>Income statement: is revenue growing over 5 to 10 years, and are margins stable or improving?</li>\n<li>Cash flow: does net income turn into free cash flow year after year?</li>\n<li>Balance sheet: is debt manageable and do short-term assets cover short-term bills?</li>\n<li>Returns: are ROE and ROIC good without leaning on debt or buybacks?</li>\n<li>Valuation: estimate intrinsic value with more than one method and see how much they disagree.</li>\n<li>Margin of safety: is the price far enough below your estimate to absorb being wrong?</li>\n<li>Risks: what could break the thesis (competition, regulation, cyclicality)? Write it down before you act.</li>\n</ol>\n"
        o += "<h2>Common beginner mistakes</h2>\n<ul>\n<li>Looking at one ratio alone, such as a low P/E, and calling a stock cheap. Cheap stocks can be value traps.</li>\n<li>Trusting one year. A single great or terrible year says little; look at several.</li>\n<li>Comparing ratios across different industries (a bank and a software company are not comparable).</li>\n<li>Ignoring debt and cash flow because profit looks good.</li>\n<li>Treating an intrinsic value as a fact. It is an estimate built on assumptions about the future; the margin of safety exists because estimates fail.</li>\n<li>Forgetting that the price already includes what everyone expects. A good company at a high price can still be a poor investment.</li>\n</ul>\n"
        faq = [("What is fundamental analysis?", "Valuing a company from its own numbers (income statement, balance sheet, cash flow) and its business, to estimate what it is worth, instead of following the price chart."),
               ("Where can a beginner find a company's financial statements?", "In its annual (Form 10-K) and quarterly (Form 10-Q) reports on the SEC's free EDGAR system. The company pages on this site summarize them."),
               ("Which ratios should a beginner learn first?", "P/E, P/FCF, gross, operating and net margins, ROE and ROIC, and debt to equity. Use them together and compare a company with itself over time and with rivals in its industry."),
               ("What is the difference between price and intrinsic value?", "Price is what the market pays today; intrinsic value is an estimate of what the business is worth from its fundamentals. The gap between them, as a percentage of the estimate, is the margin of safety."),
               ("Is fundamental analysis a guarantee of profit?", "No. Estimates rest on assumptions and public data that can be wrong or out of date. This page is general information, not financial advice, and investing involves the risk of losing money.")]
        o += "<h2>Frequently asked questions</h2>\n"
    else:
        o += "<h2>Lista de pasos</h2>\n<ol>\n<li>Entiende el negocio: ¿cómo gana dinero? Si no puedes explicarlo en dos frases, para.</li>\n<li>Cuenta de resultados: ¿crecen los ingresos a lo largo de 5 a 10 años y los márgenes son estables o mejoran?</li>\n<li>Flujo de caja: ¿el beneficio neto se convierte en flujo de caja libre año tras año?</li>\n<li>Balance: ¿la deuda es manejable y lo que tiene a corto plazo cubre lo que debe a corto plazo?</li>\n<li>Rentabilidad: ¿son buenos el ROE y el ROIC sin apoyarse en deuda o recompras?</li>\n<li>Valoración: estima el valor intrínseco con más de un método y mira cuánto discrepan.</li>\n<li>Margen de seguridad: ¿está el precio lo bastante por debajo de tu estimación como para aguantar un error?</li>\n<li>Riesgos: ¿qué podría romper la tesis (competencia, regulación, ciclos)? Escríbelo antes de actuar.</li>\n</ol>\n"
        o += "<h2>Errores típicos de principiante</h2>\n<ul>\n<li>Mirar un solo ratio, como un PER bajo, y decir que una acción es barata. Las acciones baratas pueden ser trampas de valor.</li>\n<li>Fiarse de un solo año. Un año muy bueno o muy malo dice poco; mira varios.</li>\n<li>Comparar ratios entre sectores distintos (un banco y una empresa de software no son comparables).</li>\n<li>Ignorar la deuda y el flujo de caja porque el beneficio se ve bien.</li>\n<li>Tratar un valor intrínseco como un hecho. Es una estimación basada en supuestos sobre el futuro; el margen de seguridad existe porque las estimaciones fallan.</li>\n<li>Olvidar que el precio ya incluye lo que todos esperan. Una buena empresa a un precio alto puede ser una mala inversión.</li>\n</ul>\n"
        faq = [("¿Qué es el análisis fundamental?", "Valorar una empresa por sus propias cifras (cuenta de resultados, balance, flujo de caja) y por su negocio, para estimar cuánto vale, en lugar de seguir el gráfico del precio."),
               ("¿Dónde puede un principiante encontrar los estados financieros de una empresa?", "En sus informes anuales (formulario 10-K) y trimestrales (formulario 10-Q) en el sistema EDGAR de la SEC, que es gratuito. Las fichas de esta web los resumen."),
               ("¿Qué ratios debe aprender primero un principiante?", "PER, P/FCF, márgenes bruto, operativo y neto, ROE y ROIC, y deuda sobre patrimonio. Úsalos juntos y compara la empresa consigo misma a lo largo del tiempo y con sus rivales del sector."),
               ("¿Qué diferencia hay entre precio y valor intrínseco?", "El precio es lo que paga hoy el mercado; el valor intrínseco es una estimación de lo que vale el negocio según sus fundamentos. La distancia entre ambos, en porcentaje de la estimación, es el margen de seguridad."),
               ("¿Garantiza beneficios el análisis fundamental?", "No. Las estimaciones se apoyan en supuestos y en datos públicos que pueden ser erróneos o estar desfasados. Esta página es información general, no asesoramiento financiero, e invertir conlleva riesgo de perder dinero.")]
        o += "<h2>Preguntas frecuentes</h2>\n"
    for qq, a in faq:
        o += f"<h3>{html.escape(qq)}</h3>\n<p>{html.escape(a)}</p>\n"
    if en:
        o += f'<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a></p>\n<p><a href="/en/intrinsic-value/">All companies</a> · <a href="{RUTA_MS_EN}">Margin of safety</a> · <a href="{RUTA_DCF_EN}">How DCF works</a> · <a href="/en/learn.html">Learn</a> · <a href="{RUTA_FA_ES}">Ver en español</a></p>\n'
    else:
        o += f'<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a></p>\n<p><a href="/valor-intrinseco/">Todas las empresas</a> · <a href="{RUTA_MS_ES}">Margen de seguridad</a> · <a href="{RUTA_DCF_ES}">Cómo funciona el DCF</a> · <a href="/aprender.html">Aprender</a> · <a href="{RUTA_FA_EN}">View in English</a></p>\n'
    o += pie(en)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es", "dateModified": HOY,
         "author": {"@type": "Organization", "name": "Equity Intrinsic"},
         "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": h1, "item": SITIO + canon}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": a}} for qq, a in faq]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o


RUTA_INS_ES, RUTA_INS_EN = "/valor-intrinseco/compras-de-directivos.html", "/en/intrinsic-value/insider-buying.html"
ROL_EN = {"Consejero": "Director", "Accionista >10 %": "10% owner"}


def insiders_pagina(en):
    """Página «Compras de directivos (insiders) / Insider buying»: qué es el formulario 4 de la SEC y las compras en
    mercado abierto (código P) de los últimos 45 días en las empresas que analiza el modelo (data/insiders.json, motor
    insiders.py). Solo empresas con ficha y con un precio que cuadra con su cotización (entre la mitad y el doble del
    último cierre de data/market-data.json), para no enseñar operaciones mal leídas. Información, no asesoramiento."""
    pi = raiz / "data/insiders.json"
    if not pi.exists():
        return None
    I = json.loads(pi.read_text(encoding="utf-8"))
    todos = I.get("items") or []
    if not todos:
        return None
    canon = RUTA_INS_EN if en else RUTA_INS_ES
    VE = 1 if en else 0
    desde, hasta = min(x["d"] for x in todos), max(x["d"] for x in todos)
    compras_tot = sum(1 for x in todos if x.get("k") == "P")
    ventas = [x for x in todos if x.get("k") == "S"]
    plan_v = sum(1 for x in ventas if x.get("p"))
    pc = (lambda x: f"{x:.1f}%") if en else (lambda x: f"{n(x, False, 1)} %")
    usd = lambda x: ("$" + n(x, True, 0)) if en else (n(x, False, 0) + " $")

    def valida(x):
        c = (M.get(x.get("t")) or {}).get("c")
        return x.get("k") == "P" and x.get("t") in PARES and c and x.get("px") and 0.5 <= x["px"] / c <= 2

    # se juntan las líneas de una misma persona, empresa y día (un formulario 4 puede traer varias compras)
    agr = {}
    for x in todos:
        if not valida(x):
            continue
        k = (x["t"], x.get("w", ""), x["d"])
        a = agr.setdefault(k, {"t": x["t"], "w": x.get("w", ""), "r": x.get("r", ""), "d": x["d"], "sh": 0, "v": 0, "p": 0})
        a["sh"] += x.get("sh") or 0
        a["v"] += x.get("v") or 0
        a["p"] = a["p"] or x.get("p", 0)
    compras = sorted(agr.values(), key=lambda a: -a["v"])
    if len(compras) < 5:
        return None
    grupos = {}
    for a in compras:
        grupos.setdefault(a["t"], set()).add(a["w"])
    varios = sorted(((t, len(w), sum(a["v"] for a in compras if a["t"] == t)) for t, w in grupos.items() if len(w) >= 2), key=lambda z: (-z[1], -z[2]))

    def celda_modelo(t):
        nom, c = PARES[t]
        pre = f"/en/intrinsic-value/{t}.html" if en else f"/valor-intrinseco/{t}.html"
        if c.get("mg") is None:
            return f'<a href="{pre}">{"See page" if en else "Ver ficha"}</a>'
        return f'<a href="{pre}">{pc(c["mg"])} · {html.escape(VER.get(c["verdict"], ("-", "-"))[VE])}</a>'

    def rol(r):
        return html.escape(ROL_EN.get(r, r) if en else r)

    if en:
        titulo = "Insider buying: latest purchases by executives | Equity Intrinsic"
        desc = f"Open-market stock purchases by directors and executives (SEC Form 4) from {desde} to {hasta}, in the U.S. companies we analyze, with our model's margin of safety."
        h1 = "Insider buying: what executives are buying in their own companies"
        cols = ["Date", "Company · who bought", "Amount", "Margin of safety per our model"]
    else:
        titulo = "Compras de directivos (insiders): las últimas | Equity Intrinsic"
        desc = f"Compras en bolsa de consejeros y directivos (formulario 4 de la SEC) del {desde} al {hasta} en las empresas de EE. UU. que analizamos, con el margen de seguridad del modelo."
        h1 = "Compras de directivos (insiders): qué compran en su propia empresa"
        cols = ["Fecha", "Empresa · quién compró", "Importe", "Margen de seguridad según nuestro modelo"]
    o = cabecera(en, titulo, desc, canon, RUTA_INS_ES, RUTA_INS_EN)
    o += f"<h1>{html.escape(h1)}</h1>\n"
    if en:
        o += f"<p>When a director, an executive or a shareholder with more than 10% buys or sells shares of their own company, they must report it to the SEC on <b>Form 4</b>, generally within two business days. Our model reads every Form 4 each day. From {desde} to {hasta} it found <b>{n(compras_tot, True, 0)} open-market purchases</b> and <b>{n(len(ventas), True, 0)} sales</b> of $50,000 or more across all U.S. companies. Below: the purchases in the companies we analyze, next to the margin of safety our model estimates today.</p>\n"
        o += '<div class="planbox"><h2>See every executive trade with Premium</h2><p>Free account: verdict and estimated value of every U.S. company, markets, news and up to 5 favorites.</p><p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a></p><p class="sm">Premium (opening soon): all executive purchases and sales by company, 10-year financial statements, company comparison, daily email and Telegram alerts. <a href="/en/?planes=1">Join the Premium waitlist</a></p></div>\n'
        o += "<h2>The largest insider purchases</h2>\n<p>Open-market purchases (code P), adding up the lines of the same person, company and day:</p>\n"
    else:
        o += f"<p>Cuando un consejero, un directivo o un accionista con más del 10 % compra o vende acciones de su propia empresa, tiene que comunicarlo a la SEC con el <b>formulario 4</b>, en general en dos días hábiles. Nuestro modelo lee cada día todos los formularios 4. Del {desde} al {hasta} encontró <b>{n(compras_tot, False, 0)} compras en bolsa</b> y <b>{n(len(ventas), False, 0)} ventas</b> de 50.000 $ o más en todas las empresas de EE. UU. Aquí tienes las compras en las empresas que analizamos, junto al margen de seguridad que estima hoy nuestro modelo.</p>\n"
        o += '<div class="planbox"><h2>Todas las operaciones de directivos, con Premium</h2><p>Cuenta gratis: veredicto y valor estimado de cada empresa de EE. UU., mercados, noticias y hasta 5 favoritas.</p><p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a></p><p class="sm">Premium (abre muy pronto): todas las compras y ventas de directivos por empresa, estados financieros de 10 años, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a></p></div>\n'
        o += "<h2>Las mayores compras de directivos</h2>\n<p>Compras en bolsa (código P), sumando las líneas de una misma persona, empresa y día:</p>\n"
    o += '<div style="overflow-x:auto"><table class="tb" style="min-width:520px"><tr>' + "".join(f"<th>{c}</th>" for c in cols) + "</tr>\n"
    for a in compras[:20]:
        nom = PARES[a["t"]][0]
        plan = (" · 10b5-1 plan" if en else " · plan 10b5-1") if a["p"] else ""
        o += (f'<tr><td style="white-space:nowrap">{a["d"]}</td><td>{html.escape(nom)} ({a["t"]})<br><span class="sm">{html.escape(a["w"])} · {rol(a["r"])}{plan}</span></td>'
              f'<td style="white-space:nowrap">{usd(a["v"])}<br><span class="sm">{n(a["sh"], en, 0)} {"shares" if en else "acciones"}</span></td><td>{celda_modelo(a["t"])}</td></tr>\n')
    o += "</table></div>\n"
    if varios:
        if en:
            o += "<h2>Companies where several insiders are buying</h2>\n<p>When more than one person inside the company buys in the same weeks, the signal is usually read as stronger than a single purchase:</p>\n"
            o += '<div style="overflow-x:auto"><table class="tb"><tr><th>Company</th><th>Insiders buying</th><th>Total bought</th><th>Margin of safety per our model</th></tr>\n'
        else:
            o += "<h2>Empresas donde compran varios directivos</h2>\n<p>Cuando compra más de una persona de dentro de la empresa en las mismas semanas, la señal se suele leer como más fuerte que una compra suelta:</p>\n"
            o += '<div style="overflow-x:auto"><table class="tb"><tr><th>Empresa</th><th>Directivos que compran</th><th>Total comprado</th><th>Margen de seguridad según nuestro modelo</th></tr>\n'
        for t, k, v in varios[:12]:
            o += f'<tr><td>{html.escape(PARES[t][0])} ({t})</td><td>{k}</td><td style="white-space:nowrap">{usd(v)}</td><td>{celda_modelo(t)}</td></tr>\n'
        o += "</table></div>\n"
    pv = pc(100 * plan_v / len(ventas)) if ventas else "—"
    if en:
        o += f"<h2>Why purchases matter more than sales</h2>\n<p>Insiders sell for many reasons: taxes, buying a house, diversifying. They usually buy with their own money for one: they think the share is worth more. In this period, sales outnumbered purchases about {round(len(ventas) / max(compras_tot, 1))} to 1, and {pv} of the sales were scheduled in advance under a 10b5-1 plan.</p>\n"
        o += "<h2>What Form 4 does not tell you</h2>\n<ul>\n<li>It does not say why they bought.</li>\n<li>Executives can also be wrong: a purchase is a clue, not a guarantee.</li>\n<li>Here we only show purchases whose price matches the company's recent share price, to leave out badly read filings.</li>\n</ul>\n"
        faq = [("What is insider buying?", "Purchases of a company's shares by its own directors, executives or shareholders with more than 10%, reported to the SEC on Form 4."),
               ("How quickly is a Form 4 filed?", "In general, within two business days after the trade."),
               ("What is a 10b5-1 plan?", "A trading plan set up in advance that executes purchases or sales automatically on set dates or prices; trades under a plan say less about what the insider thinks today."),
               ("Where does this data come from?", "From the official Form 4 filings on the SEC's EDGAR system, read automatically every day by our model. It is general information, not a recommendation; investing involves the risk of losing money.")]
        o += "<h2>Frequently asked questions</h2>\n"
    else:
        o += f"<h2>Por qué importan más las compras que las ventas</h2>\n<p>Un directivo vende por muchos motivos: impuestos, comprarse una casa, diversificar. Cuando compra con su dinero suele ser por uno: cree que la acción vale más. En este periodo hubo unas {round(len(ventas) / max(compras_tot, 1))} ventas por cada compra, y el {pv} de las ventas estaban programadas de antemano con un plan 10b5-1.</p>\n"
        o += "<h2>Lo que el formulario 4 no cuenta</h2>\n<ul>\n<li>No dice por qué compraron.</li>\n<li>Los directivos también se equivocan: una compra es una pista, no una garantía.</li>\n<li>Aquí solo enseñamos compras cuyo precio cuadra con la cotización reciente de la empresa, para dejar fuera formularios mal leídos.</li>\n</ul>\n"
        faq = [("¿Qué son las compras de insiders?", "Compras de acciones de una empresa hechas por sus propios consejeros, directivos o accionistas con más del 10 %, comunicadas a la SEC con el formulario 4."),
               ("¿Cuánto tardan en publicarse?", "En general, el formulario 4 se presenta en los dos días hábiles siguientes a la operación."),
               ("¿Qué es un plan 10b5-1?", "Un plan de compra o venta fijado de antemano que se ejecuta solo en fechas o precios acordados; esas operaciones dicen menos de lo que piensa hoy el directivo."),
               ("¿De dónde salen estos datos?", "De los formularios 4 oficiales del sistema EDGAR de la SEC, que nuestro modelo lee cada día de forma automática. Es información general, no una recomendación; invertir conlleva riesgo de perder dinero.")]
        o += "<h2>Preguntas frecuentes</h2>\n"
    for qq, a in faq:
        o += f"<h3>{html.escape(qq)}</h3>\n<p>{html.escape(a)}</p>\n"
    if en:
        o += f'<p><a class="cta" href="/en/?cuenta=crear">Create a free account</a> <a class="cta cta2" href="{RUTA_13F_EN}">What the big funds bought (13F)</a></p>\n<p><a href="/en/legends-table/">Legends Table</a> · <a href="/en/intrinsic-value/">All companies</a> · <a href="/en/learn.html">Learn</a> · <a href="{RUTA_INS_ES}">Ver en español</a></p>\n'
    else:
        o += f'<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="{RUTA_13F_ES}">Qué compran los grandes fondos (13F)</a></p>\n<p><a href="/mesa-de-las-leyendas/">Mesa de las Leyendas</a> · <a href="/valor-intrinseco/">Todas las empresas</a> · <a href="/aprender.html">Aprender</a> · <a href="{RUTA_INS_EN}">View in English</a></p>\n'
    o += pie(en)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1, "url": SITIO + canon, "description": desc, "inLanguage": "en" if en else "es", "dateModified": HOY,
         "author": {"@type": "Organization", "name": "Equity Intrinsic"},
         "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "Intrinsic value" if en else "Valor intrínseco", "item": SITIO + ("/en/intrinsic-value/" if en else "/valor-intrinseco/")},
            {"@type": "ListItem", "position": 3, "name": h1, "item": SITIO + canon}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": a}} for qq, a in faq]}]}
    o = o.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n</head>", 1)
    return o


filas = []
vistos = set()
for t in lista:
    c = calc(t)
    if c:
        filas.append((t, ITEMS[t].get("name") or t, c))
        vistos.add(t)
extra = []
for t, v in ITEMS.items():
    if t in vistos or not re.fullmatch(r"[A-Z]{1,5}(\.[A-Z])?", t):
        continue
    m = M.get(t, {})
    if (m.get("type") or v.get("type")) != "ACCIONES" or v.get("fiab") == "baja" or not (m.get("c") or 0) >= 2:
        continue
    c = calc(t)
    if c:
        extra.append(((m.get("c") or 0) * (m.get("v") or 0), t, v.get("name") or t, c))
extra.sort(reverse=True)
for _, t, nom, c in extra[:450]:
    filas.append((t, nom, c))
PARES.update({t: (nom, c) for t, nom, c in filas})
(raiz / "valor-intrinseco").mkdir(exist_ok=True)
(raiz / "en/intrinsic-value").mkdir(parents=True, exist_ok=True)
urls = []
for t, nom, c in filas:
    (raiz / f"valor-intrinseco/{t}.html").write_text(pagina(t, c, False), encoding="utf-8")
    (raiz / f"en/intrinsic-value/{t}.html").write_text(pagina(t, c, True), encoding="utf-8")
    urls += [f"/valor-intrinseco/{t}.html", f"/en/intrinsic-value/{t}.html"]
(raiz / "valor-intrinseco/index.html").write_text(indice(False, filas), encoding="utf-8")
(raiz / "en/intrinsic-value/index.html").write_text(indice(True, filas), encoding="utf-8")
(raiz / "valor-intrinseco/acciones-infravaloradas.html").write_text(infravaloradas(False, filas), encoding="utf-8")
(raiz / "en/intrinsic-value/undervalued-stocks.html").write_text(infravaloradas(True, filas), encoding="utf-8")
(raiz / RUTA_DCF_ES.lstrip("/")).write_text(dcf_pagina(False, filas), encoding="utf-8")
(raiz / RUTA_DCF_EN.lstrip("/")).write_text(dcf_pagina(True, filas), encoding="utf-8")
(raiz / RUTA_MS_ES.lstrip("/")).write_text(margen_pagina(False, filas), encoding="utf-8")
(raiz / RUTA_MS_EN.lstrip("/")).write_text(margen_pagina(True, filas), encoding="utf-8")
F13 = []
for _en, _ruta in ((False, RUTA_13F_ES), (True, RUTA_13F_EN)):
    _o = fondos_pagina(_en)
    if _o:
        (raiz / _ruta.lstrip("/")).write_text(_o, encoding="utf-8")
        F13.append(_ruta)
for _en, _ruta in ((False, RUTA_BRK_ES), (True, RUTA_BRK_EN)):
    _o = buffett_pagina(_en)
    if _o:
        (raiz / _ruta.lstrip("/")).write_text(_o, encoding="utf-8")
        F13.append(_ruta)
for _en, _ruta in ((False, RUTA_FA_ES), (True, RUTA_FA_EN)):
    _o = fundamental_pagina(_en)
    if _o:
        (raiz / _ruta.lstrip("/")).write_text(_o, encoding="utf-8")
        F13.append(_ruta)
for _en, _ruta in ((False, RUTA_INS_ES), (True, RUTA_INS_EN)):
    _o = insiders_pagina(_en)
    if _o:
        (raiz / _ruta.lstrip("/")).write_text(_o, encoding="utf-8")
        F13.append(_ruta)
urls = ["/valor-intrinseco/", "/en/intrinsic-value/", "/valor-intrinseco/acciones-infravaloradas.html", "/en/intrinsic-value/undervalued-stocks.html", RUTA_DCF_ES, RUTA_DCF_EN, RUTA_MS_ES, RUTA_MS_EN] + F13 + urls

# mapa del sitio: se quitan las líneas generadas antes y se ponen las de hoy
sm = raiz / "sitemap.xml"
tx = sm.read_text(encoding="utf-8")
tx = re.sub(r"<url><loc>[^<]*/(?:valor-intrinseco|intrinsic-value)/[^<]*</loc>.*?</url>\n?", "", tx)
nuevo = "".join(f"<url><loc>{SITIO}{u}</loc><lastmod>{HOY}</lastmod><priority>0.6</priority></url>\n" for u in urls)
tx = tx.replace("</urlset>", nuevo + "</urlset>")
sm.write_text(tx, encoding="utf-8")
print(f"{len(filas)} empresas, {len(urls)} direcciones")
