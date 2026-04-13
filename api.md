# API Reference

This document describes the CV Accessibility Scorer REST API in full detail.

The API exposes a single endpoint. It accepts a CV file, runs it through five analysis pipelines, and returns a structured accessibility score with actionable feedback.

---

## Base URL

When running locally:

```
http://localhost:5000
```

---

## Rate limiting

All endpoints are limited to **5 requests per minute per IP address**. Requests that exceed this limit receive a `429` response. The limit resets on a rolling one-minute window.

---

## Endpoints

### `POST /api/analyse`

Analyses a CV file and returns a structured accessibility score.

---

#### Request

| Property | Value |
|---|---|
| Method | `POST` |
| Path | `/api/analyse` |
| Content-Type | `multipart/form-data` |

**Form fields**

| Field | Type | Required | Description |
|---|---|---|---|
| `cv_file` | File | Yes | The CV to analyse. Accepted formats: `.pdf`, `.docx`, `.txt`. Maximum size: 5 MB. |

> **Note:** Legacy `.doc` files (older Word format) are not supported. Convert to `.docx` before uploading.

**Example — curl**

```bash
curl -X POST http://localhost:5000/api/analyse \
  -F "cv_file=@/path/to/cv.pdf"
```

**Example — JavaScript Fetch API**

```javascript
const formData = new FormData();
formData.append("cv_file", fileInput.files[0]);

const response = await fetch("http://localhost:5000/api/analyse", {
  method: "POST",
  body: formData,
});

const result = await response.json();
```

---

#### Success response — `200 OK`

Returns a JSON object with the overall score, grade, merged feedback, and the full output from each of the five analysers.

**Top-level fields**

