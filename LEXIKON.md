# /feinsatz · Lexikon

<!-- Erzeugt aus feinsatz/regeln/regeln.json mit `feinsatz lexikon`. Nicht von Hand ändern. -->

Regeldatei 1.7.0, Stand 2026-12-22. Lexikon CC-BY-4.0, Prüfer MIT.

104 Regeln für Zeichen, Abstände und Satzbild. Zu jeder Regel siehst du, was /feinsatz prüfen kann und wo dein Urteil gefragt ist.
Prüfung: 70 prüft der Kern im Text, 11 das Satzbild im Browser, 23 bleiben Urteil. Belege, je Regel nach stärkster Art: 33 gelesen, 1 aus Sekundärquelle, 13 nur zitiert, 57 ohne Beleg.

Legende
- **Stufe**: `F` Fehler · `W` Warnung · `H` Hinweis
- **Empfohlen**: was die Regel erlaubt: `A` sicher automatisch korrigierbar · `H` heuristisch · `M` nur melden
- **Heute**: was der Prüfer heute automatisch tut, wo es von der Empfehlung abweicht
- **Ring**: 1 Tor · 2 Schriftprüfung · 3 Urteil
- **Prüfer**: ✓ eigene Prüfung im Kern (`feinsatz/kern.py`), sonst über welche; Satzbild: im Browser gemessen (`browser/satzbild.mjs`)
- **Beleg**: Quelle und Stelle; ohne Zusatz selbst gelesen, `[S]` nur Sekundärquelle, `[Z]` zitiert, nicht nachgeprüft
- Zeichen: `␣` U+0020 · `⍽` U+00A0 · `⸱` U+202F · `ǀ` U+200A · `‸` U+200C · `⇥` Tab · `⏎` Zeilenende

---

## Leerzeichen allgemein (LZ)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| LZ01 | Kein doppeltes Leerzeichen, auch nicht nach dem Satzende. | `Ende.␣␣Neu` → `Ende.␣Neu`; `Zwei␣␣Wörter` → `Zwei␣Wörter`; `Kapitel␣3,␣␣Vers␣4` → `Kapitel␣3,␣Vers␣4` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| LZ02 | Kein Leerzeichen vor `,` `.` `;` `:` `!` `?` `)` `]` `}` und vor schließenden Anführungen. | `Wort␣!` → `Wort!`; `Ende␣.` → `Ende.` (en); `Ein␣Emoticon␣:)` richtig; `Kommst␣du␣,␣oder␣nicht␣?` → `Kommst␣du,␣oder␣nicht?` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| LZ03 | Nach `,` `;` `:` `.` `!` `?` folgt ein Leerzeichen, außer vor Ziffern (Dezimalzahl, Uhrzeit), in Abkürzungen, URLs, Dateinamen. | `rot,grün` → `rot,␣grün`; `3,14␣und␣14:30` richtig; `Erst␣lesen;dann␣setzen.` → `Erst␣lesen;␣dann␣setzen.`; `Das␣Heft␣ist␣fertig.Morgen␣geht␣es␣weiter.` → `Das␣Heft␣ist␣fertig.␣Morgen␣geht␣es␣weiter.` | F | H | wie empfohlen | 1 | ✓ | unbelegt |
| LZ04 | Kein Leerzeichen nach öffnender und vor schließender Klammer oder Anführung. | `(␣Text␣)` → `(Text)`; `-␣[␣]␣offen` richtig; `Das␣Heft␣[␣vergriffen␣]␣fehlt.` → `Das␣Heft␣[vergriffen]␣fehlt.`; `Mehr␣dazu␣(␣siehe␣unten).` → `Mehr␣dazu␣(siehe␣unten).` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| LZ05 | Kein Leerzeichen am Zeilen- oder Absatzende. | `Ende.␣⏎Neu` → `Ende.⏎Neu`; `Titel␣⏎Text` → `Titel⏎Text`; `Erste␣Zeile␣⏎zweite␣Zeile␣⏎dritte␣Zeile` → `Erste␣Zeile⏎zweite␣Zeile⏎dritte␣Zeile` | H | A | wie empfohlen | 1 | ✓ | unbelegt |
| LZ06 | Keine Leerzeichen als Einzug oder zum Ausrichten (Tabulator bzw. Absatzformat verwenden). Geprüft nur in Text, nicht in Code und Markdown-Listen. | `Satz.⏎␣␣␣␣Absatz` falsch; `Titel⏎␣␣Unterzeile` → `Titel⏎Unterzeile`; `Anna⏎␣␣␣␣␣␣Berta` → `Anna⏎Berta`; `Eins.⏎␣␣␣Zwei.` → `Eins.⏎Zwei.` | W | M | wie empfohlen | 1 | ✓ | unbelegt |
| LZ07 | Kein Tabulator im Fließtext. | `Wort⇥Wort` falsch; `Anna⇥Basel` → `Anna,␣Basel`; `Montag⇥Ruhetag` → `Montag:␣Ruhetag`; `Satz⇥und␣Druck` → `Satz␣und␣Druck` | H | M | wie empfohlen | 1 | ✓ | unbelegt |
| LZ08 | Kein Leerzeichen zwischen Wort und Fußnotenzeichen. Das Fußnotenzeichen steht nach dem Satzzeichen, wenn es sich auf den Satz bezieht, sonst direkt am Wort. | `Wort␣¹` → `Wort¹`; `So␣endet␣der␣Satz.␣¹` → `So␣endet␣der␣Satz.¹`; `Das␣Wort␣²␣steht␣im␣Duden.` → `Das␣Wort²␣steht␣im␣Duden.` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| LZ09 | Unsichtbare Störzeichen: U+200B (Nullbreite) im Fließtext, U+FEFF mitten im Text, gemischte Leerzeichenarten in derselben Konstruktion. *Gemischte Leerzeichenarten prüft der Prüfer nicht; U+200B repariert er nur heuristisch.* | `Text␣₀mehr` → `Textmehr`; `Haus␣₀tür` → `Haustür`; `Erste﻿␣Datei` → `Erste␣Datei` | W | A | A/H: U+200B nur als Vorschlag | 1 | ✓ teilweise | unbelegt |
| LZ10 | Kein Leerzeichen vor dem Apostroph bei Auslassung im Wortinneren; vor Auslassung am Wortanfang schon. | `geht␣’s` → `geht’s`; `’s␣Wetter` richtig | F | H | – | 1 | – | unbelegt |
| LZ11 | Nach Artikel, Präposition oder Konjunktion steht ein gewöhnliches Leerzeichen, kein geschütztes. Gebunden reisst der Block auf schmalen Bildschirmen Löcher in den Flattersatz. *Wortliste `kleine_woerter_<sprache>`. ‹je› fehlt darin mit Absicht: ‹je Folge› zu binden bleibt Wahl des Profils, ebenso Vor- und Nachname im Fliesstext. Gegen Cliffhanger (MA09) hilft neu rechnen, nicht binden.* | `mit⍽dem␣Rad` → `mit␣dem␣Rad`; `Der⍽Satz` → `Der␣Satz`; `in␣the⍽box` → `in␣the␣box` (en); `je⍽Folge` richtig; `Sie␣fährt␣mit⍽dem␣Rad␣in⍽die␣Stadt.` → `Sie␣fährt␣mit␣dem␣Rad␣in␣die␣Stadt.` | H | H | wie empfohlen | 1 | ✓ | unbelegt |

