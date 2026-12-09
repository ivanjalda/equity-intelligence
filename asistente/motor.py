#!/usr/bin/env python3
"""Motor «asistente» · Community16.

Lee las páginas HTML de ESTE repositorio (y solo de este) y genera asistente/kb.json: el conocimiento que usa el
asistente virtual flotante (asistente/asistente.js). Sin coste, sin claves, sin red: solo lee archivos del repo.

  - Junta título, descripción, secciones (encabezado + primer párrafo) y preguntas frecuentes de cada página.
  - Separa por idioma (html lang, o carpeta /en/).
  - Mezcla la configuración de la marca (asistente/config.json): nombre, colores, logo, intenciones, enlaces.
  - Añade, de forma idempotente, la etiqueta <script src="/asistente/asistente.js" defer> a las páginas.

Uso:  python3 asistente/motor.py [--sin-inyectar]
"""
import json, os, re, sys, html as htmllib, datetime, fnmatch
from html.parser import HTMLParser

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
TAG = '<script src="/asistente/asistente.js" defer></script>'
MARCA = "asistente/asistente.js"
SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "template", "head", "select", "option", "button", "form"}
BLOCK = {"p", "li", "td", "dd", "blockquote", "div", "section", "article", "summary", "span"}


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.title = ""
        self.desc = ""
        self.noindex = False
        self.h1 = ""
        self.skip = 0
        self.in_title = False
        self.heading = None  # (nivel, texto, id)
        self.cur_h = None
        self.secs = []  # {h, p, a}
        self.texto = []
        self.buf = []
        self.faq_ld = []
        self.ld = None
        self.ld_buf = []
        self.hid = ""
        self.in_summary = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = (a.get("lang") or "").lower()
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            n = (a.get("name") or a.get("property") or "").lower()
            if n == "description" and not self.desc:
                self.desc = a.get("content") or ""
            if n == "og:description" and not self.desc:
                self.desc = a.get("content") or ""
            if n == "robots" and "noindex" in (a.get("content") or "").lower():
                self.noindex = True
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.ld = True
            self.ld_buf = []
        if tag in SKIP_TAGS and tag not in ("head",):
            self.skip += 1
        if tag in ("h1", "h2", "h3", "summary"):
            self.flush()
            self.heading = [tag, "", a.get("id") or ""]
        if tag in ("p", "li", "td", "div", "section", "article", "br"):
            pass
        if a.get("hidden") is not None or (a.get("aria-hidden") == "true" and tag != "html"):
            pass

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.ld:
            self.ld = None
            txt = "".join(self.ld_buf)
            try:
                self.leer_ld(json.loads(txt))
            except Exception:
                pass
        if tag in SKIP_TAGS and tag not in ("head",) and self.skip:
            self.skip -= 1
        if tag in ("h1", "h2", "h3", "summary") and self.heading and self.heading[0] == tag:
            txt = limpiar(self.heading[1])
            if txt:
                if tag == "h1" and not self.h1:
                    self.h1 = txt
                self.cur_h = {"h": txt[:90], "p": "", "a": self.heading[2]}
                self.secs.append(self.cur_h)
            self.heading = None
        if tag in ("p", "li", "td", "div", "dd", "blockquote"):
            self.flush()

    def handle_data(self, data):
        if self.in_title:
            self.title += data
            return
        if self.ld:
            self.ld_buf.append(data)
            return
        if self.skip:
            return
        if self.heading is not None:
            self.heading[1] += data
            return
        self.buf.append(data)

    def flush(self):
        t = limpiar("".join(self.buf))
        self.buf = []
        if len(t) < 25:
            return
        self.texto.append(t)
        if self.cur_h is not None and len(self.cur_h["p"]) < 240:
            self.cur_h["p"] = (self.cur_h["p"] + " " + t).strip()[:260]

    def leer_ld(self, d):
        if isinstance(d, list):
            for x in d:
                self.leer_ld(x)
            return
        if not isinstance(d, dict):
            return
        if "@graph" in d:
            self.leer_ld(d["@graph"])
        if str(d.get("@type")) == "FAQPage":
            for q in d.get("mainEntity", []) or []:
                try:
                    a = q["acceptedAnswer"]["text"]
                    self.faq_ld.append((limpiar(q["name"]), limpiar(re.sub(r"<[^>]+>", " ", a))))
                except Exception:
                    pass


def limpiar(s):
    s = htmllib.unescape(s or "")
    return re.sub(r"\s+", " ", s).strip()


def cargar_conf():
    with open(os.path.join(AQUI, "config.json"), encoding="utf8") as f:
        return json.load(f)


def casa(rel, patrones):
    return any(fnmatch.fnmatch(rel, p) or rel.startswith(p.rstrip("*")) for p in patrones)


def recorrer(conf):
    excl = conf.get("excluir", []) + ["asistente/*", ".git/*", "node_modules/*", "data/*", "*/google*.html", "google*.html", "404.html", "admin.html"]
    for dp, dn, fn in os.walk(RAIZ):
        rel_dir = os.path.relpath(dp, RAIZ).replace("\\", "/")
        dn[:] = [d for d in dn if d not in (".git", "node_modules", ".github", "asistente")]
        for f in fn:
            if not f.endswith(".html"):
                continue
            rel = f if rel_dir == "." else rel_dir + "/" + f
            if casa(rel, excl):
                continue
            yield rel


