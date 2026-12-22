"""
feinsatz.kern – die Prüfmaschine: führt die Prüfungen der Regeldatei auf einem Text aus.

Ohne Profil, ohne Dateien; das tut feinsatz.satz. Direkt aufrufbar für Einzeltexte:
  python3 -m feinsatz.kern text.md --lang de-CH --json
  echo 'z.B. 10kg' | python3 -m feinsatz.kern - --fix

Stufen:  F Fehler · W Warnung · H Hinweis
Auto:    A sicher automatisch · H heuristisch (nur mit --fix-heuristic) · M nur Meldung
Regeln, Muster und Meldungen: regeln/regeln.json (eine Quelle); LEXIKON.md ist daraus erzeugt.
"""
from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from typing import Callable, Optional, Union

from pathlib import Path

# ---------------------------------------------------------------- Regeldatei
# Eine Quelle: Lexikon und Prüfmuster stehen in regeln/regeln.json (Schema
# regeln/regeln.schema.json). Hier wohnt nur die Maschine, die sie ausführt.
REGELN_PFAD = Path(__file__).resolve().parent / "regeln" / "regeln.json"


def lade_regeln(pfad=REGELN_PFAD) -> dict:
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


REGELN = lade_regeln()

# ---------------------------------------------------------------- Zeichen
_Z = REGELN["zeichen"]
SP = " "
NBSP = _Z["NBSP"]      # geschütztes Leerzeichen
NNBSP = _Z["NNBSP"]    # schmales geschütztes Leerzeichen
THIN = _Z["THIN"]      # Achtelgeviert/thin (umbrechbar!)
HAIR = _Z["HAIR"]      # Haarspatium
WJ = _Z["WJ"]          # Wortverbinder
ZWNJ = _Z["ZWNJ"]      # Ligaturtrenner
ZWSP = _Z["ZWSP"]
SHY = _Z["SHY"]
NDASH, MDASH, MINUS, TIMES, ELL = _Z["NDASH"], _Z["MDASH"], _Z["MINUS"], _Z["TIMES"], _Z["ELL"]
L = REGELN["bausteine"]["L"]                 # Buchstaben (grob, Latein-1)
ANYSP = f"[ {NBSP}{NNBSP}{THIN}{HAIR}]"      # irgendein horizontaler Abstand (ohne Tab)

VIS = {NBSP: "⍽", NNBSP: "⸱", THIN: "ˑ", HAIR: "ǀ", WJ: "⁀", ZWNJ: "‸", ZWSP: "␣₀", "\t": "⇥"}


def vis(s: str) -> str:
    return "".join(VIS.get(c, c) for c in s).replace("\n", "⏎")


# ---------------------------------------------------------------- Datentypen
@dataclass
class Finding:
    rule: str
    severity: str      # F/W/H
    auto: str          # A/H/M
    line: int
    message: str
    found: str
    suggestion: Optional[str]          # Anzeige: Stellvertreter für unsichtbare Zeichen
    fixed: bool = False
    ersatz: Optional[str] = None       # derselbe Vorschlag in echten Zeichen
    anfang: int = 0                    # Zeichenposition der Fundstelle im Text
    ende: int = 0
    spalte: int = 1


Repl = Union[str, Callable[[re.Match], object], None]


@dataclass
class Rule:
    id: str
    severity: str
    auto: str
    message: str
    pattern: re.Pattern
    repl: Repl = None
    langs: Optional[set] = None      # None = alle
    formats: Optional[set] = None    # None = alle Eingabeformate
    flags: dict = field(default_factory=dict)
    ids: frozenset = frozenset()     # alle Regel-IDs, die diese Prüfung melden kann


def regel_ids(pr: dict) -> set:
    """Die Regel-IDs einer Prüfung: ihre eigene und die je Meldung (ZE01 meldet
    den fehlenden Abstand, ZE02 den vorhandenen, der geschützt werden muss)."""
    return {pr["regel"], *pr.get("regel_je_meldung", {}).values()}


# ---------------------------------------------------------------- Sprachen
def gilt_fuer(lang: str, eintrag: dict) -> bool:
    """Sprachbereiche nach RFC 4647 (Präfix): der längste Treffer entscheidet,
    bei Gleichstand schlägt ‹ausser›. Ohne ‹sprachen› gilt ‹*›."""
    def passt(tag):
        return tag == "*" or lang == tag or lang.startswith(tag + "-")
    best = (-1, False)
    for tag in eintrag.get("sprachen") or ["*"]:
        if passt(tag):
            best = max(best, (0 if tag == "*" else len(tag), True), key=lambda t: t[0])
    for tag in eintrag.get("ausser", []):
        if passt(tag):
            n = 0 if tag == "*" else len(tag)
            if n >= best[0]:
                best = (n, False)
    return best[1]


