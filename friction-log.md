# Quiz — Friction Log

Laufende Sammlung von Prozessbeobachtungen zur Verbesserung von MATS.

**Zwei Quellen:**
1. **Manuell**: Eigene Beobachtungen waehrend der Arbeit hier eintragen.
2. **Aus Work Items**: Jeder Run hat ein optionales Feld `Prozessbeobachtungen`. Ein Modell kann diese spaeter mit folgendem Prompt zusammenfassen:

```
Lies alle Work Items in 03-work-items/ und extrahiere alle Eintraege unter
"Prozessbeobachtungen" aus den Run-Sektionen. Fasse die Beobachtungen thematisch
gruppiert zusammen. Ziel: Identifiziere wiederkehrende Probleme und konkrete
Verbesserungsvorschlaege fuer MATS als System.
```

---

## Eintraege

### 2026-03-10 — Quiz, WI-001 bis WI-004 Review/Fix

- Der Demo-/Fixture-Begriff war in WI-002 zu unscharf. Dadurch landete ein absichtlich invalider Parser-Test unter `source-material/` und blockierte den regulaeren Rekursivlauf.
- Die Erstumsetzung von WI-003 hatte gute Unit-Tests, aber die Tests kodierten einen falschen `heading_path` fuer `h3`-Segmente direkt mit. Vermutung: Der Run wurde stark testgetrieben auf lokale Gruenheit optimiert, ohne den `SPEC-001`-Beispielpfad fuer verschachtelte Headings noch einmal gegen die Implementierung zu spiegeln.
- WI-004 pruefte Validatorregeln sauber isoliert, aber nicht den realen Uebergang `parse_source_material(...) -> validate_and_normalize_documents(...)`. Vermutung: Die Work-Item-Grenze zwischen Parser und Validator war klar beschrieben, aber es fehlte ein explizites Acceptance-Kriterium fuer mindestens einen End-to-End-Kettentest ueber beide Schritte.
- Verbesserung fuer MATS: Bei Demo-Daten immer explizit zwischen "produktive Beispielquellen" und "absichtlich invalide Test-Fixtures" unterscheiden. Fuer kontraktsetzende Schnittstellen zusaetzlich einen kurzen Integrations-Check als Pflicht in die Acceptance Criteria aufnehmen.

### 2026-03-10 — Quiz, WI-005 bis WI-006 Review/Fix

- Bei WI-005 war das Ziel "konsistent persistieren" zu offen formuliert. Vermutung: Das Erstmodell hat deshalb erfolgreiche Einzel-Inserts als ausreichend interpretiert und keinen atomaren Gesamtwrite ueber Frage, Optionen und Referenzdaten gebaut.
- Bei WI-006 war das Adapter-Item nicht eng genug an `SPEC-001` rueckgebunden. Vermutung: Das Erstmodell hat auf ein generisches Quiz-JSON-Schema optimiert, das lokal plausibel wirkt, aber nicht mit Persistenz- und API-Vertrag uebereinstimmt.
- Verbesserung fuer MATS: Bei Items an Schnittstellen zu Persistenz oder API sollten Acceptance Criteria explizit sagen, gegen welchen bestehenden Kontrakt validiert wird, und mindestens einen Test verlangen, der genau diesen Kontrakt nachweist statt nur allgemeine Strukturgreenness.
- Zusatzbeobachtung: Fehlende Run-Dokumentation kann in Reviews leicht wie ein Implementierungsfehler aussehen. Wenn ein Run manuell nachgetragen wird, sollte das Item-Update-Datum ebenfalls mitgezogen werden, damit Status und Historie auf einen Blick zusammenpassen.

### 2026-03-10 — Quiz, eigene Beobachtungen

- Nachdem ein Model einen WI fertig hat setzt es den Eintrag nicht auf review, er wenn ich sage auf review setzen. Genauso mit dem Run eintrag. Ich denke beides sollte schon geschrieben werden.
- Es wäre gut, wenn im Dashboard auch immer das Fallbackmodel angezeigt wird. Jetzt ist zB meine Claude Limit erreicht, deswegen kann ich es nicht nutzen, aber es wir nur ein modell angezeigt.
- Bei den Review sagt mir Gpt5.4 oft am anfang: Git ist im aktuellen Verzeichnis nicht initialisiert. Wäre es sinnvoll mit Github zu arbeiten?
- ware es besser die modelle auf englisch zu prompten und WI erstellen? gerade die chinesischen mmodelle können nicht so gut deutsch oder? 

