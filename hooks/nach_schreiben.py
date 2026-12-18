#!/usr/bin/env python3
"""Takt ‹Schreiben›: Nach jedem Edit/Write repariert dieser Hook Ring 1
(Stufe A, wie `feinsatz fix`) still in genau der geschriebenen Datei.
So entsteht der Fund gar nicht erst.

Nur in Projekten mit feinsatz.json (die Datei ist die Zustimmung), nur für
Dateien, die dort gelten und nicht von git ignoriert sind. Kein Sprachmodell,
nie ein Abbruch: Exit immer 0. Ausgabe nur, wenn etwas repariert wurde, als
Zusatz für Claude, damit es die Datei vor der nächsten Änderung neu liest.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> None:
    try:
        ereignis = json.load(sys.stdin)
    except (ValueError, OSError):
        return
    pfad = (ereignis.get("tool_input") or {}).get("file_path") or ""
    if not pfad:
        return
    datei = Path(ereignis.get("cwd") or os.getcwd(), pfad).resolve()
    if not datei.is_file():
        return

    from feinsatz.konfig import Konfig
    from feinsatz.satz import Satz, format_von

    fmt = format_von(datei)
    if fmt is None:
        return
    k = Konfig.finden(datei.parent)
    if k.quelle is None:                       # kein feinsatz.json: nichts tun
        return
    try:
        rel = datei.relative_to(k.wurzel).as_posix()
    except ValueError:
        return
    if not k.gilt(rel):
        return
    try:
        if subprocess.run(["git", "check-ignore", "-q", str(datei)], cwd=k.wurzel,
                          capture_output=True, timeout=5).returncode == 0:
            return
    except (OSError, subprocess.SubprocessError):
        pass

    roh = datei.read_text(encoding="utf-8")
    neu, zahl = Satz(k.profil, k.sprache).reparieren(roh, fmt)
    if neu == roh:
        return
    datei.write_text(neu, encoding="utf-8")
    wort = "Korrektur" if zahl == 1 else "Korrekturen"
    print(json.dumps({
        "systemMessage": f"feinsatz: {zahl} {wort} in {rel}",
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": f"feinsatz hat {rel} nach Ring 1 repariert ({zahl} {wort}: "
                                 "Abstände, Striche, Anführung). Vor der nächsten Änderung "
                                 "die Datei neu lesen; die Zeichen nicht zurücksetzen. Soll eine "
                                 "Stelle so bleiben: Vermerk `feinsatz: aus` auf der Zeile, "
                                 "`data-feinsatz=\"aus\"` im HTML oder `ignorieren` in feinsatz.json.",
        },
    }, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:                          # nie den Arbeitsfluss stören
        pass
    sys.exit(0)
