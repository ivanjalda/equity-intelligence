# -*- coding: utf-8 -*-
"""Núcleo común de los motores80 (solo biblioteca estándar).
Cada web tiene su propia copia y su propio config.json: los motores solo leen y escriben dentro de este repositorio."""
import hashlib, json, os, re, ssl, subprocess, sys, time, urllib.request, urllib.error
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(os.environ.get("M80_RAIZ") or Path(__file__).resolve().parent.parent)
CFG = json.loads((RAIZ / "motores80" / "config.json").read_text(encoding="utf-8"))
HOY = date.fromisoformat(os.environ["M80_HOY"]) if os.environ.get("M80_HOY") else datetime.now(timezone.utc).date()
DATOS = RAIZ / "data" / "motores80"
PROP = RAIZ / "propuestas"
EXCLUIR = set(CFG.get("excluir_dirs", [])) | {".git", "node_modules", "motores80", "propuestas", "tests", "__pycache__"}
REGISTRO = {}          # id -> metadatos del motor
CAMBIOS = []           # cambios aplicados en vivo en esta ejecución
RESULTADOS = {}        # id -> resultado de la ejecución actual
ACCIONES = []          # acciones priorizadas para el director


def motor(id, nombre, area, venta=False, fuente="archivos del repositorio", frec="diaria", desc="", fase=1, red=False, ia=False):
    def deco(f):
        REGISTRO[id] = dict(id=id, nombre=nombre, area=area, venta=venta, fuente=fuente, frec=frec, desc=desc or (f.__doc__ or "").strip(),
                            fase=fase, red=red, ia=ia, fn=f)
        return f
    return deco


def R(resumen, hallazgos=0, acciones=0, datos=None, estado="ok"):
    return dict(estado=estado, resumen=resumen, hallazgos=int(hallazgos), acciones=int(acciones), datos=datos or {})


def accion(prioridad, texto, venta=False, dueno=False, motor_id=""):
    ACCIONES.append(dict(p=prioridad, texto=texto, venta=venta, dueno=dueno, motor=motor_id))


# ---------------------------------------------------------------- archivos
def firma():
    return f"— Equipo {CFG['equipo']}, {CFG['marca']} (reporta a {CFG['director']})"


def leer(ruta, defecto=None):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except Exception:
        return defecto


def guardar_json(ruta, obj):
    p = Path(ruta); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def escribir(ruta, texto):
    """Escribe un archivo de propuesta solo si cambió (evita commits inútiles)."""
    p = Path(ruta); p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.read_text(encoding="utf-8") == texto:
        return False
    p.write_text(texto, encoding="utf-8"); return True


def md_cab(titulo, nota=""):
    return f"# {titulo}\n\n{firma()} · {HOY.isoformat()}\n\n> PROPUESTA: nada de esto se publica ni se envía solo. {nota}\n\n"


def todos_los_archivos():
    if not hasattr(todos_los_archivos, "c"):
        out = []
        for d, ds, fs in os.walk(RAIZ):
            ds[:] = [x for x in ds if x not in EXCLUIR]
            for f in fs:
                out.append(os.path.relpath(os.path.join(d, f), RAIZ).replace(os.sep, "/"))
        todos_los_archivos.c = sorted(out)
    return todos_los_archivos.c


def dominio():
    return CFG["dominio"]


def url_de(ruta):
    if ruta == "index.html":
        return f"https://{dominio()}/"
    if ruta.endswith("/index.html"):
        return f"https://{dominio()}/{ruta[:-10]}"
    return f"https://{dominio()}/{ruta}"


def utm(url, red, campana="organico"):
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}utm_source={red}&utm_medium=social&utm_campaign={campana}"


