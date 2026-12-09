# -*- coding: utf-8 -*-
"""La Mesa de las Leyendas / The Legends Table: reglas transparentes (solo biblioteca estándar).

Cada uno de los 13 métodos es un conjunto de reglas escritas por nosotros a partir de lo que sus autores
publicaron (libros, cartas, artículos). NO son los inversores ni hablan por ellos: es nuestra lectura de
sus métodos. Los veredictos salen SIEMPRE de reglas deterministas aplicadas a datos reales:
  FOR / WAIT / AGAINST  (ES: A FAVOR / ESPERAR / EN CONTRA).
Si falta un dato, el método dice «WAIT · insufficient data»; nunca se inventa una cifra.
No es asesoramiento financiero.
"""
import math
import re
import statistics
from datetime import date, timedelta

FOR, WAIT, AGAINST = "FOR", "WAIT", "AGAINST"

# ----------------------------------------------------------------------------------------- formato
def fnum(x, kind, dec, lg):
    """Formatea un número para EN (1,234.5) o ES (1.234,5)."""
    if x is None:
        return "n/a"
    if kind == "%":
        s, suf = f"{x * 100:,.{dec}f}", (" %" if lg == "es" else "%")
    elif kind == "$":
        s = f"{x:,.{dec}f}"
        s = s.replace(",", "X").replace(".", ",").replace("X", ".") if lg == "es" else s
        return (s + " $") if lg == "es" else ("$" + s)
    elif kind == "x":
        s, suf = f"{x:,.{dec}f}", "x"
    elif kind == "M":                      # millones de dólares
        s, suf = f"{x:,.{dec}f}", ""
        s = s.replace(",", "X").replace(".", ",").replace("X", ".") if lg == "es" else s
        return ("$" + s + "M") if lg == "en" else (s + " M$")
    else:
        s, suf = f"{x:,.{dec}f}", ""
    if lg == "es":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return s + suf


_PH = re.compile(r"\{(\w+)(?:\|([%$xM]?)(\d))?\}")


def render(tpl, d, lg):
    def rep(m):
        k, kind, dec = m.group(1), m.group(2) or "", int(m.group(3) or 0)
        v = d.get(k)
        if isinstance(v, str):
            return v
        return fnum(v, kind, dec, lg)
    return _PH.sub(rep, tpl)


# ----------------------------------------------------------------------------------------- utilidades de series
def val(a, i):
    try:
        v = a[i]
    except (TypeError, IndexError):
        return None
    return None if v is None else float(v)


def last_n(a, k):
    """Últimos k valores (con None donde falten) o None si la serie no existe."""
    if not a:
        return None
    return list(a[-k:])


def cagr(a, k):
    """Crecimiento anual compuesto de los últimos k años (solo si ambos extremos son > 0)."""
    x, y = val(a, -1), val(a, -1 - k)
    if x is None or y is None or x <= 0 or y <= 0:
        return None
    return (x / y) ** (1.0 / k) - 1


def safe_div(a, b):
    if a is None or b is None or b == 0:
        return None
    return a / b


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def px_on(hist, iso):
    """Último cierre en o antes de la fecha dada (hist = [[fecha, cierre], ...] ordenado)."""
    best = None
    for dte, px in hist:
        if dte <= iso:
            best = (dte, px)
        else:
            break
    return best


def shift_days(iso, days):
    return (date.fromisoformat(iso) - timedelta(days=days)).isoformat()


