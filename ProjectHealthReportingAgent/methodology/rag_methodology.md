# RAG Methodology for Project Health Reporting

This methodology defines how the AI Project Health Reporting Agent evaluates project health and creates executive-ready Green, Amber, or Red ratings. The agent combines deterministic governance rules with optional LLM-generated reasoning. The rules remain the source of truth for status calculation.

## Metrics and Weights

| Metric | Weight | Green | Amber | Red |
| --- | ---: | --- | --- | --- |
| Schedule Health | 30% | Schedule delay is 0-5% | Schedule delay is 5-15% | Schedule delay is greater than 15% |
| Budget Health | 25% | Actual spending is within planned budget | Spending exceeds planned budget by 5-10% | Spending exceeds planned budget by more than 10% |
| Milestone Health | 20% | All milestones are on time | One or more milestones are delayed but recoverable | A critical milestone is missed or delayed |
| Risk / Blockers | 15% | No unresolved blockers | Medium blockers exist and are being addressed | Critical blockers are unresolved and impacting progress |
| Stakeholder Sentiment | 10% | Stakeholders are satisfied or comments are positive | Stakeholder feedback is neutral or mixed | Stakeholders are dissatisfied or comments are negative |

## Overall RAG Calculation

1. Overall **Red** if any critical metric is Red: Schedule Health, Budget Health, Milestone Health, or Risk / Blockers.
2. Overall **Amber** if two or more metrics are Amber and no critical metric is Red.
3. Overall **Green** if all metrics are Green or only one metric is Amber.

The agent also calculates a weighted score using the metric weights. Green contributes 100 points, Amber contributes 65 points, and Red contributes 25 points before weighting. The score helps compare projects and track trends, while the RAG rules determine the final executive color.

## Missing Data Assumptions

When required data is missing, the agent does not fail. It marks the metric as incomplete, applies a conservative Amber rating for that metric where appropriate, reduces the confidence score, and clearly lists the missing information in the report. For example, if budget data is unavailable, the report states "Budget information unavailable" and lowers confidence.

## Example

For a project with 10% schedule delay, budget within plan, one missed critical milestone, no blockers, and positive stakeholder comments:

- Schedule Health: Amber
- Budget Health: Green
- Milestone Health: Red
- Risk / Blockers: Green
- Stakeholder Sentiment: Green

Overall Status: **Red**, because a critical milestone was missed.
