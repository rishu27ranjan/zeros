"""Streamlit dashboard for the Project Health Reporting Agent."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from agents.presentation_agent import MonthlyPresentationAgent
from agents.rag_agent import ProjectHealthAgent
from agents.report_agent import WeeklyReportAgent
from config import ensure_directories
from utils.models import HealthAssessment, RagColor


ensure_directories()

st.set_page_config(page_title="Project Health Agent", layout="wide")

STATUS_COLORS = {
    RagColor.GREEN.value: "#16a34a",
    RagColor.AMBER.value: "#d97706",
    RagColor.RED.value: "#dc2626",
}


def main() -> None:
    st.title("AI Project Health Reporting Agent")

    with st.sidebar:
        st.header("Project Plan")
        uploaded_files = st.file_uploader(
            "Upload PDF, Excel, CSV, or MS Project CSV export",
            type=["pdf", "xlsx", "xls", "xlsm", "csv", "txt"],
            accept_multiple_files=True,
        )
        analyze = st.button("Analyze Project", type="primary", use_container_width=True)

    if analyze and uploaded_files:
        assessments = _analyze_uploads(uploaded_files)
        st.session_state["assessments"] = assessments
        if not assessments:
            st.warning("No project data could be extracted. Try a CSV/Excel export or a text-based PDF.")
            return
    elif "assessments" not in st.session_state:
        st.info("Upload one or more project plans to generate health reports.")
        return

    assessments: list[HealthAssessment] = st.session_state.get("assessments", [])
    if not assessments:
        return

    _render_portfolio(assessments)
    for assessment in assessments:
        _render_assessment(assessment)

    if len(assessments) >= 1:
        presentation_path = MonthlyPresentationAgent().generate(assessments)
        st.download_button(
            "Download Monthly Presentation",
            data=presentation_path.read_bytes(),
            file_name=presentation_path.name,
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )


def _analyze_uploads(uploaded_files: list) -> list[HealthAssessment]:
    health_agent = ProjectHealthAgent()
    assessments: list[HealthAssessment] = []
    for uploaded in uploaded_files:
        suffix = Path(uploaded.name).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded.getbuffer())
            tmp_path = Path(tmp.name)
        try:
            assessment = health_agent.analyze_file(tmp_path)
        except Exception as error:
            st.error(f"{uploaded.name}: {error}")
            continue

        if assessment.project_name == tmp_path.stem:
            project_name = Path(uploaded.name).stem
            assessment.project_name = project_name
            assessment.structured_data.project_name = project_name
        assessments.append(assessment)
    return assessments


def _render_portfolio(assessments: list[HealthAssessment]) -> None:
    status_counts = pd.DataFrame(
        [{"Status": item.overall_status.value, "Project": item.project_name} for item in assessments]
    )
    left, right = st.columns([1, 2])
    with left:
        st.metric("Projects", len(assessments))
        st.metric("Average Confidence", f"{sum(item.confidence_score for item in assessments) / len(assessments):.0f}%")
    with right:
        fig = px.histogram(
            status_counts,
            x="Status",
            color="Status",
            color_discrete_map=STATUS_COLORS,
            category_orders={"Status": ["Green", "Amber", "Red"]},
            title="Portfolio Health",
        )
        fig.update_layout(showlegend=False, bargap=0.35)
        st.plotly_chart(fig, use_container_width=True)


def _render_assessment(assessment: HealthAssessment) -> None:
    color = STATUS_COLORS[assessment.overall_status.value]
    with st.container(border=True):
        st.markdown(
            f"<h2 style='margin-bottom:0'>{assessment.project_name}</h2>"
            f"<div style='font-size:32px;color:{color};font-weight:700'>{assessment.overall_status.value}</div>",
            unsafe_allow_html=True,
        )
        col1, col2, col3 = st.columns(3)
        col1.metric("Weighted Score", f"{assessment.weighted_score:.1f}")
        col2.metric("Confidence", f"{assessment.confidence_score}%")
        col3.metric("Tasks", len(assessment.structured_data.tasks))

        st.subheader("Reason")
        st.write(assessment.reasoning)

        metrics = pd.DataFrame(
            [metric.model_dump() for metric in assessment.metrics],
            columns=["name", "status", "value", "reason", "weight", "missing"],
        )
        st.dataframe(metrics, use_container_width=True, hide_index=True)

        left, right = st.columns(2)
        with left:
            st.subheader("Risks")
            for risk in assessment.risks or ["No material risks identified."]:
                st.write(f"- {risk}")
        with right:
            st.subheader("Recommendations")
            for item in assessment.recommendations:
                st.write(f"- {item}")

        if assessment.missing_information:
            st.subheader("Missing Information")
            for item in assessment.missing_information:
                st.write(f"- {item}")

        report_paths = WeeklyReportAgent().generate(assessment)
        downloads = st.columns(3)
        for column, key in zip(downloads, ("markdown", "json", "html")):
            path = report_paths[key]
            column.download_button(
                f"Download {key.upper()}",
                data=path.read_bytes(),
                file_name=path.name,
                mime="text/plain" if key != "html" else "text/html",
            )


if __name__ == "__main__":
    main()
