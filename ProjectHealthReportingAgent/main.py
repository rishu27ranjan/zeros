"""Command-line entrypoint for the Project Health Reporting Agent."""

from __future__ import annotations

import argparse
from pathlib import Path

from agents.presentation_agent import MonthlyPresentationAgent
from agents.rag_agent import ProjectHealthAgent
from agents.report_agent import WeeklyReportAgent
from agents.scheduler import start_scheduler
from config import ensure_directories, settings


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Project Health Reporting Agent")
    parser.add_argument("--input-dir", type=Path, default=settings.input_dir, help="Directory containing project plans.")
    parser.add_argument("--file", type=Path, help="Analyze a single project plan.")
    parser.add_argument("--scheduler", action="store_true", help="Start Monday 9 AM scheduler.")
    args = parser.parse_args()

    ensure_directories()
    if args.scheduler:
        start_scheduler()
        return

    files = [args.file] if args.file else sorted(args.input_dir.glob("*"))
    health_agent = ProjectHealthAgent()
    report_agent = WeeklyReportAgent()
    presentation_agent = MonthlyPresentationAgent()
    assessments = []

    for path in files:
        if not path or path.suffix.lower() not in {".pdf", ".xlsx", ".xls", ".xlsm", ".csv", ".txt"}:
            continue
        assessment = health_agent.analyze_file(path)
        assessments.append(assessment)
        report_paths = report_agent.generate(assessment)
        print(f"{assessment.project_name}: {assessment.overall_status.value}")
        print(f"Reports: {', '.join(str(value) for value in report_paths.values())}")

    if assessments:
        presentation_path = presentation_agent.generate(assessments)
        print(f"Presentation: {presentation_path}")
    else:
        print("No supported project files found.")


if __name__ == "__main__":
    main()
