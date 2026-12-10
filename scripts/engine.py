#!/usr/bin/env python3
"""Equity Intelligence: motor diario.
Descarga precios, calcula el valor intrínseco con 3 métodos (DCF, Graham,
múltiplos históricos) usando datos oficiales de la SEC, registra señales y
avisa por Telegram. Solo usa la librería estándar de Python."""
import json, os, sys, time, csv, io, bisect, urllib.request, urllib.parse, urllib.error
from datetime import date, timedelta
from pathlib import Path
from statistics import median, mean

DATA = Path("data")
HIST = DATA / "history"
FUND = DATA / "fundamentals"
TODAY = date.today().isoformat()
POLY = os.environ.get("POLYGON_KEY")
SEC_UA = os.environ.get("SEC_USER_AGENT", "EquityIntelligence contacto@ejemplo.com")
YIELD_AAA = 5.0      # rendimiento de bonos AAA usado en la fórmula de Graham (%)
DISCOUNT = 0.10      # tasa de descuento del DCF
TERMINAL = 0.025     # crecimiento a perpetuidad del DCF
MIN_MARGIN = 25.0    # margen de seguridad mínimo para COMPRAR (%)
ERP = 0.055          # prima de riesgo de la bolsa frente al bono (lo que exige un inversor por asumir el riesgo de las acciones)
RF_FALLBACK = 0.043  # bono a 10 años de EE. UU. si no se puede consultar el dato oficial
_RF = []


def verdict(mg, health=None, fiab=None):
    """COMPRAR: margen de seguridad >= 25 %, salud no frágil y datos no dudosos. Si los datos son dudosos: REVISAR."""
    if mg is None:
        return None
    if mg >= MIN_MARGIN and health != "Frágil":
        return "REVISAR" if fiab == "baja" else "COMPRAR"
    return "ESPERAR" if mg >= 0 else "CARO"


