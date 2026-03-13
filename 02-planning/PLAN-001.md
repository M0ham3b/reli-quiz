---
title: Quiz-Webapp fuer den Religionsunterricht
plan_id: PLAN-001
initiative: ReligiQuiz
domain: mixed
status: active
planning_model: GPT-5.4
review_owner: human
created: 2026-03-10
updated: 2026-03-10
tags: [plan, quiz, religionsunterricht, fastapi, frontend, llm]
related_inbox:
depends_on: []
produces:
  - WI-001
  - WI-002
  - WI-003
  - WI-004
  - WI-005
  - WI-006
  - WI-007
  - WI-008
  - WI-009
  - WI-010
  - WI-011
  - WI-012
---

# Plan: Quiz-Webapp fuer den Religionsunterricht

> Dieses Dokument wird mit einem starken Modell erarbeitet.
> Ziel: ein Vorhaben so weit zu schaerfen, dass delegierbare Work Items mit sauberem Review daraus entstehen.

---

## Objective

Was genau soll erreicht werden?

- Ziel in 1-2 praezisen Saetzen: Eine wartbare Quiz-Webapp definieren, die Markdown-Quelldateien aus `source-material/` ueber eine Admin-Pipeline in Multiple-Choice- und Freitext-Fragen ueberfuehrt, diese in SQLite speichert und ueber FastAPI plus HTML/JS-Frontend ausliefert.
- Warum ist das Vorhaben relevant: Religionslehrkraefte sollen hochwertige, weitergebbare Quizze ohne eigenen API-Key oder LLM-Zugang nutzen koennen.
- Woran erkennt man, dass das Ergebnis fachlich brauchbar ist: Admin-Generierung, Runtime-API und Frontend sind sauber getrennt, die Fragen sind reviewbar gespeichert, und die App wirkt fuer fremde Lehrkraefte sofort einsatzfaehig.

---

## Desired Outcome

Welche konkreten Ergebnisse soll dieser Plan hervorbringen?

- ein belastbares Zielbild fuer Admin-Pipeline, Backend-API und Frontend
- ein feiner Work Breakdown, der moeglichst viel Umsetzungsarbeit an mittlere oder low Modelle delegierbar macht
- ein konsistentes Daten- und Schnittstellenmodell fuer Markdown-Quellen, SQLite und Quiz-Responses
- Review-Gates, an denen High-Modelle nur fuer Architektur- oder Risikopruefung eingesetzt werden
- eine nachvollziehbare Umsetzungsreihenfolge bis zur uebergabefaehigen Webapp

---

## Scope

Was ist explizit IN SCOPE?

- Konventionen fuer `source-material/`, Metadaten und Normalisierung von Markdown-Quellen
- Admin-Pipeline fuer Parsing, Offline-LLM-Generierung, Validierung und SQLite-Persistenz
- FastAPI-Backend fuer Inhaltsauswahl, Quiz-Ablauf, Antwortabgabe und Auswertung
- einfaches, aber polished Frontend in HTML/CSS/JS fuer Lehrkraft-taugliche Quiz-Sessions
- Demo-Inhalte, lokale Startbarkeit und Dokumentation fuer die Weitergabe an andere Lehrkraefte

---

## Non-Goals

Was ist explizit NICHT Teil dieses Plans?

- Benutzerkonten, Rollenmodell oder Authentifizierung fuer Lehrkraefte und Lernende
- Runtime-LLM-Aufrufe oder API-Key-Nutzung durch Endnutzer
- LMS-Integrationen, Notenexport, Klassenverwaltung oder Analytics
- native Mobile-App oder ein separates Frontend-Framework jenseits von einfachem HTML/JS

---

## Assumptions

Welche Annahmen triffst du aktuell?

- Markdown-Dateien koennen pro Buch, Thema oder Kapitel sinnvoll strukturiert und mit wenigen Pflichtmetadaten versehen werden.
- Die Fragengenerierung laeuft ausschliesslich im Admin-Kontext und darf dort einen lokal verfuegbaren oder separat konfigurierten LLM-Zugang nutzen.
- SQLite reicht als alleinige Runtime-Datenbasis fuer Quiz-Inhalte, Frageoptionen und Referenzantworten aus.
- Eine erste Version der Freitext-Auswertung darf regelbasiert oder schema-gestuetzt sein, solange das Verhalten fuer Lehrkraefte nachvollziehbar bleibt.

---

## Open Questions

Welche Punkte sind noch unklar und muessen ggf. vor oder waehrend der Work-Item-Erstellung geklaert werden?

