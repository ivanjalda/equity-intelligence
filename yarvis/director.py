#!/usr/bin/env python3
"""
DIRECTOR DEL NEGOCIO (versión común para Community16) — conecta este negocio con YARVIS.

Qué hace (solo Python estándar, gratis, sin claves nuevas):
1. Lee las últimas ejecuciones de las automatizaciones de ESTE repositorio.
2. Comprueba que la web responde y qué tiene la portada (botón de cobro, enlaces a redes).
3. Lee qué canales tiene configurados (Meta, TikTok, YouTube, Pinterest, Bing, Amazon...).
4. Escribe yarvis/estado.json para que YARVIS lo lea.
5. Lee yarvis/ordenes.json y ejecuta solo las órdenes SEGURAS (informe, auditoria).
   Cualquier otra queda como «requiere_autorizacion» y no se hace nada.

Reglas fijas:
- Solo este negocio. No lee ni toca otros negocios.
- No crea, cambia, publica ni borra productos, precios, pagos, textos ni configuraciones.
- Solo escribe en yarvis/estado.json y yarvis/resultados.json.
- No envía mensajes de Telegram: YARVIS junta los avisos de todos los negocios en uno solo.
- Nunca publica claves ni cifras de cobros (el repositorio puede ser público).
"""

import glob
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

VERSION = 1
NOW = datetime.now(timezone.utc)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YARVIS_DIR = os.path.join(ROOT, "yarvis")
REPO = os.environ.get("GITHUB_REPOSITORY", "")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ORDENES_SEGURAS = {"informe", "auditoria"}

# Canales que debe tener una empresa completa. Se detectan por los nombres de las
# conexiones que usan sus automatizaciones (nunca se leen los valores de las claves).
CANALES = {
    "stripe": r"STRIPE",
    "meta": r"META_|FB_|IG_|FACEBOOK|INSTAGRAM",
    "threads": r"THREADS",
    "tiktok": r"TIKTOK",
    "youtube": r"YOUTUBE|YT_",
    "pinterest": r"PINTEREST",
    "bing": r"BING|MICROSOFT_ADS|MSADS",
    "amazon": r"AMAZON|KDP",
    "google_merchant": r"MERCHANT|CONTENT_API|GOOGLE_SHOPPING",
    "correo": r"BREVO|SENDINBLUE|MAILCHIMP",
    "telegram": r"TELEGRAM",
}
REDES_EN_WEB = {
    "instagram": r"instagram\.com/[A-Za-z0-9_.]+",
    "facebook": r"facebook\.com/[A-Za-z0-9_.\-]+",
    "tiktok": r"tiktok\.com/@[A-Za-z0-9_.]+",
    "youtube": r"youtube\.com/(?:@|c/|channel/)[A-Za-z0-9_\-]+",
    "pinterest": r"pinterest\.[a-z.]+/[A-Za-z0-9_]+",
    "threads": r"threads\.net/@[A-Za-z0-9_.]+",
}


