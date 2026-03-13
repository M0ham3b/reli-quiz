# System-Dokumentation: Multi-Agent Task System

Aktualisiert: 2026-03-09

---

## 1. Zweck des Systems

Das Multi-Agent Task System (MATS) ist ein Markdown-natives Steuerungssystem für die Zusammenarbeit mit mehreren LLMs. Es ist für drei gleichwertige Anwendungsfelder gedacht:

- `coding` – Feature-Arbeit, Refactoring, Debugging, Test- und Review-Arbeit
- `knowledge` – Recherche, Vergleich, Extraktion, Synthese, Pflege von Master-Notizen
- `organization` – Planung, Priorisierung, Inbox-Triage, Prozess- und Workflow-Arbeit

Der eigentliche Kern ist nicht der Code-Fokus, sondern die Trennung von:

1. Problemdefinition
2. Zerlegung in überprüfbare Einheiten
3. bewusster Modellwahl
4. Review und expliziter Entscheidung
5. sauberer Übergabe zwischen Sessions

---

## 2. Struktur

### Core (Pflicht)

```
README.md                      Kurzworkflow und Einstieg
SYSTEM-DOKU-Multi-Agent-Task-System.md
01-inbox/                      Eingang fuer Ideen und neue Vorhaben
02-planning/                   Planungsbereich fuer Vorhaben mit Work Breakdown
03-work-items/                 Delegierbare Arbeitseinheiten mit Runs und Review
templates/
  inbox-item.md                Idee / Eingang
  plan-note.md                 Planungs-Template
  work-item.md                 Schlankes Kern-Template (10 Felder)
  work-item-full.md            Erweitertes Template fuer komplexe Architektur-Tasks
```

### Optional (bei Bedarf ergaenzen)

```
00-dashboard/                  Generierte Uebersicht ueber alle Work Items
04-agents/                     Agentenprofile und Routing-Matrix
templates/prompts/             Prompt-Overrides fuer Sonderfaelle
friction-log.md                Laufende Prozessbeobachtungen zur MATS-Verbesserung
```

Runs und Review Notes leben direkt im jeweiligen Work Item, nicht in separaten Ordnern.

### Layer-Modell

- **Core**: README, SYSTEM-DOKU, 01-inbox/, 02-planning/, 03-work-items/, templates/ (Basistemplates)
- **Optionale Erweiterungen**: Dashboard, Agentenprofile, domaenenspezifische Packs
- **Lokale Anpassungen**: projektspezifische Pfade, CLIs, Sicherheitsregeln

---

## 3. Kernobjekte

### 3.1 Inbox-Item

Rohnotiz mit minimalen Metadaten. Zweck: Eingang festhalten, ohne schon sauber geplant zu sein.

Typische Felder:
- `ready`
- `processed`
- `model`
- `domain`

### 3.2 Plan-Note

Plan-Noten liegen zwischen Idee und konkreten Work Items. Sie beantworten:

- Was ist das Ziel?
- Was ist in Scope und was nicht?
- Welche Risiken und Abhängigkeiten gibt es?
- Wie wird nach Quota, Kosten und Risiko delegiert?
- Welche Work Items entstehen daraus?

### 3.3 Work Item

Das Work Item ist die operative Basiseinheit des Systems. Ein gutes Work Item ist:

- klein genug für eine klare Delegation
- groß genug, um ein sinnvolles Ergebnis zu liefern
- konkret genug, dass ein Modell nicht raten muss
- überprüfbar genug, dass Review nicht aus Bauchgefühl besteht

### 3.4 Inline Run Log

Jede Ausführung wird im Work Item selbst dokumentiert:

- welches CLI / Modell
- wann
- wofür der Prompt stand
- was zurückkam
- wie entschieden wurde

Das ist weniger elegant als ein separates Run-Journal, aber im Alltag robuster: Kontext und Run-Historie bleiben zusammen.

---

## 4. Statusmodell

