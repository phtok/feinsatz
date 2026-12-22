"""feinsatz.satz – Dateien, Profil und Tor über dem Kern.

Der Kern (feinsatz.kern) prüft einen Text. Hier kommt dazu, was ein Projekt
braucht:

- Formate: HTML (Code, Tags und Ausnahmen maskiert, Entitäten gelesen und
  geschrieben), Markdown, LaTeX, Text.
- Profil: was aus ist, was nie gemeldet wird, wie eine Sprache läuft
  (profil.schema.json). Ein Profil ändert keine Regel.
- Tor und Bericht: Funde bis zur Stufe ‹tor› (Standard A, sicher automatisch;
  H nimmt A mit) sind rot; danach bis zur Stufe ‹bericht› (Standard H)
  Hinweise, alle übrigen (Standard M) Meldungen. Hinweis und Meldung ändern nie den Text
  und halten nie das Tor auf.
- Reparatur: ändert nur Leerzeichen, Striche und Punkte und lässt alles
  andere Byte für Byte stehen; die Stelle eines abgewählten Fundes bleibt
  unberührt.
"""
from __future__ import annotations

import bisect
import difflib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import kern as mt

# ------------------------------------------------------------------ Profil
STANDARD_VERMERK = "feinsatz: aus"
STANDARD_ATTRIBUT = 'data-feinsatz="aus"'


@dataclass
class Profil:
    """Entscheide über den Regeln. Ohne Angaben: alle Regeln, Tor A, Bericht H."""
    id: str = "standard"
    schmal: str = "nnbsp"
    sprachen: dict = field(default_factory=dict)
    tor: str = "A"
    bericht: str = "H"
    aus: set = field(default_factory=set)
    geviert_erlaubt: bool = False
    geviert_meldung: str = "Abstand vor Gedankenstrich schützen (Strich nicht an den Zeilenanfang)"
    nie: list = field(default_factory=list)
    vermerk: str = STANDARD_VERMERK
    attribut: str = STANDARD_ATTRIBUT

    @classmethod
    def aus_daten(cls, d: dict) -> "Profil":
        p = cls()
        p.id = d.get("id", p.id)
        if "schmal" in d:
            p.schmal = d["schmal"]["zeichen"]
        p.sprachen = d.get("sprachen", {})
        p.tor = d.get("tor", p.tor)
        p.bericht = d.get("bericht", p.bericht)
        p.aus = set(d.get("aus", {}).get("regeln", []))
        gs = d.get("gedankenstrich", {})
        p.geviert_erlaubt = gs.get("geviert_erlaubt", False)
        p.geviert_meldung = gs.get("meldung", p.geviert_meldung)
        p.nie = [{**n, "stelle": re.compile(n["stelle"]) if "stelle" in n else None,
                  "umfeld": re.compile(n["umfeld"]) if "umfeld" in n else None}
                 for n in d.get("nie_melden", [])]
        aus = d.get("ausnahmen", {})
        p.vermerk = aus.get("vermerk", p.vermerk)
        p.attribut = aus.get("attribut", p.attribut)
        return p

    @classmethod
    def laden(cls, pfad) -> "Profil":
        return cls.aus_daten(json.loads(Path(pfad).read_text(encoding="utf-8")))


# ------------------------------------------------------------------ Sprache
SPRACHEN = set(mt.REGELN["sprachen"])


def normiert(code: Optional[str], standard: str = "de") -> str:
    """BCP-47-Tag auf eine Sprache der Regeldatei: genau, sonst Hauptsprache
    (de-LI → de). Eine Sprache, die die Regeldatei nicht kennt, bleibt, wie sie
    ist (it → it): für sie gelten nur die sprachneutralen Prüfungen."""
    code = (code or standard).strip().replace("_", "-") or standard
    teile = code.split("-")
    genau = teile[0].lower() + ("-" + teile[1].upper() if len(teile) > 1 else "")
    if genau in SPRACHEN:
        return genau
    return teile[0].lower()


