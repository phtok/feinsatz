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
4. Katalog gleich Prüfer: weicht die Stufe der Prüfungen von ‹reparierbar›
   ab, sagt die Regel in ‹heute›, was der Prüfer tut (nie hochstufen, nur um
   gleichzuziehen).
5. Einzeln schaltbar: Jede Regel-ID wirkt allein. Wer sie abwählt, bekommt
   für ihr Beispiel weder Fund noch Korrektur; wo das nur mit einer anderen
   zusammen geht, nennt die Regel sie in ‹nur_mit›.
6. Genug zum Üben: Jede Regel, die der Kern prüft, hat mindestens drei
   falsche und drei richtige Fassungen. Regeln ohne Stufe (ZA04) sagen, was
   unberührt bleibt; dort gibt es nur Richtiges.
"""
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, ".."))
from feinsatz.kern import Checker, REGELN, REGELN_PFAD, regel_ids, vis  # noqa: E402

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
    geprueft = set().union(*(regel_ids(p) for p in REGELN["pruefungen"]))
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
        umbruch = f.read()
    klein = dict(re.findall(r"^\s+([a-z]{2}): '([^']*)'", re.search(r"const KLEIN = \{(.*?)\n  \}", umbruch, re.S).group(1), re.M))
    # ein Mass für die Nase (MA16): Satzbild, umbruch.js und Regeltext
    with open(SATZBILD, encoding="utf-8") as f:
        nase = re.search(r"const NASE = ([\d.]+)", f.read()).group(1)
    schwelle = re.search(r"const SCHWELLE = ([\d.]+)", umbruch).group(1)
    ma16 = next(r for r in REGELN["regeln"] if r["id"] == "MA16")
    if nase != schwelle or f"{float(nase) * 100:g} %".replace(".", ",") not in ma16["messung"].replace("\u202f", " "):
        fehler.append(f"MA16: Satzbild {nase}, umbruch.js {schwelle}, Regeltext {ma16['messung']!r}")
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


def genug():
    """Mindestens drei falsche und drei richtige Fassungen je Regel, die der Kern prüft."""
    fehler = []
    for r in REGELN["regeln"]:
        if r["pruefbar"] == "nein" or r.get("pruefer") == "satzbild":
            continue
        for art in ("falsch", "richtig"):
            n = len({(b["sprache"], b[art]) for b in r["beispiele"] if art in b})
            if n < 3 and not (art == "falsch" and r["schwere"] is None):
                fehler.append(f"{r['id']}: {n} ‹{art}›, mindestens 3")
    for f in fehler:
        print("GENUG", f)
    return len(fehler)


def katalog():
    """B05: ‹reparierbar› ist die Empfehlung, ‹heute› der Prüfer; jede Abweichung ist ausgewiesen."""
    fehler = []
    for r in REGELN["regeln"]:
        g = set(r["geprueft_von"])
        if not g or r.get("pruefer") == "satzbild":
            if "heute" in r:
                fehler.append(f"{r['id']}: ‹heute› ohne Prüfung im Kern")
            continue
        stufen = {p["auto"] for p in REGELN["pruefungen"] if regel_ids(p) & g}
        heute = r.get("heute")
        if stufen == {r["reparierbar"]}:
            if heute and set(heute["auto"]) != stufen:
                fehler.append(f"{r['id']}: ‹heute› {heute['auto']}, der Prüfer {sorted(stufen)}")
            continue
        if not heute:
            fehler.append(f"{r['id']}: reparierbar {r['reparierbar']}, der Prüfer {sorted(stufen)}; ‹heute› fehlt")
        elif not set(heute["auto"]) <= stufen:
            fehler.append(f"{r['id']}: ‹heute› {heute['auto']}, der Prüfer kann nur {sorted(stufen)}")
        elif len(heute["auto"]) > 1 and not heute.get("bedingung"):
            fehler.append(f"{r['id']}: ‹heute› {heute['auto']} ohne Bedingung")
    for f in fehler:
        print("KATALOG", f)
    return len(fehler)


def einzeln():
    """B06: Abwählen einer ID nimmt Fund und Korrektur ihres Beispiels weg, und nur diese."""
    fehler = []
    for r in REGELN["regeln"]:
        if r["pruefbar"] == "nein" or r.get("pruefer") == "satzbild":
            continue
        allein = True
        for b in r["beispiele"]:
            if "falsch" not in b:
                continue
            fmt = b.get("format", "txt")
            for aus in ({r["id"]}, {r["id"], *r.get("nur_mit", [])}):
                ck = Checker(b["sprache"], fmt, "nnbsp", "auto", ["A", "H"], skip=aus)
                neu = ck.run(b["falsch"])
                wirkt = any(f.rule == r["id"] for f in ck.findings) or ("richtig" in b and neu == b["richtig"])
                if not wirkt:
                    break
                if aus == {r["id"]}:
                    allein = False
                if aus != {r["id"]} or not r.get("nur_mit"):
                    fehler.append(f"{r['id']} [{b['sprache']}] {vis(b['falsch'])!r}: abgewählt ({', '.join(sorted(aus))}) "
                                  f"und doch {vis(neu)!r}")
                    break
        if allein and r.get("nur_mit"):
            fehler.append(f"{r['id']}: wirkt allein, ‹nur_mit› {r['nur_mit']} ist überflüssig")
        # die Gegenprobe: eine abgewählte ID nimmt anderen Regeln nichts weg
        for b in r["beispiele"][:1]:
            if "falsch" not in b:
                continue
            fmt = b.get("format", "txt")
            ck = Checker(b["sprache"], fmt, "nnbsp", "auto", [])
            ck.run(b["falsch"])
            alle = sorted((f.rule, f.anfang, f.ende) for f in ck.findings)
            for x in {f.rule for f in ck.findings}:
                ck2 = Checker(b["sprache"], fmt, "nnbsp", "auto", [], skip={x})
                ck2.run(b["falsch"])
                rest = sorted((f.rule, f.anfang, f.ende) for f in ck2.findings)
                if rest != [t for t in alle if t[0] != x]:
                    fehler.append(f"{x} abgewählt in {vis(b['falsch'])!r}: andere Funde ändern sich")
    for f in sorted(set(fehler)):
        print("EINZELN", f)
    return len(set(fehler))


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
    fehler = schema() + bezuege() + beispiele() + genug() + katalog() + einzeln()
    regeln = REGELN["regeln"]
    print(f"Regeldatei {REGELN['version']}: {len(regeln)} Regeln, {len(REGELN['pruefungen'])} Prüfungen, "
          f"prüfbar ja {sum(r['pruefbar'] == 'ja' for r in regeln)}, "
          f"teilweise {sum(r['pruefbar'] == 'teilweise' for r in regeln)}, "
          f"nein {sum(r['pruefbar'] == 'nein' for r in regeln)}")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(run())
