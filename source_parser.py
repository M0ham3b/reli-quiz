"""
Markdown-Parser für source-material/

Liest Markdown-Dateien aus source-material/ rekursiv ein und
wandelt sie in eine strukturierte Rohrepräsentation um.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal

import yaml


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class ParseError(Exception):
    """Fehler beim Parsen einer Markdown-Quelldatei."""

    def __init__(self, message: str, source_path: str | None = None) -> None:
        self.source_path = source_path
        prefix = f"[{source_path}] " if source_path else ""
        super().__init__(f"{prefix}{message}")


class ValidationError(ParseError):
    """Validierungsfehler beim Parsen."""
    pass


# ---------------------------------------------------------------------------
# Datenmodelle
# ---------------------------------------------------------------------------


@dataclass
class BookInfo:
    """Informationen zum Buch."""
    slug: str
    title: str
    order: int


@dataclass
class ChapterInfo:
    """Informationen zum Kapitel."""
    slug: str
    title: str
    order: int


@dataclass
class Segment:
    """Ein Segment (Abschnitt) des Dokuments."""
    segment_public_id: str
    order_index: int
    heading_level: int
    heading_path: list[str]
    segment_role: Literal["chapter_intro", "section", "subsection"]
    markdown_fragment: str
    plain_text: str
    char_count: int


@dataclass
class NormalizedSourceDocument:
    """Normalisierte Rohrepräsentation einer Quelldatei."""
    schema_version: int
    source_public_id: str
    source_path: str
    source_version: str
    source_checksum_sha256: str
    language: str
    book: BookInfo
    chapter: ChapterInfo
    summary: str | None
    tags: list[str]
    segments: list[Segment] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Konvertiert das Dokument in ein Dictionary."""
        return {
            "schema_version": self.schema_version,
            "source_public_id": self.source_public_id,
            "source_path": self.source_path,
            "source_version": self.source_version,
            "source_checksum_sha256": self.source_checksum_sha256,
            "language": self.language,
            "book": {
                "slug": self.book.slug,
                "title": self.book.title,
                "order": self.book.order,
            },
            "chapter": {
                "slug": self.chapter.slug,
                "title": self.chapter.title,
                "order": self.chapter.order,
            },
            "summary": self.summary,
            "tags": self.tags,
            "segments": [
                {
                    "segment_public_id": s.segment_public_id,
                    "order_index": s.order_index,
                    "heading_level": s.heading_level,
                    "heading_path": s.heading_path,
                    "segment_role": s.segment_role,
                    "markdown_fragment": s.markdown_fragment,
                    "plain_text": s.plain_text,
                    "char_count": s.char_count,
                }
                for s in self.segments
            ],
        }


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


