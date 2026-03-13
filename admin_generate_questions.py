from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from llm_adapter import LLMAdapter, LLMProvider, LLMValidationError, Question
from persistence import QuizWriteLayer, init_db
from source_parser import parse_source_material
from source_validation import NormalizedGenerationDocument, validate_and_normalize_documents


PROMPT_VERSION = "wi-007-v1"
DEFAULT_SOURCE_MATERIAL = Path(__file__).parent / "source-material"
DEFAULT_DB_PATH = Path(__file__).parent / "quiz.sqlite3"


@dataclass(frozen=True)
class SegmentPersistenceContext:
    source_segment_id: int
    segment_public_id: str


@dataclass(frozen=True)
class DocumentPersistenceContext:
    chapter_id: int
    source_document_id: int
    segments: tuple[SegmentPersistenceContext, ...]


class DemoLLMProvider(LLMProvider):
    """Deterministischer Offline-Provider fuer Admin-Demo-Laeufe."""

    model_name = "demo-deterministic"
    provider_name = "mock"

    def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        marker = "QUELLTEXT:\n"
        start = prompt.find(marker)
        end = prompt.find("\n\nANFORDERUNGEN:")
        if start == -1 or end == -1:
            raise ValueError("Prompt enthaelt keinen erwarteten QUELLTEXT-Block.")

        text = " ".join(prompt[start + len(marker) : end].split())
        if "INVALID_SEGMENT" in text:
            return '{"questions": [{"question_type": "multiple_choice_single"}]}'

        question_payload = {
            "questions": [
                {
                    "question_type": "multiple_choice_single",
                    "prompt_md": f"Welche Aussage trifft auf diesen Abschnitt zu? ({text[:48]})",
                    "prompt_text": f"Welche Aussage trifft auf diesen Abschnitt zu? ({text[:48]})",
                    "source_excerpt_md": text[:200],
                    "explanation_md": "Die korrekte Option fasst den Abschnitt am direktesten zusammen.",
                    "difficulty": "easy",
                    "points_max": 1,
                    "options": [
                        {"option_key": "A", "option_text": "Der Abschnitt widerspricht seinem eigenen Inhalt.", "is_correct": False},
                        {"option_key": "B", "option_text": f"Der Abschnitt betont: {text[:80]}", "is_correct": True},
                        {"option_key": "C", "option_text": "Der Abschnitt handelt ausschliesslich von Zahlenwerten.", "is_correct": False},
                        {"option_key": "D", "option_text": "Der Abschnitt enthaelt keine verwertbare Aussage.", "is_correct": False},
                    ],
                },
                {
                    "question_type": "free_text",
                    "prompt_md": "Nenne den Kerngedanken dieses Abschnitts.",
                    "prompt_text": "Nenne den Kerngedanken dieses Abschnitts.",
                    "source_excerpt_md": text[:200],
                    "explanation_md": "Die Antwort soll die zentrale Aussage des Abschnitts treffen.",
                    "difficulty": "medium",
                    "points_max": 1,
                    "reference_answers": [
                        {
                            "answer_text": f"Der Abschnitt beschreibt: {text[:120]}",
                            "match_mode": "keyword_set",
                            "min_keyword_hits": 2,
                            "keywords": self._keywords_for_text(text),
                        }
                    ],
                },
            ]
        }
        return json.dumps(question_payload, ensure_ascii=True)

    def _keywords_for_text(self, text: str) -> list[dict[str, Any]]:
        words = [word.strip(".,:;!?()[]").lower() for word in text.split()]
        unique_words: list[str] = []
        for word in words:
            if len(word) < 4:
                continue
            if word not in unique_words:
                unique_words.append(word)
            if len(unique_words) == 3:
                break

        if len(unique_words) < 2:
            unique_words = ["abschnitt", "inhalt"]

        return [
            {
                "keyword": keyword,
                "normalized_keyword": keyword,
                "is_required": True,
                "keyword_order": index,
            }
            for index, keyword in enumerate(unique_words[:3], start=1)
        ]