- Welche konkrete Offline/Admin-LLM-Schnittstelle soll zuerst unterstuetzt werden, z. B. Ollama, lokaler OpenAI-kompatibler Endpoint oder ein austauschbarer Adapter?
- Welche Pflichtmetadaten muessen direkt in den Markdown-Dateien stehen und was darf ueber Ordnerstruktur oder Dateinamen abgeleitet werden?
- Wie streng soll die Freitext-Auswertung in der ersten Version sein: exakte Referenzantwort, Keyword-Matching, Synonym-Liste oder nur Musterloesung mit manueller Sichtpruefung?
- Soll die App primaer lokal auf einem Lehrer-Laptop laufen oder von Anfang an fuer einfaches Hosting auf einem kleinen Server vorbereitet sein?

---

## Constraints

Technische, fachliche, zeitliche oder ressourcenbedingte Randbedingungen.

- Bereich / Systeme: `source-material/`, kuenftige Admin-Skripte, SQLite-Datenbank, FastAPI-App, statische Frontend-Assets
- Stack / Umgebung: Python Backend mit FastAPI; einfaches HTML/CSS/JS-Frontend ohne schweres Framework; Admin-Pipeline ebenfalls in Python
- Zeitrahmen: Der Plan soll kleine, sequentiell bearbeitbare Work Items fuer eine inkrementelle Umsetzung liefern
- Budget / Token-Budget: LLM-Kosten nur in der Admin-Pipeline; High-Modelle sollen primaer fuer Planung, Review und Kurskorrekturen reserviert bleiben
- Sicherheits- oder Compliance-Regeln: keine API-Keys oder Modellzugriffe fuer Endnutzer; fachliche Inhalte muessen reviewbar bleiben; Admin-Skripte duerfen keine unkontrollierten Seiteneffekte auf Laufzeitdaten haben
- Bestehende Regeln, Schnittstellen oder Strukturen, die nicht gebrochen werden duerfen: MATS-Templates, Trennung von Plan und Work Item, saubere Trennung zwischen Admin-Pipeline, Backend-API und Frontend

---

## Relevant Context / Inputs

Welche Dateien, Notizen, Systeme oder Quellen sind fuer den Plan wichtig?

- Hauptdokumente: `README.md`, `SYSTEM-DOKU-Multi-Agent-Task-System.md`
- Referenzdateien: `templates/plan-note.md`, `templates/work-item.md`, `04-agents/README.md`
- Betroffene Ordner / Module: `source-material/`, `02-planning/`, `03-work-items/`
- Fruehere Entscheidungen / Vorgaenger-Notizen: `README.md` legt bereits fest, dass Fragen einmalig per LLM generiert und spaeter ohne API-Zugang genutzt werden
- Externe Quellen oder Systeme: konkrete LLM-Adapter- oder Deploy-Ziele sind noch offen und werden erst im Rahmen der Umsetzung festgelegt

---

## Architecture Notes

Design-, Prozess- oder Strukturentscheidungen, relevante Abhaengigkeiten.

### Entscheidung 1:
**Kontext:** Die App braucht quizfaehige Inhalte, soll aber an andere Lehrkraefte ohne API-Key weitergegeben werden koennen.
**Optionen:**
- A) Fragen zur Laufzeit per LLM generieren
- B) Fragen offline im Admin-Kontext vorab generieren und persistieren
**Entschieden:** B)
**Begruendung:** Vorgefertigte Fragen in SQLite machen Kosten, Datenschutz, Review und Weitergabe kontrollierbar und entkoppeln Endnutzer vollstaendig vom LLM.

### Entscheidung 2:
**Kontext:** Admin-Pipeline, API und Frontend brauchen eine gemeinsame, stabile Datenbasis.
**Optionen:**
- A) Fragen in JSON-Dateien halten
- B) SQLite als zentrale Runtime-Quelle nutzen
**Entschieden:** B)
**Begruendung:** SQLite bleibt leicht deploybar, erlaubt aber trotzdem Filterung, Versionierung, Validierung und spaetere Erweiterung gegenueber losem JSON.

### Entscheidung 3:
**Kontext:** Das Frontend soll polished wirken, aber der Stack soll bewusst einfach bleiben.
**Optionen:**
- A) JS-Framework mit Build-Tooling einfuehren
- B) FastAPI plus statische HTML/CSS/JS-Assets nutzen
**Entschieden:** B)
**Begruendung:** Das reduziert Betriebsaufwand, bleibt der Vorgabe treu und erzwingt eine klare API-Grenze zwischen Backend und UI.

### Entscheidung 4:
**Kontext:** Die Umsetzungsarbeit soll moeglichst weit an mittlere und low Modelle delegierbar sein.
**Optionen:**
- A) Wenige grosse WIs mit viel impliziter Architekturarbeit
- B) Mehr kleinere WIs mit stabilen Zwischenkontrakten und Review-Gates
**Entschieden:** B)
**Begruendung:** Parser, Validator, DB-Layer, API-Segmente und Frontend-Teile werden so einzeln delegierbar, waehrend High-Modelle nur an klaren Risikopunkten reviewen muessen.

