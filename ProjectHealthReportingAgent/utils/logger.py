"""Logging helpers."""

from __future__ import annotations

import logging
from logging import Logger

from config import settings


def get_logger(name: str) -> Logger:
    """Return a configured application logger."""

    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger(name)
