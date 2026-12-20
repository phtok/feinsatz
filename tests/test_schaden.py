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


def paarig(text, fmt, sprache):
    """Je Absatz: auf jede öffnende Anführung folgt eine schliessende."""
    q = kern.sprache(sprache)["anfuehrung"]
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


def probe(name, sprache, fmt, ein, soll_text, aus=()):
    profil = Profil.aus_daten({"aus": {"regeln": list(aus)}}) if aus else None
    satz = Satz(profil, sprache=sprache)
    erwartet = ein if soll_text is None else soll_text
    neu, _ = satz.reparieren(ein, fmt)
    soll(f"{name} (1) Fassung", neu == erwartet, f"{neu!r} statt {erwartet!r}")
    zweit, n = satz.reparieren(neu, fmt)
    soll(f"{name} (2) zweiter fix", zweit == neu and n == 0, repr(zweit))
    tor = [(f.rule, f.found) for f in satz.pruefen(neu, fmt) if f.stufe == "tor"]
    soll(f"{name} (3) check nach fix", not tor, tor)
    if kern.unterstuetzt(sprache) and "lang=" not in ein:
        soll(f"{name} (4) paarig", paarig(neu, fmt, sprache), repr(neu))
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
    sprachen_bericht()
    for f in FEHLER:
        print("FEHLER", f)
    print(f"Schadensprobe: {len(FAELLE) + len(EINZELN)} Fälle, "
          + ("alle bestanden" if not FEHLER else f"{len(FEHLER)} Fehler"))
    sys.exit(1 if FEHLER else 0)
