#!/usr/bin/env python3
"""Setzerlehre: mehrere setzerlehre-test.json zusammenfassen.

    python3 wirksamkeit/lernen.py antworten/*.json
    python3 wirksamkeit/lernen.py --json antworten/*.json

Die Dateien laden die Spielenden selbst herunter und geben sie weiter; die
Seite sendet nichts. Je Test acht Sätze mit einem Fehler und vier ohne:

  Treffer      Fehler da, die richtige Stelle angetippt
  daneben      Fehler da, eine andere Stelle angetippt
  übersehen    Fehler da, ‹Stimmt so›
  Fehlalarm    kein Fehler, trotzdem eine Stelle angetippt

Vor- und Nachtest haben verschiedene Sätze. Darum getrennt nach der
Reihenfolge der Bögen: Ist ein Bogen leichter, zeigt sich das hier und nicht
als Lernerfolg. Ohne Kontrollgruppe belegt auch ein Zuwachs keine Wirkung.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

WENIGE = 20     # darunter nur Zahlen, keine Mittelwerte


def zaehlen(test: dict) -> dict:
    a = test["antworten"]
    mit, ohne = [x for x in a if x["fund"]], [x for x in a if not x["fund"]]
    return {"saetze": len(mit), "treffer": sum(x["richtig"] for x in mit),
            "daneben": sum(not x["richtig"] and x["tipp"] is not None for x in mit),
            "uebersehen": sum(x["tipp"] is None for x in mit),
            "kontrollen": len(ohne), "fehlalarm": sum(x["tipp"] is not None for x in ohne)}


def lesen(dateien):
    """(Personen mit beiden Tests, [(Datei, warum nicht)])."""
    da, weg, gesehen = [], [], {}
    for datei in map(Path, dateien):
        try:
            d = json.loads(datei.read_text(encoding="utf-8"))
            if d["spiel"] != "setzerlehre":
                raise KeyError
            t = d["test"]
            fertig = all((t.get(w) or {}).get("bis") for w in ("vor", "nach"))
            if not fertig:
                weg.append((datei.name, "Vor- oder Nachtest fehlt"))
                continue
            p = {"datei": datei.name, "folge": f"{t['vor']['bogen']} dann {t['nach']['bogen']}",
                 "tage": (t["nach"]["von"] - t["vor"]["bis"]) / 864e5, "geloest": t["nach"]["geloest"],
                 "versionen": sorted({t["vor"]["version"], t["nach"]["version"]}),
                 "vor": zaehlen(t["vor"]), "nach": zaehlen(t["nach"])}
            wer = (t["vor"]["von"], t["vor"]["bis"], json.dumps(t["vor"]["antworten"]))
        except (ValueError, KeyError, TypeError, AttributeError):
            weg.append((datei.name, "keine Antwortdatei der Setzerlehre"))
            continue
        if wer in gesehen:
            weg.append((datei.name, f"dieselbe Person wie {gesehen[wer]}"))
            continue
        gesehen[wer] = datei.name
        da.append(p)
    return da, weg


def summe(personen, wann, was):
    return sum(p[wann][was] for p in personen)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dateien", nargs="+")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    da, weg = lesen(a.dateien)
    if a.json:
        print(json.dumps({"personen": da, "nicht_gezaehlt": weg}, ensure_ascii=False, indent=1))
        return 0
    n = len(da)
    print(f"{n} {'Person' if n == 1 else 'Personen'} mit Vor- und Nachtest" + (
        f": zu wenige für eine Aussage, darum nur Zahlen (Mittelwerte ab {WENIGE})" if n < WENIGE else ""))
    for name, grund in weg:
        print(f"  nicht gezählt: {name}, {grund}")
    if not n:
        return 0
    gruppen = [("alle", da)] + [(f, [p for p in da if p["folge"] == f]) for f in ("A dann B", "B dann A")]
    print(f"\n{'Bögen':<9} {'Personen':>8}  {'Test':<8} {'Treffer':>9} {'daneben':>8} {'übersehen':>10} {'Fehlalarm':>10}")
    for name, g in gruppen:
        for wann, titel in (("vor", "Vortest"), ("nach", "Nachtest")):
            if g:
                s = {k: summe(g, wann, k) for k in g[0][wann]}
                kopf = (name, len(g)) if wann == "vor" else ("", "")
                treffer, alarm = f"{s['treffer']}/{s['saetze']}", f"{s['fehlalarm']}/{s['kontrollen']}"
                print(f"{kopf[0]:<9} {kopf[1]:>8}  {titel:<8} {treffer:>9} {s['daneben']:>8} {s['uebersehen']:>10} {alarm:>10}")
        if g and len(g) >= WENIGE:
            for was, titel in (("treffer", "Treffer"), ("fehlalarm", "Fehlalarm")):
                d = [p["nach"][was] - p["vor"][was] for p in g]
                print(f"{'':<9} {'':>8}  {titel} je Person im Schnitt {statistics.mean(d):+.1f}, Streuung {statistics.stdev(d):.1f}")
    mehr, gleich, weniger = (sum(1 for p in da if (p["nach"]["treffer"] > p["vor"]["treffer"]) - (p["nach"]["treffer"] < p["vor"]["treffer"]) == s)
                             for s in (1, 0, -1))
    print(f"\nTreffer im Nachtest: bei {mehr} mehr, bei {gleich} gleich viele, bei {weniger} weniger")
    print(f"Zwischen den Tests: {min(p['tage'] for p in da):.1f} bis {max(p['tage'] for p in da):.1f} Tage, "
          f"{min(p['geloest'] for p in da)} bis {max(p['geloest'] for p in da)} gelöste Aufgaben")
    fassungen = sorted({v for p in da for v in p["versionen"]})
    if len(fassungen) > 1:
        print(f"Achtung, mehrere Fassungen des Tests: {', '.join(fassungen)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
