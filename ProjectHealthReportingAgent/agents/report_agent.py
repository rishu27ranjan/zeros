"""Weekly report generation agent."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from config import settings
from utils.models import HealthAssessment


class WeeklyReportAgent:
    """Generate Markdown, JSON, and HTML reports for a project."""

    def generate(self, assessment: HealthAssessment, output_dir: Path | None = None) -> dict[str, Path]:
        output_dir = output_dir or settings.weekly_output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        slug = _slugify(assessment.project_name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = output_dir / f"{slug}_{timestamp}"

        markdown_path = base.with_suffix(".md")
        json_path = base.with_suffix(".json")
        html_path = base.with_suffix(".html")

        markdown = self._to_markdown(assessment)
        markdown_path.write_text(markdown, encoding="utf-8")
        json_path.write_text(assessment.model_dump_json(indent=2), encoding="utf-8")
        html_path.write_text(self._to_html(assessment, markdown), encoding="utf-8")
        return {"markdown": markdown_path, "json": json_path, "html": html_path}

    def _to_markdown(self, assessment: HealthAssessment) -> str:
        metrics_table = "\n".join(
            f"| {metric.name} | {metric.status.value} | {metric.value} | {metric.reason} |"
            for metric in assessment.metrics
        )
        risks = "\n".join(f"- {risk}" for risk in assessment.risks) or "- No material risks identified."
        recommendations = "\n".join(f"- {item}" for item in assessment.recommendations)
        missing = "\n".join(f"- {item}" for item in assessment.missing_information) or "- None."

        return f"""# Weekly Project Health Report: {assessment.project_name}

## Executive Summary
Overall health is **{assessment.overall_status.value}** with a weighted score of **{assessment.weighted_score:.1f}**.

## Project Metrics
| Metric | RAG Status | Value | Reason |
| --- | --- | --- | --- |
{metrics_table}

## RAG Status
**{assessment.overall_status.value}**

## Reasoning
{assessment.reasoning}

## Risks
{risks}

## Recommendations
{recommendations}

## Missing Data
{missing}

## Confidence
{assessment.confidence_score}%
"""

    def _to_html(self, assessment: HealthAssessment, markdown: str) -> str:
        rows = "".join(
            "<tr>"
            f"<td>{metric.name}</td><td>{metric.status.value}</td><td>{metric.value}</td><td>{metric.reason}</td>"
            "</tr>"
            for metric in assessment.metrics
        )
        return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{assessment.project_name} Weekly Health Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 40px; color: #1f2937; }}
    h1, h2 {{ color: #111827; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
    th, td {{ border: 1px solid #d1d5db; padding: 10px; text-align: left; }}
    th {{ background: #f3f4f6; }}
    .status {{ font-size: 28px; font-weight: 700; }}
  </style>
</head>
<body>
  <h1>Weekly Project Health Report: {assessment.project_name}</h1>
  <p class="status">{assessment.overall_status.value}</p>
  <h2>Executive Summary</h2>
  <p>Weighted score: {assessment.weighted_score:.1f}. Confidence: {assessment.confidence_score}%.</p>
  <h2>Project Metrics</h2>
  <table><tr><th>Metric</th><th>Status</th><th>Value</th><th>Reason</th></tr>{rows}</table>
  <h2>Reasoning</h2><p>{assessment.reasoning}</p>
  <h2>Risks</h2><ul>{"".join(f"<li>{risk}</li>" for risk in assessment.risks) or "<li>No material risks identified.</li>"}</ul>
  <h2>Recommendations</h2><ul>{"".join(f"<li>{item}</li>" for item in assessment.recommendations)}</ul>
  <h2>Missing Data</h2><ul>{"".join(f"<li>{item}</li>" for item in assessment.missing_information) or "<li>None.</li>"}</ul>
</body>
</html>
"""


def _slugify(value: str) -> str:
    return "".join(character.lower() if character.isalnum() else "_" for character in value).strip("_")