## Abkürzungen (AB)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| AB01 | Mehrteilige Abkürzungen mit Abstand zwischen den Teilen. | `z.B.␣heute` → `z.⸱B.␣heute`; `d.h.␣morgen` → `d.⸱h.␣morgen`; `Anna,␣Berta␣u.a.␣kamen.` → `Anna,␣Berta␣u.⸱a.␣kamen.` | F | A | wie empfohlen | 1 | ✓ | DUDEN Abkürzungen (im Katalog genannt) [Z]; DIN5008 Abkürzungen [S]; SW 438 |
| AB02 | Der Abstand in mehrteiligen Abkürzungen ist schmal und geschützt, damit er nicht umbricht. In DIN 5008 genügt ein geschütztes Wortleerzeichen. | `z.␣B.␣heute` → `z.⸱B.␣heute`; `Mitbringen,␣was␣man␣braucht,␣z.␣B.␣ein␣Lineal.` → `Mitbringen,␣was␣man␣braucht,␣z.⸱B.␣ein␣Lineal.`; `Das␣gilt␣i.␣d.␣R.␣auch␣sonntags.` → `Das␣gilt␣i.⸱d.⸱R.␣auch␣sonntags.` | W | A | wie empfohlen | 1 | ✓ | SW 438; DT Flexibles Leerzeichen; BRINGHURST 2.1.5; UAX14 U+202F GL |
| AB03 | Abkürzung vor Zahl oder Namen: geschützt (Nr., S., Abs., Art., Kap., Abb., Tab., Bd., ca.; Hr., Fr., Dr., St.). *Titel vor Namen nur heuristisch (Stufe H); per Profil abwählbar, wo Namen nie gebunden werden.* | `Siehe␣Nr.␣5` → `Siehe␣Nr.⍽5`; `S.␣12␣lesen` → `S.⍽12␣lesen`; `Mehr␣dazu␣in␣Abb.␣4.` → `Mehr␣dazu␣in␣Abb.⍽4.` | W | A | A/H: Titel oder Anrede vor Namen nur als Vorschlag | 1 | ✓ | unbelegt |
| AB04 | Abkürzungen ohne Punkt (Akronyme) bekommen keinen inneren Abstand. | `G␣m␣b␣H` → `GmbH` | F | M | – | 1 | – | unbelegt |
| AB05 | Endet ein Satz mit einer Abkürzung, entfällt der Schlusspunkt (kein doppelter Punkt). | `Äpfel,␣Birnen␣usw..` → `Äpfel,␣Birnen␣usw.`; `Nägel,␣Schrauben␣etc..` → `Nägel,␣Schrauben␣etc.`; `Brot,␣Käse,␣Wein␣usf..` → `Brot,␣Käse,␣Wein␣usf.` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| AB06 | Am Zeilenende darf kein Abkürzungsteil allein stehen. Folgt aus AB02. | `u.␣a.␣auch` → `u.⸱a.␣auch`; `Brot,␣Käse␣u.␣v.␣m.␣gibt␣es␣hier.` → `Brot,␣Käse␣u.⸱v.⸱m.␣gibt␣es␣hier.`; `Die␣Strasse␣ist␣z.␣T.␣gesperrt.` → `Die␣Strasse␣ist␣z.⸱T.␣gesperrt.` | W | A | wie empfohlen | 1 | über AB02; abwählbar nur mit AB02 | unbelegt |
| AB07 | Mehrteilige Abkürzung am Satzanfang ausschreiben. | `Z.␣B.␣gilt␣das.` → `Zum␣Beispiel␣gilt␣das.`; `D.␣h.,␣es␣gilt.` → `Das␣heisst,␣es␣gilt.`; `U.␣a.␣kam␣Anna.` → `Unter␣anderem␣kam␣Anna.` | W | M | wie empfohlen | 1 | ✓ | SW 436 |

Liste mehrteiliger Abkürzungen (im Prüfer): a. a. O., a. D., d. h., d. i., d. J., d. M., i. A., i. Allg., i. d. R., i. e. S., i. V., i. w. S., m. E., m. W., n. Chr., o. Ä., o. ä., o. g., s. o., s. u., u. a., u. Ä., u. ä., u. a. m., u. E., u. U., u. v. a., u. v. m., u. W., v. a., v. Chr., v. H., z. B., z. Hd., z. K., z. T., z. Z., z. Zt., z. H..

