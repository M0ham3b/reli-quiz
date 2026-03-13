"""
FastAPI application for Quiz Runtime API.

Provides endpoints for:
- Catalog listing (GET /api/v1/catalog)
- Quiz session creation (POST /api/v1/quizzes)
"""

from __future__ import annotations

import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from persistence import QuizReadLayer, QuizWriteLayer, get_db_connection

# Database path - can be overridden via environment variable
DEFAULT_DB_PATH = Path(__file__).parent / "quiz.sqlite3"
DB_PATH = Path(os.environ.get("QUIZ_DB_PATH", DEFAULT_DB_PATH))
FRONTEND_DIR = Path(__file__).parent / "frontend"

app = FastAPI(
    title="ReligiQuiz Runtime API",
    description="Runtime API for quiz content catalog and session management",
    version="1.0.0",
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="frontend-static")

# Schema version for API contract
SCHEMA_VERSION = "2026-03-10"


# Pydantic models for request/response validation

class ChapterRequest(BaseModel):
    chapter_id: str = Field(..., description="Public ID of the chapter (format: chapter:<book_slug>:<chapter_slug>)")
    question_count: int = Field(default=10, ge=1, description="Number of questions to include in the quiz")


class CatalogChapter(BaseModel):
    chapter_id: str
    chapter_slug: str
    chapter_title: str
    sort_order: int
    summary: str | None
    source_version: str
    available_question_count: int


class CatalogBook(BaseModel):
    book_id: str
    book_slug: str
    book_title: str
    sort_order: int
    available_chapter_count: int
    available_question_count: int
    chapters: list[CatalogChapter]


class CatalogResponse(BaseModel):
    schema_version: str
    books: list[CatalogBook]


class QuizChapterInfo(BaseModel):
    chapter_id: str
    chapter_title: str
    book_id: str
    book_title: str


class QuizOption(BaseModel):
    option_id: str
    option_key: str
    option_text: str


class QuizItem(BaseModel):
    item_id: str
    question_id: str
    question_type: str
    prompt: str
    points_max: int
    options: list[QuizOption]


class QuizResponse(BaseModel):
    quiz_id: str
    chapter: QuizChapterInfo
    question_count: int
    started_at: str
    items: list[QuizItem]


class ErrorResponse(BaseModel):
    detail: str


class SubmissionAnswerRequest(BaseModel):
    item_id: str
    question_id: str
    selected_option_id: str | None = None
    free_text_answer: str | None = None


class QuizSubmissionRequest(BaseModel):
    answers: list[SubmissionAnswerRequest]


class QuizResultItem(BaseModel):
    item_id: str
    question_id: str
    question_type: str
    is_correct: bool
    points_awarded: int
    points_max: int
    feedback: str
    correct_option_id: str | None = None
    correct_option_key: str | None = None
    correct_option_text: str | None = None
    match_mode: str | None = None
    accepted_answer_examples: list[str] | None = None


class QuizSubmissionResponse(BaseModel):
    quiz_id: str
    status: str
    score_awarded: int
    score_max: int
    submitted_at: str
    items: list[QuizResultItem]


# Helper functions

def generate_public_id(prefix: str) -> str:
    """Generate a unique public ID with the given prefix."""
    # Use a timestamp-based approach combined with random bytes
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    random_part = secrets.token_hex(4)
    return f"{prefix}:{timestamp}-{random_part}"


def get_read_layer() -> QuizReadLayer:
    """Factory for read layer with configured DB path."""
    return QuizReadLayer(DB_PATH)


def get_write_layer() -> QuizWriteLayer:
    """Factory for write layer with configured DB path."""
    return QuizWriteLayer(DB_PATH)


def normalize_free_text_answer(value: str) -> str:
    """Normalize free-text answers according to SPEC-001."""
    collapsed = re.sub(r"\s+", " ", value.strip()).lower()
    return collapsed.strip(".,;:!? ")


def build_free_text_feedback(is_correct: bool, matched_answer: dict[str, Any] | None) -> str:
    """Return human-readable feedback for a free-text evaluation."""
    if matched_answer and matched_answer.get("feedback_md"):
        return str(matched_answer["feedback_md"])
    if is_correct:
        return "Richtig."
    return "Nicht korrekt."


