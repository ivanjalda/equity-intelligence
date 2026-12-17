# -*- coding: utf-8 -*-
"""Páginas HTML (ES/EN) e informes PDF de La Mesa de las Leyendas. Solo biblioteca estándar.
Todo se genera a partir de los mismos resultados que escribe data/legends/latest.json."""
import html
import json

import legends_pdf as pdf
import legends_rules as L

SITIO = "https://equityintrinsic.com"
ES_DIR, EN_DIR = "mesa-de-las-leyendas", "en/legends-table"
PATH = {"es": {"index": f"/{ES_DIR}/", "methods": f"/{ES_DIR}/metodos.html", "pdf": f"/{ES_DIR}/informes/{{t}}.pdf"},
        "en": {"index": f"/{EN_DIR}/", "methods": f"/{EN_DIR}/methods.html", "pdf": f"/{EN_DIR}/reports/{{t}}.pdf"}}
VERB = {"es": {"FOR": "A FAVOR", "WAIT": "ESPERAR", "AGAINST": "EN CONTRA"}, "en": {"FOR": "FOR", "WAIT": "WAIT", "AGAINST": "AGAINST"}}
CLS = {"FOR": "f", "WAIT": "w", "AGAINST": "a"}
GLY = {"FOR": "✓", "WAIT": "~", "AGAINST": "✕"}
DISC = {"en": "These are not the investors; it's our reading of their published methods. Not investment advice.",
        "es": "No son los inversores: es nuestra lectura de sus métodos publicados. No es asesoramiento de inversión."}
DISC_LONG = {"en": "The verdicts come from fixed, public rules applied to real numbers by a computer program. The investors named have not reviewed or endorsed anything here, we use no photos or likenesses of anyone, and nothing on this page is a quotation. Information, not financial advice; investing involves the risk of losing money.",
             "es": "Los veredictos salen de reglas fijas y públicas aplicadas a cifras reales por un programa informático. Los inversores citados no han revisado ni respaldado nada de esto, no usamos fotos ni imágenes de nadie y nada de esta página es una cita textual. Información, no asesoramiento financiero; invertir conlleva riesgo de perder dinero."}
SRC_NAMES = {"S1": {"en": "SEC EDGAR", "es": "SEC EDGAR"}, "S2": {"en": "Market close", "es": "Cierre de mercado"},
             "S3": {"en": "Price history", "es": "Histórico de precios"}, "S4": {"en": "Site valuation", "es": "Valoración de la web"}}
RGB = {"FOR": (0.03, 0.60, 0.51), "WAIT": (0.77, 0.55, 0.0), "AGAINST": (0.95, 0.21, 0.27)}


def e(s):
    return html.escape(str(s), quote=True)


def tally_text(t, lg):
    if lg == "es":
        return f"{t['FOR']} a favor · {t['WAIT']} en espera · {t['AGAINST']} en contra"
    return f"{t['FOR']} for · {t['WAIT']} wait · {t['AGAINST']} against"


def fact_text(f, lg):
    k = f["kind"]
    if k == "n":
        return L.fnum(f["v"], "", f["dec"], lg)
    return L.fnum(f["v"], k, f["dec"], lg)


def src_label(rec, code, lg):
    s = rec["sources"].get(code, {})
    return s.get(lg) or s.get("en") or code


def refs_to_sources(rec, refs):
    facts = {f["key"]: f for f in rec["facts"]}
    out = []
    for k in refs:
        f = facts.get(k)
        if not f:
            if len(k) == 2 and k[0] == "S" and k[1].isdigit():      # código de fuente directo
                if k not in out:
                    out.append(k)
            continue
        for part in f["src"].split("+"):
            if part not in out:
                out.append(part)
    return sorted(out)


def src_chips(rec, codes, lg):
    return "".join(f'<a class="src" href="#{rec["t"]}-src" title="{e(SRC_NAMES[c][lg])}">{c}</a>' for c in codes)


def src_tags(codes):
    return f' <span class="tg">[{" ".join(codes)}]</span>' if codes else ""


def feat_choice(recs):
    """Acción del día: la mesa más dividida (mínimo entre A FAVOR y EN CONTRA); desempate por veredictos con opinión."""
    def key(r):
        t = r["tally"]
        return (min(t["FOR"], t["AGAINST"]), t["FOR"] + t["AGAINST"], -t["insufficient"], r["t"])
    return max(recs, key=key)


