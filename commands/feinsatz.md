---
description: Mikrotypografie prüfen, reparieren oder erklären (Abstände, Striche, Anführung, Abkürzungen, Zahl und Einheit)
argument-hint: "[prüfen|reparieren|erklären|einrichten] [pfad … | Regel-ID | Text]"
allowed-tools: Bash(feinsatz:*), Bash(python3 *feinsatz*), Bash(git status:*), Bash(git diff:*), Read, Grep, Glob
---

# /feinsatz

Auftrag: `$ARGUMENTS`

Du arbeitest mit dem Prüfer **feinsatz** (Ring 1: was eine Maschine ohne
Geschmack entscheidet). Er kommt mit diesem Plugin und braucht nur Python ab
3.10, keine Installation. Rufe ihn so auf:

```sh
feinsatz <befehl> …
```

Exit 1 bei `check` heisst „Funde im Tor“, kein Fehler des Werkzeugs: nicht
mit `||` auf einen zweiten Aufruf verketten. Nur wenn `command -v feinsatz`
nichts findet, nimm `python3 "${CLAUDE_PLUGIN_ROOT}/bin/feinsatz" <befehl> …`.
Steht dort kein Pfad, such den Starter mit
`ls ~/.claude/plugins/cache/*/feinsatz/*/bin/feinsatz` und nimm den neuesten.

## Was der Auftrag meint

Lies das erste Wort von `$ARGUMENTS`:

| Wort | Tun |
|---|---|
| leer, `prüfen`, `check`, ein Pfad | **Prüfen** |
| `reparieren`, `fix` | **Reparieren** |
| `erklären`, `regel`, eine Regel-ID wie `AB01`, ein Stück Text | **Erklären** |
| `einrichten`, `init` | **Einrichten** |
| `melden`, `fehlalarm`, `ausnahme` | **Fehlalarm** |

Alles nach dem ersten Wort sind Pfade, IDs oder Text. Ohne Pfad gilt das
ganze Projekt nach `feinsatz.json`; gibt es keine, gelten Markdown und HTML
im Repo (ohne `.gitignore`, `node_modules`, `dist`, `build`, `vendor`).

### Prüfen

1. `feinsatz check --hinweise [pfade]` ausführen. Exit 1 heisst: Funde im Tor.
2. Bericht, knapp: Zahl der Funde im Tor und der Hinweise, dann die Funde je
   Datei, gruppiert nach Regel (ID, Bedeutung in einem Halbsatz, Zahl,
   zwei, drei Stellen als Beispiel). Nicht jede Zeile einzeln, wenn es viele sind.
3. Hinweise (`·`) sind heuristisch: Lies bei wenigen die Stelle im Kontext
   und sag, ob der Hinweis zutrifft. Bei vielen: die Regeln nennen, nicht jede Stelle.
4. Ende: „Reparieren: `/feinsatz reparieren`“ und was das ändern würde
   (nur Funde im Tor; Hinweise nie blind).
5. Ändere beim Prüfen **keine Datei**.

### Reparieren

1. Stand sichern: `git status --short` zeigen. Liegen dort fremde,
   ungesicherte Änderungen in den Zieldateien, kurz darauf hinweisen und fortfahren.
2. `feinsatz fix [pfade]` schreibt die sicheren Korrekturen (Stufe A) in die Dateien.
3. `feinsatz check --hinweise [pfade]` danach: Tor muss grün sein.
   Bleibt etwas rot, die Stelle lesen und sagen, warum (oft Zeichen, die
   nur der Mensch entscheidet).
4. Hinweise: je Stelle im Kontext entscheiden und einen Vorschlag
   machen. Von Hand ändern (Edit) nur, was eindeutig ist und der Auftrag
   ausdrücklich verlangt (`reparieren alles`); sonst als Liste vorlegen.
5. Bericht: Dateien und Zahl der Korrekturen, `git diff --stat`, offene Hinweise.

### Erklären

- Regel-ID (`AB01`, `st01`): `feinsatz regel <ID>`, dann in eigenen Worten:
  was, warum, welches Zeichen (Unicode, HTML, LaTeX), Beleg.
- Ein Stück Text: in eine Datei im Arbeitsordner des Systems schreiben
  (nicht ins Repo) und mit `feinsatz check --hinweise --format txt <datei>`
  prüfen, oder per stdin: `printf '%s' "<text>" | feinsatz check --hinweise -`.
  Die Funde einzeln erklären und die richtige Fassung zeigen
  (`printf '%s' "<text>" | feinsatz fix -`). Für Sprache `--sprache de-CH` usw.
- Ohne Argument nach dem Wort: die drei Ringe und die Befehle in fünf Zeilen.
- Alle Regeln: `LEXIKON.md` im Plugin; den Skill **mikrotypografie** laden,
  wenn die Frage über eine Regel hinausgeht (Schrift, Satz, CSS, InDesign, LaTeX).

### Einrichten

1. `feinsatz init` legt `feinsatz.json` und den GitHub-Workflow an
   (`--ci keine` ohne Workflow, `--sprache de-CH` usw.). Frag nach der
   Sprache, wenn sie aus dem Repo nicht hervorgeht (`<html lang>`, README).
2. `feinsatz init --claude` trägt das Plugin zusätzlich in
   `.claude/settings.json` ein; wer das Repo öffnet, bekommt es angeboten.
3. Hat das Haus eigene Entscheide (Anführung, Uhrzeit, was rot ist):
   `feinsatz profil --fragen --sprache <Sprache>` zeigt acht Fragen mit
   Satzproben. Nur fragen, was offen ist, dann `feinsatz profil --titel <Name>
   --antwort frage=wahl` (`--antwort` je Frage); das Profil trägt sich in `feinsatz.json` ein.
4. Danach einmal **Prüfen**. Mit `feinsatz.json` repariert der Hook des
   Plugins jede Datei, die Claude schreibt, still nach Ring 1.

### Fehlalarm

Ein Fund trifft nicht zu: Die Stelle ist richtig, die Regel greift zu weit.

1. Fund bestimmen: `feinsatz melden <datei>:<zeile>` zeigt ihn; stehen
   mehrere auf der Zeile, mit `:<spalte>` oder `--regel <ID>` wählen.
2. Fürs Projekt: `feinsatz ausnahme <datei>:<zeile> --grund "…"` schreibt
   einen Eintrag in `nie_melden` (Regel, Stelle, Grund). Nach dem Grund
   fragen, wenn er nicht im Auftrag steht.
3. Für alle: den Link aus `feinsatz melden` zeigen. Er sendet nichts; die
   Stelle kommt nur mit `--stelle` hinein, und nur, wenn der Nutzer das will
   (Kundentexte). Steht das Issue, kann `--meldung <link>` es an der
   Ausnahme vermerken.

## Grenzen

- Ring 1 ist Tor, Ring 2 (Schrift: `feinsatz schrift <datei>`, braucht
  `pip install fonttools uharfbuzz`) und Ring 3 (Urteil: Schriftwahl,
  Komposition) nie. Für Ring 3 die Agentin **typografin** rufen, für eine
  gründliche Durchsicht samt Hinweisen den **korrektor**.
- Code, Adressen, Pfade, Versionsnummern sind frei. Ausnahmen setzt man mit
  `feinsatz: aus` auf der Zeile oder `data-feinsatz="aus"` im HTML.
- Antworte in der Sprache des Auftrags; Deutsch, wenn er leer ist.
