from pathlib import Path
from typing import Any

import fitz


def extract_text_from_pdf(pdf_path: str | Path) -> dict[str, Any]:
    """Extract page text from a PDF and preserve original page numbers."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"Nie znaleziono pliku PDF: {path.name}")

    pages: list[dict[str, Any]] = []
    try:
        with fitz.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                pages.append(
                    {
                        "page_number": page_number,
                        "text": page.get_text("text").strip(),
                    }
                )
    except Exception as exc:
        raise ValueError(f"Nie udało się odczytać pliku PDF: {exc}") from exc

    return {
        "filename": path.name,
        "pages_count": len(pages),
        "pages": pages,
    }
