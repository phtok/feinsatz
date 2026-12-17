# Recherche 2026-12: Belege, Korrekturen, Ergänzungen

Stand: 2026-12-07. Kennzeichnung: **[P]** Primärquelle selbst gelesen · **[S]** nur Sekundärquelle oder Suchauszug · **unbelegt** = nicht gefunden. Normtexte (DIN 5008, DIN 1333) sind kostenpflichtig und wurden nicht im Wortlaut gelesen. Alles zu DIN 5008 ist daher [S].

## 1 DIN 5008: Fassung
- Aktuell ist DIN 5008:2020-03, Berichtigung 1:2020-07 (betrifft nur Briefvorlagen Form A/B). [S] de.wikipedia (Ausgabenliste endet 2020-03).
- Eine Fassung 2025 ist nicht erschienen. DIN führt ein Projekt «DIN 5008», Nr. 04301256, Beginn 2025-11-21, Status Projekt, kein Veröffentlichungstermin. [P] DIN-Projektseite. Einen Entwurf fand ich nicht. Der Entwurf 2019-04 wurde zurückgezogen [S].
- Neu 2020 (Wikipedia, [S]): Abschnitt zum geschützten Leerzeichen, Zahlenschreibung (IBAN, Datum, Uhrzeit), Unterscheidung Kurz-/Langstrich.

## 2 Korrekturen am Skill (Datei: alt → neu, Quelle)

