#!/usr/bin/env python3
"""Die Regeldatei prüft sich selbst:  python3 tests/test_regeln.py

1. Schema: regeln.json gegen regeln.schema.json (JSON Schema 2020-12), wenn
   das Paket jsonschema da ist; sonst nur die Querbezüge.
2. Querbezüge: jede Prüfung gehört zu einer Regel, jede Regel, die als
   prüfbar gilt, nennt Prüfungen, die es gibt: im Kern oder, für die
   Familie MA, im Satzbild (browser/satzbild.mjs), dort mit derselben Stufe.
3. Beispiele sind Tests: ‹falsch› muss einen Fund der Regel liefern und,
   wo der Prüfer repariert, genau ‹richtig› ergeben; ‹richtig› darf keinen
   Fund dieser Regel liefern.
"""
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, ".."))
from feinsatz.kern import Checker, REGELN, REGELN_PFAD, vis  # noqa: E402

SCHEMA = os.path.join(os.path.dirname(REGELN_PFAD), "regeln.schema.json")
SATZBILD = os.path.join(HIER, "..", "browser", "satzbild.mjs")
UMBRUCH = os.path.join(HIER, "..", "browser", "umbruch.js")


def satzbild_stufen():
    """Regel-IDs und Stufen, die das Satzbild meldet (const REGELN = { MA01: ['Zeilenmass', 'F'], …})."""
    with open(SATZBILD, encoding="utf-8") as f:
        quelle = f.read()
    block = re.search(r"const REGELN = \{(.*?)\n\}", quelle, re.S).group(1)
    return dict(re.findall(r"\b([A-Z]{2}\d{2}): \['[^']*', '([FWH])'\]", block))


def satzbild_ids():
    return set(satzbild_stufen())


def schema():
    try:
        import jsonschema
    except ImportError:
        print("Schema: übersprungen (pip install jsonschema)")
        return 0
    with open(SCHEMA, encoding="utf-8") as f:
        s = json.load(f)
    jsonschema.Draft202012Validator.check_schema(s)
    fehler = list(jsonschema.Draft202012Validator(s, format_checker=jsonschema.FormatChecker()).iter_errors(REGELN))
    for e in fehler[:20]:
        print(f"SCHEMA {e.json_path}: {e.message[:200]}")
    return len(fehler)


def bezuege():
    fehler = []
    ids = [r["id"] for r in REGELN["regeln"]]
    if len(ids) != len(set(ids)):
        fehler.append("IDs doppelt")
    familien = {f["id"] for f in REGELN["familien"]}
    geprueft = {p["regel"] for p in REGELN["pruefungen"]}
    for p in REGELN["pruefungen"]:
        if p["regel"] not in ids:
            fehler.append(f"Prüfung {p['nr']} nennt unbekannte Regel {p['regel']}")
    stufen = satzbild_stufen()
    im_satzbild = set(stufen)
    for r in REGELN["regeln"]:
        if r["familie"] not in familien:
            fehler.append(f"{r['id']}: Familie {r['familie']} fehlt")
        satzbild = r.get("pruefer") == "satzbild"
        for g in r["geprueft_von"]:
            if satzbild and g not in im_satzbild:
                fehler.append(f"{r['id']}: geprüft von {g}, aber das Satzbild kennt {g} nicht")
            if satzbild and g in stufen and stufen[g] != r["schwere"]:
                fehler.append(f"{r['id']}: Stufe {r['schwere']}, im Satzbild {stufen[g]}")
            if not satzbild and g not in geprueft:
                fehler.append(f"{r['id']}: geprüft von {g}, aber keine Prüfung {g}")
        for b in r["beleg"]:
            if b["quelle"] not in REGELN["quellen"]:
                fehler.append(f"{r['id']}: Quelle {b['quelle']} fehlt")
    # jede Prüfung ist im Lexikon einer Regel zugeordnet
    zugeordnet = {g for r in REGELN["regeln"] for g in r["geprueft_von"]}
    for g in sorted(geprueft - zugeordnet):
        fehler.append(f"Prüfung {g} ist keiner Regel als geprueft_von zugeordnet")
    for g in sorted(im_satzbild - zugeordnet):
        fehler.append(f"Satzbild meldet {g}, aber keine Regel nennt es in geprueft_von")
    # umbruch.js trägt die kleinen Wörter selbst (läuft ohne Regeldatei): gleich wie listen
    with open(UMBRUCH, encoding="utf-8") as f:
        klein = dict(re.findall(r"^\s+([a-z]{2}): '([^']*)'", re.search(r"const KLEIN = \{(.*?)\n  \}", f.read(), re.S).group(1), re.M))
    listen = {k[len("kleine_woerter_"):]: v for k, v in REGELN["listen"].items() if k.startswith("kleine_woerter_")}
    if set(klein) != set(listen):
        fehler.append(f"umbruch.js kennt {sorted(klein)}, die Regeldatei {sorted(listen)}")
    for sp in set(klein) & set(listen):
        if klein[sp].split() != listen[sp]:
            fehler.append(f"umbruch.js: kleine Wörter ({sp}) weichen von listen.kleine_woerter_{sp} ab")
    if [p["nr"] for p in REGELN["pruefungen"]] != list(range(1, len(REGELN["pruefungen"]) + 1)):
        fehler.append("Prüfungen nicht lückenlos nummeriert")
    for f in fehler:
        print("BEZUG", f)
    return len(fehler)


