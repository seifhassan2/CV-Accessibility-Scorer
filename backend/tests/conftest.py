# This file defines pytest fixtures for testing the backend API.
# It includes a client fixture that provides a Flask test client for making requests to the API,
# and several file fixtures that create in-memory file-like objects for testing different upload scenarios.

import io
import pytest
from docx import Document

from backend.api.app import create_app


@pytest.fixture
def client():
    """
    Creates a Flask test client with testing mode enabled.
    Each test gets a fresh client.
    """
    app = create_app()
    app.config["TESTING"] = True

    # Disable the rate limiter during tests so it doesn't interfere
    app.config["RATELIMIT_ENABLED"] = False

    with app.test_client() as client:
        yield client


@pytest.fixture
def txt_file():
    """A plain text file with enough content to pass the pipeline."""
    content = (
        "John Smith is an experienced software engineer with over ten years "
        "of experience in Python, data engineering, and cloud infrastructure. "
        "He has worked at several technology companies and led teams of up to "
        "fifteen engineers. His skills include Python, SQL, AWS, and Docker. "
        "He holds a degree in Computer Science from the University of Bristol. "
        "He is currently seeking a senior engineering role in a product company."
    )
    return (io.BytesIO(content.encode("utf-8")), "test_cv.txt")


@pytest.fixture
def docx_file():
    """A valid DOCX file with enough content to pass the pipeline."""
    content = (
        "Jane Doe is a marketing professional with eight years of experience "
        "in digital marketing, content strategy, and brand management. "
        "She has worked with clients across retail, finance, and technology. "
        "Her skills include SEO, Google Analytics, and content creation. "
        "She holds a degree in Communications from the University of Edinburgh. "
        "She is looking for a senior marketing manager role in a growing company."
    )
    doc = Document()
    doc.add_paragraph(content)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return (buffer, "test_cv.docx")


@pytest.fixture
def corrupt_pdf():
    """A file with a .pdf extension but invalid content."""
    return (io.BytesIO(b"this is not a valid pdf file at all"), "corrupt.pdf")


@pytest.fixture
def insufficient_txt():
    """A text file with fewer than 30 words — too short for the pipeline."""
    return (io.BytesIO(b"This file has very few words."), "short.txt")