"""
Scoring pipeline — main entry point for Phase 2.
Runs all five analysers and returns a single weighted accessibility score.
Phase 3 should call run_pipeline() and return its result as JSON.
"""

from .analysers import readability, structure, jargon, bias_language, ats_signals


# ── Weights ───────────────────────────────────────────────────────────────────
# Must sum to 1.0

_WEIGHTS = {
    "structure":      0.30,
    "readability":    0.25,
    "jargon":         0.20,
    "bias_language":  0.15,
    "ats_signals":    0.10,
}


# ── Grade labels ──────────────────────────────────────────────────────────────

def _grade(score: float) -> str:
    """Convert a numeric score to a human-readable grade."""
    if score >= 85:
        return "excellent"
    elif score >= 70:
        return "good"
    elif score >= 55:
        return "needs improvement"
    elif score >= 40:
        return "poor"
    else:
        return "critical"


# ── Entry point ───────────────────────────────────────────────────────────────

_MIN_WORDS = 30


def run_pipeline(text: str, parser_warnings: list[str] | None = None) -> dict:
    """
    Run the full accessibility analysis pipeline on CV text.

    Args:
        text:             Plain text from one of the Phase 1 parsers.
        parser_warnings:  Optional warnings from the DOCX parser (e.g. missing
                          alt text on images). These are passed through to the
                          final feedback list.

    Returns:
        overall_score     (float) weighted score 0-100
        grade             (str)   excellent / good / needs improvement / poor / critical
        feedback          (list)  all suggestions merged, most impactful first
        detail            (dict)  full output from each analyser
        word_count        (int)
        parser_warnings   (list)
        error             (str|None) set if something went wrong, otherwise None
    """
    parser_warnings = parser_warnings or []
    word_count = len(text.split())

    # Refuse to analyse if there is not enough text
    if word_count < _MIN_WORDS:
        return {
            "overall_score": 0.0,
            "grade": "critical",
            "feedback": [
                f"Extracted text is too short ({word_count} words). "
                "The document may be a scanned image, mostly empty, or the wrong file type."
            ],
            "detail": {},
            "word_count": word_count,
            "parser_warnings": parser_warnings,
            "error": "insufficient_text",
        }

    # ── Run all five analysers ────────────────────────────────────────────────
    detail = {
        "structure":      structure.analyse(text),
        "readability":    readability.analyse(text),
        "jargon":         jargon.analyse(text),
        "bias_language":  bias_language.analyse(text),
        "ats_signals":    ats_signals.analyse(text),
    }

    # ── Calculate weighted score ──────────────────────────────────────────────
    overall_score = sum(
        detail[name]["score"] * weight
        for name, weight in _WEIGHTS.items()
    )
    overall_score = round(max(0.0, min(100.0, overall_score)), 1)

    # ── Merge feedback ────────────────────────────────────────────────────────
    # Parser warnings come first as they are the most fundamental.
    # Then analyser feedback in order of weight (most impactful first).
    all_feedback = list(parser_warnings)
    for name in sorted(_WEIGHTS, key=lambda n: _WEIGHTS[n], reverse=True):
        all_feedback.extend(detail[name].get("feedback", []))

    return {
        "overall_score": overall_score,
        "grade": _grade(overall_score),
        "feedback": all_feedback,
        "detail": detail,
        "word_count": word_count,
        "parser_warnings": parser_warnings,
        "error": None,
    }