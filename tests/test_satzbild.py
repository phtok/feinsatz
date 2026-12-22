#!/usr/bin/env python3
"""Das Satzbild prüft sich an zwei Seiten:  python3 tests/test_satzbild.py

tests/satzbild/falsch verletzt jede Regel der Familie MA (jede ID muss
gemeldet werden, --check endet rot), tests/satzbild/richtig keine, auch
keinen Hinweis (grün, ohne Meldung). Dazu B07: MA01 heisst ‹geschätzt› und
misst dieselbe Zeile mit und ohne Inline-Auszeichnung gleich; übersprungene
Messungen (text-wrap) nennt der Bericht.
Braucht Node und playwright-core; fehlen sie, wird übersprungen, ausser
mit FEINSATZ_SATZBILD=pflicht (so im CI).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.join(HIER, "..")
SATZBILD = os.path.join(WURZEL, "browser", "satzbild.mjs")


def lauf(ordner, *mehr):
    r = subprocess.run(["node", SATZBILD, os.path.join(HIER, "satzbild", ordner), "--check", *mehr],
                       capture_output=True, text=True, cwd=WURZEL)
    return r.returncode, r.stdout + r.stderr


ZEILE = "Eine Zeile Lesetext mit genau so vielen Zeichen, dass sie über das Mass hinaus läuft, weit."
AUSZEICHNUNG = f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><style>
body {{ font: 16px/1.5 serif; margin: 0 24px; }} p {{ width: 60em; text-wrap: pretty; }}
h2 {{ text-wrap: balance; width: 6em; }}</style></head><body>
<p class="ohne">{ZEILE}</p>
<p class="mit">{ZEILE.replace("so vielen", "<em>so vielen</em>").replace("Mass", "<a href='#'>Mass</a>")}</p>
<h2>Ein Titel mit mehreren Wörtern</h2>
<p>Ein Absatz mit sechs oder mehr Wörtern, der umbricht und umbricht und umbricht weiter.</p>
</body></html>"""


def auszeichnung():
    """B07: dieselbe Zeile, einmal mit <em> und <a>, ergibt dieselbe geschätzte Zeichenzahl."""
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(AUSZEICHNUNG)
        r = subprocess.run(["node", SATZBILD, d, "--max", "60", "--ohne", "MA03,MA05,MA09,MA11"],
                           capture_output=True, text=True, cwd=WURZEL)
        aus = r.stdout + r.stderr
    weit = dict(re.findall(r"\[weit\]\s+MA01 F Zeilenmass\s+p\.(ohne|mit): geschätzt (\d+) Zeichen", aus))
    fehler = 0
    if set(weit) != {"ohne", "mit"} or abs(int(weit["ohne"]) - int(weit["mit"])) > 1:
        fehler += 1
        print(f"MA01 mit und ohne Auszeichnung: erwartet gleich, erhalten {weit}\n{aus}")
    if not re.search(r"übersprungen.*MA02 in 1 Titel \(text-wrap: balance\)", aus):
        fehler += 1
        print("übersprungene Messung nicht genannt\n" + aus)
    return fehler


def profil():
    """Der Hausstil im Satzbild: max gilt, Schalter gehen vor, ‹an: false› misst nicht."""
    fehler = 0
    with tempfile.TemporaryDirectory() as d:
        def mit(satzbild, *mehr):
            p = os.path.join(d, "p.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"id": "x", "titel": "x", "regeln": "1.6.0", "satzbild": satzbild}, f)
            return lauf("richtig", "--ohne", "MA02,MA05,MA11", "--profil", p, *mehr)
        for name, (code, aus), soll, wort in (
                ("max 30", mit({"max": 30, "grund": "x"}), 1, "MA01"),
                ("Schalter vor Profil", mit({"max": 30, "grund": "x"}, "--max", "75"), 0, ""),
                ("nicht messen", mit({"an": False, "grund": "x"}), 0, "Profil")):
            if code != soll or wort not in aus:
                fehler += 1
                print(f"--profil, {name}: Exit {code} statt {soll}\n{aus}")
    return fehler


def run():
    pflicht = os.environ.get("FEINSATZ_SATZBILD") == "pflicht"
    if not shutil.which("node"):
        print("Satzbild: übersprungen (kein Node)")
        return 1 if pflicht else 0
    code, aus = lauf("richtig")
    if code == 2 and "playwright-core" in aus:
        print("Satzbild: übersprungen (npm i playwright-core)")
        return 1 if pflicht else 0
    fehler = 0
    if code != 0 or re.search(r"\]\s+MA\d\d ", aus):
        fehler += 1
        print("richtig: erwartet kein Fund und kein Hinweis\n" + aus)
    with open(os.path.join(WURZEL, "feinsatz", "regeln", "regeln.json"), encoding="utf-8") as f:
        ids = sorted(r["id"] for r in json.load(f)["regeln"] if r.get("pruefer") == "satzbild")
    code, aus = lauf("falsch")
    gefunden = set(re.findall(r"\]\s+(MA\d\d) ", aus))
    if code != 1:
        fehler += 1
        print(f"falsch: erwartet Exit 1, erhalten {code}")
    for i in ids:
        if i not in gefunden:
            fehler += 1
            print(f"falsch: {i} nicht gemeldet")
    print(f"Satzbild: {len(ids) - len(set(ids) - gefunden)}/{len(ids)} Regeln gemeldet, richtig ohne Fund"
          if not fehler else aus)
    fehler += auszeichnung()
    fehler += profil()
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(run())
