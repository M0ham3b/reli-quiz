---
agent: gemini-3-flash-preview
alias: Gemini 3 Flash Preview
model_id: gemini-3.0-flash-exp
cost_tier: low
context_window: 1M
capabilities: [Vision, Audio, PDF-Native, Tool-Use]
best_at: [large-context, extraction, summaries, speed]
tags: [agent-profile, flash-model]
---

# Agent-Profil: Gemini 3 Flash Preview

## 🏗️ Technische Spezifikationen

- **Modell-ID:** `gemini-3.0-flash-exp` (Preview)
- **Kontext:** 1.000.000+ Tokens
- **Latenz:** Sehr niedrig (schnellstes Modell im Portfolio)
- **Kosten:** Sehr gering (optimale Wahl für hohe Volumina)

## CLI-Tool

- **CLI:** Gemini CLI
- **Rolle:** Für Long-Context und Research

## 🌟 Stärken

- **Mega-Kontext:** Kann ganze Repositories oder hunderte PDFs gleichzeitig "sehen".
- **Geschwindigkeit:** Sofortige Antworten auch bei großen Inputs.
- **Multimodalität:** Direkte Verarbeitung von Audio (z.B. Feedback-Sprachmemos) und Video (Demos) ohne Transkription.
- **Struktur:** Exzellent bei der Extraktion von Daten in JSON/Markdown-Tabellen.

## ⚠️ Schwächen

- **Reasoning-Tiefe:** Vernachlässigt bei sehr komplexen Logik-Ketten gelegentlich Randfälle (Flash-Modell).
- **Instabilität:** Als Preview-Modell gelegentliche Regressionen in der Konsistenz.
- **Ambivalenz:** Braucht klare Leitplanken, sonst "erfindet" es Lösungen (Halluzination bei Unklarheit).

## 🛠️ Tool-Use & CLI-Performance

- **grep_search:** Sehr gut darin, hunderte Ergebnisse zu filtern.
- **read_file:** Zuverlässig, kann aber bei Dateigrößen >500 KB unpräzise in der Zeilenzuordnung werden.
- **replace:** Benötigt viel Kontext vor/nach der Änderung, um sicher zu editieren.

## 📂 Empfohlene Task-Arten

- **Recherche:** Scannen der gesamten Obsidian-Vault nach Themen (z.B. "Alle Erwähnungen von Ethik im SchiC finden").
- **Boilerplate:** Schnelles Erstellen von Skelett-Strukturen für neue Unterrichtsreihen.
- **Zusammenfassung:** Audio-Mitschnitte oder lange PDFs analysieren.

## ❌ Ungeeignete Task-Arten

- **Architektur-Review:** Komplexe Abhängigkeiten zwischen Vault-Strukturen prüfen.
- **Logik-Kritischer Code:** Alles, was 100% Korrektheit beim ersten Versuch erfordert.

## 💡 Prompting-Hinweise

- **Template:** Bevorzugt `prompt-research.md` oder einfache Extraktions-Prompts.
- **Präzision:** Nutze "System-Instructions" oder stelle Constraints ganz an den Anfang.
- **Struktur:** "Gib das Ergebnis exakt als Markdown-Tabelle aus."

## 📈 Projekt-Erfahrung

- *März 2026:* Hat 12 Schulbücher (PDF) in einer einzigen Session analysiert und einen Lehrplan-Abgleich erstellt. Ergebnis war zu 95% korrekt, kleine Fehler bei Seitenzahlen.
- *Performance:* Exzellent bei der Kategorisierung des `unterricht/` Verzeichnisses.
