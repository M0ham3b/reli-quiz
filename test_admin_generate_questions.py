from __future__ import annotations

import json
from pathlib import Path

from admin_generate_questions import AdminQuestionGenerator, DemoLLMProvider
from llm_adapter import LLMProvider
from persistence import get_db_connection, init_db


class ScriptedProvider(LLMProvider):
    provider_name = "scripted"
    model_name = "scripted-tests"

    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.index = 0

    def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        response = self.responses[self.index]
        self.index += 1
        return response


def _write_demo_source(root: Path) -> Path:
    source_root = root / "source-material"
    book_dir = source_root / "demo-buch"
    book_dir.mkdir(parents=True)
    (book_dir / "demo-kapitel.md").write_text(
        """---
schema_version: 1
book_slug: demo-buch
book_title: Demo Buch
book_order: 1
chapter_slug: demo-kapitel
chapter_title: Demo Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
summary: Demo fuer Admin-Generierung.
tags: [demo]
---

# Demo Kapitel

## Erster Abschnitt

Das ist ein normaler Demo-Abschnitt fuer Multiple-Choice und Freitext.

## Zweiter Abschnitt

Dieser Abschnitt enthaelt INVALID_SEGMENT und soll als invalide Modellantwort enden.
""",
        encoding="utf-8",
    )
    return source_root


