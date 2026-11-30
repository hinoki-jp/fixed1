"""S5.1 immutable snapshot replay and deterministic exact evidence matcher.

This module only returns structural candidate matches and diagnostic traces.
It never assigns language-quality statuses or resolves evidence eligibility.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from typing import Mapping

from src.game.language_evaluation.c2_contracts import (
    ConstructionState,
    EvidenceBundle,
    EvidenceMatchSpec,
    ProfileCompleteness,
    SourceTrust,
    StructuralOutcome,
    SubmissionSnapshot,
    S5ContractError,
    TokenKind,
    TileMode,
    ConstructionAssessment,
    TokenOccurrence,
    ParticleHostAssignment,
    PunctuationMark,
)


MATCHER_VERSION = "exact-structural-v1"
MATCH_TRACE_CONTRACT_VERSION = "match-trace-v1"
SNAPSHOT_CONTRACT_VERSION = "submission-snapshot-v1"


class SnapshotSerializationError(ValueError):
    """Raised when serialized snapshot data does not match its contract."""


class MatchOutcome(str, Enum):
    MATCHED = "MATCHED"
    SIGNATURE_MISMATCH = "SIGNATURE_MISMATCH"
    SCOPE_MISMATCH = "SCOPE_MISMATCH"
    CONTEXT_SCOPE_INCOMPLETE = "CONTEXT_SCOPE_INCOMPLETE"
    SUBMISSION_NOT_EVALUABLE = "SUBMISSION_NOT_EVALUABLE"


def _digest(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def snapshot_from_dict(data: Mapping) -> SubmissionSnapshot:
    """Rehydrate only the explicitly supported S5.0 snapshot contract."""
    if not isinstance(data, Mapping):
        raise SnapshotSerializationError("snapshot payload must be a mapping")
    required = {
        "scenario_id", "tile_mode", "surface_text", "construction",
        "token_occurrences", "particle_assignments", "punctuation",
        "context_id", "intent_id", "context_profile_version", "intent_profile_version",
        "context_completeness", "intent_completeness", "source_trust",
        "source_state_code", "source_dataset_version",
        "source_structural_validation_status", "contract_version",
    }
    if set(data) != required:
        missing, extra = sorted(required - set(data)), sorted(set(data) - required)
        raise SnapshotSerializationError(
            f"snapshot fields differ from contract; missing={missing}, extra={extra}"
        )
    if data["contract_version"] != SNAPSHOT_CONTRACT_VERSION:
        raise SnapshotSerializationError(
            f"unsupported snapshot contract_version: {data['contract_version']!r}"
        )
    try:
        construction_data = data["construction"]
        if not isinstance(construction_data, Mapping) or set(construction_data) != {
            "state", "structural_outcome", "issue_codes"
        }:
            raise SnapshotSerializationError("construction fields differ from contract")
        for field in ("token_occurrences", "particle_assignments", "punctuation"):
            if not isinstance(data[field], list):
                raise SnapshotSerializationError(f"{field} must be a JSON array")
        if not isinstance(construction_data["issue_codes"], list):
            raise SnapshotSerializationError("construction.issue_codes must be a JSON array")
        token_fields = {"occurrence_id", "sequence_index", "text", "lexical_key", "kind"}
        particle_fields = {"slot_id", "particle_occurrence_id", "particle", "host_occurrence_id"}
        punctuation_fields = {"punctuation_id", "boundary_index", "ordinal", "mark"}
        tokens = []
        for item in data["token_occurrences"]:
            if not isinstance(item, Mapping) or set(item) != token_fields:
                raise SnapshotSerializationError("token occurrence fields differ from contract")
            tokens.append(TokenOccurrence(
                item["occurrence_id"], item["sequence_index"], item["text"],
                item["lexical_key"], TokenKind(item["kind"])
            ))
        assignments = []
        for item in data["particle_assignments"]:
            if not isinstance(item, Mapping) or set(item) != particle_fields:
                raise SnapshotSerializationError("particle assignment fields differ from contract")
            assignments.append(ParticleHostAssignment(
                item["slot_id"], item["particle_occurrence_id"],
                item["particle"], item["host_occurrence_id"]
            ))
        punctuation = []
        for item in data["punctuation"]:
            if not isinstance(item, Mapping) or set(item) != punctuation_fields:
                raise SnapshotSerializationError("punctuation fields differ from contract")
            punctuation.append(PunctuationMark(
                item["punctuation_id"], item["boundary_index"], item["ordinal"], item["mark"]
            ))
        return SubmissionSnapshot(
            scenario_id=data["scenario_id"],
            tile_mode=TileMode(data["tile_mode"]),
            surface_text=data["surface_text"],
            construction=ConstructionAssessment(
                construction_data["state"],
                construction_data["structural_outcome"],
                tuple(construction_data["issue_codes"]),
            ),
            token_occurrences=tuple(tokens),
            particle_assignments=tuple(assignments),
            punctuation=tuple(punctuation),
            context_id=data["context_id"],
            intent_id=data["intent_id"],
            context_profile_version=data["context_profile_version"],
            intent_profile_version=data["intent_profile_version"],
            context_completeness=ProfileCompleteness(data["context_completeness"]),
            intent_completeness=ProfileCompleteness(data["intent_completeness"]),
            source_trust=SourceTrust(data["source_trust"]),
            source_state_code=data["source_state_code"],
            source_dataset_version=data["source_dataset_version"],
            source_structural_validation_status=data["source_structural_validation_status"],
            contract_version=data["contract_version"],
        )
    except SnapshotSerializationError:
        raise
    except (KeyError, TypeError, ValueError, S5ContractError) as exc:
        raise SnapshotSerializationError(f"invalid snapshot payload: {exc}") from exc


@dataclass(frozen=True)
class MatchAttempt:
    evidence_id: str
    spec_id: str
    match_method: str
    outcome: MatchOutcome
    reason_code: str
    expected_signature_digest: str | None
    observed_signature_digest: str | None

    def __post_init__(self) -> None:
        for name in ("evidence_id", "spec_id", "match_method", "reason_code"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        object.__setattr__(self, "outcome", MatchOutcome(self.outcome))
        for name in ("expected_signature_digest", "observed_signature_digest"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty text or None")

    def to_dict(self) -> dict:
        return {
            "evidence_id": self.evidence_id,
            "spec_id": self.spec_id,
            "match_method": self.match_method,
            "outcome": self.outcome.value,
            "reason_code": self.reason_code,
            "expected_signature_digest": self.expected_signature_digest,
            "observed_signature_digest": self.observed_signature_digest,
        }


@dataclass(frozen=True)
class MatchResult:
    scenario_id: str
    snapshot_digest: str
    evidence_bundle_id: str
    evidence_bundle_digest: str
    matcher_version: str
    source_trust: SourceTrust
    attempts: tuple[MatchAttempt, ...]
    contract_version: str = MATCH_TRACE_CONTRACT_VERSION

    def __post_init__(self) -> None:
        for name in (
            "scenario_id", "snapshot_digest", "evidence_bundle_id",
            "evidence_bundle_digest", "matcher_version", "contract_version",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        object.__setattr__(self, "source_trust", SourceTrust(self.source_trust))
        attempts = tuple(self.attempts)
        if any(not isinstance(item, MatchAttempt) for item in attempts):
            raise ValueError("attempts must contain MatchAttempt values")
        keys = [(item.evidence_id, item.spec_id) for item in attempts]
        if len(keys) != len(set(keys)):
            raise ValueError("match attempts must be unique by evidence/spec ID")
        ordered = tuple(sorted(attempts, key=lambda item: (item.evidence_id, item.spec_id)))
        object.__setattr__(self, "attempts", ordered)

    @property
    def matched_evidence_ids(self) -> tuple[str, ...]:
        return tuple(sorted({
            item.evidence_id for item in self.attempts
            if item.outcome is MatchOutcome.MATCHED
        }))

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "snapshot_digest": self.snapshot_digest,
            "evidence_bundle_id": self.evidence_bundle_id,
            "evidence_bundle_digest": self.evidence_bundle_digest,
            "matcher_version": self.matcher_version,
            "source_trust": self.source_trust.value,
            "contract_version": self.contract_version,
            "matched_evidence_ids": list(self.matched_evidence_ids),
            "attempts": [item.to_dict() for item in self.attempts],
        }


class ExactStructuralMatcher:
    """Version-pinned exact matcher; it does not assign or infer quality grades."""

    def __init__(self, version: str = MATCHER_VERSION):
        if not isinstance(version, str) or not version.strip():
            raise ValueError("matcher version must be non-empty text")
        self.version = version

    def match(self, snapshot: SubmissionSnapshot, bundle: EvidenceBundle) -> MatchResult:
        if not isinstance(snapshot, SubmissionSnapshot):
            raise TypeError("snapshot must be a SubmissionSnapshot")
        if not isinstance(bundle, EvidenceBundle):
            raise TypeError("bundle must be an EvidenceBundle")
        if snapshot.contract_version != SNAPSHOT_CONTRACT_VERSION:
            raise S5ContractError(
                f"unsupported snapshot contract_version: {snapshot.contract_version!r}"
            )
        if snapshot.scenario_id != bundle.scenario_id:
            raise S5ContractError("snapshot and Evidence Bundle scenario_id differ")
        if bundle.matcher_version != self.version:
            raise S5ContractError("Evidence Bundle matcher version differs from matcher instance")

        attempts = []
        construction = snapshot.construction
        evaluable = (
            construction.state is ConstructionState.COMPLETE
            and construction.structural_outcome is StructuralOutcome.VALID
        )
        for spec in bundle.match_specs:
            if not evaluable:
                attempts.append(self._attempt(
                    spec, MatchOutcome.SUBMISSION_NOT_EVALUABLE,
                    "SUBMISSION_NOT_COMPLETE_AND_STRUCTURALLY_VALID", None, None
                ))
                continue
            if (
                snapshot.context_completeness is not ProfileCompleteness.COMPLETE
                or snapshot.intent_completeness is not ProfileCompleteness.COMPLETE
            ):
                attempts.append(self._attempt(
                    spec, MatchOutcome.CONTEXT_SCOPE_INCOMPLETE,
                    "CONTEXT_OR_INTENT_PROFILE_INCOMPLETE", None, None
                ))
                continue
            try:
                spec.validate_scope(snapshot)
            except S5ContractError:
                attempts.append(self._attempt(
                    spec, MatchOutcome.SCOPE_MISMATCH,
                    "EXACT_CONTEXT_INTENT_SCOPE_MISMATCH", None, None
                ))
                continue

            observed = snapshot.logical_signature(spec.punctuation_sensitive)
            expected_digest = _digest(spec.signature.to_dict())
            observed_digest = _digest(observed.to_dict())
            if observed == spec.signature:
                attempts.append(self._attempt(
                    spec, MatchOutcome.MATCHED, "EXACT_SIGNATURE_MATCH",
                    expected_digest, observed_digest
                ))
            else:
                attempts.append(self._attempt(
                    spec, MatchOutcome.SIGNATURE_MISMATCH, "EXACT_SIGNATURE_MISMATCH",
                    expected_digest, observed_digest
                ))

        return MatchResult(
            scenario_id=snapshot.scenario_id,
            snapshot_digest=snapshot.digest,
            evidence_bundle_id=bundle.bundle_id,
            evidence_bundle_digest=bundle.digest,
            matcher_version=self.version,
            source_trust=snapshot.source_trust,
            attempts=tuple(attempts),
        )

    @staticmethod
    def _attempt(spec, outcome, reason, expected_digest, observed_digest):
        return MatchAttempt(
            evidence_id=spec.evidence_id,
            spec_id=spec.spec_id,
            match_method=spec.match_method.value,
            outcome=outcome,
            reason_code=reason,
            expected_signature_digest=expected_digest,
            observed_signature_digest=observed_digest,
        )
