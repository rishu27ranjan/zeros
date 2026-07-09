"""Monthly executive presentation generation."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path

from pptx.chart.data import ChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx import Presentation
from pptx.util import Inches, Pt

from config import settings
from utils.models import HealthAssessment, RagColor


class MonthlyPresentationAgent:
    """Create a portfolio-level executive PowerPoint deck."""

    def generate(self, assessments: list[HealthAssessment], output_dir: Path | None = None) -> Path:
        if not assessments:
            raise ValueError("At least one assessment is required to create a presentation.")

        output_dir = output_dir or settings.presentations_output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        prs = Presentation()
        self._title_slide(prs, assessments)
        self._portfolio_health_slide(prs, assessments)
        self._trend_slide(prs, assessments)
        self._risks_slide(prs, assessments)
        self._recommendations_slide(prs, assessments)
        self._high_risk_slide(prs, assessments)
        self._conclusion_slide(prs, assessments)

        path = output_dir / f"monthly_executive_health_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pptx"
        prs.save(path)
        return path

    def _title_slide(self, prs: Presentation, assessments: list[HealthAssessment]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        slide.shapes.title.text = "Monthly Executive Project Health"
        slide.placeholders[1].text = f"{len(assessments)} projects analyzed | Generated {datetime.now():%d %b %Y}"

    def _portfolio_health_slide(self, prs: Presentation, assessments: list[HealthAssessment]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[5])
        slide.shapes.title.text = "Portfolio Health"
        counts = Counter(item.overall_status.value for item in assessments)
        labels = [RagColor.GREEN.value, RagColor.AMBER.value, RagColor.RED.value]
        values = [counts.get(label, 0) for label in labels]
        chart_data = ChartData()
        chart_data.categories = labels
        chart_data.add_series("Projects", values)
        slide.shapes.add_chart(
            XL_CHART_TYPE.PIE,
            Inches(2.2),
            Inches(1.3),
            Inches(5.5),
            Inches(4.2),
            chart_data,
        )

    def _trend_slide(self, prs: Presentation, assessments: list[HealthAssessment]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Trend Analysis"
        body = slide.placeholders[1].text_frame
        body.text = "Current-period indicators across the portfolio:"
        for metric_name in ("Schedule Health", "Budget Health", "Milestone Health"):
            counts = Counter(
                metric.status.value
                for assessment in assessments
                for metric in assessment.metrics
                if metric.name == metric_name
            )
            paragraph = body.add_paragraph()
            paragraph.text = f"{metric_name}: {dict(counts)}"
            paragraph.level = 1

    def _risks_slide(self, prs: Presentation, assessments: list[HealthAssessment]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Emerging Risks"
        body = slide.placeholders[1].text_frame
        body.text = "Top recurring risks:"
        for risk, count in Counter(risk for assessment in assessments for risk in assessment.risks).most_common(6):
            paragraph = body.add_paragraph()
            paragraph.text = f"{risk} ({count})"
            paragraph.level = 1

    def _recommendations_slide(self, prs: Presentation, assessments: list[HealthAssessment]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Recommendations"
        body = slide.placeholders[1].text_frame
        body.text = "Executive actions:"
        for action, _ in Counter(action for assessment in assessments for action in assessment.recommendations).most_common(6):
            paragraph = body.add_paragraph()
            paragraph.text = action
            paragraph.level = 1

    def _high_risk_slide(self, prs: Presentation, assessments: list[HealthAssessment]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[5])
        slide.shapes.title.text = "High Risk Projects"
        high_risk = [item for item in assessments if item.overall_status == RagColor.RED]
        table = slide.shapes.add_table(max(2, len(high_risk) + 1), 4, Inches(0.5), Inches(1.4), Inches(9), Inches(3.8)).table
        headers = ["Project", "Owner", "Risk", "Action"]
        for index, header in enumerate(headers):
            table.cell(0, index).text = header
        for row_index, assessment in enumerate(high_risk[:8], start=1):
            table.cell(row_index, 0).text = assessment.project_name
            table.cell(row_index, 1).text = assessment.structured_data.owner or "TBD"
            table.cell(row_index, 2).text = assessment.risks[0] if assessment.risks else "RAG threshold breach"
            table.cell(row_index, 3).text = assessment.recommendations[0] if assessment.recommendations else "Executive review"

    def _conclusion_slide(self, prs: Presentation, assessments: list[HealthAssessment]) -> None:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Conclusion"
        body = slide.placeholders[1].text_frame
        red_count = sum(item.overall_status == RagColor.RED for item in assessments)
        amber_count = sum(item.overall_status == RagColor.AMBER for item in assessments)
        body.text = f"Key observations: {red_count} Red and {amber_count} Amber projects require governance attention."
        paragraph = body.add_paragraph()
        paragraph.text = "Next month's focus: schedule recovery, budget validation, milestone governance, and risk closure."
        paragraph.level = 1
        for paragraph in body.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(18)
