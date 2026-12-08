#!/usr/bin/env python3
"""
feinsatz schrift – prüft Zurichtung und Kerning eines Fonts (Ring 2).

  pip install "feinsatz[schrift]"
  feinsatz schrift Schrift.otf
  feinsatz schrift Schrift.ttf --json
  feinsatz schrift Schrift.ttf --gap 0.02 --proof proof.html
  feinsatz schrift Variable.ttf --var wght=700
  feinsatz schrift Schrift.otf --pairs "Tä,Wö,„T"   # eigene Paare zusätzlich

Prüfungen (IDs der Schriftprüfung, nicht der Regeldatei):
  K01 Kerning vorhanden     K02 kritische Paare ungekernt   K03 Kollision (Überlappung)
  K04 zu eng                K05 Umlaut-Konsistenz           K06 Akzent-Konsistenz
  K07 Tabellenziffern       K08 Ausreißer                   K09 Symmetrie
  K10 Zurichtungsgruppen    K11 Leerzeichen-Glyphen         K12 OpenType-Features
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import sys
from dataclasses import dataclass, asdict

try:
    from fontTools.ttLib import TTFont
    from fontTools.pens.basePen import BasePen
    from fontTools.pens.boundsPen import BoundsPen
    import uharfbuzz as hb
except ImportError:  # pragma: no cover
    sys.exit("feinsatz schrift braucht fonttools und uharfbuzz: pip install 'feinsatz[schrift]'")

# ------------------------------------------------------------------ Paarlisten
UC_UC = "AT AV AW AY AC AG AO AQ AU LT LV LW LY LO FA FJ PA PJ TA TJ TO VA VO VJ WA WO YA YO YJ KO RT RV RW RY OA OV OW OX OY OT DA DV DY UA XO"
UC_LC = ("Ta Tc Te To Tr Ts Tu Tw Ty Tz Va Ve Vo Vu Vy Wa We Wo Wr Wu Wy Ya Ye Yo Yu Yv Fa Fe Fo Fr Fu "
         "Pa Pe Po Ka Ke Ko Ku Ky Av Aw Ay At Au Lv Lw Ly Lu Rv Ry Ro Jo Ja")
UMLAUT = ("Tä Tö Tü Vä Vö Vü Wä Wö Wü Yä Yö Yü Fä Fö Fü Pä Pö Kä Kö Kü Rä Rö Rü Lü "
          "ÄT ÄV ÄW ÄY TÄ VÄ WÄ YÄ PÄ FÄ LÜ TÖ TÜ")
LC_LC = "av aw ay va vo ve wa wo we ya yo ye ky ko rv ry fa fo fe ft gj gy tt"
F_COLL = "f) f] f} f? f! f’ f” f“ f* fä fö fü fï fî fì fj (j [j"
PUNCT = ("«T T» «V V» «W W» «Y Y» «A A» ‹T T› ‹V V› ‹Y Y› T. T, V. V, W. W, Y. Y, P. P, F. F, r. r, y. y, v. v, w. w, f. f, L’ T’ ’A "
         "„T „V „W „Y „J A“ L“ T“ V“ W“ Y“ P“ »A »T »V »Y A« T« V« Y« ‚T T‘ (J (T T) V) Y) .“ ,“ .’ ,’ ’s ’t")
FIGS = "11 17 71 74 47 1. 1, 7. 7, 4. (1 1)"
SPACE = "␣T T␣ ␣V V␣ ␣W W␣ ␣Y Y␣ ␣A A␣ ␣„ “␣ ␣J"
SYM = [("AV", "VA"), ("AT", "TA"), ("AY", "YA"), ("AW", "WA"), ("LT", "TL"), ("AO", "OA")]
ACCENT_SETS = [("A", "ÄÁÀÂÅÃ"), ("O", "ÖÓÒÔÕ"), ("U", "ÜÚÙÛ"), ("a", "äáàâåã"), ("o", "öóòôõ"), ("u", "üúùû"), ("e", "éèêë")]
UMLAUT_BASE = {"ä": "a", "ö": "o", "ü": "u", "Ä": "A", "Ö": "O", "Ü": "U"}

GROUPS = {
    "Gemeine gerade links (LSB)": ("bhiklmnpr", "L"),
    "Gemeine gerade rechts (RSB)": ("hmn", "R"),
    "Gemeine rund links (LSB)": ("cdeoq", "L"),
    "Gemeine rund rechts (RSB)": ("bop", "R"),
    "Versal gerade links (LSB)": ("BDEFHIKLMNPR", "L"),
    "Versal gerade rechts (RSB)": ("HIMN", "R"),
    "Versal rund links (LSB)": ("CGOQ", "L"),
    "Versal rund rechts (RSB)": ("DOQ", "R"),
}
SPACES = {0x20: "Leerzeichen", 0xA0: "geschütztes Leerzeichen", 0x202F: "schmales geschütztes Leerzeichen",
          0x2009: "Thin Space", 0x200A: "Haarspatium", 0x2007: "Ziffernleerzeichen",
          0x2008: "Interpunktionsleerzeichen", 0x2002: "Halbgeviert-Leerzeichen", 0x2003: "Geviert-Leerzeichen",
          0x2060: "Wortverbinder", 0x200C: "ZWNJ", 0x00AD: "weiches Trennzeichen"}
NEEDED_CHARS = {0x2011: "geschützter Bindestrich", 0x2013: "Halbgeviertstrich", 0x2014: "Geviertstrich",
                0x2026: "Auslassungspunkte", 0x2212: "Minus", 0x00D7: "Mal", 0x201E: "„", 0x201C: "“",
                0x201A: "‚", 0x2018: "‘", 0x2019: "’", 0x00BB: "»", 0x00AB: "«", 0x203A: "›", 0x2039: "‹",
                0x2032: "′", 0x2033: "″", 0x00B0: "°", 0x2044: "Bruchstrich", 0x00A7: "§", 0x1E9E: "ẞ"}
FEATURES = {"kern": "Kerning", "case": "Versal-Formen", "cpsp": "Versal-Laufweite", "tnum": "Tabellenziffern",
            "pnum": "Proportionalziffern", "lnum": "Versalziffern", "onum": "Mediävalziffern",
            "frac": "Brüche", "smcp": "Kapitälchen", "c2sc": "Versal→Kapitälchen", "liga": "Ligaturen",
            "sups": "Hochgestellt", "subs": "Tiefgestellt", "zero": "Null mit Strich", "ss01": "Stilset 1"}


@dataclass
class Finding:
    check: str
    severity: str     # F/W/H
    item: str
    message: str
    value: float | None = None


# ------------------------------------------------------------------ Geometrie
class FlattenPen(BasePen):
    """Zerlegt Konturen in Polygone (Kurven werden abgetastet)."""

    def __init__(self, glyphSet, step):
        super().__init__(glyphSet)
        self.step = step
        self.contours, self.cur = [], []

    def _moveTo(self, p):
        self.cur = [p]

    def _lineTo(self, p):
        a = self.cur[-1]
        n = max(1, int(math.dist(a, p) / self.step))
        self.cur += [(a[0] + (p[0] - a[0]) * t / n, a[1] + (p[1] - a[1]) * t / n) for t in range(1, n + 1)]

    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        n = max(4, int((math.dist(p0, p1) + math.dist(p1, p2) + math.dist(p2, p3)) / self.step))
        for i in range(1, n + 1):
            t = i / n
            mt = 1 - t
            self.cur.append((mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
                             mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))

    def _qCurveToOne(self, p1, p2):
        p0 = self.cur[-1]
        n = max(4, int((math.dist(p0, p1) + math.dist(p1, p2)) / self.step))
        for i in range(1, n + 1):
            t = i / n
            mt = 1 - t
            self.cur.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                             mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))

    def _closePath(self):
        if len(self.cur) > 2:
            self.contours.append(self.cur)
        self.cur = []

    _endPath = _closePath


def inside(pt, contours):
    """Nonzero-Winding über alle Konturen."""
    x, y = pt
    wn = 0
    for c in contours:
        n = len(c)
        for i in range(n):
            x1, y1 = c[i]
            x2, y2 = c[(i + 1) % n]
            if y1 <= y:
                if y2 > y and (x2 - x1) * (y - y1) - (x - x1) * (y2 - y1) > 0:
                    wn += 1
            elif y2 <= y and (x2 - x1) * (y - y1) - (x - x1) * (y2 - y1) < 0:
                wn -= 1
    return wn != 0


def bbox(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


# ------------------------------------------------------------------ Font-Wrapper
class Font:
    def __init__(self, path, variations=None):
        self.path = path
        self.tt = TTFont(path, lazy=True)
        self.upm = self.tt["head"].unitsPerEm
        self.cmap = self.tt.getBestCmap() or {}
        self.order = self.tt.getGlyphOrder()
        loc = variations or None
        self.gs = self.tt.getGlyphSet(location=loc) if loc else self.tt.getGlyphSet()
        blob = hb.Blob.from_file_path(path)
        self.hbfont = hb.Font(hb.Face(blob))
        if variations:
            self.hbfont.set_variations(variations)
        self._outline_cache = {}
        os2 = self.tt["OS/2"] if "OS/2" in self.tt else None
        self.xheight = getattr(os2, "sxHeight", 0) or self._height("x")
        self.capheight = getattr(os2, "sCapHeight", 0) or self._height("H")

    def _height(self, ch):
        g = self.cmap.get(ord(ch))
        if not g:
            return self.upm * 0.5
        bp = BoundsPen(self.gs)
        self.gs[g].draw(bp)
        return bp.bounds[3] if bp.bounds else self.upm * 0.5

    def has(self, s):
        return all(ord(c) in self.cmap for c in s)

    def shape(self, text, feats=None):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        f = {"liga": False, "clig": False, "dlig": False}
        f.update(feats or {})
        hb.shape(self.hbfont, buf, f)
        return [(i.codepoint, i.cluster, p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def kern(self, pair, feats=None):
        on = self.shape(pair, {**(feats or {}), "kern": True})
        off = self.shape(pair, {**(feats or {}), "kern": False})
        return sum(g[2] for g in on) - sum(g[2] for g in off)

    def advance(self, ch, feats=None):
        return sum(g[2] for g in self.shape(ch, feats))

    def outline(self, gid):
        if gid not in self._outline_cache:
            pen = FlattenPen(self.gs, self.upm / 120)
            self.gs[self.order[gid]].draw(pen)
            self._outline_cache[gid] = pen.contours
        return self._outline_cache[gid]

    def placed(self, text, feats=None):
        """Liefert je Eingabezeichen (Cluster) die platzierten Konturen."""
        x = 0
        clusters = {}
        for gid, cl, adv, xo, yo in self.shape(text, {**(feats or {}), "kern": True}):
            cs = [[(px + x + xo, py + yo) for px, py in c] for c in self.outline(gid)]
            clusters.setdefault(cl, []).extend(cs)
            x += adv
        return [clusters[k] for k in sorted(clusters)]

    def sidebearings(self, ch):
        g = self.cmap.get(ord(ch))
        if not g:
            return None
        bp = BoundsPen(self.gs)
        self.gs[g].draw(bp)
        if not bp.bounds:
            return None
        adv = self.gs[g].width
        return bp.bounds[0], adv - bp.bounds[2]

    def features(self):
        tags = set()
        for t in ("GSUB", "GPOS"):
            if t in self.tt and self.tt[t].table.FeatureList:
                tags |= {fr.FeatureTag for fr in self.tt[t].table.FeatureList.FeatureRecord}
        return tags


def geometry(font: Font, pair: str):
    """min. Abstand und Überlappung zwischen den beiden Zeichen eines Paars (in Font-Einheiten)."""
    parts = font.placed(pair)
    if len(parts) < 2:
        return None
    A, B = parts[0], parts[1]
    pa = [p for c in A for p in c]
    pb = [p for c in B for p in c]
    if not pa or not pb:
        return None
    ax0, ay0, ax1, ay1 = bbox(pa)
    bx0, by0, bx1, by1 = bbox(pb)
    overlap = False
    if ax1 >= bx0 and bx1 >= ax0 and ay1 >= by0 and by1 >= ay0:
        cand_b = [p for p in pb if ax0 <= p[0] <= ax1 and ay0 <= p[1] <= ay1]
        cand_a = [p for p in pa if bx0 <= p[0] <= bx1 and by0 <= p[1] <= by1]
        overlap = any(inside(p, A) for p in cand_b[::2]) or any(inside(p, B) for p in cand_a[::2])
    # nur Punkte nahe der Grenze vergleichen (Beschleunigung)
    lim = font.upm * 0.25
    ra = [p for p in pa if p[0] > bx0 - lim]
    rb = [p for p in pb if p[0] < ax1 + lim]
    best, best_pt = float("inf"), None
    for p in ra:
        for q in rb:
            d = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2
            if d < best:
                best, best_pt = d, q
    gap = math.sqrt(best) if best < float("inf") else None
    return {"overlap": overlap, "gap": gap, "near_y": best_pt[1] if best_pt else None, "xover": ax1 - bx0}


def mark_gap(font: Font, pair: str, idx: int, ymin: float):
    """Abstand zwischen den Diakritika (Punkte oberhalb ymin) von pair[idx] und der anderen Glyphe."""
    parts = font.placed(pair)
    if len(parts) < 2:
        return None
    marks = [c for c in parts[idx] if min(pt[1] for pt in c) >= ymin]
    other = parts[1 - idx]
    pm = [pt for c in marks for pt in c]
    po = [pt for c in other for pt in c]
    if not pm or not po:
        return None
    overlap = any(inside(pt, other) for pt in pm[::2]) or any(inside(pt, marks) for pt in po[::3])
    gap = min(math.dist(a, b) for a in pm[::2] for b in po)
    return {"overlap": overlap, "gap": gap}


# ------------------------------------------------------------------ Prüfungen
def run(font: Font, gap_thr: float, outlier: float, extra_pairs: list[str]):
    F: list[Finding] = []
    U = font.upm
    feats = font.features()
    kern_present = "kern" in feats or "kern" in font.tt
    F.append(Finding("K01", "H" if kern_present else "F", "kern",
                     "Kerning vorhanden" if kern_present else "Kein Kerning (GPOS kern / kern-Tabelle) gefunden"))

    def pairs(s):
        return [p.replace("␣", " ") for p in s.split()]

    crit = pairs(UC_UC) + pairs(UC_LC) + pairs(UMLAUT) + pairs(LC_LC) + pairs(F_COLL) + pairs(PUNCT) + pairs(FIGS) + extra_pairs
    core = set("AT AV AW AY LT LV LW LY PA TA VA WA YA Ta Te To Va Ve Vo Wa We Wo Ya Ye Yo T. V. W. Y. P. „T „V „W „Y «T T» «Y Y» ‹T T›".split())
    must_kern = set(pairs(UC_UC) + pairs(UC_LC)[:30]) | core
    kv = {}
    for p in dict.fromkeys(crit):
        if len(p) != 2 or not font.has(p):
            continue
        kv[p] = font.kern(p)

    # K02
    for p in must_kern:
        if p in kv and kv[p] == 0:
            F.append(Finding("K02", "W" if p in core else "H", p, "kritisches Paar ohne Kerning", 0))

    # K03/K04 Geometrie
    geo = {}
    for p in kv:
        g = geometry(font, p)
        if not g:
            continue
        geo[p] = g
        if g["overlap"] and g["xover"] < 0.006 * U:
            F.append(Finding("K03", "W", p, f"Umrisse berühren sich (Überlappung {g['xover']:.0f} Einheiten)", kv[p]))
        elif g["overlap"]:
            F.append(Finding("K03", "F", p, "Umrisse überlappen (Kollision)", kv[p]))
        elif g["gap"] is not None and g["gap"] < gap_thr * U and not p[0].isspace() and p not in ("tt",):
            F.append(Finding("K04", "W", p, f"sehr eng: Abstand {g['gap']:.0f} Einheiten ({g['gap'] / U:.1%} UPM)", kv[p]))

    # K05 Umlaut-Konsistenz: Abstand zwischen Nachbarglyphe und den Umlautpunkten
    for p in pairs(UMLAUT):
        if p not in kv:
            continue
        idx = [i for i, c in enumerate(p) if c in UMLAUT_BASE]
        if not idx:
            continue
        i = idx[0]
        base = p.replace(p[i], UMLAUT_BASE[p[i]])
        ymin = (font.capheight * 1.02) if p[i].isupper() else (font.xheight * 1.05)
        g = mark_gap(font, p, i, ymin)
        if g is None:
            continue
        kb = kv.get(base)
        same = kb is not None and kv[p] <= kb and kb < 0
        if g["overlap"]:
            F.append(Finding("K05", "F", p, f"Umlautpunkte kollidieren mit der Nachbarglyphe (Kern {kv[p]}, {base}: {kb})", kv[p]))
        elif g["gap"] < gap_thr * 3 * U:
            F.append(Finding("K05", "W", p, f"Umlautpunkte nur {g['gap']:.0f} Einheiten ({g['gap'] / U:.1%} UPM) von der Nachbarglyphe"
                             + (f" – Kern wie {base} ({kb}), Klassenkerning?" if same else ""), kv[p]))

    # K06 Akzent-Konsistenz (seitliche Paare)
    for base, variants in ACCENT_SETS:
        for other in "VWYT" if base.isupper() else "vwy":
            for left in (True, False):
                bp = base + other if left else other + base
                if bp not in kv and font.has(bp):
                    kv[bp] = font.kern(bp)
                if bp not in kv:
                    continue
                for v in variants:
                    vp = v + other if left else other + v
                    if not font.has(vp):
                        continue
                    k = font.kern(vp)
                    if base.isupper() and not left and v in "ÄÖÜ":
                        continue  # VÄ, TÄ: Abweichung gewollt (Punkte)
                    if abs(k - kv[bp]) > 0.012 * U:
                        F.append(Finding("K06", "H", vp, f"weicht von {bp} ({kv[bp]}) ab", k))

    # K07 Tabellenziffern
    digits = "0123456789"
    if font.has(digits):
        for label, fs in (("tnum", {"tnum": True}), ("Standard", {})):
            if label == "tnum" and "tnum" not in feats:
                continue
            adv = {d: font.advance(d, fs) for d in digits}
            tabular = len(set(adv.values())) == 1
            if label == "Standard" and not tabular:
                continue
            bad = [a + b for a in digits for b in digits if font.kern(a + b, fs) != 0]
            if label == "tnum" and not tabular:
                F.append(Finding("K07", "F", "tnum", f"Tabellenziffern nicht gleich breit: {sorted(set(adv.values()))}"))
            if bad:
                F.append(Finding("K07", "F", label, f"Ziffern ({'tabellarisch' if tabular else ''}) werden gekernt: {' '.join(bad[:12])}{' …' if len(bad) > 12 else ''}"))
    # K08 Ausreißer
    for p, k in kv.items():
        if abs(k) > outlier * U and p not in ("T.", "T,", "Y.", "Y,", "V.", "V,", "W.", "W,", "P.", "P,", "„T", "„Y", "„V", "„W"):
            F.append(Finding("K08", "H", p, f"großer Kernwert ({k / U:.1%} UPM)", k))
    # K09 Symmetrie
    for a, b in SYM:
        if font.has(a + b):
            ka, kb = font.kern(a), font.kern(b)
            if min(ka, kb) < -0.02 * U and abs(ka - kb) > 0.4 * max(abs(ka), abs(kb)):
                F.append(Finding("K09", "H", f"{a}/{b}", f"asymmetrisch: {ka} vs. {kb}"))
    # K10 Zurichtung (nur aufrechte Schnitte: kursive Vor-/Nachbreiten sind schräg verschoben)
    italic = bool(getattr(font.tt["post"], "italicAngle", 0)) if "post" in font.tt else False
    for name, (chars, side) in ({} if italic else GROUPS).items():
        vals = {}
        for c in chars:
            sb = font.sidebearings(c)
            if sb:
                vals[c] = sb[0] if side == "L" else sb[1]
        if len(vals) < 2:
            continue
        mean = sum(vals.values()) / len(vals)
        if abs(mean) < 0.01 * U:
            continue
        for c, v in vals.items():
            if abs(v - mean) > 0.12 * abs(mean) and abs(v - mean) > 0.006 * U:
                F.append(Finding("K10", "H", c, f"{name}: {v:.0f} statt ≈{mean:.0f} (Serifen/Sporen können das erklären)", v))
    for c in ("" if italic else "oO"):
        sb = font.sidebearings(c)
        if sb and max(sb) > 0 and abs(sb[0] - sb[1]) > 0.1 * max(sb) and abs(sb[0] - sb[1]) > 0.005 * U:
            F.append(Finding("K10", "H", c, f"nicht symmetrisch zugerichtet: LSB {sb[0]:.0f}, RSB {sb[1]:.0f}"))
    n, o, H = font.sidebearings("n"), font.sidebearings("o"), font.sidebearings("H")
    if not italic and n and o and n[0] > 0 and not (0.4 * n[0] <= o[0] <= 1.0 * n[0]):
        F.append(Finding("K10", "H", "o/n", f"o-LSB {o[0]:.0f} vs. n-LSB {n[0]:.0f}: rund üblich 50–85 % von gerade"))
    if not italic and n and H and H[0] < n[0]:
        F.append(Finding("K10", "H", "H/n", f"H-LSB {H[0]:.0f} < n-LSB {n[0]:.0f}: Versalien meist weiter zugerichtet"))

    # K11 Leerzeichen
    def w(cp):
        g = font.cmap.get(cp)
        return round(font.gs[g].width) if g else None
    sp = w(0x20)
    for cp, name in SPACES.items():
        if cp not in font.cmap:
            sev = "F" if cp in (0xA0, 0x202F) else ("W" if cp in (0x2009, 0x200A, 0x2007) else "H")
            F.append(Finding("K11", sev, f"U+{cp:04X}", f"{name} fehlt in der Schrift" +
                             (" → im Text U+00A0 oder U+2060+U+2009+U+2060 verwenden" if cp == 0x202F else "")))
    if sp:
        if not (0.18 * U <= sp <= 0.33 * U):
            F.append(Finding("K11", "W", "U+0020", f"Wortabstand {sp} ({sp / U:.0%} Geviert) ungewöhnlich", sp))
        checks = [(0xA0, lambda v: v == sp, "muss so breit sein wie U+0020"),
                  (0x202F, lambda v: v < sp, "sollte schmaler sein als U+0020"),
                  (0x2009, lambda v: 0.15 * U <= v <= 0.22 * U, "üblich ⅙–⅕ Geviert (Unicode)"),
                  (0x200A, lambda v: v < (w(0x2009) or sp) and v <= 0.11 * U, "sollte schmaler sein als U+2009"),
                  (0x2002, lambda v: abs(v - U / 2) <= 2, "= ½ Geviert"),
                  (0x2003, lambda v: abs(v - U) <= 2, "= 1 Geviert")]
        tn = round(font.advance("0", {"tnum": True})) if font.has("0") else None
        if tn:
            checks.append((0x2007, lambda v: abs(v - tn) <= 1, f"= Breite Tabellenziffer ({tn})"))
        if font.has("."):
            pw = round(font.advance("."))
            checks.append((0x2008, lambda v: abs(v - pw) <= 1, f"= Breite Punkt ({pw})"))
        for cp, ok, msg in checks:
            v = w(cp)
            if v is not None and not ok(v):
                F.append(Finding("K11", "W", f"U+{cp:04X}", f"{SPACES[cp]}: Breite {v} – {msg}", v))
    for cp, name in NEEDED_CHARS.items():
        if cp not in font.cmap:
            F.append(Finding("K11", "W" if cp in (0x2013, 0x2026, 0x201E, 0x201C, 0x2019) else "H",
                             f"U+{cp:04X}", f"Zeichen fehlt: {name}"))
    # K12 Features
    for tag, name in FEATURES.items():
        if tag not in feats:
            F.append(Finding("K12", "H", tag, f"Feature fehlt: {name}"))
    return F, kv, geo


# ------------------------------------------------------------------ Ausgabe
def report(font, F, kv):
    name = font.tt["name"].getDebugName(4) or os.path.basename(font.path)
    out = [f"## Kerning-Audit: {name}", f"Datei: {font.path} · UPM {font.upm} · x-Höhe {font.xheight} · Versalhöhe {font.capheight}",
           f"geprüfte Paare: {len(kv)} · Fehler: {sum(f.severity == 'F' for f in F)} · Warnungen: {sum(f.severity == 'W' for f in F)} · Hinweise: {sum(f.severity == 'H' for f in F)}"]
    for sev, title in (("F", "Fehler"), ("W", "Warnungen"), ("H", "Hinweise")):
        g = [f for f in F if f.severity == sev and not (f.check == "K01" and sev == "H")]
        if g:
            out.append(f"\n### {title}")
            for f in sorted(g, key=lambda f: (f.check, f.item)):
                val = f" [{f.value:.0f}]" if isinstance(f.value, (int, float)) else ""
                out.append(f"- {f.check} {f.item!r}: {f.message}{val}")
    return "\n".join(out)


def proof(font, F, kv, path):
    flagged = sorted({f.item for f in F if f.check in ("K02", "K03", "K04", "K05", "K06", "K08") and len(f.item) == 2})
    rel = os.path.relpath(os.path.abspath(font.path), os.path.dirname(os.path.abspath(path)))
    rows = "".join(f"<tr><td class=s>{html.escape(p)}</td><td>{kv.get(p, '')}</td>"
                   f"<td class=s>nn{html.escape(p)}nn &nbsp; oo{html.escape(p)}oo &nbsp; HH{html.escape(p)}HH &nbsp; OO{html.escape(p)}OO</td></tr>"
                   for p in flagged)
    words = ("Tänze Töpfe Türme Väter Vögel Wälder Wörter Yoga Fähre Föhn Füße Pöbel Käse König Küche Rätsel Röhre "
             "TÄTER VÖGEL WÄRME FÄHRE AVATAR „Typisch“ »Wort« (fj) Hof) 1 117 € · 71 % · 47,11 · T. P. V. Y. W.")
    doc = f"""<!DOCTYPE html><html lang="de"><meta charset="utf-8"><title>Kerning-Proof</title>
