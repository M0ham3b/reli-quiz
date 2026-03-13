"""
Tests für den Markdown-Source-Parser.

Abdeckung:
- Happy Path: Valide Markdown-Dateien werden korrekt geparst
- Parsing-Fehler: Ungültige Dateien erzeugen klare Fehlermeldungen
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from source_parser import (
    ParseError,
    SourceMaterialParser,
    ValidationError,
    parse_single_file,
    parse_source_material,
)


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def temp_source_dir():
    """Erstellt ein temporäres source-material-Verzeichnis."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def valid_markdown_content():
    """Gültiger Markdown-Inhalt für Tests."""
    return """---
schema_version: 1
book_slug: test-buch
book_title: Test Buch
book_order: 1
chapter_slug: test-kapitel
chapter_title: Test Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
summary: Ein Test-Kapitel.
tags: [test, demo]
---

# Test Kapitel

## Erster Abschnitt

Dies ist der Inhalt des ersten Abschnitts.

### Unterabschnitt

Hier ist ein Unterabschnitt mit mehr Details.

## Zweiter Abschnitt

Noch ein Abschnitt mit einer Liste:

- Punkt 1
- Punkt 2
"""


@pytest.fixture
def minimal_markdown_content():
    """Minimaler gültiger Markdown-Inhalt."""
    return """---
schema_version: 1
book_slug: minimal-buch
book_title: Minimal Buch
book_order: 1
chapter_slug: minimal-kapitel
chapter_title: Minimal Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Minimal Kapitel

## Ein Abschnitt

Nur ein Absatz.
"""


# ============================================================================
# Happy Path Tests
# ============================================================================


