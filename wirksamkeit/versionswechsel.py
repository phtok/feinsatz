#!/usr/bin/env python3
"""Versionswechsel: Was setzt die neue Fassung anders als die zuletzt getaggte?

    python3 wirksamkeit/versionswechsel.py              # letztes Tag gegen diesen Checkout
    python3 wirksamkeit/versionswechsel.py --alt v0.9.0
    python3 wirksamkeit/versionswechsel.py --pflicht    # ohne Tag Exit 2 statt überspringen

Beide Fassungen setzen denselben Textbestand: die Prüflinge, den Korpus und
jedes Beispiel der Regeldatei. Jede Differenz steht im Bericht. Ändert die
neue Fassung etwas an geschütztem Inhalt (Code, Tags, Adressen, Ausnahmen,
was ein Text als ‹unversehrt› nennt), das die alte in Ruhe liess: Exit 1.
So läuft es im Workflow, bevor ein Tag gesetzt wird.
"""
import argparse
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parent
sys.path.insert(0, str(HIER))
import messen as m  # noqa: E402

# Läuft einmal mit der alten und einmal mit der neuen Fassung, je in eigenem Prozess
SETZEN = """
import json, sys
sys.path.insert(0, sys.argv[1])
from feinsatz import __version__
from feinsatz.satz import Satz
aus = []
for t in json.load(sys.stdin):
    satz = Satz(None, t["sprache"])
    aus.append([satz.reparieren(t["text"], t["format"], heuristisch=h)[0] for h in (False, True)])
json.dump({"version": __version__, "texte": aus}, sys.stdout)
"""


def bestand() -> list:
    """[{id, sprache, format, text, geprueft: Text oder None}]"""
    aus = []
    for t in m.alle_texte([]):
        for name in ("original", "richtig"):
            aus.append({"id": f"{t.id}/{name}", "sprache": t.sprache, "format": t.format, "text": getattr(t, name),
                        "unversehrt": t.unversehrt})
    regeln = json.loads((WURZEL / "feinsatz/regeln/regeln.json").read_text(encoding="utf-8"))["regeln"]
    for r in regeln:
        for i, b in enumerate(r["beispiele"]):
            for k in ("falsch", "richtig"):
                if k in b:
                    aus.append({"id": f"{r['id']} Beispiel {i + 1} {k}", "format": "txt", "text": b[k], "unversehrt": [],
                                "sprache": "de" if b["sprache"] == "*" else b["sprache"]})
    return aus


def setzen(ordner: Path, texte: list) -> dict:
    r = subprocess.run([sys.executable, "-c", SETZEN, str(ordner)], input=json.dumps(texte), text=True, capture_output=True,
                       cwd=ordner, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if r.returncode:
        raise SystemExit(f"Fassung in {ordner} läuft nicht:\n{r.stderr}")
    return json.loads(r.stdout)


def beruehrt(t: dict, neu: str) -> set:
    text = type("T", (), {"original": t["text"], "format": t["format"], "unversehrt": t["unversehrt"]})
    return set(m.geschuetzt_beruehrt(text, neu))


def vergleich(alt: Path, neu: Path) -> int:
    texte = bestand()
    a, b = setzen(alt, texte), setzen(neu, texte)
    print(f"/feinsatz {a['version']} gegen {b['version']}, {len(texte)} Texte")
    anders = rot = 0
    for t, x, y in zip(texte, a["texte"], b["texte"]):
        for stufe, vorher, nachher in zip(("fix", "fix --heuristisch"), x, y):
            # Der Vorschlag wiederholt, was fix schon zeigt
            if vorher != nachher and not (stufe != "fix" and x[0] != y[0]):
                anders += 1
                print(f"· {t['id']}, {stufe}")
                for u, v, ersatz in m.stuecke(vorher, nachher):
                    print(f"    Zeile {vorher.count(chr(10), 0, u) + 1}: {m.vis(vorher[max(0, u - 12):u])}"
                          f"[{m.vis(vorher[u:v])}→{m.vis(ersatz)}]{m.vis(vorher[v:v + 12])}")
            for zeile, war, ist in sorted(beruehrt(t, nachher) - beruehrt(t, vorher)):
                rot += 1
                print(f"✗ {t['id']}, {stufe}: Geschütztes geändert, Zeile {zeile}: [{war}] → [{ist}]")
                if os.environ.get("GITHUB_ACTIONS") == "true":
                    print(f"::error title=Geschütztes geändert::{t['id']}, Zeile {zeile}: [{war}] → [{ist}]")
    print(f"{anders} Differenzen" if anders != 1 else "1 Differenz", end=", ")
    print(f"{rot} an geschütztem Inhalt" if rot else "keine an geschütztem Inhalt")
    return 1 if rot else 0


def letztes_tag():
    r = subprocess.run(["git", "tag", "-l", "v*.*.*", "--sort=-v:refname"], cwd=WURZEL, capture_output=True, text=True)
    return next(iter(r.stdout.split()), None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alt", help="Tag, Commit oder Ordner mit feinsatz/; sonst das letzte Tag")
    ap.add_argument("--neu", type=Path, default=WURZEL, help="Ordner mit feinsatz/; sonst dieser Checkout")
    ap.add_argument("--pflicht", action="store_true", help="ohne Tag Exit 2")
    a = ap.parse_args()
    alt = a.alt or letztes_tag()
    if not alt:
        print("kein Tag da (git fetch --tags): nichts verglichen")
        return 2 if a.pflicht else 0
    if (Path(alt) / "feinsatz").is_dir():
        return vergleich(Path(alt).resolve(), a.neu.resolve())
    archiv = subprocess.run(["git", "archive", alt, "feinsatz"], cwd=WURZEL, capture_output=True)
    if archiv.returncode:
        raise SystemExit(archiv.stderr.decode())
    with tempfile.TemporaryDirectory() as d:
        tarfile.open(fileobj=io.BytesIO(archiv.stdout)).extractall(d)
        return vergleich(Path(d), a.neu.resolve())


if __name__ == "__main__":
    sys.exit(main())
