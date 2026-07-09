"""PDF extraction utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pdfplumber
from PyPDF2 import PdfReader

from utils.logger import get_logger


logger = get_logger(__name__)


def read_pdf(path: Path) -> list[dict[str, Any]]:
    """Extract table rows and page text from a PDF file."""

    plumber_error: Exception | None = None
    rows: list[dict[str, Any]] = []
    try:
        with pdfplumber.open(path) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                for table in page.extract_tables() or []:
                    if not table:
                        continue
                    headers = [str(cell).strip() if cell else "" for cell in table[0]]
                    for row in table[1:]:
                        item = {
                            headers[index] or f"column_{index + 1}": value
                            for index, value in enumerate(row)
                            if index < len(headers)
                        }
                        item["_page"] = page_number
                        rows.append(item)
                text = page.extract_text() or ""
                if text and not rows:
                    rows.append({"Project Name": path.stem, "Comments": text, "_page": page_number})
    except Exception as error:
        plumber_error = error
        logger.exception("pdfplumber failed to read PDF: %s", path)

    if rows:
        return rows

    try:
        return _read_pdf_with_pypdf2(path)
    except Exception as pypdf_error:
        logger.exception("PyPDF2 failed to read PDF: %s", path)
        message = (
            "Unable to read this PDF. It may be encrypted, corrupted, scanned-image only, "
            "or not a valid PDF export. Please upload a text-based PDF, Excel, or CSV project plan."
        )
        if plumber_error:
            message = f"{message} pdfplumber error: {plumber_error}"
        raise ValueError(message) from pypdf_error


def _read_pdf_with_pypdf2(path: Path) -> list[dict[str, Any]]:
    """Fallback text extraction for PDFs that pdfplumber cannot parse."""

    reader = PdfReader(str(path))
    if reader.is_encrypted:
        reader.decrypt("")

    rows: list[dict[str, Any]] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            rows.append(
                {
                    "Project Name": path.stem,
                    "Task": f"PDF page {page_number}",
                    "Comments": text.strip(),
                    "_page": page_number,
                    "_parser": "pypdf2",
                }
            )

    if not rows:
        raise ValueError("No extractable text or tables found in PDF.")
    return rows
