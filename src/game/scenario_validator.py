"""Cross-reference and readiness checks for game scenarios."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from src.game.scenario_model import EVALUATION_DIMENSIONS, GameScenario, ScenarioDataError


@dataclass(frozen=True)
class ScenarioValidationResult:
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    scenario: GameScenario | None = None

    @property
    def is_valid(self) -> bool:
        return not self.errors

    @property
    def is_ready(self) -> bool:
        return self.is_valid and not self.warnings


class ScenarioValidator:
    def validate(self, value: GameScenario | dict[str, Any]) -> ScenarioValidationResult:
        try:
            scenario = value if isinstance(value, GameScenario) else GameScenario.from_dict(value)
        except (ScenarioDataError, TypeError, ValueError) as exc:
            return ScenarioValidationResult(errors=(str(exc),))
        d = scenario.data
        errors: list[str] = []
        warnings: list[str] = []
        _unique([x["token_id"] for x in d["vocabulary"]], "token_id", errors)
        _unique([x["slot_id"] for x in d["particle_slots"]], "particle slot id", errors)
        _unique([x["rule_id"] for x in d["punctuation_rules"]], "punctuation rule id", errors)
        _unique([x["answer_id"] for key in ("accepted_answers", "unverified_answers") for x in d[key]], "answer id", errors)
        token_ids = {x["token_id"] for x in d["vocabulary"]}
        slot_ids = {x["slot_id"] for x in d["particle_slots"]}
        slot_map = {x["slot_id"]: x for x in d["particle_slots"]}
        for i, rule in enumerate(d["punctuation_rules"]):
            if rule["after_token_id"] not in token_ids:
                errors.append(f"punctuation_rules[{i}] references unknown token {rule['after_token_id']!r}")
        for i, slot in enumerate(d["particle_slots"]):
            if slot["token_id"] not in token_ids:
                errors.append(f"particle_slots[{i}] references unknown token {slot['token_id']!r}")
        for key in ("challenge_blueprint", "guided_blueprint"):
            bp = d[key]
            _check_refs(bp["token_ids"], token_ids, key+".token_ids", errors)
            _check_refs(bp["particle_slot_ids"], slot_ids, key+".particle_slot_ids", errors)
        required_tokens = {x["token_id"] for x in d["vocabulary"] if x["required"]}
        for key in ("challenge_blueprint", "guided_blueprint"):
            missing = required_tokens - set(d[key]["token_ids"])
            if missing: errors.append(f"{key} omits required token(s): {', '.join(sorted(missing))}")
        for i, answer in enumerate(d["accepted_answers"]):
            p = f"accepted_answers[{i}]"
            _check_refs(answer["token_ids"], token_ids, p+".token_ids", errors)
            for token_id, particle in answer["particle_choices"].items():
                matching = [s for s in d["particle_slots"] if s["token_id"] == token_id]
                if not matching:
                    errors.append(f"{p}.particle_choices references token {token_id!r} without a particle slot")
                elif not any(particle in s["allowed_particles"] for s in matching):
                    errors.append(f"{p}.particle_choices has unsupported particle {particle!r} for {token_id!r}")
            for slot in d["particle_slots"]:
                if slot["required"] and slot["token_id"] in answer["token_ids"]:
                    if slot["token_id"] not in answer["particle_choices"]:
                        errors.append(f"{p} is missing required particle choice for {slot['token_id']!r}")
            if answer["evaluation_status"] == "verified" and answer["review_status"] != "approved":
                errors.append(f"{p}: verified answers must have approved review_status")
            if answer["evaluation_status"] == "unverified":
                warnings.append(f"{p} is unverified and is not an accepted answer yet")
        for i, answer in enumerate(d["unverified_answers"]):
            p = f"unverified_answers[{i}]"
            _check_refs(answer["token_ids"], token_ids, p+".token_ids", errors)
            for token_id, particle in answer["particle_choices"].items():
                matching = [s for s in d["particle_slots"] if s["token_id"] == token_id]
                if not matching:
                    errors.append(f"{p}.particle_choices references token {token_id!r} without a particle slot")
                elif not any(particle in s["allowed_particles"] for s in matching):
                    errors.append(f"{p}.particle_choices has unsupported particle {particle!r} for {token_id!r}")
            warnings.append(f"{p} is unverified and awaits review")
        for dim in EVALUATION_DIMENSIONS:
            if d["evaluation"][dim]["status"] == "unverified":
                warnings.append(f"evaluation dimension {dim!r} is unverified")
        if d["review"]["status"] != "approved":
            warnings.append(f"scenario review status is {d['review']['status']!r}")
        for i, answer in enumerate(d["accepted_answers"]):
            if answer["review_status"] != "approved":
                warnings.append(f"accepted_answers[{i}] review status is {answer['review_status']!r}")
        if len(d["accepted_answers"]) < 2:
            errors.append("scenario must have at least two accepted answers")
        if d["progressive_construction"]["required_information"] != d["communicative_intent"]["required_information"]:
            errors.append("progressive_construction required_information must match communicative_intent")
        if d["progressive_construction"]["completion_criteria"] != d["communicative_intent"]["completion_criteria"]:
            errors.append("progressive_construction completion_criteria must match communicative_intent")
        return ScenarioValidationResult(tuple(errors), tuple(warnings), scenario if not errors else None)

    def validate_many(self, values: Iterable[GameScenario | dict[str, Any]]) -> tuple[ScenarioValidationResult, ...]:
        return tuple(self.validate(value) for value in values)


def _unique(items: list[str], label: str, errors: list[str]) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for item in items:
        if item in seen: duplicates.add(item)
        seen.add(item)
    for item in sorted(duplicates): errors.append(f"duplicate {label}: {item!r}")

def _check_refs(refs: list[str], known: set[str], path: str, errors: list[str]) -> None:
    for ref in refs:
        if ref not in known: errors.append(f"{path} references unknown id {ref!r}")