def test_admin_cli_persists_demo_questions_and_logs_invalid_segments(tmp_path):
    db_path = tmp_path / "quiz.db"
    init_db(db_path)
    source_root = _write_demo_source(tmp_path)

    generator = AdminQuestionGenerator(
        db_path=db_path,
        provider=DemoLLMProvider(),
        created_by="test-suite",
    )
    summary = generator.run(source_root)

    assert summary["documents_processed"] == 1
    assert summary["questions_inserted"] == 2
    assert summary["questions_skipped"] == 0
    assert len(summary["invalid_segments"]) == 1

    with get_db_connection(db_path) as conn:
        question_types = {
            row["question_type"]
            for row in conn.execute("SELECT question_type FROM question_items").fetchall()
        }
        run_row = conn.execute(
            "SELECT status, notes FROM generation_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()

    assert question_types == {"multiple_choice_single", "free_text"}
    assert run_row["status"] == "partial"
    notes = json.loads(run_row["notes"])
    assert notes["questions_inserted"] == 2
    assert notes["invalid_segments"][0]["segment_public_id"].endswith(":002")


def test_repeated_runs_are_idempotent_for_identical_output(tmp_path):
    db_path = tmp_path / "quiz.db"
    init_db(db_path)
    source_root = _write_demo_source(tmp_path)

    generator = AdminQuestionGenerator(
        db_path=db_path,
        provider=DemoLLMProvider(),
        created_by="test-suite",
    )

    first_summary = generator.run(source_root)
    second_summary = generator.run(source_root)

    assert first_summary["questions_inserted"] == 2
    assert second_summary["questions_inserted"] == 0
    assert second_summary["questions_skipped"] == 2

    with get_db_connection(db_path) as conn:
        question_count = conn.execute("SELECT COUNT(*) FROM question_items").fetchone()[0]
        active_count = conn.execute("SELECT COUNT(*) FROM question_items WHERE is_active = 1").fetchone()[0]

    assert question_count == 2
    assert active_count == 2


def test_changed_output_creates_new_revision_and_supersedes_previous_one(tmp_path):
    db_path = tmp_path / "quiz.db"
    init_db(db_path)

    source_root = tmp_path / "source-material"
    book_dir = source_root / "demo-buch"
    book_dir.mkdir(parents=True)
    (book_dir / "demo-kapitel.md").write_text(
        """---
schema_version: 1
book_slug: demo-buch
book_title: Demo Buch
book_order: 1
chapter_slug: demo-kapitel
chapter_title: Demo Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Demo Kapitel

## Einziger Abschnitt

Ein Abschnitt fuer einen Revisionslauf.
""",
        encoding="utf-8",
    )

    valid_response_v1 = json.dumps(
        {
            "questions": [
                {
                    "question_type": "multiple_choice_single",
                    "prompt_md": "Frage V1",
                    "prompt_text": "Frage V1",
                    "source_excerpt_md": "Ein Abschnitt fuer einen Revisionslauf.",
                    "difficulty": "easy",
                    "points_max": 1,
                    "options": [
                        {"option_key": "A", "option_text": "A1", "is_correct": False},
                        {"option_key": "B", "option_text": "B1", "is_correct": True},
                        {"option_key": "C", "option_text": "C1", "is_correct": False},
                        {"option_key": "D", "option_text": "D1", "is_correct": False},
                    ],
                }
            ]
        }
    )
    valid_response_v2 = json.dumps(
        {
            "questions": [
                {
                    "question_type": "multiple_choice_single",
                    "prompt_md": "Frage V2",
                    "prompt_text": "Frage V2",
                    "source_excerpt_md": "Ein Abschnitt fuer einen Revisionslauf.",
                    "difficulty": "medium",
                    "points_max": 1,
                    "options": [
                        {"option_key": "A", "option_text": "A2", "is_correct": False},
                        {"option_key": "B", "option_text": "B2", "is_correct": True},
                        {"option_key": "C", "option_text": "C2", "is_correct": False},
                        {"option_key": "D", "option_text": "D2", "is_correct": False},
                    ],
                }
            ]
        }
    )

    generator_v1 = AdminQuestionGenerator(
        db_path=db_path,
        provider=ScriptedProvider([valid_response_v1]),
        created_by="test-suite",
    )
    generator_v2 = AdminQuestionGenerator(
        db_path=db_path,
        provider=ScriptedProvider([valid_response_v2]),
        created_by="test-suite",
    )

    summary_v1 = generator_v1.run(source_root)
    summary_v2 = generator_v2.run(source_root)

    assert summary_v1["questions_inserted"] == 1
    assert summary_v2["questions_inserted"] == 1
    assert summary_v2["questions_revised"] == 1

    with get_db_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT revision_no, review_status, is_active, prompt_text
            FROM question_items
            ORDER BY revision_no
            """
        ).fetchall()

    assert len(rows) == 2
    assert rows[0]["revision_no"] == 1
    assert rows[0]["review_status"] == "superseded"
    assert rows[0]["is_active"] == 0
    assert rows[1]["revision_no"] == 2
    assert rows[1]["review_status"] == "pending"
    assert rows[1]["is_active"] == 1
    assert rows[1]["prompt_text"] == "Frage V2"


def test_removed_questions_are_superseded_on_followup_run(tmp_path):
    db_path = tmp_path / "quiz.db"
    init_db(db_path)

    source_root = tmp_path / "source-material"
    book_dir = source_root / "demo-buch"
    book_dir.mkdir(parents=True)
    (book_dir / "demo-kapitel.md").write_text(
        """---
schema_version: 1
book_slug: demo-buch
book_title: Demo Buch
book_order: 1
chapter_slug: demo-kapitel
chapter_title: Demo Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Demo Kapitel

## Einziger Abschnitt

Ein Abschnitt fuer einen Revisionslauf.
""",
        encoding="utf-8",
    )

    response_with_two_questions = json.dumps(
        {
            "questions": [
                {
                    "question_type": "multiple_choice_single",
                    "prompt_md": "Frage V1",
                    "prompt_text": "Frage V1",
                    "source_excerpt_md": "Ein Abschnitt fuer einen Revisionslauf.",
                    "difficulty": "easy",
                    "points_max": 1,
                    "options": [
                        {"option_key": "A", "option_text": "A1", "is_correct": False},
                        {"option_key": "B", "option_text": "B1", "is_correct": True},
                        {"option_key": "C", "option_text": "C1", "is_correct": False},
                        {"option_key": "D", "option_text": "D1", "is_correct": False},
                    ],
                },
                {
                    "question_type": "free_text",
                    "prompt_md": "Frage V2",
                    "prompt_text": "Frage V2",
                    "source_excerpt_md": "Ein Abschnitt fuer einen Revisionslauf.",
                    "difficulty": "medium",
                    "points_max": 1,
                    "reference_answers": [
                        {"answer_text": "Antwort V2", "match_mode": "exact_ci", "normalized_answer": "antwort v2"}
                    ],
                },
            ]
        }
    )
    response_with_one_question = json.dumps(
        {
            "questions": [
                {
                    "question_type": "multiple_choice_single",
                    "prompt_md": "Frage V1",
                    "prompt_text": "Frage V1",
                    "source_excerpt_md": "Ein Abschnitt fuer einen Revisionslauf.",
                    "difficulty": "easy",
                    "points_max": 1,
                    "options": [
                        {"option_key": "A", "option_text": "A1", "is_correct": False},
                        {"option_key": "B", "option_text": "B1", "is_correct": True},
                        {"option_key": "C", "option_text": "C1", "is_correct": False},
                        {"option_key": "D", "option_text": "D1", "is_correct": False},
                    ],
                }
            ]
        }
    )

    generator_v1 = AdminQuestionGenerator(
        db_path=db_path,
        provider=ScriptedProvider([response_with_two_questions]),
        created_by="test-suite",
    )
    generator_v2 = AdminQuestionGenerator(
        db_path=db_path,
        provider=ScriptedProvider([response_with_one_question]),
        created_by="test-suite",
    )

    summary_v1 = generator_v1.run(source_root)
    summary_v2 = generator_v2.run(source_root)

    assert summary_v1["questions_inserted"] == 2
    assert summary_v2["questions_inserted"] == 0
    assert summary_v2["questions_skipped"] == 1
    assert summary_v2["questions_superseded"] == 1

    with get_db_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT question_key, review_status, is_active
            FROM question_items
            ORDER BY question_key, revision_no
            """
        ).fetchall()

    assert len(rows) == 2
    assert rows[0]["question_key"].endswith(":q01")
    assert rows[0]["review_status"] == "pending"
    assert rows[0]["is_active"] == 1
    assert rows[1]["question_key"].endswith(":q02")
    assert rows[1]["review_status"] == "superseded"
    assert rows[1]["is_active"] == 0