# API Endpoints

@app.get("/", include_in_schema=False)
async def get_frontend_shell() -> FileResponse:
    """Serve the static frontend shell."""
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Frontend shell is not available",
        )
    return FileResponse(index_path)

@app.get(
    "/api/v1/catalog",
    response_model=CatalogResponse,
    summary="List available content catalog",
    description="Returns books and chapters that have at least one approved active question.",
    responses={
        200: {"description": "Catalog retrieved successfully"},
    },
)
async def get_catalog() -> CatalogResponse:
    """
    Get the content catalog.
    
    Only returns books and chapters that have at least one approved and active question.
    """
    read_layer = get_read_layer()
    books = read_layer.get_catalog()
    
    return CatalogResponse(
        schema_version=SCHEMA_VERSION,
        books=books,
    )


@app.post(
    "/api/v1/quizzes",
    response_model=QuizResponse,
    summary="Start a new quiz session",
    description="Creates a new quiz session for the specified chapter with the requested number of questions.",
    responses={
        200: {"description": "Quiz session created successfully"},
        400: {"model": ErrorResponse, "description": "Invalid request parameters"},
        404: {"model": ErrorResponse, "description": "Chapter not found"},
        422: {"model": ErrorResponse, "description": "Not enough questions available"},
    },
)
async def create_quiz(request: ChapterRequest) -> QuizResponse:
    """
    Start a new quiz session.
    
    Creates a quiz session for the specified chapter with the requested number of questions.
    Questions are randomly selected from approved active questions for the chapter.
    """
    read_layer = get_read_layer()
    write_layer = get_write_layer()
    
    # Validate chapter exists
    chapter = read_layer.get_chapter_by_public_id(request.chapter_id)
    if chapter is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chapter not found: {request.chapter_id}",
        )
    
    # Check available questions
    available_count = read_layer.count_available_questions(chapter["id"])
    if available_count == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"No approved questions available for chapter: {request.chapter_id}",
        )
    
    # Validate requested question count
    if request.question_count > available_count:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Requested {request.question_count} questions but only {available_count} available",
        )
    
    # Generate seed for reproducible randomization
    seed = secrets.token_hex(16)
    
    # Create quiz session
    quiz_public_id = generate_public_id("quiz")
    started_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    
    with write_layer.transaction() as conn:
        quiz_session_id = write_layer.save_quiz_session(
            conn=conn,
            public_id=quiz_public_id,
            chapter_id=chapter["id"],
            selection_seed=seed,
            status="started",
            question_count=request.question_count,
            started_at=started_at,
        )
        
        # Get random questions
        questions = read_layer.get_random_questions_for_chapter(
            chapter_id=chapter["id"],
            count=request.question_count,
            seed=seed,
        )
        
        # Create quiz session items
        quiz_items: list[QuizItem] = []
        for idx, question in enumerate(questions, start=1):
            item_public_id = f"quizitem:{quiz_public_id.split(':', 1)[1]}:{idx:03d}"
            
            # Get question internal ID
            question_row = conn.execute(
                "SELECT id FROM question_items WHERE public_id = ?",
                (question["question_id"],),
            ).fetchone()
            
            if question_row is None:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Question not found: {question['question_id']}",
                )
            
            write_layer.save_quiz_session_item(
                conn=conn,
                public_id=item_public_id,
                quiz_session_id=quiz_session_id,
                question_id=question_row["id"],
                item_order=idx,
                points_max=question["points_max"],
            )
            
            # Build options list
            options = [
                QuizOption(
                    option_id=opt["option_id"],
                    option_key=opt["option_key"],
                    option_text=opt["option_text"],
                )
                for opt in question["options"]
            ]
            
            quiz_items.append(QuizItem(
                item_id=item_public_id,
                question_id=question["question_id"],
                question_type=question["question_type"],
                prompt=question["prompt"],
                points_max=question["points_max"],
                options=options,
            ))
    
    return QuizResponse(
        quiz_id=quiz_public_id,
        chapter=QuizChapterInfo(
            chapter_id=chapter["public_id"],
            chapter_title=chapter["title"],
            book_id=chapter["book_public_id"],
            book_title=chapter["book_title"],
        ),
        question_count=request.question_count,
        started_at=started_at,
        items=quiz_items,
    )


