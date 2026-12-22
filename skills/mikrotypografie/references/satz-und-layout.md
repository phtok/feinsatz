# Ebene 3: Abstände im Satz (Laufweite, Wortabstand, Trennung, Umbruch)

Alle Werte sind **Richtwerte**. Sie hängen von Schrift, Schriftgrad, Zeilenlänge und Medium ab. Prüfe sie als Bereich, nicht als exakte Zahl. Einheit für Laufweite: 1/1000 Geviert (InDesign) bzw. `em` (CSS: `0.01em` = 10).

## 1 Laufweite (Tracking)

| Situation | Laufweite | CSS | Stufe bei Verstoß |
|---|---|---|---|
| Fließtext 9–12 pt, Text-Schnitt | 0 | `letter-spacing: 0` / `normal` | – |
| Kleine Grade ≤ 8 pt (Fußnoten, Legenden) | +10 … +30 | `0.01–0.03em` | H |
| Unterzeilen, Headlines 18–30 pt | −5 … −15 | `-0.005 – -0.015em` | H |
| Headlines 36–72 pt | −10 … −25 | `-0.01 – -0.025em` | H |
| Display > 72 pt | −20 … −40 (ggf. Display-Schnitt bzw. Optical Size) | | H |
| **Versalsatz** in Lesegrössen | **+50 … +100** (Bringhurst 2.1.6: 5–10 %) | `0.05–0.10em` | W |
| Versalsatz in Headlines | +20 … +60 | | W |
| Kapitälchen (`smcp`/`c2sc`) | +50 … +100 (Bringhurst 2.1.6) | `0.05–0.10em` | W |
| Negativsatz (hell auf dunkel), Bildschirm klein | +5 … +20 | | H |
| Gesperrte Auszeichnung (Gemeine) | +100 … +200, Wortabstand mitsperren | | – |
| **Gemeine im Fließtext gesperrt** | **verboten** | `letter-spacing > 0.02em` auf Fließtext | W |
| Ziffernfolgen (Telefon, IBAN) | 0 … +20 | | H |

Wenn ein Optical-Size-Feature (`opsz`) vorhanden ist, nutzt du zuerst dieses (`font-optical-sizing: auto`) und trackst erst danach.

**Automatisch prüfbar (CSS/InDesign-Export):**
- `text-transform: uppercase` / `font-variant-caps: all-small-caps` / Versal-Strings ohne positives `letter-spacing` → W
- `letter-spacing` positiv auf Selektoren für Fließtext (`p`, `li`, `body`) → W
- `letter-spacing` in `px` statt `em` → H (skaliert nicht mit dem Schriftgrad)
- Headlines ≥ 36 px mit `letter-spacing ≥ 0` → H
- Zentrierter Versalsatz mit positiver Laufweite und ohne Ausgleich des Nachlaufs (`margin-right: -<ls>` o. Ä.) → H

## 2 Wortabstand und Blocksatz

| Parameter | Minimum | Optimum | Maximum |
|---|---|---|---|
| Wortabstand (in % des Font-Leerzeichens) | 80 % | 100 % | 133 % (InDesign-Standard); besser 75/90/120 bei langen Zeilen |
| Zeichenabstand | −2 % | 0 % | +2 % (eher 0/0/0) |
| Glyphenskalierung | 98 % | 100 % | 102 % (nie mehr als ±3 %) |
| InDesign-Setzer | **Adobe-Absatzsetzer** (nicht Ein-Zeilen-Setzer) | | |

- **Flattersatz**: Wortabstand fest (Optimum), keine Zeichenabstands-Variation, Trennzone so wählen, dass der Rand ruhig ist (keine Treppen, keine Bäuche).
- **Blocksatz** nur ab etwa 45 Zeichen pro Zeile und nur mit Silbentrennung. Ohne Trennung entstehen Löcher und Gießbäche.
- Letzte Zeile eines Absatzes im Blocksatz: linksbündig, nicht ausgetrieben.

## 3 Silbentrennung

Eine Trennung ist ein Eingriff ins Wort: Der Leser setzt es über den Zeilenwechsel wieder zusammen. Sie lohnt sich nur, wo die Zeile ohne den Strich schlechter dasteht (MA12). Der häufigste Fehler ist nicht die fehlende, sondern die beiläufige Trennung: getrennt, weil das Programm es anbietet.

Rangfolge:
1. **Blocksatz** braucht Trennung, sonst reissen die Wortzwischenräume auf.
2. **Flattersatz** braucht sie nur stellenweise, wo die Lücke am Zeilenende sonst zu gross wird. Ganz ohne Trennung (englischer Flattersatz) geht es im Deutschen wegen der langen Wörter kaum.
3. **Überschriften, Titeleien, Namen, kurze Zeilen** werden nicht getrennt (MA10).

