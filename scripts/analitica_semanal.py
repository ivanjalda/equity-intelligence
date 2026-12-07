#!/usr/bin/env python3
"""Analítica propia y con consentimiento: recoge el resumen semanal de eventos anónimos de NUESTRA web.

Los eventos los manda analitica.js (solo si la persona pulsa «Aceptar») a nuestro worker de Cloudflare,
que cuenta por día sin guardar IP ni datos personales. Este motor pide el resumen al worker:
  ANALITICA_URL    (secreto: dirección del worker)
  ANALITICA_CLAVE  (secreto: clave de lectura del resumen)
y lo guarda en:
  data/analitica_resumen.json   últimos 14 días (visitas, embudo, lo más visto, orígenes, etiquetas)
  data/analitica_semanas.json   totales por semana (los usa la predicción semanal)
Sin esos secretos no hace nada (modo seco): no inventa ninguna cifra.
"""
import datetime
import sys

import c16lib as c

EVENTOS = ["pagina_vista", "registro", "clic_premium", "pago", "registro_abandonado"]


def semana(dia):
    y, w, _ = datetime.date.fromisoformat(dia).isocalendar()
    return "%d-W%02d" % (y, w)


def agregar(dias):
    """dias = {"AAAA-MM-DD": {"eventos": {...}, "paginas": {...}, "origenes": {...}, "campanas": {...}}}"""
    semanas, paginas, origenes, campanas = {}, {}, {}, {}
    for dia, d in dias.items():
        s = semanas.setdefault(semana(dia), {"dias": 0, **{e: 0 for e in EVENTOS}})
        s["dias"] += 1
        for e in EVENTOS:
            s[e] += int((d.get("eventos") or {}).get(e, 0))
        for k, v in (d.get("paginas") or {}).items():
            paginas[k] = paginas.get(k, 0) + int(v)
        for k, v in (d.get("origenes") or {}).items():
            origenes[k] = origenes.get(k, 0) + int(v)
        for k, v in (d.get("campanas") or {}).items():
            campanas[k] = campanas.get(k, 0) + int(v)
    return semanas, paginas, origenes, campanas


def embudo(tot):
    vis = tot.get("pagina_vista", 0)
    return {
        "visitas": vis, "registros": tot.get("registro", 0), "clics_premium": tot.get("clic_premium", 0),
        "pagos": tot.get("pago", 0), "registros_abandonados": tot.get("registro_abandonado", 0),
        "abandono_premium": max(0, tot.get("clic_premium", 0) - tot.get("pago", 0)),
        "conversion_registro_pct": round(100.0 * tot.get("registro", 0) / vis, 2) if vis else None,
    }


def main():
    url, clave = c.env("ANALITICA_URL"), c.env("ANALITICA_CLAVE")
    if not url or not clave:
        print("Analítica en seco: faltan ANALITICA_URL y ANALITICA_CLAVE (el worker aún no está activado).")
        return 0
    code, r = c.http(url.rstrip("/") + "/resumen?dias=14", cabeceras={"Authorization": "Bearer " + clave}, timeout=30)
    if code != 200 or not isinstance(r, dict) or "dias" not in r:
        print("No se pudo leer el resumen de analítica:", code, str(r)[:100])
        return 0
    semanas_nuevas, paginas, origenes, campanas = agregar(r["dias"])
    top = sorted(paginas.items(), key=lambda kv: -kv[1])[:10]
    total = {e: sum(s[e] for s in semanas_nuevas.values()) for e in EVENTOS}
    c.guardar("analitica_resumen.json", {
        "negocio": c.NEGOCIO, "generado": c.ahora().isoformat(timespec="seconds"), "dias_leidos": len(r["dias"]),
        "embudo": embudo(total), "mas_vistas": [{"pagina": k, "vistas": v} for k, v in top],
        "origenes": origenes, "campanas": campanas,
        "nota": "Eventos anónimos con consentimiento; sin IP ni datos personales.",
    })
    hist = c.cargar("analitica_semanas.json", {"semanas": {}})
    hoy_sem = semana(c.hoy())
    for s, v in semanas_nuevas.items():
        v["completa"] = v["dias"] >= 7 and s != hoy_sem
        hist["semanas"][s] = v
    for k in sorted(hist["semanas"])[:-60]:
        del hist["semanas"][k]
    c.guardar("analitica_semanas.json", hist)
    print("Analítica guardada:", len(r["dias"]), "días")
    return 0


if __name__ == "__main__":
    sys.exit(main())
