# -*- coding: utf-8 -*-
"""Motor de mejora diaria: cada día deja la web un poco mejor y avisa a los buscadores.
1) pone al día el mapa del sitio, 2) avisa a Bing/Yandex (IndexNow), 3) prepara la publicación del día para redes
(texto en español e inglés + imagen con el logo), 4) escribe data/mejora.json para 'Mi espacio'."""
import json, os, re, urllib.request
from datetime import date
from pathlib import Path

HOY = str(date.today())
SITIO = "https://equityintrinsic.com"
res = {"fecha": HOY, "hechos": [], "ideas": []}

# 1) mapa del sitio con la fecha de hoy
sm = Path("sitemap.xml")
if sm.exists():
    t = sm.read_text(encoding="utf-8")
    n = re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{HOY}</lastmod>", t)
    if "<lastmod>" not in t:
        n = t.replace("</loc>", f"</loc><lastmod>{HOY}</lastmod>")
    if n != t:
        sm.write_text(n, encoding="utf-8"); res["hechos"].append("Mapa del sitio puesto al día")

# 2) IndexNow: avisa a Bing de las páginas (gratis, sin cuenta)
clave = None
for f in Path(".").glob("*.txt"):
    if re.fullmatch(r"[0-9a-f]{32}", f.stem) and f.read_text().strip() == f.stem:
        clave = f.stem
if clave and sm.exists():
    urls = re.findall(r"<loc>([^<]+)</loc>", sm.read_text(encoding="utf-8"))
    body = json.dumps({"host": "equityintrinsic.com", "key": clave, "keyLocation": f"{SITIO}/{clave}.txt", "urlList": urls}).encode()
    try:
        r = urllib.request.urlopen(urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"}), timeout=25)
        res["hechos"].append(f"Bing avisado de {len(urls)} páginas (respuesta {r.status})")
    except Exception as e:
        res["hechos"].append(f"Aviso a Bing no completado ({getattr(e, 'code', 'sin conexión')})")

# 3) publicación del día
def calc(v, p):
    ms = [v.get(k) for k in ("dcf", "graham", "multiples", "pb", "gnum", "ps")]
    ms = [x for x in ms if isinstance(x, (int, float)) and x > 0]
    if not ms or not p:
        return None
    iv = sum(ms) / len(ms)
    return iv, (iv - p) / iv * 100, v.get("fiab")
try:
    V = json.loads(Path("data/valuations.json").read_text(encoding="utf-8"))["items"]
    M = json.loads(Path("data/market-data.json").read_text(encoding="utf-8"))
    cand = []
    for t, v in V.items():
        if v.get("type", "ACCIONES") != "ACCIONES" or v.get("health") != "Sólida" or v.get("fiab") not in ("alta", "media"):
            continue
        c = calc(v, M.get(t, {}).get("c"))
        if c and c[1] >= 25:
            cand.append((c[1], t, v, M[t]["c"], c[0]))
    cand.sort(reverse=True)
    if cand:
        dia = int(HOY.replace("-", "")) % min(len(cand), 10)
        mg, t, v, p, iv = cand[dia]
        nombre = v.get("name", t)
        es = (f"{nombre} ({t}) cotiza a {p:.2f} $ y nuestro motor estima un valor de {iv:.2f} $ (el precio está un {mg:.0f} % por debajo). "
              f"Salud financiera sólida. Mira el análisis completo y cómo lo calculamos en equityintrinsic.com. No es asesoramiento financiero.")
        en = (f"{nombre} ({t}) trades at ${p:.2f} and our engine estimates a value of ${iv:.2f} (the price is {mg:.0f}% below it). "
              f"Solid financial health. See the full analysis at equityintrinsic.com/en/. Not financial advice.")
        carpeta = Path("data/social"); carpeta.mkdir(parents=True, exist_ok=True)
        pack = {"fecha": HOY, "ticker": t, "es": es, "en": en,
                "hashtags_es": ["#bolsa", "#inversion", "#valorintrinseco", "#acciones"], "hashtags_en": ["#investing", "#stocks", "#valueinvesting"],
                "enlace_es": SITIO + "/", "enlace_en": SITIO + "/en/", "imagen": f"images/social/{HOY}.png"}
        (carpeta / f"{HOY}.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
        (carpeta / "ultima.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
        res["hechos"].append(f"Publicación del día preparada: {t}")
        try:
            from PIL import Image, ImageDraw, ImageFont
            img = Image.new("RGB", (1080, 1080), (11, 15, 20)); d = ImageDraw.Draw(img)
            def fuente(sz, neg=False):
                for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if neg else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
                    try: return ImageFont.truetype(f, sz)
                    except Exception: pass
                return ImageFont.load_default()
            d.rectangle([0, 0, 1080, 14], fill=(212, 167, 44))
            try:
                lg = Image.open("logo-completo.png").convert("RGBA"); lg.thumbnail((620, 200)); img.paste(lg, (60, 60), lg)
            except Exception:
                d.text((60, 80), "Equity Intrinsic", fill=(212, 167, 44), font=fuente(56, True))
            d.text((60, 330), "Oportunidad del día", fill=(160, 170, 180), font=fuente(38))
            d.text((60, 400), t, fill=(255, 255, 255), font=fuente(150, True))
            d.text((60, 590), nombre[:34], fill=(220, 225, 230), font=fuente(44))
            d.text((60, 700), f"Precio {p:.2f} $", fill=(220, 225, 230), font=fuente(52))
            d.text((60, 780), f"Valor estimado {iv:.2f} $", fill=(212, 167, 44), font=fuente(52, True))
            d.text((60, 860), f"{mg:.0f} % por debajo del valor", fill=(90, 200, 120), font=fuente(48, True))
            d.text((60, 990), "equityintrinsic.com · No es asesoramiento financiero", fill=(140, 150, 160), font=fuente(30))
            Path("images/social").mkdir(parents=True, exist_ok=True)
            img.save(f"images/social/{HOY}.png")
            res["hechos"].append("Imagen con el logo creada")
        except Exception as e:
            res["ideas"].append("La imagen del día no se pudo crear (falta la librería de imágenes en el servidor).")
except Exception as e:
    res["ideas"].append(f"No se pudo preparar la publicación del día: {e}")

# 4) ideas de mejora a partir de los datos
try:
    m = json.loads(Path("data/mantenimiento.json").read_text(encoding="utf-8"))
    if m.get("sin_analisis"):
        res["ideas"].append("Hay empresas de la lista sin análisis: " + ", ".join(m["sin_analisis"]))
except Exception:
    pass
if not any(Path(".").glob("[0-9a-f]" * 32 + ".txt")):
    res["ideas"].append("Falta el archivo de clave de IndexNow para avisar a Bing.")

Path("data/mejora.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
