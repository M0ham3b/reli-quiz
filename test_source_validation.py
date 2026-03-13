"""
Tests fuer WI-004: Validierung und Normalisierung von Parser-Rohdaten.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from source_parser import BookInfo, ChapterInfo, NormalizedSourceDocument, Segment
from source_parser import parse_source_material
from source_validation import (
    ContentValidationError,
    NormalizedGenerationDocument,
    validate_and_normalize_documents,
)


def _make_document(
    *,
    chapter_slug: str,
    chapter_title: str,
    chapter_order: int,
    book_title: str = "Religionsbuch 5",
    book_order: int = 10,
    language: str = "de",
) -> NormalizedSourceDocument:
    book_slug = "religionsbuch-5"
    segments = [
        Segment(
            segment_public_id=f"segment:{book_slug}:{chapter_slug}:001",
            order_index=1,
            heading_level=2,
            heading_path=[chapter_title, "Erster Abschnitt"],
            segment_role="section",
            markdown_fragment="Text A",
            plain_text="Text A",
            char_count=6,
        ),
        Segment(
            segment_public_id=f"segment:{book_slug}:{chapter_slug}:002",
            order_index=2,
            heading_level=3,
            heading_path=[chapter_title, "Erster Abschnitt", "Unterabschnitt"],
            segment_role="subsection",
            markdown_fragment="Text B",
            plain_text="Text B",
            char_count=6,
        ),
    ]
    return NormalizedSourceDocument(
        schema_version=1,
        source_public_id=f"source:{book_slug}:{chapter_slug}",
        source_path=f"source-material/{book_slug}/{chapter_slug}.md",
        source_version="2026-03-10",
        source_checksum_sha256="a" * 64,
        language=language,
        book=BookInfo(slug=book_slug, title=book_title, order=book_order),
        chapter=ChapterInfo(slug=chapter_slug, title=chapter_title, order=chapter_order),
        summary="Kurzbeschreibung",
        tags=["abraham", "abraham", " vertrauen "],
        segments=segments,
    )


def test_validate_and_normalize_happy_path_is_deterministic() -> None:
    raw_docs = [
        _make_document(
            chapter_slug="zweites-kapitel",
            chapter_title="Zweites Kapitel",
            chapter_order=2,
        ),
        _make_document(
            chapter_slug="erstes-kapitel",
            chapter_title="Erstes Kapitel",
            chapter_order=1,
        ),
    ]

    normalized = validate_and_normalize_documents(raw_docs)

    assert len(normalized) == 2
    assert isinstance(normalized[0], NormalizedGenerationDocument)
    assert normalized[0].chapter.slug == "erstes-kapitel"
    assert normalized[1].chapter.slug == "zweites-kapitel"

    doc = normalized[0]
    assert doc.tags == ("abraham", "vertrauen")
    assert doc.segments[0].segment_public_id == "segment:religionsbuch-5:erstes-kapitel:001"
    assert doc.segments[1].segment_public_id == "segment:religionsbuch-5:erstes-kapitel:002"
    assert doc.segments[1].segment_role == "subsection"
    assert doc.segments[1].heading_path == [
        "Erstes Kapitel",
        "Erster Abschnitt",
        "Unterabschnitt",
    ]


def test_validate_and_normalize_reports_clear_book_consistency_error() -> None:
    doc_ok = _make_document(
        chapter_slug="erstes-kapitel",
        chapter_title="Erstes Kapitel",
        chapter_order=1,
        book_title="Religionsbuch 5",
    )
    doc_invalid = _make_document(
        chapter_slug="zweites-kapitel",
        chapter_title="Zweites Kapitel",
        chapter_order=2,
        book_title="Abweichender Titel",
    )

    try:
        validate_and_normalize_documents([doc_ok, doc_invalid])
        assert False, "Es wurde ein ContentValidationError erwartet."
    except ContentValidationError as exc:
        message = str(exc)
        assert "inkonsistente Buchmetadaten" in message
        assert "source-material/religionsbuch-5/zweites-kapitel.md" in message


def test_parse_and_validate_demo_sources_end_to_end() -> None:
    source_material = Path(__file__).parent / "source-material"

    if not source_material.exists():
        pytest.skip("source-material nicht vorhanden")

    raw_docs = parse_source_material(source_material)
    normalized = validate_and_normalize_documents(raw_docs)

    assert len(normalized) == 3
    informatik_doc = next(
        doc for doc in normalized if doc.source_public_id == "source:informatik-1:datenstrukturen-randfaelle"
    )
    assert informatik_doc.segments[1].heading_path == [
        "Datenstrukturen Randfaelle",
        "Listen und Arrays",
        "Tabellen als Datenstruktur",
    ]
