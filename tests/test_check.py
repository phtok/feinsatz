#!/usr/bin/env python3
"""Regressionstests für feinsatz.kern:  python3 tests/test_check.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from feinsatz.kern import Checker  # noqa: E402

N, S = " ", " "

CASES = [
    # (sprache, eingabe, erwartete Ausgabe, heuristisch)
    ("de", "z.B. heute", f"z.{S}B. heute", False),
    ("de", "d. h. morgen", f"d.{S}h. morgen", False),
    ("de", "Er wiegt 10kg.", f"Er wiegt 10{S}kg.", False),
    ("de", "Plus 5% mehr", f"Plus 5{S}% mehr", False),
    ("de", "5%ige Lösung", "5%ige Lösung", False),
    ("de", "Es hat 20°C", f"Es hat 20{S}°C", False),
    ("de", "Winkel 90 °", "Winkel 90°", False),
    ("de", "nach §5 gilt", f"nach §{S}5 gilt", False),
    ("de", "am 7. Dezember", f"am 7.{N}Dezember", False),
    ("de", "Text - Text", f"Text{N}– Text", False),
    ("de", "Ein - und Ausgang", "Ein- und Ausgang", True),
    ("de", "von 10-12 Uhr", f"von 10 bis 12{S}Uhr", True),
    ("de", "Sprechstunde 10-12 Uhr", f"Sprechstunde 10–12{S}Uhr", True),
    ("de", "Mo-Fr offen", "Mo–Fr offen", False),
    ("de", 'Er sagte "Hallo".', "Er sagte „Hallo“.", False),
    ("de", "geht's", "geht’s", False),
    ("de", "Das ist “falsch”.", "Das ist „falsch“.", False),
    ("de", "Warte...", "Warte…", False),
    ("de", "Ende....", "Ende…", False),
    ("de", "usw..", "usw.", False),
    ("de", "zwei  Leer", "zwei Leer", False),
    ("de", "Wort !", "Wort!", False),
    ("de", "( innen )", "(innen)", False),
    ("de", "Kosten 49,- €", f"Kosten 49,–{S}€", False),
    ("de", "Nr. 5", f"Nr.{N}5", False),
    ("de", "1234567 Einwohner", f"1{S}234{S}567 Einwohner", True),
    ("de", "80331 München", "80331 München", True),
    ("de", "im Jahr 2026", "im Jahr 2026", True),
    ("de", "Format 20x30 cm", f"Format 20{S}×{S}30{S}cm", True),
    ("de", "Code `z.B. 10kg` bleibt", "Code `z.B. 10kg` bleibt", False),
    ("de", "https://a.de/x--y z.B.", f"https://a.de/x--y z.{S}B.", False),
    ("de", "Windows 11 und 3D", "Windows 11 und 3D", True),
    ("de", "2026-12-07", "2026-12-07", True),
    ("de-CH", 'Er sagte "Grüezi".', "Er sagte «Grüezi».", False),
    ("de-CH", "um 14:30 Uhr", f"um 14.30{S}Uhr", False),
    ("de-CH", "1'000'000 Fr.", f"1{S}000{S}000{S}Fr.", True),
    ("de", "von 1939–1945", "von 1939 bis 1945", True),
    ("de", "Es sind 4 500 Leute", "Es sind 4 500 Leute", False),
    ("de", f"Kosten 4{S}500", "Kosten 4500", True),
    ("de", "0,5‰-Grenze", "0,5‰-Grenze", False),
    ("fr", "Bonjour !", f"Bonjour{S}!", False),
    ("fr", "Note : ceci", f"Note{N}: ceci", False),
    ("en", 'He said "hi".', "He said “hi”.", False),
    ("en", "it costs 10% more", "it costs 10% more", False),
]


def run():
    fails = 0
    for lang, src, want, heur in CASES:
        fmt = "md"
        ck = Checker(lang, fmt, "nnbsp", "auto", ["A", "H"] if heur else ["A"])
        got = ck.run(src)
        if got != want:
            fails += 1
            vis = lambda s: s.replace(N, "⍽").replace(S, "⸱")
            print(f"FAIL [{lang}] {src!r}\n   erwartet {vis(want)!r}\n   erhalten {vis(got)!r}")
    print(f"{len(CASES) - fails}/{len(CASES)} Tests bestanden")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
