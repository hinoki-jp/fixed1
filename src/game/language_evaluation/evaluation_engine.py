"""C1 deterministic orchestration using only explicit approved Scenario evidence."""
from __future__ import annotations

from typing import Mapping

from src.game.language_evaluation.accepted_answer_matcher import AcceptedAnswerMatcher
from src.game.language_evaluation.evaluation_contract import EvaluationInput
from src.game.language_evaluation.hybrid_evaluation_policy import (
    EvaluationEvidence,
    EvaluationPolicy,
    HybridEvaluationPolicy,
)
from src.game.language_evaluation.evaluation_models import (
    EvaluationResult,
)
from src.game.scenario_model import GameScenario, ScenarioDataError


class LanguageEvaluationError(ValueError):
    """Raised for invalid evaluation input or Scenario scope."""


class LanguageEvaluationEngine:
    """Evaluate exact reviewed matches; no heuristic or free-text judgments."""

    def __init__(
        self,
        matcher: AcceptedAnswerMatcher | None = None,
        policy: EvaluationPolicy | None = None,
    ):
        self.matcher = matcher or AcceptedAnswerMatcher()
        self.policy = policy or HybridEvaluationPolicy()

    def evaluate(self, submission: EvaluationInput, scenario: GameScenario | Mapping) -> EvaluationResult:
        if not isinstance(submission, EvaluationInput):
            raise TypeError("submission must be an EvaluationInput")
        try:
            record = scenario if isinstance(scenario, GameScenario) else GameScenario.from_dict(scenario)
        except (ScenarioDataError, TypeError, ValueError) as exc:
            raise LanguageEvaluationError(f"Invalid scenario: {exc}") from exc
        if submission.scenario_id != record.scenario_id:
            raise LanguageEvaluationError("scenario_id does not match the supplied Scenario")

        state = submission.construction_status
        incomplete = (submission.is_empty or state != "COMPLETE"
                      or submission.missing_token_ids or submission.missing_particle_slot_ids)
        if incomplete:
            decision = self.policy.evaluate(self._evidence(record, submission, is_incomplete=True))
            return self._result(submission, decision)

        accepted = self.matcher.match(submission, record, collection="accepted_answers")
        unverified = self.matcher.match(submission, record, collection="unverified_answers")
        decision = self.policy.evaluate(
            self._evidence(
                record,
                submission,
                is_incomplete=False,
                accepted_match=accepted,
                unverified_match=unverified,
            )
        )
        return self._result(submission, decision)

    @staticmethod
    def _evidence(record, submission, *, is_incomplete, accepted_match=None, unverified_match=None):
        return EvaluationEvidence(
            scenario_id=record.scenario_id,
            submission_state=submission.construction_status,
            is_incomplete=bool(is_incomplete),
            scenario_review_status=record.data["review"]["status"],
            dimension_statuses={
                name: record.data["evaluation"][name]["status"]
                for name in ("grammar", "naturalness", "context", "meaning")
            },
            accepted_match=accepted_match,
            unverified_match=unverified_match,
        )

    def _result(self, submission, decision):
        return EvaluationResult(
            scenario_id=submission.scenario_id,
            submission_state=submission.construction_status,
            match_type=decision.match_type,
            matched_answer_id=decision.matched_answer_id,
            dimensions=decision.dimensions,
            feedback=(),
            evaluation_policy_version=self.policy.version,
            evidence_dataset_version=self.policy.evidence_dataset_version,
        )
