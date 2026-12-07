#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tesorería de prueba de Equity Intrinsic (punto 29 de la cola · TESORERIA.md del CEO).

Cartera con DINERO FICTICIO que compra cada señal «COMPRAR» de data/signals.json y mide aciertos,
beneficio, pérdida máxima y la comparación con haber comprado el S&P 500 (SPY) el mismo día.
Nunca usa dinero real ni se conecta a ningún bróker.

Reglas (supuestos, iguales para todas las señales):
- Capital ficticio inicial: 10.000 $. Cada señal = 100 $ (1 %), sin reinvertir. Se mantiene (inversión a largo plazo).
- Precio de compra: el que guarda la señal. Precio de hoy: data/market-data.json; si falta, el último de data/history.
- Coste supuesto: 0,10 % por operación.
- «Acierto» = la posición gana dinero; «gana al índice» = lo hace mejor que SPY desde el mismo día.

Salida: data/tesoreria.json (resumen + historial diario que se va acumulando).
Uso: python3 scripts/tesoreria.py [--seco]
"""
import json
import os
import sys
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPITAL = 10000.0
POR_SENAL = 100.0
COSTE = 0.10
SALIDA = "data/tesoreria.json"


def leer(ruta, defecto):
    try:
        with open(os.path.join(RAIZ, ruta), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def serie(ticker):
    filas = leer(f"data/history/{ticker}.json", [])
    return [(d, float(p)) for d, p in filas if p] if isinstance(filas, list) else []


def precio_en(filas, dia):
    """Último cierre en o antes de 'dia'."""
    mejor = None
    for d, p in filas:
        if d <= dia:
            mejor = p
        else:
            break
    return mejor


def perdida_maxima(curva):
    pico, peor = None, 0.0
    for _, v in curva:
        pico = v if pico is None or v > pico else pico
        if pico:
            peor = min(peor, (v - pico) / pico * 100)
    return round(peor, 2)


def calcular(senales, hoy_precio, series, hoy=None):
    """senales: filas de signals.json · hoy_precio(ticker) -> precio actual o None · series: {ticker: [(fecha, precio)]}"""
    hoy = hoy or date.today().isoformat()
    ops = []
    for s in senales:
        if s.get("verdict") != "COMPRAR" or not s.get("price"):
            continue
        actual = hoy_precio(s["ticker"])
        if not actual:
            continue
        ret = (actual / float(s["price"]) - 1) * 100 - COSTE
        spy_ret = None
        if s.get("spy") and hoy_precio("SPY"):
            spy_ret = (hoy_precio("SPY") / float(s["spy"]) - 1) * 100 - COSTE
        ops.append({"ticker": s["ticker"], "fecha": s["date"], "entrada": float(s["price"]), "ret": ret,
                    "pyg": POR_SENAL * ret / 100, "spy_ret": spy_ret})

    # Curva diaria de la cartera con los precios guardados (fechas del SPY como calendario)
    curva = []
    fechas = [d for d, _ in series.get("SPY", [])]
    inicio = min((o["fecha"] for o in ops), default=hoy)
    for dia in [d for d in fechas if inicio <= d < hoy] + [hoy]:
        v = CAPITAL
        for o in ops:
            if o["fecha"] > dia:
                continue
            p = hoy_precio(o["ticker"]) if dia == hoy else precio_en(series.get(o["ticker"], []), dia)
            if p:
                v += POR_SENAL * ((p / o["entrada"] - 1) * 100 - COSTE) / 100
        curva.append((dia, round(v, 2)))

    gan = [o for o in ops if o["ret"] > 0]
    con_spy = [o for o in ops if o["spy_ret"] is not None]
    mejor_que_spy = [o for o in con_spy if o["ret"] > o["spy_ret"]]
    pyg = sum(o["pyg"] for o in ops)
    pyg_spy = sum(POR_SENAL * o["spy_ret"] / 100 for o in con_spy)
    valor = round(CAPITAL + pyg, 2)
    orden = sorted(ops, key=lambda o: o["ret"])
    return {
        "aviso": "Cartera de prueba con dinero FICTICIO. No es dinero real ni asesoramiento financiero.",
        "reglas": {"capital_inicial_usd": CAPITAL, "por_senal_usd": POR_SENAL, "coste_supuesto_pct": COSTE,
                   "reinvertir": False, "mantener": True, "fuente": "data/signals.json"},
        "fecha": hoy,
        "posiciones": len(ops),
        "valor_cartera_usd": valor,
        "beneficio_total_usd": round(pyg, 2),
        "beneficio_total_pct": round(pyg / CAPITAL * 100, 2),
        "beneficio_medio_por_posicion_pct": round(pyg / len(ops) / POR_SENAL * 100, 2) if ops else None,
        "aciertos_pct": round(len(gan) / len(ops) * 100, 1) if ops else None,
        "ganan_al_sp500_pct": round(len(mejor_que_spy) / len(con_spy) * 100, 1) if con_spy else None,
        "mismo_dinero_en_sp500_usd": round(pyg_spy, 2) if con_spy else None,
        "perdida_maxima_pct": perdida_maxima(curva),
        "mejores": [{"ticker": o["ticker"], "desde": o["fecha"], "ret_pct": round(o["ret"], 2)} for o in orden[::-1][:5]],
        "peores": [{"ticker": o["ticker"], "desde": o["fecha"], "ret_pct": round(o["ret"], 2)} for o in orden[:5]],
        "_curva": curva,
    }


def main():
    seco = "--seco" in sys.argv
    senales = leer("data/signals.json", [])
    mercado = leer("data/market-data.json", {})
    tickers = {s.get("ticker") for s in senales if s.get("ticker")} | {"SPY"}
    series = {t: serie(t) for t in tickers}

    def hoy_precio(t):
        c = (mercado.get(t) or {}).get("c")
        if c:
            return float(c)
        return series[t][-1][1] if series.get(t) else None

    r = calcular(senales, hoy_precio, series)
    curva = r.pop("_curva")
    previo = leer(SALIDA, {})
    hist = {h["fecha"]: h for h in previo.get("historial", [])}
    hist[r["fecha"]] = {"fecha": r["fecha"], "valor_usd": r["valor_cartera_usd"], "aciertos_pct": r["aciertos_pct"],
                        "posiciones": r["posiciones"]}
    r["historial"] = [hist[k] for k in sorted(hist)][-400:]
    r["curva"] = [{"fecha": d, "valor_usd": v} for d, v in curva][-400:]
    print(f"Tesorería de prueba · {r['posiciones']} posiciones · valor {r['valor_cartera_usd']} $ "
          f"({r['beneficio_total_pct']:+} %) · aciertos {r['aciertos_pct']} % · ganan al S&P 500 {r['ganan_al_sp500_pct']} % "
          f"(S&P 500 con el mismo dinero: {r['mismo_dinero_en_sp500_usd']} $) · pérdida máxima {r['perdida_maxima_pct']} %")
    if not seco:
        with open(os.path.join(RAIZ, SALIDA), "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
