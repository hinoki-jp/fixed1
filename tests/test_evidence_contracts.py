import unittest
from dataclasses import FrozenInstanceError

from src.game.language_evaluation.evidence_contracts import (
    DecisionReasonCode,
    DecisionStatus,
    DimensionDecision,
    EvaluationDecision,
    EvidenceCollection,
    EvidenceContractError,
    EvidenceProvenance,
    EvidenceRecord,
    EvidenceStatus,
    EvidenceType,
    MatchMethod,
    ReviewStatus,
)
from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER


class EvidenceContractTests(unittest.TestCase):
    def provenance(self):
        return EvidenceProvenance("scenario_fixture", "fixture-01", "v1")

    def record(self, **changes):
        values = dict(
            evidence_id="ev-001",
            scenario_id="scenario-a",
            evidence_type=EvidenceType.ACCEPTED_ANSWER,
            dimension_scope=("grammar", "meaning"),
            review_status=ReviewStatus.APPROVED,
            provenance=self.provenance(),
            record_version="1",
            evidence_status=EvidenceStatus.VERIFIED,
            dimension_outcomes=(),
        )
        values.update(changes)
        return EvidenceRecord(**values)

    def complete_decisions(self, status=DecisionStatus.UNVERIFIED, reason=DecisionReasonCode.NO_APPLICABLE_EVIDENCE, evidence_ids=(), feedback_ids=()):
        decisions = {}
        for name in DIMENSION_ORDER:
            selected_status = status if name == "grammar" else DecisionStatus.UNVERIFIED
            selected_reason = reason if name == "grammar" else DecisionReasonCode.NO_APPLICABLE_EVIDENCE
            decisions[name] = DimensionDecision(
                name, selected_status, evidence_ids if name == "grammar" else (),
                selected_reason, feedback_ids=feedback_ids if name == "grammar" else ()
            )
        return decisions

    def test_evidence_record_is_immutable_and_scope_is_canonical(self):
        record = self.record(dimension_scope=("meaning", "grammar"))
        self.assertEqual(record.dimension_scope, ("grammar", "meaning"))
        self.assertTrue(record.applies_to("grammar"))
        self.assertFalse(record.applies_to("context"))
        with self.assertRaises(FrozenInstanceError):
            record.review_status = ReviewStatus.REJECTED

    def test_review_status_and_evidence_status_are_independent(self):
        record = self.record(review_status=ReviewStatus.APPROVED, evidence_status=EvidenceStatus.UNVERIFIED)
        self.assertEqual(record.review_status, ReviewStatus.APPROVED)
        self.assertEqual(record.evidence_status, EvidenceStatus.UNVERIFIED)
        self.assertFalse(hasattr(record, "status"))

    def test_evidence_captures_context_match_rationale_and_feedback_provenance(self):
        record = self.record(
            context_scope=("shop-counter",), intent_scope=("request-item",),
            match_method=MatchMethod.REVIEWED_ALTERNATIVE,
            matched_submission_facts=("token-order:私/は/水/を/買う", "particle:水/を"),
            rationale="Reviewed natural alternative.",
            dimension_outcomes=(("grammar", "good"),),
            feedback_refs=("feedback-grammar-01",),
        )
        data = EvidenceCollection("scenario-a", "dataset-v2", (record,)).to_dict()["records"][0]
        self.assertEqual(data["context_scope"], ["shop-counter"])
        self.assertEqual(data["match_method"], "reviewed_alternative")
        self.assertEqual(data["feedback_refs"], ["feedback-grammar-01"])

    def test_match_metadata_must_be_consistent(self):
        with self.assertRaisesRegex(EvidenceContractError, "requires matched_submission_facts"):
            self.record(match_method=MatchMethod.EXACT_STRUCTURAL)
        with self.assertRaisesRegex(EvidenceContractError, "require a match_method"):
            self.record(matched_submission_facts=("token-order:a/b",))

    def test_invalid_or_empty_dimension_scope_is_rejected(self):
        with self.assertRaisesRegex(EvidenceContractError, "at least one"):
            self.record(dimension_scope=())
        with self.assertRaisesRegex(EvidenceContractError, "invalid dimension"):
            self.record(dimension_scope=("grammar", "fluency"))

    def test_collection_rejects_cross_scenario_and_duplicate_evidence(self):
        with self.assertRaisesRegex(EvidenceContractError, "belong"):
            EvidenceCollection("scenario-a", "dataset-1", (self.record(scenario_id="other"),))
        duplicate = self.record()
        with self.assertRaisesRegex(EvidenceContractError, "unique"):
            EvidenceCollection("scenario-a", "dataset-1", (duplicate, duplicate))

    def test_collection_filters_by_explicit_dimension_scope(self):
        grammar = self.record()
        context = self.record(evidence_id="ev-002", evidence_type=EvidenceType.REVIEWED_CASE,
                              dimension_scope=("context",))
        collection = EvidenceCollection("scenario-a", "dataset-2026-01", (grammar, context))
        self.assertEqual(tuple(x.evidence_id for x in collection.for_dimension("grammar")), ("ev-001",))
        self.assertEqual(tuple(x.evidence_id for x in collection.for_dimension("context")), ("ev-002",))
        self.assertEqual(collection.to_dict()["dataset_version"], "dataset-2026-01")

    def test_collection_rejects_non_records_and_unknown_dimension_queries(self):
        with self.assertRaisesRegex(EvidenceContractError, "only EvidenceRecord"):
            EvidenceCollection("scenario-a", "v1", ("not evidence",))
        collection = EvidenceCollection("scenario-a", "v1", ())
        with self.assertRaisesRegex(EvidenceContractError, "invalid dimension"):
            collection.for_dimension("tone")

    def test_dimension_decision_supports_all_future_statuses_and_review_signal(self):
        decision = DimensionDecision("grammar", DecisionStatus.ACCEPTABLE, ("ev-001",),
                                     DecisionReasonCode.REVIEW_REQUIRED,
                                     "Reviewed alternative.", ("feedback-grammar-01",), True)
        self.assertEqual(decision.status, DecisionStatus.ACCEPTABLE)
        self.assertTrue(decision.requires_review)

    def test_evaluation_decision_is_immutable_and_serializable_in_stable_order(self):
        decisions = {
            name: DimensionDecision(name, DecisionStatus.NOT_EVALUATED, (),
                                    DecisionReasonCode.SUBMISSION_INCOMPLETE)
            for name in DIMENSION_ORDER
        }
        result = EvaluationDecision("scenario-a", "PARTIAL", decisions, "hybrid-v2", "evidence-v1")
        self.assertEqual(tuple(result.to_dict()["dimensions"]), DIMENSION_ORDER)
        with self.assertRaises(TypeError):
            result.dimensions["grammar"] = decisions["grammar"]

    def test_decision_requires_exact_four_dimensions_and_matching_keys(self):
        with self.assertRaisesRegex(EvidenceContractError, "exactly"):
            EvaluationDecision("scenario-a", "COMPLETE", {}, "policy-v1", "evidence-v1")
        wrong = self.complete_decisions()
        wrong["grammar"] = DimensionDecision("meaning", DecisionStatus.UNVERIFIED, (),
                                              DecisionReasonCode.NO_APPLICABLE_EVIDENCE)
        with self.assertRaisesRegex(EvidenceContractError, "invalid"):
            EvaluationDecision("scenario-a", "COMPLETE", wrong, "policy-v1", "evidence-v1")

    def test_invalid_submission_state_is_rejected(self):
        with self.assertRaisesRegex(EvidenceContractError, "submission_state"):
            EvaluationDecision("scenario-a", "DONE", self.complete_decisions(), "policy-v1", "evidence-v1")

    def test_incomplete_submission_cannot_receive_language_judgments(self):
        with self.assertRaisesRegex(EvidenceContractError, "NOT_EVALUATED"):
            EvaluationDecision("scenario-a", "PARTIAL", self.complete_decisions(),
                               "policy-v1", "evidence-v1")

    def test_not_evaluated_requires_incomplete_reason_and_no_evidence(self):
        with self.assertRaisesRegex(EvidenceContractError, "SUBMISSION_INCOMPLETE"):
            DimensionDecision("grammar", DecisionStatus.NOT_EVALUATED, (),
                              DecisionReasonCode.NO_APPLICABLE_EVIDENCE)
        with self.assertRaisesRegex(EvidenceContractError, "cannot cite"):
            DimensionDecision("grammar", DecisionStatus.NOT_EVALUATED, ("ev-1",),
                              DecisionReasonCode.SUBMISSION_INCOMPLETE)

    def test_decision_validates_evidence_scenario_dimension_and_review_state(self):
        approved = self.record(dimension_scope=("grammar",), dimension_outcomes=(("grammar", "good"),))
        collection = EvidenceCollection("scenario-a", "evidence-v1", (approved,))
        decisions = self.complete_decisions(DecisionStatus.GOOD,
                                            DecisionReasonCode.EVIDENCE_SUPPORTED,
                                            evidence_ids=("ev-001",))
        result = EvaluationDecision("scenario-a", "COMPLETE", decisions, "policy-v2", "evidence-v1")
        result.validate_evidence(collection)

        with self.assertRaisesRegex(EvidenceContractError, "out of scope"):
            wrong_scope = EvidenceCollection("scenario-a", "evidence-v1",
                                             (self.record(dimension_scope=("meaning",)),))
            result.validate_evidence(wrong_scope)
        with self.assertRaisesRegex(EvidenceContractError, "approved, verified"):
            unreviewed = EvidenceCollection("scenario-a", "evidence-v1",
                                            (self.record(review_status=ReviewStatus.NEEDS_REVIEW),))
            result.validate_evidence(unreviewed)
        with self.assertRaisesRegex(EvidenceContractError, "scenario_id differ"):
            result.validate_evidence(EvidenceCollection("other", "evidence-v1", ()))

    def test_feedback_must_be_backed_by_approved_scoped_evidence(self):
        record = self.record(dimension_scope=("grammar",), feedback_refs=("fb-1",), dimension_outcomes=(("grammar", "good"),))
        collection = EvidenceCollection("scenario-a", "evidence-v1", (record,))
        decisions = self.complete_decisions(DecisionStatus.GOOD,
                                            DecisionReasonCode.EVIDENCE_SUPPORTED,
                                            evidence_ids=("ev-001",), feedback_ids=("fb-1",))
        result = EvaluationDecision("scenario-a", "COMPLETE", decisions, "policy-v2", "evidence-v1")
        result.validate_evidence(collection)
        bad = self.complete_decisions(DecisionStatus.GOOD, DecisionReasonCode.EVIDENCE_SUPPORTED,
                                      evidence_ids=("ev-001",), feedback_ids=("invented-feedback",))
        with self.assertRaisesRegex(EvidenceContractError, "feedback reference"):
            EvaluationDecision("scenario-a", "COMPLETE", bad, "policy-v2", "evidence-v1").validate_evidence(collection)


    def test_quality_decision_requires_explicit_matching_dimension_outcome(self):
        record = self.record(dimension_scope=("grammar",), dimension_outcomes=())
        collection = EvidenceCollection("scenario-a", "evidence-v1", (record,))
        decisions = self.complete_decisions(DecisionStatus.GOOD,
                                            DecisionReasonCode.EVIDENCE_SUPPORTED,
                                            evidence_ids=("ev-001",))
        result = EvaluationDecision("scenario-a", "COMPLETE", decisions, "policy-v2", "evidence-v1")
        with self.assertRaisesRegex(EvidenceContractError, "dimension-matched"):
            result.validate_evidence(collection)

    def test_unverified_candidate_cannot_support_player_facing_quality(self):
        record = self.record(evidence_type=EvidenceType.UNVERIFIED_CANDIDATE,
                             dimension_scope=("grammar",),
                             dimension_outcomes=(("grammar", "good"),))
        collection = EvidenceCollection("scenario-a", "evidence-v1", (record,))
        decisions = self.complete_decisions(DecisionStatus.GOOD,
                                            DecisionReasonCode.EVIDENCE_SUPPORTED,
                                            evidence_ids=("ev-001",))
        result = EvaluationDecision("scenario-a", "COMPLETE", decisions, "policy-v2", "evidence-v1")
        with self.assertRaisesRegex(EvidenceContractError, "dimension-matched"):
            result.validate_evidence(collection)


if __name__ == "__main__":
    unittest.main()
