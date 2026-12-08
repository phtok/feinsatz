#!/usr/bin/env python3
"""typopo als zweite Messlatte (FEINSATZ.md Etappe 1, D-005).

    git clone --depth 1 https://github.com/surfinzap/typopo.git /tmp/typopo
    python3 tests/typopo_abgleich.py /tmp/typopo [--beispiele 6]

Liest die Testfälle von typopo (MIT) statisch aus den Testdateien, ohne
fremden Code auszuführen: Einträge der Form "ein": "aus" und `…${t.…}…`,
die Platzhalter mit den Werten aus src/locale/de-de.js bzw. de-ch.js.
Jeder Fall läuft durch unseren Prüfer (de bzw. de-CH, Reparatur A und H)
und wird eingeordnet. Ergebnis und Lesart: regeln/typopo-abgleich.md.
Kein Tor: typopo folgt teils anderen Konventionen (Haarspatium um den
Gedankenstrich in de-de, Initialen gebunden, US-Satzzeichen in Anführung).
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from feinsatz.kern import Checker, vis  # noqa: E402

H, NB, NN, SP = "\u200a", "\u00a0", "\u202f", " "
LOC = {
 "de-de": {"ooq": "„", "coq": "“", "oiq": "‚", "ciq": "‘", "apos": "’", "directSpeechIntro": ":",
           "spaceBeforeDash": H, "dash": "–", "spaceAfterDash": H, "abbrSpace": NB,
           "ordinalDateFirstSpace": NB, "ordinalDateSecondSpace": SP, "romanOrdinalIndicator": ".", "spaceBeforePercent": NN},
 "de-ch": {"ooq": "«", "coq": "»", "oiq": "‹", "ciq": "›", "apos": "’", "directSpeechIntro": ":",
           "spaceBeforeDash": NB, "dash": "–", "spaceAfterDash": SP, "abbrSpace": NB,
           "ordinalDateFirstSpace": "", "ordinalDateSecondSpace": "", "romanOrdinalIndicator": ".", "spaceBeforePercent": NN},
}
STR = r'(?:"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`)'
EINTRAG = re.compile(r'^\s*(' + STR + r'|\[' + STR + r'\])\s*:\s*(' + STR + r')\s*,?\s*(?://.*)?$', re.M)


def unesc(s):
    def f(m):
        e = m.group(1)
        if e.startswith("u{"):
            return chr(int(e[2:-1], 16))
        if e.startswith("u") and len(e) == 5:
            return chr(int(e[1:], 16))
        return {"n": "\n", "t": "\t", "r": "\r"}.get(e, e)
    return re.sub(r'\\(u\{[0-9a-fA-F]+\}|u[0-9a-fA-F]{4}|.)', f, s)


def wert(roh, loc):
    roh = roh.strip()
    if roh.startswith("["):
        roh = roh[1:-1]
    inhalt = unesc(roh[1:-1])
    if roh[0] == "`":
        def f(m):
            if m.group(1) in LOC[loc]:
                return LOC[loc][m.group(1)]
            raise KeyError(m.group(0))
        inhalt = re.sub(r"\$\{t\.(\w+)\}", f, inhalt)
        if "${" in inhalt:
            raise KeyError("rest")
    return inhalt


def faelle(repo):
    aus = []
    for p in sorted((repo / "tests").rglob("*.test.js")):
        if "debug" in p.parts or p.name in ("idempotency.test.js", "performance.test.js"):
            continue
        src = p.read_text(encoding="utf-8")
        for m in EINTRAG.finditer(src):
            for loc in LOC:
                try:
                    ein, soll = wert(m.group(1), loc), wert(m.group(2), loc)
                except KeyError:
                    continue
                aus.append({"datei": str(p.relative_to(repo / "tests")), "loc": loc, "ein": ein, "soll": soll})
    return aus

def main():
    repo = Path(sys.argv[1])
    n_bsp = int(sys.argv[sys.argv.index("--beispiele") + 1]) if "--beispiele" in sys.argv else 0
    seen, F = set(), []
    for f in faelle(repo):
        if (f["loc"], f["ein"]) not in seen:
            seen.add((f["loc"], f["ein"]))
            F.append(f)
    NORM = str.maketrans({"\u202f": "\u00a0"})      # geschützt = geschützt (schmal ist Wahl)
    stat = collections.defaultdict(collections.Counter)
    bsp = collections.defaultdict(list)
    for f in F:
        ist = Checker("de-CH" if f["loc"] == "de-ch" else "de", "txt", "nnbsp", "auto", ["A", "H"]).run(f["ein"])
        if ist == f["soll"]:
            k = "gleich"
        elif ist.translate(NORM) == f["soll"].translate(NORM):
            k = "gleich bis auf schmal/breit"
        elif ist == f["ein"]:
            k = "nur typopo ändert"
        elif f["soll"] == f["ein"]:
            k = "nur wir ändern"
        else:
            k = "beide ändern, verschieden"
        stat[f["datei"]][k] += 1
        stat["GESAMT " + f["loc"]][k] += 1
        if not k.startswith("gleich"):
            bsp[(f["datei"], k)].append((f["loc"], vis(f["ein"]), vis(f["soll"]), vis(ist)))
    for k in sorted(stat):
        print(f"{k:<45} " + " · ".join(f"{a} {n}" for a, n in stat[k].most_common()))
    for (datei, k), v in sorted(bsp.items())[: 200 if n_bsp else 0]:
        print(f"\n## {datei} · {k}")
        for loc, ein, soll, ist in v[:n_bsp]:
            print(f"   [{loc}] {ein!r}  typopo {soll!r}  wir {ist!r}")


if __name__ == "__main__":
    main()
