#!/usr/bin/env python3
"""Website fein.saetzerei.com aus der Regeldatei: schreibt seite/index.html
und seite/setzerlehre.html.

    python3 werkzeuge/seite.py            # schreiben und sich selbst prüfen
    python3 werkzeuge/seite.py --pruefen  # Exit 1, wenn veraltet oder nicht sauber

Die Seite ist Erzeugnis, nicht Quelle: Regeln gehören in
feinsatz/regeln/regeln.json, Gestalt in diese Datei. Sie prüft sich selbst:
Fliesstext und richtige Beispiele mit /feinsatz (Ring 1, ohne Profil),
falsche Beispiele sind ausgenommen (data-feinsatz="aus") und müssen einen
Fund liefern.
"""
import html
import json
import shutil
import sys
from pathlib import Path
from urllib.parse import urlencode

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "werkzeuge"))

from feinsatz import __version__  # noqa: E402
from feinsatz import hausstil as hs  # noqa: E402
from feinsatz import rueckmeldung as rm  # noqa: E402
from feinsatz import zahlen as zl  # noqa: E402
from feinsatz.satz import Satz, _unterschiede  # noqa: E402
from feinsatz.vorschau import anwenden, eingriffe  # noqa: E402
import lehre as lh  # noqa: E402
import versuche as vs  # noqa: E402

REGELN = WURZEL / "feinsatz" / "regeln" / "regeln.json"
UMBRUCH = WURZEL / "browser" / "umbruch.js"
SATZBILD = WURZEL / "browser" / "satzbild.mjs"
ZIEL = WURZEL / "seite"
# Was die Seite ausliefert, Byte für Byte aus der Quelle: Ziel in seite/ → Quelle.
# kern/ ist der Kern der Kommandozeile; pruefer.js führt ihn im Browser aus.
KOPIEN = {
    "regeln.json": REGELN,
    "umbruch.js": UMBRUCH,
    "pruefen.js": WURZEL / "werkzeuge" / "pruefen.js",
    "pruefer.js": WURZEL / "werkzeuge" / "pruefer.js",
    "hausstil.js": WURZEL / "werkzeuge" / "hausstil.js",
    "zeilenfall.js": WURZEL / "werkzeuge" / "zeilenfall.js",
    "versuche.js": WURZEL / "werkzeuge" / "versuche.js",
    "setzerlehre.js": WURZEL / "werkzeuge" / "setzerlehre.js",
    # EB Garamond (OFL), Auszug mit den Ligaturen ff, fi, fl, ffi, ffl: Die Schrift der Seite hat keine
    **{f"schrift/{n}": WURZEL / "werkzeuge" / "schrift" / n for n in ("eb-garamond-ligatur.woff2", "OFL.txt")},
    **{f"kern/{n}": WURZEL / "feinsatz" / n for n in ("__init__.py", "kern.py", "satz.py", "vorschau.py")},
}
ADRESSE = "https://fein.saetzerei.com"
QUELLE = "https://github.com/phtok/feinsatz"