**text-regeln.md**
1. **ZA01** «Vierstellige optional» → vierstellige Zahlen **nicht** gliedern (DIN 5008:2020 [S]: Gliederung ab 5 Stellen, bis 4 Stellen ungegliedert; Bundeskanzlei SW 512 [P]: «Besteht eine Zahl aus vier Ziffern, so wird die erste nicht abgesetzt»). Ausnahme Tabellen: Kommen 5-stellige Zahlen vor, auch 4-stellige gliedern (SW 513 [P]). «Auch nach dem Komma» ist **unbelegt**.
2. **ZA03** «Tausenderpunkt nach Duden und DIN 5008 bei Geldbeträgen zulässig» → **unbelegt**. Bundeskanzlei SW 512: «Nicht korrekt ist die Gliederung mit Punkten oder Kommas» [P].
3. **ZA06** Telefon: DIN-Format `+49 851 123456-123` ohne Klammern bestätigt [S] (Uni Passau; LDBV Bayern 2024). «Geschützt» ist unbelegt. Schweiz: Bundeskanzlei SW 519 [P] gliedert `026 324 11 13` (3-3-2-2), international `+ 41 26 324 11 13` ohne Null, «falsch: 0041». Skill-Beispiel `+41 44 123 45 67` passt dazu. Der Text sagt «+» «ohne Leerzeichen», die Beispiele zeigen ein Leerzeichen. Unklar, nicht als Regel übernehmen.
4. **ZE08/Uhrzeit**: DIN `05:30 Uhr` mit Doppelpunkt [S] (Passau). Bundeskanzlei SW 533 [P]: «Punkt (kein Doppelpunkt)». Für de-CH amtlich daher `14:30 Uhr` = Fehler, nicht nur «zulässig».
5. **ST03** Bis-Strich ohne Abstand: nur teilweise belegt. Bundeskanzlei SW 234 [P]: ohne Leerzeichen (`16–17 Uhr`). DIN 5008 [S] (Passau): **mit** Leerzeichen (`09:30 – 10:00 Uhr`, `7 – 10 Euro`). Regensburg-Merkblatt [S]: ohne Abstand nur in typografisch anspruchsvollen Texten. Duden: Streckenstrich «meist ohne Spatium» [P] duden.de/rechtschreibung/Streckenstrich; zum «bis»-Strich keine Abstandsregel gefunden. → Regel normabhängig machen (DIN-Brief: mit; Satz, Bund: ohne).
6. **ST04** stimmt mit SW 233 überein (`Schweiz – Vereinigte Staaten` mit Abstand bei mehrteiligen Ausdrücken) [P].
7. **ZE10** Minus: Bundeskanzlei SW 235 [P] verwendet den Halbgeviertstrich als Minus (`–30 °C`), der Skill U+2212. Typografisch ist U+2212 üblich, aber in de-CH-Amtstexten ist `–` kein Fehler (Hinweis statt Warnung).
8. **ZA09** Stufe `F` für `§5`: unbelegt. DIN-Regel zu § nicht gefunden. Detailtypografie [P]: Währungs-, Paragraf- und Prozentzeichen ohne Abstand «zu eng», mit Wortabstand «zu weit», also spationieren → Stufe `W`.
9. **AB02** «schmal geschützt»: Bundeskanzlei SW 438 [P] und DIN [S] verlangen ein Leerzeichen, Zusammenhalt per Festabstand. Detailtypografie [P]: «Flexibles Leerzeichen» ≈ 25 % (DTP-Geviert) bzw. 20 % (Standard-Geviert) für Abkürzungen, Daten, Bis-/Schrägstrich, Prozent; geschützt. Bringhurst 2.1.5 [P] (Initialen): Haar-/Thinspace oder kein Abstand. Der Skill-Zweig stimmt, die Zuordnung «DIN = einfach geschützt, Buchsatz = schmal» ist belegt.
10. **ZE03** Prozent: Bundeskanzlei SW 554 [P] Festabstand. Detailtypografie [P]: `23 % Verlust` richtig, `23%` falsch. **Neu**: in Zusammensetzungen **kein** Abstand (`0,5‰-Grenze`, SW 555), Ableitung `4,5-prozentig` (SW 556) [P]. Das Skript darf `%-Grenze` nicht melden.
11. **AU02** und **AU04** passen zu SW 212/213 [P] und Duden D 17–18 [S]. In Zitaten bleibt der Satzschlusspunkt hinter der Auslassung (SW 213).
12. **SZ01/SZ02** Schrägstrich: Duden-Empfehlung [P] (duden.de «Der Schrägstrich»): ein Wort je Seite ohne, mehrere Wörter mit Leerzeichen; die amtlichen Regeln legen sich nicht fest. SW 252/253 [P] gleich; `Maria Müller/Manuela Meier` ist laut SW 257 falsch. DIN 5008 [S]: ohne Abstand, bei Wortgruppen darf Abstand stehen.
13. **AZ04** bestätigt: Bundeskanzlei SW 202 [P]: `»…«` in amtlichen Texten nicht zulässig; Abstand außen. Bringhurst (Kap. 5, Abschnitt zu Guillemets; Nummer nicht verifiziert) [P] nennt dünne Spatien zwischen Guillemets und Text als «customary»; `de-CH` «ohne Innenabstand» ist also Bundes-, nicht Buchsatz-Regel.
14. **AZ07**: Genitiv von Namen auf s/z/x mit Apostroph ist **richtig** (`Buess’ Rücktritt`, SW 209 [P]). Das Skript darf das nicht melden.
15. **LI01/LI02** (Ligaturen): Detailtypografie [P]: keine Ligatur an Wortfugen **und** nicht bei Vor-/Nachsilben (`Auflage`, `kaufte`, `teuflisch`), wohl aber an Trennfugen (`hoffen`, `Offizier`, `Teflon`). selnolig (Doku 2015/10/26, [P]) nach Duden-Aussagen: Präfix `auf-` unterdrücken; Suffixe `-fach/-faltig` (ff), `-lich/-ling/-lein/-los` (fl) unterdrücken; Suffixe `-ig/-in/-isch` **nicht** unterdrücken (`streifig`, `Chefin`); `fb fh fj fk` global unterdrücken (Ausnahmen `Kafka`, `Fjord`); `Aufl.` behält fl. Die Duden-Primärregel selbst fand ich nicht (**unbelegt**). Beide Quellen widersprechen sich bei `-ig/-isch`.

