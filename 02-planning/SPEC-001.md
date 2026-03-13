---
id: SPEC-001
title: Quellformat, SQLite-Schema und Runtime-API-Kontrakt
status: active
created: 2026-03-10
updated: 2026-03-10
tags: [spec, schema, api-contract]
related_work_items: [WI-001]
---

# SPEC-001: Quellformat, SQLite-Schema und Runtime-API-Kontrakt

## Zweck

Diese Note ist der verbindliche Vertrag fuer:

- Markdown-Quelldateien unter `source-material/`
- den normalisierten Zwischenzustand zwischen Parser und Persistenz
- das SQLite-Schema fuer Inhalte, Fragen, Provenienz und Review
- die Runtime-API fuer Inhaltskatalog, Quiz-Auslieferung und Antwortabgabe

Admin-Generierung und Runtime-Nutzung bleiben strikt getrennt. Es gibt keine Runtime-LLM-Aufrufe.

---

## 1. Systemgrenze

### Admin-only

Admin-only erzeugt oder veraendert:

- Markdown-Dateien unter `source-material/`
- normalisierte Dokumentobjekte
- SQLite-Inhalte in `source_documents`, `source_segments`, `generation_runs`, `question_items`, `question_options`, `reference_answers`, `reference_answer_keywords`, `question_review_events`

### Runtime

Runtime darf:

- freigegebene Inhalte lesen
- Quiz-Sessions anlegen
- Antworten speichern und auswerten

Runtime darf nicht:

- Quelldateien veraendern
- Fragen generieren
- Review-Status veraendern
- nicht freigegebene Fragen ausliefern

Nur Fragen mit `review_status = approved` und `is_active = 1` sind fuer API und Frontend sichtbar.

---

## 2. Markdown-Quellformat

### 2.1 Ordner- und Dateikonvention

Jede auswaehlbare Quiz-Einheit ist genau eine Markdown-Datei:

`source-material/<book_slug>/<chapter_slug>.md`

Regeln:

- `book_slug` und `chapter_slug` sind lowercase ASCII Slugs nach `^[a-z0-9]+(?:-[a-z0-9]+)*$`
- ein Dateipfad darf genau eine Buch-Kapitel-Kombination repraesentieren
- der Verzeichnisname ist der kanonische `book_slug`
- der Dateiname ohne Endung ist der kanonische `chapter_slug`
- pro `(book_slug, chapter_slug)` darf es nur eine Datei geben

### 2.2 Pflicht-Metadaten im Frontmatter

Jede Datei muss YAML-Frontmatter enthalten.

Pflichtfelder:

| Feld | Typ | Regel |
|------|-----|-------|
| `schema_version` | integer | Muss `1` sein |
| `book_slug` | string | Muss dem Verzeichnisnamen entsprechen |
| `book_title` | string | Nicht leer |
| `book_order` | integer | Ganzzahl >= 1, sortiert Buecher im Katalog |
| `chapter_slug` | string | Muss dem Dateinamen ohne `.md` entsprechen |
| `chapter_title` | string | Nicht leer |
| `chapter_order` | integer | Ganzzahl >= 1, sortiert Kapitel innerhalb des Buchs |
| `language` | string | Sprachcode wie `de` oder `de-DE` |
| `source_version` | string | Frei waehlbare inhaltliche Versionskennung, z. B. `2026-03-10` |

Optionale Felder:

| Feld | Typ | Regel |
|------|-----|-------|
| `summary` | string | Kurze Katalogbeschreibung |
| `tags` | list[string] | Freie Schlagwoerter |
| `grade_band` | string | Freier Unterrichtskontext, rein informativ |

### 2.3 Body-Regeln

Der Markdown-Body ist fachlicher Quelltext, kein Prompt.

Regeln:

- die erste Ueberschrift nach dem Frontmatter muss genau ein `# <chapter_title>` sein
- danach sind nur `##` und `###` als weitere Ueberschriften erlaubt
- `####` und tiefere Ebenen sind ungueltig
- jede `##`- oder `###`-Sektion muss mindestens einen nichtleeren Absatz oder Listeneintrag enthalten
- Bilder, HTML-Blobs und Code-Fences sind im Quellmaterial nicht erlaubt
- Listen und Tabellen sind erlaubt, wenn sie zu sinnvollem Plaintext normalisiert werden koennen