class AdminQuestionGenerator:
    """Verbindet Normalisierung, LLM-Validierung und idempotente Persistenz."""

    def __init__(
        self,
        *,
        db_path: str | Path,
        provider: LLMProvider,
        created_by: str,
        prompt_version: str = PROMPT_VERSION,
    ) -> None:
        self.db_path = Path(db_path)
        self.provider = provider
        self.adapter = LLMAdapter(provider)
        self.created_by = created_by
        self.prompt_version = prompt_version
        self.writer = QuizWriteLayer(self.db_path)

    def run(self, source_material_path: str | Path) -> dict[str, Any]:
        init_db(self.db_path)
        raw_documents = parse_source_material(source_material_path)
        documents = validate_and_normalize_documents(raw_documents)

        summary = {
            "documents_processed": len(documents),
            "questions_inserted": 0,
            "questions_skipped": 0,
            "questions_revised": 0,
            "questions_superseded": 0,
            "invalid_segments": [],
            "generation_runs": [],
        }

        for document in documents:
            persistence_context = self._upsert_source_document(document)
            generation_run_id = self._create_generation_run(
                source_document_id=persistence_context.source_document_id,
                source_checksum_sha256=document.source_checksum_sha256,
            )

            document_inserted = 0
            document_skipped = 0
            document_revised = 0
            document_superseded = 0
            invalid_segments: list[dict[str, str]] = []

            for segment_context, segment in zip(persistence_context.segments, document.segments, strict=True):
                try:
                    question_block = self.adapter.generate_questions(segment.plain_text, num_questions=2)
                except LLMValidationError as exc:
                    invalid_segments.append(
                        {
                            "segment_public_id": segment.segment_public_id,
                            "error": str(exc),
                        }
                    )
                    continue

                for ordinal, question in enumerate(question_block.questions, start=1):
                    outcome = self._persist_question_revision(
                        question=question,
                        ordinal=ordinal,
                        chapter_id=persistence_context.chapter_id,
                        source_document_id=persistence_context.source_document_id,
                        source_segment_id=segment_context.source_segment_id,
                        segment_public_id=segment_context.segment_public_id,
                        generation_run_id=generation_run_id,
                    )
                    if outcome == "inserted":
                        document_inserted += 1
                    elif outcome == "skipped":
                        document_skipped += 1
                    elif outcome == "revised":
                        document_inserted += 1
                        document_revised += 1

                document_superseded += self._supersede_stale_questions_for_segment(
                    segment_public_id=segment_context.segment_public_id,
                    keep_ordinals=len(question_block.questions),
                )

            status = self._status_for_document(
                inserted=document_inserted,
                invalid_count=len(invalid_segments),
                segment_count=len(document.segments),
            )
            notes = {
                "questions_inserted": document_inserted,
                "questions_skipped": document_skipped,
                "questions_revised": document_revised,
                "questions_superseded": document_superseded,
                "invalid_segments": invalid_segments,
            }
            self._finalize_generation_run(generation_run_id, status=status, notes=notes)

            summary["questions_inserted"] += document_inserted
            summary["questions_skipped"] += document_skipped
            summary["questions_revised"] += document_revised
            summary["questions_superseded"] += document_superseded
            summary["invalid_segments"].extend(invalid_segments)
            summary["generation_runs"].append(
                {
                    "source_public_id": document.source_public_id,
                    "generation_run_id": generation_run_id,
                    "status": status,
                }
            )

        return summary

    def _upsert_source_document(self, document: NormalizedGenerationDocument) -> DocumentPersistenceContext:
        now = _utc_now()

        with self.writer.transaction() as conn:
            book_id = self._get_or_create_book(conn, document, now)
            chapter_id = self._get_or_create_chapter(conn, book_id, document, now)
            source_document_id = self._get_or_create_source_document(conn, chapter_id, document, now)
            segment_contexts = tuple(
                self._get_or_create_source_segment(conn, source_document_id, segment)
                for segment in document.segments
            )

        return DocumentPersistenceContext(
            chapter_id=chapter_id,
            source_document_id=source_document_id,
            segments=segment_contexts,
        )

    def _get_or_create_book(
        self,
        conn: sqlite3.Connection,
        document: NormalizedGenerationDocument,
        now: str,
    ) -> int:
        existing = conn.execute(
            "SELECT id FROM books WHERE book_slug = ?",
            (document.book.slug,),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE books
                SET title = ?, sort_order = ?, language = ?, updated_at = ?
                WHERE id = ?
                """,
                (document.book.title, document.book.order, document.language, now, existing["id"]),
            )
            return int(existing["id"])

        return self.writer.save_book(
            conn=conn,
            public_id=f"book:{document.book.slug}",
            book_slug=document.book.slug,
            title=document.book.title,
            sort_order=document.book.order,
            language=document.language,
            created_at=now,
            updated_at=now,
        )

    def _get_or_create_chapter(
        self,
        conn: sqlite3.Connection,
        book_id: int,
        document: NormalizedGenerationDocument,
        now: str,
    ) -> int:
        existing = conn.execute(
            "SELECT id FROM chapters WHERE book_id = ? AND chapter_slug = ?",
            (book_id, document.chapter.slug),
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE chapters
                SET title = ?, sort_order = ?, summary = ?, source_version = ?, source_path = ?,
                    source_checksum_sha256 = ?, is_active = 1, updated_at = ?
                WHERE id = ?
                """,
                (
                    document.chapter.title,
                    document.chapter.order,
                    document.summary,
                    document.source_version,
                    document.source_path,
                    document.source_checksum_sha256,
                    now,
                    existing["id"],
                ),
            )
            return int(existing["id"])

        return self.writer.save_chapter(
            conn=conn,
            public_id=f"chapter:{document.book.slug}:{document.chapter.slug}",
            book_id=book_id,
            chapter_slug=document.chapter.slug,
            title=document.chapter.title,
            sort_order=document.chapter.order,
            summary=document.summary,
            source_version=document.source_version,
            source_path=document.source_path,
            source_checksum_sha256=document.source_checksum_sha256,
            is_active=1,
            created_at=now,
            updated_at=now,
        )

    def _get_or_create_source_document(
        self,
        conn: sqlite3.Connection,
        chapter_id: int,
        document: NormalizedGenerationDocument,
        now: str,
    ) -> int:
        existing = conn.execute(
            "SELECT id FROM source_documents WHERE chapter_id = ?",
            (chapter_id,),
        ).fetchone()
        normalized_text = "\n\n".join(segment.plain_text for segment in document.segments)
        raw_markdown = "\n\n".join(segment.markdown_fragment for segment in document.segments)

        if existing:
            conn.execute(
                """
                UPDATE source_documents
                SET public_id = ?, schema_version = ?, source_version = ?, source_path = ?,
                    source_checksum_sha256 = ?, raw_markdown = ?, normalized_text = ?, imported_at = ?
                WHERE id = ?
                """,
                (
                    document.source_public_id,
                    document.schema_version,
                    document.source_version,
                    document.source_path,
                    document.source_checksum_sha256,
                    raw_markdown,
                    normalized_text,
                    now,
                    existing["id"],
                ),
            )
            return int(existing["id"])

        return self.writer.save_source_document(
            conn=conn,
            chapter_id=chapter_id,
            public_id=document.source_public_id,
            schema_version=document.schema_version,
            source_version=document.source_version,
            source_path=document.source_path,
            source_checksum_sha256=document.source_checksum_sha256,
            raw_markdown=raw_markdown,
            normalized_text=normalized_text,
            imported_at=now,
        )

    def _get_or_create_source_segment(
        self,
        conn: sqlite3.Connection,
        source_document_id: int,
        segment: Any,
    ) -> SegmentPersistenceContext:
        existing = conn.execute(
            """
            SELECT id FROM source_segments
            WHERE source_document_id = ? AND order_index = ?
            """,
            (source_document_id, segment.order_index),
        ).fetchone()
        heading_path = " > ".join(segment.heading_path)

        if existing:
            conn.execute(
                """
                UPDATE source_segments
                SET public_id = ?, heading_level = ?, heading_path = ?, segment_role = ?,
                    markdown_fragment = ?, plain_text = ?, char_count = ?
                WHERE id = ?
                """,
                (
                    segment.segment_public_id,
                    segment.heading_level,
                    heading_path,
                    segment.segment_role,
                    segment.markdown_fragment,
                    segment.plain_text,
                    segment.char_count,
                    existing["id"],
                ),
            )
            return SegmentPersistenceContext(
                source_segment_id=int(existing["id"]),
                segment_public_id=segment.segment_public_id,
            )

        source_segment_id = self.writer.save_source_segment(
            conn=conn,
            source_document_id=source_document_id,
            public_id=segment.segment_public_id,
            order_index=segment.order_index,
            heading_level=segment.heading_level,
            heading_path=heading_path,
            segment_role=segment.segment_role,
            markdown_fragment=segment.markdown_fragment,
            plain_text=segment.plain_text,
            char_count=segment.char_count,
        )
        return SegmentPersistenceContext(
            source_segment_id=source_segment_id,
            segment_public_id=segment.segment_public_id,
        )

    def _create_generation_run(self, *, source_document_id: int, source_checksum_sha256: str) -> int:
        now = _utc_now()
        unique_suffix = hashlib.sha256(
            f"{source_document_id}:{source_checksum_sha256}:{time.time_ns()}".encode("utf-8")
        ).hexdigest()[:16]
        run_public_id = f"genrun:{unique_suffix}"
        return self.writer.save_generation_run(
            public_id=run_public_id,
            source_document_id=source_document_id,
            llm_provider=getattr(self.provider, "provider_name", self.provider.__class__.__name__),
            llm_model=getattr(self.provider, "model_name", self.provider.__class__.__name__),
            prompt_version=self.prompt_version,
            source_checksum_sha256=source_checksum_sha256,
            status="partial",
            created_by=self.created_by,
            started_at=now,
            finished_at=None,
            notes=None,
        )

    def _finalize_generation_run(self, generation_run_id: int, *, status: str, notes: dict[str, Any]) -> None:
        now = _utc_now()
        with self.writer.transaction() as conn:
            conn.execute(
                """
                UPDATE generation_runs
                SET status = ?, finished_at = ?, notes = ?
                WHERE id = ?
                """,
                (status, now, json.dumps(notes, ensure_ascii=True, sort_keys=True), generation_run_id),
            )

    def _persist_question_revision(
        self,
        *,
        question: Question,
        ordinal: int,
        chapter_id: int,
        source_document_id: int,
        source_segment_id: int,
        segment_public_id: str,
        generation_run_id: int,
    ) -> str:
        question_key = f"{segment_public_id}:q{ordinal:02d}"
        payload_hash = self._question_payload_hash(question)
        now = _utc_now()

        with self.writer.transaction() as conn:
            active_row = conn.execute(
                """
                SELECT id, revision_no, prompt_md, prompt_text, source_excerpt_md, explanation_md,
                       difficulty, points_max, question_type
                FROM question_items
                WHERE question_key = ? AND is_active = 1
                """,
                (question_key,),
            ).fetchone()

            if active_row and self._stored_payload_hash(conn, int(active_row["id"])) == payload_hash:
                return "skipped"

            revision_no = 1
            if active_row:
                revision_no = int(active_row["revision_no"]) + 1
                conn.execute(
                    """
                    UPDATE question_items
                    SET review_status = 'superseded', is_active = 0, updated_at = ?
                    WHERE id = ?
                    """,
                    (now, int(active_row["id"])),
                )
                revision_state = "revised"
            else:
                revision_state = "inserted"

            question_public_id = _question_public_id(question_key, revision_no)
            bundle = self._bundle_for_question(
                question=question,
                question_public_id=question_public_id,
                question_key=question_key,
                revision_no=revision_no,
                chapter_id=chapter_id,
                source_document_id=source_document_id,
                source_segment_id=source_segment_id,
                generation_run_id=generation_run_id,
                now=now,
            )
            self.writer.save_question_bundle(conn=conn, **bundle)
            return revision_state

    def _supersede_stale_questions_for_segment(self, *, segment_public_id: str, keep_ordinals: int) -> int:
        now = _utc_now()
        question_key_prefix = f"{segment_public_id}:q"
        superseded_ids: list[int] = []

        with self.writer.transaction() as conn:
            rows = conn.execute(
                """
                SELECT id, question_key
                FROM question_items
                WHERE question_key LIKE ? AND is_active = 1
                """,
                (f"{question_key_prefix}%",),
            ).fetchall()

            for row in rows:
                question_key = str(row["question_key"])
                ordinal_text = question_key.removeprefix(question_key_prefix)
                if not ordinal_text.isdigit():
                    continue
                if int(ordinal_text) > keep_ordinals:
                    superseded_ids.append(int(row["id"]))

            for question_id in superseded_ids:
                conn.execute(
                    """
                    UPDATE question_items
                    SET review_status = 'superseded', is_active = 0, updated_at = ?
                    WHERE id = ?
                    """,
                    (now, question_id),
                )

        return len(superseded_ids)

    def _bundle_for_question(
        self,
        *,
        question: Question,
        question_public_id: str,
        question_key: str,
        revision_no: int,
        chapter_id: int,
        source_document_id: int,
        source_segment_id: int,
        generation_run_id: int,
        now: str,
    ) -> dict[str, Any]:
        question_item = {
            "public_id": question_public_id,
            "question_key": question_key,
            "revision_no": revision_no,
            "chapter_id": chapter_id,
            "generation_run_id": generation_run_id,
            "source_document_id": source_document_id,
            "source_segment_id": source_segment_id,
            "question_type": question.question_type,
            "prompt_md": question.prompt_md,
            "prompt_text": question.prompt_text,
            "source_excerpt_md": question.source_excerpt_md,
            "explanation_md": question.explanation_md,
            "difficulty": question.difficulty,
            "points_max": question.points_max,
            "review_status": "pending",
            "reviewed_by": None,
            "reviewed_at": None,
            "review_notes": None,
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }

        if question.question_type == "multiple_choice_single":
            options = [
                {
                    "public_id": _option_public_id(question_key, revision_no, option.option_key),
                    "option_key": option.option_key,
                    "option_text": option.option_text,
                    "is_correct": int(option.is_correct),
                    "display_order": index,
                    "feedback_md": option.feedback_md,
                }
                for index, option in enumerate(question.options, start=1)
            ]
            return {"question_item": question_item, "options": options}

        reference_answers = []
        for answer_rank, answer in enumerate(question.reference_answers, start=1):
            reference_answers.append(
                {
                    "public_id": _reference_answer_public_id(question_key, revision_no, answer_rank),
                    "answer_rank": answer_rank,
                    "answer_text": answer.answer_text,
                    "normalized_answer": answer.normalized_answer,
                    "match_mode": answer.match_mode,
                    "min_keyword_hits": answer.min_keyword_hits,
                    "feedback_md": answer.feedback_md,
                    "keywords": [
                        {
                            "keyword": keyword.keyword,
                            "normalized_keyword": keyword.normalized_keyword,
                            "is_required": int(keyword.is_required),
                            "keyword_order": keyword.keyword_order,
                        }
                        for keyword in answer.keywords
                    ],
                }
            )
        return {"question_item": question_item, "reference_answers": reference_answers}

    def _stored_payload_hash(self, conn: sqlite3.Connection, question_id: int) -> str:
        question_row = conn.execute(
            """
            SELECT question_type, prompt_md, prompt_text, source_excerpt_md, explanation_md, difficulty, points_max
            FROM question_items
            WHERE id = ?
            """,
            (question_id,),
        ).fetchone()
        payload: dict[str, Any] = {
            "question_type": question_row["question_type"],
            "prompt_md": question_row["prompt_md"],
            "prompt_text": question_row["prompt_text"],
            "source_excerpt_md": question_row["source_excerpt_md"],
            "explanation_md": question_row["explanation_md"],
            "difficulty": question_row["difficulty"],
            "points_max": question_row["points_max"],
        }

        if question_row["question_type"] == "multiple_choice_single":
            options = conn.execute(
                """
                SELECT option_key, option_text, is_correct, feedback_md
                FROM question_options
                WHERE question_id = ?
                ORDER BY display_order
                """,
                (question_id,),
            ).fetchall()
            payload["options"] = [dict(row) for row in options]
        else:
            answers = conn.execute(
                """
                SELECT id, answer_rank, answer_text, normalized_answer, match_mode, min_keyword_hits, feedback_md
                FROM reference_answers
                WHERE question_id = ?
                ORDER BY answer_rank
                """,
                (question_id,),
            ).fetchall()
            reference_answers = []
            for answer in answers:
                keywords = conn.execute(
                    """
                    SELECT keyword, normalized_keyword, is_required, keyword_order
                    FROM reference_answer_keywords
                    WHERE reference_answer_id = ?
                    ORDER BY keyword_order
                    """,
                    (answer["id"],),
                ).fetchall()
                answer_payload = dict(answer)
                answer_payload.pop("id")
                answer_payload["keywords"] = [dict(keyword) for keyword in keywords]
                reference_answers.append(answer_payload)
            payload["reference_answers"] = reference_answers

        return _stable_hash(payload)

    def _question_payload_hash(self, question: Question) -> str:
        payload: dict[str, Any] = {
            "question_type": question.question_type,
            "prompt_md": question.prompt_md,
            "prompt_text": question.prompt_text,
            "source_excerpt_md": question.source_excerpt_md,
            "explanation_md": question.explanation_md,
            "difficulty": question.difficulty,
            "points_max": question.points_max,
        }

        if question.question_type == "multiple_choice_single":
            payload["options"] = [
                {
                    "option_key": option.option_key,
                    "option_text": option.option_text,
                    "is_correct": int(option.is_correct),
                    "feedback_md": option.feedback_md,
                }
                for option in question.options
            ]
        else:
            payload["reference_answers"] = [
                {
                    "answer_rank": answer_rank,
                    "answer_text": answer.answer_text,
                    "normalized_answer": answer.normalized_answer,
                    "match_mode": answer.match_mode,
                    "min_keyword_hits": answer.min_keyword_hits,
                    "feedback_md": answer.feedback_md,
                    "keywords": [
                        {
                            "keyword": keyword.keyword,
                            "normalized_keyword": keyword.normalized_keyword,
                            "is_required": int(keyword.is_required),
                            "keyword_order": keyword.keyword_order,
                        }
                        for keyword in answer.keywords
                    ],
                }
                for answer_rank, answer in enumerate(question.reference_answers, start=1)
            ]
        return _stable_hash(payload)

    def _status_for_document(self, *, inserted: int, invalid_count: int, segment_count: int) -> str:
        if invalid_count == 0:
            return "succeeded"
        if inserted == 0 and invalid_count == segment_count:
            return "failed"
        return "partial"