# =============================================================================================== HTML
CSS = """
.lg{width:100%;padding:20px clamp(14px,3vw,44px) 44px}
.lg *{box-sizing:border-box}
.lg h1{margin:4px 0 8px;font-size:clamp(26px,3.4vw,42px);line-height:1.15;color:var(--gold)}
.lg h2{margin:34px 0 6px;font-size:clamp(20px,2.2vw,27px);color:var(--gold);padding-bottom:8px;border-bottom:2px solid var(--gold)}
.lg .lede{font-size:clamp(16px,1.3vw,19px);color:var(--t);margin:0 0 6px;line-height:1.55}
.lg .sub{color:var(--m);margin:6px 0 16px;font-size:14px}
.hero{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:22px;width:100%;align-items:stretch}
.disc{border-left:4px solid var(--gold);background:var(--p2);padding:12px 16px;border-radius:6px;margin:14px 0;font-size:15px;line-height:1.5}
.disc strong{color:var(--w)}
.feat{background:var(--p);border:1px solid var(--gold);border-radius:12px;padding:18px 20px;min-width:0}
.feat .k{color:var(--gold);font-size:12px;text-transform:uppercase;letter-spacing:.8px;font-weight:700}
.feat .tk{font-size:34px;font-weight:800;color:var(--w);line-height:1.1;margin:4px 0}
.feat .cs{font-size:18px;color:var(--w);margin:8px 0 4px;font-weight:600}
.av{position:relative;display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:50%;font:700 12px/1 -apple-system,Roboto,"Segoe UI",sans-serif;border:2px solid var(--b);background:var(--p2);color:var(--w);flex:none}
.av i{position:absolute;right:-4px;bottom:-4px;width:15px;height:15px;border-radius:50%;font:700 9px/15px sans-serif;text-align:center;color:#fff;font-style:normal;background:var(--b)}
.av.f{border-color:var(--g);background:rgba(8,153,129,.16)}.av.f i{background:var(--g)}
.av.w{border-color:var(--y);background:rgba(197,139,0,.16)}.av.w i{background:var(--y);color:#000}
.av.a{border-color:var(--r);background:rgba(242,54,69,.16)}.av.a i{background:var(--r)}
.av.big{width:42px;height:42px;font-size:14px}
.strip{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.pl{display:inline-block;font-size:12px;font-weight:800;padding:3px 10px;border-radius:5px;color:#fff;white-space:nowrap;letter-spacing:.3px}
.pl.f{background:var(--g)}.pl.w{background:var(--y);color:#000}.pl.a{background:var(--r)}
.pl.ins{opacity:.85;font-weight:700}
.bar{display:flex;height:10px;border-radius:5px;overflow:hidden;background:var(--b);margin:8px 0 6px}
.bar span{display:block;height:100%}.bar .f{background:var(--g)}.bar .w{background:var(--y)}.bar .a{background:var(--r)}
.tl{font-size:15px;color:var(--w);font-weight:700}.tl small{color:var(--m);font-weight:400}
.ctl{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:14px 0 14px;width:100%}
.ctl input,.ctl select{background:var(--bg);border:1px solid var(--b);color:var(--t);padding:9px 12px;border-radius:7px;font:inherit;font-size:14px}
.ctl input{min-width:220px;flex:0 1 280px}
.board{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,440px),1fr));gap:16px;width:100%;align-items:start}
.lg-card{background:var(--p);border:1px solid var(--b);border-radius:12px;padding:16px 18px;min-width:0;scroll-margin-top:14px}
.lg-card[hidden]{display:none}
.lg-card:has(details.all[open]){grid-column:1/-1;border-color:var(--gold)}
.lg-card:target{border-color:var(--gold)}
.ch{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap}
.ch .tk{font-size:24px;font-weight:800;color:var(--w);line-height:1.1}
.ch .nm{color:var(--m);font-size:13px}
.ch .px{text-align:right;font-size:13px;color:var(--m)}.ch .px b{color:var(--w);font-size:17px;display:block}
.cons{margin:6px 0 10px;font-size:16px;color:var(--w);font-weight:600}
.acts{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:10px}
.btn2{display:inline-block;background:var(--bg);border:1px solid var(--b);color:var(--t);padding:8px 14px;border-radius:7px;text-decoration:none;font-size:14px;cursor:pointer}
.btn2:hover{border-color:var(--gold)}.btn2.gold{background:var(--gold);color:#10131b;border-color:var(--gold);font-weight:700}
details.all>summary{cursor:pointer;color:var(--gold);font-weight:700;margin:12px 0 8px;list-style:none}
details.all>summary::-webkit-details-marker{display:none}
details.all>summary::before{content:"▸ "}details.all[open]>summary::before{content:"▾ "}
.mgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,330px),1fr));gap:10px;width:100%}
.mc{background:var(--p2);border:1px solid var(--b);border-radius:10px;padding:11px 13px;min-width:0}
.mc.f{border-left:4px solid var(--g)}.mc.w{border-left:4px solid var(--y)}.mc.a{border-left:4px solid var(--r)}
.mh{display:flex;align-items:center;gap:10px;margin-bottom:6px}.mh b{color:var(--w);font-size:14.5px;flex:1;min-width:0}
.mc p{margin:4px 0 6px;font-size:14px;line-height:1.45;color:var(--t)}
.src{display:inline-block;font-size:10.5px;font-weight:700;padding:0 6px;border:1px solid var(--b);border-radius:4px;color:var(--m);text-decoration:none;margin:0 4px 0 0}
.src:hover{color:var(--gold);border-color:var(--gold)}
details.rl>summary{cursor:pointer;color:var(--m);font-size:12.5px;margin-top:4px}
details.rl ul{margin:6px 0 0;padding:0;list-style:none;font-size:12.5px;line-height:1.4}
details.rl li{padding:3px 0 3px 20px;position:relative;color:var(--t)}
details.rl li::before{position:absolute;left:0;top:3px;font-weight:700}
details.rl li.y::before{content:"✓";color:var(--g)}details.rl li.n::before{content:"✕";color:var(--r)}details.rl li.u::before{content:"–";color:var(--m)}
.tg{color:var(--m);font-size:11px;white-space:nowrap}
.srcs{font-size:12.5px;color:var(--m);margin-top:12px;line-height:1.5}.srcs a{color:var(--gold)}
.lock{position:relative;border:1px dashed var(--gold);border-radius:12px;padding:20px;margin-top:18px;overflow:hidden;background:var(--p)}
.lock .blur{filter:blur(5px);opacity:.55;pointer-events:none;user-select:none;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:10px;margin-bottom:14px}
.lock .blur div{background:var(--p2);border:1px solid var(--b);border-radius:8px;padding:12px;font-size:14px}
.lock h3{margin:0 0 6px;color:var(--gold);font-size:20px}.lock ul{margin:8px 0 14px;padding-left:20px}.lock li{margin:3px 0}
.mgrid2{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,520px),1fr));gap:16px;width:100%;align-items:start}
.met{background:var(--p);border:1px solid var(--b);border-radius:12px;padding:16px 18px;min-width:0;scroll-margin-top:14px}
.met h3{margin:0;color:var(--gold);font-size:19px}.met h4{margin:12px 0 4px;color:var(--w);font-size:14px}
.met p,.met li{font-size:14.5px;line-height:1.5}.met ul{margin:4px 0 0;padding-left:20px}
.stepgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px;margin:14px 0;width:100%}
.stepgrid div{background:var(--p);border:1px solid var(--b);border-radius:10px;padding:14px;font-size:14.5px;line-height:1.45}.stepgrid b{display:block;color:var(--gold);font-size:16px;margin-bottom:4px}
@media(max-width:900px){.hero{grid-template-columns:minmax(0,1fr)}}
"""

