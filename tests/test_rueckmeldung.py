#!/usr/bin/env python3
"""Rückmeldung:  python3 tests/test_rueckmeldung.py

`feinsatz melden` baut aus einem Fund einen Link, der zu den Formularen in
.github/ISSUE_TEMPLATE passt, und trägt den Text nur mit --stelle hinein.
`feinsatz ausnahme` schreibt einen Eintrag in nie_melden, der genau diesen
Fund nimmt und keinen anderen. Dazu JSON und die Fehlerfälle: keine Datei,
keine Zeile, kein Fund, mehrere Funde auf einer Zeile.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from feinsatz import __version__  # noqa: E402

FEHLER = []
VORLAGEN = WURZEL / ".github" / "ISSUE_TEMPLATE"


def soll(name, bedingung, info=""):
    if not bedingung:
        FEHLER.append(f"{name}: {info}")


def feinsatz(*args, cwd):
    env = dict(os.environ, PYTHONPATH=str(WURZEL), NO_COLOR="1", GITHUB_ACTIONS="")
    r = subprocess.run([sys.executable, "-m", "feinsatz", *args], cwd=cwd, env=env,
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout, r.stderr


def felder(url):
    q = parse_qs(urlparse(url).query)
    return {k: v[0] for k, v in q.items()}


def ids(vorlage):
    return set(re.findall(r"^\s+id: (\w[\w-]*)$", (VORLAGEN / vorlage).read_text(encoding="utf-8"), re.M))


def link_aus(stdout):
    return next(z for z in stdout.splitlines() if z.startswith("https://"))


TEXT = 'Er kam mit 10kg Mehl, z.B. "hier".\nOhne Fund.\nNoch "dort".\n'

# ------------------------------------------------------------ Formulare
for name in ["fehlalarm.yml", "fund-fehlt.yml", "eingriff.yml", "regelwunsch.yml", "beleg.yml"]:
    f = VORLAGEN / name
    soll(f"Formular {name}", f.is_file())
    if f.is_file():
        t = f.read_text(encoding="utf-8")
        soll(f"{name}: Regel-ID und Sprache", {"regel", "sprache"} <= ids(name), ids(name))
        soll(f"{name}: falsch und richtig", {"falsch", "richtig"} <= ids(name), ids(name))
        soll(f"{name}: Label", re.search(r"^labels: \[[\w-]+\]$", t, re.M) is not None)

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "text.md").write_text(TEXT, encoding="utf-8")

    # -------------------------------------------------------- melden
    code, aus, err = feinsatz("melden", "text.md:1:12", cwd=d)
    soll("melden: ein Fund, Exit 0", code == 0, err)
    url = link_aus(aus) if code == 0 else ""
    f = felder(url)
    soll("melden: Formular Fehlalarm", url.startswith("https://github.com/phtok/feinsatz/issues/new?")
         and f.get("template") == "fehlalarm.yml", url)
    soll("melden: Regel, Sprache, Version", f.get("regel") == "ZE01" and f.get("sprache") == "de"
         and f.get("version") == __version__, f)
    soll("melden: ohne --stelle kein Text", "10kg" not in url and "Mehl" not in url
         and "richtig" not in f and "falsch" not in f, url)
    soll("melden: Felder gibt es im Formular", set(f) - {"template", "title"} <= ids("fehlalarm.yml"), f)
    soll("melden: sendet nichts, sagt es", "Gesendet wird nichts" in aus, aus)

    code, aus, err = feinsatz("melden", "text.md:1:12", "--stelle", cwd=d)
    f = felder(link_aus(aus))
    soll("melden --stelle: richtig ist die Stelle", f.get("richtig") == "10kg", f)
    soll("melden --stelle: falsch ist der Ersatz in echten Zeichen", f.get("falsch") == "10\u202fkg", f)

    code, aus, err = feinsatz("melden", "text.md:1:12", "--art", "eingriff", "--stelle", cwd=d)
    f = felder(link_aus(aus))
    soll("melden --art eingriff", f.get("template") == "eingriff.yml" and f.get("vorher") == "10kg"
         and f.get("format") == "md", f)
    soll("eingriff: Felder gibt es im Formular", set(f) - {"template", "title"} <= ids("eingriff.yml"), f)

    code, aus, err = feinsatz("melden", "text.md:1:12", "--json", cwd=d)
    j = json.loads(aus)
    soll("melden --json: Link und Fund", code == 0 and j["link"].startswith("https://")
         and j["fund"]["regel"] == "ZE01" and j["fund"]["zeile"] == 1 and j["fund"]["spalte"] == 12
         and j["fund"]["ersatz"] == "10\u202fkg", j)

    # -------------------------------------------------------- Fehlerfälle
    code, aus, err = feinsatz("melden", "fehlt.md:1", cwd=d)
    soll("keine Datei: Exit 2", code == 2 and "nicht gefunden" in err, err)
    code, aus, err = feinsatz("melden", "text.md", cwd=d)
    soll("keine Zeile: Exit 2", code == 2 and "<datei>:<zeile>" in err, err)
    code, aus, err = feinsatz("melden", "text.md:99", cwd=d)
    soll("Zeile gibt es nicht: Exit 2", code == 2 and "Zeile gibt es nicht" in err, err)
    code, aus, err = feinsatz("melden", "text.md:2", cwd=d)
    soll("kein Fund: Exit 2", code == 2 and "kein Fund" in err, err)
    code, aus, err = feinsatz("melden", "text.md:1", "--regel", "SZ01", cwd=d)
    soll("kein Fund dieser Regel: Exit 2", code == 2 and "kein Fund für SZ01" in err, err)
    (d / "bild.png").write_bytes(b"\x89PNG")
    code, aus, err = feinsatz("melden", "bild.png:1", cwd=d)
    soll("Format unbekannt: Exit 2", code == 2 and "Format unbekannt" in err, err)

    code, aus, err = feinsatz("melden", "text.md:1", cwd=d)
    soll("mehrere Funde: Exit 2, alle gelistet", code == 2 and "4 Funde" in err
         and all(r in err for r in ("ZE01", "AB01", "AZ01")) and "text.md:1:12" in err, err)
    code, aus, err = feinsatz("melden", "text.md:1", "--json", cwd=d)
    j = json.loads(aus)
    soll("mehrere Funde --json", code == 2 and "fehler" in j and len(j["funde"]) == 4
         and {x["regel"] for x in j["funde"]} == {"ZE01", "AB01", "AZ01"}, j)
    code, aus, err = feinsatz("melden", "text.md:1", "--regel", "ab01", cwd=d)
    soll("--regel wählt aus (auch klein)", code == 0 and felder(link_aus(aus)).get("regel") == "AB01", err)
    code, aus, err = feinsatz("melden", "text.md:1", "--regel", "AZ01", cwd=d)
    soll("--regel mit zwei Funden: weiter mehrere", code == 2 and "2 Funde" in err, err)
    code, aus, err = feinsatz("ausnahme", "text.md:1", "--grund", "x", cwd=d)
    soll("ausnahme bei mehreren Funden schreibt nichts", code == 2 and not (d / "feinsatz.json").exists(), err)

    # -------------------------------------------------------- ausnahme
    code, aus, err = feinsatz("ausnahme", "text.md:1:12", cwd=d)
    soll("ausnahme ohne Grund: Exit 2, nichts geschrieben", code == 2 and "Grund" in err
         and not (d / "feinsatz.json").exists(), err + aus)
    code, aus, err = feinsatz("ausnahme", "text.md:1:12", "--grund", "Rezepttitel", cwd=d)
    soll("ausnahme: eine Zeile genügt", code == 0 and "eingetragen: ZE01" in aus, err + aus)
    soll("ausnahme bietet melden an", "feinsatz melden text.md:1:12" in aus, aus)
    k = json.loads((d / "feinsatz.json").read_text(encoding="utf-8"))
    nie = k.get("profil", {}).get("nie_melden", [])
    soll("ausnahme: Eintrag im Profil", nie == [{"regel": "ZE01", "stelle": "^10kg$", "grund": "Rezepttitel"}], k)
    try:
        import jsonschema
        schema = json.loads((WURZEL / "feinsatz/regeln/profil.schema.json").read_text(encoding="utf-8"))
        jsonschema.validate(k["profil"], schema)
    except ImportError:
        pass
    except Exception as e:  # noqa: BLE001
        soll("ausnahme: Profil nach Schema", False, e)

    code, aus, err = feinsatz("check", "--alle", "--json", "text.md", cwd=d)
    regeln = [x["regel"] for x in json.loads(aus)]
    soll("nach ausnahme: Fund weg, die anderen bleiben", "ZE01" not in regeln and "AB01" in regeln
         and regeln.count("AZ01") == 4, regeln)
    code, aus, err = feinsatz("ausnahme", "text.md:1:12", "--grund", "noch einmal", cwd=d)
    k = json.loads((d / "feinsatz.json").read_text(encoding="utf-8"))
    soll("ausnahme zweimal: ein Eintrag", "schon eingetragen" in aus and len(k["profil"]["nie_melden"]) == 1, aus)
    code, aus, err = feinsatz("melden", "text.md:1:12", cwd=d)
    soll("melden geht auch nach ausnahme", code == 0 and felder(link_aus(aus)).get("regel") == "ZE01", err)

    # kurze Stelle: mit Umfeld, das andere " bleibt gemeldet
    code, aus, err = feinsatz("ausnahme", "text.md:3:6", "--grund", "Zoll", "--json", cwd=d)
    j = json.loads(aus)
    soll("ausnahme --json", code == 0 and j["neu"] and j["eintrag"]["regel"] == "AZ01"
         and j["link"].startswith("https://") and j["fund"]["zeile"] == 3, j)
    soll("kurze Stelle mit Umfeld", j["eintrag"].get("stelle") == '^"$' and "umfeld" in j["eintrag"], j)
    code, aus, err = feinsatz("check", "--alle", "--json", "text.md", cwd=d)
    orte = [(x["regel"], x["zeile"], x["spalte"]) for x in json.loads(aus)]
    soll("kurze Stelle: nur diese ausgenommen", ("AZ01", 3, 6) not in orte and ("AZ01", 3, 11) in orte
         and ("AZ01", 1, 28) in orte, orte)

    # --meldung, unsichtbare Zeichen lesbar im JSON
    (d / "zwei.md").write_text("Etwa z.\u00a0B. hier.\n", encoding="utf-8")
    code, aus, err = feinsatz("ausnahme", "zwei.md:1", "--grund", "Hausstil",
                              "--meldung", "https://github.com/phtok/feinsatz/issues/7", cwd=d)
    roh = (d / "feinsatz.json").read_text(encoding="utf-8")
    k = json.loads(roh)
    letzter = k["profil"]["nie_melden"][-1]
    soll("--meldung vermerkt", letzter.get("meldung") == "https://github.com/phtok/feinsatz/issues/7"
         and letzter["regel"] == "AB02", letzter)
    soll("mit Meldung: kein Angebot mehr", "feinsatz melden" not in aus, aus)
    soll("unsichtbare Zeichen als \\u-Folge", "\\u00a0" in roh and "\u00a0" not in roh, roh)
    soll("Stelle mit Punkt maskiert", letzter.get("stelle") == "^z\\.\u00a0B\\.$", letzter)

    # HTML: die Ausnahme trifft auch dort
    (d / "s.html").write_text('<html lang="de"><p>Mit <em>10kg</em> und z.B. mehr.</p></html>\n', encoding="utf-8")
    code, aus, err = feinsatz("ausnahme", "s.html:1", "--regel", "ZE01", "--grund", "Produkt", cwd=d)
    code, aus, err = feinsatz("check", "--alle", "--json", "s.html", cwd=d)
    regeln = [x["regel"] for x in json.loads(aus)]
    soll("HTML: ausgenommen", "ZE01" not in regeln and "AB01" in regeln, regeln)

# Profil als eigene Datei: der Eintrag landet dort, feinsatz.json bleibt
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "text.md").write_text(TEXT, encoding="utf-8")
    profil = {"id": "haus", "titel": "Haus", "regeln": "1.5.0", "aus": {"regeln": ["SZ09"], "grund": "Namen"}}
    (d / "haus.json").write_text(json.dumps(profil), encoding="utf-8")
    vorher = json.dumps({"sprache": "de", "profil": "haus.json"})
    (d / "feinsatz.json").write_text(vorher, encoding="utf-8")
    code, aus, err = feinsatz("ausnahme", "text.md:1:12", "--grund", "Titel", cwd=d)
    p = json.loads((d / "haus.json").read_text(encoding="utf-8"))
    soll("Profil als Datei: dort eingetragen", code == 0 and p["nie_melden"][0]["regel"] == "ZE01"
         and p["aus"]["regeln"] == ["SZ09"], p)
    soll("Profil als Datei: feinsatz.json unverändert",
         (d / "feinsatz.json").read_text(encoding="utf-8") == vorher)
    (d / "anders.json").write_text(json.dumps(profil), encoding="utf-8")
    code, aus, err = feinsatz("ausnahme", "text.md:1:23", "--grund", "x", "--profil", "anders.json", cwd=d)
    p = json.loads((d / "anders.json").read_text(encoding="utf-8"))
    soll("--profil: dort eingetragen", code == 0 and p["nie_melden"][0]["regel"] == "AB01", p)

if FEHLER:
    print("\n".join(FEHLER))
    print(f"\n{len(FEHLER)} Fehler")
    sys.exit(1)
print("Rückmeldung: melden und ausnahme grün")