# ---------------------------------------------------------------- páginas
class _P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.title = ""; s.desc = None; s.canon = None; s.h = []; s.imgs = []; s.links = []; s.scripts = []; s.sheets = []
        s.ld = []; s.og = {}; s.hl = {}; s.meta = {}; s.lang = None; s.txt = []; s.forms = 0; s.buttons = []
        s.noindex = False; s.viewport = False; s.inputs = []; s.labels_for = set(); s.details = []
        s._tag = None; s._buf = []; s._skip = 0; s._ld = False; s._a = None; s._sum = None; s._det = 0
        s.parrafos = []; s._p = None; s.cuerpo_ini = None; s._dl = []; s.langs = set()

    def _l(s):
        return s._dl[-1][1] if s._dl else None

    def handle_starttag(s, t, a):
        a = dict(a)
        if a.get("data-l") in ("es", "en"):
            s._dl.append([t, a["data-l"], 0]); s.langs.add(a["data-l"])
        elif s._dl and s._dl[-1][0] == t: s._dl[-1][2] += 1
        if t == "html": s.lang = a.get("lang")
        if t in ("script", "style", "noscript"):
            s._skip += 1
            if t == "script":
                if a.get("type") == "application/ld+json": s._ld = True; s._buf = []
                s.scripts.append((a.get("src"), "defer" in a or "async" in a or a.get("type") == "module", s.cuerpo_ini is None))
        if t == "body": s.cuerpo_ini = len(" ".join(s.txt))
        if t == "title": s._tag = "title"; s._buf = []
        elif t in ("h1", "h2", "h3", "h4"): s._tag = t; s._buf = []
        elif t == "summary": s._sum = []
        elif t == "details": s._det += 1
        elif t == "p": s._p = []
        elif t == "a":
            s._a = [a.get("href", ""), []]
        elif t == "button": s._tag = "button"; s._buf = []; s.buttons.append(a)
        elif t == "img": s.imgs.append(a)
        elif t == "form": s.forms += 1
        elif t in ("input", "select", "textarea"): s.inputs.append(a)
        elif t == "label" and a.get("for"): s.labels_for.add(a["for"])
        elif t == "link":
            rel = (a.get("rel") or "").lower()
            if rel == "canonical": s.canon = a.get("href")
            elif rel == "alternate" and a.get("hreflang"): s.hl[a["hreflang"]] = a.get("href")
            elif rel == "stylesheet": s.sheets.append(a.get("href"))
        elif t == "meta":
            n = (a.get("name") or "").lower(); p = a.get("property") or ""
            if n == "description": s.desc = a.get("content", "")
            elif n == "robots" and "noindex" in (a.get("content") or "").lower(): s.noindex = True
            elif n == "viewport": s.viewport = True
            elif p.startswith("og:"): s.og[p] = a.get("content", "")
            elif n.startswith("twitter:"): s.og[n] = a.get("content", "")
            if n: s.meta[n] = a.get("content", "")

    def handle_endtag(s, t):
        if s._dl and s._dl[-1][0] == t:
            if s._dl[-1][2] > 0: s._dl[-1][2] -= 1
            else: s._dl.pop()
        if t in ("script", "style", "noscript"):
            s._skip = max(0, s._skip - 1)
            if t == "script" and s._ld: s.ld.append("".join(s._buf)); s._ld = False; s._buf = []
        if s._tag == t and t in ("title", "h1", "h2", "h3", "h4", "button"):
            tx = re.sub(r"\s+", " ", "".join(s._buf)).strip()
            if t == "title": s.title = tx
            elif t != "button": s.h.append((t, tx))
            s._tag = None; s._buf = []
        if t == "summary" and s._sum is not None:
            s.details.append(re.sub(r"\s+", " ", "".join(s._sum)).strip()); s._sum = None
        if t == "p" and s._p is not None:
            tx = re.sub(r"\s+", " ", "".join(s._p)).strip()
            if tx: s.parrafos.append(tx)
            s._p = None
        if t == "a" and s._a:
            s.links.append((s._a[0], re.sub(r"\s+", " ", "".join(s._a[1])).strip())); s._a = None

    def handle_data(s, d):
        if s._ld: s._buf.append(d); return
        if s._skip: return
        l = s._l()
        if l and l != s.lang_prim(): return           # texto del otro idioma en páginas con selector de idioma
        if s._tag: s._buf.append(d)
        if s._sum is not None: s._sum.append(d)
        if s._p is not None: s._p.append(d)
        if s._a: s._a[1].append(d)
        s.txt.append(d)

    def lang_prim(s):
        return (s.lang or "es")[:2] if (s.lang or "es")[:2] in ("es", "en") else "es"