JS = """
(function(){
var q=document.getElementById('lg-q'),s=document.getElementById('lg-sort'),f=document.getElementById('lg-f'),b=document.getElementById('lg-board');
if(q&&s&&f&&b){
var cards=[].slice.call(b.querySelectorAll('.lg-card'));
function run(){
 var t=(q.value||'').trim().toUpperCase(),m=f.value,k=s.value;
 cards.forEach(function(c){
  var ok=!t||c.dataset.t.indexOf(t)>=0||c.dataset.n.indexOf(t)>=0;
  if(m==='for')ok=ok&&(+c.dataset.f>=3);
  if(m==='against')ok=ok&&(+c.dataset.a>=5);
  if(m==='split')ok=ok&&(+c.dataset.f>=2&&+c.dataset.a>=2);
  c.hidden=!ok;
 });
 cards.slice().sort(function(x,y){
  if(k==='t')return x.dataset.t<y.dataset.t?-1:1;
  if(k==='for')return (+y.dataset.f)-(+x.dataset.f)||(+x.dataset.i)-(+y.dataset.i);
  if(k==='against')return (+y.dataset.a)-(+x.dataset.a)||(+x.dataset.i)-(+y.dataset.i);
  return (+x.dataset.i)-(+y.dataset.i);
 }).forEach(function(c){b.appendChild(c)});
}
q.addEventListener('input',run);s.addEventListener('change',run);f.addEventListener('change',run);
}
function openHash(){
 var h=location.hash.slice(1);if(!h)return;
 var el=document.getElementById(h);if(!el)return;
 var d=el.querySelector?el.querySelector('details.all'):null;
 if(d)d.open=true;
 try{el.scrollIntoView()}catch(e){}
}
window.addEventListener('hashchange',openHash);openHash();
})();
"""


def head(lg, title, desc, canon_path, alt_es, alt_en, extra_ld=None):
    en = lg == "en"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": title, "url": SITIO + canon_path, "description": desc, "inLanguage": lg,
         "isPartOf": {"@id": SITIO + "/#web"}, "publisher": {"@type": "Organization", "name": "Equity Intrinsic", "url": SITIO + "/", "parentOrganization": {"@type": "Organization", "name": "Community16 LLC"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equity Intrinsic", "item": SITIO + ("/en/" if en else "/")},
            {"@type": "ListItem", "position": 2, "name": "The Legends Table" if en else "La Mesa de las Leyendas", "item": SITIO + PATH[lg]["index"]}]}]}
    if extra_ld:
        ld["@graph"].append(extra_ld)
    return f"""<!DOCTYPE html>
<html lang="{lg}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Equity Intrinsic"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{SITIO}/logo-completo.png">
<link rel="canonical" href="{SITIO}{canon_path}">
<link rel="alternate" hreflang="es" href="{SITIO}{alt_es}">
<link rel="alternate" hreflang="en" href="{SITIO}{alt_en}">
<link rel="alternate" hreflang="x-default" href="{SITIO}{alt_es}">
<link rel="icon" type="image/png" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/estilo.css">
<script src="/tema.js"></script>
<style>.lang{{font-size:12px;margin-right:10px;color:var(--m);white-space:nowrap}}.lang a{{color:var(--gold);text-decoration:none;font-weight:700}}.lang b{{color:var(--t)}}{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="texto">
"""


def header(lg, here):
    en = lg == "en"
    other = PATH["es" if en else "en"][here]
    lang = (f'<a href="{other}" hreflang="es" onclick="try{{localStorage.setItem(\'ei_lang\',\'es\')}}catch(e){{}}">ES</a> | <b>EN</b>' if en else
            f'<b>ES</b> | <a href="{other}" hreflang="en" onclick="try{{localStorage.setItem(\'ei_lang\',\'en\')}}catch(e){{}}">EN</a>')
    root = "/en/" if en else "/"
    return f"""<header class="cab">
  <a class="marca" href="{root}"><img src="/icono-48.png" alt="" width="30" height="30"> Equity Intrinsic</a>
  <div class="acc">
    <span class="lang" translate="no">{lang}</span>
    <a class="bt" href="{'/en/learn.html' if en else '/aprender.html'}">{'Learn' if en else 'Aprender'}</a>
    <a class="bt" href="{'/en/how-it-works.html' if en else '/como-funciona.html'}">{'How it works' if en else 'Cómo funciona'}</a>
    <a class="bt" href="{PATH[lg]['index']}"{' style="border-color:var(--gold);color:var(--gold)"' if here == 'index' else ''}>{'Legends Table' if en else 'Mesa de las Leyendas'}</a>
    <a class="bt" href="{root}">{'← Back to the site' if en else '← Volver a la web'}</a>
    <button class="bt" type="button" data-tema-btn onclick="cambiarTema()" title="{'Switch between light and night mode' if en else 'Cambiar entre modo claro y modo noche'}">{'☀ Light mode' if en else '☀ Modo claro'}</button>
  </div>
</header>
"""


def footer(lg):
    if lg == "en":
        return """<footer class="pie">
  <p><strong>Information, not financial advice.</strong> Investing involves the risk of losing money. These are not the investors; it's our reading of their published methods.</p>
  <p><a href="/en/legal-notice.html">Legal notice</a> <a href="/en/privacy.html">Privacy</a> <a href="/en/cookies.html">Cookies</a> <a href="/en/risk-warning.html">Risk warning</a> <a href="/en/how-it-works.html">How it works</a> <a href="/en/learn.html">Learn</a> <a href="/en/legends-table/">Legends Table</a></p>
  <p>© Community16 LLC. New Mexico, USA.</p>
</footer>
<script defer src="/analitica.js"></script>
<script>""" + JS + """</script>
</body>
</html>
"""
    return """<footer class="pie">
  <p><strong>Información, no asesoramiento financiero.</strong> Invertir conlleva riesgo de perder dinero. No son los inversores: es nuestra lectura de sus métodos publicados.</p>
  <p><a href="/aviso-legal.html">Aviso legal</a> <a href="/privacidad.html">Privacidad</a> <a href="/cookies.html">Cookies</a> <a href="/riesgo.html">Aviso de riesgo</a> <a href="/como-funciona.html">Cómo funciona</a> <a href="/aprender.html">Aprender</a> <a href="/mesa-de-las-leyendas/">Mesa de las Leyendas</a></p>
  <p>© Community16 LLC. Nuevo México, EE. UU.</p>
</footer>
<script defer src="/analitica.js"></script>
<script>""" + JS + """</script>
</body>
</html>
"""


