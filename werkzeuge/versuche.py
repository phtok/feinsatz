"""Experimente auf der Seite: was sie zeigen, kommt aus der Regeldatei.

Jeder Versuch nennt Beispiele der Regeldatei; hier entstehen alle Fassungen,
zwischen denen die Seite umschaltet, und zu jeder das Urteil des Kerns. Die
Seite (versuche.js) rechnet nichts nach, sie misst nur, was der Browser setzt.
Masse (Zeilenmass, Durchschuss, Rand, Trennleiter) stehen in satzbild.mjs,
die Spanne der Laufweite in LW01.
"""
import html
import re

from feinsatz.kern import Checker, sprache
from feinsatz.satz import Satz

NB, NN, ZWNJ = "\u00a0", "\u202f", "\u200c"
# (Regel, falsche Fassung des Beispiels)
LEER = [("ZE02", "Der Koffer wiegt 23 kg, der Rucksack 9 kg."),
        ("ZA07", "Die Lesung vom 7. Mai ist auf den 12. Juni verlegt."),
        ("AB02", "Mitbringen, was man braucht, z. B. ein Lineal."),
        ("ZA02", "1 250 000 Franken"),
        ("LZ11", f"Sie fährt mit{NB}dem Rad in{NB}die Stadt.")]
STRICH = [("ST01", "Das Stück - ein Fragment - dauert lange."),
          ("ST03", "Kapitel 3-5 lesen"),
          ("ST07", "Vor - und Nachteile")]
ANFUEHRUNG = ("AZ03", "Sie rief: \"Er sagte 'ja' und ging.\"")
SPERREN = ("LW04", "Der S E T Z E R kommt.")
FUGE = [("LI01", "Die Auflage"), ("LI01", "Der Dorfladen"), ("LI01", "Die Auflösung")]
STAMM = [("LI02", "Offizier"), ("LI02", "Grafik")]

ZWISCHENRAUM = {"sp": " ", "nb": NB, "nn": NN}
STRICHE = {"binde": "-", "halb": "\u2013", "ganz": "\u2014"}
ABSTAND = {"ohne": ("", ""), "beide": (" ", " "), "fest": (NB, " "), "nach": ("", " ")}

# Welche Regel führt zu welchem Versuch, und mit welchem Beispiel er beginnt
ZIEL = {
    **{r: ("leerzeichen", r) for r, _ in LEER},
    "ZE01": ("leerzeichen", "ZE02"), "ZA01": ("leerzeichen", "ZA02"), "AB06": ("leerzeichen", "AB02"),
    **{r: ("striche", r) for r, _ in STRICH},
    "ST02": ("striche", "ST01"), "ST11": ("striche", "ST01"),
    **{r: ("anfuehrung", None) for r in ("AZ01", "AZ02", "AZ03", "AZ04", "FR03")},
    **{r: ("laufweite", None) for r in ("LW01", "LW02", "LW03")},
    "LI01": ("ligatur", "0"), "LI02": ("ligatur", str(len(FUGE))), "LI03": ("ligatur", "0"),
    **{r: ("viereck", None) for r in ("MA01", "MA04", "MA05", "MA06")},
    **{r: ("zeilenfall", w) for r, w in (("MA03", "0"), ("MA09", "0"), ("MA16", "0"), ("MA11", "1"), ("MA07", "2"))},
}


def satzbild_masse(quelle):
    """Die Masse der Familie MA, wie sie das Satzbild anlegt (browser/satzbild.mjs)."""
    unten, oben = re.search(r"const DURCHSCHUSS = \[([\d.]+), ([\d.]+)\]", quelle).groups()
    return {"max": int(re.search(r"satzbild\?\.max \?\? (\d+)", quelle).group(1)),
            "rand": int(re.search(r"satzbild\?\.rand \?\? (\d+)", quelle).group(1)),
            "durchschuss": [round(100 * float(unten)), round(100 * float(oben))],
            "leiter": int(re.search(r"const TRENNLEITER = (\d+)", quelle).group(1))}