### 2.4 Validierungsregeln

Eine Quelldatei ist nur gueltig, wenn alle folgenden Regeln erfuellt sind:

- Frontmatter ist vorhanden und vollstaendig
- `book_slug` und `chapter_slug` stimmen mit Pfad und Dateinamen ueberein
- `book_title`, `book_order` und `language` sind fuer alle Kapitel desselben `book_slug` identisch
- `chapter_order` ist innerhalb eines Buchs eindeutig
- der normalisierte Body enthaelt mindestens einen inhaltlichen Abschnitt
- nach Entfernung von Frontmatter und Leerraum bleibt mindestens ein nichtleerer Textblock uebrig

### 2.5 Minimales Beispiel

```md
---
schema_version: 1
book_slug: religionsbuch-5
book_title: Religionsbuch 5
book_order: 10
chapter_slug: abraham-und-vertrauen
chapter_title: Abraham und Vertrauen
chapter_order: 20
language: de
source_version: 2026-03-10
summary: Einfuehrung in die Abraham-Erzaehlungen.
tags: [abraham, altes-testament]
---

# Abraham und Vertrauen

## Die Berufung Abrams

Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.

## Verheissung und Verantwortung

Die Erzaehlung verbindet Verheissung, Aufbruch und Glauben.
```

---

## 3. Normalisierter Zwischenzustand

Der Parser liefert pro Quelldatei genau ein `NormalizedSourceDocument`.

### 3.1 Dokumentobjekt

```json
{
  "schema_version": 1,
  "source_public_id": "source:religionsbuch-5:abraham-und-vertrauen",
  "source_path": "source-material/religionsbuch-5/abraham-und-vertrauen.md",
  "source_version": "2026-03-10",
  "source_checksum_sha256": "<sha256>",
  "language": "de",
  "book": {
    "slug": "religionsbuch-5",
    "title": "Religionsbuch 5",
    "order": 10
  },
  "chapter": {
    "slug": "abraham-und-vertrauen",
    "title": "Abraham und Vertrauen",
    "order": 20
  },
  "summary": "Einfuehrung in die Abraham-Erzaehlungen.",
  "tags": ["abraham", "altes-testament"],
  "segments": []
}
```

### 3.2 Segmentobjekt

`segments` enthalten die kleinste review- und provenance-faehige Einheit fuer die Fragengenerierung.

```json
{
  "segment_public_id": "segment:religionsbuch-5:abraham-und-vertrauen:001",
  "order_index": 1,
  "heading_level": 2,
  "heading_path": ["Abraham und Vertrauen", "Die Berufung Abrams"],
  "segment_role": "section",
  "markdown_fragment": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
  "plain_text": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
  "char_count": 63
}
```

Regeln fuer die Normalisierung:

- pro Dokument sind `order_index` und `segment_public_id` eindeutig
- ein Segment ist immer zusammenhaengender Inhalt unter einer konkreten Heading-Position
- `heading_level` ist `1`, `2` oder `3`
- `plain_text` ist Markdown-bereinigt, Whitespace-normalisiert und fuer Validierung/Scoring geeignet
- `char_count` basiert auf `plain_text`
- leere Segmente werden verworfen

---

## 4. SQLite-Schema

Zeitfelder sind ISO-8601 UTC Strings. Booleans werden als `INTEGER` mit `0` oder `1` gespeichert.

### 4.1 Inhalts- und Quellenebene

#### `books`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `book:<book_slug>` |
| `book_slug` | TEXT | Unique, not null |
| `title` | TEXT | Not null |
| `sort_order` | INTEGER | Not null |
| `language` | TEXT | Not null |
| `created_at` | TEXT | Not null |
| `updated_at` | TEXT | Not null |

#### `chapters`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `chapter:<book_slug>:<chapter_slug>` |
| `book_id` | INTEGER | FK -> `books.id`, not null |
| `chapter_slug` | TEXT | Not null |
| `title` | TEXT | Not null |
| `sort_order` | INTEGER | Not null |
| `summary` | TEXT | Nullable |
| `source_version` | TEXT | Not null |
| `source_path` | TEXT | Unique, not null |
| `source_checksum_sha256` | TEXT | Not null |
| `is_active` | INTEGER | Not null, `0` oder `1`, Default `1` |
| `created_at` | TEXT | Not null |
| `updated_at` | TEXT | Not null |

