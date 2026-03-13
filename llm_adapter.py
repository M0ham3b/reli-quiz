from __future__ import annotations

import abc
import json
from dataclasses import dataclass
from typing import Any, Literal


class LLMProvider(abc.ABC):
    """Abstrakte Basisklasse fuer austauschbare LLM-Backend-Provider."""

    @abc.abstractmethod
    def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        """Generiert Text anhand des Prompts."""


@dataclass(frozen=True)
class MultipleChoiceOption:
    option_key: Literal["A", "B", "C", "D"]
    option_text: str
    is_correct: bool
    feedback_md: str | None = None


@dataclass(frozen=True)
class ReferenceAnswerKeyword:
    keyword: str
    normalized_keyword: str
    is_required: bool
    keyword_order: int


@dataclass(frozen=True)
class ReferenceAnswer:
    answer_text: str
    match_mode: Literal["exact_ci", "keyword_set"]
    normalized_answer: str | None = None
    min_keyword_hits: int | None = None
    feedback_md: str | None = None
    keywords: tuple[ReferenceAnswerKeyword, ...] = ()


@dataclass(frozen=True)
class Question:
    question_type: Literal["multiple_choice_single", "free_text"]
    prompt_md: str
    prompt_text: str
    source_excerpt_md: str
    explanation_md: str | None = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    points_max: int = 1
    options: tuple[MultipleChoiceOption, ...] = ()
    reference_answers: tuple[ReferenceAnswer, ...] = ()


@dataclass(frozen=True)
class QuestionBlock:
    questions: tuple[Question, ...]


class LLMValidationError(Exception):
    """Wird geworfen, wenn das LLM ein ungueltiges Format zurueckgibt."""


def validate_question_block(data: Any) -> QuestionBlock:
    if not isinstance(data, dict):
        raise LLMValidationError("Output muss ein JSON-Objekt sein.")

    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or not raw_questions:
        raise LLMValidationError("Feld 'questions' fehlt oder ist keine nichtleere Liste.")

    return QuestionBlock(questions=tuple(_parse_question(item) for item in raw_questions))


def _parse_question(raw_question: Any) -> Question:
    if not isinstance(raw_question, dict):
        raise LLMValidationError("Frage muss ein JSON-Objekt sein.")

    question_type = raw_question.get("question_type")
    if question_type not in ("multiple_choice_single", "free_text"):
        raise LLMValidationError(f"Ungueltiger question_type: {question_type}")

    prompt_md = _require_non_empty_string(raw_question.get("prompt_md"), "prompt_md")
    prompt_text = _require_non_empty_string(raw_question.get("prompt_text"), "prompt_text")
    source_excerpt_md = _require_non_empty_string(raw_question.get("source_excerpt_md"), "source_excerpt_md")

    explanation_md = raw_question.get("explanation_md")
    if explanation_md is not None:
        explanation_md = _require_non_empty_string(explanation_md, "explanation_md")

    difficulty = raw_question.get("difficulty", "medium")
    if difficulty not in ("easy", "medium", "hard"):
        raise LLMValidationError(f"Ungueltiger difficulty-Wert: {difficulty}")

    points_max = raw_question.get("points_max", 1)
    if not isinstance(points_max, int) or points_max < 1:
        raise LLMValidationError("points_max muss eine Ganzzahl >= 1 sein.")

    if question_type == "multiple_choice_single":
        options = _parse_options(raw_question.get("options"))
        if raw_question.get("reference_answers") not in (None, []):
            raise LLMValidationError("multiple_choice_single darf keine reference_answers enthalten.")
        return Question(
            question_type=question_type,
            prompt_md=prompt_md,
            prompt_text=prompt_text,
            source_excerpt_md=source_excerpt_md,
            explanation_md=explanation_md,
            difficulty=difficulty,
            points_max=points_max,
            options=options,
        )

    reference_answers = _parse_reference_answers(raw_question.get("reference_answers"))
    if raw_question.get("options") not in (None, []):
        raise LLMValidationError("free_text darf keine options enthalten.")
    return Question(
        question_type=question_type,
        prompt_md=prompt_md,
        prompt_text=prompt_text,
        source_excerpt_md=source_excerpt_md,
        explanation_md=explanation_md,
        difficulty=difficulty,
        points_max=points_max,
        reference_answers=reference_answers,
    )


