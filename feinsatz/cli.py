"""feinsatz – Typografie als Code.

  feinsatz check [pfad …]      Tor: Ring 1 prüfen, Exit 1 bei Fund (--hinweise, --alle: mehr zeigen)
  feinsatz fix [pfad …]        sichere Korrekturen schreiben
  feinsatz init [--claude]     feinsatz.json und CI-Vorlage anlegen; --claude: Plugin fürs Repo
  feinsatz melden <datei>:<z>  Fund melden: vorausgefüllter Issue-Link, sendet nichts
  feinsatz ausnahme <datei>:<z> Fund ausnehmen: Eintrag in nie_melden, mit Grund
  feinsatz regel <ID>          eine Regel erklären
  feinsatz schrift <datei>     Ring 2: Kerning und Zurichtung einer Schrift
  feinsatz lexikon [--pruefen] LEXIKON.md aus der Regeldatei
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from . import kern as mt
from . import rueckmeldung as rm
from .konfig import DATEI, VORLAGE, Konfig
from .satz import Satz, format_von

GRUEN, ROT, GRAU, AUS = "\033[32m", "\033[31m", "\033[90m", "\033[0m"


def _farbe(s, f):
    return f"{f}{s}{AUS}" if sys.stdout.isatty() and not os.environ.get("NO_COLOR") else s


def _rel(p: Path) -> str:
    try:
        return p.relative_to(Path.cwd()).as_posix()
    except ValueError:
        return p.as_posix()


def _konfig(a) -> Konfig:
    return Konfig.finden(Path.cwd(), a.profil)


def _texte(a, k):
    """(Name, Rohtext, Format) je Ziel; ‹-› liest stdin."""
    if a.pfade == ["-"]:
        yield "-", sys.stdin.read(), a.format_ or "md", None
        return
    for d in k.finden_dateien(a.pfade):
        yield _rel(d), d.read_text(encoding="utf-8"), a.format_ or format_von(d), d


def _sprachhinweis(satz, datei=sys.stdout) -> None:
    """Sprachen ohne Eintrag in der Regeldatei nennen: dort gelten nur die
    sprachneutralen Prüfungen, keine Anführungen, Striche oder Abstände nach Sprache."""
    for code in sorted(satz.nicht_unterstuetzt):
        print(f"· Sprache {code}: nicht unterstützt, nur sprachneutrale Regeln geprüft", file=datei)


# ------------------------------------------------------------------ check
def fund_json(f, datei) -> dict:
    """Ein Fund für Maschinen: Ort im Rohtext (Zeile und Spalte ab 1, Anfang
    und Ende als Zeichenposition ab 0), wirksame Sprache, der Vorschlag in
    echten Zeichen (‹ersatz›) und getrennt davon mit Stellvertretern
    (‹anzeige›: ⸱ schmal geschützt, ⍽ geschützt)."""
    return {"datei": datei, "zeile": f.line, "spalte": f.spalte, "anfang": f.anfang, "ende": f.ende,
            "regel": f.rule, "sprache": f.sprache, "stufe": f.stufe, "auto": f.auto,
            "schwere": f.severity, "meldung": f.message, "stelle": f.found,
            "ersatz": f.ersatz, "anzeige": f.suggestion}


def check(a) -> int:
    k = _konfig(a)
    satz = Satz(k.profil, a.sprache or k.sprache)
    github = os.environ.get("GITHUB_ACTIONS") == "true"
    tor = bericht = meldung = dateien = verborgen = 0
    ausgabe = []
    for name, roh, fmt, _ in _texte(a, k):
        dateien += 1
        for f in sorted(satz.pruefen(roh, fmt), key=lambda f: (f.line, f.spalte, f.rule)):
            if (f.stufe == "bericht" and not (a.hinweise or a.alle)) or (f.stufe == "meldung" and not a.alle):
                verborgen += 1
                continue
            tor += f.stufe == "tor"
            bericht += f.stufe == "bericht"
            meldung += f.stufe == "meldung"
            ausgabe.append(fund_json(f, name))
            if a.json:
                continue
            marke = {"tor": _farbe("✗", ROT), "bericht": _farbe("·", GRAU)}.get(f.stufe, _farbe("○", GRAU))
            vor = f" → {f.suggestion}" if f.suggestion is not None else ""
            print(f"{marke} {name}:{f.line}:{f.spalte}  {f.rule}/{f.auto}  {f.message}: {f.found}{vor}")
            if github and f.stufe == "tor":
                print(f"::error file={name},line={f.line},title=feinsatz {f.rule}::{f.message}: {f.found}{vor}")
    if a.json:
        print(json.dumps(ausgabe, ensure_ascii=False, indent=1))
        _sprachhinweis(satz, sys.stderr)
        return 1 if tor else 0
    _sprachhinweis(satz)
    if tor:
        print(_farbe(f"\n{tor} Fund{'e' if tor != 1 else ''} im Tor", ROT)
              + f" ({dateien} Datei{'en' if dateien != 1 else ''}). Reparieren: feinsatz fix"
              + (f"; {verborgen} weitere mit --alle" if verborgen else ""))
        return 1
    zusatz = f", {bericht} Hinweis{'e' if bericht != 1 else ''}" if bericht else ""
    zusatz += f", {meldung} Meldung{'en' if meldung != 1 else ''}" if meldung else ""
    if verborgen:
        zusatz += f"; {verborgen} weitere mit --alle"
    print(_farbe("✓", GRUEN) + f" feinsatz: {dateien} Datei{'en' if dateien != 1 else ''} geprüft{zusatz}")
    return 0


# ------------------------------------------------------------------ fix
def fix(a) -> int:
    k = _konfig(a)
    satz = Satz(k.profil, a.sprache or k.sprache)
    gesamt = 0
    for name, roh, fmt, pfad in _texte(a, k):
        neu, zahl = satz.reparieren(roh, fmt, heuristisch=a.heuristisch)
        if pfad is None:
            sys.stdout.write(neu)
            continue
        if neu != roh:
            pfad.write_text(neu, encoding="utf-8")
            print(f"{zahl:>4}  {name}")
            gesamt += zahl
    if a.pfade != ["-"]:
        print(f"{gesamt} Korrektur{'en' if gesamt != 1 else ''}" if gesamt else "nichts zu reparieren")
    _sprachhinweis(satz, sys.stdout if a.pfade != ["-"] else sys.stderr)
    return 0


# ------------------------------------------------------------------ init
WORKFLOW = """name: feinsatz
on: [push, pull_request]
jobs:
  feinsatz:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: phtok/feinsatz@v0
