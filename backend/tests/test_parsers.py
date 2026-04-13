import sys
import pathlib
import tempfile

import pytest

BACKEND_DIR = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from parsers.pdf_parser import extract_text_from_pdf
from parsers.docx_parser import extract_text_from_docx
from parsers.text_parser import extract_text_from_txt


# ---------------------------------------------------------------------------
# Fixture builders
# ---------------------------------------------------------------------------

def _make_single_column_pdf(path: str) -> None:
    import fitz
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 100), "Name: Alice Example", fontsize=12)
    page.insert_text((72, 120), "Email: alice@example.com", fontsize=12)
    page.insert_text((72, 140), "Skills: Python, Flask, SQL", fontsize=12)
    doc.save(path)
    doc.close()


def _make_two_column_pdf(path: str) -> None:
    import fitz
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    # Right column inserted first in the content stream — the sorter must correct this
    page.insert_text((310, 100), "RIGHT COLUMN", fontsize=12)
    page.insert_text((310, 120), "Skill: Data Analysis", fontsize=12)
    page.insert_text((310, 140), "Skill: Machine Learning", fontsize=12)
    page.insert_text((72, 100), "LEFT COLUMN", fontsize=12)
    page.insert_text((72, 120), "Job: Software Engineer", fontsize=12)
    page.insert_text((72, 140), "Job: Data Scientist", fontsize=12)
    doc.save(path)
    doc.close()


def _make_docx_with_table(path: str) -> None:
    from docx import Document
    doc = Document()
    doc.add_paragraph("Introduction paragraph before the table.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Cell A1"
    table.cell(0, 1).text = "Cell B1"
    table.cell(1, 0).text = "Cell A2"
    table.cell(1, 1).text = "Cell B2"
    doc.add_paragraph("Conclusion paragraph after the table.")
    doc.save(path)


def _make_txt_with_bom_and_spaces(path: str) -> None:
    content = (
        "\ufeff"
        "  Name: Bob Example  \r\n"
        "\r\n"
        "\r\n"
        "\r\n"
        "  Skills: Python  \r\n"
        "  \r\n"
        "  Location: London  \r\n"
    )
    with open(path, "wb") as fh:
        fh.write(content.encode("utf-8"))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestPDFParser:

    def test_single_column_clean_extraction(self, tmp_path):
        pdf_path = str(tmp_path / "single_col.pdf")
        _make_single_column_pdf(pdf_path)
        result = extract_text_from_pdf(pdf_path)

        assert "Alice Example" in result
        assert "alice@example.com" in result
        assert "Python" in result
        assert result.index("Alice Example") < result.index("Python")

    def test_two_column_left_before_right(self, tmp_path):
        pdf_path = str(tmp_path / "two_col.pdf")
        _make_two_column_pdf(pdf_path)
        result = extract_text_from_pdf(pdf_path)

        assert "LEFT COLUMN" in result
        assert "RIGHT COLUMN" in result
        assert result.index("LEFT COLUMN") < result.index("RIGHT COLUMN"), (
            "Reading order bug: RIGHT COLUMN appeared before LEFT COLUMN"
        )


class TestDocxParser:

    def test_table_content_extracted_and_warning_flagged(self, tmp_path):
        docx_path = str(tmp_path / "with_table.docx")
        _make_docx_with_table(docx_path)
        result = extract_text_from_docx(docx_path)

        assert isinstance(result, dict)
        assert "text" in result
        assert "warnings" in result

        for cell in ("Cell A1", "Cell B1", "Cell A2", "Cell B2"):
            assert cell in result["text"]

        assert "Introduction paragraph" in result["text"]
        assert "Conclusion paragraph" in result["text"]

        assert len(result["warnings"]) > 0
        warning_text = " ".join(result["warnings"])
        assert "FORMAT WARNING" in warning_text
        assert "table" in warning_text.lower()


class TestTextParser:

    def test_bom_stripping_and_whitespace_normalisation(self, tmp_path):
        txt_path = str(tmp_path / "messy.txt")
        _make_txt_with_bom_and_spaces(txt_path)
        result = extract_text_from_txt(txt_path)

        assert not result.startswith("\ufeff")
        assert result.startswith("Name:")

        for line in result.split("\n"):
            assert line == line.strip()

        assert "\n\n\n" not in result
        assert "Bob Example" in result
        assert "Python" in result
        assert "London" in result