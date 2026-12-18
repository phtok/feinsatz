# Ebene 1: Zurichtung und Kerning der Schrift

## Begriffe

- **Zurichtung (Spacing)**: Vor- und Nachbreite (LSB/RSB) jeder Glyphe. Sie bestimmt 95 % des Wortbilds.
- **Kerning (Unterschneidung/Ausgleich)**: paarweise Korrektur für Kombinationen, die mit der Zurichtung allein nicht funktionieren (`AV`, `To`, `P.`). In OpenType steht es im GPOS-Feature `kern`, als Paar- oder Klassenkerning (PairPos Format 1/2). Ältere Fonts haben eine `kern`-Tabelle.
- **Metrisches Kerning**: Die Satzsoftware nutzt die Paare des Fonts. **Optisches Kerning** (InDesign „Optisch“): Die Software berechnet Abstände aus den Umrissen. Das ist gut bei schlecht gekernten Fonts, bei Schriftmischung und großen Graden, aber schlechter als ein gut gemachtes metrisches Kerning im Fließtext.
- **Laufweite (Tracking)**: gleichmäßige Änderung aller Abstände eines Textbereichs. Gehört zu Ebene 3.

Reihenfolge der Korrektur: **Zurichtung → Kerning → Laufweite.** Ein Kerningproblem, das in vielen Paaren auftritt, ist fast immer ein Zurichtungsproblem.

## Prüfungen von `feinsatz schrift`

| ID | Prüfung | Methode | Stufe |
|---|---|---|---|
| K01 | Kerning vorhanden (GPOS `kern` oder `kern`-Tabelle) | Feature-Liste | F |
| K02 | Kritische Paare ungekernt | HarfBuzz formt das Paar mit und ohne `kern`; Differenz = Kernwert | W |
| K03 | **Kollisionen** (Umrisse überlappen) | Konturen werden an den geformten Positionen platziert; Punkt-in-Polygon-Test | F |
| K04 | **Zu enge Paare** (Abstand < Schwelle, Standard 1,5 % UPM) | minimaler Abstand zwischen den Umrisspunkten | W |
| K05 | Umlaut-Konsistenz: Ist `Tä` genauso eng wie `Ta`, obwohl die Punkte im Weg sind? | Vergleich Kernwert und Abstand Basis zu Umlaut | W |
| K06 | Akzent-Konsistenz: `AV` = `ÄV` = `ÁV` (seitlich unbeeinflusst) | Abweichung > 10 Einheiten / 1000 UPM | H |
| K07 | Tabellenziffern (`tnum`) gleich breit und ungekernt | Formen aller Ziffernpaare mit `tnum` | F |
| K08 | Ausreißer: |Kern| > 20 % UPM (Grenze einstellbar) | | H |
| K09 | Symmetrie `AV`/`VA`, `AT`/`TA`, `AY`/`YA` (Differenz > 40 %) | | H |
| K10 | Zurichtungsgruppen konsistent (gerade/runde Seiten) | LSB/RSB-Gruppen, Abweichung > 12 % | H |
| K11 | Leerzeichen-Glyphen vorhanden und plausibel breit | cmap + Advance | F/W |
| K12 | Features für Mikrotypografie vorhanden: `case`, `cpsp`, `tnum`, `pnum`, `lnum`, `onum`, `frac`, `smcp`, `c2sc` | Feature-Liste | H |

Grenzen: Variable Fonts werden an der Default-Instanz geprüft (andere Instanzen mit `--var wght=700`). Kontextuelles Kerning (Kerning über drei Glyphen, `dist`, Mark-Positionierung) erfasst HarfBuzz automatisch, da die echte Formung verwendet wird.

## Kritische Paare

### Großbuchstabe + Großbuchstabe
`AT AV AW AY AC AG AO AQ AU` · `LT LV LW LY LO L’` · `FA FJ` · `PA PJ` · `TA TJ TO` · `VA VO VJ` · `WA WO` · `YA YO YJ` · `KO` · `RT RV RW RY` · `OA OV OW OX OY OT` (und `DA DV DY`) · `UA` · `XO`

### Großbuchstabe + Kleinbuchstabe
`Ta Tc Te To Tr Ts Tu Tw Ty Tz` · `Va Ve Vo Vu Vy` · `Wa We Wo Wr Wu Wy` · `Ya Ye Yo Yu Yv` · `Fa Fe Fo Fr Fu` · `Pa Pe Po` · `Ka Ke Ko Ku Ky` · `Av Aw Ay At Au` · `Lv Lw Ly Lu` · `Rv Ry Ro` · `Jo Ja`

### **Deutsch: Umlaute (häufigste Fehlerquelle!)**
Klassenkerning ordnet `ä` oft der Klasse von `a` zu. Dann rutschen die Punkte unter den T-Balken oder in die V-Diagonale.
`Tä Tö Tü` · `Vä Vö Vü` · `Wä Wö Wü` · `Yä Yö Yü` · `Fä Fö Fü` · `Pä Pö` · `Kä Kö Kü` · `Rä Rö Rü` · `Lü`
Großbuchstaben: `ÄT ÄV ÄW ÄY TÄ VÄ WÄ YÄ PÄ FÄ LÜ TÖ TÜ` (Umlautpunkte über Versalhöhe)
Weitere deutsche Wörter für den Sichttest: *Täter, Töne, Türen, Väter, Vögel, Wärme, Wörter, Würde, Fähre, Föhn, Füße, Päckchen, Pöbel, Käse, König, Küche, Rätsel, Röhre, Rüdiger, ÄTNA, VÖGEL, TÜR, FÄHRE*

