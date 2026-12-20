"""feinsatz.zahlen – die Zahlen über die Regeln, aus der Regeldatei gezählt.

README, Lexikon und Seite nennen sie; keine schreibt sie von Hand
(`feinsatz lexikon` setzt sie ein, `--pruefen` meldet veraltete).
"""
from __future__ import annotations

# Belege nach stärkster Art: selbst gelesen vor Sekundärquelle vor nur zitiert
ARTEN = (("P", "gelesen"), ("S", "Sekundärquelle"), ("Z", "nur zitiert"))


def zahlen(d: dict) -> dict:
    regeln = d["regeln"]
    belege = {name: 0 for _, name in ARTEN}
    belege["ohne"] = 0
    for r in regeln:
        arten = {b["art"] for b in r["beleg"]}
        name = next((n for a, n in ARTEN if a in arten), "ohne")
        belege[name] += 1
    return {
        "regeln": len(regeln),
        "pruefbar": sum(r["pruefbar"] != "nein" for r in regeln),
        "kern": sum(r["pruefbar"] != "nein" and r.get("pruefer") != "satzbild" for r in regeln),
        "satzbild": sum(r.get("pruefer") == "satzbild" for r in regeln),
        "urteil": sum(r["pruefbar"] == "nein" for r in regeln),
        "belegt": len(regeln) - belege["ohne"],
        "belege": belege,
    }


def satz(d: dict) -> str:
    """Der eine Satz, der sagt, was das Lexikon ist."""
    return (f"{len(d['regeln'])}\u00a0Regeln für Zeichen, Abstände und Satzbild. Zu jeder Regel siehst du, "
            "was /feinsatz prüfen kann und wo dein Urteil gefragt ist.")


def belege_text(z: dict) -> str:
    b = z["belege"]
    return (f"{b['gelesen']} gelesen, {b['Sekundärquelle']} aus Sekundärquelle, "
            f"{b['nur zitiert']} nur zitiert, {b['ohne']} ohne Beleg")


def pruefung_text(z: dict) -> str:
    return (f"{z['kern']} prüft der Kern im Text, {z['satzbild']} das Satzbild im Browser, "
            f"{z['urteil']} bleiben Urteil")


def readme_block(d: dict) -> str:
    """Der erzeugte Abschnitt im README zwischen den Marken."""
    z = zahlen(d)
    return "\n".join([
        satz(d).replace("\u00a0", " "),
        "",
        f"- Prüfung: {pruefung_text(z)}.",
        f"- Belege, je Regel nach stärkster Art: {belege_text(z)}.",
        f"- Regeldatei {d['version']}, Stand {d['stand']}.",
    ])


MARKE_AUF, MARKE_ZU = "<!-- zahlen: erzeugt mit `feinsatz lexikon` -->", "<!-- /zahlen -->"


def readme_einsetzen(readme: str, d: dict) -> str:
    a = readme.index(MARKE_AUF) + len(MARKE_AUF)
    b = readme.index(MARKE_ZU)
    return readme[:a] + "\n" + readme_block(d) + "\n" + readme[b:]
