"""Setzerlehre: die Aufgaben des Lernspiels, aus der Regeldatei gerechnet.

Jede Aufgabe ist ein Beispiel der Regeldatei, jede Bewertung kommt vom Kern:

  waehlen  falsche und richtige Fassung nebeneinander; der Kern meldet zur
           falschen etwas, zur richtigen nichts, was er korrigieren würde
  finden   die falsche Fassung; gesucht sind die Stellen, die der Kern meldet
  setzen   die falsche Fassung zum Bearbeiten; den Text prüft derselbe Kern
           im Browser (pruefer.js)
  umbruch  ein Regeltext als Absatz; umbruch.js bewertet den Umbruch

Was der Kern nicht meldet, wird keine Aufgabe. Die Sätze von Vor- und
Nachtest kommen im Spiel nicht vor, sonst prüfte der Nachtest das Gedächtnis.
"""
import re
import zlib

from feinsatz.vorschau import eingriffe

# Zwei gleich gebaute Bögen: je Regel derselbe Fehler in zwei Sätzen. Welcher
# Bogen zuerst kommt, entscheidet das Los. (Regel, falsche Fassung)
TEST = {
    "A": [("LZ04", "Das Heft [ vergriffen ] fehlt."), ("AB06", "Brot, Käse u. v. m. gibt es hier."),
          ("ZE02", "Bis Bern sind es 118 km."), ("ZA07", "Die Lesung vom 7. Mai ist auf den 12. Juni verlegt."),
          ("ST07", "Ein - und Ausgang"), ("AZ02", "Das ist “falsch”."),
          ("AU04", "Sie schreibt [ … ] weiter."), ("SZ01", "Sie kommen und / oder gehen.")],
    "B": [("LZ04", "Mehr dazu ( siehe unten)."), ("AB06", "Die Strasse ist z. T. gesperrt."),
          ("ZE02", "Der Koffer wiegt 23 kg, der Rucksack 9 kg."), ("ZA07", "seit dem 1. August"),
          ("ST07", "Hin - oder Rückfahrt"), ("AZ02", "Sie las “Faust”."),
          ("AU04", "„Er kam [ … ] spät.“"), ("SZ01", "Bitte Ort / Datum angeben.")],
}
# Dazu Sätze, an denen nichts fehlt: gezeigt wird die richtige Fassung
KONTROLLE = {
    "A": [("LZ03", "Erst lesen;dann setzen."), ("LZ08", "So endet der Satz. ¹"),
          ("ZE01", "Die Strecke ist 118km lang."), ("AZ03", "Das Wort 'Satz' fehlt.")],
    "B": [("LZ03", "Das Heft ist fertig.Morgen geht es weiter."), ("LZ08", "Das Wort ² steht im Duden."),
          ("ZE01", "Der Saal misst 240m²."), ("AZ03", "Er sagte 'ja' laut")],
}
# Zeilenfall: Regeltexte als Absätze, je Stufe
UMBRUCH = [["MA06", "MA09", "MA07"], ["MA15", "LZ11", "ZA01"], ["MA13", "ZA03", "LI01"]]
STUFEN = ["waehlen", "finden", "setzen"]
MIN_JE_STUFE = 3


def kennung(art, rid, falsch):
    """Bleibt gleich, solange das Beispiel in der Regeldatei gleich bleibt."""
    return f"{art[0]}-{rid}-{zlib.crc32(falsch.encode('utf-8')):08x}"


def stuecke(text):
    """Wörter samt Abstand dahinter: [(Anfang, Wortende, Ende)]. Geteilt wird
    nur an gewöhnlichen Leerzeichen, Tabulator und Zeilenende."""
    return [(m.start(1), m.end(1), m.end(2)) for m in re.finditer(r"([^ \t\n]+)([ \t\n]*)", text)]


def treffer(text, stellen):
    """Welche Stücke als Fund zählen. Liegt er im Abstand, zählen beide Nachbarn."""
    st, aus = stuecke(text), set()
    for x, y in stellen:
        for i, (a, e, g) in enumerate(st):
            if (x < e and y > a) or (x == y and a <= x <= e):
                aus.add(i)
            if x < g and y > e:
                aus |= {i, i + 1} & set(range(len(st)))
    return sorted(aus)