Empfohlener Standardfluss:

`backlog -> ready -> in_progress -> review -> done`

Sonderfälle:

- `blocked`
- `dropped`

Ergänzende Regeln:

- `handoff_ready: true` nur dann setzen, wenn Ziel, Deliverable und Akzeptanzkriterien präzise sind.
- `review` erst setzen, wenn ein konkreter Output vorliegt.
- `done` heißt nicht nur "Modell hat geliefert", sondern "inhaltlich übernommen oder bewusst abgeschlossen".

---

## 5. Modelllogik

Die Auswahl läuft über vier Achsen:

1. `Komplexität` – Wie viel implizites Denken ist nötig?
2. `Kontextmenge` – Wie viele Dateien / Notizen / Quellen müssen gleichzeitig betrachtet werden?
3. `Risikoprofil` – Wie teuer oder gefährlich ist ein schlechter Output?
4. `Quota/Kosten` – Welches Modellbudget ist für diese Aufgabe angemessen?

Faustregeln für dieses System:

- `Claude Opus / GPT-5.4`: Planung, Synthese, Review, Gegenprüfung, schwierige Sonderfälle
- `Gemini Pro`: sehr große Kontexte, Dokumentanalyse, Long-Context-Recherche
- `Kimi K2.5`: klar definierte Umsetzung mit engem Scope
- `Codex`: Boilerplate, einfache Logik, kleine operative Teilaufgaben

Diese Logik gilt domänenübergreifend. Ein sauber formuliertes Wissens- oder Organisations-Item profitiert von denselben Delegationsprinzipien wie ein Coding-Task.

---

## 6. Prompting-Prinzip

Standardfall: Das Work Item selbst ist die komplette Aufgabenbeschreibung. Delegiert wird ueber einen kurzen pfadbasierten CLI-Prompt, der das Modell anweist, das Work Item vollstaendig zu lesen und strikt danach zu arbeiten.

Der operative Vorteil:

- keine Doppelpflege zwischen Work Item und Prompt
- weniger Drift
- kuerzere Notes
- bessere Portabilitaet in andere Projekte

Pflichtbestandteile liegen deshalb im Work Item, nicht in einem separaten Prompt:

1. Ziel in einem Satz
2. relevanter Kontext
3. harte Constraints
4. klares Deliverable
5. Acceptance Criteria
6. Stopp-Faehigkeit bei fehlendem Kontext

`templates/prompts/prompt-delegation.md` bleibt nur fuer Sonderfaelle erhalten:

- ungewoehnlich riskante Aufgaben
- modelldisziplinierende Override-Prompts
- externe Chat-Oberflaechen ohne guten Datei-/Pfad-Kontext

---

## 7. Review-Modell

Das Review ist absichtlich streng und domänenoffen formuliert. Geprüft wird nicht nur "funktioniert es?", sondern:

- ist das Deliverable vollständig?
- wurden die Constraints eingehalten?
- sind Nebenwirkungen sichtbar?
- ist der Output anschlussfähig für die nächste Session?
- braucht es ein Gegenreview durch ein stärkeres Modell?

Für Coding können Tests, Lint und Typecheck ergänzen. Für Wissens- und Orga-Arbeit sind Quellennähe, Entscheidungslogik und Konsistenz wichtiger.

---

## 8. Portabilität in andere Projekte

Das System ist als Methode portabel, aber nicht 1:1 als Rohkopie. Portabel ist:

- die Ordnerlogik
- das Statusmodell
- die Trennung von Plan und Work Item
- die Modellwahl nach Risiko, Kosten und Kontext
- die Inline-Dokumentation von Runs und Entscheidungen

Projektabhaengig bleiben:

- CLI-Befehle und Modellwahl
- Agentenprofile
- domaenenspezifische Deliverables
- Sicherheits- und Integrationsregeln

Für echte Wiederverwendung braucht das System deshalb einen kleinen projektagnostischen Kern plus domänenspezifische Packs.

