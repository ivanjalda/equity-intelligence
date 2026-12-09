# -*- coding: utf-8 -*-
"""Motor de mantenimiento: mira la web y los motores, arregla solo lo que puede y avisa solo si no puede.
Escribe data/mantenimiento.json (lo muestra 'Mi espacio')."""
import json, os, re, subprocess, sys, urllib.request, urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HOY = date.today()
SITIO = "https://equityintrinsic.com"
PAGINAS = ["/", "/en/", "/aprender.html", "/como-funciona.html", "/mesa-de-las-leyendas/", "/en/legends-table/", "/riesgo.html", "/aviso-legal.html", "/privacidad.html", "/cookies.html", "/sitemap.xml", "/robots.txt"]
estado = {"fecha": str(HOY), "hora": datetime.now(timezone.utc).strftime("%H:%M UTC"), "revisadas": 0, "arreglado": [], "pendiente": [], "ok": []}


def sh(*a, check=False):
    return subprocess.run(a, capture_output=True, text=True, check=check)


def get(url, t=25):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "EquityMantenimiento/1.0", "Cache-Control": "no-cache"}), timeout=t)
        return r.status, r.read()
    except Exception as e:
        return getattr(e, "code", 0), b""


def revisar(n=1):
    estado["revisadas"] += n


# 1) La web responde y no está vacía
for p in PAGINAS:
    revisar()
    st, body = get(SITIO + p + ("?m=" + str(HOY) if p.endswith("/") else ""))
    if st != 200 or len(body) < (20 if p.endswith(".txt") else 300):
        st2, body2 = get(SITIO + p)   # un segundo intento: a veces es un corte pasajero
        if st2 != 200 or len(body2) < (20 if p.endswith(".txt") else 300):
            estado["pendiente"].append(f"La página {p} no responde bien (código {st2}).")
            continue
    estado["ok"].append(p)

# 2) El código de la web no está roto (si un cambio la rompe, se vuelve a la última versión buena)
def js_ok(path):
    h = Path(path).read_text(encoding="utf-8")
    bloques = [b for a, b in re.findall(r"<script([^>]*)>(.*?)</script>", h, re.S) if "src=" not in a and not re.search(r'type="(?!text/javascript|module)', a)]
    for i, b in enumerate(bloques):
        if "{" not in b:
            continue
        tmp = Path(f"/tmp/b{i}.js"); tmp.write_text(b, encoding="utf-8")
        r = sh("node", "--check", str(tmp))
        if r.returncode != 0 and "SyntaxError" in r.stderr:
            return False, r.stderr.splitlines()[0:3]
    return True, []

for f in ["index.html", "en/index.html"]:
    revisar()
    if not Path(f).exists():
        estado["pendiente"].append(f"Falta {f}"); continue
    ok, why = js_ok(f)
    if ok:
        continue
    # intenta volver a la última versión que sí funcionaba
    arreglado = False
    log = sh("git", "log", "--format=%H", "-n", "15", "--", f).stdout.split()
    for h in log[1:]:
        old = sh("git", "show", f"{h}:{f}").stdout
        Path("/tmp/prueba.html").write_text(old, encoding="utf-8")
        ok2, _ = js_ok("/tmp/prueba.html")
        if ok2:
            Path(f).write_text(old, encoding="utf-8")
            estado["arreglado"].append(f"{f} tenía un error de código: se ha vuelto a la versión buena {h[:7]}.")
            arreglado = True
            break
    if not arreglado:
        estado["pendiente"].append(f"{f} tiene un error de código y no he encontrado una versión buena anterior.")

# 3) Los motores han corrido y no han fallado (si fallaron, se repiten una vez)
token = os.environ.get("GH_TOKEN")
repo = os.environ.get("GITHUB_REPOSITORY", "ivanjalda/equity-intelligence")
prev = {}
try:
    prev = json.loads(Path("data/mantenimiento.json").read_text(encoding="utf-8"))
except Exception:
    pass
