"""
Jargon analyser
Uses sentence-level TF-IDF to surface words that are unusually rare
within the document — a reliable proxy for specialist jargon.
"""

import re
import math
from collections import Counter


# ── Stopwords ─────────────────────────────────────────────────────────────────
# Common words we ignore so we don't flag "the" or "and" as jargon.

_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "up", "about", "into", "is", "are", "was",
    "were", "be", "been", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "i", "my", "we", "our", "you", "your", "it",
    "this", "that", "also", "as", "not", "so", "if", "then", "all", "more",
    "work", "worked", "working", "team", "experience", "skills", "role",
    "using", "used", "use", "strong", "within", "across", "new", "other",
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _tokenise(text: str) -> list[str]:
    """Lowercase, remove punctuation, filter stopwords and short tokens."""
    tokens = re.findall(r"[a-zA-Z]{3,}", text.lower())
    return [t for t in tokens if t not in _STOPWORDS]


def _split_sentences(text: str) -> list[str]:
    """Split on sentence-ending punctuation and bullet characters."""
    parts = re.split(r"[.!?\n•·▪▸●◦‣➤-]", text)
    return [p.strip() for p in parts if len(p.strip()) > 10]


# ── TF-IDF calculation ────────────────────────────────────────────────────────

def _compute_tfidf(sentences: list[str]) -> dict[str, float]:
    """
    Compute a TF-IDF score for every token across all sentences.
    Returns a dict of token → highest score found across all sentences.
    """
    n_docs = len(sentences)
    tokenised = [_tokenise(s) for s in sentences]

    # How many sentences contain each token
    df: Counter = Counter()
    for tokens in tokenised:
        df.update(set(tokens))

    # Smoothed IDF — avoids zero division and reduces impact of very common words
    idf = {
        token: math.log((n_docs + 1) / (count + 1)) + 1
        for token, count in df.items()
    }

    # For each sentence, calculate TF-IDF per token and keep the highest score
    max_scores: dict[str, float] = {}
    for tokens in tokenised:
        if not tokens:
            continue
        tf_counter = Counter(tokens)
        sentence_len = len(tokens)
        for token, tf_count in tf_counter.items():
            tf = tf_count / sentence_len
            score = tf * idf.get(token, 1.0)
            if score > max_scores.get(token, 0):
                max_scores[token] = score

    return max_scores


# ── Entry point ───────────────────────────────────────────────────────────────

# Words scoring above this threshold are flagged as potential jargon
_JARGON_THRESHOLD = 0.25

# Maximum number of jargon terms to show the user
_MAX_FLAGS = 10


def analyse(text: str) -> dict:
    """
    Analyse jargon density in CV text.

    Returns:
        score           (float) sub-score 0-100 for the pipeline aggregator
        jargon_terms    (list)  top flagged terms
        jargon_count    (int)   number of flagged terms
        feedback        (list)  plain-English suggestions for the user
    """
    sentences = _split_sentences(text)

    if len(sentences) < 3:
        return {
            "score": 100.0,
            "jargon_terms": [],
            "jargon_count": 0,
            "feedback": ["CV is too short to analyse jargon effectively."],
        }

    scores = _compute_tfidf(sentences)

    # Take the top scoring terms above the threshold
    jargon_terms = [
        token for token, score in
        sorted(scores.items(), key=lambda x: x[1], reverse=True)
        if score >= _JARGON_THRESHOLD
    ][:_MAX_FLAGS]

    jargon_count = len(jargon_terms)
    feedback = []
    sub_score = 100.0

    if jargon_count >= 8:
        sub_score -= 25
        feedback.append(
            f"High jargon density detected — {jargon_count} specialist terms flagged: "
            f"{', '.join(jargon_terms[:6])} and more. "
            "Consider spelling out acronyms and replacing niche terms with plain alternatives."
        )
    elif jargon_count >= 4:
        sub_score -= 12
        feedback.append(
            f"{jargon_count} potentially unfamiliar terms detected: {', '.join(jargon_terms)}. "
            "Make sure each one is necessary or explained."
        )
    elif jargon_count >= 1:
        sub_score -= 5
        feedback.append(
            f"A few specialist terms noted: {', '.join(jargon_terms)}. "
            "These are fine if your target audience will recognise them."
        )

    return {
        "score": max(0.0, sub_score),
        "jargon_terms": jargon_terms,
        "jargon_count": jargon_count,
        "feedback": feedback,
    }