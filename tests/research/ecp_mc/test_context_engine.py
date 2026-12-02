import hashlib
import unittest
from dataclasses import replace

from research.ecp_mc.context_engine import (
    append_context_event, build_context_snapshot, context_delta,
    create_context_state, invalidate_context_dependents, register_context_item,
    resolve_context_dependency_review,
)
from research.ecp_mc.models.context import (
    ContextItem, ContextPolicy, ContextStatusEvent,
)
from research.ecp_mc.dependency_tracker import add_dependency, create_dependency_state


def item():
    return ContextItem(
        context_item_id="ctx-item-1", dialogue_id="dialogue-1",
        proposition_type="schedule", actor_id="speaker-a", action="meet",
        target="library", recipient_id="speaker-b", scope="dialogue-1",
        evidence_refs=("source:turn-1",), source_turn_id="turn-1",
    )


def event(event_id, sequence_index, actor, action, **kwargs):
    status_actions = {
        "PROPOSE": "PROPOSED", "ASSERT": "ASSERTED", "QUESTION": "QUESTIONED",
        "ANSWER": "ANSWERED", "ACCEPT": "ACCEPTED" if kwargs.get("acceptance_value", "ACCEPTED") == "ACCEPTED" else "DECLINED",
        "CONFIRM": "CONFIRMED", "RETRACT": "RETRACTED",
        "SUPERSEDE": "SUPERSEDED", "MARK_UNRESOLVED": "UNRESOLVED",
    }
    evidence_was_supplied = "evidence_refs" in kwargs
    evidence_refs = tuple(kwargs.pop("evidence_refs", ()))
    if not evidence_was_supplied:
        evidence_refs = (f"{event_id}:evidence",)
    source_segment_ids = tuple(kwargs.pop("source_segment_ids", ()))
    source_segment_id = kwargs.pop("source_segment_id", None)
    if source_segment_ids and source_segment_id is None:
        source_segment_id = source_segment_ids[0]
        source_segment_ids = (source_segment_id,)
    previous_status = kwargs.pop("previous_status", None)
    new_status = kwargs.pop("new_status", None)
    if action in status_actions:
        if action not in {"PROPOSE", "QUESTION"} and previous_status is None:
            previous_status = "PROPOSED"
        if new_status is None:
            new_status = status_actions[action]
    reviewer_id = kwargs.pop("reviewer_id", actor if action == "CONFIRM" else None)
    review_status = kwargs.pop("review_status", "REVIEWED" if action == "CONFIRM" else "UNVERIFIED")
    acceptance_value = kwargs.pop("acceptance_value", "ACCEPTED" if action == "ACCEPT" else None)
    recipient_id = kwargs.pop("recipient_id", actor if action == "ACKNOWLEDGE" else None)
    return ContextStatusEvent(
        event_id=event_id, dialogue_id="dialogue-1", sequence_index=sequence_index,
        context_item_id=kwargs.pop("context_item_id", "ctx-item-1"),
        actor_id=actor, action=action, target_id=kwargs.pop("target_id", "library"),
        recipient_id=recipient_id,
        scope=kwargs.pop("scope", "dialogue-1"),
        evidence_refs=evidence_refs,
        policy_inputs=tuple(kwargs.pop("policy_inputs", ())),
        source_turn_id=kwargs.pop("source_turn_id", "turn-1"),
        source_pattern_id=kwargs.pop("source_pattern_id", None),
        source_segment_ids=source_segment_ids,
        previous_status=previous_status, new_status=new_status,
        status_scope=kwargs.pop(
            "status_scope",
            "SYSTEM_VERIFIED" if action == "CONFIRM"
            else "PARTICIPANT_SPECIFIC" if action in status_actions else None,
        ),
        reviewer_id=reviewer_id, review_status=review_status,
        source_segment_id=source_segment_id,
        acceptance_value=acceptance_value,
        **kwargs,
    )


