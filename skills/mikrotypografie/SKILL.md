---
name: mikrotypografie
description: Mikrotypografie nach /feinsatz – Leerzeichenarten (geschützt, schmal, Haarspatium), Abkürzungen, Zahl und Einheit, Striche, Anführungen, Apostroph, Auslassungspunkte, Versalien; dazu Kerning und Zurichtung einer Schrift, Laufweite, Wortabstand, Trennung und Umbruch. Verwenden bei „Mikrotypografie“, „Feinsatz“, „typografisch korrekt“, „Satzregeln“, „Leerzeichen prüfen“, „z. B. schmal“, „Gedankenstrich“, „Halbgeviertstrich“, „Anführungszeichen“, „Guillemets“, „Tausendertrennung“, „Kerning“, „Unterschneidung“, „Laufweite“, „Font prüfen“, beim Lektorat oder Satz von Texten für Web, Druck, InDesign, LaTeX oder Markdown, und wenn Text in einem Repo typografisch sauber werden soll.
---

# Mikrotypografie

Das Wissen hinter `/feinsatz`. Drei Ringe:

| Ring | Was | Wer entscheidet | Werkzeug |
|---|---|---|---|
| 1 Tor | Abstände, Striche, Anführung, Abkürzungen, Zahl und Einheit, Versalien | die Regel | `feinsatz check`, `feinsatz fix` |
| 2 Schrift | Zurichtung, Kerningpaare, Kollisionen, Breite der Leerzeichen-Glyphen | Schriftgestaltung | `feinsatz schrift <datei>` |
| 3 Urteil | Schriftwahl, Komposition, Hierarchie, Laufweite und Trennung im Einzelfall | das Auge | dieses Skill, Agentin **typografin** |

Ins Tor kommt nur Ring 1. Was Ring 2 und 3 sagen, ist Bericht, nie Abbruch.

## Werkzeug

`feinsatz` kommt mit dem Plugin (Python ab 3.10, nur Standardbibliothek).
Findet die Shell es nicht: `python3 "${CLAUDE_PLUGIN_ROOT}/bin/feinsatz"`.

```sh
feinsatz check [pfad …]            # Tor: Exit 1 bei Fund
feinsatz check --alle --json       # auch Hinweise (H) und Meldungen (M), mit Ort und Ersatz
feinsatz fix [pfad …]              # sichere Korrekturen (Stufe A) schreiben
feinsatz fix --heuristisch …       # auch H, nur auf ausdrücklichen Auftrag
printf '%s' "z.B. 10kg" | feinsatz fix -          # Text über stdin
feinsatz regel AB01                # eine Regel erklären
feinsatz melden text.md:12         # Fehlalarm melden: Issue-Link, sendet nichts
feinsatz ausnahme text.md:12 --grund "Produktname"   # Stelle ausnehmen (nie_melden)
feinsatz schrift Schrift.otf       # Ring 2 (pip install fonttools uharfbuzz)
feinsatz profil --fragen           # Hausstil: acht Fragen; festlegen mit --antwort frage=wahl
feinsatz init [--claude]           # feinsatz.json, CI, Plugin fürs Repo
```

Sprachen: `de`, `de-CH`, `de-AT`, `en`, `en-GB`, `fr`, `fr-CH` (`--sprache`,
sonst `feinsatz.json`, in HTML `<html lang>`; je Element `lang`, unbekannte
Region wie die Hauptsprache, unbekannte Sprache nur sprachneutral). Formate: Markdown, HTML,
LaTeX, Text (`--format`). Code, Adressen, Pfade und Versionsnummern bleiben
frei; `feinsatz: aus` auf einer Zeile oder `data-feinsatz="aus"` im HTML
nimmt Stellen aus. Ein **Profil** hält die Entscheide eines Hauses fest
(Anführung, Uhrzeit, was rot ist, schmal als `nbsp`, Regeln aus, Stellen nie
melden); es ändert keine Regel.

**Fehlalarm**: Trifft ein Fund nicht zu, nicht still um ihn herum arbeiten.
Fürs Projekt `feinsatz ausnahme <datei>:<zeile> --grund "…"` vorschlagen,
für alle `feinsatz melden <datei>:<zeile>` (vorausgefüllter Link; der Text
bleibt beim Nutzer, die Stelle kommt nur mit `--stelle` in den Link).
Absenden und Ausnahmen schreiben nur auf Auftrag.

