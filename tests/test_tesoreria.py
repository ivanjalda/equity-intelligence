#!/usr/bin/env python3
"""Pruebas en seco de la tesorería de prueba (sin red, sin dinero real)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import tesoreria as t  # noqa: E402

fallos = 0


def ok(c, n):
    global fallos
    print(("✅ " if c else "❌ ") + n)
    fallos += 0 if c else 1


S = [
    {"date": "2026-11-01", "ticker": "AAA", "verdict": "COMPRAR", "price": 10, "spy": 100},
    {"date": "2026-11-02", "ticker": "BBB", "verdict": "COMPRAR", "price": 20, "spy": 100},
    {"date": "2026-11-02", "ticker": "CCC", "verdict": "VIGILAR", "price": 5},
    {"date": "2026-11-03", "ticker": "SIN", "verdict": "COMPRAR", "price": 7},
]
HOY = {"AAA": 12.0, "BBB": 18.0, "SPY": 105.0}
SERIES = {"SPY": [("2026-11-01", 100), ("2026-11-02", 100), ("2026-11-03", 102)],
          "AAA": [("2026-11-01", 10), ("2026-11-02", 13), ("2026-11-03", 9)],
          "BBB": [("2026-11-02", 20), ("2026-11-03", 20)]}
r = t.calcular(S, HOY.get, SERIES, hoy="2026-12-07")
ok(r["posiciones"] == 2, "solo cuenta COMPRAR con precio de hoy")
ok(r["aciertos_pct"] == 50.0 and abs(r["beneficio_total_usd"] - (19.9 - 10.1)) < 0.01, "aciertos y beneficio con coste del 0,10 %")
ok(r["ganan_al_sp500_pct"] == 50.0 and abs(r["mismo_dinero_en_sp500_usd"] - 9.8) < 0.01, "compara con el S&P 500 desde el mismo día")
# curva: 11-01 9999.9 · 11-02 10029.8 · 11-03 9989.8 · hoy 10009.8 -> caída (9989.8-10029.8)/10029.8
ok(r["perdida_maxima_pct"] == -0.4, "pérdida máxima con precios diarios guardados")
ok(r["mejores"][0]["ticker"] == "AAA" and r["peores"][0]["ticker"] == "BBB", "mejores y peores")
ok("FICTICIO" in r["aviso"], "avisa de que es dinero ficticio")
ok(t.calcular([], HOY.get, SERIES, hoy="2026-12-07")["valor_cartera_usd"] == 10000, "sin señales no rompe")
print("\nFALLOS:", fallos)
sys.exit(1 if fallos else 0)
