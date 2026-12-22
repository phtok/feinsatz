#!/usr/bin/env python3
"""Schadensprobe:  python3 tests/test_schaden.py

Ein Eingriff darf nie einen Fehler erzeugen. Für jeden Fall gilt:
(1) die Reparatur ergibt genau die erwartete Fassung,
(2) ein zweiter fix ändert nichts,
(3) check nach fix findet nichts im Tor,
(4) Anführungen sind paarig und in Richtung (öffnend vor schliessend),
(5) geschützte Bereiche (data-feinsatz="aus", Code, ‹feinsatz: aus›) bleiben
    Byte für Byte.
"""
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from feinsatz import kern  # noqa: E402
from feinsatz.satz import Profil, Satz  # noqa: E402

NB, NN = "\u00a0", "\u202f"
FEHLER = []

# (Name, Sprache, Format, Eingabe, erwartet; None = unverändert)
FAELLE = [
    # B01: Anführung am Absatzanfang, in allen Sprachen
    ("Absatzanfang de-CH", "de-CH", "html", '<p>"Ein Zitat".</p>', "<p>«Ein Zitat».</p>"),
    ("Absatzanfang de", "de", "html", '<p>"Ein Zitat".</p>', "<p>„Ein Zitat“.</p>"),
    ("Absatzanfang en", "en", "html", '<p>"Ein Zitat".</p>', "<p>“Ein Zitat”.</p>"),
    ("Absatzanfang fr", "fr", "html", '<p>"Ein Zitat".</p>', "<p>«&#8239;Ein Zitat&#8239;».</p>"),
    ("Kontrolle nach Wort", "de-CH", "html", '<p>Er sagt "Ein Zitat".</p>', "<p>Er sagt «Ein Zitat».</p>"),
    ("Listenpunkt, zwei Paare", "de-CH", "html", '<li>"A" und "B"</li>', "<li>«A» und «B»</li>"),
    ("Zelle", "de", "html", '<td>"Ja"</td><td>"Nein"</td>', "<td>„Ja“</td><td>„Nein“</td>"),
    ("Titel mit Attribut", "de", "html", '<h2 class="t">"Faust" heute</h2>', '<h2 class="t">„Faust“ heute</h2>'),
    ("nach Zeilenumbruch", "de", "html", '<p>Eins<br>"Zwei"</p>', "<p>Eins<br>„Zwei“</p>"),
    ("Inline-Tag am Absatzanfang", "de-CH", "html", '<p><em>"Zitat"</em> sagt er.</p>',
     "<p><em>«Zitat»</em> sagt er.</p>"),
    ("Inline-Tag vor Schlusszeichen", "de", "html", '<p>Er sagt "<em>Zitat</em>".</p>',
     "<p>Er sagt „<em>Zitat</em>“.</p>"),
    ("Link vor Schlusszeichen", "de-CH", "html", '<p>Siehe "<a href="/x">Faust</a>".</p>',
     '<p>Siehe «<a href="/x">Faust</a>».</p>'),
    ("Markdown Zeilenanfang", "de", "md", '"Faust" beginnt.\n', "„Faust“ beginnt.\n"),
    ("Markdown Betonung", "de", "md", '**"Faust"** beginnt.\n', "**„Faust“** beginnt.\n"),
    ("Markdown Inline-HTML", "de-CH", "md", 'Er sagt <em>"Ja"</em>.\n', "Er sagt <em>«Ja»</em>.\n"),
    # Entitäten
    ("Entität &quot;", "de-CH", "html", "<p>&quot;Ein Zitat&quot;.</p>", "<p>«Ein Zitat».</p>"),
    ("Entität &#34; im Satz", "de", "html", "<p>Er sagt &#34;Ja&#34;.</p>", "<p>Er sagt „Ja“.</p>"),
    ("Entität im Attribut bleibt", "de", "html", '<p title="&quot;x&quot;">Text</p>', None),
    # Zoll
    ("Zoll", "de", "html", '<p>Das Rohr misst 5" im Durchmesser.</p>', None),
    ("Zoll im Zitat", "de", "md", 'Er sagt "ein 5" Rohr".\n', None),
    # Unklar heisst vorlegen: keine Änderung, ein Hinweis mit Vorschlag
    ("einfache am Absatzanfang", "de-CH", "html", "<p>'Ein Zitat'.</p>", None),
    ("Wort an Wort", "de", "md", 'Wort"Wort\n', None),
    ("einzeln zwischen Leerzeichen", "de", "md", 'Ein " allein\n', None),
    ("zweite Ebene doppelt", "de", "md", '"A "B" C"\n', None),
    ("Inline-Tag nach Wort", "de", "html", '<p>Er sagt<em>"Hallo"</em>.</p>', None),
    # Ausgenommene Bereiche
    ("data-feinsatz", "de", "html",
     '<p data-feinsatz="aus">"Nicht" - anfassen</p>\n<p>"Ja" - gern</p>',
     '<p data-feinsatz="aus">"Nicht" - anfassen</p>\n<p>„Ja“&nbsp;– gern</p>'),
    ("Code", "de", "html", '<p><code>"x" - y</code> und "z"</p>', "<p><code>\"x\" - y</code> und „z“</p>"),
    ("Vermerk", "de", "md", '"Nein" - hier <!-- feinsatz: aus -->\n"Ja" - dort\n',
     '"Nein" - hier <!-- feinsatz: aus -->\n„Ja“' + NB + "– dort\n"),
    # B02: Sprachwechsel
    ("fr im de-CH", "de-CH", "html",
     '<html lang="de-CH"><p>Er sagt: <span lang="fr">Bonjour\u202f! Il fait beau.</span></p></html>', None),
    ("fr im de-CH, beide repariert", "de-CH", "html",
     '<html lang="de-CH"><p>Er sagt "Ja" : <span lang="fr">"Bonjour" ! Oui.</span></p></html>',
     '<html lang="de-CH"><p>Er sagt «Ja»: <span lang="fr">«&#8239;Bonjour&#8239;»&#8239;! Oui.</span></p></html>'),
    ("xml:lang", "de", "html", '<p>Was ? <span xml:lang="fr">Quoi ?</span></p>',
     "<p>Was? <span xml:lang=\"fr\">Quoi&#8239;?</span></p>"),
    ("verschachtelt", "de", "html",
     '<div lang="fr"><p>Quoi ? <span lang="de">Was ?</span> Bon !</p></div>',
     '<div lang="fr"><p>Quoi&#8239;? <span lang="de">Was?</span> Bon&#8239;!</p></div>'),
    ("Markdown mit span", "de", "md", 'Was ? <span lang="fr">Quoi ?</span>\n',
     "Was? <span lang=\"fr\">Quoi" + NN + "?</span>\n"),
    ("span in Markdown-Code", "de", "md", 'Mit `<span lang="fr">` gilt: ja; "gut".\n',
     'Mit `<span lang="fr">` gilt: ja; „gut“.\n'),
    ("unbekannt im Bereich", "de", "html", '<p>"Ja" <span lang="it">"Ciao"</span></p>',
     '<p>„Ja“ <span lang="it">"Ciao"</span></p>'),
    # B03: unbekannte Sprache, unbekannte Region
    ("it", "it", "md", '"Ciao" - amici.\n', None),
    ("it aus html", "de", "html", '<html lang="it"><p>"Ciao"</p></html>', None),
    ("de-LI wie de", "de-LI", "md", '"Hallo"\n', "„Hallo“\n"),
    ("fr-BE wie fr", "fr-BE", "md", "Quoi?\n", "Quoi" + NN + "?\n"),
    # Programmzeilen (stimmten schon, müssen bleiben)
    ("Programm de-CH", "de-CH", "md", 'Am 7. Mai um 19:30 Uhr beginnt "Faust" - Eintritt 25 CHF.',
     "Am 7." + NB + "Mai um 19.30" + NN + "Uhr beginnt «Faust»" + NB + "– Eintritt 25" + NN + "CHF."),
    ("Programm de", "de", "md", 'Am 7. Mai um 19:30 Uhr beginnt "Faust" - Eintritt 25 CHF.',
     "Am 7." + NB + "Mai um 19:30" + NN + "Uhr beginnt „Faust“" + NB + "– Eintritt 25" + NN + "CHF."),
    # Ein fremdes Paar: Sein Schlusszeichen sieht hier aus wie ein öffnendes (LZ04)
    ("Schweizer Paar in de", "de", "md", "Er liest «Faust» und geht.\n", None),
    ("deutsches Paar in en", "en", "md", "He reads „Faust“ and goes.\n", None),
    ("deutsches Paar innen in de-CH", "de-CH", "md", "Er liest »Faust« und geht.\n", None),
    ("öffnend mit Abstand", "de", "md", "Er liest » Faust« und ( heute) nichts.\n", "Er liest »Faust« und (heute) nichts.\n"),
    # ‹zwischen› verlangt ‹und›, nicht ‹bis›; ff im Wortstamm ist keine Fuge (nur Vorschläge, fix lässt sie)
    ("zwischen mit Bis-Strich", "de", "md", "Zwischen 10–12 Personen kamen.\n", None),
    ("ff im Wortstamm", "de", "md", "Hoffnung für Schaffner Hoffmann\n", None),
]

