---
agent: kimi-k2-5
alias: Kimi K2.5
model_id: moonshot-v2.5-k2
cost_tier: low
context_window: 128k
capabilities: [Tool-Use, Fast-Coding]
best_at: [precise-implementation, boilerplate, small-fixes]
tags: [agent-profile, efficiency]
---

# Agent-Profil: Kimi K2.5

## 🏗️ Technische Spezifikationen

- **Modell-ID:** `moonshot-v2.5-k2`
- **Kontext:** 128.000 Tokens
- **Latenz:** Niedrig (schnell)
- **Kosten:** Sehr gering (optimales Preis-Leistungs-Verhältnis für Coding)

## CLI-Tool

- **CLI:** Kimi Code
- **Rolle:** Für klar spezifizierte Tasks

## 🌟 Stärken

- **Präzision:** Folgt extrem genau den Anweisungen in Prompts.
- **Boilerplate:** Generiert schnell und effizient Standard-Code-Strukturen.
- **Isolation:** Sehr gut bei Aufgaben, die in einer einzigen Datei stattfinden.
- **Tool-Use:** Hat eine hohe Erfolgsquote bei der Verwendung von CLI-Tools.

## ⚠️ Schwächen

- **Reasoning-Breite:** Kann den Fokus verlieren, wenn die Aufgabe zu viele globale Abhängigkeiten hat.
- **Ambivalenz:** Braucht sehr klare Specs, sonst "halluziniert" es sich eine Lösung zusammen.
- **Kontext-Handling:** Weniger stabil bei sehr langen Kontexten im Vergleich zu Sonnet/GPT-5.

## 🛠️ Tool-Use & CLI-Performance

- **read_file / write_file:** Sehr schnell und präzise.
- **replace:** Funktioniert am besten mit sehr kleinen Diff-Blöcken.
- **grep_search:** Findet Ergebnisse, braucht aber Hilfe beim Filtern.

## 📂 Empfohlene Task-Arten

- **Implementierung:** Klar beschriebene Features in 1-2 Dateien.
- **Refactoring:** Lokale Code-Säuberung oder Umbenennungen.
- **Bugfixes:** Behebung von bekannten Fehlern mit klarer Ursache.

## ❌ Ungeeignete Task-Arten

- **Architektur:** Strategische Entscheidungen über das gesamte System.
- **Komplexes Debugging:** Wenn die Fehlerursache noch völlig unklar ist.

## 💡 Prompting-Hinweise

- **Template:** `prompt-implement.md`, `prompt-refactor.md`.
- **Constraint:** Nutze Checklisten am Ende des Prompts.
- **Klarheit:** Dateinamen und Pfade explizit nennen.

## 📈 Projekt-Erfahrung

- *März 2026:* Hat 15 Unit-Tests für den API-Client in Rekordzeit geschrieben.
- *Performance:* Der "Arbeitsgaul" für tägliche, klar definierte Coding-Tasks.