## Zahlen, Einheiten, Währungen (ZE)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| ZE01 | Zwischen Zahl und Einheit steht ein Abstand. | `Er␣wiegt␣10kg.` → `Er␣wiegt␣10⸱kg.`; `Die␣Strecke␣ist␣118km␣lang.` → `Die␣Strecke␣ist␣118⸱km␣lang.`; `Der␣Saal␣misst␣240m².` → `Der␣Saal␣misst␣240⸱m².` | F | A | A/H: mehrdeutige Einheiten (s, t, d, A, V und weitere) nur als Vorschlag | 1 | ✓ | SI Zahl und Einheit [Z]; DIN1338 [Z]; DIN5008 [S] |
| ZE02 | Der Abstand zwischen Zahl und Einheit ist geschützt, typografisch schmal. | `Er␣wiegt␣10␣kg.` → `Er␣wiegt␣10⸱kg.`; `Der␣Koffer␣wiegt␣23␣kg,␣der␣Rucksack␣9␣kg.` → `Der␣Koffer␣wiegt␣23⸱kg,␣der␣Rucksack␣9⸱kg.`; `Bis␣Bern␣sind␣es␣118␣km.` → `Bis␣Bern␣sind␣es␣118⸱km.` | W | A | A/H: mehrdeutige Einheiten (s, t, d, A, V und weitere) nur als Vorschlag | 1 | ✓ | UAX14 U+202F GL; DT Flexibles Leerzeichen |
| ZE03 | Prozent und Promille mit Abstand. In Zusammensetzungen kein Abstand (0,5‰-Grenze); Ableitung ausschreiben (4,5-prozentig). | `Plus␣5%␣mehr` → `Plus␣5⸱%␣mehr`; `die␣0,5‰-Grenze` richtig; `5%ige␣Lösung` richtig; `20%␣Rabatt` → `20⸱%␣Rabatt`; `Nur␣3␣‰␣Gefälle` → `Nur␣3⸱‰␣Gefälle` | F | A | wie empfohlen | 1 | über ZE01, ZE02; abwählbar nur mit ZE01, ZE02 | SW 554; SW 555; SW 556; DT Prozentzeichen; DIN5008 [S] |
| ZE04 | Grad Celsius/Fahrenheit: Abstand vor °C; ° und C sind untrennbar. | `Es␣hat␣20°C` → `Es␣hat␣20⸱°C`; `Es␣hat␣20°␣C` → `Es␣hat␣20⸱°C`; `Backen␣bei␣180␣°C` → `Backen␣bei␣180⸱°C`; `Nachts␣-4°␣C` → `Nachts␣−4⸱°C` | F | A | wie empfohlen | 1 | ✓ (+ ZE01, ZE02); abwählbar nur mit ZE01, ZE02 | unbelegt |
| ZE05 | Winkelgrad, Bogenminute, Bogensekunde: ohne Abstand. Strich (′ U+2032) und Doppelstrich (″ U+2033) statt Apostroph und Anführung. *Geprüft wird nur der Grad, nicht Minute und Sekunde.* | `Winkel␣90␣°` → `Winkel␣90°`; `Drehung␣um␣45␣°.` → `Drehung␣um␣45°.`; `Ein␣Winkel␣von␣30␣°␣genügt.` → `Ein␣Winkel␣von␣30°␣genügt.` | F | A | wie empfohlen | 1 | ✓ teilweise | unbelegt |
| ZE06 | Währung nach dem Betrag mit geschütztem Abstand; Währungscode vor dem Betrag ebenso. *Ohne Abstand Fehler, mit ungeschütztem Abstand Warnung.* | `Kostet␣10€` → `Kostet␣10⸱€`; `Kostet␣CHF␣10` → `Kostet␣CHF⸱10`; `Der␣Eintritt␣kostet␣25␣CHF.` → `Der␣Eintritt␣kostet␣25⸱CHF.` | F | A | wie empfohlen | 1 | ✓ (+ ZE01, ZE02); abwählbar nur mit ZE01, ZE02 | unbelegt |
| ZE07 | Glatte Beträge: 10,– € bzw. in der Schweiz Fr. 10.– (Halbgeviertstrich, nicht Bindestrich). | `Kosten␣49,-␣€` → `Kosten␣49,–⸱€`; `Preis␣Fr.␣10.-` → `Preis␣Fr.⸱10.–` (de-CH); `Eintritt␣12,-␣€` → `Eintritt␣12,–⸱€` | W | A | A/H: die Schweizer Form (Fr. 10.–) nur als Vorschlag | 1 | ✓ | SW 236; SW 514 |
| ZE08 | Uhrzeit: DIN 5008 14:30 Uhr; in der Schweiz 14.30 Uhr, der Doppelpunkt ist ausgeschlossen. Vor ‹Uhr› geschützt. | `um␣14:30␣Uhr` → `um␣14.30⸱Uhr` (de-CH); `um␣14:30␣Uhr` → `um␣14:30⸱Uhr`; `Die␣Lesung␣beginnt␣um␣19:30␣Uhr.` → `Die␣Lesung␣beginnt␣um␣19:30⸱Uhr.` | W | A | wie empfohlen | 1 | ✓ (+ ZE01, ZE02); abwählbar nur mit ZE01, ZE02 | SW 533; DIN5008 Uhrzeit [S] |
| ZE09 | Mal-Zeichen × (U+00D7) statt x, mit Abstand. Bei Maßen jede Zahl mit Einheit oder Klammern. | `Format␣3x4` → `Format␣3⸱×⸱4`; `5␣x␣4␣x␣3` → `5⸱×⸱4⸱×⸱3`; `Fläche␣12␣x␣8␣m` → `Fläche␣12⸱×⸱8⸱m` | W | H | wie empfohlen | 1 | ✓ | unbelegt |
| ZE10 | Minus − (U+2212) statt Bindestrich. Als Rechenzeichen mit Abstand, als Vorzeichen ohne. *Geprüft wird nur das Vorzeichen. Die Bundeskanzlei (SW 235) setzt den Halbgeviertstrich als Minus; in de-CH-Amtstexten kein Fehler.* | `bei␣-5␣Grad` → `bei␣−5␣Grad`; `Es␣hat␣-12␣°C.` → `Es␣hat␣−12⸱°C.`; `Werte␣von␣-3␣bis␣4` → `Werte␣von␣−3␣bis␣4` | W | H | wie empfohlen | 1 | ✓ teilweise | SW 235 |
| ZE11 | Rechenzeichen + − × ÷ = ± < > mit (schmalem) Abstand. Als Vorzeichen ohne. *Geprüft werden nur + und =.* | `2+2=4` → `2⸱+⸱2⸱=⸱4`; `7+5=12` → `7⸱+⸱5⸱=⸱12`; `10+2␣Punkte` → `10⸱+⸱2␣Punkte` | H | H | wie empfohlen | 1 | ✓ teilweise | unbelegt |
| ZE12 | Maßstab und Verhältnis mit Abstand: 1⸱:⸱1000. Spielstand und Uhrzeit ohne: 3:1, 14:30. | `Maßstab␣1⸱:⸱1000` richtig | H | M | – | 1 | – | unbelegt |
| ZE13 | Bruchzahlen: echte Brüche (½) oder Bruchstrich ⁄ (U+2044) mit Zähler- und Nennerziffern (frac), nicht 1/2 im Fließtext gesetzter Texte. | `ein␣1/2␣Liter` → `ein␣½␣Liter`; `nach␣3/4␣Stunden` → `nach␣¾␣Stunden`; `etwa␣1/3␣der␣Stimmen` → `etwa␣⅓␣der␣Stimmen` | H | M | wie empfohlen | 1 | ✓ | unbelegt |
| ZE14 | Zoll und Fuß: `″` und `′`, nicht `"` und `'`. | `ein␣27"␣Bildschirm` → `ein␣27″␣Bildschirm`; `ein␣5"␣Rohr` → `ein␣5″␣Rohr`; `Er␣misst␣6'␣genau.` → `Er␣misst␣6′␣genau.` | W | H | M | 1 | ✓ | unbelegt |

Einheiten im Prüfer, sicher: % ‰ °C °F kg mg µg km cm mm µm nm m² m³ km² cm² mm² ha ml dl cl hl ms µs ns min Hz kHz MHz GHz kW MW GW Wh kWh MWh mV kV mA Ω kΩ Pa hPa kPa MPa bar mbar kJ MJ kcal kN dB lx mol px pt dpi ppi KB kB MB GB TB PB kbit Mbit Gbit € EUR CHF USD GBP JPY Euro Franken Prozent Uhr Mio. Mrd. Tsd. Std. Min. Sek. Jh. Jhd. Fr. m g l h. Mehrdeutig (nur heuristisch): s t d A V W N J K L B Bit cal lm cd pc.