def html_sprache(html: str) -> Optional[str]:
    m = re.search(r"<html[^>]*\slang=[\"']([^\"']+)", html, re.I)
    return m.group(1) if m else None


# ------------------------------------------------------------------ Prüfer
class SatzChecker(mt.Checker):
    """Kern mit Ort je Fund (für Profil und Reparatur) und Gedankenstrich nach Profil."""

    def __init__(self, *a, profil: Profil, **k):
        self.profil = profil
        super().__init__(*a, **k)

    def _record(self, rule, text, a, b, new, sev=None, msg=None, auto=None, nl=None, rid=None):
        n = len(self.findings)
        fixed = super()._record(rule, text, a, b, new, sev, msg, auto, nl, rid)
        if len(self.findings) > n:
            self.findings[-1].stelle = (a, b, text[a:b])
            self.findings[-1].umfeld = text[max(0, a - 1):b + 3]
        return fixed

    def _dash(self, m):
        if self.profil.geviert_erlaubt and m.group(2) == mt.MDASH and not self.lang.startswith("en"):
            new = m.group(1) + mt.NBSP + mt.MDASH + " "
            if m.group(0) == new:
                return None
            return (new, "W", self.profil.geviert_meldung, "A")
        return super()._dash(m)


class Satz:
    """Ein Profil, angewandt auf Texte und Dateien."""

    def __init__(self, profil: Optional[Profil] = None, sprache: str = "de"):
        self.profil = profil or Profil()
        self.sprache = sprache
        self._cache = {}
        self.nicht_unterstuetzt = set()   # Sprachen ohne Eintrag in der Regeldatei

    # -------------------------------------------------- Prüfer je Sprache
    def _checker(self, lang, fmt, fix):
        sp = self.profil.sprachen.get(lang, {})
        als = normiert(sp.get("als", lang))
        haus = {k: sp.get(k) for k in ("anfuehrung", "uhrzeit")}
        if mt.unterstuetzt(als) is None:
            self.nicht_unterstuetzt.add(als)
        ohne = self.profil.aus | set(sp.get("ohne", []))
        schluessel = (als, fmt, frozenset(ohne), fix, *haus.values())
        if schluessel not in self._cache:
            self._cache[schluessel] = SatzChecker(als, fmt, narrow=self.profil.schmal,
                                                  fix_levels=("A",) if fix else (), skip=ohne,
                                                  profil=self.profil, **haus)
        ck = self._cache[schluessel]
        ck.findings = []
        return ck

    def anfuehrung(self, lang) -> list:
        """Die Anführungszeichen, die das Profil in dieser Sprache setzt."""
        sp = self.profil.sprachen.get(lang, {})
        return mt.satzsprache(normiert(sp.get("als", lang)), anfuehrung=sp.get("anfuehrung"))["anfuehrung"]

    def stufe(self, auto) -> str:
        """‹tor›, ‹bericht› oder ‹meldung›: Wer Vorschläge (H) rot stellt, meint
        das sicher Korrigierbare (A) mit."""
        rang = "AHM".index
        return ("tor" if rang(auto) <= rang(self.profil.tor) else
                "bericht" if rang(auto) <= rang(self.profil.bericht) else "meldung")

    def gilt(self, f, stufe) -> bool:
        """Gehört der Fund zur Stufe — und ist er nicht abgewählt?"""
        return f.auto == stufe and not self.nie(f)

    def nie(self, f) -> bool:
        """Nimmt das Profil diesen Fund aus (nie_melden)?"""
        for n in self.profil.nie:
            if (f.rule == n["regel"] and n.get("auto", f.auto) == f.auto
                    and (n["stelle"] is None or n["stelle"].search(f.stelle[2]))
                    and (n["umfeld"] is None or n["umfeld"].match(f.umfeld))):
                return True
        return False

    # -------------------------------------------------- Masken
    def _vermerkt(self, text, roh=None):
        """Zeilen mit dem Vermerk werden nie geprüft oder repariert. Gesucht
        wird im Rohtext: dort steht der Vermerk oft in einem Kommentar, den
        die Maske schon verdeckt hat."""
        v = self.profil.vermerk
        if not v:
            return text
        roh_z = (roh if roh is not None else text).split("\n")
        return "\n".join(_als_tag(z) if v in r else z for z, r in zip(text.split("\n"), roh_z))

    def _html_text(self, html):
        text = CODE.sub(lambda m: _als_tag(m.group(0)), html)
        text = _ausgenommen(text, self.profil.attribut)
        text = TAG.sub(lambda m: _tag_maske(m.group(0)), text)
        return self._vermerkt(text, html)

    # -------------------------------------------------- Prüfen
    def pruefen(self, roh: str, fmt: str, sprache: Optional[str] = None):
        """Alle Funde eines Textes, je mit .stufe ‹tor›, ‹bericht› oder
        ‹meldung›, der wirksamen Sprache (.sprache) und dem Ort im Rohtext
        (.anfang, .ende, .line, .spalte). Jeder Bereich wird in seiner Sprache
        geprüft (lang, xml:lang)."""
        lang, maske, ort, karte = self._vorbereiten(roh, fmt, sprache)
        zeilen = [i for i, c in enumerate(roh) if c == "\n"]
        kfmt = _kern_fmt(fmt)
        aus, text, herkunft = [], maske, None
        for sp in _sprachen(lang, karte):
            ck = self._checker(sp, kfmt, False)
            if fmt == "html" and herkunft is None:
                text, herkunft = _verdichtet(maske, ck)
            ck.run(text)
            for f in ck.findings:
                a, b = f.stelle[:2]
                pa = herkunft[a] if herkunft else a
                pb = b if not herkunft else (herkunft[b - 1] + 1 if b > a else pa)
                if karte is not None and karte[min(pa, len(karte) - 1)] != sp:
                    continue
                if self.nie(f):
                    continue
                f.stufe = self.stufe(f.auto)
                f.sprache = sp
                f.anfang = ort[pa][0] if ort else pa
                f.ende = (ort[pb - 1][1] if pb > pa else f.anfang) if ort else pb
                f.line = bisect.bisect_right(zeilen, f.anfang - 1) + 1
                f.spalte = f.anfang - (zeilen[f.line - 2] + 1 if f.line > 1 else 0) + 1
                aus.append(f)
        return aus

    def _vorbereiten(self, roh, fmt, sprache):
        """(Sprache aussen, Maske, Ort je Zeichen im Rohtext, Sprache je Zeichen
        der Maske oder None, wenn der ganze Text eine Sprache hat)."""
        if fmt == "html":
            lang = normiert(sprache or html_sprache(roh), self.sprache)
            maske, ort = _dekodiert(self._html_text(roh))
        else:
            lang = normiert(sprache, self.sprache)
            maske = self._vermerkt(roh)
            ort = None
        karte = None
        if fmt in ("html", "md"):
            bereiche = sprachbereiche(roh if fmt == "html" else _MD_CODE.sub(
                lambda m: re.sub(r"[^\n]", "x", m.group(0)), roh))
            if bereiche:
                je = [lang] * len(roh)
                for a, b, code in bereiche:
                    je[a:b] = [normiert(code, lang)] * (b - a)
                karte = je if ort is None else [je[o[0]] for o in ort]
                if len(set(karte)) < 2 and karte[:1] == [lang]:
                    karte = None
        return lang, maske, ort, karte

    # -------------------------------------------------- Reparieren
    def reparieren(self, roh: str, fmt: str, sprache: Optional[str] = None, heuristisch=False):
        """(neuer Text, Zahl der reparierten Torfunde)."""
        lang, maske, ort, karte = self._vorbereiten(roh, fmt, sprache)
        stufen = {"A"} | ({"H"} if heuristisch else set())
        kfmt = _kern_fmt(fmt)
        flicken, zahl = [], 0
        for sp in _sprachen(lang, karte):
            nimm = None if karte is None else (lambda p, sp=sp: karte[min(p, len(karte) - 1)] == sp)
            neu, n = self._reparieren(maske, sp, kfmt, stufen, nimm)
            if n:
                if ort is None:
                    ort = [(k, k + 1) for k in range(len(roh))]
                flicken += _flicken(maske, neu, ort, fmt, nimm)
                zahl += n
        if not zahl:
            return roh, 0
        return _anwenden(roh, flicken), zahl

    def _reparieren(self, text, lang, kfmt, stufen, nimm=None):
        """Reparatur in einer Sprache; ‹nimm› grenzt auf deren Bereiche ein."""
        ck = self._checker(lang, kfmt, False)
        ck.run(text)
        hier = (lambda f: True) if nimm is None else (lambda f: nimm(f.stelle[0]))
        ziel = [f for f in ck.findings
                if hier(f) and any(self.gilt(f, s) for s in stufen) and f.suggestion is not None]
        if not ziel:
            return text, 0
        # Abgewählte Stellen und Stellen anderer Sprachen plombieren, damit die
        # Reparatur sie nicht anfasst. Nur Stufen, die die Reparatur schreibt:
        # eine Plombe auf einem blossen Hinweis (ST03 auf ‹10-12›) verdeckte
        # sonst den Nachbarn (ZE01 ‹12 Uhr›).
        plomben = sorted({f.stelle[:2] for f in ck.findings
                          if f.auto in stufen and f.suggestion is not None
                          and not (hier(f) and any(self.gilt(f, s) for s in stufen))})
        teile, i, gesetzt = [], 0, []
        for a, b in plomben:
            if a < i:
                continue
            teile.append(text[i:a])
            teile.append(_plombe(b - a))
            gesetzt.append((a, b))
            i = b
        teile.append(text[i:])
        ck2 = self._checker(lang, kfmt, True)
        ck2.fix_levels = set(stufen)
        neu = ck2.run("".join(teile))
        ck2.fix_levels = {"A"}
        for a, b in gesetzt:
            neu = neu.replace(_plombe(b - a), text[a:b], 1)
        return neu, len(ziel)