def _parse_options(raw_options: Any) -> tuple[MultipleChoiceOption, ...]:
    if not isinstance(raw_options, list) or len(raw_options) != 4:
        raise LLMValidationError("multiple_choice_single erfordert genau 4 options.")

    expected_keys = ["A", "B", "C", "D"]
    options: list[MultipleChoiceOption] = []
    correct_count = 0

    for index, raw_option in enumerate(raw_options, start=1):
        if not isinstance(raw_option, dict):
            raise LLMValidationError("Option muss ein JSON-Objekt sein.")
        option_key = raw_option.get("option_key")
        if option_key != expected_keys[index - 1]:
            raise LLMValidationError("options muessen in der Reihenfolge A-D vorliegen.")
        option_text = _require_non_empty_string(raw_option.get("option_text"), "option_text")
        is_correct = raw_option.get("is_correct")
        if not isinstance(is_correct, bool):
            raise LLMValidationError("is_correct muss boolean sein.")
        if is_correct:
            correct_count += 1
        feedback_md = raw_option.get("feedback_md")
        if feedback_md is not None:
            feedback_md = _require_non_empty_string(feedback_md, "feedback_md")
        options.append(
            MultipleChoiceOption(
                option_key=option_key,
                option_text=option_text,
                is_correct=is_correct,
                feedback_md=feedback_md,
            )
        )

    if correct_count != 1:
        raise LLMValidationError("multiple_choice_single erfordert genau 1 korrekte Option.")

    return tuple(options)


def _parse_reference_answers(raw_answers: Any) -> tuple[ReferenceAnswer, ...]:
    if not isinstance(raw_answers, list) or not raw_answers:
        raise LLMValidationError("free_text erfordert mindestens 1 reference_answer.")

    answers: list[ReferenceAnswer] = []
    for raw_answer in raw_answers:
        if not isinstance(raw_answer, dict):
            raise LLMValidationError("reference_answer muss ein JSON-Objekt sein.")
        answer_text = _require_non_empty_string(raw_answer.get("answer_text"), "answer_text")
        match_mode = raw_answer.get("match_mode")
        if match_mode not in ("exact_ci", "keyword_set"):
            raise LLMValidationError(f"Ungueltiger match_mode: {match_mode}")

        normalized_answer = raw_answer.get("normalized_answer")
        if normalized_answer is not None:
            normalized_answer = _require_non_empty_string(normalized_answer, "normalized_answer")
        min_keyword_hits = raw_answer.get("min_keyword_hits")
        feedback_md = raw_answer.get("feedback_md")
        if feedback_md is not None:
            feedback_md = _require_non_empty_string(feedback_md, "feedback_md")
        raw_keywords = raw_answer.get("keywords", [])

        if match_mode == "exact_ci":
            if normalized_answer is None:
                raise LLMValidationError("exact_ci erfordert normalized_answer.")
            if min_keyword_hits is not None:
                raise LLMValidationError("exact_ci darf kein min_keyword_hits enthalten.")
            if raw_keywords not in (None, []):
                raise LLMValidationError("exact_ci darf keine keywords enthalten.")
            keywords: tuple[ReferenceAnswerKeyword, ...] = ()
        else:
            if not isinstance(min_keyword_hits, int) or min_keyword_hits < 1:
                raise LLMValidationError("keyword_set erfordert min_keyword_hits >= 1.")
            keywords = _parse_keywords(raw_keywords)
            if not any(keyword.is_required for keyword in keywords):
                raise LLMValidationError("keyword_set erfordert mindestens 1 required keyword.")

        answers.append(
            ReferenceAnswer(
                answer_text=answer_text,
                match_mode=match_mode,
                normalized_answer=normalized_answer,
                min_keyword_hits=min_keyword_hits,
                feedback_md=feedback_md,
                keywords=keywords,
            )
        )

    return tuple(answers)


def _parse_keywords(raw_keywords: Any) -> tuple[ReferenceAnswerKeyword, ...]:
    if not isinstance(raw_keywords, list) or not raw_keywords:
        raise LLMValidationError("keyword_set erfordert mindestens 1 keyword.")

    keywords: list[ReferenceAnswerKeyword] = []
    seen_normalized: set[str] = set()
    for index, raw_keyword in enumerate(raw_keywords, start=1):
        if not isinstance(raw_keyword, dict):
            raise LLMValidationError("keyword muss ein JSON-Objekt sein.")
        keyword = _require_non_empty_string(raw_keyword.get("keyword"), "keyword")
        normalized_keyword = _require_non_empty_string(
            raw_keyword.get("normalized_keyword"),
            "normalized_keyword",
        )
        if normalized_keyword in seen_normalized:
            raise LLMValidationError("normalized_keyword muss pro Antwort eindeutig sein.")
        seen_normalized.add(normalized_keyword)
        is_required = raw_keyword.get("is_required")
        if not isinstance(is_required, bool):
            raise LLMValidationError("is_required muss boolean sein.")
        keyword_order = raw_keyword.get("keyword_order")
        if keyword_order != index:
            raise LLMValidationError("keywords muessen lueckenlos bei 1 beginnen.")
        keywords.append(
            ReferenceAnswerKeyword(
                keyword=keyword,
                normalized_keyword=normalized_keyword,
                is_required=is_required,
                keyword_order=keyword_order,
            )
        )
    return tuple(keywords)


