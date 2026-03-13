---
agent: gemini-3-1-pro
alias: Gemini 3.1 Pro
model_id: gemini-3.1-pro-001
cost_tier: medium-high
context_window: 2M
capabilities: [Vision, Audio, Video-Native, Long-Context-Reasoning, Tool-Use]
best_at: [complex-analysis, long-context-reasoning, creative-coding, multi-modal-synthesis]
tags: [agent-profile, pro-model, long-context]
---

# Agent-Profil: Gemini 3.1 Pro

## 🏗️ Technische Spezifikationen

- **Modell-ID:** `gemini-3.1-pro-001`
- **Kontext:** 2.000.000+ Tokens
- **Latenz:** Mittel
- **Kosten:** Mittel bis Hoch (Premium-Modell für große Datenmengen)

## CLI-Tool

- **CLI:** Gemini CLI
- **Rolle:** Für Long-Context und Research

## 🌟 Stärken

- **Gigantischer Kontext + Reasoning:** Kann 2 Millionen Tokens nicht nur "lesen", sondern auch über das gesamte Fenster hinweg komplexe Schlüsse ziehen.
- **Native Multimodalität:** Beste Performance bei der Kombination von Video-Input (z.B. Unterrichtsmitschnitt) und gleichzeitigem Abgleich mit Lehrplan-PDFs.
- **Creative Coding:** Stärker als Flash bei der Implementierung von komplexen UI-Komponenten oder Daten-Visualisierungen.
- **Nuanciertes Verständnis:** Versteht komplexe pädagogische und didaktische Konzepte fast auf dem Niveau von Opus.

## ⚠️ Schwächen

- **Kosten:** Deutlich teurer als die Flash-Version bei massiver Nutzung.
- **Geschwindigkeit:** Langsamer als Flash und Codex-mini, besonders bei der initialen Kontext-Verarbeitung.
- **Output-Länge:** Neigt bei sehr langen Prompts gelegentlich dazu, in der Mitte des Reasoning den Faden zu verlieren, wenn kein Zwischenschritt erzwungen wird.

## 🛠️ Tool-Use & CLI-Performance

- **grep_search:** Nutzt Suchergebnisse extrem intelligent, um globale Muster in der Vault zu erkennen.
- **read_file:** Kann auch sehr große Dateien (>1MB) am Stück fehlerfrei analysieren.
- **replace:** Zuverlässig, neigt aber dazu, bei Code-Änderungen etwas mehr "Drumherum" zu erklären.

## 📂 Empfohlene Task-Arten

- **Ganzheitliche Vault-Analyse:** "Erstelle eine Zusammenfassung aller Unterrichtsplanungen des letzten Jahres und identifiziere methodische Lücken."
- **Multimodale Vorbereitung:** Analyse von Video-Tutorials zur Erstellung von Arbeitsblättern.
- **Komplexes Refactoring:** Wenn Code über viele Dateien hinweg konsistent geändert werden muss.

## ❌ Ungeeignete Task-Arten

- **Einfache Korrekturen:** Dafür ist der Ressourcenverbrauch zu hoch.
- **Isolierte Boilerplate:** Codex-mini ist hier effizienter.

## 💡 Prompting-Hinweise

- **Template:** `prompt-research.md`, `prompt-implement.md`.
- **Reasoning-Ketten:** Profitiert massiv davon, wenn man ihm sagt: "Analysiere erst den gesamten Kontext, bevor du mit der Lösung beginnst."
- **Input:** Scheue dich nicht, ihm riesige Mengen an Referenzmaterial mitzugeben.

## 📈 Projekt-Erfahrung

- *März 2026:* Hat eine 45-minütige Video-Lehrprobe analysiert und direkt ein passendes Feedback-Dokument basierend auf dem SchiC erstellt.
- *Performance:* Das "Go-To" Modell für Aufgaben, die sowohl Tiefe als auch Breite erfordern.
