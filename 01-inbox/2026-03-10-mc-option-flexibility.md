---
ready: false
processed: false
model: claude-opus-4-6
domain: mixed
created: 2026-03-10
projekt: /Users/lukas/Developer/Quiz
deadline:
tags: [inbox, schema, quiz, multiple-choice]
---

# Idee: Multiple-Choice-Optionen sind zu starr auf 4 festgelegt

## Was soll erreicht werden?

- Problem sichtbar machen: `SPEC-001` fixiert Multiple-Choice aktuell auf genau 4 Antwortoptionen.
- Pruefen, ob der Kontrakt stattdessen eine konfigurierbare oder mindestens flexiblere Anzahl von Optionen erlauben sollte.
- Falls ja, Quellformat, SQLite-Schema, Admin-Generierung, API und Frontend so anpassen, dass diese Erweiterung konsistent bleibt.

## Betroffenes Projekt / Repository

/Users/lukas/Developer/Quiz

## Domäne

mixed

## Constraints / Randbedingungen

- Kein Runtime-LLM einfuehren.
- Keine stillen Abweichungen von `SPEC-001`; Aenderungen muessen als explizite Kontraktentscheidung erfolgen.
- Die Review- und Bewertungslogik fuer Multiple Choice muss trotz Flexibilisierung eindeutig bleiben.
