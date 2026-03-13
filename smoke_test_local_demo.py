from __future__ import annotations

import argparse
import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

import api_main
from admin_generate_questions import AdminQuestionGenerator, DEFAULT_SOURCE_MATERIAL, DemoLLMProvider
from persistence import get_db_connection


DEFAULT_QUESTION_COUNT = 5


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def approve_pending_questions(db_path: Path, reviewer_id: str) -> int:
    reviewed_at = utc_now()
    with get_db_connection(db_path) as conn:
        pending_rows = conn.execute(
            """
            SELECT id
            FROM question_items
            WHERE review_status = 'pending' AND is_active = 1
            ORDER BY id
            """
        ).fetchall()

        for row in pending_rows:
            conn.execute(
                """
                UPDATE question_items
                SET review_status = 'approved', reviewed_by = ?, reviewed_at = ?, review_notes = ?, updated_at = ?
                WHERE id = ?
                """,
                (reviewer_id, reviewed_at, "Local demo approval for WI-012 smoke test.", reviewed_at, row["id"]),
            )
            conn.execute(
                """
                INSERT INTO question_review_events (question_id, review_status, reviewer_id, notes, created_at)
                VALUES (?, 'approved', ?, ?, ?)
                """,
                (row["id"], reviewer_id, "Local demo approval for WI-012 smoke test.", reviewed_at),
            )

    return len(pending_rows)


def build_submission_answers(db_path: Path, quiz_payload: dict[str, Any]) -> list[dict[str, str]]:
    answers: list[dict[str, str]] = []
    with get_db_connection(db_path) as conn:
        for item in quiz_payload["items"]:
            question_row = conn.execute(
                "SELECT id, question_type FROM question_items WHERE public_id = ?",
                (item["question_id"],),
            ).fetchone()
            if question_row is None:
                raise RuntimeError(f"Question missing in DB: {item['question_id']}")

            if question_row["question_type"] == "multiple_choice_single":
                option_row = conn.execute(
                    """
                    SELECT public_id
                    FROM question_options
                    WHERE question_id = ? AND is_correct = 1
                    """,
                    (question_row["id"],),
                ).fetchone()
                if option_row is None:
                    raise RuntimeError(f"Correct option missing for question: {item['question_id']}")
                answers.append(
                    {
                        "item_id": item["item_id"],
                        "question_id": item["question_id"],
                        "selected_option_id": option_row["public_id"],
                    }
                )
                continue

            answer_row = conn.execute(
                """
                SELECT answer_text
                FROM reference_answers
                WHERE question_id = ?
                ORDER BY answer_rank
                LIMIT 1
                """,
                (question_row["id"],),
            ).fetchone()
            if answer_row is None:
                raise RuntimeError(f"Reference answer missing for question: {item['question_id']}")
            answers.append(
                {
                    "item_id": item["item_id"],
                    "question_id": item["question_id"],
                    "free_text_answer": answer_row["answer_text"],
                }
            )

    return answers


def run_smoke_test(db_path: Path, source_material_path: Path, question_count: int) -> dict[str, Any]:
    generator = AdminQuestionGenerator(
        db_path=db_path,
        provider=DemoLLMProvider(),
        created_by="wi-012-smoke",
    )
    generation_summary = generator.run(source_material_path)
    approved_count = approve_pending_questions(db_path, reviewer_id="wi-012-smoke")

    api_main.DB_PATH = db_path
    client = TestClient(api_main.app)

    frontend_response = client.get("/")
    if frontend_response.status_code != 200:
        raise RuntimeError(f"Frontend shell failed with status {frontend_response.status_code}")

    catalog_response = client.get("/api/v1/catalog")
    if catalog_response.status_code != 200:
        raise RuntimeError(f"Catalog failed with status {catalog_response.status_code}")
    catalog_payload = catalog_response.json()
    books = catalog_payload.get("books", [])
    if not books or not books[0]["chapters"]:
        raise RuntimeError("Catalog contains no demo chapters after local approval step.")

    chapter = books[0]["chapters"][0]
    chapter_id = chapter["chapter_id"]
    effective_question_count = min(question_count, int(chapter["available_question_count"]))
    if effective_question_count < 1:
        raise RuntimeError(f"Chapter has no available questions after approval: {chapter_id}")

    quiz_response = client.post(
        "/api/v1/quizzes",
        json={"chapter_id": chapter_id, "question_count": effective_question_count},
    )
    if quiz_response.status_code != 200:
        raise RuntimeError(f"Quiz creation failed with status {quiz_response.status_code}: {quiz_response.text}")
    quiz_payload = quiz_response.json()

    answers = build_submission_answers(db_path, quiz_payload)
    submit_response = client.post(
        f"/api/v1/quizzes/{quiz_payload['quiz_id']}/submit",
        json={"answers": answers},
    )
    if submit_response.status_code != 200:
        raise RuntimeError(f"Quiz submission failed with status {submit_response.status_code}: {submit_response.text}")
    result_payload = submit_response.json()

    if result_payload["score_awarded"] != result_payload["score_max"]:
        raise RuntimeError("Smoke test expected a perfect score for deterministic demo answers.")

    return {
        "db_path": str(db_path),
        "source_material_path": str(source_material_path),
        "documents_processed": generation_summary["documents_processed"],
        "questions_inserted": generation_summary["questions_inserted"],
        "questions_approved_for_demo": approved_count,
        "catalog_books": len(books),
        "chapter_id": chapter_id,
        "quiz_id": quiz_payload["quiz_id"],
        "requested_question_count": question_count,
        "quiz_question_count": quiz_payload["question_count"],
        "score_awarded": result_payload["score_awarded"],
        "score_max": result_payload["score_max"],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local end-to-end smoke test for the ReligiQuiz demo flow.")
    parser.add_argument("--db-path", default=None, help="Optional target SQLite path. Defaults to a temp file.")
    parser.add_argument(
        "--source-material-path",
        default=str(DEFAULT_SOURCE_MATERIAL),
        help="Source directory with demo markdown files.",
    )
    parser.add_argument(
        "--question-count",
        type=int,
        default=DEFAULT_QUESTION_COUNT,
        help="Number of questions to request for the quiz session.",
    )
    parser.add_argument(
        "--keep-db",
        action="store_true",
        help="Keep the generated SQLite DB on disk even when a temp file is used.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    source_material_path = Path(args.source_material_path)

    if args.db_path:
        db_path = Path(args.db_path)
        if db_path.exists():
            parser.error(f"DB path already exists: {db_path}")
        summary = run_smoke_test(db_path, source_material_path, args.question_count)
        print(json.dumps(summary, ensure_ascii=True, indent=2, sort_keys=True))
        return 0

    with tempfile.TemporaryDirectory(prefix="religiquiz-smoke-") as tmp_dir:
        db_path = Path(tmp_dir) / "quiz-demo.sqlite3"
        summary = run_smoke_test(db_path, source_material_path, args.question_count)
        print(json.dumps(summary, ensure_ascii=True, indent=2, sort_keys=True))
        if args.keep_db:
            target_path = Path.cwd() / "quiz-demo.sqlite3"
            if target_path.exists():
                parser.error(f"Cannot keep DB because target already exists: {target_path}")
            db_path.replace(target_path)
            print(json.dumps({"kept_db_path": str(target_path)}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