def get_sic(cik):
    """Código SIC oficial de la SEC (sector). Bancos y prestamistas (6000-6199), seguros e inmobiliarias (6300-6799).
    Devuelve None si no se pudo consultar (se reintenta 3 veces)."""
    for intento in range(3):
        try:
            d = json.loads(get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", {"User-Agent": SEC_UA}, 60))
            time.sleep(0.12)
            return int(d.get("sic") or 0)
        except Exception:
            time.sleep(2 * (intento + 1))
    return None


def is_finance_sic(sic):
    return sic is not None and (6000 <= sic <= 6199 or 6300 <= sic <= 6799)


def is_investment_company(facts):
    """Fondos y BDC (sociedades de inversión): informan de un valor liquidativo por acción, y DCF/Graham no les valen."""
    return bool({"NetAssetValuePerShare", "InvestmentOwnedPercentOfNetAssets"} & set(facts.get("us-gaap", {})))


# Empresas que informan con normas IFRS (p. ej. Alcon): se traducen a los nombres US GAAP que ya usamos.
IFRS_MAP = {
    "DilutedEarningsLossPerShare": "EarningsPerShareDiluted", "BasicEarningsLossPerShare": "EarningsPerShareBasic",
    "ProfitLoss": "NetIncomeLoss", "ProfitLossAttributableToOwnersOfParent": "NetIncomeLoss",
    "CashFlowsFromUsedInOperatingActivities": "NetCashProvidedByUsedInOperatingActivities",
    "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities": "PaymentsToAcquirePropertyPlantAndEquipment",
    "WeightedAverageShares": "WeightedAverageNumberOfDilutedSharesOutstanding",
    "Assets": "Assets", "CurrentAssets": "AssetsCurrent", "Liabilities": "Liabilities", "CurrentLiabilities": "LiabilitiesCurrent",
    "Equity": "StockholdersEquity", "EquityAttributableToOwnersOfParent": "StockholdersEquity",
    "CashAndCashEquivalents": "CashAndCashEquivalentsAtCarryingValue", "Revenue": "Revenues",
}


def _latest_end(tax, names):
    ends = [r["end"] for n in names for rows in tax.get(n, {}).get("units", {}).values() for r in rows if "end" in r]
    return max(ends) if ends else ""


def normalize_facts(facts):
    """Si los datos IFRS (en dólares) son más recientes que los US GAAP, se usan los IFRS."""
    ifrs = facts.get("ifrs-full")
    if not ifrs:
        return facts
    g_last = _latest_end(facts.get("us-gaap", {}), ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic"])
    i_last = _latest_end(ifrs, ["DilutedEarningsLossPerShare", "BasicEarningsLossPerShare"])
    if not i_last or i_last <= g_last:
        return facts
    mapped = {}
    for k, v in IFRS_MAP.items():
        if k in ifrs:
            units = {u: rows for u, rows in ifrs[k]["units"].items() if u.startswith("USD") or u == "shares"}
            if units:
                mapped[v] = {"units": units}
    if "EarningsPerShareDiluted" not in mapped and "EarningsPerShareBasic" not in mapped:
        return facts
    out = dict(facts)
    out["us-gaap"] = mapped
    return out


def eps_growth(v):
    """Crecimiento anual del beneficio por acción desde el primer año con beneficio positivo (últimos 6 años)."""
    w = v[-6:]
    for i, x in enumerate(w):
        if x > 0:
            n = len(w) - 1 - i
            return (w[-1] / x) ** (1 / n) - 1 if n >= 2 and w[-1] > 0 else 0.0
    return 0.0


def spread(item):
    """Cuántas veces difiere el método más alto del más bajo (1 = coinciden)."""
    v = [item[k] for k in ("dcf", "graham", "multiples", "pb", "gnum", "ps") if isinstance(item.get(k), (int, float)) and item[k] > 0]
    return max(v) / min(v) if len(v) > 1 else 1.0


FIAB = {"alta": 1.0, "media": 0.85, "baja": 0.5}


def rank(mg, health=None, cyc=False, spr=1.0, fiab=None):
    """Orden de las oportunidades: margen (máx. 50) ajustado por calidad, acuerdo entre métodos y fiabilidad."""
    agree = 1.0 if spr < 1.5 else 0.85 if spr < 2.2 else 0.65
    return min(mg, 50) * (1.0 if health == "Sólida" else 0.75) * agree * (0.85 if cyc else 1.0) * FIAB.get(fiab, 1.0)


def base_checks(eps, ni, shs):
    """Comprobaciones de los datos que no dependen del precio."""
    out, ends = [], list(eps)
    last = ends[-1]
    months = (date.today() - date.fromisoformat(last)).days / 30.4
    if months <= 15:
        out.append(("ok", f"Las últimas cuentas anuales son recientes ({last[:7]})."))
    elif months <= 21:
        out.append(("warn", f"Las últimas cuentas anuales son de {last[:7]}: algo antiguas."))
    else:
        out.append(("bad", f"Las últimas cuentas anuales que tenemos son de {last[:7]}: demasiado antiguas para valorar hoy."))
    out.append(("ok", "Hay 5 o más años de historial.") if len(eps) >= 5 else ("warn", f"Solo hay {len(eps)} años de historial."))
    if last in ni and shs.get(last) and eps[last]:
        d = abs(ni[last] / shs[last] - eps[last]) / max(abs(eps[last]), 1e-9)
        if d <= .15:
            out.append(("ok", "El beneficio por acción coincide con beneficio neto ÷ acciones."))
        elif d <= .35:
            out.append(("warn", f"El beneficio por acción difiere un {d * 100:.0f} % de beneficio neto ÷ acciones."))
        else:
            out.append(("bad", f"El beneficio por acción no cuadra con beneficio neto ÷ acciones (difiere un {d * 100:.0f} %)."))
    return out


def finalize(item, price, mg):
    """Une las comprobaciones sin precio con las que dependen del precio.
    Devuelve (fiabilidad, avisos, número de comprobaciones)."""
    checks = [(c["t"], c["x"]) for c in item.get("chk", [])]
    eps = item.get("eps")
    if eps is not None:
        if eps <= 0:
            checks.append(("warn", "No tuvo beneficio por acción positivo en el último año."))
        else:
            pe = price / eps
            if 5 <= pe <= 60:
                checks.append(("ok", f"El PER actual ({pe:.1f}x) está en un rango normal."))
            elif 3 <= pe < 5 or 60 < pe <= 120:
                checks.append(("warn", f"El PER actual ({pe:.1f}x) se sale de lo habitual."))
            else:
                checks.append(("bad", f"El PER actual ({pe:.1f}x) es extremo."))
    if mg is not None and mg >= MIN_MARGIN:
        if mg > 90:
            checks.append(("bad", f"El descuento ({mg:.0f} %) es tan grande que probablemente haya un dato erróneo."))
        elif mg > 60:
            checks.append(("warn", f"El descuento ({mg:.0f} %) es muy grande: conviene verificarlo."))
        else:
            checks.append(("ok", "El descuento sobre el valor intrínseco es razonable."))
    spr = spread(item)
    checks.append(("warn", f"Los métodos de valoración difieren ×{spr:.1f} entre sí.") if spr >= 2.2 else ("ok", f"Los métodos de valoración coinciden entre sí (×{spr:.1f})."))
    bad = sum(1 for t, _ in checks if t == "bad")
    warn = sum(1 for t, _ in checks if t == "warn")
    fiab = "baja" if bad or warn >= 2 else ("media" if warn else "alta")
    return fiab, [{"t": t, "x": x} for t, x in checks if t != "ok"], len(checks)


def get(url, headers=None, timeout=30):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def read_universe():
    out = []
    for line in Path("tickers.txt").read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        p = line.upper().split()
        tipo = next((x for x in p[1:] if x in ("ACCIONES", "ETFS", "COMMODITIES", "BONOS")), "ACCIONES")
        out.append({"t": p[0], "type": tipo, "cyc": "CICLICA" in p[1:]})
    return out


# ---------- PRECIOS ----------
def prices_yahoo(t):
    s = t.replace(".", "-")
    d = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=10y&interval=1d"))
    r = d["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    rows = []
    for i, ts in enumerate(r["timestamp"]):
        if q["close"][i] is None:
            continue
        rows.append((date.fromtimestamp(ts).isoformat(), q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i] or 0))
    return rows


def prices_stooq(t):
    s = t.lower().replace(".", "-") + ".us"
    rows = []
    for r in csv.DictReader(io.StringIO(get(f"https://stooq.com/q/d/l/?s={s}&i=d"))):
        rows.append((r["Date"], float(r["Open"]), float(r["High"]), float(r["Low"]), float(r["Close"]), float(r.get("Volume") or 0)))
    return rows[-2600:]


def prices_polygon(t):
    """Precios de Polygon (plan gratuito: 2 años de histórico, 5 consultas/minuto)."""
    start = (date.today() - timedelta(days=730)).isoformat()
    url = (f"https://api.polygon.io/v2/aggs/ticker/{t}/range/1/day/{start}/{TODAY}"
           f"?adjusted=true&sort=asc&limit=50000&apiKey={POLY}")
    for intento in range(2):
        try:
            d = json.loads(get(url))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and intento == 0:
                time.sleep(65)
                continue
            raise
    return [(date.fromtimestamp(r["t"] / 1000).isoformat(), r["o"], r["h"], r["l"], r["c"], r.get("v", 0))
            for r in (d.get("results") or [])]


def prices(t):
    """Devuelve (corto, largo): corto = Polygon (precio oficial); largo = histórico de 10 años si hay fuente."""
    short, long_ = None, None
    if POLY:
        try:
            short = prices_polygon(t)
        except Exception as e:
            print(f"  {t}: Polygon falló ({e})")
        time.sleep(12.5)  # respeta el límite del plan gratuito
    for fn in (prices_yahoo, prices_stooq):
        try:
            rows = fn(t)
            if len(rows) > 30:
                long_ = rows
                break
        except Exception as e:
            print(f"  {t}: {fn.__name__} sin histórico largo ({e})")
    if not short or len(short) < 30:
        short = long_
    if not short:
        return None
    long_ = long_ or short
    if long_ is not short:  # Polygon manda en los últimos 2 años; la otra fuente solo aporta lo anterior
        long_ = [r for r in long_ if r[0] < short[0][0]] + short
    return short, long_


def downsample(rows):
    cut = (date.today() - timedelta(days=730)).isoformat()
    old = [r for r in rows if r[0] < cut][::5]
    return [[r[0], round(r[4], 2)] for r in old + [r for r in rows if r[0] >= cut]]


# ---------- SEC ----------
# Antigüedad máxima (días) del último ejercicio con el que se publica una valoración. La revisión automática (scripts/auditoria.py)
# rechaza datos de más de 800 días; aquí se deja un margen de 15 días porque la SEC tarda en publicar los informes nuevos y
# la revisión puede ejecutarse varios días después del motor. Con datos más viejos no se publica valoración: queda "datos insuficientes".
MAX_DATOS_DIAS = 785


def annual(facts, names, unit):
    """Serie anual de una partida. Si la empresa cambió de etiqueta contable con los años, se unen todas
    (la primera de la lista manda en cada ejercicio)."""
    out, last = {}, ""
    for n in names:
        tmp = {}
        for r in facts.get("us-gaap", {}).get(n, {}).get("units", {}).get(unit, []):
            last = max(last, r.get("filed", ""))
            if "start" not in r:
                continue
            days = (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days
            if not 340 <= days <= 380:
                continue
            if r["end"] not in tmp or r["filed"] > tmp[r["end"]][1]:
                tmp[r["end"]] = (r["val"], r["filed"])
        for k, v in tmp.items():
            out.setdefault(k, v)
    if len(out) < 3:   # pocos datos: segunda pasada que acepta cualquier informe anual con duración razonable
        for n in names:
            for r in facts.get("us-gaap", {}).get(n, {}).get("units", {}).get(unit, []):
                if r.get("form") not in ANNUAL_FORMS or r["end"] in out:
                    continue
                if "start" in r and not 300 <= (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days <= 400:
                    continue
                if "start" not in r and unit != "shares":
                    continue
                out[r["end"]] = (r["val"], r.get("filed", ""))
    return {k: v[0] for k, v in sorted(out.items())}, last


def clamp(x, a, b):
    return max(a, min(b, x))


def risk_free():
    """Rentabilidad del bono del Tesoro de EE. UU. a 10 años (datos oficiales del Tesoro). Se pide una vez por ejecución."""
    if _RF:
        return _RF[0]
    rf = RF_FALLBACK
    try:
        y = date.today().year
        url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
               f"{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
        rows = list(csv.DictReader(io.StringIO(get(url, {"User-Agent": "Mozilla/5.0"}, 30))))
        v = float(rows[0]["10 Yr"]) / 100
        if 0.005 < v < 0.15:
            rf = v
    except Exception as e:
        print(f"Bono a 10 años: se usa el valor de reserva ({RF_FALLBACK * 100:.1f} %) porque no se pudo consultar ({e}).")
    _RF.append(rf)
    return rf


def _weekly(rows):
    out = {}
    for r in rows:
        try:
            out[date.fromisoformat(r[0]).isocalendar()[:2]] = r[1]
        except Exception:
            pass
    return out


def rate_for(t):
    """Tasa de descuento propia de cada empresa = bono a 10 años + beta x prima de riesgo.
    La beta mide cuánto se mueve la acción respecto al mercado (SPY) en los últimos 5 años (semanas).
    Devuelve (tasa, beta). Sin historial suficiente: tasa estándar y beta None."""
    try:
        a = _weekly(json.loads((HIST / f"{t}.json").read_text(encoding="utf-8")))
        b = _weekly(json.loads((HIST / "SPY.json").read_text(encoding="utf-8")))
        wk = sorted(set(a) & set(b))[-261:]
        if len(wk) < 120:
            return DISCOUNT, None
        ra = [a[wk[i]] / a[wk[i - 1]] - 1 for i in range(1, len(wk)) if a[wk[i - 1]] > 0]
        rb = [b[wk[i]] / b[wk[i - 1]] - 1 for i in range(1, len(wk)) if b[wk[i - 1]] > 0]
        n = min(len(ra), len(rb))
        ra, rb = ra[-n:], rb[-n:]
        ma, mb = mean(ra), mean(rb)
        var = sum((x - mb) ** 2 for x in rb) / (n - 1)
        beta = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (n - 1) / var
        beta = clamp(0.67 * beta + 0.33, 0.5, 1.8)          # ajuste habitual: las betas tienden hacia 1
        return round(clamp(risk_free() + beta * ERP, 0.075, 0.13), 4), round(beta, 2)
    except Exception:
        return DISCOUNT, None


def recovery(eps_list, fcf_list, shares, e_use, fcfps):
    """Recuperación hacia lo normal: beneficio y caja libre medios de los últimos 5 años, solo si hoy están claramente por
    debajo (empresa en mal momento). Se limita al doble de lo actual. Solo la usa el escenario alcista. Devuelve (e, f) o None."""
    try:
        e = mean(eps_list[-5:]) if len(eps_list) >= 4 else None
        f = (mean(fcf_list[-5:]) / shares) if (shares and shares > 0 and len(fcf_list) >= 4) else None
    except Exception:
        return None
    e2 = min(e, 2 * e_use) if (e and e_use and e_use > 0 and e > e_use * 1.05) else None
    f2 = min(f, 2 * fcfps) if (f and fcfps and fcfps > 0 and f > fcfps * 1.05) else None
    return (e2, f2) if (e2 or f2) else None


def scenarios(e_use, g, fcfps, r, mult_q=None, use=("graham", "dcf", "multiples"), rec=None):
    """Rango bajista / base / alcista del valor por acción.
    Bajista: crecimiento 2 puntos menor y tasa 1 punto mayor. Alcista: al revés. Los múltiplos usan el PER histórico
    del cuartil bajo / mediano / alto de la propia empresa. Devuelve [bajista, base, alcista] o None."""
    out = []
    for i, (dg, dr) in enumerate(((-0.02, 0.01), (0, 0), (0.02, -0.01))):
        g2 = clamp(g + dg, 0.0, 0.15) if g > 0 or dg > 0 else 0.0
        e_i, f_i = e_use, fcfps
        if i == 2 and rec:   # alcista: la empresa vuelve a su beneficio y caja medios de los últimos 5 años
            e_i = rec[0] or e_use
            f_i = rec[1] or fcfps
        vals = []
        if "graham" in use and e_i > 0:
            vals.append(e_i * (8.5 + 2 * g2 * 100) * 4.4 / YIELD_AAA)
        if "dcf" in use and f_i and f_i > 0:
            vals.append(dcf(f_i, g2, r + dr))
        if "multiples" in use and mult_q and e_i > 0:
            vals.append(clamp(mult_q[i], 8, 30) * e_i)
        vals = [v for v in vals if v > 0]
        if not vals:
            return None
        out.append(round(mean(vals), 2))
    return out


def dcf(fcfps, g, r=DISCOUNT):
    v, f = 0.0, fcfps
    for y in range(1, 11):
        f *= 1 + (g if y <= 5 else g / 2)
        v += f / (1 + r) ** y
    return v + f * (1 + TERMINAL) / (r - TERMINAL) / (1 + r) ** 10


NI_TAGS = ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]
EQ_TAGS = ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]   # UNH y otras publican solo la segunda desde 2015
EPS_TAGS = ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic",
            "IncomeLossFromContinuingOperationsPerDilutedShare", "IncomeLossFromContinuingOperationsPerBasicShare"]
SH_TAGS = ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfShareOutstandingBasicAndDiluted", "WeightedAverageNumberOfSharesOutstandingBasic"]


DIAG_N = [0]


def diag(t, facts, eps, cfo, ni):
    """Para las empresas grandes que no se valoran: escribe en el registro qué etiquetas contables tienen, para corregirlo."""
    DIAG_N[0] += 1
    if DIAG_N[0] > 12:
        return
    g = facts.get("us-gaap", {})
    pick_ = lambda k: sorted(n for n in g if k in n)[:12]
    print(f"DIAG {t}: beneficio {len(eps)} años, caja {len(cfo)}, neto {len(ni)}; etiquetas por acción: {pick_('PerShare')}; acciones: {[n for n in g if n.startswith('WeightedAverageNumber')]}; neto: {[n for n in g if n.startswith('NetIncomeLoss')][:5]}")
    for n in ("NetCashProvidedByUsedInOperatingActivities", "EarningsPerShareDiluted", "NetIncomeLoss"):
        for u, rows in g.get(n, {}).get("units", {}).items():
            muestra = [(r.get("start"), r["end"], r.get("form"), r.get("fp")) for r in rows[-3:]]
            print(f"DIAG {t} {n} [{u}]: {len(rows)} filas; últimas: {muestra}")


def value_stock(t, cyc, facts, hist, price):
    rate, beta = rate_for(t)
    eps, f1 = annual(facts, EPS_TAGS, "USD/shares")
    cfo, f2 = annual(facts, ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], "USD")
    cap, _ = annual(facts, ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"], "USD")
    ni, _ = annual(facts, NI_TAGS, "USD")
    est = False
    shs, _ = annual(facts, SH_TAGS, "shares")
    if len(eps) < 3:  # algunas empresas (p. ej. Visa) no publican el beneficio por acción total
        if shares_stale(shs, ni):   # varias clases de acciones: el total no está en la SEC; se toma el dato de Polygon (acciones equivalentes)
            sp = poly_shares(t)
            if sp:
                shs, est = {k: sp for k in ni}, True
        eps = {k: ni[k] / shs[k] for k in ni if shs.get(k)}
    elif ni and shs and eps:   # si la empresa cambió de etiqueta y faltan los últimos años, se completan con beneficio neto ÷ acciones
        last_eps = list(eps)[-1]
        extra = {k: ni[k] / shs[k] for k in ni if k > last_eps and shs.get(k)}
        if extra:
            eps = dict(sorted({**eps, **extra}.items()))
    if len(eps) < 3 or not cfo:
        diag(t, facts, eps, cfo, ni)
        return f"pocos datos oficiales (beneficio {len(eps)} años, flujo de caja {len(cfo)} años)"
    ends = list(eps)
    if (date.today() - date.fromisoformat(ends[-1])).days > MAX_DATOS_DIAS or (date.today() - date.fromisoformat(list(cfo)[-1])).days > MAX_DATOS_DIAS:
        return f"datos desactualizados (último ejercicio {ends[-1]}): no se valora"
    e_last = eps[ends[-1]]
    n_norm = 7 if cyc else 3
    e_use = mean(eps[k] for k in ends[-n_norm:]) if cyc else e_last
    # crecimiento del beneficio (5 años), acotado
    cagr = eps_growth([eps[k] for k in ends])
    g = 0.03 if cyc else clamp(cagr, 0.0, 0.12)
    models = {}
    # Graham
    if e_use > 0:
        models["graham"] = e_use * (8.5 + 2 * g * 100) * 4.4 / YIELD_AAA
    # DCF (flujo de caja libre por acción, media de varios años)
    k = ends[-1]
    sh, _ = annual(facts, SH_TAGS, "shares")
    shares = sh.get(k) or (ni[k] / eps[k] if k in ni and eps[k] > 0 else None)
    chk = base_checks(eps, ni, sh)
    fcf = [cfo[x] - abs(cap.get(x, 0)) for x in list(cfo)[-(7 if cyc else 3):]]
    fcfps = None
    if shares and shares > 0 and fcf and mean(fcf) > 0:
        fcfps = mean(fcf) / shares
        models["dcf"] = dcf(fcfps, g, rate)
    # Múltiplos: PER mediano histórico x beneficio
    dates = [h[0] for h in hist]
    pes, mq = [], None
    for e in ends:
        i = bisect.bisect_right(dates, e) - 1
        if i >= 0 and eps[e] > 0:
            pes.append(hist[i][4] / eps[e])
    if len(pes) >= 4 and e_use > 0:
        models["multiples"] = clamp(median(pes), 8, 30) * e_use
        ps = sorted(pes)
        mq = [ps[len(ps) // 4], median(pes), ps[(3 * len(ps)) // 4]]
    models = {m: v for m, v in models.items() if v > 0}
    if len(models) < 2:
        am = asset_models(facts, hist, price)   # empresas con pérdidas: valor por activos y por ventas
        if am:
            return am
        return f"menos de 2 métodos válidos (hay: {', '.join(models) or 'ninguno'})"
    while len(models) >= 2 and max(models.values()) > 3 * min(models.values()):
        models.pop(max(models, key=models.get))  # descartamos el más optimista
    if len(models) < 2:
        return "los métodos discrepan demasiado entre sí"
    vals = list(models.values())
    iv = mean(vals)
    if price > 0 and (iv / price > 20 or price / iv > 20):  # un valor 20 veces distinto del precio casi siempre es un dato mal leído (división de acciones, otra moneda...)
        return f"valor y precio incoherentes ({iv:.2f} frente a {price:.2f}): se revisa el dato"
    mg = (iv - price) / iv * 100
    # plazo (mezcla interna de fundamental y técnico)
    stable = all(eps[x] > 0 for x in ends[-5:]) and cagr >= 0.05
    hz = "medio" if cyc else ("largo" if stable else "medio")
    c200 = mean(h[4] for h in hist[-200:])
    if mg >= MIN_MARGIN and price < 0.9 * c200:
        hz = "corto"
    rev = date.fromisoformat(max(f1, f2) or TODAY) + timedelta(days=91)
    while rev <= date.today():
        rev += timedelta(days=91)
    ratios = {"PER": f"{price / e_last:.1f}x" if e_last > 0 else "—",
              "Crecimiento beneficio (5 años)": f"{cagr * 100:.1f} %",
              "Rentab. flujo de caja libre": f"{fcfps / price * 100:.1f} %" if fcfps else "—"}
    item = {"cyclical": cyc, "horizon": hz, "review": rev.isoformat(),
            "review_reason": "próximos resultados trimestrales (fecha estimada)", "ratios": ratios}
    for key in ("dcf", "graham", "multiples"):
        if key in models and models[key] > 0:
            item[key] = round(models[key], 2)
    if shares and shares > 0:
        item["sh"] = round(shares)
    item["eps"] = round(e_last, 2)
    item["ult"] = ends[-1]   # cierre del último ejercicio usado: la revisión comprueba que no sea viejo
    if fcfps:
        item["fcfps"] = round(fcfps, 2)
    item["g"] = round(g, 4)
    item["r"] = rate
    if beta is not None:
        item["beta"] = beta
    fcf5 = [cfo[x] - abs(cap.get(x, 0)) for x in list(cfo)[-5:]]
    rec = recovery([eps[x] for x in ends], fcf5, shares, e_use, fcfps)
    esc = scenarios(e_use, g, fcfps, rate, mq, tuple(models), rec)
    if esc:
        item["esc"] = esc
        if rec:
            item["rec"] = 1
    if est:
        chk = chk + [("warn", "Número de acciones estimado con datos de Polygon (la empresa tiene varias clases de acciones).")]
    item["chk"] = [{"t": a, "x": b} for a, b in chk]
    return item, iv, mg



# ---------- CUENTAS DE LA EMPRESA (5 años) ----------
BAL = {"Activos totales": ["Assets"], "Activo corriente": ["AssetsCurrent"], "Pasivos totales": ["Liabilities"],
       "Pasivo corriente": ["LiabilitiesCurrent"],
       "Patrimonio neto": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
       "Caja": ["CashAndCashEquivalentsAtCarryingValue"], "Deuda a largo plazo": ["LongTermDebtNoncurrent", "LongTermDebt"]}
FLOW = {"Ingresos": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "RevenuesNetOfInterestExpense", "SalesAndOtherOperatingRevenueIncludingSalesBasedTaxes", "RegulatedAndUnregulatedOperatingRevenue"],
        "Beneficio neto": ["NetIncomeLoss"]}
HINTS = {"Ingresos": "Lo que vende al año.",
         "Beneficio neto": "Lo que gana al año después de pagar todos sus gastos.",
         "Flujo de caja libre": "Dinero real que le sobra tras invertir en su negocio.",
         "Caja": "Dinero disponible ahora mismo.",
         "Activos totales": "Todo lo que posee la empresa.",
         "Activo corriente": "Lo que puede convertir en dinero en menos de un año.",
         "Pasivos totales": "Todo lo que debe.",
         "Pasivo corriente": "Lo que tiene que pagar en menos de un año.",
         "Deuda a largo plazo": "Préstamos que vencen dentro de más de un año.",
         "Patrimonio neto": "Lo que quedaría para los accionistas si pagara todas sus deudas."}


ANNUAL_FORMS = ("10-K", "10-K/A", "10-KT", "20-F", "20-F/A", "40-F", "40-F/A")


def hist_series(facts, names, flow, unit="USD"):
    out = {}
    for n in names:
        tmp = {}
        for r in facts.get("us-gaap", {}).get(n, {}).get("units", {}).get(unit, []):
            if flow:
                if "start" not in r or not 340 <= (date.fromisoformat(r["end"]) - date.fromisoformat(r["start"])).days <= 380:
                    continue
            elif "start" in r or r.get("form") not in ANNUAL_FORMS:   # saldo de balance: solo el que viene en un informe anual
                continue
            if r["end"] not in tmp or r["filed"] > tmp[r["end"]][1]:
                tmp[r["end"]] = (r["val"], r["filed"])
        for k, v in tmp.items():
            out.setdefault(k, v[0])
    return dict(sorted(out.items()))


def pick(dic, end):
    e = date.fromisoformat(end)
    for k in dic:
        if abs((date.fromisoformat(k) - e).days) <= 10:
            return dic[k]
    return None


# ---------- CASOS ESPECIALES ----------
PREDECESSOR = {"XOM": 34088}   # ExxonMobil se mudó a Texas el 1-jul-2026: la SEC la registra como empresa nueva y el historial está en el registro antiguo


def merge_predecessor(t, n, facts):
    old = PREDECESSOR.get(t.upper())
    if not old or int(old) == int(n):
        return facts
    try:
        f2 = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(old):010d}.json", {"User-Agent": SEC_UA}, 60))["facts"]
    except Exception as e:
        print(f"{t}: no se pudo leer el historial del registro antiguo ({e})")
        return facts
    out = {}
    for tax in set(facts) | set(f2):
        a, b = facts.get(tax, {}), f2.get(tax, {})
        m = {}
        for tag in set(a) | set(b):
            ua, ub = a.get(tag, {}).get("units", {}), b.get(tag, {}).get("units", {})
            units = {}
            for u in set(ua) | set(ub):
                seen, rows = set(), []
                for r in ub.get(u, []) + ua.get(u, []):   # primero el registro antiguo, después el nuevo
                    key = (r.get("start"), r.get("end"), r.get("val"), r.get("accn"), r.get("fp"), r.get("form"))
                    if key not in seen:
                        seen.add(key)
                        rows.append(r)
                units[u] = rows
            m[tag] = {**(a.get(tag) or b.get(tag)), "units": units}
        out[tax] = m
    print(f"{t}: historial unido con el registro antiguo (CIK {int(old)}).")
    return out


def shares_stale(shs, ni):
    """True si no hay número de acciones o su último dato es mucho más antiguo que el último beneficio (p. ej. Berkshire)."""
    if not shs or not ni:
        return not shs
    return (date.fromisoformat(list(ni)[-1]) - date.fromisoformat(list(shs)[-1])).days > 400


def poly_shares(t):
    """Acciones totales (todas las clases convertidas a una) según Polygon. Solo se usa cuando la SEC no las da en total."""
    if not POLY:
        return None
    try:
        d = json.loads(get(f"https://api.polygon.io/v3/reference/tickers/{t}?apiKey={POLY}", timeout=30)).get("results") or {}
        s = d.get("weighted_shares_outstanding") or d.get("share_class_shares_outstanding")
        time.sleep(12.5)
        return float(s) if s and float(s) > 1e6 else None
    except Exception as e:
        print(f"{t}: sin número de acciones de Polygon ({e})")
        return None


def bank_sic(sic):
    return sic is not None and (6000 <= sic <= 6199 or 6300 <= sic <= 6411)


def bank_models(facts, t=None):
    """Bancos y aseguradoras: valor contable justificado por su rentabilidad (ROE) y número de Graham."""
    eps, f1 = annual(facts, EPS_TAGS, "USD/shares")
    ni, _ = annual(facts, NI_TAGS, "USD")
    shs, _ = annual(facts, SH_TAGS, "shares")
    est = False
    if len(eps) < 3 and t and shares_stale(shs, ni):
        sp = poly_shares(t)
        if sp:
            shs, est = {k: sp for k in ni}, True
            eps = {k: ni[k] / sp for k in ni}
    eq = hist_series(facts, EQ_TAGS, False)
    pref = hist_series(facts, ["PreferredStockValue"], False)
    if len(eps) < 3 or not eq:
        print(f"{t}: banco/aseguradora sin datos suficientes (años de beneficio por acción: {len(eps)}, años de patrimonio: {len(eq)})")
        return None
    ends = list(eps)
    if (date.today() - date.fromisoformat(ends[-1])).days > MAX_DATOS_DIAS:
        return None
    roes = []
    for e in ends[-5:]:
        q = pick(eq, e)
        if q is not None and e in ni and q - (pick(pref, e) or 0) > 0:
            roes.append(ni[e] / (q - (pick(pref, e) or 0)))
    if len(roes) < 3:
        return None
    roe = clamp(median(roes), 0.0, 0.25)
    k = ends[-1]
    q, s = pick(eq, k), shs.get(k)
    if q is None or not s:
        return None
    bvps = (q - (pick(pref, k) or 0)) / s
    if bvps <= 0 or roe <= TERMINAL:
        return None
    m = {"pb": bvps * (roe - TERMINAL) / (DISCOUNT - TERMINAL)}
    eps_use = mean(eps[x] for x in ends[-3:])
    if eps_use > 0:
        m["gnum"] = (22.5 * eps_use * bvps) ** 0.5
    while len(m) >= 2 and max(m.values()) > 3 * min(m.values()):
        m.pop(max(m, key=m.get))
    if len(m) < 2:
        return None
    rev = date.fromisoformat(f1 or TODAY) + timedelta(days=91)
    while rev <= date.today():
        rev += timedelta(days=91)
    chk = base_checks(eps, ni, shs)
    if est:
        chk = chk + [("warn", "Número de acciones estimado con datos de Polygon (la empresa tiene varias clases de acciones).")]
    return {"kind": "banco", "cyclical": False, "horizon": "largo", "review": rev.isoformat(),
            "review_reason": "próximos resultados trimestrales (fecha estimada)",
            "ratios": {"ROE medio (5 años)": f"{roe * 100:.1f} %", "Valor contable por acción": f"${bvps:.2f}"},
            "eps": round(eps[k], 2), "sh": round(s),
            "chk": [{"t": a, "x": c} for a, c in chk],
            **{a: round(c, 2) for a, c in m.items()}}


def asset_models(facts, hist, price):
    """Empresas con pérdidas o sin flujo de caja positivo (p. ej. Intel): no hay beneficio que descontar.
    Se valoran por sus activos (valor contable por acción x su P/B histórico) y por sus ventas (ventas por acción x su P/S histórico)."""
    shs, _ = annual(facts, SH_TAGS, "shares")
    eq = hist_series(facts, EQ_TAGS, False)
    rev = hist_series(facts, FLOW["Ingresos"], True)
    if not shs:
        return None
    ends = list(shs)
    last = ends[-1]
    if (date.today() - date.fromisoformat(last)).days > MAX_DATOS_DIAS:
        return None
    dates = [h[0] for h in hist]

    def px(e):
        i = bisect.bisect_right(dates, e) - 1
        return hist[i][4] if i >= 0 else None
    pbs, pss = [], []
    for e in ends[-8:]:
        s, p = shs[e], px(e)
        if not s or not p:
            continue
        q, r = pick(eq, e), rev.get(e)
        if q is not None and q > 0:
            pbs.append(p / (q / s))
        if r and r > 0:
            pss.append(p / (r / s))
    s = shs[last]
    q, r = pick(eq, last), rev.get(last)
    models, ratios = {}, {}
    if len(pbs) >= 4 and q is not None and q > 0:
        models["pb"] = clamp(median(pbs), 0.5, 4.0) * q / s
        ratios["Valor contable por acción"] = f"${q / s:.2f}"
    if len(pss) >= 4 and r and r > 0:
        models["ps"] = clamp(median(pss), 0.3, 8.0) * r / s
        ratios["Ventas por acción"] = f"${r / s:.2f}"
    models = {k: v for k, v in models.items() if v > 0}
    if len(models) < 2 or max(models.values()) > 3 * min(models.values()):
        return None
    iv = mean(models.values())
    if price > 0 and (iv / price > 20 or price / iv > 20):
        return None
    mg = (iv - price) / iv * 100
    ni, f1 = annual(facts, NI_TAGS, "USD")
    eps, f1 = annual(facts, EPS_TAGS, "USD/shares")
    rev_d = date.fromisoformat(f1 or TODAY) + timedelta(days=91)
    while rev_d <= date.today():
        rev_d += timedelta(days=91)
    item = {"kind": "activos", "cyclical": False, "horizon": "medio", "review": rev_d.isoformat(),
            "review_reason": "próximos resultados trimestrales (fecha estimada)", "ratios": ratios,
            "sh": round(s), "ult": last, **{k: round(v, 2) for k, v in models.items()}}
    if eps:
        item["eps"] = round(eps[list(eps)[-1]], 2)
        item["chk"] = [{"t": a, "x": b} for a, b in base_checks(eps, ni, shs)]
    else:
        item["chk"] = []
    item["chk"].append({"t": "warn", "x": "Sin beneficios ni flujo de caja positivos que descontar: se valora solo por sus activos y sus ventas."})
    return item, iv, mg


def judge(s):
    L, acc = [], [0, 0]

    def add(t, x):
        L.append({"t": t, "x": x})
        acc[0] += {"ok": 2, "warn": 1, "bad": 0}[t]
        acc[1] += 2

    def vals(k):
        return [x for x in s.get(k, []) if x is not None]

    ac, pc = vals("Activo corriente"), vals("Pasivo corriente")
    if ac and pc and pc[-1] > 0:
        r = ac[-1] / pc[-1]
        if r >= 1.5:
            add("ok", f"Puede pagar sus deudas a corto plazo con holgura: tiene ${r:.1f} por cada $1 que debe a menos de un año.")
        elif r >= .8:
            add("warn", f"Liquidez justa: tiene ${r:.2f} por cada $1 que debe a menos de un año.")
        else:
            add("bad", "Liquidez débil: lo que debe a menos de un año supera lo que puede convertir en dinero en ese plazo.")
    a, p = vals("Activos totales"), vals("Pasivos totales")
    if a and p and a[-1] > 0:
        r = p[-1] / a[-1]
        add("ok" if r <= .5 else "warn" if r <= .75 else "bad", f"Sus deudas equivalen al {r * 100:.0f} % de todo lo que posee.")
    v = vals("Ingresos")
    if len(v) >= 3 and v[0] > 0 and v[-1] > 0:
        g = (v[-1] / v[0]) ** (1 / (len(v) - 1)) - 1
        if g >= .05:
            add("ok", f"Vende cada vez más: las ventas crecen un {g * 100:.0f} % al año.")
        elif g >= 0:
            add("warn", f"Las ventas apenas crecen ({g * 100:.1f} % al año).")
        else:
            add("bad", f"Las ventas están cayendo ({abs(g) * 100:.1f} % al año).")
    n = vals("Beneficio neto")
    if n:
        if n[-1] <= 0:
            add("bad", "Ahora mismo pierde dinero.")
        elif len(n) > 1 and n[0] > 0 and n[-1] < n[0]:
            add("warn", f"Gana dinero, pero menos que hace {len(n) - 1} años.")
        else:
            add("ok", "Gana dinero y sus beneficios no han bajado.")
    f = vals("Flujo de caja libre")
    if f and n:
        if f[-1] > 0 and n[-1] > 0 and f[-1] >= .8 * n[-1]:
            add("ok", "Sus beneficios se convierten en dinero real en la caja.")
        elif f[-1] > 0:
            add("warn", "Genera caja, aunque menos de lo que gana sobre el papel.")
        else:
            add("bad", "Gasta más dinero del que genera.")
    e = vals("Patrimonio neto")
    if len(e) >= 3 and e[0] > 0:
        add("ok" if e[-1] > e[0] else "warn",
            "Su patrimonio crece: la empresa vale más para sus accionistas." if e[-1] > e[0]
            else "Su patrimonio ha bajado en estos años" + (" (algo habitual en empresas rentables que recompran muchas acciones)." if n and n[-1] > 0 else "."))
    if not acc[1]:
        return {"insights": L, "health": "Sin datos"}
    q = acc[0] / acc[1]
    return {"insights": L, "health": "Sólida" if q >= .75 else "Aceptable" if q >= .5 else "Frágil"}


# ---------- ESTADOS FINANCIEROS (hasta 10 años) ----------
# (nombre, etiquetas oficiales de la SEC, es flujo del año, unidad)
ST_IS = [("Ingresos", FLOW["Ingresos"], 1, "USD"),
         ("Coste de ventas", ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"], 1, "USD"),
         ("Beneficio bruto", ["GrossProfit"], 1, "USD"),
         ("Investigación y desarrollo", ["ResearchAndDevelopmentExpense"], 1, "USD"),
         ("Gastos comerciales y generales", ["SellingGeneralAndAdministrativeExpense"], 1, "USD"),
         ("Resultado operativo", ["OperatingIncomeLoss"], 1, "USD"),
         ("Gastos por intereses", ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"], 1, "USD"),
         ("Beneficio antes de impuestos", ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                                           "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"], 1, "USD"),
         ("Impuestos", ["IncomeTaxExpenseBenefit"], 1, "USD"),
         ("Beneficio neto", ["NetIncomeLoss"], 1, "USD"),
         ("Beneficio por acción", ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic"], 1, "USD/shares"),
         ("Acciones (millones)", ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic"], 1, "shares")]
ST_BS = [("Caja", BAL["Caja"], 0, "USD"),
         ("Inversiones a corto plazo", ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"], 0, "USD"),
         ("Cuentas por cobrar", ["AccountsReceivableNetCurrent"], 0, "USD"),
         ("Inventarios", ["InventoryNet"], 0, "USD"),
         ("Activo corriente", BAL["Activo corriente"], 0, "USD"),
         ("Inmovilizado material", ["PropertyPlantAndEquipmentNet"], 0, "USD"),
         ("Fondo de comercio", ["Goodwill"], 0, "USD"),
         ("Activos totales", BAL["Activos totales"], 0, "USD"),
         ("Cuentas por pagar", ["AccountsPayableCurrent"], 0, "USD"),
         ("Deuda a corto plazo", ["DebtCurrent", "LongTermDebtCurrent", "ShortTermBorrowings"], 0, "USD"),
         ("Pasivo corriente", BAL["Pasivo corriente"], 0, "USD"),
         ("Deuda a largo plazo", BAL["Deuda a largo plazo"], 0, "USD"),
         ("Pasivos totales", BAL["Pasivos totales"], 0, "USD"),
         ("Patrimonio neto", BAL["Patrimonio neto"], 0, "USD"),
         ("Activo no corriente", ["AssetsNoncurrent"], 0, "USD"),
         ("Otros activos corrientes", ["OtherAssetsCurrent"], 0, "USD"),
         ("Activos por derecho de uso", ["OperatingLeaseRightOfUseAsset"], 0, "USD"),
         ("Activos intangibles", ["IntangibleAssetsNetExcludingGoodwill"], 0, "USD"),
         ("Otros activos no corrientes", ["OtherAssetsNoncurrent"], 0, "USD"),
         ("Ingresos diferidos", ["ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"], 0, "USD"),
         ("Arrendamientos a corto plazo", ["OperatingLeaseLiabilityCurrent"], 0, "USD"),
         ("Arrendamientos a largo plazo", ["OperatingLeaseLiabilityNoncurrent"], 0, "USD"),
         ("Impuestos diferidos", ["DeferredIncomeTaxLiabilitiesNet", "DeferredTaxLiabilitiesNoncurrent"], 0, "USD"),
         ("Otros pasivos corrientes", ["OtherLiabilitiesCurrent"], 0, "USD"),
         ("Otros pasivos no corrientes", ["OtherLiabilitiesNoncurrent"], 0, "USD"),
         ("Pasivo no corriente", ["LiabilitiesNoncurrent"], 0, "USD"),
         ("Patrimonio total", ["StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"], 0, "USD"),
         ("Intereses minoritarios", ["MinorityInterest"], 0, "USD")]
ST_CF = [("Flujo de caja operativo", ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], 1, "USD"),
         ("Inversión en activos (capex)", ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"], 1, "USD"),
         ("Flujo de inversión", ["NetCashProvidedByUsedInInvestingActivities", "NetCashProvidedByUsedInInvestingActivitiesContinuingOperations"], 1, "USD"),
         ("Dividendos pagados", ["PaymentsOfDividends", "PaymentsOfDividendsCommonStock"], 1, "USD"),
         ("Recompra de acciones", ["PaymentsForRepurchaseOfCommonStock"], 1, "USD"),
         ("Flujo de financiación", ["NetCashProvidedByUsedInFinancingActivities", "NetCashProvidedByUsedInFinancingActivitiesContinuingOperations"], 1, "USD")]


def last_report(facts):
    """Último informe anual presentado a la SEC (10-K; 20-F o 40-F en empresas extranjeras)."""
    best = None
    for tag in ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "Assets", "NetIncomeLoss"):
        for rows in facts.get("us-gaap", {}).get(tag, {}).get("units", {}).values():
            for r in rows:
                if r.get("form") in ANNUAL_FORMS and r.get("accn") and (r.get("fp") == "FY" or "start" not in r):
                    k = (r.get("filed", ""), r.get("end", ""))   # el informe más reciente y, dentro de él, el ejercicio más reciente (trae también años anteriores)
                    if best is None or k > (best["filed"], best["end"]):
                        best = {"acc": r["accn"], "form": r["form"], "filed": r.get("filed", ""), "end": r.get("end", "")}
    return best


def report_for(facts, end):
    """El informe anual (10-K, 20-F o 40-F) en el que se presentó el balance de ese cierre: el original, el primero."""
    best = None
    e = date.fromisoformat(end)
    for rows in facts.get("us-gaap", {}).get("Assets", {}).get("units", {}).values():
        for r in rows:
            if r.get("form") in ANNUAL_FORMS and "start" not in r and r.get("accn") and abs((date.fromisoformat(r["end"]) - e).days) <= 10:
                k = (r.get("filed", ""), r["end"])
                if best is None or k < (best["filed"], best["end"]):
                    best = {"acc": r["accn"], "form": r["form"], "filed": r.get("filed", ""), "end": end}
    return best


def statements(facts, cik=None):
    """Cuenta de resultados, balance y flujo de caja de los últimos 10 años (millones de $; por acción en $)."""
    cache = {}

    def ser(row):
        name, tags, flow, unit = row
        d = hist_series(facts, tags, bool(flow), unit)
        return name, d

    all_rows = {}
    for grp in (ST_IS, ST_BS, ST_CF):
        for row in grp:
            nm, d = ser(row)
            all_rows[nm] = d
    # un año = un cierre de ejercicio. Se toman los cierres del balance (todas las empresas lo publican y siempre llega
    # hasta el último informe); si hay pocos, los de ingresos. Se alinean los datos que cierran a menos de 10 días.
    base = all_rows.get("Activos totales") or {}
    if len(base) < 3:
        base = all_rows["Ingresos"] or {}
    if len(base) < 3:
        return None
    cierres = []
    for e in base:
        if cierres and (date.fromisoformat(e) - date.fromisoformat(cierres[-1])).days <= 10:
            cierres[-1] = e
        else:
            cierres.append(e)
    ends = cierres[-10:]
    out = {"y": [e[:4] for e in ends], "e": ends}
    try:
        src = report_for(facts, ends[-1]) or last_report(facts)   # el enlace es siempre el informe del último año de la tabla
        if src and cik:
            out["src"], out["cik"] = src, int(cik)
    except Exception:
        pass
    for key, grp in (("is", ST_IS), ("bs", ST_BS), ("cf", ST_CF)):
        rows = {}
        for nm, tags, flow, unit in grp:
            d = all_rows[nm]
            vals = [pick(d, e) for e in ends]
            if all(v is None for v in vals):
                continue
            if unit == "USD/shares":
                rows[nm] = [None if v is None else round(v, 2) for v in vals]
            else:
                rows[nm] = [None if v is None else round(v / 1e6, 1 if unit == "shares" else 0) for v in vals]
        out[key] = rows
    # partidas que se calculan: flujo de caja libre
    if "Flujo de caja operativo" in out["cf"]:
        f = out["cf"]["Flujo de caja operativo"]
        c = out["cf"].get("Inversión en activos (capex)", [None] * len(f))
        out["cf"]["Flujo de caja libre"] = [None if a is None else round(a - abs(b or 0)) for a, b in zip(f, c)]
    return out


def fundamentals(facts, cik=None):
    raw = {k: hist_series(facts, v, k in FLOW) for k, v in {**BAL, **FLOW}.items()}
    cfo = hist_series(facts, ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], True)
    cap = hist_series(facts, ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"], True)
    raw["Flujo de caja libre"] = {k: cfo[k] - abs(pick(cap, k) or 0) for k in cfo}
    if not raw["Pasivos totales"]:
        tot = hist_series(facts, ["LiabilitiesAndStockholdersEquity"], False)
        raw["Pasivos totales"] = {k: tot[k] - pick(raw["Patrimonio neto"], k) for k in tot if pick(raw["Patrimonio neto"], k) is not None}
    base = raw["Activos totales"] or raw["Ingresos"]
    if len(base) < 3:
        return None
    ends = list(base)[-5:]
    series = {}
    for k in HINTS:
        vals = [pick(raw[k], e) for e in ends]
        if any(x is not None for x in vals):
            series[k] = [None if x is None else round(x / 1e6) for x in vals]
    res = {"years": [e[:4] for e in ends], "series": series, "hints": {k: HINTS[k] for k in series}, **judge(series)}
    try:
        st = statements(facts, cik)
        if st:
            res["st"] = st
    except Exception as e:
        print(f"  estados financieros: error ({e})")
    return res


# ---------- TELEGRAM ----------
from mensajes import build_main  # noqa: E402


def telegram(text):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print("Telegram no configurado: se omite el aviso.")
        return
    if len(text) > 4000:  # el límite de Telegram es 4096; se corta siempre por líneas completas
        text = text[:3990].rsplit("\n", 1)[0]
    body = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=body), timeout=30)
    except urllib.error.HTTPError as e:
        print(f"Telegram rechazó el mensaje (código {e.code}): {e.read()[:300]!r}")
    except Exception as e:
        print(f"Telegram no respondió: {e}")


def main():
    DATA.mkdir(exist_ok=True)
    HIST.mkdir(exist_ok=True)
    FUND.mkdir(exist_ok=True)
    uni = read_universe()
    cik = {}
    try:
        for v in json.loads(get("https://www.sec.gov/files/company_tickers.json", {"User-Agent": SEC_UA})).values():
            cik[v["ticker"].upper()] = (v["cik_str"], v["title"])
    except Exception as e:
        print("No se pudo leer la lista de empresas de la SEC:", e)

    market, items, hists = {}, {}, {}
    for u in uni:
        t = u["t"]
        got = prices(t)
        if not got:
            print(f"{t}: sin precios, se omite")
            continue
        rows, long_rows = got
        last = rows[-1]
        market[t] = {"c": round(last[4], 2), "o": round(last[1], 2), "h": round(last[2], 2), "l": round(last[3], 2), "v": int(last[5]), "type": u["type"], "d": last[0]}
        if len(rows) > 1:
            market[t]["p"] = round(rows[-2][4], 2)  # cierre anterior, para la variación del día
        hists[t] = downsample(long_rows)
        entry = {"type": u["type"], "name": cik.get(t.replace(".", "-"), (0, t))[1].title()}
        items[t] = entry
        if u["type"] == "ACCIONES" and t.replace(".", "-") in cik:
            try:
                n = cik[t.replace(".", "-")][0]
                facts = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(n):010d}.json", {"User-Agent": SEC_UA}, 60))["facts"]
                facts = merge_predecessor(t, n, facts)
                sic = get_sic(n)
                if sic is None:
                    print(f"{t}: sin valorar (no se pudo confirmar su sector)")
                    continue
                entry["sic"] = sic
                if is_finance_sic(sic) or is_investment_company(facts):
                    entry["kind"] = "financiera"
                    bm = None
                    if bank_sic(sic) and not is_investment_company(facts):
                        try:
                            bm = bank_models(normalize_facts(facts), t)
                        except Exception as e:
                            print(f"{t}: error en la valoración de banco/aseguradora ({e})")
                    if bm:
                        nums = [bm[k] for k in ("pb", "gnum") if k in bm]
                        iv = sum(nums) / len(nums)
                        entry.update(bm)
                        entry["_iv"], entry["_mg"] = iv, (iv - last[4]) / iv * 100
                        print(f"{t}: valorada como banco/aseguradora.")
                    else:
                        print(f"{t}: sin valorar (banco, aseguradora, fondo o inmobiliaria: necesitan otro método)")
                    continue
                facts = normalize_facts(facts)
                try:
                    fd = fundamentals(facts, n)
                    if fd:
                        (FUND / f"{t}.json").write_text(json.dumps(fd, ensure_ascii=False), encoding="utf-8")
                        entry["health"] = fd["health"]
                except Exception as e:
                    print(f"{t}: error en cuentas ({e})")
                res = value_stock(t, u["cyc"], facts, long_rows, last[4])
                time.sleep(0.2)
                if isinstance(res, tuple):
                    item, iv, mg = res
                    entry.update(item)
                    entry["_iv"], entry["_mg"] = iv, mg
                else:
                    print(f"{t}: sin valorar ({res})")
            except Exception as e:
                print(f"{t}: error de valoración ({e})")

    if not market:
        print("No se obtuvo ningún precio. No se modifica nada.")
        sys.exit(1)

    (DATA / "market-data.json").write_text(json.dumps(market), encoding="utf-8")
    for t, h in hists.items():
        (HIST / f"{t}.json").write_text(json.dumps(h), encoding="utf-8")

    buys = []
    for t, e in items.items():
        iv, mg = e.pop("_iv", None), e.pop("_mg", None)
        if iv is not None:
            fiab, warns, n = finalize(e, market[t]["c"], mg)
            e["fiab"], e["checks"], e["nchk"] = fiab, warns, n
            e.pop("chk", None)
            if verdict(mg, e.get("health"), fiab) == "COMPRAR":
                buys.append((mg, t, e, iv))
    buys.sort(key=lambda x: rank(x[0], x[2].get("health"), x[2].get("cyclical"), spread(x[2]), x[2].get("fiab")), reverse=True)
    (DATA / "valuations.json").write_text(json.dumps({"updated": TODAY, "items": items}, ensure_ascii=False), encoding="utf-8")

    # Historial de señales: solo se añaden filas nuevas, nunca se editan
    sp = DATA / "signals.json"
    sig = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else []
    recent = {s["ticker"] for s in sig if s["date"] >= (date.today() - timedelta(days=90)).isoformat()}
    spy = market.get("SPY", {}).get("c")
    new = []
    for mg, t, e, iv in buys:
        if t not in recent:
            row = {"date": TODAY, "ticker": t, "verdict": "COMPRAR", "price": market[t]["c"]}
            if spy:
                row["spy"] = spy
            sig.append(row)
            new.append(t)
    sp.write_text(json.dumps(sig, ensure_ascii=False, indent=1), encoding="utf-8")

    # Aviso diario
    telegram(build_main(buys, new, market, sig, TODAY))
    print(f"Listo: {len(market)} activos, {len(buys)} oportunidades.")


if __name__ == "__main__":
    main()