class Lehre:
    def __init__(self, d, werkzeug):
        """werkzeug: text, sichtbar, differenz und die Zeichentabellen aus seite.py"""
        self.d, self.w = d, werkzeug
        self.regeln = {r["id"]: r for r in d["regeln"]}
        self.reserviert = {falsch for t in (TEST, KONTROLLE) for bogen in t.values() for _, falsch in bogen}

    def funde(self, text, sp, fmt="txt"):
        return eingriffe(text, sp, fmt)["eingriffe"]

    def beispiel(self, rid, falsch):
        for b in self.regeln[rid]["beispiele"]:
            if b.get("falsch") == falsch and "richtig" in b:
                return b
        raise SystemExit(f"Setzerlehre: {rid} hat kein Satzpaar {falsch!r}")

    def paare(self, r):
        for b in r["beispiele"]:
            if "falsch" in b and "richtig" in b:
                sp = "de" if b["sprache"] == "*" else b["sprache"]
                funde = self.funde(b["falsch"], sp)
                if funde:
                    if any(e["art"] == "A" for e in self.funde(b["richtig"], sp)):
                        raise SystemExit(f"Setzerlehre: {r['id']} {b['richtig']!r} ist für den Kern nicht richtig")
                    yield b, sp, sorted({(t[0], t[1]) for e in funde for t in e["teile"]})

    def aufgabe(self, r, b, sp, stellen):
        f, ri = b["falsch"], b["richtig"]
        links, rechts, wechsel = self.w.differenz(f, ri)
        x = {"r": r["id"], "sp": sp, "f": f, "ri": ri, "kf": links, "kr": rechts, "w": wechsel}
        ja = treffer(f, stellen)
        if len(stuecke(f)) - len(ja) >= 2:
            x["t"] = ja
        # Setzen: im Browser prüft der Kern als Markdown, wie ‹Prüfen›. Was er
        # zur richtigen Fassung meldet, darf stehen bleiben.
        rest = {e["regeln"][0] for e in self.funde(ri, sp, "md")}
        if {e["regeln"][0] for e in self.funde(f, sp, "md")} - rest:
            x["rest"] = sorted(rest)
        return x

    def familie(self, fam, aufgaben):
        stufen = [[], [], []]
        if fam["id"] == "MA":
            return stufen
        for r in sorted(self.d["regeln"], key=lambda r: r["id"]):
            if r["familie"] != fam["id"]:
                continue
            for b, sp, stellen in self.paare(r):
                if b["falsch"] in self.reserviert:
                    continue
                x = self.aufgabe(r, b, sp, stellen)
                x["k"] = [kennung(a, r["id"], b["falsch"]) if da else None
                          for a, da in zip(STUFEN, (True, "t" in x, "rest" in x))]
                for s, k in enumerate(x["k"]):
                    if k:
                        stufen[s].append(len(aufgaben))
                aufgaben.append(x)
        return stufen

    def zeichen(self, paare):
        """Was die Tastatur nicht hat: aus den richtigen Fassungen der Familie."""
        da = {c for x in paare for c in set(x["ri"]) - set(x["f"]) if ord(c) > 126 and not c.isalpha()}
        fest = ["\u00a0", "\u202f", "\u2013"]
        return fest + sorted(da - set(fest))

    def bogen(self, name):
        aus = []
        for rid, falsch in TEST[name]:
            b, sp, stellen = next(x for x in self.paare(self.regeln[rid]) if x[0] is self.beispiel(rid, falsch))
            ja = treffer(falsch, stellen)
            if len(stuecke(falsch)) - len(ja) < 1:
                raise SystemExit(f"Setzerlehre: im Test ist {falsch!r} überall falsch")
            aus.append({"r": rid, "sp": sp, "f": falsch, "t": ja})
        for rid, falsch in KONTROLLE[name]:
            b = self.beispiel(rid, falsch)
            sp = "de" if b["sprache"] == "*" else b["sprache"]
            if self.funde(b["richtig"], sp):
                raise SystemExit(f"Setzerlehre: im Test meldet der Kern etwas zu {b['richtig']!r}")
            aus.append({"r": rid, "sp": sp, "f": b["richtig"], "t": []})
        return aus

    def daten(self, version):
        if [r for r, _ in TEST["A"]] != [r for r, _ in TEST["B"]] or [r for r, _ in KONTROLLE["A"]] != [r for r, _ in KONTROLLE["B"]]:
            raise SystemExit("Setzerlehre: die beiden Bögen prüfen nicht dieselben Regeln")
        aufgaben, familien, genannt = [], [], set()
        for fam in self.d["familien"]:
            von = len(aufgaben)
            stufen = self.familie(fam, aufgaben)
            eintrag = {"id": fam["id"], "titel": fam["titel"], "zeichen": self.zeichen(aufgaben[von:])}
            if fam["id"] == "MA":
                eintrag["umbruch"] = True
                for s, ids in enumerate(UMBRUCH):
                    for rid in ids:
                        t = self.regeln[rid]["regel"]
                        if "`" in t:
                            raise SystemExit(f"Setzerlehre: {rid} hat Code im Text, das ist kein Absatz")
                        stufen[s].append(len(aufgaben))
                        aufgaben.append({"r": rid, "sp": "de", "text": t,
                                         "k": [kennung("umbruch", rid, t) if i == s else None for i in range(3)]})
            if not stufen[0]:
                raise SystemExit(f"Setzerlehre: {fam['id']} hat keine Aufgabe")
            genannt |= {aufgaben[i]["r"] for s in stufen for i in s}
            eintrag["stufen"] = stufen
            familien.append(eintrag)
        genannt |= {"MA03", "MA09", "MA11", "MA16"}
        return {
            "version": version, "stand": self.d["version"], "min": MIN_JE_STUFE,
            "familien": familien, "aufgaben": aufgaben,
            "regeln": {r: {"titel": self.w.text(self.regeln[r]["titel"]), "regel": self.w.text(self.regeln[r]["regel"])}
                       for r in sorted(genannt)},
            "test": {n: self.bogen(n) for n in TEST},
            "marken": {**{c: k for c, (k, _) in self.w.ZEICHEN.items()}, "\u00ad": "sy", "\ufeff": "z0"}, "namen": self.w.NAMEN,
        }


def liste(daten):
    """Die Übersicht als HTML: je Familie die Stufen, die sie hat."""
    aus = []
    for f in daten["familien"]:
        knoepfe = "".join(f'<button type="button" class="stufe" data-familie="{f["id"]}" data-stufe="{s}">'
                          f'<span class="stufe-name">{n}</span><span class="stufe-stand"></span></button>'
                          for s, n in enumerate(("Lehrling", "Geselle", "Meister")) if f["stufen"][s])
        aus.append(f'<li class="fach" id="{f["id"]}"><h3>{f["titel"]}</h3><div class="stufen">{knoepfe}</div></li>')
    return "".join(aus)
