#!/usr/bin/env python3
"""Messgerüst: Was tut ein Prüfer an einem Text, den jemand von Hand gesetzt hat?

    python3 wirksamkeit/messen.py                       # alle Prüflinge, /feinsatz
    python3 wirksamkeit/messen.py --werkzeug alle       # dazu Typopo und SmartyPants
    python3 wirksamkeit/messen.py --stellen blinde-stellen   # jede Stelle eines Textes
    python3 wirksamkeit/messen.py --pruefen             # nur Ablage und Angaben prüfen
    python3 wirksamkeit/messen.py --json

Je Text ein Ordner mit text.json, dem Original und der richtigen Fassung
(Format: README.md). Verglichen werden drei Fassungen: Original, richtig,
Werkzeug. Gezählt wird je Stelle, das ist eine zusammenhängende Änderung;
jedes Anführungszeichen zählt für sich.

  richtig    das Werkzeug setzt die Stelle wie die richtige Fassung
  falsch     es ändert etwas, das stehen bleiben soll (‹unnötig›), oder die
             richtige Stelle in eine andere Fassung (‹anders›)
  gemeldet   es zeigt auf die Stelle, ohne eine Fassung vorzuschlagen
  übersehen  es tut nichts
  offen      hier lässt die korrigierende Person mehrere Fassungen gelten;
             zählt weder richtig noch falsch

Bei /feinsatz getrennt: A setzt `fix` von selbst, H ist ein Vorschlag, über
den ein Mensch entscheidet. Quoten rechnet das Gerüst keine: Prüflinge sind
selbst gebaut und sagen nichts über die Wirksamkeit.
"""
import argparse
import bisect
import collections
import difflib
import html
import itertools
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parent
sys.path.insert(0, str(WURZEL))
from feinsatz import __version__  # noqa: E402
from feinsatz.kern import NBSP, NNBSP, vis  # noqa: E402
from feinsatz.satz import CODE, TAG, Satz, format_von  # noqa: E402

LIZENZEN = {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "gemeinfrei", "MIT", "Einwilligung"}
ANFUEHRUNG = set("\"'„“”»«‚‘’›‹")
OHNE = "ohne Regel"


class Fehler(SystemExit):
    pass


# ------------------------------------------------------------------ Texte laden
@dataclass
class Text:
    id: str
    art: str            # korpus | pruefling
    sprache: str
    format: str
    original: str
    richtig: str
    angaben: dict
    ort: Path
    stellen: list = field(default_factory=list)      # [{text, nr?, regel? | offen?}]
    unversehrt: list = field(default_factory=list)   # Wortlaut, der bleiben muss


def laden(ordner: Path) -> Text:
    datei = ordner / "text.json"
    d = json.loads(datei.read_text(encoding="utf-8"))

    def soll(gut, was):
        if not gut:
            raise Fehler(f"{datei}: {was}")
    for k in ("art", "titel", "quelle", "lizenz", "sprache", "original", "richtig", "korrektur"):
        soll(d.get(k), f"‹{k}› fehlt")
    soll(d["art"] in ("korpus", "pruefling"), "‹art› ist korpus oder pruefling")
    soll(d["lizenz"] in LIZENZEN, f"Lizenz ‹{d['lizenz']}› nicht vorgesehen ({', '.join(sorted(LIZENZEN))})")
    k = d["korrektur"]
    soll(isinstance(k, dict) and k.get("wer") and k.get("am") and "hilfsmittel" in k,
         "‹korrektur› braucht wer, am und hilfsmittel")
    if d["art"] == "korpus":
        soll(d.get("nachweis"), "ein Korpustext braucht den ‹nachweis› seiner Lizenz")
        soll(k["hilfsmittel"] == "keine",
             "die richtige Fassung eines Korpustexts entsteht von Hand, ohne Prüfer und ohne Sprachmodell")
    fmt = format_von(d["original"])
    soll(fmt and format_von(d["richtig"]) == fmt, "Original und richtige Fassung brauchen dasselbe bekannte Format")

    def lies(name):
        with open(ordner / name, encoding="utf-8", newline="") as f:
            return f.read()
    t = Text(ordner.name, d["art"], d["sprache"], fmt, lies(d["original"]), lies(d["richtig"]), d, ordner,
             d.get("stellen", []), d.get("unversehrt", []))
    soll(t.original.count("\n") == t.richtig.count("\n"),
         "die richtige Fassung hat mehr oder weniger Zeilen als das Original; Zeilen bleiben, wie sie sind")
    for s in t.stellen:
        soll(("regel" in s) != ("offen" in s), f"Stelle ‹{s.get('text')}› braucht entweder regel oder offen")
        soll(finde(t.original, s) is not None, f"Stelle ‹{s['text']}› steht nicht (oder mehrmals, dann mit nr) im Original")
    for u in t.unversehrt:
        soll(u in t.original and u in t.richtig, f"‹unversehrt› {u!r} steht nicht in beiden Fassungen")
    beruehrt = geschuetzt_beruehrt(t, t.richtig)
    soll(not beruehrt, f"die richtige Fassung ändert Geschütztes: {beruehrt[:3]}")
    return t


