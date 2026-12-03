"""Context Bridge creation, review, access and explicit knowledge-transfer events."""
from __future__ import annotations

from dataclasses import replace

from .models.context import ContextSnapshot, ParticipantKnowledge
from .models.context_bridge import (
    ContextBridge, ContextBridgeItemPayload, ContextBridgeKnowledgeEvent,
)


def create_context_bridge(
    source_snapshot: ContextSnapshot,
    target_snapshot: ContextSnapshot,
    *,
    context_bridge_id: str,
    bridge_type: str,
    selected_context_item_ids: tuple[str, ...],
    excluded_context_item_ids: tuple[str, ...],
    transformation: str,
    recipient_scope: tuple[str, ...],
    reason: str,
    transformed_summaries: tuple[tuple[str, str], ...] = (),
) -> ContextBridge:
    if source_snapshot.dialogue_id == target_snapshot.dialogue_id:
        raise ValueError("Context Bridge source and target must be distinct Dialogues")
    if not context_bridge_id or not reason:
        raise ValueError("Context Bridge requires explicit identity and reason")
    if not isinstance(selected_context_item_ids, tuple) or not isinstance(excluded_context_item_ids, tuple):
        raise ValueError("selected/excluded Context Item IDs must be immutable tuples")
    source_items = {item.context_item_id: item for item in source_snapshot.items}
    selected = set(selected_context_item_ids)
    excluded = set(excluded_context_item_ids)
    if selected & excluded:
        raise ValueError("selected and excluded Context Items must be disjoint")
    if selected | excluded != set(source_items):
        raise ValueError("every source Snapshot Context Item must be explicitly selected or excluded")
    if any(item_id not in source_items for item_id in selected | excluded):
        raise ValueError("Context Bridge references an Item outside the source Snapshot")
    selected_items = tuple(source_items[item_id] for item_id in selected_context_item_ids)
    source_refs = tuple((item.context_item_id, item.evidence_refs) for item in selected_items)
    return ContextBridge(
        context_bridge_id=context_bridge_id,
        bridge_type=bridge_type,
        source_dialogue_id=source_snapshot.dialogue_id,
        source_dialogue_revision=source_snapshot.dialogue_revision,
        source_snapshot_id=source_snapshot.snapshot_id,
        source_snapshot_sha256=source_snapshot.content_sha256,
        target_dialogue_id=target_snapshot.dialogue_id,
        target_dialogue_revision=target_snapshot.dialogue_revision,
        target_snapshot_id=target_snapshot.snapshot_id,
        target_snapshot_sha256=target_snapshot.content_sha256,
        selected_context_item_ids=selected_context_item_ids,
        excluded_context_item_ids=excluded_context_item_ids,
        selected_items=selected_items,
        transformation=transformation,
        recipient_scope=recipient_scope,
        reason=reason,
        source_refs=source_refs,
        transformed_summaries=transformed_summaries,
    )


def review_context_bridge(
    bridge: ContextBridge,
    *,
    reviewer_id: str,
    evidence_refs: tuple[str, ...],
    approve: bool = False,
) -> ContextBridge:
    if not reviewer_id or not isinstance(evidence_refs, tuple) or not evidence_refs:
        raise ValueError("Bridge review requires a human reviewer and evidence")
    if type(approve) is not bool:
        raise ValueError("Bridge approval decision must be an explicit boolean")
    return replace(
        bridge,
        review_status="APPROVED" if approve else "REVIEWED",
        reviewer_id=reviewer_id,
        review_evidence_refs=evidence_refs,
        research_authorization_ref=None,
        revision=bridge.revision + 1,
    )


def authorize_context_bridge_research_only(
    bridge: ContextBridge,
    *,
    authorization_ref: str,
) -> ContextBridge:
    """Grant explicitly scoped internal Research-only access without claiming Human Review."""
    if bridge.review_status != "NEEDS_REVIEW" or bridge.knowledge_events:
        raise ValueError("Research-only authorization applies only to an unreviewed Bridge without delivery events")
    if not isinstance(authorization_ref, str) or not authorization_ref:
        raise ValueError("Research-only Bridge access requires an explicit Project Owner authorization reference")
    return replace(
        bridge,
        review_status="AI_REVIEWED_RESEARCH_ONLY",
        reviewer_id=None,
        review_evidence_refs=(),
        research_authorization_ref=authorization_ref,
        revision=bridge.revision + 1,
    )