class Pagina:
    def __init__(s, ruta, html):
        s.ruta = ruta; s.html = html
        p = _P()
        try: p.feed(html)
        except Exception: pass
        s.p = p
        s.titulo = p.title; s.desc = p.desc; s.canon = p.canon; s.lang = p.lang
        s.h1 = [t for k, t in p.h if k == "h1"]; s.h2 = [t for k, t in p.h if k == "h2"]; s.heads = p.h
        s.texto = re.sub(r"\s+", " ", " ".join(p.txt)).strip()
        s.palabras = len(s.texto.split()); s.imgs = p.imgs; s.links = p.links; s.ld = p.ld; s.og = p.og
        s.url = url_de(ruta); s.carpeta = ruta.rsplit("/", 1)[0] if "/" in ruta else ""
        s.parrafos = p.parrafos; s.preguntas = p.details

    @property
    def slug(s):
        return re.sub(r"[^a-z0-9]+", "-", s.ruta.lower().replace(".html", "")).strip("-")

    @property
    def es(s):
        return (s.lang or "").lower().startswith("es") or s.ruta.startswith(("es/", "guias/", "es-us/"))


def paginas():
    if not hasattr(paginas, "c"):
        out = []
        for f in todos_los_archivos():
            if f.endswith(".html") and not f.startswith(("assets/", "data/")):
                try:
                    h = (RAIZ / f).read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                out.append(Pagina(f, h))
        paginas.c = out
    return paginas.c


def indexables():
    return [p for p in paginas() if not p.p.noindex and not p.ruta.startswith(("404", "google", "yandex"))]


def resolver(pagina, href):
    """Devuelve la ruta interna a la que apunta un enlace, o None si es externo/ancla."""
    if not href or href.startswith(("mailto:", "tel:", "javascript:", "#", "data:", "sms:", "whatsapp:", "tg:")):
        return None
    h = href.split("#")[0].split("?")[0]
    if h.startswith(("http://", "https://", "//")):
        m = re.match(r"(?:https?:)?//([^/]+)(/.*)?$", h)
        if not m or m.group(1).lower().lstrip("www.") != dominio().lstrip("www."):
            return None
        h = (m.group(2) or "/")
    if h == "": return None
    if h.startswith("/"): base = h.lstrip("/")
    else:
        base = os.path.normpath(os.path.join(pagina.carpeta, h)).replace(os.sep, "/")
    if base in (".", ""): base = "index.html"
    if base.endswith("/"): base += "index.html"
    return base


def existe(ruta):
    if not hasattr(existe, "s"): existe.s = set(todos_los_archivos())
    s = existe.s
    return ruta in s or ruta + ".html" in s or ruta + "/index.html" in s


def normal(r):
    """Ruta real del archivo al que apunta r (prueba .html y /index.html)."""
    if not hasattr(normal, "s"): normal.s = set(todos_los_archivos())
    for c in (r, r + ".html", r + "/index.html"):
        if c in normal.s: return c
    return r


def enlaces_internos():
    """{ruta_origen: set(rutas_destino)}"""
    if not hasattr(enlaces_internos, "c"):
        g = {}
        for p in paginas():
            d = set()
            for h, _ in p.links:
                r = resolver(p, h)
                if r: d.add(normal(r))
            g[p.ruta] = d
        enlaces_internos.c = g
    return enlaces_internos.c


STOP = set("de la el en y a los las del que un una por con para es se al lo como más o su sus ni sin sobre entre the of and to in is for on with your you how what are a an or by it at from this that be as not can do".split())