Zusaetzliche Regeln:

- `UNIQUE(book_id, chapter_slug)`
- `UNIQUE(book_id, sort_order)`

#### `source_documents`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `chapter_id` | INTEGER | FK -> `chapters.id`, unique, not null |
| `public_id` | TEXT | Unique, Format `source:<book_slug>:<chapter_slug>` |
| `schema_version` | INTEGER | Not null |
| `source_version` | TEXT | Not null |
| `source_path` | TEXT | Unique, not null |
| `source_checksum_sha256` | TEXT | Not null |
| `raw_markdown` | TEXT | Not null |
| `normalized_text` | TEXT | Not null |
| `imported_at` | TEXT | Not null |

#### `source_segments`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `source_document_id` | INTEGER | FK -> `source_documents.id`, not null |
| `public_id` | TEXT | Unique, Format `segment:<book_slug>:<chapter_slug>:<nnn>` |
| `order_index` | INTEGER | Not null |
| `heading_level` | INTEGER | Not null, nur `1`, `2`, `3` |
| `heading_path` | TEXT | Not null, ` > `-getrennte Pfadform |
| `segment_role` | TEXT | Not null, `chapter_intro`, `section`, `subsection` |
| `markdown_fragment` | TEXT | Not null |
| `plain_text` | TEXT | Not null |
| `char_count` | INTEGER | Not null |

Zusaetzliche Regeln:

- `UNIQUE(source_document_id, order_index)`
- `char_count > 0`

### 4.2 Admin-Generierung und Review

#### `generation_runs`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `genrun:<id>` |
| `source_document_id` | INTEGER | FK -> `source_documents.id`, not null |
| `llm_provider` | TEXT | Not null |
| `llm_model` | TEXT | Not null |
| `prompt_version` | TEXT | Not null |
| `source_checksum_sha256` | TEXT | Not null |
| `status` | TEXT | Not null, `succeeded`, `failed`, `partial` |
| `created_by` | TEXT | Not null |
| `started_at` | TEXT | Not null |
| `finished_at` | TEXT | Nullable |
| `notes` | TEXT | Nullable |

#### `question_items`

Eine Zeile repraesentiert genau eine immutable Fragenrevision.

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `question:<id>` |
| `question_key` | TEXT | Stabile logische Fragen-ID ueber Revisionen hinweg |
| `revision_no` | INTEGER | Not null, >= 1 |
| `chapter_id` | INTEGER | FK -> `chapters.id`, not null |
| `generation_run_id` | INTEGER | FK -> `generation_runs.id`, not null |
| `source_document_id` | INTEGER | FK -> `source_documents.id`, not null |
| `source_segment_id` | INTEGER | FK -> `source_segments.id`, not null |
| `question_type` | TEXT | Not null, `multiple_choice_single` oder `free_text` |
| `prompt_md` | TEXT | Not null |
| `prompt_text` | TEXT | Not null |
| `source_excerpt_md` | TEXT | Not null |
| `explanation_md` | TEXT | Nullable |
| `difficulty` | TEXT | Not null, `easy`, `medium`, `hard` |
| `points_max` | INTEGER | Not null, > 0, Default `1` |
| `review_status` | TEXT | Not null, `pending`, `approved`, `needs_edit`, `rejected`, `superseded` |
| `reviewed_by` | TEXT | Nullable |
| `reviewed_at` | TEXT | Nullable |
| `review_notes` | TEXT | Nullable |
| `is_active` | INTEGER | Not null, `0` oder `1`, Default `1` |
| `created_at` | TEXT | Not null |
| `updated_at` | TEXT | Not null |

Zusaetzliche Regeln:

- `UNIQUE(question_key, revision_no)`
- pro `question_key` darf hoechstens eine Revision `is_active = 1` haben
- nur `review_status = approved` und `is_active = 1` sind runtime-sichtbar

#### `question_options`

Nur fuer `multiple_choice_single`.

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `option:<id>` |
| `question_id` | INTEGER | FK -> `question_items.id`, not null |
| `option_key` | TEXT | Not null, `A`, `B`, `C`, `D` |
| `option_text` | TEXT | Not null |
| `is_correct` | INTEGER | Not null, `0` oder `1` |
| `display_order` | INTEGER | Not null, `1` bis `4` |
| `feedback_md` | TEXT | Nullable |