# ----------------------------------------------------------------------------------------- fuentes y datos
def sec_urls(st):
    src = (st or {}).get("src") or {}
    cik = (st or {}).get("cik")
    if not src.get("acc") or not cik:
        return None, None
    acc = str(src["acc"]).replace("-", "")
    return (f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/",
            f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json")


class Facts:
    """Registro de cada número usado: valor, unidad, periodo y fuente (para el informe)."""

    def __init__(self, src_of):
        self.rows, self.src_of = {}, src_of

    def add(self, key, en, es, v, kind, dec, period, src, note=None):
        self.rows[key] = {"key": key, "en": en, "es": es, "v": v, "kind": kind, "dec": dec,
                          "period": period, "src": src, "note": note}
        return v

    def out(self):
        return list(self.rows.values())


def build_ctx(t, fund, val_item, mkt, hist, spy):
    """Reúne los datos de un valor. Devuelve (ctx, motivo_de_fallo)."""
    st = (fund or {}).get("st")
    if not st or not st.get("is") or not st.get("bs"):
        return None, "no SEC annual statements in the site data"
    if not mkt or not mkt.get("c"):
        return None, "no price"
    y, e = st["y"], st["e"]
    n = len(y)
    if n < 4:
        return None, "fewer than 4 fiscal years"
    I, B, C = st["is"], st.get("bs", {}), st.get("cf", {})

    def g(grp, name):
        a = grp.get(name)
        return list(a) if a else [None] * n

    rev, cogs, gp = g(I, "Ingresos"), g(I, "Coste de ventas"), g(I, "Beneficio bruto")
    if not any(x is not None for x in gp):
        gp = [None if (r is None or c is None) else r - c for r, c in zip(rev, cogs)]
    opinc, pretax, tax = g(I, "Resultado operativo"), g(I, "Beneficio antes de impuestos"), g(I, "Impuestos")
    ebit_proxy = False
    if opinc[-1] is None and pretax[-1] is not None:
        opinc, ebit_proxy = list(pretax), True
    ni, eps, shs, rd = g(I, "Beneficio neto"), g(I, "Beneficio por acción"), g(I, "Acciones (millones)"), g(I, "Investigación y desarrollo")
    cash0, inv = g(B, "Caja"), g(B, "Inversiones a corto plazo")
    cash = [None if c is None else c + (i or 0) for c, i in zip(cash0, inv)]
    ac, pc, ta, eq = g(B, "Activo corriente"), g(B, "Pasivo corriente"), g(B, "Activos totales"), g(B, "Patrimonio neto")
    ltd, std, ppe = g(B, "Deuda a largo plazo"), g(B, "Deuda a corto plazo"), g(B, "Inmovilizado material")
    cfo, capex, fcf, div = g(C, "Flujo de caja operativo"), g(C, "Inversión en activos (capex)"), g(C, "Flujo de caja libre"), g(C, "Dividendos pagados")
    debt = [None if l is None else l + (s or 0) for l, s in zip(ltd, std)]

    c = {"t": t, "y": y, "e": e, "n": n, "rev": rev, "cogs": cogs, "gp": gp, "opinc": opinc, "pretax": pretax, "tax": tax,
         "ni": ni, "eps": eps, "shs": shs, "rd": rd, "cash": cash, "ac": ac, "pc": pc, "ta": ta, "eq": eq, "ltd": ltd,
         "std": std, "debt": debt, "ppe": ppe, "cfo": cfo, "capex": capex, "fcf": fcf, "div": div,
         "ebit_proxy": ebit_proxy, "hist": hist or [], "spy": spy or [], "val": val_item or {}, "mkt": mkt, "st": st,
         "sic": (val_item or {}).get("sic"), "name": (val_item or {}).get("name") or t}
    return c, None


def derive(c, facts):
    """Calcula las cifras que usan los métodos. Todo lo que no se puede calcular queda en None."""
    d = {}
    n, y = c["n"], c["y"]
    fy = f"FY{y[-1]}"
    fy5 = f"FY{y[-5]}–FY{y[-1]}" if n >= 5 else f"FY{y[0]}–FY{y[-1]}"
    P, pdate = c["mkt"]["c"], c["mkt"].get("d", "")
    V = c["val"]
    A = facts.add
    d["price"] = A("price", "Share price (last close)", "Precio (último cierre)", P, "$", 2, pdate, "S2")
    sh = val(c["shs"], -1)
    d["shs"] = sh
    mcap = P * sh * 1e6 if sh else None          # dólares
    d["mcap_m"] = None if mcap is None else mcap / 1e6
    if sh:
        A("shs", "Diluted weighted shares (millions)", "Acciones diluidas medias (millones)", sh, "n", 1, fy, "S1")
        A("mcap", "Market value = price x shares (USD millions)", "Valor de mercado = precio x acciones (M$)", d["mcap_m"], "n", 0, pdate, "S2")
    eps = val(c["eps"], -1)
    d["eps"] = A("eps", "Diluted EPS", "BPA diluido", eps, "$", 2, fy, "S1") if eps is not None else None
    d["pe"] = P / eps if eps and eps > 0 else None
    if d["pe"]:
        A("pe", "P/E = price / EPS", "PER = precio / BPA", d["pe"], "x", 1, f"{pdate} / {fy}", "S1+S2")
    eq, ta = val(c["eq"], -1), val(c["ta"], -1)
    d["bvps"] = eq / sh if (eq is not None and sh and eq > 0) else None
    if d["bvps"]:
        A("bvps", "Book value per share", "Valor contable por acción", d["bvps"], "$", 2, fy, "S1")
    d["pb"] = P / d["bvps"] if d["bvps"] else None
    if d["pb"]:
        A("pb", "P/B = price / book value per share", "P/VC = precio / valor contable por acción", d["pb"], "x", 2, f"{pdate} / {fy}", "S1+S2")
    d["gnum"] = math.sqrt(22.5 * eps * d["bvps"]) if (eps and eps > 0 and d["bvps"]) else None
    if d["gnum"]:
        A("gnum", "Graham number = sqrt(22.5 x EPS x book/share)", "Número de Graham = raíz(22,5 x BPA x valor contable/acción)", d["gnum"], "$", 2, fy, "S1")
    d["cr"] = safe_div(val(c["ac"], -1), val(c["pc"], -1))
    if d["cr"] is not None:
        A("cr", "Current ratio (current assets / current liabilities)", "Ratio de liquidez (activo corriente / pasivo corriente)", d["cr"], "x", 2, fy, "S1")

    # crecimiento
    for k in (3, 5):
        d[f"eps_cagr{k}"] = cagr(c["eps"], k) if n > k else None
    d["eps_g"] = d["eps_cagr5"] if d["eps_cagr5"] is not None else d["eps_cagr3"]
    d["eps_g_years"] = 5 if d["eps_cagr5"] is not None else (3 if d["eps_cagr3"] is not None else None)
    if d["eps_g"] is not None:
        A("eps_g", f"EPS growth per year ({d['eps_g_years']}-year CAGR)", f"Crecimiento anual del BPA (media compuesta {d['eps_g_years']} años)", d["eps_g"], "%", 1, f"FY{y[-1 - d['eps_g_years']]}–{fy}", "S1")
    d["eps_yoy"] = None
    a, b = val(c["eps"], -1), val(c["eps"], -2)
    if a is not None and b is not None and b > 0:
        d["eps_yoy"] = a / b - 1
        A("eps_yoy", "EPS growth, latest year", "Crecimiento del BPA, último año", d["eps_yoy"], "%", 1, f"FY{y[-2]}–{fy}", "S1")
    d["rev_cagr5"] = cagr(c["rev"], 5) if n > 5 else (cagr(c["rev"], n - 1) if n > 3 else None)
    d["rev_g_years"] = 5 if n > 5 else n - 1
    if d["rev_cagr5"] is not None:
        A("rev_g", f"Revenue growth per year ({d['rev_g_years']}-year CAGR)", f"Crecimiento anual de ingresos ({d['rev_g_years']} años)", d["rev_cagr5"], "%", 1, fy5, "S1")
    rv = c["rev"][-6:]
    d["rev_up_years"] = sum(1 for i in range(1, len(rv)) if rv[i] is not None and rv[i - 1] is not None and rv[i] > rv[i - 1]) if len(rv) >= 5 else None
    d["rev_up_of"] = len(rv) - 1

    # rentabilidad
    k5 = min(5, n)
    ni5, eq5 = c["ni"][-k5:], c["eq"][-k5:]
    d["ni_pos"] = sum(1 for x in ni5 if x is not None and x > 0) if all(x is not None for x in ni5) else None
    d["k5"] = k5
    roe = [safe_div(a, b) if (b is not None and b > 0) else None for a, b in zip(ni5, eq5)]
    d["roe_list"] = roe
    d["roe_ok"] = sum(1 for r in roe if r is not None and r >= 0.15) if sum(1 for r in roe if r is not None) >= 3 else None
    d["roe_last"] = roe[-1] if roe else None
    if d["roe_last"] is not None:
        A("roe", "Return on equity (net income / equity)", "Rentabilidad sobre patrimonio (beneficio neto / patrimonio)", d["roe_last"], "%", 1, fy, "S1")
    d["ltd_ni"] = None
    ltd, ni_l = val(c["ltd"], -1), val(c["ni"], -1)
    if ltd is not None and ni_l is not None and ni_l > 0:
        d["ltd_ni"] = ltd / ni_l
        A("ltd_ni", "Long-term debt / net income (years to repay)", "Deuda a largo plazo / beneficio neto (años para devolverla)", d["ltd_ni"], "x", 1, fy, "S1")
    d["de"] = safe_div(val(c["debt"], -1), eq) if (eq is not None and eq > 0) else None
    if d["de"] is not None:
        A("de", "Total debt / equity", "Deuda total / patrimonio", d["de"], "x", 2, fy, "S1")
    # ROIC
    roic = []
    for i in range(n - k5, n):
        eb, pt, tx = c["opinc"][i], c["pretax"][i], c["tax"][i]
        eqi, dbi, chi = c["eq"][i], c["debt"][i], c["cash"][i]
        if eb is None or eqi is None or dbi is None or chi is None:
            roic.append(None)
            continue
        rate = (tx / pt) if (pt and pt > 0 and tx is not None) else 0.21
        rate = min(max(rate, 0.0), 0.35)
        ic = eqi + dbi - chi
        roic.append(eb * (1 - rate) / ic if ic > 0 else None)
    d["roic_list"] = roic
    okr = [r for r in roic if r is not None]
    d["roic_n"] = len(okr)
    d["roic_avg"] = sum(okr) / len(okr) if len(okr) >= 3 else None
    d["roic_hi"] = sum(1 for r in okr if r >= 0.12) if len(okr) >= 3 else None
    d["roic_last"] = roic[-1] if roic else None
    if d["roic_avg"] is not None:
        A("roic_avg", "ROIC, average (EBIT x (1-tax) / (equity + debt - cash))", "ROIC medio (EBIT x (1-impuestos) / (patrimonio + deuda - caja))", d["roic_avg"], "%", 1, fy5, "S1",
          "EBIT proxied by pre-tax income" if c["ebit_proxy"] else None)
    # márgenes
    gm = [safe_div(a, b) for a, b in zip(c["gp"][-k5:], c["rev"][-k5:])]
    om = [safe_div(a, b) for a, b in zip(c["opinc"][-k5:], c["rev"][-k5:])]
    d["gm_list"], d["om_list"] = gm, om
    d["gm"] = gm[-1] if gm and gm[-1] is not None else None
    d["om"] = om[-1] if om and om[-1] is not None else None
    omv = [x for x in om if x is not None]
    d["om_std"] = statistics.pstdev(omv) if len(omv) >= 4 else None
    d["om_trend"] = (om[-1] - om[0]) if (len(omv) >= 4 and om[0] is not None and om[-1] is not None) else None
    if d["gm"] is not None:
        A("gm", "Gross margin", "Margen bruto", d["gm"], "%", 1, fy, "S1")
    if d["om"] is not None:
        A("om", "Operating margin", "Margen operativo", d["om"], "%", 1, fy, "S1", "pre-tax income used as EBIT proxy" if c["ebit_proxy"] else None)
    if d["om_std"] is not None:
        A("om_std", "Operating margin, spread over 5 years (std. dev.)", "Margen operativo, dispersión en 5 años (desv. típica)", d["om_std"], "%", 1, fy5, "S1")
    rdv, rv0 = val(c["rd"], -1), val(c["rev"], -1)
    d["rd_pct"] = safe_div(rdv, rv0) if rdv is not None else None
    # caja
    f5 = c["fcf"][-k5:]
    d["fcf_pos"] = sum(1 for x in f5 if x is not None and x > 0) if all(x is not None for x in f5) else None
    d["fcf"] = val(c["fcf"], -1)
    d["fcf_ni"] = safe_div(d["fcf"], ni_l) if (ni_l and ni_l > 0) else None
    d["fcf_yield"] = d["fcf"] / d["mcap_m"] if (d["fcf"] is not None and d["mcap_m"]) else None
    d["fcf_m"] = safe_div(d["fcf"], rv0)
    if d["fcf"] is not None:
        A("fcf", "Free cash flow (operating cash flow - capex), USD millions", "Flujo de caja libre (operativo - inversión), M$", d["fcf"], "n", 0, fy, "S1")
    if d["fcf_yield"] is not None:
        A("fcf_yield", "Free-cash-flow yield (FCF / market value)", "Rentabilidad por caja libre (FCF / valor de mercado)", d["fcf_yield"], "%", 1, f"{fy} / {pdate}", "S1+S2")
    dv = val(c["div"], -1)
    d["div_yield"] = (abs(dv) / d["mcap_m"]) if (dv is not None and d["mcap_m"]) else None
    d["div_years"] = None
    dl = c["div"][-k5:]
    if all(x is not None for x in dl):
        d["div_years"] = sum(1 for x in dl if abs(x) > 0)
    # Greenblatt
    ebit, debt, cash = val(c["opinc"], -1), val(c["debt"], -1), val(c["cash"], -1)
    d["ebit"] = ebit
    ev = (d["mcap_m"] + debt - cash) if (d["mcap_m"] is not None and debt is not None and cash is not None) else None
    d["ev"] = ev
    d["ey"] = ebit / ev if (ebit is not None and ev and ev > 0) else None
    acc, pcc, std_, ppe = val(c["ac"], -1), val(c["pc"], -1), val(c["std"], -1) or 0.0, val(c["ppe"], -1)
    d["roc"] = None
    if None not in (acc, pcc, ebit, ppe, cash):
        nwc = (acc - cash) - (pcc - std_)
        cap = max(nwc, 0.0) + ppe        # capital tangible: circulante operativo (mínimo 0) + inmovilizado
        if cap > 0.02 * (rv0 or 0) and cap > 0:
            d["roc"] = ebit / cap
    if d["ey"] is not None:
        A("ey", "Earnings yield = EBIT / enterprise value", "Rentabilidad del beneficio = EBIT / valor de la empresa", d["ey"], "%", 1, f"{fy} / {pdate}", "S1+S2", "pre-tax income used as EBIT proxy" if c["ebit_proxy"] else None)
    if d["roc"] is not None:
        A("roc", "Return on capital = EBIT / (net working capital + net fixed assets)", "Rentabilidad del capital = EBIT / (circulante neto + inmovilizado)", d["roc"], "%", 0, fy, "S1")
    # Templeton: PER histórico propio
    pes = []
    for i in range(n - 1):
        ep = val(c["eps"], i)
        px = px_on(c["hist"], c["e"][i]) if c["hist"] else None
        if ep and ep > 0 and px and px[0] >= shift_days(c["e"][i], 20):
            pes.append(px[1] / ep)
    d["pe_hist_n"] = len(pes)
    d["pe_hist"] = med(pes) if len(pes) >= 5 else None
    d["pe_vs_hist"] = (d["pe"] / d["pe_hist"]) if (d["pe"] and d["pe_hist"]) else None
    if d["pe_hist"] is not None:
        A("pe_hist", f"Own median P/E at past fiscal year-ends ({len(pes)} years)", f"PER mediano propio en cierres de años pasados ({len(pes)} años)", d["pe_hist"], "x", 1, f"FY{y[0]}–FY{y[-2]}", "S1+S3")
    # precio y mercado
    h, spy = c["hist"], c["spy"]
    d["ret12"] = d["dd52"] = d["cagr5_px"] = None
    if h and pdate:
        lastd = h[-1][0]
        fresh = lastd >= shift_days(pdate, 6)
        if fresh:
            hi = max(px for dte, px in h if dte >= shift_days(lastd, 365))
            d["dd52"] = P / hi - 1 if hi else None          # distancia al máximo de 52 semanas (<=0)
            old = px_on(h, shift_days(lastd, 365))
            if old and old[0] >= shift_days(lastd, 380):
                d["ret12"] = h[-1][1] / old[1] - 1
            old5 = px_on(h, shift_days(lastd, 5 * 365))
            if old5 and old5[0] >= shift_days(lastd, 5 * 365 + 20):
                d["cagr5_px"] = (h[-1][1] / old5[1]) ** (1 / 5) - 1
    d["spy12"] = d["spy5"] = d["spy_up"] = None
    if spy:
        lastd = spy[-1][0]
        old = px_on(spy, shift_days(lastd, 365))
        if old and old[0] >= shift_days(lastd, 380):
            d["spy12"] = spy[-1][1] / old[1] - 1
        old5 = px_on(spy, shift_days(lastd, 5 * 365))
        if old5 and old5[0] >= shift_days(lastd, 5 * 365 + 20):
            d["spy5"] = (spy[-1][1] / old5[1]) ** (1 / 5) - 1
        w = [px for dte, px in spy if dte >= shift_days(lastd, 290)]
        if len(w) >= 190:
            d["spy_ma"] = sum(w[-200:]) / len(w[-200:])
            d["spy_last"] = spy[-1][1]
            d["spy_up"] = spy[-1][1] > d["spy_ma"]
        d["spy_date"] = lastd
    if d["ret12"] is not None:
        A("ret12", "Share price change, last 12 months", "Variación del precio, últimos 12 meses", d["ret12"], "%", 1, f"to {h[-1][0]}", "S3")
    if d["spy12"] is not None:
        A("spy12", "S&P 500 (SPY) change, last 12 months", "Variación del S&P 500 (SPY), últimos 12 meses", d["spy12"], "%", 1, f"to {d['spy_date']}", "S3")
    if d["dd52"] is not None:
        A("dd52", "Distance from the 52-week high", "Distancia al máximo de 52 semanas", d["dd52"], "%", 1, pdate, "S3")
    if d["cagr5_px"] is not None:
        A("cagr5_px", "Share price change per year, 5 years (price only, no dividends)", "Variación anual del precio, 5 años (solo precio, sin dividendos)", d["cagr5_px"], "%", 1, "5y to " + h[-1][0], "S3")
    if d["spy5"] is not None:
        A("spy5", "S&P 500 (SPY) change per year, 5 years (price only)", "Variación anual del S&P 500 (SPY), 5 años (solo precio)", d["spy5"], "%", 1, "5y to " + d["spy_date"], "S3")
    if d.get("spy_up") is not None:
        A("spy_ma", "S&P 500 (SPY) vs its 200-day average", "S&P 500 (SPY) frente a su media de 200 sesiones", d["spy_last"] / d["spy_ma"] - 1, "%", 1, d["spy_date"], "S3")
    # acciones en circulación (dilución)
    s3 = val(c["shs"], -4) if n >= 4 else None
    d["sh_chg3"] = (sh / s3 - 1) if (sh and s3) else None
    # valor intrínseco del sitio
    V = c["val"]
    ms = [V.get(k) for k in ("dcf", "graham", "multiples", "pb", "gnum", "ps")]
    ms = [x for x in ms if isinstance(x, (int, float)) and x > 0]
    d["iv"] = None if (V.get("assess") or not ms) else sum(ms) / len(ms)
    d["iv_n"] = len(ms)
    d["dcf"] = V.get("dcf") if isinstance(V.get("dcf"), (int, float)) and V.get("dcf") > 0 else None
    esc = V.get("esc")
    d["bear"] = esc[0] if (isinstance(esc, list) and esc and isinstance(esc[0], (int, float)) and esc[0] > 0) else None
    d["cons"] = min([x for x in (d["dcf"], d["bear"]) if x]) if (d["dcf"] and d["bear"]) else None
    vdate = c.get("val_date", "")
    if d["iv"]:
        A("iv", f"Site intrinsic value (average of {d['iv_n']} valuation methods)", f"Valor intrínseco de la web (media de {d['iv_n']} métodos de valoración)", d["iv"], "$", 2, vdate, "S4")
        d["p_iv"] = P / d["iv"] - 1
    else:
        d["p_iv"] = None
    if d["cons"]:
        A("cons", "Conservative value = lower of DCF and bearish scenario", "Valor conservador = el menor entre flujo descontado y escenario bajista", d["cons"], "$", 2, vdate, "S4")
        d["mos"] = 1 - P / d["cons"]
    else:
        d["mos"] = None
    return d


# ----------------------------------------------------------------------------------------- resultado de un método
def _mk(verdict, en, es, checks, x, insufficient=False):
    """Construye el resultado de un método. checks = [(texto_en, texto_es, ok(True/False/None), [claves de datos])]."""
    return {"verdict": verdict, "insufficient": insufficient,
            "reason": {"en": render(en, x, "en"), "es": render(es, x, "es")},
            "checks": [{"en": render(a, x, "en"), "es": render(b, x, "es"), "ok": ok, "refs": refs}
                       for a, b, ok, refs in checks]}


def _lacking(x, en, es, checks=None):
    """WAIT · datos insuficientes: nunca se inventa una cifra."""
    x = dict(x)
    x["why"], x["why_es_"] = render(en, x, "en"), render(es, x, "es")
    return _mk(WAIT, "insufficient data: {why}", "datos insuficientes: {why_es_}", checks or [], x, True)


def _tally(checks_ok):
    known = [c for c in checks_ok if c is not None]
    return sum(1 for c in known if c), len(known)


# ----------------------------------------------------------------------------------------- los 13 métodos
def m_buffett(c, d):
    k = d["k5"]
    q = [
        ("Profit in every one of the last {k5} years: {ni_pos}/{k5}", "Beneficio en cada uno de los últimos {k5} años: {ni_pos}/{k5}",
         None if d["ni_pos"] is None else d["ni_pos"] == k, ["eps"]),
        ("Return on equity of 15% or more in at least {need} of {k5} years (latest {roe_last|%0})",
         "Rentabilidad sobre patrimonio de 15 % o más en al menos {need} de {k5} años (último {roe_last|%0})",
         None if d["roe_ok"] is None else d["roe_ok"] >= max(k - 1, 3), ["roe"]),
        ("Long-term debt repayable from profit in 4 years or less (now {ltd_ni|x1})",
         "Deuda a largo plazo devolvible con el beneficio en 4 años o menos (ahora {ltd_ni|x1})",
         None if d["ltd_ni"] is None else d["ltd_ni"] <= 4, ["ltd_ni"]),
        ("Free cash flow positive in at least {need} of {k5} years: {fcf_pos}/{k5}",
         "Caja libre positiva en al menos {need} de {k5} años: {fcf_pos}/{k5}",
         None if d["fcf_pos"] is None else d["fcf_pos"] >= max(k - 1, 3), ["fcf"]),
    ]
    x = dict(d, need=max(k - 1, 3))
    ok, kn = _tally([a[2] for a in q])
    fails = kn - ok
    if kn < 3:
        return _lacking(x, "fewer than 3 of the 4 quality tests can be computed", "no se pueden calcular al menos 3 de las 4 pruebas de calidad", q)
    if d["iv"] is None:
        q.append(("Price vs the site's intrinsic value: not available", "Precio frente al valor intrínseco de la web: no disponible", None, ["iv"]))
        return _lacking(x, "no intrinsic value to compare the price with", "no hay valor intrínseco con el que comparar el precio", q)
    below = -d["p_iv"]
    x["below"], x["above"] = below, d["p_iv"]
    price_ok = d["p_iv"] <= 0
    q.append(("Price at or below the site's intrinsic value {iv|$0} (price {price|$2}; {below|%0} below)" if price_ok else
              "Price at or below the site's intrinsic value {iv|$0} (price {price|$2}; {above|%0} above)",
              "Precio igual o inferior al valor intrínseco de la web {iv|$0} (precio {price|$2}; {below|%0} por debajo)" if price_ok else
              "Precio igual o inferior al valor intrínseco de la web {iv|$0} (precio {price|$2}; {above|%0} por encima)",
              price_ok, ["price", "iv"]))
    good = ok >= 3 and (q[0][2] is not False)
    if fails >= 2 or q[0][2] is False:
        return _mk(AGAINST, "Weak record: only {ok} of {kn} quality tests passed (ROE {roe_last|%0}, profit years {ni_pos}/{k5})",
                   "Historial flojo: solo {ok} de {kn} pruebas de calidad superadas (ROE {roe_last|%0}, años con beneficio {ni_pos}/{k5})", q, dict(x, ok=ok, kn=kn))
    if good and price_ok:
        return _mk(FOR, "Strong record (ROE {roe_last|%0}, debt {ltd_ni|x1} years of profit) and price {below|%0} below intrinsic value",
                   "Buen historial (ROE {roe_last|%0}, deuda de {ltd_ni|x1} años de beneficio) y precio {below|%0} por debajo del valor intrínseco", q, x)
    if good:
        return _mk(WAIT, "Strong record (ROE {roe_last|%0}) but price {above|%0} above intrinsic value {iv|$0}",
                   "Buen historial (ROE {roe_last|%0}) pero precio {above|%0} por encima del valor intrínseco {iv|$0}", q, x)
    return _mk(WAIT, "Mixed record: {ok} of {kn} quality tests passed", "Historial mixto: {ok} de {kn} pruebas de calidad superadas", q, dict(x, ok=ok, kn=kn))


def m_graham(c, d):
    n = c["n"]
    eps, eq = d["eps"], val(c["eq"], -1)
    x = dict(d)
    ck = []
    if eps is not None and eps <= 0:
        r1 = False
        x["eps_now"] = eps
        ck.append(("Earnings per share is negative ({eps_now|$2}): the price-to-value test fails", "El beneficio por acción es negativo ({eps_now|$2}): no pasa la prueba precio-valor", False, ["eps"]))
    elif eq is not None and eq <= 0:
        r1 = False
        ck.append(("Book value is negative: the Graham number is undefined and the test fails", "El valor contable es negativo: el número de Graham no existe y no pasa la prueba", False, ["price"]))
    elif d["pe"] is None or d["pb"] is None:
        return _lacking(x, "earnings or book value per share not available", "faltan beneficio o valor contable por acción", [])
    else:
        x["pepb"] = d["pe"] * d["pb"]
        r1 = x["pepb"] <= 22.5
        ck.append(("P/E x P/B at or below 22.5: {pe|x1} x {pb|x2} = {pepb|x1}  (Graham number {gnum|$2} vs price {price|$2})",
                   "PER x P/VC igual o inferior a 22,5: {pe|x1} x {pb|x2} = {pepb|x1}  (número de Graham {gnum|$2} frente a precio {price|$2})", r1, ["pe", "pb", "gnum", "price"]))
    r2 = None if d["cr"] is None else d["cr"] >= 2
    ck.append(("Current ratio of 2 or more (now {cr|x2})", "Ratio de liquidez de 2 o más (ahora {cr|x2})", r2, ["cr"]))
    r3 = None if d["ni_pos"] is None else d["ni_pos"] == d["k5"]
    ck.append(("Profit in every one of the last {k5} years: {ni_pos}/{k5}", "Beneficio en cada uno de los últimos {k5} años: {ni_pos}/{k5}", r3, ["eps"]))
    r4 = None if d["div_years"] is None else d["div_years"] == d["k5"]
    ck.append(("Dividend paid in every one of the last {k5} years: {div_years}/{k5}", "Dividendo pagado en cada uno de los últimos {k5} años: {div_years}/{k5}", r4, ["S1"]))
    r5 = None
    if n >= 8:
        e = c["eps"]
        a, b = e[:3], e[-3:]
        if all(v is not None for v in a + b) and all(v > 0 for v in a):
            x["g_old"], x["g_new"] = sum(a) / 3, sum(b) / 3
            r5 = x["g_new"] >= 1.33 * x["g_old"]
    ck.append(("EPS up by a third or more (3-year average {g_old|$2} -> {g_new|$2})", "BPA al menos un tercio mayor (media de 3 años {g_old|$2} -> {g_new|$2})", r5, ["eps"]))
    oks, known = _tally([r1, r2, r3, r4, r5])
    x["ok"], x["kn"] = oks, known
    if r1 and r2 is not False and oks >= 4:
        return _mk(FOR, "P/E x P/B = {pepb|x1} (limit 22.5), liquidity {cr|x2}; {ok} of {kn} defensive-investor tests passed",
                   "PER x P/VC = {pepb|x1} (límite 22,5), liquidez {cr|x2}; {ok} de {kn} pruebas del inversor defensivo superadas", ck, x)
    if (not r1) and ((known - oks) >= 2 or x.get("pepb", 0) > 45):
        if "pepb" in x:
            return _mk(AGAINST, "Price {price|$2} is above the Graham number {gnum|$2}: P/E x P/B = {pepb|x1} vs 22.5 limit; {ok} of {kn} tests passed",
                       "Precio {price|$2} por encima del número de Graham {gnum|$2}: PER x P/VC = {pepb|x1} frente al límite de 22,5; {ok} de {kn} pruebas superadas", ck, x)
        return _mk(AGAINST, "Fails the price-to-value test (no positive earnings or book value); {ok} of {kn} tests passed",
                   "No pasa la prueba precio-valor (sin beneficio o valor contable positivos); {ok} de {kn} pruebas superadas", ck, x)
    return _mk(WAIT, "{ok} of {kn} defensive-investor tests passed; P/E x P/B = {pepb|x1} vs 22.5",
               "{ok} de {kn} pruebas del inversor defensivo superadas; PER x P/VC = {pepb|x1} frente a 22,5", ck, x)


def m_lynch(c, d):
    x = dict(d)
    if val(c["eps"], -1) is not None and val(c["eps"], -1) <= 0:
        x["eps_now"] = val(c["eps"], -1)
        return _mk(AGAINST, "No profit (EPS {eps_now|$2}): a P/E cannot be used and there is no growth to pay for",
                   "Sin beneficio (BPA {eps_now|$2}): no se puede usar el PER y no hay crecimiento que pagar",
                   [("Positive earnings per share: no", "Beneficio por acción positivo: no", False, ["eps"])], x)
    if d["pe"] is None or d["eps_g"] is None:
        return _lacking(x, "EPS growth or P/E cannot be computed", "no se puede calcular el crecimiento del BPA o el PER", [])
    g = d["eps_g"]
    if g <= 0:
        return _mk(AGAINST, "EPS is not growing ({eps_g|%0} a year over {eps_g_years} years) while P/E is {pe|x1}",
                   "El BPA no crece ({eps_g|%0} al año en {eps_g_years} años) con un PER de {pe|x1}",
                   [("EPS growth above 0%: no", "Crecimiento del BPA superior a 0 %: no", False, ["eps_g"])], x)
    peg = d["pe"] / (g * 100)
    x["peg"] = peg
    de_ok = None if d["de"] is None else d["de"] <= 1.0
    ck = [("PEG = P/E {pe|x1} / EPS growth {eps_g|%0} = {peg|x2} (under 1 = growth is cheap, 1-2 = fair, over 2 = expensive)",
           "PEG = PER {pe|x1} / crecimiento del BPA {eps_g|%0} = {peg|x2} (menos de 1 = crecimiento barato, 1-2 = justo, más de 2 = caro)", peg < 1, ["pe", "eps_g"]),
          ("Debt not heavy: total debt / equity at or below 1 (now {de|x2})", "Deuda no excesiva: deuda total / patrimonio igual o inferior a 1 (ahora {de|x2})", de_ok, ["de"])]
    if peg < 1 and de_ok is not False:
        return _mk(FOR, "Grows {eps_g|%0} a year with P/E {pe|x1} (PEG {peg|x2}): not expensive for its growth",
                   "Crece {eps_g|%0} al año con PER {pe|x1} (PEG {peg|x2}): no es cara para su crecimiento", ck, x)
    if peg > 2:
        return _mk(AGAINST, "Grows {eps_g|%0} a year but P/E is {pe|x1} (PEG {peg|x2}): pays too much for growth",
                   "Crece {eps_g|%0} al año pero el PER es {pe|x1} (PEG {peg|x2}): se paga demasiado por el crecimiento", ck, x)
    if peg < 1:
        return _mk(WAIT, "PEG {peg|x2} is attractive but debt/equity is {de|x2}, above 1", "El PEG {peg|x2} es atractivo pero la deuda/patrimonio es {de|x2}, por encima de 1", ck, x)
    return _mk(WAIT, "Grows {eps_g|%0} a year with P/E {pe|x1} (PEG {peg|x2}): fairly priced, not a bargain",
               "Crece {eps_g|%0} al año con PER {pe|x1} (PEG {peg|x2}): precio justo, no una ganga", ck, x)


def m_munger(c, d):
    k = d["k5"]
    x = dict(d, need=max(k - 1, 3))
    if d["roic_avg"] is None:
        return _lacking(x, "return on invested capital cannot be computed", "no se puede calcular la rentabilidad del capital invertido", [])
    dfcf = safe_div(val(c["debt"], -1), d["fcf"]) if (d["fcf"] and d["fcf"] > 0 and val(c["debt"], -1) is not None) else None
    x["debt_fcf"] = dfcf
    q = [("Average return on invested capital of 15% or more (now {roic_avg|%0})", "Rentabilidad media del capital invertido de 15 % o más (ahora {roic_avg|%0})", d["roic_avg"] >= 0.15, ["roic_avg"]),
         ("Free cash flow of 10% or more of revenue (now {fcf_m|%0})", "Caja libre de 10 % o más de los ingresos (ahora {fcf_m|%0})", None if d["fcf_m"] is None else d["fcf_m"] >= 0.10, ["fcf"]),
         ("Profit in every one of the last {k5} years: {ni_pos}/{k5}", "Beneficio en cada uno de los últimos {k5} años: {ni_pos}/{k5}", None if d["ni_pos"] is None else d["ni_pos"] == k, ["eps"]),
         ("Debt repayable from one year of free cash flow x 3 or less (now {debt_fcf|x1})", "Deuda devolvible con 3 años o menos de caja libre (ahora {debt_fcf|x1})", None if dfcf is None else dfcf <= 3, ["fcf"])]
    ok, kn = _tally([a[2] for a in q])
    x["ok"], x["kn"] = ok, kn
    good = q[0][2] and ok >= 3
    fy = d["fcf_yield"]
    q.append(("Fair price: free-cash-flow yield of 3% or more (now {fcf_yield|%1}, i.e. about {pcf|0} years of cash flow)", "Precio razonable: rentabilidad por caja libre de 3 % o más (ahora {fcf_yield|%1}, unos {pcf|0} años de caja)",
              None if fy is None else fy >= 0.03, ["fcf_yield"]))
    x["pcf"] = (1 / fy) if fy and fy > 0 else None
    if kn < 3:
        return _lacking(x, "too few quality tests can be computed", "se pueden calcular muy pocas pruebas de calidad", q)
    if good and fy is not None and fy >= 0.03:
        return _mk(FOR, "Wonderful business (ROIC {roic_avg|%0}, cash margin {fcf_m|%0}) at a fair price: cash yield {fcf_yield|%1}",
                   "Negocio excelente (ROIC {roic_avg|%0}, margen de caja {fcf_m|%0}) a precio razonable: rentabilidad de caja {fcf_yield|%1}", q, x)
    if good:
        return _mk(WAIT, "Wonderful business (ROIC {roic_avg|%0}) but cash yield is only {fcf_yield|%1}, about {pcf|0} years of cash flow",
                   "Negocio excelente (ROIC {roic_avg|%0}) pero la rentabilidad de caja es solo {fcf_yield|%1}, unos {pcf|0} años de caja", q, x)
    if (not q[0][2]) and (kn - ok) >= 2:
        return _mk(AGAINST, "Not a high-return business: ROIC {roic_avg|%0} and {ok} of {kn} quality tests passed",
                   "No es un negocio de alta rentabilidad: ROIC {roic_avg|%0} y {ok} de {kn} pruebas de calidad superadas", q, x)
    return _mk(WAIT, "Decent but not outstanding: ROIC {roic_avg|%0}, {ok} of {kn} quality tests passed",
               "Correcta pero no sobresaliente: ROIC {roic_avg|%0}, {ok} de {kn} pruebas de calidad superadas", q, x)


def m_fisher(c, d):
    x = dict(d)
    if d["rev_cagr5"] is None or d["om"] is None:
        return _lacking(x, "revenue growth or operating margin missing", "faltan crecimiento de ingresos o margen operativo", [])
    x["up_of"] = d["rev_up_of"]
    q = [("Revenue grows 10% a year or more ({rev_cagr5|%1} over {rev_g_years} years)", "Los ingresos crecen 10 % al año o más ({rev_cagr5|%1} en {rev_g_years} años)", d["rev_cagr5"] >= 0.10, ["rev_g"]),
         ("Revenue grew in at least 4 of the last {up_of} years: {rev_up_years}/{up_of}", "Los ingresos crecieron en al menos 4 de los últimos {up_of} años: {rev_up_years}/{up_of}", None if d["rev_up_years"] is None else d["rev_up_years"] >= 4, ["rev_g"]),
         ("Operating margin of 15% or more (now {om|%1})", "Margen operativo de 15 % o más (ahora {om|%1})", d["om"] >= 0.15, ["om"]),
         ("Margin not eroding: change over 5 years {om_trend|%1} (limit -2 points)", "El margen no se erosiona: cambio en 5 años {om_trend|%1} (límite -2 puntos)", None if d["om_trend"] is None else d["om_trend"] >= -0.02, ["om"]),
         ("Reinvests in research: R&D of 3% or more of revenue (now {rd_pct|%1})", "Reinvierte en investigación: I+D de 3 % o más de los ingresos (ahora {rd_pct|%1})", None if d["rd_pct"] is None else d["rd_pct"] >= 0.03, ["S1"])]
    ok, kn = _tally([a[2] for a in q])
    x["ok"], x["kn"] = ok, kn
    if q[0][2] and q[2][2] and q[3][2] is not False and q[1][2] is not False:
        return _mk(FOR, "Revenue grows {rev_cagr5|%0} a year with {om|%0} operating margin that is holding; {ok} of {kn} growth tests passed",
                   "Los ingresos crecen {rev_cagr5|%0} al año con margen operativo de {om|%0} que se mantiene; {ok} de {kn} pruebas de crecimiento superadas", q, x)
    if d["rev_cagr5"] < 0.03 or d["om"] < 0.05:
        return _mk(AGAINST, "Growth too low or margin too thin: revenue {rev_cagr5|%1} a year, operating margin {om|%1}",
                   "Crecimiento demasiado bajo o margen demasiado estrecho: ingresos {rev_cagr5|%1} al año, margen operativo {om|%1}", q, x)
    return _mk(WAIT, "Partial fit: revenue {rev_cagr5|%0} a year, operating margin {om|%0}; {ok} of {kn} tests passed",
               "Encaje parcial: ingresos {rev_cagr5|%0} al año, margen operativo {om|%0}; {ok} de {kn} pruebas superadas", q, x)


def m_greenblatt(c, d):
    x = dict(d)
    sic = c.get("sic")
    if isinstance(sic, int) and (6000 <= sic <= 6799 or 4900 <= sic <= 4999):
        return _lacking(x, "the Magic Formula excludes financial companies and utilities", "la fórmula mágica excluye financieras y empresas de servicios públicos")
    if d["ey"] is None or d["roc"] is None:
        return _lacking(x, "earnings yield or return on capital cannot be computed from the filing", "no se puede calcular la rentabilidad del beneficio o del capital con el informe presentado")
    big = d["roc"] > 10
    x["roc_s"], x["roc_s_es"] = (">1,000%", ">1.000 %") if big else (fnum(d["roc"], "%", 0, "en"), fnum(d["roc"], "%", 0, "es"))
    q = [("Earnings yield (EBIT / enterprise value) of 8% or more: {ey|%1}", "Rentabilidad del beneficio (EBIT / valor de la empresa) de 8 % o más: {ey|%1}", d["ey"] >= 0.08, ["ey"]),
         ("Return on capital of 25% or more: {roc_s}", "Rentabilidad del capital de 25 % o más: {roc_s_es}", d["roc"] >= 0.25, ["roc"])]
    if d["ey"] >= 0.08 and d["roc"] >= 0.25:
        return _mk(FOR, "Cheap and productive: earnings yield {ey|%1}, return on capital {roc_s}", "Barata y productiva: rentabilidad del beneficio {ey|%1}, rentabilidad del capital {roc_s_es}", q, x)
    if d["ey"] < 0.04:
        return _mk(AGAINST, "Earnings yield {ey|%1} is too low for the formula (return on capital {roc_s})", "La rentabilidad del beneficio {ey|%1} es demasiado baja para la fórmula (rentabilidad del capital {roc_s_es})", q, x)
    if d["roc"] < 0.10:
        return _mk(AGAINST, "Return on capital {roc_s} is too low for the formula (earnings yield {ey|%1})", "La rentabilidad del capital {roc_s_es} es demasiado baja para la fórmula (rentabilidad del beneficio {ey|%1})", q, x)
    return _mk(WAIT, "Middle of the pack: earnings yield {ey|%1}, return on capital {roc_s}", "En el término medio: rentabilidad del beneficio {ey|%1}, rentabilidad del capital {roc_s_es}", q, x)


def m_templeton(c, d):
    x = dict(d)
    if d["pe"] is None or d["pe_hist"] is None:
        return _lacking(x, "no P/E now or fewer than 5 past years to compare with", "no hay PER actual o hay menos de 5 años pasados con los que comparar")
    r = d["pe_vs_hist"]
    x["r"], x["disc"] = r, 1 - r
    x["over"] = r - 1
    q = [("Current P/E {pe|x1} vs own median {pe_hist|x1} over {pe_hist_n} past years: ratio {r|x2} (0.70 or less = cheap, 1.30 or more = rich)",
          "PER actual {pe|x1} frente a su mediana {pe_hist|x1} de {pe_hist_n} años pasados: ratio {r|x2} (0,70 o menos = barata, 1,30 o más = cara)", r <= 0.70, ["pe", "pe_hist"]),
         ("Distance from the 52-week high: {dd52|%0} (a deeper fall means more pessimism)", "Distancia al máximo de 52 semanas: {dd52|%0} (cuanto más cae, más pesimismo)", None if d["dd52"] is None else d["dd52"] <= -0.20, ["dd52"])]
    if r <= 0.70:
        return _mk(FOR, "P/E {pe|x1} is {disc|%0} below its own median {pe_hist|x1}: priced with pessimism", "PER {pe|x1}, un {disc|%0} por debajo de su mediana {pe_hist|x1}: cotiza con pesimismo", q, x)
    if r >= 1.30:
        return _mk(AGAINST, "P/E {pe|x1} is {over|%0} above its own median {pe_hist|x1}: priced with optimism", "PER {pe|x1}, un {over|%0} por encima de su mediana {pe_hist|x1}: cotiza con optimismo", q, x)
    return _mk(WAIT, "P/E {pe|x1} is close to its own median {pe_hist|x1} (ratio {r|x2}): no bargain vs its history", "PER {pe|x1} cerca de su mediana {pe_hist|x1} (ratio {r|x2}): sin ganga frente a su historia", q, x)


def m_klarman(c, d):
    x = dict(d)
    if d["cons"] is None:
        return _lacking(x, "no discounted-cash-flow value or bearish scenario on the site for this stock", "la web no tiene valor por flujo descontado o escenario bajista para esta acción")
    mos = d["mos"]
    x["mos_abs"] = abs(mos)
    q = [("Conservative value {cons|$2} = lower of DCF {dcf|$2} and bearish scenario {bear|$2}", "Valor conservador {cons|$2} = el menor entre flujo descontado {dcf|$2} y escenario bajista {bear|$2}", None, ["cons"]),
         ("Margin of safety of 30% or more: price {price|$2} vs conservative value ({mos|%0})", "Margen de seguridad de 30 % o más: precio {price|$2} frente al valor conservador ({mos|%0})", mos >= 0.30, ["price", "cons"])]
    fiab = c["val"].get("fiab")
    x["fiab"] = fiab or "n/a"
    q.append(("Data reliability of the site's valuation is not 'low' (now: {fiab})", "La fiabilidad de la valoración de la web no es «baja» (ahora: {fiab})", None if not fiab else fiab != "baja", ["cons"]))
    if mos >= 0.30 and fiab != "baja":
        return _mk(FOR, "Price {price|$2} is {mos|%0} below the conservative value {cons|$2}: a real margin of safety", "Precio {price|$2}, un {mos|%0} por debajo del valor conservador {cons|$2}: hay margen de seguridad real", q, x)
    if mos >= 0.30:
        return _mk(WAIT, "Discount of {mos|%0} to conservative value, but the valuation has low reliability", "Descuento del {mos|%0} sobre el valor conservador, pero la valoración tiene fiabilidad baja", q, x)
    if mos < 0:
        return _mk(AGAINST, "Price {price|$2} is {mos_abs|%0} above even the conservative value {cons|$2}: no margin of safety", "Precio {price|$2}, un {mos_abs|%0} por encima incluso del valor conservador {cons|$2}: sin margen de seguridad", q, x)
    return _mk(WAIT, "Only {mos|%0} below conservative value {cons|$2}: needs 30% or more", "Solo un {mos|%0} por debajo del valor conservador {cons|$2}: haría falta 30 % o más", q, x)


def m_bogle(c, d):
    x = dict(d)
    if d["cagr5_px"] is None or d["spy5"] is None:
        return _lacking(x, "5-year price history not available for the stock or the index", "no hay histórico de precios de 5 años de la acción o del índice")
    diff = d["cagr5_px"] - d["spy5"]
    x["diff"], x["diff_abs"] = diff, abs(diff)
    g15 = None if d["eps_g"] is None else d["eps_g"] >= 0.15
    cheap = None if d["pe_vs_hist"] is None else d["pe_vs_hist"] <= 1.0
    q = [("Beat the index by 5 points a year or more over 5 years: stock {cagr5_px|%1} vs index {spy5|%1} a year (price only)", "Supera al índice en 5 puntos al año o más en 5 años: acción {cagr5_px|%1} frente a índice {spy5|%1} al año (solo precio)", diff >= 0.05, ["cagr5_px", "spy5"]),
         ("EPS grows 15% a year or more (now {eps_g|%0})", "El BPA crece 15 % al año o más (ahora {eps_g|%0})", g15, ["eps_g"]),
         ("Not dearer than its own history: P/E ratio to its median {pe_vs_hist|x2} (1.00 or less)", "No más cara que su historia: ratio del PER a su mediana {pe_vs_hist|x2} (1,00 o menos)", cheap, ["pe_hist"])]
    if diff >= 0.05 and g15 and cheap:
        return _mk(FOR, "Clearly exceptional: beat the index by {diff|%0} a year, EPS growth {eps_g|%0}, P/E not above its history", "Claramente excepcional: superó al índice en {diff|%0} al año, crecimiento del BPA {eps_g|%0}, PER no superior a su historia", q, x)
    if diff <= -0.05:
        return _mk(AGAINST, "The index did better: stock {cagr5_px|%1} a year vs index {spy5|%1} over 5 years; a broad fund was the simpler choice", "El índice lo hizo mejor: acción {cagr5_px|%1} al año frente a índice {spy5|%1} en 5 años; un fondo indexado era más sencillo", q, x)
    return _mk(WAIT, "Default is the index fund: stock {cagr5_px|%1} a year vs index {spy5|%1} over 5 years is not clearly exceptional", "Por defecto, el fondo indexado: acción {cagr5_px|%1} al año frente a índice {spy5|%1} en 5 años no es claramente excepcional", q, x)


def m_dreman(c, d):
    x = dict(d)
    if d["pe"] is None:
        return _lacking(x, "no positive earnings, so no P/E", "sin beneficio positivo, no hay PER")
    x["pcf"] = (1 / d["fcf_yield"]) if d["fcf_yield"] and d["fcf_yield"] > 0 else None
    v = [("P/E of 15 or less: {pe|x1}", "PER de 15 o menos: {pe|x1}", d["pe"] <= 15, ["pe"]),
         ("P/B of 2 or less: {pb|x2}", "P/VC de 2 o menos: {pb|x2}", None if d["pb"] is None else d["pb"] <= 2, ["pb"]),
         ("Free-cash-flow yield of 6% or more: {fcf_yield|%1}", "Rentabilidad por caja libre de 6 % o más: {fcf_yield|%1}", None if d["fcf_yield"] is None else d["fcf_yield"] >= 0.06, ["fcf_yield"]),
         ("Dividend yield of 2% or more: {div_yield|%1}", "Rentabilidad por dividendo de 2 % o más: {div_yield|%1}", None if d["div_yield"] is None else d["div_yield"] >= 0.02, ["S1", "S2"])]
    strong = [("Financial strength: return on equity of 12% or more ({roe_last|%0}) and debt/equity at or below 1 ({de|x2})", "Solidez financiera: rentabilidad sobre patrimonio de 12 % o más ({roe_last|%0}) y deuda/patrimonio igual o inferior a 1 ({de|x2})",
              None if d["roe_last"] is None else (d["roe_last"] >= 0.12 and (d["de"] is None or d["de"] <= 1.0)), ["roe", "de"])]
    ok, kn = _tally([a[2] for a in v])
    x["ok"], x["kn"] = ok, kn
    q = v + strong
    if d["pe"] <= 15 and ok >= 3 and strong[0][2] is not False:
        return _mk(FOR, "Out of favour and sound: P/E {pe|x1}, {ok} of {kn} cheapness tests passed, ROE {roe_last|%0}", "Fuera de moda y sólida: PER {pe|x1}, {ok} de {kn} pruebas de baratura superadas, ROE {roe_last|%0}", q, x)
    if d["pe"] > 25:
        return _mk(AGAINST, "The market loves it: P/E {pe|x1} is far from a contrarian price (15 or less)", "El mercado la adora: el PER {pe|x1} está lejos de un precio contrarian (15 o menos)", q, x)
    return _mk(WAIT, "P/E {pe|x1}, {ok} of {kn} cheapness tests passed: not cheap enough to be a contrarian pick", "PER {pe|x1}, {ok} de {kn} pruebas de baratura superadas: no es lo bastante barata para ser contrarian", q, x)


def m_oneil(c, d):
    x = dict(d)
    c_ = None if d["eps_yoy"] is None else d["eps_yoy"] >= 0.25
    a_ = None if d["eps_cagr3"] is None else d["eps_cagr3"] >= 0.25
    n_ = None if d["dd52"] is None else d["dd52"] >= -0.15
    s_ = None if d["sh_chg3"] is None else d["sh_chg3"] <= 0.0
    rel = None if (d["ret12"] is None or d["spy12"] is None) else d["ret12"] - d["spy12"]
    x["rel"] = rel
    l_ = None if rel is None else rel >= 0.10
    m_ = d.get("spy_up")
    q = [("C - Current earnings: EPS up 25% or more in the latest year ({eps_yoy|%0}); annual figures, no quarterly data", "C - Beneficio actual: BPA con alza de 25 % o más en el último año ({eps_yoy|%0}); cifras anuales, sin trimestrales", c_, ["eps_yoy"]),
         ("A - Annual growth: EPS up 25% a year or more over 3 years ({eps_cagr3|%0})", "A - Crecimiento anual: BPA con alza de 25 % al año o más en 3 años ({eps_cagr3|%0})", a_, ["eps_g"]),
         ("N - New highs: price within 15% of its 52-week high ({dd52|%0})", "N - Nuevos máximos: precio a menos de 15 % de su máximo de 52 semanas ({dd52|%0})", n_, ["dd52"]),
         ("S - Supply: share count not rising over 3 years ({sh_chg3|%1})", "S - Oferta: el número de acciones no sube en 3 años ({sh_chg3|%1})", s_, ["shs"]),
         ("L - Leader: beat the S&P 500 by 10 points or more over 12 months (stock {ret12|%0}, index {spy12|%0})", "L - Líder: supera al S&P 500 en 10 puntos o más en 12 meses (acción {ret12|%0}, índice {spy12|%0})", l_, ["ret12", "spy12"]),
         ("M - Market: S&P 500 above its 200-day average", "M - Mercado: el S&P 500 por encima de su media de 200 sesiones", m_, ["spy_ma"]),
         ("I - Institutional sponsorship: not tested (no free quarterly ownership data here)", "I - Respaldo institucional: no evaluado (aquí no hay datos trimestrales gratuitos de propiedad)", None, [])]
    ok, kn = _tally([a[2] for a in q])
    x["ok"], x["kn"] = ok, kn
    if kn < 5:
        return _lacking(x, "fewer than 5 of the 6 testable CAN SLIM letters can be computed", "no se pueden calcular al menos 5 de las 6 letras evaluables de CAN SLIM", q)
    if ok >= 5:
        return _mk(FOR, "{ok} of {kn} CAN SLIM tests pass: EPS growth {eps_cagr3|%0} a year, price {dd52|%0} from its high", "{ok} de {kn} pruebas CAN SLIM superadas: BPA crece {eps_cagr3|%0} al año, precio a {dd52|%0} de su máximo", q, x)
    if ok <= 2:
        return _mk(AGAINST, "Only {ok} of {kn} CAN SLIM tests pass: growth or leadership is missing", "Solo {ok} de {kn} pruebas CAN SLIM superadas: falta crecimiento o liderazgo", q, x)
    return _mk(WAIT, "{ok} of {kn} CAN SLIM tests pass: a partial leader", "{ok} de {kn} pruebas CAN SLIM superadas: líder parcial", q, x)


def m_piotroski(c, d):
    x = dict(d)
    n = c["n"]
    ni, ta, cfo = c["ni"], c["ta"], c["cfo"]
    roa = lambda i: safe_div(val(ni, i), val(ta, i - 1)) if n >= abs(i - 1) else None
    r0, r1 = roa(-1), roa(-2)
    lev = lambda i: safe_div(val(c["ltd"], i), val(ta, i))
    cr = lambda i: safe_div(val(c["ac"], i), val(c["pc"], i))
    gmf = lambda i: safe_div(val(c["gp"], i), val(c["rev"], i))
    at = lambda i: safe_div(val(c["rev"], i), val(ta, i - 1))

    sh0, sh1 = val(c["shs"], -1), val(c["shs"], -2)
    x.update(roa0=r0, roa1=r1, lev0=lev(-1), lev1=lev(-2), cr0=cr(-1), cr1=cr(-2), gm0=gmf(-1), gm1=gmf(-2), at0=at(-1), at1=at(-2),
             cfo0=val(cfo, -1), ni0=val(ni, -1), sh0=sh0, sh1=sh1)
    tests = [
        ("Profitability: return on assets positive ({roa0|%1})", "Rentabilidad: rentabilidad de los activos positiva ({roa0|%1})", None if r0 is None else r0 > 0, ["S1"]),
        ("Profitability: operating cash flow positive ({cfo0|M0})", "Rentabilidad: flujo de caja operativo positivo ({cfo0|M0})", None if x["cfo0"] is None else x["cfo0"] > 0, ["S1"]),
        ("Profitability: return on assets up on last year ({roa0|%1} vs {roa1|%1})", "Rentabilidad: rentabilidad de los activos mayor que el año anterior ({roa0|%1} frente a {roa1|%1})", None if (r0 is None or r1 is None) else r0 > r1, ["S1"]),
        ("Quality of earnings: cash flow above net income ({cfo0|M0} vs {ni0|M0})", "Calidad del beneficio: caja operativa superior al beneficio neto ({cfo0|M0} frente a {ni0|M0})", None if (x["cfo0"] is None or x["ni0"] is None) else x["cfo0"] > x["ni0"], ["S1"]),
        ("Leverage: long-term debt / assets lower than last year ({lev0|%1} vs {lev1|%1})", "Apalancamiento: deuda a largo plazo / activos menor que el año anterior ({lev0|%1} frente a {lev1|%1})", None if (x["lev0"] is None or x["lev1"] is None) else (x["lev0"] < x["lev1"] or (x["lev0"] == 0 and x["lev1"] == 0)), ["S1"]),
        ("Liquidity: current ratio higher than last year ({cr0|x2} vs {cr1|x2})", "Liquidez: ratio de liquidez mayor que el año anterior ({cr0|x2} frente a {cr1|x2})", None if (x["cr0"] is None or x["cr1"] is None) else x["cr0"] > x["cr1"], ["S1"]),
        ("Dilution: share count not up more than 0.5% ({sh0|n1}M vs {sh1|n1}M)", "Dilución: número de acciones sin subir más de 0,5 % ({sh0|n1} M frente a {sh1|n1} M)", None if (sh0 is None or sh1 is None) else sh0 <= sh1 * 1.005, ["S1"]),
        ("Efficiency: gross margin higher than last year ({gm0|%1} vs {gm1|%1})", "Eficiencia: margen bruto mayor que el año anterior ({gm0|%1} frente a {gm1|%1})", None if (x["gm0"] is None or x["gm1"] is None) else x["gm0"] > x["gm1"], ["S1"]),
        ("Efficiency: asset turnover (revenue / prior-year assets) higher than last year ({at0|x2} vs {at1|x2})", "Eficiencia: rotación de activos (ingresos / activos del año anterior) mayor que el año anterior ({at0|x2} frente a {at1|x2})", None if (x["at0"] is None or x["at1"] is None) else x["at0"] > x["at1"], ["S1"]),
    ]
    score = sum(1 for t in tests if t[2])
    known = sum(1 for t in tests if t[2] is not None)
    x["score"], x["known"] = score, known
    tests = [(a.replace("|n1", "|1"), b.replace("|n1", "|1"), ok, rf) for a, b, ok, rf in tests]
    if known < 7:
        return _lacking(x, "only {known} of the 9 tests can be computed", "solo se pueden calcular {known} de las 9 pruebas", tests)
    ratio = score / known
    if ratio >= 0.85:
        return _mk(FOR, "F-score {score} of {known}: improving finances (ROA {roa0|%1}, cash flow above profit)" if tests[3][2] else "F-score {score} of {known}: improving finances", "F-score {score} de {known}: finanzas que mejoran (ROA {roa0|%1}, caja por encima del beneficio)" if tests[3][2] else "F-score {score} de {known}: finanzas que mejoran", tests, x)
    if ratio <= 0.34:
        return _mk(AGAINST, "F-score {score} of {known}: finances are weakening", "F-score {score} de {known}: las finanzas se debilitan", tests, x)
    return _mk(WAIT, "F-score {score} of {known}: middle of the scale (8-9 strong, 0-3 weak)", "F-score {score} de {known}: tramo medio de la escala (8-9 fuerte, 0-3 débil)", tests, x)


def m_dorsey(c, d):
    x = dict(d)
    n_roic = d["roic_n"]
    need = n_roic - 1 if n_roic >= 4 else n_roic
    x["need"] = need
    m1 = None if d["roic_hi"] is None else d["roic_hi"] >= need
    power = d["gm"] if d["gm"] is not None else None
    m2 = None
    if d["gm"] is not None or d["om"] is not None:
        m2 = (d["gm"] is not None and d["gm"] >= 0.40) or (d["om"] is not None and d["om"] >= 0.20)
    m3 = None if d["om_std"] is None else d["om_std"] <= 0.03
    m4 = None if d["fcf_ni"] is None else d["fcf_ni"] >= 0.80
    m5 = None if d["rev_up_years"] is None else d["rev_up_years"] >= 4
    x["roic_hi_s"] = d["roic_hi"]
    q = [("Returns above the cost of capital, persistently: ROIC of 12% or more in {roic_hi} of {roic_n} years (average {roic_avg|%0})", "Rentabilidad por encima del coste del capital, de forma persistente: ROIC de 12 % o más en {roic_hi} de {roic_n} años (media {roic_avg|%0})", m1, ["roic_avg"]),
         ("Pricing power: gross margin 40% or more ({gm|%0}) or operating margin 20% or more ({om|%0})", "Poder de fijar precios: margen bruto de 40 % o más ({gm|%0}) o margen operativo de 20 % o más ({om|%0})", m2, ["gm", "om"]),
         ("Stable margins: operating margin spread of 3 points or less over 5 years ({om_std|%1})", "Márgenes estables: dispersión del margen operativo de 3 puntos o menos en 5 años ({om_std|%1})", m3, ["om_std"]),
         ("Earnings are real cash: free cash flow of 80% or more of net income ({fcf_ni|%0})", "El beneficio es caja real: caja libre de 80 % o más del beneficio neto ({fcf_ni|%0})", m4, ["fcf"]),
         ("Consistent growth: revenue up in at least 4 of the last {rev_up_of} years ({rev_up_years}/{rev_up_of})", "Crecimiento constante: ingresos al alza en al menos 4 de los últimos {rev_up_of} años ({rev_up_years}/{rev_up_of})", m5, ["rev_g"])]
    ok, kn = _tally([a[2] for a in q])
    x["ok"], x["kn"] = ok, kn
    if kn < 4:
        return _lacking(x, "fewer than 4 of the 5 moat tests can be computed", "no se pueden calcular al menos 4 de las 5 pruebas de foso", q)
    if ok >= 4:
        if d["iv"] is None:
            return _lacking(x, "moat evidence is strong ({ok} of {kn}) but there is no intrinsic value to compare the price with", "la evidencia de foso es fuerte ({ok} de {kn}) pero no hay valor intrínseco con el que comparar el precio", q)
        x["above"], x["below"] = d["p_iv"], -d["p_iv"]
        pr = d["p_iv"] <= 0.05
        q.append(("Price at or near intrinsic value {iv|$0} (price {price|$2}, at most 5% above)", "Precio igual o cercano al valor intrínseco {iv|$0} (precio {price|$2}, como mucho 5 % por encima)", pr, ["price", "iv"]))
        if pr:
            return _mk(FOR, "Wide-moat evidence ({ok} of {kn} tests, ROIC {roic_avg|%0}) and price near or below value {iv|$0}", "Evidencia de foso amplio ({ok} de {kn} pruebas, ROIC {roic_avg|%0}) y precio cercano o inferior al valor {iv|$0}", q, x)
        return _mk(WAIT, "Wide-moat evidence ({ok} of {kn} tests) but price is {above|%0} above value {iv|$0}", "Evidencia de foso amplio ({ok} de {kn} pruebas) pero el precio está un {above|%0} por encima del valor {iv|$0}", q, x)
    if ok <= 1:
        return _mk(AGAINST, "No moat evidence: only {ok} of {kn} tests pass (ROIC {roic_avg|%0})", "Sin evidencia de foso: solo {ok} de {kn} pruebas superadas (ROIC {roic_avg|%0})", q, x)
    return _mk(WAIT, "Some moat evidence: {ok} of {kn} tests pass (ROIC {roic_avg|%0})", "Cierta evidencia de foso: {ok} de {kn} pruebas superadas (ROIC {roic_avg|%0})", q, x)


# ----------------------------------------------------------------------------------------- catálogo de métodos (también es la documentación)
METHODS = [
    {"id": "buffett", "fn": m_buffett, "ini": "WB", "group": "quality",
     "name": {"en": "Buffett method", "es": "Método Buffett"},
     "works": {"en": "Berkshire Hathaway shareholder letters (1977 to today; 'owner earnings' in the 1986 letter).", "es": "Cartas a los accionistas de Berkshire Hathaway (de 1977 a hoy; el 'beneficio del dueño' en la carta de 1986)."},
     "idea": {"en": "Buy understandable businesses with a durable record of high returns and little debt, at a price below their value.", "es": "Comprar negocios comprensibles con un historial duradero de alta rentabilidad y poca deuda, a un precio inferior a su valor."},
     "rules": [("Profit in every one of the last 5 years.", "Beneficio en cada uno de los últimos 5 años."),
               ("Return on equity of 15% or more in at least 4 of 5 years.", "Rentabilidad sobre patrimonio de 15 % o más en al menos 4 de 5 años."),
               ("Long-term debt that profit could repay in 4 years or less.", "Deuda a largo plazo que el beneficio devolvería en 4 años o menos."),
               ("Free cash flow positive in at least 4 of 5 years.", "Caja libre positiva en al menos 4 de 5 años."),
               ("Price at or below the site's intrinsic value (average of the site's valuation methods).", "Precio igual o inferior al valor intrínseco de la web (media de sus métodos de valoración).")],
     "verdicts": {"en": "FOR: at least 3 quality tests pass (including profit) and the price is at or below intrinsic value. WAIT: quality passes but the price is above value, or the record is mixed. AGAINST: 2 or more quality tests fail or there was a loss year.",
                  "es": "A FAVOR: se superan al menos 3 pruebas de calidad (incluido el beneficio) y el precio es igual o inferior al valor intrínseco. ESPERAR: la calidad pasa pero el precio supera al valor, o el historial es mixto. EN CONTRA: fallan 2 o más pruebas de calidad o hubo un año con pérdidas."},
     "limits": {"en": "We cannot judge management or the 'moat' beyond the numbers. Thresholds are our parameters, not quotes.", "es": "No podemos juzgar a la directiva ni el 'foso' más allá de las cifras. Los umbrales son parámetros nuestros, no citas."}},
    {"id": "graham", "fn": m_graham, "ini": "BG", "group": "value",
     "name": {"en": "Graham method", "es": "Método Graham"},
     "works": {"en": "'The Intelligent Investor' (1949, rev. 1973; chapters on the defensive investor) and 'Security Analysis' (Graham and Dodd, 1934).", "es": "'El inversor inteligente' (1949, rev. 1973; capítulos sobre el inversor defensivo) y 'Security Analysis' (Graham y Dodd, 1934)."},
     "idea": {"en": "A defensive investor wants a low price for earnings and assets, strong liquidity and a long record of profits and dividends.", "es": "El inversor defensivo busca precio bajo para los beneficios y los activos, buena liquidez y un largo historial de beneficios y dividendos."},
     "rules": [("P/E x P/B at or below 22.5 (the same as price at or below the Graham number, the square root of 22.5 x EPS x book value per share).", "PER x P/VC igual o inferior a 22,5 (equivale a precio igual o inferior al número de Graham, raíz de 22,5 x BPA x valor contable por acción)."),
               ("Current ratio of 2 or more.", "Ratio de liquidez de 2 o más."),
               ("Profit in every one of the last 5 years.", "Beneficio en cada uno de los últimos 5 años."),
               ("A dividend paid in every one of the last 5 years.", "Dividendo pagado en cada uno de los últimos 5 años."),
               ("EPS up a third or more (average of the last 3 years vs the first 3 of the record, needs 8+ years).", "BPA un tercio mayor o más (media de los últimos 3 años frente a los 3 primeros del historial, requiere 8 o más años).")],
     "verdicts": {"en": "FOR: price test and liquidity pass and at least 4 of the 5 tests pass. AGAINST: the price test fails and either at least 2 tests fail in total or P/E x P/B is above 45 (price more than 40% above the Graham number). WAIT: anything between. A negative EPS or negative book value fails the price test.",
                  "es": "A FAVOR: pasan la prueba de precio y la de liquidez y al menos 4 de las 5 pruebas. EN CONTRA: falla la prueba de precio y además fallan al menos 2 pruebas en total o el PER x P/VC supera 45 (precio más de 40 % por encima del número de Graham). ESPERAR: el resto. Un BPA o un valor contable negativos no pasan la prueba de precio."},
     "limits": {"en": "Graham used 3-year average earnings and 10-year records; we use the years available in the site data. Many modern companies fail by design.", "es": "Graham usaba beneficios medios de 3 años y historiales de 10; nosotros usamos los años disponibles en los datos de la web. Muchas empresas modernas no pasan por diseño."}},
    {"id": "lynch", "fn": m_lynch, "ini": "PL", "group": "value",
     "name": {"en": "Lynch method", "es": "Método Lynch"},
     "works": {"en": "'One Up On Wall Street' (1989) and 'Beating the Street' (1993): the P/E to growth ratio (PEG).", "es": "'Un paso por delante de Wall Street' (1989) y 'Beating the Street' (1993): la relación PER / crecimiento (PEG)."},
     "idea": {"en": "A fair P/E is about equal to the earnings growth rate: pay little for growth, avoid paying a lot.", "es": "Un PER justo ronda la tasa de crecimiento del beneficio: pagar poco por el crecimiento y evitar pagar mucho."},
     "rules": [("PEG = P/E divided by the yearly EPS growth in percent (5-year compound rate, or 3-year if 5 is not available).", "PEG = PER dividido entre el crecimiento anual del BPA en porcentaje (tasa compuesta de 5 años, o de 3 si no hay 5)."),
               ("PEG under 1 is cheap for its growth, 1 to 2 is fair, over 2 is expensive.", "PEG por debajo de 1 es barato para su crecimiento, de 1 a 2 es justo, por encima de 2 es caro."),
               ("For FOR, total debt / equity must not exceed 1 (when it can be computed).", "Para A FAVOR, la deuda total / patrimonio no debe superar 1 (si se puede calcular).")],
     "verdicts": {"en": "FOR: PEG under 1 (and debt not heavy). WAIT: PEG from 1 to 2. AGAINST: PEG over 2, no profit, or EPS not growing.", "es": "A FAVOR: PEG por debajo de 1 (y deuda no excesiva). ESPERAR: PEG de 1 a 2. EN CONTRA: PEG por encima de 2, sin beneficio o con BPA que no crece."},
     "limits": {"en": "Growth is measured on past EPS, not forecasts. Very high past growth can flatter the PEG.", "es": "El crecimiento se mide con el BPA pasado, no con previsiones. Un crecimiento pasado muy alto puede favorecer al PEG."}},
    {"id": "munger", "fn": m_munger, "ini": "CM", "group": "quality",
     "name": {"en": "Munger method", "es": "Método Munger"},
     "works": {"en": "'Poor Charlie's Almanack' (2005, Kaufman ed.) and Wesco / Daily Journal annual meeting talks: a wonderful business at a fair price.", "es": "'Poor Charlie's Almanack' (2005, ed. Kaufman) y charlas en las juntas de Wesco / Daily Journal: un negocio excelente a un precio razonable."},
     "idea": {"en": "Prefer a business that earns high returns on the capital it uses, keeps cash, avoids leverage, and pay a fair (not bargain) price.", "es": "Preferir un negocio que gana mucho con el capital que usa, genera caja y evita el apalancamiento, y pagar un precio razonable (no de ganga)."},
     "rules": [("Average return on invested capital (ROIC) of 15% or more. ROIC = EBIT x (1 - tax rate) / (equity + debt - cash).", "Rentabilidad media del capital invertido (ROIC) de 15 % o más. ROIC = EBIT x (1 - tasa de impuestos) / (patrimonio + deuda - caja)."),
               ("Free cash flow of 10% or more of revenue.", "Caja libre de 10 % o más de los ingresos."),
               ("Profit in every one of the last 5 years.", "Beneficio en cada uno de los últimos 5 años."),
               ("Total debt of no more than 3 years of free cash flow.", "Deuda total de como mucho 3 años de caja libre."),
               ("Fair price: free-cash-flow yield (FCF / market value) of 3% or more.", "Precio razonable: rentabilidad por caja libre (FCF / valor de mercado) de 3 % o más.")],
     "verdicts": {"en": "FOR: ROIC test passes, at least 3 quality tests pass and the cash yield is 3% or more. WAIT: great business but the yield is lower, or a decent business. AGAINST: ROIC under 15% and at least 2 quality tests fail.", "es": "A FAVOR: pasa la prueba de ROIC, al menos 3 pruebas de calidad y la rentabilidad por caja es de 3 % o más. ESPERAR: gran negocio pero con menor rentabilidad, o negocio correcto. EN CONTRA: ROIC inferior a 15 % y fallan al menos 2 pruebas de calidad."},
     "limits": {"en": "Leases and intangible capital are not adjusted. 'Fair price' is our simple cash-yield proxy.", "es": "No se ajustan los arrendamientos ni el capital intangible. 'Precio razonable' es nuestra aproximación simple por rentabilidad de caja."}},
    {"id": "fisher", "fn": m_fisher, "ini": "PF", "group": "quality",
     "name": {"en": "Fisher method", "es": "Método Fisher"},
     "works": {"en": "'Common Stocks and Uncommon Profits' (1958): the fifteen points. We encode only the points that can be measured from accounts.", "es": "'Acciones comunes y beneficios extraordinarios' (1958): los quince puntos. Solo codificamos los que se pueden medir con las cuentas."},
     "idea": {"en": "Own companies that can keep growing sales for years, with strong and stable margins and money spent on research.", "es": "Poseer empresas capaces de seguir creciendo en ventas durante años, con márgenes altos y estables y gasto en investigación."},
     "rules": [("Revenue growth of 10% a year or more (5-year compound rate).", "Crecimiento de ingresos de 10 % al año o más (tasa compuesta de 5 años)."),
               ("Revenue up in at least 4 of the last 5 years.", "Ingresos al alza en al menos 4 de los últimos 5 años."),
               ("Operating margin of 15% or more.", "Margen operativo de 15 % o más."),
               ("Operating margin not eroded by more than 2 points over 5 years.", "Margen operativo sin erosionarse más de 2 puntos en 5 años."),
               ("Research spending of 3% or more of revenue (counted only when reported).", "Gasto en investigación de 3 % o más de los ingresos (solo si se declara).")],
     "verdicts": {"en": "FOR: growth, margin level and margin trend pass and revenue rose in at least 4 of 5 years. AGAINST: growth under 3% a year or operating margin under 5%. WAIT: the rest.", "es": "A FAVOR: pasan crecimiento, nivel de margen y tendencia del margen y los ingresos subieron en al menos 4 de 5 años. EN CONTRA: crecimiento inferior a 3 % al año o margen operativo inferior a 5 %. ESPERAR: el resto."},
     "limits": {"en": "Most of Fisher's points (management quality, sales force, labour relations) cannot be measured from public numbers and are not scored.", "es": "La mayoría de los puntos de Fisher (calidad de la directiva, fuerza de ventas, relaciones laborales) no se miden con cifras públicas y no se puntúan."}},
    {"id": "greenblatt", "fn": m_greenblatt, "ini": "JG", "group": "value",
     "name": {"en": "Greenblatt method (Magic Formula)", "es": "Método Greenblatt (fórmula mágica)"},
     "works": {"en": "'The Little Book That Beats the Market' (2005): buy good companies (high return on capital) at bargain prices (high earnings yield).", "es": "'El pequeño libro que bate al mercado' (2005): comprar buenas empresas (alta rentabilidad del capital) a precios de ganga (alta rentabilidad del beneficio)."},
     "idea": {"en": "Rank by earnings yield (EBIT / enterprise value) and return on capital (EBIT / (net working capital + net fixed assets)).", "es": "Ordenar por rentabilidad del beneficio (EBIT / valor de la empresa) y rentabilidad del capital (EBIT / (circulante neto + inmovilizado))."},
     "rules": [("Earnings yield of 8% or more. Enterprise value = market value + debt - cash and short-term investments.", "Rentabilidad del beneficio de 8 % o más. Valor de la empresa = valor de mercado + deuda - caja e inversiones a corto plazo."),
               ("Return on capital of 25% or more (net working capital counted at zero if negative).", "Rentabilidad del capital de 25 % o más (el circulante neto se cuenta como cero si es negativo)."),
               ("Financial companies and utilities are excluded, as in the book.", "Se excluyen las financieras y las de servicios públicos, como en el libro.")],
     "verdicts": {"en": "FOR: both tests pass. AGAINST: earnings yield under 4% or return on capital under 10%. WAIT: in between.", "es": "A FAVOR: pasan las dos pruebas. EN CONTRA: rentabilidad del beneficio inferior a 4 % o rentabilidad del capital inferior a 10 %. ESPERAR: el término medio."},
     "limits": {"en": "The book ranks a whole market; we use fixed thresholds so a single stock can be scored. When operating income is not tagged we use pre-tax income and say so.", "es": "El libro ordena un mercado entero; usamos umbrales fijos para poder puntuar una sola acción. Si no hay resultado operativo etiquetado, usamos el beneficio antes de impuestos y lo decimos."}},
    {"id": "templeton", "fn": m_templeton, "ini": "JT", "group": "value",
     "name": {"en": "Templeton method", "es": "Método Templeton"},
     "works": {"en": "John Templeton's published investment principles (his 'sixteen rules') and 'The Templeton Touch' (Proctor, 1983): buy at the point of maximum pessimism.", "es": "Principios de inversión publicados por John Templeton (sus 'dieciséis reglas') y 'The Templeton Touch' (Proctor, 1983): comprar en el punto de máximo pesimismo."},
     "idea": {"en": "Look for what is cheap compared with its own history: a P/E well below what investors usually paid.", "es": "Buscar lo que está barato frente a su propia historia: un PER muy inferior al que los inversores solían pagar."},
     "rules": [("Compare today's P/E with the median P/E at the last fiscal year-ends (at least 5 years).", "Comparar el PER de hoy con el PER mediano en los últimos cierres de ejercicio (al menos 5 años)."),
               ("Ratio of 0.70 or less = cheap; 1.30 or more = rich. The distance from the 52-week high is shown as context.", "Ratio de 0,70 o menos = barata; 1,30 o más = cara. La distancia al máximo de 52 semanas se muestra como contexto.")],
     "verdicts": {"en": "FOR: ratio of 0.70 or less. AGAINST: ratio of 1.30 or more. WAIT: in between or no P/E.", "es": "A FAVOR: ratio de 0,70 o menos. EN CONTRA: ratio de 1,30 o más. ESPERAR: el término medio o sin PER."},
     "limits": {"en": "Templeton also looked worldwide; we only compare a company with itself. A low P/E can be a value trap.", "es": "Templeton también miraba todo el mundo; nosotros solo comparamos la empresa consigo misma. Un PER bajo puede ser una trampa de valor."}},
    {"id": "klarman", "fn": m_klarman, "ini": "SK", "group": "value",
     "name": {"en": "Klarman method", "es": "Método Klarman"},
     "works": {"en": "'Margin of Safety' (1991) and Baupost Group's published letters: buy only with a wide gap to a conservative value.", "es": "'Margin of Safety' (1991) y las cartas publicadas de Baupost Group: comprar solo con un gran margen frente a un valor conservador."},
     "idea": {"en": "Estimate a cautious value and demand a discount big enough to cover errors.", "es": "Estimar un valor prudente y exigir un descuento lo bastante grande para cubrir errores."},
     "rules": [("Conservative value = the lower of the site's discounted-cash-flow value and its bearish scenario.", "Valor conservador = el menor entre el valor por flujo de caja descontado de la web y su escenario bajista."),
               ("Margin of safety of 30% or more (price at least 30% below the conservative value).", "Margen de seguridad de 30 % o más (precio al menos 30 % por debajo del valor conservador)."),
               ("The site's reliability seal must not be 'low'.", "El sello de fiabilidad de la web no puede ser 'baja'.")],
     "verdicts": {"en": "FOR: margin of safety of 30% or more and reliability not low. AGAINST: price above the conservative value. WAIT: in between.", "es": "A FAVOR: margen de seguridad de 30 % o más y fiabilidad no baja. EN CONTRA: precio por encima del valor conservador. ESPERAR: el término medio."},
     "limits": {"en": "The value comes from the site's own model, with its assumptions; a different model could give a different margin.", "es": "El valor sale del modelo propio de la web, con sus supuestos; otro modelo podría dar otro margen."}},
    {"id": "bogle", "fn": m_bogle, "ini": "JB", "group": "index",
     "name": {"en": "Bogle method", "es": "Método Bogle"},
     "works": {"en": "'The Little Book of Common Sense Investing' (2007) and 'Common Sense on Mutual Funds' (1999): low-cost broad index funds beat most stock pickers.", "es": "'El pequeño libro para invertir con sentido común' (2007) y 'Common Sense on Mutual Funds' (1999): los fondos indexados amplios y baratos baten a la mayoría de los selectores de acciones."},
     "idea": {"en": "The default is the index. A single stock is justified only if it is clearly exceptional.", "es": "Lo normal es el índice. Una sola acción solo se justifica si es claramente excepcional."},
     "rules": [("Price change per year over 5 years against the S&P 500 (SPY), price only, no dividends.", "Variación anual del precio en 5 años frente al S&P 500 (SPY), solo precio, sin dividendos."),
               ("Exceptional means all three: beat the index by 5 points a year or more, EPS growth of 15% a year or more, and P/E not above its own median.", "Excepcional significa las tres: superar al índice en 5 puntos al año o más, crecimiento del BPA de 15 % al año o más y PER no superior a su mediana.")],
     "verdicts": {"en": "FOR: clearly exceptional (all three). AGAINST: lagged the index by 5 points a year or more. WAIT: everything else (the default).", "es": "A FAVOR: claramente excepcional (las tres). EN CONTRA: perdió 5 puntos al año o más frente al índice. ESPERAR: todo lo demás (lo habitual)."},
     "limits": {"en": "Past returns do not predict future ones; dividends are not included in either side.", "es": "La rentabilidad pasada no predice la futura; los dividendos no están incluidos en ninguno de los dos lados."}},
    {"id": "dreman", "fn": m_dreman, "ini": "DD", "group": "value",
     "name": {"en": "Dreman method", "es": "Método Dreman"},
     "works": {"en": "'Contrarian Investment Strategies: The Next Generation' (1998): low P/E, P/B, P/CF and a good yield among sound companies.", "es": "'Contrarian Investment Strategies: The Next Generation' (1998): PER, P/VC y P/CF bajos y buena rentabilidad entre empresas sólidas."},
     "idea": {"en": "Buy what the market dislikes but that is financially sound, using simple cheapness ratios.", "es": "Comprar lo que el mercado rechaza pero es financieramente sólido, con ratios sencillos de baratura."},
     "rules": [("P/E of 15 or less.", "PER de 15 o menos."), ("P/B of 2 or less.", "P/VC de 2 o menos."),
               ("Free-cash-flow yield of 6% or more.", "Rentabilidad por caja libre de 6 % o más."), ("Dividend yield of 2% or more.", "Rentabilidad por dividendo de 2 % o más."),
               ("Strength gate: return on equity of 12% or more and debt / equity of 1 or less.", "Filtro de solidez: rentabilidad sobre patrimonio de 12 % o más y deuda / patrimonio de 1 o menos.")],
     "verdicts": {"en": "FOR: P/E of 15 or less, at least 3 of the 4 cheapness tests and the strength gate not failed. AGAINST: P/E above 25. WAIT: the rest.", "es": "A FAVOR: PER de 15 o menos, al menos 3 de las 4 pruebas de baratura y sin fallar el filtro de solidez. EN CONTRA: PER superior a 25. ESPERAR: el resto."},
     "limits": {"en": "Dreman ranked whole markets by quintiles; we use fixed numbers. We do not measure how out of favour a stock is.", "es": "Dreman ordenaba mercados enteros por quintiles; nosotros usamos cifras fijas. No medimos cuánto rechazo hay hacia una acción."}},
    {"id": "oneil", "fn": m_oneil, "ini": "WO", "group": "momentum",
     "name": {"en": "O'Neil method (CAN SLIM)", "es": "Método O'Neil (CAN SLIM)"},
     "works": {"en": "'How to Make Money in Stocks' (1988): the CAN SLIM checklist.", "es": "'Cómo ganar dinero en bolsa' (1988): la lista CAN SLIM."},
     "idea": {"en": "Back leaders: fast earnings growth, near new highs, outperforming the market, in a healthy market.", "es": "Apostar por líderes: beneficios que crecen rápido, cerca de máximos, que baten al mercado, en un mercado sano."},
     "rules": [("C: EPS up 25% or more in the latest year (annual, not quarterly).", "C: BPA con alza de 25 % o más en el último año (anual, no trimestral)."),
               ("A: EPS up 25% a year or more over 3 years.", "A: BPA con alza de 25 % al año o más en 3 años."),
               ("N: price within 15% of its 52-week high.", "N: precio a menos de 15 % de su máximo de 52 semanas."),
               ("S: share count not rising over 3 years.", "S: el número de acciones no sube en 3 años."),
               ("L: beat the S&P 500 by 10 points or more over 12 months.", "L: supera al S&P 500 en 10 puntos o más en 12 meses."),
               ("M: S&P 500 above its 200-day average.", "M: S&P 500 por encima de su media de 200 sesiones."),
               ("I (institutional sponsorship) is not scored: no free ownership data here.", "La I (respaldo institucional) no se puntúa: aquí no hay datos de propiedad gratuitos.")],
     "verdicts": {"en": "FOR: 5 or 6 of the 6 scored letters pass. AGAINST: 2 or fewer pass. WAIT: 3 or 4.", "es": "A FAVOR: pasan 5 o 6 de las 6 letras puntuadas. EN CONTRA: pasan 2 o menos. ESPERAR: 3 o 4."},
     "limits": {"en": "O'Neil used quarterly earnings and relative-strength ranks across the market; we use annual data and a plain comparison with the index.", "es": "O'Neil usaba beneficios trimestrales y rankings de fuerza relativa en todo el mercado; nosotros usamos datos anuales y una comparación sencilla con el índice."}},
    {"id": "piotroski", "fn": m_piotroski, "ini": "JP", "group": "quality",
     "name": {"en": "Piotroski F-score", "es": "Puntuación F de Piotroski"},
     "works": {"en": "Joseph Piotroski, 'Value Investing: The Use of Historical Financial Statement Information to Separate Winners from Losers', Journal of Accounting Research (2000).", "es": "Joseph Piotroski, 'Value Investing: The Use of Historical Financial Statement Information to Separate Winners from Losers', Journal of Accounting Research (2000)."},
     "idea": {"en": "Nine yes/no accounting tests on profitability, leverage and efficiency tell strengthening companies from weakening ones.", "es": "Nueve pruebas contables de sí/no sobre rentabilidad, apalancamiento y eficiencia separan a las empresas que mejoran de las que empeoran."},
     "rules": [("Profitability (4): return on assets positive; operating cash flow positive; return on assets up; cash flow above net income.", "Rentabilidad (4): rentabilidad de los activos positiva; flujo de caja operativo positivo; rentabilidad de los activos al alza; caja operativa superior al beneficio neto."),
               ("Leverage and liquidity (3): long-term debt / assets down; current ratio up; share count not up more than 0.5%.", "Apalancamiento y liquidez (3): deuda a largo plazo / activos a la baja; ratio de liquidez al alza; número de acciones sin subir más de 0,5 %."),
               ("Efficiency (2): gross margin up; asset turnover up.", "Eficiencia (2): margen bruto al alza; rotación de activos al alza.")],
     "verdicts": {"en": "FOR: score of 8-9 (or 85% or more when fewer tests can be computed, minimum 7 testable). AGAINST: 3 or less (34% or less). WAIT: the middle.", "es": "A FAVOR: puntuación de 8-9 (o 85 % o más si se pueden calcular menos pruebas, mínimo 7). EN CONTRA: 3 o menos (34 % o menos). ESPERAR: el tramo medio."},
     "limits": {"en": "The score measures change in financial health, not price: it says nothing about whether the stock is cheap. Weighted diluted shares are used for dilution.", "es": "La puntuación mide el cambio en la salud financiera, no el precio: no dice si la acción está barata. Para la dilución se usan las acciones diluidas medias."}},
    {"id": "dorsey", "fn": m_dorsey, "ini": "PD", "group": "quality",
     "name": {"en": "Dorsey / Morningstar moat", "es": "Foso de Dorsey / Morningstar"},
     "works": {"en": "Pat Dorsey, 'The Little Book That Builds Wealth' (2008) and Morningstar's published economic-moat framework.", "es": "Pat Dorsey, 'The Little Book That Builds Wealth' (2008) y el marco de foso económico publicado por Morningstar."},
     "idea": {"en": "A durable competitive advantage shows up as returns above the cost of capital that last, plus pricing power and stable margins.", "es": "Una ventaja competitiva duradera se nota en rentabilidades que superan el coste del capital y se mantienen, con poder de precio y márgenes estables."},
     "rules": [("ROIC of 12% or more in nearly every one of the last 5 years (our stand-in for the cost of capital).", "ROIC de 12 % o más en casi todos los últimos 5 años (nuestra aproximación al coste del capital)."),
               ("Pricing power: gross margin of 40% or more, or operating margin of 20% or more.", "Poder de precio: margen bruto de 40 % o más, o margen operativo de 20 % o más."),
               ("Stable margins: operating margin spread of 3 points or less over 5 years.", "Márgenes estables: dispersión del margen operativo de 3 puntos o menos en 5 años."),
               ("Free cash flow of 80% or more of net income.", "Caja libre de 80 % o más del beneficio neto."),
               ("Revenue up in at least 4 of the last 5 years.", "Ingresos al alza en al menos 4 de los últimos 5 años."),
               ("If the evidence is strong, price at or within 5% above the site's intrinsic value.", "Si la evidencia es fuerte, precio igual o hasta 5 % por encima del valor intrínseco de la web.")],
     "verdicts": {"en": "FOR: 4 or more moat tests pass and the price is within 5% above (or below) intrinsic value. WAIT: strong evidence but a higher price, or 2-3 tests pass. AGAINST: 1 or none pass.", "es": "A FAVOR: pasan 4 o más pruebas de foso y el precio está hasta 5 % por encima (o por debajo) del valor intrínseco. ESPERAR: evidencia fuerte con precio más alto, o pasan 2-3 pruebas. EN CONTRA: pasa 1 o ninguna."},
     "limits": {"en": "Numbers only show the effects of a moat; the cause (brand, network, switching costs, cost edge) needs human judgement.", "es": "Las cifras solo muestran los efectos de un foso; la causa (marca, red, costes de cambio, ventaja de costes) requiere criterio humano."}},
]
GROUPS = {"quality": ("quality", "calidad"), "value": ("value", "valor")}


def evaluate(c, d):
    """Aplica los 13 métodos. Devuelve la lista de resultados en el orden de METHODS."""
    out = []
    for m in METHODS:
        try:
            r = m["fn"](c, d)
        except Exception as ex:  # noqa: BLE001 - un fallo en un método no tumba la tabla
            x = dict(d)
            r = _lacking(x, "internal error while computing (" + type(ex).__name__ + ")", "error interno al calcular (" + type(ex).__name__ + ")")
        r["id"], r["ini"] = m["id"], m["ini"]
        r["name"] = m["name"]
        out.append(r)
    return out


def tally(results):
    t = {FOR: 0, WAIT: 0, AGAINST: 0, "insufficient": 0}
    for r in results:
        t[r["verdict"]] += 1
        if r.get("insufficient"):
            t["insufficient"] += 1
    return t


QUALITY = ("munger", "fisher", "dorsey", "piotroski", "buffett")
VALUE = ("graham", "klarman", "templeton", "dreman", "greenblatt", "lynch")


def consensus(results):
    """Una línea de consenso, determinista, según el reparto de veredictos."""
    v = {r["id"]: r["verdict"] for r in results}
    t = tally(results)
    q = sum(1 for k in QUALITY if v.get(k) == FOR)
    va = sum(1 for k in VALUE if v.get(k) == FOR)
    qa = sum(1 for k in QUALITY if v.get(k) == AGAINST)
    vaa = sum(1 for k in VALUE if v.get(k) == AGAINST)
    ins = t["insufficient"]
    if ins >= 7:
        return {"en": "Too little data to read this stock", "es": "Muy pocos datos para leer esta acción"}
    if t[FOR] >= 8:
        return {"en": "Broad support: the table leans clearly in favour", "es": "Apoyo amplio: la mesa se inclina claramente a favor"}
    if t[AGAINST] >= 8:
        return {"en": "Broad rejection: the table leans clearly against", "es": "Rechazo amplio: la mesa se inclina claramente en contra"}
    if q >= 3 and va >= 3:
        return {"en": "Quality at a fair price: support from both camps", "es": "Calidad a buen precio: apoyo de los dos bandos"}
    if q >= 2 and va <= 1 and vaa >= 2:
        return {"en": "Good company, demanding price", "es": "Buena empresa, precio exigente"}
    if va >= 3 and q <= 1:
        return {"en": "Looks cheap, but quality is questioned", "es": "Parece barata, pero se cuestiona su calidad"}
    if t[AGAINST] >= 5 and t[FOR] <= 1:
        return {"en": "More doubts than support", "es": "Más dudas que apoyos"}
    if t[WAIT] >= 8:
        return {"en": "Mostly waiting: no clear edge either way", "es": "Mayoría en espera: sin ventaja clara en ningún sentido"}
    return {"en": "Mixed table: no clear consensus", "es": "Mesa dividida: sin consenso claro"}
