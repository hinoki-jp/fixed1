"""Versioned, immutable evidence and decision contracts for Language Evaluation C2.1.

These contracts are additive: C1 and Hybrid v1 remain unchanged until a later
policy-integration phase. Contracts validate structure and traceability; they
do not make linguistic judgments.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER


class EvidenceContractError(ValueError):
    """Raised when evidence records or decisions violate their contract."""


class EvidenceType(str, Enum):
    ACCEPTED_ANSWER = "accepted_answer"
    REVIEWED_ALTERNATIVE = "reviewed_alternative"
    REVIEWED_CASE = "reviewed_case"
    NEGATIVE_CASE = "negative_case"
    UNVERIFIED_CANDIDATE = "unverified_candidate"


class ReviewStatus(str, Enum):
    DRAFT = "draft"
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class EvidenceStatus(str, Enum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"


class MatchMethod(str, Enum):
    NONE = "none"
    EXACT_STRUCTURAL = "exact_structural"
    REVIEWED_ALTERNATIVE = "reviewed_alternative"
    REVIEWED_CASE = "reviewed_case"
    MANUAL_REVIEW = "manual_review"


@dataclass(frozen=True)
class EvidenceProvenance:
    """Traceable origin; provenance is not an evaluation judgment."""

    source_type: str
    source_id: str
    source_version: str
    locator: str | None = None

    def __post_init__(self) -> None:
        for name in ("source_type", "source_id", "source_version"):
            _required_text(getattr(self, name), name)
        if self.locator is not None and not isinstance(self.locator, str):
            raise EvidenceContractError("locator must be text or None")


@dataclass(frozen=True)
class EvidenceRecord:
    """One reviewable evidence item with explicit scenario and dimension scope."""

    evidence_id: str
    scenario_id: str
    evidence_type: EvidenceType
    dimension_scope: tuple[str, ...]
    review_status: ReviewStatus
    provenance: EvidenceProvenance
    record_version: str
    evidence_status: EvidenceStatus = EvidenceStatus.UNVERIFIED
    context_scope: tuple[str, ...] = ()
    intent_scope: tuple[str, ...] = ()
    match_method: MatchMethod = MatchMethod.NONE
    matched_submission_facts: tuple[str, ...] = ()
    rationale: str = ""
    feedback_refs: tuple[str, ...] = ()
    dimension_outcomes: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        for name in ("evidence_id", "scenario_id", "record_version"):
            _required_text(getattr(self, name), name)
        for name, enum_type in (
            ("evidence_type", EvidenceType),
            ("review_status", ReviewStatus),
            ("evidence_status", EvidenceStatus),
            ("match_method", MatchMethod),
        ):
            try:
                object.__setattr__(self, name, enum_type(getattr(self, name)))
            except (TypeError, ValueError) as exc:
                raise EvidenceContractError(f"invalid {name}: {getattr(self, name)!r}") from exc
        if not isinstance(self.provenance, EvidenceProvenance):
            raise EvidenceContractError("provenance must be an EvidenceProvenance")
        scope = _dimension_tuple(self.dimension_scope, "dimension_scope")
        if not scope:
            raise EvidenceContractError("dimension_scope must include at least one dimension")
        object.__setattr__(self, "dimension_scope", scope)
        for name in ("context_scope", "intent_scope", "matched_submission_facts", "feedback_refs"):
            object.__setattr__(self, name, _text_tuple(getattr(self, name), name))
        if not isinstance(self.rationale, str):
            raise EvidenceContractError("rationale must be text")
        outcomes = tuple(tuple(item) for item in self.dimension_outcomes)
        if any(len(item) != 2 for item in outcomes):
            raise EvidenceContractError("dimension_outcomes must contain (dimension, status) pairs")
        outcome_dimensions = tuple(item[0] for item in outcomes)
        valid_statuses = {"good", "acceptable", "needs_improvement", "unverified", "not_evaluated"}
        if (len(outcome_dimensions) != len(set(outcome_dimensions))
                or any(dimension not in scope for dimension in outcome_dimensions)
                or any(status not in valid_statuses for _, status in outcomes)):
            raise EvidenceContractError("dimension_outcomes must use unique in-scope dimensions and valid statuses")
        object.__setattr__(self, "dimension_outcomes", outcomes)
        if self.match_method is MatchMethod.NONE and self.matched_submission_facts:
            raise EvidenceContractError("matched_submission_facts require a match_method")
        if self.match_method is not MatchMethod.NONE and not self.matched_submission_facts:
            raise EvidenceContractError("a match_method requires matched_submission_facts")

    def applies_to(self, dimension: str) -> bool:
        return dimension in self.dimension_scope


@dataclass(frozen=True)
class EvidenceCollection:
    """Immutable evidence snapshot for one scenario and dataset version."""

    scenario_id: str
    dataset_version: str
    records: tuple[EvidenceRecord, ...]

    def __post_init__(self) -> None:
        _required_text(self.scenario_id, "scenario_id")
        _required_text(self.dataset_version, "dataset_version")
        if isinstance(self.records, (str, bytes)):
            raise EvidenceContractError("records must be a sequence of EvidenceRecord values")
        try:
            records = tuple(self.records)
        except TypeError as exc:
            raise EvidenceContractError("records must be a sequence of EvidenceRecord values") from exc
        if any(not isinstance(record, EvidenceRecord) for record in records):
            raise EvidenceContractError("records must contain only EvidenceRecord values")
        if any(record.scenario_id != self.scenario_id for record in records):
            raise EvidenceContractError("all evidence records must belong to the collection scenario")
        ids = tuple(record.evidence_id for record in records)
        if len(ids) != len(set(ids)):
            raise EvidenceContractError("evidence_id values must be unique within a collection")
        object.__setattr__(self, "records", records)

    def for_dimension(self, dimension: str) -> tuple[EvidenceRecord, ...]:
        if dimension not in DIMENSION_ORDER:
            raise EvidenceContractError(f"invalid dimension: {dimension!r}")
        return tuple(record for record in self.records if record.applies_to(dimension))

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "dataset_version": self.dataset_version,
            "records": [
                {
                    "evidence_id": record.evidence_id,
                    "scenario_id": record.scenario_id,
                    "evidence_type": record.evidence_type.value,
                    "dimension_scope": list(record.dimension_scope),
                    "review_status": record.review_status.value,
                    "evidence_status": record.evidence_status.value,
                    "context_scope": list(record.context_scope),
                    "intent_scope": list(record.intent_scope),
                    "match_method": record.match_method.value,
                    "matched_submission_facts": list(record.matched_submission_facts),
                    "rationale": record.rationale,
                    "feedback_refs": list(record.feedback_refs),
                    "dimension_outcomes": {dimension: status for dimension, status in record.dimension_outcomes},
                    "provenance": {
                        "source_type": record.provenance.source_type,
                        "source_id": record.provenance.source_id,
                        "source_version": record.provenance.source_version,
                        "locator": record.provenance.locator,
                    },
                    "record_version": record.record_version,
                }
                for record in self.records
            ],
        }


class DecisionStatus(str, Enum):
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    NEEDS_IMPROVEMENT = "needs_improvement"
    UNVERIFIED = "unverified"
    NOT_EVALUATED = "not_evaluated"


class DecisionReasonCode(str, Enum):
    EVIDENCE_SUPPORTED = "evidence_supported"
    EVIDENCE_INSUFFICIENT = "evidence_insufficient"
    EVIDENCE_CONFLICT = "evidence_conflict"
    EVIDENCE_UNVERIFIED = "evidence_unverified"
    REVIEW_REQUIRED = "review_required"
    SUBMISSION_INCOMPLETE = "submission_incomplete"
    NO_APPLICABLE_EVIDENCE = "no_applicable_evidence"


_QUALITY_STATUSES = {
    DecisionStatus.GOOD, DecisionStatus.ACCEPTABLE, DecisionStatus.NEEDS_IMPROVEMENT
}


@dataclass(frozen=True)
class DimensionDecision:
    """One dimension outcome with traceable rationale and review signal."""

    dimension: str
    status: DecisionStatus
    evidence_ids: tuple[str, ...]
    reason_code: DecisionReasonCode
    explanation: str = ""
    feedback_ids: tuple[str, ...] = ()
    requires_review: bool = False

    def __post_init__(self) -> None:
        if self.dimension not in DIMENSION_ORDER:
            raise EvidenceContractError(f"invalid dimension: {self.dimension!r}")
        for name, enum_type in (("status", DecisionStatus), ("reason_code", DecisionReasonCode)):
            try:
                object.__setattr__(self, name, enum_type(getattr(self, name)))
            except (TypeError, ValueError) as exc:
                raise EvidenceContractError(f"invalid {name}: {getattr(self, name)!r}") from exc
        object.__setattr__(self, "evidence_ids", _text_tuple(self.evidence_ids, "evidence_ids"))
        object.__setattr__(self, "feedback_ids", _text_tuple(self.feedback_ids, "feedback_ids"))
        if not isinstance(self.explanation, str):
            raise EvidenceContractError("explanation must be text")
        if type(self.requires_review) is not bool:
            raise EvidenceContractError("requires_review must be boolean")
        if self.status in _QUALITY_STATUSES and not self.evidence_ids:
            raise EvidenceContractError("quality decisions require supporting evidence_ids")
        if self.status is DecisionStatus.NOT_EVALUATED:
            if self.reason_code is not DecisionReasonCode.SUBMISSION_INCOMPLETE:
                raise EvidenceContractError("NOT_EVALUATED requires SUBMISSION_INCOMPLETE reason")
            if self.evidence_ids or self.feedback_ids:
                raise EvidenceContractError("NOT_EVALUATED cannot cite judgment or feedback evidence")
        elif self.reason_code is DecisionReasonCode.SUBMISSION_INCOMPLETE:
            raise EvidenceContractError("SUBMISSION_INCOMPLETE reason requires NOT_EVALUATED")


@dataclass(frozen=True)
class EvaluationDecision:
    """Versioned four-dimension decision envelope, independent of C1 PolicyDecision."""

    scenario_id: str
    submission_state: str
    dimensions: Mapping[str, DimensionDecision]
    policy_version: str
    evidence_dataset_version: str
    contract_version: str = "decision-contract-v1"
    matcher_version: str = "not_applicable"

    def __post_init__(self) -> None:
        _required_text(self.scenario_id, "scenario_id")
        if not isinstance(self.submission_state, str) or self.submission_state not in {
            "EMPTY", "BUILDING", "PARTIAL", "COMPLETE"
        }:
            raise EvidenceContractError("invalid submission_state")
        for name in ("policy_version", "evidence_dataset_version", "contract_version", "matcher_version"):
            _required_text(getattr(self, name), name)
        if not isinstance(self.dimensions, Mapping):
            raise EvidenceContractError("dimensions must be a mapping")
        copied = dict(self.dimensions)
        if tuple(copied) != DIMENSION_ORDER:
            raise EvidenceContractError(f"dimensions must contain exactly {DIMENSION_ORDER!r} in stable order")
        for name, decision in copied.items():
            if not isinstance(decision, DimensionDecision) or decision.dimension != name:
                raise EvidenceContractError(f"decision for {name!r} is invalid")
        incomplete = self.submission_state != "COMPLETE"
        if incomplete:
            if any(item.status is not DecisionStatus.NOT_EVALUATED for item in copied.values()):
                raise EvidenceContractError("incomplete submissions require NOT_EVALUATED for every dimension")
        elif any(item.reason_code is DecisionReasonCode.SUBMISSION_INCOMPLETE for item in copied.values()):
            raise EvidenceContractError("complete submissions cannot use SUBMISSION_INCOMPLETE reason")
        object.__setattr__(self, "dimensions", MappingProxyType(copied))

    def validate_evidence(self, collection: EvidenceCollection) -> None:
        """Validate every decision reference against its scenario and dimension scope.

        Player-facing quality judgments require approved, verified evidence.
        This is structural safety validation, not a policy that assigns grades.
        """
        if not isinstance(collection, EvidenceCollection):
            raise EvidenceContractError("collection must be an EvidenceCollection")
        if collection.scenario_id != self.scenario_id:
            raise EvidenceContractError("decision and evidence collection scenario_id differ")
        by_id = {record.evidence_id: record for record in collection.records}
        for dimension, decision in self.dimensions.items():
            for evidence_id in decision.evidence_ids:
                record = by_id.get(evidence_id)
                if record is None:
                    raise EvidenceContractError(f"unknown evidence_id: {evidence_id}")
                if not record.applies_to(dimension):
                    raise EvidenceContractError(f"evidence {evidence_id} is out of scope for {dimension}")
                if decision.status in _QUALITY_STATUSES and (
                    record.review_status is not ReviewStatus.APPROVED
                    or record.evidence_status is not EvidenceStatus.VERIFIED
                    or record.evidence_type is EvidenceType.UNVERIFIED_CANDIDATE
                    or dict(record.dimension_outcomes).get(dimension) != decision.status.value
                ):
                    raise EvidenceContractError(
                        f"quality decision for {dimension} requires approved, verified, dimension-matched evidence"
                    )
            if decision.feedback_ids:
                allowed_feedback = {
                    ref for record in collection.records
                    if record.applies_to(dimension)
                    and record.review_status is ReviewStatus.APPROVED
                    and record.evidence_status is EvidenceStatus.VERIFIED
                    and record.evidence_type is not EvidenceType.UNVERIFIED_CANDIDATE
                    for ref in record.feedback_refs
                }
                if not set(decision.feedback_ids).issubset(allowed_feedback):
                    raise EvidenceContractError(f"feedback reference for {dimension} is not approved evidence feedback")

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "submission_state": self.submission_state,
            "dimensions": {
                name: {
                    "dimension": item.dimension,
                    "status": item.status.value,
                    "evidence_ids": list(item.evidence_ids),
                    "reason_code": item.reason_code.value,
                    "explanation": item.explanation,
                    "feedback_ids": list(item.feedback_ids),
                    "requires_review": item.requires_review,
                }
                for name, item in self.dimensions.items()
            },
            "policy_version": self.policy_version,
            "evidence_dataset_version": self.evidence_dataset_version,
            "contract_version": self.contract_version,
            "matcher_version": self.matcher_version,
        }


def _required_text(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceContractError(f"{field} must be a non-empty string")


def _text_tuple(value: object, field: str) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)):
        raise EvidenceContractError(f"{field} must be a sequence of strings")
    try:
        result = tuple(value)
    except TypeError as exc:
        raise EvidenceContractError(f"{field} must be a sequence of strings") from exc
    if any(not isinstance(item, str) or not item.strip() for item in result):
        raise EvidenceContractError(f"{field} must contain non-empty strings")
    if len(result) != len(set(result)):
        raise EvidenceContractError(f"{field} values must be unique")
    return result


def _dimension_tuple(value: object, field: str) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)):
        raise EvidenceContractError(f"{field} must be a sequence of dimensions")
    try:
        dimensions = tuple(value)
    except TypeError as exc:
        raise EvidenceContractError(f"{field} must be a sequence of dimensions") from exc
    if any(not isinstance(item, str) or item not in DIMENSION_ORDER for item in dimensions):
        raise EvidenceContractError(f"{field} contains an invalid dimension")
    if len(dimensions) != len(set(dimensions)):
        raise EvidenceContractError(f"{field} dimensions must be unique")
    return tuple(name for name in DIMENSION_ORDER if name in dimensions)