# Hausstil: Anführung und Uhrzeit unabhängig vom Land. (Name, Sprache, Entscheid, Format, Eingabe, erwartet)
HAUS = [
    ("innen", "de", {"anfuehrung": "innen"}, "html", '<p>"Ja", sagt er "nein".</p>', "<p>»Ja«, sagt er »nein«.</p>"),
    ("innen, zweite Ebene", "de-CH", {"anfuehrung": "innen"}, "md", "Er sagt »das ›Ja‹ gilt«.\n", None),
    ("aussen in de", "de", {"anfuehrung": "aussen"}, "md", '"Faust" - um 19:30 Uhr.\n', "«Faust»" + NB + "– um 19:30" + NN + "Uhr.\n"),
    ("unten in de-CH", "de-CH", {"anfuehrung": "unten"}, "md", '"Faust" - um 19:30 Uhr.\n', "„Faust“" + NB + "– um 19.30" + NN + "Uhr.\n"),
    ("altes Paar bleibt ganz", "de-CH", {"anfuehrung": "unten"}, "md", "Er liest «Faust» und geht.\n", None),
    ("Punkt in de", "de", {"uhrzeit": "punkt"}, "md", '"Faust" um 19:30 Uhr.\n', "„Faust“ um 19.30" + NN + "Uhr.\n"),
    ("Doppelpunkt in de-CH", "de-CH", {"uhrzeit": "doppelpunkt"}, "md", '"Faust" um 19:30 Uhr.\n', "«Faust» um 19:30" + NN + "Uhr.\n"),
    ("fremder Bereich bleibt fremd", "de", {"anfuehrung": "aussen"}, "html", '<p>"Ja" <span lang="en">"yes"</span></p>',
     '<p>«Ja» <span lang="en">“yes”</span></p>'),
]