### 2026-03-10 — Quiz, WI-007 bis WI-008 Review/Fix

- Die beiden Fehler waren keine komplexen Algorithmenfehler, sondern typische Luecken zwischen lokal gruener Teilimplementierung und echtem Systemverhalten. Bei WI-007 war "Idempotenz" zu grob getestet: gleiche Antwort und geaenderte Antwort waren abgedeckt, aber nicht der Schrumpfungsfall, in dem ein spaeterer Lauf weniger Fragen liefert als ein frueherer.
- Bei WI-008 war die API isoliert korrekt getestet, aber nicht gegen den realen Producer aus WI-007. Dadurch blieb unbemerkt, dass Admin und Runtime unterschiedliche Default-DB-Dateien nutzten und der End-to-End-Flow lokal ohne Zusatzkonfiguration ins Leere lief.
- Vermutung zur Ursache: Die Work Items waren auf saubere Modulgrenzen optimiert, aber die Acceptance Criteria und Tests haben zu wenig explizit die Uebergangsstellen abgesichert. Die Modelle haben deshalb auf "interner Kontrakt innerhalb des eigenen Items" optimiert statt auf "funktioniert direkt mit dem benachbarten WI".
- Verbesserung fuer MATS: Bei jedem WI, das an ein vorheriges WI anschliesst, mindestens ein Acceptance-Kriterium fuer den realen Uebergang aufnehmen. Fuer Persistenz-/API-WIs heisst das konkret: ein Test gegen denselben Default-Pfad bzw. denselben Datenbestand und bei Revisionslogik mindestens ein Test fuer wachsende, gleichbleibende und schrumpfende Datenmengen.

### 2026-03-10 — Quiz, WI-009 bis WI-010 Review/Fix

- WI-009 hatte keinen komplizierten Scoringfehler, sondern eine typische Kontraktluecke: Die Implementierung validierte einzelne Antwortobjekte sauber, aber nicht die Vollstaendigkeit der Submission gegen die gesamte Session. Vermutung: Der Run wurde stark entlang der vorhandenen Beispiel- und Happy-Path-Struktur gebaut; weil Invalid-Option und Zweitabgabe schon getestet waren, wirkte die Submit-API lokal "robust genug", obwohl die Mengeninvariante "alle Items genau einmal" nie explizit als Testfall formuliert war.
- WI-010 ist in die vorhandene Backend-API hineingekippt, obwohl das Item nur eine Shell liefern sollte. Vermutung: Sobald ein nutzbarer `POST /api/v1/quizzes` schon existierte, war der naheliegende Implementierungspfad, fuer die Vorschau "kurz echt" eine Session zu laden. Ohne explizite Negativgrenze in den Acceptance Criteria wurde aus "strukturell anschlussfaehig" stillschweigend "bereits an persistente Runtime gekoppelt".
- Verbesserung fuer MATS: Bei Submit-/Workflow-APIs neben Feldvalidierung immer mindestens einen Test fuer Vollstaendigkeit und Finalisierungsgrenzen verlangen. Bei vorbereitenden Frontend-WIs sollte ein Constraint explizit sagen, ob Vorschauaktionen bereits serverseitige Runtime-Schreibvorgaenge ausloesen duerfen oder strikt clientseitig/platzhalterbasiert bleiben muessen.

### 2026-03-11 — Quiz, WI-011 Review/Fix

- Das Frontend-Integrations-WI war an derselben Grenze wieder zu offen: allgemeine Formulierungen wie "Antwortabgabe" und "API-Anbindung" reichen nicht, wenn das benachbarte Backend einen strengen Mengen- und Finalisierungskontrakt hat. Ohne expliziten Hinweis auf `SPEC-001` und auf "genau eine Antwort pro `item_id` in einer vollstaendigen Session-Abgabe" kann ein Modell plausibel einen frageweisen Submit-Flow bauen, der lokal sinnvoll wirkt und erst zur Laufzeit auf `422` laeuft.
- Zusaetzlich fehlten im WI selbst verpflichtende Tests fuer den echten UI-zu-API-Flow. Dadurch war das Item formal erfuellbar, ohne den kritischen Pfad "Quiz starten -> alle Antworten sammeln -> genau eine gueltige Submission -> Ergebnisansicht" abzusichern.
- Verbesserung fuer MATS: Frontend-Integrations-WIs sollten bei Workflow-APIs immer den konkreten Submit-/Finalisierungskontrakt im Text wiederholen und mindestens einen End-to-End-UI-Test plus einen sichtbaren Fehlerfall als Acceptance Criteria verlangen.