repetidos = set(prev.get("repetidos", []))
if token:
    r = sh("gh", "api", f"repos/{repo}/actions/runs?per_page=40&status=failure")
    try:
        runs = json.loads(r.stdout).get("workflow_runs", [])
    except Exception:
        runs = []
    limite = datetime.now(timezone.utc) - timedelta(hours=30)
    for run in runs:
        revisar()
        t = datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
        if t < limite or run["name"].startswith("Mantenimiento") or run["name"].startswith("Mejora"):
            continue
        rid = str(run["id"])
        if run["name"].startswith("Revisión automática"):
            continue   # esa revisión la arregla este motor (más abajo)
        if rid in repetidos:
            estado["pendiente"].append(f"«{run['name']}» falló otra vez tras repetirla.")
        else:
            x = sh("gh", "run", "rerun", rid, "--failed", "-R", repo)
            repetidos.add(rid)
            estado["arreglado"].append(f"«{run['name']}» había fallado: la he vuelto a lanzar." if x.returncode == 0 else f"«{run['name']}» falló y no he podido relanzarla.")

# 4) Los datos están al día (si no, se lanza el motor)
try:
    v = json.loads(Path("data/valuations.json").read_text(encoding="utf-8"))
    act = datetime.strptime(str(v.get("updated"))[:10], "%Y-%m-%d").date()
    dias = (HOY - act).days
    revisar()
    habil = HOY.weekday() < 5 or dias > 3
    if dias > 3 and habil:
        if token and sh("gh", "workflow", "run", "engine.yml", "-R", repo).returncode == 0:
            estado["arreglado"].append(f"Las valoraciones tenían {dias} días: he lanzado el motor.")
        else:
            estado["pendiente"].append(f"Las valoraciones tienen {dias} días y no he podido lanzar el motor.")
    items = v.get("items", {})
    lista = [l.split()[0].upper() for l in Path("tickers.txt").read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    sin = [t for t in lista if items.get(t, {}).get("type", "ACCIONES") == "ACCIONES" and (t not in items or not any(isinstance(items[t].get(k), (int, float)) and items[t].get(k) > 0 for k in ("dcf", "graham", "multiples", "pb", "gnum", "ps")) and not items[t].get("assess"))]
    estado["lista"] = len(lista); estado["sin_analisis"] = sin; estado["analizados"] = len(lista) - len(sin)
    if sin:
        estado["pendiente"].append("Sin análisis en la lista principal: " + ", ".join(sin))
except Exception as e:
    estado["pendiente"].append(f"No pude leer las valoraciones ({e}).")

# 5) Arreglo conocido de la revisión de enlaces (las rutas que empiezan por /)
try:
    s = Path("scripts/auditoria.py").read_text(encoding="utf-8")
    if "(root / dest).exists()" in s:
        Path("scripts/auditoria.py").write_text(s.replace("(root / dest).exists()", '(root / dest.lstrip("/")).exists()'), encoding="utf-8")
        estado["arreglado"].append("La revisión de enlaces daba falsos fallos con las páginas en inglés: corregida.")
except Exception:
    pass

estado["repetidos"] = sorted(repetidos)[-60:]
estado["resumen"] = "Todo en orden" if not estado["pendiente"] else f"{len(estado['pendiente'])} cosas por revisar"
Path("data").mkdir(exist_ok=True)
Path("data/mantenimiento.json").write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")

# 6) Aviso por Telegram solo si queda algo sin resolver
tk, ch = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
if estado["pendiente"] and tk and ch:
    txt = "Equity Intrinsic – mantenimiento\n" + "\n".join("• " + p for p in estado["pendiente"][:8])
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{tk}/sendMessage", data=urllib.parse.urlencode({"chat_id": ch, "text": txt}).encode(), timeout=20)
    except Exception:
        pass
print(json.dumps({k: estado[k] for k in ("revisadas", "arreglado", "pendiente")}, ensure_ascii=False, indent=1))