# B06: jede Regel-ID wirkt allein. (Name, abgewählt, Format, Eingabe, erwartet)
EINZELN = [
    ("ZE02 aus", ["ZE02"], "md", "Er wiegt 10kg, sie 10 kg.\n", "Er wiegt 10" + NN + "kg, sie 10 kg.\n"),
    ("ZE01 aus", ["ZE01"], "md", "Er wiegt 10kg, sie 10 kg.\n", "Er wiegt 10kg, sie 10" + NN + "kg.\n"),
    ("AB02 aus", ["AB02"], "md", "z.B. und z. B.\n", "z." + NN + "B. und z. B.\n"),
    ("AB01 aus", ["AB01"], "md", "z.B. und z. B.\n", "z.B. und z." + NN + "B.\n"),
    ("ZE02 aus in HTML", ["ZE02"], "html", "<p>10kg und 10 kg</p>", "<p>10&#8239;kg und 10 kg</p>"),
]

UNKLAR = {"einfache am Absatzanfang", "Wort an Wort", "einzeln zwischen Leerzeichen",
          "zweite Ebene doppelt", "Inline-Tag nach Wort"}
# Paare einer anderen Sprache bleiben stehen; ‹paarig› zählt nur die eigenen Zeichen
FREMD = {"deutsches Paar in en", "deutsches Paar innen in de-CH"}


def soll(name, bedingung, info=""):
    if not bedingung:
        FEHLER.append(f"{name}: {info}")