| Regel | Wert | Stufe |
|---|---|---|
| Kürzestes trennbares Wort | 6 Buchstaben (in schmalen Spalten 5) | H |
| Mindestens vor der Trennung | 3 Buchstaben (Duden erlaubt 2, etwa `Ei-mer`, `Ab-bau`; ein einzelner Vokal wird nie abgetrennt: nicht `A-bend`. Typografisch vermeiden.) | W |
| Mindestens nach der Trennung | 3 Buchstaben | W |
| Max. aufeinanderfolgende Trennungen | 2 im Lesetext, höchstens 3 (Bringhurst 2.4.3; Satzbild MA07 meldet ab 4) | W |
| Keine Trennung im letzten Wort eines Absatzes, einer Spalte, einer Seite | | W |
| Keine Trennung von Eigennamen, Abkürzungen, Zahlen, URLs, E-Mail | Namensliste als Tabu-Liste an den Trenner | W |
| Sinnentstellende Trennungen vermeiden (`Urin-stinkt` statt `Ur-instinkt`, `Spargel-der` statt `Spar-gelder`, `bein-halten` statt `be-inhalten`, `Drucker-zeugnis` statt `Druck-erzeugnis`, `Fluch-torte` statt `Flucht-orte`) | Ausschlussliste, nie vollständig (MA13) | W |
| Trennung an Wortfugen bevorzugen (`Druck-erzeugnis` statt `Drucker-zeugnis`) | Trennmuster mit Gewichtung, `&shy;` | H |
| Mindestgewinn: nur trennen, wenn die Zeile spürbar besser schliesst (rund eine Silbe) | Umbruch rechnen | H |
| Bindestrich-Wörter nur am Bindestrich trennen | | W |
| Trennung in Versalzeilen, Headlines, Marginalien vermeiden | Satzbild MA10 | W |

CSS: `hyphens: auto; hyphenate-limit-chars: 6 3 3; -webkit-hyphenate-limit-before: 3; -webkit-hyphenate-limit-after: 3;` plus `lang="de"` auf `<html>`. Fehlt `lang`, trennt der Browser nicht (MA08, F).

`hyphens: auto` liefert nur die Trennmuster (Liangs Algorithmus): wo getrennt werden *darf*, nicht ob es *soll*. Leiter, Schlusswort, Mindestgewinn und sinnentstellende Stellen kennen die Muster nicht; wer sie einhalten will, rechnet den Umbruch selbst. Im Browser begrenzt höchstens `hyphenate-limit-lines` die Leiter, wo es unterstützt wird.

Was Profilwahl bleibt, nicht Regel: Vor- und Nachname im Fliesstext binden (Hausprofile binden sie nur in Namenslisten, weil der Block auf schmalen Bildschirmen Löcher reisst) und ‹je Folge› binden. Artikel und Präpositionen nie ans nächste Wort binden (LZ11): Gegen Cliffhanger hilft rechnen, nicht binden (`browser/umbruch.js`, MA09).

## 4 Umbruch (Zeilen, Spalten, Seiten)

| Regel | Prüfung | Stufe |
|---|---|---|
| (Browser) | `orphans`/`widows` und `text-wrap: pretty` fehlen in Firefox (MDN, 12/2026); `hanging-punctuation` nur Safari | | – |
| **Schusterjunge** (erste Absatzzeile allein am Spalten- oder Seitenende) | Absatz-Optionen „Nicht trennen von ersten 2 Zeilen“, CSS `orphans: 2` | W |
| **Hurenkind** (letzte Absatzzeile allein am Spalten- oder Seitenanfang) | „Nicht trennen von letzten 2 Zeilen“, CSS `widows: 2` | F |
| Überschrift allein am Seitenende | „Nicht trennen von nächsten 2 Zeilen“, `break-after: avoid` | F |
| Sehr kurze Ausgangszeile (< 4 Zeichen oder < 10 % der Zeilenlänge, „Witwe“ im Sinne von engl. *runt*) | `text-wrap: pretty` / manuell | H |
| Mehr als 3 Zeilen hintereinander mit Trennstrich | „Trennstriche“ ≤ 2; Satzbild MA07 | W |
| Gleiche Wörter oder Silben übereinander am Zeilenanfang bzw. -ende („Stapel“) | Satzbild MA11 (Wörter); Abhilfe `browser/umbruch.js` | H |
| **Cliffhanger**: kleines Wort (Artikel, Präposition, Konjunktion) am Zeilenende, die nächste Zeile endet links davon | Satzbild MA09; Abhilfe `browser/umbruch.js`, nicht binden | W |
| **Nase**: Im Flattersatz ragt eine Zeile deutlich über die davor und die danach hinaus | Satzbild MA16 (über 4,5 % der Spalte); Abhilfe `browser/umbruch.js` | H |
| Headlines ausgeglichen umbrechen, nach Sinneinheiten | `text-wrap: balance` | H |
| Kein Umbruch zwischen den Bestandteilen aus dem Lexikon (`LEXIKON.md`) | Leerzeichenart | W |

## 5 Zeilenlänge, Zeilenabstand, Absatz

