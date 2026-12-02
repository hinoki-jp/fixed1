"""Input blueprint models; this is not a production SentenceData schema."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True, slots=True)
class TurnBlueprint:
    blueprint_id: str
    fixture_revision: str
    session_id: str
    dialogue_id: str
    turn_id: str
    speaker_id: str
    addressee_id: str | None
    character_items: tuple[dict[str, Any], ...]
    punctuation_items: tuple[dict[str, Any], ...] = ()
    patterns: tuple[dict[str, Any], ...] = ()
    source_status: str = "APPROVED_FOR_RESEARCH_ONLY"
    review_status: str = "AI_REVIEWED_RESEARCH_ONLY"
    scenario_id: str | None = None
    dialogue_revision: str = "r1"
    turn_revision: str = "r1"
    selected_pattern_id: str | None = None
    source_refs: tuple[str, ...] = ()
    construction_history_ref: str | None = None

    def __post_init__(self) -> None:
        required = (self.blueprint_id, self.fixture_revision, self.session_id,
                    self.dialogue_id, self.turn_id, self.speaker_id,
                    self.dialogue_revision, self.turn_revision)
        if any(not value for value in required):
            raise ValueError("blueprint, revisions, session, dialogue, turn and speaker IDs are required")
        if self.source_status != "APPROVED_FOR_RESEARCH_ONLY":
            raise ValueError("only research-approved fixture blueprints may be loaded")
