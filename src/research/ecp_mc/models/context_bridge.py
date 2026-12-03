"""Immutable, revision-pinned Context Bridge records."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Literal

from .context import ContextItem

BridgeType = Literal[
    "CONTINUATION", "HANDOFF", "RELATIONSHIP_CONTEXT", "REFERENCE_ONLY", "BRANCH", "SUMMARY_TRANSFER",
]
BridgeTransformation = Literal[
    "EXACT_CARRY", "SUMMARIZED", "PARTICIPANT_HANDOFF", "REFERENCE_ONLY",
]
BridgeKnowledgeAction = Literal["DELIVERED", "ACKNOWLEDGED"]


@dataclass(frozen=True, slots=True)
class ContextBridgeKnowledgeEvent:
    event_id: str
    sequence_index: int
    action: BridgeKnowledgeAction
    actor_id: str
    recipient_id: str
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        if not all((self.event_id, self.actor_id, self.recipient_id)):
            raise ValueError("Bridge knowledge events require event, actor and recipient identities")
        if isinstance(self.sequence_index, bool) or not isinstance(self.sequence_index, int) or self.sequence_index < 0:
            raise ValueError("Bridge knowledge event sequence must be a non-negative integer")
        if self.action not in {"DELIVERED", "ACKNOWLEDGED"}:
            raise ValueError("unsupported Bridge knowledge event action")
        if self.action == "ACKNOWLEDGED" and self.actor_id != self.recipient_id:
            raise ValueError("Bridge acknowledgement must be attributed to the acknowledging recipient")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("Bridge delivery/acknowledgement requires immutable evidence references")
        if any(not isinstance(value, str) or not value for value in self.evidence_refs):
            raise ValueError("Bridge knowledge evidence references must be non-empty strings")


@dataclass(frozen=True, slots=True)
class ContextBridgeItemPayload:
    source_item: ContextItem
    transformation: BridgeTransformation
    transformed_content: str | None
    source_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.transformation not in {"EXACT_CARRY", "SUMMARIZED", "PARTICIPANT_HANDOFF"}:
            raise ValueError("Bridge Item payload requires a Context-carrying transformation")
        if self.transformation == "SUMMARIZED" and (
            not isinstance(self.transformed_content, str) or not self.transformed_content
        ):
            raise ValueError("summarized Bridge Item requires explicit transformed content")
        if self.transformation != "SUMMARIZED" and self.transformed_content is not None:
            raise ValueError("only summarized Bridge Items may carry transformed content")
        if not isinstance(self.source_refs, tuple) or self.source_refs != self.source_item.evidence_refs:
            raise ValueError("Bridge Item payload must preserve exact source evidence")

    @property
    def context_item_id(self) -> str:
        return self.source_item.context_item_id

    @property
    def status(self) -> str:
        return self.source_item.status

    @property
    def target(self) -> str:
        return self.transformed_content if self.transformed_content is not None else self.source_item.target

    @property
    def dialogue_id(self) -> str:
        return self.source_item.dialogue_id

    @property
    def source_pattern_id(self) -> str | None:
        return self.source_item.source_pattern_id

    @property
    def source_segment_ids(self) -> tuple[str, ...]:
        return self.source_item.source_segment_ids

    @property
    def source_turn_id(self) -> str | None:
        return self.source_item.source_turn_id


@dataclass(frozen=True, slots=True)
class ContextBridge:
    context_bridge_id: str
    bridge_type: BridgeType
    source_dialogue_id: str
    source_dialogue_revision: str
    source_snapshot_id: str
    source_snapshot_sha256: str
    target_dialogue_id: str
    target_dialogue_revision: str
    target_snapshot_id: str
    target_snapshot_sha256: str
    selected_context_item_ids: tuple[str, ...]
    excluded_context_item_ids: tuple[str, ...]
    selected_items: tuple[ContextItem, ...]
    transformation: BridgeTransformation
    recipient_scope: tuple[str, ...]
    reason: str
    source_refs: tuple[tuple[str, tuple[str, ...]], ...]
    transformed_summaries: tuple[tuple[str, str], ...] = ()
    review_status: str = "NEEDS_REVIEW"
    reviewer_id: str | None = None
    review_evidence_refs: tuple[str, ...] = ()
    research_authorization_ref: str | None = None
    knowledge_events: tuple[ContextBridgeKnowledgeEvent, ...] = ()
    revision: int = 1

    def __post_init__(self) -> None:
        required = (
            self.context_bridge_id, self.source_dialogue_id,
            self.source_dialogue_revision, self.source_snapshot_id,
            self.source_snapshot_sha256, self.target_dialogue_id,
            self.target_dialogue_revision, self.target_snapshot_id,
            self.target_snapshot_sha256, self.reason,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("Context Bridge requires exact source/target identities, revisions and reason")
        if (len(self.source_snapshot_sha256) != 64
                or any(char not in "0123456789abcdef" for char in self.source_snapshot_sha256)):
            raise ValueError("Context Bridge source Snapshot hash must be a lowercase SHA-256 digest")
        if (len(self.target_snapshot_sha256) != 64
                or any(char not in "0123456789abcdef" for char in self.target_snapshot_sha256)):
            raise ValueError("Context Bridge target Snapshot hash must be a lowercase SHA-256 digest")
        if self.source_dialogue_id == self.target_dialogue_id:
            raise ValueError("Context Bridge must connect distinct Dialogues")
        if self.bridge_type not in {"CONTINUATION", "HANDOFF", "RELATIONSHIP_CONTEXT", "REFERENCE_ONLY", "BRANCH", "SUMMARY_TRANSFER"}:
            raise ValueError("unsupported Context Bridge relationship type")
        if self.bridge_type == "RELATIONSHIP_CONTEXT" and (
            self.transformation != "EXACT_CARRY" or not self.selected_context_item_ids
        ):
            raise ValueError("RELATIONSHIP_CONTEXT requires one or more explicitly selected Items carried without transformation")
        if self.transformation not in {"EXACT_CARRY", "SUMMARIZED", "PARTICIPANT_HANDOFF", "REFERENCE_ONLY"}:
            raise ValueError("unsupported Context Bridge transformation")
        if self.bridge_type == "REFERENCE_ONLY" and self.selected_context_item_ids:
            raise ValueError("REFERENCE_ONLY Bridge cannot carry Context Items")
        if self.transformation == "REFERENCE_ONLY" and self.selected_context_item_ids:
            raise ValueError("REFERENCE_ONLY transformation cannot carry Context Items")
        if not isinstance(self.transformed_summaries, tuple):
            raise ValueError("Bridge transformed summaries must be an immutable tuple")
        if self.transformation == "SUMMARIZED":
            if self.bridge_type != "SUMMARY_TRANSFER":
                raise ValueError("SUMMARIZED transformation requires SUMMARY_TRANSFER Bridge type")
            if any(not isinstance(row, tuple) or len(row) != 2
                   or not isinstance(row[0], str) or not row[0]
                   or not isinstance(row[1], str) or not row[1]
                   for row in self.transformed_summaries):
                raise ValueError("Bridge summaries must be immutable non-empty Item/content pairs")
            if tuple(row[0] for row in self.transformed_summaries) != self.selected_context_item_ids:
                raise ValueError("every summarized selected Item requires one explicit source-mapped summary")
        elif self.transformed_summaries:
            raise ValueError("transformed summaries are only valid for SUMMARIZED Bridges")
        if self.bridge_type == "SUMMARY_TRANSFER" and self.transformation != "SUMMARIZED":
            raise ValueError("SUMMARY_TRANSFER Bridge requires an explicit SUMMARIZED transformation")
        if (self.bridge_type == "REFERENCE_ONLY") != (self.transformation == "REFERENCE_ONLY"):
            raise ValueError("REFERENCE_ONLY Bridge type and transformation must be paired")
        if (not isinstance(self.selected_context_item_ids, tuple)
                or not isinstance(self.excluded_context_item_ids, tuple)
                or not isinstance(self.selected_items, tuple)
                or not isinstance(self.recipient_scope, tuple)
                or not isinstance(self.source_refs, tuple)
                or not isinstance(self.transformed_summaries, tuple)
                or not isinstance(self.knowledge_events, tuple)
                or not isinstance(self.review_evidence_refs, tuple)):
            raise ValueError("Context Bridge collections must be immutable tuples")
        if any(not isinstance(value, str) or not value for value in (
            self.selected_context_item_ids + self.excluded_context_item_ids + self.recipient_scope
        )):
            raise ValueError("Context Bridge Item and recipient IDs must be non-empty strings")
        if len(self.selected_context_item_ids) != len(set(self.selected_context_item_ids)):
            raise ValueError("selected Context Item IDs must be unique")
        if len(self.excluded_context_item_ids) != len(set(self.excluded_context_item_ids)):
            raise ValueError("excluded Context Item IDs must be unique")
        if set(self.selected_context_item_ids) & set(self.excluded_context_item_ids):
            raise ValueError("a Context Item cannot be both selected and excluded")
        if len(self.recipient_scope) != len(set(self.recipient_scope)):
            raise ValueError("Context Bridge recipient scope must be unique")
        if tuple(item.context_item_id for item in self.selected_items) != self.selected_context_item_ids:
            raise ValueError("Bridge selected Item snapshots must exactly match selected IDs and order")
        if any(item.dialogue_id != self.source_dialogue_id for item in self.selected_items):
            raise ValueError("Bridge selected Items must retain their source Dialogue identity")
        if any(item.staleness_status in {"STALE", "STALE_REVIEW_REQUIRED"} for item in self.selected_items):
            raise ValueError("stale Context Items cannot be carried through a Context Bridge")
        if any(not isinstance(row, tuple) or len(row) != 2 for row in self.source_refs):
            raise ValueError("Bridge source references must be immutable Item/evidence pairs")
        source_ref_ids = tuple(row[0] for row in self.source_refs)
        if source_ref_ids != self.selected_context_item_ids:
            raise ValueError("Bridge source references must map every selected Item in exact order")
        for item_id, refs in self.source_refs:
            item = next(value for value in self.selected_items if value.context_item_id == item_id)
            if (not isinstance(refs, tuple) or not refs or refs != item.evidence_refs
                    or any(not isinstance(value, str) or not value for value in refs)):
                raise ValueError("Bridge source references must preserve each selected Item's evidence")
        if self.selected_context_item_ids and not self.recipient_scope:
            raise ValueError("carried Context Items require an explicit recipient scope")
        if self.review_status not in {
            "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
            "AI_REVIEWED_RESEARCH_ONLY",
        }:
            raise ValueError("unsupported Context Bridge review status")
        if self.review_status in {"REVIEWED", "APPROVED"}:
            if not self.reviewer_id or not self.review_evidence_refs:
                raise ValueError("reviewed Context Bridge requires human reviewer and evidence")
        if self.review_status == "AI_REVIEWED_RESEARCH_ONLY":
            if (not isinstance(self.research_authorization_ref, str) or not self.research_authorization_ref
                    or self.reviewer_id is not None or self.review_evidence_refs):
                raise ValueError("Research-only Bridge access requires explicit owner authorization and cannot claim human review")
        elif self.research_authorization_ref is not None:
            raise ValueError("research authorization reference is only valid for AI_REVIEWED_RESEARCH_ONLY Bridges")
        if any(not isinstance(value, str) or not value for value in self.review_evidence_refs):
            raise ValueError("Bridge review evidence references must be non-empty strings")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("Context Bridge revision must be a positive integer")
        if self.knowledge_events and self.review_status not in {"REVIEWED", "APPROVED"}:
            raise ValueError("Bridge delivery/acknowledgement events require a reviewed Bridge")
        if tuple(event.sequence_index for event in self.knowledge_events) != tuple(range(len(self.knowledge_events))):
            raise ValueError("Bridge knowledge event sequence must be contiguous and ordered")
        if any(event.recipient_id not in self.recipient_scope for event in self.knowledge_events):
            raise ValueError("Bridge knowledge event recipient is outside the explicit recipient scope")
        delivered: set[str] = set()
        acknowledged: set[str] = set()
        for event in self.knowledge_events:
            if event.action == "DELIVERED":
                if event.recipient_id in delivered:
                    raise ValueError("Bridge cannot record duplicate delivery to one recipient")
                delivered.add(event.recipient_id)
            elif event.action == "ACKNOWLEDGED":
                if event.recipient_id not in delivered:
                    raise ValueError("Bridge acknowledgement requires prior delivery to the same recipient")
                if event.recipient_id in acknowledged:
                    raise ValueError("Bridge cannot record duplicate acknowledgement for one recipient")
                acknowledged.add(event.recipient_id)

    @property
    def content_sha256(self) -> str:
        payload = json.dumps(
            asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @property
    def knowledge_transfer_status(self) -> str:
        if any(event.action == "ACKNOWLEDGED" for event in self.knowledge_events):
            return "ACKNOWLEDGED"
        if any(event.action == "DELIVERED" for event in self.knowledge_events):
            return "DELIVERED"
        return "NONE"