## Zahlen gliedern, Datum, Ordnungszahl (ZA)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| ZA01 | Zahlen ab 5 Stellen in Dreiergruppen gliedern, von der Dezimalstelle aus. Vierstellige nicht gliedern; Ausnahme: in Tabellen neben fünfstelligen auch vierstellige. *‹Auch nach dem Komma› ist unbelegt.* | `1234567␣Einwohner` → `1⸱234⸱567␣Einwohner`; `25000␣Besucher` → `25⸱000␣Besucher`; `rund␣120000␣Exemplare` → `rund␣120⸱000␣Exemplare` | W | H | wie empfohlen | 1 | ✓ | SW 512; SW 513; DIN5008 [S] |
| ZA02 | Gliederungsabstand schmal und geschützt (kein normales Leerzeichen, das umbricht). *Der Prüfer erkennt die Zahl nur vor Einheit oder Zählwort und repariert heuristisch (Stufe H).* | `10␣000␣Einwohner` → `10⸱000␣Einwohner`; `1␣250␣000␣Franken` → `1⸱250⸱000⸱Franken`; `etwa␣45␣000␣Menschen` → `etwa␣45⸱000␣Menschen` | W | A | H | 1 | ✓ | unbelegt |
| ZA03 | Tausenderpunkt (10.000) und Apostroph (10’000) als Gliederung vermeiden; gegliedert wird mit schmalem Abstand. Nie mischen. Eine DIN-/Duden-Erlaubnis für den Punkt ist unbelegt. *Geprüft: Mischung (de), Apostroph (de-CH, heuristisch).* | `10.000␣und␣20⸱000` falsch; `1'000'000␣Franken` → `1⸱000⸱000⸱Franken` (de-CH); `25'000␣Besucher` → `25⸱000␣Besucher` (de-CH); `12.500␣und␣30⸱000` → `12⸱500␣und␣30⸱000` | W | M | M/H: den Tausender-Apostroph (de-CH) als Vorschlag | 1 | ✓ teilweise | SW 512 |
| ZA04 | Nicht gegliedert werden: Jahreszahlen, Postleitzahlen, Seitenzahlen, Hausnummern, Kontonummern, Zahlen in Code oder Modellbezeichnungen. | `8001␣Zürich` richtig; `im␣Jahr␣2026` richtig; `80331␣München` richtig; `Windows␣11␣und␣3D` richtig | – | – | H | 1 | über ZA01 | unbelegt |
| ZA05 | IBAN in Vierergruppen (Gruppen geschützt verbinden oder per Satz-Einstellung zusammenhalten). *Der Prüfer gliedert heuristisch (Stufe H) mit gewöhnlichem Leerzeichen; den Schutz übernimmt der Satz.* | `IBAN␣CH9300762011623852957` → `IBAN␣CH93␣0076␣2011␣6238␣5295␣7`; `IBAN␣DE89370400440532013000` → `IBAN␣DE89␣3704␣0044␣0532␣0130␣00`; `IBAN␣AT611904300234573201` → `IBAN␣AT61␣1904␣3002␣3457␣3201` | H | A | H | 1 | ✓ teilweise | unbelegt |
| ZA06 | Telefon nach DIN 5008: +49 30 12345678, Durchwahl mit Bindestrich. Keine Zweiergruppen und keine Klammern. Schweiz: 026 324 11 13, international +41 26 324 11 13. *‹Geschützt› ist unbelegt.* | `+41⍽26⍽324⍽11⍽13` richtig (de-CH) | H | H | – | 1 | – | SW 519; DIN5008 Telefon [S] |
| ZA07 | Datum numerisch ohne Leerzeichen: 07.12.2026 oder ISO 2026-12-07. Ausgeschrieben: 7.⍽Dezember 2026 (Tag und Monat untrennbar). | `am␣7.␣Dezember` → `am␣7.⍽Dezember`; `2026-12-07` richtig; `Die␣Lesung␣vom␣7.␣Mai␣ist␣auf␣den␣12.␣Juni␣verlegt.` → `Die␣Lesung␣vom␣7.⍽Mai␣ist␣auf␣den␣12.⍽Juni␣verlegt.`; `seit␣dem␣1.␣August` → `seit␣dem␣1.⍽August` | W | A | wie empfohlen | 1 | ✓ | unbelegt |
| ZA08 | Ordnungszahl vor Substantiv nicht trennen: 3.⍽Auflage, Ludwig⍽XIV. *Geprüft vor einer Liste von Substantiven (Auflage, Jahrhundert, Platz u. a.), nicht bei römischen Zahlen.* | `im␣20.␣Jahrhundert` → `im␣20.⍽Jahrhundert`; `die␣9.␣Sinfonie` → `die␣9.⍽Sinfonie`; `auf␣dem␣2.␣Platz` → `auf␣dem␣2.⍽Platz` | H | H | wie empfohlen | 1 | ✓ teilweise | unbelegt |
| ZA09 | § und §§ mit schmalem geschütztem Abstand vor der Zahl. Ohne Zahl wird das Wort ausgeschrieben. *Stufe W: DIN-Regel unbelegt, Detailtypografie stützt nur die Empfehlung.* | `nach␣§5␣gilt` → `nach␣§⸱5␣gilt`; `nach␣§§␣5–7` → `nach␣§§⸱5–7`; `Das␣regelt␣§␣12.` → `Das␣regelt␣§⸱12.` | W | A | wie empfohlen | 1 | ✓ | DT Paragrafzeichen |
| ZA10 | Tabellen und Listen: Tabellenziffern (tnum), Ausrichtung am Komma, auffüllen mit Ziffernleerzeichen U+2007. *Ebene 3 (Satz), nicht im Text prüfbar.* | – | W | M | – | 1 | – | unbelegt |
| ZA11 | Vierstellige Zahl nicht gliedern (ausser in Tabellen). | `Kosten␣4⸱500` → `Kosten␣4500`; `Es␣kamen␣1’200␣Gäste.` → `Es␣kamen␣1200␣Gäste.`; `im␣Jahr␣2⸱026` → `im␣Jahr␣2026` | H | H | wie empfohlen | 1 | ✓ | SW 512 |

## Striche (ST)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| ST01 | Gedankenstrich ist der Halbgeviertstrich `–` (U+2013) mit Wortabstand davor und danach. Der Abstand vor dem Strich ist geschützt, damit der Strich nicht am Zeilenanfang steht. | `Text␣-␣Text` → `Text⍽–␣Text`; `word␣-␣word` → `word—word` (en); `Das␣Stück␣-␣ein␣Fragment␣-␣dauert␣lange.` → `Das␣Stück⍽–␣ein␣Fragment⍽–␣dauert␣lange.` | F | A | wie empfohlen | 1 | ✓ | DUDEN Gedankenstrich [Z]; UAX14 U+00A0 GL |
| ST02 | Geviertstrich `—` (U+2014) ist im Deutschen als Gedankenstrich unüblich. Erlaubt in Tabellen als Leerfeld und als Strich im US-Englischen. | `Wort—Wort` → `Wort⍽–␣Wort`; `Er␣ging—endlich.` → `Er␣ging⍽–␣endlich.`; `Er␣kam—zu␣spät.` → `Er␣kam⍽–␣zu␣spät.` | W | H | A/H: ohne Abstände nur als Vorschlag | 1 | ✓ (+ ST01) | unbelegt |
| ST03 | Bis-Strich ist `–` ohne Abstände bei einfachen Gliedern. DIN 5008 setzt ihn mit Abständen (7 – 10 Euro); im Satz und nach Bundeskanzlei ohne. | `Sprechstunde␣10-12␣Uhr` → `Sprechstunde␣10–12⸱Uhr`; `Mo-Fr␣offen` → `Mo–Fr␣offen`; `Kapitel␣3-5␣lesen` → `Kapitel␣3–5␣lesen` | F | H | H/A: bei Wochentagen (Mo–Fr) sicher | 1 | ✓ | SW 234; DIN5008 Bis-Strich [S]; DUDEN Streckenstrich |
| ST04 | Bis-Strich mit Abständen bei mehrteiligen Gliedern. | `1.⍽Januar⍽–␣31.⍽März` richtig | H | M | – | 1 | – | SW 233 |
| ST05 | Streckenstrich `–` ohne Abstände. | `Basel-Zürich` → `Basel–Zürich` | W | M | – | 1 | – | DUDEN Streckenstrich |
| ST06 | ‹gegen› mit `–` und Abständen. | `FCZ␣-␣FCB` → `FCZ⍽–␣FCB`; `Schweiz␣-␣Italien` → `Schweiz⍽–␣Italien`; `Lehre␣-␣Praxis` → `Lehre⍽–␣Praxis` | W | H | A | 1 | über ST01; abwählbar nur mit ST01 | unbelegt |
| ST07 | Bindestrich `-` (U+002D) ohne Abstände, Ergänzungsstrich mit Abstand danach. | `Ein␣-␣und␣Ausgang` → `Ein-␣und␣Ausgang`; `Ein-␣und␣Ausgang` richtig; `Vor␣-␣und␣Nachteile` → `Vor-␣und␣Nachteile`; `Hin␣-␣oder␣Rückfahrt` → `Hin-␣oder␣Rückfahrt` | F | H | wie empfohlen | 1 | ✓ | unbelegt |
| ST08 | Doppel-Bindestrich `--` ist kein Strich. | `Seiten␣10--12` → `Seiten␣10–12`; `Er␣kam␣--␣endlich.` → `Er␣kam⍽–␣endlich.`; `Kapitel␣2--4` → `Kapitel␣2–4` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| ST09 | Bindestrich, der nicht umbrechen soll: geschützter Bindestrich U+2011, nur wenn die Schrift ihn hat. | `die␣S‑Bahn` richtig; `per␣E‑Mail` richtig; `ein␣T‑Shirt` richtig | H | M | – | 1 | – | unbelegt |
| ST10 | Strich statt Doppelnull bei glatten Beträgen: 10,– (ZE07). | `Preis␣10,-` → `Preis␣10,–`; `Eintritt␣5,-␣pro␣Person` → `Eintritt␣5,–␣pro␣Person`; `Suppe␣8,-` → `Suppe␣8,–` | W | A | A/H: die Schweizer Form (Fr. 10.–) nur als Vorschlag | 1 | über ZE07; abwählbar nur mit ZE07 | unbelegt |
| ST11 | Kein Gedankenstrich am Zeilenanfang. Folgt aus ST01. | `Wort␣–␣Wort` → `Wort⍽–␣Wort`; `Er␣kam␣–␣zu␣spät.` → `Er␣kam⍽–␣zu␣spät.`; `Basel␣–␣Stadt␣am␣Rhein` → `Basel⍽–␣Stadt␣am␣Rhein` | W | A | wie empfohlen | 1 | über ST01; abwählbar nur mit ST01 | UAX14 U+00A0 GL |
| ST12 | Kein Bis-Strich nach ‹von›/‹vom›/‹zwischen›: entweder ‹von … bis›, ‹zwischen … und› oder Strich allein. | `von␣1939–1945` → `von␣1939␣bis␣1945`; `von␣10-12␣Uhr` → `von␣10␣bis␣12⸱Uhr`; `von␣2019–2024` → `von␣2019␣bis␣2024`; `zwischen␣10–12␣Uhr` → `zwischen␣10␣und␣12⸱Uhr` | F | H | wie empfohlen | 1 | ✓ | SW 234 |

