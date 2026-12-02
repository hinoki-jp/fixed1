"""In-memory Dialogue Session and immutable learner submission history."""
from __future__ import annotations

import json
from dataclasses import dataclass, replace
from typing import Any

from .models.dialogue import (
    DialogueTurn, LearnerConfirmationEvent, LearnerSubmission,
)


@dataclass(frozen=True, slots=True)
class DialogueSession:
    session_id: str
    dialogue_id: str
    turns: tuple[DialogueTurn, ...] = ()
    submissions: tuple[LearnerSubmission, ...] = ()
    learner_confirmation_events: tuple[LearnerConfirmationEvent, ...] = ()
    revision: int = 0
    transient: bool = True

    def __post_init__(self) -> None:
        if not self.session_id or not self.dialogue_id:
            raise ValueError("session_id and dialogue_id are required")
        if not self.transient:
            raise ValueError("ECP-MC 3B Dialogue Session must remain transient")
        turn_ids = [turn.turn_id for turn in self.turns]
        if len(turn_ids) != len(set(turn_ids)):
            raise ValueError("Turn IDs must be unique within a Dialogue Session")
        if [turn.sequence_index for turn in self.turns] != list(range(len(self.turns))):
            raise ValueError("Turn sequence indexes must be contiguous and ordered")
        submission_ids = [item.submission_id for item in self.submissions]
        if len(submission_ids) != len(set(submission_ids)):
            raise ValueError("submission IDs must be unique")
        if [item.sequence_index for item in self.submissions] != list(range(len(self.submissions))):
            raise ValueError("submission history sequence indexes must be contiguous")
        confirmation_ids = [item.event_id for item in self.learner_confirmation_events]
        if len(confirmation_ids) != len(set(confirmation_ids)):
            raise ValueError("learner confirmation event IDs must be unique")


def create_dialogue_session(session_id: str, dialogue_id: str) -> DialogueSession:
    return DialogueSession(session_id=session_id, dialogue_id=dialogue_id)


def append_turn(
    session: DialogueSession, turn: DialogueTurn, *, expected_revision: int
) -> DialogueSession:
    _check_revision(session, expected_revision)
    if any(existing.turn_id == turn.turn_id for existing in session.turns):
        raise ValueError(f"duplicate Turn ID: {turn.turn_id}")
    if turn.sequence_index != len(session.turns):
        raise ValueError("new Turn sequence_index must equal the next Dialogue position")
    return replace(session, turns=session.turns + (turn,), revision=session.revision + 1)


def record_submission(
    session: DialogueSession,
    reconstruction: Any,
    *,
    submission_id: str,
    expected_revision: int,
) -> DialogueSession:
    """Append a canonical immutable copy of a submitted 3A ReconstructionResult."""
    _check_revision(session, expected_revision)
    if not submission_id:
        raise ValueError("submission_id is required")
    if any(item.submission_id == submission_id for item in session.submissions):
        raise ValueError(f"duplicate submission ID: {submission_id}")
    data = reconstruction.to_dict()
    if data.get("session_id") != session.session_id or data.get("dialogue_id") != session.dialogue_id:
        raise ValueError("ReconstructionResult belongs to another Dialogue Session")
    turn = next((item for item in session.turns if item.turn_id == data.get("turn_id")), None)
    if turn is None:
        raise ValueError("submitted Turn must already exist in the Dialogue Session")
    if turn.speaker_id != data.get("speaker_id"):
        raise ValueError("Reconstruction speaker does not match the explicit Turn speaker")
    if data.get("submission_status") not in {"SUBMITTED", "LEARNER_CONFIRMED"}:
        raise ValueError("only an explicitly submitted Composition Core revision can enter submission history")
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    submission = LearnerSubmission(
        submission_id=submission_id,
        session_id=session.session_id,
        dialogue_id=session.dialogue_id,
        turn_id=turn.turn_id,
        speaker_id=turn.speaker_id,
        sequence_index=len(session.submissions),
        workspace_revision=int(data["workspace_revision"]),
        snapshot_json=canonical,
        assembled_utterance=str(data["assembled_utterance"]),
        source_refs=tuple(data.get("source_refs", ())),
        construction_history_ref=data.get("construction_history_ref"),
    )
    return replace(
        session, submissions=session.submissions + (submission,),
        revision=session.revision + 1,
    )


def confirm_submission(
    session: DialogueSession,
    *,
    event_id: str,
    submission_id: str,
    learner_id: str,
    expected_revision: int,
    evidence_refs: tuple[str, ...] = (),
    note: str | None = None,
) -> DialogueSession:
    """Record learner confirmation only; never changes Context Item status or evaluation."""
    _check_revision(session, expected_revision)
    if not any(item.submission_id == submission_id for item in session.submissions):
        raise ValueError("cannot confirm an unknown learner submission")
    if any(item.event_id == event_id for item in session.learner_confirmation_events):
        raise ValueError(f"duplicate learner confirmation event ID: {event_id}")
    event = LearnerConfirmationEvent(
        event_id=event_id, submission_id=submission_id, learner_id=learner_id,
        sequence_index=len(session.learner_confirmation_events),
        evidence_refs=tuple(evidence_refs), note=note,
    )
    return replace(
        session,
        learner_confirmation_events=session.learner_confirmation_events + (event,),
        revision=session.revision + 1,
    )


def submission_snapshot(submission: LearnerSubmission) -> dict[str, Any]:
    """Return a fresh decoded copy; callers cannot mutate the retained snapshot."""
    return json.loads(submission.snapshot_json)


def _check_revision(session: DialogueSession, expected_revision: int) -> None:
    if expected_revision != session.revision:
        raise ValueError(
            f"stale Dialogue Session revision: expected {expected_revision}, current {session.revision}"
        )