def tokens(t, n=3):
    t = t.lower()
    t = re.sub(r"[^a-záéíóúñüàèìòùçãõ0-9 ]+", " ", t)
    return [w for w in t.split() if len(w) >= n and w not in STOP]


def fecha_paginas():
    """{ruta: date} con la última modificación (git en una sola pasada; si no hay historial, sitemap)."""
    if hasattr(fecha_paginas, "c"): return fecha_paginas.c
    m = {}
    try:
        out = subprocess.run(["git", "-C", str(RAIZ), "log", "--since=400.days", "--format=@%cs", "--name-only", "--", "*.html"],
                             capture_output=True, text=True, timeout=60).stdout
        cur = None
        for ln in out.splitlines():
            if ln.startswith("@"): cur = ln[1:]
            elif ln.strip() and cur and ln not in m: m[ln.strip()] = cur
    except Exception:
        pass
    sm = RAIZ / "sitemap.xml"
    if sm.exists():
        t = sm.read_text(encoding="utf-8", errors="replace")
        for loc, lm in re.findall(r"<loc>([^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?", t):
            if lm:
                r = loc.replace(f"https://{dominio()}/", "") or "index.html"
                r = r + "index.html" if r.endswith("/") else r
                m.setdefault(r, lm[:10])
    out = {}
    for k, v in m.items():
        try: out[k] = date.fromisoformat(v[:10])
        except Exception: pass
    fecha_paginas.c = out
    return out


# ---------------------------------------------------------------- red
_CTX = ssl.create_default_context()


def http(url, timeout=12, metodo="GET", max_bytes=400000):
    """(codigo, bytes, ms). Sin internet o error devuelve (0, b'', ms)."""
    t0 = time.time()
    try:
        r = urllib.request.Request(url, method=metodo, headers={"User-Agent": f"{CFG['marca'].replace(' ', '')}-motores80/1.0 (+https://{dominio()})"})
        with urllib.request.urlopen(r, timeout=timeout, context=_CTX) as x:
            return x.status, (x.read(max_bytes) if metodo == "GET" else b""), int((time.time() - t0) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, b"", int((time.time() - t0) * 1000)
    except Exception:
        return 0, b"", int((time.time() - t0) * 1000)


def gh(ruta, timeout=20):
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or f"ivanjalda/{CFG['repo']}"
    try:
        r = urllib.request.Request(f"https://api.github.com/repos/{repo}/{ruta}", headers={
            "Accept": "application/vnd.github+json", "User-Agent": "motores80", **({"Authorization": f"Bearer {tok}"} if tok else {})})
        return json.loads(urllib.request.urlopen(r, timeout=timeout, context=_CTX).read())
    except Exception:
        return None


_IA_N = [0]


# Modelos de Gemini en orden (Google retira modelos para cuentas nuevas: 404). GEMINI_MODELS (separados por comas) los cambia.
MODELOS_GEMINI = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest"]


def modelos_gemini():
    pref = [(os.environ.get("GEMINI_MODEL") or "").strip()] + [m.strip() for m in (os.environ.get("GEMINI_MODELS") or "").split(",")]
    return list(dict.fromkeys([m for m in pref if m] + MODELOS_GEMINI))


def ia(prompt, sistema="", max_llamadas=8):
    """Cadena gratuita con degradación: Gemini (3 llaves) -> Groq -> OpenRouter. Devuelve texto o None."""
    if _IA_N[0] >= max_llamadas: return None
    _IA_N[0] += 1
    sis = sistema or f"Eres redactor de {CFG['marca']}. Escribe con precisión, sin inventar datos ni cifras, sin promesas de resultados."
    claves = [os.environ.get(k) for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3") if os.environ.get(k)]
    for modelo in modelos_gemini():
        for key in claves:
            try:
                body = json.dumps({"contents": [{"parts": [{"text": sis + "\n\n" + prompt}]}]}).encode()
                r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={key}", data=body,
                                           headers={"Content-Type": "application/json"})
                j = json.loads(urllib.request.urlopen(r, timeout=25, context=_CTX).read())
                return j["candidates"][0]["content"]["parts"][0]["text"].strip()
            except urllib.error.HTTPError as ex:
                if ex.code in (400, 404):
                    break  # modelo retirado o no disponible para esta cuenta: el siguiente modelo
                continue
            except Exception:
                continue
    for url, key, modelo in (("https://api.groq.com/openai/v1/chat/completions", os.environ.get("GROQ_API_KEY"), "openai/gpt-oss-120b"),
                             ("https://openrouter.ai/api/v1/chat/completions", os.environ.get("OPENROUTER_API_KEY"), "meta-llama/llama-3.3-70b-instruct:free")):
        if not key: continue
        try:
            body = json.dumps({"model": modelo, "messages": [{"role": "system", "content": sis}, {"role": "user", "content": prompt}]}).encode()
            r = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
            j = json.loads(urllib.request.urlopen(r, timeout=30, context=_CTX).read())
            return j["choices"][0]["message"]["content"].strip()
        except Exception:
            continue
    return None


def telegram(texto, clave=None):
    """Aviso en español sencillo, firmado, sin repetirse (misma clave = un solo aviso por día)."""
    tok = os.environ.get("TELEGRAM_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("OWNER_CHAT_ID") or os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat: return False
    reg = leer(DATOS / "alertas.json", {})
    k = hashlib.sha1((clave or texto).encode()).hexdigest()[:12]
    if reg.get(k) == HOY.isoformat(): return False
    reg[k] = HOY.isoformat(); guardar_json(DATOS / "alertas.json", {a: b for a, b in reg.items() if b >= (HOY - timedelta(days=7)).isoformat()})
    try:
        body = json.dumps({"chat_id": chat, "text": f"{texto}\n\n{firma()}"[:3900]}).encode()
        urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=body, headers={"Content-Type": "application/json"}), timeout=15)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- cambios en vivo (solo seguros)
