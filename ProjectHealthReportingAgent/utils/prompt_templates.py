"""Prompt templates for LLM-assisted executive reasoning."""

from __future__ import annotations


PROJECT_HEALTH_PROMPT = """
You are a senior PMO analyst writing an executive project health report.

Use the structured project data and RAG rule results below. Do not simply return
a color. Explain the health, reasons, risks, missing information, recommended
actions, and confidence score in concise executive language.

Structured data:
{project_json}

RAG rule assessment:
{assessment_json}

Return valid JSON with these keys:
executive_summary, reasoning, risks, recommendations, missing_information.
"""
