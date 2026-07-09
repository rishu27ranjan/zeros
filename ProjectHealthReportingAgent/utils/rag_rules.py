"""Deterministic RAG rule engine."""

from __future__ import annotations

from statistics import mean

from utils.models import HealthAssessment, MetricAssessment, ProjectPlan, RagColor, Sentiment


WEIGHTS = {
    "Schedule Health": 0.30,
    "Budget Health": 0.25,
    "Milestone Health": 0.20,
    "Risk / Blockers": 0.15,
    "Stakeholder Sentiment": 0.10,
}

SCORES = {RagColor.GREEN: 100.0, RagColor.AMBER: 65.0, RagColor.RED: 25.0}


def assess_project(plan: ProjectPlan) -> HealthAssessment:
    """Apply RAG rules to a project plan."""

    metrics = [
        _assess_schedule(plan),
        _assess_budget(plan),
        _assess_milestones(plan),
        _assess_blockers(plan),
        _assess_sentiment(plan),
    ]
    missing = [metric.name for metric in metrics if metric.missing]
    weighted_score = round(sum(SCORES[m.status] * m.weight for m in metrics), 2)
    overall = _overall_status(metrics, weighted_score)
    confidence = max(35, 100 - (len(missing) * 12))
    risks = _collect_risks(plan, metrics)
    recommendations = _recommendations(metrics)

    return HealthAssessment(
        project_name=plan.project_name,
        overall_status=overall,
        weighted_score=weighted_score,
        confidence_score=confidence,
        metrics=metrics,
        reasoning=_build_reasoning(plan.project_name, overall, metrics),
        risks=risks,
        recommendations=recommendations,
        missing_information=[f"{name} information unavailable or incomplete." for name in missing],
        structured_data=plan,
    )


def _assess_schedule(plan: ProjectPlan) -> MetricAssessment:
    values = [task.schedule_variance_percent for task in plan.tasks if task.schedule_variance_percent is not None]
    if not values:
        return MetricAssessment(
            name="Schedule Health",
            status=RagColor.AMBER,
            weight=WEIGHTS["Schedule Health"],
            value="Unavailable",
            reason="Schedule variance is missing; treated as Amber with reduced confidence.",
            missing=True,
        )
    average_delay = mean(values)
    if average_delay < 5:
        status = RagColor.GREEN
    elif average_delay <= 15:
        status = RagColor.AMBER
    else:
        status = RagColor.RED
    return MetricAssessment(
        name="Schedule Health",
        status=status,
        weight=WEIGHTS["Schedule Health"],
        value=f"{average_delay:.1f}% average schedule variance",
        reason=f"Average schedule delay is {average_delay:.1f}%.",
    )


def _assess_budget(plan: ProjectPlan) -> MetricAssessment:
    planned = sum(task.budget_planned or 0 for task in plan.tasks)
    actual = sum(task.budget_actual or 0 for task in plan.tasks)
    if planned <= 0 or actual <= 0:
        return MetricAssessment(
            name="Budget Health",
            status=RagColor.AMBER,
            weight=WEIGHTS["Budget Health"],
            value="Unavailable",
            reason="Budget information unavailable.",
            missing=True,
        )
    variance = ((actual - planned) / planned) * 100
    if variance <= 0:
        status = RagColor.GREEN
    elif variance <= 10:
        status = RagColor.AMBER
    else:
        status = RagColor.RED
    return MetricAssessment(
        name="Budget Health",
        status=status,
        weight=WEIGHTS["Budget Health"],
        value=f"{variance:.1f}% budget variance",
        reason=f"Actual spend is {variance:.1f}% versus planned budget.",
    )


def _assess_milestones(plan: ProjectPlan) -> MetricAssessment:
    milestones = [task for task in plan.tasks if task.is_milestone]
    if not milestones:
        return MetricAssessment(
            name="Milestone Health",
            status=RagColor.AMBER,
            weight=WEIGHTS["Milestone Health"],
            value="Unavailable",
            reason="No explicit milestones were found.",
            missing=True,
        )
    delayed = [task for task in milestones if _is_delayed(task.status) or (task.schedule_variance_percent or 0) > 5]
    critical_delayed = [task for task in delayed if task.is_critical]
    if critical_delayed:
        status = RagColor.RED
        reason = "A critical milestone is delayed or missed."
    elif delayed:
        status = RagColor.AMBER
        reason = "One or more milestones are delayed but may be recoverable."
    else:
        status = RagColor.GREEN
        reason = "All tracked milestones are on time."
    return MetricAssessment(
        name="Milestone Health",
        status=status,
        weight=WEIGHTS["Milestone Health"],
        value=f"{len(delayed)} of {len(milestones)} milestones delayed",
        reason=reason,
    )