| Parameter | Richtwert | Stufe |
|---|---|---|
| Zeichen pro Zeile (inkl. Leerzeichen) | 45–75, optimal 55–70; in Spalten 35–45 | W außerhalb 35–90 |
| Zeilenabstand (Durchschuss) Fließtext | 120–145 % des Schriftgrads; je länger die Zeile, desto mehr | W außerhalb 115–170 % |
| Zeilenabstand Headlines | 95–115 % | H |
| CSS `line-height` | einheitenlos (`1.4`), nicht `px` | H |
| Absatzkennzeichnung | **entweder** Einzug **oder** Abstand, nicht beides | W |
| Erstzeileneinzug | 1 Geviert (bis 1 Zeilenabstand). Kein Einzug nach Überschrift, Leerzeile, Abbildung oder am Spaltenanfang. | W |
| Absatzabstand (wenn verwendet) | ½ oder 1 Zeilenabstand (Registerhaltigkeit: ganze Zeile oder Grundlinienraster) | H |
| Abstand Überschrift | oben größer als unten (Nähe zum zugehörigen Text) | W |
| Spaltenabstand | ≥ 1 Zeilenabstand, typ. 1–2 Geviert | W |
| Register | Zeilen benachbarter Spalten und Vorder-/Rückseite auf demselben Grundlinienraster | H |

## 6 Optischer Randausgleich (hängende Interpunktion)

- Satzzeichen und Buchstaben mit viel Weißraum (`„ “ ‚ ‘ » « - – . , : ; A V W T Y`) ragen leicht über die Satzkante, damit der Rand optisch gerade wirkt.
- Volle Hängung: Anführungen, Punkt, Komma, Bindestrich (100 %). Teilhängung: `A V W T Y O` (5–20 %).
- InDesign: Textabschnitt › „Optischer Randausgleich“, Größe = Schriftgrad. LaTeX: `microtype` (protrusion). CSS: `hanging-punctuation: first allow-end last;` (bisher nur Safari). Sonst ein negativer `text-indent` für Absätze, die mit `„` beginnen.
- Prüfbar: Ist die Option aktiv? (InDesign IDML: `OpticalMarginAlignment="true"`; LaTeX: `\usepackage{microtype}`.)

## 7 Ziffern

| Situation | Ziffern | OpenType | CSS |
|---|---|---|---|
| Fließtext (Antiqua) | Mediäval-/Minuskelziffern, proportional | `onum pnum` | `font-variant-numeric: oldstyle-nums proportional-nums` |
| Fließtext mit vielen Versalien und Akronymen, Grotesk | Versalziffern, proportional | `lnum pnum` | |
| Tabellen, Preislisten, Inhaltsverzeichnis-Seitenzahlen | Versalziffern, **tabellarisch** | `lnum tnum` | `tabular-nums lining-nums` |
| Versalsatz | Versalziffern + `case` | `case lnum` | `font-feature-settings: "case"` |
| Brüche | `frac` | | `diagonal-fractions` |
| Hoch-/Tiefstellung (Fußnoten, Formeln) | `sups`/`subs`/`sinf`, nicht skaliert | | `font-variant-position` |

Automatisch prüfbar: `table`, `td` und `.price` ohne `tabular-nums` → W; synthetisch hochgestellte Fußnotenziffern (`<sup>` ohne `font-variant-position: super`) → H.

## 8 Render-Prüfung (Satzbild automatisch messen)

Was nur am gesetzten Ergebnis messbar ist, lässt sich im Browser mit Playwright prüfen:
1. Seite rendern; für jeden Absatz die Zeilen über `Range.getClientRects()` ermitteln.
2. **Zeichen pro Zeile** zählen → Abschnitt 5.
3. **Wortabstände je Zeile** im Blocksatz: Zeilenbreite minus Wortbreiten geteilt durch die Lückenzahl; Verhältnis zum Normalabstand > 1,5 → „Loch“.
4. **Gießbäche**: Lücken in aufeinanderfolgenden Zeilen, deren x-Positionen innerhalb eines Wortabstands übereinanderliegen, über ≥ 3 Zeilen → Hinweis.
5. **Trennstriche in Folge**: ein Wort, dessen Kästen (`Range.getClientRects()`) über zwei Zeilen laufen, ist getrennt; mehr als drei in Folge → MA07. Im Titel schon eines → MA10.
6. **Cliffhanger und Stapel**: erstes und letztes Wort je Zeile aus den Wortkästen → MA09, MA11. **Nase**: rechte Ränder dreier Zeilen vergleichen → MA16.
7. **Ausgangszeile**: Breite der letzten Zeile < 10 % der Satzbreite oder < 1 Wort mit ≤ 4 Zeichen.
8. **Hurenkinder** bei Spalten oder Paginierung (`columns`, Print-CSS): erste Zeile einer Spalte ist die letzte des Absatzes.
Für PDFs gilt dasselbe Prinzip mit `pdfplumber` (Wortpositionen je Zeile).
