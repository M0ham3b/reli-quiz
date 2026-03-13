---
id:
title:
parent:
status: backlog
priority: medium
domain: coding|knowledge|organization|mixed
task_type:
assigned_model:
assigned_agent:
branch:
files_expected: []
artifacts_expected: []
dependencies: []
created:
updated:
cost_tier: low|medium|high
verification: manual|tests|source-check|checklist|mixed
handoff_ready: false
execution_cli:
execution_model:
review_model:
review_level: L1|L2|L3
quality_score:
first_attempt:
tags: [work-item]
---

# WI-XXX: {{title}}

---

## Goal

Was soll dieses Work Item konkret erreichen? Ein Satz, praezise und ueberpruefbar.

---

## Context

- Projekt / Bereich:
- Relevante Dateien / Notizen / Systeme:
- Aktueller Stand:
- Arbeitsumgebung / Tooling / Stack:

---

## Inputs

Welche Dateien, Quellen, Interfaces oder Informationen werden als Input benoetigt?

-

---

## Constraints

Was darf das Modell NICHT tun oder veraendern? Was muss unveraendert bleiben?

-

---

## Deliverable

Was soll am Ende konkret vorhanden sein?

-

---

## Acceptance Criteria

- [ ]
- [ ]
- [ ]

---

## Suggested Model

**Empfehlung:**
**Fallback:**
**Begruendung:** *(Komplexitaet, Kontextgroesse, Quota, Risiko)*

---

## Preflight (vor handoff_ready: true)

- [ ] Ziel in einem Satz formuliert
- [ ] Akzeptanzkriterien benannt
- [ ] Abhaengigkeiten aufgeloest oder explizit notiert
- [ ] Noetiger Kontext im Work Item oder verlinkt

---

## CLI-Befehl

> Das Modell liest das Work Item direkt ueber den Pfad. Das Work Item ist die alleinige Aufgabenbeschreibung.

```bash
Lies das Work Item unter {{PROJEKT_ROOT}}/03-work-items/WI-XXX.md vollstaendig und bearbeite es. Nutze ausschliesslich das Work Item selbst als massgebliche Aufgabenbeschreibung. Halte dich strikt an Goal, Context, Inputs, Constraints, Deliverable und Acceptance Criteria. Wenn Kontext fehlt oder etwas kollidiert, stoppe und liste die Luecken statt zu raten. Gib dein Ergebnis in 4 Bloecken aus: 1. Kurzfassung 2. Artefakte/Aenderungen 3. Offene Punkte/Risiken 4. Vorschlag fuer den Run-Eintrag.
```

---

## Review Notes

*(Nach Ausfuehrung und Review ausfuellen)*

| Kriterium | Bewertung |
|-----------|-----------|
| Deliverable vorhanden | ja / nein |
| Acceptance Criteria erfuellt | ja / nein / teilweise |
| Artefakte / Inhalte geprueft | ja / nein / teilweise |
| Quellen / Belege geprueft | ja / nein / n/a |
| Unerwuenschte Nebeneffekte | ja / nein |
| Erster Versuch erfolgreich | ja / nein |
| Qualitaet (1-5) | _ |

**Entscheidung:** accepted | rejected | needs-rework
**Begruendung:**
**Review-Modell:**
**Review-Datum:**

---

## Runs

*(Dokumentation aller Ausfuehrungen -- chronologisch)*

### Run 1 -- [Datum]

- **CLI:** [claude / gemini / codex]
- **Modell:** [Modell-ID]
- **Prompt:** [Zusammenfassung oder Verweis]
- **Ergebnis:** [Kurze Beschreibung des Outputs]
- **Status:** proposed | executed | accepted | rejected | needs-rework
- **Prozessbeobachtungen:** *(optional — was lief gut/schlecht am MATS-Prozess?)*
- **Follow-up:** [Naechste Schritte]

---

## Next Step

Was passiert nach diesem Item?