Zusaetzliche Regeln:

- `UNIQUE(question_id, option_key)`
- `UNIQUE(question_id, display_order)`
- pro Multiple-Choice-Frage existieren genau 4 Optionen
- pro Multiple-Choice-Frage ist genau 1 Option korrekt

#### `reference_answers`

Nur fuer `free_text`.

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `refanswer:<id>` |
| `question_id` | INTEGER | FK -> `question_items.id`, not null |
| `answer_rank` | INTEGER | Not null, startet bei `1` |
| `answer_text` | TEXT | Not null, menschenlesbare Referenzantwort |
| `normalized_answer` | TEXT | Nullable, Pflicht bei `exact_ci` |
| `match_mode` | TEXT | Not null, `exact_ci` oder `keyword_set` |
| `min_keyword_hits` | INTEGER | Nullable, nur fuer `keyword_set` |
| `feedback_md` | TEXT | Nullable |

Zusaetzliche Regeln:

- `UNIQUE(question_id, answer_rank)`
- pro Freitextfrage existiert mindestens 1 Referenzantwort
- `exact_ci` nutzt genau den Vergleich gegen `normalized_answer`
- `keyword_set` verlangt mindestens einen zugeordneten Keyword-Eintrag

#### `reference_answer_keywords`

Nur fuer `reference_answers.match_mode = keyword_set`.

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `reference_answer_id` | INTEGER | FK -> `reference_answers.id`, not null |
| `keyword` | TEXT | Not null |
| `normalized_keyword` | TEXT | Not null |
| `is_required` | INTEGER | Not null, `0` oder `1` |
| `keyword_order` | INTEGER | Not null |

Zusaetzliche Regeln:

- `UNIQUE(reference_answer_id, normalized_keyword)`
- pro `keyword_set` muss mindestens 1 `is_required = 1` existieren

#### `question_review_events`

Audit-Log fuer menschliche Review-Entscheidungen.

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `question_id` | INTEGER | FK -> `question_items.id`, not null |
| `review_status` | TEXT | Not null, `approved`, `needs_edit`, `rejected`, `superseded` |
| `reviewer_id` | TEXT | Not null |
| `notes` | TEXT | Nullable |
| `created_at` | TEXT | Not null |

### 4.3 Runtime-Sessions und Antworten

#### `quiz_sessions`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `quiz:<id>` |
| `chapter_id` | INTEGER | FK -> `chapters.id`, not null |
| `selection_seed` | TEXT | Not null |
| `status` | TEXT | Not null, `started`, `submitted`, `evaluated`, `abandoned` |
| `question_count` | INTEGER | Not null |
| `score_awarded` | INTEGER | Nullable |
| `score_max` | INTEGER | Nullable |
| `started_at` | TEXT | Not null |
| `submitted_at` | TEXT | Nullable |

#### `quiz_session_items`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `public_id` | TEXT | Unique, Format `quizitem:<id>` |
| `quiz_session_id` | INTEGER | FK -> `quiz_sessions.id`, not null |
| `question_id` | INTEGER | FK -> `question_items.id`, not null |
| `item_order` | INTEGER | Not null |
| `points_max` | INTEGER | Not null |

Zusaetzliche Regeln:

- `UNIQUE(quiz_session_id, item_order)`
- `UNIQUE(quiz_session_id, question_id)`

#### `quiz_session_answers`

| Spalte | Typ | Constraint / Bedeutung |
|--------|-----|------------------------|
| `id` | INTEGER | Primary key |
| `quiz_session_item_id` | INTEGER | FK -> `quiz_session_items.id`, unique, not null |
| `selected_option_id` | INTEGER | FK -> `question_options.id`, nullable |
| `free_text_answer` | TEXT | Nullable |
| `normalized_free_text` | TEXT | Nullable |
| `matched_reference_answer_id` | INTEGER | FK -> `reference_answers.id`, nullable |
| `evaluation_mode` | TEXT | Not null, `multiple_choice_single`, `exact_ci`, `keyword_set` |
| `is_correct` | INTEGER | Not null, `0` oder `1` |
| `points_awarded` | INTEGER | Not null |
| `feedback_md` | TEXT | Nullable |
| `submitted_at` | TEXT | Not null |

