import re


def _normalise_whitespace(raw: str) -> str:
    """
    Normalise line endings, strip each line, and collapse runs of
    blank lines down to a single blank line.
    """
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    joined = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()


def extract_text_from_txt(filepath: str) -> str:
    """
    Read a plain text file and return normalised content.
    Uses utf-8-sig encoding to automatically strip a BOM if present.
    """
    with open(filepath, encoding="utf-8-sig") as fh:
        raw = fh.read()

    return _normalise_whitespace(raw)