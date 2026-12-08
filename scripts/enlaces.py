# -*- coding: utf-8 -*-
"""Vigilante de enlaces: abre cada dirección del mapa del sitio y apunta cuántas responden bien.
Resultado en data/enlaces.json (fecha, total, buenas, rotas). Solo lectura de la web pública."""
import json, re, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

SITIO = "https://equityintrinsic.com"
tx = Path("sitemap.xml").read_text(encoding="utf-8")
urls = re.findall(r"<loc>([^<]+)</loc>", tx)[:1500]


def probar(u):
    try:
        rq = urllib.request.Request(u, headers={"User-Agent": "EquityIntrinsic-Vigilante/1.0"})
        with urllib.request.urlopen(rq, timeout=20) as r:
            return u, r.status
    except urllib.error.HTTPError as e:
        return u, e.code
    except Exception:
        return u, 0


with ThreadPoolExecutor(12) as ex:
    res = list(ex.map(probar, urls))
rotas = [{"url": u, "estado": s} for u, s in res if s != 200]
out = {"fecha": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "total": len(res),
       "buenas": len(res) - len(rotas), "rotas": rotas[:50]}
Path("data/enlaces.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{out['buenas']}/{out['total']} direcciones responden bien; rotas: {len(rotas)}")
