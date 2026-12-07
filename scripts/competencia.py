#!/usr/bin/env python3
"""Aprender de la competencia usando SOLO fuentes públicas.

Para cada web de data/competencia_fuentes.json (editable):
  - respeta su robots.txt (si no deja, no se mira),
  - lee su mapa del sitio público (sitemap.xml) y la portada (título, descripción, títulos H1),
  - cuenta qué secciones tiene (primer tramo de la dirección).
Compara con NUESTRO mapa del sitio y apunta qué secciones tienen varias webs de la competencia y
nosotros no. No copia textos, imágenes ni datos: solo estructura pública. Pocas peticiones, con
nombre de bot claro. Escribe data/competencia.json y avisa a Telegram solo si aparece una idea nueva.
"""
import re
import sys
import urllib.parse
import urllib.robotparser

import c16lib as c

AGENTE = "Community16-Competencia/1.0 (+%s)" % c.SITIO
MAX_URLS = 5000


def permitido(base, ruta):
    rp = urllib.robotparser.RobotFileParser()
    try:
        code, txt = c.http(base + "/robots.txt", cabeceras={"User-Agent": AGENTE}, timeout=15)
        if code == 200 and isinstance(txt, str):
            rp.parse(txt.splitlines())
        elif code in (401, 403):
            return False
        else:
            return True
    except Exception:  # noqa: BLE001
        return True
    return rp.can_fetch(AGENTE, base + ruta)


def secciones(urls, base):
    cuenta = {}
    host = urllib.parse.urlparse(base).netloc
    for u in urls[:MAX_URLS]:
        p = urllib.parse.urlparse(u)
        if p.netloc.replace("www.", "") != host.replace("www.", ""):
            continue
        partes = [x for x in p.path.split("/") if x]
        if partes and not re.fullmatch(r"[a-z]{2}(-[a-z]{2})?", partes[0]):
            seg = partes[0]
        elif len(partes) > 1:
            seg = partes[1]
        else:
            continue
        seg = re.sub(r"\.(html?|php)$", "", seg.lower())
        if 2 < len(seg) < 40:
            cuenta[seg] = cuenta.get(seg, 0) + 1
    return cuenta


def urls_de_sitemap(base):
    code, txt = c.http(base + "/sitemap.xml", cabeceras={"User-Agent": AGENTE}, timeout=20)
    if code != 200 or not isinstance(txt, str):
        return []
    urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", txt)
    sub = [u for u in urls if u.endswith(".xml")][:3]
    planas = [u for u in urls if not u.endswith(".xml")]
    for s in sub:
        code, t2 = c.http(s, cabeceras={"User-Agent": AGENTE}, timeout=20)
        if code == 200 and isinstance(t2, str):
            planas += [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", t2) if not u.endswith(".xml")]
    return planas


def portada(base):
    code, h = c.http(base + "/", cabeceras={"User-Agent": AGENTE}, timeout=20)
    if code != 200 or not isinstance(h, str):
        return {}
    t = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
    d = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)', h, re.I)
    h1 = re.findall(r"<h1[^>]*>(.*?)</h1>", h, re.S | re.I)
    limpio = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()[:160]
    return {"titulo": limpio(t.group(1)) if t else "", "descripcion": limpio(d.group(1)) if d else "",
            "h1": [limpio(x) for x in h1[:3]]}


def nuestras():
    try:
        with open(c.RAIZ + "/sitemap.xml", encoding="utf-8") as f:
            urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", f.read())
    except OSError:
        return {}
    return secciones(urls, c.SITIO)


def main():
    fuentes = c.cargar("competencia_fuentes.json", {"fuentes": []}).get("fuentes", [])
    previo = c.cargar("competencia.json", {})
    nuestro = nuestras()
    resultado, faltan = {}, {}
    for base in fuentes:
        base = base.rstrip("/")
        if not permitido(base, "/sitemap.xml") or not permitido(base, "/"):
            resultado[base] = {"estado": "robots.txt no permite mirar"}
            continue
        urls = urls_de_sitemap(base)
        sec = secciones(urls, base)
        resultado[base] = {"estado": "leida", "urls_en_sitemap": len(urls), "portada": portada(base),
                           "secciones_top": sorted(sec.items(), key=lambda kv: -kv[1])[:12]}
        for s, n in sec.items():
            if n >= 5 and s not in nuestro:
                faltan.setdefault(s, []).append(base)
    ideas = sorted(({"seccion": s, "webs": len(w), "ejemplos": w[:3]} for s, w in faltan.items() if len(w) >= 2),
                   key=lambda x: -x["webs"])[:10]
    salida = {"negocio": c.NEGOCIO, "generado": c.ahora().isoformat(timespec="seconds"),
              "fuentes": resultado, "ideas_secciones_que_nos_faltan": ideas,
              "nota": "Solo estructura pública (sitemap y portada). No se copia contenido."}
    c.guardar("competencia.json", salida)
    nuevas = [i for i in ideas if i["seccion"] not in {x["seccion"] for x in previo.get("ideas_secciones_que_nos_faltan", [])}]
    print("Competencia: %d webs, %d ideas (%d nuevas)" % (len(fuentes), len(ideas), len(nuevas)))
    if nuevas and previo:
        c.telegram("🔎 %s · Idea nueva mirando webs públicas de la competencia:\n%s\n\n(Solo estructura pública; no se copia nada.)" % (
            c.NEGOCIO, "\n".join("• sección «%s» (la tienen %d webs)" % (i["seccion"], i["webs"]) for i in nuevas[:3])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