**font-kerning.md**
17. **Leerzeichen-Tabelle**: Unicode NamesList 18.0.0 [P]: U+2009 «typically 1/5 or 1/6 em» (167–200); U+200A «1/10 to 1/16 em» (62–100); U+202F «should be the same width as thin space». Skill: U+2009 125–200, U+200A 40–100. → Untergrenzen anheben oder als Toleranz kennzeichnen. Bringhurst-Glossar [P]: thin M/5 (Computersatz auch M/6, M/8), hair M/24. Der Name «Achtelgeviert» für U+2009 (SKILL.md Z. 87) ist missverständlich: Detailtypografie [P] nennt InDesign-«Viertelgeviert» in Wahrheit Achtelgeviert, «da ist einiges durcheinander».
18. **K11** «U+00A0 = U+0020, Abweichung Fehler»: bestätigt durch FontBakery `whitespace_widths` [P] (Google-Workspace-Begründung). Fehlendes Pendant: `whitespace_glyphs` (U+0020, U+00A0 empfohlen).
19. K07 hat ein Pendant: FontBakery `tabular_kerning` und `tnum_glyphs_equal_widths` [P].
20. Tracy-Gruppentabelle (K10), «Mindestabstand 1,5 % UPM», «Kernwerte −150…+60»: **unbelegt**. Zu Tracy nur Sekundärquellen: feste Verhältnisse weniger Seitenwerte, einige Glyphen «visuell» (ub.edu) [S].

**satz-und-layout.md**
21. **Versalien** +50…+120: Bringhurst 2.1.6 [P]: Folgen von Versalien/Kapitälchen **5–10 %** der Schriftgröße (50–100 Einheiten); Titelzeilen mit Wortabstand 20–25 %; Inschriften 5–100 %; lange Ziffernfolgen leicht sperren («strings of three or more may need a little air»). Obergrenze 120 und Kapitälchen-Untergrenze 30 sind unbelegt; Kapitälchen hier gleich Versalien (50–100). Forssman/de Jong: «etwas sperren», keine Prozentwerte gefunden (**unbelegt**). Bringhurst 2.1.7 [P]: Ligaturen weglassen bei gesperrtem Text (stützt LW02).
22. **Trennung**: Detailtypografie [P]: «mehr als drei Trennungen in Folge unzulässig»; mindestens drei Buchstaben am Zeilenanfang «außer in sehr schmalen Kolumnen». Skill (max. 2, höchstens 3) ist strenger, vertretbar. Beispiele sinnentstellender Trennungen [S] (lehrerfortbildung-bw.de): `bein-halten`, `Aussen-dung`, `Anal-phabet`, `Urin-stinkt`, `Tex-te`, `Wachs-tube`, `eineng-en`, `Stiefel-tern`. Skill-Beispiel «`Spar-gelder` statt `Spargel-der`» **unbelegt**.
23. **CSS-Stand** (MDN browser-compat-data 8.1.12, 2026-12-03 [P]):
    - `hyphenate-limit-chars`: Chrome 109, Firefox 137, Safari 27.3. `-webkit-hyphenate-limit-before/after` bleibt für ältere Safari.
    - `hanging-punctuation`: nur Safari (voll ab 26.5; davor teilweise, `'` und `"` nicht hängend). Chrome, Firefox: nein. Kommentar «Safari» stimmt.
    - `text-wrap: pretty`: Chrome 117, Safari 26, **Firefox nein**. `balance`: Chrome 114, Firefox 121, Safari 17.5.
    - `orphans`/`widows` (Skill §4): **Firefox nein**, Chrome 25, Safari 1.3.
    - `text-autospace` (Chrome 140, Firefox 145, Safari 18.4) und `text-spacing-trim` (nur Chrome 123, experimentell; braucht `halt`/`chws`) betreffen CJK/Latein-Abstände, **nicht** deutschen Satz. Nicht empfehlen.
    - Can I use selbst: keine Daten abrufbar (Seite ohne Tabelle); BCD ist die Datengrundlage von MDN.

