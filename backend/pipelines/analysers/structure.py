"""
Structure analyser
Checks whether the CV has clear section headings, bullet points,
and reasonably sized paragraphs.
"""

import re


# ── Patterns ──────────────────────────────────────────────────────────────────

# A heading is a short line (1-6 words), starts with a capital,
# and does not end with a full stop or comma.
_HEADING_RE = re.compile(r"^[A-Z][A-Za-z\s&/\-]{0,50}$")

# A bullet line starts with a common bullet character or hyphen/asterisk.
_BULLET_LINE_RE = re.compile(r"^\s*[-*•·▪▸●◦‣➤]\s+\S")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _classify_lines(text: str) -> dict:
    """
    Walk every line and count headings, bullet lines,
    and track paragraph lengths.
    """
    lines = text.splitlines()
    headings = []
    bullet_lines = 0
    paragraph_lengths = []
    current_para_words = 0

    for line in lines:
        stripped = line.strip()

        # Blank line — close off any open paragraph
        if not stripped:
            if current_para_words > 0:
                paragraph_lengths.append(current_para_words)
                current_para_words = 0
            continue

        # Bullet line
        if _BULLET_LINE_RE.match(line):
            bullet_lines += 1
            if current_para_words > 0:
                paragraph_lengths.append(current_para_words)
                current_para_words = 0
            continue

        word_count = len(stripped.split())

        # Heading: short, starts uppercase, no trailing punctuation
        if (
            1 <= word_count <= 6
            and not stripped.endswith(".")
            and not stripped.endswith(",")
            and _HEADING_RE.match(stripped)
        ):
            headings.append(stripped)
            if current_para_words > 0:
                paragraph_lengths.append(current_para_words)
                current_para_words = 0
            continue

        # Regular content line — accumulate into current paragraph
        current_para_words += word_count

    # Flush any trailing paragraph
    if current_para_words > 0:
        paragraph_lengths.append(current_para_words)

    return {
        "headings": headings,
        "heading_count": len(headings),
        "bullet_lines": bullet_lines,
        "paragraph_lengths": paragraph_lengths,
        "avg_paragraph_words": (
            round(sum(paragraph_lengths) / len(paragraph_lengths), 1)
            if paragraph_lengths else 0
        ),
    }


# ── Entry point ───────────────────────────────────────────────────────────────

def analyse(text: str) -> dict:
    """
    Analyse the structure of CV text.

    Returns:
        score               (float) sub-score 0-100 for the pipeline aggregator
        heading_count       (int)   number of section headings detected
        bullet_lines        (int)   number of bullet point lines detected
        avg_paragraph_words (float) average words per paragraph
        feedback            (list)  plain-English suggestions for the user
    """
    classified = _classify_lines(text)
    feedback = []
    sub_score = 100.0

    heading_count = classified["heading_count"]
    bullet_lines = classified["bullet_lines"]
    avg_para = classified["avg_paragraph_words"]
    total_lines = classified["bullet_lines"] + sum(
        1 for _ in text.splitlines() if _.strip()
    )

    # ── Heading checks ────────────────────────────────────────────────────────
    if heading_count == 0:
        sub_score -= 30
        feedback.append(
            "No section headings detected. Add headings like 'Work Experience' "
            "and 'Education' to help screen readers and ATS systems navigate your CV."
        )
    elif heading_count < 3:
        sub_score -= 15
        feedback.append(
            f"Only {heading_count} section heading(s) found. "
            "Most CVs benefit from at least 4 named sections."
        )

    # ── Bullet point checks ───────────────────────────────────────────────────
    if bullet_lines == 0:
        sub_score -= 20
        feedback.append(
            "No bullet points found. Breaking responsibilities into bullet points "
            "makes them easier to scan and improves ATS parsing."
        )

    # ── Paragraph length checks ───────────────────────────────────────────────
    if avg_para > 80:
        sub_score -= 15
        feedback.append(
            f"Average paragraph is {avg_para} words — very long. "
            "Break large blocks of text into shorter paragraphs or bullet points."
        )
    elif avg_para > 50:
        sub_score -= 7
        feedback.append(
            f"Average paragraph is {avg_para} words. "
            "Aim for under 40 words per paragraph for easier reading."
        )

    return {
        "score": max(0.0, sub_score),
        "heading_count": heading_count,
        "bullet_lines": bullet_lines,
        "avg_paragraph_words": avg_para,
        "feedback": feedback,
    }