### 8.1 Minimalstruktur des portablen Cores

Der portable Core bleibt absichtlich klein:

```text
README.md
SYSTEM-DOKU-Multi-Agent-Task-System.md
01-inbox/
02-planning/
03-work-items/
templates/
  inbox-item.md
  plan-note.md
  work-item.md
  work-item-full.md
```

Alles ausserhalb dieser Struktur ist optional oder lokal.

### 8.2 Welche Dateien zwingend zum Core gehoeren

Pflichtbestandteile des Cores:

- `README.md` als Kurzworkflow fuer den Einstieg
- `SYSTEM-DOKU-Multi-Agent-Task-System.md` als einzige Referenz fuer Regeln und Begriffe
- `templates/inbox-item.md` fuer den Eingang
- `templates/plan-note.md` fuer die Zerlegung
- `templates/work-item.md` fuer delegierbare Einheiten

Die zugehoerigen Ordner `01-inbox/`, `02-planning/` und `03-work-items/` gehoeren dazu, weil ohne sie der Kern nicht operabel ist.

### 8.3 Welche Teile als optionale Packs laufen sollen

#### `coding`

Optional fuer Projekte mit Code- oder CLI-Eingriffen:

- Sicherheitsbaseline aus Abschnitt 10
- agenten- und toolingnahe Konventionen aus `04-agents/`
- optionale Hilfstemplates wie `templates/review-note.md` oder `templates/agent-run.md`, wenn ein Projekt zusaetzliche Review- oder Laufdokumente will

#### `knowledge`

Optional fuer Recherche-, Synthese- und Notizprojekte:

- Quellen- und Evidenzregeln als lokale Erweiterung der Review-Strategie
- Master-Note- oder Syntheseformate, falls ein Projekt sie zusaetzlich braucht
- keine Pflichtdateien im Core; bewusst nur bei echtem Bedarf aktivieren

#### `organization`

Optional fuer Planungs- und Steuerungsprojekte:

- `00-dashboard/` als generierte Uebersicht (Skript oder manuell, kein Dataview)
- `06-decisions/` fuer groessere Entscheidungen
- `07-archives/` fuer Archiv- oder Ablagekonventionen

### 8.4 Welche lokalen Anpassungen je Projekt noetig sind

Pro Projekt muessen nur die projektabhaengigen Stellen angepasst werden:

- Name des Projekts und relevante Pfade
- konkrete CLI-Befehle pro Modell oder Agent
- Sicherheits- und Integrationsregeln
- domaenenspezifische Deliverables und Review-Nachweise
- optionale Agentenprofile, wenn mehrere Modelle systematisch genutzt werden

Diese Anpassungen sollen markiert, aber nicht in den Core eingemischt werden.

### 8.5 Starter-Kit in wenigen Schritten

Ein neues Projekt startet mit wenig Setup:

1. Die Core-Dateien und Core-Ordner kopieren.
2. Die drei Basistemplates unveraendert uebernehmen.
3. In `README.md` und der System-Doku nur die lokalen Stellen anpassen.
4. Erst danach optional `coding`, `knowledge` oder `organization` als Pack ergaenzen.

Damit bleibt der Kern copy-friendly und gleichzeitig klein genug fuer andere Projekte.

---

## 9. Offene Ausbaurichtungen

Die aktuell naheliegenden Entwicklungslinien sind:

- Portabler Core statt Obsidian-spezifischer Rohkopie
- Quota- und Routing-Strategie je Domäne und Modell
- Automatisierung mit manuellem Gate statt verdeckter Vollautonomie
- Session-Handover und Preflight-Checks für langfristige Arbeit

---

## 10. Sicherheitsbaseline für Agenten-Eingriffe

Diese Baseline schützt den lokalen Workspace vor unvorhersehbaren oder fehlerhaften Modifikationen durch KI-Agenten. Der Kernansatz ist: **Sicherheit durch schnelle Reversibilität (Git-Snapshots)** anstelle von Vorab-Restriktionen, kombiniert mit klaren Leitplanken für riskante CLI-Konfigurationen.

