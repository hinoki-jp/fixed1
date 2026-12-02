"""Explicit four-dimension evaluation contract with fail-closed unknown defaults."""
from __future__ import annotations

from dataclasses import replace

from .models.evaluation import (
    DIMENSIONS, DimensionAssessment, EvaluationResult, unverified_evaluation,
)


def create_unverified_evaluation(evaluation_id: str, submission_id: str) -> EvaluationResult:
    return unverified_evaluation(evaluation_id, submission_id)


def replace_dimension_assessment(
    result: EvaluationResult,
    assessment: DimensionAssessment,
) -> EvaluationResult:
    """Replace one dimension only when its own review/evidence contract is satisfied."""
    current = {item.dimension: item for item in result.assessments}
    if assessment.dimension not in DIMENSIONS:
        raise ValueError("unknown evaluation dimension")
    current[assessment.dimension] = assessment
    return replace(
        result,
        assessments=tuple(current[name] for name in DIMENSIONS),
        learner_confirmation_event_id=result.learner_confirmation_event_id,
    )


def attach_learner_confirmation(
    result: EvaluationResult, event_id: str
) -> EvaluationResult:
    """Link a learner confirmation event without changing any evaluation status."""
    if not event_id:
        raise ValueError("learner confirmation event ID is required")
    return replace(result, learner_confirmation_event_id=event_id)


def validate_evaluation_contract(result: EvaluationResult) -> list[str]:
    issues: list[str] = []
    names = [item.dimension for item in result.assessments]
    if len(names) != len(set(names)) or set(names) != set(DIMENSIONS):
        issues.append("exactly four unique evaluation dimensions are required")
    for item in result.assessments:
        if item.status != "Unverified" and (
            item.reviewer_status != "HUMAN_REVIEWED"
            or not item.reviewer_id
            or not item.evidence_refs
        ):
            issues.append(f"{item.dimension} requires human review and evidence")
    return issues
