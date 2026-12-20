#!/usr/bin/env python3
"""Website fein.saetzerei.com aus der Regeldatei: schreibt seite/index.html.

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

from feinsatz import __version__  # noqa: E402
from feinsatz import zahlen as zl  # noqa: E402
from feinsatz.satz import Satz  # noqa: E402

REGELN = WURZEL / "feinsatz" / "regeln" / "regeln.json"
UMBRUCH = WURZEL / "browser" / "umbruch.js"
ZIEL = WURZEL / "seite"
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


def sichtbar(s):
    """Unsichtbares als Marke, für die Codeansicht unter einem Beispiel."""
    aus = []
    for c in s:
        if c in ZEICHEN:
            k, t = ZEICHEN[c]
            aus.append(f'<span class="z z-{k}" title="{t}">{e(c) if c != chr(9) else " "}</span>')
        elif c == "\n":
            aus.append('<span class="z z-nl" title="Zeilenende">⏎</span>')
        else:
            aus.append(e(c))
    return "".join(aus)


def unsichtbar_wichtig(*texte):
    for s in texte:
        if s is None:
            continue
        if any(c in ZEICHEN and c != " " for c in s) or "  " in s or "\n" in s or s != s.strip():
            return True
    return False


def satz_html(s):
    return e(s).replace("\n", "<br>")


class Pruefung:
    """Sammelt, was die Seite ausserhalb des Fliesstexts prüfen muss."""

    def __init__(self):
        self.satz = Satz(None, "de")
        self.fehler = []

    def richtig(self, rid, text, sprache):
        funde = [f for f in self.satz.pruefen(text, "txt", sprache) if f.stufe == "tor"]
        for f in funde:
            self.fehler.append(f"{rid}: richtiges Beispiel {text!r} ({sprache}) meldet {f.rule}")


def beispiel(r, b, pr):
    sp = b["sprache"]
    eigen = sp not in ("de", "*")
    lang = f' lang="{e(sp)}"' if eigen else ""
    teile = []
    f, ri = b.get("falsch"), b.get("richtig")
    if f is not None:
        teile.append(f'<del data-feinsatz="aus"{lang}>{satz_html(f)}</del>')
    if f is not None and ri is not None:
        teile.append('<span class="pfeil" aria-hidden="true">→</span>')
    if ri is not None:
        if eigen:
            pr.richtig(r["id"], ri, sp)
            teile.append(f'<ins data-feinsatz="aus"{lang}>{satz_html(ri)}</ins>')
        else:
            teile.append(f"<ins>{satz_html(ri)}</ins>")
    marke = f'<span class="land">{e(SPRACHE.get(sp, sp))}</span>' if eigen else ""
    zeile = f'<div class="bsp-satz">{"".join(teile)}{marke}</div>'
    if unsichtbar_wichtig(f, ri):
        code = []
        if f is not None:
            code.append(f'<code class="falsch">{sichtbar(f)}</code>')
        if ri is not None:
            code.append(f'<code class="richtig">{sichtbar(ri)}</code>')
        zeile += f'<div class="bsp-zeichen">{"".join(code)}</div>'
    return f'<li class="bsp">{zeile}</li>'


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


def regel(r, d, pr):
    bsp = "".join(beispiel(r, b, pr) for b in r["beispiele"])
    if bsp:
        bsp = f'<ul class="beispiele">{bsp}</ul>'
    elif r.get("messung"):
        bsp = f'<div class="messung"><p class="messung-titel">Satzbild misst</p><p>{text(r["messung"])}</p></div>'
    elif r["ring"] == 3:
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
    beispiele = [b[k] for b in r["beispiele"] for k in ("falsch", "richtig") if k in b]
    such = "\n".join([r["id"], r["titel"], r["regel"], r.get("hinweis") or "", r.get("messung") or "",
                      *beispiele]).replace("`", "").lower()
    return f"""
<article class="regel" id="{r['id']}" data-ring="{r['ring']}" data-titel="{e(r['titel'].lower())}" data-such="{e(such)}">
  <h3><a class="id" href="#{r['id']}">{r['id']}</a> <span class="titel">{text(r['titel'])}</span>{melden(r)}</h3>
  <p class="text">{text(r['regel'])}</p>
  {hinweis}
  {bsp}
  <dl class="daten">
    <div><dt>Ring</dt><dd>{r['ring']}{NB}·{NB}{RING[r['ring']]}</dd></div>
    <div><dt>Stufe</dt><dd>{stufe}</dd></div>
    <div{' class="breit"' if '"heute"' in auto else ''}><dt>Korrektur</dt><dd>{auto}</dd></div>
    <div><dt>Prüfer</dt><dd>{pruefer(r)}</dd></div>
    <div><dt>Sprachen</dt><dd>{e(sprachen)}</dd></div>
    <div class="beleg"><dt>Beleg</dt><dd>{belege(r, d['quellen'])}</dd></div>
  </dl>
</article>"""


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
  <h2>{text(fam['titel'])} <span class="kuerzel">{fam['id']}</span></h2>
  {text_f}
  {''.join(regel(r, d, pr) for r in rs)}
  {extra}
</section>""")
    anhang = "".join(f'<section class="anhang"><h2>{e(a["titel"])}</h2>{absatz_md(a["text"])}</section>'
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
        namen=json.dumps({f"{ord(c):04X}": n for c, n in NAMEN.items()}, ensure_ascii=False),
        synonyme=json.dumps(SYNONYME, ensure_ascii=False), familien="".join(teile), anhang=anhang,
        quellen="".join(quellen), adresse=ADRESSE, quelle=QUELLE,
    )
    seite = VORLAGE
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


def selbst_pruefen(seite, pr):
    funde = [f for f in pr.satz.pruefen(seite, "html") if f.stufe == "tor"]
    for f in funde:
        pr.fehler.append(f"index.html:{f.line} {f.rule} {f.message}")
    return len(funde)


def bauen():
    d = json.loads(REGELN.read_text(encoding="utf-8"))
    pr = Pruefung()
    seite = erzeugen(d, pr)
    falsche_pruefen(d, pr)
    selbst_pruefen(seite, pr)
    return seite, pr


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    seite, pr = bauen()
    ziel = ZIEL / "index.html"
    if "--pruefen" in argv:
        rot = 0
        if not ziel.exists() or ziel.read_text(encoding="utf-8") != seite:
            print("seite/index.html ist veraltet: python3 werkzeuge/seite.py")
            rot = 1
        if (ZIEL / "regeln.json").read_bytes() != REGELN.read_bytes():
            print("seite/regeln.json ist veraltet: python3 werkzeuge/seite.py")
            rot = 1
        if not (ZIEL / "umbruch.js").exists() or (ZIEL / "umbruch.js").read_bytes() != UMBRUCH.read_bytes():
            print("seite/umbruch.js ist veraltet: python3 werkzeuge/seite.py")
            rot = 1
    else:
        ziel.write_text(seite, encoding="utf-8")
        shutil.copyfile(REGELN, ZIEL / "regeln.json")
        shutil.copyfile(UMBRUCH, ZIEL / "umbruch.js")
        print(f"geschrieben: {ziel.relative_to(WURZEL)}")
        rot = 0
    for z in pr.fehler:
        print("✗", z)
    if pr.fehler:
        return 1
    print("Seite sauber: Fliesstext und richtige Beispiele ohne Fund, jedes falsche Beispiel mit Fund")
    return rot


VORLAGE = (Path(__file__).resolve().parent / "seite.html").read_text(encoding="utf-8")

if __name__ == "__main__":
    sys.exit(main())
