"""
Tests for the FastAPI Runtime API.

Covers:
- Catalog endpoint (GET /api/v1/catalog)
- Quiz creation endpoint (POST /api/v1/quizzes)
- Quiz submission endpoint (POST /api/v1/quizzes/{quiz_id}/submit)
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Set test DB path before importing api_main
os.environ["QUIZ_DB_PATH"] = ":memory:"

from admin_generate_questions import DEFAULT_DB_PATH as ADMIN_DEFAULT_DB_PATH
from api_main import app, DEFAULT_DB_PATH, SCHEMA_VERSION
from persistence import QuizWriteLayer, get_db_connection, init_db

client = TestClient(app)


MC_CORRECT_KEYS = {
    "question:test:001": "A",
    "question:test:002": "B",
    "question:test:003": "C",
    "question:test:004": "D",
}


def build_valid_submission_answers(quiz: dict) -> list[dict[str, str]]:
    answers: list[dict[str, str]] = []
    for item in quiz["items"]:
        if item["question_type"] == "multiple_choice_single":
            correct_key = MC_CORRECT_KEYS[item["question_id"]]
            option_id = next(
                option["option_id"]
                for option in item["options"]
                if option["option_key"] == correct_key
            )
            answers.append(
                {
                    "item_id": item["item_id"],
                    "question_id": item["question_id"],
                    "selected_option_id": option_id,
                }
            )
        else:
            answers.append(
                {
                    "item_id": item["item_id"],
                    "question_id": item["question_id"],
                    "free_text_answer": "Abram vertraut auf Gottes Zusage.",
                }
            )
    return answers


def test_frontend_shell_is_served() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "ReligiQuiz" in response.text


def test_frontend_static_asset_is_served() -> None:
    response = client.get("/static/styles.css")

    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]
    assert "--bg:" in response.text


def test_frontend_implements_full_quiz_flow_with_api_integration() -> None:
    """WI-011: Frontend implements full quiz flow with API integration."""
    response = client.get("/static/app.js")

    assert response.status_code == 200
    # Quiz start API call must be present
    assert 'fetch("/api/v1/quizzes"' in response.text
    # Quiz submission API call must be present
    assert 'fetch(`/api/v1/quizzes/${quizState.quizId}/submit`' in response.text
    # Quiz state management must be present
    assert "quizState" in response.text
    assert "currentIndex" in response.text
    # Results display must be implemented
    assert "showResults" in response.text
    assert "score_awarded" in response.text


def seed_runtime_db(db_path: Path) -> None:
    """Populate a runtime test database with approved and non-approved questions."""
    init_db(db_path)
    write_layer = QuizWriteLayer(db_path)

    with write_layer.transaction() as conn:
        book_id = write_layer.save_book(
            conn=conn,
            public_id="book:test-book",
            book_slug="test-book",
            title="Test Book",
            sort_order=1,
            language="de",
            created_at="2026-03-10T10:00:00Z",
            updated_at="2026-03-10T10:00:00Z",
        )
        chapter_id = write_layer.save_chapter(
            conn=conn,
            public_id="chapter:test-book:test-chapter",
            book_id=book_id,
            chapter_slug="test-chapter",
            title="Test Chapter",
            sort_order=1,
            summary="A test chapter for unit tests",
            source_version="2026-03-10",
            source_path="source-material/test-book/test-chapter.md",
            source_checksum_sha256="abc123",
            is_active=1,
            created_at="2026-03-10T10:00:00Z",
            updated_at="2026-03-10T10:00:00Z",
        )
        source_doc_id = write_layer.save_source_document(
            conn=conn,
            chapter_id=chapter_id,
            public_id="source:test-book:test-chapter",
            schema_version=1,
            source_version="2026-03-10",
            source_path="source-material/test-book/test-chapter.md",
            source_checksum_sha256="abc123",
            raw_markdown="# Test\n\nContent",
            normalized_text="Test Content",
            imported_at="2026-03-10T10:00:00Z",
        )
        gen_run_id = write_layer.save_generation_run(
            conn=conn,
            public_id="genrun:001",
            source_document_id=source_doc_id,
            llm_provider="test",
            llm_model="test-model",
            prompt_version="1.0",
            source_checksum_sha256="abc123",
            status="succeeded",
            created_by="test",
            started_at="2026-03-10T10:00:00Z",
            finished_at="2026-03-10T10:01:00Z",
        )
        segment_id = write_layer.save_source_segment(
            conn=conn,
            source_document_id=source_doc_id,
            public_id="segment:test-book:test-chapter:001",
            order_index=1,
            heading_level=2,
            heading_path="Test > Section",
            segment_role="section",
            markdown_fragment="Test content",
            plain_text="Test content",
            char_count=12,
        )

        for i, correct_key in enumerate(["A", "B", "C", "D"], start=1):
            question_id = write_layer.save_question_item(
                conn=conn,
                public_id=f"question:test:{i:03d}",
                question_key=f"test-q{i}",
                revision_no=1,
                chapter_id=chapter_id,
                generation_run_id=gen_run_id,
                source_document_id=source_doc_id,
                source_segment_id=segment_id,
                question_type="multiple_choice_single",
                prompt_md=f"Test question {i}?",
                prompt_text=f"Test question {i}?",
                source_excerpt_md="Test content",
                explanation_md=None,
                difficulty="medium",
                points_max=1,
                review_status="approved",
                reviewed_by="test",
                reviewed_at="2026-03-10T10:00:00Z",
                review_notes=None,
                is_active=1,
                created_at="2026-03-10T10:00:00Z",
                updated_at="2026-03-10T10:00:00Z",
            )

            for display_order, option_key in enumerate(["A", "B", "C", "D"], start=1):
                write_layer.save_question_option(
                    conn=conn,
                    public_id=f"option:test:{i:03d}:{option_key}",
                    question_id=question_id,
                    option_key=option_key,
                    option_text=f"Option {option_key}",
                    is_correct=1 if option_key == correct_key else 0,
                    display_order=display_order,
                    feedback_md=None,
                )

        write_layer.save_question_bundle(
            conn=conn,
            question_item={
                "public_id": "question:test:005",
                "question_key": "test-q5",
                "revision_no": 1,
                "chapter_id": chapter_id,
                "generation_run_id": gen_run_id,
                "source_document_id": source_doc_id,
                "source_segment_id": segment_id,
                "question_type": "free_text",
                "prompt_md": "Was ist der zentrale Gedanke der Berufung Abrams?",
                "prompt_text": "Was ist der zentrale Gedanke der Berufung Abrams?",
                "source_excerpt_md": "Abram vertraut auf Gottes Zusage.",
                "explanation_md": None,
                "difficulty": "medium",
                "points_max": 1,
                "review_status": "approved",
                "reviewed_by": "test",
                "reviewed_at": "2026-03-10T10:00:00Z",
                "review_notes": None,
                "is_active": 1,
                "created_at": "2026-03-10T10:00:00Z",
                "updated_at": "2026-03-10T10:00:00Z",
            },
            reference_answers=[
                {
                    "public_id": "refanswer:test:005:001",
                    "answer_rank": 1,
                    "answer_text": "Abram bricht auf, weil er Gottes Zusage vertraut.",
                    "normalized_answer": None,
                    "match_mode": "keyword_set",
                    "min_keyword_hits": 2,
                    "feedback_md": "Richtig. Die Antwort trifft Vertrauen und Zusage.",
                    "keywords": [
                        {
                            "keyword": "vertraut",
                            "normalized_keyword": "vertraut",
                            "is_required": 1,
                            "keyword_order": 1,
                        },
                        {
                            "keyword": "zusage",
                            "normalized_keyword": "zusage",
                            "is_required": 1,
                            "keyword_order": 2,
                        },
                    ],
                }
            ],
        )

        write_layer.save_question_item(
            conn=conn,
            public_id="question:test:pending",
            question_key="test-pending",
            revision_no=1,
            chapter_id=chapter_id,
            generation_run_id=gen_run_id,
            source_document_id=source_doc_id,
            source_segment_id=segment_id,
            question_type="multiple_choice_single",
            prompt_md="Pending question?",
            prompt_text="Pending question?",
            source_excerpt_md="Test content",
            explanation_md=None,
            difficulty="easy",
            points_max=1,
            review_status="pending",
            reviewed_by=None,
            reviewed_at=None,
            review_notes=None,
            is_active=1,
            created_at="2026-03-10T10:00:00Z",
            updated_at="2026-03-10T10:00:00Z",
        )
        write_layer.save_question_item(
            conn=conn,
            public_id="question:test:inactive",
            question_key="test-inactive",
            revision_no=1,
            chapter_id=chapter_id,
            generation_run_id=gen_run_id,
            source_document_id=source_doc_id,
            source_segment_id=segment_id,
            question_type="multiple_choice_single",
            prompt_md="Inactive question?",
            prompt_text="Inactive question?",
            source_excerpt_md="Test content",
            explanation_md=None,
            difficulty="hard",
            points_max=1,
            review_status="approved",
            reviewed_by="test",
            reviewed_at="2026-03-10T10:00:00Z",
            review_notes=None,
            is_active=0,
            created_at="2026-03-10T10:00:00Z",
            updated_at="2026-03-10T10:00:00Z",
        )


@pytest.fixture
def test_db_path(tmp_path: Path) -> Path:
    return tmp_path / "test_quiz.db"


@pytest.fixture
def populated_db(test_db_path: Path) -> Path:
    seed_runtime_db(test_db_path)
    return test_db_path


@pytest.fixture
def started_quiz(monkeypatch: pytest.MonkeyPatch, populated_db: Path) -> tuple[Path, dict]:
    monkeypatch.setattr("api_main.DB_PATH", populated_db)
    response = client.post(
        "/api/v1/quizzes",
        json={"chapter_id": "chapter:test-book:test-chapter", "question_count": 5},
    )
    assert response.status_code == 200
    return populated_db, response.json()


class TestCatalogEndpoint:
    def test_catalog_success(self, monkeypatch: pytest.MonkeyPatch, populated_db: Path) -> None:
        monkeypatch.setattr("api_main.DB_PATH", populated_db)

        response = client.get("/api/v1/catalog")

        assert response.status_code == 200
        data = response.json()
        assert data["schema_version"] == SCHEMA_VERSION
        assert len(data["books"]) == 1
        book = data["books"][0]
        assert book["book_id"] == "book:test-book"
        assert book["available_chapter_count"] == 1
        assert book["available_question_count"] == 5
        assert len(book["chapters"]) == 1
        chapter = book["chapters"][0]
        assert chapter["chapter_id"] == "chapter:test-book:test-chapter"
        assert chapter["available_question_count"] == 5

    def test_catalog_empty_database(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        empty_db = tmp_path / "empty.db"
        init_db(empty_db)
        monkeypatch.setattr("api_main.DB_PATH", empty_db)

        response = client.get("/api/v1/catalog")

        assert response.status_code == 200
        assert response.json()["books"] == []


class TestQuizCreationEndpoint:
    def test_create_quiz_success(self, monkeypatch: pytest.MonkeyPatch, populated_db: Path) -> None:
        monkeypatch.setattr("api_main.DB_PATH", populated_db)

        response = client.post(
            "/api/v1/quizzes",
            json={"chapter_id": "chapter:test-book:test-chapter", "question_count": 5},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["quiz_id"].startswith("quiz:")
        assert data["question_count"] == 5
        assert len(data["items"]) == 5
        assert all(item["item_id"].startswith("quizitem:") for item in data["items"])
        assert {item["question_type"] for item in data["items"]} == {
            "multiple_choice_single",
            "free_text",
        }
        for item in data["items"]:
            if item["question_type"] == "multiple_choice_single":
                assert len(item["options"]) == 4
            else:
                assert item["options"] == []

    def test_create_quiz_chapter_not_found(self, monkeypatch: pytest.MonkeyPatch, populated_db: Path) -> None:
        monkeypatch.setattr("api_main.DB_PATH", populated_db)

        response = client.post(
            "/api/v1/quizzes",
            json={"chapter_id": "chapter:nonexistent:chapter", "question_count": 5},
        )

        assert response.status_code == 404
        assert "Chapter not found" in response.json()["detail"]

    def test_create_quiz_too_many_questions_requested(
        self, monkeypatch: pytest.MonkeyPatch, populated_db: Path
    ) -> None:
        monkeypatch.setattr("api_main.DB_PATH", populated_db)

        response = client.post(
            "/api/v1/quizzes",
            json={"chapter_id": "chapter:test-book:test-chapter", "question_count": 100},
        )

        assert response.status_code == 422
        assert "Requested 100 questions but only 5 available" in response.json()["detail"]


class TestQuizSubmissionEndpoint:
    def test_submit_quiz_success_for_multiple_choice_and_free_text(
        self, monkeypatch: pytest.MonkeyPatch, started_quiz: tuple[Path, dict]
    ) -> None:
        db_path, quiz = started_quiz
        monkeypatch.setattr("api_main.DB_PATH", db_path)

        answers = build_valid_submission_answers(quiz)

        response = client.post(
            f"/api/v1/quizzes/{quiz['quiz_id']}/submit",
            json={"answers": answers},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["quiz_id"] == quiz["quiz_id"]
        assert data["status"] == "evaluated"
        assert data["score_awarded"] == 5
        assert data["score_max"] == 5
        assert len(data["items"]) == 5

        free_text_item = next(item for item in data["items"] if item["question_type"] == "free_text")
        assert free_text_item["is_correct"] is True
        assert free_text_item["match_mode"] == "keyword_set"
        assert free_text_item["accepted_answer_examples"] == [
            "Abram bricht auf, weil er Gottes Zusage vertraut."
        ]
        assert "Vertrauen und Zusage" in free_text_item["feedback"]

        mc_item = next(item for item in data["items"] if item["question_type"] == "multiple_choice_single")
        assert mc_item["is_correct"] is True
        assert mc_item["correct_option_id"].startswith("option:")
        assert mc_item["correct_option_key"] in {"A", "B", "C", "D"}
        assert mc_item["correct_option_text"].startswith("Option ")

        with get_db_connection(db_path) as conn:
            session_row = conn.execute(
                "SELECT status, score_awarded, score_max FROM quiz_sessions WHERE public_id = ?",
                (quiz["quiz_id"],),
            ).fetchone()
            answer_count = conn.execute("SELECT COUNT(*) AS count FROM quiz_session_answers").fetchone()["count"]

        assert session_row["status"] == "evaluated"
        assert session_row["score_awarded"] == 5
        assert session_row["score_max"] == 5
        assert answer_count == 5

    def test_submit_quiz_rejects_invalid_option(
        self, monkeypatch: pytest.MonkeyPatch, started_quiz: tuple[Path, dict]
    ) -> None:
        db_path, quiz = started_quiz
        monkeypatch.setattr("api_main.DB_PATH", db_path)

        mc_item = next(item for item in quiz["items"] if item["question_type"] == "multiple_choice_single")
        answers = build_valid_submission_answers(quiz)
        for answer in answers:
            if answer["item_id"] == mc_item["item_id"]:
                answer["selected_option_id"] = "option:does-not-exist"
                break
        response = client.post(
            f"/api/v1/quizzes/{quiz['quiz_id']}/submit",
            json={"answers": answers},
        )

        assert response.status_code == 422
        assert "selected_option_id is invalid" in response.json()["detail"]

    def test_submit_quiz_rejects_incomplete_submission_without_finalizing_session(
        self, monkeypatch: pytest.MonkeyPatch, started_quiz: tuple[Path, dict]
    ) -> None:
        db_path, quiz = started_quiz
        monkeypatch.setattr("api_main.DB_PATH", db_path)

        first_item = quiz["items"][0]
        payload_answer = {
            "item_id": first_item["item_id"],
            "question_id": first_item["question_id"],
            "free_text_answer": "Teilantwort",
        }
        if first_item["question_type"] == "multiple_choice_single":
            payload_answer = {
                "item_id": first_item["item_id"],
                "question_id": first_item["question_id"],
                "selected_option_id": first_item["options"][0]["option_id"],
            }
        payload = {"answers": [payload_answer]}

        response = client.post(
            f"/api/v1/quizzes/{quiz['quiz_id']}/submit",
            json=payload,
        )

        assert response.status_code == 422
        assert "Missing item_ids" in response.json()["detail"]

        with get_db_connection(db_path) as conn:
            session_row = conn.execute(
                "SELECT status, score_awarded, score_max, submitted_at FROM quiz_sessions WHERE public_id = ?",
                (quiz["quiz_id"],),
            ).fetchone()
            answer_count = conn.execute("SELECT COUNT(*) AS count FROM quiz_session_answers").fetchone()["count"]

        assert session_row["status"] == "started"
        assert session_row["score_awarded"] is None
        assert session_row["score_max"] is None
        assert session_row["submitted_at"] is None
        assert answer_count == 0

    def test_submit_quiz_rejects_second_submission(
        self, monkeypatch: pytest.MonkeyPatch, started_quiz: tuple[Path, dict]
    ) -> None:
        db_path, quiz = started_quiz
        monkeypatch.setattr("api_main.DB_PATH", db_path)

        first_response = client.post(
            f"/api/v1/quizzes/{quiz['quiz_id']}/submit",
            json={"answers": build_valid_submission_answers(quiz)},
        )
        assert first_response.status_code == 200

        second_response = client.post(
            f"/api/v1/quizzes/{quiz['quiz_id']}/submit",
            json={"answers": []},
        )

        assert second_response.status_code == 409
        assert "already finalized" in second_response.json()["detail"]


class TestHealthEndpoint:
    def test_health_check(self) -> None:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


def test_runtime_and_admin_share_same_default_db_path() -> None:
    assert DEFAULT_DB_PATH == ADMIN_DEFAULT_DB_PATH
