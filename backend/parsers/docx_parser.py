from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table


def extract_text_from_docx(filepath: str) -> dict:
    """
    Extract text from a .docx file.

    Returns a dict with:
        "text"     : str       — full extracted text, newline-separated
        "warnings" : list[str] — accessibility issues found (may be empty)
    """
    doc = Document(filepath)
    text_parts: list[str] = []
    warnings: list[str] = []
    table_count: int = 0

    # Walk raw XML body to preserve paragraph/table interleaving order,
    # which doc.paragraphs and doc.tables alone cannot guarantee.
    for child in doc.element.body:
        tag = child.tag

        if tag == qn("w:p"):
            para = Paragraph(child, doc)
            stripped = para.text.strip()
            if stripped:
                text_parts.append(stripped)

        elif tag == qn("w:tbl"):
            table_count += 1
            table = Table(child, doc)
            for row in table.rows:
                row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_texts:
                    text_parts.append("\t".join(row_texts))

    if table_count > 0:
        noun = "table" if table_count == 1 else "tables"
        warnings.append(
            f"FORMAT WARNING: Document contains {table_count} {noun}. "
            "Tables can confuse ATS parsers and screen readers. "
            "Consider replacing table-based layouts with plain text sections."
        )

    return {
        "text": "\n".join(text_parts),
        "warnings": warnings,
    }