"""Weekly scheduler for automated reporting."""

from __future__ import annotations

import time
from pathlib import Path

import schedule

from agents.presentation_agent import MonthlyPresentationAgent
from agents.rag_agent import ProjectHealthAgent
from agents.report_agent import WeeklyReportAgent
from config import settings
from utils.logger import get_logger


logger = get_logger(__name__)


def run_weekly_pipeline(input_dir: Path | None = None) -> None:
    """Read project plans, generate weekly reports, and create a monthly deck."""

    input_dir = input_dir or settings.input_dir
    health_agent = ProjectHealthAgent()
    report_agent = WeeklyReportAgent()
    presentation_agent = MonthlyPresentationAgent()

    assessments = []
    for path in sorted(input_dir.glob("*")):
        if path.suffix.lower() not in {".pdf", ".xlsx", ".xls", ".xlsm", ".csv", ".txt"}:
            continue
        logger.info("Analyzing %s", path)
        assessment = health_agent.analyze_file(path)
        assessments.append(assessment)
        report_agent.generate(assessment)

    if assessments:
        presentation_agent.generate(assessments)


def start_scheduler() -> None:
    """Start the Monday 9 AM scheduler loop."""

    schedule.every().monday.at(settings.schedule_time).do(run_weekly_pipeline)
    logger.info("Scheduler started. Weekly run time: Monday %s", settings.schedule_time)
    while True:
        schedule.run_pending()
        time.sleep(30)
