"""Application configuration for the Project Health Reporting Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    app_name: str = "AI Project Health Reporting Agent"
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    input_dir: Path = BASE_DIR / "sample_projects"
    weekly_output_dir: Path = BASE_DIR / "outputs" / "weekly"
    monthly_output_dir: Path = BASE_DIR / "outputs" / "monthly"
    presentations_output_dir: Path = BASE_DIR / "outputs" / "presentations"
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    schedule_time: str = os.getenv("WEEKLY_RUN_TIME", "09:00")


settings = Settings()


def ensure_directories() -> None:
    """Create expected runtime directories if they do not exist."""

    for directory in (
        settings.input_dir,
        settings.weekly_output_dir,
        settings.monthly_output_dir,
        settings.presentations_output_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)