ZEICHEN = {
    " ": ("sp", "Wortzwischenraum U+0020"),
    "\u00a0": ("nb", "geschütztes Leerzeichen U+00A0"),
    "\u202f": ("nn", "schmales geschütztes Leerzeichen U+202F"),
    "\u2009": ("th", "Achtelgeviert U+2009"),
    "\u200a": ("ha", "Haarspatium U+200A"),
    "\u2060": ("wj", "Wortverbinder U+2060"),
    "\u200c": ("zw", "Bindehemmer U+200C"),
    "\u200b": ("z0", "Nullbreite U+200B"),
    "\t": ("tb", "Tabulator"),
}
# Für die Suche: ein eingefügtes Zeichen zeigt Namen und Codepunkt, und der
# Name oder ‹U+…› findet die Regeln, deren Beispiele das Zeichen tragen.
NAMEN = {c: t.rsplit(" U+", 1)[0] for c, (_, t) in ZEICHEN.items() if " U+" in t}
NAMEN.update({
    "\u00ad": "weiches Trennzeichen", "\ufeff": "Byte-Order-Mark", "\u2013": "Halbgeviertstrich",
    "\u2014": "Geviertstrich", "\u2011": "geschützter Bindestrich", "\u2212": "Minus", "-": "Bindestrich",
    "\u201e": "Anführung unten", "\u201c": "Anführung oben links", "\u201d": "Anführung oben rechts",
    "\u201a": "halbe Anführung unten", "\u2018": "halbe Anführung oben links",
    "\u2019": "Apostroph, halbe Anführung oben rechts", "\u00ab": "Guillemet links", "\u00bb": "Guillemet rechts",
    "\u2039": "halbes Guillemet links", "\u203a": "halbes Guillemet rechts", '"': "gerades Anführungszeichen (Zoll)",
    "'": "gerader Apostroph (Fuss)", "\u2032": "Minute, Fuss", "\u2033": "Sekunde, Zoll", "\u2026": "Auslassungspunkte",
    "\u00d7": "Malzeichen", "\u00b0": "Grad", "\u2030": "Promille", "%": "Prozent", "\u00a7": "Paragraf",
    "/": "Schrägstrich", "\u20ac": "Euro",
})
# Leserkapitel: mehrere Regeln, eine Frage. Die Probe zeigt sie in einer
# Spalte zum Ziehen, links wie getippt, rechts wie der Kern sie setzt; die
# Funde der Probe müssen zu den genannten Regeln gehören.
KAPITEL = [
    ("Zahl und Einheit zusammenhalten", ["ZE01", "ZE02"],
     "Der Koffer wiegt 23 kg und der Rucksack 9kg, bis Bern sind es 118 km, davon 40 km zu Fuss."),
    ("Abkürzungen zusammenhalten", ["AB01", "AB02", "AB06"],
     "Mitbringen, was man braucht, z. B. ein Lineal, d. h. ein Typometer, u.a. auch eine Lupe."),
    ("Nummer und Zahl zusammenhalten", ["AB03", "ZA09"],
     "Mehr dazu auf S. 12 und in Abb. 4, die Ausnahme regelt § 5 und für Vereine Art. 60 im Anhang."),
    ("Datum und Uhrzeit zusammenhalten", ["ZA07", "ZE08"],
     "Die Lesung vom 7. Mai ist auf den 12. Juni verlegt, sie beginnt um 19:30 Uhr im grossen Saal."),
    ("Der Strich bleibt am Zeilenende", ["ST01", "ST11"],
     "Das Stück - ein Fragment - dauert lange – doch niemand geht - so gut – so genau ist es gesetzt."),
]
# Derselbe Absatz, vom Browser gebrochen und von umbruch.js gerechnet: (Name, Text, Spalte in rem)
SHY = "\u00ad"
ZEILENFALL = ("Umbruch im Vergleich", ["MA09", "MA16", "MA03", "MA11", "MA07"], [
    ("Kleine Wörter, Nase, Ausgang",
     "Der Browser füllt Zeile um Zeile und schaut nie zurück. So bleibt ein kleines Wort am Rand hängen, oder "
     "eine Zeile ragt weit über ihre Nachbarn hinaus. Wer den ganzen Absatz kennt, schiebt das Wort in die "
     "nächste Zeile und lässt den Rand ruhig laufen.", 20),
    ("Stapel",
     "Zuerst kommt der Text, dann kommt der Satz, dann kommt der Umbruch, dann kommt der Blick auf den Rand "
     "und auf alles, was dort hängen bleibt.", 15.5),
    ("Trennstriche in Folge",
     "Schrift~setzer~lehrlinge beherrschen Wort~zwischen~räume, Silben~trennungs~regeln, Zeilen~abstands~masse, "
     "Seiten~umbruchs~fehler und Rand~ausgleichs~kniffe.".replace("~", SHY), 14),
])
START = 'Am 7. Mai um 19:30 Uhr beginnt "Faust" - Eintritt 25 CHF.'
# Wörter, unter denen man eine Regel sucht, ohne ihren Titel zu kennen
SYNONYME = [
    ["anführung", "anführungszeichen", "gänsefüsschen", "gänsefüßchen", "quotes", "zitat", "guillemets"],
    ["gedankenstrich", "halbgeviertstrich", "halbgeviert", "dash", "en dash", "bis-strich", "streckenstrich"],
    ["geviertstrich", "em dash", "langer strich"],
    ["geschützt", "geschütztes leerzeichen", "festes leerzeichen", "nbsp", "no-break", "non-breaking"],
    ["schmal", "schmales leerzeichen", "nnbsp", "narrow", "spatium", "achtelgeviert", "thin space"],
    ["auslassung", "auslassungspunkte", "ellipse", "drei punkte"],
    ["apostroph", "hochkomma", "auslassungszeichen"],
    ["trennung", "silbentrennung", "worttrennung", "trennstrich", "hyphen"],
    ["einheit", "masseinheit", "maßeinheit", "kg", "km", "prozent"],
    ["abkürzung", "abkürzungen", "z. b.", "zum beispiel"],
    ["zeilenmass", "zeilenlänge", "zeichen je zeile", "line length", "measure"],
    ["durchschuss", "zeilenabstand", "line-height"],
    ["nase", "ausreisser", "flattersatz", "flatterrand", "flatterzone"],
    ["cliffhanger", "kleines wort", "zeilenende"],
    ["schusterjunge", "hurenkind", "witwe", "waise", "widow", "orphan"],
    ["ligatur", "ligaturen", "fi", "fl"],
    ["sperren", "laufweite", "gesperrt", "letter-spacing"],
]
STUFE = {"F": "Fehler", "W": "Warnung", "H": "Hinweis"}
AUTO = {"A": "sicher korrigierbar", "H": "heuristisch", "M": "nur melden"}
AUTO_KURZ = {"A": "korrigiert", "H": "schlägt vor", "M": "meldet"}
RING = {1: "Tor", 2: "Schrift", 3: "Urteil"}
ART = {"P": "", "S": "Sekundärquelle", "Z": "zitiert, nicht nachgeprüft"}
SPRACHE = {"*": "alle", "de": "Deutsch", "de-CH": "Deutsch (Schweiz)", "de-AT": "Deutsch (Österreich)",
           "en": "Englisch", "en-GB": "Englisch (GB)", "en-US": "Englisch (US)", "fr": "Französisch",
           "fr-CH": "Französisch (Schweiz)"}
