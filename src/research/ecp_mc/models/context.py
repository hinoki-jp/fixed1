"""Explicit context propositions, events and deterministic snapshot records."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Literal

ContextItemStatus = Literal["PROPOSED", "CONFIRMED", "STALE", "STALE_REVIEW_REQUIRED"]
ContextAction = Literal["PROPOSE", "DELIVER", "ACKNOWLEDGE", "EXPRESS_WILLINGNESS", "BELIEVE", "ANSWER", "ACCEPT", "CONFIRM", "COMMIT", "CONTRADICT", "QUALIFY"]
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
    source_segment_ids: tuple[str, ...] = ()
    attribution: str | None = None
    uncertainty: str | None = None
    speech_act: str = "INFORMATION"

    def __post_init__(self) -> None:
        required = (self.context_item_id, self.dialogue_id, self.proposition_type,
                    self.actor_id, self.action, self.target, self.scope)
        if any(not value for value in required):
            raise ValueError("Context Item requires explicit identity, proposition fields and scope")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("Context Item revision must be a positive integer")
        if self.status not in {"PROPOSED", "CONFIRMED", "STALE", "STALE_REVIEW_REQUIRED"}:
            raise ValueError("unsupported Context Item status")
        if self.speech_act not in {"INFORMATION", "WILLINGNESS", "PROPOSAL", "ANSWER", "ACCEPTANCE", "CONFIRMATION", "COMMITMENT", "REQUEST", "QUESTION", "OTHER"}:
            raise ValueError("unsupported speech-act distinction")
        if not isinstance(self.evidence_refs, tuple) or not isinstance(self.source_segment_ids, tuple):
            raise ValueError("Context Item evidence and Segment provenance must be immutable tuples")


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
    policy_inputs: tuple[tuple[str, str], ...] = ()
    source_turn_id: str | None = None
    source_segment_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        required = (self.event_id, self.dialogue_id, self.context_item_id, self.actor_id, self.action)
        if any(not value for value in required):
            raise ValueError("Context Status Event identity and actor/action are required")
        if isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int) or self.sequence_index < 0:
            raise ValueError("event sequence_index must be a non-negative integer")
        if not self.scope or not self.target_id:
            raise ValueError("Context events require explicit target_id and scope")
        if (not isinstance(self.evidence_refs, tuple) or not isinstance(self.policy_inputs, tuple)
                or not isinstance(self.source_segment_ids, tuple)):
            raise ValueError("Context event evidence, policy inputs and Segment provenance must be immutable tuples")
        if any(not isinstance(pair, tuple) or len(pair) != 2 for pair in self.policy_inputs):
            raise ValueError("Context event policy inputs must be key/value tuples")
        if self.action == "DELIVER" and not self.recipient_id:
            raise ValueError("DELIVER events require an explicit recipient_id")
        if self.action == "BELIEVE" and self.belief_value not in {"BELIEVES", "DOUBTS", "REJECTS"}:
            raise ValueError("BELIEVE events require an explicit belief_value")
        if self.action == "ACCEPT" and self.acceptance_value not in {"ACCEPTED", "DECLINED"}:
            raise ValueError("ACCEPT events require an explicit acceptance_value")
        if self.action == "EXPRESS_WILLINGNESS" and self.state_value not in {"WILLING", "UNWILLING"}:
            raise ValueError("EXPRESS_WILLINGNESS requires WILLING or UNWILLING")
        if self.action == "COMMIT" and self.state_value not in {"COMMITTED", "NOT_COMMITTED"}:
            raise ValueError("COMMIT requires COMMITTED or NOT_COMMITTED")
        if self.action not in {"PROPOSE", "DELIVER", "ACKNOWLEDGE", "EXPRESS_WILLINGNESS", "BELIEVE", "ANSWER", "ACCEPT", "CONFIRM", "COMMIT", "CONTRADICT", "QUALIFY"}:
            raise ValueError("unsupported Context action")


@dataclass(frozen=True, slots=True)
class ContextPolicy:
    policy_version: str = "context-policy-v1"
    authorized_confirmers: tuple[str, ...] = ()
    require_evidence_for_confirmation: bool = True
    require_delivery_before_acknowledgement: bool = True

    def __post_init__(self) -> None:
        if not self.policy_version:
            raise ValueError("policy_version is required")
        if not isinstance(self.authorized_confirmers, tuple):
            raise ValueError("authorized_confirmers must be an immutable tuple")
        if len(self.authorized_confirmers) != len(set(self.authorized_confirmers)):
            raise ValueError("authorized confirmer IDs must be unique")


@dataclass(frozen=True, slots=True)
class ParticipantKnowledge:
    context_item_id: str
    participant_id: str
    delivery_status: str = "NOT_DELIVERED"
    acknowledgement_status: str = "NOT_ACKNOWLEDGED"
    willingness_status: str = "UNKNOWN"
    belief_status: str = "UNKNOWN"
    answer_status: str = "UNKNOWN"
    acceptance_status: str = "UNKNOWN"
    confirmation_status: str = "UNKNOWN"
    commitment_status: str = "UNKNOWN"
    evidence_refs: tuple[str, ...] = ()
    latest_event_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ContextSnapshot:
    snapshot_id: str
    snapshot_version: str
    dialogue_id: str
    policy_version: str
    policy_sha256: str
    ordered_event_ids: tuple[str, ...]
    items: tuple[ContextItem, ...]
    participant_knowledge: tuple[ParticipantKnowledge, ...]
    canonical_payload: str
    content_sha256: str

    def __post_init__(self) -> None:
        if not all((self.snapshot_id, self.snapshot_version, self.dialogue_id,
                    self.policy_version, self.policy_sha256, self.canonical_payload)):
            raise ValueError("Context Snapshot identity and canonical payload are required")
        actual = hashlib.sha256(self.canonical_payload.encode("utf-8")).hexdigest()
        if actual != self.content_sha256 or self.snapshot_id != "ctx-" + actual[:24]:
            raise ValueError("Context Snapshot content hash or ID mismatch")
        payload = json.loads(self.canonical_payload)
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
        if payload["items"] != [asdict(item) for item in self.items]:
            raise ValueError("Context Snapshot Items do not match its canonical payload")
        if payload["participant_knowledge"] != [asdict(row) for row in self.participant_knowledge]:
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
    event_order_changed: bool
    policy_version_changed: bool
    policy_inputs_changed: bool
