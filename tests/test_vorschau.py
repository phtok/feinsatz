#!/usr/bin/env python3
"""Vorschau:  python3 tests/test_vorschau.py

Die Eingriffe, die die Seite zeigt, sind die der Kommandozeile: alle der Art A
angewandt ergeben Byte für Byte, was `feinsatz fix` schreibt; keine zwei davon
überschneiden sich; ein Anführungspaar ist ein Eingriff.
"""
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(WURZEL), str(WURZEL / "tests")]
from feinsatz import kern  # noqa: E402
from feinsatz.satz import Satz  # noqa: E402
from feinsatz.vorschau import anwenden, eingriffe  # noqa: E402
from test_schaden import FAELLE  # noqa: E402

NB, NN = "\u00a0", "\u202f"
FEHLER = []
START = 'Am 7. Mai um 19:30 Uhr beginnt "Faust" - Eintritt 25 CHF.'


def soll(name, bedingung, info=""):
    if not bedingung:
        FEHLER.append(f"{name}: {info}")


def wie_fix(name, text, sprache):
    liste = eingriffe(text, sprache)["eingriffe"]
    sicher = [e for e in liste if e["art"] == "A"]
    teile = sorted(t for e in sicher for t in e["teile"])
    soll(f"{name} überschneidungsfrei", all(x[1] <= y[0] and x[:2] != y[:2] for x, y in zip(teile, teile[1:])), teile)
    neu, soll_text = anwenden(text, sicher), Satz(None, sprache).reparieren(text, "md")[0]
    soll(f"{name} wie fix", neu == soll_text, f"{neu!r} statt {soll_text!r}")
    for e in liste:
        for a, b, ersatz in e["teile"]:
            soll(f"{name} Änderung", ersatz is None or text[a:b] != ersatz, e)
            soll(f"{name} M ohne Ersatz", (ersatz is None) == (e["art"] == "M"), e)


def main():
    zahl = 0
    for r in kern.REGELN["regeln"]:
        for b in r["beispiele"]:
            for k in ("falsch", "richtig"):
                if k in b:
                    wie_fix(f"{r['id']} {b[k]!r}", b[k], "de" if b["sprache"] == "*" else b["sprache"])
                    zahl += 1
    for name, sprache, fmt, ein, _ in FAELLE:
        if fmt == "md":
            wie_fix(name, ein, sprache)
            zahl += 1
    # Startbeispiel der Seite, in beiden Sprachen
    for sprache, soll_text in (
            ("de-CH", f"Am 7.{NB}Mai um 19.30{NN}Uhr beginnt «Faust»{NB}– Eintritt 25{NN}CHF."),
            ("de", f"Am 7.{NB}Mai um 19:30{NN}Uhr beginnt „Faust“{NB}– Eintritt 25{NN}CHF.")):
        liste = eingriffe(START, sprache)["eingriffe"]
        soll(f"Start {sprache}", anwenden(START, liste) == soll_text, repr(anwenden(START, liste)))
        paar = [e for e in liste if "AZ01" in e["regeln"]]
        soll(f"Start {sprache}: Paar ist ein Eingriff", len(paar) == 1 and len(paar[0]["teile"]) == 2, paar)
        ohne = anwenden(START, [e for e in liste if e not in paar])
        soll(f"Start {sprache}: Paar abgelehnt", ohne.count('"') == 2, repr(ohne))
        wie_fix(f"Start {sprache}", START, sprache)
    # Zwei Paare, je ein Eingriff; ein Zweifelsfall bleibt Vorschlag; Codepunkte jenseits der BMP
    liste = eingriffe('"A" und "B"', "de")["eingriffe"]
    soll("zwei Paare", [len(e["teile"]) for e in liste] == [2, 2], liste)
    liste = eingriffe("dauert 10-12 Uhr", "de")["eingriffe"]
    soll("Zweifelsfall", {e["art"] for e in liste if "ST03" in e["regeln"]} == {"H"}, liste)
    liste = eingriffe("🙂 10kg", "de")["eingriffe"]
    soll("Codepunkte", liste[0]["teile"] == [[4, 4, NN]], liste)
    soll("unbekannte Sprache", eingriffe('"Ciao"', "it")["nicht_unterstuetzt"] == ["it"])
    json.dumps(eingriffe(START, "de"))
    for f in FEHLER:
        print("FEHLER", f)
    print(f"Vorschau: {zahl} Texte, " + ("alle wie fix" if not FEHLER else f"{len(FEHLER)} Fehler"))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