def unterstuetzt(lang: str) -> Optional[str]:
    """Sprache der Regeldatei zu einem Tag: genau, sonst Hauptsprache, sonst None."""
    sp = REGELN["sprachen"]
    if lang in sp:
        return lang
    haupt = lang.split("-")[0]
    return haupt if haupt in sp else None


_SPRACHWERT = re.compile(r"⟨(?:Q1O|Q1C|Q2O|Q2C|AUF|ZU|PUNKT)⟩")
_SPRACHVERFAHREN = {"anfuehrung_doppelt", "anfuehrung_einfach", "gedankenstrich"}


def sprachabhaengig(pr: dict) -> bool:
    """Hängt die Prüfung von der Sprache ab? Ja, wenn sie Sprachen nennt oder
    ausnimmt, Zeichen der Sprache braucht (Anführung, Klammern, Satzzeichen)
    oder ein Verfahren nach Sprache führt."""
    if "sprachen" in pr or "ausser" in pr or pr.get("verfahren") in _SPRACHVERFAHREN:
        return True
    return any(_SPRACHWERT.search(pr.get(k) or "") for k in ("muster", "ersatz"))


def sprache(lang: str, quotes: str = "auto") -> dict:
    """Satzparameter einer Sprache: genau, sonst Hauptsprache. Eine Sprache
    ohne Eintrag bekommt die Werte von en, aber make_rules lässt für sie alle
    sprachabhängigen Prüfungen weg; die Werte wirken also nirgends."""
    sp = REGELN["sprachen"]
    key = unterstuetzt(lang) or "en"
    d = sp[key]
    while "wie" in d:
        d = sp[d["wie"]]
    variante = d.get("varianten", {}).get(quotes)
    return {**d, **variante} if variante else d


# Hausentscheide zum deutschen Satz (Profil, ‹sprachen›): Anführung und Uhrzeit
# laufen wie in der genannten Sprache, alles übrige bleibt, wie es ist.
ANFUEHRUNG = {"unten": ("de", "auto"), "innen": ("de", "guillemets"), "aussen": ("de-CH", "auto")}
UHRZEIT = {"doppelpunkt": "de", "punkt": "de-CH"}
_REGELN_ANFUEHRUNG = {"AZ01", "AZ02", "AZ04", "SZ10"}


def _ist_deutsch(lang: str) -> bool:
    return lang.split("-")[0] == "de"


def satzsprache(lang: str, quotes: str = "auto", anfuehrung: Optional[str] = None) -> dict:
    """Satzparameter einer Sprache, die Anführung (samt Klammern) nach Hausentscheid."""
    sp = sprache(lang, quotes)
    if not anfuehrung or not _ist_deutsch(lang):
        return sp
    wie = sprache(*ANFUEHRUNG[anfuehrung])
    return {**sp, **{k: wie[k] for k in ("anfuehrung", "klammern_auf", "klammern_zu")}}


# ---------------------------------------------------------------- Platzhalter
_PH = re.compile(r"⟨([a-z_]+:)?([A-Za-z0-9_]+)⟩")


def aufloesen(s: str, ctx: dict) -> str:
    """⟨NAME⟩ aus Zeichen, Bausteinen und Sprache; ⟨oder:liste⟩ als Alternative
    in Listenreihenfolge, ⟨oder_lang:liste⟩ längste zuerst."""
    def f(m):
        art, name = m.group(1), m.group(2)
        if art == "oder:":
            return "|".join(re.escape(x) for x in REGELN["listen"][name])
        if art == "oder_lang:":
            return "|".join(re.escape(x) for x in sorted(REGELN["listen"][name], key=len, reverse=True))
        return ctx[name]
    for _ in range(8):
        neu = _PH.sub(f, s)
        if neu == s:
            return neu
        s = neu
    raise ValueError(f"Platzhalter nicht auflösbar: {s}")


_FLAGS = {"M": re.M, "S": re.S, "I": re.I}


def _flags(namen):
    f = 0
    for n in namen or ():
        f |= _FLAGS[n]
    return f


# ---------------------------------------------------------------- Schutzbereiche
def build_mask_regex(fmt: str) -> re.Pattern:
    schutz = REGELN["schutz"]
    parts = list(schutz["allgemein"])
    if fmt in ("md", "html", "tex"):
        parts = schutz[fmt] + parts
    return re.compile("|".join(f"(?:{p})" for p in parts), re.S | re.M)


