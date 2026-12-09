#!/usr/bin/env python3
"""Pruebas sin conexión de La Mesa de las Leyendas (datos inventados SOLO para probar el código; nunca se publican).
Ejecutar:  python tests/test_legends.py
"""
import html.parser
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp()
DATOS, OUT = os.path.join(TMP, "data"), os.path.join(TMP, "out")
os.environ["C16_DATOS"] = DATOS
os.environ["LEGENDS_OUT"] = OUT
os.environ["SECO"] = "1"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import legends_rules as L  # noqa: E402
import legends_pages as P  # noqa: E402
import legends_pdf as pdf  # noqa: E402
import legends_table as T  # noqa: E402


def fixture_fund(growth=1.12, margin=0.30, equity=60.0, ltd=10.0, loss_year=None, eps_missing=False):
    """Diez años de una empresa de mentira."""
    n = 10
    y = [str(2017 + i) for i in range(n)]
    e = [f"{yy}-12-31" for yy in y]
    rev = [100.0 * growth ** i for i in range(n)]
    opi = [r * margin for r in rev]
    ni = [o * 0.8 for o in opi]
    if loss_year is not None:
        ni[loss_year] = -5.0
    shs = [1.0] * n
    eps = [None if eps_missing else round(x_ / s, 2) for x_, s in zip(ni, shs)]
    ta = [r * 1.2 for r in rev]
    st = {"y": y, "e": e, "cik": 1, "src": {"acc": "0000000001-26-000001", "form": "10-K", "filed": "2027-02-01", "end": e[-1]},
          "is": {"Ingresos": rev, "Coste de ventas": [r * 0.4 for r in rev], "Beneficio bruto": [r * 0.6 for r in rev], "Resultado operativo": opi,
                 "Beneficio antes de impuestos": opi, "Impuestos": [o * 0.2 for o in opi], "Beneficio neto": ni, "Beneficio por acción": eps, "Acciones (millones)": shs},
          "bs": {"Caja": [30.0] * n, "Activo corriente": [r * 0.6 for r in rev], "Activos totales": ta, "Pasivo corriente": [r * 0.2 for r in rev],
                 "Deuda a largo plazo": [ltd] * n, "Deuda a corto plazo": [1.0] * n, "Patrimonio neto": [equity * growth ** i for i in range(n)], "Inmovilizado material": [20.0] * n},
          "cf": {"Flujo de caja operativo": [o * 0.9 for o in opi], "Inversión en activos (capex)": [3.0] * n, "Flujo de caja libre": [o * 0.9 - 3 for o in opi], "Dividendos pagados": [5.0] * n}}
    return {"st": st}


def fixture_hist(last_price, years=10, drift=1.10):
    out = []
    for i in range(years * 52 + 1):
        d = __import__("datetime").date(2026, 12, 7) - __import__("datetime").timedelta(days=7 * (years * 52 - i))
        out.append([d.isoformat(), round(last_price / drift ** ((years * 52 - i) / 52.0), 2)])
    return out


VAL = {"name": "Test Co", "sic": 3571, "dcf": 400.0, "graham": 380.0, "multiples": 420.0, "esc": [300.0, 400.0, 500.0], "fiab": "alta", "health": "Sólida"}


def run_methods(fund, price=200.0, val=None):
    ctx, why = L.build_ctx("TST", fund, val or VAL, {"c": price, "d": "2026-12-07"}, fixture_hist(price), fixture_hist(500.0, drift=1.09))
    assert ctx, why
    ctx["val_date"] = "2026-12-08"
    F = L.Facts(None)
    d = L.derive(ctx, F)
    return ctx, d, L.evaluate(ctx, d), F


