# CV Accessibility Scorer

A full-stack web application that analyses CVs for accessibility and readability — helping neurodiverse job seekers understand how their CV performs across five dimensions: readability, structure, jargon, bias language, and ATS compatibility.

Built as a solo developer portfolio project using Python, Flask, spaCy, and plain HTML/CSS/JavaScript.

---

## Table of Contents

- [Why This Project Exists](#why-this-project-exists)
- [Features](#features)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running the Application](#running-the-application)
  - [Running the Tests](#running-the-tests)
- [API Reference](#api-reference)
- [Architecture Overview](#architecture-overview)
- [Accessibility](#accessibility)
- [Project Status](#project-status)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Why This Project Exists

Job seekers with ADHD, dyslexia, visual impairments, or anxiety disorders often face barriers that go beyond the content of their CVs. Dense formatting, complex language, jargon-heavy descriptions, and layouts that break ATS parsers can all silently disadvantage candidates before a human ever reads their application.

This tool analyses a CV and returns plain, actionable feedback — not a generic score, but specific guidance on what to change and why.

---

## Features

- **Multi-format support** — accepts PDF, DOCX, and plain text files up to 5 MB
- **PDF multi-column fix** — uses bounding-box coordinate sorting to correctly read multi-column PDF layouts that most parsers get wrong
- **Five analysis pipelines:**
  - **Readability** — Flesch-Kincaid grade level and reading ease scores
  - **Structure** — heading density, bullet usage, paragraph length analysis
  - **Jargon** — detection of unnecessarily complex or industry-specific terms
  - **Bias language** — categorised matching of terms known to disadvantage certain groups
  - **ATS signals** — contact detail detection, formatting hazard flags, keyword stuffing penalty
- **Overall grade** — A through F, calculated from a weighted composite of all five pipelines
- **Actionable feedback** — every flag includes a plain-English explanation of what to do
- **Accessible frontend** — WCAG 2.1 AA compliant; supports keyboard navigation, screen readers, skip links, and ARIA live regions
- **Light and dark mode** — OS preference detection with localStorage persistence
- **Rate limiting** — 5 requests per minute per IP address

---

## Project Structure

```
cv_accessibility_project/
├── pytest.ini                  # Pytest configuration
├── .gitignore
│
├── backend/
│   ├── run.py                  # Entry point — starts the Flask dev server
│   ├── requirements.txt        # Python dependencies
│   │
│   ├── api/
│   │   ├── app.py              # Flask application factory (CORS, rate limiting, blueprint registration)
│   │   ├── routes.py           # POST /api/analyse endpoint
│   │   ├── file_handler.py     # File validation and routing to the correct parser
│   │   └── __init__.py
│   │
│   ├── parsers/
│   │   ├── pdf_parser.py       # PyMuPDF parser with bounding-box coordinate sorting
│   │   ├── docx_parser.py      # python-docx parser
│   │   └── text_parser.py      # Plain text parser
│   │
│   ├── pipelines/
│   │   ├── scoring_pipeline.py # Orchestrates all five analysers and calculates the overall score
│   │   ├── __init__.py
│   │   │
│   │   ├── analysers/
│   │   │   ├── readability.py  # Flesch-Kincaid readability scoring
│   │   │   ├── structure.py    # Heading, bullet, and paragraph density analysis
│   │   │   ├── jargon.py       # Jargon term detection
│   │   │   ├── bias_language.py # Categorised bias term matching
│   │   │   ├── ats_signals.py  # ATS compatibility checks
│   │   │   └── __init__.py
│   │   │
│   │   └── data/
│   │       └── bias_terms.json # Categorised bias term reference data
│   │
│   └── tests/
│       ├── conftest.py         # Shared pytest fixtures
│       ├── test_parsers.py     # Parser unit tests
│       ├── test_pipeline.py    # Analyser and pipeline unit tests
│       └── test_api.py         # Flask endpoint integration tests
│
└── frontend/
    ├── index.html              # Single-page application
    ├── css/
    │   └── styles.css
    └── js/
        └── app.js
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.13 |
| Web framework | Flask |
| NLP | spaCy |
| Machine learning utilities | scikit-learn |
| PDF parsing | PyMuPDF (fitz) |
| DOCX parsing | python-docx |
| API security | Flask-Limiter, Flask-CORS |
| Testing | pytest |
| Frontend | HTML, CSS, JavaScript (no framework) |

---

## Getting Started

### Prerequisites

- Python 3.10 or higher (the project was built and tested on Python 3.13)
- pip (comes with Python)
- A terminal (Command Prompt, PowerShell, Terminal, etc.)

To check your Python version, run:

```bash
python --version
```

---

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/your-username/cv-accessibility-scorer.git
cd cv-accessibility-scorer
```

**2. Create and activate a virtual environment**

A virtual environment keeps the project's dependencies isolated from the rest of your system.

On Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

On macOS and Linux:
```bash
python -m venv venv
source venv/bin/activate
```

You will see `(venv)` appear at the start of your terminal prompt when the environment is active.

**3. Install the dependencies**

```bash
pip install -r backend/requirements.txt
```

**4. Download the spaCy language model**

```bash
python -m spacy download en_core_web_sm
```

---

### Running the Application

**1. Start the backend API**

From the project root directory:

```bash
python backend/run.py
```

You should see output similar to:

```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

The API is now running at `http://localhost:5000`.

**2. Open the frontend**

Open `frontend/index.html` directly in your browser. No build step or local server is required.

> **Note:** The frontend makes requests to `http://localhost:5000`. Ensure the backend is running before uploading a CV.

---

### Running the Tests

From the project root directory:

```bash
pytest
```

To run a specific test file:

```bash
pytest backend/tests/test_api.py
pytest backend/tests/test_parsers.py
pytest backend/tests/test_pipeline.py
```

To run tests with verbose output:

```bash
pytest -v
```

Test configuration is defined in `pytest.ini` at the project root.

---

## API Reference

### `POST /api/analyse`

Analyses a CV file and returns a structured accessibility score.

**Request**

| Property | Value |
|---|---|
| Method | `POST` |
| URL | `/api/analyse` |
| Content-Type | `multipart/form-data` |
| Rate limit | 5 requests per minute per IP |

**Form field**

| Field | Type | Required | Description |
|---|---|---|---|
| `cv_file` | File | Yes | The CV to analyse. Accepted formats: PDF, DOCX, TXT. Maximum size: 5 MB. |

**Example request using curl**

```bash
curl -X POST http://localhost:5000/api/analyse \
  -F "cv_file=@/path/to/your/cv.pdf"
```

**Success response — `200 OK`**

```json
{
  "overall_score": 74.3,
  "grade": "good",
  "feedback": [
    "Consider adding more section headings to improve navigation.",
    "3 jargon terms detected that may be unfamiliar to non-specialist readers.",
    "Your reading level is appropriate for a general audience."
  ],
  "word_count": 412,
  "parser_warnings": [],
  "error": null,
  "detail": {
    "structure": {
      "score": 65,
      "feedback": ["Low heading count. Consider breaking the document into clearly labelled sections."]
    },
    "readability": {
      "score": 82,
      "feedback": ["Reading ease is acceptable. Grade level is slightly high."]
    },
    "jargon": {
      "score": 70,
      "feedback": ["3 jargon terms found. These may reduce clarity for non-specialist readers."]
    },
    "bias_language": {
      "score": 90,
      "feedback": []
    },
    "ats_signals": {
      "score": 60,
      "feedback": ["Tables detected. Consider replacing with plain text or bullet lists for better ATS compatibility."]
    }
  }
}
```

> The `detail` object contains the full output from each analyser. The exact fields within each analyser result (e.g. specific metrics, flagged terms) are documented in [`docs/api.md`](docs/api.md).

**Grade labels**

| Grade | Score range |
|---|---|
| `excellent` | 85 – 100 |
| `good` | 70 – 84 |
| `needs improvement` | 55 – 69 |
| `poor` | 40 – 54 |
| `critical` | 0 – 39 |

**Error responses**

| HTTP status | Error code | Cause |
|---|---|---|
| `400` | `no_file_attached` | No `cv_file` field in the request |
| `400` | `empty_filename` | File field present but no file selected |
| `400` | `unsupported_file_type` | File type is not PDF, DOCX, or TXT |
| `400` | `legacy_doc_not_supported` | File is a legacy `.doc` format (not `.docx`) |
| `400` | `parser_error` | File could not be parsed (corrupted or password protected) |
| `413` | (Flask built-in) | File exceeds the 5 MB limit |
| `422` | `insufficient_text` | Not enough text extracted — likely a scanned PDF |
| `429` | (Flask-Limiter built-in) | More than 5 requests per minute from this IP |
| `500` | `parser_error` | Unexpected error during file handling |

**Error response body**

```json
{
  "error": "unsupported_file_type",
  "message": "Unsupported file type. Please upload a PDF, DOCX, or TXT file."
}
```

---

## Architecture Overview

The application is structured in three layers that are intentionally decoupled.

```
frontend/          →   backend/api/        →   backend/pipelines/
                                           →   backend/parsers/
HTML + CSS + JS        Flask REST API          NLP analysis
(browser)              (port 5000)             (spaCy + scikit-learn)
```

**Document parsing**

Uploaded files are routed to the appropriate parser based on MIME type and file extension. The PDF parser uses PyMuPDF's bounding-box data to sort text blocks by their spatial coordinates before extraction — this corrects the reading order in multi-column layouts, which most parsers get wrong by reading columns left-to-right across the page rather than top-to-bottom within each column.

**Analysis pipeline**

The scoring pipeline runs all five analysers in sequence against the extracted text. Each analyser returns a score from 0 to 100, a list of specific findings, and a feedback string. The overall score is a weighted average of the five analyser scores. The weight distribution reflects the relative impact of each dimension on a neurodiverse reader's experience.

**API layer**

A single Flask Blueprint exposes the `/api/analyse` endpoint. Flask-CORS allows requests from any origin (appropriate for development; should be restricted to the frontend domain in production). Flask-Limiter enforces a 5-requests-per-minute limit per IP address using in-memory storage.

**Frontend**

A single HTML page with no framework dependency. JavaScript handles file upload via the Fetch API, renders results dynamically, and manages application state. The page is designed to WCAG 2.1 AA standards throughout.

For a detailed architectural discussion including design decisions and trade-offs, see [`docs/architecture.md`](docs/architecture.md).

---

## Accessibility

This project is built with neurodiverse users in mind. The frontend meets WCAG 2.1 AA standards and includes:

- Skip navigation link to bypass repeated content
- Semantic HTML with appropriate heading hierarchy
- ARIA live regions for dynamic content announcements
- Full keyboard navigation with visible focus indicators
- Screen reader announcements for loading state and results
- Focus management when results load
- Sufficient colour contrast in both light and dark mode
- No reliance on colour alone to convey information
- Resizable text without loss of content or functionality

If you encounter an accessibility issue, please open an issue on GitHub.

---

## Project Status

This project was built in phases. The table below reflects the current state honestly.

| Phase | Description | Status |
|---|---|---|
| 1 | Document parsers (PDF, DOCX, plain text) | Complete |
| 2 | NLP analysis pipeline (five analysers) | Complete |
| 3 | Flask REST API | Complete |
| 4 | Frontend (SPA, results display, accessibility) | Complete |
| 5 | Documentation (README, API reference, architecture) | Complete |
| 6 | Input sanitisation hardening | Deferred |
| 7 | Frontend tests (Jest), E2E tests (Playwright/Cypress) | Deferred |
| 8 | CI/CD pipeline | Deferred |

The deferred items are intentional scope decisions, not gaps. The application is fully functional for its intended purpose. The deferred work represents production-hardening steps that go beyond a portfolio demonstration.

---

## Roadmap

Planned improvements in approximate priority order:

- Input sanitisation hardening (Phase 6)
- Frontend unit tests with Jest
- End-to-end tests with Playwright
- GitHub Actions CI pipeline (lint, test, build)
- Expand the jargon and bias term datasets
- Per-section scoring (score each CV section independently)
- Export results as a PDF report
- Support for additional languages

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, code conventions, and how to submit changes.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