# ------------------------------------------------------------------ HTML
TAG = re.compile(r"""<[a-zA-Z/!?](?:"[^"]*"|'[^']*'|[^>"'])*>""")
CODE = re.compile(r"<!--.*?-->|<(script|style|pre|code|kbd|samp|textarea)\b.*?</\1\s*>", re.S | re.I)
_PLOMBE = "\x01"


def _plombe(n):
    return _PLOMBE * n if n < 2 else "<" + _PLOMBE * (n - 2) + ">"


def _als_tag(s):
    """Bereich als ein einziges ‹Tag›: der Kern maskiert ihn, Länge und Zeilen bleiben."""
    if len(s) < 2:
        return "x" * len(s)
    return "<" + re.sub(r"[^\n]", "x", s[1:-1]) + ">"


def _tag_maske(s):
    """Ein Tag maskiert. Ein Block-Tag behält seinen Namen (‹<p xxx>›): eine
    Anführung danach steht am Absatzanfang (B01)."""
    m = mt.BLOCK.match(s)
    if not m:
        return _als_tag(s)
    rest = re.sub(r"[^\n]", "x", s[m.end():-1])
    if rest[:1] == "x":
        rest = " " + rest[1:]
    return s[:m.end()] + rest + ">"


_ATTR = re.compile(r"""([^\s=/>"']+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?""")
_LEER = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
         "track", "wbr"}