## Arbeitsablauf

1. **Kontext klären**, fragen, wenn er nicht erkennbar ist: Sprache und
   Region (die Regeln unterscheiden sich stark: `references/sprachen.md`),
   Ausgabe (Unicode, HTML, LaTeX, InDesign, Markdown: davon hängt ab, **wie**
   ein Zeichen geschrieben wird), Schrift (hat sie U+202F? `feinsatz schrift`
   beantwortet das), Ziel (Bericht oder Korrektur: ohne Auftrag nur Bericht).
2. **Text** (Ring 1): `feinsatz check --hinweise`. Jeder Fund trägt eine
   Stufe: **A** sicher automatisch, **H** heuristisch (Kontext lesen),
   **M** Hinweis, der Mensch entscheidet. H nie blind übernehmen.
3. **Schrift** (Ring 2), wenn eine Fontdatei vorliegt: `feinsatz schrift`
   mit `--gap 0.02`, `--pairs "Tä,„T"`, `--var wght=700`, `--proof proof.html`,
   `--json`. Grenzwerte und kritische Paare: `references/font-kerning.md`.
4. **Satz** (Ring 3): CSS, InDesign-Absatzformat oder LaTeX-Präambel mit
   den Sollwerten in `references/satz-und-layout.md` vergleichen; Bausteine
   in `references/umsetzung.md`.
5. **Bericht**:
   ```
   ## Mikrotypografie: <Datei>
   Sprache: de-CH · Ausgabe: HTML · Schrift: <Name> (U+202F: ja)
   Tor: 12 · Hinweise: 7
   ### Tor
   - Z. 14 [AB01] „z. B.“ → „z. B.“ (schmal, geschützt)
   ### Nicht automatisch entscheidbar
   - Z. 33 [AU03] „Ich weiss nicht…“: fehlt ein ganzes Wort (dann Abstand vor „…“) oder nur ein Wortteil?
   ```

## Die wichtigsten Regeln (Deutsch)

Vollständig mit IDs, Belegen und Beispielen: `LEXIKON.md` im Plugin
(`${CLAUDE_PLUGIN_ROOT}/LEXIKON.md`), erzeugt aus
`feinsatz/regeln/regeln.json`, der einzigen Quelle.

| Fall | Falsch | Richtig | Zeichen |
|---|---|---|---|
| Mehrteilige Abkürzung | `z.B.`, `z. B.` (umbrechbar) | `z B.` | U+202F |
| Zahl und Einheit | `10kg`, `5%` | `10 kg`, `5 %` | U+202F (oder U+00A0) |
| Temperatur und Winkel | `20°C`, `90 °` | `20 °C`, `90°` | U+202F vor °C, Winkel ohne |
| Tausender ab 5 Stellen | `12345 €` | `12 345 €` | U+202F |
| Paragraf, Nr., S., Abb. | `§5`, `Nr.3` | `§ 5`, `Nr. 3` | U+202F / U+00A0 |
| Datum ausgeschrieben | `7. Dezember` (umbrechbar) | `7. Dezember` | U+00A0 |
| Gedankenstrich | `Wort - Wort` | `Wort – Wort` | U+00A0 + U+2013 + Leerzeichen |
| Bis-Strich | `10-12 Uhr` | `10–12 Uhr` | U+2013 ohne Abstand |
| Minus, Mal | `-5`, `3x4` | `−5`, `3 × 4` | U+2212, U+00D7 |
| Anführung | `"Text"` | `„Text“`, `»Text«`, de-CH `«Text»` | U+201E U+201C / U+00BB U+00AB |
| Apostroph | `geht's` | `geht’s` | U+2019 |
| Auslassung | `...` | `…` | U+2026, Abstand nach Bedeutung |
| Doppelte Leerzeichen | `Wort  Wort` | `Wort Wort` | ein U+0020 |
| Vor Satzzeichen | `Wort !` | `Wort!` | kein Abstand (ausser Französisch) |
| Initialen | `J.R.R. Tolkien` | `J. R. R. Tolkien` | U+202F |
| Versalien | KAPITEL, Laufweite 0 | KAPITEL, +5 bis +10 % | letter-spacing |

