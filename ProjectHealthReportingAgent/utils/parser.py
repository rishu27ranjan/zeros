"""Normalize extracted project data into the shared domain model."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from utils.excel_reader import read_csv, read_excel
from utils.models import ProjectPlan, ProjectTask
from utils.pdf_reader import read_pdf


COLUMN_ALIASES = {
    "project_name": ["project name", "project", "name of project"],
    "task": ["task", "task name", "activity", "milestone", "summary task"],
    "owner": ["owner", "assigned to", "resource names", "manager"],
    "status": ["status", "task status"],
    "start_date": ["start date", "start", "baseline start"],
    "finish_date": ["finish date", "finish", "end date", "baseline finish"],
    "completion_percent": ["completion %", "% complete", "percent complete", "complete"],
    "comments": ["comments", "notes", "stakeholder comments", "remarks"],
    "schedule_variance_percent": ["schedule variance", "schedule variance %", "delay %"],
    "budget_planned": ["planned budget", "budget", "baseline cost", "planned cost"],
    "budget_actual": ["actual budget", "actual cost", "spend", "actual spending"],
    "blocker": ["blocker", "blockers", "issue", "issues", "impediment"],
    "risk": ["risk", "risks", "risk level"],
    "is_milestone": ["is milestone", "milestone"],
    "is_critical": ["critical", "is critical", "critical milestone"],
}


def read_project_file(path: Path) -> list[dict[str, Any]]:
    """Read supported project file formats."""

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return read_pdf(path)
    if suffix in {".xlsx", ".xls", ".xlsm"}:
        return read_excel(path)
    if suffix in {".csv", ".txt"}:
        return read_csv(path)
    raise ValueError(f"Unsupported file type: {path.suffix}")


def parse_project_file(path: Path) -> ProjectPlan:
    """Read and parse one project plan file."""

    rows = read_project_file(path)
    return parse_rows(rows, source_file=str(path))


def parse_rows(rows: list[dict[str, Any]], source_file: str | None = None) -> ProjectPlan:
    """Convert loosely structured rows into a ProjectPlan."""

    if not rows:
        fallback_name = Path(source_file).stem if source_file else "Unnamed Project"
        return ProjectPlan(project_name=fallback_name, source_file=source_file)

    normalized_rows = [_normalize_keys(row) for row in rows]
    project_name = _first_non_empty(normalized_rows, "project_name")
    if not project_name and source_file:
        project_name = Path(source_file).stem
    project_name = str(project_name or "Unnamed Project").strip()
    owner = _first_non_empty(normalized_rows, "owner")

    tasks = []
    for index, row in enumerate(normalized_rows, start=1):
        task_name = row.get("task") or row.get("project_name") or f"Task {index}"
        tasks.append(
            ProjectTask(
                name=str(task_name),
                owner=_clean_str(row.get("owner")),
                status=_clean_str(row.get("status")),
                start_date=_parse_date(row.get("start_date")),
                finish_date=_parse_date(row.get("finish_date")),
                completion_percent=_parse_percent(row.get("completion_percent")),
                comments=_clean_str(row.get("comments")),
                schedule_variance_percent=_parse_percent(row.get("schedule_variance_percent")),
                budget_planned=_parse_money(row.get("budget_planned")),
                budget_actual=_parse_money(row.get("budget_actual")),
                blocker=_clean_str(row.get("blocker")),
                risk=_clean_str(row.get("risk")),
                is_milestone=_parse_bool(row.get("is_milestone")) or "milestone" in str(task_name).lower(),
                is_critical=_parse_bool(row.get("is_critical")) or "critical" in str(row.get("risk", "")).lower(),
            )
        )

    return ProjectPlan(
        project_name=project_name,
        owner=_clean_str(owner),
        tasks=tasks,
        source_file=source_file,
        raw_metadata={"row_count": len(rows)},
    )


def _normalize_keys(row: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    lower_map = {str(key).strip().lower(): value for key, value in row.items()}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_map:
                normalized[canonical] = lower_map[alias]
                break
    return normalized


def _first_non_empty(rows: list[dict[str, Any]], key: str) -> Any:
    for row in rows:
        value = row.get(key)
        if pd.notna(value) and str(value).strip():
            return value
    return None


def _clean_str(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _parse_date(value: Any) -> date | None:
    if value is None or pd.isna(value):
        return None
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def _parse_percent(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    if isinstance(value, str):
        value = value.replace("%", "").strip()
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if 0 < number < 1:
        return number * 100
    return number


def _parse_money(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    if isinstance(value, str):
        value = value.replace("$", "").replace(",", "").strip()
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_bool(value: Any) -> bool:
    if value is None or pd.isna(value):
        return False
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "yes", "y", "1", "critical"}