# Tags, die einen Block beginnen oder beenden: eine Anführung danach steht am
# Anfang eines Absatzes, nicht hinter einem Wort.
BLOCK = re.compile(r"<\/?(?:p|li|dd|dt|td|th|tr|h[1-6]|blockquote|figcaption|figure|caption|"
                   r"div|section|article|aside|header|footer|main|nav|address|details|summary|"
                   r"dialog|fieldset|legend|form|ul|ol|dl|table|thead|tbody|tfoot|hr|br|pre|"
                   r"body|html|option|hgroup|menu)(?=[\s/>])", re.I)


class Masker:
    def __init__(self, fmt: str):
        self.rx = build_mask_regex(fmt)

    def spans(self, text: str):
        starts, ends = [], []
        for m in self.rx.finditer(text):
            if m.end() > m.start():
                starts.append(m.start())
                ends.append(m.end())
        return starts, ends

    @staticmethod
    def overlaps(spans, a: int, b: int) -> bool:
        starts, ends = spans
        i = bisect.bisect_right(starts, b - 1) - 1
        # prüfe Kandidaten rückwärts (Spannen können verschachtelt sein)
        while i >= 0:
            if ends[i] > a and starts[i] < b:
                return True
            if starts[i] < a - 5000:
                break
            i -= 1
        return False


# ---------------------------------------------------------------- Verfahren
# Wo ein Ersatz Logik braucht, nennt die Regeldatei ein Verfahren. Jedes
# bekommt die Prüfung (Meldungen, Parameter) und das Zeichen für ‹schmal›.
def _v_abkuerzung(pr, NS):
    mel = pr["meldungen"]
    je = pr.get("regel_je_meldung", {})

    def f(m):
        gaps = m.groups()
        out = m.group(0)
        if all(g == NNBSP or g == NS for g in gaps):
            return None
        pieces = re.split(r"(?<=\.)" + f"(?:{ANYSP}|{WJ})*", m.group(0))
        pieces = [p for p in pieces if p]
        new = NS.join(pieces)
        if new == out:
            return None
        if any(g == "" for g in gaps):
            return (new, "F", mel["fehlt"], "A", je.get("fehlt"))
        return (new, "W", mel["schmal"], "A", je.get("schmal"))
    return f


def _abkuerzung_muster(ab):
    parts = ab.split(" ")
    rx = r"(?<![" + L + r"])"
    for i, p in enumerate(parts):
        esc = re.escape(p)
        if i == 0 and p[0].islower():
            esc = "[" + p[0] + p[0].upper() + "]" + re.escape(p[1:])
        rx += esc
        if i < len(parts) - 1:
            rx += f"((?:{ANYSP}|{WJ})*)"
    return rx + r"(?![" + L + r"])"


def _v_einheit(pr, NS):
    risky = pr["auto"] == "H"
    ok = set(REGELN["listen"]["ohne_abstand_ok"])
    mel = pr["meldungen"]
    je = pr.get("regel_je_meldung", {})

    def f(m):
        n, gap, u = m.group(1), m.group(2), m.group(3)
        if gap in (NNBSP, NBSP) or gap == NS:
            return None
        if gap == "" and u in ok:
            return None
        new = n + NS + u
        if gap == "":
            return (new, "F", mel["fehlt"].format(u=u), "H" if risky else "A", je.get("fehlt"))
        return (new, "W", mel["schuetzen"].format(u=u), "H" if risky else "A", je.get("schuetzen"))
    return f


def _v_waehrung(pr, NS):
    mel = pr["meldungen"]["abstand"]
    return lambda m: None if m.group(2) in (NNBSP, NBSP) else (
        m.group(1) + NS, "F" if m.group(2) == "" and m.group(1) != "€" else "W", mel, "A")


def _v_paragraf(pr, NS):
    mel = pr["meldungen"]["abstand"]
    return lambda m: None if m.group(2) in (NNBSP, NBSP) else (m.group(1) + NS, "W", mel, "A")


def _v_zahlengliederung(pr, NS, ctx):
    kontext = re.compile(aufloesen(pr["kontext"], ctx), re.I)
    plz = re.compile(aufloesen(pr["plz_folge"], ctx))
    zaehl = re.compile(aufloesen(pr["zaehlwort"], ctx))
    von, bis = pr["jahre"]
    mel = pr["meldungen"]["gliedern"]

    def gruppen(d):
        out = []
        while len(d) > 3:
            out.insert(0, d[-3:])
            d = d[:-3]
        out.insert(0, d)
        return NS.join(out)

    def f(m):
        intpart = m.group(1)
        before = m.string[max(0, m.start() - 30):m.start()]
        if kontext.search(before) or intpart.startswith("0") or before.rstrip().endswith("+"):
            return None
        after = m.string[m.end():m.end() + 25]
        if len(intpart) == 5 and plz.match(after) and not zaehl.match(after):
            return None   # vermutlich Postleitzahl
        if von <= int(intpart) <= bis and len(intpart) == 4:
            return None
        return (gruppen(intpart) + (m.group(2) or ""), "W", mel, "H")
    return f