### Kleinbuchstabe + Kleinbuchstabe
`r.` (Satzzeichen) · `av aw ay` · `va vo ve` · `wa wo we` · `ya yo ye` · `ky ko` · `rv ry` · `fa fo fe` (bei breitem f) · `ft` · `gj gy` · `tt` (selten) · `’s ’t ’d ’l ’m`

### f-Kollisionen (positives Kerning nötig)
`f)` `f]` `f}` `f?` `f!` `f’` `f”` `f“` `f*` · `fä fö fü fï fî fì` (Bogen über Umlaut/Akzent) · `fj` (ohne Ligatur) · `(j` `[j` · Kursiv zusätzlich: `f(` `(f` `f/` `gj` `yj`

### Satzzeichen
`T. T, V. V, W. W, Y. Y, P. P, F. F, r. r, y. y, v. v, w. w, f. f,` · `L’ T’ ’A` · `„T „V „W „Y „J` (deutsche Anführung unten) · `A“ L“ T“ V“ W“ Y“ P“` (oben schließend) · `»A »T »V »Y A« T« V« Y«` · `‚T T‘` · `(J (T T) V) Y)` · `.“ ,“ .’ ,’` (Satzzeichen vor schließender Anführung) · `.” .’` (Englisch)

### Ziffern (nur proportionale Ziffern!)
`11 17 71 74 47 1. 1, 7. 7, 4. (1 1)` · Ziffer + Einheit `1 %`, `7 °`, `1 €`
**Tabellenziffern (`tnum`) nie kernen**: Jede Ziffer muss dieselbe Dicktenbreite haben, und es darf kein Paar-Kerning geben. Sonst stehen die Spalten nicht übereinander.

### Leerzeichen (Kerning mit Leerzeichen ist umstritten, aber verbreitet)
`␣T T␣ ␣V V␣ ␣W W␣ ␣Y Y␣ ␣A A␣ ␣„ “␣ ␣J`
Fonts mit „space kerning“ verbessern Headlines. Prüfe, ob es konsistent ist (nicht nur `␣A`, aber kein `␣Ä`).

## Grenz- und Richtwerte (bei 1000 UPM)

| Größe | Richtwert | Hinweis |
|---|---|---|
| Wortabstand U+0020 | 200–280 (Grotesk eher 200–260, Antiqua 240–280) | < 180 oder > 330: prüfen |
| U+00A0 | = U+0020 | Abweichung ist ein Fehler |
| U+2009 thin | 167–200 (⅙–⅕ Geviert, Unicode NamesList 18.0) | |
| U+202F schmal geschützt | ≈ U+2009, < U+0020 | fehlt häufig! |
| U+200A Haarspatium | 63–100 (1/16–1/10 Geviert, Unicode NamesList) | |
| U+2007 Ziffernleerzeichen | = Breite der Tabellenziffer | |
| U+2008 Interpunktionsleerzeichen | = Breite von `.` | |
| U+2002 / U+2003 | 500 / 1000 | |
| Kernwerte typisch | −150 … +60 | |
| Ausreißer | |Wert| > 200 | `T.`, `Y.`, `V.`, `„T` dürfen größer sein |
| Mindestabstand nach Kerning | ≥ 15 (1,5 %) | bei Text-Schnitten; Display-Schnitte dürfen enger |
| Anzahl Paare (aufgelöst) | 1 000–15 000 | > 50 000 deutet auf fehlende Klassen bzw. Zurichtung hin |

## Zurichtung prüfen (K10)

Die Glyphen werden nach gleicher Seitenform gruppiert. Innerhalb einer Gruppe sollten die Vor- bzw. Nachbreiten nahezu gleich sein (Methode nach Walter Tracy, *Letters of Credit*; Gruppentabelle **unbelegt**, Praxiswissen):

| Gruppe | Glyphen, Seite |
|---|---|
| Gemeine gerade links | b h i k l m n p r (LSB) |
| Gemeine gerade rechts | h m n (RSB), d q (RSB) mit Spielraum |
| Gemeine rund links | c d e o q (LSB) |
| Gemeine rund rechts | b o p (RSB) |
| Versal gerade links | B D E F H I K L M N P R (LSB) |
| Versal gerade rechts | H I M N (RSB) |
| Versal rund links | C G O Q (LSB) |
| Versal rund rechts | D O Q (RSB) |

Zusätzliche Faustregeln:
- `o` und `O` sind in sich nahezu symmetrisch (LSB ≈ RSB, ±10 %).
- Runde Seiten brauchen weniger Fleisch als gerade: `o`-LSB ≈ 50–85 % von `n`-LSB.
- `H`-LSB > `n`-LSB (Versalien weiter zugerichtet).
- Serifen und Sporen erklären Abweichungen. Melde sie deshalb als Hinweis, nicht als Fehler.

## Sichtprüfung: Testmuster

Kerning beurteilt man im Wortkontext, zwischen Kontrollbuchstaben:
```
nnXnn ooXoo HHXHH OOXOO     (X = Prüfglyphe)
Tänze Töpfe Türme Väter Vögel Wälder Wörter Yoga Fähre Pöbel Kälte
TÄTER · VÖGEL · WÄRME · AVATAR · LYAUTEY · „Typisch“ · »Wort« · (fj) · Hof)
1 117 € · 71 % · 47,11 · 1. 7. · T. P. V. Y. W. · L’AVENIR
```
Für die automatische Visualisierung erzeugt `feinsatz schrift <datei> --proof proof.html` eine HTML-Seite mit allen auffälligen Paaren in Kontrollwörtern.
