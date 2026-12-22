# /feinsatz

**Typografie als Code.** Mikrotypografie prüfen und reparieren: Abstände, Striche, Anführung, Abkürzungen, Zahl und Einheit. Ohne Sprachmodell, mit einsehbaren Regeln und Belegen.

Im Browser prüfen und nachschlagen: **[fein.saetzerei.com](https://fein.saetzerei.com)**

```sh
pip install git+https://github.com/phtok/feinsatz@v0
feinsatz init          # feinsatz.json und CI-Vorlage
feinsatz check         # Tor: Exit 1 bei Fund
feinsatz check --alle  # dazu Hinweise (H) und Meldungen (M); die halten das Tor nie auf
feinsatz fix           # sichere Korrekturen schreiben
feinsatz stand         # Funde je 1000 Zeichen, Anteil behebbar und ausgenommen
```

```text
✗ README.md:3:15  AB01/A  Mehrteilige Abkürzung braucht Abstand zwischen den Teilen: [z.B.] 10kg → z.⸱B.
✗ README.md:3:20  ZE01/A  Zahl und Einheit „kg“ brauchen Abstand: z.B. [10kg] Mehl → 10⸱kg
```

Je Fund: Datei, Zeile und Spalte, Regel und was der Prüfer darf (`A` ändern, `H` vorschlagen, `M` melden). `--json` gibt dazu die wirksame Sprache, Anfang und Ende als Zeichenposition und den Ersatz zweimal: in echten Zeichen (`ersatz`) und mit Stellvertretern zum Lesen (`anzeige`: `⸱` schmal geschützt, `⍽` geschützt).

## Drei Ringe

| Ring | Was | Befehl |
|---|---|---|
| 1 Tor | was eine Maschine ohne Geschmack entscheidet: Abstände, Striche, Anführung, Versalien | `feinsatz check`, `feinsatz fix` |
| 2 Schrift | technische Güte einer Schrift: Kerning, Kollisionen, Leerzeichenbreiten | `feinsatz schrift <datei>` |
| 3 Urteil | Schriftwahl, Komposition, Trennung im Einzelfall | Lexikon, Agentin Typografin; nie Tor |

Was ein Fund bedeutet, beantworten vier Fragen, im Kern wie im Satzbild:

| Frage | Antworten |
|---|---|
| Was wird untersucht? | Text (Kern), Schrift (`feinsatz schrift`), Satzbild (Browser) |
| Warum gilt es? | Konvention, Hausentscheid (Profil), Richtwert, Gestaltungsprinzip: je Regel mit Beleg im Lexikon |
| Was darf der Prüfer? | ändern (`A`), vorschlagen (`H`), melden (`M`); im Lexikon empfohlen und heute getrennt |
| Was folgt für die Freigabe? | blockieren (✗ Tor), berichten (· Hinweis, ○ Meldung), ausnehmen (Profil, `data-feinsatz="aus"`) |

Im Kern entscheidet, was der Prüfer darf: Was er sicher ändern kann, ist Tor. Im Satzbild, wo er nichts ändert, entscheidet die Stufe: Fehler und Warnung sind Tor, Hinweis nur Bericht.

Dazu das abwählbare **Satzbild**: die Familie MA (Zeilenmass, Umbruch, Rand, Durchschuss, Sprache), im Browser gemessen (`browser/`). Gegen Cliffhanger, Nasen und Stapel rechnet `browser/umbruch.js` den Flattersatz, statt kleine Wörter zu binden. Zugeklappte `<details>` misst das Satzbild aufgeklappt.

## Einrichten

**GitHub Actions**, eine Zeile im Workflow:

```yaml
- uses: phtok/feinsatz@v0
```

`feinsatz init` legt genau diesen Workflow an. Eingaben: `pfade`, `hinweise: true`, `satzbild: true`, `satzbild-ordner`, `satzbild-profil`.

**Claude Code**, als Plugin:

```text
/plugin install feinsatz --marketplace phtok/feinsatz
```

Oder in zwei Schritten: `/plugin marketplace add phtok/feinsatz`, dann `/plugin install feinsatz@feinsatz`.
`feinsatz init --claude` trägt das Plugin in `.claude/settings.json` ein; wer das Repo öffnet, bekommt es angeboten.

| Teil | Was |
|---|---|
| `/feinsatz` | prüfen (leer oder Pfad), `reparieren`, `erklären <ID oder Text>`, `einrichten` |
| Skill `mikrotypografie` | Regeln, Leerzeichen je Ausgabeformat, Schrift, Satz und Layout, Umsetzung in CSS, InDesign, LaTeX |
| Agentin `korrektor` | Ring 1 und 2: Durchsicht samt Hinweisen im Kontext, Schriftprüfung |
| Agentin `typografin` | Ring 3: Urteil mit Gründen, ändert nichts |
| Hook | repariert nach jedem Schreiben Ring 1 still in der Datei, nur in Projekten mit `feinsatz.json` |

Das Plugin bringt `feinsatz` mit (`bin/feinsatz`); es braucht nur Python ab 3.10.

**pre-commit:**

```yaml
- repo: https://github.com/phtok/feinsatz
  rev: v0.1.0
  hooks: [{id: feinsatz}]
```

## feinsatz.json

```json
{
  "sprache": "de-CH",
  "dateien": ["**/*.md", "**/*.html"],
  "ignorieren": ["archiv/**"],
  "profil": "typo-profil.json"
}
```

| Feld | Standard |
|---|---|
| `sprache` | `de`; in HTML gilt `<html lang>`, in HTML und Markdown je Element `lang` oder `xml:lang` |
| `dateien` | Markdown und HTML |
| `ignorieren` | dazu immer `node_modules`, `dist`, `build`, `vendor` und alles aus `.gitignore` |
| `profil` | keines: alle Regeln, Tor = sicher reparierbar (A), Hinweis = heuristisch (H), Meldung = nur melden (M) |

Sprachen: `de`, `de-CH`, `de-AT`, `en`, `en-GB`, `fr`, `fr-CH`.

- **Region unbekannt** (`de-LI`, `fr-BE`): es gilt die Hauptsprache.
- **Sprache unbekannt** (`it`): nur sprachneutrale Regeln, keine Anführungen, Striche oder Abstände nach Sprache; der Bericht nennt die Sprache.
- **Sprachwechsel**: `<span lang="fr">` im deutschen Text wird französisch gesetzt, danach gilt wieder die Sprache aussen.
- **Richtung unklar** (`Wort"Wort`, zweite Ebene, Tag direkt nach einem Wort): keine Änderung, sondern ein Hinweis mit Vorschlag, für alle geraden Anführungen dieses Absatzes.

## Profil

Ein Profil hält die Entscheide eines Hauses oder Projekts fest; es ändert keine Regel (Schema: `feinsatz/regeln/profil.schema.json`).

```sh
feinsatz profil                    # acht Fragen, schreibt typo-profil.json und trägt es in feinsatz.json ein
feinsatz profil --fragen           # nur zeigen: Satzproben, Gründe, was sich ändert
feinsatz profil --sprache de-CH --titel "Mein Haus" --antwort anfuehrung=innen --antwort uhrzeit=doppelpunkt
```

Dieselben Fragen stellt die Website unter [Hausstil](https://fein.saetzerei.com/#hausstil), mit derselben Datei als Ergebnis: Anführung, ss oder ß, Gedankenstrich, Uhrzeit, Namen binden, ‹je Folge›, was rot ist, Satzbild. Wer den Standard behält, bekommt keinen Eintrag. `--ueberschreiben` erneuert ein Profil und lässt stehen, was von Hand darin steht. ss oder ß und ‹je Folge› hält das Profil nur fest (`entscheide`); geprüft werden sie nicht.

```json
{
  "id": "mein-haus",
  "titel": "Hausprofil",
  "version": "1.0.0",
  "regeln": "1.7.0",
  "schmal": {"zeichen": "nbsp", "grund": "Schrift ohne U+202F"},
  "aus": {"regeln": ["SZ09"], "grund": "Namen nie binden"},
  "nie_melden": [{"regel": "ZE01", "stelle": "\\d(?:px|rem)$", "grund": "CSS-Einheiten"}],
  "sprachen": {"de": {"anfuehrung": "innen", "uhrzeit": "punkt", "grund": "Buchsatz"}},
  "tor": "H",
  "satzbild": {"max": 65, "grund": "lange Texte"}
}
```

| Feld | Was |
|---|---|
| `version`, `regeln` | Fassung des Profils, Fassung der Regeldatei |
| `sprachen` | nur Deutsch: `anfuehrung` (`unten` „…“, `innen` »…«, `aussen` «…») und `uhrzeit` (`doppelpunkt`, `punkt`), unabhängig vom Land |
| `tor` | `H` macht auch Vorschläge rot |
| `satzbild` | `an`, `max`, `rand` für `browser/satzbild.mjs --profil typo-profil.json`; Schalter gehen vor |

Jede Ausnahme in `nie_melden` nennt ihren `grund`; `meldung` hält den Link zum Issue, wenn sie als Fehlalarm gemeldet ist. `stelle` ist ein Muster auf die Fundstelle, `umfeld` eines auf die Stelle samt einem Zeichen davor und drei danach.

## Ausnahmen

| Wo | Wie |
|---|---|
| Zeile | Vermerk `feinsatz: aus` irgendwo auf der Zeile, auch im Kommentar |
| HTML-Element | `data-feinsatz="aus"`, samt Inhalt |
| immer frei | Code (`pre`, `code`, `kbd`, `samp`, `script`, `style`, Codeblöcke), Adressen, Pfade, Versionsnummern |
| eine Stelle | `feinsatz ausnahme text.md:12 --grund "Produktname"`: Eintrag in `nie_melden` |

## Fehlalarm melden

```sh
feinsatz ausnahme text.md:12 --grund "Produktname"   # fürs Projekt: Regel, Stelle, Grund in nie_melden
feinsatz melden text.md:12                           # für alle: vorausgefüllter Issue-Link
```

- **Mehrere Funde auf der Zeile**: Spalte dazu (`text.md:12:7`) oder `--regel AZ01`.
- **Gesendet wird nichts.** Der Link trägt Regel, Sprache, Format und Version; die Stelle nur mit `--stelle`.
- **Schon gemeldet**: `--meldung <issue-link>` vermerkt das Issue an der Ausnahme.
- **Formulare** ohne Befehl: [Fehlalarm, Fund fehlt, falscher Eingriff, Regelwunsch, Beleg](https://github.com/phtok/feinsatz/issues/new/choose); im Lexikon je Regel unter ‹Melden›.

Was aus einer Meldung wird: [RUECKMELDUNG.md](RUECKMELDUNG.md).

## Regeln

<!-- zahlen: erzeugt mit `feinsatz lexikon` -->
104 Regeln für Zeichen, Abstände und Satzbild. Zu jeder Regel siehst du, was /feinsatz prüfen kann und wo dein Urteil gefragt ist.

- Prüfung: 70 prüft der Kern im Text, 11 das Satzbild im Browser, 23 bleiben Urteil.
- Belege, je Regel nach stärkster Art: 33 gelesen, 1 aus Sekundärquelle, 13 nur zitiert, 57 ohne Beleg.
- Regeldatei 1.7.0, Stand 2026-12-22.
<!-- /zahlen -->

Die Regeln stehen in `feinsatz/regeln/regeln.json`: je ID, Ring, Sprachen (BCP 47), Beleg, Beispiele falsch/richtig, prüfbar, empfohlene Korrektur (`reparierbar`) und, wo der Prüfer heute anders handelt, was er tut (`heute`). Jedes Beispiel ist ein Test; zu jeder Regel, die der Kern prüft, stehen mindestens drei falsche und drei richtige Fassungen. Jede Regel-ID ist im Profil allein abwählbar; wo eine nur mit einer anderen geht, nennt das Lexikon sie.

- `LEXIKON.md`: alle Regeln lesbar, erzeugt mit `feinsatz lexikon`
- [fein.saetzerei.com](https://fein.saetzerei.com): dasselbe als Website, durchsuchbar nach ID, Titel, Beispiel und Zeichen (`10kg`, `U+202F`, ein eingefügtes Zeichen); `seite/`, erzeugt mit `python3 werkzeuge/seite.py` (Vorlagen `werkzeuge/seite.html` und `werkzeuge/setzerlehre.html`, gemeinsamer Stil `werkzeuge/grund.css`). Die Seite prüft sich selbst: Fliesstext und richtige Beispiele ohne Fund, jedes falsche Beispiel mit Fund; Zeilenmass, Umbruch, Rand und Durchschuss im eigenen Satzbild. Vercel liefert `seite/` aus, jeder Merge auf `main` geht live
- **Ausprobieren**: sechs Versuche im Lexikon (Leerzeichen, Striche, Anführung, Laufweite, Ligatur, magisches Viereck) und der Umbruch im Vergleich. Fassungen und Urteile kommen aus der Regeldatei und vom Kern (`werkzeuge/versuche.py`), nichts ist von Hand bewertet; ‹¶› zeigt die unsichtbaren Zeichen
- **[Setzerlehre](https://fein.saetzerei.com/setzerlehre)**: das Lernspiel. Fassung wählen, Fehler finden, selbst setzen, Zeilen umbrechen; je Fach drei Stufen, Falsches kommt nach 1, 3 und 7 Tagen wieder, am Ende der Gautschbrief als Bild. Die Aufgaben kommen aus den Beispielen der Regeldatei (`werkzeuge/lehre.py`; der Bau bricht ab, wenn der Kern eines nicht belegt), die Bewertung vom Kern und von `umbruch.js`. Vor- und Nachtest ohne Auflösung, das Ergebnis nach dem zweiten. Kein Konto; der Stand bleibt im Browser
- **Prüfen im Browser**: `seite/kern/` ist der Kern der Kommandozeile, Byte für Byte, ausgeführt mit Pyodide (`werkzeuge/pruefer.js`). Der Text bleibt im Browser; die Kopfzeilen in `seite/vercel.json` lassen Verbindungen nur zur eigenen Adresse zu. Pyodide kommt über eine Weiterleitung dieser Adresse; neue Fassung: `seite/vercel.json`, `werkzeuge/pruefer.js` und `.github/workflows/pruefen.yml`
- `feinsatz regel ST01`: eine Regel erklären
- `docs/typopo.md`: Abgleich mit [typopo](https://github.com/surfinzap/typopo)

## Wirksamkeit

`wirksamkeit/` ist das Messgerät: Eingriffe je Regel gegen eine von Hand gesetzte Fassung, Vergleich mit Typopo und SmartyPants, Differenz zwischen zwei Versionen, Satzbild mit und ohne `umbruch.js`, Auswertung der Setzerlehre. Gemessen ist noch nichts; die Prüflinge darin sind selbst gebaut und prüfen nur das Gerät. Mehr: [wirksamkeit/README.md](wirksamkeit/README.md).

## Entwickeln

```sh
python3 tests/test_regeln.py   # Regeldatei und Beispiele
python3 tests/test_check.py    # Regressionen
python3 tests/test_tor.py      # leeres Projekt, Verstoss, Korrektur, Bericht
python3 tests/test_schaden.py  # Schadensprobe: kein Eingriff erzeugt einen Fehler
python3 tests/test_hausstil.py # Hausstil: jede Kombination nach Schema, feinsatz profil
python3 tests/test_vorschau.py # Eingriffe der Vorschau: angewandt gleich fix
python3 tests/test_plugin.py   # Plugin: Manifest, Starter, Hook, init --claude
python3 tests/test_rueckmeldung.py  # melden und ausnahme, JSON, Fehlerfälle
python3 tests/test_wirksamkeit.py   # Messgerüst, Versionswechsel, Testauswertung, stand (Vergleich und Satzbild mit Node)
python3 wirksamkeit/versionswechsel.py  # letztes Tag gegen diesen Stand: Geschütztes bleibt
claude plugin validate .
feinsatz lexikon --pruefen
python3 werkzeuge/seite.py --pruefen
python3 tests/test_satzbild.py # Satzbild: Prüflinge falsch und richtig (Node, playwright-core)
node browser/satzbild.mjs seite --netz --check   # Website: Familie MA im eigenen Satzbild
node tests/test_browser.mjs     # ‹Prüfen›, ‹Hausstil›, Umbruchvergleich und Setzerlehre auf der Website (playwright-core, pyodide)
```

**Versionen:** Wer veröffentlicht, erhöht die Version in `feinsatz/__init__.py`, `.claude-plugin/plugin.json` und `browser/package.json`. Nach dem Merge und grünen Prüfungen setzt `.github/workflows/version.yml` den Tag `v<version>` und schiebt `v0` nach; `@v0` ist damit immer der neueste geprüfte Stand.

Nur Python-Standardbibliothek (ab 3.10). `feinsatz schrift` braucht `pip install 'feinsatz[schrift]'`, das Satzbild Node und `playwright-core`.

## Lizenz

Code MIT (`LICENSE`). Lexikon, also Regeltexte, Beispiele und Belege, CC BY 4.0 (`LICENSE-LEXIKON`).

fein.saetzerei.com