def sprachbereiche(text):
    """(Anfang, Ende, Sprache) je Element mit lang oder xml:lang, vom öffnenden
    bis zum schliessenden Tag; ohne <html> (das ist die Sprache aussen) und ohne
    Tags in Code und Kommentaren. Verschachtelte Bereiche folgen ihrem Vorfahren,
    der innere überschreibt."""
    if "lang" not in text:
        return []
    text = CODE.sub(lambda m: _als_tag(m.group(0)), text)
    aus = []
    for m in TAG.finditer(text):
        t = m.group(0)
        name = re.match(r"<([a-zA-Z][\w-]*)", t)
        if not name or name.group(1).lower() in ("html",) or t.endswith("/>"):
            continue
        tag = name.group(1)
        code = None
        for a in _ATTR.finditer(t, name.end(), len(t) - 1):
            if a.group(1).lower() in ("lang", "xml:lang"):
                code = (a.group(2) or a.group(3) or a.group(4) or "").strip()
        if not code or tag.lower() in _LEER:
            continue
        tiefe, ende = 0, len(text)
        paar = re.compile(rf"<(/?){re.escape(tag)}\b(?:\"[^\"]*\"|'[^']*'|[^>\"'])*>", re.I)
        for p in paar.finditer(text, m.start()):
            if p.group(0).endswith("/>"):
                continue
            tiefe += -1 if p.group(1) else 1
            if tiefe == 0:
                ende = p.end()
                break
        aus.append((m.start(), ende, code))
    return aus