def leer_json(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto


def guardar(nombre, obj):
    os.makedirs(YARVIS_DIR, exist_ok=True)
    with open(os.path.join(YARVIS_DIR, nombre), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def api(ruta):
    if not (TOKEN and REPO):
        return None
    req = urllib.request.Request("https://api.github.com/repos/" + REPO + ruta, headers={
        "Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
        "User-Agent": "director-community16"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def horas_desde(iso):
    try:
        return round((NOW - datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds() / 3600, 1)
    except Exception:
        return None


def automatizaciones():
    """Último resultado de cada automatización y cuántas de las últimas 10 fallaron."""
    datos = api("/actions/runs?per_page=100") or {}
    por_wf = {}
    for run in datos.get("workflow_runs", []):
        nombre = os.path.basename(run.get("path") or run.get("name") or "?")
        if nombre in ("pages-build-deployment", "dynamic") or run.get("status") != "completed":
            continue
        d = por_wf.setdefault(nombre, {"resultado": run.get("conclusion"), "fecha": run.get("updated_at"),
                                       "ultimas": []})
        if len(d["ultimas"]) < 10:
            d["ultimas"].append(run.get("conclusion"))
    salida = {}
    for nombre, d in por_wf.items():
        salida[nombre] = {"resultado": d["resultado"], "fecha": d["fecha"],
                          "fallos_recientes": sum(1 for c in d["ultimas"] if c == "failure")}
    return salida


def programadas():
    """Automatizaciones que existen en el repositorio y cada cuánto se ejecutan."""
    lista = {}
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.y*ml"))):
        txt = open(f, encoding="utf-8", errors="ignore").read()
        lista[os.path.basename(f)] = re.findall(r"cron:\s*['\"]([^'\"]+)", txt)
    return lista


def canales_configurados():
    nombres = set()
    for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.y*ml")):
        nombres |= set(re.findall(r"secrets\.([A-Z0-9_]+)", open(f, encoding="utf-8", errors="ignore").read()))
    return {canal: any(re.search(p, n) for n in nombres) for canal, p in CANALES.items()}


def dominio_y_url(ficha):
    dominio = None
    for c in [os.path.join(ROOT, "CNAME")] + glob.glob(os.path.join(ROOT, "*", "CNAME")):
        try:
            dominio = open(c, encoding="utf-8").read().strip() or None
            if dominio:
                break
        except Exception:
            pass
    url = ("https://" + dominio + "/") if dominio else (ficha.get("url") or "")
    return dominio, url


def revisar_web(url):
    if not url:
        return {"responde": None}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "director-community16"})
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read(1_500_000).decode("utf-8", "replace")
            codigo = r.status
    except Exception as e:
        return {"responde": False, "error": str(e)[:120]}
    cobro = bool(re.search(r"buy\.stripe\.com|checkout\.stripe\.com|stripe\.com/pay", html))
    redes = {k: bool(re.search(p, html, re.I)) for k, p in REDES_EN_WEB.items()}
    return {"responde": codigo == 200, "codigo": codigo, "boton_cobro_en_portada": cobro,
            "redes_enlazadas": redes}


def detectar_problemas(ejec, web, dominio, canales):
    p = []
    if web.get("responde") is False:
        p.append(("critico", "web_caida", "La web no responde"))
    for wf, d in ejec.items():
        if d.get("resultado") == "failure":
            p.append(("alto", "fallo_" + wf, f"La última ejecución de {wf} falló"))
        elif d.get("fallos_recientes", 0) >= 3:
            p.append(("medio", "inestable_" + wf, f"{wf} falló {d['fallos_recientes']} de sus 10 últimas ejecuciones"))
    if not ejec:
        p.append(("medio", "sin_ejecuciones", "No se ven ejecuciones recientes de sus automatizaciones"))
    # Lo que falta para ser una empresa completa (no son fallos: son tareas pendientes).
    pend = []
    if not dominio:
        pend.append(("dominio", "Falta dominio propio"))
    if web.get("responde") and not web.get("boton_cobro_en_portada") and not canales.get("stripe"):
        pend.append(("cobro", "Falta un sistema de cobro"))
    for canal, texto in (("meta", "Instagram y Facebook"), ("tiktok", "TikTok"), ("youtube", "YouTube"),
                         ("pinterest", "Pinterest"), ("bing", "Bing")):
        if not canales.get(canal):
            pend.append((canal, f"Falta publicación automática en {texto}"))
    problemas = [{"gravedad": g, "codigo": c, "texto": t} for g, c, t in p]
    pendientes = [{"codigo": c, "texto": t} for c, t in pend]
    return problemas, pendientes


def procesar_ordenes(estado):
    ordenes = leer_json(os.path.join(YARVIS_DIR, "ordenes.json"), {}).get("ordenes", [])
    previos = leer_json(os.path.join(YARVIS_DIR, "resultados.json"), {}).get("resultados", [])
    hechas = {r.get("id") for r in previos}
    nuevos = []
    for o in ordenes:
        oid = str(o.get("id") or "")
        if not oid or oid in hechas:
            continue
        accion = o.get("accion")
        if accion in ORDENES_SEGURAS:
            res = {"id": oid, "accion": accion, "estado": "hecha",
                   "resumen": f"{len(estado['problemas'])} problemas, {len(estado['pendientes'])} tareas pendientes"}
        else:
            res = {"id": oid, "accion": accion, "estado": "requiere_autorizacion"}
        res["fecha"] = NOW.isoformat(timespec="seconds")
        nuevos.append(res)
    if nuevos:
        guardar("resultados.json", {"negocio": estado["negocio"], "resultados": (previos + nuevos)[-200:]})
    return nuevos


def main():
    ficha = leer_json(os.path.join(YARVIS_DIR, "negocio.json"), {})
    negocio = ficha.get("nombre") or REPO.split("/")[-1]
    dominio, url = dominio_y_url(ficha)
    ejec = automatizaciones()
    web = revisar_web(url)
    canales = canales_configurados()
    problemas, pendientes = detectar_problemas(ejec, web, dominio, canales)
    estado = {
        "negocio": negocio,
        "repo": REPO.split("/")[-1],
        "director": "comun",
        "director_version": VERSION,
        "actualizado": NOW.isoformat(timespec="seconds"),
        "dominio": dominio,
        "web": dict(web, url=url),
        "canales": canales,
        "automatizaciones": programadas(),
        "ejecuciones": ejec,
        "problemas": problemas,
        "pendientes": pendientes,
    }
    resultados = procesar_ordenes(estado)
    guardar("estado.json", estado)
    print(f"[director] {negocio}: {len(ejec)} automatizaciones vistas · {len(problemas)} problemas · "
          f"{len(pendientes)} pendientes · {len(resultados)} órdenes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
