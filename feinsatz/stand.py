"""feinsatz.stand – wie es um ein Projekt steht: Funde je 1000 Zeichen, was
davon `fix` behebt, was ausgenommen ist, wie lange die Prüfung dauert.

Rechnet mit denselben Funden wie `feinsatz check --alle`. Sendet nichts; die
Laufzeiten des CI liest es aus einer Datei, die `gh api` geschrieben hat.
"""
from __future__ import annotations

import copy
import json
import re
import statistics
import time
from datetime import date, datetime

from . import __version__
from . import kern as mt
from .satz import _MD_CODE, TAG, Satz


def lesezeichen(satz: Satz, roh: str, fmt: str) -> int:
    """Zeichen, die jemand liest: ohne Tags, Code und Ausgenommenes; Leerraum
    zählt einmal."""
    text = satz._html_text(roh) if fmt == "html" else _MD_CODE.sub("", roh) if fmt == "md" else roh
    if fmt in ("html", "md"):
        text = TAG.sub("", text)
    return len(re.sub(r"\s+", " ", mt.decode_in(text, fmt)).strip())


def ohne_ausnahmen(profil):
    """Dasselbe Profil ohne nie_melden, Vermerk und data-feinsatz. Was ein Haus
    ganz abwählt (‹aus›), ist ein Entscheid und keine Ausnahme: das bleibt."""
    p = copy.copy(profil)
    p.nie, p.vermerk, p.attribut = [], "", ""
    return p


def messen(texte, profil, sprache) -> dict:
    satz, frei = Satz(profil, sprache), Satz(ohne_ausnahmen(profil), sprache)
    z = {"A": 0, "H": 0, "M": 0}
    zeichen = dateien = alle = 0
    dauer = 0.0
    for _, roh, fmt, _ in texte:
        dateien += 1
        t = time.perf_counter()
        funde = satz.pruefen(roh, fmt)
        dauer += time.perf_counter() - t
        for f in funde:
            z[f.auto] += 1
        alle += len(frei.pruefen(roh, fmt))
        zeichen += lesezeichen(satz, roh, fmt)
    n = sum(z.values())
    ausgenommen = max(0, alle - n)
    return {"datum": date.today().isoformat(), "feinsatz": __version__, "dateien": dateien, "zeichen": zeichen,
            "funde": n, "je_1000": round(1000 * n / zeichen, 2) if zeichen else None,
            "automatisch": z["A"], "vorschlag": z["H"], "meldung": z["M"], "ausgenommen": ausgenommen,
            "pruefdauer_s": round(dauer, 2)}


def ci_dauer(text: str) -> dict:
    """Läufe aus `gh api repos/<o>/<r>/actions/workflows/<datei>/runs`: Zahl und
    mittlere Dauer (Median) der abgeschlossenen, in Sekunden."""
    zeit = datetime.fromisoformat
    dauern = [(zeit(r["updated_at"].replace("Z", "+00:00")) - zeit(r["run_started_at"].replace("Z", "+00:00"))).total_seconds()
              for r in json.loads(text)["workflow_runs"] if r["status"] == "completed" and r["conclusion"] in ("success", "failure")]
    return {"ci_laeufe": len(dauern), "ci_dauer_s": round(statistics.median(dauern)) if dauern else None}


def anteil(teil: int, ganz: int) -> str:
    return f"{teil} von {ganz}" + (f" ({round(100 * teil / ganz)} %)" if ganz >= 20 else "")


def zeilen(d: dict) -> list:
    aus = [f"{d['dateien']} Dateien, {d['zeichen']} Zeichen Lesetext, /feinsatz {d['feinsatz']}, {d['datum']}",
           f"Funde je 1000 Zeichen     {'–' if d['je_1000'] is None else d['je_1000']} ({d['funde']} Funde)",
           f"behebt feinsatz fix       {anteil(d['automatisch'], d['funde'])}",
           f"Vorschlag, Meldung        {d['vorschlag']}, {d['meldung']}",
           f"ausgenommen               {anteil(d['ausgenommen'], d['funde'] + d['ausgenommen'])}",
           f"Prüfdauer                 {d['pruefdauer_s']} s"]
    if "ci_laeufe" in d:
        aus.append(f"CI-Dauer, Median          {'–' if d['ci_dauer_s'] is None else d['ci_dauer_s']} s aus {d['ci_laeufe']} Läufen")
    return aus
