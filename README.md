# /feinsatz

**Typografie als Code.** Mikrotypografie prüfen und reparieren: Abstände, Striche, Anführung, Abkürzungen, Zahl und Einheit. Ohne Sprachmodell, mit einsehbaren Regeln und Belegen.

Lexikon: **[fein.saetzerei.com](https://fein.saetzerei.com)**

```sh
pip install git+https://github.com/phtok/feinsatz@v0
feinsatz init          # feinsatz.json und CI-Vorlage
feinsatz check         # Tor: Exit 1 bei Fund
feinsatz fix           # sichere Korrekturen schreiben
```

```text
✗ README.md:3  AB01  Mehrteilige Abkürzung braucht Abstand zwischen den Teilen: [z.B.] 10kg → z.⸱B.
✗ README.md:3  ZE01  Zahl und Einheit „kg“ brauchen Abstand: z.B. [10kg] Mehl → 10⸱kg
```

## Drei Ringe

| Ring | Was | Befehl |
|---|---|---|
| 1 Tor | was eine Maschine ohne Geschmack entscheidet: Abstände, Striche, Anführung, Versalien | `feinsatz check`, `feinsatz fix` |
| 2 Schrift | technische Güte einer Schrift: Kerning, Kollisionen, Leerzeichenbreiten | `feinsatz schrift <datei>` |
| 3 Urteil | Schriftwahl, Komposition, Trennung im Einzelfall | Lexikon, Agentin Typografin; nie Tor |

Dazu das abwählbare **Satzbild**: die Familie MA (Zeilenmass, Umbruch, Rand, Durchschuss, Sprache), im Browser gemessen (`browser/`). Stufen wie im Kern: F und W sind Tor, H nur Bericht. Gegen Cliffhanger rechnet `browser/umbruch.js` den Flattersatz, statt kleine Wörter zu binden.

## Einrichten

**GitHub Actions**, eine Zeile im Workflow:

```yaml
- uses: phtok/feinsatz@v0
```

`feinsatz init` legt genau diesen Workflow an. Eingaben: `pfade`, `hinweise: true`, `satzbild: true`, `satzbild-ordner`.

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
| `profil` | keines: alle Regeln, Tor = sicher reparierbar (A), Hinweis = heuristisch (H) |

Sprachen: `de`, `de-CH`, `de-AT`, `en`, `en-GB`, `fr`, `fr-CH`.

- **Region unbekannt** (`de-LI`, `fr-BE`): es gilt die Hauptsprache.
- **Sprache unbekannt** (`it`): nur sprachneutrale Regeln, keine Anführungen, Striche oder Abstände nach Sprache; der Bericht nennt die Sprache.
- **Sprachwechsel**: `<span lang="fr">` im deutschen Text wird französisch gesetzt, danach gilt wieder die Sprache aussen.
- **Richtung unklar** (`Wort"Wort`, zweite Ebene, Tag direkt nach einem Wort): keine Änderung, sondern ein Hinweis mit Vorschlag, für alle geraden Anführungen dieses Absatzes.

## Profil

Ein Profil hält die Entscheide eines Hauses oder Projekts fest; es ändert keine Regel (Schema: `feinsatz/regeln/profil.schema.json`).

```json
{
  "id": "mein-haus",
  "titel": "Hausprofil",
  "regeln": "1.1.0",
  "schmal": {"zeichen": "nbsp", "grund": "Schrift ohne U+202F"},
  "aus": {"regeln": ["SZ09"], "grund": "Namen nie binden"},
  "nie_melden": [{"regel": "ZE01", "stelle": "\\d(?:px|rem)$", "grund": "CSS-Einheiten"}],
  "sprachen": {"de": {"als": "de-CH", "grund": "Guillemets nach aussen"}}
}
```

## Ausnahmen

| Wo | Wie |
|---|---|
| Zeile | Vermerk `feinsatz: aus` irgendwo auf der Zeile, auch im Kommentar |
| HTML-Element | `data-feinsatz="aus"`, samt Inhalt |
| immer frei | Code (`pre`, `code`, `kbd`, `samp`, `script`, `style`, Codeblöcke), Adressen, Pfade, Versionsnummern |

## Regeln

103 Regeln in `feinsatz/regeln/regeln.json`: je ID, Ring, Sprachen (BCP 47), Beleg, Beispiele falsch/richtig, prüfbar, reparierbar. Jedes Beispiel ist ein Test.

- `LEXIKON.md`: alle Regeln lesbar, erzeugt mit `feinsatz lexikon`
- [fein.saetzerei.com](https://fein.saetzerei.com): dasselbe als Website, je Regel mit Beispiel, Beleg und Prüfer; `seite/`, erzeugt mit `python3 werkzeuge/seite.py` (Vorlage `werkzeuge/seite.html`). Die Seite prüft sich selbst: Fliesstext und richtige Beispiele ohne Fund, jedes falsche Beispiel mit Fund; Zeilenmass, Umbruch, Rand und Durchschuss im eigenen Satzbild. Vercel liefert `seite/` aus, jeder Merge auf `main` geht live
- `feinsatz regel ST01`: eine Regel erklären
- `docs/typopo.md`: Abgleich mit [typopo](https://github.com/surfinzap/typopo)

## Entwickeln

```sh
python3 tests/test_regeln.py   # Regeldatei und Beispiele
python3 tests/test_check.py    # Regressionen
python3 tests/test_tor.py      # leeres Projekt, Verstoss, Korrektur
python3 tests/test_plugin.py   # Plugin: Manifest, Starter, Hook, init --claude
claude plugin validate .
feinsatz lexikon --pruefen
python3 werkzeuge/seite.py --pruefen
python3 tests/test_satzbild.py # Satzbild: Prüflinge falsch und richtig (Node, playwright-core)
node browser/satzbild.mjs seite --netz --check   # Website: Familie MA im eigenen Satzbild
```

Nur Python-Standardbibliothek (ab 3.10). `feinsatz schrift` braucht `pip install 'feinsatz[schrift]'`, das Satzbild Node und `playwright-core`.

## Lizenz

Code MIT (`LICENSE`). Lexikon, also Regeltexte, Beispiele und Belege, CC BY 4.0 (`LICENSE-LEXIKON`).

fein.saetzerei.com
