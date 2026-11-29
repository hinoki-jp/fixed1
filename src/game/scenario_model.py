"""Scenario data contract, independent from the Sentence Engine schema."""
from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Mapping

SCENARIO_SCHEMA_VERSION = 1
EVALUATION_DIMENSIONS = ("grammar", "naturalness", "context", "meaning")
REVIEW_STATUSES = frozenset({"draft", "needs_review", "approved", "rejected"})
EVALUATION_STATUSES = frozenset({"verified", "unverified"})


class ScenarioDataError(ValueError):
    """Raised when a scenario payload does not match the supported contract."""


@dataclass(frozen=True)
class GameScenario:
    """JSON-friendly scenario record. Cross-field references are checked separately."""

    data: dict[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.data, Mapping):
            raise ScenarioDataError("scenario must be a JSON object")
        try:
            copied = json.loads(json.dumps(self.data, ensure_ascii=False, allow_nan=False))
        except (TypeError, ValueError) as exc:
            raise ScenarioDataError("scenario must contain only JSON-compatible values") from exc
        # Older v1 Scenario files may not yet include explicit punctuation
        # metadata. Normalize them to an empty list so reconstruction can warn
        # without guessing punctuation or rejecting otherwise valid data.
        copied.setdefault("punctuation_rules", [])
        _validate_shape(copied)
        object.__setattr__(self, "data", copied)

    @property
    def scenario_id(self) -> str:
        return self.data["identity"]["scenario_id"]

    @property
    def level(self) -> str:
        return self.data["identity"]["jlpt_level"]

    @property
    def category(self) -> str:
        return self.data["identity"]["category"]

    @property
    def title(self) -> str:
        return self.data["identity"]["title"]

    def to_dict(self) -> dict[str, Any]:
        return json.loads(json.dumps(self.data, ensure_ascii=False))

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.data, ensure_ascii=False, indent=indent, allow_nan=False)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "GameScenario":
        return cls(dict(value) if isinstance(value, Mapping) else value)

    @classmethod
    def from_json(cls, value: str) -> "GameScenario":
        if not isinstance(value, str):
            raise ScenarioDataError("JSON input must be text")
        try:
            return cls.from_dict(json.loads(value))
        except json.JSONDecodeError as exc:
            raise ScenarioDataError(f"Invalid JSON: {exc.msg}") from exc


