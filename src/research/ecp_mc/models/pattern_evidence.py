"""Human-reviewed Pattern evidence for alternative constructions; no linguistic score promotion."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

PatternReviewStatus = Literal[
    "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
    "AI_REVIEWED_RESEARCH_ONLY",
]
PATTERN_REVIEW_STATUSES = {
    "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
    "AI_REVIEWED_RESEARCH_ONLY",
}
LINGUISTIC_DIMENSIONS = {"Grammar", "Naturalness", "Context", "Meaning"}
UNVERIFIED_DIMENSIONS = (
    ("Grammar", "Unverified"),
    ("Naturalness", "Unverified"),
    ("Context", "Unverified"),
    ("Meaning", "Unverified"),
)


def _validate_evaluation_status(value: tuple[tuple[str, str], ...]) -> None:
    if not isinstance(value, tuple) or len(value) != 4:
        raise ValueError("Pattern evidence must preserve exactly four evaluation dimensions")
    if any(
        not isinstance(pair, tuple) or len(pair) != 2
        or not isinstance(pair[0], str) or not isinstance(pair[1], str)
        for pair in value
    ):
        raise ValueError("Pattern evaluation statuses must be immutable dimension/status pairs")
    if {name for name, _ in value} != LINGUISTIC_DIMENSIONS:
        raise ValueError("Pattern evidence must include Grammar, Naturalness, Context and Meaning exactly once")
    if any(status != "Unverified" for _, status in value):
        raise ValueError("Pattern evidence cannot promote any linguistic evaluation dimension")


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
    evaluation_status: tuple[tuple[str, str], ...] = UNVERIFIED_DIMENSIONS

    def __post_init__(self) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in (
            self.pattern_id, self.source_dialogue_id,
            self.source_turn_id, self.relation,
        )):
            raise ValueError("Pattern evidence requires exact Pattern, Dialogue, Turn and relation identities")
        if (not isinstance(self.source_segment_ids, tuple) or not self.source_segment_ids
                or any(not isinstance(value, str) or not value.strip() for value in self.source_segment_ids)
                or len(self.source_segment_ids) != len(set(self.source_segment_ids))):
            raise ValueError("Pattern evidence requires unique exact source Segment IDs")
        if self.review_status not in PATTERN_REVIEW_STATUSES:
            raise ValueError("unsupported Pattern review status")
        if self.review_status in {"REVIEWED", "APPROVED"}:
            if not self.reviewer_id or not self.evidence_refs:
                raise ValueError("human-reviewed Pattern evidence requires reviewer identity and evidence")
        if self.reviewer_id is not None and (
            not isinstance(self.reviewer_id, str) or not self.reviewer_id.strip()
        ):
            raise ValueError("Pattern reviewer_id must be absent or non-empty")
        if (not isinstance(self.evidence_refs, tuple)
                or any(not isinstance(value, str) or not value.strip() for value in self.evidence_refs)):
            raise ValueError("Pattern review evidence references must be immutable non-empty strings")
        _validate_evaluation_status(self.evaluation_status)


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
    evaluation_status: tuple[tuple[str, str], ...] = UNVERIFIED_DIMENSIONS

    def __post_init__(self) -> None:
        if self.status not in {"RECOGNIZED_REVIEWED_ALTERNATIVE", "UNVERIFIED", "MISMATCH"}:
            raise ValueError("unsupported Pattern evidence result status")
        if any(not isinstance(value, str) or not value.strip() for value in (
            self.pattern_id, self.dialogue_id, self.turn_id,
        )):
            raise ValueError("Pattern evidence result requires exact identity")
        if (not isinstance(self.source_segment_ids, tuple) or not self.source_segment_ids
                or any(not isinstance(value, str) or not value.strip() for value in self.source_segment_ids)
                or len(self.source_segment_ids) != len(set(self.source_segment_ids))):
            raise ValueError("Pattern evidence result requires unique source Segment IDs")
        if self.review_status not in PATTERN_REVIEW_STATUSES:
            raise ValueError("Pattern evidence result requires a supported review status")
        if self.status == "RECOGNIZED_REVIEWED_ALTERNATIVE" and (
            self.review_status not in {"REVIEWED", "APPROVED"}
            or not self.reviewer_id
            or not self.evidence_refs
        ):
            raise ValueError("only a human-reviewed Pattern with reviewer evidence can be recognized as a reviewed alternative")
        if self.reviewer_id is not None and (
            not isinstance(self.reviewer_id, str) or not self.reviewer_id.strip()
        ):
            raise ValueError("Pattern result reviewer_id must be absent or non-empty")
        if (not isinstance(self.evidence_refs, tuple)
                or any(not isinstance(value, str) or not value.strip() for value in self.evidence_refs)):
            raise ValueError("Pattern result evidence references must be immutable non-empty strings")
        _validate_evaluation_status(self.evaluation_status)
