#!/usr/bin/env python3
"""Lexikon aus der Regeldatei: schreibt LEXIKON.md neu.

    feinsatz lexikon            # schreiben
    feinsatz lexikon --pruefen  # Exit 1, wenn die Datei veraltet ist

Die Markdown-Datei ist Erzeugnis, nicht Quelle: Änderungen gehören in
regeln/regeln.json. Dabei bekommt auch der Abschnitt ‹Regeln› im README
seine Zahlen (feinsatz.zahlen).
"""
import json
import sys
from pathlib import Path

try:
    from . import zahlen as zl
except ImportError:                       # als Skript gestartet
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from feinsatz import zahlen as zl

HIER = Path(__file__).resolve().parent / "regeln"
ZIEL = HIER.parent.parent / "LEXIKON.md"
README = HIER.parent.parent / "README.md"
VIS = {"\u00a0": "⍽", "\u202f": "⸱", "\u2009": "ˑ", "\u200a": "ǀ", "\u2060": "⁀", "\u200c": "‸", "\u200b": "␣₀",
       "\t": "⇥"}
ART = {"P": "", "S": " [S]", "Z": " [Z]"}


def vis(s):
    s = "".join(VIS.get(c, c) for c in s).replace("\n", "⏎")
    return s.replace("|", "\\|")


def code(s):
    return "`" + vis(s).replace(" ", "␣") + "`"


def zelle(s):
    return (s or "–").replace("|", "\\|").replace("\n", " ")


def beispiele(r):
    teile = []
    for b in r["beispiele"]:
        land = "" if b["sprache"] in ("de", "*") else f" ({b['sprache']})"
        if "falsch" in b and "richtig" in b:
            teile.append(f"{code(b['falsch'])} → {code(b['richtig'])}{land}")
        elif "falsch" in b:
            teile.append(f"{code(b['falsch'])} falsch{land}")
        else:
            teile.append(f"{code(b['richtig'])} richtig{land}")
    return "; ".join(teile) or "–"


def belege(r, quellen):
    if not r["beleg"]:
        return "unbelegt"
    return "; ".join(f"{b['quelle']}{(' ' + b['stelle']) if b['stelle'] else ''}{ART[b['art']]}" for b in r["beleg"])


def pruefer(r):
    if r["pruefbar"] == "nein":
        return "–"
    if r.get("pruefer") == "satzbild":
        return "Satzbild" + (" teilweise" if r["pruefbar"] == "teilweise" else "")
    eigen = [g for g in r["geprueft_von"] if g == r["id"]]
    fremd = [g for g in r["geprueft_von"] if g != r["id"]]
    s = "✓" if eigen else "über " + ", ".join(fremd)
    if eigen and fremd:
        s += " (+ " + ", ".join(fremd) + ")"
    s += " teilweise" if r["pruefbar"] == "teilweise" else ""
    if r.get("nur_mit"):
        s += "; abwählbar nur mit " + ", ".join(r["nur_mit"])
    return s


def heute(r):
    """Was der Prüfer heute automatisch tut, wo es von der Empfehlung abweicht."""
    h = r.get("heute")
    if not h or h["auto"] == [r["reparierbar"]]:
        return "wie empfohlen" if r["geprueft_von"] and r.get("pruefer") != "satzbild" else "–"
    return "/".join(h["auto"]) + (f": {zelle(h['bedingung'])}" if h.get("bedingung") else "")


