"""Load explicit research fixture blueprints without inferring roles or boundaries."""
from __future__ import annotations
import json
from pathlib import Path
from .models.turn import TurnBlueprint

def load_blueprint(path: str | Path) -> TurnBlueprint:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("fixture root must be an object")
    return blueprint_from_dict(raw)

def blueprint_from_dict(raw: dict) -> TurnBlueprint:
    allowed = {
        "blueprint_id", "fixture_revision", "session_id", "dialogue_id", "turn_id",
        "speaker_id", "addressee_id", "character_items", "punctuation_items",
        "patterns", "source_status", "review_status", "scenario_id",
        "dialogue_revision", "turn_revision", "selected_pattern_id",
        "source_refs", "construction_history_ref",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown top-level fixture fields: {sorted(unknown)}")
    for field in ("character_items", "punctuation_items", "patterns", "source_refs"):
        if field in raw and not isinstance(raw[field], list):
            raise ValueError(f"{field} must be a list")
    return TurnBlueprint(
        blueprint_id=raw["blueprint_id"], fixture_revision=raw["fixture_revision"],
        session_id=raw["session_id"], dialogue_id=raw["dialogue_id"],
        turn_id=raw["turn_id"], speaker_id=raw["speaker_id"],
        addressee_id=raw.get("addressee_id"),
        character_items=tuple(raw.get("character_items", ())),
        punctuation_items=tuple(raw.get("punctuation_items", ())),
        patterns=tuple(raw.get("patterns", ())),
        source_status=raw.get("source_status", "APPROVED_FOR_RESEARCH_ONLY"),
        review_status=raw.get("review_status", "AI_REVIEWED_RESEARCH_ONLY"),
        scenario_id=raw.get("scenario_id"),
        dialogue_revision=raw.get("dialogue_revision", "r1"),
        turn_revision=raw.get("turn_revision", "r1"),
        selected_pattern_id=raw.get("selected_pattern_id"),
        source_refs=tuple(raw.get("source_refs", ())),
        construction_history_ref=raw.get("construction_history_ref"))
