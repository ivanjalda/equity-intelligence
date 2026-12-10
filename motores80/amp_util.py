# -*- coding: utf-8 -*-
"""Utilidades comunes de la ampliación de motores (ola 150). Solo biblioteca estándar.
Todo lo que lee o escribe vive dentro de este repositorio; la configuración propia está en motores80/config.json."""
import html as _h
import json, re
from collections import Counter, defaultdict
from nucleo import *


def esc(t):
    return _h.escape(str(t), quote=True)


def md(rel, titulo, nota, cuerpo):
    """Escribe un archivo de propuesta en propuestas/<rel> (solo si cambió)."""
    return escribir(PROP / rel, md_cab(titulo, nota) + cuerpo.rstrip() + "\n")


def generadas():
    return tuple(CFG.get("generadas", []))


def es_generada(ruta):
    return ruta.startswith(generadas()) if generadas() else False


def a_mano():
    """Páginas indexables hechas a mano (las generadas por scripts se resumen aparte para no inundar los informes)."""
    return [p for p in indexables() if not es_generada(p.ruta)]


def contenido(minimo=250):
    return [p for p in a_mano() if p.palabras >= minimo and p.h1]


def agrupar(rutas, tope=25):
    """Texto compacto: carpeta -> número de páginas, más unos ejemplos."""
    c = Counter(r.rsplit("/", 1)[0] if "/" in r else "(raíz)" for r in rutas)
    L = [f"- {k}: {v} páginas" for k, v in c.most_common(12)]
    L += [f"  - ejemplo: {r}" for r in rutas[:tope]]
    return "\n".join(L)


def idioma_pag(p):
    return "es" if p.es else "en"


def ofe(es):
    """Texto de la oferta gratuita de la marca (config) en el idioma pedido."""
    return CFG.get("oferta_gratis_es" if es else "oferta_gratis_en", "Empieza gratis" if es else "Start free")


def descargo(es=True):
    return CFG.get("descargo_es" if es else "descargo_en", "")


NEG = ("no ", "nunca", "ni ", "not ", "never", "n't", "ningun", "no hay", "no existe", "there is no", "evita", "avoid", "cuidado", "mito", "myth", "falso", "false", "sin garant", "without guarantee", "cannot", "can't", "puede no", "desconf", "alarma", "olvida", "si alguien", "si un ", "if someone", "if a ", "beware", "sospech", "señal", "promete", "promises", "warning", "aviso", "promesas", "nada de", "no hay ")


def promesas(texto):
    """Frases de promesa (rentabilidad o resultados garantizados) que NO estén negadas justo antes. [(frase, contexto)]"""
    out = []
    t = texto.lower()
    for pat in CFG.get("frases_promesa", []):
        for m in re.finditer(pat, t):
            ini = max(0, m.start() - 70)
            ant = t[ini:m.start()]
            if any(n in ant for n in NEG) or any(n in t[m.end():m.end() + 25] for n in ("no es", "not a", "no garant")) or any(n in t[m.end():m.end() + 45] for n in ("alarma", "mito", "myth", "falso", "false", "engañ", "red flag", "señal")):
                continue
            out.append((m.group(0), t[max(0, m.start() - 50):m.end() + 50].replace("\n", " ")))
    return out


def seguro(texto):
    """True si un borrador no contiene promesas."""
    return not promesas(texto)


def conv_paginas():
    """Páginas de conversión (su ruta contiene alguno de los cta_urls que sean páginas)."""
    cta = []
    for c in CFG.get("cta_urls", []):
        c = c.split("#")[0].strip("/").lower()
        if c and "." not in c.replace(".html", "") and "stripe" not in c: cta.append(c.replace(".html", ""))
    return [p for p in indexables() if any(c in p.ruta.lower() for c in cta)]


def enlaces_conversion(p):
    cta = [c.lower() for c in CFG.get("cta_urls", [])]
    return [(h, t) for h, t in p.links if any(c in h.lower() for c in cta)]


def mejor_pagina(texto, es=True, excluir=()):
    """La página propia que mejor encaja con un texto (por palabras del título/h1/h2)."""
    tk = set(tokens(texto, 4)); mejor = (0, None)
    if not tk: return None
    for p in a_mano() or indexables():
        if p.es != es or p.ruta in excluir or not p.h1: continue
        campos = set(tokens(" ".join([p.titulo] + p.h1 + p.h2[:6]), 4))
        s = len(tk & campos) / len(tk)
        if s > mejor[0]: mejor = (s, p)
    return mejor[1]


def web_css():
    """Todo el CSS local (hojas enlazadas + <style>) como un texto, para comprobaciones de estilo."""
    if not hasattr(web_css, "c"):
        partes = []
        for f in todos_los_archivos():
            if f.endswith(".css"):
                try: partes.append((RAIZ / f).read_text(encoding="utf-8", errors="replace"))
                except Exception: pass
        for p in paginas()[:200]:
            partes += re.findall(r"<style[^>]*>(.*?)</style>", p.html, flags=re.S)
        web_css.c = "\n".join(partes)
    return web_css.c


def ruta_local(p, src):
    """Archivo local al que apunta un src/href relativo o del propio dominio; None si es externo."""
    r = resolver(p, src)
    return r if r and (RAIZ / r).exists() else None


def tiempo_git(patron):
    """{ruta: (primera_fecha, ultima_fecha)} de los archivos que cumplen el patrón git, en una sola pasada."""
    m = {}
    try:
        out = subprocess.run(["git", "-C", str(RAIZ), "log", "--format=@%cs", "--name-only", "--", patron], capture_output=True, text=True, timeout=60).stdout
        cur = None
        for ln in out.splitlines():
            if ln.startswith("@"): cur = ln[1:]
            elif ln.strip() and cur:
                a = m.setdefault(ln.strip(), [cur, cur]); a[0] = cur
    except Exception:
        pass
    return m


def utm2(url, red, campana="organico", medio="social"):
    """Como utm() pero respeta el fragmento (#planes): los parámetros van antes del #."""
    base, _, frag = url.partition("#")
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}utm_source={red}&utm_medium={medio}&utm_campaign={campana}" + (f"#{frag}" if frag else "")


def top_manual(n=14, idioma=None):
    """Mejores páginas escritas a mano (rotando cada día); si hay pocas, completa con las generales."""
    ps = [p for p in contenido(150) if idioma is None or p.es == (idioma == "es")]
    ps.sort(key=lambda p: (-p.palabras, p.ruta))
    if ps:
        ini = (HOY.toordinal() * 3) % len(ps); ps = ps[ini:] + ps[:ini]
    if len(ps) < min(n, 3):
        import ventas_seo
        ps = ps + [p for p in ventas_seo._top_paginas(n, idioma) if p not in ps]
    return ps[:n]
