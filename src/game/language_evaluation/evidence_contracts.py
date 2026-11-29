"""Versioned, immutable evidence and decision contracts for Language Evaluation C2.1.

These contracts are intentionally not wired into Hybrid v1. They establish a
safe extension boundary while preserving the existing C1 input and result API.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER


class EvidenceContractError(ValueError):
    """Raised when evidence records or collections violate their contract."""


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


@dataclass(frozen=True)
class EvidenceProvenance:
    """Traceable origin of a record; this is not an evaluation judgment."""

    source_type: str
    source_id: str
    source_version: str
    locator: str | None = None

    def __post_init__(self) -> None:
        _required_text(self.source_type, "source_type")
        _required_text(self.source_id, "source_id")
        _required_text(self.source_version, "source_version")
        if self.locator is not None and not isinstance(self.locator, str):
            raise EvidenceContractError("locator must be text or None")


@dataclass(frozen=True)
class EvidenceRecord:
    """One reviewable piece of evidence scoped to one or more dimensions."""

    evidence_id: str
    scenario_id: str
    evidence_type: EvidenceType
    dimension_scope: tuple[str, ...]
    review_status: ReviewStatus
    provenance: EvidenceProvenance
    record_version: str

    def __post_init__(self) -> None:
        _required_text(self.evidence_id, "evidence_id")
        _required_text(self.scenario_id, "scenario_id")
        _required_text(self.record_version, "record_version")
        try:
            object.__setattr__(self, "evidence_type", EvidenceType(self.evidence_type))
        except (TypeError, ValueError) as exc:
            raise EvidenceContractError(f"invalid evidence_type: {self.evidence_type!r}") from exc
        try:
            object.__setattr__(self, "review_status", ReviewStatus(self.review_status))
        except (TypeError, ValueError) as exc:
            raise EvidenceContractError(f"invalid review_status: {self.review_status!r}") from exc
        if not isinstance(self.provenance, EvidenceProvenance):
            raise EvidenceContractError("provenance must be an EvidenceProvenance")
        scope = _dimension_tuple(self.dimension_scope, "dimension_scope")
        if not scope:
            raise EvidenceContractError("dimension_scope must include at least one dimension")
        object.__setattr__(self, "dimension_scope", scope)

    def applies_to(self, dimension: str) -> bool:
        """Return whether this record is explicitly scoped to a dimension."""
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
        """Return only records explicitly scoped to the requested dimension."""
        if dimension not in DIMENSION_ORDER:
            raise EvidenceContractError(f"invalid dimension: {dimension!r}")
        return tuple(record for record in self.records if record.applies_to(dimension))

    def to_dict(self) -> dict:
        """Return stable JSON-compatible data without conflating review and result status."""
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


@dataclass(frozen=True)
class DimensionDecision:
    """A single dimension outcome with traceable rationale and review signal."""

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
        try:
            object.__setattr__(self, "status", DecisionStatus(self.status))
        except (TypeError, ValueError) as exc:
            raise EvidenceContractError(f"invalid decision status: {self.status!r}") from exc
        try:
            object.__setattr__(self, "reason_code", DecisionReasonCode(self.reason_code))
        except (TypeError, ValueError) as exc:
            raise EvidenceContractError(f"invalid reason_code: {self.reason_code!r}") from exc
        object.__setattr__(self, "evidence_ids", _text_tuple(self.evidence_ids, "evidence_ids"))
        object.__setattr__(self, "feedback_ids", _text_tuple(self.feedback_ids, "feedback_ids"))
        if not isinstance(self.explanation, str):
            raise EvidenceContractError("explanation must be text")
        if type(self.requires_review) is not bool:
            raise EvidenceContractError("requires_review must be boolean")


@dataclass(frozen=True)
class EvaluationDecision:
    """Versioned four-dimension decision envelope, independent of C1 PolicyDecision."""

    scenario_id: str
    submission_state: str
    dimensions: Mapping[str, DimensionDecision]
    policy_version: str
    evidence_dataset_version: str
    contract_version: str = "decision-contract-v1"

    def __post_init__(self) -> None:
        _required_text(self.scenario_id, "scenario_id")
        if not isinstance(self.submission_state, str) or self.submission_state not in {
            "EMPTY", "BUILDING", "PARTIAL", "COMPLETE"
        }:
            raise EvidenceContractError("invalid submission_state")
        for name in ("policy_version", "evidence_dataset_version", "contract_version"):
            _required_text(getattr(self, name), name)
        if not isinstance(self.dimensions, Mapping):
            raise EvidenceContractError("dimensions must be a mapping")
        copied = dict(self.dimensions)
        if tuple(copied) != DIMENSION_ORDER:
            raise EvidenceContractError(f"dimensions must contain exactly {DIMENSION_ORDER!r} in stable order")
        for name, decision in copied.items():
            if not isinstance(decision, DimensionDecision) or decision.dimension != name:
                raise EvidenceContractError(f"decision for {name!r} is invalid")
        object.__setattr__(self, "dimensions", MappingProxyType(copied))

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
    # Canonical order makes serialized contracts stable regardless of caller order.
    return tuple(name for name in DIMENSION_ORDER if name in dimensions)
