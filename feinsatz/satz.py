"""feinsatz.satz – Dateien, Profil und Tor über dem Kern.

Der Kern (feinsatz.kern) prüft einen Text. Hier kommt dazu, was ein Projekt
braucht:

- Formate: HTML (Code, Tags und Ausnahmen maskiert, Entitäten gelesen und
  geschrieben), Markdown, LaTeX, Text.
- Profil: was aus ist, was nie gemeldet wird, wie eine Sprache läuft
  (profil.schema.json). Ein Profil ändert keine Regel.
- Tor und Bericht: Funde der Stufe ‹tor› (Standard A, sicher automatisch)
  sind rot; Funde der Stufe ‹bericht› (Standard H) sind Hinweise.
- Reparatur: ändert nur Leerzeichen, Striche und Punkte und lässt alles
  andere Byte für Byte stehen; die Stelle eines abgewählten Fundes bleibt
  unberührt.
"""
from __future__ import annotations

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
    """BCP-47-Tag auf eine Sprache der Regeldatei: genau, sonst Hauptsprache."""
    code = (code or standard).strip().replace("_", "-")
    teile = code.split("-")
    genau = teile[0].lower() + ("-" + teile[1].upper() if len(teile) > 1 else "")
    if genau in SPRACHEN:
        return genau
    if teile[0].lower() in SPRACHEN:
        return teile[0].lower()
    return "en"


def html_sprache(html: str) -> Optional[str]:
    m = re.search(r"<html[^>]*\slang=[\"']([^\"']+)", html, re.I)
    return m.group(1) if m else None


# ------------------------------------------------------------------ Prüfer
class SatzChecker(mt.Checker):
    """Kern mit Ort je Fund (für Profil und Reparatur) und Gedankenstrich nach Profil."""

    def __init__(self, *a, profil: Profil, **k):
        self.profil = profil
        super().__init__(*a, **k)

    def _record(self, rule, text, a, b, new, sev=None, msg=None, auto=None, nl=None):
        fixed = super()._record(rule, text, a, b, new, sev, msg, auto, nl)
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

    # -------------------------------------------------- Prüfer je Sprache
    def _checker(self, lang, fmt, fix):
        sp = self.profil.sprachen.get(lang, {})
        als = normiert(sp.get("als", lang))
        ohne = self.profil.aus | set(sp.get("ohne", []))
        schluessel = (als, fmt, frozenset(ohne), fix)
        if schluessel not in self._cache:
            self._cache[schluessel] = SatzChecker(als, fmt, narrow=self.profil.schmal,
                                                  fix_levels=("A",) if fix else (), skip=ohne,
                                                  profil=self.profil)
        ck = self._cache[schluessel]
        ck.findings = []
        return ck

    def gilt(self, f, stufe) -> bool:
        """Gehört der Fund zur Stufe — und ist er nicht abgewählt?"""
        if f.auto != stufe:
            return False
        for n in self.profil.nie:
            if (f.rule == n["regel"] and n.get("auto", f.auto) == f.auto
                    and (n["stelle"] is None or n["stelle"].search(f.stelle[2]))
                    and (n["umfeld"] is None or n["umfeld"].match(f.umfeld))):
                return False
        return True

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
        text = TAG.sub(lambda m: _als_tag(m.group(0)), text)
        return self._vermerkt(text, html)

    # -------------------------------------------------- Prüfen
    def pruefen(self, roh: str, fmt: str, sprache: Optional[str] = None):
        """Alle Funde eines Textes, je mit .stufe ‹tor›, ‹bericht› oder None."""
        lang, maske, _ = self._vorbereiten(roh, fmt, sprache)
        ck = self._checker(lang, _kern_fmt(fmt), False)
        ck.run(_verdichtet(maske, ck) if fmt == "html" else maske)
        aus = []
        for f in ck.findings:
            f.stufe = "tor" if self.gilt(f, self.profil.tor) else (
                "bericht" if self.gilt(f, self.profil.bericht) else None)
            if f.stufe:
                aus.append(f)
        return aus

    def _vorbereiten(self, roh, fmt, sprache):
        if fmt == "html":
            lang = normiert(sprache or html_sprache(roh), self.sprache)
            maske, ort = _dekodiert(self._html_text(roh))
        else:
            lang = normiert(sprache, self.sprache)
            maske = self._vermerkt(roh)
            ort = None
        return lang, maske, ort

    # -------------------------------------------------- Reparieren
    def reparieren(self, roh: str, fmt: str, sprache: Optional[str] = None, heuristisch=False):
        """(neuer Text, Zahl der reparierten Torfunde)."""
        lang, maske, ort = self._vorbereiten(roh, fmt, sprache)
        stufen = {"A"} | ({"H"} if heuristisch else set())
        neu, zahl = self._reparieren(maske, lang, _kern_fmt(fmt), stufen)
        if not zahl:
            return roh, 0
        if ort is None:
            ort = [(k, k + 1) for k in range(len(roh))]
        return _anwenden(roh, _flicken(maske, neu, ort, fmt)), zahl

    def _reparieren(self, text, lang, kfmt, stufen):
        ck = self._checker(lang, kfmt, False)
        ck.run(text)
        ziel = [f for f in ck.findings if any(self.gilt(f, s) for s in stufen) and f.suggestion is not None]
        if not ziel:
            return text, 0
        # Abgewählte Stellen plombieren, damit die Reparatur sie nicht anfasst.
        # Nur Stufen, die die Reparatur schreibt: eine Plombe auf einem blossen
        # Hinweis (ST03 auf ‹10-12›) verdeckte sonst den Nachbarn (ZE01 ‹12 Uhr›).
        plomben = sorted({f.stelle[:2] for f in ck.findings
                          if f.auto in stufen and f.suggestion is not None
                          and not any(self.gilt(f, s) for s in stufen)})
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
    eindampfen: geprüft wird nur Text, die Zeilennummern stimmen weiter."""
    return ck.masker.rx.sub(lambda m: "<x" + "\n" * m.group(0).count("\n") + ">", text)


_ENT = re.compile(r"&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);")


def _dekodiert(roh):
    """Entitäten auflösen, die der Kern kennt; je Zeichen der Ort im Rohtext."""
    text, ort, i = [], [], 0
    for m in _ENT.finditer(roh):
        z = mt.HTML_IN.get(m.group(0))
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
_ANKER, _FENSTER = 6, 12


def _unterschiede(a, b):
    """Geänderte Stellen zwischen a und b als (i1, i2, j1, j2); linear in der
    Zeilenlänge, difflib nur als Rückfall für ein Stück ohne Anker."""
    aus, i, j, la, lb = [], 0, 0, len(a), len(b)
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
            continue
        treffer = None
        for summe in range(1, 2 * _FENSTER + 1):
            for da in range(max(0, summe - _FENSTER), min(summe, _FENSTER) + 1):
                db = summe - da
                ka, kb = i + da, j + db
                if ka > la or kb > lb:
                    continue
                if (a[ka:ka + _ANKER] == b[kb:kb + _ANKER]
                        and (min(la - ka, lb - kb) >= _ANKER or la - ka == lb - kb)):
                    treffer = (da, db)
                    break
            if treffer:
                break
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


def _flicken(alt, neu, ort, fmt):
    a_z, b_z = alt.split("\n"), neu.split("\n")
    assert len(a_z) == len(b_z), "Reparatur darf keine Zeilen ändern"
    flicken, pos = [], 0
    for a, b in zip(a_z, b_z):
        if a != b:
            for i1, i2, j1, j2 in _unterschiede(a, b):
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