def avatar(r, lg, big=False):
    cl = CLS[r["verdict"]]
    tip = f'{r["name"][lg]}: {VERB[lg][r["verdict"]]}' + (" (" + ("datos insuficientes" if lg == "es" else "insufficient data") + ")" if r["insufficient"] else "")
    return f'<span class="av {cl}{" big" if big else ""}" role="img" aria-label="{e(tip)}" title="{e(tip)}">{e(r["ini"])}<i aria-hidden="true">{GLY[r["verdict"]]}</i></span>'


def pill(r, lg):
    txt = VERB[lg][r["verdict"]]
    if r["insufficient"]:
        txt += " · " + ("datos insuficientes" if lg == "es" else "insufficient data")
    return f'<span class="pl {CLS[r["verdict"]]}{" ins" if r["insufficient"] else ""}">{e(txt)}</span>'


def bar(t):
    tot = max(1, t["FOR"] + t["WAIT"] + t["AGAINST"])
    return '<div class="bar" aria-hidden="true">' + "".join(f'<span class="{c}" style="flex:{t[k]}"></span>' for c, k in (("f", "FOR"), ("w", "WAIT"), ("a", "AGAINST")) if t[k]) + "</div>"


def method_card(rec, r, lg):
    en = lg == "en"
    chips = src_chips(rec, refs_to_sources(rec, sorted({k for c in r["checks"] for k in c["refs"]})), lg)
    lis = "".join(f'<li class="{"y" if c["ok"] is True else ("n" if c["ok"] is False else "u")}">{e(c[lg])}{src_tags(refs_to_sources(rec, c["refs"]))}</li>' for c in r["checks"])
    rules = f'<details class="rl"><summary>{"Rules and numbers" if en else "Reglas y cifras"}</summary><ul>{lis}</ul></details>' if lis else ""
    nm = r["name"][lg]
    return (f'<div class="mc {CLS[r["verdict"]]}"><div class="mh">{avatar(r, lg)}<b>{e(nm)}</b>{pill(r, lg)}</div>'
            f'<p>{e(r["reason"][lg])}</p><div>{chips}</div>{rules}</div>')


def stock_card(rec, i, lg):
    en = lg == "en"
    t = rec["tally"]
    strip = "".join(avatar(r, lg) for r in rec["results"])
    mgrid = "".join(method_card(rec, r, lg) for r in rec["results"])
    ins = ""
    if t["insufficient"]:
        ins = f' <small>({t["insufficient"]} {"with insufficient data" if en else "con datos insuficientes"})</small>'
    s1 = rec["sources"].get("S1", {})
    srcs = "<br>".join(
        f'<b>{c}</b> {e(src_label(rec, c, lg))}' + (f' · <a href="{e(rec["sources"][c]["url"])}" rel="noopener" target="_blank">{"link" if en else "enlace"}</a>' if rec["sources"].get(c, {}).get("url") else "")
        + (f' · <a href="{e(rec["sources"][c]["url2"])}" rel="noopener" target="_blank">{"XBRL data" if en else "datos XBRL"}</a>' if rec["sources"].get(c, {}).get("url2") else "")
        for c in ("S1", "S2", "S3", "S4") if c in rec["sources"])
    pdf_url = PATH[lg]["pdf"].format(t=rec["t"])
    return f"""<article class="lg-card" id="{e(rec['t'])}" data-t="{e(rec['t'])}" data-n="{e(rec['name'].upper())}" data-f="{t['FOR']}" data-a="{t['AGAINST']}" data-i="{i}">
<div class="ch"><div><div class="tk">{e(rec['t'])}</div><div class="nm">{e(rec['name'])}</div></div>
<div class="px"><b>{L.fnum(rec['price'], '$', 2, lg)}</b>{'close' if en else 'cierre'} {e(rec['price_date'])} · {e(rec['fy'])}</div></div>
<div class="strip" role="list">{strip}</div>
{bar(t)}<div class="tl">{e(tally_text(t, lg))}{ins}</div>
<div class="cons">{e(rec['consensus'][lg])}</div>
<div class="acts"><a class="btn2 gold" href="{pdf_url}" download>{'Download report (PDF)' if en else 'Descargar informe (PDF)'}</a><a class="btn2" href="#{e(rec['t'])}" onclick="var d=document.querySelector('#{e(rec['t'])} details.all');if(d)d.open=true">{'Open the 13 verdicts' if en else 'Abrir los 13 veredictos'}</a></div>
<details class="all"><summary>{'The 13 verdicts for ' + e(rec['t']) if en else 'Los 13 veredictos de ' + e(rec['t'])}</summary>
<div class="mgrid">{mgrid}</div>
<div class="srcs" id="{e(rec['t'])}-src"><b>{'Where every number comes from' if en else 'De dónde sale cada cifra'}</b><br>{srcs}</div>
</details>
</article>"""


