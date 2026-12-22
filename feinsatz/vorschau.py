"""feinsatz.vorschau – Funde als einzelne Eingriffe, über die jemand entscheidet.

Für die Seite (‹Prüfen im Browser›) und alles, was eine Vorschau zeigt. Kein
zweites Regelwerk: Die Funde kommen aus feinsatz.satz, hier werden sie nur
geordnet.

- Jeder Eingriff nennt die kleinste Änderung: ‹10 kg› → nur das Leerzeichen.
- Zwei Regeln mit derselben Änderung sind ein Eingriff mit beiden IDs.
- Ein Anführungspaar ist ein Eingriff: Wer ihn ablehnt, lehnt beide Zeichen ab.

Alle Eingriffe der Art A angewandt ergeben, was `feinsatz fix` schreibt
(tests/test_vorschau.py). Positionen zählen Codepunkte im Eingabetext.
"""
from __future__ import annotations

from typing import Optional

from . import kern as mt
from .satz import Profil, Satz, _flicken, normiert


def _knapp(alt: str, a: int, neu: str):
    """Gemeinsamen Anfang und gemeinsames Ende abstreifen: (Anfang, Ende, Ersatz)."""
    i, la, ln = 0, len(alt), len(neu)
    while i < la and i < ln and alt[i] == neu[i]:
        i += 1
    j = 0
    while j < la - i and j < ln - i and alt[la - 1 - j] == neu[ln - 1 - j]:
        j += 1
    return a + i, a + la - j, neu[i:ln - j]


def _paare(text: str, liste: list, sprache_aussen: str) -> list:
    """Öffnende und schliessende Anführung eines Absatzes zu einem Eingriff."""
    offen, weg = [], set()
    for k, e in enumerate(liste):
        a, b, neu = e["teile"][0] if e["teile"] else (0, 0, "")
        if text[a:b] not in ('"', "'") or not neu:
            continue
        q = mt.sprache(e["sprache"] or sprache_aussen)["anfuehrung"]
        if neu in (q[0], q[2]):
            offen.append(k)
        elif neu in (q[1], q[3]):
            ebene = q[0] if neu == q[1] else q[2]
            while offen:
                p = liste[offen.pop()]
                pa, pb, pneu = p["teile"][0]
                if (pneu == ebene and p["art"] == e["art"] and text[pa:pb] == text[a:b]
                        and "\n\n" not in text[pa:a]):
                    p["teile"].append([a, b, neu])
                    p["regeln"] += [r for r in e["regeln"] if r not in p["regeln"]]
                    weg.add(k)
                    break
    return [e for k, e in enumerate(liste) if k not in weg]


def _wie_fix(text: str, liste: list, neu: str) -> list:
    """`fix` setzt die Regeln nacheinander; manchmal zieht eine Änderung die
    nächste nach (‹20° C› → ‹20°C› → Abstand vor ‹°C›). Was so dazukommt,
    gehört zum nächstgelegenen sicheren Eingriff: ein Entscheid, ein Ergebnis."""
    sicher = [e for e in liste if e["art"] == "A"]
    if anwenden(text, sicher) == neu or not sicher:
        return liste
    ort = [(k, k + 1) for k in range(len(text) + 1)]
    stellen = _flicken(text, neu, ort, "txt")
    gesetzt = set(stellen)
    orte = [e["teile"][0][0] for e in sicher]
    for e in sicher:
        e["teile"] = [t for t in e["teile"] if tuple(t) in gesetzt]
    schon = {tuple(t) for e in sicher for t in e["teile"]}
    for t in stellen:
        if t not in schon:
            k = min(range(len(sicher)), key=lambda k: abs(orte[k] - t[0]))
            sicher[k]["teile"] = sorted(sicher[k]["teile"] + [list(t)])
    return [e for e in liste if e["teile"]]


def eingriffe(text: str, sprache: Optional[str] = None, fmt: str = "md",
              profil: Optional[Profil] = None) -> dict:
    """{sprache, nicht_unterstuetzt, eingriffe}; je Eingriff:

    regeln      Regel-IDs
    art         A sicher, H Vorschlag (offen), M nur Meldung (ohne Änderung)
    meldung     was der Prüfer sagt
    sprache     wirksame Sprache der Stelle
    teile       [[Anfang, Ende, Ersatz], …]; bei M ist der Ersatz None
    """
    satz = Satz(profil, sprache or "de")
    funde = satz.pruefen(text, fmt)
    je = {}
    for f in sorted(funde, key=lambda f: (f.anfang, f.ende, "AHM".index(f.auto))):
        if f.ersatz is None or f.auto == "M":
            teil = (f.anfang, f.ende, None)
        else:
            teil = _knapp(text[f.anfang:f.ende], f.anfang, f.ersatz)
            if teil[0] == teil[1] and not teil[2]:
                continue
        art = "M" if teil[2] is None else f.auto
        e = je.get(teil)
        if e is None:
            je[teil] = {"regeln": [f.rule], "art": art, "meldung": f.message,
                        "sprache": f.sprache, "teile": [list(teil)]}
        else:
            if f.rule not in e["regeln"]:
                e["regeln"].append(f.rule)
            if "AHM".index(art) < "AHM".index(e["art"]):
                e["art"], e["meldung"] = art, f.message
    liste = sorted(je.values(), key=lambda e: (e["teile"][0][0], e["teile"][0][1]))
    liste = _paare(text, liste, normiert(sprache))
    liste = _wie_fix(text, liste, satz.reparieren(text, fmt)[0])
    return {"sprache": normiert(sprache), "nicht_unterstuetzt": sorted(satz.nicht_unterstuetzt),
            "eingriffe": liste}


def anwenden(text: str, liste: list) -> str:
    """Eingriffe in den Text setzen."""
    aus, i = [], 0
    for a, b, neu in sorted(t for e in liste for t in e["teile"] if t[2] is not None):
        aus += [text[i:a], neu]
        i = b
    return "".join(aus) + text[i:]