MONATE = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
NB, NN = "\u00a0", "\u202f"
ISSUES = "https://github.com/phtok/feinsatz/issues/new"
MELDEN = [("fehlalarm", "Fehlalarm"), ("fund-fehlt", "Fund fehlt"), ("eingriff", f"Falscher{NB}Eingriff"),
          ("beleg", "Beleg"), ("regelwunsch", "Regelwunsch")]


def e(s):
    return html.escape(s or "", quote=True)


def text(s):
    """Fliesstext der Regeldatei: `x` wird Code (nicht geprüft), sonst Satz."""
    teile = (s or "").split("`")
    return "".join(f"<code>{e(t)}</code>" if i % 2 else e(t) for i, t in enumerate(teile))


def datum(iso):
    j, m, t = (int(x) for x in iso.split("-"))
    return f"{t}.{NB}{MONATE[m - 1]} {j}"


def sichtbar(s, alle=True):
    """Unsichtbares als Marke in echter Breite; ohne ‹alle› bleibt der
    gewöhnliche Wortzwischenraum unmarkiert."""
    aus = []
    for c in s:
        if c == "\n":
            aus.append('<span class="z z-nl">⏎</span><br>')
        elif c in ZEICHEN and (alle or c != " "):
            k, t = ZEICHEN[c]
            aus.append(f'<span class="z z-{k}" title="{t}">{c if c != chr(9) else " "}</span>')
        else:
            aus.append(e(c))
    return "".join(aus)


class Pruefung:
    """Sammelt, was die Seite ausserhalb des Fliesstexts prüfen muss."""

    def __init__(self):
        self.satz = Satz(None, "de")
        self.fehler = []

    def richtig(self, rid, text, sprache):
        funde = [f for f in self.satz.pruefen(text, "txt", sprache) if f.stufe == "tor"]
        for f in funde:
            self.fehler.append(f"{rid}: richtiges Beispiel {text!r} ({sprache}) meldet {f.rule}")


def benannt(s):
    """Eine geänderte Stelle in Worten: Zeichen mit Codepunkt und Namen."""
    if not s:
        return "nichts"
    aus, wort = [], ""
    for c in s + "\0":
        name = ZEICHEN[c][1].replace(" U+", f"{NB}U+") if c in ZEICHEN else f"{NAMEN[c]}{NB}U+{ord(c):04X}" if c in NAMEN else None
        if c == "\n":
            name = "Zeilenende"
        if name is None and c != "\0":
            wort += c
            continue
        if wort:
            aus.append(f"<code>{e(wort)}</code>")
            wort = ""
        if name:
            zeichen = "" if c in ZEICHEN or c == "\n" or c in "\u00ad\ufeff" else f"<code>{e(c)}</code> "
            aus.append(zeichen + e(name))
    return ", ".join(dict.fromkeys(aus))


