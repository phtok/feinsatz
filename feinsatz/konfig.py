"""feinsatz.konfig – feinsatz.json lesen und die Dateien eines Projekts finden."""
from __future__ import annotations

import fnmatch
import json
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .satz import Profil, format_von

DATEI = "feinsatz.json"
STANDARD_DATEIEN = ["**/*.md", "**/*.markdown", "**/*.html", "**/*.htm"]
IMMER_IGNORIERT = ["node_modules/**", ".git/**", "**/node_modules/**", "dist/**", "build/**",
                   "vendor/**", ".venv/**", "venv/**", "**/__pycache__/**", "LEXIKON.md",
                   "CHANGELOG.md"]


@dataclass
class Konfig:
    wurzel: Path
    sprache: str = "de"
    dateien: list = field(default_factory=lambda: list(STANDARD_DATEIEN))
    ignorieren: list = field(default_factory=list)
    profil: Profil = field(default_factory=Profil)
    quelle: Optional[Path] = None

    @classmethod
    def finden(cls, start: Path, profil_pfad: Optional[str] = None) -> "Konfig":
        """feinsatz.json im Ordner oder darüber; ohne Datei die Standards."""
        start = start.resolve()
        for ordner in [start, *start.parents]:
            datei = ordner / DATEI
            if datei.is_file():
                k = cls.laden(datei)
                break
        else:
            k = cls(wurzel=start)
        if profil_pfad:
            k.profil = Profil.laden(profil_pfad)
        return k

    @classmethod
    def laden(cls, datei: Path) -> "Konfig":
        d = json.loads(datei.read_text(encoding="utf-8"))
        k = cls(wurzel=datei.parent, quelle=datei)
        k.sprache = d.get("sprache", k.sprache)
        k.dateien = d.get("dateien", k.dateien)
        k.ignorieren = d.get("ignorieren", [])
        p = d.get("profil")
        if isinstance(p, str):
            k.profil = Profil.laden(datei.parent / p)
        elif isinstance(p, dict):
            k.profil = Profil.aus_daten(p)
        return k

    # -------------------------------------------------- Dateien
    def _passt(self, rel: str, muster: list) -> bool:
        for m in muster:
            if fnmatch.fnmatch(rel, m) or (m.startswith("**/") and fnmatch.fnmatch(rel, m[3:])):
                return True
        return False

    def gilt(self, rel: str) -> bool:
        if self._passt(rel, IMMER_IGNORIERT + self.ignorieren):
            return False
        return self._passt(rel, self.dateien) and format_von(rel) is not None

    def _alle(self, ordner: Path):
        """Dateien unter ordner: aus git (beachtet .gitignore), sonst vom Dateisystem."""
        try:
            aus = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ordner,
                                 capture_output=True, check=True).stdout.decode("utf-8")
            return [ordner / p for p in aus.split("\0") if p]
        except (OSError, subprocess.CalledProcessError):
            gefunden = []
            for wurzel, ordnernamen, namen in os.walk(ordner):
                ordnernamen[:] = [o for o in ordnernamen if not o.startswith(".") and o != "node_modules"]
                gefunden += [Path(wurzel) / n for n in namen]
            return gefunden

    def finden_dateien(self, ziele: list) -> list:
        """Ziele (Dateien oder Ordner) → zu prüfende Dateien, sortiert, ohne Doppel.
        Eine ausdrücklich genannte Datei wird geprüft, wenn ihr Format bekannt ist."""
        aus = set()
        for z in ziele or [str(self.wurzel)]:
            p = Path(z).resolve()
            if p.is_file():
                if format_von(p):
                    aus.add(p)
                continue
            for d in self._alle(p):
                if not d.is_file():
                    continue
                try:
                    rel = d.resolve().relative_to(self.wurzel).as_posix()
                except ValueError:
                    rel = d.name
                if self.gilt(rel):
                    aus.add(d.resolve())
        return sorted(aus)


VORLAGE = {
    "sprache": "de",
    "dateien": STANDARD_DATEIEN,
    "ignorieren": [],
}
