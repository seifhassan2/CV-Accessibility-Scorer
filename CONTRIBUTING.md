# Contributing

Thank you for your interest in contributing to the CV Accessibility Scorer. This document covers how to set up a development environment, the conventions used throughout the codebase, and how to submit changes.

This is a solo portfolio project that is open to contributions. Whether you are fixing a bug, expanding the bias term dataset, improving the frontend, or tackling one of the deferred items listed in the roadmap — all contributions are welcome.

---

## Table of Contents

- [Getting started](#getting-started)
- [Project structure](#project-structure)
- [Development workflow](#development-workflow)
- [Code conventions](#code-conventions)
  - [Python](#python)
  - [JavaScript, HTML, and CSS](#javascript-html-and-css)
- [Running the tests](#running-the-tests)
- [Adding or editing bias terms](#adding-or-editing-bias-terms)
- [Good first contributions](#good-first-contributions)
- [Submitting a pull request](#submitting-a-pull-request)
- [Reporting a bug](#reporting-a-bug)

---

## Getting started

Follow the setup instructions in the [README](README.md) to get the project running locally. You should be able to start the backend, open the frontend, and upload a CV before making any changes.

---

## Development workflow

The project uses a simple branch-based workflow.

1. Fork the repository and clone your fork
2. Create a branch for your change: `git checkout -b your-branch-name`
3. Make your changes
4. Run the test suite and confirm everything passes (see [Running the tests](#running-the-tests))
5. Commit your changes with a clear commit message (see [Commit messages](#commit-messages))
6. Push your branch and open a pull request against `main`

Branch names should be short and descriptive. Use hyphens, not underscores. Examples:

- `fix-pdf-column-sort`
- `expand-bias-terms`
- `add-jest-tests`
- `docs-update-api-reference`

---

## Code conventions

### Python

- **Formatting:** The project follows [PEP 8](https://peps.python.org/pep-0008/). Line length is capped at 88 characters (Black-compatible). If you have Black installed, running `black backend/` before committing keeps things consistent.
- **Type hints:** Use type hints on all function signatures. The codebase uses them throughout — new code should follow the same pattern.
- **Docstrings:** Every module and every public function should have a docstring. Analyser `analyse()` functions document their return fields in the docstring — maintain this pattern for any new analyser.
- **Private helpers:** Functions and variables that are internal to a module are prefixed with a single underscore (e.g. `_tokenise`, `_WEIGHTS`). Keep this convention.
- **No wildcard imports:** Never use `from module import *`.
- **Error returns over exceptions:** The file handler returns error dictionaries rather than raising exceptions. New error conditions in the parsing or handling layer should follow the same pattern — return `{"error": "error_code", ...}` rather than raising.

### JavaScript, HTML, and CSS

- **No framework, no build step:** The frontend is plain HTML, CSS, and JavaScript. Do not introduce a framework, bundler, or transpiler.
- **Accessibility first:** Any frontend change must maintain WCAG 2.1 AA compliance. This means: semantic HTML elements, sufficient colour contrast, keyboard operability, and screen reader compatibility. If you are unsure whether a change affects accessibility, test it with a keyboard (no mouse) and with a screen reader before submitting.
- **CSS custom properties:** All colours must use the CSS custom properties already defined in `styles.css`. Do not hardcode hex values or RGB values in new CSS rules.
- **No inline styles:** Keep styles in `styles.css`. Inline `style` attributes on HTML elements are not used in this project except where JavaScript sets them programmatically for dynamic values (e.g. progress bar widths).
- **`const` over `let`:** Use `const` by default. Use `let` only when the variable needs to be reassigned. Never use `var`.
- **Comments:** Comment the *why*, not the *what*. A comment saying `// increment counter` next to `count++` adds no value. A comment explaining why a particular ARIA pattern was chosen does.

### Commit messages

Use the imperative mood and keep the first line under 72 characters. A blank line followed by a longer description is encouraged for anything non-trivial.

Good examples:

```
Fix PDF column sort for single-column documents
Add age_coded terms to bias_terms.json
Fix screen reader announcement on results load
```

Not helpful:

```
fix bug
updated stuff
wip
```

---

## Running the tests

From the project root with your virtual environment active:

```bash
pytest
```

All tests must pass before submitting a pull request. If you are adding a new feature, add tests for it. If you are fixing a bug, add a test that would have caught the bug.

Test files live in `backend/tests/`:

| File | What it covers |
|---|---|
| `test_parsers.py` | PDF, DOCX, and plain text parsers |
| `test_pipeline.py` | All five analysers and the scoring pipeline |
| `test_api.py` | Flask endpoint — request handling, error codes, response shape |

Shared fixtures (the Flask test client, sample CV text, sample files) are defined in `conftest.py`.

To run a single test file:

```bash
pytest backend/tests/test_pipeline.py
```

To run a single test by name:

```bash
pytest backend/tests/test_pipeline.py::test_readability_short_text
```

To see print output during tests:

```bash
pytest -s
```

---

## Adding or editing bias terms

The bias term list lives in `backend/pipelines/data/bias_terms.json`. It is a JSON object with three keys — `gender_coded`, `age_coded`, and `ability_coded` — each containing an array of phrase strings.

```json
{
  "gender_coded": [
    "ninja",
    "rockstar",
    "dominant"
  ],
  "age_coded": [
    "digital native",
    "young and dynamic"
  ],
  "ability_coded": [
    "must be able to stand for long periods"
  ]
}
```

When adding terms:

- Use lowercase — the matcher is case-insensitive, so lowercase entries match any capitalisation
- Prefer phrases over single words where the bias is context-dependent (e.g. `"young and energetic"` rather than just `"young"`)
- Add a corresponding test in `test_pipeline.py` that confirms the new term is detected

If you are unsure which category a term belongs to, open an issue to discuss it before adding it.

---

## Good first contributions

These are well-scoped tasks that do not require deep knowledge of the full codebase. They are good starting points if you are new to the project.

**Expand the bias term dataset**
The current `bias_terms.json` is a starting point, not a comprehensive list. Research gender-coded, age-coded, and ability-coded language in job postings and add well-sourced terms. Include a reference or rationale in your pull request description.

**Add Jest frontend tests**
The frontend JavaScript in `app.js` has no automated tests. Setting up Jest and writing unit tests for the score rendering logic, feedback display, and file validation would be a valuable addition.

**Add a Playwright or Cypress end-to-end test**
A single E2E test covering the happy path — upload a TXT file, receive a result, check the score card renders — would catch regressions that unit tests cannot.

**Set up a GitHub Actions CI workflow**
A `.github/workflows/ci.yml` that installs dependencies, downloads the spaCy model, and runs `pytest` on every push and pull request. See the [GitHub Actions documentation](https://docs.github.com/en/actions) to get started.

**Improve the jargon stopword list**
The stopword list in `jargon.py` is manually maintained and limited. Common CV words that should not be flagged (e.g. `managed`, `delivered`, `developed`) are occasionally surfaced as jargon on short CVs. Adding well-chosen stopwords with a test case to confirm the fix is a contained and useful improvement.

---

## Submitting a pull request

When opening a pull request:

- Give it a clear title that describes what changed and why
- Include a short description of the problem being solved or the feature being added
- If it fixes a reported bug, reference the issue number (e.g. `Closes #12`)
- If it is a frontend change, include a screenshot or short screen recording
- Confirm that all tests pass

Pull requests that introduce new dependencies require a brief justification — explain why the existing stack cannot solve the problem and why this specific library was chosen.

---

## Reporting a bug

Open an issue on GitHub with:

- A description of what you expected to happen
- A description of what actually happened
- The file type you uploaded (PDF, DOCX, or TXT) if relevant — you do not need to share the file itself
- Your operating system and browser version if the issue is in the frontend

If you have found an accessibility issue specifically, please label the issue `accessibility` and describe which assistive technology you were using (screen reader, keyboard only, zoom, etc.).
