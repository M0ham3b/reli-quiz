---
agent: claude-sonnet-4-6
alias: Sonnet 4.6
model_id: claude-3-5-sonnet-20241022
cost_tier: medium
context_window: 200k
capabilities: [Vision, Tool-Use, Artifacts]
best_at: [coding, refactoring, debug, balance]
tags: [agent-profile, coding-pro]
---

# Agent-Profil: Claude Sonnet 4.6

## 🏗️ Technische Spezifikationen

- **Modell-ID:** `claude-3-5-sonnet-20241022`
- **Kontext:** 200.000 Tokens
- **Latenz:** Mittel (sehr responsiv für die Qualität)
- **Kosten:** Mittel (Bestes Preis-Leistungs-Verhältnis)

## CLI-Tool

- **CLI:** Claude Code
- **Rolle:** Haupttool

## 🌟 Stärken

- **Coding-Power:** Exzellent bei komplexen Multi-File-Aufgaben.
- **Reasoning:** Versteht Nuancen und implizite Anforderungen sehr gut.
- **Struktur:** Liefert sauberen, idiomatischen Code und folgt Architektur-Vorgaben.
- **Fehlertoleranz:** Gutes Selbst-Debugging bei Fehlermeldungen.

## ⚠️ Schwächen

- **Kontext-Vergessen:** Bei extrem langen Sessions (>150k Token) können weit zurückliegende Details verloren gehen.
- **Kosten:** Zu teuer für triviale Aufgaben (dafür Kimi/Mini nutzen).

## 🛠️ Tool-Use & CLI-Performance

- **grep_search:** Sehr effizient in der Nutzung der Ergebnisse.
- **read_file / write_file:** Fehlerfreie Handhabung.
- **replace:** Beste Performance im Test – findet exakte Stellen auch in großen Dateien.

## 📂 Empfohlene Task-Arten

- **Implementierung:** Neue Features mit mehreren Abhängigkeiten.
- **Refactoring:** Umstrukturierung von Logik bei gleichbleibendem Verhalten.
- **Test-Suiten:** Schreiben von Integrationstests für komplexe Abläufe.

## ❌ Ungeeignete Task-Arten

- **Reine Dokumentation:** GPT-mini ist hier effizienter.
- **Extremes Reasoning:** Bei hochabstrakten Architektur-Entscheidungen Opus vorziehen.

## 💡 Prompting-Hinweise

- **Template:** `prompt-implement.md`, `prompt-refactor.md`.
- **Kontext:** Profitiert von klaren Definitionen der Projektstruktur.
- **Anweisung:** "Think step-by-step" ist hier oft gar nicht nötig, da er es nativ tut.

## 📈 Projekt-Erfahrung

- *März 2026:* Hat das gesamte JWT-Auth System in WI-001 fehlerfrei implementiert.
- *Performance:* Standard-Modell für 80% der Entwicklungsarbeit in dieser Vault.
