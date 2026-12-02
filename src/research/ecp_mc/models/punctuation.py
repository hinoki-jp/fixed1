"""Punctuation is an independently identified entity, not a character token."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True, slots=True)
class PunctuationInstance:
    punctuation_instance_id: str
    mark: str
    source_blueprint_id: str
    applicable_pattern_ids: tuple[str, ...] = ()
    placement_rule: str = "POSITION_CONSTRAINED"
    position: int = 0
    suggested_position: int = 0
    current_location: str = "PUNCTUATION_POOL"
    revision: int = 1
    review_status: str = "AI_REVIEWED_RESEARCH_ONLY"
    provenance_ref: str | None = None
    provenance: tuple[tuple[str, Any], ...] = ()

    def __post_init__(self) -> None:
        if not self.punctuation_instance_id or not self.source_blueprint_id:
            raise ValueError("punctuation ID and source blueprint ID are required")
        if not self.mark:
            raise ValueError("punctuation mark must not be empty")
        if self.placement_rule not in {"REQUIRED", "OPTIONAL", "ALTERNATIVE", "POSITION_CONSTRAINED"}:
            raise ValueError("unsupported punctuation placement rule")
        if self.position < 0 or self.suggested_position < 0 or self.revision < 1:
            raise ValueError("punctuation positions and revision must be non-negative/positive")
        if self.current_location not in {"PUNCTUATION_POOL", "PUNCTUATION_SEQUENCE"}:
            raise ValueError("unknown punctuation location")
