"""S5.2 deterministic, evidence-backed four-dimension evaluation policy."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from typing import Protocol, runtime_checkable

from src.game.language_evaluation.c2_contracts import (
    ConstructionState, DecisionReasonCodeV2, DimensionDecisionV2,
    EvaluationDecisionV2, SourceTrust, StructuralOutcome, SubmissionSnapshot,
    S5ContractError,
)
from src.game.language_evaluation.evidence_contracts import (
    DecisionStatus, EvidenceRecord, EvidenceStatus, EvidenceType, ReviewStatus,
)
from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER
from src.game.language_evaluation.submission_matcher import (
    MATCHER_VERSION, MatchOutcome, MatchResult,
)

POLICY_VERSION = "deterministic-evidence-policy-v1"
_QUALITY_STATUSES = {DecisionStatus.GOOD, DecisionStatus.ACCEPTABLE, DecisionStatus.NEEDS_IMPROVEMENT}
_TEST_ONLY_TRUST = {SourceTrust.TEST_ONLY_UNVERIFIED, SourceTrust.SYNTHETIC_POLICY_TEST}
TEST_ONLY_EVIDENCE_SOURCE_TYPES = frozenset({"synthetic_policy_test"})


class PolicyContractError(ValueError):
    """Raised when policy inputs or policy results violate S5.2 contracts."""


class EvidenceExclusionReason(str, Enum):
    TEST_ONLY_SOURCE = "TEST_ONLY_SOURCE"
    TEST_ONLY_EVIDENCE_SOURCE = "TEST_ONLY_EVIDENCE_SOURCE"
    EVIDENCE_SOURCE_NOT_ALLOWED = "EVIDENCE_SOURCE_NOT_ALLOWED"
    OUT_OF_DIMENSION_SCOPE = "OUT_OF_DIMENSION_SCOPE"
    OUT_OF_CONTEXT_SCOPE = "OUT_OF_CONTEXT_SCOPE"
    OUT_OF_INTENT_SCOPE = "OUT_OF_INTENT_SCOPE"
    REVIEW_NOT_APPROVED = "REVIEW_NOT_APPROVED"
    EVIDENCE_NOT_VERIFIED = "EVIDENCE_NOT_VERIFIED"
    UNVERIFIED_CANDIDATE_TYPE = "UNVERIFIED_CANDIDATE_TYPE"
    NO_DIMENSION_OUTCOME = "NO_DIMENSION_OUTCOME"
    NON_QUALITY_OUTCOME = "NON_QUALITY_OUTCOME"


def _policy_version_for_source_types(source_types) -> str:
    config = json.dumps(sorted(source_types), ensure_ascii=False, separators=(",", ":"))
    config_digest = hashlib.sha256(config.encode("utf-8")).hexdigest()[:12]
    return f"{POLICY_VERSION}+source-allowlist-{config_digest}"


def _digest(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EvidenceExclusion:
    evidence_id: str
    reason: EvidenceExclusionReason

    def __post_init__(self) -> None:
        if not isinstance(self.evidence_id, str) or not self.evidence_id.strip():
            raise PolicyContractError("excluded evidence_id must be non-empty text")
        object.__setattr__(self, "reason", EvidenceExclusionReason(self.reason))

    def to_dict(self) -> dict:
        return {"evidence_id": self.evidence_id, "reason": self.reason.value}


@dataclass(frozen=True)
class DimensionPolicyTrace:
    dimension: str
    matched_candidate_ids: tuple[str, ...]
    eligible_evidence_ids: tuple[str, ...]
    supporting_outcomes: tuple[tuple[str, str], ...]
    excluded_evidence: tuple[EvidenceExclusion, ...]

    def __post_init__(self) -> None:
        if self.dimension not in DIMENSION_ORDER:
            raise PolicyContractError(f"invalid dimension: {self.dimension!r}")
        for field in ("matched_candidate_ids", "eligible_evidence_ids"):
            values = tuple(sorted(getattr(self, field)))
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise PolicyContractError(f"{field} must contain non-empty IDs")
            if len(values) != len(set(values)):
                raise PolicyContractError(f"{field} must be unique")
            object.__setattr__(self, field, values)
        outcomes = tuple(sorted(tuple(item) for item in self.supporting_outcomes))
        if any(
            len(item) != 2 or not isinstance(item[0], str) or not item[0].strip()
            or item[1] not in {status.value for status in _QUALITY_STATUSES}
            for item in outcomes
        ):
            raise PolicyContractError("supporting_outcomes must contain evidence ID and quality status pairs")
        if len({item[0] for item in outcomes}) != len(outcomes):
            raise PolicyContractError("supporting_outcomes evidence IDs must be unique")
        if {item[0] for item in outcomes} != set(self.eligible_evidence_ids):
            raise PolicyContractError("eligible evidence IDs must equal supporting outcome IDs")
        excluded = tuple(self.excluded_evidence)
        if any(not isinstance(item, EvidenceExclusion) for item in excluded):
            raise PolicyContractError("excluded_evidence must contain EvidenceExclusion values")
        excluded = tuple(sorted(excluded, key=lambda item: item.evidence_id))
        if len({item.evidence_id for item in excluded}) != len(excluded):
            raise PolicyContractError("excluded evidence IDs must be unique")
        if set(self.eligible_evidence_ids) & {item.evidence_id for item in excluded}:
            raise PolicyContractError("an Evidence ID cannot be both eligible and excluded")
        if not set(self.eligible_evidence_ids).issubset(self.matched_candidate_ids):
            raise PolicyContractError("eligible evidence must be a matched candidate")
        object.__setattr__(self, "supporting_outcomes", outcomes)
        object.__setattr__(self, "excluded_evidence", excluded)

    def to_dict(self) -> dict:
        return {
            "dimension": self.dimension,
            "matched_candidate_ids": list(self.matched_candidate_ids),
            "eligible_evidence_ids": list(self.eligible_evidence_ids),
            "supporting_outcomes": [
                {"evidence_id": evidence_id, "status": status}
                for evidence_id, status in self.supporting_outcomes
            ],
            "excluded_evidence": [item.to_dict() for item in self.excluded_evidence],
        }


@dataclass(frozen=True)
class PolicyTrace:
    scenario_id: str
    snapshot_digest: str
    policy_version: str
    matcher_version: str
    evidence_bundle_id: str | None
    evidence_bundle_digest: str | None
    dimensions: tuple[DimensionPolicyTrace, ...]

    def __post_init__(self) -> None:
        for field in ("scenario_id", "snapshot_digest", "policy_version", "matcher_version"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise PolicyContractError(f"{field} must be non-empty text")
        bundle_fields = (self.evidence_bundle_id, self.evidence_bundle_digest)
        if any(value is None for value in bundle_fields) and not all(value is None for value in bundle_fields):
            raise PolicyContractError("trace Evidence Bundle ID and digest must be present together")
        for field, value in zip(("evidence_bundle_id", "evidence_bundle_digest"), bundle_fields):
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise PolicyContractError(f"{field} must be non-empty text or None")
        dimensions = tuple(self.dimensions)
        if any(not isinstance(item, DimensionPolicyTrace) for item in dimensions):
            raise PolicyContractError("trace dimensions must contain DimensionPolicyTrace values")
        if tuple(item.dimension for item in dimensions) != DIMENSION_ORDER:
            raise PolicyContractError(f"trace dimensions must be ordered as {DIMENSION_ORDER!r}")
        object.__setattr__(self, "dimensions", dimensions)

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id, "snapshot_digest": self.snapshot_digest,
            "policy_version": self.policy_version, "matcher_version": self.matcher_version,
            "evidence_bundle_id": self.evidence_bundle_id,
            "evidence_bundle_digest": self.evidence_bundle_digest,
            "dimensions": {item.dimension: item.to_dict() for item in self.dimensions},
        }


@dataclass(frozen=True)
class PolicyEvaluationResult:
    decision: EvaluationDecisionV2
    trace: PolicyTrace

    def __post_init__(self) -> None:
        if not isinstance(self.decision, EvaluationDecisionV2) or not isinstance(self.trace, PolicyTrace):
            raise PolicyContractError("result requires EvaluationDecisionV2 and PolicyTrace")
        if (
            self.decision.scenario_id != self.trace.scenario_id
            or self.decision.snapshot_digest != self.trace.snapshot_digest
            or self.decision.policy_version != self.trace.policy_version
            or self.decision.matcher_version != self.trace.matcher_version
            or self.decision.evidence_bundle_id != self.trace.evidence_bundle_id
            or self.decision.evidence_bundle_digest != self.trace.evidence_bundle_digest
        ):
            raise PolicyContractError("policy decision and trace provenance differ")

    def to_dict(self) -> dict:
        return {"decision": self.decision.to_dict(), "trace": self.trace.to_dict()}

    @property
    def digest(self) -> str:
        return _digest(self.to_dict())


@runtime_checkable
class EvaluationPolicy(Protocol):
    """Replaceable policy interface consumed by the later runtime orchestrator."""
    @property
    def version(self) -> str: ...
    def evaluate(self, snapshot: SubmissionSnapshot, match_result: MatchResult | None = None, bundle=None) -> PolicyEvaluationResult: ...


class DeterministicEvidencePolicy:
    """Maps explicit approved, verified, in-scope evidence outcomes; never infers grades."""

    def __init__(self, *, allowed_source_types=()) -> None:
        if isinstance(allowed_source_types, (str, bytes)):
            raise PolicyContractError("allowed_source_types must be a sequence of source-type strings")
        try:
            source_types = tuple(allowed_source_types)
        except TypeError as exc:
            raise PolicyContractError("allowed_source_types must be a sequence of source-type strings") from exc
        if any(not isinstance(item, str) or not item.strip() for item in source_types):
            raise PolicyContractError("allowed_source_types must contain non-empty strings")
        if len(source_types) != len(set(source_types)):
            raise PolicyContractError("allowed_source_types must be unique")
        self._allowed_source_types = frozenset(source_types)
        self._version = _policy_version_for_source_types(self._allowed_source_types)

    @property
    def version(self) -> str:
        return self._version

    def evaluate(self, snapshot: SubmissionSnapshot, match_result: MatchResult | None = None, bundle=None) -> PolicyEvaluationResult:
        from src.game.language_evaluation.c2_contracts import EvidenceBundle
        from src.game.language_evaluation.decision_validator import DecisionValidator

        if not isinstance(snapshot, SubmissionSnapshot):
            raise TypeError("snapshot must be a SubmissionSnapshot")
        state, structural = snapshot.construction.state, snapshot.construction.structural_outcome
        if state in {ConstructionState.EMPTY, ConstructionState.BUILDING, ConstructionState.PARTIAL}:
            if bundle is not None or match_result is not None:
                raise PolicyContractError("incomplete submissions must not load an Evidence Bundle or matcher result")
            result = self._not_evaluated(snapshot, DecisionReasonCodeV2.SUBMISSION_INCOMPLETE)
            DecisionValidator(allowed_source_types=self._allowed_source_types).validate(result, snapshot)
            return result
        if state is ConstructionState.INVALID_STRUCTURE:
            if bundle is not None or match_result is not None:
                raise PolicyContractError("invalid structure must not load an Evidence Bundle or matcher result")
            result = self._not_evaluated(snapshot, DecisionReasonCodeV2.STRUCTURE_INVALID)
            DecisionValidator(allowed_source_types=self._allowed_source_types).validate(result, snapshot)
            return result
        if structural is StructuralOutcome.NOT_EVALUATED:
            if bundle is not None or match_result is not None:
                raise PolicyContractError("unvalidated structure must not load an Evidence Bundle or matcher result")
            result = self._not_evaluated(snapshot, DecisionReasonCodeV2.STRUCTURE_NOT_VALIDATED)
            DecisionValidator(allowed_source_types=self._allowed_source_types).validate(result, snapshot)
            return result
        if state is not ConstructionState.COMPLETE or structural is not StructuralOutcome.VALID:
            raise PolicyContractError("unsupported construction state/outcome combination")
        if not isinstance(bundle, EvidenceBundle) or not isinstance(match_result, MatchResult):
            raise PolicyContractError("COMPLETE/VALID submissions require an Evidence Bundle and MatchResult")
        self._validate_match_binding(snapshot, match_result, bundle)

        if (
            snapshot.context_completeness.value != "COMPLETE"
            or snapshot.intent_completeness.value != "COMPLETE"
        ):
            result = self._unverified_all(
                snapshot, bundle, match_result,
                DecisionReasonCodeV2.CONTEXT_SCOPE_INCOMPLETE, None,
            )
            DecisionValidator(allowed_source_types=self._allowed_source_types).validate(result, snapshot, match_result, bundle)
            return result

        if snapshot.source_trust in _TEST_ONLY_TRUST:
            result = self._unverified_all(
                snapshot, bundle, match_result, DecisionReasonCodeV2.EVIDENCE_UNVERIFIED,
                EvidenceExclusionReason.TEST_ONLY_SOURCE,
            )
            DecisionValidator(allowed_source_types=self._allowed_source_types).validate(result, snapshot, match_result, bundle)
            return result

        candidate_ids = tuple(sorted(set(match_result.matched_evidence_ids)))
        records = {item.evidence_id: item for item in bundle.evidence_collection.records}
        decisions, traces = {}, []
        for dimension in DIMENSION_ORDER:
            eligible, excluded, outcomes = [], [], []
            for evidence_id in candidate_ids:
                record = records[evidence_id]
                reason = self._exclusion_reason(record, dimension, snapshot)
                if reason is not None:
                    excluded.append(EvidenceExclusion(evidence_id, reason))
                    continue
                raw_status = dict(record.dimension_outcomes).get(dimension)
                if raw_status is None:
                    excluded.append(EvidenceExclusion(evidence_id, EvidenceExclusionReason.NO_DIMENSION_OUTCOME))
                    continue
                try:
                    status = DecisionStatus(raw_status)
                except ValueError:
                    excluded.append(EvidenceExclusion(evidence_id, EvidenceExclusionReason.NON_QUALITY_OUTCOME))
                    continue
                if status not in _QUALITY_STATUSES:
                    excluded.append(EvidenceExclusion(evidence_id, EvidenceExclusionReason.NON_QUALITY_OUTCOME))
                    continue
                eligible.append(record)
                outcomes.append((evidence_id, status.value))

            dimension_trace = DimensionPolicyTrace(
                dimension, candidate_ids, tuple(item.evidence_id for item in eligible),
                tuple(outcomes), tuple(excluded),
            )
            traces.append(dimension_trace)
            decisions[dimension] = self._decide_dimension(dimension, dimension_trace, tuple(eligible))

        decision = EvaluationDecisionV2(
            scenario_id=snapshot.scenario_id, construction=snapshot.construction,
            dimensions=decisions, snapshot_digest=snapshot.digest,
            evidence_bundle_id=bundle.bundle_id, evidence_bundle_digest=bundle.digest,
            evidence_dataset_version=bundle.bundle_version, policy_version=self.version,
            matcher_version=match_result.matcher_version,
        )
        trace = PolicyTrace(
            snapshot.scenario_id, snapshot.digest, self.version, match_result.matcher_version,
            bundle.bundle_id, bundle.digest, tuple(traces),
        )
        result = PolicyEvaluationResult(decision, trace)
        DecisionValidator(allowed_source_types=self._allowed_source_types).validate(result, snapshot, match_result, bundle)
        return result

    def _not_evaluated(self, snapshot, reason):
        decisions = {
            d: DimensionDecisionV2(d, DecisionStatus.NOT_EVALUATED, (), reason)
            for d in DIMENSION_ORDER
        }
        decision = EvaluationDecisionV2(
            snapshot.scenario_id, snapshot.construction, decisions, snapshot.digest,
            None, None, None, self.version, MATCHER_VERSION,
        )
        trace = PolicyTrace(
            snapshot.scenario_id, snapshot.digest, self.version, MATCHER_VERSION,
            None, None, tuple(DimensionPolicyTrace(d, (), (), (), ()) for d in DIMENSION_ORDER),
        )
        return PolicyEvaluationResult(decision, trace)

    def _unverified_all(self, snapshot, bundle, match_result, reason, exclusion_reason):
        candidates = tuple(sorted(set(match_result.matched_evidence_ids)))
        decisions = {
            d: DimensionDecisionV2(d, DecisionStatus.UNVERIFIED, (), reason)
            for d in DIMENSION_ORDER
        }
        exclusions = tuple(
            EvidenceExclusion(evidence_id, exclusion_reason) for evidence_id in candidates
        ) if exclusion_reason is not None else ()
        traces = tuple(
            DimensionPolicyTrace(d, candidates, (), (), exclusions) for d in DIMENSION_ORDER
        )
        decision = EvaluationDecisionV2(
            snapshot.scenario_id, snapshot.construction, decisions, snapshot.digest,
            bundle.bundle_id, bundle.digest, bundle.bundle_version, self.version,
            match_result.matcher_version,
        )
        trace = PolicyTrace(
            snapshot.scenario_id, snapshot.digest, self.version, match_result.matcher_version,
            bundle.bundle_id, bundle.digest, traces,
        )
        return PolicyEvaluationResult(decision, trace)

    def _exclusion_reason(self, record: EvidenceRecord, dimension: str, snapshot: SubmissionSnapshot):
        source_type = record.provenance.source_type
        if source_type not in self._allowed_source_types:
            if source_type in TEST_ONLY_EVIDENCE_SOURCE_TYPES:
                return EvidenceExclusionReason.TEST_ONLY_EVIDENCE_SOURCE
            return EvidenceExclusionReason.EVIDENCE_SOURCE_NOT_ALLOWED
        if dimension not in record.dimension_scope:
            return EvidenceExclusionReason.OUT_OF_DIMENSION_SCOPE
        if snapshot.context_id not in record.context_scope:
            return EvidenceExclusionReason.OUT_OF_CONTEXT_SCOPE
        if snapshot.intent_id not in record.intent_scope:
            return EvidenceExclusionReason.OUT_OF_INTENT_SCOPE
        if record.review_status is not ReviewStatus.APPROVED:
            return EvidenceExclusionReason.REVIEW_NOT_APPROVED
        if record.evidence_status is not EvidenceStatus.VERIFIED:
            return EvidenceExclusionReason.EVIDENCE_NOT_VERIFIED
        if record.evidence_type is EvidenceType.UNVERIFIED_CANDIDATE:
            return EvidenceExclusionReason.UNVERIFIED_CANDIDATE_TYPE
        return None

    @staticmethod
    def _decide_dimension(dimension, trace, eligible_records):
        if not trace.matched_candidate_ids:
            return DimensionDecisionV2(dimension, DecisionStatus.UNVERIFIED, (), DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE)
        if not eligible_records:
            reasons = {item.reason for item in trace.excluded_evidence}
            if reasons & {
                EvidenceExclusionReason.REVIEW_NOT_APPROVED,
                EvidenceExclusionReason.EVIDENCE_NOT_VERIFIED,
                EvidenceExclusionReason.UNVERIFIED_CANDIDATE_TYPE,
                EvidenceExclusionReason.TEST_ONLY_EVIDENCE_SOURCE,
                EvidenceExclusionReason.EVIDENCE_SOURCE_NOT_ALLOWED,
            }:
                reason = DecisionReasonCodeV2.EVIDENCE_UNVERIFIED
            elif reasons & {EvidenceExclusionReason.NO_DIMENSION_OUTCOME, EvidenceExclusionReason.NON_QUALITY_OUTCOME}:
                reason = DecisionReasonCodeV2.EVIDENCE_INSUFFICIENT
            else:
                reason = DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE
            return DimensionDecisionV2(dimension, DecisionStatus.UNVERIFIED, (), reason)

        statuses = {status for _, status in trace.supporting_outcomes}
        if len(statuses) > 1:
            return DimensionDecisionV2(
                dimension, DecisionStatus.UNVERIFIED, (), DecisionReasonCodeV2.EVIDENCE_CONFLICT,
                explanation="Approved verified evidence supports conflicting outcomes.",
                requires_review=True,
            )
        status = DecisionStatus(next(iter(statuses)))
        evidence_ids = tuple(sorted(item.evidence_id for item in eligible_records))
        feedback_ids = tuple(sorted({ref for item in eligible_records for ref in item.feedback_refs}))
        return DimensionDecisionV2(
            dimension, status, evidence_ids, DecisionReasonCodeV2.EVIDENCE_SUPPORTED,
            explanation="Outcome is supported by approved, verified, in-scope evidence.",
            feedback_ids=feedback_ids,
        )

    @staticmethod
    def _validate_match_binding(snapshot, match_result, bundle) -> None:
        if (
            match_result.scenario_id != snapshot.scenario_id
            or match_result.snapshot_digest != snapshot.digest
            or match_result.evidence_bundle_id != bundle.bundle_id
            or match_result.evidence_bundle_digest != bundle.digest
            or match_result.matcher_version != bundle.matcher_version
            or match_result.source_trust is not snapshot.source_trust
            or bundle.scenario_id != snapshot.scenario_id
        ):
            raise PolicyContractError("MatchResult provenance differs from snapshot or Evidence Bundle")
        specs = {(item.evidence_id, item.spec_id): item for item in bundle.match_specs}
        attempts = {(item.evidence_id, item.spec_id): item for item in match_result.attempts}
        if set(specs) != set(attempts) or len(attempts) != len(match_result.attempts):
            raise PolicyContractError("MatchResult attempts do not cover the exact Evidence Bundle specifications")
        for key, attempt in attempts.items():
            spec = specs[key]
            if attempt.match_method != spec.match_method.value:
                raise PolicyContractError("MatchResult method differs from its Match Specification")
            if attempt.outcome is MatchOutcome.MATCHED:
                try:
                    spec.validate_scope(snapshot)
                except S5ContractError as exc:
                    raise PolicyContractError("matcher claimed a match outside exact context/intent scope") from exc
                expected = _digest(spec.signature.to_dict())
                observed_signature = snapshot.logical_signature(spec.punctuation_sensitive)
                observed = _digest(observed_signature.to_dict())
                if observed_signature != spec.signature or attempt.expected_signature_digest != expected or attempt.observed_signature_digest != observed:
                    raise PolicyContractError("matcher claimed MATCHED without an exact signature match")
            elif attempt.outcome is MatchOutcome.SIGNATURE_MISMATCH:
                try:
                    spec.validate_scope(snapshot)
                except S5ContractError as exc:
                    raise PolicyContractError("signature mismatch trace has an invalid scope") from exc
                expected = _digest(spec.signature.to_dict())
                observed = _digest(snapshot.logical_signature(spec.punctuation_sensitive).to_dict())
                if expected == observed or attempt.expected_signature_digest != expected or attempt.observed_signature_digest != observed:
                    raise PolicyContractError("signature mismatch trace does not match exact signature comparison")
            elif attempt.outcome is MatchOutcome.CONTEXT_SCOPE_INCOMPLETE:
                if snapshot.context_completeness.value == "COMPLETE" and snapshot.intent_completeness.value == "COMPLETE":
                    raise PolicyContractError("matcher reported incomplete scope for complete profiles")
            elif attempt.outcome is MatchOutcome.SCOPE_MISMATCH:
                if snapshot.context_completeness.value != "COMPLETE" or snapshot.intent_completeness.value != "COMPLETE":
                    raise PolicyContractError("scope mismatch must not replace incomplete-profile outcome")
                try:
                    spec.validate_scope(snapshot)
                except S5ContractError:
                    pass
                else:
                    raise PolicyContractError("matcher reported scope mismatch for matching scope")
            elif attempt.outcome is MatchOutcome.SUBMISSION_NOT_EVALUABLE:
                raise PolicyContractError("COMPLETE/VALID snapshot cannot be marked not evaluable")
        claimed = tuple(sorted({
            item.evidence_id for item in match_result.attempts if item.outcome is MatchOutcome.MATCHED
        }))
        if claimed != match_result.matched_evidence_ids:
            raise PolicyContractError("MatchResult matched_evidence_ids property is inconsistent")