def index_page(lg, data, recs):
    en = lg == "en"
    d = max(r["price_date"] for r in recs)
    title = ("The Legends Table: 13 famous investing methods applied to one stock | Equity Intrinsic" if en else
             "La Mesa de las Leyendas: 13 métodos de grandes inversores aplicados a una acción | Equity Intrinsic")
    desc = ("For each stock, 13 published investing methods (Buffett, Graham, Lynch, Munger and more) applied to real SEC numbers: FOR, WAIT or AGAINST, with the numbers behind every verdict. Free daily selection, PDF reports. Not investment advice." if en else
            "Para cada acción, 13 métodos de inversión publicados (Buffett, Graham, Lynch, Munger y más) aplicados a cifras reales de la SEC: A FAVOR, ESPERAR o EN CONTRA, con las cifras de cada veredicto. Selección diaria gratuita e informes en PDF. No es asesoramiento de inversión.")
    f = feat_choice(recs)
    ft = f["tally"]
    fstrip = "".join(avatar(r, lg, True) for r in f["results"])
    cards = "\n".join(stock_card(r, i, lg) for i, r in enumerate(recs))
    sample = "".join(f"<div><b>• • •</b> · {'▢' * 13}</div>" for _ in range(6))
    plans = "/en/#planes" if en else "/#planes"
    T = {
        "h1": "The Legends Table" if en else "La Mesa de las Leyendas",
        "lede": ("Thirteen famous investing methods, one stock. Each method is a short set of public rules, written by us from what its author published, and applied to real numbers from the company's SEC filings. Each gives a verdict (green FOR, amber WAIT, red AGAINST) and a one-line reason that shows the numbers."
                 if en else "Trece métodos de inversión famosos, una acción. Cada método es un pequeño conjunto de reglas públicas, escritas por nosotros a partir de lo que su autor publicó, y aplicadas a cifras reales de los informes de la empresa en la SEC. Cada uno da un veredicto (verde A FAVOR, ámbar ESPERAR, rojo EN CONTRA) y una razón de una línea con las cifras."),
        "step1": ("13 methods" if en else "13 métodos"), "step1t": ("Buffett, Graham, Lynch, Munger, Fisher, Greenblatt, Templeton, Klarman, Bogle, Dreman, O'Neil, Piotroski and a Dorsey-style moat test." if en else "Buffett, Graham, Lynch, Munger, Fisher, Greenblatt, Templeton, Klarman, Bogle, Dreman, O'Neil, Piotroski y una prueba de foso al estilo Dorsey."),
        "step2": ("Real numbers" if en else "Cifras reales"), "step2t": ("SEC annual reports (EDGAR) and daily market closes. If a number is missing the method says WAIT · insufficient data; we never invent one." if en else "Informes anuales de la SEC (EDGAR) y cierres diarios de mercado. Si falta una cifra, el método dice ESPERAR · datos insuficientes; nunca la inventamos."),
        "step3": ("Same rules every day" if en else "Mismas reglas cada día"), "step3t": ("A computer program applies fixed rules. No opinion, no AI text decides a verdict. Every rule and threshold is published." if en else "Un programa aplica reglas fijas. Ninguna opinión ni texto de IA decide un veredicto. Cada regla y cada umbral están publicados."),
        "step4": ("A report you can download" if en else "Un informe que puedes descargar"), "step4t": ("A multi-page PDF per stock where every number shows its source and date." if en else "Un PDF de varias páginas por acción donde cada cifra muestra su fuente y su fecha."),
        "feat_k": ("Table of the day: where the legends disagree most" if en else "Mesa del día: donde más discrepan las leyendas"),
        "feat_open": ("See the 13 verdicts" if en else "Ver los 13 veredictos"),
        "today": ("Today's free selection" if en else "Selección gratuita de hoy"),
        "today_sub": (f"{len(recs)} stocks, refreshed daily. Prices are the last market close, not live (latest close {d})." if en else f"{len(recs)} acciones, renovadas cada día. Los precios son del último cierre de mercado, no en directo (último cierre {d})."),
        "q": ("Search ticker or name" if en else "Buscar ticker o nombre"),
        "fa": ("All stocks" if en else "Todas"), "fb": ("3+ methods FOR" if en else "3 o más A FAVOR"), "fc": ("5+ methods AGAINST" if en else "5 o más EN CONTRA"), "fd": ("Divided table (2+ FOR and 2+ AGAINST)" if en else "Mesa dividida (2+ a favor y 2+ en contra)"),
        "sa": ("Order: today's rotation" if en else "Orden: rotación de hoy"), "sb": ("Order: ticker A-Z" if en else "Orden: ticker A-Z"), "sc": ("Order: most FOR" if en else "Orden: más A FAVOR"), "sd": ("Order: most AGAINST" if en else "Orden: más EN CONTRA"),
        "how": ("How each method is scored" if en else "Cómo se puntúa cada método"),
        "lock_h": ("Premium (waiting list): the whole table" if en else "Premium (lista de espera): toda la mesa"),
        "lock_t": ("Today's free selection is a sample. Premium, which is on its waiting list, is planned to add:" if en else "La selección de hoy es una muestra. Premium, que está en lista de espera, prevé añadir:"),
        "lock_l": (["The full list of stocks every day, and any ticker you ask for", "History of each stock's verdicts and an alert when its consensus changes", "All the PDF reports in one download"] if en else ["La lista completa de acciones cada día y cualquier ticker que pidas", "Historial de los veredictos de cada acción y aviso cuando cambie su consenso", "Todos los informes en PDF en una sola descarga"]),
        "lock_b": ("Join the Premium waiting list" if en else "Apuntarme a la lista de espera de Premium"),
        "lock_f": ("Nothing is charged: the waiting list is free and no payment is taken here." if en else "No se cobra nada: la lista de espera es gratuita y aquí no se hace ningún cobro."),
    }
    legal = f'<div class="disc"><strong>{e(DISC[lg])}</strong> {e(DISC_LONG[lg])}</div>'
    return (head(lg, title, desc, PATH[lg]["index"], PATH["es"]["index"], PATH["en"]["index"]) + header(lg, "index") + f"""<main class="lg">
<div class="hero"><div>
<h1>{e(T['h1'])}</h1>
<p class="lede">{e(T['lede'])}</p>
{legal}
<div class="stepgrid"><div><b>{e(T['step1'])}</b>{e(T['step1t'])}</div><div><b>{e(T['step2'])}</b>{e(T['step2t'])}</div><div><b>{e(T['step3'])}</b>{e(T['step3t'])}</div><div><b>{e(T['step4'])}</b>{e(T['step4t'])}</div></div>
<a class="btn2" href="{PATH[lg]['methods']}">{e(T['how'])} →</a> <a class="btn2" href="{'/en/intrinsic-value/13f-big-funds.html' if en else '/valor-intrinseco/grandes-fondos-13f.html'}">{'What the big funds bought (13F)' if en else 'Qué compran los grandes fondos (13F)'} →</a>
</div>
<aside class="feat"><div class="k">{e(T['feat_k'])}</div><div class="tk">{e(f['t'])}</div><div class="nm" style="color:var(--m)">{e(f['name'])} · {L.fnum(f['price'], '$', 2, lg)} ({'close' if en else 'cierre'} {e(f['price_date'])})</div>
<div class="strip">{fstrip}</div>{bar(ft)}<div class="tl">{e(tally_text(ft, lg))}</div><div class="cs">{e(f['consensus'][lg])}</div>
<div class="acts"><a class="btn2 gold" href="#{e(f['t'])}" onclick="var d=document.querySelector('#{e(f['t'])} details.all');if(d)d.open=true">{e(T['feat_open'])}</a><a class="btn2" href="{PATH[lg]['pdf'].format(t=f['t'])}" download>PDF</a></div>
<div class="srcs" style="margin-top:16px"><b>{'How to read the circles' if en else 'Cómo leer los círculos'}</b><br>
<span class="av f" style="width:22px;height:22px;font-size:9px"><i style="width:11px;height:11px;line-height:11px;font-size:7px">✓</i></span> <b>{VERB[lg]['FOR']}</b>: {'the rules of the method are met by the numbers' if en else 'las cifras cumplen las reglas del método'}<br>
<span class="av w" style="width:22px;height:22px;font-size:9px"><i style="width:11px;height:11px;line-height:11px;font-size:7px">~</i></span> <b>{VERB[lg]['WAIT']}</b>: {'partly met, or a needed number is missing' if en else 'se cumplen en parte, o falta una cifra necesaria'}<br>
<span class="av a" style="width:22px;height:22px;font-size:9px"><i style="width:11px;height:11px;line-height:11px;font-size:7px">✕</i></span> <b>{VERB[lg]['AGAINST']}</b>: {'clearly not met' if en else 'claramente no se cumplen'}<br>
{'Circles show each method monogram, in this order: ' if en else 'Cada círculo es el monograma de un método, en este orden: '}{', '.join(m['name'][lg].split(' (')[0] for m in L.METHODS)}.</div></aside></div>
<h2 id="hoy">{e(T['today'])}</h2><p class="sub">{e(T['today_sub'])}</p>
<div class="ctl"><input id="lg-q" type="search" placeholder="{e(T['q'])}" aria-label="{e(T['q'])}">
<select id="lg-f" aria-label="Filter"><option value="all">{e(T['fa'])}</option><option value="for">{e(T['fb'])}</option><option value="against">{e(T['fc'])}</option><option value="split">{e(T['fd'])}</option></select>
<select id="lg-sort" aria-label="Sort"><option value="i">{e(T['sa'])}</option><option value="t">{e(T['sb'])}</option><option value="for">{e(T['sc'])}</option><option value="against">{e(T['sd'])}</option></select></div>
<div class="board" id="lg-board">
{cards}
</div>
<section class="lock" aria-label="Premium"><div class="blur" aria-hidden="true">{sample}</div><h3>{e(T['lock_h'])}</h3><p style="margin:0">{e(T['lock_t'])}</p><ul>{''.join('<li>' + e(x) + '</li>' for x in T['lock_l'])}</ul>
<a class="btn2 gold" href="{plans}">{e(T['lock_b'])}</a> <span class="sub">{e(T['lock_f'])}</span></section>
</main>
""" + footer(lg))