## Anführungen und Apostroph (AZ)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| AZ01 | Keine Zoll-Zeichen `"` `'` als Anführungen. | `Er␣sagte␣"Hallo".` → `Er␣sagte␣„Hallo“.`; `Er␣sagte␣"Grüezi".` → `Er␣sagte␣«Grüezi».` (de-CH); `He␣said␣"hi".` → `He␣said␣“hi”.` (en) | F | A | A/H: unklare Richtung und gerade einfache Anführung nur als Vorschlag | 1 | ✓ | CLDR delimiters |
| AZ02 | Deutsche Anführungen: `„` (U+201E) unten öffnend, `“` (U+201C) oben schließend. Die englische Form `“…”` ist falsch. | `Das␣ist␣“falsch”.` → `Das␣ist␣„falsch“.`; `Sie␣las␣“Faust”.` → `Sie␣las␣„Faust“.`; `„Morgen”,␣sagte␣er.` → `„Morgen“,␣sagte␣er.` | F | A | wie empfohlen | 1 | ✓ | CLDR delimiters de |
| AZ03 | Halbe Anführungen: ‚…‘ (U+201A / U+2018). *Gerade einfache Anführung repariert der Prüfer nur heuristisch (Stufe H).* | `Er␣sagte␣'ja'␣laut` → `Er␣sagte␣‚ja‘␣laut`; `Das␣Wort␣'Satz'␣fehlt.` → `Das␣Wort␣‚Satz‘␣fehlt.`; `Sie␣rief:␣"Er␣sagte␣'ja'␣und␣ging."` → `Sie␣rief:␣„Er␣sagte␣‚ja‘␣und␣ging.“` | F | A | H | 1 | über AZ01; abwählbar nur mit AZ01 | CLDR delimiters de |
| AZ04 | Guillemets im deutschen Buchsatz zeigen nach innen »Text«, in der Schweiz nach außen «Text». | `«Text»␣in␣Deutschland` falsch; `Er␣sagte␣„Grüezi“.` → `Er␣sagte␣«Grüezi».` (de-CH); `Das␣Stück␣heisst␣„Faust“.` → `Das␣Stück␣heisst␣«Faust».` (de-CH); `«Ja»,␣sagte␣sie.` → `»Ja«,␣sagte␣sie.` | H | A | H/M: die Richtung in de-DE und de-AT nur gemeldet | 1 | ✓ | SW 202; BRINGHURST Kap. 5, Guillemets |
| AZ05 | Kein Abstand innen (de). Ausnahme Französisch: «⸱texte⸱». | `„␣Text␣“` → `„Text“`; `„␣Faust␣“␣beginnt.` → `„Faust“␣beginnt.`; `Er␣las␣„␣Faust“.` → `Er␣las␣„Faust“.` | F | A | wie empfohlen | 1 | über LZ04; abwählbar nur mit LZ04 | unbelegt |
| AZ06 | Apostroph ist `’` (U+2019). `'` und `´` `‘` sind falsch. | `geht's` → `geht’s`; `geht´s` → `geht’s`; `Sie␣hat´s␣gesehen.` → `Sie␣hat’s␣gesehen.`; `Ist´s␣recht?` → `Ist’s␣recht?` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| AZ07 | Kein Apostroph vor Genitiv-s (außer zur Verdeutlichung des Namens). Bei Namen auf s, z, x ist der Apostroph richtig (Buess’ Rücktritt). | `Peter's␣Laden` → `Peters␣Laden`; `Buess’␣Rücktritt` richtig; `Anna's␣Buch` → `Annas␣Buch`; `Goethe's␣Faust` → `Goethes␣Faust` | H | H | wie empfohlen | 1 | ✓ | SW 209 |
| AZ08 | Zwischen Anführung und Kursivtext oder zwischen verschachtelten Anführungen wie ‚“ kann ein Haarspatium nötig sein. Eigentlich Aufgabe des Kernings. | `„‚Text‘“` → `„ǀ‚Text‘ǀ“` | H | M | – | 2 | – | unbelegt |

## Auslassungspunkte (AU)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| AU01 | Drei Punkte als ein Zeichen `…` (U+2026). Ist `…` in der Schrift zu eng: `.ǀ.ǀ.` | `Warte...` → `Warte…`; `Und␣dann...` → `Und␣dann…`; `Fortsetzung␣folgt...` → `Fortsetzung␣folgt…` | W | A | wie empfohlen | 1 | ✓ | unbelegt |
| AU02 | Nie vier Punkte. Am Satzende gibt es keinen zusätzlichen Schlusspunkt. Frage- und Ausrufezeichen bleiben stehen. | `Ende....` → `Ende…`; `Was…?` richtig; `Es␣war␣einmal....` → `Es␣war␣einmal…`; `Er␣kam␣….` → `Er␣kam⍽…` | F | A | wie empfohlen | 1 | ✓ | SW 212; DUDEN D 17–18 [S] |
| AU03 | Fehlt ein ganzes Wort, steht ein Abstand vor `…` (geschützt). Fehlt ein Wortteil, steht keiner. | `Er␣sagte␣…` → `Er␣sagte⍽…`; `Sie␣kam␣und␣…` → `Sie␣kam␣und⍽…`; `Das␣ist␣doch␣…` → `Das␣ist␣doch⍽…` | W | M | A/M: die Auslassung direkt am Wort nur gemeldet | 1 | ✓ | unbelegt |
| AU04 | Auslassung in Zitaten: […] ohne Abstand innen. | `Zitat␣[␣…␣]␣Ende` → `Zitat␣[…]␣Ende`; `Sie␣schreibt␣[␣…␣]␣weiter.` → `Sie␣schreibt␣[…]␣weiter.`; `„Er␣kam␣[␣…␣]␣spät.“` → `„Er␣kam␣[…]␣spät.“` | F | A | wie empfohlen | 1 | über LZ04; abwählbar nur mit LZ04 | SW 213 |

