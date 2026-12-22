#!/usr/bin/env python3
"""Wirksamkeit:  python3 tests/test_wirksamkeit.py

Das Messgerüst an Fällen mit bekanntem Ausgang: jedes Urteil, fehlerhafte
Ablage, Prüflinge, Versionswechsel samt nachgestelltem Schaden, Setzerlehre,
stand. Vergleich und Satzbild brauchen Node, typopo, smartypants und Chromium;
fehlen sie, wird übersprungen, mit FEINSATZ_VERGLEICH=pflicht nicht.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(WURZEL), str(WURZEL / "wirksamkeit")]
import lernen  # noqa: E402
import messen as m  # noqa: E402

NB, NN = "\u00a0", "\u202f"
PFLICHT = os.environ.get("FEINSATZ_VERGLEICH") == "pflicht"
FEHLER = []


def soll(name, bedingung, info=""):
    if not bedingung:
        FEHLER.append(f"{name}: {info}")


def lauf(*befehl, **mehr):
    return subprocess.run([str(x) for x in befehl], cwd=WURZEL, capture_output=True, text=True, **mehr)


def py(skript, *args):
    return lauf(sys.executable, WURZEL / "wirksamkeit" / skript, *args)


def urteile():
    """Original, richtig, Werkzeug → Urteile je Stelle und Zahl unnötiger Eingriffe"""
    for name, o, r, w, stellen, unnoetig in [
        ("behoben", "10kg Mehl", f"10{NN}kg Mehl", f"10{NN}kg Mehl", ["behoben"], 0),
        ("übersehen", "10kg Mehl", f"10{NN}kg Mehl", "10kg Mehl", ["uebersehen"], 0),
        ("anders", "10kg Mehl", f"10{NN}kg Mehl", f"10{NB}kg Mehl", ["anders"], 0),
        ("unnötig", "ein Haus", "ein Haus", f"ein{NB}Haus", [], 1),
        ("richtig bleibt", "ein Haus", "ein Haus", "ein Haus", [], 0),
        ("je Anführungszeichen", '"Ja"', "„Ja“", "„Ja\"", ["behoben", "uebersehen"], 0),
        ("getrennte Stellen", "10kg und 5kg", f"10{NN}kg und 5{NN}kg", f"10kg und 5{NN}kg", ["uebersehen", "behoben"], 0),
    ]:
        u, zuviel = m.vergleiche(o, r, w)
        da = [x.urteil for x in u]
        soll(f"Urteil {name}", da == stellen and len(zuviel) == unnoetig, (da, zuviel))


def ablage(d: Path):
    gut = {"art": "korpus", "titel": "t", "quelle": "q", "lizenz": "CC0-1.0", "nachweis": "n", "sprache": "de",
           "original": "o.txt", "richtig": "r.txt", "korrektur": {"wer": "x", "am": "2027-01-15", "hilfsmittel": "keine"}}

    def laden(aendern, richtig=f"10{NN}kg Mehl\n"):
        ordner = Path(tempfile.mkdtemp(dir=d))
        (ordner / "o.txt").write_text("10kg Mehl\n", encoding="utf-8")
        (ordner / "r.txt").write_text(richtig, encoding="utf-8")
        (ordner / "text.json").write_text(json.dumps({**gut, **aendern}), encoding="utf-8")
        try:
            return m.laden(ordner)
        except SystemExit as e:
            return str(e)
    soll("gute Ablage", isinstance(laden({}), m.Text), laden({}))
    for name, aendern, richtig in [
        ("Lizenz unklar", {"lizenz": "unbekannt"}, None), ("ohne Nachweis", {"nachweis": ""}, None),
        ("Korpus mit Sprachmodell", {"korrektur": {**gut["korrektur"], "hilfsmittel": "Sprachmodell"}}, None),
        ("andere Zeilenzahl", {}, f"10{NN}kg\nMehl\n"), ("Stelle nicht da", {"stellen": [{"text": "fehlt", "offen": "x"}]}, None),
    ]:
        da = laden(aendern, richtig) if richtig else laden(aendern)
        soll(f"abgelehnt: {name}", isinstance(da, str), da)


def prueflinge():
    texte = m.alle_texte([])
    soll("fünf Prüflinge", len(texte) >= 5, len(texte))
    for t in texte:
        for h in (False, True):
            neu = m.Satz(None, t.sprache).reparieren(t.original, t.format, heuristisch=h)[0]
            soll(f"{t.id}: Geschütztes bleibt", not m.geschuetzt_beruehrt(t, neu), m.geschuetzt_beruehrt(t, neu))
        if t.art == "pruefling":
            wer = t.angaben["korrektur"]["wer"]
            soll(f"{t.id}: gekennzeichnet", "nicht unabhängig" in wer, wer)
    edition = next(t for t in texte if t.id == "edition")
    soll("Schaden in der Edition fällt auf", m.geschuetzt_beruehrt(edition, edition.original.replace("10kr", f"10{NN}kr")))
    r = py("messen.py")
    soll("Bericht ohne Quote", r.returncode == 0 and "Kein Mass für die Wirksamkeit" in r.stdout and "%" not in r.stdout, r.stdout + r.stderr)
    soll("--pruefen", py("messen.py", "--pruefen").returncode == 0)


def versionswechsel(d: Path):
    r = py("versionswechsel.py", "--alt", WURZEL)
    soll("gleiche Fassung", r.returncode == 0 and "0 Differenzen" in r.stdout, r.stdout + r.stderr)
    # Nachgestellter Schaden: Die neue Fassung ersetzt nach dem Satz auch Ausgenommenes
    neu = d / "neu"
    shutil.copytree(WURZEL / "feinsatz", neu / "feinsatz", ignore=shutil.ignore_patterns("__pycache__"))
    with open(neu / "feinsatz/satz.py", "a", encoding="utf-8") as f:
        f.write('\n_alt = Satz.reparieren\ndef _neu(self, *a, **k):\n    t, n = _alt(self, *a, **k)\n'
                '    return t.replace("10kr", "10 kr"), n\nSatz.reparieren = _neu\n')
    r = py("versionswechsel.py", "--alt", WURZEL, "--neu", neu)
    soll("Schaden macht rot", r.returncode == 1 and "Geschütztes geändert" in r.stdout and "edition/original" in r.stdout, r.stdout + r.stderr)
    r = py("versionswechsel.py", "--alt", neu, "--neu", WURZEL)
    soll("alter Schaden behoben: grün", r.returncode == 0 and "0 Differenzen" not in r.stdout, r.stdout + r.stderr)


def antwortdatei(vor, nach, von=1000, bogen="A"):
    """vor, nach: (Treffer von 8, Fehlalarme von 4)"""
    def test(bogen, treffer, alarm, von):
        a = [{"regel": "X", "satz": i, "fund": True, "tipp": 1 if i < treffer else None, "richtig": i < treffer} for i in range(8)]
        a += [{"regel": "X", "satz": i, "fund": False, "tipp": 0 if i < alarm else None, "richtig": i >= alarm} for i in range(4)]
        return {"bogen": bogen, "reihe": [], "antworten": a, "von": von, "bis": von + 100, "geloest": 5, "version": "1"}
    return {"spiel": "setzerlehre", "version": "1", "stufen": {}, "geloest": 5,
            "test": {"vor": test(bogen, *vor, von), "nach": test("B" if bogen == "A" else "A", *nach, von + 864e5)}}


def lernen_(d: Path):
    faelle = {"a": antwortdatei((3, 2), (6, 1)), "a-nochmals": antwortdatei((3, 2), (6, 1)), "b": antwortdatei((5, 0), (4, 1), 2000, "B"),
              "halb": {**antwortdatei((3, 2), (6, 1)), "test": {"vor": antwortdatei((3, 2), (6, 1))["test"]["vor"]}}, "fremd": {"x": 1}}
    dateien = []
    for name, inhalt in faelle.items():
        dateien.append(d / f"{name}.json")
        dateien[-1].write_text(json.dumps(inhalt), encoding="utf-8")
    da, weg = lernen.lesen(dateien)
    soll("zwei zählen, drei nicht", [p["datei"] for p in da] == ["a.json", "b.json"] and len(weg) == 3, (da, weg))
    soll("Treffer und Fehlalarme", (da[0]["vor"]["treffer"], da[0]["nach"]["treffer"], da[0]["vor"]["fehlalarm"], da[0]["nach"]["fehlalarm"]) == (3, 6, 2, 1), da[0])
    r = py("lernen.py", *dateien)
    zeilen = [" ".join(z.split()) for z in r.stdout.splitlines()]
    soll("Reihenfolge getrennt", "A dann B 1 Vortest 3/8 0 5 2/4" in zeilen and "B dann A 1 Vortest 5/8 0 3 0/4" in zeilen, r.stdout + r.stderr)
    soll("kleine Zahl ausgewiesen", "zu wenige" in r.stdout and "Schnitt" not in r.stdout and "%" not in r.stdout, r.stdout)
    viele = []
    for i in range(lernen.WENIGE):
        viele.append(d / f"v{i}.json")
        viele[-1].write_text(json.dumps(antwortdatei((3, 1), (4 + i % 2, 1), 5000 + i)), encoding="utf-8")
    r = py("lernen.py", *viele)
    soll("Mittel ab genug Personen", "Schnitt +1.5" in r.stdout and "zu wenige" not in r.stdout, r.stdout + r.stderr)


def stand_(d: Path):
    (d / "feinsatz.json").write_text('{"sprache": "de"}', encoding="utf-8")
    (d / "a.md").write_text("Es braucht 10kg Mehl.\n\nEs braucht 20kg Mehl. <!-- feinsatz: aus -->\n\n`5kg`\n", encoding="utf-8")
    ci = json.dumps({"workflow_runs": [
        {"status": "completed", "conclusion": "success", "run_started_at": "2026-12-01T10:00:00Z", "updated_at": f"2026-12-01T10:00:{s}Z"} for s in (20, 40, 30)
    ] + [{"status": "in_progress", "conclusion": None, "run_started_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T11:00:00Z"}]})
    r = subprocess.run([sys.executable, "-m", "feinsatz", "stand", "--json", "--ci", "-"], cwd=d, input=ci, capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(WURZEL)})
    try:
        z = json.loads(r.stdout)
    except ValueError:
        return soll("stand", False, r.stdout + r.stderr)
    soll("stand zählt", (z["funde"], z["automatisch"], z["ausgenommen"]) == (1, 1, 1), z)
    soll("stand je 1000", z["je_1000"] == round(1000 / z["zeichen"], 2) and 40 <= z["zeichen"] <= 50, z)
    soll("CI-Dauer", (z["ci_laeufe"], z["ci_dauer_s"]) == (3, 30), z)
    r = subprocess.run([sys.executable, "-m", "feinsatz", "stand", "--ci", "-"], cwd=d, input="nichts", capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(WURZEL)})
    soll("CI unlesbar: Exit 2", r.returncode == 2 and "Traceback" not in r.stderr, r.stderr)


def vergleich():
    r = py("messen.py", "--werkzeug", "alle")
    if r.returncode and not PFLICHT:
        return print("Vergleich übersprungen: typopo oder smartypants fehlt")
    soll("Vergleich", r.returncode == 0 and "typopo, 2 Texte" in r.stdout and "smartypants, 4 Texte" in r.stdout, r.stdout + r.stderr)


# Feste Breite, eigene Umbrüche der Spalte: Was gezählt werden muss, steht fest
SEITE = """<!doctype html><html lang="de"><meta charset="utf-8"><style>
body {{ margin: 0; font: 16px/1.4 monospace }} p {{ width: {breite}ch; margin: 0 0 1em }}</style><main><p>{text}</p></main></html>"""


def satzbild(d: Path):
    #          Cliffhanger: ‹und› ragt über die nächste Zeile hinaus
    faelle = {"klippe": (20, "Wir sehen heute und Donauschiffe Regenschirme", "cliffhanger"),
              "stapel": (12, "alle Vögel alle Fische alle Käfer ja", "stapel"),
              "nase": (20, "Donaudampfer Schreibtischlampe Donaudampfer Regenschirme Bücherregale", "nasen")}

    def einer(name):
        breite, text, art = faelle[name]
        o = d / name
        o.mkdir()
        (o / "a.html").write_text(SEITE.format(breite=breite, text=text), encoding="utf-8")
        return art, lauf("node", "wirksamkeit/satzbild.mjs", o, "--json")
    with ThreadPoolExecutor() as p:
        laeufe = list(p.map(einer, faelle))
    for art, r in laeufe:
        if r.returncode == 3 and not PFLICHT:
            return print("Satzbild übersprungen: playwright-core fehlt")
        try:
            breiten = json.loads(r.stdout)["breiten"]
        except ValueError:
            soll(f"Satzbild {art}", False, r.stdout + r.stderr)
            continue
        soll(f"Satzbild zählt {art}", len(breiten) == 3 and all(b["ohne"][art] == 1 for b in breiten), breiten[0])
    ziel = d / "paare"
    r = lauf("node", "wirksamkeit/satzbild.mjs", "--paare", ziel)
    if not (ziel / "schluessel.json").exists():
        return soll("Paare", False, r.stdout + r.stderr)
    schluessel = json.loads((ziel / "schluessel.json").read_text(encoding="utf-8"))
    bogen = {x.name for x in (ziel / "bogen").iterdir()}
    soll("Bogen vollständig, ohne Schlüssel", schluessel["paare"] and bogen == {"index.html"} | {f"{p['paar']}-{s}.png" for p in schluessel["paare"] for s in "ab"}, bogen)
    soll("Bogen verrät nichts", "umbruch" not in (ziel / "bogen/index.html").read_text(encoding="utf-8").lower())


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        def ordner(name):
            o = Path(t) / name
            o.mkdir()
            return o
        urteile()
        ablage(ordner("ablage"))
        teile = [prueflinge, vergleich, lambda: versionswechsel(ordner("version")), lambda: lernen_(ordner("lernen")),
                 lambda: stand_(ordner("stand")), lambda: satzbild(ordner("satzbild"))]
        with ThreadPoolExecutor() as p:
            for f in [p.submit(x) for x in teile]:
                f.result()
    for f in FEHLER:
        print("FEHLER", f)
    print("Wirksamkeit: " + ("Gerüst, Versionswechsel, Setzerlehre und stand stimmen" if not FEHLER else f"{len(FEHLER)} Fehler"))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