def get_context_bridge_items(
    bridge: ContextBridge,
    *,
    target_snapshot: ContextSnapshot,
    recipient_id: str,
):
    if bridge.review_status not in {"REVIEWED", "APPROVED", "AI_REVIEWED_RESEARCH_ONLY"}:
        raise PermissionError("Context Bridge requires Human Review or explicit Project Owner Research-only authorization before its Items are accessible")
    if (
        target_snapshot.dialogue_id != bridge.target_dialogue_id
        or target_snapshot.dialogue_revision != bridge.target_dialogue_revision
        or target_snapshot.snapshot_id != bridge.target_snapshot_id
        or target_snapshot.content_sha256 != bridge.target_snapshot_sha256
    ):
        raise ValueError("Context Bridge target Snapshot identity/revision/hash does not match")
    if recipient_id not in bridge.recipient_scope:
        raise PermissionError("recipient is outside the explicit Context Bridge access scope")
    if bridge.bridge_type == "REFERENCE_ONLY" or bridge.transformation == "REFERENCE_ONLY":
        return ()
    summaries = dict(bridge.transformed_summaries)
    return tuple(
        ContextBridgeItemPayload(
            source_item=item,
            transformation=bridge.transformation,
            transformed_content=summaries.get(item.context_item_id),
            source_refs=item.evidence_refs,
        )
        for item in bridge.selected_items
    )


def record_context_bridge_delivery(
    bridge: ContextBridge,
    *,
    actor_id: str,
    recipient_id: str,
    evidence_refs: tuple[str, ...],
) -> ContextBridge:
    if bridge.review_status not in {"REVIEWED", "APPROVED"}:
        raise PermissionError("Context Bridge must be reviewed before delivery")
    if recipient_id not in bridge.recipient_scope:
        raise PermissionError("delivery recipient is outside the explicit Bridge recipient scope")
    if not actor_id or not isinstance(evidence_refs, tuple) or not evidence_refs:
        raise ValueError("Bridge delivery requires actor and explicit evidence")
    if any(event.action == "DELIVERED" and event.recipient_id == recipient_id for event in bridge.knowledge_events):
        raise ValueError("Bridge has already been delivered to this recipient")
    event = ContextBridgeKnowledgeEvent(
        event_id=f"{bridge.context_bridge_id}:delivery:{len(bridge.knowledge_events)}",
        sequence_index=len(bridge.knowledge_events),
        action="DELIVERED", actor_id=actor_id, recipient_id=recipient_id,
        evidence_refs=evidence_refs,
    )
    return replace(
        bridge, knowledge_events=bridge.knowledge_events + (event,),
        revision=bridge.revision + 1,
    )


def record_context_bridge_acknowledgement(
    bridge: ContextBridge,
    *,
    recipient_id: str,
    evidence_refs: tuple[str, ...],
) -> ContextBridge:
    if not any(
        event.action == "DELIVERED" and event.recipient_id == recipient_id
        for event in bridge.knowledge_events
    ):
        raise ValueError("Bridge acknowledgement requires prior delivery to the same recipient")
    if any(
        event.action == "ACKNOWLEDGED" and event.recipient_id == recipient_id
        for event in bridge.knowledge_events
    ):
        raise ValueError("Bridge acknowledgement has already been recorded for this recipient")
    if not isinstance(evidence_refs, tuple) or not evidence_refs:
        raise ValueError("Bridge acknowledgement requires explicit recipient evidence")
    event = ContextBridgeKnowledgeEvent(
        event_id=f"{bridge.context_bridge_id}:acknowledgement:{len(bridge.knowledge_events)}",
        sequence_index=len(bridge.knowledge_events),
        action="ACKNOWLEDGED", actor_id=recipient_id, recipient_id=recipient_id,
        evidence_refs=evidence_refs,
    )
    return replace(
        bridge, knowledge_events=bridge.knowledge_events + (event,),
        revision=bridge.revision + 1,
    )



def context_bridge_participant_knowledge(
    bridge: ContextBridge,
) -> tuple[ParticipantKnowledge, ...]:
    """Project only evidenced Bridge communication; delivery/ack never imply knowledge or acceptance."""
    rows: list[ParticipantKnowledge] = []
    for item_id in bridge.selected_context_item_ids:
        for recipient_id in bridge.recipient_scope:
            events = tuple(
                event for event in bridge.knowledge_events
                if event.recipient_id == recipient_id
            )
            delivered = any(event.action == "DELIVERED" for event in events)
            acknowledged = any(event.action == "ACKNOWLEDGED" for event in events)
            rows.append(ParticipantKnowledge(
                context_item_id=item_id,
                participant_id=recipient_id,
                delivery_status="DELIVERED" if delivered else "NOT_DELIVERED",
                communication_status="COMMUNICATED_TO" if delivered else "NOT_COMMUNICATED",
                acknowledgement_status="ACKNOWLEDGED" if acknowledged else "NOT_ACKNOWLEDGED",
                knowledge_status="UNKNOWN_TO",
                belief_status="UNKNOWN",
                acceptance_status="UNKNOWN",
                confirmation_status="UNKNOWN",
                evidence_refs=tuple(dict.fromkeys(
                    ref for event in events for ref in event.evidence_refs
                )),
                latest_event_ids=tuple(event.event_id for event in events),
            ))
    return tuple(rows)
