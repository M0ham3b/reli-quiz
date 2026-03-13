# Agenten-Verzeichnis (04-agents)

Diese Sektion verwaltet die Profile und Spezifikationen der KI-Modelle im Multi-Agent-Task-System (MATS). Stand: März 2026.

## Entscheidungsmatrix (CLI-Tools)

| CLI-Tool        | Modelle / Zugänglich                   | Aufgabentypen & Fokus                                                                                            |
| --------------- | -------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| **Claude Code** | Claude Opus 4.6, Claude Sonnet 4.6     | Haupttool für Planung, Gegenreview, komplexe Synthese, heikle Entscheidungen und zusammenhängende Workflows. |
| **Kimi Code**   | Kimi K2.5                              | Günstige Ausführung klar definierter Tasks mit engem Scope. |
| **Gemini CLI**  | Gemini 3.1 Pro, Gemini 3 Flash         | Long-Context, Recherche, große Dokumentmengen, vergleichende Analyse. |
| **Codex CLI**   | GPT-5.1 codex-mini, GPT-o3, div. GPT-5 | Kleine Implementierungen, Boilerplate, operative Teilaufgaben, Logik-Checks. |

---

## Routing-Matrix

Kurzregel: nicht das stärkste Modell als Default nutzen, sondern nach Risiko, Kontextmenge, Scope und Quota routen.

| Domäne | Aufgabentyp | Primärmodell | Fallback | Review-Pflicht | Begründung |
| --- | --- | --- | --- | --- | --- |
| `coding` | Kleine, klar spezifizierte Implementierung, Boilerplate, einfache Tests | GPT-5.x Codex | Kimi K2.5 | nein; `Claude Sonnet 4.6` bei Build-, FS- oder CI-Eingriffen | Schnell, günstig, enger Scope |
| `coding` | Refactor, Debugging, Mehrdatei-Änderung mit mittlerer Unsicherheit | Claude Sonnet 4.6 | GPT-5.x Codex | `Claude Opus 4.6` bei Regressionrisiko | Gute Balance aus Codequalität und Kosten |
| `coding` | Sicherheitskritische Änderung, Auth, Persistenz, Migration, heikler Bug | Claude Opus 4.6 | Claude Sonnet 4.6 | Pflicht; bei Opus als Primär mindestens manueller Review | Risiko ist höher als reine Implementierungsgeschwindigkeit |
| `knowledge` | Long-Context-Sichtung, Quellenvergleich, große Dokumentmengen | Gemini 3.1 Pro | Claude Opus 4.6 | `Claude Sonnet 4.6` oder `Claude Opus 4.6`, wenn Ergebnis kanonische Doku wird | Kontextmenge ist hier der Haupttreiber |
| `knowledge` | Extraktion, Klassifikation, Reformatting, kurze Zusammenfassungen | Gemini 3 Flash | Claude Sonnet 4.6 | nein; Sonnet bei publish-fähigem Output | Routinearbeit mit niedrigem Risiko |
| `knowledge` | Synthese, Entscheidungsvorlage, Policy-, Prompt- oder Architekturtext | Claude Opus 4.6 | Gemini 3.1 Pro | Pflicht, falls Opus nicht Primär ist | Ambiguität und Urteil sind wichtiger als reine Länge |
| `organization` | Inbox-Triage, Frontmatter, Rename/Move nach festen Regeln | GPT-5.x Codex | Kimi K2.5 | `Claude Sonnet 4.6` bei Batch-Moves, Deletes oder Regeln mit Nebenwirkungen | Deterministische Umbauten brauchen kein Schwergewicht |
| `organization` | Priorisierung, Workflow-Design, SOPs, Routing-Regeln | Claude Opus 4.6 | Claude Sonnet 4.6 | Pflicht, falls Sonnet Primär ist | Prozessfehler wirken systemweit |
| `organization` | Statusbericht, Wochenreview, Zusammenfassung aus vielen Notizen | Gemini 3 Flash | Gemini 3.1 Pro | nein; Pro oder Sonnet bei externer oder dauerhafter Doku | Viel Lesen, wenig Streitwert |
| `mixed` | Work Item, Plan, Systemdoku mit Code-, Wissens- und Orga-Anteil | Claude Sonnet 4.6 | Gemini 3.1 Pro | `Claude Opus 4.6`, wenn der Text normsetzend wird | Allround-Fall mit mittlerem Risiko |
| `mixed` | Vault-weite Analyse oder Cross-Domain-Synthese mit sehr viel Kontext | Gemini 3.1 Pro | Claude Opus 4.6 | Opus Pflicht für den Entscheidungsteil | Erst Breite erfassen, dann urteilen |
| `mixed` | Neue Automation, Governance oder Regeln mit Wirkung auf mehrere Bereiche | Claude Opus 4.6 | Gemini 3.1 Pro | Pflicht; zweites Modell oder manueller Review | Systemischer Impact, schlechte Fehlerkosten |

---

## Quota-Regeln

1. Erst Task kleiner schneiden, dann Modell downgraden.
2. `Claude Opus 4.6` für hohe Unklarheit, hohes Risiko und finale Entscheidungen reservieren.
3. Bei Quota-Druck Vorarbeit an günstige Modelle geben: `Gemini 3 Flash` für Sichtung, `GPT-5.x Codex` oder `Kimi K2.5` für enge Umsetzungen.
4. `Gemini 3 Flash` nicht als Endmodell für kanonische Doku, Policies oder riskante Entscheidungen nutzen.
5. Wenn ein schwächeres Fallback wegen Quota genutzt wird, Review-Stufe um eine Stufe anheben.
6. Bei Anbieter-Quota zuerst cross-vendor wechseln, nicht blind innerhalb desselben Providers bleiben.
7. Bei großem Kontext und knappem Budget erst vorsortieren, dann nur den reduzierten Kern an `Gemini 3.1 Pro` oder `Claude Opus 4.6` geben.

---

## Review- und Eskalationsregeln

1. Pflichtreview durch `Claude Opus 4.6`, wenn der Erstlauf von `GPT-5.x Codex`, `Kimi K2.5` oder `Gemini 3 Flash` stammt und das Ergebnis produktiv, dauerhaft oder schwer rückrollbar ist.
2. Pflichtreview durch ein stärkeres Modell bei Auth, Security, Persistenz, Migrationen, Batch-Dateioperationen, Routing-Regeln, Templates und systemweiter Automation.
3. Bei `Claude Sonnet 4.6` als Primärmodell ist `Claude Opus 4.6` das Standard-Review für riskante oder normsetzende Outputs.
4. Wenn `Claude Opus 4.6` bereits Primärmodell ist, ist mindestens manueller Review Pflicht; optional `Gemini 3.1 Pro` als Gegencheck.
5. Mixed-Tasks mit dauerhaftem Einfluss auf Doku oder Prozess gehen nie ohne zweiten Blick auf `done`.

---

## Workflow zur Agenten-Erweiterung
1. Neues Modell identifizieren (z.B. GPT-6, Claude 5).
2. Neue `.md` Datei im Ordner erstellen.
3. In dieser Datei den Abschnitt `## CLI-Tool` ergänzen.
4. Bei Bedarf diese Matrix aktualisieren, falls ein neues CLI-Tool hinzukommt.