Zusaetzliche Regeln:

- entweder `selected_option_id` oder `free_text_answer` ist gesetzt, nie beides
- unbeantwortete Fragen werden nicht als Zeile gespeichert; die Auswertung behandelt sie als `0` Punkte

---

## 5. Bewertungs- und Review-Regeln

### 5.1 Multiple Choice

- Fragetyp ist immer `multiple_choice_single`
- genau 4 Optionen
- genau 1 korrekte Option
- Auswertung ist binaer:
  - korrekte Option -> `points_awarded = points_max`
  - sonst -> `points_awarded = 0`

### 5.2 Freitext

Unterstuetzte `match_mode` in Version 1:

- `exact_ci`
- `keyword_set`

Normalisierung fuer Freitext:

- trimmen
- mehrfachen Whitespace auf ein Leerzeichen reduzieren
- in lowercase umwandeln
- fuehrende und folgende Satzzeichen `.,;:!?` entfernen

Auswertung:

- `exact_ci`: korrekt, wenn `normalized_free_text` exakt einem `normalized_answer` entspricht
- `keyword_set`: korrekt, wenn alle `is_required = 1` Keywords im normalisierten Antworttext vorkommen und `min_keyword_hits` erreicht ist
- es gibt in Version 1 keine Teilpunkte fuer Freitext
- leere Freitextantworten erhalten `0` Punkte

### 5.3 Review

- jede neu generierte Fragenrevision startet mit `review_status = pending`
- ein Mensch muss auf `approved`, `needs_edit` oder `rejected` setzen
- `review_notes` sind Pflicht fuer `needs_edit` und `rejected`
- eine neue akzeptierte Revision derselben logischen Frage setzt die vorherige aktive Revision auf `review_status = superseded` und `is_active = 0`
- API und Frontend lesen niemals `pending`, `needs_edit`, `rejected` oder `superseded`

---

## 6. Runtime-API-Kontrakt

Alle Runtime-Endpunkte liegen unter `/api/v1`. Sie lesen nur freigegebene Inhalte und schreiben nur Quiz-Sessions und Antworten.

### 6.1 `GET /api/v1/catalog`

Zweck:

- liefert nur Buecher und Kapitel mit mindestens einer freigegebenen aktiven Frage

Response:

```json
{
  "schema_version": "2026-03-10",
  "books": [
    {
      "book_id": "book:religionsbuch-5",
      "book_slug": "religionsbuch-5",
      "book_title": "Religionsbuch 5",
      "sort_order": 10,
      "available_chapter_count": 1,
      "available_question_count": 12,
      "chapters": [
        {
          "chapter_id": "chapter:religionsbuch-5:abraham-und-vertrauen",
          "chapter_slug": "abraham-und-vertrauen",
          "chapter_title": "Abraham und Vertrauen",
          "sort_order": 20,
          "summary": "Einfuehrung in die Abraham-Erzaehlungen.",
          "source_version": "2026-03-10",
          "available_question_count": 12
        }
      ]
    }
  ]
}
```

### 6.2 `POST /api/v1/quizzes`

Zweck:

- startet eine Quiz-Session fuer genau ein Kapitel

Request:

```json
{
  "chapter_id": "chapter:religionsbuch-5:abraham-und-vertrauen",
  "question_count": 10
}
```

Regeln:

- `chapter_id` ist Pflicht
- `question_count` ist optional; Default `10`
- `question_count` muss zwischen `1` und der Anzahl verfuegbarer Fragen des Kapitels liegen
- die Auswahl erfolgt nur aus `approved` und `is_active = 1`

Response:

