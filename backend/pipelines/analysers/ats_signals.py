"""
ATS signals analyser
Checks for content patterns that cause problems in Applicant Tracking
Systems (ATS) and screen readers.
"""

import re


# ── Patterns ──────────────────────────────────────────────────────────────────

# Bullet characters that many ATS systems cannot parse
_PROBLEM_BULLETS_RE = re.compile(r"[▪▸◆✓✔→►◄▶◇✦★☆♦❖]")

# ALL CAPS words of 4 or more letters
_ALL_CAPS_RE = re.compile(r"\b[A-Z]{4,}\b")

# Basic email pattern
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")

# Phone number — loose pattern covering most formats
_PHONE_RE = re.compile(r"(\+?\d[\d\s\-().]{7,}\d)")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _word_count(text: str) -> int:
    """Count whitespace-separated tokens."""
    return len(re.findall(r"\S+", text))


# ── Entry point ───────────────────────────────────────────────────────────────

_MIN_WORDS = 150
_MAX_WORDS = 1200


def analyse(text: str) -> dict:
    """
    Analyse CV text for ATS compatibility signals.

    Returns:
        score                   (float) sub-score 0-100 for the pipeline aggregator
        word_count              (int)   total words in the CV
        problem_bullet_count    (int)   number of unparseable bullet characters found
        all_caps_words          (list)  ALL CAPS words detected
        has_email               (bool)  whether a plain-text email was found
        has_phone               (bool)  whether a plain-text phone number was found
        feedback                (list)  plain-English suggestions for the user
    """
    feedback = []
    sub_score = 100.0

    word_count = _word_count(text)

    # ── Length checks ─────────────────────────────────────────────────────────
    if word_count < _MIN_WORDS:
        sub_score -= 20
        feedback.append(
            f"CV is very short ({word_count} words). "
            "Aim for 300–800 words to give recruiters enough context."
        )
    elif word_count > _MAX_WORDS:
        sub_score -= 10
        feedback.append(
            f"CV is quite long ({word_count} words). "
            "Consider condensing older roles — most CVs work best under 1000 words."
        )

    # ── Problem bullet characters ─────────────────────────────────────────────
    problem_bullets = _PROBLEM_BULLETS_RE.findall(text)
    problem_bullet_count = len(problem_bullets)
    if problem_bullet_count > 0:
        sub_score -= min(15, problem_bullet_count * 3)
        unique = list(set(problem_bullets))[:5]
        feedback.append(
            f"{problem_bullet_count} non-standard bullet character(s) found "
            f"({' '.join(unique)}). "
            "Replace these with a standard hyphen (-) or asterisk (*) for better ATS compatibility."
        )

    # ── ALL CAPS check ────────────────────────────────────────────────────────
    caps_words = list(set(_ALL_CAPS_RE.findall(text)))
    if len(caps_words) > 5:
        sub_score -= 10
        feedback.append(
            f"{len(caps_words)} ALL CAPS words detected. "
            "Excessive capitalisation is harder to read and can confuse screen readers. "
            "Use title case for headings instead."
        )

    # ── Contact information ───────────────────────────────────────────────────
    has_email = bool(_EMAIL_RE.search(text))
    has_phone = bool(_PHONE_RE.search(text))

    if not has_email:
        sub_score -= 10
        feedback.append(
            "No email address detected in plain text. "
            "Make sure your contact details are not hidden inside a header image."
        )
    if not has_phone:
        sub_score -= 5
        feedback.append(
            "No phone number detected in plain text. "
            "Including a phone number improves ATS parsing."
        )

    return {
        "score": max(0.0, sub_score),
        "word_count": word_count,
        "problem_bullet_count": problem_bullet_count,
        "all_caps_words": caps_words[:10],
        "has_email": has_email,
        "has_phone": has_phone,
        "feedback": feedback,
    }