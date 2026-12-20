"""feinsatz.rueckmeldung – aus einem Fund eine Meldung oder eine Ausnahme.

  feinsatz melden <datei>:<zeile>[:<spalte>]     vorausgefüllter Issue-Link, sendet nichts
  feinsatz ausnahme <datei>:<zeile>[:<spalte>]   Eintrag in nie_melden, mit Grund

Der Text bleibt beim Meldenden: In den Link kommen Regel, Sprache, Format
und Version; die Stelle selbst nur mit --stelle. Ablauf: RUECKMELDUNG.md.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlencode

from . import __version__
from . import kern as mt
from .konfig import DATEI, VORLAGE, Konfig
from .satz import Profil, Satz, format_von

ISSUES = "https://github.com/phtok/feinsatz/issues/new"
ARTEN = {"fehlalarm": "Fehlalarm", "eingriff": "Eingriff"}

# Unsichtbare Zeichen bleiben in geschriebenem JSON als \u-Folge lesbar
UNSICHTBAR = "\u00a0\u202f\u2009\u200a\u2060\u200c\u200b\u00ad\ufeff"


class Fehler(Exception):
    """Ein Fehler, den der Nutzer beheben kann; Text und Funde für die Ausgabe."""

    def __init__(self, text, funde=()):
        super().__init__(text)
        self.funde = list(funde)


def ziel(angabe: str):
    """‹datei:zeile› oder ‹datei:zeile:spalte› → (Pfad, Zeile, Spalte oder None)."""
    m = re.fullmatch(r"(.+?):(\d+)(?::(\d+))?", angabe)
    if not m:
        raise Fehler(f"‹{angabe}›: erwartet <datei>:<zeile>, z. B. text.md:12")
    pfad = Path(m.group(1))
    if not pfad.is_file():
        raise Fehler(f"{m.group(1)}: Datei nicht gefunden")
    if format_von(pfad) is None:
        raise Fehler(f"{m.group(1)}: Format unbekannt (md, html, tex, txt)")
    return pfad, int(m.group(2)), int(m.group(3)) if m.group(3) else None


def funde(pfad: Path, zeile: int, spalte, regel, profil: Profil, sprache: str):
    """Alle Funde auf der Zeile, gefiltert nach Spalte und Regel. Ausnahmen
    aus nie_melden gelten hier nicht: Was schon ausgenommen ist, soll man
    noch melden können."""
    roh = pfad.read_text(encoding="utf-8")
    zeilen = roh.count("\n") + (0 if roh.endswith("\n") else 1)
    if not 1 <= zeile <= max(zeilen, 1):
        raise Fehler(f"{pfad.as_posix()}:{zeile}: Zeile gibt es nicht (die Datei hat {zeilen})")
    satz = Satz(replace(profil, nie=[]), sprache)
    alle = [f for f in satz.pruefen(roh, format_von(pfad)) if f.line == zeile]
    alle.sort(key=lambda f: (f.spalte, f.rule))
    if spalte is not None:
        alle = [f for f in alle if f.spalte <= spalte < f.spalte + max(f.ende - f.anfang, 1)]
    if regel:
        alle = [f for f in alle if f.rule == regel.upper()]
    return roh, alle


def einer(pfad, zeile, spalte, regel, profil, sprache):
    """Genau ein Fund, sonst ein Fehler mit der Auswahl."""
    roh, alle = funde(pfad, zeile, spalte, regel, profil, sprache)
    ort = f"{pfad.as_posix()}:{zeile}" + (f":{spalte}" if spalte else "")
    if not alle:
        raise Fehler(f"{ort}: kein Fund" + (f" für {regel.upper()}" if regel else ""))
    if len(alle) > 1:
        raise Fehler(f"{ort}: {len(alle)} Funde; genauer mit Spalte oder --regel", alle)
    return roh, alle[0]


def link(f, pfad: Path, roh: str, art="fehlalarm", stelle=False) -> str:
    """Vorausgefüllter Issue-Link. Felder nach .github/ISSUE_TEMPLATE/<art>.yml."""
    titel = next((r["titel"] for r in mt.REGELN["regeln"] if r["id"] == f.rule), "")
    # Titel aus der Regeldatei, nicht die Meldung: die kann Text der Stelle tragen
    felder = {"template": f"{art}.yml", "title": f"{ARTEN[art]}: {f.rule} {titel}".rstrip(),
              "regel": f.rule, "sprache": f.sprache, "version": __version__}
    text = roh[f.anfang:f.ende]
    if art == "fehlalarm":
        felder["kontext"] = f"Format: {format_von(pfad)}, Automatik: {f.auto}"
        if stelle:
            felder["richtig"] = text
            if f.ersatz is not None:
                felder["falsch"] = f.ersatz
    else:
        felder["format"] = format_von(pfad)
        if stelle:
            felder["vorher"] = text
            if f.ersatz is not None:
                felder["falsch"] = f.ersatz
    return ISSUES + "?" + urlencode(felder)


def json_text(d) -> str:
    """JSON wie in der Regeldatei: ensure_ascii=False, indent=2, unsichtbare
    Zeichen als \\u-Folge."""
    s = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    for z in UNSICHTBAR:
        s = s.replace(z, f"\\u{ord(z):04x}")
    return s


def muster(text: str) -> str:
    """Wörtliches Muster: nur die Zeichen mit Bedeutung im Ausdruck maskiert
    (re.escape maskiert auch Leerzeichen und macht das Profil schwer lesbar)."""
    return re.sub(r"([.^$*+?{}\[\]\\|()])", r"\\\1", text)


def eintrag(f, grund: str, meldung=None) -> dict:
    """nie_melden-Eintrag für genau diese Stelle. Ist sie kürzer als vier
    Zeichen (ein einzelnes ‹"›), kommt das Umfeld dazu, damit die Ausnahme
    nicht jede gleiche Stelle im Projekt trifft."""
    text = f.stelle[2]
    e = {"regel": f.rule}
    if text:
        e["stelle"] = "^" + muster(text) + "$"
    if len(text) < 4:
        e["umfeld"] = muster(f.umfeld)
    e["grund"] = grund
    if meldung:
        e["meldung"] = meldung
    return e


def profil_ziel(start: Path, profil_pfad=None):
    """(Datei, Daten, Weg zum Profil in den Daten) für den Eintrag.
    Reihenfolge: --profil, ‹profil› in feinsatz.json (Pfad oder eingebettet),
    sonst ein eingebettetes Profil in feinsatz.json (wird angelegt)."""
    if profil_pfad:
        datei = Path(profil_pfad)
        return datei, json.loads(datei.read_text(encoding="utf-8")), []
    start = start.resolve()
    for ordner in [start, *start.parents]:
        if (ordner / DATEI).is_file():
            datei = ordner / DATEI
            d = json.loads(datei.read_text(encoding="utf-8"))
            break
    else:
        datei, d = start / DATEI, dict(VORLAGE)
    p = d.get("profil")
    if isinstance(p, str):
        pdatei = datei.parent / p
        return pdatei, json.loads(pdatei.read_text(encoding="utf-8")), []
    if not isinstance(p, dict):
        d["profil"] = {"id": "projekt", "titel": "Ausnahmen dieses Projekts",
                       "regeln": mt.REGELN["version"]}
    return datei, d, ["profil"]


def eintragen(e: dict, start: Path, profil_pfad=None):
    """Schreibt den Eintrag; (Datei, neu?) zurück. Gleiche Einträge nur einmal."""
    datei, d, weg = profil_ziel(start, profil_pfad)
    p = d
    for k in weg:
        p = p[k]
    liste = p.setdefault("nie_melden", [])
    kern = {k: v for k, v in e.items() if k not in ("grund", "meldung")}
    if any({k: v for k, v in n.items() if k not in ("grund", "meldung")} == kern for n in liste):
        return datei, False
    liste.append(e)
    datei.write_text(json_text(d), encoding="utf-8")
    return datei, True


def zeile_fund(f, name) -> str:
    vor = f" → {f.suggestion}" if f.suggestion is not None else ""
    return f"  {name}:{f.line}:{f.spalte}  {f.rule}/{f.auto}  {f.message}{vor}"


def fragen(text: str) -> str:
    if not sys.stdin.isatty():
        return ""
    try:
        return input(text).strip()
    except EOFError:
        return ""
