"""Character Token Instance model; identity is never the visible grapheme."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass(frozen=True, slots=True)
class CharacterTokenInstance:
    character_instance_id: str
    instance_scope: str
    grapheme: str
    source_blueprint_id: str
    source_item_id: str
    source_role: str = "UNASSIGNED"
    applicable_pattern_ids: tuple[str, ...] = ()
    origin_ref: str | None = None
    provenance: tuple[tuple[str, str], ...] = ()
    review_status: str = "AI_REVIEWED_RESEARCH_ONLY"
    current_location: str = "SOURCE_POOL"
    instance_revision: int = 1

    def __post_init__(self) -> None:
        if not self.character_instance_id or not self.instance_scope:
            raise ValueError("instance ID and scope are required")
        if not self.grapheme:
            raise ValueError("grapheme must not be empty")
        if self.source_role not in {"REQUIRED", "ALTERNATIVE", "DECOY", "UNASSIGNED"}:
            raise ValueError(f"unsupported task-scoped source role: {self.source_role}")
        if self.instance_revision < 1:
            raise ValueError("instance_revision must be >= 1")
        if len(self.grapheme) == 0:
            raise ValueError("grapheme must contain one EGC")

    def with_location(self, location: str) -> "CharacterTokenInstance":
        from dataclasses import replace
        return replace(self, current_location=location, instance_revision=self.instance_revision + 1)