def beispiele():
    fehler = n = 0
    for r in REGELN["regeln"]:
        if r["pruefbar"] == "nein" or r.get("pruefer") == "satzbild":
            continue
        ids = set(r["geprueft_von"])
        for b in r["beispiele"]:
            fmt = b.get("format", "txt")
            if "falsch" in b:
                n += 1
                ck = Checker(b["sprache"], fmt, "nnbsp", "auto", ["A", "H"])
                aus = ck.run(b["falsch"])
                funde = [f for f in ck.findings if f.rule in ids]
                repariert = any(f.fixed for f in funde)
                if not funde:
                    fehler += 1
                    print(f"FEHLT  {r['id']} [{b['sprache']}] {vis(b['falsch'])!r}: kein Fund von {sorted(ids)}")
                elif repariert and "richtig" in b and aus != b["richtig"]:
                    fehler += 1
                    print(f"FALSCH {r['id']} [{b['sprache']}] {vis(b['falsch'])!r}\n"
                          f"   erwartet {vis(b['richtig'])!r}\n   erhalten {vis(aus)!r}")
            if "richtig" in b:
                n += 1
                ck = Checker(b["sprache"], fmt, "nnbsp", "auto", [])
                ck.run(b["richtig"])
                funde = [f for f in ck.findings if f.rule in ids]
                if funde:
                    fehler += 1
                    print(f"ALARM  {r['id']} [{b['sprache']}] {vis(b['richtig'])!r}: "
                          + "; ".join(f"{f.rule} {f.message}" for f in funde))
    print(f"Beispiele: {n - fehler}/{n} bestanden")
    return fehler


def profil(pfad):
    """Ein Profil (z. B. tools/feinsatz-haus.json): Schema und bekannte Regel-IDs."""
    with open(pfad, encoding="utf-8") as f:
        d = json.load(f)
    fehler = []
    try:
        import jsonschema
        with open(os.path.join(os.path.dirname(REGELN_PFAD), "profil.schema.json"), encoding="utf-8") as f:
            s = json.load(f)
        fehler += [f"SCHEMA {e.json_path}: {e.message[:200]}" for e in jsonschema.Draft202012Validator(s).iter_errors(d)]
    except ImportError:
        print("Schema: übersprungen (pip install jsonschema)")
    ids = {r["id"] for r in REGELN["regeln"]}
    genannt = (d.get("aus", {}).get("regeln", []) + d.get("aus_in_skripten", {}).get("regeln", [])
               + [n["regel"] for n in d.get("nie_melden", [])]
               + [i for sp in d.get("sprachen", {}).values() for i in sp.get("ohne", [])])
    fehler += [f"Profil nennt unbekannte Regel {i}" for i in genannt if i not in ids]
    for f in fehler:
        print(f)
    print(f"Profil {d['id']}: {'gültig' if not fehler else 'FEHLER'}")
    return 1 if fehler else 0


def run():
    if "--profil" in sys.argv:
        return profil(sys.argv[sys.argv.index("--profil") + 1])
    fehler = schema() + bezuege() + beispiele()
    regeln = REGELN["regeln"]
    print(f"Regeldatei {REGELN['version']}: {len(regeln)} Regeln, {len(REGELN['pruefungen'])} Prüfungen, "
          f"prüfbar ja {sum(r['pruefbar'] == 'ja' for r in regeln)}, "
          f"teilweise {sum(r['pruefbar'] == 'teilweise' for r in regeln)}, "
          f"nein {sum(r['pruefbar'] == 'nein' for r in regeln)}")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(run())
