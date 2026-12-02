"""In-memory Dialogue Session and immutable learner submission history."""
from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass, field, replace
from typing import Any

from .dependency_tracker import (
    DependencyState, add_dependency, add_dependency_node,
    invalidate_dependents, resolve_stale_node,
)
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
    turn_revision_history: tuple[DialogueTurn, ...] = ()
    turn_dependency_state: DependencyState = field(default_factory=DependencyState)
    revision: int = 0
    dialogue_revision: str = "r1"
    transient: bool = True

    def __post_init__(self) -> None:
        if not self.session_id or not self.dialogue_id:
            raise ValueError("session_id and dialogue_id are required")
        if not all(isinstance(value, tuple) for value in (
            self.turns, self.submissions, self.learner_confirmation_events,
            self.turn_revision_history,
        )):
            raise ValueError("Dialogue Session histories must be immutable tuples")
        if not isinstance(self.turn_dependency_state, DependencyState):
            raise ValueError("Dialogue Session requires an explicit immutable Turn Dependency State")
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
        current_turn_revisions = {
            (turn.turn_id, turn.turn_revision) for turn in self.turns
        }
        historical_turn_revisions = [
            (turn.turn_id, turn.turn_revision) for turn in self.turn_revision_history
        ]
        if (any(turn.turn_id not in set(turn_ids) for turn in self.turn_revision_history)
                or len(historical_turn_revisions) != len(set(historical_turn_revisions))
                or set(historical_turn_revisions) & current_turn_revisions):
            raise ValueError("Turn revision history must preserve unique prior revisions for current Dialogue Turns")
        dependency_nodes = {item.node_id for item in self.turn_dependency_state.statuses}
        if dependency_nodes != set(turn_ids):
            raise ValueError("Turn Dependency State must contain exactly the Dialogue's current Turn IDs")
        expected_edges = {
            (source_id, turn.turn_id)
            for turn in self.turns for source_id in turn.depends_on_turn_ids
        }
        actual_edges = {
            (edge.source_id, edge.dependent_id)
            for edge in self.turn_dependency_state.edges
        }
        if actual_edges != expected_edges:
            raise ValueError("Turn Dependency State edges must match explicit depends_on_turn_ids only")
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
            known_turn_revisions = {turn.turn_revision} | {
                value.turn_revision for value in self.turn_revision_history
                if value.turn_id == item.turn_id
            }
            if item.turn_revision not in known_turn_revisions:
                raise ValueError("submission references a Turn revision absent from immutable revision history")
            if (snapshot.get("session_id") != self.session_id
                    or snapshot.get("dialogue_id") != self.dialogue_id
                    or snapshot.get("turn_id") != item.turn_id
                    or snapshot.get("speaker_id") != item.speaker_id
                    or snapshot.get("dialogue_revision") != self.dialogue_revision
                    or snapshot.get("turn_revision") != item.turn_revision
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
    dependency_state = add_dependency_node(
        session.turn_dependency_state, turn.turn_id,
        expected_revision=session.turn_dependency_state.revision,
    )
    for source_turn_id in turn.depends_on_turn_ids:
        dependency_state = add_dependency(
            dependency_state, source_turn_id, turn.turn_id,
            expected_revision=dependency_state.revision,
        )
    return replace(
        session, turns=session.turns + (turn,),
        turn_dependency_state=dependency_state,
        revision=session.revision + 1,
    )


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
    dependency_status = next(
        item.status for item in session.turn_dependency_state.statuses
        if item.node_id == turn.turn_id
    )
    if dependency_status != "FRESH":
        raise ValueError("stale Turn cannot receive a new submission before dependency review")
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
        turn_revision=turn.turn_revision,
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




def revise_dialogue_turn(
    session: DialogueSession,
    revised_turn: DialogueTurn,
    *,
    expected_revision: int,
    impact_known: bool = True,
) -> DialogueSession:
    """Replace one Turn revision and atomically invalidate only declared dependent Turns."""
    _check_revision(session, expected_revision)
    if not isinstance(revised_turn, DialogueTurn):
        raise TypeError("revised_turn must be an explicit DialogueTurn")
    prior = next((item for item in session.turns if item.turn_id == revised_turn.turn_id), None)
    if prior is None:
        raise ValueError("revised Turn must already exist in this Dialogue Session")
    if (
        revised_turn.sequence_index != prior.sequence_index
        or revised_turn.speaker_id != prior.speaker_id
        or revised_turn.addressee_id != prior.addressee_id
        or revised_turn.reply_to_turn_ids != prior.reply_to_turn_ids
        or revised_turn.depends_on_turn_ids != prior.depends_on_turn_ids
    ):
        raise ValueError("Turn revision must preserve sequence, participants and dependency topology")
    if revised_turn.turn_revision == prior.turn_revision:
        raise ValueError("revised Turn must use a new explicit revision ID")
    if any(
        item.turn_id == revised_turn.turn_id
        and item.turn_revision == revised_turn.turn_revision
        for item in session.turn_revision_history
    ):
        raise ValueError("Turn revision ID already exists in immutable revision history")
    current_status = next(
        item.status for item in session.turn_dependency_state.statuses
        if item.node_id == prior.turn_id
    )
    if current_status != "FRESH":
        raise ValueError("stale Turn must be reviewed before it can be revised again")
    updated_dependencies = invalidate_dependents(
        session.turn_dependency_state,
        (prior.turn_id,),
        expected_revision=session.turn_dependency_state.revision,
        impact_known=impact_known,
    )
    updated_turns = tuple(
        revised_turn if item.turn_id == prior.turn_id else item
        for item in session.turns
    )
    return replace(
        session,
        turns=updated_turns,
        turn_revision_history=session.turn_revision_history + (prior,),
        turn_dependency_state=updated_dependencies,
        revision=session.revision + 1,
    )


def resolve_dialogue_turn_dependency_review(
    session: DialogueSession,
    turn_id: str,
    *,
    expected_revision: int,
    reviewer_id: str,
    evidence_refs: tuple[str, ...],
) -> DialogueSession:
    """Human review restores a stale Turn's dependency status; history remains intact."""
    _check_revision(session, expected_revision)
    if not any(turn.turn_id == turn_id for turn in session.turns):
        raise ValueError("Turn is not present in this Dialogue Session")
    updated_dependencies = resolve_stale_node(
        session.turn_dependency_state,
        turn_id,
        expected_revision=session.turn_dependency_state.revision,
        reviewer_id=reviewer_id,
        evidence_refs=evidence_refs,
    )
    return replace(
        session,
        turn_dependency_state=updated_dependencies,
        revision=session.revision + 1,
    )


def dialogue_turn_dependency_status(session: DialogueSession, turn_id: str) -> str:
    status = next(
        (item.status for item in session.turn_dependency_state.statuses
         if item.node_id == turn_id),
        None,
    )
    if status is None:
        raise ValueError("Turn is not present in this Dialogue Session")
    return status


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
    current_turn = next(
        turn for turn in session.turns if turn.turn_id == submission.turn_id
    )
    if submission.turn_revision != current_turn.turn_revision:
        raise ValueError("cannot confirm a submission for a superseded Turn revision")
    current_dependency_status = next(
        item.status for item in session.turn_dependency_state.statuses
        if item.node_id == submission.turn_id
    )
    if current_dependency_status != "FRESH":
        raise ValueError("cannot confirm a submission for a stale Turn before dependency review")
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
