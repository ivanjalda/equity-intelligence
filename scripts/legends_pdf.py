# -*- coding: utf-8 -*-
"""Generador mínimo de PDF (solo biblioteca estándar) para los informes de La Mesa de las Leyendas.
Texto con Helvetica estándar (sin incrustar fuentes), rectángulos de color y varias páginas con pie numerado."""
import zlib

W, H, MARGIN = 612.0, 792.0, 46.0          # tamaño carta (EE. UU.)

_W = {' ': 278, '!': 278, '"': 355, '#': 556, '$': 556, '%': 889, '&': 667, "'": 191, '(': 333, ')': 333, '*': 389, '+': 584,
      ',': 278, '-': 333, '.': 278, '/': 278, ':': 278, ';': 278, '<': 584, '=': 584, '>': 584, '?': 556, '@': 1015,
      'A': 667, 'B': 667, 'C': 722, 'D': 722, 'E': 667, 'F': 611, 'G': 778, 'H': 722, 'I': 278, 'J': 500, 'K': 667, 'L': 556,
      'M': 833, 'N': 722, 'O': 778, 'P': 667, 'Q': 778, 'R': 722, 'S': 667, 'T': 611, 'U': 722, 'V': 667, 'W': 944, 'X': 667,
      'Y': 667, 'Z': 611, '[': 278, '\\': 278, ']': 278, '^': 469, '_': 556, '`': 333, 'a': 556, 'b': 556, 'c': 500, 'd': 556,
      'e': 556, 'f': 278, 'g': 556, 'h': 556, 'i': 222, 'j': 222, 'k': 500, 'l': 222, 'm': 833, 'n': 556, 'o': 556, 'p': 556,
      'q': 556, 'r': 333, 's': 500, 't': 278, 'u': 556, 'v': 500, 'w': 722, 'x': 500, 'y': 500, 'z': 500, '{': 334, '|': 260,
      '}': 334, '~': 584}
for _d in "0123456789":
    _W[_d] = 556

_SUBS = {"≥": ">=", "≤": "<=", "→": "->", "−": "-", "≈": "~", "✓": "+", "✕": "x",
         "’": "'", "‘": "'", "“": '"', "”": '"', " ": " ", " ": " ", " ": " "}


def clean(s):
    s = "".join(_SUBS.get(ch, ch) for ch in str(s))
    return s.encode("cp1252", "replace").decode("cp1252")


def width(s, size, bold=False):
    f = 1.07 if bold else 1.0
    return sum(_W.get(ch, 556) for ch in s) * size / 1000.0 * f


def wrap(s, size, maxw, bold=False):
    out = []
    for para in clean(s).split("\n"):
        line = ""
        for word in para.split(" "):
            t = (line + " " + word) if line else word
            if width(t, size, bold) <= maxw or not line:
                line = t
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


def _esc(s):
    b = s.encode("cp1252", "replace")
    out = []
    for ch in b:
        if ch in (40, 41, 92):
            out.append("\\" + chr(ch))
        elif 32 <= ch <= 126:
            out.append(chr(ch))
        else:
            out.append("\\%03o" % ch)
    return "".join(out)


