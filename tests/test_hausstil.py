#!/usr/bin/env python3
"""Hausstil:  python3 tests/test_hausstil.py

Jede Kombination von Antworten ergibt ein Profil nach profil.schema.json; der
Standard ergibt ein leeres. Jede Wahl, die der Prüfer kennt, ändert die
Satzprobe oder ihre Stufe, und was sie setzt, ist danach ohne Fund. Dazu
`feinsatz profil`: schreiben, eintragen, erneuern, Fehlerfälle.
"""
import itertools
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from feinsatz import hausstil as hs  # noqa: E402
from feinsatz.satz import Profil, Satz  # noqa: E402

try:
    import jsonschema
except ImportError:
    jsonschema = None

FEHLER = []
KOPF = {"$schema", "id", "titel", "version", "regeln"}


def soll(name, bedingung, info=""):
    if not bedingung:
        FEHLER.append(f"{name}: {info}")


def feinsatz(*args, cwd):
    env = dict(os.environ, PYTHONPATH=str(WURZEL), NO_COLOR="1", GITHUB_ACTIONS="")
    r = subprocess.run([sys.executable, "-m", "feinsatz", *args], cwd=cwd, env=env,
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout, r.stderr


def lesen(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# ------------------------------------------------------------ Profile
schema = lesen(WURZEL / "feinsatz" / "regeln" / "profil.schema.json")
pruefer = jsonschema.Draft202012Validator(schema) if jsonschema else None
zahl = 0
for sp in hs.SPRACHEN:
    soll(f"{sp}: Standard ist leer", set(hs.profil(sp)) == KOPF, hs.profil(sp))
    for wahl in itertools.product(*([w["id"] for w in f["wahl"]] for f in hs.FRAGEN)):
        d = hs.profil(sp, dict(zip((f["id"] for f in hs.FRAGEN), wahl)), "Haus")
        zahl += 1
        if pruefer:
            for e in pruefer.iter_errors(d):
                soll(f"Schema {sp} {wahl}", False, e.message)

# ------------------------------------------------------------ Wirkung
for sp in hs.SPRACHEN:
    for f in hs.FRAGEN:
        for w in f["wahl"]:
            name = f"{sp} {f['id']}={w['id']}"
            x = hs.wirkung(f["id"], w["id"], sp)
            if w["id"] == f["standard"][sp]:
                soll(f"{name}: Standard ändert nichts", x["bisher"] == x["neu"] and not x["beispiele"], x)
                continue
            soll(f"{name}: wirkt", x["bisher"] != x["neu"] or x.get("lage", {}).get("bisher") != x.get("lage", {}).get("neu"), x)
            if "probe" in f and not f.get("stufe"):
                satz = Satz(Profil.aus_daten(hs.profil(sp, {f["id"]: w["id"]})), sp)
                rest = [(g.rule, g.auto) for g in satz.pruefen(x["neu"], "txt") if g.stufe != "meldung"]
                soll(f"{name}: neue Fassung ohne Fund", not rest, rest)
                soll(f"{name}: beständig", satz.reparieren(x["neu"], "txt", heuristisch=True)[0] == x["neu"], x["neu"])
    # ‹je Folge› prüft niemand: gebunden oder frei, beides bleibt stehen
    for fassung in (w["fassung"] for w in hs.frage("je")["wahl"]):
        satz = Satz(None, sp)
        soll(f"{sp}: ‹je› bleibt", satz.reparieren(fassung, "txt", heuristisch=True)[0] == fassung
             and not satz.pruefen(fassung, "txt"), fassung)
soll("Tor H macht Vorschläge rot", "rot" in hs.wirkung("tor", "vorschlaege", "de")["lage"]["neu"])
for titel, soll_id in (("Müller & Söhne", "mueller-soehne"), ("Édition Zoé", "edition-zoe"), ("  ", "hausstil"), ("Größe 1", "groesse-1")):
    soll(f"Kennung {titel!r}", hs.kennung(titel) == soll_id, hs.kennung(titel))

# ------------------------------------------------------------ Kommandozeile
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    code, aus, err = feinsatz("profil", cwd=t)
    soll("ohne Terminal und Antwort: Exit 2", code == 2 and "--fragen" in err, (code, err))
    soll("nichts geschrieben", not list(t.iterdir()))
    for falsch in ("nix=1", "uhrzeit=drei", "uhrzeit"):
        code, _, err = feinsatz("profil", "--antwort", falsch, cwd=t)
        soll(f"--antwort {falsch}: Exit 2", code == 2 and "Traceback" not in err and err, err)
    code, _, err = feinsatz("profil", "--sprache", "en", "--antwort", "tor=sicher", cwd=t)
    soll("Englisch: Exit 2", code == 2 and "de-CH" in err, err)
    code, aus, _ = feinsatz("profil", "--fragen", "--json", "--sprache", "de-CH", cwd=t)
    soll("--fragen --json", code == 0 and [f["id"] for f in json.loads(aus)] == [f["id"] for f in hs.FRAGEN], aus[:200])

    (t / "feinsatz.json").write_text('{"sprache": "de-CH"}\n', encoding="utf-8")
    code, aus, err = feinsatz("profil", "--titel", "Haus Süd", "--antwort", "uhrzeit=doppelpunkt", "--antwort", "namen=nie", cwd=t)
    p = t / "typo-profil.json"
    soll("schreibt", code == 0 and p.exists(), (code, err))
    d = lesen(p)
    soll("Profil", d["id"] == "haus-sued" and d["sprachen"]["de-CH"]["uhrzeit"] == "doppelpunkt" and d["version"] == "1.0.0", d)
    soll("eingetragen", lesen(t / "feinsatz.json").get("profil") == "typo-profil.json")
    (t / "a.md").write_text("Beginn um 19:30\u202fUhr mit J.R.R. Tolkien.\n", encoding="utf-8")
    code, aus, _ = feinsatz("check", "--hinweise", "a.md", cwd=t)
    soll("check rechnet damit", code == 0 and "ZE08" not in aus and "SZ09" not in aus, aus)

    vorher = p.read_bytes()
    code, _, err = feinsatz("profil", "--antwort", "tor=vorschlaege", cwd=t)
    soll("vorhandene Datei bleibt", code == 2 and p.read_bytes() == vorher, err)
    d["nie_melden"].append({"regel": "AZ01", "stelle": "^x$", "grund": "von Hand"})
    d["entscheide"] = [{"id": "gendern", "text": "Doppelpunkt"}]
    d["sprachen"]["en"] = {"als": "en-GB", "grund": "Haus"}
    p.write_text(json.dumps(d), encoding="utf-8")
    code, _, err = feinsatz("profil", "--ueberschreiben", "--antwort", "tor=vorschlaege", cwd=t)
    n = lesen(p)
    soll("erneuert", code == 0 and n["tor"] == "H" and n["version"] == "1.1.0" and n["titel"] == "Haus Süd" and n["id"] == "haus-sued", (err, n))
    soll("von Hand bleibt", n["nie_melden"] == [d["nie_melden"][-1]] and n["entscheide"] == d["entscheide"]
         and n["sprachen"] == {"en": d["sprachen"]["en"]}, n)
    if pruefer:
        soll("erneuert nach Schema", pruefer.is_valid(n), n)
    feinsatz("profil", "--ueberschreiben", "--antwort", "tor=vorschlaege", cwd=t)
    soll("ohne Änderung keine neue Fassung", lesen(p) == n, lesen(p))

for f in FEHLER:
    print("FEHLER", f)
print(f"Hausstil: {zahl} Kombinationen" + ("" if pruefer else " (ohne jsonschema: Schema nicht geprüft)") + ", "
      + ("alle bestanden" if not FEHLER else f"{len(FEHLER)} Fehler"))
sys.exit(1 if FEHLER else 0)
