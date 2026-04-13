# Architecture

This document explains how the CV Accessibility Scorer is structured, why key design decisions were made, and what trade-offs were accepted. It is intended for developers reading the codebase for the first time, or for future contributors wanting to understand the reasoning behind the implementation.

---

## Table of Contents

- [High-level overview](#high-level-overview)
- [Document parsing layer](#document-parsing-layer)
  - [PDF parser — multi-column reading order fix](#pdf-parser--multi-column-reading-order-fix)
  - [DOCX parser](#docx-parser)
  - [Plain text parser](#plain-text-parser)
- [Analysis pipeline layer](#analysis-pipeline-layer)
  - [Pipeline orchestration](#pipeline-orchestration)
  - [Score weighting](#score-weighting)
  - [Readability analyser](#readability-analyser)
  - [Structure analyser](#structure-analyser)
  - [Jargon analyser](#jargon-analyser)
  - [Bias language analyser](#bias-language-analyser)
  - [ATS signals analyser](#ats-signals-analyser)
- [API layer](#api-layer)
  - [Application factory pattern](#application-factory-pattern)
  - [Error handling strategy](#error-handling-strategy)
  - [Rate limiting](#rate-limiting)
  - [CORS configuration](#cors-configuration)
- [Frontend](#frontend)
  - [No-framework decision](#no-framework-decision)
  - [Accessibility implementation](#accessibility-implementation)
  - [Light and dark mode](#light-and-dark-mode)
- [What was intentionally deferred](#what-was-intentionally-deferred)

---

## High-level overview

The application is split into three layers that are intentionally decoupled from each other.

```
frontend/                   backend/api/               backend/pipelines/
                                                        backend/parsers/

HTML + CSS + JS         ->  Flask REST API         ->  NLP analysis
(browser)                   POST /api/analyse           (spaCy + scikit-learn)
```

The frontend has no knowledge of how analysis works. It sends a file and receives a JSON response. The API layer has no knowledge of NLP — it validates the request, delegates to the file handler and pipeline, and serialises the result. The parsers and analysers have no knowledge of HTTP — they operate purely on text.

This separation means any layer can be replaced independently. The frontend could be swapped for a React application, the Flask API for FastAPI, or the spaCy pipeline for a different NLP library, without touching the other layers.

---

## Document parsing layer

Files arrive at the API as raw bytes. Before any analysis can run, the content must be extracted as clean plain text. Three parsers handle this, one per supported format.

### PDF parser — multi-column reading order fix

PDF is the most complex format to parse correctly. A PDF file does not store text as a linear document — it stores text blocks at arbitrary (x, y) coordinates on a page. Most PDF parsing libraries extract these blocks in the order they appear in the file, which is typically left-to-right across the full page width. For single-column documents this produces correct results. For two-column CV layouts it does not — the parser reads the top of the left column, then jumps to the top of the right column, producing a garbled mix of two sections rather than completing the left column first.

The PDF parser in this project fixes this using PyMuPDF's bounding-box data. Rather than accepting PyMuPDF's default extraction order, the parser retrieves the raw text blocks with their coordinate data (`page.get_text("blocks")`), then sorts them spatially before joining them into a string.

The sort strategy is:

1. Divide the page into columns by detecting a vertical midpoint
2. Sort blocks into left-column and right-column groups based on their x-coordinate
3. Within each group, sort by y-coordinate (top to bottom)
4. Concatenate left column blocks first, then right column blocks

This produces correct reading order for both single-column and two-column layouts, which covers the vast majority of CV formats in the wild.

**Trade-off accepted:** The midpoint column detection is a heuristic. A three-column layout, or a document with a narrow sidebar and wide main body, could still produce incorrect reading order. This is an acceptable trade-off for a CV-specific tool — three-column CVs are uncommon and typically inaccessible by other measures anyway.

### DOCX parser

DOCX files are parsed using python-docx, which provides structured access to paragraphs and tables. The parser iterates over all paragraphs and table cells, extracting their text content in document order.

Parser warnings are generated for accessibility issues detected at parse time — for example, images that have no alt text set. These warnings are passed through the pipeline and appear at the top of the `feedback` array in the API response, since they represent issues the analysis pipeline cannot detect from plain text alone.

### Plain text parser

Plain text files require minimal processing — the content is decoded from bytes, normalised (line endings unified, null bytes stripped), and returned directly. The parser exists primarily to provide a consistent interface across all three formats.

---

## Analysis pipeline layer

### Pipeline orchestration

`scoring_pipeline.py` is the single entry point for all analysis. It accepts plain text (produced by any of the three parsers) and runs all five analysers in sequence, then calculates the overall score and merges the feedback.

The pipeline returns early with an `insufficient_text` error if fewer than 30 words were extracted. This threshold catches scanned PDFs (which contain no embedded text layer), accidentally uploaded blank documents, and files where parsing failed silently.

### Score weighting

The five analyser scores are combined into a single `overall_score` using a fixed weighted average:

| Analyser | Weight | Rationale |
|---|---|---|
| Structure | 30% | The single largest accessibility factor for neurodiverse readers. Poor structure — no headings, wall-of-text paragraphs — makes a CV nearly unusable for someone with ADHD or dyslexia regardless of the quality of the content. |
| Readability | 25% | Long sentences and complex vocabulary create the second-largest barrier. High cognitive load content is disproportionately difficult for readers with dyslexia or anxiety. |
| Jargon | 20% | Specialist terms exclude readers unfamiliar with a field and can cause anxiety in candidates who assume they are underqualified. |
| Bias language | 15% | Gender-coded, age-coded, and ability-coded language actively deters applications from underrepresented groups. Weighted lower than readability and jargon because bias language typically affects whether someone applies at all, not the readability of the document itself. |
| ATS signals | 10% | ATS compatibility is important but weighted lowest because it primarily affects whether the CV reaches a human reader at all — it is a separate concern from accessibility once it does. |

These weights are defined in a single `_WEIGHTS` dictionary at the top of `scoring_pipeline.py` and can be adjusted without touching any analyser code.

### Readability analyser

The readability analyser uses the Flesch Reading Ease formula:

```
score = 206.835 - (1.015 x avg_sentence_length) - (84.6 x avg_syllables_per_word)
```

Higher scores indicate easier reading. The formula is computed from scratch using a custom syllable counter rather than a library, for two reasons: it removes a dependency, and it makes the calculation transparent and testable.

**Why Flesch rather than Flesch-Kincaid Grade Level?** Flesch Reading Ease produces a 0–100 score that maps naturally onto the 0–100 scoring system used across all five analysers. Flesch-Kincaid Grade Level produces a US school grade level (e.g. grade 9.2), which would require an extra normalisation step and is less intuitive for a non-US audience.

### Structure analyser

The structure analyser classifies every line of the CV into one of four categories: heading, bullet line, paragraph content, or blank line. It uses regex patterns rather than NLP because structure detection in CVs is primarily a formatting problem, not a language problem — the presence or absence of a capital letter at the start of a short line is a more reliable heading signal in this context than a dependency parse.

**Heading detection heuristic:** A line is classified as a heading if it is 1–6 words long, starts with a capital letter, and does not end with a full stop or comma. This heuristic has a low false-positive rate on CV text because prose sentences in CVs are almost always longer than 6 words, and genuine headings almost never end with punctuation.

### Jargon analyser

Jargon detection is implemented using sentence-level TF-IDF (Term Frequency-Inverse Document Frequency) rather than a static word list. This was a deliberate design choice.

A static word list approach requires maintaining a curated vocabulary of "jargon words", which is domain-specific and quickly goes stale. It also cannot distinguish between a word that is jargon in one context and ordinary in another.

TF-IDF treats each sentence in the CV as a "document" and the full CV as the "corpus". A word that appears rarely across the sentences of the CV but appears frequently within one sentence receives a high TF-IDF score — this is a reliable proxy for specialist terminology. The key insight is that jargon tends to cluster: a CV heavy in technical terms will use those terms in specific sections, not uniformly across the whole document.

**Trade-off accepted:** TF-IDF is sensitive to document length. Very short CVs (fewer than three sentences after splitting) are returned without jargon analysis and a feedback note explaining the limitation.

### Bias language analyser

The bias language analyser uses spaCy's `PhraseMatcher` with case-insensitive matching against a categorised phrase list stored in `pipelines/data/bias_terms.json`. Phrases are organised into three categories: `gender_coded`, `age_coded`, and `ability_coded`.

Both the spaCy model and the `PhraseMatcher` instance are loaded once per process using `@lru_cache`. Loading a spaCy model from disk is slow (several hundred milliseconds). Without caching, every API request would pay this cost. With caching, it is paid once on first request and the cached instances are reused for all subsequent requests.

**Why PhraseMatcher over simple string matching?** spaCy's `PhraseMatcher` operates on tokenised text, which handles word boundary detection correctly. A simple `str.in()` check would match "rock" inside "rockstar" but also inside "rocket science". PhraseMatcher matches complete tokens, eliminating this class of false positive.

### ATS signals analyser

ATS compatibility is checked with a set of targeted regex patterns rather than attempting to simulate an actual ATS parser. The checks cover:

- **Non-standard bullet characters** — characters like `^`, `>`, and similar symbols are visually appealing but are not reliably parsed by ATS systems. The analyser detects these and recommends replacing them with `-` or `*`.
- **ALL CAPS words** — excessive capitalisation can cause ATS keyword matching to fail and is harder to read for users with dyslexia.
- **Contact information** — the absence of a plain-text email or phone number is a common problem in CVs that use header images or text boxes for contact details. These are invisible to both ATS systems and screen readers.
- **Document length** — very short CVs (under 150 words) likely indicate a parsing failure or an incomplete document. Very long CVs (over 1,200 words) are penalised lightly as a usability concern.

---

## API layer

### Application factory pattern

The Flask app is created using an application factory (`create_app()` in `api/app.py`) rather than being instantiated at module level. This is standard Flask best practice for two reasons: it makes the app easier to test (each test can create a fresh instance with its own configuration), and it avoids import-time side effects that can cause problems with Flask extensions.

### Error handling strategy

Errors are handled at two levels. The file handler (`file_handler.py`) returns error dictionaries rather than raising exceptions — this keeps error handling explicit and avoids unexpected exception propagation into the route. The route handler (`routes.py`) checks for errors in the file handler result and maps each error code to an appropriate HTTP status and user-facing message.

Error codes use `snake_case` strings (e.g. `unsupported_file_type`) rather than numeric codes or HTTP status phrases. This makes error handling in client code straightforward — the client checks the `error` field rather than trying to parse a human-readable message string.

### Rate limiting

Flask-Limiter is configured with `memory://` storage, which is appropriate for a single-process development server. In a production deployment with multiple workers or multiple servers, this would need to change to a shared backend such as Redis so that rate limit state is consistent across processes.

The rate limit (5 requests per minute per IP) is applied at the Blueprint level rather than globally, so the limit only affects the `/api/analyse` endpoint.

### CORS configuration

Flask-CORS is configured to allow requests from any origin with no restrictions. This is appropriate for local development where the frontend is opened directly as a file. In a production deployment, this should be restricted to the frontend's domain to prevent unauthorised cross-origin access.

---

## Frontend

### No-framework decision

The frontend is built in plain HTML, CSS, and JavaScript with no framework or build step. This was a deliberate portfolio decision: demonstrating that accessible, responsive, well-structured UI can be built without a framework removes a layer of abstraction and makes the code easier to audit.

There is no bundler, no transpilation step, and no `node_modules` folder. Opening `frontend/index.html` in a browser is sufficient to run the application. This also makes the frontend trivially deployable to any static hosting service.

### Accessibility implementation

The frontend is built to WCAG 2.1 AA standards. Key implementation decisions:

**Skip navigation link** — a visually hidden link at the top of the page allows keyboard users and screen reader users to skip the navigation and jump directly to the main content. It becomes visible on focus.

**ARIA live regions** — the results section uses `aria-live="polite"` so that screen readers announce when new content appears after a CV is analysed, without interrupting the user if they are currently reading something else. The loading state uses `aria-live="assertive"` because it signals a change in application state that the user should be informed of immediately.

**Focus management** — when results load, focus is programmatically moved to the results heading. This ensures keyboard users and screen reader users land in the right place after the asynchronous operation completes, rather than remaining at the upload button.

**Semantic HTML** — the document uses a proper heading hierarchy (`h1` through `h3`), landmark regions (`<main>`, `<nav>`, `<footer>`), and appropriate interactive element types (`<button>` for actions, not `<div>` with click handlers).

**Keyboard navigation** — the drag-and-drop upload area is also operable via keyboard. The file input is accessible via tab and activatable via Enter or Space.

### Light and dark mode

The application respects the user's OS-level colour scheme preference using the `prefers-color-scheme` CSS media query for the initial state. The user can toggle between modes, and the preference is persisted to `localStorage` so it survives page reloads.

CSS custom properties (variables) are used throughout for all colours. The mode toggle works by switching a `data-theme` attribute on the root element, which overrides the custom property values. This means all colour changes happen in CSS with no JavaScript colour manipulation.

---

## What was intentionally deferred

The following items were scoped out of the initial build and are documented here rather than treated as omissions.

**Input sanitisation hardening** — the current implementation trusts that uploaded files are what they claim to be. A production version should validate file content against MIME type (not just file extension), strip potentially dangerous metadata from parsed text, and add server-side limits on text length before NLP processing.

**Frontend tests** — the frontend has no automated tests. Jest unit tests for the JavaScript logic and Playwright or Cypress end-to-end tests covering the upload flow, results rendering, and accessibility behaviour are the logical next step.

**CI/CD pipeline** — there is no automated pipeline. A GitHub Actions workflow running the pytest suite on every pull request, plus a linting step (flake8 or ruff for Python, ESLint for JavaScript), would be straightforward to add.

**Production CORS and rate limiting** — as noted above, both are configured for development only. A production deployment would require origin-restricted CORS and a shared rate limit backend.

**Scanned PDF support** — the PDF parser cannot extract text from scanned documents (images of pages with no embedded text layer). Supporting these would require OCR, most likely via Tesseract. The current implementation detects this case and returns an `insufficient_text` error with an explanatory message.
