# Umsetzung: CSS, InDesign, LaTeX, Pipeline

## CSS-Basis (Web)

```css
html { font-kerning: normal; }              /* „auto“ kann Kerning bei kleinen Graden abschalten */
body {
  font-variant-ligatures: common-ligatures contextual;
  font-variant-numeric: oldstyle-nums proportional-nums; /* bei Antiqua-Fließtext */
  font-optical-sizing: auto;
  hyphens: auto;                              /* braucht <html lang="de"> */
  hyphenate-limit-chars: 6 3 3;
  -webkit-hyphenate-limit-before: 3;
  -webkit-hyphenate-limit-after: 3;
  text-wrap: pretty;                          /* vermeidet sehr kurze Ausgangszeilen */
  hanging-punctuation: first allow-end last;  /* Safari */
  line-height: 1.45;
  orphans: 2; widows: 2;
}
p { max-width: 66ch; }
h1, h2, h3 { text-wrap: balance; line-height: 1.1; letter-spacing: -0.01em; hyphens: manual; }
.caps, abbr {
  text-transform: uppercase; letter-spacing: 0.08em;
  font-feature-settings: "case", "cpsp";
}
.smallcaps { font-variant-caps: all-small-caps; letter-spacing: 0.05em; }
table, .num, .price { font-variant-numeric: tabular-nums lining-nums; }
sup.fn { font-variant-position: super; }
/* Nachlauf bei zentriertem Versalsatz ausgleichen */
.caps.center { margin-right: -0.08em; }
```
Hinweise:
- Chrome und Safari schalten optionale Ligaturen ab, sobald `letter-spacing ≠ 0`. Das ist gewollt.
- `text-transform: uppercase` aktiviert `case` nicht automatisch. Mit `font-feature-settings: "case"` stehen Klammern und Striche richtig zur Versalhöhe.
- Geschützte Abstände im HTML-Quelltext als Entitäten (`&nbsp;`, `&#8239;`) schreiben, damit sie sichtbar und prüfbar bleiben.

## InDesign

### Sonderzeichen in GREP (Suchen/Ersetzen)
| Zeichen | GREP | | Zeichen | GREP |
|---|---|---|---|---|
| geschütztes Leerzeichen | `~S` | | Halbgeviertstrich – | `~=` |
| geschützt, feste Breite | `~s` | | Geviertstrich — | `~_` |
| Achtelgeviert (schmal, **umbrechbar**) | `~<` | | geschützter Bindestrich | `~~` |
| Haarspatium (1/24) | `~\|` | | bedingter Trennstrich | `~-` |
| Sechstelgeviert | `~%` | | Auslassungszeichen … | `~e` |
| Viertel- / Drittelgeviert | `~4` / `~3` | | Apostroph ’ | `~]` |
| Ziffernleerzeichen | `~/` | | „ und “ (de) | `~{` / `~}` (je nach Sprache) |
| Interpunktionsleerzeichen | `~.` | | Ausgleichsleerzeichen | `~f` |

### Suchen/Ersetzen-Abfragen (als gespeicherte GREP-Abfragen anlegen)
```
1  Doppelte Leerzeichen       Suchen:  [ ]{2,}                      Ersetzen: \x20
2  Leerzeichen vor Satzzeichen Suchen: [ ]+([.,;:!?)\]])            Ersetzen: $1
3  z.B. / d.h. usw.            Suchen:  \b([zZdDuUoOsSvViI])\.[ ]?([BbhaÄäUuTtoRrgG])\.   Ersetzen: $1.~<$2.
4  Zahl + Einheit              Suchen:  (\d)[ ]?(%|‰|°C|kg|g|km|m|cm|mm|l|ml|€|EUR|CHF|Uhr)\b  Ersetzen: $1~<$2
5  Gedankenstrich              Suchen:  [ ]-[ ]                      Ersetzen: ~S~=\x20
6  Bis-Strich Zahlen           Suchen:  (?<=\d)-(?=\d)               Ersetzen: ~=
7  Tausendergruppen            Suchen:  (?<=\d)(?=(\d{3})+(?!\d))    (nur in Zahlen ≥ 5 Stellen; vorher markieren)  Ersetzen: ~<
8  Paragraf                    Suchen:  (§§?)[ ]?(?=\d)              Ersetzen: $1~<
9  Datum                       Suchen:  (\d{1,2}\.)[ ](Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)  Ersetzen: $1~S$2
10 Auslassung                  Suchen:  \.\.\.                       Ersetzen: ~e
```
Weil `~<` umbrechbar ist, brauchst du zusätzlich einen **GREP-Stil** im Absatzformat mit dem Zeichenformat „Kein Umbruch“ (Zeichenformat › Erweiterte Zeichenformate › *Kein Umbruch*):
```
\b\l\.~<\l\.                         (z. B., d. h. …)
\d+~<(%|‰|°C|kg|g|km|m|cm|mm|€|Uhr)  (Zahl + Einheit)
§§?~<\d+
\d{1,3}(~<\d{3})+                    (gegliederte Zahlen)
```
Weitere GREP-Stile: Versalien-Auszeichnung mit Laufweite `[\u\d]{3,}` → Zeichenformat „Versal gesperrt“ (+60). Zeichenformat für Wortfugen ohne Ligatur.