def _validate_shape(d: Any) -> None:
    if not isinstance(d, dict):
        raise ScenarioDataError("scenario must be a JSON object")
    if type(d.get("schema_version")) is not int or d["schema_version"] != SCENARIO_SCHEMA_VERSION:
        raise ScenarioDataError(f"Unsupported scenario schema_version: {d.get('schema_version')!r}")
    required = {"schema_version", "identity", "context", "dialogue", "communicative_intent",
                "vocabulary", "particle_slots", "punctuation_rules", "challenge_blueprint", "guided_blueprint",
                "accepted_answers", "unverified_answers", "evaluation", "evaluation_notes", "feedback",
                "progressive_construction", "review"}
    _keys(d, required, "scenario")
    ident = d["identity"]
    _object(ident, "identity", {"scenario_id", "title", "jlpt_level", "category"})
    _text(ident["scenario_id"], "identity.scenario_id")
    _text(ident["title"], "identity.title")
    if ident["jlpt_level"] not in {"N1", "N2", "N3", "N4", "N5"}:
        raise ScenarioDataError("identity.jlpt_level must be N1, N2, N3, N4, or N5")
    _text(ident["category"], "identity.category")
    _object(d["context"], "context", {"setting", "description", "participants"})
    _text(d["context"]["setting"], "context.setting")
    _text(d["context"]["description"], "context.description")
    _texts(d["context"]["participants"], "context.participants", nonempty=True)
    if not isinstance(d["dialogue"], list) or not d["dialogue"]:
        raise ScenarioDataError("dialogue must be a non-empty array")
    for i, line in enumerate(d["dialogue"]):
        _object(line, f"dialogue[{i}]", {"speaker", "text"})
        _text(line["speaker"], f"dialogue[{i}].speaker")
        _text(line["text"], f"dialogue[{i}].text")
    _object(d["communicative_intent"], "communicative_intent", {"goal", "required_information", "optional_information", "completion_criteria"})
    intent = d["communicative_intent"]
    _text(intent["goal"], "communicative_intent.goal")
    _texts(intent["required_information"], "communicative_intent.required_information", nonempty=True)
    _texts(intent["optional_information"], "communicative_intent.optional_information")
    _texts(intent["completion_criteria"], "communicative_intent.completion_criteria", nonempty=True)
    _objects(d["vocabulary"], "vocabulary", {"token_id", "text", "meaning", "required"}, nonempty=True)
    for i, x in enumerate(d["vocabulary"]):
        for k in ("token_id", "text", "meaning"):
            _text(x[k], f"vocabulary[{i}].{k}")
        if type(x["required"]) is not bool:
            raise ScenarioDataError(f"vocabulary[{i}].required must be boolean")
    _objects(d["particle_slots"], "particle_slots", {"slot_id", "token_id", "allowed_particles", "required"})
    for i, x in enumerate(d["particle_slots"]):
        _text(x["slot_id"], f"particle_slots[{i}].slot_id")
        _text(x["token_id"], f"particle_slots[{i}].token_id")
        _texts(x["allowed_particles"], f"particle_slots[{i}].allowed_particles")
        if type(x["required"]) is not bool: raise ScenarioDataError(f"particle_slots[{i}].required must be boolean")
    _objects(d["punctuation_rules"], "punctuation_rules", {"rule_id", "after_token_id", "text"})
    for i, rule in enumerate(d["punctuation_rules"]):
        _text(rule["rule_id"], f"punctuation_rules[{i}].rule_id")
        _text(rule["after_token_id"], f"punctuation_rules[{i}].after_token_id")
        _text(rule["text"], f"punctuation_rules[{i}].text")
    for key in ("challenge_blueprint", "guided_blueprint"):
        bp = d[key]
        _object(bp, key, {"token_ids", "particle_slot_ids"})
        _texts(bp["token_ids"], f"{key}.token_ids", nonempty=True)
        _texts(bp["particle_slot_ids"], f"{key}.particle_slot_ids")
    answer_fields = {"answer_id", "text", "token_ids", "particle_choices", "evaluation_status", "review_status"}
    _objects(d["accepted_answers"], "accepted_answers", answer_fields, nonempty=True)
    _objects(d["unverified_answers"], "unverified_answers", answer_fields)
    for collection in ("accepted_answers", "unverified_answers"):
        for i, answer in enumerate(d[collection]):
            p = f"{collection}[{i}]"
            _text(answer["answer_id"], p+".answer_id"); _text(answer["text"], p+".text")
            _texts(answer["token_ids"], p+".token_ids", nonempty=True)
            _object(answer["particle_choices"], p+".particle_choices", None)
            if answer["evaluation_status"] not in EVALUATION_STATUSES: raise ScenarioDataError(f"{p}.evaluation_status is invalid")
            if answer["review_status"] not in REVIEW_STATUSES: raise ScenarioDataError(f"{p}.review_status is invalid")
            if collection == "accepted_answers" and (answer["evaluation_status"] != "verified" or answer["review_status"] != "approved"):
                raise ScenarioDataError(f"{p} must be verified and approved; put pending answers in unverified_answers")
            if collection == "unverified_answers" and answer["evaluation_status"] != "unverified":
                raise ScenarioDataError(f"{p}.evaluation_status must be unverified")
    _object(d["evaluation"], "evaluation", set(EVALUATION_DIMENSIONS))
    for dim in EVALUATION_DIMENSIONS:
        _object(d["evaluation"][dim], f"evaluation.{dim}", {"status", "notes"})
        ev = d["evaluation"][dim]
        if ev["status"] not in EVALUATION_STATUSES: raise ScenarioDataError(f"evaluation.{dim}.status is invalid")
        _texts(ev["notes"], f"evaluation.{dim}.notes")
    _texts(d["evaluation_notes"], "evaluation_notes")
    _objects(d["feedback"], "feedback", {"trigger", "message"})
    for i, item in enumerate(d["feedback"]):
        _text(item["trigger"], f"feedback[{i}].trigger"); _text(item["message"], f"feedback[{i}].message")
    pc = d["progressive_construction"]
    _object(pc, "progressive_construction", {"required_information", "optional_information", "completion_criteria", "incomplete_is_incorrect"})
    _texts(pc["required_information"], "progressive_construction.required_information", nonempty=True)
    _texts(pc["optional_information"], "progressive_construction.optional_information")
    _texts(pc["completion_criteria"], "progressive_construction.completion_criteria", nonempty=True)
    if type(pc["incomplete_is_incorrect"]) is not bool or pc["incomplete_is_incorrect"]:
        raise ScenarioDataError("progressive_construction.incomplete_is_incorrect must be false")
    review = d["review"]
    _object(review, "review", {"status", "notes"})
    if review["status"] not in REVIEW_STATUSES: raise ScenarioDataError("review.status is invalid")
    _texts(review["notes"], "review.notes")


def _object(value: Any, path: str, keys: set[str] | None) -> None:
    if not isinstance(value, dict): raise ScenarioDataError(f"{path} must be an object")
    if keys is not None: _keys(value, keys, path)

def _keys(value: dict, keys: set[str], path: str) -> None:
    missing, extra = keys - set(value), set(value) - keys
    if missing: raise ScenarioDataError(f"{path} missing required field(s): {', '.join(sorted(missing))}")
    if extra: raise ScenarioDataError(f"{path} has unknown field(s): {', '.join(sorted(extra))}")

def _text(value: Any, path: str) -> None:
    if not isinstance(value, str) or not value.strip(): raise ScenarioDataError(f"{path} must be a non-empty string")

def _texts(value: Any, path: str, nonempty: bool = False) -> None:
    if not isinstance(value, list) or (nonempty and not value): raise ScenarioDataError(f"{path} must be {'a non-empty' if nonempty else 'an'} array of strings")
    for i, item in enumerate(value): _text(item, f"{path}[{i}]")

def _objects(value: Any, path: str, keys: set[str], nonempty: bool = False) -> None:
    if not isinstance(value, list) or (nonempty and not value): raise ScenarioDataError(f"{path} must be {'a non-empty' if nonempty else 'an'} array")
    for i, item in enumerate(value): _object(item, f"{path}[{i}]", keys)