| Field | Type | Description |
|---|---|---|
| `overall_score` | `float` | Weighted composite score from 0 to 100. Rounded to one decimal place. |
| `grade` | `string` | Human-readable grade derived from `overall_score`. See [Grade labels](#grade-labels). |
| `feedback` | `array of strings` | All feedback messages merged and sorted by pipeline weight, most impactful first. Parser warnings appear at the top if present. |
| `word_count` | `integer` | Total number of words extracted from the CV. |
| `parser_warnings` | `array of strings` | Warnings generated during file parsing (e.g. images without alt text in a DOCX file). Empty array if none. |
| `error` | `null` | Always `null` on a successful response. |
| `detail` | `object` | Full output from each analyser. See [Analyser detail fields](#analyser-detail-fields). |

**Overall score weighting**

The `overall_score` is a weighted average of the five analyser scores. The weights reflect the relative impact of each dimension on accessibility for neurodiverse readers.

| Analyser | Weight |
|---|---|
| Structure | 30% |
| Readability | 25% |
| Jargon | 20% |
| Bias language | 15% |
| ATS signals | 10% |

**Grade labels**

| Grade | Score range |
|---|---|
| `excellent` | 85 – 100 |
| `good` | 70 – 84 |
| `needs improvement` | 55 – 69 |
| `poor` | 40 – 54 |
| `critical` | 0 – 39 |

---

#### Analyser detail fields

The `detail` object contains one key per analyser. Each analyser returns a `score` (0–100), a `feedback` array, and a set of analyser-specific fields documented below.

---

##### `detail.structure`

Checks whether the CV has clear section headings, bullet points, and reasonably sized paragraphs.

| Field | Type | Description |
|---|---|---|
| `score` | `float` | Sub-score 0–100. |
| `heading_count` | `integer` | Number of section headings detected. A heading is identified as a short line (1–6 words) that starts with a capital letter and does not end with a full stop or comma. |
| `bullet_lines` | `integer` | Number of bullet point lines detected. Recognises common bullet characters (`-`, `*`, `•`, `·`, `▪`, `▸`, `●`, `◦`, `‣`, `➤`) at the start of a line. |
| `avg_paragraph_words` | `float` | Average number of words per paragraph. Paragraphs are separated by blank lines, bullet lines, or headings. |
| `feedback` | `array of strings` | Plain-English suggestions. |

Deductions applied to `score`:

- No headings detected: −30 points
- Fewer than 3 headings: −15 points
- No bullet points: −20 points
- Average paragraph over 80 words: −15 points
- Average paragraph over 50 words: −7 points

---

##### `detail.readability`

Scores the CV using the Flesch Reading Ease formula. Higher scores indicate easier reading. The target range for CVs is 50–70.

| Field | Type | Description |
|---|---|---|
| `score` | `float` | Sub-score 0–100. |
| `flesch` | `object` | Full Flesch Reading Ease breakdown. See below. |
| `feedback` | `array of strings` | Plain-English suggestions. |

**`detail.readability.flesch` fields**

| Field | Type | Description |
|---|---|---|
| `score` | `float` | Flesch Reading Ease score, clamped to 0–100. Higher = easier to read. |
| `avg_sentence_length` | `float` | Average number of words per sentence. |
| `avg_syllables_per_word` | `float` | Average syllables per word. |
| `sentence_count` | `integer` | Number of sentences detected. |
| `word_count` | `integer` | Number of words in the CV text. |

Deductions applied to `score`:

- Flesch score below 40: −30 points
- Flesch score 40–54: −15 points
- Average sentence length over 25 words: −10 points

---

##### `detail.jargon`

Estimates jargon density using sentence-level TF-IDF. Words that are unusually rare relative to the rest of the document are flagged as potential specialist jargon.

| Field | Type | Description |
|---|---|---|
| `score` | `float` | Sub-score 0–100. |
| `jargon_terms` | `array of strings` | Up to 10 flagged terms, sorted by TF-IDF score descending. |
| `jargon_count` | `integer` | Total number of flagged terms (before the 10-term cap). |
| `feedback` | `array of strings` | Plain-English suggestions. |

Deductions applied to `score`:

- 8 or more jargon terms: −25 points
- 4–7 jargon terms: −12 points
- 1–3 jargon terms: −5 points

> **How the jargon detection works:** The analyser splits the CV into sentences and computes a TF-IDF score for every token. Words with a score above the threshold (0.25) are rare within the document and are surfaced as likely jargon. Common words (stopwords) are excluded before scoring.

---

##### `detail.bias_language`

Detects gender-coded, age-coded, and ability-coded phrases using spaCy's `PhraseMatcher` against a categorised term list loaded from `pipelines/data/bias_terms.json`. Matching is case-insensitive.

| Field | Type | Description |
|---|---|---|
| `score` | `float` | Sub-score 0–100. |
| `matches` | `array of objects` | Each unique matched phrase with its category. See below. |
| `match_count` | `integer` | Number of unique bias phrases detected. |
| `categories_hit` | `array of strings` | Which bias categories were triggered. Possible values: `gender_coded`, `age_coded`, `ability_coded`. |
| `feedback` | `array of strings` | Plain-English suggestions. |

**`detail.bias_language.matches` item fields**

| Field | Type | Description |
|---|---|---|
| `phrase` | `string` | The matched phrase as it appears in the CV (lowercased). |
| `category` | `string` | The bias category it belongs to (e.g. `gender_coded`). |

Deductions applied to `score`:

- 1–2 matches: −10 points
- 3 or more matches: −20 points, plus −3 points per additional match above 2, capped at −40 total

---

##### `detail.ats_signals`

Checks for content patterns that cause problems in Applicant Tracking Systems (ATS) and screen readers.

| Field | Type | Description |
|---|---|---|
| `score` | `float` | Sub-score 0–100. |
| `word_count` | `integer` | Total words in the CV (as counted by this analyser). |
| `problem_bullet_count` | `integer` | Number of non-standard bullet characters detected (e.g. `▪`, `▸`, `◆`, `✓`, `→`). These are known to cause ATS parsing failures. |
| `all_caps_words` | `array of strings` | Up to 10 unique ALL CAPS words of 4 or more letters. |
| `has_email` | `boolean` | Whether a plain-text email address was detected. |
| `has_phone` | `boolean` | Whether a plain-text phone number was detected. |
| `feedback` | `array of strings` | Plain-English suggestions. |

Deductions applied to `score`:

- CV under 150 words: −20 points
- CV over 1,200 words: −10 points
- Non-standard bullet characters found: −3 points per character, capped at −15
- More than 5 ALL CAPS words: −10 points
- No email detected: −10 points
- No phone number detected: −5 points

---

#### Error responses

All error responses return a JSON object with an `error` code and a human-readable `message`.

```json
{
  "error": "unsupported_file_type",
  "message": "Unsupported file type. Please upload a PDF, DOCX, or TXT file."
}
```

**Error code reference**

| HTTP status | Error code | Cause |
|---|---|---|
| `400` | `no_file_attached` | Request did not include a `cv_file` field. |
| `400` | `empty_filename` | A `cv_file` field was present but no file was selected. |
| `400` | `unsupported_file_type` | File extension or MIME type is not `.pdf`, `.docx`, or `.txt`. |
| `400` | `legacy_doc_not_supported` | File is a legacy `.doc` format. Convert to `.docx` and retry. |
| `400` | `parser_error` | File could not be parsed. Likely causes: corrupted file, password-protected PDF. The response includes a `detail` field with more information. |
| `413` | *(Flask built-in)* | File exceeds the 5 MB maximum. Flask rejects the request before it reaches the route handler. |
| `422` | `insufficient_text` | Fewer than 30 words were extracted from the file. Most likely cause: a scanned PDF with no embedded text layer. |
| `429` | *(Flask-Limiter built-in)* | Rate limit exceeded — more than 5 requests per minute from this IP. |
| `500` | `parser_error` | An unexpected error occurred during file handling. |

**`parser_error` response body (includes `detail` field)**

```json
{
  "error": "parser_error",
  "message": "The file could not be parsed. It may be corrupt or password protected.",
  "detail": "PyMuPDF error: cannot decrypt document"
}
```

---

#### Full response example

```json
{
  "overall_score": 68.5,
  "grade": "needs improvement",
  "feedback": [
    "No bullet points found. Breaking responsibilities into bullet points makes them easier to scan and improves ATS parsing.",
    "Average paragraph is 92 words — very long. Break large blocks of text into shorter paragraphs or bullet points.",
    "Readability score is below target (48.2/100). Some sentences may be hard to follow — aim for clearer, shorter phrasing.",
    "3 potentially unfamiliar terms detected: synergise, leverage, paradigm. Make sure each one is necessary or explained.",
    "No phone number detected in plain text. Including a phone number improves ATS parsing."
  ],
  "word_count": 487,
  "parser_warnings": [],
  "error": null,
  "detail": {
    "structure": {
      "score": 55.0,
      "heading_count": 4,
      "bullet_lines": 0,
      "avg_paragraph_words": 92.0,
      "feedback": [
        "No bullet points found. Breaking responsibilities into bullet points makes them easier to scan and improves ATS parsing.",
        "Average paragraph is 92 words — very long. Break large blocks of text into shorter paragraphs or bullet points."
      ]
    },
    "readability": {
      "score": 70.0,
      "flesch": {
        "score": 48.2,
        "avg_sentence_length": 22.4,
        "avg_syllables_per_word": 1.74,
        "sentence_count": 21,
        "word_count": 470
      },
      "feedback": [
        "Readability score is below target (48.2/100). Some sentences may be hard to follow — aim for clearer, shorter phrasing."
      ]
    },
    "jargon": {
      "score": 88.0,
      "jargon_terms": ["synergise", "leverage", "paradigm"],
      "jargon_count": 3,
      "feedback": [
        "3 potentially unfamiliar terms detected: synergise, leverage, paradigm. Make sure each one is necessary or explained."
      ]
    },
    "bias_language": {
      "score": 100.0,
      "matches": [],
      "match_count": 0,
      "categories_hit": [],
      "feedback": []
    },
    "ats_signals": {
      "score": 85.0,
      "word_count": 487,
      "problem_bullet_count": 0,
      "all_caps_words": ["MBA", "GDPR"],
      "has_email": true,
      "has_phone": false,
      "feedback": [
        "No phone number detected in plain text. Including a phone number improves ATS parsing."
      ]
    }
  }
}
```