def differenz(f, ri):
    """(falsch, richtig, Wechsel): beide Fassungen mit markierter Differenz und
    je geänderter Stelle, was da stand und was da steht."""
    links, rechts, wechsel, i, j = [], [], [], 0, 0
    for i1, i2, j1, j2 in _unterschiede(f, ri):
        links.append(sichtbar(f[i:i1], False))
        rechts.append(sichtbar(ri[j:j1], False))
        links.append(f'<mark>{sichtbar(f[i1:i2]) or FEHLT}</mark>')
        rechts.append(f'<mark>{sichtbar(ri[j1:j2]) or FEHLT}</mark>')
        stelle = f[i1:i2] + ri[j1:j2]
        # Benannt werden Zeichen; ersetzte Wörter (‹Zum Beispiel›) liest man selbst
        if any(not c.isalnum() for c in stelle) and sum(c.isalnum() for c in stelle) < 2:
            w = f"{benannt(f[i1:i2])} <span class=\"pfeil\">→</span> {benannt(ri[j1:j2])}"
            if w not in wechsel:
                wechsel.append(w)
        i, j = i2, j2
    links.append(sichtbar(f[i:], False))
    rechts.append(sichtbar(ri[j:], False))
    return "".join(links), "".join(rechts), wechsel


FEHLT = '<span class="fehlt"></span>'


def beispiel(r, b, pr):
    """Falsch und richtig untereinander, die Differenz markiert und benannt."""
    sp = b["sprache"]
    eigen = sp not in ("de", "*")
    lang = f' lang="{e(sp)}"' if eigen else ""
    f, ri = b.get("falsch"), b.get("richtig")
    if ri is not None:
        pr.richtig(r["id"], ri, "de" if sp == "*" else sp)
    wechsel = []
    if f is not None and ri is not None:
        links, rechts, wechsel = differenz(f, ri)
    else:
        links, rechts = sichtbar(f or "", False), sichtbar(ri or "", False)
    teile = []
    if f is not None:
        teile.append(f'<div class="falsch"><dt>falsch</dt><dd data-feinsatz="aus"{lang}>{links}</dd></div>')
    if ri is not None:
        teile.append(f'<div class="richtig"><dt>richtig</dt><dd data-feinsatz="aus"{lang}>{rechts}</dd></div>')
    marke = f'<p class="land">{e(SPRACHE.get(sp, sp))}</p>' if eigen else ""
    namen = f'<ul class="wechsel">{"".join(f"<li>{w}</li>" for w in wechsel)}</ul>' if wechsel else ""
    return f'<li class="bsp">{marke}<dl class="paar">{"".join(teile)}</dl>{namen}</li>'


def belege(r, quellen):
    if not r["beleg"]:
        return '<span class="leer">unbelegt</span>'
    aus = []
    for b in r["beleg"]:
        q = quellen.get(b["quelle"], {})
        name = f'<a href="#q-{e(b["quelle"])}" title="{e(q.get("titel", ""))}">{e(b["quelle"])}</a>'
        stelle = f" {e(b['stelle'])}" if b.get("stelle") else ""
        art = f' <span class="art">({ART[b["art"]]})</span>' if ART.get(b["art"]) else ""
        aus.append(f"<li>{name}{stelle}{art}</li>")
    return f'<ul class="belege">{"".join(aus)}</ul>'


def pruefer(r):
    if r["pruefbar"] == "nein":
        return "nicht prüfbar"
    if r.get("pruefer") == "satzbild":
        return "Satzbild, im Browser" + (", teilweise" if r["pruefbar"] == "teilweise" else "")
    eigen = r["id"] in r["geprueft_von"]
    fremd = [g for g in r["geprueft_von"] if g != r["id"]]
    links = ", ".join(f'<a href="#{g}">{g}</a>' for g in fremd)
    s = "eigene Prüfung" if eigen else f"über {links}"
    if eigen and fremd:
        s += f", dazu {links}"
    return s + (", teilweise" if r["pruefbar"] == "teilweise" else "")


def melden(r):
    """‹Melden› je Regel: die Formulare aus .github/ISSUE_TEMPLATE mit Regel-ID."""
    links = "".join(f'<li><a href="{e(ISSUES + "?" + urlencode({"template": f"{t}.yml", "regel": r["id"]}))}">{n}</a></li>'
                    for t, n in MELDEN)
    return (f'<details class="melden"><summary aria-label="{r["id"]} melden">Melden</summary>'
            f'<ul>{links}</ul></details>')


