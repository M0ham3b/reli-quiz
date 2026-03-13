---
title:
plan_id: PLAN-001
initiative:
domain: coding|knowledge|organization|mixed
status: draft|active|done|abandoned
planning_model:
review_owner:
created:
updated:
tags: [plan]
related_inbox:
depends_on: []
produces:
---

# Plan: {{title}}

> Dieses Dokument wird mit einem starken Modell erarbeitet.
> Ziel: ein Vorhaben so weit zu schärfen, dass delegierbare Work Items mit sauberem Review daraus entstehen.

---

## Objective

Was genau soll erreicht werden?

- Ziel in 1–2 präzisen Sätzen:
- Warum ist das Vorhaben relevant:
- Woran erkennt man, dass das Ergebnis fachlich brauchbar ist:

---

## Desired Outcome

Welche konkreten Ergebnisse soll dieser Plan hervorbringen?

Beispiele:
- neue oder überarbeitete Dateien
- definierte Work Items
- Entscheidungsgrundlagen
- strukturierte Notizen / Synthesen
- validierbare Regeln / Spezifikationen
- Prozess- oder Routing-Entscheidungen

---

## Scope

Was ist explizit IN SCOPE?

-
-

---

## Non-Goals

Was ist explizit NICHT Teil dieses Plans?

-
-

---

## Assumptions

Welche Annahmen triffst du aktuell?

-
-

---

## Open Questions

Welche Punkte sind noch unklar und müssen ggf. vor oder während der Work-Item-Erstellung geklärt werden?

-
-

---

## Constraints

Technische, fachliche, zeitliche oder ressourcenbedingte Randbedingungen.

- Bereich / Systeme:
- Stack / Umgebung:
- Zeitrahmen:
- Budget / Token-Budget:
- Sicherheits- oder Compliance-Regeln:
- Bestehende Regeln, Schnittstellen oder Strukturen, die nicht gebrochen werden dürfen:

---

## Relevant Context / Inputs

Welche Dateien, Notizen, Systeme oder Quellen sind für den Plan wichtig?

- Hauptdokumente:
- Referenzdateien:
- Betroffene Ordner / Module:
- Frühere Entscheidungen / Vorgänger-Notizen:
- Externe Quellen oder Systeme:

---

## Architecture Notes

Design-, Prozess- oder Strukturentscheidungen, relevante Abhängigkeiten.

### Entscheidung 1:
**Kontext:**
**Optionen:**
- A)
- B)
**Entschieden:**
**Begründung:**

---

## Risks

| Risiko | Wahrscheinlichkeit | Impact | Mitigation |
|--------|-------------------|--------|-----------|
|        |                   |        |           |

---

## Work Breakdown

Liste aller geplanten Work Items. Jedes Item wird zu einer eigenen Note in `03-work-items/`.

| ID | Titel | Domäne | Typ | Priorität | Modell | Deliverable | Review | Abhängigkeiten |
|----|-------|--------|-----|-----------|--------|-------------|--------|----------------|
| WI-001 | | coding | implement | high | Kimi K2.5 | | human | – |
| WI-002 | | knowledge | synthesis | medium | Gemini Pro | | model+human | WI-001 |

### Hinweise zum Zuschnitt
- Jedes Work Item soll klein genug für klare Delegation sein.
- Jedes Work Item soll ein überprüfbares Deliverable haben.
- Abhängigkeiten explizit machen, nicht im Kopf behalten.
- Lieber mehr kleine, prüfbare Items als wenige vage große.

---

## Delegation Strategy

Welche Tasks gehen an welches Modell, und warum?

- **Starkes Modell:** Problemklärung, Planung, schwierige Abwägungen, Gegenreview, Grenzfälle
- **Long-Context-Modell:** große Dokumentmengen, Vergleich, Recherche, Extraktion
- **Günstiges Ausführungsmodell:** eng definierte Umsetzungs-, Pflege- oder Transformationsaufgaben
- **Fallback-Modell:** bei Quota-Engpässen oder trivialisierbaren Restaufgaben

Hier auch festhalten:
- wie Quota über Modelle verteilt wird
- welche Items parallel laufen dürfen
- welche Items zwingend menschliches Review brauchen
- bei welchen Items ein zweites Modell für Gegenreview sinnvoll ist

---

## Review Strategy

Wie wird der Output jedes Work Items geprüft?

- Automatisch:
  - Tests, Lint, Typecheck, Validierung, Link-Checks, Skripte
- Manuell:
  - fachliche Prüfung
  - Konsistenz mit Scope / Constraints
  - Quellen- und Evidenzcheck
  - Anschlussfähigkeit für die nächste Session
- Review-Entscheidung pro Item klar markieren:
  - `accepted`
  - `needs-rework`
  - `rejected`
- Session-Handover: Jedes Item endet mit einem klaren `Next Step`

---

## Definition of Ready for Work Items

Ein Work Item wird aus diesem Plan nur dann abgeleitet oder auf `handoff_ready: true` gesetzt, wenn Folgendes explizit ist:

- [ ] Ziel in einem Satz
- [ ] relevanter Kontext
- [ ] klare Constraints
- [ ] überprüfbares Deliverable
- [ ] Acceptance Criteria
- [ ] offene Abhängigkeiten oder Lücken sind markiert statt verborgen

---

## Exit Criteria

Wann gilt dieser Plan selbst als abgeschlossen?

- [ ] Scope und Non-Goals sind stabil genug
- [ ] zentrale Risiken und Abhängigkeiten sind sichtbar
- [ ] Work Breakdown ist vollständig genug für die nächste Umsetzungsphase
- [ ] Delegation Strategy ist für die wichtigsten Items geklärt
- [ ] Review Strategy ist nicht nur allgemein, sondern praktisch anwendbar
- [ ] nächste konkrete Work Items können ohne Neuplanung geschrieben werden

---

## Next Planning Step

Was ist der unmittelbar nächste sinnvolle Schritt?

-