class TestHappyPath:
    """Tests für erfolgreiches Parsing."""

    def test_parse_valid_file(self, temp_source_dir, valid_markdown_content):
        """Eine valide Datei wird korrekt geparst."""
        # Arrange
        book_dir = temp_source_dir / "test-buch"
        book_dir.mkdir()
        md_file = book_dir / "test-kapitel.md"
        md_file.write_text(valid_markdown_content, encoding="utf-8")

        # Act
        parser = SourceMaterialParser(temp_source_dir)
        doc = parser.parse_file(md_file)

        # Assert
        assert doc.schema_version == 1
        assert doc.source_public_id == "source:test-buch:test-kapitel"
        assert doc.book.slug == "test-buch"
        assert doc.book.title == "Test Buch"
        assert doc.chapter.slug == "test-kapitel"
        assert doc.chapter.title == "Test Kapitel"
        assert doc.language == "de"
        assert doc.summary == "Ein Test-Kapitel."
        assert doc.tags == ["test", "demo"]
        assert len(doc.segments) == 3  # 2 sections + 1 subsection

    def test_parse_minimal_file(self, temp_source_dir, minimal_markdown_content):
        """Ein minimales Dokument wird korrekt geparst."""
        # Arrange
        book_dir = temp_source_dir / "minimal-buch"
        book_dir.mkdir()
        md_file = book_dir / "minimal-kapitel.md"
        md_file.write_text(minimal_markdown_content, encoding="utf-8")

        # Act
        doc = parse_single_file(md_file)

        # Assert
        assert doc.schema_version == 1
        assert doc.source_public_id == "source:minimal-buch:minimal-kapitel"
        assert len(doc.segments) == 1
        assert doc.segments[0].heading_level == 2
        assert doc.segments[0].segment_role == "section"
        assert doc.segments[0].heading_path == ["Minimal Kapitel", "Ein Abschnitt"]

    def test_segment_structure(self, temp_source_dir, valid_markdown_content):
        """Segmente haben korrekte Struktur."""
        # Arrange
        book_dir = temp_source_dir / "test-buch"
        book_dir.mkdir()
        md_file = book_dir / "test-kapitel.md"
        md_file.write_text(valid_markdown_content, encoding="utf-8")

        # Act
        doc = parse_single_file(md_file)

        # Assert
        # Segment 1: h2
        assert doc.segments[0].segment_public_id == "segment:test-buch:test-kapitel:001"
        assert doc.segments[0].order_index == 1
        assert doc.segments[0].heading_level == 2
        assert doc.segments[0].heading_path == ["Test Kapitel", "Erster Abschnitt"]
        assert doc.segments[0].segment_role == "section"
        assert "Dies ist der Inhalt" in doc.segments[0].plain_text
        assert doc.segments[0].char_count > 0

        # Segment 2: h3
        assert doc.segments[1].order_index == 2
        assert doc.segments[1].heading_level == 3
        assert doc.segments[1].heading_path == [
            "Test Kapitel",
            "Erster Abschnitt",
            "Unterabschnitt",
        ]
        assert doc.segments[1].segment_role == "subsection"

        # Segment 3: h2
        assert doc.segments[2].order_index == 3
        assert doc.segments[2].heading_level == 2
        assert doc.segments[2].heading_path == ["Test Kapitel", "Zweiter Abschnitt"]
        assert doc.segments[2].segment_role == "section"

    def test_plaintext_normalization(self, temp_source_dir):
        """Markdown wird korrekt zu Plaintext normalisiert."""
        # Arrange
        content = """---
schema_version: 1
book_slug: norm-buch
book_title: Norm Buch
book_order: 1
chapter_slug: norm-kapitel
chapter_title: Norm Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Norm Kapitel

## Abschnitt

Hier ist **fetter** und *kursiver* Text.

- Punkt A
- Punkt B

`code` und [Link](http://example.com)
"""
        book_dir = temp_source_dir / "norm-buch"
        book_dir.mkdir()
        md_file = book_dir / "norm-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act
        doc = parse_single_file(md_file)

        # Assert
        plain = doc.segments[0].plain_text
        assert "fetter" in plain
        assert "kursiver" in plain
        assert "**" not in plain  # Bold-Markup entfernt
        assert "*" not in plain or plain.count("*") == 0  # Italic-Markup entfernt
        assert "`" not in plain  # Code-Markup entfernt
        assert "Punkt A" in plain
        assert "Punkt B" in plain

    def test_parse_all_recursive(self, temp_source_dir):
        """Mehrere Dateien aus verschiedenen Unterverzeichnissen werden geparst."""
        # Arrange
        book1_dir = temp_source_dir / "buch-1"
        book1_dir.mkdir()
        (book1_dir / "kapitel-a.md").write_text("""---
schema_version: 1
book_slug: buch-1
book_title: Buch 1
book_order: 1
chapter_slug: kapitel-a
chapter_title: Kapitel A
chapter_order: 1
language: de
source_version: 1
---

# Kapitel A

## Abschnitt

Inhalt A.
""", encoding="utf-8")

        book2_dir = temp_source_dir / "buch-2"
        book2_dir.mkdir()
        (book2_dir / "kapitel-b.md").write_text("""---
schema_version: 1
book_slug: buch-2
book_title: Buch 2
book_order: 2
chapter_slug: kapitel-b
chapter_title: Kapitel B
chapter_order: 1
language: de
source_version: 1
---

# Kapitel B

## Abschnitt

Inhalt B.
""", encoding="utf-8")

        # Act
        docs = parse_source_material(temp_source_dir)

        # Assert
        assert len(docs) == 2
        public_ids = {d.source_public_id for d in docs}
        assert "source:buch-1:kapitel-a" in public_ids
        assert "source:buch-2:kapitel-b" in public_ids

    def test_checksum_calculation(self, temp_source_dir):
        """SHA256-Checksum wird korrekt berechnet."""
        # Arrange
        content = """---
schema_version: 1
book_slug: check-buch
book_title: Check Buch
book_order: 1
chapter_slug: check-kapitel
chapter_title: Check Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Check Kapitel

## Abschnitt

Test.
"""
        book_dir = temp_source_dir / "check-buch"
        book_dir.mkdir()
        md_file = book_dir / "check-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act
        doc = parse_single_file(md_file)

        # Assert
        assert len(doc.source_checksum_sha256) == 64  # SHA256 = 64 Hex-Zeichen
        assert all(c in "0123456789abcdef" for c in doc.source_checksum_sha256)

    def test_table_to_plaintext(self, temp_source_dir):
        """Tabellen werden zu Plaintext umgewandelt."""
        # Arrange
        content = """---
schema_version: 1
book_slug: table-buch
book_title: Table Buch
book_order: 1
chapter_slug: table-kapitel
chapter_title: Table Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Table Kapitel

## Mit Tabelle

| Spalte 1 | Spalte 2 |
| -------- | -------- |
| Wert A   | Wert B   |
| Wert C   | Wert D   |
"""
        book_dir = temp_source_dir / "table-buch"
        book_dir.mkdir()
        md_file = book_dir / "table-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act
        doc = parse_single_file(md_file)

        # Assert
        plain = doc.segments[0].plain_text
        assert "Spalte 1" in plain
        assert "Spalte 2" in plain
        assert "Wert A" in plain
        assert "Wert B" in plain


