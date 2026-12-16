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
            o += f"<tr><td>{nm[k][1 if en else 0]}</td><td>{n(x, en)} $</td></tr>" if not en else f"<tr><td>{nm[k][1]}</td><td>${n(x, True)}</td></tr>"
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
<p><a href="/en/intrinsic-value/">All companies</a> · <a href="/en/intrinsic-value/undervalued-stocks.html">Undervalued stocks today</a> · <a href="{ruta_es}">Ver en español</a></p>
'''
    else:
        o += f'''<h2>Cómo leer esto</h2>
<p>El valor intrínseco es una estimación de lo que vale un negocio por sus propias cifras, no por su precio del día. Combinamos varios métodos porque cada uno tiene puntos ciegos, y mostramos la distancia entre ellos para que veas cuánto discrepan. Los datos salen de las cuentas oficiales de la SEC y de precios de mercado; pueden ser erróneos o estar desfasados. Esta página es información general, no asesoramiento personalizado, y no promete ninguna rentabilidad.</p>
<div class="planbox"><h2>Sigue {html.escape(t)} gratis</h2>
<p>Cuenta gratis: veredicto y valor estimado de cada empresa, mercados, noticias y hasta 5 favoritas.</p>
<p><a class="cta" href="/?cuenta=crear">Crear cuenta gratis</a> <a class="cta cta2" href="/?t={qt}">Ver el análisis completo de {html.escape(t)}</a></p>
<p class="sm">Premium (abre muy pronto): estados financieros de 10 años, compras y ventas de directivos, comparador, correo diario y avisos por Telegram. <a href="/?planes=1">Apuntarme a la lista de espera de Premium</a> · <a href="/como-funciona.html">Cómo funciona</a></p></div>
<p><a href="/valor-intrinseco/">Todas las empresas</a> · <a href="/valor-intrinseco/acciones-infravaloradas.html">Acciones infravaloradas hoy</a> · <a href="{ruta_en}">View in English</a></p>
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
    o += ('<p><a class="cta cta2" href="/en/intrinsic-value/undervalued-stocks.html">See today\'s undervalued stocks</a></p>\n' if en else
          '<p><a class="cta cta2" href="/valor-intrinseco/acciones-infravaloradas.html">Ver las acciones infravaloradas de hoy</a></p>\n')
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
        o += "<h2>How to read this list</h2>\n<p>A big margin of safety is a reason to look closer, not a reason to buy: a cheap price can reflect real problems (a value trap). Open each company to see the methods behind its estimate, how much they disagree, its scenarios and its next scheduled review.</p>\n<h2>Frequently asked questions</h2>\n"
    else:
        faq = [("¿Qué es una acción infravalorada?", "Una acción cuyo precio de mercado está por debajo de una estimación de lo que vale el negocio por sus propias cifras (su valor intrínseco). La distancia entre ambos es el margen de seguridad."),
               ("¿Cómo se elige esta lista?", "Hacemos la media de varios métodos de valoración (flujo de caja descontado, múltiplos de empresas parecidas y otros cuando los datos lo permiten) con las cuentas oficiales de la SEC. Una empresa entra cuando su último cierre está al menos un 25 % por debajo de esa media, su salud financiera no está calificada como frágil y la fiabilidad de sus datos no es baja."),
               ("¿Cada cuánto se actualiza?", "Cada día de mercado, después del cálculo con los precios de cierre. Arriba se indica la fecha del último cierre."),
               ("¿Es una recomendación de compra?", "No. Es información general de un modelo simplificado. Un precio bajo puede reflejar problemas reales que el modelo no ve, y las estimaciones pueden ser erróneas o estar desfasadas. Invertir conlleva riesgo de perder dinero.")]
        o += "<h2>Cómo leer esta lista</h2>\n<p>Un margen de seguridad grande es un motivo para mirar más de cerca, no para comprar: un precio barato puede reflejar problemas reales (una trampa de valor). Abre cada empresa para ver los métodos de su estimación, cuánto discrepan, sus escenarios y su próxima revisión.</p>\n<h2>Preguntas frecuentes</h2>\n"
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
urls = ["/valor-intrinseco/", "/en/intrinsic-value/", "/valor-intrinseco/acciones-infravaloradas.html", "/en/intrinsic-value/undervalued-stocks.html"] + urls

# mapa del sitio: se quitan las líneas generadas antes y se ponen las de hoy
sm = raiz / "sitemap.xml"
tx = sm.read_text(encoding="utf-8")
tx = re.sub(r"<url><loc>[^<]*/(?:valor-intrinseco|intrinsic-value)/[^<]*</loc>.*?</url>\n?", "", tx)
nuevo = "".join(f"<url><loc>{SITIO}{u}</loc><lastmod>{HOY}</lastmod><priority>0.6</priority></url>\n" for u in urls)
tx = tx.replace("</urlset>", nuevo + "</urlset>")
sm.write_text(tx, encoding="utf-8")
print(f"{len(filas)} empresas, {len(urls)} direcciones")