def finde(roh: str, s: dict):
    """(Anfang, Ende) einer im Wortlaut genannten Stelle; ‹nr› zählt ab 1."""
    orte = [m.start() for m in re.finditer(re.escape(s["text"]), roh)]
    if "nr" not in s and len(orte) != 1 or not 0 < s.get("nr", 1) <= len(orte):
        return None
    a = orte[s.get("nr", 1) - 1]
    return a, a + len(s["text"])


def alle_texte(ziele) -> list:
    ordner = [Path(z) if (Path(z) / "text.json").exists() else HIER / "prueflinge" / z for z in ziele] if ziele else \
        [d.parent for w in ("prueflinge", "korpus") for d in sorted((HIER / w).glob("*/text.json"))]
    for o in ordner:
        if not (o / "text.json").exists():
            raise Fehler(f"{o}: kein text.json")
    return [laden(o) for o in ordner]


# ------------------------------------------------------------------ Geschütztes
# Eigene Lesart, nicht die des Kerns: Sonst fiele nicht auf, wenn er eine
# Ausnahme nicht mehr erkennt.
class _Bereiche(HTMLParser):
    FEST = {"pre", "code", "kbd", "samp", "script", "style", "textarea"}
    LEER = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.zeilen = [0] + [m.end() for m in re.finditer("\n", text)]
        self.text, self.offen, self.spannen = text, [], []
        self.feed(text)
        self.close()
        for _, a, fest in self.offen:           # nie geschlossen: gilt bis zum Schluss
            if fest:
                self.spannen.append((a, len(text)))

    def _hier(self):
        z, s = self.getpos()
        return self.zeilen[z - 1] + s

    def handle_starttag(self, tag, attrs):
        a = self._hier()
        self.spannen.append((a, a + len(self.get_starttag_text())))
        if tag not in self.LEER:
            self.offen.append((tag, a, tag in self.FEST or ("data-feinsatz", "aus") in attrs))

    def handle_startendtag(self, tag, attrs):
        a = self._hier()
        self.spannen.append((a, a + len(self.get_starttag_text())))

    def handle_endtag(self, tag):
        a = self._hier()
        e = self.text.find(">", a) + 1 or len(self.text)
        self.spannen.append((a, e))
        if any(t == tag for t, _, _ in self.offen):
            while self.offen:
                t, von, fest = self.offen.pop()
                if fest:
                    self.spannen.append((von, e))
                if t == tag:
                    break

    def handle_comment(self, data):
        a = self._hier()
        self.spannen.append((a, a + len(data) + 7))


_MD_FEST = re.compile(r"^(```|~~~).*?^\1[^\n]*$|(?<!`)(`+)(?!`).+?(?<!`)\2(?!`)|(?<=\]\()[^)\s]+|https?://[^\s<>)]+",
                      re.S | re.M)


