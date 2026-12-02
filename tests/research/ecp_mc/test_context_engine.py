import unittest

from research.ecp_mc.context_engine import (
    append_context_event, build_context_snapshot, context_delta,
    create_context_state, register_context_item,
)
from research.ecp_mc.models.context import (
    ContextItem, ContextPolicy, ContextStatusEvent,
)


def item():
    return ContextItem(
        context_item_id="ctx-item-1", dialogue_id="dialogue-1",
        proposition_type="schedule", actor_id="speaker-a", action="meet",
        target="library", recipient_id="speaker-b", scope="dialogue-1",
        evidence_refs=("source:turn-1",), source_turn_id="turn-1",
    )


def event(event_id, sequence, actor, action, **kwargs):
    return ContextStatusEvent(
        event_id=event_id, dialogue_id="dialogue-1", sequence_index=sequence,
        context_item_id="ctx-item-1", actor_id=actor, action=action,
        target_id=kwargs.pop("target_id", "library"),
        scope=kwargs.pop("scope", "dialogue-1"), **kwargs,
    )


class ContextEngineTests(unittest.TestCase):
    def _state(self):
        state = create_context_state("dialogue-1")
        proposal = event("e0", 0, "speaker-a", "PROPOSE", recipient_id="speaker-b")
        return register_context_item(state, item(), proposal, expected_revision=0)

    def test_delivery_acknowledgement_belief_and_acceptance_are_separate(self):
        state = self._state()
        policy = ContextPolicy()
        state = append_context_event(
            state, event("e1", 1, "speaker-a", "DELIVER", recipient_id="speaker-b",
                         evidence_refs=("message:1",)),
            expected_revision=1, policy=policy,
        )
        state = append_context_event(
            state, event("e2", 2, "speaker-b", "ACKNOWLEDGE", recipient_id="speaker-b"),
            expected_revision=2, policy=policy,
        )
        delivered = build_context_snapshot(state, policy)
        b = next(row for row in delivered.participant_knowledge if row.participant_id == "speaker-b")
        self.assertEqual(b.delivery_status, "DELIVERED")
        self.assertEqual(b.acknowledgement_status, "ACKNOWLEDGED")
        self.assertEqual(b.belief_status, "UNKNOWN")
        self.assertEqual(b.acceptance_status, "UNKNOWN")

        state = append_context_event(
            state, event("e3", 3, "speaker-b", "BELIEVE", belief_value="DOUBTS"),
            expected_revision=3, policy=policy,
        )
        state = append_context_event(
            state, event("e4", 4, "speaker-b", "ACCEPT", acceptance_value="ACCEPTED"),
            expected_revision=4, policy=policy,
        )
        snapshot = build_context_snapshot(state, policy)
        b = next(row for row in snapshot.participant_knowledge if row.participant_id == "speaker-b")
        self.assertEqual(b.belief_status, "DOUBTS")
        self.assertEqual(b.acceptance_status, "ACCEPTED")
        self.assertEqual(snapshot.items[0].status, "PROPOSED")

    def test_acknowledgement_without_delivery_is_rejected(self):
        state = self._state()
        with self.assertRaises(ValueError):
            append_context_event(
                state, event("e1", 1, "speaker-b", "ACKNOWLEDGE", recipient_id="speaker-b"),
                expected_revision=1, policy=ContextPolicy(),
            )

    def test_context_confirmation_requires_authority_and_evidence(self):
        state = self._state()
        policy = ContextPolicy(authorized_confirmers=("reviewer",))
        with self.assertRaises(PermissionError):
            append_context_event(
                state, event("e1", 1, "speaker-b", "CONFIRM", evidence_refs=("turn:2",)),
                expected_revision=1, policy=policy,
            )
        with self.assertRaises(ValueError):
            append_context_event(
                state, event("e1", 1, "reviewer", "CONFIRM"),
                expected_revision=1, policy=policy,
            )
        state = append_context_event(
            state, event("e1", 1, "reviewer", "CONFIRM", evidence_refs=("review:1",)),
            expected_revision=1, policy=policy,
        )
        snapshot = build_context_snapshot(state, policy)
        self.assertEqual(snapshot.items[0].status, "CONFIRMED")
        reviewer = next(row for row in snapshot.participant_knowledge if row.participant_id == "reviewer")
        self.assertEqual(reviewer.confirmation_status, "CONFIRMED")

    def test_snapshot_is_deterministic_and_policy_inputs_are_versioned(self):
        state = self._state()
        one = build_context_snapshot(state, ContextPolicy())
        two = build_context_snapshot(state, ContextPolicy())
        self.assertEqual(one.snapshot_id, two.snapshot_id)
        self.assertEqual(one.content_sha256, two.content_sha256)
        changed_policy = build_context_snapshot(state, ContextPolicy(policy_version="v2"))
        self.assertNotEqual(one.snapshot_id, changed_policy.snapshot_id)

    def test_delta_reports_only_changed_items_and_participant_knowledge(self):
        state = self._state()
        policy = ContextPolicy()
        before = build_context_snapshot(state, policy)
        state = append_context_event(
            state, event("e1", 1, "speaker-a", "DELIVER", recipient_id="speaker-b"),
            expected_revision=1, policy=policy,
        )
        after = build_context_snapshot(state, policy)
        delta = context_delta(before, after)
        self.assertEqual(delta.changed_item_ids, ())
        self.assertIn(("ctx-item-1", "speaker-b"), delta.changed_participant_knowledge)

    def test_rejects_stale_revision_and_ambiguous_event_scope(self):
        state = self._state()
        with self.assertRaises(ValueError):
            append_context_event(
                state, event("e1", 1, "speaker-a", "DELIVER", recipient_id="speaker-b"),
                expected_revision=0, policy=ContextPolicy(),
            )
        with self.assertRaises(ValueError):
            ContextStatusEvent(
                event_id="bad", dialogue_id="dialogue-1", sequence_index=1,
                context_item_id="ctx-item-1", actor_id="speaker-a", action="QUALIFY",
            )


if __name__ == "__main__":
    unittest.main()