def _v_gruppen_schmal(pr, NS):
    return lambda m: m.group(1).replace(" ", NS).replace(NBSP, NS)


def _v_apostroph_gruppen(pr, NS):
    return lambda m: m.group(1) + re.sub(r"['’]", NS, m.group(2))


def _v_iban(pr, NS):
    return lambda m: " ".join(m.group(1)[i:i + 4] for i in range(0, len(m.group(1)), 4))


def _v_mehrfach(pr, NS):
    return lambda m: NBSP if NBSP in m.group(0) else " "


def _v_fr_vor_zeichen(pr, NS):
    return lambda m: None if m.group(1) == NNBSP else NNBSP + m.group(2)


def _v_fr_guillemets(pr, NS):
    return lambda m: ("«" + NNBSP) if m.group(0).startswith("«") else (NNBSP + "»")


VERFAHREN = {"abkuerzung": _v_abkuerzung, "einheit": _v_einheit, "waehrung": _v_waehrung,
             "paragraf": _v_paragraf, "gruppen_schmal": _v_gruppen_schmal,
             "apostroph_gruppen": _v_apostroph_gruppen, "iban": _v_iban, "mehrfach": _v_mehrfach,
             "fr_vor_zeichen": _v_fr_vor_zeichen, "fr_guillemets": _v_fr_guillemets}
# Verfahren, die der Prüfer selbst führt (ganzer Text statt Ersatz je Fund)
SONDER = {"gedankenstrich": "dash", "anfuehrung_doppelt": "dquotes", "anfuehrung_einfach": "squotes",
          "mischgliederung": "mixgroup", "ligatur": "lig"}


# ---------------------------------------------------------------- Regelfabrik
def make_rules(lang: str, narrow: str, quotes: str, anfuehrung: Optional[str] = None,
               uhrzeit: Optional[str] = None) -> list[Rule]:
    """Die Prüfungen der Regeldatei für eine Sprache, in Laufreihenfolge.
    Kennt die Regeldatei die Sprache nicht, nur die sprachneutralen.
    ‹anfuehrung› und ‹uhrzeit› (nur Deutsch) wählen die Prüfungen dazu wie in
    der Sprache, deren Brauch sie folgen."""
    neutral = unterstuetzt(lang) is None
    NS = {"nnbsp": NNBSP, "nbsp": NBSP, "thin-wj": WJ + THIN + WJ}[narrow]
    sp = satzsprache(lang, quotes, anfuehrung)
    q = sp["anfuehrung"]
    wie = {}
    if _ist_deutsch(lang):
        if anfuehrung:
            wie.update(dict.fromkeys(_REGELN_ANFUEHRUNG, ANFUEHRUNG[anfuehrung][0]))
        if uhrzeit:
            wie["ZE08"] = UHRZEIT[uhrzeit]
    ctx = dict(REGELN["zeichen"])
    ctx.update(REGELN["bausteine"])
    ctx.update({"NS": NS, "Q1O": q[0], "Q1C": q[1], "Q2O": q[2], "Q2C": q[3],
                "AUF": re.escape(sp["klammern_auf"]), "ZU": re.escape(sp["klammern_zu"]),
                "PUNKT": sp["satzzeichen_ohne_abstand"]})
    R: list[Rule] = []
    for pr in REGELN["pruefungen"]:
        if not gilt_fuer(wie.get(pr["regel"], lang), pr) or (neutral and sprachabhaengig(pr)):
            continue
        formats = set(pr["formate"]) if "formate" in pr else None
        verf = pr.get("verfahren")
        if verf == "abkuerzung":
            for ab in sorted(REGELN["listen"][pr["je"]], key=len, reverse=True):   # längste zuerst (u. a. m. vor u. a.)
                rx = _abkuerzung_muster(ab)
                R.append(Rule(pr["regel"], pr["schwere"], pr["auto"], pr["meldung"], re.compile(rx),
                              _v_abkuerzung(pr, NS), None, formats, ids=frozenset(regel_ids(pr))))
            continue
        pattern = re.compile(aufloesen(pr["muster"], ctx), _flags(pr.get("flags")))
        flags = {}
        if verf in SONDER:
            repl = None
            flags = {"special": SONDER[verf], "pruefung": pr}
            if verf.startswith("anfuehrung"):
                flags["q"] = tuple(aufloesen(z, ctx) for z in pr["zeichen"])
            if verf == "gedankenstrich":
                flags["anschluss"] = re.compile(aufloesen(pr["anschluss"], ctx))
                flags["geviert"] = sp["gedankenstrich"] == "geviert"
            if verf == "mischgliederung":
                flags["gegenstueck"] = re.compile(aufloesen(pr["gegenstueck"], ctx))
            if verf == "ligatur":
                flags["ausnahmen"] = re.compile(aufloesen(pr["ausnahmen"], ctx), re.I)
                flags["mindestlaenge"] = pr["mindestlaenge"]
        elif verf == "zahlengliederung":
            repl = _v_zahlengliederung(pr, NS, ctx)
        elif verf:
            repl = VERFAHREN[verf](pr, NS)
        elif "ersatz" in pr:
            repl = aufloesen(pr["ersatz"], ctx)
        else:
            repl = None
        R.append(Rule(pr["regel"], pr["schwere"], pr["auto"], pr["meldung"], pattern, repl, None, formats, flags,
                      frozenset(regel_ids(pr))))
    return R


