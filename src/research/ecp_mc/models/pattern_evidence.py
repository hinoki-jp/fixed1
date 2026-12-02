"""Human-reviewed Pattern evidence for alternative constructions; no linguistic score promotion."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

PatternReviewStatus = Literal[
    "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
    "AI_REVIEWED_RESEARCH_ONLY",
]


@dataclass(frozen=True, slots=True)
class PatternReviewEvidence:
    pattern_id: str
    source_dialogue_id: str
    source_turn_id: str
    relation: str
    source_segment_ids: tuple[str, ...]
    review_status: PatternReviewStatus
    reviewer_id: str | None = None
    evidence_refs: tuple[str, ...] = ()
    evaluation_status: tuple[tuple[str, str], ...] = (
        ("Grammar", "Unverified"),
        ("Naturalness", "Unverified"),
        ("Context", "Unverified"),
        ("Meaning", "Unverified"),
    )

    def __post_init__(self) -> None:
        if not all((
            self.pattern_id, self.source_dialogue_id,
            self.source_turn_id, self.relation,
        )):
            raise ValueError("Pattern evidence requires exact Pattern, Dialogue, Turn and relation identities")
        if (not isinstance(self.source_segment_ids, tuple) or not self.source_segment_ids
                or any(not isinstance(value, str) or not value for value in self.source_segment_ids)
                or len(self.source_segment_ids) != len(set(self.source_segment_ids))):
            raise ValueError("Pattern evidence requires unique exact source Segment IDs")
        if self.review_status not in {
            "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
            "AI_REVIEWED_RESEARCH_ONLY",
        }:
            raise ValueError("unsupported Pattern review status")
        if self.review_status in {"REVIEWED", "APPROVED"}:
            if not self.reviewer_id or not self.evidence_refs:
                raise ValueError("human-reviewed Pattern evidence requires reviewer identity and evidence")
        if self.reviewer_id is not None and not self.reviewer_id:
            raise ValueError("Pattern reviewer_id must be absent or non-empty")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(value, str) or not value for value in self.evidence_refs
        ):
            raise ValueError("Pattern review evidence references must be immutable non-empty strings")
        expected_dimensions = {"Grammar", "Naturalness", "Context", "Meaning"}
        if (not isinstance(self.evaluation_status, tuple)
                or {name for name, _ in self.evaluation_status} != expected_dimensions
                or len(self.evaluation_status) != 4
                or any(status != "Unverified" for _, status in self.evaluation_status)):
            raise ValueError("Pattern review evidence cannot promote any linguistic evaluation dimension")


@dataclass(frozen=True, slots=True)
class PatternEvidenceResult:
    status: Literal["RECOGNIZED_REVIEWED_ALTERNATIVE", "UNVERIFIED", "MISMATCH"]
    pattern_id: str
    dialogue_id: str
    turn_id: str
    source_segment_ids: tuple[str, ...]
    review_status: str
    reviewer_id: str | None
    evidence_refs: tuple[str, ...]
    evaluation_status: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        if self.status not in {"RECOGNIZED_REVIEWED_ALTERNATIVE", "UNVERIFIED", "MISMATCH"}:
            raise ValueError("unsupported Pattern evidence result status")
        if not all((self.pattern_id, self.dialogue_id, self.turn_id)):
            raise ValueError("Pattern evidence result requires exact identity")
        if not isinstance(self.source_segment_ids, tuple) or not self.source_segment_ids:
            raise ValueError("Pattern evidence result requires source Segment IDs")
        if any(status != "Unverified" for _, status in self.evaluation_status):
            raise ValueError("Pattern evidence result cannot change linguistic evaluation statuses")