def cambiar(ruta, nuevo, motivo, motor_id):
    """Escribe un cambio pequeño y seguro en una página. Solo inserciones/ajustes de atributos; crecimiento máx. 6 KB."""
    if os.environ.get("M80_SECO"): return False
    p = RAIZ / ruta
    viejo = p.read_text(encoding="utf-8", errors="replace")
    if nuevo == viejo or abs(len(nuevo) - len(viejo)) > 6000 or "<html" in viejo.lower() and "</html>" not in nuevo.lower():
        return False
    p.write_text(nuevo, encoding="utf-8")
    if hasattr(paginas, "c"):
        for i, q in enumerate(paginas.c):
            if q.ruta == ruta: paginas.c[i] = Pagina(ruta, nuevo); break
    CAMBIOS.append(dict(ruta=ruta, motivo=motivo, motor=motor_id, fecha=HOY.isoformat()))
    return True


def img_dims(ruta):
    """(ancho, alto) de PNG/JPEG/GIF/WEBP leyendo cabeceras; None si no se puede."""
    import struct
    try:
        with open(ruta, "rb") as f:
            b = f.read(64)
            if b[:8] == b"\x89PNG\r\n\x1a\n": return struct.unpack(">II", b[16:24])
            if b[:6] in (b"GIF87a", b"GIF89a"): return struct.unpack("<HH", b[6:10])
            if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
                if b[12:16] == b"VP8X": return (int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1)
                return None
            if b[:2] == b"\xff\xd8":
                f.seek(2)
                while True:
                    m = f.read(4)
                    if len(m) < 4 or m[0] != 0xFF: return None
                    if m[1] in (0xC0, 0xC1, 0xC2):
                        d = f.read(5); return struct.unpack(">HH", d[3:5])[::-1]
                    f.seek(struct.unpack(">H", m[2:4])[0] - 2, 1)
    except Exception:
        return None
    return None
