"""Immutable public result types for deterministic language evaluation."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping


DIMENSION_ORDER = ("grammar", "naturalness", "context", "meaning")
EVALUATION_POLICY_VERSION = "hybrid-v1"
EVIDENCE_DATASET_VERSION = "scenario-schema-v1"


class EvaluationStatus(str, Enum):
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    NEEDS_IMPROVEMENT = "needs_improvement"
    UNVERIFIED = "unverified"


class MatchType(str, Enum):
    ACCEPTED_MATCH = "accepted_match"
    UNVERIFIED_MATCH = "unverified_match"
    REVIEWED_CASE_MATCH = "reviewed_case_match"
    NO_MATCH = "no_match"
    NOT_EVALUATED_INCOMPLETE = "not_evaluated_incomplete"


@dataclass(frozen=True, order=True)
class NormalizedParticleAssignment:
    """Semantic particle assignment; deliberately excludes UI tile identity."""

    token_id: str
    slot_id: str
    particle: str


@dataclass(frozen=True)
class DimensionResult:
    dimension: str
    status: EvaluationStatus
    evidence_ids: tuple[str, ...] = ()
    explanation: str = ""
    feedback_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.dimension not in DIMENSION_ORDER:
            raise ValueError(f"invalid dimension: {self.dimension!r}")
        try:
            status = EvaluationStatus(self.status)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"invalid evaluation status: {self.status!r}") from exc
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "evidence_ids", _string_tuple(self.evidence_ids, "evidence_ids"))
        object.__setattr__(self, "feedback_ids", _string_tuple(self.feedback_ids, "feedback_ids"))
        if not isinstance(self.explanation, str):
            raise ValueError("explanation must be text")


@dataclass(frozen=True)
class EvaluationResult:
    scenario_id: str
    submission_state: str
    match_type: MatchType
    matched_answer_id: str | None
    dimensions: Mapping[str, DimensionResult]
    feedback: tuple = ()
    evaluation_policy_version: str = EVALUATION_POLICY_VERSION
    evidence_dataset_version: str = EVIDENCE_DATASET_VERSION

    def __post_init__(self) -> None:
        _nonempty(self.scenario_id, "scenario_id")
        if not isinstance(self.submission_state, str) or self.submission_state not in {
            "EMPTY", "BUILDING", "PARTIAL", "COMPLETE"
        }:
            raise ValueError("submission_state must be EMPTY, BUILDING, PARTIAL, or COMPLETE")
        try:
            match_type = MatchType(self.match_type)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"invalid match_type: {self.match_type!r}") from exc
        object.__setattr__(self, "match_type", match_type)
        if self.matched_answer_id is not None:
            _nonempty(self.matched_answer_id, "matched_answer_id")
        if not isinstance(self.dimensions, Mapping):
            raise ValueError("dimensions must be a mapping")
        copied = dict(self.dimensions)
        if tuple(copied) != DIMENSION_ORDER:
            raise ValueError(f"dimensions must contain exactly {DIMENSION_ORDER!r} in stable order")
        for name, result in copied.items():
            if not isinstance(result, DimensionResult) or result.dimension != name:
                raise ValueError(f"dimension result for {name!r} is invalid")
        object.__setattr__(self, "dimensions", MappingProxyType(copied))
        object.__setattr__(self, "feedback", _string_tuple(self.feedback, "feedback"))
        _nonempty(self.evaluation_policy_version, "evaluation_policy_version")
        _nonempty(self.evidence_dataset_version, "evidence_dataset_version")

    def to_dict(self) -> dict:
        """Return a stable JSON-compatible representation in contract order."""
        return {
            "scenario_id": self.scenario_id,
            "submission_state": self.submission_state,
            "match_type": self.match_type.value,
            "matched_answer_id": self.matched_answer_id,
            "dimensions": {
                key: {
                    "dimension": value.dimension,
                    "status": value.status.value,
                    "evidence_ids": list(value.evidence_ids),
                    "explanation": value.explanation,
                    "feedback_ids": list(value.feedback_ids),
                }
                for key, value in self.dimensions.items()
            },
            "feedback": list(self.feedback),
            "evaluation_policy_version": self.evaluation_policy_version,
            "evidence_dataset_version": self.evidence_dataset_version,
        }


def unverified_dimensions(explanation: str) -> dict[str, DimensionResult]:
    return {
        dimension: DimensionResult(dimension, EvaluationStatus.UNVERIFIED, explanation=explanation)
        for dimension in DIMENSION_ORDER
    }


def _nonempty(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _string_tuple(value: object, name: str) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of strings")
    try:
        result = tuple(value)
    except TypeError as exc:
        raise ValueError(f"{name} must be a sequence of strings") from exc
    if any(not isinstance(item, str) or not item.strip() for item in result):
        raise ValueError(f"{name} must contain non-empty strings")
    return result
