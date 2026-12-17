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

| Regel | Wert | Stufe |
|---|---|---|
| Kürzestes trennbares Wort | 6 Buchstaben (in schmalen Spalten 5) | H |
| Mindestens vor der Trennung | 3 Buchstaben (Duden erlaubt 2, etwa `Ei-mer`, `Ab-bau`; ein einzelner Vokal wird nie abgetrennt. Typografisch vermeiden.) | W |
| Mindestens nach der Trennung | 3 Buchstaben | W |
| Max. aufeinanderfolgende Trennungen | 2 (höchstens 3) | W |
| Keine Trennung im letzten Wort eines Absatzes, einer Spalte, einer Seite | | W |
| Keine Trennung von Eigennamen, Abkürzungen, Zahlen, URLs, E-Mail | | W |
| Sinnentstellende Trennungen vermeiden (`Urin-stinkt`, `Spar-gelder` statt `Spargel-der`, `beinhal-ten` statt `bein-halten`) | Ausschlussliste | W |
| Trennung an Wortfugen bevorzugen (`Druck-erzeugnis` statt `Drucker-zeugnis`) | Trennmuster mit Gewichtung, `&shy;` | H |
| Bindestrich-Wörter nur am Bindestrich trennen | | W |
| Trennung in Versalzeilen, Headlines, Marginalien vermeiden | | H |

CSS: `hyphens: auto; hyphenate-limit-chars: 6 3 3; -webkit-hyphenate-limit-before: 3; -webkit-hyphenate-limit-after: 3;` plus `lang="de"` auf `<html>`. Fehlt `lang`, trennt der Browser nicht (F).

## 4 Umbruch (Zeilen, Spalten, Seiten)

| Regel | Prüfung | Stufe |
|---|---|---|
| (Browser) | `orphans`/`widows` und `text-wrap: pretty` fehlen in Firefox (MDN, 12/2026); `hanging-punctuation` nur Safari | | – |
| **Schusterjunge** (erste Absatzzeile allein am Spalten- oder Seitenende) | Absatz-Optionen „Nicht trennen von ersten 2 Zeilen“, CSS `orphans: 2` | W |
| **Hurenkind** (letzte Absatzzeile allein am Spalten- oder Seitenanfang) | „Nicht trennen von letzten 2 Zeilen“, CSS `widows: 2` | F |
| Überschrift allein am Seitenende | „Nicht trennen von nächsten 2 Zeilen“, `break-after: avoid` | F |
| Sehr kurze Ausgangszeile (< 4 Zeichen oder < 10 % der Zeilenlänge, „Witwe“ im Sinne von engl. *runt*) | `text-wrap: pretty` / manuell | H |
| Mehr als 3 Zeilen hintereinander mit Trennstrich | „Trennstriche“ ≤ 2 | W |
| Gleiche Wörter oder Silben übereinander am Zeilenanfang bzw. -ende („Stapel“) | Render-Prüfung | H |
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
5. **Trennstriche in Folge**: Zeilen mit Ende `-` (bzw. `hyphens`-Umbruch über die Differenz von Range-Text und Zeilenende).
6. **Ausgangszeile**: Breite der letzten Zeile < 10 % der Satzbreite oder < 1 Wort mit ≤ 4 Zeichen.
7. **Hurenkinder** bei Spalten oder Paginierung (`columns`, Print-CSS): erste Zeile einer Spalte ist die letzte des Absatzes.
Für PDFs gilt dasselbe Prinzip mit `pdfplumber` (Wortpositionen je Zeile).
