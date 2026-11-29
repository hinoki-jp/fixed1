import unittest

from src.game.language_evaluation import (
    DIMENSION_ORDER,
    AcceptedAnswerMatch,
    EvaluationEvidence,
    EvaluationInput,
    EvaluationStatus,
    HybridEvaluationPolicy,
    LanguageEvaluationEngine,
    MatchType,
    PolicyDecision,
)
from src.game.language_evaluation.evaluation_models import DimensionResult
from src.game.scenario_repository import ScenarioRepository
from pathlib import Path


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class HybridEvaluationPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenario = ScenarioRepository(DATASET).load()[1]

    @staticmethod
    def evidence(**changes):
        values = dict(
            scenario_id="scenario-a",
            submission_state="COMPLETE",
            is_incomplete=False,
            scenario_review_status="approved",
            dimension_statuses={name: "verified" for name in DIMENSION_ORDER},
            accepted_match=AcceptedAnswerMatch("answer-a", "verified", "approved"),
            unverified_match=None,
        )
        values.update(changes)
        return EvaluationEvidence(**values)

    def test_approved_hybrid_match_maps_each_verified_dimension_to_good(self):
        decision = HybridEvaluationPolicy().evaluate(self.evidence())
        self.assertEqual(decision.match_type, MatchType.ACCEPTED_MATCH)
        self.assertEqual(decision.matched_answer_id, "answer-a")
        self.assertTrue(all(x.status == EvaluationStatus.GOOD for x in decision.dimensions.values()))
        self.assertTrue(all(x.evidence_ids == ("answer-a",) for x in decision.dimensions.values()))

    def test_unverified_dimension_stays_unverified_without_affecting_other_dimensions(self):
        statuses = {name: "verified" for name in DIMENSION_ORDER}
        statuses["meaning"] = "unverified"
        decision = HybridEvaluationPolicy().evaluate(self.evidence(dimension_statuses=statuses))
        self.assertEqual(decision.dimensions["meaning"].status, EvaluationStatus.UNVERIFIED)
        self.assertTrue(all(decision.dimensions[name].status == EvaluationStatus.GOOD
                            for name in ("grammar", "naturalness", "context")))

    def test_unapproved_scenario_or_unverified_unapproved_answer_never_produces_good(self):
        policy = HybridEvaluationPolicy()
        for evidence in (
            self.evidence(scenario_review_status="needs_review"),
            self.evidence(accepted_match=AcceptedAnswerMatch("answer-a", "unverified", "approved")),
            self.evidence(accepted_match=AcceptedAnswerMatch("answer-a", "verified", "needs_review")),
        ):
            with self.subTest(evidence=evidence):
                decision = policy.evaluate(evidence)
                self.assertTrue(all(x.status == EvaluationStatus.UNVERIFIED for x in decision.dimensions.values()))

    def test_no_match_unverified_answer_and_incomplete_remain_unverified(self):
        policy = HybridEvaluationPolicy()
        cases = (
            self.evidence(accepted_match=None),
            self.evidence(accepted_match=None,
                          unverified_match=AcceptedAnswerMatch("draft-answer", "unverified", "needs_review")),
            self.evidence(is_incomplete=True),
        )
        expected = (MatchType.NO_MATCH, MatchType.UNVERIFIED_MATCH, MatchType.NOT_EVALUATED_INCOMPLETE)
        for evidence, match_type in zip(cases, expected):
            decision = policy.evaluate(evidence)
            self.assertEqual(decision.match_type, match_type)
            self.assertTrue(all(x.status == EvaluationStatus.UNVERIFIED for x in decision.dimensions.values()))

    def test_engine_delegates_status_mapping_and_propagates_injected_policy_version(self):
        class TestPolicy:
            version = "test-policy-2"
            evidence_dataset_version = "test-evidence-4"

            def evaluate(self, evidence):
                self.evidence = evidence
                dimensions = {
                    name: DimensionResult(name, EvaluationStatus.ACCEPTABLE, explanation="test policy")
                    for name in DIMENSION_ORDER
                }
                return PolicyDecision(MatchType.ACCEPTED_MATCH, dimensions, "policy-answer")

        policy = TestPolicy()
        engine = LanguageEvaluationEngine(policy=policy)
        scenario = self.scenario
        submission = EvaluationInput(
            scenario.scenario_id, "challenge", "", (), (), True, "EMPTY",
        )
        result = engine.evaluate(submission, scenario)
        self.assertTrue(policy.evidence.is_incomplete)
        self.assertTrue(all(x.status == EvaluationStatus.ACCEPTABLE for x in result.dimensions.values()))
        self.assertEqual(result.evaluation_policy_version, "test-policy-2")
        self.assertEqual(result.evidence_dataset_version, "test-evidence-4")

if __name__ == "__main__":
    unittest.main()
