import unittest

from research.ecp_mc.evaluation_contract import (
    attach_learner_confirmation, create_unverified_evaluation,
    replace_dimension_assessment, validate_evaluation_contract,
)
from research.ecp_mc.models.evaluation import DimensionAssessment


class EvaluationContractTests(unittest.TestCase):
    def test_all_four_dimensions_default_to_unverified(self):
        result = create_unverified_evaluation("eval-1", "submission-1")
        self.assertEqual(
            {item.dimension: item.status for item in result.assessments},
            {"Grammar": "Unverified", "Naturalness": "Unverified",
             "Context": "Unverified", "Meaning": "Unverified"},
        )
        self.assertEqual(validate_evaluation_contract(result), [])

    def test_non_unverified_status_requires_human_review_and_evidence(self):
        with self.assertRaises(ValueError):
            DimensionAssessment("Grammar", "Good")
        with self.assertRaises(ValueError):
            DimensionAssessment(
                "Grammar", "Good", evidence_refs=("case:1",),
                reviewer_status="AI_REVIEWED_RESEARCH_ONLY",
            )

    def test_evaluation_evidence_and_assessments_are_immutable(self):
        with self.assertRaises(ValueError):
            DimensionAssessment("Grammar", "Unverified", evidence_refs=["case:1"])
        result = create_unverified_evaluation("eval-1", "submission-1")
        with self.assertRaises(ValueError):
            type(result)(
                evaluation_id="eval-2", source_submission_id="submission-1",
                assessments=list(result.assessments),
            )

    def test_human_review_can_update_only_the_named_dimension(self):
        result = create_unverified_evaluation("eval-1", "submission-1")
        result = replace_dimension_assessment(
            result, DimensionAssessment(
                "Grammar", "Acceptable", evidence_refs=("human-review:1",),
                reviewer_status="HUMAN_REVIEWED", reviewer_id="reviewer-1",
            )
        )
        statuses = {item.dimension: item.status for item in result.assessments}
        self.assertEqual(statuses["Grammar"], "Acceptable")
        self.assertTrue(all(statuses[name] == "Unverified" for name in ("Naturalness", "Context", "Meaning")))

    def test_grammar_and_context_can_have_different_human_reviewed_statuses(self):
        result = create_unverified_evaluation("eval-independent", "submission-independent")
        result = replace_dimension_assessment(
            result, DimensionAssessment(
                "Grammar", "Good", evidence_refs=("human-review:grammar",),
                reviewer_status="HUMAN_REVIEWED", reviewer_id="reviewer-1",
            )
        )
        result = replace_dimension_assessment(
            result, DimensionAssessment(
                "Context", "Needs improvement",
                evidence_refs=("human-review:context",),
                reviewer_status="HUMAN_REVIEWED", reviewer_id="reviewer-2",
            )
        )
        statuses = {item.dimension: item.status for item in result.assessments}
        self.assertEqual(statuses["Grammar"], "Good")
        self.assertEqual(statuses["Context"], "Needs improvement")
        self.assertEqual(statuses["Naturalness"], "Unverified")
        self.assertEqual(statuses["Meaning"], "Unverified")
        self.assertEqual(validate_evaluation_contract(result), [])

    def test_learner_confirmation_does_not_change_evaluation_status(self):
        result = create_unverified_evaluation("eval-1", "submission-1")
        confirmed = attach_learner_confirmation(result, "learner-confirm-1")
        self.assertEqual(
            [item.status for item in result.assessments],
            [item.status for item in confirmed.assessments],
        )
        self.assertEqual(confirmed.learner_confirmation_event_id, "learner-confirm-1")


if __name__ == "__main__":
    unittest.main()
