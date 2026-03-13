from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from persistence import (
    PersistenceValidationError,
    QuizWriteLayer,
    get_db_connection,
    init_db,
)


@pytest.fixture
def temp_db(tmp_path):
    db_path = tmp_path / "test.db"
    schema_path = Path(__file__).parent / "schema.sql"
    init_db(db_path, schema_path)
    return db_path


@pytest.fixture
def writer(temp_db):
    return QuizWriteLayer(temp_db)


def _seed_generation_context(writer: QuizWriteLayer) -> dict[str, int]:
    with writer.transaction() as conn:
        book_id = writer.save_book(
            conn=conn,
            public_id="book:religionsbuch-5",
            book_slug="religionsbuch-5",
            title="Religionsbuch 5",
            sort_order=10,
            language="de",
            created_at="2026-03-10T12:00:00Z",
            updated_at="2026-03-10T12:00:00Z",
        )
        chapter_id = writer.save_chapter(
            conn=conn,
            public_id="chapter:religionsbuch-5:abraham-und-vertrauen",
            book_id=book_id,
            chapter_slug="abraham-und-vertrauen",
            title="Abraham und Vertrauen",
            sort_order=20,
            source_version="2026-03-10",
            source_path="source-material/religionsbuch-5/abraham-und-vertrauen.md",
            source_checksum_sha256="a" * 64,
            created_at="2026-03-10T12:00:00Z",
            updated_at="2026-03-10T12:00:00Z",
        )
        source_document_id = writer.save_source_document(
            conn=conn,
            chapter_id=chapter_id,
            public_id="source:religionsbuch-5:abraham-und-vertrauen",
            schema_version=1,
            source_version="2026-03-10",
            source_path="source-material/religionsbuch-5/abraham-und-vertrauen.md",
            source_checksum_sha256="a" * 64,
            raw_markdown="# Abraham und Vertrauen",
            normalized_text="Abram verlaesst seine Heimat.",
            imported_at="2026-03-10T12:00:00Z",
        )
        source_segment_id = writer.save_source_segment(
            conn=conn,
            source_document_id=source_document_id,
            public_id="segment:religionsbuch-5:abraham-und-vertrauen:001",
            order_index=1,
            heading_level=2,
            heading_path="Abraham und Vertrauen > Die Berufung Abrams",
            segment_role="section",
            markdown_fragment="Abram verlaesst seine Heimat.",
            plain_text="Abram verlaesst seine Heimat.",
            char_count=28,
        )
        generation_run_id = writer.save_generation_run(
            conn=conn,
            public_id="genrun:001",
            source_document_id=source_document_id,
            llm_provider="mock",
            llm_model="test-model",
            prompt_version="v1",
            source_checksum_sha256="a" * 64,
            status="succeeded",
            created_by="tester",
            started_at="2026-03-10T12:00:00Z",
            finished_at="2026-03-10T12:01:00Z",
            notes="ok",
        )
    return {
        "chapter_id": chapter_id,
        "source_document_id": source_document_id,
        "source_segment_id": source_segment_id,
        "generation_run_id": generation_run_id,
    }


def test_init_db_is_reproducible(temp_db):
    init_db(temp_db)
    with get_db_connection(temp_db) as conn:
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = {row["name"] for row in cursor.fetchall()}

    expected_tables = {
        "books",
        "chapters",
        "source_documents",
        "source_segments",
        "generation_runs",
        "question_items",
        "question_options",
        "reference_answers",
        "reference_answer_keywords",
        "question_review_events",
        "quiz_sessions",
        "quiz_session_items",
        "quiz_session_answers",
    }
    assert expected_tables.issubset(tables)


def test_schema_rejects_invalid_question_type(writer, temp_db):
    ctx = _seed_generation_context(writer)
    with pytest.raises(sqlite3.IntegrityError):
        writer.save_question_item(
            public_id="question:001",
            question_key="q-1",
            revision_no=1,
            chapter_id=ctx["chapter_id"],
            generation_run_id=ctx["generation_run_id"],
            source_document_id=ctx["source_document_id"],
            source_segment_id=ctx["source_segment_id"],
            question_type="multiple_choice",
            prompt_md="Frage?",
            prompt_text="Frage?",
            source_excerpt_md="Text",
            explanation_md="Erklaerung",
            difficulty="easy",
            points_max=1,
            review_status="pending",
            is_active=1,
            created_at="2026-03-10T12:00:00Z",
            updated_at="2026-03-10T12:00:00Z",
        )


