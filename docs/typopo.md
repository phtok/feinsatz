# typopo als zweite Messlatte

Stand 7. 12. 2026 · typopo `c49e202` (3.2.0, MIT) · Regeldatei 1.0.0 · Lauf: `python3 tests/typopo_abgleich.py <typopo-Klon>`

Seit Regeldatei 1.1.0 behoben: die Fehlalarme `emoticon :)` (LZ02) und `[ ]` (LZ04), das mehrfache Mal-Zeichen `5 x 4 x 3` (ZE09).

Die Testfälle von typopo werden statisch gelesen (kein fremder Code läuft) und durch unseren Prüfer geschickt: de bzw. de-CH, Reparatur A und H. Kein Tor, eine Fundgrube.

## Ergebnis

| | de-de | de-ch |
|---|---|---|
| Fälle | 1 661 | 1 661 |
| gleich | 397 | 445 |
| gleich bis auf schmal/breit geschützt | 12 | 12 |
| nur typopo ändert | 801 | 808 |
| beide ändern, verschieden | 406 | 352 |
| nur wir ändern | 45 | 44 |

Rund ein Viertel deckungsgleich. Der Rest teilt sich in drei Sorten.

Derselbe Vergleich an ganzen Texten, mit festgehaltenen Fassungen: [wirksamkeit/README.md](../wirksamkeit/README.md).

## 1 Lücken bei uns (Kandidaten für die Regeldatei)

| Thema | Beispiel (typopo) | Regel |
|---|---|---|
| Gedankenstrich mit Sonderabständen oder ohne Abstand | `and⸱—ǀshe` → `and⍽– she`; `10–and` → `10⍽– and` | ST01 |
| Drei Bindestriche, doppelter Halbgeviertstrich | `word --- word`, `word –– word` → `word⍽– word` | ST08 |
| Gemischte Leerzeichen zusammenfassen | `How   ǀ  many` → `How many` | LZ01, LZ09 |
| Doppelte oder fünf Auslassungspunkte | `ending……`, `[ ….. ]`, `Sentence .. another` | AU01, AU02 |
| Kein Abstand nach `[…]` | `[…]with` → `[…] with` | AU04 |
| Apostroph statt Anführung | `rock 'n' roll` → `rock⍽’n’⍽roll` (wir: ‚n‘) | AZ06 |
| Mehrfaches Mal-Zeichen | `5 x 4 x 3` → `5⍽×⍽4⍽×⍽3` (wir nur das erste) | ZE09 |
| Doppelpunkt nach Abkürzung am Satzende, nicht deutsch | `Apple Inc..` → `Apple Inc.` | AB05 |
| Ungepaarte und gemischte Anführungen | `«quoted material«` → `„quoted material“` | AZ01, AZ02 |
| Zeichen, die wir nicht kennen | `(c)` → `©`, `(r)` → `®`, `m2` → `m²`, `-+` → `±`, `# 9` → `#9` | neu |

## 2 Andere Konvention (bewusst, keine Änderung)

| Thema | typopo | wir | Grund |
|---|---|---|---|
| Gedankenstrich de-de | `andǀ–ǀshe` (Haarspatium beidseits) | `and⍽– she` | ST01: Umbruchschutz vor dem Strich; de-ch stimmt mit uns überein |
| Initialen und Namen | `J.⍽Novak` | `J. Novak` | Profil kann Namen frei lassen (SZ09 per Profil aus) |
| Zahl und Einheit | `152 mm` bleibt | `152⸱mm` | ZE02 |
| Satzzeichen in Anführung | `„big dog,“` (US-Satz) | `„big dog“,` | deutsche Regel |
| Leerzeilen | `line⏎⏎line` → `line⏎line` | bleibt | kein Feinsatz, Gliederung des Autors |

## 3 Fehlalarme bei uns

| Eingabe | wir | richtig | Regel |
|---|---|---|---|
| `emoticon :)` | `emoticon:)` | bleibt | LZ02 (behoben 1.1.0) |
| `[ ]` (Markdown-Kästchen) | `[]` | bleibt | LZ04 (behoben 1.1.0) |
| `'Email` am Anfang | `’Email` | bleibt (Zitatbeginn möglich) | AZ01/H |
| `20%–30%` | `20⸱%–30⸱%` | strittig: typopo lässt stehen | ZE03 |

## Gegenlauf: typopo auf unsere Beispiele

Stand 8. 12. 2026 · typopo 3.2.0 · Regeldatei 1.1.0 · Lauf: `node tests/typopo_gegenlauf.mjs` (Locale de-de, de-ch für de-CH)

| | Zahl |
|---|---|
| falsch → typopo trifft unser richtig | 28 |
| … bis auf schmal/breit geschützt | 11 |
| … typopo ändert anders | 18 |
| … typopo lässt stehen | 25 |
| richtig bleibt richtig | 83 |
| richtig wird verdorben | 18 |

Von 82 Fehlern behebt typopo 39 (48 %). Was es stehen lässt, ist fast
ganz Ring 1 unserer Zahlen: Zahl und Einheit, Prozent, Währung,
Tausendergliederung, Bis-Strich, Gleichheitszeichen, IBAN.

### typopo verdirbt Richtiges

| Regel | richtig | typopo |
|---|---|---|
| ZA07 | `2026-12-07` | `2026–12–07` (ISO-Datum zerstört) |
| ST03, ST05 | `Mo–Fr`, `Basel–Zürich` | `Moǀ–ǀFr` (Bis-Strich als Gedankenstrich) |
| ST07 | `Ein - und Ausgang` (falsch) | `Einǀ–ǀund Ausgang` (Ergänzungsstrich verloren) |
| ZE04 | `20⸱°C` | `20°C` |
| ZE12 | `1⸱:⸱1000` | `1:⸱1000` |
| AU03 | `Er sagte⍽…` | `Er sagte…` |
| AZ03 | `‚ja‘` (halbe Anführung) | `„ja“` |
| SZ04, ZE10, LZ03, ZA04 | `Müller & Co.`, `−5 Grad`, `3,14 und` | bindet Wörter, die frei bleiben sollen |

### Folgerung

Kein Abgleich nach typopo hin. Mitnehmen nur, was in Teil 1 als Lücke
steht. Die Konventionen beim Gedankenstrich (Haarspatium beidseits) und
bei Initialen bleiben bewusst verschieden.