# Code in Markdown (Blöcke, Zeilen, Kommentare): Tags darin sind Beispiele.
_MD_CODE = re.compile("|".join(f"(?:{p})" for p in mt.REGELN["schutz"]["md"]
                               if "fence" in p or "`" in p or "{4}" in p or "<!--" in p), re.S | re.M)


def _sprachen(lang, karte):
    """Die Sprachen eines Textes, die äussere zuerst."""
    if karte is None:
        return [lang]
    return [lang] + sorted(set(karte) - {lang})


def _ausgenommen(html, attribut):
    """Elemente mit dem Ausnahme-Attribut maskieren, auch verschachtelt."""
    if not attribut or "=" not in attribut:
        return html
    name, wert = attribut.split("=", 1)
    wert = wert.strip("\"'")
    auf = re.compile(r"""<(?P<tag>[a-zA-Z][\w-]*)\b(?:"[^"]*"|'[^']*'|[^>"'])*\b"""
                     + re.escape(name) + r"""=["']""" + re.escape(wert) + r"""["']""")
    aus, i = [], 0
    for m in auf.finditer(html):
        if m.start() < i:
            continue
        tag, tiefe, ende = m.group("tag"), 0, len(html)
        paar = re.compile(rf"<(/?){re.escape(tag)}\b(?:\"[^\"]*\"|'[^']*'|[^>\"'])*>", re.I)
        for t in paar.finditer(html, m.start()):
            tiefe += -1 if t.group(1) else 1
            if tiefe == 0:
                ende = t.end()
                break
        aus.append(html[i:m.start()])
        aus.append(_als_tag(html[m.start():ende]))
        i = ende
    aus.append(html[i:])
    return "".join(aus)


def _verdichtet(text, ck):
    """Was der Kern ohnehin maskiert, auf ‹<x>› mit denselben Zeilenumbrüchen
    eindampfen (ein Block-Tag auf ‹<p>›): geprüft wird nur Text, die
    Zeilennummern stimmen weiter. Dazu je Zeichen der Ort im Text davor."""
    teile, herkunft, i = [], [], 0
    for m in ck.masker.rx.finditer(text):
        if m.end() == m.start():
            continue
        teile.append(text[i:m.start()])
        herkunft.extend(range(i, m.start()))
        kurz = ("<p" if mt.BLOCK.match(m.group(0)) else "<x") + "\n" * m.group(0).count("\n") + ">"
        teile.append(kurz)
        herkunft.extend([m.start()] * len(kurz))
        i = m.end()
    teile.append(text[i:])
    herkunft.extend(range(i, len(text)))
    return "".join(teile), herkunft


_ENT = re.compile(r"&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);")
# Gerade Anführungen als Entität: im Text wie das Zeichen selbst (in Tags
# stehen sie nicht mehr, die sind vorher maskiert).
_GERADE = {"&quot;": '"', "&#34;": '"', "&#x22;": '"', "&apos;": "'", "&#39;": "'", "&#x27;": "'"}


