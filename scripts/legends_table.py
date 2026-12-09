#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Motor de La Mesa de las Leyendas / The Legends Table (Equity Intrinsic). Solo biblioteca estándar (Pillow es opcional).

Cada día:
  1) Reúne los datos reales que la web ya guarda: cuentas anuales de la SEC (data/fundamentals), precios de cierre
     (data/market-data.json, data/history), valoración propia (data/valuations.json). Si una acción de la lista de
     seguimiento no tiene cuentas guardadas, intenta leerlas en EDGAR (companyfacts) con un User-Agent propio.
  2) Aplica los 13 métodos (scripts/legends_rules.py): reglas deterministas, nada de IA decide un veredicto.
  3) Elige la selección gratuita del día (rotación) y escribe: data/legends/latest.json, páginas ES/EN, informes PDF,
     mapa del sitio y la publicación social del día (data/social/legends-AAAA-MM-DD.json + imagen).

No cobra nada, no toca Stripe, no usa ni imprime claves. SEC_USER_AGENT es solo un texto de contacto para la SEC.
Uso:  python scripts/legends_table.py [--date AAAA-MM-DD]
Entorno opcional: C16_DATOS (carpeta de datos), LEGENDS_OUT (carpeta de salida de páginas, por defecto la raíz del repositorio).
"""
import json
import os
import re
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c16lib as c          # noqa: E402
import legends_pages as P   # noqa: E402
import legends_rules as L   # noqa: E402

OUT = os.environ.get("LEGENDS_OUT") or c.RAIZ
SITIO = c.SITIO
N_FREE = 20
N_CORE = 10
CORE = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "NFLX", "KO", "PG",
        "JNJ", "PEP", "MA", "XOM", "WMT", "COST", "HD", "LLY", "MCD", "DIS"]
MAX_LIVE = 5
MIN_DATA = 7           # una acción con 7 o más métodos sin datos no entra en la selección


def jload(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def read_watchlist():
    out = []
    try:
        with open(os.path.join(c.RAIZ, "tickers.txt"), encoding="utf-8") as f:
            for line in f:
                p = line.split("#")[0].split()
                if not p:
                    continue
                tipo = next((x.upper() for x in p[1:] if x.upper() in ("ETFS", "COMMODITIES", "BONOS", "ACCIONES")), "ACCIONES")
                if tipo == "ACCIONES":
                    out.append(p[0].upper())
    except OSError:
        pass
    return out


def recent_signals(n=10):
    sig = c.cargar("signals.json", [])
    out = []
    if isinstance(sig, list):
        for s in reversed(sig):
            t = str(s.get("ticker", "")).upper()
            if t and t not in out:
                out.append(t)
            if len(out) >= n:
                break
    return out


def live_fund(t):
    """Plan B: lee las cuentas de EDGAR (companyfacts) con el motor principal. Devuelve {'st': ...} o None."""
    try:
        import engine
        ua = os.environ.get("SEC_USER_AGENT") or "EquityIntrinsic contacto@equityintrinsic.com"
        tick = json.loads(engine.get("https://www.sec.gov/files/company_tickers.json", {"User-Agent": ua}))
        cik = next((v["cik_str"] for v in tick.values() if v["ticker"].upper() == t.replace(".", "-")), None)
        if not cik:
            return None
        facts = json.loads(engine.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json", {"User-Agent": ua}, 60))["facts"]
        st = engine.statements(engine.normalize_facts(facts), cik)
        return {"st": st} if st else None
    except Exception as ex:  # noqa: BLE001
        print(f"  {t}: lectura en EDGAR no disponible ({type(ex).__name__})")
        return None


def build_sources(t, c_, d, rec_facts, val_date):
    st = c_["st"]
    src = st.get("src") or {}
    u1, u2 = L.sec_urls(st)
    fy_end = c_["e"][-1]
    if src.get("acc"):
        en1 = (f"SEC EDGAR, annual report (Form {src['form']}) filed {src['filed']}, fiscal year ended {src['end']}, accession {src['acc']}. "
               "Earlier years come from the same company's previous annual reports (XBRL data).")
        es1 = (f"SEC EDGAR, informe anual (formulario {src['form']}) presentado el {src['filed']}, ejercicio cerrado el {src['end']}, número de registro {src['acc']}. "
               "Los años anteriores salen de los informes anuales previos de la misma empresa (datos XBRL).")
    else:
        en1 = f"SEC EDGAR, annual reports (XBRL data), latest fiscal year ended {fy_end}."
        es1 = f"SEC EDGAR, informes anuales (datos XBRL), último ejercicio cerrado el {fy_end}."
    pdate = c_["mkt"].get("d", "")
    spy_date = d.get("spy_date") or pdate
    s = {"S1": {"en": en1, "es": es1, "url": u1, "url2": u2, "date": src.get("filed") or fy_end},
         "S2": {"en": f"Daily market close of {pdate}, from this site's price file (data/market-data.json). Not a live price.",
                "es": f"Cierre diario de mercado del {pdate}, del archivo de precios de esta web (data/market-data.json). No es un precio en directo.",
                "url": SITIO + "/data/market-data.json", "date": pdate},
         "S3": {"en": f"Price history of the stock and of SPY (S&P 500 ETF) in this site's data/history files, up to {spy_date}. Price only, dividends not included.",
                "es": f"Histórico de precios de la acción y de SPY (ETF del S&P 500) en los archivos data/history de esta web, hasta el {spy_date}. Solo precio, sin dividendos.",
                "url": f"{SITIO}/data/history/{t}.json", "date": spy_date},
         "S4": {"en": f"Equity Intrinsic valuation model (data/valuations.json), updated {val_date}.",
                "es": f"Modelo de valoración de Equity Intrinsic (data/valuations.json), actualizado el {val_date}.",
                "url": SITIO + "/data/valuations.json", "date": val_date}}
    used = {p for f in rec_facts for p in f["src"].split("+")}
    return {k: v for k, v in s.items() if k in used}


def compute(t, fund, V, M, spy, val_date):
    """Devuelve el registro completo de una acción o (None, motivo)."""
    hist = jload(os.path.join(c.DATOS, "history", t + ".json"), [])
    ctx, why = L.build_ctx(t, fund, V["items"].get(t), M.get(t), hist, spy)
    if not ctx:
        return None, why
    ctx["val_date"] = val_date
    F = L.Facts(None)
    d = L.derive(ctx, F)
    results = L.evaluate(ctx, d)
    facts = F.out()
    rec = {"t": t, "name": ctx["name"], "price": ctx["mkt"]["c"], "price_date": ctx["mkt"].get("d", ""),
           "fy": "FY" + ctx["y"][-1], "fy_end": ctx["e"][-1], "tally": L.tally(results), "consensus": L.consensus(results),
           "results": results, "facts": facts}
    rec["sources"] = build_sources(t, ctx, d, facts, val_date)
    return rec, None


def pick(day, elig_core, elig_rest):
    sel = []
    if elig_core:
        k = min(N_CORE, len(elig_core))
        start = (day * k) % len(elig_core)
        sel += [elig_core[(start + i) % len(elig_core)] for i in range(k)]
    if elig_rest:
        k2 = min(N_FREE - len(sel), len(elig_rest))
        start = (day * k2) % len(elig_rest) if k2 else 0
        sel += [elig_rest[(start + i) % len(elig_rest)] for i in range(k2)]
    if len(sel) < N_FREE:          # si faltan, se completa con el resto de la lista principal
        for t in elig_core:
            if t not in sel and len(sel) < N_FREE:
                sel.append(t)
    return sel


def write_file(rel, data, mode="w"):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if mode == "wb":
        with open(path, "wb") as f:
            f.write(data)
    else:
        with open(path, "w", encoding="utf-8") as f:
            f.write(data)
    return path


def update_sitemap(today):
    sm = os.path.join(OUT, "sitemap.xml")
    try:
        with open(sm, encoding="utf-8") as f:
            tx = f.read()
    except OSError:
        return False
    tx = re.sub(r"<url><loc>[^<]*/(?:mesa-de-las-leyendas|legends-table)/[^<]*</loc>.*?</url>\n?", "", tx)
    urls = [(P.PATH["es"]["index"], "0.8"), (P.PATH["en"]["index"], "0.8"), (P.PATH["es"]["methods"], "0.6"), (P.PATH["en"]["methods"], "0.6")]
    new = "".join(f"<url><loc>{SITIO}{u}</loc><lastmod>{today}</lastmod><priority>{p}</priority></url>\n" for u, p in urls)
    tx = tx.replace("</urlset>", new + "</urlset>")
    with open(sm, "w", encoding="utf-8") as f:
        f.write(tx)
    return True


def social_post(today, f, total):
    """Publicación social del día («Veredicto de las Leyendas») para publicar_redes.py. Con imagen si hay Pillow."""
    t = f["tally"]
    es = (f"Mesa de las Leyendas · {f['name']} ({f['t']}): {t['FOR']} a favor · {t['WAIT']} en espera · {t['AGAINST']} en contra. "
          f"{f['consensus']['es']}. Trece métodos publicados de grandes inversores aplicados a cifras reales de la SEC. "
          f"No son los inversores: es nuestra lectura de sus métodos. No es asesoramiento financiero. equityintrinsic.com/mesa-de-las-leyendas/")
    en = (f"Legends Table · {f['name']} ({f['t']}): {t['FOR']} for · {t['WAIT']} wait · {t['AGAINST']} against. "
          f"{f['consensus']['en']}. Thirteen published investing methods applied to real SEC numbers. "
          f"These are not the investors; it's our reading of their published methods. Not financial advice. equityintrinsic.com/en/legends-table/")
    pack = {"fecha": today, "ticker": f["t"], "es": es, "en": en,
            "hashtags_es": ["#bolsa", "#inversion", "#valorintrinseco", "#acciones"], "hashtags_en": ["#investing", "#stocks", "#valueinvesting"],
            "enlace_es": SITIO + P.PATH["es"]["index"] + "#" + f["t"], "enlace_en": SITIO + P.PATH["en"]["index"] + "#" + f["t"]}
    img_rel = f"images/social/legends-{today}.png"
    if make_image(os.path.join(OUT, img_rel), f, today):
        pack["imagen"] = img_rel
        write_file(f"data/social/legends-{today}.json", json.dumps(pack, ensure_ascii=False, indent=1))
        return True
    return False       # sin imagen no se prepara publicación (publicar_redes la rechazaría)


def make_image(path, f, today):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:  # noqa: BLE001
        print("Pillow no está instalado: sin imagen social.")
        return False
    try:
        W = 1080
        img = Image.new("RGB", (W, W), (11, 15, 20))
        dr = ImageDraw.Draw(img)

        def font(sz, bold=False):
            for p in (("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),):
                try:
                    return ImageFont.truetype(p, sz)
                except Exception:  # noqa: BLE001
                    pass
            return ImageFont.load_default()
        dr.rectangle([0, 0, W, 14], fill=(212, 167, 44))
        try:
            lg = Image.open(os.path.join(OUT, "logo-completo.png")).convert("RGBA")
            lg.thumbnail((620, 200))
            img.paste(lg, (60, 60), lg)
        except Exception:  # noqa: BLE001
            dr.text((60, 80), "Equity Intrinsic", fill=(212, 167, 44), font=font(56, True))
        dr.text((60, 300), "La Mesa de las Leyendas · The Legends Table", fill=(160, 170, 180), font=font(34))
        dr.text((60, 360), f["t"], fill=(255, 255, 255), font=font(150, True))
        dr.text((60, 540), f["name"][:36], fill=(220, 225, 230), font=font(42))
        col = {"FOR": (8, 153, 129), "WAIT": (197, 139, 0), "AGAINST": (242, 54, 69)}
        x, y, r = 60, 620, 36
        for i, res in enumerate(f["results"]):
            cx = x + (i % 7) * 146 + r
            cy = y + (i // 7) * 96 + r
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(30, 34, 45), outline=col[res["verdict"]], width=6)
            tw = dr.textlength(res["ini"], font=font(26, True))
            dr.text((cx - tw / 2, cy - 15), res["ini"], fill=(255, 255, 255), font=font(26, True))
        t = f["tally"]
        dr.text((60, 840), f"{t['FOR']} for · {t['WAIT']} wait · {t['AGAINST']} against", fill=(255, 255, 255), font=font(46, True))
        dr.text((60, 906), f["consensus"]["en"][:48], fill=(212, 167, 44), font=font(34))
        dr.text((60, 1000), "Our reading of published methods, not the investors. Not financial advice.", fill=(140, 150, 160), font=font(26))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save(path)
        return True
    except Exception as ex:  # noqa: BLE001
        print("No se pudo crear la imagen social:", type(ex).__name__, ex)
        return False


def main(argv=None):
    argv = argv or sys.argv[1:]
    today = c.hoy()
    if "--date" in argv:
        today = argv[argv.index("--date") + 1]
    import datetime
    day = datetime.date.fromisoformat(today).toordinal()
    V = c.cargar("valuations.json", {})
    M = c.cargar("market-data.json", {})
    if not V.get("items") or not M:
        print("Faltan valuations.json o market-data.json: no se cambia nada.")
        return 1
    spy = jload(os.path.join(c.DATOS, "history", "SPY.json"), [])
    val_date = V.get("updated", "")
    watch = read_watchlist()
    pool_core = list(CORE)
    pool_rest = [t for t in watch + recent_signals() if t not in CORE]
    pool_rest = list(dict.fromkeys(pool_rest))
    recs, skipped, live_used = {}, {}, 0
    for t in pool_core + pool_rest:
        fund = jload(os.path.join(c.DATOS, "fundamentals", t + ".json"), None)
        if (not fund or not fund.get("st")) and t in watch and live_used < MAX_LIVE:
            live_used += 1
            fund = live_fund(t)
        try:
            rec, why = compute(t, fund, V, M, spy, val_date)
        except Exception as ex:  # noqa: BLE001
            rec, why = None, f"error {type(ex).__name__}: {ex}"
            traceback.print_exc()
        if rec is None:
            skipped[t] = why
        elif rec["tally"]["insufficient"] >= MIN_DATA:
            skipped[t] = f"{rec['tally']['insufficient']} methods without enough data"
        else:
            recs[t] = rec
    elig_core = [t for t in pool_core if t in recs]
    elig_rest = [t for t in pool_rest if t in recs]
    if not recs:
        print("Ninguna acción tiene datos suficientes: no se cambia nada.")
        return 1
    sel = pick(day, elig_core, elig_rest)
    sel_recs = [recs[t] for t in sel]
    feat = P.feat_choice(sel_recs)
    print(f"Universo {len(pool_core) + len(pool_rest)}, con datos {len(recs)}, selección {len(sel)}: {', '.join(sel)}")
    print("Omitidas:", "; ".join(f"{k}: {v}" for k, v in skipped.items()) or "ninguna")
    print(f"Mesa del día: {feat['t']} ({P.tally_text(feat['tally'], 'en')})")

    data = {"version": 1, "date": today, "updated": today, "generated": c.ahora().isoformat(timespec="seconds"),
            "disclaimer": P.DISC, "featured": feat["t"], "selection": sel, "universe": len(pool_core) + len(pool_rest),
            "with_data": len(recs), "skipped": skipped,
            "methods": [{"id": m["id"], "name": m["name"], "monogram": m["ini"]} for m in L.METHODS],
            "stocks": {}}
    for r in sel_recs:
        data["stocks"][r["t"]] = {
            "name": r["name"], "price": r["price"], "price_date": r["price_date"], "fiscal_year": r["fy"], "fiscal_year_end": r["fy_end"],
            "tally": r["tally"], "consensus": r["consensus"],
            "verdicts": [{"id": x["id"], "verdict": x["verdict"], "insufficient": x["insufficient"], "reason": x["reason"]} for x in r["results"]],
            "sources": {k: {kk: vv for kk, vv in v.items() if kk in ("url", "url2", "date")} for k, v in r["sources"].items()}}
    c.guardar("legends/latest.json", data)

    # registro diario de la mesa destacada (para medir más adelante)
    log = c.cargar("legends/log.json", {"entries": []})
    ent = [e for e in log.get("entries", []) if e.get("date") != today]
    ent.append({"date": today, "ticker": feat["t"], "for": feat["tally"]["FOR"], "wait": feat["tally"]["WAIT"],
                "against": feat["tally"]["AGAINST"], "price": feat["price"], "price_date": feat["price_date"]})
    c.guardar("legends/log.json", {"entries": ent[-400:]})

    # páginas
    try:
        with open(os.path.join(OUT, "images/legends-logo.jpg"), "rb") as fh:
            logo = fh.read()
    except OSError:
        logo = None
    for lg in ("es", "en"):
        write_file(P.PATH[lg]["index"].strip("/") + "/index.html", P.index_page(lg, data, sel_recs))
        write_file(P.PATH[lg]["methods"].strip("/"), P.methods_page(lg, data))
        d_out = os.path.join(OUT, os.path.dirname(P.PATH[lg]["pdf"].format(t="x")).strip("/"))
        keep = set()
        for r in sel_recs:
            rel = P.PATH[lg]["pdf"].format(t=r["t"]).strip("/")
            write_file(rel, P.report_pdf(r, lg, today, logo), "wb")
            keep.add(os.path.basename(rel))
        if os.path.isdir(d_out):                        # informes de días anteriores que ya no están en la selección
            for fn in os.listdir(d_out):
                if fn.endswith(".pdf") and fn not in keep:
                    os.remove(os.path.join(d_out, fn))
    update_sitemap(today)
    ok = social_post(today, feat, len(sel))
    print("Publicación social:", "preparada" if ok else "no preparada (sin Pillow o sin logo)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
