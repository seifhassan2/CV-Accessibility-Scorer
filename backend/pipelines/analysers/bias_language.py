"""
Bias language analyser
Detects gender-coded, age-coded, and exclusionary phrases using
spaCy's PhraseMatcher. Phrase list is loaded from data/bias_terms.json.
"""

import json
from pathlib import Path
from functools import lru_cache

import spacy
from spacy.matcher import PhraseMatcher


# Path to the phrase list — relative to this file's location
_DATA_PATH = Path(__file__).parent.parent / "data" / "bias_terms.json"


# ── spaCy setup ───────────────────────────────────────────────────────────────
# @lru_cache means these functions only run once per process.
# Loading a spaCy model from disk is slow — we only want to do it once.

@lru_cache(maxsize=1)
def _load_nlp():
    """Load the spaCy English model."""
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        raise RuntimeError(
            "spaCy model not found. Run: python -m spacy download en_core_web_sm"
        )


@lru_cache(maxsize=1)
def _load_matcher():
    """Build the PhraseMatcher from bias_terms.json."""
    nlp = _load_nlp()

    # attr="LOWER" makes matching case-insensitive
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")

    with open(_DATA_PATH, encoding="utf-8") as f:
        bias_data: dict[str, list[str]] = json.load(f)

    for category, phrases in bias_data.items():
        patterns = [nlp.make_doc(phrase) for phrase in phrases]
        matcher.add(category, patterns)

    return matcher


# ── Entry point ───────────────────────────────────────────────────────────────

def analyse(text: str) -> dict:
    """
    Scan CV text for bias-coded language.

    Returns:
        score           (float) sub-score 0-100 for the pipeline aggregator
        matches         (list)  each match with its phrase and category
        match_count     (int)   total number of matches found
        categories_hit  (list)  which bias categories were triggered
        feedback        (list)  plain-English suggestions for the user
    """
    nlp = _load_nlp()
    matcher = _load_matcher()

    doc = nlp(text.lower())
    raw_matches = matcher(doc)

    # Deduplicate — the same phrase can match multiple times
    matches = []
    seen = set()
    for match_id, start, end in raw_matches:
        phrase = doc[start:end].text
        if phrase in seen:
            continue
        seen.add(phrase)
        category = nlp.vocab.strings[match_id]
        matches.append({
            "phrase": phrase,
            "category": category,
        })

    match_count = len(matches)
    categories_hit = list({m["category"] for m in matches})
    feedback = []
    sub_score = 100.0

    if match_count == 0:
        pass  # nothing to flag

    elif match_count <= 2:
        sub_score -= 10
        for m in matches:
            feedback.append(
                f'The phrase "{m["phrase"]}" may be {m["category"].replace("_", " ")}. '
                "Consider whether it could exclude some candidates."
            )

    else:
        sub_score -= min(40, 20 + (match_count - 2) * 3)
        phrase_list = ", ".join(f'"{m["phrase"]}"' for m in matches[:5])
        extra = f" and {match_count - 5} more" if match_count > 5 else ""
        feedback.append(
            f"{match_count} potentially biased phrases detected: {phrase_list}{extra}. "
            "Bias-coded language can deter candidates from underrepresented groups."
        )
        if "gender_coded" in categories_hit:
            feedback.append(
                "Gender-coded terms like 'ninja' or 'rockstar' may discourage "
                "women from applying."
            )
        if "age_coded" in categories_hit:
            feedback.append(
                "Age-coded phrases may constitute age discrimination."
            )
        if "ability_coded" in categories_hit:
            feedback.append(
                "Only list physical requirements if they are genuinely essential to the role."
            )

    return {
        "score": max(0.0, sub_score),
        "matches": matches,
        "match_count": match_count,
        "categories_hit": categories_hit,
        "feedback": feedback,
    }