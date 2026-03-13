---
schema_version: 1
book_slug: test-fixtures
book_title: Test Fixtures fuer Parser
book_order: 99
chapter_slug: invalid-hierarchy
chapter_title: Invalid Hierarchy Test
chapter_order: 1
language: de
source_version: 2026-03-10
tags: [invalid, parser-test]
---

# Invalid Hierarchy Test

## Gueltiger Abschnitt

Dieser Text steht unter einer gueltigen h2-Ueberschrift.

#### Ungueltige Ueberschrift

Dieser Text steht unter einer h4-Ueberschrift. Laut SPEC-001 sind 
h4 und tiefere Ebenen ungueltig. Der Parser muss diese Datei ablehnen 
oder eine entsprechende Fehlermeldung generieren.

## Ein weiterer gueltiger Abschnitt

Hier geht es normal weiter.