def spanne(text, muster):
    m = re.search(muster, text)
    if not m:
        raise SystemExit(f"Versuch: {muster} nicht in {text!r}")
    return [int(x) for x in m.groups()]


class Versuche:
    def __init__(self, d, satzbild, sichtbar, text):
        self.regeln = {r["id"]: r for r in d["regeln"]}
        self.sprachen = d["sprachen"]
        self.masse = satzbild_masse(satzbild)
        self.masse["angenehm"] = spanne(self.regeln["MA01"]["regel"], r"sind (\d+) bis (\d+)")
        self.masse["ideal"] = spanne(self.regeln["MA01"]["regel"], r"ideal rund (\d+)")[0]
        self.sichtbar, self.text = sichtbar, text

    def beispiel(self, rid, falsch):
        """Das Beispiel aus der Regeldatei; ohne Eintrag dort kein Versuch."""
        for b in self.regeln[rid]["beispiele"]:
            if falsch in (b.get("falsch"), b.get("richtig") if "falsch" not in b else None):
                return b
        raise SystemExit(f"Versuch: {rid} hat kein Beispiel {falsch!r}")

    def urteil(self, rid, fassung, b):
        """Was der Kern zu dieser Fassung sagt, als fertiges HTML."""
        funde = {}
        for f in Satz(None, b["sprache"]).pruefen(fassung, "txt", b["sprache"]):
            funde.setdefault((f.rule, f.message), f.severity)
        if funde:
            stufe = {"F": "Fehler", "W": "Warnung", "H": "Hinweis"}
            return {"lage": "fund", "text": "".join(
                f'<span class="fund"><a class="id" href="#{r}">{r}</a> {stufe[s]}: {html.escape(m)}</span>'
                for (r, m), s in funde.items())}
        id_ = f'<a class="id" href="#{rid}">{rid}</a>'
        if fassung == b["richtig"]:
            return {"lage": "gut", "text": f"{id_} So setzt es die Regel."}
        return {"lage": "offen", "text": f"{id_} Der Kern meldet nichts, die Regel setzt es anders."}

    def gesetzt(self, stuecke):
        """[(Text, ist Wechselstelle)] als HTML; jede Fügung um eine Stelle in einer Spanne."""
        aus, wort, fuegung = [], "", False

        def zu():
            nonlocal wort, fuegung
            if wort:
                aus.append(f'<span class="fuegung">{wort}</span>' if fuegung else wort)
            wort, fuegung = "", False
        for t, stelle in stuecke:
            if stelle:
                fuegung = True
                wort += f'<span class="stelle-hier">{self.sichtbar(t)}</span>' if t else ""
                continue
            for k, teil in enumerate(re.split(r"(\s)", t)):
                if k % 2:
                    zu()
                    aus.append(self.sichtbar(teil, False))
                else:
                    wort += html.escape(teil)
        zu()
        return "".join(aus)

    def stuecke(self, b, muster=None):
        """Das Beispiel, zerlegt an den Stellen, die sich zwischen falsch und richtig ändern."""
        f = b["falsch"]
        if muster:
            orte = [m.span() for m in re.finditer(muster, f)]
        else:
            # gleich lang, Zeichen für Zeichen: Getauscht werden nur Leerzeichen
            orte = [(i, i + 1) for i, (x, y) in enumerate(zip(f, b["richtig"])) if x != y]
        aus, i = [], 0
        for a, e in orte:
            aus += [(f[i:a], False), (f[a:e], True)]
            i = e
        return aus + [(f[i:], False)]

    def fassungen(self, rid, falsch, varianten, muster=None):
        b = self.beispiel(rid, falsch)
        teile = self.stuecke(b, muster)
        je = {}
        for name, z in varianten.items():
            st = [(z if stelle else t, stelle) for t, stelle in teile]
            fassung = "".join(t for t, _ in st)
            je[name] = {"html": self.gesetzt(st), **self.urteil(rid, fassung, b)}
        if not any(x["lage"] == "gut" for x in je.values()):
            raise SystemExit(f"Versuch: {rid} erreicht die richtige Fassung nicht")
        return {"regel": rid, "titel": self.text(self.regeln[rid]["titel"]), "je": je}

    def anfuehrung(self, namen, benannt):
        b = self.beispiel(*ANFUEHRUNG)
        aus = {}
        for sp in self.sprachen:
            zeile = Checker(sp, "txt", "nnbsp", "auto", ["A", "H"]).run(b["falsch"])
            q = sprache(sp)["anfuehrung"]
            aus[sp] = {"name": namen.get(sp, sp), "html": self.sichtbar(zeile, False),
                       "zeichen": [benannt(x) for x in q]}
            if sp == b["sprache"] and zeile != b["richtig"]:
                raise SystemExit(f"Versuch: {zeile!r} statt {b['richtig']!r}")
        return aus

    def ligatur(self):
        aus = []
        for rid, w in FUGE + STAMM:
            b = self.beispiel(rid, w)
            je = {"an": {"html": html.escape(w), **self.urteil(rid, w, b)}}
            if "falsch" in b:
                je["fuge"] = {"html": self.sichtbar(b["richtig"], False), **self.urteil(rid, b["richtig"], b)}
            aus.append({"regel": rid, "wort": w, "je": je})
        return aus

    def daten(self, namen, benannt):
        # ‹Der SETZER kommt.› → ‹Der Setzer kommt.›: Versalien setzt hier der Stil
        gemein = re.sub(r"[A-ZÄÖÜ]{2,}", lambda m: m.group().capitalize(), self.beispiel(*SPERREN)["richtig"])
        return {
            "leer": [self.fassungen(r, f, ZWISCHENRAUM) for r, f in LEER],
            "strich": [self.fassungen(r, f, {f"{s}-{a}": v + z + n for s, z in STRICHE.items()
                                             for a, (v, n) in ABSTAND.items()}, r"\s*-\s*") for r, f in STRICH],
            "anfuehrung": self.anfuehrung(namen, benannt),
            "ligatur": self.ligatur(),
            "sperren": {"zeile": gemein, "von_bis": spanne(self.regeln["LW01"]["regel"], r"(\d+)–(\d+)\s%")},
            "masse": self.masse,
        }

    def verweis(self, rid):
        """‹Ausprobieren› an der Regel."""
        if rid not in ZIEL:
            return ""
        ziel, wahl = ZIEL[rid]
        anker = ziel if ziel == "zeilenfall" else f"versuch-{ziel}"
        w = f' data-wahl="{wahl}"' if wahl is not None else ""
        return f'<p class="ausprobieren"><a href="#{anker}"{w} aria-label="{rid} ausprobieren">Ausprobieren</a></p>'


