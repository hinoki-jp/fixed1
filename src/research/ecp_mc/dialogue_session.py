"""In-memory Dialogue Session and immutable learner submission history."""
from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass, replace
from .models.dialogue import (
    DialogueTurn, LearnerConfirmationEvent, LearnerSubmission,
)
from .utterance_reconstructor import ReconstructionResult


@dataclass(frozen=True, slots=True)
class DialogueSession:
    session_id: str
    dialogue_id: str
    turns: tuple[DialogueTurn, ...] = ()
    submissions: tuple[LearnerSubmission, ...] = ()
    learner_confirmation_events: tuple[LearnerConfirmationEvent, ...] = ()
    revision: int = 0
    dialogue_revision: str = "r1"
    transient: bool = True

    def __post_init__(self) -> None:
        if not self.session_id or not self.dialogue_id:
            raise ValueError("session_id and dialogue_id are required")
        if not all(isinstance(value, tuple) for value in (
            self.turns, self.submissions, self.learner_confirmation_events
        )):
            raise ValueError("Dialogue Session histories must be immutable tuples")
        if (not self.dialogue_revision or isinstance(self.revision, bool)
                or not isinstance(self.revision, int) or self.revision < 0):
            raise ValueError("dialogue revision is required and session revision must be a non-negative integer")
        if type(self.transient) is not bool or self.transient is not True:
            raise ValueError("ECP-MC 3B Dialogue Session must remain transient")
        turn_ids = [turn.turn_id for turn in self.turns]
        if len(turn_ids) != len(set(turn_ids)):
            raise ValueError("Turn IDs must be unique within a Dialogue Session")
        if [turn.sequence_index for turn in self.turns] != list(range(len(self.turns))):
            raise ValueError("Turn sequence indexes must be contiguous and ordered")
        known_turn_ids: set[str] = set()
        for turn in self.turns:
            references = set(turn.reply_to_turn_ids + turn.depends_on_turn_ids)
            if not references.issubset(known_turn_ids):
                raise ValueError("Turn reply/dependency references must point only to earlier Turns in this Dialogue")
            known_turn_ids.add(turn.turn_id)
        submission_ids = [item.submission_id for item in self.submissions]
        if len(submission_ids) != len(set(submission_ids)):
            raise ValueError("submission IDs must be unique")
        if [item.sequence_index for item in self.submissions] != list(range(len(self.submissions))):
            raise ValueError("submission history sequence indexes must be contiguous")
        confirmation_ids = [item.event_id for item in self.learner_confirmation_events]
        if len(confirmation_ids) != len(set(confirmation_ids)):
            raise ValueError("learner confirmation event IDs must be unique")
        if [item.sequence_index for item in self.learner_confirmation_events] != list(range(len(self.learner_confirmation_events))):
            raise ValueError("learner confirmation event sequence indexes must be contiguous")
        submissions_by_id = {item.submission_id: item for item in self.submissions}
        turns_by_id = {item.turn_id: item for item in self.turns}
        for item in self.submissions:
            if item.session_id != self.session_id or item.dialogue_id != self.dialogue_id:
                raise ValueError("submission belongs to another Dialogue Session")
            if item.turn_id not in turns_by_id:
                raise ValueError("submission references a Turn absent from this Dialogue Session")
            if hashlib.sha256(item.snapshot_json.encode("utf-8")).hexdigest() != item.snapshot_sha256:
                raise ValueError("learner submission snapshot hash mismatch")
            snapshot = json.loads(item.snapshot_json)
            if not isinstance(snapshot, dict):
                raise ValueError("learner submission snapshot must be a canonical JSON object")
            canonical_snapshot = json.dumps(
                snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            )
            if canonical_snapshot != item.snapshot_json:
                raise ValueError("learner submission snapshot must use canonical deterministic JSON")
            turn = turns_by_id[item.turn_id]
            if (snapshot.get("session_id") != self.session_id
                    or snapshot.get("dialogue_id") != self.dialogue_id
                    or snapshot.get("turn_id") != item.turn_id
                    or snapshot.get("speaker_id") != item.speaker_id
                    or snapshot.get("dialogue_revision") != self.dialogue_revision
                    or snapshot.get("turn_revision") != turn.turn_revision
                    or snapshot.get("workspace_revision") != item.workspace_revision
                    or snapshot.get("assembled_utterance") != item.assembled_utterance
                    or tuple(snapshot.get("source_refs", ())) != item.source_refs
                    or snapshot.get("construction_history_ref") != item.construction_history_ref
                    or snapshot.get("construction_status") != "STRUCTURALLY_COMPLETE"
                    or snapshot.get("submission_status") != "SUBMITTED"
                    or turn.speaker_id != item.speaker_id):
                raise ValueError("immutable submission snapshot metadata does not match its history record")
        for event in self.learner_confirmation_events:
            submission = submissions_by_id.get(event.submission_id)
            if submission is None or submission.speaker_id != event.learner_id:
                raise ValueError("learner confirmation must reference the submitting learner's own submission")