## Leerzeichen nach Ausgabeformat

| Bedeutung | Unicode | HTML | LaTeX | InDesign | Umbrechbar |
|---|---|---|---|---|---|
| Wortabstand | U+0020 | ` ` | ` ` | ` ` | ja |
| geschützt | U+00A0 | `&nbsp;` | `~` | `~S` | nein |
| schmal geschützt | U+202F | `&#8239;` | `\,` | `~<` + GREP-Stil „Kein Umbruch“ | nein |
| Thin Space | U+2009 | `&thinsp;` | `\,` | `~<` | **ja**, Vorsicht |
| Haarspatium | U+200A | `&hairsp;` | `\hspace{0.04em}` | `~\|` | ja |
| Ziffernbreite | U+2007 | `&numsp;` | `\phantom{0}` | `~/` | nein |
| Wortverbinder | U+2060 | `&NoBreak;` | – | GREP-Stil „Kein Umbruch“ | – |
| Ligatur trennen | U+200C | `&zwnj;` | `"\|` (babel) | Ligaturen aus | – |
| weiches Trennzeichen | U+00AD | `&shy;` | `\-` | `~-` | – |
| geschützter Bindestrich | U+2011 | `&#8209;` | `"~` (babel) | `~~` | nein |

U+2009 ist umbrechbar. Für „z. B.“ oder „10 kg“ braucht es U+202F; fehlt
es in der Schrift, U+00A0 (Profil: `"schmal": {"zeichen": "nbsp"}`).

## Was sich nicht automatisieren lässt

Immer als Hinweis, nie still korrigieren:

- **Kerningpaare im Urteil**: Das Werkzeug misst Abstände und Kollisionen;
  ob ein Paar gut aussieht, entscheidet das Auge in Testwörtern.
- **Auslassungspunkte**: ganzes Wort (`Er sagte …`) oder Wortteil (`Verfl…`).
- **Bindestrich oder Strich** bei Namen: „Müller-Lüdenscheidt“ oder „Köln–Bonn“.
- **Ligaturen an Wortfugen**, **sinnentstellende Trennungen**.
- **Satzbild** (Löcher, Giessbäche, Grauwert): nur am gerenderten Ergebnis;
  `browser/satzbild.mjs` im Plugin misst die Familie MA: Zeilenmass, Umbruch (Trennleiter, Cliffhanger, Nase, getrennte Titel, Stapel), Rand, Durchschuss, Sprache (Node, `playwright-core`). Gegen Cliffhanger `browser/umbruch.js` einbinden: rechnen statt binden.

## Referenzen (bei Bedarf laden)

- `references/sprachen.md`: de-DE, de-AT, de-CH, en-US, en-GB, fr.
- `references/font-kerning.md`: Ring 2, Zurichtung, kritische Paare, Grenzwerte.
- `references/satz-und-layout.md`: Laufweite nach Grad, Wortabstand, Trennung, Umbruch, Zeilenabstand, Ziffern.
- `references/umsetzung.md`: Bausteine für CSS, InDesign (GREP), LaTeX (microtype, babel), Pandoc.
- `references/recherche-2026-12.md`: Belege (DIN 5008:2020, Bundeskanzlei, Unicode, MDN, FontBakery, Bringhurst). Bei Widerspruch gilt die Recherche.

## Grundsätze

- **Zurichtung vor Kerning, Kerning vor Laufweite.**
- **Kerning ist Ausnahme-Korrektur.** Tausende grosse Paare sprechen für schlechte Zurichtung.
- **Tabellenziffern nie unterschneiden.** **Gemeine nie sperren** (ausser Sperrung als Auszeichnung); Versalien und Kapitälchen leicht sperren.
- **Konsistenz vor Einzelfall**: eine Konvention je Dokument.
- **Normen**: DIN 5008, Duden, Schreibweisungen der Bundeskanzlei (für die
  Schweiz massgeblich), DIN 1333 und SI-Broschüre; Praxis nach Forssman/de
  Jong, *Detailtypografie*. Wo Büronorm und Buchtypografie abweichen, sag es
  und folge dem Medium.
