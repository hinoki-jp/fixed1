"""Transient dialogue and immutable learner-submission records for ECP-MC 3B."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class DialogueSegment:
    segment_id: str
    sequence_index: int
    text: str
    communicative_function: str | None = None
    source_refs: tuple[str, ...] = ()
    review_status: str = "AI_REVIEWED_RESEARCH_ONLY"

    def __post_init__(self) -> None:
        if not self.segment_id or not self.text:
            raise ValueError("segment_id and text are required")
        if not isinstance(self.source_refs, tuple):
            raise ValueError("Segment source_refs must be an immutable tuple")
        if isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int) or self.sequence_index < 0:
            raise ValueError("segment sequence_index must be a non-negative integer")


@dataclass(frozen=True, slots=True)
class DialogueTurn:
    """One communicative contribution by exactly one speaker; segments are explicit."""
    turn_id: str
    sequence_index: int
    speaker_id: str
    addressee_id: str | None
    segments: tuple[DialogueSegment, ...]
    turn_revision: str = "r1"
    source_refs: tuple[str, ...] = ()
    provenance: tuple[tuple[str, Any], ...] = ()

    def __post_init__(self) -> None:
        if not self.turn_id or not self.speaker_id or not self.turn_revision:
            raise ValueError("turn, speaker and revision IDs are required")
        if isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int) or self.sequence_index < 0:
            raise ValueError("turn sequence_index must be a non-negative integer")
        if not isinstance(self.segments, tuple) or not isinstance(self.source_refs, tuple) or not isinstance(self.provenance, tuple):
            raise ValueError("Turn Segments, source references and provenance must be immutable tuples")
        if not self.segments:
            raise ValueError("a Turn requires at least one explicit Segment")
        ids = [segment.segment_id for segment in self.segments]
        if len(ids) != len(set(ids)):
            raise ValueError("Segment IDs must be unique within a Turn")
        indexes = [segment.sequence_index for segment in self.segments]
        if indexes != sorted(indexes) or len(indexes) != len(set(indexes)):
            raise ValueError("Segments must be in explicit, unique sequence order")


@dataclass(frozen=True, slots=True)
class LearnerSubmission:
    """Immutable canonical snapshot of one submitted Composition Core revision."""
    submission_id: str
    session_id: str
    dialogue_id: str
    turn_id: str
    speaker_id: str
    sequence_index: int
    workspace_revision: int
    snapshot_json: str
    snapshot_sha256: str
    assembled_utterance: str
    source_refs: tuple[str, ...] = ()
    construction_history_ref: str | None = None
    review_status: str = "AI_REVIEWED_RESEARCH_ONLY"

    def __post_init__(self) -> None:
        required = (self.submission_id, self.session_id, self.dialogue_id,
                    self.turn_id, self.speaker_id, self.snapshot_json)
        if any(not value for value in required) or not self.snapshot_sha256:
            raise ValueError("submission identity, immutable snapshot and snapshot hash are required")
        if (isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int)
                or isinstance(self.workspace_revision, bool) or not isinstance(self.workspace_revision, int)
                or self.sequence_index < 0 or self.workspace_revision < 0):
            raise ValueError("submission sequence and workspace revision must be non-negative integers")
        if not isinstance(self.source_refs, tuple):
            raise ValueError("submission source_refs must be an immutable tuple")


@dataclass(frozen=True, slots=True)
class LearnerConfirmationEvent:
    event_id: str
    submission_id: str
    learner_id: str
    sequence_index: int
    evidence_refs: tuple[str, ...] = ()
    note: str | None = None

    def __post_init__(self) -> None:
        if not self.event_id or not self.submission_id or not self.learner_id:
            raise ValueError("learner confirmation event identity is required")
        if isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int) or self.sequence_index < 0:
            raise ValueError("confirmation sequence_index must be a non-negative integer")
        if not isinstance(self.evidence_refs, tuple):
            raise ValueError("confirmation evidence_refs must be an immutable tuple")
