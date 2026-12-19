#!/usr/bin/env python3
"""Das Satzbild prüft sich an zwei Seiten:  python3 tests/test_satzbild.py

tests/satzbild/falsch verletzt jede Regel der Familie MA (jede ID muss
gemeldet werden, --check endet rot), tests/satzbild/richtig keine, auch
keinen Hinweis (grün, ohne Meldung).
Braucht Node und playwright-core; fehlen sie, wird übersprungen, ausser
mit FEINSATZ_SATZBILD=pflicht (so im CI).
"""
import json
import os
import re
import shutil
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.join(HIER, "..")
SATZBILD = os.path.join(WURZEL, "browser", "satzbild.mjs")


def lauf(ordner):
    r = subprocess.run(["node", SATZBILD, os.path.join(HIER, "satzbild", ordner), "--check"],
                       capture_output=True, text=True, cwd=WURZEL)
    return r.returncode, r.stdout + r.stderr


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
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(run())