### Absatzformat-Einstellungen
- Abstände: Wortabstand 80/100/133 (oder 85/100/120), Zeichenabstand 0/0/0, Glyphenskalierung 98/100/102
- Adobe-Absatzsetzer; Silbentrennung: Wörter mit mind. 6 Buchstaben, kürzeste Vorsilbe 3, Nachsilbe 3, max. 2 Trennstriche, Trennzone 12 mm (Flattersatz), Großgeschriebene trennen: aus, Letztes Wort trennen: aus, Über Spalte hinweg trennen: aus
- Umbruchoptionen: Nicht trennen von ersten 2 / letzten 2 Zeilen; Überschriften: „Nicht vom nächsten trennen“ 2 Zeilen
- Textabschnitt: Optischer Randausgleich an, Größe = Schriftgrad
- Kerning: „Metrisch“ für gut gekernte Fonts im Text, „Optisch“ für Headlines oder schwache Fonts (vorher vergleichen)
- Preflight-Profil: „Übersatz“, „Fehlende Glyphen“ (wichtig für U+202F!)

Prüfung eines IDML-Exports: Die Absatzformate stehen in `Resources/Styles.xml` (Attribute `MinimumWordSpacing`, `DesiredWordSpacing`, `MaximumWordSpacing`, `HyphenateWordsLongerThan`, `HyphenateBeforeLast`, `HyphenateAfterFirst`, `HyphenateLadderLimit`, `KeepFirstLines`, `KeepLastLines`, `KerningMethod`, `Tracking`, `Capitalization`). Diese Attribute kann ein Skript mit den Soll-Werten aus `satz-und-layout.md` vergleichen.

## LaTeX

```latex
\usepackage[ngerman]{babel}          % aktiviert \frenchspacing (kein Extraabstand nach Punkt)
\usepackage[T1]{fontenc}             % pdfLaTeX
\usepackage[protrusion=true,expansion=true,tracking=true,kerning=true,spacing=true,babel=true]{microtype}
\SetTracking{encoding=*, shape=sc}{50}       % Kapitälchen sperren
\SetTracking{encoding=*, family=*, series=*, shape=*, size=*}{0}
\newcommand{\caps}[1]{\textls[80]{\MakeUppercase{#1}}}
\usepackage{csquotes}                \MakeOuterQuote{"}  % "…" → „…“
\usepackage{siunitx}                 \sisetup{locale=DE, group-minimum-digits=5}
% \qty{10}{\kilogram}, \num{12345}, \qty{20}{\degreeCelsius}
% LuaLaTeX: \usepackage[ngerman]{selnolig}  % automatische Ligaturunterdrückung an Fugen
```
Manuell: `z.\,B.` · `10~kg` bzw. `\qty{10}{kg}` · `S.~12` · `Auf"|lage` (babel) · `--` = – · `---` = — · `\dots` (amsmath) · `"=` (Bindestrich mit Trennerlaubnis) · `"~` (geschützter Bindestrich).

## Markdown/Pandoc-Pipeline

1. Quelle bleibt ASCII-freundlich (`"`, `-`, `...`).
2. Build-Schritt: `feinsatz fix quelle.md` (oder die HTML-Ausgabe nach Pandoc).
3. CI-Gate: `--json` auswerten; Exit-Code 1 bei Fehlern (`F`), Warnungen nur protokollieren (`--fail-on W` zum Verschärfen).
4. Pandoc `--from markdown+smart` erledigt Anführungen und Striche, aber keine geschützten Abstände. Das Skript läuft deshalb danach oder statt `smart`.

## Prüf-Checkliste für eine Satzdatei

- [ ] Sprache korrekt zugewiesen (Absatzformat bzw. `lang`), sonst falsche Trennung und falsche Anführungen
- [ ] Schrift enthält U+00A0, U+202F, U+2009, U+200A, U+2011, U+2013, U+2014, U+2026, U+2212, U+00D7, „“‚‘»«’
- [ ] Kerning aktiv (metrisch/optisch bewusst gewählt)
- [ ] Laufweite Fließtext 0; Versalien/Kapitälchen positiv
- [ ] Wortabstand, Silbentrennung, Umbruchoptionen wie in `satz-und-layout.md`
- [ ] Optischer Randausgleich an
- [ ] Ziffernart je Kontext (Text/Tabelle)
- [ ] Text-Regeln (Skript) ohne Fehler
- [ ] Sichtprüfung: Hurenkinder, Gießbäche, Trennungen, Ligaturen an Fugen