def _require_non_empty_string(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LLMValidationError(f"{field_name} fehlt oder ist leer.")
    return value.strip()


SYSTEM_PROMPT = (
    "Du erzeugst Quizfragen fuer eine Admin-Pipeline. Antworte ausschliesslich als JSON, "
    "ohne Markdown-Huelle, Einleitung oder Erklaerung ausserhalb des JSON-Objekts."
)

PROMPT_TEMPLATE = """
Erzeuge exakt {num_questions} Fragen aus dem folgenden Quelltext.

QUELLTEXT:
{text}

ANFORDERUNGEN:
- Verwende nur die Fragearten `multiple_choice_single` und `free_text`.
- Jede Frage muss `prompt_md`, `prompt_text`, `source_excerpt_md`, `difficulty` und `points_max` enthalten.
- `multiple_choice_single` muss genau 4 Optionen A-D mit genau 1 korrekten Option enthalten.
- `free_text` muss mindestens 1 `reference_answer` enthalten.
- `exact_ci` braucht `normalized_answer`.
- `keyword_set` braucht `min_keyword_hits` und mindestens 1 required keyword.

JSON-SCHEMA:
{{
  "questions": [
    {{
      "question_type": "multiple_choice_single",
      "prompt_md": "Warum verlaesst Abram seine Heimat?",
      "prompt_text": "Warum verlaesst Abram seine Heimat?",
      "source_excerpt_md": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
      "explanation_md": "Die Stelle betont Vertrauen auf Gottes Zusage.",
      "difficulty": "easy",
      "points_max": 1,
      "options": [
        {{"option_key": "A", "option_text": "Wegen einer Hungersnot", "is_correct": false}},
        {{"option_key": "B", "option_text": "Im Vertrauen auf Gottes Zusage", "is_correct": true}},
        {{"option_key": "C", "option_text": "Auf Befehl eines Koenigs", "is_correct": false}},
        {{"option_key": "D", "option_text": "Um eine Stadt zu gruenden", "is_correct": false}}
      ]
    }},
    {{
      "question_type": "free_text",
      "prompt_md": "Nenne den zentralen Gedanken der Berufung Abrams.",
      "prompt_text": "Nenne den zentralen Gedanken der Berufung Abrams.",
      "source_excerpt_md": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
      "explanation_md": "Die Antwort soll Vertrauen und Zusage treffen.",
      "difficulty": "medium",
      "points_max": 1,
      "reference_answers": [
        {{
          "answer_text": "Abram bricht auf, weil er Gottes Zusage vertraut.",
          "match_mode": "keyword_set",
          "min_keyword_hits": 2,
          "keywords": [
            {{"keyword": "vertraut", "normalized_keyword": "vertraut", "is_required": true, "keyword_order": 1}},
            {{"keyword": "Zusage", "normalized_keyword": "zusage", "is_required": true, "keyword_order": 2}}
          ]
        }}
      ]
    }}
  ]
}}
"""


class LLMAdapter:
    """Kapselt den LLMProvider und sorgt fuer die strikte Output-Validierung."""

    def __init__(self, provider: LLMProvider):
        self.provider = provider

    def generate_questions(self, text: str, num_questions: int = 3) -> QuestionBlock:
        prompt = PROMPT_TEMPLATE.format(text=text, num_questions=num_questions)
        raw_output = self.provider.generate_text(prompt=prompt, system_prompt=SYSTEM_PROMPT)
        clean_output = _strip_code_fences(raw_output)

        try:
            data = json.loads(clean_output)
        except json.JSONDecodeError as exc:
            raise LLMValidationError(
                f"Modell-Antwort ist kein gueltiges JSON: {exc}\nOutput war: {clean_output}"
            ) from exc

        return validate_question_block(data)


class MockLLMProvider(LLMProvider):
    """Dummy-Provider fuer lokale Tests ohne Runtime-LLM-Calls."""

    def __init__(self, mock_response: str):
        self.mock_response = mock_response

    def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        return self.mock_response


def _strip_code_fences(raw_output: str) -> str:
    clean_output = raw_output.strip()
    if clean_output.startswith("```json"):
        clean_output = clean_output[7:]
    elif clean_output.startswith("```"):
        clean_output = clean_output[3:]
    if clean_output.endswith("```"):
        clean_output = clean_output[:-3]
    return clean_output.strip()