class Reglas(unittest.TestCase):
    def test_trece_metodos_y_veredictos_validos(self):
        _, _, res, _ = run_methods(fixture_fund())
        self.assertEqual(len(res), 13)
        self.assertEqual(len(L.METHODS), 13)
        for r in res:
            self.assertIn(r["verdict"], (L.FOR, L.WAIT, L.AGAINST))
            self.assertTrue(r["reason"]["en"] and r["reason"]["es"])
            self.assertNotIn("{", r["reason"]["en"] + r["reason"]["es"])      # ninguna plantilla sin rellenar
            for ck in r["checks"]:
                self.assertNotIn("{", ck["en"] + ck["es"])

    def test_empresa_buena_barata_tiene_apoyos(self):
        _, _, res, _ = run_methods(fixture_fund(), price=120.0)
        v = {r["id"]: r["verdict"] for r in res}
        self.assertEqual(v["buffett"], L.FOR)          # historial fuerte y precio por debajo del valor
        self.assertEqual(v["munger"], L.FOR)
        self.assertEqual(v["dorsey"], L.FOR)
        self.assertEqual(v["klarman"], L.FOR)          # 120 frente a un valor conservador de 300: margen del 60 %
        self.assertEqual(v["bogle"], L.WAIT)           # Bogle dice ESPERAR salvo que sea excepcional

    def test_precio_alto_no_es_a_favor_en_los_de_precio(self):
        _, _, res, _ = run_methods(fixture_fund(), price=900.0)
        v = {r["id"]: r["verdict"] for r in res}
        self.assertEqual(v["buffett"], L.WAIT)
        self.assertEqual(v["klarman"], L.AGAINST)
        self.assertEqual(v["graham"], L.AGAINST)

    def test_ano_con_perdidas_hunde_a_buffett(self):
        _, _, res, _ = run_methods(fixture_fund(loss_year=6), price=120.0)
        v = {r["id"]: r["verdict"] for r in res}
        self.assertEqual(v["buffett"], L.AGAINST)

    def test_datos_que_faltan_dan_esperar_sin_inventar(self):
        _, d, res, _ = run_methods(fixture_fund(eps_missing=True))
        v = {r["id"]: r for r in res}
        for k in ("lynch", "templeton", "dreman"):
            self.assertEqual(v[k]["verdict"], L.WAIT, k)
            self.assertTrue(v[k]["insufficient"], k)
            self.assertIn("insufficient data", v[k]["reason"]["en"])
            self.assertIn("datos insuficientes", v[k]["reason"]["es"])
        self.assertIsNone(d["pe"])

    def test_sin_valoracion_de_la_web_buffett_y_klarman_esperan(self):
        _, _, res, _ = run_methods(fixture_fund(), val={"name": "Test Co", "sic": 3571})
        v = {r["id"]: r for r in res}
        self.assertTrue(v["klarman"]["insufficient"])
        self.assertTrue(v["buffett"]["insufficient"])

    def test_financieras_quedan_fuera_de_greenblatt(self):
        _, _, res, _ = run_methods(fixture_fund(), val=dict(VAL, sic=6021))
        g = {r["id"]: r for r in res}["greenblatt"]
        self.assertTrue(g["insufficient"])

    def test_piotroski_cuenta_nueve_pruebas(self):
        _, d, res, _ = run_methods(fixture_fund())
        p = {r["id"]: r for r in res}["piotroski"]
        self.assertEqual(len(p["checks"]), 9)

    def test_graham_numero(self):
        ctx, d, _, _ = run_methods(fixture_fund())
        eps, bv = d["eps"], d["bvps"]
        self.assertAlmostEqual(d["gnum"], (22.5 * eps * bv) ** 0.5, places=6)

    def test_cada_cifra_tiene_fuente_y_fecha(self):
        _, _, _, F = run_methods(fixture_fund())
        for f in F.out():
            self.assertTrue(f["src"], f["key"])
            self.assertTrue(f["period"], f["key"])
            self.assertIsNotNone(f["v"], f["key"])

    def test_formato_es_en(self):
        self.assertEqual(L.fnum(1234.5, "", 1, "en"), "1,234.5")
        self.assertEqual(L.fnum(1234.5, "", 1, "es"), "1.234,5")
        self.assertEqual(L.fnum(0.123, "%", 0, "es"), "12 %")
        self.assertEqual(L.fnum(None, "%", 0, "en"), "n/a")

    def test_consenso_y_reparto(self):
        _, _, res, _ = run_methods(fixture_fund(), price=120.0)
        t = L.tally(res)
        self.assertEqual(t["FOR"] + t["WAIT"] + t["AGAINST"], 13)
        c = L.consensus(res)
        self.assertTrue(c["en"] and c["es"])


