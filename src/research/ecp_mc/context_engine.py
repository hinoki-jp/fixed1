"""Deterministic event-derived Context Engine; all state is transient and immutable."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, replace

from .models.context import (
    ContextDelta, ContextItem, ContextSnapshot, ContextStatusEvent,
    ContextPolicy, ParticipantKnowledge,
)


@dataclass(frozen=True, slots=True)
class ContextInvalidationRecord:
    revision: int
    changed_item_ids: tuple[str, ...]
    stale_item_ids: tuple[str, ...]
    review_required_item_ids: tuple[str, ...]
    impact_known: bool
    prior_item_statuses: tuple[tuple[str, str, str, int], ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("Context invalidation revision must be a positive integer")
        if not all(isinstance(value, tuple) for value in (
            self.changed_item_ids, self.stale_item_ids,
            self.review_required_item_ids, self.prior_item_statuses
        )):
            raise ValueError("Context invalidation history collections must be immutable tuples")
        all_ids = self.changed_item_ids + self.stale_item_ids + self.review_required_item_ids
        if any(not isinstance(value, str) or not value for value in all_ids):
            raise ValueError("Context invalidation IDs must be non-empty strings")
        if any(len(values) != len(set(values)) for values in (
            self.changed_item_ids, self.stale_item_ids, self.review_required_item_ids
        )):
            raise ValueError("Context invalidation IDs must be unique within each role")
        if set(self.stale_item_ids) & set(self.review_required_item_ids):
            raise ValueError("a Context Item cannot be both stale and review-required in one invalidation")
        if type(self.impact_known) is not bool:
            raise ValueError("Context invalidation impact_known must be boolean")
        if (self.impact_known and self.review_required_item_ids
                or not self.impact_known and self.stale_item_ids):
            raise ValueError("Context invalidation status sets must match the impact_known decision")
        if any(not isinstance(row, tuple) or len(row) != 4
               or not isinstance(row[0], str) or not row[0]
               or row[1] not in {
                   "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
                   "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
               }
               or row[2] not in {"CURRENT", "STALE", "STALE_REVIEW_REQUIRED", "RECONFIRMED"}
               or isinstance(row[3], bool) or not isinstance(row[3], int) or row[3] < 1
               for row in self.prior_item_statuses):
            raise ValueError("prior Context Item status/staleness/revision records must be immutable and valid")
        prior_ids = tuple(row[0] for row in self.prior_item_statuses)
        affected_ids = self.stale_item_ids + self.review_required_item_ids
        if len(prior_ids) != len(set(prior_ids)) or set(prior_ids) != set(affected_ids):
            raise ValueError("Context invalidation must preserve exactly one prior revision per affected Item")


@dataclass(frozen=True, slots=True)
class ContextReviewResolutionRecord:
    revision: int
    context_item_id: str
    prior_lifecycle_status: str
    prior_staleness_status: str
    restored_staleness_status: str
    prior_item_revision: int
    reviewer_id: str
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        if (isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1
                or isinstance(self.prior_item_revision, bool) or not isinstance(self.prior_item_revision, int)
                or self.prior_item_revision < 1):
            raise ValueError("Context review revisions must be positive integers")
        if not self.context_item_id or not self.reviewer_id or not self.evidence_refs:
            raise ValueError("Context review resolution requires item, reviewer and evidence")
        if (self.prior_lifecycle_status not in {
                    "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
                    "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
                }
                or self.prior_staleness_status not in {"STALE", "STALE_REVIEW_REQUIRED"}
                or self.restored_staleness_status != "RECONFIRMED"):
            raise ValueError("Context review must preserve lifecycle status and restore staleness as RECONFIRMED")
        if not isinstance(self.evidence_refs, tuple) or any(not isinstance(value, str) or not value for value in self.evidence_refs):
            raise ValueError("Context review evidence must be an immutable tuple of non-empty references")


@dataclass(frozen=True, slots=True)
class ContextState:
    dialogue_id: str
    dialogue_revision: str = "r1"
    items: tuple[ContextItem, ...] = ()
    events: tuple[ContextStatusEvent, ...] = ()
    invalidation_history: tuple[ContextInvalidationRecord, ...] = ()
    review_resolution_history: tuple[ContextReviewResolutionRecord, ...] = ()
    revision: int = 0
    transient: bool = True

    def __post_init__(self) -> None:
        if not self.dialogue_id or not self.dialogue_revision:
            raise ValueError("dialogue_id and dialogue_revision are required")
        if not all(isinstance(value, tuple) for value in (
            self.items, self.events, self.invalidation_history, self.review_resolution_history
        )):
            raise ValueError("Context State collections must be immutable tuples")
        if type(self.transient) is not bool or self.transient is not True:
            raise ValueError("ECP-MC 3B Context State must remain transient")
        ids = [item.context_item_id for item in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError("Context Item IDs must be unique")
        event_ids = [event.event_id for event in self.events]
        if len(event_ids) != len(set(event_ids)):
            raise ValueError("Context event IDs must be unique")
        if [event.sequence_index for event in self.events] != list(range(len(self.events))):
            raise ValueError("Context event sequence must be contiguous and ordered")
        if any(item.dialogue_id != self.dialogue_id for item in self.items):
            raise ValueError("Context Item belongs to another Dialogue")
        if any(event.dialogue_id != self.dialogue_id for event in self.events):
            raise ValueError("Context event belongs to another Dialogue")
        if any(event.context_item_id not in set(ids) for event in self.events):
            raise ValueError("Context event references an unknown Context Item")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 0:
            raise ValueError("Context State revision must be a non-negative integer")
        history_revisions = [record.revision for record in self.invalidation_history]
        review_revisions = [record.revision for record in self.review_resolution_history]
        all_history_revisions = history_revisions + review_revisions
        known_item_ids = set(ids)
        for record in self.invalidation_history:
            referenced = set(record.changed_item_ids + record.stale_item_ids + record.review_required_item_ids)
            referenced.update(row[0] for row in record.prior_item_statuses)
            if not referenced.issubset(known_item_ids):
                raise ValueError("Context invalidation history references an unknown Context Item")
        if any(record.context_item_id not in known_item_ids for record in self.review_resolution_history):
            raise ValueError("Context review history references an unknown Context Item")
        if (history_revisions != sorted(history_revisions)
                or review_revisions != sorted(review_revisions)
                or len(all_history_revisions) != len(set(all_history_revisions))
                or any(value > self.revision for value in all_history_revisions)):
            raise ValueError("Context invalidation and review history must have unique ordered revisions within the current state")


def create_context_state(dialogue_id: str, dialogue_revision: str = "r1") -> ContextState:
    return ContextState(dialogue_id=dialogue_id, dialogue_revision=dialogue_revision)


@dataclass(frozen=True, slots=True)
class ContextReferentResolution:
    snapshot_id: str
    dialogue_id: str
    dialogue_revision: str
    referent_id: str
    status: str
    candidate_context_item_ids: tuple[str, ...] = ()
    resolved_value: str | None = None
    evidence_refs: tuple[str, ...] = ()
    candidate_lifecycle_statuses: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not all((self.snapshot_id, self.dialogue_id, self.dialogue_revision, self.referent_id)):
            raise ValueError("Context referent resolution requires exact Snapshot and referent identity")
        if self.status not in {"RESOLVED", "NOT_FOUND", "AMBIGUOUS", "STALE_REVIEW_REQUIRED"}:
            raise ValueError("unsupported Context referent resolution status")
        if (not isinstance(self.candidate_context_item_ids, tuple)
                or not isinstance(self.evidence_refs, tuple)
                or not isinstance(self.candidate_lifecycle_statuses, tuple)
                or any(not isinstance(value, str) or not value
                       for value in self.candidate_context_item_ids + self.evidence_refs)):
            raise ValueError("referent candidates and evidence must be immutable non-empty string tuples")
        if (any(not isinstance(row, tuple) or len(row) != 2
                or not isinstance(row[0], str) or not row[0]
                or row[1] not in {
                    "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
                    "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
                }
                for row in self.candidate_lifecycle_statuses)
                or tuple(row[0] for row in self.candidate_lifecycle_statuses) != self.candidate_context_item_ids):
            raise ValueError("referent resolution must preserve each candidate's exact lifecycle status")
        if self.status == "RESOLVED" and (not self.candidate_context_item_ids or self.resolved_value is None):
            raise ValueError("resolved referent requires candidate identity and an explicit value")
        if self.status != "RESOLVED" and self.resolved_value is not None:
            raise ValueError("unresolved referent must not expose a resolved value")


def resolve_context_referent(
    snapshot: ContextSnapshot,
    referent_id: str,
    *,
    accessible_context_item_ids: tuple[str, ...] | None = None,
) -> ContextReferentResolution:
    """Resolve only against the supplied authorized Snapshot; never search a Transcript."""
    if not isinstance(referent_id, str) or not referent_id:
        raise ValueError("referent resolution requires an explicit non-empty referent_id")
    if accessible_context_item_ids is not None:
        if (not isinstance(accessible_context_item_ids, tuple)
                or any(not isinstance(value, str) or not value for value in accessible_context_item_ids)
                or len(accessible_context_item_ids) != len(set(accessible_context_item_ids))):
            raise ValueError("accessible Context Item IDs must be an immutable unique tuple")
        snapshot_ids = {item.context_item_id for item in snapshot.items}
        if not set(accessible_context_item_ids).issubset(snapshot_ids):
            raise ValueError("referent access list contains an Item outside the supplied Snapshot")
        accessible_ids = set(accessible_context_item_ids)
        allowed_scopes = {"UTTERANCE_LOCAL", "TURN_LOCAL", "DIALOGUE_LOCAL", "THREAD_SHARED"}
    else:
        accessible_ids = {item.context_item_id for item in snapshot.items}
        allowed_scopes = {"UTTERANCE_LOCAL", "TURN_LOCAL", "DIALOGUE_LOCAL"}

    candidates = tuple(
        item for item in snapshot.items
        if item.context_item_id in accessible_ids
        and item.referent_id == referent_id
        and item.scope_type in allowed_scopes
        and item.scope_type != "REUSABLE_KNOWLEDGE_CANDIDATE"
    )
    ids = tuple(item.context_item_id for item in candidates)
    evidence = tuple(dict.fromkeys(ref for item in candidates for ref in item.evidence_refs))
    lifecycle_statuses = tuple((item.context_item_id, item.status) for item in candidates)
    if not candidates:
        return ContextReferentResolution(
            snapshot.snapshot_id, snapshot.dialogue_id, snapshot.dialogue_revision,
            referent_id, "NOT_FOUND",
        )
    if any(item.staleness_status in {"STALE", "STALE_REVIEW_REQUIRED"} for item in candidates):
        return ContextReferentResolution(
            snapshot.snapshot_id, snapshot.dialogue_id, snapshot.dialogue_revision,
            referent_id, "STALE_REVIEW_REQUIRED", ids, evidence_refs=evidence,
            candidate_lifecycle_statuses=lifecycle_statuses,
        )
    semantic_values = {
        (item.kind, item.subject, item.predicate, item.value, item.target)
        for item in candidates
    }
    if len(semantic_values) != 1:
        return ContextReferentResolution(
            snapshot.snapshot_id, snapshot.dialogue_id, snapshot.dialogue_revision,
            referent_id, "AMBIGUOUS", ids, evidence_refs=evidence,
            candidate_lifecycle_statuses=lifecycle_statuses,
        )
    resolved = next(iter(semantic_values))
    value = resolved[3] if resolved[3] is not None else resolved[4]
    return ContextReferentResolution(
        snapshot.snapshot_id, snapshot.dialogue_id, snapshot.dialogue_revision,
        referent_id, "RESOLVED", ids, value, evidence, lifecycle_statuses,
    )


def register_context_item(
    state: ContextState,
    item: ContextItem,
    proposal_event: ContextStatusEvent,
    *,
    expected_revision: int,
) -> ContextState:
    _check_revision(state, expected_revision)
    if item.dialogue_id != state.dialogue_id or proposal_event.dialogue_id != state.dialogue_id:
        raise ValueError("Context Item and proposal event must belong to this Dialogue")
    initial_status_by_action = {
        "PROPOSE": "PROPOSED", "ASSERT": "ASSERTED", "QUESTION": "QUESTIONED",
    }
    if (proposal_event.action not in initial_status_by_action
            or proposal_event.new_status != item.status
            or item.status != initial_status_by_action[proposal_event.action]
            or proposal_event.previous_status is not None
            or proposal_event.status_scope is None):
        raise ValueError("Context Item registration requires an explicit initial lifecycle Status Event")
    if proposal_event.context_item_id != item.context_item_id:
        raise ValueError("initial Status Event must reference the new Context Item")
    if proposal_event.actor_id != item.actor_id or proposal_event.target_id != item.target:
        raise ValueError("PROPOSE event actor/target must match the Context Item proposition")
    if proposal_event.scope != item.scope:
        raise ValueError("PROPOSE event scope must match the Context Item scope")
    if item.recipient_id is not None and item.recipient_id not in proposal_event.recipient_participant_ids:
        raise ValueError("initial Status Event must include the Context Item recipient")
    if not proposal_event.evidence_refs:
        raise ValueError("initial Context Item status requires explicit evidence")
    if item.source_segment_ids and (
        proposal_event.source_segment_id not in item.source_segment_ids
        or proposal_event.source_segment_id not in proposal_event.source_segment_ids
    ):
        raise ValueError("initial Status Event must cite the exact source Segment")
    if proposal_event.status_scope == "COLLECTIVE":
        if not item.required_participant_ids or not set(item.required_participant_ids).issubset(proposal_event.actor_participant_ids):
            raise ValueError("collective initial status requires all explicitly required participants")
    if proposal_event.source_turn_id != item.source_turn_id:
        raise ValueError("PROPOSE event Turn provenance must match the Context Item")
    if proposal_event.source_pattern_id != item.source_pattern_id:
        raise ValueError("PROPOSE event Pattern provenance must match the Context Item")
    if not set(proposal_event.source_segment_ids).issubset(item.source_segment_ids):
        raise ValueError("initial Status Event Segment provenance must be contained in the Context Item source Segments")
    item = replace(
        item, status_scope=proposal_event.status_scope,
        status_evidence_refs=proposal_event.evidence_refs,
        review_status=proposal_event.review_status,
    )
    if proposal_event.sequence_index != len(state.events):
        raise ValueError("proposal event must use the next ordered event index")
    if any(existing.context_item_id == item.context_item_id for existing in state.items):
        raise ValueError("duplicate Context Item ID")
    _validate_event_scope(proposal_event)
    return replace(
        state, items=state.items + (item,), events=state.events + (proposal_event,),
        revision=state.revision + 1,
    )


def append_context_event(
    state: ContextState,
    event: ContextStatusEvent,
    *,
    expected_revision: int,
    policy: ContextPolicy,
) -> ContextState:
    existing_event = next(
        (value for value in state.events if value.event_id == event.event_id),
        None,
    )
    if existing_event is not None:
        if existing_event == event:
            return state
        raise ValueError("duplicate Context event ID has conflicting content")
    _check_revision(state, expected_revision)
    if event.dialogue_id != state.dialogue_id:
        raise ValueError("Context event belongs to another Dialogue")
    if event.sequence_index != len(state.events):
        raise ValueError("Context event must use the next ordered event index")
    _validate_event_scope(event)
    item = next((value for value in state.items if value.context_item_id == event.context_item_id), None)
    if item is None:
        raise ValueError("Context event references an unknown Context Item")
    if item.staleness_status in {"STALE", "STALE_REVIEW_REQUIRED"}:
        raise ValueError("stale Context Items require dependency review before new status events")
    if event.source_turn_id != item.source_turn_id:
        raise ValueError("Context Status Event source Turn must match the Context Item provenance")
    if event.source_pattern_id != item.source_pattern_id:
        raise ValueError("Context Status Event source Pattern must match the Context Item provenance")
    if not set(event.source_segment_ids).issubset(item.source_segment_ids):
        raise ValueError("Context Status Event source Segments must be contained in the Context Item provenance")
    if item.source_segment_ids and (
        event.source_segment_id is None
        or event.source_segment_id not in item.source_segment_ids
    ):
        raise ValueError("Context Status Event must identify the exact supporting source Segment")
    if event.action == "PROPOSE":
        raise ValueError("PROPOSE events are created only with Context Item registration")
    if event.action in {"DEPENDENCY_INVALIDATE", "DEPENDENCY_REVIEW_RESOLVED"}:
        raise ValueError("dependency lifecycle events are created only by dependency review operations")
    if event.policy_version != policy.policy_version:
        raise ValueError("new Context Status Event must use the active Context Policy version")
    if event.action == "ACKNOWLEDGE" and event.recipient_id not in {None, event.actor_id}:
        raise ValueError("ACKNOWLEDGE recipient must be the acknowledging participant")
    if event.action == "ACKNOWLEDGE" and policy.require_delivery_before_acknowledgement:
        recipient = event.recipient_id or item.recipient_id
        delivered = any(
            prior.context_item_id == item.context_item_id
            and prior.action == "DELIVER"
            and (prior.recipient_id or item.recipient_id) == event.actor_id
            for prior in state.events
        )
        if recipient != event.actor_id or not delivered:
            raise ValueError("acknowledgement requires prior delivery to the acknowledging participant")
    if event.action == "CONFIRM":
        if event.actor_id not in policy.authorized_confirmers:
            raise PermissionError("actor is not an explicitly authorized Context Item confirmer")
        if policy.require_evidence_for_confirmation and not event.evidence_refs:
            raise ValueError("Context Item confirmation requires explicit evidence references")
        if event.reviewer_id != event.actor_id or event.review_status not in {"REVIEWED", "APPROVED"}:
            raise ValueError("Context Item confirmation requires explicit reviewer identity and review status")
    if event.new_status is not None:
        if event.previous_status != item.status:
            raise ValueError("Context lifecycle transition previous_status does not match current Item status")
        if policy.require_evidence_for_status_transitions and not event.evidence_refs:
            raise ValueError("Context lifecycle transition requires explicit evidence references")
        if event.policy_version != policy.policy_version:
            raise ValueError("Context lifecycle transition must use the active policy version")
        if event.status_scope == "PARTICIPANT_SPECIFIC" and len(event.actor_participant_ids) != 1:
            raise ValueError("participant-specific status transition must identify exactly one actor")
        if event.status_scope == "COLLECTIVE":
            if not policy.allow_collective_acceptance or not item.required_participant_ids:
                raise ValueError("collective status transition is not enabled or lacks required participants")
            if not set(item.required_participant_ids).issubset(event.actor_participant_ids):
                raise ValueError("collective status transition lacks evidence from every required participant")
        if event.status_scope == "SYSTEM_VERIFIED" and event.action != "CONFIRM":
            raise ValueError("SYSTEM_VERIFIED scope is reserved for authorized confirmation")
        if item.source_segment_ids and event.source_segment_id not in item.source_segment_ids:
            raise ValueError("status transition must cite the exact supporting source Segment")
        _validate_lifecycle_transition(item.status, event.new_status, event.action)
        item = replace(
            item, status=event.new_status, status_scope=event.status_scope,
            status_evidence_refs=event.evidence_refs, review_status=event.review_status,
            revision=item.revision + 1,
        )
        items = tuple(item if value.context_item_id == item.context_item_id else value for value in state.items)
    else:
        items = state.items
    return replace(
        state, items=items, events=state.events + (event,), revision=state.revision + 1,
    )


def build_context_snapshot(state: ContextState, policy: ContextPolicy) -> ContextSnapshot:
    """Derive a reproducible snapshot from ordered events and explicit policy inputs."""
    _validate_state(state, policy)
    knowledge: dict[tuple[str, str], dict] = {}
    for item in state.items:
        participants = {item.actor_id}
        if item.recipient_id:
            participants.add(item.recipient_id)
        participants.update(item.required_participant_ids)
        for participant_id in participants:
            knowledge[(item.context_item_id, participant_id)] = _empty_knowledge()
    for event in state.events:
        item = next(value for value in state.items if value.context_item_id == event.context_item_id)
        participant_ids = set(event.actor_participant_ids)
        participant_ids.update(event.recipient_participant_ids)
        for participant_id in participant_ids:
            knowledge.setdefault((item.context_item_id, participant_id), _empty_knowledge())
        if event.action == "DELIVER":
            if not event.recipient_participant_ids:
                raise ValueError("DELIVER requires explicit recipient participants")
            for recipient in event.recipient_participant_ids:
                row = knowledge.setdefault((item.context_item_id, recipient), _empty_knowledge())
                row["delivery_status"] = "DELIVERED"
                row["communication_status"] = "COMMUNICATED_TO"
                _touch(row, event)
        elif event.action == "ACKNOWLEDGE":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["acknowledgement_status"] = "ACKNOWLEDGED"
            _touch(row, event)
        elif event.action == "QUESTION":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["question_status"] = "QUESTIONED"
            _touch(row, event)
        elif event.action == "KNOW":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["knowledge_status"] = "KNOWN_BY"
            _touch(row, event)
        elif event.action == "EXPRESS_WILLINGNESS":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["willingness_status"] = event.state_value
            _touch(row, event)
        elif event.action == "BELIEVE":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["belief_status"] = event.belief_value
            _touch(row, event)
        elif event.action == "ANSWER":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["answer_status"] = "ANSWERED"
            _touch(row, event)
        elif event.action == "ASSERT":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["assertion_status"] = "ASSERTED"
            _touch(row, event)
        elif event.action == "ACCEPT":
            for actor_id in event.actor_participant_ids:
                row = knowledge.setdefault((item.context_item_id, actor_id), _empty_knowledge())
                row["acceptance_status"] = event.acceptance_value
                _touch(row, event)
        elif event.action == "CONFIRM":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["confirmation_status"] = "CONFIRMED"
            _touch(row, event)
        elif event.action == "COMMIT":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["commitment_status"] = event.state_value
            _touch(row, event)
        elif event.action == "CONTRADICT":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            row["belief_status"] = "REJECTS"
            _touch(row, event)
        elif event.action == "QUALIFY":
            row = knowledge.setdefault((item.context_item_id, event.actor_id), _empty_knowledge())
            _touch(row, event)

    knowledge_rows = tuple(
        ParticipantKnowledge(
            context_item_id=item_id, participant_id=participant_id,
            delivery_status=row["delivery_status"],
            acknowledgement_status=row["acknowledgement_status"],
            communication_status=row["communication_status"],
            knowledge_status=row["knowledge_status"],
            question_status=row["question_status"],
            willingness_status=row["willingness_status"],
            belief_status=row["belief_status"],
            answer_status=row["answer_status"],
            assertion_status=row["assertion_status"],
            acceptance_status=row["acceptance_status"],
            confirmation_status=row["confirmation_status"],
            commitment_status=row["commitment_status"],
            evidence_refs=tuple(dict.fromkeys(row["evidence_refs"])),
            latest_event_ids=tuple(row["latest_event_ids"]),
        )
        for (item_id, participant_id), row in sorted(knowledge.items())
    )
    policy_canonical = json.dumps(asdict(policy), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    policy_sha256 = hashlib.sha256(policy_canonical.encode("utf-8")).hexdigest()
    payload = {
        "snapshot_version": "context-snapshot-v1",
        "dialogue_id": state.dialogue_id,
        "dialogue_revision": state.dialogue_revision,
        "policy": asdict(policy),
        "ordered_events": [asdict(event) for event in state.events],
        "items": [asdict(item) for item in state.items],
        "invalidation_history": [asdict(record) for record in state.invalidation_history],
        "review_resolution_history": [asdict(record) for record in state.review_resolution_history],
        "participant_knowledge": [asdict(row) for row in knowledge_rows],
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return ContextSnapshot(
        snapshot_id="ctx-" + digest[:24], snapshot_version="context-snapshot-v1",
        dialogue_id=state.dialogue_id, dialogue_revision=state.dialogue_revision,
        policy_version=policy.policy_version, policy_sha256=policy_sha256,
        ordered_event_ids=tuple(event.event_id for event in state.events),
        items=state.items, participant_knowledge=knowledge_rows,
        canonical_payload=canonical, content_sha256=digest,
    )



def invalidate_context_dependents(
    state: ContextState,
    dependency_state,
    changed_item_ids: tuple[str, ...],
    *,
    expected_context_revision: int,
    expected_dependency_revision: int,
    impact_known: bool = True,
):
    """Apply dependency-intersection invalidation to Context Items only."""
    _check_revision(state, expected_context_revision)
    item_ids = {item.context_item_id for item in state.items}
    if not isinstance(changed_item_ids, tuple) or any(not isinstance(value, str) or not value for value in changed_item_ids):
        raise ValueError("changed Context Item IDs must be an immutable tuple of non-empty IDs")
    if set(changed_item_ids) - item_ids:
        raise ValueError("changed Context Item IDs must exist in this Dialogue")
    stale_sources = [
        item.context_item_id for item in state.items
        if item.context_item_id in set(changed_item_ids)
        and item.staleness_status in {"STALE", "STALE_REVIEW_REQUIRED"}
    ]
    if stale_sources:
        raise ValueError("stale Context Items must be reviewed before they can be changed: " + ", ".join(stale_sources))
    from .dependency_tracker import invalidate_dependents
    updated_dependencies = invalidate_dependents(
        dependency_state, changed_item_ids,
        expected_revision=expected_dependency_revision,
        impact_known=impact_known,
    )
    latest_invalidation = updated_dependencies.history[-1]
    stale_ids = tuple(sorted(
        item_id for item_id in latest_invalidation.invalidated_node_ids
        if item_id in item_ids
    ))
    review_ids = tuple(sorted(
        item_id for item_id in latest_invalidation.review_required_node_ids
        if item_id in item_ids
    ))
    status_by_id = {entry.node_id: entry.status for entry in updated_dependencies.statuses}
    changed = set(stale_ids) | set(review_ids)
    prior_item_statuses = tuple(
        (item.context_item_id, item.status, item.staleness_status, item.revision)
        for item in state.items if item.context_item_id in changed
    )
    items = tuple(
        replace(item, staleness_status=status_by_id[item.context_item_id], revision=item.revision + 1)
        if item.context_item_id in changed else item
        for item in state.items
    )
    record = ContextInvalidationRecord(
        revision=state.revision + 1,
        changed_item_ids=tuple(sorted(set(changed_item_ids))),
        stale_item_ids=stale_ids,
        review_required_item_ids=review_ids,
        impact_known=impact_known,
        prior_item_statuses=prior_item_statuses,
    )
    affected_items = tuple(item for item in state.items if item.context_item_id in changed)
    status_events = tuple(
        ContextStatusEvent(
            event_id=f"dependency-invalidation:{record.revision}:{item.context_item_id}",
            dialogue_id=state.dialogue_id,
            sequence_index=len(state.events) + offset,
            context_item_id=item.context_item_id,
            actor_id="system:dependency-tracker",
            action="DEPENDENCY_INVALIDATE",
            target_id=item.target, recipient_id=item.recipient_id, scope=item.scope,
            evidence_refs=(
                f"dependency-state-revision:{updated_dependencies.revision}",
                *(f"changed-context-item:{value}" for value in record.changed_item_ids),
            ),
            previous_staleness_status=item.staleness_status,
            new_staleness_status=status_by_id[item.context_item_id],
            policy_version="dependency-policy-v1",
            review_status="NEEDS_REVIEW" if status_by_id[item.context_item_id] == "STALE_REVIEW_REQUIRED" else "UNVERIFIED",
            policy_inputs=(
                ("impact_known", str(impact_known).lower()),
                ("dependency_revision", str(updated_dependencies.revision)),
            ),
            source_turn_id=item.source_turn_id,
            source_pattern_id=item.source_pattern_id,
            source_segment_ids=item.source_segment_ids,
        )
        for offset, item in enumerate(affected_items)
    )
    updated_state = replace(
        state, items=items, events=state.events + status_events,
        invalidation_history=state.invalidation_history + (record,),
        revision=state.revision + 1,
    )
    return updated_state, updated_dependencies



def resolve_context_dependency_review(
    state: ContextState,
    dependency_state,
    context_item_id: str,
    *,
    expected_context_revision: int,
    expected_dependency_revision: int,
    reviewer_id: str,
    evidence_refs: tuple[str, ...],
):
    """Restore the pre-invalidation Context Item status after evidence-backed review."""
    _check_revision(state, expected_context_revision)
    item = next((value for value in state.items if value.context_item_id == context_item_id), None)
    if item is None or item.staleness_status not in {"STALE", "STALE_REVIEW_REQUIRED"}:
        raise ValueError("Context Item is not awaiting dependency review")
    prior = next((
        (lifecycle_status, staleness_status, revision)
        for record in reversed(state.invalidation_history)
        for item_id, lifecycle_status, staleness_status, revision in record.prior_item_statuses
        if item_id == context_item_id
    ), None)
    if prior is None:
        raise ValueError("no prior Context Item revision is available for restoration")
    from .dependency_tracker import resolve_stale_node
    updated_dependencies = resolve_stale_node(
        dependency_state, context_item_id,
        expected_revision=expected_dependency_revision,
        reviewer_id=reviewer_id, evidence_refs=evidence_refs,
    )
    prior_lifecycle_status, prior_staleness_status, prior_revision = prior
    updated_item = replace(item, staleness_status="RECONFIRMED", revision=item.revision + 1)
    items = tuple(updated_item if value.context_item_id == context_item_id else value for value in state.items)
    record = ContextReviewResolutionRecord(
        revision=state.revision + 1, context_item_id=context_item_id,
        prior_lifecycle_status=item.status,
        prior_staleness_status=item.staleness_status,
        restored_staleness_status="RECONFIRMED",
        prior_item_revision=item.revision,
        reviewer_id=reviewer_id, evidence_refs=tuple(evidence_refs),
    )
    status_event = ContextStatusEvent(
        event_id=f"dependency-review:{record.revision}:{context_item_id}",
        dialogue_id=state.dialogue_id, sequence_index=len(state.events),
        context_item_id=context_item_id, actor_id=reviewer_id,
        action="DEPENDENCY_REVIEW_RESOLVED",
        target_id=item.target, recipient_id=item.recipient_id, scope=item.scope,
        evidence_refs=tuple(evidence_refs),
        previous_staleness_status=item.staleness_status,
        new_staleness_status="RECONFIRMED",
        policy_version="dependency-review-v1",
        review_status="REVIEWED", reviewer_id=reviewer_id,
        source_turn_id=item.source_turn_id,
        source_pattern_id=item.source_pattern_id,
        source_segment_ids=item.source_segment_ids,
    )
    updated_state = replace(
        state, items=items, events=state.events + (status_event,),
        review_resolution_history=state.review_resolution_history + (record,),
        revision=state.revision + 1,
    )
    return updated_state, updated_dependencies


def context_delta(before: ContextSnapshot, after: ContextSnapshot) -> ContextDelta:
    if before.dialogue_id != after.dialogue_id:
        raise ValueError("Context Delta requires snapshots from the same Dialogue")
    old_items = {item.context_item_id: asdict(item) for item in before.items}
    new_items = {item.context_item_id: asdict(item) for item in after.items}
    added = tuple(sorted(set(new_items) - set(old_items)))
    removed = tuple(sorted(set(old_items) - set(new_items)))
    changed = tuple(sorted(
        item_id for item_id in set(old_items) & set(new_items)
        if old_items[item_id] != new_items[item_id]
    ))
    old_knowledge = {
        (row.context_item_id, row.participant_id): asdict(row)
        for row in before.participant_knowledge
    }
    new_knowledge = {
        (row.context_item_id, row.participant_id): asdict(row)
        for row in after.participant_knowledge
    }
    changed_knowledge = tuple(sorted(
        key for key in set(old_knowledge) | set(new_knowledge)
        if old_knowledge.get(key) != new_knowledge.get(key)
    ))
    before_events = before.ordered_event_ids
    after_events = after.ordered_event_ids
    added_events = tuple(event_id for event_id in after_events if event_id not in set(before_events))
    removed_events = tuple(event_id for event_id in before_events if event_id not in set(after_events))
    before_payload = json.loads(before.canonical_payload)
    after_payload = json.loads(after.canonical_payload)
    before_event_map = {event["event_id"]: event for event in before_payload["ordered_events"]}
    after_event_map = {event["event_id"]: event for event in after_payload["ordered_events"]}
    changed_events = tuple(sorted(
        event_id for event_id in set(before_event_map) & set(after_event_map)
        if before_event_map[event_id] != after_event_map[event_id]
    ))
    return ContextDelta(
        from_snapshot_id=before.snapshot_id, to_snapshot_id=after.snapshot_id,
        added_item_ids=added, removed_item_ids=removed, changed_item_ids=changed,
        changed_participant_knowledge=changed_knowledge,
        added_event_ids=added_events, removed_event_ids=removed_events,
        changed_event_ids=changed_events,
        event_order_changed=(
            tuple(event_id for event_id in before_events if event_id in set(after_events))
            != tuple(event_id for event_id in after_events if event_id in set(before_events))
        ),
        policy_version_changed=before.policy_version != after.policy_version,
        policy_inputs_changed=before.policy_sha256 != after.policy_sha256,
        invalidation_history_changed=(
            before_payload.get("invalidation_history") != after_payload.get("invalidation_history")
        ),
        review_resolution_history_changed=(
            before_payload.get("review_resolution_history") != after_payload.get("review_resolution_history")
        ),
    )


def _empty_knowledge() -> dict:
    return {
        "delivery_status": "NOT_DELIVERED",
        "communication_status": "NOT_COMMUNICATED",
        "acknowledgement_status": "NOT_ACKNOWLEDGED",
        "knowledge_status": "UNKNOWN_TO",
        "question_status": "UNKNOWN",
        "willingness_status": "UNKNOWN",
        "belief_status": "UNKNOWN",
        "answer_status": "UNKNOWN",
        "assertion_status": "UNKNOWN",
        "acceptance_status": "UNKNOWN",
        "confirmation_status": "UNKNOWN",
        "commitment_status": "UNKNOWN",
        "evidence_refs": [],
        "latest_event_ids": [],
    }


def _touch(row: dict, event: ContextStatusEvent) -> None:
    row["evidence_refs"].extend(event.evidence_refs)
    row["latest_event_ids"].append(event.event_id)


def _validate_lifecycle_transition(previous: str, new: str, action: str) -> None:
    allowed = {
        "ASSERTED": {"ACCEPTED", "DECLINED", "CONFIRMED", "RETRACTED", "SUPERSEDED", "UNRESOLVED"},
        "PROPOSED": {"ASSERTED", "QUESTIONED", "ACCEPTED", "DECLINED", "CONFIRMED", "RETRACTED", "SUPERSEDED", "UNRESOLVED"},
        "QUESTIONED": {"ANSWERED", "RETRACTED", "SUPERSEDED", "UNRESOLVED"},
        "ANSWERED": {"ACCEPTED", "DECLINED", "CONFIRMED", "RETRACTED", "SUPERSEDED", "UNRESOLVED"},
        "ACCEPTED": {"CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED"},
        "CONFIRMED": {"RETRACTED", "SUPERSEDED", "UNRESOLVED"},
        "DECLINED": {"SUPERSEDED", "UNRESOLVED"},
        "RETRACTED": {"SUPERSEDED", "UNRESOLVED"},
        "SUPERSEDED": set(),
        "UNRESOLVED": {
            "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
            "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED",
        },
    }
    if new not in allowed.get(previous, set()):
        raise ValueError(f"illegal Context Item lifecycle transition: {previous} -> {new}")
    action_status = {
        "ASSERT": "ASSERTED", "QUESTION": "QUESTIONED", "ANSWER": "ANSWERED",
        "CONFIRM": "CONFIRMED", "RETRACT": "RETRACTED",
        "SUPERSEDE": "SUPERSEDED", "MARK_UNRESOLVED": "UNRESOLVED",
    }.get(action)
    if action_status is not None and new != action_status:
        raise ValueError("Context event action does not match the requested lifecycle transition")
    if action == "ACCEPT" and new not in {"ACCEPTED", "DECLINED"}:
        raise ValueError("ACCEPT event must accept or decline the Context Item")
    if action not in {
        "ASSERT", "QUESTION", "ANSWER", "ACCEPT", "CONFIRM",
        "RETRACT", "SUPERSEDE", "MARK_UNRESOLVED",
    }:
        raise ValueError("event action does not authorize a Context Item lifecycle transition")



def _validate_event_scope(event: ContextStatusEvent) -> None:
    if not event.scope:
        raise ValueError("Context event requires explicit scope")
    if event.action == "DELIVER" and not (event.recipient_id or event.target_id):
        raise ValueError("DELIVER requires an explicit recipient or target participant")


def _validate_state(state: ContextState, policy: ContextPolicy) -> None:
    item_by_id = {item.context_item_id: item for item in state.items}
    item_ids = set(item_by_id)
    if any(event.context_item_id not in item_ids for event in state.events):
        raise ValueError("Context event references an unknown Context Item")
    if [event.sequence_index for event in state.events] != list(range(len(state.events))):
        raise ValueError("Context event order is not contiguous")

    initial_events: dict[str, ContextStatusEvent] = {}
    lifecycle_status: dict[str, str] = {}
    staleness_status: dict[str, str] = {}
    item_revisions: dict[str, int] = {}
    latest_lifecycle_event: dict[str, ContextStatusEvent] = {}
    delivered: set[tuple[str, str]] = set()

    for event in state.events:
        if event.dialogue_id != state.dialogue_id:
            raise ValueError("Context event belongs to another Dialogue")
        _validate_event_scope(event)
        item = item_by_id[event.context_item_id]

        if event.source_turn_id is not None and item.source_turn_id != event.source_turn_id:
            raise ValueError("Status Event Turn provenance does not match its Context Item")
        if event.source_pattern_id is not None and item.source_pattern_id != event.source_pattern_id:
            raise ValueError("Status Event Pattern provenance does not match its Context Item")
        if event.source_segment_id is not None and event.source_segment_id not in item.source_segment_ids:
            raise ValueError("Status Event Segment provenance does not match its Context Item")
        if event.source_segment_ids and not set(event.source_segment_ids).issubset(item.source_segment_ids):
            raise ValueError("Status Event Segment set exceeds the Context Item's source provenance")

        if event.action == "DELIVER":
            for recipient_id in event.recipient_participant_ids:
                delivered.add((event.context_item_id, recipient_id))
        elif event.action == "ACKNOWLEDGE":
            if event.actor_id not in event.recipient_participant_ids:
                raise ValueError("acknowledgement must be attributed to an explicit recipient participant")
            if policy.require_delivery_before_acknowledgement and (
                event.context_item_id, event.actor_id
            ) not in delivered:
                raise ValueError("snapshot contains acknowledgement without prior delivery")

        if event.new_status is not None:
            if event.action == "CONFIRM":
                if event.actor_id not in policy.authorized_confirmers:
                    raise PermissionError("snapshot contains a Context confirmation by an unauthorized actor")
                if policy.require_evidence_for_confirmation and not event.evidence_refs:
                    raise ValueError("snapshot contains a Context confirmation without evidence")
                if event.reviewer_id != event.actor_id or event.review_status not in {"REVIEWED", "APPROVED"}:
                    raise ValueError("Context confirmation lacks reviewer identity and review status")
            if event.action == "ACCEPT" and event.status_scope == "COLLECTIVE":
                if not policy.allow_collective_acceptance or not item.required_participant_ids:
                    raise ValueError("collective acceptance is not enabled or has no required participant set")
                if not set(item.required_participant_ids).issubset(event.actor_participant_ids):
                    raise ValueError("collective acceptance omits a required participant")
            if event.status_scope == "PARTICIPANT_SPECIFIC" and len(event.actor_participant_ids) != 1:
                raise ValueError("participant-specific lifecycle status must identify exactly one participant")
            if item.source_segment_ids and event.source_segment_id not in item.source_segment_ids:
                raise ValueError("lifecycle Status Event must cite its exact source Segment")

            if event.previous_status is None:
                if event.context_item_id in lifecycle_status:
                    raise ValueError("Context Item has more than one initial lifecycle event")
                initial_status_by_action = {
                    "PROPOSE": "PROPOSED", "ASSERT": "ASSERTED", "QUESTION": "QUESTIONED",
                }
                if event.action not in initial_status_by_action or event.new_status != initial_status_by_action[event.action]:
                    raise ValueError("initial lifecycle event must explicitly create ASSERTED, PROPOSED or QUESTIONED")
                if event.status_scope != "PARTICIPANT_SPECIFIC":
                    raise ValueError("initial lifecycle status must be attributed to its initiating participant")
                initial_events[event.context_item_id] = event
                lifecycle_status[event.context_item_id] = event.new_status
                staleness_status[event.context_item_id] = "CURRENT"
                item_revisions[event.context_item_id] = 1
            else:
                if event.context_item_id not in lifecycle_status:
                    raise ValueError("Context lifecycle transition has no initial Status Event")
                if event.previous_status != lifecycle_status[event.context_item_id]:
                    raise ValueError("Context Status Event previous_status does not match replayed Item status")
                _validate_lifecycle_transition(event.previous_status, event.new_status, event.action)
                if staleness_status[event.context_item_id] in {"STALE", "STALE_REVIEW_REQUIRED"}:
                    raise ValueError("stale Context Items cannot receive lifecycle transitions before review")
                lifecycle_status[event.context_item_id] = event.new_status
                item_revisions[event.context_item_id] += 1
            latest_lifecycle_event[event.context_item_id] = event

        if event.new_staleness_status is not None:
            if event.context_item_id not in staleness_status:
                raise ValueError("dependency staleness transition has no initial Context Item event")
            if event.previous_staleness_status != staleness_status[event.context_item_id]:
                raise ValueError("Context Status Event previous staleness does not match replayed Item state")
            if event.action == "DEPENDENCY_INVALIDATE":
                if event.actor_id != "system:dependency-tracker" or event.new_staleness_status not in {"STALE", "STALE_REVIEW_REQUIRED"}:
                    raise ValueError("dependency invalidation event has invalid actor or target staleness")
            elif event.action == "DEPENDENCY_REVIEW_RESOLVED":
                if (event.new_staleness_status != "RECONFIRMED" or not event.reviewer_id
                        or not event.evidence_refs or event.review_status != "REVIEWED"):
                    raise ValueError("dependency review transition lacks reviewer, evidence or RECONFIRMED state")
            else:
                raise ValueError("unsupported Context staleness transition action")
            staleness_status[event.context_item_id] = event.new_staleness_status
            item_revisions[event.context_item_id] += 1

    for item_id, item in item_by_id.items():
        initial = initial_events.get(item_id)
        latest = latest_lifecycle_event.get(item_id)
        if initial is None or latest is None:
            raise ValueError("each Context Item requires one explicit initial lifecycle Status Event")
        if (initial.actor_id != item.actor_id or initial.target_id != item.target
                or initial.scope != item.scope or initial.recipient_id != item.recipient_id
                or initial.source_turn_id != item.source_turn_id
                or initial.source_pattern_id != item.source_pattern_id
                or not set(initial.source_segment_ids).issubset(item.source_segment_ids)
                or (item.source_segment_ids and initial.source_segment_id not in item.source_segment_ids)):
            raise ValueError("initial Status Event does not match Context Item proposition/provenance")
        if lifecycle_status.get(item_id) != item.status:
            raise ValueError("Context Item lifecycle status does not match its ordered Status Event history")
        if staleness_status.get(item_id) != item.staleness_status:
            raise ValueError("Context Item staleness does not match its dependency Status Event history")
        if item_revisions.get(item_id) != item.revision:
            raise ValueError("Context Item revision does not match its ordered lifecycle/staleness history")
        if (item.status_evidence_refs != latest.evidence_refs
                or item.status_scope != latest.status_scope
                or item.review_status != latest.review_status):
            raise ValueError("Context Item current status metadata does not match its latest Status Event")

    event_by_id = {event.event_id: event for event in state.events}
    expected_invalidation_event_ids: set[str] = set()
    for record in state.invalidation_history:
        for item_id in record.stale_item_ids + record.review_required_item_ids:
            event_id = f"dependency-invalidation:{record.revision}:{item_id}"
            expected_invalidation_event_ids.add(event_id)
            event = event_by_id.get(event_id)
            expected_status = "STALE" if item_id in record.stale_item_ids else "STALE_REVIEW_REQUIRED"
            if (event is None or event.action != "DEPENDENCY_INVALIDATE"
                    or event.new_staleness_status != expected_status):
                raise ValueError("Context invalidation history lacks its explicit staleness Status Event")
    actual_invalidation_event_ids = {
        event.event_id for event in state.events if event.action == "DEPENDENCY_INVALIDATE"
    }
    if actual_invalidation_event_ids != expected_invalidation_event_ids:
        raise ValueError("dependency invalidation Status Events and audit history do not match")

    expected_review_event_ids: set[str] = set()
    for record in state.review_resolution_history:
        event_id = f"dependency-review:{record.revision}:{record.context_item_id}"
        expected_review_event_ids.add(event_id)
        event = event_by_id.get(event_id)
        if (event is None or event.action != "DEPENDENCY_REVIEW_RESOLVED"
                or event.previous_staleness_status != record.prior_staleness_status
                or event.new_staleness_status != record.restored_staleness_status
                or event.actor_id != record.reviewer_id
                or event.evidence_refs != record.evidence_refs):
            raise ValueError("Context review audit record lacks its matching evidence-backed staleness Status Event")
    actual_review_event_ids = {
        event.event_id for event in state.events if event.action == "DEPENDENCY_REVIEW_RESOLVED"
    }
    if actual_review_event_ids != expected_review_event_ids:
        raise ValueError("dependency review Status Events and audit history do not match")

def _check_revision(state: ContextState, expected_revision: int) -> None:
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int):
        raise ValueError("expected Context State revision must be an integer")
    if expected_revision != state.revision:
        raise ValueError(f"stale Context State revision: expected {expected_revision}, current {state.revision}")