class ContextEngineTests(unittest.TestCase):
    def _state(self):
        state = create_context_state("dialogue-1")
        proposal = event(
            "e0", 0, "speaker-a", "PROPOSE", recipient_id="speaker-b",
            evidence_refs=("source:turn-1",), source_turn_id="turn-1",
        )
        return register_context_item(state, item(), proposal, expected_revision=0)

    def _segmented_context_state(self):
        source_item = ContextItem(
            context_item_id="ctx-segmented", dialogue_id="dialogue-1",
            proposition_type="schedule", actor_id="speaker-a", action="propose",
            target="Sunday", recipient_id="speaker-b", scope="dialogue-1",
            evidence_refs=("source:segmented",), source_turn_id="turn-source",
            source_pattern_id="pattern-source",
            source_segment_ids=("segment-a", "segment-b"),
        )
        proposal = ContextStatusEvent(
            event_id="segmented-proposal", dialogue_id="dialogue-1",
            sequence_index=0, context_item_id="ctx-segmented",
            actor_id="speaker-a", action="PROPOSE", target_id="Sunday",
            recipient_id="speaker-b", scope="dialogue-1",
            evidence_refs=("source:segmented",),
            source_turn_id="turn-source", source_pattern_id="pattern-source",
            source_segment_ids=("segment-a",), source_segment_id="segment-a",
            new_status="PROPOSED", status_scope="PARTICIPANT_SPECIFIC",
        )
        return register_context_item(
            create_context_state("dialogue-1"), source_item, proposal,
            expected_revision=0,
        )

    def test_initial_status_event_must_match_context_item_origin_provenance(self):
        state = self._segmented_context_state()
        item = state.items[0]
        original = state.events[0]
        for field, value in (
            ("source_turn_id", "turn-unrelated"),
            ("source_pattern_id", "pattern-unrelated"),
        ):
            with self.subTest(field=field):
                bad_initial = replace(original, **{field: value})
                with self.assertRaises(ValueError):
                    register_context_item(
                        create_context_state("dialogue-1"), item, bad_initial,
                        expected_revision=0,
                    )

    def test_followup_context_event_keeps_its_own_source_segment_mapping(self):
        state = self._segmented_context_state()
        followup = replace(
            state.events[0], event_id="followup-event", sequence_index=1,
            action="QUALIFY", previous_status=None, new_status=None,
            status_scope=None,
            source_turn_id="turn-2",
            source_pattern_id="pattern-2",
            source_segment_ids=("segment-followup",),
            source_segment_id="segment-followup",
        )
        updated = append_context_event(
            state, followup, expected_revision=1, policy=ContextPolicy(),
        )
        snapshot = build_context_snapshot(updated, ContextPolicy())
        stored = updated.events[-1]
        self.assertEqual(stored.source_turn_id, "turn-2")
        self.assertEqual(stored.source_pattern_id, "pattern-2")
        self.assertEqual(stored.source_segment_ids, ("segment-followup",))
        self.assertEqual(stored.source_segment_id, "segment-followup")
        self.assertEqual(snapshot.ordered_event_ids[-1], "followup-event")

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
        self.assertEqual(b.knowledge_status, "UNKNOWN_TO")
        self.assertEqual(b.belief_status, "UNKNOWN")
        self.assertEqual(b.acceptance_status, "UNKNOWN")

        state = append_context_event(
            state, event("e3", 3, "speaker-b", "KNOW", evidence_refs=("evidence:awareness",)),
            expected_revision=3, policy=policy,
        )
        state = append_context_event(
            state, event("e4", 4, "speaker-b", "BELIEVE", belief_value="DOUBTS"),
            expected_revision=4, policy=policy,
        )
        state = append_context_event(
            state, event("e5", 5, "speaker-b", "ACCEPT", acceptance_value="ACCEPTED"),
            expected_revision=5, policy=policy,
        )
        snapshot = build_context_snapshot(state, policy)
        b = next(row for row in snapshot.participant_knowledge if row.participant_id == "speaker-b")
        self.assertEqual(b.knowledge_status, "KNOWN_BY")
        self.assertEqual(b.belief_status, "DOUBTS")
        self.assertEqual(b.acceptance_status, "ACCEPTED")
        self.assertEqual(snapshot.items[0].status, "ACCEPTED")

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
                state, event("e1", 1, "reviewer", "CONFIRM", evidence_refs=()),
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

    def test_willingness_answer_acceptance_and_commitment_are_distinct_states(self):
        state = self._state()
        question = ContextItem(
            context_item_id="ctx-question-1", dialogue_id="dialogue-1",
            proposition_type="question", actor_id="speaker-a", action="ask",
            target="when", recipient_id="speaker-b", scope="dialogue-1",
            evidence_refs=("source:question",), status="QUESTIONED", initial_context=True,
        )
        state = register_context_item(
            state, question,
            event("e1", 1, "speaker-a", "QUESTION", context_item_id="ctx-question-1",
                  target_id="when", recipient_id="speaker-b",
                  evidence_refs=("source:question",), source_turn_id=None),
            expected_revision=1,
        )
        policy = ContextPolicy()
        state = append_context_event(
            state, event("e2", 2, "speaker-b", "EXPRESS_WILLINGNESS",
                         state_value="WILLING"),
            expected_revision=2, policy=policy,
        )
        state = append_context_event(
            state, event("e3", 3, "speaker-b", "ANSWER",
                         context_item_id="ctx-question-1", target_id="when",
                         previous_status="QUESTIONED", source_turn_id=None),
            expected_revision=3, policy=policy,
        )
        state = append_context_event(
            state, event("e4", 4, "speaker-b", "COMMIT",
                         state_value="COMMITTED"),
            expected_revision=4, policy=policy,
        )
        snapshot = build_context_snapshot(state, policy)
        proposal_row = next(
            value for value in snapshot.participant_knowledge
            if value.participant_id == "speaker-b" and value.context_item_id == "ctx-item-1"
        )
        answer_row = next(
            value for value in snapshot.participant_knowledge
            if value.participant_id == "speaker-b" and value.context_item_id == "ctx-question-1"
        )
        self.assertEqual(proposal_row.willingness_status, "WILLING")
        self.assertEqual(proposal_row.acceptance_status, "UNKNOWN")
        self.assertEqual(proposal_row.confirmation_status, "UNKNOWN")
        self.assertEqual(proposal_row.commitment_status, "COMMITTED")
        self.assertEqual(answer_row.answer_status, "ANSWERED")
        self.assertEqual(snapshot.items[1].status, "ANSWERED")

    def test_assertion_is_distinct_from_proposal_answer_and_acceptance(self):
        state = self._state()
        state = append_context_event(
            state, event("e1", 1, "speaker-a", "ASSERT", previous_status="PROPOSED",
                         evidence_refs=("source:assertion",)),
            expected_revision=1, policy=ContextPolicy(),
        )
        asserted_snapshot = build_context_snapshot(state, ContextPolicy())
        self.assertEqual(asserted_snapshot.items[0].status, "ASSERTED")
        state = append_context_event(
            state, event("e2", 2, "speaker-b", "ACCEPT", acceptance_value="DECLINED",
                         previous_status="ASSERTED"),
            expected_revision=2, policy=ContextPolicy(),
        )
        snapshot = build_context_snapshot(state, ContextPolicy())
        speaker = next(
            row for row in snapshot.participant_knowledge
            if row.participant_id == "speaker-a"
        )
        recipient = next(
            row for row in snapshot.participant_knowledge
            if row.participant_id == "speaker-b"
        )
        self.assertEqual(snapshot.items[0].status, "DECLINED")
        self.assertEqual(speaker.assertion_status, "ASSERTED")
        self.assertEqual(speaker.answer_status, "UNKNOWN")
        self.assertEqual(speaker.acceptance_status, "UNKNOWN")
        self.assertEqual(speaker.confirmation_status, "UNKNOWN")
        self.assertEqual(recipient.acceptance_status, "DECLINED")
        self.assertEqual(recipient.assertion_status, "UNKNOWN")

    def test_dependency_intersection_invalidates_only_dependent_context_item(self):
        state = self._state()
        second = ContextItem(
            context_item_id="ctx-item-2", dialogue_id="dialogue-1",
            proposition_type="availability", actor_id="speaker-a", action="available",
            target="Sunday", recipient_id="speaker-b", scope="dialogue-1",
            evidence_refs=("source:turn-2",), initial_context=True,
        )
        proposal = event("e1", 1, "speaker-a", "PROPOSE",
                         context_item_id="ctx-item-2", target_id="Sunday", recipient_id="speaker-b",
                         evidence_refs=("source:turn-2",), source_turn_id=None)
        state = register_context_item(state, second, proposal, expected_revision=1)
        dependencies = create_dependency_state(("ctx-item-1", "ctx-item-2", "unrelated"))
        dependencies = add_dependency(
            dependencies, "ctx-item-1", "ctx-item-2", expected_revision=0
        )
        before_invalidation = build_context_snapshot(state, ContextPolicy())
        state, dependencies = invalidate_context_dependents(
            state, dependencies, ("ctx-item-1",),
            expected_context_revision=2, expected_dependency_revision=1,
            impact_known=True,
        )
        after_invalidation = build_context_snapshot(state, ContextPolicy())
        self.assertTrue(context_delta(before_invalidation, after_invalidation).invalidation_history_changed)
        statuses = {item.context_item_id: item.status for item in state.items}
        self.assertEqual(statuses["ctx-item-1"], "PROPOSED")
        self.assertEqual(statuses["ctx-item-2"], "PROPOSED")
        self.assertEqual(state.items[1].staleness_status, "STALE")
        snapshot = build_context_snapshot(state, ContextPolicy())
        self.assertEqual(snapshot.items[1].staleness_status, "STALE")
        self.assertEqual(state.invalidation_history[-1].stale_item_ids, ("ctx-item-2",))

    def test_separate_invalidation_chains_do_not_reinvalidate_existing_stale_items(self):
        state = self._state()
        for index in (2, 3, 4):
            context_item_id = f"ctx-item-{index}"
            value = ContextItem(
                context_item_id=context_item_id, dialogue_id="dialogue-1",
                proposition_type="schedule", actor_id="speaker-a", action="propose",
                target=f"target-{index}", recipient_id="speaker-b", scope="dialogue-1",
                evidence_refs=(f"source:item-{index}",), initial_context=True,
            )
            state = register_context_item(
                state, value,
                event(
                    f"e{index}", len(state.events), "speaker-a", "PROPOSE",
                    context_item_id=context_item_id, target_id=f"target-{index}",
                    recipient_id="speaker-b", source_turn_id=None,
                    evidence_refs=(f"source:item-{index}",), initial_context=True,
                ),
                expected_revision=state.revision,
            )

        dependencies = create_dependency_state((
            "ctx-item-1", "ctx-item-2", "ctx-item-3", "ctx-item-4",
        ))
        dependencies = add_dependency(
            dependencies, "ctx-item-1", "ctx-item-2", expected_revision=0,
        )
        dependencies = add_dependency(
            dependencies, "ctx-item-3", "ctx-item-4", expected_revision=1,
        )

        state, dependencies = invalidate_context_dependents(
            state, dependencies, ("ctx-item-1",),
            expected_context_revision=4, expected_dependency_revision=2,
            impact_known=True,
        )
        first_record = state.invalidation_history[-1]
        self.assertEqual(first_record.stale_item_ids, ("ctx-item-2",))
        first_item_revision = next(
            item.revision for item in state.items if item.context_item_id == "ctx-item-2"
        )

        state, dependencies = invalidate_context_dependents(
            state, dependencies, ("ctx-item-3",),
            expected_context_revision=5, expected_dependency_revision=3,
            impact_known=True,
        )
        second_record = state.invalidation_history[-1]
        self.assertEqual(second_record.stale_item_ids, ("ctx-item-4",))
        self.assertEqual(second_record.review_required_item_ids, ())
        self.assertEqual(
            next(item.revision for item in state.items if item.context_item_id == "ctx-item-2"),
            first_item_revision,
        )
        self.assertEqual(
            next(item.staleness_status for item in state.items if item.context_item_id == "ctx-item-2"),
            "STALE",
        )
        self.assertEqual(
            next(item.staleness_status for item in state.items if item.context_item_id == "ctx-item-4"),
            "STALE",
        )
        invalidation_events = tuple(
            event for event in state.events if event.action == "DEPENDENCY_INVALIDATE"
        )
        self.assertEqual(
            tuple(event.context_item_id for event in invalidation_events),
            ("ctx-item-2", "ctx-item-4"),
        )
        build_context_snapshot(state, ContextPolicy())

    def test_uncertain_context_dependency_impact_requires_review(self):
        state = self._state()
        second = ContextItem(
            context_item_id="ctx-item-2", dialogue_id="dialogue-1",
            proposition_type="availability", actor_id="speaker-a", action="available",
            target="Sunday", recipient_id="speaker-b", scope="dialogue-1",
            evidence_refs=("source:turn-2",), initial_context=True,
        )
        state = register_context_item(
            state, second,
            event("e1", 1, "speaker-a", "PROPOSE", context_item_id="ctx-item-2",
                  target_id="Sunday", recipient_id="speaker-b",
                  evidence_refs=("source:turn-2",), source_turn_id=None),
            expected_revision=1,
        )
        dependencies = create_dependency_state(("ctx-item-1", "ctx-item-2"))
        dependencies = add_dependency(dependencies, "ctx-item-1", "ctx-item-2", expected_revision=0)
        state, dependencies = invalidate_context_dependents(
            state, dependencies, ("ctx-item-1",),
            expected_context_revision=2, expected_dependency_revision=1,
            impact_known=False,
        )
        self.assertEqual(
            next(item for item in state.items if item.context_item_id == "ctx-item-2").staleness_status,
            "STALE_REVIEW_REQUIRED",
        )
        self.assertEqual(
            build_context_snapshot(state, ContextPolicy()).items[1].staleness_status,
            "STALE_REVIEW_REQUIRED",
        )
        with self.assertRaises(ValueError):
            append_context_event(
                state,
                event("e3", 3, "reviewer", "CONFIRM", context_item_id="ctx-item-2",
                      target_id="Sunday", evidence_refs=("review:too-early",)),
                expected_revision=3,
                policy=ContextPolicy(authorized_confirmers=("reviewer",)),
            )
        stale_snapshot = build_context_snapshot(state, ContextPolicy())
        state, dependencies = resolve_context_dependency_review(
            state, dependencies, "ctx-item-2",
            expected_context_revision=3, expected_dependency_revision=2,
            reviewer_id="reviewer-1", evidence_refs=("review:ctx-item-2",),
        )
        restored = next(item for item in state.items if item.context_item_id == "ctx-item-2")
        self.assertEqual(restored.status, "PROPOSED")
        self.assertEqual(state.review_resolution_history[-1].prior_staleness_status, "STALE_REVIEW_REQUIRED")
        restored_snapshot = build_context_snapshot(state, ContextPolicy())
        self.assertTrue(context_delta(stale_snapshot, restored_snapshot).review_resolution_history_changed)
        self.assertEqual(
            restored_snapshot.items[1].status,
            "PROPOSED",
        )

    def test_stale_context_item_cannot_be_confirmed_before_dependency_review(self):
        state = self._state()
        second = ContextItem(
            context_item_id="ctx-item-2", dialogue_id="dialogue-1",
            proposition_type="availability", actor_id="speaker-a", action="available",
            target="Sunday", recipient_id="speaker-b", scope="dialogue-1",
            evidence_refs=("source:turn-2",), initial_context=True,
        )
        state = register_context_item(
            state, second,
            event("e1", 1, "speaker-a", "PROPOSE", context_item_id="ctx-item-2",
                  target_id="Sunday", recipient_id="speaker-b",
                  evidence_refs=("source:turn-2",), source_turn_id=None),
            expected_revision=1,
        )
        dependencies = create_dependency_state(("ctx-item-1", "ctx-item-2"))
        dependencies = add_dependency(
            dependencies, "ctx-item-1", "ctx-item-2", expected_revision=0
        )
        state, dependencies = invalidate_context_dependents(
            state, dependencies, ("ctx-item-1",),
            expected_context_revision=2, expected_dependency_revision=1,
        )
        with self.assertRaises(ValueError):
            append_context_event(
                state, event("e3", 3, "reviewer", "CONFIRM",
                             context_item_id="ctx-item-2", target_id="Sunday",
                             evidence_refs=("review:2",)),
                expected_revision=3,
                policy=ContextPolicy(authorized_confirmers=("reviewer",)),
            )

    def test_context_item_requires_turn_provenance_or_explicit_initial_context(self):
        with self.assertRaisesRegex(ValueError, "source Turn provenance"):
            ContextItem(
                context_item_id="missing-origin", dialogue_id="dialogue-1",
                proposition_type="schedule", actor_id="speaker-a", action="propose",
                target="library", recipient_id="speaker-b", scope="dialogue-1",
                evidence_refs=("source:initial",),
            )
        initial = ContextItem(
            context_item_id="explicit-initial", dialogue_id="dialogue-1",
            proposition_type="schedule", actor_id="speaker-a", action="propose",
            target="library", recipient_id="speaker-b", scope="dialogue-1",
            evidence_refs=("source:initial",), initial_context=True,
        )
        self.assertTrue(initial.initial_context)
        with self.assertRaisesRegex(ValueError, "cannot claim Dialogue Turn"):
            replace(initial, source_turn_id="turn-1")

    def test_context_snapshot_replay_matches_and_late_event_creates_new_immutable_revision(self):
        state = self._state()
        policy = ContextPolicy()
        original = build_context_snapshot(state, policy)
        late_event = event(
            "late-acceptance", len(state.events), "speaker-b", "ACCEPT",
            previous_status="PROPOSED", new_status="ACCEPTED",
            acceptance_value="ACCEPTED", status_scope="PARTICIPANT_SPECIFIC",
            source_turn_id="turn-late", source_pattern_id="pattern-late",
            source_segment_ids=("segment-late",), source_segment_id="segment-late",
        )
        updated = append_context_event(
            state, late_event, expected_revision=state.revision, policy=policy,
        )
        revised = build_context_snapshot(updated, policy)
        self.assertNotEqual(original.snapshot_id, revised.snapshot_id)
        self.assertEqual(original.items[0].status, "PROPOSED")
        self.assertEqual(revised.items[0].status, "ACCEPTED")
        self.assertEqual(original.ordered_event_ids, (state.events[0].event_id,))
        self.assertEqual(
            revised.ordered_event_ids,
            (state.events[0].event_id, "late-acceptance"),
        )

        replay = create_context_state("dialogue-1")
        replay = register_context_item(
            replay, state.items[0], state.events[0], expected_revision=0,
        )
        replay = append_context_event(
            replay, late_event, expected_revision=replay.revision, policy=policy,
        )
        replayed = build_context_snapshot(replay, policy)
        self.assertEqual(replayed.canonical_payload, revised.canonical_payload)
        self.assertEqual(replayed.content_sha256, revised.content_sha256)
        self.assertEqual(original.content_sha256, build_context_snapshot(state, policy).content_sha256)

    def test_snapshot_is_deterministic_and_policy_inputs_are_versioned(self):
        state = self._state()
        one = build_context_snapshot(state, ContextPolicy())
        two = build_context_snapshot(state, ContextPolicy())
        self.assertEqual(one.snapshot_id, two.snapshot_id)
        self.assertEqual(one.content_sha256, two.content_sha256)
        changed_policy = build_context_snapshot(state, ContextPolicy(policy_version="v2"))
        self.assertNotEqual(one.snapshot_id, changed_policy.snapshot_id)
        policy_inputs_only = build_context_snapshot(
            state, ContextPolicy(authorized_confirmers=("reviewer",))
        )
        policy_delta = context_delta(one, policy_inputs_only)
        self.assertFalse(policy_delta.policy_version_changed)
        self.assertTrue(policy_delta.policy_inputs_changed)

        ordered_state = append_context_event(
            state, event("e1", 1, "speaker-a", "QUALIFY"),
            expected_revision=1, policy=ContextPolicy(),
        )
        ordered_state = append_context_event(
            ordered_state, event("e2", 2, "speaker-b", "QUALIFY"),
            expected_revision=2, policy=ContextPolicy(),
        )
        ordered_snapshot = build_context_snapshot(ordered_state, ContextPolicy())
        reordered_events = (
            ordered_state.events[0],
            replace(ordered_state.events[2], sequence_index=1),
            replace(ordered_state.events[1], sequence_index=2),
        )
        reordered_state = replace(ordered_state, events=reordered_events)
        reordered_snapshot = build_context_snapshot(reordered_state, ContextPolicy())
        self.assertNotEqual(ordered_snapshot.snapshot_id, reordered_snapshot.snapshot_id)
        self.assertTrue(context_delta(ordered_snapshot, reordered_snapshot).event_order_changed)

    def test_context_policy_rejects_duplicate_or_mutable_policy_inputs(self):
        with self.assertRaises(ValueError):
            ContextPolicy(authorized_confirmers=["reviewer"])
        with self.assertRaises(ValueError):
            ContextPolicy(authorized_confirmers=("reviewer", "reviewer"))
        with self.assertRaises(ValueError):
            event("e1", 1, "speaker-a", "DELIVER", recipient_id="speaker-b",
                  policy_inputs=(("mode", "strict"), ("mode", "loose")))

    def test_context_models_reject_empty_optional_ids_and_invalid_knowledge_states(self):
        with self.assertRaises(ValueError):
            ContextItem(
                context_item_id="bad", dialogue_id="dialogue-1",
                proposition_type="schedule", actor_id="speaker-a", action="meet",
                target="library", recipient_id="", scope="dialogue-1",
                evidence_refs=("source:bad",), initial_context=True,
            )
        from research.ecp_mc.models.context import ParticipantKnowledge
        with self.assertRaises(ValueError):
            ParticipantKnowledge(
                context_item_id="ctx-item-1", participant_id="speaker-b",
                acceptance_status="MAYBE",
            )

    def test_snapshot_rejects_projection_fields_that_diverge_from_canonical_payload(self):
        snapshot = build_context_snapshot(self._state(), ContextPolicy())
        with self.assertRaises(ValueError):
            replace(snapshot, items=())
        with self.assertRaises(ValueError):
            replace(snapshot, ordered_event_ids=("forged-event",))
        with self.assertRaises(ValueError):
            replace(snapshot, participant_knowledge=())
        noncanonical = snapshot.canonical_payload + " "
        digest = hashlib.sha256(noncanonical.encode("utf-8")).hexdigest()
        with self.assertRaises(ValueError):
            replace(
                snapshot, canonical_payload=noncanonical,
                content_sha256=digest, snapshot_id="ctx-" + digest[:24],
            )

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
        self.assertEqual(delta.added_event_ids, ("e1",))
        self.assertFalse(delta.event_order_changed)
        self.assertFalse(delta.policy_version_changed)
        self.assertFalse(delta.invalidation_history_changed)
        self.assertFalse(delta.review_resolution_history_changed)
        policy_delta = context_delta(
            before, build_context_snapshot(state, ContextPolicy(policy_version="context-policy-v2"))
        )
        self.assertTrue(policy_delta.policy_version_changed)
        self.assertTrue(policy_delta.policy_inputs_changed)

    def test_delta_reports_changed_event_payloads_with_stable_event_ids(self):
        state = self._state()
        before = build_context_snapshot(state, ContextPolicy())
        changed_event = replace(
            state.events[0], policy_inputs=(("source_policy", "reviewed-v2"),)
        )
        changed_state = replace(state, events=(changed_event,))
        after = build_context_snapshot(changed_state, ContextPolicy())
        delta = context_delta(before, after)
        self.assertEqual(delta.changed_event_ids, ("e0",))
        self.assertEqual(delta.added_event_ids, ())
        self.assertEqual(delta.removed_event_ids, ())

    def test_duplicate_context_event_id_is_idempotent_and_conflicting_replay_is_rejected(self):
        state = self._state()
        repeated = event("e1", 1, "speaker-a", "QUALIFY")
        updated = append_context_event(
            state, repeated, expected_revision=1, policy=ContextPolicy(),
        )
        replayed = append_context_event(
            updated, repeated, expected_revision=1, policy=ContextPolicy(),
        )
        self.assertIs(replayed, updated)
        self.assertEqual(replayed.revision, updated.revision)
        self.assertEqual(replayed.events, updated.events)

        conflicting = replace(repeated, target_id="different-target")
        with self.assertRaisesRegex(ValueError, "duplicate Context event ID"):
            append_context_event(
                updated, conflicting, expected_revision=1, policy=ContextPolicy(),
            )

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
