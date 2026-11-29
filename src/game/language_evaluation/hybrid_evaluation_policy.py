"""Versioned Hybrid v1 evidence mapping, kept outside evaluation orchestration."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Protocol

from src.game.language_evaluation.accepted_answer_matcher import AcceptedAnswerMatch
from src.game.language_evaluation.evaluation_models import (
    DIMENSION_ORDER,
    DimensionResult,
    EVIDENCE_DATASET_VERSION,
    EVALUATION_POLICY_VERSION,
    EvaluationStatus,
    MatchType,
    unverified_dimensions,
)


@dataclass(frozen=True)
class EvaluationEvidence:
    """Evidence gathered by orchestration, with no judgment applied yet."""

    scenario_id: str
    submission_state: str
    is_incomplete: bool
    scenario_review_status: str
    dimension_statuses: Mapping[str, str]
    accepted_match: AcceptedAnswerMatch | None = None
    unverified_match: AcceptedAnswerMatch | None = None

    def __post_init__(self) -> None:
        statuses = dict(self.dimension_statuses)
        if tuple(statuses) != DIMENSION_ORDER:
            raise ValueError(f"dimension_statuses must contain {DIMENSION_ORDER!r} in stable order")
        object.__setattr__(self, "dimension_statuses", MappingProxyType(statuses))


@dataclass(frozen=True)
class PolicyDecision:
    match_type: MatchType
    dimensions: Mapping[str, DimensionResult]
    matched_answer_id: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "match_type", MatchType(self.match_type))
        copied = dict(self.dimensions)
        if tuple(copied) != DIMENSION_ORDER:
            raise ValueError(f"policy dimensions must contain {DIMENSION_ORDER!r} in stable order")
        object.__setattr__(self, "dimensions", MappingProxyType(copied))


class EvaluationPolicy(Protocol):
    """Extension point for future versioned evidence policies."""

    version: str
    evidence_dataset_version: str

    def evaluate(self, evidence: EvaluationEvidence) -> PolicyDecision: ...


class HybridEvaluationPolicy:
    """C1 policy: only an approved exact answer can receive dimension-level Good."""

    version = EVALUATION_POLICY_VERSION
    evidence_dataset_version = EVIDENCE_DATASET_VERSION

    def evaluate(self, evidence: EvaluationEvidence) -> PolicyDecision:
        if not isinstance(evidence, EvaluationEvidence):
            raise TypeError("evidence must be an EvaluationEvidence")
        if evidence.is_incomplete:
            return PolicyDecision(
                MatchType.NOT_EVALUATED_INCOMPLETE,
                unverified_dimensions("Construction is incomplete; no language judgment was made."),
            )

        accepted = evidence.accepted_match
        if (accepted is not None
                and accepted.answer_status in {"verified", "unverified"}
                and accepted.review_status in {"draft", "needs_review", "approved", "rejected"}
                and evidence.scenario_review_status in {"draft", "needs_review", "approved", "rejected"}
                and evidence.scenario_review_status == "approved"
                and accepted.answer_status == "verified"
                and accepted.review_status == "approved"):
            dimensions = {}
            for name in DIMENSION_ORDER:
                status = evidence.dimension_statuses[name]
                if status not in {"verified", "unverified"}:
                    raise ValueError(f"invalid Scenario evaluation status for {name!r}: {status!r}")
                if status == "verified":
                    dimensions[name] = DimensionResult(
                        name,
                        EvaluationStatus.GOOD,
                        evidence_ids=(accepted.answer_id,),
                        explanation="Exact approved Accepted Answer match under the Hybrid v1 policy.",
                    )
                else:
                    dimensions[name] = DimensionResult(
                        name,
                        EvaluationStatus.UNVERIFIED,
                        explanation="Scenario evidence for this dimension is unverified.",
                    )
            return PolicyDecision(MatchType.ACCEPTED_MATCH, dimensions, accepted.answer_id)

        if evidence.unverified_match is not None:
            return PolicyDecision(
                MatchType.UNVERIFIED_MATCH,
                unverified_dimensions("This answer is not approved evidence and cannot support a language judgment."),
            )
        return PolicyDecision(
            MatchType.NO_MATCH,
            unverified_dimensions("No applicable approved evidence is available for this construction."),
        )