def schalter(name, legende, wahl, an):
    felder = "".join(f'<label><input type="radio" name="{name}" value="{w}"{" checked" if w == an else ""}>{t}</label>'
                     for w, t in wahl)
    return f'<fieldset class="schalter"><legend>{legende}</legend>{felder}</fieldset>'


def auswahl(kennung, name, eintraege):
    o = "".join(f'<option value="{w}">{html.escape(t)}</option>' for w, t in eintraege)
    return f'<div class="wahlfeld"><label for="{kennung}">{name}</label><select id="{kennung}">{o}</select></div>'


def regler(kennung, name, von, bis, schritt, wert):
    return (f'<div class="regler"><label for="{kennung}">{name}</label><output for="{kennung}"></output>'
            f'<input id="{kennung}" type="range" min="{von}" max="{bis}" step="{schritt}" value="{wert}"></div>')


def versuch(kennung, titel, inhalt):
    """Ohne JavaScript bleibt der Versuch verborgen: Die Beispiele stehen bei den Regeln."""
    return (f'<section class="versuch" id="versuch-{kennung}" aria-labelledby="versuch-{kennung}-titel" hidden>'
            f'<h4 id="versuch-{kennung}-titel">{titel}</h4>{inhalt}</section>')


def abschnitte(v, daten, absatz):
    """Familie → Versuch als HTML."""
    titel = {r: v.regeln[r]["titel"] for r in v.regeln}
    satz = '<p class="satz" data-umbruch="frei" data-feinsatz="aus"></p>'
    stand = '<p class="stand" role="status" data-umbruch="frei" data-feinsatz="aus"></p>'
    return {
        "LZ": versuch("leerzeichen", "Leerzeichen tauschen",
                      auswahl("leer-beispiel", "Beispiel", [(r, f"{r} {titel[r]}") for r, _ in LEER])
                      + schalter("leer", "Zwischenraum", [("sp", "gewöhnlich"), ("nb", "geschützt"), ("nn", "schmal geschützt")], "sp")
                      + regler("leer-breite", "Spalte", 6, 21, .25, 11) + satz + stand),
        "ST": versuch("striche", "Striche tauschen",
                      auswahl("strich-beispiel", "Beispiel", [(r, f"{r} {titel[r]}") for r, _ in STRICH])
                      + schalter("strich", "Strich", [("binde", "Bindestrich"), ("halb", "Halbgeviert"), ("ganz", "Geviert")], "binde")
                      + schalter("abstand", "Abstand", [("ohne", "keiner"), ("beide", "davor und danach"),
                                                        ("fest", "davor geschützt, danach gewöhnlich"), ("nach", "nur danach")], "beide")
                      + satz + '<p class="nebeneinander" aria-hidden="true" data-feinsatz="aus" data-umbruch="frei">'
                      '<span>H-H</span> <span>H–H</span> <span>H—H</span></p>' + stand),
        "AZ": versuch("anfuehrung", "Dieselbe Zeile je Sprache",
                      schalter("anfuehrung", "Sprache", [(s, x["name"]) for s, x in daten["anfuehrung"].items()], "de")
                      + satz + '<dl class="zeichenliste" data-feinsatz="aus"><div><dt>aussen</dt><dd id="az-aussen"></dd></div>'
                      '<div><dt>innen</dt><dd id="az-innen"></dd></div></dl>'),
        "LW": versuch("laufweite", "Laufweite ziehen",
                      regler("laufweite", "Laufweite", -4, 24, 1, 0)
                      + '<div class="sperrprobe" data-feinsatz="aus" data-umbruch="frei"><p class="versal"></p><p class="gemein"></p></div>'
                      '<label class="haken"><input type="checkbox" id="nachlauf"> Nachlauf am Zeilenende entfernen</label>' + stand),
        "LI": versuch("ligatur", "Ligatur an der Wortfuge",
                      auswahl("ligatur-wort", "Wort", [(k, f"{x['wort']} ({x['regel']})") for k, x in enumerate(daten["ligatur"])])
                      + schalter("ligatur", "Ligatur", [("an", "an"), ("aus", "aus"), ("fuge", "Bindehemmer an der Fuge"),
                                                        ("sperr", "gesperrt")], "an") + satz + stand),
        "MA": versuch("viereck", "Das magische Viereck",
                      '<label class="haken"><input type="checkbox" id="viereck-gekoppelt" checked> Gekoppelt: Wer eine Ecke zieht, zieht die anderen mit</label>'
                      + regler("viereck-spalte", "Spalte", 260, 480, 4, 480) + regler("viereck-grad", "Schriftgrad", 8, 24, .5, 15)
                      + regler("viereck-durchschuss", "Durchschuss", 100, 200, 1, 145) + regler("viereck-rand", "Rand", 0, 48, 1, 24)
                      + f'<div class="bogen" data-rand="frei"><p class="satz" data-umbruch="frei">{html.escape(absatz)}</p></div>'
                      '<ul class="befund" role="status" data-umbruch="frei"></ul>'),
    }
