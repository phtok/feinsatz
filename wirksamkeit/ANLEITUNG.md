# Anleitung für die korrigierende Person

Du setzt einen Text so, wie er richtig ist. Deine Fassung ist der Massstab, an dem /feinsatz und andere Werkzeuge gemessen werden. Darum zählt dein Urteil, nicht das der Regeldatei.

## Von Hand

- Kein Prüfprogramm, kein Sprachmodell, keine automatische Korrektur im Editor. Auch nicht zur Kontrolle am Schluss.
- Schau vorher nicht nach, was /feinsatz zu diesem Text sagt.
- Nachschlagewerke sind erlaubt. Notier, welche.

## Was du änderst

Nur Mikrotypografie: Leerzeichen, Striche, Anführungen, Auslassungspunkte, Abkürzungen, Zahlen und Einheiten. Wortlaut, Rechtschreibung und Zeilen bleiben, wie sie sind, auch wenn sie falsch sind.

Unberührt bleiben Code, Tags, Adressen und alles mit `data-feinsatz="aus"`. Die richtige Fassung hat gleich viele Zeilen wie das Original.

## Unsichtbare Zeichen

| Zeichen | Name | Unicode |
|---|---|---|
| ⍽ | geschütztes Leerzeichen | U+00A0 |
| ⸱ | schmales geschütztes Leerzeichen | U+202F |

⍽ und ⸱ sind nur Stellvertreter zum Lesen. In der Datei müssen die echten Zeichen stehen; stell deinen Editor so ein, dass er sie anzeigt.

## Wenn du zweifelst

- **Beides geht**: Setz, was du bevorzugst, und trag die Stelle in `text.json` unter `stellen` mit `offen` und dem Grund ein. Sie zählt dann weder richtig noch falsch.
- **Du weisst die Regel**: Trag sie mit `regel` ein, wenn du magst. Nötig ist es nicht.
- **Eine Passage darf niemand anfassen**, etwa ein Zitat: Schreib ihren Wortlaut unter `unversehrt`.

## Ablauf

1. Original kopieren, die Kopie heisst `richtig` mit derselben Endung.
2. Ganz durchgehen und setzen. Am nächsten Tag noch einmal lesen.
3. In `text.json` eintragen: `wer`, `am`, `"hilfsmittel": "keine"`. Alle Felder: [README.md](README.md).
4. `python3 wirksamkeit/messen.py --pruefen` laufen lassen. Der Befehl prüft nur die Ablage und verrät keine Funde.

Korrigieren zwei Personen denselben Text, arbeiten sie getrennt. Wo sie sich nicht einig werden, ist die Stelle offen.
