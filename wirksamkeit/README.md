# Wirksamkeit messen

Das Messgerät steht, gemessen ist noch nichts. Die Texte in `prueflinge/` sind selbst gebaut und prüfen das Gerät; sie sagen nichts darüber, wie gut /feinsatz ist. Darum steht hier keine Trefferquote. Dafür braucht es einen Korpus, den eine Fachperson unabhängig und von Hand korrigiert hat ([ANLEITUNG.md](ANLEITUNG.md)).

| Frage | Befehl |
|---|---|
| Welche Eingriffe sind richtig, welche falsch, was fehlt? | `python3 wirksamkeit/messen.py` |
| Und Typopo, SmartyPants an denselben Texten? | `python3 wirksamkeit/messen.py --werkzeug alle` |
| Was setzt die neue Fassung anders als die letzte getaggte? | `python3 wirksamkeit/versionswechsel.py` |
| Was ändert `umbruch.js` am Satzbild? | `node wirksamkeit/satzbild.mjs` |
| Was zeigen Vor- und Nachtest mehrerer Personen? | `python3 wirksamkeit/lernen.py antworten/*.json` |
| Wie steht es um mein Projekt? | `feinsatz stand` |

## Korpus

Je Text ein Ordner in `korpus/` (noch leer) mit drei Dateien: Original, richtige Fassung, `text.json`. Die Prüflinge in `prueflinge/` haben dasselbe Format und `"art": "pruefling"`.

```json
{
  "art": "korpus",
  "titel": "Worum es geht",
  "quelle": "Woher der Text kommt",
  "lizenz": "CC-BY-4.0",
  "nachweis": "Wo die Lizenz oder die Einwilligung steht",
  "sprache": "de-CH",
  "original": "original.md",
  "richtig": "richtig.md",
  "korrektur": {"wer": "Name oder Kürzel", "am": "2027-01-15", "hilfsmittel": "keine"},
  "stellen": [
    {"text": "am Mo. - Fr.", "regel": "ST03"},
    {"text": "...", "nr": 2, "offen": "mit oder ohne Abstand, beides geht"}
  ],
  "unversehrt": ["le mot « juste »"]
}
```