# ============================================================================
# Error Cases
# ============================================================================


class TestParsingErrors:
    """Tests für Parsing-Fehler."""

    def test_missing_frontmatter(self, temp_source_dir):
        """Fehlendes Frontmatter erzeugt Fehler."""
        # Arrange
        book_dir = temp_source_dir / "error-buch"
        book_dir.mkdir()
        md_file = book_dir / "error-kapitel.md"
        md_file.write_text("# Nur eine Überschrift\n\nOhne Frontmatter.", encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "Frontmatter" in str(exc_info.value)
        assert "error-kapitel.md" in str(exc_info.value)

    def test_invalid_heading_h4(self, temp_source_dir):
        """h4-Überschrift erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: error-buch
book_title: Error Buch
book_order: 1
chapter_slug: error-kapitel
chapter_title: Error Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Error Kapitel

## Gültig

Text.

#### Ungültig

Text unter h4.
"""
        book_dir = temp_source_dir / "error-buch"
        book_dir.mkdir()
        md_file = book_dir / "error-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "h4" in str(exc_info.value) or "Überschriftenebene" in str(exc_info.value)
        assert "error-kapitel.md" in str(exc_info.value)

    def test_wrong_first_heading(self, temp_source_dir):
        """Falsche erste Überschrift erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: error-buch
book_title: Error Buch
book_order: 1
chapter_slug: error-kapitel
chapter_title: Richtiger Titel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Falscher Titel

## Abschnitt

Text.
"""
        book_dir = temp_source_dir / "error-buch"
        book_dir.mkdir()
        md_file = book_dir / "error-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "Richtiger Titel" in str(exc_info.value)
        assert "error-kapitel.md" in str(exc_info.value)

    def test_missing_required_field(self, temp_source_dir):
        """Fehlendes Pflichtfeld erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: error-buch
book_title: Error Buch
book_order: 1
chapter_slug: error-kapitel
# chapter_title fehlt!
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Irgendwas

## Abschnitt

Text.
"""
        book_dir = temp_source_dir / "error-buch"
        book_dir.mkdir()
        md_file = book_dir / "error-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "chapter_title" in str(exc_info.value)
        assert "error-kapitel.md" in str(exc_info.value)

    def test_path_mismatch_book_slug(self, temp_source_dir):
        """Nicht übereinstimmender book_slug erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: falscher-slug
book_title: Error Buch
book_order: 1
chapter_slug: error-kapitel
chapter_title: Error Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Error Kapitel

## Abschnitt

Text.
"""
        book_dir = temp_source_dir / "korrekter-slug"
        book_dir.mkdir()
        md_file = book_dir / "error-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "book_slug" in str(exc_info.value)
        assert "falscher-slug" in str(exc_info.value)
        assert "korrekter-slug" in str(exc_info.value)

    def test_path_mismatch_chapter_slug(self, temp_source_dir):
        """Nicht übereinstimmender chapter_slug erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: error-buch
book_title: Error Buch
book_order: 1
chapter_slug: falscher-kapitel-slug
chapter_title: Error Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Error Kapitel

## Abschnitt

Text.
"""
        book_dir = temp_source_dir / "error-buch"
        book_dir.mkdir()
        md_file = book_dir / "korrekter-kapitel-name.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "chapter_slug" in str(exc_info.value)
        assert "falscher-kapitel-slug" in str(exc_info.value)
        assert "korrekter-kapitel-name" in str(exc_info.value)

    def test_invalid_slug_format(self, temp_source_dir):
        """Ungültiger Slug-Format erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: Ungültiger_Slug_Mit_Großbuchstaben
book_title: Error Buch
book_order: 1
chapter_slug: kapitel
chapter_title: Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Kapitel

## Abschnitt

Text.
"""
        book_dir = temp_source_dir / "Ungültiger_Slug_Mit_Großbuchstaben"
        book_dir.mkdir()
        md_file = book_dir / "kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "book_slug" in str(exc_info.value)
        assert "error-buch" not in str(exc_info.value)  # Sollte nicht den Pfad zeigen

    def test_empty_content_after_parsing(self, temp_source_dir):
        """Leerer Inhalt nach dem Parsen erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: error-buch
book_title: Error Buch
book_order: 1
chapter_slug: error-kapitel
chapter_title: Error Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Error Kapitel

## Abschnitt

   
"""  # Nur Whitespace im Abschnitt
        book_dir = temp_source_dir / "error-buch"
        book_dir.mkdir()
        md_file = book_dir / "error-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "inhaltlichen Abschnitte" in str(exc_info.value)

    def test_invalid_yaml(self, temp_source_dir):
        """Ungültiges YAML erzeugt Fehler."""
        # Arrange
        content = """---
schema_version: 1
book_slug: error-buch
book_title: "nicht abgeschlossene Zeichenkette
chapter_slug: kapitel
chapter_title: Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# Kapitel

## Abschnitt

Text.
"""
        book_dir = temp_source_dir / "error-buch"
        book_dir.mkdir()
        md_file = book_dir / "kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "YAML" in str(exc_info.value)


# ============================================================================
# Integration Tests mit echten Demo-Dateien
# ============================================================================


class TestWithDemoFiles:
    """Tests mit den echten Demo-Dateien aus source-material/."""

    def test_parse_religionsbuch(self):
        """Die Abraham-Datei wird korrekt geparst."""
        # Arrange
        source_material = Path(__file__).parent / "source-material"
        md_file = source_material / "religionsbuch-5" / "abraham-und-vertrauen.md"

        if not md_file.exists():
            pytest.skip("Demo-Datei nicht vorhanden")

        # Act
        doc = parse_single_file(md_file)

        # Assert
        assert doc.source_public_id == "source:religionsbuch-5:abraham-und-vertrauen"
        assert doc.book.title == "Religionsbuch 5"
        assert doc.chapter.title == "Abraham und Vertrauen"
        assert len(doc.segments) == 2
        assert doc.segments[0].heading_path == ["Abraham und Vertrauen", "Die Berufung Abrams"]

    def test_parse_biologie(self):
        """Die Photosynthese-Datei wird korrekt geparst."""
        # Arrange
        source_material = Path(__file__).parent / "source-material"
        md_file = source_material / "biologie-8" / "photosynthese.md"

        if not md_file.exists():
            pytest.skip("Demo-Datei nicht vorhanden")

        # Act
        doc = parse_single_file(md_file)

        # Assert
        assert doc.source_public_id == "source:biologie-8:photosynthese"
        assert doc.book.title == "Biologie 8. Klasse"
        assert doc.source_version == "2026-03-10"
        assert len(doc.segments) == 3  # 2 h2 + 1 h3

    def test_source_version_yaml_date_is_normalized_to_string(self, temp_source_dir):
        """YAML-Datumswerte fuer source_version werden auf den Vertragstyp String normalisiert."""
        content = """---
schema_version: 1
book_slug: yaml-buch
book_title: YAML Buch
book_order: 1
chapter_slug: yaml-kapitel
chapter_title: YAML Kapitel
chapter_order: 1
language: de
source_version: 2026-03-10
---

# YAML Kapitel

## Abschnitt

Text.
"""
        book_dir = temp_source_dir / "yaml-buch"
        book_dir.mkdir()
        md_file = book_dir / "yaml-kapitel.md"
        md_file.write_text(content, encoding="utf-8")

        doc = parse_single_file(md_file)

        assert doc.source_version == "2026-03-10"

    def test_parse_all_demo_files(self):
        """Alle Demo-Dateien unter source-material werden zusammen geparst."""
        # Arrange
        source_material = Path(__file__).parent / "source-material"

        if not source_material.exists():
            pytest.skip("source-material nicht vorhanden")

        # Act
        docs = parse_source_material(source_material)

        # Assert
        assert len(docs) == 3
        public_ids = {doc.source_public_id for doc in docs}
        assert "source:religionsbuch-5:abraham-und-vertrauen" in public_ids
        assert "source:biologie-8:photosynthese" in public_ids
        assert "source:informatik-1:datenstrukturen-randfaelle" in public_ids

    def test_invalid_hierarchy_throws_error(self):
        """Die invalid-hierarchy Datei erzeugt einen Parsing-Fehler."""
        # Arrange
        md_file = Path(__file__).parent / "test-fixtures" / "invalid-hierarchy.md"

        if not md_file.exists():
            pytest.skip("Demo-Datei nicht vorhanden")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            parse_single_file(md_file)
        
        assert "h4" in str(exc_info.value) or "Überschriftenebene" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
