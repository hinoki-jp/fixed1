import unittest

from research.ecp_mc.context_bridge import (
    context_bridge_participant_knowledge, create_context_bridge, get_context_bridge_items,
    record_context_bridge_acknowledgement, record_context_bridge_delivery,
    review_context_bridge,
)
from research.ecp_mc.context_engine import (
    build_context_snapshot, create_context_state, register_context_item,
)
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent


def make_snapshot(dialogue_id, revision, items=()):
    state = create_context_state(dialogue_id, revision)
    for index, item in enumerate(items):
        event = ContextStatusEvent(
            event_id=f"{dialogue_id}:event:{index}",
            dialogue_id=dialogue_id,
            sequence_index=index,
            context_item_id=item.context_item_id,
            actor_id=item.actor_id,
            action="PROPOSE",
            target_id=item.target,
            recipient_id=item.recipient_id,
            scope=item.scope,
            evidence_refs=item.evidence_refs,
            new_status="PROPOSED",
            status_scope="PARTICIPANT_SPECIFIC",
            source_turn_id=item.source_turn_id,
            source_pattern_id=item.source_pattern_id,
        )
        state = register_context_item(state, item, event, expected_revision=state.revision)
    return build_context_snapshot(state, ContextPolicy())


def context_item(item_id, target):
    return ContextItem(
        context_item_id=item_id,
        dialogue_id="dialogue-source",
        proposition_type="schedule",
        actor_id="speaker-a",
        action="propose",
        target=target,
        recipient_id="speaker-b",
        scope="dialogue-source",
        evidence_refs=(f"source:{item_id}",),
        source_turn_id=f"turn:{item_id}",
        status="PROPOSED",
    )


