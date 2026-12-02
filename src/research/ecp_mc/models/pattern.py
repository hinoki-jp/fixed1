"""Pattern metadata; labels never imply source roles or linguistic approval."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class UtteranceSegmentRecord:
    segment_id: str
    sequence_index: int
    source_text: str
    ordered_element_ids: tuple[str, ...]
    reconstructed_text: str
    communicative_function: str | None = None
    review_status: str | None = None
    ai_review_status: str | None = None
    human_review_status: str | None = None


@dataclass(frozen=True, slots=True)
class CompositionPattern:
    pattern_id: str
    label: str
    character_item_ids: tuple[str, ...]
    punctuation_item_ids: tuple[str, ...] = ()
    review_status: str = "AI_REVIEWED_RESEARCH_ONLY"
    source_dialogue_id: str | None = None
    source_turn_id: str | None = None
    relation: str | None = None
    source_utterance: str | None = None
    ordered_element_ids: tuple[str, ...] = ()
    segment_records: tuple[UtteranceSegmentRecord, ...] = ()
    evaluation_status: tuple[tuple[str, str], ...] = (
        ("Grammar", "Unverified"),
        ("Naturalness", "Unverified"),
        ("Context", "Unverified"),
        ("Meaning", "Unverified"),
    )

    def __post_init__(self) -> None:
        if not self.pattern_id:
            raise ValueError("pattern_id is required")
        if len({name for name, _ in self.evaluation_status}) != len(self.evaluation_status):
            raise ValueError("evaluation dimensions must be unique")
        expected = {"Grammar", "Naturalness", "Context", "Meaning"}
        if {name for name, _ in self.evaluation_status} != expected:
            raise ValueError("all four evaluation dimensions must be represented")