---

## Risks

| Risiko | Wahrscheinlichkeit | Impact | Mitigation |
|--------|-------------------|--------|-----------|
| Inkonsistente Markdown-Quellen fuehren zu bruechiger Ingestion | mittel | hoch | Frueh im Projekt ein klares Quellformat plus Validator definieren |
| LLM generiert fachlich schwache oder halluzinierte Fragen | mittel | hoch | Reviewbare Speicherung, Erklaerungen oder Quellenreferenz pro Frage und manueller Stichproben-Review |
| Freitext-Auswertung ist fuer Unterrichtssituationen zu streng oder zu unklar | hoch | mittel | Bewertungslogik explizit dokumentieren und zuerst transparent statt "smart" bauen |
| Frontend wirkt funktional, aber nicht uebergabefaehig fuer andere Lehrkraefte | mittel | hoch | visuelles System und Quiz-Flow als getrennte WIs schneiden und manuell reviewen |
| Zu grobe Tasks zwingen mittlere oder low Modelle zu Architekturentscheidungen | hoch | hoch | kleinere WIs mit stabilen Inputs, klaren Deliverables und High-Review an Gate-Punkten |

---

## Work Breakdown

Liste aller geplanten Work Items. Jedes Item wird zu einer eigenen Note in `03-work-items/`.

| ID | Titel | Domaene | Typ | Prioritaet | Modell | Deliverable | Review | Abhaengigkeiten |
|----|-------|---------|-----|------------|--------|-------------|--------|-----------------|
| WI-001 | Quellformat, SQLite-Schema und API-Kontrakt spezifizieren | mixed | synthesis | high | Claude Opus 4.6 | verbindliche Spezifikationsnote fuer Quelle, DB und Runtime-Kontrakte | human | - |
| WI-002 | Demo-Markdown-Quellen und Test-Fixtures anlegen | coding | implement | medium | GPT-5.x Codex | kleine, valide Beispielquellen fuer Parser- und E2E-Tests | human | WI-001 |
| WI-003 | Markdown-Parser fuer `source-material/` implementieren | coding | implement | high | Kimi K2.5 | Parser fuer Rohquellen in eine strukturierte Rohreprasentation | model+human | WI-001, WI-002 |
| WI-004 | Validierung und Normalisierung der geparsten Inhalte bauen | coding | implement | high | Claude Sonnet 4.6 | Validator plus normalisierte Zwischenstruktur mit Tests | model+human | WI-001, WI-003 |
| WI-005 | SQLite-Schema, Migration und Write-Layer implementieren | coding | implement | high | Claude Sonnet 4.6 | DB-Struktur und persistenter Schreibzugriff fuer Quizdaten | model+human | WI-001 |
| WI-006 | Offline-LLM-Adapter sowie Prompt- und Output-Schema bauen | coding | implement | medium | Claude Sonnet 4.6 | austauschbarer LLM-Adapter mit strikter Ausgabevalidierung | model+human | WI-001, WI-004 |
| WI-007 | Admin-Generator fuer Fragenerzeugung und idempotente Persistenz orchestrieren | coding | implement | high | Claude Sonnet 4.6 | Admin-CLI, das Normalisierung, LLM und DB-Write zusammenfuehrt | model+human | WI-004, WI-005, WI-006 |
| WI-008 | FastAPI-Endpunkte fuer Inhaltskatalog und Quiz-Start bauen | coding | implement | high | Kimi K2.5 | Read-API fuer Themenauswahl und Quiz-Auslieferung | model+human | WI-001, WI-005 |
| WI-009 | FastAPI-Endpunkte fuer Antwortabgabe und Bewertungslogik bauen | coding | implement | high | Claude Sonnet 4.6 | Submit- und Scoring-API fuer Multiple-Choice und Freitext | model+human | WI-001, WI-005, WI-008 |
| WI-010 | Frontend-Shell und visuelles System fuer die Quiz-App bauen | coding | implement | medium | Claude Sonnet 4.6 | Layout, Styling, Navigation und responsive Grundstruktur | human | WI-001, WI-008 |
| WI-011 | Frontend-Quiz-Flow, Ergebnisansicht und API-Anbindung umsetzen | coding | implement | high | Kimi K2.5 | interaktiver Quiz-Flow mit Result-Screens und Fehlerbehandlung | human | WI-008, WI-009, WI-010 |
| WI-012 | End-to-end Smoke-Test, lokale Betriebsdoku und Handover absichern | mixed | harden | medium | GPT-5.x Codex | reproduzierbarer Demo-Flow, Startanleitung und Smoke-Test | human | WI-002, WI-007, WI-011 |