def regel(r, d, pr, v):
    alle = [beispiel(r, b, pr) for b in r["beispiele"]]
    ausprobieren = v.verweis(r["id"])
    if alle:
        mehr = len(alle) - 1
        bsp = f'<ul class="beispiele">{alle[0]}</ul>'
        if mehr:
            name = "weiteres Beispiel" if mehr == 1 else "weitere Beispiele"
            bsp += (f'<details class="mehr"><summary>{mehr}{NB}{name}</summary>'
                    f'<ul class="beispiele">{"".join(alle[1:])}</ul></details>')
    elif r.get("messung"):
        bsp = f'<div class="messung"><p class="messung-titel">Satzbild misst</p><p>{text(r["messung"])}</p></div>'
    elif r["ring"] == 3 or ausprobieren:
        bsp = ""
    else:
        bsp = '<p class="leer">Noch ohne Beispiel.</p>'
    hinweis = f'<p class="hinweis">{text(r["hinweis"])}</p>' if r.get("hinweis") else ""
    sprachen = ", ".join(SPRACHE.get(s, s) for s in r["sprachen"])
    stufe = STUFE.get(r["schwere"], "–")
    auto = AUTO.get(r["reparierbar"], "–")
    h = r.get("heute")
    if h and h["auto"] != [r["reparierbar"]]:
        heute = AUTO_KURZ[h["auto"][0]] + (f"; {text(h['bedingung'])}" if h.get("bedingung") else "")
        auto += f'<span class="heute">heute: {heute}</span>'
    if r.get("nur_mit"):
        auto += ('<span class="heute">abwählbar nur mit '
                 + ", ".join(f'<a href="#{g}">{g}</a>' for g in r["nur_mit"]) + "</span>")
    tun = AUTO_KURZ.get((h or {}).get("auto", [r["reparierbar"]])[0], "Urteil")
    quellen = ", ".join(dict.fromkeys(b["quelle"] for b in r["beleg"]))
    kurz = " · ".join(x for x in [RING[r["ring"]], stufe if stufe != "–" else "", tun if r["pruefbar"] != "nein" else "nicht prüfbar",
                                  f"Beleg{NB}{e(quellen)}" if quellen else "unbelegt"] if x)
    kapitel = [t for t, ids, _ in KAPITEL if r["id"] in ids]
    beispiele = [b[k] for b in r["beispiele"] for k in ("falsch", "richtig") if k in b]
    such = "\n".join([r["id"], r["titel"], r["regel"], r.get("hinweis") or "", r.get("messung") or "",
                      *kapitel, *beispiele]).replace("`", "").lower()
    return f"""
<article class="regel" id="{r['id']}" data-ring="{r['ring']}" data-titel="{e(r['titel'].lower())}" data-such="{e(such)}">
  <h4><a class="id" href="#{r['id']}">{r['id']}</a> <span class="titel">{text(r['titel'])}</span>{melden(r)}</h4>
  <p class="text">{text(r['regel'])}</p>
  {hinweis}
  {bsp}
  {ausprobieren}
  <details class="daten"><summary>{kurz}</summary><dl>
    <div><dt>Ring</dt><dd>{r['ring']}{NB}·{NB}{RING[r['ring']]}</dd></div>
    <div><dt>Stufe</dt><dd>{stufe}</dd></div>
    <div{' class="breit"' if '"heute"' in auto else ''}><dt>Korrektur</dt><dd>{auto}</dd></div>
    <div><dt>Prüfer</dt><dd>{pruefer(r)}</dd></div>
    <div><dt>Sprachen</dt><dd>{e(sprachen)}</dd></div>
    <div class="beleg"><dt>Beleg</dt><dd>{belege(r, d['quellen'])}</dd></div>
  </dl></details>
</article>"""


def spalte(probe, liste, neu):
    """Die Probe als Spaltentext; jede betroffene Fügung (Wort vor und nach der
    Stelle) in einer Spanne, damit die Seite sagen kann, welche reisst."""
    aus, i = [], 0
    versatz = 0
    text = anwenden(probe, liste) if neu else probe
    for a, b, ersatz in sorted(t for x in liste for t in x["teile"]):
        if neu:
            a, b, versatz = a + versatz, a + versatz + len(ersatz), versatz + len(ersatz) - (b - a)
        while a > 0 and not text[a - 1].isspace():
            a -= 1
        while b < len(text) and not text[b].isspace():
            b += 1
        if a < i:
            a = i
        aus.append(e(text[i:a]))
        aus.append(f'<span class="fuegung">{sichtbar(text[a:b], False) if neu else e(text[a:b])}</span>')
        i = b
    aus.append(e(text[i:]))
    return "".join(aus)


