import unittest
from dataclasses import replace

from research.ecp_mc.context_engine import (
    append_context_event, build_context_snapshot, create_context_state,
    register_context_item, resolve_context_referent,
)
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent
from research.ecp_mc.dependency_tracker import add_dependency, create_dependency_state
from research.ecp_mc.context_engine import invalidate_context_dependents


def add_item(state, item, sequence):
    event = ContextStatusEvent(
        event_id=f"event-{sequence}",
        dialogue_id=item.dialogue_id,
        sequence_index=sequence,
        context_item_id=item.context_item_id,
        actor_id=item.actor_id,
        action="ASSERT",
        target_id=item.target,
        scope=item.scope,
        evidence_refs=item.evidence_refs,
        previous_status=None,
        new_status="ASSERTED",
        status_scope="PARTICIPANT_SPECIFIC",
        source_turn_id=item.source_turn_id,
        source_pattern_id=item.source_pattern_id,
        source_segment_ids=item.source_segment_ids,
    )
    return register_context_item(state, item, event, expected_revision=state.revision)


def referent_item(item_id, referent_id, value, scope_type="DIALOGUE_LOCAL"):
    return ContextItem(
        context_item_id=item_id,
        dialogue_id="dialogue-1",
        proposition_type="entity_reference",
        actor_id="speaker-a",
        action="identify",
        target=value,
        recipient_id=None,
        scope="dialogue-1",
        evidence_refs=(f"source:{item_id}",),
        status="ASSERTED",
        initial_context=True,
        kind="REFERENT",
        referent_id=referent_id,
        subject="meeting_place",
        predicate="located_at",
        value=value,
        scope_type=scope_type,
    )


class ContextLifecycleTests(unittest.TestCase):
    def test_referent_resolves_only_from_the_supplied_snapshot(self):
        state = create_context_state("dialogue-1", "dialogue-r7")
        item = referent_item("ctx-library", "entity:meeting-place", "library")
        state = add_item(state, item, 0)
        snapshot = build_context_snapshot(state, ContextPolicy())

        result = resolve_context_referent(snapshot, "entity:meeting-place")

        self.assertEqual(result.status, "RESOLVED")
        self.assertEqual(result.dialogue_revision, "dialogue-r7")
        self.assertEqual(result.candidate_context_item_ids, ("ctx-library",))
        self.assertEqual(result.resolved_value, "library")
        self.assertEqual(result.evidence_refs, ("source:ctx-library",))
        self.assertEqual(result.candidate_lifecycle_statuses, (("ctx-library", "ASSERTED"),))

    def test_missing_referent_does_not_trigger_transcript_fallback(self):
        state = create_context_state("dialogue-1")
        snapshot = build_context_snapshot(state, ContextPolicy())

        result = resolve_context_referent(snapshot, "entity:not-in-context")

        self.assertEqual(result.status, "NOT_FOUND")
        self.assertEqual(result.candidate_context_item_ids, ())
        self.assertIsNone(result.resolved_value)

    def test_thread_shared_item_requires_explicit_access_list(self):
        state = create_context_state("dialogue-1")
        item = referent_item(
            "ctx-bridged-library", "entity:meeting-place", "library",
            scope_type="THREAD_SHARED",
        )
        state = add_item(state, item, 0)
        snapshot = build_context_snapshot(state, ContextPolicy())

        hidden = resolve_context_referent(snapshot, "entity:meeting-place")
        visible = resolve_context_referent(
            snapshot, "entity:meeting-place",
            accessible_context_item_ids=("ctx-bridged-library",),
        )

        self.assertEqual(hidden.status, "NOT_FOUND")
        self.assertEqual(visible.status, "RESOLVED")
        self.assertEqual(visible.resolved_value, "library")

    def test_conflicting_values_for_same_referent_are_ambiguous(self):
        state = create_context_state("dialogue-1")
        state = add_item(
            state, referent_item("ctx-place-a", "entity:meeting-place", "library"), 0,
        )
        state = add_item(
            state, referent_item("ctx-place-b", "entity:meeting-place", "station"), 1,
        )
        snapshot = build_context_snapshot(state, ContextPolicy())

        result = resolve_context_referent(snapshot, "entity:meeting-place")

        self.assertEqual(result.status, "AMBIGUOUS")
        self.assertEqual(
            result.candidate_context_item_ids,
            ("ctx-place-a", "ctx-place-b"),
        )
        self.assertIsNone(result.resolved_value)

    def test_stale_referent_requires_dependency_review_before_resolution(self):
        state = create_context_state("dialogue-1")
        referent = referent_item("ctx-library", "entity:meeting-place", "library")
        state = add_item(state, referent, 0)
        trigger = ContextItem(
            context_item_id="ctx-trigger", dialogue_id="dialogue-1",
            proposition_type="schedule", actor_id="speaker-a", action="revise",
            target="meeting proposal", recipient_id=None, scope="dialogue-1",
            evidence_refs=("source:trigger",), status="ASSERTED",
            initial_context=True,
        )
        state = add_item(state, trigger, 1)
        dependencies = create_dependency_state(("ctx-trigger", "ctx-library"))
        dependencies = add_dependency(
            dependencies, "ctx-trigger", "ctx-library", expected_revision=0,
        )
        state, dependencies = invalidate_context_dependents(
            state, dependencies, ("ctx-trigger",),
            expected_context_revision=2, expected_dependency_revision=1,
            impact_known=False,
        )
        snapshot = build_context_snapshot(state, ContextPolicy())
        result = resolve_context_referent(snapshot, "entity:meeting-place")
        self.assertEqual(result.status, "STALE_REVIEW_REQUIRED")
        self.assertEqual(result.candidate_lifecycle_statuses, (("ctx-library", "ASSERTED"),))
        self.assertIsNone(result.resolved_value)

    def test_declined_retracted_superseded_and_unresolved_referents_are_not_current(self):
        transitions = (
            ("ACCEPT", "DECLINED", {"acceptance_value": "DECLINED"}),
            ("RETRACT", "RETRACTED", {}),
            ("SUPERSEDE", "SUPERSEDED", {}),
            ("MARK_UNRESOLVED", "UNRESOLVED", {}),
        )
        for index, (action, new_status, extra) in enumerate(transitions):
            with self.subTest(status=new_status):
                state = create_context_state("dialogue-1")
                item = referent_item(
                    f"ctx-not-current-{index}",
                    "entity:meeting-place",
                    "former-place",
                )
                state = add_item(state, item, 0)
                transition = replace(
                    state.events[0],
                    event_id=f"event-transition-{index}",
                    sequence_index=1,
                    action=action,
                    previous_status="ASSERTED",
                    new_status=new_status,
                    **extra,
                )
                state = append_context_event(
                    state, transition, expected_revision=1,
                    policy=ContextPolicy(),
                )
                snapshot = build_context_snapshot(state, ContextPolicy())
                result = resolve_context_referent(
                    snapshot, "entity:meeting-place",
                )
                self.assertEqual(result.status, "NOT_CURRENT")
                self.assertEqual(
                    result.candidate_lifecycle_statuses,
                    ((f"ctx-not-current-{index}", new_status),),
                )
                self.assertIsNone(result.resolved_value)

    def test_access_list_must_reference_items_in_exact_snapshot(self):
        state = create_context_state("dialogue-1")
        snapshot = build_context_snapshot(state, ContextPolicy())

        with self.assertRaises(ValueError):
            resolve_context_referent(
                snapshot, "entity:meeting-place",
                accessible_context_item_ids=("not-in-snapshot",),
            )


if __name__ == "__main__":
    unittest.main()