@app.post(
    "/api/v1/quizzes/{quiz_id}/submit",
    response_model=QuizSubmissionResponse,
    summary="Submit answers for a quiz session",
    description="Stores the first valid submission of a quiz session, evaluates it and returns per-item results.",
    responses={
        200: {"description": "Quiz evaluated successfully"},
        404: {"model": ErrorResponse, "description": "Quiz session not found"},
        409: {"model": ErrorResponse, "description": "Quiz session already submitted"},
        422: {"model": ErrorResponse, "description": "Invalid submission payload"},
    },
)
async def submit_quiz(quiz_id: str, request: QuizSubmissionRequest) -> QuizSubmissionResponse:
    """Submit answers for a quiz session and return evaluation details."""
    read_layer = get_read_layer()
    write_layer = get_write_layer()

    quiz_session = read_layer.get_quiz_session(quiz_id)
    if quiz_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quiz not found: {quiz_id}",
        )

    if quiz_session["status"] != "started":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Quiz already finalized: {quiz_id}",
        )

    item_map = read_layer.get_quiz_session_item_map(quiz_session["id"])
    seen_item_ids: set[str] = set()
    answers_by_item_id: dict[str, SubmissionAnswerRequest] = {}

    for answer in request.answers:
        if answer.item_id in seen_item_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Duplicate answer for item_id: {answer.item_id}",
            )
        seen_item_ids.add(answer.item_id)

        item = item_map.get(answer.item_id)
        if item is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unknown item_id for quiz {quiz_id}: {answer.item_id}",
            )

        if answer.question_id != item["question_id"]:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"question_id does not match item_id for {answer.item_id}",
            )

        has_option = answer.selected_option_id is not None
        has_free_text = answer.free_text_answer is not None
        if has_option == has_free_text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Exactly one answer payload is required for item_id: {answer.item_id}",
            )

        if item["question_type"] == "multiple_choice_single" and not has_option:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"selected_option_id is required for multiple-choice item: {answer.item_id}",
            )

        if item["question_type"] == "free_text" and not has_free_text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"free_text_answer is required for free-text item: {answer.item_id}",
            )

        answers_by_item_id[answer.item_id] = answer

    missing_item_ids = [item_id for item_id in item_map if item_id not in answers_by_item_id]
    if missing_item_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Submission must include exactly one answer for every quiz item. "
                f"Missing item_ids: {', '.join(missing_item_ids)}"
            ),
        )

    submitted_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    result_items: list[QuizResultItem] = []
    score_awarded = 0
    score_max = sum(item["points_max"] for item in item_map.values())

    with write_layer.transaction() as conn:
        for item in item_map.values():
            submitted_answer = answers_by_item_id.get(item["item_id"])

            if item["question_type"] == "multiple_choice_single":
                correct_option = read_layer.get_correct_option_for_question(item["question_db_id"])
                if correct_option is None:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Correct option missing for question: {item['question_id']}",
                    )

                if submitted_answer is None:
                    result_items.append(
                        QuizResultItem(
                            item_id=item["item_id"],
                            question_id=item["question_id"],
                            question_type=item["question_type"],
                            is_correct=False,
                            points_awarded=0,
                            points_max=item["points_max"],
                            feedback="Nicht korrekt.",
                            correct_option_id=correct_option["option_id"],
                            correct_option_key=correct_option["option_key"],
                            correct_option_text=correct_option["option_text"],
                        )
                    )
                    continue

                selected_option = read_layer.get_option_for_question(
                    item["question_db_id"],
                    submitted_answer.selected_option_id or "",
                )
                if selected_option is None:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"selected_option_id is invalid for item_id: {item['item_id']}",
                    )

                is_correct = bool(selected_option["is_correct"])
                points_awarded_item = item["points_max"] if is_correct else 0
                score_awarded += points_awarded_item
                write_layer.save_quiz_session_answer(
                    conn=conn,
                    quiz_session_item_id=item["id"],
                    selected_option_id=selected_option["id"],
                    free_text_answer=None,
                    normalized_free_text=None,
                    matched_reference_answer_id=None,
                    evaluation_mode="multiple_choice_single",
                    is_correct=1 if is_correct else 0,
                    points_awarded=points_awarded_item,
                    feedback_md="Richtig." if is_correct else "Nicht korrekt.",
                    submitted_at=submitted_at,
                )
                result_items.append(
                    QuizResultItem(
                        item_id=item["item_id"],
                        question_id=item["question_id"],
                        question_type=item["question_type"],
                        is_correct=is_correct,
                        points_awarded=points_awarded_item,
                        points_max=item["points_max"],
                        feedback="Richtig." if is_correct else "Nicht korrekt.",
                        correct_option_id=correct_option["option_id"],
                        correct_option_key=correct_option["option_key"],
                        correct_option_text=correct_option["option_text"],
                    )
                )
                continue

            reference_answers = read_layer.get_reference_answers_for_question(item["question_db_id"])
            if not reference_answers:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Reference answers missing for question: {item['question_id']}",
                )

            if submitted_answer is None:
                result_items.append(
                    QuizResultItem(
                        item_id=item["item_id"],
                        question_id=item["question_id"],
                        question_type=item["question_type"],
                        is_correct=False,
                        points_awarded=0,
                        points_max=item["points_max"],
                        feedback="Nicht korrekt.",
                        match_mode=reference_answers[0]["match_mode"],
                        accepted_answer_examples=[answer["answer_text"] for answer in reference_answers],
                    )
                )
                continue

            free_text_answer = submitted_answer.free_text_answer or ""
            normalized_answer = normalize_free_text_answer(free_text_answer)

            matched_reference_answer: dict[str, Any] | None = None
            matched_mode: str | None = None
            for reference_answer in reference_answers:
                if reference_answer["match_mode"] == "exact_ci":
                    if normalized_answer == reference_answer["normalized_answer"]:
                        matched_reference_answer = reference_answer
                        matched_mode = "exact_ci"
                        break
                    continue

                normalized_keywords = [
                    keyword["normalized_keyword"] for keyword in reference_answer["keywords"]
                ]
                required_keywords = [
                    keyword["normalized_keyword"]
                    for keyword in reference_answer["keywords"]
                    if keyword["is_required"]
                ]
                keyword_hits = sum(
                    1 for keyword in normalized_keywords if keyword and keyword in normalized_answer
                )
                if all(keyword in normalized_answer for keyword in required_keywords) and (
                    keyword_hits >= reference_answer["min_keyword_hits"]
                ):
                    matched_reference_answer = reference_answer
                    matched_mode = "keyword_set"
                    break

            is_correct = matched_reference_answer is not None and normalized_answer != ""
            points_awarded_item = item["points_max"] if is_correct else 0
            score_awarded += points_awarded_item
            feedback = build_free_text_feedback(is_correct, matched_reference_answer)
            evaluation_mode = matched_mode or reference_answers[0]["match_mode"]
            write_layer.save_quiz_session_answer(
                conn=conn,
                quiz_session_item_id=item["id"],
                selected_option_id=None,
                free_text_answer=free_text_answer,
                normalized_free_text=normalized_answer,
                matched_reference_answer_id=(
                    matched_reference_answer["id"] if matched_reference_answer is not None else None
                ),
                evaluation_mode=evaluation_mode,
                is_correct=1 if is_correct else 0,
                points_awarded=points_awarded_item,
                feedback_md=feedback,
                submitted_at=submitted_at,
            )
            result_items.append(
                QuizResultItem(
                    item_id=item["item_id"],
                    question_id=item["question_id"],
                    question_type=item["question_type"],
                    is_correct=is_correct,
                    points_awarded=points_awarded_item,
                    points_max=item["points_max"],
                    feedback=feedback,
                    match_mode=evaluation_mode,
                    accepted_answer_examples=[answer["answer_text"] for answer in reference_answers],
                )
            )

        conn.execute(
            """
            UPDATE quiz_sessions
            SET status = ?, score_awarded = ?, score_max = ?, submitted_at = ?
            WHERE id = ?
            """,
            ("evaluated", score_awarded, score_max, submitted_at, quiz_session["id"]),
        )

    return QuizSubmissionResponse(
        quiz_id=quiz_id,
        status="evaluated",
        score_awarded=score_awarded,
        score_max=score_max,
        submitted_at=submitted_at,
        items=result_items,
    )


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