class Doc:
    def __init__(self, title, footer_left, lang="en"):
        self.title, self.footer_left, self.lang = clean(title), clean(footer_left), lang
        self.pages = []
        self.images = []
        self.new_page()

    # ---- páginas y cursor
    def new_page(self):
        self.cur = []
        self.pages.append(self.cur)
        self.y = H - MARGIN
        return self.cur

    def need(self, h):
        if self.y - h < MARGIN + 24:
            self.new_page()

    # ---- primitivas
    def rect(self, x, y, w, h, rgb, stroke=None):
        r, g, b = rgb
        self.cur.append(f"{r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f")
        if stroke:
            r, g, b = stroke
            self.cur.append(f"{r:.3f} {g:.3f} {b:.3f} RG 0.6 w {x:.1f} {y:.1f} {w:.1f} {h:.1f} re S")

    def hline(self, y, rgb=(0.8, 0.8, 0.8), x1=MARGIN, x2=W - MARGIN):
        r, g, b = rgb
        self.cur.append(f"{r:.3f} {g:.3f} {b:.3f} RG 0.5 w {x1:.1f} {y:.1f} m {x2:.1f} {y:.1f} l S")

    def text(self, x, y, s, size=10, bold=False, rgb=(0.1, 0.1, 0.1), italic=False):
        font = "F2" if bold else ("F3" if italic else "F1")
        r, g, b = rgb
        self.cur.append(f"BT /{font} {size:.1f} Tf {r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {y:.1f} Td ({_esc(clean(s))}) Tj ET")

    # ---- bloques con cursor
    def para(self, s, size=10, bold=False, rgb=(0.1, 0.1, 0.1), indent=0.0, lead=None, gap=3.0, italic=False, maxw=None):
        lead = lead or size * 1.28
        maxw = maxw or (W - 2 * MARGIN - indent)
        for ln in wrap(s, size, maxw, bold):
            self.need(lead)
            self.y -= lead
            self.text(MARGIN + indent, self.y, ln, size, bold, rgb, italic)
        self.y -= gap

    def space(self, h):
        self.y -= h

    def heading(self, s, size=15, rgb=(0.08, 0.1, 0.16)):
        self.need(size * 2.2)
        self.y -= size * 1.35
        self.text(MARGIN, self.y, s, size, True, rgb)
        self.y -= 4
        self.hline(self.y, (0.83, 0.69, 0.22))
        self.y -= 6

    def badge(self, x, y, label, rgb, w=54, h=13, size=7.5, fg=(1, 1, 1)):
        self.rect(x, y - 3, w, h, rgb)
        tw = width(clean(label), size, True)
        self.text(x + (w - tw) / 2, y + 0.5, label, size, True, fg)

    def jpeg(self, data):
        """Registra un JPEG (bytes). Devuelve su índice o None si no es válido."""
        try:
            i = 2
            while i < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                m = data[i + 1]
                if m in (0xC0, 0xC1, 0xC2):
                    h, w, nc = (data[i + 5] << 8) | data[i + 6], (data[i + 7] << 8) | data[i + 8], data[i + 9]
                    self.images.append((data, w, h, nc))
                    return len(self.images) - 1
                i += 2 + ((data[i + 2] << 8) | data[i + 3])
        except IndexError:
            pass
        return None

    def image(self, idx, x, y, w, h):
        self.cur.append(f"q {w:.1f} 0 0 {h:.1f} {x:.1f} {y:.1f} cm /Im{idx} Do Q")

    # ---- salida
    def build(self):
        n = len(self.pages)
        for i, pg in enumerate(self.pages, 1):
            r, g, b = 0.45, 0.45, 0.45
            pg.append(f"0.83 0.69 0.22 RG 0.8 w {MARGIN:.1f} {MARGIN - 8:.1f} m {W - MARGIN:.1f} {MARGIN - 8:.1f} l S")
            pg.append(f"BT /F1 7.5 Tf {r} {g} {b} rg {MARGIN:.1f} {MARGIN - 20:.1f} Td ({_esc(self.footer_left)}) Tj ET")
            lab = clean(("Page %d of %d" if self.lang == "en" else "Página %d de %d") % (i, n))
            pg.append(f"BT /F1 7.5 Tf {r} {g} {b} rg {W - MARGIN - width(lab, 7.5):.1f} {MARGIN - 20:.1f} Td ({_esc(lab)}) Tj ET")
        objs = []

        def add(b):
            objs.append(b)
            return len(objs)
        cat = add(None)
        pages_id = add(None)
        f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        f3 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>")
        xo = ""
        for k, (jd, jw, jh, jn) in enumerate(self.images):
            cs = {1: "/DeviceGray", 3: "/DeviceRGB", 4: "/DeviceCMYK"}.get(jn, "/DeviceRGB")
            iid = add(("<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % (jw, jh, cs, len(jd))).encode() + jd + b"\nendstream")
            xo += "/Im%d %d 0 R " % (k, iid)
        kids = []
        for pg in self.pages:
            data = zlib.compress("\n".join(pg).encode("latin-1", "replace"), 9)
            cid = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(data) + data + b"\nendstream")
            pid = add(("<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 %d 0 R /F2 %d 0 R /F3 %d 0 R >> /XObject << %s>> >> /Contents %d 0 R >>"
                       % (pages_id, W, H, f1, f2, f3, xo, cid)).encode())
            kids.append(pid)
        objs[cat - 1] = ("<< /Type /Catalog /Pages %d 0 R >>" % pages_id).encode()
        objs[pages_id - 1] = ("<< /Type /Pages /Count %d /Kids [%s] >>" % (len(kids), " ".join("%d 0 R" % k for k in kids))).encode()
        info = add(("<< /Title (%s) /Producer (Equity Intrinsic) /Creator (Equity Intrinsic Legends Table) >>" % _esc(self.title)).encode())
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offs = []
        for i, o in enumerate(objs, 1):
            offs.append(len(out))
            out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
        for o in offs:
            out += b"%010d 00000 n \n" % o
        out += b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, cat, info, xref)
        return bytes(out)