class SalidaCompleta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shutil.rmtree(TMP, ignore_errors=True)
        for sub in ("fundamentals", "history"):
            os.makedirs(os.path.join(DATOS, sub))
        os.makedirs(OUT)
        tickers = ["AAA", "BBB", "CCC", "DDD"]
        items, mkt = {}, {}
        for i, t in enumerate(tickers):
            items[t] = dict(VAL, name=f"Fake {t} Inc.")
            mkt[t] = {"c": 150.0 + 40 * i, "d": "2026-12-07", "type": "ACCIONES"}
            with open(os.path.join(DATOS, "fundamentals", t + ".json"), "w") as f:
                json.dump(fixture_fund(growth=1.05 + 0.03 * i), f)
            with open(os.path.join(DATOS, "history", t + ".json"), "w") as f:
                json.dump(fixture_hist(mkt[t]["c"]), f)
        with open(os.path.join(DATOS, "valuations.json"), "w") as f:
            json.dump({"updated": "2026-12-08", "items": items}, f)
        with open(os.path.join(DATOS, "market-data.json"), "w") as f:
            json.dump(mkt, f)
        with open(os.path.join(DATOS, "history", "SPY.json"), "w") as f:
            json.dump(fixture_hist(500.0, drift=1.09), f)
        with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
            f.write('<?xml version="1.0"?>\n<urlset>\n<url><loc>https://equityintrinsic.com/</loc></url>\n</urlset>\n')
        T.CORE[:] = ["AAA", "BBB"]
        T.read_watchlist = lambda: ["CCC", "DDD"]
        T.recent_signals = lambda n=10: []
        cls.rc = T.main(["--date", "2026-12-09"])

    def test_salida(self):
        self.assertEqual(self.rc, 0)
        d = json.load(open(os.path.join(DATOS, "legends", "latest.json")))
        self.assertEqual(d["date"], "2026-12-09")
        self.assertEqual(len(d["stocks"]), 4)
        for t, s in d["stocks"].items():
            self.assertEqual(len(s["verdicts"]), 13)
            self.assertIn("S1", s["sources"])
        self.assertIn(d["featured"], d["stocks"])

    def test_paginas_y_pdf(self):
        for rel in ("mesa-de-las-leyendas/index.html", "mesa-de-las-leyendas/metodos.html", "en/legends-table/index.html", "en/legends-table/methods.html"):
            txt = open(os.path.join(OUT, rel), encoding="utf-8").read()
            self.assertTrue(len(txt) > 5000, rel)
            p = html.parser.HTMLParser()
            p.feed(txt)                                     # no debe lanzar errores
            self.assertIn("analitica.js", txt)
            self.assertIn("estilo.css", txt)
        en = open(os.path.join(OUT, "en/legends-table/index.html"), encoding="utf-8").read()
        es = open(os.path.join(OUT, "mesa-de-las-leyendas/index.html"), encoding="utf-8").read()
        en, es = html.unescape(en), html.unescape(es)
        self.assertTrue("These are not the investors; it's our reading of their published methods. Not investment advice." in en, "falta el aviso en inglés")
        self.assertTrue("No son los inversores: es nuestra lectura de sus métodos publicados. No es asesoramiento de inversión." in es, "falta el aviso en español")
        self.assertTrue("<img" not in en.split("</header>")[1], "no debe haber imágenes (fotos de personas) en el contenido")
        for t in ("AAA", "BBB", "CCC", "DDD"):
            for rel in (f"en/legends-table/reports/{t}.pdf", f"mesa-de-las-leyendas/informes/{t}.pdf"):
                b = open(os.path.join(OUT, rel), "rb").read()
                self.assertTrue(b.startswith(b"%PDF-1.4") and b.rstrip().endswith(b"%%EOF"), rel)
                self.assertGreater(b.count(b"/Type /Page "), 3, rel)       # informe de varias páginas

    def test_sitemap_sin_duplicados(self):
        T.update_sitemap("2026-12-10")
        sm = open(os.path.join(OUT, "sitemap.xml")).read()
        self.assertEqual(sm.count("/mesa-de-las-leyendas/</loc>"), 1)
        self.assertEqual(sm.count("/en/legends-table/</loc>"), 1)
        self.assertEqual(sm.count("legends-table/methods.html"), 1)

    def test_informes_antiguos_se_borran(self):
        extra = os.path.join(OUT, "en/legends-table/reports/ZZZ.pdf")
        open(extra, "wb").write(b"x")
        T.main(["--date", "2026-12-09"])
        self.assertFalse(os.path.exists(extra))

    def test_pdf_texto_latin1(self):
        d = pdf.Doc("t", "pie", "es")
        d.para("Año ñandú ¿qué? ≥ → · " + "x" * 400)
        b = d.build()
        self.assertTrue(b.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