### Hinweise zum Zuschnitt
- Jedes Work Item soll klein genug fuer klare Delegation sein.
- Jedes Work Item soll ein ueberpruefbares Deliverable haben.
- Abhaengigkeiten explizit machen, nicht im Kopf behalten.
- Lieber mehr kleine, pruefbare Items als wenige vage grosse.
- Kein Work Item wird zwischen zwei Modellen aufgeteilt; Parallelisierung erfolgt nur ueber getrennte WIs.

---

## Delegation Strategy

Welche Tasks gehen an welches Modell, und warum?

- **Starkes Modell:** `Claude Opus 4.6` oder `GPT-5.4` nur fuer initiale Spezifikation, Plananpassung und Gegenreview an riskanten Schnittstellen
- **Mittlere Modelle:** `Claude Sonnet 4.6` fuer Persistenz, Validierung, LLM-Adapter und Scoring-Logik; dort liegt der Grossteil der nichttrivialen Umsetzungsarbeit
- **Low- bzw. guenstige Modelle:** `Kimi K2.5` und `GPT-5.x Codex` fuer klar geschnittene Parser-, API- und UI-Teile mit stabilen Inputs und schmalem Scope
- **Fallback-Modell:** Bei Quota-Engpaessen zuerst kleinere Folge-WIs weiter zuschneiden statt ein riskantes WI auf ein zu schwaches Modell zu schieben

Hier auch festhalten:
- High-Modelle werden nicht fuer jeden Implementierungsschritt eingesetzt, sondern als Review-Gates nach WI-001, WI-005, WI-007, WI-009 und WI-012
- Nach WI-001 koennen WI-002 und WI-005 parallel starten; danach folgen WI-003, WI-004, WI-006 und WI-007 als Admin-Schiene
- Die Runtime-Schiene startet mit WI-008 nach WI-005; WI-010 folgt mit stabilem Katalog-Endpunkt, WI-011 nach fertiger Submit-API
- WI-011 startet erst, wenn API-Start, API-Submit und Frontend-Shell stabil sind
- Plananpassungen passieren nur, wenn Review-Gates neue Risiken oder fehlende Kontrakte aufdecken

---

## Review Strategy

Wie wird der Output jedes Work Items geprueft?

- Automatisch:
  - Parser- und Validierungstests fuer WI-003 und WI-004
  - Persistenz- und API-Tests fuer WI-005, WI-008 und WI-009
  - Frontend-Smoke- oder DOM-nahe Flow-Checks fuer WI-011, soweit praktikabel
  - End-to-end-Smoke-Test fuer WI-012
- Manuell:
  - fachliche Pruefung einer Stichprobe generierter Religionsfragen nach WI-007
  - Konsistenzcheck zwischen Markdown-Schema, SQLite-Schema und API-Responses nach WI-005 und WI-009
  - UX-Review auf Desktop und Mobilgeraeten nach WI-010 und WI-011
  - Trennung zwischen Admin-Funktionen und Endnutzer-Oberflaeche explizit gegenpruefen
- Review-Entscheidung pro Item klar markieren:
  - `accepted`
  - `needs-rework`
  - `rejected`
- High-Review-Gates:
  - nach WI-001 fuer den Gesamtvertrag
  - nach WI-005 fuer Persistenz- und Datengrenzen
  - nach WI-007 fuer Generierung und Idempotenz
  - nach WI-009 fuer Bewertungslogik und API-Verhalten
  - nach WI-012 fuer finale Anschlussfaehigkeit und Handover
- Session-Handover: Jedes Item endet mit einem klaren `Next Step`

---

## Definition of Ready for Work Items

Ein Work Item wird aus diesem Plan nur dann abgeleitet oder auf `handoff_ready: true` gesetzt, wenn Folgendes explizit ist:

- [x] Ziel in einem Satz
- [x] relevanter Kontext
- [x] klare Constraints
- [x] ueberpruefbares Deliverable
- [x] Acceptance Criteria
- [x] offene Abhaengigkeiten oder Luecken sind markiert statt verborgen

---

## Exit Criteria

Wann gilt dieser Plan selbst als abgeschlossen?

- [x] Scope und Non-Goals sind stabil genug
- [x] zentrale Risiken und Abhaengigkeiten sind sichtbar
- [x] Work Breakdown ist vollstaendig genug fuer die naechste Umsetzungsphase
- [x] Delegation Strategy ist fuer die wichtigsten Items geklaert
- [x] Review Strategy ist nicht nur allgemein, sondern praktisch anwendbar
- [x] naechste konkrete Work Items koennen ohne Neuplanung geschrieben werden

---

## Next Planning Step

Was ist der unmittelbar naechste sinnvolle Schritt?

- WI-001 auf `done` bringen und anschliessend WI-002 und WI-005 parallel anstossen; danach die Admin-Schiene ueber WI-003 bis WI-007 und die Runtime-Schiene ueber WI-008 bis WI-011 aufbauen.
