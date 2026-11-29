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
    EvidenceType,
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
        )
        values.update(changes)
        return EvidenceRecord(**values)

    def test_evidence_record_is_immutable_and_scope_is_canonical(self):
        record = self.record(dimension_scope=("meaning", "grammar"))
        self.assertEqual(record.dimension_scope, ("grammar", "meaning"))
        self.assertTrue(record.applies_to("grammar"))
        self.assertFalse(record.applies_to("context"))
        with self.assertRaises(FrozenInstanceError):
            record.review_status = ReviewStatus.REJECTED

    def test_review_status_is_separate_from_decision_status(self):
        record = self.record(review_status=ReviewStatus.APPROVED)
        self.assertEqual(record.review_status, ReviewStatus.APPROVED)
        self.assertFalse(hasattr(record, "status"))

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
        context = self.record(
            evidence_id="ev-002",
            evidence_type=EvidenceType.REVIEWED_CASE,
            dimension_scope=("context",),
        )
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
        decision = DimensionDecision(
            "grammar",
            DecisionStatus.ACCEPTABLE,
            ("ev-001",),
            DecisionReasonCode.REVIEW_REQUIRED,
            "A reviewed alternative supports this result.",
            ("feedback-grammar-01",),
            True,
        )
        self.assertEqual(decision.status, DecisionStatus.ACCEPTABLE)
        self.assertTrue(decision.requires_review)

    def test_evaluation_decision_is_immutable_and_serializable_in_stable_order(self):
        decisions = {
            name: DimensionDecision(
                name,
                DecisionStatus.NOT_EVALUATED,
                (),
                DecisionReasonCode.SUBMISSION_INCOMPLETE,
            )
            for name in DIMENSION_ORDER
        }
        result = EvaluationDecision(
            "scenario-a", "PARTIAL", decisions, "hybrid-v2", "evidence-v1"
        )
        self.assertEqual(tuple(result.to_dict()["dimensions"]), DIMENSION_ORDER)
        with self.assertRaises(TypeError):
            result.dimensions["grammar"] = decisions["grammar"]

    def test_decision_requires_exact_four_dimensions_and_matching_keys(self):
        with self.assertRaisesRegex(EvidenceContractError, "exactly"):
            EvaluationDecision("scenario-a", "COMPLETE", {}, "policy-v1", "evidence-v1")
        wrong = {
            name: DimensionDecision(
                name, DecisionStatus.UNVERIFIED, (),
                DecisionReasonCode.NO_APPLICABLE_EVIDENCE,
            )
            for name in DIMENSION_ORDER
        }
        wrong["grammar"] = DimensionDecision(
            "meaning", DecisionStatus.UNVERIFIED, (),
            DecisionReasonCode.NO_APPLICABLE_EVIDENCE,
        )
        with self.assertRaisesRegex(EvidenceContractError, "invalid"):
            EvaluationDecision("scenario-a", "COMPLETE", wrong, "policy-v1", "evidence-v1")

    def test_invalid_submission_state_is_rejected(self):
        decisions = {
            name: DimensionDecision(
                name, DecisionStatus.UNVERIFIED, (),
                DecisionReasonCode.NO_APPLICABLE_EVIDENCE,
            )
            for name in DIMENSION_ORDER
        }
        with self.assertRaisesRegex(EvidenceContractError, "submission_state"):
            EvaluationDecision("scenario-a", "DONE", decisions, "policy-v1", "evidence-v1")


if __name__ == "__main__":
    unittest.main()