def geschuetzt(roh: str, fmt: str, unversehrt=()) -> list:
    """[(Anfang, Ende)] im Rohtext: Code, Tags, Kommentare, Adressen, Ausnahmen
    (data-feinsatz, Vermerk) und was der Text selbst als unversehrt nennt."""
    aus, text = [], roh
    if fmt == "md":
        aus += [m.span() for m in _MD_FEST.finditer(roh)]
        text = _MD_FEST.sub(lambda m: re.sub(r"[^\n]", "x", m.group(0)), roh)
    if fmt in ("html", "md"):
        aus += _Bereiche(text).spannen
    aus += [m.span() for m in re.finditer(r"^.*feinsatz: aus.*$", roh, re.M)]
    for u in unversehrt:
        aus += [m.span() for m in re.finditer(re.escape(u), roh)]
    return sorted(aus)


def geschuetzt_beruehrt(t, neu: str) -> list:
    """Was eine Fassung an Geschütztem ändert: [(Zeile, vorher, nachher)]."""
    aus = []
    for a, b, ersatz in stuecke(t.original, neu):
        if any(x < b and a < y or a == b and x < a < y for x, y in geschuetzt(t.original, t.format, t.unversehrt)):
            aus.append((t.original.count("\n", 0, a) + 1, vis(t.original[a:b]), vis(ersatz)))
    return aus


# ------------------------------------------------------------------ Vergleich
def gelesen(roh: str, fmt: str):
    """(Text, Ort je Zeichen): in HTML die Entitäten ausserhalb von Tags und
    Code als Zeichen, damit &nbsp; und U+00A0 dieselbe Fassung sind."""
    if fmt != "html":
        return roh, list(range(len(roh)))
    fest = [m.span() for m in re.finditer(f"{CODE.pattern}|{TAG.pattern}", roh, re.S | re.I)]
    text, ort, i = [], [], 0
    for m in re.finditer(r"&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]\w*);", roh):
        if any(a <= m.start() < b for a, b in fest):
            continue
        z = html.unescape(m.group(0))
        text += [roh[i:m.start()], z]
        ort += [*range(i, m.start()), *[m.start()] * len(z)]
        i = m.end()
    text.append(roh[i:])
    ort += range(i, len(roh))
    return "".join(text), ort


def _zeichenweise(a: str, b: str, x: int):
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if i2 - i1 == j2 - j1:
            yield from ((x + i1 + k, x + i1 + k + 1, b[j1 + k]) for k in range(i2 - i1))
        else:
            yield x + i1, x + i2, b[j1:j2]


def stuecke(a: str, b: str) -> list:
    """Kleinste Änderungen von a nach b: [(Anfang, Ende, Ersatz)] in a."""
    za, zb = a.splitlines(True), b.splitlines(True)
    anfang = [0, *itertools.accumulate(map(len, za))]
    aus = []
    ops = [("replace", 0, len(za), 0, len(zb))] if len(za) == len(zb) else \
        difflib.SequenceMatcher(None, za, zb, autojunk=False).get_opcodes()
    for op, i1, i2, j1, j2 in ops:
        if op == "equal":
            continue
        if i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                if za[i1 + k] != zb[j1 + k]:
                    aus += _zeichenweise(za[i1 + k], zb[j1 + k], anfang[i1 + k])
        else:
            aus += _zeichenweise("".join(za[i1:i2]), "".join(zb[j1:j2]), anfang[i1])
    return aus


def gruppen(a: str, teile: list) -> list:
    """Stellen: was aneinanderstösst, gehört zusammen; Anführungen stehen allein."""
    aus, allein = [], False
    for t in teile:
        q = t[1] - t[0] == 1 and a[t[0]] in ANFUEHRUNG
        if aus and aus[-1][-1][1] == t[0] and not q and not allein:
            aus[-1].append(t)
        else:
            aus.append([t])
        allein = q
    return aus


def _setze(a: str, von: int, bis: int, teile) -> str:
    aus, i = [], von
    for x, y, neu in sorted(teile):
        aus += [a[i:x], neu]
        i = y
    return "".join(aus) + a[i:bis]


def _gleich_breit(s: str) -> str:
    return s.replace(NNBSP, NBSP)


@dataclass
class Stelle:
    a: int
    b: int
    war: str
    soll: str
    ist: str
    urteil: str              # behoben | anders | uebersehen | unnoetig
    nur_breite: bool = False  # anders, aber nur geschützt statt schmal geschützt