## Schrägstrich, Klammern, Sonderzeichen (SZ)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| SZ01 | Schrägstrich ohne Abstände zwischen einfachen Wörtern. | `Sie␣kommen␣und␣/␣oder␣gehen.` → `Sie␣kommen␣und/oder␣gehen.`; `Ob␣er␣/␣sie␣kommt?` → `Ob␣er/sie␣kommt?`; `Bitte␣Ort␣/␣Datum␣angeben.` → `Bitte␣Ort/Datum␣angeben.` | W | H | M | 1 | ✓ | DUDEN Der Schrägstrich; SW 252; SW 253; DIN5008 [S] |
| SZ02 | Schrägstrich mit Abständen zwischen mehrteiligen Gliedern. | `Maria␣Müller/Manuela␣Meier` → `Maria␣Müller␣/␣Manuela␣Meier` | H | M | – | 1 | – | DUDEN Der Schrägstrich; SW 257 |
| SZ03 | Ein Haarspatium um den Schrägstrich ist optional (optisch zwischen Versalien oder Ziffern). | `2025ǀ/ǀ26` richtig | H | M | – | 1 | – | unbelegt |
| SZ04 | & mit Wortabständen. In Firmennamen nach Schreibweise der Firma. | `Müller&Co.` → `Müller␣&␣Co.`; `Meier&Söhne` → `Meier␣&␣Söhne`; `Satz&Druck` → `Satz␣&␣Druck` | H | H | wie empfohlen | 1 | ✓ | unbelegt |
| SZ05 | @, # ohne Abstand an das Folgewort (Handles, Hashtags). *Kein Prüfer; der Prüfer schützt Handles und Hashtags vor allen Regeln.* | `@beispiel␣fragen` richtig; `Mehr␣unter␣#Typografie` richtig; `#Satz␣und␣#Umbruch` richtig | – | – | – | 1 | – | unbelegt |
| SZ06 | Ziffer in Klammer (1): kein Abstand innen. Nach der Klammer Wortabstand. | `Punkt␣(␣1␣)␣gilt` → `Punkt␣(1)␣gilt`; `Abbildung␣(␣2␣)␣zeigt␣es.` → `Abbildung␣(2)␣zeigt␣es.`; `Siehe␣(␣14␣).` → `Siehe␣(14).` | F | A | wie empfohlen | 1 | über LZ04; abwählbar nur mit LZ04 | unbelegt |
| SZ07 | Gradzeichen ° (U+00B0) nicht durch º (U+00BA, Ordinalindikator) oder hochgestellte 0 ersetzen. | `Es␣hat␣20º.` → `Es␣hat␣20°.`; `Heute␣25ºC` → `Heute␣25⸱°C`; `Ein␣Winkel␣von␣45º␣genügt.` → `Ein␣Winkel␣von␣45°␣genügt.` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| SZ08 | Multiplikationspunkt · (U+00B7) bzw. ⋅ (U+22C5) mit schmalem Abstand. | `3⸱·⸱4⸱=⸱12` richtig; `Kraft⸱·⸱Weg` richtig; `2⸱⋅⸱10³` richtig | H | M | – | 1 | – | unbelegt |
| SZ09 | Initialen mit schmalem geschütztem Abstand. *Per Profil abwählbar, wo Namen nie gebunden werden.* | `J.R.R.␣Tolkien` → `J.⸱R.⸱R.␣Tolkien`; `E.T.A.␣Hoffmann` → `E.⸱T.⸱A.␣Hoffmann`; `C.F.␣Meyer` → `C.⸱F.␣Meyer` | W | A | H | 1 | ✓ | BRINGHURST 2.1.5 |
| SZ10 | Mehrfache Satzzeichen !!, ??, ?!? sind Stil, aber ,, ist immer ein Tippfehler (oft fälschlich als „). | `,,Text''` → `„Text“`; `,,Faust''␣lesen` → `„Faust“␣lesen`; `Er␣sagt␣,,Ja''.` → `Er␣sagt␣„Ja“.` | F | A | wie empfohlen | 1 | ✓ | unbelegt |
| SZ11 | Kreuz/Stern bei Lebensdaten: *⸱1900, †⸱1980 (schmal geschützt). *Geprüft wird nur das Kreuz.* | `†␣1980` → `†⸱1980`; `Goethe␣(†␣1832)` → `Goethe␣(†⸱1832)`; `Anna␣Muster,␣†␣2004` → `Anna␣Muster,␣†⸱2004` | H | A | wie empfohlen | 1 | ✓ teilweise | unbelegt |

## Gesperrter Text und Laufweite im Text (LW)

Im Quelltext nur prüfbar, wo Auszeichnungen sichtbar sind (CSS-Klassen, Zeichenformate, LaTeX-Befehle). Details: satz-und-layout.md.

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| LW01 | Versalsatz und Kapitälchen leicht sperren (5–10 % der Schriftgröße bei Lesegrößen; in großen Graden weniger). *Prüfbar in CSS (text-transform: uppercase ohne letter-spacing); kein Prüfer in Etappe 1.* | – | W | H | – | 1 | – | BRINGHURST 2.1.6 |
| LW02 | Gemeine nicht sperren. Ausnahme Sperrung als Auszeichnung: dann auch Wortabstände sperren und Ligaturen auflösen. | – | W | H | – | 1 | – | BRINGHURST 2.1.7 |
| LW03 | Nachlaufende Laufweite nach dem letzten Buchstaben entfernen (zentrierte oder rechtsbündige Versalzeilen wirken sonst verschoben). | – | H | H | – | 1 | – | unbelegt |
| LW04 | Keine Leerzeichen zwischen Buchstaben zum Sperren. | `Titel␣S␣P␣E␣R␣R␣U␣N␣G␣hier` → `Titel␣SPERRUNG␣hier`; `Der␣S␣E␣T␣Z␣E␣R␣kommt.` → `Der␣SETZER␣kommt.`; `Das␣ist␣W␣I␣C␣H␣T␣I␣G␣genug.` → `Das␣ist␣WICHTIG␣genug.` | F | A | M | 1 | ✓ | unbelegt |

## Ligaturen an Wortfugen (LI)

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| LI01 | Keine Ligatur über die Fuge eines zusammengesetzten Worts und vor Nachsilben wie -fach, -lich, -lein, -los, -ling; erlaubt bleiben fi vor -ig, -in, -isch (streifig, Chefin). Unterbrechen mit ZWNJ U+200C. *Geprüft über eine Liste von Präfixen, nicht über Nachsilben. Duden-Primärregel unbelegt; DT und selnolig widersprechen sich bei -ig/-isch.* | `Die␣Auflage` → `Die␣Auf‸lage`; `Der␣Dorfladen` → `Der␣Dorf‸laden`; `Die␣Auflösung` → `Die␣Auf‸lösung`; `Hoffnung` richtig | W | H | wie empfohlen | 1 | ✓ teilweise | DT Ligaturen; SELNOLIG 2015/10/26 |
| LI02 | Ligaturen bleiben innerhalb des Wortstamms. | `Offizier` richtig; `Grafik` richtig; `Pfiff` richtig | – | – | – | 1 | – | unbelegt |
| LI03 | Bei gesperrtem Text keine Ligaturen (siehe LW02). Browser schalten optionale Ligaturen bei letter-spacing ≠ 0 ab. | – | H | H | – | 1 | – | BRINGHURST 2.1.7 |