def create_dialogue_session(
    session_id: str, dialogue_id: str, dialogue_revision: str = "r1"
) -> DialogueSession:
    return DialogueSession(
        session_id=session_id, dialogue_id=dialogue_id,
        dialogue_revision=dialogue_revision,
    )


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
    reconstruction: ReconstructionResult,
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
    if not isinstance(reconstruction, ReconstructionResult):
        raise TypeError("Dialogue Session accepts only the 3A ReconstructionResult API output")
    data = reconstruction.to_dict()
    if data.get("session_id") != session.session_id or data.get("dialogue_id") != session.dialogue_id:
        raise ValueError("ReconstructionResult belongs to another Dialogue Session")
    turn = next((item for item in session.turns if item.turn_id == data.get("turn_id")), None)
    if turn is None:
        raise ValueError("submitted Turn must already exist in the Dialogue Session")
    if turn.speaker_id != data.get("speaker_id"):
        raise ValueError("Reconstruction speaker does not match the explicit Turn speaker")
    if turn.addressee_id != data.get("addressee_id"):
        raise ValueError("Reconstruction addressee does not match the explicit Turn addressee")
    if data.get("dialogue_revision") != session.dialogue_revision:
        raise ValueError("Reconstruction Dialogue revision does not match the Session revision")
    if data.get("turn_revision") != turn.turn_revision:
        raise ValueError("Reconstruction Turn revision does not match the explicit Turn revision")
    if data.get("construction_status") != "STRUCTURALLY_COMPLETE":
        raise ValueError("only a structurally complete Composition Core revision can enter submission history")
    if data.get("submission_status") != "SUBMITTED":
        raise ValueError("Dialogue Session records SUBMITTED revisions; learner confirmation is a separate 3B event")
    assembled_utterance = data.get("assembled_utterance")
    if not isinstance(assembled_utterance, str) or "".join(segment.text for segment in turn.segments) != assembled_utterance:
        raise ValueError("explicit Turn Segments must reconstruct the submitted utterance exactly")
    workspace_revision = data.get("workspace_revision")
    if isinstance(workspace_revision, bool) or not isinstance(workspace_revision, int) or workspace_revision < 0:
        raise ValueError("Reconstruction workspace_revision must be a non-negative integer")
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    snapshot_sha256 = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    source_refs = data.get("source_refs", ())
    if not isinstance(source_refs, (list, tuple)) or any(not isinstance(ref, str) for ref in source_refs):
        raise ValueError("Reconstruction source_refs must be a sequence of strings")
    submission = LearnerSubmission(
        submission_id=submission_id,
        session_id=session.session_id,
        dialogue_id=session.dialogue_id,
        turn_id=turn.turn_id,
        speaker_id=turn.speaker_id,
        sequence_index=len(session.submissions),
        workspace_revision=workspace_revision,
        snapshot_json=canonical,
        snapshot_sha256=snapshot_sha256,
        assembled_utterance=assembled_utterance,
        source_refs=tuple(source_refs),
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
    submission = next((item for item in session.submissions if item.submission_id == submission_id), None)
    if submission is None:
        raise ValueError("cannot confirm an unknown learner submission")
    if learner_id != submission.speaker_id:
        raise PermissionError("only the submitting learner may confirm their submission")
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
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int):
        raise ValueError("expected Dialogue Session revision must be an integer")
    if expected_revision != session.revision:
        raise ValueError(
            f"stale Dialogue Session revision: expected {expected_revision}, current {session.revision}"
        )