class SourceMaterialParser:
    """Parser für Markdown-Quelldateien."""

    # Regex für Frontmatter-Extraktion
    FRONTMATTER_PATTERN = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
    
    # Erlaubte Heading-Level
    VALID_HEADING_LEVELS = {1, 2, 3}
    
    # Pflichtfelder im Frontmatter
    REQUIRED_FRONTMATTER_FIELDS = {
        "schema_version",
        "book_slug",
        "book_title",
        "book_order",
        "chapter_slug",
        "chapter_title",
        "chapter_order",
        "language",
        "source_version",
    }

    def __init__(self, source_material_path: Path | str) -> None:
        """Initialisiert den Parser mit dem Basis-Pfad."""
        self.source_material_path = Path(source_material_path)

    def parse_all(self) -> list[NormalizedSourceDocument]:
        """Parst alle Markdown-Dateien rekursiv."""
        documents: list[NormalizedSourceDocument] = []
        
        if not self.source_material_path.exists():
            raise ParseError(
                f"Verzeichnis nicht gefunden: {self.source_material_path}",
                str(self.source_material_path),
            )

        for md_file in sorted(self.source_material_path.rglob("*.md")):
            try:
                doc = self.parse_file(md_file)
                documents.append(doc)
            except ParseError:
                raise
            except Exception as e:
                raise ParseError(
                    f"Unerwarteter Fehler beim Parsen: {e}",
                    str(md_file.relative_to(self.source_material_path)),
                ) from e

        return documents

    def parse_file(self, file_path: Path | str) -> NormalizedSourceDocument:
        """Parst eine einzelne Markdown-Datei."""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise ParseError(
                f"Datei nicht gefunden: {file_path}",
                str(file_path.relative_to(self.source_material_path)) if self.source_material_path in file_path.parents else str(file_path),
            )

        raw_content = file_path.read_text(encoding="utf-8")
        relative_path = file_path.relative_to(self.source_material_path)
        
        return self.parse_content(raw_content, str(relative_path))

    def parse_content(
        self, raw_content: str, source_path: str
    ) -> NormalizedSourceDocument:
        """Parst den Inhalt einer Markdown-Datei."""
        # Checksum berechnen
        source_checksum = hashlib.sha256(raw_content.encode("utf-8")).hexdigest()

        # Frontmatter extrahieren
        frontmatter, body = self._extract_frontmatter(raw_content, source_path)
        frontmatter = self._normalize_frontmatter(frontmatter)

        # Frontmatter validieren
        self._validate_frontmatter(frontmatter, source_path)

        # Pfade validieren
        self._validate_path_consistency(frontmatter, source_path)

        # Body parsen und Segmente extrahieren
        segments = self._parse_body(body, frontmatter, source_path)

        # Öffentliche IDs erstellen
        book_slug = frontmatter["book_slug"]
        chapter_slug = frontmatter["chapter_slug"]
        source_public_id = f"source:{book_slug}:{chapter_slug}"

        return NormalizedSourceDocument(
            schema_version=frontmatter["schema_version"],
            source_public_id=source_public_id,
            source_path=f"source-material/{source_path}",
            source_version=frontmatter["source_version"],
            source_checksum_sha256=source_checksum,
            language=frontmatter["language"],
            book=BookInfo(
                slug=book_slug,
                title=frontmatter["book_title"],
                order=frontmatter["book_order"],
            ),
            chapter=ChapterInfo(
                slug=chapter_slug,
                title=frontmatter["chapter_title"],
                order=frontmatter["chapter_order"],
            ),
            summary=frontmatter.get("summary"),
            tags=frontmatter.get("tags", []),
            segments=segments,
        )

    def _extract_frontmatter(
        self, content: str, source_path: str
    ) -> tuple[dict[str, Any], str]:
        """Extrahiert YAML-Frontmatter und Body aus dem Content."""
        match = self.FRONTMATTER_PATTERN.match(content)
        
        if not match:
            raise ValidationError(
                "Kein gültiges YAML-Frontmatter gefunden (erwartet: ---\n...\n---\n)",
                source_path,
            )

        yaml_content, body = match.groups()

        try:
            frontmatter = yaml.safe_load(yaml_content)
        except yaml.YAMLError as e:
            raise ValidationError(
                f"Ungültiges YAML im Frontmatter: {e}",
                source_path,
            ) from e

        if not isinstance(frontmatter, dict):
            raise ValidationError(
                "Frontmatter muss ein YAML-Objekt sein",
                source_path,
            )

        return frontmatter, body

    def _normalize_frontmatter(self, frontmatter: dict[str, Any]) -> dict[str, Any]:
        """Normalisiert YAML-Skalare auf die im Vertrag erwarteten Python-Typen."""
        normalized = dict(frontmatter)
        source_version = normalized.get("source_version")
        if isinstance(source_version, datetime):
            normalized["source_version"] = source_version.date().isoformat()
        elif isinstance(source_version, date):
            normalized["source_version"] = source_version.isoformat()
        return normalized

    def _validate_frontmatter(
        self, frontmatter: dict[str, Any], source_path: str
    ) -> None:
        """Validiert die Pflichtfelder im Frontmatter."""
        missing = self.REQUIRED_FRONTMATTER_FIELDS - set(frontmatter.keys())
        
        if missing:
            raise ValidationError(
                f"Fehlende Pflichtfelder im Frontmatter: {sorted(missing)}",
                source_path,
            )

        # Typ-Validierungen
        if frontmatter["schema_version"] != 1:
            raise ValidationError(
                f"schema_version muss 1 sein, ist: {frontmatter['schema_version']}",
                source_path,
            )

        if not isinstance(frontmatter["book_order"], int) or frontmatter["book_order"] < 1:
            raise ValidationError(
                f"book_order muss eine Ganzzahl >= 1 sein",
                source_path,
            )

        if not isinstance(frontmatter["chapter_order"], int) or frontmatter["chapter_order"] < 1:
            raise ValidationError(
                f"chapter_order muss eine Ganzzahl >= 1 sein",
                source_path,
            )

        # Slug-Validierung (lowercase ASCII nach ^[a-z0-9]+(?:-[a-z0-9]+)*$)
        slug_pattern = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        
        for slug_field in ["book_slug", "chapter_slug"]:
            slug = frontmatter[slug_field]
            if not isinstance(slug, str) or not slug_pattern.match(slug):
                raise ValidationError(
                    f"{slug_field} muss ein gültiger ASCII-Slug sein (z.B. 'mein-buch-1')",
                    source_path,
                )

    def _validate_path_consistency(
        self, frontmatter: dict[str, Any], source_path: str
    ) -> None:
        """Validiert, dass book_slug und chapter_slug mit dem Dateipfad übereinstimmen."""
        path_parts = Path(source_path).parts
        
        if len(path_parts) != 2:
            raise ValidationError(
                f"Ungültiger Dateipfad (erwartet: book_slug/chapter_slug.md), ist: {source_path}",
                source_path,
            )

        dir_book_slug = path_parts[0]
        file_chapter_slug = Path(path_parts[1]).stem

        if frontmatter["book_slug"] != dir_book_slug:
            raise ValidationError(
                f"book_slug '{frontmatter['book_slug']}' stimmt nicht mit Verzeichnis "
                f"'{dir_book_slug}' überein",
                source_path,
            )

        if frontmatter["chapter_slug"] != file_chapter_slug:
            raise ValidationError(
                f"chapter_slug '{frontmatter['chapter_slug']}' stimmt nicht mit Dateinamen "
                f"'{file_chapter_slug}' überein",
                source_path,
            )

    def _parse_body(
        self,
        body: str,
        frontmatter: dict[str, Any],
        source_path: str,
    ) -> list[Segment]:
        """Parst den Markdown-Body und extrahiert Segmente."""
        lines = body.split("\n")
        segments: list[Segment] = []
        
        current_heading_level = 0
        current_heading_path: list[str] = []
        current_content_lines: list[str] = []
        
        book_slug = frontmatter["book_slug"]
        chapter_slug = frontmatter["chapter_slug"]
        chapter_title = frontmatter["chapter_title"]

        def flush_segment() -> None:
            """Erstellt ein Segment aus den gesammelten Inhalten."""
            nonlocal current_content_lines
            
            if not current_content_lines:
                return

            # Content zusammenfügen und normalisieren
            markdown_fragment = "\n".join(current_content_lines).strip()
            plain_text = self._markdown_to_plaintext(markdown_fragment)
            
            if not plain_text:
                return

            segment_id = f"segment:{book_slug}:{chapter_slug}:{len(segments)+1:03d}"
            
            # Segment-Rolle bestimmen
            if current_heading_level == 0:
                role = "chapter_intro"
            elif current_heading_level == 2:
                role = "section"
            else:  # level 3
                role = "subsection"

            segments.append(Segment(
                segment_public_id=segment_id,
                order_index=len(segments) + 1,
                heading_level=max(current_heading_level, 1),
                heading_path=list(current_heading_path),
                segment_role=role,
                markdown_fragment=markdown_fragment,
                plain_text=plain_text,
                char_count=len(plain_text),
            ))
            
            current_content_lines = []

        # Erste Überschrift muss # chapter_title sein
        found_first_heading = False
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            # Prüfe auf Heading
            heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
            
            if heading_match:
                hashes, title = heading_match.groups()
                level = len(hashes)
                title = title.strip()

                # Erste Überschrift prüfen
                if not found_first_heading:
                    if level != 1 or title != chapter_title:
                        raise ValidationError(
                            f"Erste Überschrift muss '# {chapter_title}' sein, "
                            f"gefunden: '{line.strip()}'",
                            source_path,
                        )
                    found_first_heading = True
                    current_heading_path = [chapter_title]
                    i += 1
                    continue

                # Ungültige Heading-Level prüfen (nur 2 und 3 erlaubt nach der ersten)
                if level not in self.VALID_HEADING_LEVELS:
                    raise ValidationError(
                        f"Ungültige Überschriftenebene (h{level}): '{line.strip()}'. "
                        f"Nur h1, h2 und h3 sind erlaubt.",
                        source_path,
                    )

                # Vorheriges Segment speichern
                flush_segment()

                # Heading-Pfad aktualisieren
                if level == 2:
                    current_heading_path = [chapter_title, title]
                elif level == 3:
                    if len(current_heading_path) < 2:
                        # h3 ohne vorherige h2
                        current_heading_path = [chapter_title, "", title]
                    else:
                        current_heading_path = [
                            current_heading_path[0],
                            current_heading_path[1],
                            title,
                        ]

                current_heading_level = level
                
            elif found_first_heading:
                # Content sammeln (aber nicht die erste h1-Überschrift)
                current_content_lines.append(line)
            
            i += 1

        # Letztes Segment speichern
        flush_segment()

        # Validierung: Es muss mindestens ein Segment geben
        if not segments:
            raise ValidationError(
                "Keine inhaltlichen Abschnitte gefunden",
                source_path,
            )

        return segments

    def _markdown_to_plaintext(self, markdown: str) -> str:
        """Wandelt Markdown-Fragment in normalisierten Plaintext um."""
        text = markdown
        
        # Listen-Marker entfernen (-, *, 1.)
        text = re.sub(r"^[\s]*[-*]\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"^[\s]*\d+\.\s+", "", text, flags=re.MULTILINE)
        
        # Tabellen zu Text umwandeln (einfache Heuristik)
        lines = text.split("\n")
        filtered_lines = []
        in_table = False
        
        for line in lines:
            # Tabellen-Trennzeilen überspringen (|----|----|)
            if re.match(r"^\s*\|[-:|\s]+\|\s*$", line):
                in_table = True
                continue
            
            # Tabellen-Zeilen verarbeiten
            if "|" in line:
                in_table = True
                # | Zelle1 | Zelle2 | -> Zelle1, Zelle2
                cells = [c.strip() for c in line.split("|")]
                cells = [c for c in cells if c]  # Leere entfernen
                if cells:
                    filtered_lines.append(", ".join(cells))
            else:
                in_table = False
                filtered_lines.append(line)
        
        text = "\n".join(filtered_lines)
        
        # Inline-Markup entfernen
        text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)  # **bold**
        text = re.sub(r"\*([^*]+)\*", r"\1", text)      # *italic*
        text = re.sub(r"`([^`]+)`", r"\1", text)        # `code`
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # [text](link)
        
        # Whitespace normalisieren
        text = " ".join(text.split())  # Mehrfache Whitespace -> ein Leerzeichen
        
        return text.strip()


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------


def parse_source_material(source_material_path: Path | str) -> list[NormalizedSourceDocument]:
    """Parst alle Markdown-Dateien im source-material-Verzeichnis."""
    parser = SourceMaterialParser(source_material_path)
    return parser.parse_all()


def parse_single_file(file_path: Path | str) -> NormalizedSourceDocument:
    """Parst eine einzelne Markdown-Datei."""
    file_path = Path(file_path)
    parser = SourceMaterialParser(file_path.parent.parent)
    return parser.parse_file(file_path)
