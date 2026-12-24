"""Text from a results PDF, keeping the column layout (tables are the whole point).

Uses pdfplumber's layout mode. Scanned PDFs (images only) give no text: they are reported
and skipped, or can be OCR'd separately (e.g. ocrmypdf) before the run.
"""
from __future__ import annotations


def extract_text(path, max_pages: int = 12) -> str:
    import pdfplumber

    parts = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages[:max_pages]):
            t = page.extract_text(layout=True) or ""
            parts.append(f"--- page {i + 1} ---\n{t}")
    return "\n".join(parts)