def erzeugen(d):
    z = [
        "# /feinsatz · Lexikon",
        "",
        "<!-- Erzeugt aus feinsatz/regeln/regeln.json mit `feinsatz lexikon`. Nicht von Hand ändern. -->",
        "",
        f"Regeldatei {d['version']}, Stand {d['stand']}. Lexikon {d['lizenz']['lexikon']}, Prüfer {d['lizenz']['code']}.",
        "",
        zl.satz(d).replace("\u00a0", " "),
        f"Prüfung: {zl.pruefung_text(zl.zahlen(d))}. Belege, je Regel nach stärkster Art: {zl.belege_text(zl.zahlen(d))}.",
        "",
        "Legende",
        "- **Stufe**: `F` Fehler · `W` Warnung · `H` Hinweis",
        "- **Empfohlen**: was die Regel erlaubt: `A` sicher automatisch korrigierbar · `H` heuristisch · `M` nur melden",
        "- **Heute**: was der Prüfer heute automatisch tut, wo es von der Empfehlung abweicht",
        "- **Ring**: 1 Tor · 2 Schriftprüfung · 3 Urteil",
        "- **Prüfer**: ✓ eigene Prüfung im Kern (`feinsatz/kern.py`), sonst über welche;"
        " Satzbild: im Browser gemessen (`browser/satzbild.mjs`)",
        "- **Beleg**: Quelle und Stelle; ohne Zusatz selbst gelesen, `[S]` nur Sekundärquelle, `[Z]` zitiert, nicht nachgeprüft",
        "- Zeichen: `␣` U+0020 · `⍽` U+00A0 · `⸱` U+202F · `ǀ` U+200A · `‸` U+200C · `⇥` Tab · `⏎` Zeilenende",
        "",
        "---",
    ]
    for fam in d["familien"]:
        regeln = [r for r in d["regeln"] if r["familie"] == fam["id"]]
        z += ["", f"## {fam['titel']} ({fam['id']})", ""]
        if fam.get("text"):
            z += [fam["text"], ""]
        z += ["| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in regels_sortiert(regeln):
            text = zelle(r["regel"]) + (f" *{zelle(r['hinweis'])}*" if r.get("hinweis") else "")
            if r.get("messung"):
                text += f" Satzbild misst: {zelle(r['messung'])}"
            z.append(f"| {r['id']} | {text} | {beispiele(r)} | {r['schwere'] or '–'} | {r['reparierbar'] or '–'} "
                     f"| {heute(r)} | {r['ring']} | {pruefer(r)} | {belege(r, d['quellen'])} |")
        if fam["id"] == "AB":
            z += ["", "Liste mehrteiliger Abkürzungen (im Prüfer): " + ", ".join(d["listen"]["abkuerzungen"]) + "."]
        if fam["id"] == "ZE":
            z += ["", "Einheiten im Prüfer, sicher: " + " ".join(d["listen"]["einheiten_sicher"])
                  + ". Mehrdeutig (nur heuristisch): " + " ".join(d["listen"]["einheiten_mehrdeutig"]) + "."]
    for a in d.get("anhang", []):
        z += ["", f"## {a['titel']}", "", a["text"]]
    z += ["", "## Quellen", ""]
    for k, q in d["quellen"].items():
        teile = [q["titel"]] + [q[f] for f in ("ausgabe", "hinweis") if f in q]
        z.append(f"- **{k}**: " + ", ".join(teile) + (f" <{q['url']}>" if "url" in q else ""))
    return "\n".join(z) + "\n"


def regels_sortiert(regeln):
    return sorted(regeln, key=lambda r: r["id"])


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    d = json.loads((HIER / "regeln.json").read_text(encoding="utf-8"))
    ziele = {ZIEL: erzeugen(d)}
    if README.exists():
        ziele[README] = zl.readme_einsetzen(README.read_text(encoding="utf-8"), d)
    if "--pruefen" in argv:
        alt = [z for z, neu in ziele.items() if (z.read_text(encoding="utf-8") if z.exists() else "") != neu]
        for z in alt:
            print(f"{z.name} ist veraltet: feinsatz lexikon")
        if not alt:
            print(" und ".join(z.name for z in ziele) + " aktuell")
        return 1 if alt else 0
    for z, neu in ziele.items():
        if not z.exists() or z.read_text(encoding="utf-8") != neu:
            z.write_text(neu, encoding="utf-8")
            print(f"geschrieben: {z}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