class ContextBridgeTests(unittest.TestCase):
    def _bridge(self):
        source = make_snapshot(
            "dialogue-source", "r7",
            (context_item("ctx-share", "Sunday"), context_item("ctx-private", "home address")),
        )
        target = make_snapshot("dialogue-target", "r2")
        bridge = create_context_bridge(
            source, target,
            context_bridge_id="bridge-1",
            bridge_type="HANDOFF",
            selected_context_item_ids=("ctx-share",),
            excluded_context_item_ids=("ctx-private",),
            transformation="PARTICIPANT_HANDOFF",
            recipient_scope=("participant-b",),
            reason="Explicitly hand off the proposed meeting day",
        )
        return source, target, bridge

    def test_bridge_selects_only_explicit_items_and_preserves_source_status(self):
        source, target, bridge = self._bridge()
        with self.assertRaises(PermissionError):
            get_context_bridge_items(
                bridge, target_snapshot=target, recipient_id="participant-b",
            )
        reviewed = review_context_bridge(
            bridge, reviewer_id="human-reviewer",
            evidence_refs=("bridge-review:1",),
        )
        selected = get_context_bridge_items(
            reviewed, target_snapshot=target, recipient_id="participant-b",
        )
        self.assertEqual(tuple(item.context_item_id for item in selected), ("ctx-share",))
        self.assertEqual(selected[0].status, "PROPOSED")
        self.assertEqual(selected[0].target, "Sunday")
        self.assertEqual(selected[0].dialogue_id, "dialogue-source")
        self.assertEqual(reviewed.excluded_context_item_ids, ("ctx-private",))
        self.assertEqual(reviewed.source_snapshot_id, source.snapshot_id)
        self.assertEqual(reviewed.target_dialogue_revision, target.dialogue_revision)
        self.assertEqual(reviewed.knowledge_transfer_status, "NONE")

    def test_bridge_visibility_does_not_create_delivery_or_participant_knowledge(self):
        _, target, bridge = self._bridge()
        reviewed = review_context_bridge(
            bridge, reviewer_id="human-reviewer",
            evidence_refs=("bridge-review:2",), approve=True,
        )
        get_context_bridge_items(
            reviewed, target_snapshot=target, recipient_id="participant-b",
        )
        self.assertEqual(reviewed.knowledge_events, ())
        self.assertEqual(reviewed.knowledge_transfer_status, "NONE")
        self.assertEqual(target.participant_knowledge, ())
        row = context_bridge_participant_knowledge(reviewed)[0]
        self.assertEqual(row.delivery_status, "NOT_DELIVERED")
        self.assertEqual(row.communication_status, "NOT_COMMUNICATED")
        self.assertEqual(row.acknowledgement_status, "NOT_ACKNOWLEDGED")
        self.assertEqual(row.knowledge_status, "UNKNOWN_TO")

    def test_delivery_and_acknowledgement_require_separate_evidence(self):
        _, _, bridge = self._bridge()
        reviewed = review_context_bridge(
            bridge, reviewer_id="human-reviewer",
            evidence_refs=("bridge-review:3",),
        )
        with self.assertRaises(ValueError):
            record_context_bridge_acknowledgement(
                reviewed, recipient_id="participant-b",
                evidence_refs=("ack:too-early",),
            )
        delivered = record_context_bridge_delivery(
            reviewed, actor_id="speaker-a", recipient_id="participant-b",
            evidence_refs=("delivery:message-9",),
        )
        self.assertEqual(delivered.knowledge_transfer_status, "DELIVERED")
        delivered_row = context_bridge_participant_knowledge(delivered)[0]
        self.assertEqual(delivered_row.delivery_status, "DELIVERED")
        self.assertEqual(delivered_row.communication_status, "COMMUNICATED_TO")
        self.assertEqual(delivered_row.acknowledgement_status, "NOT_ACKNOWLEDGED")
        self.assertEqual(delivered_row.knowledge_status, "UNKNOWN_TO")
        self.assertEqual(delivered_row.belief_status, "UNKNOWN")
        self.assertEqual(delivered_row.acceptance_status, "UNKNOWN")
        acknowledged = record_context_bridge_acknowledgement(
            delivered, recipient_id="participant-b",
            evidence_refs=("ack:reply-10",),
        )
        self.assertEqual(acknowledged.knowledge_transfer_status, "ACKNOWLEDGED")
        acknowledged_row = context_bridge_participant_knowledge(acknowledged)[0]
        self.assertEqual(acknowledged_row.acknowledgement_status, "ACKNOWLEDGED")
        self.assertEqual(acknowledged_row.knowledge_status, "UNKNOWN_TO")
        self.assertEqual(acknowledged_row.acceptance_status, "UNKNOWN")
        self.assertEqual(
            tuple(event.action for event in acknowledged.knowledge_events),
            ("DELIVERED", "ACKNOWLEDGED"),
        )
        self.assertEqual(
            tuple(event.evidence_refs for event in acknowledged.knowledge_events),
            (("delivery:message-9",), ("ack:reply-10",)),
        )

    def test_bridge_rejects_wrong_target_revision_and_out_of_scope_recipient(self):
        _, target, bridge = self._bridge()
        reviewed = review_context_bridge(
            bridge, reviewer_id="human-reviewer",
            evidence_refs=("bridge-review:4",),
        )
        wrong_revision = make_snapshot("dialogue-target", "r3")
        wrong_hash_same_revision = build_context_snapshot(
            create_context_state("dialogue-target", "r2"),
            ContextPolicy(policy_version="context-policy-v2"),
        )
        with self.assertRaises(ValueError):
            get_context_bridge_items(
                reviewed, target_snapshot=wrong_revision,
                recipient_id="participant-b",
            )
        with self.assertRaises(ValueError):
            get_context_bridge_items(
                reviewed, target_snapshot=wrong_hash_same_revision,
                recipient_id="participant-b",
            )
        with self.assertRaises(PermissionError):
            get_context_bridge_items(
                reviewed, target_snapshot=target,
                recipient_id="participant-c",
            )

    def test_reference_only_bridge_does_not_carry_context_items(self):
        source = make_snapshot(
            "dialogue-source", "r7", (context_item("ctx-share", "Sunday"),),
        )
        target = make_snapshot("dialogue-target", "r2")
        bridge = create_context_bridge(
            source, target,
            context_bridge_id="bridge-reference",
            bridge_type="REFERENCE_ONLY",
            selected_context_item_ids=(),
            excluded_context_item_ids=("ctx-share",),
            transformation="REFERENCE_ONLY",
            recipient_scope=("participant-b",),
            reason="Reference the earlier Dialogue without carrying Local Context",
        )
        reviewed = review_context_bridge(
            bridge, reviewer_id="human-reviewer",
            evidence_refs=("bridge-review:5",),
        )
        self.assertEqual(
            get_context_bridge_items(
                reviewed, target_snapshot=target, recipient_id="participant-b",
            ),
            (),
        )

    def test_summary_transfer_requires_explicit_source_mapped_summary_and_preserves_status(self):
        source, target, _ = self._bridge()
        with self.assertRaises(ValueError):
            create_context_bridge(
                source, target,
                context_bridge_id="bridge-summary-missing",
                bridge_type="SUMMARY_TRANSFER",
                selected_context_item_ids=("ctx-share",),
                excluded_context_item_ids=("ctx-private",),
                transformation="SUMMARIZED",
                recipient_scope=("participant-b",),
                reason="A summary cannot be inferred from source text",
            )
        bridge = create_context_bridge(
            source, target,
            context_bridge_id="bridge-summary",
            bridge_type="SUMMARY_TRANSFER",
            selected_context_item_ids=("ctx-share",),
            excluded_context_item_ids=("ctx-private",),
            transformation="SUMMARIZED",
            recipient_scope=("participant-b",),
            reason="Transfer an explicitly reviewed summary",
            transformed_summaries=(("ctx-share", "A proposed meeting day, not an accepted plan."),),
        )
        reviewed = review_context_bridge(
            bridge, reviewer_id="human-reviewer",
            evidence_refs=("bridge-summary-review:1",),
        )
        payload = get_context_bridge_items(
            reviewed, target_snapshot=target, recipient_id="participant-b",
        )[0]
        self.assertEqual(payload.transformed_content, "A proposed meeting day, not an accepted plan.")
        self.assertEqual(payload.source_item.target, "Sunday")
        self.assertEqual(payload.status, "PROPOSED")
        self.assertEqual(payload.source_refs, ("source:ctx-share",))

    def test_bridge_requires_explicit_selection_or_exclusion_for_every_source_item(self):
        source, target, _ = self._bridge()
        with self.assertRaises(ValueError):
            create_context_bridge(
                source, target,
                context_bridge_id="bridge-incomplete",
                bridge_type="HANDOFF",
                selected_context_item_ids=("ctx-share",),
                excluded_context_item_ids=(),
                transformation="PARTICIPANT_HANDOFF",
                recipient_scope=("participant-b",),
                reason="Incomplete selection must fail closed",
            )


if __name__ == "__main__":
    unittest.main()
