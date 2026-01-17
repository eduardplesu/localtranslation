from __future__ import annotations

from pathlib import Path


def is_probably_scanned_pdf(pdf_path: str | Path, max_pages: int = 3, min_chars: int = 30) -> bool:
    """Heuristic: if we can't extract enough text from the first N pages, it's probably scanned.

    This is only used to display a UX hint. Translator+Read container handles OCR automatically.
    """
    p = Path(pdf_path)
    if p.suffix.lower() != ".pdf":
        return False

    try:
        from pypdf import PdfReader
    except Exception:
        return False

    try:
        reader = PdfReader(str(p))
        pages = min(len(reader.pages), max_pages)
        total_chars = 0
        for i in range(pages):
            text = reader.pages[i].extract_text() or ""
            total_chars += len(text.strip())
            if total_chars >= min_chars:
                break
        return total_chars < min_chars
    except Exception:
        return False