def _dekodiert(roh):
    """Entitäten auflösen, die der Kern kennt; je Zeichen der Ort im Rohtext."""
    text, ort, i = [], [], 0
    for m in _ENT.finditer(roh):
        z = mt.HTML_IN.get(m.group(0)) or _GERADE.get(m.group(0))
        if not z:
            continue
        for k in range(i, m.start()):
            text.append(roh[k])
            ort.append((k, k + 1))
        text.append(z)
        ort.append((m.start(), m.end()))
        i = m.end()
    for k in range(i, len(roh)):
        text.append(roh[k])
        ort.append((k, k + 1))
    return "".join(text), ort


def _kern_fmt(fmt):
    return {"html": "html", "md": "md", "tex": "tex"}.get(fmt, "txt")


def _kodieren(s, fmt):
    if fmt == "html":
        return s.replace(mt.NBSP, "&nbsp;").replace(mt.NNBSP, "&#8239;")
    if fmt == "tex":
        return s.replace(mt.NBSP, "~").replace(mt.NNBSP, "\\,")
    return s


# ------------------------------------------------------------------ Flicken
_ANKER, _FENSTER = (6, 4, 3), 12   # kürzere Anker nur, wo Eingriffe dicht stehen


def _unterschiede(a, b):
    """Geänderte Stellen zwischen a und b als (i1, i2, j1, j2); linear in der
    Zeilenlänge, difflib nur als Rückfall für ein Stück ohne Anker."""
    def anker(i, j, laenge):
        for summe in range(1, 2 * _FENSTER + 1):
            for da in range(max(0, summe - _FENSTER), min(summe, _FENSTER) + 1):
                ka, kb = i + da, j + summe - da
                if ka > la or kb > lb:
                    continue
                if (a[ka:ka + laenge] == b[kb:kb + laenge]
                        and (min(la - ka, lb - kb) >= laenge or la - ka == lb - kb)):
                    return da, summe - da
        return None

    aus, i, j, la, lb = [], 0, 0, len(a), len(b)
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
            continue
        treffer = next((t for t in (anker(i, j, n) for n in _ANKER) if t), None)
        if treffer is None:
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a[i:], b[j:], autojunk=False).get_opcodes():
                if op != "equal":
                    aus.append((i + i1, i + i2, j + j1, j + j2))
            return aus
        aus.append((i, i + treffer[0], j, j + treffer[1]))
        i += treffer[0]
        j += treffer[1]
    if i < la or j < lb:
        aus.append((i, la, j, lb))
    return aus


def _flicken(alt, neu, ort, fmt, nimm=None):
    a_z, b_z = alt.split("\n"), neu.split("\n")
    assert len(a_z) == len(b_z), "Reparatur darf keine Zeilen ändern"
    flicken, pos = [], 0
    for a, b in zip(a_z, b_z):
        if a != b:
            for i1, i2, j1, j2 in _unterschiede(a, b):
                if nimm is not None and not nimm(pos + i1):
                    continue
                r1 = ort[pos + i1][0]
                r2 = ort[pos + i2 - 1][1] if i2 > i1 else r1
                flicken.append((r1, r2, _kodieren(b[j1:j2], fmt)))
        pos += len(a) + 1
    return flicken


def _anwenden(roh, flicken):
    teile, ende = [], len(roh)
    for r1, r2, s in sorted(flicken, reverse=True):
        teile.append(roh[r2:ende])
        teile.append(s)
        ende = r1
    teile.append(roh[:ende])
    return "".join(reversed(teile))


# ------------------------------------------------------------------ Formate
ENDUNGEN = {".md": "md", ".markdown": "md", ".mdx": "md", ".html": "html", ".htm": "html",
            ".xhtml": "html", ".tex": "tex", ".txt": "txt"}


def format_von(pfad) -> Optional[str]:
    return ENDUNGEN.get(Path(pfad).suffix.lower())