def kapitel(d, pr):
    titel = {r["id"]: r["titel"] for r in d["regeln"]}
    geprueft = {r["id"]: r["geprueft_von"] for r in d["regeln"]}
    aus = []
    for k, (name, ids, probe) in enumerate(KAPITEL):
        liste = eingriffe(probe, "de")["eingriffe"]
        gefunden = {f.rule for f in Satz(None, "de").pruefen(probe, "md")}
        von = [{i, *geprueft[i]} for i in ids]   # manche Regel prüft eine andere mit (AB06 über AB02)
        if not gefunden <= set().union(*von) or not all(gefunden & v for v in von):
            pr.fehler.append(f"Kapitel ‹{name}›: die Probe meldet {sorted(gefunden)}, genannt sind {ids}")
        pr.richtig(name, anwenden(probe, liste), "de")
        regeln = "".join(f'<li><a class="id" href="#{i}">{i}</a> {text(titel[i])}</li>' for i in ids)
        aus.append(f"""
<details class="kapitel" name="kapitel"{" open" if k == 0 else ""}><summary>{e(name)}</summary>
  <ul class="kapitel-regeln">{regeln}</ul>
  <div class="probe">
    <label for="breite-{k}">Spalte ziehen</label>
    <input id="breite-{k}" type="range" min="7" max="14" step="0.25" value="11">
    <div class="spalten">
      <div class="spalte"><p class="spalte-titel">getippt</p><p class="satz" data-umbruch="frei" data-feinsatz="aus">{spalte(probe, liste, False)}</p><p class="stand" role="status"></p></div>
      <div class="spalte"><p class="spalte-titel">gesetzt</p><p class="satz" data-umbruch="frei" data-feinsatz="aus">{spalte(probe, liste, True)}</p><p class="stand" role="status"></p></div>
    </div>
  </div>
</details>""")
    return "".join(aus)


def zeilenfall(d, leiter):
    name, ids, proben = ZEILENFALL
    absaetze = "".join(f'<option value="{k}" data-text="{e(t)}" data-breite="{b}">{e(n)}</option>' for k, (n, t, b) in enumerate(proben))
    titel = {r["id"]: r["titel"] for r in d["regeln"]}
    regeln = "".join(f'<li><a class="id" href="#{i}">{i}</a> {text(titel[i])}</li>' for i in ids)
    return f"""
<details class="kapitel zeilenfall" id="zeilenfall" name="kapitel" data-leiter="{leiter}"><summary>{e(name)}</summary>
  <ul class="kapitel-regeln">{regeln}</ul>
  <div class="probe">
    <div class="wahlfeld"><label for="zeilenfall-absatz">Absatz</label><select id="zeilenfall-absatz">{absaetze}</select></div>
    <fieldset class="schalter"><legend class="nur-laut">Umbruch</legend>
      <label><input type="radio" name="zeilenfall" value="browser" checked>Browser</label>
      <label><input type="radio" name="zeilenfall" value="umbruch">umbruch.js</label>
    </fieldset>
    <label for="breite-zeilenfall">Spalte ziehen</label>
    <input id="breite-zeilenfall" type="range" min="12" max="21" step="0.25" value="{proben[0][2]}">
    <div class="blatt"><div class="marken" aria-hidden="true"></div><p class="satz" data-umbruch="frei">{e(proben[0][1])}</p></div>
    <p class="stand" role="status" data-umbruch="frei"></p>
  </div>
</details>"""


def hausdaten(pr):
    """Die Fragen mit ihren Stücken Profil und, je Sprache, die gerechnete
    Wirkung als fertiges HTML. Sprachen mit gleicher Wirkung teilen sie sich."""
    wirkung, wie = {}, {}
    for sp in hs.SPRACHEN:
        je = {}
        for f in hs.FRAGEN:
            for w in f["wahl"]:
                x = hs.wirkung(f["id"], w["id"], sp)
                d = {"neu": sichtbar(x["neu"], False), "beispiele": []}
                if w["id"] != f["standard"][sp]:
                    d["bisher"], d["neu"], _ = differenz(x["bisher"], x["neu"])
                for r, alt, neu, folge in x["beispiele"]:
                    d["beispiele"].append([r, *([sichtbar(alt, False), None] if folge == "rot" else differenz(alt, neu)[:2]),
                                           "" if folge == "korrigiert" else "jetzt rot" if folge == "rot" else folge])
                if "lage" in x:
                    d["lage"] = x["lage"]
                je.setdefault(f["id"], {})[w["id"]] = d
        wie[sp] = next((s for s, y in wirkung.items() if y == je), sp)
        wirkung.setdefault(wie[sp], je)
    for f in hs.FRAGEN:
        for w in f["wahl"]:
            pr.richtig(f"Hausstil {f['id']}", w["grund"], "de")
    return {"schema": hs.SCHEMA, "regeln": hs.mt.REGELN["version"], "datei": hs.DATEINAME, "unsichtbar": rm.UNSICHTBAR,
            "wie": wie, "wirkung": wirkung,
            "fragen": [{"id": f["id"], "titel": f["titel"], "standard": f["standard"], "wahl": [
                {"id": w["id"], "titel": w["titel"], "grund": w["grund"], "profil": hs.stueck(w)} for w in f["wahl"]]}
                for f in hs.FRAGEN]}


