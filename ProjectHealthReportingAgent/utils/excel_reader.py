"""Spreadsheet and CSV extraction utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from utils.logger import get_logger


logger = get_logger(__name__)


def read_excel(path: Path) -> list[dict[str, Any]]:
    """Read all sheets from an Excel workbook into row dictionaries."""

    try:
        sheets = pd.read_excel(path, sheet_name=None)
    except Exception:
        logger.exception("Failed to read Excel file: %s", path)
        raise

    rows: list[dict[str, Any]] = []
    for sheet_name, frame in sheets.items():
        frame = frame.dropna(how="all")
        for item in frame.to_dict(orient="records"):
            item["_sheet"] = sheet_name
            rows.append(item)
    return rows


def read_csv(path: Path) -> list[dict[str, Any]]:
    """Read a CSV or MS Project CSV export into row dictionaries."""

    try:
        frame = pd.read_csv(path).dropna(how="all")
    except Exception:
        logger.exception("Failed to read CSV file: %s", path)
        raise
    return frame.to_dict(orient="records")