"""


def init(a) -> int:
    wurzel = Path.cwd()
    datei = wurzel / DATEI
    if datei.exists() and not a.ueberschreiben:
        print(f"{DATEI} gibt es schon")
    else:
        d = dict(VORLAGE, sprache=a.sprache or "de")
        datei.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"angelegt: {DATEI}")
    if a.ci == "github":
        wf = wurzel / ".github" / "workflows" / "feinsatz.yml"
        if wf.exists() and not a.ueberschreiben:
            print(f"{_rel(wf)} gibt es schon")
        else:
            wf.parent.mkdir(parents=True, exist_ok=True)
            wf.write_text(WORKFLOW, encoding="utf-8")
            print(f"angelegt: {_rel(wf)}")
    if a.claude:
        _claude_eintragen(wurzel / ".claude" / "settings.json")
    return 0


MARKTPLATZ = {"feinsatz": {"source": {"source": "github", "repo": "phtok/feinsatz"}}}


def _claude_eintragen(datei: Path) -> None:
    """Plugin in .claude/settings.json des Projekts: wer das Repo öffnet, bekommt es angeboten."""
    try:
        d = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
    except json.JSONDecodeError:
        print(f"{_rel(datei)} ist kein gültiges JSON; nichts eingetragen")
        return
    vorher = json.dumps(d, sort_keys=True)
    d.setdefault("extraKnownMarketplaces", {}).update(
        {k: v for k, v in MARKTPLATZ.items() if k not in d["extraKnownMarketplaces"]})
    d.setdefault("enabledPlugins", {}).setdefault("feinsatz@feinsatz", True)
    if json.dumps(d, sort_keys=True) == vorher:
        print(f"{_rel(datei)}: Plugin schon eingetragen")
        return
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"eingetragen: Plugin feinsatz in {_rel(datei)}")


# ------------------------------------------------------------------ melden, ausnahme
def _fehler(e, a) -> int:
    """Fehler beim Finden des Fundes: Text, bei mehreren Funden die Auswahl."""
    if a.json:
        print(json.dumps({"fehler": str(e), "funde": [fund_json(f, a.ziel.rsplit(":", 2)[0]) for f in e.funde]},
                         ensure_ascii=False, indent=1))
        return 2
    print(str(e), file=sys.stderr)
    name = a.ziel.split(":")[0]
    for f in e.funde:
        print(rm.zeile_fund(f, name), file=sys.stderr)
    if e.funde:
        f = e.funde[0]
        print(f"z. B.: feinsatz {a.befehl} {name}:{f.line}:{f.spalte}  oder  --regel {f.rule}", file=sys.stderr)
    return 2


def _fund(a):
    k = _konfig(a)
    pfad, zeile, spalte = rm.ziel(a.ziel)
    roh, f = rm.einer(pfad, zeile, spalte, a.regel, k.profil, a.sprache or k.sprache)
    return pfad, roh, f


def melden(a) -> int:
    try:
        pfad, roh, f = _fund(a)
    except rm.Fehler as e:
        return _fehler(e, a)
    url = rm.link(f, pfad, roh, a.art, a.stelle)
    if a.json:
        print(json.dumps({"link": url, "fund": fund_json(f, _rel(pfad.resolve()))}, ensure_ascii=False, indent=1))
        return 0
    print(rm.zeile_fund(f, _rel(pfad.resolve())).strip())
    print(url)
    print("Gesendet wird nichts. Öffnen, prüfen, absenden"
          + ("." if a.stelle else "; die Stelle steht nicht im Link (mit --stelle schon)."))
    return 0


def ausnahme(a) -> int:
    try:
        pfad, roh, f = _fund(a)
    except rm.Fehler as e:
        return _fehler(e, a)
    grund = (a.grund or "").strip() or (rm.fragen(f"Grund für die Ausnahme {f.rule}: ") if not a.json else "")
    if not grund:
        print("Ohne Grund keine Ausnahme: --grund \"…\"", file=sys.stderr)
        return 2
    e = rm.eintrag(f, grund, a.meldung)
    datei, neu = rm.eintragen(e, Path.cwd(), a.profil)
    name = _rel(pfad.resolve())
    url = rm.link(f, pfad, roh)
    if a.json:
        print(json.dumps({"datei": _rel(datei.resolve()), "neu": neu, "eintrag": e, "link": url,
                          "fund": fund_json(f, name)}, ensure_ascii=False, indent=1))
        return 0
    print(("eingetragen" if neu else "schon eingetragen") + f": {f.rule} in {_rel(datei.resolve())} (nie_melden)")
    if not a.meldung:
        print(f"Fehlalarm für alle? feinsatz melden {name}:{f.line}:{f.spalte} --regel {f.rule}")
    return 0


# ------------------------------------------------------------------ regel
def regel(a) -> int:
    rid = a.id.upper()
    r = next((r for r in mt.REGELN["regeln"] if r["id"] == rid), None)
    if r is None:
        print(f"Regel {rid} gibt es nicht. Alle Regeln: LEXIKON.md")
        return 2
    print(f"{r['id']}  {r['regel']}")
    if r.get("hinweis"):
        print(f"    {r['hinweis']}")
    for b in r["beispiele"]:
        land = "" if b["sprache"] in ("de", "*") else f" ({b['sprache']})"
        if "falsch" in b and "richtig" in b:
            print(f"    {mt.vis(b['falsch'])} → {mt.vis(b['richtig'])}{land}")
        elif "falsch" in b:
            print(f"    falsch: {mt.vis(b['falsch'])}{land}")
        else:
            print(f"    richtig: {mt.vis(b['richtig'])}{land}")
    print(f"    Ring {r['ring']} · prüfbar: {r['pruefbar']} · reparierbar: {r['reparierbar'] or '–'}")
    for b in r["beleg"]:
        print(f"    Beleg: {b['quelle']} {b['stelle'] or ''}".rstrip())
    return 0


# ------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="feinsatz", description="Typografie als Code",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--version", action="version", version=f"feinsatz {__version__}")
    sub = ap.add_subparsers(dest="befehl", required=True)

    def gemeinsam(p):
        p.add_argument("pfade", nargs="*", help="Dateien oder Ordner; ‹-› liest stdin")
        p.add_argument("--sprache", help="Standardsprache (BCP 47), sonst feinsatz.json oder de")
        p.add_argument("--profil", help="Profil (JSON nach profil.schema.json)")
        p.add_argument("--format", dest="format_", choices=["md", "html", "tex", "txt"],
                       help="sonst aus der Dateiendung")

    p = sub.add_parser("check", help="Ring 1 prüfen (Tor)")
    gemeinsam(p)
    p.add_argument("--hinweise", action="store_true", help="auch Hinweise (heuristisch, Auto H) zeigen")
    p.add_argument("--alle", action="store_true",
                   help="alles zeigen: Tor (A), Hinweise (H) und Meldungen (M); keine Meldung hält das Tor auf")
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=check)

    p = sub.add_parser("fix", help="sichere Korrekturen schreiben")
    gemeinsam(p)
    p.add_argument("--heuristisch", action="store_true", help="auch heuristische Korrekturen")
    p.set_defaults(f=fix)

    p = sub.add_parser("init", help="feinsatz.json und CI-Vorlage anlegen")
    p.add_argument("--sprache")
    p.add_argument("--ci", choices=["github", "keine"], default="github")
    p.add_argument("--ueberschreiben", action="store_true")
    p.add_argument("--claude", action="store_true", help="Plugin in .claude/settings.json eintragen")
    p.set_defaults(f=init)

    def fundziel(p):
        p.add_argument("ziel", help="<datei>:<zeile> oder <datei>:<zeile>:<spalte>")
        p.add_argument("--regel", help="nur diese Regel (bei mehreren Funden auf der Zeile)")
        p.add_argument("--sprache", help="Standardsprache (BCP 47), sonst feinsatz.json oder de")
        p.add_argument("--profil", help="Profil (JSON nach profil.schema.json)")
        p.add_argument("--json", action="store_true")

    p = sub.add_parser("melden", help="Fund melden: vorausgefüllter Issue-Link, sendet nichts")
    fundziel(p)
    p.add_argument("--art", choices=sorted(rm.ARTEN), default="fehlalarm",
                   help="fehlalarm (Standard) oder eingriff (fix hat falsch geändert)")
    p.add_argument("--stelle", action="store_true", help="die Stelle selbst in den Link (sonst nur Regel, Sprache, Format)")
    p.set_defaults(f=melden)

    p = sub.add_parser("ausnahme", help="Fund ausnehmen: Eintrag in nie_melden, mit Grund")
    fundziel(p)
    p.add_argument("--grund", help="warum hier eine Ausnahme (sonst gefragt)")
    p.add_argument("--meldung", help="Link zum Issue, falls schon gemeldet")
    p.set_defaults(f=ausnahme)

    p = sub.add_parser("regel", help="eine Regel erklären")
    p.add_argument("id")
    p.set_defaults(f=regel)

    p = sub.add_parser("schrift", help="Ring 2: Schrift prüfen (braucht feinsatz[schrift])",
                       add_help=False)
    p.add_argument("rest", nargs=argparse.REMAINDER)
    p.set_defaults(f=lambda a: _schrift(a.rest))

    p = sub.add_parser("lexikon", help="LEXIKON.md aus der Regeldatei")
    p.add_argument("--pruefen", action="store_true")
    p.set_defaults(f=lambda a: _lexikon(a))

    a = ap.parse_args(argv)
    return a.f(a)


def _schrift(rest):
    from . import schrift
    return schrift.main(rest)


def _lexikon(a):
    from . import lexikon
    return lexikon.main(["--pruefen"] if a.pruefen else [])


if __name__ == "__main__":
    sys.exit(main())
