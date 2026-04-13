# This module contains the main logic for handling file uploads and parsing.
# It detects the file type, saves it to a temporary location, and calls the appropriate parser.

import os
import tempfile

from backend.parsers.pdf_parser import extract_text_from_pdf
from backend.parsers.docx_parser import extract_text_from_docx
from backend.parsers.text_parser import extract_text_from_txt


def handle_file(file):
    """
    Accepts a Flask uploaded file object.
    Detects its type, calls the correct parser, and returns a dict:
        {"text": str, "parser_warnings": list}
    On failure returns:
        {"error": str}
    """

    filename = file.filename.lower()

    if filename.endswith(".doc") and not filename.endswith(".docx"):
        return {
            "error": "legacy_doc_not_supported"
        }

    if filename.endswith(".pdf"):
        return _parse_with_temp_file(file, ".pdf", _run_pdf_parser)

    if filename.endswith(".docx"):
        return _parse_with_temp_file(file, ".docx", _run_docx_parser)

    if filename.endswith(".txt"):
        return _parse_with_temp_file(file, ".txt", _run_text_parser)

    return {
        "error": "unsupported_file_type"
    }


def _parse_with_temp_file(file, suffix, parser_func):
    """
    Saves the uploaded file to a temporary location on disk,
    runs the given parser function against it, then deletes the temp file.
    """
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp_path = tmp.name
            file.save(tmp_path)

        return parser_func(tmp_path)

    except Exception as e:
        return {
            "error": "parser_error",
            "detail": str(e)
        }
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


def _run_pdf_parser(path):
    text = extract_text_from_pdf(path)
    return {
        "text": text,
        "parser_warnings": []
    }


def _run_docx_parser(path):
    result = extract_text_from_docx(path)
    return {
        "text": result["text"],
        "parser_warnings": result.get("warnings", [])
    }


def _run_text_parser(path):
    text = extract_text_from_txt(path)
    return {
        "text": text,
        "parser_warnings": []
    }