<style>@font-face{{font-family:P;src:url("{html.escape(rel)}")}}
body{{font:14px system-ui;margin:2em}} .s{{font-family:P;font-size:44px;font-kerning:normal}}
.off{{font-kerning:none}} td{{padding:.2em 1em;border-bottom:1px solid #ddd}}</style>
<h1>Kerning-Proof</h1><p class=s>{html.escape(words)}</p><p class="s off">{html.escape(words)} <small>(ohne Kerning)</small></p>
<table><tr><th>Paar</th><th>Kern</th><th>Kontext</th></tr>{rows}</table></html>"""
    open(path, "w", encoding="utf-8").write(doc)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kerning- und Zurichtungs-Audit")
    ap.add_argument("font")
    ap.add_argument("--gap", type=float, default=0.015, help="Mindestabstand als Anteil UPM (Standard 0.015)")
    ap.add_argument("--outlier", type=float, default=0.2, help="Ausreißer-Schwelle |Kern|/UPM (Standard 0.2)")
    ap.add_argument("--pairs", default="", help="zusätzliche Paare, kommagetrennt")
    ap.add_argument("--var", action="append", default=[], help="Achse=Wert, z. B. wght=700")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--proof", help="HTML-Probeseite schreiben")
    ap.add_argument("--dump", action="store_true", help="alle gemessenen Kernwerte ausgeben")
    a = ap.parse_args(argv)
    var = {k: float(v) for k, v in (x.split("=") for x in a.var)}
    font = Font(a.font, var or None)
    extra = [p for p in a.pairs.split(",") if p]
    F, kv, geo = run(font, a.gap, a.outlier, extra)
    if a.json:
        print(json.dumps({"font": a.font, "upm": font.upm, "findings": [asdict(f) for f in F],
                          "kern": kv if a.dump else None}, ensure_ascii=False, indent=1))
    else:
        print(report(font, F, kv))
        if a.dump:
            print("\n### Kernwerte")
            print(" ".join(f"{p}:{k}" for p, k in sorted(kv.items())))
    if a.proof:
        proof(font, F, kv, a.proof)
        print(f"\nProof: {a.proof}", file=sys.stderr)
    return 1 if any(f.severity == "F" for f in F) else 0


if __name__ == "__main__":
    sys.exit(main())