def methods_page(lg, data):
    en = lg == "en"
    title = ("How each method is scored | The Legends Table | Equity Intrinsic" if en else "Cómo se puntúa cada método | La Mesa de las Leyendas | Equity Intrinsic")
    desc = ("Every rule and threshold behind the 13 verdicts of the Legends Table, with the published works they come from and their limits." if en else
            "Cada regla y cada umbral detrás de los 13 veredictos de la Mesa de las Leyendas, con las obras publicadas de las que proceden y sus límites.")
    cards = []
    for m in L.METHODS:
        v = m["verdicts"][lg]
        cards.append(f"""<article class="met" id="{m['id']}"><div class="mh"><span class="av big">{e(m['ini'])}</span><h3>{e(m['name'][lg])}</h3></div>
<h4>{'Published work' if en else 'Obra publicada'}</h4><p>{e(m['works'][lg])}</p>
<h4>{'The idea' if en else 'La idea'}</h4><p>{e(m['idea'][lg])}</p>
<h4>{'Rules we apply' if en else 'Reglas que aplicamos'}</h4><ul>{''.join('<li>' + e(a[0 if en else 1]) + '</li>' for a in m['rules'])}</ul>
<h4>{'How the verdict is decided' if en else 'Cómo se decide el veredicto'}</h4><p>{e(v)}</p>
<h4>{'Limits' if en else 'Límites'}</h4><p>{e(m['limits'][lg])}</p></article>""")
    general = {
        "en": [("What this is", "Each method is a short list of yes/no rules plus thresholds. We wrote the rules ourselves, as a plain reading of what each author published (books, letters, papers). The thresholds (for example 'ROE of 15% or more') are our own parameters chosen to express the idea; they are not quotations and the authors did not set them."),
               ("What this is not", "These are not the investors, they have not reviewed this, and this is not what they would say about a stock today. We use no photos or likenesses, only neutral monograms, and no quotations. Nothing here is investment advice, a recommendation or an offer."),
               ("Where the numbers come from", "Company figures come from the annual reports (Form 10-K, or 20-F / 40-F for some foreign companies) that the companies file with the US SEC, read through its free XBRL data (EDGAR 'companyfacts'). Prices are the last daily market close in this site's price files. Intrinsic value and the bearish scenario come from this site's own valuation model. Each number in the PDF report names its source and date."),
               ("Missing data", "If a number a method needs is missing, the method says WAIT · insufficient data. It never fills the gap with an estimate. When operating income is not tagged in a filing we use pre-tax income and say so."),
               ("How verdicts become a tally", "FOR, WAIT and AGAINST are counted across the 13 methods. 'Insufficient data' counts as WAIT and is also reported separately. The one-line consensus is chosen by fixed rules from the count and from which methods agree; no AI writes it."),
               ("Same rules every day", "A program (scripts/legends_table.py in this site's repository) runs the rules once a day on the day's selection and publishes the result. Nothing is edited by hand.")],
        "es": [("Qué es esto", "Cada método es una lista corta de reglas de sí/no con sus umbrales. Escribimos las reglas nosotros, como una lectura sencilla de lo que cada autor publicó (libros, cartas, artículos). Los umbrales (por ejemplo «ROE de 15 % o más») son parámetros nuestros elegidos para expresar la idea; no son citas y los autores no los fijaron."),
               ("Qué no es", "No son los inversores, no han revisado esto y no es lo que dirían hoy de una acción. No usamos fotos ni imágenes de nadie, solo monogramas neutros, y no hay citas textuales. Nada de esto es asesoramiento de inversión, recomendación u oferta."),
               ("De dónde salen las cifras", "Las cifras de las empresas salen de los informes anuales (formulario 10-K, o 20-F / 40-F en algunas extranjeras) que presentan a la SEC de EE. UU., leídos a través de sus datos XBRL gratuitos (EDGAR «companyfacts»). Los precios son el último cierre diario de los archivos de precios de esta web. El valor intrínseco y el escenario bajista salen del modelo de valoración propio de esta web. Cada cifra del informe en PDF indica su fuente y su fecha."),
               ("Datos que faltan", "Si falta una cifra que un método necesita, el método dice ESPERAR · datos insuficientes. Nunca rellena el hueco con una estimación. Cuando el resultado operativo no está etiquetado en un informe, usamos el beneficio antes de impuestos y lo decimos."),
               ("Cómo se cuenta el reparto", "Se cuentan A FAVOR, ESPERAR y EN CONTRA entre los 13 métodos. «Datos insuficientes» cuenta como ESPERAR y además se indica por separado. La frase de consenso se elige con reglas fijas a partir del reparto y de qué métodos coinciden; ninguna IA la escribe."),
               ("Mismas reglas cada día", "Un programa (scripts/legends_table.py en el repositorio de esta web) aplica las reglas una vez al día a la selección del día y publica el resultado. Nada se edita a mano.")]}[lg]
    gen = "".join(f"<div><b>{e(a)}</b>{e(b)}</div>" for a, b in general)
    toc = " · ".join(f'<a href="#{m["id"]}" style="color:var(--gold)">{e(m["name"][lg])}</a>' for m in L.METHODS)
    return (head(lg, title, desc, PATH[lg]["methods"], PATH["es"]["methods"], PATH["en"]["methods"]) + header(lg, "methods") + f"""<main class="lg">
<h1>{'How each method is scored' if en else 'Cómo se puntúa cada método'}</h1>
<p class="lede">{'Every rule and threshold behind the 13 verdicts, in plain words. If you can read it, you can check it.' if en else 'Cada regla y cada umbral detrás de los 13 veredictos, en palabras sencillas. Si puedes leerlo, puedes comprobarlo.'}</p>
<div class="disc"><strong>{e(DISC[lg])}</strong> {e(DISC_LONG[lg])}</div>
<div class="stepgrid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))">{gen}</div>
<p class="sub">{toc}</p>
<h2>{'The 13 rule sets' if en else 'Los 13 conjuntos de reglas'}</h2>
<div class="mgrid2">{''.join(cards)}</div>
<p class="sub" style="margin-top:20px"><a class="btn2 gold" href="{'/en/?cuenta=crear' if en else '/?cuenta=crear'}">{'Create a free account' if en else 'Crear cuenta gratis'}</a> <a class="btn2" href="{PATH[lg]['index']}">← {'Back to the Legends Table' if en else 'Volver a la Mesa de las Leyendas'}</a> <a href="{'/en/?planes=1' if en else '/?planes=1'}" style="color:var(--gold)">{'Join the Premium waitlist' if en else 'Apuntarme a la lista de espera de Premium'}</a></p>
</main>
""" + footer(lg))