# ---------------------------------------------------------------- Prüfmaschine
class Checker:
    def __init__(self, lang="de", fmt="md", narrow="nnbsp", quotes="auto", fix_levels=("A",),
                 only=None, skip=None, anfuehrung=None, uhrzeit=None):
        self.lang, self.fmt = lang, fmt
        self.rules = make_rules(lang, narrow, quotes, anfuehrung, uhrzeit)
        # Jede Regel-ID wirkt allein: eine Prüfung läuft, solange eine ihrer
        # IDs gilt; Funde einer abgewählten ID fallen weg und ändern nichts.
        self.only, self.skip = set(only or ()), set(skip or ())
        if only:
            self.rules = [r for r in self.rules if r.ids & self.only]
        if skip:
            self.rules = [r for r in self.rules if r.ids - self.skip]
        self.masker = Masker(fmt)
        self.fix_levels = set(fix_levels)
        self.findings: list[Finding] = []

    def _line_of(self, text, pos, nl):
        return bisect.bisect_right(nl, pos - 1) + 1

    def _excerpt(self, text, a, b, pad=14):
        s = text[max(0, a - pad):a]
        e = text[b:b + pad]
        return vis(s + "[" + text[a:b] + "]" + e)

    def run(self, text: str) -> str:
        for rule in self.rules:
            if rule.formats and self.fmt not in rule.formats:
                continue
            sp = rule.flags.get("special")
            if sp == "dquotes":
                text = self._dquotes(text, rule)
                continue
            if sp == "squotes":
                text = self._squotes(text, rule)
                continue
            if sp == "mixgroup":
                self._mixgroup(text, rule)
                continue
            text = self._apply(text, rule)
        return text

    def _record(self, rule, text, a, b, new, sev=None, msg=None, auto=None, nl=None, rid=None):
        rid = rid or rule.id
        if rid in self.skip or (self.only and rid not in self.only):
            return False
        auto = auto or rule.auto
        fixed = auto in self.fix_levels and new is not None
        zeile = self._line_of(text, a, nl)
        anfang_zeile = nl[zeile - 2] + 1 if nl and zeile > 1 else 0
        self.findings.append(Finding(rid, sev or rule.severity, auto, zeile,
                                     msg or rule.message, self._excerpt(text, a, b),
                                     vis(new) if new is not None else None, fixed,
                                     new, a, b, a - anfang_zeile + 1))
        return fixed

    def _spans_nl(self, text):
        """Schutzbereiche und Zeilenanfänge — je Textstand nur einmal berechnet."""
        if getattr(self, "_stand", None) != text:
            self._stand = text
            self._stand_spans = self.masker.spans(text)
            self._stand_nl = [m.start() for m in re.finditer("\n", text)]
        return self._stand_spans, self._stand_nl

    def _apply(self, text, rule: Rule) -> str:
        if not rule.pattern.search(text):
            return text
        spans, nl = self._spans_nl(text)
        out, last = [], 0
        sp = rule.flags.get("special")
        for m in rule.pattern.finditer(text):
            a, b = m.start(), m.end()
            if Masker.overlaps(spans, a, max(b, a + 1)):
                continue
            sev = msg = auto = rid = None
            if sp == "dash":
                self._regel = rule
                res = self._dash(m)
                if res is None:
                    continue
                new, sev, msg, auto = res
            elif sp == "lig":
                word_m = re.match(r"[" + L + r"]+", text[m.start():])
                word = word_m.group(0) if word_m else ""
                if rule.flags["ausnahmen"].match(word) or len(word) < rule.flags["mindestlaenge"]:
                    continue
                # Präfix muss am Wortanfang stehen oder Kompositum sein: nur Fuge an Ende von group(1)
                cut = m.end(1)
                if text[cut - 1] != "f":
                    continue
                a, b = cut - 1, cut + 1
                new = text[a] + ZWNJ + text[a + 1]
                if text[cut:cut + 1] == ZWNJ:
                    continue
            elif rule.repl is None:
                new = None
            elif callable(rule.repl):
                res = rule.repl(m)
                if res is None:
                    continue
                if isinstance(res, tuple):
                    new, sev, msg, auto, *rest = res
                    rid = rest[0] if rest else None
                else:
                    new = res
            else:
                new = m.expand(rule.repl)
            if new is not None and new == text[a:b]:
                if auto != "M":
                    continue
                new = None
            if (auto or rule.auto) == "M":
                new_for_fix = None
            else:
                new_for_fix = new
            fixed = self._record(rule, text, a, b, new, sev, msg, auto, nl, rid) and new_for_fix is not None
            if fixed:
                out.append(text[last:a])
                out.append(new_for_fix)
                last = b
        out.append(text[last:])
        return "".join(out)

    def _dash(self, m):
        regel = self._regel
        mel = regel.flags["pruefung"]["meldungen"]
        left, dash, right = m.group(1), m.group(2), m.group(3)
        whole = m.group(0)
        if dash == "-" and regel.flags["anschluss"].match(m.string[m.end():]) and left.isalpha():
            return None                     # Ergänzungsstrich, siehe ST07
        if left.isdigit() and right.isdigit():
            return (None, "H", mel["zahl"], "M")
        if regel.flags["geviert"]:
            new = left + MDASH
            if dash == MDASH and whole == left + MDASH:
                return None
            return (new, "W", mel["geviert"], "H")
        new = left + NBSP + NDASH + " "
        if whole == new:
            return None
        return (new, "F" if dash == "-" else "W", mel[dash], "A")

    # ------------------------------------------------ Anführungen
    # Die Richtung einer Anführung hängt am Zeichen davor und danach. Tags und
    # Betonung (Markdown * und _) sind dafür durchsichtig, ein Block-Tag zählt
    # wie ein Zeilenanfang. Wo die Richtung nicht sicher ist, wird aus der
    # Korrektur ein Vorschlag (Auto H).
    def _quote_umfeld(self, text):
        spans = self.masker.spans(text)
        vor, nach, block = {}, {}, set()
        for a, b in zip(*spans):
            if text[a] != "<" or text[b - 1] != ">":
                continue
            vor[b] = min(a, vor.get(b, a))
            nach[a] = max(b, nach.get(a, b))
            if BLOCK.match(text, a):
                block.add(b)
        return spans, vor, nach, block

    def _davor(self, text, i, vor):
        """Zeichen vor i über Inline-Tags hinweg (Leerzeichen am Block- oder
        Textanfang) und ob ein Tag dazwischen lag."""
        j, ueber = i, False
        while j > 0:
            a = vor.get(j)
            if a is not None:
                if BLOCK.match(text, a):
                    return " ", ueber
                j, ueber = a, True
            elif self.fmt == "md" and text[j - 1] in "*_":
                j, ueber = j - 1, True
            else:
                break
        return (text[j - 1] if j else " "), ueber

    def _danach(self, text, i, nach):
        j = i + 1
        while j < len(text):
            b = nach.get(j)
            if b is not None:
                if BLOCK.match(text, j):
                    return " "
                j = b
            elif self.fmt == "md" and text[j] in "*_":
                j += 1
            else:
                break
        return text[j] if j < len(text) else " "

    def _dquotes(self, text, rule):
        q_open, q_close = rule.flags["q"]
        unklar = rule.flags["pruefung"].get("meldungen", {}).get("unklar")
        spans, vor, nach, block = self._quote_umfeld(text)
        nl = [i for i, c in enumerate(text) if c == "\n"]
        chars = list(text)
        depth_open = False
        absatz, wahl = 0, []
        for i, c in enumerate(text):
            if i in block:
                depth_open = False          # neuer Block setzt zurück
                absatz += 1
            if c == "\n" and i + 1 < len(text) and text[i + 1] == "\n":
                depth_open = False          # Absatzende setzt zurück
                absatz += 1
            if c != '"' or Masker.overlaps(spans, i, i + 1):
                continue
            prev, _ = self._davor(text, i, vor)
            nxt = self._danach(text, i, nach)
            if prev.isdigit() and not depth_open:
                continue                    # vermutlich Zoll (ZE14)
            vorn = prev.isspace() or prev in "([{–—/" + NBSP
            opening = vorn
            if depth_open and not (prev.isspace() and nxt.isalnum()):
                opening = False
            if not depth_open and nxt.isspace():
                opening = False
            if opening:
                sicher = not depth_open             # sonst: zweite Ebene oder vergessenes Ende
            else:
                sicher = depth_open and not prev.isspace() and not nxt.isalnum()
            depth_open = opening
            wahl.append((i, q_open if opening else q_close, sicher, absatz))
        # Ist eine Anführung im Absatz unklar, sind es alle: die Paare hängen
        # aneinander, eine halbe Korrektur wäre ein neuer Fehler.
        zweifel = {ab for _, _, sicher, ab in wahl if not sicher} if unklar else set()
        for i, new, _, ab in wahl:
            auto = "H" if ab in zweifel else None
            if self._record(rule, text, i, i + 1, new, msg=unklar if auto else None, auto=auto, nl=nl):
                chars[i] = new
        return "".join(chars)

    def _squotes(self, text, rule):
        q_open, q_close = rule.flags["q"]
        mel = rule.flags["pruefung"]["meldungen"]
        spans, vor, nach, _ = self._quote_umfeld(text)
        nl = [i for i, c in enumerate(text) if c == "\n"]
        chars = list(text)

        def oeffnet(k):
            pv, _ = self._davor(text, k, vor)
            return (pv.isspace() or pv in "([") and self._danach(text, k, nach).isalpha()

        for m in re.finditer("'", text):
            i = m.start()
            if Masker.overlaps(spans, i, i + 1):
                continue
            prev, _ = self._davor(text, i, vor)
            nxt = self._danach(text, i, nach)
            if prev.isdigit():
                continue  # Fuß/Minute (ZE14)
            if prev.isalpha() and (nxt.isspace() or nxt in ".,;:!?)" or i + 1 == len(text)):
                # Apostroph am Wortende (Hans') – oder schließende halbe Anführung
                line_start = text.rfind("\n", 0, i) + 1
                opener = any(oeffnet(k) for k in range(line_start, i) if text[k] == "'")
                new = q_close if opener else "’"
                msg = mel["zu"] if opener else mel["apostroph"]
                auto = "H" if opener else "A"
            elif (prev.isspace() or prev in "([") and nxt.isalpha():
                line_end = text.find("\n", i)
                rest = text[i + 1: line_end if line_end != -1 else len(text)]
                closer = re.search(r"[" + L + r".!?]'(?![" + L + r"])", rest)
                new = q_open if closer else "’"
                msg = mel["auf"] if closer else mel["apostroph_anfang"]
                auto = "H"
            else:
                continue
            fixed = self._record(rule, text, i, i + 1, new, "F", msg, auto, nl)
            if fixed:
                chars[i] = new
        return "".join(chars)

    def _mixgroup(self, text, rule):
        dots = list(rule.pattern.finditer(text))
        spaced = rule.flags["gegenstueck"].search(text)
        if dots and spaced:
            nl = [i for i, c in enumerate(text) if c == "\n"]
            m = dots[0]
            self._record(rule, text, m.start(), m.end(), None, nl=nl)


