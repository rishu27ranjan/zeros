"""AI-assisted project health analysis agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langchain_core.prompts import PromptTemplate
from openai import OpenAI

from config import settings
from utils.logger import get_logger
from utils.models import HealthAssessment, ProjectPlan
from utils.parser import parse_project_file
from utils.prompt_templates import PROJECT_HEALTH_PROMPT
from utils.rag_rules import assess_project


logger = get_logger(__name__)


class ProjectHealthAgent:
    """Analyze project plans and generate health assessments."""

    def __init__(self, use_llm: bool = True) -> None:
        self.use_llm = use_llm and bool(settings.openai_api_key)
        self.client = OpenAI(api_key=settings.openai_api_key) if self.use_llm else None

    def analyze_file(self, path: Path) -> HealthAssessment:
        """Parse and assess a project plan file."""

        plan = parse_project_file(path)
        return self.analyze_plan(plan)

    def analyze_plan(self, plan: ProjectPlan) -> HealthAssessment:
        """Assess an already parsed plan and optionally enhance reasoning with an LLM."""

        assessment = assess_project(plan)
        if not self.use_llm or not self.client:
            return assessment

        try:
            enhanced = self._generate_llm_reasoning(plan, assessment)
        except Exception:
            logger.exception("LLM enhancement failed; using deterministic reasoning.")
            return assessment

        assessment.reasoning = enhanced.get("reasoning") or enhanced.get("executive_summary") or assessment.reasoning
        assessment.risks = _merge_unique(assessment.risks, enhanced.get("risks", []))
        assessment.recommendations = _merge_unique(assessment.recommendations, enhanced.get("recommendations", []))
        assessment.missing_information = _merge_unique(
            assessment.missing_information,
            enhanced.get("missing_information", []),
        )
        return assessment

    def _generate_llm_reasoning(self, plan: ProjectPlan, assessment: HealthAssessment) -> dict[str, Any]:
        prompt = PromptTemplate.from_template(PROJECT_HEALTH_PROMPT).format(
            project_json=plan.model_dump_json(indent=2),
            assessment_json=assessment.model_dump_json(indent=2),
        )
        response = self.client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "Return concise, valid JSON for executive project reporting."},
                {"role": "user", "content": prompt},
            ],
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)


def _merge_unique(existing: list[str], incoming: Any) -> list[str]:
    if isinstance(incoming, str):
        incoming = [incoming]
    if not isinstance(incoming, list):
        return existing
    merged = list(existing)
    for item in incoming:
        text = str(item).strip()
        if text and text not in merged:
            merged.append(text)
    return merged
