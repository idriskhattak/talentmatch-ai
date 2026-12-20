from pathlib import Path

import pymupdf

from .models import Candidate


def load_candidate(path: Path) -> Candidate:
    """Read a synthetic CV in UTF-8 or PDF reading order."""
    suffix = path.suffix.lower()
    if suffix == ".txt":
        text = path.read_text(encoding="utf-8-sig")
    elif suffix == ".pdf":
        try:
            with pymupdf.open(stream=path.read_bytes(), filetype="pdf") as document:
                if not document.is_pdf or document.needs_pass:
                    raise ValueError("Expected an unlocked PDF")
                text = "\n".join(page.get_text("text", sort=True) for page in document)
        except (pymupdf.FileDataError, RuntimeError) as exc:
            raise ValueError("Cannot read PDF") from exc
    else:
        raise ValueError("Expected a .txt or .pdf CV")
    if not text.strip():
        raise ValueError("No readable CV text found. Scans require OCR.")
    return Candidate(path.stem, text)
