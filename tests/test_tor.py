#!/usr/bin/env python3
"""Das Prüfkriterium der Etappe 2:  python3 tests/test_tor.py

Ein leeres Projekt läuft mit einer Zeile Einrichtung durchs Tor, ein
eingebauter Verstoss macht es rot, die Korrektur grün. Dazu: Profil,
HTML-Reparatur Byte für Byte, Ausnahmen.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from feinsatz.satz import Profil, Satz  # noqa: E402

FEHLER = []


def feinsatz(*args, cwd):
    env = dict(os.environ, PYTHONPATH=str(WURZEL), NO_COLOR="1", GITHUB_ACTIONS="")
    r = subprocess.run([sys.executable, "-m", "feinsatz", *args], cwd=cwd, env=env,
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def soll(name, bedingung, info=""):
    if not bedingung:
        FEHLER.append(f"{name}: {info}")


def kriterium(mit_git):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        if mit_git:
            subprocess.run(["git", "init", "-q"], cwd=d, check=True)
        code, aus = feinsatz("init", cwd=d)                        # die eine Zeile
        soll("init", code == 0 and (d / "feinsatz.json").exists()
             and (d / ".github/workflows/feinsatz.yml").exists(), aus)
        code, aus = feinsatz("check", cwd=d)
        soll("leer grün", code == 0, aus)
        (d / "README.md").write_text("# Probe\n\nZum Beispiel z.B. 10kg Mehl.\n", encoding="utf-8")
        (d / "seite.html").write_text('<html lang="de-CH"><p>Er sagte - leise - nein.</p>'
                                      '<code>z.B.</code></html>\n', encoding="utf-8")
        code, aus = feinsatz("check", cwd=d)
        soll("Verstoss rot", code == 1 and "AB01" in aus and "ZE01" in aus and "ST01" in aus, aus)
        code, aus = feinsatz("fix", cwd=d)
        soll("fix", code == 0, aus)
        code, aus = feinsatz("check", cwd=d)
        soll("nach fix grün", code == 0, aus)
        md = (d / "README.md").read_text(encoding="utf-8")
        soll("md repariert", "z. B. 10 kg" in md, repr(md))
        html = (d / "seite.html").read_text(encoding="utf-8")
        soll("html repariert", "Er sagte&nbsp;– leise&nbsp;– nein." in html and "<code>z.B.</code>" in html, html)
        # node_modules und .gitignore bleiben draussen
        (d / "node_modules").mkdir()
        (d / "node_modules/x.md").write_text("z.B.\n", encoding="utf-8")
        code, aus = feinsatz("check", cwd=d)
        soll("node_modules ignoriert", code == 0, aus)


def profil_und_ausnahmen():
    p = Profil.aus_daten({"id": "t", "titel": "t", "regeln": "1.1.0",
                          "aus": {"regeln": ["ZE01"], "grund": "t"},
                          "nie_melden": [{"regel": "AB01", "stelle": "u\\.a\\.", "grund": "t"}]})
    s = Satz(p, "de")
    funde = [f.rule for f in s.pruefen("z.B. 10kg, u.a. mehr", "md")]
    soll("Profil aus", "ZE01" not in funde, funde)
    soll("Profil nie_melden", funde.count("AB01") == 1, funde)
    neu, _ = s.reparieren("z.B. 10kg, u.a. mehr", "md")
    soll("Plombe hält", neu == "z. B. 10kg, u.a. mehr", repr(neu))
    s = Satz(None, "de")
    html = '<p data-feinsatz="aus">z.B.</p>\n<p>z.B. <!-- feinsatz: aus --></p>\n<p>&nbsp;z.B.</p>'
    funde = s.pruefen(html, "html")
    soll("Ausnahmen", [f.line for f in funde] == [3], [(f.line, f.rule) for f in funde])
    neu, n = s.reparieren(html, "html")
    soll("HTML Byte für Byte", neu == html.replace("&nbsp;z.B.", "&nbsp;z.&#8239;B."), neu)
    # Sprache aus <html lang>
    funde = s.pruefen('<html lang="fr"><p>Quoi ?</p></html>', "html")
    soll("fr aus lang", not [f for f in funde if f.rule == "LZ02"], [(f.rule, f.found) for f in funde])


def regel_und_json():
    with tempfile.TemporaryDirectory() as d:
        code, aus = feinsatz("regel", "st01", cwd=d)
        soll("regel", code == 0 and "ST01" in aus, aus)
        Path(d, "a.md").write_text("Text - Text\n", encoding="utf-8")
        code, aus = feinsatz("check", "--json", "a.md", cwd=d)
        soll("json", code == 1 and json.loads(aus)[0]["regel"] == "ST01", aus)


def fix_macht_gruen():
    """Ein Hinweis neben einem Torfund darf dessen Reparatur nicht verdecken (ST03 ‹10-12› neben ZE01 ‹12 Uhr›)."""
    satz = Satz()
    for text in ["dauert 10-12 Uhr lang.\n", 'Er kommt 10-12 Uhr - "leider".\n']:
        neu, _ = satz.reparieren(text, "md")
        rest = [f.rule for f in satz.pruefen(neu, "md") if f.stufe == "tor"]
        soll(f"fix → grün: {text!r}", not rest and "12\u202fUhr" in neu and "10-12" in neu, repr(neu) + str(rest))


if __name__ == "__main__":
    kriterium(mit_git=True)
    kriterium(mit_git=False)
    profil_und_ausnahmen()
    regel_und_json()
    fix_macht_gruen()
    for f in FEHLER:
        print("FEHLER", f)
    print(f"Tor: {'alle Proben bestanden' if not FEHLER else str(len(FEHLER)) + ' Fehler'}")
    sys.exit(1 if FEHLER else 0)