# ---------------------------------------------------------------- Ein-/Ausgabe
HTML_IN = {"&nbsp;": NBSP, "&#160;": NBSP, "&#xA0;": NBSP, "&#xa0;": NBSP, "&#8239;": NNBSP,
           "&#x202F;": NNBSP, "&#x202f;": NNBSP, "&thinsp;": THIN, "&#8201;": THIN, "&hairsp;": HAIR,
           "&#8202;": HAIR, "&ndash;": NDASH, "&mdash;": MDASH, "&hellip;": ELL, "&bdquo;": "„",
           "&ldquo;": "“", "&rdquo;": "”", "&lsquo;": "‘", "&rsquo;": "’", "&sbquo;": "‚",
           "&laquo;": "«", "&raquo;": "»", "&minus;": MINUS, "&times;": TIMES, "&zwnj;": ZWNJ,
           "&NoBreak;": WJ, "&#8288;": WJ}
HTML_OUT = {NBSP: "&nbsp;", NNBSP: "&#8239;", THIN: "&thinsp;", HAIR: "&hairsp;", ZWNJ: "&zwnj;",
            WJ: "&#8288;", SHY: "&shy;"}
TEX_OUT = {NBSP: "~", NNBSP: "\\,", THIN: "\\,", HAIR: "\\hspace{0.04em}", ZWNJ: "\\textcompwordmark{}", WJ: ""}