def test_save_question_bundle_persists_multiple_choice_consistently(writer, temp_db):
    ctx = _seed_generation_context(writer)
    result = writer.save_question_bundle(
        {
            "public_id": "question:mc-001",
            "question_key": "q-mc-1",
            "revision_no": 1,
            "chapter_id": ctx["chapter_id"],
            "generation_run_id": ctx["generation_run_id"],
            "source_document_id": ctx["source_document_id"],
            "source_segment_id": ctx["source_segment_id"],
            "question_type": "multiple_choice_single",
            "prompt_md": "Warum verlaesst Abram seine Heimat?",
            "prompt_text": "Warum verlaesst Abram seine Heimat?",
            "source_excerpt_md": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
            "explanation_md": "Weil die Zusage im Vordergrund steht.",
            "difficulty": "easy",
            "points_max": 1,
            "review_status": "pending",
            "is_active": 1,
            "created_at": "2026-03-10T12:00:00Z",
            "updated_at": "2026-03-10T12:00:00Z",
        },
        options=[
            {"public_id": "option:1", "option_key": "A", "option_text": "Hungersnot", "is_correct": 0, "display_order": 1, "feedback_md": None},
            {"public_id": "option:2", "option_key": "B", "option_text": "Gottes Zusage", "is_correct": 1, "display_order": 2, "feedback_md": None},
            {"public_id": "option:3", "option_key": "C", "option_text": "Befehl des Koenigs", "is_correct": 0, "display_order": 3, "feedback_md": None},
            {"public_id": "option:4", "option_key": "D", "option_text": "Stadtgruendung", "is_correct": 0, "display_order": 4, "feedback_md": None},
        ],
    )

    with get_db_connection(temp_db) as conn:
        question_count = conn.execute("SELECT COUNT(*) FROM question_items").fetchone()[0]
        option_count = conn.execute("SELECT COUNT(*) FROM question_options").fetchone()[0]

    assert result["question_id"] > 0
    assert len(result["option_ids"]) == 4
    assert question_count == 1
    assert option_count == 4


def test_save_question_bundle_rolls_back_on_invalid_multiple_choice(writer, temp_db):
    ctx = _seed_generation_context(writer)
    with pytest.raises(PersistenceValidationError, match="exactly 4 options"):
        writer.save_question_bundle(
            {
                "public_id": "question:mc-bad",
                "question_key": "q-mc-bad",
                "revision_no": 1,
                "chapter_id": ctx["chapter_id"],
                "generation_run_id": ctx["generation_run_id"],
                "source_document_id": ctx["source_document_id"],
                "source_segment_id": ctx["source_segment_id"],
                "question_type": "multiple_choice_single",
                "prompt_md": "Frage?",
                "prompt_text": "Frage?",
                "source_excerpt_md": "Text",
                "difficulty": "easy",
                "points_max": 1,
                "review_status": "pending",
                "is_active": 1,
                "created_at": "2026-03-10T12:00:00Z",
                "updated_at": "2026-03-10T12:00:00Z",
            },
            options=[
                {"public_id": "option:bad-1", "option_key": "A", "option_text": "A", "is_correct": 1, "display_order": 1, "feedback_md": None},
                {"public_id": "option:bad-2", "option_key": "B", "option_text": "B", "is_correct": 0, "display_order": 2, "feedback_md": None},
            ],
        )

    with get_db_connection(temp_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM question_items").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM question_options").fetchone()[0] == 0


def test_save_question_bundle_persists_free_text_and_keywords(writer, temp_db):
    ctx = _seed_generation_context(writer)
    result = writer.save_question_bundle(
        {
            "public_id": "question:ft-001",
            "question_key": "q-ft-1",
            "revision_no": 1,
            "chapter_id": ctx["chapter_id"],
            "generation_run_id": ctx["generation_run_id"],
            "source_document_id": ctx["source_document_id"],
            "source_segment_id": ctx["source_segment_id"],
            "question_type": "free_text",
            "prompt_md": "Nenne den Kerngedanken.",
            "prompt_text": "Nenne den Kerngedanken.",
            "source_excerpt_md": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
            "explanation_md": "Die Antwort soll Vertrauen und Zusage treffen.",
            "difficulty": "medium",
            "points_max": 1,
            "review_status": "pending",
            "is_active": 1,
            "created_at": "2026-03-10T12:00:00Z",
            "updated_at": "2026-03-10T12:00:00Z",
        },
        reference_answers=[
            {
                "public_id": "refanswer:1",
                "answer_rank": 1,
                "answer_text": "Abram vertraut auf Gottes Zusage.",
                "normalized_answer": None,
                "match_mode": "keyword_set",
                "min_keyword_hits": 2,
                "feedback_md": None,
                "keywords": [
                    {"keyword": "vertraut", "normalized_keyword": "vertraut", "is_required": 1, "keyword_order": 1},
                    {"keyword": "Zusage", "normalized_keyword": "zusage", "is_required": 1, "keyword_order": 2},
                ],
            }
        ],
    )

    with get_db_connection(temp_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM reference_answers").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM reference_answer_keywords").fetchone()[0] == 2

    assert len(result["reference_answer_ids"]) == 1
    assert len(result["keyword_ids"]) == 2


def test_foreign_key_constraint(writer):
    with pytest.raises(sqlite3.IntegrityError):
        writer.save_chapter(
            public_id="chapter:invalid",
            book_id=999,
            chapter_slug="invalid",
            title="Invalid",
            sort_order=10,
            source_version="2026-03-10",
            source_path="source/invalid.md",
            source_checksum_sha256="123",
            created_at="2026-03-10T12:00:00Z",
            updated_at="2026-03-10T12:00:00Z",
        )