def absatz_md(quelle):
    """Die wenigen Markdown-Formen der Anhänge: Absätze und Listen."""
    aus = []
    for block in quelle.strip().split("\n\n"):
        zeilen = block.split("\n")
        if all(z.startswith("- ") for z in zeilen):
            aus.append("<ul>" + "".join(f"<li>{text(z[2:])}</li>" for z in zeilen) + "</ul>")
        else:
            aus.append(f"<p>{text(' '.join(zeilen))}</p>")
    return "".join(aus)


def erzeugen(d, pr):
    regeln = d["regeln"]
    zahl = len(regeln)
    z = zl.zahlen(d)
    v = vs.Versuche(d, SATZBILD.read_text(encoding="utf-8"), sichtbar, text)
    versuchsdaten = v.daten(SPRACHE, benannt)
    versuche = vs.abschnitte(v, versuchsdaten, ZEILENFALL[2][0][1])
    nav = "".join(f'<li><a href="#{f["id"]}-familie">{text(f["titel"])}</a></li>' for f in d["familien"])
    teile = []
    for fam in d["familien"]:
        rs = sorted((r for r in regeln if r["familie"] == fam["id"]), key=lambda r: r["id"])
        text_f = f'<p class="familie-text">{text(fam["text"])}</p>' if fam.get("text") else ""
        extra = ""
        if fam["id"] == "AB":
            extra = ('<p class="liste" data-umbruch="frei"><span class="liste-titel">Mehrteilige Abkürzungen im Prüfer</span> '
                     + e(", ".join(a.replace(" ", NN) for a in d["listen"]["abkuerzungen"])) + "</p>")
        if fam["id"] == "ZE":
            extra = ('<p class="liste" data-umbruch="frei"><span class="liste-titel">Einheiten im Prüfer</span> '
                     + e(" · ".join(d["listen"]["einheiten_sicher"]))
                     + '</p><p class="liste" data-umbruch="frei"><span class="liste-titel">Nur heuristisch</span> '
                     + e(" · ".join(d["listen"]["einheiten_mehrdeutig"])) + "</p>")
        teile.append(f"""
<section class="familie" id="{fam['id']}-familie">
  <h3>{text(fam['titel'])} <span class="kuerzel">{fam['id']}</span></h3>
  {text_f}
  {versuche.get(fam["id"], "")}
  {''.join(regel(r, d, pr, v) for r in rs)}
  {extra}
</section>""")
    anhang = "".join(f'<section class="anhang"><h3>{e(a["titel"])}</h3>{absatz_md(a["text"])}</section>'
                     for a in d.get("anhang", []))
    quellen = []
    for k, q in d["quellen"].items():
        titel = f'<a href="{e(q["url"])}">{e(q["titel"])}</a>' if "url" in q else e(q["titel"])
        zusatz = "".join(f'<span class="q-zusatz">{text(q[f])}</span>' for f in ("ausgabe", "hinweis") if f in q)
        quellen.append(f'<li id="q-{e(k)}"><span class="q-kuerzel">{e(k)}</span> {titel}{zusatz}</li>')
    werte = dict(
        version=e(d["version"]), stand=datum(d["stand"]), zahl=zahl,
        satz=e(zl.satz(d)), satz_meta=e(zl.satz(d).replace(NB, " ")),
        pruefung=e(zl.pruefung_text(z)), belege=e(zl.belege_text(z)),
        feinsatz=__version__, nav=nav,
        kapitel=kapitel(d, pr), zeilenfall=zeilenfall(d, v.masse["leiter"]),
        versuchsdaten=json.dumps(versuchsdaten, ensure_ascii=True).replace("<", "\\u003c"),
        hausdaten=json.dumps(hausdaten(pr), ensure_ascii=True).replace("<", "\\u003c"),
        haussprachen="".join(f'<option value="{c}">{e(n)}</option>' for c, n in hs.SPRACHEN.items()),
        sprachen="".join(
            f'<option value="{e(c)}"{" selected" if c == "de" else ""}>{e(SPRACHE[c])}</option>' for c in
            ("de", "de-CH", "de-AT", "en", "en-GB", "fr", "fr-CH")),
        pruefdaten=json.dumps({
            "version": f"{__version__}-{d['version']}",
            "marken": {c: k for c, (k, _) in ZEICHEN.items() if c != "\t"},
            "namen": NAMEN,
            "beispiel": {"text": START, **{sp: eingriffe(START, sp) for sp in ("de", "de-CH")}},
        }, ensure_ascii=True).replace("<", "\\u003c"),
        namen=json.dumps({f"{ord(c):04X}": n for c, n in NAMEN.items()}, ensure_ascii=False),
        synonyme=json.dumps(SYNONYME, ensure_ascii=False), familien="".join(teile), anhang=anhang,
        quellen="".join(quellen), adresse=ADRESSE, quelle=QUELLE,
    )
    return fuellen("seite.html", werte)


