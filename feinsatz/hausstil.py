"""feinsatz.hausstil – ein Profil aus wenigen Fragen.

Die Fragen stehen hier einmal: `feinsatz profil` stellt sie im Terminal, die
Seite (‹Hausstil›) zeigt sie im Browser. Jede Antwort, die vom Standard der
Sprache abweicht, trägt ihr Stück Profil bei; der Standard trägt nichts bei.
Ein Stück mit ‹sprache› landet unter sprachen.<gewählte Sprache>.

Was eine Antwort bewirkt, sagt der Kern: `wirkung()` setzt die Satzprobe ohne
und mit Entscheid und nennt die Beispiele der Regeldatei, die sich ändern.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

from . import __version__
from . import kern as mt
from .satz import Profil, Satz

NB = "\u00a0"
DATEINAME = "typo-profil.json"
SCHEMA = f"https://raw.githubusercontent.com/phtok/feinsatz/v{__version__}/feinsatz/regeln/profil.schema.json"
SPRACHEN = {"de": "Deutsch", "de-AT": "Deutsch (Österreich)", "de-CH": "Deutsch (Schweiz)"}


def _je(deutsch, schweiz):
    return {"de": deutsch, "de-AT": deutsch, "de-CH": schweiz}


# id, titel; probe: Text für den Kern, sonst trägt jede Wahl ihre ‹fassung›.
# standard: Wahl je Sprache, was /feinsatz ohne Profil tut. hand: Der Prüfer
# setzt es nicht; der Entscheid steht im Profil für die Menschen.
FRAGEN = [
    {"id": "anfuehrung", "titel": "Anführung", "probe": 'Im Programm steht "Faust".',
     "standard": _je("unten", "aussen"), "wahl": [
         {"id": "unten", "titel": "„…“", "grund": "Üblich in Deutschland und Österreich.",
          "profil": {"sprache": {"anfuehrung": "unten"}}},
         {"id": "innen", "titel": "»…«", "grund": "Deutscher Buchsatz: Die Spitzen zeigen nach innen, das Schriftbild bleibt ruhig.",
          "profil": {"sprache": {"anfuehrung": "innen"}}},
         {"id": "aussen", "titel": "«…»", "grund": "Schweizer Brauch: Die Spitzen zeigen nach aussen.",
          "profil": {"sprache": {"anfuehrung": "aussen"}}}]},
    {"id": "ss", "titel": "ss oder ß", "hand": True,
     "standard": _je("ß", "ss"), "wahl": [
         {"id": "ß", "titel": "ß", "fassung": "Die Straße ist lang.", "grund": "Rechtschreibung in Deutschland und Österreich.",
          "profil": {"entscheide": [{"id": "ss", "text": "Rechtschreibung mit ß.",
                                     "pruefer": "keiner; Rechtschreibung, nicht Feinsatz"}]}},
         {"id": "ss", "titel": "ss", "fassung": "Die Strasse ist lang.", "grund": "Schweizer Rechtschreibung: immer ss.",
          "profil": {"entscheide": [{"id": "ss", "text": "Schweizer Rechtschreibung: ss statt ß.",
                                     "pruefer": "keiner; Rechtschreibung, nicht Feinsatz"}]}}]},
    {"id": "gedankenstrich", "titel": "Gedankenstrich", "probe": "Sie kam — spät — und blieb.",
     "standard": _je("halbgeviert", "halbgeviert"), "wahl": [
         {"id": "halbgeviert", "titel": "nur –", "grund": "Der Halbgeviertstrich ist im Deutschen der Gedankenstrich."},
         {"id": "beide", "titel": "– oder —", "grund": "Der Geviertstrich bleibt stehen, wo ihn jemand setzt; der Abstand davor ist geschützt.",
          "profil": {"gedankenstrich": {"geviert_erlaubt": True}}}]},
    {"id": "uhrzeit", "titel": "Uhrzeit", "probe": "Beginn um 19:30 Uhr.",
     "standard": _je("doppelpunkt", "punkt"), "wahl": [
         {"id": "doppelpunkt", "titel": "19:30 Uhr", "grund": "Wie in DIN 5008.",
          "profil": {"sprache": {"uhrzeit": "doppelpunkt"}}},
         {"id": "punkt", "titel": "19.30 Uhr", "grund": "Wie in der Schweiz; auch im deutschen Buchsatz zu finden.",
          "profil": {"sprache": {"uhrzeit": "punkt"}}}]},
    {"id": "namen", "titel": "Namen binden", "probe": "Heute liest Dr. Weber aus J.R.R. Tolkien.",
     "standard": _je("vorschlagen", "vorschlagen"), "wahl": [
         {"id": "vorschlagen", "titel": "vorschlagen", "grund": "Titel und Initialen bleiben beim Namen; der Prüfer schlägt es vor, ändert aber nichts."},
         {"id": "nie", "titel": "nie", "grund": "Gebundene Namen reissen auf schmalen Bildschirmen Löcher.",
          "profil": {"nie_melden": [{"regel": "SZ09"}, {"regel": "AB03", "auto": "H"}]}}]},
    {"id": "je", "titel": "‹je Folge›", "hand": True,
     "standard": _je("frei", "frei"), "wahl": [
         {"id": "frei", "titel": "frei", "fassung": "Der Preis gilt je Folge.", "grund": "Die Zeile darf nach ‹je› brechen."},
         {"id": "binden", "titel": "binden", "fassung": f"Der Preis gilt je{NB}Folge.",
          "grund": "‹je› und sein Wort gehören zusammen: geschütztes Leerzeichen dazwischen.",
          "profil": {"entscheide": [{"id": "je", "text": "‹je› ans folgende Wort binden, mit geschütztem Leerzeichen.",
                                     "pruefer": "keiner; er lässt beides stehen"}]}}]},
    {"id": "tor", "titel": "Was rot ist", "probe": "Die Karte im Format 3x4 liegt bei.", "stufe": True,
     "standard": _je("sicher", "sicher"), "wahl": [
         {"id": "sicher", "titel": "nur Sicheres", "grund": "Rot ist, was der Prüfer allein richtig korrigiert. Vorschläge bleiben Hinweise."},
         {"id": "vorschlaege", "titel": "auch Vorschläge", "grund": "Jeder Vorschlag verlangt einen Entscheid, bevor etwas erscheint: strenger, mit mehr Handarbeit.",
          "profil": {"tor": "H"}}]},
    {"id": "satzbild", "titel": "Satzbild", "standard": _je("75", "75"), "wahl": [
        {"id": "75", "titel": "bis 75 Zeichen", "fassung": "Zeilen bis 75 Zeichen, im Browser gemessen.",
         "grund": "Obergrenze für Lesetext."},
        {"id": "65", "titel": "bis 65 Zeichen", "fassung": "Zeilen bis 65 Zeichen, im Browser gemessen.",
         "grund": "Nahe am Ideal von rund 66 Zeichen; gut für lange Texte.", "profil": {"satzbild": {"max": 65}}},
        {"id": "aus", "titel": "nicht messen", "fassung": "Zeilen, Rand und Umbruch bleiben ungeprüft.",
         "grund": "Für Häuser, die nur Text liefern und den Satz nicht führen.", "profil": {"satzbild": {"an": False}}}]},
]


class Fehler(ValueError):
    """Eine Antwort, die es nicht gibt; der Text sagt, welche es gibt."""


def frage(fid: str) -> dict:
    f = next((f for f in FRAGEN if f["id"] == fid), None)
    if f is None:
        raise Fehler(f"Frage ‹{fid}› gibt es nicht: " + ", ".join(f["id"] for f in FRAGEN))
    return f


def wahl(f: dict, wid: str) -> dict:
    w = next((w for w in f["wahl"] if w["id"] == wid), None)
    if w is None:
        raise Fehler(f"{f['id']}={wid} gibt es nicht: " + ", ".join(w["id"] for w in f["wahl"]))
    return w


def stueck(w: dict) -> dict:
    """Das Stück Profil einer Wahl, der Grund dort, wo das Schema ihn verlangt."""
    p, grund = {}, w["grund"]
    for k, v in w.get("profil", {}).items():
        if k in ("sprache", "gedankenstrich", "satzbild"):
            v = {**v, "grund": grund}
        elif k == "nie_melden":
            v = [{**n, "grund": grund} for n in v]
        p[k] = v
    return p


def kennung(titel: str) -> str:
    """id nach dem Schema aus dem Titel: ‹Müller & Söhne› → ‹mueller-soehne›."""
    s = titel.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("æ", "ae")):
        s = s.replace(a, b)
    s = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", s))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "hausstil"


def profil(sprache: str = "de", antworten: Optional[dict] = None, titel: str = "Hausstil",
           version: str = "1.0.0") -> dict:
    """Das Profil zu den Antworten {Frage: Wahl}; was fehlt, gilt als Standard."""
    if sprache not in SPRACHEN:
        raise Fehler(f"Hausstil für {sprache} gibt es noch nicht: " + ", ".join(SPRACHEN))
    antworten = antworten or {}
    for fid, wid in antworten.items():
        wahl(frage(fid), wid)
    d = {"$schema": SCHEMA, "id": kennung(titel), "titel": titel, "version": version,
         "regeln": mt.REGELN["version"]}
    for f in FRAGEN:
        wid = antworten.get(f["id"], f["standard"][sprache])
        if wid == f["standard"][sprache]:
            continue
        for k, v in stueck(wahl(f, wid)).items():
            if k == "sprache":
                da = d.setdefault("sprachen", {}).setdefault(sprache, {})
                grund = " ".join(g for g in (da.pop("grund", ""), v["grund"]) if g)
                da.update({**v, "grund": grund})
            elif isinstance(v, list):
                d.setdefault(k, []).extend(v)
            else:
                d[k] = v
    return d


# ------------------------------------------------------------------ Wirkung
def _lage(satz: Satz, text: str, fmt: str = "txt") -> list:
    return sorted({(f.rule, f.stufe) for f in satz.pruefen(text, fmt)})


def fassung(f: dict, w: dict, sprache: str) -> str:
    """Die Satzprobe, wie dieses Haus sie setzt (Vorschläge angenommen)."""
    if "fassung" in w:
        return w["fassung"]
    if f.get("stufe"):
        return f["probe"]
    p = Profil.aus_daten(profil(sprache, {f["id"]: w["id"]}))
    return Satz(p, sprache).reparieren(f["probe"], "txt", heuristisch=True)[0]


def lage(f: dict, w: dict, sprache: str) -> str:
    """Bei der Frage nach dem Tor: was die Probe auslöst, in Worten."""
    p = Profil.aus_daten(profil(sprache, {f["id"]: w["id"]}))
    namen = {"tor": "rot", "bericht": "Hinweis", "meldung": "Meldung"}
    return ", ".join(f"{r}: {namen[s]}" for r, s in _lage(Satz(p, sprache), f["probe"]))


def geaendert(f: dict, w: dict, sprache: str) -> list:
    """Die Beispiele der Regeldatei, die mit dem Entscheid anders ausgehen:
    [(Regel, bisher, neu, folge)]. Die Folge ist ‹korrigiert›, ‹bleibt stehen›
    (die falsche Vorlage geht jetzt durch) oder ‹rot› (nur die Stufe steigt)."""
    if w["id"] == f["standard"][sprache] or not w.get("profil") or f.get("hand"):
        return []
    ohne = Satz(None, sprache)
    mit = Satz(Profil.aus_daten(profil(sprache, {f["id"]: w["id"]})), sprache)
    aus = []
    for r in mt.REGELN["regeln"]:
        if r["pruefbar"] == "nein" or r.get("pruefer") == "satzbild":
            continue
        for b in r["beispiele"]:
            if "falsch" not in b or b["sprache"] not in ("*", "de", sprache):
                continue
            t, fmt = b["falsch"], b.get("format", "txt")
            alt, neu = (s.reparieren(t, fmt, heuristisch=True)[0] for s in (ohne, mit))
            if alt != neu:
                aus.append((r["id"], alt, neu, "bleibt stehen" if neu == t else "korrigiert"))
            elif _rot(ohne, t, fmt) != _rot(mit, t, fmt):
                aus.append((r["id"], t, t, "rot"))
    return list(dict.fromkeys(aus))


def _rot(satz, text, fmt):
    return [r for r, s in _lage(satz, text, fmt) if s == "tor"]


def wirkung(fid: str, wid: str, sprache: str) -> dict:
    """{bisher, neu, beispiele} zu einer Wahl; bisher ist der Satz ohne Profil."""
    f = frage(fid)
    w, st = wahl(f, wid), wahl(f, f["standard"][sprache])
    d = {"bisher": fassung(f, st, sprache), "neu": fassung(f, w, sprache), "beispiele": geaendert(f, w, sprache)}
    if f.get("stufe"):
        d["lage"] = {"bisher": lage(f, st, sprache), "neu": lage(f, w, sprache)}
    return d


def erneuern(alt: dict, neu: dict, sprache: str) -> dict:
    """Ein bestehendes Profil mit neuen Antworten. Was die Fragen nicht
    betreffen, bleibt: Ausnahmen von Hand, andere Sprachen, eigene Entscheide.
    Die Fassung steigt nur, wenn sich etwas ändert."""
    eigen = [stueck(w) for f in FRAGEN for w in f["wahl"]]
    ohne = lambda n: {k: v for k, v in n.items() if k != "grund"}
    muster = [ohne(n) for p in eigen for n in p.get("nie_melden", [])]
    ids = {x["id"] for p in eigen for x in p.get("entscheide", [])}
    d = {k: neu[k] for k in ("$schema", "id", "titel", "version", "regeln")}
    if "version" in alt:
        d["version"] = alt["version"]
    sprachen = {k: dict(v) for k, v in alt.get("sprachen", {}).items()}
    rest = {k: v for k, v in sprachen.pop(sprache, {}).items() if k not in ("anfuehrung", "uhrzeit")}
    if set(rest) - {"grund"}:
        sprachen[sprache] = rest
    for code, v in neu.get("sprachen", {}).items():
        sprachen[code] = {**sprachen.get(code, {}), **v}
    listen = {"nie_melden": [n for n in alt.get("nie_melden", []) if ohne(n) not in muster] + neu.get("nie_melden", []),
              "entscheide": [x for x in alt.get("entscheide", []) if x.get("id") not in ids] + neu.get("entscheide", [])}
    gefragt = {"tor", "gedankenstrich", "satzbild", "sprachen", *listen}
    for k, v in {**{k: v for k, v in alt.items() if k not in gefragt and k not in d},
                 "sprachen": sprachen, **{k: neu[k] for k in ("gedankenstrich", "tor", "satzbild") if k in neu},
                 **listen}.items():
        if v not in ({}, []):
            d[k] = v
    if {k: v for k, v in d.items() if k != "$schema"} != {k: v for k, v in alt.items() if k != "$schema"} and "version" in alt:
        gross, klein, _ = alt["version"].split(".")
        d["version"] = f"{gross}.{int(klein) + 1}.0"
    return d