def geschuetzt(text, fmt):
    """Die Stücke, die keine Reparatur anfassen darf."""
    stuecke = []
    if fmt == "html":
        stuecke += [m.group(0) for m in re.finditer(r"<(\w+)[^>]*data-feinsatz=\"aus\"[^>]*>.*?</\1>", text, re.S)]
        stuecke += re.findall(r"<code\b.*?</code>", text, re.S)
    stuecke += [z for z in text.split("\n") if "feinsatz: aus" in z]
    return stuecke


def absaetze(text, fmt):
    if fmt == "html":
        return [re.sub(r"<[^>]+>", "", t) for t in re.split(kern.BLOCK.pattern + r"[^>]*>", text, flags=re.I)]
    return text.split("\n\n")


def paarig(text, fmt, sprache, haus=None):
    """Je Absatz: auf jede öffnende Anführung folgt eine schliessende."""
    wie = {"unten": "de", "aussen": "de-CH"}.get((haus or {}).get("anfuehrung"), sprache)
    q = "»«" if (haus or {}).get("anfuehrung") == "innen" else kern.sprache(wie)["anfuehrung"]
    auf, zu = q[0], q[1]
    for t in absaetze(text, fmt):
        offen = False
        for c in t:
            if auf != zu and c == auf and not offen:
                offen = True
            elif c == zu and offen:
                offen = False
            elif c in (auf, zu):
                return False
        if offen:
            return False
    return True


def probe(name, sprache, fmt, ein, soll_text, aus=(), haus=None):
    profil = Profil.aus_daten({"aus": {"regeln": list(aus)}}) if aus else None
    if haus:
        profil = Profil.aus_daten({"sprachen": {sprache: haus}})
    satz = Satz(profil, sprache=sprache)
    erwartet = ein if soll_text is None else soll_text
    neu, _ = satz.reparieren(ein, fmt)
    soll(f"{name} (1) Fassung", neu == erwartet, f"{neu!r} statt {erwartet!r}")
    zweit, n = satz.reparieren(neu, fmt)
    soll(f"{name} (2) zweiter fix", zweit == neu and n == 0, repr(zweit))
    tor = [(f.rule, f.found) for f in satz.pruefen(neu, fmt) if f.stufe == "tor"]
    soll(f"{name} (3) check nach fix", not tor, tor)
    if kern.unterstuetzt(sprache) and "lang=" not in ein and name not in FREMD:
        soll(f"{name} (4) paarig", paarig(neu, fmt, sprache, haus), repr(neu))
    for st in geschuetzt(ein, fmt):
        soll(f"{name} (5) geschützt", neu.count(st) == ein.count(st), repr(st))
    if name in UNKLAR:
        funde = [f for f in satz.pruefen(ein, fmt) if f.rule == "AZ01"]
        soll(f"{name} vorgelegt", funde and all(f.auto == "H" and f.suggestion for f in funde),
             [(f.auto, f.suggestion) for f in funde])


def sprachen_bericht():
    satz = Satz(sprache="it")
    satz.pruefen('"Ciao"\n', "md")
    soll("it im Bericht", satz.nicht_unterstuetzt == {"it"}, satz.nicht_unterstuetzt)
    satz = Satz(sprache="de")
    satz.pruefen('<p>Ja <span lang="it">Ciao</span></p>', "html")
    soll("it im Bereich im Bericht", satz.nicht_unterstuetzt == {"it"}, satz.nicht_unterstuetzt)
    satz = Satz(sprache="de-LI")
    satz.pruefen("Hallo\n", "md")
    soll("de-LI ohne Bericht", not satz.nicht_unterstuetzt, satz.nicht_unterstuetzt)


if __name__ == "__main__":
    for fall in FAELLE:
        probe(*fall)
    for name, aus, fmt, ein, erwartet in EINZELN:
        probe(name, "de", fmt, ein, erwartet, aus)
    for name, sprache, haus, fmt, ein, erwartet in HAUS:
        probe(f"Haus {name}", sprache, fmt, ein, erwartet, haus=haus)
    sprachen_bericht()
    for f in FEHLER:
        print("FEHLER", f)
    print(f"Schadensprobe: {len(FAELLE) + len(EINZELN) + len(HAUS)} Fälle, "
          + ("alle bestanden" if not FEHLER else f"{len(FEHLER)} Fehler"))
    sys.exit(1 if FEHLER else 0)
