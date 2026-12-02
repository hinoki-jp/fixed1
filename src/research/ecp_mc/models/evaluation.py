"""Four-dimension evaluation contract; unknown evidence stays Unverified."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

EvaluationDimension = Literal["Grammar", "Naturalness", "Context", "Meaning"]
EvaluationStatus = Literal["Good", "Acceptable", "Needs improvement", "Unverified"]
DIMENSIONS = ("Grammar", "Naturalness", "Context", "Meaning")
STATUSES = ("Good", "Acceptable", "Needs improvement", "Unverified")


@dataclass(frozen=True, slots=True)
class DimensionAssessment:
    dimension: EvaluationDimension
    status: EvaluationStatus = "Unverified"
    evidence_refs: tuple[str, ...] = ()
    reviewer_status: str = "NOT_REVIEWED"
    reviewer_id: str | None = None
    note: str | None = None

    def __post_init__(self) -> None:
        if self.dimension not in DIMENSIONS or self.status not in STATUSES:
            raise ValueError("unsupported evaluation dimension or status")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(value, str) or not value for value in self.evidence_refs
        ):
            raise ValueError("evaluation evidence references must be immutable non-empty strings")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(value, str) or not value for value in self.evidence_refs
        ):
            raise ValueError("evaluation evidence_refs must be an immutable tuple of non-empty references")
        if self.status != "Unverified":
            if self.reviewer_status != "HUMAN_REVIEWED" or not self.reviewer_id or not self.evidence_refs:
                raise ValueError("non-Unverified assessment requires human reviewer and explicit evidence")
        if self.status == "Unverified" and self.reviewer_status not in {
            "NOT_REVIEWED", "AI_REVIEWED_RESEARCH_ONLY", "HUMAN_REVIEWED"
        }:
            raise ValueError("unsupported review status")


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    evaluation_id: str
    source_submission_id: str
    assessments: tuple[DimensionAssessment, ...]
    contract_version: str = "four-dimension-evaluation-v1"
    learner_confirmation_event_id: str | None = None

    def __post_init__(self) -> None:
        if not self.evaluation_id or not self.source_submission_id or not self.contract_version:
            raise ValueError("evaluation, source submission and contract version are required")
        if not isinstance(self.assessments, tuple):
            raise ValueError("evaluation assessments must be an immutable tuple")
        if self.learner_confirmation_event_id is not None and not self.learner_confirmation_event_id:
            raise ValueError("learner confirmation event ID cannot be empty")
        names = [assessment.dimension for assessment in self.assessments]
        if len(names) != len(set(names)) or set(names) != set(DIMENSIONS):
            raise ValueError("exactly one assessment for each of the four dimensions is required")


def unverified_evaluation(evaluation_id: str, submission_id: str) -> EvaluationResult:
    return EvaluationResult(
        evaluation_id=evaluation_id,
        source_submission_id=submission_id,
        assessments=tuple(DimensionAssessment(dimension=name) for name in DIMENSIONS),
    )
