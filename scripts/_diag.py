import sys, json, importlib.util
sys.path.insert(0, "scripts")
import engine as e
H = {"User-Agent": "EquityIntelligence contacto@equityintrinsic.com"}
for t, cik in (("DOX", 1062579), ("TSM", 1046179), ("SQM", 909037), ("PBR", 1119639)):
    try:
        facts = json.loads(e.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", H, 60))["facts"]
    except Exception as ex:
        print(t, "ERR", ex); continue
    print(t, list(facts))
    f = e.normalize_facts(facts)
    print(t, "normalized taxonomy used:", list(f), "ifrs?", "ifrs-full" in facts)
    eps, _ = e.annual(f, e.EPS_TAGS, "USD/shares")
    cfo, _ = e.annual(f, ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], "USD")
    ni, _ = e.annual(f, e.NI_TAGS, "USD")
    print(t, "EPS", list(eps.items())[-4:]); print(t, "CFO", list(cfo)[-4:]); print(t, "NI", list(ni)[-4:])
    g = f.get("us-gaap", {})
    for n in e.EPS_TAGS[:3]:
        rows = g.get(n, {}).get("units", {}).get("USD/shares", [])
        print(t, n, len(rows), sorted({(r.get("start"), r["end"], r["form"], r["filed"]) for r in rows if r["end"] >= "2025-09"})[-8:])