def decode_in(text, fmt):
    if fmt == "html":
        for k, v in HTML_IN.items():
            text = text.replace(k, v)
    return text


def encode_out(text, outfmt):
    table = {"html": HTML_OUT, "latex": TEX_OUT}.get(outfmt)
    if table:
        text = "".join(table.get(c, c) for c in text)
    return text


def guess_fmt(path):
    p = path.lower()
    if p.endswith((".md", ".markdown", ".mdx", ".qmd", ".rmd")):
        return "md"
    if p.endswith((".html", ".htm", ".xhtml", ".svelte", ".vue", ".jsx", ".tsx")):
        return "html"
    if p.endswith((".tex", ".ltx")):
        return "tex"
    return "txt"


SEV_ORDER = {"F": 0, "W": 1, "H": 2}
SEV_NAME = {"F": "Fehler", "W": "Warnungen", "H": "Hinweise"}


def report(findings, path, lang, fmt):
    lines = [f"## Mikrotypografie-Prüfung: {path}", f"Sprache: {lang} · Eingabe: {fmt}"]
    cnt = {k: sum(1 for f in findings if f.severity == k) for k in "FWH"}
    fixed = sum(1 for f in findings if f.fixed)
    lines.append(f"Fehler: {cnt['F']} · Warnungen: {cnt['W']} · Hinweise: {cnt['H']} · korrigiert: {fixed}")
    lines.append("Legende: ⍽ geschützt · ⸱ schmal geschützt · ˑ thin · ǀ Haarspatium · ‸ ZWNJ · [ ] Fundstelle")
    for sev in "FWH":
        group = sorted([f for f in findings if f.severity == sev], key=lambda f: (f.line, f.rule))
        if not group:
            continue
        lines.append(f"\n### {SEV_NAME[sev]}")
        for f in group:
            arrow = f" → „{f.suggestion}“" if f.suggestion is not None else ""
            mark = " ✔" if f.fixed else ("" if f.auto != "M" else " (manuell)")
            lines.append(f"- Z. {f.line} [{f.rule}/{f.auto}] {f.message}: {f.found}{arrow}{mark}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mikrotypografie: Abstandsregeln prüfen und korrigieren")
    ap.add_argument("input", help="Datei oder - für stdin")
    ap.add_argument("--lang", default="de", choices=["de", "de-DE", "de-AT", "de-CH", "en", "en-US", "en-GB", "fr", "fr-CH"])
    ap.add_argument("--input-format", choices=["md", "html", "tex", "txt"], help="sonst aus Dateiendung")
    ap.add_argument("--format", default="unicode", choices=["unicode", "html", "latex"],
                    help="Schreibweise der Sonder-Leerzeichen in der Ausgabe")
    ap.add_argument("--narrow", default="nnbsp", choices=["nnbsp", "nbsp", "thin-wj"],
                    help="Zeichen für „schmal geschützt“ (nbsp, falls die Schrift U+202F nicht hat)")
    ap.add_argument("--quotes", default="auto", choices=["auto", "guillemets"],
                    help="de: „…“ (auto) oder »…«")
    ap.add_argument("--fix", action="store_true", help="sichere Korrekturen anwenden (Auto A)")
    ap.add_argument("--fix-heuristic", action="store_true", help="zusätzlich heuristische Korrekturen (Auto H)")
    ap.add_argument("-o", "--output", help="Ausgabedatei (sonst stdout bei --fix)")
    ap.add_argument("--json", action="store_true", help="Befunde als JSON")
    ap.add_argument("--only", help="nur diese Regel-IDs (kommagetrennt)")
    ap.add_argument("--skip", help="diese Regel-IDs auslassen")
    ap.add_argument("--fail-on", default="F", choices=["F", "W", "H", "none"], help="Exit 1 ab dieser Stufe")
    a = ap.parse_args(argv)

    lang = {"de-DE": "de", "de-AT": "de", "en-US": "en"}.get(a.lang, a.lang)
    raw = sys.stdin.read() if a.input == "-" else open(a.input, encoding="utf-8").read()
    fmt = a.input_format or (guess_fmt(a.input) if a.input != "-" else "txt")
    text = decode_in(raw, fmt)
    levels = ["A"] + (["H"] if a.fix_heuristic else []) if (a.fix or a.fix_heuristic) else []
    ck = Checker(lang, fmt, a.narrow, a.quotes, levels,
                 set(a.only.split(",")) if a.only else None, set(a.skip.split(",")) if a.skip else None)
    out = ck.run(text)

    if a.fix or a.fix_heuristic:
        outfmt = a.format
        if fmt == "html" and outfmt == "unicode":
            outfmt = "html"
        result = encode_out(out, outfmt)
        if a.output:
            open(a.output, "w", encoding="utf-8").write(result)
        elif not a.json:
            sys.stdout.write(result)
    if a.json:
        print(json.dumps([asdict(f) for f in ck.findings], ensure_ascii=False, indent=1))
    elif not (a.fix or a.fix_heuristic) or a.output:
        print(report(ck.findings, a.input, a.lang, fmt), file=sys.stdout if a.output or not a.fix else sys.stderr)
    elif a.fix and not a.output:
        print(report(ck.findings, a.input, a.lang, fmt), file=sys.stderr)

    if a.fail_on != "none":
        lim = SEV_ORDER[a.fail_on]
        if any(SEV_ORDER[f.severity] <= lim for f in ck.findings if not f.fixed):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
