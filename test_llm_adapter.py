from __future__ import annotations

import pytest

from llm_adapter import LLMAdapter, LLMValidationError, MockLLMProvider, QuestionBlock


VALID_JSON = """
{
  "questions": [
    {
      "question_type": "multiple_choice_single",
      "prompt_md": "Warum verlaesst Abram seine Heimat?",
      "prompt_text": "Warum verlaesst Abram seine Heimat?",
      "source_excerpt_md": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
      "explanation_md": "Die Stelle betont Vertrauen.",
      "difficulty": "easy",
      "points_max": 1,
      "options": [
        {"option_key": "A", "option_text": "Hungersnot", "is_correct": false},
        {"option_key": "B", "option_text": "Gottes Zusage", "is_correct": true},
        {"option_key": "C", "option_text": "Koenig", "is_correct": false},
        {"option_key": "D", "option_text": "Stadtgruendung", "is_correct": false}
      ]
    },
    {
      "question_type": "free_text",
      "prompt_md": "Nenne den Kerngedanken der Berufung Abrams.",
      "prompt_text": "Nenne den Kerngedanken der Berufung Abrams.",
      "source_excerpt_md": "Abram verlaesst seine Heimat im Vertrauen auf Gottes Zusage.",
      "explanation_md": "Die Antwort soll Vertrauen und Zusage treffen.",
      "difficulty": "medium",
      "points_max": 1,
      "reference_answers": [
        {
          "answer_text": "Abram bricht auf, weil er Gottes Zusage vertraut.",
          "match_mode": "keyword_set",
          "min_keyword_hits": 2,
          "keywords": [
            {"keyword": "vertraut", "normalized_keyword": "vertraut", "is_required": true, "keyword_order": 1},
            {"keyword": "Zusage", "normalized_keyword": "zusage", "is_required": true, "keyword_order": 2}
          ]
        }
      ]
    }
  ]
}
"""


def test_valid_json_output_matches_spec_contract():
    provider = MockLLMProvider(VALID_JSON)
    adapter = LLMAdapter(provider)

    result = adapter.generate_questions("dummy text")

    assert isinstance(result, QuestionBlock)
    assert len(result.questions) == 2
    assert result.questions[0].question_type == "multiple_choice_single"
    assert len(result.questions[0].options) == 4
    assert result.questions[0].options[1].option_key == "B"
    assert result.questions[1].question_type == "free_text"
    assert result.questions[1].reference_answers[0].match_mode == "keyword_set"
    assert result.questions[1].reference_answers[0].keywords[0].is_required is True


def test_invalid_json():
    provider = MockLLMProvider("Das ist kein JSON")
    adapter = LLMAdapter(provider)

    with pytest.raises(LLMValidationError, match="kein gueltiges JSON"):
        adapter.generate_questions("dummy text")


def test_missing_questions_field():
    provider = MockLLMProvider('{"wrong_key": []}')
    adapter = LLMAdapter(provider)

    with pytest.raises(LLMValidationError, match="Feld 'questions' fehlt oder ist keine nichtleere Liste"):
        adapter.generate_questions("dummy text")


def test_invalid_question_type():
    provider = MockLLMProvider(
        '{"questions": [{"question_type": "multiple_choice", "prompt_md": "x", "prompt_text": "x", "source_excerpt_md": "x"}]}'
    )
    adapter = LLMAdapter(provider)

    with pytest.raises(LLMValidationError, match="Ungueltiger question_type"):
        adapter.generate_questions("dummy text")


def test_multiple_choice_requires_exactly_four_options_and_one_correct():
    provider = MockLLMProvider(
        """
        {
          "questions": [
            {
              "question_type": "multiple_choice_single",
              "prompt_md": "Frage?",
              "prompt_text": "Frage?",
              "source_excerpt_md": "Text",
              "options": [
                {"option_key": "A", "option_text": "1", "is_correct": false},
                {"option_key": "B", "option_text": "2", "is_correct": false},
                {"option_key": "C", "option_text": "3", "is_correct": false},
                {"option_key": "D", "option_text": "4", "is_correct": false}
              ]
            }
          ]
        }
        """
    )
    adapter = LLMAdapter(provider)

    with pytest.raises(LLMValidationError, match="genau 1 korrekte Option"):
        adapter.generate_questions("dummy text")


def test_free_text_requires_reference_answers():
    provider = MockLLMProvider(
        """
        {
          "questions": [
            {
              "question_type": "free_text",
              "prompt_md": "Frage?",
              "prompt_text": "Frage?",
              "source_excerpt_md": "Text",
              "reference_answers": []
            }
          ]
        }
        """
    )
    adapter = LLMAdapter(provider)

    with pytest.raises(LLMValidationError, match="mindestens 1 reference_answer"):
        adapter.generate_questions("dummy text")


def test_keyword_set_requires_required_keyword():
    provider = MockLLMProvider(
        """
        {
          "questions": [
            {
              "question_type": "free_text",
              "prompt_md": "Frage?",
              "prompt_text": "Frage?",
              "source_excerpt_md": "Text",
              "reference_answers": [
                {
                  "answer_text": "Antwort",
                  "match_mode": "keyword_set",
                  "min_keyword_hits": 1,
                  "keywords": [
                    {"keyword": "test", "normalized_keyword": "test", "is_required": false, "keyword_order": 1}
                  ]
                }
              ]
            }
          ]
        }
        """
    )
    adapter = LLMAdapter(provider)

    with pytest.raises(LLMValidationError, match="mindestens 1 required keyword"):
        adapter.generate_questions("dummy text")


def test_markdown_json_cleanup():
    provider = MockLLMProvider(f"```json\n{VALID_JSON}\n```")
    adapter = LLMAdapter(provider)

    result = adapter.generate_questions("dummy text")
    assert len(result.questions) == 2