def build_provider(provider_name: str) -> LLMProvider:
    if provider_name == "mock":
        return DemoLLMProvider()
    raise ValueError(f"Unsupported provider: {provider_name}")


def build_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Admin-CLI fuer Quiz-Fragengenerierung und Persistenz.")
    parser.add_argument("--db-path", default=str(DEFAULT_DB_PATH))
    parser.add_argument("--source-material-path", default=str(DEFAULT_SOURCE_MATERIAL))
    parser.add_argument("--provider", default="mock", choices=["mock"])
    parser.add_argument("--created-by", default="admin-cli")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_cli_parser()
    args = parser.parse_args(argv)

    generator = AdminQuestionGenerator(
        db_path=args.db_path,
        provider=build_provider(args.provider),
        created_by=args.created_by,
    )
    summary = generator.run(args.source_material_path)
    print(json.dumps(summary, ensure_ascii=True, indent=2, sort_keys=True))
    return 0


def _stable_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(payload, ensure_ascii=True, sort_keys=True).encode("utf-8")).hexdigest()


def _question_public_id(question_key: str, revision_no: int) -> str:
    digest = hashlib.sha256(f"{question_key}:{revision_no}".encode("utf-8")).hexdigest()[:16]
    return f"question:{digest}"


def _option_public_id(question_key: str, revision_no: int, option_key: str) -> str:
    digest = hashlib.sha256(f"{question_key}:{revision_no}:{option_key}".encode("utf-8")).hexdigest()[:16]
    return f"option:{digest}"


def _reference_answer_public_id(question_key: str, revision_no: int, answer_rank: int) -> str:
    digest = hashlib.sha256(f"{question_key}:{revision_no}:{answer_rank}".encode("utf-8")).hexdigest()[:16]
    return f"refanswer:{digest}"


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


if __name__ == "__main__":
    raise SystemExit(main())