### 10.1 Risikostufen für Agentenläufe

*   **Stufe 1: Niedrig (Lese- & Analyse-Modus)**
    *   *Szenario:* Wissensrecherche, Zusammenfassungen, Lesen von Notizen ohne Dateiveränderung.
    *   *Tooling-Rechte:* Nur Leserechte (`read_file`, `grep_search`). Keine Kommandozeilen-Ausführung.
    *   *Sicherheitsmaßnahme:* Keine Vorab-Maßnahmen nötig.
*   **Stufe 2: Mittel (Begrenzte Schreiboperationen)**
    *   *Szenario:* Erstellen neuer Notizen, gezieltes Editieren einzelner Dateien, Übersetzungsaufgaben.
    *   *Tooling-Rechte:* Lese- und Schreibrechte (`write_file`, `replace`).
    *   *Sicherheitsmaßnahme:* Regelmäßige, asynchrone Backups des Vaults (z.B. Obsidian Sync oder tägliche Git-Commits) reichen in der Regel aus.
*   **Stufe 3: Hoch (Batch-Operationen, Refactoring & Execute)**
    *   *Szenario:* Dateiübergreifende Änderungen (z.B. Umbenennung von Tags, Projekt-Refactoring), Ausführung von Shell-Skripten, Installation von Abhängigkeiten.
    *   *Tooling-Rechte:* Voller Zugriff inkl. Shell-Ausführung (`run_shell_command`).
    *   *Sicherheitsmaßnahme:* **Zwingender manueller Git-Snapshot vor Agenten-Start.**

### 10.2 Backup- / Rollback-Regeln

*   **Wann ein Snapshot Pflicht ist:**
    *   Vor jedem Task der Risikostufe 3.
    *   Vor Agenten-Tasks, die potenziell mehr als 3 Dateien verändern.
    *   Wenn unsicher ist, wie der Agent ein "vages" Ziel interpretiert.
*   **Der Snapshot-Prozess (Pragmatisch):**
    *   Ein simpler Git-Commit reicht aus: `git add . && git commit -m "pre-agent-run: [Kurzbeschreibung]"`
    *   Alternativ bei reinen Dateiordnern ohne Git: Duplizieren des Projektordners (`cp -r projekt projekt_backup_timestamp`).
*   **Der Rollback-Prozess:**
    *   Bei offensichtlichem Fehleraufbau durch den Agenten: Agentenlauf sofort abbrechen (Strg+C).
    *   Zustand wiederherstellen: `git reset --hard HEAD` (Achtung: verwirft *alle* ungespeicherten Änderungen seit dem Snapshot).
    *   Säubern von neu angelegten Dateien: `git clean -fd`.

### 10.3 Regeln für sensible CLI-Einstellungen

*   **`skipDangerousModePermissionPrompt` (oder ähnliche Auto-Approve-Flags):**
    *   *Regel:* Darf **niemals global** aktiviert werden.
    *   *Ausnahme:* Darf nur projekt- oder laufspezifisch aktiviert werden, wenn im exakt gleichen Workflow zuvor automatisiert ein Git-Snapshot erstellt wurde.
*   **Shell-Kommando-Freigaben:**
    *   Interaktive Bestätigungs-Prompts für `run_shell_command` müssen standardmäßig aktiviert bleiben. Der Agent darf keine unbestätigten Systembefehle absetzen, die über den Projektordner hinausgehen (z.B. Löschen von Systemdateien).
*   **Geheimnisse & Credentials:**
    *   `.env`-Dateien und API-Keys sind strikt über `.gitignore` (oder `.geminiignore` / `.claudeignore`) vom Kontext des Agenten auszuschließen.
    *   Keine Zugangsdaten in Prompts oder Workspace-Templates (`agent-run.md`) hartcodieren.