def vergleiche(orig: str, soll: str, ist: str):
    """(je Stelle der richtigen Fassung ein Urteil, dazu die unnötigen Eingriffe)."""
    gold = gruppen(orig, stuecke(orig, soll))
    werk = stuecke(orig, ist)

    def trifft(t, g):
        x, y = g[0][0], g[-1][1]
        a, b = t[:2]
        return (a < y and x < b) or (a == b == x == y) or (a == b and x < a < y) or (x == y and a < x < b)
    # Gold und Werkzeug, die sich überschneiden, bilden zusammen einen Fall
    faelle = []
    for g in gold:
        faelle.append(([g], [t for t in werk if trifft(t, g)]))
    i = 0
    while i + 1 < len(faelle):
        if set(faelle[i][1]) & set(faelle[i + 1][1]):
            g, w = faelle.pop(i + 1)
            faelle[i] = (faelle[i][0] + g, faelle[i][1] + [t for t in w if t not in faelle[i][1]])
        else:
            i += 1
    frei = [t for t in werk if not any(t in w for _, w in faelle)]
    urteile = []
    for g, w in faelle:
        teile = [t for x in g for t in x]
        x, y = min(t[0] for t in teile + w), max(t[1] for t in teile + w)
        rand = [t for t in frei if t[1] == x or t[0] == y]
        fund = None
        for n in range(len(rand) + 1):          # erst ohne, dann mit dem, was anstösst
            for mehr in itertools.combinations(rand, n):
                nimm = [*w, *mehr]
                u, v = min([x, *(t[0] for t in mehr)]), max([y, *(t[1] for t in mehr)])
                if nimm and _setze(orig, u, v, nimm) == _setze(orig, u, v, teile):
                    fund = mehr
                    break
            if fund is not None:
                break
        mehr = rand if fund is None else list(fund)
        frei = [t for t in frei if t not in mehr]
        nimm = [*w, *mehr]
        for st in g:
            u, v = min([st[0][0], *(t[0] for t in nimm)]), max([st[-1][1], *(t[1] for t in nimm)])
            ziel, da = _setze(orig, u, v, [t for t in teile if u <= t[0] and t[1] <= v]), _setze(orig, u, v, nimm)
            urteil = "behoben" if fund is not None else "anders" if nimm else "uebersehen"
            urteile.append(Stelle(st[0][0], st[-1][1], orig[u:v], ziel, da, urteil,
                                  urteil == "anders" and _gleich_breit(ziel) == _gleich_breit(da)))
    unnoetig = [Stelle(g[0][0], g[-1][1], orig[g[0][0]:g[-1][1]], orig[g[0][0]:g[-1][1]],
                       _setze(orig, g[0][0], g[-1][1], g), "unnoetig") for g in gruppen(orig, frei)]
    return urteile, unnoetig


# ------------------------------------------------------------------ Werkzeuge
def _regel_bei(funde, a, b, autos):
    """Die Regel des engsten Funds an dieser Stelle; Überschneidung vor Berührung."""
    nah = [((0 if x < b and a < y or (a == b and x < a < y) else 1), y - x, rid)
           for x, y, rid, auto in funde if auto in autos and x <= b and a <= y]
    return min(nah)[2] if nah else None


def _offen(t: Text, orte):
    return [tuple(bisect.bisect_left(orte, p) for p in finde(t.original, s)) + (s["offen"],)
            for s in t.stellen if "offen" in s]


def _regel_zugeordnet(t: Text, orte, a, b):
    for s in t.stellen:
        if "regel" in s:
            x, y = (bisect.bisect_left(orte, p) for p in finde(t.original, s))
            if x <= a and b <= y:
                return s["regel"]
    return None