# =============================================================================================== PDF
LOGO_AR = 460 / 482


def report_pdf(rec, lg, date, logo=None):
    en = lg == "en"
    t = rec["tally"]
    ft = ("Equity Intrinsic - The Legends Table - " if en else "Equity Intrinsic - La Mesa de las Leyendas - ") + f'{rec["t"]} - {rec["price_date"]} - equityintrinsic.com'
    doc = pdf.Doc(f'{rec["t"]} - ' + ("Legends Table report" if en else "Informe de la Mesa de las Leyendas"), ft, lg)
    gold, dark, grey = (0.83, 0.69, 0.22), (0.07, 0.09, 0.14), (0.4, 0.4, 0.45)
    # ---- portada
    band = 92
    doc.rect(0, pdf.H - band, pdf.W, band, (0.04, 0.04, 0.045))
    li = doc.jpeg(logo) if logo else None
    tx = pdf.MARGIN
    if li is not None:
        doc.image(li, pdf.MARGIN, pdf.H - band + 4, 84 * LOGO_AR, 84)
        tx = pdf.MARGIN + 84 * LOGO_AR + 14
    doc.text(tx, pdf.H - 42, "EQUITY INTRINSIC", 15, True, gold)
    doc.text(tx, pdf.H - 62, "The Legends Table" if en else "La Mesa de las Leyendas", 11.5, False, (0.85, 0.85, 0.9))
    doc.y = pdf.H - band - 14
    doc.para(f'{rec["name"]} ({rec["t"]})', 22, True, dark, gap=2)
    doc.para(("Data as of " if en else "Datos a fecha de ") + f"{rec['price_date']}. " + ("Price " if en else "Precio ") + L.fnum(rec["price"], "$", 2, lg) + (" (market close " if en else " (cierre ") + f'{rec["price_date"]}, [S2]). ' + ("Latest annual report: " if en else "Último informe anual: ") + f'{rec["fy"]} [S1].', 10, False, grey, gap=8)
    doc.rect(pdf.MARGIN, doc.y - 46, pdf.W - 2 * pdf.MARGIN, 46, (0.96, 0.96, 0.93), (0.83, 0.69, 0.22))
    doc.text(pdf.MARGIN + 10, doc.y - 18, tally_text(t, lg), 15, True, dark)
    doc.text(pdf.MARGIN + 10, doc.y - 37, rec["consensus"][lg], 11.5, False, dark)
    doc.y -= 58
    doc.para(DISC[lg], 10, True, (0.6, 0.1, 0.1), gap=2)
    doc.para(DISC_LONG[lg], 8.5, False, grey, gap=8)
    doc.heading("The 13 verdicts at a glance" if en else "Los 13 veredictos de un vistazo")
    for r in rec["results"]:
        reason_lines = pdf.wrap(r["reason"][lg], 8.5, pdf.W - 2 * pdf.MARGIN - 74)
        h = 14 + 11 * len(reason_lines)
        doc.need(h + 4)
        top = doc.y
        lab = VERB[lg][r["verdict"]] + ("*" if r["insufficient"] else "")
        doc.badge(pdf.MARGIN, top - 11, lab, RGB[r["verdict"]], 64)
        doc.text(pdf.MARGIN + 72, top - 10, r["name"][lg], 8.8, True, dark)
        for i, ln in enumerate(reason_lines):
            doc.text(pdf.MARGIN + 72, top - 21 - 11 * i, ln, 8.5, False, (0.15, 0.15, 0.2))
        doc.y = top - h - 2
        doc.hline(doc.y + 1, (0.9, 0.9, 0.9))
    doc.para(("* WAIT because a number the method needs is missing (insufficient data). The method never invents a number." if en else "* ESPERAR porque falta una cifra que el método necesita (datos insuficientes). El método nunca inventa una cifra."), 8, False, grey, italic=True, gap=4)
    # ---- reglas y cifras
    doc.new_page()
    doc.heading("Rules and numbers behind each verdict" if en else "Reglas y cifras detrás de cada veredicto")
    doc.para("Each line is one rule. [+] passed, [-] failed, [ ] could not be tested. Tags like [S1] point to the data sources on the last pages." if en else
             "Cada línea es una regla. [+] superada, [-] no superada, [ ] no se pudo evaluar. Las etiquetas como [S1] remiten a las fuentes de datos de las últimas páginas.", 8.5, False, grey, gap=6)
    for r in rec["results"]:
        doc.need(46)
        doc.space(3)
        top = doc.y
        doc.badge(pdf.MARGIN, top - 11, VERB[lg][r["verdict"]], RGB[r["verdict"]], 64)
        doc.text(pdf.MARGIN + 72, top - 10, r["name"][lg] + (" - " + ("insufficient data" if en else "datos insuficientes") if r["insufficient"] else ""), 10, True, dark)
        doc.y = top - 16
        doc.para(r["reason"][lg], 9, False, (0.15, 0.15, 0.2), indent=4, gap=1)
        for c in r["checks"]:
            mark = "[+]" if c["ok"] is True else ("[-]" if c["ok"] is False else "[ ]")
            tags = refs_to_sources(rec, c["refs"])
            doc.para(f'{mark} {c[lg]}' + (f' [{", ".join(tags)}]' if tags else ""), 8.2, False, (0.25, 0.25, 0.3), indent=10, gap=0.5, lead=10.2)
        doc.space(5)
    # ---- datos y fuentes
    doc.new_page()
    doc.heading("Every number and its source" if en else "Cada cifra y su fuente")
    doc.para("These are the numbers computed from the filings and prices. Money amounts are in US dollars; 'USD millions' means millions of dollars." if en else
             "Estas son las cifras calculadas a partir de los informes y los precios. Los importes son en dólares de EE. UU.; «M$» significa millones de dólares.", 8.5, False, grey, gap=6)
    x0 = pdf.MARGIN
    doc.need(14)
    doc.text(x0, doc.y - 10, "Number" if en else "Cifra", 8.5, True, dark)
    doc.text(x0 + 290, doc.y - 10, "Value" if en else "Valor", 8.5, True, dark)
    doc.text(x0 + 372, doc.y - 10, "Period / date" if en else "Periodo / fecha", 8.5, True, dark)
    doc.text(x0 + 484, doc.y - 10, "Source" if en else "Fuente", 8.5, True, dark)
    doc.y -= 14
    doc.hline(doc.y + 2, gold)
    for f in rec["facts"]:
        lines = pdf.wrap(f[lg] + (f' ({f["note"]})' if f.get("note") else ""), 8, 280)
        per = pdf.wrap(f["period"], 8, 108)
        h = max(len(lines), len(per)) * 10 + 3
        doc.need(h)
        top = doc.y
        for i, ln in enumerate(lines):
            doc.text(x0, top - 9 - 10 * i, ln, 8, False, (0.15, 0.15, 0.2))
        doc.text(x0 + 290, top - 9, fact_text(f, lg), 8, True, dark)
        for i, ln in enumerate(per):
            doc.text(x0 + 372, top - 9 - 10 * i, ln, 8, False, (0.3, 0.3, 0.35))
        doc.text(x0 + 484, top - 9, f["src"].replace("+", ", "), 8, False, (0.3, 0.3, 0.35))
        doc.y = top - h
        doc.hline(doc.y + 1, (0.92, 0.92, 0.92))
    doc.space(10)
    doc.heading("Sources" if en else "Fuentes", 13)
    for code in ("S1", "S2", "S3", "S4"):
        s = rec["sources"].get(code)
        if not s:
            continue
        doc.para(f'[{code}] {s.get(lg) or s["en"]}', 8.5, False, (0.15, 0.15, 0.2), gap=1)
        for u in (s.get("url"), s.get("url2")):
            if u:
                doc.para(u, 8, False, (0.1, 0.25, 0.6), indent=14, gap=1)
        doc.space(3)
    # ---- método y aviso
    doc.heading("How to read this report" if en else "Cómo leer este informe", 13)
    for p in (["FOR means the rules of that method are met by the numbers. WAIT means they are partly met, or a needed number is missing. AGAINST means they are clearly not met. The verdicts are not predictions and not recommendations.",
               "Each method is a plain reading of published work, with our own thresholds. The full list of rules is at " + SITIO + PATH["en"]["methods"],
               "Data come from the latest annual report on file; they can be months old. Prices are market closes, not live. Estimates of value depend on assumptions and can be wrong."] if en else
              ["A FAVOR significa que las cifras cumplen las reglas de ese método. ESPERAR significa que se cumplen en parte o que falta una cifra necesaria. EN CONTRA significa que claramente no se cumplen. Los veredictos no son predicciones ni recomendaciones.",
               "Cada método es una lectura sencilla de una obra publicada, con umbrales propios. La lista completa de reglas está en " + SITIO + PATH["es"]["methods"],
               "Los datos salen del último informe anual presentado; pueden tener meses. Los precios son cierres de mercado, no en directo. Las estimaciones de valor dependen de supuestos y pueden equivocarse."]):
        doc.para(p, 8.8, False, (0.15, 0.15, 0.2), gap=3)
    doc.para(DISC[lg] + " " + DISC_LONG[lg], 8.8, True, (0.6, 0.1, 0.1), gap=3)
    doc.para("Community16 LLC, New Mexico, USA. equityintrinsic.com", 8, False, grey)
    return doc.build()
