import unittest
from dataclasses import replace

from src.game.language_evaluation.c2_contracts import (
    ConstructionAssessment, ConstructionState, DecisionReasonCodeV2,
    ProfileCompleteness, S5ContractError, SourceTrust, StructuralOutcome,
)
from src.game.language_evaluation.evidence_contracts import (
    DecisionStatus, EvidenceStatus, EvidenceType, ReviewStatus,
)
from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER
from src.game.language_evaluation.evaluation_policy import (
    DeterministicEvidencePolicy, EvaluationPolicy, EvidenceExclusionReason,
    POLICY_VERSION, PolicyEvaluationResult,
)
from src.game.language_evaluation.decision_validator import (
    DecisionValidationError, DecisionValidator,
)
from src.game.language_evaluation.submission_matcher import MatchOutcome

from fixtures.synthetic_policy.builders import (
    make_bundle, make_record, make_snapshot, run_match,
)


class S5PolicyDecisionValidationTests(unittest.TestCase):
    def setUp(self):
        self.policy = DeterministicEvidencePolicy(allowed_source_types=("synthetic_policy_test",))
        self.validator = DecisionValidator(allowed_source_types=("synthetic_policy_test",))

    def evaluate(self, snapshot=None, records=()):
        snapshot = snapshot or make_snapshot()
        bundle = make_bundle(snapshot, records)
        match_result = run_match(snapshot, bundle)
        result = self.policy.evaluate(snapshot, match_result, bundle)
        self.validator.validate(result, snapshot, match_result, bundle)
        return result, snapshot, match_result, bundle

    def test_policy_implements_replaceable_protocol_and_has_explicit_version(self):
        self.assertIsInstance(self.policy, EvaluationPolicy)
        self.assertTrue(self.policy.version.startswith(POLICY_VERSION + "+source-allowlist-"))
        self.assertNotEqual(self.policy.version, DeterministicEvidencePolicy().version)
        self.assertEqual(POLICY_VERSION, "deterministic-evidence-policy-v1")

    def test_four_dimensions_are_evaluated_independently(self):
        records = (
            make_record("ev-g", {"grammar": "good"}),
            make_record("ev-n", {"naturalness": "acceptable"}),
            make_record("ev-c", {"context": "needs_improvement"}),
            make_record("ev-m", {"meaning": "good"}),
        )
        result, _, _, _ = self.evaluate(records=records)
        decisions = result.decision.dimensions
        self.assertEqual(tuple(decisions), DIMENSION_ORDER)
        self.assertEqual(decisions["grammar"].status, DecisionStatus.GOOD)
        self.assertEqual(decisions["naturalness"].status, DecisionStatus.ACCEPTABLE)
        self.assertEqual(decisions["context"].status, DecisionStatus.NEEDS_IMPROVEMENT)
        self.assertEqual(decisions["meaning"].status, DecisionStatus.GOOD)
        self.assertEqual(decisions["grammar"].evidence_ids, ("ev-g",))
        self.assertEqual(decisions["naturalness"].evidence_ids, ("ev-n",))
        self.assertEqual(decisions["context"].evidence_ids, ("ev-c",))
        self.assertEqual(decisions["meaning"].evidence_ids, ("ev-m",))

    def test_each_explicit_quality_status_is_preserved_without_inference(self):
        for status in ("good", "acceptable", "needs_improvement"):
            with self.subTest(status=status):
                result, _, _, _ = self.evaluate(records=(
                    make_record("ev-one", {"grammar": status}),
                ))
                self.assertEqual(result.decision.dimensions["grammar"].status.value, status)
                self.assertEqual(
                    result.decision.dimensions["grammar"].reason_code,
                    DecisionReasonCodeV2.EVIDENCE_SUPPORTED,
                )

    def test_multiple_approved_verified_records_with_same_status_are_combined(self):
        records = (
            make_record("ev-a", {"grammar": "good"}),
            make_record("ev-b", {"grammar": "good"}),
        )
        result, _, _, _ = self.evaluate(records=records)
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.GOOD)
        self.assertEqual(decision.evidence_ids, ("ev-a", "ev-b"))
        trace = result.trace.dimensions[0]
        self.assertEqual(trace.eligible_evidence_ids, ("ev-a", "ev-b"))

    def test_conflicting_approved_verified_outcomes_return_unverified_and_review(self):
        records = (
            make_record("ev-good", {"grammar": "good"}),
            make_record("ev-needs", {"grammar": "needs_improvement"}),
        )
        result, _, _, _ = self.evaluate(records=records)
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
        self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_CONFLICT)
        self.assertTrue(decision.requires_review)
        self.assertEqual(decision.evidence_ids, ())
        self.assertEqual(
            result.trace.dimensions[0].supporting_outcomes,
            (("ev-good", "good"), ("ev-needs", "needs_improvement")),
        )

    def test_conflict_is_dimension_local_not_a_global_failure(self):
        records = (
            make_record("ev-g1", {"grammar": "good"}),
            make_record("ev-g2", {"grammar": "acceptable"}),
            make_record("ev-m", {"meaning": "good"}),
        )
        result, _, _, _ = self.evaluate(records=records)
        self.assertEqual(result.decision.dimensions["grammar"].status, DecisionStatus.UNVERIFIED)
        self.assertEqual(result.decision.dimensions["grammar"].reason_code, DecisionReasonCodeV2.EVIDENCE_CONFLICT)
        self.assertEqual(result.decision.dimensions["meaning"].status, DecisionStatus.GOOD)

    def test_unapproved_evidence_does_not_vote_against_approved_evidence(self):
        records = (
            make_record("ev-approved", {"grammar": "good"}),
            make_record("ev-draft", {"grammar": "needs_improvement"}, review_status=ReviewStatus.DRAFT),
        )
        result, _, _, _ = self.evaluate(records=records)
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.GOOD)
        self.assertEqual(decision.evidence_ids, ("ev-approved",))
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.REVIEW_NOT_APPROVED,
        )

    def test_draft_needs_review_and_rejected_records_cannot_support_quality(self):
        for review_status in (ReviewStatus.DRAFT, ReviewStatus.NEEDS_REVIEW, ReviewStatus.REJECTED):
            with self.subTest(review_status=review_status):
                result, _, _, _ = self.evaluate(records=(
                    make_record("ev-unapproved", {"grammar": "good"}, review_status=review_status),
                ))
                decision = result.decision.dimensions["grammar"]
                self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
                self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_UNVERIFIED)
                self.assertEqual(decision.evidence_ids, ())

    def test_unverified_evidence_cannot_support_quality(self):
        result, _, _, _ = self.evaluate(records=(
            make_record("ev-unverified", {"grammar": "good"}, evidence_status=EvidenceStatus.UNVERIFIED),
        ))
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
        self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_UNVERIFIED)
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.EVIDENCE_NOT_VERIFIED,
        )

    def test_unverified_candidate_type_cannot_support_quality(self):
        result, _, _, _ = self.evaluate(records=(
            make_record("ev-candidate", {"grammar": "good"}, evidence_type=EvidenceType.UNVERIFIED_CANDIDATE),
        ))
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
        self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_UNVERIFIED)
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.UNVERIFIED_CANDIDATE_TYPE,
        )

    def test_unmatched_and_empty_evidence_never_become_negative_judgments(self):
        result, _, match_result, _ = self.evaluate(records=())
        self.assertEqual(match_result.matched_evidence_ids, ())
        for dimension in DIMENSION_ORDER:
            self.assertEqual(result.decision.dimensions[dimension].status, DecisionStatus.UNVERIFIED)
            self.assertEqual(result.decision.dimensions[dimension].reason_code, DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE)

    def test_signature_mismatch_is_not_negative_evidence(self):
        original = make_snapshot()
        record = make_record("ev-positive", {"grammar": "good"})
        bundle = make_bundle(original, (record,))
        tokens = list(original.token_occurrences)
        tokens[0] = replace(tokens[0], text="学校", lexical_key="学校")
        tokens[1] = replace(tokens[1], text="明日", lexical_key="明日")
        changed = replace(original, token_occurrences=tuple(tokens))
        match_result = run_match(changed, bundle)
        self.assertEqual(match_result.attempts[0].outcome, MatchOutcome.SIGNATURE_MISMATCH)
        result = self.policy.evaluate(changed, match_result, bundle)
        self.assertEqual(result.decision.dimensions["grammar"].status, DecisionStatus.UNVERIFIED)
        self.assertEqual(result.decision.dimensions["grammar"].reason_code, DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE)

    def test_incomplete_construction_is_not_evaluated_and_loads_no_evidence(self):
        for state in (ConstructionState.EMPTY, ConstructionState.BUILDING, ConstructionState.PARTIAL):
            with self.subTest(state=state):
                snapshot = make_snapshot(construction=ConstructionAssessment(state, StructuralOutcome.NOT_EVALUATED))
                result = self.policy.evaluate(snapshot)
                for dimension in DIMENSION_ORDER:
                    decision = result.decision.dimensions[dimension]
                    self.assertEqual(decision.status, DecisionStatus.NOT_EVALUATED)
                    self.assertEqual(decision.reason_code, DecisionReasonCodeV2.SUBMISSION_INCOMPLETE)
                self.assertIsNone(result.decision.evidence_bundle_id)
                self.validator.validate(result, snapshot)

    def test_invalid_structure_is_not_evaluated_and_loads_no_evidence(self):
        snapshot = make_snapshot(construction=ConstructionAssessment(
            ConstructionState.INVALID_STRUCTURE, StructuralOutcome.INVALID, ("INVALID_HOST",)
        ))
        result = self.policy.evaluate(snapshot)
        for dimension in DIMENSION_ORDER:
            self.assertEqual(result.decision.dimensions[dimension].status, DecisionStatus.NOT_EVALUATED)
            self.assertEqual(result.decision.dimensions[dimension].reason_code, DecisionReasonCodeV2.STRUCTURE_INVALID)
        self.assertIsNone(result.decision.evidence_bundle_id)
        self.validator.validate(result, snapshot)

    def test_complete_but_unvalidated_structure_is_not_evaluated(self):
        snapshot = make_snapshot(construction=ConstructionAssessment(
            ConstructionState.COMPLETE, StructuralOutcome.NOT_EVALUATED
        ))
        result = self.policy.evaluate(snapshot)
        for dimension in DIMENSION_ORDER:
            self.assertEqual(result.decision.dimensions[dimension].status, DecisionStatus.NOT_EVALUATED)
            self.assertEqual(result.decision.dimensions[dimension].reason_code, DecisionReasonCodeV2.STRUCTURE_NOT_VALIDATED)
        self.assertIsNone(result.decision.evidence_bundle_id)

    def test_s4_test_only_source_never_becomes_quality_evidence(self):
        snapshot = make_snapshot(source_trust=SourceTrust.TEST_ONLY_UNVERIFIED)
        records = (make_record("ev-synthetic-approved", {"grammar": "good"}),)
        result, _, _, _ = self.evaluate(snapshot, records)
        for dimension in DIMENSION_ORDER:
            decision = result.decision.dimensions[dimension]
            self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
            self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_UNVERIFIED)
            self.assertEqual(decision.evidence_ids, ())
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.TEST_ONLY_SOURCE,
        )

    def test_incomplete_context_or_intent_returns_scope_incomplete_not_wildcard(self):
        snapshot = make_snapshot(context_completeness=ProfileCompleteness.INCOMPLETE)
        bundle = make_bundle(snapshot, (make_record("ev-scope", {"grammar": "good"}),))
        match_result = run_match(snapshot, bundle)
        self.assertEqual(match_result.attempts[0].outcome, MatchOutcome.CONTEXT_SCOPE_INCOMPLETE)
        result = self.policy.evaluate(snapshot, match_result, bundle)
        for dimension in DIMENSION_ORDER:
            self.assertEqual(result.decision.dimensions[dimension].status, DecisionStatus.UNVERIFIED)
            self.assertEqual(result.decision.dimensions[dimension].reason_code, DecisionReasonCodeV2.CONTEXT_SCOPE_INCOMPLETE)

    def test_feedback_refs_are_resolved_only_from_supporting_approved_evidence(self):
        records = (
            make_record("ev-support", {"grammar": "good"}, feedback_refs=("fb-good",)),
            make_record("ev-other", {"meaning": "good"}, feedback_refs=("fb-meaning",)),
        )
        result, _, _, _ = self.evaluate(records=records)
        self.assertEqual(result.decision.dimensions["grammar"].feedback_ids, ("fb-good",))
        self.assertEqual(result.decision.dimensions["meaning"].feedback_ids, ("fb-meaning",))

    def test_result_serialization_and_digest_are_deterministic(self):
        records = (
            make_record("ev-b", {"grammar": "good"}),
            make_record("ev-a", {"grammar": "good"}),
        )
        first, snapshot, match_result, bundle = self.evaluate(records=records)
        second = self.policy.evaluate(snapshot, match_result, bundle)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertEqual(first.digest, second.digest)

    def test_policy_rejects_snapshot_or_bundle_provenance_mismatch(self):
        snapshot = make_snapshot()
        bundle = make_bundle(snapshot, (make_record("ev-1", {"grammar": "good"}),))
        match_result = run_match(snapshot, bundle)
        changed = replace(snapshot, surface_text="different display text")
        with self.assertRaisesRegex(ValueError, "provenance differs"):
            self.policy.evaluate(changed, match_result, bundle)
        with self.assertRaisesRegex(ValueError, "require an Evidence Bundle"):
            self.policy.evaluate(snapshot)

    def test_decision_validator_rejects_forged_match_provenance(self):
        result, snapshot, match_result, bundle = self.evaluate(records=(
            make_record("ev-1", {"grammar": "good"}),
        ))
        forged = replace(match_result, snapshot_digest="forged-digest")
        with self.assertRaisesRegex(DecisionValidationError, "provenance differs"):
            self.validator.validate(result, snapshot, forged, bundle)

    def test_decision_validator_rejects_unbacked_quality_evidence_reference(self):
        result, snapshot, match_result, bundle = self.evaluate(records=(
            make_record("ev-1", {"grammar": "good"}),
        ))
        dimensions = dict(result.decision.dimensions)
        dimensions["grammar"] = replace(dimensions["grammar"], evidence_ids=("unknown-evidence",))
        forged_decision = replace(result.decision, dimensions=dimensions)
        forged_result = PolicyEvaluationResult(forged_decision, result.trace)
        with self.assertRaisesRegex(DecisionValidationError, "unknown Evidence ID"):
            self.validator.validate(forged_result, snapshot, match_result, bundle)

    def test_decision_contract_rejects_conflict_without_review_flag(self):
        result, _, _, _ = self.evaluate(records=(
            make_record("ev-a", {"grammar": "good"}),
            make_record("ev-b", {"grammar": "acceptable"}),
        ))
        with self.assertRaisesRegex(S5ContractError, "EVIDENCE_CONFLICT requires requires_review=true"):
            replace(result.decision.dimensions["grammar"], requires_review=False)

    def test_approved_evidence_without_explicit_quality_outcome_is_insufficient(self):
        result, _, _, _ = self.evaluate(records=(
            make_record("ev-no-outcome", {"grammar": "unverified"}),
        ))
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
        self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_INSUFFICIENT)
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.NON_QUALITY_OUTCOME,
        )

    def test_evidence_scoped_to_another_dimension_does_not_fill_this_dimension(self):
        result, _, _, _ = self.evaluate(records=(
            make_record("ev-meaning-only", {"meaning": "good"}),
        ))
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
        self.assertEqual(decision.reason_code, DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE)
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.OUT_OF_DIMENSION_SCOPE,
        )

    def test_validator_recomputes_exact_match_before_trusting_matched_trace(self):
        original = make_snapshot()
        bundle = make_bundle(original, (make_record("ev-exact", {"grammar": "good"}),))
        tokens = list(original.token_occurrences)
        tokens[0] = replace(tokens[0], text="学校", lexical_key="学校")
        tokens[1] = replace(tokens[1], text="明日", lexical_key="明日")
        changed = replace(original, token_occurrences=tuple(tokens))
        mismatch = run_match(changed, bundle)
        result = self.policy.evaluate(changed, mismatch, bundle)
        forged_attempt = replace(mismatch.attempts[0], outcome=MatchOutcome.MATCHED, reason_code="EXACT_SIGNATURE_MATCH")
        forged_match = replace(mismatch, attempts=(forged_attempt,))
        with self.assertRaisesRegex(DecisionValidationError, "MATCHED attempt does not prove"):
            self.validator.validate(result, changed, forged_match, bundle)


    def test_validator_rejects_test_only_trace_that_marks_evidence_eligible(self):
        snapshot = make_snapshot(source_trust=SourceTrust.TEST_ONLY_UNVERIFIED)
        result, _, match_result, bundle = self.evaluate(
            snapshot, (make_record("ev-pilot", {"grammar": "good"}),)
        )
        forged_dimension = replace(
            result.trace.dimensions[0],
            eligible_evidence_ids=("ev-pilot",),
            supporting_outcomes=(("ev-pilot", "good"),),
            excluded_evidence=(),
        )
        forged_trace = replace(
            result.trace,
            dimensions=(forged_dimension,) + result.trace.dimensions[1:],
        )
        forged_result = PolicyEvaluationResult(result.decision, forged_trace)
        with self.assertRaisesRegex(DecisionValidationError, "test-only source trace"):
            self.validator.validate(forged_result, snapshot, match_result, bundle)

    def test_validator_enforces_test_only_reason_precedence(self):
        snapshot = make_snapshot(source_trust=SourceTrust.TEST_ONLY_UNVERIFIED)
        result, _, match_result, bundle = self.evaluate(
            snapshot, (make_record("ev-pilot", {"grammar": "good"}),)
        )
        dimensions = dict(result.decision.dimensions)
        dimensions["grammar"] = replace(
            dimensions["grammar"],
            reason_code=DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE,
        )
        forged = PolicyEvaluationResult(replace(result.decision, dimensions=dimensions), result.trace)
        with self.assertRaisesRegex(DecisionValidationError, "must remain EVIDENCE_UNVERIFIED"):
            self.validator.validate(forged, snapshot, match_result, bundle)


    def test_validator_rejects_policy_version_for_different_source_allowlist(self):
        snapshot = make_snapshot()
        bundle = make_bundle(snapshot, (make_record("ev-policy-version", {"grammar": "good"}),))
        match_result = run_match(snapshot, bundle)
        result = self.policy.evaluate(snapshot, match_result, bundle)
        with self.assertRaisesRegex(DecisionValidationError, "policy version does not match"):
            DecisionValidator(allowed_source_types=()).validate(result, snapshot, match_result, bundle)

    def test_live_submission_rejects_synthetic_evidence_by_default(self):
        snapshot = make_snapshot()
        bundle = make_bundle(snapshot, (make_record("ev-synthetic-live", {"grammar": "good"}),))
        match_result = run_match(snapshot, bundle)
        policy = DeterministicEvidencePolicy()
        validator = DecisionValidator()
        result = policy.evaluate(snapshot, match_result, bundle)
        validator.validate(result, snapshot, match_result, bundle)
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
        self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_UNVERIFIED)
        self.assertEqual(decision.evidence_ids, ())
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.TEST_ONLY_EVIDENCE_SOURCE,
        )

    def test_unknown_evidence_source_is_rejected_by_default_allowlist(self):
        snapshot = make_snapshot()
        record = make_record(
            "ev-unknown-source", {"grammar": "good"},
            provenance_source_type="unregistered_corpus",
        )
        bundle = make_bundle(snapshot, (record,))
        match_result = run_match(snapshot, bundle)
        result = DeterministicEvidencePolicy().evaluate(snapshot, match_result, bundle)
        decision = result.decision.dimensions["grammar"]
        self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
        self.assertEqual(decision.reason_code, DecisionReasonCodeV2.EVIDENCE_UNVERIFIED)
        self.assertEqual(
            result.trace.dimensions[0].excluded_evidence[0].reason,
            EvidenceExclusionReason.EVIDENCE_SOURCE_NOT_ALLOWED,
        )

    def test_default_validator_rejects_synthetic_evidence_claimed_as_eligible(self):
        result, snapshot, match_result, bundle = self.evaluate(records=(
            make_record("ev-synthetic-forged", {"grammar": "good"}),
        ))
        default_version = DeterministicEvidencePolicy().version
        forged_decision = replace(result.decision, policy_version=default_version)
        forged_trace = replace(result.trace, policy_version=default_version)
        forged_result = PolicyEvaluationResult(forged_decision, forged_trace)
        with self.assertRaisesRegex(DecisionValidationError, "marks ineligible evidence as eligible"):
            DecisionValidator().validate(forged_result, snapshot, match_result, bundle)

    def test_incomplete_context_and_intent_are_independent_gates(self):
        cases = (
            (ProfileCompleteness.INCOMPLETE, ProfileCompleteness.COMPLETE),
            (ProfileCompleteness.COMPLETE, ProfileCompleteness.INCOMPLETE),
            (ProfileCompleteness.INCOMPLETE, ProfileCompleteness.INCOMPLETE),
        )
        for context_state, intent_state in cases:
            with self.subTest(context=context_state, intent=intent_state):
                snapshot = make_snapshot(
                    context_completeness=context_state,
                    intent_completeness=intent_state,
                )
                bundle = make_bundle(snapshot, (make_record("ev-scope-incomplete", {"grammar": "good"}),))
                match_result = run_match(snapshot, bundle)
                self.assertEqual(match_result.attempts[0].outcome, MatchOutcome.CONTEXT_SCOPE_INCOMPLETE)
                result = self.policy.evaluate(snapshot, match_result, bundle)
                for dimension in DIMENSION_ORDER:
                    self.assertEqual(result.decision.dimensions[dimension].status, DecisionStatus.UNVERIFIED)
                    self.assertEqual(
                        result.decision.dimensions[dimension].reason_code,
                        DecisionReasonCodeV2.CONTEXT_SCOPE_INCOMPLETE,
                    )

    def test_context_and_intent_scope_mismatches_are_blocked_before_policy_candidates(self):
        cases = (
            make_record("ev-wrong-context", {"grammar": "good"}, context_scope=("other-context",)),
            make_record("ev-wrong-intent", {"grammar": "good"}, intent_scope=("other-intent",)),
            make_record(
                "ev-wrong-both-scopes", {"grammar": "good"},
                context_scope=("other-context",), intent_scope=("other-intent",),
            ),
        )
        for record in cases:
            with self.subTest(evidence_id=record.evidence_id):
                snapshot = make_snapshot()
                bundle = make_bundle(snapshot, (record,))
                match_result = run_match(snapshot, bundle)
                self.assertEqual(match_result.attempts[0].outcome, MatchOutcome.SCOPE_MISMATCH)
                self.assertEqual(match_result.matched_evidence_ids, ())
                result = self.policy.evaluate(snapshot, match_result, bundle)
                self.validator.validate(result, snapshot, match_result, bundle)
                decision = result.decision.dimensions["grammar"]
                self.assertEqual(decision.status, DecisionStatus.UNVERIFIED)
                self.assertEqual(decision.reason_code, DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE)
                self.assertEqual(result.trace.dimensions[0].matched_candidate_ids, ())

    def test_exclusion_reason_precedence_is_stable_for_multiple_issues(self):
        records = (
            make_record(
                "ev-dimension-first", {"meaning": "good"}, dimensions=("meaning",),
                review_status=ReviewStatus.DRAFT, evidence_status=EvidenceStatus.UNVERIFIED,
            ),
            make_record(
                "ev-review-first", {"grammar": "good"},
                review_status=ReviewStatus.DRAFT, evidence_status=EvidenceStatus.UNVERIFIED,
            ),
            make_record(
                "ev-verification-first", {"grammar": "good"},
                evidence_status=EvidenceStatus.UNVERIFIED,
                evidence_type=EvidenceType.UNVERIFIED_CANDIDATE,
            ),
            make_record(
                "ev-candidate-type", {"grammar": "good"},
                evidence_type=EvidenceType.UNVERIFIED_CANDIDATE,
            ),
        )
        result, _, _, _ = self.evaluate(records=records)
        reasons = {
            item.evidence_id: item.reason
            for item in result.trace.dimensions[0].excluded_evidence
        }
        self.assertEqual(reasons["ev-dimension-first"], EvidenceExclusionReason.OUT_OF_DIMENSION_SCOPE)
        self.assertEqual(reasons["ev-review-first"], EvidenceExclusionReason.REVIEW_NOT_APPROVED)
        self.assertEqual(reasons["ev-verification-first"], EvidenceExclusionReason.EVIDENCE_NOT_VERIFIED)
        self.assertEqual(reasons["ev-candidate-type"], EvidenceExclusionReason.UNVERIFIED_CANDIDATE_TYPE)

    def test_validator_rejects_forged_exclusion_reason(self):
        result, snapshot, match_result, bundle = self.evaluate(records=(
            make_record("ev-draft-forged", {"grammar": "good"}, review_status=ReviewStatus.DRAFT),
        ))
        original = result.trace.dimensions[0]
        forged_exclusion = replace(
            original.excluded_evidence[0],
            reason=EvidenceExclusionReason.OUT_OF_INTENT_SCOPE,
        )
        forged_dimension = replace(original, excluded_evidence=(forged_exclusion,))
        forged_trace = replace(result.trace, dimensions=(forged_dimension,) + result.trace.dimensions[1:])
        forged_result = PolicyEvaluationResult(result.decision, forged_trace)
        with self.assertRaisesRegex(DecisionValidationError, "exclusion reason is inconsistent"):
            self.validator.validate(forged_result, snapshot, match_result, bundle)

    def test_conflict_validator_rejects_quality_claim_against_conflicting_trace(self):
        result, snapshot, match_result, bundle = self.evaluate(records=(
            make_record("ev-conflict-good", {"grammar": "good"}),
            make_record("ev-conflict-acceptable", {"grammar": "acceptable"}),
        ))
        dimensions = dict(result.decision.dimensions)
        dimensions["grammar"] = replace(
            dimensions["grammar"],
            status=DecisionStatus.GOOD,
            evidence_ids=("ev-conflict-good",),
            reason_code=DecisionReasonCodeV2.EVIDENCE_SUPPORTED,
            requires_review=False,
        )
        forged_decision = replace(result.decision, dimensions=dimensions)
        forged_result = PolicyEvaluationResult(forged_decision, result.trace)
        with self.assertRaisesRegex(DecisionValidationError, "quality decision is not supported"):
            self.validator.validate(forged_result, snapshot, match_result, bundle)

    def test_conflict_contract_rejects_feedback_references(self):
        result, _, _, _ = self.evaluate(records=(
            make_record("ev-conflict-a", {"grammar": "good"}),
            make_record("ev-conflict-b", {"grammar": "acceptable"}),
        ))
        with self.assertRaisesRegex(S5ContractError, "UNVERIFIED cannot cite quality evidence or feedback"):
            replace(result.decision.dimensions["grammar"], feedback_ids=("feedback-for-conflict",))


if __name__ == "__main__":
    unittest.main()