```json
{
  "quiz_id": "quiz:01HXYZ...",
  "chapter": {
    "chapter_id": "chapter:religionsbuch-5:abraham-und-vertrauen",
    "chapter_title": "Abraham und Vertrauen",
    "book_id": "book:religionsbuch-5",
    "book_title": "Religionsbuch 5"
  },
  "question_count": 10,
  "started_at": "2026-03-10T20:00:00Z",
  "items": [
    {
      "item_id": "quizitem:01",
      "question_id": "question:01",
      "question_type": "multiple_choice_single",
      "prompt": "Warum verlaesst Abram seine Heimat?",
      "points_max": 1,
      "options": [
        { "option_id": "option:01", "option_key": "A", "option_text": "Wegen einer Hungersnot" },
        { "option_id": "option:02", "option_key": "B", "option_text": "Im Vertrauen auf Gottes Zusage" },
        { "option_id": "option:03", "option_key": "C", "option_text": "Auf Befehl des Koenigs" },
        { "option_id": "option:04", "option_key": "D", "option_text": "Um ein Opferfest zu besuchen" }
      ]
    },
    {
      "item_id": "quizitem:02",
      "question_id": "question:02",
      "question_type": "free_text",
      "prompt": "Nenne den zentralen Gedanken der Berufung Abrams.",
      "points_max": 1,
      "options": []
    }
  ]
}
```

Nicht ausgeliefert werden:

- korrekte Optionen
- Referenzantworten
- Review-Metadaten
- Provenienz-Interna
- LLM- oder Prompt-Daten

### 6.3 `POST /api/v1/quizzes/{quiz_id}/submit`

Zweck:

- nimmt die Antworten einer Session entgegen und liefert die Auswertung zurueck

Request:

```json
{
  "answers": [
    {
      "item_id": "quizitem:01",
      "question_id": "question:01",
      "selected_option_id": "option:02"
    },
    {
      "item_id": "quizitem:02",
      "question_id": "question:02",
      "free_text_answer": "Abram vertraut auf Gottes Versprechen."
    }
  ]
}
```

Regeln:

- pro `item_id` genau eine Antwort
- fuer Multiple Choice ist `selected_option_id` Pflicht
- fuer Freitext ist `free_text_answer` Pflicht
- Mehrfachabgabe derselben Session ist nicht Teil von Version 1; die erste gueltige Abgabe finalisiert die Session

Response:

```json
{
  "quiz_id": "quiz:01HXYZ...",
  "status": "evaluated",
  "score_awarded": 2,
  "score_max": 2,
  "submitted_at": "2026-03-10T20:05:00Z",
  "items": [
    {
      "item_id": "quizitem:01",
      "question_id": "question:01",
      "question_type": "multiple_choice_single",
      "is_correct": true,
      "points_awarded": 1,
      "points_max": 1,
      "feedback": "Richtig.",
      "correct_option_id": "option:02",
      "correct_option_key": "B",
      "correct_option_text": "Im Vertrauen auf Gottes Zusage"
    },
    {
      "item_id": "quizitem:02",
      "question_id": "question:02",
      "question_type": "free_text",
      "is_correct": true,
      "points_awarded": 1,
      "points_max": 1,
      "feedback": "Richtig. Die Antwort trifft den Gedanken von Vertrauen und Zusage.",
      "match_mode": "keyword_set",
      "accepted_answer_examples": [
        "Abram bricht auf, weil er Gottes Zusage vertraut."
      ]
    }
  ]
}
```

---

## 7. Sichtbarkeit nach Schicht

### Admin-Artefakte

Nur Admin-Pipeline und Review-Workflow nutzen:

- Quelldateien unter `source-material/`
- `source_documents`
- `source_segments`
- `generation_runs`
- `question_review_events`
- nicht freigegebene `question_items`

### Runtime-Lesezugriffe

API und Frontend lesen ausschliesslich:

- `books`
- `chapters`
- `question_items` mit `review_status = approved` und `is_active = 1`
- zugehoerige `question_options`
- zugehoerige `reference_answers` nur waehrend der serverseitigen Auswertung, nicht in Quiz-Auslieferung

### Runtime-Schreibzugriffe

Runtime schreibt ausschliesslich:

- `quiz_sessions`
- `quiz_session_items`
- `quiz_session_answers`

---

## 8. Verbindliche Invarianten fuer Folge-WIs

- WI-002 erzeugt Demo-Dateien strikt nach Abschnitt 2
- WI-003 und WI-004 liefern genau das Modell aus Abschnitt 3
- WI-005 setzt Tabellen und Constraints aus Abschnitt 4 um
- WI-008 und WI-009 implementieren Runtime-Endpunkte nach Abschnitt 6
- WI-010 und WI-011 duerfen nur die in Abschnitt 6 beschriebenen Runtime-Objekte konsumieren
- kein Folge-WI darf Runtime-LLM, Frontend-Frameworks oder eine externe Standard-Datenbank einfuehren
