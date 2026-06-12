"""PDF text extraction with OCR fallback for scanned pages."""
import logging
from pathlib import Path
from typing import Iterator

import pdfplumber

logger = logging.getLogger(__name__)

_OCR_CHAR_THRESHOLD = 100  # chars per page below which we try OCR


def _ocr_page(page) -> str:
    """Attempt pytesseract OCR on a single pdfplumber page."""
    try:
        import pytesseract
        from PIL import Image

        img = page.to_image(resolution=300).original
        return pytesseract.image_to_string(img)
    except Exception as exc:
        logger.warning("OCR failed for page %d: %s", page.page_number, exc)
        return ""


def extract_pages(path: str | Path) -> Iterator[tuple[int, str]]:
    """Yield (1-based page number, text) for every page in a PDF."""
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if len(text.strip()) < _OCR_CHAR_THRESHOLD:
                logger.debug("Page %d sparse, attempting OCR", page.page_number)
                text = _ocr_page(page) or text
            yield page.page_number, text


def parse(path: str | Path) -> str:
    """Return full document text with page separators."""
    parts: list[str] = []
    for page_num, text in extract_pages(path):
        if text.strip():
            parts.append(f"[Page {page_num}]\n{text.strip()}")
    return "\n\n".join(parts)