## Französisch (FR)

Bisher nur im Prüfer, jetzt im Lexikon. Quelle laut sprachen.md: Imprimerie nationale (nicht im Wortlaut gelesen).

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| FR01 | Französisch: schmaler geschützter Abstand vor `;` `!` `?` | `Bonjour␣!` → `Bonjour⸱!` (fr); `Quoi␣?` → `Quoi⸱?` (fr); `Il␣vient␣;␣elle␣part.` → `Il␣vient⸱;␣elle␣part.` (fr) | F | A | wie empfohlen | 1 | ✓ | IN Ponctuation [Z] |
| FR02 | Französisch: geschützter Wortabstand vor `:` | `Note␣:␣ceci` → `Note⍽:␣ceci` (fr); `Exemple␣:␣le␣plomb` → `Exemple⍽:␣le␣plomb` (fr); `Titre:␣sous-titre` → `Titre⍽:␣sous-titre` (fr) | F | A | wie empfohlen | 1 | ✓ | IN Ponctuation [Z] |
| FR03 | Französisch: schmaler geschützter Abstand innerhalb `« »`. | `«␣texte␣»` → `«⸱texte⸱»` (fr); `«Oui»` → `«⸱Oui⸱»` (fr); `Il␣dit␣«␣bonjour␣».` → `Il␣dit␣«⸱bonjour⸱».` (fr) | F | A | wie empfohlen | 1 | ✓ | IN Guillemets [Z] |

## Makro: Zeilenmass, Umbruch, Rand, Durchschuss (MA)

Lesbarkeit ist nach Willberg und Forssman ein magisches Viereck aus Schrift, Zeilenlänge, Zeilenabstand und Umraum. Keine Ecke lässt sich allein richtig stellen: Längere Zeilen verlangen mehr Durchschuss, eine offene Schrift verlangt mehr Umraum. Das Viereck als Ganzes ist Urteil (MA06). Ins Tor kommen nur die messbaren Ecken; sie misst das Satzbild im Browser (`browser/satzbild.mjs`), auf 375, 812 und 1440 px Breite. Beim Umbruch misst es, was am gesetzten Absatz sichtbar ist: Trennleiter, Cliffhanger, getrennte Titel, Stapel. Ob und wo getrennt wird, bleibt Urteil (MA12 bis MA15).

| ID | Regel | Falsch → Richtig | Stufe | Empfohlen | Heute | Ring | Prüfer | Beleg |
|---|---|---|---|---|---|---|---|---|
| MA01 | Lesetext läuft höchstens 75 Zeichen je Zeile, Wortzwischenräume mitgezählt. Angenehm sind 45 bis 75, ideal rund 66. Satzbild misst: Geschätzt: die breiteste Zeile jedes Blocks ab 40 Zeichen (Absatz, Listenpunkt, Zelle; Auszeichnung darin zählt mit), geteilt durch die mittlere Zeichenbreite des Blocks. Grenze mit `--max` einstellbar. | – | F | M | – | 1 | Satzbild | BRINGHURST 2.1.2 [Z]; WF Zeilenlänge [Z] |
| MA02 | Mehrzeilige Titel brechen ausgeglichen um: Die Schlusszeile ist mindestens halb so lang wie die längste. Satzbild misst: Titel (`h1` bis `h6`, `legend`, `summary`) ohne `text-wrap: balance`. Titel mit `balance` gleicht der Browser aus; der Bericht nennt ihre Zahl als übersprungen. | – | W | M | – | 1 | Satzbild | DT Zeilenfall in Überschriften (Stelle nicht verifiziert) [Z] |
| MA03 | Ein Absatz endet nicht mit einem einzelnen kurzen Wort in der letzten Zeile. Satzbild misst: Absätze ab sechs Wörtern ohne `text-wrap: pretty`: Schlusszeile mit einem einzigen Wort und kürzer als ein Viertel der längsten Zeile. Absätze mit `pretty` oder `balance` nennt der Bericht als übersprungen. | – | W | M | – | 1 | Satzbild | DT Ausgangszeile (Stelle nicht verifiziert) [Z] |
| MA04 | Text hält am Bildschirm mindestens 16 px Abstand zum Rand, und die Seite scrollt nicht seitlich. *Die 16 px sind ein Wert für Telefone, kein Zitat: Die Quellen begründen den Umraum, nicht die Zahl.* Satzbild misst: Jeder sichtbare Text. Ausgenommen sind seitlich scrollbare Bereiche (Codezeilen) und `data-rand="frei"`. Abstand mit `--rand` einstellbar. | – | F | M | – | 1 | Satzbild | WCAG 1.4.10 Reflow [Z]; WF Umraum [Z]; BRINGHURST Kap. 8, Seitenränder (Nummer nicht verifiziert) [Z] |
| MA05 | Fliesstext hat einen Zeilenabstand von 115 bis 170 % des Schriftgrads; je länger die Zeile, desto mehr. Satzbild misst: Absätze ab 40 Zeichen und zwei Zeilen: `line-height` geteilt durch den Schriftgrad. Titel sind ausgenommen. | – | W | M | – | 1 | Satzbild | BRINGHURST 2.2.1 [Z]; WF Zeilenabstand [Z] |
| MA06 | Schrift, Zeilenlänge, Zeilenabstand und Umraum gemeinsam abstimmen: Ändert sich eine Ecke, werden die anderen nachgezogen. Lesekomfort ist die Summe, nicht ein Einzelwert. | – | – | – | – | 3 | – | WF Das magische Viereck [Z] |
| MA07 | Höchstens drei Zeilen nacheinander enden mit einem Trennstrich, im Lesetext besser zwei. Mehr bilden am Rand eine Leiter, die als Muster mitliest. Satzbild misst: Absätze: Ein Wort, dessen Kästen über zwei Zeilen laufen, ist getrennt (auch am Bindestrich). Gemeldet ab vier getrennten Zeilen in Folge. | – | W | M | – | 1 | Satzbild | BRINGHURST 2.4.3 [Z] |
| MA08 | Das Dokument nennt seine Sprache (`lang` an `<html>`). Ohne sie trennt der Browser nicht, und Vorleser sprechen falsch aus. Satzbild misst: `lang` an `<html>`, einmal je Seite. | – | F | M | – | 1 | Satzbild | WCAG 3.1.1 Language of Page [Z] |
| MA09 | Kein kleines Wort (Artikel, Präposition, Konjunktion) am Zeilenende, unter dem die nächste Zeile schon aufgehört hat: Es hängt in der Luft und reisst den Satz auseinander. *Abhilfe ist neu rechnen oder umformulieren, nicht binden (LZ11): Gebunden wandert das Problem nur eine Zeile weiter.* Satzbild misst: Absätze: letztes Wort einer Zeile aus der Liste `kleine_woerter_<sprache>` (nach `lang`), und die nächste Zeile endet links davon. | – | W | M | – | 1 | Satzbild | unbelegt |
| MA10 | Überschriften, Titeleien und kurze Zeilen werden nicht getrennt; ein Titel bricht zwischen Wörtern um. Satzbild misst: Titel (`h1` bis `h6`, `legend`, `summary`): ein Wort, dessen Kästen über zwei Zeilen laufen. | – | W | M | – | 1 | Satzbild | unbelegt |
| MA11 | Dasselbe Wort steht nicht an drei Zeilenanfängen oder -enden übereinander: Das Auge springt in die falsche Zeile. Satzbild misst: Absätze: erstes und letztes Wort jeder Zeile, ohne Satzzeichen, Gross- und Kleinschreibung gleich. | – | H | M | – | 1 | Satzbild | unbelegt |
| MA12 | Eine Trennung ist ein Eingriff ins Wort und lohnt sich nur, wo die Zeile ohne den Strich schlechter dasteht. Blocksatz braucht Trennung, Flattersatz nur stellenweise, Titel und Namen nie (MA10). Vor dem Strich mindestens zwei, besser drei Buchstaben, nach ihm drei; kein einzelner Vokal; Wörter unter sechs Buchstaben bleiben ganz; das letzte Wort eines Absatzes auch. Getrennt wird nur, wenn die Zeile spürbar besser schliesst, etwa um eine Silbe. *`hyphens: auto` mit `lang` liefert nur die Trennmuster: wo getrennt werden darf, nicht ob. Wer Leiter, Schlusswort und Mindestgewinn einhalten will, rechnet den Umbruch selbst.* | – | – | – | – | 3 | – | BRINGHURST 2.4.1 [Z]; GFDS [Z] |
| MA13 | Keine Trennung, die ein anderes Wort lesen lässt, auch wenn die Regeln sie erlauben: Ur-instinkt statt Urin-stinkt, Spar-gelder statt Spargel-der, be-inhalten statt bein-halten, Druck-erzeugnis statt Drucker-zeugnis. Im Zweifel an der Wortfuge trennen. *Solche Listen sind nie vollständig; sie wachsen mit dem, was auffällt.* | – | – | – | – | 3 | – | GFDS [Z] |
| MA14 | In Spalten und auf Seiten steht die erste Zeile eines Absatzes nicht allein am Ende (Schusterjunge), die letzte nicht allein am Anfang der nächsten Spalte oder Seite (Hurenkind). In CSS: `orphans: 2; widows: 2`. *Im Fliesstext einer Webseite gibt es weder Spalte noch Seite; die Regel gilt für Druck, Spaltensatz und Paginierung.* | – | – | – | – | 3 | – | unbelegt |
| MA15 | Titel, Zitate und kurze Zeilen brechen nach Sinneinheiten, nicht nur nach Platz: Was zusammen gelesen wird, steht auf einer Zeile. Ausgleichen (MA02) gibt die Form, den Sinn wählt das Auge. | – | – | – | – | 3 | – | unbelegt |
| MA16 | Im Flattersatz ragt keine Zeile deutlich über die davor und die danach hinaus: Sie bildet eine Nase, und der Rand wird unruhig. *Ein leiser Wechsel von langen und kurzen Zeilen gehört zum Flattersatz, darum nur ein Hinweis. Abhilfe ist neu rechnen, nicht trennen.* Satzbild misst: Absätze im Flattersatz: eine Zeile, die um mehr als 4,5 % der Spalte länger ist als die davor und die danach. Die Schlusszeile zählt nicht als Nachbarin. Dasselbe Mass nimmt `umbruch.js`. | – | H | M | – | 1 | Satzbild | unbelegt |

