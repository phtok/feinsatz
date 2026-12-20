# Rückmeldung

Wie aus einer Meldung eine Regel wird. Jede angenommene Meldung wird ein Beispiel in der Regeldatei; jedes Beispiel ist ein Test. Damit ist die Korrektur belegt und kommt nicht zurück.

## Melden

| Was | Wie |
|---|---|
| Fehlalarm: gemeldet, aber richtig | `feinsatz melden text.md:12` oder [Formular](https://github.com/phtok/feinsatz/issues/new?template=fehlalarm.yml) |
| Fund fehlt: Fehler übersehen | [Formular](https://github.com/phtok/feinsatz/issues/new?template=fund-fehlt.yml) |
| Falscher Eingriff: `fix` hat falsch geändert | `feinsatz melden text.md:12 --art eingriff` oder [Formular](https://github.com/phtok/feinsatz/issues/new?template=eingriff.yml) |
| Regelwunsch: Regel fehlt oder soll anders lauten | [Formular](https://github.com/phtok/feinsatz/issues/new?template=regelwunsch.yml) |
| Beleg: Quelle für oder gegen eine Regel | [Formular](https://github.com/phtok/feinsatz/issues/new?template=beleg.yml) |

Jedes Formular fragt nach Regel-ID, Sprache, ‹falsch› und ‹richtig›. Im Lexikon steht unter jeder Regel ‹Melden› mit vorausgefüllter ID.

- **Gesendet wird nichts.** `feinsatz melden` baut nur den Link; geöffnet und abgeschickt wird von Hand.
- **Der Text bleibt beim Meldenden.** Im Link stehen Regel, Sprache, Format und Version. Die Stelle selbst kommt nur mit `--stelle` dazu. Kundentexte nie einfügen: ein kurzes eigenes Beispiel zeigt dasselbe.
- **Erst ausnehmen, dann melden.** `feinsatz ausnahme text.md:12 --grund "…"` hält das eigene Projekt grün. Ist das Issue angelegt, vermerkt `--meldung <link>` es an der Ausnahme.

## Ablauf

1. **Eingang.** Das Formular setzt das Label der Art (`fehlalarm`, `fund-fehlt`, `eingriff`, `regelwunsch`, `beleg`).
2. **Einordnung.** Regel-ID prüfen und richtigstellen; Sprache und Format nachtragen. Entscheiden: trifft zu, trifft nicht zu (mit Grund schliessen), Geschmack (dann Profil statt Regel).
3. **Beispiel in der Regeldatei.** Die Meldung wird ein Beispiel in `feinsatz/regeln/regeln.json`:
   - Fehlalarm → `{"sprache": …, "richtig": …}`
   - Fund fehlt → `{"sprache": …, "falsch": …, "richtig": …}`
   - Falscher Eingriff → dazu ein Fall in `tests/test_schaden.py` mit den fünf Proben
   - Regelwunsch → neue Regel mit Beispielen, oder geänderter Wortlaut
   - Beleg → Eintrag unter `beleg` mit Art (gelesen, Sekundärquelle, zitiert)

   Jetzt ist der Test rot: Das Beispiel zeigt den Fehler.
4. **Regel oder Prüfer anpassen**, bis alle Tests grün sind (`tests/test_regeln.py`, `test_schaden.py` und die übrigen). Eine Regel wird nicht verbogen, damit ein Beispiel passt: Was nur ein Haus so will, gehört ins Profil.
5. **Version.** Regeldatei: Felder `version` und `stand`. Prüfer, wenn sich sein Verhalten ändert: `feinsatz/__init__.py`, `.claude-plugin/plugin.json`, `browser/package.json`. Danach `python3 -m feinsatz lexikon` und `python3 werkzeuge/seite.py`. Im Commit und im Issue steht die Nummer der Meldung; das Issue schliesst der Merge. Den Tag setzt der Workflow `version` nach grünen Prüfungen, `@v0` rückt nach.

## Ausnahme im Profil

```json
"nie_melden": [
  {"regel": "AZ01", "stelle": "^\"$", "umfeld": "2\" x", "grund": "Zoll in der Masstabelle",
   "meldung": "https://github.com/phtok/feinsatz/issues/…"}
]
```

- `grund` ist Pflicht: Wer die Ausnahme liest, soll sie verstehen.
- `stelle` trifft genau die Fundstelle. Ist sie kürzer als vier Zeichen, schreibt `feinsatz ausnahme` das `umfeld` dazu, damit nicht jedes `"` im Projekt frei wird.
- `meldung` zeigt, dass der Fehlalarm bei /feinsatz liegt. Eine Ausnahme ohne Meldung ist ein Fehlalarm, von dem nur das eigene Projekt weiss.
