# Sprach- und Regionsunterschiede bei Abständen

`⸱` = U+202F schmal geschützt · `⍽` = U+00A0 geschützt · `␣` = Leerzeichen

| Thema | de-DE / de-AT | de-CH | en-US | en-GB | fr-FR | fr-CH |
|---|---|---|---|---|---|---|
| Anführung primär | „…“ oder »…« | «…» | “…” | ‘…’ (oft) / “…” | «⸱…⸱» | «…» (oft ohne Abstand) |
| Anführung sekundär | ‚…‘ / ›…‹ | ‹…› | ‘…’ | “…” | “…” bzw. ‹⸱…⸱› | ‹…› |
| Abstand vor `; ! ?` | keiner | keiner | keiner | keiner | `⸱` | `⸱` (oft keiner) |
| Abstand vor `:` | keiner | keiner | keiner | keiner | `⍽` (oder `⸱`) | `⸱` / keiner |
| Gedankenstrich | `⍽–␣` | `⍽–␣` | `—` ohne Abstände | `⍽–␣` | `⍽–␣` | `⍽–␣` |
| Abkürzung mehrteilig | `z.⸱B.` | `z.⸱B.` | `e.g.`, `i.e.` (ohne Abstand) | `eg`, `ie` oft ohne Punkte | `p.⸱ex.` | `p.⸱ex.` |
| Zahl + % | `5⸱%` | `5⸱%` | `5%` | `5%` | `5⸱%` | `5⸱%` |
| Tausender | `12⸱345` (Punkt unbelegt, meiden) | `12⸱345`; Apostroph `12’345` laut Bundeskanzlei veraltet (SW 512) | `12,345` | `12,345` | `12⸱345` | `12’345` (unbelegt) |
| Dezimal | `3,14` | `3,14` (Beträge `3.50`) | `3.14` | `3.14` | `3,14` | `3,14` / `3.50` |
| Währung | `10⸱€`, `10,50⸱€` | `CHF⸱10.50`, `Fr.⸱10.–` | `$10` | `£10` | `10⸱€` | `10⸱CHF` / `CHF⸱10.–` |
| Datum | `7.⍽Dezember 2026` | `7.⍽Dezember 2026` | `December⍽7, 2026` | `7⍽December 2026` | `7⍽décembre 2026` | wie fr |
| Uhrzeit | `14:30⸱Uhr` | `14.30⸱Uhr` (Doppelpunkt falsch, SW 533) | `2:30⍽p.m.` | `2.30⍽pm` | `14⸱h⸱30` | `14⸱h⸱30` |
| Bis-Strich | `10–12` | `10–12` | `10–12` | `10–12` | `10-12` / `10–12` | |
| ß | ja | **nein** (ss) | – | – | – | – |
| Satzende-Abstand | einfach | einfach | einfach (Doppel veraltet) | einfach | einfach | einfach |

Hinweise
- **de-AT**: wie de-DE. Abweichende Monatsnamen (`Jänner`, `Feber`) gehören in die Datumsregel.
- **de-CH**: Guillemets zeigen nach außen und stehen ohne Abstand. „Leerschlag“ ist der übliche Begriff. Den Tausender-Apostroph nennt die Bundeskanzlei veraltet (SW 512), gegliedert wird mit schmalem Abstand; Uhrzeit mit Punkt (SW 533). Massgeblich: Schreibweisungen der Bundeskanzlei, 2013/2015. Die Rundung auf 5 Rappen (`Fr. 12.35`) ist kein Abstandsthema, wohl aber `.–` mit Halbgeviertstrich.
- **fr**: Die Imprimerie nationale empfiehlt `⸱` vor `; ! ?` und innerhalb der Guillemets und `⍽` (Wortabstand, geschützt) vor `:`. Vor `%` steht ein Abstand.
- **en**: Kein Abstand vor Satzzeichen. Das Komma steht in den Anführungen (US: `“word,”`). Der Geviertstrich ohne Abstand (US) braucht eine Schrift mit nicht zu breitem `—`. Sonst ein Haarspatium davor und danach.
- **Mehrsprachige Dokumente**: Die Sprache jedes Abschnitts auszeichnen (`lang`, InDesign-Sprache im Zeichenformat). Das Prüfskript mit `--lang` pro Datei oder Abschnitt aufrufen.
