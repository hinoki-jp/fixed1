"""S5.2 independent validation of policy decisions and match provenance."""
from __future__ import annotations

import hashlib
import json

from src.game.language_evaluation.c2_contracts import (
    ConstructionState,
    DecisionReasonCodeV2,
    SourceTrust,
    StructuralOutcome,
    SubmissionSnapshot,
    S5ContractError,
)
from src.game.language_evaluation.evidence_contracts import (
    DecisionStatus,
    EvidenceType,
    EvidenceStatus,
    ReviewStatus,
)
from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER
from src.game.language_evaluation.submission_matcher import (
    MATCHER_VERSION, MATCH_TRACE_CONTRACT_VERSION, SNAPSHOT_CONTRACT_VERSION,
    MatchOutcome, MatchResult,
)
from src.game.language_evaluation.evaluation_policy import (
    EvidenceExclusionReason,
    PolicyEvaluationResult,
)


class DecisionValidationError(ValueError):
    """Raised when a policy decision or its provenance is not defensible."""


def _digest(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class DecisionValidator:
    """Validate decision contract, snapshot/bundle provenance, and evidence eligibility."""

    def validate(self, result, snapshot, match_result=None, bundle=None) -> None:
        from src.game.language_evaluation.c2_contracts import EvidenceBundle

        if not isinstance(result, PolicyEvaluationResult):
            raise TypeError("result must be a PolicyEvaluationResult")
        if not isinstance(snapshot, SubmissionSnapshot):
            raise TypeError("snapshot must be a SubmissionSnapshot")
        decision, trace = result.decision, result.trace
        if decision.contract_version != "evaluation-decision-v2":
            raise DecisionValidationError("unsupported EvaluationDecision contract version")
        if snapshot.contract_version != SNAPSHOT_CONTRACT_VERSION:
            raise DecisionValidationError("unsupported SubmissionSnapshot contract version")
        try:
            decision.validate_snapshot(snapshot)
        except S5ContractError as exc:
            raise DecisionValidationError(str(exc)) from exc
        if (
            trace.scenario_id != snapshot.scenario_id
            or trace.snapshot_digest != snapshot.digest
            or trace.policy_version != decision.policy_version
            or trace.matcher_version != decision.matcher_version
        ):
            raise DecisionValidationError("policy trace is not bound to the decision snapshot and versions")

        state = snapshot.construction.state
        structural = snapshot.construction.structural_outcome
        requires_evidence_path = state is ConstructionState.COMPLETE and structural is StructuralOutcome.VALID
        if not requires_evidence_path:
            if bundle is not None or match_result is not None:
                raise DecisionValidationError("non-evaluable construction must not carry Evidence or MatchResult")
            if trace.evidence_bundle_id is not None or trace.evidence_bundle_digest is not None:
                raise DecisionValidationError("non-evaluable policy trace must not carry Evidence Bundle provenance")
            if any(
                item.matched_candidate_ids or item.eligible_evidence_ids
                or item.supporting_outcomes or item.excluded_evidence
                for item in trace.dimensions
            ):
                raise DecisionValidationError("non-evaluable construction must not contain evidence trace entries")
            return

        if not isinstance(bundle, EvidenceBundle) or not isinstance(match_result, MatchResult):
            raise DecisionValidationError("COMPLETE/VALID decision requires Evidence Bundle and MatchResult")
        self._validate_match_result(snapshot, match_result, bundle)
        try:
            decision.validate_evidence(bundle)
        except S5ContractError as exc:
            raise DecisionValidationError(str(exc)) from exc

        if (
            trace.evidence_bundle_id != bundle.bundle_id
            or trace.evidence_bundle_digest != bundle.digest
            or decision.evidence_bundle_id != bundle.bundle_id
            or decision.evidence_bundle_digest != bundle.digest
            or decision.evidence_dataset_version != bundle.bundle_version
            or decision.matcher_version != bundle.matcher_version
        ):
            raise DecisionValidationError("decision/trace Evidence Bundle provenance differs")

        matched_ids = tuple(sorted(match_result.matched_evidence_ids))
        records = {item.evidence_id: item for item in bundle.evidence_collection.records}
        test_only_source = snapshot.source_trust in {
            SourceTrust.TEST_ONLY_UNVERIFIED, SourceTrust.SYNTHETIC_POLICY_TEST
        }
        if test_only_source and any(
            item.status is not DecisionStatus.UNVERIFIED for item in decision.dimensions.values()
        ):
            raise DecisionValidationError("test-only source trust cannot produce a quality decision")

        for dimension in DIMENSION_ORDER:
            trace_item = next(item for item in trace.dimensions if item.dimension == dimension)
            outcome = decision.dimensions[dimension]
            if (
                test_only_source
                and snapshot.context_completeness.value == "COMPLETE"
                and snapshot.intent_completeness.value == "COMPLETE"
                and outcome.reason_code is not DecisionReasonCodeV2.EVIDENCE_UNVERIFIED
            ):
                raise DecisionValidationError("complete test-only source must remain EVIDENCE_UNVERIFIED")
            if trace_item.matched_candidate_ids != matched_ids:
                raise DecisionValidationError(f"{dimension} trace does not list the exact matched candidates")
            eligible_ids = set(trace_item.eligible_evidence_ids)
            excluded_ids = {item.evidence_id for item in trace_item.excluded_evidence}
            if eligible_ids & excluded_ids or eligible_ids | excluded_ids != set(matched_ids):
                raise DecisionValidationError(f"{dimension} trace does not account for every matched candidate")
            if test_only_source and (
                eligible_ids
                or excluded_ids != set(matched_ids)
                or any(item.reason is not EvidenceExclusionReason.TEST_ONLY_SOURCE
                       for item in trace_item.excluded_evidence)
            ):
                raise DecisionValidationError("test-only source trace must exclude every candidate from quality use")

            expected_outcomes = []
            for evidence_id in trace_item.eligible_evidence_ids:
                record = records.get(evidence_id)
                if record is None:
                    raise DecisionValidationError(f"{dimension} trace references unknown evidence {evidence_id}")
                raw = dict(record.dimension_outcomes).get(dimension)
                if (
                    dimension not in record.dimension_scope
                    or snapshot.context_id not in record.context_scope
                    or snapshot.intent_id not in record.intent_scope
                    or record.review_status is not ReviewStatus.APPROVED
                    or record.evidence_status is not EvidenceStatus.VERIFIED
                    or record.evidence_type is EvidenceType.UNVERIFIED_CANDIDATE
                    or raw not in {status.value for status in (
                        DecisionStatus.GOOD, DecisionStatus.ACCEPTABLE,
                        DecisionStatus.NEEDS_IMPROVEMENT,
                    )}
                ):
                    raise DecisionValidationError(f"{dimension} trace marks ineligible evidence as eligible")
                expected_outcomes.append((evidence_id, raw))
            if tuple(sorted(expected_outcomes)) != trace_item.supporting_outcomes:
                raise DecisionValidationError(f"{dimension} trace outcomes differ from source Evidence")

            for exclusion in trace_item.excluded_evidence:
                record = records.get(exclusion.evidence_id)
                if record is None:
                    raise DecisionValidationError(f"{dimension} exclusion references unknown evidence {exclusion.evidence_id}")
                expected_reason = self._expected_exclusion_reason(record, dimension, snapshot)
                if exclusion.reason is not expected_reason:
                    raise DecisionValidationError(f"{dimension} exclusion reason is inconsistent for {exclusion.evidence_id}")

            statuses = {status for _, status in trace_item.supporting_outcomes}
            if outcome.status in {
                DecisionStatus.GOOD, DecisionStatus.ACCEPTABLE, DecisionStatus.NEEDS_IMPROVEMENT
            }:
                expected_ids = tuple(sorted(
                    evidence_id for evidence_id, status in trace_item.supporting_outcomes
                    if status == outcome.status.value
                ))
                if (
                    not expected_ids or len(statuses) != 1
                    or outcome.reason_code is not DecisionReasonCodeV2.EVIDENCE_SUPPORTED
                    or outcome.evidence_ids != expected_ids
                ):
                    raise DecisionValidationError(f"{dimension} quality decision is not supported by one coherent evidence outcome")
            elif outcome.reason_code is DecisionReasonCodeV2.EVIDENCE_CONFLICT:
                if len(statuses) < 2 or not outcome.requires_review:
                    raise DecisionValidationError(f"{dimension} conflict decision lacks conflicting evidence")
            elif outcome.reason_code is DecisionReasonCodeV2.CONTEXT_SCOPE_INCOMPLETE:
                if (
                    snapshot.context_completeness.value == "COMPLETE"
                    and snapshot.intent_completeness.value == "COMPLETE"
                ):
                    raise DecisionValidationError(f"{dimension} scope-incomplete reason is not supported by snapshot")
            elif outcome.reason_code is DecisionReasonCodeV2.EVIDENCE_UNVERIFIED:
                if (
                    not test_only_source
                    and not any(item.reason in {
                        EvidenceExclusionReason.REVIEW_NOT_APPROVED,
                        EvidenceExclusionReason.EVIDENCE_NOT_VERIFIED,
                        EvidenceExclusionReason.UNVERIFIED_CANDIDATE_TYPE,
                    } for item in trace_item.excluded_evidence)
                ):
                    raise DecisionValidationError(f"{dimension} unverified reason has no unverified source")
            elif outcome.reason_code is DecisionReasonCodeV2.EVIDENCE_INSUFFICIENT:
                reasons = {item.reason for item in trace_item.excluded_evidence}
                if (
                    reasons & {
                        EvidenceExclusionReason.REVIEW_NOT_APPROVED,
                        EvidenceExclusionReason.EVIDENCE_NOT_VERIFIED,
                        EvidenceExclusionReason.UNVERIFIED_CANDIDATE_TYPE,
                    }
                    or not reasons & {
                        EvidenceExclusionReason.NO_DIMENSION_OUTCOME,
                        EvidenceExclusionReason.NON_QUALITY_OUTCOME,
                    }
                ):
                    raise DecisionValidationError(f"{dimension} insufficient-evidence reason violates precedence or lacks trace")
            elif outcome.reason_code is DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE:
                reasons = {item.reason for item in trace_item.excluded_evidence}
                if (
                    trace_item.eligible_evidence_ids
                    or reasons & {
                        EvidenceExclusionReason.REVIEW_NOT_APPROVED,
                        EvidenceExclusionReason.EVIDENCE_NOT_VERIFIED,
                        EvidenceExclusionReason.UNVERIFIED_CANDIDATE_TYPE,
                        EvidenceExclusionReason.NO_DIMENSION_OUTCOME,
                        EvidenceExclusionReason.NON_QUALITY_OUTCOME,
                    }
                ):
                    raise DecisionValidationError(f"{dimension} no-applicable-evidence reason violates precedence")
            else:
                raise DecisionValidationError(f"{dimension} uses a reason code not valid for COMPLETE/VALID policy output")

            if outcome.reason_code is not DecisionReasonCodeV2.EVIDENCE_CONFLICT and outcome.requires_review:
                raise DecisionValidationError(f"{dimension} requires_review is reserved for unresolved evidence conflicts")
            if outcome.status in {DecisionStatus.GOOD, DecisionStatus.ACCEPTABLE, DecisionStatus.NEEDS_IMPROVEMENT}:
                allowed_feedback = {
                    ref for evidence_id in outcome.evidence_ids
                    for ref in records[evidence_id].feedback_refs
                }
                if set(outcome.feedback_ids) != allowed_feedback:
                    raise DecisionValidationError(f"{dimension} feedback IDs must come only from supporting Evidence")

    @staticmethod
    def _expected_exclusion_reason(record, dimension, snapshot):
        if snapshot.source_trust in {SourceTrust.TEST_ONLY_UNVERIFIED, SourceTrust.SYNTHETIC_POLICY_TEST}:
            return EvidenceExclusionReason.TEST_ONLY_SOURCE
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
        raw = dict(record.dimension_outcomes).get(dimension)
        if raw is None:
            return EvidenceExclusionReason.NO_DIMENSION_OUTCOME
        if raw not in {DecisionStatus.GOOD.value, DecisionStatus.ACCEPTABLE.value, DecisionStatus.NEEDS_IMPROVEMENT.value}:
            return EvidenceExclusionReason.NON_QUALITY_OUTCOME
        return None

    @staticmethod
    def _validate_match_result(snapshot, match_result, bundle) -> None:
        if (
            match_result.contract_version != MATCH_TRACE_CONTRACT_VERSION
            or snapshot.contract_version != SNAPSHOT_CONTRACT_VERSION
            or match_result.matcher_version != MATCHER_VERSION
            or bundle.matcher_version != MATCHER_VERSION
        ):
            raise DecisionValidationError("unsupported snapshot, match-trace, or matcher version")
        if (
            match_result.scenario_id != snapshot.scenario_id
            or match_result.snapshot_digest != snapshot.digest
            or match_result.evidence_bundle_id != bundle.bundle_id
            or match_result.evidence_bundle_digest != bundle.digest
            or match_result.matcher_version != bundle.matcher_version
            or match_result.source_trust is not snapshot.source_trust
            or bundle.scenario_id != snapshot.scenario_id
        ):
            raise DecisionValidationError("MatchResult provenance differs from snapshot or Evidence Bundle")

        specs = {(item.evidence_id, item.spec_id): item for item in bundle.match_specs}
        attempts = {(item.evidence_id, item.spec_id): item for item in match_result.attempts}
        if set(specs) != set(attempts) or len(attempts) != len(match_result.attempts):
            raise DecisionValidationError("MatchResult must contain exactly one attempt per Match Specification")

        for key, attempt in attempts.items():
            spec = specs[key]
            if attempt.match_method != spec.match_method.value:
                raise DecisionValidationError("MatchResult method differs from Match Specification")
            if attempt.outcome is MatchOutcome.MATCHED:
                if attempt.reason_code != "EXACT_SIGNATURE_MATCH":
                    raise DecisionValidationError("MATCHED attempt has an invalid reason code")
                try:
                    spec.validate_scope(snapshot)
                except S5ContractError as exc:
                    raise DecisionValidationError("matcher claimed a match outside context/intent scope") from exc
                expected = _digest(spec.signature.to_dict())
                observed_signature = snapshot.logical_signature(spec.punctuation_sensitive)
                observed = _digest(observed_signature.to_dict())
                if (
                    observed_signature != spec.signature
                    or attempt.expected_signature_digest != expected
                    or attempt.observed_signature_digest != observed
                ):
                    raise DecisionValidationError("MATCHED attempt does not prove exact signature equality")
            elif attempt.outcome is MatchOutcome.SIGNATURE_MISMATCH:
                if attempt.reason_code != "EXACT_SIGNATURE_MISMATCH":
                    raise DecisionValidationError("SIGNATURE_MISMATCH attempt has an invalid reason code")
                try:
                    spec.validate_scope(snapshot)
                except S5ContractError as exc:
                    raise DecisionValidationError("signature mismatch has invalid context/intent scope") from exc
                expected = _digest(spec.signature.to_dict())
                observed = _digest(snapshot.logical_signature(spec.punctuation_sensitive).to_dict())
                if (
                    expected == observed
                    or attempt.expected_signature_digest != expected
                    or attempt.observed_signature_digest != observed
                ):
                    raise DecisionValidationError("SIGNATURE_MISMATCH attempt has inconsistent signature digests")
            elif attempt.outcome is MatchOutcome.CONTEXT_SCOPE_INCOMPLETE:
                if (
                    attempt.reason_code != "CONTEXT_OR_INTENT_PROFILE_INCOMPLETE"
                    or attempt.expected_signature_digest is not None
                    or attempt.observed_signature_digest is not None
                ):
                    raise DecisionValidationError("incomplete-scope attempt has invalid trace fields")
                if (
                    snapshot.context_completeness.value == "COMPLETE"
                    and snapshot.intent_completeness.value == "COMPLETE"
                ):
                    raise DecisionValidationError("matcher reported incomplete context for complete profiles")
            elif attempt.outcome is MatchOutcome.SCOPE_MISMATCH:
                if (
                    attempt.reason_code != "EXACT_CONTEXT_INTENT_SCOPE_MISMATCH"
                    or attempt.expected_signature_digest is not None
                    or attempt.observed_signature_digest is not None
                ):
                    raise DecisionValidationError("scope-mismatch attempt has invalid trace fields")
                if (
                    snapshot.context_completeness.value != "COMPLETE"
                    or snapshot.intent_completeness.value != "COMPLETE"
                ):
                    raise DecisionValidationError("incomplete profiles must not be reported as scope mismatch")
                try:
                    spec.validate_scope(snapshot)
                except S5ContractError:
                    pass
                else:
                    raise DecisionValidationError("matcher reported scope mismatch for an exact matching scope")
            elif attempt.outcome is MatchOutcome.SUBMISSION_NOT_EVALUABLE:
                raise DecisionValidationError("COMPLETE/VALID snapshot cannot have a non-evaluable matcher attempt")

        claimed = tuple(sorted(
            item.evidence_id for item in match_result.attempts
            if item.outcome is MatchOutcome.MATCHED
        ))
        if claimed != match_result.matched_evidence_ids:
            raise DecisionValidationError("MatchResult matched evidence IDs are inconsistent with attempts")
