"""
Validierung und Normalisierung der Parser-Rohdaten.

Dieses Modul validiert geparste Quelldokumente gegen den SPEC-001/WI-001-
Kontrakt und erzeugt eine stabile Zwischenstruktur fuer die LLM-Generierung.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Literal

from source_parser import (
    BookInfo,
    ChapterInfo,
    NormalizedSourceDocument,
    Segment,
)


SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LANGUAGE_PATTERN = re.compile(r"^[a-z]{2}(?:-[A-Z]{2})?$")


class ContentValidationError(ValueError):
    """Validierungsfehler fuer Parser-Outputs."""

    def __init__(self, message: str, source_path: str | None = None) -> None:
        self.source_path = source_path
        prefix = f"[{source_path}] " if source_path else ""
        super().__init__(f"{prefix}{message}")


@dataclass(frozen=True)
class NormalizedGenerationDocument:
    """Stabile Zwischenstruktur fuer nachgelagerte Generierung."""

    schema_version: int
    source_public_id: str
    source_path: str
    source_version: str
    source_checksum_sha256: str
    language: str
    book: BookInfo
    chapter: ChapterInfo
    summary: str | None
    tags: tuple[str, ...]
    segments: tuple[Segment, ...]

    def to_source_document(self) -> NormalizedSourceDocument:
        """Kompatible Rueckwandlung auf das Parser-Datamodell."""
        return NormalizedSourceDocument(
            schema_version=self.schema_version,
            source_public_id=self.source_public_id,
            source_path=self.source_path,
            source_version=self.source_version,
            source_checksum_sha256=self.source_checksum_sha256,
            language=self.language,
            book=self.book,
            chapter=self.chapter,
            summary=self.summary,
            tags=list(self.tags),
            segments=list(self.segments),
        )

    def to_dict(self) -> dict[str, Any]:
        """Dictionary-Darstellung fuer JSON/Debugging."""
        return self.to_source_document().to_dict()


def validate_and_normalize_documents(
    raw_documents: Iterable[NormalizedSourceDocument],
) -> list[NormalizedGenerationDocument]:
    """Validiert und normalisiert Parser-Rohdaten deterministisch."""
    normalized_docs = [_normalize_document(doc) for doc in raw_documents]
    _validate_cross_document_rules(normalized_docs)
    return sorted(
        normalized_docs,
        key=lambda d: (
            d.book.order,
            d.chapter.order,
            d.book.slug,
            d.chapter.slug,
            d.source_public_id,
        ),
    )


def _normalize_document(doc: NormalizedSourceDocument) -> NormalizedGenerationDocument:
    source_path = getattr(doc, "source_path", None)
    if not isinstance(source_path, str) or not source_path:
        raise ContentValidationError("source_path muss gesetzt sein", source_path=None)

    _require(doc.schema_version == 1, "schema_version muss 1 sein", source_path)
    _require(_is_non_empty_str(doc.source_checksum_sha256), "source_checksum_sha256 fehlt", source_path)
    _require(_is_non_empty_str(doc.source_version), "source_version fehlt", source_path)
    _require(_is_non_empty_str(doc.language), "language fehlt", source_path)
    _require(bool(LANGUAGE_PATTERN.match(doc.language)), f"ungueltiger language-Code: {doc.language}", source_path)

    _validate_book(doc.book, source_path)
    _validate_chapter(doc.chapter, source_path)
    _validate_ids_and_path(doc, source_path)

    summary = doc.summary
    if summary is not None:
        _require(_is_non_empty_str(summary), "summary darf nicht leer sein", source_path)
        summary = summary.strip()

    tags = _normalize_tags(doc.tags, source_path)
    segments = _normalize_segments(doc, source_path)

    return NormalizedGenerationDocument(
        schema_version=doc.schema_version,
        source_public_id=doc.source_public_id,
        source_path=doc.source_path,
        source_version=doc.source_version,
        source_checksum_sha256=doc.source_checksum_sha256,
        language=doc.language,
        book=doc.book,
        chapter=doc.chapter,
        summary=summary,
        tags=tags,
        segments=segments,
    )


def _validate_book(book: BookInfo, source_path: str) -> None:
    _require(_is_non_empty_str(book.slug), "book.slug fehlt", source_path)
    _require(bool(SLUG_PATTERN.match(book.slug)), f"ungueltiger book.slug: {book.slug}", source_path)
    _require(_is_non_empty_str(book.title), "book.title darf nicht leer sein", source_path)
    _require(isinstance(book.order, int) and book.order >= 1, "book.order muss >= 1 sein", source_path)


def _validate_chapter(chapter: ChapterInfo, source_path: str) -> None:
    _require(_is_non_empty_str(chapter.slug), "chapter.slug fehlt", source_path)
    _require(bool(SLUG_PATTERN.match(chapter.slug)), f"ungueltiger chapter.slug: {chapter.slug}", source_path)
    _require(_is_non_empty_str(chapter.title), "chapter.title darf nicht leer sein", source_path)
    _require(
        isinstance(chapter.order, int) and chapter.order >= 1,
        "chapter.order muss >= 1 sein",
        source_path,
    )


def _validate_ids_and_path(doc: NormalizedSourceDocument, source_path: str) -> None:
    expected_source_id = f"source:{doc.book.slug}:{doc.chapter.slug}"
    _require(
        doc.source_public_id == expected_source_id,
        f"source_public_id muss '{expected_source_id}' sein, ist '{doc.source_public_id}'",
        source_path,
    )

    expected_path = f"source-material/{doc.book.slug}/{doc.chapter.slug}.md"
    normalized_path = Path(doc.source_path).as_posix()
    _require(
        normalized_path == expected_path,
        f"source_path muss '{expected_path}' sein, ist '{normalized_path}'",
        source_path,
    )


def _normalize_tags(raw_tags: Any, source_path: str) -> tuple[str, ...]:
    if raw_tags is None:
        return ()
    _require(isinstance(raw_tags, list), "tags muessen list[str] sein", source_path)

    tags: list[str] = []
    for idx, value in enumerate(raw_tags):
        _require(_is_non_empty_str(value), f"tags[{idx}] muss nichtleerer String sein", source_path)
        normalized = value.strip()
        if normalized not in tags:
            tags.append(normalized)
    return tuple(tags)


def _normalize_segments(
    doc: NormalizedSourceDocument, source_path: str
) -> tuple[Segment, ...]:
    _require(bool(doc.segments), "mindestens ein Segment ist erforderlich", source_path)

    sorted_segments = sorted(doc.segments, key=lambda s: s.order_index)
    normalized_segments: list[Segment] = []
    last_h2_heading: str | None = None
    expected_index = 1

    for raw_segment in sorted_segments:
        _require(
            raw_segment.order_index == expected_index,
            f"order_index muss lueckenlos bei 1 beginnen; erwartet {expected_index}, ist {raw_segment.order_index}",
            source_path,
        )

        heading_level = raw_segment.heading_level
        _require(heading_level in {1, 2, 3}, f"ungueltiger heading_level: {heading_level}", source_path)

        _require(
            _is_non_empty_str(raw_segment.markdown_fragment),
            f"Segment {expected_index}: markdown_fragment darf nicht leer sein",
            source_path,
        )
        _require(
            _is_non_empty_str(raw_segment.plain_text),
            f"Segment {expected_index}: plain_text darf nicht leer sein",
            source_path,
        )
        plain_text = " ".join(raw_segment.plain_text.split())
        _require(
            len(plain_text) == raw_segment.char_count,
            (
                f"Segment {expected_index}: char_count passt nicht zu plain_text "
                f"(erwartet {len(plain_text)}, ist {raw_segment.char_count})"
            ),
            source_path,
        )

        normalized_heading_path = _normalize_heading_path(
            raw_segment.heading_path,
            heading_level=heading_level,
            chapter_title=doc.chapter.title,
            last_h2_heading=last_h2_heading,
            source_path=source_path,
            order_index=expected_index,
        )
        if heading_level == 2:
            last_h2_heading = normalized_heading_path[1]

        segment_role: Literal["chapter_intro", "section", "subsection"] = _role_for_level(
            heading_level
        )
        segment_public_id = f"segment:{doc.book.slug}:{doc.chapter.slug}:{expected_index:03d}"

        normalized_segments.append(
            Segment(
                segment_public_id=segment_public_id,
                order_index=expected_index,
                heading_level=heading_level,
                heading_path=normalized_heading_path,
                segment_role=segment_role,
                markdown_fragment=raw_segment.markdown_fragment.strip(),
                plain_text=plain_text,
                char_count=len(plain_text),
            )
        )
        expected_index += 1

    return tuple(normalized_segments)


def _normalize_heading_path(
    raw_path: list[str],
    *,
    heading_level: int,
    chapter_title: str,
    last_h2_heading: str | None,
    source_path: str,
    order_index: int,
) -> list[str]:
    _require(isinstance(raw_path, list) and raw_path, f"Segment {order_index}: heading_path fehlt", source_path)
    for value in raw_path:
        _require(_is_non_empty_str(value), f"Segment {order_index}: heading_path enthaelt leere Werte", source_path)

    first = raw_path[0].strip()
    _require(
        first == chapter_title,
        (
            f"Segment {order_index}: heading_path[0] muss chapter.title '{chapter_title}' sein, "
            f"ist '{raw_path[0]}'"
        ),
        source_path,
    )

    if heading_level == 1:
        return [chapter_title]

    if heading_level == 2:
        title = raw_path[-1].strip()
        _require(title != chapter_title, f"Segment {order_index}: h2-Titel fehlt", source_path)
        return [chapter_title, title]

    _require(last_h2_heading is not None, f"Segment {order_index}: h3 ohne vorheriges h2-Segment", source_path)
    h3_title = raw_path[-1].strip()
    _require(h3_title not in {chapter_title, last_h2_heading}, f"Segment {order_index}: h3-Titel ungueltig", source_path)
    return [chapter_title, last_h2_heading, h3_title]


def _validate_cross_document_rules(
    documents: list[NormalizedGenerationDocument],
) -> None:
    books: dict[str, tuple[str, int, str]] = {}
    chapter_orders: dict[str, set[int]] = {}
    seen_source_ids: set[str] = set()
    seen_paths: set[str] = set()
    seen_chapters: set[tuple[str, str]] = set()

    for doc in documents:
        source_path = doc.source_path
        if doc.source_public_id in seen_source_ids:
            raise ContentValidationError(f"doppelte source_public_id: {doc.source_public_id}", source_path)
        seen_source_ids.add(doc.source_public_id)

        if doc.source_path in seen_paths:
            raise ContentValidationError(f"doppelter source_path: {doc.source_path}", source_path)
        seen_paths.add(doc.source_path)

        chapter_key = (doc.book.slug, doc.chapter.slug)
        if chapter_key in seen_chapters:
            raise ContentValidationError(
                f"doppelte Buch/Kapitel-Kombination: {doc.book.slug}/{doc.chapter.slug}",
                source_path,
            )
        seen_chapters.add(chapter_key)

        previous_book = books.get(doc.book.slug)
        current_book = (doc.book.title, doc.book.order, doc.language)
        if previous_book is None:
            books[doc.book.slug] = current_book
        elif previous_book != current_book:
            raise ContentValidationError(
                (
                    "inkonsistente Buchmetadaten fuer "
                    f"'{doc.book.slug}' (erwartet title/order/language={previous_book}, ist {current_book})"
                ),
                source_path,
            )

        used_orders = chapter_orders.setdefault(doc.book.slug, set())
        if doc.chapter.order in used_orders:
            raise ContentValidationError(
                f"chapter.order {doc.chapter.order} ist innerhalb von '{doc.book.slug}' nicht eindeutig",
                source_path,
            )
        used_orders.add(doc.chapter.order)


def _role_for_level(level: int) -> Literal["chapter_intro", "section", "subsection"]:
    if level == 1:
        return "chapter_intro"
    if level == 2:
        return "section"
    return "subsection"


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _require(condition: bool, message: str, source_path: str) -> None:
    if not condition:
        raise ContentValidationError(message, source_path)
