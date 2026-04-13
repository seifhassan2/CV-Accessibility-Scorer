import fitz

LINE_HEIGHT_ESTIMATE: int = 14


def _group_into_bands(blocks: list[dict], line_height: int) -> list[list[dict]]:
    """
    Group text blocks into horizontal bands, then sort each band left-to-right.
    Two blocks belong to the same band if their y0 values are within
    line_height points of each other.
    """
    if not blocks:
        return []

    sorted_blocks = sorted(blocks, key=lambda b: b["bbox"][1])

    bands: list[list[dict]] = []
    current_band: list[dict] = [sorted_blocks[0]]
    band_y_start: float = sorted_blocks[0]["bbox"][1]

    for block in sorted_blocks[1:]:
        y0 = block["bbox"][1]
        if abs(y0 - band_y_start) <= line_height:
            current_band.append(block)
        else:
            bands.append(current_band)
            current_band = [block]
            band_y_start = y0

    bands.append(current_band)

    for band in bands:
        band.sort(key=lambda b: b["bbox"][0])

    return bands


def extract_text_from_pdf(filepath: str, line_height: int = LINE_HEIGHT_ESTIMATE) -> str:
    """
    Extract plain text from a PDF, preserving correct reading order.

    Uses bounding-box coordinate sorting to handle multi-column layouts.
    Pages are separated by form-feed characters.
    """
    doc = fitz.open(filepath)
    page_texts: list[str] = []

    for page in doc:
        page_data = page.get_text("dict")
        text_blocks = [b for b in page_data["blocks"] if b["type"] == 0]
        bands = _group_into_bands(text_blocks, line_height)

        lines_out: list[str] = []
        for band in bands:
            for block in band:
                for line in block["lines"]:
                    line_text = "".join(span["text"] for span in line["spans"]).strip()
                    if line_text:
                        lines_out.append(line_text)

        page_texts.append("\n".join(lines_out))

    doc.close()
    return "\f".join(page_texts)