| Feld | Was |
|---|---|
| `lizenz` | `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `MIT`, `gemeinfrei` oder `Einwilligung`; ohne geklärte Lizenz kommt kein echter Text ins Repo |
| Format | aus der Endung: `.md`, `.html`, `.txt` |
| `korrektur` | im Korpus nur mit `"hilfsmittel": "keine"`: weder der Kern noch ein Sprachmodell schreibt die richtige Fassung |
| `stellen` | freiwillig: `regel` ordnet eine übersehene Stelle zu, `offen` lässt mehrere Fassungen gelten; `nr` zählt gleiche Stellen im Text |
| `unversehrt` | Wortlaut, den kein Werkzeug ändern darf, zum Beispiel ein Zitat |

`python3 wirksamkeit/messen.py --pruefen` prüft Ablage und Angaben.

## Was gezählt wird

Eine Stelle ist eine zusammenhängende Änderung vom Original zur richtigen Fassung; jedes Anführungszeichen zählt für sich.

| Urteil | Heisst |
|---|---|
| richtig | das Werkzeug setzt die Stelle wie die richtige Fassung |
| falsch | es ändert, was stehen bleiben soll, oder setzt eine andere Fassung |
| gemeldet | es zeigt auf die Stelle, ohne Fassung |
| übersehen | es tut nichts |
| offen | mehrere Fassungen gelten; zählt weder richtig noch falsch |

Bei /feinsatz stehen A (`fix` ändert von selbst) und H (Vorschlag) getrennt: Ein falsches A steht im Text, ein falsches H lehnt jemand ab. Gezählt wird je Regel und je Sprache und Format. Dazu prüft ein eigener Leser, nicht der Kern, ob Code, Tags, Adressen und Ausgenommenes Zeichen für Zeichen bleiben. `--stellen <text>` zeigt jede Stelle.

## Prüflinge

| Ordner | Prüft |
|---|---|
| `theaterprogramm` | aus `de` wird `de-CH`, schmale Spalten |
| `redaktion` | französisches Zitat im deutschen Artikel bleibt unversehrt |
| `edition` | diplomatische Passagen mit `data-feinsatz="aus"` bleiben bytegleich, die Einleitung wird geprüft |
| `blinde-stellen` | Fehler, die der Kern bekanntermassen übersieht |
| `randnotiz-en` | Englisch, reiner Text: hier lassen sich alle Werkzeuge vergleichen |

Alle Texte sind für diesen Zweck geschrieben; Häuser, Personen und Werke sind erfunden.

## Vergleich

Festgehalten sind Typopo 3.2.0 und SmartyPants 0.2.2 (npm); eine andere Fassung lehnt `vergleich.mjs` ab.

```sh
npm install --no-save typopo@3.2.0 smartypants@0.2.2
python3 wirksamkeit/messen.py --werkzeug alle
```

Jedes Werkzeug bekommt nur Texte, für die es gebaut ist; bei den andern steht der Grund. Typopo liest reinen Text, SmartyPants reinen Text und HTML und setzt nur englische Anführungen. `data-feinsatz="aus"` kennt nur /feinsatz: Dass SmartyPants in der Edition Ausgenommenes ändert, liegt daran. Geschützte Leerzeichen setzt SmartyPants nicht, Typopo wählt sie zum Teil anders; solche Unterschiede stehen einzeln. Der ausführliche Abgleich mit Typopo: [docs/typopo.md](../docs/typopo.md).

[Vale](https://docs.vale.sh) ist kein Mitbewerber, sondern Vorbild für den Ablauf:

| Vale | /feinsatz |
|---|---|
| Stufen `suggestion`, `warning`, `error`; nur `error` lässt den Lauf scheitern | A ist Tor, H und M sind Bericht |
| Regeln als YAML-Pakete, mit fester Fassung geteilt | eine Regeldatei mit Fassung, dazu das Profil |
| Wortlisten für Ausnahmen, Regeln einzeln abschaltbar | `nie_melden` mit Grund, `aus` |
| GitHub Action zeigt standardmässig nur geänderte Zeilen | zeigt alle Funde der Datei |

## Versionswechsel

Die letzte getaggte und die neue Fassung setzen denselben Bestand: Prüflinge, Korpus, alle Beispiele der Regeldatei. Jede Differenz steht im Bericht. Ändert die neue Fassung Geschütztes, das die alte in Ruhe liess, endet der Lauf mit Exit 1; so läuft er in `pruefen.yml` und noch einmal in `version.yml`, bevor ein Tag gesetzt wird.

## Satzbild

Dieselben Seiten bei 375, 812 und 1440 Pixeln, je mit und ohne `umbruch.js`: Cliffhanger, Nasen, Stapel, Zeilen, Streuung der Zeilenlängen. `umbruch.js` rechnet gegen die ersten drei; dass sie zurückgehen, zeigt nur, dass es tut, was es soll. Die Streuung kann dabei steigen.

Ob Lesende den gerechneten Umbruch ruhiger finden, zeigt erst der blinde Paarvergleich. Vorbereitet ist er: `--paare <ordner>` legt den Bogen mit zufälligen Seiten an und den Schlüssel getrennt daneben. Durchgeführt ist er nicht.

## Lernen

Wer in der [Setzerlehre](https://fein.saetzerei.com/setzerlehre) beide Tests gemacht hat, sieht das eigene Ergebnis im Browser und kann die Antworten herunterladen; gesendet wird nichts. `lernen.py` fasst mehrere solche Dateien zusammen: Treffer und Fehlalarme getrennt, nach Reihenfolge der Bögen. Unter 20 Personen nennt es nur Zahlen, keine Mittelwerte. Ohne Vergleichsgruppe belegt auch ein Zuwachs keine Wirkung.

## Alltag

```sh
feinsatz stand
feinsatz stand --json >> stand.jsonl     # eine Zeile je Lauf
gh api 'repos/<konto>/<repo>/actions/workflows/<datei>/runs?per_page=50' | feinsatz stand --ci -
```

Funde je 1000 Zeichen Lesetext, Anteil, den `fix` behebt, Anteil der Ausnahmen (`nie_melden`, Vermerk, `data-feinsatz="aus"`), Dauer der Prüfung und des CI. Regeln, die ein Profil ganz abwählt, zählen nicht als Ausnahme.