def feinsatz(t: Text) -> list:
    """Ein Eintrag je Stelle: {regel, art, urteil, …}."""
    satz = Satz(None, t.sprache)
    orig, orte = gelesen(t.original, t.format)
    soll, _ = gelesen(t.richtig, t.format)
    funde = [(bisect.bisect_left(orte, f.anfang), bisect.bisect_left(orte, f.ende), f.rule, f.auto)
             for f in satz.pruefen(t.original, t.format)]
    fassung = {h: gelesen(satz.reparieren(t.original, t.format, heuristisch=h)[0], t.format)[0] for h in (False, True)}
    (sicher, zuviel), (beide, zuviel_h) = (vergleiche(orig, soll, fassung[h]) for h in (False, True))
    aus = []

    def dazu(s, art, urteil, autos):
        rid = _regel_zugeordnet(t, orte, s.a, s.b) or _regel_bei(funde, s.a, s.b, autos) or OHNE
        aus.append(dict(regel=rid, art=art, urteil=urteil, a=s.a, b=s.b, war=s.war, soll=s.soll, ist=s.ist,
                        nur_breite=s.nur_breite, zeile=orig.count("\n", 0, s.a) + 1))
    for s, h in zip(sicher, beide):
        if s.urteil != "uebersehen":
            dazu(s, "A", s.urteil, "A")
        elif h.urteil != "uebersehen":
            dazu(h, "H", h.urteil, "H")
        elif _regel_bei([f for f in funde if f[0] < max(s.b, s.a + 1) and s.a < max(f[1], f[0] + 1)], s.a, s.b, "HM"):
            dazu(s, "M", "gemeldet", "HM")
        else:
            dazu(s, "", "uebersehen", "")
    schon = {(s.a, s.b, s.ist) for s in zuviel}
    for s in zuviel:
        dazu(s, "A", "unnoetig", "A")
    for s in zuviel_h:
        if (s.a, s.b, s.ist) not in schon:
            dazu(s, "H", "unnoetig", "HA")
    return _ausnehmen(t, orte, aus)


def _ausnehmen(t, orte, aus):
    for x, y, grund in _offen(t, orte):
        for e in aus:
            if x <= e["a"] and e["b"] <= y:
                e.update(urteil="offen", grund=grund)
    return aus


def fremd(name: str, texte: list) -> dict:
    """{id: Einträge oder Grund, warum nicht} für Typopo oder SmartyPants."""
    ein = [{"id": t.id, "sprache": t.sprache, "format": t.format, "text": t.original,
            "rein": not geschuetzt(t.original, t.format)} for t in texte]
    r = subprocess.run(["node", str(HIER / "vergleich.mjs"), name], input=json.dumps(ein), text=True,
                       capture_output=True, cwd=WURZEL)
    if r.returncode:
        raise Fehler(r.stderr.strip() or f"vergleich.mjs {name}: Exit {r.returncode}")
    aus = {}
    for t, x in zip(texte, json.loads(r.stdout)["texte"]):
        if "text" not in x:
            aus[t.id] = x["grund"]
            continue
        orig, orte = gelesen(t.original, t.format)
        gut, zuviel = vergleiche(orig, gelesen(t.richtig, t.format)[0], gelesen(x["text"], t.format)[0])
        aus[t.id] = _ausnehmen(t, orte, [
            dict(regel=_regel_zugeordnet(t, orte, s.a, s.b) or OHNE, art="A", urteil=s.urteil, a=s.a, b=s.b, war=s.war,
                 soll=s.soll, ist=s.ist, nur_breite=s.nur_breite, zeile=orig.count("\n", 0, s.a) + 1)
            for s in gut + zuviel])
        aus[t.id + "/geschuetzt"] = geschuetzt_beruehrt(t, x["text"])
    return aus


# ------------------------------------------------------------------ Bericht
SPALTEN = ("A richtig", "A falsch", "H richtig", "H falsch", "gemeldet", "übersehen", "offen")


def spalte(e) -> str:
    if e["urteil"] in ("gemeldet", "offen"):
        return e["urteil"]
    if e["urteil"] == "uebersehen":
        return "übersehen"
    return f"{e['art']} {'richtig' if e['urteil'] == 'behoben' else 'falsch'}"


def zaehlen(paare, nach) -> dict:
    aus = collections.defaultdict(collections.Counter)
    for t, e in paare:
        aus[nach(t, e)][spalte(e)] += 1
    return dict(sorted(aus.items(), key=lambda x: (x[0] == OHNE, x[0])))