def _assess_blockers(plan: ProjectPlan) -> MetricAssessment:
    blockers = [task.blocker for task in plan.tasks if task.blocker]
    if not blockers:
        return MetricAssessment(
            name="Risk / Blockers",
            status=RagColor.GREEN,
            weight=WEIGHTS["Risk / Blockers"],
            value="No blockers",
            reason="No unresolved blockers found.",
        )
    has_critical = any("critical" in blocker.lower() or "blocked" in blocker.lower() for blocker in blockers)
    status = RagColor.RED if has_critical else RagColor.AMBER
    reason = "Critical blocker is unresolved." if has_critical else "Medium blockers exist and need active management."
    return MetricAssessment(
        name="Risk / Blockers",
        status=status,
        weight=WEIGHTS["Risk / Blockers"],
        value=f"{len(blockers)} blockers",
        reason=reason,
    )


def _assess_sentiment(plan: ProjectPlan) -> MetricAssessment:
    text = " ".join(task.comments or "" for task in plan.tasks).lower()
    if not text.strip():
        return MetricAssessment(
            name="Stakeholder Sentiment",
            status=RagColor.AMBER,
            weight=WEIGHTS["Stakeholder Sentiment"],
            value=Sentiment.UNKNOWN.value,
            reason="Stakeholder comments are unavailable.",
            missing=True,
        )
    negative_terms = {"concern", "risk", "delay", "blocked", "unhappy", "dissatisfied", "escalate"}
    positive_terms = {"satisfied", "positive", "good", "confident", "on track", "happy"}
    negative_count = sum(term in text for term in negative_terms)
    positive_count = sum(term in text for term in positive_terms)
    if negative_count > positive_count:
        status, sentiment = RagColor.RED, Sentiment.NEGATIVE
    elif positive_count > negative_count:
        status, sentiment = RagColor.GREEN, Sentiment.POSITIVE
    else:
        status, sentiment = RagColor.AMBER, Sentiment.NEUTRAL
    return MetricAssessment(
        name="Stakeholder Sentiment",
        status=status,
        weight=WEIGHTS["Stakeholder Sentiment"],
        value=sentiment.value,
        reason=f"Comments indicate {sentiment.value.lower()} sentiment.",
    )


def _overall_status(metrics: list[MetricAssessment], weighted_score: float) -> RagColor:
    critical_names = {"Schedule Health", "Budget Health", "Milestone Health", "Risk / Blockers"}
    if any(metric.status == RagColor.RED and metric.name in critical_names for metric in metrics):
        return RagColor.RED
    amber_count = sum(metric.status == RagColor.AMBER for metric in metrics)
    if amber_count >= 2 or weighted_score < 75:
        return RagColor.AMBER
    return RagColor.GREEN


def _is_delayed(status: str | None) -> bool:
    return bool(status and any(term in status.lower() for term in ("delay", "late", "missed", "behind")))


def _collect_risks(plan: ProjectPlan, metrics: list[MetricAssessment]) -> list[str]:
    risks = {task.risk for task in plan.tasks if task.risk}
    risks.update(metric.reason for metric in metrics if metric.status in {RagColor.AMBER, RagColor.RED})
    return sorted(risk for risk in risks if risk)


def _recommendations(metrics: list[MetricAssessment]) -> list[str]:
    actions: list[str] = []
    for metric in metrics:
        if metric.status == RagColor.GREEN:
            continue
        if metric.name == "Schedule Health":
            actions.append("Review delayed tasks and create a recovery plan with accountable owners.")
        elif metric.name == "Budget Health":
            actions.append("Validate budget baseline, actual spend, and forecast-to-complete.")
        elif metric.name == "Milestone Health":
            actions.append("Escalate delayed milestones and confirm revised milestone dates.")
        elif metric.name == "Risk / Blockers":
            actions.append("Prioritize blocker resolution through executive decision support.")
        elif metric.name == "Stakeholder Sentiment":
            actions.append("Increase stakeholder communication and capture sentiment trends weekly.")
    return actions or ["Maintain current governance rhythm and continue weekly monitoring."]


def _build_reasoning(project_name: str, overall: RagColor, metrics: list[MetricAssessment]) -> str:
    drivers = [f"{metric.name}: {metric.status.value} ({metric.reason})" for metric in metrics]
    return f"{project_name} is assessed as {overall.value}. " + " ".join(drivers)