## 3 Unicode (Frage 4) [P]
- UAX #14 Rev. 57 (Unicode 18.0.0) und LineBreak-18.0.0: U+00A0 **GL**, U+202F **GL**, U+2007 **GL**, U+2011 **GL**, U+2060 **WJ**; U+2008–200A (also U+2009 thin, U+200A hair) **BA**, also umbrechbar. «NARROW NO-BREAK SPACE has exactly the same line breaking behavior as NO-BREAK SPACE, but with a narrow display width.» Der BA→GL-Wechsel für U+2009 wurde nicht vollzogen. SKILL.md Z. 87/95 stimmt; der Notbehelf `U+2060 + U+2009 + U+2060` ist nach WJ-Definition («glue together left and right neighbor») korrekt.
- PRI #308: Die Line-Break-Eigenschaft von U+202F blieb GL; geändert wurde Word_Break (Mongolisch).
- Justierung: «occasionally spaces marked by U+2009 are subject to expansion» (UAX #14). Dass U+00A0 beim Blocksatz mitdehnt, U+202F nicht, behauptet nur ein Einzelvorschlag (L2/19-169) [S]. Browser-Verhalten: unbelegt.

## 4 FontBakery (Frage 5) [P, Quelltext PyPI 1.1.0 und 0.12.0]
Passende Checks: `gpos_kerning_info` (WARN, wenn kein GPOS-PairPos; Monospace ausgenommen), `opentype/kern_table` (Legacy-`kern` v0 optional), `tabular_kerning`, `tnum_glyphs_equal_widths`, `whitespace_widths`, `whitespace_glyphs`, `whitespace_ink`, `math_signs_width`, `legacy_accents` (U+00B4 als Apostroph-Gefahr), `gdef_spacing_marks`, `gpos7` (CoreText ignoriert GPOS7), `ligature_carets`, `shaping/collides` (braucht eigene Testsuite, tdd-for-otl). `com.google.fonts/check/kerning_for_non_ligated_sequences` steht in 0.12.0 (Ligaturen-Paare brauchen Kerning, z. B. `f+i`); in 1.1.0 nicht mehr gefunden. Adhesion Text: Miguel Sousas Testtext-Seite (leonidas.net [S]), Autorschaft Dritter unbelegt. Impallari-Methode: **nicht gefunden**.

## 5 Maschinell prüfbare Lücken im Skill (Vorschläge)
1. de-CH amtlich: `»…«` melden (SW 202); `Fr. 23,50` → `Fr. 23.50`, `Fr. 23.-`/`23.—` → `23.–` (SW 236, 514); Uhrzeit mit Doppelpunkt; Tausender mit `’`, `.`, `,`.
2. Bis-Strich: `von 1939–1945`, `vom 1.–15. April` (falsch, SW 234); `vier- – fünfmal` (Strich trifft Bindestrich); `3- bis 4-mal`.
3. Mehrgliedrige Abkürzung am Satzanfang großgeschrieben (`Z. B.`, SW 436).
4. Vierstellige Zahl mit Gliederung melden (außer Tabellenspalte mit 5-stelligen Werten).
5. Prozent-Zusammensetzung ohne Abstand (`0,5‰-Grenze`) als erlaubt; `5%ig` → `5-prozentig`.
6. Genitiv-Apostroph bei s/z/x nicht melden.
7. Ligatur-Kandidaten nach selnolig-Mustern: `auf` + `b f h i j k l t`, `-fach`, `-lich`, `-lein`, `-los`, `-ling` (ZWNJ); `-ig/-in/-isch` ausnehmen. Ob ZWNJ in allen Browsern die Ligatur löst: unbelegt.
8. Trennausschlussliste (Punkt 22), CSS-Fallbacks: `@supports` für `hyphenate-limit-chars`, Hinweis auf fehlendes `widows/orphans`/`pretty` in Firefox.
9. Fontprüfung: U+2060 und U+2007 in die Glyphenliste (umsetzung.md Z. 109 nennt beide nicht).

## 6 Offen / unbelegt
DIN 5008 im Wortlaut (Prozent, §, Einheiten, Tausenderpunkt bei Geld, Uhrzeit-Punkt), DIN 1333/1338 (Skill nennt beide), Duden-Kapitel «Textverarbeitung und E-Mails» (SKILL.md Z. 128), fr-CH `12’345`, Schweizer Typografie-Verbände (SVTI u. ä.) nicht gefunden, Impallari, Duden-Primärregel zu Ligaturen.

## 7 Quellen
- DIN-Projekt: https://www.din.de/en/getting-involved/standards-committees/nia/projects/wdc-proj:din21:397149073
- DIN 5008 Überblick: https://de.wikipedia.org/wiki/DIN_5008
- Uni Passau (DIN 5008): https://www.uni-passau.de/fileadmin/dokumente/beschaeftigte/kommunikation_marketing/webredaktion/DIN_5008.pdf
- Uni Regensburg (Suchauszug): https://www.uni-r.de/assets/zentrum-sprache-kommunikation/dokumente/schreibberatung/Leporello-DIN5008_Linksbund.pdf
- LDBV Bayern Telefonnummer: https://gewan-client.bayern.de/mam/handbuecher/faq_telefonnummer_din_5008.pdf
- Bundeskanzlei Schreibweisungen, 2. Aufl. 2013 (korr. 2015), Kopie: https://kr-geschaefte.zug.ch/dokumente/11187/3468-2-17179_Beilage2-Schreibweisungen-Bund.pdf
- Duden Schrägstrich: https://www.duden.de/sprachwissen/sprachratgeber/Der-Schr%C3%A4gstrich
- Duden Gedankenstrich: https://www.duden.de/sprachwissen/rechtschreibregeln/gedankenstrich
- Duden Streckenstrich: https://www.duden.de/rechtschreibung/Streckenstrich
- Duden Regeln (D 13–18, nur Suchauszug): https://www.duden.de/sprachwissen/rechtschreibregeln
- UAX #14: https://www.unicode.org/reports/tr14/
- LineBreak.txt: https://www.unicode.org/Public/UCD/latest/ucd/LineBreak.txt
- NamesList.txt: https://www.unicode.org/Public/UCD/latest/ucd/NamesList.txt
- PRI #308: https://www.unicode.org/review/pri308/pri308-background.html
- L2/19-169: https://www.unicode.org/L2/L2019/19169-nnbsp-thin-space.pdf
- MDN BCD 8.1.12: https://unpkg.com/@mdn/browser-compat-data@8.1.12/data.json
- FontBakery: https://pypi.org/project/fontbakery/
- Bringhurst, *Elements of Typographic Style*, Version 3.0 (inoffizielle PDF-Kopie): https://literature.wolkersdorfer.info/literature/The%20Elements%20of%20Typographic%20Style.pdf
- Forssman/de Jong, *Detailtypografie* (inoffizielle PDF-Kopie, Ausgabe unklar, Text nennt QuarkXPress 4/InDesign 2.0): https://literature.wolkersdorfer.info/literature/Detailtypografie.pdf
- selnolig: https://ctan.org/pkg/selnolig
- Trennung (BW): https://lehrerfortbildung-bw.de/st_digital/medienkompetenz/gestaltung-typografie/schrlesb/trennung/trennung.pdf
- Adhesion: https://leonidas.net/tag/transcript/
- Tracy: https://www.ub.edu/artsgrafiques/node/560