def tafel(titel, zeilen, spalten=SPALTEN) -> None:
    breit = max([len(titel), *map(len, zeilen)])
    print(f"{titel:<{breit}}  " + "  ".join(spalten))
    for name, z in zeilen.items():
        print(f"{name:<{breit}}  " + "  ".join(f"{z[s] or '·':>{len(s)}}" for s in spalten))
    print()


def bericht(texte, werkzeuge) -> None:
    for art, kopf in (("pruefling", "Prüflinge: selbst gebaut, um das Gerüst zu prüfen. Kein Mass für die Wirksamkeit."),
                      ("korpus", "Korpus: von Hand gesetzt, ohne Prüfer und ohne Sprachmodell.")):
        hier = [t for t in texte if t.art == art]
        if not hier:
            continue
        print(f"{kopf}\n{len(hier)} Texte, {sum(len(t.original) for t in hier)} Zeichen, Regeldatei wie /feinsatz {__version__}\n")
        paare = [(t, e) for t in hier for e in feinsatz(t)]
        tafel("/feinsatz je Regel", zaehlen(paare, lambda t, e: e["regel"]))
        tafel("je Sprache und Format", zaehlen(paare, lambda t, e: f"{t.sprache} {t.format}"))
        beruehrt = [(t.id, *b) for t in hier for h in (False, True)
                    for b in geschuetzt_beruehrt(t, Satz(None, t.sprache).reparieren(t.original, t.format, heuristisch=h)[0])]
        print("Geschütztes: " + ("bleibt Zeichen für Zeichen" if not beruehrt else f"BERÜHRT {beruehrt}") + "\n")
        for w in werkzeuge:
            r = fremd(w, hier)
            dran = [t for t in hier if isinstance(r[t.id], list)]
            tafel(f"{w}, {len(dran)} Texte", {t.id: collections.Counter(
                {"richtig": "richtig", "falsch": "falsch", "übersehen": "übersehen", "offen": "offen"}[spalte(e).split()[-1]]
                for e in r[t.id]) for t in dran}, ("richtig", "falsch", "übersehen", "offen"))
            breite = sum(e["nur_breite"] for t in dran for e in r[t.id])
            if breite:
                print(f"  davon falsch nur, weil geschützt statt schmal geschützt: {breite}")
            for t in hier:
                if t not in dran:
                    print(f"  nicht verglichen: {t.id}, {r[t.id]}")
                elif r[t.id + "/geschuetzt"]:
                    print(f"  ändert Geschütztes in {t.id}: {len(r[t.id + '/geschuetzt'])} Stellen")
            print()


def stellen(t: Text) -> None:
    for e in sorted(feinsatz(t), key=lambda e: e["a"]):
        wie = f"soll [{vis(e['soll'])}]" + (f", ist [{vis(e['ist'])}]" if e["ist"] not in (e["soll"], e["war"]) else "")
        print(f"Zeile {e['zeile']:>3}  {e['regel']:<10}  {spalte(e):<10}  [{vis(e['war'])}] {wie}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("texte", nargs="*", help="Ordner oder ID eines Prüflings; sonst alle")
    ap.add_argument("--werkzeug", default="", help="typopo, smartypants oder alle; dazu Node und die Pakete")
    ap.add_argument("--stellen", action="store_true", help="jede Stelle einzeln")
    ap.add_argument("--pruefen", action="store_true", help="nur Ablage und Angaben prüfen")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    texte = alle_texte(a.texte)
    werkzeuge = ["typopo", "smartypants"] if a.werkzeug == "alle" else [w for w in a.werkzeug.split(",") if w]
    if a.pruefen:
        print(f"{len(texte)} Texte in Ordnung")
    elif a.stellen:
        for t in texte:
            print(f"{t.id} ({t.sprache}, {t.format})")
            stellen(t)
    elif a.json:
        print(json.dumps({"feinsatz": __version__, "texte": [
            {"id": t.id, "art": t.art, "sprache": t.sprache, "format": t.format, "zeichen": len(t.original), "stellen": feinsatz(t)}
            for t in texte], **{w: fremd(w, texte) for w in werkzeuge}}, ensure_ascii=False, indent=1))
    else:
        bericht(texte, werkzeuge)
    return 0


if __name__ == "__main__":
    sys.exit(main())