def url_de(rel):
    if rel.endswith("index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def idioma_de(rel, p, conf):
    for pref, l in (conf.get("idioma_por_carpeta") or {}).items():
        if rel.startswith(pref):
            return l
    if rel.startswith("en/") or "/en/" in rel:
        return "en"
    l = (p.lang or "")[:2]
    if l in ("es", "en"):
        return l
    return conf.get("idioma_defecto", "es")


def inyectar(ruta, conf):
    ya = conf.get("ya_tiene", [])
    try:
        with open(ruta, encoding="utf8") as f:
            t = f.read()
    except Exception:
        return False
    if 'src="/asistente/asistente.js"' in t or "</body>" not in t:
        return False
    if any(x in t for x in ya):
        return False
    i = t.rfind("</body>")
    nuevo = t[:i] + TAG + "\n" + t[i:]
    with open(ruta, "w", encoding="utf8") as f:
        f.write(nuevo)
    return True


def main():
    inyect = "--sin-inyectar" not in sys.argv
    conf = cargar_conf()
    cfg = conf["cfg"]
    maxp = int(conf.get("max_paginas_por_idioma", 120))
    paginas, faqs = [], []
    inyectadas = 0
    excl_iny = conf.get("no_inyectar", [])
    for rel in sorted(recorrer(conf)):
        ruta = os.path.join(RAIZ, rel)
        try:
            with open(ruta, encoding="utf8", errors="replace") as f:
                src = f.read()
        except Exception:
            continue
        p = Pagina()
        try:
            p.feed(src)
            p.flush()
        except Exception:
            continue
        if inyect and conf.get("inyectar", True) and not casa(rel, excl_iny):
            if inyectar(ruta, conf):
                inyectadas += 1
        if p.noindex or casa(rel, conf.get("no_kb", [])):
            continue
        titulo = limpiar(p.title) or p.h1
        titulo = re.split(r"\s[|·—–-]\s", titulo)[0][:90] if titulo else ""
        if not titulo:
            continue
        l = idioma_de(rel, p, conf)
        desc = limpiar(p.desc)
        cuerpo = " ".join(p.texto)[:700]
        if not desc and p.texto:
            desc = p.texto[0][:240]
        secs = [s for s in p.secs if s["p"] and s["h"].lower() != titulo.lower()][:8]
        for s in secs:
            if not s["a"]:
                s["a"] = ""
        paginas.append({"u": url_de(rel), "l": l, "t": titulo, "d": desc[:300], "x": cuerpo[:400],
                        "s": [{"h": s["h"], "p": s["p"][:220], "a": s["a"]} for s in secs], "_n": rel.count("/")})
        for q, a in p.faq_ld:
            if q and a:
                faqs.append({"l": l, "q": q[:140], "a": a[:300], "u": url_de(rel)})
    # prioridad: páginas cercanas a la raíz primero; límite por idioma
    paginas.sort(key=lambda x: (x["_n"], x["u"]))
    out, cont = [], {}
    for pg in paginas:
        n = cont.get(pg["l"], 0)
        if n >= maxp:
            continue
        cont[pg["l"]] = n + 1
        pg.pop("_n", None)
        out.append(pg)
    # preguntas frecuentes escritas a mano en la configuración
    for q in conf.get("faq", []):
        for l in ("es", "en"):
            if q.get(l):
                faqs.append({"l": l, "q": q[l]["q"], "a": q[l]["a"], "u": q.get("u", "")})
    # sin duplicados
    vistos, faq2 = set(), []
    for q in faqs:
        k = (q["l"], q["q"].lower())
        if k not in vistos:
            vistos.add(k)
            faq2.append(q)
    kb = {"motor": "asistente", "negocio": cfg.get("brand") or cfg.get("name"), "actualizado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
          "paginas": len(out), "cfg": cfg, "pages": out, "faq": faq2[:120]}
    ruta_cfg = os.path.join(AQUI, "cfg.json")
    nuevo_cfg = json.dumps(cfg, ensure_ascii=False, separators=(",", ":"))
    try:
        viejo_cfg = open(ruta_cfg, encoding="utf8").read()
    except Exception:
        viejo_cfg = None
    if viejo_cfg != nuevo_cfg:
        with open(ruta_cfg, "w", encoding="utf8") as f:
            f.write(nuevo_cfg)
    ruta_kb = os.path.join(AQUI, "kb.json")
    # solo reescribe si cambia el contenido (ignora la fecha) para no llenar el historial
    try:
        with open(ruta_kb, encoding="utf8") as f:
            ant = json.load(f)
    except Exception:
        ant = None
    if ant and {k: v for k, v in ant.items() if k != "actualizado"} == {k: v for k, v in kb.items() if k != "actualizado"}:
        print("kb sin cambios · paginas=%d · inyectadas=%d" % (len(out), inyectadas))
        return 0
    with open(ruta_kb, "w", encoding="utf8") as f:
        json.dump(kb, f, ensure_ascii=False, separators=(",", ":"))
    print("kb escrito · paginas=%d (%s) · faq=%d · inyectadas=%d · %d KB" % (len(out), cont, len(faq2), inyectadas, os.path.getsize(ruta_kb) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
