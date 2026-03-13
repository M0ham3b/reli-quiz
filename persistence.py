from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

SCHEMA_PATH = Path(__file__).parent / "schema.sql"


class PersistenceValidationError(ValueError):
    """Raised when data violates write-layer invariants before hitting SQLite."""


@contextmanager
def get_db_connection(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path, schema_path: str | Path = SCHEMA_PATH) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        with open(schema_path, "r", encoding="utf-8") as schema_file:
            conn.executescript(schema_file.read())


class QuizWriteLayer:
    def __init__(self, db_path: str | Path):
        self.db_path = db_path

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with get_db_connection(self.db_path) as conn:
            yield conn

    def insert_record(
        self,
        table_name: str,
        data: dict[str, Any],
        *,
        conn: sqlite3.Connection | None = None,
    ) -> int:
        if not data:
            raise PersistenceValidationError(f"Data cannot be empty for table {table_name}")

        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        values = list(data.values())

        if conn is not None:
            cursor = conn.execute(
                f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})",
                values,
            )
            return int(cursor.lastrowid)

        with self.transaction() as new_conn:
            cursor = new_conn.execute(
                f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})",
                values,
            )
            return int(cursor.lastrowid)

    def save_book(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("books", kwargs, conn=conn)

    def save_chapter(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("chapters", kwargs, conn=conn)

    def save_source_document(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("source_documents", kwargs, conn=conn)

    def save_source_segment(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("source_segments", kwargs, conn=conn)

    def save_generation_run(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("generation_runs", kwargs, conn=conn)

    def save_question_item(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("question_items", kwargs, conn=conn)

    def save_question_option(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("question_options", kwargs, conn=conn)

    def save_reference_answer(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("reference_answers", kwargs, conn=conn)

    def save_reference_answer_keyword(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("reference_answer_keywords", kwargs, conn=conn)

    def save_question_review_event(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("question_review_events", kwargs, conn=conn)

    def save_quiz_session(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("quiz_sessions", kwargs, conn=conn)

    def save_quiz_session_item(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("quiz_session_items", kwargs, conn=conn)

    def save_quiz_session_answer(self, *, conn: sqlite3.Connection | None = None, **kwargs: Any) -> int:
        return self.insert_record("quiz_session_answers", kwargs, conn=conn)

    def save_question_bundle(
        self,
        question_item: dict[str, Any],
        *,
        conn: sqlite3.Connection | None = None,
        options: list[dict[str, Any]] | None = None,
        reference_answers: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        question_type = question_item.get("question_type")
        options = options or []
        reference_answers = reference_answers or []

        self._validate_question_bundle(question_type, options, reference_answers)
        if conn is not None:
            return self._save_question_bundle_with_conn(
                conn,
                question_item,
                options=options,
                reference_answers=reference_answers,
            )

        with self.transaction() as new_conn:
            return self._save_question_bundle_with_conn(
                new_conn,
                question_item,
                options=options,
                reference_answers=reference_answers,
            )

    def _save_question_bundle_with_conn(
        self,
        conn: sqlite3.Connection,
        question_item: dict[str, Any],
        *,
        options: list[dict[str, Any]],
        reference_answers: list[dict[str, Any]],
    ) -> dict[str, Any]:
        question_id = self.save_question_item(conn=conn, **question_item)
        option_ids: list[int] = []
        reference_answer_ids: list[int] = []
        keyword_ids: list[int] = []

        if question_item.get("question_type") == "multiple_choice_single":
            for option in options:
                option_ids.append(self.save_question_option(conn=conn, question_id=question_id, **option))
        else:
            for raw_answer in reference_answers:
                answer = dict(raw_answer)
                keywords = answer.pop("keywords", [])
                answer_id = self.save_reference_answer(conn=conn, question_id=question_id, **answer)
                reference_answer_ids.append(answer_id)
                for keyword in keywords:
                    keyword_ids.append(
                        self.save_reference_answer_keyword(
                            conn=conn,
                            reference_answer_id=answer_id,
                            **keyword,
                        )
                    )

        return {
            "question_id": question_id,
            "option_ids": option_ids,
            "reference_answer_ids": reference_answer_ids,
            "keyword_ids": keyword_ids,
        }

    def _validate_question_bundle(
        self,
        question_type: Any,
        options: list[dict[str, Any]],
        reference_answers: list[dict[str, Any]],
    ) -> None:
        if question_type == "multiple_choice_single":
            if len(options) != 4:
                raise PersistenceValidationError("multiple_choice_single requires exactly 4 options")
            correct_count = sum(1 for option in options if option.get("is_correct") in (1, True))
            if correct_count != 1:
                raise PersistenceValidationError("multiple_choice_single requires exactly 1 correct option")
            if reference_answers:
                raise PersistenceValidationError("multiple_choice_single must not include reference answers")
            return

        if question_type == "free_text":
            if options:
                raise PersistenceValidationError("free_text must not include options")
            if not reference_answers:
                raise PersistenceValidationError("free_text requires at least 1 reference answer")
            for answer in reference_answers:
                match_mode = answer.get("match_mode")
                keywords = answer.get("keywords", [])
                if match_mode == "keyword_set":
                    if not keywords:
                        raise PersistenceValidationError("keyword_set requires at least 1 keyword")
                    if not any(keyword.get("is_required") in (1, True) for keyword in keywords):
                        raise PersistenceValidationError("keyword_set requires at least 1 required keyword")
            return

        raise PersistenceValidationError(f"Unsupported question_type: {question_type}")


class QuizReadLayer:
    """Runtime read-only layer for catalog and quiz operations."""

    def __init__(self, db_path: str | Path):
        self.db_path = db_path

    def get_catalog(self) -> list[dict[str, Any]]:
        """
        Return books and chapters with at least one approved active question.
        Only returns books that have at least one chapter with available questions.
        """
        with get_db_connection(self.db_path) as conn:
            # Get all books that have chapters with approved active questions
            book_rows = conn.execute(
                """
                SELECT DISTINCT b.id, b.public_id, b.book_slug, b.title, b.sort_order, b.language
                FROM books b
                INNER JOIN chapters c ON c.book_id = b.id
                INNER JOIN question_items qi ON qi.chapter_id = c.id
                WHERE qi.review_status = 'approved' AND qi.is_active = 1
                ORDER BY b.sort_order
                """
            ).fetchall()

            catalog: list[dict[str, Any]] = []

            for book_row in book_rows:
                book = dict(book_row)
                book_id = book["id"]

                # Get chapters for this book with question counts
                chapter_rows = conn.execute(
                    """
                    SELECT 
                        c.id,
                        c.public_id as chapter_id,
                        c.chapter_slug,
                        c.title as chapter_title,
                        c.sort_order,
                        c.summary,
                        c.source_version,
                        COUNT(DISTINCT qi.id) as available_question_count
                    FROM chapters c
                    INNER JOIN question_items qi ON qi.chapter_id = c.id
                    WHERE c.book_id = ?
                        AND qi.review_status = 'approved' 
                        AND qi.is_active = 1
                    GROUP BY c.id
                    ORDER BY c.sort_order
                    """,
                    (book_id,),
                ).fetchall()

                chapters: list[dict[str, Any]] = []
                total_questions = 0

                for chapter_row in chapter_rows:
                    chapter = dict(chapter_row)
                    chapter["available_question_count"] = chapter["available_question_count"]
                    total_questions += chapter["available_question_count"]
                    chapters.append({
                        "chapter_id": chapter["chapter_id"],
                        "chapter_slug": chapter["chapter_slug"],
                        "chapter_title": chapter["chapter_title"],
                        "sort_order": chapter["sort_order"],
                        "summary": chapter["summary"],
                        "source_version": chapter["source_version"],
                        "available_question_count": chapter["available_question_count"],
                    })

                if chapters:
                    catalog.append({
                        "book_id": book["public_id"],
                        "book_slug": book["book_slug"],
                        "book_title": book["title"],
                        "sort_order": book["sort_order"],
                        "available_chapter_count": len(chapters),
                        "available_question_count": total_questions,
                        "chapters": chapters,
                    })

            return catalog

    def get_chapter_by_public_id(self, chapter_public_id: str) -> dict[str, Any] | None:
        """Get chapter info by its public_id."""
        with get_db_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT c.id, c.public_id, c.chapter_slug, c.title, c.book_id,
                       b.public_id as book_public_id, b.title as book_title
                FROM chapters c
                INNER JOIN books b ON b.id = c.book_id
                WHERE c.public_id = ?
                """,
                (chapter_public_id,),
            ).fetchone()

            if row is None:
                return None

            return dict(row)

    def count_available_questions(self, chapter_id: int) -> int:
        """Count approved active questions for a chapter."""
        with get_db_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) as count
                FROM question_items
                WHERE chapter_id = ? AND review_status = 'approved' AND is_active = 1
                """,
                (chapter_id,),
            ).fetchone()

            return row["count"] if row else 0

    def get_random_questions_for_chapter(
        self, chapter_id: int, count: int, seed: str
    ) -> list[dict[str, Any]]:
        """
        Get random questions for a chapter.
        Uses seed for reproducible randomization (done in Python).
        """
        import random
        
        with get_db_connection(self.db_path) as conn:
            # Get all available questions for the chapter
            rows = conn.execute(
                """
                SELECT 
                    qi.id,
                    qi.public_id as question_id,
                    qi.question_type,
                    qi.prompt_md as prompt,
                    qi.points_max
                FROM question_items qi
                WHERE qi.chapter_id = ? 
                    AND qi.review_status = 'approved' 
                    AND qi.is_active = 1
                """,
                (chapter_id,),
            ).fetchall()
            
            # Shuffle in Python with seed for reproducibility
            rows_list = list(rows)
            rng = random.Random(seed)
            rng.shuffle(rows_list)
            
            # Take the requested count
            rows = rows_list[:count]

            questions: list[dict[str, Any]] = []
            for row in rows:
                question = dict(row)

                # Get options for multiple choice questions
                options: list[dict[str, Any]] = []
                if question["question_type"] == "multiple_choice_single":
                    option_rows = conn.execute(
                        """
                        SELECT public_id as option_id, option_key, option_text
                        FROM question_options
                        WHERE question_id = ?
                        ORDER BY display_order
                        """,
                        (question["id"],),
                    ).fetchall()
                    options = [dict(opt) for opt in option_rows]

                questions.append({
                    "question_id": question["question_id"],
                    "question_type": question["question_type"],
                    "prompt": question["prompt"],
                    "points_max": question["points_max"],
                    "options": options,
                })

            return questions

    def get_question_by_public_id(self, public_id: str) -> dict[str, Any] | None:
        """Get question details by public_id."""
        with get_db_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, public_id, question_type, prompt_md, points_max
                FROM question_items
                WHERE public_id = ? AND review_status = 'approved' AND is_active = 1
                """,
                (public_id,),
            ).fetchone()

            if row is None:
                return None

            return dict(row)

    def get_quiz_session(self, public_id: str) -> dict[str, Any] | None:
        """Get quiz session by public_id."""
        with get_db_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT qs.id, qs.public_id, qs.chapter_id, qs.selection_seed,
                       qs.status, qs.question_count, qs.score_awarded, qs.score_max,
                       qs.started_at, qs.submitted_at,
                       c.public_id as chapter_public_id, c.title as chapter_title,
                       b.public_id as book_public_id, b.title as book_title
                FROM quiz_sessions qs
                INNER JOIN chapters c ON c.id = qs.chapter_id
                INNER JOIN books b ON b.id = c.book_id
                WHERE qs.public_id = ?
                """,
                (public_id,),
            ).fetchone()

            if row is None:
                return None

            return dict(row)

    def get_quiz_session_items(self, quiz_session_id: int) -> list[dict[str, Any]]:
        """Get quiz session items with question details."""
        with get_db_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT 
                    qsi.public_id as item_id,
                    qi.public_id as question_id,
                    qi.question_type,
                    qi.prompt_md as prompt,
                    qsi.points_max
                FROM quiz_session_items qsi
                INNER JOIN question_items qi ON qi.id = qsi.question_id
                WHERE qsi.quiz_session_id = ?
                ORDER BY qsi.item_order
                """,
                (quiz_session_id,),
            ).fetchall()

            items: list[dict[str, Any]] = []
            for row in rows:
                item = dict(row)

                # Get options for multiple choice
                options: list[dict[str, Any]] = []
                if item["question_type"] == "multiple_choice_single":
                    option_rows = conn.execute(
                        """
                        SELECT public_id as option_id, option_key, option_text
                        FROM question_options
                        WHERE question_id = (SELECT id FROM question_items WHERE public_id = ?)
                        ORDER BY display_order
                        """,
                        (item["question_id"],),
                    ).fetchall()
                    options = [dict(opt) for opt in option_rows]

                items.append({
                    "item_id": item["item_id"],
                    "question_id": item["question_id"],
                    "question_type": item["question_type"],
                    "prompt": item["prompt"],
                    "points_max": item["points_max"],
                    "options": options,
                })

            return items

    def get_quiz_session_item_map(self, quiz_session_id: int) -> dict[str, dict[str, Any]]:
        """Return quiz session items keyed by public item id for evaluation."""
        with get_db_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    qsi.id,
                    qsi.public_id as item_id,
                    qsi.points_max,
                    qi.id as question_db_id,
                    qi.public_id as question_id,
                    qi.question_type
                FROM quiz_session_items qsi
                INNER JOIN question_items qi ON qi.id = qsi.question_id
                WHERE qsi.quiz_session_id = ?
                ORDER BY qsi.item_order
                """,
                (quiz_session_id,),
            ).fetchall()

            return {
                row["item_id"]: {
                    "id": row["id"],
                    "item_id": row["item_id"],
                    "points_max": row["points_max"],
                    "question_db_id": row["question_db_id"],
                    "question_id": row["question_id"],
                    "question_type": row["question_type"],
                }
                for row in rows
            }

    def get_option_for_question(self, question_id: int, option_public_id: str) -> dict[str, Any] | None:
        """Return an option for a question by public id."""
        with get_db_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, public_id, option_key, option_text, is_correct
                FROM question_options
                WHERE question_id = ? AND public_id = ?
                """,
                (question_id, option_public_id),
            ).fetchone()

            return dict(row) if row is not None else None

    def get_correct_option_for_question(self, question_id: int) -> dict[str, Any] | None:
        """Return the correct option for a multiple-choice question."""
        with get_db_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT public_id as option_id, option_key, option_text, feedback_md
                FROM question_options
                WHERE question_id = ? AND is_correct = 1
                LIMIT 1
                """,
                (question_id,),
            ).fetchone()

            return dict(row) if row is not None else None

    def get_reference_answers_for_question(self, question_id: int) -> list[dict[str, Any]]:
        """Return reference answers and keywords for a free-text question."""
        with get_db_connection(self.db_path) as conn:
            answer_rows = conn.execute(
                """
                SELECT
                    id,
                    public_id,
                    answer_rank,
                    answer_text,
                    normalized_answer,
                    match_mode,
                    min_keyword_hits,
                    feedback_md
                FROM reference_answers
                WHERE question_id = ?
                ORDER BY answer_rank
                """,
                (question_id,),
            ).fetchall()

            answers: list[dict[str, Any]] = []
            for answer_row in answer_rows:
                answer = dict(answer_row)
                keyword_rows = conn.execute(
                    """
                    SELECT keyword, normalized_keyword, is_required, keyword_order
                    FROM reference_answer_keywords
                    WHERE reference_answer_id = ?
                    ORDER BY keyword_order
                    """,
                    (answer["id"],),
                ).fetchall()
                answer["keywords"] = [dict(keyword_row) for keyword_row in keyword_rows]
                answers.append(answer)

            return answers
