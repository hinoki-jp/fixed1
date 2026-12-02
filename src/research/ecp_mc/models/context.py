"""Explicit context propositions, events and deterministic snapshot records."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Literal

ContextItemStatus = Literal[
    "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED", "CONFIRMED",
    "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
]
StalenessStatus = Literal["CURRENT", "STALE", "STALE_REVIEW_REQUIRED", "RECONFIRMED"]
ReviewStatus = Literal[
    "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
    "AI_REVIEWED_RESEARCH_ONLY",
]
ContextScopeType = Literal[
    "UTTERANCE_LOCAL", "TURN_LOCAL", "DIALOGUE_LOCAL",
    "THREAD_SHARED", "REUSABLE_KNOWLEDGE_CANDIDATE",
]
StatusScope = Literal["PARTICIPANT_SPECIFIC", "COLLECTIVE", "SYSTEM_VERIFIED"]
ContextAction = Literal[
    "PROPOSE", "ASSERT", "QUESTION", "ANSWER", "ACCEPT", "CONFIRM",
    "RETRACT", "SUPERSEDE", "MARK_UNRESOLVED",
    "DEPENDENCY_INVALIDATE", "DEPENDENCY_REVIEW_RESOLVED",
    "DELIVER", "ACKNOWLEDGE", "KNOW", "EXPRESS_WILLINGNESS",
    "BELIEVE", "COMMIT", "CONTRADICT", "QUALIFY",
]
BeliefValue = Literal["BELIEVES", "DOUBTS", "REJECTS"]
AcceptanceValue = Literal["ACCEPTED", "DECLINED"]


@dataclass(frozen=True, slots=True)
class ContextItem:
    context_item_id: str
    dialogue_id: str
    proposition_type: str
    actor_id: str
    action: str
    target: str
    recipient_id: str | None
    scope: str
    evidence_refs: tuple[str, ...] = ()
    status: ContextItemStatus = "PROPOSED"
    revision: int = 1
    source_turn_id: str | None = None
    source_pattern_id: str | None = None
    source_segment_ids: tuple[str, ...] = ()
    attribution: str | None = None
    uncertainty: str | None = None
    speech_act: str = "INFORMATION"
    staleness_status: StalenessStatus = "CURRENT"
    status_scope: StatusScope = "PARTICIPANT_SPECIFIC"
    status_evidence_refs: tuple[str, ...] = ()
    review_status: ReviewStatus = "UNVERIFIED"
    kind: str = "OTHER"
    referent_id: str | None = None
    subject: str | None = None
    predicate: str | None = None
    value: str | None = None
    scope_type: ContextScopeType = "DIALOGUE_LOCAL"
    required_participant_ids: tuple[str, ...] = ()
    initial_context: bool = False

    def __post_init__(self) -> None:
        required = (
            self.context_item_id, self.dialogue_id, self.proposition_type,
            self.actor_id, self.action, self.target, self.scope,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("Context Item requires explicit identity, proposition fields and scope")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("Context Item revision must be a positive integer")
        if self.status not in {
            "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
            "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
        }:
            raise ValueError("unsupported Context Item lifecycle status")
        if self.staleness_status not in {"CURRENT", "STALE", "STALE_REVIEW_REQUIRED", "RECONFIRMED"}:
            raise ValueError("unsupported Context Item dependency staleness status")
        if self.review_status not in {
            "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
            "AI_REVIEWED_RESEARCH_ONLY",
        }:
            raise ValueError("unsupported Context Item review status")
        if self.status_scope not in {"PARTICIPANT_SPECIFIC", "COLLECTIVE", "SYSTEM_VERIFIED"}:
            raise ValueError("unsupported Context Item status scope")
        if self.scope_type not in {
            "UTTERANCE_LOCAL", "TURN_LOCAL", "DIALOGUE_LOCAL",
            "THREAD_SHARED", "REUSABLE_KNOWLEDGE_CANDIDATE",
        }:
            raise ValueError("unsupported Context Item scope type")
        if self.speech_act not in {
            "INFORMATION", "ASSERTION", "WILLINGNESS", "PROPOSAL", "ANSWER",
            "ACCEPTANCE", "CONFIRMATION", "COMMITMENT", "REQUEST", "QUESTION", "OTHER",
        }:
            raise ValueError("unsupported speech-act distinction")
        if (not isinstance(self.evidence_refs, tuple) or not self.evidence_refs
                or not isinstance(self.source_segment_ids, tuple)
                or any(not isinstance(value, str) or not value
                       for value in self.evidence_refs + self.source_segment_ids)):
            raise ValueError("Context Item requires immutable, non-empty evidence and Segment provenance tuples")
        if (not isinstance(self.status_evidence_refs, tuple)
                or not isinstance(self.required_participant_ids, tuple)
                or any(not isinstance(value, str) or not value
                       for value in self.status_evidence_refs + self.required_participant_ids)):
            raise ValueError("Context Item status evidence and required participants must be immutable string tuples")
        if len(self.required_participant_ids) != len(set(self.required_participant_ids)):
            raise ValueError("required Context Item participants must be unique")
        if self.recipient_id is not None and (not isinstance(self.recipient_id, str) or not self.recipient_id):
            raise ValueError("Context Item recipient_id must be absent or a non-empty participant ID")
        if self.source_turn_id is not None and (not isinstance(self.source_turn_id, str) or not self.source_turn_id):
            raise ValueError("Context Item source_turn_id must be absent or a non-empty Turn ID")
        if self.source_segment_ids and (not self.source_turn_id or not self.source_pattern_id):
            raise ValueError("Segment provenance requires explicit source Turn and Pattern IDs")
        if self.source_pattern_id is not None and (not isinstance(self.source_pattern_id, str) or not self.source_pattern_id):
            raise ValueError("Context Item source_pattern_id must be absent or a non-empty Pattern ID")
        if self.referent_id is not None and (
            not isinstance(self.referent_id, str) or not self.referent_id
        ):
            raise ValueError("Context Item referent_id must be absent or a non-empty canonical referent ID")
        if self.kind not in {
            "FACT", "PROPOSAL", "QUESTION", "PREFERENCE",
            "CONSTRAINT", "DECISION", "REFERENT", "OTHER",
        }:
            raise ValueError("unsupported Context Item kind")
        if self.kind == "REFERENT" and (
            not self.referent_id or not self.subject or not self.predicate or not self.value
        ):
            raise ValueError("REFERENT Context Items require referent_id, subject, predicate and value")
        if type(self.initial_context) is not bool:
            raise ValueError("initial_context must be an explicit boolean")
        if self.initial_context:
            if (self.source_turn_id is not None or self.source_pattern_id is not None
                    or self.source_segment_ids):
                raise ValueError("initial Context Items cannot claim Dialogue Turn/Pattern/Segment provenance")
        elif self.source_turn_id is None:
            raise ValueError("Context Item requires source Turn provenance unless explicitly marked initial_context")
        for field_name in ("subject", "predicate", "value", "attribution", "uncertainty"):
            field_value = getattr(self, field_name)
            if field_value is not None and (not isinstance(field_value, str) or not field_value):
                raise ValueError(f"Context Item {field_name} must be absent or a non-empty string")


@dataclass(frozen=True, slots=True)
class ContextStatusEvent:
    event_id: str
    dialogue_id: str
    sequence_index: int
    context_item_id: str
    actor_id: str
    action: ContextAction
    target_id: str | None = None
    recipient_id: str | None = None
    scope: str = ""
    evidence_refs: tuple[str, ...] = ()
    belief_value: BeliefValue | None = None
    acceptance_value: AcceptanceValue | None = None
    state_value: str | None = None
    previous_status: ContextItemStatus | None = None
    new_status: ContextItemStatus | None = None
    status_scope: StatusScope | None = None
    policy_version: str = "context-policy-v1"
    review_status: ReviewStatus = "UNVERIFIED"
    reviewer_id: str | None = None
    policy_inputs: tuple[tuple[str, str], ...] = ()
    source_turn_id: str | None = None
    source_pattern_id: str | None = None
    source_segment_ids: tuple[str, ...] = ()
    actor_participant_ids: tuple[str, ...] = ()
    recipient_participant_ids: tuple[str, ...] = ()
    delivery_status: str | None = None
    source_segment_id: str | None = None
    previous_staleness_status: StalenessStatus | None = None
    new_staleness_status: StalenessStatus | None = None

    def __post_init__(self) -> None:
        if not self.actor_participant_ids:
            object.__setattr__(self, "actor_participant_ids", (self.actor_id,))
        if not self.recipient_participant_ids and self.recipient_id is not None:
            object.__setattr__(self, "recipient_participant_ids", (self.recipient_id,))
        required = (self.event_id, self.dialogue_id, self.context_item_id, self.actor_id, self.action)
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("Context Status Event identity and actor/action are required")
        if isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int) or self.sequence_index < 0:
            raise ValueError("event sequence_index must be a non-negative integer")
        if not self.scope or not self.target_id:
            raise ValueError("Context events require explicit target_id and scope")
        if not isinstance(self.policy_version, str) or not self.policy_version:
            raise ValueError("Context Status Events require an explicit policy version")
        if self.review_status not in {
            "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
            "AI_REVIEWED_RESEARCH_ONLY",
        }:
            raise ValueError("unsupported Context Status Event review status")
        if self.review_status in {"REVIEWED", "APPROVED"} and (
            not self.reviewer_id or not self.evidence_refs
        ):
            raise ValueError("REVIEWED/APPROVED Context Status Events require a human reviewer and evidence")
        if self.reviewer_id is not None and not self.reviewer_id:
            raise ValueError("reviewer_id must be absent or non-empty")
        lifecycle_actions = {
            "PROPOSE", "ASSERT", "QUESTION", "ANSWER", "ACCEPT", "CONFIRM",
            "RETRACT", "SUPERSEDE", "MARK_UNRESOLVED",
        }
        if self.new_status is None:
            if self.previous_status is not None or self.status_scope is not None:
                raise ValueError("non-lifecycle events cannot carry partial lifecycle transition fields")
        else:
            statuses = {
                "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
                "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
            }
            if self.new_status not in statuses or (
                self.previous_status is not None and self.previous_status not in statuses
            ):
                raise ValueError("unsupported Context Item lifecycle transition")
            if self.status_scope not in {"PARTICIPANT_SPECIFIC", "COLLECTIVE", "SYSTEM_VERIFIED"}:
                raise ValueError("lifecycle Status Events require explicit status_scope")
        if self.action in lifecycle_actions and self.new_status is None:
            raise ValueError("Context lifecycle actions require explicit previous/new status and scope")
        expected_status = {
            "PROPOSE": "PROPOSED", "ASSERT": "ASSERTED", "QUESTION": "QUESTIONED",
            "ANSWER": "ANSWERED", "CONFIRM": "CONFIRMED", "RETRACT": "RETRACTED",
            "SUPERSEDE": "SUPERSEDED", "MARK_UNRESOLVED": "UNRESOLVED",
        }.get(self.action)
        if expected_status is not None and self.new_status != expected_status:
            raise ValueError("Context action does not match its explicit lifecycle status")
        if self.action == "ACCEPT":
            expected_acceptance = "ACCEPTED" if self.acceptance_value == "ACCEPTED" else "DECLINED"
            if self.acceptance_value not in {"ACCEPTED", "DECLINED"} or self.new_status != expected_acceptance:
                raise ValueError("ACCEPT event requires matching explicit acceptance and lifecycle statuses")
            if self.status_scope != "PARTICIPANT_SPECIFIC":
                raise ValueError("ACCEPT is participant-specific unless collective acceptance is explicitly modeled")
        if self.action == "CONFIRM" and self.status_scope != "SYSTEM_VERIFIED":
            raise ValueError("CONFIRM requires an explicit system-verified status scope")
        if self.action == "CONFIRM" and (self.reviewer_id != self.actor_id or self.review_status not in {"REVIEWED", "APPROVED"}):
            raise ValueError("CONFIRM requires explicit reviewer identity and REVIEWED/APPROVED status")
        if self.action not in lifecycle_actions and self.new_status is not None:
            raise ValueError("non-lifecycle actions cannot change Context Item lifecycle status")
        if (not isinstance(self.evidence_refs, tuple) or not self.evidence_refs
                or not isinstance(self.policy_inputs, tuple)
                or not isinstance(self.source_segment_ids, tuple)):
            raise ValueError("Context Status Events require immutable, non-empty evidence and provenance tuples")
        if any(not isinstance(pair, tuple) or len(pair) != 2
               or any(not isinstance(value, str) or not value for value in pair)
               for pair in self.policy_inputs):
            raise ValueError("Context event policy inputs must be non-empty string key/value tuples")
        policy_keys = [pair[0] for pair in self.policy_inputs]
        if len(policy_keys) != len(set(policy_keys)):
            raise ValueError("Context event policy input keys must be unique")
        if any(not isinstance(value, str) or not value
               for value in self.evidence_refs + self.source_segment_ids):
            raise ValueError("Context event evidence and Segment provenance must be non-empty strings")
        if self.recipient_id is not None and (not isinstance(self.recipient_id, str) or not self.recipient_id):
            raise ValueError("Context event recipient_id must be absent or a non-empty participant ID")
        if self.source_turn_id is not None and (not isinstance(self.source_turn_id, str) or not self.source_turn_id):
            raise ValueError("Context event source_turn_id must be absent or a non-empty Turn ID")
        if self.source_segment_ids and (not self.source_turn_id or not self.source_pattern_id):
            raise ValueError("Context event Segment provenance requires source Turn and Pattern IDs")
        if self.source_pattern_id is not None and (not isinstance(self.source_pattern_id, str) or not self.source_pattern_id):
            raise ValueError("Context event source_pattern_id must be absent or a non-empty Pattern ID")
        if self.source_segment_id is not None and self.source_segment_id not in self.source_segment_ids:
            raise ValueError("exact source_segment_id must also be included in source_segment_ids")
        if self.action == "DELIVER" and not self.recipient_participant_ids:
            raise ValueError("DELIVER events require explicit recipient participants")
        if self.action == "DELIVER" and self.delivery_status not in {None, "DELIVERED"}:
            raise ValueError("DELIVER events cannot imply acknowledgement")
        if self.action == "DELIVER" and self.delivery_status is None:
            object.__setattr__(self, "delivery_status", "DELIVERED")
        if self.action == "KNOW" and not self.evidence_refs:
            raise ValueError("KNOW events require explicit evidence of participant awareness")
        if self.action == "BELIEVE" and self.belief_value not in {"BELIEVES", "DOUBTS", "REJECTS"}:
            raise ValueError("BELIEVE events require an explicit belief_value")
        if self.action == "EXPRESS_WILLINGNESS" and self.state_value not in {"WILLING", "UNWILLING"}:
            raise ValueError("EXPRESS_WILLINGNESS requires WILLING or UNWILLING")
        if self.action == "COMMIT" and self.state_value not in {"COMMITTED", "NOT_COMMITTED"}:
            raise ValueError("COMMIT requires COMMITTED or NOT_COMMITTED")
        if self.action == "DEPENDENCY_INVALIDATE":
            if (self.previous_staleness_status not in {"CURRENT", "RECONFIRMED"}
                    or self.new_staleness_status not in {"STALE", "STALE_REVIEW_REQUIRED"}):
                raise ValueError("dependency invalidation requires explicit prior and new staleness states")
            if self.actor_id != "system:dependency-tracker":
                raise ValueError("dependency invalidation must be attributed to the dependency tracker")
        elif self.action == "DEPENDENCY_REVIEW_RESOLVED":
            if (self.previous_staleness_status not in {"STALE", "STALE_REVIEW_REQUIRED"}
                    or self.new_staleness_status != "RECONFIRMED"
                    or not self.reviewer_id or not self.evidence_refs or self.review_status != "REVIEWED"):
                raise ValueError("dependency review requires prior stale state, RECONFIRMED, reviewer, evidence and REVIEWED status")
        elif self.previous_staleness_status is not None or self.new_staleness_status is not None:
            raise ValueError("only dependency operations may change Context Item staleness")
        allowed_actions = lifecycle_actions | {
            "DEPENDENCY_INVALIDATE", "DEPENDENCY_REVIEW_RESOLVED",
            "DELIVER", "ACKNOWLEDGE", "KNOW", "EXPRESS_WILLINGNESS",
            "BELIEVE", "COMMIT", "CONTRADICT", "QUALIFY",
        }
        if self.action not in allowed_actions:
            raise ValueError("unsupported Context action")


@dataclass(frozen=True, slots=True)
class ContextPolicy:
    policy_version: str = "context-policy-v1"
    authorized_confirmers: tuple[str, ...] = ()
    require_evidence_for_confirmation: bool = True
    require_delivery_before_acknowledgement: bool = True
    require_evidence_for_status_transitions: bool = True
    allow_collective_acceptance: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.policy_version, str) or not self.policy_version:
            raise ValueError("policy_version is required as a non-empty string")
        if (not isinstance(self.authorized_confirmers, tuple)
                or any(not isinstance(value, str) or not value for value in self.authorized_confirmers)):
            raise ValueError("authorized_confirmers must be a tuple of non-empty participant IDs")
        if len(self.authorized_confirmers) != len(set(self.authorized_confirmers)):
            raise ValueError("authorized confirmer IDs must be unique")
        if any(type(value) is not bool for value in (
            self.require_evidence_for_confirmation, self.require_delivery_before_acknowledgement,
            self.require_evidence_for_status_transitions, self.allow_collective_acceptance,
        )):
            raise ValueError("Context Policy switches must be explicit booleans")


@dataclass(frozen=True, slots=True)
class ParticipantKnowledge:
    context_item_id: str
    participant_id: str
    delivery_status: str = "NOT_DELIVERED"
    communication_status: str = "NOT_COMMUNICATED"
    acknowledgement_status: str = "NOT_ACKNOWLEDGED"
    knowledge_status: str = "UNKNOWN_TO"
    question_status: str = "UNKNOWN"
    willingness_status: str = "UNKNOWN"
    belief_status: str = "UNKNOWN"
    answer_status: str = "UNKNOWN"
    assertion_status: str = "UNKNOWN"
    acceptance_status: str = "UNKNOWN"
    confirmation_status: str = "UNKNOWN"
    commitment_status: str = "UNKNOWN"
    evidence_refs: tuple[str, ...] = ()
    latest_event_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.context_item_id or not self.participant_id:
            raise ValueError("Participant Knowledge requires Context Item and participant IDs")
        if (not isinstance(self.evidence_refs, tuple) or not isinstance(self.latest_event_ids, tuple)
                or any(not isinstance(value, str) or not value for value in self.evidence_refs + self.latest_event_ids)):
            raise ValueError("Participant Knowledge evidence and event IDs must be immutable string tuples")
        allowed = {
            "delivery_status": {"NOT_DELIVERED", "DELIVERED"},
            "communication_status": {"NOT_COMMUNICATED", "COMMUNICATED_TO"},
            "acknowledgement_status": {"NOT_ACKNOWLEDGED", "ACKNOWLEDGED"},
            "knowledge_status": {"UNKNOWN_TO", "KNOWN_BY"},
            "question_status": {"UNKNOWN", "QUESTIONED"},
            "willingness_status": {"UNKNOWN", "WILLING", "UNWILLING"},
            "belief_status": {"UNKNOWN", "BELIEVES", "DOUBTS", "REJECTS"},
            "answer_status": {"UNKNOWN", "ANSWERED"},
            "assertion_status": {"UNKNOWN", "ASSERTED"},
            "acceptance_status": {"UNKNOWN", "ACCEPTED", "DECLINED"},
            "confirmation_status": {"UNKNOWN", "CONFIRMED"},
            "commitment_status": {"UNKNOWN", "COMMITTED", "NOT_COMMITTED"},
        }
        if any(getattr(self, field) not in values for field, values in allowed.items()):
            raise ValueError("Participant Knowledge contains an unsupported status value")


@dataclass(frozen=True, slots=True)
class ContextSnapshot:
    snapshot_id: str
    snapshot_version: str
    dialogue_id: str
    dialogue_revision: str
    policy_version: str
    policy_sha256: str
    ordered_event_ids: tuple[str, ...]
    items: tuple[ContextItem, ...]
    participant_knowledge: tuple[ParticipantKnowledge, ...]
    canonical_payload: str
    content_sha256: str

    def __post_init__(self) -> None:
        if not all((self.snapshot_id, self.snapshot_version, self.dialogue_id,
                    self.dialogue_revision, self.policy_version, self.policy_sha256, self.canonical_payload)):
            raise ValueError("Context Snapshot identity and canonical payload are required")
        actual = hashlib.sha256(self.canonical_payload.encode("utf-8")).hexdigest()
        if actual != self.content_sha256 or self.snapshot_id != "ctx-" + actual[:24]:
            raise ValueError("Context Snapshot content hash or ID mismatch")
        payload = json.loads(self.canonical_payload)
        if (not isinstance(payload, dict) or not isinstance(payload.get("policy"), dict)
                or not isinstance(payload.get("ordered_events"), list)
                or not isinstance(payload.get("items"), list)
                or not isinstance(payload.get("participant_knowledge"), list)):
            raise ValueError("Context Snapshot canonical payload has an invalid top-level shape")
        canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if canonical != self.canonical_payload:
            raise ValueError("Context Snapshot payload must use canonical deterministic JSON")
        if (payload.get("snapshot_version") != self.snapshot_version
                or payload.get("dialogue_id") != self.dialogue_id
                or payload.get("policy", {}).get("policy_version") != self.policy_version):
            raise ValueError("Context Snapshot metadata does not match its canonical payload")
        policy_hash = hashlib.sha256(
            json.dumps(payload["policy"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if policy_hash != self.policy_sha256:
            raise ValueError("Context Snapshot policy fingerprint mismatch")
        if not all(isinstance(value, tuple) for value in (
            self.ordered_event_ids, self.items, self.participant_knowledge
        )):
            raise ValueError("Context Snapshot collections must be immutable tuples")
        payload_event_ids = tuple(event["event_id"] for event in payload["ordered_events"])
        if payload_event_ids != self.ordered_event_ids:
            raise ValueError("Context Snapshot event index does not match its canonical payload")
        projected_items = json.loads(json.dumps(
            [asdict(item) for item in self.items], ensure_ascii=False
        ))
        projected_knowledge = json.loads(json.dumps(
            [asdict(row) for row in self.participant_knowledge], ensure_ascii=False
        ))
        if payload["items"] != projected_items:
            raise ValueError("Context Snapshot Items do not match its canonical payload")
        if payload["participant_knowledge"] != projected_knowledge:
            raise ValueError("Context Snapshot participant knowledge does not match its canonical payload")


@dataclass(frozen=True, slots=True)
class ContextDelta:
    from_snapshot_id: str
    to_snapshot_id: str
    added_item_ids: tuple[str, ...]
    removed_item_ids: tuple[str, ...]
    changed_item_ids: tuple[str, ...]
    changed_participant_knowledge: tuple[tuple[str, str], ...]
    added_event_ids: tuple[str, ...]
    removed_event_ids: tuple[str, ...]
    changed_event_ids: tuple[str, ...]
    event_order_changed: bool
    policy_version_changed: bool
    policy_inputs_changed: bool
    invalidation_history_changed: bool
    review_resolution_history_changed: bool

    def __post_init__(self) -> None:
        if not self.from_snapshot_id or not self.to_snapshot_id:
            raise ValueError("Context Delta requires source and target Snapshot IDs")
        collections = (
            self.added_item_ids, self.removed_item_ids, self.changed_item_ids,
            self.changed_participant_knowledge, self.added_event_ids,
            self.removed_event_ids, self.changed_event_ids,
        )
        if not all(isinstance(value, tuple) for value in collections):
            raise ValueError("Context Delta collections must be immutable tuples")
        if any(not isinstance(value, str) or not value for values in (
            self.added_item_ids, self.removed_item_ids, self.changed_item_ids,
            self.added_event_ids, self.removed_event_ids, self.changed_event_ids,
        ) for value in values):
            raise ValueError("Context Delta IDs must be non-empty strings")
        if any(not isinstance(pair, tuple) or len(pair) != 2
               or any(not isinstance(value, str) or not value for value in pair)
               for pair in self.changed_participant_knowledge):
            raise ValueError("Context Delta participant knowledge keys must be immutable ID pairs")
        if any(type(value) is not bool for value in (
            self.event_order_changed, self.policy_version_changed, self.policy_inputs_changed,
            self.invalidation_history_changed, self.review_resolution_history_changed,
        )):
            raise ValueError("Context Delta change flags must be booleans")