def setzerlehre(d):
    daten = lh.Lehre(d, sys.modules[__name__]).daten(f"{__version__}-{d['version']}")
    return fuellen("setzerlehre.html", dict(
        faecher=lh.liste(daten), zahl=len(daten["familien"]), daten=json.dumps(daten, ensure_ascii=True).replace("<", "\\u003c"),
        version=e(d["version"]), feinsatz=__version__, adresse=ADRESSE))


def fuellen(vorlage, werte):
    ort = Path(__file__).resolve().parent
    seite = (ort / vorlage).read_text(encoding="utf-8").replace("%%grund%%", (ort / "grund.css").read_text(encoding="utf-8"))
    for k, v in werte.items():
        seite = seite.replace("%%" + k + "%%", str(v))
    return seite


def falsche_pruefen(d, pr):
    """Jedes falsche Beispiel muss einen Fund liefern, sonst lügt das Lexikon."""
    satz = pr.satz
    for r in d["regeln"]:
        if r["pruefbar"] == "nein":
            continue
        for b in r["beispiele"]:
            if "falsch" not in b:
                continue
            sp = "de" if b["sprache"] == "*" else b["sprache"]
            ck = satz._checker(sp, "txt", False)
            ck.run(b["falsch"])
            if not ck.findings:
                pr.fehler.append(f"{r['id']}: falsches Beispiel {b['falsch']!r} ohne Fund")


def selbst_pruefen(name, seite, pr):
    funde = [f for f in pr.satz.pruefen(seite, "html") if f.stufe == "tor"]
    for f in funde:
        pr.fehler.append(f"{name}:{f.line} {f.rule} {f.message}")
    return len(funde)


def bauen():
    d = json.loads(REGELN.read_text(encoding="utf-8"))
    pr = Pruefung()
    seiten = {"index.html": erzeugen(d, pr), "setzerlehre.html": setzerlehre(d)}
    falsche_pruefen(d, pr)
    for name, seite in seiten.items():
        selbst_pruefen(name, seite, pr)
    return seiten, pr


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    seiten, pr = bauen()
    rot = 0
    if "--pruefen" in argv:
        for name, seite in seiten.items():
            if not (ZIEL / name).exists() or (ZIEL / name).read_text(encoding="utf-8") != seite:
                print(f"seite/{name} ist veraltet: python3 werkzeuge/seite.py")
                rot = 1
        for name, quelle in KOPIEN.items():
            if not (ZIEL / name).exists() or (ZIEL / name).read_bytes() != quelle.read_bytes():
                print(f"seite/{name} ist veraltet: python3 werkzeuge/seite.py")
                rot = 1
    else:
        for name, seite in seiten.items():
            (ZIEL / name).write_text(seite, encoding="utf-8")
            print(f"geschrieben: seite/{name}")
        for name, quelle in KOPIEN.items():
            (ZIEL / name).parent.mkdir(exist_ok=True)
            shutil.copyfile(quelle, ZIEL / name)
    for z in pr.fehler:
        print("✗", z)
    if pr.fehler:
        return 1
    print("Seite sauber: Fliesstext und richtige Beispiele ohne Fund, jedes falsche Beispiel mit Fund")
    return rot


if __name__ == "__main__":
    sys.exit(main())
