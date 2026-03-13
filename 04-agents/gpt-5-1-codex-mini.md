---
agent: gpt-5-1-codex-mini
alias: GPT-5.1 Codex-mini
model_id: gpt-5.1-codex-mini-2026-02
cost_tier: low
context_window: 128k
capabilities: [Tool-Use, Fast-Coding, Byte-Optimization]
best_at: [boilerplate, quick-fixes, formatting, unit-tests]
tags: [agent-profile, micro-coding]
---

# Agent-Profil: GPT-5.1 Codex-mini

## 🏗️ Technische Spezifikationen

- **Modell-ID:** `gpt-5.1-codex-mini-2026-02`
- **Kontext:** 128.000 Tokens
- **Latenz:** Extrem niedrig
- **Kosten:** Gering (Codex-optimiert für hohe Effizienz)

## CLI-Tool

- **CLI:** Codex CLI
- **Rolle:** Für Boilerplate und Logik-Checks

## 🌟 Stärken

- **Codex-Kern:** Speziell auf Code-Syntax und Logik-Patterns trainiert (trotz "mini" Größe).
- **Geschwindigkeit:** Blitzschnelle Generierung von Boilerplate und Standard-Funktionen.
- **Präzision bei Kleinteilen:** Exzellent darin, kleine, isolierte Logikfehler zu finden.
- **Tool-Use:** Hohe Zuverlässigkeit bei der Verwendung von Shell-Tools und Datei-Edits.

## ⚠️ Schwächen

- **Architektur-Blindheit:** Sieht oft nur die Datei, an der es arbeitet; übersieht globale Auswirkungen.
- **Komplexe Business-Logik:** Bei mehrstufigen abstrakten Anforderungen GPT-5.4 bevorzugen.
- **Verbose:** Neigt weniger zu langen Erklärungen, kann aber bei Fehlern zu einsilbig sein.

## 🛠️ Tool-Use & CLI-Performance

- **read_file / write_file:** Sehr stabil.
- **replace:** Überdurchschnittlich präzise für ein Modell dieser Preisklasse.
- **grep_search:** Filtert technische Begriffe sehr effizient.

## 📂 Empfohlene Task-Arten

- **Coding-Boilerplate:** Schnelle Erstellung von Klassen-Skeletten, Typen oder DTOs.
- **Unit-Tests:** Generierung von Test-Szenarien für isolierte Funktionen.
- **Refactoring (Lokal):** Umbenennungen, Code-Stil-Anpassungen (Linter-Fixes).

## ❌ Ungeeignete Task-Arten

- **System-Design:** Alles, was ein Verständnis des gesamten Vault-Graphen erfordert.
- **Multi-File Debugging:** Wenn die Fehlerursache durch mehrere Layer wandert.

## 💡 Prompting-Hinweise

- **Template:** `prompt-implement.md` (für kleine Tasks), `prompt-tests.md`.
- **Anweisung:** "Nutze idiomatische Best Practices" funktioniert gut.
- **Scope:** Beschränke den Prompt auf eine klare, technisch definierte Aufgabe.

## 📈 Projekt-Erfahrung

- *März 2026:* Hat alle Linter-Fehler in der API-Client-Refactor-Phase in einem einzigen Durchlauf behoben.
- *Performance:* Überraschend stark bei Shell-Skripten und CLI-Automatisierung.
