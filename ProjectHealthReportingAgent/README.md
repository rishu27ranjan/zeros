# AI Project Health Reporting Agent

A production-ready Streamlit and Python system that analyzes project plans, applies RAG methodology, generates weekly executive health reports, and creates a monthly portfolio PowerPoint presentation.

## Architecture Diagram

```text
Project Plan Files
PDF / Excel / CSV / MS Project Export
        |
        v
Readers and Parser
pdfplumber / pandas / openpyxl
        |
        v
Structured Project JSON
Pydantic models
        |
        v
RAG Rule Engine
Schedule, Budget, Milestones, Blockers, Sentiment
        |
        v
AI Reasoning Layer
OpenAI optional, deterministic fallback
        |
        v
Outputs
Markdown, JSON, HTML weekly reports and monthly PPTX
        |
        v
Streamlit Dashboard / CLI / Scheduler
```

## Folder Structure

```text
ProjectHealthReportingAgent/
├── README.md
├── requirements.txt
├── main.py
├── app.py
├── config.py
├── agents/
│   ├── rag_agent.py
│   ├── report_agent.py
│   ├── presentation_agent.py
│   └── scheduler.py
├── utils/
│   ├── pdf_reader.py
│   ├── excel_reader.py
│   ├── parser.py
│   ├── rag_rules.py
│   ├── prompt_templates.py
│   ├── logger.py
│   └── models.py
├── sample_projects/
├── outputs/
│   ├── weekly/
│   ├── monthly/
│   └── presentations/
├── methodology/
│   └── rag_methodology.md
└── slides/
```

## Installation

```bash
cd ProjectHealthReportingAgent
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Environment Variables

```bash
export OPENAI_API_KEY="your_api_key"
export OPENAI_MODEL="gpt-4o-mini"
export LOG_LEVEL="INFO"
export WEEKLY_RUN_TIME="09:00"
```

`OPENAI_API_KEY` is optional. Without it, the agent still runs using deterministic RAG rules and template-based executive reasoning.

## Running Locally

Streamlit dashboard:

```bash
streamlit run app.py
```

Batch generation from sample projects:

```bash
python main.py
```

Analyze a single file:

```bash
python main.py --file sample_projects/titan_s2p.csv
```

Start the Monday 9 AM scheduler:

```bash
python main.py --scheduler
```

## Example Input

Project files should contain columns such as:

```text
Project Name, Task, Owner, Status, Start Date, Finish Date, Completion %, Comments,
Schedule Variance %, Planned Budget, Actual Budget, Blocker, Risk, Is Milestone, Critical
```

PDF, Excel, CSV, and MS Project CSV exports are supported.

## Example Output

The weekly report includes:

- Executive Summary
- Project Metrics
- RAG Status
- Reasoning
- Risks
- Recommendations
- Missing Data
- Confidence Score

The monthly presentation includes:

1. Executive Summary
2. Portfolio Health
3. Trend Analysis
4. Emerging Risks
5. Recommendations
6. High Risk Projects
7. Conclusion

## Future Improvements

- Persist historical reports in a database for true month-over-month trends.
- Add role-based authentication for executive dashboards.
- Integrate with Jira, Azure DevOps, MS Project Online, and SharePoint.
- Add automated email distribution.
- Add embedding-based retrieval over project documents for richer RAG context.
