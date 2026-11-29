"""Exact structural matcher for approved Scenario Accepted Answers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from src.game.language_evaluation.evaluation_contract import EvaluationInput
from src.game.scenario_model import GameScenario, ScenarioDataError


@dataclass(frozen=True)
class AcceptedAnswerMatch:
    answer_id: str
    answer_status: str
    review_status: str


class AcceptedAnswerMatcher:
    """Match ordered token IDs and semantic (token, slot, particle) assignments."""

    def match(
        self,
        submission: EvaluationInput,
        scenario: GameScenario | Mapping,
        *,
        collection: str = "accepted_answers",
    ) -> AcceptedAnswerMatch | None:
        if not isinstance(submission, EvaluationInput):
            raise TypeError("submission must be an EvaluationInput")
        if collection not in ("accepted_answers", "unverified_answers"):
            raise ValueError("collection must be 'accepted_answers' or 'unverified_answers'")
        try:
            record = scenario if isinstance(scenario, GameScenario) else GameScenario.from_dict(scenario)
        except (ScenarioDataError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid scenario: {exc}") from exc
        if submission.scenario_id != record.scenario_id:
            raise ValueError("scenario_id does not match the supplied Scenario")
        # Duplicate token occurrences have no occurrence-level assignment
        # identity in the current contract, so refusing a match is safer.
        if len(submission.token_sequence) != len(set(submission.token_sequence)):
            return None
        actual = frozenset((x.token_id, x.slot_id, x.particle) for x in submission.particle_assignments)
        for answer in record.data[collection]:
            expected = _answer_assignments(answer, record.data)
            if expected is None:
                continue
            if tuple(answer["token_ids"]) == submission.token_sequence and expected == actual:
                return AcceptedAnswerMatch(answer["answer_id"], answer["evaluation_status"], answer["review_status"])
        return None


def _answer_assignments(answer: dict, scenario_data: dict) -> frozenset[tuple[str, str, str]] | None:
    """Translate token-keyed Scenario answers to unambiguous slot identities."""
    result: set[tuple[str, str, str]] = set()
    token_ids = answer["token_ids"]
    choices = answer["particle_choices"]
    slots_by_token: dict[str, list[dict]] = {}
    for slot in scenario_data["particle_slots"]:
        slots_by_token.setdefault(slot["token_id"], []).append(slot)
    for token_id, particle in choices.items():
        if token_id not in token_ids:
            return None
        candidates = [slot for slot in slots_by_token.get(token_id, ())
                      if particle in slot["allowed_particles"]]
        # The legacy answer format stores one particle per token, not one per
        # slot. Multiple candidate slots therefore cannot be guessed safely.
        if len(candidates) != 1:
            return None
        result.add((token_id, candidates[0]["slot_id"], particle))
    if len(result) != len(choices):
        return None
    return frozenset(result)
