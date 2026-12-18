#!/usr/bin/env python3
"""Plugin für Claude Code:  python3 tests/test_plugin.py

Manifest und Marktplatz passen zum Paket, Befehl, Skill und Agentinnen haben
ihre Kopfzeilen, der Starter läuft ohne Installation, der Hook repariert nur
mit feinsatz.json und nur Dateien, die dort gelten, und `init --claude`
trägt das Plugin ein, ohne Bestehendes zu verlieren.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from feinsatz import __version__  # noqa: E402

FEHLER = []
NNBSP = "\u202f"


def soll(name, bedingung, info=""):
    if not bedingung:
        FEHLER.append(f"{name}: {info}")


def kopf(datei: Path) -> dict:
    """Frontmatter einer Markdown-Datei, flach (Schlüssel: Wert)."""
    m = re.match(r"---\n(.*?)\n---\n", datei.read_text(encoding="utf-8"), re.S)
    if not m:
        return {}
    return dict(z.split(":", 1) for z in m.group(1).splitlines() if ":" in z and not z.startswith(" "))


def hook(datei: Path, cwd: Path) -> str:
    ereignis = {"tool_name": "Write", "tool_input": {"file_path": str(datei)}, "cwd": str(cwd)}
    r = subprocess.run([sys.executable, str(WURZEL / "hooks/nach_schreiben.py")], input=json.dumps(ereignis),
                       capture_output=True, text=True, timeout=30)
    soll(f"hook exit 0 ({datei.name})", r.returncode == 0, r.stderr)
    return r.stdout


def starter(*args, cwd):
    env = dict(os.environ, NO_COLOR="1", GITHUB_ACTIONS="")
    env.pop("PYTHONPATH", None)
    return subprocess.run([sys.executable, str(WURZEL / "bin/feinsatz"), *args], cwd=cwd, env=env,
                          capture_output=True, text=True)


# ------------------------------------------------------------ Manifest
plugin = json.loads((WURZEL / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
markt = json.loads((WURZEL / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
soll("plugin.name", plugin.get("name") == "feinsatz", plugin.get("name"))
soll("plugin.version = __version__", plugin.get("version") == __version__, plugin.get("version"))
eintrag = next((p for p in markt.get("plugins", []) if p.get("name") == "feinsatz"), None)
soll("marketplace listet feinsatz", eintrag is not None and eintrag.get("source") == "./", markt)
soll("marketplace.name", markt.get("name") == "feinsatz", markt.get("name"))

for datei, felder in [("commands/feinsatz.md", ["description", "argument-hint"]),
                      ("skills/mikrotypografie/SKILL.md", ["name", "description"]),
                      ("agents/korrektor.md", ["name", "description", "tools"]),
                      ("agents/typografin.md", ["name", "description", "tools"])]:
    k = kopf(WURZEL / datei)
    for f in felder:
        soll(f"{datei}: {f}", k.get(f, "").strip(), k)
soll("typografin ändert nichts", "Edit" not in kopf(WURZEL / "agents/typografin.md").get("tools", ""))

hooks = json.loads((WURZEL / "hooks/hooks.json").read_text(encoding="utf-8"))
befehl = hooks["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
soll("hook über CLAUDE_PLUGIN_ROOT", "${CLAUDE_PLUGIN_ROOT}/hooks/nach_schreiben.py" in befehl, befehl)
soll("Referenzen des Skills da", all((WURZEL / "skills/mikrotypografie/references" / f).is_file() for f in
                                    ["sprachen.md", "font-kerning.md", "satz-und-layout.md", "umsetzung.md"]))

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    subprocess.run(["git", "init", "-q"], cwd=d, check=True)
    text = "# Probe\n\nZum Beispiel z.B. 10kg Mehl.\n"

    # ------------------------------------------------------- Starter
    r = starter("--version", cwd=d)
    soll("Starter ohne Installation", r.returncode == 0 and __version__ in r.stdout, r.stdout + r.stderr)

    # ------------------------------------------------------- Hook
    (d / "README.md").write_text(text, encoding="utf-8")
    aus = hook(d / "README.md", d)
    soll("ohne feinsatz.json: nichts", aus == "" and (d / "README.md").read_text(encoding="utf-8") == text, aus)

    (d / "feinsatz.json").write_text(json.dumps({"sprache": "de", "ignorieren": ["archiv/**"]}), encoding="utf-8")
    aus = hook(d / "README.md", d)
    md = (d / "README.md").read_text(encoding="utf-8")
    soll("mit feinsatz.json: repariert", f"z.{NNBSP}B. 10{NNBSP}kg" in md, repr(md))
    try:
        meldung = json.loads(aus)
        soll("hook meldet Claude", "README.md" in meldung["hookSpecificOutput"]["additionalContext"], aus)
    except (ValueError, KeyError):
        soll("hook gibt JSON aus", False, aus)
    soll("zweiter Lauf still", hook(d / "README.md", d) == "")

    (d / "archiv").mkdir()
    (d / "archiv/alt.md").write_text(text, encoding="utf-8")
    hook(d / "archiv/alt.md", d)
    soll("ignorieren gilt", (d / "archiv/alt.md").read_text(encoding="utf-8") == text)

    (d / ".gitignore").write_text("gebaut/\n", encoding="utf-8")
    (d / "gebaut").mkdir()
    (d / "gebaut/x.md").write_text(text, encoding="utf-8")
    hook(d / "gebaut/x.md", d)
    soll(".gitignore gilt", (d / "gebaut/x.md").read_text(encoding="utf-8") == text)

    (d / "skript.py").write_text("x = 'z.B. 10kg'\n", encoding="utf-8")
    hook(d / "skript.py", d)
    soll("fremdes Format bleibt", (d / "skript.py").read_text(encoding="utf-8") == "x = 'z.B. 10kg'\n")

    r = subprocess.run([sys.executable, str(WURZEL / "hooks/nach_schreiben.py")], input="kein json",
                       capture_output=True, text=True)
    soll("kaputte Eingabe: Exit 0, still", r.returncode == 0 and r.stdout == "", r.stdout + r.stderr)

    # ------------------------------------------------------- init --claude
    einst = d / ".claude/settings.json"
    einst.parent.mkdir()
    einst.write_text(json.dumps({"permissions": {"allow": ["Bash(ls *)"]}}), encoding="utf-8")
    r = starter("init", "--claude", "--ci", "keine", cwd=d)
    e = json.loads(einst.read_text(encoding="utf-8"))
    soll("init --claude trägt ein", e.get("enabledPlugins", {}).get("feinsatz@feinsatz") is True
         and e["extraKnownMarketplaces"]["feinsatz"]["source"]["repo"] == "phtok/feinsatz", r.stdout + str(e))
    soll("init --claude behält Bestehendes", e.get("permissions", {}).get("allow") == ["Bash(ls *)"], e)
    r = starter("init", "--claude", "--ci", "keine", cwd=d)
    soll("init --claude zweimal: schon da", "schon eingetragen" in r.stdout, r.stdout)

if FEHLER:
    print("\n".join(FEHLER))
    sys.exit(1)
print("Plugin: alle Proben bestanden")
