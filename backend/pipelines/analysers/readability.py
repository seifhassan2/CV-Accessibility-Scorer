"""
Readability analyser
Scores CV text using the Flesch Reading Ease formula.
Higher score = easier to read. Target range for CVs: 50-70.
"""

import re


# ── Helpers ──────────────────────────────────────────────────────────────────

def _count_syllables(word: str) -> int:
    """Estimate syllable count for a single word."""
    word = word.lower().strip()
    if not word:
        return 0

    vowel_groups = re.findall(r"[aeiouy]+", word)
    count = len(vowel_groups)

    # Silent trailing 'e' (e.g. "make", "time") doesn't add a syllable
    if word.endswith("e") and count > 1:
        count -= 1

    return max(1, count)  # every word has at least one syllable


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences on . ! or ?"""
    parts = re.split(r"[.!?]+", text)
    return [p.strip() for p in parts if p.strip()]


# ── Core calculation ──────────────────────────────────────────────────────────

def _flesch_score(text: str) -> dict:
    """
    Calculate Flesch Reading Ease score.
    Returns the score plus the two inputs used to calculate it.
    """
    sentences = _split_sentences(text)
    words = re.findall(r"[a-zA-Z]+", text)

    sentence_count = len(sentences) or 1  # avoid divide-by-zero
    word_count = len(words) or 1

    total_syllables = sum(_count_syllables(w) for w in words)
    avg_sentence_length = word_count / sentence_count
    avg_syllables = total_syllables / word_count

    score = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables)
    score = round(max(0.0, min(100.0, score)), 1)

    return {
        "score": score,
        "avg_sentence_length": round(avg_sentence_length, 1),
        "avg_syllables_per_word": round(avg_syllables, 2),
        "sentence_count": sentence_count,
        "word_count": word_count,
    }


# ── Entry point ───────────────────────────────────────────────────────────────

def analyse(text: str) -> dict:
    """
    Analyse readability of CV text.

    Returns:
        score       (float) sub-score 0-100 for the pipeline aggregator
        flesch      (dict)  full Flesch breakdown
        feedback    (list)  plain-English suggestions for the user
    """
    flesch = _flesch_score(text)
    feedback = []
    sub_score = 100.0

    if flesch["score"] < 40:
        sub_score -= 30
        feedback.append(
            f"Readability score is very low ({flesch['score']}/100). "
            "Try using shorter sentences and simpler words."
        )
    elif flesch["score"] < 55:
        sub_score -= 15
        feedback.append(
            f"Readability score is below target ({flesch['score']}/100). "
            "Some sentences may be hard to follow — aim for clearer, shorter phrasing."
        )

    if flesch["avg_sentence_length"] > 25:
        sub_score -= 10
        feedback.append(
            f"Average sentence length is {flesch['avg_sentence_length']} words. "
            "Aim for under 20 words per sentence."
        )

    return {
        "score": max(0.0, sub_score),
        "flesch": flesch,
        "feedback": feedback,
    }