## Umbruchschutz (UB)

Diese Konstruktionen dürfen nicht über ein Zeilenende getrennt werden; der Prüfer setzt dort geschützte Abstände.

- Zahl + Einheit / Währung / ‹Uhr› / ‹Prozent› (ZE01, ZE02, ZE06)
- Tag + Monat (ZA07)
- Initiale + Nachname (SZ09; per Profil abwählbar)
- Nr., S., §, Abb., Tab. + Zahl (AB03, ZA09)
- Anrede/Titel + Name (AB03; per Profil abwählbar)
- Gedankenstrich an das vorangehende Wort (ST01, ST11)
- Abkürzungsteile (AB02)
- Einzelbuchstabe oder Ziffer am Satzanfang und ‹à›: Stil, kein Muss; nur bei Flattersatz in schmalen Spalten
- Auslassungspunkte bei Wortauslassung an das vorherige Wort (AU03)

## Bewusste Ausnahmen (Fehlalarme vermeiden)

3D, 4K, 5G, A4, B2B, 24/7, MP3, H2O, Windows 11, iPhone 16, Versionsnummern v1.2.3, Chemie (CO2 gehört ohnehin CO₂), Software-Einheiten im Code. Adressen, Pfade, Handles, Code und Auszeichnung schützt die Liste ‹schutz›.

## Normen und Sprachen

Wo DIN 5008 (Geschäftskorrespondenz) und Buchtypografie auseinandergehen, sind beide Varianten genannt. DIN 5008 kennt nur ein Leerzeichen; der Satz unterscheidet schmale und geschützte Abstände. Satzparameter je Sprache stehen unter ‹sprachen›, CLDR als Grunddaten, Abweichungen mit Grund. Details: references/sprachen.md.

## Quellen

- **SW**: Schweizerische Bundeskanzlei: Schreibweisungen, 2. Aufl. 2013, korr. 2015 <https://kr-geschaefte.zug.ch/dokumente/11187/3468-2-17179_Beilage2-Schreibweisungen-Bund.pdf>
- **DIN5008**: DIN 5008:2020-03 Schreib- und Gestaltungsregeln für die Text- und Informationsverarbeitung, 2020-03, Berichtigung 1:2020-07, Normtext kostenpflichtig, nur über Sekundärquellen gelesen. <https://www.uni-passau.de/fileadmin/dokumente/beschaeftigte/kommunikation_marketing/webredaktion/DIN_5008.pdf>
- **DIN1338**: DIN 1338 Formelschreibweise und Formelsatz, Im Katalog genannt, nicht gelesen.
- **DUDEN**: Duden, Sprachwissen und Rechtschreibregeln <https://www.duden.de/sprachwissen/rechtschreibregeln>
- **DT**: Forssman, de Jong: Detailtypografie, Ausgabe unklar (Text nennt QuarkXPress 4, InDesign 2.0)
- **BRINGHURST**: Robert Bringhurst: The Elements of Typographic Style, Version 3.0
- **UAX14**: Unicode Standard Annex #14: Unicode Line Breaking Algorithm, Rev. 57, Unicode 18.0.0 <https://www.unicode.org/reports/tr14/>
- **SELNOLIG**: selnolig (LuaLaTeX), Dokumentation 2015/10/26 <https://ctan.org/pkg/selnolig>
- **SI**: BIPM: Le Système international d’unités (SI-Broschüre), Im Katalog genannt, nicht gelesen.
- **IN**: Imprimerie nationale: Lexique des règles typographiques en usage à l’Imprimerie nationale, In sprachen.md genannt, nicht im Wortlaut gelesen.
- **CLDR**: Unicode CLDR, 49.0.0 (npm cldr-misc-full, cldr-numbers-full) <https://cldr.unicode.org/>
- **WF**: Hans Peter Willberg, Friedrich Forssman: Lesetypografie, Das magische Viereck aus Schrift, Zeilenlänge, Zeilenabstand und Umraum. Nicht im Wortlaut gelesen.
- **WCAG**: W3C: Web Content Accessibility Guidelines (WCAG) 2.2 <https://www.w3.org/TR/WCAG22/>
- **GFDS**: Gesellschaft für deutsche Sprache: Die korrekte Worttrennung <https://gfds.de/die-korrekte-worttrennung/>
